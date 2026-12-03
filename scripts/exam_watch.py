#!/usr/bin/env python3
"""Decide whether the hourly board exam results watch should be running.

Usage:
  python3 scripts/exam_watch.py                 # human-readable status for now (Manila time)
  python3 scripts/exam_watch.py --json
  python3 scripts/exam_watch.py --date 2027-03-22

An exam is "hot" (watched every hour) when:
  - it is one of the big exams (group "Pinaka-inaabangan" in exams.json) and today is from 1 day before to
    3 days after a target results date in its "next" list, or
  - search/watch.json has an entry for it covering today (added by the daily PRC announcements scan when PRC,
    the Supreme Court or a major outlet announces a specific release date for ANY exam), and that exam has no
    results story yet dated on or after the entry's "from" date.
Exams whose results story is already on the site (a story with that "exam" slug dated within the window) are
listed as "done" and do not keep the watch on.
"""
import argparse, datetime as dt, json, os, sys, zoneinfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def load(path, default):
    try:
        with open(os.path.join(ROOT, path), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def status(today):
    from build_exams import first_date, guess_exam, KEYWORDS, EXTRA_KW
    exams = load("exams.json", {"exams": []})["exams"]
    watch = load("search/watch.json", {"entries": []}).get("entries", [])
    EXTRA_KW[:] = [(x["slug"], x["keywords"]) for x in exams if x.get("keywords")]
    stories = load("stories.json", {"stories": []})["stories"]
    by = {x["slug"]: x for x in exams}

    def posted(slug, since):
        for s in stories:
            if (s.get("exam") or guess_exam(s)) == slug and s.get("date", "") >= since.isoformat():
                return s
        return None

    hot, done = [], []
    for x in exams:
        if x.get("group") != "Pinaka-inaabangan":
            continue
        for r in x.get("next", []):
            t = first_date(r.get("results"))
            if t and t - dt.timedelta(days=1) <= today <= t + dt.timedelta(days=3):
                item = {"slug": x["slug"], "exam": x["short"], "from": (t - dt.timedelta(days=1)).isoformat(),
                        "to": (t + dt.timedelta(days=3)).isoformat(), "why": f"PRC target results date {r.get('results')}"}
                (done if posted(x["slug"], t - dt.timedelta(days=7)) else hot).append(item)
    for w in watch:
        try:
            a, b = dt.date.fromisoformat(w["from"]), dt.date.fromisoformat(w["to"])
        except (KeyError, ValueError):
            continue
        if a <= today <= b and w.get("slug") in by:
            item = {"slug": w["slug"], "exam": by[w["slug"]]["short"], "from": w["from"], "to": w["to"],
                    "why": w.get("why", "announced release"), "source": w.get("source")}
            if any(h["slug"] == w["slug"] for h in hot + done):
                continue
            (done if posted(w["slug"], a - dt.timedelta(days=3)) else hot).append(item)
    return {"date": today.isoformat(), "hot": hot, "done": done, "watch_on": bool(hot)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    today = dt.date.fromisoformat(a.date) if a.date else dt.datetime.now(zoneinfo.ZoneInfo("Asia/Manila")).date()
    st = status(today)
    if a.json:
        print(json.dumps(st, ensure_ascii=False, indent=1))
        return
    print(f"Board exam results watch for {st['date']}: {'ON' if st['watch_on'] else 'OFF'}")
    for h in st["hot"]:
        print(f"  HOT  {h['exam']} ({h['slug']}) {h['from']}..{h['to']}: {h['why']}")
    for h in st["done"]:
        print(f"  DONE {h['exam']} ({h['slug']}): results story already posted")
    if not st["hot"] and not st["done"]:
        print("  Nothing due. The hourly watch should be turned off.")


if __name__ == "__main__":
    main()
