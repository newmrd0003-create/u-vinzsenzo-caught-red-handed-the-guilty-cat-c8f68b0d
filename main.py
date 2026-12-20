#!/usr/bin/env python3
"""Caught Red-Handed: The Guilty Cat.

Pure standard library (math/os/zlib/struct only -- no PIL): a
dramatically guilty orange tabby sitting beside a freshly knocked-over
coffee mug, insisting it was nowhere near it -- despite the coffee paw
print leading straight to its stained paw.

Everything is hand-rolled: a bytearray pixel canvas, scanline
polygon/ellipse/rounded-rect fills, thick lines and arcs stamped from
circles, a 5x7 bitmap font for the caption, 2x supersampling with a
box downscale, and a minimal PNG encoder (zlib + filter 0).
"""
import math
import os
import struct
import zlib

SS = 2                      # supersample factor
W = H = 1024
CW = CH = W * SS            # canvas size in device pixels

# Palette
INK = (62, 34, 22)          # warm dark-brown outline
ORANGE = (245, 145, 45)
ORANGE_D = (214, 105, 28)
ORANGE_L = (255, 178, 92)
CREAM = (255, 236, 205)
PINK = (244, 130, 145)
RED = (205, 45, 45)
RED_D = (160, 28, 32)
COFFEE = (92, 48, 24)
COFFEE_D = (62, 30, 15)
COFFEE_L = (140, 84, 44)
WALL = (250, 225, 185)
WALL_D = (238, 199, 148)
TABLE = (176, 112, 64)
TABLE_D = (140, 84, 44)
BLUE = (110, 190, 235)
WHITE = (255, 255, 255)


# ---------------------------------------------------------------- canvas
class Canvas:
    """RGB pixel buffer with slice-assignment span fills."""

    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.buf = bytearray(bytes(bg) * (w * h))
        self._spans = {}    # (color, length) -> bytes, reused a lot

    def span(self, y, x0, x1, color):
        """Fill pixels [x0, x1) on row y (device pixels, clipped)."""
        if y < 0 or y >= self.h:
            return
        if x0 < 0:
            x0 = 0
        if x1 > self.w:
            x1 = self.w
        n = x1 - x0
        if n <= 0:
            return
        key = (color, n)
        data = self._spans.get(key)
        if data is None:
            data = bytes(color) * n
            self._spans[key] = data
        i = (y * self.w + x0) * 3
        self.buf[i:i + n * 3] = data

    def rect_px(self, x0, y0, x1, y1, color):
        for y in range(max(0, y0), min(self.h, y1)):
            self.span(y, x0, x1, color)


CV = Canvas(CW, CH, WALL)


def _i(v):
    return int(round(v * SS))


# ------------------------------------------------------------ primitives
# All coordinates below are in 1024-space; primitives scale by SS.

def rect(x0, y0, x1, y1, fill=None, outline=None, width=6):
    if fill:
        CV.rect_px(_i(x0), _i(y0), _i(x1), _i(y1), fill)
    if outline:
        w = _i(width)
        CV.rect_px(_i(x0), _i(y0), _i(x1), _i(y0) + w, outline)
        CV.rect_px(_i(x0), _i(y1) - w, _i(x1), _i(y1), outline)
        CV.rect_px(_i(x0), _i(y0), _i(x0) + w, _i(y1), outline)
        CV.rect_px(_i(x1) - w, _i(y0), _i(x1), _i(y1), outline)


def _ellipse_half(rx, ry, dy):
    """Half-width of an ellipse at vertical offset dy, or -1 if outside."""
    if ry <= 0 or abs(dy) >= ry:
        return -1.0
    return rx * math.sqrt(1.0 - (dy / ry) ** 2)


def ellipse(x0, y0, x1, y1, fill=None, outline=None, width=6):
    cx, cy = (x0 + x1) / 2 * SS, (y0 + y1) / 2 * SS
    rx, ry = (x1 - x0) / 2 * SS, (y1 - y0) / 2 * SS
    w = width * SS
    y_lo, y_hi = int(math.floor(cy - ry)), int(math.ceil(cy + ry))
    for y in range(y_lo, y_hi):
        dy = y + 0.5 - cy
        half = _ellipse_half(rx, ry, dy)
        if half < 0:
            continue
        xa, xb = int(round(cx - half)), int(round(cx + half))
        if outline and fill:
            CV.span(y, xa, xb, fill)
        if outline:
            ihalf = _ellipse_half(rx - w, ry - w, dy)
            if ihalf < 0:
                CV.span(y, xa, xb, outline)
            else:
                CV.span(y, xa, int(round(cx - ihalf)), outline)
                CV.span(y, int(round(cx + ihalf)), xb, outline)
        elif fill:
            CV.span(y, xa, xb, fill)


def circle(cx, cy, r, fill=None, outline=None, width=6):
    ellipse(cx - r, cy - r, cx + r, cy + r, fill, outline, width)


def _rounded_span(x0, y0, x1, y1, r, y):
    """(xa, xb) device-pixel span of a rounded rect on row y, or None."""
    top, bot = y0 + r, y1 - r
    yc = y + 0.5
    if yc < y0 or yc >= y1:
        return None
    if yc < top:
        dy = top - yc
    elif yc > bot:
        dy = yc - bot
    else:
        dy = 0.0
    inset = r - math.sqrt(max(0.0, r * r - dy * dy)) if dy else 0.0
    return int(round(x0 + inset)), int(round(x1 - inset))


def rounded_rect(x0, y0, x1, y1, radius, fill=None, outline=None, width=6):
    X0, Y0, X1, Y1 = _i(x0), _i(y0), _i(x1), _i(y1)
    R = radius * SS
    w = width * SS
    for y in range(Y0, Y1):
        outer = _rounded_span(X0, Y0, X1, Y1, R, y)
        if outer is None:
            continue
        if fill:
            CV.span(y, outer[0], outer[1], fill)
        if outline:
            inner = _rounded_span(X0 + w, Y0 + w, X1 - w, Y1 - w,
                                  max(0.0, R - w), y)
            if inner is None:
                CV.span(y, outer[0], outer[1], outline)
            else:
                CV.span(y, outer[0], inner[0], outline)
                CV.span(y, inner[1], outer[1], outline)


def polygon(points, fill=None, outline=None, width=6):
    """Even-odd scanline fill, then optional thick outline."""
    if fill:
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        edges = list(zip(pts, pts[1:] + pts[:1]))
        for y in range(int(math.floor(min(ys))), int(math.ceil(max(ys)))):
            yc = y + 0.5
            nodes = []
            for (ax, ay), (bx, by) in edges:
                if (ay <= yc < by) or (by <= yc < ay):
                    nodes.append(ax + (yc - ay) * (bx - ax) / (by - ay))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                CV.span(y, int(round(nodes[i])), int(round(nodes[i + 1])), fill)
    if outline:
        line(list(points) + [points[0]], outline, width)


def _stamp(cx, cy, r, color):
    """Filled circle stamp in 1024-space (the thick-line brush)."""
    ellipse(cx - r, cy - r, cx + r, cy + r, fill=color)


def line(points, fill=INK, width=7):
    """Thick polyline with round caps/joins, stamped along each segment."""
    r = width / 2
    step = max(1.0, width / 6)
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        dist = math.hypot(bx - ax, by - ay)
        n = max(1, int(dist / step))
        for i in range(n + 1):
            t = i / n
            _stamp(ax + (bx - ax) * t, ay + (by - ay) * t, r, fill)
    if len(points) == 1:
        _stamp(points[0][0], points[0][1], r, fill)


def arc(x0, y0, x1, y1, start, end, fill=INK, width=7):
    """Thick elliptical arc; angles in degrees, 0 at 3 o'clock, clockwise."""
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    rx, ry = (x1 - x0) / 2, (y1 - y0) / 2
    if end < start:
        end += 360
    sweep = math.radians(end - start)
    n = max(2, int(sweep * max(rx, ry) / max(1.0, width / 6)))
    for i in range(n + 1):
        a = math.radians(start) + sweep * i / n
        _stamp(cx + rx * math.cos(a), cy + ry * math.sin(a), width / 2, fill)


def bezier(p0, p1, p2, p3, n=40):
    out = []
    for i in range(n + 1):
        t = i / n
        mt = 1 - t
        x = mt**3 * p0[0] + 3 * mt**2 * t * p1[0] + 3 * mt * t**2 * p2[0] + t**3 * p3[0]
        y = mt**3 * p0[1] + 3 * mt**2 * t * p1[1] + 3 * mt * t**2 * p2[1] + t**3 * p3[1]
        out.append((x, y))
    return out


def paw_print(cx, cy, scale=1.0, angle=0.0, fill=COFFEE):
    """A coffee paw print: one pad + four toes, rotated by angle (deg)."""
    a = math.radians(angle)

    def rot(x, y):
        x, y = x * scale, y * scale
        return (cx + x * math.cos(a) - y * math.sin(a),
                cy + x * math.sin(a) + y * math.cos(a))

    pad = [rot(26 * math.cos(t), 20 * math.sin(t)) for t in
           [i * math.pi / 16 for i in range(33)]]
    polygon(pad, fill=fill)
    for tx, ty, tr in ((-34, -26, 9), (-12, -38, 10), (12, -38, 10), (34, -26, 9)):
        x, y = rot(tx, ty)
        r = tr * scale
        ellipse(x - r, y - r * 1.25, x + r, y + r * 1.25, fill=fill)


def sweat_drop(cx, cy, size=1.0):
    w, h = 20 * size, 34 * size
    smooth = []
    for i in range(41):
        t = i / 40 * 2 * math.pi
        # teardrop param curve, point at top
        x = cx + w * math.sin(t) * (math.sin(t / 2) ** 3) * 1.6
        y = cy - h * math.cos(t)
        smooth.append((x, y))
    polygon(smooth, fill=BLUE, outline=(40, 110, 160), width=4)
    circle(cx - w * 0.3, cy + h * 0.35, 5 * size, (220, 245, 255))


# ------------------------------------------------------------------ font
# Hand-made 5x7 bitmap glyphs -- only the letters the caption needs.
GLYPHS = {
    " ": ["00000"] * 7,
    '"': ["01010", "01010", "01010", "00000", "00000", "00000", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "00000", "01110"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "10101", "01010"],
}


def draw_text(text, cx, cy, px, py, color):
    """Centered bitmap text; each glyph pixel is a px-by-py block."""
    unit = 6 * px                       # 5 glyph columns + 1 spacing
    total = unit * len(text) - px
    x = cx - total / 2
    y = cy - 7 * py / 2
    for ch in text:
        glyph = GLYPHS[ch]
        for row_i, row in enumerate(glyph):
            run = None
            for col_i, bit in enumerate(row + "0"):
                if bit == "1" and run is None:
                    run = col_i
                elif bit == "0" and run is not None:
                    rect(x + run * px, y + row_i * py,
                         x + col_i * px, y + (row_i + 1) * py, fill=color)
                    run = None
        x += unit


# ----------------------------------------------------------------- scene
def draw_background():
    # warm wall with a soft vertical gradient
    for y in range(640):
        t = y / 639
        color = tuple(int(WALL[j] + (WALL_D[j] - WALL[j]) * t) for j in range(3))
        rect(0, y, W, y + 1, fill=color)
    # backsplash tiles
    for x in range(0, W + 1, 128):
        line([(x, 470), (x, 640)], fill=(222, 178, 128), width=4)
    for y in (470, 555, 640):
        line([(0, y), (W, y)], fill=(222, 178, 128), width=4)
    # hanging picture, top-right (a fish: motive!)
    rounded_rect(760, 70, 960, 250, 14, fill=(255, 248, 232),
                 outline=INK, width=7)
    ellipse(800, 130, 905, 195, fill=(120, 190, 220), outline=INK, width=5)
    polygon([(900, 162), (940, 128), (940, 198)], fill=(90, 160, 200),
            outline=INK, width=5)
    circle(828, 155, 7, INK)
    arc(800, 140, 850, 190, 300, 60, fill=INK, width=4)
    # table / counter
    rect(0, 640, W, 934, fill=TABLE)
    line([(0, 640), (W, 640)], fill=INK, width=8)
    for y in (720, 800, 875):
        line([(0, y), (W, y)], fill=TABLE_D, width=4)
    for x, y, ln in ((60, 685, 180), (700, 765, 220), (120, 845, 200), (820, 905, 150)):
        line([(x, y), (x + ln, y)], fill=TABLE_D, width=4)
    # pale placemat under cat + spill, so coffee and paw prints pop
    rounded_rect(70, 795, 990, 930, 36, fill=(246, 226, 190),
                 outline=(196, 150, 96), width=5)
    rounded_rect(92, 812, 968, 914, 28, outline=(222, 186, 132), width=4)


def draw_tail():
    """Big puffed tail curling around the cat's left side."""
    path = bezier((215, 830), (60, 850), (55, 640), (150, 545), 48)
    # fluffy: overlapping circles, fat in the middle
    for i, (x, y) in enumerate(path):
        t = i / (len(path) - 1)
        r = 34 + 46 * math.sin(math.pi * min(1.0, t * 1.15))
        circle(x, y, r, ORANGE)
    for i, (x, y) in enumerate(path):
        t = i / (len(path) - 1)
        r = 34 + 46 * math.sin(math.pi * min(1.0, t * 1.15))
        if i % 8 == 4:  # tabby band
            arc(x - r, y - r, x + r, y + r, 200, 340, fill=ORANGE_D, width=13)
    # puff spikes at the tip
    for ang in (-50, -15, 25, 60):
        a = math.radians(ang)
        x0, y0 = 150 + 62 * math.cos(a), 545 + 62 * math.sin(a)
        x1, y1 = 150 + 92 * math.cos(a), 545 + 92 * math.sin(a)
        line([(x0, y0), (x1, y1)], fill=INK, width=6)


def draw_cat():
    # soft shadow
    ellipse(140, 852, 565, 918, fill=(216, 182, 138))

    draw_tail()

    # haunches + sitting body
    ellipse(150, 560, 330, 895, fill=ORANGE, outline=INK, width=6)
    ellipse(420, 560, 600, 895, fill=ORANGE, outline=INK, width=6)
    ellipse(185, 430, 565, 900, fill=ORANGE, outline=INK, width=6)
    ellipse(265, 590, 485, 885, fill=CREAM)   # belly
    # body tabby stripes: short slashes on each flank
    for y in (540, 610, 680):
        line([(205, y), (262, y + 16)], fill=ORANGE_D, width=13)
        line([(545, y), (488, y + 16)], fill=ORANGE_D, width=13)

    # raised "not me!" left arm + paw with toe beans
    line(bezier((225, 585), (140, 540), (115, 470), (128, 405)),
         fill=ORANGE, width=74)
    # arm outline sides
    line(bezier((196, 560), (118, 512), (92, 452), (100, 398)), fill=INK, width=6)
    line(bezier((258, 612), (168, 562), (140, 492), (158, 400)), fill=INK, width=6)
    ellipse(72, 300, 188, 425, fill=ORANGE, outline=INK, width=6)
    ellipse(103, 362, 157, 408, fill=PINK, outline=INK, width=4)
    for cx, cy in ((92, 338), (118, 322), (146, 322), (168, 340)):
        circle(cx, cy, 13, PINK, outline=INK, width=4)

    # front legs planted innocently; right paw is coffee-stained
    ellipse(268, 700, 352, 895, fill=ORANGE, outline=INK, width=6)
    ellipse(398, 700, 482, 895, fill=ORANGE, outline=INK, width=6)
    ellipse(252, 838, 368, 905, fill=ORANGE_L, outline=INK, width=6)
    ellipse(382, 838, 498, 905, fill=ORANGE_L, outline=INK, width=6)
    for x in (292, 322):
        line([(x, 862), (x, 892)], fill=INK, width=5)
    # coffee stain soaking the right paw -- caught red-handed
    blob = [(410, 852), (445, 838), (482, 850), (495, 878), (470, 900),
            (430, 902), (402, 885), (398, 865)]
    polygon(blob, fill=COFFEE, outline=COFFEE_D, width=4)
    circle(448, 868, 9, COFFEE_L)
    circle(472, 888, 6, COFFEE_L)
    line([(452, 895), (452, 918)], fill=COFFEE, width=8)   # drip off the paw
    circle(452, 924, 7, COFFEE)

    # ---- head ----
    # flattened airplane ears, sticking out sideways
    polygon([(235, 215), (62, 268), (205, 345)], fill=ORANGE,
            outline=INK, width=6)
    polygon([(218, 245), (112, 272), (205, 318)], fill=PINK,
            outline=INK, width=4)
    polygon([(515, 215), (688, 268), (545, 345)], fill=ORANGE,
            outline=INK, width=6)
    polygon([(532, 245), (638, 272), (545, 318)], fill=PINK,
            outline=INK, width=4)

    circle(375, 360, 198, ORANGE, outline=INK, width=6)
    # forehead tabby stripes
    for x, tilt in ((300, -14), (345, -5), (390, 4), (435, 13)):
        line([(x, 178), (x + tilt, 238)], fill=ORANGE_D, width=14)
    # cheek stripes
    for sx, sy, ex, ey in ((195, 400, 255, 412), (200, 452, 258, 452),
                           (555, 400, 495, 412), (550, 452, 492, 452)):
        line([(sx, sy), (ex, ey)], fill=ORANGE_D, width=12)

    # cream muzzle
    ellipse(262, 408, 488, 545, fill=CREAM)

    # worried brows: inner ends raised high
    line([(228, 300), (322, 262)], fill=INK, width=13)
    line([(522, 300), (428, 262)], fill=INK, width=13)

    # big eyes, pupils slid hard sideways toward the mug
    for cx in (292, 458):
        ellipse(cx - 52, 300, cx + 52, 412, fill=WHITE, outline=INK, width=7)
    for cx in (292, 458):
        px, py = cx + 30, 368            # looking right + down at the spill
        circle(px, py, 25, INK)
        circle(px + 9, py - 10, 8, WHITE)
        circle(px - 8, py + 10, 4, WHITE)
    # upper lids pressing down (shifty)
    arc(240, 292, 344, 380, 180, 360, fill=ORANGE_D, width=16)
    arc(406, 292, 510, 380, 180, 360, fill=ORANGE_D, width=16)

    # nose + guilty grimace of clenched teeth
    polygon([(352, 438), (398, 438), (375, 466)], fill=PINK,
            outline=INK, width=5)
    line([(375, 466), (375, 482)], fill=INK, width=6)
    rounded_rect(308, 484, 442, 532, 20, fill=WHITE, outline=INK, width=6)
    for x in (342, 375, 408):
        line([(x, 490), (x, 526)], fill=INK, width=4)
    line([(308, 508), (442, 508)], fill=INK, width=4)

    # whiskers, drooping
    for sx, sy, ex, ey in ((268, 452, 150, 432), (264, 482, 152, 492),
                           (482, 452, 600, 432), (486, 482, 598, 492)):
        line([(sx, sy), ((sx + ex) / 2, (sy + ey) / 2 + 12), (ex, ey)],
             fill=INK, width=5)

    # sweat drops flying off
    sweat_drop(168, 185, 1.0)
    sweat_drop(600, 165, 1.15)
    sweat_drop(640, 300, 0.8)


def draw_spill_and_mug():
    # coffee pool, big and glossy
    ellipse(592, 775, 985, 918, fill=COFFEE, outline=COFFEE_D, width=6)
    ellipse(645, 800, 905, 895, fill=COFFEE_L)
    ellipse(680, 818, 850, 878, fill=COFFEE)
    arc(655, 805, 820, 880, 150, 235, fill=(215, 165, 115), width=10)
    # splash droplets
    for cx, cy, r in ((560, 745, 13), (620, 720, 9), (955, 745, 11),
                      (990, 800, 8), (575, 820, 10)):
        circle(cx, cy, r, COFFEE, outline=COFFEE_D, width=3)

    # stream pouring from the mug mouth into the pool
    polygon([(668, 742), (712, 728), (742, 812), (688, 828)], fill=COFFEE,
            outline=COFFEE_D, width=4)

    # tipped-over red mug, lying on its side, mouth facing the cat
    # handle loop sticking up from the top side of the fallen mug
    arc(758, 538, 886, 782, 180, 360, fill=INK, width=36)
    arc(758, 538, 886, 782, 180, 360, fill=RED_D, width=23)
    # body: a lying cylinder
    rounded_rect(668, 640, 905, 800, 46, fill=RED, outline=INK, width=7)
    # base end (right)
    ellipse(848, 640, 908, 800, fill=RED_D, outline=INK, width=6)
    ellipse(868, 678, 898, 762, fill=RED, outline=INK, width=4)
    # mouth opening (left) with coffee still inside
    ellipse(640, 632, 722, 808, fill=(255, 244, 230), outline=INK, width=6)
    ellipse(656, 652, 712, 788, fill=COFFEE_D, outline=INK, width=5)
    ellipse(664, 690, 704, 780, fill=COFFEE)
    arc(664, 672, 706, 760, 120, 230, fill=COFFEE_L, width=8)
    # white stripe + highlight on the body
    line([(748, 648), (748, 792)], fill=(255, 240, 225), width=16)
    line([(790, 660), (855, 660)], fill=(255, 160, 150), width=13)

    # spoon flung onto the table
    line([(585, 905), (690, 862)], fill=(190, 198, 205), width=13)
    line([(585, 905), (690, 862)], fill=INK, width=3)
    ellipse(682, 828, 752, 878, fill=(205, 213, 220), outline=INK, width=6)
    ellipse(696, 840, 738, 866, fill=(160, 170, 180), outline=INK, width=3)
    circle(716, 852, 8, COFFEE)

    # gentle steam curls rising from the mug mouth and the hot spill
    for x0, y0, hgt in ((672, 625, 105), (715, 620, 85), (938, 785, 115)):
        swirl = []
        for i in range(41):
            t = i / 40
            swirl.append((x0 + 15 * math.sin(t * math.pi * 1.6), y0 - hgt * t))
        line(swirl, fill=(255, 252, 245), width=10)


def draw_caption():
    rect(0, 934, W, H, fill=INK)
    line([(0, 934), (W, 934)], fill=COFFEE_L, width=5)
    # 5x7 bitmap caption, blocks stretched tall to fill the bar
    draw_text('"I WAS NOWHERE NEAR IT."', W / 2, 979, 5.4, 7.5,
              (255, 240, 220))
    paw_print(72, 982, 0.55, angle=-18, fill=(255, 190, 120))
    paw_print(952, 982, 0.55, angle=18, fill=(255, 190, 120))


# ------------------------------------------------------------- PNG output
def downscale():
    """Box-downscale the SS canvas to W x H; returns raw scanlines."""
    src = CV.buf
    stride = CW * 3
    raw = bytearray()
    for y in range(H):
        raw.append(0)                       # filter type 0
        top = (2 * y) * stride
        bot = top + stride
        row = bytearray(W * 3)
        for x in range(W):
            i = top + x * 6
            j = bot + x * 6
            o = x * 3
            row[o] = (src[i] + src[i + 3] + src[j] + src[j + 3] + 2) >> 2
            row[o + 1] = (src[i + 1] + src[i + 4] + src[j + 1] + src[j + 4] + 2) >> 2
            row[o + 2] = (src[i + 2] + src[i + 5] + src[j + 2] + src[j + 5] + 2) >> 2
        raw += row
    return bytes(raw)


def _chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def encode_png(raw):
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)  # 8-bit RGB
    return (b"\x89PNG\r\n\x1a\n"
            + _chunk(b"IHDR", ihdr)
            + _chunk(b"IDAT", zlib.compress(raw, 9))
            + _chunk(b"IEND", b""))


def main():
    draw_background()
    draw_spill_and_mug()      # spill under the cat's stained paw edge
    draw_cat()
    # coffee paw print on the placemat, leading from the pool straight
    # to the cat's stained paw -- sealing the evidence
    paw_print(552, 882, 1.0, angle=-80)
    draw_caption()

    png = encode_png(downscale())
    target = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
        with open(target, "wb") as fh:
            fh.write(png)
    except OSError:
        target = os.path.join(os.getcwd(), "entry.png")
        with open(target, "wb") as fh:
            fh.write(png)
    print(f"wrote {target} ({len(png)} bytes)")


if __name__ == "__main__":
    main()
