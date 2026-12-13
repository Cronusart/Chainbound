"""Punch layer: flashy, dynamic timing for the combat VFX generator.

The shared skeletons here replace the quiet first-pass ones in fx_common. Every effect follows one
beat structure, drawn at 24 fps for hits and 18-20 fps for casts and auras:

  flash  one frame, the largest and brightest silhouette: a jagged palette-white burst with a rim in
         the effect colour and a long four-ray glint. This frame is what reads as "the hit".
  peak   two frames of the type's own shape held still while a thick shockwave and the sparks keep
         moving, which gives the hit-stop feel without stopping the battle clock.
  break  the shockwave thins and breaks into arcs, sparks slow down and shrink, debris falls with
         gravity and heavier hits leave smoke. The last frame keeps a few pixels so nothing pops
         off a blank cell.

Sparks are motion streaks whose tail length follows their current speed, so they are long right
after the hit and settle into dots. Everything stays on Resurrect 64: the flash white is the
palette's ffffff and all other tones come from the effect's own ramp.
"""
import math

from core import (Frame, Ramp, TAU, line, thick_line, disc, ellipse_fill, ring, ellipse_ring, poly, star_pts,
                  sparkle, outline, fade, ease_out, ease_out3, ease_in, lerp, clamp01, rng_for)
from fx_common import particle_set, fly

WHITE = "ffffff"


# ---------------------------------------------------------------- building blocks

def hot(ramp):
    """The ramp with its highlight pushed to palette white, for flash edges and spark heads."""
    return Ramp(ramp.o, ramp.s, ramp.b, ramp.l, WHITE)


def rim_of(ramp):
    """Rim colour for a white flash: the highlight, or the light tone when the highlight is already white."""
    return ramp.l if ramp.h == WHITE else ramp.h


def glint(f, cx, cy, length, c, rot=0.0, thick_len=0.0):
    """Four long thin rays crossing at (cx, cy); thick_len doubles them near the centre so they taper."""
    for j in range(4):
        a = rot + j * math.pi / 2
        ca, sa = math.cos(a), math.sin(a)
        line(f, cx, cy, cx + ca * length, cy + sa * length, c)
        if thick_len > 0:
            px, py = -sa, ca
            line(f, cx + px, cy + py, cx + px + ca * thick_len, cy + py + sa * thick_len, c)


def white_burst(f, cx, cy, ro, ri, n, rot, rng, rim):
    """Flash silhouette: a jagged white star with a one-pixel rim in the effect colour."""
    lay = Frame(f.w, f.h)
    jit = [1.0 if i % 2 else rng.uniform(0.78, 1.22) for i in range(2 * n)]
    poly(lay, star_pts(cx, cy, ro, ri, n, rot, jitter=jit), WHITE)
    outline(f, lay, rim)


def _shape_ring(f, shape, cx, cy, r, w, c, dash=None):
    """Annulus of outer radius r and width w as a circle, diamond or square."""
    if shape == "circle":
        ring(f, cx, cy, r, w, c, dash=dash)
        return
    for y in range(math.floor(cy - r) - 1, math.ceil(cy + r) + 1):
        for x in range(math.floor(cx - r) - 1, math.ceil(cx + r) + 1):
            dx, dy = abs(x + 0.5 - cx), abs(y + 0.5 - cy)
            d = dx + dy if shape == "diamond" else max(dx, dy)
            if r - w < d <= r:
                if dash and int((x + y) / 3) % 2:
                    continue
                f.set(x, y, c)


def shock(f, shape, cx, cy, r, w, body, edge=WHITE, dash=None):
    """Shockwave: an annulus in the body colour with a bright leading (outer) edge."""
    if not shape:
        return
    w = max(1, int(round(w)))
    _shape_ring(f, shape, cx, cy, r, w, body, dash=dash)
    if edge and w >= 2:
        _shape_ring(f, shape, cx, cy, r, 1, edge, dash=dash)


def spark_set(seed, n, spread=TAU, base=0.0, vmin=0.55, vmax=1.0):
    rng = rng_for(seed)
    out = []
    for i in range(n):
        a = base - spread / 2 + spread * (i + 0.5) / n + rng.uniform(-0.4, 0.4) * spread / n
        out.append((a, rng.uniform(vmin, vmax), rng.random()))
    return out


def draw_sparks(f, cx, cy, sparks, t, dist, ramp, r0=0.0, gravity=0.0, width=1, keep=0.25):
    """Sparks as motion streaks. The head flies out on an ease-out curve and the tail length follows
    the current speed. Past t = 0.55 they drop out one at a time; `keep` of them last to the end."""
    for (a, v, rv) in sparks:
        if t > 0.55 and rv < (t - 0.55) / 0.45 * (1.0 - keep):
            continue
        ca, sa = math.cos(a), math.sin(a)
        d = r0 + dist * v * ease_out(t)
        speed = dist * v * 2.0 * (1.0 - t)
        ln = min(dist * 0.42, speed * 0.16)
        hx, hy = cx + ca * d, cy + sa * d + gravity * t * t
        if ln >= 2.0:
            tt = max(0.0, t - 0.08)
            tx, ty = cx + ca * (d - ln), cy + sa * (d - ln) + gravity * tt * tt
            mx, my = (hx + tx) / 2.0, (hy + ty) / 2.0
            line(f, tx, ty, mx, my, ramp.b if t < 0.6 else ramp.s)
            if width > 1 and t < 0.45:
                thick_line(f, mx, my, hx, hy, ramp.l, width)
            else:
                line(f, mx, my, hx, hy, ramp.l if t < 0.6 else ramp.b)
        f.set(hx, hy, WHITE if t < 0.4 else ramp.h if t < 0.75 else ramp.l)


def smoke_puff(f, x, y, r, dark, mid, level):
    """A soft puff (dark body, lighter top-left lobe) thinned by ordered dither."""
    lay = Frame(f.w, f.h)
    disc(lay, x, y, r, dark)
    disc(lay, x - r * 0.3, y - r * 0.35, r * 0.6, mid)
    fade(lay, level)
    f.blit(lay)


def arc_point(cx, cy, r, theta, aspect, rot):
    """World position of the point at local angle theta on a squashed, rotated arc (see crescent)."""
    lx, ly = math.cos(theta) * r * aspect, math.sin(theta) * r
    return (cx + lx * math.cos(rot) - ly * math.sin(rot),
            cy + lx * math.sin(rot) + ly * math.cos(rot))


def crescent_band(f, cx, cy, r, thick, ang, sweep, w0, w1, ramp, aspect=1.0, rot=0.0, edge=WHITE):
    """Slash smear: the crescent of fx_common.crescent, shown only between w0 and w1 (0..1 along the
    swing, 1 = the leading end) and shaded in bands: a white edge, then highlight, light and base
    towards the inside. The trailing part of the smear sits one band darker."""
    ux, uy = math.cos(ang), math.sin(ang)
    bx, by = -ux * thick, -uy * thick
    a_start = ang - sweep
    span = 2 * sweep
    lo, hi = span * w0, span * w1
    if hi - lo <= 1e-6:
        return
    cr, sr = math.cos(-rot), math.sin(-rot)
    tones = [edge, ramp.h, ramp.l, ramp.b, ramp.s]
    reach = r * 1.2
    for y in range(math.floor(cy - reach) - 1, math.ceil(cy + reach) + 1):
        for x in range(math.floor(cx - reach) - 1, math.ceil(cx + reach) + 1):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            lx = (dx * cr - dy * sr) / aspect
            ly = dx * sr + dy * cr
            d1 = math.hypot(lx, ly)
            if d1 > r or math.hypot(lx - bx, ly - by) <= r:
                continue
            rel = (math.atan2(ly, lx) - a_start) % TAU
            if rel < lo - 1e-6 or rel > hi + 1e-6:
                continue
            depth = (r - d1) * aspect
            band = 0 if depth < 1.0 else 1 if depth < 2.5 else 2 if depth < 4.5 else 3
            if (hi - rel) / (hi - lo) > 0.6:
                band += 1
            f.set(x, y, tones[min(4, band)])


# ---------------------------------------------------------------- skeletons

def impact_skeleton(size, n, ramp, seed, motif, *, points=8, ro=0.38, ri=0.15, n_debris=8, debris_dist=0.46,
                    ring_w=4, core=None, peak=None, flash=None, gravity=0.0, debris_size=(1, 2), ring_on=True,
                    rays_on=True, ring_dash=None, shape=None, n_sparks=None, smoke=None, spark_gravity=None):
    """Flash -> held peak with a shockwave -> sparks, debris and smoke breaking up.

    The type hooks keep their first-pass meaning: flash draws over the white burst, peak is the type
    shape held for two frames, core(k) and the debris motif carry the break-up. shape picks the
    shockwave outline ("circle", "diamond", "square" or "none"); it defaults to a circle when ring_on."""
    cx = cy = size / 2.0
    sc = size / 64.0
    rng = rng_for(seed)
    rot = rng.uniform(0, TAU)
    hr = hot(ramp)
    if shape is None:
        shape = "circle" if ring_on else None
    elif shape == "none":
        shape = None
    debris = particle_set(seed + "d", n_debris, smin=debris_size[0], smax=debris_size[1])
    sparks = spark_set(seed + "s", n_sparks or max(6, round(8 * sc)))
    sg = (gravity if spark_gravity is None else spark_gravity) * size * 0.6
    srng = rng_for(seed + "m")
    puffs = [(srng.uniform(0, TAU), srng.uniform(0.12, 0.3), srng.uniform(0.7, 1.0)) for _ in range(5)]
    spark_w = 2 if size >= 64 else 1
    n_break = max(2, n - 3)
    frames = []
    for i in range(n):
        f = Frame(size, size)
        if i == 0:
            white_burst(f, cx, cy, size * 0.28, size * 0.11, max(6, points), rot, rng_for(seed + "w"), rim_of(ramp))
            glint(f, cx, cy, size * 0.47, WHITE, rot + math.pi / 4, thick_len=size * 0.16)
            if flash:
                flash(f, cx, cy, size, rng)
        elif i <= 2:
            hold = i == 2
            under = Frame(size, size)
            disc(under, cx, cy, size * (0.15 if not hold else 0.1), WHITE)
            shock(under, shape or "circle", cx, cy, size * (0.25 if not hold else 0.33),
                  max(2.0, ring_w * sc * (1.0 if not hold else 0.7)), ramp.h if not hold else ramp.l)
            f.blit(under)
            if peak:
                peak(f, cx, cy, size, rng)
            else:
                poly(f, star_pts(cx, cy, size * ro, size * ri, points, rot), ramp.l)
                poly(f, star_pts(cx, cy, size * ro * 0.6, size * ri * 0.6, points, rot), ramp.h)
            draw_sparks(f, cx, cy, sparks, 0.1 if not hold else 0.3, size * 0.5, hr, r0=size * 0.1, gravity=sg,
                        width=spark_w)
        else:
            k = (i - 3) / max(1, n_break - 1)
            if smoke and k >= 0.15:
                dark, mid = smoke
                for (a, d, rr) in puffs:
                    px = cx + math.cos(a) * size * d * (0.8 + 0.4 * k)
                    py = cy + math.sin(a) * size * d * 0.6 - k * size * 0.12
                    smoke_puff(f, px, py, size * lerp(0.05, 0.09, k) * rr, dark, mid,
                               lerp(0.85, 0.15, (k - 0.15) / 0.85))
            ring_layer = Frame(size, size)
            if shape and k < 0.85:
                r = size * lerp(0.39, 0.48, ease_out(k))
                w = max(1, round(lerp(ring_w * sc * 0.55, 1, min(1.0, k * 1.6))))
                dash = (ring_dash or (0.7, 1.0, rot)) if k > 0.15 else None
                shock(ring_layer, shape, cx, cy, r, w, ramp.l if k < 0.3 else ramp.b,
                      edge=ramp.h if k < 0.2 else None, dash=dash)
            if rays_on and k < 0.5:
                rr0 = size * lerp(0.39, 0.48, ease_out(k))
                for j in range(points):
                    a = rot + j * TAU / points
                    r0 = rr0 + 2 + k * size * 0.05
                    r1 = r0 + size * 0.1 * (1 - k * 1.6)
                    line(ring_layer, cx + math.cos(a) * r0, cy + math.sin(a) * r0,
                         cx + math.cos(a) * r1, cy + math.sin(a) * r1, ramp.l if k < 0.3 else ramp.b)
            if k > 0.25:
                fade(ring_layer, lerp(1.0, 0.0, (k - 0.25) / 0.6))
            layer = Frame(size, size)
            if core:
                core(layer, cx, cy, size, k, rng)
            if k > 0.5:
                fade(layer, lerp(1.0, 0.2, (k - 0.5) / 0.5))
            bits = Frame(size, size)
            for (a, v, s, rv) in debris:
                if k > 0.45 and rv < (k - 0.45) / 0.55 * 0.8:
                    continue
                x, y = fly(cx, cy, a, v, size * debris_dist, min(1.0, k + 0.3), gravity * size)
                sz = (s if k < 0.55 else max(1, s - 1)) + (1 if size >= 96 else 0)
                motif(bits, x, y, sz, ramp, k, rv)
            f.blit(ring_layer)
            f.blit(layer)
            draw_sparks(f, cx, cy, sparks, lerp(0.48, 1.0, k), size * 0.5, hr, r0=size * 0.1, gravity=sg,
                        width=spark_w)
            f.blit(bits)
        frames.append(f)
    return frames


def gather_skeleton(size, n, ramp, seed, motif, *, n_parts=9, r_start=0.44, swirl=0.8, flash_ramp=None,
                    ring_on=True, ellipse=0.8, finish=None):
    """Charge-up: motifs accelerate inward on streaks that lengthen as they speed up while a ring
    tightens and a white core swells and pulses; then a release burst (white star and glint, with the
    type's finish shape drawn over it), a shockwave with sparks, and an afterglow."""
    cx = cy = size / 2.0
    sc = size / 64.0
    parts = particle_set(seed, n_parts, smin=2, smax=3)
    fr = flash_ramp or ramp
    hr = hot(fr)
    sparks = spark_set(seed + "r", 8)
    release = 3
    gather = max(2, n - release)
    frames = []
    for i in range(n):
        f = Frame(size, size)
        if i < gather:
            t = i / max(1, gather - 1)
            rr = size * r_start * (1.0 - ease_in(t) * 0.82)
            if ring_on:
                ellipse_ring(f, cx, cy, rr, rr * ellipse, 1 if t < 0.35 else 2, ramp.l if t < 0.5 else ramp.h,
                             dash=(0.9, 1.25, t * 3.0))
            for (a, v, s, rv) in parts:
                ang = a + swirl * t * TAU / 4
                d = size * r_start * v * (1.0 - ease_in(t))
                x = cx + math.cos(ang) * d
                y = cy + math.sin(ang) * d * ellipse
                if d > 3:
                    tail = min(size * 0.18, 2.0 + t * size * 0.16)
                    bx = cx + math.cos(ang - 0.18) * (d + tail)
                    by = cy + math.sin(ang - 0.18) * (d + tail) * ellipse
                    line(f, bx, by, x, y, ramp.b if t < 0.4 else ramp.l)
                    if sc >= 1 and t > 0.3:
                        line(f, bx, by + 1, x, y + 1, ramp.b)
                motif(f, x, y, s if t < 0.65 else 1, ramp, 1 - t, rv)
            if t > 0.25:
                cr = size * lerp(0.03, 0.11, (t - 0.25) / 0.75) + (1.0 if i % 2 else 0.0)
                disc(f, cx, cy, cr + 1.5, fr.l)
                disc(f, cx, cy, cr, WHITE)
            if t > 0.6:
                sparkle(f, cx, cy, 2 + int(t * 5 * sc), WHITE, core=WHITE)
        else:
            k = i - gather
            if k == 0:
                white_burst(f, cx, cy, size * 0.25, size * 0.09, 8, 0.0, rng_for(seed + "b"), rim_of(fr))
                glint(f, cx, cy, size * 0.42, WHITE, math.pi / 4, thick_len=size * 0.12)
                if finish:
                    finish(f, cx, cy, size, 0)
            elif k == 1:
                shock(f, "circle", cx, cy, size * 0.25, 3 * sc, fr.h)
                draw_sparks(f, cx, cy, sparks, 0.3, size * 0.45, hr, r0=size * 0.1)
                sparkle(f, cx, cy, 3, WHITE)
            else:
                shock(f, "circle", cx, cy, size * 0.34, 1, fr.l, edge=None, dash=(0.5, 0.79, 0.0))
                draw_sparks(f, cx, cy, sparks, 0.75, size * 0.45, hr, r0=size * 0.1)
                for j in range(4):
                    a = math.pi / 4 + j * math.pi / 2
                    sparkle(f, cx + math.cos(a) * size * 0.2, cy + math.sin(a) * size * 0.2, 2, fr.h)
        frames.append(f)
    return frames


def aura_skeleton(size, n, ramp, seed, motif, *, n_parts=10, ground=0.84, rise=0.66, ring_ramp=None,
                  streaks=6, height=None):
    """Power-up flourish around the user: a white ground flash, a pillar of light that shoots up the
    body and thins out, tapered light streaks with white heads, motifs rising and swaying, a crown of
    sparkles at the top, and a bright ground ring that spreads and dithers away. height > size gives
    the tall 64 x 96 canvas that climbs from the feet past a Chainling's head."""
    W = size
    H = height or size
    cx = W / 2.0
    gy = H * ground
    rr = ring_ramp or ramp
    rng = rng_for(seed)
    parts = [(rng.uniform(-0.34, 0.34), rng.uniform(0.0, 0.4), rng.randint(2, 3), rng.random()) for _ in range(n_parts)]
    lines = [(rng.uniform(-0.3, 0.3), rng.uniform(0.0, 0.3), rng.uniform(0.14, 0.26)) for _ in range(streaks)]
    crown = [(rng.uniform(-0.28, 0.28), rng.uniform(-0.06, 0.06), rng.random()) for _ in range(4)]
    top_y = gy - H * 0.82
    frames = []
    for i in range(n):
        t = i / max(1, n - 1)
        f = Frame(W, H)
        ring_layer = Frame(W, H)
        if i == 0:
            ellipse_fill(ring_layer, cx, gy, W * 0.24, W * 0.075, WHITE)
            ellipse_ring(ring_layer, cx, gy, W * 0.28, W * 0.09, 1, rr.h)
        else:
            rx = W * lerp(0.2, 0.46, ease_out(t))
            ry = rx * 0.3
            ellipse_ring(ring_layer, cx, gy, rx, ry, 3 if t < 0.25 else 2 if t < 0.5 else 1, rr.l if t < 0.4 else rr.b)
            ellipse_ring(ring_layer, cx, gy, rx, ry, 1, WHITE if t < 0.3 else rr.h if t < 0.55 else rr.l)
            if t < 0.45:
                ellipse_ring(ring_layer, cx, gy, rx * 0.6, ry * 0.6, 1, rr.h)
        if t > 0.5:
            fade(ring_layer, lerp(1.0, 0.0, (t - 0.5) / 0.5))
        f.blit(ring_layer)

        if 0 < t < 0.55:
            pt = t / 0.55
            top = gy - H * 0.84 * ease_out3(min(1.0, pt * 1.7))
            half = W * 0.1 * (1.0 - pt) + 1.0
            col = Frame(W, H)
            span = max(1.0, gy - top)
            for y in range(math.floor(top), math.floor(gy)):
                hw = half * (1.0 - 0.6 * (gy - y) / span)
                for x in range(math.floor(cx - hw), math.floor(cx + hw) + 1):
                    inner = abs(x + 0.5 - cx) <= hw * 0.45
                    col.set(x, y, (WHITE if pt < 0.5 else rr.h) if inner else rr.l)
            fade(col, lerp(0.7, 0.2, pt))
            f.blit(col)

        for (ox, delay, ln) in lines:
            lt = clamp01((t - delay) / 0.5)
            if lt <= 0 or lt >= 1:
                continue
            x = cx + ox * W
            y1 = gy - H * 0.82 * ease_out3(lt)
            y0 = min(gy, y1 + H * ln * (1.0 - lt * 0.7))
            ym = (y0 + y1) / 2.0
            line(f, x, y0, x, y1, rr.b if lt > 0.5 else rr.l)
            line(f, x + 1, ym, x + 1, y1, rr.l)
            f.set(x, y1, WHITE)
            f.set(x + 1, y1, WHITE if lt < 0.6 else rr.h)

        for (ox, delay, s, rv) in parts:
            lt = clamp01((t - delay) / (1.0 - delay + 1e-6))
            if lt <= 0:
                continue
            if t > 0.6 and rv < (t - 0.6) / 0.4 * 0.75:
                continue
            x = cx + ox * W + math.sin(lt * 5 + rv * 6) * 2.0
            y = gy - H * rise * ease_out(lt)
            motif(f, x, y, s if lt < 0.55 else max(1, s - 1), ramp, lt, rv)

        if 0.3 <= t <= 0.62:
            for (ox, oy, rv) in crown:
                if (i + int(rv * 3)) % 2:
                    sparkle(f, cx + ox * W, top_y + 6 + oy * H, 2 if rv > 0.5 else 1, WHITE, core=WHITE)
        frames.append(f)
    return frames


def flash_frame(size_w, size_h, cx, cy, ramp, seed, scale=1.0):
    """A stand-alone flash cell (white burst + glint) for effects that lack one."""
    f = Frame(size_w, size_h)
    s = min(size_w, size_h) * scale
    white_burst(f, cx, cy, s * 0.26, s * 0.1, 8, 0.4, rng_for(seed + "fx"), rim_of(ramp))
    glint(f, cx, cy, s * 0.44, WHITE, 0.4 + math.pi / 4, thick_len=s * 0.14)
    return f


def with_flash(frames, ramp, at, scale=1.0, seed="flash"):
    """Prepend a flash cell (same cell size) centred on `at` so the effect opens on a hit of light."""
    w, h = frames[0].w, frames[0].h
    return [flash_frame(w, h, at[0], at[1], ramp, seed, scale)] + list(frames)


def underlay_burst(frame, cx, cy, r, ramp, seed, glint_len=0.0):
    """Return a copy of frame with a white burst (and optional glint) drawn underneath its pixels."""
    g = Frame(frame.w, frame.h)
    white_burst(g, cx, cy, r, r * 0.4, 8, 0.3, rng_for(seed + "ub"), rim_of(ramp))
    if glint_len > 0:
        glint(g, cx, cy, glint_len, WHITE, 0.3 + math.pi / 4, thick_len=glint_len * 0.35)
    g.blit(frame)
    return g


def spray(frames, start, cx, cy, ramp, seed, dist, n=8, spread=TAU, base=0.0, gravity=0.0):
    """Overlay spark streaks flying from (cx, cy) on frames[start:]."""
    sparks = spark_set(seed + "sp", n, spread=spread, base=base)
    hr = hot(ramp)
    rest = len(frames) - start
    for j in range(start, len(frames)):
        tt = (j - start) / max(1, rest - 1)
        draw_sparks(frames[j], cx, cy, sparks, lerp(0.1, 1.0, tt), dist, hr, r0=dist * 0.15, gravity=gravity,
                    width=2 if frames[j].w >= 64 else 1)
    return frames
