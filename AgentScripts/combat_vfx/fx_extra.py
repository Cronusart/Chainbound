"""Role effects (recipient side of utility moves), signature effects and particle sheets."""
import math

from core import (Frame, RAMPS, GOLD, STEEL, CREAM, HEAL, DEBUFF, APGAIN, APDRAIN, WALL, CLEANSE, PINK, EMBER, TAU,
                  line, polyline, thick_line, disc, ellipse_fill, ring, ellipse_ring, poly, star_pts, sparkle, plus,
                  outline, fade, keep_dither, ease_out, ease_out3, ease_in, lerp, clamp01, rng_for, stamp, stamp_c,
                  glyph_size, GLYPHS)
from fx_common import (particle_set, fly, layer_like, mo_spark, mo_bubble, mo_snow, mo_bolt, mo_coin, mo_bit,
                       mo_confetti, mo_heart, mo_shard, mo_ember, mo_glint, mo_rock, iso_cube, shard, crescent,
                       jag_star, speed_lines, lightning, cloud, flame_tongue)
from fx_punch import (WHITE, hot, glint, white_burst, shock, spark_set, draw_sparks, flash_frame, with_flash,
                      underlay_burst, spray, impact_skeleton,
                      gather_skeleton, aura_skeleton)
from fx_types import padlock, gear, diamond_ring, node_web, glitch_cluster, stake


def glyph_motif(name, ramp):
    def motif(f, x, y, s, r, age, rv=0.0):
        stamp_c(f, name, x, y, ramp)
    return motif


# ---------------------------------------------------------------- roles

def role_heal():
    plus_big = glyph_motif("plus", HEAL)
    plus_small = glyph_motif("plus_s", HEAL)

    def motif(f, x, y, s, r, age, rv=0.0):
        if rv < 0.25:
            sparkle(f, x, y, 2, "ffffff", core="ffffff")
        elif s >= 2:
            plus_big(f, x, y, s, r, age, rv)
        else:
            plus_small(f, x, y, s, r, age, rv)
    return aura_skeleton(64, 13, HEAL, "role-heal", motif, n_parts=11, streaks=5, height=96, ground=0.92, rise=0.8)


def role_buff():
    chev = glyph_motif("chevron_up", HEAL)

    def motif(f, x, y, s, r, age, rv=0.0):
        if rv < 0.3:
            sparkle(f, x, y, 1 + (s > 1), "ffffff", core="ffffff")
        else:
            chev(f, x, y, s, r, age, rv)
    return aura_skeleton(64, 13, HEAL, "role-buff", motif, n_parts=10, streaks=6, height=96, ground=0.92, rise=0.8)


def sink_skeleton(size, n, ramp, seed, motif, *, n_parts=8, wisps=True, height=None):
    """Debuff / drain feel: motifs drop from above the head and sink into the body while a dark
    ring tightens at the feet and smoky wisps curl around. height > size gives the tall 64 x 96
    canvas that spans a whole Chainling."""
    H = height or size
    cx = size / 2.0
    gy = H * (0.92 if height else 0.84)
    rng = rng_for(seed)
    parts = [(rng.uniform(-0.3, 0.3), rng.uniform(0.0, 0.4), rng.randint(1, 2), rng.random()) for _ in range(n_parts)]
    frames = []
    for i in range(n):
        t = i / max(1, n - 1)
        f = Frame(size, H)
        rx = size * lerp(0.44, 0.2, ease_out(t))
        ring_layer = Frame(size, H)
        ellipse_ring(ring_layer, cx, gy, rx, rx * 0.3, 2 if t > 0.3 else 1, ramp.b if t < 0.5 else ramp.s)
        if t > 0.55:
            fade(ring_layer, lerp(1.0, 0.0, (t - 0.55) / 0.45))
        f.blit(ring_layer)
        if wisps and t < 0.85:
            for j in range(3):
                a0 = j * TAU / 3 + t * 4.0
                pts = []
                for q in range(6):
                    a = a0 + q * 0.35
                    rr = size * (0.3 - q * 0.02)
                    pts.append((cx + math.cos(a) * rr, H * 0.55 + math.sin(a) * rr * 0.45 - t * 6))
                polyline(f, pts, ramp.s if j % 2 else ramp.b)
        for (ox, delay, s, rv) in parts:
            lt = clamp01((t - delay) / (1.0 - delay + 1e-6))
            if lt <= 0:
                continue
            if t > 0.6 and rv < (t - 0.6) / 0.4:
                continue
            x = cx + ox * size
            y = H * 0.06 + H * 0.66 * ease_in(lt)
            motif(f, x, y, s if lt < 0.6 else 1, ramp, lt, rv)
        frames.append(f)
    return frames


def role_debuff():
    chev = glyph_motif("chevron_down", DEBUFF)

    def motif(f, x, y, s, r, age, rv=0.0):
        chev(f, x, y, s, r, age, rv)
    return with_flash(sink_skeleton(64, 12, DEBUFF, "role-debuff", motif, n_parts=10, height=96), DEBUFF, (32, 40), 0.8,
                      "role-debuff")


def role_apgain():
    pip = glyph_motif("diamond_l", APGAIN)
    pip_s = glyph_motif("diamond", APGAIN)

    def motif(f, x, y, s, r, age, rv=0.0):
        (pip if s >= 2 else pip_s)(f, x, y, s, r, age, rv)
    return aura_skeleton(64, 13, APGAIN, "role-apgain", motif, n_parts=9, streaks=4, height=96, ground=0.92, rise=0.8)


def role_apdrain():
    pip = glyph_motif("diamond_l", APDRAIN)
    pip_s = glyph_motif("diamond", APDRAIN)
    size, n = 64, 11
    cx, cy = size / 2.0, size * 0.52
    parts = particle_set("role-apdrain", 6, spread=2.2, base=-math.pi / 2, vmin=0.6, vmax=1.0)
    frames = []
    for i in range(n):
        t = i / (n - 1)
        f = Frame(size, size)
        if t < 0.4:
            ring(f, cx, cy, size * lerp(0.36, 0.14, t / 0.4), 1, APDRAIN.l, dash=(0.5, 0.9, t * 4))
        for j, (a, v, s, rv) in enumerate(parts):
            lt = clamp01(t * 1.25 - j * 0.04)
            x, y = fly(cx, cy, a, v, size * 0.42, lt, -size * 0.08)
            if lt < 0.55:
                (pip if j % 2 == 0 else pip_s)(f, x, y, 2, APDRAIN, lt, rv)
            elif lt < 0.85:
                # crumbling pip
                for q in range(4):
                    if keep_dither(int(x) + q, int(y), 1.0 - (lt - 0.55) * 2.5):
                        f.set(x + (q % 2) * 2 - 1, y + (q // 2) * 2 - 1, APDRAIN.b if q % 2 else APDRAIN.l)
        if t < 0.3:
            sparkle(f, cx, cy, 3, APDRAIN.h, core="ffffff")
        frames.append(f)
    return frames


def hex_outline(f, cx, cy, r, c):
    pts = [(cx + math.cos(math.pi / 6 + j * TAU / 6) * r, cy + math.sin(math.pi / 6 + j * TAU / 6) * r) for j in range(7)]
    polyline(f, pts, c)


def role_wall():
    size, n = 64, 11
    cx = size / 2.0
    frames = []
    cells = []
    r = 4.6
    for row in range(7):
        for col in range(4):
            x = cx - 12 + col * r * 1.75 + (r * 0.875 if row % 2 else 0)
            y = size * 0.82 - row * r * 1.5
            cells.append((x, y, row))
    for i in range(n):
        t = i / (n - 1)
        f = Frame(size, size)
        built = t * 1.6 * 7
        for (x, y, row) in cells:
            if row > built:
                continue
            fresh = built - row < 1.2
            hex_outline(f, x, y, r, WALL.h if fresh else WALL.l if t < 0.6 else WALL.b)
            if fresh:
                f.set(x, y, WALL.h)
        if 0.45 < t < 0.75:
            yy = size * lerp(0.9, 0.1, (t - 0.45) / 0.3)
            line(f, cx - 16, yy, cx + 16, yy - 8, "ffffff")
        if t > 0.7:
            fade(f, lerp(1.0, 0.2, (t - 0.7) / 0.3))
        frames.append(f)
    return frames


def role_barrier():
    size, n = 64, 11
    cx, gy = size / 2.0, size * 0.86
    frames = []
    for i in range(n):
        t = i / (n - 1)
        f = Frame(size, size)
        rise = clamp01(t * 2.2)
        rx, ry = size * 0.42, size * 0.74
        lay = Frame(size, size)
        ellipse_ring(lay, cx, gy, rx, ry, 2, WALL.l, a0=math.pi, a1=TAU)
        ellipse_ring(lay, cx, gy, rx, rx * 0.28, 1, WALL.b)
        for (x, y) in list(lay.px):
            if y < gy - ry * rise:
                del lay.px[(x, y)]
        f.blit(lay)
        if rise >= 1.0:
            for j in range(5):
                a = math.pi + (j + 0.5) * math.pi / 5 + t
                x, y = cx + math.cos(a) * rx * 0.9, gy + math.sin(a) * ry * 0.9
                if 0 < y < gy:
                    hex_outline(f, x, y, 3, WALL.h if (j + i) % 2 else WALL.l)
            sparkle(f, cx - rx * 0.5, gy - ry * 0.7, 2, WALL.h)
        if t > 0.65:
            fade(f, lerp(1.0, 0.2, (t - 0.65) / 0.35))
        frames.append(f)
    return frames


def role_armor():
    size, n = 64, 10
    cx, cy = size / 2.0, size * 0.52
    frames = []
    for i in range(n):
        t = i / (n - 1)
        f = Frame(size, size)
        close = ease_out(clamp01(t * 2.0))
        for side in (-1, 1):
            lay = Frame(size, size)
            ox = cx + side * lerp(30, 9, close)
            for y in range(int(cy - 18), int(cy + 18)):
                bulge = math.sqrt(max(0.0, 1 - ((y - cy) / 18.0) ** 2)) * 7
                x0 = ox - side * 3
                x1 = ox + side * bulge
                for x in range(int(min(x0, x1)), int(max(x0, x1)) + 1):
                    lay.set(x, y, STEEL.l if abs(x - ox) < 2 else STEEL.b)
            outline(f, lay, STEEL.o)
        if 0.4 < t < 0.8:
            k = (t - 0.4) / 0.4
            yy = cy - 18 + 36 * k
            line(f, cx - 14, yy + 4, cx + 14, yy - 4, "ffffff")
        if t >= 0.5:
            sparkle(f, cx + 8, cy - 14, 3 if t < 0.7 else 2, "ffffff")
        if t > 0.7:
            fade(f, lerp(1.0, 0.25, (t - 0.7) / 0.3))
        frames.append(f)
    return frames


def role_swap():
    size, n = 64, 10
    cx, cy = size / 2.0, size * 0.52
    ramp = WALL
    frames = []
    for i in range(n):
        t = i / (n - 1)
        f = Frame(size, size)
        rot = t * math.pi * 1.2
        for side in (0, 1):
            a0 = rot + side * math.pi
            ring(f, cx, cy, 20, 3, ramp.l, a0=a0, a1=a0 + 2.2)
            tip = a0 + 2.2
            tx, ty = cx + math.cos(tip) * 18.5, cy + math.sin(tip) * 18.5
            ux, uy = math.cos(tip + math.pi / 2), math.sin(tip + math.pi / 2)
            poly(f, [(tx + ux * 6, ty + uy * 6), (tx + math.cos(tip) * 5, ty + math.sin(tip) * 5),
                     (tx - math.cos(tip) * 5, ty - math.sin(tip) * 5)], ramp.h)
        if t > 0.7:
            fade(f, lerp(1.0, 0.2, (t - 0.7) / 0.3))
        frames.append(f)
    return frames


def role_cleanse():
    def motif(f, x, y, s, r, age, rv=0.0):
        if rv < 0.45:
            mo_bubble(f, x, y, s, CLEANSE, age, rv)
        else:
            sparkle(f, x, y, s, CLEANSE.h, core="ffffff")
    return aura_skeleton(64, 13, CLEANSE, "role-cleanse", motif, n_parts=12, streaks=6, height=96, ground=0.92, rise=0.8)


def role_utility():
    return aura_skeleton(64, 11, RAMPS["none"], "role-utility", mo_spark, n_parts=9, streaks=4, height=96, ground=0.92, rise=0.8)


ROLES = {
    "heal": role_heal, "buff": role_buff, "debuff": role_debuff, "apgain": role_apgain,
    "apdrain": lambda: with_flash(role_apdrain(), APDRAIN, (32, 33), 0.8, "role-apdrain"),
    "wall": lambda: with_flash(role_wall(), WALL, (32, 46), 0.7, "role-wall"),
    "barrier": lambda: with_flash(role_barrier(), WALL, (32, 40), 0.8, "role-barrier"),
    "armor": lambda: with_flash(role_armor(), STEEL, (32, 33), 0.7, "role-armor"),
    "swap": lambda: with_flash(role_swap(), WALL, (32, 33), 0.7, "role-swap"),
    "cleanse": role_cleanse,
    "utility": role_utility,
}


# ---------------------------------------------------------------- signatures

def sig_rail():
    """Long typeless rail streak for snipes and focus shots (loop, facing right)."""
    W, H = 96, 16
    cy = H / 2.0
    ramp = RAMPS["none"]
    frames = []
    for i in range(4):
        f = Frame(W, H)
        for x in range(2, W - 10):
            if ((x + i * 3) // 5) % 3 != 0 or x > W * 0.55:
                f.set(x, cy, ramp.h)
            if x > W * 0.3 and ((x - i * 2) // 4) % 2 == 0:
                f.set(x, cy - 1, ramp.l)
                f.set(x, cy + 1, ramp.l)
        poly(f, [(W - 10, cy - 3), (W - 2, cy), (W - 10, cy + 3)], ramp.h)
        sparkle(f, W - 8, cy, 3 if i % 2 else 2, ramp.h)
        frames.append(f)
    return frames


def sig_cryo_ray():
    W, H = 96, 24
    cy = H / 2.0
    ramp = RAMPS["frozen"]
    frames = []
    for i in range(4):
        f = Frame(W, H)
        for x in range(0, W - 6):
            wob = 1 if ((x + i * 2) // 6) % 2 else 0
            for dy in range(-3 - wob, 4 + wob):
                c = ramp.h if abs(dy) <= 1 else ramp.l if abs(dy) <= 2 else ramp.b
                f.set(x, cy + dy, c)
        for j in range(6):
            x = (j * 17 + i * 5) % (W - 12) + 4
            shard(f, x, cy + (6 if j % 2 else -6), 7, 4, -math.pi / 2 if j % 2 == 0 else math.pi / 2, ramp)
        sparkle(f, W - 6, cy, 4, ramp.h)
        frames.append(f)
    return frames


def sig_hammer():
    """Hammer Sync: a node-lattice hammer head drops and slams, sending a shock ellipse out."""
    size, n = 96, 10
    cx = size / 2.0
    ramp = RAMPS["node"]
    frames = []
    drops = (-0.34, -0.18, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    for i in range(n):
        f = Frame(size, size)
        hy = size * (0.5 + drops[i])
        if i <= 4:
            lay = Frame(size, size)
            for y in range(int(hy - 12), int(hy + 12)):
                for x in range(int(cx - 20), int(cx + 20)):
                    lay.set(x, y, ramp.b if (x + y) % 5 else ramp.l)
            line(lay, cx - 20, hy - 12, cx + 20, hy - 12, ramp.h)
            outline(f, lay, ramp.o)
            node_web(f, cx, hy, 10, ramp, 0.3, n=6, bead=2)
            if i < 2:
                for j in range(4):
                    line(f, cx - 15 + j * 10, hy - 18, cx - 15 + j * 10, hy - 26, ramp.l)
        if i >= 2:
            k = (i - 2) / (n - 3)
            gy = size * 0.66
            ellipse_ring(f, cx, gy, size * lerp(0.2, 0.48, ease_out(k)), size * lerp(0.05, 0.12, k), 3 if k < 0.3 else 1,
                         ramp.h if k < 0.3 else ramp.l)
            for (a, v, s, rv) in particle_set("hammer-d", 9, spread=2.6, base=-math.pi / 2):
                from fx_common import mo_node
                if k > 0.5 and rv < (k - 0.5) * 2:
                    continue
                mo_node(f, *fly(cx, gy, a, v, size * 0.42, k + 0.1, size * 0.2), 2, ramp, k, rv)
        if i >= 6:
            fade(f, lerp(1.0, 0.3, (i - 6) / 3.0))
        frames.append(f)
    return frames


def sig_jackpot():
    """Jackpot / All-In: a slot-style 777 flash, then a fountain of spinning coins."""
    size, n = 96, 11
    cx, cy = size / 2.0, size * 0.48
    ramp = RAMPS["meme"]
    coins = particle_set("jackpot-c", 14, spread=2.8, base=-math.pi / 2, vmin=0.5, vmax=1.0)
    frames = []
    for i in range(n):
        t = i / (n - 1)
        f = Frame(size, size)
        if i <= 3:
            jag_star(f, cx, cy, size * (0.2 + 0.08 * min(i, 2)), size * 0.11, 10, 0.2, ramp.b, rng_for("jp"),
                     edge=ramp.o, inner=ramp.h)
            for j in range(3):
                stamp_c(f, "seven", cx - 10 + j * 10, cy, PINK)
        for j, (a, v, s, rv) in enumerate(coins):
            lt = clamp01((t - 0.15 - (j % 4) * 0.04) / 0.8)
            if lt <= 0 or (t > 0.7 and rv < (t - 0.7) / 0.3):
                continue
            x, y = fly(cx, cy, a, v, size * 0.5, lt, size * 0.55)
            stamp_c(f, ("coin0", "coin1", "coin2", "coin3")[(i + j) % 4], x, y, GOLD)
        if i >= 2:
            for j in range(4):
                sparkle(f, cx + math.cos(j * 1.7 + i) * size * 0.3, cy + math.sin(j * 1.3 + i) * size * 0.25, 2,
                        "ffffff")
        frames.append(f)
    return frames


PIP_LAYOUT = {
    1: [(0, 0)],
    2: [(-1, -1), (1, 1)],
    3: [(-1, -1), (0, 0), (1, 1)],
    4: [(-1, -1), (1, -1), (-1, 1), (1, 1)],
    5: [(-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1)],
    6: [(-1, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (1, 1)],
}


def big_die(f, cx, cy, face, ramp, tilt=False):
    """15 px die: light face, shaded lower-right rim, outline, 2x2 pips. tilt draws the on-edge
    tumble frame as a diamond."""
    lay = layer_like(f)
    cx, cy = math.floor(cx), math.floor(cy)
    if tilt:
        poly(lay, [(cx, cy - 9), (cx + 9, cy), (cx, cy + 9), (cx - 9, cy)], ramp.l)
        poly(lay, [(cx + 9, cy), (cx, cy + 9), (cx, cy + 6), (cx + 6, cy)], ramp.b)
        for dx, dy in ((-3, 0), (3, 0), (0, -3), (0, 3)):
            lay.set(cx + dx, cy + dy, ramp.o)
        outline(f, lay, ramp.o)
        return
    for y in range(cy - 7, cy + 8):
        for x in range(cx - 7, cx + 8):
            corner = abs(x - cx) == 7 and abs(y - cy) == 7
            if corner:
                continue
            shade = x >= cx + 6 or y >= cy + 6
            lay.set(x, y, ramp.b if shade else ramp.l)
    lay.set(cx - 5, cy - 5, ramp.h)
    for px, py in PIP_LAYOUT[face]:
        for ox in range(2):
            for oy in range(2):
                lay.set(cx + px * 4 + ox - 1, cy + py * 4 + oy - 1, ramp.o)
    outline(f, lay, ramp.o)


def sig_dice():
    """Dice Roll: a chunky die tumbles across the user's body (faces cycle), lands on a six and
    pops a gold sparkle."""
    size, n = 64, 11
    ramp = STEEL
    faces = (3, 5, 2, 6, 1, 4, 6, 6, 6, 6, 6)
    frames = []
    for i in range(n):
        t = i / (n - 1)
        f = Frame(size, size)
        k = ease_out(clamp01(t * 1.4))
        x = lerp(14, 44, k)
        y = 22 + 20 * abs(math.cos(k * math.pi * 1.5)) * (1 - k * 0.6)
        if i < 7 and i % 2 == 1:
            big_die(f, x, y, faces[i], ramp, tilt=True)
        else:
            big_die(f, x, y, faces[i], ramp)
        if i >= 7:
            sparkle(f, x + 9, y - 10, 4 if i == 7 else 3, GOLD.h, core="ffffff")
            sparkle(f, x - 10, y - 6, 2, GOLD.l, core="ffffff")
        if t > 0.8:
            fade(f, lerp(1.0, 0.35, (t - 0.8) / 0.2))
        frames.append(f)
    return frames


def sig_fork_storm():
    """Fork Split / Chain Arc: bolts strike down from above and split on contact."""
    size, n = 96, 9
    cx = size / 2.0
    ramp = RAMPS["forked"]
    frames = []
    for i in range(n):
        f = Frame(size, size)
        r2 = rng_for(f"storm{i}")
        gy = size * 0.72
        if i <= 4:
            for j in range(3 if i >= 1 else 1):
                x0 = cx + (j - 1) * size * 0.22
                lightning(f, x0 + r2.uniform(-6, 6), 0, x0, gy, r2, segs=7, jitter=5, core=ramp.h, glow=ramp.l,
                          branches=2 if i in (1, 2) else 0)
        if i >= 1:
            k = (i - 1) / (n - 2)
            ellipse_ring(f, cx, gy, size * lerp(0.15, 0.46, ease_out(k)), size * lerp(0.04, 0.11, k), 2 if k < 0.4 else 1,
                         ramp.h if k < 0.3 else ramp.l)
            for (a, v, s, rv) in particle_set("storm-p", 8, spread=2.6, base=-math.pi / 2):
                if k > 0.5 and rv < (k - 0.5) * 2:
                    continue
                mo_bolt(f, *fly(cx, gy, a, v, size * 0.4, k + 0.1, size * 0.1), 2, ramp, k, rv)
        if i >= 6:
            fade(f, lerp(1.0, 0.3, (i - 6) / 2.0))
        frames.append(f)
    return frames


def sig_shard_rain():
    size, n = 96, 10
    ramp = RAMPS["shard"]
    rng = rng_for("shard-rain")
    drops = [(rng.uniform(0.12, 0.88), rng.uniform(0.0, 0.45), rng.uniform(0.6, 1.0)) for _ in range(11)]
    frames = []
    for i in range(n):
        t = i / (n - 1)
        f = Frame(size, size)
        gy = size * 0.78
        for (xf, delay, sp) in drops:
            lt = clamp01((t - delay) / 0.4)
            if lt <= 0:
                continue
            x = size * xf
            if lt < 1:
                y = lerp(-6, gy, ease_in(lt))
                shard(f, x, y, 12, 5, math.pi / 2, ramp)
                line(f, x, y - 14, x, y - 22, ramp.l)
            else:
                after = (t - delay - 0.4) / 0.3
                if after < 1:
                    ring(f, x, gy, lerp(3, 9, after), 1, ramp.l)
                    for q in range(3):
                        mo_shard(f, x + (q - 1) * (3 + after * 6), gy - after * 8 - q, 1, ramp, after, q / 3.0)
        frames.append(f)
    return frames


def sig_bot_swarm():
    size, n = 64, 10
    ramp = RAMPS["bot"]
    rng = rng_for("swarm")
    bots = [(rng.uniform(0, TAU), rng.uniform(0.5, 1.0), rng.uniform(-1, 1)) for _ in range(7)]
    frames = []
    for i in range(n):
        t = i / (n - 1)
        f = Frame(size, size)
        cx, cy = size / 2.0, size * 0.5
        for j, (a, rr, dz) in enumerate(bots):
            ang = a + t * 3.0 * (1 if j % 2 else -1)
            r = size * 0.38 * rr * (1.0 - 0.45 * ease_in(t))
            x, y = cx + math.cos(ang) * r, cy + math.sin(ang) * r * 0.6 + dz * 3
            if t > 0.75 and j % 3 == int(t * 9) % 3:
                continue
            stamp_c(f, "bot", x, y, ramp)
            f.set(x - math.cos(ang) * 6, y - math.sin(ang) * 3, ramp.l)
        if t > 0.8:
            fade(f, lerp(1.0, 0.35, (t - 0.8) / 0.2))
        frames.append(f)
    return frames


def sig_bean_beam():
    """Bean Beam: a stream of roasted beans riding a warm steam ribbon (loop, facing right)."""
    W, H = 64, 24
    cy = H / 2.0
    ramp = RAMPS["staked"]
    frames = []
    for i in range(4):
        f = Frame(W, H)
        for x in range(0, W - 4):
            y = cy + math.sin((x + i * 4) * 0.25) * 3
            f.set(x, y, CREAM.l if x % 3 else CREAM.h)
        for j in range(5):
            x = (j * 13 + i * 4) % (W - 8) + 2
            stamp_c(f, "bean", x, cy + math.sin((x + i * 4) * 0.25) * 3, Ramp_bean)
        frames.append(f)
    return frames


from core import Ramp  # noqa: E402

Ramp_bean = Ramp("45293f", "7a3045", "9e4539", "cd683d", "e6904e")


def sig_bean_sip():
    size, n = 64, 10
    cx = size / 2.0
    frames = []
    for i in range(n):
        t = i / (n - 1)
        f = Frame(size, size)
        stamp_c(f, "cup", cx, size * 0.6, CREAM)
        for j in range(3):
            lt = clamp01(t * 1.3 - j * 0.2)
            if lt <= 0:
                continue
            x0 = cx - 3 + j * 3
            pts = [(x0 + math.sin(lt * 6 + q * 0.9 + j) * 2, size * 0.48 - q * 3 - lt * 8) for q in range(5)]
            polyline(f, pts, "c7dcd0" if j % 2 else "ffffff")
        if t > 0.5:
            for j in range(3):
                stamp_c(f, "heart_s", cx - 12 + j * 12, size * 0.32 - (t - 0.5) * 20 - (j % 2) * 4, PINK)
        if t > 0.8:
            fade(f, lerp(1.0, 0.35, (t - 0.8) / 0.2))
        frames.append(f)
    return frames


def sig_hammer_punch():
    """Hammer Sync with a white slam burst under the landing frame and sparks spraying off the ground."""
    frames = sig_hammer()
    cx, gy = 48, 96 * 0.62
    frames[2] = underlay_burst(frames[2], cx, gy, 22, RAMPS["node"], "hammer", glint_len=44)
    return spray(frames, 3, cx, gy, RAMPS["node"], "hammer", 40, n=10, spread=2.8, base=-math.pi / 2, gravity=20)


def sig_jackpot_punch():
    frames = sig_jackpot()
    frames[0] = underlay_burst(frames[0], 48, 96 * 0.48, 30, RAMPS["meme"], "jackpot", glint_len=46)
    return spray(frames, 1, 48, 96 * 0.48, GOLD, "jackpot", 44, n=10)


def sig_dice_punch():
    """Dice Roll: the landing frame (the six) bursts white behind the die."""
    frames = sig_dice()
    frames[7] = underlay_burst(frames[7], 44, 22, 14, GOLD, "dice", glint_len=26)
    return spray(frames, 8, 44, 22, GOLD, "dice", 24, n=7)


def sig_fork_storm_punch():
    frames = sig_fork_storm()
    gy = 96 * 0.72
    frames[1] = underlay_burst(frames[1], 48, gy, 24, RAMPS["forked"], "storm", glint_len=40)
    return spray(frames, 2, 48, gy, RAMPS["forked"], "storm", 40, n=10, spread=2.8, base=-math.pi / 2, gravity=16)


SIGNATURES = {
    "rail": (sig_rail, 16, True),
    "cryo_ray": (sig_cryo_ray, 16, True),
    "hammer": (sig_hammer_punch, 20, False),
    "jackpot": (sig_jackpot_punch, 16, False),
    "dice": (sig_dice_punch, 16, False),
    "fork_storm": (sig_fork_storm_punch, 20, False),
    "shard_rain": (sig_shard_rain, 16, False),
    "bot_swarm": (sig_bot_swarm, 14, False),
    "bean_beam": (sig_bean_beam, 14, True),
    "bean_sip": (sig_bean_sip, 12, False),
}


# ---------------------------------------------------------------- particle sheets (8x8 cells, one row)

def particle_sheet(name):
    cells = []

    def cell():
        f = Frame(8, 8)
        cells.append(f)
        return f

    if name == "embers":
        for k in range(4):
            f = cell()
            cols = (EMBER[5], EMBER[4], EMBER[3], EMBER[2])
            disc(f, 4, 4, 2.2 - k * 0.4, cols[k])
            f.set(4, 3, EMBER[5] if k < 2 else cols[k])
    elif name == "snow":
        for k in range(4):
            f = cell()
            mo_snow(f, 4, 4, 2 if k % 2 == 0 else 1, RAMPS["frozen"], k / 4.0)
    elif name == "bits":
        for k in range(4):
            f = cell()
            mo_bit(f, 4, 4, 1, RAMPS["bot"], 0.2 if k < 2 else 0.7, 0.9 if k % 2 else 0.1)
    elif name == "coins":
        for k in range(4):
            f = cell()
            stamp_c(f, ("coin0", "coin1", "coin2", "coin3")[k], 4, 4, GOLD)
    elif name == "bubbles":
        for k in range(4):
            f = cell()
            mo_bubble(f, 4, 4, 2 if k < 2 else 1, RAMPS["gas"], k / 4.0)
    elif name == "sparks":
        for k in range(4):
            f = cell()
            mo_bolt(f, 4, 4, 2 if k < 2 else 1, RAMPS["forked"], k / 4.0, 0.2 if k % 2 else 0.8)
    elif name == "glints":
        for k in range(4):
            f = cell()
            sparkle(f, 4, 4, (3, 2, 1, 1)[k], ("ffffff", "fbff86", "f9c22b", "f79617")[k], core="ffffff")
    elif name == "confetti":
        for k, c in enumerate(("f04f78", "f9c22b", "4d9be6", "1ebc73", "a884f3", "fb6b1d")):
            f = cell()
            if k % 2:
                for y in range(3, 6):
                    f.set(4, y, c)
            else:
                for x in range(3, 6):
                    f.set(x, 4, c)
    elif name == "hearts":
        for k in range(2):
            f = cell()
            stamp_c(f, "heart_s", 4, 4, PINK)
    elif name == "dust":
        ramp = RAMPS["mined"]
        for k in range(4):
            f = cell()
            disc(f, 4, 4, 3.0 - k * 0.6, ramp.l if k < 2 else ramp.b)
            if k < 2:
                disc(f, 3.5, 3.5, 1.2, ramp.h)
    elif name == "shards":
        for k in range(4):
            f = cell()
            shard(f, 4, 4, 7, 3, k * math.pi / 4, RAMPS["shard"])
    elif name == "pluses":
        for k in range(2):
            f = cell()
            stamp_c(f, "plus_s", 4, 4, HEAL)
    else:
        raise KeyError(name)
    return cells


PARTICLES = ("embers", "snow", "bits", "coins", "bubbles", "sparks", "glints", "confetti", "hearts", "dust", "shards",
             "pluses")
