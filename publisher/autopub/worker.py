"""The publishing engine: one background thread, one job at a time.

Job states (per video AND per platform — a YouTube success is never touched by a Facebook failure):
  waiting -> uploading -> processing -> publishing -> published
  any step -> retry (transient error, attempts < MAX_ATTEMPTS) -> ...
           -> failed (permanent error or attempts used up)       — manual "Retry" in the panel
           -> needs_attention (auth/permission/missing file)     — fix, then "Retry"
  waiting  -> skipped (platform switched off when its slot came) — manual "Retry" re-queues it

No-duplicate rules:
  * UNIQUE(video_id, platform) in the database.
  * A job is claimed with a conditional UPDATE before any API call.
  * Upload session / container ids are saved as soon as the platform returns them.
  * Every retry and every restart first asks the platform "is it already live?" (find_existing)
    and resumes the saved session instead of starting a new upload."""
import threading
import time
import traceback
from datetime import datetime, timedelta, timezone

from . import config, db, ingest, manifest as mf, schedule
from .platforms.base import Ctx, PublishError, TransientError

ACTIVE = ("uploading", "processing", "publishing")
_registry = {}
_wake = threading.Event()


def registry():
    if not _registry:
        if config.DRY_RUN:
            from .platforms.fake import Fake
            for p in config.PLATFORMS:
                _registry[p] = Fake(p)
        else:
            from .platforms.facebook import Facebook
            from .platforms.instagram import Instagram
            from .platforms.youtube import YouTube
            _registry.update(youtube=YouTube(), facebook=Facebook(), instagram=Instagram())
    return _registry


def set_registry(reg):
    _registry.clear()
    _registry.update(reg)


def now_utc():
    return datetime.now(timezone.utc)


def _iso(dt):
    return dt.astimezone(timezone.utc).isoformat(timespec="seconds")


def wake():
    _wake.set()


# ---------- manual actions (panel) ----------
def retry_job(job_id):
    db.run("UPDATE jobs SET state='retry', attempts=0, next_try_at=?, last_error=NULL, updated_at=? "
           "WHERE id=? AND state IN ('failed','needs_attention','skipped','retry','waiting')", (_iso(now_utc()), db.now_iso(), job_id))
    j = db.q1("SELECT video_id, platform FROM jobs WHERE id=?", (job_id,))
    if j:
        db.event("manual retry requested", video_id=j["video_id"], platform=j["platform"])
    wake()


def publish_now(video_id):
    t = _iso(now_utc())
    with db.tx() as c:
        c.execute("UPDATE videos SET scheduled_at=? WHERE id=?", (t, video_id))
        c.execute("UPDATE jobs SET next_try_at=?, updated_at=? WHERE video_id=? AND state IN ('waiting','retry')", (t, db.now_iso(), video_id))
    db.event("publish now requested", video_id=video_id)
    wake()


def set_paused(paused):
    db.set_setting("paused", "1" if paused else "0")
    db.event("automation paused" if paused else "automation resumed")
    if not paused:
        reschedule_overdue()
        wake()


def reschedule_overdue(grace_min=30):
    """Videos whose slot passed while paused/offline go to the next free slots (keeps the daily rhythm,
    avoids a burst of posts). Videos already live on some platform are finished right away instead."""
    cutoff = _iso(now_utc() - timedelta(minutes=grace_min))
    rows = db.q("SELECT v.id, v.name FROM videos v WHERE v.scheduled_at < ? AND EXISTS "
                "(SELECT 1 FROM jobs j WHERE j.video_id=v.id AND j.state='waiting') AND NOT EXISTS "
                "(SELECT 1 FROM jobs j WHERE j.video_id=v.id AND j.state NOT IN ('waiting','skipped') AND j.last_error IS NOT 'published before this system (imported)') "
                "ORDER BY v.scheduled_at", (cutoff,))
    for r in rows:
        t = schedule.next_free_slot()
        with db.tx() as c:
            c.execute("UPDATE videos SET scheduled_at=? WHERE id=?", (schedule.utc(t), r["id"]))
            c.execute("UPDATE jobs SET next_try_at=? WHERE video_id=? AND state='waiting'", (schedule.utc(t), r["id"]))
        db.event(f"slot missed (paused/offline) → moved to {t:%Y-%m-%d %H:%M}", video_id=r["id"])


def recover():
    """After a crash/restart: jobs caught mid-flight are re-checked against the platform, never blindly re-uploaded."""
    rows = db.q(f"SELECT id, video_id, platform, state FROM jobs WHERE state IN ({','.join('?' * len(ACTIVE))})", ACTIVE)
    for r in rows:
        db.run("UPDATE jobs SET state='retry', next_try_at=?, updated_at=? WHERE id=?", (_iso(now_utc()), db.now_iso(), r["id"]))
        db.event(f"recovering after restart (was {r['state']}) — will check the platform before any upload", "warn",
                 r["video_id"], r["platform"])


# ---------- one job ----------
def _published_today(platform):
    a, b = schedule.day_bounds_utc(schedule.local_now().date())
    return db.q1("SELECT COUNT(*) n FROM jobs WHERE platform=? AND state='published' AND published_at>=? AND published_at<? "
                 "AND (last_error IS NULL OR last_error != 'published before this system (imported)')", (platform, a, b))["n"]


def _defer(job, when, why):
    db.run("UPDATE jobs SET next_try_at=?, updated_at=?, last_error=? WHERE id=?", (_iso(when), db.now_iso(), why, job["id"]))


def run_job(job):
    p, jid, vid = job["platform"], job["id"], job["video_id"]
    client = registry().get(p)
    video = db.q1("SELECT * FROM videos WHERE id=?", (vid,))
    if db.get_setting(f"enabled_{p}") != "1":
        db.run("UPDATE jobs SET state='skipped', updated_at=?, last_error='platform switched off at publish time' WHERE id=?", (db.now_iso(), jid))
        db.event("skipped: platform is switched off (Retry re-queues it)", "warn", vid, p)
        return
    ok, why = client.configured()
    if not ok:
        db.run("UPDATE jobs SET state='needs_attention', updated_at=?, last_error=? WHERE id=?", (db.now_iso(), why, jid))
        db.event(f"needs attention: {why}", "error", vid, p)
        return
    if not schedule.in_hours(p):
        _defer(job, schedule.next_window_start(p), "outside active hours")
        return
    cap = int(db.get_setting(f"max_per_day_{p}") or 8)
    if _published_today(p) >= cap:
        tomorrow = schedule.local_now().date() + timedelta(days=1)
        first = (schedule.slot_times(tomorrow) or [schedule.local_now() + timedelta(hours=12)])[0]
        _defer(job, first, f"daily limit {cap} reached")
        db.event(f"daily limit {cap} reached → tomorrow", "warn", vid, p)
        return
    from pathlib import Path
    path = Path(video["local_path"])
    if not path.is_file() or (video["sha256"] and ingest.sha256_file(path) != video["sha256"]):
        db.run("UPDATE jobs SET state='needs_attention', updated_at=?, last_error='video file missing or changed on disk' WHERE id=?", (db.now_iso(), jid))
        db.event("needs attention: video file missing or changed", "error", vid, p)
        return

    with db.tx() as c:          # claim: nobody else can take this job now
        n = c.execute("UPDATE jobs SET state='uploading', attempts=attempts+1, started_at=COALESCE(started_at, ?), updated_at=? "
                      "WHERE id=? AND state IN ('waiting','retry')", (db.now_iso(), db.now_iso(), jid)).rowcount
    if n != 1:
        return
    job = db.q1("SELECT * FROM jobs WHERE id=?", (jid,))
    m = db.manifest_of(video)

    def save(session=..., state=None):
        sets, args = ["updated_at=?"], [db.now_iso()]
        if session is not ...:
            sets.append("session=?"); args.append(session)
        if state:
            sets.append("state=?"); args.append(state)
        db.run(f"UPDATE jobs SET {', '.join(sets)} WHERE id=?", (*args, jid))

    since = datetime.fromisoformat(job["started_at"]) if job["started_at"] else None
    ctx = Ctx(job, video, m, mf.texts(m, p), save, since)
    try:
        found = None
        if job["attempts"] > 1 or job["session"]:
            found = client.find_existing(ctx)          # already live? then never upload again
            if found:
                db.event("found already live on the platform — not uploading again", "warn", vid, p)
        rid, url = found or client.publish(ctx)
        db.run("UPDATE jobs SET state='published', remote_id=?, remote_url=?, published_at=?, last_error=NULL, updated_at=? WHERE id=?",
               (str(rid), url, db.now_iso(), db.now_iso(), jid))
        db.event(f"published ✓ {url or rid}", "info", vid, p)
    except PublishError as e:
        _fail(job, e, e.kind, e.retry_after_s)
    except Exception as e:                              # bug or unexpected response: retry a limited number of times
        _fail(job, TransientError(f"{e.__class__.__name__}: {e}"), "transient", None)
        from . import logutil
        logutil.log.error(traceback.format_exc())


def _fail(job, e, kind, retry_after):
    jid, vid, p = job["id"], job["video_id"], job["platform"]
    attempts = db.q1("SELECT attempts FROM jobs WHERE id=?", (jid,))["attempts"]
    if kind == "auth":
        db.run("UPDATE jobs SET state='needs_attention', last_error=?, updated_at=? WHERE id=?", (str(e), db.now_iso(), jid))
        db.set_setting(f"status_{p}", f"ERROR: {e}")
        db.event(f"needs attention (authorization): {e}", "error", vid, p)
    elif kind == "transient" and attempts < config.MAX_ATTEMPTS:
        delay = config.RETRY_DELAYS_MIN[min(attempts - 1, len(config.RETRY_DELAYS_MIN) - 1)] * 60
        delay = max(delay, retry_after or 0)
        db.run("UPDATE jobs SET state='retry', next_try_at=?, last_error=?, updated_at=? WHERE id=?",
               (_iso(now_utc() + timedelta(seconds=delay)), str(e), db.now_iso(), jid))
        db.event(f"attempt {attempts} failed, retry in {delay // 60} min: {e}", "warn", vid, p)
    else:
        db.run("UPDATE jobs SET state='failed', last_error=?, updated_at=? WHERE id=?", (str(e), db.now_iso(), jid))
        db.event(f"FAILED after {attempts} attempt(s): {e}", "error", vid, p)


def process_due():
    if db.get_setting("paused") == "1":
        return 0
    rows = db.q("SELECT * FROM jobs WHERE state IN ('waiting','retry') AND next_try_at <= ? ORDER BY next_try_at, video_id, "
                "CASE platform WHEN 'instagram' THEN 0 WHEN 'facebook' THEN 1 ELSE 2 END", (_iso(now_utc()),))
    for j in rows:
        if db.get_setting("paused") == "1":
            break
        run_job(j)
    return len(rows)


def refresh_status():
    for p, c in registry().items():
        try:
            ok, txt = c.check() if c.configured()[0] else c.configured()
            db.set_setting(f"status_{p}", ("OK: " if ok else "OFF: ") + txt)
        except PublishError as e:
            db.set_setting(f"status_{p}", f"ERROR: {e}")
        except Exception as e:
            db.set_setting(f"status_{p}", f"ERROR: {e.__class__.__name__}: {e}")
    db.set_setting("status_checked", db.now_iso())


class Worker(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True, name="autopub-worker")
        self.stop = threading.Event()

    def run(self):
        recover()
        reschedule_overdue()
        last_poll = last_status = last_refresh = 0.0
        while not self.stop.is_set():
            try:
                t = time.time()
                if t - last_poll >= config.POLL_SECONDS:
                    last_poll = t
                    ingest.poll_all()
                if t - last_status >= 1800:
                    last_status = t
                    refresh_status()
                if t - last_refresh >= 6 * 3600 and not config.DRY_RUN:
                    last_refresh = t
                    from .platforms import meta
                    meta.maybe_refresh_user_token()
                process_due()
            except Exception as e:
                db.event(f"worker loop error: {e}", "error")
            _wake.wait(15)
            _wake.clear()
