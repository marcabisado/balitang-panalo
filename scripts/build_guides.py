#!/usr/bin/env python3
"""Gabay (guide) hub pages from guides.json (called by build_pages.py; can also run alone).

A hub is a lasting page for something people search for all year (holidays, SSS/GSIS pensions, 4Ps, TUPAD,
scholarships...). Each hub is hand-maintained in guides.json and checked by the runs:

guides.json
  {"about": ..., "updated": "YYYY-MM-DD",
   "guides": [{
     "slug": "sss-gsis-pension",            URL: gabay/<slug>.html (never change once published)
     "title": "...",                        H1 and <title>
     "short": "...",                        short name for lists and links
     "desc": "...",                         meta description (about 150 characters)
     "icon": "👵",
     "checked": "YYYY-MM-DD",               last time every fact was checked against its source
     "checkEvery": "monthly",               "monthly" (checked by the monthly hub check) or "daily-news"
     "keywords": ["sss pension", ...],      stories whose title+summary contain one of these get listed
     "categories": ["Benefits"],            ...but only when the story is in one of these categories (optional)
     "intro": "...",                        1-3 Taglish sentences
     "sections": [ SECTION, ... ],
     "faq": [{"q": "...", "a": "..."}],     shown on the page and as FAQPage structured data
     "links": [{"label": "...", "url": "https://..."}]   official pages
   }]}

SECTION, any of these keys:
  {"h": heading, "p": paragraph or [paragraphs], "list": [items], "steps": [numbered items],
   "table": {"head": [...], "rows": [[...], ...]}, "note": small text,
   "sources": [{"label": ..., "url": ...}],
   "auto": "holidays" | "special-days" | "long-weekends" | "sss-crediting" | "gsis-8th", "year": 2027}
  "auto" sections are generated: holidays and special days come from calendar.json (the official proclamation),
  long weekends are worked out the same way as on the Kalendaryo, and "sss-crediting" applies the SSS
  crediting rule (1st and 16th; earlier working day when it falls on a weekend or holiday) to that year.

Stories can also be tied to a hub by hand with "guide": "<slug>" in stories.json.
Returns the list of page paths for the sitemap.
"""
import json, os, html, sys
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from share import JS as SHARE_JS, bar as share_bar
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://balita.dunong.org"
DIR = "gabay"
MNL = timezone(timedelta(hours=8))
e = lambda s: html.escape(str(s or ""), quote=True)
safe = lambda u: u if isinstance(u, str) and u.startswith("https://") else "#"
DAYS = ["Lunes", "Martes", "Miyerkules", "Huwebes", "Biyernes", "Sabado", "Linggo"]
MONTHS = ["Enero", "Pebrero", "Marso", "Abril", "Mayo", "Hunyo", "Hulyo", "Agosto", "Setyembre", "Oktubre", "Nobyembre", "Disyembre"]

EXTRA_CSS = """table.g{width:100%;border-collapse:collapse;font-size:15px;margin:8px 0 4px}.g th,.g td{text-align:left;padding:9px 8px;border-bottom:1px solid var(--line);vertical-align:top}
.g th{font-size:13px;color:var(--soft);font-weight:600}.src{font-size:14px;color:var(--soft)}.checked{font-size:14px;color:var(--soft)}
.toc{display:flex;flex-wrap:wrap;gap:8px;list-style:none;padding:0;margin:14px 0}.toc a{display:inline-block;padding:6px 12px;border:1px solid var(--line);border-radius:999px;font-size:14px;text-decoration:none;background:var(--chip)}
.gs h2{font-size:23px;margin:34px 0 8px;border-bottom:3px solid var(--ink);padding-bottom:6px}.gs ol,.gs ul{padding-left:22px}.gs li{margin-bottom:8px}
details.faq{border-bottom:1px solid var(--line);padding:10px 0}details.faq summary{cursor:pointer;font-weight:700;font-size:17px}details.faq p{margin:8px 0 0}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,230px),1fr));gap:10px;list-style:none;padding:0}
.cards a{display:block;padding:14px;border:1px solid var(--line);border-radius:12px;background:var(--chip);text-decoration:none;font-weight:700;height:100%}.cards small{display:block;font-weight:400;color:var(--soft);margin-top:4px}
.past{color:var(--soft)}.how{background:var(--sun);color:#0f2a4a;border-radius:6px;padding:1px 8px;font-weight:700;font-size:13px}
@media(max-width:600px){.g thead{display:none}.g tr{display:block;border-bottom:1px solid var(--line);padding:8px 0}.g td{display:block;border:0;padding:2px 0}.g td[data-l]::before{content:attr(data-l) ": ";font-weight:600;color:var(--soft)}}"""


def d(s):
    return datetime.strptime(s, "%Y-%m-%d").date()


def long_date(x, with_day=True):
    return (f"{DAYS[x.weekday()]}, " if with_day else "") + f"{MONTHS[x.month - 1]} {x.day}, {x.year}"


def checked_text(s):
    try:
        return long_date(d(s), with_day=False)
    except Exception:
        return s or "—"


def load_calendar():
    p = os.path.join(ROOT, "calendar.json")
    return json.load(open(p, encoding="utf-8")).get("events", []) if os.path.exists(p) else []


def table(head, rows, past=None):
    th = "".join(f"<th>{e(h)}</th>" for h in head)
    trs = []
    for i, r in enumerate(rows):
        cls = ' class="past"' if past and past[i] else ""
        trs.append(f"<tr{cls}>" + "".join(f'<td data-l="{e(head[j])}">{c}</td>' for j, c in enumerate(r)) + "</tr>")
    return f'<table class="g"><thead><tr>{th}</tr></thead><tbody>{"".join(trs)}</tbody></table>'


def src_link(ev):
    return f'<a href="{e(safe(ev.get("url")))}" rel="noopener">{e(ev.get("source") or "source")}</a>' if ev.get("url") else ""


def auto_section(kind, year, cal, today):
    """Generated tables. Returns (html, sources list)."""
    evs = [x for x in cal if x["date"].startswith(str(year))]
    if kind in ("holidays", "special-days"):
        want = {"holidays": ("Holiday",), "special-days": ("Special day", "Paalala")}[kind]
        rows, past, srcs = [], [], {}
        for x in sorted(evs, key=lambda x: x["date"]):
            if x.get("type") not in want or x.get("region"):
                continue
            if kind == "special-days" and x["type"] == "Paalala" and "working day" not in x["title"].lower():
                continue
            dd = d(x["date"])
            rows.append([e(f"{MONTHS[dd.month - 1]} {dd.day}"), e(DAYS[dd.weekday()]), e(x["title"])])
            past.append(dd < today)
            if x.get("url"):
                srcs[x["url"]] = x.get("source") or "source"
        if not rows:
            return "<p>Wala pang opisyal na listahan para sa taong ito.</p>", []
        return table(["Petsa", "Araw", "Holiday"], rows, past), [{"label": v, "url": k} for k, v in srcs.items()]
    if kind == "long-weekends":
        from build_calendar import long_weekends
        events = [{"start": d(x["date"]), "end": d(x.get("end") or x["date"]), "type": x.get("type"), "region": x.get("region")}
                  for x in cal]
        start, until = date(year, 1, 1), date(year, 12, 31)
        runs = [lw for lw in long_weekends(events, start, until) if lw["start"].year == year or lw["end"].year == year]
        names = {}
        for x in cal:
            if x.get("type") in ("Holiday", "Special day") and not x.get("region"):
                names.setdefault(d(x["date"]), x["title"].split(" (")[0])
        rows, past = [], []
        for lw in runs:
            a, b = lw["start"], lw["end"]
            hol = [names[a + timedelta(days=k)] for k in range((b - a).days + 1) if a + timedelta(days=k) in names]
            span = (f"{MONTHS[a.month - 1]} {a.day}–{b.day}" if a.month == b.month
                    else f"{MONTHS[a.month - 1]} {a.day} – {MONTHS[b.month - 1]} {b.day}")
            rows.append([e(span), e(f"{DAYS[a.weekday()]} hanggang {DAYS[b.weekday()]}"), f"<b>{(b - a).days + 1} araw</b>", e(", ".join(hol))])
            past.append(b < today)
        if not rows:
            return "<p>Wala pang long weekend na nakikita sa listahan.</p>", []
        return table(["Petsa", "Mga araw", "Haba", "Dahil sa"], rows, past), []
    if kind == "sss-crediting":
        off = {d(x["date"]) for x in cal if x.get("type") in ("Holiday", "Special day") and not x.get("region")}
        def adjust(x):
            moved = False
            while x.weekday() >= 5 or x in off:
                x -= timedelta(days=1); moved = True
            return x, moved
        rows, past = [], []
        for m in range(1, 13):
            a, ma = adjust(date(year, m, 1))
            b, mb = adjust(date(year, m, 16))
            fa = e(long_date(a)) + (" <small>(inusog dahil weekend/holiday ang ika-1)</small>" if ma else "")
            fb = e(long_date(b)) + (" <small>(inusog dahil weekend/holiday ang ika-16)</small>" if mb else "")
            rows.append([e(f"{MONTHS[m - 1]} {year}"), fa, fb])
            past.append(b < today)
        return table(["Pension para sa", "Batch 1 (contingency: ika-1 hanggang 15)", "Batch 2 (contingency: ika-16 hanggang katapusan)"], rows, past), []
    if kind == "gsis-8th":
        off = {d(x["date"]): x["title"].split(" (")[0] for x in cal if x.get("type") in ("Holiday", "Special day") and not x.get("region")}
        rows, past = [], []
        for m in range(1, 13):
            x = date(year, m, 8)
            why = "Sabado/Linggo" if x.weekday() >= 5 else off.get(x, "")
            rows.append([e(f"{MONTHS[m - 1]} {year}"), e(long_date(x)),
                         e(f"Puwedeng iusog ({why}); abangan ang anunsyo ng GSIS") if why else "Regular na petsa"])
            past.append(x < today)
        return table(["Pension para sa", "Ika-8 ng buwan", "Paalala"], rows, past), []
    return "", []


def section_html(sec, cal, today, idx):
    sid = f"s{idx}"
    out = [f'<section class="gs" id="{sid}"><h2>{e(sec.get("h"))}</h2>']
    ps = sec.get("p")
    for p in ([ps] if isinstance(ps, str) else ps or []):
        out.append(f"<p>{e(p)}</p>")
    srcs = list(sec.get("sources") or [])
    if sec.get("auto"):
        h, extra = auto_section(sec["auto"], int(sec.get("year") or today.year), cal, today)
        out.append(h)
        srcs = extra + srcs
    if sec.get("list"):
        out.append("<ul>" + "".join(f"<li>{e(x)}</li>" for x in sec["list"]) + "</ul>")
    if sec.get("steps"):
        out.append("<ol>" + "".join(f"<li>{e(x)}</li>" for x in sec["steps"]) + "</ol>")
    if sec.get("table"):
        t = sec["table"]
        out.append(table(t["head"], [[e(c) for c in r] for r in t["rows"]]))
    if sec.get("note"):
        out.append(f'<p class="note">{e(sec["note"])}</p>')
    if srcs:
        seen, links = set(), []
        for s in srcs:
            if s.get("url") and s["url"] not in seen:
                seen.add(s["url"]); links.append(f'<a href="{e(safe(s["url"]))}" rel="noopener">{e(s.get("label"))}</a>')
        out.append('<p class="src">Source: ' + " · ".join(links) + "</p>")
    out.append("</section>")
    return sid, "".join(out)


def match(g, s):
    if s.get("guide"):
        return s["guide"] == g["slug"]
    if g.get("categories") and s.get("category") not in g["categories"]:
        return False
    t = " " + " ".join([s.get("title", ""), s.get("summary", "")]).lower() + " "
    return any(k.lower() in t for k in g.get("keywords", []))


def guide_of(stories, guides=None):
    """{story id: (slug, title)} for the first hub each story belongs to (used on story pages)."""
    if guides is None:
        p = os.path.join(ROOT, "guides.json")
        guides = json.load(open(p, encoding="utf-8")).get("guides", []) if os.path.exists(p) else []
    out = {}
    for s in stories:
        for g in guides:
            if match(g, s):
                out[s["id"]] = (g["slug"], g.get("short") or g["title"]); break
    return out


def page(path, title, desc, body, css, up="../", ld=None):
    url = f"{SITE}/{path}"
    ldj = "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False).replace("<", "\\u003c")}</script>' for x in (ld or []))
    return f"""<!DOCTYPE html>
<html lang="fil"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><link rel="icon" href="/assets/icon-192.png?v=dl"><link rel="apple-touch-icon" href="/assets/apple-touch-icon.png?v=dl"><meta name="robots" content="max-image-preview:large">
<title>{e(title)} | Balitang Panalo</title>
<meta name="description" content="{e(desc)}"><link rel="canonical" href="{url}">
<meta property="og:type" content="website"><meta property="og:site_name" content="Balitang Panalo"><meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{url}"><meta property="og:image" content="{SITE}/assets/top10-latest.png">
<link href="https://fonts.googleapis.com/css2?family=Archivo:wght@400;600;800&family=Outfit:wght@600;700;800&display=swap" rel="stylesheet"><style>h1,h2,h3{font-family:Outfit,Archivo,system-ui,sans-serif}</style>{ldj}
<style>{css}
{EXTRA_CSS}</style><!-- Cloudflare Web Analytics --><script type='module' src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{{"token": "1e44b1f675a64f3a876abb4aa68a72d7"}}'></script><!-- End Cloudflare Web Analytics --></head><body>
<header><a href="{up}">☀ Balitang Panalo</a><span class="soc"><a class="fb" href="https://www.facebook.com/profile.php?id=61596695147756" rel="noopener">Facebook</a> <a class="fb" href="https://www.tiktok.com/@balitang.panalo" rel="noopener">TikTok</a> <a class="fb" href="https://www.youtube.com/@BalitangPanalo" rel="noopener">YouTube</a> <a class="fb" href="https://www.instagram.com/balitangpanalo/" rel="noopener">Instagram</a></span></header>
<main>{body}
{share_bar(url, title)}
<section class="nlbox"><script async data-uid="bd1ffc061b" src="https://balitang-panalo.kit.com/bd1ffc061b/index.js"></script></section>
<p><a href="{up}{DIR}/">Lahat ng gabay</a> · <a href="{up}kalendaryo/">Kalendaryo</a> · <a href="{up}">← Lahat ng good news</a></p></main>
{SHARE_JS}<footer>Balitang Panalo · Araw-araw na good news para sa bawat Pilipino · <a href="{up}tungkol.html">Tungkol sa amin at pamantayan</a> · <a href="{up}tungkol.html#pagwawasto">May mali? Ipaalam sa amin</a> · <a href="{up}privacy.html">Privacy policy</a></footer>
</body></html>
"""


def guide_page(g, stories, cal, today, css):
    secs = [section_html(s, cal, today, i + 1) for i, s in enumerate(g.get("sections", []))]
    toc = '<ul class="toc">' + "".join(f'<li><a href="#{sid}">{e(s.get("h"))}</a></li>' for (sid, _), s in zip(secs, g.get("sections", [])))
    if g.get("faq"):
        toc += '<li><a href="#faq">Mga tanong</a></li>'
    toc += "</ul>"
    news = [s for s in stories if match(g, s)][:8]
    news_html = ""
    if news:
        news_html = ('<section class="gs" id="balita"><h2>Pinakabagong balita</h2><ul class="list">' + "".join(
            f'<li><div class="meta"><span>{e(s["date"])}</span><span>{e(s.get("source"))}</span>'
            + ('<span class="how">May Paano i-claim</span>' if (s.get("howto") or {}).get("steps") else "")
            + f'</div><h2 style="font-size:19px"><a href="../kuwento/{e(s["slug"])}.html">{e(s["title"])}</a></h2><p>{e(s["summary"])}</p></li>'
            for s in news) + "</ul></section>")
    faq_html = ""
    if g.get("faq"):
        faq_html = ('<section class="gs" id="faq"><h2>Mga madalas itanong</h2>' + "".join(
            f'<details class="faq"><summary>{e(q["q"])}</summary><p>{e(q["a"])}</p></details>' for q in g["faq"]) + "</section>")
    links_html = ""
    if g.get("links"):
        links_html = ('<section class="box"><h2>Opisyal na pages</h2><ul>' + "".join(
            f'<li><a href="{e(safe(l["url"]))}" rel="noopener">{e(l["label"])}</a></li>' for l in g["links"]) + "</ul></section>")
    body = (f'<p class="meta"><a href="./">Gabay</a></p><h1>{e(g.get("icon", ""))} {e(g["title"])}</h1>'
            f'<p class="sum">{e(g.get("intro"))}</p>'
            f'<p class="checked">✅ Huling na-check ang lahat ng impormasyon: {e(checked_text(g.get("checked")))}. '
            f'Bawat detalye ay may link sa source. <a href="../tungkol.html#pagwawasto">May mali? Ipaalam sa amin.</a></p>'
            f"{share_bar(SITE + '/' + DIR + '/' + g['slug'] + '.html', g['title'], 'I-share ang gabay na ito:')}{toc}{''.join(h for _, h in secs)}{news_html}{faq_html}{links_html}"
            '<p class="note">Ang Balitang Panalo ay hindi ahensya ng gobyerno. Para sa sarili mong kaso, sundin ang '
            'opisyal na anunsyo at makipag-ugnayan sa ahensya. Hindi kami humihingi ng bayad o personal na impormasyon.</p>')
    url = f"{SITE}/{DIR}/{g['slug']}.html"
    ld = [{"@context": "https://schema.org", "@type": "WebPage", "name": g["title"], "description": g.get("desc"),
           "url": url, "inLanguage": "fil", "dateModified": g.get("checked"),
           "publisher": {"@type": "Organization", "name": "Balitang Panalo", "url": SITE + "/"}},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "Balitang Panalo", "item": SITE + "/"},
              {"@type": "ListItem", "position": 2, "name": "Gabay", "item": f"{SITE}/{DIR}/"},
              {"@type": "ListItem", "position": 3, "name": g.get("short") or g["title"], "item": url}]}]
    if g.get("faq"):
        ld.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q["q"], "acceptedAnswer": {"@type": "Answer", "text": q["a"]}} for q in g["faq"]]})
    return page(f"{DIR}/{g['slug']}.html", g["title"], g.get("desc", ""), body, css, ld=ld)


def index_page(guides, css):
    cards = "".join(f'<li><a href="{e(g["slug"])}.html">{e(g.get("icon", ""))} {e(g.get("short") or g["title"])}'
                    f'<small>{e(g.get("desc"))}</small><small>Na-check: {e(checked_text(g.get("checked")))}</small></a></li>' for g in guides)
    extra = ('<li><a href="../board-exam-results/">🎓 Board exams<small>Schedule, resulta at listahan ng pumasa sa lahat ng PRC board exam at Bar.</small></a></li>'
             '<li><a href="../kalendaryo/">📅 Kalendaryo<small>Lahat ng petsang dapat tandaan: holidays, payouts, deadlines at events.</small></a></li>')
    intro = ("Mga gabay na laging updated: kailan, sino ang qualified at paano mag-apply o mag-claim. "
             "Bawat impormasyon ay galing sa opisyal na source, may link, at regular naming chine-check.")
    body = f'<h1>📘 Gabay</h1><p class="sum">{e(intro)}</p><ul class="cards">{cards}{extra}</ul>'
    return page(f"{DIR}/", "Gabay: holidays, pension, ayuda, scholarships at iba pa", intro, body, css)


def build(stories, css):
    p = os.path.join(ROOT, "guides.json")
    if not os.path.exists(p):
        return []
    data = json.load(open(p, encoding="utf-8"))
    guides = data.get("guides", [])
    cal = load_calendar()
    today = datetime.now(MNL).date()
    srt = sorted(stories, key=lambda s: (s.get("date", ""), s.get("id", "")), reverse=True)
    os.makedirs(os.path.join(ROOT, DIR), exist_ok=True)
    paths = []
    for g in guides:
        open(os.path.join(ROOT, DIR, f"{g['slug']}.html"), "w", encoding="utf-8").write(guide_page(g, srt, cal, today, css))
        paths.append(f"{DIR}/{g['slug']}.html")
    open(os.path.join(ROOT, DIR, "index.html"), "w", encoding="utf-8").write(index_page(guides, css))
    paths.insert(0, f"{DIR}/")
    print(f"guides: {len(guides)} hub pages")
    return paths


if __name__ == "__main__":
    from build_pages import CSS
    st = json.load(open(os.path.join(ROOT, "stories.json"), encoding="utf-8"))["stories"]
    build(st, CSS)
