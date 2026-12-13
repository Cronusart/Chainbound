"""Per-type effect sets: cast (gather), aura (utility flourish), strike, projectile, impact, heavy, multi."""
import math

from core import (Frame, RAMPS, GOLD, STEEL, CREAM, PINK, EMBER, TAU, line, polyline, thick_line, disc, ellipse_fill,
                  ring, ellipse_ring, poly, star_pts, sparkle, plus, outline, fade, keep_dither, recolor, ease_out,
                  ease_out3, ease_in, lerp, clamp01, rng_for, stamp, stamp_c, glyph_size, iround, GLYPHS)
from fx_common import (particle_set, fly, layer_like, MOTIFS, mo_spark, mo_pixel, mo_ember, mo_node, mo_bubble,
                       mo_cube, mo_glyph, mo_snow, mo_bolt, mo_rock, mo_glint, mo_coin, mo_square, mo_bit, mo_rect,
                       mo_shard, mo_heart, mo_confetti, mo_arrow, iso_cube, shard, crescent, jag_star, speed_lines,
                       lightning, cloud, flame_tongue)
from fx_punch import (WHITE, hot, glint, white_burst, shock, spark_set, draw_sparks, arc_point, crescent_band,
                      impact_skeleton, gather_skeleton, aura_skeleton)

CAST_FRAMES = 12
AURA_FRAMES = 13

# Smoke left by heavy hits: (dark, mid) per type; others use the ramp's outline and shade.
SMOKE = {
    "burned": ("3e3546", "625565"),
    "frozen": ("4d65b4", "8fd3ff"),
    "gas": ("0b8a8f", "0eaf9b"),
    "mined": ("625565", "7f708a"),
    "block": ("9e4539", "cd683d"),
    "staked": ("374e4a", "547e64"),
}

TYPE_NAMES = ("none", "node", "gas", "block", "encrypted", "burned", "frozen", "forked", "mined", "staked",
              "compressed", "bot", "glitched", "shard", "meme")
FOLDER = {
    "none": "Shared", "node": "Types/Node", "gas": "Types/Gas", "block": "Types/Block",
    "encrypted": "Types/Encrypted", "burned": "Types/Burned", "frozen": "Types/Frozen", "forked": "Types/Forked",
    "mined": "Types/Mined", "staked": "Types/Staked", "compressed": "Types/Compressed", "bot": "Types/Bot",
    "glitched": "Types/Glitched", "shard": "Types/Shard", "meme": "Types/Meme",
}
GROUP = {t: ("shared" if t == "none" else t) for t in TYPE_NAMES}


# ---------------------------------------------------------------- bespoke shapes

def padlock(f, cx, cy, s, ramp, open_frac=0.0):
    """Gold padlock: shackle arc above a body with a keyhole. s ~ body half-width."""
    lay = layer_like(f)
    bw, bh = s * 2, s * 1.6
    x0, y0 = cx - s, cy - bh * 0.2
    lift = open_frac * s * 0.7
    ring(lay, cx, y0 - lift, s * 0.72, 2, ramp.s, a0=math.pi, a1=TAU)
    for y in range(math.floor(y0), math.floor(y0 + bh)):
        for x in range(math.floor(x0), math.floor(x0 + bw)):
            c = ramp.l if y < y0 + 2 else ramp.b if x < x0 + bw - 2 else ramp.s
            lay.set(x, y, c)
    lay.set(math.floor(x0 + 1), math.floor(y0 + 1), ramp.h)
    kx, ky = math.floor(cx) - 1, math.floor(y0 + bh * 0.35)
    for dy in range(3):
        lay.set(kx, ky + dy, ramp.o)
    lay.set(kx, ky + 3, ramp.o)
    outline(f, lay, ramp.o)


def gear(f, cx, cy, r, teeth, rot, ramp, hole=0.35):
    lay = layer_like(f)
    disc(lay, cx, cy, r * 0.8, ramp.b)
    for i in range(teeth):
        a = rot + i * TAU / teeth
        tx, ty = cx + math.cos(a) * r * 0.85, cy + math.sin(a) * r * 0.85
        disc(lay, tx, ty, max(1.0, r * 0.22), ramp.b)
    disc(lay, cx - r * 0.2, cy - r * 0.25, r * 0.45, ramp.l)
    for (x, y) in list(lay.px):
        if (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 <= (r * hole) ** 2:
            del lay.px[(x, y)]
    outline(f, lay, ramp.o)


def diamond_ring(f, cx, cy, r, w, c, dash=None):
    for y in range(math.floor(cy - r) - 1, math.ceil(cy + r) + 1):
        for x in range(math.floor(cx - r) - 1, math.ceil(cx + r) + 1):
            d = abs(x + 0.5 - cx) + abs(y + 0.5 - cy)
            if r - w < d <= r:
                if dash and (int((x + y) / dash) % 2):
                    continue
                f.set(x, y, c)


def node_web(f, cx, cy, r, ramp, rot, n=6, bead=2):
    pts = [(cx + math.cos(rot + i * TAU / n) * r, cy + math.sin(rot + i * TAU / n) * r) for i in range(n)]
    for (x, y) in pts:
        line(f, cx, cy, x, y, ramp.l)
    for a, b in zip(pts, pts[1:] + pts[:1]):
        line(f, a[0], a[1], b[0], b[1], ramp.b)
    for (x, y) in pts:
        mo_node(f, x, y, bead, ramp, 0.0)
    mo_node(f, cx, cy, bead + 1, ramp, 0.0)


def glitch_cluster(f, cx, cy, size, rng, ramp, n=9, spread=1.0, k=0.0):
    sc = max(1.0, size / 64.0)
    for i in range(n):
        w = int(rng.randint(3, 9) * sc)
        h = int(rng.randint(1, 3) * sc)
        ox = rng.uniform(-0.38, 0.38) * size * spread
        oy = rng.uniform(-0.3, 0.3) * size * spread
        x0 = math.floor(cx + ox - w / 2)
        y0 = math.floor(cy + oy)
        shift = rng.choice((-2, -1, 1, 2))
        col = ramp.h if rng.random() < 0.45 else ramp.l if rng.random() < 0.6 else ramp.b
        for dx in range(w):
            for dy in range(h):
                f.set(x0 + dx, y0 + dy, col)
        for dy in range(h):
            f.set(x0 - 1 + (shift if shift < 0 else 0), y0 + dy, "f04f78")
            f.set(x0 + w + (shift if shift > 0 else 0), y0 + dy, "8ff8e2")


def stake(f, x, base_y, height, ramp, width=3):
    """Pointed stake / spike rising from base_y."""
    lay = layer_like(f)
    poly(lay, [(x - width / 2, base_y), (x + width / 2, base_y), (x + 0.5, base_y - height), (x - 0.5, base_y - height)], ramp.b)
    line(lay, x - width / 2 + 1, base_y - 1, x, base_y - height + 1, ramp.l)
    outline(f, lay, ramp.o)


# ---------------------------------------------------------------- impact hooks per type

def make_impact(t, size=64, n=10, heavy=False):
    ramp = RAMPS[t]
    seed = f"{t}-impact-{size}"
    motif = MOTIFS[t]
    kw = dict(n_debris=10 if heavy else 8)
    if heavy:
        kw["smoke"] = SMOKE.get(t, (ramp.o, ramp.s))
        kw["n_sparks"] = 12
    scale = size / 64.0

    if t == "none":
        return impact_skeleton(size, n, ramp, seed, mo_spark, points=8, **kw)

    if t == "node":
        def peak(f, cx, cy, s, rng):
            disc(f, cx, cy, s * 0.2, ramp.h)
            node_web(f, cx, cy, s * 0.3, ramp, rng.uniform(0, TAU), n=6, bead=2 if not heavy else 3)

        def core(f, cx, cy, s, k, rng):
            if k < 0.5:
                node_web(f, cx, cy, s * lerp(0.32, 0.42, k), ramp, 0.4 + k, n=6, bead=1)
        return impact_skeleton(size, n, ramp, seed, mo_node, peak=peak, core=core, rays_on=False,
                               ring_dash=(0.5, 1.05, 0.0), **kw)

    if t == "gas":
        def peak(f, cx, cy, s, rng):
            cloud(f, cx, cy, s * 0.2, ramp, rng_for(seed + "p"), lumps=7)

        def core(f, cx, cy, s, k, rng):
            if k < 0.75:
                c2 = Frame(f.w, f.h)
                cloud(c2, cx, cy - k * s * 0.08, s * lerp(0.22, 0.3, k), ramp, rng_for(seed + "c"), lumps=8)
                hole = s * lerp(0.05, 0.24, k)
                for (x, y) in list(c2.px):
                    if (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 < hole * hole:
                        del c2.px[(x, y)]
                fade(c2, lerp(1.0, 0.45, k))
                f.blit(c2)
        return impact_skeleton(size, n, ramp, seed, mo_bubble, peak=peak, core=core, rays_on=False, ring_on=False,
                               shape="none", debris_size=(1, 2), **kw)

    if t == "block":
        def peak(f, cx, cy, s, rng):
            diamond_ring(f, cx, cy, s * 0.3, 3, ramp.h)
            iso_cube(f, cx - s * 0.1, cy + s * 0.02, int(5 * scale), ramp)
            iso_cube(f, cx + s * 0.11, cy + s * 0.05, int(4 * scale), ramp)
            iso_cube(f, cx + s * 0.01, cy - s * 0.12, int(4 * scale), ramp)

        def core(f, cx, cy, s, k, rng):
            diamond_ring(f, cx, cy, s * lerp(0.3, 0.42, ease_out(k)), 2 if k < 0.5 else 1,
                         ramp.l if k < 0.5 else ramp.b, dash=None if k < 0.4 else 3)
        return impact_skeleton(size, n, ramp, seed, mo_cube, peak=peak, core=core, ring_on=False, rays_on=False,
                               shape="diamond", debris_size=(1, 3), gravity=0.12, **kw)

    if t == "encrypted":
        def flash(f, cx, cy, s, rng):
            padlock(f, cx, cy, s * 0.11, GOLD, open_frac=1.0)

        def peak(f, cx, cy, s, rng):
            ring(f, cx, cy, s * 0.34, 3, ramp.l, dash=(0.35, 0.52, 0.1))
            padlock(f, cx, cy + 1, s * 0.13, GOLD, open_frac=0.0)

        def core(f, cx, cy, s, k, rng):
            if k < 0.55:
                padlock(f, cx, cy + 1, s * 0.13, GOLD)
            rr = s * lerp(0.3, 0.44, k)
            for j in range(10):
                a = j * TAU / 10 + k * 1.2
                mo_glyph(f, cx + math.cos(a) * rr, cy + math.sin(a) * rr, 1, ramp, k, j / 10.0)
        return impact_skeleton(size, n, ramp, seed, mo_glyph, flash=flash, peak=peak, core=core, rays_on=False,
                               ring_dash=(0.25, 0.5, 0.0), **kw)

    if t == "burned":
        def flash(f, cx, cy, s, rng):
            disc(f, cx, cy, s * 0.1, EMBER[5])
            sparkle(f, cx, cy, int(s * 0.12), EMBER[5], core="ffffff")

        def flames(f, cx, cy, s, k, rng, count=6):
            r2 = rng_for(seed + "fl")
            for j in range(count):
                off = (j - (count - 1) / 2.0) / count
                h = s * (0.42 - abs(off) * 0.35) * lerp(1.0, 0.45, k)
                w = s * 0.13 * lerp(1.0, 0.6, k)
                x = cx + off * s * 0.62
                flame_tongue(f, x, cy + s * 0.2, h, w, off * 2 + r2.uniform(-0.3, 0.3),
                             [EMBER[1], EMBER[2], EMBER[4], EMBER[5]], outlined_col=EMBER[0])

        def peak(f, cx, cy, s, rng):
            disc(f, cx, cy + s * 0.08, s * 0.24, EMBER[3])
            flames(f, cx, cy, s, 0.0, rng)
            disc(f, cx, cy + s * 0.12, s * 0.09, EMBER[5])

        def core(f, cx, cy, s, k, rng):
            if k < 0.8:
                flames(f, cx, cy, s, k, rng, count=5)
        return impact_skeleton(size, n, ramp, seed, mo_ember, flash=flash, peak=peak, core=core, rays_on=False,
                               shape="circle", gravity=-0.18, spark_gravity=0.1, debris_size=(1, 2), **kw)

    if t == "frozen":
        def spikes(f, cx, cy, s, length, rot, count=8):
            for j in range(count):
                a = rot + j * TAU / count
                ln = s * length * (1.0 if j % 2 == 0 else 0.7)
                shard(f, cx + math.cos(a) * ln * 0.45, cy + math.sin(a) * ln * 0.45, ln, max(3.0, ln * 0.3), a, ramp)

        def peak(f, cx, cy, s, rng):
            spikes(f, cx, cy, s, 0.42, rng.uniform(0, TAU))
            mo_snow(f, cx, cy, 3, ramp, 0.0)

        def core(f, cx, cy, s, k, rng):
            if k < 0.45:
                spikes(f, cx, cy, s, lerp(0.42, 0.5, k), 0.3, count=8)
        return impact_skeleton(size, n, ramp, seed, mo_snow, peak=peak, core=core, ring_w=2, rays_on=False,
                               debris_size=(1, 3), **kw)

    if t == "forked":
        def bolts(f, cx, cy, s, k, rng, count=6):
            r2 = rng_for(seed + str(int(k * 10)))
            for j in range(count):
                a = j * TAU / count + r2.uniform(-0.3, 0.3)
                ln = s * lerp(0.34, 0.46, k)
                lightning(f, cx, cy, cx + math.cos(a) * ln, cy + math.sin(a) * ln, r2, segs=4, jitter=s * 0.05,
                          core=ramp.h, glow=ramp.l, branches=1 if k < 0.3 else 0)

        def peak(f, cx, cy, s, rng):
            disc(f, cx, cy, s * 0.12, ramp.l)
            bolts(f, cx, cy, s, 0.0, rng)
            disc(f, cx, cy, s * 0.07, ramp.h)

        def core(f, cx, cy, s, k, rng):
            if k < 0.55:
                bolts(f, cx, cy, s, k, rng, count=4)
        return impact_skeleton(size, n, ramp, seed, mo_bolt, peak=peak, core=core, ring_w=2, rays_on=False, **kw)

    if t == "mined":
        def peak(f, cx, cy, s, rng):
            jag_star(f, cx, cy, s * 0.3, s * 0.13, 7, rng.uniform(0, TAU), ramp.l, rng, edge=ramp.o, inner=ramp.h)
            mo_glint(f, cx + s * 0.12, cy - s * 0.1, 3, ramp, 0.0)

        def core(f, cx, cy, s, k, rng):
            ellipse_ring(f, cx, cy + s * 0.3, s * lerp(0.2, 0.46, k), s * lerp(0.06, 0.12, k), 2 if k < 0.4 else 1,
                         ramp.l if k < 0.4 else ramp.b)
            if k < 0.6:
                for j in range(3):
                    mo_glint(f, cx + math.cos(j * 2.1 + k * 3) * s * 0.3, cy + math.sin(j * 2.1 + k * 3) * s * 0.24,
                             2 if k < 0.3 else 1, ramp, k)
        return impact_skeleton(size, n, ramp, seed, mo_rock, peak=peak, core=core, ring_on=False, rays_on=False,
                               shape="circle", gravity=0.22, debris_size=(1, 2), **kw)

    if t == "staked":
        def peak(f, cx, cy, s, rng):
            ring(f, cx, cy, s * 0.3, 3, ramp.h)
            for j in range(3):
                stamp_c(f, ("coin0", "coin1", "coin3")[j], cx + (j - 1) * s * 0.14, cy - abs(j - 1) * s * 0.05, GOLD)
            sparkle(f, cx, cy - s * 0.14, 3, GOLD.h, core="ffffff")

        def core(f, cx, cy, s, k, rng):
            if k < 0.5:
                for j in range(4):
                    a = j * TAU / 4 + math.pi / 4
                    stake(f, cx + math.cos(a) * s * 0.26, cy + s * 0.26, s * lerp(0.28, 0.12, k * 2), ramp, 3)
        return impact_skeleton(size, n, ramp, seed, mo_coin, peak=peak, core=core, rays_on=False, gravity=0.2,
                               debris_size=(1, 2), **kw)

    if t == "compressed":
        def flash(f, cx, cy, s, rng):
            for j in range(4):
                a = j * TAU / 4 + math.pi / 4
                d = s * 0.3
                x, y = cx + math.cos(a) * d, cy + math.sin(a) * d
                thick_line(f, x, y, cx + math.cos(a) * s * 0.1, cy + math.sin(a) * s * 0.1, ramp.l, 3)
                mo_arrow(f, cx + math.cos(a) * s * 0.1, cy + math.sin(a) * s * 0.1, 2, ramp, 0.0)
            disc(f, cx, cy, s * 0.06, ramp.h)

        def peak(f, cx, cy, s, rng):
            lay = layer_like(f)
            half = s * 0.09
            for y in range(math.floor(cy - half), math.ceil(cy + half)):
                for x in range(math.floor(cx - half), math.ceil(cx + half)):
                    lay.set(x, y, ramp.h)
            outline(f, lay, ramp.l)
            diamond_ring(f, cx, cy, s * 0.34, 3, ramp.l)

        def core(f, cx, cy, s, k, rng):
            r = s * lerp(0.3, 0.41, ease_out(k))
            w = 2 if k < 0.5 else 1
            for y in range(math.floor(cy - r), math.ceil(cy + r)):
                for x in range(math.floor(cx - r), math.ceil(cx + r)):
                    dx, dy = abs(x + 0.5 - cx), abs(y + 0.5 - cy)
                    m = max(dx, dy)
                    if r - w < m <= r:
                        f.set(x, y, ramp.l if k < 0.4 else ramp.b)
        return impact_skeleton(size, n, ramp, seed, mo_square, flash=flash, peak=peak, core=core, ring_on=False,
                               rays_on=False, shape="square", **kw)

    if t == "bot":
        def peak(f, cx, cy, s, rng):
            ring(f, cx, cy, s * 0.36, 2, ramp.l)
            gear(f, cx, cy, s * 0.2, 8, 0.0, STEEL)
            disc(f, cx, cy, s * 0.05, ramp.h)

        def core(f, cx, cy, s, k, rng):
            if k < 0.6:
                gear(f, cx, cy, s * lerp(0.2, 0.12, k), 8, k * 1.6, STEEL)
            for j in range(4):
                a = j * TAU / 4
                r0, r1 = s * 0.22, s * lerp(0.3, 0.46, k)
                x1, y1 = cx + math.cos(a) * r1, cy + math.sin(a) * r1
                xm, ym = cx + math.cos(a) * (r0 + r1) / 2, cy + math.sin(a) * (r0 + r1) / 2
                polyline(f, [(cx + math.cos(a) * r0, cy + math.sin(a) * r0), (xm, ym),
                             (xm + math.cos(a + math.pi / 2) * 3, ym + math.sin(a + math.pi / 2) * 3), (x1, y1)],
                         ramp.l if k < 0.5 else ramp.b)
                f.set(x1, y1, ramp.h)
        return impact_skeleton(size, n, ramp, seed, mo_bit, peak=peak, core=core, rays_on=False, ring_w=2, **kw)

    if t == "glitched":
        def flash(f, cx, cy, s, rng):
            glitch_cluster(f, cx, cy, s * 0.5, rng_for(seed + "f"), ramp, n=5)

        def peak(f, cx, cy, s, rng):
            glitch_cluster(f, cx, cy, s, rng_for(seed + "p"), ramp, n=14, spread=0.8)
            for y in range(math.floor(cy - s * 0.08), math.floor(cy + s * 0.08)):
                for x in range(math.floor(cx - s * 0.22), math.floor(cx + s * 0.22)):
                    if (x + y) % 3:
                        f.set(x, y, ramp.h)

        def core(f, cx, cy, s, k, rng):
            r2 = rng_for(seed + str(int(k * 10)))
            glitch_cluster(f, cx + (r2.random() - 0.5) * 4, cy, s, r2, ramp, n=int(lerp(12, 4, k)), spread=lerp(0.9, 1.3, k))
        return impact_skeleton(size, n, ramp, seed, mo_rect, flash=flash, peak=peak, core=core, ring_on=False,
                               rays_on=False, shape="none", **kw)

    if t == "shard":
        def peak(f, cx, cy, s, rng):
            rot = rng.uniform(0, TAU)
            for j in range(8):
                a = rot + j * TAU / 8
                ln = s * (0.4 if j % 2 == 0 else 0.28)
                shard(f, cx + math.cos(a) * ln * 0.45, cy + math.sin(a) * ln * 0.45, ln, ln * 0.32, a, ramp)
            sparkle(f, cx, cy, 4, ramp.h)

        return impact_skeleton(size, n, ramp, seed, mo_shard, peak=peak, ring_w=2, rays_on=True, gravity=0.16,
                               debris_size=(1, 3), **kw)

    if t == "meme":
        def flash(f, cx, cy, s, rng):
            jag_star(f, cx, cy, s * 0.2, s * 0.09, 7, 0.3, ramp.l, rng_for(seed + "f"), edge=ramp.o)

        def peak(f, cx, cy, s, rng):
            jag_star(f, cx, cy, s * 0.4, s * 0.2, 9, 0.1, ramp.b, rng_for(seed + "p"), edge=ramp.o, inner=ramp.h)
            stamp_c(f, "bang", cx, cy, CREAM)

        def core(f, cx, cy, s, k, rng):
            if k < 0.35:
                jag_star(f, cx, cy, s * 0.3, s * 0.16, 9, 0.1 + k, ramp.l, rng_for(seed + "c"), edge=ramp.o)
            for j in range(6):
                a = j * TAU / 6 + 0.4
                mo_confetti(f, *fly(cx, cy, a, 0.9, s * 0.45, k, s * 0.1), 1, ramp, k, j / 6.0)
        return impact_skeleton(size, n, ramp, seed, mo_heart, flash=flash, peak=peak, core=core, rays_on=False,
                               ring_w=2, gravity=-0.05, debris_size=(1, 2), **kw)

    raise KeyError(t)


# ---------------------------------------------------------------- strikes

SLASH_ROT = -0.75      # local bulge axis points up-right, so the swing reads upper-left to lower-right
SLASH_ASPECT = 0.55


def strike_slash(ramp, seed, size=64, n=7, arcs=1, spark_motif=mo_spark, edge="h", sweep=1.2, r_frac=0.46,
                 spacing=0.13):
    """Diagonal swoosh. A thin white glint traces the swing, the smear lands thick with a white leading
    edge and speed lines, then erodes from its trailing end while sparks fly off along the swing and the
    type's motif scatters from the tip. arcs > 1 draws parallel claw marks."""
    cx, cy = size * 0.42, size * 0.56
    sc = size / 64.0
    hr = hot(ramp)
    r = size * r_frac
    ax, ay = math.cos(SLASH_ROT), math.sin(SLASH_ROT)
    reveals = (0.45, 0.9, 1.0, 1.0, 1.0, 1.0, 1.0)
    erodes = (0.0, 0.0, 0.12, 0.38, 0.6, 0.78, 0.9)
    thick = (2.0, 10.0, 11.0, 8.0, 6.0, 4.0, 2.0)
    ex, ey = arc_point(cx, cy, r - 2, sweep, SLASH_ASPECT, SLASH_ROT)
    px, py = arc_point(cx, cy, r - 2, sweep - 0.15, SLASH_ASPECT, SLASH_ROT)
    swing = math.atan2(ey - py, ex - px)
    sparks = spark_set(seed + "sw", 6, spread=1.1, base=swing, vmin=0.6, vmax=1.0)
    spark_t = (0.0, 0.0, 0.1, 0.3, 0.5, 0.72, 0.92)
    frames = []
    for i in range(n):
        f = Frame(size, size)
        for a_i in range(arcs):
            off = (a_i - (arcs - 1) / 2.0) * size * spacing
            ox, oy = cx + ax * off, cy + ay * off
            th = thick[i] * sc / (arcs ** 0.35)
            if i == 0:
                crescent_band(f, ox, oy, r, max(1.5, th), 0.0, sweep, 0.0, reveals[0], hr, aspect=SLASH_ASPECT,
                              rot=SLASH_ROT, edge=WHITE)
                continue
            crescent_band(f, ox, oy, r, th, 0.0, sweep, erodes[i], reveals[i], hr if i <= 2 else ramp,
                          aspect=SLASH_ASPECT, rot=SLASH_ROT, edge=WHITE if i <= 2 else ramp.h)
            if i <= 2:
                crescent_band(f, ox, oy, r * 1.14, 1.2, 0.0, sweep * 0.85, max(0.0, reveals[i] - 0.6),
                              reveals[i] * 0.9, ramp, aspect=SLASH_ASPECT, rot=SLASH_ROT, edge=ramp.l)
        if i == 0:
            gx, gy = arc_point(cx, cy, r - 1, -sweep + 2 * sweep * reveals[0], SLASH_ASPECT, SLASH_ROT)
            sparkle(f, gx, gy, 3, WHITE)
        if i >= 2:
            k = (i - 2) / max(1, n - 3)
            draw_sparks(f, ex, ey, sparks, spark_t[min(i, len(spark_t) - 1)], size * 0.34, hr, gravity=size * 0.08,
                        width=2 if size >= 64 else 1)
            for j in range(4):
                spark_motif(f, ex + (j - 1.5) * 4 + k * 7, ey - j * 2 + k * 3, 1 if j % 2 else 2, ramp, k, j / 4.0)
        if i >= 4:
            fade(f, lerp(1.0, 0.35, (i - 4) / max(1, n - 5)))
        frames.append(f)
    return frames


def strike_blunt(ramp, seed, size=64, n=7, motif=mo_spark, edge=None):
    """Blunt hit: speed lines and a white star on contact, a held jagged burst inside a thick shockwave,
    then sparks and motif debris spraying out."""
    cx, cy = size * 0.55, size * 0.5
    sc = size / 64.0
    hr = hot(ramp)
    sparks = spark_set(seed + "bs", 8)
    frames = []
    for i in range(n):
        f = Frame(size, size)
        if i <= 1:
            speed_lines(f, 2, cx - size * 0.1, [cy - 8, cy - 3, cy + 2, cy + 7, cy + 11], hr, phase=0.3 * i)
        if i == 0:
            jag_star(f, cx, cy, size * 0.2, size * 0.08, 6, 0.2, WHITE, rng_for(seed + "a"), edge=ramp.h)
        elif i <= 2:
            shock(f, "circle", cx, cy, size * (0.3 if i == 1 else 0.37), (3 if i == 1 else 2) * sc, ramp.h)
            jag_star(f, cx, cy, size * (0.36 if i == 1 else 0.32), size * 0.15, 8, 0.25, ramp.l, rng_for(seed + "b"),
                     edge=edge or ramp.b, inner=WHITE if i == 1 else ramp.h)
            draw_sparks(f, cx, cy, sparks, 0.12 if i == 1 else 0.3, size * 0.48, hr, r0=size * 0.12,
                        width=2 if size >= 64 else 1)
        else:
            kk = (i - 3) / max(1, n - 4)
            ring(f, cx, cy, size * lerp(0.41, 0.48, ease_out(kk)), 2 if kk < 0.4 else 1,
                 ramp.l if kk < 0.4 else ramp.b, dash=(0.7, 1.0, 0.3) if kk > 0.2 else None)
            for (a, v, s, rv) in particle_set(seed + "d", 7, smin=1, smax=2):
                motif(f, *fly(cx, cy, a, v, size * 0.45, kk * 0.7 + 0.3), s, ramp, kk, rv)
            draw_sparks(f, cx, cy, sparks, lerp(0.5, 1.0, kk), size * 0.48, hr, r0=size * 0.12)
            if kk > 0.35:
                fade(f, lerp(1.0, 0.35, (kk - 0.35) / 0.65))
        frames.append(f)
    return frames


def strike_pierce(ramp, seed, size=64, n=7, motif=mo_spark):
    """Thrust: a white line shoots forward, the spear of light lands with a burst at its tip and speed
    lines, then a ring and sparks spread from the tip."""
    cy = size * 0.5
    tipx = size * 0.82
    hr = hot(ramp)
    sparks = spark_set(seed + "ps", 7, spread=2.2, base=0.0)
    frames = []
    for i in range(n):
        f = Frame(size, size)
        if i == 0:
            line(f, 2, cy, size * 0.5, cy, WHITE)
            line(f, 2, cy - 2, size * 0.3, cy - 2, ramp.l)
            line(f, 4, cy + 2, size * 0.26, cy + 2, ramp.l)
        elif i <= 2:
            w = 4 if i == 1 else 3
            poly(f, [(2, cy - w + 2), (tipx - 8, cy - w), (tipx + 2, cy), (tipx - 8, cy + w), (2, cy + w - 2)], ramp.l)
            poly(f, [(6, cy - 1), (tipx - 8, cy - 2), (tipx, cy), (tipx - 8, cy + 2), (6, cy + 1)], ramp.h)
            line(f, 6, cy, tipx, cy, WHITE)
            for yy in (cy - 7, cy + 7):
                line(f, size * 0.1 + i * 4, yy, size * 0.45 + i * 4, yy, ramp.l)
            white_burst(f, tipx, cy, size * (0.16 if i == 1 else 0.12), size * 0.06, 6, 0.3, rng_for(seed + "t"), ramp.h)
            draw_sparks(f, tipx, cy, sparks, 0.12 if i == 1 else 0.32, size * 0.3, hr, r0=size * 0.04)
        else:
            kk = (i - 3) / max(1, n - 4)
            x0 = lerp(10, tipx - 6, kk)
            if kk < 0.7:
                for x in range(int(x0), int(tipx)):
                    if (x // 3) % 2 == 0:
                        f.set(x, cy, ramp.l if kk < 0.4 else ramp.b)
            shock(f, "circle", tipx, cy, size * lerp(0.14, 0.26, ease_out(kk)), 2 if kk < 0.4 else 1,
                  ramp.l if kk < 0.4 else ramp.b, edge=ramp.h if kk < 0.3 else None)
            for (a, v, s, rv) in particle_set(seed + "p", 5, spread=2.4, base=0.0):
                motif(f, *fly(tipx, cy, a, v, size * 0.25, kk * 0.7 + 0.3), s, ramp, kk, rv)
            draw_sparks(f, tipx, cy, sparks, lerp(0.5, 1.0, kk), size * 0.3, hr, r0=size * 0.04)
            if kk > 0.4:
                fade(f, lerp(1.0, 0.35, (kk - 0.4) / 0.6))
        frames.append(f)
    return frames


def add_contact_punch(frames, start, x, y, ramp, seed, size):
    """Contact accent for the bespoke strikes: a small white burst on the contact frame, then spark
    streaks flying out from it on every later frame."""
    hr = hot(ramp)
    sparks = spark_set(seed + "cp", 6)
    rest = len(frames) - start
    for j, f in enumerate(frames[start:]):
        t = j / max(1, rest - 1)
        if j == 0:
            white_burst(f, x, y, size * 0.13, size * 0.05, 6, 0.3, rng_for(seed + "cw"), ramp.h)
        draw_sparks(f, x, y, sparks, lerp(0.12, 1.0, t), size * 0.36, hr, r0=size * 0.06)
    return frames


# Contact frame and point (fractions of the cell) for the bespoke strikes.
CONTACT = {
    "forked": (2, 0.8, 0.78),
    "node": (2, 0.65, 0.79),
    "gas": (3, 0.72, 0.52),
    "block": (2, 0.55, 0.6),
    "encrypted": (2, 0.5, 0.5),
    "staked": (1, 0.55, 0.5),
    "compressed": (2, 0.5, 0.5),
    "glitched": (1, 0.5, 0.5),
}


def _make_strike_base(t, size=64):
    ramp = RAMPS[t]
    seed = f"{t}-strike"
    if t == "none":
        return strike_slash(ramp, seed, size)
    if t == "burned":
        fr = strike_slash(RAMPS["burned"], seed, size, arcs=3, spark_motif=mo_ember, edge="h", sweep=1.0, r_frac=0.4,
                          spacing=0.16)
        return fr
    if t == "frozen":
        fr = strike_slash(ramp, seed, size, spark_motif=mo_snow)
        cx, cy, rf = size * 0.42, size * 0.56, 0.46
        for i, f in enumerate(fr[2:], start=2):
            kk = (i - 2) / 3.0
            if kk < 0.8:
                for j in range(5):
                    la = -1.0 + j * 0.5
                    lx, ly = math.cos(la) * size * rf * SLASH_ASPECT, math.sin(la) * size * rf
                    x = cx + lx * math.cos(SLASH_ROT) - ly * math.sin(SLASH_ROT)
                    y = cy + lx * math.sin(SLASH_ROT) + ly * math.cos(SLASH_ROT)
                    out = math.atan2(y - cy, x - cx)
                    shard(f, x, y, size * 0.13 * (1 - kk * 0.5), 3.5, out, ramp)
        return fr
    if t == "shard":
        fr = strike_slash(ramp, seed, size, spark_motif=mo_shard, edge="h")
        return fr
    if t == "bot":
        return strike_slash(RAMPS["bot"], seed, size, arcs=3, spark_motif=mo_bit, sweep=0.95, r_frac=0.4,
                            spacing=0.16)
    if t == "forked":
        frames = []
        cx, cy = size * 0.5, size * 0.5
        for i in range(6):
            f = Frame(size, size)
            r2 = rng_for(seed + str(i))
            if i < 4:
                reach = (0.5, 0.9, 1.0, 1.0)[i]
                x0, y0 = size * 0.18, size * 0.2
                x1, y1 = lerp(x0, size * 0.82, reach), lerp(y0, size * 0.8, reach)
                lightning(f, x0, y0, x1, y1, r2, segs=6, jitter=size * 0.06, core=ramp.h, glow=ramp.l,
                          branches=2 if i >= 1 else 0)
            if i >= 2:
                kk = (i - 2) / 3.0
                ring(f, size * 0.78, size * 0.74, size * lerp(0.08, 0.2, kk), 1, ramp.l)
                for (a, v, s, rv) in particle_set(seed + "p", 5):
                    mo_bolt(f, *fly(size * 0.78, size * 0.74, a, v, size * 0.2, kk + 0.2), s, ramp, kk, rv)
            if i >= 4:
                fade(f, 0.5 if i == 4 else 0.25)
            frames.append(f)
        return frames
    if t == "node":
        frames = []
        cx, cy = size * 0.44, size * 0.5
        for i in range(6):
            f = Frame(size, size)
            reveal = (0.35, 0.7, 1.0, 1.0, 1.0, 1.0)[i]
            beads = 7
            pts = []
            for j in range(beads):
                tt = j / (beads - 1)
                if tt > reveal:
                    break
                a = -0.15 - 1.1 + 2.2 * tt
                pts.append((cx + math.cos(a) * size * 0.36, cy + math.sin(a) * size * 0.36))
            if i < 4:
                polyline(f, pts, ramp.l)
                for j, (x, y) in enumerate(pts):
                    mo_node(f, x, y, 2 if j == len(pts) - 1 else 1, ramp, 0.0)
            if i >= 2:
                kk = (i - 2) / 3.0
                tx, ty = pts[-1] if pts else (cx, cy)
                ring(f, tx, ty, size * lerp(0.06, 0.18, kk), 1, ramp.l)
            if i >= 4:
                fade(f, 0.45 if i == 4 else 0.2)
            frames.append(f)
        return frames
    if t == "gas":
        frames = []
        cx, cy = size * 0.52, size * 0.52
        for i in range(6):
            f = Frame(size, size)
            k = i / 5.0
            r2 = rng_for(seed)
            for j in range(4):
                tt = clamp01(k * 1.6 - j * 0.2)
                if tt <= 0 or tt >= 1:
                    continue
                x = lerp(size * 0.12, size * 0.78, ease_out(tt))
                cloud(f, x, cy + math.sin(j * 1.7) * 4, size * lerp(0.07, 0.16, tt), ramp, rng_for(seed + str(j)), lumps=5)
            if k > 0.5:
                fade(f, lerp(1.0, 0.35, (k - 0.5) / 0.5))
            frames.append(f)
        return frames
    if t == "block":
        frames = []
        cx, cy = size * 0.55, size * 0.52
        drops = (-0.32, -0.12, 0.04, 0.04, 0.04, 0.04)
        for i in range(6):
            f = Frame(size, size)
            if i <= 2:
                iso_cube(f, cx, cy + drops[i] * size, 9, ramp)
                if i < 2:
                    for j in range(3):
                        line(f, cx - 6 + j * 6, cy + drops[i] * size - 14, cx - 6 + j * 6, cy + drops[i] * size - 20, ramp.l)
            if i >= 2:
                kk = (i - 2) / 3.0
                ellipse_ring(f, cx, cy + size * 0.16, size * lerp(0.18, 0.42, kk), size * lerp(0.05, 0.11, kk), 2, ramp.l)
                for (a, v, s, rv) in particle_set(seed + "d", 6, spread=2.6, base=-math.pi / 2):
                    mo_cube(f, *fly(cx, cy + size * 0.1, a, v, size * 0.36, kk + 0.15, size * 0.18), 1, ramp, kk, rv)
            if i >= 4:
                fade(f, 0.5 if i == 4 else 0.25)
            frames.append(f)
        return frames
    if t == "encrypted":
        frames = []
        cx, cy = size * 0.5, size * 0.5
        for i in range(6):
            f = Frame(size, size)
            d = size * (0.42, 0.3, 0.22, 0.22, 0.24, 0.26)[i]
            for sx in (-1, 1):
                for sy in (-1, 1):
                    x, y = cx + sx * d, cy + sy * d
                    line(f, x, y, x - sx * 6, y, ramp.l if i < 3 else ramp.h)
                    line(f, x, y, x, y - sy * 6, ramp.l if i < 3 else ramp.h)
            if i == 2:
                padlock(f, cx, cy, size * 0.1, GOLD)
            if i >= 3:
                kk = (i - 3) / 2.0
                padlock(f, cx, cy, size * 0.1, GOLD)
                ring(f, cx, cy, size * lerp(0.18, 0.34, kk), 1, ramp.l, dash=(0.25, 0.5, 0.0))
            if i >= 4:
                fade(f, 0.55 if i == 4 else 0.25)
            frames.append(f)
        return frames
    if t == "mined":
        frames = strike_blunt(ramp, seed, size, motif=mo_rock, edge=ramp.o)
        for i, f in enumerate(frames):
            if 1 <= i <= 3:
                for j in range(3):
                    mo_glint(f, size * 0.55 + (j - 1) * 9, size * 0.38 + (j % 2) * 7, 2, ramp, 0.0)
        return frames
    if t == "staked":
        frames = []
        cx, base = size * 0.55, size * 0.78
        heights = (0.12, 0.42, 0.5, 0.5, 0.45, 0.4)
        for i in range(6):
            f = Frame(size, size)
            for j, off in enumerate((-0.16, 0.0, 0.16)):
                h = size * heights[i] * (0.75 if j != 1 else 1.0)
                stake(f, cx + off * size, base, h, ramp, 4)
            ellipse_ring(f, cx, base, size * lerp(0.18, 0.36, i / 5.0), size * 0.06, 1, ramp.l)
            if i == 1:
                sparkle(f, cx, base - size * 0.5, 3, ramp.h)
            if i >= 2:
                for (a, v, s, rv) in particle_set(seed + "c", 4, spread=2.0, base=-math.pi / 2):
                    mo_coin(f, *fly(cx, base - size * 0.3, a, v, size * 0.3, (i - 2) / 3.0, size * 0.2), 1, ramp, i / 5.0, rv)
            if i >= 4:
                fade(f, 0.5 if i == 4 else 0.25)
            frames.append(f)
        return frames
    if t == "compressed":
        frames = []
        cx, cy = size * 0.5, size * 0.5
        gaps = (0.4, 0.22, 0.06, 0.06, 0.1, 0.14)
        for i in range(6):
            f = Frame(size, size)
            g = size * gaps[i]
            for sx in (-1, 1):
                lay = layer_like(f)
                x0 = cx + sx * g
                x1 = x0 + sx * 6
                for y in range(int(cy - 14), int(cy + 14)):
                    for x in range(int(min(x0, x1)), int(max(x0, x1))):
                        lay.set(x, y, ramp.b if abs(x - x0) > 2 else ramp.l)
                outline(f, lay, ramp.o)
            if i == 2:
                plus(f, int(cx), int(cy), 6, ramp.h)
            if i >= 3:
                kk = (i - 3) / 2.0
                for sy in (-1, 1):
                    line(f, cx - 12, cy + sy * (16 + kk * 8), cx + 12, cy + sy * (16 + kk * 8), ramp.l)
            if i >= 4:
                fade(f, 0.5 if i == 4 else 0.25)
            frames.append(f)
        return frames
    if t == "glitched":
        frames = []
        cx, cy = size * 0.5, size * 0.5
        for i in range(6):
            f = Frame(size, size)
            r2 = rng_for(seed + str(i))
            if i <= 3:
                band = (6, 12, 16, 10)[i]
                for y in range(int(cy - band), int(cy + band)):
                    shift = r2.choice((-3, 0, 0, 2, 4)) if (y // 2) % 2 else 0
                    x0, x1 = size * 0.1 + shift, size * 0.9 + shift
                    if r2.random() < 0.55:
                        line(f, x0, y, x1, y, ramp.h if r2.random() < 0.5 else ramp.l)
                        f.set(x0 - 1, y, "f04f78")
                        f.set(x1 + 1, y, "8ff8e2")
            if i >= 2:
                glitch_cluster(f, cx, cy, size, r2, ramp, n=6, spread=1.1)
            if i >= 4:
                fade(f, 0.5 if i == 4 else 0.25)
            frames.append(f)
        return frames
    if t == "meme":
        frames = strike_blunt(ramp, seed, size, motif=mo_heart, edge=ramp.o)
        for i, f in enumerate(frames):
            if i == 1:
                stamp_c(f, "bang", size * 0.55, size * 0.5, CREAM)
        return frames
    raise KeyError(t)


def make_strike(t, size=64):
    frames = _make_strike_base(t, size)
    if t in CONTACT:
        start, fx, fy = CONTACT[t]
        add_contact_punch(frames, start, size * fx, size * fy, RAMPS[t], f"{t}-strike", size)
    return frames


# ---------------------------------------------------------------- projectiles (loop, facing right)

def make_projectile(t):
    ramp = RAMPS[t]
    seed = f"{t}-proj"
    W, H = 48, 24
    cy = H / 2.0
    hx = W * 0.68
    frames = []
    for i in range(4):
        f = Frame(W, H)
        ph = i / 4.0
        ghost = Frame(W, H)
        for (dx, rx, ry, col, lvl) in ((8, 4.5, 3.0, ramp.l, 0.75), (15, 3.5, 2.4, ramp.b, 0.55),
                                        (22, 2.5, 1.7, ramp.s, 0.4)):
            g1 = Frame(W, H)
            ellipse_fill(g1, hx - dx - (i % 2), cy, rx, ry, col)
            fade(g1, lvl)
            ghost.blit(g1)
        for (yy, x0) in ((cy - 6, hx - 26 + (i % 2) * 4), (cy + 6, hx - 22 - (i % 2) * 4)):
            line(ghost, x0, yy, x0 + 8, yy, ramp.l)
        f.blit(ghost)
        if t in ("none", "node", "encrypted", "bot"):
            for j in range(5):
                tx = hx - 6 - j * 5 - (i % 2) * 2
                c = ramp.l if j < 2 else ramp.b
                if t == "encrypted":
                    mo_glyph(f, tx, cy + math.sin(j + i) * 2, 1, ramp, 0.3 + j * 0.15, ((i + j) % 5) / 5.0)
                elif t == "bot":
                    mo_bit(f, tx, cy + (2 if (j + i) % 2 else -2), 1, ramp, 0.3, ((i + j) % 2) * 0.9)
                else:
                    f.set(tx, cy, c)
                    if j < 2:
                        f.set(tx, cy + (1 if i % 2 else -1), c)
            if t == "none":
                lay = layer_like(f)
                disc(lay, hx, cy, 4.5 if i % 2 else 5.2, ramp.l)
                disc(lay, hx - 1, cy - 1, 2.6, ramp.h)
                outline(f, lay, ramp.s)
                sparkle(f, hx + 1, cy, 2 + (i % 2), ramp.h)
            elif t == "node":
                polyline(f, [(hx - 22, cy), (hx, cy)], ramp.b)
                mo_node(f, hx, cy, 3, ramp, 0.0)
            elif t == "encrypted":
                lay = layer_like(f)
                stamp(lay, "key", int(hx - 9), int(cy - 3), GOLD, mirror=False)
                f.blit(lay)
            elif t == "bot":
                lay = layer_like(f)
                ellipse_fill(lay, hx, cy, 6, 3.5, ramp.l)
                ellipse_fill(lay, hx + 1, cy - 1, 3, 1.5, ramp.h)
                outline(f, lay, ramp.o)
        elif t == "gas":
            r2 = rng_for(seed)
            for j in range(4):
                mo_bubble(f, hx - 9 - j * 6, cy + math.sin(j * 2 + i) * 3, 1 if j else 2, ramp, 0.4)
            cloud(f, hx, cy, 6 + (i % 2), ramp, rng_for(seed + str(i % 2)), lumps=5)
        elif t == "block":
            speed_lines(f, 2, hx - 9, [cy - 4, cy, cy + 4], ramp, phase=ph)
            iso_cube(f, hx, cy + 1, 5 if i % 2 == 0 else 6, ramp)
        elif t == "burned":
            r2 = rng_for(seed + str(i))
            for j in range(6):
                mo_ember(f, hx - 8 - j * 4 + r2.uniform(-1, 1), cy + r2.uniform(-3, 3), 2 if j < 2 else 1, ramp, j / 6.0)
            lay = layer_like(f)
            poly(lay, [(hx + 6, cy), (hx - 2, cy - 6 - (i % 2)), (hx - 16, cy - 2), (hx - 14 - 2 * (i % 2), cy),
                       (hx - 16, cy + 2), (hx - 2, cy + 6 + (i % 2))], EMBER[2])
            disc(lay, hx - 1, cy, 4.5, EMBER[3])
            disc(lay, hx, cy, 2.8, EMBER[4])
            disc(lay, hx + 1, cy - 1, 1.4, EMBER[5])
            outline(f, lay, EMBER[0])
        elif t == "frozen":
            for j in range(4):
                mo_snow(f, hx - 14 - j * 6, cy + (2 if (i + j) % 2 else -2), 1, ramp, 0.5)
            lay = layer_like(f)
            poly(lay, [(hx + 8, cy), (hx - 2, cy - 4), (hx - 12, cy - 2), (hx - 12, cy + 2), (hx - 2, cy + 4)], ramp.b)
            poly(lay, [(hx + 8, cy), (hx - 2, cy - 4), (hx - 12, cy - 2), (hx - 2, cy - 1)], ramp.l)
            line(lay, hx - 10, cy - 1, hx + 6, cy, ramp.h)
            outline(f, lay, ramp.o)
            if i % 2 == 0:
                sparkle(f, hx + 2, cy - 5, 2, ramp.h)
        elif t == "forked":
            r2 = rng_for(seed + str(i))
            lightning(f, 2, cy + r2.uniform(-3, 3), hx + 6, cy, r2, segs=6, jitter=4, core=ramp.h, glow=ramp.l, branches=1)
            disc(f, hx + 5, cy, 3, ramp.l)
            disc(f, hx + 5, cy, 1.6, ramp.h)
        elif t == "mined":
            speed_lines(f, 2, hx - 7, [cy - 3, cy + 1, cy + 4], RAMPS["mined"], phase=ph)
            mo_rock(f, hx, cy, 3, ramp, 0.0, (i % 4) / 4.0)
            mo_glint(f, hx + 1 + (i % 2), cy - 3, 1 + (i % 2), ramp, 0.2)
        elif t == "staked":
            for j in range(4):
                f.set(hx - 8 - j * 5, cy + (1 if (i + j) % 2 else -1), ramp.l if j < 2 else ramp.b)
                f.set(hx - 9 - j * 5, cy + (1 if (i + j) % 2 else -1), ramp.b)
            stamp_c(f, ("coin0", "coin1", "coin2", "coin3")[i], hx, cy, GOLD)
        elif t == "compressed":
            for j in range(3):
                mo_arrow(f, hx - 8 - j * 7 + (i % 2) * 2, cy, 2, ramp, 0.3)
            lay = layer_like(f)
            for y in range(int(cy - 4), int(cy + 4)):
                for x in range(int(hx - 4), int(hx + 4)):
                    lay.set(x, y, ramp.l if (x + y + i) % 4 else ramp.h)
            outline(f, lay, ramp.o)
        elif t == "glitched":
            r2 = rng_for(seed + str(i))
            glitch_cluster(f, hx - 8, cy, 26, r2, ramp, n=5, spread=0.8)
            lay = layer_like(f)
            for y in range(int(cy - 4), int(cy + 4)):
                for x in range(int(hx - 5), int(hx + 5)):
                    lay.set(x + (1 if (y + i) % 3 == 0 else 0), y, ramp.l if (x + y) % 2 else ramp.h)
            f.blit(lay)
            for y in range(int(cy - 4), int(cy + 4)):
                f.set(hx - 6 - (i % 2), y, "f04f78")
                f.set(hx + 6 + (i % 2), y, "8ff8e2")
        elif t == "shard":
            for j in range(3):
                f.set(hx - 9 - j * 6, cy + (1 if j % 2 else -1), ramp.l)
            shard(f, hx - 2, cy, 15, 7, (i * math.pi / 2) * 0.25, ramp)
            if i % 2:
                sparkle(f, hx + 4, cy - 4, 2, ramp.h)
        elif t == "meme":
            for j in range(3):
                mo_confetti(f, hx - 10 - j * 6, cy + (j % 2) * 3 - 1, 1, ramp, 0.2, ((i + j) % 6) / 6.0)
            lay = layer_like(f)
            poly(lay, star_pts(hx, cy, 7.5, 3.4, 5, -math.pi / 2 + i * 0.3), ramp.l)
            lay.set(int(hx) - 1, int(cy) - 1, ramp.o)
            lay.set(int(hx) + 2, int(cy) - 1, ramp.o)
            outline(f, lay, ramp.o)
        f.set(hx, cy, WHITE)
        f.set(hx + 1, cy, WHITE)
        f.set(hx, cy - 1, WHITE)
        if i % 2 == 0:
            sparkle(f, hx + 6, cy, 2, WHITE)
        frames.append(f)
    return frames


# ---------------------------------------------------------------- cast / aura / multi

def make_cast(t, size=64):
    ramp = RAMPS[t]
    motif = MOTIFS[t]
    seed = f"{t}-cast"
    if t == "burned":
        def finish(f, cx, cy, s, k):
            if k:
                return False
            flame_tongue(f, cx, cy + s * 0.2, s * 0.42, s * 0.22, 0.0,
                         [EMBER[1], EMBER[2], EMBER[4], EMBER[5]], outlined_col=EMBER[0])
            return True
        return gather_skeleton(size, CAST_FRAMES, ramp, seed, motif, finish=finish)
    if t == "encrypted":
        def finish(f, cx, cy, s, k):
            if k:
                return False
            padlock(f, cx, cy, s * 0.11, GOLD, open_frac=0.0)
            ring(f, cx, cy, s * 0.2, 1, ramp.l, dash=(0.3, 0.6, 0.0))
            return True
        return gather_skeleton(size, CAST_FRAMES, ramp, seed, motif, finish=finish)
    if t == "bot":
        def finish(f, cx, cy, s, k):
            if k:
                return False
            gear(f, cx, cy, s * 0.18, 8, 0.2, STEEL)
            return True
        return gather_skeleton(size, CAST_FRAMES, ramp, seed, motif, finish=finish)
    if t == "meme":
        def finish(f, cx, cy, s, k):
            if k:
                return False
            jag_star(f, cx, cy, s * 0.22, s * 0.1, 8, 0.3, ramp.l, rng_for(seed), edge=ramp.o, inner=ramp.h)
            return True
        return gather_skeleton(size, CAST_FRAMES, ramp, seed, mo_confetti, finish=finish)
    return gather_skeleton(size, CAST_FRAMES, ramp, seed, motif)


def make_aura(t, size=64):
    ramp = RAMPS[t]
    motif = MOTIFS[t]
    tall = dict(height=96, ground=0.92, rise=0.8, n_parts=12)
    if t == "none":
        return aura_skeleton(size, AURA_FRAMES, ramp, f"{t}-aura", mo_spark, **tall)
    if t == "staked":
        return aura_skeleton(size, AURA_FRAMES, ramp, f"{t}-aura", mo_coin, **tall)
    if t == "meme":
        return aura_skeleton(size, AURA_FRAMES, ramp, f"{t}-aura", lambda f, x, y, s, r, a, rv: (mo_heart if rv < 0.5 else mo_confetti)(f, x, y, s, r, a, rv), **tall)
    return aura_skeleton(size, AURA_FRAMES, ramp, f"{t}-aura", motif, **tall)


def make_multi(t):
    return make_impact(t, size=48, n=7)


def make_heavy(t):
    return make_impact(t, size=96, n=13, heavy=True)


def make_dash(size=64, n=7):
    """Priority dash: a white kick-off glint, long streaks (the brightest doubled) trailing behind the
    user, who faces right, and a rolling dust cloud kicked up at the feet."""
    ramp = RAMPS["none"]
    cx, cy = size / 2.0, size / 2.0
    rows = [cy - 14, cy - 8, cy - 3, cy + 2, cy + 7, cy + 12, cy + 17]
    frames = []
    for i in range(n):
        f = Frame(size, size)
        k = i / (n - 1)
        if i <= 4:
            d = Frame(size, size)
            for q in range(3):
                ex = cx - 8 - i * 4 - q * 6
                ey = size * 0.86 - q * 1.5
                ellipse_fill(d, ex, ey, 3 + i * 2 - q, 2 + i * 0.8 - q * 0.4, ramp.s)
                ellipse_fill(d, ex - 1, ey - 1, 1.5 + i - q * 0.5, 1 + i * 0.4, ramp.b)
            if i >= 2:
                fade(d, lerp(0.8, 0.3, (i - 2) / 2.0))
            f.blit(d)
        for j, y in enumerate(rows):
            if (j + i) % 3 == 2 and k > 0.4:
                continue
            length = size * (0.46 - 0.05 * (j % 3)) * (1.0 - 0.55 * k)
            x1 = cx - 2 - k * size * 0.22 - (j % 2) * 3
            col = WHITE if (j % 2 == 0 and k < 0.35) else ramp.h if j % 2 == 0 else ramp.l
            line(f, x1 - length, y, x1, y, col)
            if j % 3 == 0 and k < 0.5:
                line(f, x1 - length * 0.6, y + 1, x1, y + 1, ramp.l)
        if i == 0:
            sparkle(f, cx + 2, cy, 4, WHITE)
        frames.append(f)
    return frames
