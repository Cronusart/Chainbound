"""Draft inventory art on the Resurrect 64 palette: the eight material portraits, the grade overlays and pip, and
the Big Brain Book item. This is first-pass art; refine the PNGs by hand under the same file names.

Usage (Pillow required, any working directory):
    python tools/art/draft_material_art.py                   # draw everything
    python tools/art/draft_material_art.py --only material_gas,grade_pip
    python tools/art/draft_material_art.py --preview sheet.png

Drawing overwrites a PNG, so after hand refinement redraw only what you name with --only. A .meta (point-filtered
single sprite, copied from Items/orb.png) is written only when a PNG has none, so GUIDs and references stay stable.
Every colour comes from PALETTE; the script refuses to save anything else.
"""
import argparse
import math
import re
import uuid
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
INVENTORY = "Assets/Sprites/UI/PlayerMenu/Inventory"
META_TEMPLATE = INVENTORY + "/Items/orb.png"

# Resurrect 64, in the order of Resurrect64Palette.cs.
PALETTE = (
    "2e222f 3e3546 625565 966c6c ab947a 694f62 7f708a 9babb2 c7dcd0 ffffff "
    "6e2727 b33831 ea4f36 f57d4a ae2334 e83b3b fb6b1d f79617 f9c22b "
    "7a3045 9e4539 cd683d e6904e fbb954 4c3e24 676633 a2a947 d5e04b fbff86 "
    "165a4c 239063 1ebc73 91db69 cddf6c 313638 374e4a 547e64 92a984 b2ba90 "
    "0b5e65 0b8a8f 0eaf9b 30e1b9 8ff8e2 323353 484a77 4d65b4 4d9be6 8fd3ff "
    "45293f 6b3e75 905ea9 a884f3 eaaded 753c54 a24b6f cf657f ed8099 "
    "831c5d c32454 f04f78 f68181 fca790 fdcbb0"
).split()
assert len(PALETTE) == 64 and len(set(PALETTE)) == 64

BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def norm3(x, y, z):
    m = math.sqrt(x * x + y * y + z * z) or 1.0
    return x / m, y / m, z / m


# Toward the light: upper left, in front. Screen y grows downward.
LIGHT = norm3(-0.55, -0.75, 0.6)


def lambert(nx, ny, nz, ambient=0.18):
    d = nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]
    return ambient + (1.0 - ambient) * max(0.0, d)


def pick(ramp, t, x, y, dither=0.55):
    """The ramp step for brightness t in [0, 1], with ordered dithering where two steps meet."""
    t = min(1.0, max(0.0, t))
    v = t * (len(ramp) - 1)
    lo = min(int(v), len(ramp) - 2)
    bias = ((BAYER[y & 3][x & 3] + 0.5) / 16.0 - 0.5) * dither
    return ramp[lo + 1] if v - lo > 0.5 + bias else ramp[lo]


class Canvas:
    def __init__(self, size=64):
        self.size = size
        self.px = [[None] * size for _ in range(size)]

    def inside(self, x, y):
        return 0 <= x < self.size and 0 <= y < self.size

    def opaque(self, x, y):
        return self.inside(x, y) and self.px[y][x] is not None

    def cells(self, draw):
        mask = Image.new("L", (self.size, self.size), 0)
        draw(ImageDraw.Draw(mask))
        data = mask.load()
        return [(x, y) for y in range(self.size) for x in range(self.size) if data[x, y] >= 128]

    def where(self, test):
        return [(x, y) for y in range(self.size) for x in range(self.size) if test(x, y)]

    def paint(self, cells, color):
        for x, y in cells:
            c = color(x, y) if callable(color) else color
            if c is not None:
                self.px[y][x] = c

    def poly(self, points, color):
        self.paint(self.cells(lambda d: d.polygon([tuple(p) for p in points], fill=255)), color)

    def line(self, points, color, width=1):
        self.paint(self.cells(lambda d: d.line([tuple(p) for p in points], fill=255, width=width)), color)

    def rect(self, x0, y0, x1, y1, color):
        self.paint([(x, y) for y in range(min(y0, y1), max(y0, y1) + 1)
                    for x in range(min(x0, x1), max(x0, x1) + 1) if self.inside(x, y)], color)

    def disc(self, cx, cy, r, color):
        for y in range(int(cy - r) - 1, int(cy + r) + 2):
            for x in range(int(cx - r) - 1, int(cx + r) + 2):
                if self.inside(x, y) and (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 <= r * r:
                    c = color(x, y) if callable(color) else color
                    if c is not None:
                        self.px[y][x] = c

    def dot(self, x, y, color):
        if self.inside(x, y):
            self.px[y][x] = color

    def sparkle(self, x, y, core, arm, reach=1):
        for k in range(1, reach + 1):
            for dx, dy in ((k, 0), (-k, 0), (0, k), (0, -k)):
                self.dot(x + dx, y + dy, arm)
        self.dot(x, y, core)

    def outline(self, color, corners=False):
        steps = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        if corners:
            steps += [(1, 1), (1, -1), (-1, 1), (-1, -1)]
        edge = self.where(lambda x, y: self.px[y][x] is None and
                          any(self.opaque(x + dx, y + dy) for dx, dy in steps))
        self.paint(edge, color)

    def shift_rows(self, y0, y1, dx):
        for y in range(y0, y1 + 1):
            row = self.px[y]
            self.px[y] = [row[x - dx] if 0 <= x - dx < self.size else None for x in range(self.size)]

    def fringe_rows(self, y0, y1, left, right):
        """Chromatic fringe on shifted rows: the first pixel of each run takes `left`, the last takes `right`."""
        for y in range(y0, y1 + 1):
            for x in range(self.size):
                if self.px[y][x] is None:
                    continue
                if not self.opaque(x - 1, y):
                    self.px[y][x] = left
                elif not self.opaque(x + 1, y):
                    self.px[y][x] = right

    def image(self):
        unknown = {c for row in self.px for c in row if c is not None} - set(PALETTE)
        if unknown:
            raise ValueError("off-palette colours: " + ", ".join(sorted(unknown)))
        img = Image.new("RGBA", (self.size, self.size), (0, 0, 0, 0))
        data = img.load()
        for y in range(self.size):
            for x in range(self.size):
                c = self.px[y][x]
                if c is not None:
                    data[x, y] = (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), 255)
        return img


# Materials ----------------------------------------------------------------------------------------------------------

def material_mined():
    """Ore Flake: a faceted stone chunk with gold veins and a chipped-off flake."""
    c = Canvas()
    stone = ["3e3546", "625565", "7f708a", "9babb2", "c7dcd0"]
    rim = [(10, 39), (13, 25), (23, 15), (37, 11), (49, 17), (55, 31), (51, 45), (37, 54), (21, 53), (12, 47)]
    apex = (31.0, 27.0)
    for i, a in enumerate(rim):
        b = rim[(i + 1) % len(rim)]
        mx, my = (a[0] + b[0]) / 2 - apex[0], (a[1] + b[1]) / 2 - apex[1]
        m = math.hypot(mx, my)
        t = lambert(*norm3(mx / m * 0.85, my / m * 0.85, 0.55))
        c.poly([apex, a, b], lambda x, y, t=t: pick(stone, t, x, y))
    plateau = [(20, 28), (26, 19), (37, 16), (44, 22), (40, 31), (27, 34)]
    c.poly(plateau, lambda x, y: pick(stone, 0.9 - 0.006 * (x + y - 40), x, y))
    c.line([plateau[0], plateau[1], plateau[2]], "c7dcd0")
    c.line([plateau[3], plateau[4], plateau[5]], "7f708a")
    # The flake that chipped off.
    c.poly([(50, 52), (57, 48), (59, 55), (53, 58)], lambda x, y: pick(stone, 0.55 - 0.03 * (y - 48), x, y))
    c.line([(50, 52), (57, 48)], "9babb2")
    # Gold veins and nuggets.
    vein = [(14, 45), (20, 42), (26, 42), (31, 38), (37, 38), (42, 35), (49, 33)]
    branch = [(31, 38), (33, 43), (37, 46)]
    for path in (vein, branch):
        c.line(path, "cd683d", width=2)
        c.line([(x, y - 1) for x, y in path], "f79617")
    for x, y in [(20, 41), (37, 37), (33, 42)]:
        c.dot(x, y, "fbff86")
    for x, y in [(31, 24), (45, 30), (24, 47)]:
        c.poly([(x, y - 2), (x + 2, y), (x, y + 2), (x - 2, y)], "f79617")
        c.dot(x - 1, y, "f9c22b")
        c.dot(x, y - 1, "fbff86")
        c.dot(x + 1, y + 1, "cd683d")
    c.outline("2e222f")
    return c


def material_shard():
    """Prism Splinter: three crystal splinters breaking out of a rock, with prismatic glints."""
    c = Canvas()
    crystal = ["7f708a", "9babb2", "c7dcd0", "ffffff"]
    rock = ["3e3546", "625565", "7f708a"]

    def splinter(bx, by, h, w, lean, shade=1.0):
        tip = (bx + lean, by - h)
        left = (bx - w + lean * 0.72, by - h * 0.72)
        right = (bx + w + lean * 0.72, by - h * 0.72)
        top = by - h

        def face(t0):
            return lambda x, y: pick(crystal, (t0 + 0.2 * (1 - (y - top) / h)) * shade, x, y)

        c.poly([(bx - w, by), left, tip, (bx, by)], face(0.7))
        c.poly([(bx, by), tip, right, (bx + w, by)], face(0.22))
        c.line([(bx - 2 + lean * 0.25, by - h * 0.25), (bx - 2 + lean * 0.7, by - h * 0.7)], "ffffff")

    splinter(20, 52, 26, 5, -8, 0.85)
    splinter(45, 53, 30, 6, 7, 0.85)
    splinter(31, 55, 45, 8, -1)
    c.poly([(11, 53), (17, 48), (47, 47), (55, 52), (51, 58), (15, 58)],
           lambda x, y: pick(rock, 0.8 - (y - 47) / 13.0, x, y))
    c.line([(17, 48), (47, 47)], "7f708a")
    c.outline("2e222f")
    c.sparkle(30, 12, "ffffff", "8ff8e2")
    c.sparkle(53, 25, "fbff86", "eaaded")
    c.sparkle(11, 31, "eaaded", "8ff8e2")
    c.dot(38, 30, "8ff8e2")
    c.dot(17, 40, "fbff86")
    return c


def material_burned():
    """Ember Husk: a charred, ribbed pod split open over embers, sparks rising."""
    c = Canvas()
    ash = ["3e3546", "694f62", "966c6c", "ab947a"]
    ember = ["ae2334", "ea4f36", "f79617", "f9c22b"]
    ax, ay, bx, by = 12.0, 48.0, 52.0, 18.0
    dx, dy = bx - ax, by - ay
    length = math.hypot(dx, dy)
    ux, uy = dx / length, dy / length
    px, py = uy, -ux  # perpendicular, toward the upper left

    def width(s):
        return 12.5 * math.sin(math.pi * s) ** 0.7 * (1 - 0.15 * s)

    def pod(x, y):
        rx, ry = x + 0.5 - ax, y + 0.5 - ay
        s = (rx * ux + ry * uy) / length
        if not 0.0 < s < 1.0:
            return None
        w = width(s)
        if w < 0.5:
            return None
        v = (rx * px + ry * py) / w
        return (s, v) if abs(v) <= 1.0 else None

    def husk(x, y):
        s, v = pod(x, y)
        t = lambert(*norm3(px * v, py * v, math.sqrt(max(0.0, 1 - v * v))))
        rib = (s * 7.0 + 0.35 * v * v) % 1.0
        if rib < 0.13:
            if 0.3 < s < 0.75 and v > -0.3 and int(s * 7) % 2 == 0:
                return pick(ember, 0.3, x, y)
            t -= 0.3
        opening = 0.1 + 0.09 * math.sin(math.pi * min(1.0, max(0.0, (s - 0.22) / 0.6)))
        if 0.22 < s < 0.82 and abs(v - 0.32) < opening:
            return pick(ember, 0.2 + 0.85 * (1 - abs(v - 0.32) / opening), x, y, dither=0.3)
        return pick(ash, t, x, y)

    c.paint(c.where(lambda x, y: pod(x, y) is not None), husk)
    c.outline("2e222f")
    for x, y, col in [(29, 13, "f9c22b"), (29, 12, "fbff86"), (36, 9, "f79617"), (23, 16, "ea4f36"),
                      (41, 6, "fbb954"), (33, 17, "ea4f36"), (44, 11, "f79617"), (44, 10, "f9c22b")]:
        c.dot(x, y, col)
    return c


def material_gas():
    """Float Membrane: a thin, wobbling membrane bubble tied off at the bottom, with smaller bubbles."""
    c = Canvas()
    teal = ["0b8a8f", "0eaf9b", "30e1b9", "8ff8e2"]
    cx, cy, rx, ry = 32.0, 27.0, 18.5, 19.5

    def body(x, y):
        nx, ny = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
        d = math.hypot(nx, ny)
        theta = math.atan2(ny, nx)
        r = 1 + 0.05 * math.sin(3 * theta + 0.6) + 0.025 * math.sin(5 * theta + 1.9)
        return (nx / r, ny / r, d / r, math.degrees(theta)) if d <= r else None

    def skin(x, y):
        nx, ny, d, angle = body(x, y)
        if 0.6 <= d <= 0.74 and -160 <= angle <= -115:
            return "ffffff"
        if 0.8 <= d <= 0.9 and 20 <= angle <= 70:
            return "8ff8e2"
        nz = math.sqrt(max(0.0, 1 - min(1.0, nx * nx + ny * ny)))
        t = 0.22 + 0.5 * lambert(nx, ny, nz) + 0.4 * max(0.0, (d - 0.72) / 0.28) ** 2
        return pick(teal, t, x, y, dither=0.8)

    c.paint(c.where(lambda x, y: body(x, y) is not None), skin)
    c.poly([(23, 15), (25, 14), (26, 16), (24, 17)], "ffffff")
    c.poly([(30, 45), (34, 45), (35, 49), (29, 49)], "0eaf9b")
    c.dot(30, 46, "30e1b9")
    c.line([(32, 50), (30, 53), (33, 56), (31, 59)], "0b8a8f")
    c.outline("0b5e65")

    def bubble(bx, by, r):
        c.paint(c.where(lambda x, y: abs(math.hypot(x + 0.5 - bx, y + 0.5 - by) - r) < 0.6), "30e1b9")
        c.dot(int(bx - r * 0.5), int(by - r * 0.5), "ffffff")

    bubble(52, 11, 3.2)
    bubble(51, 21, 1.8)
    bubble(11, 35, 2.3)
    bubble(13, 10, 1.6)
    return c


def material_encrypted():
    """Cipher Foil: a crumpled silver foil sheet covered in cipher glyphs, closed with a keyhole seal."""
    c = Canvas()
    foil = ["484a77", "7f708a", "9babb2", "c7dcd0", "ffffff"]
    tl, tr, r, br, bl = (12, 18), (47, 11), (53, 29), (52, 46), (17, 53)
    f1, f2 = (30, 28), (37, 40)
    facets = [((tl, tr, f1), 0.92), ((tr, r, f1), 0.6), ((r, f2, f1), 0.78), ((r, br, f2), 0.35),
              ((br, bl, f2), 0.5), ((bl, f1, f2), 0.68), ((bl, tl, f1), 0.8)]
    for tri, t in facets:
        c.poly(list(tri), lambda x, y, t=t: pick(foil, t + 0.07 * math.sin(x * 0.9 + y * 0.6), x, y))
    c.line([f1, f2], "ffffff")
    c.line([tr, f1], "7f708a")
    c.line([r, f2], "9babb2")

    glyphs = [
        ["#.#", "###", "#.#", "#.#"],
        ["##.", "#.#", "##.", "#.."],
        [".#.", "###", ".#.", "#.#"],
        ["###", "..#", ".#.", "#.."],
        ["#..", "###", "..#", "###"],
        ["#.#", ".#.", "#.#", ".#."],
    ]
    ux, uy = (tr[0] - tl[0]) / 35.7, (tr[1] - tl[1]) / 35.7
    vx, vy = (bl[0] - tl[0]) / 35.4, (bl[1] - tl[1]) / 35.4
    placements = [(7, 8), (15, 8), (23, 8), (7, 17), (15, 17), (23, 17), (7, 26), (15, 26)]
    for i, (a, b) in enumerate(placements):
        ox, oy = int(round(tl[0] + ux * a + vx * b)), int(round(tl[1] + uy * a + vy * b))
        for gy, row in enumerate(glyphs[i % len(glyphs)]):
            for gx, cell in enumerate(row):
                if cell == "#" and c.opaque(ox + gx, oy + gy):
                    under = c.px[oy + gy][ox + gx]
                    c.dot(ox + gx, oy + gy, "4d65b4" if under in ("9babb2", "c7dcd0", "ffffff") else "8fd3ff")
    # Keyhole seal on the lower right.
    c.disc(42.5, 43.5, 5.0, "323353")
    c.disc(42.5, 43.5, 4.0, lambda x, y: pick(["4d65b4", "4d9be6"], 0.85 - 0.12 * (x + y - 80), x, y))
    c.rect(42, 41, 43, 42, "8fd3ff")
    c.rect(42, 43, 42, 45, "8fd3ff")
    c.outline("323353")
    return c


def material_glitched():
    """Frayed Filament: a coiled glowing filament whose end frays apart, sliced by glitches."""
    c = Canvas()
    wire = ["323353", "484a77", "4d65b4", "4d9be6", "8fd3ff"]
    ax, ay, bx, by = 13.0, 47.0, 43.0, 19.0
    dx, dy = bx - ax, by - ay
    length = math.hypot(dx, dy)
    ux, uy = dx / length, dy / length
    px, py = uy, -ux
    c.line([(ax, ay), (8, 53)], "484a77", width=2)
    c.line([(ax - 1, ay), (8, 52)], "4d65b4")
    samples = []
    for i in range(900):
        f = i / 899.0
        phi = 2 * math.pi * 4.25 * f
        samples.append((math.sin(phi), ax + dx * f + px * 7.5 * math.cos(phi), ay + dy * f + py * 7.5 * math.cos(phi)))
    for z, x, y in sorted(samples):
        t = 0.1 + 0.85 * (z + 1) / 2
        c.disc(x, y, 1.2 if z < 0 else 1.9, lambda X, Y, t=t: pick(wire, t, X, Y, dither=0.3))
        if z > 0.9:
            c.dot(int(x) - 1, int(y) - 1, "ffffff")
    for k, (angle, reach) in enumerate([(-105, 9), (-75, 11), (-48, 12), (-22, 10), (4, 8)]):
        a = math.radians(angle)
        ex, ey = bx + math.cos(a) * reach, by + math.sin(a) * reach
        bend = 1.5 if k % 2 else -1.5
        mx, my = (bx + ex) / 2 - math.sin(a) * bend, (by + ey) / 2 + math.cos(a) * bend
        c.line([(bx, by), (mx, my), (ex, ey)], "8fd3ff")
        c.dot(int(round(ex)), int(round(ey)), "ffffff")
    c.outline("2e222f")
    c.shift_rows(25, 27, 3)
    c.shift_rows(38, 39, -2)
    c.fringe_rows(25, 27, "f04f78", "30e1b9")
    c.fringe_rows(38, 39, "f04f78", "30e1b9")
    return c


def material_staked():
    """Anchor Fiber: a coiled hank of braided rope with a frayed tail."""
    c = Canvas()
    rope = ["374e4a", "547e64", "92a984", "b2ba90"]

    def braided(t, phase, x, y):
        braid = phase % 1.0
        if braid < 0.2:
            t -= 0.32
        elif braid < 0.32:
            t += 0.1
        return pick(rope, t, x, y)

    def ring(cx, cy, rx, ry, hw, strands, bias):
        def sample(x, y):
            gx, gy = x + 0.5 - cx, y + 0.5 - cy
            rho = math.hypot(gx / rx, gy / ry)
            dist = math.hypot(gx, gy)
            if rho == 0 or dist == 0:
                return None
            v = (dist - dist / rho) / hw
            return (v, math.atan2(gy / ry, gx / rx), gx / dist, gy / dist) if abs(v) <= 1 else None

        def color(x, y):
            v, theta, nx, ny = sample(x, y)
            t = lambert(*norm3(nx * v, ny * v, math.sqrt(max(0.0, 1 - v * v)))) + bias
            return braided(t, theta / (2 * math.pi) * strands + v * 0.55, x, y)

        c.paint(c.where(lambda x, y: sample(x, y) is not None), color)

    def tube(a, b, hw):
        ax, ay = a
        dx, dy = b[0] - ax, b[1] - ay
        length = math.hypot(dx, dy)
        ux, uy = dx / length, dy / length
        px, py = -uy, ux

        def sample(x, y):
            rx, ry = x + 0.5 - ax, y + 0.5 - ay
            s = rx * ux + ry * uy
            v = (rx * px + ry * py) / hw
            return (s, v) if 0 <= s <= length and abs(v) <= 1 else None

        def color(x, y):
            s, v = sample(x, y)
            t = lambert(*norm3(px * v, py * v, math.sqrt(max(0.0, 1 - v * v))))
            return braided(t, s * 0.35 + v * 0.55, x, y)

        c.paint(c.where(lambda x, y: sample(x, y) is not None), color)

    ring(30, 25, 17, 11, 5.0, 20, -0.12)
    tube((44, 40), (54, 55), 3.6)
    ring(33, 34, 18, 12, 5.5, 22, 0.0)
    c.outline("313638")
    for end, col in [((58, 60), "b2ba90"), ((55, 61), "92a984"), ((52, 59), "b2ba90"), ((59, 57), "92a984")]:
        c.line([(54, 56), end], col)
    return c


def material_forked():
    """Split Quill: a pale feather quill whose vane splits in two at the tip."""
    c = Canvas()
    vane = ["676633", "a2a947", "d5e04b", "fbff86"]
    ax, ay, bx, by = 13.0, 55.0, 51.0, 9.0
    dx, dy = bx - ax, by - ay
    length = math.hypot(dx, dy)
    ux, uy = dx / length, dy / length
    px, py = uy, -ux  # toward the upper left
    s0 = 0.27

    def axis(s):
        bend = 2.2 * math.sin(math.pi * s)
        return ax + dx * s + px * bend, ay + dy * s + py * bend

    def half_width(s):
        k = (s - s0) / (1.0 - s0)
        return 9.0 * max(0.0, math.sin(math.pi * min(1.0, max(0.0, k)))) ** 0.55 if 0 <= k <= 1 else 0.0

    def sample(x, y):
        s = ((x + 0.5 - ax) * ux + (y + 0.5 - ay) * uy) / length
        if not s0 <= s <= 1.0:
            return None
        w = half_width(s)
        if w <= 0.4:
            return None
        cx, cy = axis(s)
        v = ((x + 0.5 - cx) * px + (y + 0.5 - cy) * py) / w
        if abs(v) > 1:
            return None
        if s > 0.74 and abs(v) < (s - 0.74) / 0.26 * 0.75:
            return None  # the fork
        return s, v

    def feather(x, y):
        s, v = sample(x, y)
        t = 0.66 + 0.3 * v
        if (s * length * 0.42 - abs(v) * 2.6) % 1.0 < 0.22:
            t -= 0.25
        if abs(v) > 0.85:
            t -= 0.12
        return pick(vane, t, x, y, dither=0.4)

    c.paint(c.where(lambda x, y: sample(x, y) is not None), feather)
    shaft = [axis(i / 40.0 * 0.74) for i in range(2, 41)]
    c.line(shaft, "c7dcd0")
    calamus = [axis(i / 20.0 * s0) for i in range(1, 21)]
    c.line(calamus, "9babb2", width=3)
    c.line([(x - 1, y - 1) for x, y in calamus], "ffffff")
    c.line([axis(0.0), axis(0.04)], "3e3546", width=2)
    c.outline("4c3e24")
    return c


MATERIALS = {
    "glitched": material_glitched,
    "gas": material_gas,
    "encrypted": material_encrypted,
    "shard": material_shard,
    "burned": material_burned,
    "mined": material_mined,
    "staked": material_staked,
    "forked": material_forked,
}

# Grades -------------------------------------------------------------------------------------------------------------

# Light, mid, dark and outline inks; mid matches the screen ink in EquipmentPresentationCatalogSO.
GRADES = {
    "raw": ("c7dcd0", "9babb2", "625565", "2e222f"),
    "refined": ("91db69", "1ebc73", "239063", "165a4c"),
    "pristine": ("8fd3ff", "4d9be6", "4d65b4", "323353"),
    "resonant": ("eaaded", "a884f3", "905ea9", "45293f"),
}


def grade_overlay(grade):
    """Drawn over a material portrait on the same 64x64 grid, in the corners where portraits stay clear. It grows
    with the grade: rough, chipped corner marks (raw), a clean frame (refined), the frame with sparkles (pristine),
    and all of that inside a ring (resonant)."""
    light, mid, dark, ink = GRADES[grade]
    c = Canvas()
    if grade == "raw":
        for right in (False, True):
            for bottom in (False, True):
                def X(v):
                    return 63 - v if right else v

                def Y(v):
                    return 63 - v if bottom else v

                for v in (2, 3, 4, 6, 7):
                    c.dot(X(v), Y(2), mid)
                for v in (3, 5, 6):
                    c.dot(X(2), Y(v), mid)
                c.dot(X(2), Y(2), light)
                c.dot(X(7), Y(2), dark)
        c.outline(ink)
        return c
    for right in (False, True):
        for bottom in (False, True):
            def X(v):
                return 63 - v if right else v

            def Y(v):
                return 63 - v if bottom else v

            c.rect(X(2), Y(2), X(11), Y(3), mid)
            c.rect(X(2), Y(2), X(3), Y(11), mid)
            c.rect(X(2), Y(2), X(11), Y(2), light)
            c.rect(X(2), Y(2), X(2), Y(11), light)
    if grade in ("pristine", "resonant"):
        for x, y in [(53, 13), (10, 51), (57, 44)]:
            c.sparkle(x, y, "ffffff", light, reach=2)
            c.dot(x - 1, y - 1, mid)
            c.dot(x + 1, y + 1, mid)
    c.outline(ink)
    if grade == "resonant":
        for x, y in c.where(lambda x, y: abs(math.hypot(x + 0.5 - 32, y + 0.5 - 32) - 29.5) < 0.55):
            angle = math.degrees(math.atan2(y + 0.5 - 32, x + 0.5 - 32)) % 360
            if int(angle // 7.5) % 2 == 0 and c.px[y][x] is None:
                c.dot(x, y, light if int(angle // 45) % 2 == 0 else mid)
    return c


def grade_pip():
    """One pip per grade step (raw 1 ... resonant 4). White so the UI can tint it with the grade ink."""
    c = Canvas(9)
    for y in range(9):
        for x in range(9):
            d = abs(x - 4) + abs(y - 4)
            if d <= 3:
                c.px[y][x] = "ffffff" if (x - 4) + (y - 4) <= 0 else "c7dcd0"
            elif d == 4:
                c.px[y][x] = "2e222f"
    return c


# Items --------------------------------------------------------------------------------------------------------------

def item_big_brain_book():
    """Momo's Big Brain Book: a chunky, well-thumbed purple field guide with a brain on the cover."""
    c = Canvas()
    cover = ["45293f", "6b3e75", "905ea9", "a884f3"]
    pages = ["9babb2", "c7dcd0", "ffffff"]
    brain = ["a24b6f", "cf657f", "ed8099", "f68181", "fca790"]
    c.poly([(49, 13), (51, 14), (56, 49), (54, 48)], "45293f")
    c.poly([(26, 54), (54, 48), (56, 49), (28, 56)], "45293f")
    c.poly([(45, 10), (49, 13), (54, 48), (50, 46)],
           lambda x, y: pick(pages, 0.75 - (0.45 if (x - 45) % 2 == 0 else 0.0), x, y))
    c.poly([(22, 51), (50, 46), (54, 48), (26, 54)],
           lambda x, y: pick(pages, 0.7 - (0.4 if (y - 46) % 2 == 0 else 0.0), x, y))
    for (x0, y0), col in [((50, 18), "1ebc73"), ((51, 27), "f9c22b"), ((52, 36), "4d9be6")]:
        c.rect(x0, y0, x0 + 4, y0 + 2, col)
    c.poly([(11, 17), (17, 14), (22, 51), (16, 54)], lambda x, y: pick(cover, 0.42 - 0.004 * y, x, y))
    c.line([(12, 22), (18, 20)], "fbb954")
    c.line([(15, 48), (21, 46)], "fbb954")
    c.poly([(17, 14), (45, 10), (50, 46), (22, 51)],
           lambda x, y: pick(cover, 0.86 - 0.0085 * ((x - 17) + (y - 10)), x, y))
    c.line([(20, 17), (42, 14), (46, 43), (24, 47), (20, 17)], "a884f3")
    c.disc(29.0, 31.0, 6.5, lambda x, y: pick(brain, lambert(*norm3((x - 29) / 7.0, (y - 31) / 7.0, 0.7)), x, y))
    c.disc(37.5, 30.0, 6.5, lambda x, y: pick(brain, lambert(*norm3((x - 37.5) / 7.0, (y - 30) / 7.0, 0.7)), x, y))
    for squiggle in ([(25, 29), (27, 27), (29, 29)], [(35, 27), (37, 26), (39, 28)], [(26, 34), (28, 32), (30, 34)],
                     [(36, 33), (38, 31), (40, 33)], [(33, 25), (33, 36)]):
        c.line(squiggle, "a24b6f")
    c.dot(26, 27, "fca790")
    c.dot(35, 26, "fca790")
    c.poly([(36, 50), (39, 49), (40, 58), (38, 56), (36, 58)], "e83b3b")
    c.line([(39, 50), (40, 57)], "ae2334")
    c.outline("2e222f")
    return c


# Output -------------------------------------------------------------------------------------------------------------

def targets():
    out = {}
    for family, draw in MATERIALS.items():
        out["material_" + family] = (INVENTORY + "/Materials/material_" + family + ".png", draw)
    for grade in GRADES:
        out["grade_" + grade] = (INVENTORY + "/Materials/Grades/grade_" + grade + ".png",
                                 lambda grade=grade: grade_overlay(grade))
    out["grade_pip"] = (INVENTORY + "/Materials/Grades/grade_pip.png", grade_pip)
    out["big_brain_book"] = (INVENTORY + "/Items/big_brain_book.png", item_big_brain_book)
    return out


def write_meta(root, png):
    meta = png.with_name(png.name + ".meta")
    if meta.exists():
        return False
    raw = (root / (META_TEMPLATE + ".meta")).read_bytes()
    newline = "\r\n" if b"\r\n" in raw else "\n"
    text = raw.decode("utf-8").replace("\r\n", "\n")
    text = re.sub(r"(?m)^guid: [0-9a-f]{32}$", "guid: " + uuid.uuid4().hex, text, count=1)
    text = re.sub(r"(?ms)^  internalIDToNameTable:\n.*?(?=^  externalObjects:)", "  internalIDToNameTable: []\n", text)
    text = re.sub(r"(?ms)^    sprites:\n.*?(?=^    outline: \[\]$)", "    sprites: []\n", text)
    text = re.sub(r"(?m)^    spriteID: [0-9a-f]{32}$", "    spriteID: " + uuid.uuid4().hex, text, count=1)
    meta.write_text(text, encoding="utf-8", newline=newline)
    return True


def preview(images, path):
    scale, pad = 4, 8
    names = list(images)
    width = len(names) * (64 * scale + pad) + pad
    sheet = Image.new("RGBA", (width, 2 * (64 * scale + pad) + pad), (46, 34, 47, 255))
    sheet.paste((199, 220, 208, 255), (0, 64 * scale + 2 * pad, width, sheet.height))
    for i, name in enumerate(names):
        img = images[name]
        big = img.resize((img.width * scale, img.height * scale), Image.NEAREST)
        x = pad + i * (64 * scale + pad)
        sheet.alpha_composite(big, (x, pad))
        sheet.alpha_composite(big, (x, 64 * scale + 3 * pad))
    sheet.save(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--root", type=Path, default=ROOT, help="Unity project root")
    parser.add_argument("--only", default="", help="comma-separated names, e.g. material_gas,grade_pip")
    parser.add_argument("--preview", type=Path, help="also write a 4x contact sheet here")
    parser.add_argument("--no-write", action="store_true", help="draw and preview without touching Assets")
    args = parser.parse_args()
    chosen = {n for n in args.only.split(",") if n}
    all_targets = targets()
    unknown = chosen - set(all_targets)
    if unknown:
        parser.error("unknown names: " + ", ".join(sorted(unknown)))
    images = {}
    for name, (rel, draw) in all_targets.items():
        if chosen and name not in chosen:
            continue
        img = draw().image()
        images[name] = img
        if args.no_write:
            continue
        png = args.root / rel
        png.parent.mkdir(parents=True, exist_ok=True)
        img.save(png)
        print(("wrote " + rel) + (" (+ meta)" if write_meta(args.root, png) else ""))
    if args.preview:
        preview(images, args.preview)
        print("preview", args.preview)


if __name__ == "__main__":
    main()
