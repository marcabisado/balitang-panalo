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
FONT = os.path.join(ROOT, "assets", "fonts", "Archivo.ttf")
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

def render(items, label, out):
    img = Image.new("RGB", (W, H), SEA)
    d = ImageDraw.Draw(img)
    # header band with sun
    d.rectangle([0, 0, W, 300], fill=SUN)
    cx, cy = 900, 300
    d.ellipse([cx-150, cy-150, cx+150, cy+150], fill="#fff4c9")
    d.ellipse([cx-118, cy-118, cx+118, cy+118], fill=WHITE)
    d.rectangle([0, 300, W, H], fill=SEA)
    d.text((64, 52), "BALITANG PANALO", font=font(30, 800), fill=INK)
    d.text((64, 96), "Top 10 good news", font=font(76, 800), fill=INK)
    d.text((64, 182), "ngayong linggo", font=font(56, 600), fill=INK)
    d.text((64, 252), label, font=font(30, 600), fill=INK)
    # list
    y, num_f, t_f = 340, font(46, 800), font(31, 600)
    for i, s in enumerate(items[:10], 1):
        d.text((64, y - 4), str(i), font=num_f, fill=SUN)
        lines = wrap(d, s["title"], t_f, W - 64 - 150, 2)
        for j, ln in enumerate(lines):
            d.text((150, y + j * 38), ln, font=t_f, fill=WHITE)
        y += max(1, len(lines)) * 38 + 24
        if i < 10:
            d.line([150, y - 13, W - 64, y - 13], fill="#24405f", width=2)
    # footer
    d.rectangle([0, H - 96, W, H], fill=CORAL)
    d.text((64, H - 72), "Basahin lahat at alamin kung paano i-claim", font=font(27, 500), fill=WHITE)
    tl = d.textlength("balita.dunong.org", font=font(34, 800))
    d.text((W - 64 - tl, H - 75), "balita.dunong.org", font=font(34, 800), fill=WHITE)
    img.save(out, optimize=True)

def caption(items, label):
    lines = [f"{i}. {s['title']}" for i, s in enumerate(items, 1)]
    return (f"☀️ TOP 10 GOOD NEWS NGAYONG LINGGO ({label})\n\n" + "\n".join(lines) +
            f"\n\nBasahin lahat at alamin kung paano i-claim: {SITE}/\n\n#BalitangPanalo #GoodNewsPH")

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
    render(items, label, os.path.join(ROOT, "assets", "top10-latest.png"))
    now = datetime.now(MNL)
    if no_publish or not (force or now.weekday() == 0):
        print("refreshed top10-latest.png; weekly post is published on Mondays"); return
    img_name = f"top10-{slug(label)}.png"
    render(items, label, os.path.join(ROOT, "assets", img_name))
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
