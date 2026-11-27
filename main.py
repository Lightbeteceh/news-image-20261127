#!/usr/bin/env python3
"""Render the 27 November 2026 world-news front page (1024x1024, deterministic).

Reads stories.json next to this file and draws a cream newspaper front page
with Pillow: masthead, date-check strip, UTC timeline, numbers strip, three
illustrated lead cards, ten small cards, an ALSO ON list and a footer.

No network, no clock, no randomness: two runs write byte-identical PNGs.
Usage: python3 main.py [output.png]
  (or set MAKEFUN_OUTPUT_DIR to write entry.png there, as the grader does)
"""

import json
import math
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W = 1024
H = 1024
CREAM = (246, 239, 221)
PAPER = (250, 244, 230)
INK = (26, 23, 18)
MUTED = (107, 98, 82)
RED = (164, 31, 31)
NAVY = (31, 58, 95)
GOLD = (201, 162, 39)
GREEN = (30, 107, 52)
BLUE = (29, 78, 137)
STEEL = (58, 98, 140)
BRICK = (178, 74, 52)
HAIR = (190, 178, 152)

FONTS = os.path.join(HERE, "fonts")


def font(name, size):
    path = os.path.join(FONTS, name)
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


SERIF_B = "DejaVuSerif-Bold.ttf"
SERIF = "DejaVuSerif.ttf"
SANS_B = "DejaVuSans-Bold.ttf"
SANS = "DejaVuSans.ttf"


def wrap(draw, text, fnt, width):
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=fnt) <= width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def split_sentences(text):
    parts = re.split(r"(?<=\.)\s+", text.strip())
    return [p for p in parts if p]


def fit_body(draw, text, fnt, width, max_lines):
    """Keep whole sentences only; never cut mid-word or mid-sentence."""
    sents = split_sentences(text)
    chosen = []
    for sent in sents:
        cand = chosen + [sent]
        if len(wrap(draw, " ".join(cand), fnt, width)) <= max_lines:
            chosen = cand
        else:
            break
    if not chosen:
        words = sents[0].split()
        cur = ""
        for word in words:
            trial = (cur + " " + word).strip()
            if len(wrap(draw, trial + ".", fnt, width)) <= max_lines:
                cur = trial
            else:
                break
        chosen = [(cur + ".").strip()]
    return wrap(draw, " ".join(chosen), fnt, width)


def fit_headline(draw, text, fnt_sizes, width, max_lines=2):
    for size in fnt_sizes:
        fnt = font(SERIF_B, size)
        lines = wrap(draw, text, fnt, width)
        if len(lines) <= max_lines:
            return fnt, lines
    fnt = font(SERIF_B, fnt_sizes[-1])
    return fnt, wrap(draw, text, fnt, width)[:max_lines]


def tag_color(tag):
    return {"CONFIRMED": GREEN, "OFFICIAL": BLUE, "REPORTED": RED}.get(tag, INK)


def draw_center(draw, cx, y, text, fnt, fill=INK):
    w = draw.textlength(text, font=fnt)
    draw.text((cx - w / 2, y), text, font=fnt, fill=fill)
    return w


def draw_star(draw, cx, cy, r, fill):
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rad = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    draw.polygon(pts, fill=fill)


def art_hemicycle(draw, box):
    """Two blocks of 65 dots: the 65-65 parliament deadlock."""
    x0, y0, x1, y1 = box
    pad = 8
    dot, gap = 6, 3
    cols, rows = 13, 5
    bw = cols * (dot + gap) - gap
    bh = rows * (dot + gap) - gap
    total = bw * 2 + 34
    sx = x0 + (x1 - x0 - total) / 2
    sy = y0 + pad
    for block, color in ((0, STEEL), (1, BRICK)):
        bx = sx + block * (bw + 34)
        for r in range(rows):
            for c in range(cols):
                draw.rectangle(
                    [bx + c * (dot + gap), sy + r * (dot + gap),
                     bx + c * (dot + gap) + dot, sy + r * (dot + gap) + dot],
                    fill=color)
    draw.line([sx + bw + 17, sy - 2, sx + bw + 17, sy + bh + 2], fill=GOLD, width=3)
    lab = font(SANS_B, 12)
    draw_center(draw, sx + bw / 2, sy + bh + 4, "65", lab, STEEL)
    draw_center(draw, sx + bw + 34 + bw / 2, sy + bh + 4, "65", lab, BRICK)
    draw_center(draw, x0 + (x1 - x0) / 2, y1 - 15,
                "NO MAJORITY — OPPORTUNITY HOLDS BALANCE",
                font(SANS_B, 9), MUTED)


def art_stars(draw, box):
    """Twelve gold stars on a navy disc, crossed by a NO DEAL ribbon."""
    x0, y0, x1, y1 = box
    cx = x0 + (x1 - x0) / 2 - 30
    cy = y0 + (y1 - y0) / 2 - 2
    r = 34
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=NAVY)
    for i in range(12):
        ang = -math.pi / 2 + i * math.pi / 6
        draw_star(draw, cx + (r - 10) * math.cos(ang),
                  cy + (r - 10) * math.sin(ang), 5, GOLD)
    rx0 = x0 + (x1 - x0) / 2 + 12
    draw.rectangle([rx0, y0 + 10, x1 - 8, y1 - 8], fill=RED)
    txt = font(SANS_B, 15)
    draw.text((rx0 + 10, y0 + 14), "NO", font=txt, fill=(255, 255, 255))
    draw.text((rx0 + 10, y0 + 32), "DEAL", font=txt, fill=(255, 255, 255))
    small = font(SANS, 9)
    draw.text((rx0 + 10, y0 + 52), "€1.58tn budget", font=small, fill=(255, 255, 255))
    draw.text((rx0 + 10, y0 + 63), "€45bn loan", font=small, fill=(255, 255, 255))


def art_storm(draw, box):
    """Storm cloud, rain, lightning and a wind-blown parade balloon."""
    x0, y0, x1, y1 = box
    pad = 8
    cx0, cy0 = x0 + pad + 52, y0 + pad + 26
    cloud = (52, 62, 78)
    for dx, dy, rx, ry in ((-34, 4, 30, 20), (-8, -8, 34, 24), (20, 2, 30, 20)):
        draw.ellipse([cx0 + dx - rx, cy0 + dy - ry, cx0 + dx + rx, cy0 + dy + ry],
                     fill=cloud)
    draw.rectangle([cx0 - 62, cy0 + 8, cx0 + 58, cy0 + 22], fill=cloud)
    rain = (96, 116, 140)
    for i in range(9):
        rx = x0 + pad + 6 + i * 13
        ry = y0 + pad + 52
        draw.line([rx, ry, rx - 5, ry + 12], fill=rain, width=2)
    bolt = [(x0 + pad + 128, y0 + pad + 44), (x0 + pad + 118, y0 + pad + 62),
            (x0 + pad + 128, y0 + pad + 62), (x0 + pad + 116, y0 + pad + 84)]
    draw.line(bolt, fill=GOLD, width=4, joint="curve")
    bx, by = x1 - pad - 58, y0 + pad + 30
    draw.ellipse([bx - 30, by - 20, bx + 30, by + 20], fill=BRICK)
    draw.ellipse([bx - 30, by - 20, bx + 30, by + 20], outline=(255, 255, 255), width=2)
    draw.line([bx - 30, by, bx + 30, by], fill=(255, 255, 255), width=2)
    draw.line([bx, by + 20, bx - 8, by + 34], fill=INK, width=2)
    for i, wy in enumerate((y0 + pad + 18, y0 + pad + 30, y0 + pad + 42)):
        draw.line([x1 - pad - 96, wy, x1 - pad - 70, wy], fill=MUTED, width=2)


ART = {"hemicycle": art_hemicycle, "stars": art_stars, "storm": art_storm}


def main():
    with open(os.path.join(HERE, "stories.json"), encoding="utf-8") as fh:
        data = json.load(fh)
    leads = data["leads"]
    small = data["small"]
    also = data["also"]
    numbers = data["numbers"]

    tags = {}
    regions = {}
    for story in leads + small + also:
        tags[story["tag"]] = tags.get(story["tag"], 0) + 1
        regions[story["region"]] = regions.get(story["region"], 0) + 1

    img = Image.new("RGB", (W, H), CREAM)
    draw = ImageDraw.Draw(img)
    mx = 26
    cw = W - 2 * mx

    # ---- Masthead ----
    y = 14
    title = font(SERIF_B, 54)
    draw_center(draw, W / 2, y, "THE WORLD IN ONE DAY", title)
    y += 68
    dl = font(SANS_B, 13)
    left = data["date"].upper()
    draw.text((mx, y), left, font=dl, fill=INK)
    mid = data["edition"] + "  ·  NEWS TO 02:00 UTC"
    draw_center(draw, W / 2, y, mid, dl, RED)
    right = "%d STORIES" % data["story_count"]
    rw = draw.textlength(right, font=dl)
    draw.text((W - mx - rw, y), right, font=dl, fill=INK)
    y += 22
    draw.line([mx, y, W - mx, y], fill=INK, width=3)
    y += 3
    draw.line([mx, y, W - mx, y], fill=INK, width=1)
    y += 8

    # ---- Date-check strip ----
    chk = font(SANS_B, 11)
    tag_bits = "  ·  ".join("%s %d" % (t, n) for t, n in
                            [("CONFIRMED", tags.get("CONFIRMED", 0)),
                             ("OFFICIAL", tags.get("OFFICIAL", 0)),
                             ("REPORTED", tags.get("REPORTED", 0))])
    region_bits = "  ·  ".join("%s %d" % (r.upper(), n) for r, n in
                               sorted(regions.items(), key=lambda kv: -kv[1]))
    line1 = "DATE CHECK: FRIDAY 27 NOVEMBER 2026  —  EVERY STORY DATED TO THE 27 NOV NEWS CYCLE"
    draw.text((mx, y), line1, font=chk, fill=INK)
    y += 16
    line2 = "VERIFIED: " + tag_bits + "     WHERE IT HAPPENED: " + region_bits
    draw.text((mx, y), line2, font=font(SANS, 10), fill=MUTED)
    y += 20
    draw.line([mx, y, W - mx, y], fill=HAIR, width=1)
    y += 7

    # ---- UTC timeline: 8 cells in one row ----
    draw.text((mx, y), "THE DAY IN UTC", font=font(SANS_B, 11), fill=RED)
    y += 17
    cell_w = cw / 8
    time_f = font(SANS_B, 10)
    txt_f = font(SANS, 9)
    top = y
    for i, ev in enumerate(data["utc"]):
        cx = mx + i * cell_w
        draw.text((cx + 2, y), ev["time"], font=time_f, fill=RED)
        lines = wrap(draw, ev["text"], txt_f, cell_w - 8)
        ly = y + 14
        for ln in lines[:2]:
            draw.text((cx + 2, ly), ln, font=txt_f, fill=INK)
            ly += 11
        if i:
            draw.line([cx, top - 2, cx, top + 40], fill=HAIR, width=1)
    y = top + 40
    draw.line([mx, y, W - mx, y], fill=HAIR, width=1)
    y += 7

    # ---- Numbers strip ----
    draw.text((mx, y), "THE DAY IN NUMBERS", font=font(SANS_B, 11), fill=RED)
    note = data["numbers_note"]
    nw = draw.textlength(note, font=font(SANS, 9))
    draw.text((W - mx - nw, y + 1), note, font=font(SANS, 9), fill=MUTED)
    y += 18
    ncell = cw / 6
    for i, num in enumerate(numbers):
        cx = mx + i * ncell
        draw.text((cx + 2, y), num["label"], font=font(SANS_B, 9), fill=MUTED)
        vfont = font(SANS_B, 16)
        draw.text((cx + 2, y + 12), num["value"], font=vfont, fill=INK)
        vw = draw.textlength(num["value"], font=vfont)
        draw.text((cx + 6 + vw, y + 16), num["delta"],
                  font=font(SANS, 9), fill=GREEN if num["delta"].startswith("+")
                  else RED if num["delta"].startswith("-") else MUTED)
        if i:
            draw.line([cx, y - 2, cx, y + 32], fill=HAIR, width=1)
    y += 36
    draw.line([mx, y, W - mx, y], fill=INK, width=2)
    y += 8

    # ---- Lead cards (3) ----
    gap = 8
    lw = (cw - 2 * gap) / 3
    lead_h = 252
    lead_top = y
    for i, lead in enumerate(leads):
        x0 = mx + i * (lw + gap)
        x1 = x0 + lw
        draw.rectangle([x0, y, x1, y + lead_h], outline=INK, width=1)
        ix = x0 + 10
        iw = lw - 20
        cy = y + 8
        draw.text((ix, cy), lead["kicker"], font=font(SANS_B, 10), fill=RED)
        cy += 15
        hfnt, hlines = fit_headline(draw, lead["headline"], [19, 18, 17], iw)
        for ln in hlines:
            draw.text((ix, cy), ln, font=hfnt, fill=INK)
            cy += 23
        art_y0 = cy + 2
        art_y1 = art_y0 + 88
        draw.rectangle([ix, art_y0, ix + iw, art_y1], outline=HAIR, width=1)
        ART[lead["art"]](draw, (ix, art_y0, ix + iw, art_y1))
        by = art_y1 + 8
        blines = fit_body(draw, lead["body"], font(SANS, 12), iw, 4)
        for ln in blines:
            draw.text((ix, by), ln, font=font(SANS, 12), fill=INK)
            by += 14
        foot = "%s  ·  %s" % (lead["source"].upper(), lead["tag"])
        draw.text((ix, y + lead_h - 18), foot, font=font(SANS_B, 9),
                  fill=tag_color(lead["tag"]))
    y = lead_top + lead_h + 8

    # ---- Small cards (5 x 2) ----
    sgap = 8
    sw = (cw - 4 * sgap) / 5
    sh = 122
    small_top = y
    for idx, story in enumerate(small):
        r, c = divmod(idx, 5)
        x0 = mx + c * (sw + sgap)
        y0 = small_top + r * (sh + sgap)
        draw.rectangle([x0, y0, x0 + sw, y0 + sh], outline=INK, width=1)
        ix = x0 + 8
        iw = sw - 16
        cy = y0 + 7
        hfnt, hlines = fit_headline(draw, story["headline"], [12, 11], iw)
        lh = 14 if hfnt.size == 12 else 13
        for ln in hlines:
            draw.text((ix, cy), ln, font=hfnt, fill=INK)
            cy += lh
        cy += 2
        blines = fit_body(draw, story["body"], font(SANS, 10), iw, 3)
        for ln in blines:
            draw.text((ix, cy), ln, font=font(SANS, 10), fill=INK)
            cy += 12
        foot = "%s · %s" % (story["source"].upper(), story["tag"])
        draw.text((ix, y0 + sh - 15), foot, font=font(SANS_B, 8),
                  fill=tag_color(story["tag"]))
    y = small_top + 2 * sh + sgap + 8

    # ---- Also on ----
    draw.text((mx, y), "ALSO ON — 25 MORE STORIES", font=font(SANS_B, 11), fill=RED)
    y += 17
    col_w = (cw - 24) / 2
    af = font(SANS, 10)
    rows = (len(also) + 1) // 2
    for idx, story in enumerate(also):
        col, row = divmod(idx, rows)
        ax = mx + col * (col_w + 24)
        ay = y + row * 12
        dot = "● " if story["tag"] == "CONFIRMED" else "◆ " if story["tag"] == "OFFICIAL" else "○ "
        text = dot + story["headline"]
        while draw.textlength(text, font=af) > col_w and " " in text:
            text = text.rsplit(" ", 1)[0]
        draw.text((ax, ay), text, font=af, fill=INK)
    y += rows * 12 + 8
    draw.line([mx, y, W - mx, y], fill=INK, width=1)
    y += 6
    foot = ("Tags: CONFIRMED two or more sources · OFFICIAL an official statement · "
            "REPORTED one source, developing.  Prep edition — final re-checks every figure.")
    draw.text((mx, y), foot, font=font(SANS, 9), fill=MUTED)
    y += 13
    draw.text((mx, y), "Rendered by main.py — deterministic, no network.",
              font=font(SANS, 9), fill=MUTED)

    if y > H - 8:
        raise SystemExit("layout overflow: content ends at y=%d" % y)

    out = sys.argv[1] if len(sys.argv) > 1 else None
    if not out:
        od = os.environ.get("MAKEFUN_OUTPUT_DIR")
        out = os.path.join(od, "entry.png") if od else os.path.join(HERE, "entry.png")
    img.save(out, format="PNG")
    print("wrote %s (%d bytes)" % (out, os.path.getsize(out)))


if __name__ == "__main__":
    main()
