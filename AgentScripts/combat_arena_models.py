#!/usr/bin/env python3
"""Builds the combat arena stage: the far half of a colosseum for PvP battles, drawn in the Social
Lobby's atlas and palette (marble, gold, red and teal) with pieces of its own. Composition after
the arena concept: open sand, a podium wall of tunnels and Ionic columns hung with laurel banners,
tiers of cheering spectators, two arcades with bronze balconies, an attic of small windows, and
across the sand an iron portcullis between great Ionic columns under a tribune and a red drape.

    python AgentScripts/combat_arena_models.py

Writes OBJ models to Assets/Sprites/World/CombatArena/Models and AgentScripts/combat_arena_layout.json
(the static parts, the cloth materials, the placed pieces and every spectator), which
AgentScripts/BuildCombatArena.cs turns into Assets/Prefabs/Combat/Stages/Colosseum.prefab. The
models use the lobby atlas and scenery material: regenerate the atlas with social_lobby_texture.py
first when regions change.
"""
import json
import math
import os
import random

import social_lobby_models as L
from social_lobby_models import P, PX, X, Y, Z, NX, add, mul, norm, sub, uv, REG, Model, Relief

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR = os.path.join(ROOT, "Assets", "Sprites", "World", "CombatArena", "Models")
MANIFEST = os.path.join(ROOT, "AgentScripts", "combat_arena_layout.json")

# The combat camera stands 42 units behind the middle of the sand, 14 up, looking 16 degrees down
# with a 32.6 degree view: the top of its idle shot is nearly level, so nothing much over 14.5
# units shows wherever it stands. Only the half of the ring facing the camera is built. It stands
# far back, and the sand slopes gently down toward it (too gently for the camera to see as a
# slope), so the podium sits low and many rows of spectators rise inside the shot. The arcades,
# attic and tribune above are for when the camera pulls back.
SIDES = 20                              # of the whole ring; faces 0..HALF are built
HALF = SIDES // 2
APOTHEM = 95.0                          # middle of the sand to the podium wall
FLAT = 40.0                             # the sand is level out to here, where the fighting is
DROP = 8.0                              # then falls this far by the podium's foot
CORNER = 1.0 / math.cos(math.pi / SIDES)
INNER_MITRE = -math.tan(math.pi / SIDES)

PODIUM = 32                             # px: tunnels and columns; low, so more rows of crowd show
WALK = 6                                # px: the walkway behind the podium's coping
STEPS, RISE, TREAD = 20, 4, 6           # rows of seats
TIER = 40                               # px: each arcade tier
ATTIC = 24
GATE_W, GATE_D, GATE_H = 128, 20, 96    # px: the gate block, across, out from the podium, up
GATE_R = 24                             # px: its arch's radius

FAN_W, FAN_H, FANS = 8, 16, 12
EMPTY_SEATS = 0.1
AISLE = 6                               # px either side of each face's middle left clear: a stair


def floor_y(r):
    """Height of the sand r units from the middle."""
    return 0.0 if r <= FLAT else -DROP * min(1.0, (r - FLAT) / (APOTHEM - FLAT))


BASE = floor_y(APOTHEM)


def angle(k):
    """Centre angle of face k, degrees anticlockwise from +x: face 0 looks along -x from the
    right-hand end of the half ring, face HALF / 2 straight back at the camera."""
    return 180.0 * k / HALF


def corner(k, back_px=0.0):
    """Corner between faces k - 1 and k, back_px behind the podium wall."""
    a = math.radians(angle(k) - 180.0 / SIDES)
    r = (APOTHEM + P(back_px)) * CORNER
    return (r * math.cos(a), 0.0, r * math.sin(a))


def face_frame(k, back_px=0.0, y=0.0):
    """Face k seen from the sand: its left end, the direction to its right end, its length, and
    the normal toward the middle."""
    left, right = corner(k + 1, back_px), corner(k, back_px)
    d = norm(sub(right, left))
    return add(left, (0.0, y, 0.0)), d, math.dist(left, right), L.cross(Y, d)


def texel(region, x, y):
    """Atlas pixel (x, y) of a region, wrapping, as a relief cell's texel."""
    rx, ry, rw, rh = REG[region]
    return rx + x % rw, ry + y % rh


def fill(face, i0, j0, w, h, region, depth=0, keep=None):
    """Relief cells over a rectangle from a seamless region (j up from the bottom)."""
    rh = REG[region][3]
    for i in range(i0, i0 + w):
        for j in range(j0, j0 + h):
            if keep is None or keep(i, j):
                tx, ty = texel(region, i, rh - 1 - j)
                face.cells[(i, j)] = (tx, ty, depth)


def arch(face, cx, base, half, spring, ring=4, sink=-6, railing=0, bars=False, ring_depth=1):
    """An arched opening into the dark at cx, from j = base, half px wide either side, its round
    top springing at j = spring; voussoirs round it and a keystone; a bronze rail across its
    foot (railing px high) or an iron portcullis filling it. Voussoirs flush with the wall
    (ring_depth 0) cost far fewer faces, for arcades the camera mostly does not see."""
    def inside(i, j, r):
        return abs(i + 0.5 - cx) <= r if j < spring else math.hypot(i + 0.5 - cx, j + 0.5 - spring) <= r
    top = int(math.ceil(spring + half + ring))
    for i in range(int(cx - half - ring) - 1, int(cx + half + ring) + 2):
        for j in range(base, top + 1):
            if inside(i, j, half):
                tx, ty = texel("arena_tunnel", i, 15 - (j - base))      # whole runs, so they merge
                face.cells[(i, j)] = (tx, ty, sink)
                if bars:
                    region = "portcullis_spikes" if j - base < 14 else "arena_portcullis"
                    rh = REG[region][3]
                    yy = (13 - (j - base)) if region == "portcullis_spikes" else (rh - 1 - j)
                    rx, ry, rw, _ = REG[region]
                    if (rx + i % rw, ry + yy % rh) in L.tex.PIXELS:
                        face.cells[(i, j)] = (rx + i % rw, ry + yy % rh, sink + 4)
                elif railing and j - base < railing:
                    rx, ry, rw, rh = REG["arena_railing"]
                    yy = rh - 1 - (j - base) * rh // railing
                    if (rx + i % rw, ry + yy) in L.tex.PIXELS:
                        face.cells[(i, j)] = (rx + i % rw, ry + yy, 1)
            elif j >= spring - 2 and inside(i, j, half + ring):
                seg = int(math.degrees(math.atan2(j + 0.5 - spring, i + 0.5 - cx)) // 15)
                face.cells[(i, j)] = texel("arena_voussoir", i + 8 * (seg % 2), j) + (ring_depth,)
    for i in range(int(cx) - 2, int(cx) + 2):                   # keystone
        for j in range(top - ring, top + 2):
            face.cells[(i, j)] = texel("arena_voussoir", i, j) + (2,)


def coping(face, w, j, depth=2):
    for i in range(w):
        for jj in range(j, j + 4):
            face.cells[(i, jj)] = texel("arena_voussoir", i, 15 if jj == j else (0 if jj == j + 3 else 6)) + (depth,)


def put_sprite(face, i0, j0, region, depth):
    rx, ry, rw, rh = REG[region]
    for y in range(rh):
        for x in range(rw):
            if (rx + x, ry + y) in L.tex.PIXELS:
                face.cells[(i0 + x, j0 + rh - 1 - y)] = (rx + x, ry + y, depth)


def podium_face(width):
    """The ground wall: weathered ashlar, a tunnel, bronze rings either side, pilasters at the
    ends behind the columns, a coping along the top."""
    face = Relief()
    fill(face, 0, 0, width, PODIUM, "arena_ashlar")
    fill(face, 0, 0, 6, PODIUM, "arena_ashlar", depth=2)
    fill(face, width - 6, 0, 6, PODIUM, "arena_ashlar", depth=2)
    arch(face, width / 2, 0, 13, 12)
    for i0 in (width // 4 - 8, 3 * width // 4 - 8):
        put_sprite(face, i0, 10, "bronze_ring", 1)
    coping(face, width, PODIUM - 4)
    return face


def arcade_face(width):
    """Two arcades, bronze balconies along the lower one, then an attic of small square windows
    under a cornice; wide bays, as many as fit (each arch costs some two hundred faces)."""
    face = Relief()
    height = 2 * TIER + ATTIC
    fill(face, 0, 0, width, height, "arena_ashlar")
    bays = max(1, round(width / 66))
    for t in range(2):
        base = TIER * t
        for b in range(bays):
            x0, x1 = round(b * width / bays), round((b + 1) * width / bays)
            half = (x1 - x0 - 10) / 2
            half = min(half, 15)                                  # its top stays under the coping
            arch(face, (x0 + x1) / 2, base + 2, half, base + TIER - 4 - 3 - half, ring=3,
                 railing=8 if t == 0 else 0, ring_depth=0)
        coping(face, width, base + TIER - 4)
    for b in range(bays):
        cx = round((b + 0.5) * width / bays)
        fill(face, cx - 4, 2 * TIER + 6, 8, 8, "arena_tunnel", depth=-4)
    coping(face, width, height - 4, depth=3)
    return face


def ionic_column(m, cx, cz, base_y, total_px, volutes=True):
    """A fluted Ionic column: a moulded base, a shaft of arena_shaft, and a capital of volutes
    turned to face the sand (great, by the gate), or a plain cushion (slender, on the podium)."""
    sh = REG["arena_shaft"]
    vx, vy = REG["arena_voussoir"][0], REG["arena_voussoir"][1]
    plinth, torus, shaft_w, cap_w = (9, 7, 5, 8) if volutes else (5, 4, 3, 5)
    cap_h = 16 if volutes else 4
    shaft_px = total_px - 6 - cap_h
    L.drum(m, (cx, cz), base_y, 3, plinth, (vx, vy + 12, plinth, 3))
    L.drum(m, (cx, cz), base_y + P(3), 3, torus, (vx, vy + 6, torus, 3))
    L.annulus(m, (cx, cz), base_y + P(3), L.face_radius(plinth), L.face_radius(torus), (vx + 1, vy + 1), True)
    L.drum(m, (cx, cz), base_y + P(6), shaft_px, shaft_w, (sh[0] + 4, sh[1], shaft_w, 32))
    L.annulus(m, (cx, cz), base_y + P(6), L.face_radius(torus), L.face_radius(shaft_w), (vx + 1, vy + 1), True)
    top = base_y + P(6 + shaft_px)
    if volutes:
        c = (cx, top, cz)
        to_mid = norm((-cx, 0.0, -cz))
        across = L.cross(Y, to_mid)
        L.solid(m, add(c, mul(across, -P(16))), across, Y, "ionic_capital", depth=4)
    else:
        L.drum(m, (cx, cz), top, cap_h, cap_w, (vx, vy + 4, cap_w, cap_h))
        L.annulus(m, (cx, cz), top, L.face_radius(cap_w), L.face_radius(shaft_w), (vx + 3, vy + 3), False)
        L.annulus(m, (cx, cz), top + P(cap_h), L.face_radius(cap_w), 0, (vx + 2, vy + 2), True)


def build_floor():
    """Sand over the visible floor in 5 unit cells, level where the fighting is and falling gently
    to the podium's foot, with trampled patches in irregular blobs."""
    m = Model("Arena_Floor")

    rnd = random.Random(5)
    blobs = []                                                    # trampled patches, clear of the middle
    while len(blobs) < 9:
        x, z, r = rnd.uniform(-75, 75), rnd.uniform(-10, 80), rnd.uniform(5, 11)
        if math.hypot(x, z) < 26 or math.hypot(x, z) > APOTHEM - 12:
            continue
        blobs.append((x, z, r))

    def worn(x, z):
        jag = (L.hashed(int(x), int(z), 41) % 100) / 100.0 * 4
        return any(math.hypot(x + 2.5 - bx, z + 2.5 - bz) < r + jag - 2 for bx, bz, r in blobs)

    for i in range(-20, 20):
        for j in range(-10, 20):
            x0, z0 = i * 5.0, j * 5.0
            if math.hypot(x0 + 2.5, max(z0, 0.0) + 2.5) > APOTHEM / math.cos(math.pi / SIDES) + 5:
                continue
            region = "arena_sand_worn" if worn(x0, z0) else "arena_sand"
            rx, ry, rw, rh = REG[region]
            u0, v0 = rx + 16 * (i % 2), ry + 16 * (j % 2)
            pts = [(x, floor_y(math.hypot(x, z)), z) for x, z in ((x0, z0), (x0, z0 + 5), (x0 + 5, z0 + 5), (x0 + 5, z0))]
            m.poly(pts, [uv(u0, v0 + 16), uv(u0, v0), uv(u0 + 16, v0), uv(u0 + 16, v0 + 16)], facing=Y)
    return m


def build_ring():
    walls = Model("Arena_Walls")
    stands = Model("Arena_Stands")
    seat_top = PODIUM + STEPS * RISE
    back = WALK + TREAD * STEPS
    for k in range(HALF + 1):
        o, d, length, n = face_frame(k, 0.0, BASE)
        width = int(round(length / PX))
        walls.relief(o, d, Y, podium_face(width), (INNER_MITRE, INNER_MITRE))
        # columns at the corners in front of the podium (both ends of the half ring too)
        for c in [corner(k + 1)] + ([corner(0)] if k == 0 else []):
            ionic_column(walls, c[0] * 0.985, c[2] * 0.985, BASE, PODIUM - 4, volutes=False)

        # the walkway, then the seats rising behind it
        y0 = BASE + P(PODIUM)
        lo, ro = corner(k + 1), corner(k)
        _flat(stands, lo, ro, corner(k + 1, WALK), corner(k, WALK), y0, "arena_voussoir")
        for s in range(STEPS):
            a, b = corner(k + 1, WALK + TREAD * s), corner(k, WALK + TREAD * s)
            y = y0 + P(RISE * s)
            _upright(stands, a, b, y, RISE, "marble_steps", 11)
            a2, b2 = corner(k + 1, WALK + TREAD * (s + 1)), corner(k, WALK + TREAD * (s + 1))
            _flat(stands, a, b, a2, b2, y + P(RISE), "marble_paving")

        # the arcades and attic above the seats, and their roof
        go, gd, glen, _ = face_frame(k, back, BASE + P(seat_top))
        walls.relief(go, gd, Y, arcade_face(int(round(glen / PX))), (INNER_MITRE, INNER_MITRE))
        top = BASE + P(seat_top + 2 * TIER + ATTIC)
        _flat(walls, corner(k + 1, back), corner(k, back), corner(k + 1, back + 12), corner(k, back + 12), top, "arena_voussoir")

    # the ends of the half ring: a plain wall closing each side, seen only when the camera pulls back
    hi = PODIUM + STEPS * RISE + 2 * TIER + ATTIC
    for k in (0, HALF + 1):
        a, b = corner(k), corner(k, back + 12)
        _upright(walls, a, b, BASE, hi, "arena_ashlar", 0)        # both sides: seen only from afar
        _upright(walls, b, a, BASE, hi, "arena_ashlar", 0)
    return walls, stands


def _upright(m, a, b, y0, h_px, region, phase_v):
    """An upright band from a to b (front toward the middle when a is left of b), tiled in whole
    pixels along its length (stretched a hair to fit)."""
    rx, ry, rw, rh = REG[region]
    n = max(1, int(round(math.dist(a, b) / PX)))
    u = 0
    while u < n:
        cw = min(rw - u % rw, n - u)
        p0, p1 = add(a, mul(sub(b, a), u / n)), add(a, mul(sub(b, a), (u + cw) / n))
        v = 0
        while v < h_px:
            off_v = (phase_v + v) % rh
            ch = min(rh - off_v, h_px - v)
            lo, hi = (0.0, y0 + P(v), 0.0), (0.0, y0 + P(v + ch), 0.0)
            x0, x1, top = rx + u % rw, rx + u % rw + cw, ry + rh - off_v - ch
            m.poly([add(p0, lo), add(p0, hi), add(p1, hi), add(p1, lo)],
                   [uv(x0, top + ch), uv(x0, top), uv(x1, top), uv(x1, top + ch)])
            v += ch
        u += cw


def _flat(m, a0, b0, a1, b1, y, region):
    """A flat band from the front edge a0-b0 back to a1-b1, tiled along its length."""
    rx, ry, rw, rh = REG[region]
    n = max(1, int(round(math.dist(a0, b0) / PX)))
    depth = max(1, min(rh, int(round(math.dist(a0, a1) / PX))))
    u = 0
    while u < n:
        cw = min(rw - u % rw, n - u)
        t0, t1 = u / n, (u + cw) / n
        f0, f1 = add(a0, mul(sub(b0, a0), t0)), add(a0, mul(sub(b0, a0), t1))
        k0, k1 = add(a1, mul(sub(b1, a1), t0)), add(a1, mul(sub(b1, a1), t1))
        lift = (0.0, y, 0.0)
        x0, x1 = rx + u % rw, rx + u % rw + cw
        m.poly([add(f0, lift), add(k0, lift), add(k1, lift), add(f1, lift)],
               [uv(x0, ry + depth), uv(x0, ry), uv(x1, ry), uv(x1, ry + depth)], facing=Y)
        u += cw


def gate_frame():
    """Where the gate block stands: the middle of the face looking at the camera, and its axes."""
    a = math.radians(90.0)
    n = (-math.cos(a), 0.0, -math.sin(a))                         # toward the middle
    d = L.cross(n, Y)                                             # left to right, seen from the sand
    d = mul(d, -1) if d[0] < 0 else d
    front = mul((math.cos(a), 0.0, math.sin(a)), APOTHEM - P(GATE_D))
    return add(front, (0.0, BASE, 0.0)), d, n


def build_gate():
    """The gate block standing out from the podium: an iron portcullis in a voussoired arch, an
    entablature, a tribune with a bronze balcony; great Ionic columns either side."""
    m = Model("Arena_Gate")
    c, d, n = gate_frame()
    left = add(c, mul(d, -P(GATE_W / 2)))
    face = Relief()
    fill(face, 0, 0, GATE_W, GATE_H, "arena_ashlar")
    arch(face, GATE_W / 2, 0, GATE_R, 28, ring=6, sink=-8, bars=True)
    coping(face, GATE_W, 72, depth=3)
    for j in range(76, 80):
        fill(face, 0, j, GATE_W, 1, "arena_voussoir", depth=1)
    for i in range(GATE_W):                                       # the tribune's balcony
        for j in range(GATE_H - 16, GATE_H):
            rx, ry, rw, rh = REG["arena_railing"]
            yy = rh - 1 - (j - (GATE_H - 16))
            if (rx + i % rw, ry + yy) in L.tex.PIXELS:
                face.cells[(i, j)] = (rx + i % rw, ry + yy, 1)
            elif j >= GATE_H - 16:
                face.cells.pop((i, j), None)
    m.relief(left, d, Y, face, (L.MITRE, L.MITRE))
    # the block's sides and the tribune's floor, back to the podium
    back = mul(n, -P(GATE_D))
    for s in (-1, 1):
        edge = add(c, mul(d, s * P(GATE_W / 2)))
        a, b = (add(edge, back), edge) if s < 0 else (edge, add(edge, back))
        _upright(m, a, b, c[1], GATE_H - 16, "arena_ashlar", 0)
    fl, fr = add(left, (0.0, P(GATE_H - 16), 0.0)), add(c, mul(d, P(GATE_W / 2)), (0.0, P(GATE_H - 16), 0.0))
    _flat(m, fl, fr, add(fl, back), add(fr, back), 0.0, "arena_voussoir")
    for s in (-1, 1):
        p = add(c, mul(d, s * P(GATE_W / 2 - 18)), mul(n, P(10)))
        ionic_column(m, p[0], p[2], c[1], 72)
    return m


def build_ruins():
    """Pieces for the near corners of the shot: a broken column and fallen ashlar."""
    col = Model("Arena_RuinColumn")
    vx, vy = REG["arena_voussoir"][0], REG["arena_voussoir"][1]
    L.drum(col, (0.0, 0.0), 0.0, 3, 7, (vx, vy + 12, 7, 3))
    L.annulus(col, (0.0, 0.0), P(3), L.face_radius(7), L.face_radius(5), (vx + 1, vy + 1), True)
    sh = REG["arena_shaft"]
    L.drum(col, (0.0, 0.0), P(3), 14, 5, (sh[0], sh[1] + 18, 5, 14))
    L.annulus(col, (0.0, 0.0), P(17), L.face_radius(5), 0, (vx + 6, vy + 6), True)
    blocks = Model("Arena_RuinBlocks")
    ashlar = {f: "arena_ashlar" for f in ("front", "back", "left", "right", "top")}
    blocks.box((-P(10), 0.0, -P(6)), (16, 8, 12), ashlar)
    blocks.box((P(8), 0.0, -P(2)), (9, 6, 9), ashlar)
    blocks.box((-P(6), P(8), -P(3)), (9, 6, 7), ashlar)
    return [col, blocks]


CLOTH = {"Arena_BannerRed": "arena_banner_red", "Arena_BannerTeal": "arena_banner_teal", "Arena_Drape": "arena_drape"}


def build_cloth():
    """Banners and the drape: cloth hung by their top rows, both sides, a quad per row of texels
    so each row moves as one in Environment/ClothWindLit."""
    models = []
    for name, region in CLOTH.items():
        m = Model(name)
        r = REG[region]
        m.cloth_rows((-P(r[2]) / 2, -P(r[3]), 0.0), X, Y, r)
        m.cloth_rows((P(r[2]) / 2, -P(r[3]), 0.01), NX, Y, r, flip_u=True)
        models.append(m)
    return models


def cloths():
    def define(name, region, mask_top, wave):
        rx, ry, rw, rh = REG[region]
        return {"name": name, "anchor": [rx, ry + 1, 0, rh - 2], "mask": [rx, ry + mask_top, rx + rw, ry + rh],
                "shift": [1.0, 0.0, 0.0, PX], "wave": list(wave), "push": [0.0, 0.001, 0.0, 0.0]}
    return [define("CombatArena_Cloth_BannerRed", "arena_banner_red", 2, (2.0, 14, 0.9, 0)),
            define("CombatArena_Cloth_BannerTeal", "arena_banner_teal", 2, (2.0, 14, 0.9, 0)),
            define("CombatArena_Cloth_Drape", "arena_drape", 2, (1.2, 20, 0.6, 0))]


def pieces():
    """Banners, the drape and the ruins, each placed by its pivot (a cloth's is the middle of its
    rod), facing the middle."""
    out = []

    def place(model, p, n, layer, material=""):
        yaw = math.degrees(math.atan2(-n[0], -n[2]))
        out.append({"model": model, "at": [round(c, 4) for c in p], "rotY": round(yaw, 3), "layer": layer,
                    "material": material})

    for k in range(HALF + 1):
        c = corner(k + 1)
        n = norm((-c[0], 0.0, -c[2]))
        if k % 2 == 0 or k == HALF:
            continue
        colour = "Red" if (k // 2) % 2 else "Teal"
        place("Arena_Banner" + colour, add(mul(c, 0.985), mul(n, 1.6), (0.0, BASE + P(PODIUM - 6), 0.0)), n,
              "PartialOccluders", "CombatArena_Cloth_Banner" + colour)
    for k in range(HALF + 1):                                     # up the lower arcade's piers
        if k % 2 == 0:
            continue
        o, d, glen, n = face_frame(k, WALK + TREAD * STEPS, BASE + P(PODIUM + STEPS * RISE))
        colour = "Teal" if k % 4 == 1 else "Red"
        place("Arena_Banner" + colour, add(o, mul(d, glen / 2), mul(n, 0.8), (0.0, P(TIER - 4), 0.0)), n,
              "PartialOccluders", "CombatArena_Cloth_Banner" + colour)
    c, d, n = gate_frame()
    place("Arena_Drape", add(c, mul(n, 0.6), (0.0, P(GATE_H - 2), 0.0)), n, "PartialOccluders", "CombatArena_Cloth_Drape")
    # ruins in the bottom corners of the idle shot, outside the teams' slots and in front of them
    for model, x, z, yaw in (("Arena_RuinColumn", -19.5, -17.0, 0.0), ("Arena_RuinBlocks", 20.5, -17.0, -20.0),
                             ("Arena_RuinBlocks", -25.0, -13.5, 35.0), ("Arena_RuinColumn", 25.5, -13.0, 0.0)):
        out.append({"model": model, "at": [x, 0.0, z], "rotY": yaw, "layer": "Buildings", "material": ""})
    return out


def crowd():
    """Every spectator: where they sit, which way the row runs, which of the twelve they are, and
    when in the cheer they are. A stair up the middle of every face stays clear."""
    rnd = random.Random(7)
    people = []
    for k in range(HALF + 1):
        for s in range(STEPS):
            back = WALK + TREAD * s + 1
            a, b = corner(k + 1, back), corner(k, back)
            d = norm(sub(b, a))
            length = math.dist(a, b)
            count = int(length / P(FAN_W))
            start = (length - count * P(FAN_W)) / 2
            y = BASE + P(PODIUM + RISE * (s + 1))
            for i in range(count):
                along = start + P(FAN_W) * (i + 0.5)
                if abs(along - length / 2) < P(AISLE) or rnd.random() < EMPTY_SEATS:
                    continue
                c = add(a, mul(d, along))
                people.append({"at": [round(c[0], 4), round(y, 4), round(c[2], 4)], "along": [round(d[0], 5), round(d[2], 5)],
                               "fan": rnd.randrange(FANS), "phase": round(rnd.random(), 3),
                               "rate": round(0.75 + 0.5 * rnd.random(), 3)})
    return people


def main():
    os.makedirs(MODEL_DIR, exist_ok=True)
    static = [build_floor(), *build_ring(), build_gate()]
    extra = build_ruins() + build_cloth()
    tris = {m.name: m.write(MODEL_DIR) for m in static + extra}
    keep = {m.name + ".obj" for m in static + extra} | {"material.mtl"}
    for name in os.listdir(MODEL_DIR):                            # models an earlier layout made
        if name.endswith(".obj") and name not in keep:
            os.remove(os.path.join(MODEL_DIR, name))
            meta = os.path.join(MODEL_DIR, name + ".meta")
            if os.path.exists(meta):
                os.remove(meta)
    L.write_text(os.path.join(MODEL_DIR, "material.mtl"),
                 ["newmtl scenery", "Kd 1.000000 1.000000 1.000000", "illum 0",
                  "map_Kd ../../SocialLobby/" + L.ATLAS])
    rx, ry, rw, rh = REG["arena_crowd"]
    people = crowd()
    layout = {
        "pixel": PX, "atlas": [L.AW, L.AH],
        "parts": [{"model": "Arena_Floor", "layer": "Ground", "collider": True},
                  {"model": "Arena_Walls", "layer": "Buildings", "collider": False},
                  {"model": "Arena_Stands", "layer": "Buildings", "collider": False},
                  {"model": "Arena_Gate", "layer": "Buildings", "collider": False}],
        "cloths": cloths(), "pieces": pieces(),
        "crowd": {"cell": [rx, ry, FAN_W, FAN_H], "cheerRow": FAN_H, "people": people},
    }
    L.write_text(MANIFEST, json.dumps(layout, indent=1).splitlines())
    print("models=%d triangles=%d spectators=%d (%d triangles) pieces=%d" %
          (len(tris), sum(tris.values()), len(people), 2 * len(people), len(layout["pieces"])))
    for name, count in tris.items():
        print("  %s %d" % (name, count))


if __name__ == "__main__":
    main()
