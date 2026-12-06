#!/usr/bin/env python3
"""Cutest Cat Photo Contest — make.fun entry.

Draws an original flat illustration of a cute orange tabby kitten
("Mochi") waving hello in a sunbeam, and writes it to /output/entry.png.

Pure Python standard library ONLY: no Pillow, no third-party packages,
no network, no input files, no randomness. A small span-fill rasterizer
draws at 2x and downsamples for smooth edges, and a hand-written PNG
encoder writes the file. Fully deterministic: two runs write identical
bytes. Gate: PNG, 1024x1024, at most 1 MiB.
"""

import math
import os
import struct
import zlib

OUT = "/output/entry.png"
SIZE = 1024          # final size
SS = 2               # supersample factor
W = SIZE * SS        # working canvas 2048

# ---- palette -------------------------------------------------------------
CREAM_TOP = (255, 246, 232)
CREAM_BOT = (255, 227, 194)
SUN_RAY = (255, 236, 180)
SKY = (178, 222, 245)
SUN = (255, 244, 170)
RUG = (232, 178, 138)
RUG_EDGE = (214, 154, 110)
RUG_INNER = (240, 196, 158)
FUR = (245, 166, 84)        # orange tabby
FUR_DARK = (224, 130, 48)    # stripes / shading
FUR_LIGHT = (255, 209, 150)  # belly / muzzle
CREAM_FUR = (255, 236, 205)
PINK = (255, 158, 178)
PINK_DEEP = (240, 120, 145)
BROWN = (94, 60, 38)         # outlines / text
EYE_BROWN = (122, 74, 32)
PUPIL = (30, 20, 14)
YARN = (226, 84, 96)
YARN_DARK = (180, 50, 62)
ORANGE = (255, 183, 77)      # butterfly wing
WHITE = (255, 255, 255)
WHISKER = (150, 110, 80)

# ---- canvas --------------------------------------------------------------
buf = bytearray(W * W * 3)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def hline(x0, x1, y, color, alpha=255):
    """One horizontal span of the canvas, clipped, optionally blended."""
    if y < 0 or y >= W:
        return
    if x0 > x1:
        x0, x1 = x1, x0
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x0 > x1:
        return
    i = (y * W + x0) * 3
    n = x1 - x0 + 1
    if alpha >= 255:
        buf[i:i + n * 3] = bytes(color) * n
    else:
        a = alpha / 255.0
        for x in range(x0, x1 + 1):
            j = (y * W + x) * 3
            buf[j] = int(buf[j] * (1 - a) + color[0] * a)
            buf[j + 1] = int(buf[j + 1] * (1 - a) + color[1] * a)
            buf[j + 2] = int(buf[j + 2] * (1 - a) + color[2] * a)


def rect(x0, y0, x1, y1, color, alpha=255):
    for y in range(max(0, y0), min(W, y1 + 1)):
        hline(x0, x1, y, color, alpha)


def ellipse(cx, cy, rx, ry, color, alpha=255):
    """Filled axis-aligned ellipse, scanline by scanline."""
    if rx <= 0 or ry <= 0:
        return
    for dy in range(-ry, ry + 1):
        t = 1.0 - (dy * dy) / float(ry * ry)
        if t < 0:
            continue
        dx = int(rx * math.sqrt(t))
        hline(cx - dx, cx + dx, cy + dy, color, alpha)


def circle(cx, cy, r, color, alpha=255):
    ellipse(cx, cy, r, r, color, alpha)


def polygon(pts, color, alpha=255):
    """Filled polygon, scanline fill with the half-open edge rule."""
    if not pts:
        return
    miny = max(0, min(y for _, y in pts))
    maxy = min(W - 1, max(y for _, y in pts))
    n = len(pts)
    for y in range(miny, maxy + 1):
        xs = []
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                t = (y - y0) / float(y1 - y0)
                xs.append(x0 + t * (x1 - x0))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            hline(int(xs[k]), int(xs[k + 1]), y, color, alpha)


def rrect(x0, y0, x1, y1, r, color, alpha=255):
    """Filled rounded rectangle."""
    rect(x0 + r, y0, x1 - r, y1, color, alpha)
    rect(x0, y0 + r, x1, y1 - r, color, alpha)
    circle(x0 + r, y0 + r, r, color, alpha)
    circle(x1 - r, y0 + r, r, color, alpha)
    circle(x0 + r, y1 - r, r, color, alpha)
    circle(x1 - r, y1 - r, r, color, alpha)


def thick_line(x0, y0, x1, y1, width, color, alpha=255):
    """A line drawn as a chain of filled discs (round caps)."""
    dist = math.hypot(x1 - x0, y1 - y0)
    steps = max(1, int(dist / max(1, width // 3)))
    r = width // 2
    for i in range(steps + 1):
        t = i / steps
        circle(int(round(x0 + (x1 - x0) * t)),
               int(round(y0 + (y1 - y0) * t)), r, color, alpha)


def polyline(pts, width, color, alpha=255):
    for i in range(len(pts) - 1):
        thick_line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                   width, color, alpha)


def arc(x0, y0, x1, y1, start, end, color, width, alpha=255):
    """Arc of the ellipse in box (x0,y0,x1,y1); angles in degrees, PIL-style
    (0 = east, increasing clockwise because y grows downwards)."""
    cx = (x0 + x1) / 2.0
    cy = (y0 + y1) / 2.0
    rx = (x1 - x0) / 2.0
    ry = (y1 - y0) / 2.0
    if end < start:
        end += 360
    pts = []
    a = start
    while a <= end:
        r = math.radians(a)
        pts.append((cx + rx * math.cos(r), cy + ry * math.sin(r)))
        a += 3
    r = math.radians(end)
    pts.append((cx + rx * math.cos(r), cy + ry * math.sin(r)))
    polyline(pts, width, color, alpha)


# ---- tiny 5x8 bitmap font (only the glyphs the caption needs) ------------
# Rows are top to bottom; x-height letters sit on rows 2-6 so the caption
# reads in proper mixed case, 'p' descends to row 7.
FONT = {
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001",
          "00000"),
    "o": ("00000", "00000", "01110", "10001", "10001", "10001", "01110",
          "00000"),
    "c": ("00000", "00000", "01110", "10001", "10000", "10000", "01110",
          "00000"),
    "h": ("10001", "10001", "10001", "11110", "10001", "10001", "10001",
          "00000"),
    "i": ("00100", "00000", "00000", "01100", "00100", "00100", "01110",
          "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000",
          "00000"),
    "s": ("00000", "00000", "01111", "10000", "01110", "00001", "11110",
          "00000"),
    "f": ("00111", "01000", "01000", "01110", "01000", "01000", "01000",
          "00000"),
    "r": ("00000", "00000", "00000", "10110", "11001", "10000", "10000",
          "00000"),
    "t": ("00100", "00100", "01110", "00100", "00100", "00100", "00110",
          "00000"),
    "u": ("00000", "00000", "10001", "10001", "10001", "10001", "01110",
          "00000"),
    "n": ("00000", "00000", "00000", "11010", "10101", "10001", "10001",
          "00000"),
    "b": ("10000", "10000", "11110", "10001", "10001", "10001", "11110",
          "00000"),
    "e": ("00000", "00000", "01110", "10001", "11110", "10000", "01110",
          "00000"),
    "a": ("00000", "00000", "01110", "00001", "01111", "10001", "01111",
          "00000"),
    "m": ("00000", "00000", "00000", "11010", "10101", "10101", "10101",
          "00000"),
    "p": ("00000", "00000", "11110", "10001", "10001", "11110", "10000",
          "10000"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000",
          "00000"),
}


def draw_text(text, cx, y_top, scale, color):
    """Draw text centred on cx, top edge at y_top, in the bitmap font."""
    adv = 6 * scale
    total = len(text) * adv - scale
    x = int(cx - total / 2)
    for ch in text:
        glyph = FONT.get(ch, FONT[" "])
        for row in range(8):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == "1":
                    rect(x + col * scale, y_top + row * scale,
                         x + (col + 1) * scale - 1,
                         y_top + (row + 1) * scale - 1, color)
        x += adv


def heart(cx, cy, s, fill):
    """Small heart centred at (cx, cy), size s."""
    ellipse(cx - s // 2, cy - s // 4, s // 2, int(s * 0.45), fill)
    ellipse(cx + s // 2, cy - s // 4, s // 2, int(s * 0.45), fill)
    polygon([(cx - s, cy), (cx + s, cy), (cx, cy + s)], fill)


def butterfly(cx, cy, s, wing, body):
    """Tiny butterfly, wings as two ellipses per side."""
    ellipse(cx - int(s * 0.57), cy - int(s * 0.3), int(s * 0.42),
            int(s * 0.4), wing)
    ellipse(cx + int(s * 0.57), cy - int(s * 0.3), int(s * 0.42),
            int(s * 0.4), wing)
    ellipse(cx - int(s * 0.45), cy + int(s * 0.3), int(s * 0.35),
            int(s * 0.25), wing)
    ellipse(cx + int(s * 0.45), cy + int(s * 0.3), int(s * 0.35),
            int(s * 0.25), wing)
    ellipse(cx, cy - int(s * 0.05), int(s * 0.12), int(s * 0.65), body)


def eye(cx, cy, rx, ry, look_dx=0, look_dy=-6):
    """One big round kitten eye with highlight."""
    ellipse(cx, cy, rx, ry, WHITE)
    ellipse(cx + look_dx, cy + look_dy, int(rx * 0.72), int(ry * 0.72),
            EYE_BROWN)
    ellipse(cx + look_dx, cy + look_dy, int(rx * 0.42), int(ry * 0.42),
            PUPIL)
    ellipse(cx - int(rx * 0.18) + look_dx, cy - int(ry * 0.34) + look_dy,
            int(rx * 0.16), int(ry * 0.16), WHITE)
    ellipse(cx + int(rx * 0.28) + look_dx, cy + int(ry * 0.38) + look_dy,
            int(rx * 0.1), int(ry * 0.1), WHITE)


def paw_beans(cx, cy, s, pad=PINK_DEEP):
    """Toe beans: one big pad + three small toes above it."""
    ellipse(cx, cy + int(s * 0.25), int(s * 0.42), int(s * 0.3), pad)
    for dx in (-0.42, 0, 0.42):
        ellipse(int(cx + dx * s), cy - int(s * 0.31), int(s * 0.2),
                int(s * 0.19), pad)


def draw_cat():
    # ---- background: warm vertical gradient ------------------------------
    for y in range(W):
        c = lerp(CREAM_TOP, CREAM_BOT, y / W)
        i = y * W * 3
        buf[i:i + W * 3] = bytes(c) * W

    # ---- sun rays from top-left ------------------------------------------
    for ang in range(0, 90, 12):
        a = math.radians(ang)
        x2 = int(1500 * math.cos(a))
        y2 = int(1500 * math.sin(a))
        polygon([(0, 0), (x2, y2), (x2 + 260, y2 + 60)], SUN_RAY, 26)

    # ---- faint polka dots -------------------------------------------------
    for (px, py, pr) in [(300, 420, 26), (1750, 330, 30), (1900, 900, 24),
                         (150, 1150, 28), (1850, 1500, 26), (320, 1750, 24),
                         (900, 220, 22), (1500, 1850, 28)]:
        ellipse(px, py, pr, pr, WHITE, 60)

    # ---- round window, top right -----------------------------------------
    wx, wy, wr = 1620, 430, 300
    ellipse(wx, wy, wr + 26, wr + 26, WHITE)
    ellipse(wx, wy, wr, wr, SKY)
    ellipse(wx - 135, wy - 140, 75, 75, SUN)          # sun in the window
    ellipse(wx - 45, wy + 25, 85, 85, WHITE)          # clouds
    ellipse(wx + 80, wy - 45, 110, 65, WHITE)
    ellipse(wx + 145, wy + 115, 85, 55, WHITE)
    thick_line(wx - wr, wy, wx + wr, wy, 22, WHITE)   # cross bars
    thick_line(wx, wy - wr, wx, wy + wr, 22, WHITE)

    # ---- rug --------------------------------------------------------------
    ellipse(1024, 1745, 694, 185, RUG_EDGE)
    ellipse(1024, 1745, 654, 160, RUG)
    ellipse(1024, 1745, 554, 110, RUG_INNER)

    # ---- tail: smooth bezier curve wrapping up the right side -----------
    p0, p1, p2 = (1290, 1560), (1720, 1540), (1645, 1080)
    pts = []
    for i in range(41):
        t = i / 40.0
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t ** 2 * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t ** 2 * p2[1]
        pts.append((x, y))
    polyline(pts, 172, FUR_DARK)
    polyline(pts, 140, FUR)
    # stripe bands across the tail, perpendicular to its tangent
    for t in (0.38, 0.62, 0.84):
        i = int(t * 40)
        x0, y0 = pts[max(0, i - 1)]
        x1, y1 = pts[min(40, i + 1)]
        dx, dy = x1 - x0, y1 - y0
        n = math.hypot(dx, dy) or 1
        px, py = -dy / n * 70, dx / n * 70
        cx, cy = pts[i]
        thick_line(int(cx - px), int(cy - py), int(cx + px), int(cy + py),
                   52, FUR_DARK)
    ellipse(p2[0], p2[1], 78, 78, FUR_LIGHT)           # tail tip

    # ---- body -------------------------------------------------------------
    ellipse(1025, 1380, 325, 300, FUR)
    ellipse(1025, 1455, 195, 225, CREAM_FUR)          # belly patch
    # ---- hind paws peeking out -------------------------------------------
    ellipse(785, 1630, 95, 70, FUR)
    ellipse(1265, 1630, 95, 70, FUR)
    ellipse(785, 1645, 55, 35, PINK)
    ellipse(1265, 1645, 55, 35, PINK)

    # ---- ears -------------------------------------------------------------
    polygon([(800, 830), (880, 560), (1060, 760)], FUR)
    polygon([(1250, 830), (1170, 560), (990, 760)], FUR)
    polygon([(845, 790), (895, 640), (1000, 735)], PINK)
    polygon([(1205, 790), (1155, 640), (1050, 735)], PINK)

    # ---- head -------------------------------------------------------------
    ellipse(1025, 905, 265, 265, FUR)
    # forehead stripes
    for dx in (-110, 0, 110):
        rrect(1025 + dx - 26, 690, 1025 + dx + 26, 800, 26, FUR_DARK)
    # cheek stripes
    arc(770, 900, 920, 1080, 300, 60, FUR_DARK, 26)
    arc(1130, 900, 1280, 1080, 120, 240, FUR_DARK, 26)

    # ---- muzzle + nose + mouth -------------------------------------------
    ellipse(1025, 1025, 95, 75, CREAM_FUR)
    polygon([(995, 975), (1055, 975), (1025, 1010)], PINK_DEEP)
    arc(975, 1005, 1025, 1055, 0, 180, BROWN, 10)
    arc(1025, 1005, 1075, 1055, 0, 180, BROWN, 10)

    # ---- eyes -------------------------------------------------------------
    eye(905, 880, 78, 92)
    eye(1145, 880, 78, 92)

    # ---- blush ------------------------------------------------------------
    ellipse(840, 1025, 40, 25, PINK, 140)
    ellipse(1210, 1025, 40, 25, PINK, 140)

    # ---- whiskers ---------------------------------------------------------
    for (x0, y0, x1, y1) in [(790, 960, 620, 920), (790, 1000, 615, 1000),
                             (790, 1040, 620, 1080),
                             (1260, 960, 1430, 920), (1260, 1000, 1435, 1000),
                             (1260, 1040, 1430, 1080)]:
        thick_line(x0, y0, x1, y1, 9, WHISKER, 200)

    # ---- front paws -------------------------------------------------------
    # left paw planted
    rrect(820, 1500, 990, 1700, 80, FUR)
    ellipse(905, 1640, 50, 40, PINK)
    # right paw raised, waving hello
    polyline([(1180, 1520), (1330, 1330), (1400, 1180)], 130, FUR)
    ellipse(1410, 1130, 80, 80, FUR)
    paw_beans(1410, 1130, 66)

    # ---- yarn ball + loose string ----------------------------------------
    ellipse(480, 1720, 100, 100, YARN)
    arc(400, 1640, 560, 1800, 180, 360, YARN_DARK, 12)
    arc(390, 1640, 570, 1800, 0, 180, YARN_DARK, 12)
    arc(430, 1620, 540, 1820, 90, 270, YARN_DARK, 12)
    arc(560, 1500, 900, 1800, 270, 90, YARN_DARK, 10)

    # ---- butterfly + floating hearts --------------------------------------
    butterfly(480, 700, 90, ORANGE, BROWN)
    heart(1450, 700, 55, PINK_DEEP)
    heart(1560, 830, 38, PINK)
    heart(620, 900, 34, PINK)

    # ---- caption pill -----------------------------------------------------
    text = "Mochi's first sunbeam nap"
    scale = 5
    tw = len(text) * 6 * scale - scale
    px0, py0 = int(1024 - tw / 2 - 46), 1860
    px1, py1 = int(1024 + tw / 2 + 46), 1960
    rrect(px0, py0, px1, py1, 50, WHITE, 215)
    draw_text(text, 1024, py0 + (100 - 8 * scale) // 2, scale, BROWN)


def downsample():
    """Box-average the 2x canvas down to SIZE x SIZE RGB bytes."""
    out = bytearray(SIZE * SIZE * 3)
    for y in range(SIZE):
        sy = y * 2
        for x in range(SIZE):
            sx = x * 2
            j = (y * SIZE + x) * 3
            for k in range(3):
                i0 = (sy * W + sx) * 3 + k
                i1 = i0 + 3
                i2 = ((sy + 1) * W + sx) * 3 + k
                i3 = i2 + 3
                out[j + k] = (buf[i0] + buf[i1] + buf[i2] + buf[i3] + 2) // 4
    return bytes(out)


def write_png(path, rgb):
    """Minimal PNG writer: 8-bit RGB, no filtering, zlib level 6."""
    raw = b"".join(b"\x00" + rgb[y * SIZE * 3:(y + 1) * SIZE * 3]
                   for y in range(SIZE))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    data = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(data)
    return len(data)


def main():
    draw_cat()
    rgb = downsample()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    n = write_png(OUT, rgb)
    assert n <= 1048576, "entry.png over the 1 MiB gate: %d bytes" % n
    print("wrote %s (%dx%d, %d bytes)" % (OUT, SIZE, SIZE, n))


if __name__ == "__main__":
    main()
