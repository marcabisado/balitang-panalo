#!/usr/bin/env python3
"""Make a single-story Facebook graphic (1080x1350).

Usage (from the repo root):
  python3 scripts/build_story_card.py s019 [s020 ...]
Writes assets/story-<id>.png for each story id in stories.json.
"""
import json, os, sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_weekly import font, wrap, ROOT, W, H, SUN, SEA, WHITE, CORAL

CAT = {"Benefits":"#e0752d","Jobs & Economy":"#1f8a8a","Sports":"#e8553d","Nature":"#2e9e6b","Health":"#2a7bd6",
       "Achievers":"#d29a00","Community":"#c2477e","Arts":"#7a5cc4","Infrastructure":"#5b6b80","Education":"#1b9aaa","Faith":"#8a6d3b","Inspiring":"#4b56c4","Sale at Promo":"#a61e4d"}

def card(s, out):
    img = Image.new("RGB", (W, H), SEA); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 210], fill=SUN)
    d.ellipse([780, 60, 1080, 360], fill="#fff4c9"); d.ellipse([812, 92, 1048, 328], fill=WHITE)
    d.rectangle([0, 210, W, H], fill=SEA)
    d.text((64, 60), "BALITANG PANALO", font=font(30, 800), fill=SEA)
    d.text((64, 104), "Good news naman para good mood", font=font(36, 600), fill=SEA)
    c = s.get("category", ""); cf = font(28, 700); cw = d.textlength(c, font=cf)
    d.rounded_rectangle([64, 270, 64 + cw + 40, 322], radius=12, fill=CAT.get(c, "#5b6b80"))
    d.text((84, 280), c, font=cf, fill=WHITE)
    if (s.get("howto") or {}).get("steps"):   # tells readers there is a how-to on the story page
        msg = "Alamin kung paano i-claim"; x0 = 64 + cw + 56; mw = d.textlength(msg, font=cf)
        d.rounded_rectangle([x0, 270, x0 + mw + 40, 322], radius=12, fill=SUN)
        d.text((x0 + 20, 280), msg, font=cf, fill=SEA)
    y = 360; tf = font(64, 800)
    for ln in wrap(d, s["title"], tf, W - 128, 5):
        d.text((64, y), ln, font=tf, fill=WHITE); y += 76
    y += 30; d.line([64, y, 220, y], fill=SUN, width=6); y += 40
    sf = font(36, 500)
    for ln in wrap(d, s["summary"], sf, W - 128, 7):
        d.text((64, y), ln, font=sf, fill="#c9d6e6"); y += 50
    src = "Source: " + s.get("source", "")
    d.text((64, H - 170), wrap(d, src, font(26, 500), W - 128, 1)[0], font=font(26, 500), fill="#9fb3c9")
    d.rectangle([0, H - 96, W, H], fill=CORAL)
    msg = "Paano i-claim? Basahin sa" if s.get("howto") else "Basahin ang buong kuwento sa"
    d.text((64, H - 72), msg, font=font(27, 500), fill=WHITE)
    tl = d.textlength("balita.dunong.org", font=font(34, 800))
    d.text((W - 64 - tl, H - 75), "balita.dunong.org", font=font(34, 800), fill=WHITE)
    img.save(out, optimize=True)

if __name__ == "__main__":
    data = json.load(open(os.path.join(ROOT, "stories.json"), encoding="utf-8"))
    by = {s["id"]: s for s in data["stories"]}
    for sid in sys.argv[1:]:
        if sid in by:
            p = os.path.join(ROOT, "assets", f"story-{sid}.png"); card(by[sid], p); print("wrote", p)
        else:
            print("unknown id", sid)
