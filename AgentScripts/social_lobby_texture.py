#!/usr/bin/env python3
"""Draws the Social Lobby texture map: docks station, cobbled Roman road, colosseum and golden gates.

A 512x512 atlas on the 16 px grid the Crocotile projects use, limited to the project
palette (Resurrect 64) and matched to Assets/Sprites/Loomville/colosseum.png for the
marble and gate colours. Ground and wall tiles wrap seamlessly.

    python AgentScripts/social_lobby_texture.py --out <png> [--guide <png>] [--regions <md>]

Regions repainted by hand in the atlas are kept: see keep_hand_painted.
"""
import argparse
import math
import os
import random

from PIL import Image, ImageDraw

W, H = 512, 1024

PALETTE = set("""
2e222f 3e3546 625565 966c6c ab947a 694f62 7f708a 9babb2 c7dcd0 ffffff
6e2727 b33831 ea4f36 f57d4a ae2334 e83b3b fb6b1d f79617 f9c22b
7a3045 9e4539 cd683d e6904e fbb954
4c3e24 676633 a2a947 d5e04b fbff86
165a4c 239063 1ebc73 91db69 cddf6c
313638 374e4a 547e64 92a984 b2ba90
0b5e65 0b8a8f 0eaf9b 30e1b9 8ff8e2
323353 484a77 4d65b4 4d9be6 8fd3ff
45293f 6b3e75 905ea9 a884f3 eaaded
753c54 a24b6f cf657f ed8099
831c5d c32454 f04f78 f68181 fca790 fdcbb0
""".split())

# Material tones, light to dark.
MARBLE = ("ffffff", "c7dcd0", "9babb2", "7f708a", "694f62")
GOLD = ("fbff86", "f9c22b", "f79617", "cd683d", "9e4539", "7a3045")
WOOD = ("e6904e", "cd683d", "9e4539", "7a3045", "45293f")
TEAL = ("30e1b9", "0eaf9b", "0b8a8f", "0b5e65")
STONE = ("9babb2", "7f708a", "625565", "3e3546")
TAN = ("b2ba90", "ab947a", "966c6c", "694f62")
RED = ("f57d4a", "ea4f36", "b33831", "6e2727")
LEAF = ("91db69", "1ebc73", "239063", "165a4c")
INK = "2e222f"

PIXELS = {}
REGIONS = []
# Pixels of a few base tiles, read back by the edge tiles that blend them.
REGION_PIXELS = {}
REGION_AT = {}


class Tile:
    """A rectangle of the atlas with local coordinates; `wrap` makes drawing seamless."""

    def __init__(self, name, x, y, w, h, wrap=False, note=""):
        self.name, self.x, self.y, self.w, self.h, self.wrap = name, x, y, w, h, wrap
        REGIONS.append((name, x, y, w, h, wrap, note))
        REGION_AT[name] = (x, y)

    def px(self, x, y, c):
        if c is None:
            return
        assert c in PALETTE, c
        if self.wrap:
            x %= self.w
            y %= self.h
        elif not (0 <= x < self.w and 0 <= y < self.h):
            return
        PIXELS[(self.x + x, self.y + y)] = c

    def get(self, x, y):
        if self.wrap:
            x %= self.w
            y %= self.h
        return PIXELS.get((self.x + x, self.y + y))

    def clear(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            PIXELS.pop((self.x + x, self.y + y), None)

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.px(x, y, c)

    def hl(self, x0, x1, y, c):
        self.rect(x0, y, x1, y, c)

    def vl(self, x, y0, y1, c):
        self.rect(x, y0, x, y1, c)

    def fill(self, c):
        self.rect(0, 0, self.w - 1, self.h - 1, c)

    def art(self, x, y, rows, key):
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in key:
                    self.px(x + i, y + j, key[ch])

    def cells(self):
        return {(x, y) for x in range(self.w) for y in range(self.h) if self.get(x, y)}


def line(t, x0, y0, x1, y1, c, thick=1):
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(n + 1):
        x, y = round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n)
        for k in range(thick):
            t.px(x, y + k, c)


def shade_mask(t, cells, tones, light_left=True):
    """Paints a silhouette: outline at the edge, light on the left, shade on the right."""
    light, base, shade, outline = tones[0], tones[1], tones[2], tones[3]
    cells = set(cells)
    for (x, y) in cells:
        nb = ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))
        if any(n not in cells for n in nb):
            t.px(x, y, outline)
            continue
        row = sorted(cx for cx, cy in cells if cy == y)
        lo, hi = row[0], row[-1]
        span = max(1, hi - lo)
        f = (x - lo) / span if light_left else (hi - x) / span
        t.px(x, y, light if f < 0.3 else (shade if f > 0.72 else base))


# --------------------------------------------------------------------------
# Seamless ground and wall tiles


def cobbles(t, rows, seed, moss=False):
    rnd = random.Random(seed)
    t.fill(STONE[3])
    looks = [("7f708a", "9babb2", "625565")] * 4 + [("625565", "7f708a", "3e3546")] * 2 + [("966c6c", "ab947a", "694f62")] * 2
    y = 0
    for rh in rows:
        widths = []
        while sum(widths) < t.w:
            widths.append(rnd.choice((6, 7, 8, 8, 9, 10)))
        widths[-1] -= sum(widths) - t.w
        if widths[-1] < 4:
            widths[-2] += widths.pop()
        x = rnd.randint(0, 7)
        for w in widths:
            base, light, dark = rnd.choice(looks)
            x1, y1 = x + w - 2, y + rh - 2
            t.rect(x, y, x1, y1, base)
            t.hl(x + 1, x1 - 1, y, light)
            t.px(x + 1, y + 1, light)
            t.hl(x + 1, x1 - 1, y1, dark)
            t.vl(x1, y + 1, y1 - 1, dark)
            for cx, cy in ((x, y), (x1, y), (x, y1), (x1, y1)):
                t.px(cx, cy, STONE[3])
            if rnd.random() < 0.3:
                t.px(x + 2 + rnd.randint(0, max(0, w - 6)), y + 2 + rnd.randint(0, max(0, rh - 6)), dark)
            x += w
        y += rh
    if moss:
        for _ in range(70):
            x, y = rnd.randint(0, t.w - 1), rnd.randint(0, t.h - 1)
            if t.get(x, y) == STONE[3]:
                t.px(x, y, rnd.choice(("374e4a", "547e64", "547e64")))
                if rnd.random() < 0.35:
                    t.px(x + rnd.choice((-1, 1)), y, "547e64")
        for _ in range(5):
            x, y = rnd.randint(0, t.w - 1), rnd.randint(0, t.h - 1)
            t.px(x, y, "92a984"), t.px(x + 1, y - 1, "547e64"), t.px(x - 1, y - 1, "547e64")


def blocks(t, bw, bh, tones, seed, chips=0.15):
    """Running-bond ashlar. tones = (top light, face, joint, chip)."""
    rnd = random.Random(seed)
    light, face, joint, chip = tones
    t.fill(face)
    for row in range(t.h // bh):
        y = row * bh
        off = (bw // 2) * (row % 2)
        t.hl(0, t.w - 1, y, light)
        t.hl(0, t.w - 1, y + bh - 1, joint)
        for bx in range(off, off + t.w, bw):
            t.vl(bx + bw - 1, y, y + bh - 1, joint)
            if rnd.random() < chips:
                cx = bx + rnd.randint(1, bw - 3)
                t.px(cx, y + bh - 2, chip)
                t.px(cx + 1, y + bh - 2, joint)
            if rnd.random() < 0.5:
                t.px(bx + rnd.randint(2, bw - 3), y + rnd.randint(2, max(2, bh - 3)), joint)


def marble_paving(t, seed, cracked=False):
    rnd = random.Random(seed)
    t.fill(MARBLE[1])
    for sx in (0, 16):
        for sy in (0, 16):
            t.hl(sx, sx + 14, sy, MARBLE[0])
            t.vl(sx, sy + 1, sy + 6, MARBLE[0])
            t.hl(sx, sx + 15, sy + 15, MARBLE[2])
            t.vl(sx + 15, sy, sy + 15, MARBLE[2])
            t.px(sx + 15, sy + 15, MARBLE[3])
            x, y = sx + rnd.randint(3, 8), sy + rnd.randint(3, 5)
            for _ in range(rnd.randint(4, 7)):      # a short vein
                t.px(x, y, MARBLE[2])
                x += 1
                y += rnd.choice((0, 1, 1))
                if x > sx + 13 or y > sy + 13:
                    break
    if cracked:
        x, y = 5, 0
        while y < 32:
            t.px(x, y, MARBLE[3])
            t.px(x + 1, y, MARBLE[2])
            x += rnd.choice((-1, 0, 1, 1))
            y += 1
        t.rect(26, 26, 31, 31, TAN[2])
        t.rect(27, 27, 31, 31, TAN[1])
        t.px(26, 26, MARBLE[3]), t.px(25, 28, MARBLE[3]), t.px(28, 25, MARBLE[3])
        t.px(29, 29, "547e64"), t.px(30, 28, "92a984"), t.px(28, 30, "547e64")


def mosaic(t):
    # 2 px tesserae in a diamond; cream ground so the tile also reads as a repeat.
    for j in range(16):
        for i in range(16):
            d = abs(i - 7.5) + abs(j - 7.5)
            if d < 2:
                c, s = GOLD[1], GOLD[2]
            elif d < 4.5:
                c, s = TEAL[2], TEAL[3]
            elif d < 6.5:
                c, s = MARBLE[0], MARBLE[1]
            elif d < 8.5:
                c, s = "a24b6f", "753c54"
            elif d > 13.5:
                c, s = TEAL[2], TEAL[3]
            else:
                c, s = MARBLE[1], MARBLE[2]
            t.rect(i * 2, j * 2, i * 2 + 1, j * 2 + 1, c)
            t.px(i * 2 + 1, j * 2 + 1, s)


def planks(t, seed, worn=False):
    rnd = random.Random(seed)
    for b in range(4):
        y = b * 8
        base = WOOD[2] if not (worn and b == 2) else WOOD[3]
        t.rect(0, y, t.w - 1, y + 7, base)
        t.hl(0, t.w - 1, y, WOOD[1] if base == WOOD[2] else WOOD[2])
        t.hl(0, t.w - 1, y + 7, WOOD[4])
        for _ in range(5):
            gx, gy = rnd.randint(0, t.w - 1), y + rnd.randint(2, 5)
            for k in range(rnd.randint(3, 7)):
                t.px(gx + k, gy, rnd.choice((WOOD[1], WOOD[3])) if base == WOOD[2] else WOOD[4])
        jx = rnd.randint(0, t.w - 1)
        t.vl(jx, y + 1, y + 6, WOOD[4])
        for nx in (jx - 2, jx + 2):
            t.px(nx, y + 2, WOOD[0]), t.px(nx, y + 5, WOOD[0])
    if worn:
        t.rect(18, 9, 27, 14, WOOD[0])
        t.hl(18, 27, 9, "fbb954")
        t.hl(18, 27, 14, WOOD[2])
        t.px(19, 11, WOOD[4]), t.px(26, 11, WOOD[4])
        for x, y in ((3, 27), (4, 28), (5, 28), (6, 29), (7, 29)):
            t.px(x, y, WOOD[4])
        t.px(9, 22, "547e64"), t.px(10, 22, "374e4a"), t.px(29, 30, "547e64")


def sand(t, seed):
    rnd = random.Random(seed)
    t.fill("fbb954")
    for _ in range(46):
        x, y = rnd.randint(0, 31), rnd.randint(0, 31)
        t.px(x, y, "e6904e")
        if rnd.random() < 0.5:
            t.px(x + 1, y, "e6904e")
    for _ in range(16):
        t.px(rnd.randint(0, 31), rnd.randint(0, 31), "fbff86")
    for _ in range(4):                      # raked ripples
        x, y = rnd.randint(0, 31), rnd.randint(0, 31)
        for k in range(6):
            t.px(x + k, y + (k // 3), "e6904e")
    for _ in range(3):
        x, y = rnd.randint(0, 31), rnd.randint(0, 31)
        t.px(x, y, "cd683d"), t.px(x, y - 1, "fbff86")


def grass(t, seed):
    rnd = random.Random(seed)
    t.fill("547e64")
    for _ in range(9):
        x, y = rnd.randint(0, 31), rnd.randint(0, 31)
        for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1), (2, 1), (-1, 0)):
            t.px(x + dx, y + dy, "374e4a")
    for _ in range(12):
        x, y = rnd.randint(0, 31), rnd.randint(0, 31)
        t.px(x, y, "92a984"), t.px(x - 1, y - 1, "92a984"), t.px(x + 1, y - 1, "92a984")
    for _ in range(3):
        x, y = rnd.randint(0, 31), rnd.randint(0, 31)
        t.px(x, y, "b2ba90")


def quay(t, seed):
    blocks(t, 16, 8, (STONE[0], STONE[1], STONE[3], STONE[2]), seed)
    rnd = random.Random(seed)
    for y in range(16, 32):                 # the wet lower courses
        for x in range(32):
            c = t.get(x, y)
            t.px(x, y, {STONE[0]: STONE[1], STONE[1]: STONE[2], STONE[2]: STONE[3]}.get(c, c))
    for x in range(32):
        drop = rnd.choice((0, 0, 1, 1, 2, 3))
        t.px(x, 15, LEAF[3])
        for k in range(drop):
            t.px(x, 16 + k, LEAF[2] if k == 0 else LEAF[3])
    t.hl(0, 31, 30, "484a77")
    t.hl(0, 31, 31, "4d65b4")
    for x in range(1, 32, 5):
        t.px(x, 30, "8fd3ff"), t.px(x + 1, 30, "4d9be6")


def bricks(t, seed):
    rnd = random.Random(seed)
    t.fill(TAN[1])
    for row in range(8):
        y = row * 4
        off = 4 * (row % 2)
        for bx in range(off, off + 32, 8):
            base = rnd.choice(("cd683d", "cd683d", "cd683d", "9e4539", "b33831"))
            t.rect(bx, y, bx + 6, y + 2, base)
            t.hl(bx, bx + 6, y, "e6904e" if base == "cd683d" else "cd683d")
            if rnd.random() < 0.3:
                t.px(bx + rnd.randint(1, 5), y + 1, "9e4539")
        t.hl(0, 31, y + 3, TAN[2] if row % 4 == 3 else TAN[1])


def ivy(t, seed, start=(3, 31)):
    rnd = random.Random(seed)
    x, y = start
    while y > 2:
        t.px(x, y, LEAF[3])
        if rnd.random() < 0.55:
            side = rnd.choice((-1, 1))
            lx = x + side * rnd.randint(1, 3)
            t.px(lx, y, LEAF[2]), t.px(lx + side, y, LEAF[1]), t.px(lx, y - 1, LEAF[1])
            if rnd.random() < 0.4:
                t.px(lx + side, y - 1, LEAF[0])
        x += rnd.choice((-1, 0, 0, 1))
        y -= 1


def travertine(t, seed):
    rnd = random.Random(seed)
    t.fill(TAN[1])
    for row in range(2):
        y = row * 16
        off = 8 * row
        t.hl(0, 31, y, TAN[0])
        t.hl(0, 31, y + 15, TAN[2])
        for bx in (off, off + 16):
            t.vl(bx + 15, y, y + 15, TAN[2])
            t.px(bx + 15, y + 15, TAN[3])
    for _ in range(26):
        x, y = rnd.randint(0, 31), rnd.randint(0, 31)
        if t.get(x, y) == TAN[1]:
            t.px(x, y, TAN[2])
            if rnd.random() < 0.5:
                t.px(x + 1, y, TAN[2])
    for _ in range(8):
        x, y = rnd.randint(0, 31), rnd.randint(1, 30)
        if t.get(x, y) == TAN[1]:
            t.px(x, y, TAN[0])


def roof_tiles(t):
    for row in range(4):
        y = row * 8
        off = 4 * (row % 2)
        for bx in range(off, off + 32, 8):
            t.rect(bx, y, bx + 7, y + 7, RED[1])
            t.vl(bx, y, y + 6, RED[2])
            t.vl(bx + 7, y, y + 6, RED[2])
            t.hl(bx + 2, bx + 4, y + 1, RED[0])
            t.px(bx + 3, y + 2, RED[0])
            t.hl(bx + 1, bx + 6, y + 7, RED[3])
            t.px(bx, y + 6, RED[3]), t.px(bx + 7, y + 6, RED[3])
            t.px(bx, y + 7, RED[2]), t.px(bx + 7, y + 7, RED[2])


def siding(t, seed):
    rnd = random.Random(seed)
    for b in range(4):
        y = b * 8
        t.rect(0, y, 31, y + 7, TEAL[2])
        t.hl(0, 31, y, TEAL[1])
        t.hl(0, 31, y + 7, TEAL[3])
        jx = rnd.randint(0, 31)
        t.vl(jx, y + 1, y + 6, TEAL[3])
        for _ in range(3):
            gx, gy = rnd.randint(0, 31), y + rnd.randint(2, 5)
            for k in range(rnd.randint(2, 5)):
                t.px(gx + k, gy, TEAL[3])
    for x, y in ((6, 13), (7, 13), (22, 26), (23, 27), (22, 27)):
        t.px(x, y, TAN[2])


def seats(t):
    for step in range(4):
        y = step * 8
        t.hl(0, 31, y, MARBLE[0])
        t.rect(0, y + 1, 31, y + 2, MARBLE[1])
        t.hl(0, 31, y + 3, MARBLE[3])
        t.rect(0, y + 4, 31, y + 7, MARBLE[2])
        for x in range((step % 2) * 8, 32, 16):
            t.vl(x, y + 4, y + 7, MARBLE[3])
            t.px(x, y + 1, MARBLE[2])


# --------------------------------------------------------------------------
# Strips (32x16) and architectural members


def curb(t):
    t.hl(0, 31, 0, MARBLE[0])
    t.rect(0, 1, 31, 3, MARBLE[1])
    t.hl(0, 31, 4, MARBLE[3])
    t.rect(0, 5, 31, 12, MARBLE[2])
    t.hl(0, 31, 5, MARBLE[1])
    t.rect(0, 13, 31, 14, MARBLE[4])
    t.hl(0, 31, 15, STONE[3])
    for x in (0, 16):
        t.vl(x, 1, 12, MARBLE[3])
    t.px(9, 9, MARBLE[3]), t.px(10, 9, MARBLE[3]), t.px(25, 7, MARBLE[3])


def gutter(t):
    t.rect(0, 0, 31, 3, STONE[1])
    t.hl(0, 31, 0, STONE[0])
    t.hl(0, 31, 3, STONE[2])
    t.rect(0, 4, 31, 11, STONE[3])
    t.hl(0, 31, 4, INK)
    for x in range(2, 32, 9):
        t.hl(x, x + 2, 8, "4d65b4"), t.px(x + 3, 8, "8fd3ff")
    t.rect(0, 12, 31, 15, STONE[1])
    t.hl(0, 31, 12, STONE[0])
    t.hl(0, 31, 15, STONE[2])
    for x in (0, 11, 22):
        t.vl(x, 0, 3, STONE[2]), t.vl(x + 5, 12, 15, STONE[2])
    for x in range(12, 21, 2):              # drain grate
        t.vl(x, 4, 11, STONE[2])
        t.px(x, 4, STONE[0])


def dock_fascia(t):
    t.hl(0, 31, 0, WOOD[0])
    t.hl(0, 31, 1, WOOD[1])
    t.rect(0, 2, 31, 12, WOOD[3])
    for y, x0, n in ((4, 2, 9), (7, 14, 12), (10, 5, 7), (9, 24, 6)):
        t.hl(x0, x0 + n, y, WOOD[2])
    t.rect(0, 13, 31, 15, WOOD[4])
    for x in (4, 20):
        t.rect(x, 5, x + 2, 7, STONE[2])
        t.px(x, 5, STONE[0]), t.px(x + 2, 7, STONE[3])
    t.vl(15, 2, 12, WOOD[4])


def rope_rail(t):
    t.rect(0, 2, 3, 15, WOOD[2])
    t.vl(0, 2, 15, WOOD[3]), t.vl(3, 2, 15, WOOD[4])
    t.rect(0, 0, 3, 1, WOOD[0])
    t.hl(0, 3, 2, WOOD[1])
    for base in (4, 10):
        for x in range(4, 32):
            sag = round(3 * math.sin(math.pi * (x - 4) / 27))
            t.px(x, base + sag, TAN[1] if x % 2 else TAN[2])
            t.px(x, base + sag + 1, TAN[3] if x % 3 == 0 else None)


def steps(t, tones):
    light, tread, riser, shadow = tones
    for s in range(2):
        y = s * 8
        t.hl(0, 31, y, light)
        t.rect(0, y + 1, 31, y + 2, tread)
        t.rect(0, y + 3, 31, y + 6, riser)
        t.hl(0, 31, y + 3, tread)
        t.hl(0, 31, y + 7, shadow)
        for x in range(s * 8, 32, 16):
            t.vl(x, y + 4, y + 6, shadow)


KEY = ["XXXXXXX.", "X.....X.", "X.XXX.X.", "X.X.X.X.", "X.X...X.", "X.XXXXXX"]


def greek_key(t):
    t.fill(MARBLE[1])
    t.hl(0, 31, 0, MARBLE[0])
    t.hl(0, 31, 2, MARBLE[2])
    t.hl(0, 31, 13, MARBLE[2])
    t.hl(0, 31, 15, MARBLE[3])
    for unit in range(4):
        for j, row in enumerate(KEY):
            for i, ch in enumerate(row):
                if ch == "X":
                    x, y = unit * 8 + i, 5 + j
                    t.px(x, y, MARBLE[0])
        for j, row in enumerate(KEY):
            for i, ch in enumerate(row):
                x, y = unit * 8 + i, 5 + j
                if ch == "X" and t.get(x + 1, y + 1) == MARBLE[1]:
                    t.px(x + 1, y + 1, MARBLE[2])


def dentils(t):
    t.hl(0, 31, 0, MARBLE[0])
    t.hl(0, 31, 1, MARBLE[1])
    t.hl(0, 31, 2, MARBLE[2])
    t.rect(0, 3, 31, 4, MARBLE[1])
    t.rect(0, 5, 31, 10, MARBLE[3])
    for x in range(0, 32, 4):
        t.rect(x, 5, x + 2, 9, MARBLE[1])
        t.hl(x, x + 2, 5, MARBLE[0])
        t.vl(x + 2, 6, 9, MARBLE[2])
    t.hl(0, 31, 11, MARBLE[2])
    t.hl(0, 31, 12, MARBLE[0])
    t.rect(0, 13, 31, 14, MARBLE[1])
    t.hl(0, 31, 15, MARBLE[3])


def architrave(t):
    for band in range(3):
        y = band * 5
        t.hl(0, 31, y, MARBLE[0])
        t.rect(0, y + 1, 31, y + 3, MARBLE[1])
        t.hl(0, 31, y + 4, MARBLE[2])
    t.hl(0, 31, 15, MARBLE[3])
    t.vl(0, 1, 14, MARBLE[2])


def laurel_unit(t, x, y, flip=False):
    """One 8 px sprig of gold laurel on a stem at row y."""
    def put(i, dy, c):
        t.px(x + (7 - i if flip else i), y + dy, c)
    for i in range(8):
        put(i, 0, GOLD[2])
    put(0, 0, GOLD[0])
    for dy in (-1, 1):
        put(2, dy, GOLD[1]), put(3, 2 * dy, GOLD[1]), put(4, 3 * dy, GOLD[1])
        put(5, 3 * dy, GOLD[0]), put(4, 2 * dy, GOLD[2])
        put(6, dy, GOLD[1]), put(7, 2 * dy, GOLD[1])
    put(3, 1, GOLD[3])


def laurel(t):
    t.fill(MARBLE[1])
    t.hl(0, 31, 0, MARBLE[0])
    t.hl(0, 31, 15, MARBLE[3])
    t.hl(0, 31, 1, MARBLE[2])
    t.hl(0, 31, 14, MARBLE[2])
    for x in range(0, 32, 8):
        laurel_unit(t, x, 8)


def awning(t, scallop=False):
    for x in range(32):
        stripe = (x // 4) % 2
        tones = (TEAL[0], TEAL[1], TEAL[2], TEAL[3]) if stripe == 0 else (MARBLE[0], MARBLE[0], MARBLE[1], MARBLE[2])
        edge = x % 4
        for y in range(16):
            if scallop:
                cx = (x // 8) * 8 + 3.5
                limit = 7 + math.sqrt(max(0.0, 20 - (x - cx) ** 2))
                if y > limit:
                    continue
                c = tones[3] if y >= limit - 1 else (tones[2] if y >= 5 else tones[1])
            else:
                c = tones[1] if y < 9 else tones[2]
                if y == 0:
                    c = TEAL[3]
            if edge == 0 and c == tones[1]:
                c = tones[0]
            t.px(x, y, c)


CAPITAL = [
    "WWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWW",
    "CCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCC",
    "SSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSS",
    "OWWWWWO.CWCSCWCSCWCSCWCS.OWWWWWO",
    "WCSSSCWOCWCSCWCSCWCSCWCSOWCSSSCW",
    "WSOWOSCWSSSSSSSSSSSSSSSSWCSOWOSW",
    "WSWCWSCWOOOOOOOOOOOOOOOOWCSWCWSW",
    "WSOOOSCO.WCSWCSWCSWCSWCS.OCSOOSW",
    "WCSSSCO..WCSWCSWCSWCSWCS..OCSSCW",
    "OWWWWO...WCSWCSWCSWCSWCS...OWWWO",
    ".OOOO....WCSWCSWCSWCSWCS....OOO.",
    ".........WCSWCSWCSWCSWCS........",
    ".........WCSWCSWCSWCSWCS........",
    ".........WCSWCSWCSWCSWCS........",
    ".........WCSWCSWCSWCSWCS........",
    ".........WCSWCSWCSWCSWCS........",
]
BASE = [
    ".........WCSWCSWCSWCSWCS........",
    ".........WCSWCSWCSWCSWCS........",
    ".........WCSWCSWCSWCSWCS........",
    "........OOOOOOOOOOOOOOOOO.......",
    ".......WWWWWWWWWWWWWWWWWWW......",
    "......WCCCCCCCCCCCCCCCCCCSO.....",
    "......OSSSSSSSSSSSSSSSSSSSO.....",
    ".......OCCCCCCCCCCCCCCCCSO......",
    ".......OSSSSSSSSSSSSSSSSSO......",
    ".....WWWWWWWWWWWWWWWWWWWWWW.....",
    "....WCCCCCCCCCCCCCCCCCCCCCSO....",
    "....OSSSSSSSSSSSSSSSSSSSSSSO....",
    "WWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWW",
    "CCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCS",
    "CCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCS",
    "OOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOO",
]
MKEY = {"W": MARBLE[0], "C": MARBLE[1], "S": MARBLE[2], "O": MARBLE[3]}


def shaft(t, cracked=False):
    pattern = [MARBLE[2], MARBLE[0], MARBLE[1]]
    for x in range(16):
        c = pattern[x % 3]
        if x >= 11:
            c = {MARBLE[0]: MARBLE[1], MARBLE[1]: MARBLE[2], MARBLE[2]: MARBLE[3]}[c]
        if x == 0:
            c = MARBLE[3]
        if x == 15:
            c = MARBLE[4]
        t.vl(x, 0, 31, c)
    for y in (15, 31):
        for x in range(1, 15):
            t.px(x, y, MARBLE[2] if t.get(x, y) != MARBLE[3] else MARBLE[3])
    if cracked:
        x = 9
        for y in range(4, 24):
            t.px(x, y, MARBLE[4])
            t.px(x - 1, y, MARBLE[3])
            x += (y % 3 == 0) - (y % 5 == 0)
        t.rect(2, 26, 5, 28, MARBLE[3]), t.px(3, 27, MARBLE[4])
        t.px(12, 9, "547e64"), t.px(13, 10, "374e4a"), t.px(12, 10, "547e64")


def dock_post(t):
    for x in range(16):
        c = WOOD[2] if 2 <= x <= 11 else (WOOD[3] if x < 14 else WOOD[4])
        if x in (3, 4):
            c = WOOD[1]
        if x in (0, 15):
            c = WOOD[4]
        t.vl(x, 0, 31, c)
    for x, y0, y1 in ((6, 2, 9), (9, 12, 22), (5, 16, 27), (11, 3, 7)):
        t.vl(x, y0, y1, WOOD[3])
    for y in range(4, 8):                   # rope lashing
        for x in range(16):
            t.px(x, y, TAN[1] if (x + y) % 2 else TAN[2])
    t.hl(0, 15, 8, WOOD[4])
    t.rect(0, 20, 15, 22, STONE[2])         # iron band
    t.hl(0, 15, 20, STONE[0])
    t.hl(0, 15, 22, STONE[3])
    t.px(4, 21, STONE[0]), t.px(11, 21, STONE[0])
    for y in range(27, 32):                 # tide line
        for x in range(16):
            c = t.get(x, y)
            t.px(x, y, {WOOD[1]: WOOD[2], WOOD[2]: WOOD[3], WOOD[3]: WOOD[4]}.get(c, c))
    for x in range(0, 16, 3):
        t.px(x, 27, LEAF[3]), t.px(x + 1, 28, LEAF[2])


def post_top(t):
    t.fill(WOOD[2])
    for r, c in ((7, WOOD[3]), (5, WOOD[1]), (3, WOOD[3]), (1, WOOD[0])):
        for y in range(16):
            for x in range(16):
                if abs(math.hypot(x - 7.5, y - 7.5) - r) < 0.6:
                    t.px(x, y, c)
    for i in range(16):
        t.px(i, 0, WOOD[4]), t.px(i, 15, WOOD[4]), t.px(0, i, WOOD[4]), t.px(15, i, WOOD[4])
    t.px(7, 7, WOOD[4]), t.px(8, 8, WOOD[4])


def disc(t, cx, cy, r, fn):
    for y in range(t.h):
        for x in range(t.w):
            d = math.hypot(x - cx, y - cy)
            if d <= r:
                t.px(x, y, fn(x, y, d))


def life_ring(t):
    def tone(x, y, d):
        if d < 3.2:
            return None
        quad = (x - 7.5) * (y - 7.5)
        red = abs(x - 7.5) < 2.2 or abs(y - 7.5) < 2.2
        if d > 6.6 or d < 3.9:
            return RED[3] if red else MARBLE[3]
        if red:
            return RED[0] if (x < 7 and y < 7) else RED[1]
        return MARBLE[0] if quad > 0 and x < 8 else MARBLE[1]
    disc(t, 7.5, 7.5, 7.4, tone)


ANCHOR = [
    "......OOOO......",
    ".....OL..LO.....",
    ".....O....O.....",
    "......OLLO......",
    "...OOOOLLOOOO...",
    "...OLLLLLLLLO...",
    "...OOOOLBOOOO...",
    "......OLBO......",
    "O.....OLBO.....O",
    "OO....OLBO....OO",
    "OLO...OLBO...OBO",
    "OLLO..OLBO..OBBO",
    ".OLLOOOLBOOOBBO.",
    "..OLLLLLBBBBBO..",
    "...OOLLLBBBOO...",
    ".....OOOOOO.....",
]
BOLLARD = [
    "................",
    "....OOOOOOOO....",
    "...OLLLLBBBBO...",
    "..OLLBBBBBBDDO..",
    "..OBBBBBBBDDDO..",
    "...OOBBBBDDOO...",
    "....TORRRROT....",
    "...TRTBBBDTRT...",
    "...RT.OBDO.TR...",
    "...TRTOBDOTRT...",
    "....TRRBDRRT....",
    ".....OBBDDO.....",
    "....OLBBBDDO....",
    "...OLBBBBBDDO...",
    "..OOOOOOOOOOOO..",
    "..DDDDDDDDDDDD..",
]
LION = [
    "....OOOOOOOO....",
    "..OOSSGSSGSSOO..",
    ".OSGSOOOOOOSGSO.",
    ".OSOOGGLLGGOOSO.",
    "OSGOGGLLLLGGOGSO",
    "OSOGGDGLLGDGGOSO",
    "OGOGGDGLLGDGGOGO",
    "OSOGGGGLLGGGGOSO",
    "OSOGGGDDDDGGGOSO",
    "OGOGSGGDDGGSGOGO",
    "OSOOGSDKKDSGOOSO",
    ".OSOGGDKKDGGOSO.",
    ".OSGOGGDDGGOGSO.",
    "..OSSOOGGOOSSO..",
    "...OOSGSSGSOO...",
    ".....OOOOOO.....",
]
TORCH = [
    ".......Y........",
    "......YWY.......",
    ".....RYWYR......",
    ".....RFYWFR.....",
    "....RFYWWYFR....",
    "....RFFYYFFR....",
    ".....RFFFFR.....",
    "....GGGGGGGG....",
    "....OLBBBBDO....",
    ".....OLBBDO.....",
    "......OBDO......",
    "......OBDO..OO..",
    "......OBDOOOBO..",
    "......OBBBBBO...",
    ".......OOOOO....",
    "................",
]
# A wall sconce in profile, the wall on the right: a small cup on a stem, a thin arm and a wall
# plate. The model turns the cup into a round bowl and builds the arm and plate as thin bars.
SCONCE = [
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    ".....GGGGGG.....",
    ".....OLBBDO.....",
    "......OBDO....O.",
    ".......BD.....B.",
    ".......BD.....B.",
    ".......BBBBBBBB.",
    ".......OO.....B.",
    "..............O.",
    "................",
    "................",
]
SACKS = [
    "................",
    "................",
    ".....OO.........",
    "....OTTO........",
    "...OLTTTO..OO...",
    "..OLLTTTSOOTTO..",
    "..OLTTTTSOLTTSO.",
    ".OLLTTTTSOLTTTSO",
    ".OLTTTTSSOLTTTSO",
    ".OLTTTTSSOLTTSSO",
    ".OLTTTSSSOLTTSSO",
    ".OTTTTSSSOTTTSSO",
    "..OTTSSSOOTTSSO.",
    "...OOOOOO.OOOO..",
    "..DDDDDDDDDDDDD.",
    "................",
]
IRON = {"O": STONE[3], "L": STONE[0], "B": STONE[1], "D": STONE[2], "T": TAN[2], "R": TAN[1]}
GOLDKEY = {"O": GOLD[4], "S": GOLD[3], "G": GOLD[1], "L": GOLD[0], "D": GOLD[2], "K": INK}
FIRE = {"R": "ea4f36", "F": "f79617", "Y": "f9c22b", "W": "fbff86", "G": GOLD[1], "O": STONE[3], "L": STONE[0],
        "B": STONE[1], "D": STONE[2]}
BURLAP = {"O": TAN[3], "L": TAN[0], "T": TAN[1], "S": TAN[2], "D": STONE[3]}


def rope_coil(t):
    def tone(x, y, d):
        if d < 1.2:
            return STONE[3]
        ring = int(d * 1.15)
        ang = math.atan2(y - 8, x - 8)
        c = TAN[1] if ring % 2 else TAN[2]
        if d > 6.4:
            return TAN[3]
        return TAN[0] if (ring % 2 and ang < -1.0) else c
    disc(t, 7.5, 8, 7.2, tone)
    t.px(14, 12, TAN[1]), t.px(15, 13, TAN[2]), t.px(15, 14, TAN[3])


def clock(t):
    def tone(x, y, d):
        if d > 6.6:
            return GOLD[3]
        if d > 5.4:
            return GOLD[1] if (x + y) < 15 else GOLD[2]
        return MARBLE[0] if d < 4.8 else MARBLE[1]
    disc(t, 7.5, 7.5, 7.4, tone)
    for x, y in ((7, 3), (8, 3), (12, 7), (12, 8), (7, 12), (8, 12), (3, 7), (3, 8)):
        t.px(x, y, MARBLE[3])
    t.vl(7, 5, 8, INK), t.px(8, 8, INK), t.px(9, 9, INK), t.px(10, 9, INK)
    t.px(7, 8, "e83b3b")


def crate_top(t):
    t.fill(WOOD[1])
    for y in (5, 10):
        t.hl(1, 14, y, WOOD[2])
    for y in (1, 6, 11):
        t.hl(1, 14, y, WOOD[0])
    for i in range(16):
        t.px(i, 0, WOOD[3]), t.px(i, 15, WOOD[4]), t.px(0, i, WOOD[3]), t.px(15, i, WOOD[4])
    for x, y in ((2, 2), (13, 2), (2, 13), (13, 13)):
        t.px(x, y, WOOD[4])


def crate_side(t):
    t.fill(WOOD[1])
    for y in range(4, 28):
        for x in range(4, 28):
            band = (x + y) // 4 % 2
            t.px(x, y, WOOD[0] if band else WOOD[1])
            if (x + y) % 4 == 3:
                t.px(x, y, WOOD[2])
    for i in range(32):
        for k in range(4):
            edge_c = WOOD[2] if k in (0, 3) else WOOD[1]
            t.px(i, k, edge_c), t.px(i, 31 - k, edge_c), t.px(k, i, edge_c), t.px(31 - k, i, edge_c)
    for i in range(32):
        t.px(i, 0, WOOD[3]), t.px(0, i, WOOD[3]), t.px(i, 31, WOOD[4]), t.px(31, i, WOOD[4])
    t.hl(1, 30, 1, WOOD[0])
    for x, y in ((2, 2), (29, 2), (2, 29), (29, 29)):
        t.px(x, y, WOOD[4])
    # stencilled anchor mark
    for x, y in ((15, 10), (16, 10), (15, 11), (16, 11), (13, 12), (14, 12), (15, 12), (16, 12), (17, 12), (18, 12),
                 (15, 13), (16, 13), (15, 14), (16, 14), (15, 15), (16, 15), (15, 16), (16, 16), (11, 15), (20, 15),
                 (11, 16), (20, 16), (12, 17), (19, 17), (13, 18), (14, 18), (15, 18), (16, 18), (17, 18), (18, 18),
                 (15, 17), (16, 17)):
        t.px(x, y, TEAL[3])


def barrel(t):
    for y in range(32):
        bulge = round(2 * math.sin(math.pi * y / 31))
        x0, x1 = 3 - bulge, 12 + bulge
        for x in range(x0, x1 + 1):
            f = (x - x0) / (x1 - x0)
            c = WOOD[1] if f < 0.3 else (WOOD[2] if f < 0.7 else WOOD[3])
            if (x - x0) % 3 == 0:
                c = WOOD[3] if c != WOOD[3] else WOOD[4]
            t.px(x, y, c)
        t.px(x0, y, WOOD[4]), t.px(x1, y, WOOD[4])
    for y0 in (5, 24):
        for y in (y0, y0 + 1):
            bulge = round(2 * math.sin(math.pi * y / 31))
            for x in range(3 - bulge, 13 + bulge):
                t.px(x, y, STONE[0] if (y == y0 and x < 7) else (STONE[1] if y == y0 else STONE[2]))
    for x in range(3, 13):
        t.px(x, 0, WOOD[0]), t.px(x, 1, WOOD[1]), t.px(x, 31, WOOD[4])
    t.px(3, 0, WOOD[4]), t.px(12, 0, WOOD[4])
    t.px(8, 14, STONE[3]), t.px(8, 15, STONE[2])


def amphora(t):
    clay = ("e6904e", "cd683d", "9e4539", "7a3045")
    profile = [0, 0, 3, 3, 2, 2, 2, 3, 4, 5, 6, 6, 7, 7, 7, 7, 7, 7, 6, 6, 5, 5, 4, 4, 3, 3, 2, 2, 1, 1, 3, 4]
    cells = set()
    for y, half in enumerate(profile):
        for x in range(8 - half, 8 + half):
            cells.add((x, y))
    shade_mask(t, cells, clay)
    for y in (12, 13):
        for x in range(2, 14):
            if (x, y) in cells and t.get(x, y) != clay[3]:
                t.px(x, y, "6e2727" if (x + y) % 2 else "45293f")
    for y in range(4, 11):                  # handles
        t.px(3 if y < 8 else 2, y, clay[2]), t.px(12 if y < 8 else 13, y, clay[3])
    t.px(4, 4, clay[2]), t.px(11, 4, clay[3]), t.px(3, 11, clay[2]), t.px(12, 11, clay[3])
    t.hl(5, 10, 2, clay[0])


def bench(t):
    t.rect(1, 3, 30, 6, MARBLE[1])
    t.hl(1, 30, 3, MARBLE[0])
    t.hl(1, 30, 6, MARBLE[2])
    t.hl(1, 30, 7, MARBLE[3])
    t.px(1, 3, MARBLE[3]), t.px(30, 3, MARBLE[3])
    for x0 in (3, 24):
        t.rect(x0, 8, x0 + 4, 14, MARBLE[1])
        t.vl(x0, 8, 14, MARBLE[0])
        t.vl(x0 + 4, 8, 14, MARBLE[3])
        t.px(x0 + 2, 10, MARBLE[2]), t.px(x0 + 2, 12, MARBLE[2])
        t.hl(x0 - 1, x0 + 5, 14, MARBLE[2])
    t.hl(2, 29, 15, STONE[3])


FONT3 = {
    "A": ["010", "101", "111", "101", "101"], "R": ["110", "101", "110", "101", "101"],
    "E": ["111", "100", "110", "100", "111"], "N": ["101", "111", "111", "111", "101"],
    "I": ["111", "010", "010", "010", "111"], "V": ["101", "101", "101", "101", "010"],
    "L": ["100", "100", "100", "100", "111"], "S": ["011", "100", "010", "001", "110"],
    "T": ["111", "010", "010", "010", "010"], "C": ["011", "100", "100", "100", "011"],
    "K": ["101", "110", "100", "110", "101"], "D": ["110", "101", "101", "101", "110"],
    "O": ["010", "101", "101", "101", "010"],
}
FONT5 = {
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
}


def text(t, x, y, s, c, font=FONT3, scale=1, shadow=None):
    for ch in s:
        glyph = font[ch]
        for j, row in enumerate(glyph):
            for i, bit in enumerate(row):
                if bit == "1":
                    for dy in range(scale):
                        for dx in range(scale):
                            if shadow:
                                t.px(x + i * scale + dx + 1, y + j * scale + dy + 1, shadow)
        for j, row in enumerate(glyph):
            for i, bit in enumerate(row):
                if bit == "1":
                    t.rect(x + i * scale, y + j * scale, x + i * scale + scale - 1, y + j * scale + scale - 1, c)
        x += (len(glyph[0]) + 1) * scale


def arrow_sign(t):
    for y in range(3, 13):
        reach = 25 + (4 - abs(y - 7.5)) * 1.4
        for x in range(1, int(reach) + 1):
            t.px(x, y, WOOD[0] if y < 6 else WOOD[1])
        t.px(int(reach), y, WOOD[3])
    t.hl(1, 25, 3, "fbb954")
    t.hl(1, 25, 12, WOOD[3])
    t.vl(1, 3, 12, WOOD[3])
    text(t, 3, 5, "ARENA", WOOD[4])
    t.px(22, 4, STONE[0]), t.px(2, 4, STONE[0])
    t.rect(14, 13, 16, 15, WOOD[3])


# --------------------------------------------------------------------------
# Colosseum and gates


def ashlar_fill(t, x0, y0, x1, y1, keep=None):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if keep is not None and (x, y) not in keep:
                continue
            row = (y - y0) // 8
            c = MARBLE[1]
            if (y - y0) % 8 == 0:
                c = MARBLE[0]
            if (y - y0) % 8 == 7:
                c = MARBLE[2]
            if (x - x0 + 8 * (row % 2)) % 16 == 15:
                c = MARBLE[2]
            t.px(x, y, c)


def arch_opening(cx, spring_y, r, bottom):
    cells = set()
    for y in range(spring_y - r, bottom + 1):
        for x in range(int(cx - r), int(cx + r) + 2):
            if y >= spring_y:
                if abs(x - cx) <= r:
                    cells.add((x, y))
            elif math.hypot(x - cx, y - spring_y) <= r:
                cells.add((x, y))
    return cells


def arcade(t, mode):
    """48x48 colosseum bay; half pilasters at each side join up when bays repeat."""
    ashlar_fill(t, 0, 0, 47, 47)
    opening = arch_opening(23.5, 24, 14, 43)
    ring = arch_opening(23.5, 24, 17, 43) - opening
    for (x, y) in ring:
        d = math.hypot(x - 23.5, y - 24) if y < 24 else abs(x - 23.5)
        t.px(x, y, MARBLE[0] if d < 16 else MARBLE[2])
    for (x, y) in ring:
        if y < 24 and int(math.degrees(math.atan2(24 - y, x - 23.5))) % 20 == 0:
            t.px(x, y, MARBLE[2])
    for (x, y) in opening:
        depth = y - 10
        dark = depth > 14 or (depth > 6 and (x + y) % 2 == 0) or (depth > 2 and (x % 2 == 0 and y % 2 == 0))
        t.px(x, y, STONE[3] if dark else MARBLE[4])
    for (x, y) in opening:
        if any(n not in opening for n in ((x - 1, y), (x + 1, y), (x, y - 1))):
            t.px(x, y, MARBLE[3])
    t.rect(20, 5, 27, 11, MARBLE[1])        # keystone
    t.hl(20, 27, 5, MARBLE[0]), t.vl(20, 6, 11, MARBLE[0]), t.vl(27, 6, 11, MARBLE[3]), t.hl(21, 26, 11, MARBLE[2])
    for x0, light in ((0, True), (43, False)):   # half pilasters
        t.rect(x0, 4, x0 + 4, 43, MARBLE[1])
        t.vl(x0 + (1 if light else 3), 6, 41, MARBLE[0] if light else MARBLE[2])
        t.vl(x0 + (4 if light else 0), 4, 43, MARBLE[3])
        t.rect(x0, 4, x0 + 4, 6, MARBLE[0])
        t.hl(x0, x0 + 4, 7, MARBLE[3])
        t.rect(x0, 40, x0 + 4, 43, MARBLE[1])
        t.hl(x0, x0 + 4, 40, MARBLE[3])
    t.rect(0, 0, 47, 1, MARBLE[0])
    t.hl(0, 47, 2, MARBLE[1])
    t.hl(0, 47, 3, MARBLE[3])
    t.rect(0, 44, 47, 46, MARBLE[1])
    t.hl(0, 47, 44, MARBLE[0])
    t.hl(0, 47, 47, MARBLE[4])
    if mode == "portcullis":
        for x in range(11, 37, 5):
            for y in range(10, 44):
                if (x, y) in opening:
                    t.px(x, y, STONE[1]), t.px(x + 1, y, STONE[2])
        for y in (18, 26, 34):
            for x in range(9, 39):
                if (x, y) in opening:
                    t.px(x, y, STONE[1])
                    if (x, y + 1) in opening:
                        t.px(x, y + 1, STONE[3])
        for x in range(11, 37, 5):
            t.px(x, 43, STONE[0])
    elif mode == "statue":
        figure = set()
        for y in range(17, 40):
            half = 2 if y < 21 else (1 if y < 22 else (4 if y < 26 else 3 + (y - 26) // 7))
            for x in range(24 - half, 24 + half):
                figure.add((x, y))
        shade_mask(t, figure, MARBLE)
        t.rect(18, 40, 29, 43, MARBLE[1])
        t.hl(18, 29, 40, MARBLE[0]), t.hl(18, 29, 43, MARBLE[3])
        t.px(26, 27, MARBLE[2]), t.px(25, 30, MARBLE[2]), t.px(24, 33, MARBLE[2])


def upper_tier(t):
    ashlar_fill(t, 0, 0, 47, 47)
    for x0 in (0, 43):
        t.rect(x0, 4, x0 + 4, 43, MARBLE[1])
        t.vl(x0 + 2, 6, 41, MARBLE[0])
        t.vl(x0 + (4 if x0 == 0 else 0), 4, 43, MARBLE[3])
        t.rect(x0, 4, x0 + 4, 6, MARBLE[0]), t.hl(x0, x0 + 4, 7, MARBLE[3])
        t.hl(x0, x0 + 4, 40, MARBLE[3])
    t.rect(0, 0, 47, 1, MARBLE[0]), t.hl(0, 47, 2, MARBLE[1]), t.hl(0, 47, 3, MARBLE[3])
    t.rect(0, 44, 47, 46, MARBLE[1]), t.hl(0, 47, 44, MARBLE[0]), t.hl(0, 47, 47, MARBLE[4])
    t.rect(16, 20, 31, 41, MARBLE[0])       # window frame
    t.rect(18, 22, 29, 39, STONE[3])
    for y in range(22, 30):
        for x in range(18, 30):
            if (x + y) % 2 == 0 or y < 25:
                t.px(x, y, MARBLE[4])
    t.vl(31, 20, 41, MARBLE[3]), t.hl(16, 31, 41, MARBLE[2]), t.hl(14, 33, 42, MARBLE[1]), t.hl(14, 33, 43, MARBLE[3])
    t.hl(17, 30, 21, MARBLE[3]), t.vl(17, 22, 39, MARBLE[3])

    def shield(x, y, d):
        if d > 5.6:
            return GOLD[3]
        if d > 4.3:
            return GOLD[1] if x + y < 34 else GOLD[2]
        return GOLD[0] if d < 1.6 else (GOLD[1] if x + y < 35 else GOLD[2])
    disc(t, 23.5, 11.5, 6.2, shield)


def attic(t):
    for x in range(96):
        t.px(x, 0, MARBLE[0]), t.px(x, 1, MARBLE[1]), t.px(x, 2, MARBLE[3])
    t.rect(0, 3, 95, 8, MARBLE[4])
    for x in range(2, 96, 12):
        t.rect(x, 3, x + 5, 7, MARBLE[1])
        t.hl(x, x + 5, 3, MARBLE[0])
        t.vl(x + 5, 4, 7, MARBLE[2])
        t.hl(x + 1, x + 4, 8, MARBLE[2])
    t.rect(0, 9, 95, 14, MARBLE[1])
    t.hl(0, 95, 9, MARBLE[0])
    t.hl(0, 95, 15, MARBLE[3])
    for x in range(15, 96, 16):
        t.vl(x, 10, 14, MARBLE[2])


def gateway(t):
    """96x112 marble gate surround; the 64x88 arched opening is left transparent."""
    opening = arch_opening(47.5, 56, 32, 111)
    solid = {(x, y) for x in range(96) for y in range(112)} - opening
    ashlar_fill(t, 0, 16, 95, 111, keep=solid)
    ring = (arch_opening(47.5, 56, 38, 111) - opening) & solid
    for (x, y) in ring:
        d = math.hypot(x - 47.5, y - 56) if y < 56 else abs(x - 47.5)
        t.px(x, y, MARBLE[0] if d < 36 else (MARBLE[1] if d < 37 else MARBLE[3]))
        if y < 56 and int(math.degrees(math.atan2(56 - y, x - 47.5))) % 15 == 0:
            t.px(x, y, MARBLE[2])
        if y >= 56 and (y - 56) % 12 == 11:
            t.px(x, y, MARBLE[2])
    for (x, y) in solid:                    # the reveal, one pixel of depth
        if any(n in opening for n in ((x + 1, y), (x - 1, y), (x, y + 1))):
            t.px(x, y, MARBLE[4])
    for x0 in (0, 88):                      # corner pilasters
        t.rect(x0, 16, x0 + 7, 111, MARBLE[1])
        for fx in (x0 + 2, x0 + 5):
            t.vl(fx, 26, 100, MARBLE[2])
            t.vl(fx - 1, 26, 100, MARBLE[0])
        t.vl(x0 + (7 if x0 == 0 else 0), 16, 111, MARBLE[3])
        t.rect(x0, 16, x0 + 7, 19, MARBLE[0])
        t.hl(x0, x0 + 7, 20, MARBLE[1]), t.hl(x0, x0 + 7, 21, MARBLE[3])
        t.px(x0 + 1, 23, MARBLE[3]), t.px(x0 + 6, 23, MARBLE[3]), t.hl(x0 + 2, x0 + 5, 24, MARBLE[3])
        t.rect(x0, 104, x0 + 7, 111, MARBLE[1])
        t.hl(x0, x0 + 7, 104, MARBLE[0]), t.hl(x0, x0 + 7, 103, MARBLE[3]), t.hl(x0, x0 + 7, 111, MARBLE[4])
    # entablature
    t.rect(0, 0, 95, 1, MARBLE[0])
    t.hl(0, 95, 2, MARBLE[1])
    t.hl(0, 95, 3, MARBLE[3])
    t.rect(0, 4, 95, 13, MARBLE[1])
    t.hl(0, 95, 4, MARBLE[0])
    t.hl(0, 95, 14, MARBLE[2])
    t.hl(0, 95, 15, MARBLE[3])
    for x in range(8, 40, 8):
        laurel_unit(t, x, 9), laurel_unit(t, 88 - x, 9, flip=True)
    for dx, dy in ((0, 0), (1, 0), (-1, 0), (2, 0), (0, -1), (1, -1), (0, 1), (1, 1), (0, -2), (1, 2)):
        t.px(47 + dx, 9 + dy, GOLD[1])
    t.px(47, 8, GOLD[0]), t.px(49, 9, GOLD[2]), t.px(48, 10, GOLD[2])
    # keystone with a gold wreath
    t.rect(42, 14, 53, 27, MARBLE[1])
    t.hl(42, 53, 14, MARBLE[0]), t.vl(42, 15, 27, MARBLE[0]), t.vl(53, 15, 27, MARBLE[3]), t.hl(43, 52, 27, MARBLE[3])
    for y in range(15, 27):
        for x in range(43, 53):
            d = math.hypot(x - 47.5, y - 20.5)
            if 2.4 <= d <= 4.2:
                t.px(x, y, GOLD[0] if x + y < 66 else (GOLD[1] if x + y < 70 else GOLD[2]))
    # spandrel medallions

    def medal(x, y, d):
        if d > 4.6:
            return GOLD[3]
        return GOLD[0] if d < 1.5 else (GOLD[1] if d < 3.4 else GOLD[2])
    for cx in (17.5, 77.5):
        for y in range(27, 40):
            for x in range(int(cx) - 6, int(cx) + 8):
                d = math.hypot(x - cx, y - 33.5)
                if d <= 5.4 and (x, y) in solid:
                    t.px(x, y, medal(x, y, d))


def golden_gate(t):
    """64x96 double gate: arched top starts 8 px down so the bottom sits on the tile edge."""
    shape = arch_opening(31.5, 40, 32, 95)
    edge = {c for c in shape if any(n not in shape for n in ((c[0] + 1, c[1]), (c[0] - 1, c[1]), (c[0], c[1] - 1)))}
    for (x, y) in shape:
        t.px(x, y, GOLD[4] if (x // 2 + y // 3) % 2 else GOLD[5])
    for (x, y) in shape:                    # vertical bars
        phase = x % 6
        if phase in (1, 2, 3):
            t.px(x, y, (GOLD[0], GOLD[1], GOLD[2])[phase - 1])
    for (x, y) in shape:                    # sunburst in the lunette
        if y < 40:
            ang = math.degrees(math.atan2(40 - y, x - 31.5))
            d = math.hypot(x - 31.5, y - 40)
            if d < 9:
                t.px(x, y, GOLD[0] if d < 6 else GOLD[1])
            elif int(ang) % 18 < 7:
                t.px(x, y, GOLD[1] if int(ang) % 18 < 4 else GOLD[2])
            else:
                t.px(x, y, GOLD[3] if (x + y) % 2 else GOLD[4])
    for rail_y in (40, 66, 91):             # rails with rivets
        for y in range(rail_y, rail_y + 4):
            for x in range(64):
                if (x, y) in shape:
                    t.px(x, y, (GOLD[0], GOLD[1], GOLD[1], GOLD[3])[y - rail_y])
        for x in range(4, 64, 8):
            if (x, rail_y + 1) in shape:
                t.px(x, rail_y + 1, GOLD[3]), t.px(x, rail_y + 2, GOLD[0])
    for cx in (15.5, 47.5):                 # wreath and link on each leaf
        for y in range(44, 66):
            for x in range(int(cx) - 10, int(cx) + 12):
                d = math.hypot(x - cx, y - 54.5)
                if 6.2 <= d <= 8.6:
                    leaf = int(math.degrees(math.atan2(y - 54.5, x - cx))) % 30 < 18
                    t.px(x, y, GOLD[0] if leaf and d < 7.8 else (GOLD[1] if leaf else GOLD[3]))
                elif d < 6.2:
                    t.px(x, y, GOLD[4] if d > 4.4 else (GOLD[1] if d > 2.2 else GOLD[0]))
                    if 2.2 < d <= 3.3:
                        t.px(x, y, GOLD[2])
        for y in range(72, 90):             # lower panel
            for x in range(int(cx) - 9, int(cx) + 11):
                edge_panel = x in (int(cx) - 9, int(cx) + 10) or y in (72, 89)
                if edge_panel:
                    t.px(x, y, GOLD[0] if (x == int(cx) - 9 or y == 72) else GOLD[3])
                elif abs(x - cx) + abs(y - 80.5) < 6:
                    t.px(x, y, GOLD[1] if abs(x - cx) + abs(y - 80.5) < 4 else GOLD[2])
    for (x, y) in shape:                    # frame and the split between leaves
        if (x, y) in edge:
            t.px(x, y, GOLD[3])
        elif any(n in edge for n in ((x + 1, y), (x - 1, y), (x, y - 1), (x, y + 1))):
            t.px(x, y, GOLD[0])
    for y in range(9, 96):
        if (31, y) in shape:
            t.px(31, y, GOLD[5]), t.px(32, y, GOLD[4])
            t.px(30, y, GOLD[0]), t.px(33, y, GOLD[2])
    for x, y in ((28, 62), (35, 62)):       # ring pulls
        for dx, dy in ((0, 0), (1, 0), (-1, 1), (2, 1), (-1, 2), (2, 2), (0, 3), (1, 3)):
            t.px(x + dx, y + dy, GOLD[5])


def gold_trim(t):
    t.rect(0, 0, 63, 15, GOLD[2])
    t.hl(0, 63, 0, GOLD[3]), t.hl(0, 63, 1, GOLD[0]), t.hl(0, 63, 14, GOLD[3]), t.hl(0, 63, 15, GOLD[4])
    for x in range(0, 64, 8):
        for d in range(4):
            for dx in range(-d, d + 1):
                t.px(x + 3 + dx, 4 + d, GOLD[1]), t.px(x + 3 + dx, 11 - d, GOLD[1])
        t.px(x + 3, 4, GOLD[0]), t.px(x + 2, 5, GOLD[0])
        t.px(x + 7, 7, GOLD[4]), t.px(x + 7, 8, GOLD[4])


def pediment(t):
    for y in range(32):
        half = 1.5 * (y + 1)
        for x in range(96):
            if abs(x - 47.5) <= half:
                edge_d = half - abs(x - 47.5)
                if y >= 28:
                    c = (MARBLE[0], MARBLE[1], MARBLE[1], MARBLE[3])[y - 28]
                elif edge_d < 1.5:
                    c = MARBLE[0]
                elif edge_d < 3:
                    c = MARBLE[1]
                elif edge_d < 4.5:
                    c = MARBLE[3]
                else:
                    c = MARBLE[2] if (x + y) % 9 == 0 else MARBLE[1]
                t.px(x, y, c)
    for y in range(13, 27):
        for x in range(40, 56):
            d = math.hypot(x - 47.5, y - 19.5)
            if 4.4 <= d <= 6.6:
                t.px(x, y, GOLD[0] if int(math.degrees(math.atan2(y - 19.5, x - 47.5))) % 40 < 20 else GOLD[1])
            elif d < 2.2:
                t.px(x, y, GOLD[1])
    t.px(47, 19, GOLD[0])
    for x in range(20, 36):
        t.px(x, 25, MARBLE[2]), t.px(95 - x, 25, MARBLE[2])
    for x, y in ((47, 0), (48, 0), (0, 31), (95, 31)):
        t.px(x, y, GOLD[1])


def bronze_door(t):
    t.rect(0, 0, 31, 47, MARBLE[1])
    t.rect(0, 0, 31, 3, MARBLE[0]), t.hl(0, 31, 4, MARBLE[3])
    t.vl(0, 0, 47, MARBLE[0]), t.vl(31, 0, 47, MARBLE[3]), t.vl(3, 5, 47, MARBLE[3]), t.vl(28, 5, 47, MARBLE[2])
    t.rect(4, 5, 27, 47, TEAL[2])
    for x0 in (4, 16):
        for y0 in (7, 21, 35):
            t.rect(x0 + 1, y0, x0 + 10, y0 + 11, TEAL[3])
            t.rect(x0 + 2, y0 + 1, x0 + 9, y0 + 10, TEAL[2])
            t.hl(x0 + 2, x0 + 9, y0 + 1, TEAL[1])
            t.vl(x0 + 2, y0 + 1, y0 + 10, TEAL[1])
            t.px(x0 + 5, y0 + 5, GOLD[1]), t.px(x0 + 6, y0 + 5, GOLD[2]), t.px(x0 + 5, y0 + 6, GOLD[2])
    t.vl(15, 5, 47, TEAL[3]), t.vl(16, 5, 47, INK)
    for x in (13, 18):
        t.px(x, 27, GOLD[1]), t.px(x, 28, GOLD[2]), t.px(x, 29, GOLD[3])
    for x, y in ((6, 30), (25, 12), (9, 44), (22, 40)):
        t.px(x, y, TEAL[0])


def temple_door(t):
    """64x96 pair of monolithic bronze doors, verdigris like bronze_door; split at x=32 into two
    leaves. Each leaf has four coffered panels between gold rails, studs and a ring pull."""
    t.rect(0, 0, 63, 95, TEAL[2])
    for leaf in (0, 32):
        t.vl(leaf, 0, 95, TEAL[1]), t.vl(leaf + 31, 0, 95, TEAL[3])
        t.hl(leaf, leaf + 31, 0, TEAL[1]), t.hl(leaf, leaf + 31, 95, TEAL[3])
        for k, y0 in enumerate((6, 28, 50, 72)):
            t.rect(leaf + 4, y0, leaf + 27, y0 + 17, TEAL[3])
            t.rect(leaf + 5, y0 + 1, leaf + 26, y0 + 16, TEAL[2])
            t.hl(leaf + 5, leaf + 26, y0 + 1, TEAL[1]), t.vl(leaf + 5, y0 + 1, y0 + 16, TEAL[1])
            t.rect(leaf + 9, y0 + 4, leaf + 22, y0 + 13, TEAL[3])
            t.hl(leaf + 9, leaf + 22, y0 + 13, TEAL[1]), t.vl(leaf + 22, y0 + 4, y0 + 13, TEAL[1])
            cx, cy = leaf + 15.5, y0 + 8.5
            for y in range(y0 + 5, y0 + 13):               # a boss in each coffer
                for x in range(leaf + 10, leaf + 22):
                    d = math.hypot(x - cx, y - cy)
                    if d < 3.6:
                        t.px(x, y, GOLD[0] if d < 1.2 else (GOLD[1] if x + y < cx + cy else GOLD[2]))
            for sx, sy in ((6, 2), (25, 2), (6, 15), (25, 15)):   # studs in the panel's corners
                t.px(leaf + sx, y0 + sy, GOLD[1])
        for y0 in (2, 24, 46, 68, 90):                     # gold rails between the panels
            t.rect(leaf + 1, y0, leaf + 30, y0 + 3, GOLD[1])
            t.hl(leaf + 1, leaf + 30, y0, GOLD[0]), t.hl(leaf + 1, leaf + 30, y0 + 3, GOLD[3])
            for x in range(leaf + 4, leaf + 30, 6):
                t.px(x, y0 + 1, GOLD[3]), t.px(x, y0 + 2, GOLD[0])
    t.vl(31, 0, 95, TEAL[3]), t.vl(32, 0, 95, INK)        # where the leaves meet
    for x in (27, 36):                                     # ring pulls
        for dx, dy in ((0, 0), (1, 0), (-1, 1), (2, 1), (-1, 2), (2, 2), (-1, 3), (2, 3), (0, 4), (1, 4)):
            t.px(x + dx, 47 + dy, GOLD[0] if dy < 2 else GOLD[2])
    for x, y in ((7, 21), (52, 44), (12, 66), (57, 88), (40, 23)):
        t.px(x, y, TEAL[0])


def triglyphs(t):
    """Doric frieze, one triglyph and one metope every 16 px, under a plain band."""
    t.fill(MARBLE[1])
    t.hl(0, 31, 0, MARBLE[0]), t.hl(0, 31, 1, MARBLE[1]), t.hl(0, 31, 2, MARBLE[3])
    t.hl(0, 31, 15, MARBLE[3])
    for x0 in (0, 16):
        t.rect(x0, 3, x0 + 5, 14, MARBLE[0])
        t.vl(x0 + 1, 4, 14, MARBLE[3]), t.vl(x0 + 4, 4, 14, MARBLE[3])
        t.vl(x0 + 5, 3, 14, MARBLE[2])
        t.rect(x0 + 6, 3, x0 + 15, 14, MARBLE[2])
        t.hl(x0 + 6, x0 + 15, 3, MARBLE[3])
        for y in range(5, 13):                             # a gold disc on each metope
            for x in range(x0 + 7, x0 + 15):
                d = math.hypot(x - (x0 + 10.5), y - 8.5)
                if d < 3.3:
                    t.px(x, y, GOLD[0] if d < 1.2 else (GOLD[1] if x + y < x0 + 19 else GOLD[2]))


# The long pediment's triangle: rows 9..59 widen 3 px a side per row, over a 4 px cornice.
PEDIMENT_W, PEDIMENT_APEX, PEDIMENT_CORNICE = 304, 9, 60
# Width of the raking cornice measured along a row; at 3 px a row it is 5 rows deep.
PEDIMENT_RAKE = 15


def pediment_half(y):
    """Half the width of parthenon_pediment at row y, or 0 above its apex."""
    if y >= PEDIMENT_CORNICE:
        return PEDIMENT_W / 2
    return 3.0 * (y - PEDIMENT_APEX + 1) if y >= PEDIMENT_APEX else 0.0


def parthenon_pediment(t):
    """304x64 pediment for the acropolis temple: marble cornices round a deep blue tympanum
    with a gold sun over the door, laurel to either side and a shield toward each corner."""
    mid = PEDIMENT_W / 2 - 0.5
    for y in range(PEDIMENT_APEX, 64):
        half = pediment_half(y)
        for x in range(PEDIMENT_W):
            edge_d = half - abs(x - mid)
            if edge_d < 0:
                continue
            if y >= PEDIMENT_CORNICE:
                c = (MARBLE[0], MARBLE[1], MARBLE[1], MARBLE[3])[y - PEDIMENT_CORNICE]
            elif edge_d < PEDIMENT_RAKE / 3:
                c = MARBLE[0]
            elif edge_d < PEDIMENT_RAKE * 2 / 3:
                c = MARBLE[1]
            elif edge_d < PEDIMENT_RAKE:
                c = MARBLE[3]
            else:
                c = "484a77" if (x * 7 + y * 3) % 23 else "4d65b4"
            t.px(x, y, c)
    t.hl(0, PEDIMENT_W - 1, PEDIMENT_CORNICE - 1, MARBLE[3])
    for y in range(24, 59):                                # the sun and its rays
        for x in range(int(mid) - 22, int(mid) + 24):
            d = math.hypot(x - mid, y - 44.5)
            if t.get(x, y) not in ("484a77", "4d65b4"):
                continue
            if d < 8.5:
                t.px(x, y, GOLD[0] if d < 5 else (GOLD[1] if x + y < mid + 44.5 else GOLD[2]))
            elif d < 19 and int(math.degrees(math.atan2(y - 44.5, x - mid)) + 360) % 30 < 12:
                t.px(x, y, GOLD[1] if d < 14 else GOLD[2])
    for side in (-1, 1):                                   # laurel sprigs run out from the sun
        for k in range(7):
            x0 = int(mid) + side * (30 + 9 * k) - (0 if side > 0 else 7)
            if pediment_half(52 - 6) - abs(x0 + 4 - mid) > PEDIMENT_RAKE + 6:
                laurel_unit(t, x0, 52, flip=side < 0)
        cx = mid + side * 104                              # a round shield toward the corner
        for y in range(46, 59):
            for x in range(int(cx) - 7, int(cx) + 8):
                d = math.hypot(x - cx, y - 52.5)
                if d < 5.6:
                    t.px(x, y, GOLD[3] if d > 4.4 else (GOLD[0] if d < 1.5 else (GOLD[1] if x + y < cx + 52.5 else GOLD[2])))
    for x in (int(mid), int(mid) + 1):                     # gold acroteria: apex and corners
        t.px(x, PEDIMENT_APEX, GOLD[1])
    t.px(0, 63, GOLD[1]), t.px(PEDIMENT_W - 1, 63, GOLD[1])


def plinth(t):
    t.rect(0, 0, 31, 4, MARBLE[1])
    t.hl(0, 31, 0, MARBLE[0]), t.hl(0, 31, 4, MARBLE[3]), t.hl(1, 30, 3, MARBLE[2])
    t.rect(2, 5, 29, 26, MARBLE[1])
    t.vl(2, 5, 26, MARBLE[0]), t.vl(29, 5, 26, MARBLE[3]), t.vl(28, 6, 26, MARBLE[2])
    for y in (11, 14, 17):
        for x in range(7, 25, 2):
            t.px(x, y, MARBLE[3])
    t.hl(10, 21, 21, GOLD[2])
    for x in range(10, 22, 4):
        t.px(x + 1, 20, GOLD[1]), t.px(x + 2, 22, GOLD[1])
    t.rect(0, 27, 31, 31, MARBLE[1])
    t.hl(0, 31, 27, MARBLE[0]), t.hl(0, 31, 31, MARBLE[4]), t.hl(0, 31, 30, MARBLE[2])


def plaque(t):
    t.rect(0, 0, 31, 15, MARBLE[1])
    t.hl(0, 31, 0, MARBLE[0]), t.vl(0, 0, 15, MARBLE[0]), t.hl(0, 31, 15, MARBLE[3]), t.vl(31, 0, 15, MARBLE[3])
    t.hl(2, 29, 2, MARBLE[2]), t.hl(2, 29, 13, MARBLE[2]), t.vl(2, 2, 13, MARBLE[2]), t.vl(29, 2, 13, MARBLE[2])
    for y, xs in ((5, range(6, 26, 2)), (8, range(5, 27, 3)), (11, range(8, 24, 2))):
        for x in xs:
            t.px(x, y, MARBLE[3]), t.px(x, y - 1 if x % 4 == 0 else y, MARBLE[3])
    for x, y in ((3, 3), (28, 3), (3, 12), (28, 12)):
        t.px(x, y, GOLD[1])


def medallion(t):
    t.fill(MARBLE[1])
    for i in range(32):
        t.px(i, 31, MARBLE[2]), t.px(31, i, MARBLE[2]), t.px(i, 0, MARBLE[0])
    for y in range(32):
        for x in range(32):
            d = math.hypot(x - 15.5, y - 15.5)
            if d > 14.5:
                continue
            ang = (math.degrees(math.atan2(y - 15.5, x - 15.5)) + 360) % 360
            if d > 13:
                c = STONE[2]
            elif d > 11:
                c = GOLD[1] if (int(ang) // 15) % 2 else "753c54"
            elif d > 9.8:
                c = MARBLE[0]
            elif d > 4:
                c = TEAL[2] if (int(ang + 22.5) // 45) % 2 else TEAL[1]
                if abs(((ang + 22.5) % 45) - 22.5) < 6 and d > 5.5:
                    c = GOLD[1]
            elif d > 2.6:
                c = MARBLE[0]
            else:
                c = GOLD[2]
            t.px(x, y, c)
            if (x + y) % 2 and d <= 13 and c not in (MARBLE[0], STONE[2]):
                t.px(x, y, {GOLD[1]: GOLD[2], TEAL[2]: TEAL[3], TEAL[1]: TEAL[2], "753c54": "45293f",
                            GOLD[2]: GOLD[3]}.get(c, c))


def hanging_ivy(t, seed):
    rnd = random.Random(seed)
    for x in range(0, 32, 2):
        length = rnd.randint(3, 14)
        for y in range(length):
            t.px(x + (y % 4 == 3), y, LEAF[3])
            if rnd.random() < 0.6:
                side = rnd.choice((-1, 1))
                t.px(x + side, y, LEAF[2]), t.px(x + 2 * side, y, LEAF[1] if rnd.random() < 0.7 else LEAF[0])
    t.hl(0, 31, 0, LEAF[3])


def ferry(t):
    for y in range(6, 28):
        bow = 95 - max(0, (y - 6)) * 0.9
        stern = 2 + max(0, y - 14) * 0.5
        for x in range(int(stern), int(bow) + 1):
            if y < 9:
                c = WOOD[1] if y == 6 else (WOOD[2] if y == 7 else WOOD[3])
            elif y < 17:
                c = MARBLE[0] if y < 11 else MARBLE[1]
            elif y < 20:
                c = RED[1] if y < 19 else RED[2]
            else:
                c = TEAL[2] if y < 24 else TEAL[3]
            t.px(x, y, c)
        t.px(int(stern), y, STONE[3]), t.px(int(bow), y, STONE[3])
    for x in range(14, 80, 12):
        t.rect(x, 11, x + 3, 14, STONE[3])
        t.rect(x + 1, 12, x + 2, 13, "4d9be6"), t.px(x + 1, 12, "8fd3ff")
    for x in range(6, 90, 9):
        t.vl(x, 2, 5, WOOD[2]), t.px(x, 1, WOOD[0])
    t.hl(6, 87, 2, WOOD[1]), t.hl(6, 87, 4, WOOD[3])
    for x in range(4, 76):
        t.px(x, 27, STONE[3])
    for x in range(0, 96, 6):
        t.px(x, 29, "8fd3ff"), t.px(x + 1, 29, "4d9be6"), t.px(x + 3, 30, "4d9be6")


def statue(t, kind):
    body = set()

    def row(y, x0, x1):
        body.update((x, y) for x in range(x0, x1 + 1))

    for y in range(7, 16):                           # head
        for x in range(32):
            if ((x - 15.5) / 3.7) ** 2 + ((y - 11) / 4.5) ** 2 <= 1:
                body.add((x, y))
    row(15, 14, 17), row(16, 14, 17)
    if kind == "orator":
        for y in range(17, 54):                      # toga
            half = 5 + (y - 17) if y < 19 else (7 if y < 34 else 7 + (y - 34) // 10)
            row(y, 16 - half, 15 + half)
        row(54, 9, 13), row(55, 8, 13), row(54, 18, 22), row(55, 18, 23)
        for i in range(11):                          # raised arm
            x, y = 22 + int(i * 0.45), 19 - i
            body.update({(x, y), (x + 1, y), (x + 2, y), (x + 3, y)})
    else:
        row(6, 13, 18)                               # helmet brim
        for y in range(17, 33):                      # cuirass
            half = 7 if y < 22 else (6 if y < 29 else 5)
            row(y, 16 - half, 15 + half)
        for y in range(33, 40):                      # skirt
            half = 6 + (y - 33) // 4
            row(y, 16 - half, 15 + half)
        for y in range(40, 56):                      # legs
            row(y, 11 - (y > 53), 14), row(y, 17, 20 + (y > 53))
        for i in range(9):                           # spear arm
            body.update({(22 + i // 3, 19 + i), (23 + i // 3, 19 + i)})
    shade_mask(t, body, MARBLE)

    def inner(x, y):
        return (x, y) in body and t.get(x, y) != MARBLE[3]

    for (x, y) in body:
        if y <= 8 and inner(x, y):                   # hair or helmet dome
            t.px(x, y, MARBLE[2])
    if kind == "orator":
        t.px(14, 11, MARBLE[3]), t.px(17, 11, MARBLE[3])
        line(t, 21, 19, 10, 34, MARBLE[3])           # toga fold across the chest
        line(t, 21, 21, 12, 34, MARBLE[2])
        for x, y0 in ((11, 37), (14, 36), (18, 38), (21, 37)):
            t.vl(x, y0, 52, MARBLE[2])
        t.vl(14, 46, 52, MARBLE[3]), t.vl(18, 47, 52, MARBLE[3])
        for y in range(1, 10):                       # wreath held high
            for x in range(23, 32):
                d = math.hypot(x - 27.5, y - 5)
                if 2.2 <= d <= 3.6:
                    t.px(x, y, GOLD[0] if x + y < 32 else (GOLD[1] if x + y < 35 else GOLD[2]))
    else:
        t.hl(13, 18, 10, MARBLE[3])                  # visor
        t.vl(15, 11, 14, MARBLE[3]), t.vl(16, 11, 14, MARBLE[4])
        for x in range(12, 20):                      # crest
            y = 5 - round(2 * math.sin(math.pi * (x - 12) / 7))
            t.px(x, y, GOLD[1]), t.px(x, y - 1, GOLD[0] if x < 16 else GOLD[2])
        t.hl(11, 14, 22, MARBLE[2]), t.hl(17, 20, 22, MARBLE[2]), t.vl(15, 19, 28, MARBLE[2])
        t.hl(11, 20, 31, MARBLE[3]), t.px(15, 31, GOLD[1]), t.px(16, 31, GOLD[2])
        for x in range(10, 22, 2):
            t.vl(x, 34, 38, MARBLE[2])
        shield = {(x, y) for x in range(16) for y in range(20, 38) if math.hypot(x - 8, y - 28) <= 6.6}
        shade_mask(t, shield, MARBLE)
        for (x, y) in shield:
            d = math.hypot(x - 8, y - 28)
            if 4.2 <= d <= 5.4:
                t.px(x, y, GOLD[1] if x + y < 36 else GOLD[2])
            elif d < 1.9:
                t.px(x, y, GOLD[0] if x + y < 36 else GOLD[1])
        t.vl(26, 3, 55, MARBLE[3]), t.vl(25, 3, 55, MARBLE[1])     # spear
        t.px(25, 2, GOLD[1]), t.px(26, 2, GOLD[2]), t.px(25, 1, GOLD[0]), t.px(26, 1, GOLD[1]), t.px(25, 0, GOLD[1])
        t.rect(24, 26, 27, 28, MARBLE[1]), t.hl(24, 27, 29, MARBLE[3]), t.px(24, 26, MARBLE[0])
    t.rect(5, 56, 26, 63, MARBLE[1])
    t.hl(5, 26, 56, MARBLE[0]), t.hl(5, 26, 63, MARBLE[4]), t.vl(26, 57, 62, MARBLE[3]), t.vl(5, 57, 62, MARBLE[0])
    t.hl(7, 24, 59, MARBLE[2])


def foliage(t, cells, zones, tufts, under, step_x=6, step_y=5):
    """Leaf mass lit from the left: three flat zones plus rows of small leaf tufts."""
    cells = set(cells)
    rows = {}
    for x, y in cells:
        rows.setdefault(y, []).append(x)
    zone = {}
    for (x, y) in cells:
        lo, hi = min(rows[y]), max(rows[y])
        f = (x - lo) / max(1, hi - lo)
        edge = any(n not in cells for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
        z = 0 if f < 0.38 else (1 if f < 0.72 else 2)
        zone[(x, y)] = None if edge else z
        t.px(x, y, zones[3] if edge else zones[z])
    ys = sorted(rows)
    for j, ty in enumerate(range(ys[0] + 3, ys[-1] - 2, step_y)):
        for tx in range(-step_x, t.w + step_x, step_x):
            x0 = tx + (step_x // 2) * (j % 2)
            pts = [(x0 - 1, ty + 1), (x0, ty), (x0 + 1, ty), (x0 + 2, ty + 1)]
            if all(zone.get(p) is not None for p in pts):
                z = zone[(x0, ty)]
                for p in pts:
                    t.px(p[0], p[1], tufts[z])
                for p in ((x0, ty + 2), (x0 + 1, ty + 2)):
                    if zone.get(p) is not None:
                        t.px(p[0], p[1], under[z])


# Cypress greens, a tone darker than the other foliage: highlight, lit, body, shadow.
CYPRESS = (LEAF[1], LEAF[2], LEAF[3], "374e4a")


def cypress_foliage(t, seed):
    """Seamless cypress leaf mass for the 3D tree: rows of small upturned sprays, staggered,
    with dark gaps between them."""
    rnd = random.Random(seed)
    light, lit, body, shadow = CYPRESS
    t.fill(body)
    for j, ty in enumerate(range(0, 32, 4)):
        for tx in range(0, 32, 8):
            x0 = tx + 4 * (j % 2) + rnd.choice((0, 0, 1))
            tone = light if rnd.random() < 0.2 else lit
            for x, y in ((x0 - 1, ty + 1), (x0, ty), (x0 + 1, ty), (x0 + 2, ty + 1)):
                t.px(x, y, tone)
            t.px(x0, ty + 1, lit), t.px(x0 + 1, ty + 1, lit)
            t.px(x0, ty + 2, shadow), t.px(x0 + 1, ty + 2, shadow)
            if rnd.random() < 0.5:                      # a dark gap beside the spray
                t.vl(x0 + 4, ty + 1, ty + 3, shadow)


def cypress_bark(t, seed):
    """Seamless bark: vertical ridges with a few nicks."""
    rnd = random.Random(seed)
    for x in range(16):
        t.vl(x, 0, 15, (WOOD[2], WOOD[3], WOOD[3], WOOD[4])[x % 4])
    for _ in range(6):
        x, y = rnd.randrange(16), rnd.randrange(16)
        t.px(x, y, WOOD[4]), t.px(x, y + 1, WOOD[2])


def banner(t, tones, emblem):
    light, base, fold, dark = tones
    t.rect(0, 0, 15, 1, GOLD[1])
    t.hl(0, 15, 0, GOLD[0]), t.hl(0, 15, 2, GOLD[3])
    t.px(0, 1, GOLD[3]), t.px(15, 1, GOLD[3])
    for y in range(3, 48):
        notch = max(0, y - 40)
        for x in range(2, 14):
            if y >= 40 and abs(x - 7.5) < notch * 0.8:
                continue
            c = base
            if x in (4, 9):
                c = fold
            if x in (5, 10):
                c = light
            if x in (2, 13):
                c = dark
            t.px(x, y, c)
    for y in (5, 38):
        t.hl(3, 12, y, GOLD[1])
    for y in range(14, 28):
        for x in range(3, 13):
            d = math.hypot(x - 7.5, y - 20.5)
            if emblem == "wreath" and 3.2 <= d <= 4.8:
                t.px(x, y, GOLD[0] if (x + y) % 2 else GOLD[1])
            if emblem == "link" and ((2.2 <= math.hypot(x - 7.5, y - 18) <= 3.4) or (2.2 <= math.hypot(x - 7.5, y - 23) <= 3.4)):
                t.px(x, y, GOLD[1] if x < 8 else GOLD[2])
    if emblem == "wreath":
        t.px(7, 20, GOLD[0]), t.px(8, 20, GOLD[1]), t.px(7, 21, GOLD[1]), t.px(8, 21, GOLD[2])


def lamp_post(t):
    t.rect(4, 1, 11, 2, STONE[3]), t.hl(6, 9, 0, STONE[2])
    t.rect(4, 3, 11, 10, GOLD[1])
    t.rect(6, 4, 9, 8, GOLD[0])
    t.vl(4, 3, 10, STONE[3]), t.vl(11, 3, 10, STONE[3]), t.vl(7, 3, 10, STONE[2])
    t.px(5, 9, GOLD[2]), t.px(10, 9, GOLD[2]), t.px(8, 5, "ffffff")
    t.rect(5, 11, 10, 12, STONE[3])
    t.rect(7, 13, 8, 43, STONE[2])
    t.vl(7, 13, 43, STONE[1]), t.vl(8, 13, 43, STONE[3])
    for y in (18, 30):
        t.hl(6, 9, y, STONE[0]), t.hl(6, 9, y + 1, STONE[3])
    t.rect(5, 44, 10, 45, STONE[2]), t.rect(3, 46, 12, 47, STONE[3]), t.hl(4, 11, 46, STONE[1])


def brazier(t):
    """An empty fire bowl on a tripod; the fire is added in Unity."""
    t.hl(3, 12, 7, GOLD[1]), t.hl(3, 12, 8, GOLD[2])
    for y in range(9, 14):
        inset = y - 9
        for x in range(3 + inset, 13 - inset):
            t.px(x, y, STONE[1] if x < 7 else STONE[2])
        t.px(3 + inset, y, STONE[3]), t.px(12 - inset, y, STONE[3])
    t.rect(7, 14, 8, 20, STONE[2])
    for i in range(11):                      # tripod legs
        t.px(7 - i // 2, 20 + i, STONE[1]), t.px(8 + i // 2, 20 + i, STONE[3])
    t.vl(7, 20, 30, STONE[2]), t.vl(8, 20, 30, STONE[3])
    t.hl(1, 14, 31, STONE[3])
    t.hl(4, 11, 25, STONE[2])


def docks_sign(t):
    t.rect(0, 0, 95, 31, TEAL[2])
    for i in range(96):
        t.px(i, 0, GOLD[0]), t.px(i, 1, GOLD[1]), t.px(i, 30, GOLD[2]), t.px(i, 31, GOLD[3])
    for i in range(32):
        t.px(0, i, GOLD[0]), t.px(1, i, GOLD[1]), t.px(94, i, GOLD[2]), t.px(95, i, GOLD[3])
    t.rect(2, 2, 93, 3, TEAL[1]), t.rect(2, 28, 93, 29, TEAL[3])
    text(t, 19, 9, "DOCKS", MARBLE[0], FONT5, 2, shadow=TEAL[3])
    white = {"O": MARBLE[0], "L": MARBLE[0], "B": MARBLE[1]}
    small = [row[2:14] for row in ANCHOR[1:15]]
    t.art(4, 9, small, white), t.art(80, 9, small, white)
    for x, y in ((4, 4), (91, 4), (4, 27), (91, 27)):
        t.px(x, y, GOLD[0]), t.px(x + 1, y + 1, GOLD[3])


def arrivals_board(t):
    t.rect(0, 0, 47, 31, STONE[3])
    t.rect(1, 1, 46, 30, INK)
    for i in range(48):
        t.px(i, 0, STONE[1]), t.px(i, 31, STONE[2])
    for i in range(32):
        t.px(0, i, STONE[1]), t.px(47, i, STONE[2])
    text(t, 8, 3, "ARRIVALS", GOLD[1])
    t.hl(3, 44, 10, STONE[2])
    for row, status in enumerate(("1ebc73", "1ebc73", "f9c22b", "e83b3b")):
        y = 13 + row * 4
        t.rect(4, y, 5, y + 1, status)
        for x in range(9, 9 + (22, 16, 26, 19)[row], 2):
            t.px(x, y, MARBLE[1]), t.px(x, y + 1, MARBLE[2] if x % 4 else None)
        t.hl(38, 43, y, "8fd3ff"), t.hl(38, 41, y + 1, "4d9be6")


def ticket_window(t):
    siding(t, 5)
    t.rect(1, 1, 30, 7, TEAL[3])
    text(t, 2, 2, "TICKETS", MARBLE[0])
    t.rect(4, 9, 27, 24, MARBLE[0])
    t.rect(6, 11, 25, 22, STONE[3])
    for y in range(11, 16):
        for x in range(6, 26):
            if (x + y) % 2:
                t.px(x, y, MARBLE[4])
    for x in range(8, 25, 4):
        t.vl(x, 11, 22, GOLD[1]), t.vl(x + 1, 11, 22, GOLD[3])
    t.vl(27, 9, 24, MARBLE[2]), t.hl(4, 27, 24, MARBLE[2])
    t.rect(2, 25, 29, 27, WOOD[0])
    t.hl(2, 29, 25, "fbb954"), t.hl(2, 29, 27, WOOD[2]), t.hl(3, 28, 28, TEAL[3])


def station_door(t):
    siding(t, 9)
    t.rect(5, 2, 26, 31, MARBLE[0])
    t.vl(26, 2, 31, MARBLE[2])
    t.rect(7, 4, 24, 31, WOOD[1])
    for x in (12, 18):
        t.vl(x, 4, 31, WOOD[2])
    t.vl(7, 4, 31, WOOD[0]), t.vl(24, 4, 31, WOOD[3]), t.hl(7, 24, 4, WOOD[0])

    def port(x, y, d):
        if d > 4.4:
            return GOLD[3]
        if d > 3.2:
            return GOLD[1] if x + y < 27 else GOLD[2]
        return "8fd3ff" if x + y < 26 else "4d9be6"
    disc(t, 15.5, 12.5, 5, port)
    t.px(14, 11, "ffffff")
    t.rect(21, 19, 22, 21, GOLD[1]), t.px(22, 21, GOLD[3])
    t.rect(8, 24, 23, 29, WOOD[2]), t.hl(8, 23, 24, WOOD[3]), t.rect(9, 25, 22, 28, WOOD[1])


def station_window(t):
    siding(t, 14)
    t.rect(6, 6, 25, 25, MARBLE[0])
    t.rect(8, 8, 23, 23, "4d9be6")
    for d in range(-6, 12, 5):
        for k in range(9):
            x, y = 9 + d + k, 22 - k
            if 8 <= x <= 23 and 8 <= y <= 23:
                t.px(x, y, "8fd3ff")
                if 8 <= x + 1 <= 23:
                    t.px(x + 1, y, "8fd3ff")
    t.vl(15, 8, 23, MARBLE[0]), t.vl(16, 8, 23, MARBLE[2]), t.hl(8, 23, 15, MARBLE[0]), t.hl(8, 23, 16, MARBLE[2])
    t.vl(25, 6, 25, MARBLE[2]), t.hl(6, 25, 25, MARBLE[2])
    t.rect(4, 26, 27, 27, MARBLE[1]), t.hl(4, 27, 28, TEAL[3])


def bunting(t):
    for x in range(64):
        sag = round(3 * math.sin(math.pi * (x % 32) / 31))
        t.px(x, 1 + sag, TAN[2])
    tones = ((RED[0], RED[1], RED[2]), (GOLD[0], GOLD[1], GOLD[2]), (TEAL[0], TEAL[1], TEAL[2]), (MARBLE[0], MARBLE[1], MARBLE[2]))
    for i, x0 in enumerate(range(1, 64, 8)):
        light, base, dark = tones[i % 4]
        sag = round(3 * math.sin(math.pi * ((x0 + 3) % 32) / 31))
        for row in range(7):
            for x in range(x0 + row // 2, x0 + 7 - row // 2):
                t.px(x, 2 + sag + row, light if x == x0 + row // 2 else (dark if x == x0 + 6 - row // 2 else base))


def fountain(t):
    t.hl(0, 31, 0, MARBLE[0])
    t.rect(0, 1, 31, 2, "4d9be6")
    for x in range(1, 32, 6):
        t.px(x, 1, "8fd3ff"), t.px(x + 1, 1, "ffffff"), t.px(x + 3, 2, "8fd3ff")
    t.hl(0, 31, 3, MARBLE[0])
    t.rect(0, 4, 31, 5, MARBLE[1])
    t.hl(0, 31, 6, MARBLE[3])
    t.rect(0, 7, 31, 13, MARBLE[1])
    for x in range(0, 32, 8):
        t.vl(x + 7, 7, 13, MARBLE[2])
        t.px(x + 3, 9, MARBLE[0]), t.px(x + 3, 10, MARBLE[2]), t.px(x + 4, 10, MARBLE[2])
    t.hl(0, 31, 7, MARBLE[0])
    t.hl(0, 31, 14, MARBLE[2]), t.hl(0, 31, 15, MARBLE[4])


def water(t, seed):
    rnd = random.Random(seed)
    t.fill("4d9be6")
    for _ in range(7):
        x, y = rnd.randint(0, 15), rnd.randint(0, 15)
        for k in range(rnd.randint(2, 4)):
            t.px(x + k, y, "8fd3ff")
        t.px(x + 1, y + 1, "4d65b4")
    t.px(rnd.randint(0, 15), rnd.randint(0, 15), "ffffff")


def foam(t):
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7.5, y - 7.5)
            if d < 7.4:
                ring = int(d) % 3
                t.px(x, y, "ffffff" if ring == 0 else ("8fd3ff" if ring == 1 else "4d9be6"))


# --------------------------------------------------------------------------
# Harbour, street fronts and the larger set pieces


def harbor_water(t):
    t.fill("4d65b4")
    for r in range(4):
        y = r * 8 + 3
        for x0 in ((r % 2) * 8 + 1, (r % 2) * 8 + 17):
            t.px(x0, y + 1, "4d9be6"), t.px(x0 + 7, y + 1, "4d9be6")
            t.hl(x0 + 1, x0 + 6, y, "4d9be6")
            t.hl(x0 + 2, x0 + 4, y, "8fd3ff")
            t.hl(x0 + 1, x0 + 6, y + 2, "484a77")
        t.hl((r * 11 + 5) % 32, (r * 11 + 6) % 32, y + 5, "484a77")
    t.px(3, 3, "ffffff"), t.px(27, 19, "ffffff")


def stucco(t, seed, dado=False):
    """Painted plaster. With a dado the lower third is the red band of a Roman street front."""
    rnd = random.Random(seed)
    t.fill("fdcbb0")
    top = 17 if dado else 31
    for _ in range(7):
        x, y = rnd.randint(0, 31), rnd.randint(1, top)
        n = rnd.randint(3, 6)
        t.hl(x, x + n, y, "fca790")
        if y < top:
            t.hl(x + 1, x + n - 2, y + 1, "fca790")
    for _ in range(5):
        t.px(rnd.randint(0, 31), rnd.randint(1, top), "ffffff")
    x, y = rnd.randint(6, 26), rnd.randint(2, 6)
    for k in range(7):
        t.px(x, y + k, "966c6c")
        x += rnd.choice((-1, 0, 0, 1))
    if dado:
        t.hl(0, 31, 19, "fca790")
        t.hl(0, 31, 20, "f9c22b")
        t.hl(0, 31, 21, "9e4539")
        t.rect(0, 22, 31, 31, "b33831")
        t.hl(0, 31, 22, "ea4f36")
        t.hl(0, 31, 31, "6e2727")
        for _ in range(6):
            x, y = rnd.randint(0, 31), rnd.randint(24, 30)
            t.hl(x, x + rnd.randint(1, 3), y, "6e2727")


def arched_window(t):
    stucco(t, 21, dado=True)
    opening = arch_opening(15.5, 10, 5, 17)
    frame = arch_opening(15.5, 10, 7, 17) - opening
    for (x, y) in frame:
        t.px(x, y, MARBLE[0] if x < 16 else MARBLE[1])
    for (x, y) in opening:
        t.px(x, y, MARBLE[4] if (y < 9 and (x + y) % 2) else STONE[3])
        if x in (13, 18):
            t.px(x, y, STONE[1])
        elif y == 12:
            t.px(x, y, STONE[2])
    for (x, y) in frame:
        if (x + 1, y) not in frame and (x + 1, y) not in opening:
            t.px(x, y, MARBLE[3])
    t.rect(7, 18, 24, 19, MARBLE[1]), t.hl(7, 24, 18, MARBLE[0]), t.px(24, 19, MARBLE[3])
    for x0 in (3, 24):                              # open shutters
        t.rect(x0, 7, x0 + 4, 17, TEAL[2])
        t.vl(x0, 7, 17, TEAL[1]), t.vl(x0 + 4, 7, 17, TEAL[3])
        for y in range(8, 17, 2):
            t.hl(x0 + 1, x0 + 3, y, TEAL[3])
        t.hl(x0, x0 + 4, 7, TEAL[1])


def house_door(t):
    stucco(t, 33, dado=True)
    t.rect(7, 4, 24, 31, MARBLE[1])
    t.vl(7, 4, 31, MARBLE[0]), t.vl(24, 4, 31, MARBLE[3])
    t.rect(5, 1, 26, 3, MARBLE[1]), t.hl(5, 26, 1, MARBLE[0]), t.hl(5, 26, 4, MARBLE[3]), t.px(26, 2, MARBLE[3])
    t.rect(9, 6, 22, 31, WOOD[2])
    t.vl(9, 6, 31, WOOD[3]), t.hl(9, 22, 6, WOOD[4])
    for x0 in (10, 17):
        for y0 in (8, 20):
            t.rect(x0, y0, x0 + 4, y0 + 9, WOOD[1])
            t.hl(x0, x0 + 4, y0, WOOD[0]), t.vl(x0 + 4, y0, y0 + 9, WOOD[3]), t.hl(x0, x0 + 4, y0 + 9, WOOD[3])
    t.vl(15, 7, 31, WOOD[4]), t.vl(16, 7, 31, WOOD[3])
    for x in (13, 18):
        t.px(x, 18, GOLD[1]), t.px(x, 19, GOLD[3])


def shop_counter(t):
    t.fill(MARBLE[2])
    t.hl(0, 31, 0, MARBLE[0])
    t.rect(0, 1, 31, 3, MARBLE[1])
    t.hl(0, 31, 4, MARBLE[3])
    t.hl(0, 31, 5, MARBLE[4])
    for x0, base, dark, gem in ((0, "b33831", "6e2727", "fdcbb0"), (16, TEAL[2], TEAL[3], MARBLE[0])):
        t.rect(x0 + 1, 7, x0 + 14, 28, base)
        t.hl(x0 + 1, x0 + 14, 7, MARBLE[0]), t.vl(x0 + 1, 7, 28, MARBLE[0])
        t.hl(x0 + 1, x0 + 14, 28, dark), t.vl(x0 + 14, 8, 28, dark)
        for y in range(11, 25):
            for x in range(x0 + 2, x0 + 14):
                d = abs(x - (x0 + 7.5)) + abs(y - 17.5)
                if d <= 6:
                    t.px(x, y, GOLD[1] if d <= 2 else gem)
    t.hl(0, 31, 30, MARBLE[3])
    t.hl(0, 31, 31, MARBLE[4])


def pier_brace(t):
    line(t, 4, 5, 27, 26, WOOD[3], 3)
    line(t, 27, 5, 4, 26, WOOD[2], 3)
    line(t, 27, 5, 4, 26, WOOD[1])
    for x0 in (0, 28):
        t.rect(x0, 0, x0 + 3, 31, WOOD[2])
        t.vl(x0, 0, 31, WOOD[1]), t.vl(x0 + 3, 0, 31, WOOD[4])
    t.rect(0, 0, 31, 3, WOOD[2]), t.hl(0, 31, 0, WOOD[0]), t.hl(0, 31, 3, WOOD[4])
    t.rect(15, 15, 16, 17, STONE[1]), t.px(15, 15, STONE[0])
    for y in range(26, 32):                         # below the tide line
        for x in range(32):
            c = t.get(x, y)
            if c:
                t.px(x, y, {WOOD[1]: WOOD[2], WOOD[2]: WOOD[3], WOOD[3]: WOOD[4]}.get(c, c))
    for x in (0, 2, 28, 30):
        t.px(x, 26, LEAF[3]), t.px(x + 1, 27, LEAF[2])


def gangplank(t):
    t.fill(WOOD[1])
    t.hl(0, 31, 0, WOOD[3]), t.hl(0, 31, 1, WOOD[0]), t.hl(0, 31, 14, WOOD[3]), t.hl(0, 31, 15, WOOD[4])
    for x in range(3, 32, 8):
        t.vl(x, 2, 13, WOOD[3]), t.vl(x + 1, 2, 13, WOOD[0])
    for x, y, n in ((6, 5, 3), (14, 10, 4), (22, 4, 3), (29, 9, 4)):
        t.hl(x, x + n, y, WOOD[2])


def chain(t):
    for x in range(32):
        y = 3 + round(6 * math.sin(math.pi * x / 31))
        t.px(x, y, STONE[1] if x % 4 < 3 else STONE[3])
        if x % 4 == 1:
            t.px(x, y - 1, STONE[0]), t.px(x, y + 1, STONE[2])
        if x % 4 == 3:
            t.px(x, y + 1, STONE[3])


def column_stump(t):
    breaks = (2, 1, 0, 0, 1, 3, 4, 3, 2, 2, 1, 2)
    for x in range(2, 14):
        top = 10 + breaks[x - 2]
        c = (MARBLE[2], MARBLE[0], MARBLE[1])[x % 3]
        if x >= 10:
            c = {MARBLE[0]: MARBLE[1], MARBLE[1]: MARBLE[2], MARBLE[2]: MARBLE[3]}[c]
        t.vl(x, top, 26, c)
        t.px(x, top, MARBLE[0])
    t.vl(2, 13, 26, MARBLE[3]), t.vl(13, 13, 26, MARBLE[4])
    t.rect(1, 27, 14, 28, MARBLE[1]), t.hl(1, 14, 27, MARBLE[0]), t.px(14, 28, MARBLE[3])
    t.rect(0, 29, 15, 31, MARBLE[1]), t.hl(0, 15, 29, MARBLE[0]), t.hl(0, 15, 31, MARBLE[4]), t.px(15, 30, MARBLE[3])
    t.px(4, 20, "547e64"), t.px(5, 21, "374e4a"), t.px(4, 21, "547e64"), t.px(11, 17, "547e64")


OLIVE = (("92a984", "547e64", "374e4a", "374e4a"), ("b2ba90", "92a984", "547e64"), ("547e64", "374e4a", "313638"))


def olive_pot(t):
    shrub = {(x, y) for x in range(16) for y in range(1, 19) if math.hypot(x - 7.5, (y - 9.5) * 0.85) <= 7.2}
    t.rect(7, 17, 8, 21, "694f62")
    foliage(t, shrub, *OLIVE, step_x=4, step_y=4)
    pot = set()
    for y in range(21, 32):
        half = (6, 6, 5, 5, 5, 5, 4, 4, 4, 4, 5)[y - 21]
        pot.update((x, y) for x in range(8 - half, 8 + half))
    shade_mask(t, pot, ("e6904e", "cd683d", "9e4539", "7a3045"))
    t.hl(3, 12, 22, "7a3045")


def station_gable(t):
    """96x48 gable end for the docks station: a 45 degree roof, so it sits on a 96 px wide wall."""
    for y in range(48):
        half = y + 1
        for x in range(96):
            d = half - abs(x - 47.5)
            if d < 0:
                continue
            if d < 4:
                c = RED[0] if d < 1 else (RED[3] if d >= 3 else RED[1])
            elif d < 6:
                c = MARBLE[0] if d < 5 else MARBLE[2]
            else:
                c = TEAL[3] if y % 6 == 0 else (TEAL[1] if y % 6 == 1 else TEAL[2])
            t.px(x, y, c)
    for y, c in ((44, MARBLE[0]), (45, MARBLE[1]), (46, MARBLE[1]), (47, MARBLE[3])):
        t.hl(10, 85, y, c)

    def face(x, y, d):
        if d > 7.2:
            return GOLD[3]
        if d > 5.8:
            return GOLD[1] if x + y < 75 else GOLD[2]
        return MARBLE[0] if d < 5 else MARBLE[1]
    for y in range(18, 38):
        for x in range(38, 58):
            d = math.hypot(x - 47.5, y - 27.5)
            if d <= 8.2:
                t.px(x, y, face(x, y, d))
    for x, y in ((47, 23), (48, 23), (52, 27), (52, 28), (47, 32), (48, 32), (43, 27), (43, 28)):
        t.px(x, y, MARBLE[3])
    t.vl(47, 24, 28, INK), t.px(48, 28, INK), t.px(49, 29, INK), t.px(50, 29, INK), t.px(47, 27, "e83b3b")
    for cx in (22.5, 72.5):                         # portholes
        for y in range(33, 43):
            for x in range(int(cx) - 5, int(cx) + 6):
                d = math.hypot(x - cx, y - 37.5)
                if d <= 3.6:
                    t.px(x, y, GOLD[1] if d > 2.4 else ("8fd3ff" if x + y < cx + 37 else "4d9be6"))
    t.hl(45, 50, 11, TEAL[3]), t.hl(45, 50, 13, TEAL[3]), t.hl(45, 50, 15, TEAL[3])
    t.px(47, 0, GOLD[1]), t.px(48, 0, GOLD[2])


def aqueduct(t):
    """48x48 aqueduct bay with a transparent arch; piers join up when bays repeat."""
    opening = arch_opening(23.5, 26, 15, 47)
    solid = {(x, y) for x in range(48) for y in range(48)} - opening
    for (x, y) in solid:
        r = y // 8
        c = TAN[0] if y % 8 == 0 else (TAN[2] if y % 8 == 7 else TAN[1])
        if (x + 8 * (r % 2)) % 16 == 15:
            c = TAN[2]
        t.px(x, y, c)
    ring = (arch_opening(23.5, 26, 19, 47) - opening) & solid
    for (x, y) in ring:
        if y < 26:
            seg = int(math.degrees(math.atan2(26 - y, x - 23.5)) // 15)
            d = math.hypot(x - 23.5, y - 26)
            t.px(x, y, ("e6904e" if d < 17 else "cd683d") if seg % 2 else ("cd683d" if d < 17 else "9e4539"))
        elif y in (26, 27):
            t.px(x, y, TAN[0] if y == 26 else TAN[3])
    for (x, y) in solid:
        if any(n in opening for n in ((x + 1, y), (x - 1, y), (x, y + 1))):
            t.px(x, y, TAN[3])
    t.rect(0, 0, 47, 1, TAN[0]), t.hl(0, 47, 2, TAN[1]), t.hl(0, 47, 3, TAN[3])
    t.rect(22, 5, 25, 10, TAN[0]), t.vl(25, 5, 10, TAN[2]), t.hl(22, 25, 10, TAN[3])
    for x, y in ((3, 30), (4, 31), (43, 38), (44, 37), (6, 44), (41, 12)):
        t.px(x, y, "547e64"), t.px(x, y + 1, "374e4a")
    for x in (10, 30):                              # drip stain from the channel
        t.vl(x, 4, 8, TAN[2])


def harbor_crane(t):
    t.rect(2, 44, 22, 47, WOOD[2]), t.hl(2, 22, 44, WOOD[0]), t.hl(2, 22, 47, WOOD[4])
    line(t, 4, 42, 9, 33, WOOD[3], 2), line(t, 18, 42, 13, 33, WOOD[3], 2)
    line(t, 13, 24, 28, 7, WOOD[3], 2)
    t.rect(9, 6, 13, 43, WOOD[2])
    t.vl(9, 6, 43, WOOD[1]), t.vl(12, 6, 43, WOOD[3]), t.vl(13, 6, 43, WOOD[4])
    line(t, 10, 8, 42, 2, WOOD[2], 3)
    line(t, 10, 8, 42, 2, WOOD[0])
    line(t, 10, 11, 42, 5, WOOD[4])
    for y in (14, 38):
        t.hl(9, 13, y, STONE[0]), t.hl(9, 13, y + 1, STONE[3])
    for y in range(26, 35):                         # winch
        for x in range(6, 17):
            d = math.hypot(x - 11, y - 30)
            if d <= 3.6:
                t.px(x, y, STONE[3] if d > 2.6 else (STONE[0] if d < 1 else STONE[1]))
    line(t, 14, 30, 18, 27, STONE[2])
    t.px(19, 27, STONE[0])
    t.rect(40, 2, 43, 6, STONE[2]), t.px(41, 3, STONE[0]), t.hl(40, 43, 6, STONE[3])
    for y in range(7, 25):
        t.px(41, y, TAN[3] if y % 3 == 0 else TAN[1])
    line(t, 41, 24, 36, 29, TAN[2]), line(t, 41, 24, 46, 29, TAN[2])
    t.rect(35, 30, 46, 40, WOOD[1])
    t.hl(35, 46, 30, WOOD[0]), t.vl(35, 30, 40, WOOD[3]), t.vl(46, 30, 40, WOOD[4]), t.hl(35, 46, 40, WOOD[4])
    line(t, 37, 38, 44, 32, WOOD[2]), line(t, 37, 32, 44, 38, WOOD[2])


def sailboat(t):
    t.rect(22, 2, 23, 33, WOOD[3]), t.vl(22, 2, 33, WOOD[2])
    for x in range(9, 37):                          # square sail, billowing at the foot
        foot = 27 - round(3 * math.sin(math.pi * (x - 9) / 27))
        for y in range(7, foot + 1):
            c = MARBLE[0] if x < 27 else MARBLE[1]
            if y in (10, 11):
                c = RED[1] if x < 27 else RED[2]
            if y == foot:
                c = MARBLE[3]
            elif y == foot - 1:
                c = MARBLE[2]
            t.px(x, y, c)
        t.px(x, 7, MARBLE[1])
    t.vl(9, 7, 27, MARBLE[2]), t.vl(36, 7, 27, MARBLE[3])
    for y in range(13, 22):                         # sun emblem
        for x in range(18, 28):
            d = math.hypot(x - 22.5, y - 17)
            if d <= 3.3:
                t.px(x, y, GOLD[0] if d < 1.4 else (GOLD[1] if x + y < 41 else GOLD[2]))
    t.hl(7, 38, 5, WOOD[1]), t.hl(7, 38, 6, WOOD[3])
    line(t, 8, 7, 5, 33, TAN[2]), line(t, 37, 7, 42, 33, TAN[2])
    t.px(22, 1, GOLD[1]), t.px(23, 1, GOLD[2])
    t.hl(24, 29, 2, TEAL[1]), t.hl(24, 28, 3, TEAL[2]), t.hl(24, 26, 4, TEAL[3])
    for y in range(34, 43):                         # hull
        k = y - 34
        x0, x1 = 3 + k + (k * k) // 8, 44 - k - (k * k) // 8
        c = (WOOD[0], WOOD[1], WOOD[2], WOOD[2], RED[1], RED[2], WOOD[3], WOOD[3], WOOD[4])[k]
        t.hl(x0, x1, y, c)
        t.px(x0, y, WOOD[4]), t.px(x1, y, WOOD[4])
    for x, y, c in ((2, 33, WOOD[2]), (1, 32, WOOD[2]), (1, 31, WOOD[1]), (2, 30, WOOD[1]), (3, 30, WOOD[0]),
                    (45, 33, WOOD[2]), (46, 32, WOOD[2]), (46, 31, WOOD[1]), (45, 30, GOLD[1])):
        t.px(x, y, c)
    for x in range(10, 38, 6):
        t.px(x, 36, WOOD[4])
    for x in range(0, 48, 6):
        t.px(x, 45, "8fd3ff"), t.px(x + 1, 45, "4d9be6"), t.px(x + 3, 46, "4d9be6")


def olive_tree(t):
    for y in range(26, 47):                         # twisted trunk
        cx = 23 + round(2 * math.sin((y - 26) / 3.5))
        half = 2 + (y > 40) + (y > 43) + (y > 45)
        t.hl(cx - half, cx + half, y, "966c6c")
        t.px(cx - half, y, "ab947a"), t.px(cx + half, y, "694f62"), t.px(cx + half - 1, y, "694f62")
        if y % 4 == 0:
            t.px(cx, y, "694f62")
    line(t, 22, 29, 14, 22, "966c6c", 2), line(t, 25, 29, 33, 21, "694f62", 2)
    canopy = set()
    for cx, cy, r in ((15, 14, 9), (30, 12, 10), (23, 19, 8), (39, 18, 6), (7, 19, 5)):
        canopy |= {(x, y) for x in range(48) for y in range(30) if math.hypot(x - cx, (y - cy) * 1.15) <= r}
    foliage(t, canopy, *OLIVE, step_x=6, step_y=4)
    for x, y in ((12, 10), (27, 7), (34, 15), (19, 20)):   # olives
        if t.get(x, y):
            t.px(x, y, "323353")


def tournament_board(t):
    for x0 in (4, 41):
        t.rect(x0, 5, x0 + 2, 47, WOOD[2])
        t.vl(x0, 5, 47, WOOD[1]), t.vl(x0 + 2, 5, 47, WOOD[4])
    t.rect(1, 1, 46, 3, RED[1]), t.hl(1, 46, 1, RED[0]), t.hl(1, 46, 4, RED[3]), t.hl(3, 44, 0, RED[2])
    t.rect(3, 6, 44, 38, STONE[3])
    t.hl(3, 44, 6, GOLD[0]), t.vl(3, 6, 38, GOLD[1]), t.hl(3, 44, 38, GOLD[3]), t.vl(44, 6, 38, GOLD[3])
    t.rect(4, 7, 43, 15, INK)
    text(t, 14, 9, "ARENA", GOLD[1])
    t.hl(4, 43, 16, GOLD[2])
    for flip in (False, True):
        def fx(x):
            return 47 - x if flip else x
        for i, y in enumerate((20, 24, 28, 32)):
            t.hl(min(fx(8), fx(13)), max(fx(8), fx(13)), y, MARBLE[1])
            t.px(fx(6), y, "1ebc73" if (i + flip) % 2 == 0 else "e83b3b")
        for y0 in (20, 28):
            t.vl(fx(14), y0, y0 + 4, MARBLE[2])
            t.hl(min(fx(15), fx(17)), max(fx(15), fx(17)), y0 + 2, MARBLE[1])
        t.vl(fx(18), 22, 30, MARBLE[2])
        t.hl(min(fx(19), fx(20)), max(fx(19), fx(20)), 26, MARBLE[1])
    t.rect(22, 23, 25, 27, GOLD[1])                 # trophy
    t.px(22, 23, GOLD[0]), t.px(21, 24, GOLD[1]), t.px(26, 24, GOLD[2]), t.vl(25, 23, 27, GOLD[2])
    t.rect(23, 28, 24, 29, GOLD[3]), t.hl(22, 25, 30, GOLD[2])


def fountain_spout(t):
    t.rect(1, 40, 30, 47, MARBLE[1])                # lower basin
    t.hl(1, 30, 40, MARBLE[0]), t.rect(2, 41, 29, 42, "4d9be6"), t.hl(1, 30, 43, MARBLE[0])
    t.hl(1, 30, 47, MARBLE[4]), t.vl(30, 41, 46, MARBLE[3]), t.vl(1, 41, 46, MARBLE[0])
    for x in range(4, 28, 7):
        t.vl(x + 5, 44, 46, MARBLE[2])
    t.rect(14, 20, 17, 39, MARBLE[1])
    t.vl(14, 20, 39, MARBLE[0]), t.vl(17, 20, 39, MARBLE[3])
    t.hl(13, 18, 30, MARBLE[0]), t.hl(13, 18, 31, MARBLE[3])
    for y, x0, c in ((14, 3, MARBLE[0]), (15, 3, MARBLE[1]), (16, 5, MARBLE[1]), (17, 7, MARBLE[2]),
                     (18, 10, MARBLE[2]), (19, 12, MARBLE[3])):
        t.hl(x0, 31 - x0, y, c)
        t.px(x0, y, MARBLE[3]), t.px(31 - x0, y, MARBLE[3])
    t.hl(5, 26, 13, "4d9be6")
    for x in range(6, 26, 5):
        t.px(x, 13, "8fd3ff")
    t.rect(15, 7, 16, 12, MARBLE[1]), t.vl(16, 7, 12, MARBLE[3])
    t.rect(14, 4, 17, 6, GOLD[1]), t.px(14, 4, GOLD[0]), t.hl(15, 17, 6, GOLD[3])
    for side in (-1, 1):                            # jets and the overflow
        for i in range(9):
            x, y = round(15.5 + side * (1.5 + i)), 3 + round(i * i * 0.13)
            t.px(x, y, "ffffff" if i % 2 == 0 else "8fd3ff")
            t.px(x, y + 1, "4d9be6")
        x = 4 if side < 0 else 27                  # sheet falling from the bowl into the basin
        for y in range(16, 41):
            t.px(x, y, "8fd3ff" if y % 6 else "ffffff"), t.px(x - side, y, "4d9be6")
        t.px(x + side, 41, "ffffff"), t.px(x, 41, "ffffff"), t.px(x - side * 2, 41, "8fd3ff")


def market_stall(t):
    t.hl(0, 47, 1, WOOD[3])
    for x in range(48):
        tones = RED if (x // 6) % 2 == 0 else MARBLE
        cx = (x // 6) * 6 + 2.5
        limit = 10 + math.sqrt(max(0.0, 9 - (x - cx) ** 2))
        for y in range(2, 14):
            if y > limit:
                continue
            c = tones[0] if y == 2 else (tones[1] if y < 8 else tones[2])
            if y >= limit - 1:
                c = tones[3]
            t.px(x, y, c)
    for x0 in (2, 43):
        t.rect(x0, 13, x0 + 2, 47, WOOD[2])
        t.vl(x0, 13, 47, WOOD[1]), t.vl(x0 + 2, 13, 47, WOOD[4])
    for x in (13, 24, 35):                          # herbs hung from the frame
        t.vl(x, 13, 16, TAN[2])
        t.rect(x - 1, 17, x + 1, 20, LEAF[2]), t.px(x - 1, 17, LEAF[1]), t.px(x + 1, 20, LEAF[3])
    t.rect(5, 32, 42, 47, WOOD[2])
    t.hl(3, 44, 30, WOOD[0]), t.hl(3, 44, 31, WOOD[1]), t.hl(5, 42, 32, WOOD[4]), t.hl(5, 42, 47, WOOD[4])
    for x in range(11, 42, 7):
        t.vl(x, 33, 46, WOOD[3])
    for x0, tones in ((7, ("f57d4a", "e83b3b", "ae2334")), (16, ("fbff86", "f9c22b", "f79617")),
                      (25, ("cddf6c", "91db69", "1ebc73"))):
        for r, (a, b) in enumerate(((0, 6), (1, 5), (2, 4))):
            t.hl(x0 + a, x0 + b, 29 - r, tones[1])
            t.px(x0 + b, 29 - r, tones[2])
        t.px(x0 + 2, 28, tones[0]), t.px(x0 + 3, 27, tones[0]), t.px(x0 + 1, 29, tones[0])
    jar = set()
    for y in range(21, 30):
        half = (1, 1, 2, 3, 3, 3, 3, 2, 2)[y - 21]
        jar.update((x, y) for x in range(38 - half, 38 + half))
    shade_mask(t, jar, ("e6904e", "cd683d", "9e4539", "7a3045"))


def pennant_pole(t):
    t.rect(7, 4, 8, 45, STONE[1]), t.vl(8, 4, 45, STONE[3])
    t.px(7, 1, GOLD[0]), t.px(7, 2, GOLD[1]), t.px(8, 2, GOLD[2]), t.px(7, 3, GOLD[1]), t.px(8, 3, GOLD[3])
    for y in range(5, 14):
        n = 7 - round(abs(y - 9) * 1.6)
        for x in range(9, 9 + max(0, n)):
            t.px(x, y, RED[0] if y < 8 else (RED[1] if y < 11 else RED[2]))
    t.px(10, 9, GOLD[1]), t.px(11, 9, GOLD[0])
    t.rect(5, 46, 10, 47, STONE[2]), t.hl(5, 10, 46, STONE[0])


def signpost(t):
    t.rect(7, 6, 8, 47, WOOD[2]), t.vl(8, 6, 47, WOOD[4])
    t.px(7, 5, WOOD[0]), t.px(8, 5, WOOD[1])
    t.rect(2, 9, 14, 15, TEAL[2]), t.hl(2, 14, 9, TEAL[1]), t.hl(2, 14, 15, TEAL[3])   # to the docks
    t.vl(1, 10, 14, TEAL[2]), t.vl(0, 11, 13, TEAL[3])
    t.hl(4, 11, 12, MARBLE[0]), t.px(5, 11, MARBLE[0]), t.px(5, 13, MARBLE[0]), t.px(6, 10, MARBLE[0]), t.px(6, 14, MARBLE[0])
    t.rect(1, 20, 13, 26, RED[1]), t.hl(1, 13, 20, RED[0]), t.hl(1, 13, 26, RED[3])    # to the arena
    t.vl(14, 21, 25, RED[1]), t.vl(15, 22, 24, RED[2])
    t.hl(4, 11, 23, GOLD[1]), t.px(10, 22, GOLD[1]), t.px(10, 24, GOLD[1]), t.px(9, 21, GOLD[1]), t.px(9, 25, GOLD[1])
    t.hl(5, 10, 47, STONE[3])


# --------------------------------------------------------------------------
# Bazaar: stall fabrics, rugs and goods, and a balcony balustrade

CREAM = ("fdcbb0", "fca790", "e6904e")
CANOPIES = {"red": (("f57d4a", "ea4f36", "b33831"), CREAM),
            "purple": (("a884f3", "905ea9", "6b3e75"), ("fbff86", "f9c22b", "f79617")),
            "green": (("30e1b9", "0eaf9b", "0b8a8f"), CREAM)}


def canopy(t, colour):
    """Striped stall canopy, seamless: 8 px stripes with a lit edge and a fold in each."""
    a, b = CANOPIES[colour]
    for x in range(32):
        tones = a if (x // 8) % 2 == 0 else b
        for y in range(32):
            c = tones[1]
            if x % 8 == 0:
                c = tones[0]
            elif x % 8 == 7:
                c = tones[2]
            elif y % 16 == 15 and x % 8 in (3, 4):
                c = tones[2]
            t.px(x, y, c)


def valance(t, colour):
    """The canopy's hanging edge: a gold-trimmed band, scallops and a tassel between each pair."""
    a, b = CANOPIES[colour]
    for x in range(32):
        tones = a if (x // 8) % 2 == 0 else b
        cx = (x // 8) * 8 + 3.5
        limit = 6 + math.sqrt(max(0.0, 16 - (x - cx) ** 2))
        for y in range(16):
            if y < 2:
                t.px(x, y, GOLD[1] if y == 0 else GOLD[2])
            elif y <= limit:
                t.px(x, y, tones[2] if y >= limit - 1 else tones[1])
    for x in range(0, 32, 8):
        t.vl(x, 2, 11, GOLD[3])
        t.rect(x, 12, x, 14, GOLD[1]), t.px(x, 15, GOLD[2])


def stall_counter(t):
    """Painted plank front of a bazaar counter, repeats sideways."""
    for x in range(32):
        c = WOOD[1] if x % 8 not in (0, 7) else (WOOD[0] if x % 8 == 0 else WOOD[3])
        t.vl(x, 0, 15, c)
    t.hl(0, 31, 0, WOOD[0]), t.hl(0, 31, 1, WOOD[2]), t.hl(0, 31, 15, WOOD[4])
    t.rect(0, 4, 31, 8, "b33831"), t.hl(0, 31, 4, GOLD[1]), t.hl(0, 31, 8, GOLD[2])
    for x in range(0, 32, 8):
        for d in range(2):
            t.hl(x + 3 - d, x + 4 + d, 5 + d, GOLD[0]), t.hl(x + 3 - d, x + 4 + d, 7 - d, GOLD[1])


RUGS = {"a": ("b33831", "6e2727", "0b8a8f", "f9c22b", "fdcbb0"),
        "b": ("4d65b4", "323353", "f79617", "fdcbb0", "ffffff")}


def rug(t, kind):
    """A 32x48 carpet hung on a stall: border, a field of lozenges and a fringe at each end."""
    field, dark, motif, trim, fringe = RUGS[kind]
    for y in range(3, 45):
        for x in range(32):
            edge = min(x, 31 - x, y - 3, 44 - y)
            if edge < 1:
                c = dark
            elif edge < 3:
                c = trim if (x + y) % 4 else dark
            elif edge < 4:
                c = dark
            else:
                d = abs((x - 15.5)) / 1.0 + abs((y - 3) % 14 - 6.5)
                c = motif if 4 <= d < 6 else (trim if d < 2 else field)
            t.px(x, y, c)
    for x in range(1, 32, 2):
        for y in (0, 1, 2, 45, 46, 47):
            t.px(x, y, fringe)


SPICES = {"red": ("f57d4a", "e83b3b", "ae2334"), "yellow": ("fbff86", "f9c22b", "f79617"),
          "green": ("cddf6c", "91db69", "239063")}


def spice_bowl(t, colour):
    """A clay bowl heaped with spice, 12 px across in the bottom half of a 16 px tile, symmetric for turning."""
    light, base, dark = SPICES[colour]
    for y, half in ((0, 1), (1, 3), (2, 5), (3, 6)):
        for x in range(8 - half, 8 + half):
            t.px(x, y + 8, light if x < 7 and y < 3 else (dark if x >= 8 + half - 2 else base))
    for y, half in ((4, 6), (5, 6), (6, 5), (7, 4)):
        for x in range(8 - half, 8 + half):
            t.px(x, y + 8, "cd683d" if y == 4 else ("9e4539" if x < 9 else "7a3045"))


def fruit_basket(t):
    """A woven basket of oranges, apples and limes in the bottom half of a 16 px tile, symmetric for turning."""
    fruit = ("f79617", "e83b3b", "91db69", "f9c22b")
    for y, half in ((0, 2), (1, 4), (2, 5), (3, 6)):
        for x in range(8 - half, 8 + half):
            t.px(x, y + 8, fruit[(x // 2 + y) % 4] if (x + y) % 3 else fruit[(x // 2) % 4])
    for y, half in ((4, 7), (5, 7), (6, 6), (7, 5)):
        for x in range(8 - half, 8 + half):
            t.px(x, y + 8, TAN[1] if (x + y) % 2 else TAN[2])


def balustrade(t):
    """Marble balcony rail: top and bottom rails with vase-shaped balusters, see-through between."""
    t.rect(0, 0, 31, 2, MARBLE[1]), t.hl(0, 31, 0, MARBLE[0]), t.hl(0, 31, 2, MARBLE[3])
    t.rect(0, 13, 31, 15, MARBLE[1]), t.hl(0, 31, 13, MARBLE[0]), t.hl(0, 31, 15, MARBLE[3])
    for x0 in range(2, 32, 8):
        for y, half in ((3, 1), (4, 2), (5, 2), (6, 1), (7, 1), (8, 2), (9, 2), (10, 2), (11, 1), (12, 2)):
            for x in range(x0 + 2 - half, x0 + 2 + half):
                t.px(x, y, MARBLE[0] if x < x0 + 2 else MARBLE[2])


# --------------------------------------------------------------------------
# Layout


# --------------------------------------------------------------------------
# Harbour craft: the galley sailboats players arrive on, the ferry, and the crane's moving parts


def galley_hull(t, mosaic=False):
    """The galley's side, 16 px from keel to rail: a rail, a red band with a gold laurel, and
    clinker strakes below. The mosaic variant has a tiled panel in the band."""
    t.hl(0, 31, 0, WOOD[1]), t.hl(0, 31, 1, WOOD[3])
    t.rect(0, 2, 31, 6, RED[2])
    t.hl(0, 31, 2, RED[1])
    for x in range(32):                             # the laurel's stem waves along the band
        t.px(x, 4 + (1 if x % 8 in (2, 3, 4) else 0), GOLD[2])
    for x in range(0, 32, 4):                       # leaves either side of it
        t.px(x + 1, 3, GOLD[1]), t.px(x + 3, 6 if x % 8 == 0 else 3, GOLD[1])
    t.hl(0, 31, 7, GOLD[2]), t.hl(0, 31, 8, WOOD[3])
    for y in range(9, 16):
        t.hl(0, 31, y, WOOD[1] if y in (9, 12) else (WOOD[3] if y in (11, 14) else WOOD[2]))
    for x, y0 in ((5, 9), (21, 9), (13, 12), (29, 12)):  # plank butts, staggered
        t.vl(x, y0, y0 + 1, WOOD[3])
    if mosaic:
        t.rect(8, 1, 23, 8, GOLD[3])
        for y in range(2, 8):
            for x in range(9, 23):
                t.px(x, y, ("4d65b4", MARBLE[1], GOLD[1], "4d9be6")[(x // 2 + y // 2) % 4])
        t.hl(9, 22, 2, GOLD[1]), t.hl(9, 22, 7, GOLD[2])


def galley_sail(t):
    """A square canvas sail with a spread-winged gold eagle, its foot billowing out."""
    for x in range(2, 46):
        foot = 45 - round(2 * math.sin(math.pi * (x - 2) / 43))
        for y in range(2, foot + 1):
            c = MARBLE[0] if x < 9 else MARBLE[1]
            if (x - 2) % 7 == 0 or (y - 2) % 7 == 0:
                c = STONE[0]                        # the seams of the cloth panels
            if y == foot:
                c = STONE[1]
            t.px(x, y, c)
    t.hl(2, 45, 2, STONE[1]), t.vl(2, 2, 44, STONE[0]), t.vl(45, 2, 43, STONE[1])
    t.hl(3, 44, 6, RED[1]), t.hl(3, 44, 7, RED[2])
    eagle = {}
    for i in range(6):                              # wings: feathers fanning up and out
        for side in (-1, 1):
            n = 15 - i
            for k in range(n + 1):
                x = 24 + side * (3 + k)
                y = 22 + i - round((7 - i * 0.6) * k / n)
                eagle[(x, y)] = GOLD[1] if (i + k // 3) % 2 == 0 else GOLD[2]
                eagle[(x, y + 1)] = GOLD[2]
    for y in range(20, 33):                         # body
        half = 3 if 22 <= y <= 30 else 2
        for x in range(24 - half, 24 + half + 1):
            eagle[(x, y)] = GOLD[1] if x <= 24 else GOLD[2]
    for y in range(15, 20):                         # head and neck
        for x in range(22, 27):
            if (x - 24) ** 2 + (y - 17) ** 2 <= 5:
                eagle[(x, y)] = GOLD[0] if x < 24 else GOLD[1]
    eagle[(27, 17)], eagle[(27, 18)], eagle[(28, 18)] = GOLD[2], GOLD[3], GOLD[3]   # beak
    for r in range(33, 38):                         # tail fan
        for x in range(24 - (r - 31), 24 + (r - 31) + 1):
            eagle[(x, r)] = GOLD[2] if (x + r) % 3 else GOLD[3]
    for x in (21, 22, 26, 27):                      # talons
        eagle[(x, 32)] = GOLD[3]
    for (x, y), c in eagle.items():
        t.px(x, y, c)
    for (x, y) in eagle:                            # a dark edge round the eagle
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if n not in eagle and 2 < n[0] < 45 and 7 < n[1] < 43:
                t.px(n[0], n[1], GOLD[4])
    t.px(25, 16, INK)


def galley_post(t, stern):
    """A side view of the galley's stem post rising from the hull: the stern's ends in an eagle's
    head looking forward (to +x), the prow's curls back into a gilded ram's horn."""
    for y in range(12, 32):
        x0 = 6 + (2 if y > 24 else (1 if y > 18 else 0)) - (0 if stern else 1)
        t.hl(x0, x0 + 3, y, WOOD[2])
        t.px(x0, y, WOOD[1]), t.px(x0 + 3, y, WOOD[3])
    for y in (16, 24):
        t.hl(5, 11, y, GOLD[2])
    if stern:
        for y in range(1, 13):                      # the eagle's head, looking forward
            for x in range(3, 13):
                d = math.hypot(x - 7, (y - 7) * 1.1)
                if d <= 4.6:
                    t.px(x, y, GOLD[3] if d > 3.8 else (GOLD[0] if x + y < 12 else GOLD[1]))
        t.px(12, 6, GOLD[2]), t.px(13, 7, GOLD[2]), t.px(13, 8, GOLD[3]), t.px(12, 8, GOLD[3])
        t.px(9, 5, INK)
        for x in range(4, 10):                      # neck feathers
            t.px(x, 11 + (x % 2), GOLD[2])
    else:
        for y in range(0, 14):                      # the horn curls round on itself
            for x in range(1, 15):
                d = math.hypot(x - 8, y - 7)
                if 3.2 <= d <= 6.2:
                    t.px(x, y, GOLD[3] if d > 5.4 else (GOLD[1] if y < 7 else GOLD[2]))
                elif d < 1.6:
                    t.px(x, y, GOLD[0])
        t.rect(6, 11, 9, 13, WOOD[2])


def crane_wheel(t):
    """The winch's spoked wheel face, 13 px across."""
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7.5, y - 7.5)
            if d > 6.6:
                continue
            if d > 5.6:
                c = STONE[3] if x + y > 15 else STONE[2]     # iron tyre
            elif d > 4.4:
                c = WOOD[1] if x + y < 15 else WOOD[2]
            elif d < 1.6:
                c = STONE[0] if d < 0.8 else STONE[1]        # hub
            else:
                a = math.degrees(math.atan2(y - 7.5, x - 7.5)) % 45
                c = WOOD[1] if a < 9 or a > 36 else WOOD[4]
            t.px(x, y, c)


def crane_sheave(t):
    """The jib's iron pulley, 9 px across, with the groove the rope runs in."""
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7.5, y - 7.5)
            if d <= 4.6:
                t.px(x, y, STONE[3] if d > 3.8 else (STONE[2] if d > 2.8 else (STONE[0] if d < 1 else STONE[1])))


def crane_hook(t):
    """An iron cargo hook under a shackle, its point turned up on the left."""
    for y in range(0, 4):
        for x in range(5, 11):
            d = math.hypot(x - 7.5, y - 2)
            if 1.2 <= d <= 2.6:
                t.px(x, y, STONE[1] if x < 8 else STONE[2])
    t.rect(7, 4, 8, 10, STONE[1]), t.vl(8, 4, 10, STONE[2])
    for y in range(9, 16):
        for x in range(2, 12):
            d = math.hypot(x - 6.5, y - 10.5)
            if 2.6 <= d <= 4.4 and y >= 10:
                t.px(x, y, STONE[1] if x < 7 else STONE[3])
    t.vl(2, 8, 10, STONE[1]), t.px(2, 7, STONE[0])


def ferry_hull_band(t):
    """The ferry's side from rail to keel, 32 px: white topsides with portholes, a red stripe,
    and teal plating going green at the waterline. Repeats sideways."""
    t.hl(0, 31, 0, STONE[3])
    t.rect(0, 1, 31, 12, MARBLE[1])
    t.hl(0, 31, 1, MARBLE[0]), t.hl(0, 31, 13, MARBLE[2])
    for cx in (7, 23):
        for y in range(4, 10):
            for x in range(cx - 3, cx + 3):
                d = math.hypot(x + 0.5 - cx, y + 0.5 - 7)
                if d <= 2.9:
                    t.px(x, y, STONE[3] if d > 2.0 else ("8fd3ff" if x < cx - 1 and y < 7 else "4d9be6"))
    t.rect(0, 14, 31, 16, RED[1]), t.hl(0, 31, 16, RED[2])
    t.rect(0, 17, 31, 31, TEAL[2])
    t.hl(0, 31, 23, TEAL[3]), t.vl(0, 17, 22, TEAL[3]), t.vl(16, 24, 31, TEAL[3])
    for y in range(28, 32):
        for x in range(32):
            t.px(x, y, TEAL[3] if (x + y) % 5 else "374e4a")
    for x in range(3, 32, 8):                       # rivets
        t.px(x, 19, TEAL[1]), t.px(x + 4, 26, TEAL[1])


def ferry_cabin(t):
    """The cabin's wall: cream panels with two windows under a teal trim. Repeats sideways."""
    t.rect(0, 0, 31, 31, MARBLE[1])
    t.hl(0, 31, 0, TEAL[3]), t.hl(0, 31, 1, TEAL[2]), t.hl(0, 31, 2, TEAL[3])
    for x0 in (4, 20):
        t.rect(x0, 7, x0 + 8, 18, TEAL[3])
        t.rect(x0 + 1, 8, x0 + 7, 17, "4d9be6")
        for k in range(4):
            t.px(x0 + 2 + k, 13 - k, "8fd3ff")
        t.hl(x0 + 1, x0 + 7, 12, TEAL[3])
        t.hl(x0, x0 + 8, 19, MARBLE[2])
    t.rect(0, 25, 31, 31, MARBLE[2]), t.hl(0, 31, 25, MARBLE[0]), t.hl(0, 31, 31, STONE[3])
    t.vl(0, 3, 24, MARBLE[0]), t.vl(16, 3, 24, MARBLE[2])


def ferry_funnel(t):
    """The funnel's casing: a black top, a white band, then red with a gold line."""
    t.rect(0, 0, 15, 3, "3e3546"), t.hl(0, 15, 0, INK)
    t.rect(0, 4, 15, 6, MARBLE[0])
    t.rect(0, 7, 15, 31, RED[1])
    t.hl(0, 15, 9, GOLD[1])
    for x in (0, 4, 8, 12):
        t.vl(x, 11, 31, RED[2])


def ferry_rail(t):
    """A deck rail, see-through between its stanchions. Repeats sideways."""
    for x in (0, 8, 16, 24):
        t.vl(x, 6, 15, STONE[1])
    t.hl(0, 31, 6, MARBLE[0]), t.hl(0, 31, 7, STONE[1])
    t.hl(0, 31, 11, STONE[1])


def cargo_tarp(t):
    """Canvas lashed over deck cargo, with the rope net across it. Repeats both ways."""
    t.fill(TAN[1])
    for y in range(16):
        for x in range(32):
            if (x + 2 * y) % 11 == 0:
                t.px(x, y, TAN[2])                  # folds
            if (x + y) % 8 == 0 or (x - y) % 8 == 0:
                t.px(x, y, WOOD[2])                 # the net
    t.hl(0, 31, 0, TAN[0])


# --------------------------------------------------------------------------
# The west: the aqueduct's tall piers, the barren valley and the Minoan labyrinth

# Warm Minoan sandstone: light, face, shade, joint.
SANDSTONE = ("fdcbb0", "fca790", "e6904e", "cd683d")
# Dry ground: dust, earth, crack shade, deep crack.
EARTH = ("b2ba90", "ab947a", "966c6c", "694f62")
FRESCO_BLUE = ("8fd3ff", "4d9be6", "4d65b4", "323353")


def dirt_path(t, seed):
    """Packed red earth with a few pebbles, for the path down to the labyrinth."""
    dirt(t, seed)


def barren_ground(t, seed):
    """Dry earth: a few specks and one short crack."""
    barren(t, seed)


def dry_grass(t, seed):
    """Grass gone yellow: the land between the lawns and the barren valley."""
    dry_ground(t, seed)


def cliff_rock(t, seed):
    """Layered rock for the terraces' faces: wavy strata, lit along their tops, with cracks."""
    rnd = random.Random(seed)
    t.fill(EARTH[1])
    for k, base in enumerate((0, 9, 16, 24)):
        phase = rnd.random() * 6.28
        for x in range(32):
            y = base + round(1.4 * math.sin(x * 6.2832 / 32 * (k % 2 + 1) + phase))
            t.px(x, y, EARTH[3]), t.px(x, y + 1, EARTH[0]), t.px(x, y - 1, EARTH[2])
            if (x + k * 7) % 11 < 4:
                t.px(x, y - 2, EARTH[2])
    for _ in range(9):                                  # cracks down through a stratum
        x, y = rnd.randint(0, 31), rnd.randint(0, 31)
        for k in range(rnd.randint(3, 5)):
            t.px(x, y + k, EARTH[3]), t.px(x + 1, y + k, EARTH[0])
            x += rnd.choice((0, 0, 1, -1))
    for _ in range(10):
        x, y = rnd.randint(0, 31), rnd.randint(0, 31)
        t.px(x, y, "45293f" if rnd.random() < 0.4 else EARTH[2]), t.px(x + 1, y, EARTH[2])
    for _ in range(8):
        t.px(rnd.randint(0, 31), rnd.randint(0, 31), EARTH[0])


def sandstone_wall(t, seed):
    blocks(t, 12, 8, (SANDSTONE[0], SANDSTONE[1], SANDSTONE[3], SANDSTONE[2]), seed, chips=0.3)
    rnd = random.Random(seed + 1)
    for _ in range(14):
        t.px(rnd.randint(0, 31), rnd.randint(0, 31), rnd.choice((SANDSTONE[0], SANDSTONE[2])))


def sandstone_paving(t, seed):
    blocks(t, 16, 8, (SANDSTONE[0], SANDSTONE[1], SANDSTONE[2], SANDSTONE[3]), seed, chips=0.25)
    rnd = random.Random(seed + 1)
    for _ in range(18):
        t.px(rnd.randint(0, 31), rnd.randint(0, 31), rnd.choice((SANDSTONE[0], SANDSTONE[2], "fbb954")))


def minoan_frieze(t):
    """The palace's running spirals: cream scrolls on blue between gold lines, every 16 px."""
    t.fill(FRESCO_BLUE[2])
    t.hl(0, 31, 0, FRESCO_BLUE[3]), t.hl(0, 31, 1, "f9c22b")
    t.hl(0, 31, 14, "f9c22b"), t.hl(0, 31, 15, FRESCO_BLUE[3])
    t.rect(0, 2, 31, 3, FRESCO_BLUE[1])
    for cx in (4, 20):
        for x in range(cx - 4, cx + 5):
            for y in range(3, 13):
                d = math.hypot(x - cx, y - 8)
                if 2.5 <= d < 3.6:
                    t.px(x, y, "ffffff" if y < 8 else "fdcbb0")
        t.px(cx, 8, "f9c22b"), t.px(cx + 1, 8, "f9c22b")
        line(t, cx + 3, 10, cx + 13, 5, "fdcbb0")         # the scroll runs on to the next spiral
        t.px(cx + 8, 12, "f9c22b"), t.px(cx + 8, 4, "8fd3ff")


def minoan_shaft(t):
    """A Knossos column's red shaft; the turned column takes a 4 px slice per face."""
    t.fill("ea4f36")
    for x in range(0, 16, 4):
        t.vl(x, 0, 31, "f57d4a")
        t.vl(x + 3, 0, 31, "b33831")
    for y in (5, 19, 27):
        t.px(2, y, "b33831"), t.px(9, y + 2, "b33831"), t.px(13, y - 3, "f57d4a")


def minoan_capital(t):
    """Black stone for the cushion capitals and bases: lit top rows, dark underside."""
    t.fill("3e3546")
    t.hl(0, 15, 0, "625565"), t.hl(0, 15, 1, "625565")
    t.rect(0, 12, 15, 15, INK)
    for x in range(0, 16, 5):
        t.px(x, 4, "625565"), t.px(x + 2, 8, INK)


BULL = [
    "......................HH....",
    ".....................HHH.H..",
    "....................RRRR.HH.",
    ".T................RRRRRRR...",
    ".T..RRRRRRRRRRRRRRRRRRREDR..",
    "..TRRRWWWRRRRRRRRRRRRRRRRRR.",
    "...RRWWWWWRRRRRRRWWRRRRRRDRR",
    "...RRRWWWRRRRRRRWWWWRRRRD...",
    "...DRRRRRRRRRRRRRRWWRRRDD...",
    "...DDRRRRRRRRRRRRRRRRRD.....",
    "..LL.DDD..........DDD.LL....",
    ".LL....................LL...",
    "LL......................LL..",
    "L.........................L.",
]
BULLKEY = {"R": "ea4f36", "D": "9e4539", "W": "ffffff", "H": "fdcbb0", "T": "6e2727", "L": "9e4539", "E": INK}


def bull_fresco(t):
    """A leaping bull over the sea, lilies either side, as on the palace walls."""
    t.fill(FRESCO_BLUE[1])
    t.hl(0, 47, 0, "b33831"), t.hl(0, 47, 31, "b33831")
    for y in range(24, 31):                             # the sea: scalloped waves
        for x in range(48):
            t.px(x, y, FRESCO_BLUE[2] if y > 26 else "0b8a8f")
    for x0 in range(0, 48, 8):
        t.hl(x0 + 1, x0 + 5, 25, "8fd3ff"), t.px(x0, 26, "8fd3ff"), t.px(x0 + 6, 26, "8fd3ff")
        t.hl(x0 + 2, x0 + 4, 28, "8ff8e2")
    for x, h in ((4, 12), (43, 10)):                    # lilies on long stems
        t.vl(x, 23 - h, 23, "1ebc73")
        t.px(x - 1, 23 - h - 1, "fbff86"), t.px(x + 1, 23 - h - 1, "fbff86"), t.px(x, 23 - h - 2, "f9c22b")
        t.px(x - 2, 23 - h - 2, "f9c22b"), t.px(x + 2, 23 - h - 2, "f9c22b")
        t.px(x - 1, 23 - h // 2, "1ebc73"), t.px(x - 2, 22 - h // 2, "1ebc73"), t.px(x + 1, 21 - h // 3, "239063")
    t.art(10, 6, BULL, BULLKEY)


HORNS = [
    "...HH......................HH...",
    "..HHH......................HHH..",
    "..HHS......................SHH..",
    "..HHHS....................SHHH..",
    "...HHS....................SHH...",
    "...HHHS..................SHHH...",
    "....HHHS................SHHH....",
    "....HHHHSS............SSHHHH....",
    ".....HHHHHHSSSSSSSSSSHHHHHH.....",
    "......OHHHHHHHHHHHHHHHHHHO......",
    "....RRRRRRRRRRRRRRRRRRRRRRRR....",
    "....LLLLLLLLLLLLLLLLLLLLLLLL....",
    "....RRRRRRRRRRRRRRRRRRRRRRRR....",
    "....RRRRRRRRRRRRRRRRRRRRRRRR....",
    "....DDDDDDDDDDDDDDDDDDDDDDDD....",
]
HORNKEY = {"H": "fdcbb0", "S": "e6904e", "O": "cd683d", "R": "ea4f36", "L": "f57d4a", "D": "b33831"}

LABRYS = [
    "XX.....X.....XX",
    "XXX....X....XXX",
    "XXXX..XXX..XXXX",
    "XXXXXXXXXXXXXXX",
    "XXXX..XXX..XXXX",
    "XXX....X....XXX",
    "XX.....X.....XX",
    ".......X.......",
    ".......X.......",
    ".......X.......",
]


def labrys_lintel(t):
    """The stone over the labyrinth's door: a double axe between maze squares and rosettes."""
    t.fill(SANDSTONE[1])
    t.hl(0, 63, 0, SANDSTONE[0]), t.hl(0, 63, 15, SANDSTONE[3])
    t.vl(0, 0, 15, SANDSTONE[0]), t.vl(63, 0, 15, SANDSTONE[3])
    t.hl(1, 62, 1, SANDSTONE[2])
    for cx in (7.5, 55.5):                              # rosettes of rings
        for x in range(int(cx) - 6, int(cx) + 8):
            for y in range(2, 15):
                d = math.hypot(x - cx, y - 8)
                if 4.5 <= d < 5.5 or 1.5 <= d < 2.5:
                    t.px(x, y, SANDSTONE[3])
                elif 5.5 <= d < 6.3 or 2.5 <= d < 3.2:
                    t.px(x, y, SANDSTONE[0])
    for x0 in (16, 40):                                 # maze squares
        for i, row in enumerate(KEY):
            for j, ch in enumerate(row):
                if ch == "X":
                    t.px(x0 + j, 5 + i, SANDSTONE[3])
    for i, row in enumerate(LABRYS):                    # the double axe, gilded
        for j, ch in enumerate(row):
            if ch == "X":
                t.px(24 + j, 3 + i, "fbff86" if i < 3 else ("cd683d" if j > 8 else "f9c22b"))


def labyrinth_mosaic(t):
    """A round maze in blue tesserae on cream inside a red and gold rim; corners transparent."""
    c = 31.5
    rings = (7, 11, 15, 19, 23, 27)
    for y in range(64):
        for x in range(64):
            d = math.hypot(x - c, y - c)
            if d >= 32:
                continue
            a = math.degrees(math.atan2(y - c, x - c)) % 360
            col = "fdcbb0" if (x + y) % 2 else "ffffff"
            if d >= 30:
                col = "b33831"
            elif d >= 29:
                col = "f9c22b"
            else:
                for k, r in enumerate(rings):
                    gap = 270 if k % 2 == 0 else 90          # each ring opens opposite the last
                    if r - 1 <= d < r + 1 and abs((a - gap + 180) % 360 - 180) > 16:
                        col = "4d65b4" if d < r else "323353"
                    # a short wall across the corridor beside each gap
                    if k > 0 and rings[k - 1] + 1 <= d < r - 1 and abs((a - gap - 24 + 180) % 360 - 180) < 3:
                        col = "4d65b4"
                if d < 3:
                    col = "ea4f36" if d < 2 else "f9c22b"
            t.px(x, y, col)


def aqueduct_pier(t):
    """The aqueduct's lower piers between bays (x 0-8 and 39-47); repeats upward under each arch."""
    for y in range(32):
        r = y // 8
        for x in list(range(9)) + list(range(39, 48)):
            c = TAN[0] if y % 8 == 0 else (TAN[2] if y % 8 == 7 else TAN[1])
            if (x + 8 * (r % 2)) % 16 == 15:
                c = TAN[2]
            t.px(x, y, c)
        t.px(8, y, TAN[3]), t.px(39, y, TAN[3])
    for x, y in ((2, 12), (3, 13), (44, 20), (43, 21), (5, 27)):
        t.px(x, y, "547e64"), t.px(x, y + 1, "374e4a")


def aqueduct_great_arch(t):
    """Two bays as one wide arch over the path through the aqueduct; piers as in aqueduct_pier."""
    opening = arch_opening(47.5, 47, 38, 47)
    solid = {(x, y) for x in range(96) for y in range(48)} - opening
    for (x, y) in solid:
        r = y // 8
        c = TAN[0] if y % 8 == 0 else (TAN[2] if y % 8 == 7 else TAN[1])
        if (x + 8 * (r % 2)) % 16 == 15:
            c = TAN[2]
        t.px(x, y, c)
    ring = (arch_opening(47.5, 47, 43, 47) - opening) & solid
    for (x, y) in ring:
        seg = int(math.degrees(math.atan2(47 - y, x - 47.5)) // 9)
        d = math.hypot(x - 47.5, y - 47)
        t.px(x, y, ("e6904e" if d < 41 else "cd683d") if seg % 2 else ("cd683d" if d < 41 else "9e4539"))
    for (x, y) in solid:
        if any(n in opening for n in ((x + 1, y), (x - 1, y), (x, y + 1))):
            t.px(x, y, TAN[3])
    t.rect(0, 0, 95, 1, TAN[0]), t.hl(0, 95, 2, TAN[1]), t.hl(0, 95, 3, TAN[3])
    t.rect(45, 3, 50, 8, TAN[0]), t.vl(50, 3, 8, TAN[2]), t.hl(45, 50, 8, TAN[3])     # keystone
    for x, y in ((4, 20), (5, 21), (90, 30), (91, 29), (12, 40)):
        t.px(x, y, "547e64"), t.px(x, y + 1, "374e4a")


def minoan_window(t):
    """A small square window: red frame, dark inside."""
    t.rect(2, 2, 13, 13, "b33831")
    t.rect(3, 3, 12, 12, "ea4f36")
    t.rect(5, 5, 10, 11, INK)
    t.hl(5, 10, 5, "45293f")


def dry_tuft(t):
    """A tuft of dry grass seen from the side; transparent round the blades."""
    blades = ((3, 9, -1), (5, 12, 0), (7, 14, 1), (8, 11, -1), (10, 13, 1), (12, 9, 1), (6, 8, -1))
    for x, h, lean in blades:
        for k in range(h):
            xx = x + (lean * k) // 5
            t.px(xx, 15 - k, "cddf6c" if k > h - 3 else ("a2a947" if k > 2 else "676633"))
    t.hl(2, 13, 15, "676633")


def gather_glow(t):
    """The party ring's line: a bright core between teal edges, drawn emissive."""
    t.rect(0, 0, 15, 15, "30e1b9")
    t.rect(0, 4, 15, 11, "8ff8e2")
    t.rect(0, 6, 15, 9, "ffffff")


# --------------------------------------------------------------------------
# The combat arena: its crowd and the medallion in the middle of its sand

# Spectators: shirt, its shade, skin, hair. Each is an 8x16 cell, seated with arms down on the
# top row of the region and cheering with arms up on the bottom row, 16 px below.
FANS = [("ea4f36", "b33831", "fdcbb0", "45293f"), ("0eaf9b", "0b5e65", "e6904e", "2e222f"),
        ("4d65b4", "323353", "cd683d", "45293f"), ("f9c22b", "cd683d", "fdcbb0", "9e4539"),
        ("6b3e75", "45293f", "9e4539", "2e222f"), ("c7dcd0", "9babb2", "e6904e", "694f62"),
        ("f57d4a", "9e4539", "cd683d", "2e222f"), ("1ebc73", "239063", "fdcbb0", "f9c22b"),
        ("ab947a", "694f62", "9e4539", "45293f"), ("4d9be6", "4d65b4", "fdcbb0", "6e2727"),
        ("c32454", "831c5d", "e6904e", "45293f"), ("fbff86", "f9c22b", "cd683d", "2e222f")]
FAN_SEATED = [
    "........",
    "........",
    "........",
    "........",
    "..HHHH..",
    ".HHHHHH.",
    ".HKKKKH.",
    "..KKKK..",
    "...KK...",
    ".CCCCCC.",
    "CCCCCCCC",
    "CCCCCCCC",
    "KCCCCCCK",
    ".DCCCCD.",
    ".DDDDDD.",
    ".DDDDDD.",
]
FAN_CHEER = [
    "K......K",
    "C......C",
    "C.HHHH.C",
    "CHHHHHHC",
    "CHKKKKHC",
    "CCKKKKCC",
    ".CCKKCC.",
    ".CCCCCC.",
    "..CCCC..",
    ".CCCCCC.",
    ".CCCCCC.",
    ".CCCCCC.",
    ".CCCCCC.",
    ".DCCCCD.",
    ".DDDDDD.",
    ".DDDDDD.",
]


# The arena's own pieces: its banners and drape (cloth), Ionic columns, iron portcullis, tunnel
# dark, voussoirs, bronze rings, balcony railing, weathered ashlar and worn sand. Marble and gold
# as on the lobby colosseum, with the banners' red and teal.
BANNER_TONES = {"red": ("ea4f36", "b33831", "6e2727"), "teal": ("30e1b9", "0eaf9b", "0b5e65")}


def arena_banner(t, colour):
    """A 16x32 banner on a gold rod: gold trim down both edges, a laurel wreath, a gold fringe."""
    light, mid, dark = BANNER_TONES[colour]
    t.hl(0, 15, 0, "f9c22b"), t.px(0, 0, "cd683d"), t.px(15, 0, "cd683d")
    t.hl(1, 14, 1, "9e4539")
    for y in range(2, 26):
        for x in range(1, 15):
            t.px(x, y, light if x in (2, 3) else (dark if x in (12, 13) else mid))
        t.px(1, y, "f9c22b"), t.px(14, y, "f9c22b")
    for x in range(1, 15):                              # the hem, then the fringe hanging from it
        t.px(x, 26, "f9c22b")
        for y in range(27, 27 + (3 + (x % 2) * 2)):
            t.px(x, y, "f9c22b" if x % 2 else "cd683d")
    for y in range(8, 20):                              # the wreath: two leafy arcs open at the top
        for x in range(2, 14):
            d = math.hypot(x - 7.5, y - 13.5)
            if 3.6 <= d < 5.2 and not (y < 10 and 5 <= x <= 10):
                t.px(x, y, "fbff86" if (x + y) % 3 == 0 else "f9c22b")
    t.px(7, 18, "f9c22b"), t.px(8, 18, "f9c22b"), t.px(7, 13, "f9c22b"), t.px(8, 13, "fbff86")


def arena_drape(t):
    """The red cloth swagged across the tribune over the gate: its middle sags, its ends hang
    long, a gold fringe along its edge and a laurel wreath in the middle."""
    light, mid, dark = BANNER_TONES["red"]
    for x in range(64):
        sag = 16 + round(7 * math.sin(math.pi * x / 63))
        if x < 7 or x > 56:
            sag = 26
        for y in range(sag):
            fold = (x + round(3 * math.sin(y / 5.0))) % 9
            t.px(x, y, light if fold < 2 else (dark if fold > 6 else mid))
        t.px(x, sag, "f9c22b")
        for y in range(sag + 1, min(32, sag + 3 + x % 2 * 2)):
            t.px(x, y, "f9c22b" if x % 2 else "cd683d")
    t.hl(0, 63, 0, "f9c22b"), t.hl(0, 63, 1, "9e4539")
    for y in range(5, 20):
        for x in range(24, 40):
            d = math.hypot(x - 31.5, y - 12)
            if 4.2 <= d < 6.0 and not (y < 8 and 28 <= x <= 35):
                t.px(x, y, "fbff86" if (x + y) % 3 == 0 else "f9c22b")


def ionic_capital(t):
    """A 32x16 Ionic capital seen from the front: abacus, egg-and-dart band, two volutes."""
    t.rect(2, 0, 29, 2, MARBLE[1]), t.hl(2, 29, 0, MARBLE[0]), t.hl(2, 29, 2, MARBLE[2])
    t.rect(6, 3, 25, 9, MARBLE[1])
    for x in range(7, 25, 3):                           # egg-and-dart
        t.px(x, 6, MARBLE[3]), t.px(x + 1, 5, MARBLE[0])
    t.hl(6, 25, 9, MARBLE[2])
    for cx in (5.5, 25.5):
        for y in range(2, 15):
            for x in range(0, 32):
                d = math.hypot(x - cx, y - 8)
                a = math.atan2(y - 8, x - cx)
                if d < 5.6:
                    spiral = (d + a * 0.9) % 2.6 < 1.0
                    t.px(x, y, MARBLE[3] if spiral else (MARBLE[0] if y < 7 else MARBLE[1]))
        t.px(int(cx), 8, "f9c22b")
    t.rect(10, 10, 21, 12, MARBLE[1]), t.hl(10, 21, 12, MARBLE[3])


def arena_shaft(t):
    """Fluted marble shaft; the turned column takes a 4 px slice per face."""
    for x in range(16):
        c = (MARBLE[0], MARBLE[1], MARBLE[1], MARBLE[2])[x % 4]
        t.vl(x, 0, 31, c)
    for y in (6, 21):
        t.px(5, y, MARBLE[3]), t.px(13, y + 4, MARBLE[3])


def arena_portcullis(t):
    """Iron grid: bars every 8 px across, crossbars every 16 down, rust at the rivets; open
    between (the tunnel's dark shows through). Repeats both ways."""
    for x0 in range(0, 32, 8):
        t.vl(x0, 0, 31, "625565"), t.vl(x0 + 1, 0, 31, "3e3546")
    for y0 in (6, 22):
        t.hl(0, 31, y0, "625565"), t.hl(0, 31, y0 + 1, "3e3546")
        for x0 in range(0, 32, 8):
            t.px(x0, y0, "cd683d"), t.px(x0 + 1, y0 + 1, "9e4539")


def portcullis_spikes(t):
    """The grid's foot: each bar ends in an iron spike."""
    for x0 in range(0, 32, 8):
        for y in range(12):
            t.px(x0, y, "625565"), t.px(x0 + 1, y, "3e3546")
        t.px(x0, 12, "7f708a"), t.px(x0 + 1, 12, "625565"), t.px(x0, 13, "7f708a")
    t.hl(0, 31, 3, "625565"), t.hl(0, 31, 4, "3e3546")


def arena_tunnel(t):
    """The dark inside a tunnel or arcade: darker toward the floor."""
    for y in range(16):
        t.hl(0, 15, y, "3e3546" if y < 6 else ("323353" if y < 11 else INK))
    t.px(4, 3, "45293f"), t.px(11, 8, "45293f")


def arena_voussoir(t):
    """Marble wedge-stone: lit face, joint along two edges."""
    t.rect(0, 0, 15, 15, MARBLE[1])
    t.hl(0, 15, 0, MARBLE[0]), t.vl(0, 0, 15, MARBLE[0])
    t.hl(0, 15, 15, MARBLE[3]), t.vl(15, 0, 15, MARBLE[3])
    t.px(6, 5, MARBLE[2]), t.px(10, 11, MARBLE[2])


def bronze_ring(t):
    """A bronze ring hanging from a boss on the wall."""
    t.rect(6, 0, 9, 2, "cd683d"), t.hl(6, 9, 0, "f9c22b")
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7.5, y - 8.5)
            if 4.0 <= d < 6.0:
                t.px(x, y, "f9c22b" if y < 8 else ("cd683d" if x < 8 else "9e4539"))


def arena_railing(t):
    """A bronze balcony rail: top and bottom rails, thin balusters; open between."""
    t.hl(0, 31, 0, "f9c22b"), t.hl(0, 31, 1, "cd683d")
    t.hl(0, 31, 14, "cd683d"), t.hl(0, 31, 15, "9e4539")
    for x in range(3, 32, 8):
        t.vl(x, 2, 13, "cd683d")
        t.px(x, 7, "f9c22b"), t.px(x - 1, 7, "9e4539"), t.px(x + 1, 7, "9e4539")


def arena_ashlar(t, seed):
    """Weathered marble blocks for the arena's walls: chipped, stained, cracked here and there."""
    blocks(t, 16, 8, (MARBLE[0], MARBLE[1], MARBLE[3], MARBLE[2]), seed, chips=0.4)
    rnd = random.Random(seed + 1)
    for _ in range(26):
        t.px(rnd.randint(0, 31), rnd.randint(0, 31), rnd.choice((MARBLE[0], MARBLE[2], "b2ba90")))
    for _ in range(2):
        x, y = rnd.randint(0, 31), rnd.randint(0, 31)
        for k in range(5):
            t.px(x + k // 2, y + k, MARBLE[3])
    for _ in range(3):
        x, y = rnd.randint(0, 31), rnd.randint(28, 31)
        t.px(x, y, "547e64"), t.px(x + 1, y, "374e4a")


def arena_sand_worn(t, seed):
    """Trampled, darker sand for patches across the arena floor."""
    rnd = random.Random(seed)
    t.fill("e6904e")
    for _ in range(60):
        x, y = rnd.randint(0, 31), rnd.randint(0, 31)
        t.px(x, y, "fbb954"), t.px(x + 1, y, "fbb954")
    for _ in range(24):
        t.px(rnd.randint(0, 31), rnd.randint(0, 31), "cd683d")
    for _ in range(5):
        x, y = rnd.randint(0, 31), rnd.randint(0, 31)
        for k in range(5):
            t.px(x + k, y + (k // 3), "cd683d")


def arena_crowd(t):
    for i, (shirt, shade, skin, hair) in enumerate(FANS):
        key = {"C": shirt, "D": shade, "K": skin, "H": hair}
        t.art(8 * i, 0, FAN_SEATED, key)
        t.art(8 * i, 16, FAN_CHEER, key)


# --------------------------------------------------------------------------
# Clean ground, after the overworld's paths: flat fills with few marks, a handful of variants for
# variety, and corner-blended edge tiles where two grounds meet (a wavy boundary, a light rim on
# the higher ground and a shadow on the lower).

# Each ground's fill, light rim and dark shadow.
GROUND = {"lawn": ("547e64", "92a984", "374e4a"), "dry": ("a2a947", "cddf6c", "676633"),
          "barren": ("ab947a", "b2ba90", "966c6c"), "dirt": ("cd683d", "e6904e", "9e4539"),
          "stone": ("c7dcd0", "ffffff", "9babb2")}
# Which ground's edge lies over which: the later in the list overlaps the earlier.
GROUND_ORDER = ("dirt", "barren", "dry", "stone", "lawn")
# The base tile each ground's edge tiles are filled from.
GROUND_BASE = {"lawn": "lawn_a", "dry": "dry_grass", "barren": "barren_ground", "dirt": "dirt_path", "stone": "flag_a"}
# The pairs that meet somewhere in the lobby (lower, upper): each has an edge tile set.
GROUND_PAIRS = (("dirt", "lawn"), ("dirt", "dry"), ("dirt", "barren"), ("barren", "dry"), ("barren", "lawn"),
                ("dry", "lawn"), ("stone", "lawn"), ("dirt", "stone"))


def _marks(t, rnd, n, colours, size=1):
    for _ in range(n):
        x, y = rnd.randint(0, 31), rnd.randint(0, 31)
        c = rnd.choice(colours)
        t.px(x, y, c)
        if size > 1:
            t.px(x + 1, y, c)


def lawn(t, seed, extra=None):
    """Flat lawn: a few blades lighter and darker, and (variants) a tuft or a few flowers."""
    fill, light, dark = GROUND["lawn"]
    rnd = random.Random(seed)
    t.fill(fill)
    for _ in range(5):
        x, y = rnd.randint(0, 31), rnd.randint(0, 31)
        t.px(x, y, light), t.px(x + 1, y - 1, light)
    for _ in range(4):
        x, y = rnd.randint(0, 31), rnd.randint(0, 31)
        t.px(x, y, dark), t.px(x + 1, y, dark)
    if extra == "tuft":
        x, y = 11, 18
        for dx, dy, c in ((0, 0, dark), (1, 0, dark), (2, 0, dark), (3, 0, dark), (4, 0, dark), (1, -1, light),
                          (2, -2, light), (3, -1, light), (0, -1, fill), (4, -1, light), (2, -1, dark)):
            t.px(x + dx, y + dy, c)
    elif extra == "flowers":
        for x, y in ((6, 9), (21, 14), (13, 25)):
            t.px(x, y, "fbff86"), t.px(x - 1, y, "ffffff"), t.px(x + 1, y, "ffffff"), t.px(x, y - 1, "ffffff"),
            t.px(x, y + 1, dark)


def dry_ground(t, seed, extra=None):
    fill, light, dark = GROUND["dry"]
    rnd = random.Random(seed)
    t.fill(fill)
    for _ in range(6):
        x, y = rnd.randint(0, 31), rnd.randint(0, 31)
        t.px(x, y, light), t.px(x + 1, y - 1, light)
    _marks(t, rnd, 4, (dark,), size=2)
    if extra == "bare":
        for dx in range(-3, 4):
            for dy in range(-1, 2):
                if abs(dx) + abs(dy) * 2 < 4:
                    t.px(16 + dx, 16 + dy, GROUND["barren"][0])
        t.px(13, 16, GROUND["barren"][2]), t.px(19, 16, GROUND["barren"][1])


def barren(t, seed, extra=None):
    fill, light, dark = GROUND["barren"]
    rnd = random.Random(seed)
    t.fill(fill)
    _marks(t, rnd, 7, (dark,))
    _marks(t, rnd, 4, (light,))
    x, y = rnd.randint(4, 24), rnd.randint(4, 24)
    for k in range(5):                                  # one short crack
        t.px(x + k, y + (k // 2), "694f62")
    if extra == "stones":
        for x, y in ((8, 22), (23, 9)):
            t.px(x, y, "9babb2"), t.px(x + 1, y, "7f708a"), t.px(x, y + 1, dark), t.px(x + 1, y + 1, dark)


def dirt(t, seed, extra=None):
    fill, light, dark = GROUND["dirt"]
    rnd = random.Random(seed)
    t.fill(fill)
    for _ in range(7):
        x, y = rnd.randint(0, 31), rnd.randint(0, 31)
        t.px(x, y, light), t.px(x + 1, y, light)
    _marks(t, rnd, 5, (dark,))
    for _ in range(2 if extra is None else 4):          # pebbles
        x, y = rnd.randint(0, 30), rnd.randint(0, 30)
        t.px(x, y, "9babb2"), t.px(x + 1, y, "7f708a"), t.px(x, y + 1, dark)


def flagstones(t, rows, extra=None):
    """Large marble slabs: each row is a list of slab widths (summing to 32), 16 px tall; a joint
    along each slab's top and left, a lit row inside, a shade row at the foot."""
    face, light, joint = GROUND["stone"]
    t.fill(face)
    for r, widths in enumerate(rows):
        y0, x0 = 16 * r, 0
        for w in widths:
            t.hl(x0, x0 + w - 1, y0, joint), t.vl(x0, y0, y0 + 15, joint)
            t.hl(x0 + 1, x0 + w - 1, y0 + 1, light)
            t.vl(x0 + 1, y0 + 1, y0 + 15, light)
            t.hl(x0 + 1, x0 + w - 1, y0 + 15, "9babb2" if w > 14 else face)
            x0 += w
    if extra == "crack":
        for k in range(6):
            t.px(20 + k // 2, 4 + k, "7f708a")
        t.px(3, 30, "547e64"), t.px(4, 30, "374e4a"), t.px(3, 29, "547e64")
    elif extra == "tuft":
        x, y = 12, 16
        t.px(x, y, "374e4a"), t.px(x + 1, y, "547e64"), t.px(x - 1, y, "547e64"), t.px(x, y - 1, "92a984"),
        t.px(x + 2, y - 1, "92a984")


def ground_edges(t, lower, upper):
    """Sixteen 16x16 tiles, one for each corner pattern: tile m's corners hold the upper ground
    where bit 1 (top-left), 2 (top-right), 4 (bottom-left), 8 (bottom-right) is set. The boundary
    follows a wavy contour through the corners' blend, the same along every shared tile edge, so
    tiles join seamlessly; the upper ground gets a light rim, the lower a shadow."""
    lo_fill, lo_light, lo_dark = GROUND[lower]
    up_fill, up_light, up_dark = GROUND[upper]
    lo_base, up_base = REGION_PIXELS[GROUND_BASE[lower]], REGION_PIXELS[GROUND_BASE[upper]]

    def upper_at(m, x, y):
        u, v = (x + 0.5) / 16.0, (y + 0.5) / 16.0
        tl, tr, bl, br = (m >> 0) & 1, (m >> 1) & 1, (m >> 2) & 1, (m >> 3) & 1
        f = (tl * (1 - u) + tr * u) * (1 - v) + (bl * (1 - u) + br * u) * v
        wobble = 0.09 * math.sin(2 * math.pi * x / 16 + 0.7) + 0.09 * math.sin(2 * math.pi * y / 16 + 1.9)
        return f + wobble > 0.5

    for m in range(16):
        for y in range(16):
            for x in range(16):
                up = upper_at(m, x, y)
                c = (up_base if up else lo_base).get((x, y))
                near = [upper_at(m, x + dx, y + dy) != up for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
                if any(near):
                    c = up_light if up else lo_dark
                t.px(16 * m + x, y, c)


FIRE_FRAMES = 8


def flame_frames(t):
    """Eight 16x32 frames of a fire for the braziers and sconces, after a campfire: three tongues
    swaying out of step round a bright core, a red rim, embers below and sparks rising. Played by
    Environment/FlameFlipbook, upright, turning only about its own axis."""
    for f in range(FIRE_FRAMES):
        x0 = 16 * f
        ph = 2 * math.pi * f / FIRE_FRAMES
        # (centre at the foot, height, half width at the foot, sway phase) of each tongue
        tongues = [(7.5, 17 + round(1.5 * math.sin(ph)), 4.8, ph),
                   (5.0, 11 + round(2 * math.sin(ph + 2.1)), 3.0, ph + 2.1),
                   (10.0, 12 + round(2 * math.sin(ph + 4.2)), 3.0, ph + 4.2)]
        for y in range(32):
            h = 31 - y
            best = None
            for k, (cx0, top, w0, tp) in enumerate(tongues):
                if h > top:
                    continue
                tt = h / top
                width = w0 * (1 - tt ** 1.6)
                cx = cx0 + 1.4 * math.sin(tp + tt * 3.0) * tt
                for x in range(16):
                    d = abs(x + 0.5 - cx)
                    if d <= width:
                        r = d / max(width, 0.6)
                        heat = (1 - tt) * (1 - r) * (1.0 if k == 0 else 0.6)
                        if best is None or best.get(x, -1) < heat:
                            best = best or {}
                            best[x] = heat
            for x, heat in (best or {}).items():
                c = "fbff86" if heat > 0.55 else ("f9c22b" if heat > 0.3 else ("f79617" if heat > 0.1 else "ea4f36"))
                t.px(x0 + x, y, c)
        t.hl(x0 + 3, x0 + 12, 31, "b33831")                      # the embers it burns on
        t.px(x0 + 5, 30, "ea4f36"), t.px(x0 + 10, 30, "ea4f36")
        for k in range(3):                                         # sparks drifting up
            sy = 12 - (f * 2 + k * 5) % 11
            sx = 7 + ((f + 2 * k) % 5) - 2 + (k - 1)
            t.px(x0 + sx, sy, ("fbff86", "f9c22b", "f79617")[k])


def aqueduct_soffit(t, moss):
    """The aqueduct's stone seen through an arch: courses of blocks; with moss in patches and
    drips, for up in the crowns where the damp stays."""
    for y in range(16):
        r = y // 8
        for x in range(16):
            c = TAN[0] if y % 8 == 0 else (TAN[2] if y % 8 == 7 else TAN[1])
            if (x + 8 * r) % 16 == 15:
                c = TAN[2]
            t.px(x, y, c)
    t.px(4, 3, TAN[2]), t.px(11, 12, TAN[2])
    if moss:
        for cx, cy, rr in ((4, 4, 3.2), (12, 11, 2.6), (13, 2, 1.8)):
            for y in range(16):
                for x in range(16):
                    d = math.hypot(x - cx, y - cy)
                    if d < rr:
                        t.px(x, y, LEAF[1] if d < rr * 0.45 else (LEAF[2] if (x + y) % 3 else LEAF[3]))
        for x, l in ((3, 4), (6, 2), (12, 3)):                      # drips
            t.vl(x, 7, 7 + l, LEAF[2])


def build():
    row = 0
    ground = [
        ("cobble_a", lambda t: cobbles(t, (8, 8, 8, 8), 11)),
        ("cobble_b", lambda t: cobbles(t, (11, 10, 11), 23)),
        ("cobble_mossy", lambda t: cobbles(t, (8, 8, 8, 8), 37, moss=True)),
        ("marble_paving", lambda t: marble_paving(t, 3)),
        ("marble_paving_cracked", lambda t: marble_paving(t, 8, cracked=True)),
        ("mosaic_floor", mosaic),
        ("dock_planks", lambda t: planks(t, 5)),
        ("dock_planks_worn", lambda t: planks(t, 19, worn=True)),
        ("arena_sand", lambda t: sand(t, 4)),
        ("grass", lambda t: grass(t, 6)),
        ("quay_wall", lambda t: quay(t, 2)),
        ("roman_brick", lambda t: bricks(t, 7)),
        ("marble_wall", lambda t: blocks(t, 16, 8, (MARBLE[0], MARBLE[1], MARBLE[2], MARBLE[3]), 12)),
        ("marble_wall_ivy", lambda t: (blocks(t, 16, 8, (MARBLE[0], MARBLE[1], MARBLE[2], MARBLE[3]), 31),
                                       ivy(t, 4, (4, 31)), ivy(t, 9, (22, 31)))),
        ("travertine_wall", lambda t: travertine(t, 15)),
        ("roof_tiles", roof_tiles),
    ]
    for i, (name, fn) in enumerate(ground):
        fn(Tile(name, i * 32, row, 32, 32, wrap=True, note="seamless"))

    y = 32
    siding(Tile("station_siding", 0, y, 32, 32, wrap=True, note="seamless"), 3)
    seats(Tile("arena_seats", 32, y, 32, 32, wrap=True, note="seamless; one step per 8 px"))
    strips = [
        (64, "curb", curb, "road_gutter", gutter),
        (96, "dock_fascia", dock_fascia, "rope_rail", rope_rail),
        (128, "marble_steps", lambda t: steps(t, (MARBLE[0], MARBLE[1], MARBLE[2], MARBLE[3])),
         "travertine_steps", lambda t: steps(t, TAN)),
        (160, "greek_key_frieze", greek_key, "dentil_cornice", dentils),
        (192, "architrave", architrave, "laurel_frieze", laurel),
        (224, "awning_stripes", awning, "awning_scallop", lambda t: awning(t, scallop=True)),
    ]
    for x, n1, f1, n2, f2 in strips:
        f1(Tile(n1, x, y, 32, 16, wrap=True, note="repeats sideways"))
        f2(Tile(n2, x, y + 16, 32, 16, wrap=True, note="repeats sideways"))
    Tile("column_capital", 256, y, 32, 16).art(0, 0, CAPITAL, MKEY)
    Tile("column_base", 256, y + 16, 32, 16).art(0, 0, BASE, MKEY)
    shaft(Tile("column_shaft", 288, y, 16, 32, wrap=True, note="repeats upward"))
    shaft(Tile("column_shaft_cracked", 304, y, 16, 32), cracked=True)
    dock_post(Tile("dock_post", 320, y, 16, 32))
    post_top(Tile("dock_post_top", 336, y, 16, 16))
    Tile("mooring_bollard", 336, y + 16, 16, 16).art(0, 0, BOLLARD, IRON)
    life_ring(Tile("life_ring", 352, y, 16, 16))
    Tile("anchor", 352, y + 16, 16, 16).art(0, 0, ANCHOR, IRON)
    rope_coil(Tile("rope_coil", 368, y, 16, 16))
    clock(Tile("station_clock", 368, y + 16, 16, 16))
    Tile("lion_head", 384, y, 16, 16).art(0, 0, LION, GOLDKEY)
    # no flame: fire is added in Unity with lights and animated billboards
    Tile("torch_sconce", 384, y + 16, 16, 16, note="side view; the wall is on the right").art(0, 0, SCONCE, FIRE)
    crate_top(Tile("crate_top", 400, y, 16, 16))
    Tile("sacks", 400, y + 16, 16, 16).art(0, 0, SACKS, BURLAP)
    crate_side(Tile("crate_side", 416, y, 32, 32))
    barrel(Tile("barrel", 448, y, 16, 32))
    amphora(Tile("amphora", 464, y, 16, 32))
    bench(Tile("marble_bench", 480, y, 32, 16))
    arrow_sign(Tile("arena_sign", 480, y + 16, 32, 16))

    y = 64
    gateway(Tile("gateway_frame", 0, y, 96, 112, note="64x88 arched opening is transparent"))
    golden_gate(Tile("golden_gate", 96, y, 64, 96, note="fits the gateway; split at x=32 into two leaves"))
    gold_trim(Tile("gold_trim", 96, y + 96, 64, 16, wrap=True, note="repeats sideways"))
    arcade(Tile("colosseum_arch", 160, y, 48, 48, note="bays repeat sideways"), "open")
    arcade(Tile("colosseum_arch_portcullis", 208, y, 48, 48, note="bays repeat sideways"), "portcullis")
    arcade(Tile("colosseum_arch_statue", 160, y + 48, 48, 48, note="second tier"), "statue")
    upper_tier(Tile("colosseum_upper_tier", 208, y + 48, 48, 48, note="top tier with bronze shield"))
    attic(Tile("colosseum_attic", 160, y + 96, 96, 16, wrap=True, note="repeats sideways"))
    pediment(Tile("temple_pediment", 256, y, 96, 32, note="triangle; corners transparent"))
    bronze_door(Tile("bronze_door", 256, y + 32, 32, 48))
    plinth(Tile("statue_plinth", 288, y + 32, 32, 32))
    plaque(Tile("inscription_plaque", 288, y + 64, 32, 16))
    medallion(Tile("mosaic_medallion", 320, y + 32, 32, 32))
    hanging_ivy(Tile("hanging_ivy", 320, y + 64, 32, 16, note="transparent; hang from ledges"), 21)
    ferry(Tile("ferry_hull", 256, y + 80, 96, 32, note="transparent around the hull"))
    statue(Tile("statue_orator", 352, y, 32, 64), "orator")
    statue(Tile("statue_champion", 384, y, 32, 64), "champion")
    cypress_foliage(Tile("cypress_foliage", 416, y, 32, 32, wrap=True, note="seamless; the 3D cypress"), 14)
    cypress_bark(Tile("cypress_bark", 416, y + 32, 16, 16, wrap=True, note="seamless; tree trunks"), 9)
    banner(Tile("banner_red", 448, y, 16, 48), RED, "wreath")
    banner(Tile("banner_teal", 464, y, 16, 48), TEAL, "link")
    lamp_post(Tile("dock_lamp", 480, y, 16, 48))
    brazier(Tile("brazier", 496, y, 16, 32))
    docks_sign(Tile("docks_sign", 352, y + 64, 96, 32))
    arrivals_board(Tile("arrivals_board", 448, y + 64, 48, 32))

    y = 176
    ticket_window(Tile("ticket_window", 0, y, 32, 32))
    station_door(Tile("station_door", 32, y, 32, 32))
    station_window(Tile("station_window", 64, y, 32, 32))
    bunting(Tile("bunting", 96, y, 64, 16, note="transparent; repeats sideways"))
    fountain(Tile("fountain_rim", 160, y, 32, 16, wrap=True, note="repeats sideways"))
    water(Tile("fountain_water", 192, y, 16, 16, wrap=True, note="seamless"), 5)
    foam(Tile("fountain_foam", 208, y, 16, 16))
    gangplank(Tile("gangplank", 96, y + 16, 32, 16, wrap=True, note="repeats sideways"))
    chain(Tile("mooring_chain", 128, y + 16, 32, 16, note="transparent; repeats sideways"))
    harbor_water(Tile("harbor_water", 224, y, 32, 32, wrap=True, note="seamless"))
    stucco(Tile("stucco_wall_dado", 256, y, 32, 32, wrap=True, note="repeats sideways; red band at the foot"), 5, dado=True)
    stucco(Tile("stucco_wall", 288, y, 32, 32, wrap=True, note="seamless"), 17)
    arched_window(Tile("house_window", 320, y, 32, 32, wrap=True, note="lines up with stucco_wall_dado"))
    house_door(Tile("house_door", 352, y, 32, 32, wrap=True, note="lines up with stucco_wall_dado"))
    shop_counter(Tile("shop_counter", 384, y, 32, 32, wrap=True, note="repeats sideways"))
    pier_brace(Tile("pier_brace", 416, y, 32, 32, note="transparent; under the dock deck"))
    column_stump(Tile("column_stump", 448, y, 16, 32))
    olive_pot(Tile("olive_pot", 464, y, 16, 32))

    y = 208
    station_gable(Tile("station_gable", 0, y, 96, 48, note="triangle; corners transparent"))
    aqueduct(Tile("aqueduct_arch", 96, y, 48, 48, note="transparent arch; bays repeat sideways"))
    harbor_crane(Tile("harbor_crane", 144, y, 48, 48))
    sailboat(Tile("sailboat", 192, y, 48, 48))
    olive_tree(Tile("olive_tree", 240, y, 48, 48))
    tournament_board(Tile("tournament_board", 288, y, 48, 48))
    fountain_spout(Tile("fountain_spout", 336, y, 32, 48))
    market_stall(Tile("market_stall", 368, y, 48, 48))
    pennant_pole(Tile("pennant_pole", 416, y, 16, 48))
    signpost(Tile("signpost", 432, y, 16, 48))

    y = 256
    for i, colour in enumerate(("red", "purple", "green")):
        canopy(Tile("canopy_" + colour, 32 * i, y, 32, 32, wrap=True, note="seamless; bazaar stall roof"), colour)
        valance(Tile("valance_" + colour, 96 + 32 * (i % 2), y + 16 * (i // 2), 32, 16, wrap=True,
                     note="transparent below; repeats sideways"), colour)
    stall_counter(Tile("stall_counter", 128, y + 16, 32, 16, wrap=True, note="repeats sideways"))
    rug(Tile("bazaar_rug_a", 160, y, 32, 48, note="fringe is transparent between threads"), "a")
    rug(Tile("bazaar_rug_b", 192, y, 32, 48, note="fringe is transparent between threads"), "b")
    for i, colour in enumerate(("red", "yellow", "green")):
        spice_bowl(Tile("spice_" + colour, 224 + 16 * (i % 2), y + 16 * (i // 2), 16, 16, note="turned"), colour)
    fruit_basket(Tile("fruit_basket", 240, y + 16, 16, 16, note="turned"))
    balustrade(Tile("balustrade", 224, y + 32, 32, 16, wrap=True, note="see-through between balusters"))
    temple_door(Tile("temple_door", 256, y, 64, 96, note="acropolis temple doors; split at x=32 into two leaves"))
    triglyphs(Tile("triglyph_frieze", 320, y, 32, 16, wrap=True, note="repeats sideways, every 16 px"))
    parthenon_pediment(Tile("parthenon_pediment", 0, y + 96, PEDIMENT_W, 64, note="triangle; corners transparent"))

    # harbour craft
    y = 288
    galley_sail(Tile("galley_sail", 320, y, 48, 48, note="square sail, hung from its yard"))
    galley_hull(Tile("galley_hull", 368, y, 32, 16, wrap=True, note="galley side, rail to keel; repeats sideways"))
    galley_hull(Tile("galley_hull_mosaic", 368, y + 16, 32, 16, note="galley side with a mosaic panel"), mosaic=True)
    galley_post(Tile("galley_stern", 400, y, 16, 32, note="side view; the eagle looks forward (+x)"), stern=True)
    galley_post(Tile("galley_prow", 416, y, 16, 32, note="side view; the horn curls back"), stern=False)
    crane_wheel(Tile("crane_wheel", 432, y, 16, 16, note="winch wheel face"))
    crane_sheave(Tile("crane_sheave", 448, y, 16, 16, note="jib pulley face, 9 px"))
    crane_hook(Tile("crane_hook", 464, y, 16, 16, note="cargo hook"))
    y = 352
    ferry_hull_band(Tile("ferry_hull_band", 320, y, 32, 32, wrap=True, note="ferry side, rail to keel; repeats sideways"))
    ferry_cabin(Tile("ferry_cabin", 352, y, 32, 32, wrap=True, note="ferry cabin wall; repeats sideways"))
    ferry_funnel(Tile("ferry_funnel", 384, y, 16, 32, note="funnel casing, wraps round"))
    ferry_rail(Tile("ferry_rail", 400, y, 32, 16, wrap=True, note="deck rail; see-through"))
    cargo_tarp(Tile("cargo_tarp", 432, y, 32, 16, wrap=True, note="lashed canvas; repeats both ways"))

    # the west: the valley's ground and cliffs, the aqueduct's piers, and the Minoan labyrinth
    y = 416
    dirt_path(Tile("dirt_path", 0, y, 32, 32, wrap=True, note="seamless; the path to the labyrinth"), 13)
    barren_ground(Tile("barren_ground", 32, y, 32, 32, wrap=True, note="seamless; the barren valley"), 29)
    dry_grass(Tile("dry_grass", 64, y, 32, 32, wrap=True, note="seamless; between lawn and barren ground"), 41)
    cliff_rock(Tile("cliff_rock", 96, y, 32, 32, wrap=True, note="seamless; terrace faces"), 17)
    sandstone_wall(Tile("sandstone_wall", 128, y, 32, 32, wrap=True, note="seamless; Minoan walls"), 23)
    sandstone_paving(Tile("sandstone_paving", 160, y, 32, 32, wrap=True, note="seamless; the labyrinth's forecourt"), 5)
    steps(Tile("sandstone_steps", 192, y, 32, 16, wrap=True, note="repeats sideways"), SANDSTONE)
    minoan_frieze(Tile("minoan_frieze", 192, y + 16, 32, 16, wrap=True, note="repeats sideways"))
    minoan_shaft(Tile("minoan_shaft", 224, y, 16, 32, wrap=True, note="Knossos column; repeats upward"))
    minoan_capital(Tile("minoan_capital", 240, y, 16, 16, note="black capitals and bases"))
    dry_tuft(Tile("dry_tuft", 240, y + 16, 16, 16, note="transparent; a solid prop"))
    bull_fresco(Tile("bull_fresco", 256, y, 48, 32))
    Tile("horns_of_consecration", 304, y, 32, 16, note="transparent; a solid prop").art(0, 0, HORNS, HORNKEY)
    gather_glow(Tile("gather_glow", 304, y + 16, 16, 16, note="party ring line; drawn emissive"))
    minoan_window(Tile("minoan_window", 320, y + 16, 16, 16))
    labrys_lintel(Tile("labrys_lintel", 336, y, 64, 16))
    labyrinth_mosaic(Tile("labyrinth_mosaic", 400, y, 64, 64, note="round; corners transparent"))
    aqueduct_pier(Tile("aqueduct_pier", 0, y + 32, 48, 32, wrap=True, note="transparent between piers; repeats upward"))
    aqueduct_great_arch(Tile("aqueduct_great_arch", 48, y + 32, 96, 48, note="two bays; transparent arch"))

    # the combat arena: its crowd (seated on top, cheering below)
    y = 448
    arena_crowd(Tile("arena_crowd", 176, y, 96, 32, note="12 spectators, 8x16: seated row, cheering row"))


    # clean ground, its variants and the edge tiles where grounds meet (in the atlas's lower half)
    y = 512
    lawn(Tile("lawn_a", 0, y, 32, 32, wrap=True, note="seamless; clean lawn"), 3)
    lawn(Tile("lawn_b", 32, y, 32, 32, wrap=True, note="seamless; lawn with a tuft"), 7, "tuft")
    lawn(Tile("lawn_c", 64, y, 32, 32, wrap=True, note="seamless; lawn with flowers"), 11, "flowers")
    dry_ground(Tile("dry_grass_b", 96, y, 32, 32, wrap=True, note="seamless; dry grass with a bare patch"), 19, "bare")
    barren(Tile("barren_ground_b", 128, y, 32, 32, wrap=True, note="seamless; barren with stones"), 23, "stones")
    dirt(Tile("dirt_path_b", 160, y, 32, 32, wrap=True, note="seamless; pebbly dirt"), 31, "pebbles")
    flagstones(Tile("flag_a", 192, y, 32, 32, wrap=True, note="seamless; marble flagstones"), ([20, 12], [12, 20]))
    flagstones(Tile("flag_b", 224, y, 32, 32, wrap=True, note="seamless; one long slab"), ([32], [16, 16]))
    flagstones(Tile("flag_c", 256, y, 32, 32, wrap=True, note="seamless; cracked, mossy corner"), ([12, 20], [20, 12]), "crack")
    flagstones(Tile("flag_d", 288, y, 32, 32, wrap=True, note="seamless; a tuft in a joint"), ([16, 16], [24, 8]), "tuft")
    for region in ("lawn_a", "dry_grass", "barren_ground", "dirt_path", "flag_a"):
        REGION_PIXELS[region] = {(x, yy): PIXELS.get((REGION_AT[region][0] + x, REGION_AT[region][1] + yy))
                                 for x in range(16) for yy in range(16)}
    # fire for the braziers and sconces, and the stone lining the aqueduct's arches
    y = 544
    flame_frames(Tile("flame", 0, y, 16 * FIRE_FRAMES, 32, note="8 frames of 16x32; Environment/FlameFlipbook"))
    aqueduct_soffit(Tile("aqueduct_soffit", 128, y, 16, 16, wrap=True, note="seamless; through the aqueduct's arches"), False)
    aqueduct_soffit(Tile("aqueduct_soffit_moss", 144, y, 16, 16, wrap=True, note="seamless; mossy, in the crowns"), True)
    y = 512
    for k, (lower, upper) in enumerate(GROUND_PAIRS):
        ground_edges(Tile("edge_%s_%s" % (lower, upper), 256 * (k % 2), y + 64 + 16 * (k // 2), 256, 16,
                          note="16 corner tiles: %s under %s" % (lower, upper)), lower, upper)

    # the combat arena's own pieces
    y = 304
    arena_banner(Tile("arena_banner_red", 0, y, 16, 32, note="cloth; rod, laurel, fringe"), "red")
    arena_banner(Tile("arena_banner_teal", 16, y, 16, 32, note="cloth; rod, laurel, fringe"), "teal")
    arena_drape(Tile("arena_drape", 32, y, 64, 32, note="cloth; swag over the arena gate"))
    ionic_capital(Tile("ionic_capital", 96, y, 32, 16, note="transparent; a solid prop"))
    arena_ashlar(Tile("arena_ashlar", 96, y + 16, 32, 32, wrap=True, note="seamless; arena walls"), 27)
    arena_shaft(Tile("arena_shaft", 128, y, 16, 32, wrap=True, note="fluted; repeats upward"))
    arena_portcullis(Tile("arena_portcullis", 144, y, 32, 32, wrap=True, note="see-through; repeats both ways"))
    portcullis_spikes(Tile("portcullis_spikes", 176, y, 32, 16, wrap=True, note="see-through; repeats sideways"))
    arena_tunnel(Tile("arena_tunnel", 176, y + 16, 16, 16, wrap=True, note="seamless dark"))
    arena_voussoir(Tile("arena_voussoir", 192, y + 16, 16, 16, wrap=True, note="repeats"))
    bronze_ring(Tile("bronze_ring", 208, y, 16, 16, note="transparent"))
    arena_railing(Tile("arena_railing", 224, y, 32, 16, wrap=True, note="see-through; repeats sideways"))
    arena_sand_worn(Tile("arena_sand_worn", 208, y + 16, 32, 32, wrap=True, note="seamless"), 9)


def render():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for (x, y), c in PIXELS.items():
        assert 0 <= x < W and 0 <= y < H, (x, y)
        im.putpixel((x, y), tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) + (255,))
    return im


def guide(im, path, scale=3):
    big = Image.new("RGBA", (W * scale, H * scale), (120, 120, 128, 255))
    checker = ImageDraw.Draw(big)                   # transparency checkerboard, 8 px cells
    for cy in range(0, H, 8):
        for cx in range((cy // 8) % 2 * 8, W, 16):
            checker.rectangle([cx * scale, cy * scale, (cx + 8) * scale - 1, (cy + 8) * scale - 1], fill=(150, 150, 158, 255))
    big.alpha_composite(im.resize((W * scale, H * scale), Image.NEAREST))
    d = ImageDraw.Draw(big)
    for g in range(0, W + 1, 16):
        d.line([(g * scale, 0), (g * scale, H * scale)], fill=(0, 0, 0, 40))
    for g in range(0, H + 1, 16):
        d.line([(0, g * scale), (W * scale, g * scale)], fill=(0, 0, 0, 40))
    for name, x, y, w, h, _, _ in REGIONS:
        d.rectangle([x * scale, y * scale, (x + w) * scale - 1, (y + h) * scale - 1], outline=(255, 60, 120, 255))
    big.save(path)


def regions_markdown(path, png_path):
    lines = ["# Social Lobby texture map", "",
             f"`{png_path}` is a {W}x{H} atlas on a 16 px grid. Coordinates are pixels from the top-left corner.",
             "Every colour is from the Resurrect 64 palette used by the NPC sprites. Unused space is transparent.",
             "`social_lobby_scenery_guide.png` beside this file shows each region outlined on the 16 px grid.", "",
             "Regenerate both with:", "",
             "```bash",
             "python AgentScripts/social_lobby_texture.py --out Assets/Sprites/World/SocialLobby/social_lobby_scenery.png "
             "--guide Docs/Art/SocialLobby/social_lobby_scenery_guide.png --regions Docs/Art/SocialLobby/README.md",
             "```", "",
             "## How the pieces fit", "",
             "- **Docks station:** `dock_planks` deck over `pier_brace` and `dock_post` (cap with `dock_post_top`), "
             "`quay_wall` where the deck meets stone, `harbor_water` around it. Walls are `station_siding` with "
             "`ticket_window`, `station_door` and `station_window`; `station_gable` closes a 96 px wide end wall. "
             "Hang `docks_sign` over the entrance and `arrivals_board` inside.",
             "- **The road:** `cobble_a` / `cobble_b` with `cobble_mossy` patches, edged by `curb` and `road_gutter`. "
             "Street fronts use `stucco_wall_dado` with `house_window`, `house_door` and `shop_counter` (all 32 px "
             "tall, so the red band lines up), roofed with `roof_tiles`.",
             "- **Roman structures:** `marble_wall`, `travertine_wall` and `roman_brick` walls; columns stack "
             "`column_base`, `column_shaft` (repeats upward) and `column_capital`, topped with `architrave`, "
             "`greek_key_frieze` or `laurel_frieze`, and `dentil_cornice`; `temple_pediment` sits on top. "
             "`aqueduct_arch` bays repeat sideways.",
             "- **Colosseum:** stack `colosseum_arch` / `colosseum_arch_portcullis` (ground), "
             "`colosseum_arch_statue` (second tier), `colosseum_upper_tier`, then `colosseum_attic`. "
             "Each bay is 48 px and the half pilasters meet when bays repeat. Inside: `arena_sand` and `arena_seats`.",
             "- **The golden gate:** one gateway, on the face looking down the road to the docks. It is a "
             "`gateway_frame` (its 64x88 arched opening is transparent) with a `golden_gate` quad set just behind "
             "it; `gold_trim` runs along the threshold. Split the gate quad at x=32 for leaves that swing open.",
             "- **The agora:** open `marble_paving` between the fountain and the colosseum, ringed by market halls "
             "(stoas): a colonnade of short columns under an `architrave`, `shop_counter` / `house_window` / "
             "`house_door` shop fronts on the back wall with `awning_scallop` awnings, `stucco_wall` ends and "
             "`roof_tiles`. `market_stall`, `amphora`, `sacks`, `barrel` and `olive_pot` billboards stand out front.",
             "- **Relief:** the models push painted features in and out of their faces by whole pixels, with side "
             "walls that stretch the edge pixel (`RELIEF` in `AgentScripts/social_lobby_models.py`). Floor bands, "
             "cornices, pilasters, sills, signs and sconces stand out; arches, windows and doors sink in. Bands at "
             "a corner meet the next face's at the mitre, so the colosseum's ledges run round it as a decagon. "
             "Roofs are slabs: `roof_tiles` on top, `dock_planks` under, and the tile ends round the eaves and verges.",
             "- **The fountain:** `fountain_rim` walls with a standing-out coping, inner walls down to a "
             "`mosaic_floor` basin, and a column carrying an upper bowl. Its water uses Loomville's wave water "
             "and its four streams the jungle waterfall's scrolling curtain and foam, so `fountain_spout` and "
             "`fountain_foam` are no longer used.",
             "- **Round and solid props:** columns, lamps, bollards, amphorae, barrels, pots and the brazier are decagonal "
             "prisms turned from their sprite's outline; statues, signs, benches, sacks and the anchor are their sprite "
             "with thickness. `torch_sconce` and `brazier` carry no flames: fire is added in Unity with lights and "
             "animated billboards. Only the olive trees' leaves and the banners are still billboards.",
             "- **Trees:** the cypress is a stack of ten-sided drums in `cypress_foliage` on a `cypress_bark` trunk. "
             "The olive tree's trunk is turned from the trunk in `olive_tree`; its leaves are the top of the same "
             "sprite as a billboard that sways with the cloth wind.",
             "- **Sconces:** `torch_sconce` is a side view. The cup (x 5-10) is turned into a round bowl; the arm and "
             "wall plate are thin bars. Sconces are their own prefab, placed on the houses.",
             "- **The acropolis:** behind the colosseum, `marble_steps` flights climb between `marble_wall` terraces "
             "under a `dentil_cornice`, with `grass` on top. The temple has Doric columns under `architrave` and "
             "`triglyph_frieze`, `parthenon_pediment` at each end, and `temple_door` leaves that swing.",
             "- **Harbour craft:** each player's berth has a galley: `galley_hull` sides (`galley_hull_mosaic` "
             "aft), `dock_planks` inside, `galley_stern` and `galley_prow` posts, and a `galley_sail` on the cloth "
             "shader. The ferry has `ferry_hull_band` sides, a `ferry_cabin` and wheelhouse, a `ferry_funnel`, "
             "`ferry_rail`s and deck cargo under `cargo_tarp`. The crane is built from beams with `crane_wheel`, "
             "`crane_sheave` and `crane_hook` parts that move on their own.",
             "- **Bazaar:** stalls have a `stall_counter` front, `dock_post` posts, a pitched `canopy_red` / `canopy_purple` / "
             "`canopy_green` roof with matching `valance_*` edges, a `bazaar_rug_a` / `bazaar_rug_b` hung behind, and "
             "turned `spice_*` bowls or `fruit_basket`s on the counter. `market_stall` is no longer used. Balconies use "
             "`balustrade`.",
             "- **The west:** one long aqueduct whose lower piers (`aqueduct_pier`) repeat under each "
             "`aqueduct_arch`, with `aqueduct_great_arch` spanning two bays over the path. Past it the valley "
             "steps down in terraces of `grass`, `dry_grass` and `barren_ground` with `cliff_rock` faces and a "
             "`dirt_path`, past Knossos ruins: `minoan_shaft` columns that widen upward on `minoan_capital` "
             "black bases and capitals. The labyrinth's entrance is `sandstone_wall`, `sandstone_paving` and "
             "`sandstone_steps`, with the `labyrinth_mosaic` in its forecourt, `bull_fresco` panels, the "
             "`minoan_frieze`, `minoan_window`s, the `labrys_lintel` over its door and the "
             "`horns_of_consecration` on its roof. `gather_glow` is the party rings' line, drawn by the "
             "emissive `SocialLobby_Glow` material.",
             "- **Ground** (the atlas's lower half): clean `lawn_a/b/c`, `dry_grass(_b)`, `barren_ground(_b)`, "
             "`dirt_path(_b)` and `flag_a..d` flagstones, mostly the plain first variant. Where two grounds meet, "
             "the models take each cell corner from an `edge_<lower>_<upper>` strip: 16 tiles, one per corner "
             "pattern, with a wavy boundary, a light rim on the upper ground and a shadow on the lower, as on the "
             "overworld's paths (`paint_ground` in the models script).",
             "- **Fire:** `flame` holds 8 frames of 16x32 played by `Environment/FlameFlipbook`; the brazier and "
             "sconce prefabs carry it with a `FireGlow` halo, and `FireLightPool` lends the nearest fires real "
             "lights. `aqueduct_soffit` and `aqueduct_soffit_moss` line the aqueduct's arches.",
             "- **The combat arena** (`AgentScripts/combat_arena_models.py`, the PvP stage): the far half of a "
             "colosseum in `arena_ashlar` with tunnels and arcades of `arena_tunnel` dark and `arena_voussoir` "
             "rings, `arena_railing` balconies, `bronze_ring`s, fluted `arena_shaft` columns under "
             "`ionic_capital`s, an `arena_portcullis` with `portcullis_spikes`, `arena_sand` with "
             "`arena_sand_worn` patches, and cloth `arena_banner_red`, `arena_banner_teal` and `arena_drape`. "
             "Its spectators are `arena_crowd`: twelve 8x16 cells seated on the top row and cheering 16 px "
             "below, which `Environment/CrowdCheerLit` swaps between.",
             "",
             "| Region | x | y | w | h | Notes |", "|---|---|---|---|---|---|"]
    for name, x, y, w, h, _, note in REGIONS:
        lines.append(f"| {name} | {x} | {y} | {w} | {h} | {note} |")
    with open(path, "w", newline="\r\n") as f:
        f.write("\n".join(lines) + "\n")


def keep_hand_painted(path, redraw=()):
    """Takes back every region that was repainted by hand in the atlas at path: any region whose
    pixels there differ from what build() draws is copied over the drawing, transparency
    included, so regenerating the atlas never loses an artist's edits. Regions named in redraw
    are drawn from code regardless (when their drawing code changes on purpose), and regions
    that are new (outside an older, smaller atlas, or still empty in it) are drawn. Returns the
    names of the regions kept."""
    if not os.path.exists(path):
        return []
    old = Image.open(path).convert("RGBA")
    op = old.load()
    kept = []
    for name, x, y, w, h, _, _ in REGIONS:
        if name in redraw or x + w > old.width or y + h > old.height:
            continue
        painted = {}
        for j in range(y, y + h):
            for i in range(x, x + w):
                r, g, b, a = op[i, j]
                painted[(i, j)] = "%02x%02x%02x" % (r, g, b) if a else None
        if not any(painted.values()):
            continue
        if any(PIXELS.get(k) != c for k, c in painted.items()):
            for k, c in painted.items():
                if c is None:
                    PIXELS.pop(k, None)
                else:
                    PIXELS[k] = c
            kept.append(name)
    return kept


ATLAS_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                          "Assets", "Sprites", "World", "SocialLobby", "social_lobby_scenery.png")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--guide")
    ap.add_argument("--regions")
    ap.add_argument("--hand-painted", help="atlas to keep hand-painted regions from (default: --out)")
    ap.add_argument("--redraw", default="", help="comma-separated regions to draw from code even if repainted")
    args = ap.parse_args()
    build()
    kept = keep_hand_painted(args.hand_painted or args.out, set(filter(None, args.redraw.split(","))))
    im = render()
    im.save(args.out)
    used = {c for c in PIXELS.values()}
    off = sorted(used - PALETTE)
    print(f"wrote {args.out}: {len(REGIONS)} regions, {len(used)} colours, "
          + (f"off palette: {', '.join(off)}" if off else "all in palette"))
    if kept:
        print("kept hand-painted: " + ", ".join(kept))
    for name, x, y, w, h, _, _ in REGIONS:
        assert x % 16 == 0 and y % 16 == 0 and w % 16 == 0 and h % 16 == 0, name
    if args.guide:
        guide(im, args.guide)
    if args.regions:
        regions_markdown(args.regions, args.out.replace("\\", "/"))


if __name__ == "__main__":
    main()
