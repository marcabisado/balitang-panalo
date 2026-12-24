"""The one look of balita.dunong.org (Dec 15, 2026 refresh, in line with the Dunong brand).

Brand: Dunong navy (#14386c) and Balitang Panalo sun (#ffb733, the strand color), coral for "BAGO" and actions,
turquoise focus rings like the rest of Dunong. Headings in Outfit (the Dunong font), text in Plus Jakarta Sans
(the same font as the graphics and reels; it has the peso sign).

- assets/site.css      : the shared stylesheet of every page (written from CSS below by write_css()).
                         Change the look here, then run build_pages.py (it rewrites site.css and every page).
- head()               : font + stylesheet tags for a page's <head>.
- header() / footer()  : the site header (logo, menu) and footer that every page gets.
- chrome_all(root)     : puts the current header, footer and head tags on every page (old ones are replaced,
                         marked with <!-- bp-header --> / <!-- bp-footer --> / <!-- bp-head --> so reruns never duplicate).
- card(story)          : the story card with its themed photo (used by the list pages, related stories, homepage).
- Story photos: assets/bg/web/<key>.jpg (800x450) and <key>-sm.jpg (400x225), cut from the same themed
  backgrounds as the graphics (assets/bg/<key>-s.jpg) by make_thumbs(). The key comes from style.bg_key().
"""
import os, re, html, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERSION = "20261217w"   # bump when site.css changes, so browsers fetch the new one
e = lambda s: html.escape(str(s or ""), quote=True)

FB = "https://www.facebook.com/profile.php?id=61596695147756"
TT = "https://www.tiktok.com/@balitang.panalo"
YT = "https://www.youtube.com/@BalitangPanalo"

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Outfit:wght@600;700;800&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet">')


def head():
    return (f'<!-- bp-head -->{FONTS}<link rel="stylesheet" href="/assets/site.css?v={VERSION}">'
            '<meta name="theme-color" content="#14386c"><!-- /bp-head -->')


# category chip colors (background, text): same as the graphics (scripts/style.py CAT_COLORS)
def cat_colors(cat):
    try:
        from style import cat_colors as cc
        return cc(cat)
    except Exception:
        return ("#8FA3BF", "#111111")


def bg_key(s):
    try:
        from style import bg_key as bk
        return bk(s)
    except Exception:
        return "inspiring"


def make_thumbs():
    """Web-size photos from the themed backgrounds (only missing or older ones are made)."""
    from PIL import Image
    out = os.path.join(ROOT, "assets", "bg", "web"); os.makedirs(out, exist_ok=True)
    for p in glob.glob(os.path.join(ROOT, "assets", "bg", "*-s.jpg")):
        k = os.path.basename(p)[:-6]; big = os.path.join(out, f"{k}.jpg")
        if os.path.exists(big) and os.path.getmtime(big) >= os.path.getmtime(p):
            continue
        # the scene sits on the right of each background (the left is dark, for text): keep the right 62%
        im = Image.open(p).convert("RGB"); w = round(im.width * 0.62); h = round(w * 9 / 16); y = round((im.height - h) * 0.4)
        c = im.crop((im.width - w, y, im.width, y + h))
        c.resize((800, 450), Image.LANCZOS).save(big, quality=74, progressive=True)
        c.resize((400, 225), Image.LANCZOS).save(os.path.join(out, f"{k}-sm.jpg"), quality=72, progressive=True)


NAV = [("home", "/", "Balita"), ("top10", "/#top10", "Top 10"), ("gabay", "/gabay/", "Gabay"),
       ("kalendaryo", "/kalendaryo/", "Kalendaryo"), ("exams", "/board-exam-results/", "Board exams"),
       ("let", "/let-reviewer/", "LET reviewer"),
       ("topics", "/kategorya/", "Topics")]


def header(active=""):
    links = "".join(f'<a href="{u}"{" aria-current=\"page\"" if k == active else ""}>{t}</a>' for k, u, t in NAV)
    return ('<!-- bp-header --><header class="bp-h"><div class="bp-in">'
            '<a class="bp-brand" href="/"><img src="/assets/icon-192.png?v=dl" alt="" width="40" height="40">'
            '<span><b>Balitang Panalo</b><small>Good news para sa bawat Pilipino</small></span></a>'
            f'<nav class="bp-nav" aria-label="Menu">{links}</nav>'
            '<a class="bp-saved" href="/#saved" aria-label="Saved stories"><svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path d="M12 21s-8-5-8-11a4.5 4.5 0 0 1 8-3 4.5 4.5 0 0 1 8 3c0 6-8 11-8 11z" fill="currentColor"/></svg><span>Saved</span><i class="bp-n" hidden></i></a>'
            '</div></header><!-- /bp-header -->')


SAVED_JS = ("<script>(function(){try{var n=JSON.parse(localStorage.getItem('mb-saved')||'[]').length;"
            "document.querySelectorAll('.bp-n').forEach(function(i){if(n){i.textContent=n;i.hidden=false}})}catch(e){}})()</script>")


def footer():
    soc = "".join(f'<a class="bp-soc" href="{u}" target="_blank" rel="noopener">{t}</a>' for t, u in
                  (("Facebook", FB), ("TikTok", TT), ("YouTube", YT)))
    return ('<!-- bp-footer --><footer class="bp-f"><div class="bp-fin">'
            '<div class="bp-fbrand"><a class="bp-brand" href="/"><img src="/assets/icon-192.png?v=dl" alt="" width="40" height="40">'
            '<span><b>Balitang Panalo</b><small>Good news para sa bawat Pilipino</small></span></a>'
            '<p>Araw-araw na good news mula sa official pages ng gobyerno, LGUs at news outlets, isinulat sa simpleng Taglish. '
            'Laging may link sa source, walang pulitika.</p>'
            f'<p class="bp-socs">{soc}</p></div>'
            '<div><h2>Balita</h2><ul><li><a href="/#top10">Top 10 ngayong linggo</a></li><li><a href="/#lahat">Lahat ng balita</a></li>'
            '<li><a href="/kategorya/">Lahat ng topics</a></li><li><a href="/lugar/">Balita ayon sa lugar</a></li><li><a href="/feed.xml">RSS feed</a></li></ul></div>'
            '<div><h2>Gamitin</h2><ul><li><a href="/gabay/">Gabay sa benefits at ayuda</a></li><li><a href="/kalendaryo/">Kalendaryo ng holidays</a></li>'
            '<li><a href="/board-exam-results/">Board exam results</a></li><li><a href="/let-reviewer/">LET reviewer</a></li><li><a href="/#saved">Saved stories</a></li></ul></div>'
            '<div><h2>Tungkol</h2><ul><li><a href="/tungkol.html">Tungkol sa amin at pamantayan</a></li><li><a href="/tungkol.html#pagwawasto">May mali? Ipaalam sa amin</a></li>'
            '<li><a href="/sundan/">Sundan kami</a></li><li><a href="/privacy.html">Privacy policy</a></li></ul></div>'
            '</div><p class="bp-fine">Bagong sulat ang summaries; ang buong kuwento ay nasa source. Ang saved stories ay nasa device mo lang. © 2026 Balitang Panalo. <a href="/tungkol.html#copyright" style="color:inherit;text-decoration:underline">Copyright at paggamit</a></p>'
            f'</footer>{SAVED_JS}<!-- /bp-footer -->')


def thumb(key, cat, eager=False, big=False):
    bgc, fg = cat_colors(cat)
    src = f"/assets/bg/web/{key}{'' if big else '-sm'}.jpg"
    return (f'<span class="sc-img" style="--cc:{bgc};--cf:{fg}"><img src="{src}" srcset="/assets/bg/web/{key}-sm.jpg 400w, /assets/bg/web/{key}.jpg 800w" '
            f'sizes="(max-width:640px) 100vw, 420px" alt="" width="400" height="225"{"" if eager else " loading=\"lazy\""}>'
            f'<span class="sc-cat">{e(cat)}</span></span>')


def card(s, meta_html, summary=True, extra="", img=True):
    """A story card with its photo (img=False: no photo, a colored edge instead, for lists of one topic).
    meta_html: the row of BAGO / source / date / place."""
    href = f"/kuwento/{e(s['slug'])}.html"
    how = '<span class="pill-how">May Paano i-claim</span>' if (s.get("howto") or {}).get("steps") else ""
    if not img:
        bgc, fg = cat_colors(s.get("category"))
        return (f'<article class="sc noimg" style="--cc:{bgc}"><div class="sc-b"><div class="row">{meta_html}</div><h3><a href="{href}">{e(s["title"])}</a></h3>'
                + (f'<p class="sum">{e(s["summary"])}</p>' if summary else "") + (f'<div class="sc-f">{how}</div>' if how else "") + extra + '</div></article>')
    return (f'<article class="sc"><a class="sc-a" href="{href}" tabindex="-1" aria-hidden="true">{thumb(bg_key(s), s.get("category"))}</a>'
            f'<div class="sc-b"><div class="row">{meta_html}</div><h3><a href="{href}">{e(s["title"])}</a></h3>'
            + (f'<p class="sum">{e(s["summary"])}</p>' if summary else "") + (f'<div class="sc-f">{how}</div>' if how else "") + extra + '</div></article>')


# ------------------------------------------------------------------ the stylesheet
CSS = r"""/* Balitang Panalo, part of Dunong. Written by scripts/site_chrome.py: edit there, not here. */
:root{color-scheme:light dark;
--navy:#14386c;--navy2:#0d2649;--sun:#ffb733;--sun2:#ffd65c;--coral:#e8553d;--tq:#40e0d0;
--bg:light-dark(#f5f6f9,#0a1424);--card:light-dark(#ffffff,#111f35);--ink:light-dark(#0f2747,#eef3f9);--soft:light-dark(#4f6079,#a8b7ca);
--line:light-dark(#e1e6ee,#223553);--chip:light-dark(#edf1f7,#18294a);--tint:light-dark(#fff6e0,#2a2616);--link:light-dark(#1a4f9c,#8cc4ff);
--r:16px;--sh:0 1px 2px rgba(15,39,71,.06),0 10px 28px -16px rgba(15,39,71,.35)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:16.5px/1.6 "Plus Jakarta Sans",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;overflow-x:clip}
h1,h2,h3,h4{font-family:Outfit,"Plus Jakarta Sans",system-ui,sans-serif;letter-spacing:-.01em}
a{color:var(--link)}
img{max-width:100%}
:focus-visible{outline:3px solid var(--tq);outline-offset:2px;border-radius:6px}
[hidden]{display:none!important}

/* header */
.bp-h{background:var(--card);border-bottom:1px solid var(--line);padding:0 max(4vw,14px)}
.bp-in{max-width:1240px;margin:0 auto;display:flex;align-items:center;gap:8px 22px;min-height:66px;flex-wrap:wrap}
.bp-brand{display:flex;align-items:center;gap:10px;text-decoration:none;color:var(--ink);flex:none}
.bp-brand img{width:40px;height:40px;border-radius:11px;display:block}
.bp-brand b{display:block;font:800 20px/1.05 Outfit,sans-serif;letter-spacing:-.01em}
.bp-brand small{display:block;font-size:12.5px;color:var(--soft);font-weight:500;margin-top:2px}
.bp-nav{display:flex;gap:2px;margin-left:auto;font-weight:700;font-size:15px}
.bp-nav a{color:var(--ink);text-decoration:none;padding:9px 12px;border-radius:10px;white-space:nowrap}
.bp-nav a:hover{background:var(--chip)}
.bp-nav a[aria-current=page]{background:var(--navy);color:#fff}
.bp-saved{display:inline-flex;align-items:center;gap:6px;color:var(--coral);font-weight:700;font-size:15px;text-decoration:none;padding:8px 12px;border-radius:999px;border:1px solid var(--line);flex:none}
.bp-saved:hover{background:var(--chip)}
.bp-n{font-style:normal;background:var(--coral);color:#fff;border-radius:999px;font-size:12px;padding:0 7px;line-height:20px}
@media(max-width:900px){.bp-in{gap:0 12px;padding-top:8px}.bp-saved{margin-left:auto}.bp-saved span{display:none}
.bp-nav{order:3;width:100%;margin:0 calc(-1*max(4vw,14px));padding:6px max(4vw,14px) 8px;overflow-x:auto;scrollbar-width:none;width:calc(100% + 2*max(4vw,14px))}
.bp-nav::-webkit-scrollbar{display:none}.bp-nav a{padding:8px 12px;background:var(--chip);margin-right:6px;font-size:14.5px}}

/* footer */
.bp-f{background:var(--navy2);color:#d3deee;padding:44px max(4vw,14px) 26px;margin-top:56px}
.bp-fin{max-width:1240px;margin:0 auto;display:grid;grid-template-columns:1.5fr repeat(3,1fr);gap:28px}
.bp-f .bp-brand{color:#fff}.bp-f .bp-brand small{color:#a9bcd8}
.bp-f p{margin:14px 0 0;font-size:15px;max-width:30em}
.bp-f h2{color:var(--sun);font-size:15px;text-transform:uppercase;letter-spacing:.06em;margin:6px 0 10px}
.bp-f ul{list-style:none;margin:0;padding:0}.bp-f li{margin:0 0 8px}
.bp-f a{color:#fff;text-decoration:none}.bp-f ul a:hover{text-decoration:underline;text-underline-offset:3px}
.bp-socs{display:flex;flex-wrap:wrap;gap:8px}
.bp-soc{border:1px solid rgba(255,255,255,.28);border-radius:999px;padding:7px 14px;font-weight:700;font-size:14px}
.bp-soc:hover{background:rgba(255,255,255,.1)}
.bp-fine{max-width:1240px!important;margin:30px auto 0!important;padding-top:18px;border-top:1px solid rgba(255,255,255,.14);font-size:13.5px!important;color:#a9bcd8}
@media(max-width:820px){.bp-fin{grid-template-columns:1fr 1fr}.bp-fbrand{grid-column:1/-1}}
.bp-f+.dfam,.bp-f~script+.dfam{margin-top:0}
.dfam{background:var(--bg)}

/* buttons and chips */
.btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;min-height:46px;padding:0 18px;border-radius:12px;font:700 15.5px "Plus Jakarta Sans",system-ui,sans-serif;text-decoration:none;cursor:pointer;border:1px solid transparent;background:var(--coral);color:#fff}
.btn:hover{filter:brightness(1.06)}
.btn.sun{background:var(--sun);color:#1b1400}
.btn.navy{background:var(--navy);color:#fff}
.btn.line{background:var(--card);color:var(--ink);border-color:var(--line)}
.btn.ghost{background:transparent;color:#fff;border-color:rgba(255,255,255,.4)}
.btn.ghost:hover{background:rgba(255,255,255,.1)}
.btn.sm{min-height:40px;padding:0 13px;font-size:14px;border-radius:10px}
.btn[aria-pressed=true]{background:var(--coral);border-color:var(--coral);color:#fff}
.new{background:var(--coral);color:#fff;border-radius:6px;padding:1px 7px;font-weight:800;font-size:11.5px;letter-spacing:.05em;line-height:1.6}
.new[hidden]{display:none}
.pill-how{display:inline-flex;align-items:center;gap:5px;background:var(--tint);color:light-dark(#7a4b00,#ffd27a);border:1px solid light-dark(#ffe0a3,#4a3d1c);border-radius:999px;padding:2px 10px;font-weight:700;font-size:12.5px}
.pill-how:before{content:"✓";font-weight:800}
.gov{background:var(--navy);color:#fff;border-radius:6px;padding:0 7px;font-weight:700;font-size:12px}

/* meta row */
.row,.meta{display:flex;flex-wrap:wrap;gap:4px 12px;align-items:center;font-size:13.5px;color:var(--soft)}
.row a,.meta a{color:inherit;text-decoration:underline;text-decoration-color:var(--line);text-underline-offset:3px}
.row a:hover,.meta a:hover{text-decoration-color:currentColor}
.row a.cat,.meta a.cat,.cat{color:var(--ink);font-weight:700;text-decoration:none}

/* story card with photo */
.sc{background:var(--card);border:1px solid var(--line);border-radius:var(--r);overflow:hidden;display:flex;flex-direction:column;box-shadow:var(--sh);transition:transform .18s,box-shadow .18s}
.sc:hover{transform:translateY(-2px);box-shadow:0 1px 2px rgba(15,39,71,.06),0 18px 34px -18px rgba(15,39,71,.45)}
.sc-a{display:block}
.sc-img{position:relative;display:block;aspect-ratio:16/7;overflow:hidden;background:#0d2649}
.sc-img img{width:100%;height:100%;object-fit:cover;object-position:100% 45%;display:block}
.sc-cat{position:absolute;left:12px;bottom:12px;background:var(--cc);color:var(--cf);font:800 12px/1 "Plus Jakarta Sans",sans-serif;letter-spacing:.06em;text-transform:uppercase;padding:6px 9px;border-radius:4px}
.sc-b{padding:14px 16px 16px;display:flex;flex-direction:column;gap:7px;flex:1}
.sc h3{font-size:19px;line-height:1.22;margin:0}
.sc h3 a{color:var(--ink);text-decoration:none}
.sc h3 a:hover{text-decoration:underline;text-underline-offset:3px}
.sc .sum{color:var(--soft);margin:0;font-size:15px;line-height:1.55}
.sc-f{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:auto;padding-top:4px}
.sc.noimg{border-top:5px solid var(--cc)}
.bp-nav a{flex:none}
.btn{text-align:center;line-height:1.25;padding-top:8px;padding-bottom:8px}
.phero.photo{background:linear-gradient(90deg,rgba(9,22,44,.96) 30%,rgba(9,22,44,.55) 70%,rgba(9,22,44,.25)),var(--ph) right center/cover no-repeat,#0d2649}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,290px),1fr));gap:18px}
@media(prefers-reduced-motion:reduce){.sc{transition:none}.sc:hover{transform:none}}

/* page hero (subpages) */
.phero{background:radial-gradient(circle at 88% 0%,rgba(255,183,51,.35),transparent 42%),linear-gradient(135deg,#0d2649,#14386c 70%,#1d4c8a);color:#fff;padding:clamp(28px,5vw,54px) max(4vw,14px) clamp(30px,5vw,56px)}
.phero .in{max-width:1000px;margin:0 auto}
.phero h1{color:#fff;margin:6px 0 10px}
.phero p{color:#d3deee;margin:0;max-width:44em;font-size:17.5px}
.crumb{font-size:14px;margin:0 0 6px;color:#a9bcd8}.crumb a,.crumb a.cat{color:var(--sun);font-weight:700;text-decoration:none}
.phero p a{color:var(--sun)}
main>.meta:first-child,main>p.meta:first-child{margin-top:0}.crumb a:hover{text-decoration:underline}

/* generated pages (story, topic, place, date, gabay, exams, kalendaryo) */
main{max-width:860px;margin:0 auto;padding:30px max(4vw,14px) 20px}
main.wide{max-width:1240px}
/* page widths for laptop, tablet and phone (Dec 17, 2026): the page header text lines up with the content below it;
   tool and list pages use the full width; story pages and Gabay hubs get a side column on wide screens */
.phero .in{max-width:calc(860px - 2*max(4vw,14px))}
main:has(.kal),main:has(.sched),main:has(>ul.cards){max-width:1240px}
body:has(main.wide) .phero .in,body:has(.kal) .phero .in,body:has(.sched) .phero .in,body:has(main>ul.cards) .phero .in{max-width:calc(1240px - 2*max(4vw,14px))}
main:has(.kal)>p,main:has(.sched)>p,main:has(>ul.cards)>p{max-width:52em}
@media(min-width:1100px){
main:has(>article),main:has(>.toc){max-width:1240px;display:grid;column-gap:56px;align-items:start}
main:has(>article){grid-template-columns:minmax(0,1fr) 340px}
main:has(>article)>article{grid-column:1;grid-row:1/span 30}
main:has(>article)>:not(article){grid-column:2}
main:has(>article)>.rel{margin-top:0}
main:has(>article)>.rel .cards{grid-template-columns:1fr}
main:has(>.toc){grid-template-columns:250px minmax(0,1fr)}
main:has(>.toc)>*{grid-column:2}
main:has(>.toc)>.toc{grid-column:1;grid-row:1/span 60;position:sticky;top:18px;align-self:start;display:flex;flex-direction:column;flex-wrap:nowrap;gap:2px;margin:0;padding:14px;border:1px solid var(--line);border-radius:var(--r);background:var(--card);box-shadow:var(--sh)}
main:has(>.toc)>.toc::before{content:"Sa gabay na ito";font-weight:800;font-size:14px;text-transform:uppercase;letter-spacing:.04em;color:var(--soft);padding:2px 8px 6px}
main:has(>.toc)>.toc a{display:block;border:0;background:none;border-radius:8px;padding:7px 8px;font-size:15px;line-height:1.35}
main:has(>.toc)>.toc a:hover{background:var(--chip)}
body:has(main>article) .phero .in,body:has(main>.toc) .phero .in{max-width:calc(1240px - 2*max(4vw,14px))}
}
h1{font-size:clamp(30px,5vw,46px);line-height:1.08;margin:8px 0 14px;text-wrap:balance;font-weight:800}
main>h1:first-child{margin-top:4px}
.sum{font-size:18.5px;line-height:1.6}
.box{border:1px solid var(--line);background:var(--card);border-radius:var(--r);padding:20px 22px;margin:26px 0;box-shadow:var(--sh)}
.box h2{margin:0 0 10px;font-size:22px}
.box ol{margin:0;padding-left:22px}.box li{margin-bottom:8px}
.box.how{border-top:5px solid var(--sun)}
.note{color:var(--soft);font-size:15px}
.list{list-style:none;padding:0;margin:0}
.list li{padding:18px 0;border-bottom:1px solid var(--line)}
.list h2{font-size:21px;line-height:1.25;margin:6px 0}
.list h2 a{color:var(--ink);text-decoration:none}.list h2 a:hover{text-decoration:underline}
.list p{margin:0;color:var(--soft)}
.tags{display:flex;flex-wrap:wrap;gap:8px;list-style:none;padding:0}
.tags a{display:inline-block;padding:9px 15px;border-radius:999px;background:var(--card);border:1px solid var(--line);text-decoration:none;font-weight:700;color:var(--ink)}
.tags a:hover{border-color:var(--navy)}
.follow{display:flex;flex-wrap:wrap;gap:8px}
.soc{display:flex;flex-wrap:wrap;gap:6px}
.rel{margin-top:40px}.rel>h2{font-size:24px;margin:0 0 14px}
.rel ul{list-style:none;padding:0;margin:0}.rel li{padding:10px 0;border-bottom:1px solid var(--line)}
.nlbox{margin:28px 0}
.share{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:18px 0}.share b{font-size:15px;margin-right:2px}
.share a,.share button{display:inline-flex;align-items:center;gap:6px;min-height:42px;padding:0 15px;border-radius:999px;border:0;font:inherit;font-size:15px;font-weight:700;text-decoration:none;cursor:pointer;color:#fff}
.share .sh-native{background:var(--coral)}.share .sh-fb{background:#1877f2}.share .sh-ms{background:#0a7cff}.share .sh-vb{background:#7360f2}
.share .sh-copy{background:var(--chip);color:var(--ink);border:1px solid var(--line)}.share [hidden]{display:none!important}
table{border-collapse:collapse}

/* story page */
.sban{position:relative;border-radius:20px;overflow:hidden;aspect-ratio:16/6;background:#0d2649;margin:6px 0 18px;box-shadow:var(--sh)}
.sban img{width:100%;height:100%;object-fit:cover;object-position:100% 40%;display:block}
.sban .sc-cat{left:18px;bottom:18px;font-size:13px;padding:7px 11px}
.sban .sban-how{position:absolute;right:16px;bottom:16px;background:var(--sun);color:#1b1400;font-weight:800;font-size:13px;padding:6px 11px;border-radius:999px}
@media(max-width:600px){.sban{aspect-ratio:16/8;border-radius:16px}}
.lede{font-size:19.5px;line-height:1.6;margin:0 0 10px}
.src-btn{margin:26px 0 8px}
.pn{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:34px 0 0}
.pn a{display:block;border:1px solid var(--line);background:var(--card);border-radius:14px;padding:14px 16px;text-decoration:none;color:var(--ink);box-shadow:var(--sh)}
.pn a:hover{border-color:var(--navy)}
.pn small{display:block;color:var(--soft);font-weight:700;font-size:13px;margin-bottom:3px}
.pn b{display:block;line-height:1.3;font-size:16px}
.pn .nx{text-align:right;grid-column:2}
@media(max-width:560px){.pn{grid-template-columns:1fr}.pn .nx{grid-column:auto}}
.savebtn{display:inline-flex;align-items:center;gap:7px}
.follow-box{background:linear-gradient(135deg,#0d2649,#14386c);color:#fff;border:0}
.follow-box h2{color:var(--sun)}.follow-box p{color:#d3deee}
.follow-box .btn{background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.3)}
.follow-box .btn:hover{background:rgba(255,255,255,.2)}
.bc{font-size:14px;color:var(--soft);margin:0 0 12px;display:flex;flex-wrap:wrap;gap:4px 8px}.bc a{color:var(--link);font-weight:700;text-decoration:none}.bc a:hover{text-decoration:underline}.bc span[aria-hidden]{opacity:.5}
.acts{display:flex;flex-wrap:wrap;gap:10px;margin:18px 0 6px}
.cards.two{grid-template-columns:repeat(auto-fill,minmax(min(100%,300px),1fr))}
.count{color:var(--soft);font-size:14.5px;margin:0 0 16px}
@media print{.bp-h,.bp-f,.share,.nlbox,.follow-box,.pn,.bp-saved{display:none!important}}
"""


def write_css():
    p = os.path.join(ROOT, "assets", "site.css")
    old = open(p, encoding="utf-8").read() if os.path.exists(p) else ""
    if old != CSS:
        open(p, "w", encoding="utf-8").write(CSS)


# ------------------------------------------------------------------ put the chrome on every page
OLD_FONTS = re.compile(r'<link href="https://fonts\.googleapis\.com/css2\?family=Archivo[^"]*" rel="stylesheet"><style>h1,h2,h3\{font-family:Outfit,Archivo,system-ui,sans-serif\}</style>')
OLD_HEADER = re.compile(r'<header><a href="[^"]*">☀ Balitang Panalo</a>.*?</header>', re.S)
OLD_CSS = re.compile(r'<style>\.nlbox\{margin:28px 0\}:root\{.*?</style>', re.S)
OLD_FOOTER = re.compile(r'<footer>.*?</footer>', re.S)


def _swap(html_, start, end, new, old_rx=None, before=None):
    rx = re.compile(re.escape(start) + r".*?" + re.escape(end), re.S)
    if rx.search(html_):
        return rx.sub(lambda m: new, html_, count=1)
    if old_rx is not None and old_rx.search(html_):
        return old_rx.sub(lambda m: new, html_, count=1)
    if before and before in html_:
        i = html_.find(before)
        return html_[:i] + new + html_[i:]
    return html_


ACTIVE = (("gabay/", "gabay"), ("kalendaryo/", "kalendaryo"), ("board-exam-results/", "exams"), ("let-reviewer/", "let"),
          ("kategorya/", "topics"), ("lugar/", "topics"))


def chrome(html_, rel):
    if 'http-equiv="refresh"' in html_:
        return html_
    active = next((k for p, k in ACTIVE if rel.startswith(p)), "home" if rel == "index.html" else "")
    html_ = _swap(html_, "<!-- bp-head -->", "<!-- /bp-head -->", head(), OLD_FONTS, "</head>")
    html_ = html_.replace('<meta name="theme-color" content="#13294b">', "")
    html_ = OLD_CSS.sub("", html_)   # the old inline look of story/list pages (site.css has the new one)
    html_ = _swap(html_, "<!-- bp-header -->", "<!-- /bp-header -->", header(active), OLD_HEADER)
    html_ = _swap(html_, "<!-- bp-footer -->", "<!-- /bp-footer -->", footer(), OLD_FOOTER,
                  "<!-- dunong-family -->" if "<!-- dunong-family -->" in html_ else "</body>")
    html_ = lift(html_)
    # the header goes right after the Dunong bar (or <body>) when a page had none
    if "<!-- bp-header -->" not in html_:
        i = html_.find("<!-- /dunong-bar -->")
        i = i + len("<!-- /dunong-bar -->") if i >= 0 else html_.find(">", html_.find("<body")) + 1
        html_ = html_[:i] + "\n" + header(active) + html_[i:]
    return html_


LIFT = re.compile(r'<main>\s*(?:<(p|div) class="meta">(?P<crumb>.*?)</\1>\s*)?<h1>(?P<h1>.*?)</h1>\s*(?:<p class="sum">(?P<sum>.*?)</p>)?', re.S)


def lift(html_):
    """Moves a page's title and intro from the top of <main> into the navy page header (gabay, kalendaryo,
    board exams, tungkol, privacy), so every page opens the same way."""
    m = LIFT.search(html_)
    if not m or 'class="phero' in html_:
        return html_
    crumb = '<a href="/">Balitang Panalo</a>'
    if m.group("crumb"):
        links = re.findall(r'<a [^>]*>.*?</a>', m.group("crumb"))
        if links:
            crumb += " › " + " › ".join(links)
    sub = f'<p>{m.group("sum")}</p>' if m.group("sum") else ""
    hero = f'<div class="phero"><div class="in"><p class="crumb">{crumb}</p><h1>{m.group("h1")}</h1>{sub}</div></div>\n<main>'
    return html_[:m.start()] + hero + html_[m.end():]


SKIP = ("kit/", "google", "sundan/")


def chrome_all(root=ROOT):
    write_css(); make_thumbs()
    n = 0
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if not d.startswith(".")]
        for fn in fns:
            if not fn.endswith(".html"):
                continue
            p = os.path.join(dp, fn); rel = os.path.relpath(p, root).replace(os.sep, "/")
            if rel.startswith(SKIP):
                continue
            old = open(p, encoding="utf-8").read(); new = chrome(old, rel)
            if new != old:
                open(p, "w", encoding="utf-8").write(new); n += 1
    return n


if __name__ == "__main__":
    print(chrome_all())
