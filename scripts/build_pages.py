#!/usr/bin/env python3
"""Build the SEO pages from stories.json (run from anywhere; run daily after stories.json changes).

- gives each story a stable "slug" and an "added" time (first build that saw it; saved back into stories.json).
  "added" drives the BAGO tag, which shows for 24 hours after a story is added, then hides itself.
- kuwento/<slug>.html : one plain-HTML page per story (summary + Paano i-claim + source link)
- assets/story-<id>.png : share image per story (only made if missing)
- index.html : refreshes the pre-rendered story list between the STATIC markers (for search engines)
- kategorya/<topic>.html, lugar/<place>.html, petsa/<YYYY-MM-DD>.html : listing pages that the
  clickable category, place and date on every story link to (plus kategorya/ and lugar/ hub pages)
- board-exam-results/ : board exam hub, one page per exam and the passers' guide (exams.json + stories' \"exam\" field), via build_exams.py
- gabay/ : lasting guide hubs (holidays, SSS/GSIS pensions, ayuda, scholarships...) from guides.json, via build_guides.py
- every page: the "Bahagi ng Dunong" strip linking the three Dunong sites, via dunong_family.py
- kalendaryo/index.html + kalendaryo.ics : dates to remember (calendar.json + each story's "when"), via build_calendar.py
- feed.xml, sitemap.xml, robots.txt
"""
import json, os, re, sys, unicodedata, html, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from share import CSS as SHARE_CSS, JS as SHARE_JS, bar as share_bar
from let_links import let_box
from site_chrome import head as site_head, header as site_header, footer as site_footer, chrome_all
from datetime import datetime, timezone, timedelta
from email.utils import format_datetime
from xml.sax.saxutils import escape as xesc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://balita.dunong.org"
FB = "https://www.facebook.com/profile.php?id=61596695147756"
TT = "https://www.tiktok.com/@balitang.panalo"
YT = "https://www.youtube.com/@BalitangPanalo"
MNL = timezone(timedelta(hours=8))
e = lambda s: html.escape(str(s or ""), quote=True)
safe = lambda u: u if isinstance(u, str) and u.startswith("https://") else "#"

def slugify(s, sid):
    t = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    t = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    t = "-".join(t.split("-")[:9])[:70].strip("-")
    return f"{t}-{sid}" if t else sid

def fmt_date(d):
    try:
        return datetime.strptime(d, "%Y-%m-%d").strftime("%b %-d, %Y")
    except Exception:
        return d

def tslug(x):
    """URL slug for a category or place name (same rule as tslug() in index.html)."""
    t = unicodedata.normalize("NFKD", str(x)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-") or "iba"

NEW_JS = ("<script>document.querySelectorAll('.new[data-added]').forEach(function(el){var t=Date.parse(el.dataset.added);"
          "if(!isNaN(t)&&Date.now()-t<864e5)el.hidden=false})</script>")

def new_tag(s):
    """BAGO tag, hidden by default; NEW_JS shows it during the first 24 hours after the story was added."""
    return f'<span class="new" data-added="{e(s.get("added"))}" hidden>BAGO</span>' if s.get("added") else ""

def meta_links(s, up):
    """Clickable category / date / place for a story. `up` is the path back to the site root ("../" or "")."""
    cat = f'<a class="cat" href="{up}kategorya/{tslug(s.get("category"))}.html">{e(s.get("category"))}</a>'
    date = f'<a href="{up}petsa/{e(s["date"])}.html">{e(fmt_date(s["date"]))}</a>'
    reg = f'<a href="{up}lugar/{tslug(s["region"])}.html">{e(s["region"])}</a>' if s.get("region") else ""
    return cat, date, reg

# The look of every page lives in assets/site.css, written by scripts/site.py. CSS stays here (empty)
# because build_guides, build_exams and build_calendar add their own page rules after it.
CSS = ""
from style import BG_FOR_CAT
from site_chrome import card as site_card, thumb as site_thumb, bg_key, cat_colors

def story_page(s, related, guide=None, newer=None, older=None):
    url = f"{SITE}/kuwento/{s['slug']}.html"
    img = f"{SITE}/assets/story-{s['id']}.png"
    desc = s["summary"][:300]
    h = s.get("howto") or {}
    howto = ""
    if h.get("steps"):
        howto = ('<section class="box how" id="paano"><h2>Paano i-claim</h2><ol>' + "".join(f"<li>{e(x)}</li>" for x in h["steps"]) + "</ol>"
                 + (f'<p class="note">{e(h["note"])}</p>' if h.get("note") else "")
                 + ("<p class=\"note\">Sources: " + " · ".join(f'<a href="{e(safe(l.get("url")))}" rel="noopener">{e(l.get("label"))}</a>' for l in h.get("links", [])) + "</p>" if h.get("links") else "")
                 + "</section>")
    ld = {"@context": "https://schema.org", "@type": "NewsArticle", "headline": s["title"], "description": desc,
          "datePublished": s["date"], "image": [img], "inLanguage": "fil", "mainEntityOfPage": url,
          "author": {"@type": "Organization", "name": "Balitang Panalo", "url": SITE + "/tungkol.html"},
          "publisher": {"@type": "Organization", "name": "Balitang Panalo", "url": SITE + "/", "sameAs": [FB, TT, YT]},
          "isBasedOn": safe(s.get("url"))}
    bc = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
          {"@type": "ListItem", "position": 1, "name": "Balitang Panalo", "item": SITE + "/"},
          {"@type": "ListItem", "position": 2, "name": s.get("category") or "Balita", "item": f"{SITE}/kategorya/{tslug(s.get('category'))}.html"},
          {"@type": "ListItem", "position": 3, "name": s["title"]}]}
    cat, date, reg = meta_links(s, "../")
    whens = [w for w in (s.get("when") or []) if w.get("date")]
    dates = ""
    if whens:
        def wd(w):
            a = fmt_date(w["date"]); b = fmt_date(w["end"]) if w.get("end") and w["end"] != w["date"] else ""
            return f"{a} – {b}" if b else a
        dates = ('<section class="box"><h2>📅 Mga petsang dapat tandaan</h2><ul>' + "".join(
            f"<li><b>{e(wd(w))}</b>: {e(w.get('what') or s['title'])}</li>" for w in whens)
            + '</ul><p class="note"><a href="../kalendaryo/">Tingnan ang buong kalendaryo: holidays, long weekends, payouts at events →</a></p></section>')
    rel = "".join(site_card(r, list_meta(r), summary=False, img=False) for r in related)
    key = bg_key(s); bgc, fg = cat_colors(s.get("category"))
    ban = (f'<div class="sban"><img src="/assets/bg/web/{key}.jpg" alt="" width="800" height="450">'
           f'<span class="sc-cat" style="--cc:{bgc};--cf:{fg}">{e(s.get("category"))}</span>'
           + ('<a class="sban-how" href="#paano">May Paano i-claim ↓</a>' if h.get("steps") else "") + '</div>')
    pn = ""
    if newer or older:
        pn = ('<nav class="pn" aria-label="Iba pang kuwento">'
              + (f'<a class="pv" href="{e(newer["slug"])}.html"><small>← Mas bagong kuwento</small><b>{e(newer["title"])}</b></a>' if newer else "")
              + (f'<a class="nx" href="{e(older["slug"])}.html"><small>Susunod na kuwento →</small><b>{e(older["title"])}</b></a>' if older else "")
              + '</nav>')
    save_js = ("<script>(function(){var b=document.querySelector('[data-save]');if(!b)return;var k='mb-saved',id=b.dataset.save;"
               "function get(){try{return JSON.parse(localStorage.getItem(k)||'[]')}catch(e){return[]}}"
               "function paint(){var on=get().indexOf(id)>=0;b.setAttribute('aria-pressed',on);b.lastChild.textContent=on?' Saved':' I-save'}"
               "b.onclick=function(){var a=get(),i=a.indexOf(id);i>=0?a.splice(i,1):a.push(id);try{localStorage.setItem(k,JSON.stringify(a))}catch(e){}paint();"
               "var n=document.querySelector('.bp-n');if(n){n.textContent=a.length;n.hidden=!a.length}};paint()})()</script>")
    return f"""<!DOCTYPE html>
<html lang="fil"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><link rel="icon" href="/assets/icon-192.png?v=dl"><link rel="apple-touch-icon" href="/assets/apple-touch-icon.png?v=dl"><meta name="robots" content="max-image-preview:large">
<title>{e(s['title'])} | Balitang Panalo</title>
<meta name="description" content="{e(desc)}"><link rel="canonical" href="{url}">
<meta property="og:type" content="article"><meta property="og:site_name" content="Balitang Panalo">
<meta property="og:title" content="{e(s['title'])}"><meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}"><meta property="og:image" content="{img}"><meta name="twitter:card" content="summary_large_image">
{site_head()}
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False).replace("<", "\\u003c")}</script>
<script type="application/ld+json">{json.dumps(bc, ensure_ascii=False).replace("<", "\\u003c")}</script>
<!-- Cloudflare Web Analytics --><script type='module' src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{{"token": "1e44b1f675a64f3a876abb4aa68a72d7"}}'></script><!-- End Cloudflare Web Analytics --></head><body>
{site_header()}
<main><article>
<nav class="bc" aria-label="Breadcrumb"><a href="../">Balita</a><span aria-hidden="true">›</span><a href="../kategorya/{tslug(s.get("category"))}.html">{e(s.get("category"))}</a></nav>
{ban}
<div class="meta">{new_tag(s)}{cat}<span>Ni <a href="../tungkol.html">Balitang Panalo</a></span><span>{date}</span>{f"<span>{reg}</span>" if reg else ""}<span>Source: {e(s.get('source'))}</span></div>
<h1>{e(s['title'])}</h1>
<p class="lede">{e(s['summary'])}</p>
<div class="acts"><a class="btn navy" href="{e(safe(s.get('url')))}" rel="noopener">Basahin ang buong report sa {e(s.get('source'))} ↗</a><button type="button" class="btn line savebtn" data-save="{e(s['id'])}" aria-pressed="false"><span aria-hidden="true">♥</span> I-save</button></div>
{howto}{dates}{f'<section class="box"><h2>📘 Buong gabay</h2><p>Kailan, sino ang qualified at paano: <a href="../gabay/{e(guide[0])}.html"><b>{e(guide[1])}</b> →</a></p></section>' if guide else ""}{let_box("📘 Susunod na magte-take ng LET?") if s.get("exam") == "let" else ""}
{share_bar(url, s['title'])}
{pn}
</article>
{f'<section class="rel"><h2>Iba pang {e(s.get("category"))} na balita</h2><div class="cards two">{rel}</div><p><a href="../kategorya/{tslug(s.get("category"))}.html"><b>Tingnan lahat ng {e(s.get("category"))} na balita →</b></a></p></section>' if rel else ""}
<section class="nlbox"><script async data-uid="bd1ffc061b" src="https://balitang-panalo.kit.com/bd1ffc061b/index.js"></script><script>(function(s){{function c(){{s.style.display='';var v=[].some.call(s.children,function(n){{return n.tagName!=='SCRIPT'&&n.offsetHeight>0}});s.style.display=v?'':'none'}}setTimeout(c,4000);new MutationObserver(function(){{setTimeout(c,300)}}).observe(s,{{childList:true,subtree:true}})}})(document.currentScript.closest('section')||document.currentScript.parentNode)</script></section>
<section class="box follow-box"><h2>Gusto mo pa ng good news?</h2><p>I-follow ang Balitang Panalo para sa araw-araw na Top 10 at mga bagong &quot;Paano i-claim&quot; guide.</p><p class="follow"><a class="btn" href="{FB}" rel="noopener">Facebook</a> <a class="btn" href="{TT}" rel="noopener">TikTok</a> <a class="btn" href="{YT}" rel="noopener">YouTube</a></p></section>
</main>{NEW_JS}{SHARE_JS}{save_js}
{site_footer()}
</body></html>
"""

def list_meta(x, up="../"):
    c, d, r = meta_links(x, up)
    return f'{new_tag(x)}{c}<span>{e(x.get("source"))}</span><span>{d}</span>' + (f"<span>{r}</span>" if r else "")

def list_page(path, title, h1, intro, items, up="../", index=True, extra="", crumb=None, photo=None):
    """photo: a background key (one topic's page): the photo goes in the page header, the cards go without photos."""
    url = f"{SITE}/{path}"
    body = (f'<p class="count">{len(items)} na kuwento, pinakabago muna</p><div class="cards">' + "".join(site_card(x, list_meta(x, up), img=not photo) for x in items) + "</div>") if items else ""
    cr = crumb or '<a href="/">Balitang Panalo</a> › <a href="/kategorya/">Topics</a>'
    return f"""<!DOCTYPE html>
<html lang="fil"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><link rel="icon" href="/assets/icon-192.png?v=dl"><link rel="apple-touch-icon" href="/assets/apple-touch-icon.png?v=dl">{"" if index else '<meta name="robots" content="noindex,follow">'}
<title>{e(title)} | Balitang Panalo</title>
<meta name="description" content="{e(intro)}"><link rel="canonical" href="{url}">
<meta property="og:type" content="website"><meta property="og:site_name" content="Balitang Panalo"><meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(intro)}"><meta property="og:url" content="{url}"><meta property="og:image" content="{SITE}/assets/top10-latest.png">
{site_head()}
<!-- Cloudflare Web Analytics --><script type='module' src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{{"token": "1e44b1f675a64f3a876abb4aa68a72d7"}}'></script><!-- End Cloudflare Web Analytics --></head><body>
{site_header("topics")}
<div class="phero{' photo' if photo else ''}"{f' style="--ph:url(/assets/bg/web/{photo}.jpg)"' if photo else ''}><div class="in"><p class="crumb">{cr}</p><h1>{e(h1)}</h1><p>{e(intro)}</p></div></div>
<main class="wide">{extra}
{body}
<section class="nlbox"><script async data-uid="bd1ffc061b" src="https://balitang-panalo.kit.com/bd1ffc061b/index.js"></script><script>(function(s){{function c(){{s.style.display='';var v=[].some.call(s.children,function(n){{return n.tagName!=='SCRIPT'&&n.offsetHeight>0}});s.style.display=v?'':'none'}}setTimeout(c,4000);new MutationObserver(function(){{setTimeout(c,300)}}).observe(s,{{childList:true,subtree:true}})}})(document.currentScript.closest('section')||document.currentScript.parentNode)</script></section>
<p class="acts"><a class="btn line sm" href="{up}kategorya/">Lahat ng topics</a><a class="btn line sm" href="{up}lugar/">Lahat ng lugar</a><a class="btn navy sm" href="{up}">← Lahat ng good news</a></p></main>{NEW_JS}
{site_footer()}
</body></html>
"""

AREAS = {
    "Metro Manila": ["metro manila", "ncr", "manila", "quezon city", "makati", "pasig", "taguig", "valenzuela", "marikina", "caloocan",
                     "parañaque", "paranaque", "las piñas", "las pinas", "muntinlupa", "mandaluyong", "san juan city", "pasay", "malabon",
                     "navotas", "pateros"],
    "Cebu": ["cebu", "mandaue", "lapu-lapu", "talisay city, cebu", "danao", "toledo", "carcar", "naga city, cebu"],
    "Davao": ["davao", "tagum", "digos", "panabo", "mati city", "samal"],
}

def build_lists(srt):
    """kategorya/, lugar/ and petsa/ listing pages. Old pages are never deleted, so links on older story pages keep working."""
    out = []
    groups = {"kategorya": {}, "lugar": {}, "petsa": {}}
    names = {"kategorya": {}, "lugar": {}}
    for x in srt:
        for kind, val in (("kategorya", x.get("category")), ("lugar", x.get("region")), ("petsa", x.get("date"))):
            if not val:
                continue
            k = x["date"] if kind == "petsa" else tslug(val)
            groups[kind].setdefault(k, []).append(x)
            if kind != "petsa":
                names[kind].setdefault(k, val)
    # area pages that group several cities/towns (e.g. every Metro Manila city on lugar/metro-manila.html)
    for area, keys in AREAS.items():
        k = tslug(area)
        hits = [x for x in srt if x.get("region") and any(w in x["region"].lower() for w in keys)]
        if hits:
            groups["lugar"][k] = hits
            names["lugar"][k] = area
    for kind in groups:
        os.makedirs(os.path.join(ROOT, kind), exist_ok=True)
    for k, items in groups["kategorya"].items():
        n = names["kategorya"][k]
        open(os.path.join(ROOT, "kategorya", f"{k}.html"), "w", encoding="utf-8").write(list_page(
            f"kategorya/{k}.html", f"{n} na good news", n,
            f"Lahat ng {n} na good news para sa bawat Pilipino, pinakabago muna ({len(items)} na kuwento).", items,
            photo=BG_FOR_CAT.get(n, "inspiring")))
        out.append(f"kategorya/{k}.html")
    for k, items in groups["lugar"].items():
        n = names["lugar"][k]
        open(os.path.join(ROOT, "lugar", f"{k}.html"), "w", encoding="utf-8").write(list_page(
            f"lugar/{k}.html", f"Good news mula sa {n}", f"Good news mula sa {n}",
            f"Lahat ng good news mula sa {n}, pinakabago muna ({len(items)} na kuwento).", items,
            crumb='<a href="/">Balitang Panalo</a> › <a href="/lugar/">Lugar</a>'))
        out.append(f"lugar/{k}.html")
    for k, items in groups["petsa"].items():
        open(os.path.join(ROOT, "petsa", f"{k}.html"), "w", encoding="utf-8").write(list_page(
            f"petsa/{k}.html", f"Good news noong {fmt_date(k)}", f"Good news noong {fmt_date(k)}",
            f"Lahat ng good news na lumabas noong {fmt_date(k)} ({len(items)} na kuwento).", items, index=False,
            crumb='<a href="/">Balitang Panalo</a> › Petsa'))
    # hub pages
    for kind, label, intro in (("kategorya", "Lahat ng topics", "Pumili ng topic para makita ang lahat ng good news dito."),
                               ("lugar", "Lahat ng lugar", "Pumili ng lungsod o probinsya para makita ang good news mula roon.")):
        keys = sorted(groups[kind], key=lambda k: names[kind][k].lower())
        tags = '<ul class="tags">' + "".join(f'<li><a href="{k}.html">{e(names[kind][k])} ({len(groups[kind][k])})</a></li>' for k in keys) + "</ul>"
        open(os.path.join(ROOT, kind, "index.html"), "w", encoding="utf-8").write(
            list_page(f"{kind}/", label, label, intro, [], extra=tags, crumb='<a href="/">Balitang Panalo</a>'))
        out.append(f"{kind}/")
    return out

def main():
    sp = os.path.join(ROOT, "stories.json")
    data = json.load(open(sp, encoding="utf-8"))
    stories = data["stories"]
    for s in stories:
        if not s.get("slug"):
            s["slug"] = slugify(s["title"], s["id"])
        if not s.get("added"):
            s["added"] = datetime.now(MNL).replace(microsecond=0).isoformat()
        s["bg"] = bg_key(s)   # which themed photo the website shows for this story (assets/bg/web/<bg>.jpg)
    json.dump(data, open(sp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.makedirs(os.path.join(ROOT, "kuwento"), exist_ok=True)
    srt = sorted(stories, key=lambda s: s["date"], reverse=True)
    # story share images (only missing ones)
    missing = [s["id"] for s in stories if not os.path.exists(os.path.join(ROOT, "assets", f"story-{s['id']}.png"))]
    if missing:
        import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from build_story_card import card
        for s in stories:
            if s["id"] in missing:
                card(s, os.path.join(ROOT, "assets", f"story-{s['id']}.png"))
    import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from build_guides import guide_of
    gmap = guide_of(stories)
    for i, s in enumerate(srt):
        related = [r for r in srt if r["id"] != s["id"] and r.get("category") == s.get("category")][:4]
        newer = srt[i - 1] if i > 0 else None
        older = srt[i + 1] if i + 1 < len(srt) else None
        open(os.path.join(ROOT, "kuwento", f"{s['slug']}.html"), "w", encoding="utf-8").write(story_page(s, related, gmap.get(s["id"]), newer, older))
    # pre-rendered list in index.html (replaced by the live list when JavaScript runs)
    ip = os.path.join(ROOT, "index.html"); ih = open(ip, encoding="utf-8").read()
    SHOW = 30   # newest 30 as cards; the rest go under "Iba pang balita" (same as the live list)
    items = "".join(site_card(s, list_meta(s, "")) for s in srt[:SHOW])
    rest = srt[SHOW:]
    older = ("" if not rest else f'<details class="older"><summary>Iba pang balita ({len(rest)})</summary><ul>' + "".join(
        (lambda c, d, r: f'<li><div class="row">{new_tag(s)}{c}<span>{e(s.get("source"))}</span><span>{d}</span>{f"<span>{r}</span>" if r else ""}</div>'
         f'<a class="t" href="kuwento/{e(s["slug"])}.html">{e(s["title"])}</a></li>')(*meta_links(s, "")) for s in rest) + "</ul></details>")
    lists = build_lists(srt)
    import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from build_calendar import build as build_calendar
    lists.append(build_calendar(stories))
    from build_exams import build as build_exams
    lists += build_exams(stories, CSS)
    from build_guides import build as build_guides
    lists += build_guides(stories, CSS)
    ih = re.sub(r"<!--STATIC-->.*?<!--/STATIC-->", lambda m: "<!--STATIC-->" + items + "<!--/STATIC-->", ih, flags=re.S)
    ih = re.sub(r"<!--OLDER-->.*?<!--/OLDER-->", lambda m: "<!--OLDER-->" + older + "<!--/OLDER-->", ih, flags=re.S)
    open(ip, "w", encoding="utf-8").write(ih)
    from home import build_home
    build_home(ih_path=ip, stories=stories, srt=srt)
    # the site header, footer and stylesheet on every page (scripts/site_chrome.py)
    chrome_all(ROOT)
    # "Bahagi ng Dunong" strip linking balita, basa and agapay.dunong.org, on every page (scripts/dunong_family.py)
    from dunong_family import apply_all
    apply_all(ROOT, "balita", skip=("kit/", "google"))
    # feed.xml (links go to our story pages)
    out = ['<?xml version="1.0" encoding="UTF-8"?>', '<rss version="2.0"><channel>', '<title>Balitang Panalo</title>',
           f'<link>{SITE}/</link>', '<description>Araw-araw na good news para sa bawat Pilipino</description>', '<language>fil</language>']
    for s in srt[:60]:
        pd = format_datetime(datetime.fromisoformat(s["date"] + "T08:00:00").replace(tzinfo=MNL))
        out.append(f"<item><title>{xesc(s['title'])}</title><link>{SITE}/kuwento/{s['slug']}.html</link>"
                   f"<guid isPermaLink=\"false\">{s['id']}</guid><pubDate>{pd}</pubDate><category>{xesc(s.get('category',''))}</category>"
                   f"<description>{xesc(s['summary'] + ' (Source: ' + s.get('source','') + ')')}</description></item>")
    out.append("</channel></rss>")
    open(os.path.join(ROOT, "feed.xml"), "w", encoding="utf-8").write("\n".join(out))
    # sitemap.xml: home + every story page that exists
    today = datetime.now(MNL).strftime("%Y-%m-%d")
    dates = {s["slug"]: s["date"] for s in stories}
    urls = [f"<url><loc>{SITE}/</loc><lastmod>{today}</lastmod><changefreq>daily</changefreq><priority>1.0</priority></url>"]
    urls.append(f"<url><loc>{SITE}/tungkol.html</loc><lastmod>{today}</lastmod></url>")
    urls.append(f"<url><loc>{SITE}/sundan/</loc><lastmod>{today}</lastmod></url>")
    urls.append(f"<url><loc>{SITE}/privacy.html</loc><lastmod>{today}</lastmod></url>")
    for p in lists:
        urls.append(f"<url><loc>{SITE}/{p}</loc><lastmod>{today}</lastmod></url>")
    # older topic and place pages stay online (story pages link to them), so they stay in the sitemap too
    for kind in ("kategorya", "lugar"):
        for f in sorted(glob.glob(os.path.join(ROOT, kind, "*.html"))):
            rel = f"{kind}/{os.path.basename(f)}"
            if rel not in lists and not rel.endswith("/index.html"):
                urls.append(f"<url><loc>{SITE}/{rel}</loc></url>")
    # the LET reviewer (let-reviewer/, built by its own script); its search page stays out
    for f in sorted(glob.glob(os.path.join(ROOT, "let-reviewer", "**", "index.html"), recursive=True)):
        rel = os.path.relpath(os.path.dirname(f), ROOT).replace(os.sep, "/")
        if rel != "let-reviewer/search":
            urls.append(f"<url><loc>{SITE}/{rel}/</loc></url>")
    for f in sorted(glob.glob(os.path.join(ROOT, "kuwento", "*.html"))):
        sl = os.path.basename(f)[:-5]
        urls.append(f"<url><loc>{SITE}/kuwento/{sl}.html</loc>" + (f"<lastmod>{dates[sl]}</lastmod>" if sl in dates else "") + "</url>")
    open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(urls) + "\n</urlset>\n")
    open(os.path.join(ROOT, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\nDisallow: /kit/\nSitemap: {SITE}/sitemap.xml\n")
    print(f"built {len(stories)} story pages, {len(missing)} new images, sitemap with {len(urls)} urls")

if __name__ == "__main__":
    main()
