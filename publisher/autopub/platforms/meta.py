"""Meta Graph API helper + token handling for the Facebook Page and the linked Instagram account.

Token flow (done once from the panel, Settings -> Connect Meta):
  short-lived User token (Graph API Explorer, your own app) -> long-lived User token (60 days, auto-renewed)
  -> Page token from /me/accounts (does not expire while the user token is valid and you stay Page admin)."""
import time
from datetime import datetime, timedelta, timezone

from .. import config, db
from .base import AuthError, PermanentError, TransientError, request

RATE_CODES = {4, 17, 32, 341, 368, 613, 80001, 80002, 80004, 80005}
AUTH_CODES = {102, 190, 10, 3}


def base_url():
    return f"https://graph.facebook.com/{config.META_GRAPH_VERSION}"


def raise_for(resp):
    try:
        body = resp.json()
    except ValueError:
        body = {}
    if resp.status_code < 400 and "error" not in body:
        return body
    err = body.get("error") or {}
    code, sub = err.get("code"), err.get("error_subcode")
    msg = f"HTTP {resp.status_code} code={code} sub={sub}: {err.get('error_user_msg') or err.get('message') or resp.text[:300]}"
    if code in AUTH_CODES or (isinstance(code, int) and 200 <= code < 300) or resp.status_code == 401:
        raise AuthError(msg)
    if code in RATE_CODES or err.get("is_transient") or resp.status_code >= 500 or code in (1, 2, 9007):
        raise TransientError(msg)
    if code == 9 and sub == 2207042:          # IG publishing limit reached
        raise TransientError(msg, retry_after_s=3600)
    raise PermanentError(msg)


def graph(method, path, token, params=None, data=None, timeout=(20, 120)):
    params = dict(params or {})
    if method == "GET":
        params["access_token"] = token
        r = request("GET", f"{base_url()}/{path.lstrip('/')}", params=params, timeout=timeout)
    else:
        data = dict(data or {})
        data["access_token"] = token
        r = request(method, f"{base_url()}/{path.lstrip('/')}", params=params, data=data, timeout=timeout)
    return raise_for(r)


def page_id():
    return db.get_setting("meta_page_id") or config.FB_PAGE_ID


def ig_id():
    return db.get_setting("meta_ig_id") or config.IG_USER_ID


def page_token():
    return db.get_secret("meta_page_token")


def user_token():
    return db.get_secret("meta_user_token")


def connect(short_user_token):
    """Exchange a short-lived user token; store long-lived user + page tokens. Returns a summary (no tokens)."""
    if not (config.META_APP_ID and config.META_APP_SECRET):
        raise PermanentError("META_APP_ID / META_APP_SECRET missing in .env")
    r = request("GET", f"{base_url()}/oauth/access_token", params={
        "grant_type": "fb_exchange_token", "client_id": config.META_APP_ID,
        "client_secret": config.META_APP_SECRET, "fb_exchange_token": short_user_token.strip()})
    body = raise_for(r)
    long_user = body["access_token"]
    expires = datetime.now(timezone.utc) + timedelta(seconds=int(body.get("expires_in", 60 * 86400)))
    pages = graph("GET", "me/accounts", long_user, {"fields": "id,name,access_token,instagram_business_account{id,username}", "limit": 100})
    rows = pages.get("data", [])
    want = config.FB_PAGE_ID
    page = next((p for p in rows if p["id"] == want), None) if want else (rows[0] if len(rows) == 1 else None)
    if not page:
        names = ", ".join(f"{p['name']} ({p['id']})" for p in rows) or "none"
        raise PermanentError(f"Page not found among the token's pages: {names}. Set FB_PAGE_ID in .env.")
    db.set_secret("meta_user_token", long_user)
    db.set_setting("meta_user_token_expires", expires.isoformat(timespec="seconds"))
    db.set_secret("meta_page_token", page["access_token"])
    db.set_setting("meta_page_id", page["id"])
    db.set_setting("meta_page_name", page["name"])
    ig = (page.get("instagram_business_account") or {})
    if ig.get("id") or config.IG_USER_ID:
        db.set_setting("meta_ig_id", ig.get("id") or config.IG_USER_ID)
        db.set_setting("meta_ig_username", ig.get("username", ""))
    scopes = []
    try:
        dbg = graph("GET", "debug_token", f"{config.META_APP_ID}|{config.META_APP_SECRET}", {"input_token": long_user})
        scopes = dbg.get("data", {}).get("scopes", [])
        db.set_setting("meta_scopes", ",".join(scopes))
    except Exception:
        pass
    need = {"pages_show_list", "pages_read_engagement", "pages_manage_posts", "instagram_basic", "instagram_content_publish"}
    missing = sorted(need - set(scopes)) if scopes else []
    return {"page": page["name"], "page_id": page["id"], "ig_id": db.get_setting("meta_ig_id"),
            "ig_username": db.get_setting("meta_ig_username"), "user_token_expires": expires.date().isoformat(),
            "missing_scopes": missing}


def maybe_refresh_user_token():
    """Renew the 60-day user token when < 20 days are left (Meta allows re-exchanging a long-lived token)."""
    tok = user_token()
    exp = db.get_setting("meta_user_token_expires")
    if not tok or not exp or not (config.META_APP_ID and config.META_APP_SECRET):
        return
    if datetime.fromisoformat(exp) - datetime.now(timezone.utc) > timedelta(days=20):
        return
    last = db.get_setting("meta_refresh_tried")
    if last and time.time() - float(last) < 86400:
        return
    db.set_setting("meta_refresh_tried", str(time.time()))
    try:
        r = request("GET", f"{base_url()}/oauth/access_token", params={
            "grant_type": "fb_exchange_token", "client_id": config.META_APP_ID,
            "client_secret": config.META_APP_SECRET, "fb_exchange_token": tok})
        body = raise_for(r)
        db.set_secret("meta_user_token", body["access_token"])
        new_exp = datetime.now(timezone.utc) + timedelta(seconds=int(body.get("expires_in", 60 * 86400)))
        db.set_setting("meta_user_token_expires", new_exp.isoformat(timespec="seconds"))
        db.event("Meta user token renewed", platform="facebook")
    except Exception as e:
        db.event(f"Meta user token renewal failed: {e} — reconnect Meta in Settings before {exp[:10]}", "warn", platform="facebook")
