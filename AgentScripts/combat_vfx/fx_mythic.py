"""Mythic signature animations: big (up to 160 x 188 px) and longer (16 to 26 frames) bespoke strips for the
ten rarest moves (the nine active Mythic moves and Finish Burn).

Canvas convention: the ground row sits 18 px above the bottom edge (GROUND_PAD) and the target's body centre about
22 px above it (BODY_RISE), horizontally centred. The authoring script lifts each canvas so the ground row lands on
the target's feet, so everything erupts upward and outward from the body. The canvas is a camera-facing billboard:
rows down to about 14 px under the ground row draw over the floor in front of the target (front arcs of ground
rings, the lower rays of bursts) and the floor hides the rest, so the bottom edge never shows. The combat camera
keeps about 144 px above the ground row in view, about 130 during the Signature hit punch; keep what matters
under that. Strips are authored facing right (attacker on the left);
the presenter mirrors them for the other side. Every frame shows something from frame 0, and content dithers out
over the last few pixels of the left, right and top edges (soften_edges) so nothing ends in a hard cut.

Every colour is a Resurrect 64 tone with binary coverage, like the rest of the generator. Original designs; the
Cassette Beasts reference was only for scale and energy.
"""
import math

from core import (GLYPHS, GOLD, HEAL, PINK, RAMPS, STEEL, TAU, APDRAIN, Frame, Ramp, clamp01, disc, ease_in, ease_out,
                  ease_out3, ellipse_fill, ellipse_ring, fade, keep_dither, lerp, line, outline, poly, ring, rng_for,
                  sparkle, thick_line)
from fx_common import cloud, crescent, flame_tongue, fly, layer_like, lightning, particle_set, shard
from fx_punch import draw_sparks, glint, shock, smoke_puff, spark_set, white_burst

WHITE = "ffffff"
INK = "2e222f"
GROUND_PAD = 18
BODY_RISE = 22
EDGE_MARGIN = 6

GAS = RAMPS["gas"]
FORKED = RAMPS["forked"]
GLITCH = RAMPS["glitched"]
MEME = RAMPS["meme"]
BURNED = RAMPS["burned"]
ROT = Ramp("2e222f", "45293f", "6b3e75", "547e64", "30e1b9")
CHIP_RAMPS = (PINK, RAMPS["frozen"], GOLD, HEAL)
DEBUFFISH = Ramp("45293f", "6b3e75", "905ea9", "a884f3", "eaaded")
BADGE = APDRAIN
MAGENTA = "f04f78"
CYAN = "8fd3ff"
EMBERS = ("b33831", "ea4f36", "f57d4a", "f9c22b", "fbff86")

# 3 x 5 pixel font for the few labels the animations need.
FONT = {
    "0": ["###", "#.#", "#.#", "#.#", "###"],
    "1": [".#.", "##.", ".#.", ".#.", "###"],
    "2": ["##.", "..#", ".#.", "#..", "###"],
    "3": ["##.", "..#", ".#.", "..#", "##."],
    "5": ["###", "#..", "##.", "..#", "##."],
    "7": ["###", "..#", ".#.", ".#.", ".#."],
    "9": ["###", "#.#", "###", "..#", "##."],
    "x": ["...", "#.#", ".#.", "#.#", "..."],
    "+": ["...", ".#.", "###", ".#.", "..."],
    "?": ["##.", "..#", ".#.", "...", ".#."],
    "!": [".#.", ".#.", ".#.", "...", ".#."],
    "E": ["###", "#..", "##.", "#..", "###"],
    "F": ["###", "#..", "##.", "#..", "#.."],
}


# ---------------------------------------------------------------------------- helpers

def canvas(w, h):
    return Frame(w, h)


def ground(h):
    return h - GROUND_PAD


def body(h):
    return ground(h) - BODY_RISE


def soften_edges(f, margin=EDGE_MARGIN):
    """Dither content out over the last `margin` px of the left, right and top edges, so anything that reaches the
    sprite bounds dissolves instead of ending in a straight cut. The bottom edge sits under the floor."""
    for (x, y) in list(f.px):
        d = min(x, f.w - 1 - x, y)
        if d < margin and not keep_dither(x, y, (d + 1.0) / (margin + 1.0)):
            del f.px[(x, y)]


def text(f, s, cx, cy, scale, fill, edge=INK):
    """Bold pixel label centred on (cx, cy): 3 x 5 font, integer scale, 1 px outline."""
    lay = layer_like(f)
    width = len(s) * 4 - 1
    x0 = math.floor(cx - width * scale / 2.0)
    y0 = math.floor(cy - 5 * scale / 2.0)
    for k, ch in enumerate(s):
        rows = FONT.get(ch)
        if rows is None:
            continue
        for j, row in enumerate(rows):
            for i, cell in enumerate(row):
                if cell != "#":
                    continue
                for dy in range(scale):
                    for dx in range(scale):
                        lay.set(x0 + (k * 4 + i) * scale + dx, y0 + j * scale + dy, fill)
    outline(f, lay, edge)


def big_glyph(f, name, cx, cy, ramp, scale, edge=INK, white=WHITE):
    """A core glyph blown up by an integer scale, with a bold outline."""
    rows = GLYPHS[name]
    gw, gh = len(rows[0]), len(rows)
    tone = {"O": ramp.o, "S": ramp.s, "B": ramp.b, "L": ramp.l, "H": ramp.h, "W": white}
    lay = layer_like(f)
    x0 = math.floor(cx - gw * scale / 2.0)
    y0 = math.floor(cy - gh * scale / 2.0)
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            c = tone.get(ch)
            if c is None:
                continue
            for dy in range(scale):
                for dx in range(scale):
                    lay.set(x0 + i * scale + dx, y0 + j * scale + dy, c)
    outline(f, lay, edge)


def rect(f, x0, y0, x1, y1, c):
    for y in range(math.floor(y0), math.ceil(y1)):
        for x in range(math.floor(x0), math.ceil(x1)):
            f.set(x, y, c)


def round_rect(f, x0, y0, x1, y1, r, c):
    for y in range(math.floor(y0), math.ceil(y1)):
        for x in range(math.floor(x0), math.ceil(x1)):
            dx = max(x0 + r - (x + 0.5), 0, (x + 0.5) - (x1 - r))
            dy = max(y0 + r - (y + 0.5), 0, (y + 0.5) - (y1 - r))
            if dx * dx + dy * dy <= r * r:
                f.set(x, y, c)


def shift_bands(f, band, offsets):
    """Glitch displacement: every `band` rows move sideways by offsets[k] (cycled)."""
    out = Frame(f.w, f.h)
    for (x, y), c in f.px.items():
        out.set(x + offsets[(y // band) % len(offsets)], y, c)
    return out


def ghost(f, layer, dx, colour):
    """A flat-colour copy of layer shifted by dx (RGB-split look), drawn under layer."""
    for (x, y) in layer.px:
        f.set(x + dx, y, colour)


def streaks(f, x0, x1, ys, ramp, phase):
    """Horizontal speed streaks kept inside x0..x1; phase 0..1 pulls them back toward x0 and shortens them."""
    for k, y in enumerate(ys):
        span = (x1 - x0) * (0.35 + 0.5 * ((k * 37) % 10) / 10.0) * (1.0 - 0.6 * phase)
        end = x1 - (x1 - x0) * (0.25 * ((k * 13) % 5) / 5.0 + 0.3 * phase)
        start = max(x0, end - span)
        if end - start >= 2:
            line(f, start, y, end, y, ramp.h if k % 2 == 0 else ramp.l)


def down_arrow(f, cx, cy, s, ramp, edge=INK):
    """A stat-down arrow (stem and head pointing down); s is the head's half width."""
    lay = layer_like(f)
    stem = max(2.0, s * 0.4)
    rect(lay, cx - stem, cy - s * 1.3, cx + stem, cy + 1, ramp.b)
    poly(lay, [(cx - s, cy), (cx + s, cy), (cx, cy + s)], ramp.b)
    line(lay, cx - stem, cy - s * 1.3, cx - stem, cy, ramp.l)
    line(lay, cx - s + 1, cy, cx - 1, cy + s - 2, ramp.l)
    outline(f, lay, edge)


def chip(f, cx, cy, rx, ry, ramp, edge=INK):
    """A poker chip seen from the side: rim band, top face, white edge stripes."""
    lay = layer_like(f)
    thick = max(1, round(ry * 0.6))
    ellipse_fill(lay, cx, cy + thick, rx, ry, ramp.s)
    rect(lay, cx - rx + 0.5, cy, cx + rx - 0.5, cy + thick, ramp.s)
    ellipse_fill(lay, cx, cy, rx, ry, ramp.b)
    if ry >= 2:
        ellipse_ring(lay, cx, cy, rx * 0.62, ry * 0.62, 1, ramp.l)
    for k in range(6):
        a = k * TAU / 6 + 0.3
        x = cx + math.cos(a) * rx * 0.86
        y = cy + math.sin(a) * ry * 0.86
        lay.set(x, y, WHITE)
        lay.set(x, y + thick, WHITE)
    outline(f, lay, edge)


def ground_shock(f, cx, gy, r, w, body_col, edge=WHITE):
    """A flattened shock ring on the ground plane."""
    ellipse_ring(f, cx, gy, r, r * 0.22, w, body_col)
    ellipse_ring(f, cx, gy, r, r * 0.22, 1, edge)


def drag(v, t, k):
    """Distance covered by a start speed v under linear drag k after t seconds (fast start, settles at v / k)."""
    return v * (1.0 - math.exp(-k * t)) / k


def faded_layer(f, layer, level, ox=0, oy=0):
    """Blit layer onto f thinned by ordered dither (level 1 keeps everything)."""
    if level < 1.0:
        fade(layer, level, ox, oy)
    f.blit(layer)


# ---------------------------------------------------------------------------- 1 Fuel Surge (Gas, self)

def sig_fuel_surge():
    """A giant fuel gauge pops up over the user, the needle swings from E to F, the dial bursts, and a gas-fire
    pillar roars up around the user while +AP chevrons climb out of it."""
    w, h, n = 128, 188, 24
    gy, by = ground(h), body(h)
    gx, gyc = 64, 74
    rng = rng_for("fuel-surge")
    shards = particle_set("fuel-shards", 14, vmin=0.5, vmax=1.0)
    bubbles = [(rng.uniform(26, 102), rng.uniform(0, 0.6), rng.uniform(2, 4)) for _ in range(12)]
    frames = []
    for i in range(n):
        f = canvas(w, h)
        # bubbles rising from the ground while the gauge fills
        for bx, start, br in bubbles:
            lt = (i / (n - 1) - start) / 0.45
            if 0 < lt < 1:
                y = gy - lt * 110
                x = bx + math.sin(lt * 9 + bx) * 3
                ring(f, x, y, br, 1, GAS.l)
                f.set(x - br * 0.4, y - br * 0.4, WHITE)
        # gauge (pop in with overshoot, needle sweep, burst at frame 11)
        if i <= 11:
            pop = 1.15 if i == 2 else (0.6 if i == 0 else (0.9 if i == 1 else 1.0))
            r = 30 * pop
            lay = layer_like(f)
            disc(lay, gx, gyc, r, "c7dcd0")
            for k in range(12):
                a0 = math.pi + k * math.pi / 12
                col = APDRAIN.b if k < 3 else (GOLD.b if k < 6 else (GAS.b if k < 9 else GAS.l))
                filled = k < max(0, (i - 3) * 2)
                ring(lay, gx, gyc, r - 2, 6 if filled else 3, col if filled else STEEL.l,
                     a0=a0, a1=a0 + math.pi / 12 - 0.06)
            rect(lay, gx - r, gyc, gx + r, gyc + 8 * pop, "c7dcd0")
            sweep = clamp01((i - 3) / 6.0)
            ang = math.pi + ease_out(sweep) * math.pi + (0.12 * math.sin(i * 2.4) if 9 <= i <= 10 else 0)
            thick_line(lay, gx, gyc, gx + math.cos(ang) * (r - 6), gyc + math.sin(ang) * (r - 6), APDRAIN.b, 3)
            disc(lay, gx, gyc, 4, INK)
            outline(f, lay, INK)
            text(f, "E", gx - r + 7, gyc + 3, 2, APDRAIN.b)
            text(f, "F", gx + r - 7, gyc + 3, 2, GAS.b)
            if i >= 9:
                sparkle(f, gx + r * 0.7, gyc - r * 0.5, 4, WHITE)
        if i == 11:
            white_burst(f, gx, gyc, 40, 16, 10, 0.2, rng, GAS.l)
            glint(f, gx, gyc, 38, WHITE, thick_len=10)
        if 12 <= i <= 18:
            lt = (i - 11) / 7.0
            for a, v, s, rv in shards:
                x, y = fly(gx, gyc, a, v, 56, lt, 30)
                shard(f, x, y, 7 * (1 - lt) + 3, 3, a + i, GAS, outlined=True)
        # gas-fire pillar
        if 10 <= i <= 22:
            lt = (i - 10) / 12.0
            grow = ease_out3(min(1.0, lt * 2.2)) * (1 - ease_in(clamp01((lt - 0.7) / 0.3)))
            cols = [GAS.s, GAS.b, GAS.l, GAS.h]
            for k, xo in enumerate((-22, -11, 0, 11, 22)):
                hh = (120 - abs(xo) * 2.2) * grow * (0.85 + 0.15 * math.sin(i * 1.7 + k))
                if hh > 6:
                    flame_tongue(f, 64 + xo, gy, hh, 26 - abs(xo) * 0.4, math.sin(i * 0.9 + k) * 0.5, cols, INK)
        # +AP chevrons climbing out of the pillar
        for k in range(3):
            st = 12 + k * 2
            if st <= i <= st + 9:
                lt = (i - st) / 9.0
                y = by - 10 - ease_out(lt) * 92
                big_glyph(f, "chevron_up", 64 + (k - 1) * 22, y, RAMPS["gas"] if k != 1 else HEAL, 3)
        if 13 <= i <= 17:
            text(f, "+3", 64, by - 70 - (i - 13) * 4, 3, WHITE, GAS.o)
        # smoke rings rising as the pillar dies
        if i >= 19:
            lt = (i - 19) / 4.0
            for k in range(2):
                y = gy - 40 - lt * 52 - k * 24
                ellipse_ring(f, 64, y, 24 + lt * 18 + k * 6, 6 + lt * 3, 2, GAS.s if k else GAS.b)
            fade(f, 1.0 - lt * 0.7, i, i)
        frames.append(f)
    return frames


# ---------------------------------------------------------------------------- 2 Voltage Rush (Forked, self)

def sig_voltage_rush():
    """Forked lightning calls down from a storm cloud onto the user three times, wraps the user in a crackling
    cocoon, then a double chevron dashes forward on a burst of speed lines."""
    w, h, n = 128, 188, 24
    gy, by = ground(h), body(h)
    frames = []
    for i in range(n):
        f = canvas(w, h)
        rng = rng_for("volt-%d" % i)
        if i <= 9:
            grow = min(1.0, (i + 1) / 3.0) * (1.0 if i < 8 else 1.0 - (i - 7) / 3.0)
            if grow > 0:
                cloud(f, 64, 70, 24 * grow, STEEL, rng_for("volt-cloud"), lumps=7)
        for k, strike in enumerate((2, 4, 6)):
            if strike <= i <= strike + 1:
                x0 = 64 + (k - 1) * 16
                lightning(f, x0, 78, 64 + (k - 1) * 4, gy - 4, rng, segs=9, jitter=7, core=WHITE, glow=FORKED.l,
                          branches=3)
                if i == strike:
                    white_burst(f, 64, gy - 6, 18, 7, 8, 0.3 * k, rng, FORKED.l)
                    ground_shock(f, 64, gy, 30 + k * 6, 2, FORKED.b)
        if 6 <= i <= 15:
            rx, ry = 26 + 4 * math.sin(i), 44
            pts = []
            for k in range(14):
                a = k * TAU / 14 + i * 0.5
                pts.append((64 + math.cos(a) * rx, by - 12 + math.sin(a) * ry))
            for k in range(0, 14, 2):
                a, b = pts[k], pts[(k + 1) % 14]
                lightning(f, a[0], a[1], b[0], b[1], rng, segs=3, jitter=3, core=FORKED.h, glow=FORKED.b)
            for _ in range(5):
                a = rng.uniform(0, TAU)
                sparkle(f, 64 + math.cos(a) * rx * 1.15, by - 12 + math.sin(a) * ry * 1.1, 2, WHITE)
        if 11 <= i <= 21:
            lt = (i - 11) / 10.0
            x = 26 + ease_out(lt) * 56
            arrow = layer_like(f)
            for k in range(2):
                ax = x - k * 20
                poly(arrow, [(ax, by - 32), (ax + 22, by - 14), (ax, by + 4), (ax + 8, by - 14)],
                     FORKED.l if k == 0 else FORKED.b)
            art = layer_like(f)
            outline(art, arrow, INK)
            streaks(f, 6, x - 22, [by - 34 + k * 6 for k in range(9)], FORKED, lt)
            faded_layer(f, art, 1.0 - clamp01((lt - 0.55) / 0.45), i, 0)
        if i >= 18:
            for _ in range(4):
                a = rng.uniform(0, TAU)
                d = rng.uniform(10, 40)
                lightning(f, 64, by - 10, 64 + math.cos(a) * d, by - 10 + math.sin(a) * d, rng, segs=3, jitter=2,
                          core=FORKED.l)
            fade(f, 1.0 - (i - 18) / 6.0, i, 0)
        frames.append(f)
    return frames


# ---------------------------------------------------------------------------- 3 Leverage Up (Forked, self)

def sig_leverage_up():
    """A chart panel unfolds over the user; green candles climb, x2 and x5 tags pop, the last candle spikes as a
    huge arrow shoots up (x10), then a crack runs through the panel (the risk) and it shatters."""
    w, h, n = 144, 188, 26
    gy, by = ground(h), body(h)
    px0, py0, px1, py1 = 14, 50, 130, 114
    candles = [(28, 96, 104), (44, 91, 103), (60, 84, 96), (76, 88, 94), (92, 76, 86), (110, 61, 80)]
    frames = []
    for i in range(n):
        f = canvas(w, h)
        open_t = clamp01((i + 1) / 3.0)
        shatter = clamp01((i - 19) / 6.0)
        if shatter < 1:
            panel = layer_like(f)
            half = (py1 - py0) * 0.5 * ease_out(open_t)
            cy = (py0 + py1) * 0.5
            round_rect(panel, px0, cy - half, px1, cy + half, 5, "313638")
            if open_t >= 1:
                for gx in range(px0 + 12, px1, 16):
                    for y in range(py0 + 3, py1 - 2, 3):
                        panel.set(gx, y, "374e4a")
                for gyy in range(py0 + 12, py1, 14):
                    for x in range(px0 + 3, px1 - 2, 3):
                        panel.set(x, gyy, "374e4a")
            outline(f, panel, INK)
            for x in range(px0, px1):
                f.set(x, cy - half - 1, FORKED.b)
        shown = max(0, min(len(candles), (i - 2) // 2 + 1)) if i >= 2 else 0
        for k, (cx, top, bot) in enumerate(candles[:shown]):
            ramp = HEAL if not (k == 3 and i >= 17) else APDRAIN
            spike = k == len(candles) - 1 and i >= 14
            t_top = 50 if spike else top
            lay = layer_like(f)
            line(lay, cx, t_top - 6, cx, bot + 6, ramp.l)
            rect(lay, cx - 4, t_top, cx + 4, bot, ramp.b)
            rect(lay, cx - 4, t_top, cx - 2, bot, ramp.l)
            outline(f, lay, INK)
            if spike and i <= 16:
                glint(f, cx, t_top, 12, WHITE, thick_len=6)
        if 8 <= i <= 12:
            text(f, "x2", 40, 83 - (i - 8), 2, WHITE, HEAL.o)
        if 11 <= i <= 15:
            text(f, "x5", 78, 71 - (i - 11), 2, WHITE, HEAL.o)
        if 14 <= i <= 21:
            lt = (i - 14) / 7.0
            ay = by - 20 - ease_out(lt) * 58
            arrow = layer_like(f)
            rect(arrow, 66, ay + 14, 78, by - 6, FORKED.b)
            rect(arrow, 66, ay + 14, 69, by - 6, FORKED.l)
            poly(arrow, [(56, ay + 16), (72, ay - 4), (88, ay + 16)], FORKED.l)
            outline(f, arrow, INK)
            text(f, "x10", 72, ay - 16, 3, WHITE, FORKED.o)
        if 17 <= i <= 21:
            rng = rng_for("crack")
            pts = [(px0 + 4, 66)]
            x, y = px0 + 4, 66
            while x < px1 - 18:
                x += rng.uniform(8, 14)
                y = min(py1 - 6, max(py0 + 6, y + rng.uniform(-12, 12)))
                pts.append((x, y))
            for a, b in zip(pts, pts[1:]):
                thick_line(f, a[0], a[1], b[0], b[1], WHITE, 2)
        if shatter > 0:
            rng = rng_for("lev-shards")
            for k in range(18):
                sx = rng.uniform(px0, px1)
                sy = rng.uniform(py0, py1)
                shard(f, sx + rng.uniform(-1, 1) * shatter * 20, sy + ease_in(shatter) * 60, 8, 4,
                      rng.uniform(0, TAU), STEEL if k % 3 else HEAL, outlined=True)
            fade(f, 1.0 - shatter * 0.6, i, i)
        if i >= 19:
            for k in range(6):
                a = k * 1.1 + i
                sparkle(f, 72 + math.cos(a) * 30, by - 10 - (i - 19) * 6 - k * 4, 2, HEAL.h if k % 2 else WHITE)
        frames.append(f)
    return frames


# ---------------------------------------------------------------------------- 4 Chaos Strike (Glitched, melee)

def sig_chaos_strike():
    """A giant X slash rips through the target, tears into shifted glitch bands with an RGB split and error
    blocks, a second sweep swings low across it, and the corruption collapses into a burst of pixel shards."""
    w, h, n = 160, 156, 24
    gy, by = ground(h), body(h)
    cx, cy = 80, by - 6
    frames = []
    for i in range(n):
        f = canvas(w, h)
        rng = rng_for("chaos-%d" % i)
        if i <= 1:
            for _ in range(10 + i * 8):
                x, y = rng.uniform(30, 130), rng.uniform(cy - 50, cy + 20)
                rect(f, x, y, x + rng.randint(2, 6), y + rng.randint(1, 3), GLITCH.l if rng.random() < 0.6 else MAGENTA)
        if 2 <= i <= 12:
            slash = layer_like(f)
            reveal = clamp01((i - 1) / 2.0)
            crescent(slash, cx, cy, 58, 10, -0.8, 1.0, reveal, GLITCH, aspect=0.55, rot=0.75)
            crescent(slash, cx, cy, 58, 10, -0.8, 1.0, clamp01((i - 2) / 2.0), GLITCH, aspect=0.55, rot=-0.75)
            if i >= 5:
                offsets = [rng.randint(-9, 9) for _ in range(8)]
                slash = shift_bands(slash, 4, offsets)
            ghost(f, slash, -3, CYAN)
            ghost(f, slash, 3, MAGENTA)
            f.blit(slash)
            if i == 3:
                white_burst(f, cx, cy, 34, 12, 10, 0.4, rng, GLITCH.l)
                glint(f, cx, cy, 60, WHITE, thick_len=14)
            if i >= 5:
                for _ in range(4):
                    x, y = rng.uniform(25, 121), rng.uniform(cy - 55, cy + 8)
                    err = layer_like(f)
                    rect(err, x, y, x + 14, y + 8, INK)
                    for xx in range(int(x) + 2, int(x) + 12, 2):
                        err.set(xx, y + 4, GLITCH.l if rng.random() < 0.7 else MAGENTA)
                    outline(f, err, GLITCH.l)
        if 10 <= i <= 15:
            lt = clamp01((i - 10) / 2.0)
            sweep = layer_like(f)
            crescent(sweep, cx, cy + 4, 66, 12, -0.6, 1.2, lt, GLITCH, aspect=0.35, rot=0.0)
            ghost(f, sweep, -4, MAGENTA)
            f.blit(sweep)
            if i == 12:
                white_burst(f, cx, cy, 40, 14, 12, 0.1, rng, CYAN)
                shock(f, "diamond", cx, cy - 2, 34, 4, GLITCH.b)
        if 13 <= i <= 19:
            lt = (i - 13) / 6.0
            r = 46 * math.sin(lt * math.pi)
            for _ in range(int(40 * (1 - lt) + 10)):
                a = rng.uniform(0, TAU)
                d = rng.uniform(0, r)
                x, y = cx + math.cos(a) * d * 1.3, cy + math.sin(a) * d * 0.8
                s = rng.randint(2, 5)
                rect(f, x, y, x + s, y + s, rng.choice((GLITCH.b, GLITCH.l, MAGENTA, INK, WHITE)))
        if i >= 18:
            lt = (i - 18) / 5.0
            sparks = spark_set("chaos-shards", 16, vmin=0.5, vmax=1.0)
            draw_sparks(f, cx, cy, sparks, lt, 56, GLITCH, gravity=18, width=2)
            trng = rng_for("chaos-tears")
            for k in range(6):
                ty = cy - 32 + k * 9 + trng.randint(-2, 2)
                half = trng.uniform(14, 34) * (1 - lt)
                off = trng.randint(-10, 10) + (3 if i % 2 else -3)
                if half > 2:
                    for x in range(int(cx + off - half), int(cx + off + half)):
                        if keep_dither(x, ty, 0.95 - lt * 0.5):
                            f.set(x, ty, CYAN if k % 2 else MAGENTA)
        frames.append(f)
    return frames


# ---------------------------------------------------------------------------- 5 Data Scramble (Glitched, debuff)

def sig_data_scramble():
    """A storm of 0s and 1s spirals in around the target while scan bars sweep it, a big ? flickers above it,
    the bits implode, and a static burst blows out as two stat-down arrows (Atk, Speed) drop through it."""
    w, h, n = 144, 156, 26
    gy, by = ground(h), body(h)
    cx, cy = 72, by - 14
    bits = [(k * TAU / 22, 0.75 + (k % 5) * 0.06, "bit0" if k % 2 else "bit1") for k in range(22)]
    frames = []
    for i in range(n):
        f = canvas(w, h)
        rng = rng_for("scramble-%d" % i)
        if i <= 17:
            spin = i * 0.32
            tighten = 1.0 - ease_in(clamp01((i - 14) / 3.0))
            for a0, rmul, name in bits:
                a = a0 + spin * (1.3 - rmul)
                r = 62 * rmul * (0.55 + 0.45 * tighten) * (1.0 if i > 2 else 0.6 + 0.2 * i)
                x, y = cx + math.cos(a) * r, cy + math.sin(a) * r * 0.5
                big_glyph(f, name, x, y, GLITCH if rmul < 0.9 else Ramp(INK, GLITCH.s, GLITCH.l, CYAN, WHITE), 2)
        if 3 <= i <= 14:
            for k in range(2):
                yy = cy - 46 + ((i * 9 + k * 37) % 76)
                for x in range(cx - 50, cx + 50):
                    if keep_dither(x, int(yy), 0.75):
                        f.set(x, yy, CYAN if k == 0 else MAGENTA)
                        f.set(x, yy + 1, GLITCH.b)
            for _ in range(14):
                x, y = rng.uniform(cx - 44, cx + 44), rng.uniform(cy - 36, cy + 30)
                rect(f, x, y, x + 2, y + 2, rng.choice((GLITCH.l, WHITE, MAGENTA)))
        if 9 <= i <= 16:
            wob = (2 if i % 2 else -2) if i < 15 else 0
            text(f, "?", cx + wob, cy - 56, 5, WHITE if i % 3 else CYAN, GLITCH.o)
        if i == 17:
            white_burst(f, cx, cy, 30, 10, 10, 0.5, rng, CYAN)
        if i >= 17:
            lt = (i - 17) / 8.0
            r = 10 + ease_out(lt) * 52
            static = layer_like(f)
            for _ in range(int(260 * (1 - lt * 0.7))):
                a = rng.uniform(0, TAU)
                d = rng.uniform(r * 0.6, r)
                static.set(cx + math.cos(a) * d * 1.2, cy + math.sin(a) * d * 0.7,
                           rng.choice((WHITE, GLITCH.l, GLITCH.b, MAGENTA)))
            for k in range(2):
                down_arrow(static, cx - 24 + k * 48, cy - 34 + ease_in(lt) * 44 + k * 6, 8, DEBUFFISH)
            faded_layer(f, static, 1.0 - lt * 0.6, i, 0)
        frames.append(f)
    return frames


# ---------------------------------------------------------------------------- 6 Bit Rot (Glitched, ranged multi)

def sig_bit_rot():
    """Corrupted blocks blink into the air and rain onto the target, splash into a sickly rot that spreads in
    holes and dead pixels (a skull flickers in it), then crumbles away. Plays once per hit, so it is short and the
    hit lands on frame 2, when the hit reaction plays."""
    w, h, n = 128, 140, 16
    gy, by = ground(h), body(h)
    cx, cy = 64, by - 6
    hit = 2
    rng0 = rng_for("bit-rot")
    blocks = [(rng0.uniform(-20, 20), rng0.uniform(8, 44), rng0.randint(0, 1), rng0.randint(3, 6),
               rng0.choice(ROT.tones()[1:])) for _ in range(26)]
    blobs = [(rng0.uniform(-30, 30), rng0.uniform(-26, 16), rng0.uniform(6, 16), rng0.uniform(0, 0.35)) for _ in range(9)]
    frames = []
    for i in range(n):
        f = canvas(w, h)
        rng = rng_for("rot-%d" % i)
        for dx, y0, start, s, col in blocks:
            age = i - start
            if 0 <= age <= 2:
                y = lerp(y0, cy - 4, ease_in(age / 2.0))
                x = cx + dx
                if age == 0:
                    rect(f, x + 1, y + 1, x + s - 1, y + s - 1, col)
                else:
                    rect(f, x, y, x + s, y + s, col)
                    f.set(x, y, ROT.h)
                    for k in range(1, 3):
                        f.set(x + s // 2, y - k * 3 * age, col)
        if i == hit:
            white_burst(f, cx, cy, 30, 12, 9, 0.2, rng, ROT.h)
            ground_shock(f, cx, gy, 40, 3, ROT.b, ROT.h)
        if i >= hit:
            lt = (i - hit) / (n - 1 - hit)
            grow = ease_out(min(1.0, lt * 2.0))
            rot = layer_like(f)
            for bx, byy, br, delay in blobs:
                rr = br * grow * clamp01((lt - delay) / 0.4 + 0.3)
                disc(rot, cx + bx, cy + byy, rr, ROT.b)
                disc(rot, cx + bx - rr * 0.2, cy + byy - rr * 0.2, rr * 0.55, ROT.s)
            for (x, y) in list(rot.px):
                if (x * 7 + y * 13 + i * 5) % 11 == 0:
                    del rot.px[(x, y)]
            outline(f, rot, ROT.o)
            for _ in range(int(16 * grow)):
                x, y = rng.uniform(cx - 40, cx + 40), rng.uniform(cy - 34, cy + 22)
                f.set(x, y, ROT.h if rng.random() < 0.5 else WHITE)
            if hit + 2 <= i <= hit + 7:
                big_glyph(f, "skull", cx, cy - 40 - (i - hit - 2), ROT, 3, edge=ROT.o, white=ROT.h)
            if lt > 0.6:
                crumble = (lt - 0.6) / 0.4
                fade(f, 1.0 - crumble, i, i)
                for k in range(10):
                    x = cx + (k - 5) * 7
                    y = min(gy - 4, cy + ease_in(crumble) * 26 + (k % 3) * 4)
                    rect(f, x, y, x + 3, y + 3, ROT.b)
        frames.append(f)
    return frames


# ---------------------------------------------------------------------------- 7 Viral Surge (Meme, AoE ranged)

VIRAL_COUNTS = ("1", "2", "5", "12", "37", "99", "99+", "99+")


def badge(f, cx, cy, label, scale=1.0):
    """A red notification badge (a pill with a speech tail) with a white count."""
    tw = (len(label) * 4 - 1) * 2
    half_w = (tw / 2.0 + 6) * scale
    half_h = 10 * scale
    lay = layer_like(f)
    round_rect(lay, cx - half_w, cy - half_h, cx + half_w, cy + half_h, min(half_w, half_h), BADGE.b)
    poly(lay, [(cx - 7 * scale, cy + half_h - 1), (cx + 2 * scale, cy + half_h - 1), (cx - 9 * scale, cy + half_h + 7 * scale)],
         BADGE.b)
    for x in range(math.floor(cx - half_w + 5), math.ceil(cx + half_w - 5)):
        lay.set(x, cy - half_h + 2, BADGE.l)
    outline(f, lay, INK)
    if scale >= 0.8:
        text(f, label, cx, cy + 1, 2, WHITE, BADGE.o)


def sig_viral_surge():
    """A torrent of likes slams down onto the target (the hit, frame 2); a notification badge pops up over it and
    its count races to 99+ while likes multiply around it in generations (1, 2, 4, 8); then the badge bursts and
    the whole swarm sprays out as hearts and upvotes that pop into sparkles."""
    w, h, n = 160, 156, 24
    gy, by = ground(h), body(h)
    cx, cy = w // 2, by - 8
    bx, bcy = cx, 46
    hit, burst = 2, 11
    rng0 = rng_for("viral")
    icons = []
    for g in range(4):
        count = 2 ** g
        for k in range(count):
            a = (k + 0.5) / count * TAU + g * 0.6
            r = 20 + 9 * g
            ox, oy = math.cos(a) * r * 1.25, math.sin(a) * r * 0.62
            vx = math.cos(a) * rng0.uniform(60, 120) * (1.0 - g * 0.2)
            vy = -rng0.uniform(40, 110) if oy > -10 else -rng0.uniform(10, 50)
            icons.append((g, ox, oy, "heart" if (k + g) % 2 == 0 else "chevron_up", vx, vy, rng0.uniform(0.35, 0.55)))
    rain = [(rng0.uniform(-24, 24), rng0.uniform(0.1, 0.9), "heart" if k % 3 else "chevron_up") for k in range(10)]
    frames = []
    for i in range(n):
        f = canvas(w, h)
        rng = rng_for("viral-%d" % i)
        if i < hit:
            col_w = 34 - i * 10
            top = 8 + i * 30
            beam = layer_like(f)
            rect(beam, cx - col_w / 2.0, top, cx + col_w / 2.0, cy + 4, MEME.b)
            rect(beam, cx - col_w / 4.0, top + 4, cx + col_w / 4.0, cy + 4, MEME.l)
            line(beam, cx, top + 6, cx, cy + 4, MEME.h)
            outline(f, beam, INK)
            for k, (dx, frac, name) in enumerate(rain):
                x, y = cx + dx, top + (cy - top) * frac
                line(f, x, y - 6, x, y - 18, WHITE if k % 2 else MEME.h)
                big_glyph(f, name, x, y, PINK if name == "heart" else MEME, 1)
        if i == hit:
            white_burst(f, cx, cy, 44, 16, 12, 0.3, rng, MEME.l)
            glint(f, cx, cy, 62, WHITE, thick_len=12)
            ground_shock(f, cx, gy, 44, 3, MEME.b)
        if hit < i <= 14:
            lt = (i - hit - 1) / 12.0
            rg = layer_like(f)
            ground_shock(rg, cx, gy, 44 + ease_out(lt) * 30, 2, MEME.b)
            faded_layer(f, rg, 1.0 - lt, i, 0)
        if hit < i < burst:
            age = i - hit - 1
            pop = (0.7, 1.15, 1.0, 1.08, 1.0, 1.12, 1.18, 1.22)[age]
            for g, ox, oy, name, _, _, _ in icons:
                ga = age - (1 + g)
                if ga < 0:
                    continue
                t = ease_out(min(1.0, (ga + 1) / 2.0))
                big_glyph(f, name, bx + ox * t, bcy + oy * t, PINK if name == "heart" else MEME, 2 if g < 2 else 1)
            badge(f, bx, bcy, VIRAL_COUNTS[age], pop)
            if age >= 4:
                for _ in range(4):
                    sparkle(f, bx + rng.uniform(-34, 34), bcy + rng.uniform(-16, 16), 2, WHITE)
        if i == burst:
            white_burst(f, bx, bcy, 30, 12, 10, 0.2, rng, PINK.l)
        if i >= burst:
            t = (i - burst + 1) / 20.0
            for g, ox, oy, name, vx, vy, life in icons:
                if t > life + 0.05:
                    continue
                x = bx + ox + drag(vx, t, 2.6)
                y = bcy + oy + vy * t + 260 * t * t
                ramp = PINK if name == "heart" else MEME
                if t > life:
                    sparkle(f, x, y, 4, WHITE, core=ramp.l)
                else:
                    big_glyph(f, name, x, y, ramp, 2 if g < 2 else 1)
        frames.append(f)
    return frames


# ---------------------------------------------------------------------------- 8 Jackpot Shot (Meme, ranged)

REEL_SYMBOLS = ("coin0", "diamond_l", "heart", "seven", "bean")


def slot_machine(f, cx, top, scale_y, reels, lights_on):
    """The cabinet with three reel windows; reels: three (symbol, offset) pairs."""
    cw, chh = 98, 80 * scale_y
    x0, x1 = cx - cw / 2, cx + cw / 2
    y0, y1 = top, top + chh
    cab = layer_like(f)
    round_rect(cab, x0, y0, x1, y1, 8, GOLD.b)
    round_rect(cab, x0 + 3, y0 + 3, x1 - 3, y0 + 12 * scale_y, 4, GOLD.l)
    rect(cab, x0 + 4, y1 - 12 * scale_y, x1 - 4, y1 - 4, GOLD.s)
    for k in range(7):
        lx = x0 + 10 + k * 13
        disc(cab, lx, y0 + 7 * scale_y, 2.5, WHITE if (k + lights_on) % 2 == 0 else MEME.s)
    outline(f, cab, INK)
    for r, (sym, off) in enumerate(reels):
        wx0 = x0 + 10 + r * 27
        wy0, wy1 = y0 + 18 * scale_y, y0 + 58 * scale_y
        win = layer_like(f)
        rect(win, wx0, wy0, wx0 + 23, wy1, "c7dcd0")
        rect(win, wx0, wy0, wx0 + 23, wy0 + 3, STEEL.l)
        outline(f, win, INK)
        midy = (wy0 + wy1) / 2
        if off is None:
            big_glyph(f, sym, wx0 + 11.5, midy, PINK if sym == "seven" else GOLD, 2)
        else:
            for j in (-1, 0, 1):
                yy = midy + off + j * 18
                if wy0 + 4 < yy < wy1 - 4:
                    big_glyph(f, REEL_SYMBOLS[(r * 2 + j + int(off)) % len(REEL_SYMBOLS)], wx0 + 11.5, yy, GOLD, 2)
            for x in range(int(wx0) + 2, int(wx0) + 22, 3):
                f.set(x, midy - 10, STEEL.l)
                f.set(x, midy + 10, STEEL.l)
    lever_y = y0 + (24 if lights_on < 0 else 10) * scale_y
    thick_line(f, x1 + 2, y0 + 30 * scale_y, x1 + 10, lever_y, STEEL.b, 3)
    disc(f, x1 + 10, lever_y, 5, APDRAIN.b)
    ring(f, x1 + 10, lever_y, 5, 1, INK)


def sig_jackpot_slots():
    """A golden slot machine drops onto the target, the lever pulls, three reels spin and lock on 7 7 7, the
    cabinet flashes and blows a fountain of coins high over the field."""
    w, h, n = 160, 172, 24
    gy, by = ground(h), body(h)
    cx = 80
    rest_top = gy - 86
    rng0 = rng_for("jackpot-coins")
    coins = [((1 if k % 2 else -1) * rng0.uniform(40, 250), -rng0.uniform(150, 215), rng0.randint(0, 3), k)
             for k in range(30)]
    frames = []
    for i in range(n):
        f = canvas(w, h)
        rng = rng_for("slots-%d" % i)
        if i <= 4:
            top = lerp(6, rest_top, ease_in(i / 4.0))
            sy = 0.86 if i == 4 else 1.0
            ellipse_fill(f, cx, gy - 1, 18 + i * 8, 3, "3e3546")
            if 1 <= i <= 3:
                for k in range(6):
                    x = cx - 40 + k * 16
                    line(f, x, top - 3, x, max(2, top - 10 - i * 6), WHITE if k % 2 else GOLD.l)
        elif i == 5:
            top, sy = rest_top - 4, 1.04
        else:
            top, sy = rest_top, 1.0
        if i == 4:
            ground_shock(f, cx, gy, 50, 3, GOLD.b)
            white_burst(f, cx, gy - 6, 20, 8, 8, 0.0, rng, GOLD.l)
        stops = (9, 11, 13)
        reels = []
        for r in range(3):
            if i >= stops[r]:
                reels.append(("seven", None))
            else:
                reels.append(("", (i * 7 + r * 5) % 18))
        if i <= 17:
            if 14 <= i <= 16:
                white_burst(f, cx, top + 40, 64, 24, 14, 0.15 * i, rng, GOLD.l)
            slot_machine(f, cx, top, sy, reels, -1 if 5 <= i <= 6 else i)
            if 13 <= i <= 17:
                for k in range(8):
                    a = k * TAU / 8 + i * 0.2
                    glint(f, cx + math.cos(a) * 58, top + 40 + math.sin(a) * 46, 8, WHITE)
        else:
            lt = (i - 17) / 6.0
            ghost_f = canvas(w, h)
            slot_machine(ghost_f, cx, top, 1.0, [("seven", None)] * 3, i)
            faded_layer(f, ghost_f, 1.0 - lt, i, 0)
        if i >= 14:
            purse = layer_like(f)
            for vx, vy, phase, k in coins:
                t = (i - 14 - (k % 5)) / 18.0
                if t < 0:
                    continue
                y = rest_top + 20 + vy * t + 150 * t * t
                if y > gy - 4:
                    continue
                big_glyph(purse, ("coin0", "coin1", "coin2", "coin3")[(i + phase) % 4], cx + drag(vx, t, 2.5), y, GOLD, 2)
            faded_layer(f, purse, 1.0 - clamp01((i - 20) / 4.0), i, 0)
        frames.append(f)
    return frames


# ---------------------------------------------------------------------------- 9 All-In (Meme, melee)

def sig_all_in():
    """Chips slide in one by one and pile into a teetering tower over the target, the whole tower slams down, and
    the chips burst out spinning, bounce and clatter to rest on the ground before fading."""
    w, h, n = 144, 188, 26
    gy, by = ground(h), body(h)
    cx = w // 2
    stack_n = 9
    rest = gy - 7
    grav = 700.0
    rng0 = rng_for("all-in-chips")
    chips_out = [((1 if k % 2 else -1) * rng0.uniform(60, 190), -rng0.uniform(120, 260), rng0.uniform(0, TAU),
                  CHIP_RAMPS[k % 4]) for k in range(22)]
    frames = []
    for i in range(n):
        f = canvas(w, h)
        rng = rng_for("allin-%d" % i)
        if i <= 7:
            built = min(stack_n, i + 2)
            base_y = 102
            for k in range(built):
                y = base_y - k * 7
                x = cx + math.sin(k * 1.7 + i * 0.3) * 2
                if k == built - 1 and i < 7:
                    slide = ease_out(0.6 + 0.4 * (i % 2))
                    x = lerp(18, cx, slide)
                    if slide < 1:
                        for s in range(3):
                            line(f, x - 24 - s * 5, y - 2 + s * 3, x - 14 - s * 5, y - 2 + s * 3,
                                 WHITE if s % 2 else MEME.l)
                chip(f, x, y, 20, 6, CHIP_RAMPS[k % 4])
        elif i <= 9:
            drop = ease_in((i - 7) / 2.0)
            base_y = lerp(102, gy - 10, drop)
            squash = 1 - 0.4 * drop
            top_y = base_y - (stack_n - 1) * 7 * squash
            for k in range(stack_n):
                chip(f, cx, base_y - k * 7 * squash, 20, 6, CHIP_RAMPS[k % 4])
            for k in range(7):
                x = cx - 24 + k * 8
                line(f, x, top_y - 8, x, top_y - 8 - 40 * drop, WHITE if k % 2 else MEME.l)
        if i == 9:
            white_burst(f, cx, by, 46, 18, 12, 0.2, rng, MEME.l)
            glint(f, cx, by, 60, WHITE, thick_len=14)
            ground_shock(f, cx, gy, 60, 4, MEME.b)
        if 10 <= i <= 12:
            shock(f, "circle", cx, by, 30 + (i - 10) * 14, 4, MEME.b)
        if i >= 10:
            t = (i - 9) / 20.0
            pile = layer_like(f)
            for vx, vy, spin, ramp in chips_out:
                y0 = by - 4
                t_land = (-vy + math.sqrt(vy * vy + 2 * grav * (rest - y0))) / grav
                if t < t_land:
                    x = cx + drag(vx, t, 3.0)
                    y = y0 + vy * t + 0.5 * grav * t * t
                    ry = abs(math.cos(spin + t * 14)) * 6 + 1
                else:
                    x = cx + drag(vx, t_land, 3.0) + vx * 0.15 * min(t - t_land, 0.15)
                    y = rest
                    ry = 5
                chip(pile, x, y, 9, ry, ramp)
            lt = (i - 10) / 15.0
            faded_layer(f, pile, 1.0 - clamp01((lt - 0.55) / 0.45), i, i)
        if 9 <= i <= 14:
            for k in range(5):
                smoke_puff(f, cx + (k - 2) * 18, gy - 4 - (i - 9) * 2, 6 + (i - 9), "625565", "9babb2", 1.0 - (i - 9) / 6)
        frames.append(f)
    return frames


# ---------------------------------------------------------------------------- 10 Finish Burn (Burned, ranged)

def flame_trail(f, hx, hy, ux, uy, length, width, wobble_phase):
    """A tapered comet tail behind a head at (hx, hy) moving along (ux, uy): nested ember-coloured bands from a
    red rim to a pale core, each shorter and narrower, with a flickering edge."""
    nx, ny = -uy, ux
    lay = layer_like(f)
    for k, col in enumerate(EMBERS):
        sc = 1.0 - k * 0.17
        ln, wd = length * sc, width * sc
        left, right = [], []
        for s in range(9):
            u = s / 8.0
            half = wd * (1 - u) ** 1.3
            wl = math.sin(u * 9 + wobble_phase + k) * 2 * u
            wr = math.sin(u * 7 + wobble_phase * 0.8 + k * 2) * 2 * u
            bx, by = hx - ux * ln * u, hy - uy * ln * u
            left.append((bx + nx * (half + wl), by + ny * (half + wl)))
            right.append((bx - nx * (half + wr), by - ny * (half + wr)))
        poly(lay, left + right[::-1], col)
    outline(f, lay, INK)


def sig_finish_burn():
    """A blazing meteor with a tapering comet tail streaks down onto the target, detonates, and a towering pillar
    of fire roars up inside a burning ring before collapsing into a billowing smoke column and drifting embers."""
    w, h, n = 160, 188, 24
    gy, by = ground(h), body(h)
    cx = w // 2
    embers = particle_set("finish-embers", 24, spread=1.6, base=-math.pi / 2, vmin=0.4, vmax=1.0)
    sx, sy, ex, ey = 34.0, 26.0, float(cx), by - 6.0
    dist = math.hypot(ex - sx, ey - sy)
    ux, uy = (ex - sx) / dist, (ey - sy) / dist
    frames = []
    for i in range(n):
        f = canvas(w, h)
        rng = rng_for("finish-%d" % i)
        if i <= 5:
            lt = ease_in(i / 5.0)
            mx, my = lerp(sx, ex, lt), lerp(sy, ey, lt)
            flame_trail(f, mx, my, ux, uy, 34 + 8 * i, 15, i * 2.1)
            ball = layer_like(f)
            disc(ball, mx, my, 14, BURNED.b)
            disc(ball, mx - 2, my - 2, 10, BURNED.l)
            disc(ball, mx - 4, my - 4, 5, "fbff86")
            outline(f, ball, INK)
            for _ in range(6):
                a = rng.uniform(0, TAU)
                d = rng.uniform(17, 26)
                sparkle(f, mx + math.cos(a) * d, my + math.sin(a) * d, 2, "f9c22b")
        if i == 6:
            white_burst(f, cx, by, 60, 22, 14, 0.25, rng, BURNED.h)
            glint(f, cx, by, 70, WHITE, thick_len=18)
            ground_shock(f, cx, gy, 72, 5, BURNED.b, "fbff86")
        if i >= 16:
            lt = (i - 16) / 7.0
            smoke = layer_like(f)
            for k in range(6):
                yy = gy - 22 - k * 18 - lt * 30
                rr = 9 + k * 2.5 + lt * 6
                xx = cx + math.sin(k * 1.3 + i * 0.4) * (3 + k)
                smoke_puff(smoke, xx, yy, rr, "3e3546", "625565", 1.0 - k * 0.08)
            for s in (-1, 1):
                smoke_puff(smoke, cx + s * (22 + lt * 14), gy - 12 - lt * 6, 10 + lt * 4, "3e3546", "625565", 1.0)
            ellipse_fill(smoke, cx, gy - 1, 50 * (1 - lt * 0.3), 4, "3e3546")
            faded_layer(f, smoke, 1.0 - lt * 0.75, i, 0)
        if 7 <= i <= 20:
            lt = (i - 7) / 13.0
            grow = ease_out3(min(1.0, lt * 2.4)) * (1 - ease_in(clamp01((lt - 0.62) / 0.38)))
            for k in range(14):
                a = k * TAU / 14
                fh = (14 + 6 * math.sin(i * 1.3 + k)) * min(1.0, lt * 3)
                flame_tongue(f, cx + math.cos(a) * 64, gy - 2 + math.sin(a) * 12, fh, 10, math.sin(i + k) * 0.6,
                             EMBERS[1:], INK)
            for k, xo in enumerate((-26, -13, 0, 13, 26)):
                hh = (150 - abs(xo) * 2.4) * grow * (0.82 + 0.18 * math.sin(i * 1.9 + k * 1.3))
                if hh > 8:
                    flame_tongue(f, cx + xo, gy, hh, 30 - abs(xo) * 0.35, math.sin(i * 0.8 + k) * 0.7, EMBERS, INK)
        if i >= 8:
            lt = (i - 8) / 15.0
            for k, (a, v, s, rv) in enumerate(embers):
                x, y = fly(cx, gy - 10, a, v * 1.3, 70, clamp01(lt * 1.1 - (k % 4) * 0.05), -20)
                if lt < 0.9 or rv > lt:
                    disc(f, x, y, 1.5 if k % 3 else 2.2, EMBERS[(k + i) % 5])
        frames.append(f)
    return frames


def _finished(fn):
    """Wrap a generator so every frame gets soft edges."""
    def run():
        frames = fn()
        for f in frames:
            soften_edges(f)
        return frames
    run.__name__ = fn.__name__
    run.__doc__ = fn.__doc__
    return run


MYTHIC = {
    # strip tag: (generator, fps, loop)
    "fuel_surge": (_finished(sig_fuel_surge), 20, False),
    "voltage_rush": (_finished(sig_voltage_rush), 20, False),
    "leverage_up": (_finished(sig_leverage_up), 20, False),
    "chaos_strike": (_finished(sig_chaos_strike), 22, False),
    "data_scramble": (_finished(sig_data_scramble), 20, False),
    "bit_rot": (_finished(sig_bit_rot), 20, False),
    "viral_surge": (_finished(sig_viral_surge), 20, False),
    "jackpot_slots": (_finished(sig_jackpot_slots), 18, False),
    "all_in": (_finished(sig_all_in), 20, False),
    "finish_burn": (_finished(sig_finish_burn), 20, False),
}
