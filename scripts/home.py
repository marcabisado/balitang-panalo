"""Fills the homepage (index.html) sections that are built from the data, so they show at once (no waiting
for JavaScript) and search engines see them. Run by build_pages.py on every build.

Each section sits between markers in index.html and is replaced on every run:
  <!--HERO-->     the lead story (newest story, an actionable one first) with its photo
  <!--STATS-->    story count, stories added today, guide count
  <!--UPCOMING--> the next dates from the Kalendaryo (holidays, long weekends, payouts, deadlines); the page's
                  JavaScript hides dates that have passed and shows "X araw na lang"
  <!--LATEST-->   the next 4 newest stories, with photos
  <!--TOP10-->    the week's Top 10 (stories.json "weekly")
  <!--GUIDES-->   the Gabay hubs from guides.json
"""
import json, os, re, html
from datetime import datetime, timedelta, timezone, date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MNL = timezone(timedelta(hours=8))
e = lambda s: html.escape(str(s or ""), quote=True)


def _put(ih, name, content):
    return re.sub(rf"<!--{name}-->.*?<!--/{name}-->", lambda m: f"<!--{name}-->{content}<!--/{name}-->", ih, flags=re.S)


def _upcoming(stories, today):
    from build_calendar import collect, long_weekends, span_text, COLORS
    evs = collect(stories)
    lws = long_weekends(evs, today, today + timedelta(days=200))
    # the strip keeps to dates most people plan around: nationwide holidays and long weekends, payouts,
    # deadlines, benefits, jobs and sales; local special days and events stay on the Kalendaryo page
    keep = lambda x: (x["end"] >= today and (x["start"] - today).days <= 120
                      and not (x.get("region") and x["type"] in ("Special day", "Event", "Festival", "Paalala"))
                      and (x["type"] != "Event" or x.get("howto"))
                      and (x["start"] >= today or x["type"] == "Long weekend" or (x["end"] - today).days <= 3))
    items = sorted([x for x in evs + lws if keep(x)],
                   key=lambda x: (max(x["start"], today), x["type"] != "Long weekend"))
    # one date per story, and the next nationwide holidays / long weekends always make the strip
    seen, big, other = set(), [], []
    for x in items:
        k = x.get("link") or (x["title"][:40], x["start"])
        if k in seen:
            continue
        seen.add(k)
        (big if x["type"] in ("Holiday", "Long weekend") or (x["type"] == "Special day" and not x.get("region")) else other).append(x)
    out = sorted(big[:3] + other[:5], key=lambda x: (max(x["start"], today), x["type"] != "Long weekend"))
    MON = ["Ene", "Peb", "Mar", "Abr", "May", "Hun", "Hul", "Ago", "Set", "Okt", "Nob", "Dis"]
    html_ = []
    for x in out:
        col = COLORS.get(x["type"], "#5b6b80")
        link = x.get("link") or "/kalendaryo/"
        if link.startswith("https://balita.dunong.org/"):
            link = link[len("https://balita.dunong.org"):]
        html_.append(
            f'<a class="up" href="{e(link)}" data-start="{x["start"]}" data-end="{x["end"]}" style="--uc:{col}">'
            f'<span class="up-d"><small>{MON[x["start"].month - 1]}</small><b>{x["start"].day}</b></span>'
            f'<span class="up-t"><em>{e(x["type"])}</em><b>{e(x["title"])}</b><span class="up-w">{e(span_text(x["start"], x["end"] if x["end"] != x["start"] else None))}</span></span></a>')
    return "".join(html_)


def build_home(ih_path, stories, srt):
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from site_chrome import card, thumb, bg_key, cat_colors
    from build_pages import list_meta
    ih = open(ih_path, encoding="utf-8").read()
    today = datetime.now(MNL).date()
    newest = srt[0]["date"] if srt else ""
    fresh = [s for s in srt if s["date"] == newest]
    lead = next((s for s in fresh if (s.get("howto") or {}).get("steps")), srt[0] if srt else None)
    if lead:
        key = bg_key(lead); bgc, fg = cat_colors(lead.get("category"))
        how = '<span class="pill-how">May Paano i-claim</span>' if (lead.get("howto") or {}).get("steps") else ""
        hero = (f'<a class="hl" href="/kuwento/{e(lead["slug"])}.html"><img src="/assets/bg/web/{key}.jpg" alt="" width="800" height="450">'
                f'<span class="hl-in"><span class="hl-top"><span class="sc-cat" style="--cc:{bgc};--cf:{fg}">{e(lead.get("category"))}</span>{how}</span>'
                f'<span class="hl-k">Pinakabagong good news · {e(lead.get("source"))}</span>'
                f'<b>{e(lead["title"])}</b><span class="hl-s">{e(lead["summary"])}</span><span class="hl-go">Basahin ang kuwento ›</span></span></a>')
        ih = _put(ih, "HERO", hero)
    latest = [s for s in srt if not lead or s["id"] != lead["id"]][:4]
    ih = _put(ih, "LATEST", "".join(card(s, list_meta(s, ""), summary=False) for s in latest))
    # stats
    gpath = os.path.join(ROOT, "guides.json")
    guides = json.load(open(gpath, encoding="utf-8")).get("guides", []) if os.path.exists(gpath) else []
    todays = sum(1 for s in stories if s.get("date") == today.isoformat())
    ih = _put(ih, "STATS", f'<li><b>{len(stories)}</b> good news</li><li><b>{todays or len(fresh)}</b> {"bago ngayong araw" if todays else "sa pinakabagong edition"}</li>'
                           f'<li><b>{len(guides)}</b> gabay sa benefits</li>')
    # upcoming dates
    try:
        ih = _put(ih, "UPCOMING", _upcoming(stories, today))
    except Exception as ex:   # never let the strip stop a build
        print("upcoming dates skipped:", ex)
    # Top 10
    data = json.load(open(os.path.join(ROOT, "stories.json"), encoding="utf-8"))
    w = data.get("weekly") or {}
    byid = {s["id"]: s for s in stories}
    top = [byid[i] for i in (w.get("top") or []) if i in byid][:10]
    if top:
        lis = []
        for n, s in enumerate(top, 1):
            key = bg_key(s)
            how = '<span class="pill-how">Paano i-claim</span>' if (s.get("howto") or {}).get("steps") else ""
            lis.append(f'<li><a href="/kuwento/{e(s["slug"])}.html"><span class="tn">{n}</span>'
                       f'<img src="/assets/bg/web/{key}-sm.jpg" alt="" width="400" height="225" loading="lazy">'
                       f'<span class="tt"><b>{e(s["title"])}</b><small>{how}{e(s.get("category"))} · {e(s.get("source"))}</small></span></a></li>')
        ih = _put(ih, "TOP10", "".join(lis))
        ih = _put(ih, "WEEK", e(w.get("label", "")))
    # Gabay hubs
    if guides:
        ih = _put(ih, "GUIDES", "".join(
            f'<a class="gt" href="/gabay/{e(g["slug"])}.html"><span class="gi" aria-hidden="true">{e(g.get("icon", "📘"))}</span>'
            f'<b>{e(g.get("short") or g["title"])}</b></a>' for g in guides)
            + '<a class="gt" href="/board-exam-results/"><span class="gi" aria-hidden="true">🎓</span><b>Board exam results at passers</b></a>'
            + '<a class="gt" href="/kalendaryo/"><span class="gi" aria-hidden="true">📅</span><b>Kalendaryo: holidays, payouts at events</b></a>')
    open(ih_path, "w", encoding="utf-8").write(ih)
