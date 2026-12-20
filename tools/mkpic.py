#!/usr/bin/env python3
"""Harbour Walls' art in full colour (art 1.0.9): the field's cards as
VERA 4 bpp tiles (Veranda's vr_pic: the kernel's tile mode under the
bitmap, DECISIONS V105) and the sprites' pictures and palettes.

    mkpic.py <out dir> <sdk dir>

Each kind of card is a picture of P x P tiles (P = 8 for the sea and the
harbour land, 64 pixels, so the large areas do not repeat every 32; 4 for
the rest) in its own palette row: card (x, y) shows tile
base + (y & (P - 1)) * P + (x & (P - 1)), so a run of cards stays a run of
map entries (x16/pic.s). The sea's wave crests are palette entries 13-15
of its row, turned round by the interrupt. The crates are a tile each.

The pointers (tools/mkgfx.py's, 32 x 32) go into VRAM too, at $14A80
after the day's tiles (main RAM is full), for main.c to copy.

The sprites (16 x 16, 4 bpp, in VRAM at $17C00, sprite slot 2): the buoy
(palette rows 2-5: slow, medium, fast, anchored) and three wing beats of
a gull (row 13), seen from above.

The Christmas harbour (its own look, the same rules): a snowy harbour at
night, every kind drawn again in tiles 272-467 (map entries with the
tile's bit 8; the same layout as the day's 16-211, so map_run is the
same), with its own palette rows 2-13 (a record of its own, written over
the day's when the game changes harbour): dark water with the lights'
reflections, snow with little decorated firs and a snowman, stone walls
with snow on them and strings of coloured lights, frosted granite, candy
stripe arms, presents for crates; baubles for buoys ($17E00) and falling
snow (three 32 x 32 pictures at $18000, row 13). The lights, the firs'
bulbs and the reflections are palette entries the interrupt turns round.

Writes into <out dir>:
    pic.vram.1 ...  records for the SDK's vr_vram_load (record 1 the
                    day's palette rows 2-13 alone, record 2 the Christmas
                    harbour's: one written again after the switcher; 3 on
                    the tiles and the sprites of both)
    pic.h           PIC_RECORDS, each kind's base, row and period, the
                    crates' entries, the sea's crest colours, the
                    sprites' VRAM addresses
    pic.png         a sample field with every kind and the sprites, as
                    VERA shows it (2x); xmas.png the Christmas harbour's
Everything is drawn here, this program's own.

Copyright (c) 2026 Marcin Spoczynski. MIT licence (see LICENSE).
"""
import math
import os
import sys

FIRST_TILE = 16
ROW0 = 6
SPR_PIC = 0x17C00
SPR_ROW0 = 2                 # the buoys' rows 2-5
GULL_ROW = 13
XMAS_TILE = 256 + FIRST_TILE    # the Christmas harbour's tiles: the day's layout, tile bit 8 set
BAUBLE_PIC = 0x17E00         # after the buoy and the gull's three
SNOW_PIC = 0x18000           # three 32 x 32 pictures of falling snow
SNOW_ROW = 13
PTR_PIC = 0x14A80            # the two pointers (tools/mkgfx.py's), after the day's tiles (tiles 212-243)

# ---------------------------------------------------------------- palettes ($0RGB; index 0 unused: transparent)
PAL = {
    # deep harbour water: 1-8 dark to light, 9-11 glints and foam, 12 a ripple's shadow, 13-15 the crests
    'sea': [0, 0x013, 0x024, 0x035, 0x136, 0x147, 0x258, 0x369, 0x47A, 0x6AC, 0x9CE, 0xDEF, 0x024, 0xBDF, 0x7AD,
            0x47A],
    # harbour land: grass 1-7, flowers 8-11, 12-14 unused, 15 dark soil
    'land': [0, 0x131, 0x242, 0x352, 0x463, 0x573, 0x684, 0x8A5, 0xFE5, 0xFFF, 0xE69, 0xC8F, 0x986, 0xBA7, 0xDC9,
             0x121],
    # sandstone: 1 mortar, 2-9 dark to light stone, 10 the lit top, 11-12 moss, 13 wet, 14 lichen, 15 deep shadow
    'wall': [0, 0x322, 0x543, 0x754, 0x865, 0x975, 0xA86, 0xB97, 0xCA8, 0xDB9, 0xEDB, 0x452, 0x673, 0x432, 0xBB8,
             0x211],
    # granite setts: 1 joint, 2-9 grey dark to light, 10 edge light, 11 moss, 12 iron, 13 rust, 14 white line
    'quay': [0, 0x112, 0x334, 0x445, 0x556, 0x667, 0x778, 0x889, 0x99A, 0xAAB, 0xCCD, 0x453, 0x223, 0x942, 0xEEE,
             0x000],
    # the arm going left / up: orange timber
    'arma': [0, 0x210, 0x420, 0x730, 0x940, 0xB50, 0xD70, 0xE82, 0xFA4, 0xFC7, 0xFEA, 0x110, 0x332, 0x998, 0xFFF,
             0x000],
    # the arm going right / down: violet timber
    'armb': [0, 0x102, 0x214, 0x326, 0x438, 0x54A, 0x75C, 0x86D, 0xA8E, 0xCAF, 0xECF, 0x011, 0x233, 0x899, 0xFFF,
             0x000],
    # crates: wood 1-6, the icons' colours, 13 the sea round it
    'crate': [0, 0x210, 0x431, 0x642, 0x853, 0xA74, 0xC96, 0xFD3, 0xFF8, 0xE33, 0xFFF, 0x456, 0x89A, 0x147, 0x6AC,
              0x000],
}
ROWS = ['sea', 'land', 'wall', 'quay', 'arma', 'armb', 'crate']      # rows 6-12
CRESTS = [0xDEF, 0x9CE, 0x47A]                                      # turned round by the interrupt

# the sprites' rows: the buoys by class (1 outline, 2-5 the body dark to its highlight, 6-7 the white band,
# 8 the lamp, 9 the lamp's glow, 10-11 foam), and the gull
_BAND = [0xAAB, 0xEEF]
_FOAM = [0x9CE, 0xDEF]
BUOY_PALS = [
    [0, 0x011, 0x041, 0x182, 0x3B4, 0xAFB] + _BAND + [0xFF8, 0xFD4] + _FOAM,          # slow: green
    [0, 0x110, 0x830, 0xC71, 0xFB3, 0xFEB] + _BAND + [0xFFF, 0xFF8] + _FOAM,          # medium: amber
    [0, 0x100, 0x711, 0xC22, 0xF55, 0xFCC] + _BAND + [0xFF8, 0xFD4] + _FOAM,          # fast: red
    [0, 0x112, 0x456, 0x789, 0xABC, 0xEEF] + _BAND + [0x89A, 0x678] + _FOAM,          # anchored: grey
]
for p in BUOY_PALS:
    p += [0] * (16 - len(p))
# the gull: 1 outline, 2 white, 3 light grey, 4 grey (wings), 5 dark grey, 6 black (tips), 7 beak, 8 eye
GULL_PAL = [0, 0x234, 0xFFF, 0xCCD, 0x99A, 0x667, 0x112, 0xF93, 0x000] + [0] * 7

BAYER4 = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def per(v, n):
    return 2 * math.pi * v / n


def hsh(x, y, s=0):
    h = (x * 374761393 + y * 668265263 + s * 2246822519) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return (h ^ (h >> 16)) & 0xFFFF


def dith(v, x, y, lo, hi):
    """v in 0..1 to an entry lo..hi, ordered dither between the steps"""
    n = hi - lo
    f = max(0.0, min(0.9999, v)) * n
    k = int(f)
    if f - k > (BAYER4[y & 3][x & 3] + 0.5) / 16:
        k += 1
    return lo + min(n, k)


def block(f, n):
    return [[f(x, y) for x in range(n)] for y in range(n)]


# ---------------------------------------------------------------- the kinds
CREST_AT = [(5, 4), (27, 9), (49, 3), (14, 20), (40, 18), (60, 26), (8, 38), (31, 34), (52, 43), (19, 52),
            (44, 57), (3, 59), (61, 48), (25, 45)]


def sea(x, y):
    """64 x 64, seamless: swells (dithered shades), ripples, crests in three phases"""
    v = (0.5 + 0.22 * math.sin(per(x + 2 * y, 64)) + 0.16 * math.sin(per(3 * x - y, 64))
         + 0.10 * math.sin(per(2 * x + 5 * y, 64)) + 0.06 * math.sin(per(7 * x - 3 * y, 64)))
    c = dith(v, x, y, 3, 6)
    # ripples: thin bright lines along the swell, here and there
    r = math.sin(per(2 * x + 6 * y + 4 * math.sin(per(x, 64)), 64) * 2)
    if r > 0.985 and hsh(x // 4, y, 11) % 3:
        c = min(8, c + 2)
    for k, (cx, cy) in enumerate(CREST_AT):
        dx = (x - cx) % 64
        dy = (y - cy) % 64
        if dx < 8 and dy < 3:
            arc = [2, 1, 0, 0, 0, 0, 1, 2][dx]
            if dy == arc:
                return 13 + k % 3
            if dy == arc + 1 and 1 <= dx <= 6:
                return 1 if v < 0.45 else 3
    if hsh(x, y, 1) % 251 == 0:
        return 10                                     # a glint
    return c


def land(x, y):
    """64 x 64 harbour green: mown stripes, tufts, flowers, a path of sand"""
    v = (0.5 + 0.18 * math.sin(per(x + y, 64)) + 0.14 * math.sin(per(3 * x - 2 * y, 64))
         + 0.10 * math.sin(per(5 * y + x, 64)))
    stripe = 0.08 if (x + y) // 16 % 2 else -0.08
    c = dith(v + stripe, x, y, 3, 6)
    h = hsh(x, y, 2)
    if h % 23 == 0:
        c = 7                                         # light blades
    elif h % 29 == 0:
        c = 2                                         # a shadow between them
    # shrubs: dark round clumps lit from the upper left
    for (sx, sy) in [(24, 30), (54, 8), (8, 58), (44, 40)]:
        d = math.hypot(x - sx, y - sy)
        if d < 3.6:
            return 7 if math.hypot(x - sx + 1.2, y - sy + 1.2) < 1.5 else 5 if d < 2.4 else 3
        if 3.6 <= d < 4.6 and x >= sx and y >= sy:
            return 1                                  # its shadow
    # flower beds: little clusters
    for (fx, fy, fc) in [(9, 8, 8), (40, 12, 10), (55, 50, 11), (20, 52, 9), (49, 22, 8), (6, 44, 10)]:
        dx, dy = x - fx, y - fy
        if (dx, dy) in ((0, 0), (2, 1), (-1, 2), (1, -2), (3, -1)):
            return fc
        if (dx, dy) in ((0, 1), (2, 2), (-1, 3)):
            return 3
    return c


def wall(x, y):
    """32 x 32: sandstone blocks 16 x 8, every other course half a block over, moss low down"""
    by = y // 8
    ox = 8 if by % 2 else 0
    bx = (x + ox) % 16
    yy = y % 8
    blk = (x + ox) // 16 + by * 7
    if yy == 7 or bx == 15:
        return 1                                      # mortar
    if yy == 6 or bx == 14:
        return 15 if (yy == 6 and bx == 14) else 3    # the block's shadow
    if yy == 0:
        return 10 if 0 < bx < 14 else 9               # the lit top
    if bx == 0:
        return 9
    t = hsh(blk, 3, 7) % 4                            # each block its own tone
    v = 0.45 + 0.12 * t + 0.10 * math.sin(per(x * 3 + y * 5, 32)) - 0.05 * yy
    c = dith(v, x, y, 4, 8)
    h = hsh(x, y, 8)
    if yy >= 4 and h % 11 == 0 and t == 0:
        return 11 if h % 2 else 12                    # moss
    if h % 17 == 0:
        return 2                                      # a pit
    return c


def quay(x, y):
    """32 x 32: granite setts 8 x 8 with a bevel, moss in some joints, an iron ring now and then"""
    xx, yy = x % 8, y % 8
    s = hsh(x // 8, y // 8, 5)
    if xx == 7 or yy == 7:
        return 11 if hsh(x, y, 4) % 7 == 0 else 1
    if xx == 0 or yy == 0:
        return 10 if (xx == 0) == (yy == 0) else 9
    if xx == 6 or yy == 6:
        return 3
    v = 0.3 + (s % 5) * 0.12 + 0.08 * math.sin(per(x * 2 + y, 32))
    return dith(v, x, y, 4, 8)


def arm(diag):
    """32 x 32: a growing wall of timber, planks in stripes (/ or \\), bolts on them"""
    def f(x, y):
        k = (x + y) % 8 if diag else (x - y) % 8
        if k == 0:
            return 11                                 # the gap
        if k == 1:
            return 10                                 # the lit edge
        if k == 7:
            return 2
        if k == 2 and (x + 2 * y) % 16 == 0:
            return 12                                 # a bolt
        v = 0.8 - 0.12 * (k - 2) + 0.05 * math.sin(per(x - y if diag else x + y, 32) * 3)
        return dith(v, x, y, 4, 9)
    f.__name__ = 'arm%d' % diag
    return f


def crate(icon):
    """an 8 x 8 crate floating, its icon"""
    ICONS = {
        'bolt': ["........", "....77..", "...77...", "..7777..", "...77...", "..77....", ".7......", "........"],
        'anchor': ["...cc...", "..c..c..", "...cc...", ".cccccc.", "...cc...", "c..cc..c", ".cccccc.", "..cccc.."],
        'ring': ["..9aa9..", ".a9..9a.", "9a....a9", "a......a", "a......a", "9a....a9", ".a9..9a.", "..9aa9.."],
        'star': ["...88...", "...88...", "88888888", ".888888.", "..8888..", ".88..88.", "88....88", "........"],
    }
    rows = ICONS[icon]
    out = []
    for y in range(8):
        r = []
        for x in range(8):
            if x in (0, 7) or y in (0, 7):
                v = 3 if (x + y) % 2 else 2                    # the box's frame
                if y == 0 or x == 0:
                    v = 6
                if (x, y) in ((0, 0), (7, 0), (0, 7), (7, 7)):
                    v = 13                                     # the sea at its corners
            else:
                v = 5 if y % 3 else 4                          # planks
            ch = rows[y][x]
            if ch != '.':
                v = {'7': 7, 'c': 12, '9': 9, 'a': 10, '8': 8}[ch]
            r.append(v)
        out.append(r)
    return out


# the engine's kinds 0-6: sea, sea with a crate, arm A, arm B, wall, land, quay
KINDS = [('sea', sea, 8), ('sea', sea, 8), ('arma', arm(True), 4), ('armb', arm(False), 4), ('wall', wall, 4),
         ('land', land, 8), ('quay', quay, 4)]
CRATES = ['bolt', 'anchor', 'ring', 'star']


# ================================================================ the Christmas harbour
# (the same rows as the day's: 6 sea, 7 land, 8 wall, 9 quay, 10 arm A, 11 arm B, 12 crate; 2-5 the baubles,
# 13 the snow)
XPAL = {
    # night water: 1-8 dark to the moon's ripples, 9 a ripple's light, 10-11 glints, 12 a shadow, 13-15 the
    # lights' reflections (turned round)
    'sea': [0, 0x001, 0x012, 0x013, 0x023, 0x124, 0x135, 0x246, 0x358, 0x68B, 0xBCE, 0xFFF, 0x001, 0xFC4, 0xE43,
            0x4C6],
    # snow at night: 1 dark (coal, trunks, deep shadow), 2-7 snow shadow to lit, 8-10 the firs' greens, 11 a gold
    # star, 12-14 the firs' bulbs (turned round), 15 a carrot
    'land': [0, 0x112, 0x567, 0x789, 0x89B, 0xABD, 0xBCE, 0xDEF, 0x031, 0x152, 0x284, 0xFD4, 0xF44, 0xFC3, 0x6AF,
             0xE72],
    # stone at night: 1 mortar, 2-6 stone, 7-9 snow shadow to lit, 10 the wire, 11-14 the bulbs (turned round),
    # 15 deep shadow
    'wall': [0, 0x212, 0x323, 0x434, 0x545, 0x656, 0x767, 0x8AB, 0xBCE, 0xEFF, 0x131, 0xF33, 0xFC2, 0x3E5, 0x5AF,
             0x101],
    # frosted granite: 1 joint, 2-8 granite, 9-11 snow, 12 an icicle, 13 a lantern's warm light
    'quay': [0, 0x112, 0x223, 0x334, 0x445, 0x556, 0x667, 0x778, 0x889, 0x9AC, 0xCDE, 0xEFF, 0xBEF, 0xFB5, 0x000,
             0x000],
    # candy stripes: arm A red and white, arm B green and white (1 outline, 2-5 the colour dark to light,
    # 6-8 the white, 9 frost)
    'arma': [0, 0x200, 0x701, 0xA12, 0xD23, 0xF66, 0xBBC, 0xDDE, 0xFFF, 0xEFF, 0, 0, 0, 0, 0, 0],
    'armb': [0, 0x010, 0x041, 0x072, 0x2A4, 0x6D7, 0xBBC, 0xDDE, 0xFFF, 0xEFF, 0, 0, 0, 0, 0, 0],
    # presents: red paper 1-3, green inside 4-5, 6 the gold ribbon, the icons' colours as the day's, 13 the sea
    'crate': [0, 0x300, 0x811, 0xA22, 0x163, 0x284, 0xFC3, 0xFD3, 0xFF8, 0xE33, 0xFFF, 0x456, 0xCCD, 0x013, 0x358,
              0x000],
}
XLIGHTS = [  # (palette row's name, first entry, colours turned round, frames a turn)
    ('sea', 13, [0xFC4, 0xE43, 0x4C6], 12),
    ('wall', 11, [0xF33, 0xFC2, 0x3E5, 0x5AF], 20),
    ('land', 12, [0xF44, 0xFC3, 0x6AF], 16),
]

# the baubles by class (1 outline, 2-5 the glass dark to light, 6-7 the band, 8-9 the cap, 10-11 the glow,
# 12 the shine)
_XBAND = [0xB93, 0xFE9]
_XCAP = [0xDB6, 0x864]
XBAUBLE_PALS = [
    [0, 0x010, 0x041, 0x182, 0x3C4, 0x9FA] + _XBAND + _XCAP + [0x132, 0x264, 0xFFF],     # slow: green
    [0, 0x210, 0x740, 0xB81, 0xFC3, 0xFFB] + [0xC44, 0xF99] + _XCAP + [0x431, 0x763, 0xFFF],  # medium: gold
    [0, 0x200, 0x701, 0xC12, 0xF45, 0xFBB] + _XBAND + _XCAP + [0x311, 0x633, 0xFFF],     # fast: red
    [0, 0x112, 0x567, 0x9AB, 0xCDE, 0xFFF] + [0x68B, 0xACE] + _XCAP + [0x234, 0x567, 0xFFF],  # anchored: frost
]
for p in XBAUBLE_PALS:
    p += [0] * (16 - len(p))
SNOW_PAL = [0, 0xFFF, 0xCDF, 0x9BD, 0x679] + [0] * 11


def xsea(x, y):
    """64 x 64 night water: slow dark swells, the moon's ripples, the lights' reflections (short dashes in
    three entries the interrupt turns round), a glint now and then"""
    v = (0.45 + 0.22 * math.sin(per(x + 2 * y, 64)) + 0.14 * math.sin(per(3 * x - y, 64))
         + 0.08 * math.sin(per(2 * x + 5 * y, 64)))
    c = dith(v, x, y, 2, 6)
    r = math.sin(per(2 * x + 6 * y + 4 * math.sin(per(x, 64)), 64) * 2)
    if r > 0.985 and hsh(x // 4, y, 31) % 3:
        c = 8 if hsh(x, y, 32) % 4 else 9
    for k, (cx, cy) in enumerate(XREFL):
        dx = (x - cx) % 64
        dy = (y - cy) % 64
        # a light's reflection: a column of short dashes, broken by the swell
        if dy < 9 and dy % 2 == 0:
            a, b = [(0, 2), (1, 4), (0, 2), (2, 3), (1, 1)][dy // 2]
            if a <= dx <= b:
                return 13 + k % 3
    for (cx, cy) in XMOON:
        dx = (x - cx) % 64
        dy = (y - cy) % 64
        if dy < 7 and dy % 2 == 0 and abs(dx - 3 - (dy // 2) % 2) <= 2 - dy // 4:
            return 9 if dx % 3 else 10                # the moon's light on a swell
    if hsh(x, y, 33) % 199 == 0:
        return 10
    return c


XREFL = [(9, 6), (41, 39)]     # the lights' reflections on the water
XMOON = [(28, 22)]
XFIRS = [(14, 12), (44, 40)]      # the firs' tops (each 13 wide, 18 tall with the trunk)
XMAN = (48, 10)                              # the snowman's head


def xland(x, y):
    """64 x 64 snow at night: drifts, sparkle, three little decorated firs, a snowman"""
    v = (0.55 + 0.15 * math.sin(per(x + y, 64)) + 0.12 * math.sin(per(3 * x - 2 * y, 64))
         + 0.08 * math.sin(per(5 * y + x, 64)))
    c = dith(v, x, y, 3, 6)
    h = hsh(x, y, 40)
    if h % 37 == 0:
        c = 7                                         # sparkle
    elif h % 53 == 0:
        c = 2
    for n, (fx, fy) in enumerate(XFIRS):
        dx, dy = x - fx, y - fy
        if (dx, dy) == (0, 0):
            return 11                                 # the star
        if 1 <= dy <= 14:
            w = (dy + 1) // 2 if dy <= 6 else (dy - 4) // 2 + 1   # two tiers
            w = min(w, 6)
            if abs(dx) <= w:
                # a bulb here and there, along a garland that winds down
                if (dx + 2 * dy + n) % 5 == 0 and abs(dx) < w and dy >= 3:
                    return 12 + (dx + dy + n) % 3
                if abs(dx) == w:
                    return 6 if dx < 0 and dy % 3 == 0 else 8     # snow on a branch's end, or the dark edge
                if dy % 4 == 3 and dx < 0:
                    return 6                          # snow lying on the boughs
                return 10 if dx < -1 else 9 if dx < 2 else 8
        if 15 <= dy <= 16 and abs(dx) <= 1:
            return 1                                  # the trunk
        if 15 <= dy <= 17 and 2 <= dx <= 7 and dx - 2 <= dy - 14 + 3:
            return 2                                  # its shadow on the snow
    mx, my = XMAN
    dx, dy = x - mx, y - my
    hd = math.hypot(dx, dy)
    bd = math.hypot(dx, dy - 6.5)
    if hd < 2.6 or bd < 3.8:
        if (dx, dy) in ((-1, -1), (1, -1)) or (dx == 0 and dy in (5, 7, 9)):
            return 1                                  # eyes, buttons
        if (dx, dy) in ((1, 0), (2, 0)):
            return 15                                 # the carrot
        lit = -dx - (dy - (0 if hd < 2.6 else 6.5))
        return 7 if lit > 1 else 6 if lit > -1.5 else 5
    if dy == 3 and abs(dx) <= 2:
        return 12                                     # a red scarf
    if 4 <= dy <= 11 and 4 <= dx <= 6 and dx - 4 <= (dy - 4) // 2:
        return 3                                      # its shadow
    return c


def xwall(x, y):
    """32 x 32: stone blocks under snow, a string of coloured lights across every card (walls are a card
    thick: each 8 x 8 tile has its snow, its stone and its lights)"""
    tx, ty, xx, yy = x // 8, y // 8, x % 8, y % 8
    h = hsh(x, y, 50)
    if yy == 0:
        return 9 if h % 5 else 8
    if yy == 1:
        return 8 if h % 4 else 7
    if yy == 2 and hsh(x, ty, 51) % 3 == 0:
        return 7                                      # snow hanging over
    sag = [0, 1, 1, 2, 2, 1, 1, 0][xx]
    wy = 3 + sag
    if yy == wy:
        return 10                                     # the wire
    if yy in (wy + 1, wy + 2) and xx in (1, 2, 5, 6) and not (yy == wy + 2 and xx in (1, 6)):
        k = (2 * tx + (xx >= 4) + 3 * ty) % 4
        return 11 + k                                 # a bulb
    joint = 3 if ty % 2 else 6
    if yy == 7 or xx == joint:
        return 1
    if xx == joint + 1 or yy == 3:
        return 6
    t = hsh(tx * 2 + (xx > joint), ty, 52) % 3
    return dith(0.3 + 0.18 * t + 0.08 * math.sin(per(3 * x + 5 * y, 32)), x, y, 2, 5)


def xquay(x, y):
    """32 x 32: granite setts under snow, frost in the joints, icicles here and there, a lantern's light"""
    xx, yy = x % 8, y % 8
    s = hsh(x // 8, y // 8, 55)
    if yy == 7:
        return 9 if hsh(x, y, 56) % 3 == 0 else 1
    if xx == 7:
        return 1
    if yy <= 1:
        return 11 if yy == 0 and hsh(x, y, 57) % 3 else 10       # snow on the sett
    if yy == 2:
        if s % 5 == 0 and xx in (2, 5):
            return 12                                 # an icicle
        return 10 if hsh(x, y, 58) % 2 else 9
    if s % 11 == 3 and 2 <= xx <= 4 and 3 <= yy <= 5:
        return 13                                     # a lantern's light in the sett
    if s % 5 == 0 and xx in (2, 5) and yy == 3:
        return 12
    if xx == 0:
        return 7
    v = 0.25 + (s % 5) * 0.12 + 0.06 * math.sin(per(x * 2 + y, 32))
    return dith(v, x, y, 3, 7)


def cane(diag):
    """32 x 32: a growing wall in candy stripes (/ or \\), frost on it"""
    def f(x, y):
        k = (x + y) % 8 if diag else (x - y) % 8
        if k == 0:
            return 1                                  # the stripes' edge
        if k <= 3:
            v = 0.9 - 0.2 * (k - 1) + 0.05 * math.sin(per(x - y if diag else x + y, 32) * 3)
            return dith(v, x, y, 2, 5)
        if hsh(x, y, 60) % 13 == 0:
            return 9
        return 8 if k == 4 else 7 if k < 7 else 6
    f.__name__ = 'cane%d' % diag
    return f


XKINDS = [('sea', xsea, 8), ('sea', xsea, 8), ('arma', cane(True), 4), ('armb', cane(False), 4),
          ('wall', xwall, 4), ('land', xland, 8), ('quay', xquay, 4)]


def bauble():
    """16 x 16: a glass bauble hanging from its cap, shaded as a ball, a band round it, a shine, a soft
    glow round it"""
    px = [[0] * 16 for _ in range(16)]
    cx, cy, R = 7.5, 9.0, 6.0
    for y in range(16):
        for x in range(16):
            dx, dy = x - cx, y - cy
            d = math.hypot(dx, dy)
            if d > R + 1.6:
                continue
            if d > R + 0.6:
                if hsh(x, y, 61) % 2 or d < R + 1.1:
                    px[y][x] = 10 if d > R + 1.1 else 11      # the glow
                continue
            if d > R - 0.4:
                px[y][x] = 1
                continue
            l = (-dx * 0.55 - dy * 0.65) / R + 0.3 * (1 - d / R)
            if abs(dy - 0.5 * math.sin(dx * 1.3)) <= 0.9:       # the band, a little wave in it
                px[y][x] = 7 if l > -0.1 else 6
            else:
                px[y][x] = 2 if l < -0.35 else 3 if l < 0.05 else 4 if l < 0.45 else 5
    for (x, y) in ((5, 6), (4, 7), (5, 7)):
        px[y][x] = 12                                     # the shine
    for x in range(6, 10):                                # the cap
        px[2][x] = 8 if x < 8 else 9
        px[3][x] = 9
    px[1][7] = px[0][7] = px[0][8] = px[1][8] = 0
    px[0][7], px[1][6], px[1][9], px[0][8] = 8, 8, 9, 8   # its loop
    return px


def snow(n):
    """32 x 32: a few flakes of falling snow, big and small (three pictures)"""
    px = [[0] * 32 for _ in range(32)]
    k = 0
    placed = []
    while len(placed) < 8 and k < 200:
        k += 1
        x, y = 2 + hsh(k, n, 70) % 28, 2 + hsh(k, n, 71) % 28
        if any(abs(x - a) < 6 and abs(y - b) < 6 for a, b in placed):
            continue
        placed.append((x, y))
        t = hsh(k, n, 72) % 6
        if t <= 1:                                      # a star flake
            for a, b, c in ((0, 0, 1), (-1, 0, 2), (1, 0, 2), (0, -1, 2), (0, 1, 2),
                            (-2, -2, 3), (2, 2, 3), (-2, 2, 3), (2, -2, 3)):
                px[y + b][x + a] = c
        elif t <= 3:                                    # a soft one
            for a, b, c in ((0, 0, 1), (1, 0, 2), (0, 1, 2), (1, 1, 3)):
                px[y + b][x + a] = c
        elif t == 4:
            px[y][x] = 2
        else:
            px[y][x] = 4                                # one far away
    return px


# ---------------------------------------------------------------- the sprites
def buoy():
    """16 x 16 from above: a round float shaded as a ball, a white band
    across, a lamp on top, foam round it"""
    px = [[0] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            dx, dy = x - 7.5, y - 7.5
            d = math.hypot(dx, dy)
            if d > 7.8:
                continue
            if d > 6.6:
                if hsh(x, y, 21) % 3:
                    px[y][x] = 10 if (x + y) % 2 else 11      # foam
                continue
            if d > 5.8:
                px[y][x] = 1
                continue
            # light from the upper left
            l = (-dx * 0.55 - dy * 0.65) / 5.8 + 0.25 * (1 - d / 5.8)
            if abs(dy) <= 1.2:                               # the band
                px[y][x] = 7 if l > -0.1 else 6
            else:
                px[y][x] = 2 if l < -0.35 else 3 if l < 0.05 else 4 if l < 0.45 else 5
            if d < 1.6:
                px[y][x] = 8 if d < 1.0 else 9               # the lamp
    px[4][5] = px[4][6] = px[5][5] = 5
    return px


def gull(beat):
    """16 x 16 from above, flying right: beat 0 wings out, 1 half raised, 2 raised"""
    px = [[0] * 16 for _ in range(16)]
    # the upper wing, row by row from the body out: (first x, last x); the lower one its mirror
    WING = [[(6, 9), (6, 10), (6, 10), (5, 9), (4, 8), (3, 6), (2, 4)],
            [(6, 9), (6, 10), (5, 9), (4, 7), (3, 5)],
            [(6, 9), (5, 9), (4, 6)]][beat]
    for k, (a, b) in enumerate(WING):
        tip = k >= len(WING) - 2
        for x in range(a, b + 1):
            c = 6 if tip else 3 if x == b else 4
            if tip and x == b and k == len(WING) - 2:
                c = 2                                 # the white spot at the tip
            px[6 - k][x] = c
            px[9 + k][x] = c
    for x in range(4, 13):                            # the body
        px[7][x] = px[8][x] = 2
    px[7][2] = px[8][2] = px[7][3] = px[8][3] = 3     # the tail
    px[7][13] = 2                                     # the head
    px[7][14] = 7                                     # the beak
    px[7][12] = 8                                     # an eye
    out = [r[:] for r in px]                          # an outline round it all (1)
    for y in range(16):
        for x in range(16):
            if px[y][x]:
                continue
            if any(0 <= x + a < 16 and 0 <= y + b < 16 and px[y + b][x + a] not in (0, 7)
                   for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out[y][x] = 1
    return out


def pack4(px):
    return bytes((row[x] << 4) | row[x + 1] for row in px for x in range(0, len(row), 2))


def tile_bytes(px):
    return bytes(px[y][x] << 4 | px[y][x + 1] for y in range(8) for x in range(0, 8, 2))


def words(p):
    return b''.join(v.to_bytes(2, 'little') for v in p)


def look_tiles(kinds, first, row_bits):
    """a look's tiles: (the tiles' bytes, each kind's (map entry, period), the crates' entries)"""
    tiles = []
    ent = []                                        # each kind: (first map entry, period)
    done = {}
    for name, f, n in kinds:
        row = ROW0 + ROWS.index(name)
        if name in done:
            ent.append(done[name])
            continue
        b = block(f, 8 * n)
        t0 = first + len(tiles)
        for ty in range(n):
            for tx in range(n):
                px = [r[tx * 8:tx * 8 + 8] for r in b[ty * 8:ty * 8 + 8]]
                assert all(1 <= v <= 15 for rr in px for v in rr), (name, px)
                tiles.append(tile_bytes(px))
        assert (t0 & 255) + n * n <= 256, 'a kind\'s tiles in one 256 (map_run writes the low byte)'
        done[name] = (t0 | row << 12, n)
        ent.append(done[name])
    cent = []
    for c in CRATES:
        t = first + len(tiles)
        tiles.append(tile_bytes(crate(c)))
        cent.append(t | (ROW0 + ROWS.index('crate')) << 12)
    return tiles, ent, cent


def main():
    out, sdk = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    sys.path.insert(0, os.path.join(sdk, 'tools'))
    import mkwall                                   # the SDK's: VRAM chunks into records
    tiles, ent, cent = look_tiles(KINDS, FIRST_TILE, 0)
    xtiles, xent, xcent = look_tiles(XKINDS, XMAS_TILE, 1)
    assert FIRST_TILE + len(tiles) <= 256, 'the day\'s tiles below 256'
    assert len(xtiles) == len(tiles) and XMAS_TILE + len(xtiles) <= 480, 'the Christmas tiles in 272-479'
    assert SPR_PIC + 128 == 0x17C80 and GULL_ROW == 13, 'x16/hw.s has the gulls\' address and row'
    sprites = pack4(buoy()) + b''.join(pack4(gull(k)) for k in range(3)) + pack4(bauble())
    assert SPR_PIC + len(sprites) == BAUBLE_PIC + 128
    snows = b''.join(pack4(snow(k)) for k in range(3))
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import mkgfx                                    # the pointers: across, down
    ptrs = bytes(mkgfx.pack4(mkgfx.pointer(False)) + mkgfx.pack4(mkgfx.pointer(True)))
    assert len(ptrs) == 1024 and 0x13000 + 32 * (FIRST_TILE + len(tiles)) <= PTR_PIC
    assert PTR_PIC + 1024 <= 0x13000 + 32 * XMAS_TILE
    # records 1 and 2: the palette rows 2-13 alone (the buoys', the field's, the gull's; the Christmas
    # harbour's baubles, field and snow)
    rows = b''.join(words(p) for p in BUOY_PALS) + b''.join(words(PAL[n]) for n in ROWS) + words(GULL_PAL)
    xrows = b''.join(words(p) for p in XBAUBLE_PALS) + b''.join(words(XPAL[n]) for n in ROWS) + words(SNOW_PAL)
    assert len(rows) == len(xrows) == 12 * 32
    recs = mkwall.chunks_to_records([(0x1FA00 + 32 * SPR_ROW0, rows)])
    recs += mkwall.chunks_to_records([(0x1FA00 + 32 * SPR_ROW0, xrows)])
    recs += mkwall.chunks_to_records([(0x13000 + 32 * FIRST_TILE, b''.join(tiles)),
                                      (0x13000 + 32 * XMAS_TILE, b''.join(xtiles)),
                                      (PTR_PIC, ptrs), (SPR_PIC, sprites), (SNOW_PIC, snows)])
    for f in os.listdir(out):
        if f.startswith('pic.vram.'):
            os.remove(os.path.join(out, f))
    for k, r in enumerate(recs):
        open(os.path.join(out, 'pic.vram.%d' % (k + 1)), 'wb').write(r)

    def arr(t, name, vals, fmt='%s'):
        return 'static const %s %s = { %s };' % (t, name, ', '.join(fmt % v for v in vals))
    # the palette's turns (x16/hw.s's pal_turn): cycle 0 the day's wave crests, 1-3 the Christmas lights
    cyc = [('sea', 13, CRESTS, 10)] + XLIGHTS
    inc = ['; Harbour Walls: the palette\'s turns (generated by tools/mkpic.py; do not edit)',
           '; cycle 0 the day\'s wave crests, 1-3 the Christmas harbour\'s lights: palette entries (VRAM',
           '; $1xxxx, address low and middle), how many colours, frames a turn, the colours from cyc_o',
           'CYC_N = %d' % len(cyc)]
    at = [0x1FA00 + 32 * (ROW0 + ROWS.index(n)) + 2 * f for n, f, c, t in cyc]
    off, o = [], 0
    for n, f, c, t in cyc:
        off.append(o)
        o += 2 * len(c)
    inc += ['cyc_al: .byte %s' % ', '.join('$%02X' % (a & 255) for a in at),
            'cyc_am: .byte %s' % ', '.join('$%02X' % (a >> 8 & 255) for a in at),
            'cyc_n:  .byte %s' % ', '.join(str(len(c)) for n, f, c, t in cyc),
            'cyc_t:  .byte %s' % ', '.join(str(t) for n, f, c, t in cyc),
            'cyc_o:  .byte %s' % ', '.join(str(v) for v in off),
            'cyc_c:  .word %s' % ', '.join('$%03X' % v for n, f, c, t in cyc for v in c), '']
    open(os.path.join(out, 'pic.inc'), 'w').write('\n'.join(inc))
    h = ['/* Harbour Walls: the field\'s and the sprites\' pictures (generated by tools/mkpic.py; do not edit) */',
         '#ifndef PIC_H', '#define PIC_H',
         '#define PIC_RECORDS %d' % len(recs),
         '#define PIC_ROWS_DAY  1     /* the palette rows 2-13: the day\'s harbour */',
         '#define PIC_ROWS_XMAS 2     /* the Christmas harbour\'s */',
         '#define PIC_SEAROW %d' % (ROW0 + ROWS.index('sea')),
         '/* each kind\'s picture, P x P tiles: card (x, y) shows tile kind_base + (y & (P-1)) * P + (x & (P-1))',
         '   in row kind_row (with the tile\'s bit 8: the Christmas harbour\'s); kind_mask P - 1; [0] the day\'s',
         '   harbour, [1] the Christmas one */',
         'static const unsigned char kind_base[2][7] = { { %s }, { %s } };'
         % (', '.join(str(e & 0xFF) for e, n in ent), ', '.join(str(e & 0xFF) for e, n in xent)),
         'static const unsigned char kind_row[2][7] = { { %s }, { %s } };'
         % (', '.join('0x%02X' % (e >> 8) for e, n in ent), ', '.join('0x%02X' % (e >> 8) for e, n in xent)),
         arr('unsigned char', 'kind_mask[7]', [n - 1 for e, n in ent]),
         'static const unsigned int crate_ent[2][4] = { { %s }, { %s } };'
         % (', '.join('0x%04X' % v for v in cent), ', '.join('0x%04X' % v for v in xcent)),
         ]
    h += ['/* the sprites\' pictures (4 bpp): the buoy, the gull\'s three wing beats, the bauble (16 x 16); the',
          '   snow\'s three (32 x 32) */',
          '#define SPR_PIC   0x%05XUL' % SPR_PIC,
          '#define GULL_PIC  0x%05XUL' % (SPR_PIC + 128),
          '#define GULL_ROW  %d' % GULL_ROW,
          '#define BAUBLE_PIC 0x%05XUL' % BAUBLE_PIC,
          '#define SNOW_PIC  0x%05XUL' % SNOW_PIC,
          '#define SNOW_ROW  %d' % SNOW_ROW,
          '/* the pointers (32 x 32, 4 bpp: across, then down), copied into sprite 0\'s picture */',
          '#define PTR_PIC   0x%05XUL' % PTR_PIC,
          '#endif', '']
    open(os.path.join(out, 'pic.h'), 'w').write('\n'.join(h))
    preview(os.path.join(out, 'pic.png'), ent, cent, tiles, FIRST_TILE, PAL, BUOY_PALS, buoy(), False)
    preview(os.path.join(out, 'xmas.png'), xent, xcent, xtiles, XMAS_TILE, XPAL, XBAUBLE_PALS, bauble(), True)
    print('%d + %d tiles (%d bytes), 5 sprite pictures and 3 of snow, in %d records, palette rows %d-%d'
          % (len(tiles), len(xtiles), 32 * (len(tiles) + len(xtiles)), len(recs), SPR_ROW0, GULL_ROW))


def preview(path, ent, cent, tiles, first, PALS, ball_pals, ball, xmas):
    """a sample field (the quay round it, walls, land, arms, crates, buoys, gulls or snow) as VERA shows it"""
    from PIL import Image
    pal = {}

    def rgb(v):
        return ((v >> 8) * 17, (v >> 4 & 15) * 17, (v & 15) * 17)
    for i, name in enumerate(ROWS):
        for k, v in enumerate(PALS[name]):
            pal[(ROW0 + i) * 16 + k] = rgb(v)
    W, H = 400, 240
    CW, CH = W // 8, H // 8
    im = Image.new('RGB', (W, H))
    px = im.load()
    CR = [(26, 5), (44, 22), (30, 24), (10, 25)]

    def kind_at(cx, cy):
        if cx in (0, CW - 1) or cy in (0, CH - 1):
            return 6
        if (cx == 18 and cy <= 20) or (cy == 20 and cx <= 18):
            return 4
        if cx < 18 and cy < 20:
            return 5
        if cy == 12 and 24 <= cx < 31:
            return 2
        if cy == 12 and 31 <= cx < 38:
            return 3
        if cx == 40 and 4 <= cy < 26:
            return 4
        return 0
    for cy in range(CH):
        for cx in range(CW):
            k = kind_at(cx, cy)
            e, n = ent[k]
            t = (e & 0x3FF) + (cy & (n - 1)) * n + (cx & (n - 1))
            r = e >> 12
            if (cx, cy) in CR:
                c = cent[CR.index((cx, cy))]
                t, r = c & 0x3FF, c >> 12
            d = tiles[t - first]
            for y in range(8):
                for x in range(8):
                    b = d[y * 4 + x // 2]
                    v = b >> 4 if x % 2 == 0 else b & 15
                    px[cx * 8 + x, cy * 8 + y] = pal[r * 16 + v]

    def sprite(p, sx, sy, colours, flip=False):
        for y in range(len(p)):
            for x in range(len(p[0])):
                v = p[y][len(p[0]) - 1 - x if flip else x]
                if v and 0 <= sx + x < W and 0 <= sy + y < H:
                    px[sx + x, sy + y] = rgb(colours[v])
    if xmas:
        for k, (sx, sy) in enumerate([(30, 10), (120, 60), (200, 130), (300, 20), (350, 170), (80, 190),
                                      (250, 80), (160, 5)]):
            sprite(snow(k % 3), sx, sy, SNOW_PAL)
    for i, (bx, by) in enumerate([(220, 40), (260, 150), (330, 60), (280, 200)]):
        sprite(ball, bx, by, ball_pals[i])
    if not xmas:
        for k, (gx, gy) in enumerate([(160, 180), (200, 196), (350, 120)]):
            sprite(gull(k), gx, gy, GULL_PAL, flip=k == 2)
    im.resize((W * 2, H * 2), Image.NEAREST).save(path)


if __name__ == '__main__':
    main()
