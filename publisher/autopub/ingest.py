"""Finds ready videos and puts them in the queue.

Sources:
  1. GitHub: <repo>/<queue dir> on <branch> — one JSON manifest per finished video (written by the generator).
  2. Local inbox: data/inbox/<name>.json (+ the mp4 next to it, or a URL inside) — for any other producer.
A video is downloaded once, its sha256 checked, then inserted together with its per-platform jobs in ONE
transaction. The UNIQUE name means a restart or a second poll can never queue it twice."""
import hashlib
import json
import os
import shutil
from datetime import timedelta
from pathlib import Path

import requests

from . import config, db, manifest as mf, schedule

UA = {"User-Agent": "autopub/1.0"}
MAX_BYTES = 1_000_000_000


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _gh_headers():
    h = dict(UA, Accept="application/vnd.github+json")
    if config.GITHUB_TOKEN:
        h["Authorization"] = f"Bearer {config.GITHUB_TOKEN}"
    return h


def _known(name):
    return db.q1("SELECT 1 FROM videos WHERE name=?", (name,)) or db.q1("SELECT 1 FROM seen_manifests WHERE name=?", (name,))


def _reject(name, note):
    db.run("INSERT OR IGNORE INTO seen_manifests(name, seen_at, note) VALUES (?, ?, ?)", (name, db.now_iso(), note))
    db.event(f"manifest {name} ignored: {note}", "warn")


def download(url, dest: Path, expect_sha=None):
    tmp = dest.with_suffix(dest.suffix + ".part")
    with requests.get(url, headers=UA, stream=True, timeout=(15, 120)) as r:
        r.raise_for_status()
        n = 0
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                n += len(chunk)
                if n > MAX_BYTES:
                    raise ValueError("video larger than 1 GB")
                f.write(chunk)
    digest = sha256_file(tmp)
    if expect_sha and digest != expect_sha:
        tmp.unlink(missing_ok=True)
        raise ValueError(f"sha256 mismatch (got {digest[:12]}…, expected {expect_sha[:12]}…)")
    os.replace(tmp, dest)
    return digest


def add_video(m, source, local_path, digest):
    """Insert video + jobs atomically. Returns video id or None if it already exists."""
    name = m["name"]
    if m.get("publish_at"):
        when = schedule.parse(m["publish_at"])
    elif db.get_setting("schedule_mode") == "asap":
        when = schedule.local_now() + timedelta(seconds=30)
    else:
        when = schedule.next_free_slot()
    with db.tx() as c:
        if c.execute("SELECT 1 FROM videos WHERE name=?", (name,)).fetchone():
            return None
        cur = c.execute(
            "INSERT INTO videos(name, source, url, local_path, sha256, manifest, created_at, scheduled_at, ingested_at) VALUES (?,?,?,?,?,?,?,?,?)",
            (name, source, m["video"].get("url"), str(local_path), digest, json.dumps(m, ensure_ascii=False),
             m.get("created_at") or db.now_iso(), schedule.utc(when), db.now_iso()))
        vid = cur.lastrowid
        done = m.get("already_published") or {}
        for p in config.PLATFORMS:
            if done.get(p):
                c.execute("INSERT INTO jobs(video_id, platform, state, remote_id, updated_at, published_at, last_error) VALUES (?,?,?,?,?,?,?)",
                          (vid, p, "published", str(done[p]), db.now_iso(), db.now_iso(), "published before this system (imported)"))
            else:
                c.execute("INSERT INTO jobs(video_id, platform, state, next_try_at, updated_at) VALUES (?,?,?,?,?)",
                          (vid, p, "waiting", schedule.utc(when), db.now_iso()))
    db.event(f"queued {name} for {when.astimezone(schedule.TZ):%Y-%m-%d %H:%M}", video_id=vid)
    return vid


def _too_old(m):
    if not config.INGEST_SINCE or not m.get("created_at"):
        return False
    try:
        return schedule.parse(m["created_at"]) < schedule.parse(config.INGEST_SINCE)
    except ValueError:
        return False


def ingest_manifest(m, source, local_video=None):
    mf.validate(m)
    if _known(m["name"]):
        return None
    if _too_old(m):
        _reject(m["name"], "created before INGEST_SINCE")
        return None
    dest = config.VIDEO_DIR / m["video"]["file"]
    if local_video:
        tmp = dest.with_suffix(".part")
        shutil.copyfile(local_video, tmp)
        digest = sha256_file(tmp)
        if m["video"].get("sha256") and digest != m["video"]["sha256"]:
            tmp.unlink(missing_ok=True)
            raise ValueError("sha256 mismatch")
        os.replace(tmp, dest)
    elif dest.exists() and m["video"].get("sha256") and sha256_file(dest) == m["video"]["sha256"]:
        digest = m["video"]["sha256"]
    else:
        digest = download(m["video"]["url"], dest, m["video"].get("sha256"))
    return add_video(m, source, dest, digest)


def poll_github():
    url = f"https://api.github.com/repos/{config.GITHUB_REPO}/contents/{config.GITHUB_QUEUE_DIR}?ref={config.GITHUB_BRANCH}"
    r = requests.get(url, headers=_gh_headers(), timeout=30)
    if r.status_code == 404:
        return 0
    r.raise_for_status()
    added = 0
    for item in sorted(r.json(), key=lambda x: x["name"]):
        if item.get("type") != "file" or not item["name"].endswith(".json"):
            continue
        name = item["name"][:-5]
        if _known(name):
            continue
        try:
            raw = requests.get(item["download_url"], headers=UA, timeout=30)
            raw.raise_for_status()
            m = raw.json()
        except (requests.RequestException, ValueError) as e:
            db.event(f"manifest {name}: fetch failed, will retry ({e})", "warn")
            continue
        try:
            if m.get("name") != name:
                raise mf.ManifestError("file name and manifest name differ")
            if ingest_manifest(m, "github"):
                added += 1
        except mf.ManifestError as e:
            _reject(name, str(e))
        except Exception as e:                 # network / sha / media not pushed yet -> retry next poll
            db.event(f"manifest {name}: video not ready, will retry ({e})", "warn")
    return added


def poll_inbox():
    added = 0
    for jf in sorted(config.INBOX_DIR.glob("*.json")):
        try:
            m = json.loads(jf.read_text(encoding="utf-8"))
            local = config.INBOX_DIR / m.get("video", {}).get("file", "")
            vid = ingest_manifest(m, "inbox", local if local.is_file() else None)
            added += 1 if vid else 0
            done = config.INBOX_DIR / "done"
            done.mkdir(exist_ok=True)
            os.replace(jf, done / jf.name)
            if local.is_file():
                os.replace(local, done / local.name)
        except mf.ManifestError as e:
            db.event(f"inbox {jf.name} rejected: {e}", "warn")
            bad = config.INBOX_DIR / "rejected"; bad.mkdir(exist_ok=True); os.replace(jf, bad / jf.name)
        except Exception as e:
            db.event(f"inbox {jf.name}: will retry ({e})", "warn")
    return added


def poll_all():
    n = 0
    if config.GITHUB_REPO:
        try:
            n += poll_github()
        except requests.RequestException as e:
            db.event(f"GitHub poll failed, will retry: {e}", "warn")
    n += poll_inbox()
    db.set_setting("last_poll", db.now_iso())
    return n
