"""YouTube Shorts via YouTube Data API v3 (videos.insert, resumable upload, OAuth 2.0).
A vertical video up to 3 minutes is shown as a Short automatically; '#shorts' in the title/description helps.
The resumable session URL is saved before the bytes go up: after a crash the upload resumes from the last
byte YouTube confirmed, so the same video is never inserted twice."""
import json
import os
import time
from datetime import datetime, timedelta
from urllib.parse import urlencode

from .. import config, db
from .base import AuthError, PermanentError, Platform, TransientError, request, same_text

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
API = "https://www.googleapis.com/youtube/v3"
UPLOAD = "https://www.googleapis.com/upload/youtube/v3/videos"
SCOPES = "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly"
CHUNK = 8 * 1024 * 1024       # multiple of 256 KiB


def redirect_uri():
    return f"{config.PUBLIC_BASE_URL}/oauth/youtube/callback"


def auth_url(state):
    return AUTH_URL + "?" + urlencode({
        "client_id": config.YT_CLIENT_ID, "redirect_uri": redirect_uri(), "response_type": "code",
        "scope": SCOPES, "access_type": "offline", "prompt": "consent", "include_granted_scopes": "true", "state": state})


def exchange_code(code):
    r = request("POST", TOKEN_URL, data={
        "code": code, "client_id": config.YT_CLIENT_ID, "client_secret": config.YT_CLIENT_SECRET,
        "redirect_uri": redirect_uri(), "grant_type": "authorization_code"})
    body = r.json() if r.content else {}
    if r.status_code != 200 or "refresh_token" not in body:
        raise AuthError(f"token exchange failed: {body.get('error')} {body.get('error_description', '')}")
    db.set_secret("yt_refresh_token", body["refresh_token"])
    _cache.clear()
    return YouTube().check()


_cache = {}


def _err(r):
    try:
        e = r.json().get("error", {})
    except ValueError:
        e = {}
    reasons = [x.get("reason") for x in (e.get("errors") or []) if isinstance(x, dict)]
    msg = f"HTTP {r.status_code} {','.join(filter(None, reasons))}: {e.get('message', r.text[:300]) if isinstance(e, dict) else e}"
    if r.status_code == 401:
        return AuthError(msg)
    if r.status_code in (429, 500, 502, 503, 504) or any(x in ("rateLimitExceeded", "userRateLimitExceeded", "backendError") for x in reasons):
        return TransientError(msg)
    if any(x in ("quotaExceeded", "uploadLimitExceeded", "dailyLimitExceeded") for x in reasons):
        return TransientError(msg + " (daily limit — will retry later)", retry_after_s=3 * 3600)
    if r.status_code == 403 and any(x in ("forbidden", "insufficientPermissions", "youtubeSignupRequired") for x in reasons):
        return AuthError(msg)
    return PermanentError(msg)


class YouTube(Platform):
    name = "youtube"

    def configured(self):
        if not (config.YT_CLIENT_ID and config.YT_CLIENT_SECRET):
            return False, "YT_CLIENT_ID / YT_CLIENT_SECRET missing in .env"
        if not db.get_secret("yt_refresh_token"):
            return False, "not connected (Settings → Connect YouTube)"
        return True, db.get_setting("yt_channel_title") or "connected"

    def _access(self, force=False):
        if not force and _cache.get("exp", 0) > time.time() + 60:
            return _cache["tok"]
        rt = db.get_secret("yt_refresh_token")
        if not rt:
            raise AuthError("YouTube not connected")
        r = request("POST", TOKEN_URL, data={"client_id": config.YT_CLIENT_ID, "client_secret": config.YT_CLIENT_SECRET,
                                             "refresh_token": rt, "grant_type": "refresh_token"})
        body = r.json() if r.content else {}
        if r.status_code != 200:
            if body.get("error") in ("invalid_grant", "unauthorized_client", "invalid_client"):
                raise AuthError(f"YouTube token refresh failed: {body.get('error')} — reconnect YouTube in Settings "
                                "(if this repeats every 7 days, switch the OAuth consent screen to 'In production')")
            raise TransientError(f"token refresh HTTP {r.status_code}")
        _cache.update(tok=body["access_token"], exp=time.time() + int(body.get("expires_in", 3600)))
        if body.get("refresh_token"):
            db.set_secret("yt_refresh_token", body["refresh_token"])
        db.secret_meta("yt_refresh_token")
        from .. import logutil
        logutil.register_secret(body["access_token"])
        return _cache["tok"]

    def _get(self, path, params):
        for attempt in (0, 1):
            r = request("GET", f"{API}/{path}", params=params, headers={"Authorization": f"Bearer {self._access(force=attempt == 1)}"})
            if r.status_code == 401 and attempt == 0:
                continue
            if r.status_code >= 400:
                raise _err(r)
            return r.json()

    def check(self):
        ok, txt = self.configured()
        if not ok:
            return ok, txt
        ch = self._get("channels", {"part": "snippet,contentDetails,statistics", "mine": "true"})
        items = ch.get("items") or []
        if not items:
            raise AuthError("this Google account has no YouTube channel")
        it = items[0]
        db.set_setting("yt_channel_title", it["snippet"]["title"])
        db.set_setting("yt_uploads_playlist", it["contentDetails"]["relatedPlaylists"]["uploads"])
        subs = it.get("statistics", {}).get("subscriberCount", "?")
        return True, f"{it['snippet']['title']} · {subs} subscribers"

    # ---------- upload ----------
    def _body(self, ctx):
        t = ctx.texts
        status = {"privacyStatus": db.get_setting("yt_privacy") or "public", "selfDeclaredMadeForKids": False}
        return {"snippet": {"title": t["title"], "description": t["description"], "tags": t["tags"],
                            "categoryId": db.get_setting("yt_category_id") or "28"},
                "status": status}

    def _new_session(self, ctx, size):
        r = request("POST", UPLOAD, params={"uploadType": "resumable", "part": "snippet,status"},
                    data=json.dumps(self._body(ctx)),
                    headers={"Authorization": f"Bearer {self._access()}", "Content-Type": "application/json; charset=UTF-8",
                             "X-Upload-Content-Length": str(size), "X-Upload-Content-Type": "video/mp4"})
        if r.status_code >= 400:
            raise _err(r)
        loc = r.headers.get("Location")
        if not loc:
            raise TransientError("no upload session URL returned")
        return loc

    def _probe(self, loc, size):
        """-> ('done', json) | ('resume', offset) | ('gone', None)"""
        r = request("PUT", loc, headers={"Authorization": f"Bearer {self._access()}", "Content-Length": "0",
                                         "Content-Range": f"bytes */{size}"})
        if r.status_code in (200, 201):
            return "done", r.json()
        if r.status_code == 308:
            rng = r.headers.get("Range")
            return "resume", (int(rng.split("-")[1]) + 1 if rng else 0)
        if r.status_code in (404, 410):
            return "gone", None
        raise _err(r)

    def publish(self, ctx):
        size = os.path.getsize(ctx.path)
        loc, offset = ctx.session, 0
        if loc:
            kind, val = self._probe(loc, size)
            if kind == "done":
                return val["id"], f"https://youtube.com/shorts/{val['id']}"
            if kind == "resume":
                offset = val
            else:
                found = self.find_existing(ctx)
                if found:
                    return found
                loc = None
        if not loc:
            loc = self._new_session(ctx, size)
            ctx.save(session=loc, state="uploading")
        with open(ctx.path, "rb") as f:
            while True:
                f.seek(offset)
                chunk = f.read(CHUNK)
                end = offset + len(chunk) - 1
                r = request("PUT", loc, data=chunk, timeout=(20, 600), headers={
                    "Authorization": f"Bearer {self._access()}", "Content-Length": str(len(chunk)),
                    "Content-Range": f"bytes {offset}-{end}/{size}"})
                if r.status_code in (200, 201):
                    vid = r.json()["id"]
                    return vid, f"https://youtube.com/shorts/{vid}"
                if r.status_code == 308:
                    rng = r.headers.get("Range")
                    offset = int(rng.split("-")[1]) + 1 if rng else 0
                    continue
                if r.status_code in (404, 410):
                    ctx.save(session=None)
                    raise TransientError("upload session expired, will start a new one")
                raise _err(r)

    def find_existing(self, ctx):
        pl = db.get_setting("yt_uploads_playlist")
        if not pl:
            self.check()
            pl = db.get_setting("yt_uploads_playlist")
        res = self._get("playlistItems", {"part": "snippet", "playlistId": pl, "maxResults": 25})
        since = ctx.since - timedelta(minutes=15) if ctx.since else None
        for it in res.get("items", []):
            sn = it["snippet"]
            ts = datetime.fromisoformat(sn["publishedAt"].replace("Z", "+00:00")) if sn.get("publishedAt") else None
            if same_text(sn.get("title"), ctx.texts["title"]) and (since is None or (ts and ts >= since)):
                vid = sn["resourceId"]["videoId"]
                return vid, f"https://youtube.com/shorts/{vid}"
        return None
