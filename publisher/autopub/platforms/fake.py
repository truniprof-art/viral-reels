"""Fake platform for DRY_RUN=1 and the tests: behaves like a real API (ids, sessions, failures) without network.
Behaviour knobs (class attributes, set by tests):
  fail_times: raise TransientError this many times first
  fail_kind:  'transient' | 'permanent' | 'auth'
  crash_after_publish: simulate the process dying right after the platform accepted the post"""
import itertools

from .base import AuthError, PermanentError, Platform, TransientError, same_text

_ids = itertools.count(1000)


class Crash(BaseException):
    """Simulated power loss (not an Exception, so the worker cannot catch it)."""


class Fake(Platform):
    def __init__(self, name):
        self.name = name
        self.posts = []               # what is "live" on the platform
        self.fail_times = 0
        self.fail_kind = "transient"
        self.crash_after_publish = False
        self.calls = 0

    def configured(self):
        return True, f"fake {self.name}"

    def check(self):
        return True, f"fake {self.name} ok"

    def _text(self, ctx):
        return ctx.texts.get("caption") or ctx.texts.get("description") or ctx.texts.get("title")

    def publish(self, ctx):
        self.calls += 1
        ctx.save(session=f"sess-{self.name}-{ctx.job['id']}", state="uploading")
        if self.fail_times > 0:
            self.fail_times -= 1
            raise {"transient": TransientError, "permanent": PermanentError, "auth": AuthError}[self.fail_kind](f"simulated {self.fail_kind}")
        pid = f"{self.name}-{next(_ids)}"
        self.posts.append((pid, self._text(ctx)))
        if self.crash_after_publish:
            self.crash_after_publish = False
            raise Crash()
        return pid, f"https://example.invalid/{self.name}/{pid}"

    def find_existing(self, ctx):
        for pid, text in self.posts:
            if same_text(text, self._text(ctx)):
                return pid, f"https://example.invalid/{self.name}/{pid}"
        return None
