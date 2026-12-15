"""Shared pieces for platform clients."""
import re
import time

import requests

from .. import logutil


class PublishError(Exception):
    kind = "permanent"

    def __init__(self, msg, retry_after_s=None):
        super().__init__(logutil.redact(str(msg))[:800])
        self.retry_after_s = retry_after_s


class TransientError(PublishError):
    kind = "transient"      # network, 5xx, rate limit, still processing -> retry with backoff


class PermanentError(PublishError):
    kind = "permanent"      # bad video/caption -> stop, needs a human


class AuthError(PublishError):
    kind = "auth"           # token expired / permission missing -> reconnect in the panel


class Ctx:
    """Everything a client needs for one job; save() persists progress (crash recovery)."""
    def __init__(self, job, video, manifest, texts, save, since):
        self.job, self.video, self.manifest, self.texts, self.save, self.since = job, video, manifest, texts, save, since
        self.path = video["local_path"]
        self.url = video["url"]
        self.session = job["session"]


def norm(text):
    return re.sub(r"\s+", " ", (text or "")).strip()


def same_text(a, b):
    a, b = norm(a), norm(b)
    return bool(a) and (a == b or (len(a) > 60 and len(b) > 60 and a[:120] == b[:120]))


def request(method, url, **kw):
    kw.setdefault("timeout", (20, 300))
    try:
        return requests.request(method, url, **kw)
    except requests.RequestException as e:
        raise TransientError(f"network: {e.__class__.__name__}: {e}")


def wait_until(check, timeout_s, every_s=10):
    """Poll check() until it returns a truthy value or the time runs out (returns None)."""
    end = time.monotonic() + timeout_s
    while True:
        r = check()
        if r:
            return r
        if time.monotonic() > end:
            return None
        time.sleep(every_s)


class Platform:
    name = "base"

    def configured(self):
        """(bool, human text) — credentials present?"""
        raise NotImplementedError

    def check(self):
        """(bool, human text) — live call to verify the token works."""
        raise NotImplementedError

    def publish(self, ctx):
        """Publish, return (remote_id, remote_url). Must call ctx.save(session=...) as soon as an id exists."""
        raise NotImplementedError

    def find_existing(self, ctx):
        """Return (remote_id, remote_url) if this video is already live on the platform, else None."""
        return None
