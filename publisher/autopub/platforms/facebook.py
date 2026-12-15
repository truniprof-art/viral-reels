"""Facebook Page Reels via the Graph API Reels Publishing flow:
POST /{page}/video_reels upload_phase=start -> binary upload to rupload.facebook.com -> upload_phase=finish (PUBLISHED)
-> poll /{video_id}?fields=status. The video_id is saved right after "start" for crash recovery."""
import os
from datetime import datetime, timedelta

from .. import config
from . import meta
from .base import PermanentError, Platform, TransientError, request, same_text, wait_until


def _phase(st, name):
    return ((st or {}).get(f"{name}_phase") or {}).get("status")


class Facebook(Platform):
    name = "facebook"

    def configured(self):
        if not meta.page_token():
            return False, "not connected (Settings → Connect Meta)"
        return True, meta.db.get_setting("meta_page_name") or meta.page_id()

    def check(self):
        ok, txt = self.configured()
        if not ok:
            return ok, txt
        me = meta.graph("GET", meta.page_id(), meta.page_token(), {"fields": "name,followers_count"})
        return True, f"{me.get('name')} · {me.get('followers_count', '?')} followers"

    def _status(self, vid):
        return meta.graph("GET", vid, meta.page_token(), {"fields": "status,permalink_url"})

    def publish(self, ctx):
        tok, page = meta.page_token(), meta.page_id()
        vid = ctx.session
        if vid:
            try:
                st = self._status(vid).get("status") or {}
            except (PermanentError, TransientError):
                st = None
            if st and _phase(st, "publishing") == "complete":
                return vid, f"https://www.facebook.com/reel/{vid}"
            if not st or _phase(st, "uploading") != "complete":
                vid = None                       # half-uploaded session -> start clean
        if not vid:
            res = meta.graph("POST", f"{page}/video_reels", tok, data={"upload_phase": "start"})
            vid = res["video_id"]
            ctx.save(session=vid, state="uploading")
            size = os.path.getsize(ctx.path)
            up = res.get("upload_url") or f"https://rupload.facebook.com/video-upload/{config.META_GRAPH_VERSION}/{vid}"
            with open(ctx.path, "rb") as f:
                r = request("POST", up, data=f, timeout=(20, 900), headers={
                    "Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(size),
                    "Content-Type": "application/octet-stream"})
            body = meta.raise_for(r)
            if not body.get("success", True):
                raise TransientError(f"upload not accepted: {body}")
        ctx.save(state="publishing")
        meta.graph("POST", f"{page}/video_reels", tok, data={
            "upload_phase": "finish", "video_id": vid, "video_state": "PUBLISHED", "description": ctx.texts["description"]})
        ctx.save(state="processing")

        def done():
            s = self._status(vid)
            st = s.get("status") or {}
            if st.get("video_status") == "error" or "error" in (_phase(st, "processing"), _phase(st, "publishing")):
                return ("error", st)
            if _phase(st, "publishing") == "complete" or st.get("video_status") in ("ready", "published"):
                return ("ok", s.get("permalink_url"))
            return None
        r = wait_until(done, timeout_s=600, every_s=15)
        if r is None:
            raise TransientError("Facebook is still processing the reel", retry_after_s=120)
        if r[0] == "error":
            raise PermanentError(f"Facebook rejected the video: {r[1]}")
        link = r[1]
        if link and link.startswith("/"):
            link = "https://www.facebook.com" + link
        return vid, link or f"https://www.facebook.com/reel/{vid}"

    def find_existing(self, ctx):
        since = ctx.since - timedelta(minutes=15) if ctx.since else None
        for edge, fields in (("video_reels", "id,description,created_time,permalink_url"),
                             ("videos", "id,description,created_time,permalink_url")):
            try:
                res = meta.graph("GET", f"{meta.page_id()}/{edge}", meta.page_token(), {"fields": fields, "limit": 25})
            except PermanentError:
                continue
            for v in res.get("data", []):
                ts = datetime.strptime(v["created_time"], "%Y-%m-%dT%H:%M:%S%z") if v.get("created_time") else None
                if same_text(v.get("description"), ctx.texts["description"]) and (since is None or (ts and ts >= since)):
                    link = v.get("permalink_url")
                    if link and link.startswith("/"):
                        link = "https://www.facebook.com" + link
                    return v["id"], link
        return None
