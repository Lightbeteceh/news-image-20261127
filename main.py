#!/usr/bin/env python3
"""Render the 27 November 2026 front page: one 1024x1024 PNG, deterministic.

Reads stories.json next to this file, draws a cream newspaper front page
with PIL: masthead, numbers strip, the-day-in-UTC strip, 3 lead cards with
drawn illustrations, 10 small cards, 25 ALSO ON items, DATE CHECK footer.
No network, no clock, no randomness: two runs write byte-identical PNGs.
Layout rules enforced in code: every illustration shape stays >=2px inside
its box, every body is measured with PIL and must fit its line budget ending
in a complete sentence (no "..."), every text block keeps >=4px from the
line below it. Any violation raises instead of rendering.
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
W = H = 1024
MARGIN = 20
CW = W - 2 * MARGIN  # 984 content width

BG = (247, 241, 222)       # cream paper
CARD = (255, 253, 246)     # card paper
INK = (25, 23, 19)
MUTED = (107, 98, 82)
RULE = (184, 172, 148)
ACCENT = (158, 27, 27)     # masthead red
TAGC = {"CONFIRMED": (30, 107, 52), "OFFICIAL": (29, 78, 137),
        "REPORTED": (138, 90, 0)}

ILLU_BG = {
    "ballot": (214, 228, 240), "tanker": (198, 222, 232),
    "storm": (203, 211, 224), "chart": (220, 235, 214),
    "candles": (232, 226, 208), "stars": (210, 216, 238),
    "drones": (224, 224, 224), "skyline": (238, 220, 196),
    "field": (206, 230, 196), "radar": (216, 228, 224),
    "refinery": (238, 214, 196), "cloud": (214, 222, 236),
    "pact": (228, 220, 232),
}


def font(name, size):
    return ImageFont.truetype(str(HERE / "fonts" / name), size)


F_SERIF_B = lambda s: font("DejaVuSerif-Bold.ttf", s)     # noqa: E731
F_SERIF = lambda s: font("DejaVuSerif.ttf", s)            # noqa: E731
F_SANS_B = lambda s: font("DejaVuSans-Bold.ttf", s)       # noqa: E731
F_SANS = lambda s: font("DejaVuSans.ttf", s)              # noqa: E731


def wrap(text, fnt, width):
    """Greedy word wrap measured with PIL; returns list of lines."""
    lines, cur = [], ""
    for word in text.split(" "):
        trial = word if not cur else cur + " " + word
        if fnt.getlength(trial) <= width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def fit_text(text, fnt, width, max_lines, what, sentence=True):
    """Wrap and assert the line budget; forbid truncation markers."""
    assert "..." not in text, f"{what}: body contains '...'"
    lines = wrap(text, fnt, width)
    assert len(lines) <= max_lines, (
        f"{what}: {len(lines)} lines > {max_lines}: {lines}")
    if sentence:
        assert lines[-1].rstrip().endswith((".", "!", "?", "”", '"', "’")), (
            f"{what}: last line does not end a sentence: {lines[-1]!r}")
    return lines


class Box:
    """A drawing surface that refuses any shape outside its box minus 2px."""

    def __init__(self, draw, x0, y0, x1, y1):
        self.d = draw
        self.x0, self.y0, self.x1, self.y1 = x0, y0, x1, y1
        self.ix0, self.iy0, self.ix1, self.iy1 = x0 + 2, y0 + 2, x1 - 2, y1 - 2

    def _ok(self, a, b, c, e):
        assert a >= self.ix0 and b >= self.iy0, "shape escapes box (top/left)"
        assert c <= self.ix1 and e <= self.iy1, "shape escapes box (bot/right)"

    def rect(self, a, b, c, e, **kw):
        self._ok(a, b, c, e)
        self.d.rectangle([a, b, c, e], **kw)

    def ell(self, a, b, c, e, **kw):
        self._ok(a, b, c, e)
        self.d.ellipse([a, b, c, e], **kw)

    def poly(self, pts, **kw):
        for (a, b) in pts:
            assert self.ix0 <= a <= self.ix1 and self.iy0 <= b <= self.iy1, \
                "polygon point escapes box"
        self.d.polygon(pts, **kw)

    def line(self, pts, **kw):
        for (a, b) in pts:
            assert self.ix0 <= a <= self.ix1 and self.iy0 <= b <= self.iy1, \
                "line point escapes box"
        self.d.line(pts, **kw)

    def text(self, x, y, s, fnt, fill=INK):
        tw = fnt.getlength(s)
        th = fnt.getbbox(s)[3] - fnt.getbbox(s)[1]
        assert x >= self.ix0 and y >= self.iy0, "text escapes box (top/left)"
        assert x + tw <= self.ix1 and y + th <= self.iy1, "text escapes box"
        self.d.text((x, y), s, font=fnt, fill=fill)

    def centre_text(self, y, s, fnt, fill=INK):
        tw = fnt.getlength(s)
        cx = (self.x0 + self.x1) / 2
        self.text(cx - tw / 2, y, s, fnt, fill=fill)


def illu_ballot(b):
    w, h = b.x1 - b.x0, b.y1 - b.y0
    b.rect(b.x0 + 14, b.y0 + h - 46, b.x0 + w - 14, b.y0 + h - 12, fill=(90, 90, 96))
    for i in range(5):
        cx = b.x0 + 30 + i * 52
        b.rect(cx, b.y0 + h - 96, cx + 14, b.y0 + h - 48, fill=(120, 120, 128))
    b.poly([(b.x0 + 14, b.y0 + h - 96), (b.x0 + w / 2, b.y0 + 14),
            (b.x0 + w - 14, b.y0 + h - 96)], fill=(140, 40, 40))
    b.centre_text(b.y0 + h - 40, "65 – 65", F_SERIF_B(26), fill=(255, 253, 246))


def illu_tanker(b):
    w, h = b.x1 - b.x0, b.y1 - b.y0
    sea = b.y0 + int(h * 0.55)
    b.rect(b.x0 + 8, sea, b.x1 - 8, b.y1 - 8, fill=(46, 110, 150))
    b.rect(b.x0 + 40, sea - 26, b.x0 + w - 60, sea - 4, fill=(40, 40, 44))
    b.rect(b.x0 + w - 96, sea - 52, b.x0 + w - 66, sea - 26, fill=(40, 40, 44))
    b.poly([(b.x0 + 52, sea - 40), (b.x0 + 66, sea - 58), (b.x0 + 80, sea - 40)],
           fill=(230, 120, 30))
    b.ell(b.x0 + 150, b.y0 + 12, b.x0 + 178, b.y0 + 40, fill=(30, 30, 34))
    for ang in range(0, 360, 45):
        import math
        r1, r2 = 12, 20
        cx, cy = b.x0 + 164, b.y0 + 26
        x1 = cx + r1 * math.cos(math.radians(ang))
        y1 = cy + r1 * math.sin(math.radians(ang))
        x2 = cx + r2 * math.cos(math.radians(ang))
        y2 = cy + r2 * math.sin(math.radians(ang))
        b.line([(x1, y1), (x2, y2)], fill=(30, 30, 34), width=3)


def illu_storm(b):
    w, h = b.x1 - b.x0, b.y1 - b.y0
    b.ell(b.x0 + 30, b.y0 + 10, b.x0 + 110, b.y0 + 54, fill=(70, 78, 92))
    b.ell(b.x0 + 80, b.y0 + 6, b.x0 + 170, b.y0 + 56, fill=(88, 96, 110))
    b.ell(b.x0 + 140, b.y0 + 14, b.x0 + 210, b.y0 + 56, fill=(70, 78, 92))
    for i, x in enumerate(range(b.x0 + 40, b.x1 - 30, 26)):
        b.line([(x, b.y0 + 66), (x - 8, b.y0 + 88)], fill=(70, 110, 160), width=3)
    b.poly([(b.x0 + w - 60, b.y0 + 66), (b.x0 + w - 34, b.y0 + 66),
            (b.x0 + w - 56, b.y0 + 96), (b.x0 + w - 40, b.y0 + 96),
            (b.x0 + w - 66, b.y0 + h - 12), (b.x0 + w - 46, b.y0 + h - 12)],
           fill=(220, 170, 30))
    b.rect(b.x0 + 24, b.y0 + h - 34, b.x0 + 84, b.y0 + h - 12, fill=(120, 60, 50))
    b.poly([(b.x0 + 18, b.y0 + h - 34), (b.x0 + 54, b.y0 + h - 52),
            (b.x0 + 90, b.y0 + h - 34)], fill=(140, 40, 40))


def illu_chart(b):
    w, h = b.x1 - b.x0, b.y1 - b.y0
    b.line([(b.x0 + 16, b.y0 + h - 16), (b.x1 - 12, b.y0 + h - 16)],
           fill=(90, 90, 90), width=2)
    b.line([(b.x0 + 16, b.y0 + 12), (b.x0 + 16, b.y0 + h - 16)],
           fill=(90, 90, 90), width=2)
    fx = lambda f: b.x0 + int(w * f)
    fy = lambda f: b.y0 + int(h * f)
    pts = [(fx(0.14), fy(0.62)), (fx(0.38), fy(0.42)),
           (fx(0.58), fy(0.52)), (fx(0.78), fy(0.24)),
           (fx(0.92), fy(0.18))]
    b.line(pts, fill=(30, 107, 52), width=4)
    b.poly([(fx(0.92), fy(0.18)), (fx(0.84), fy(0.26)),
            (fx(0.92), fy(0.34))], fill=(30, 107, 52))
    b.centre_text(b.y0 + h - 30, "+3.7%", F_SANS_B(13), fill=(30, 107, 52))


def illu_candles(b):
    w, h = b.x1 - b.x0, b.y1 - b.y0
    bars = [(20, 34, 16, (30, 107, 52)), (52, 22, 22, (158, 27, 27)),
            (84, 34, 12, (30, 107, 52)), (116, 14, 26, (30, 107, 52))]
    for dx, top, bh, col in bars:
        x = b.x0 + dx
        b.line([(x + 7, b.y0 + top - 6), (x + 7, b.y0 + top + bh + 6)],
               fill=(90, 90, 90), width=2)
        b.rect(x, b.y0 + top, x + 14, b.y0 + top + bh, fill=col)


def illu_stars(b):
    import math
    w, h = b.x1 - b.x0, b.y1 - b.y0
    cx, cy = b.x0 + w / 2, b.y0 + h / 2 - 4
    r = min(34, h // 2 - 12)
    for i in range(12):
        a = math.radians(i * 30 - 90)
        x = cx + r * math.cos(a)
        y = cy + r * math.sin(a)
        s = 5
        b.poly([(x, y - s), (x + 2, y - 1), (x + s, y), (x + 2, y + 2),
                (x + 3, y + s), (x, y + 3), (x - 3, y + s), (x - 2, y + 2),
                (x - s, y), (x - 2, y - 1)], fill=(220, 180, 40))
    b.line([(cx - 40, cy + 18), (cx + 40, cy - 18)], fill=(158, 27, 27), width=3)


def illu_drones(b):
    w, h = b.x1 - b.x0, b.y1 - b.y0
    for (dx, dy, s) in [(30, 12, 10), (90, 26, 8), (140, 12, 9)]:
        x, y = b.x0 + dx, b.y0 + dy
        b.line([(x - s, y), (x + s, y)], fill=(40, 40, 44), width=3)
        b.line([(x, y - s), (x, y + s)], fill=(40, 40, 44), width=3)
        b.ell(x - 4, y - 4, x + 4, y + 4, fill=(40, 40, 44))
    b.poly([(b.x0 + w - 46, b.y0 + h - 40), (b.x0 + w - 30, b.y0 + h - 46),
            (b.x0 + w - 38, b.y0 + h - 26), (b.x0 + w - 22, b.y0 + h - 30),
            (b.x0 + w - 34, b.y0 + h - 12)], fill=(230, 120, 30))
    b.centre_text(b.y0 + h - 28, "155", F_SANS_B(15), fill=(25, 23, 19))


def illu_skyline(b):
    w, h = b.x1 - b.x0, b.y1 - b.y0
    base = b.y0 + h - 14
    b.ell(b.x0 + w - 52, b.y0 + 10, b.x0 + w - 22, b.y0 + 40, fill=(220, 170, 60))
    maxh = h - 18
    heights = [int(x * maxh / 74) for x in (44, 66, 52, 74, 58)]
    x = b.x0 + 16
    tops = []
    for ht in heights:
        top = base - ht
        tops.append(top)
        b.rect(x, top, x + 26, base, fill=(90, 84, 74))
        x += 32
    b.line([(b.x0 + 30, tops[0] + 2), (b.x0 + 44, tops[0] - 8)],
           fill=(120, 120, 120), width=3)
    b.line([(b.x0 + 94, tops[2] + 2), (b.x0 + 108, tops[2] - 8)],
           fill=(120, 120, 120), width=3)


def illu_field(b):
    w, h = b.x1 - b.x0, b.y1 - b.y0
    b.rect(b.x0 + 8, b.y0 + 8, b.x1 - 8, b.y1 - 8, fill=(46, 130, 62))
    for i in range(1, 6):
        x = b.x0 + 8 + i * (w - 16) // 6
        b.line([(x, b.y0 + 8), (x, b.y1 - 8)], fill=(255, 255, 255), width=2)
    b.ell(b.x0 + w // 2 - 26, b.y0 + h // 2 - 12, b.x0 + w // 2 + 26,
          b.y0 + h // 2 + 12, fill=(120, 72, 32))
    b.line([(b.x0 + w // 2 - 12, b.y0 + h // 2),
            (b.x0 + w // 2 + 12, b.y0 + h // 2)], fill=(255, 255, 255), width=2)


def illu_radar(b):
    w, h = b.x1 - b.x0, b.y1 - b.y0
    cx, cy = b.x0 + w // 2, b.y0 + h - 24
    for r in (8, 15, 22):
        b.ell(cx - r, cy - r, cx + r, cy + r, outline=(40, 110, 90), width=2)
    b.line([(cx, cy), (cx + 28, cy - 20)], fill=(158, 27, 27), width=3)
    b.ell(b.x0 + w - 46, b.y0 + 12, b.x0 + w - 30, b.y0 + 28, fill=(40, 40, 44))
    b.line([(b.x0 + w - 52, b.y0 + 20), (b.x0 + w - 24, b.y0 + 20)],
           fill=(40, 40, 44), width=2)


def illu_refinery(b):
    w, h = b.x1 - b.x0, b.y1 - b.y0
    base = b.y0 + h - 12
    b.rect(b.x0 + 20, base - 26, b.x0 + 44, base, fill=(90, 90, 96))
    b.rect(b.x0 + 56, base - 32, b.x0 + 88, base, fill=(110, 110, 116))
    b.rect(b.x0 + 100, base - 22, b.x0 + 150, base, fill=(90, 90, 96))
    b.poly([(b.x0 + 150, base), (b.x0 + 156, base - 34),
            (b.x0 + 162, base)], fill=(70, 70, 76))
    b.poly([(b.x0 + 60, base - 32), (b.x0 + 70, base - 44),
            (b.x0 + 80, base - 32)], fill=(230, 120, 30))
    b.poly([(b.x0 + 146, base - 34), (b.x0 + 156, base - 40),
            (b.x0 + 166, base - 34)], fill=(230, 120, 30))


def illu_cloud(b):
    w, h = b.x1 - b.x0, b.y1 - b.y0
    top = b.y0 + 8
    mid = b.y0 + int(h * 0.55)
    b.ell(b.x0 + 26, top + 6, b.x0 + 90, mid, fill=(120, 140, 170))
    b.ell(b.x0 + 66, top, b.x0 + 140, mid + 4, fill=(140, 158, 186))
    b.ell(b.x0 + 110, top + 10, b.x0 + 164, mid, fill=(120, 140, 170))
    b.rect(b.x0 + 26, mid - 8, b.x0 + 164, mid + 2, fill=(120, 140, 170))
    b.rect(b.x0 + w // 2 - 12, b.y0 + h - 26, b.x0 + w // 2 + 12,
           b.y0 + h - 12, fill=(158, 27, 27))
    b.ell(b.x0 + w // 2 - 7, b.y0 + h - 36, b.x0 + w // 2 + 7,
          b.y0 + h - 24, fill=(158, 27, 27))


def illu_pact(b):
    w, h = b.x1 - b.x0, b.y1 - b.y0
    cols = [(158, 27, 27), (30, 107, 52), (29, 78, 137)]
    fnt = F_SANS_B(20)
    for i, col in enumerate(cols):
        cx = b.x0 + 44 + i * 52
        b.ell(cx - 22, b.y0 + 12, cx + 22, b.y0 + 56, fill=col)
        letter = ["T", "S", "P"][i]
        tw = fnt.getlength(letter)
        b.text(cx - tw / 2, b.y0 + 20, letter, fnt, fill=(255, 253, 246))


ILLU = {"ballot": illu_ballot, "tanker": illu_tanker, "storm": illu_storm,
        "chart": illu_chart, "candles": illu_candles, "stars": illu_stars,
        "drones": illu_drones, "skyline": illu_skyline, "field": illu_field,
        "radar": illu_radar, "refinery": illu_refinery, "cloud": illu_cloud,
        "pact": illu_pact}


def draw_illu(d, kind, x0, y0, x1, y1):
    d.rectangle([x0, y0, x1, y1], fill=ILLU_BG[kind], outline=RULE)
    ILLU[kind](Box(d, x0, y0, x1, y1))


def tag_line(d, x, y, tag, src, fnt, max_w):
    col = TAGC[tag]
    total = fnt.getlength("● " + tag + "  — " + src)
    assert total <= max_w, f"tag line too wide: {tag} — {src} ({total:.0f}>{max_w})"
    d.text((x, y), "●", font=fnt, fill=col)
    d.text((x + 13, y), tag, font=fnt, fill=col)
    tw = fnt.getlength("● " + tag + "  ")
    d.text((x + tw, y), "— " + src, font=fnt, fill=MUTED)


def wrap_first(text, fnt, first_w, rest_w):
    """Wrap with a narrower first line (room for a bold time prefix)."""
    lines, cur, width = [], "", first_w
    for word in text.split(" "):
        trial = word if not cur else cur + " " + word
        if fnt.getlength(trial) <= width:
            cur = trial
        else:
            lines.append(cur)
            cur, width = word, rest_w
    if cur:
        lines.append(cur)
    return lines


def draw_block(d, x, y, lines, fnt, leading, fill=INK):
    for i, ln in enumerate(lines):
        d.text((x, y + i * leading), ln, font=fnt, fill=fill)
    return y + len(lines) * leading


def draw_lead(d, s, x, y):
    d.rectangle([x, y, x + 320, y + 276], fill=CARD, outline=RULE)
    draw_illu(d, s["kind"], x + 8, y + 8, x + 312, y + 136)
    hl = fit_text(s["h"], F_SERIF_B(19), 296, 2, "lead " + s["id"],
                  sentence=False)
    hl_bottom = draw_block(d, x + 12, y + 140, hl, F_SERIF_B(19), 23)
    assert y + 190 - hl_bottom >= 4, "lead headline too close to body"
    body = fit_text(s["b"], F_SANS(12.5), 296, 4, "lead body " + s["id"])
    body_bottom = draw_block(d, x + 12, y + 190, body, F_SANS(12.5), 16)
    assert y + 258 - body_bottom >= 4, "lead body too close to tag line"
    tag_line(d, x + 12, y + 258, s["tag"], s["src"], F_SANS_B(10.5), 296)


def draw_card(d, s, x, y):
    d.rectangle([x, y, x + 188, y + 168], fill=CARD, outline=RULE)
    draw_illu(d, s["kind"], x + 6, y + 6, x + 182, y + 64)
    hl = fit_text(s["h"], F_SANS_B(12.5), 172, 2, "card " + s["id"],
                  sentence=False)
    hl_bottom = draw_block(d, x + 8, y + 68, hl, F_SANS_B(12.5), 15)
    assert y + 102 - hl_bottom >= 4, "card headline too close to body"
    body = fit_text(s["b"], F_SANS(11), 172, 3, "card body " + s["id"])
    body_bottom = draw_block(d, x + 8, y + 102, body, F_SANS(11), 13.5)
    assert y + 148 - body_bottom >= 4, "card body too close to tag line"
    tag_line(d, x + 8, y + 148, s["tag"], s["src"], F_SANS_B(9.5), 172)


def draw_also(d, a, x, y):
    fnt = F_SANS(10.5)
    lines = wrap(a["h"] + " · " + a["tag"], fnt, 188)
    assert len(lines) <= 2, f"also too long: {a['h']}"
    assert "..." not in a["h"]
    for i, ln in enumerate(lines):
        yy = y + i * 12.5
        if ln == a["tag"]:
            d.text((x, yy), ln, font=F_SANS_B(10.5), fill=TAGC[a["tag"]])
        elif ln.endswith(" · " + a["tag"]):
            head, _, _ = ln.rpartition(" · ")
            d.text((x, yy), head + " · ", font=fnt, fill=INK)
            d.text((x + fnt.getlength(head + " · "), yy), a["tag"],
                   font=F_SANS_B(10.5), fill=TAGC[a["tag"]])
        else:
            d.text((x, yy), ln, font=fnt, fill=INK)


def render(data):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    # Masthead
    title = "THE WORLD IN ONE DAY"
    tf = F_SERIF_B(44)
    d.text(((W - tf.getlength(title)) / 2, 16), title, font=tf, fill=INK)
    sub = "FRIDAY 27 NOVEMBER 2026  ·  FULL-DAY EDITION  ·  CUT-OFF 23:59 UTC"
    sf = F_SANS(15)
    d.text(((W - sf.getlength(sub)) / 2, 66), sub, font=sf, fill=MUTED)
    d.line([(MARGIN, 90), (W - MARGIN, 90)], fill=ACCENT, width=3)
    d.line([(MARGIN, 94), (W - MARGIN, 94)], fill=RULE, width=1)
    # Numbers strip
    nf = F_SANS_B(12.5)
    nums = "  ·  ".join(data["numbers"])
    assert nf.getlength(nums) <= CW, "numbers strip too wide"
    d.text(((W - nf.getlength(nums)) / 2, 100), nums, font=nf, fill=INK)
    d.line([(MARGIN, 120), (W - MARGIN, 120)], fill=RULE, width=1)
    # The day in UTC
    d.text((MARGIN, 126), "THE DAY IN UTC", font=F_SANS_B(11), fill=ACCENT)
    d.rectangle([MARGIN, 124, W - MARGIN, 200], outline=RULE)
    uf, ub = F_SANS(10.5), F_SANS_B(10.5)
    for i, ev in enumerate(data["utc"]):
        col, row = i % 4, i // 4
        cx = MARGIN + 8 + col * 244
        cy = 144 + row * 28
        tw = ub.getlength(ev["t"] + "  ")
        lines = wrap_first(ev["x"], uf, 236 - tw, 236)
        assert len(lines) <= 2, f"utc item too long: {ev}"
        d.text((cx, cy), ev["t"], font=ub, fill=ACCENT)
        draw_block(d, cx + tw, cy, lines[:1], uf, 12.5)
        if len(lines) > 1:
            d.text((cx, cy + 12.5), lines[1], font=uf, fill=INK)
    # Leads
    for i, s in enumerate(data["leads"]):
        draw_lead(d, s, MARGIN + i * 332, 206)
    # Small cards
    for i, s in enumerate(data["cards"]):
        col, row = i % 5, i // 5
        draw_card(d, s, MARGIN + col * 199, 490 + row * 176)
    # Also on
    d.text((MARGIN, 842), "ALSO ON", font=F_SANS_B(13), fill=ACCENT)
    d.line([(MARGIN + 78, 850), (W - MARGIN, 850)], fill=RULE, width=1)
    for i, a in enumerate(data["also"]):
        col, row = i % 5, i // 5
        draw_also(d, a, MARGIN + col * 199, 862 + row * 25)
    # Footer
    meta = data["meta"]
    dc = (f"DATE CHECK — {meta['date']} · Cut-off {meta['cutoff']} · "
          f"38 stories: 33 CONFIRMED · 2 OFFICIAL · 3 REPORTED · 0 FORECAST")
    df = F_SANS_B(10.5)
    d.text(((W - df.getlength(dc)) / 2, 994), dc, font=df, fill=INK)
    srcs = ("Sources: Reuters, AP, CNN, Ukrinform, Xinhua, UN OCHA, "
            "US State Dept, CENTCOM, Electoral Commission, Basarnas — "
            "full list in stories.json")
    sf2 = F_SANS(9)
    d.text(((W - sf2.getlength(srcs)) / 2, 1008), srcs, font=sf2, fill=MUTED)
    return img


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "entry.png"
    data = json.loads((HERE / "stories.json").read_text(encoding="utf-8"))
    n = len(data["leads"]) + len(data["cards"]) + len(data["also"])
    assert n == 38 == data["meta"]["stories"], f"story count {n}"
    assert len(data["utc"]) == 8 and len(data["numbers"]) == 6
    counts = {"CONFIRMED": 0, "OFFICIAL": 0, "REPORTED": 0}
    for s in data["leads"] + data["cards"] + data["also"]:
        assert s["tag"] in counts, f"bad tag {s['tag']}"
        counts[s["tag"]] += 1
    assert counts == data["meta"]["tags"], f"tag counts {counts}"
    img = render(data)
    img.save(out, format="PNG")
    print(f"wrote {out} {out.stat().st_size} bytes")


if __name__ == "__main__":
    main()
