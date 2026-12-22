#!/usr/bin/env python3
"""Make a single-story Facebook graphic (1080x1350).

Usage (from the repo root):
  python3 scripts/build_story_card.py s019 [s020 ...]
Writes assets/story-<id>.png for each story id in stories.json.
Look: the story's themed photo background (scripts/style.py photo_bg / bg_key), Dunong | Balitang Panalo masthead,
category tag, white headline, a bar in the category color, summary, source, and a gold footer line.
"""
import json, os, sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_weekly import font, wrap, ROOT, W, H, SUN, SEA, WHITE, CORAL

def card(s, out):
    from style import photo_bg, bg_key, shade, wordmark, tag, cat_colors, serif, GOLD
    img = photo_bg(W, H, bg_key(s), dim=0.38)
    shade(img, H - 260, H, 0.0, 0.55)                       # calmer bottom for the source and footer
    d = ImageDraw.Draw(img)
    X = 64; TW = W - 2 * X - 40
    wordmark(d, X, 60, 46)
    d.text((X, 132), "Good news naman para good mood", font=font(30, 600), fill="#E6EBF5")
    c = s.get("category", "")
    x = tag(d, X, 200, c, c, size=28)
    if (s.get("howto") or {}).get("steps"):   # tells readers there is a how-to on the story page
        tag(d, x + 16, 200, "Alamin kung paano i-claim", colors=(GOLD, "#111111"), size=28)
    y = 300; tf = font(64, 800)
    for ln in wrap(d, s["title"], tf, TW, 5):
        d.text((X, y), ln, font=tf, fill=WHITE); y += 76
    y += 26; d.rectangle([X, y, X + 140, y + 8], fill=cat_colors(c)[0]); y += 42
    sf = font(36, 500)
    for ln in wrap(d, s["summary"], sf, TW, 7):
        d.text((X, y), ln, font=sf, fill="#E6EBF5"); y += 50
    src = "Source: " + s.get("source", "")
    d.text((X, H - 172), wrap(d, src, font(26, 500), W - 2 * X, 1)[0], font=font(26, 500), fill="#B8C4D8")
    d.rectangle([X, H - 112, W - X, H - 109], fill=GOLD)
    msg = "Paano i-claim? Basahin sa" if s.get("howto") else "Basahin ang buong kuwento sa"
    d.text((X, H - 82), msg, font=font(28, 500), fill=WHITE)
    tl = d.textlength("balita.dunong.org", font=font(34, 800))
    d.text((W - X - tl, H - 86), "balita.dunong.org", font=font(34, 800), fill=WHITE)
    img.save(out, optimize=True)

if __name__ == "__main__":
    data = json.load(open(os.path.join(ROOT, "stories.json"), encoding="utf-8"))
    by = {s["id"]: s for s in data["stories"]}
    for sid in sys.argv[1:]:
        if sid in by:
            p = os.path.join(ROOT, "assets", f"story-{sid}.png"); card(by[sid], p); print("wrote", p)
        else:
            print("unknown id", sid)
