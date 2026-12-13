#!/usr/bin/env python3
"""Draws the sprite sets for the 15 Loomville / Link1 tip NPCs.

Each character gets the same 35 frames the other NPCs use, as 24x24 PNGs:
  <prefix>_idle_<dir>1..4, <prefix>_walk_<dir>1..4 for down / left / right / up,
  and <prefix>_blink_down / _left / _right.
Every pixel comes from the project palette (Resurrect 64). Proportions and the
animation scheme follow the existing NPC sprites (Bert was the measured reference).

    python AgentScripts/tip_npc_sprites.py --out Assets/Sprites/NPCs [--sheet DIR] [--only Name ...]
"""
import argparse
import os

from PIL import Image

W = H = 24
CX = 12            # front and back views span [CX - w/2, CX + w/2 - 1]
SIDE_CX = 13       # left-facing views sit one pixel further back, as Bert's do
SHADOW = "3e3546"
EYE = "2e222f"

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


class Ramp:
    """Four tones of one material: outline, shade, base, light."""

    def __init__(self, o, s, b, l):
        for c in (o, s, b, l):
            assert c in PALETTE, c
        self.O, self.S, self.B, self.L = o, s, b, l


RAMPS = {
    # skin
    "peach": Ramp("cf657f", "f68181", "fca790", "fdcbb0"),
    "tan": Ramp("9e4539", "cd683d", "e6904e", "fbb954"),
    "umber": Ramp("45293f", "7a3045", "9e4539", "cd683d"),
    "pale": Ramp("625565", "7f708a", "9babb2", "c7dcd0"),
    # cloth, hair, props
    "red": Ramp("6e2727", "b33831", "ea4f36", "f57d4a"),
    "rust": Ramp("6e2727", "9e4539", "cd683d", "e6904e"),
    "amber": Ramp("9e4539", "cd683d", "f79617", "f9c22b"),
    "yellow": Ramp("cd683d", "f79617", "f9c22b", "fbff86"),
    "olive": Ramp("4c3e24", "676633", "a2a947", "d5e04b"),
    "green": Ramp("165a4c", "239063", "1ebc73", "91db69"),
    "sage": Ramp("313638", "374e4a", "547e64", "92a984"),
    "teal": Ramp("0b5e65", "0b8a8f", "0eaf9b", "30e1b9"),
    "navy": Ramp("2e222f", "323353", "484a77", "4d65b4"),
    "blue": Ramp("323353", "484a77", "4d65b4", "4d9be6"),
    "sky": Ramp("484a77", "4d65b4", "4d9be6", "8fd3ff"),
    "purple": Ramp("45293f", "6b3e75", "905ea9", "a884f3"),
    "lilac": Ramp("6b3e75", "905ea9", "a884f3", "eaaded"),
    "wine": Ramp("45293f", "753c54", "a24b6f", "cf657f"),
    "pink": Ramp("831c5d", "c32454", "f04f78", "f68181"),
    "grey": Ramp("3e3546", "625565", "7f708a", "9babb2"),
    "white": Ramp("7f708a", "9babb2", "c7dcd0", "ffffff"),
    "dark": Ramp("2e222f", "3e3546", "625565", "7f708a"),
    "brown": Ramp("45293f", "7a3045", "9e4539", "cd683d"),
    "tanned": Ramp("694f62", "966c6c", "ab947a", "c7dcd0"),
    "straw": Ramp("9e4539", "e6904e", "fbb954", "fbff86"),
}


class Grid:
    def __init__(self):
        self.p = {}

    def set(self, x, y, c):
        if c is not None and 0 <= x < W and 0 <= y < H:
            assert c in PALETTE, c
            self.p[(x, y)] = c

    def get(self, x, y):
        return self.p.get((x, y))

    def clear(self, x, y):
        self.p.pop((x, y), None)

    def hline(self, x0, x1, y, c):
        for x in range(x0, x1 + 1):
            self.set(x, y, c)

    def vline(self, x, y0, y1, c):
        for y in range(y0, y1 + 1):
            self.set(x, y, c)

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            self.hline(x0, x1, y, c)

    def flipped(self):
        g = Grid()
        g.p = {(W - 1 - x, y): c for (x, y), c in self.p.items()}
        return g

    def image(self):
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        for (x, y), c in self.p.items():
            im.putpixel((x, y), tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) + (255,))
        return im


def neigh4(c):
    x, y = c
    return ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))


def dilate(cells, n):
    out = set(cells)
    for _ in range(n):
        out |= {m for c in out for m in neigh4(c)}
    return out


def paint_mask(g, cells, ramp, body=(), highlight=True):
    """Fills a shape: outline where it meets empty space, shade where it meets `body`,
    base inside, and a light band just under its top edge on the left."""
    cells = set(cells)
    if not cells:
        return
    body = set(body)
    for c in cells:
        outside = [n for n in neigh4(c) if n not in cells]
        if not outside:
            col = ramp.B
        elif all(n in body for n in outside):
            col = ramp.S
        else:
            col = ramp.O
        g.set(c[0], c[1], col)
    if not highlight:
        return
    xs = sorted({x for x, _ in cells})
    x_lo, width = xs[0], xs[-1] - xs[0] + 1
    for x in xs:
        if not (x_lo + 2 <= x <= x_lo + int(width * 0.6)):
            continue
        top = min(y for cx, y in cells if cx == x)
        for depth in (1, 2) if (x - x_lo) % 3 else (1,):
            c = (x, top + depth)
            if c in cells and all(n in cells for n in neigh4(c)):
                g.set(c[0], c[1], ramp.L)


# --------------------------------------------------------------------------
# Character description and per-frame geometry


class Spec:
    def __init__(self, name, folder, prefix, **kw):
        self.name, self.folder, self.prefix = name, folder, prefix
        self.skin = "peach"
        self.head_w, self.head_h = 14, 11
        self.torso_w, self.torso_h, self.arm_w, self.leg_h = 10, 7, 3, 1
        self.top, self.pants, self.shoes = "red", "blue", "white"
        self.sleeves = "long"          # long | short | none
        self.robe = False              # garment reaches the ground, no legs
        self.face = {}
        self.behind = self.clothes = self.headgear = self.held = None
        self.__dict__.update(kw)


class Geo:
    def __init__(self, spec, view, head_dy=0, dx=0, legs="stand", arm_dx=0, lift=(0, 0), facing="left"):
        s = self
        s.spec, s.view, s.legs, s.arm_dx, s.lift, s.facing = spec, view, legs, arm_dx, lift, facing
        s.hw, s.hh = spec.head_w, spec.head_h
        s.tw, s.th, s.aw, s.lh = spec.torso_w, spec.torso_h, spec.arm_w, spec.leg_h
        s.base_y = H - (s.hh + s.th + 1 + s.lh + 2)
        s.dx = dx
        s.cx = (SIDE_CX if view == "side" else CX) + dx
        s.hx0 = s.cx - s.hw // 2
        s.hx1 = s.hx0 + s.hw - 1
        s.hy0 = s.base_y + head_dy
        s.hy1 = s.hy0 + s.hh - 1
        s.eye_y = s.hy0 + s.hh - 4
        s.ty0 = s.base_y + s.hh
        s.ty1 = s.ty0 + s.th - 1
        s.tx0 = s.cx - s.tw // 2
        s.tx1 = s.tx0 + s.tw - 1
        s.belt_y = s.ty1 + 1
        s.leg_y0 = s.belt_y + 1
        s.shoe_y = s.leg_y0 + s.lh
        s.hand_rows = 3 if s.th >= 7 else 2
        s.head = side_head_mask(s) if view == "side" else front_head_mask(s)
        # Side view: the single visible arm, including its outline columns.
        s.sax0 = s.tx0 + (s.tw - (s.aw + 2)) // 2 + arm_dx
        s.sax1 = s.sax0 + s.aw + 1

    @property
    def front(self):
        return self.view == "down"

    def eyes(self):
        """Front view eye spans: ((x0, x1), (x0, x1))."""
        f = self.spec.face
        gap, ew = f.get("eye_gap", 4), f.get("eye_w", 2)
        lx1 = self.cx - gap // 2 - 1
        rx0 = self.cx + gap // 2
        return (lx1 - ew + 1, lx1), (rx0, rx0 + ew - 1)

    def hand(self, which):
        """Front/back view: (x of the hand's middle column, y of its lowest row)."""
        x = self.tx0 - (self.aw + 1) // 2 if which == "l" else self.tx1 + (self.aw + 1) // 2
        return x, self.ty1 - self.lift[0 if which == "l" else 1]

    def side_hand(self):
        return (self.sax0 + self.sax1) // 2, self.ty1


def front_head_mask(G):
    top = G.spec.__dict__.get("head_top", (4, 2, 1) if G.hw >= 14 else (3, 2, 1))
    bottom = G.spec.__dict__.get("head_bottom", (3, 1))
    cells = set()
    for r in range(G.hh):
        inset = top[r] if r < len(top) else 0
        rb = G.hh - 1 - r
        if rb < len(bottom):
            inset = max(inset, bottom[rb])
        for x in range(G.hx0 + inset, G.hx1 - inset + 1):
            cells.add((x, G.hy0 + r))
    return cells


def side_head_mask(G):
    top_l, top_r = (4, 2, 1), (3, 2, 1)
    bot_l, bot_r = (1, 0), (3, 1)
    cells = set()
    for r in range(G.hh):
        li = top_l[r] if r < len(top_l) else 0
        ri = top_r[r] if r < len(top_r) else 0
        rb = G.hh - 1 - r
        if rb < len(bot_l):
            li = max(li, bot_l[rb])
        if rb < len(bot_r):
            ri = max(ri, bot_r[rb])
        for x in range(G.hx0 + li, G.hx1 - ri + 1):
            cells.add((x, G.hy0 + r))
    return cells


# --------------------------------------------------------------------------
# Body


def draw_legs_front(g, G):
    spec = G.spec
    P, SH = RAMPS[spec.pants], RAMPS[spec.shoes]
    lw = G.tw // 2
    spans = ((CX - 1 - lw, CX - 2, "l"), (CX + 1, CX + lw, "r"))
    g.hline(spans[0][0] + 1, spans[1][1] - 1, G.belt_y, P.O)
    g.set(spans[0][0] + 1, G.belt_y, P.S)
    g.set(spans[1][1] - 1, G.belt_y, P.S)
    for x0, x1, which in spans:
        lifted = (G.legs == "L" and which == "l") or (G.legs == "R" and which == "r")
        rows = G.lh - (1 if lifted else 0)
        for r in range(rows):
            y = G.leg_y0 + r
            g.hline(x0, x1, y, P.B)
            g.set(x1 - 1 if which == "l" else x0 + 1, y, P.S)
            g.set(x0, y, P.O)
            g.set(x1, y, P.O)
        y = G.leg_y0 + rows
        g.hline(x0, x1, y, SH.B)
        g.set((x0 + x1) // 2, y, SH.L)
        g.set(x0, y, SH.O)
        g.set(x1, y, SH.O)
        g.hline(x0 + 1, x1 - 1, y + 1, SHADOW)


def draw_robe_front(g, G):
    C = RAMPS[G.spec.top]
    x0, x1 = G.tx0 - G.dx - 1, G.tx1 - G.dx + 1
    sway = {"L": -1, "R": 1}.get(G.legs, 0)
    for y in range(G.belt_y, G.shoe_y + 1):
        g.hline(x0, x1, y, C.B)
        g.hline(x0 + 4, x1 - 4, y, C.L)
        g.set(x0 + 2, y, C.S)
        g.set(x1 - 2, y, C.S)
        g.set(x0, y, C.O)
        g.set(x1, y, C.O)
    g.hline(x0 + sway, x1 + sway, G.shoe_y, C.S)
    g.set(x0 + sway, G.shoe_y, C.O)
    g.set(x1 + sway, G.shoe_y, C.O)
    SH = RAMPS[G.spec.shoes]
    if G.legs == "L":
        g.hline(CX - 4, CX - 2, G.shoe_y, SH.B)
    elif G.legs == "R":
        g.hline(CX + 1, CX + 3, G.shoe_y, SH.B)
    g.hline(x0 + 1, x1 - 1, G.shoe_y + 1, SHADOW)


def draw_torso_front(g, G):
    C = RAMPS[G.spec.top]
    hand_y0 = G.ty1 - G.hand_rows + 1
    for y in range(G.ty0, G.ty1 + 1):
        g.hline(G.tx0, G.tx1, y, C.B)
        edge = C.O if y >= hand_y0 else C.S
        g.set(G.tx0, y, edge)
        g.set(G.tx1, y, edge)
    g.hline(G.tx0 + 1, G.tx1 - 1, G.ty0, C.S)
    inset = 3 if G.tw >= 10 else 2
    if G.front:
        g.rect(G.tx0 + inset, G.ty0 + 2, G.tx1 - inset, G.ty1 - 1, C.L)
    else:
        g.rect(G.tx0 + inset, G.ty0 + 2, G.tx1 - inset, G.ty0 + 3, C.L)
    g.set(G.tx0 + 1, G.ty1, C.O)
    g.set(G.tx1 - 1, G.ty1, C.O)


def draw_arm_front(g, G, which):
    spec = G.spec
    C, SK = RAMPS[spec.top], RAMPS[spec.skin]
    aw = G.aw
    lift = G.lift[0 if which == "l" else 1]
    # Columns from the outside of the body inwards.
    cols = [G.tx0 - aw + i for i in range(aw)] if which == "l" else [G.tx1 + aw - i for i in range(aw)]
    bottom = G.ty1 - lift
    hand_top = bottom - G.hand_rows + 1
    if spec.sleeves == "long":
        cuff = hand_top - 1
    elif spec.sleeves == "short":
        cuff = G.ty0 + 2
    else:
        cuff = G.ty0
    g.set(cols[-1], G.ty0, C.S if spec.sleeves != "none" else SK.S)
    if aw >= 3:
        g.set(cols[-2], G.ty0, C.O if spec.sleeves != "none" else SK.O)
    for y in range(G.ty0 + 1, bottom + 1):
        if y < cuff and spec.sleeves != "none":
            tones = [C.B, C.L, C.B] if aw >= 3 else [C.B, C.L]
        elif y == cuff and spec.sleeves != "none":
            tones = [C.O, C.B, C.O] if aw >= 3 else [C.O, C.B]
        elif y == bottom:
            tones = [SK.O, SK.B, SK.O] if aw >= 3 else [SK.O, SK.B]
        else:
            tones = [SK.O, SK.L, SK.B] if aw >= 3 else [SK.O, SK.L]
        for x, t in zip(cols, tones):
            g.set(x, y, t)
    if not lift and not spec.robe:
        g.set(cols[-2] if aw >= 3 else cols[0], G.belt_y, SK.O)


def draw_legs_side(g, G):
    spec = G.spec
    P, SH = RAMPS[spec.pants], RAMPS[spec.shoes]
    x0, x1 = G.tx0, G.tx1
    stride = G.legs in ("A", "B")
    g.hline(x0 + 1, x1, G.belt_y, P.B)
    g.set(x0 + 1, G.belt_y, P.O)
    g.set(x1, G.belt_y, P.O)
    lx0, lx1 = (x0 + 1, x1 - 1) if stride else (x0 + 2, x1 - 1)
    for r in range(G.lh):
        y = G.leg_y0 + r
        g.hline(lx0, lx1, y, P.B)
        g.set(lx0 + 1, y, P.L)
        g.set(lx0, y, P.O)
        g.set(lx1, y, P.O)
        if stride and r == G.lh - 1:
            g.set((lx0 + lx1) // 2, y, P.O)
    y = G.shoe_y
    if stride:
        mid = (x0 + x1 + 1) // 2
        back_first = G.legs == "B"
        for a, b in ((x0 + 1, mid - 1), (mid, x1 - 1)):
            g.hline(a, b, y, SH.B)
            g.set(a + 1, y, SH.L)
            g.set(a, y, SH.O)
            g.set(b, y, SH.O)
        if back_first:
            g.hline(mid, x1 - 1, y, SH.S)
            g.set(mid, y, SH.O)
            g.set(x1 - 1, y, SH.O)
        g.hline(x0 + 2, x1 - 2, y + 1, SHADOW)
    else:
        sx0 = (x0 + x1) // 2 - 2
        g.hline(sx0, sx0 + 4, y, SH.B)
        g.set(sx0 + 1, y, SH.L)
        g.set(sx0, y, SH.O)
        g.set(sx0 + 4, y, SH.O)
        g.hline(sx0 + 1, sx0 + 3, y + 1, SHADOW)


def draw_robe_side(g, G):
    C = RAMPS[G.spec.top]
    x0, x1 = G.tx0, G.tx1 + 1
    stride = G.legs in ("A", "B")
    for y in range(G.belt_y, G.shoe_y + 1):
        g.hline(x0, x1, y, C.B)
        g.set(x0 + 2, y, C.L)
        g.set(x1 - 2, y, C.S)
        g.set(x0, y, C.O)
        g.set(x1, y, C.O)
    sway = -1 if G.legs == "A" else (1 if G.legs == "B" else 0)
    g.hline(x0 + sway, x1 + sway, G.shoe_y, C.S)
    g.set(x0 + sway, G.shoe_y, C.O)
    g.set(x1 + sway, G.shoe_y, C.O)
    if stride:
        SH = RAMPS[G.spec.shoes]
        g.hline(x0 - 1, x0 + 1, G.shoe_y, SH.B) if G.legs == "A" else g.hline(x0 + 1, x0 + 3, G.shoe_y, SH.B)
    g.hline(x0 + 1, x1 - 1, G.shoe_y + 1, SHADOW)


def draw_torso_side(g, G):
    C = RAMPS[G.spec.top]
    for y in range(G.ty0, G.ty1 + 1):
        g.hline(G.tx0, G.tx1, y, C.B)
        g.set(G.tx0 + 1, y, C.L)
        g.set(G.tx1 - 1, y, C.S)
        g.set(G.tx0, y, C.O)
        g.set(G.tx1, y, C.O)
    g.hline(G.tx0 + 1, G.tx1 - 1, G.ty0, C.S)


def draw_arm_side(g, G):
    spec = G.spec
    C, SK = RAMPS[spec.top], RAMPS[spec.skin]
    x0, x1 = G.sax0, G.sax1
    hand_top = G.ty1 - G.hand_rows + 1
    if spec.sleeves == "long":
        cuff = hand_top - 1
    elif spec.sleeves == "short":
        cuff = G.ty0 + 2
    else:
        cuff = G.ty0
    for y in range(G.ty0 + 1, G.ty1 + 1):
        if y <= cuff and spec.sleeves != "none":
            g.hline(x0 + 1, x1 - 1, y, C.L if y < cuff else C.B)
            g.set(x0, y, C.S if y < cuff else C.O)
            g.set(x1, y, C.S if y < cuff else C.O)
        else:
            g.hline(x0 + 1, x1 - 1, y, SK.L if y < G.ty1 else SK.B)
            g.set(x0, y, SK.O)
            g.set(x1, y, SK.O)
    g.set(x1 - 1, G.ty1, SK.S)
    if not spec.robe:
        g.hline(x0 + 1, x1 - 1, G.belt_y, SK.O)


# --------------------------------------------------------------------------
# Head and face


def draw_head(g, G):
    SK = RAMPS[G.spec.skin]
    head = G.head
    edge = {c for c in head if any(n not in head for n in neigh4(c))}
    ring = {c for c in head - edge if any(n in edge for n in neigh4(c))}
    for c in head:
        g.set(c[0], c[1], SK.O if c in edge else (SK.B if c in ring else SK.L))
    if G.view == "side":
        for (x, y) in head - edge:
            if x >= G.hx0 + int(G.hw * 0.62):
                g.set(x, y, SK.B)
        ex = G.hx0 + G.hw // 2
        g.set(ex, G.eye_y, SK.S)
        g.set(ex + 1, G.eye_y, SK.S)
        g.set(ex, G.eye_y + 1, SK.O)
        g.set(ex + 1, G.eye_y + 1, SK.S)
    else:
        for x in (G.hx0 - 1, G.hx1 + 1):
            g.set(x, G.eye_y, SK.O)
            g.set(x, G.eye_y + 1, SK.S)
            g.set(x, G.eye_y + 2, SK.O)


def draw_face_front(g, G, blink):
    f, SK = G.spec.face, RAMPS[G.spec.skin]
    ey = G.eye_y
    (lx0, lx1), (rx0, rx1) = G.eyes()
    eh = f.get("eye_h", 1)
    eye_col = SK.O if blink else f.get("eye_col", EYE)
    rows = range(ey, ey + 1) if blink else range(ey - eh + 1, ey + 1)
    for y in rows:
        g.hline(lx0, lx1, y, eye_col)
        g.hline(rx0, rx1, y, eye_col)
    g.set(lx0 - 1, ey, SK.S)
    g.set(rx1 + 1, ey, SK.S)
    if rx0 - lx1 > 3:
        g.set(lx1 + 1, ey, SK.S)
        g.set(rx0 - 1, ey, SK.S)

    mouth = f.get("mouth", "line")
    if mouth == "line":
        g.hline(G.cx - 1, G.cx, ey + 2, SK.O)
    elif mouth == "open":
        g.hline(G.cx - 1, G.cx, ey + 2, "6e2727")
    elif mouth == "frown":
        g.hline(G.cx - 1, G.cx, ey + 2, SK.O)
        g.set(G.cx - 2, ey + 3, SK.O)
        g.set(G.cx + 1, ey + 3, SK.O)
    elif mouth == "grin":
        g.hline(G.cx - 2, G.cx + 1, ey + 2, "ffffff")
        g.set(G.cx - 3, ey + 2, SK.O)
        g.set(G.cx + 2, ey + 2, SK.O)

    brows = f.get("brows")
    if brows:
        col = f.get("brow_col", SK.O)
        top = ey - eh
        if brows == "flat":
            g.hline(lx0, lx1, top, col)
            g.hline(rx0, rx1, top, col)
        elif brows == "angry":
            g.set(lx1, top, col), g.set(lx0, top - 1, col)
            g.set(rx0, top, col), g.set(rx1, top - 1, col)
        elif brows == "sad":
            g.set(lx0, top, col), g.set(lx1, top - 1, col)
            g.set(rx1, top, col), g.set(rx0, top - 1, col)
        elif brows == "bushy":
            g.hline(lx0 - 1, lx1, top, col)
            g.hline(rx0, rx1 + 1, top, col)

    if f.get("freckles"):
        g.set(lx0 - 1, ey + 1, SK.S), g.set(lx0 + 1, ey + 1, SK.S)
        g.set(rx1 + 1, ey + 1, SK.S), g.set(rx1 - 1, ey + 1, SK.S)
    if f.get("blush"):
        g.hline(lx0 - 1, lx0, ey + 1, f["blush"])
        g.hline(rx1, rx1 + 1, ey + 1, f["blush"])
    if f.get("bags"):
        g.hline(lx0, lx1, ey + 1, f["bags"])
        g.hline(rx0, rx1, ey + 1, f["bags"])
    glasses = f.get("glasses")
    if glasses:
        frame, lens = glasses
        for a, b in ((lx0, lx1), (rx0, rx1)):
            g.hline(a - 1, b + 1, ey - 1, frame)
            if not f.get("half_rim"):
                g.hline(a - 1, b + 1, ey + 1, frame)
                g.set(a - 1, ey, frame)
                g.set(b + 1, ey, frame)
            if not blink:
                g.set(a, ey, lens)
        g.hline(lx1 + 1, rx0 - 1, ey - 1 if f.get("half_rim") else ey, frame)
    if f.get("patch"):
        # One covered eye and a thin strap running up into the hair on each side.
        g.rect(rx0, ey - 1, rx1, ey, EYE)
        g.set(rx0 - 1, ey - 1, EYE), g.set(rx1 + 1, ey - 1, EYE)
        g.set(rx0 - 2, ey - 2, SHADOW), g.set(rx0 - 3, ey - 2, SHADOW), g.set(rx0 - 4, ey - 3, SHADOW)
        g.set(rx1 + 2, ey - 2, SHADOW)
    if f.get("monocle"):
        ring = f["monocle"]
        g.hline(rx0 - 1, rx1 + 1, ey - 1, ring)
        g.hline(rx0 - 1, rx1 + 1, ey + 1, ring)
        g.set(rx0 - 1, ey, ring), g.set(rx1 + 1, ey, ring)
        g.set(rx1 + 1, ey + 2, ring), g.set(rx1 + 2, ey + 3, ring)
    for dx, dy, col in f.get("marks", ()):
        g.set(G.cx + dx, ey + dy, col)
    stache = f.get("mustache")
    if stache:
        M = RAMPS[stache]
        half = f.get("mustache_w", 3)
        g.hline(G.cx - half, G.cx + half - 1, ey + 1, M.B)
        g.hline(G.cx - 1, G.cx, ey + 1, M.L)
        g.set(G.cx - half, ey + 2, M.S), g.set(G.cx + half - 1, ey + 2, M.S)
        g.hline(G.cx - half + 1, G.cx + half - 2, ey + 2, M.S if f.get("mustache_full") else None)
    beard = f.get("beard")
    if beard:
        cells = {c for c in G.head if c[1] >= ey + 1} | {(x, ey) for x in (G.hx0, G.hx1)}
        paint_mask(g, cells, RAMPS[beard], body=G.head, highlight=False)
        if not blink:
            g.hline(G.cx - 1, G.cx, ey + 2, RAMPS[beard].O)


def draw_face_side(g, G, blink):
    f, SK = G.spec.face, RAMPS[G.spec.skin]
    ey, x0 = G.eye_y, G.hx0
    eh = f.get("eye_h", 1)
    eye_col = SK.O if blink else f.get("eye_col", EYE)
    for y in (range(ey, ey + 1) if blink else range(ey - eh + 1, ey + 1)):
        g.hline(x0 + 1, x0 + 2, y, eye_col)
    g.set(x0 + 3, ey, SK.S)
    g.set(x0 - 1, ey + 1, SK.S)          # nose
    g.set(x0, ey + 2, SK.O)
    brows = f.get("brows")
    if brows:
        col = f.get("brow_col", SK.O)
        top = ey - eh
        if brows == "angry":
            g.set(x0 + 1, top, col), g.set(x0 + 2, top - 1, col)
        elif brows == "sad":
            g.set(x0 + 2, top, col), g.set(x0 + 1, top - 1, col)
        else:
            g.hline(x0 + 1, x0 + 2 + (brows == "bushy"), top, col)
    if f.get("freckles"):
        g.set(x0 + 2, ey + 1, SK.S), g.set(x0 + 4, ey + 1, SK.S)
    if f.get("blush"):
        g.hline(x0 + 2, x0 + 3, ey + 1, f["blush"])
    if f.get("bags"):
        g.hline(x0 + 1, x0 + 2, ey + 1, f["bags"])
    glasses = f.get("glasses")
    if glasses:
        frame, lens = glasses
        g.hline(x0, x0 + 3, ey - 1, frame)
        if not f.get("half_rim"):
            g.hline(x0, x0 + 3, ey + 1, frame)
            g.set(x0, ey, frame), g.set(x0 + 3, ey, frame)
        g.hline(x0 + 4, x0 + G.hw // 2, ey - 1 if f.get("half_rim") else ey, frame)
        if not blink:
            g.set(x0 + 1, ey, lens)
    if f.get("patch"):
        # The patch is on his left eye, so only the right-facing sprite shows it;
        # the left-facing one shows the strap alone.
        if G.facing == "right":
            g.rect(x0 + 1, ey - 1, x0 + 2, ey, EYE)
            g.set(x0, ey - 1, EYE), g.set(x0 + 3, ey - 1, EYE)
        g.set(x0 + 4, ey - 2, SHADOW), g.set(x0 + 5, ey - 2, SHADOW)
    if f.get("monocle"):
        ring = f["monocle"]
        g.hline(x0, x0 + 3, ey - 1, ring), g.hline(x0, x0 + 3, ey + 1, ring)
        g.set(x0, ey, ring), g.set(x0 + 3, ey, ring)
    for dx, dy, col in f.get("side_marks", ()):
        g.set(x0 + dx, ey + dy, col)
    stache = f.get("mustache")
    if stache:
        M = RAMPS[stache]
        g.hline(x0 - 1, x0 + 2, ey + 1, M.B)
        g.set(x0, ey + 1, M.L)
        g.set(x0 - 1, ey + 2, M.S), g.set(x0 + 2, ey + 2, M.S)
    beard = f.get("beard")
    if beard:
        cells = {c for c in G.head if c[1] >= ey + 1 and c[0] <= x0 + G.hw // 2}
        cells.add((x0 - 1, ey + 2))
        paint_mask(g, cells, RAMPS[beard], body=G.head, highlight=False)


# --------------------------------------------------------------------------
# Hair and hats


def cap_cells(G, top, sides=0, side_w=2, puff=0, fringe=(), back=None, tail=0, back_w=5):
    """Cells of a cap of hair or cloth over the head.

    top   rows of the head covered from its crown down (hairline)
    sides rows the side locks reach down to (front) or the back hair reaches (side view)
    puff  pixels the shape stands out beyond the skull
    fringe  extra depths, cycled across the brow, front view only
    back  rows covered in the back view (defaults to the whole head)
    tail  rows it continues below the head in the back view
    """
    head = G.head
    D = {c for c in dilate(head, puff) if c[1] <= G.hy1} if puff else set(head)
    y_top = G.hy0 + top
    cells = {c for c in D if c[1] < y_top}
    if G.view == "down":
        for y in range(y_top, G.hy0 + sides):
            row = sorted(x for x, cy in D if cy == y)
            cells |= {(x, y) for x in row[:side_w] + row[-side_w:]}
        for i, x in enumerate(range(G.hx0 + 1, G.hx1)):
            for d in range(fringe[i % len(fringe)] if fringe else 0):
                if (x, y_top + d) in head:
                    cells.add((x, y_top + d))
    elif G.view == "up":
        rows = G.hh if back is None else back
        cells = {c for c in D if c[1] < G.hy0 + rows}
        for r in range(1, tail + 1):
            inset = 1 + r // 2
            cells |= {(x, G.hy1 + r) for x in range(G.hx0 + inset - puff, G.hx1 - inset + puff + 1)}
    else:
        for y in range(y_top, G.hy0 + max(sides, top)):
            row = sorted(x for x, cy in D if cy == y)
            cells |= {(x, y) for x in row if x > G.hx1 - back_w + puff}
        for i, x in enumerate(range(G.hx0 + 1, G.hx0 + 5)):
            for d in range(fringe[i % len(fringe)] if fringe else 0):
                if (x, y_top + d) in head:
                    cells.add((x, y_top + d))
    return cells


def hair(g, G, ramp, **kw):
    cells = cap_cells(G, **kw)
    paint_mask(g, cells, RAMPS[ramp], body=G.head)
    return cells


def spikes(g, G, cells, ramp, tip=None, step=2):
    """Breaks the top edge of a hair shape into spikes; optional coloured tips."""
    R = RAMPS[ramp]
    xs = sorted({x for x, _ in cells})
    for i, x in enumerate(xs[1:-1]):
        top = min(y for cx, y in cells if cx == x)
        if i % step == 0:
            g.set(x, top - 1, tip or R.O)
            g.set(x, top, tip or R.B)
        elif tip:
            g.set(x, top, R.O)


def blob(g, cx, cy, w, h, ramp, body=()):
    """Small rounded lump (bun, pigtail, pack): w x h with clipped corners."""
    cells = {(x, y) for x in range(cx, cx + w) for y in range(cy, cy + h)}
    if w >= 3 and h >= 3:
        cells -= {(cx, cy), (cx + w - 1, cy), (cx, cy + h - 1), (cx + w - 1, cy + h - 1)}
    paint_mask(g, cells, RAMPS[ramp], body=body, highlight=w >= 4)
    return cells


def brim_hat(g, G, ramp, sit, crown_h, crown_w, brim_w, band=None, brim_h=1, lean=0):
    """Crown plus brim. `sit` is the head row the brim rests on; the crown rises above it."""
    R = RAMPS[ramp]
    cx2 = G.hx0 + G.hx1 + 1        # twice the head's centre line
    brim_y = G.hy0 + sit
    for (x, y) in list(G.head):    # the hat hides the skull above its brim
        if y < brim_y:
            g.clear(x, y)
    for (x, y) in [k for k in g.p if k[1] < brim_y and G.hx0 - 3 <= k[0] <= G.hx1 + 3]:
        g.clear(x, y)
    c0 = (cx2 - crown_w) // 2 + lean
    c1 = c0 + crown_w - 1
    crown = {(x, y) for x in range(c0, c1 + 1) for y in range(brim_y - crown_h, brim_y)}
    crown -= {(c0, brim_y - crown_h), (c1, brim_y - crown_h)}
    paint_mask(g, crown, R)
    if band:
        g.hline(c0 + 1, c1 - 1, brim_y - 1, band)
    b0 = (cx2 - brim_w) // 2
    b1 = b0 + brim_w - 1
    if G.view == "side":
        b0 -= 1
        b1 -= 1
    for r in range(brim_h):
        y = brim_y + r
        g.hline(b0 + r, b1 - r, y, R.B if r == 0 else R.S)
        g.hline(b0 + r + 2, b0 + r + brim_w // 3, y, R.L if r == 0 else R.S)
        g.set(b0 + r, y, R.O)
        g.set(b1 - r, y, R.O)


# --------------------------------------------------------------------------
# Characters


def pruitt():
    def clothes(g, G):
        P = RAMPS["sage"]
        if G.view == "side":
            g.vline(G.tx0 + 2, G.ty0 + 1, G.ty1, P.B)
            g.rect(G.tx0 + 1, G.ty1 - 2, G.tx0 + 2, G.ty1, P.B)
            return
        for x in (G.tx0 + 2, G.tx1 - 2):
            g.vline(x, G.ty0 + 1, G.ty1, P.B)
        if G.front:
            g.rect(G.tx0 + 2, G.ty1 - 3, G.tx1 - 2, G.ty1, P.B)
            g.hline(G.tx0 + 3, G.tx1 - 3, G.ty1 - 3, P.L)
            g.set(G.tx0 + 2, G.ty1 - 3, "f9c22b"), g.set(G.tx1 - 2, G.ty1 - 3, "f9c22b")
        else:
            g.hline(G.tx0 + 2, G.tx1 - 2, G.ty1 - 1, P.B)
            g.hline(G.tx0 + 2, G.tx1 - 2, G.ty1, P.S)

    def headgear(g, G):
        hair(g, G, "white", top=3, sides=8, side_w=2, back=9, back_w=5)
        cap = cap_cells(G, top=3, puff=1, back=4)
        paint_mask(g, cap, RAMPS["olive"])
        R = RAMPS["olive"]
        if G.view == "down":
            g.hline(G.hx0 - 1, G.hx1 + 1, G.hy0 + 3, R.S)
            g.hline(G.hx0 + 1, G.hx1 - 1, G.hy0 + 4, R.O)
            g.set(G.hx0 - 1, G.hy0 + 3, R.O), g.set(G.hx1 + 1, G.hy0 + 3, R.O)
        elif G.view == "side":
            g.hline(G.hx0 - 3, G.hx0 + 4, G.hy0 + 3, R.S)
            g.hline(G.hx0 - 3, G.hx0 + 1, G.hy0 + 4, R.O)
            g.set(G.hx0 - 3, G.hy0 + 3, R.O)
        else:
            g.set(G.cx - 1, G.hy0, R.L), g.set(G.cx, G.hy0, R.L)

    return Spec("Pruitt", "Pruitt", "pruitt", top="tanned", pants="sage", shoes="brown",
                face=dict(mustache="white", mustache_w=4, mustache_full=True, brows="bushy", brow_col="c7dcd0",
                          mouth="none"),
                clothes=clothes, headgear=headgear)


def dot():
    def clothes(g, G):
        if G.front:
            g.set(G.cx - 1, G.ty0 + 2, "f9c22b"), g.set(G.cx, G.ty0 + 2, "fbff86")
            g.set(G.cx, G.ty0 + 3, "f9c22b"), g.set(G.cx - 1, G.ty0 + 3, "f79617")

    def headgear(g, G):
        hair(g, G, "yellow", top=3, sides=5, side_w=1, puff=0, fringe=(1, 2, 1, 0), back_w=4)
        if G.view == "side":
            blob(g, G.hx1 - 1, G.hy0 + 2, 4, 4, "yellow")
            g.set(G.hx1 - 1, G.hy0 + 3, "f04f78")
        else:
            blob(g, G.hx0 - 3, G.hy0 + 1, 4, 4, "yellow")
            blob(g, G.hx1, G.hy0 + 1, 4, 4, "yellow")
            g.set(G.hx0, G.hy0 + 3, "f04f78"), g.set(G.hx1, G.hy0 + 3, "f04f78")

    return Spec("Dot", "Dot", "dot", skin="tan", head_w=12, head_h=10, torso_w=8, torso_h=5, arm_w=2,
                top="pink", pants="teal", shoes="white", sleeves="short",
                face=dict(eye_gap=2, eye_w=1, eye_h=2, mouth="open", blush="f68181"),
                clothes=clothes, headgear=headgear)


def vessa():
    def clothes(g, G):
        if G.front:
            g.set(G.cx - 2, G.ty0 + 1, "ffffff"), g.set(G.cx + 1, G.ty0 + 1, "ffffff")
            g.hline(G.cx - 1, G.cx, G.ty0 + 1, "c7dcd0")
            g.hline(G.cx - 1, G.cx, G.ty0 + 2, "ffffff")
            g.vline(G.cx, G.ty0 + 3, G.ty1, RAMPS["teal"].S)
            g.set(G.tx1 - 2, G.ty0 + 3, "f9c22b")
        elif G.view == "side":
            g.set(G.tx0 + 1, G.ty0 + 1, "ffffff")

    def headgear(g, G):
        hair(g, G, "blue", top=3, sides=6, side_w=1, puff=0, fringe=(0, 1), back_w=5)
        if G.view == "side":
            blob(g, G.hx1 - 2, G.hy0 - 1, 4, 3, "blue")
        else:
            blob(g, G.cx - 2, G.hy0 - 2, 4, 3, "blue")

    return Spec("Vessa", "Vessa", "vessa", skin="umber", torso_w=8, top="teal", pants="navy", shoes="dark",
                face=dict(glasses=("9babb2", "8fd3ff"), half_rim=True),
                clothes=clothes, headgear=headgear)


def gus():
    def clothes(g, G):
        fur = RAMPS["white"]
        if G.view == "side":
            g.hline(G.tx0, G.tx0 + 3, G.ty0, fur.B)
            g.hline(G.tx0 + 4, G.tx1, G.ty0, fur.S)
            return
        g.hline(G.tx0 + 1, G.tx1 - 1, G.ty0, fur.B)
        if G.front:
            g.hline(G.tx0 + 2, G.cx - 2, G.ty0 + 1, fur.B)
            g.hline(G.cx + 1, G.tx1 - 2, G.ty0 + 1, fur.B)
            g.vline(G.cx - 1, G.ty0 + 1, G.ty1, RAMPS["rust"].O)
            g.set(G.tx0 + 2, G.ty0 + 4, "f9c22b")
        else:
            g.hline(G.tx0 + 2, G.tx1 - 2, G.ty0 + 1, fur.S)

    def headgear(g, G):
        hair(g, G, "grey", top=2, sides=6, side_w=1, back=7, back_w=4)

    return Spec("Gus", "Gus", "gus", skin="tan", torso_w=12, top="rust", pants="olive", shoes="dark",
                face=dict(mustache="grey", mustache_w=4, mustache_full=True, patch=True, brows="flat",
                          brow_col="625565", mouth="none"),
                clothes=clothes, headgear=headgear)


def thistlewick():
    def clothes(g, G):
        gold = RAMPS["yellow"]
        if G.view == "side":
            g.hline(G.tx0 + 1, G.tx0 + 2, G.ty0 + 1, "ffffff")
            g.set(G.tx0 + 1, G.ty0 + 3, gold.B)
            return
        if G.front:
            g.hline(G.cx - 2, G.cx + 1, G.ty0 + 1, "ffffff")
            g.hline(G.cx - 1, G.cx, G.ty0 + 2, "c7dcd0")
            for i in range(G.tw - 2):       # sash from his left shoulder to the right hip
                x = G.tx0 + 1 + i
                y = G.ty0 + 1 + (i * (G.th - 2)) // (G.tw - 3)
                g.set(x, y, gold.B)
                g.set(x, y + 1, gold.S)
            g.set(G.cx, G.ty0 + 4, gold.L)
        else:
            for i in range(G.tw - 2):
                x = G.tx1 - 1 - i
                y = G.ty0 + 1 + (i * (G.th - 2)) // (G.tw - 3)
                g.set(x, y, gold.B)
                g.set(x, y + 1, gold.S)

    def headgear(g, G):
        hair(g, G, "white", top=2, sides=8, side_w=2, back=8, back_w=5, puff=1)
        brim_hat(g, G, "purple", sit=2, crown_h=5, crown_w=10, brim_w=16, band="f9c22b")

    return Spec("Thistlewick", "Thistlewick", "thistlewick", torso_w=12, torso_h=6, top="purple", pants="grey",
                shoes="dark",
                face=dict(mustache="white", mustache_w=3, monocle="f9c22b", blush="ed8099", mouth="none"),
                clothes=clothes, headgear=headgear)


def scrounge():
    def behind(g, G):
        if G.view == "down":
            blob(g, G.tx0 - 1, G.ty0 - 1, G.tw + 2, 4, "olive")

    def clothes(g, G):
        if G.view == "up":
            blob(g, G.tx0, G.ty0, G.tw, G.th, "olive")
            g.hline(G.tx0 + 2, G.tx1 - 2, G.ty0 + 3, RAMPS["olive"].O)
            g.set(G.cx, G.ty0 + 4, "f9c22b")
        elif G.view == "side":
            blob(g, G.tx1 - 1, G.ty0, 5, G.th, "olive")
            g.vline(G.tx0 + 3, G.ty0 + 1, G.ty1 - 2, RAMPS["olive"].S)
        else:
            for x in (G.tx0 + 2, G.tx1 - 2):
                g.vline(x, G.ty0 + 1, G.ty1 - 1, RAMPS["olive"].S)
            g.rect(G.tx0 + 4, G.ty1 - 2, G.tx0 + 5, G.ty1 - 1, "0b8a8f")
            g.set(G.tx0 + 4, G.ty1 - 2, "30e1b9")

    def headgear(g, G):
        wrap = cap_cells(G, top=4, puff=1, back=6, back_w=6, sides=5)
        paint_mask(g, wrap, RAMPS["sage"])
        R = RAMPS["sage"]
        if G.view == "down":
            y = G.hy0 + 2
            g.hline(G.hx0, G.hx1, y, EYE)
            for x0 in (G.cx - 5, G.cx + 1):
                g.rect(x0, y - 1, x0 + 3, y, EYE)
                g.hline(x0 + 1, x0 + 2, y - 1, "f9c22b")
                g.hline(x0 + 1, x0 + 2, y, "f79617")
        elif G.view == "side":
            y = G.hy0 + 2
            g.hline(G.hx0, G.hx1, y, EYE)
            g.rect(G.hx0, y - 1, G.hx0 + 3, y, EYE)
            g.hline(G.hx0 + 1, G.hx0 + 2, y - 1, "f9c22b")
            g.hline(G.hx0 + 1, G.hx0 + 2, y, "f79617")
            g.rect(G.hx1, G.hy0 + 5, G.hx1 + 1, G.hy0 + 7, R.B)
            g.set(G.hx1 + 1, G.hy0 + 7, R.O)
        else:
            g.hline(G.hx0, G.hx1, G.hy0 + 2, EYE)
            g.rect(G.cx - 1, G.hy0 + 5, G.cx, G.hy0 + 7, R.B)
            g.set(G.cx - 1, G.hy0 + 8, R.O), g.set(G.cx + 1, G.hy0 + 8, R.O)

    return Spec("Scrounge", "Scrounge", "scrounge", skin="tan", head_h=10, torso_h=6, top="brown", pants="grey",
                shoes="dark",
                face=dict(marks=((-3, 2, "9e4539"), (-1, 3, "9e4539"), (1, 3, "9e4539"), (3, 2, "9e4539")),
                          side_marks=((1, 2, "9e4539"), (3, 3, "9e4539")), brows="sad", mouth="grin"),
                behind=behind, clothes=clothes, headgear=headgear)


def amberly():
    def clothes(g, G):
        if G.front:
            g.hline(G.cx - 2, G.cx + 1, G.ty0 + 1, "ffffff")
            g.hline(G.cx - 1, G.cx, G.ty0 + 2, "c7dcd0")
            g.vline(G.cx - 1, G.ty0 + 3, G.shoe_y - 1, "f9c22b")
            g.vline(G.cx, G.ty0 + 3, G.shoe_y - 1, "fbff86")
            g.hline(G.cx - 2, G.cx + 1, G.ty0 + 4, "f9c22b")
        elif G.view == "side":
            g.set(G.tx0 + 1, G.ty0 + 1, "ffffff")

    def headgear(g, G):
        veil = cap_cells(G, top=3, sides=G.hh + 2, side_w=2, puff=1, tail=4, back_w=5)
        if G.view == "down":
            for y in range(G.hy1 + 1, G.hy1 + 4):
                veil |= {(G.hx0 - 1, y), (G.hx0, y), (G.hx1, y), (G.hx1 + 1, y)}
        elif G.view == "side":
            for y in range(G.hy0 + 3, G.hy1 + 4):
                veil |= {(x, y) for x in range(G.hx1 - 3, G.hx1 + 2)}
        paint_mask(g, veil, RAMPS["white"], body=G.head)
        band_y = G.hy0 + 2
        if G.view == "down":
            g.hline(G.hx0 + 1, G.hx1 - 1, band_y, "f79617")
            g.hline(G.hx0 + 3, G.hx1 - 3, band_y, "f9c22b")
        elif G.view == "side":
            g.hline(G.hx0 + 1, G.hx0 + 6, band_y, "f79617")
        else:
            g.hline(G.hx0 + 2, G.hx1 - 2, G.hy1 + 4, "f79617")
            g.hline(G.hx0 + 1, G.hx1 - 1, G.hy0 + 2, "f79617")
            g.hline(G.hx0 + 3, G.hx1 - 3, G.hy0 + 2, "f9c22b")

    return Spec("Amberly", "Amberly", "amberly", top="amber", pants="amber", shoes="brown", robe=True,
                face=dict(blush="ed8099", brows="sad", brow_col="cf657f"),
                clothes=clothes, headgear=headgear)


def pip():
    def clothes(g, G):
        for y in range(G.ty0 + 1, G.ty1 + 1, 2):
            if G.view == "side":
                g.hline(G.tx0 + 1, G.tx1 - 1, y, "c7dcd0")
            else:
                g.hline(G.tx0 + 1, G.tx1 - 1, y, "c7dcd0" if y > G.ty0 + 1 else "9babb2")

    def headgear(g, G):
        hair(g, G, "brown", top=3, sides=6, side_w=1, back=7, back_w=4)
        cap = cap_cells(G, top=4, puff=1, back=5, back_w=6, sides=3)
        paint_mask(g, cap, RAMPS["red"])
        R = RAMPS["red"]
        if G.view == "down":
            g.rect(G.cx - 2, G.hy0 + 1, G.cx + 1, G.hy0 + 2, "ffffff")
            g.hline(G.hx0 + 1, G.hx1 - 1, G.hy0 + 4, R.S)
            g.hline(G.hx0 + 2, G.hx1 - 2, G.hy0 + 5, R.O)
        elif G.view == "side":
            g.hline(G.hx0 - 3, G.hx0 + 3, G.hy0 + 4, R.S)
            g.hline(G.hx0 - 3, G.hx0, G.hy0 + 5, R.O)
            g.set(G.hx0 - 3, G.hy0 + 4, R.O)
        else:
            g.hline(G.cx - 2, G.cx + 1, G.hy0 + 4, R.O)

    return Spec("Pip", "Pip", "pip", head_w=12, head_h=10, torso_w=8, torso_h=5, arm_w=2,
                top="sky", pants="navy", shoes="white", sleeves="short",
                face=dict(eye_gap=2, eye_w=1, eye_h=2, freckles=True, mouth="open"),
                clothes=clothes, headgear=headgear)


def nell():
    def clothes(g, G):
        if G.front:
            g.rect(G.cx - 2, G.ty0 + 2, G.cx + 1, G.ty0 + 3, "ffffff")
            g.hline(G.cx - 1, G.cx, G.ty0 + 4, "ffffff")
            g.hline(G.cx - 1, G.cx, G.ty0 + 2, "8ff8e2")
        g.hline(G.tx0, G.tx1, G.ty1, RAMPS["teal"].O)

    def headgear(g, G):
        cells = cap_cells(G, top=4, sides=G.hh, side_w=2, puff=1, fringe=(2, 1, 2, 2), tail=5, back_w=6)
        if G.view == "down":
            for y in range(G.hy1 + 1, G.hy1 + 4):
                cells |= {(G.hx0 - 1, y), (G.hx0, y), (G.hx1, y), (G.hx1 + 1, y)}
        elif G.view == "side":
            for y in range(G.hy0 + 4, G.hy1 + 5):
                cells |= {(x, y) for x in range(G.hx1 - 4, G.hx1 + 2)}
        paint_mask(g, cells, RAMPS["lilac"], body=G.head)

    return Spec("Nell", "Nell", "nell", torso_w=8, torso_h=6, top="teal", pants="navy", shoes="grey",
                face=dict(glasses=("6b3e75", "ffffff"), blush="ed8099", brows="sad", mouth="none"),
                clothes=clothes, headgear=headgear)


def mott():
    def clothes(g, G):
        T = RAMPS["teal"]
        if G.front:
            g.rect(G.cx - 1, G.ty0 + 1, G.cx, G.ty0 + 3, T.B)
            g.vline(G.cx, G.ty0 + 2, G.ty0 + 4, T.L)
            g.set(G.cx - 2, G.ty0 + 1, "9babb2"), g.set(G.cx + 1, G.ty0 + 1, "9babb2")
            g.vline(G.cx - 1, G.ty0 + 4, G.belt_y + 1, "9babb2")
            g.set(G.tx1 - 2, G.ty0 + 3, "4d65b4")
        # The coat hangs past the belt.
        W_ = RAMPS["white"]
        if G.view == "side":
            g.hline(G.tx0 + 1, G.tx1, G.belt_y, W_.B)
            g.set(G.tx0 + 1, G.belt_y, W_.O), g.set(G.tx1, G.belt_y, W_.O)
        else:
            x0, x1 = G.tx0 - G.dx, G.tx1 - G.dx
            g.hline(x0, x1, G.belt_y, W_.B)
            g.set(x0, G.belt_y, W_.O), g.set(x1, G.belt_y, W_.O)
            if G.front:
                g.hline(CX - 1, CX, G.belt_y, W_.S)

    def headgear(g, G):
        hair(g, G, "brown", top=3, sides=5, side_w=1, puff=1, fringe=(2, 2, 1, 0, 0, 0), back_w=5)
        if G.view != "up":
            g.set(G.hx1 - 2 if G.view == "down" else G.hx0 + 8, G.hy0 - 1, RAMPS["brown"].B)
        if G.view == "down":
            g.set(G.hx1 + 1, G.eye_y - 2, "f9c22b"), g.set(G.hx1 + 1, G.eye_y - 3, "f04f78")

    def held(g, G):
        if G.view == "down":
            x, y = G.hand("l")
            g.rect(x - 2, y - 5, x + 2, y - 1, "ab947a")
            g.rect(x - 1, y - 4, x + 1, y - 1, "ffffff")
            g.hline(x - 1, x + 1, y - 3, "9babb2"), g.set(x, y - 1, "9babb2")
            g.hline(x - 1, x, y - 5, "625565")
            for yy in range(y - 5, y):
                g.set(x - 3, yy, "694f62"), g.set(x + 3, yy, "694f62")
        elif G.view == "side":
            x, y = G.side_hand()
            g.rect(x - 4, y - 4, x - 2, y, "ab947a")
            g.rect(x - 4, y - 3, x - 3, y - 1, "ffffff")
            g.vline(x - 5, y - 4, y, "694f62")

    return Spec("Mott", "Mott", "mott", skin="tan", leg_h=2, top="white", pants="grey", shoes="brown",
                face=dict(brows="flat", brow_col="7a3045", mouth="grin"),
                clothes=clothes, headgear=headgear, held=held)


def hattie():
    def clothes(g, G):
        Y = RAMPS["yellow"]
        if G.front:
            g.vline(G.cx - 1, G.ty0 + 1, G.ty1, Y.O)
            for y in (G.ty0 + 2, G.ty0 + 4):
                g.set(G.cx, y, "625565")
            g.hline(G.tx0 + 1, G.tx1 - 1, G.ty0, Y.S)
        g.hline(G.tx0, G.tx1, G.ty1, Y.O) if G.view != "side" else None

    def headgear(g, G):
        hair(g, G, "grey", top=3, sides=7, side_w=1, back=9, back_w=4)
        if G.view == "up":
            for i, y in enumerate(range(G.hy1 - 1, G.hy1 + 5)):
                g.set(G.cx - 1, y, RAMPS["grey"].L if i % 2 else RAMPS["grey"].B)
                g.set(G.cx, y, RAMPS["grey"].S if i % 2 else RAMPS["grey"].L)
            g.hline(G.cx - 1, G.cx, G.hy1 + 5, "f04f78")
        elif G.view == "side":
            for i, y in enumerate(range(G.hy1 - 2, G.hy1 + 4)):
                g.set(G.hx1 - 1, y, RAMPS["grey"].L if i % 2 else RAMPS["grey"].B)
                g.set(G.hx1, y, RAMPS["grey"].O)
        brim_hat(g, G, "olive", sit=3, crown_h=4, crown_w=12, brim_w=18, brim_h=2)
        if G.view == "down":
            g.set(G.cx + 3, G.hy0 + 1, "e83b3b"), g.set(G.cx + 3, G.hy0, "ffffff")

    def held(g, G):
        rod, line = "7a3045", "c7dcd0"
        if G.view == "down":
            x, y = G.hand("r")
            g.vline(x + 1, 1, y - 1, rod)
            g.set(x + 1, y - 2, "f9c22b")
            g.vline(x + 2, 1, 6, line)
            g.set(x + 2, 7, "e83b3b")
        elif G.view == "up":
            x, y = G.hand("l")
            g.vline(x - 1, 1, y - 1, rod)
            g.vline(x - 2, 1, 6, line)
            g.set(x - 2, 7, "e83b3b")
        else:
            x, y = G.side_hand()
            # Rod over the shoulder, so it never crosses her face.
            for i in range(11):
                g.set(x + 2 + i // 2, y - 1 - i, rod)
            g.vline(x + 8, y - 11, y - 6, line)
            g.set(x + 8, y - 5, "e83b3b")

    return Spec("Hattie", "Hattie", "hattie", torso_h=6, top="yellow", pants="sage", shoes="green",
                face=dict(brows="angry", brow_col="625565", mouth="frown", blush="f68181"),
                clothes=clothes, headgear=headgear, held=held)


def wren():
    def clothes(g, G):
        if G.front:
            g.set(G.cx - 1, G.ty0 + 2, "f04f78"), g.set(G.cx, G.ty0 + 2, "f04f78")
            g.set(G.cx, G.ty0 + 3, "f04f78")
        g.hline(G.tx0, G.tx1, G.ty1, "f04f78") if G.view != "side" else g.hline(G.tx0 + 1, G.tx1 - 1, G.ty1, "f04f78")

    def headgear(g, G):
        cells = hair(g, G, "dark", top=3, sides=4, side_w=1, puff=1, back=6, back_w=4)
        spikes(g, G, cells, "dark")
        band = "f04f78"
        y = G.hy0 + 3
        if G.view == "side":
            g.hline(G.hx0, G.hx1, y, band)
            g.set(G.hx1 + 1, y, band), g.set(G.hx1 + 2, y + 1, band), g.set(G.hx1 + 1, y + 2, "c32454")
        else:
            g.hline(G.hx0, G.hx1, y, band)
            g.hline(G.hx0 + 3, G.hx0 + 5, y, "f68181")
            if G.view == "up":
                g.set(G.cx, y + 1, band), g.set(G.cx + 1, y + 2, "c32454"), g.set(G.cx - 1, y + 2, "c32454")

    return Spec("Wren", "Wren", "wren", skin="umber", head_h=10, torso_w=8, torso_h=6, arm_w=2, leg_h=2,
                top="white", pants="teal", shoes="amber", sleeves="none",
                face=dict(mouth="grin", brows="flat", brow_col="2e222f"),
                clothes=clothes, headgear=headgear)


def singe():
    def clothes(g, G):
        S_ = RAMPS["red"]
        if G.view == "side":
            g.hline(G.tx0, G.tx1, G.ty0, S_.B)
            g.rect(G.tx1, G.ty0 + 1, G.tx1 + 1, G.ty0 + 3, S_.B)
            g.set(G.tx1 + 1, G.ty0 + 4, S_.O)
            g.set(G.tx0 + 2, G.ty1 - 1, EYE)
            return
        g.hline(G.tx0 + 1, G.tx1 - 1, G.ty0, S_.B)
        g.hline(G.tx0 + 3, G.tx1 - 3, G.ty0, S_.L)
        if G.front:
            g.rect(G.tx0 + 1, G.ty0 + 1, G.tx0 + 2, G.ty0 + 3, S_.B)
            g.set(G.tx0 + 2, G.ty0 + 4, S_.O)
            g.rect(G.tx1 - 3, G.ty1 - 2, G.tx1 - 2, G.ty1 - 1, EYE)
            g.set(G.tx1 - 4, G.ty1 - 1, SHADOW), g.set(G.tx1 - 2, G.ty1 - 3, SHADOW)
            g.set(G.tx1 - 3, G.ty1 - 2, "f79617")
            x, y = G.hand("l")
            g.hline(x - 1, x + 1, y - 3, "ffffff"), g.hline(x - 1, x + 1, y - 4, "c7dcd0")
        else:
            g.rect(G.tx1 - 2, G.ty0 + 1, G.tx1 - 1, G.ty0 + 4, S_.B)
            g.set(G.tx1 - 1, G.ty0 + 5, S_.O)

    def headgear(g, G):
        cells = hair(g, G, "dark", top=3, sides=5, side_w=1, puff=1, fringe=(1, 0, 2, 0), back_w=5)
        spikes(g, G, cells, "dark", tip="f79617")
        xs = sorted({x for x, _ in cells})
        for x in xs[2:-2:4]:
            top = min(y for cx, y in cells if cx == x)
            g.set(x, top - 1, "f9c22b")

    return Spec("Singe", "Singe", "singe", top="blue", pants="brown", shoes="dark", sleeves="short",
                face=dict(marks=((-5, 1, "625565"), (-4, 2, "625565"), (4, -2, "625565"), (5, 1, "7f708a"),
                                 (3, 2, "625565")),
                          side_marks=((4, 1, "625565"), (5, 2, "625565"), (3, -2, "625565")),
                          brows="sad", mouth="line"),
                clothes=clothes, headgear=headgear)


def fern():
    def clothes(g, G):
        trim = "0eaf9b"
        if G.view == "side":
            g.hline(G.tx0, G.tx1, G.ty1, trim)
            blob(g, G.tx0 + 2, G.ty1 - 1, 4, 3, "brown")
            g.set(G.tx0 + 3, G.ty1, "30e1b9")
            return
        for i, x in enumerate(range(G.tx0 - G.aw, G.tx1 + G.aw + 1)):
            g.set(x, G.ty1 - (i % 2), trim)
        if G.front:
            blob(g, G.tx1 - 2, G.ty1 - 1, 4, 3, "brown")
            g.set(G.tx1 - 1, G.ty1, "30e1b9"), g.set(G.tx1, G.ty1, "8ff8e2")
            for x in range(G.tx0 + 1, G.tx1 - 2):
                g.set(x, G.ty0 + 1 + (x - G.tx0), "7a3045") if G.ty0 + 1 + (x - G.tx0) < G.ty1 - 1 else None

    def headgear(g, G):
        cells = cap_cells(G, top=3, sides=G.hh, side_w=2, puff=1, fringe=(1, 2, 1, 1, 2), tail=4, back_w=6)
        if G.view == "down":
            for y in range(G.hy1 + 1, G.hy1 + 3):
                cells |= {(G.hx0 - 1, y), (G.hx0, y), (G.hx1, y), (G.hx1 + 1, y)}
        elif G.view == "side":
            for y in range(G.hy0 + 3, G.hy1 + 4):
                cells |= {(x, y) for x in range(G.hx1 - 4, G.hx1 + 2)}
        paint_mask(g, cells, RAMPS["green"], body=G.head)
        leaf, bloom = "cddf6c", "f04f78"
        if G.view == "down":
            g.set(G.hx0 + 2, G.hy0, leaf), g.set(G.hx0 + 3, G.hy0 - 1, leaf)
            g.set(G.hx1 - 3, G.hy0, bloom), g.set(G.hx1 - 2, G.hy0, "ed8099"), g.set(G.hx1 - 3, G.hy0 - 1, "ed8099")
            g.set(G.hx1 - 2, G.hy0 + 1, "f9c22b")
        elif G.view == "side":
            g.set(G.hx0 + 4, G.hy0, bloom), g.set(G.hx0 + 5, G.hy0 - 1, "ed8099"), g.set(G.hx0 + 5, G.hy0, "f9c22b")
            g.set(G.hx1 - 3, G.hy0, leaf)
        else:
            g.set(G.hx0 + 3, G.hy0, bloom), g.set(G.hx0 + 2, G.hy0, "ed8099")
            g.set(G.hx1 - 3, G.hy0, leaf), g.set(G.hx1 - 4, G.hy0 - 1, leaf)

    return Spec("Fern", "Fern", "fern", skin="tan", torso_h=6, top="olive", pants="sage", shoes="brown",
                face=dict(blush="f68181", mouth="line", freckles=True),
                clothes=clothes, headgear=headgear)


def gravekeepers_cousin():
    def clothes(g, G):
        D = RAMPS["dark"]
        lapel = "905ea9"
        if G.view == "side":
            g.hline(G.tx0 + 1, G.tx1, G.belt_y, D.B)
            g.set(G.tx0 + 1, G.belt_y, D.O), g.set(G.tx1, G.belt_y, D.O)
            g.set(G.tx0 + 1, G.ty0 + 1, lapel), g.set(G.tx0 + 1, G.ty0 + 2, "6b3e75")
            return
        x0, x1 = G.tx0 - G.dx, G.tx1 - G.dx
        g.hline(x0, x1, G.belt_y, D.B)
        g.set(x0, G.belt_y, D.O), g.set(x1, G.belt_y, D.O)
        if G.front:
            g.set(G.cx - 2, G.ty0 + 1, lapel), g.set(G.cx + 1, G.ty0 + 1, lapel)
            g.hline(G.cx - 1, G.cx, G.ty0 + 1, "c7dcd0")
            g.hline(G.cx - 1, G.cx, G.ty0 + 2, lapel)
            g.vline(G.cx - 1, G.ty0 + 3, G.belt_y, D.O)
            g.set(G.cx, G.ty0 + 4, "9babb2"), g.set(G.cx, G.ty0 + 6, "9babb2")

    def headgear(g, G):
        hair(g, G, "grey", top=2, sides=7, side_w=1, back=8, back_w=3)
        brim_hat(g, G, "dark", sit=2, crown_h=3, crown_w=8, brim_w=18, band="905ea9")

    def held(g, G):
        shaft, blade = "9e4539", RAMPS["white"]
        if G.view == "down":
            x, y = G.hand("r")
            g.vline(x + 1, y - 9, y + 2, shaft)
            g.set(x + 1, y - 4, "7a3045")
            g.rect(x, y + 2, x + 2, y + 4, blade.B)
            g.set(x + 1, y + 3, blade.L)
            g.set(x, y + 4, blade.O), g.set(x + 2, y + 4, blade.O), g.set(x + 1, y + 5, blade.S)
        elif G.view == "up":
            x, y = G.hand("l")
            g.vline(x - 1, y - 9, y + 2, shaft)
            g.rect(x - 2, y + 2, x, y + 4, blade.S)
            g.set(x - 1, y + 5, blade.O)
        else:
            x, y = G.side_hand()
            # Held low, blade to the ground, so the shaft stays clear of his face.
            g.vline(x - 3, y - 5, y + 2, shaft)
            g.rect(x - 4, y + 2, x - 2, y + 4, blade.B)
            g.set(x - 3, y + 3, blade.L), g.set(x - 3, y + 5, blade.S)

    return Spec("Gravekeepers_Cousin", "Gravekeepers_Cousin", "gravekeepers_cousin", skin="pale", head_w=12, head_h=10,
                torso_w=8, torso_h=8, leg_h=2, top="dark", pants="dark", shoes="dark",
                face=dict(eye_gap=2, bags="905ea9", brows="sad", brow_col="7f708a", mouth="line"),
                clothes=clothes, headgear=headgear, held=held)


CHARACTERS = [pruitt, dot, vessa, gus, thistlewick, scrounge, amberly, pip, nell, mott, hattie, wren, singe, fern,
              gravekeepers_cousin]


# --------------------------------------------------------------------------
# Frames


def render(spec, view, blink=False, **pose):
    G = Geo(spec, view, **pose)
    g = Grid()
    if spec.behind:
        spec.behind(g, G)
    if view == "side":
        (draw_robe_side if spec.robe else draw_legs_side)(g, G)
        draw_torso_side(g, G)
        if spec.clothes:
            spec.clothes(g, G)
        draw_arm_side(g, G)
    else:
        (draw_robe_front if spec.robe else draw_legs_front)(g, G)
        draw_torso_front(g, G)
        draw_arm_front(g, G, "l")
        draw_arm_front(g, G, "r")
        if spec.clothes:
            spec.clothes(g, G)
    draw_head(g, G)
    if view == "down":
        draw_face_front(g, G, blink)
    elif view == "side":
        draw_face_side(g, G, blink)
    if spec.headgear:
        spec.headgear(g, G)
    if spec.held:
        spec.held(g, G)
    return g


BOB = (0, 1, 2, 1)   # idle breathing, the same 0-1-2-1 head dip the existing sets use


def frames(spec):
    out = {}
    for i, dy in enumerate(BOB, 1):
        out[f"idle_down{i}"] = render(spec, "down", head_dy=dy)
        out[f"idle_up{i}"] = render(spec, "up", head_dy=dy)
        out[f"idle_left{i}"] = render(spec, "side", head_dy=dy)
        out[f"idle_right{i}"] = render(spec, "side", head_dy=dy, facing="right").flipped()
    front_walk = (dict(dx=1, legs="L", lift=(1, 0)), dict(head_dy=1), dict(dx=-1, legs="R", lift=(0, 1)),
                  dict(head_dy=1))
    side_walk = (dict(head_dy=1, legs="A", arm_dx=-2), dict(), dict(head_dy=1, legs="B", arm_dx=2), dict())
    for i in range(4):
        out[f"walk_down{i + 1}"] = render(spec, "down", **front_walk[i])
        out[f"walk_up{i + 1}"] = render(spec, "up", **front_walk[i])
        out[f"walk_left{i + 1}"] = render(spec, "side", **side_walk[i])
        out[f"walk_right{i + 1}"] = render(spec, "side", facing="right", **side_walk[i]).flipped()
    out["blink_down"] = render(spec, "down", blink=True)
    out["blink_left"] = render(spec, "side", blink=True)
    out["blink_right"] = render(spec, "side", blink=True, facing="right").flipped()
    return out


SHEET_COLUMNS = ["idle_down1", "idle_left1", "idle_right1", "idle_up1", "idle_down3", "blink_down",
                 "walk_down1", "walk_down2", "walk_down3", "walk_left1", "walk_left2", "walk_left3", "walk_up1"]


def sheet(sets, path, scale=8, background=(86, 126, 100, 255)):
    im = Image.new("RGBA", (W * scale * len(SHEET_COLUMNS), H * scale * len(sets)), background)
    for r, (_, fr) in enumerate(sets):
        for c, key in enumerate(SHEET_COLUMNS):
            big = fr[key].image().resize((W * scale, H * scale), Image.NEAREST)
            im.alpha_composite(big, (c * W * scale, r * H * scale))
    im.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", help="NPC sprite root; writes <out>/<Folder>/<prefix>_<frame>.png")
    ap.add_argument("--sheet", help="directory for preview contact sheets")
    ap.add_argument("--only", nargs="*", help="character names to limit the run to")
    args = ap.parse_args()

    sets = []
    for make in CHARACTERS:
        spec = make()
        if args.only and spec.name not in args.only:
            continue
        sets.append((spec, frames(spec)))

    if args.out:
        for spec, fr in sets:
            folder = os.path.join(args.out, spec.folder)
            os.makedirs(folder, exist_ok=True)
            for key, grid in fr.items():
                grid.image().save(os.path.join(folder, f"{spec.prefix}_{key}.png"))
        print(f"wrote {sum(len(fr) for _, fr in sets)} sprites for {len(sets)} characters")
    if args.sheet:
        os.makedirs(args.sheet, exist_ok=True)
        for i in range(0, len(sets), 5):
            path = os.path.join(args.sheet, f"tip_npcs_{i // 5 + 1}.png")
            sheet(sets[i:i + 5], path)
            print("sheet", path, [s.name for s, _ in sets[i:i + 5]])


if __name__ == "__main__":
    main()
