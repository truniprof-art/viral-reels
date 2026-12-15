"""End-to-end tests with fake platforms: python -m unittest discover -s tests -v   (from publisher/)"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="autopub-test-")
os.environ.update(DATA_DIR=TMP, GITHUB_REPO="", DRY_RUN="1", PANEL_PASSWORD="pw-test-123", SECRET_KEY="k" * 32,
                  AUTOPUB_ENV=os.path.join(TMP, "none.env"), MAX_ATTEMPTS="3")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from autopub import config, db, ingest, worker  # noqa: E402
from autopub.platforms.fake import Crash, Fake  # noqa: E402


def past(job_ids=None):
    db.run("UPDATE jobs SET next_try_at='2000-01-01T00:00:00+00:00' WHERE state IN ('waiting','retry')")


class Base(unittest.TestCase):
    def setUp(self):
        shutil.rmtree(TMP, ignore_errors=True)
        db.reset_for_tests(Path(TMP) / "t.sqlite3")
        config.ensure_dirs()
        self.f = {p: Fake(p) for p in config.PLATFORMS}
        worker.set_registry(self.f)
        for p in config.PLATFORMS:
            db.set_setting(f"enabled_{p}", "1")
        self.n = 0

    def drop(self, name=None, already=None, caption=None):
        self.n += 1
        name = name or f"r_test_{self.n}"
        (config.INBOX_DIR / f"{name}.mp4").write_bytes(os.urandom(2048))
        m = {"version": 1, "name": name, "episode": 100 + self.n, "video": {"file": f"{name}.mp4", "url": f"https://example.invalid/{name}.mp4"},
             "instagram": {"caption": caption or f"Episode {100 + self.n} — test video {name}. A question?\n\n#physics"},
             "youtube": {"title": f"Test {name} | Ep {100 + self.n} #shorts", "description": "d", "tags": ["a"]}}
        if already:
            m["already_published"] = already
        (config.INBOX_DIR / f"{name}.json").write_text(json.dumps(m))
        return name

    def jobs(self, name):
        return {j["platform"]: j for j in db.q("SELECT j.* FROM jobs j JOIN videos v ON v.id=j.video_id WHERE v.name=?", (name,))}

    def total_posts(self):
        return {p: len(f.posts) for p, f in self.f.items()}


class T(Base):
    def test_ingest_once(self):
        n = self.drop("r_a")
        self.assertEqual(ingest.poll_all(), 1)
        self.drop("r_a")                      # same name dropped again
        self.assertEqual(ingest.poll_all(), 0)
        self.assertEqual(len(self.jobs(n)), 3)
        self.assertEqual(db.q1("SELECT COUNT(*) n FROM videos")["n"], 1)

    def test_publish_all_three_once(self):
        n = self.drop(); ingest.poll_all(); past()
        worker.process_due(); worker.process_due()
        self.assertTrue(all(j["state"] == "published" for j in self.jobs(n).values()))
        self.assertEqual(self.total_posts(), {"youtube": 1, "facebook": 1, "instagram": 1})

    def test_partial_failure_does_not_repost_others(self):
        n = self.drop(); ingest.poll_all(); past()
        self.f["facebook"].fail_times, self.f["facebook"].fail_kind = 1, "permanent"
        worker.process_due()
        j = self.jobs(n)
        self.assertEqual(j["facebook"]["state"], "failed")
        self.assertEqual(j["youtube"]["state"], "published")
        worker.retry_job(j["facebook"]["id"]); worker.process_due()
        self.assertEqual(self.jobs(n)["facebook"]["state"], "published")
        self.assertEqual(self.total_posts(), {"youtube": 1, "facebook": 1, "instagram": 1})

    def test_transient_retries_then_succeeds(self):
        n = self.drop(); ingest.poll_all(); past()
        self.f["youtube"].fail_times = 2
        worker.process_due()
        self.assertEqual(self.jobs(n)["youtube"]["state"], "retry")
        past(); worker.process_due(); past(); worker.process_due()
        j = self.jobs(n)["youtube"]
        self.assertEqual((j["state"], j["attempts"]), ("published", 3))
        self.assertEqual(len(self.f["youtube"].posts), 1)

    def test_attempts_are_limited(self):
        n = self.drop(); ingest.poll_all(); past()
        self.f["youtube"].fail_times = 10
        for _ in range(5):
            past(); worker.process_due()
        j = self.jobs(n)["youtube"]
        self.assertEqual((j["state"], j["attempts"]), ("failed", 3))

    def test_crash_after_platform_accepted_no_duplicate(self):
        n = self.drop(); ingest.poll_all(); past()
        self.f["instagram"].crash_after_publish = True
        with self.assertRaises(Crash):
            worker.process_due()              # "power cut" right after Instagram accepted the post
        self.assertEqual(self.jobs(n)["instagram"]["state"], "uploading")
        worker.recover()                      # restart
        worker.process_due(); worker.process_due()
        self.assertEqual(self.jobs(n)["instagram"]["state"], "published")
        self.assertEqual(len(self.f["instagram"].posts), 1, "must not post twice after a crash")
        self.assertEqual(self.total_posts(), {"youtube": 1, "facebook": 1, "instagram": 1})

    def test_already_published_is_never_reposted(self):
        n = self.drop(already={"instagram": "18184519075449710", "facebook": "x_1"}); ingest.poll_all(); past()
        worker.process_due()
        j = self.jobs(n)
        self.assertEqual(j["instagram"]["remote_id"], "18184519075449710")
        self.assertEqual(self.total_posts(), {"youtube": 1, "facebook": 0, "instagram": 0})

    def test_disabled_platform_skipped_then_retry(self):
        db.set_setting("enabled_youtube", "0")
        n = self.drop(); ingest.poll_all(); past(); worker.process_due()
        self.assertEqual(self.jobs(n)["youtube"]["state"], "skipped")
        db.set_setting("enabled_youtube", "1")
        worker.retry_job(self.jobs(n)["youtube"]["id"]); worker.process_due()
        self.assertEqual(self.jobs(n)["youtube"]["state"], "published")

    def test_auth_error_needs_attention(self):
        n = self.drop(); ingest.poll_all(); past()
        self.f["facebook"].fail_times, self.f["facebook"].fail_kind = 1, "auth"
        worker.process_due()
        self.assertEqual(self.jobs(n)["facebook"]["state"], "needs_attention")

    def test_changed_file_blocks_publish(self):
        n = self.drop(); ingest.poll_all(); past()
        Path(db.q1("SELECT local_path FROM videos WHERE name=?", (n,))["local_path"]).write_bytes(b"corrupt")
        worker.process_due()
        self.assertTrue(all(j["state"] == "needs_attention" for j in self.jobs(n).values()))
        self.assertEqual(sum(self.total_posts().values()), 0)

    def test_pause(self):
        n = self.drop(); ingest.poll_all(); past()
        worker.set_paused(True); worker.process_due()
        self.assertEqual(sum(self.total_posts().values()), 0)
        worker.set_paused(False)

    def test_each_video_gets_its_own_slot(self):
        a, b = self.drop(), self.drop(); ingest.poll_all()
        s = [r["scheduled_at"] for r in db.q("SELECT scheduled_at FROM videos")]
        self.assertEqual(len(set(s)), 2)

    def test_daily_cap(self):
        db.set_setting("max_per_day_youtube", "1")
        a, b = self.drop(), self.drop(); ingest.poll_all(); past(); worker.process_due()
        states = sorted(j["state"] for n in (a, b) for p, j in self.jobs(n).items() if p == "youtube")
        self.assertEqual(states, ["published", "waiting"])

    def test_bad_manifest_rejected(self):
        (config.INBOX_DIR / "bad.json").write_text(json.dumps({"version": 1, "name": "../x"}))
        ingest.poll_all()
        self.assertTrue((config.INBOX_DIR / "rejected" / "bad.json").exists())


class Web(Base):
    def test_login_csrf_and_pages(self):
        from autopub.web import create_app
        app = create_app(); c = app.test_client()
        self.assertEqual(c.get("/").status_code, 302)
        c.get("/login")
        with c.session_transaction() as s:
            tok = s["csrf"]
        self.assertEqual(c.post("/login", data={"password": "nope", "csrf": tok}).status_code, 200)
        r = c.post("/login", data={"password": "pw-test-123", "csrf": tok})
        self.assertEqual(r.status_code, 302)
        self.drop(); ingest.poll_all()
        for url in ("/", "/history", "/calendar", "/log", "/settings", "/video/1"):
            r = c.get(url)
            self.assertEqual(r.status_code, 200, url)
            self.assertNotIn(b"pw-test-123", r.data)
        self.assertEqual(c.post("/pause", data={"on": "1"}).status_code, 400)   # no CSRF token
        with c.session_transaction() as s:
            tok = s["csrf"]
        c.post("/pause", data={"on": "1", "csrf": tok})
        self.assertEqual(db.get_setting("paused"), "1")


class Redaction(unittest.TestCase):
    def test_tokens_hidden(self):
        from autopub import logutil
        s = logutil.redact("POST x?access_token=EAABsecret123 Authorization: Bearer ya29.abcdefghijklmnopqrstuvwxyz")
        self.assertNotIn("EAABsecret123", s); self.assertNotIn("ya29.abc", s)


if __name__ == "__main__":
    unittest.main()
