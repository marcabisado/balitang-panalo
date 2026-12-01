#!/usr/bin/env python3
"""Build the SEO pages from stories.json (run from anywhere; run daily after stories.json changes).

- gives each story a stable "slug" (saved back into stories.json)
- kuwento/<slug>.html : one plain-HTML page per story (summary + Paano i-claim + source link)
- assets/story-<id>.png : share image per story (only made if missing)
- index.html : refreshes the pre-rendered story list between the STATIC markers (for search engines)
- feed.xml, sitemap.xml, robots.txt
"""
import json, os, re, unicodedata, html, glob
from datetime import datetime, timezone, timedelta
from email.utils import format_datetime
from xml.sax.saxutils import escape as xesc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://balita.dunong.org"
FB = "https://www.facebook.com/profile.php?id=61596695147756"
TT = "https://www.tiktok.com/@balitang.panalo"
YT = "https://www.youtube.com/@BalitangPanalo"
IG = "https://www.instagram.com/balitangpanalo/"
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

CSS = """:root{color-scheme:light dark;--bg:light-dark(#fff,#0c1a2c);--ink:light-dark(#0f2a4a,#eef3f9);--soft:light-dark(#4a5d75,#a9b8cb);--sun:#ffc93c;--line:light-dark(#e3e8ef,#22364f);--chip:light-dark(#f2f5f9,#1a2e47);--coral:#e8553d}
*{box-sizing:border-box;min-width:0}body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.6 Archivo,system-ui,sans-serif}
a{color:inherit}header{background:var(--sun);color:#0f2a4a;padding:18px max(5vw,16px)}header{display:flex;flex-wrap:wrap;gap:10px;justify-content:space-between;align-items:center}header a{font-weight:800;text-decoration:none;font-size:20px}header a.fb{font-size:15px;background:#0f2a4a;color:#fff;border-radius:10px;padding:10px 14px}
main{max-width:760px;margin:0 auto;padding:32px max(5vw,16px) 48px}.meta{font-size:14px;color:var(--soft);display:flex;flex-wrap:wrap;gap:6px 14px}
.cat{font-weight:700;color:var(--ink)}h1{font-size:clamp(30px,5vw,42px);line-height:1.1;margin:10px 0 16px;text-wrap:balance}
.sum{font-size:19px}.box{border:1px solid var(--line);background:var(--chip);border-radius:14px;padding:18px 20px;margin:28px 0}
.box h2{margin:0 0 10px;font-size:22px}.box ol{margin:0;padding-left:22px}.box li{margin-bottom:8px}.note{color:var(--soft);font-size:15px}
.follow{display:flex;flex-wrap:wrap;gap:8px}.soc{display:flex;flex-wrap:wrap;gap:6px}.btn{display:inline-flex;align-items:center;min-height:44px;padding:0 16px;border-radius:10px;background:var(--coral);color:#fff;font-weight:700;text-decoration:none}
.rel{border-top:3px solid var(--ink);margin-top:36px;padding-top:12px}.rel h2{font-size:20px;margin:0 0 8px}.rel ul{list-style:none;padding:0;margin:0}
.rel li{padding:10px 0;border-bottom:1px solid var(--line)}footer{border-top:1px solid var(--line);padding:20px max(5vw,16px);font-size:14px;color:var(--soft);text-align:center}"""

def story_page(s, related):
    url = f"{SITE}/kuwento/{s['slug']}.html"
    img = f"{SITE}/assets/story-{s['id']}.png"
    desc = s["summary"][:300]
    h = s.get("howto") or {}
    howto = ""
    if h.get("steps"):
        howto = ('<section class="box"><h2>Paano i-claim</h2><ol>' + "".join(f"<li>{e(x)}</li>" for x in h["steps"]) + "</ol>"
                 + (f'<p class="note">{e(h["note"])}</p>' if h.get("note") else "")
                 + ("<p class=\"note\">Sources: " + " · ".join(f'<a href="{e(safe(l.get("url")))}" rel="noopener">{e(l.get("label"))}</a>' for l in h.get("links", [])) + "</p>" if h.get("links") else "")
                 + "</section>")
    ld = {"@context": "https://schema.org", "@type": "NewsArticle", "headline": s["title"], "description": desc,
          "datePublished": s["date"], "image": [img], "inLanguage": "fil", "mainEntityOfPage": url,
          "author": {"@type": "Organization", "name": "Balitang Panalo", "url": SITE + "/tungkol.html"},
          "publisher": {"@type": "Organization", "name": "Balitang Panalo", "url": SITE + "/", "sameAs": [FB, TT, YT, IG]},
          "isBasedOn": safe(s.get("url"))}
    rel = "".join(f'<li><a href="{e(r["slug"])}.html">{e(r["title"])}</a></li>' for r in related)
    return f"""<!DOCTYPE html>
<html lang="fil"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="max-image-preview:large">
<title>{e(s['title'])} | Balitang Panalo</title>
<meta name="description" content="{e(desc)}"><link rel="canonical" href="{url}">
<meta property="og:type" content="article"><meta property="og:site_name" content="Balitang Panalo">
<meta property="og:title" content="{e(s['title'])}"><meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}"><meta property="og:image" content="{img}"><meta name="twitter:card" content="summary_large_image">
<link href="https://fonts.googleapis.com/css2?family=Archivo:wght@400;600;800&display=swap" rel="stylesheet">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False).replace("<", "\\u003c")}</script>
<style>{CSS}</style><!-- Cloudflare Web Analytics --><script type='module' src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{{"token": "1e44b1f675a64f3a876abb4aa68a72d7"}}'></script><!-- End Cloudflare Web Analytics --></head><body>
<header><a href="../">☀ Balitang Panalo</a><span class="soc"><a class="fb" href="{FB}" rel="noopener">Facebook</a> <a class="fb" href="{TT}" rel="noopener">TikTok</a> <a class="fb" href="{YT}" rel="noopener">YouTube</a> <a class="fb" href="{IG}" rel="noopener">Instagram</a></span></header>
<main><article>
<div class="meta"><span class="cat">{e(s.get('category'))}</span><span>Ni <a href="../tungkol.html">Balitang Panalo</a></span><span>{e(fmt_date(s['date']))}</span>{f"<span>{e(s['region'])}</span>" if s.get('region') else ""}<span>Source: {e(s.get('source'))}</span></div>
<h1>{e(s['title'])}</h1>
<p class="sum">{e(s['summary'])}</p>
{howto}
<p><a class="btn" href="{e(safe(s.get('url')))}" rel="noopener">Basahin ang buong report sa {e(s.get('source'))}</a></p>
</article>
{f'<section class="rel"><h2>Iba pang {e(s.get("category"))} na balita</h2><ul>{rel}</ul></section>' if rel else ""}
<section class="box"><h2>📧 Top 10 good news sa email tuwing Lunes</h2><p>Libre, isang email bawat linggo, may &quot;Paano i-claim&quot; guide.</p><script async data-uid="bd1ffc061b" src="https://balitang-panalo.kit.com/bd1ffc061b/index.js"></script></section>
<section class="box"><h2>Gusto mo pa ng good news?</h2><p>I-follow ang Balitang Panalo sa Facebook, TikTok, YouTube o Instagram para sa Top 10 tuwing Lunes at mga bagong &quot;Paano i-claim&quot; guide.</p><p class="follow"><a class="btn" href="{FB}" rel="noopener">Facebook</a> <a class="btn" href="{TT}" rel="noopener">TikTok</a> <a class="btn" href="{YT}" rel="noopener">YouTube</a> <a class="btn" href="{IG}" rel="noopener">Instagram</a></p></section>
<p><a href="../">← Lahat ng good news</a></p></main>
<footer>Balitang Panalo · Araw-araw na good news para sa bawat Pilipino · Bagong sulat ang summary; ang buong kuwento ay nasa source. · <a href="../tungkol.html">Tungkol sa amin at pamantayan</a> · <a href="../tungkol.html#pagwawasto">May mali? Ipaalam sa amin</a> · <a href="../privacy.html">Privacy policy</a></footer>
</body></html>
"""

def main():
    sp = os.path.join(ROOT, "stories.json")
    data = json.load(open(sp, encoding="utf-8"))
    stories = data["stories"]
    for s in stories:
        if not s.get("slug"):
            s["slug"] = slugify(s["title"], s["id"])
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
    for s in stories:
        related = [r for r in srt if r["id"] != s["id"] and r.get("category") == s.get("category")][:4]
        open(os.path.join(ROOT, "kuwento", f"{s['slug']}.html"), "w", encoding="utf-8").write(story_page(s, related))
    # pre-rendered list in index.html (replaced by the live list when JavaScript runs)
    ip = os.path.join(ROOT, "index.html"); ih = open(ip, encoding="utf-8").read()
    items = "".join(f'<article class="card"><div class="row"><span class="cat">{e(s.get("category"))}</span><span>{e(s.get("source"))}</span><span>{e(fmt_date(s["date"]))}</span></div>'
                    f'<h3><a href="kuwento/{e(s["slug"])}.html">{e(s["title"])}</a></h3><p class="sum">{e(s["summary"])}</p></article>' for s in srt)
    ih = re.sub(r"<!--STATIC-->.*?<!--/STATIC-->", lambda m: "<!--STATIC-->" + items + "<!--/STATIC-->", ih, flags=re.S)
    open(ip, "w", encoding="utf-8").write(ih)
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
    for f in sorted(glob.glob(os.path.join(ROOT, "kuwento", "*.html"))):
        sl = os.path.basename(f)[:-5]
        urls.append(f"<url><loc>{SITE}/kuwento/{sl}.html</loc>" + (f"<lastmod>{dates[sl]}</lastmod>" if sl in dates else "") + "</url>")
    open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(urls) + "\n</urlset>\n")
    open(os.path.join(ROOT, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\nDisallow: /kit/\nSitemap: {SITE}/sitemap.xml\n")
    print(f"built {len(stories)} story pages, {len(missing)} new images, sitemap with {len(urls)} urls")

if __name__ == "__main__":
    main()
