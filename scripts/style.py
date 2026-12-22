"""Shared look for every graphic and reel: soft, subtle gradients instead of flat color blocks.

The gradients are gentle on purpose (a few shades apart) so text stays the star:
- navy:  deep navy fading to a slightly lighter blue toward the bottom right, with a faint warm glow
- sun:   warm yellow fading to golden yellow
- coral: coral fading to a warmer orange
"""
from PIL import Image, ImageDraw, ImageFilter

NAVY = ("#0b2340", "#173f69")     # top-left -> bottom-right
SUN_G = ("#ffd65c", "#ffb733")
CORAL_G = ("#e6493b", "#f27a4a")

def _rgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

def gradient(w, h, c1, c2, angle="diag"):
    """Smooth linear gradient from c1 to c2. angle: 'diag' (top-left to bottom-right), 'v' (top to bottom), 'h'."""
    import numpy as np
    a, b = np.array(_rgb(c1), float), np.array(_rgb(c2), float)
    x = np.linspace(0, 1, w)[None, :]; y = np.linspace(0, 1, h)[:, None]
    t = {"h": x + 0 * y, "v": y + 0 * x}.get(angle, (x * 0.45 + y * 0.55))
    t = t * t * (3 - 2 * t)                          # ease in/out so there are no visible bands
    arr = a + (b - a) * t[..., None]
    arr += np.random.default_rng(7).uniform(-1.2, 1.2, arr.shape)   # tiny dither against banding
    return Image.fromarray(np.clip(arr, 0, 255).astype("uint8"), "RGB")

def glow(img, cx, cy, r, color="#ffc93c", strength=70):
    """A soft, blurred circle of light (alpha 0-255) on top of img, in place."""
    layer = Image.new("RGBA", img.size, _rgb(color) + (0,))
    ImageDraw.Draw(layer).ellipse([cx - r, cy - r, cx + r, cy + r], fill=_rgb(color) + (strength,))
    layer = layer.filter(ImageFilter.GaussianBlur(r * 0.6))
    img.paste(Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB"))

def soft_sun(img, cx, cy, r):
    """The brand sun, but softer: a crisp white disc with a blurred warm-white halo instead of hard rings."""
    halo = Image.new("RGBA", img.size, (255, 246, 214, 0)); hd = ImageDraw.Draw(halo)
    hd.ellipse([cx - r * 1.4, cy - r * 1.4, cx + r * 1.4, cy + r * 1.4], fill=(255, 246, 214, 170))
    halo = halo.filter(ImageFilter.GaussianBlur(r * 0.22))
    out = Image.alpha_composite(img.convert("RGBA"), halo)
    k = 4                                            # draw the disc 4x larger, then shrink: smooth edge
    big = Image.new("L", (img.size[0] * k, img.size[1] * k), 0)
    ImageDraw.Draw(big).ellipse([(cx - r) * k, (cy - r) * k, (cx + r) * k, (cy + r) * k], fill=255)
    out.paste((255, 255, 255, 255), (0, 0), big.resize(img.size, Image.LANCZOS))
    img.paste(out.convert("RGB"))

def navy_bg(w, h, glow_at=None):
    img = gradient(w, h, *NAVY)
    glow(img, *(glow_at or (int(w * 0.95), int(h * 0.08))), int(min(w, h) * 0.5), "#4a8fd8", 46)
    return img

def sun_bg(w, h):
    return gradient(w, h, *SUN_G)

def band(img, box, kind):
    """Paste a gradient band (kind 'sun' or 'coral') into box = (x0, y0, x1, y1)."""
    x0, y0, x1, y1 = box
    c = SUN_G if kind == "sun" else CORAL_G
    img.paste(gradient(x1 - x0, y1 - y0, c[0], c[1], "h"), (x0, y0))

# ---------------------------------------------------------------------------------------------
# Photo backgrounds (Dec 2026): every graphic and reel now sits on a themed, editorial background
# per category, from assets/bg/<key>-v.jpg (9:16, reels) and <key>-s.jpg (square, graphics).
# The pictures keep their detail on the right edge and are dark on the left, where the text goes;
# photo_bg() darkens them a little more (dim) so white text always reads. To change a category's
# look, replace its two files (same names). Fonts: Plus Jakarta Sans for headlines and text (it has the ₱ sign),
# Bebas Neue for the wordmark, numbers and "TOP 10".
# ---------------------------------------------------------------------------------------------
import os, re
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BG_DIR = os.path.join(_ROOT, "assets", "bg")
GOLD = "#F2B705"

# category -> background key (assets/bg/<key>-v.jpg / -s.jpg)
BG_FOR_CAT = {"Benefits": "benefits", "Jobs & Economy": "jobs", "Sports": "sports", "Nature": "nature",
              "Health": "health", "Achievers": "inspiring", "Community": "festival", "Arts": "festival",
              "Infrastructure": "infrastructure", "Education": "education", "Faith": "faith",
              "Inspiring": "inspiring", "Sale at Promo": "sale", "Holiday": "holiday",
              "Technology": "technology", "OFW": "ofw"}
# a story's title can pick a better-fitting background than its category (not for sales/promos)
BG_KEYWORDS = [
    ("ofw", r"\b(OFWs?|overseas Filipinos?|balikbayan|DMW|OWWA|migrant workers?)\b"),
    ("holiday", r"\b(long weekend|holidays?|walang pasok|non-working day)\b"),
    ("festival", r"\b(festival|fiesta|Panagbenga|Sinulog|Kadayawan|Ati-Atihan|MassKara|Dinagyang)\b"),
    ("technology", r"\b(DICT|free Wi-?Fi|5G|eGov(PH)?|internet|satellite|cybersecurity)\b"),
]
# category chip colors (background, text): the same accent colors the backgrounds were made with
CAT_COLORS = {"Benefits": ("#F2B705", "#111111"), "Jobs & Economy": ("#F26B1D", "#111111"),
              "Sports": ("#D7263D", "#FFFFFF"), "Nature": ("#7CC242", "#111111"),
              "Health": ("#12A150", "#0B1220"), "Achievers": ("#FFB347", "#111111"),
              "Community": ("#E0368C", "#FFFFFF"), "Arts": ("#E0368C", "#FFFFFF"),
              "Infrastructure": ("#8FA3BF", "#111111"), "Education": ("#2F6FE4", "#FFFFFF"),
              "Faith": ("#F5F0E6", "#111111"), "Inspiring": ("#FFB347", "#111111"),
              "Sale at Promo": ("#FF4F6D", "#111111"), "Holiday": ("#1FB5D6", "#111111"),
              "Technology": ("#7B61FF", "#FFFFFF"), "OFW": ("#5AA9FF", "#111111")}

def cat_colors(category):
    return CAT_COLORS.get(category or "", ("#8FA3BF", "#111111"))

def bg_key(story):
    """Background key for a story: a keyword in its title first (OFW, holiday, festival, tech), else its category."""
    cat = (story or {}).get("category", "")
    if cat != "Sale at Promo":
        t = (story or {}).get("title", "")
        for key, rx in BG_KEYWORDS:
            if re.search(rx, t, re.I):
                return key
    return BG_FOR_CAT.get(cat, "inspiring")

def _cover(img, w, h, ax=0.5, ay=0.5):
    s = max(w / img.width, h / img.height)
    img = img.resize((max(w, round(img.width * s)), max(h, round(img.height * s))), Image.LANCZOS)
    x, y = round((img.width - w) * ax), round((img.height - h) * ay)
    return img.crop((x, y, x + w, y + h))

def shade(img, y0, y1, a0, a1):
    """Darken img between rows y0 and y1, from alpha a0 (0-1) at y0 to a1 at y1, in place."""
    import numpy as np
    arr = np.asarray(img.convert("RGB")).astype("float32")
    y0, y1 = max(0, y0), min(img.height, y1)
    if y1 <= y0: return img
    t = np.linspace(a0, a1, y1 - y0, dtype="float32")[:, None, None]
    arr[y0:y1] *= (1 - t)
    img.paste(Image.fromarray(arr.clip(0, 255).astype("uint8"), "RGB"))
    return img

def photo_bg(w, h, key, dim=0.35, ax=None, ay=None):
    """The themed background for key, cropped to w x h and darkened by dim (0-1).
    Tall sizes use the 9:16 file, others the square one; falls back to the other file, then to navy."""
    tall = h / w > 1.4
    names = [f"{key}-{'v' if tall else 's'}.jpg", f"{key}-{'s' if tall else 'v'}.jpg"]
    for n in names:
        p = os.path.join(BG_DIR, n)
        if os.path.exists(p):
            src = Image.open(p).convert("RGB")
            # keep the right side (where the scene is) when cutting width; keep the upper part when cutting height
            img = _cover(src, w, h, 1.0 if ax is None else ax, 0.3 if ay is None else ay)
            if dim:
                img = Image.blend(img, Image.new("RGB", img.size, (7, 12, 26)), dim)
            return img
    return navy_bg(w, h)

def bebas(size):
    from PIL import ImageFont
    return ImageFont.truetype(os.path.join(_ROOT, "assets", "fonts", "BebasNeue-Regular.ttf"), size)

def serif(size):
    from PIL import ImageFont
    return ImageFont.truetype(os.path.join(_ROOT, "assets", "fonts", "DMSerifDisplay-Regular.ttf"), size)

# ---------- Dunong masthead ----------
# Owner's rule (Dec 22, 2026): every Dunong and Balitang Panalo kit item shows the DUNONG brand first.
# Same lockup as scripts/kit/build.py (mast_img) in dunong-hub: white pill, Dunong logo, "Dunong", divider, strand.
# Every graphic and reel slide draws its brand through wordmark(), so nothing can go out without it.
_MAST = {}

def masthead(size, strand="Balitang Panalo"):
    from PIL import ImageFont
    key = (size, strand)
    if key in _MAST: return _MAST[key]
    fdir = os.path.join(_ROOT, "assets", "fonts")
    ls, pad, gap = round(size * 1.24), round(size * 0.24), round(size * 0.28)
    fw = ImageFont.truetype(os.path.join(fdir, "outfit-latin-800-normal.woff"), round(size * 0.86))
    fs = ImageFont.truetype(os.path.join(fdir, "outfit-latin-600-normal.woff"), round(size * 0.66))
    m = ImageDraw.Draw(Image.new("RGB", (4, 4)))
    w1, w2 = m.textlength("Dunong", font=fw), m.textlength(strand, font=fs)
    bar = max(2, round(size * 0.05))
    w, h = round(pad + ls + gap + w1 + gap * 2 + bar + w2 + pad * 1.8), ls + pad * 2
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), h // 2, fill=(255, 255, 255, 245))
    k = 4; mask = Image.new("L", (ls * k, ls * k), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, ls * k - 1, ls * k - 1), round(ls * k * 0.24), fill=255)
    logo = Image.open(os.path.join(_ROOT, "assets", "dunong-logo.webp")).convert("RGB").resize((ls, ls), Image.LANCZOS)
    im.paste(logo, (pad, pad), mask.resize((ls, ls), Image.LANCZOS))
    x = pad + ls + gap
    d.text((x, h / 2), "Dunong", font=fw, fill=(19, 41, 75), anchor="lm"); x += w1 + gap
    d.rectangle((x, h * .28, x + bar, h * .72), fill=(200, 205, 215)); x += bar + gap
    d.text((x, h / 2), strand, font=fs, fill=(70, 90, 120), anchor="lm")
    _MAST[key] = im
    return im

def wordmark_width(size):
    return masthead(size).width

def wordmark(d, x, y, size, color=None):
    """The Dunong | Balitang Panalo masthead, top-left near (x, y). Returns the right edge."""
    m = masthead(size); x, y = round(x), round(y - size * 0.35)
    d._image.paste(m, (x, y), m)
    return x + m.width

def tag(d, x, y, text, category=None, colors=None, size=30, pad=(16, 8)):
    """A square-cornered category tag; colors = (background, text). Returns its right edge."""
    from build_weekly import font
    bgc, fg = colors or cat_colors(category)
    f = font(size, 800); w = d.textlength(text.upper(), font=f)
    d.rounded_rectangle([x, y, x + w + 2 * pad[0], y + size + 2 * pad[1] + 4], radius=4, fill=bgc)
    d.text((x + pad[0], y + pad[1]), text.upper(), font=f, fill=fg)
    return x + w + 2 * pad[0]
