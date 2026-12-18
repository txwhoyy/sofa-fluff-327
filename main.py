#!/usr/bin/env python3
"""Sofa Fluff Denial: a proud golden retriever, one exploded cushion,
exactly 47 fluff clouds, and zero confessions.

Drawn programmatically with PIL at 2x and downscaled to 1024x1024.
Writes entry.png to $MAKEFUN_OUTPUT_DIR, else /output.
"""

import math
import os
import random

from PIL import Image, ImageDraw, ImageFont

S = 2                      # supersample factor
W = H = 1024


def sc(v):
    return int(round(v * S))


def box(x0, y0, x1, y1):
    return [sc(x0), sc(y0), sc(x1), sc(y1)]


def pts(seq):
    return [(sc(x), sc(y)) for x, y in seq]


# ---------------------------------------------------------------- palette
WALL      = (243, 226, 194)
WALL_D    = (232, 208, 168)
FLOOR     = (176, 122, 74)
FLOOR_D   = (150, 100, 58)
RUG       = (178, 58, 58)
RUG_D     = (140, 40, 44)
SOFA      = (46, 125, 116)
SOFA_L    = (63, 152, 140)
SOFA_D    = (29, 79, 74)
PILLOW    = (232, 169, 78)
HOLE      = (38, 30, 28)
GOLD      = (232, 169, 78)
GOLD_L    = (247, 208, 138)
GOLD_D    = (196, 123, 45)
CREAM     = (255, 241, 214)
FLUFF     = (255, 253, 245)
FLUFF_SH  = (217, 205, 184)
INK       = (52, 38, 30)
RED       = (190, 48, 48)
WHITE     = (255, 255, 255)


def font(size):
    for path in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    ):
        try:
            return ImageFont.truetype(path, sc(size))
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=sc(size))
    except TypeError:
        return ImageFont.load_default()


def rrect(d, x0, y0, x1, y1, r, **kw):
    d.rounded_rectangle(box(x0, y0, x1, y1), radius=sc(r), **kw)


def ell(d, x0, y0, x1, y1, **kw):
    d.ellipse(box(x0, y0, x1, y1), **kw)


def line(d, seq, fill, width):
    d.line(pts(seq), fill=fill, width=sc(width), joint="curve")


def arc(d, x0, y0, x1, y1, a0, a1, fill, width):
    d.arc(box(x0, y0, x1, y1), a0, a1, fill=fill, width=sc(width))


# ---------------------------------------------------------------- fluff
def fluff_cloud(d, cx, cy, r, rng, shadow=True):
    """One countable cloud: a cluster of overlapping puffs."""
    if shadow:
        ell(d, cx - r * 0.8, cy + r * 0.5, cx + r * 0.8, cy + r * 0.74,
            fill=(120, 90, 60, 70))
    puffs = [(0.0, 0.0, 0.62), (-0.55, 0.14, 0.46), (0.55, 0.14, 0.46),
             (-0.30, -0.34, 0.44), (0.32, -0.32, 0.42), (0.0, 0.30, 0.48)]
    for dx, dy, rr in puffs:
        px, py, pr = cx + dx * r, cy + dy * r, rr * r
        ell(d, px - pr, py - pr, px + pr, py + pr,
            fill=FLUFF, outline=FLUFF_SH, width=sc(2.5))
    # soft top highlight + one curl so each cloud reads as stuffing
    arc(d, cx - r * 0.34, cy - r * 0.42, cx + r * 0.30, cy + r * 0.10,
        190, 330, fill=WHITE, width=4)
    arc(d, cx - r * 0.16, cy - r * 0.10, cx + r * 0.20, cy + r * 0.26,
        20, 300, fill=FLUFF_SH, width=2.5)


def fluff_positions():
    """Exactly 47 clouds: 44 scattered + wig + nose + paw specials."""
    rng = random.Random(47)
    specials = [(452, 262, 56),      # the wig, worn with pride
                (596, 512, 24),      # stuck to his cheek
                (612, 902, 30)]      # caught under one paw
    placed = [(x, y) for x, y, _ in specials]
    clouds = []
    guard = 0
    while len(clouds) < 44 and guard < 20000:
        guard += 1
        # bias the scatter toward the torn cushion (right) and the floor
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
        # keep the face and the speech bubble clear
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
def draw_room(d):
    d.rectangle(box(0, 0, W, 712), fill=WALL)
    # faint wallpaper stripes
    for x in range(32, W, 64):
        d.rectangle(box(x, 0, x + 18, 712), fill=WALL_D)
    d.rectangle(box(0, 688, W, 716), fill=(214, 188, 150))     # baseboard
    d.rectangle(box(0, 716, W, H), fill=FLOOR)
    for i, y in enumerate(range(748, H, 52)):                  # planks
        line(d, [(0, y), (W, y)], FLOOR_D, 3)
        for x in range((i * 173) % 340, W, 340):
            line(d, [(x, y), (x, y + 52)], FLOOR_D, 3)
    # rug
    ell(d, 92, 782, 932, 992, fill=RUG)
    ell(d, 128, 806, 896, 968, fill=RUG_D)
    ell(d, 168, 828, 856, 946, fill=RUG)
    # crooked picture of the sofa in happier times (top right)
    pic = Image.new("RGBA", (sc(W), sc(H)), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pic)
    rrect(pd, 726, 58, 946, 238, 10, fill=(120, 82, 50), outline=INK, width=sc(5))
    rrect(pd, 744, 76, 928, 220, 6, fill=(196, 226, 222))
    rrect(pd, 772, 128, 900, 188, 16, fill=SOFA, outline=SOFA_D, width=sc(4))
    rrect(pd, 756, 150, 796, 202, 12, fill=SOFA_L, outline=SOFA_D, width=sc(4))
    rrect(pd, 876, 150, 916, 202, 12, fill=SOFA_L, outline=SOFA_D, width=sc(4))
    ell(pd, 822, 92, 852, 120, fill=RED)                       # little heart
    ell(pd, 840, 92, 870, 120, fill=RED)
    pd.polygon(pts([(824, 108), (868, 108), (846, 140)]), fill=RED)
    return pic.rotate(6, resample=Image.BICUBIC, center=(sc(836), sc(148)))


def draw_sofa(d):
    # legs
    for x in (150, 838):
        rrect(d, x, 786, x + 34, 848, 8, fill=(96, 62, 38), outline=INK, width=sc(4))
    # back
    rrect(d, 118, 332, 906, 668, 54, fill=SOFA, outline=SOFA_D, width=sc(7))
    rrect(d, 146, 358, 878, 640, 42, fill=SOFA_L)
    # back cushions with tuft buttons
    for x0 in (176, 522):
        rrect(d, x0, 384, x0 + 326, 624, 36, fill=SOFA,
              outline=SOFA_D, width=sc(5))
        for bx in (x0 + 82, x0 + 163, x0 + 244):
            for by in (452, 540):
                ell(d, bx - 8, by - 8, bx + 8, by + 8, fill=SOFA_D)
    # seat base
    rrect(d, 118, 624, 906, 806, 34, fill=SOFA, outline=SOFA_D, width=sc(7))
    # left seat cushion: intact, smug. right seat cushion: the victim.
    rrect(d, 196, 600, 500, 716, 30, fill=SOFA_L, outline=SOFA_D, width=sc(5))
    rrect(d, 524, 600, 828, 716, 30, fill=SOFA_L, outline=SOFA_D, width=sc(5))
    # jagged rip blown open in the right back cushion, stuffing escaping;
    # placed high and right so it reads beside the dog, not behind him
    rip = [(676, 452), (716, 424), (740, 458), (786, 432), (800, 474),
           (842, 486), (812, 516), (838, 550), (784, 548), (758, 584),
           (724, 546), (684, 568), (680, 516), (646, 500)]
    d.polygon(pts(rip), fill=HOLE, outline=SOFA_D)
    line(d, pts(rip) + [pts(rip)[0]], SOFA_D, 5)
    for x0, y0, x1, y1 in ((724, 486, 694, 438), (764, 492, 780, 430),
                           (736, 520, 712, 572), (790, 516, 830, 552)):
        line(d, [(x0, y0), ((x0 + x1) / 2 + 12, (y0 + y1) / 2), (x1, y1)],
             FLUFF, 7)
    # a second, smaller tear in the seat cushion below it
    tear = [(700, 636), (742, 620), (770, 646), (812, 640), (796, 674),
            (816, 696), (758, 694), (730, 712), (706, 680), (676, 664)]
    d.polygon(pts(tear), fill=HOLE, outline=SOFA_D)
    line(d, pts(tear) + [pts(tear)[0]], SOFA_D, 4)
    # arms
    rrect(d, 66, 472, 214, 798, 48, fill=SOFA, outline=SOFA_D, width=sc(7))
    rrect(d, 810, 472, 958, 798, 48, fill=SOFA, outline=SOFA_D, width=sc(7))
    ell(d, 84, 488, 196, 560, fill=SOFA_L)
    ell(d, 828, 488, 940, 560, fill=SOFA_L)
    # mustard throw pillow, knocked sideways on the left, paw print on it
    pil = Image.new("RGBA", (sc(W), sc(H)), (0, 0, 0, 0))
    pp = ImageDraw.Draw(pil)
    rrect(pp, 196, 520, 356, 676, 34, fill=PILLOW, outline=GOLD_D, width=sc(5))
    ell(pp, 254, 588, 298, 628, fill=(196, 123, 45))
    for dx, dy in ((-38, -22), (-13, -34), (14, -34), (38, -20)):
        ell(pp, 276 + dx - 11, 600 + dy - 14, 276 + dx + 11, 600 + dy + 14,
            fill=(196, 123, 45))
    return pil.rotate(-14, resample=Image.BICUBIC, center=(sc(276), sc(598)))


def burst_lines(d):
    """Cartoon explosion ticks radiating from the rip."""
    cx, cy = 742, 498
    for ang_deg, r0, r1 in ((-150, 120, 168), (-115, 128, 182), (-78, 122, 170),
                            (-40, 130, 184), (-8, 126, 172), (28, 118, 160),
                            (150, 116, 156), (112, 124, 166)):
        a = math.radians(ang_deg)
        line(d, [(cx + math.cos(a) * r0, cy + math.sin(a) * r0 * 0.8),
                 (cx + math.cos(a) * r1, cy + math.sin(a) * r1 * 0.8)],
             (240, 178, 60), 9)


# ---------------------------------------------------------------- dog
def rotated_ellipse(cx, cy, w, h, angle, fill, outline=None, width=4):
    layer = Image.new("RGBA", (sc(W), sc(H)), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    kw = {"fill": fill}
    if outline:
        kw.update(outline=outline, width=sc(width))
    ell(ld, cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, **kw)
    return layer.rotate(angle, resample=Image.BICUBIC, center=(sc(cx), sc(cy)))


def draw_dog(img):
    d = ImageDraw.Draw(img, "RGBA")
    # shadow
    ell(d, 318, 884, 712, 952, fill=(90, 40, 30, 110))
    # tail curling up on his left, cream tip, mid-wag
    arc(d, 596, 640, 806, 900, -84, 96, fill=GOLD_D, width=46)
    arc(d, 596, 640, 806, 900, -84, 40, fill=GOLD, width=34)
    ell(d, 734, 618, 792, 674, fill=CREAM, outline=GOLD_D, width=sc(4))
    # haunches + sitting body (proud, chest out)
    ell(d, 300, 688, 492, 916, fill=GOLD, outline=GOLD_D, width=sc(6))
    ell(d, 532, 688, 724, 916, fill=GOLD, outline=GOLD_D, width=sc(6))
    ell(d, 344, 532, 680, 918, fill=GOLD, outline=GOLD_D, width=sc(6))
    ell(d, 416, 584, 608, 884, fill=CREAM)                      # chest
    for i in range(5):                                          # chest fluff zigzag
        y = 640 + i * 46
        line(d, [(452, y), (512, y + 30), (572, y)], (240, 214, 168), 7)
    # hind paws splayed
    for cx in (352, 672):
        ell(d, cx - 74, 862, cx + 74, 934, fill=GOLD_L,
            outline=GOLD_D, width=sc(5))
        for dx in (-34, 0, 34):
            line(d, [(cx + dx, 884), (cx + dx, 916)], GOLD_D, 4)
    # front legs ramrod straight, like a good boy at attention
    for x0 in (428, 542):
        rrect(d, x0, 690, x0 + 56, 906, 26, fill=GOLD,
              outline=GOLD_D, width=sc(5))
        ell(d, x0 - 12, 862, x0 + 68, 932, fill=GOLD_L,
            outline=GOLD_D, width=sc(5))
        for dx in (14, 40):
            line(d, [(x0 + dx, 884), (x0 + dx, 914)], GOLD_D, 4)
    # collar + tag
    arc(d, 404, 512, 620, 648, 18, 162, fill=RED, width=30)
    ell(d, 486, 612, 538, 664, fill=(246, 196, 76), outline=GOLD_D, width=sc(4))
    d.text((sc(512), sc(640)), "?", font=font(34), fill=INK, anchor="mm")

    # ---- head on its own layer, tilted with innocent pride
    head = Image.new("RGBA", (sc(W), sc(H)), (0, 0, 0, 0))
    hd = ImageDraw.Draw(head, "RGBA")
    head.alpha_composite(rotated_ellipse(372, 448, 118, 252, -16, GOLD_D, INK, 5))
    head.alpha_composite(rotated_ellipse(652, 448, 118, 252, 16, GOLD_D, INK, 5))
    head.alpha_composite(rotated_ellipse(382, 470, 66, 190, -16, (170, 102, 40)))
    head.alpha_composite(rotated_ellipse(642, 470, 66, 190, 16, (170, 102, 40)))
    ell(hd, 358, 292, 666, 572, fill=GOLD, outline=GOLD_D, width=sc(6))
    ell(hd, 392, 318, 632, 470, fill=GOLD_L)                   # forehead light
    # cheeks + muzzle
    ell(hd, 388, 420, 636, 584, fill=CREAM)
    ell(hd, 428, 438, 596, 566, fill=(255, 248, 232), outline=(230, 200, 160),
        width=sc(3))
    # nose, high and unbothered
    rrect(hd, 466, 446, 558, 506, 26, fill=(58, 42, 38), outline=INK, width=sc(4))
    ell(hd, 484, 456, 522, 478, fill=(120, 96, 88))
    line(hd, [(512, 506), (512, 528)], INK, 5)
    # smug little mouth, shifted sideways: the denial face
    arc(hd, 470, 500, 548, 556, 18, 128, fill=INK, width=6)
    arc(hd, 512, 506, 580, 548, 300, 78, fill=INK, width=6)
    ell(hd, 540, 522, 592, 562, fill=(244, 140, 150), outline=INK, width=sc(4))
    line(hd, [(566, 530), (566, 552)], (214, 100, 114), 4)     # tongue tip
    # eyes glancing sideways at the wreckage, brows raised in innocence
    for cx in (448, 576):
        ell(hd, cx - 37, 378, cx + 37, 446, fill=WHITE, outline=INK, width=sc(5))
        ell(hd, cx + 2, 390, cx + 34, 434, fill=(52, 36, 28))  # pupil, far right
        ell(hd, cx + 16, 396, cx + 28, 410, fill=WHITE)
        arc(hd, cx - 40, 368, cx + 40, 430, 196, 336, fill=INK, width=7)
        arc(hd, cx - 44, 330, cx + 44, 392, 205, 335, fill=GOLD_D, width=10)
    # freckles + blush
    for x, y in ((436, 492), (456, 504), (588, 492), (568, 504)):
        ell(hd, x - 4, y - 4, x + 4, y + 4, fill=GOLD_D)
    ell(hd, 386, 478, 448, 518, fill=(248, 186, 152))
    ell(hd, 576, 478, 638, 518, fill=(248, 186, 152))
    img.alpha_composite(head.rotate(4, resample=Image.BICUBIC,
                                    center=(sc(512), sc(440))))


def draw_bubble(d):
    # tail first, then the bubble over it
    d.polygon(pts([(330, 150), (404, 128), (414, 252)]),
              fill=WHITE, outline=INK)
    rrect(d, 24, 34, 424, 172, 42, fill=WHITE, outline=INK, width=sc(6))
    d.text((sc(224), sc(104)), "What cushion?", font=font(47),
           fill=INK, anchor="mm")


def draw_caption(d):
    d.rectangle(box(0, 952, W, H), fill=INK)
    d.text((sc(512), sc(989)), "47 fluff clouds.  Zero confessions.",
           font=font(40), fill=CREAM, anchor="mm")


def main():
    img = Image.new("RGBA", (sc(W), sc(H)), WALL + (255,))
    d = ImageDraw.Draw(img, "RGBA")
    img.alpha_composite(draw_room(d))
    d = ImageDraw.Draw(img, "RGBA")
    img.alpha_composite(draw_sofa(d))
    d = ImageDraw.Draw(img, "RGBA")
    burst_lines(d)

    clouds, specials = fluff_positions()
    rng = random.Random(7)
    for x, y, r in sorted(clouds, key=lambda c: c[1]):
        fluff_cloud(d, x, y, r, rng)

    draw_dog(img)
    d = ImageDraw.Draw(img, "RGBA")
    for x, y, r in specials:            # wig, cheek, paw: worn, not confessed
        fluff_cloud(d, x, y, r, rng)
    draw_bubble(d)
    draw_caption(d)
    d.rectangle(box(4, 4, W - 4, H - 4), outline=INK, width=sc(8))

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "entry.png")
    img.convert("RGB").resize((W, H), Image.LANCZOS).save(out, optimize=True)
    os.chmod(out, 0o644)
    print(f"wrote {out} ({os.path.getsize(out)} bytes, 47 fluff clouds)")


if __name__ == "__main__":
    main()
