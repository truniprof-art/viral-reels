"""Instagram Reels via the Instagram Graph API (Content Publishing, Facebook Login flavour).
Flow: create REELS container (video_url, or resumable binary upload) -> poll status_code -> media_publish.
The container id is saved first, so after a crash the job resumes the same container instead of making a new post."""
import os
from datetime import datetime, timedelta

from .. import config, db
from . import meta
from .base import AuthError, PermanentError, Platform, TransientError, request, same_text, wait_until


class Instagram(Platform):
    name = "instagram"

    def _token(self):
        return meta.page_token() or meta.user_token()

    def configured(self):
        if not self._token():
            return False, "not connected (Settings → Connect Meta)"
        if not meta.ig_id():
            return False, "no Instagram account linked to the Page (set IG_USER_ID)"
        return True, f"@{db.get_setting('meta_ig_username') or meta.ig_id()}"

    def check(self):
        ok, txt = self.configured()
        if not ok:
            return ok, txt
        me = meta.graph("GET", meta.ig_id(), self._token(), {"fields": "username"})
        try:
            lim = meta.graph("GET", f"{meta.ig_id()}/content_publishing_limit", self._token(), {"fields": "quota_usage,config"})
            d = (lim.get("data") or [{}])[0]
            used = f", API posts last 24 h: {d.get('quota_usage')}/{(d.get('config') or {}).get('quota_total')}"
        except Exception:
            used = ""
        return True, f"@{me.get('username')}{used}"

    def _status(self, cid):
        return meta.graph("GET", cid, self._token(), {"fields": "status_code,status"})

    def publish(self, ctx):
        tok, ig = self._token(), meta.ig_id()
        cid = ctx.session
        if cid:
            try:
                st = self._status(cid).get("status_code")
            except (PermanentError, TransientError):
                st = None
            if st == "PUBLISHED":
                found = self.find_existing(ctx)
                if found:
                    return found
                raise TransientError("container already published but the post is not visible yet")
            if st not in ("FINISHED", "IN_PROGRESS"):
                cid = None                       # expired / error / unknown -> new container
        if not cid:
            cid = self._create(ctx, tok, ig)
        ctx.save(state="processing")
        st = wait_until(lambda: self._done(cid), timeout_s=900, every_s=15)
        if st is None:
            raise TransientError("Instagram is still processing the video", retry_after_s=120)
        if st != "FINISHED":
            ctx.save(session=None)
            detail = self._status(cid).get("status", "")
            raise TransientError(f"container {st}: {detail}")
        ctx.save(state="publishing")
        res = meta.graph("POST", f"{ig}/media_publish", tok, data={"creation_id": cid})
        mid = res["id"]
        try:
            link = meta.graph("GET", mid, tok, {"fields": "permalink"}).get("permalink")
        except Exception:
            link = None
        return mid, link

    def _done(self, cid):
        st = self._status(cid).get("status_code")
        return st if st in ("FINISHED", "ERROR", "EXPIRED", "PUBLISHED") else None

    def _create(self, ctx, tok, ig):
        caption = ctx.texts["caption"]
        data = {"media_type": "REELS", "caption": caption, "share_to_feed": "true"}
        thumb = (ctx.manifest.get("instagram") or {}).get("thumb_offset_ms")
        if thumb is not None:
            data["thumb_offset"] = str(int(thumb))
        use_url = ctx.url and config.env("IG_UPLOAD", "url") == "url"
        if use_url:
            data["video_url"] = ctx.url
        else:
            data["upload_type"] = "resumable"
        res = meta.graph("POST", f"{ig}/media", tok, data=data)
        cid = res["id"]
        ctx.save(session=cid, state="uploading")
        if not use_url:
            size = os.path.getsize(ctx.path)
            up = res.get("uri") or f"https://rupload.facebook.com/ig-api-upload/{config.META_GRAPH_VERSION}/{cid}"
            with open(ctx.path, "rb") as f:
                r = request("POST", up, data=f, headers={"Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(size)},
                            timeout=(20, 900))
            meta.raise_for(r)
        return cid

    def find_existing(self, ctx):
        res = meta.graph("GET", f"{meta.ig_id()}/media", self._token(), {"fields": "id,caption,timestamp,permalink", "limit": 25})
        since = ctx.since - timedelta(minutes=15) if ctx.since else None
        for m in res.get("data", []):
            ts = datetime.strptime(m["timestamp"], "%Y-%m-%dT%H:%M:%S%z") if m.get("timestamp") else None
            if same_text(m.get("caption"), ctx.texts["caption"]) and (since is None or (ts and ts >= since)):
                return m["id"], m.get("permalink")
        return None
