#!/usr/bin/env python3
"""Print today's search plan for a Balitang Panalo refresh.

Usage:
  python3 scripts/search_plan.py daily            # morning run (weekdays and Saturday)
  python3 scripts/search_plan.py midday           # 12:53 PM run, today-only news
  python3 scripts/search_plan.py weekly           # Sunday sweep (use instead of daily on Sundays)
  python3 scripts/search_plan.py daily --date 2026-12-03
  python3 scripts/search_plan.py daily --json     # machine-readable

Reads search/terms.json. Terms rotate by date, so every term in every
category comes up over the following days without running hundreds of
searches in one run. Each line is one WebSearch: the query, the
allowed_domains to pass, and the mode.
"""
import argparse
import datetime as dt
import json
import os
import zoneinfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
MAIN = ["Benefits", "Jobs & Economy", "Health", "Education"]
OTHER = ["Infrastructure", "Nature", "Sports", "Achievers", "Arts", "Community"]


def load():
    with open(os.path.join(ROOT, "search", "terms.json"), encoding="utf-8") as f:
        return json.load(f)


def pick(items, n, day, salt=0):
    """Return n items from a list, rotating by day so the window moves daily."""
    items = [i for i in items if i]
    if not items:
        return []
    start = (day * n + salt) % len(items)
    return [items[(start + k) % len(items)] for k in range(min(n, len(items)))]


def cat_terms(db, cat, lang="en", programs=True):
    c = db["categories"][cat]
    terms = list(c.get(lang, []))
    if lang == "en" and programs:
        terms += c.get("programs", [])
        terms += [l["term"] for l in db.get("learned", []) if l.get("category") == cat]
    return terms


STRONG = ["pna.gov.ph", "tribune.net.ph", "mb.com.ph", "philstar.com", "gmanetwork.com", "sunstar.com.ph"]


def chunk(domains, n, day, salt=0):
    return pick(domains, n, day, salt)


def mixed(others, day, salt=0):
    """3 big outlets that index well + 2 rotating smaller sites."""
    strong = pick(STRONG, 3, day, salt)
    rest = [x for x in others if x not in strong]
    return strong + pick(rest, 2, day, salt + 1)


def _d(text):
    """Parse 'May 26, 2027' / 'Sept 10, 2027' from exams.json; None if not a single date."""
    try:
        return dt.datetime.strptime(str(text).replace("Sept ", "Sep ").split(" (")[0].strip(), "%b %d, %Y").date()
    except ValueError:
        return None


def exam_watch(date, kind):
    """Board exam searches: one general search on most days, plus a targeted search for any exam whose
    results are due (from 2 days before to 10 days after the target date in exams.json, or an explicit
    'watch' window)."""
    try:
        with open(os.path.join(ROOT, "exams.json"), encoding="utf-8") as f:
            exams = json.load(f)["exams"]
    except (OSError, ValueError, KeyError):
        return []
    out = []
    for x in exams:
        wins = [(r - dt.timedelta(days=2), r + dt.timedelta(days=10)) for r in (_d(n.get("results")) for n in x.get("next", [])) if r]
        wins += [(dt.date.fromisoformat(w["from"]), dt.date.fromisoformat(w["to"])) for w in x.get("watch", [])]
        hit = [abs((date - (a + dt.timedelta(days=2))).days) for a, b in wins if a <= date <= b]
        if hit:
            what = "Bar exam results passers" if x["slug"] == "bar" else f"{x['short']} board exam results topnotchers"
            out.append(((0 if x.get("group") == "Pinaka-inaabangan" else 1, min(hit)), f"{what} {date.strftime('%B %Y')}",
                        f"{x['short']} results are due now (see board-exam-results/{x['slug']}.html); add \"exam\": \"{x['slug']}\" to the story"))
    # at most 3 targeted searches per run, the exams whose results date is closest first
    out = [(q, why) for _, q, why in sorted(out)[:3]]
    # every run also sweeps for ANY board exam results (catches early or unscheduled releases)
    sweep = "PRC licensure examination results passers" if date.toordinal() % 2 == 0 else "board exam results topnotchers passing rate"
    out.append((f"{sweep} {date.strftime('%B %Y')}", "daily sweep for any board exam results; add \"exam\": \"<slug>\" from exams.json"))
    return out


def build(kind, date):
    db = load()
    d = db["domains"]
    day = date.toordinal()
    wd = DAYS[date.weekday()]
    month = date.strftime("%B %Y")
    today = f"{date.strftime('%B')} {date.day} {date.year}"
    stamp = today if kind == "midday" else month
    mode = "extended"
    plan = []

    def add(group, query, domains, why=""):
        plan.append({"group": group, "query": " ".join(query.split()),
                     "allowed_domains": domains, "mode": mode, "why": why})

    # 0. Priorities in every run: board exam results (targeted when results are due), fuel price
    #    rollbacks (DOE price notices come out Monday, take effect Tuesday) and payout schedules.
    for q, why in exam_watch(date, kind):
        add("priority/board-exam", q, pick(STRONG + ["rappler.com", "newsinfo.inquirer.net", "prc.gov.ph"], 5, day, salt=50),
            why=why)
    if wd in ("Mon", "Tue") or kind == "weekly":
        add("priority/fuel", f"fuel price rollback {stamp}", pick(STRONG + ["newsinfo.inquirer.net", "abs-cbn.com"], 5, day, salt=51),
            why="weekly fuel price rollback (good news only when prices go down)")
    pay_terms = ["payout schedule", "pension release schedule", "ayuda payout", "4Ps payout", "SSS pension release",
                 "GSIS pension release", "cash aid payout", "social pension payout"]
    for k, term in enumerate(pick(pay_terms, {"daily": 2, "weekly": 3, "midday": 2}[kind], day, salt=52)):
        add("priority/payout", f"{term} {stamp}", mixed(d["national_news"] + d["agencies"], day, salt=k + 53),
            why="payout and pension schedules people act on")

    # 1. National, by category
    # ACTIONABLE FIRST (see EDITORIAL.md): more searches for benefits, jobs, health and education;
    # the feel-good categories rotate, 3 of the 6 each morning.
    per_main = {"daily": 3, "weekly": 3, "midday": 2}[kind]
    per_other = {"daily": 1, "weekly": 2, "midday": 0}[kind]
    other_today = set(pick(OTHER, 3, day, salt=61)) if kind == "daily" else set(OTHER)
    for i, cat in enumerate(MAIN + OTHER):
        n = per_main if cat in MAIN else (per_other if cat in other_today else 0)
        if kind == "midday" and cat in ("Sports", "Achievers"):
            n = 1 if cat == "Sports" else 0
        terms = cat_terms(db, cat, programs=(kind != "midday"))
        for k, term in enumerate(pick(terms, n, day, salt=i * 7)):
            pool = d["national_news"] + d["agencies"]
            if wd in ("Mon", "Thu") or kind == "weekly":
                pool = pool + d["agencies_monthu"]
            add(f"national/{cat}", f"{term} {stamp}", mixed(pool, day, salt=i * 3 + k),
                why=f"{cat}: rotating term")

    # 2. Priority local: Metro Manila, Cebu, Davao
    #  a) news about rotating cities (half the searches use the words LGUs post with: ayuda, job fair, libreng...)
    #  b) LGU websites ONLY (no news sites mixed in), rotating so every listed LGU site comes up every few days
    local_n = {"daily": 4, "weekly": 4, "midday": 2}[kind]
    lgu_n = {"daily": 2, "weekly": 3, "midday": 1}[kind]      # searches per area, 3 LGU sites each
    news_doms = {"Metro Manila": d.get("metro_manila_news", d["local_news"]),
                 "Cebu": d.get("cebu_news", d["local_news"]), "Davao": d.get("davao_news", d["local_news"])}
    lgu_terms = db.get("lguTerms") or db["localTerms"]
    for area_i, area in enumerate(["Metro Manila", "Cebu", "Davao"]):
        places = db["places"][area]
        names = [p for p in places if p != "MMDA"] if area == "Metro Manila" else list(places)
        for k, place in enumerate(pick(names, local_n, day, salt=area_i * 5)):
            pool = lgu_terms if k % 2 == 0 else db["localTerms"]
            term = pick(pool, 1, day, salt=area_i * 11 + k * 5)[0]
            doms = list(news_doms[area])
            lgu = places.get(place)
            if lgu:
                doms = [lgu] + doms[:4]
            add(f"local/{area}", f"{place} {term} {stamp}", doms[:5], why=f"{area}: local good news")
        sites = [v for k, v in places.items() if v and (area != "Metro Manila" or k != "MMDA")]
        if sites:
            chosen = pick(sites, min(len(sites), lgu_n * 3), day, salt=area_i * 3)
            for k in range(lgu_n):
                group = chosen[k * 3:(k + 1) * 3]
                if not group:
                    break
                term = pick(lgu_terms, 1, day, salt=area_i * 17 + k * 7 + 1)[0]
                add(f"lgu-sites/{area}", f"{term} {month}", group,
                    why=f"{area}: LGU websites only ({', '.join(group)})")
    if kind != "midday":
        add("local/Metro Manila", f"MMDA {month}", ["mmda.gov.ph", "mb.com.ph", "tribune.net.ph", "pna.gov.ph"],
            why="MMDA services and relief")
    for area, q in (("Metro Manila", "Metro Manila news"), ("Cebu", "Cebu local news"), ("Davao", "Davao City local news")):
        add(f"local/{area}", f"{q} {stamp}", news_doms[area][:5], why=f"{area}: local and metro sections of the outlets")

    # 3. Regional rotation
    regions = db["regionRotation"][wd]
    reg_n = {"daily": 4, "weekly": 8, "midday": 1}[kind]
    for k, region in enumerate(pick(regions, reg_n, day, salt=3)):
        place = pick(db["places"]["regions"][region], 1, day, salt=k)[0]
        cat = "local good news"
        term = pick(db["localTerms"], 1, day, salt=k * 13 + 1)[0]
        if region in ("Western Visayas", "Negros Island", "Central Visayas", "Eastern Visayas"):
            doms = d["visayas"]
        elif region in ("Zamboanga Peninsula", "Northern Mindanao", "SOCCSKSARGEN", "Caraga", "BARMM"):
            doms = d["mindanao"]
        else:
            doms = d["luzon_regional"]
        add(f"regional/{region}", f"{place} {term} {stamp}", chunk(doms, 5, day, salt=k), why=f"{region}: {cat}")

    # 4. Filipino and Cebuano wording (catches Balita and Superbalita headlines)
    if kind != "midday":
        for k, cat in enumerate(pick(MAIN + ["Community"], 2 if kind == "daily" else 3, day, salt=5)):
            add("language/Filipino", f"{pick(cat_terms(db, cat, 'fil'), 1, day, salt=k)[0]} {month}",
                d["filipino_language"], why=f"Tagalog headlines: {cat}")
        for k, cat in enumerate(pick(MAIN + ["Community"], 1 if kind == "daily" else 2, day, salt=9)):
            add("language/Cebuano", f"{pick(cat_terms(db, cat, 'ceb'), 1, day, salt=k)[0]} Superbalita {month}",
                d["cebuano_language"], why=f"Bisaya headlines: {cat}")

    # 5. Seasonal
    seas = db["seasonal"].get(str(date.month), [])
    for k, term in enumerate(pick(seas, {"daily": 2, "weekly": 3, "midday": 1}[kind], day, salt=2)):
        add("seasonal", f"{term} {stamp}", chunk(d["national_news"] + d["local_news"], 5, day, salt=k + 20),
            why="this month's recurring good news")

    # 6. Faith (ministries only)
    faith_n = {"daily": 2, "weekly": 4, "midday": 1 if wd == "Sun" else 0}[kind]
    for k, term in enumerate(pick(cat_terms(db, "Faith", programs=False), faith_n, day, salt=4)):
        org = pick(db["categories"]["Faith"]["programs"], faith_n, day, salt=7)[k]
        org = org if "Philippines" in org else f"{org} Philippines"
        add("faith", f"{org} {term} {month}", chunk(d["ministries"], 5, day, salt=k),
            why="Born Again / evangelical ministries only")

    # 7. Sunday extras
    if kind == "weekly":
        for k, cat in enumerate(["Sports", "Arts", "Achievers"]):
            term = pick(cat_terms(db, cat), 1, day, salt=k + 40)[0]
            add("sunday/sports-arts", f"{term} {month}", chunk(d["sunday_sports_arts"], 5, day, salt=k), why=cat)
        for k, org in enumerate(pick(db["categories"]["Community"]["programs"], 4, day, salt=6)):
            add("sunday/organizations", f"{org} Philippines {month}", chunk(d["organizations"], 5, day, salt=k),
                why="foundations and NGOs (never Faith)")
    # 8. Holidays and long weekends (national) + major local festivals this month and next
    hol = db.get("holidays", {})
    hol_n = {"daily": 1, "weekly": 2, "midday": 0}[kind]
    for k, term in enumerate(pick(hol.get("national", []), hol_n, day, salt=8)):
        add("holidays", f"{term} {month}", mixed(d["national_news"] + d["agencies"], day, salt=k + 30),
            why="upcoming national holidays and long weekends")
    nxt = date.month % 12 + 1
    fests = [f for f in hol.get("festivals", []) if date.month in f["months"] or nxt in f["months"]]
    for k, f in enumerate(pick(fests, hol_n, day, salt=9)):
        yr = date.year + 1 if (date.month == 12 and date.month not in f["months"]) else date.year
        add("holidays/festival", f"{f['name']} {f['place']} {yr} holiday schedule",
            chunk(d["local_news"] + d["national_news"], 5, day, salt=k + 33),
            why="major local festival or city day (declared holiday)")

    # 9. Sales and promos from big malls and companies
    dl = db.get("deals", {})
    deal_n = {"daily": 2, "weekly": 3, "midday": 2}[kind]
    for k, term in enumerate(pick(dl.get("en", []), deal_n, day, salt=10)):
        brand = pick(dl.get("brands", []), 1, day, salt=k + 12)[0]
        q = f"{term} {stamp}" if (day + k) % 2 == 0 else f"{brand} {term} {stamp}"
        add("deals", q, chunk(d.get("deals", d["national_news"]), 5, day, salt=k + 36),
            why="big mall or company sale/promo")

    # 10. Inspiring features, once in a while: Tue, Thu and Sat mornings, 2 on Sundays
    insp_n = {"daily": 1 if wd in ("Tue", "Thu", "Sat") else 0, "weekly": 2, "midday": 0}[kind]
    for k, term in enumerate(pick(cat_terms(db, "Inspiring"), insp_n, day, salt=14)):
        add("inspiring", f"{term} {month}", chunk(d.get("features", d["national_news"]), 5, day, salt=k + 40),
            why="Inspiring: feature stories about ordinary Filipinos")
    return plan


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["daily", "midday", "weekly"])
    ap.add_argument("--date", help="YYYY-MM-DD (default: today in Manila)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    date = (dt.date.fromisoformat(a.date) if a.date
            else dt.datetime.now(zoneinfo.ZoneInfo("Asia/Manila")).date())
    plan = build(a.kind, date)
    if a.json:
        print(json.dumps({"kind": a.kind, "date": date.isoformat(), "searches": plan}, ensure_ascii=False, indent=1))
        return
    db = load()
    print(f"{a.kind.upper()} search plan for {date.isoformat()} ({DAYS[date.weekday()]}): {len(plan)} searches")
    for i, s in enumerate(plan, 1):
        print(f"{i:2}. [{s['group']}] {s['query']}\n    allowed_domains={s['allowed_domains']}  mode={s['mode']}")
    print("\nSkip results whose headline is mainly about: " + ", ".join(db["skipIfHeadlineHas"]))


if __name__ == "__main__":
    main()
