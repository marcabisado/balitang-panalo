#!/usr/bin/env python3
"""Build the "Kalendaryo" page: dates worth remembering, each with a source.

Sources of dates:
  - calendar.json  (hand-edited): holidays from the official proclamation, deadlines, festivals, sales, etc.
      {"events": [{"date": "YYYY-MM-DD", "end": "YYYY-MM-DD" (optional), "title": Taglish,
                   "type": "Holiday" | "Special day" | "Deadline" | "Payout" | "Benefits" | "Trabaho" | "Event" | "Festival" | "Sale" | "Paalala",
                   "region": optional, "note": optional one Taglish line,
                   "source": outlet or office, "url": https URL,
                   "more": optional [{"label": ..., "url": https URL}], extra links shown after the source}]}
  - stories.json: a story may carry "when": [{"date": ..., "end": optional, "what": short Taglish label,
    "type": optional, same values as above; default from the story's category}].
    Those dates link to the story page.
  - Long weekends are worked out here from the nationwide "Holiday" and "Special day" entries plus weekends.

Writes kalendaryo/index.html and kalendaryo.ics (a calendar feed people can add to their phone).
Run by build_pages.py; can also be run alone: python3 scripts/build_calendar.py
"""
import re, json, os, sys, html, hashlib
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from let_links import let_box
from site_chrome import head as site_head, header as site_header, footer as site_footer
from share import JS as SHARE_JS, bar as share_bar
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://balita.dunong.org"
MNL = timezone(timedelta(hours=8))
e = lambda s: html.escape(str(s or ""), quote=True)
DAYS = ["Lun", "Mar", "Miy", "Huw", "Biy", "Sab", "Lin"]
MONTHS = ["Enero", "Pebrero", "Marso", "Abril", "Mayo", "Hunyo", "Hulyo", "Agosto", "Setyembre", "Oktubre", "Nobyembre", "Disyembre"]
COLORS = {"Holiday": "#c2477e", "Special day": "#d26b9b", "Long weekend": "#e8553d", "Deadline": "#b3261e",
          "Payout": "#e0752d", "Benefits": "#e0752d", "Event": "#1b9aaa", "Festival": "#7a5cc4", "Sale": "#a61e4d", "Paalala": "#5b6b80",
          "Trabaho": "#1f8a8a"}
FILTERS = [("lahat", "Lahat"), ("holiday", "Holidays at long weekends"), ("pera", "Benefits at payouts"),
           ("trabaho", "Trabaho"), ("event", "Events at festivals"), ("sale", "Sale at Promo")]
GROUP = {"Holiday": "holiday", "Special day": "holiday", "Long weekend": "holiday", "Payout": "pera", "Benefits": "pera", "Deadline": "pera",
         "Trabaho": "trabaho", "Event": "event", "Festival": "event", "Sale": "sale", "Paalala": "lahat"}
CAT2TYPE = {"Benefits": "Benefits", "Health": "Event", "Jobs & Economy": "Trabaho", "Sale at Promo": "Sale",
            "Community": "Event", "Arts": "Event", "Sports": "Event", "Education": "Event", "Faith": "Event",
            "Infrastructure": "Paalala", "Nature": "Event", "Achievers": "Event", "Inspiring": "Event"}

def d(s):
    return datetime.strptime(s, "%Y-%m-%d").date()

def fmt(x):
    return f"{x.strftime('%b')} {x.day}"

def span_text(a, b):
    if not b or b == a:
        return f"{DAYS[a.weekday()]}, {fmt(a)}"
    if a.month == b.month:
        return f"{fmt(a)}–{b.day}"
    return f"{fmt(a)}–{fmt(b)}"

def collect(stories):
    cal_path = os.path.join(ROOT, "calendar.json")
    cal = json.load(open(cal_path, encoding="utf-8")) if os.path.exists(cal_path) else {"events": []}
    out = []
    for ev in cal.get("events", []):
        out.append({"start": d(ev["date"]), "end": d(ev.get("end") or ev["date"]), "title": ev["title"],
                    "type": ev.get("type", "Paalala"), "region": ev.get("region"), "note": ev.get("note"),
                    "more": ev.get("more") or [], "link": ev.get("url"), "linktext": "Source: " + ev.get("source", "") if ev.get("source") else "Source",
                    "uid": f"cal-{ev['date']}-{hashlib.md5(ev['title'].encode()).hexdigest()[:10]}@balita.dunong.org"})
    for s in stories:
        for i, w in enumerate(s.get("when") or []):
            if not w.get("date"):
                continue
            out.append({"start": d(w["date"]), "end": d(w.get("end") or w["date"]), "title": w.get("what") or s["title"],
                        "type": w.get("type") or CAT2TYPE.get(s.get("category"), "Event"), "region": s.get("region"),
                        "note": None, "howto": bool((s.get("howto") or {}).get("steps")),
                        "link": f"{SITE}/kuwento/{s['slug']}.html", "story": s,
                        "linktext": "Basahin" + (" at alamin kung paano i-claim" if (s.get("howto") or {}).get("steps") else ""),
                        "uid": f"{s['id']}-{i}@balita.dunong.org"})
    return drop_repeats(out)

STOP = set("ng sa mga ang na at para o kay ni si the of and libre libreng 2026 2027".split())

def same_event(a, b):
    """Two entries for one thing: same dates, and most of the shorter title's words are in the other one."""
    if a["start"] != b["start"] or a["end"] != b["end"]: return False
    ra, rb = a.get("region"), b.get("region")
    if ra and rb and ra != rb and "Metro Manila" not in (ra, rb): return False
    w = [set(re.findall(r"[a-z0-9ñ]+", x["title"].lower())) - STOP for x in (a, b)]
    small = min(w, key=len)
    return len(small) >= 3 and len(w[0] & w[1]) / len(small) >= 0.65

def drop_repeats(events):
    """Keeps one entry per event: the one linked to a story with claim steps, else the first."""
    out = []
    for ev in events:
        k = next((i for i, x in enumerate(out) if same_event(x, ev)), None)
        if k is None: out.append(ev)
        elif ev.get("howto") and not out[k].get("howto"): out[k] = ev
    return out

def long_weekends(events, today, until):
    off = set()
    for ev in events:
        if ev["type"] in ("Holiday", "Special day") and not ev.get("region"):
            x = ev["start"]
            while x <= ev["end"]:
                off.add(x); x += timedelta(days=1)
    runs, x = [], today - timedelta(days=3)
    while x <= until:
        if x in off or x.weekday() >= 5:
            a = x
            while x + timedelta(days=1) in off or (x + timedelta(days=1)).weekday() >= 5:
                x += timedelta(days=1)
            if (x - a).days + 1 >= 3 and any(a + timedelta(days=k) in off for k in range((x - a).days + 1)):
                runs.append((a, x))
        x += timedelta(days=1)
    return [{"start": a, "end": b, "title": f"Long weekend: {(b - a).days + 1} araw na walang pasok sa trabaho",
             "type": "Long weekend", "region": None, "note": "Batay sa holidays na idineklara ng Malacañang; para sa private workers, sundin pa rin ang schedule ng employer.",
             "link": None, "linktext": "", "uid": f"lw-{a}@balita.dunong.org"} for a, b in runs if b >= today]

def page(events, lws, today):
    """Ongoing items (started before today) show "hanggang <end>" in the date box."""
    from build_pages import CSS, FB, TT, YT
    def item(ev):
        t = ev["type"]; col = COLORS.get(t, "#5b6b80")
        dd, lab = ev["start"], DAYS[ev["start"].weekday()]
        if ev["start"] < today <= ev["end"]:
            dd, lab = ev["end"], "hanggang"
        when = span_text(ev["start"], ev["end"] if ev["end"] != ev["start"] else None)
        link = (f'<a href="{e(ev["link"])}"{" rel=\"noopener\"" if not ev["link"].startswith(SITE) else ""}>{e(ev["linktext"])}</a>'
                if ev.get("link") else "")
        link = " · ".join([link] * bool(link) + [f'<a href="{e(m["url"])}">{e(m["label"])}</a>' for m in ev.get("more") or []])
        return (f'<li class="ev" data-g="{GROUP.get(t, "lahat")}" data-end="{ev["end"]}">'
                f'<div class="dt"><b>{dd.day}</b><span>{lab}</span></div><div>'
                f'<div class="meta"><span class="tag" style="background:{col}">{e(t)}</span><span>{e(when)}</span>'
                + (f'<span>{e(ev["region"])}</span>' if ev.get("region") else "")
                + (f'<span class="how">May Paano i-claim</span>' if ev.get("howto") else "")
                + f'</div><h3>{e(ev["title"])}</h3>'
                + (f'<p class="note">{e(ev["note"])}</p>' if ev.get("note") else "")
                + (f'<p class="lnk">{link}</p>' if link else "") + "</div></li>")
    allev = sorted(events + lws, key=lambda x: (x["start"], x["type"] != "Long weekend"))
    upcoming = [x for x in allev if x["end"] >= today]
    months, body = {}, []
    # things already going on (they started before today) get their own group at the top, so each month's
    # list stays in date order
    ongoing = [x for x in upcoming if x["start"] < today]
    if ongoing:
        body.append('<section class="mon"><h2>Nangyayari ngayon</h2><ul class="cal">' + "".join(item(x) for x in sorted(ongoing, key=lambda x: x["end"])) + "</ul></section>")
    for ev in upcoming:
        if ev["start"] < today:
            continue
        months.setdefault((ev["start"].year, ev["start"].month), []).append(ev)
    for (y, m), evs in months.items():
        body.append(f'<section class="mon"><h2>{MONTHS[m - 1]} {y}</h2><ul class="cal">' + "".join(item(x) for x in evs) + "</ul></section>")
    # --- the month-grid calendar (a real wall calendar, Sunday first like Philippine calendars) ---
    WK = ["Lin", "Lun", "Mar", "Miy", "Huw", "Biy", "Sab"]
    gridev = [x for x in allev if x["type"] != "Long weekend"]
    data = []
    for i, x in enumerate(gridev):
        x["_i"] = i
        data.append({"s": str(x["start"]), "e": str(x["end"]), "t": x["title"], "y": x["type"], "r": x.get("region") or "",
                     "n": x.get("note") or "", "l": x.get("link") or "", "lt": x.get("linktext") or "", "m": [[m["label"], m["url"]] for m in x.get("more") or []],
                     "h": 1 if x.get("howto") else 0, "g": GROUP.get(x["type"], "lahat"), "c": COLORS.get(x["type"], "#5b6b80")})
    for x in lws:
        data.append({"s": str(x["start"]), "e": str(x["end"]), "t": x["title"], "y": x["type"], "r": "", "n": x["note"], "l": "",
                     "lt": "", "h": 0, "g": "holiday", "c": COLORS["Long weekend"]})
    off = {}
    for x in gridev:
        if x["type"] in ("Holiday", "Special day") and not x.get("region"):
            k = x["start"]
            while k <= x["end"]:
                off.setdefault(k, x["type"]); k += timedelta(days=1)
    lwdays = set()
    for x in lws:
        k = x["start"]
        while k <= x["end"]:
            lwdays.add(k); k += timedelta(days=1)
    rank = {"Holiday": 0, "Special day": 1, "Deadline": 2, "Payout": 3, "Benefits": 3}
    last = max([x["end"] for x in allev if x["end"] >= today] + [today])
    last = min(last, today + timedelta(days=400))
    months_list, y, m = [], today.year, today.month
    while (y, m) <= (last.year, last.month):
        months_list.append((y, m)); m += 1
        if m == 13: y, m = y + 1, 1
    grids = []
    for gi, (y, m) in enumerate(months_list):
        first = date(y, m, 1)
        nxt = date(y + (m == 12), m % 12 + 1, 1)
        cur = first - timedelta(days=(first.weekday() + 1) % 7)
        cells = []
        while cur < nxt or cur.weekday() != 6:
            if cur.month != m:
                cells.append('<div class="cd out" aria-hidden="true"></div>')
            else:
                todays = [x for x in gridev if x["start"] <= cur <= x["end"]
                          and ((x["end"] - x["start"]).days <= 6 or cur == x["start"] or cur == first)]
                todays.sort(key=lambda x: (rank.get(x["type"], 5), x["start"]))
                cls = "cd" + (" hol" if cur in off else "") + (" lw" if cur in lwdays else "") + (" sun" if cur.weekday() == 6 else "")
                chips = "".join(
                    f'<span class="c" data-g="{GROUP.get(x["type"], "lahat")}" style="--c:{COLORS.get(x["type"], "#5b6b80")}" title="{e(x["title"])}">'
                    f'<i>{e(x["title"])}</i></span>' for x in todays)
                lbl = f'{cur.day} {MONTHS[m - 1]}' + (f', {len(todays)} petsa' if todays else '')
                cells.append(f'<div class="{cls}" data-d="{cur}" tabindex="0" role="button" aria-label="{e(lbl)}">'
                             f'<span class="dn">{cur.day}</span><span class="cs">{chips}</span><span class="more" hidden></span></div>')
            cur += timedelta(days=1)
        grids.append(f'<section class="mg" data-ym="{y}-{m:02d}"><h2 class="mh">{MONTHS[m - 1]} {y}</h2>'
                     '<div class="wk">' + "".join(f'<span>{w}</span>' for w in WK) + '</div>'
                     f'<div class="gd">{"".join(cells)}</div></section>')
    legend = "".join(f'<span><i style="background:{COLORS[k]}"></i>{e(v)}</span>' for k, v in
                     [("Holiday", "Holiday"), ("Special day", "Special day"), ("Long weekend", "Long weekend"),
                      ("Benefits", "Benefits at payout"), ("Deadline", "Deadline"), ("Trabaho", "Trabaho"),
                      ("Event", "Event"), ("Festival", "Festival"), ("Sale", "Sale"), ("Paalala", "Paalala")])
    calendar_html = ('<section class="kal" aria-label="Kalendaryo"><div class="kl">'
                     '<div class="nav"><button type="button" class="pv" aria-label="Nakaraang buwan">‹</button>'
                     '<b class="mt"></b><button type="button" class="nx" aria-label="Susunod na buwan">›</button>'
                     '<button type="button" class="td">Ngayon</button></div>'
                     + "".join(grids) +
                     f'<p class="lg">{legend}</p></div>'
                     '<div id="dp" class="dp" hidden aria-live="polite"></div></section>'
                     f'<script type="application/json" id="kal-data">{json.dumps(data, ensure_ascii=False).replace("</", "<\\/")}</script>')
    nextlw = [x for x in lws if x["end"] >= today][:3]
    lwbox = ""
    if nextlw:
        lwbox = ('<section class="box"><h2>Susunod na long weekends</h2><ul class="lw">' + "".join(
            f'<li><b>{e(span_text(x["start"], x["end"]))}</b> · {(x["end"] - x["start"]).days + 1} araw</li>' for x in nextlw)
            + '</ul><p class="note">Batay sa Proclamation ng Malacañang. Puwede pang madagdagan ng special holidays sa inyong lugar.</p></section>')
    letbox = let_box() if any("LET" in x["title"] and x["start"] >= today for x in events) else ""
    chips = '<div class="chips" role="group" aria-label="Filter">' + "".join(
        f'<button type="button" data-f="{k}"{" aria-pressed=\"true\"" if k == "lahat" else ""}>{e(v)}</button>' for k, v in FILTERS) + "</div>"
    intro = ("Mga petsang dapat tandaan: holidays at long weekends, payout at deadline ng benefits, job fairs, "
             "festivals at malalaking sale. Lahat may source, at may link sa buong kuwento.")
    extra_css = """.chips{display:flex;flex-wrap:wrap;gap:8px;margin:18px 0}.chips button{font:inherit;font-size:15px;font-weight:600;padding:8px 14px;border-radius:999px;border:1px solid var(--line);background:var(--chip);color:var(--ink);cursor:pointer}.chips button[aria-pressed=true]{background:var(--ink);color:var(--bg)}
.mon h2{font-size:24px;margin:30px 0 4px;border-bottom:3px solid var(--ink);padding-bottom:6px}.cal{list-style:none;padding:0;margin:0}.ev{display:grid;grid-template-columns:72px 1fr;gap:14px;padding:14px 0;border-bottom:1px solid var(--line)}
.dt{text-align:center;border:1px solid var(--line);border-radius:12px;padding:6px 0;height:max-content;background:var(--chip)}.dt b{display:block;font-size:24px;line-height:1.1}.dt span{font-size:13px;color:var(--soft)}
.ev h3{font-size:19px;line-height:1.3;margin:4px 0}.ev p{margin:2px 0}.tag{color:#fff;border-radius:6px;padding:1px 8px;font-weight:700;font-size:13px}.how{background:var(--sun);color:#0f2a4a;border-radius:6px;padding:1px 8px;font-weight:700;font-size:13px}.lnk a{font-weight:700}
[hidden]{display:none!important}
.lw{margin:0;padding-left:20px}.sub{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0 0}
.kal{background:var(--card);border:1px solid var(--line);border-radius:var(--r);box-shadow:var(--sh);padding:14px;margin:8px 0 26px}
.kal .nav{display:flex;align-items:center;gap:8px;margin-bottom:10px}.kal .nav .mt{flex:1;text-align:center;font-family:Outfit,inherit;font-size:22px}
.kal .nav button{font:inherit;font-weight:700;border:1px solid var(--line);background:var(--chip);color:var(--ink);border-radius:10px;min-width:42px;height:40px;font-size:20px;cursor:pointer}
.kal .nav button.td{font-size:14px;padding:0 12px}.kal .nav button:disabled{opacity:.35;cursor:default}
.js .mg .mh{display:none}.mg .mh{font-size:22px;margin:18px 0 8px}
.wk,.gd{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:4px}.wk span{text-align:center;font-size:13px;font-weight:700;color:var(--soft);padding:2px 0}.wk span:first-child{color:var(--coral)}
.cd{min-height:96px;border:1px solid var(--line);border-radius:10px;padding:4px;background:var(--bg);cursor:pointer;display:flex;flex-direction:column;gap:3px;overflow:hidden;position:relative}
.cd.out{background:transparent;border-color:transparent;cursor:default}.cd:hover,.cd:focus-visible{outline:2px solid var(--link);outline-offset:-1px}
.cd .dn{font-weight:800;font-size:15px;line-height:1}.cd.sun .dn,.cd.hol .dn{color:var(--coral)}
.cd.hol{background:color-mix(in srgb,#e8553d 13%,var(--card))}.cd.lw{box-shadow:inset 0 -4px 0 #e8553d}
.cd.today{outline:3px solid var(--sun);outline-offset:-2px}.cd.today .dn{background:var(--sun);color:#0f2a4a;border-radius:999px;padding:3px 6px;align-self:flex-start}
.cd.sel{outline:3px solid var(--navy);outline-offset:-2px}
.cd.past{opacity:.55}.cs{display:flex;flex-direction:column;gap:2px;min-width:0}
.c{display:block;background:var(--c);color:#fff;border-radius:5px;font-size:11.5px;font-weight:600;line-height:1.25;padding:1px 5px;min-width:0}.c i{font-style:normal;display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.more{font-size:11.5px;font-weight:700;color:var(--soft)}
.lg{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:13px;color:var(--soft);margin:12px 0 0}.lg i{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:5px;vertical-align:-1px}
.dp{margin-top:14px;border-top:3px solid var(--ink);padding-top:6px}.dp h3.dh{font-size:20px;margin:6px 0}.dp .cal .ev{padding:10px 0}
.lst{font-size:24px;margin:10px 0 0}
.lsts .mon h2{margin-top:22px}
@media (min-width:1000px){.cd{min-height:112px}.c{font-size:12.5px}}
@media (min-width:1100px){.kal{display:grid;grid-template-columns:minmax(0,1fr) 340px;gap:24px;align-items:start;padding:18px}
.kal .dp{margin-top:0;border-top:0;border-left:3px solid var(--ink);padding:0 0 0 20px;position:sticky;top:18px;max-height:calc(100vh - 36px);overflow:auto}
.kal .dp[hidden]{display:block!important}.lsts{display:grid;grid-template-columns:1fr 1fr;gap:0 40px;align-items:start}
.lsts .mon:first-child h2{margin-top:22px}}
@media (max-width:640px){.kal{padding:10px 6px}.wk,.gd{gap:2px}.cd{min-height:58px;padding:3px 2px;border-radius:7px}.cd .dn{font-size:13px}
.cs{flex-direction:row;flex-wrap:wrap;gap:3px}.c{width:8px;height:8px;padding:0;border-radius:999px}.c i{display:none}.more{font-size:10px}.kal .nav .mt{font-size:19px}}"""
    return f"""<!DOCTYPE html>
<html lang="fil"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><link rel="icon" href="/assets/icon-192.png?v=dl"><link rel="apple-touch-icon" href="/assets/apple-touch-icon.png?v=dl">
<title>Kalendaryo: holidays, long weekends, payouts at events | Balitang Panalo</title>
<meta name="description" content="{e(intro)}"><link rel="canonical" href="{SITE}/kalendaryo/">
<meta property="og:type" content="website"><meta property="og:site_name" content="Balitang Panalo"><meta property="og:title" content="Kalendaryo ng Balitang Panalo">
<meta property="og:description" content="{e(intro)}"><meta property="og:url" content="{SITE}/kalendaryo/"><meta property="og:image" content="{SITE}/assets/top10-latest.png">
{site_head()}
<style>{CSS}
{extra_css}</style><!-- Cloudflare Web Analytics --><script type='module' src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{{"token": "1e44b1f675a64f3a876abb4aa68a72d7"}}'></script><!-- End Cloudflare Web Analytics --></head><body>
{site_header()}
<main><h1>📅 Kalendaryo</h1><p class="sum">{e(intro)}</p>
<p class="sub"><a class="btn" href="webcal://balita.dunong.org/kalendaryo.ics">Idagdag sa phone calendar</a> <a class="btn" style="background:var(--ink);color:var(--bg)" href="../kalendaryo.ics" download>I-download (.ics)</a></p>
<p class="note">I-share ito sa family group chat para walang makaligtaan. Na-update: {fmt(today)}, {today.year}.</p>
{share_bar(SITE + "/kalendaryo/", "Kalendaryo ng Balitang Panalo: holidays, long weekends, payouts at events", "I-share ang kalendaryo:")}
{lwbox}{chips}
{calendar_html}
{letbox}
<h2 class="lst">Lahat ng petsa, isa-isa</h2>
{''.join(body)}<p id="empty" class="note"{'' if not body else ' hidden'}>Wala pang nakalistang petsa dito sa ngayon. Bumalik ulit; araw-araw itong nadadagdagan.</p>
<section class="nlbox"><script async data-uid="bd1ffc061b" src="https://balitang-panalo.kit.com/bd1ffc061b/index.js"></script></section>
<p><a href="../">← Lahat ng good news</a></p></main>
<script>(function(){{document.documentElement.classList.add('js');
var D=JSON.parse(document.getElementById('kal-data').textContent),t=new Date(),T=t.getFullYear()+'-'+('0'+(t.getMonth()+1)).slice(-2)+'-'+('0'+t.getDate()).slice(-2);
var MS=['Enero','Pebrero','Marso','Abril','Mayo','Hunyo','Hulyo','Agosto','Setyembre','Oktubre','Nobyembre','Disyembre'],WD=['Linggo','Lunes','Martes','Miyerkules','Huwebes','Biyernes','Sabado'];
var gs=[].slice.call(document.querySelectorAll('.mg')),kal=document.querySelector('.kal'),dp=document.getElementById('dp'),F='lahat',cur=0;
function esc(s){{return String(s||'').replace(/[&<>"]/g,function(c){{return{{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}}[c]}})}}
function md(s){{var p=s.split('-');return ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][+p[1]-1]+' '+(+p[2])}}
function show(i){{cur=Math.max(0,Math.min(gs.length-1,i));gs.forEach(function(g,j){{g.hidden=j!==cur}});var p=gs[cur].dataset.ym.split('-');
kal.querySelector('.mt').textContent=MS[+p[1]-1]+' '+p[0];kal.querySelector('.pv').disabled=cur===0;kal.querySelector('.nx').disabled=cur===gs.length-1;fit()}}
function fit(){{var lim=window.matchMedia('(max-width:640px)').matches?6:3;gs[cur].querySelectorAll('.cd[data-d]').forEach(function(c){{var n=0,h=0;
c.querySelectorAll('.c').forEach(function(x){{var ok=F==='lahat'||x.dataset.g===F;if(ok&&n<lim){{x.hidden=false;n++}}else{{x.hidden=true;if(ok)h++}}}});
var m=c.querySelector('.more');m.hidden=!h;m.textContent='+'+h+' pa'}})}}
function day(d){{document.querySelectorAll('.cd.sel').forEach(function(c){{c.classList.remove('sel')}});var c=document.querySelector('.cd[data-d="'+d+'"]');if(c)c.classList.add('sel');
var L=D.filter(function(x){{return x.s<=d&&d<=x.e&&(F==='lahat'||x.g===F)}}),p=d.split('-'),dt=new Date(+p[0],+p[1]-1,+p[2]);
var h='<h3 class="dh">'+WD[dt.getDay()]+', '+(+p[2])+' '+MS[+p[1]-1]+' '+p[0]+'</h3>';
if(!L.length)h+='<p class="note">Walang nakalistang petsa sa araw na ito'+(F!=='lahat'?' para sa filter na ito':'')+'.</p>';
else h+='<ul class="cal">'+L.map(function(x){{var w=x.s===x.e?'':(md(x.s)+'–'+md(x.e));var ext=x.l&&x.l.indexOf('https://balita.dunong.org')!==0;
return '<li class="ev"><div class="dt"><b>'+(+p[2])+'</b><span>'+WD[dt.getDay()].slice(0,3)+'</span></div><div><div class="meta"><span class="tag" style="background:'+x.c+'">'+esc(x.y)+'</span>'+(w?'<span>'+w+'</span>':'')+(x.r?'<span>'+esc(x.r)+'</span>':'')+(x.h?'<span class="how">May Paano i-claim</span>':'')+'</div><h3>'+esc(x.t)+'</h3>'+(x.n?'<p class="note">'+esc(x.n)+'</p>':'')+(x.l?'<p class="lnk"><a href="'+esc(x.l)+'"'+(ext?' rel="noopener"':'')+'>'+esc(x.lt||'Basahin')+'</a>'+(x.m||[]).map(function(m){{return ' · <a href="'+esc(m[1])+'">'+esc(m[0])+'</a>'}}).join('')+'</p>':'')+'</div></li>'}}).join('')+'</ul>';
dp.innerHTML=h;dp.hidden=false}}
document.querySelectorAll('.cd[data-d]').forEach(function(c){{if(c.dataset.d<T)c.classList.add('past');if(c.dataset.d===T)c.classList.add('today');
function go(){{day(c.dataset.d);if(window.matchMedia('(max-width:640px)').matches)dp.scrollIntoView({{behavior:'smooth',block:'nearest'}})}}
c.addEventListener('click',go);c.addEventListener('keydown',function(ev){{if(ev.key==='Enter'||ev.key===' '){{ev.preventDefault();go()}}}})}});
kal.querySelector('.pv').onclick=function(){{show(cur-1)}};kal.querySelector('.nx').onclick=function(){{show(cur+1)}};
var ti=gs.findIndex(function(g){{return g.dataset.ym===T.slice(0,7)}});kal.querySelector('.td').onclick=function(){{show(ti<0?0:ti);day(T)}};
show(ti<0?0:ti);if(ti>=0)day(T);window.addEventListener('resize',fit);
window.kalFilter=function(f){{F=f;fit();var s=document.querySelector('.cd.sel');if(s)day(s.dataset.d)}}}})()</script>
<script>(function(){{var t=new Date(),k=t.getFullYear()+'-'+('0'+(t.getMonth()+1)).slice(-2)+'-'+('0'+t.getDate()).slice(-2);
document.querySelectorAll('.ev').forEach(function(li){{if(li.dataset.end<k)li.remove()}});
document.querySelectorAll('.mon').forEach(function(s){{if(!s.querySelector('.ev'))s.remove()}});
var bs=document.querySelectorAll('.chips button');bs.forEach(function(b){{b.addEventListener('click',function(){{
bs.forEach(function(x){{x.setAttribute('aria-pressed',x===b?'true':'false')}});var f=b.dataset.f;if(window.kalFilter)window.kalFilter(f);
document.querySelectorAll('.ev').forEach(function(li){{li.hidden=!(f==='lahat'||li.dataset.g===f)}});
document.querySelectorAll('.mon').forEach(function(s){{s.hidden=!s.querySelector('.ev:not([hidden])')}});
document.getElementById('empty').hidden=!!document.querySelector('.ev:not([hidden])')}})}})}})()</script>
{SHARE_JS}{site_footer()}
</body></html>
"""

def ics(events, lws, today):
    def esc(t):
        return str(t or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")
    def fold(line):
        out, b = [], line.encode("utf-8")
        while len(b) > 74:
            cut = 74
            while (b[cut] & 0xC0) == 0x80:
                cut -= 1
            out.append(b[:cut].decode()); b = b" " + b[cut:]
        out.append(b.decode()); return "\r\n".join(out)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Balitang Panalo//Kalendaryo//FIL", "CALSCALE:GREGORIAN",
             "METHOD:PUBLISH", "X-WR-CALNAME:Balitang Panalo", "X-WR-TIMEZONE:Asia/Manila",
             "X-WR-CALDESC:Holidays\\, long weekends\\, payouts at events mula sa Balitang Panalo",
             "REFRESH-INTERVAL;VALUE=DURATION:PT12H", "X-PUBLISHED-TTL:PT12H"]
    for ev in sorted(events + lws, key=lambda x: x["start"]):
        if ev["end"] < today - timedelta(days=60):
            continue
        desc = " ".join(x for x in [ev.get("note"), (ev.get("linktext") + ": " + ev["link"]) if ev.get("link") else "",
                                    "balita.dunong.org/kalendaryo/"] if x)
        lines += ["BEGIN:VEVENT", f"UID:{ev['uid']}", f"DTSTAMP:{stamp}",
                  f"DTSTART;VALUE=DATE:{ev['start'].strftime('%Y%m%d')}",
                  f"DTEND;VALUE=DATE:{(ev['end'] + timedelta(days=1)).strftime('%Y%m%d')}",
                  fold("SUMMARY:" + esc(f"{ev['type']}: {ev['title']}" + (f" ({ev['region']})" if ev.get("region") else ""))),
                  fold("DESCRIPTION:" + esc(desc))]
        if ev.get("link"):
            lines.append(fold("URL:" + ev["link"]))
        lines += ["TRANSP:TRANSPARENT", "END:VEVENT"]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"

def build(stories=None):
    if stories is None:
        stories = json.load(open(os.path.join(ROOT, "stories.json"), encoding="utf-8"))["stories"]
    today = datetime.now(MNL).date()
    events = collect(stories)
    lws = long_weekends(events, today, today + timedelta(days=400))
    os.makedirs(os.path.join(ROOT, "kalendaryo"), exist_ok=True)
    open(os.path.join(ROOT, "kalendaryo", "index.html"), "w", encoding="utf-8").write(page(events, lws, today))
    open(os.path.join(ROOT, "kalendaryo.ics"), "w", encoding="utf-8", newline="").write(ics(events, lws, today))
    print(f"calendar: {len([x for x in events if x['end'] >= today])} upcoming dates, {len(lws)} long weekends")
    return "kalendaryo/"

if __name__ == "__main__":
    build()
    from site_chrome import chrome_all; chrome_all()
