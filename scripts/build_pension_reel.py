#!/usr/bin/env python3
"""A "pension dates" reel for SSS and GSIS pensioners, in the same look as the other reels.

The dates live in DATA below and must come from the Gabay hub gabay/sss-gsis-pension.html
(guides.json), which cites the source of each one. Update DATA, then run from the repo root:
  python3 scripts/build_pension_reel.py      -> reels/pension-dates.mp4
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_reels import base, sun_on, navy_floor, brand, lines, chip, slide_outro, render, W, X, TW
from build_weekly import font, ROOT, SUN, SEA, WHITE, CORAL

TITLE = "Kailan papasok ang pension ni Lola at Lolo?"
SUB = "SSS at GSIS: Disyembre 2026 at Enero 2027"
DATA = [
    # (agency, heading, [(date, day, what)], note or "")
    ("SSS", "Disyembre 2026", [
        ("Dec 1", "Martes", "Batch 1: December + 13th month pension"),
        ("Dec 4", "Biyernes", "Batch 2, at non-PESONet banks"),
    ], "Batch 1 kung ang date of contingency ay ika-1 hanggang 15; Batch 2 kung ika-16 hanggang katapusan."),
    ("GSIS", "Disyembre 2026", [
        ("Dec 1", "Martes", "Christmas cash gift, hanggang ₱15,000"),
        ("Dec 4", "Biyernes", "December pension (inagahan mula Dec 8)"),
    ], ""),
    ("SSS", "Enero 2027", [
        ("Dec 29", "Martes", "Batch 1 (walang pasok mula Dec 30 hanggang Jan 1)"),
        ("Jan 15", "Biyernes", "Batch 2 (Sabado ang Jan 16)"),
    ], "Inaasahang petsa, batay sa patakaran ng SSS. Ang opisyal na anunsyo ang masusunod."),
    ("GSIS", "Enero 2027", [
        ("Jan 8", "Biyernes", "January pension (regular na ika-8)"),
    ], ""),
]


def slide_title():
    img, d = base(key="benefits", dim=0.4); brand(d)
    chip(d, "Pension dates", 200, category="Benefits")
    y = lines(d, TITLE, font(72, 800), 280, 82, 4, WHITE)
    d.rectangle([X, y + 22, X + 140, y + 29], fill=SUN)
    lines(d, SUB, font(40, 700), y + 60, 50, 2, SUN)
    return img


def slide_dates(agency, heading, rows, note):
    img, d = base(key="benefits", dim=0.6); brand(d)
    chip(d, agency, 170, CORAL if agency == "SSS" else "#1f8a8a")
    d.text((X, 236), heading, font=font(54, 800), fill=WHITE)
    y = 340
    for date, day, what in rows:
        d.text((X, y), date, font=font(86, 800), fill=SUN)
        dx = X + d.textlength(date, font=font(86, 800)) + 22
        d.text((dx, y + 40), day, font=font(34, 700), fill="#C9D3E6")
        y = lines(d, what, font(38, 700), y + 102, 46, 2, WHITE) + 34
    if note:
        lines(d, note, font(27, 500), max(y, 800), 36, 3, "#c9d6e4")
    return img


def slide_more():
    img, d = base(key="benefits", dim=0.55); brand(d)
    y = lines(d, "Buong 2027 schedule, at paano hindi ma-suspend ang pension (ACOP at APIR):", font(46, 800), 300, 58, 5, WHITE)
    d.text((X, y + 40), "balita.dunong.org/gabay", font=font(44, 800), fill=SUN)
    lines(d, "I-share sa pamilyang may pensioner", font(32, 600), y + 120, 42, 2, "#c9d6e4")
    return img


def main():
    def secs(rows, note):
        words = sum(len(w.split()) for r in rows for w in r) + len(note.split())
        return round(min(9.0, max(4.5, 1.5 + words / 3.0)), 1)
    slides = [(slide_title(), 3.6)]
    slides += [(slide_dates(*x), secs(x[2], x[3])) for x in DATA]
    slides += [(slide_more(), 4.5), (slide_outro(), 4.0)]
    render(slides, os.path.join(ROOT, "reels", "pension-dates.mp4"))


if __name__ == "__main__":
    main()
