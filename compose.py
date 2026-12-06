#!/usr/bin/env python3
"""Compose the news-image-20261206 front page at build time.

Takes art/hero.png — AI-generated dawn illustration of the flag at
half-mast over Fort Hood, no text — and paints a newspaper front page
over it with Pillow, saving the result as entry.png (1024x1024, under
1 MiB). Run once here. The runtime program (main.ts) only copies
entry.png into the output directory, so the graded runs are
deterministic and need no network, no fonts and no Pillow.

The day in the picture is Sunday 6 December 2026. The stories, all
checked against the day's news digests before this file was written:
  * Former US Army major Nidal Hasan — the Fort Hood shooter who
    killed 13 people in 2009 — is executed by firing squad at Fort
    Hood, Texas, on Saturday; the Supreme Court refused a final
    stay.
  * A truck fire in the Jikeng tunnel on the Shenyang-Haikou
    expressway in Fujian, China, kills 26 people.
  * The Saudi-led coalition launches strikes as the Houthis threaten
    Riyadh and Jeddah.
  * Britain's spy chief says more than 600,000 Russian troops have
    been killed in Ukraine.
  * Also: Trump names UN ambassador Mike Waltz his next press
    secretary; a militant attack on a mine in Pakistan kills eight,
    including Australian and South African nationals; henna is
    recognised by UNESCO as Intangible Cultural Heritage.

The page is painted in sections, top to bottom: a navy masthead naming
the day, the hero illustration with a caption strip, one big lead
headline with its deck, three kicker rows, an "also today" strip and a
footer line. Text uses the DejaVu faces shipped with the system. The
script refuses to finish unless the canvas is exactly 1024x1024 and the
file is at most 1 MiB, so a broken layout fails here, not at grading.
"""
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.abspath(__file__))
CANVAS_W, CANVAS_H = 1024, 1024
PAPER_BG = (248, 244, 236)
INK_FG = (17, 19, 23)
NAVY_BAND = (13, 28, 52)
ACCENT_RED = (176, 32, 26)
GOLD_RULE = (233, 179, 76)
MUTED = (94, 92, 88)
BODY_FG = (64, 62, 58)
HAIRLINE = (202, 198, 190)

SERIF_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SERIF_PLAIN = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
SANS_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
SANS_PLAIN = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def load_face(path, size):
    return ImageFont.truetype(path, size=size)


def best_fit(draw, text, face_path, top_size, limit):
    """Shrink from top_size until text fits limit, by halving the gap."""
    lo, hi = 10, top_size
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if draw.textlength(text, font=load_face(face_path, mid)) <= limit:
            lo = mid
        else:
            hi = mid - 1
    return load_face(face_path, lo)


def wrap_text(draw, text, face, limit):
    """Greedy word wrap of text to lines no wider than limit."""
    lines, current = [], ""
    for word in text.split():
        trial = f"{current} {word}".strip()
        if draw.textlength(trial, font=face) <= limit:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def draw_centred(draw, y, text, face, fill):
    tw = draw.textlength(text, font=face)
    draw.text(((CANVAS_W - tw) / 2, y), text, font=face, fill=fill)


def paint_masthead(draw):
    draw.rectangle([0, 0, CANVAS_W, 110], fill=NAVY_BAND)
    title_face = best_fit(
        draw, "THE WORLD IN ONE DAY", SERIF_BOLD, 58, CANVAS_W - 80
    )
    draw_centred(draw, 12, "THE WORLD IN ONE DAY", title_face, PAPER_BG)
    draw.rectangle([60, 78, CANVAS_W - 60, 81], fill=GOLD_RULE)
    draw_centred(
        draw, 86, "SUNDAY  \u2022  6 DECEMBER 2026",
        load_face(SANS_BOLD, 25), GOLD_RULE,
    )


def paint_hero(page, draw):
    hero = Image.open(os.path.join(ROOT, "art", "hero.png")).convert("RGB")
    src_w, src_h = hero.size
    band_h = int(src_w * 390 / 1024)
    crop_top = max(0, (src_h - band_h) // 2 - 40)
    band = hero.crop((0, crop_top, src_w, crop_top + band_h))
    page.paste(band.resize((1024, 390), Image.LANCZOS), (0, 110))
    draw.rectangle([0, 110, CANVAS_W, 113], fill=ACCENT_RED)
    draw.rectangle([0, 460, CANVAS_W, 500], fill=(9, 13, 19))
    draw_centred(
        draw, 468, "FORT HOOD, TEXAS \u2014 Dawn over the base where the sentence was carried out",
        load_face(SANS_PLAIN, 22), (240, 238, 232),
    )
    draw.rectangle([0, 500, CANVAS_W, 503], fill=ACCENT_RED)


def paint_lead(draw):
    headline = "FORT HOOD SHOOTER EXECUTED"
    face = best_fit(draw, headline, SERIF_BOLD, 46, CANVAS_W - 60)
    draw_centred(draw, 514, headline, face, INK_FG)
    draw_centred(
        draw, 572,
        "Nidal Hasan, who killed 13 in the 2009 massacre, dies by firing squad.",
        load_face(SERIF_PLAIN, 24), BODY_FG,
    )


STORIES = [
    (
        "CHINA",
        "Tunnel fire kills 26",
        "A truck blaze in the Jikeng tunnel on the Shenyang\u2013Haikou expressway.",
    ),
    (
        "MIDDLE EAST",
        "Houthis threaten Riyadh",
        "Saudi-led coalition strikes back as missiles target the capital.",
    ),
    (
        "UKRAINE",
        "600,000 Russian troops killed",
        "Britain's spy chief puts the toll of the war in Ukraine.",
    ),
]


def paint_rows(draw):
    y = 622
    draw.rectangle([40, y, CANVAS_W - 40, y + 3], fill=INK_FG)
    y += 16
    for kicker, headline, body in STORIES:
        draw.rectangle([40, y, 104, y + 6], fill=ACCENT_RED)
        draw.text((40, y + 12), kicker, font=load_face(SANS_BOLD, 22),
                  fill=ACCENT_RED)
        draw.text((240, y + 10), headline, font=load_face(SANS_BOLD, 26),
                  fill=INK_FG)
        draw.text((240, y + 44), body, font=load_face(SANS_PLAIN, 20),
                  fill=BODY_FG)
        y += 82
        draw.rectangle([40, y - 8, CANVAS_W - 40, y - 7], fill=HAIRLINE)


def paint_also(draw):
    strip = (
        "ALSO TODAY  \u00b7  Trump names Mike Waltz press secretary  \u00b7  "
        "Pakistan mine attack kills eight  \u00b7  Henna joins UNESCO heritage list"
    )
    face = load_face(SANS_PLAIN, 19)
    y = 890
    for line in wrap_text(draw, strip, face, CANVAS_W - 80):
        draw_centred(draw, y, line, face, MUTED)
        y += 26


def paint_footer(draw):
    draw.rectangle([40, 992, CANVAS_W - 40, 993], fill=MUTED)
    draw_centred(
        draw, 998,
        "The world on Sunday 6 December 2026 \u2014 one day, one image.",
        load_face(SANS_PLAIN, 17), MUTED,
    )


def build():
    page = Image.new("RGB", (CANVAS_W, CANVAS_H), PAPER_BG)
    draw = ImageDraw.Draw(page)
    paint_masthead(draw)
    paint_hero(page, draw)
    paint_lead(draw)
    paint_rows(draw)
    paint_also(draw)
    paint_footer(draw)
    out = os.path.join(ROOT, "entry.png")
    page.save(out, "PNG", optimize=True)
    # Refuse to finish unless the canvas and the file meet the bounty
    # limits, so a broken layout fails here instead of at grading.
    assert page.size == (CANVAS_W, CANVAS_H), (
        f"canvas is {page.size}, expected {(CANVAS_W, CANVAS_H)}"
    )
    nbytes = os.path.getsize(out)
    assert nbytes <= 1_048_576, f"entry.png is {nbytes} bytes (max 1 MiB)"
    print("wrote", out, nbytes, "bytes")


build()
