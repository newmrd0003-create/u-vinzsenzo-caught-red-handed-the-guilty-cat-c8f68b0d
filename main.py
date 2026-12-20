#!/usr/bin/env python3
"""Caught Red-Handed: The Guilty Cat.

Draws one 1024x1024 PNG with PIL: a dramatically guilty orange tabby
sitting beside a freshly knocked-over coffee mug, insisting it was
nowhere near it -- despite the coffee paw prints leading straight to it.
Rendered at 3x supersampling, then downscaled for clean edges.
"""
import math
import os

from PIL import Image, ImageDraw, ImageFont

SS = 3                      # supersample factor
W = H = 1024
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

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


def s(v):
    return int(round(v * SS))


def box(x0, y0, x1, y1):
    return [s(x0), s(y0), s(x1), s(y1)]


def pts(seq):
    return [(s(x), s(y)) for x, y in seq]


def ellipse(d, xy, fill, outline=INK, width=6):
    d.ellipse(box(*xy), fill=fill, outline=outline, width=s(width) if outline else 1)


def circle(d, cx, cy, r, fill, outline=INK, width=6):
    ellipse(d, (cx - r, cy - r, cx + r, cy + r), fill, outline, width)


def line(d, seq, fill=INK, width=7):
    d.line(pts(seq), fill=fill, width=s(width), joint="curve")
    # round caps
    for x, y in (seq[0], seq[-1]):
        r = width / 2
        d.ellipse(box(x - r, y - r, x + r, y + r), fill=fill)


def poly(d, seq, fill, outline=INK, width=6):
    d.polygon(pts(seq), fill=fill)
    if outline:
        d.line(pts(seq + [seq[0]]), fill=outline, width=s(width), joint="curve")


def arc(d, xy, start, end, fill=INK, width=7):
    d.arc(box(*xy), start, end, fill=fill, width=s(width))


def bezier(p0, p1, p2, p3, n=40):
    out = []
    for i in range(n + 1):
        t = i / n
        mt = 1 - t
        x = mt**3 * p0[0] + 3 * mt**2 * t * p1[0] + 3 * mt * t**2 * p2[0] + t**3 * p3[0]
        y = mt**3 * p0[1] + 3 * mt**2 * t * p1[1] + 3 * mt * t**2 * p2[1] + t**3 * p3[1]
        out.append((x, y))
    return out


def paw_print(d, cx, cy, scale=1.0, angle=0.0, fill=COFFEE):
    """A coffee paw print: one pad + four toes, rotated by angle (deg)."""
    a = math.radians(angle)

    def rot(x, y):
        x, y = x * scale, y * scale
        return (cx + x * math.cos(a) - y * math.sin(a),
                cy + x * math.sin(a) + y * math.cos(a))

    pad = [rot(26 * math.cos(t), 20 * math.sin(t)) for t in
           [i * math.pi / 16 for i in range(33)]]
    d.polygon(pts(pad), fill=fill)
    for tx, ty, tr in ((-34, -26, 9), (-12, -38, 10), (12, -38, 10), (34, -26, 9)):
        x, y = rot(tx, ty)
        r = tr * scale
        d.ellipse(box(x - r, y - r * 1.25, x + r, y + r * 1.25), fill=fill)


def sweat_drop(d, cx, cy, size=1.0):
    w, h = 20 * size, 34 * size
    shape = [(cx, cy - h), (cx + w * 0.75, cy + h * 0.25),
             (cx + w * 0.45, cy + h * 0.8), (cx - w * 0.45, cy + h * 0.8),
             (cx - w * 0.75, cy + h * 0.25)]
    # smooth teardrop via many points
    smooth = []
    for i in range(41):
        t = i / 40 * 2 * math.pi
        # teardrop param curve, point at top
        x = cx + w * math.sin(t) * (math.sin(t / 2) ** 3) * 1.6
        y = cy - h * math.cos(t)
        smooth.append((x, y))
    poly(d, smooth, BLUE, outline=(40, 110, 160), width=4)
    circle(d, cx - w * 0.3, cy + h * 0.35, 5 * size, (220, 245, 255), outline=None)


def draw_background(d, img):
    # warm wall with a soft vertical gradient
    grad = Image.new("RGB", (1, 256))
    for i in range(256):
        t = i / 255
        grad.putpixel((0, i), tuple(int(WALL[j] + (WALL_D[j] - WALL[j]) * t)
                                     for j in range(3)))
    img.paste(grad.resize((s(W), s(640))), (0, 0))
    # backsplash tiles
    for x in range(0, W + 1, 128):
        line(d, [(x, 470), (x, 640)], fill=(222, 178, 128), width=4)
    for y in (470, 555, 640):
        line(d, [(0, y), (W, y)], fill=(222, 178, 128), width=4)
    # hanging picture, top-right (a fish: motive!)
    d.rounded_rectangle(box(760, 70, 960, 250), radius=s(14),
                        fill=(255, 248, 232), outline=INK, width=s(7))
    ellipse(d, (800, 130, 905, 195), (120, 190, 220), width=5)       # fish body
    poly(d, [(900, 162), (940, 128), (940, 198)], (90, 160, 200), width=5)
    circle(d, 828, 155, 7, INK, outline=None)
    arc(d, (800, 140, 850, 190), 300, 60, fill=INK, width=4)
    # table / counter
    d.rectangle(box(0, 640, W, 934), fill=TABLE)
    line(d, [(0, 640), (W, 640)], fill=INK, width=8)
    for y in (720, 800, 875):
        line(d, [(0, y), (W, y)], fill=TABLE_D, width=4)
    for x, y, ln in ((60, 685, 180), (700, 765, 220), (120, 845, 200), (820, 905, 150)):
        line(d, [(x, y), (x + ln, y)], fill=TABLE_D, width=4)
    # pale placemat under cat + spill, so coffee and paw prints pop
    d.rounded_rectangle(box(70, 795, 990, 930), radius=s(36),
                        fill=(246, 226, 190), outline=(196, 150, 96), width=s(5))
    d.rounded_rectangle(box(92, 812, 968, 914), radius=s(28),
                        outline=(222, 186, 132), width=s(4))


def draw_tail(d):
    """Big puffed tail curling around the cat's left side."""
    path = bezier((215, 830), (60, 850), (55, 640), (150, 545), 48)
    # fluffy: overlapping circles, fat in the middle
    for i, (x, y) in enumerate(path):
        t = i / (len(path) - 1)
        r = 34 + 46 * math.sin(math.pi * min(1.0, t * 1.15))
        circle(d, x, y, r, ORANGE, outline=None)
    for i, (x, y) in enumerate(path):
        t = i / (len(path) - 1)
        r = 34 + 46 * math.sin(math.pi * min(1.0, t * 1.15))
        if i % 8 == 4:  # tabby band
            arc(d, (x - r, y - r, x + r, y + r), 200, 340, fill=ORANGE_D, width=13)
    # puff spikes at the tip
    for ang in (-50, -15, 25, 60):
        a = math.radians(ang)
        x0, y0 = 150 + 62 * math.cos(a), 545 + 62 * math.sin(a)
        x1, y1 = 150 + 92 * math.cos(a), 545 + 92 * math.sin(a)
        line(d, [(x0, y0), (x1, y1)], fill=INK, width=6)


def draw_cat(d):
    # soft shadow
    ellipse(d, (140, 852, 565, 918), (216, 182, 138), outline=None)

    draw_tail(d)

    # haunches + sitting body
    ellipse(d, (150, 560, 330, 895), ORANGE)          # left haunch
    ellipse(d, (420, 560, 600, 895), ORANGE)          # right haunch
    ellipse(d, (185, 430, 565, 900), ORANGE)          # torso
    ellipse(d, (265, 590, 485, 885), CREAM, outline=None)   # belly
    # body tabby stripes: short slashes on each flank
    for y in (540, 610, 680):
        line(d, [(205, y), (262, y + 16)], fill=ORANGE_D, width=13)
        line(d, [(545, y), (488, y + 16)], fill=ORANGE_D, width=13)

    # raised "not me!" left arm + paw with toe beans
    line(d, bezier((225, 585), (140, 540), (115, 470), (128, 405)),
         fill=ORANGE, width=74)
    # arm outline sides
    line(d, bezier((196, 560), (118, 512), (92, 452), (100, 398)), fill=INK, width=6)
    line(d, bezier((258, 612), (168, 562), (140, 492), (158, 400)), fill=INK, width=6)
    ellipse(d, (72, 300, 188, 425), ORANGE)           # raised paw
    ellipse(d, (103, 362, 157, 408), PINK, width=4)   # main pad
    for cx, cy in ((92, 338), (118, 322), (146, 322), (168, 340)):
        circle(d, cx, cy, 13, PINK, width=4)

    # front legs planted innocently; right paw is coffee-stained
    ellipse(d, (268, 700, 352, 895), ORANGE)
    ellipse(d, (398, 700, 482, 895), ORANGE)
    ellipse(d, (252, 838, 368, 905), ORANGE_L)        # left foot
    ellipse(d, (382, 838, 498, 905), ORANGE_L)        # right foot (the culprit)
    for x in (292, 322):
        line(d, [(x, 862), (x, 892)], fill=INK, width=5)
    # coffee stain soaking the right paw -- caught red-handed
    blob = [(410, 852), (445, 838), (482, 850), (495, 878), (470, 900),
            (430, 902), (402, 885), (398, 865)]
    poly(d, blob, COFFEE, outline=COFFEE_D, width=4)
    circle(d, 448, 868, 9, COFFEE_L, outline=None)
    circle(d, 472, 888, 6, COFFEE_L, outline=None)
    line(d, [(452, 895), (452, 918)], fill=COFFEE, width=8)   # drip off the paw
    circle(d, 452, 924, 7, COFFEE, outline=None)

    # ---- head ----
    # flattened airplane ears, sticking out sideways
    poly(d, [(235, 215), (62, 268), (205, 345)], ORANGE)
    poly(d, [(218, 245), (112, 272), (205, 318)], PINK, width=4)
    poly(d, [(515, 215), (688, 268), (545, 345)], ORANGE)
    poly(d, [(532, 245), (638, 272), (545, 318)], PINK, width=4)

    circle(d, 375, 360, 198, ORANGE)
    # forehead tabby stripes
    for x, tilt in ((300, -14), (345, -5), (390, 4), (435, 13)):
        line(d, [(x, 178), (x + tilt, 238)], fill=ORANGE_D, width=14)
    # cheek stripes
    for sx, sy, ex, ey in ((195, 400, 255, 412), (200, 452, 258, 452),
                           (555, 400, 495, 412), (550, 452, 492, 452)):
        line(d, [(sx, sy), (ex, ey)], fill=ORANGE_D, width=12)

    # cream muzzle
    ellipse(d, (262, 408, 488, 545), CREAM, outline=None)

    # worried brows: inner ends raised high
    line(d, [(228, 300), (322, 262)], fill=INK, width=13)
    line(d, [(522, 300), (428, 262)], fill=INK, width=13)

    # big eyes, pupils slid hard sideways toward the mug
    for cx in (292, 458):
        ellipse(d, (cx - 52, 300, cx + 52, 412), (255, 255, 255), width=7)
    for cx in (292, 458):
        px, py = cx + 30, 368            # looking right + down at the spill
        circle(d, px, py, 25, INK, outline=None)
        circle(d, px + 9, py - 10, 8, (255, 255, 255), outline=None)
        circle(d, px - 8, py + 10, 4, (255, 255, 255), outline=None)
    # upper lids pressing down (shifty)
    arc(d, (240, 292, 344, 380), 180, 360, fill=ORANGE_D, width=16)
    arc(d, (406, 292, 510, 380), 180, 360, fill=ORANGE_D, width=16)

    # nose + guilty grimace of clenched teeth
    poly(d, [(352, 438), (398, 438), (375, 466)], PINK, width=5)
    line(d, [(375, 466), (375, 482)], fill=INK, width=6)
    d.rounded_rectangle(box(308, 484, 442, 532), radius=s(20),
                        fill=(255, 255, 255), outline=INK, width=s(6))
    for x in (342, 375, 408):
        line(d, [(x, 490), (x, 526)], fill=INK, width=4)
    line(d, [(308, 508), (442, 508)], fill=INK, width=4)

    # whiskers, drooping
    for sx, sy, ex, ey in ((268, 452, 150, 432), (264, 482, 152, 492),
                           (482, 452, 600, 432), (486, 482, 598, 492)):
        line(d, [(sx, sy), ((sx + ex) / 2, (sy + ey) / 2 + 12), (ex, ey)],
             fill=INK, width=5)

    # sweat drops flying off
    sweat_drop(d, 168, 185, 1.0)
    sweat_drop(d, 600, 165, 1.15)
    sweat_drop(d, 640, 300, 0.8)


def draw_spill_and_mug(d):
    # coffee pool, big and glossy
    ellipse(d, (592, 775, 985, 918), COFFEE, outline=COFFEE_D, width=6)
    ellipse(d, (645, 800, 905, 895), COFFEE_L, outline=None)
    ellipse(d, (680, 818, 850, 878), COFFEE, outline=None)
    arc(d, (655, 805, 820, 880), 150, 235, fill=(215, 165, 115), width=10)
    # splash droplets
    for cx, cy, r in ((560, 745, 13), (620, 720, 9), (955, 745, 11),
                      (990, 800, 8), (575, 820, 10)):
        circle(d, cx, cy, r, COFFEE, outline=COFFEE_D, width=3)

    # stream pouring from the mug mouth into the pool
    poly(d, [(668, 742), (712, 728), (742, 812), (688, 828)], COFFEE,
         outline=COFFEE_D, width=4)

    # tipped-over red mug, lying on its side, mouth facing the cat
    # handle loop sticking up from the top side of the fallen mug
    arc(d, (758, 538, 886, 782), 180, 360, fill=INK, width=36)
    arc(d, (758, 538, 886, 782), 180, 360, fill=RED_D, width=23)
    # body: a lying cylinder
    d.rounded_rectangle(box(668, 640, 905, 800), radius=s(46),
                        fill=RED, outline=INK, width=s(7))
    # base end (right)
    ellipse(d, (848, 640, 908, 800), RED_D)
    ellipse(d, (868, 678, 898, 762), RED, width=4)
    # mouth opening (left) with coffee still inside
    ellipse(d, (640, 632, 722, 808), (255, 244, 230))
    ellipse(d, (656, 652, 712, 788), COFFEE_D, width=5)
    ellipse(d, (664, 690, 704, 780), COFFEE, outline=None)
    arc(d, (664, 672, 706, 760), 120, 230, fill=COFFEE_L, width=8)
    # white stripe + highlight on the body
    line(d, [(748, 648), (748, 792)], fill=(255, 240, 225), width=16)
    line(d, [(790, 660), (855, 660)], fill=(255, 160, 150), width=13)

    # spoon flung onto the table
    line(d, [(585, 905), (690, 862)], fill=(190, 198, 205), width=13)
    line(d, [(585, 905), (690, 862)], fill=INK, width=3)
    ellipse(d, (682, 828, 752, 878), (205, 213, 220))
    ellipse(d, (696, 840, 738, 866), (160, 170, 180), width=3)
    circle(d, 716, 852, 8, COFFEE, outline=None)

    # gentle steam curls rising from the mug mouth and the hot spill
    for x0, y0, hgt in ((672, 625, 105), (715, 620, 85), (938, 785, 115)):
        swirl = []
        for i in range(41):
            t = i / 40
            swirl.append((x0 + 15 * math.sin(t * math.pi * 1.6), y0 - hgt * t))
        line(d, swirl, fill=(255, 252, 245), width=10)


def draw_caption(d):
    d.rectangle(box(0, 934, W, H), fill=INK)
    line(d, [(0, 934), (W, 934)], fill=COFFEE_L, width=5)
    text = "\u201cI was nowhere near it.\u201d"
    font = None
    for cand in (FONT,
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                 "/usr/local/lib/python3.13/site-packages/matplotlib/mpl-data/fonts/ttf/DejaVuSans-Bold.ttf"):
        try:
            font = ImageFont.truetype(cand, s(54))
            break
        except OSError:
            continue
    if font is None:
        try:
            font = ImageFont.load_default(size=s(54))
        except TypeError:
            font = ImageFont.load_default()
    tw = d.textlength(text, font=font)
    d.text(((s(W) - tw) / 2, s(950)), text, font=font, fill=(255, 240, 220))
    paw_print(d, 92, 982, 0.62, angle=-18, fill=(255, 190, 120))
    paw_print(d, 932, 982, 0.62, angle=18, fill=(255, 190, 120))


def main():
    img = Image.new("RGB", (s(W), s(H)), WALL)
    d = ImageDraw.Draw(img)
    draw_background(d, img)
    d = ImageDraw.Draw(img)
    draw_spill_and_mug(d)      # spill under the cat's stained paw edge
    draw_cat(d)
    # coffee paw prints on the placemat: a trail from the pool
    # straight to the cat's stained paw, sealing the evidence
    paw_print(d, 552, 882, 1.0, angle=-80)
    draw_caption(d)

    out = img.resize((W, H), Image.LANCZOS)
    target = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
        out.save(target, "PNG", optimize=True)
    except OSError:
        target = os.path.join(os.getcwd(), "entry.png")
        out.save(target, "PNG", optimize=True)
    print(f"wrote {target} ({os.path.getsize(target)} bytes)")


if __name__ == "__main__":
    main()
