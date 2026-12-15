"""Configuration: reads publisher/.env (no third-party dependency) and the environment.

Secrets live only in .env (static ones: app ids/secrets, panel password) and in the local
SQLite store (tokens obtained by OAuth, which must be refreshable). Nothing is hard-coded.
"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent          # publisher/


def _load_env(path: Path):
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
            v = v[1:-1]
        os.environ.setdefault(k, v)          # real environment wins over the file


_load_env(Path(os.environ.get("AUTOPUB_ENV", ROOT / ".env")))


def env(key, default=None):
    v = os.environ.get(key)
    return default if v is None or v == "" else v


DATA_DIR = Path(env("DATA_DIR", ROOT / "data")).resolve()
DB_PATH = DATA_DIR / "autopub.sqlite3"
VIDEO_DIR = DATA_DIR / "videos"
INBOX_DIR = DATA_DIR / "inbox"
LOG_PATH = DATA_DIR / "autopub.log"

TIMEZONE = env("TIMEZONE", "Europe/Kyiv")
HOST = env("HOST", "127.0.0.1")
PORT = int(env("PORT", "8000"))
PUBLIC_BASE_URL = env("PUBLIC_BASE_URL", f"http://localhost:{PORT}").rstrip("/")
PANEL_PASSWORD = env("PANEL_PASSWORD")
SECRET_KEY = env("SECRET_KEY")

# source of ready videos (manifests written by the generator)
GITHUB_REPO = env("GITHUB_REPO", "truniprof-art/viral-reels")
GITHUB_BRANCH = env("GITHUB_BRANCH", "main")
GITHUB_QUEUE_DIR = env("GITHUB_QUEUE_DIR", "queue")
GITHUB_TOKEN = env("GITHUB_TOKEN")                      # optional: raises the API rate limit / private repos
POLL_SECONDS = int(env("POLL_SECONDS", "120"))
# manifests created before this moment are ignored on first start (avoid publishing the back catalogue)
INGEST_SINCE = env("INGEST_SINCE", "")

# Meta (Facebook Page + Instagram professional account linked to it)
META_APP_ID = env("META_APP_ID")
META_APP_SECRET = env("META_APP_SECRET")
META_GRAPH_VERSION = env("META_GRAPH_VERSION", "v25.0")
FB_PAGE_ID = env("FB_PAGE_ID")
IG_USER_ID = env("IG_USER_ID")

# YouTube (Google Cloud OAuth client, type "Web application")
YT_CLIENT_ID = env("YT_CLIENT_ID")
YT_CLIENT_SECRET = env("YT_CLIENT_SECRET")

MAX_ATTEMPTS = int(env("MAX_ATTEMPTS", "3"))
RETRY_DELAYS_MIN = [int(x) for x in env("RETRY_DELAYS_MIN", "5,20,60").split(",")]
DRY_RUN = env("DRY_RUN", "0") == "1"                     # fake platforms, for testing the whole pipeline

PLATFORMS = ("youtube", "facebook", "instagram")

DEFAULT_SETTINGS = {
    "paused": "0",
    "slots": "09:47,12:47,15:47,19:47,21:47,23:47,01:47,03:47",
    "enabled_youtube": "0",            # every platform starts OFF until it is connected and switched on
    "enabled_facebook": "0",
    "enabled_instagram": "0",
    "max_per_day_youtube": "8",
    "max_per_day_facebook": "8",
    "max_per_day_instagram": "8",
    "hours_youtube": "",               # optional active window, e.g. 07:30-23:00
    "hours_facebook": "",
    "hours_instagram": "",
    "yt_privacy": "public",
    "yt_category_id": "28",            # Science & Technology
    "suffix_youtube": "",
    "suffix_facebook": "New videos daily on Instagram @crush.multiply",
    "suffix_instagram": "",
    "schedule_mode": "slots",          # slots = next free slot; asap = as soon as ingested
}


def ensure_dirs():
    for d in (DATA_DIR, VIDEO_DIR, INBOX_DIR):
        d.mkdir(parents=True, exist_ok=True)
