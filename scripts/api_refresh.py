#!/usr/bin/env python3
"""Balitang Panalo refresh through the Claude API (runs in GitHub Actions).

Does what the scheduled Claude refresh does, without anyone approving page
access: finds today's good news, opens and checks each article, writes the
Taglish stories (with Paano i-claim and Kalendaryo dates) and their posting-kit
captions.

Usage:
  python3 scripts/api_refresh.py midday                 # PREVIEW: changes no files
  python3 scripts/api_refresh.py daily                  # PREVIEW of a morning run
  python3 scripts/api_refresh.py midday --publish       # adds the stories + kit posts
  python3 scripts/api_refresh.py daily --publish --allow-daily

Preview mode writes api-out/preview.json and api-out/preview.md (and the
GitHub Actions job summary) and touches nothing else.

--publish adds the stories to stories.json, runs build_pages.py, makes a graphic
and reel per story and adds the posts to kit.json; the workflow then commits and
pushes. It does NOT update the weekly Top 10 yet, which is why a morning
(daily) publish needs --allow-daily.

Needs the environment variable ANTHROPIC_API_KEY (repository secret).

How it finds stories, cheapest first:
  1. news feeds in search/feeds.json (free)
  2. part of the search plan (scripts/search_plan.py) as Claude API web
     searches (about $0.01 each; at most --max-searches per run)
  3. a quick headline screen (Haiku), then each picked article is opened
     directly (free) or, if the site blocks that, through the API's web fetch
  4. the stories and captions are written by Sonnet from the article text only
Rules for the writing live in scripts/api_rules.md and EDITORIAL.md.
"""
import argparse, concurrent.futures as cf, datetime as dt, email.utils, html, json, os, re, subprocess, sys, time
import xml.etree.ElementTree as ET

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
MNL = dt.timezone(dt.timedelta(hours=8))
API = "https://api.anthropic.com/v1/messages"
HAIKU, SONNET = "claude-haiku-5-5", "claude-sonnet-5-5"
# USD per million tokens (input, output); web search $0.01 each
PRICE = {HAIKU: (0.10, 0.50), SONNET: (2.0, 10.0)}
SEARCH_PRICE = 0.01
CATS = ["Benefits", "Jobs & Economy", "Health", "Education", "Infrastructure", "Nature", "Sports",
        "Achievers", "Arts", "Community", "Faith", "Inspiring", "Sale at Promo"]
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/131.0 Safari/537.36")
PLAYLIST = "Paano I-claim: Benefits, Ayuda at Libreng Serbisyo"
SITE = "https://balita.dunong.org"
OUT = os.path.join(ROOT, "api-out")

COST = {"in": {}, "out": {}, "searches": 0}
LOG = []


def log(msg):
    print(msg, flush=True)
    LOG.append(msg)


def now():
    return dt.datetime.now(MNL)


def jload(name):
    with open(os.path.join(ROOT, name), encoding="utf-8") as f:
        return json.load(f)


def jsave(name, data):
    with open(os.path.join(ROOT, name), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")


def cost_usd():
    c = sum(COST["in"].get(m, 0) / 1e6 * PRICE[m][0] + COST["out"].get(m, 0) / 1e6 * PRICE[m][1] for m in PRICE)
    return c + COST["searches"] * SEARCH_PRICE


# ---------------------------------------------------------------- Claude API
def claude(body, budget):
    """POST to the Messages API with retries; records token and search usage."""
    if cost_usd() > budget:
        raise RuntimeError(f"Budget reached (${cost_usd():.2f} of ${budget:.2f}); stopping.")
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise RuntimeError("ANTHROPIC_API_KEY is not set (add it as a repository secret).")
    headers = {"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"}
    for attempt in range(5):
        r = requests.post(API, headers=headers, json=body, timeout=300)
        if r.status_code in (429, 500, 502, 503, 529):
            wait = int(r.headers.get("retry-after", 0) or 0) or 5 * (attempt + 1)
            time.sleep(min(wait, 60))
            continue
        if r.status_code != 200:
            raise RuntimeError(f"API error {r.status_code}: {r.text[:500]}")
        d = r.json()
        u, m = d.get("usage", {}), body["model"]
        tin = u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)
        COST["in"][m] = COST["in"].get(m, 0) + tin
        COST["out"][m] = COST["out"].get(m, 0) + u.get("output_tokens", 0)
        COST["searches"] += (u.get("server_tool_use") or {}).get("web_search_requests", 0)
        return d
    raise RuntimeError("API kept failing (rate limit or overloaded).")


def tool_call(model, system, user, tool, budget, max_tokens=16000):
    """Force one client tool call and return its input (reliable JSON)."""
    d = claude({"model": model, "max_tokens": max_tokens, "system": system,
                "messages": [{"role": "user", "content": user}],
                "tools": [tool], "tool_choice": {"type": "tool", "name": tool["name"]}}, budget)
    for b in d.get("content", []):
        if b.get("type") == "tool_use" and b.get("name") == tool["name"]:
            return b["input"]
    raise RuntimeError(f"{model} did not return {tool['name']} (stop_reason {d.get('stop_reason')}).")


# ---------------------------------------------------------------- finding
def parse_date(s):
    if not s:
        return None
    try:
        t = email.utils.parsedate_to_datetime(s)
    except (TypeError, ValueError):
        try:
            t = dt.datetime.fromisoformat(s.strip().replace("Z", "+00:00"))
        except ValueError:
            return None
    if t.tzinfo is None:
        t = t.replace(tzinfo=dt.timezone.utc)
    return t.astimezone(MNL)


def read_feeds(since):
    cfg = jload("search/feeds.json")["feeds"]
    found, status = [], []

    def one(f):
        try:
            r = requests.get(f["url"], headers={"User-Agent": UA}, timeout=20)
            r.raise_for_status()
            root = ET.fromstring(r.content)
        except Exception as ex:  # noqa: BLE001
            return f, [], f"failed ({type(ex).__name__})"
        items = []
        for it in root.iter():
            tag = it.tag.split("}")[-1]
            if tag not in ("item", "entry"):
                continue
            get = lambda n: next((c for c in it if c.tag.split("}")[-1] == n), None)
            title = (get("title").text or "").strip() if get("title") is not None else ""
            link_el = get("link")
            link = ""
            if link_el is not None:
                link = (link_el.text or link_el.get("href") or "").strip()
            date_el = next((e for e in map(get, ("pubDate", "published", "updated", "date")) if e is not None), None)
            when = parse_date(date_el.text if date_el is not None else None)
            if title and link.startswith("http") and when and when >= since:
                items.append({"title": html.unescape(title), "url": link, "age": when.isoformat(timespec="minutes"),
                              "via": f["name"], "region": f.get("region")})
        return f, items, f"ok, {len(items)} recent"

    with cf.ThreadPoolExecutor(6) as ex:
        for f, items, st in ex.map(one, cfg):
            found += items
            status.append(f"{f['name']}: {st}")
    return found, status


def plan_searches(kind, date, limit):
    """Pick up to `limit` searches from today's plan: priority and LGU sites first, then the rest in order."""
    out = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "search_plan.py"), kind,
                          "--date", date, "--json"], capture_output=True, text=True, check=True)
    plan = json.loads(out.stdout)["searches"]
    first = [s for s in plan if s["group"].startswith(("priority", "lgu-sites"))]
    rest = [s for s in plan if s not in first]
    return (first + rest)[:limit], len(plan)


def api_search(s, budget):
    tool = {"type": "web_search_20250305", "name": "web_search", "max_uses": 1,
            "user_location": {"type": "approximate", "country": "PH", "timezone": "Asia/Manila"}}
    if s.get("allowed_domains"):
        tool["allowed_domains"] = s["allowed_domains"]
    d = claude({"model": HAIKU, "max_tokens": 200, "tools": [tool],
                "messages": [{"role": "user", "content":
                              f"Run exactly one web search with this query, then reply only OK.\nQuery: {s['query']}"}]},
               budget)
    res = []
    for b in d.get("content", []):
        if b.get("type") == "web_search_tool_result" and isinstance(b.get("content"), list):
            for x in b["content"]:
                if x.get("type") == "web_search_result" and x.get("url", "").startswith("http"):
                    res.append({"title": x.get("title", ""), "url": x["url"], "age": x.get("page_age") or "",
                                "via": "search: " + s["group"]})
    return res


def norm_url(u):
    u = re.sub(r"[?#].*$", "", u.strip())
    return u.rstrip("/").replace("http://", "https://").replace("://www.", "://")


# ---------------------------------------------------------------- opening articles
def fetch_direct(url):
    try:
        import trafilatura
    except ImportError:
        return None
    try:
        r = requests.get(url, headers={"User-Agent": UA, "Accept-Language": "en-PH,en;q=0.9"}, timeout=25)
        if r.status_code != 200 or "text/html" not in r.headers.get("content-type", "text/html"):
            return None
        doc = trafilatura.bare_extraction(r.text, url=url, with_metadata=True)
        if not doc:
            return None
        doc = doc if isinstance(doc, dict) else doc.as_dict()
        text = (doc.get("text") or "").strip()
        if len(text) < 300:
            return None
        return {"url": url, "title": doc.get("title") or "", "date": doc.get("date") or "", "text": text, "how": "direct"}
    except Exception:  # noqa: BLE001
        return None


def fetch_api(url, budget):
    d = claude({"model": HAIKU, "max_tokens": 50,
                "tools": [{"type": "web_fetch_20250910", "name": "web_fetch", "max_uses": 1, "max_content_tokens": 6000}],
                "messages": [{"role": "user", "content": f"Fetch this page once with web_fetch, then reply only OK: {url}"}]},
               budget)
    for b in d.get("content", []):
        c = b.get("content") if b.get("type") == "web_fetch_tool_result" else None
        if isinstance(c, dict) and c.get("type") == "web_fetch_result":
            doc = c.get("content") or {}
            src = doc.get("source") or {}
            if src.get("type") == "text" and len(src.get("data", "")) > 300:
                return {"url": url, "title": doc.get("title") or "", "date": "", "text": src["data"], "how": "api-fetch"}
    return None


# ---------------------------------------------------------------- steps
def screen(cands, kind, today, recent_titles, n, budget):
    rules = open(os.path.join(ROOT, "EDITORIAL.md"), encoding="utf-8").read()
    window = "published TODAY" if kind == "midday" else "published in the last 48 hours"
    listing = "\n".join(f"{i}. {c['title']} | {c['url']} | {c['age'] or 'date?'}" for i, c in enumerate(cands))
    tool = {"name": "pick", "description": "Return the headlines worth opening.",
            "input_schema": {"type": "object", "required": ["picks"], "properties": {"picks": {
                "type": "array", "items": {"type": "object", "required": ["i", "why"], "properties": {
                    "i": {"type": "integer"}, "actionable": {"type": "boolean"}, "why": {"type": "string"}}}}}}}
    sys_ = (f"You pick headlines for the Balitang Panalo good-news site (Philippines). Today is {today} (Manila).\n\n"
            + open(os.path.join(ROOT, "scripts", "api_rules.md"), encoding="utf-8").read().split("## Facts")[0]
            + "\n\n" + rules)
    user = (f"Pick up to {n} headlines most likely to be strong, verifiable good news {window}, actionable first "
            f"(at least two-thirds actionable when available). Skip anything already covered by these recent "
            f"stories:\n" + "\n".join("- " + t for t in recent_titles) + "\n\nSkip duplicates of the same news "
            f"(keep the best outlet: official or major outlets first).\n\nHeadlines:\n" + listing)
    return tool_call(HAIKU, sys_, user, tool, budget, 4000)["picks"]


STORY_PROPS = {
    "article": {"type": "integer", "description": "number of the article this story is from"},
    "published": {"type": "string", "description": "publish date printed in the article, YYYY-MM-DD"},
    "actionable": {"type": "boolean"},
    "category": {"type": "string", "enum": CATS},
    "sourceType": {"type": "string", "enum": ["gov", "news"]},
    "source": {"type": "string"}, "title": {"type": "string"}, "summary": {"type": "string"},
    "region": {"type": "string"},
    "howto": {"type": "object", "properties": {
        "steps": {"type": "array", "items": {"type": "string"}}, "note": {"type": "string"},
        "links": {"type": "array", "items": {"type": "object", "properties": {
            "label": {"type": "string"}, "url": {"type": "string"}}}}}},
    "when": {"type": "array", "items": {"type": "object", "required": ["date", "what"], "properties": {
        "date": {"type": "string"}, "end": {"type": "string"}, "what": {"type": "string"}, "type": {"type": "string"}}}},
}


def write_stories(arts, kind, today, recent_titles, want, budget):
    window = (f"published on {today}" if kind == "midday"
              else f"published within the 48 hours before now ({today}, Manila)")
    tool = {"name": "save_stories", "description": "Save the verified stories, most important first, and the rejects.",
            "input_schema": {"type": "object", "required": ["stories", "rejected"], "properties": {
                "stories": {"type": "array", "items": {"type": "object", "properties": STORY_PROPS,
                                                       "required": ["article", "published", "actionable", "category",
                                                                    "sourceType", "source", "title", "summary"]}},
                "rejected": {"type": "array", "items": {"type": "object", "properties": {
                    "article": {"type": "integer"}, "reason": {"type": "string"}}}}}}}
    sys_ = (open(os.path.join(ROOT, "scripts", "api_rules.md"), encoding="utf-8").read() + "\n\n# Editorial priorities\n"
            + open(os.path.join(ROOT, "EDITORIAL.md"), encoding="utf-8").read())
    body = "\n\n".join(f"=== ARTICLE {i} ===\nURL: {a['url']}\nTitle: {a['title']}\nDate found: {a['date'] or 'not detected'}"
                       f"\n\n{a['text'][:12000]}" for i, a in enumerate(arts))
    user = (f"Today is {today} (Manila). Write up to {want} stories, one per article at most, only from articles "
            f"{window} that pass the rules; reject the rest with a short reason. Don't repeat news already covered by "
            f"these recent stories:\n" + "\n".join("- " + t for t in recent_titles)
            + "\n\nIf two articles cover the same news, use the better one (official or more detailed) and reject the other."
            + "\nReturn the stories ranked, most important first.\n\n" + body)
    return tool_call(SONNET, sys_, user, tool, budget, 20000)


def write_posts(stories, budget):
    tool = {"name": "save_posts", "description": "Save one posting-kit entry per story.",
            "input_schema": {"type": "object", "required": ["posts"], "properties": {"posts": {
                "type": "array", "items": {"type": "object",
                                           "required": ["id", "fbig", "tiktok", "ytTitle", "ytDesc", "note"],
                                           "properties": {k: {"type": "string"} for k in
                                                          ["id", "fbig", "tiktok", "ytTitle", "ytDesc", "note"]}}}}}}
    sys_ = open(os.path.join(ROOT, "scripts", "api_rules.md"), encoding="utf-8").read()
    slim = [{k: s.get(k) for k in ("id", "title", "summary", "category", "region", "when")}
            | {"has_howto": bool(s.get("howto")), "link": f"{SITE}/kuwento/{s['slug']}.html"} for s in stories]
    user = ("Write the social posts (section 'Social posts') for each story. Use each story's link exactly.\n\n"
            + json.dumps(slim, ensure_ascii=False, indent=1))
    return tool_call(SONNET, sys_, user, tool, budget, 16000)["posts"]


SKIP_EXTRA = ["iglesia ni cristo", "kojc", "dating daan", "mcgi", "jehovah", "#pinoypride"]


def check_story(s, arts, skip):
    """Return a problem string, or None if the story looks fine."""
    if not (0 <= s.get("article", -1) < len(arts)):
        return "unknown article"
    if s.get("category") not in CATS:
        return "bad category"
    t = s.get("title", "")
    if not t or len(t) > 80:
        return "title missing or too long"
    blob = (t + " " + s.get("summary", "")).lower()
    for w in skip + SKIP_EXTRA:
        if re.search(r"\b" + re.escape(w.lower()) + r"\b", blob):
            return f"skip word '{w}'"
    for lk in (s.get("howto") or {}).get("links", []):
        if not str(lk.get("url", "")).startswith("https://"):
            return "howto link not https"
    for w in s.get("when", []) or []:
        try:
            dt.date.fromisoformat(w["date"])
            if w.get("end"):
                dt.date.fromisoformat(w["end"])
        except (ValueError, KeyError):
            return "bad when date"
    return None


def clean_story(s, art, sid, today):
    out = {"id": sid, "date": today, "category": s["category"], "sourceType": s["sourceType"],
           "source": s["source"], "title": s["title"].strip(), "summary": s["summary"].strip(),
           "url": art["url"]}
    if s.get("region"):
        out["region"] = s["region"]
    if s.get("howto") and s["howto"].get("steps"):
        out["howto"] = {"steps": s["howto"]["steps"], "note": s["howto"].get("note", ""),
                        "links": [l for l in s["howto"].get("links", []) if l.get("url")] or
                                 [{"label": s["source"], "url": art["url"]}]}
    if s.get("when"):
        out["when"] = [{k: v for k, v in w.items() if v} for w in s["when"]]
    return out


def next_id(stories):
    n = max((int(re.sub(r"\D", "", s["id"]) or 0) for s in stories), default=0)
    return lambda k: f"s{n + k + 1:03d}"


def run(cmd):
    log("$ " + " ".join(cmd))
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd)} failed:\n{r.stdout[-1500:]}\n{r.stderr[-1500:]}")
    return r.stdout


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["daily", "midday"])
    ap.add_argument("--publish", action="store_true")
    ap.add_argument("--allow-daily", action="store_true")
    ap.add_argument("--max-searches", type=int, default=None)
    ap.add_argument("--budget", type=float, default=1.50, help="stop if this run would cost more (USD)")
    a = ap.parse_args()
    if a.publish and a.kind == "daily" and not a.allow_daily:
        sys.exit("A morning publish doesn't update the weekly Top 10 yet; add --allow-daily to do it anyway.")

    t0 = now()
    today = t0.date().isoformat()
    plan_kind = "weekly" if (a.kind == "daily" and t0.weekday() == 6) else a.kind
    max_s = a.max_searches if a.max_searches is not None else (20 if a.kind == "daily" else 10)
    want = (6, 12) if a.kind == "daily" else (2, 5)
    since = (t0 - dt.timedelta(hours=48)) if a.kind == "daily" else t0.replace(hour=0, minute=0, second=0, microsecond=0)
    os.makedirs(OUT, exist_ok=True)

    data = jload("stories.json")
    stories = data["stories"]
    terms = jload("search/terms.json")
    known = {norm_url(s["url"]) for s in stories}
    recent_titles = [s["title"] for s in stories[:60]]

    # 1. candidates
    feed_items, feed_status = read_feeds(since)
    log(f"Feeds: {len(feed_items)} recent items")
    searches, plan_n = plan_searches(plan_kind, today, max_s)
    search_items = []
    with cf.ThreadPoolExecutor(4) as ex:
        for res in ex.map(lambda s: _safe(api_search, s, a.budget), searches):
            search_items += res or []
    log(f"Searches: ran {len(searches)} of the plan's {plan_n}, {len(search_items)} results")

    seen, cands = set(), []
    skip = terms.get("skipIfHeadlineHas", [])
    for c in feed_items + search_items:
        u = norm_url(c["url"])
        if u in known or u in seen or not c["title"]:
            continue
        if any(re.search(r"\b" + re.escape(w.lower()) + r"\b", c["title"].lower()) for w in skip):
            continue
        seen.add(u)
        cands.append(c)
    log(f"Candidates after removing known, duplicate and skip-list headlines: {len(cands)}")
    if not cands:
        return finish(a, today, [], [], feed_status, "No new candidates.")

    # 2. screen headlines
    cands = cands[:400]
    picks = screen(cands, a.kind, today, recent_titles, 16 if a.kind == "daily" else 8, a.budget)
    picked = [cands[p["i"]] for p in picks if 0 <= p["i"] < len(cands)]
    log(f"Headline screen picked {len(picked)}")

    # 3. open articles
    arts, failed = [], []
    with cf.ThreadPoolExecutor(6) as ex:
        direct = list(ex.map(lambda c: fetch_direct(c["url"]), picked))
    for c, d in zip(picked, direct):
        if not d:
            d = _safe(fetch_api, c["url"], a.budget)
        if d:
            d["title"] = d["title"] or c["title"]
            d["date"] = d["date"] or c.get("age", "")
            arts.append(d)
        else:
            failed.append(c)
    log(f"Opened {len(arts)} articles ({sum(x['how'] == 'direct' for x in arts)} direct); {len(failed)} wouldn't open")
    if not arts:
        return finish(a, today, [], [], feed_status, "No article could be opened.", failed)

    # 4. write stories
    res = write_stories(arts, a.kind, today, recent_titles, want[1], a.budget)
    mk = next_id(stories)
    good, rejected = [], [{"url": arts[r["article"]]["url"] if 0 <= r.get("article", -1) < len(arts) else "?",
                           "reason": r.get("reason", "")} for r in res.get("rejected", [])]
    used = set()
    for s in res.get("stories", []):
        prob = check_story(s, arts, skip)
        if not prob and s["article"] in used:
            prob = "same article twice"
        if prob:
            rejected.append({"url": arts[s["article"]]["url"] if 0 <= s.get("article", -1) < len(arts) else "?",
                             "reason": "check: " + prob, "title": s.get("title")})
            continue
        used.add(s["article"])
        good.append((s, clean_story(s, arts[s["article"]], mk(len(good)), today)))
    new = [g[1] for g in good]
    log(f"Stories written: {len(new)} ({sum(g[0]['actionable'] for g in good)} actionable); rejected {len(rejected)}")

    # 5. slugs (same rule as build_pages.py) and captions
    from build_pages import slugify
    for s in new:
        s["slug"] = slugify(s["title"], s["id"])
    posts = write_posts(new, a.budget) if new else []
    pmap = {p["id"]: p for p in posts}
    for p in posts:
        for k in ("fbig", "tiktok", "ytDesc"):
            p[k] = re.sub(r"\s*#PinoyPride\b", "", p[k], flags=re.I)

    if not a.publish:
        return finish(a, today, new, rejected, feed_status, None, failed, pmap)

    # 6. publish
    for s in new:
        del s["slug"]  # build_pages.py adds slug and added time
    data["stories"] = (new + stories)[:120]
    data["updated"] = now().isoformat(timespec="seconds")
    jsave("stories.json", data)
    run([sys.executable, "scripts/build_pages.py"])
    data = jload("stories.json")
    byid = {s["id"]: s for s in data["stories"]}
    ids = [s["id"] for s in new]

    slot = "morning" if a.kind == "daily" else "midday"
    kit = jload("kit.json") if os.path.exists(os.path.join(ROOT, "kit.json")) else {"updated": "", "label": "", "posts": []}
    cutoff = (t0.date() - dt.timedelta(days=7)).isoformat()
    kit["posts"] = [p for p in kit["posts"] if p.get("date", "") >= cutoff and not (p.get("date") == today and p.get("slot") == slot)]
    jsave("kit.json", kit)
    sched = [sys.executable, "scripts/kit_schedule.py", "--date", today] + (["--start", "13:30"] if slot == "midday" else []) + ids
    times = {j["id"]: j["time"] for j in map(json.loads, run(sched).strip().splitlines())}
    reels_ok = True
    try:
        run([sys.executable, "scripts/build_reels.py", "story"] + ids)
    except RuntimeError as ex:
        reels_ok = False
        log(f"Reels failed, posts will be graphic-only: {ex}")
    for rank, sid in enumerate(ids, 1):
        s, p = byid[sid], pmap.get(sid, {})
        post = {"date": today, "slot": slot, "order": rank, "time": times.get(sid, ""),
                "kind": ("Balita #" if slot == "morning" else "Bagong balita #") + str(rank), "title": s["title"]}
        if reels_ok and os.path.exists(os.path.join(ROOT, "reels", f"story-{sid}.mp4")):
            post["file"] = f"reels/story-{sid}.mp4"
        post["image"] = f"assets/story-{sid}.png"
        post.update({k: p.get(k, "") for k in ("fbig", "tiktok", "ytTitle", "ytDesc")})
        post["playlist"] = PLAYLIST if s.get("howto") else None
        post["note"] = p.get("note", "")
        kit["posts"].append(post)
    kit["updated"] = now().isoformat(timespec="seconds")
    kit["label"] = f"Posts para sa {t0.strftime('%b')} {t0.day}"
    jsave("kit.json", kit)
    return finish(a, today, [byid[i] for i in ids], rejected, feed_status, None, failed, pmap, times)


def _safe(fn, *args):
    try:
        return fn(*args)
    except RuntimeError as ex:
        if "Budget" in str(ex) or "ANTHROPIC_API_KEY" in str(ex):
            raise
        log(f"{fn.__name__} failed: {ex}")
        return None


def finish(a, today, new, rejected, feed_status, note=None, failed=(), pmap=None, times=None):
    pmap, times = pmap or {}, times or {}
    mode = "PUBLISHED" if a.publish else "PREVIEW (no files changed)"
    md = [f"# Balitang Panalo API refresh: {a.kind}, {today}", f"**Mode:** {mode}  ",
          f"**Cost this run:** about ${cost_usd():.2f} ({COST['searches']} web searches; tokens: "
          + ", ".join(f"{m} {COST['in'].get(m, 0):,} in / {COST['out'].get(m, 0):,} out" for m in PRICE) + ")", ""]
    if note:
        md.append(f"**Note:** {note}\n")
    md.append(f"## {len(new)} stories")
    for i, s in enumerate(new, 1):
        md.append(f"### {i}. {s['title']}\n{s['category']} · {s.get('region', 'national')} · {s['source']} · "
                  f"[article]({s['url']})" + (f" · post at {times[s['id']]}" if s["id"] in times else ""))
        md.append(f"\n{s['summary']}\n")
        if s.get("howto"):
            md.append("**Paano i-claim:** " + " / ".join(s["howto"]["steps"]) + f"  \n_{s['howto'].get('note', '')}_\n")
        if s.get("when"):
            md.append("**Kalendaryo:** " + "; ".join(f"{w['date']}{'–' + w['end'] if w.get('end') else ''} {w['what']}" for w in s["when"]) + "\n")
        p = pmap.get(s["id"])
        if p:
            md.append("<details><summary>Captions</summary>\n\n```\n" + p["fbig"] + "\n```\n```\n" + p["tiktok"]
                      + "\n```\n```\n" + p["ytTitle"] + "\n\n" + p["ytDesc"] + "\n```\n</details>\n")
    if rejected:
        md.append("## Rejected\n" + "\n".join(f"- {r.get('title') or r['url']}: {r['reason']}" for r in rejected))
    if failed:
        md.append("\n## Wouldn't open\n" + "\n".join(f"- [{c['title']}]({c['url']})" for c in failed))
    md.append("\n## Feeds\n" + "\n".join("- " + x for x in feed_status))
    text = "\n".join(md)
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, "preview.md"), "w", encoding="utf-8").write(text)
    with open(os.path.join(OUT, "preview.json"), "w", encoding="utf-8") as f:
        json.dump({"kind": a.kind, "date": today, "publish": a.publish, "cost_usd": round(cost_usd(), 3),
                   "stories": new, "posts": pmap, "rejected": rejected, "log": LOG}, f, ensure_ascii=False, indent=1)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8").write(text + "\n")
    with open(os.path.join(OUT, "ids.txt"), "w") as f:
        f.write(" ".join(s["id"] for s in new))
    log(f"Done: {len(new)} stories, about ${cost_usd():.2f}")


if __name__ == "__main__":
    main()
