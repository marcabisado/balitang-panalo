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
