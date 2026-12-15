"""Manifest format (written by the generator, publisher/enqueue.py) and per-platform texts.

{
  "version": 1,
  "name": "r_20261215_1947_exp_truck",                 # unique id of the video
  "created_at": "2026-12-15T19:58:00+02:00",
  "episode": 160, "kind": "exp_truck",
  "video": {"file": "r_20261215_1947_exp_truck.mp4", "url": "https://raw.githubusercontent.com/...",
            "sha256": "...", "bytes": 2709279, "duration": 12.8, "width": 1080, "height": 1920},
  "publish_at": null,                                  # optional ISO time; otherwise next free slot
  "instagram": {"caption": "...", "thumb_offset_ms": 500},
  "facebook":  {"description": "..."},
  "youtube":   {"title": "...", "description": "...", "tags": ["..."]},
  "already_published": {"instagram": "<media id>", "facebook": "<post id>"}   # posted elsewhere -> never again
}
"""
import re

from . import config, db


class ManifestError(ValueError):
    pass


NAME_RE = re.compile(r"^[A-Za-z0-9_\-]{3,120}$")


def validate(m):
    if not isinstance(m, dict) or m.get("version") != 1:
        raise ManifestError("unsupported manifest version")
    if not NAME_RE.match(str(m.get("name", ""))):
        raise ManifestError("bad name")
    v = m.get("video") or {}
    if not v.get("file") or not (v.get("url") or v.get("local")):
        raise ManifestError("video.file and video.url are required")
    if "/" in v["file"] or "\\" in v["file"] or not v["file"].lower().endswith((".mp4", ".mov")):
        raise ManifestError("bad video.file")
    if not (m.get("instagram", {}).get("caption") or m.get("youtube", {}).get("title")
            or m.get("facebook", {}).get("description")):
        raise ManifestError("no caption/title for any platform")
    for p in (m.get("already_published") or {}):
        if p not in config.PLATFORMS:
            raise ManifestError(f"unknown platform in already_published: {p}")
    return m


def _first_sentence(text, limit):
    t = (text or "").strip().split("\n")[0]
    t = re.sub(r"^Episode \d+\s*[—-]\s*", "", t)
    t = re.split(r"(?<=[.!?])\s", t)[0]
    return (t[: limit - 1] + "…") if len(t) > limit else t


def _with_suffix(text, platform):
    suf = db.get_setting(f"suffix_{platform}").strip()
    return f"{text}\n{suf}" if suf and suf not in text else text


def texts(m, platform):
    """Final texts for one platform: the generator's own texts first, fallbacks only if missing."""
    ig = (m.get("instagram") or {}).get("caption", "")
    fb = (m.get("facebook") or {}).get("description", "")
    yt = m.get("youtube") or {}
    base = ig or fb or yt.get("description", "") or yt.get("title", "")
    if platform == "instagram":
        return {"caption": _with_suffix(ig or base, "instagram")[:2200]}
    if platform == "facebook":
        return {"description": _with_suffix(fb or base, "facebook")}
    title = yt.get("title") or _first_sentence(base, 80)
    ep = m.get("episode")
    if ep and f"Ep {ep}" not in title and not yt.get("title"):
        title = f"{title} | Ep {ep}"
    if "#shorts" not in title.lower() and "#shorts" not in (yt.get("description") or base).lower():
        title = f"{title} #shorts"
    desc = _with_suffix(yt.get("description") or base, "youtube")
    title = re.sub(r"[<>]", "", title)[:100]
    tags = [t for t in (yt.get("tags") or []) if t][:15]
    return {"title": title, "description": desc[:4900].replace("<", "").replace(">", ""), "tags": tags}
