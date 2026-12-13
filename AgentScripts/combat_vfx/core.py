"""Pixel canvas, primitives, glyphs and palette ramps for the combat VFX generator.

Every colour is a Resurrect 64 hex string. Frames hold a dict of (x, y) -> hex with
binary coverage only, so strips come out palette-exact with alpha 0 or 255.
"""
import math
import random

PALETTE_HEX = """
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
""".split()
PALETTE = set(PALETTE_HEX)
assert len(PALETTE) == 64, len(PALETTE)

TAU = math.tau

BAYER4 = (
    (0, 8, 2, 10),
    (12, 4, 14, 6),
    (3, 11, 1, 9),
    (15, 7, 13, 5),
)


def rgb(hx):
    return int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16)


class Ramp:
    """Five tones of one material: outline, shade, base, light, highlight."""

    def __init__(self, o, s, b, l, h):
        for c in (o, s, b, l, h):
            assert c in PALETTE, c
        self.o, self.s, self.b, self.l, self.h = o, s, b, l, h

    def tones(self):
        return [self.o, self.s, self.b, self.l, self.h]

    def at(self, k):
        return self.tones()[max(0, min(4, int(k)))]


# Type ramps follow the type icons (Sprites/UI/*_type.png) and the existing fallback art.
RAMPS = {
    "none": Ramp("625565", "9babb2", "c7dcd0", "ffffff", "ffffff"),
    "node": Ramp("694f62", "966c6c", "ab947a", "c7dcd0", "ffffff"),
    "gas": Ramp("0b5e65", "0b8a8f", "0eaf9b", "30e1b9", "8ff8e2"),
    "block": Ramp("7a3045", "9e4539", "cd683d", "e6904e", "fbb954"),
    "encrypted": Ramp("323353", "484a77", "4d65b4", "a884f3", "eaaded"),
    "burned": Ramp("6e2727", "b33831", "ea4f36", "f57d4a", "f9c22b"),
    "frozen": Ramp("484a77", "4d65b4", "4d9be6", "8fd3ff", "ffffff"),
    "forked": Ramp("676633", "a2a947", "d5e04b", "fbff86", "ffffff"),
    "mined": Ramp("3e3546", "625565", "7f708a", "9babb2", "c7dcd0"),
    "staked": Ramp("313638", "374e4a", "547e64", "92a984", "b2ba90"),
    "compressed": Ramp("831c5d", "a24b6f", "cf657f", "ed8099", "fdcbb0"),
    "bot": Ramp("45293f", "6b3e75", "905ea9", "a884f3", "eaaded"),
    "glitched": Ramp("323353", "4d65b4", "4d9be6", "8fd3ff", "ffffff"),
    "shard": Ramp("625565", "7f708a", "9babb2", "c7dcd0", "ffffff"),
    "meme": Ramp("9e4539", "fb6b1d", "f79617", "f9c22b", "fbff86"),
}

GOLD = Ramp("9e4539", "f79617", "f9c22b", "fbff86", "ffffff")
STEEL = Ramp("3e3546", "625565", "9babb2", "c7dcd0", "ffffff")
CREAM = Ramp("cd683d", "e6904e", "fbb954", "fdcbb0", "ffffff")
HEAL = Ramp("165a4c", "239063", "1ebc73", "91db69", "cddf6c")
DEBUFF = Ramp("45293f", "6b3e75", "905ea9", "a884f3", "eaaded")
APGAIN = Ramp("165a4c", "1ebc73", "91db69", "cddf6c", "ffffff")
APDRAIN = Ramp("6e2727", "ae2334", "e83b3b", "f68181", "fca790")
WALL = Ramp("323353", "4d65b4", "4d9be6", "8fd3ff", "ffffff")
CLEANSE = Ramp("0b5e65", "0b8a8f", "30e1b9", "8ff8e2", "ffffff")
PINK = Ramp("831c5d", "c32454", "f04f78", "f68181", "fca790")
EMBER = ("6e2727", "b33831", "ea4f36", "f57d4a", "f9c22b", "fbff86")


class Frame:
    __slots__ = ("w", "h", "px")

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = {}

    def copy(self):
        f = Frame(self.w, self.h)
        f.px = dict(self.px)
        return f

    def set(self, x, y, c):
        x = math.floor(x)
        y = math.floor(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[(x, y)] = c

    def get(self, x, y):
        return self.px.get((x, y))

    def erase(self, x, y):
        self.px.pop((math.floor(x), math.floor(y)), None)

    def blit(self, other, dx=0, dy=0):
        for (x, y), c in other.px.items():
            self.set(x + dx, y + dy, c)


def iround(v):
    return math.floor(v + 0.5)


# ---------------------------------------------------------------- primitives

def line(f, x0, y0, x1, y1, c):
    x0, y0, x1, y1 = iround(x0), iround(y0), iround(x1), iround(y1)
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        f.set(x0, y0, c)
        if x0 == x1 and y0 == y1:
            return
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def polyline(f, pts, c):
    for a, b in zip(pts, pts[1:]):
        line(f, a[0], a[1], b[0], b[1], c)


def thick_line(f, x0, y0, x1, y1, c, width):
    steps = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
    for i in range(steps + 1):
        t = i / steps
        disc(f, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width / 2.0, c)


def disc(f, cx, cy, r, c):
    if r <= 0:
        return
    if r < 0.75:
        f.set(cx, cy, c)
        return
    for y in range(math.floor(cy - r) - 1, math.ceil(cy + r) + 1):
        for x in range(math.floor(cx - r) - 1, math.ceil(cx + r) + 1):
            if (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 <= r * r:
                f.set(x, y, c)


def ellipse_fill(f, cx, cy, rx, ry, c):
    if rx <= 0 or ry <= 0:
        return
    for y in range(math.floor(cy - ry) - 1, math.ceil(cy + ry) + 1):
        for x in range(math.floor(cx - rx) - 1, math.ceil(cx + rx) + 1):
            if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1.0:
                f.set(x, y, c)


def _angle_ok(a, a0, a1, dash):
    if a0 is not None:
        span = (a1 - a0) % TAU
        if (a - a0) % TAU > span:
            return False
    if dash:
        on, period, phase = dash
        if ((a - phase) % TAU) % period > on:
            return False
    return True


def ring(f, cx, cy, r, w, c, a0=None, a1=None, dash=None):
    """Annulus of outer radius r and width w; optional arc window and (on, period, phase) dashes."""
    if r <= 0 or w <= 0:
        return
    ri = max(0.0, r - w)
    for y in range(math.floor(cy - r) - 1, math.ceil(cy + r) + 1):
        for x in range(math.floor(cx - r) - 1, math.ceil(cx + r) + 1):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            d2 = dx * dx + dy * dy
            if ri * ri < d2 <= r * r and _angle_ok(math.atan2(dy, dx), a0, a1, dash):
                f.set(x, y, c)


def ellipse_ring(f, cx, cy, rx, ry, w, c, a0=None, a1=None, dash=None):
    if rx <= 0 or ry <= 0:
        return
    irx, iry = rx - w, ry - w
    for y in range(math.floor(cy - ry) - 1, math.ceil(cy + ry) + 1):
        for x in range(math.floor(cx - rx) - 1, math.ceil(cx + rx) + 1):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            outer = (dx / rx) ** 2 + (dy / ry) ** 2 <= 1.0
            inner = irx > 0 and iry > 0 and (dx / irx) ** 2 + (dy / iry) ** 2 <= 1.0
            if outer and not inner and _angle_ok(math.atan2(dy / ry, dx / rx), a0, a1, dash):
                f.set(x, y, c)


def poly(f, pts, c):
    if len(pts) < 3:
        return
    ys = [p[1] for p in pts]
    for y in range(math.floor(min(ys)) - 1, math.ceil(max(ys)) + 1):
        sy = y + 0.5
        xs = []
        n = len(pts)
        for i in range(n):
            xa, ya = pts[i]
            xb, yb = pts[(i + 1) % n]
            if (ya <= sy < yb) or (yb <= sy < ya):
                xs.append(xa + (sy - ya) * (xb - xa) / (yb - ya))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            for x in range(math.ceil(xs[k] - 0.5), math.floor(xs[k + 1] - 0.5) + 1):
                f.set(x, y, c)


def star_pts(cx, cy, ro, ri, n, rot=0.0, jitter=None):
    pts = []
    for i in range(2 * n):
        r = ro if i % 2 == 0 else ri
        if jitter is not None:
            r *= jitter[i % len(jitter)]
        a = rot + i * math.pi / n
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def sparkle(f, cx, cy, s, c, core=None):
    """4-point sparkle: thin arms of length s, a plus core from s>=3 and a diamond core from s>=5."""
    cx, cy = math.floor(cx), math.floor(cy)
    core = core or c
    for i in range(-s, s + 1):
        f.set(cx + i, cy, c)
        f.set(cx, cy + i, c)
    if s >= 3:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            f.set(cx + dx, cy + dy, core)
    if s >= 5:
        for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            f.set(cx + dx, cy + dy, core)
    f.set(cx, cy, core)


def plus(f, cx, cy, s, c):
    for i in range(-s, s + 1):
        f.set(cx + i, cy, c)
        f.set(cx, cy + i, c)


def outline(f, layer, oc, diag=False):
    """Composite layer onto f with an outline of colour oc around it."""
    nb = ((1, 0), (-1, 0), (0, 1), (0, -1))
    if diag:
        nb += ((1, 1), (1, -1), (-1, 1), (-1, -1))
    for (x, y) in layer.px:
        for dx, dy in nb:
            p = (x + dx, y + dy)
            if p not in layer.px:
                f.set(p[0], p[1], oc)
    f.blit(layer)


def keep_dither(x, y, level, ox=0, oy=0):
    """Ordered-dither test: True keeps the pixel when level (0..1) is above its Bayer threshold."""
    return (BAYER4[(y + oy) & 3][(x + ox) & 3] + 0.5) / 16.0 < level


def fade(f, level, ox=0, oy=0):
    if level >= 1.0:
        return
    for (x, y) in list(f.px):
        if not keep_dither(x, y, level, ox, oy):
            del f.px[(x, y)]


def recolor(f, mapping):
    for p, c in list(f.px.items()):
        if c in mapping:
            f.px[p] = mapping[c]


def ease_out(t):
    return 1.0 - (1.0 - t) ** 2


def ease_out3(t):
    return 1.0 - (1.0 - t) ** 3


def ease_in(t):
    return t * t


def lerp(a, b, t):
    return a + (b - a) * t


def clamp01(t):
    return max(0.0, min(1.0, t))


def rng_for(name):
    return random.Random(sum((i + 1) * ord(ch) for i, ch in enumerate(name)) * 7919)


# ---------------------------------------------------------------- glyphs
# Letters map to ramp tones: O outline, S shade, B base, L light, H highlight, W white.

GLYPHS = {
    "heart": [
        ".OO.OO.",
        "OLLOBBO",
        "OLHBBSO",
        "OBBBBSO",
        ".OBBSO.",
        "..OSO..",
        "...O...",
    ],
    "heart_s": [
        ".O.O.",
        "OLOBO",
        "OBBSO",
        ".OSO.",
        "..O..",
    ],
    "plus": [
        "..OOO..",
        "..OLO..",
        "OOOLOOO",
        "OLLHLLO",
        "OOOBOOO",
        "..OBO..",
        "..OOO..",
    ],
    "plus_s": [
        ".OOO.",
        "OOLOO",
        "OLHLO",
        "OOBOO",
        ".OOO.",
    ],
    "padlock": [
        "..OOOOO..",
        ".OOSSSOO.",
        ".OS...SO.",
        ".OS...SO.",
        "OOOOOOOOO",
        "OLLLLLLBO",
        "OLHBOBBSO",
        "OLBBOBBSO",
        "OBBBBBBSO",
        "OSSSSSSSO",
        "OOOOOOOOO",
    ],
    "padlock_open": [
        "..OOOOO..",
        ".OOSSSOO.",
        ".OS...SO.",
        ".OS......",
        ".OS......",
        "OOOOOOOOO",
        "OLLLLLLBO",
        "OLHBOBBSO",
        "OLBBOBBSO",
        "OBBBBBBSO",
        "OOOOOOOOO",
    ],
    "key": [
        ".OOO.........",
        "OLLLO........",
        "OL.BOOOOOOOOO",
        "OB.SOLLLLLLBO",
        "OSSSOOOOOSOSO",
        ".OOO.....O.O.",
    ],
    "diamond": [
        "..O..",
        ".OLO.",
        "OLHBO",
        ".OBO.",
        "..O..",
    ],
    "diamond_l": [
        "...O...",
        "..OLO..",
        ".OLHBO.",
        "OLHBBSO",
        ".OBBSO.",
        "..OSO..",
        "...O...",
    ],
    "coin0": [
        "..OOO..",
        ".OLLBO.",
        "OLHBBSO",
        "OLBSBSO",
        "OBBSBSO",
        ".OBSSO.",
        "..OOO..",
    ],
    "coin1": [
        "..OOO..",
        "..OLBO.",
        ".OLHBSO",
        ".OLBBSO",
        ".OBBSSO",
        "..OBSO.",
        "..OOO..",
    ],
    "coin2": [
        "...O...",
        "..OLO..",
        "..OHO..",
        "..OBO..",
        "..OBO..",
        "..OSO..",
        "...O...",
    ],
    "coin3": [
        "..OOO..",
        ".OBLO..",
        "OSBHLO.",
        "OSBBLO.",
        "OSSBBO.",
        ".OSBO..",
        "..OOO..",
    ],
    "bit0": [
        "BBB",
        "B.B",
        "B.B",
        "B.B",
        "BBB",
    ],
    "bit1": [
        ".B.",
        "BB.",
        ".B.",
        ".B.",
        "BBB",
    ],
    "chevron_up": [
        "...O...",
        "..OLO..",
        ".OLHLO.",
        "OLBOBLO",
        "OBO.OBO",
        "OO...OO",
    ],
    "chevron_down": [
        "OO...OO",
        "OBO.OBO",
        "OLBOBLO",
        ".OLBLO.",
        "..OBO..",
        "...O...",
    ],
    "arrow_in": [
        "O....",
        "OO...",
        "OLO..",
        "OLHO.",
        "OLO..",
        "OO...",
        "O....",
    ],
    "dice": [
        "OOOOOOOOO",
        "OLLLLLLBO",
        "OLOLLLLBO",
        "OLLLLLLBO",
        "OLLLOLLBO",
        "OLLLLLLBO",
        "OLLLLLOBO",
        "OBBBBBBSO",
        "OOOOOOOOO",
    ],
    "cup": [
        ".O.O.O...",
        "O.O.O....",
        ".........",
        "OOOOOOO..",
        "OLLLLBOOO",
        "OLHLLBO.O",
        "OLLLLBOOO",
        "OBBBBSO..",
        ".OSSSO...",
        "OOOOOOOO.",
    ],
    "bean": [
        ".OOO.",
        "OLBBO",
        "OBOSO",
        "OBOSO",
        "OBSSO",
        ".OOO.",
    ],
    "skull": [
        ".OOOOO.",
        "OLLLLBO",
        "OLOLOBO",
        "OLLLLBO",
        ".OBOBO.",
        ".OOOOO.",
    ],
    "bang": [
        "OOO",
        "OLO",
        "OLO",
        "OBO",
        "OOO",
        "OLO",
        "OOO",
    ],
    "seven": [
        "OOOOOO",
        "OLLLLO",
        "OOOOLO",
        "..OLO.",
        ".OLO..",
        ".OBO..",
        ".OOO..",
    ],
    "hex": [
        "..OOOO..",
        ".OLLLBO.",
        "OLHLLBSO",
        "OLLLLBSO",
        "OBBBBSSO",
        ".OBBSSO.",
        "..OOOO..",
    ],
    "bot": [
        "...O...",
        "..OOO..",
        "OOOOOOO",
        "OLLLLBO",
        "OLHLHBO",
        "OBBBBSO",
        "OOOOOOO",
    ],
    "cross": [
        "O...O",
        ".O.O.",
        "..O..",
        ".O.O.",
        "O...O",
    ],
}


def stamp(f, name, x, y, ramp, mirror=False, white="ffffff", only=None):
    rows = GLYPHS[name]
    tone = {"O": ramp.o, "S": ramp.s, "B": ramp.b, "L": ramp.l, "H": ramp.h, "W": white}
    w = len(rows[0])
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch == ".":
                continue
            if only is not None and ch not in only:
                continue
            ii = (w - 1 - i) if mirror else i
            f.set(x + ii, y + j, tone[ch])


def glyph_size(name):
    rows = GLYPHS[name]
    return len(rows[0]), len(rows)


def stamp_c(f, name, cx, cy, ramp, **kw):
    w, h = glyph_size(name)
    stamp(f, name, math.floor(cx - w / 2.0 + 0.5), math.floor(cy - h / 2.0 + 0.5), ramp, **kw)
