#!/usr/bin/env python3
"""Generator side: write the manifest for a finished video into queue/<name>.json (repo root).
Used by the reel routine right after the mp4 is on the media branch; commit + push queue/ with the rest.
The publisher on the user's computer picks it up automatically. Standard library only.

python3 publisher/enqueue.py --name r_20261215_1947_exp_truck --video out/reel.mp4 \
   --url https://raw.githubusercontent.com/truniprof-art/viral-reels/media/r_20261215_1947_exp_truck.mp4 \
   --episode 160 --kind exp_truck --ig-caption-file /tmp/cap.txt --yt-title "..." --yt-desc-file /tmp/yt.txt \
   --tags "a, b, c" [--fb-desc-file f] [--thumb-ms 500] [--publish-at ISO] [--already instagram=ID facebook=ID]"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def probe(path):
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                              "stream=width,height:format=duration", "-of", "json", path],
                             capture_output=True, text=True, timeout=30).stdout
        j = json.loads(out)
        s = (j.get("streams") or [{}])[0]
        return {"width": s.get("width"), "height": s.get("height"), "duration": round(float(j["format"]["duration"]), 2)}
    except Exception:
        return {}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--name", required=True); a.add_argument("--video", required=True); a.add_argument("--url", required=True)
    a.add_argument("--episode", type=int); a.add_argument("--kind", default="")
    a.add_argument("--ig-caption-file"); a.add_argument("--fb-desc-file")
    a.add_argument("--yt-title"); a.add_argument("--yt-desc-file"); a.add_argument("--tags", default="")
    a.add_argument("--thumb-ms", type=int); a.add_argument("--publish-at")
    a.add_argument("--already", nargs="*", default=[], help="platform=id for posts already made elsewhere")
    a.add_argument("--out-dir", default=os.path.join(ROOT, "queue"))
    x = a.parse_args()
    rd = lambda p: open(p, encoding="utf-8").read().strip() if p else None
    data = open(x.video, "rb").read()
    m = {
        "version": 1, "name": x.name,
        "created_at": datetime.now(ZoneInfo("Europe/Kyiv")).isoformat(timespec="seconds"),
        "episode": x.episode, "kind": x.kind,
        "video": {"file": x.name + ".mp4", "url": x.url, "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data), **probe(x.video)},
        "publish_at": x.publish_at,
        "instagram": {"caption": rd(x.ig_caption_file) or ""},
        "facebook": {"description": rd(x.fb_desc_file) or ""},
        "youtube": {"title": x.yt_title or "", "description": rd(x.yt_desc_file) or "",
                    "tags": [t.strip() for t in x.tags.split(",") if t.strip()]},
        "already_published": dict(kv.split("=", 1) for kv in x.already),
    }
    if x.thumb_ms is not None:
        m["instagram"]["thumb_offset_ms"] = x.thumb_ms
    if not m["facebook"]["description"]:
        del m["facebook"]["description"]
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    os.makedirs(x.out_dir, exist_ok=True)
    path = os.path.join(x.out_dir, x.name + ".json")
    if os.path.exists(path):
        sys.exit(f"{path} already exists — a video is enqueued once")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=1)
    print("enqueued", path)


if __name__ == "__main__":
    main()
