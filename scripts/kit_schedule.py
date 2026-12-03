#!/usr/bin/env python3
"""Spread today's new stories over the posting day (10 AM to 11 PM, Manila).

Usage:
  python3 scripts/kit_schedule.py [--date YYYY-MM-DD] [--start HH:MM] s049 s050 s051 ...

Give the story ids in order of importance (most important first). The script
prints one JSON line per id: {"id", "time", "minutes", "rank"}.

Rules:
- The posting day runs from 10:00 AM to 11:00 PM in half-hour slots.
- 10:00 AM and 7:00 PM always belong to the daily Top 10 graphic and reel.
- Times already used by posts in kit.json on that date stay as they are and are
  not reused, so a later run (midday) fills the gaps without moving earlier posts.
- The new stories are spread as evenly as possible over the free slots from the
  start time (default 10:00 AM, never earlier than 30 minutes from now when the
  date is today) to 11:00 PM, the most important one first.
"""
import argparse, datetime, json, os, re, sys

DAY_START, DAY_END, STEP = 10 * 60, 23 * 60, 30
RESERVED = {10 * 60, 19 * 60}  # Top 10 graphic, Top 10 reel
MANILA = datetime.timezone(datetime.timedelta(hours=8))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def parse_time(label):
    """'12 nn' -> 720, '1:30 PM' -> 810, '7–9 PM' -> 1140; None if unknown."""
    s = str(label or "").strip().lower()
    if re.match(r"^12\s*(nn|noon)", s):
        return 720
    m = re.match(r"^(\d{1,2})(?::(\d{2}))?\s*(?:[–-]\s*\d{1,2}(?::\d{2})?\s*)?(am|pm)", s)
    if not m:
        return None
    h, mi, ap = int(m.group(1)), int(m.group(2) or 0), m.group(3)
    if ap == "pm" and h != 12:
        h += 12
    if ap == "am" and h == 12:
        h = 0
    return h * 60 + mi


def label(minutes):
    h, m = divmod(minutes, 60)
    if h == 12 and m == 0:
        return "12 nn"
    ap = "AM" if h < 12 else "PM"
    h12 = h % 12 or 12
    return f"{h12}:{m:02d} {ap}" if m else f"{h12} {ap}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", help="YYYY-MM-DD (default: today in Manila)")
    ap.add_argument("--start", default="10:00", help="earliest slot, HH:MM 24h (default 10:00)")
    ap.add_argument("--kit", default=os.path.join(ROOT, "kit.json"))
    ap.add_argument("ids", nargs="+")
    a = ap.parse_args()

    now = datetime.datetime.now(MANILA)
    date = a.date or now.date().isoformat()
    sh, sm = map(int, a.start.split(":"))
    start = max(DAY_START, sh * 60 + sm)
    if date == now.date().isoformat():
        soon = now.hour * 60 + now.minute + 30
        start = max(start, -(-soon // STEP) * STEP)
    start = -(-start // STEP) * STEP

    taken = set(RESERVED)
    try:
        kit = json.load(open(a.kit, encoding="utf-8"))
        for p in kit.get("posts", []):
            if p.get("date") == date:
                t = parse_time(p.get("time"))
                if t is not None:
                    taken.add(t)
    except FileNotFoundError:
        pass

    free = [t for t in range(start, DAY_END + 1, STEP) if t not in taken]
    n = len(a.ids)
    if n > len(free):
        sys.exit(f"only {len(free)} free slots left between {label(start)} and 11 PM for {n} stories")

    # ideal evenly spaced positions over the free slots, first and last included
    if n == 1:
        noon = [t for t in free if t >= 720]
        picks = [noon[0] if noon else free[0]]
    else:
        idx = [round(i * (len(free) - 1) / (n - 1)) for i in range(n)]
        picks = [free[i] for i in idx]

    for rank, (sid, t) in enumerate(zip(a.ids, picks), 1):
        print(json.dumps({"id": sid, "time": label(t), "minutes": t, "rank": rank}))


if __name__ == "__main__":
    main()
