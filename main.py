#!/usr/bin/env python3
"""Sofa Fluff Denial: a proud golden retriever, one exploded cushion,
exactly 47 fluff clouds, and zero confessions.

Pure standard library (no PIL): a tiny software rasterizer draws the
scene into an RGB buffer and a hand-rolled PNG encoder (zlib + struct)
writes entry.png, 1024x1024, to $MAKEFUN_OUTPUT_DIR, else /output.
Deterministic: every scatter uses a fixed seed.
"""

import math
import os
import random
import struct
import zlib

W = H = 1024

# ---------------------------------------------------------------- palette
WALL = (243, 226, 194)
WALL_D = (232, 208, 168)
FLOOR = (176, 122, 74)
FLOOR_D = (150, 100, 58)
RUG = (178, 58, 58)
RUG_D = (140, 40, 44)
SOFA = (46, 125, 116)
SOFA_L = (63, 152, 140)
SOFA_D = (29, 79, 74)
PILLOW = (232, 169, 78)
HOLE = (38, 30, 28)
GOLD = (232, 169, 78)
GOLD_L = (247, 208, 138)
GOLD_D = (196, 123, 45)
CREAM = (255, 241, 214)
FLUFF = (255, 253, 245)
FLUFF_SH = (217, 205, 184)
INK = (52, 38, 30)
RED = (190, 48, 48)
WHITE = (255, 255, 255)
SHADOW = (128, 92, 62)

BUF = bytearray(W * H * 3)


def _span(y, x0, x1, color):
    """Fill one horizontal run, clipped to the canvas."""
    if y < 0 or y >= H:
        return
    x0 = max(0, int(math.ceil(x0)))
    x1 = min(W - 1, int(math.floor(x1)))
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    BUF[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)


def rect(x0, y0, x1, y1, color):
    for y in range(int(y0), int(y1) + 1):
        _span(y, x0, x1, color)


def ellipse(cx, cy, rx, ry, color):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(y, cx - dx, cx + dx, color)


def ellipse_ring(cx, cy, rx, ry, width, color):
    """Outline by painting the outer ellipse then re-cutting is not
    possible over art, so paint only the ring spans per row."""
    irx, iry = rx - width, ry - width
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        ti = (y - cy) / iry if iry > 0 else 2
        if abs(ti) >= 1:
            _span(y, cx - dx, cx + dx, color)
        else:
            di = irx * math.sqrt(1 - ti * ti)
            _span(y, cx - dx, cx - di, color)
            _span(y, cx + di, cx + dx, color)


def disc(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def rrect(x0, y0, x1, y1, r, color):
    for y in range(int(y0), int(y1) + 1):
        if y < y0 + r:
            dy = (y0 + r) - y
        elif y > y1 - r:
            dy = y - (y1 - r)
        else:
            dy = 0
        inset = r - math.sqrt(max(0.0, r * r - dy * dy)) if dy else 0
        _span(y, x0 + inset, x1 - inset, color)


def rrect_outline(x0, y0, x1, y1, r, width, color):
    # ring = outer rounded rect minus inner, painted row by row
    for y in range(int(y0), int(y1) + 1):
        def span_of(ax0, ay0, ax1, ay1, ar):
            if y < ay0 or y > ay1:
                return None
            if y < ay0 + ar:
                dy = (ay0 + ar) - y
            elif y > ay1 - ar:
                dy = y - (ay1 - ar)
            else:
                dy = 0
            inset = ar - math.sqrt(max(0.0, ar * ar - dy * dy)) if dy else 0
            return ax0 + inset, ax1 - inset
        outer = span_of(x0, y0, x1, y1, r)
        inner = span_of(x0 + width, y0 + width, x1 - width, y1 - width,
                        max(1, r - width))
        if outer is None:
            continue
        if inner is None:
            _span(y, outer[0], outer[1], color)
        else:
            _span(y, outer[0], inner[0], color)
            _span(y, inner[1], outer[1], color)


def polygon(points, color):
    ys = [p[1] for p in points]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, xs[i], xs[i + 1], color)


def line(x0, y0, x1, y1, width, color):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0)))
    for i in range(steps + 1):
        t = i / steps
        disc(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width / 2, color)


def polyline(points, width, color):
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        line(x0, y0, x1, y1, width, color)


def arc(cx, cy, rx, ry, a0, a1, width, color):
    """Angles in degrees, PIL convention: 0 = east, growing clockwise."""
    steps = max(8, int(abs(a1 - a0) * max(rx, ry) / 28))
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], width, color)
        prev = p


# ---------------------------------------------------------------- text
# 5x7 bitmap glyphs, rows top to bottom, '#' = ink.
GLYPHS = {
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", ".#.#."],
    "h": ["#....", "#....", "#.##.", "##..#", "#...#", "#...#", "#...#"],
    "a": [".....", ".....", ".###.", "....#", ".####", "#...#", ".####"],
    "t": ["..#..", "..#..", ".###.", "..#..", "..#..", "..#..", "...##"],
    "c": [".....", ".....", ".####", "#....", "#....", "#....", ".####"],
    "u": [".....", ".....", "#...#", "#...#", "#...#", "#..##", ".##.#"],
    "s": [".....", ".....", ".####", "#....", ".###.", "....#", "####."],
    "i": ["..#..", ".....", ".##..", "..#..", "..#..", "..#..", ".###."],
    "o": [".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###."],
    "n": [".....", ".....", "#.##.", "##..#", "#...#", "#...#", "#...#"],
    "?": [".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "7": ["#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."],
    "f": ["...##", "..#..", ".###.", "..#..", "..#..", "..#..", "..#.."],
    "l": [".##..", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "d": ["....#", "....#", ".####", "#...#", "#...#", "#...#", ".####"],
    ".": [".....", ".....", ".....", ".....", ".....", ".....", ".##.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "e": [".....", ".....", ".###.", "#...#", "#####", "#....", ".###."],
    "r": [".....", ".....", "#.##.", "##..#", "#....", "#....", "#...."],
    " ": ["....."] * 7,
}


def text(cx, cy, s, scale, color):
    """Centered bitmap text; scale = pixels per glyph cell."""
    w = len(s) * 6 * scale - scale
    x = cx - w / 2
    y = cy - 7 * scale / 2
    for ch in s:
        glyph = GLYPHS[ch]
        for row_i, row in enumerate(glyph):
            for col_i, cell in enumerate(row):
                if cell == "#":
                    rect(x + col_i * scale, y + row_i * scale,
                         x + (col_i + 1) * scale - 1,
                         y + (row_i + 1) * scale - 1, color)
        x += 6 * scale


# ---------------------------------------------------------------- fluff
def fluff_cloud(cx, cy, r):
    """One countable cloud: a cluster of overlapping puffs."""
    ellipse(cx, cy + r * 0.62, r * 0.8, r * 0.14, SHADOW)
    puffs = [(0.0, 0.0, 0.62), (-0.55, 0.14, 0.46), (0.55, 0.14, 0.46),
             (-0.30, -0.34, 0.44), (0.32, -0.32, 0.42), (0.0, 0.30, 0.48)]
    for dx, dy, rr in puffs:                       # outline pass
        disc(cx + dx * r, cy + dy * r, rr * r + 2.5, FLUFF_SH)
    for dx, dy, rr in puffs:                       # fill pass
        disc(cx + dx * r, cy + dy * r, rr * r, FLUFF)
    arc(cx - r * 0.02, cy - r * 0.16, r * 0.32, r * 0.26, 190, 330, 4, WHITE)
    arc(cx + r * 0.02, cy + r * 0.08, r * 0.18, r * 0.18, 20, 300, 2.5,
        FLUFF_SH)


def fluff_positions():
    """Exactly 47 clouds: 44 scattered + wig + cheek + paw specials."""
    rng = random.Random(47)
    specials = [(452, 262, 56),      # the wig, worn with pride
                (596, 512, 24),      # stuck to his cheek
                (612, 902, 30)]      # caught under one paw
    placed = [(x, y) for x, y, _ in specials]
    clouds = []
    guard = 0
    while len(clouds) < 44 and guard < 20000:
        guard += 1
        zone = rng.random()
        if zone < 0.42:        # burst around the ripped cushion
            ang = rng.uniform(0, math.tau)
            rad = rng.uniform(70, 330)
            x = 742 + math.cos(ang) * rad
            y = 498 + math.sin(ang) * rad * 0.82
        elif zone < 0.78:      # settled on floor / rug / seat
            x = rng.uniform(45, 979)
            y = rng.uniform(640, 945)
        else:                  # still airborne, anywhere
            x = rng.uniform(45, 979)
            y = rng.uniform(185, 640)
        if not (38 <= x <= 986 and 175 <= y <= 948):
            continue
        if ((x - 512) / 185) ** 2 + ((y - 430) / 175) ** 2 < 1.0:
            continue
        if x < 440 and y < 205:
            continue
        if all((x - px) ** 2 + (y - py) ** 2 > 64 ** 2 for px, py in placed):
            r = rng.uniform(24, 44) * (1.18 if y > 760 else 1.0)
            clouds.append((x, y, r))
            placed.append((x, y))
    assert len(clouds) + len(specials) == 47, len(clouds)
    return clouds, specials


# ---------------------------------------------------------------- room
def draw_room():
    rect(0, 0, W - 1, 712, WALL)
    for x in range(32, W, 64):
        rect(x, 0, x + 18, 712, WALL_D)
    rect(0, 688, W - 1, 716, (214, 188, 150))
    rect(0, 716, W - 1, H - 1, FLOOR)
    for i, y in enumerate(range(748, H, 52)):
        line(0, y, W, y, 3, FLOOR_D)
        for x in range((i * 173) % 340, W, 340):
            line(x, y, x, y + 52, 3, FLOOR_D)
    ellipse(512, 887, 420, 105, RUG)
    ellipse(512, 887, 384, 81, RUG_D)
    ellipse(512, 887, 344, 59, RUG)
    # crooked picture of the sofa in happier times (top right, tilted
    # by drawing its frame as a slanted polygon)
    tilt = 14
    polygon([(726, 58 + tilt), (946, 58 - tilt), (946, 238 - tilt),
             (726, 238 + tilt)], (120, 82, 50))
    polygon([(744, 76 + tilt), (928, 76 - tilt), (928, 220 - tilt),
             (744, 220 + tilt)], (196, 226, 222))
    rrect(772, 128, 900, 188, 16, SOFA)
    rrect_outline(772, 128, 900, 188, 16, 4, SOFA_D)
    rrect(756, 150, 796, 202, 12, SOFA_L)
    rrect(876, 150, 916, 202, 12, SOFA_L)
    disc(837, 106, 15, RED)                        # little heart
    disc(855, 106, 15, RED)
    polygon([(824, 108), (868, 108), (846, 140)], RED)


def draw_sofa():
    for x in (150, 838):
        rrect(x, 786, x + 34, 848, 8, (96, 62, 38))
        rrect_outline(x, 786, x + 34, 848, 8, 4, INK)
    rrect(118, 332, 906, 668, 54, SOFA)
    rrect_outline(118, 332, 906, 668, 54, 7, SOFA_D)
    rrect(146, 358, 878, 640, 42, SOFA_L)
    for x0 in (176, 522):
        rrect(x0, 384, x0 + 326, 624, 36, SOFA)
        rrect_outline(x0, 384, x0 + 326, 624, 36, 5, SOFA_D)
        for bx in (x0 + 82, x0 + 163, x0 + 244):
            for by in (452, 540):
                disc(bx, by, 8, SOFA_D)
    rrect(118, 624, 906, 806, 34, SOFA)
    rrect_outline(118, 624, 906, 806, 34, 7, SOFA_D)
    rrect(196, 600, 500, 716, 30, SOFA_L)
    rrect_outline(196, 600, 500, 716, 30, 5, SOFA_D)
    rrect(524, 600, 828, 716, 30, SOFA_L)
    rrect_outline(524, 600, 828, 716, 30, 5, SOFA_D)
    # jagged rip blown open in the right back cushion
    rip = [(676, 452), (716, 424), (740, 458), (786, 432), (800, 474),
           (842, 486), (812, 516), (838, 550), (784, 548), (758, 584),
           (724, 546), (684, 568), (680, 516), (646, 500)]
    polygon(rip, HOLE)
    polyline(rip + [rip[0]], 5, SOFA_D)
    for x0, y0, x1, y1 in ((724, 486, 694, 438), (764, 492, 780, 430),
                           (736, 520, 712, 572), (790, 516, 830, 552)):
        polyline([(x0, y0), ((x0 + x1) / 2 + 12, (y0 + y1) / 2), (x1, y1)],
                 7, FLUFF)
    tear = [(700, 636), (742, 620), (770, 646), (812, 640), (796, 674),
            (816, 696), (758, 694), (730, 712), (706, 680), (676, 664)]
    polygon(tear, HOLE)
    polyline(tear + [tear[0]], 4, SOFA_D)
    for x0 in (66, 810):
        rrect(x0, 472, x0 + 148, 798, 48, SOFA)
        rrect_outline(x0, 472, x0 + 148, 798, 48, 7, SOFA_D)
        ellipse(x0 + 74, 524, 56, 36, SOFA_L)
    # mustard throw pillow knocked sideways, paw print on it
    polygon([(210, 500), (372, 540), (342, 696), (180, 656)], PILLOW)
    polyline([(210, 500), (372, 540), (342, 696), (180, 656), (210, 500)],
             5, GOLD_D)
    ellipse(276, 608, 22, 20, GOLD_D)
    for dx, dy in ((-38, -22), (-13, -34), (14, -34), (38, -20)):
        ellipse(276 + dx, 600 + dy, 11, 14, GOLD_D)


def burst_lines():
    cx, cy = 742, 498
    for ang_deg, r0, r1 in ((-150, 120, 168), (-115, 128, 182),
                            (-78, 122, 170), (-40, 130, 184),
                            (-8, 126, 172), (28, 118, 160),
                            (150, 116, 156), (112, 124, 166)):
        a = math.radians(ang_deg)
        line(cx + math.cos(a) * r0, cy + math.sin(a) * r0 * 0.8,
             cx + math.cos(a) * r1, cy + math.sin(a) * r1 * 0.8,
             9, (240, 178, 60))


# ---------------------------------------------------------------- dog
def draw_dog():
    ellipse(515, 918, 197, 34, (110, 58, 42))
    # tail curling up on his left, cream tip, mid-wag
    arc(701, 770, 105, 130, -84, 96, 46, GOLD_D)
    arc(701, 770, 105, 130, -84, 40, 34, GOLD)
    ellipse(763, 646, 29, 28, CREAM)
    ellipse_ring(763, 646, 29, 28, 4, GOLD_D)
    # haunches + sitting body, chest out
    ellipse(396, 802, 96, 114, GOLD)
    ellipse_ring(396, 802, 96, 114, 6, GOLD_D)
    ellipse(628, 802, 96, 114, GOLD)
    ellipse_ring(628, 802, 96, 114, 6, GOLD_D)
    ellipse(512, 725, 168, 193, GOLD)
    ellipse_ring(512, 725, 168, 193, 6, GOLD_D)
    ellipse(512, 734, 96, 150, CREAM)
    for i in range(5):
        y = 640 + i * 46
        polyline([(452, y), (512, y + 30), (572, y)], 7, (240, 214, 168))
    for cx in (352, 672):
        ellipse(cx, 898, 74, 36, GOLD_L)
        ellipse_ring(cx, 898, 74, 36, 5, GOLD_D)
        for dx in (-34, 0, 34):
            line(cx + dx, 884, cx + dx, 916, 4, GOLD_D)
    for x0 in (428, 542):
        rrect(x0, 690, x0 + 56, 906, 26, GOLD)
        rrect_outline(x0, 690, x0 + 56, 906, 26, 5, GOLD_D)
        ellipse(x0 + 28, 897, 40, 35, GOLD_L)
        ellipse_ring(x0 + 28, 897, 40, 35, 5, GOLD_D)
        for dx in (14, 40):
            line(x0 + dx, 884, x0 + dx, 914, 4, GOLD_D)
    # collar + tag
    arc(512, 580, 108, 68, 18, 162, 30, RED)
    disc(512, 638, 26, (246, 196, 76))
    ellipse_ring(512, 638, 26, 26, 4, GOLD_D)
    text(512, 640, "?", 4, INK)

    # ---- head: ears, skull, muzzle, the denial face
    ellipse(372, 448, 59, 126, GOLD_D)
    ellipse_ring(372, 448, 59, 126, 5, INK)
    ellipse(652, 448, 59, 126, GOLD_D)
    ellipse_ring(652, 448, 59, 126, 5, INK)
    ellipse(382, 470, 33, 95, (170, 102, 40))
    ellipse(642, 470, 33, 95, (170, 102, 40))
    ellipse(512, 432, 154, 140, GOLD)
    ellipse_ring(512, 432, 154, 140, 6, GOLD_D)
    ellipse(512, 394, 120, 76, GOLD_L)
    ellipse(512, 502, 124, 82, CREAM)
    ellipse(512, 502, 84, 64, (255, 248, 232))
    ellipse_ring(512, 502, 84, 64, 3, (230, 200, 160))
    # nose, high and unbothered
    rrect(466, 446, 558, 506, 26, (58, 42, 38))
    rrect_outline(466, 446, 558, 506, 26, 4, INK)
    ellipse(503, 467, 19, 11, (120, 96, 88))
    line(512, 506, 512, 528, 5, INK)
    # smug sideways mouth + tongue tip
    arc(509, 528, 39, 28, 18, 128, 6, INK)
    arc(546, 527, 34, 21, 300, 78, 6, INK)
    ellipse(566, 542, 26, 20, (244, 140, 150))
    ellipse_ring(566, 542, 26, 20, 4, INK)
    line(566, 530, 566, 552, 4, (214, 100, 114))
    # eyes glancing sideways at the wreckage, brows raised
    for cx in (448, 576):
        ellipse(cx, 412, 37, 34, WHITE)
        ellipse_ring(cx, 412, 37, 34, 5, INK)
        ellipse(cx + 18, 412, 16, 22, (52, 36, 28))
        disc(cx + 22, 403, 6, WHITE)
        arc(cx, 399, 40, 31, 196, 336, 7, INK)
        arc(cx, 361, 44, 31, 205, 335, 10, GOLD_D)
    for x, y in ((436, 492), (456, 504), (588, 492), (568, 504)):
        disc(x, y, 4, GOLD_D)
    ellipse(417, 498, 31, 20, (248, 186, 152))     # blush
    ellipse(607, 498, 31, 20, (248, 186, 152))


def draw_bubble():
    polygon([(330, 150), (404, 128), (414, 252)], WHITE)
    polyline([(330, 150), (414, 252)], 5, INK)
    polyline([(404, 128), (414, 252)], 5, INK)
    rrect(24, 34, 424, 172, 42, WHITE)
    rrect_outline(24, 34, 424, 172, 42, 6, INK)
    text(224, 104, "What cushion?", 5, INK)


def draw_caption():
    rect(0, 952, W - 1, H - 1, INK)
    text(512, 989, "47 fluff clouds. Zero confessions.", 4, CREAM)


# ---------------------------------------------------------------- png
def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)                              # filter: none
        raw += BUF[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    os.chmod(path, 0o644)
    return len(png)


def main():
    rect(0, 0, W - 1, H - 1, WALL)
    draw_room()
    draw_sofa()
    burst_lines()
    clouds, specials = fluff_positions()
    for x, y, r in sorted(clouds, key=lambda c: c[1]):
        fluff_cloud(x, y, r)
    draw_dog()
    for x, y, r in specials:            # wig, cheek, paw: worn, not confessed
        fluff_cloud(x, y, r)
    draw_bubble()
    draw_caption()
    rrect_outline(4, 4, W - 5, H - 5, 6, 8, INK)

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "entry.png")
    size = write_png(out)
    print(f"wrote {out} ({size} bytes, 47 fluff clouds)")


if __name__ == "__main__":
    main()
