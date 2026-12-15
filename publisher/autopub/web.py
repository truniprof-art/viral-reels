"""Control panel (Flask). Password-protected, mobile-first, CSRF-protected forms. Never shows tokens."""
import calendar as cal
import hmac
import secrets
import time
from datetime import date, datetime, timedelta, timezone
from functools import wraps

from flask import Flask, abort, flash, redirect, render_template, request, session, url_for

from . import config, db, manifest as mf, schedule, worker
from .platforms import meta
from .platforms.base import PublishError

STATE_LABEL = {"waiting": "scheduled", "retry": "retrying", "uploading": "uploading", "processing": "processing",
               "publishing": "publishing", "published": "published", "failed": "failed",
               "needs_attention": "needs attention", "skipped": "skipped"}
ICON = {"waiting": "🕓", "retry": "↻", "uploading": "⏫", "processing": "⏳", "publishing": "⏳", "published": "✓",
        "failed": "✕", "needs_attention": "!", "skipped": "–"}
SHORT = {"youtube": "YT", "facebook": "FB", "instagram": "IG"}
PLAT_LABEL = {"youtube": "YouTube", "facebook": "Facebook", "instagram": "Instagram"}


def _secret_key():
    if config.SECRET_KEY:
        return config.SECRET_KEY
    k = db.get_secret("flask_secret")
    if not k:
        k = secrets.token_hex(32)
        db.set_secret("flask_secret", k)
    return k


def create_app():
    app = Flask(__name__, template_folder=str(config.ROOT / "autopub" / "templates"))
    app.secret_key = _secret_key()
    app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                      SESSION_COOKIE_SECURE=config.PUBLIC_BASE_URL.startswith("https"),
                      PERMANENT_SESSION_LIFETIME=timedelta(days=30))
    fails = {"n": 0, "until": 0.0}

    def login_required(f):
        @wraps(f)
        def w(*a, **kw):
            if not session.get("ok"):
                return redirect(url_for("login", next=request.path))
            return f(*a, **kw)
        return w

    @app.before_request
    def csrf():
        if "csrf" not in session:
            session["csrf"] = secrets.token_hex(16)
        if request.method == "POST":
            tok = request.form.get("csrf", "")
            if not hmac.compare_digest(tok, session.get("csrf", "")):
                abort(400, "bad CSRF token — reload the page")

    @app.after_request
    def headers(resp):
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["Referrer-Policy"] = "no-referrer"
        resp.headers["Cache-Control"] = "no-store"
        return resp

    @app.context_processor
    def ctx():
        def local(iso, fmt="%d.%m %H:%M"):
            if not iso:
                return "—"
            return datetime.fromisoformat(iso).astimezone(schedule.TZ).strftime(fmt)
        return dict(csrf=session.get("csrf", ""), local=local, STATE=STATE_LABEL, PL=PLAT_LABEL, ICON=ICON, SHORT=SHORT,
                    PLATFORMS=config.PLATFORMS, paused=db.get_setting("paused") == "1", dry=config.DRY_RUN)

    # ---------- auth ----------
    @app.route("/login", methods=["GET", "POST"])
    def login():
        if not config.PANEL_PASSWORD:
            return render_template("login.html", error="Set PANEL_PASSWORD in publisher/.env and restart.")
        err = None
        if request.method == "POST":
            if time.time() < fails["until"]:
                err = "Too many attempts — wait a minute."
            elif hmac.compare_digest(request.form.get("password", "").encode(), config.PANEL_PASSWORD.encode()):
                fails["n"] = 0
                session.clear()
                session["ok"] = True
                session.permanent = True
                session["csrf"] = secrets.token_hex(16)
                nxt = request.args.get("next", "/")
                return redirect(nxt if nxt.startswith("/") and not nxt.startswith("//") else "/")
            else:
                fails["n"] += 1
                time.sleep(1)
                if fails["n"] >= 5:
                    fails.update(n=0, until=time.time() + 60)
                err = "Wrong password."
        return render_template("login.html", error=err)

    @app.post("/logout")
    def logout():
        session.clear()
        return redirect(url_for("login"))

    # ---------- dashboard ----------
    @app.route("/")
    @login_required
    def dashboard():
        today = schedule.local_now().date()
        a, b = schedule.day_bounds_utc(today)
        counts = {r["state"]: r["n"] for r in db.q("SELECT state, COUNT(*) n FROM jobs GROUP BY state")}
        queue_videos = db.q1("SELECT COUNT(DISTINCT video_id) n FROM jobs WHERE state IN ('waiting','retry','uploading','processing','publishing')")["n"]
        plat = []
        for p in config.PLATFORMS:
            st = db.get_setting(f"status_{p}") or "not checked yet"
            pub_today = db.q1("SELECT COUNT(*) n FROM jobs WHERE platform=? AND state='published' AND published_at>=? AND published_at<?", (p, a, b))["n"]
            bad = db.q1("SELECT COUNT(*) n FROM jobs WHERE platform=? AND state IN ('failed','needs_attention')", (p,))["n"]
            plat.append(dict(p=p, enabled=db.get_setting(f"enabled_{p}") == "1", status=st, today=pub_today, bad=bad,
                             cap=db.get_setting(f"max_per_day_{p}")))
        slots = []
        for t in schedule.slot_times(today):
            v = db.q1("SELECT * FROM videos WHERE scheduled_at=?", (schedule.utc(t),))
            jobs = db.q("SELECT platform, state FROM jobs WHERE video_id=? ORDER BY platform", (v["id"],)) if v else []
            slots.append(dict(t=t, v=v, jobs=jobs, past=t < schedule.local_now()))
        extra = db.q("SELECT * FROM videos WHERE scheduled_at>=? AND scheduled_at<? ORDER BY scheduled_at", (a, b))
        slot_keys = {schedule.utc(s["t"]) for s in slots}
        for v in extra:
            if v["scheduled_at"] not in slot_keys:
                slots.append(dict(t=datetime.fromisoformat(v["scheduled_at"]).astimezone(schedule.TZ), v=v,
                                  jobs=db.q("SELECT platform, state FROM jobs WHERE video_id=? ORDER BY platform", (v["id"],)), past=False))
        slots.sort(key=lambda s: s["t"])
        upcoming = db.q("SELECT * FROM videos WHERE scheduled_at>=? ORDER BY scheduled_at LIMIT 10", (b,))
        attention = db.q("SELECT j.*, v.name FROM jobs j JOIN videos v ON v.id=j.video_id WHERE j.state IN ('failed','needs_attention') "
                         "ORDER BY j.updated_at DESC LIMIT 20")
        return render_template("dashboard.html", counts=counts, queue_videos=queue_videos, plat=plat, slots=slots,
                               upcoming=upcoming, attention=attention, last_poll=db.get_setting("last_poll"),
                               total_pub=counts.get("published", 0), errors=counts.get("failed", 0) + counts.get("needs_attention", 0))

    @app.post("/pause")
    @login_required
    def pause():
        worker.set_paused(request.form.get("on") == "1")
        return redirect(request.referrer or "/")

    @app.post("/poll")
    @login_required
    def poll():
        from . import ingest
        n = ingest.poll_all()
        flash(f"Checked for new videos: {n} added.")
        worker.wake()
        return redirect(request.referrer or "/")

    @app.post("/job/<int:jid>/retry")
    @login_required
    def retry(jid):
        worker.retry_job(jid)
        flash("Retry queued.")
        return redirect(request.referrer or "/")

    @app.post("/video/<int:vid>/now")
    @login_required
    def now(vid):
        worker.publish_now(vid)
        flash("Publishing now.")
        return redirect(request.referrer or "/")

    # ---------- history / detail ----------
    @app.route("/history")
    @login_required
    def history():
        page = max(1, int(request.args.get("page", 1)))
        rows = db.q("SELECT * FROM videos ORDER BY scheduled_at DESC LIMIT 30 OFFSET ?", ((page - 1) * 30,))
        jobs = {}
        for v in rows:
            jobs[v["id"]] = {j["platform"]: j for j in db.q("SELECT * FROM jobs WHERE video_id=?", (v["id"],))}
        return render_template("history.html", rows=rows, jobs=jobs, page=page)

    @app.route("/video/<int:vid>")
    @login_required
    def video(vid):
        v = db.q1("SELECT * FROM videos WHERE id=?", (vid,)) or abort(404)
        m = db.manifest_of(v)
        jobs = db.q("SELECT * FROM jobs WHERE video_id=? ORDER BY platform", (vid,))
        texts = {p: mf.texts(m, p) for p in config.PLATFORMS}
        events = db.q("SELECT * FROM events WHERE video_id=? ORDER BY id DESC LIMIT 100", (vid,))
        return render_template("video.html", v=v, m=m, jobs=jobs, texts=texts, events=events)

    @app.route("/log")
    @login_required
    def log():
        events = db.q("SELECT * FROM events ORDER BY id DESC LIMIT 300")
        return render_template("log.html", events=events)

    # ---------- calendar ----------
    @app.route("/calendar")
    @login_required
    def calendar():
        today = schedule.local_now().date()
        try:
            y, mth = map(int, request.args.get("m", f"{today:%Y-%m}").split("-"))
            first = date(y, mth, 1)
        except ValueError:
            first = today.replace(day=1)
        last = date(first.year, first.month, cal.monthrange(first.year, first.month)[1])
        a, _ = schedule.day_bounds_utc(first)
        _, b = schedule.day_bounds_utc(last)
        days = {}
        for v in db.q("SELECT id, name, scheduled_at FROM videos WHERE scheduled_at>=? AND scheduled_at<? ORDER BY scheduled_at", (a, b)):
            d = datetime.fromisoformat(v["scheduled_at"]).astimezone(schedule.TZ).date()
            st = [j["state"] for j in db.q("SELECT state FROM jobs WHERE video_id=?", (v["id"],))]
            days.setdefault(d, []).append(dict(v=v, ok=st.count("published"), bad=sum(s in ("failed", "needs_attention") for s in st),
                                               n=len(st), t=datetime.fromisoformat(v["scheduled_at"]).astimezone(schedule.TZ)))
        weeks = cal.Calendar(firstweekday=0).monthdatescalendar(first.year, first.month)
        prev = (first - timedelta(days=1)).strftime("%Y-%m")
        nxt = (last + timedelta(days=1)).strftime("%Y-%m")
        sel = request.args.get("d")
        sel_day = date.fromisoformat(sel) if sel else today
        return render_template("calendar.html", weeks=weeks, days=days, first=first, prev=prev, nxt=nxt, today=today,
                               sel_day=sel_day, sel=days.get(sel_day, []), nslots=len(schedule.slots()))

    # ---------- settings ----------
    @app.route("/settings", methods=["GET", "POST"])
    @login_required
    def settings():
        if request.method == "POST":
            f = request.form
            try:
                schedule.parse_slots(f.get("slots", ""))
                for p in config.PLATFORMS:
                    hrs = f.get(f"hours_{p}", "").strip()
                    if hrs:
                        lo, hi = hrs.split("-"); [list(map(int, x.strip().split(":"))) for x in (lo, hi)]
                    db.set_setting(f"hours_{p}", hrs)
                    db.set_setting(f"enabled_{p}", "1" if f.get(f"enabled_{p}") else "0")
                    db.set_setting(f"max_per_day_{p}", str(max(0, min(100, int(f.get(f"max_per_day_{p}", "8"))))))
                    db.set_setting(f"suffix_{p}", f.get(f"suffix_{p}", "").strip())
                db.set_setting("slots", ",".join(f"{h:02d}:{m:02d}" for h, m in schedule.parse_slots(f.get("slots", ""))))
                db.set_setting("yt_privacy", f.get("yt_privacy") if f.get("yt_privacy") in ("public", "unlisted", "private") else "public")
                db.set_setting("schedule_mode", "asap" if f.get("schedule_mode") == "asap" else "slots")
                flash("Saved.")
            except (ValueError, TypeError):
                flash("Not saved: check the time formats (HH:MM, HH:MM-HH:MM).")
            return redirect(url_for("settings"))
        s = {k: db.get_setting(k) for k in config.DEFAULT_SETTINGS}
        conn = {"meta": dict(page=db.get_setting("meta_page_name"), ig=db.get_setting("meta_ig_username") or db.get_setting("meta_ig_id"),
                             expires=(db.get_setting("meta_user_token_expires") or "")[:10], scopes=db.get_setting("meta_scopes"),
                             has=bool(meta.page_token()), app=bool(config.META_APP_ID and config.META_APP_SECRET)),
                "yt": dict(has=bool(db.get_secret("yt_refresh_token")), channel=db.get_setting("yt_channel_title"),
                           app=bool(config.YT_CLIENT_ID and config.YT_CLIENT_SECRET), redirect=f"{config.PUBLIC_BASE_URL}/oauth/youtube/callback")}
        return render_template("settings.html", s=s, conn=conn)

    @app.post("/connect/meta")
    @login_required
    def connect_meta():
        tok = request.form.get("token", "").strip()
        try:
            r = meta.connect(tok)
            msg = f"Meta connected: Page «{r['page']}», Instagram {('@' + r['ig_username']) if r['ig_username'] else r['ig_id'] or '— not linked!'}, user token renews automatically (expires {r['user_token_expires']})."
            if r["missing_scopes"]:
                msg += " MISSING permissions: " + ", ".join(r["missing_scopes"])
            flash(msg)
            worker.refresh_status()
        except PublishError as e:
            flash(f"Meta connection failed: {e}")
        return redirect(url_for("settings"))

    @app.post("/connect/youtube")
    @login_required
    def connect_youtube():
        from .platforms import youtube
        if not (config.YT_CLIENT_ID and config.YT_CLIENT_SECRET):
            flash("Put YT_CLIENT_ID and YT_CLIENT_SECRET in .env first.")
            return redirect(url_for("settings"))
        session["yt_state"] = secrets.token_urlsafe(24)
        return redirect(youtube.auth_url(session["yt_state"]))

    @app.route("/oauth/youtube/callback")
    @login_required
    def yt_callback():
        from .platforms import youtube
        if not hmac.compare_digest(request.args.get("state", ""), session.pop("yt_state", "") or "-"):
            abort(400, "state mismatch")
        if request.args.get("error"):
            flash(f"YouTube connection cancelled: {request.args['error']}")
            return redirect(url_for("settings"))
        try:
            ok, txt = youtube.exchange_code(request.args.get("code", ""))
            flash(f"YouTube connected: {txt}")
            worker.refresh_status()
        except PublishError as e:
            flash(f"YouTube connection failed: {e}")
        return redirect(url_for("settings"))

    @app.post("/check")
    @login_required
    def check():
        worker.refresh_status()
        flash("Platform status refreshed.")
        return redirect(request.referrer or "/")

    return app
