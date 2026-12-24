#!/usr/bin/env python3
"""Board exam pages from exams.json (called by build_pages.py; can also run alone).

- board-exam-results/index.html : hub with every exam's next schedule + latest exam news
- board-exam-results/<slug>.html : one page per exam (latest results, news, next schedule)
- board-exam-results/pasado-ka-na.html : what new passers do next (PRC oath, registration, ID; Bar oath)
Stories in stories.json with "exam": "<slug>" are listed on that exam's page and on the hub.
Returns the list of page paths for the sitemap.
"""
import json, os, html, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from let_links import let_box
from site_chrome import head as site_head, header as site_header, footer as site_footer
from share import JS as SHARE_JS, bar as share_bar
from datetime import datetime, timezone, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://balita.dunong.org"
DIR = "board-exam-results"
e = lambda s: html.escape(str(s or ""), quote=True)
safe = lambda u: u if isinstance(u, str) and u.startswith("https://") else "#"

PRC_RESULTS = "https://prc.gov.ph/articles/exam-results?page=1"
LERIS = "https://online.prc.gov.ph/"
PRC_FAQ = "https://www.prc.gov.ph/prc-frequently-asked-questions"
LERIS_GUIDE = "https://www.prc.gov.ph/sites/default/files/LERIS-Online-Step-by-Step-Procedure-v5.pdf"
BAR_OATH = "https://mb.com.ph/2026/02/05/5594-bar-exams-passers-take-oath-sign-roll-of-attorneys-on-friday-feb-6-at-philippine-arena"

EXTRA_CSS = """table.sched{width:100%;border-collapse:collapse;font-size:15px;margin:8px 0 4px}.sched th,.sched td{text-align:left;padding:10px 8px;border-bottom:1px solid var(--line);vertical-align:top}
.sched th{font-size:13px;color:var(--soft);font-weight:600}.facts{padding-left:20px}.facts li{margin-bottom:8px}.src{font-size:13px;color:var(--soft);white-space:nowrap}
.steps{padding-left:22px}.steps li{margin-bottom:10px}.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,220px),1fr));gap:10px;list-style:none;padding:0}
.cards a{display:block;padding:14px;border:1px solid var(--line);border-radius:12px;background:var(--chip);text-decoration:none;font-weight:700}.cards small{display:block;font-weight:400;color:var(--soft);margin-top:4px}
@media(max-width:600px){.sched thead{display:none}.sched tr{display:block;border-bottom:1px solid var(--line);padding:8px 0}.sched td{display:block;border:0;padding:2px 0}.sched td::before{content:attr(data-l) ": ";font-weight:600;color:var(--soft)}}"""


def page(path, title, desc, body, css, up="../", ld=None):
    url = f"{SITE}/{path}"
    ldj = f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False).replace("<", "\\u003c")}</script>' if ld else ""
    return f"""<!DOCTYPE html>
<html lang="fil"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><link rel="icon" href="/assets/icon-192.png?v=dl"><link rel="apple-touch-icon" href="/assets/apple-touch-icon.png?v=dl"><meta name="robots" content="max-image-preview:large">
<title>{e(title)} | Balitang Panalo</title>
<meta name="description" content="{e(desc)}"><link rel="canonical" href="{url}">
<meta property="og:type" content="website"><meta property="og:site_name" content="Balitang Panalo"><meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{url}"><meta property="og:image" content="{SITE}/assets/top10-latest.png">
{site_head()}{ldj}
<style>{css}
{EXTRA_CSS}</style><!-- Cloudflare Web Analytics --><script type='module' src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{{"token": "1e44b1f675a64f3a876abb4aa68a72d7"}}'></script><!-- End Cloudflare Web Analytics --></head><body>
{site_header()}
<main>{body}
{share_bar(url, title)}
<section class="nlbox"><script async data-uid="bd1ffc061b" src="https://balitang-panalo.kit.com/bd1ffc061b/index.js"></script><script>(function(s){{function c(){{s.style.display='';var v=[].some.call(s.children,function(n){{return n.tagName!=='SCRIPT'&&n.offsetHeight>0}});s.style.display=v?'':'none'}}setTimeout(c,4000);new MutationObserver(function(){{setTimeout(c,300)}}).observe(s,{{childList:true,subtree:true}})}})(document.currentScript.closest('section')||document.currentScript.parentNode)</script></section>
<p><a href="{up}{DIR}/">Lahat ng board exam</a> · <a href="{up}kalendaryo/">Kalendaryo</a> · <a href="{up}">← Lahat ng good news</a></p></main>
{SHARE_JS}{site_footer()}
</body></html>
"""


# Stories about an exam's results are matched by keywords when they don't carry an "exam" field.
KEYWORDS = [
    ("bar", ["bar exam", "bar passers", "bar topnotcher", "bar examinations", "bar results"]),
    ("nursing", ["nursing board", "nurse licensure", "nurses licensure", "nle ", "pnle", "nursing licensure"]),
    ("let", ["licensure examination for professional teachers", "lept", " let ", "teachers board", "teachers' board", "let passers", "let results"]),
    ("criminology", ["criminolog"]),
    ("cpa", ["cpale", "cpa board", "certified public accountant", "cpa licensure", "accountancy board"]),
    ("civil-engineering", ["civil engineer"]),
    ("physicians", ["physician licensure", "physicians licensure", "ple ", "medical board exam", "physician board"]),
]
EXAMWORDS = ["board exam", "licensure exam", "licensure examination", "passers", "topnotcher", "passing rate", "bar exam", "exam results"]
EXTRA_KW = []   # filled from exams.json "keywords" in build()


def guess_exam(s):
    t = " " + " ".join([s.get("title", ""), s.get("summary", "")]).lower() + " "
    if not any(w in t for w in EXAMWORDS):
        return None
    for slug, words in KEYWORDS + EXTRA_KW:
        if any(w in t for w in words):
            return slug
    return None


def sched_table(rows, with_name=False, places=False):
    parts = any(r.get("part") for r in rows)
    head = (("<th>Board exam</th>" if with_name else "") + ("<th>Exam</th>" if parts else "")
            + "<th>Petsa ng exam</th><th>Huling araw ng filing</th><th>Target na labas ng resulta</th>"
            + ("<th>Testing centers</th>" if places else ""))
    trs = []
    for r in rows:
        name = f'<td data-l="Board exam"><a href="{r["slug"]}.html">{e(r["name"])}</a></td>' if with_name else ""
        pt = f'<td data-l="Exam">{e(r.get("part"))}</td>' if parts else ""
        note = f'<br><small class="note">{e(r["note"])}</small>' if r.get("note") else ""
        pl = f'<td data-l="Saan">{e(r.get("places") or "—")}</td>' if places else ""
        trs.append(f'<tr>{name}{pt}<td data-l="Petsa">{e(r["exam"])}{note}</td><td data-l="Filing">{e(r.get("deadline"))}</td><td data-l="Resulta">{e(r.get("results"))}</td>{pl}</tr>')
    return f'<table class="sched"><thead><tr>{head}</tr></thead><tbody>{"".join(trs)}</tbody></table>'


MON = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}


def first_date(text):
    """First calendar date in strings like 'Jan 19 and 21, 2027', 'Jun 29–Jul 1, 2027', 'Apr 5, 6, 12 at 13, 2027'."""
    import re
    m = re.search(r"([A-Za-z]{3})[a-z]*\.? (\d{1,2}).*?(\d{4})", str(text))
    if not m or m.group(1).lower() not in MON:
        return None
    try:
        return datetime(int(m.group(3)), MON[m.group(1).lower()], int(m.group(2))).date()
    except ValueError:
        return None


def official_link(x):
    lists = [l for l in (x.get("latest") or {}).get("lists", []) if l.get("list")]
    if x["board"] == "PRC" and lists:
        return (f"https://drive.google.com/file/d/{lists[0]['list']}/view", "PRC: listahan ng pumasa")
    return (PRC_RESULTS, "PRC: listahan ng pumasa") if x["board"] == "PRC" else ("https://sc.judiciary.gov.ph/", "Supreme Court")


def results_table(exams, srt, today):
    """Latest result of EVERY exam: our newest story about it (or the verified summary in exams.json), plus a link
    to the official list of passers. Exams without a result yet show the next target release date."""
    done, waiting = [], []
    for x in exams:
        st = next((s for s in srt if s.get("exam") == x["slug"]), None)
        url, label = official_link(x)
        offl = f'<a href="{url}" rel="noopener">{e(label)}</a>'
        lt = x.get("latest") or {}
        if st:
            res = f'<a href="../kuwento/{e(st["slug"])}.html">{e(st["title"])}</a>'
            when = datetime.strptime(st["date"], "%Y-%m-%d").date()
        elif lt.get("facts"):
            res = f'<a href="{x["slug"]}.html">{e(lt.get("label"))}: {e(lt["facts"][-1 if len(lt["facts"]) < 2 else 1]["text"])}</a>'
            when = None
        else:
            nr = next((r for r in x.get("next", []) if (first_date(r.get("results")) or today) >= today), None)
            waiting.append((first_date(nr.get("results")) if nr else None, x, nr, offl))
            continue
        done.append((when or datetime(2000, 1, 1).date(), x, res, offl))
    done.sort(key=lambda t: t[0], reverse=True)
    waiting.sort(key=lambda t: (t[0] is None, t[0] or today))
    trs = [f'<tr><td data-l="Board exam"><a href="{x["slug"]}.html">{e(x["short"])}</a></td><td data-l="Resulta">{res}</td><td data-l="Opisyal">{offl}</td></tr>'
           for _, x, res, offl in done]
    trs += [f'<tr><td data-l="Board exam"><a href="{x["slug"]}.html">{e(x["short"])}</a></td><td data-l="Resulta">Wala pang 2027 na resulta. '
            f'Target na labas: {e(nr["results"] if nr else "TBA")}</td><td data-l="Opisyal">{offl}</td></tr>' for _, x, nr, offl in waiting]
    return ('<h2 id="resulta">Pinakabagong resulta ng lahat ng board exams</h2>'
            '<p class="note">Ang buong listahan ng mga pumasa ay nasa opisyal na website ng PRC (o ng Supreme Court para sa Bar). Dito namin inilalagay ang buod: '
            'ilan ang pumasa, passing rate, topnotchers at top schools.</p>'
            '<table class="sched"><thead><tr><th>Board exam</th><th>Pinakabagong resulta</th><th>Opisyal na listahan</th></tr></thead>'
            f'<tbody>{"".join(trs)}</tbody></table>')


# ---- Passers lists, Top 10 and search wording (added Dec 17, 2026) ----
# exams.json "latest" may carry: "released" (YYYY-MM-DD), "prc" (PRC announcement URL),
# "lists": [{"label", "list": Google Drive file id of PRC's List of Successful Examinees, "top10": Drive id of PRC's Top 10 file}],
# "top10": [{"rank", "name", "school", "rating"}] (names as printed by PRC or a major outlet), "top10Source", "top10Label".
# We never copy the full list of passers: PRC's own file is shown inside our page (Google Drive preview) and linked.
FIL_MON = {"enero": "January", "pebrero": "February", "marso": "March", "abril": "April", "mayo": "May", "hunyo": "June",
           "hulyo": "July", "agosto": "August", "setyembre": "September", "oktubre": "October", "nobyembre": "November",
           "disyembre": "December"}
FIL_MON_OF = ["", "Enero", "Pebrero", "Marso", "Abril", "Mayo", "Hunyo", "Hulyo", "Agosto", "Setyembre", "Oktubre", "Nobyembre", "Disyembre"]
drive_view = lambda i: f"https://drive.google.com/file/d/{i}/view"
drive_prev = lambda i: f"https://drive.google.com/file/d/{i}/preview"

PASSERS_CSS = """.findbox{border:2px solid var(--sun,#ffb733);border-radius:14px;padding:16px;margin:18px 0;background:var(--chip)}
.findbox h2{margin-top:0}.listbtns{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0}.listbtns .btn{margin:0}
.embed{margin:10px 0}.embed iframe{width:100%;height:80vh;min-height:520px;border:1px solid var(--line);border-radius:10px;background:#fff}
.showlist{font:inherit;font-weight:700;padding:10px 14px;border-radius:10px;border:1px solid var(--line);background:#fff;cursor:pointer}
table.top10{width:100%;border-collapse:collapse;font-size:15px}.top10 th,.top10 td{text-align:left;padding:8px;border-bottom:1px solid var(--line)}
.top10 td.rk{font-weight:800;width:44px}.faq h3{font-size:17px;margin:16px 0 4px}"""

EMBED_JS = """<script>document.querySelectorAll('.showlist').forEach(function(b){b.addEventListener('click',function(){var w=document.getElementById(b.dataset.for);
if(!w)return;if(!w.firstChild){var f=document.createElement('iframe');f.src=b.dataset.src;f.title=b.dataset.title;f.loading='lazy';f.allow='autoplay';w.appendChild(f)}
var open=w.hidden;w.hidden=!open;b.textContent=open?'Itago ang listahan':b.dataset.label;});});</script>"""


def en_label(label):
    """'Nobyembre–Disyembre 2026' -> 'November–December 2026' (for English search words)."""
    out = str(label or "")
    for f, en in FIL_MON.items():
        out = out.replace(f.capitalize(), en).replace(f, en)
    return out


def fil_date(iso):
    try:
        d0 = datetime.strptime(iso, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return ""
    return f"{FIL_MON_OF[d0.month]} {d0.day}, {d0.year}"


def abbr(x):
    import re
    m = re.search(r"\(([^)]+)\)", x.get("name", ""))
    if not m:
        return ""
    a = m.group(1).split("/")[-1].strip()
    # Only a real abbreviation like NLE or CPALE; "(oral)" in a name is a note, not an abbreviation.
    return a if re.fullmatch(r"[A-Z][A-Z0-9-]{1,9}", a) else ""


def find_name_box(x, lt):
    lists = [l for l in lt.get("lists", []) if l.get("list")]
    prc = safe(lt.get("prc")) if lt.get("prc") else official_link(x)[0]
    if x["board"] != "PRC":
        return ""
    btns, embeds = [], []
    for i, l in enumerate(lists):
        wid = f"list-{i}"
        lab = f'Listahan ng pumasa: {l["label"]}' if len(lists) > 1 else "Listahan ng pumasa"
        btns.append(f'<a class="btn" href="{drive_view(e(l["list"]))}" rel="noopener" target="_blank">📋 Buksan ang {e(lab)} (PRC)</a>')
        embeds.append(f'<button type="button" class="showlist" data-for="{wid}" data-src="{drive_prev(e(l["list"]))}" data-title="{e(lab)} – opisyal na file ng PRC" '
                      f'data-label="👀 Ipakita dito ang {e(lab)}">👀 Ipakita dito ang {e(lab)}</button><div class="embed" id="{wid}" hidden></div>')
    if not lists:
        btns.append(f'<a class="btn" href="{prc}" rel="noopener" target="_blank">📋 Buksan ang listahan ng pumasa (PRC)</a>')
    label = lt.get("label")
    return ('<section class="findbox" id="hanapin"><h2>🔎 Hanapin ang pangalan mo</h2>'
            f'<p>Narito ang <strong>opisyal na listahan ng pumasa</strong> sa {e(x["short"])} board exam{(" (" + e(label) + ")") if label else ""}, mula mismo sa PRC. '
            'Puwede mo itong buksan o tingnan dito mismo sa page na ito.</p>'
            f'<div class="listbtns">{"".join(btns)}</div>{"".join(embeds)}'
            '<ol class="steps"><li><strong>Sa cellphone:</strong> i-tap ang button sa itaas para buksan ang listahan. Naka-alphabetical ito ayon sa apelyido, kaya mag-scroll sa unang letra ng apelyido mo. '
            'Kung bubukas sa Google Drive o PDF viewer, gamitin ang search (🔍) o ang menu (⋮) › &quot;Find&quot; at i-type ang apelyido mo.</li>'
            '<li><strong>Sa computer:</strong> buksan ang listahan, pindutin ang <strong>Ctrl + F</strong> (o <strong>⌘ + F</strong> sa Mac), at i-type ang apelyido mo.</li>'
            '<li>Wala ang pangalan mo? I-check ang spelling at gitnang pangalan. Ang resulta ng ilang examinees ay puwedeng &quot;withheld&quot; muna ng PRC. '
            f'Para sa rating mo (pasado man o hindi), mag-log in sa <a href="{LERIS}" rel="noopener">LERIS (online.prc.gov.ph)</a> ilang araw matapos ang release.</li></ol>'
            f'<p class="note">Ang listahan ay file ng PRC; hindi namin kinokopya o binabago ang mga pangalan. Opisyal na anunsyo: <a href="{prc}" rel="noopener">prc.gov.ph</a>.</p></section>')


def top10_box(x, lt):
    rows = lt.get("top10") or []
    t10 = [l for l in lt.get("lists", []) if l.get("top10")]
    if not rows and not t10:
        return ""
    out = [f'<section class="box" id="top10"><h2>🏆 Top 10 (topnotchers): {e(x["short"])} board exam {e(lt.get("label"))}</h2>']
    if rows:
        cap = f' ({e(lt["top10Label"])})' if lt.get("top10Label") else ""
        trs = "".join(f'<tr><td class="rk">{e(r.get("rank"))}</td><td>{e(r.get("name"))}</td><td>{e(r.get("school") or "—")}</td><td>{e(r.get("rating"))}</td></tr>' for r in rows)
        out.append(f'<table class="top10"><thead><tr><th>#</th><th>Pangalan{cap}</th><th>Paaralan</th><th>Rating</th></tr></thead><tbody>{trs}</tbody></table>')
        n = len({r.get("rank") for r in rows})
        more = " Kumpletong Top 10 sa opisyal na file ng PRC sa ibaba." if n < 10 and t10 else ""
        out.append(f'<p class="note">Source: <a href="{e(safe(lt.get("top10Source")))}" rel="noopener">report</a>.{more}</p>')
    else:
        out.append('<p>Ang mga examinee na may pinakamataas na rating ay nasa opisyal na Top 10 file ng PRC:</p>')
    if t10:
        btns, embeds = [], []
        for i, l in enumerate(t10):
            lab = f'Top 10: {l["label"]}' if len(t10) > 1 else "Top 10"
            btns.append(f'<a class="btn" href="{drive_view(e(l["top10"]))}" rel="noopener" target="_blank">🏆 Opisyal na {e(lab)} (PRC)</a>')
            embeds.append(f'<button type="button" class="showlist" data-for="top-{i}" data-src="{drive_prev(e(l["top10"]))}" data-title="{e(lab)} – opisyal na file ng PRC" '
                          f'data-label="👀 Ipakita dito ang {e(lab)}">👀 Ipakita dito ang {e(lab)}</button><div class="embed" id="top-{i}" hidden></div>')
        out.append(f'<div class="listbtns">{"".join(btns)}</div>{"".join(embeds)}')
    out.append("</section>")
    return "".join(out)


def results_intro(x, lt):
    if not lt.get("facts"):
        return ""
    rel = fil_date(lt.get("released"))
    first = lt["facts"][0]["text"]
    a = abbr(x)
    return (f'<p class="sum">Lumabas na ang resulta ng <strong>{e(x["name"])}</strong> para sa {e(lt.get("label"))}'
            + (f", inilabas ng {e(x['board'])} noong {e(rel)}" if rel else "") + f". {e(first)} "
            + f'Sa page na ito: ang <a href="#hanapin">opisyal na listahan ng pumasa</a> (list of passers), ang <a href="#top10">Top 10</a>, '
            + f'passing rate, at ang schedule ng susunod na {e(a or x["short"])} exam.</p>')


def faq(x, lt, rows):
    a = abbr(x)
    nm = a or x["short"]
    qa = []
    lab, lab_en = lt.get("label"), en_label(lt.get("label"))
    if lt.get("facts"):
        if lt.get("released"):
            qa.append((f'Kailan lumabas ang {nm} results {lab_en}?', f'Inilabas ng {x["board"]} ang resulta ng {x["name"]} ({lab}) noong {fil_date(lt["released"])}.'))
        qa.append((f'Ilan ang pumasa sa {nm} {lab_en}?', " ".join(f["text"] for f in lt["facts"][:2])))
        if x["board"] == "PRC":
            qa.append((f'Saan makikita ang list of passers ng {nm} {lab_en}?',
                       'Nasa opisyal na listahan ng PRC, na puwede mong buksan o tingnan mismo sa page na ito (Hanapin ang pangalan mo). Naka-alphabetical ito ayon sa apelyido.'))
        if lt.get("top10"):
            r = lt["top10"][0]
            qa.append((f'Sino ang topnotcher ng {nm} {lab_en}?', f'No. 1 si {r["name"]}' + (f' ng {r["school"]}' if r.get("school") else "") + f' ({r["rating"]}).'))
    nr = next((r for r in rows if r.get("results")), None)
    if nr:
        qa.append((f'Kailan ang susunod na {nm} board exam?', f'Ayon sa PRC schedule: exam sa {nr["exam"]}, huling araw ng filing {nr.get("deadline") or "TBA"}, at target na labas ng resulta {nr["results"]}.'))
    if x["board"] == "PRC":
        qa.append(('Pasado na ako. Ano ang next?', 'Mag-oath-taking at mag-initial registration sa PRC (LERIS) para makuha ang PRC ID at Certificate of Registration. Nasa aming gabay na "Pasado ka na! Ano ang next?" ang step-by-step.'))
    if not qa:
        return "", None
    html_ = '<section class="faq"><h2>Mga madalas itanong</h2>' + "".join(f'<h3>{e(q)}</h3><p>{e(ans)}</p>' for q, ans in qa) + "</section>"
    ld = {"@context": "https://schema.org", "@type": "FAQPage", "inLanguage": "fil",
          "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}} for q, ans in qa]}
    return html_, ld


HUB_CSS = """.rescards{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,290px),1fr));gap:12px;list-style:none;padding:0;margin:12px 0 6px}
.rescards li{border:2px solid var(--line);border-radius:14px;padding:14px;background:#fff;display:flex;flex-direction:column;gap:6px}
.rescards li.fresh{border-color:var(--sun,#ffb733)}.rescards h3{margin:0;font-size:18px}.rescards h3 a{text-decoration:none}
.rescards .when{font-size:13px;color:var(--soft)}.rescards .fact{font-size:15px;margin:0}.rescards .acts{display:flex;flex-wrap:wrap;gap:6px;margin-top:auto}
.rescards .acts a{display:inline-block;padding:9px 12px;border-radius:10px;font-weight:700;text-decoration:none;font-size:14px}
.rescards .acts a.main{background:#e8553e;color:#fff}.rescards .acts a.sec{border:1px solid var(--line);background:var(--chip)}
.bago{display:inline-block;background:var(--sun,#ffb733);color:#14386c;font-weight:800;font-size:12px;border-radius:6px;padding:1px 6px;margin-left:6px;vertical-align:middle}
.jump{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:10px 0 4px}.jump select{font:inherit;padding:10px;border-radius:10px;border:1px solid var(--line);max-width:100%}
.jump button{font:inherit;font-weight:700;padding:10px 14px;border-radius:10px;border:0;background:#14386c;color:#fff;cursor:pointer}"""


def results_first(exams, today):
    """Top of the hub: newest results as cards with straight links to the list of passers and Top 10,
    plus a picker that jumps to any exam's 'Hanapin ang pangalan mo' box."""
    have = [x for x in exams if (x.get("latest") or {}).get("released") and (x.get("latest") or {}).get("facts")]
    have.sort(key=lambda x: x["latest"]["released"], reverse=True)
    if not have:
        return ""
    cards = []
    for x in have[:9]:
        lt = x["latest"]
        d0 = datetime.strptime(lt["released"], "%Y-%m-%d").date()
        fresh = (today - d0).days <= 7
        lists = [l for l in lt.get("lists", []) if l.get("list")]
        acts = [f'<a class="main" href="{x["slug"]}.html#hanapin">🔎 List of passers</a>']
        if lt.get("top10") or any(l.get("top10") for l in lists):
            acts.append(f'<a class="sec" href="{x["slug"]}.html#top10">🏆 Top 10</a>')
        if lists:
            acts.append(f'<a class="sec" href="https://drive.google.com/file/d/{e(lists[0]["list"])}/view" rel="noopener" target="_blank">PRC file</a>')
        cards.append(f'<li class="{"fresh" if fresh else ""}"><h3><a href="{x["slug"]}.html#hanapin">{e(x["short"])}</a>{"<span class=bago>BAGO</span>" if fresh else ""}</h3>'
                     f'<span class="when">{e(lt.get("label"))} · inilabas {e(fil_date(lt["released"]))}</span>'
                     f'<p class="fact">{e(next((f["text"] for f in lt["facts"] if "pumasa" in f["text"].lower()), lt["facts"][0]["text"]))}</p><div class="acts">{"".join(acts)}</div></li>')
    opts = "".join(f'<option value="{x["slug"]}.html#hanapin">{e(x["short"])} ({e(x["latest"].get("label"))})</option>'
                   for x in sorted(have, key=lambda x: x["short"].lower()))
    jump = ('<form class="jump" onsubmit="var v=this.q.value;if(v)location.href=v;return false">'
            f'<label for="q"><strong>Hanapin ang resulta ng exam mo:</strong></label><select id="q" name="q"><option value="">Piliin ang board exam…</option>{opts}</select>'
            '<button type="submit">Tingnan ang listahan</button></form>')
    return ('<section id="listahan"><h2>📋 Pinakabagong resulta: list of passers at Top 10</h2>'
            '<p>I-tap ang exam mo para makita ang <strong>opisyal na listahan ng pumasa</strong> mula sa PRC at hanapin ang pangalan mo, dito mismo sa Balitang Panalo.</p>'
            + jump + f'<ul class="rescards">{"".join(cards)}</ul>'
            + '<p class="note"><a href="#resulta">Tingnan ang resulta ng lahat ng board exams ↓</a></p></section>')


# ---- Pagbati: congratulations card maker from Dunong Agapay, shown inside our pages (added Dec 17, 2026) ----
PAGBATI = "https://agapay.dunong.org/pagbati/"
TITLES = {"nursing": "Registered Nurse", "let": "Licensed Professional Teacher", "cpa": "Certified Public Accountant",
          "criminology": "Registered Criminologist", "civil-engineering": "Licensed Civil Engineer", "physicians": "Licensed Physician",
          "dentistry": "Licensed Dentist", "pharmacy": "Licensed Pharmacist", "medical-technology": "Registered Medical Technologist",
          "physical-therapy": "Licensed Physical Therapist", "occupational-therapy": "Licensed Occupational Therapist",
          "radiologic-technology": "Registered Radiologic Technologist", "midwifery": "Registered Midwife", "bar": "Attorney"}
PB_STYLES = [("classic", "🎓 Klasik"), ("licensed", "🪪 Licensed na!"), ("top", "🏆 Topnotcher"), ("family", "👨‍👩‍👧 Mula sa pamilya"),
             ("church", "⛪ Mula sa church"), ("retake", "💪 Hindi sumuko"), ("self", "🙌 Para sa sarili kong post")]
PAGBATI_CSS = """.pagbati form{display:grid;gap:8px;margin:10px 0}.pagbati label{font-weight:700;font-size:14px}
.pagbati input{font:inherit;padding:10px;border-radius:10px;border:1px solid var(--line);width:100%;box-sizing:border-box}
.pagbati .row{display:grid;gap:8px;grid-template-columns:repeat(auto-fit,minmax(min(100%,220px),1fr))}
.pagbati button{font:inherit;font-weight:800;padding:12px 16px;border-radius:10px;border:0;background:#e8553e;color:#fff;cursor:pointer;justify-self:start}
.pbstyles{display:flex;flex-wrap:wrap;gap:6px;border:0;padding:0;margin:4px 0}.pbstyles legend{font-weight:700;font-size:14px;margin-bottom:4px}
.pbstyles label{display:inline-flex;align-items:center;gap:6px;padding:8px 12px;border:1px solid var(--line);border-radius:999px;background:#fff;cursor:pointer;font-weight:600;font-size:14px}
.pbstyles input{width:auto;margin:0}.pbstyles label:has(input:checked){border-color:#e8553e;background:#fff1ee}
.pbframe iframe{width:100%;height:88vh;min-height:640px;border:1px solid var(--line);border-radius:12px;background:#fff}"""
PAGBATI_JS = """<script>(function(){var f=document.getElementById('pbform');if(!f)return;f.addEventListener('submit',function(ev){ev.preventDefault();
var st=f.querySelector('input[name=pbstyle]:checked');var q=new URLSearchParams({occ:'board',bx:'1',lang:'tl',embed:'1',prof:f.dataset.prof||'',style:st?st.value:'classic',name:f.pbname.value.trim(),sub:f.pbsub.value.trim(),from:f.pbfrom.value.trim()});
var u='""" + PAGBATI + """?'+q.toString(),w=document.getElementById('pbwrap'),fr=w.querySelector('iframe');fr.src=u;w.hidden=false;
document.getElementById('pbopen').href=u.replace('&embed=1','');w.scrollIntoView({behavior:'smooth',block:'start'});});})();</script>"""


def pagbati_box(x=None, lt=None):
    sub = ""
    if x:
        t = TITLES.get(x["slug"])
        sub = t if t else f'Pasado sa {x["short"]} Board Exam'
        if lt and lt.get("label"):
            sub += f' · {lt["label"]}'
    who = f' sa {e(x["short"])} board exam' if x else " sa board exam"
    return ('<section class="box pagbati" id="pagbati"><h2>🎓 Pumasa ang kakilala mo? Gumawa ng pagbati</h2>'
            f'<p>Gumawa ng congratulations card para sa pumasa{who}: 7 estilo (pati Topnotcher, mula sa pamilya o church, at para sa sarili mong post), may titulo gaya ng Engr., Atty. o RN, Bible verse, at puwedeng lagyan ng litrato. '
            'Libre, walang sign-up. I-download, i-share sa Facebook o Messenger, o i-print.</p>'
            f'<form id="pbform" data-prof="{e(x["slug"]) if x else ""}">'
            + '<fieldset class="pbstyles"><legend>Estilo ng card</legend>'
            + "".join(f'<label><input type="radio" name="pbstyle" value="{v}"{" checked" if v == "classic" else ""}> {lab}</label>' for v, lab in PB_STYLES)
            + '</fieldset><div class="row"><div><label for="pbname">Pangalan ng pumasa</label><input id="pbname" name="pbname" maxlength="80" placeholder="hal. Maria Santos" required></div>'
            f'<div><label for="pbsub">Linya sa ilalim ng pangalan</label><input id="pbsub" name="pbsub" maxlength="80" value="{e(sub)}"></div>'
            '<div><label for="pbfrom">Mula kay / sa (optional)</label><input id="pbfrom" name="pbfrom" maxlength="80" placeholder="hal. Pamilya Santos"></div></div>'
            '<button type="submit">🎉 Gumawa ng card</button></form>'
            '<div class="pbframe" id="pbwrap" hidden><iframe title="Pagbati: congratulations card maker" loading="lazy" allow="web-share; clipboard-write"></iframe>'
            f'<p class="note">Puwede mong palitan ang kulay, font, size at mensahe, at maglagay ng litrato. <a id="pbopen" href="{PAGBATI}" rel="noopener" target="_blank">Buksan nang buo sa bagong tab →</a></p></div>'
            f'<p class="note">Gamit ang <a href="{PAGBATI}" rel="noopener">Pagbati</a> ng Dunong Agapay. Nasa device mo lang ang mga litrato.</p></section>')


GROUPS = ["Pinaka-inaabangan", "Health", "Engineering", "Architecture at Design", "Business at Real Estate",
          "Education at Social Sciences", "Agriculture, Science at Environment"]


def story_list(items, up="../"):
    if not items:
        return ""
    return '<ul class="list">' + "".join(
        f'<li><div class="meta"><span>{e(datetime.strptime(s["date"], "%Y-%m-%d").strftime("%b %-d, %Y"))}</span><span>{e(s.get("source"))}</span></div>'
        f'<h2><a href="{up}kuwento/{e(s["slug"])}.html">{e(s["title"])}</a></h2><p>{e(s["summary"])}</p></li>' for s in items) + "</ul>"


def build(stories, css):
    data = json.load(open(os.path.join(ROOT, "exams.json"), encoding="utf-8"))
    exams = data["exams"]
    os.makedirs(os.path.join(ROOT, DIR), exist_ok=True)
    EXTRA_KW[:] = [(x["slug"], x["keywords"]) for x in exams if x.get("keywords")]
    today = datetime.now(timezone(timedelta(hours=8))).date()
    tagged = []
    for s in stories:
        if not s.get("slug"):
            continue
        slug = s.get("exam") or guess_exam(s)
        if slug:
            tagged.append(dict(s, exam=slug))
    srt = sorted(tagged, key=lambda s: s["date"], reverse=True)
    out = []
    sch = data.get("scheduleSource") or {}
    sch_note = f'<p class="note">Schedule: <a href="{e(safe(sch.get("url")))}" rel="noopener">{e(sch.get("label"))}</a>. Ang petsa ng resulta ay target ng PRC at puwedeng magbago. Huling na-check: {e(data.get("updated"))}.</p>'

    # per-exam pages
    for x in exams:
        mine = [s for s in srt if s.get("exam") == x["slug"]]
        lt = x.get("latest") or {}
        facts = "".join(f'<li>{e(f["text"])} <a class="src" href="{e(safe(f.get("url")))}" rel="noopener">source</a></li>' for f in lt.get("facts", []))
        official = (f'Opisyal na resulta: <a href="{PRC_RESULTS}" rel="noopener">PRC Exam Results (prc.gov.ph)</a>. Ang application ay sa <a href="{LERIS}" rel="noopener">LERIS (online.prc.gov.ph)</a>.'
                    if x["board"] == "PRC" else 'Opisyal na resulta: inilalabas ng Supreme Court sa website nito at sa verified social media accounts nito.')
        rows = x.get("next", [])
        srcs = "".join(f' <a class="src" href="{e(safe(r["source"]))}" rel="noopener">source</a>' for r in rows if r.get("source"))
        a = abbr(x)
        has = bool(facts)
        h1 = (f'{x["short"]} Board Exam Results {en_label(lt.get("label"))}: List of Passers at Top 10' if has
              else f'{x["short"]} Board Exam Results at Schedule 2027')
        faq_html, faq_ld = faq(x, lt, x.get("next", []))
        body = (f'<div class="meta"><a class="cat" href="./">Board Exam Results</a><span>{e(x["board"])}</span>'
                + (f'<span>Inilabas: {e(fil_date(lt.get("released")))}</span>' if lt.get("released") else "") + '</div>'
                f'<h1>{e(h1)}</h1>' + (results_intro(x, lt) if has else f'<p class="sum">{e(x["about"])}</p>')
                + (find_name_box(x, lt) if has else "")
                + (f'<section class="box"><h2>Buod ng resulta: {e(lt.get("label"))}</h2><ul class="facts">{facts}</ul></section>' if facts else "")
                + (top10_box(x, lt) if has else "")
                + (pagbati_box(x, lt) if has else "")
                + (f'<p>{e(x["about"])}</p>' if has else "")
                + (f'<h2>Mga balita tungkol sa {e(x["short"])} board exam</h2>{story_list(mine)}' if mine else "")
                + ("" if has else f'<p class="btnrow"><a class="btn" href="{official_link(x)[0]}" rel="noopener">📋 Buong listahan ng mga pumasa ({e(official_link(x)[1].split(":")[0])})</a></p>')
                + f'<h2>Schedule ng {e(x["short"])} board exam</h2>{sched_table(rows, places=any(r.get("places") for r in rows))}'
                + (f'<p class="note">{e(x.get("nextNote"))}{srcs}</p>' if x.get("nextNote") or srcs else "")
                + (sch_note if x["board"] == "PRC" else "")
                + f'<p>{official}</p>'
                + (let_box(full=True) if x["slug"] == "let" else "")
                + '<section class="box"><h2>🎉 Pasado ka na? Ano ang next?</h2><p>Oath-taking, registration at paano kunin ang PRC ID: <a href="pasado-ka-na.html">basahin ang step-by-step guide →</a></p></section>'
                + faq_html + ((EMBED_JS + PAGBATI_JS) if has else ""))
        lab_en = en_label(lt.get("label"))
        if has:
            title = f'{a + " " if a and a not in x["short"] else ""}{x["short"]} Board Exam Result {lab_en}: List of Passers, Top 10'
            desc = (f'{x["name"]} result {lab_en}: opisyal na list of passers ng PRC (hanapin ang pangalan mo), Top 10 topnotchers, '
                    f'passing rate, at schedule ng susunod na exam.')[:300]
        else:
            title = f'{x["short"]} Board Exam Results at Schedule 2027'
            desc = f'{x["name"]}: pinakabagong resulta, topnotchers, at schedule ng susunod na exam sa 2027 (petsa, filing deadline at target na labas ng resulta).'
        ld = [{"@context": "https://schema.org", "@type": "WebPage", "name": h1, "description": desc,
              "inLanguage": "fil", "url": f"{SITE}/{DIR}/{x['slug']}.html", "dateModified": data.get("updated"),
              "publisher": {"@type": "Organization", "name": "Balitang Panalo", "url": SITE + "/"}}]
        if faq_ld:
            ld.append(faq_ld)
        open(os.path.join(ROOT, DIR, f"{x['slug']}.html"), "w", encoding="utf-8").write(
            page(f"{DIR}/{x['slug']}.html", title, desc, body, css + PASSERS_CSS + PAGBATI_CSS, ld=ld))
        out.append(f"{DIR}/{x['slug']}.html")

    # hub
    def upcoming(x):
        for r in x.get("next", []):
            d0 = first_date(r.get("exam"))
            if d0 and d0 >= today:
                return r, d0
        return None, None
    soon = []
    for x in exams:
        for r in x.get("next", []):
            d0 = first_date(r.get("exam"))
            if d0 and today <= d0 <= today + timedelta(days=75):
                soon.append((d0, dict(r, slug=x["slug"], name=x["short"])))
    soon.sort(key=lambda t: t[0])
    secs = []
    for g in GROUPS + sorted({x.get("group", "Iba pa") for x in exams} - set(GROUPS)):
        xs = [x for x in exams if x.get("group", "Iba pa") == g]
        if not xs:
            continue
        lis = []
        for x in sorted(xs, key=lambda x: x["short"].lower()) if g != GROUPS[0] else xs:
            r, _ = upcoming(x)
            lis.append(f'<li><a href="{x["slug"]}.html">{e(x["short"])}<small>Susunod: {e(r["exam"] if r else "TBA")}</small></a></li>')
        secs.append(f'<h2>{e(g)}</h2><ul class="cards">{"".join(lis)}</ul>')
    body = ('<h1>Board Exam Results 2026–2027: List of Passers, Top 10 at Schedule</h1>'
            f'<p class="sum">Hanapin ang pangalan mo sa opisyal na list of passers ng PRC, tingnan ang Top 10, at alamin ang schedule ng {len(exams)} board exams at ang Bar. Ina-update tuwing may bagong resulta.</p>'
            + results_first(exams, today)
            + pagbati_box()
            + (f'<h2>Pinakabagong balita sa board exams</h2>{story_list(srt[:6])}' if srt else "")
            + '<section class="box"><h2>🎉 Pasado ka na?</h2><p><a href="pasado-ka-na.html">Step-by-step: oath-taking, PRC registration at PRC ID →</a></p></section>'
            + let_box()
            + results_table(exams, srt, today)
            + (f'<h2>Mga exam sa susunod na 75 araw</h2>{sched_table([r for _, r in soon], with_name=True)}' if soon else "")
            + "".join(secs) + sch_note +
            f'<p>Opisyal na resulta ng PRC: <a href="{PRC_RESULTS}" rel="noopener">prc.gov.ph</a>. Ang Bar results ay mula sa Supreme Court.</p>')
    desc = ("Board exam results, list of passers at Top 10 ng lahat ng PRC board exams at Bar: Nursing, LET, Criminology, CPA, Engineering, "
            "Medical Technology, Pharmacy, Architecture at iba pa. Petsa ng exam, filing deadline at labas ng resulta.")
    open(os.path.join(ROOT, DIR, "index.html"), "w", encoding="utf-8").write(page(f"{DIR}/", "Board Exam Results 2026–2027: List of Passers, Top 10 at Schedule", desc, body + PAGBATI_JS, css + HUB_CSS + PAGBATI_CSS))
    out.insert(0, f"{DIR}/")

    # passers guide
    body = ('<div class="meta"><a class="cat" href="./">Board Exam Results</a><span>Gabay</span></div>'
            '<h1>Pasado ka na! Ano ang next? Oath-taking, PRC registration at PRC ID</h1>'
            '<p class="sum">Congratulations! 🎉 Bago ka makapag-practice ng propesyon mo, may ilang hakbang pa: oath-taking, initial registration sa PRC, at pagkuha ng Certificate of Registration at PRC ID.</p>'
            '<section class="box"><h2>1. Oath-taking</h2><ul class="facts">'
            f'<li>Kailangan ito bago ka makapag-practice. Mag-register o mag-confirm ng oath-taking online sa LERIS; may &quot;E-Oath&quot; tab kung saan pipiliin mo ang profession at application number, magse-set ng appointment, at magbabayad. <a class="src" href="{LERIS_GUIDE}" rel="noopener">source</a></li>'
            f'<li>Sa face-to-face oath-taking, sina-scan ang QR-coded Oath Form. Kapag hindi na-tag ang attendance mo, hindi ka makakatuloy sa initial registration. <a class="src" href="{PRC_FAQ}" rel="noopener">source</a></li>'
            '</ul></section>'
            '<section class="box"><h2>2. Initial registration (online sa LERIS)</h2><ol class="steps">'
            f'<li>Gumawa ng account sa <a href="{LERIS}" rel="noopener">online.prc.gov.ph</a> at i-verify ang email mo.</li>'
            '<li>Punan ang personal at education details at mag-upload ng ID photo (.jpg).</li>'
            '<li>Piliin ang &quot;Initial Registration&quot;, ang profession mo at ang application number.</li>'
            '<li>Mag-book ng appointment sa PRC regional office at magbayad online o sa PRC.</li>'
            '<li>I-print ang form at pumunta sa appointment mo.</li>'
            f'</ol><p class="note">Source: <a href="{LERIS_GUIDE}" rel="noopener">PRC LERIS step-by-step guide</a></p></section>'
            '<section class="box"><h2>3. Mga dadalhin at bayad</h2><ul class="facts">'
            f'<li>Screenshot ng system-generated Registration Form at isang valid government-issued ID. May dagdag na requirements ang ilang propesyon. Kailangang personal na mag-register at pumirma sa Roster. <a class="src" href="{PRC_FAQ}" rel="noopener">source</a></li>'
            f'<li>Bayad: ₱600 registration + ₱450 annual = ₱1,050 para sa baccalaureate-degree professions; ₱450 + ₱420 = ₱870 para sa non-baccalaureate. <a class="src" href="{PRC_FAQ}" rel="noopener">source</a></li>'
            '</ul></section>'
            '<section class="box"><h2>4. PRC ID at Certificate of Registration</h2>'
            f'<p>Ayon sa PRC, ang Certificate of Registration at/o Professional ID ay ibinibigay sa mismong araw ng registration mo. <a class="src" href="{PRC_FAQ}" rel="noopener">source</a></p></section>'
            '<section class="box"><h2>Para sa Bar passers</h2>'
            f'<p>Nanunumpa ang mga bagong abogado sa harap ng Supreme Court sa isang special en banc session, at pagkatapos ay pumipirma sa Roll of Attorneys, ang huling hakbang para maging ganap na abogado. <a class="src" href="{BAR_OATH}" rel="noopener">source</a></p></section>'
            '<p class="note">Ang schedule ng oath-taking at registration ay inaanunsyo ng PRC kada exam. Laging i-check ang opisyal na anunsyo sa prc.gov.ph bago pumunta, dahil puwedeng magbago ang proseso at bayad.</p>')
    desc = "Pasado sa board exam? Step-by-step na gabay sa PRC oath-taking, initial registration sa LERIS, mga requirements at bayad, at pagkuha ng PRC ID, pati ang Bar oath."
    ld = {"@context": "https://schema.org", "@type": "WebPage", "name": "Pasado ka na! Ano ang next?", "description": desc, "inLanguage": "fil",
          "url": f"{SITE}/{DIR}/pasado-ka-na.html", "dateModified": data.get("updated"), "publisher": {"@type": "Organization", "name": "Balitang Panalo", "url": SITE + "/"}}
    open(os.path.join(ROOT, DIR, "pasado-ka-na.html"), "w", encoding="utf-8").write(
        page(f"{DIR}/pasado-ka-na.html", "Pasado ka na! Ano ang next? PRC oath-taking, registration at PRC ID", desc, body, css, ld=ld))
    out.append(f"{DIR}/pasado-ka-na.html")
    return out


if __name__ == "__main__":
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from build_pages import CSS
    st = json.load(open(os.path.join(ROOT, "stories.json"), encoding="utf-8"))["stories"]
    print("\n".join(build(st, CSS)))
    from site_chrome import chrome_all; chrome_all()
