#!/usr/bin/env python3
"""Checks a day's posts in kit.json against POSTING.md.  python3 scripts/check_kit.py [YYYY-MM-DD]   Prints OK, or what to fix (exit 1)."""
import datetime, json, os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TIMES = {"10 AM", "12 nn", "3 PM", "6 PM", "8 PM"}
now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
day = sys.argv[1] if len(sys.argv) > 1 else now.strftime("%Y-%m-%d")
bad, warn = [], []
kit = json.load(open(os.path.join(ROOT, "kit.json"), encoding="utf-8"))
posts = [p for p in kit["posts"] if p["date"] == day and p.get("kind") != "Email newsletter"]
if len(posts) > 5 and day > "2026-12-23": bad.append(f"{len(posts)} posts; five at most")
seen = set()
for p in posts:
    if p.get("slot") != "day": continue
    n = f"{p['time']} {p['title'][:50]}"
    if day > "2026-12-23" and p["time"] not in TIMES: bad.append(n + ": time must be one of " + ", ".join(sorted(TIMES)))
    if p["time"] in seen: bad.append(n + ": two posts at one time")
    seen.add(p["time"])
    for k in ("file", "image"):
        if p.get(k) and not os.path.exists(os.path.join(ROOT, p[k])): bad.append(f"{n}: {p[k]} is missing")
    text = " ".join(str(p.get(k) or "") for k in ("fbig", "tiktok", "ytDesc", "ytTitle"))
    for u in re.findall(r"balita\.dunong\.org/((?:kuwento|gabay|board-exam-results)/[^\s#)]+\.html)", text):
        if not os.path.exists(os.path.join(ROOT, u)): bad.append(f"{n}: link not on the site: {u}")
    if re.search(r"instagram", text, re.I): bad.append(n + ": remove Instagram")
    if re.search(r"#PinoyPride", text): bad.append(n + ": remove #PinoyPride")
    if re.search(r"i-share (kay|sa)\b|comment (yes|ng)\b", text, re.I): bad.append(n + ": remove the share or comment request")
    f = os.path.join(ROOT, p.get("file") or "")
    if f.endswith(".mp4") and os.path.exists(f):
        s = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True).stdout or 0)
        if s > (40 if "top10" in f else 22): bad.append(f"{n}: reel is {s:.0f} s; shorten it")
for w in warn: print("note:", w)
print("\n".join("FIX " + b for b in bad) if bad else f"OK: {len(posts)} posts on {day}")
sys.exit(1 if bad else 0)
