#!/usr/bin/env python3
"""Make vertical (9:16) Facebook Reels from stories.json.

Music: if assets/music/reel-music.mp3 exists (the owner's own track, "Pass the Kindness", trimmed of
its silent start and end), every reel gets it as background music: looped if the reel is longer, at MUSIC_VOLUME,
fading in over 0.5 s and out over the last 2 s. Without that file the reels are silent.

Usage (from the repo root):
  python3 scripts/build_reels.py top10            -> reels/top10-latest.mp4 (the day's Top 10 reel; see top10_plan)
  python3 scripts/build_reels.py story s019 s020  -> reels/story-<id>.mp4 (one story, 12-20 s)
  python3 scripts/build_reels.py claim s1 s2 s3   -> reels/claim-<YYYY-MM-DD>.mp4 and assets/claim-<YYYY-MM-DD>.png
                                                     ("3 na pwede mong i-claim ngayon", the daily 10 AM post)

Short reels (owner's plan, Dec 23, 2026): one short line per screen, never a paragraph and never cut-off text.
A story needs a "reel" field in stories.json before its reel can be made:
  "reel": {"hook": "4Ps ka ba at nasa college?",            # the first words on screen: "is this you?", 12 words at most
           "beats": [["Sino ang pwede?", "..."],            # 2 to 4 screens of [question, short answer], answer 14 words at most
                     ["Ano ang makukuha?", "..."], ["Kailan at saan?", "..."], ["Ano ang dadalhin?", "..."]],
           "claim": {"what": "...", "who": "...", "until": "Hanggang Jan. 13"}}   # only for the "claim" reel
Only facts from the story's own source. When the source doesn't say what to bring or where, leave that screen out or say
where to ask. A story with nothing to claim uses its own questions ("Ano ang nangyari?", "Bakit panalo?").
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

def base(bg=SEA, key=None, dim=0.35):
    """key: a themed photo background from assets/bg (style.photo_bg); without it the old gradients."""
    from style import navy_bg, sun_bg, gradient, CORAL_G, photo_bg
    if key: img = photo_bg(W, H, key, dim=dim)
    elif bg == SEA: img = navy_bg(W, H, (W - 40, 140))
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
    from style import wordmark, GOLD
    wordmark(d, X, 64, 40, GOLD if color == SUN else color)

def sun(d, cx, cy, r):
    d.ellipse([cx-r-22, cy-r-22, cx+r+22, cy+r+22], fill="#fff4c9"); d.ellipse([cx-r, cy-r, cx+r, cy+r], fill=WHITE)

def lines(d, text, f, y, step, max_lines, fill, width=TW):
    for ln in wrap(d, text, f, width, max_lines):
        d.text((X, y), ln, font=f, fill=fill); y += step
    return y

def chip(d, text, y, color=None, category=None):
    """Category tag in the category's own colors (style.CAT_COLORS); color = a fixed background instead."""
    from style import tag
    tag(d, X, y, text, category if category is not None else text,
        colors=(color, WHITE) if color else None, size=22, pad=(14, 8))

def slide_intro(label, now=None, n_new=0):
    """Monday: "Bagong Top 10"; Tue-Sat: "Ano'ng bago sa Top 10" (an update of the same week's list);
    Sunday: "Final Top 10". The day and the week range are always shown."""
    from style import shade, bebas, serif, GOLD
    now = now or datetime.now(MNL)
    kind, title, sub = phase(now)
    img, d = base(key="top10", dim=0.3)
    shade(img, 0, 420, 0.45, 0.2); d = ImageDraw.Draw(img)
    brand(d)
    y = 380
    for ln in wrap(d, title.upper(), bebas(150), TW + 60, 3):
        d.text((X, y), ln, font=bebas(150), fill=GOLD); y += 140
    y = lines(d, sub, font(46, 700), y + 14, 56, 2, WHITE)
    y += 34
    d.text((X, y), day_line(now), font=font(34, 800), fill=WHITE)
    d.text((X, y + 48), "Linggo ng " + label, font=font(30, 600), fill="#C9D3E6")
    if kind == "update":
        msg = f"{n_new} bagong pasok ngayon" if n_new else "Walang bagong pasok ngayon"
        f = font(30, 800); w = d.textlength(msg, font=f)
        d.rounded_rectangle([X, y + 108, X + w + 32, y + 160], radius=6, fill=CORAL if n_new else "#2b4b72")
        d.text((X + 16, y + 117), msg, font=f, fill=WHITE)
    return img

def slide_item(n, s, is_new=False):
    from style import bg_key, bebas, cat_colors, GOLD
    img, d = base(key=bg_key(s), dim=0.42); brand(d)
    nf = bebas(240)
    d.text((X, 180), f"{n:02d}" if n < 10 else str(n), font=nf, fill=GOLD)
    if is_new:   # entered the list today
        f = font(30, 800); w = d.textlength("BAGO", font=f); x0 = X + d.textlength(f"{n:02d}" if n < 10 else str(n), font=nf) + 30
        d.rounded_rectangle([x0, 330, x0 + w + 32, 382], radius=6, fill=CORAL)
        d.text((x0 + 16, 338), "BAGO", font=f, fill=WHITE)
    chip(d, s.get("category", ""), 450)
    y = lines(d, s["title"], font(52, 800), 530, 62, 5, WHITE)
    d.rectangle([X, y + 18, X + 110, y + 24], fill=cat_colors(s.get("category"))[0])
    if s.get("region"):
        d.text((X, y + 44), s["region"], font=font(28, 600), fill="#C9D3E6")
    d.text((X, 930), "balita.dunong.org", font=font(28, 700), fill=GOLD)
    return img

def slide_outro(line1="I-follow ang Balitang Panalo", line2="para sa araw-araw na good news"):
    # Main message first (encourages viewers to keep choosing good news), details under it; centered,
    # on the sunrise end-screen background (assets/bg/end-v.jpg).
    from style import shade, wordmark, wordmark_width, GOLD
    img, d = base(key="end", dim=0.25)
    shade(img, 0, 300, 0.5, 0.0); shade(img, 360, H, 0.0, 0.6); d = ImageDraw.Draw(img)
    def center(text, f, y, fill):
        d.text(((W - d.textlength(text, font=f)) / 2, y), text, font=f, fill=fill)
    bw = wordmark_width(48)
    wordmark(d, (W - bw) / 2, 90, 48)
    y = 520; f = font(54, 800)
    center("Good news naman", f, y, WHITE)
    gw = d.textlength("para ", font=f) + d.textlength("good mood", font=f); x0 = (W - gw) / 2
    d.text((x0, y + 74), "para ", font=f, fill=WHITE)
    d.text((x0 + d.textlength("para ", font=f), y + 74), "good mood", font=f, fill=GOLD)
    y += 74 * 2 + 30
    d.rectangle([W / 2 - 60, y, W / 2 + 60, y + 5], fill=GOLD); y += 36
    for ln in wrap(d, line1, font(34, 700), W - 140, 2):
        center(ln, font(34, 700), y, WHITE); y += 44
    for ln in wrap(d, line2, font(30, 600), W - 140, 2):
        center(ln, font(30, 600), y, "#E6EBF5"); y += 40
    center("Basahin lahat:", font(26, 600), y + 22, "#C9D3E6")
    center("balita.dunong.org", font(40, 800), y + 58, WHITE)
    return img

def slide_story_title(s):
    from style import bg_key, cat_colors, tag, GOLD
    img, d = base(key=bg_key(s), dim=0.38); brand(d)
    chip(d, s.get("category", ""), 200)
    y = lines(d, s["title"], font(62, 800), 280, 72, 6, WHITE)
    if (s.get("howto") or {}).get("steps"):
        # first slide tells viewers there is a how-to, so they keep watching (and open the link)
        tag(d, X, y + 28, "Alamin kung paano i-claim", colors=(GOLD, "#111111"), size=28, pad=(16, 10))
        y += 70
    else:
        d.rectangle([X, y + 26, X + 140, y + 33], fill=cat_colors(s.get("category"))[0])
    if s.get("region"):
        d.text((X, y + 60), s["region"], font=font(30, 600), fill="#C9D3E6")
    if s.get("source"):   # source credit at the bottom, above the area Facebook's buttons cover
        src = wrap(d, "Source: " + s["source"], font(26, 500), TW, 1)[0]
        d.text((X, 910), src, font=font(26, 500), fill="#B8C4D8")
    return img

def slide_story_text(heading, text_or_steps, s=None):
    """Text slides sit on the same background as the story, darker so long text stays easy to read."""
    from style import bg_key, GOLD
    img, d = base(key=bg_key(s) if s else "inspiring", dim=0.58); brand(d)
    d.text((X, 190), heading, font=font(44, 800), fill=GOLD)
    y = 280
    if isinstance(text_or_steps, list):
        for i, st in enumerate(text_or_steps[:3], 1):
            d.text((X, y), f"{i}.", font=font(34, 800), fill=GOLD)
            yy = y
            for ln in wrap(d, st, font(32, 500), TW - 46, 4):
                d.text((X + 46, yy), ln, font=font(32, 500), fill=WHITE); yy += 42
            y = yy + 26
            if y > 900: break
    else:
        lines(d, text_or_steps, font(40, 500), y, 54, 11, WHITE)
    return img

def too_long(text, n):
    return len(text.split()) > n

def progress(img, i, n):
    """Thin segments along the top: viewers see how short the reel is, so more of them finish it."""
    d = ImageDraw.Draw(img); gap = 8; w = (W - 2 * X - gap * (n - 1)) / n
    for k in range(n):
        x = X + k * (w + gap)
        d.rounded_rectangle([x, 26, x + w, 33], radius=3, fill="#F2B705" if k <= i else "#5d6675")
    return img

def big_text(d, text, y, sizes, max_h, width=TW + 40, fill=WHITE):
    """Draws text as large as fits in max_h; the whole text is always shown (raises when it can't fit)."""
    for size in sizes:
        f = font(size, 800); out, cur = [], ""
        for w in text.split():
            t = (cur + " " + w).strip()
            if d.textlength(t, font=f) <= width: cur = t
            else: out.append(cur); cur = w
        out.append(cur); step = round(size * 1.17)
        if len(out) * step <= max_h and all(d.textlength(l, font=f) <= width for l in out):
            for l in out: d.text((X, y), l, font=f, fill=fill); y += step
            return y
    raise SystemExit(f"Too long for one screen, shorten it: {text}")

def slide_hook(text, s, key=None):
    from style import bg_key, GOLD
    img, d = base(key=key or bg_key(s), dim=0.36); brand(d)
    y = big_text(d, text, 300, (92, 84, 76, 68), 560)
    d.rectangle([X, y + 24, X + 140, y + 33], fill=GOLD)
    return img

def slide_beat(q, a, s, src=None):
    from style import bg_key, GOLD
    img, d = base(key=bg_key(s), dim=0.52); brand(d)
    d.text((X, 270), q, font=font(42, 800), fill=GOLD)
    big_text(d, a, 345, (72, 66, 60, 54), 500)
    if src: d.text((X, 910), wrap(d, "Source: " + src, font(26, 500), TW, 1)[0], font=font(26, 500), fill="#B8C4D8")
    return img

def slide_claim(n, c):
    from style import bebas, GOLD
    img, d = base(key="benefits", dim=0.5); brand(d)
    d.text((X, 170), str(n), font=bebas(200), fill=GOLD)
    y = big_text(d, c["what"], 400, (68, 62, 56, 50), 260)
    y = lines(d, c["who"], font(38, 600), y + 16, 48, 4, "#E6EBF5", width=TW + 40)
    f = font(34, 800); w = d.textlength(c["until"], font=f)
    d.rounded_rectangle([X, y + 22, X + w + 36, y + 80], radius=8, fill=CORAL); d.text((X + 18, y + 30), c["until"], font=f, fill=WHITE)
    return img

def slide_end(line1, line2="I-follow: may bagong pwedeng i-claim araw-araw"):
    from style import shade, wordmark, wordmark_width, GOLD
    img, d = base(key="end", dim=0.35); shade(img, 300, H, 0.1, 0.6); d = ImageDraw.Draw(img)
    def center(text, f, y, fill): d.text(((W - d.textlength(text, font=f)) / 2, y), text, font=f, fill=fill)
    wordmark(d, (W - wordmark_width(48)) / 2, 120, 48)
    y = 440
    for ln in wrap(d, line1, font(56, 800), W - 110, 3): center(ln, font(56, 800), y, WHITE); y += 68
    center("balita.dunong.org", font(52, 800), y + 14, GOLD); y += 110
    for ln in wrap(d, line2, font(34, 700), W - 140, 2): center(ln, font(34, 700), y, "#E6EBF5"); y += 44
    return img

def short_reel(slides, out):
    n = len(slides); slides = [(progress(im, i, n), t) for i, (im, t) in enumerate(slides)]
    total = sum(t for _, t in slides)
    print(f"{os.path.basename(out)}: {total:.1f} s" + ("" if total <= 20.5 else "  TOO LONG: shorten the texts or use fewer screens"))
    render(slides, out)

def story_slides(s):
    c = s.get("reel") or {}
    if not c.get("hook") or not c.get("beats"):
        raise SystemExit(f"{s['id']}: add a \"reel\" field (hook + beats) in stories.json first; see the top of this file")
    if too_long(c["hook"], 12) or any(too_long(a, 14) for _, a in c["beats"]) or not 2 <= len(c["beats"]) <= 4:
        raise SystemExit(f"{s['id']}: hook 12 words at most, 2 to 4 beats, each answer 14 words at most")
    secs = lambda t: round(min(3.8, max(2.4, 1.1 + len(t.split()) / 3.4)), 1)
    out = [(slide_hook(c["hook"], s), 2.8)]
    for i, (q, a) in enumerate(c["beats"]):
        out.append((slide_beat(q, a, s, s.get("source") if i == len(c["beats"]) - 1 else None), secs(q + " " + a)))
    has = bool((s.get("howto") or {}).get("steps"))
    out.append((slide_end("Kumpleto ang steps sa" if has else "Buong kuwento sa", *([] if has else ["I-follow ang Balitang Panalo para sa good news araw-araw"])), 2.6))
    return out

def claim_image(items, path, now):
    """4:5 graphic of the same three items, for photo posts and Stories."""
    from style import photo_bg, wordmark, GOLD
    w, h = 1080, 1350; img = photo_bg(w, h, "benefits", dim=0.6); d = ImageDraw.Draw(img)
    wordmark(d, 60, 70, 46)
    d.text((60, 180), "3 na pwede mong", font=font(72, 800), fill=WHITE); d.text((60, 262), "i-claim ngayon", font=font(72, 800), fill=GOLD)
    y = 400
    for n, s in enumerate(items, 1):
        c = s["reel"]["claim"]; d.rounded_rectangle([50, y, w - 50, y + 266], radius=22, fill=(14, 28, 56))
        d.text((82, y + 26), f"{n}.", font=font(46, 800), fill=GOLD); yy = y + 26
        for ln in wrap(d, c["what"], font(42, 800), w - 270, 2): d.text((150, yy), ln, font=font(42, 800), fill=WHITE); yy += 51
        for ln in wrap(d, c["who"], font(30, 500), w - 270, 2): d.text((150, yy + 4), ln, font=font(30, 500), fill="#D5DDEC"); yy += 38
        d.text((150, yy + 12), c["until"], font=font(32, 800), fill="#FF8A73"); y += 286
    d.text((60, 1284), "Kumpleto ang steps: balita.dunong.org", font=font(34, 700), fill=WHITE)
    img.save(path)

def slide_fulllist(label):
    """Tue-Sat 'new entries' reel: send viewers to the full list (the link is also in every caption)."""
    from style import shade, bebas, serif, GOLD
    img, d = base(key="top10", dim=0.3)
    shade(img, 0, 420, 0.45, 0.2); d = ImageDraw.Draw(img); brand(d)
    y = 380
    for ln in wrap(d, "TINGNAN ANG BUONG TOP 10", bebas(120), TW + 60, 3):
        d.text((X, y), ln, font=bebas(120), fill=GOLD); y += 112
    y = lines(d, "good news ngayong linggo", font(42, 700), y + 14, 52, 2, WHITE)
    d.text((X, y + 20), "Linggo ng " + label, font=font(30, 600), fill="#C9D3E6")
    y += 100
    d.text((X, y), "Buong listahan:", font=font(30, 600), fill=WHITE)
    f = font(40, 800); msg = "balita.dunong.org/#top10"; w = d.textlength(msg, font=f)
    d.rounded_rectangle([X - 4, y + 44, X + w + 28, y + 108], radius=6, fill=GOLD)
    d.text((X + 12, y + 54), msg, font=f, fill="#111111")
    d.text((X, y + 132), "Link din sa caption", font=font(30, 700), fill=WHITE)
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
                slides.append((slide_story_text("Ang balita", s["summary"], s), read_secs(s["summary"], 6.0, 12.0)))
            slides += [(slide_fulllist(label), 5.0), (slide_outro(), 4.0)]
        print("Top 10 reel:", kind, "new:", " ".join(new_list) or "-")
        render(slides, out)
    elif mode == "story":
        for sid in sys.argv[2:]:
            s = by.get(sid)
            if not s: print("unknown id", sid); continue
            short_reel(story_slides(s), os.path.join(ROOT, "reels", f"story-{sid}.mp4"))
    elif mode == "claim":
        items = [by[i] for i in sys.argv[2:]]
        if len(items) != 3 or any(not (x.get("reel") or {}).get("claim") for x in items):
            raise SystemExit('give 3 story ids that each have "reel": {"claim": {what, who, until}}')
        day = datetime.now(MNL).strftime("%Y-%m-%d")
        sl = [(slide_hook("3 na pwede mong i-claim ngayon", None, key="benefits"), 2.6)]
        for n, x in enumerate(items, 1):
            c = x["reel"]["claim"]; sl.append((slide_claim(n, c), round(min(4.4, max(3.2, 1.2 + len((c["what"] + " " + c["who"] + " " + c["until"]).split()) / 3.6)), 1)))
        sl.append((slide_end("Kumpleto ang steps sa"), 2.6))
        short_reel(sl, os.path.join(ROOT, "reels", f"claim-{day}.mp4"))
        claim_image(items, os.path.join(ROOT, "assets", f"claim-{day}.png"), day)
    else:
        print(__doc__)

if __name__ == "__main__":
    main()
