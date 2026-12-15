"""Logging with secret redaction: tokens never reach the log file, the events table or the panel."""
import logging
import re
import threading
from logging.handlers import RotatingFileHandler

from . import config

_secrets = set()
_lock = threading.Lock()
_PATTERNS = [
    re.compile(r"((?<![A-Za-z_])(?:access_token|refresh_token|client_secret|fb_exchange_token|code|input_token)[\"']?\s*[=:]\s*[\"']?)([^&\s\"',}]+)", re.I),
    re.compile(r"(Authorization:?\s*(?:OAuth|Bearer)\s+)([A-Za-z0-9._\-]+)", re.I),
    re.compile(r"\b(EAA[A-Za-z0-9]{20,})"),          # Meta tokens
    re.compile(r"\b(ya29\.[A-Za-z0-9._\-]{20,})"),   # Google access tokens
    re.compile(r"\b(1//[A-Za-z0-9._\-]{20,})"),      # Google refresh tokens
    re.compile(r"\b(sk_[A-Za-z0-9]{20,})"),
    re.compile(r"\b(gh[pousr]_[A-Za-z0-9]{20,})"),
]


def register_secret(value):
    if value and len(value) >= 8:
        with _lock:
            _secrets.add(value)


def redact(text):
    if not text:
        return text
    with _lock:
        for s in _secrets:
            text = text.replace(s, "***")
    for p in _PATTERNS:
        text = p.sub(r"\1***", text) if p.groups == 2 else p.sub("***", text)
    return text


class _Redact(logging.Filter):
    def filter(self, record):
        record.msg = redact(record.getMessage())
        record.args = ()
        return True


log = logging.getLogger("autopub")


def setup():
    if log.handlers:
        return
    config.ensure_dirs()
    log.setLevel(logging.INFO)
    log.propagate = False
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    for h in (RotatingFileHandler(config.LOG_PATH, maxBytes=2_000_000, backupCount=5, encoding="utf-8"), logging.StreamHandler()):
        h.setFormatter(fmt)
        h.addFilter(_Redact())
        log.addHandler(h)
    for k in ("META_APP_SECRET", "YT_CLIENT_SECRET", "PANEL_PASSWORD", "SECRET_KEY", "GITHUB_TOKEN"):
        register_secret(config.env(k))
