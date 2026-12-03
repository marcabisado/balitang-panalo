#!/usr/bin/env python3
"""Make vertical (9:16) Facebook Reels from stories.json.

Music: if assets/music/reel-music.mp3 exists (the owner's own track, "Pass the Kindness", trimmed of
its silent start and end), every reel gets it as background music: looped if the reel is longer, at MUSIC_VOLUME,
fading in over 0.5 s and out over the last 2 s. Without that file the reels are silent.

Usage (from the repo root):
  python3 scripts/build_reels.py top10            -> reels/top10-latest.mp4 (the day's Top 10 reel; see top10_plan)
  python3 scripts/build_reels.py story s019 s020  -> reels/story-<id>.mp4 (one story, ~20-40 s)
"""
import json, os, subprocess, sys, tempfile
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_weekly import font, wrap, ROOT, SUN, SEA, WHITE, CORAL, MNL, phase, day_line, top10_state
from datetime import datetime

W, H = 720, 1280          # Reels size; keep text above y~980 (Facebook's buttons cover the bottom)
X = 48                    # left margin; the right edge also gets covered by icons, so keep width modest
TW = W - X - 110          # text width
CAT = {"Benefits":"#e0752d","Jobs & Economy":"#1f8a8a","Sports":"#e8553d","Nature":"#2e9e6b","Health":"#2a7bd6",
       "Achievers":"#d29a00","Community":"#c2477e","Arts":"#7a5cc4","Infrastructure":"#5b6b80","Education":"#1b9aaa","Faith":"#8a6d3b","Inspiring":"#4b56c4","Sale at Promo":"#a61e4d"}

def base(bg=SEA):
    from style import navy_bg, sun_bg, gradient, CORAL_G
    if bg == SEA: img = navy_bg(W, H, (W - 40, 140))
    elif bg == SUN: img = sun_bg(W, H)
    elif bg == CORAL: img = gradient(W, H, *CORAL_G)
    else: img = Image.new("RGB", (W, H), bg)
    return img, ImageDraw.Draw(img)

def sun_on(img, cx, cy, r):
    from style import soft_sun
    soft_sun(img, cx, cy, r); return ImageDraw.Draw(img)

def navy_floor(img, y0):
    from style import gradient, NAVY
    img.paste(gradient(W, H - y0, NAVY[0], NAVY[1], "h"), (0, y0)); return ImageDraw.Draw(img)

def brand(d, color=SUN):
    d.text((X, 70), "BALITANG PANALO", font=font(26, 800), fill=color)

def sun(d, cx, cy, r):
    d.ellipse([cx-r-22, cy-r-22, cx+r+22, cy+r+22], fill="#fff4c9"); d.ellipse([cx-r, cy-r, cx+r, cy+r], fill=WHITE)

def lines(d, text, f, y, step, max_lines, fill, width=TW):
    for ln in wrap(d, text, f, width, max_lines):
        d.text((X, y), ln, font=f, fill=fill); y += step
    return y

def chip(d, text, y, color):
    f = font(24, 700); w = d.textlength(text, font=f)
    d.rounded_rectangle([X, y, X + w + 30, y + 44], radius=10, fill=color); d.text((X + 15, y + 8), text, font=f, fill=WHITE)

def slide_intro(label, now=None, n_new=0):
    """Monday: "Bagong Top 10"; Tue-Sat: "Ano'ng bago sa Top 10" (an update of the same week's list);
    Sunday: "Final Top 10". The day and the week range are always shown."""
    now = now or datetime.now(MNL)
    kind, title, sub = phase(now)
    img, d = base(SUN); d = sun_on(img, W - 60, 1000, 190)
    d = navy_floor(img, 1000)
    d.text((X, 70), "BALITANG PANALO", font=font(26, 800), fill=SEA)
    y = lines(d, title, font(80, 800), 260, 88, 3, SEA)
    y = lines(d, sub, font(46, 700), y + 6, 54, 2, SEA)
    y += 28
    d.text((X, y), day_line(now), font=font(36, 800), fill=SEA)
    d.text((X, y + 48), "Linggo ng " + label, font=font(32, 600), fill=SEA)
    if kind == "update":
        msg = f"{n_new} bagong pasok ngayon" if n_new else "Walang bagong pasok ngayon"
        f = font(30, 800); w = d.textlength(msg, font=f)
        d.rounded_rectangle([X, y + 104, X + w + 32, y + 156], radius=12, fill=CORAL if n_new else SEA)
        d.text((X + 16, y + 113), msg, font=f, fill=WHITE)
    return img

def slide_item(n, s, is_new=False):
    img, d = base(); brand(d)
    d.text((X, 190), str(n), font=font(190, 800), fill=SUN)
    if is_new:   # entered the list today
        f = font(30, 800); w = d.textlength("BAGO", font=f); x0 = X + d.textlength(str(n), font=font(190, 800)) + 30
        d.rounded_rectangle([x0, 300, x0 + w + 32, 352], radius=12, fill=CORAL)
        d.text((x0 + 16, 308), "BAGO", font=f, fill=WHITE)
    chip(d, s.get("category", ""), 440, CAT.get(s.get("category"), "#5b6b80"))
    y = lines(d, s["title"], font(52, 800), 520, 62, 5, WHITE)
    if s.get("region"):
        d.text((X, y + 20), s["region"], font=font(28, 600), fill="#9fb3c9")
    d.text((X, 930), "balita.dunong.org", font=font(28, 700), fill=SUN)
    return img

def slide_outro(line1="I-follow ang Balitang Panalo", line2="para sa araw-araw na good news"):
    # Main message first (encourages viewers to keep choosing good news), details under it.
    img, d = base(CORAL); d = sun_on(img, W // 2, 250, 100)
    y = 420
    for ln in ("Good news naman", "para good mood"):   # fixed break so "good mood" stays together
        d.text((X, y), ln, font=font(60, 800), fill=WHITE); y += 72
    d.line([X, y + 22, X + 140, y + 22], fill=SUN, width=7)
    y = lines(d, line1, font(36, 700), y + 56, 46, 2, WHITE)
    y = lines(d, line2, font(32, 600), y + 4, 42, 2, WHITE)
    d.text((X, y + 34), "Basahin lahat:", font=font(28, 600), fill=WHITE)
    d.text((X, y + 72), "balita.dunong.org", font=font(42, 800), fill=WHITE)
    return img

def slide_story_title(s):
    img, d = base(); brand(d)
    chip(d, s.get("category", ""), 220, CAT.get(s.get("category"), "#5b6b80"))
    y = lines(d, s["title"], font(62, 800), 300, 72, 6, WHITE)
    if (s.get("howto") or {}).get("steps"):
        # first slide tells viewers there is a how-to, so they keep watching (and open the link)
        f = font(32, 800); msg = "Alamin kung paano i-claim"; w = d.textlength(msg, font=f)
        d.rounded_rectangle([X, y + 28, X + w + 36, y + 88], radius=14, fill=SUN)
        d.text((X + 18, y + 39), msg, font=f, fill=SEA)
        y += 70
    else:
        d.line([X, y + 30, X + 140, y + 30], fill=SUN, width=7)
    if s.get("region"):
        d.text((X, y + 60), s["region"], font=font(30, 600), fill="#9fb3c9")
    if s.get("source"):   # source credit at the bottom, above the area Facebook's buttons cover
        src = wrap(d, "Source: " + s["source"], font(26, 500), TW, 1)[0]
        d.text((X, 910), src, font=font(26, 500), fill="#9fb3c9")
    return img

def slide_story_text(heading, text_or_steps):
    img, d = base(); brand(d)
    d.text((X, 200), heading, font=font(44, 800), fill=SUN)
    y = 290
    if isinstance(text_or_steps, list):
        for i, st in enumerate(text_or_steps[:3], 1):
            d.text((X, y), f"{i}.", font=font(34, 800), fill=SUN)
            yy = y
            for ln in wrap(d, st, font(32, 500), TW - 46, 4):
                d.text((X + 46, yy), ln, font=font(32, 500), fill=WHITE); yy += 42
            y = yy + 26
            if y > 900: break
    else:
        lines(d, text_or_steps, font(40, 500), y, 54, 11, WHITE)
    return img

def slide_fulllist(label):
    """Tue-Sat 'new entries' reel: send viewers to the full list (the link is also in every caption)."""
    img, d = base(SUN); d = sun_on(img, W - 60, 1000, 190)
    d = navy_floor(img, 1000)
    d.text((X, 70), "BALITANG PANALO", font=font(26, 800), fill=SEA)
    y = lines(d, "Tingnan ang buong Top 10", font(72, 800), 260, 82, 3, SEA)
    y = lines(d, "good news ngayong linggo", font(42, 700), y + 6, 50, 2, SEA)
    d.text((X, y + 24), "Linggo ng " + label, font=font(32, 600), fill=SEA)
    y += 110
    d.text((X, y), "Buong listahan:", font=font(30, 600), fill=SEA)
    f = font(40, 800); msg = "balita.dunong.org/#top10"; w = d.textlength(msg, font=f)
    d.rounded_rectangle([X - 4, y + 44, X + w + 28, y + 108], radius=14, fill=SEA)
    d.text((X + 12, y + 54), msg, font=f, fill=WHITE)
    d.text((X, y + 132), "Link din sa caption", font=font(30, 700), fill=SEA)
    return img

def top10_plan(now, top, prev):
    """Which Top 10 reel to make today (Manila):
    - Monday: the full Top 10 (a new week's list).
    - Sunday: the full final Top 10, always (the week's final list).
    - Tuesday-Saturday: only the stories that newly entered the Top 10, then a slide pointing to the
      full list; no reel when nothing new entered.
    Returns ("full" | "new" | "none", list of new ids)."""
    wd = now.weekday()
    new = [i for i in top if prev and i not in prev]
    if wd in (0, 6):
        return "full", new
    return ("new" if new else "none"), new

def read_secs(text, lo, hi):
    """Seconds a slide stays on screen: about 3 words per second (an unhurried reader, including the
    time to notice the slide changed) plus 1.5 s to settle, kept between lo and hi."""
    words = len(" ".join(text if isinstance(text, list) else [text]).split())
    return round(min(hi, max(lo, 1.5 + words / 3.0)), 1)

MUSIC = os.path.join(ROOT, "assets", "music", "reel-music.mp3")
MUSIC_VOLUME = 0.8

def render(slides, out):
    """slides: list of (PIL image, seconds). Gentle crossfades; H.264 + AAC (music or silence)."""
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        args, fade = ["ffmpeg", "-y", "-loglevel", "error"], 0.4
        for i, (img, dur) in enumerate(slides):
            p = os.path.join(tmp, f"{i}.png"); img.save(p)
            args += ["-loop", "1", "-t", f"{dur + fade:.2f}", "-i", p]
        total = sum(dur for _, dur in slides) + fade
        chain, last, offset = [], "0:v", 0.0
        if os.path.exists(MUSIC):
            args += ["-stream_loop", "-1", "-i", MUSIC]
            chain.append(f"[{len(slides)}:a]atrim=0:{total:.2f},asetpts=PTS-STARTPTS,volume={MUSIC_VOLUME},"
                         f"afade=t=in:d=0.5,afade=t=out:st={max(0, total - 2):.2f}:d=2,"
                         f"aformat=sample_rates=44100:channel_layouts=stereo[aout]")
            amap = "[aout]"
        else:
            args += ["-f", "lavfi", "-t", f"{total:.2f}", "-i", "anullsrc=r=44100:cl=stereo"]
            amap = f"{len(slides)}:a"
        for i in range(1, len(slides)):
            offset += slides[i - 1][1]
            lab = f"v{i}"
            chain.append(f"[{last}][{i}:v]xfade=transition=fade:duration={fade}:offset={offset:.2f}[{lab}]")
            last = lab
        chain.append(f"[{last}]format=yuv420p,fps=30[vout]")
        args += ["-filter_complex", ";".join(chain), "-map", "[vout]", "-map", amap,
                 "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-c:a", "aac", "-b:a", "128k",
                 "-shortest", "-movflags", "+faststart", out]
        subprocess.run(args, check=True)
    print("wrote", out)

def main():
    data = json.load(open(os.path.join(ROOT, "stories.json"), encoding="utf-8"))
    by = {s["id"]: s for s in data["stories"]}
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "top10":
        wk = data.get("weekly") or {}
        items = [by[i] for i in wk.get("top", []) if i in by][:10]
        if not items: print("no weekly top 10"); return
        now = datetime.now(MNL)
        label = wk.get("label", "")
        ids = [x["id"] for x in items]
        new_ids = top10_state(ids, label, now)
        st_path = os.path.join(ROOT, "top10-state.json")
        st = json.load(open(st_path, encoding="utf-8")) if os.path.exists(st_path) else {}
        prev = st.get("prev", []) if st.get("date") == now.strftime("%Y-%m-%d") and st.get("label") == label else []
        kind, new_list = top10_plan(now, ids, prev)
        out = os.path.join(ROOT, "reels", "top10-latest.mp4")
        if kind == "none":
            # nothing new today: no Top 10 reel; remove yesterday's so it can't be posted by mistake
            if os.path.exists(out): os.remove(out)
            print("no Top 10 reel today (no changes); removed", out); return
        if kind == "full":
            # Top 10: 4-5 s per story (title + category), so the whole reel stays under 60 s for Shorts
            slides = ([(slide_intro(label, now, len(new_ids)), 4.0)]
                      + [(slide_item(n, s, s["id"] in new_ids), read_secs(s["title"], 4.0, 5.0)) for n, s in enumerate(items, 1)]
                      + [(slide_outro(), 4.0)])
        else:
            # Tue-Sat: only the new entries (rank + title, then what the news is), then the full-list slide
            slides = [(slide_intro(label, now, len(new_list)), 4.0)]
            for sid in new_list:
                s = by[sid]; n = ids.index(sid) + 1
                slides.append((slide_item(n, s, True), read_secs(s["title"], 4.0, 5.5)))
                slides.append((slide_story_text("Ang balita", s["summary"]), read_secs(s["summary"], 6.0, 12.0)))
            slides += [(slide_fulllist(label), 5.0), (slide_outro(), 4.0)]
        print("Top 10 reel:", kind, "new:", " ".join(new_list) or "-")
        render(slides, out)
    elif mode == "story":
        for sid in sys.argv[2:]:
            s = by.get(sid)
            if not s: print("unknown id", sid); continue
            slides = [(slide_story_title(s), read_secs(s["title"], 4.5, 6.0)),
                      (slide_story_text("Ang balita", s["summary"]), read_secs(s["summary"], 7.0, 14.0))]
            h = s.get("howto") or {}
            if h.get("steps"):
                slides.append((slide_story_text("Paano i-claim", h["steps"]), read_secs(h["steps"], 8.0, 16.0)))
                slides.append((slide_outro("Buong detalye at paano i-claim:", "nasa link sa caption"), 4.0))
            else:
                slides.append((slide_outro(), 4.0))
            render(slides, os.path.join(ROOT, "reels", f"story-{sid}.mp4"))
    else:
        print(__doc__)

if __name__ == "__main__":
    main()
