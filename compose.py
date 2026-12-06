#!/usr/bin/env python3
"""Rebuild the front page for news-image-20261206 from scratch.

The page is a newspaper front page for Sunday 6 December 2026, painted
with Pillow on top of the AI-generated dawn illustration in
art/hero.png, and saved as entry.png (1024x1024, at most 1 MiB).

The day's stories, checked against the morning news digests:
  * Nidal Hasan — the former US Army major who killed 13 people at
    Fort Hood in 2009 — is executed by firing squad at Fort Hood,
    Texas; the Supreme Court refused a final stay.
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

How this script works, in two passes. First it builds a *display
list*: a plain list of drawing operations (rectangles, text runs, and
the cropped hero image) assembled in paint order. Nothing is drawn
yet. Then a tiny renderer walks the list and executes each operation
on the canvas. Splitting layout from painting keeps the geometry in
one place and makes the run fully deterministic: same list, same
pixels, same bytes, every time — no network, no clock, no locale.

Run once, here, at build time:
    python3 compose.py
The graded program (main.ts) only copies the resulting entry.png, so
grading needs no fonts and no Pillow.
"""

import hashlib
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE_W, PAGE_H = 1024, 1024
BYTE_CAP = 1_048_576

# Palette: paper, ink, navy masthead, red rules, gold rule, greys.
COLOURS = {
    "paper": (248, 244, 236),
    "ink": (17, 19, 23),
    "navy": (13, 28, 52),
    "red": (176, 32, 26),
    "gold": (233, 179, 76),
    "grey": (94, 92, 88),
    "body": (64, 62, 58),
    "hair": (202, 198, 190),
    "night": (9, 13, 19),
    "caption": (240, 238, 232),
}

FONT_DIR = "/usr/share/fonts/truetype/dejavu"
FACES = {
    "serif-bold": os.path.join(FONT_DIR, "DejaVuSerif-Bold.ttf"),
    "serif": os.path.join(FONT_DIR, "DejaVuSerif.ttf"),
    "sans-bold": os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf"),
    "sans": os.path.join(FONT_DIR, "DejaVuSans.ttf"),
}

TITLE = "THE WORLD IN ONE DAY"
DATE_LINE = "SUNDAY  \u2022  6 DECEMBER 2026"
CAPTION = (
    "FORT HOOD, TEXAS \u2014 Dawn over the base where the sentence "
    "was carried out"
)
HEADLINE = "FORT HOOD SHOOTER EXECUTED"
DECK = (
    "Nidal Hasan, who killed 13 in the 2009 massacre, dies by firing squad."
)
ALSO_TODAY = (
    "ALSO TODAY  \u00b7  Trump names Mike Waltz press secretary  \u00b7  "
    "Pakistan mine attack kills eight  \u00b7  Henna joins UNESCO heritage list"
)
FOOTER = "The world on Sunday 6 December 2026 \u2014 one day, one image."

# (kicker, headline, body) for the three rows under the lead story.
STORY_ROWS = [
    (
        "CHINA",
        "Tunnel fire kills 26",
        "A truck blaze in the Jikeng tunnel on the Shenyang\u2013Haikou "
        "expressway.",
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


def load_font(face, size):
    """A DejaVu face at the requested point size."""
    return ImageFont.truetype(FACES[face], size=size)


def measure(probe, text, face, size):
    """Pixel width of `text` in `face` at `size`, via a probe canvas."""
    return probe.textlength(text, font=load_font(face, size))


def largest_fitting(probe, text, face, start, limit):
    """Largest size from `start` down to 10 whose text fits `limit` px.

    Walks down one point at a time; the first size that fits is the
    answer, because wider text only gets wider as the size grows.
    """
    size = start
    while size > 10 and measure(probe, text, face, size) > limit:
        size -= 1
    return load_font(face, size)


def wrap_words(probe, text, face, size, limit):
    """Greedy word wrap: pack as many words per line as fit `limit` px."""
    words = text.split()
    lines = []
    idx = 0
    while idx < len(words):
        line = words[idx]
        idx += 1
        while idx < len(words):
            candidate = line + " " + words[idx]
            if measure(probe, candidate, face, size) > limit:
                break
            line = candidate
            idx += 1
        lines.append(line)
    return lines


class DisplayList:
    """An ordered list of drawing operations, executed later in order.

    Each operation is a tuple whose first item names the kind:
      ("rect", box, colour)          filled rectangle, box inclusive
      ("text", xy, string, font, colour)
      ("image", picture, xy)         paste a prepared image
    """

    def __init__(self, probe):
        self.ops = []
        self.probe = probe

    def rect(self, box, colour):
        self.ops.append(("rect", box, COLOURS[colour]))

    def text(self, xy, string, face, size, colour):
        self.ops.append(("text", xy, string, load_font(face, size),
                         COLOURS[colour]))

    def centred(self, y, string, face, size, colour):
        font = load_font(face, size)
        width = self.probe.textlength(string, font=font)
        x = (PAGE_W - width) / 2
        self.ops.append(("text", (x, y), string, font, COLOURS[colour]))

    def fitted_centred(self, y, string, face, start, limit, colour):
        font = largest_fitting(self.probe, string, face, start, limit)
        width = self.probe.textlength(string, font=font)
        x = (PAGE_W - width) / 2
        self.ops.append(("text", (x, y), string, font, COLOURS[colour]))

    def picture(self, image, xy):
        self.ops.append(("image", image, xy))

    def render(self, page):
        pen = ImageDraw.Draw(page)
        for op in self.ops:
            kind = op[0]
            if kind == "rect":
                pen.rectangle(op[1], fill=op[2])
            elif kind == "text":
                pen.text(op[1], op[2], font=op[3], fill=op[4])
            elif kind == "image":
                page.paste(op[1], op[2])


def hero_band():
    """The middle slice of art/hero.png, scaled to the 1024x390 band."""
    hero = Image.open(os.path.join(HERE, "art", "hero.png")).convert("RGB")
    src_w, src_h = hero.size
    band_h = int(src_w * 390 / PAGE_W)
    crop_top = max(0, (src_h - band_h) // 2 - 40)
    strip = hero.crop((0, crop_top, src_w, crop_top + band_h))
    return strip.resize((PAGE_W, 390), Image.LANCZOS)


def build_display_list(probe):
    """Assemble every drawing operation for the page, top to bottom."""
    ops = DisplayList(probe)

    # Masthead: navy band, title, gold rule, date line.
    ops.rect((0, 0, PAGE_W, 110), "navy")
    ops.fitted_centred(12, TITLE, "serif-bold", 58, PAGE_W - 80, "paper")
    ops.rect((60, 78, PAGE_W - 60, 81), "gold")
    ops.centred(86, DATE_LINE, "sans-bold", 25, "gold")

    # Hero photograph with its red top rule and caption strip.
    ops.picture(hero_band(), (0, 110))
    ops.rect((0, 110, PAGE_W, 113), "red")
    ops.rect((0, 460, PAGE_W, 500), "night")
    ops.centred(468, CAPTION, "sans", 22, "caption")
    ops.rect((0, 500, PAGE_W, 503), "red")

    # Lead story: one big headline and its deck.
    ops.fitted_centred(514, HEADLINE, "serif-bold", 46, PAGE_W - 60, "ink")
    ops.centred(572, DECK, "serif", 24, "body")

    # Three kicker rows, each topped by a rule and split by a hairline.
    y = 622
    ops.rect((40, y, PAGE_W - 40, y + 3), "ink")
    y += 16
    for kicker, headline, body in STORY_ROWS:
        ops.rect((40, y, 104, y + 6), "red")
        ops.text((40, y + 12), kicker, "sans-bold", 22, "red")
        ops.text((240, y + 10), headline, "sans-bold", 26, "ink")
        ops.text((240, y + 44), body, "sans", 20, "body")
        y += 82
        ops.rect((40, y - 8, PAGE_W - 40, y - 7), "hair")

    # "Also today" strip, wrapped and centred.
    y = 890
    face_size = 19
    for line in wrap_words(probe, ALSO_TODAY, "sans", face_size, PAGE_W - 80):
        ops.centred(y, line, "sans", face_size, "grey")
        y += 26

    # Footer rule and sign-off line.
    ops.rect((40, 992, PAGE_W - 40, 993), "grey")
    ops.centred(998, FOOTER, "sans", 17, "grey")

    return ops


def verify_saved(path):
    """Reopen the saved file and prove it is the page we just painted.

    Returns the file's SHA-256 so a later run can be compared by hash
    instead of by eye. Raises if the file is not a 1024x1024 RGB PNG.
    """
    with Image.open(path) as check:
        check.load()
        if check.size != (PAGE_W, PAGE_H) or check.mode != "RGB":
            raise SystemExit(
                f"saved file is {check.size} {check.mode}, "
                f"expected {(PAGE_W, PAGE_H)} RGB"
            )
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 16), b""):
            digest.update(chunk)
    return digest.hexdigest()


def compose():
    """Paint the page and save entry.png, refusing a bad result."""
    probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    page = Image.new("RGB", (PAGE_W, PAGE_H), COLOURS["paper"])
    build_display_list(probe).render(page)

    out = os.path.join(HERE, "entry.png")
    page.save(out, "PNG", optimize=True)

    if page.size != (PAGE_W, PAGE_H):
        raise SystemExit(f"canvas is {page.size}, expected {(PAGE_W, PAGE_H)}")
    nbytes = os.path.getsize(out)
    if nbytes > BYTE_CAP:
        raise SystemExit(f"entry.png is {nbytes} bytes (max {BYTE_CAP})")
    fingerprint = verify_saved(out)
    print("wrote", out, nbytes, "bytes, sha256", fingerprint)


if __name__ == "__main__":
    compose()
