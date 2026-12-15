"""Slot schedule in local time (Europe/Kyiv by default)."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from . import config, db

TZ = ZoneInfo(config.TIMEZONE)


def parse_slots(text):
    out = []
    for part in (text or "").replace(";", ",").split(","):
        part = part.strip()
        if not part:
            continue
        h, m = part.split(":")
        h, m = int(h), int(m)
        if not (0 <= h < 24 and 0 <= m < 60):
            raise ValueError(part)
        out.append((h, m))
    return sorted(set(out))


def slots():
    return parse_slots(db.get_setting("slots"))


def utc(dt):
    return dt.astimezone(timezone.utc).isoformat(timespec="seconds")


def parse(iso):
    return datetime.fromisoformat(iso) if iso else None


def local_now():
    return datetime.now(TZ)


def slot_times(day):
    """Aware datetimes of every slot on a local date."""
    return [datetime(day.year, day.month, day.day, h, m, tzinfo=TZ) for h, m in slots()]


def next_free_slot(after=None):
    """First slot after `after` that no other video occupies."""
    after = after or local_now()
    taken = {r["scheduled_at"] for r in db.q("SELECT scheduled_at FROM videos WHERE scheduled_at >= ?", (utc(after - timedelta(minutes=1)),))}
    day = after.date()
    for _ in range(60):
        for t in slot_times(day):
            if t > after and utc(t) not in taken:
                return t
        day = day + timedelta(days=1)
    return after + timedelta(minutes=5)


def in_hours(platform, when=None):
    win = (db.get_setting(f"hours_{platform}") or "").strip()
    if not win:
        return True
    when = (when or local_now()).astimezone(TZ)
    a, b = [x.strip() for x in win.split("-")]
    ah, am = map(int, a.split(":")); bh, bm = map(int, b.split(":"))
    cur = when.hour * 60 + when.minute; lo = ah * 60 + am; hi = bh * 60 + bm
    return lo <= cur <= hi if lo <= hi else (cur >= lo or cur <= hi)


def next_window_start(platform, when=None):
    win = (db.get_setting(f"hours_{platform}") or "").strip()
    when = (when or local_now()).astimezone(TZ)
    a = win.split("-")[0].strip(); ah, am = map(int, a.split(":"))
    t = when.replace(hour=ah, minute=am, second=0, microsecond=0)
    return t if t > when else t + timedelta(days=1)


def day_bounds_utc(local_day):
    start = datetime(local_day.year, local_day.month, local_day.day, tzinfo=TZ)
    return utc(start), utc(start + timedelta(days=1))
