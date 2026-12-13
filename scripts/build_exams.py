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
<link href="https://fonts.googleapis.com/css2?family=Archivo:wght@400;600;800&family=Outfit:wght@600;700;800&display=swap" rel="stylesheet"><style>h1,h2,h3{font-family:Outfit,Archivo,system-ui,sans-serif}</style>{ldj}
<style>{css}
{EXTRA_CSS}</style><!-- Cloudflare Web Analytics --><script type='module' src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{{"token": "1e44b1f675a64f3a876abb4aa68a72d7"}}'></script><!-- End Cloudflare Web Analytics --></head><body>
<header><a href="{up}">☀ Balitang Panalo</a><span class="soc"><a class="fb" href="https://www.facebook.com/profile.php?id=61596695147756" rel="noopener">Facebook</a> <a class="fb" href="https://www.tiktok.com/@balitang.panalo" rel="noopener">TikTok</a> <a class="fb" href="https://www.youtube.com/@BalitangPanalo" rel="noopener">YouTube</a> <a class="fb" href="https://www.instagram.com/balitangpanalo/" rel="noopener">Instagram</a></span></header>
<main>{body}
{share_bar(url, title)}
<section class="nlbox"><script async data-uid="bd1ffc061b" src="https://balitang-panalo.kit.com/bd1ffc061b/index.js"></script><script>(function(s){{function c(){{s.style.display='';var v=[].some.call(s.children,function(n){{return n.tagName!=='SCRIPT'&&n.offsetHeight>0}});s.style.display=v?'':'none'}}setTimeout(c,4000);new MutationObserver(function(){{setTimeout(c,300)}}).observe(s,{{childList:true,subtree:true}})}})(document.currentScript.closest('section')||document.currentScript.parentNode)</script></section>
<p><a href="{up}{DIR}/">Lahat ng board exam</a> · <a href="{up}kalendaryo/">Kalendaryo</a> · <a href="{up}">← Lahat ng good news</a></p></main>
{SHARE_JS}<footer>Balitang Panalo · Araw-araw na good news para sa bawat Pilipino · <a href="{up}tungkol.html">Tungkol sa amin at pamantayan</a> · <a href="{up}tungkol.html#pagwawasto">May mali? Ipaalam sa amin</a> · <a href="{up}privacy.html">Privacy policy</a></footer>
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
        body = (f'<div class="meta"><a class="cat" href="./">Board Exam Results</a><span>{e(x["board"])}</span></div>'
                f'<h1>{e(x["short"])} Board Exam Results at Schedule 2027</h1><p class="sum">{e(x["about"])}</p>'
                + (f'<section class="box"><h2>Pinakabagong resulta: {e(lt.get("label"))}</h2><ul class="facts">{facts}</ul></section>' if facts else "")
                + (f'<h2>Mga balita tungkol sa {e(x["short"])} board exam</h2>{story_list(mine)}' if mine else "")
                + f'<p class="btnrow"><a class="btn" href="{official_link(x)[0]}" rel="noopener">📋 Buong listahan ng mga pumasa ({e(official_link(x)[1].split(":")[0])})</a></p>'
                + f'<h2>Schedule ng {e(x["short"])} board exam</h2>{sched_table(rows, places=any(r.get("places") for r in rows))}'
                + (f'<p class="note">{e(x.get("nextNote"))}{srcs}</p>' if x.get("nextNote") or srcs else "")
                + (sch_note if x["board"] == "PRC" else "")
                + f'<p>{official}</p>'
                + '<section class="box"><h2>🎉 Pasado ka na? Ano ang next?</h2><p>Oath-taking, registration at paano kunin ang PRC ID: <a href="pasado-ka-na.html">basahin ang step-by-step guide →</a></p></section>')
        desc = f'{x["name"]}: pinakabagong resulta, topnotchers, at schedule ng susunod na exam sa 2027 (petsa, filing deadline at target na labas ng resulta).'
        ld = {"@context": "https://schema.org", "@type": "WebPage", "name": f'{x["short"]} Board Exam Results at Schedule 2027', "description": desc,
              "inLanguage": "fil", "url": f"{SITE}/{DIR}/{x['slug']}.html", "dateModified": data.get("updated"),
              "publisher": {"@type": "Organization", "name": "Balitang Panalo", "url": SITE + "/"}}
        open(os.path.join(ROOT, DIR, f"{x['slug']}.html"), "w", encoding="utf-8").write(
            page(f"{DIR}/{x['slug']}.html", f'{x["short"]} Board Exam Results at Schedule 2027', desc, body, css, ld=ld))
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
    body = ('<h1>Board Exam Results at Schedule 2027</h1>'
            f'<p class="sum">Lahat ng {len(exams)} board exam ng PRC at ang Bar: schedule ng 2027 exams, filing deadline, target na labas ng resulta, testing centers, at mga pinakabagong resulta at topnotchers. Ina-update tuwing may bagong resulta.</p>'
            '<section class="box"><h2>🎉 Pasado ka na?</h2><p><a href="pasado-ka-na.html">Step-by-step: oath-taking, PRC registration at PRC ID →</a></p></section>'
            + (f'<h2>Pinakabagong balita sa board exams</h2>{story_list(srt[:12])}' if srt else "")
            + results_table(exams, srt, today)
            + (f'<h2>Mga exam sa susunod na 75 araw</h2>{sched_table([r for _, r in soon], with_name=True)}' if soon else "")
            + "".join(secs) + sch_note +
            f'<p>Opisyal na resulta ng PRC: <a href="{PRC_RESULTS}" rel="noopener">prc.gov.ph</a>. Ang Bar results ay mula sa Supreme Court.</p>')
    desc = ("Board exam results at schedule 2027 ng lahat ng PRC board exams at Bar: Nursing, LET, Criminology, CPA, Engineering, "
            "Medical Technology, Pharmacy, Architecture at iba pa. Petsa ng exam, filing deadline at labas ng resulta.")
    open(os.path.join(ROOT, DIR, "index.html"), "w", encoding="utf-8").write(page(f"{DIR}/", "Board Exam Results at Schedule 2027", desc, body, css))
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
