#!/usr/bin/env python3
"""Build the "Kalendaryo" page: dates worth remembering, each with a source.

Sources of dates:
  - calendar.json  (hand-edited): holidays from the official proclamation, deadlines, festivals, sales, etc.
      {"events": [{"date": "YYYY-MM-DD", "end": "YYYY-MM-DD" (optional), "title": Taglish,
                   "type": "Holiday" | "Special day" | "Deadline" | "Payout" | "Benefits" | "Trabaho" | "Event" | "Festival" | "Sale" | "Paalala",
                   "region": optional, "note": optional one Taglish line,
                   "source": outlet or office, "url": https URL}]}
  - stories.json: a story may carry "when": [{"date": ..., "end": optional, "what": short Taglish label,
    "type": optional, same values as above; default from the story's category}].
    Those dates link to the story page.
  - Long weekends are worked out here from the nationwide "Holiday" and "Special day" entries plus weekends.

Writes kalendaryo/index.html and kalendaryo.ics (a calendar feed people can add to their phone).
Run by build_pages.py; can also be run alone: python3 scripts/build_calendar.py
"""
import json, os, sys, html, hashlib
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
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
                    "link": ev.get("url"), "linktext": "Source: " + ev.get("source", "") if ev.get("source") else "Source",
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
    from build_pages import CSS, FB, TT, YT, IG
    def item(ev):
        t = ev["type"]; col = COLORS.get(t, "#5b6b80")
        dd, lab = ev["start"], DAYS[ev["start"].weekday()]
        if ev["start"] < today <= ev["end"]:
            dd, lab = ev["end"], "hanggang"
        when = span_text(ev["start"], ev["end"] if ev["end"] != ev["start"] else None)
        link = (f'<a href="{e(ev["link"])}"{" rel=\"noopener\"" if not ev["link"].startswith(SITE) else ""}>{e(ev["linktext"])}</a>'
                if ev.get("link") else "")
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
    for ev in upcoming:
        months.setdefault((ev["start"].year, ev["start"].month), []).append(ev)
    for (y, m), evs in months.items():
        body.append(f'<section class="mon"><h2>{MONTHS[m - 1]} {y}</h2><ul class="cal">' + "".join(item(x) for x in evs) + "</ul></section>")
    nextlw = [x for x in lws if x["end"] >= today][:3]
    lwbox = ""
    if nextlw:
        lwbox = ('<section class="box"><h2>Susunod na long weekends</h2><ul class="lw">' + "".join(
            f'<li><b>{e(span_text(x["start"], x["end"]))}</b> · {(x["end"] - x["start"]).days + 1} araw</li>' for x in nextlw)
            + '</ul><p class="note">Batay sa Proclamation ng Malacañang. Puwede pang madagdagan ng special holidays sa inyong lugar.</p></section>')
    chips = '<div class="chips" role="group" aria-label="Filter">' + "".join(
        f'<button type="button" data-f="{k}"{" aria-pressed=\"true\"" if k == "lahat" else ""}>{e(v)}</button>' for k, v in FILTERS) + "</div>"
    intro = ("Mga petsang dapat tandaan: holidays at long weekends, payout at deadline ng benefits, job fairs, "
             "festivals at malalaking sale. Lahat may source, at may link sa buong kuwento.")
    extra_css = """.chips{display:flex;flex-wrap:wrap;gap:8px;margin:18px 0}.chips button{font:inherit;font-size:15px;font-weight:600;padding:8px 14px;border-radius:999px;border:1px solid var(--line);background:var(--chip);color:var(--ink);cursor:pointer}.chips button[aria-pressed=true]{background:var(--ink);color:var(--bg)}
.mon h2{font-size:24px;margin:30px 0 4px;border-bottom:3px solid var(--ink);padding-bottom:6px}.cal{list-style:none;padding:0;margin:0}.ev{display:grid;grid-template-columns:72px 1fr;gap:14px;padding:14px 0;border-bottom:1px solid var(--line)}
.dt{text-align:center;border:1px solid var(--line);border-radius:12px;padding:6px 0;height:max-content;background:var(--chip)}.dt b{display:block;font-size:24px;line-height:1.1}.dt span{font-size:13px;color:var(--soft)}
.ev h3{font-size:19px;line-height:1.3;margin:4px 0}.ev p{margin:2px 0}.tag{color:#fff;border-radius:6px;padding:1px 8px;font-weight:700;font-size:13px}.how{background:var(--sun);color:#0f2a4a;border-radius:6px;padding:1px 8px;font-weight:700;font-size:13px}.lnk a{font-weight:700}
[hidden]{display:none!important}
.lw{margin:0;padding-left:20px}.sub{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0 0}"""
    return f"""<!DOCTYPE html>
<html lang="fil"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><link rel="icon" href="/assets/icon-192.png?v=dl"><link rel="apple-touch-icon" href="/assets/apple-touch-icon.png?v=dl">
<title>Kalendaryo: holidays, long weekends, payouts at events | Balitang Panalo</title>
<meta name="description" content="{e(intro)}"><link rel="canonical" href="{SITE}/kalendaryo/">
<meta property="og:type" content="website"><meta property="og:site_name" content="Balitang Panalo"><meta property="og:title" content="Kalendaryo ng Balitang Panalo">
<meta property="og:description" content="{e(intro)}"><meta property="og:url" content="{SITE}/kalendaryo/"><meta property="og:image" content="{SITE}/assets/top10-latest.png">
<link href="https://fonts.googleapis.com/css2?family=Archivo:wght@400;600;800&family=Outfit:wght@600;700;800&display=swap" rel="stylesheet"><style>h1,h2,h3{font-family:Outfit,Archivo,system-ui,sans-serif}</style>
<style>{CSS}
{extra_css}</style><!-- Cloudflare Web Analytics --><script type='module' src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{{"token": "1e44b1f675a64f3a876abb4aa68a72d7"}}'></script><!-- End Cloudflare Web Analytics --></head><body>
<header><a href="../">☀ Balitang Panalo</a><span class="soc"><a class="fb" href="{FB}" rel="noopener">Facebook</a> <a class="fb" href="{TT}" rel="noopener">TikTok</a> <a class="fb" href="{YT}" rel="noopener">YouTube</a> <a class="fb" href="{IG}" rel="noopener">Instagram</a></span></header>
<main><h1>📅 Kalendaryo</h1><p class="sum">{e(intro)}</p>
<p class="sub"><a class="btn" href="webcal://balita.dunong.org/kalendaryo.ics">Idagdag sa phone calendar</a> <a class="btn" style="background:var(--ink);color:var(--bg)" href="../kalendaryo.ics" download>I-download (.ics)</a></p>
<p class="note">I-share ito sa family group chat para walang makaligtaan. Na-update: {fmt(today)}, {today.year}.</p>
{share_bar(SITE + "/kalendaryo/", "Kalendaryo ng Balitang Panalo: holidays, long weekends, payouts at events", "I-share ang kalendaryo:")}
{lwbox}{chips}
{''.join(body)}<p id="empty" class="note"{'' if not body else ' hidden'}>Wala pang nakalistang petsa dito sa ngayon. Bumalik ulit; araw-araw itong nadadagdagan.</p>
<section class="nlbox"><script async data-uid="bd1ffc061b" src="https://balitang-panalo.kit.com/bd1ffc061b/index.js"></script></section>
<p><a href="../">← Lahat ng good news</a></p></main>
<script>(function(){{var t=new Date(),k=t.getFullYear()+'-'+('0'+(t.getMonth()+1)).slice(-2)+'-'+('0'+t.getDate()).slice(-2);
document.querySelectorAll('.ev').forEach(function(li){{if(li.dataset.end<k)li.remove()}});
document.querySelectorAll('.mon').forEach(function(s){{if(!s.querySelector('.ev'))s.remove()}});
var bs=document.querySelectorAll('.chips button');bs.forEach(function(b){{b.addEventListener('click',function(){{
bs.forEach(function(x){{x.setAttribute('aria-pressed',x===b?'true':'false')}});var f=b.dataset.f;
document.querySelectorAll('.ev').forEach(function(li){{li.hidden=!(f==='lahat'||li.dataset.g===f)}});
document.querySelectorAll('.mon').forEach(function(s){{s.hidden=!s.querySelector('.ev:not([hidden])')}});
document.getElementById('empty').hidden=!!document.querySelector('.ev:not([hidden])')}})}})}})()</script>
{SHARE_JS}<footer>Balitang Panalo · Araw-araw na good news para sa bawat Pilipino · <a href="../tungkol.html">Tungkol sa amin at pamantayan</a> · <a href="../tungkol.html#pagwawasto">May mali? Ipaalam sa amin</a> · <a href="../privacy.html">Privacy policy</a></footer>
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
