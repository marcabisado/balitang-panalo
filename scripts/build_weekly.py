#!/usr/bin/env python3
"""Build the weekly Top 10 graphic and weekly.xml (the feed used to auto-post to Facebook).

Usage (from the repo root):
  python3 scripts/build_weekly.py          # always refreshes assets/top10-latest.png;
                                           # on Mondays (Manila) it also publishes the
                                           # finished week's post into weekly.xml
  python3 scripts/build_weekly.py --force  # publish the current "weekly" now
  python3 scripts/build_weekly.py --no-publish  # only refresh top10-latest.png (used on Mondays
                                           # after switching "weekly" to the new week)
"""
import json, re, sys, os
from datetime import datetime, timezone, timedelta
from email.utils import format_datetime
from xml.sax.saxutils import escape
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://balita.dunong.org"
MNL = timezone(timedelta(hours=8))
FONT = os.path.join(ROOT, "assets", "fonts", "PlusJakartaSans.ttf")   # headlines and text (has ₱); weights 200-800
SUN, SEA, INK, WHITE, SOFT, CORAL = "#ffc93c", "#0f2a4a", "#0f2a4a", "#ffffff", "#c9d6e6", "#e8553d"
W, H = 1080, 1350

def font(size, weight):
    f = ImageFont.truetype(FONT, size)
    try:
        axes = f.get_variation_axes()
        vals = [weight if a.get("name") in (b"Weight", "Weight") else a["default"] for a in axes]
        f.set_variation_by_axes(vals)
    except Exception:
        pass
    return f

def wrap(draw, text, f, width, max_lines):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=f) <= width:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur: lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        while draw.textlength(lines[-1] + "…", font=f) > width and " " in lines[-1]:
            lines[-1] = lines[-1].rsplit(" ", 1)[0]
        lines[-1] += "…"
    return lines

DAYS_FIL = ["Lunes", "Martes", "Miyerkules", "Huwebes", "Biyernes", "Sabado", "Linggo"]

def phase(now):
    """Heading for the day's Top 10. Monday = a new week's list, Tue-Sat = updates to the same week's list,
    Sunday = the week's final list. Returns (kind, title, subtitle)."""
    wd = now.weekday()
    if wd == 0:
        return "new", "Bagong Top 10", "ngayong linggo"
    if wd == 6:
        return "final", "Final Top 10", "good news ngayong linggo"
    return "update", "Ano'ng bago sa Top 10", "good news ngayong linggo"

def day_line(now):
    return f"Update: {DAYS_FIL[now.weekday()]}, {now.strftime('%b')} {now.day}"

def top10_state(top, label, now, save=False):
    """Which entries are new since the previous day's list. top10-state.json keeps the last list seen
    ("top") and the list before that day ("prev"). Re-running on the same day keeps the same "prev".
    A new week (different label) has no "prev", so nothing is marked BAGO on Mondays."""
    path = os.path.join(ROOT, "top10-state.json")
    today = now.strftime("%Y-%m-%d")
    st = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    if st.get("date") == today:
        prev = st.get("prev", []) if st.get("label") == label else []
    else:
        prev = st.get("top", []) if st.get("label") == label else []
    if save:
        json.dump({"date": today, "label": label, "top": top, "prev": prev},
                  open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return set(top) - set(prev) if prev else set()

def wrap_first(draw, text, f, w_first, w_rest, max_lines):
    """Like wrap(), but the first line can be narrower (room for a BAGO tag in front of it)."""
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=f) <= (w_first if not lines else w_rest):
            cur = t
        else:
            lines.append(cur); cur = w
    if cur: lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        while draw.textlength(lines[-1] + "…", font=f) > w_rest and " " in lines[-1]:
            lines[-1] = lines[-1].rsplit(" ", 1)[0]
        lines[-1] += "…"
    return lines

def render(items, label, out, now=None, new_ids=frozenset()):
    """The Top 10 graphic: city-sunrise background (assets/bg/top10-s.jpg), gold Bebas Neue heading,
    gold rank numbers, a bar in each story's category color, white headlines, gold footer line."""
    from style import photo_bg, shade, wordmark, bebas, serif, cat_colors, GOLD
    img = photo_bg(W, H, "top10", dim=0.28, ax=0.5, ay=0.0)
    shade(img, 0, 330, 0.55, 0.35); shade(img, 330, H, 0.35, 0.45)
    d = ImageDraw.Draw(img)
    now = now or datetime.now(MNL)
    kind, title, sub = phase(now)
    wordmark(d, 64, 34, 42)
    tf = bebas(112 if kind != "update" else 96)
    d.text((64, 96), title.upper(), font=tf, fill=GOLD)
    d.text((64, 206), sub, font=font(40, 700), fill=WHITE)
    info = f"{day_line(now)} · {label}"
    if kind == "update":
        info += f" · {len(new_ids)} bagong pasok" if new_ids else " · walang bagong pasok"
    d.text((64, 268), info, font=font(28, 600), fill="#C9D3E6")
    # list: pick the largest headline size whose 10 rows fit above the footer
    num_f, tag_f = bebas(60), font(20, 800)
    for size in (31, 30, 29, 28, 27, 26, 25):
        t_f, step, gap = font(size, 600), round(size * 1.22), round(size * 0.72)
        rows = []
        for s in items[:10]:
            tw = d.textlength("BAGO", font=tag_f) + 20 if s["id"] in new_ids else 0
            rows.append((s, tw, wrap_first(d, s["title"], t_f, W - 64 - 156 - (tw + 12 if tw else 0), W - 64 - 156, 2)))
        if 340 + sum(max(1, len(r[2])) * step + gap for r in rows) <= H - 104:
            break
    y = 340
    for i, (s, tw, lines) in enumerate(rows, 1):
        d.text((64, y - 8), f"{i:02d}", font=num_f, fill=GOLD)
        d.rectangle([134, y + 2, 139, y + step - 4], fill=cat_colors(s.get("category"))[0])
        if tw:
            d.rounded_rectangle([156, y + 3, 156 + tw, y + 3 + step - 6], radius=5, fill=CORAL)
            d.text((166, y + 6), "BAGO", font=tag_f, fill=WHITE)
        for j, ln in enumerate(lines):
            d.text((156 + (tw + 12 if tw and j == 0 else 0), y + j * step), ln, font=t_f, fill=WHITE)
        y += max(1, len(lines)) * step + gap
        if i < 10:
            d.line([156, y - gap // 2 - 1, W - 64, y - gap // 2 - 1], fill="#33405a", width=1)
    # footer
    d.rectangle([64, H - 92, W - 64, H - 89], fill=GOLD)
    d.text((64, H - 66), "Basahin lahat at alamin kung paano i-claim", font=font(27, 500), fill=WHITE)
    tl = d.textlength("balita.dunong.org", font=font(34, 800))
    d.text((W - 64 - tl, H - 70), "balita.dunong.org", font=font(34, 800), fill=WHITE)
    img.save(out, optimize=True)

def caption(items, label):
    lines = [f"{i}. {s['title']}" for i, s in enumerate(items, 1)]
    return (f"☀️ TOP 10 GOOD NEWS NGAYONG LINGGO ({label})\n\n" + "\n".join(lines) +
            f"\n\nBasahin lahat at alamin kung paano i-claim: {SITE}/\n\nBahagi ng Dunong 🪔 dunong.org\n#BalitangPanalo #Dunong #GoodNewsPH")

def slug(label):
    return re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-")

def main():
    force = "--force" in sys.argv
    no_publish = "--no-publish" in sys.argv   # Monday's 2nd run: refresh the graphic for the new week only
    data = json.load(open(os.path.join(ROOT, "stories.json"), encoding="utf-8"))
    wk = data.get("weekly") or {}
    by_id = {s["id"]: s for s in data["stories"]}
    items = [by_id[i] for i in wk.get("top", []) if i in by_id][:10]
    label = wk.get("label", "")
    if not items or not label:
        print("no weekly top 10; nothing to do"); return
    os.makedirs(os.path.join(ROOT, "assets"), exist_ok=True)
    now = datetime.now(MNL)
    new_ids = top10_state([x["id"] for x in items], label, now, save=True)
    render(items, label, os.path.join(ROOT, "assets", "top10-latest.png"), now, new_ids)
    if no_publish or not (force or now.weekday() == 0):
        print("refreshed top10-latest.png; weekly post is published on Mondays"); return
    img_name = f"top10-{slug(label)}.png"
    render(items, label, os.path.join(ROOT, "assets", img_name), now - timedelta(days=1))  # last week's final (as of Sunday)
    # weekly.json keeps the post history; weekly.xml is generated from it
    hist_path = os.path.join(ROOT, "weekly.json")
    hist = json.load(open(hist_path, encoding="utf-8")) if os.path.exists(hist_path) else []
    hist = [h for h in hist if h["label"] != label]
    hist.insert(0, {"label": label, "slug": slug(label), "image": f"{SITE}/assets/{img_name}",
                    "caption": caption(items, label), "date": format_datetime(now)})
    hist = hist[:12]
    json.dump(hist, open(hist_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/"><channel>',
           '<title>Balitang Panalo: Top 10 ngayong linggo</title>', f'<link>{SITE}/</link>',
           '<description>Lingguhang Top 10 good news para sa bawat Pilipino</description>', '<language>fil</language>']
    for h in hist:
        out.append(
            f"<item><title>{escape('Top 10 good news ngayong linggo (' + h['label'] + ')')}</title>"
            f"<link>{SITE}/#top10</link><guid isPermaLink=\"false\">top10-{h['slug']}</guid>"
            f"<pubDate>{h['date']}</pubDate><description>{escape(h['caption'])}</description>"
            f"<enclosure url=\"{escape(h['image'])}\" type=\"image/png\" length=\"0\"/>"
            f"<media:content url=\"{escape(h['image'])}\" medium=\"image\" type=\"image/png\"/></item>")
    out.append("</channel></rss>")
    open(os.path.join(ROOT, "weekly.xml"), "w", encoding="utf-8").write("\n".join(out))
    print(f"published weekly post for {label}: assets/{img_name}")

if __name__ == "__main__":
    main()
