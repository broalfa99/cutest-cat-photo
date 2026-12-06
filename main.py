#!/usr/bin/env python3
"""Cutest Cat Photo Contest — make.fun entry.

Draws an original flat illustration of a cute orange tabby kitten
("Mochi") waving hello in a sunbeam, and writes it to /output/entry.png.

Pure Pillow, fully deterministic: no randomness, no network, no input
files. The picture is drawn at 2x and downscaled for smooth edges.
Gate: PNG, 1024x1024, at most 1 MiB.
"""

import os
from PIL import Image, ImageDraw, ImageFont

OUT = "/output/entry.png"
SIZE = 1024          # final size
SS = 2               # supersample factor
W = SIZE * SS        # working canvas 2048

# ---- palette -------------------------------------------------------------
CREAM_TOP = (255, 246, 232)
CREAM_BOT = (255, 227, 194)
SUN_RAY = (255, 236, 180)
SKY = (178, 222, 245)
SKY_DEEP = (140, 205, 238)
RUG = (232, 178, 138)
RUG_EDGE = (214, 154, 110)
FUR = (245, 166, 84)        # orange tabby
FUR_DARK = (224, 130, 48)    # stripes / shading
FUR_LIGHT = (255, 209, 150)  # belly / muzzle
CREAM_FUR = (255, 236, 205)
PINK = (255, 158, 178)
PINK_DEEP = (240, 120, 145)
BROWN = (94, 60, 38)         # outlines / text
EYE_BROWN = (122, 74, 32)
YARN = (226, 84, 96)
LEAF = (139, 195, 140)
WHITE = (255, 255, 255)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def font(size, bold=False):
    path = "/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf" % (
        "-Bold" if bold else "")
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def heart(d, cx, cy, s, fill):
    """Small heart centred at (cx, cy), size s."""
    d.ellipse([cx - s, cy - s * 0.55, cx - s * 0.1, cy + s * 0.35], fill=fill)
    d.ellipse([cx + s * 0.1, cy - s * 0.55, cx + s, cy + s * 0.35], fill=fill)
    d.polygon([(cx - s, cy - s * 0.05), (cx + s, cy - s * 0.05),
               (cx, cy + s)], fill=fill)


def butterfly(d, cx, cy, s, wing, body):
    """Tiny butterfly, wings as two ellipses per side."""
    d.ellipse([cx - s, cy - s * 0.7, cx - s * 0.15, cy + s * 0.1], fill=wing)
    d.ellipse([cx + s * 0.15, cy - s * 0.7, cx + s, cy + s * 0.1], fill=wing)
    d.ellipse([cx - s * 0.8, cy + s * 0.05, cx - s * 0.1, cy + s * 0.55],
              fill=wing)
    d.ellipse([cx + s * 0.1, cy + s * 0.05, cx + s * 0.8, cy + s * 0.55],
              fill=wing)
    d.ellipse([cx - s * 0.12, cy - s * 0.7, cx + s * 0.12, cy + s * 0.6],
              fill=body)


def eye(d, cx, cy, rx, ry, look_dx=0, look_dy=-6):
    """One big round kitten eye with highlight."""
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=WHITE)
    d.ellipse([cx - rx * 0.72 + look_dx, cy - ry * 0.72 + look_dy,
               cx + rx * 0.72 + look_dx, cy + ry * 0.72 + look_dy],
              fill=EYE_BROWN)
    d.ellipse([cx - rx * 0.42 + look_dx, cy - ry * 0.42 + look_dy,
               cx + rx * 0.42 + look_dx, cy + ry * 0.42 + look_dy],
              fill=(30, 20, 14))
    d.ellipse([cx - rx * 0.34 + look_dx, cy - ry * 0.5 + look_dy,
               cx - rx * 0.02 + look_dx, cy - ry * 0.18 + look_dy],
              fill=WHITE)
    d.ellipse([cx + rx * 0.18 + look_dx, cy + ry * 0.28 + look_dy,
               cx + rx * 0.38 + look_dx, cy + ry * 0.48 + look_dy],
              fill=WHITE)


def paw_beans(d, cx, cy, s, pad=PINK_DEEP):
    """Toe beans: one big pad + three small toes above it."""
    d.ellipse([cx - s * 0.42, cy - s * 0.05, cx + s * 0.42, cy + s * 0.55],
              fill=pad)
    for dx in (-0.42, 0, 0.42):
        d.ellipse([cx + dx * s - s * 0.2, cy - s * 0.5,
                   cx + dx * s + s * 0.2, cy - s * 0.12], fill=pad)


def draw_cat():
    img = Image.new("RGB", (W, W))
    d = ImageDraw.Draw(img, "RGBA")

    # ---- background: warm vertical gradient ------------------------------
    for y in range(W):
        d.line([(0, y), (W, y)], fill=lerp(CREAM_TOP, CREAM_BOT, y / W))

    # ---- sun rays from top-left ------------------------------------------
    for i, ang in enumerate(range(0, 90, 12)):
        import math
        a = math.radians(ang)
        x2 = int(1500 * math.cos(a))
        y2 = int(1500 * math.sin(a))
        d.polygon([(0, 0), (x2, y2), (x2 + 260, y2 + 60), (0, 0)],
                  fill=SUN_RAY + (26,))

    # ---- faint polka dots -------------------------------------------------
    for (px, py, pr) in [(300, 420, 26), (1750, 330, 30), (1900, 900, 24),
                         (150, 1150, 28), (1850, 1500, 26), (320, 1750, 24),
                         (900, 220, 22), (1500, 1850, 28)]:
        d.ellipse([px - pr, py - pr, px + pr, py + pr],
                  fill=(255, 255, 255, 60))

    # ---- round window, top right -----------------------------------------
    wx, wy, wr = 1620, 430, 300
    d.ellipse([wx - wr - 26, wy - wr - 26, wx + wr + 26, wy + wr + 26],
              fill=WHITE)
    d.ellipse([wx - wr, wy - wr, wx + wr, wy + wr], fill=SKY)
    d.ellipse([wx - 210, wy - 215, wx - 60, wy - 65], fill=(255, 244, 170))
    d.ellipse([wx - 130, wy - 60, wx + 40, wy + 110], fill=WHITE)
    d.ellipse([wx - 30, wy - 110, wx + 190, wy + 20], fill=WHITE)
    d.ellipse([wx + 60, wy + 60, wx + 230, wy + 170], fill=WHITE)
    d.line([(wx - wr, wy), (wx + wr, wy)], fill=WHITE, width=22)
    d.line([(wx, wy - wr), (wx, wy + wr)], fill=WHITE, width=22)

    # ---- rug --------------------------------------------------------------
    d.ellipse([330, 1560, 1718, 1930], fill=RUG_EDGE)
    d.ellipse([370, 1585, 1678, 1905], fill=RUG)
    d.ellipse([470, 1635, 1578, 1855], fill=(240, 196, 158))

    # ---- tail: smooth bezier curve wrapping up the right side -----------
    import math as _m
    _p0, _p1, _p2 = (1290, 1560), (1720, 1540), (1645, 1080)
    _pts = []
    for _i in range(41):
        _t = _i / 40
        _x = (1 - _t) ** 2 * _p0[0] + 2 * (1 - _t) * _t * _p1[0] + _t ** 2 * _p2[0]
        _y = (1 - _t) ** 2 * _p0[1] + 2 * (1 - _t) * _t * _p1[1] + _t ** 2 * _p2[1]
        _pts.append((_x, _y))
    d.line(_pts, fill=FUR_DARK, width=172, joint="curve")
    d.line(_pts, fill=FUR, width=140, joint="curve")
    # stripe bands across the tail, perpendicular to its tangent
    for _t in (0.38, 0.62, 0.84):
        _i = int(_t * 40)
        _x0, _y0 = _pts[max(0, _i - 1)]
        _x1, _y1 = _pts[min(40, _i + 1)]
        _dx, _dy = _x1 - _x0, _y1 - _y0
        _n = _m.hypot(_dx, _dy) or 1
        _px, _py = -_dy / _n * 70, _dx / _n * 70
        _cx, _cy = _pts[_i]
        d.line([(_cx - _px, _cy - _py), (_cx + _px, _cy + _py)],
               fill=FUR_DARK, width=52)
    d.ellipse([_p2[0] - 78, _p2[1] - 78, _p2[0] + 78, _p2[1] + 78],
              fill=FUR_LIGHT)  # tail tip

    # ---- body -------------------------------------------------------------
    d.ellipse([700, 1080, 1350, 1680], fill=FUR)
    d.ellipse([830, 1230, 1220, 1680], fill=CREAM_FUR)   # belly patch
    # ---- hind paws peeking out -------------------------------------------
    d.ellipse([690, 1560, 880, 1700], fill=FUR)
    d.ellipse([1170, 1560, 1360, 1700], fill=FUR)
    d.ellipse([730, 1610, 840, 1680], fill=PINK)
    d.ellipse([1210, 1610, 1320, 1680], fill=PINK)

    # ---- ears -------------------------------------------------------------
    d.polygon([(800, 830), (880, 560), (1060, 760)], fill=FUR)
    d.polygon([(1250, 830), (1170, 560), (990, 760)], fill=FUR)
    d.polygon([(845, 790), (895, 640), (1000, 735)], fill=PINK)
    d.polygon([(1205, 790), (1155, 640), (1050, 735)], fill=PINK)

    # ---- head -------------------------------------------------------------
    d.ellipse([760, 640, 1290, 1170], fill=FUR)
    # forehead stripes
    for dx in (-110, 0, 110):
        d.rounded_rectangle([1025 + dx - 26, 690, 1025 + dx + 26, 800],
                            radius=26, fill=FUR_DARK)
    # cheek stripes
    d.arc([770, 900, 920, 1080], 300, 60, fill=FUR_DARK, width=26)
    d.arc([1130, 900, 1280, 1080], 120, 240, fill=FUR_DARK, width=26)

    # ---- muzzle + nose + mouth -------------------------------------------
    d.ellipse([930, 950, 1120, 1100], fill=CREAM_FUR)
    d.polygon([(995, 975), (1055, 975), (1025, 1010)], fill=PINK_DEEP)
    d.arc([975, 1005, 1025, 1055], 0, 180, fill=BROWN, width=10)
    d.arc([1025, 1005, 1075, 1055], 0, 180, fill=BROWN, width=10)

    # ---- eyes -------------------------------------------------------------
    eye(d, 905, 880, 78, 92)
    eye(d, 1145, 880, 78, 92)

    # ---- blush ------------------------------------------------------------
    d.ellipse([800, 1000, 880, 1050], fill=PINK + (140,))
    d.ellipse([1170, 1000, 1250, 1050], fill=PINK + (140,))

    # ---- whiskers ---------------------------------------------------------
    for (x0, y0, x1, y1) in [(790, 960, 620, 920), (790, 1000, 615, 1000),
                             (790, 1040, 620, 1080),
                             (1260, 960, 1430, 920), (1260, 1000, 1435, 1000),
                             (1260, 1040, 1430, 1080)]:
        d.line([(x0, y0), (x1, y1)], fill=(150, 110, 80, 200), width=9)

    # ---- front paws -------------------------------------------------------
    # left paw planted
    d.rounded_rectangle([820, 1500, 990, 1700], radius=80, fill=FUR)
    d.ellipse([855, 1600, 955, 1680], fill=PINK)
    # right paw raised, waving hello
    d.line([(1180, 1520), (1330, 1330), (1400, 1180)], fill=FUR, width=130,
           joint="curve")
    d.ellipse([1330, 1050, 1490, 1210], fill=FUR)
    paw_beans(d, 1410, 1130, 66)

    # ---- yarn ball + loose string ----------------------------------------
    d.ellipse([380, 1620, 580, 1820], fill=YARN)
    d.arc([400, 1640, 560, 1800], 180, 360, fill=(180, 50, 62), width=12)
    d.arc([390, 1640, 570, 1800], 0, 180, fill=(180, 50, 62), width=12)
    d.arc([430, 1620, 540, 1820], 90, 270, fill=(180, 50, 62), width=12)
    d.arc([560, 1500, 900, 1800], 270, 90, fill=(180, 50, 62), width=10)

    # ---- butterfly + floating hearts --------------------------------------
    butterfly(d, 480, 700, 90, (255, 183, 77), BROWN)
    heart(d, 1450, 700, 55, PINK_DEEP)
    heart(d, 1560, 830, 38, PINK)
    heart(d, 620, 900, 34, PINK)

    # ---- caption pill -----------------------------------------------------
    text = "Mochi's first sunbeam nap"
    f = font(64, bold=True)
    tw = d.textlength(text, font=f)
    px0, py0 = int(1024 - tw / 2 - 46), 1860
    px1, py1 = int(1024 + tw / 2 + 46), 1960
    d.rounded_rectangle([px0, py0, px1, py1], radius=50,
                        fill=(255, 255, 255, 215))
    d.text((1024 - tw / 2, py0 + 16), text, font=f, fill=BROWN)

    return img


def main():
    img = draw_cat()
    img = img.resize((SIZE, SIZE), Image.LANCZOS)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    img.save(OUT, format="PNG", optimize=True)
    print("wrote %s (%dx%d, %d bytes)" % (
        OUT, SIZE, SIZE, os.path.getsize(OUT)))


if __name__ == "__main__":
    main()
