"""Shared animation building blocks: particle sets, motifs and shapes (skeletons: fx_punch.py)."""
import math

from core import (Frame, RAMPS, GOLD, EMBER, TAU, line, polyline, thick_line, disc, ellipse_fill, ring,
                  ellipse_ring, poly, star_pts, sparkle, plus, outline, fade, keep_dither, ease_out, ease_out3,
                  ease_in, lerp, clamp01, rng_for, stamp, stamp_c, glyph_size, iround)


def particle_set(seed, n, spread=TAU, base=0.0, vmin=0.55, vmax=1.0, smin=1, smax=2, even=True):
    rng = rng_for(seed)
    items = []
    for i in range(n):
        if even:
            a = base - spread / 2 + spread * (i + 0.5) / n + rng.uniform(-0.3, 0.3) * spread / n
        else:
            a = base + rng.uniform(-spread / 2, spread / 2)
        items.append((a, rng.uniform(vmin, vmax), rng.randint(smin, smax), rng.random()))
    return items


def fly(cx, cy, a, v, dist, t, gravity=0.0, ease=ease_out):
    d = dist * v * ease(t)
    return cx + math.cos(a) * d, cy + math.sin(a) * d + gravity * t * t


def layer_like(f):
    return Frame(f.w, f.h)


# ---------------------------------------------------------------- motifs
# Signature: motif(f, x, y, s, ramp, age, rng_value) where s is a size step (1..3) and age 0..1.

def mo_spark(f, x, y, s, ramp, age, rv=0.0):
    c = ramp.h if age < 0.45 else ramp.l
    sparkle(f, x, y, max(1, s), c, core=ramp.h)


def mo_pixel(f, x, y, s, ramp, age, rv=0.0):
    c = ramp.h if age < 0.35 else ramp.l if age < 0.7 else ramp.b
    for dx in range(max(1, s - 1) if s > 1 else 1):
        for dy in range(max(1, s - 1) if s > 1 else 1):
            f.set(x + dx, y + dy, c)


def mo_ember(f, x, y, s, ramp, age, rv=0.0):
    hot = EMBER[5 - min(4, int(age * 5))]
    cool = EMBER[max(1, 4 - min(3, int(age * 4)))]
    if s >= 2:
        f.set(x, y, hot)
        f.set(x + 1, y, cool)
        f.set(x, y + 1, cool)
        f.set(x, y - 1, hot)
    else:
        f.set(x, y, hot)


def mo_node(f, x, y, s, ramp, age, rv=0.0):
    lay = layer_like(f)
    r = 1.0 + 0.7 * s
    disc(lay, x, y, r, ramp.b)
    disc(lay, x - r * 0.35, y - r * 0.35, r * 0.45, ramp.l)
    lay.set(math.floor(x - r * 0.4), math.floor(y - r * 0.4), ramp.h)
    outline(f, lay, ramp.o)


def mo_bubble(f, x, y, s, ramp, age, rv=0.0):
    r = 1.5 + s
    ring(f, x, y, r, 1, ramp.l if age < 0.5 else ramp.b)
    f.set(x - r * 0.45, y - r * 0.45, ramp.h)


def mo_cube(f, x, y, s, ramp, age, rv=0.0):
    iso_cube(f, x, y, 2 + s, ramp)


def mo_glyph(f, x, y, s, ramp, age, rv=0.0):
    """Encrypted cipher rune: a 3x3 or 3x4 pattern chosen by rv."""
    pats = (
        ("###", "#..", "###"),
        ("#.#", "###", "..#"),
        (".#.", "###", "#.#"),
        ("##.", "#.#", ".##"),
        ("#..", "###", "#.."),
    )
    pat = pats[int(rv * len(pats)) % len(pats)]
    c = ramp.h if age < 0.4 else ramp.l
    for j, row in enumerate(pat):
        for i, ch in enumerate(row):
            if ch == "#":
                f.set(x - 1 + i, y - 1 + j, c)


def mo_snow(f, x, y, s, ramp, age, rv=0.0):
    c = ramp.h if age < 0.5 else ramp.l
    if s <= 1:
        plus(f, math.floor(x), math.floor(y), 1, c)
        return
    x, y = math.floor(x), math.floor(y)
    for i in range(-s, s + 1):
        f.set(x + i, y, c)
        f.set(x, y + i, c)
    for i in range(-(s - 1), s):
        f.set(x + i, y + i, ramp.l)
        f.set(x + i, y - i, ramp.l)
    f.set(x, y, ramp.h)


def mo_bolt(f, x, y, s, ramp, age, rv=0.0):
    """Tiny zig-zag spark for Forked."""
    c = ramp.h if age < 0.4 else ramp.l
    x, y = math.floor(x), math.floor(y)
    flip = 1 if rv < 0.5 else -1
    pts = [(x - 2 * flip, y - 3), (x, y - 1), (x - 1 * flip, y), (x + 2 * flip, y + 3)]
    if s <= 1:
        pts = pts[1:3] + [(x + flip, y + 2)]
    polyline(f, pts, c)


def mo_rock(f, x, y, s, ramp, age, rv=0.0):
    lay = layer_like(f)
    r = 1.6 + 1.0 * s
    k = 5
    pts = []
    for i in range(k):
        a = i * TAU / k + rv * 2.0
        rr = r * (0.75 + 0.35 * ((i * 7 + int(rv * 10)) % 3) / 2.0)
        pts.append((x + math.cos(a) * rr, y + math.sin(a) * rr))
    poly(lay, pts, ramp.b)
    lay.set(math.floor(x - r * 0.3), math.floor(y - r * 0.3), ramp.l)
    outline(f, lay, ramp.o)


def mo_glint(f, x, y, s, ramp, age, rv=0.0):
    c = GOLD.h if age < 0.4 else GOLD.l
    sparkle(f, x, y, max(1, s), c, core="ffffff")


def mo_coin(f, x, y, s, ramp, age, rv=0.0):
    name = ("coin0", "coin1", "coin2", "coin3")[int((rv * 4 + age * 6)) % 4]
    stamp_c(f, name, x, y, GOLD)


def mo_square(f, x, y, s, ramp, age, rv=0.0):
    lay = layer_like(f)
    w = 1 + s
    for dx in range(w):
        for dy in range(w):
            lay.set(x + dx, y + dy, ramp.l if (dx + dy) == 0 else ramp.b)
    outline(f, lay, ramp.o)


def mo_bit(f, x, y, s, ramp, age, rv=0.0):
    rows = ("bit1" if rv < 0.5 else "bit0")
    c = ramp.h if age < 0.4 else ramp.l
    for j, row in enumerate(__import__("core").GLYPHS[rows]):
        for i, ch in enumerate(row):
            if ch != ".":
                f.set(x - 1 + i, y - 2 + j, c)


def mo_rect(f, x, y, s, ramp, age, rv=0.0):
    """Glitched fragment: a bar with a magenta / cyan split."""
    w = 2 + s * 2
    h = 1 + (1 if rv > 0.5 else 0)
    x, y = math.floor(x), math.floor(y)
    for dx in range(w):
        for dy in range(h):
            f.set(x + dx, y + dy, ramp.h if age < 0.4 else ramp.l)
    for dy in range(h):
        f.set(x - 1, y + dy, "f04f78")
        f.set(x + w, y + dy, "8ff8e2")


def mo_shard(f, x, y, s, ramp, age, rv=0.0):
    shard(f, x, y, 4 + 2 * s, 2 + s * 0.6, rv * TAU, ramp)


def mo_heart(f, x, y, s, ramp, age, rv=0.0):
    from core import PINK
    stamp_c(f, "heart_s" if s <= 1 else "heart", x, y, PINK)


def mo_confetti(f, x, y, s, ramp, age, rv=0.0):
    cols = ("f04f78", "f9c22b", "4d9be6", "1ebc73", "a884f3", "fb6b1d")
    c = cols[int(rv * len(cols)) % len(cols)]
    x, y = math.floor(x), math.floor(y)
    f.set(x, y, c)
    if int(rv * 17 + age * 8) % 2:
        f.set(x + 1, y, c)
    else:
        f.set(x, y + 1, c)


def mo_arrow(f, x, y, s, ramp, age, rv=0.0):
    c = ramp.h if age < 0.4 else ramp.l
    x, y = math.floor(x), math.floor(y)
    f.set(x, y, c)
    f.set(x - 1, y - 1, c)
    f.set(x - 1, y + 1, c)
    if s > 1:
        f.set(x - 2, y - 2, ramp.b)
        f.set(x - 2, y + 2, ramp.b)


MOTIFS = {
    "none": mo_spark,
    "node": mo_node,
    "gas": mo_bubble,
    "block": mo_cube,
    "encrypted": mo_glyph,
    "burned": mo_ember,
    "frozen": mo_snow,
    "forked": mo_bolt,
    "mined": mo_rock,
    "staked": mo_coin,
    "compressed": mo_square,
    "bot": mo_bit,
    "glitched": mo_rect,
    "shard": mo_shard,
    "meme": mo_heart,
}


# ---------------------------------------------------------------- shapes

def iso_cube(f, cx, cy, s, ramp):
    """Small isometric cube with light top, base left and shade right faces, outlined."""
    lay = layer_like(f)
    cx, cy = math.floor(cx), math.floor(cy)
    s = max(2, int(s))
    top = [(cx, cy - s), (cx + s, cy - s // 2), (cx, cy), (cx - s, cy - s // 2)]
    left = [(cx - s, cy - s // 2), (cx, cy), (cx, cy + s), (cx - s, cy + s // 2)]
    right = [(cx, cy), (cx + s, cy - s // 2), (cx + s, cy + s // 2), (cx, cy + s)]
    poly(lay, left, ramp.b)
    poly(lay, right, ramp.s)
    poly(lay, top, ramp.l)
    lay.set(cx, cy - s + 1, ramp.h)
    outline(f, lay, ramp.o)


def shard(f, cx, cy, length, width, ang, ramp, outlined=True):
    ux, uy = math.cos(ang), math.sin(ang)
    vx, vy = -uy, ux
    tip = (cx + ux * length * 0.6, cy + uy * length * 0.6)
    back = (cx - ux * length * 0.4, cy - uy * length * 0.4)
    left = (cx + vx * width / 2, cy + vy * width / 2)
    right = (cx - vx * width / 2, cy - vy * width / 2)
    lay = layer_like(f)
    poly(lay, [tip, left, back], ramp.l)
    poly(lay, [tip, right, back], ramp.b)
    line(lay, back[0], back[1], tip[0], tip[1], ramp.h)
    if outlined:
        outline(f, lay, ramp.o)
    else:
        f.blit(lay)


def crescent(f, cx, cy, r, thick, ang, sweep, reveal, ramp, edge="h", aspect=1.0, rot=0.0):
    """Slash crescent centred on (cx, cy), drawn in a local frame rotated by rot whose bulge axis is
    squashed by aspect (<1 flattens the swing). The outer arc has radius r, the bite circle sits
    thick pixels towards the centre; ang is the arc's mid direction in the local frame, sweep its
    half-width in radians and reveal (0..1) how much of it has been drawn from the leading end."""
    ux, uy = math.cos(ang), math.sin(ang)
    bx, by = -ux * thick, -uy * thick
    a_start = ang - sweep
    span = 2 * sweep * reveal
    cr, sr = math.cos(-rot), math.sin(-rot)
    reach = r * 1.2
    for y in range(math.floor(cy - reach) - 1, math.ceil(cy + reach) + 1):
        for x in range(math.floor(cx - reach) - 1, math.ceil(cx + reach) + 1):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            lx = (dx * cr - dy * sr) / aspect
            ly = dx * sr + dy * cr
            d1 = math.hypot(lx, ly)
            d2 = math.hypot(lx - bx, ly - by)
            if d1 > r or d2 <= r:
                continue
            rel = (math.atan2(ly, lx) - a_start) % TAU
            if rel > span + 1e-6:
                continue
            depth = (r - d1) * aspect
            if depth < 1.0:
                c = getattr(ramp, edge)
            elif depth < 2.2:
                c = ramp.l
            else:
                c = ramp.b
            f.set(x, y, c)


def jag_star(f, cx, cy, ro, ri, n, rot, fill, rng, edge=None, inner=None):
    jit = [1.0 if i % 2 else rng.uniform(0.75, 1.15) for i in range(2 * n)]
    pts = star_pts(cx, cy, ro, ri, n, rot, jitter=jit)
    lay = layer_like(f)
    poly(lay, pts, fill)
    if inner:
        poly(lay, star_pts(cx, cy, ro * 0.55, ri * 0.55, n, rot, jitter=jit), inner)
    if edge:
        outline(f, lay, edge)
    else:
        f.blit(lay)


def speed_lines(f, x0, x1, ys, ramp, phase=0.0, rng=None):
    """Horizontal streaks between x0 and x1 at the given rows; phase 0..1 slides them left."""
    for k, y in enumerate(ys):
        span = (x1 - x0) * (0.45 + 0.55 * ((k * 37) % 10) / 10.0)
        start = x1 - span - (x1 - x0) * phase * (0.6 + 0.4 * ((k * 13) % 5) / 5.0)
        end = start + span * (1.0 - 0.6 * phase)
        c = ramp.h if k % 2 == 0 else ramp.l
        line(f, start, y, end, y, c)


def lightning(f, x0, y0, x1, y1, rng, segs=6, jitter=4.0, core="ffffff", glow=None, branches=0, depth=0):
    pts = [(x0, y0)]
    dx, dy = x1 - x0, y1 - y0
    ln = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / ln, dx / ln
    for i in range(1, segs):
        t = i / segs
        o = rng.uniform(-jitter, jitter)
        pts.append((x0 + dx * t + nx * o, y0 + dy * t + ny * o))
    pts.append((x1, y1))
    if glow:
        for a, b in zip(pts, pts[1:]):
            for ox, oy in ((1, 0), (0, 1)):
                line(f, a[0] + ox, a[1] + oy, b[0] + ox, b[1] + oy, glow)
    polyline(f, pts, core)
    for _ in range(branches):
        i = rng.randint(1, len(pts) - 2)
        bx, by = pts[i]
        ang = math.atan2(dy, dx) + rng.choice((-1, 1)) * rng.uniform(0.5, 1.1)
        bl = ln * rng.uniform(0.25, 0.45)
        lightning(f, bx, by, bx + math.cos(ang) * bl, by + math.sin(ang) * bl, rng, max(2, segs // 2),
                  jitter * 0.6, core, glow, 0, depth + 1)
    return pts


def cloud(f, cx, cy, r, ramp, rng, lumps=6, shade=True, outlined=True):
    lay = layer_like(f)
    blobs = [(cx, cy, r)]
    for i in range(lumps):
        a = i * TAU / lumps + rng.uniform(-0.3, 0.3)
        rr = r * rng.uniform(0.45, 0.7)
        d = r * rng.uniform(0.55, 0.8)
        blobs.append((cx + math.cos(a) * d, cy + math.sin(a) * d * 0.8, rr))
    for bx, by, br in blobs:
        disc(lay, bx, by, br, ramp.b)
    if shade:
        for bx, by, br in blobs:
            disc(lay, bx - br * 0.25, by - br * 0.3, br * 0.6, ramp.l)
        for bx, by, br in blobs:
            disc(lay, bx - br * 0.35, by - br * 0.45, br * 0.25, ramp.h)
        # shadowed underside
        for (x, y) in list(lay.px):
            if (x, y + 2) not in lay.px and lay.px[(x, y)] == ramp.b:
                lay.px[(x, y)] = ramp.s
    if outlined:
        outline(f, lay, ramp.o)
    else:
        f.blit(lay)


def flame_tongue(f, x, base_y, height, width, sway, ramp_cols, outlined_col=None):
    """One flame tongue rising from (x, base_y): layered teardrops, hot core."""
    lay = layer_like(f)
    cols = ramp_cols
    for k, c in enumerate(cols):
        sc = 1.0 - k * 0.24
        h = height * sc
        w = width * sc
        pts = []
        steps = 10
        for i in range(steps + 1):
            t = i / steps
            yy = base_y - h * t
            ww = w * math.sin(math.pi * (0.15 + 0.85 * (1 - t))) * (1 - t * 0.85)
            xx = x + sway * t * t * height * 0.35
            pts.append((xx - ww / 2, yy))
        for i in range(steps, -1, -1):
            t = i / steps
            yy = base_y - h * t
            ww = w * math.sin(math.pi * (0.15 + 0.85 * (1 - t))) * (1 - t * 0.85)
            xx = x + sway * t * t * height * 0.35
            pts.append((xx + ww / 2, yy))
        poly(lay, pts, c)
    if outlined_col:
        outline(f, lay, outlined_col)
    else:
        f.blit(lay)


# The impact / gather / aura skeletons live in fx_punch.py (flash, held peak, shockwave, spark streaks).
