#!/usr/bin/env python3
"""Builds the Social Lobby scenery as Crocotile-style OBJ models and a placement manifest.

Every face maps whole atlas pixels from social_lobby_scenery.png at the density the
Crocotile scenes use (1 texel = 0.3125 units, 16 px = 5 units), so the models read as
pixel-perfect next to Loomville. Sloped roofs and the colosseum's wall tops are the only
faces that stretch a little.

The OBJ files use Crocotile's export format (right-handed with x mirrored, CRLF), so they
can be opened in Crocotile 3D. AgentScripts/BuildSocialLobby.cs imports them, builds the
prefabs and places the manifest in Assets/Scenes/SocialLobby.unity.

    python AgentScripts/social_lobby_models.py
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import social_lobby_texture as tex  # noqa: E402

PX = 0.3125
AW, AH = tex.W, tex.H
tex.build()
tex.keep_hand_painted(tex.ATLAS_PATH)
REG = {name: (x, y, w, h) for name, x, y, w, h, _, _ in tex.REGIONS}

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR = os.path.join(ROOT, "Assets", "Sprites", "World", "SocialLobby", "Models")
MANIFEST = os.path.join(ROOT, "AgentScripts", "social_lobby_layout.json")
ATLAS = "social_lobby_scenery.png"

# Floor height of the hub spawn and the ferryman; every walkable top sits here.
Y0 = -2.5
# Water sits 30 px below the deck, where the quay tile's painted waterline is.
WATER = -30 * 0.3125
ROAD_X = 5.0
# How far inside its texel a cloth vertex's UV sits (pixels); see Model.cloth.
CLOTH_UV_INSET = 0.002


def P(n):
    return n * PX


def add(*vs):
    return tuple(sum(c) for c in zip(*vs))


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def mul(v, s):
    return tuple(x * s for x in v)


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def norm(v):
    n = math.sqrt(dot(v, v))
    return tuple(x / n for x in v)


X, Y, Z = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)
NX, NY, NZ = (-1.0, 0.0, 0.0), (0.0, -1.0, 0.0), (0.0, 0.0, -1.0)


def uv(px, py):
    return (px / AW, 1.0 - py / AH)


def outward(d):
    """Front normal of a face whose +u edge runs along d and whose +v edge is +y."""
    return cross(Y, d)


# Mitre of a square corner (tan 45 degrees): see Model.relief.
MITRE = 1.0


class Model:
    """Faces in Unity space (left-handed). Points run clockwise seen from the face's front,
    so the normal is cross(b - a, c - a). A quad's front normal is cross(ay, ax)."""

    def __init__(self, name):
        self.name = name
        self.faces = []

    def poly(self, pts, uvs, facing=None):
        # corners that meet (a hull's sides at its stem) drop out; a face with no area is skipped
        kept = [(p, t) for i, (p, t) in enumerate(zip(pts, uvs))
                if math.dist(p, pts[i - 1]) > 1e-6]
        if len(kept) < 3:
            return
        pts, uvs = [p for p, _ in kept], [t for _, t in kept]
        n = (0.0, 0.0, 0.0)                         # Newell's normal, sound for any convex polygon
        for i, a in enumerate(pts):
            b = pts[(i + 1) % len(pts)]
            n = add(n, ((a[1] - b[1]) * (a[2] + b[2]), (a[2] - b[2]) * (a[0] + b[0]), (a[0] - b[0]) * (a[1] + b[1])))
        if dot(n, n) < 1e-12:
            return
        n = norm(n)                                 # the same as cross(b - a, c - a) on a triangle
        if facing is not None and dot(n, facing) < 0:
            pts, uvs, n = pts[::-1], uvs[::-1], mul(n, -1)
        self.faces.append((list(pts), list(uvs), n))

    def quad(self, o, ax, ay, rect, flip_u=False):
        """o = bottom-left corner, ax = +u edge, ay = +v edge (toward the texture's top row)."""
        x, y, w, h = rect
        u0, u1 = (x + w, x) if flip_u else (x, x + w)
        p0, p1, p2, p3 = o, add(o, ax), add(o, ax, ay), add(o, ay)
        self.poly([p0, p3, p2, p1], [uv(u0, y + h), uv(u0, y), uv(u1, y), uv(u1, y + h)])

    def area(self, o, ux, uy, w, h, region, phase=(0, 0), su=PX, sv=PX):
        """Tiles a w x h px rectangle with a seamless region (name or atlas rect).
        su and sv are world units per pixel along ux and uy."""
        rx, ry, rw, rh = REG[region] if isinstance(region, str) else region
        v = 0
        while v < h - 1e-6:
            off_v = (phase[1] + v) % rh
            ch = min(rh - off_v, h - v)
            u = 0
            while u < w - 1e-6:
                off_u = (phase[0] + u) % rw
                cw = min(rw - off_u, w - u)
                rect = (rx + off_u, ry + rh - off_v - ch, cw, ch)
                corner = add(o, mul(ux, u * su), mul(uy, v * sv))
                self.quad(corner, mul(ux, cw * su), mul(uy, ch * sv), rect)
                u += cw
            v += ch

    def image(self, o, ux, uy, region, crop=None, flip_u=False):
        """One region, or a crop (x, y, w, h) inside it, at 1:1."""
        rx, ry, rw, rh = REG[region]
        if crop:
            rx, ry, rw, rh = rx + crop[0], ry + crop[1], crop[2], crop[3]
        self.quad(o, mul(ux, P(rw)), mul(uy, P(rh)), (rx, ry, rw, rh), flip_u)

    def cloth(self, o, ux, uy, rect, flip_u=False):
        """Like quad, but one quad per opaque texel, for Environment/ClothWindLit. Each texel's UVs
        sit 0.002 px inside it, so the shader knows which texel a vertex belongs to and can move
        whole rows of texels together without stretching them. ux and uy are unit vectors."""
        x0, y0, w, h = rect
        e = CLOTH_UV_INSET
        for ty in range(h):
            for tx in range(w):
                if (x0 + tx, y0 + ty) not in tex.PIXELS:
                    continue
                col = w - 1 - tx if flip_u else tx
                p0 = add(o, mul(ux, P(col)), mul(uy, P(h - 1 - ty)))
                p1, p3 = add(p0, mul(ux, PX)), add(p0, mul(uy, PX))
                p2 = add(p1, mul(uy, PX))
                px, py = x0 + tx, y0 + ty
                u0, u1 = (px + 1 - e, px + e) if flip_u else (px + e, px + 1 - e)
                self.poly([p0, p3, p2, p1], [uv(u0, py + 1 - e), uv(u0, py + e), uv(u1, py + e), uv(u1, py + 1 - e)])

    def cloth_rows(self, o, ux, uy, rect, flip_u=False):
        """Like cloth, for cloth whose rows each move as one (hung from above or rooted below, in
        one group): a quad per run of opaque texels in a row instead of one per texel."""
        x0, y0, w, h = rect
        e = CLOTH_UV_INSET
        for ty in range(h):
            tx = 0
            while tx < w:
                if (x0 + tx, y0 + ty) not in tex.PIXELS:
                    tx += 1
                    continue
                start = tx
                while tx < w and (x0 + tx, y0 + ty) in tex.PIXELS:
                    tx += 1
                col = w - tx if flip_u else start
                p0 = add(o, mul(ux, P(col)), mul(uy, P(h - 1 - ty)))
                p1, p3 = add(p0, mul(ux, P(tx - start))), add(p0, mul(uy, PX))
                p2 = add(p1, mul(uy, PX))
                py = y0 + ty
                u0, u1 = (x0 + tx - e, x0 + start + e) if flip_u else (x0 + start + e, x0 + tx - e)
                self.poly([p0, p3, p2, p1], [uv(u0, py + 1 - e), uv(u0, py + e), uv(u1, py + e), uv(u1, py + 1 - e)])

    def wall(self, o, d, rows, ends=(MITRE, MITRE)):
        """Rows of 32 px images along d from o, bottom row first, in relief (see RELIEF).
        None leaves a gap. ends mitre the corners (see relief)."""
        face = Relief()
        for r, regions in enumerate(rows):
            for c, region in enumerate(regions):
                if region:
                    face.put(32 * c, 32 * r, region)
        self.relief(o, d, Y, face, ends)

    def relief(self, o, ux, uy, face, ends=(None, None), through=0, skin=None):
        """A Relief face: each pixel stands h pixels out of the plane through o (negative sinks it),
        with side walls wherever neighbouring pixels differ. Fronts merge into rectangles of
        consecutive atlas pixels; a side wall stretches the edge texel of the pixel it belongs to
        (the one standing further out) across its depth, so every UV still lands on a pixel corner.
        ends gives the tangent of half the turn at the face's left (i = 0) and right (i = width)
        corners: pixels standing out there run on to meet the next face's at the mitre, as on the
        colosseum's decagon or a house's corners. None closes the end with a wall instead.
        through, in pixels, carries the walls round transparent holes back through a wall that
        thick (the aqueduct's arches). skin(kind, b, k) names a seamless region to line those
        holes with instead (stone through an arch, moss in its crown): u runs across the depth,
        v along the hole's edge; kind is "col" (an upright wall at column boundary b, row k) or
        "row" (a soffit or sill at row boundary b, column k)."""
        cells = face.cells
        if not cells:
            return
        n = cross(uy, ux)
        width = max(i for i, _ in cells) + 1
        height = max(j for _, j in cells) + 1

        def pt(i, j, d, ext=0.0):
            return add(o, mul(ux, P(i + ext)), mul(uy, P(j)), mul(n, P(d)))

        def mitre(i, d):
            """Extra run along ux at depth d where column boundary i is a mitred end."""
            if d <= 0:
                return 0.0
            if i == 0 and ends[0] is not None:
                return -d * ends[0]
            if i == width and ends[1] is not None:
                return d * ends[1]
            return 0.0

        # fronts: greedy rectangles of equal height over consecutive atlas pixels
        done = set()
        for (i, j) in sorted(cells, key=lambda c: (c[1], c[0])):
            if (i, j) in done:
                continue
            ax, ay, h = cells[(i, j)]

            def fits(ii, jj):
                c = cells.get((ii, jj))
                return c is not None and (ii, jj) not in done and c[2] == h and \
                    c[0] == ax + ii - i and c[1] == ay - (jj - j)
            w = 1
            while fits(i + w, j):
                w += 1
            hh = 1
            while all(fits(i + k, j + hh) for k in range(w)):
                hh += 1
            for k in range(w):
                for l in range(hh):
                    done.add((i + k, j + l))
            self.quad(pt(i, j, h), mul(ux, P(w)), mul(uy, P(hh)), (ax, ay - hh + 1, w, hh))

        # side walls between columns (normal along ux) and between rows (normal along uy)
        def wall_spec(a, b, inside):
            """Wall between cell a (on the - side) and b (on the + side): (lo, hi, sign, texel)."""
            if a is not None and b is not None:
                if a[2] == b[2]:
                    return None
                owner, sign = (a, 1) if a[2] > b[2] else (b, -1)
                return min(a[2], b[2]), max(a[2], b[2]), sign, owner
            cell, sign = (a, 1) if a is not None else (b, -1)
            if cell is None:
                return None
            if inside:                      # a transparent hole in the face
                lo = -through if through else 0
                return (lo, cell[2], sign, cell) if cell[2] > lo else None
            if cell[2] == 0:                # the face's outline
                return None
            return min(0, cell[2]), max(0, cell[2]), (sign if cell[2] > 0 else -sign), cell

        def mitred(b, j):
            """A pixel standing out at a mitred end, whose wall is the mitre cap below."""
            end = 0 if b == 0 else (1 if b == width else None)
            c = cells.get((0 if b == 0 else width - 1, j))
            return end is not None and ends[end] is not None and c is not None and c[2] > 0

        runs, skinned = [], []
        for b in range(width + 1):
            for j in range(height):
                spec = wall_spec(cells.get((b - 1, j)), cells.get((b, j)), 0 < b < width)
                if spec and not mitred(b, j):
                    (skinned if skin and through and spec[0] == -through else runs).append(("col", b, j) + spec)
        for b in range(height + 1):
            for i in range(width):
                spec = wall_spec(cells.get((i, b - 1)), cells.get((i, b)), 0 < b < height)
                if spec:
                    (skinned if skin and through and spec[0] == -through else runs).append(("row", b, i) + spec)
        # hole linings in a region of their own, a run at a time while the region's rows go on
        skinned.sort(key=lambda r: (r[0], r[1], r[5], r[2]))
        k0 = None
        for idx, (kind, b, k, lo, hi, sign, _) in enumerate(skinned):
            region = skin(kind, b, k)
            if k0 is None:
                k0, first = k, region
            nxt = skinned[idx + 1] if idx + 1 < len(skinned) else None
            rx, ry, rw, rh = REG[region]
            if (nxt is not None and nxt[:2] == (kind, b) and nxt[2] == k + 1 and nxt[3:6] == (lo, hi, sign)
                    and skin(kind, b, k + 1) == first and (k + 1) % rh != 0):
                continue
            v0, v1 = k0 % rh, k % rh + 1
            du = min(rw, int(round(hi - lo)))
            uvs = [uv(rx, ry + rh - v0), uv(rx, ry + rh - v1), uv(rx + du, ry + rh - v1), uv(rx + du, ry + rh - v0)]
            if kind == "col":
                quad = [pt(b, k0, lo), pt(b, k + 1, lo), pt(b, k + 1, hi), pt(b, k0, hi)]
                self.poly(quad, uvs, facing=mul(ux, sign))
            else:
                quad = [pt(k0, b, lo), pt(k + 1, b, lo), pt(k + 1, b, hi), pt(k0, b, hi)]
                self.poly(quad, uvs, facing=mul(uy, sign))
            k0 = None
        merged = []
        for run in runs:
            kind, b, k, lo, hi, sign, (ax, ay, _) = run
            if merged:
                pk, pb, pk0, pk1, plo, phi, psign, (pax, pay), _ = merged[-1]
                step = k - pk1
                cont = (ax == pax and ay == pay - step) if kind == "col" else (ax == pax + step and ay == pay)
                if (kind, b, lo, hi, sign) == (pk, pb, plo, phi, psign) and step == 1 and cont:
                    merged[-1] = (kind, b, pk0, k, lo, hi, sign, (ax, ay), merged[-1][8])
                    continue
            merged.append((kind, b, k, k, lo, hi, sign, (ax, ay), (ax, ay)))
        for kind, b, k0, k1, lo, hi, sign, (ax1, ay1), (ax0, ay0) in merged:
            if kind == "col":
                # stretched across its depth, the texel column runs from row k0 (bottom) to k1
                quad = [pt(b, k0, lo, mitre(b, lo)), pt(b, k1 + 1, lo, mitre(b, lo)),
                        pt(b, k1 + 1, hi, mitre(b, hi)), pt(b, k0, hi, mitre(b, hi))]
                uvs = [uv(ax0, ay0 + 1), uv(ax0, ay1), uv(ax0 + 1, ay1), uv(ax0 + 1, ay0 + 1)]
                self.poly(quad, uvs, facing=mul(ux, sign))
            else:
                quad = [pt(k0, b, lo, mitre(k0, lo) if k0 == 0 else 0), pt(k1 + 1, b, lo, mitre(k1 + 1, lo)),
                        pt(k1 + 1, b, hi, mitre(k1 + 1, hi)), pt(k0, b, hi, mitre(k0, hi) if k0 == 0 else 0)]
                uvs = [uv(ax0, ay0 + 1), uv(ax1 + 1, ay0 + 1), uv(ax1 + 1, ay0), uv(ax0, ay0)]
                self.poly(quad, uvs, facing=mul(uy, sign))

        # mitred ends: fronts standing out at a corner run on to the mitre, closed by a wall in it
        for end, i in ((0, 0), (1, width - 1)):
            if ends[end] is None:
                continue
            b = 0 if end == 0 else width
            spans = []                      # (first row, last row, h, bottom texel), merged upward
            for j in range(height):
                c = cells.get((i, j))
                if c is None or c[2] <= 0:
                    continue
                if spans and spans[-1][1] == j - 1 and spans[-1][2] == c[2] and \
                        spans[-1][3][0] == c[0] and spans[-1][3][1] - (j - spans[-1][0]) == c[1]:
                    spans[-1] = (spans[-1][0], j, c[2], spans[-1][3])
                else:
                    spans.append((j, j, c[2], (c[0], c[1])))
            for j0, j1, h, (ax, ay) in spans:
                ext = mitre(b, h)
                lo_x, hi_x = (ext, 0.0) if end == 0 else (0.0, ext)
                top = ay - (j1 - j0)
                uvs = [uv(ax, ay + 1), uv(ax, top), uv(ax + 1, top), uv(ax + 1, ay + 1)]
                strip = [pt(b, j0, h, lo_x), pt(b, j1 + 1, h, lo_x), pt(b, j1 + 1, h, hi_x), pt(b, j0, h, hi_x)]
                self.poly(strip, uvs, facing=n)
                cap = [pt(b, j0, 0), pt(b, j1 + 1, 0), pt(b, j1 + 1, h, ext), pt(b, j0, h, ext)]
                self.poly(cap, uvs, facing=mul(ux, -1 if end == 0 else 1))

    def box(self, lo, size_px, faces):
        """Axis box from its low corner. faces maps front/back/left/right/top to a region name,
        a (region, phase) pair, or an atlas rect. Front faces -z."""
        sx, sy, sz = size_px
        x0, y0, z0 = lo
        x1, y1, z1 = x0 + P(sx), y0 + P(sy), z0 + P(sz)
        spec = {
            "front": ((x0, y0, z0), X, Y, sx, sy),
            "back": ((x1, y0, z1), NX, Y, sx, sy),
            "left": ((x0, y0, z1), NZ, Y, sz, sy),
            "right": ((x1, y0, z0), Z, Y, sz, sy),
            "top": ((x0, y1, z0), X, Z, sx, sz),
            "bottom": ((x0, y0, z1), X, NZ, sx, sz),
        }
        for key, region in faces.items():
            phase = (0, 0)
            if isinstance(region, tuple) and len(region) == 2:
                region, phase = region
            o, ux, uy, w, h = spec[key]
            self.area(o, ux, uy, w, h, region, phase)

    def write(self, folder):
        lines = ["# Social Lobby scenery, generated by AgentScripts/social_lobby_models.py",
                 "mtllib material.mtl", "o " + self.name]
        vi, ti, ni = {}, {}, {}
        vs, ts, ns, fs = [], [], [], []

        def idx(table, out, key, text):
            if key not in table:
                table[key] = len(out) + 1
                out.append(text)
            return table[key]

        for pts, uvs, n in self.faces:
            nk = tuple(round(c, 5) for c in n)
            nidx = idx(ni, ns, nk, "vn %s %s %s" % (fmt(-nk[0]), fmt(nk[1]), fmt(nk[2])))
            refs = []
            for p, t in zip(pts, uvs):
                pk = tuple(round(c, 5) for c in p)
                tk = tuple(round(c, 7) for c in t)
                a = idx(vi, vs, pk, "v %s %s %s" % (fmt(-pk[0]), fmt(pk[1]), fmt(pk[2])))
                b = idx(ti, ts, tk, "vt %s %s" % (fmt(tk[0]), fmt(tk[1])))
                refs.append("%d/%d/%d" % (a, b, nidx))
            # Mirroring x turns Unity's clockwise fronts into OBJ's counter-clockwise ones, but
            # Unity's importer also reverses the order when it mirrors back, so write them reversed.
            for k in range(1, len(refs) - 1):
                fs.append("f %s %s %s" % (refs[0], refs[k + 1], refs[k]))
        lines += vs + ts + ns + ["usemtl scenery", "s off"] + fs
        write_text(os.path.join(folder, self.name + ".obj"), lines)
        return len(fs)


class Relief:
    """A face laid out pixel by pixel for Model.relief: cells[(i, j)] = (atlas x, atlas y, h), with
    i along the face, j up it from the bottom row and h how many pixels the pixel stands out of
    the face (negative sinks it). Transparent pixels leave holes. Heights come from RELIEF
    unless a call gives its own (a number, or a function of the region's pixel x, y)."""

    def __init__(self):
        self.cells = {}

    def put(self, i0, j0, region, crop=None, flip_u=False, relief=None, keep=None):
        """A region, or a crop (x, y, w, h) inside it, with its bottom-left pixel at (i0, j0).
        keep(x, y) limits which of its pixels are laid."""
        rx, ry, rw, rh = REG[region]
        cx, cy, cw, ch = crop or (0, 0, rw, rh)
        depth = RELIEF.get(region, 0) if relief is None else relief
        for y in range(cy, cy + ch):
            for x in range(cx, cx + cw):
                if (rx + x, ry + y) in tex.PIXELS and (keep is None or keep(x, y)):
                    i = i0 + ((cx + cw - 1 - x) if flip_u else (x - cx))
                    self.cells[(i, j0 + cy + ch - 1 - y)] = (rx + x, ry + y, depth(x, y) if callable(depth) else depth)

    def tile(self, i0, j0, w, h, region, phase=(0, 0), relief=None):
        """A seamless region repeated over w x h pixels, as Model.area lays it."""
        rx, ry, rw, rh = REG[region]
        depth = RELIEF.get(region, 0) if relief is None else relief
        for jj in range(h):
            y = rh - 1 - (phase[1] + jj) % rh
            for ii in range(w):
                x = (phase[0] + ii) % rw
                if (rx + x, ry + y) in tex.PIXELS:
                    self.cells[(i0 + ii, j0 + jj)] = (rx + x, ry + y, depth(x, y) if callable(depth) else depth)


def fmt(x):
    s = ("%.7f" % x).rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def write_text(path, lines):
    data = ("\r\n".join(lines) + "\r\n").encode("utf-8")
    mode = "r+b" if os.path.exists(path) else "wb"
    with open(path, mode) as f:
        f.seek(0)
        f.write(data)
        f.truncate()


MODELS = {}


def model(name):
    m = Model(name)
    MODELS[name] = m
    return m


def hashed(i, j, salt=0):
    return ((i + 101) * 73856093 ^ (j + 211) * 19349663 ^ salt * 83492791) & 0xFFFF


def floor_grid(m, x0, z0, nx, nz, pick, y=0.0, size=32):
    """nx by nz floor tiles of `size` px from (x0, z0); pick(i, j) returns a region or None."""
    for i in range(nx):
        for j in range(nz):
            region = pick(i, j)
            if region:
                m.area((x0 + P(size * i), y, z0 + P(size * j)), X, Z, size, size, region)


def awning(m, x_left, y, z_wall, width_px=32, angle=30.0):
    """Striped awning sloping out from a -z facing wall; scallops hang at the outer edge."""
    out = (0.0, -math.sin(math.radians(angle)), -math.cos(math.radians(angle)))
    o = (x_left, y, z_wall)
    outer = add(o, mul(out, P(16)))
    m.quad(outer, (P(width_px), 0, 0), mul(out, -P(16)), REG["awning_scallop"])
    m.quad(add(outer, (P(width_px), 0, 0)), (-P(width_px), 0, 0), mul(out, -P(16)), REG["awning_scallop"])


# --------------------------------------------------------------------------
# Relief: how many pixels each region's pixels stand out of their face (negative sinks them),
# as functions of the region's own pixel x, y (y down). Cornices, floor bands, pilasters, sills
# and sconces stand out; arches, windows and doors sink in. The shapes come from the drawing
# code in social_lobby_texture.py, so they match the painted pixels.

def _bay(x, y):
    """A 48 px colosseum bay's frame: the floor bands top and bottom stand out 3 px, as a ledge
    round the whole ring, and the half pilasters at each side 2 px, with 3 px capitals and bases."""
    if y <= 3 or y >= 44:
        return 3
    if x <= 4 or x >= 43:
        return 3 if (y <= 7 or y >= 40) else 2
    return 0


ARCH_OPENING = tex.arch_opening(23.5, 24, 14, 43)
ARCH_RING = tex.arch_opening(23.5, 24, 17, 43) - ARCH_OPENING


def _statue():
    """The statue and its pedestal in colosseum_arch_statue, as social_lobby_texture.arcade draws them."""
    cells = {(x, y) for x in range(18, 30) for y in range(40, 44)}
    for y in range(17, 40):
        half = 2 if y < 21 else (1 if y < 22 else (4 if y < 26 else 3 + (y - 26) // 7))
        cells.update((x, y) for x in range(24 - half, 24 + half))
    return cells


STATUE = _statue()


def _arcade(mode):
    """Colosseum arcade bay: the archway sinks 10 px into the wall; a portcullis stands 3 px
    back in it and a statue 5 px; the arch ring stands out 1 px and the keystone 2."""
    def depth(x, y):
        if (x, y) in ARCH_OPENING:
            if mode == "portcullis" and ((11 <= x <= 37 and (x - 11) % 5 < 2) or y in (18, 19, 26, 27, 34, 35)):
                return -3
            if mode == "statue" and (x, y) in STATUE:
                return -5
            return -10
        if 20 <= x <= 27 and 5 <= y <= 11:
            return 2
        return _bay(x, y) or (1 if (x, y) in ARCH_RING else 0)
    return depth


def _upper_tier(x, y):
    """Top tier: a window sunk 4 px in a frame, its sill a ledge, and the bronze shield standing out."""
    if 18 <= x <= 29 and 22 <= y <= 39:
        return -4
    if _bay(x, y):
        return _bay(x, y)
    if 14 <= x <= 33 and y >= 42:
        return 3
    if 16 <= x <= 31 and 20 <= y <= 41:
        return 1
    return 2 if math.hypot(x - 23.5, y - 11.5) <= 6.2 else 0


def _attic(x, y):
    """Crowning cornice 4 px out over 3 px dentils, above a frieze 1 px out."""
    if y <= 2:
        return 4
    if y <= 8:
        return 3 if (x - 2) % 12 <= 5 and y <= 7 else 2
    return 1


GATE_OPENING = tex.arch_opening(47.5, 56, 32, 111)
GATE_RING = tex.arch_opening(47.5, 56, 38, 111) - GATE_OPENING


def _gateway(x, y):
    """Gateway surround: entablature and corner pilasters stand out like the bays' frames."""
    if y <= 15:
        return 3
    if x <= 7 or x >= 88:
        return 3 if (y <= 24 or y >= 103) else 2
    if 42 <= x <= 53 and 14 <= y <= 27:
        return 2
    if (x, y) in GATE_RING or any(math.hypot(x - cx, y - 33.5) <= 5.4 for cx in (17.5, 77.5)):
        return 1
    return 0


def _dentils(x, y):
    if y <= 4:
        return 3
    return 2 if y <= 9 and x % 4 <= 2 else 1


def _dado(x, y):
    """The red plinth band of a street front stands out 1 px."""
    return 1 if y >= 22 else 0


HOUSE_WINDOW = tex.arch_opening(15.5, 10, 5, 17)
HOUSE_WINDOW_FRAME = tex.arch_opening(15.5, 10, 7, 17) - HOUSE_WINDOW


def _house_window(x, y):
    if (x, y) in HOUSE_WINDOW:
        return -4
    if 7 <= x <= 24 and 18 <= y <= 19:
        return 3
    if (x, y) in HOUSE_WINDOW_FRAME or ((3 <= x <= 7 or 24 <= x <= 28) and 7 <= y <= 17):
        return 1
    return _dado(x, y)


def _house_door(x, y):
    if 9 <= x <= 22 and 6 <= y <= 31:
        panel = any(x0 <= x <= x0 + 4 and y0 <= y <= y0 + 9 for x0 in (10, 17) for y0 in (8, 20))
        return -2 if panel else -3
    if 5 <= x <= 26 and 1 <= y <= 4:
        return 2
    if 7 <= x <= 24 and 4 <= y <= 31:
        return 1
    return _dado(x, y)


def _shop_counter(x, y):
    if y <= 5:
        return 2
    return -1 if 7 <= y <= 28 and any(x0 + 1 <= x <= x0 + 14 for x0 in (0, 16)) else 0


def _station_window(x, y):
    if 4 <= x <= 27 and 26 <= y <= 27:
        return 3
    if 8 <= x <= 23 and 8 <= y <= 23:
        return -2 if (x in (15, 16) or y in (15, 16)) else -4
    return 1 if 6 <= x <= 25 and 6 <= y <= 25 else 0


def _station_door(x, y):
    if 7 <= x <= 24 and 4 <= y <= 31:
        return -4 if math.hypot(x - 15.5, y - 12.5) <= 3.2 else -3
    return 1 if 5 <= x <= 26 and 2 <= y <= 31 else 0


def _ticket_window(x, y):
    if 1 <= x <= 30 and 1 <= y <= 7:
        return 2
    if 2 <= x <= 29 and 25 <= y <= 27:
        return 4
    if 6 <= x <= 25 and 11 <= y <= 22:
        return -2 if 8 <= x and (x - 8) % 4 < 2 else -4
    return 1 if 4 <= x <= 27 and 9 <= y <= 24 else 0


def _station_gable(x, y):
    if 10 <= x <= 85 and y >= 44:
        return 2
    if math.hypot(x - 47.5, y - 27.5) <= 8.2:
        return 2
    return -2 if any(math.hypot(x - cx, y - 37.5) <= 3.6 for cx in (22.5, 72.5)) else 0


def _bronze_door(x, y):
    if 4 <= x <= 27 and 5 <= y <= 47:
        panel = any(x0 + 1 <= x <= x0 + 10 and y0 <= y <= y0 + 11 for x0 in (4, 16) for y0 in (7, 21, 35))
        return -2 if panel else -3
    return 1


def _pediment(x, y):
    if y >= 28 or 1.5 * (y + 1) - abs(x - 47.5) < 3:
        return 2
    d = math.hypot(x - 47.5, y - 19.5)
    return 1 if (4.4 <= d <= 6.6 or d < 2.2) else 0


def _triglyphs(x, y):
    """Doric frieze: the band along its top stands out 2 px, the triglyphs and the metopes' discs 1."""
    if y <= 2:
        return 2
    if x % 16 <= 5:
        return 1
    return 1 if math.hypot(x % 16 - 10.5, y - 8.5) < 3.3 else 0


def _long_pediment(x, y):
    """The acropolis temple's pediment: cornices stand out 3 px round the tympanum, the sun's
    disc 2 and the corner shields 1. Rays and laurel stay painted."""
    mid = tex.PEDIMENT_W / 2 - 0.5
    if y >= tex.PEDIMENT_CORNICE or tex.pediment_half(y) - abs(x - mid) < tex.PEDIMENT_RAKE:
        return 3
    if math.hypot(x - mid, y - 44.5) < 8.5:
        return 2
    return 1 if any(math.hypot(x - (mid + s * 104), y - 52.5) < 5.6 for s in (-1, 1)) else 0


def _temple_door(x, y):
    """Half the thickness of a temple door leaf: gold rails stand proud and coffers sink round
    their bosses."""
    lx = x % 32
    if 1 <= lx <= 30 and any(y0 <= y <= y0 + 3 for y0 in (2, 24, 46, 68, 90)):
        return 3
    for y0 in (6, 28, 50, 72):
        if 9 <= lx <= 22 and y0 + 4 <= y <= y0 + 13:
            return 2 if math.hypot(lx - 15.5, y - (y0 + 8.5)) < 3.6 else 1
    return 2


AQUEDUCT_OPENING = tex.arch_opening(23.5, 26, 15, 47)
AQUEDUCT_RING = tex.arch_opening(23.5, 26, 19, 47) - AQUEDUCT_OPENING


def _aqueduct(x, y):
    if y <= 3 or (22 <= x <= 25 and 5 <= y <= 10):
        return 2
    return 1 if (x, y) in AQUEDUCT_RING and y < 26 else 0


def _fountain_rim(x, y):
    """The basin's coping stands out 2 px over its panels, on a 1 px base."""
    return 2 if y <= 6 else (1 if y >= 14 else 0)


RELIEF = {
    "colosseum_arch": _arcade("open"), "colosseum_arch_portcullis": _arcade("portcullis"),
    "colosseum_arch_statue": _arcade("statue"), "colosseum_upper_tier": _upper_tier,
    "colosseum_attic": _attic, "gateway_frame": _gateway, "greek_key_frieze": 1, "dentil_cornice": _dentils,
    "stucco_wall_dado": _dado, "house_window": _house_window, "house_door": _house_door,
    "shop_counter": _shop_counter, "station_window": _station_window, "station_door": _station_door,
    "ticket_window": _ticket_window, "docks_sign": 2, "station_gable": _station_gable,
    "bronze_door": _bronze_door, "inscription_plaque": 2, "architrave": 1, "laurel_frieze": 2,
    "temple_pediment": _pediment, "aqueduct_arch": _aqueduct, "fountain_rim": _fountain_rim,
    "triglyph_frieze": _triglyphs, "parthenon_pediment": _long_pediment,
    # fittings hung on walls stand out from them
    "hanging_ivy": 1, "life_ring": 2,
}
# Half the turn at each corner of the colosseum's ten-sided ring.
RING_MITRE = math.tan(math.pi / 10)


def decal(m, o, ux, region, height=None):
    """A wall fitting (sconce, ivy, life ring) standing out of the wall at o in relief."""
    face = Relief()
    face.put(0, 0, region, relief=height)
    m.relief(o, ux, Y, face)


ROOF_THICK = 3


def roof_slab(m, o, along, up, w, n_px, sv, thick=ROOF_THICK, top="roof_tiles", under="dock_planks"):
    """A tiled roof panel with thickness: tiles on top, boards beneath, and the ends of the tiles
    round its eave and verges. o is the lower corner on the eave, along runs the eave for w
    pixels and up runs n_px pixels up the slope, each sv units long, to the ridge. A stall's
    canopy is the same with fabric on both sides.
    The roof's other half mirrors it, and past the ridge's vertical plane the two halves overlap,
    so each verge stops there, where the halves' undersides cross: verges of both halves in one
    plane would flicker through each other."""
    m.area(o, along, up, w, n_px, top, sv=sv)
    nt = cross(up, along)
    down = mul(nt, -P(thick))
    run = mul(along, P(w))
    rx, ry = REG[top][0], REG[top][1]
    m.area(add(o, down, run), mul(along, -1), up, w, n_px, under, sv=sv)
    m.area(add(o, down), along, nt, w, thick, (rx, ry + 8 - thick, 32, thick))
    verge = (rx, ry, thick, 32)
    cut = n_px - P(thick) * up[1] / math.hypot(up[0], up[2]) / sv     # pixels up the slope
    whole = int(cut)
    m.area(add(o, down), nt, up, thick, whole, verge, sv=sv)
    m.area(add(o, run), mul(nt, -1), up, thick, whole, verge, sv=sv)
    # the rest of each verge, from its last whole pixel up to the ridge, its corner under the
    # ridge at the crossing; the texture keeps to whole pixels, a little squeezed there
    span = n_px - whole
    v0 = min(whole % 32, 32 - span)
    rows = [ry + 32 - v0 - k for k in (0, int(round(cut)) - whole, span)]
    at, cross_at, ridge = mul(up, whole * sv), mul(up, cut * sv), mul(up, n_px * sv)
    m.poly([add(o, down, at), add(o, at), add(o, ridge), add(o, down, cross_at)],
           [uv(rx, rows[0]), uv(rx + thick, rows[0]), uv(rx + thick, rows[2]), uv(rx, rows[1])],
           facing=mul(along, -1))
    m.poly([add(o, run, down, at), add(o, run, at), add(o, run, ridge), add(o, run, down, cross_at)],
           [uv(rx + thick, rows[0]), uv(rx, rows[0]), uv(rx, rows[2]), uv(rx + thick, rows[1])],
           facing=along)


# --------------------------------------------------------------------------
# Round and solid shapes. Round things are n-sided prisms (decagons by default), like the
# octagonal barrel and twelve-sided sewer entrance in Loomville; every ring of a shape shares
# its corner angles with the next, and caps join them, so the faces meet with no gaps. Flat
# props (signs, anchors, statues) are their sprite with real thickness, as Loomville's anchor
# and signpost are.

SIDES = 10


def ring(cx, cz, r, k, sides=SIDES):
    """Corner k of a regular polygon of circumradius r about (cx, cz). Face k, from corner k to
    k + 1, is centred on -z + k turns, so face 0 looks down the road like the colosseum's."""
    a = math.radians(-90 - 180.0 / sides + 360.0 * k / sides)
    return cx + r * math.cos(a), cz + r * math.sin(a)


def face_radius(face_px, sides=SIDES):
    """Circumradius whose faces are face_px pixels wide, so drums keep whole-pixel texels."""
    return P(face_px) / (2 * math.sin(math.pi / sides))


def drum(m, c, y0, h_px, face_px, rect, sides=SIDES):
    """Side faces of a prism h_px tall with faces face_px wide, each showing rect."""
    r = face_radius(face_px, sides)
    for k in range(sides):
        ax, az = ring(c[0], c[1], r, k, sides)
        bx, bz = ring(c[0], c[1], r, k + 1, sides)
        m.area((ax, y0, az), norm((bx - ax, 0.0, bz - az)), Y, face_px, h_px, rect)


def annulus(m, c, y, r_out, r_in, texel, up, sides=SIDES):
    """Flat ring between two prisms at height y (a disc when r_in is 0), facing up or down,
    each sector showing one texel."""
    tx, ty = texel
    for k in range(sides):
        o1, o2 = ring(c[0], c[1], r_out, k, sides), ring(c[0], c[1], r_out, k + 1, sides)
        pts = [(o1[0], y, o1[1]), (o2[0], y, o2[1])]
        uvs = [uv(tx, ty + 1), uv(tx + 1, ty + 1)]
        if r_in > 0:
            i1, i2 = ring(c[0], c[1], r_in, k, sides), ring(c[0], c[1], r_in, k + 1, sides)
            pts += [(i2[0], y, i2[1]), (i1[0], y, i1[1])]
            uvs += [uv(tx + 1, ty), uv(tx, ty)]
        else:
            pts.append((c[0], y, c[1]))
            uvs.append(uv(tx, ty))
        m.poly(pts, uvs, facing=Y if up else NY)


# Face widths in pixels of a column's plinth, torus, shaft, echinus and abacus. The street's
# columns are 16 px through the shaft; the acropolis temple's are 23 px, for its height.
COLUMN_FACES = (7, 6, 5, 6, 7)
DORIC_FACES = (10, 9, 7, 9, 10)


def round_column(m, cx, cz, base_y, total_px, faces=COLUMN_FACES):
    """A decagonal column total_px tall: plinth, torus, fluted shaft, echinus and abacus, each a
    drum, with rings between them so it reads as one turned stone."""
    rb, rc, rs = REG["column_base"], REG["column_capital"], REG["column_shaft"]
    pw, tw, sw, ew, aw = faces
    profile = [(4, pw, (rb[0] + 4, rb[1] + 12, pw, 4)),          # plinth: the base's broad bottom mouldings
               (3, tw, (rb[0] + 9, rb[1] + 9, tw, 3)),           # torus
               (total_px - 13, sw, (rs[0] + 1, rs[1], sw, 32)),  # shaft: a flute to a pixel
               (3, ew, (rb[0] + 9, rb[1] + 4, ew, 3)),           # echinus
               (3, aw, (rc[0] + 4, rc[1], aw, 3))]               # abacus
    y = base_y
    below = None
    for h, fw, rect in profile:
        drum(m, (cx, cz), y, h, fw, rect)
        r = face_radius(fw)
        if below is not None and below[0] != r:
            wider = below if below[0] > r else (r, rect)
            annulus(m, (cx, cz), y, max(below[0], r), min(below[0], r), (wider[1][0], wider[1][1]), up=below[0] > r)
        below = (r, rect)
        y += P(h)
    annulus(m, (cx, cz), y, below[0], 0, (below[1][0], below[1][1]), up=True)


def turned(m, region, o=(0.0, 0.0, 0.0), sides=SIDES, keep=None, top_texel=None, hollow=0):
    """A prop turned from its sprite: each run of rows with the same outline becomes a prism
    as wide as the sprite there, and each face shows the sprite's pixel column it would show
    from the front, so the prop looks like its sprite from every side. keep(x, y) limits which
    pixels count; top_texel overrides the texel of the top cap (an empty bowl's dark inside).
    hollow, in pixels, opens the top into a mouth that deep: a one-pixel lip, inner walls and a
    floor in the top_texel, so the inside is solid when seen from close by or from above."""
    rx, ry, rw, rh = REG[region]
    centre = rw / 2.0
    spans = {}
    for y in range(rh):
        xs = [x for x in range(rw) if (rx + x, ry + y) in tex.PIXELS and (keep is None or keep(x, y))]
        if xs:
            spans[y] = (min(xs), max(xs))
    bands = []                                   # (top row, bottom row, span), bottom band first
    for y in sorted(spans, reverse=True):
        if bands and bands[-1][0] == y + 1 and bands[-1][2] == spans[y]:
            bands[-1] = (y, bands[-1][1], spans[y])
        else:
            bands.append((y, y, spans[y]))
    cx, cz = o[0], o[2]

    def radius(span):
        return P(max(centre - span[0], span[1] + 1 - centre))

    def column(span, k):
        """The sprite column a face looks at: its centre's offset seen from the front."""
        a = math.radians(-90 + 360.0 * k / sides)
        x = centre + max(centre - span[0], span[1] + 1 - centre) * math.cos(a) * math.cos(math.pi / sides)
        return rx + min(span[1], max(span[0], int(math.floor(x))))

    previous = None
    for top, bottom, span in bands:
        r = radius(span)
        y0, y1 = o[1] + P(rh - 1 - bottom), o[1] + P(rh - top)
        for k in range(sides):
            ax, az = ring(cx, cz, r, k, sides)
            bx, bz = ring(cx, cz, r, k + 1, sides)
            tx = column(span, k)
            m.poly([(ax, y0, az), (ax, y1, az), (bx, y1, bz), (bx, y0, bz)],
                   [uv(tx, ry + bottom + 1), uv(tx, ry + top), uv(tx + 1, ry + top), uv(tx + 1, ry + bottom + 1)],
                   facing=outward(norm((bx - ax, 0.0, bz - az))))
        # where this band meets the one below (or the ground, or a gap), a ring or disc joins them
        if previous is None or previous[0] != bottom + 1:
            if previous is not None:
                pr = radius(previous[1])
                annulus(m, (cx, cz), o[1] + P(rh - previous[0]), pr, 0,
                        (rx + int(centre), ry + previous[0]), up=True)
            annulus(m, (cx, cz), y0, r, 0, (rx + int(centre), ry + bottom), up=False)
        else:
            pr = radius(previous[1])
            if pr != r:
                texel = (rx + int(centre), ry + (previous[0] if pr > r else bottom))
                annulus(m, (cx, cz), y0, max(pr, r), min(pr, r), texel, up=pr > r)
        previous = (top, span)
    y_top, r_top = o[1] + P(rh - previous[0]), radius(previous[1])
    inside = top_texel or (rx + int(centre), ry + previous[0])
    if hollow and r_top > P(1.5):
        r_in = r_top - PX
        annulus(m, (cx, cz), y_top, r_top, r_in, (rx + int(centre), ry + previous[0]), up=True)
        floor_y = y_top - P(hollow)
        for k in range(sides):                       # the mouth's inner wall, facing in
            ax, az = ring(cx, cz, r_in, k, sides)
            bx, bz = ring(cx, cz, r_in, k + 1, sides)
            m.poly([(ax, floor_y, az), (ax, y_top, az), (bx, y_top, bz), (bx, floor_y, bz)],
                   [uv(inside[0], inside[1] + 1), uv(inside[0], inside[1]), uv(inside[0] + 1, inside[1]),
                    uv(inside[0] + 1, inside[1] + 1)], facing=mul(outward(norm((bx - ax, 0.0, bz - az))), -1))
        annulus(m, (cx, cz), floor_y, r_in, 0, inside, up=True)
    else:
        annulus(m, (cx, cz), y_top, r_top, 0, inside, up=True)


def central_run(region):
    """keep() for turned and solid: in each row, only the run of pixels at (or nearest) the
    sprite's middle, which leaves out handles and other bits standing apart from the body."""
    rx, ry, rw, rh = REG[region]
    mid = (rw - 1) / 2.0
    runs = {}
    for y in range(rh):
        row = []
        for x in range(rw):
            if (rx + x, ry + y) in tex.PIXELS:
                if row and row[-1][1] == x - 1:
                    row[-1][1] = x
                else:
                    row.append([x, x])
        if row:
            runs[y] = min(row, key=lambda r: 0 if r[0] <= mid <= r[1] else min(abs(r[0] - mid), abs(r[1] - mid)))
    return lambda x, y: y in runs and runs[y][0] <= x <= runs[y][1]


def squared(m, region, o=(0.0, 0.0, 0.0), top=None):
    """A square block turned from its sprite (a plinth): each run of rows with the same outline
    is a box as wide as the sprite there, its four faces showing those rows, so a cap and base
    stand out from a narrower body and no face carries the transparent margin beside it. Ledges
    take the edge texel of the wider band; top names a region tiled over the top instead."""
    rx, ry, rw, rh = REG[region]
    spans = {}
    for y in range(rh):
        xs = [x for x in range(rw) if (rx + x, ry + y) in tex.PIXELS]
        if xs:
            spans[y] = (min(xs), max(xs))
    bands = []                                       # (top row, bottom row, span), bottom first
    for y in sorted(spans, reverse=True):
        if bands and bands[-1][0] == y + 1 and bands[-1][2] == spans[y]:
            bands[-1] = (y, bands[-1][1], spans[y])
        else:
            bands.append((y, y, spans[y]))

    def cap(y, w, texel_xy, up):
        """A w px square at height y, facing up or down, in one stretched texel."""
        h = P(w) / 2
        tx, ty = texel_xy
        lo = (o[0] - h, y, o[2] - h)
        if up:
            m.quad(lo, (P(w), 0.0, 0.0), (0.0, 0.0, P(w)), (tx, ty, 1, 1))
        else:
            m.quad((o[0] - h, y, o[2] + h), (P(w), 0.0, 0.0), (0.0, 0.0, -P(w)), (tx, ty, 1, 1))

    below = None
    for i, (row_top, row_bottom, (a, b)) in enumerate(bands):
        w = b + 1 - a
        y0 = o[1] + P(rh - 1 - row_bottom)
        y1 = o[1] + P(rh - row_top)
        rect = (rx + a, ry + row_top, w, row_bottom + 1 - row_top)
        m.box((o[0] - P(w) / 2, y0, o[2] - P(w) / 2), (w, row_bottom + 1 - row_top, w),
              {f: rect for f in ("front", "back", "left", "right")})
        if below is None:
            cap(y0, w, (rx + a, ry + row_bottom), up=False)
        elif below[0] > w:
            cap(y0, below[0], below[1], up=True)     # the wider band's ledge shows above it
        else:
            cap(y0, w, (rx + a, ry + row_bottom), up=False)
        below = (w, (rx + a, ry + row_top))
        if i == len(bands) - 1:
            if top:
                m.area((o[0] - P(w) / 2, y1, o[2] - P(w) / 2), X, Z, w, w, top)
            else:
                cap(y1, w, (rx + a, ry + row_top), up=True)


# The broken column: a base and torus like the street columns', a fluted shaft at the same width,
# and a jagged top whose corners stand at different heights (pixels above the shaft's foot).
STUMP_FACES = (6, 5, 4)
STUMP_CORNERS = (16, 13, 15, 12, 13, 17, 15, 13, 16, 14)
STUMP_CENTRE = 14


def broken_column(m):
    """A fallen column's stump: a drum each for the base and torus, a shaft whose faces show the
    street columns' flutes to the pixel, and a broken top sloping between uneven corners. It is
    closed all round."""
    rx, ry = REG["column_stump"][0], REG["column_stump"][1]
    rs = REG["column_shaft"]
    base_w, torus_w, shaft_w = STUMP_FACES
    drum(m, (0.0, 0.0), 0.0, 3, base_w, (rx + 5, ry + 29, base_w, 3))
    annulus(m, (0.0, 0.0), 0.0, face_radius(base_w), 0, (rx + 6, ry + 31), up=False)
    annulus(m, (0.0, 0.0), P(3), face_radius(base_w), face_radius(torus_w), (rx + 6, ry + 29), up=True)
    drum(m, (0.0, 0.0), P(3), 2, torus_w, (rx + 5, ry + 27, torus_w, 2))
    y0 = P(5)
    annulus(m, (0.0, 0.0), y0, face_radius(torus_w), face_radius(shaft_w), (rx + 6, ry + 27), up=True)
    r = face_radius(shaft_w)
    top = texel("column_stump", tex.MARBLE[0])
    for k in range(SIDES):
        ax, az = ring(0.0, 0.0, r, k)
        bx, bz = ring(0.0, 0.0, r, k + 1)
        ha, hb = STUMP_CORNERS[k], STUMP_CORNERS[(k + 1) % SIDES]
        u = rs[0] + (k * shaft_w) % (rs[2] - shaft_w)
        foot = rs[1] + rs[3]
        m.poly([(ax, y0, az), (ax, y0 + P(ha), az), (bx, y0 + P(hb), bz), (bx, y0, bz)],
               [uv(u, foot), uv(u, foot - ha), uv(u + shaft_w, foot - hb), uv(u + shaft_w, foot)],
               facing=outward(norm((bx - ax, 0.0, bz - az))))
        m.poly([(0.0, y0 + P(STUMP_CENTRE), 0.0), (ax, y0 + P(ha), az), (bx, y0 + P(hb), bz)],
               [uv(top[0], top[1]), uv(top[0], top[1] + 1), uv(top[0] + 1, top[1] + 1)], facing=Y)


def amphora(m, o=(0.0, 0.0, 0.0)):
    """The amphora: its body turned round with an open mouth, and its two handles as the sprite's
    own pixels with thickness either side of it, so no face looks through the gap between them."""
    body = central_run("amphora")
    turned(m, "amphora", o, keep=body, top_texel=texel("amphora", "45293f"), hollow=3)
    rw = REG["amphora"][2]
    solid(m, (o[0] - P(rw) / 2, o[1], o[2]), X, Y, "amphora", depth=1, keep=lambda x, y: not body(x, y))


def rounded(region, crop=None, cap=5):
    """Thickness for solid(): how far each opaque pixel is from the outline (1 at the edge),
    capped, so a figure is thick through the body and thin at the arms and edges."""
    rx, ry, rw, rh = REG[region]
    cx, cy, cw, ch = crop or (0, 0, rw, rh)
    opaque = {(x, y) for x in range(cx, cx + cw) for y in range(cy, cy + ch) if (rx + x, ry + y) in tex.PIXELS}
    dist, frontier = {}, []
    for (x, y) in opaque:
        if any(n not in opaque for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))):
            dist[(x, y)] = 1
            frontier.append((x, y))
    while frontier:
        nxt = []
        for (x, y) in frontier:
            for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if n in opaque and n not in dist:
                    dist[n] = dist[(x, y)] + 1
                    nxt.append(n)
        frontier = nxt
    return lambda x, y: min(cap, dist.get((x, y), 1))


def solid(m, o, ux, uy, region, crop=None, depth=1, keep=None):
    """A sprite with thickness, centred on the plane through o: each pixel stands depth pixels out
    of each side (a number, or a function of the pixel x, y). Its outline and the steps between
    thicknesses are walled, so it is closed all round. keep(x, y) limits which pixels count."""
    cw = (crop or REG[region])[2]
    front, back = Relief(), Relief()
    front.put(0, 0, region, crop, relief=depth, keep=keep)
    back.put(0, 0, region, crop, flip_u=True, relief=depth, keep=keep)
    m.relief(o, ux, uy, front)
    m.relief(add(o, mul(ux, P(cw))), mul(ux, -1), uy, back)


def texel(region, colour):
    """An atlas pixel of that colour inside a region (its first pixel if none), for caps and ledges."""
    rx, ry, rw, rh = REG[region]
    return next(((x, y) for y in range(ry, ry + rh) for x in range(rx, rx + rw)
                 if tex.PIXELS.get((x, y)) == colour), (rx, ry))


def build_sconce():
    """A wall sconce on its own, so it can be moved: the origin is the middle of its wall plate,
    the wall behind it at +z. A small round cup, turned from the sprite's profile, stands on a
    stem at the end of a thin arm."""
    m = model("Lobby_Sconce")
    rx, ry = REG["torch_sconce"][0], REG["torch_sconce"][1]
    base = -P(5)                                        # the arm, sprite row 11, is at the origin
    turned(m, "torch_sconce", (0.0, base, -P(7)), keep=lambda x, y: x <= 10 and (y <= 10 or x <= 8),
           top_texel=(rx + 6, ry + 8))
    arm, dot = (rx + 9, ry + 11, 5, 1), (rx + 9, ry + 11, 1, 1)
    m.box((-P(0.5), base + P(4), -P(6)), (1, 1, 5), {"left": arm, "right": arm, "top": dot, "bottom": dot})
    plate, rivet = (rx + 14, ry + 8, 1, 6), (rx + 14, ry + 8, 1, 1)
    m.box((-P(1.5), base + P(2), -P(1)), (3, 6, 1), {"front": plate, "left": plate, "right": plate,
                                                    "top": rivet, "bottom": rivet})


# The cypress: a short trunk and a tall column of foliage that only narrows near its tip, as
# (height, face width) in pixels of each ten-sided drum from the ground up. 114 px (36 units)
# tall and 19 px through. No drum is taller than the leaf tile.
CYPRESS_TRUNK = (6, 2)
CYPRESS_BANDS = ((4, 3), (8, 5), (22, 6), (22, 6), (20, 5), (14, 4), (8, 3), (6, 2), (4, 1))


def build_cypress():
    """A cypress in the round, like Loomville's tiered trees: drums of foliage stepping in to a
    point, with ledges between them so it is closed. Each face shows whole pixels of the leaf tile."""
    m = model("Lobby_Cypress")
    bark = REG["cypress_bark"]
    # ledges take the leaf mass's own tone on top, so the drums read as one tree, and its
    # shadow tone underneath
    body, shade = texel("cypress_foliage", tex.CYPRESS[2]), texel("cypress_foliage", tex.CYPRESS[3])
    h, fw = CYPRESS_TRUNK
    drum(m, (0.0, 0.0), 0.0, h, fw, (bark[0], bark[1], fw, 16))
    annulus(m, (0.0, 0.0), 0.0, face_radius(fw), 0, (bark[0], bark[1]), up=False)
    y, below = P(h), face_radius(fw)
    for i, (h, fw) in enumerate(CYPRESS_BANDS):
        r = face_radius(fw)
        if below != r:
            annulus(m, (0.0, 0.0), y, max(below, r), min(below, r), body if below > r else shade, up=below > r)
        for k in range(SIDES):
            ax, az = ring(0.0, 0.0, r, k)
            bx, bz = ring(0.0, 0.0, r, k + 1)
            # a different patch of the tile on every face, kept inside it so each face is one quad
            phase = ((k * 13 + i * 5) % (33 - fw), (i * 9 + k * 4) % (33 - h))
            m.area((ax, y, az), norm((bx - ax, 0.0, bz - az)), Y, fw, h, "cypress_foliage", phase)
        y, below = y + P(h), r
    annulus(m, (0.0, 0.0), y, below, 0, body, up=True)


# Rows of olive_tree that are the leaf billboard (0 to this row); the 3D trunk is the rows below.
# The trunk thins to OLIVE_TRUNK_TIP pixels across where the leaves sit on it.
OLIVE_LEAF_ROWS = 31
OLIVE_TRUNK_TIP = 3


def trunk_spans(region, top):
    """The trunk's own pixels in each row of a tree sprite, from its lowest row up to top: the
    run that carries on from the row below, so branches and leaves beside it are left out."""
    rx, ry, rw, rh = REG[region]
    spans, prev = {}, None
    for y in range(rh - 1, top - 1, -1):
        runs = []
        for x in range(rw):
            if (rx + x, ry + y) in tex.PIXELS:
                if runs and runs[-1][1] == x - 1:
                    runs[-1][1] = x
                else:
                    runs.append([x, x])
        if not runs:
            if prev is None:
                continue                              # empty rows under the trunk
            break
        if prev is None:
            run = max(runs, key=lambda r: r[1] - r[0])
        else:
            mid = (prev[0] + prev[1]) / 2.0
            run = min(runs, key=lambda r: abs((r[0] + r[1]) / 2.0 - mid))
            run = [max(run[0], prev[0] - 1), min(run[1], prev[1] + 1)]
        spans[y] = prev = (run[0], run[1])
    return spans


def turned_rows(m, region, spans, sides=8, shape=None):
    """A leaning turned shape: each run of rows with the same span is a prism centred on it,
    its faces showing the sprite columns they would show from the front. The lowest row stands
    on y 0 and x 0 is the sprite's middle. Every prism is capped, so the shape stays closed
    where its centre shifts. shape(row, a, b) can give a row's own (centre, half width) in
    pixels instead of its span's, to taper or straighten it. Returns the lowest row."""
    rx, ry, rw, rh = REG[region]
    foot = max(spans)

    def form(y):
        a, b = spans[y]
        return shape(y, a, b) if shape else ((a + b + 1) / 2.0, (b + 1 - a) / 2.0)
    bands = []                                          # (top row, bottom row, span), bottom first
    for y in sorted(spans, reverse=True):
        if bands and bands[-1][0] == y + 1 and bands[-1][2] == spans[y] and form(y) == form(y + 1):
            bands[-1] = (y, bands[-1][1], spans[y])
        else:
            bands.append((y, y, spans[y]))
    for top, bottom, (a, b) in bands:
        centre, half = form(bottom)
        cx, r = P(centre - rw / 2.0), P(half)
        y0, y1 = P(foot - bottom), P(foot + 1 - top)
        for k in range(sides):
            ax, az = ring(cx, 0.0, r, k, sides)
            bx, bz = ring(cx, 0.0, r, k + 1, sides)
            look = (a + b + 1) / 2.0 + (b + 1 - a) / 2.0 * math.cos(math.radians(-90 + 360.0 * k / sides)) * \
                math.cos(math.pi / sides)
            tx = rx + min(b, max(a, int(math.floor(look))))
            m.poly([(ax, y0, az), (ax, y1, az), (bx, y1, bz), (bx, y0, bz)],
                   [uv(tx, ry + bottom + 1), uv(tx, ry + top), uv(tx + 1, ry + top), uv(tx + 1, ry + bottom + 1)],
                   facing=outward(norm((bx - ax, 0.0, bz - az))))
        mid = rx + (a + b + 1) // 2
        annulus(m, (cx, 0.0), y0, r, 0, (mid, ry + bottom), up=False, sides=sides)
        annulus(m, (cx, 0.0), y1, r, 0, (mid, ry + top), up=True, sides=sides)
    return foot


def build_olive_tree():
    """The olive tree: its twisted trunk in the round, and its leaves as a billboard that sways
    in the cloth wind. The trunk keeps the sprite's twist and colours but thins as it rises, and
    leans so its tip ends on the tree's axis, where the leaves (the top of the sprite, centred on
    that axis) pivot as they turn to the camera: from any camera angle they sit on the trunk.
    Returns the pivot's height."""
    spans = trunk_spans("olive_tree", OLIVE_LEAF_ROWS)
    rx, ry, rw, _ = REG["olive_tree"]
    foot, tip = max(spans), min(spans)
    base_half = (spans[foot][1] + 1 - spans[foot][0]) / 2.0
    tip_centre = (spans[tip][0] + spans[tip][1] + 1) / 2.0

    def shape(y, a, b):
        t = (foot - y) / float(max(1, foot - tip))
        half = min((b + 1 - a) / 2.0, base_half + (OLIVE_TRUNK_TIP / 2.0 - base_half) * t)
        return (a + b + 1) / 2.0 + (rw / 2.0 - tip_centre) * t, half
    foot = turned_rows(model("Lobby_OliveTrunk"), "olive_tree", spans, shape=shape)
    leaves = model("Lobby_OliveLeaves")
    rect = (rx, ry, rw, OLIVE_LEAF_ROWS)
    leaves.cloth_rows((-P(rw) / 2, 0.0, 0.0), X, Y, rect)
    leaves.cloth_rows((P(rw) / 2, 0.0, 0.01), NX, Y, rect, flip_u=True)
    return P(foot + 1 - OLIVE_LEAF_ROWS)


# --------------------------------------------------------------------------
# Harbour and docks


def beam(m, a, b, size, region, up=Y):
    """A square-sectioned timber from a to b (its centre line), size = (across, deep) in pixels.
    Its sides tile region with v along the beam, stretched by under a pixel so the beam's length
    is a whole number of texels; its ends show the region's top-left pixels."""
    d = sub(b, a)
    length = math.sqrt(dot(d, d))
    d = norm(d)
    e1 = cross(up, d)
    if dot(e1, e1) < 1e-6:
        e1 = cross(X, d)
    e1 = norm(e1)
    e2 = cross(d, e1)
    n_px = max(1, int(round(length / PX)))
    sv = length / n_px
    rx, ry = (region if isinstance(region, tuple) else REG[region])[:2]
    for n, half_n, wide in ((e1, size[0], size[1]), (mul(e1, -1), size[0], size[1]),
                            (e2, size[1], size[0]), (mul(e2, -1), size[1], size[0])):
        ux = cross(n, d)
        o = add(a, mul(n, P(half_n) / 2), mul(ux, -P(wide) / 2))
        m.area(o, ux, d, wide, n_px, region, sv=sv)
    for at, facing in ((a, mul(d, -1)), (b, d)):
        c = [add(at, mul(e1, s1 * P(size[0]) / 2), mul(e2, s2 * P(size[1]) / 2))
             for s1, s2 in ((-1, -1), (-1, 1), (1, 1), (1, -1))]
        m.poly(c, [uv(rx, ry + 1), uv(rx, ry), uv(rx + 1, ry), uv(rx + 1, ry + 1)], facing=facing)


def hull(m, stations, band, floor, inner, deck_drop, band_for=None, rail_texel=None):
    """A boat's hull from stations (x, half beam, sheer height) in pixels, 8 px apart, bow at +x,
    centred on z 0 with y 0 at the waterline. Each side is band (rail at the top, keel at the
    bottom), as tall as the band everywhere so its texels stay square; inside, a bulwark of
    inner rises deck_drop px above a floor of floor. The bottom, rail caps and end walls close it.
    band_for(x) can pick another band region for the pair of stations starting at x."""
    bx, by, bw, bh = REG[band]
    ix, iy, iw, ih = REG[inner]
    fx, fy, fw, fh = REG[floor]
    rail = rail_texel or (bx, by)
    keel = REG[band][1] + bh - 1
    x0 = stations[0][0]

    def pts(s, z_sign):
        x, w, top = s
        return {"keel": (P(x), P(top - bh), z_sign * P(w)), "rail": (P(x), P(top), z_sign * P(w)),
                "in_rail": (P(x), P(top), z_sign * P(max(0.0, w - 1))),
                "deck": (P(x), P(top - deck_drop), z_sign * P(max(0.0, w - 1))),
                "mid": (P(x), P(top - deck_drop), 0.0)}

    for s, t in zip(stations, stations[1:]):
        region = band_for(s[0]) if band_for else band
        rx, ry = REG[region][0], REG[region][1]
        u = rx + (s[0] - x0) % bw
        du = t[0] - s[0]
        iu = ix + (s[0] - x0) % iw
        fu = fx + (s[0] - x0) % fw
        for z_sign in (-1, 1):
            a, b = pts(s, z_sign), pts(t, z_sign)
            side = (0.0, 0.0, float(z_sign))
            m.poly([a["keel"], a["rail"], b["rail"], b["keel"]],
                   [uv(u, ry + bh), uv(u, ry), uv(u + du, ry), uv(u + du, ry + bh)], facing=side)
            m.poly([a["deck"], a["in_rail"], b["in_rail"], b["deck"]],
                   [uv(iu, iy + ih), uv(iu, iy + ih - deck_drop), uv(iu + du, iy + ih - deck_drop), uv(iu + du, iy + ih)],
                   facing=mul(side, -1))
            m.poly([a["rail"], a["in_rail"], b["in_rail"], b["rail"]],
                   [uv(rail[0], rail[1] + 1), uv(rail[0], rail[1]), uv(rail[0] + 1, rail[1]), uv(rail[0] + 1, rail[1] + 1)],
                   facing=Y)
            across = max(1, int(math.ceil(max(s[1], t[1]) - 1)))
            m.poly([a["mid"], a["deck"], b["deck"], b["mid"]],
                   [uv(fu, fy + across), uv(fu, fy), uv(fu + du, fy), uv(fu + du, fy + across)], facing=Y)
        a, b = pts(s, -1), pts(t, -1)
        a2, b2 = pts(s, 1), pts(t, 1)
        m.poly([a["keel"], b["keel"], b2["keel"], a2["keel"]],
               [uv(bx, keel + 1), uv(bx, keel), uv(bx + 1, keel), uv(bx + 1, keel + 1)], facing=NY)
    # end walls: the U of the hull's section, in triangles so it shares every edge
    for s, facing in ((stations[0], NX), (stations[-1], X)):
        if s[1] <= 0:
            continue
        l, r = pts(s, -1), pts(s, 1)
        u_shape = [l["keel"], l["rail"], l["in_rail"], l["deck"], r["deck"], r["in_rail"], r["rail"], r["keel"]]
        tx, ty = bx, keel
        for i, j, k in ((0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 7), (7, 4, 5), (7, 5, 6)):
            m.poly([u_shape[i], u_shape[j], u_shape[k]], [uv(tx, ty + 1), uv(tx, ty), uv(tx + 1, ty)], facing=facing)


# Rope: the old crane sprite's rope, a pixel wide and seamless every three rows. Iron: the middle of
# the pulley's face, for the crane's bands, turntable and counterweight.
ROPE = (REG["harbor_crane"][0] + 41, REG["harbor_crane"][1] + 7, 1, 18)
IRON = (REG["crane_sheave"][0] + 6, REG["crane_sheave"][1] + 6, 4, 4)


# The crane: a fixed base braced to a pedestal, and on it a slewing mast and jib that turn as one.
# The winch and the jib's pulley turn on their own axles, and the hoist rope (pivot at its top, so
# scaling it in y pays it out) carries the load. Pixels, in the slew's own space unless noted.
CRANE_PEDESTAL = 16                     # height of the slew's turntable over the ground (base space)
CRANE_WINCH = (6, 18)                   # winch axle, on the mast's jib side
CRANE_SHEAVE = (46, 45)                 # jib pulley axle
CRANE_SHEAVE_R = 4.5
CRANE_ROPE = 36                         # hoist rope from the pulley down to the hook


def build_crane():
    """The harbour crane as moving parts (see CRANE_*), each its own model pivoting at its origin."""
    base = model("Lobby_CraneBase")
    base.box((-P(14), 0.0, -P(14)), (28, 4, 28), {f: "dock_planks" for f in ("front", "back", "left", "right", "top")})
    base.box((-P(4), P(4), -P(4)), (8, CRANE_PEDESTAL - 4, 8), {f: "dock_post" for f in ("front", "back", "left", "right", "top")})
    for sx in (-1, 1):
        for sz in (-1, 1):
            beam(base, (sx * P(12), P(4), sz * P(12)), (sx * P(4), P(CRANE_PEDESTAL - 2), sz * P(4)), (3, 3), "dock_post")

    slew = model("Lobby_CraneSlew")
    slew.box((-P(6), 0.0, -P(6)), (12, 2, 12), {f: IRON for f in ("front", "back", "left", "right", "top")})
    slew.box((-P(3), P(2), -P(3)), (6, 48, 6), {f: "dock_post" for f in ("front", "back", "left", "right", "top")})
    for y in (20, 40):
        slew.box((-P(3.5), P(y), -P(3.5)), (7, 2, 7), {f: IRON for f in ("front", "back", "left", "right", "top")})
    beam(slew, (0.0, P(48), 0.0), (P(48), P(50), 0.0), (4, 4), "dock_post")          # jib
    beam(slew, (P(2), P(24), 0.0), (P(26), P(48.5), 0.0), (3, 3), "dock_post")       # strut
    beam(slew, (0.0, P(48), 0.0), (-P(18), P(48), 0.0), (4, 4), "dock_post")         # counter-jib
    slew.box((-P(22), P(38), -P(4)), (8, 8, 8), {f: IRON for f in ("front", "back", "left", "right", "top")})
    sx, sy = CRANE_SHEAVE
    for z in (-P(2.5), P(1.5)):                                                      # the pulley's cheeks
        slew.box((P(sx - 3), P(sy - 3), z), (6, 8, 1), {f: "dock_post" for f in ("front", "back", "left", "right", "top")})
    wx, wy = CRANE_WINCH
    beam(slew, (P(wx), P(wy + 2.5), 0.0), (P(sx), P(sy + CRANE_SHEAVE_R), 0.0), (1, 1), ROPE)  # rope to the jib

    winch = model("Lobby_CraneWinch")
    for z in (-P(4), P(4)):
        solid(winch, (-P(8), -P(8), z), X, Y, "crane_wheel", depth=0.5)
    winch.box((-P(2), -P(2), -P(3.5)), (4, 4, 7), {f: ROPE for f in ("front", "back", "left", "right", "top")})
    beam(winch, (0.0, 0.0, P(4)), (0.0, 0.0, P(6)), (1, 1), IRON)
    beam(winch, (0.0, 0.0, P(6)), (P(3), -P(3), P(6)), (1, 1), IRON)          # crank

    sheave = model("Lobby_CraneSheave")
    solid(sheave, (-P(8), -P(8), 0.0), X, Y, "crane_sheave", depth=1)

    rope = model("Lobby_CraneRope")
    beam(rope, (0.0, 0.0, 0.0), (0.0, -P(CRANE_ROPE), 0.0), (1, 1), ROPE, up=Z)

    load = model("Lobby_CraneLoad")
    solid(load, (-P(8), -P(16), 0.0), X, Y, "crane_hook", depth=0.5)
    for sx_ in (-1, 1):
        beam(load, (0.0, -P(13), 0.0), (sx_ * P(6), -P(20), 0.0), (1, 1), ROPE)
    cr = REG["crate_side"]
    load.box((-P(7), -P(34), -P(7)), (14, 14, 14), {f: (cr[0] + 9, cr[1] + 9, 14, 14)
                                                    for f in ("front", "back", "left", "right", "top")})
    load.area((-P(7), -P(34), P(7)), X, NZ, 14, 14, (cr[0] + 9, cr[1] + 9, 14, 14))


# The ferry: twice the old one's length and beam. Pixels; bow at +x, waterline at y 0.
FERRY_HALF_LENGTH = 96
FERRY_BEAM = 24                          # half beam amidships
FERRY_SHEER = 22                         # rail height over the waterline amidships
FERRY_TAPER = 40                         # where the bow starts to narrow
FERRY_BULWARK = 4


def ferry_station(x):
    t = max(0.0, (x - FERRY_TAPER) / float(FERRY_HALF_LENGTH - FERRY_TAPER))
    w = FERRY_BEAM * math.sqrt(max(0.0, 1.0 - t * t))
    return (x, w, FERRY_SHEER + 6 * t * t)


def build_ferry():
    """The ferry, closed all round: a hull with white topsides, a red stripe and teal plating, a
    square stern, and a bow that narrows to a stem. A cabin with a wheelhouse and funnel stands
    aft, rails run along the bulwarks, and cargo is lashed on the foredeck."""
    m = model("Lobby_Ferry")
    stations = [ferry_station(x) for x in range(-FERRY_HALF_LENGTH, FERRY_HALF_LENGTH + 1, 8)]
    hull(m, stations, "ferry_hull_band", "dock_planks", "ferry_cabin", FERRY_BULWARK)
    deck = P(FERRY_SHEER - FERRY_BULWARK)
    stern = stations[0]
    m.area((-P(FERRY_HALF_LENGTH) - 0.02, P(stern[2] - 32), P(stern[1])), NZ, Y, int(2 * stern[1]), 32, "ferry_hull_band")
    # the transom's name board and rudder
    m.box((-P(FERRY_HALF_LENGTH + 2), -P(10), -P(2)), (2, 18, 4), {f: ("ferry_hull_band", (0, 14))
                                                                    for f in ("front", "back", "left", "right", "top")})
    # cabin and wheelhouse, a deck above, and the funnel
    cabin = {f: "ferry_cabin" for f in ("front", "back", "left", "right")}
    m.box((-P(80), deck, -P(16)), (72, 32, 32), cabin)
    roof_y = deck + P(32)
    m.box((-P(82), roof_y, -P(18)), (76, 2, 36), {f: "dock_planks" for f in ("front", "back", "left", "right", "top")})
    cab = REG["ferry_cabin"]
    m.box((-P(72), roof_y + P(2), -P(12)), (24, 20, 24), {f: (cab[0], cab[1], 32, 20) for f in ("front", "back", "left", "right")})
    hb = REG["ferry_hull_band"]
    m.box((-P(74), roof_y + P(22), -P(14)), (28, 2, 28), {f: (hb[0], hb[1] + 17, 32, 6)
                                                          for f in ("front", "back", "left", "right", "top")})
    fu = REG["ferry_funnel"]
    drum(m, (-P(32), 0.0), roof_y + P(2), 32, 4, (fu[0], fu[1], 4, 32))
    annulus(m, (-P(32), 0.0), roof_y + P(34), face_radius(4), 0, (fu[0] + 2, fu[1] + 1), up=True)
    for z, ux in ((-P(16) - 0.02, X), (P(16) + 0.02, NX)):                          # life rings on the cabin
        for x in (-P(70), -P(30)):
            solid(m, (x if ux == X else x + P(16), deck + P(12), z), ux, Y, "life_ring", depth=0.5)
    # rails along the bulwarks aft of the bow, and across the stern
    length = FERRY_TAPER + FERRY_HALF_LENGTH
    rail(m, (-P(FERRY_HALF_LENGTH), P(FERRY_SHEER), -P(FERRY_BEAM - 0.5)), X, length)
    rail(m, (P(FERRY_TAPER), P(FERRY_SHEER), P(FERRY_BEAM - 0.5)), NX, length)
    rail(m, (-P(FERRY_HALF_LENGTH - 0.5), P(FERRY_SHEER), P(FERRY_BEAM)), NZ, 2 * FERRY_BEAM)
    # cargo on the foredeck: a lashed pile, crates, barrels, sacks and amphorae
    m.box((P(4), deck, -P(16)), (40, 16, 32), {f: "cargo_tarp" for f in ("front", "back", "left", "right", "top")})
    crate = REG["crate_side"]
    for x, z, y in ((48, -14, 0), (48, 2, 0), (48, -6, 16)):
        m.box((P(x), deck + P(y), P(z)), (14, 14, 14), {f: (crate[0] + 9, crate[1] + 9, 14, 14)
                                                        for f in ("front", "back", "left", "right", "top")})
    for z in (-10, 10):
        turned(m, "barrel", (P(70), deck, P(z)))
    solid(m, (P(20) - P(8), deck + P(16), P(4)), X, Y, "sacks", depth=rounded("sacks", cap=3))
    amphora(m, (P(82), P(ferry_station(82)[2] - FERRY_BULWARK), 0.0))


# The galley each player arrives on: 96 px long, its rail sweeping up to a post at either end.
GALLEY_HALF_LENGTH = 48
GALLEY_BEAM = 14
GALLEY_FLOOR = 9                         # the floor inside, under the rail
GALLEY_MAST = (4, 66)                    # mast x, and its height over the floor
GALLEY_YARD = 52                         # the yard's length, across the hull


def rail(m, a, d, length_px):
    """A deck rail along d from a (on the deck edge): a top rail and a middle rail on a stanchion
    every 8 px, each a pixel thick and coloured from `ferry_rail`."""
    rx, ry = REG["ferry_rail"][0], REG["ferry_rail"][1]
    across = cross(Y, d)                             # outboard
    inboard = add(a, mul(across, -P(0.5)))
    for y, row, rows in ((8, 6, 2), (5, 11, 1)):    # top rail (atlas rows 6-7), middle rail (row 11)
        o = add(inboard, (0.0, P(y), 0.0))
        out = add(o, mul(across, PX))
        m.area(out, d, Y, length_px, rows, (rx, ry + row, 32, rows))                          # outboard side
        m.area(add(o, mul(d, P(length_px))), mul(d, -1), Y, length_px, rows, (rx, ry + row, 32, rows))
        m.area(add(out, (0.0, P(rows), 0.0)), d, mul(across, -1), length_px, 1, (rx, ry + 6, 32, 1))  # top
        m.area(o, d, across, length_px, 1, (rx, ry + row, 32, 1))                              # underside
    for k in range(0, length_px + 1, 8):
        base = add(inboard, mul(d, P(min(k, length_px - 1))))
        beam(m, add(base, mul(across, P(0.5)), (0.0, 0.0, 0.0)), add(base, mul(across, P(0.5)), (0.0, P(10), 0.0)),
             (1, 1), (rx, ry + 8, 1, 7))


def galley_station(x):
    t = abs(x) / float(GALLEY_HALF_LENGTH + 2)
    return (x, 2 + (GALLEY_BEAM - 2) * math.sqrt(max(0.0, 1.0 - t * t)), 12 + 8 * (abs(x) / float(GALLEY_HALF_LENGTH)) ** 3)


def build_galley():
    """The sailboat players arrive on: a slender hull in `galley_hull` with a mosaic panel aft,
    a stern post ending in an eagle's head and a prow curling into a gilded horn, benches and
    cargo inside, a steering oar, and a mast and yard carrying the eagle sail (its own model, on
    the cloth shader)."""
    m = model("Lobby_Galley")
    stations = [galley_station(x) for x in range(-GALLEY_HALF_LENGTH, GALLEY_HALF_LENGTH + 1, 8)]
    hull(m, stations, "galley_hull", "dock_planks", "dock_planks", GALLEY_FLOOR,
         band_for=lambda x: "galley_hull_mosaic" if -40 <= x < -8 else "galley_hull")
    end = galley_station(GALLEY_HALF_LENGTH)[2]
    solid(m, (-P(GALLEY_HALF_LENGTH + 10), P(end - 14), 0.0), X, Y, "galley_stern", depth=1.5)
    solid(m, (P(GALLEY_HALF_LENGTH - 6), P(end - 14), 0.0), X, Y, "galley_prow", depth=1.5)
    floor = galley_station(0)[2] - GALLEY_FLOOR
    for x in (-26, 22):                                                              # benches
        w = int(galley_station(x)[1]) - 1
        m.box((P(x), P(floor + 4), -P(w)), (4, 2, 2 * w), {f: "dock_planks" for f in ("front", "back", "left", "right", "top")})
    mx, mh = GALLEY_MAST
    m.box((P(mx - 1.5), P(floor), -P(1.5)), (3, mh, 3), {f: "dock_post" for f in ("front", "back", "left", "right", "top")})
    yard_y = P(floor + mh - 4)
    beam(m, (P(mx + 2.5), yard_y, -P(GALLEY_YARD / 2)), (P(mx + 2.5), yard_y, P(GALLEY_YARD / 2)), (2, 2), "dock_post")
    top = (P(mx), P(floor + mh), 0.0)
    for x in (-GALLEY_HALF_LENGTH + 2, GALLEY_HALF_LENGTH - 2):                      # stays to the posts
        beam(m, top, (P(x), P(end + 6), 0.0), (1, 1), ROPE)
    w = galley_station(-36)[1]
    beam(m, (-P(36), P(galley_station(-36)[2] + 6), P(w + 1)), (-P(54), -P(8), P(w + 4)), (2, 2), "dock_post")
    m.box((-P(58), -P(12), P(w + 3.5)), (6, 10, 1), {f: "dock_post" for f in ("front", "back", "left", "right", "top")})
    m.box((P(30), P(floor), -P(5)), (10, 8, 10), {f: "crate_top" for f in ("front", "back", "left", "right", "top")})
    m.image((-P(16), P(floor) + 0.02, P(2)), X, Z, "rope_coil")

    sail = model("Lobby_GalleySail")
    rx, ry, rw, rh = REG["galley_sail"]
    rect = (rx + 2, ry + 2, 44, 44)
    sail.cloth_rows((-P(22), -P(44), 0.0), X, Y, rect)
    sail.cloth_rows((P(22), -P(44), 0.01), NX, Y, rect, flip_u=True)


def galley_sail_offset():
    """Where the sail hangs in the galley: from the yard, just ahead of the mast."""
    floor = galley_station(0)[2] - GALLEY_FLOOR
    return (P(GALLEY_MAST[0] + 4), P(floor + GALLEY_MAST[1] - 5), 0.0)


# The pier runs out from the dock with two cross-arms, units: x ranges of each arm either side of
# the pier, and the z of each arm's north and south edges. Each arm has a galley berth on either
# side of it, either side of the pier: one per player the hub holds.
PIER = (-10.0, 0.0)
PIER_END = -110.0
ARMS = ((-40.0, -50.0), (-100.0, -110.0))
ARM_X = (-60.0, 50.0)
BERTH_X = (-37.5, 27.5)
BERTH_GAP = 1.25                         # water between an arm and its galley's side


def berths():
    """Each berth: the galley's centre and heading, and where its player starts on the arm, at the
    top of the ladder down to the boat. Nearest the shore first."""
    half_beam = P(GALLEY_BEAM)
    out = []
    for north, south in ARMS:
        for z_edge, side in ((north, 1), (south, -1)):
            for x in BERTH_X:
                boat_z = z_edge + side * (BERTH_GAP + half_beam)
                rot = 180.0 if x < 0 else 0.0                        # bows point away from the pier
                out.append({"boat": (x, boat_z), "rot": rot, "ladder": (x + 3.0, z_edge),
                            "spawn": (x + 3.0, z_edge - side * 2.0), "side": side})
    return out


def build_dock():
    deck = model("Lobby_DockDeck")
    planks = lambda i, j: "dock_planks_worn" if hashed(i, j, 1) % 5 == 0 else "dock_planks"  # noqa: E731
    floor_grid(deck, -50, 0, 8, 3, planks)          # platform x -50..30, z 0..30
    floor_grid(deck, -10, int(PIER_END), 1, int(-PIER_END / 10), planks)   # the pier, x -10..0
    for north, south in ARMS:                       # its arms, either side of it
        floor_grid(deck, int(ARM_X[0]), int(south), int((PIER[0] - ARM_X[0]) / 10), 1, planks)
        floor_grid(deck, int(PIER[1]), int(south), int((ARM_X[1] - PIER[1]) / 10), 1, planks)
    deck.area((-50, 0, 30), X, Z, 256, 16, "dock_planks")   # quay apron the road starts from

    sides = model("Lobby_DockSides")

    def edge(a, b):
        """Fascia under a deck edge from a to b, with recessed braces below it."""
        d = norm(sub(b, a))
        length = int(round(math.dist(a, b) / PX))
        sides.area(add(a, (0, -P(16), 0)), d, Y, length, 16, "dock_fascia")
        sides.area(add(a, mul(outward(d), -P(4)), (0, -P(44), 0)), d, Y, length, 32, "pier_brace")

    edge((-50, 0, 0), (-10, 0, 0))                  # platform front, either side of the pier
    edge((0, 0, 0), (30, 0, 0))
    # round the pier and its arms, keeping the water on each edge's outer side
    (n1, s1), (n2, s2) = ARMS
    west, east = PIER
    outline = [(west, 0), (west, n1), (ARM_X[0], n1), (ARM_X[0], s1), (west, s1), (west, n2), (ARM_X[0], n2),
               (ARM_X[0], s2), (ARM_X[1], s2), (ARM_X[1], n2), (east, n2), (east, s1), (ARM_X[1], s1),
               (ARM_X[1], n1), (east, n1), (east, 0)]
    for (ax, az), (bx, bz) in zip(outline, outline[1:]):
        edge((ax, 0, az), (bx, 0, bz))
    edge((-50, 0, 35), (-50, 0, 0))                 # platform ends
    edge((30, 0, 0), (30, 0, 35))
    for x0, x1 in ((-90, -50), (30, 90)):           # quay wall along the shore
        sides.area((x0, -P(32), 35), X, Y, int(round((x1 - x0) / PX)), 32, "quay_wall")

    posts = model("Lobby_DockPosts")
    spots = [(x, 0.0) for x in (-50, -40, -30, -20, -10, 0, 10, 20, 30)] + \
            [(x, z) for x in PIER for z in range(-10, int(PIER_END) - 1, -10) if not any(s <= z <= n for n, s in ARMS)]
    for north, south in ARMS:
        spots += [(x, z) for z in (north, south) for x in range(int(ARM_X[0]), int(ARM_X[1]) + 1, 10)
                  if not PIER[0] < x < PIER[1]]
    top = REG["dock_post_top"]
    for x, z in spots:
        lo = (x - P(3), -P(32), z - P(3))
        posts.box(lo, (6, 36, 6), {f: ("dock_post", (5, 28)) for f in ("front", "back", "left", "right")})
        posts.area((lo[0], P(4), lo[2]), X, Z, 6, 6, (top[0] + 5, top[1] + 5, 6, 6))
    # a ladder down the arm's side to each berth's galley
    post = {f: "dock_post" for f in ("front", "back", "left", "right", "top")}
    for b in berths():
        lx, lz = b["ladder"]
        face = lz + b["side"] * P(2)
        for x in (lx - P(4), lx + P(3)):
            posts.box((x, WATER + P(4), face - P(1) if b["side"] > 0 else face), (1, int(-WATER / PX) - 2, 1), post)
        for y in range(int(WATER / PX) + 8, -3, 5):
            posts.box((lx - P(3), P(y), face - P(1) if b["side"] > 0 else face), (6, 1, 1), post)


# --------------------------------------------------------------------------
# Ground: road, walkways, grass, plaza


# --------------------------------------------------------------------------
# Ground painting. The lobby's ground is laid in 16 px (5 unit) cells on one world grid. Each
# cell is a ground (lawn, dry grass, barren earth, dirt, stone flags) at a height. Where grounds
# meet, a cell's corners take their pixels from the atlas's edge tiles (social_lobby_texture's
# ground_edges), chosen by the grounds of the four cells round each corner, so the boundary runs
# as a soft wavy line with a rim and a shadow, as on the overworld's paths. Cells on another
# level never blend: a cliff lies between.

GROUND_CELL = 5.0
# The variants of each ground and how often each is laid (out of 100).
GROUND_VARIANTS = {"lawn": (("lawn_a", 72), ("lawn_b", 18), ("lawn_c", 10)),
                   "dry": (("dry_grass", 80), ("dry_grass_b", 20)),
                   "barren": (("barren_ground", 75), ("barren_ground_b", 25)),
                   "dirt": (("dirt_path", 82), ("dirt_path_b", 18)),
                   "stone": (("flag_a", 52), ("flag_b", 26), ("flag_c", 11), ("flag_d", 11)),
                   "mosaic": (("mosaic_floor", 100),)}
# Grounds that blend as another (the fountain's mosaic edges are laid in stone).
GROUND_AS = {"mosaic": "stone"}


def ground_variant(ground, i, j):
    roll = hashed(i, j, 57) % 100
    for region, weight in GROUND_VARIANTS[ground]:
        if roll < weight:
            return region
        roll -= weight
    return GROUND_VARIANTS[ground][0][0]


def paint_ground(target, cells, ground_at):
    """Lays cells {(i, j): (ground, y)} (i, j counting GROUND_CELL units from the world origin)
    into target: a Model, or a function of the ground giving one. ground_at(i, j) gives any
    cell's (ground, y) or None, so edges blend across the areas other calls paint."""
    order = tex.GROUND_ORDER
    s = GROUND_CELL
    plain = {}                                                    # (i, j): (model, region, y), laid in runs below
    for (i, j), (ground, y) in cells.items():
        m = target(ground) if callable(target) else target
        own = GROUND_AS.get(ground, ground)

        def at(ci, cj):
            g = ground_at(ci, cj)
            if g is None or abs(g[1] - y) > 1e-4:
                return own
            return GROUND_AS.get(g[0], g[0])

        quarters = []
        for qx in (0, 1):
            for qy in (0, 1):
                cx, cy = i + qx, j + qy
                four = [at(cx - 1, cy), at(cx, cy), at(cx - 1, cy - 1), at(cx, cy - 1)]
                kinds = sorted(set(four), key=order.index)
                pair = None
                if len(kinds) > 1 and ground == own:
                    lower = kinds[0]
                    for upper in reversed(kinds[1:]):
                        if (lower, upper) in tex.GROUND_PAIRS:
                            pair = (lower, upper)
                            break
                quarters.append((qx, qy, pair, four))
        x0, z0 = s * i, s * j
        if all(q[2] is None for q in quarters):
            plain[(i, j)] = (m, ground_variant(ground, i, j), y)
            continue
        base = REG[ground_variant(ground, i, j)]
        for qx, qy, pair, four in quarters:
            if pair is None:
                rect = (base[0] + 16 * (i % 2) + 8 * qx, base[1] + 16 * (1 - j % 2) + 8 * (1 - qy), 8, 8)
            else:
                lower, upper = pair
                mask = sum(1 << b for b, k in enumerate(four) if order.index(k) > order.index(lower))
                ex, ey = REG["edge_%s_%s" % pair][:2]
                # the cell holds the quarter of the corner's tile on its own side of the corner
                rect = (ex + 16 * mask + (8 if qx == 0 else 0), ey + (0 if qy == 0 else 8), 8, 8)
            m.quad((x0 + s / 2 * qx, y, z0 + s / 2 * qy), mul(X, s / 2), mul(Z, s / 2), rect)
    # plain cells in runs along x of one variant at one height: one quad per 32 px of texture
    for (i, j), (m, region, y) in sorted(plain.items()):
        if plain.get((i - 1, j)) == (m, region, y):
            continue
        n = 1
        while plain.get((i + n, j)) == (m, region, y):
            n += 1
        m.area((s * i, y, s * j), X, Z, 16 * n, 16, region, phase=(16 * (i % 2), 16 * (j % 2)))


def _plaza_ground(x, z):
    """The agora's ground at a cell's middle, or None where it lays none (the fountain, the sand
    inside the colosseum)."""
    px0, pz0, px1, pz1 = PLAZA
    fx0, fz0, fx1, fz1 = FOUNTAIN_RECT
    if fx0 <= x < fx1 and fz0 <= z < fz1:
        return None
    if px0 <= x < px1 and pz0 <= z < pz1 and _in_arena(px0 + 10 * math.floor((x - px0) / 10),
                                                       pz0 + 10 * math.floor((z - pz0) / 10)):
        return None
    if px0 <= x < px1 and pz0 <= z < pz1:
        return "mosaic" if fx0 - 10 <= x < fx1 + 10 and fz0 - 10 <= z < fz1 + 10 else "stone"
    if z >= pz1:                                                  # behind: the old stair foot paved
        return "stone" if abs(x - ROAD_X) < P(ACRO_APRON) else "lawn"
    return "stone" if AGORA_GAPS[0] <= z < AGORA_GAPS[1] else "lawn"   # the verges, paved at the gaps


def _road_ground(x, z):
    """Either side of the road: lawn, the sidewalks in stone; none on the road itself."""
    gl, gr = ROAD_X - 10, ROAD_X + 10
    if gl - 5 <= x < gr + 5:
        return None
    if gl - 15 <= x < gl - 5 or gr + 5 <= x < gr + 15:
        return "stone"
    return "lawn"


def _east_ground(x, z):
    x0, z0, x1, z1 = EAST_WALK
    return "stone" if x0 <= x < x1 and z0 <= z < z1 else "lawn"


_WEST_CELLS = {}


def lobby_ground(i, j):
    """(ground, y) of world cell (i, j), or None: the one map every ground painter blends by."""
    x, z = GROUND_CELL * (i + 0.5), GROUND_CELL * (j + 0.5)
    if WEST[0] <= x < WEST[2] and WEST[1] <= z < WEST[3]:
        if not _WEST_CELLS:
            _WEST_CELLS.update(west_cells())
        c = _WEST_CELLS.get((int(round((x - WEST[0]) / GROUND_CELL - 0.5)), int(round((z - WEST[1]) / GROUND_CELL - 0.5))))
        return None if c is None else (c[1], -P(TERRACE_DROP * c[0]))
    px0, pz0, px1, pz1 = PLAZA
    if px0 - 10 <= x < px1 + 10 and pz0 <= z < pz1 + 10:
        g = _plaza_ground(x, z)
        return None if g is None else (g, 0.0)
    if px1 + 10 <= x < EAST_WALK[2] + 10 and EAST_WALK[1] - 10 <= z < EAST_WALK[3]:
        return (_east_ground(x, z), 0.0)
    if ACRO_FOOT[0] <= x < ACRO_FOOT[2] and ACRO_FOOT[1] <= z < ACRO_FOOT[3]:
        return (_east_ground(x, z), 0.0)
    if ROAD_X - 95 <= x < ROAD_X + 95 and 35 <= z < 155:
        g = _road_ground(x, z)
        return None if g is None else (g, 0.0)
    return None


def ground_cells(x0, z0, x1, z1):
    """The lobby's cells with ground between two world corners."""
    cells = {}
    for i in range(int(round(x0 / GROUND_CELL)), int(round(x1 / GROUND_CELL))):
        for j in range(int(round(z0 / GROUND_CELL)), int(round(z1 / GROUND_CELL))):
            g = lobby_ground(i, j)
            if g is not None:
                cells[(i, j)] = g
    return cells


def build_road():
    road = model("Lobby_Road")
    gl, gr = ROAD_X - 10, ROAD_X + 10

    def cobble(i, j):
        if hashed(i, j, 2) % 6 == 0:
            return "cobble_mossy"
        return "cobble_b" if hashed(i, j, 3) % 3 == 0 else "cobble_a"

    floor_grid(road, gl, 35, 2, 12, cobble)                                  # z 35..155
    for j in range(24):                                                      # gutters either side
        z = 35 + P(16 * j)
        road.area((gl, 0, z), Z, NX, 16, 16, "road_gutter", phase=(16 * (j % 2), 0))
        road.area((gr, 0, z + P(16)), NZ, X, 16, 16, "road_gutter", phase=(16 * (j % 2), 0))

    # the sidewalks in flagstones, lawn beyond them, blended where they meet
    walk = model("Lobby_Sidewalk")
    grass = model("Lobby_Grass")
    paint_ground(lambda g: walk if g == "stone" else grass, ground_cells(ROAD_X - 95, 35, ROAD_X + 95, 155),
                 lobby_ground)


def build_plaza():
    """The agora floor: flagstones with mosaic round the fountain, sand inside the arena, and a
    lawn verge round the outside where the backdrop trees stand (paved where the paths to the
    labyrinth and the acropolis leave between the halls), blended where they meet."""
    plaza = model("Lobby_Plaza")
    sand = model("Lobby_ArenaFloor")
    px0, pz0, px1, pz1 = PLAZA
    for i in range(int((px1 - px0) / 10)):
        for j in range(int((pz1 - pz0) / 10)):
            x0, z0 = px0 + 10 * i, pz0 + 10 * j
            if _in_arena(x0, z0):
                sand.area((x0, 0, z0), X, Z, 32, 32, "arena_sand")
    grass = MODELS["Lobby_Grass"]
    paint_ground(lambda g: grass if g == "lawn" else plaza, ground_cells(px0 - 10, pz0, px1 + 10, pz1 + 10),
                 lobby_ground)


def _in_arena(x0, z0):
    """Whether the 10 unit square from (x0, z0) lies wholly on the sand inside the colosseum."""
    inner = COL_APOTHEM - P(16) - 0.5
    return all(math.hypot(x - ROAD_X, z - COLOSSEUM_Z) < inner for x, z in
               ((x0, z0), (x0 + 10, z0), (x0, z0 + 10), (x0 + 10, z0 + 10)))


# --------------------------------------------------------------------------
# Buildings


def build_station():
    """Docks station: 30 x 30 units, 20 units of wall under a 45 degree gable. Front faces -z."""
    m = model("Lobby_Station")
    x0, x1, z1 = -P(48), P(48), P(96)
    s = "station_siding"
    front, back = Relief(), Relief()
    for c, region in enumerate(("station_window", "station_door", "ticket_window")):
        front.put(32 * c, 0, region)
    front.put(0, 32, "docks_sign")
    back.tile(0, 0, 96, 64, s)
    for face in (front, back):
        face.put(0, 64, "station_gable")
    m.relief((x0, 0, 0), X, Y, front, (MITRE, MITRE))
    m.relief((x1, 0, z1), NX, Y, back, (MITRE, MITRE))
    m.wall((x0, 0, z1), NZ, [[s, "station_window", s], [s, s, s]])
    m.wall((x1, 0, 0), Z, [[s, "station_window", s], [s, s, s]])
    for z in (P(4), P(76)):
        decal(m, (x1, P(40), z), Z, "life_ring")
    ridge_y = P(112 + STATION_ROOF_LIFT)
    for side in (-1, 1):
        eave = (side * P(52), P(60 + STATION_ROOF_LIFT), -P(4))
        slope = sub((0.0, ridge_y, -P(4)), eave)
        length = math.hypot(slope[0], slope[1])
        n_px = int(round(length / PX))
        up = norm(slope)
        if side < 0:
            roof_slab(m, add(eave, (0, 0, P(104))), NZ, up, 104, n_px, length / n_px)
        else:
            roof_slab(m, eave, Z, up, 104, n_px, length / n_px)
    awning(m, P(16), P(30), 0.0)


def gable_roof(m, x0, x1, z0, z1, eave_y, rise, overhang=4, verge=None):
    """Roof with its ridge along x, eaves over z0 and z1. verge is how far it runs past the end
    walls in pixels: the eave's overhang unless given. With no verge the gables are flush with
    the roof's ends, so the roof sits its slab's depth higher: the gables then end at its
    underside and its tile ends show above them, instead of the gables showing through."""
    oh = P(overhang)
    past = oh if verge is None else P(verge)
    half = (z1 - z0) / 2
    drop = oh * rise / half
    length = int(round((x1 - x0 + 2 * past) / PX))
    slope_len = math.hypot(half + oh, rise + drop)
    n_px = int(round(slope_len / PX))
    lift = P(ROOF_THICK) * slope_len / (half + oh) if past == 0 else 0.0
    ridge_y, mid = eave_y + rise + lift, (z0 + z1) / 2
    front = (x0 - past, eave_y - drop + lift, z0 - oh)
    back = (x1 + past, eave_y - drop + lift, z1 + oh)
    roof_slab(m, front, X, norm(sub((front[0], ridge_y, mid), front)), length, n_px, slope_len / n_px)
    roof_slab(m, back, NX, norm(sub((back[0], ridge_y, mid), back)), length, n_px, slope_len / n_px)


def stucco_gable(m, x, z0, z1, eave_y, rise, facing):
    """Triangular end wall in stucco, in two halves that each fit one 32 px tile."""
    rx, ry, rw, rh = REG["stucco_wall"]
    mid = (z0 + z1) / 2
    hp = rise / PX
    bot = ry + rh
    for a, b, c, pa, pb, pc in (
            ((x, eave_y, z0), (x, eave_y, mid), (x, eave_y + rise, mid), (rx, bot), (rx + 32, bot), (rx + 32, bot - hp)),
            ((x, eave_y, mid), (x, eave_y, z1), (x, eave_y + rise, mid), (rx, bot), (rx + 32, bot), (rx, bot - hp))):
        m.poly([a, b, c], [uv(*pa), uv(*pb), uv(*pc)], facing=facing)


def build_houses():
    """Street houses, 20 x 20 units. A has a tiled gable; B adds a balcony across its upper floor;
    C trades the gable for a roof terrace with a parapet, a pergola and potted olives."""
    fronts = {
        "Lobby_House_A": (["house_door", "house_window"], ["stucco_wall", "stucco_wall"]),
        "Lobby_House_B": (["shop_counter", "house_door"], ["house_door", "house_window"]),
        "Lobby_House_C": (["house_window", "house_door"], ["stucco_wall", "stucco_wall"]),
    }
    for name, (row1, row2) in fronts.items():
        m = model(name)
        x0, x1, z1 = -P(32), P(32), P(64)
        d, st = "stucco_wall_dado", "stucco_wall"
        m.wall((x0, 0, 0), X, [row1, row2])
        m.wall((x1, 0, z1), NX, [[d, d], [st, st]])
        m.wall((x0, 0, z1), NZ, [[d, d], [st, st]])
        m.wall((x1, 0, 0), Z, [[d, d], [st, st]])
        decal(m, (x0, P(43), 0), X, "hanging_ivy")          # hangs just under the roof slab
        if name == "Lobby_House_B":
            balcony(m, x0, x1, P(32))
        if name == "Lobby_House_C":
            roof_terrace(m, x0, x1, z1, P(64))
        else:
            rise = P(24)
            stucco_gable(m, x0, 0, z1, P(64), rise, NX)
            stucco_gable(m, x1, 0, z1, P(64), rise, X)
            gable_roof(m, x0, x1, 0, z1, P(64), rise)
        if row1[0] == "shop_counter":
            awning(m, x0, P(30), 0.0)


# Sconces are their own prefab so they can be moved. Each house gets one where it used to be
# part of the wall: offset in the house's own space and yaw. House B's is on its side wall,
# clear of the balcony.
SCONCE_HEIGHT = 44
FITTINGS = [
    {"on": "Lobby_House_A", "prefab": "Lobby_Sconce", "offset": (P(16), P(SCONCE_HEIGHT), 0.0), "rotY": 0.0},
    {"on": "Lobby_House_C", "prefab": "Lobby_Sconce", "offset": (P(16), P(SCONCE_HEIGHT), 0.0), "rotY": 0.0},
    {"on": "Lobby_House_B", "prefab": "Lobby_Sconce", "offset": (P(32), P(SCONCE_HEIGHT), P(16)), "rotY": -90.0},
]


def balcony(m, x0, x1, floor_y, deep=10):
    """A marble balcony across a -z facing front at floor_y: slab on three corbels, with a
    balustrade along its edge and its ends."""
    w = int(round((x1 - x0) / PX))
    m.box((x0, floor_y - P(3), -P(deep)), (w, 3, deep),
          {"front": ("architrave", (0, 13)), "left": ("architrave", (0, 13)), "right": ("architrave", (0, 13)),
           "top": "marble_paving", "bottom": "marble_paving"})
    for cx in (x0 + P(4), (x0 + x1) / 2 - P(2), x1 - P(8)):
        m.box((cx, floor_y - P(9), -P(deep - 2)), (4, 6, deep - 2),
              {f: "marble_wall" for f in ("front", "left", "right", "bottom")})
    for k in range(w // 32):
        solid(m, (x0 + P(32 * k), floor_y, -P(deep - 1)), X, Y, "balustrade", depth=1)
    for x, along in ((x0 + P(1), Z), (x1 - P(1), Z)):
        solid(m, (x, floor_y, -P(deep)), along, Y, "balustrade", (0, 0, deep, 16), depth=1)


def roof_terrace(m, x0, x1, z1, roof_y):
    """A flat roof: a slab with a cornice, a parapet round its edge, a pergola of posts and
    beams over the back half, and two potted olives at the front."""
    w = int(round((x1 - x0) / PX))
    d = int(round(z1 / PX))
    m.box((x0 - P(3), roof_y, -P(3)), (w + 6, 3, d + 6),
          {"front": ("architrave", (0, 13)), "back": ("architrave", (0, 13)), "left": ("architrave", (0, 13)),
           "right": ("architrave", (0, 13)), "top": "marble_paving", "bottom": "marble_paving"})
    top = roof_y + P(3)
    walls = {f: "stucco_wall" for f in ("front", "back", "left", "right")}
    walls["top"] = "marble_paving"
    for lo, size in (((x0 - P(3), top, -P(3)), (w + 6, 8, 3)), ((x0 - P(3), top, z1), (w + 6, 8, 3)),
                     ((x0 - P(3), top, 0.0), (3, 8, d)), ((x1, top, 0.0), (3, 8, d))):
        m.box(lo, size, walls)
    post = {f: "dock_post" for f in ("front", "back", "left", "right", "top")}
    zs = (P(30), z1 - P(8))
    for x in (x0 + P(6), x1 - P(9)):
        for z in zs:
            m.box((x, top, z), (3, 24, 3), post)
    for z in zs:
        m.box((x0 + P(4), top + P(24), z - P(1)), (w - 8, 2, 5), post)
    for k in range(5):
        m.box((x0 + P(8 + 11 * k), top + P(26), zs[0] - P(4)), (2, 2, int(round((zs[1] - zs[0]) / PX)) + 10), post)
    for x in (x0 + P(10), x1 - P(10)):
        turned(m, "olive_pot", (x, top, P(10)))


def build_stoa():
    """Agora market hall, 47.5 x 20 units and centred on x, front facing -z: a colonnade along
    the front between its end walls, shop fronts with awnings on the back wall and a tiled gable
    roof. The walls are 4 px thick with a face on each side, and the end walls and roof run past
    the last columns, so the columns stand inside the hall. Halls 47.5 units apart meet wall to
    wall as one long market."""
    m = model("Lobby_Stoa")
    bays, t = 32 * STOA_BAYS, STOA_WALL
    width = bays + 2 * STOA_END
    x0, x1, z1 = -P(width / 2), P(width / 2), P(64)
    xi0, xi1, zi1 = x0 + P(t), x1 - P(t), z1 - P(t)
    d, st = "stucco_wall_dado", "stucco_wall"
    shops = (["shop_counter", "house_window", "shop_counter", "house_door"] * STOA_BAYS)[:STOA_BAYS]

    def stucco(length):
        face = Relief()
        face.tile(0, 0, length, 32, d)
        face.tile(0, 32, length, 32, st)
        return face

    # outside: the back wall and the two ends
    m.relief((x1, 0, z1), NX, Y, stucco(width), (MITRE, MITRE))
    m.relief((x0, 0, z1), NZ, Y, stucco(64), (MITRE, None))
    m.relief((x1, 0, 0), Z, Y, stucco(64), (None, MITRE))
    # inside: shop fronts on the back wall between plain margins, and the end walls' inner faces
    inner = width - 2 * t
    margin = (inner - bays) // 2
    back = stucco(inner)
    for c, region in enumerate(shops):
        back.put(margin + 32 * c, 0, region)
        if region == "shop_counter":
            awning(m, xi0 + P(margin + 32 * c), P(30), zi1)
    m.relief((xi0, 0, zi1), X, Y, back)
    m.relief((xi0, 0, 0), Z, Y, stucco(64 - t))
    m.relief((xi1, 0, zi1), NZ, Y, stucco(64 - t))
    # the end walls' front edges, either side of the colonnade, up to the beam
    for x in (x0, xi1):
        m.area((x, 0, 0), X, Y, t, 32, d)
        m.area((x, P(32), 0), X, Y, t, 16, st)
    # the colonnade, evenly spaced between the end walls and clear of them
    first, last = xi0 + P(STOA_END), xi1 - P(STOA_END)
    for k in range(STOA_BAYS + 1):
        round_column(m, first + (last - first) * k / STOA_BAYS, P(12), P(STOA_STEPS), 48 - STOA_STEPS)
    # the stylobate: steps along the front, the floor the colonnade stands on
    floor = model("Lobby_StoaFloor")
    for k in range(STOA_STEPS):
        out = STOA_STEP_DEPTH * (STOA_STEPS - k)          # the bottom step reaches furthest
        tread = {f: ("marble_steps", (0, 15)) for f in ("front", "left", "right")}
        tread["top"] = "marble_paving"
        floor.box((x0, P(k), -P(out)), (width, 1, 64 + out), tread)
    # the beam the colonnade carries: as deep as the capitals, its soffit seen from the square
    m.box((x0, P(48), 0), (width, 16, 24),
          {"front": "architrave", "back": "architrave", "bottom": "marble_paving"})
    rise = P(24)
    for x, facing in ((x0, NX), (xi0, X), (x1, X), (xi1, NX)):     # gables, outside and in
        stucco_gable(m, x, 0, z1, P(64), rise, facing)
    # no overhang at the ends, so two halls' roofs meet instead of overlapping
    gable_roof(m, x0, x1, 0, z1, P(64), rise, verge=0)


# The stoa stands on two 1 px steps, low enough for the hub walker to step up.
STOA_STEPS = 2
STOA_STEP_DEPTH = 3
# Its walls' thickness, and how far the hall runs past its shop bays at each end, in pixels.
STOA_WALL = 4
STOA_END = 12


# The station's gables are a staircase of pixels whose corners reach a pixel above the roof's
# slope; the roof sits this far higher so its slab covers them, as the temple's does.
STATION_ROOF_LIFT = 1.5


# Depth of the temple's front stair in pixels: four steps of 4 px rise and 2 px tread.
TEMPLE_STAIR = 8
# How far the temple roof runs past its pediments, in pixels; their cornice stands out 2.
TEMPLE_GABLE_OVERHANG = 5
# The pediment's sloping edge is a staircase of pixels whose corners reach up to a pixel above
# the slope; the roof sits this far higher so its slab covers them.
TEMPLE_ROOF_LIFT = 1.5


def build_temple():
    """30 x 30 unit temple on a 5 unit podium: four columns, entablature, pediment, cella."""
    m = model("Lobby_Temple")
    podium = model("Lobby_TemplePodium")
    x0, x1, z1 = -P(48), P(48), P(96)
    pod = P(16)
    # a flight of four steps up the podium's front
    for k in range(4):
        z0 = -P(TEMPLE_STAIR - TEMPLE_STAIR // 4 * k)
        podium.box((x0, 0, z0), (96, 4 * (k + 1), TEMPLE_STAIR // 4),
                   {"front": ("marble_steps", (0, 12)), "top": "marble_paving",
                    "left": "marble_wall", "right": "marble_wall"})
    podium.area((x1, 0, z1), NX, Y, 96, 16, "curb")
    podium.area((x0, 0, z1), NZ, Y, 96, 16, "curb")
    podium.area((x1, 0, 0), Z, Y, 96, 16, "curb")
    podium.area((x0, pod, 0), X, Z, 96, 96, "marble_paving")
    for k in range(4):
        round_column(m, x0 + P(12 + 24 * k), P(14), pod, 64)
    top = pod + P(64)
    for o, ux in (((x0, top, 0), X), ((x1, top, z1), NX), ((x0, top, z1), NZ), ((x1, top, 0), Z)):
        band = Relief()
        band.tile(0, 0, 96, 16, "architrave")
        band.tile(0, 16, 96, 16, "laurel_frieze")
        m.relief(o, ux, Y, band, (MITRE, MITRE))
    m.area((x0, top, z1), X, NZ, 96, 96, "marble_paving")          # portico ceiling
    for o, ux in (((x0, top + P(32), 0), X), ((x1, top + P(32), z1), NX)):
        pediment = Relief()
        pediment.put(0, 0, "temple_pediment")
        m.relief(o, ux, Y, pediment)
    oh, rise, half = P(2), P(32), P(48)
    # Front and back, the roof overhangs the pediments by more than their raking cornice stands
    # out (2 px), so the tile ends cap the cornice instead of sharing its face.
    gable = TEMPLE_GABLE_OVERHANG
    slope_len = math.hypot(half + oh, rise + oh * rise / half)
    n_px = int(round(slope_len / PX))
    for side in (-1, 1):
        eave = (side * (half + oh), top + P(32 + TEMPLE_ROOF_LIFT) - oh * rise / half, -P(gable))
        up = norm(sub((0.0, top + P(64 + TEMPLE_ROOF_LIFT), -P(gable)), eave))
        if side < 0:
            roof_slab(m, add(eave, (0, 0, z1 + P(2 * gable))), NZ, up, 96 + 2 * gable, n_px, slope_len / n_px)
        else:
            roof_slab(m, eave, Z, up, 96 + 2 * gable, n_px, slope_len / n_px)
    cx0, cx1, cz0 = -P(32), P(32), P(32)
    cella = Relief()
    cella.tile(0, 0, 16, 64, "marble_wall")
    cella.tile(48, 0, 16, 64, "marble_wall", phase=(16, 0))
    cella.put(16, 0, "bronze_door")
    cella.put(16, 48, "inscription_plaque")
    m.relief((cx0, pod, cz0), X, Y, cella, (MITRE, MITRE))
    m.area((cx1, pod, z1), NX, Y, 64, 64, "marble_wall")
    m.area((cx0, pod, z1), NZ, Y, 64, 64, "marble_wall_ivy")
    m.area((cx1, pod, cz0), Z, Y, 64, 64, "marble_wall_ivy", phase=(16, 0))


# Colosseum: a ten-sided ring of 96 px faces (30 units), 160 px (50 units) tall.
COL_SIDES = 10
COL_R = P(96) / 2 / math.sin(math.pi / COL_SIDES)
COL_APOTHEM = P(96) / 2 / math.tan(math.pi / COL_SIDES)
FOUNTAIN_RECT = (ROAD_X - 10, 155, ROAD_X + 10, 175)
# Open paving between the fountain's far rim and the colosseum's front face.
COLOSSEUM_GAP = 70
COLOSSEUM_Z = FOUNTAIN_RECT[3] + COLOSSEUM_GAP + COL_APOTHEM
# One gateway, on face 0, which looks straight down the road to the docks.
GATE_FACES = (0,)
# The agora: paving from the road's end to past the colosseum, markets along its sides.
PLAZA = (ROAD_X - 110, 155, ROAD_X + 110, 355)
STOA_BAYS = 4
# Where the paths leave the agora (world z): the gaps between its halls, west and east.
AGORA_GAPS = (265, 305)
# Bazaar stalls round the arena: angles (degrees from +x toward +z) and distance from its centre.
# The gate faces -90; stalls keep 50 degrees clear either side of it.
BAZAAR_ANGLES = (-40, -10, 20, 50, 75, 105, 130, 160, 190, 220)
BAZAAR_RADIUS = 57.0


# The acropolis behind the colosseum. Pixels from the middle of its front wall: x across, z back.
# Two tiers of eight steps (4 px rise, 8 px tread) climb 10 units each: two flights side by side
# with a garden between them, a landing, then one wide flight to the top, where the temple is.
ACRO_Z = PLAZA[3] + 10                  # world z of the front wall, behind the plaza's verge
ACRO_HALF = 384                         # half its width: the plaza and its verges
ACRO_DEPTH = 640
ACRO_RISER, ACRO_TREAD, ACRO_STEPS = 4, 8, 8
ACRO_TIER = ACRO_RISER * ACRO_STEPS
ACRO_RUN = ACRO_TREAD * ACRO_STEPS
ACRO_LOWER = ((-160, -64), (64, 160))   # x range of each lower flight
ACRO_UPPER = (-96, 96)                  # and of the upper one
ACRO_LANDING = 64
ACRO_MID_Z = ACRO_RUN + ACRO_LANDING    # where the upper tier starts
ACRO_TOP_Z = ACRO_MID_Z + ACRO_RUN      # where the top level starts
ACRO_PAVED = 192                        # half the width of the top level's paving
ACRO_APRON = 160                        # half the width of the paving at the foot of the stairs

# The temple on top: six Doric columns across each end with a wider bay in the middle for the
# doors, eight down each side, 112 px tall, on two low steps. Pixels from the middle of its front.
PARTHENON_FRONT = (-136, -88, -40, 40, 88, 136)
PARTHENON_BAY = 48
PARTHENON_FLANK = 8
PARTHENON_COLUMN = 112
PARTHENON_STEPS, PARTHENON_STEP_DEPTH = 2, 3
PARTHENON_W = tex.PEDIMENT_W
PARTHENON_D = 32 + PARTHENON_BAY * (PARTHENON_FLANK - 1)
PARTHENON_Z = ACRO_TOP_Z + 48 + PARTHENON_STEPS * PARTHENON_STEP_DEPTH
PARTHENON_GABLE_OVERHANG = 6
CELLA = (-96, 80, 96, 304)              # the walled room: x0, z0, x1, z1
CELLA_WALL = 8
DOOR_W, DOOR_H = 64, 96


def build_acropolis():
    """Terraces, retaining walls and stairs. The steps are only seen: the walker stands on a
    hidden slope through their edges, since each step is higher than it can climb."""
    ground = model("Lobby_AcropolisGround")
    walls = model("Lobby_AcropolisWalls")
    stairs = model("Lobby_AcropolisStairs")
    ramps = model("Lobby_AcropolisRamps")
    half, depth, tier, run = ACRO_HALF, ACRO_DEPTH, ACRO_TIER, ACRO_RUN
    mid_z, top_z = ACRO_MID_Z, ACRO_TOP_Z
    low, high = tier, 2 * tier

    def top(x0, z0, x1, z1, level, paved):
        """A terrace top between two corners, in 32 px tiles."""
        def pick(i, j):
            if not paved:
                return "grass"
            return "marble_paving_cracked" if hashed(i + x0 // 32, j + z0 // 32, 9) % 6 == 0 else "marble_paving"
        floor_grid(ground, P(x0), P(z0), (x1 - x0) // 32, (z1 - z0) // 32, pick, y=P(level))

    for side in (-1, 1):
        a, b = sorted((side * half, side * ACRO_LOWER[1][1]))
        top(a, 0, b, mid_z, low, False)                         # lower grass terraces
        a, b = sorted((side * half, side * ACRO_PAVED))
        top(a, mid_z, b, depth, high, False)                    # upper grass terraces
        a, b = sorted((side * ACRO_PAVED, side * ACRO_UPPER[1]))
        top(a, mid_z, b, top_z, high, False)                    # and beside the upper flight
    top(ACRO_LOWER[0][1], 0, ACRO_LOWER[1][0], run, low, False)                 # the garden between the flights
    top(ACRO_LOWER[0][0], run, ACRO_LOWER[1][1], mid_z, low, True)              # the landing
    top(-ACRO_PAVED, top_z, ACRO_PAVED, depth, high, True)                      # the temple's court

    def wall(x, y, z, d, length, height, ends=(MITRE, MITRE)):
        """A retaining wall: marble blocks under a coping that stands out 2 px."""
        face = Relief()
        face.tile(0, 0, length, height - 16, "marble_wall")
        face.tile(0, height - 16, length, 16, "architrave", relief=2)
        walls.relief((P(x), P(y), P(z)), d, Y, face, ends)

    (l0, l1), (r0, r1) = ACRO_LOWER
    u0, u1 = ACRO_UPPER
    wall(-half, 0, 0, X, half + l0, tier)                       # front, either side of the flights
    wall(l1, 0, 0, X, r0 - l1, tier)
    wall(r1, 0, 0, X, half - r1, tier)
    for x in (l0, r0):                                          # the flights' side walls
        wall(x, 0, 0, Z, run, tier, (MITRE, None))
    for x in (l1, r1):
        wall(x, 0, run, NZ, run, tier, (None, MITRE))
    wall(-half, low, mid_z, X, half + u0, tier)                 # the upper terrace's wall
    wall(u1, low, mid_z, X, half - u1, tier)
    wall(u0, low, mid_z, Z, run, tier, (MITRE, None))
    wall(u1, low, mid_z + run, NZ, run, tier, (None, MITRE))
    # the outside: plain walls down the sides and across the back
    walls.area((-P(half), 0, P(mid_z)), NZ, Y, mid_z, low, "marble_wall")
    walls.area((-P(half), 0, P(depth)), NZ, Y, depth - mid_z, high, "marble_wall")
    walls.area((P(half), 0, 0), Z, Y, mid_z, low, "marble_wall")
    walls.area((P(half), 0, P(mid_z)), Z, Y, depth - mid_z, high, "marble_wall")
    walls.area((P(half), 0, P(depth)), NX, Y, 2 * half, high, "marble_wall")

    pav = REG["marble_paving"]
    corners = [uv(pav[0], pav[1] + 32), uv(pav[0], pav[1]), uv(pav[0] + 32, pav[1]), uv(pav[0] + 32, pav[1] + 32)]
    for (x0, x1), z0, level in ((ACRO_LOWER[0], 0, 0), (ACRO_LOWER[1], 0, 0), (ACRO_UPPER, mid_z, low)):
        for k in range(ACRO_STEPS):
            y, z = P(level + ACRO_RISER * k), P(z0 + ACRO_TREAD * k)
            stairs.area((P(x0), y, z), X, Y, x1 - x0, ACRO_RISER, "marble_steps", phase=(0, 8))
            stairs.area((P(x0), y + P(ACRO_RISER), z), X, Z, x1 - x0, ACRO_TREAD, "marble_paving",
                        phase=(0, ACRO_TREAD * k % 32))
        # the slope starts a tread before the first step and meets the top a tread before the last
        za, zb, zc = P(z0 - ACRO_TREAD), P(z0 + run - ACRO_TREAD), P(z0 + run)
        ya, yb = P(level), P(level + tier)
        ramps.poly([(P(x0), ya, za), (P(x0), yb, zb), (P(x1), yb, zb), (P(x1), ya, za)], corners, facing=Y)
        ramps.poly([(P(x0), yb, zb), (P(x0), yb, zc), (P(x1), yb, zc), (P(x1), yb, zb)], corners, facing=Y)


def build_parthenon():
    """The acropolis temple, 95 x 115 units: a colonnade all round on two low steps, an
    entablature with a Doric frieze, a pediment at each end under a tiled roof, and a walled
    room whose doorway takes the two temple door leaves. Its origin is the middle of the top
    step's front edge. Returns nothing; the leaves are their own models, hinged at their origin."""
    m = model("Lobby_Parthenon")
    floor = model("Lobby_ParthenonFloor")
    w, d = PARTHENON_W, PARTHENON_D
    x0, x1, z1 = -P(w / 2), P(w / 2), P(d)
    base = P(PARTHENON_STEPS)
    for k in range(PARTHENON_STEPS):
        out = PARTHENON_STEP_DEPTH * (PARTHENON_STEPS - k)
        faces = {f: ("marble_steps", (0, 15)) for f in ("front", "back", "left", "right")}
        if k < PARTHENON_STEPS - 1:
            faces["top"] = "marble_paving"
        floor.box((x0 - P(out), P(k), -P(out)), (w + 2 * out, 1, d + 2 * out), faces)
    # the top step's surface: paving round a mosaic floor inside the room
    t = CELLA_WALL
    ix0, iz0, ix1, iz1 = CELLA[0] + t, CELLA[1] + t, CELLA[2] - t, CELLA[3] - t
    edge = PARTHENON_STEP_DEPTH
    fx0, fz0, fx1, fz1 = -w // 2 - edge, -edge, w // 2 + edge, d + edge
    for a, c, b, e, region in ((fx0, fz0, fx1, iz0, "marble_paving"), (fx0, iz1, fx1, fz1, "marble_paving"),
                               (fx0, iz0, ix0, iz1, "marble_paving"), (ix1, iz0, fx1, iz1, "marble_paving"),
                               (ix0, iz0, ix1, iz1, "mosaic_floor")):
        floor.area((P(a), base, P(c)), X, Z, b - a, e - c, region, phase=((a - fx0) % 32, (c - fz0) % 32))

    spots = [(x, z) for z in (16, d - 16) for x in PARTHENON_FRONT] + \
            [(x, 16 + PARTHENON_BAY * j) for x in (PARTHENON_FRONT[0], PARTHENON_FRONT[-1])
             for j in range(1, PARTHENON_FLANK - 1)]
    for x, z in spots:
        round_column(m, P(x), P(z), base, PARTHENON_COLUMN, DORIC_FACES)
    top = base + P(PARTHENON_COLUMN)

    # entablature: architrave, then triglyphs with one over every column, and under the eaves
    # along the sides a cornice lip that closes the gap up to the roof
    for o, ux, length, eaves in (((x0, top, 0.0), X, w, False), ((x1, top, z1), NX, w, False),
                                 ((x0, top, z1), NZ, d, True), ((x1, top, 0.0), Z, d, True)):
        band = Relief()
        band.tile(0, 0, length, 16, "architrave")
        band.tile(0, 16, length, 16, "triglyph_frieze", phase=(19, 0))
        if eaves:
            band.tile(0, 32, length, 6, "dentil_cornice", phase=(0, 10))
        m.relief(o, ux, Y, band, (MITRE, MITRE))
    m.area((x0, top, z1), X, NZ, w, d, "marble_paving")             # the ceiling
    for o, ux in (((x0, top + P(32), 0.0), X), ((x1, top + P(32), z1), NX)):
        pediment = Relief()
        pediment.put(0, 0, "parthenon_pediment")
        m.relief(o, ux, Y, pediment)

    # the roof follows the pediment's slope, 3 px across to 1 up, a pixel above its stepped edge
    oh, gable, lift = 4, PARTHENON_GABLE_OVERHANG, 1.0
    apex = REG["parthenon_pediment"][3] - tex.PEDIMENT_APEX + 1
    eave_h = apex - (w / 2 + oh) / 3.0
    slope_px = math.hypot(w / 2 + oh, apex - eave_h)
    n_px = int(round(slope_px))
    ridge = (0.0, top + P(32 + apex + lift), -P(gable))
    length = d + 2 * gable
    for side in (-1, 1):
        eave = (side * P(w / 2 + oh), top + P(32 + eave_h + lift), -P(gable))
        up = norm(sub(ridge, eave))
        if side < 0:
            roof_slab(m, add(eave, (0, 0, P(length))), NZ, up, length, n_px, P(slope_px) / n_px, thick=4)
        else:
            roof_slab(m, eave, Z, up, length, n_px, P(slope_px) / n_px, thick=4)

    # the room: walls a face on each side; the doorway in front has a frame and a lintel in
    # relief and is lined through the wall
    cx0, cz0, cx1, cz1 = (P(v) for v in CELLA)
    cw, cd, h = CELLA[2] - CELLA[0], CELLA[3] - CELLA[1], PARTHENON_COLUMN
    door0 = (cw - DOOR_W) // 2
    front = Relief()
    front.tile(0, 0, cw, h, "marble_wall")
    front.tile(door0 - 8, 0, 8, DOOR_H, "marble_wall", relief=2)
    front.tile(door0 + DOOR_W, 0, 8, DOOR_H, "marble_wall", relief=2)
    front.tile(door0 - 8, DOOR_H, DOOR_W + 16, h - DOOR_H, "architrave", relief=3)
    inside = Relief()
    inside.tile(0, 0, cw - 2 * t, h, "marble_wall")
    for j in range(DOOR_H):
        for i in range(DOOR_W):
            del front.cells[(door0 + i, j)]
            del inside.cells[(door0 - t + i, j)]
    m.relief((cx0, base, cz0), X, Y, front, (MITRE, MITRE), through=t)
    m.area((cx1, base, cz1), NX, Y, cw, h, "marble_wall")
    m.area((cx0, base, cz1), NZ, Y, cd, h, "marble_wall")
    m.area((cx1, base, cz0), Z, Y, cd, h, "marble_wall")
    m.relief((P(ix1), base, P(iz0)), NX, Y, inside)
    m.area((P(ix0), base, P(iz1)), X, Y, cw - 2 * t, h, "marble_wall")
    m.area((P(ix0), base, P(iz0)), Z, Y, cd - 2 * t, h, "marble_wall")
    m.area((P(ix1), base, P(iz1)), NZ, Y, cd - 2 * t, h, "marble_wall")

    # each door leaf is its own model, hinged at its origin, so a DoorController can swing it
    for name, crop_x, x_from in (("Lobby_ParthenonDoor_Left", 0, 0.0), ("Lobby_ParthenonDoor_Right", 32, -P(32))):
        solid(model(name), (x_from, 0, 0), X, Y, "temple_door", (crop_x, 0, 32, DOOR_H), depth=_temple_door)


def ring_vertex(k, r):
    """Vertex k of the ring, turned half a face so face 0 is centred due south (-z)."""
    a = math.radians(-90 - 180.0 / COL_SIDES + 360.0 * k / COL_SIDES)
    return (r * math.cos(a), 0.0, r * math.sin(a))


def face_frame(k):
    """Origin (vertex k), direction toward vertex k+1, and outward normal of ring face k."""
    a, b = ring_vertex(k, COL_R), ring_vertex(k + 1, COL_R)
    d = norm(sub(b, a))
    return a, d, outward(d)


# Banners hang in front of the colosseum's ground-floor pilasters, as first placed by hand at the
# gate: 3.2 units out from the wall, their foot 2.25 units above the floor. Red on the west half,
# teal on the east, the north face's middle one red.
BANNER_OUT = 3.2
BANNER_GATE_OUT = 3.1
BANNER_LIFT = 2.25


def colosseum_banners():
    """World x, z of a banner at each pilaster: the gateway's two, every other corner of the
    ring (on the mitre), and the middle of every other face."""
    spots = []
    o, d, n = face_frame(GATE_FACES[0])
    for i in (4, 92):                                    # the gateway's own pilasters
        spots.append(add(o, mul(d, P(i)), mul(n, BANNER_GATE_OUT)))
    for k in range(COL_SIDES):
        if k in GATE_FACES or (k - 1) % COL_SIDES in GATE_FACES:
            continue                                     # the gate's corners have the gateway's banners
        spots.append(ring_vertex(k, COL_R + BANNER_OUT / math.cos(math.pi / COL_SIDES)))
    for k in range(COL_SIDES):
        if k in GATE_FACES:
            continue
        o, d, n = face_frame(k)
        spots.append(add(o, mul(d, P(48)), mul(n, BANNER_OUT)))
    return [(ROAD_X + p[0], COLOSSEUM_Z + p[2]) for p in spots]


def build_colosseum():
    m = model("Lobby_Colosseum")
    thick = P(16)
    inner_r = COL_R - thick / math.cos(math.pi / COL_SIDES)
    paving = REG["marble_paving"]
    for k in range(COL_SIDES):
        o, d, n = face_frame(k)
        face = Relief()
        if k in GATE_FACES:
            face.put(0, 0, "gateway_frame")
            face.tile(0, 112, 96, 16, "greek_key_frieze")
            face.tile(0, 128, 96, 16, "dentil_cornice")
            gate_reveal(m, o, d, thick)
        else:
            lower = ["colosseum_arch", "colosseum_arch_portcullis"]
            if k % 2:
                lower.reverse()
            for row, regions in ((0, lower), (48, ["colosseum_arch_statue"] * 2), (96, ["colosseum_upper_tier"] * 2)):
                for c, region in enumerate(regions):
                    face.put(48 * c, row, region)
        face.tile(0, 144, 96, 16, "colosseum_attic")
        # bands, cornices and pilasters meet the next face's at the decagon's mitres
        m.relief(o, d, Y, face, (RING_MITRE, RING_MITRE))
        # inner face (seating) runs the other way so it faces the arena
        i_a, i_b = ring_vertex(k, inner_r), ring_vertex(k + 1, inner_r)
        inner_len = int(round(math.dist(i_a, i_b) / PX))
        m.area(i_b, norm(sub(i_a, i_b)), Y, inner_len, 160, "arena_seats")
        top = (0, P(160), 0)
        o_b = add(o, mul(d, P(96)))
        m.poly([add(i_a, top), add(o, top), add(o_b, top), add(i_b, top)],
               [uv(paving[0], paving[1] + 16), uv(paving[0], paving[1]),
                uv(paving[0] + 32, paving[1]), uv(paving[0] + 32, paving[1] + 16)], facing=Y)


def gate_reveal(m, o, d, thick):
    """Jambs and arched soffit of a gateway opening, through to the inner face of the wall."""
    inward = mul(outward(d), -1)
    centre = add(o, mul(d, P(48)))
    spring, r = P(56), P(32)
    left = add(centre, mul(d, -r))
    right = add(centre, mul(d, r))
    m.area(left, inward, Y, 16, 56, "marble_wall")
    m.area(add(right, mul(inward, thick)), mul(inward, -1), Y, 16, 56, "marble_wall")
    rx, ry = REG["marble_wall"][0], REG["marble_wall"][1]
    steps = 12
    for i in range(steps):
        t0, t1 = math.pi * i / steps, math.pi * (i + 1) / steps
        p0 = add(centre, mul(d, -r * math.cos(t0)), (0, spring + r * math.sin(t0), 0))
        p1 = add(centre, mul(d, -r * math.cos(t1)), (0, spring + r * math.sin(t1), 0))
        mid_t = (t0 + t1) / 2
        toward_axis = norm(add(mul(d, math.cos(mid_t)), (0, -math.sin(mid_t), 0)))
        m.poly([p0, add(p0, mul(inward, thick)), add(p1, mul(inward, thick)), p1],
               [uv(rx, ry + 16), uv(rx + 16, ry + 16), uv(rx + 16, ry + 8), uv(rx, ry + 8)], facing=toward_axis)


def build_gate_leaves():
    """Each half of the golden gate is its own model, hinged at the local origin, so it can swing."""
    rx, ry, rw, rh = REG["golden_gate"]
    for name, crop_x, x_from in (("Lobby_GoldenGate_Left", 0, 0.0), ("Lobby_GoldenGate_Right", 32, -P(32))):
        m = model(name)
        solid(m, (x_from, 0, 0), X, Y, "golden_gate", (crop_x, 0, 32, rh), depth=1)
    m = model("Lobby_GateThreshold")
    m.area((-P(32), 0.0, -P(8)), X, Z, 64, 16, "gold_trim")


# The aqueduct: one run of twelve bays along the west lawn, its lower piers AQUEDUCT_PIER px
# taller than the old two-tier pieces, and its two middle bays opened into one great arch over
# the path to the labyrinth. The model is centred on that arch, its thickness either side of z 0.
AQUEDUCT_BAYS = 12
AQUEDUCT_GREAT = 5                      # the first of the two bays the great arch spans
AQUEDUCT_PIER = 32
GREAT_OPENING = tex.arch_opening(47.5, 47, 38, 47)
GREAT_RING = tex.arch_opening(47.5, 47, 43, 47) - GREAT_OPENING


def _great_arch(x, y):
    if y <= 3 or (45 <= x <= 50 and 3 <= y <= 8):
        return 2
    return 1 if (x, y) in GREAT_RING else 0


RELIEF["aqueduct_great_arch"] = _great_arch


def build_aqueduct():
    m = model("Lobby_Aqueduct")
    length = 48 * AQUEDUCT_BAYS
    pier, tier = AQUEDUCT_PIER, 48
    height = pier + 2 * tier
    great = (AQUEDUCT_GREAT, AQUEDUCT_GREAT + 1)
    face = Relief()
    for b in range(AQUEDUCT_BAYS):
        if b not in great:
            face.tile(48 * b, 0, 48, pier, "aqueduct_pier")
            face.put(48 * b, pier, "aqueduct_arch")
        face.put(48 * b, pier + tier, "aqueduct_arch")
    g0 = 48 * great[0]
    face.tile(g0, 0, 9, pier, "aqueduct_pier")                       # the great arch's outer piers
    face.tile(g0 + 87, 0, 9, pier, "aqueduct_pier", phase=(39, 0))
    face.put(g0, pier, "aqueduct_great_arch")
    back = Relief()
    back.cells = dict(face.cells)
    # Ivy hangs from the channel's lip on the side facing the agora. It is laid into the arcade's
    # own face, a pixel further out than the coping, so the two never share a surface: as a face of
    # its own over the coping, its walls ran through the coping's and flickered.
    ix, iy, iw, ih = REG["hanging_ivy"]
    for i in range(length):
        for k in range(ih):
            if (ix + i % iw, iy + k) in tex.PIXELS:
                face.cells[(i, height - 1 - k)] = (ix + i % iw, iy + k, 3)
    half, thick = P(length) / 2, P(16) / 2
    # the front, its arches lined back through the 16 px thickness; the back mirrors it, so the
    # great arch (symmetric about the middle) lines up on both sides
    def lining(kind, b, k):
        """Stone through every arch; moss in patches up in the crowns, where the damp stays."""
        i, j = (b, k) if kind == "col" else (k, b)
        crown = (j - pier) % tier >= 20 if j >= pier else False
        if great[0] * 48 <= i < (great[1] + 1) * 48 and pier + 4 <= j < pier + tier:
            crown = True
        return "aqueduct_soffit_moss" if crown and hashed(i // 6, j // 6, 61) % 3 else "aqueduct_soffit"

    m.relief((-half, 0.0, -thick), X, Y, face, (MITRE, MITRE), through=16, skin=lining)
    m.relief((half, 0.0, thick), NX, Y, back, (MITRE, MITRE))
    # ivy trailing over each arch's keystone into the opening, a pixel proud of the face so it
    # never shares a surface with the voussoirs
    drape = Relief()
    for b in range(AQUEDUCT_BAYS):
        crowns = [(48 * b + 24, pier + tier + 33)]                  # the upper tier's arch
        if b not in great:
            crowns.append((48 * b + 24, pier + 33))
        elif b == great[0]:
            crowns.append((48 * b + 48, pier + 35))                 # the great arch's keystone
        for cx, j0 in crowns:
            drape.put(cx - 8, j0, "hanging_ivy", crop=((b * 7) % 16, 0, 16, 10), relief=1)
    m.relief((-half, 0.0, -thick - 2 * PX), X, Y, drape)
    m.area((-half, P(height), -thick), X, Z, length, 16, "travertine_wall")
    m.area((-half, 0.0, thick), NZ, Y, 16, height, "travertine_wall")
    m.area((half, 0.0, -thick), Z, Y, 16, height, "travertine_wall")


# --------------------------------------------------------------------------
# The west: a lawn past the agora's halls, the aqueduct, and a valley of terraces stepping down
# to the entrance of the Minoan labyrinth. Ground cells are 16 px (5 units); levels count drops
# of TERRACE_DROP px below the agora, low enough for a walker to jump back up. Rims too high to
# climb close the valley in.

WEST = (-395.0, 150.0, -115.0, 470.0)   # world x0, z0, x1, z1 of the cells
WEST_LAWN = (-170.0, 155.0, 380.0)      # the lawn: from x, between two z
WEST_CELL = 16
TERRACE_DROP = 12
TERRACE_X = (-205.0, -245.0, -285.0)    # where each level drops to the next, going west
RIM_RISE = 2                            # rims stand two drops above the highest floor beside them
SKIRT = 48                              # px the valley's outer faces run down below its rims
AQUEDUCT_AT = (-167.5, 286.5)           # the great arch's middle: on the path, at the lawn's edge
# The path's middle line, from the agora's west verge through the great arch to the forecourt.
WEST_PATH = [(-110.0, 286.5), (-298.0, 286.5), (-318.0, 294.0), (-329.0, 308.0), (-332.0, 326.0), (-330.0, 345.0)]
WEST_PATH_HALF = 9.5
LABYRINTH_AT = (-330.0, 340.0)          # the middle of its forecourt's front edge, on the basin floor
LABYRINTH_LEVEL = 3
LABYRINTH_W, LABYRINTH_D = 192, 256     # px across and deep
LABYRINTH_RING = (0, 48, 44)            # the party ring round the mosaic: x, z and radius in px


def path_distance(x, z):
    best = 1e9
    for (ax, az), (bx, bz) in zip(WEST_PATH, WEST_PATH[1:]):
        dx, dz = bx - ax, bz - az
        t = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz)))
        best = min(best, math.hypot(x - ax - t * dx, z - az - t * dz))
    return best


def labyrinth_rect():
    """World x0, z0, x1, z1 of the labyrinth's footprint, where the valley lays no ground."""
    x, z = LABYRINTH_AT
    return x - P(LABYRINTH_W) / 2, z, x + P(LABYRINTH_W) / 2, z + P(LABYRINTH_D)


def west_level(i, j):
    """Floor level of valley cell (i, j), or None outside the valley."""
    x, z = WEST[0] + P(WEST_CELL) * (i + 0.5), WEST[1] + P(WEST_CELL) * (j + 0.5)
    lawn_x, lawn_z0, lawn_z1 = WEST_LAWN
    if x >= lawn_x:
        return 0 if lawn_z0 <= z < lawn_z1 else None
    # each terrace's edge zigzags a cell either way, row by row, like a broken cliff
    edges = [e + P(WEST_CELL) * (hashed(j, k, 21) % 3 - 1) for k, e in enumerate(TERRACE_X)]
    if x >= edges[0]:
        return 0 if 195 <= z < 380 else None
    if x >= edges[2]:
        if not 236 <= z < 336:
            return None
        return 1 if x >= edges[1] else 2
    if x >= -380 and 236 <= z < 450:
        return LABYRINTH_LEVEL
    return None


def west_cells():
    """{(i, j): (level, ground)} for every cell with ground: the valley's floors and its rims.
    Cells under the labyrinth are left out; it lays its own floors. The ground follows a smooth
    wash from the lawn by the aqueduct to barren earth by the labyrinth, so its patches have
    soft shapes."""
    ni, nj = int((WEST[2] - WEST[0]) / P(WEST_CELL)), int((WEST[3] - WEST[1]) / P(WEST_CELL))
    floors = {(i, j): west_level(i, j) for i in range(ni) for j in range(nj)}
    floors = {c: lv for c, lv in floors.items() if lv is not None}
    lx0, lz0, lx1, lz1 = labyrinth_rect()
    cells = {}
    for i in range(ni):
        for j in range(nj):
            x, z = WEST[0] + P(WEST_CELL) * (i + 0.5), WEST[1] + P(WEST_CELL) * (j + 0.5)
            if lx0 <= x < lx1 and lz0 <= z < lz1:
                continue
            level = floors.get((i, j))
            rim = False
            if level is None:
                if x >= WEST_LAWN[0]:
                    continue
                near = [floors[(i + a, j + b)] for a in range(-2, 3) for b in range(-2, 3)
                        if (i + a, j + b) in floors and WEST[0] + P(WEST_CELL) * (i + a + 0.5) < WEST_LAWN[0]]
                if not near:
                    continue
                level, rim = min(near) - RIM_RISE, True
            lush = ((x - TERRACE_X[2]) / (WEST_LAWN[0] - TERRACE_X[2]) + 0.22 * math.sin(z * 0.06 + 0.8)
                    + 0.15 * math.sin(x * 0.08 + z * 0.045 + 2.1))
            if not rim and path_distance(x, z) < WEST_PATH_HALF:
                ground = "dirt"
            elif x >= WEST_LAWN[0] or lush > 0.95:
                ground = "lawn"
            elif lush > 0.5:
                ground = "dry"
            else:
                ground = "barren"
            cells[(i, j)] = (level, ground)
    return cells


def build_west():
    """The valley's ground (tops, on Ground) and its cliffs (faces, on Buildings, so walkers
    behind them show as silhouettes)."""
    ground = model("Lobby_WestGround")
    cliffs = model("Lobby_WestCliffs")
    cells = west_cells()
    lx0, lz0, lx1, lz1 = labyrinth_rect()
    s = P(WEST_CELL)

    def y_of(level):
        return -P(TERRACE_DROP * level)

    # tops, blended where grounds meet on one level
    oi, oj = int(round(WEST[0] / GROUND_CELL)), int(round(WEST[1] / GROUND_CELL))
    paint_ground(ground, {(i + oi, j + oj): (g, y_of(level)) for (i, j), (level, g) in cells.items()}, lobby_ground)

    # faces: from each cell down to a lower neighbour, or down past the rims where it has none
    for (i, j), (level, _) in cells.items():
        x0, z0, top = WEST[0] + s * i, WEST[1] + s * j, y_of(level)
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nb = cells.get((i + di, j + dj))
            nx, nz = x0 + s * (di + 0.5), z0 + s * (dj + 0.5)
            if nb is None:
                if nx >= WEST[2] or (lx0 <= nx < lx1 and lz0 <= nz < lz1):
                    continue                                    # the agora, or the labyrinth's own walls
                bottom = top - P(SKIRT)
            elif y_of(nb[0]) < top - 1e-6:
                bottom = y_of(nb[0])
            else:
                continue
            h = int(round((top - bottom) / PX))
            v = int(round(bottom / PX)) % 32
            if di == 1:
                cliffs.area((x0 + s, bottom, z0), Z, Y, WEST_CELL, h, "cliff_rock", phase=(WEST_CELL * j % 32, v))
            elif di == -1:
                cliffs.area((x0, bottom, z0 + s), NZ, Y, WEST_CELL, h, "cliff_rock", phase=(WEST_CELL * j % 32, v))
            elif dj == 1:
                cliffs.area((x0 + s, bottom, z0 + s), NX, Y, WEST_CELL, h, "cliff_rock", phase=(WEST_CELL * i % 32, v))
            else:
                cliffs.area((x0, bottom, z0), X, Y, WEST_CELL, h, "cliff_rock", phase=(WEST_CELL * i % 32, v))


# --------------------------------------------------------------------------
# Knossos ruins: red columns that widen upward on black bases, under black cushion capitals.

def frustum(m, base, axis, length_px, r0, r1, region="minoan_shaft", sides=SIDES, jag=None):
    """A tapered column of `sides` faces from base along axis (a unit vector): radius r0 px at the
    base, r1 at the far end, in lengths of up to 32 px. Each face shows a 4 px slice of the region.
    jag gives each corner's extra length at the far end (px), for a broken top."""
    rx, ry, rw, rh = REG[region]
    e1 = norm(cross(axis, Z if abs(axis[2]) < 0.9 else X))
    e2 = cross(axis, e1)

    def corner(k, t_px, extra=0.0):
        a = 2 * math.pi * k / sides
        r = P(r0 + (r1 - r0) * min(t_px / length_px, 1.0))
        return add(base, mul(axis, P(t_px + extra)), mul(e1, r * math.cos(a)), mul(e2, r * math.sin(a)))

    cuts = list(range(0, length_px, 32)) + [length_px]
    for k in range(sides):
        u0 = rx + (4 * k) % rw
        mid = 2 * math.pi * (k + 0.5) / sides
        out = add(mul(e1, math.cos(mid)), mul(e2, math.sin(mid)))
        for a, b in zip(cuts, cuts[1:]):
            last = b == length_px and jag is not None
            ja, jb = (jag[k], jag[(k + 1) % sides]) if last else (0.0, 0.0)
            seg = b - a
            pts = [corner(k, a), corner(k, b, ja), corner(k + 1, b, jb), corner(k + 1, a)]
            top = ry + rh - seg - int(round(max(ja, jb)))
            m.poly(pts, [uv(u0, ry + rh), uv(u0, max(top, ry)), uv(u0 + 4, max(top, ry)), uv(u0 + 4, ry + rh)], facing=out)
    tx, ty = texel(region, "b33831")
    cyc = [uv(tx, ty), uv(tx + 1, ty), uv(tx + 1, ty + 1), uv(tx, ty + 1)]
    far = [corner(k, length_px, jag[k] if jag else 0.0) for k in range(sides)]
    centre = add(base, mul(axis, P(length_px + (sum(jag) / sides if jag else 0.0))))
    for k in range(sides):                                          # the far end, as a fan
        m.poly([centre, far[k], far[(k + 1) % sides]], cyc[:3], facing=axis)
    near = [corner(k, 0) for k in range(sides)]
    m.poly(near, [cyc[k % 4] for k in range(sides)], facing=mul(axis, -1))


def minoan_column(m, cx, cz, y0, shaft_px, capital=True, jag=None):
    """A Knossos column standing at (cx, cz) on y0: a black base, a red shaft widening upward,
    and (unless broken) a black cushion capital under a square abacus."""
    cap = REG["minoan_capital"]
    dark, lit = texel("minoan_capital", tex.INK), texel("minoan_capital", "625565")
    drum(m, (cx, cz), y0, 3, 4, "minoan_capital")
    annulus(m, (cx, cz), y0 + P(3), face_radius(4), 0, lit, True)
    frustum(m, (cx, y0 + P(3), cz), Y, shaft_px, 4.0, 5.5, jag=jag)
    if not capital:
        return
    top = y0 + P(3 + shaft_px)
    drum(m, (cx, cz), top, 5, 5, "minoan_capital")
    annulus(m, (cx, cz), top, face_radius(5), P(5.5), dark, False)
    m.box((cx - P(9), top + P(5), cz - P(9)), (18, 3, 18),
          {f: (cap[0], cap[1], 16, 3) for f in ("front", "back", "left", "right")} | {"top": "minoan_capital", "bottom": "minoan_capital"})
    annulus(m, (cx, cz), top + P(5), face_radius(5), 0, dark, True)


MINOAN_COLUMN = 52                      # shaft px of a whole column: 22 units with base and capital
BROKEN_JAG = (3, 1, 0, 2, 4, 5, 3, 1, 0, 2)


def build_minoan_ruins():
    whole = model("Lobby_MinoanColumn")
    minoan_column(whole, 0.0, 0.0, 0.0, MINOAN_COLUMN)
    broken = model("Lobby_MinoanColumnBroken")
    minoan_column(broken, 0.0, 0.0, 0.0, 22, capital=False, jag=BROKEN_JAG)
    # fallen: the shaft lies along x on the ground, its capital rolled off beside it
    fallen = model("Lobby_MinoanColumnFallen")
    frustum(fallen, (-P(20), P(5), 0.0), X, 40, 4.0, 5.5, jag=BROKEN_JAG)
    cap = REG["minoan_capital"]
    fallen.box((P(26), 0.0, -P(9)), (18, 3, 18),
               {f: (cap[0], cap[1], 16, 3) for f in ("front", "back", "left", "right")} | {"top": "minoan_capital"})
    drum(fallen, (P(35), 0.0), P(3), 5, 5, "minoan_capital")
    annulus(fallen, (P(35), 0.0), P(8), face_radius(5), 0, texel("minoan_capital", "625565"), True)
    # sandstone blocks tumbled from the walls
    blocks = model("Lobby_RuinBlocks")
    sand = {f: "sandstone_wall" for f in ("front", "back", "left", "right", "top")}
    blocks.box((-P(14), 0.0, -P(8)), (24, 12, 16), sand)
    blocks.box((P(12), 0.0, -P(2)), (12, 8, 12), sand)
    blocks.box((-P(8), P(12), -P(4)), (12, 8, 10), sand)
    # a boulder: a block of the valley's rock with a smaller one on top
    boulder = model("Lobby_Boulder")
    rock = {f: "cliff_rock" for f in ("front", "back", "left", "right")}
    boulder.box((-P(12), 0.0, -P(10)), (24, 12, 20), dict(rock, top="barren_ground"))
    boulder.box((-P(7), P(12), -P(6)), (14, 7, 12), dict(rock, top="barren_ground"))
    # a tuft of dry grass: its sprite with thickness, turned every way where it is placed
    tuft = model("Lobby_DryTuft")
    solid(tuft, (-P(8), 0.0, 0.0), X, Y, "dry_tuft")


# --------------------------------------------------------------------------
# The entrance to the labyrinth. Pixels from the middle of the forecourt's front edge on the
# basin floor: x across, y up, z back. A paved forecourt with the maze mosaic; flights either
# side up to the terrace, where porches of red columns front two wings painted with leaping
# bulls; between the flights a stair down to the door under the double-axe lintel, in a tall
# central block crowned with the horns of consecration.

LAB_COURT = 96                          # depth of the forecourt
LAB_TERRACE = 32                        # height of the terrace the flights climb to
LAB_STAIR = (40, 88)                    # x range of each flight (mirrored)
LAB_TRENCH = 32                         # half the width of the stair down to the door
LAB_DOWN = 24                           # how far it goes down
LAB_DOOR = (20, 40)                     # the doorway's half width and height
LAB_BLOCK = (40, 176, 128)              # the central block: half width, front z, top y
LAB_PORCH = (160, 200, 96, 120)         # porch front z, wing wall z, porch ceiling y, wing roof y
LAB_COLUMNS = (50, 68, 86)
RED_BAND = ("horns_of_consecration", (4, 11, 24, 4))    # light, red, red, dark rows of the horns' plinth


def _red_band(face, i0, j0, width, relief=1):
    region, (cx, cy, cw, ch) = RED_BAND
    for x in range(i0, i0 + width, cw):
        face.put(x, j0, region, crop=(cx, cy, min(cw, i0 + width - x), ch), relief=relief)


def _window_depth(x, y):
    return -3 if 5 <= x <= 10 and 5 <= y <= 11 else 1


def build_labyrinth():
    lab = model("Lobby_Labyrinth")
    floor = model("Lobby_LabyrinthFloor")
    stairs = model("Lobby_LabyrinthStairs")
    ramps = model("Lobby_LabyrinthRamps")
    W2 = LABYRINTH_W // 2
    court, terrace, down = LAB_COURT, LAB_TERRACE, LAB_DOWN
    bx, bz, btop = LAB_BLOCK
    pz, wz, ceil, roof = LAB_PORCH
    s0, s1 = LAB_STAIR
    t = LAB_TRENCH

    def L(x, y, z):
        return (P(x), P(y), P(z))

    def red_top(m, x0, z0, x1, z1, y):
        tx, ty = texel("minoan_shaft", "ea4f36")
        m.poly([L(x0, y, z0), L(x0, y, z1), L(x1, y, z1), L(x1, y, z0)],
               [uv(tx, ty), uv(tx, ty + 1), uv(tx + 1, ty + 1), uv(tx + 1, ty)], facing=Y)

    # the forecourt: paving with the maze mosaic in the middle of it
    court_face = Relief()
    court_face.tile(0, 0, LABYRINTH_W, court, "sandstone_paving")
    rx, rz, rr = LABYRINTH_RING
    court_face.put(W2 + rx - 32, rz - 32, "labyrinth_mosaic", relief=0)
    floor.relief(L(-W2, 0, 0), X, Z, court_face)

    # the flights up to the terrace, either side; seen only, walked on a hidden slope
    pav = REG["sandstone_paving"]
    corners = [uv(pav[0], pav[1] + 32), uv(pav[0], pav[1]), uv(pav[0] + 32, pav[1]), uv(pav[0] + 32, pav[1] + 32)]
    steps = 8
    rise, tread = terrace // steps, 8
    for side in (-1, 1):
        x0, x1 = sorted((side * s0, side * s1))
        for k in range(steps):
            stairs.area(L(x0, rise * k, court + tread * k), X, Y, x1 - x0, rise, "sandstone_steps", phase=(0, 8))
            stairs.area(L(x0, rise * (k + 1), court + tread * k), X, Z, x1 - x0, tread, "sandstone_paving",
                        phase=(0, tread * k % 32))
        za, zb, zc = P(court - tread), P(court + steps * tread - tread), P(court + steps * tread)
        ya, yb = 0.0, P(terrace)
        ramps.poly([(P(x0), ya, za), (P(x0), yb, zb), (P(x1), yb, zb), (P(x1), ya, za)], corners, facing=Y)
        ramps.poly([(P(x0), yb, zb), (P(x0), yb, zc), (P(x1), yb, zc), (P(x1), yb, zb)], corners, facing=Y)
    # the stair down to the door, between the flights
    fall = down // steps
    run = steps * tread
    for k in range(steps):
        stairs.area(L(-t, -fall * (k + 1), court + tread * k), X, Y, 2 * t, fall, "sandstone_steps", phase=(0, 9))
        stairs.area(L(-t, -fall * (k + 1), court + tread * k), X, Z, 2 * t, tread, "sandstone_paving",
                    phase=(0, tread * k % 32))
    ramps.poly([L(-t, 0, court), L(-t, -down, court + run), L(t, -down, court + run), L(t, 0, court)], corners, facing=Y)
    dw, dh = LAB_DOOR
    floor.area(L(-t, -down, court + run), X, Z, 2 * t, bz - court - run, "sandstone_paving")
    floor.area(L(-dw, -down, bz), X, Z, 2 * dw, 16, "sandstone_paving")

    # cheek walls between the flights and the stair down, and parapets outside the flights
    sand = {f: "sandstone_wall" for f in ("front", "back", "left", "right")}
    for side in (-1, 1):
        x0 = t if side > 0 else -s0
        lab.box(L(x0, -down, court), (s0 - t, terrace + 8 + down, bz - court), {f: "sandstone_wall" for f in ("front", "left", "right")})
        red_top(lab, x0, court, x0 + s0 - t, bz, terrace + 8)
        x0 = s1 if side > 0 else -W2
        lab.box(L(x0, -8, court), (W2 - s1, terrace + 16, pz - court), sand)
        red_top(lab, x0, court, x0 + W2 - s1, pz, terrace + 8)

    # the terrace's rocky base, round its sides and back
    # (beside the flights the parapets' own faces are the sides)
    lab.area(L(W2, -16, LAB_PORCH[0]), Z, Y, LABYRINTH_D - LAB_PORCH[0], terrace + 16, "cliff_rock")
    lab.area(L(-W2, -16, LABYRINTH_D), NZ, Y, LABYRINTH_D - LAB_PORCH[0], terrace + 16, "cliff_rock")
    lab.area(L(W2, -16, LABYRINTH_D), NX, Y, LABYRINTH_W, terrace + 16, "cliff_rock")

    # the central block: door, lintel, red band, three windows, the spiral frieze, a coping
    width, height = 2 * bx, btop + down
    face = Relief()
    face.tile(0, 0, width, height, "sandstone_wall")
    for i in range(bx - dw, bx + dw):
        for j in range(dh):
            face.cells.pop((i, j), None)
    for i0 in (bx - dw - 8, bx + dw):                               # red door posts
        face.tile(i0, 0, 8, dh, "minoan_shaft", relief=2)
    face.put(bx - 32, dh, "labrys_lintel", relief=1)
    _red_band(face, 0, down + terrace, width)
    for i0 in (bx - 28, bx - 8, bx + 12):
        face.put(i0, 96, "minoan_window", relief=_window_depth)
    face.tile(0, height - 28, width, 16, "minoan_frieze", relief=1)
    _red_band(face, 0, height - 12, width, relief=2)
    lab.relief(L(-bx, -down, bz), X, Y, face, (MITRE, MITRE), through=16)
    # behind the doorway, a leaping bull on the end of the passage
    lab.area(L(-dw, -down, bz + 16), X, Y, 2 * dw, 8, "sandstone_wall")
    fx, fy, fw, fh = REG["bull_fresco"]
    lab.quad(L(-dw, -down + 8, bz + 16), mul(X, P(2 * dw)), mul(Y, P(dh - 8)), (fx + 4, fy, 2 * dw, fh))
    for x, d in ((bx, Z), (-bx, NZ)):                                # sides, back and roof
        lab.area(L(x, terrace, bz if d == Z else LABYRINTH_D), d, Y, LABYRINTH_D - bz, btop - terrace, "sandstone_wall")
    lab.area(L(bx, terrace, LABYRINTH_D), NX, Y, width, btop - terrace, "sandstone_wall")
    lab.area(L(-bx, btop, bz), X, Z, width, LABYRINTH_D - bz, "sandstone_paving")
    solid(lab, L(-16, btop, bz + 12), X, Y, "horns_of_consecration", depth=3)
    for x in (-bx, bx - 10):                                          # corner merlons
        for z in (bz, LABYRINTH_D - 10):
            lab.box(L(x, btop, z), (10, 6, 10), {f: "sandstone_wall" for f in ("front", "back", "left", "right", "top")})

    # the wings: porch roofs on red columns, fresco walls behind them
    for side in (-1, 1):
        xa, xb = sorted((side * bx, side * W2))
        span = xb - xa
        wall = Relief()
        wall.tile(0, 0, span, ceil - terrace, "sandstone_wall")
        _red_band(wall, 0, 0, span)
        wall.put((span - 48) // 2, 10, "bull_fresco", relief=0)
        lab.relief(L(xa, terrace, wz), X, Y, wall, (None, None))
        beam = Relief()
        beam.tile(0, 0, span, roof - ceil, "sandstone_wall")
        for x in range(0, span, 16):
            beam.put(x, 0, "minoan_capital", crop=(0, 12, min(16, span - x), 4), relief=1)
        beam.tile(0, 4, span, 16, "minoan_frieze", relief=1)
        _red_band(beam, 0, 20, span, relief=2)
        lab.relief(L(xa, ceil, pz), X, Y, beam, (None, None))
        lab.area(L(xa, ceil, wz), X, NZ, span, wz - pz, "sandstone_paving")              # porch ceiling
        if side > 0:                                                                     # the slab's end
            lab.area(L(xa, ceil, bz), NZ, Y, bz - pz, roof - ceil, "sandstone_wall")    # by the central block
        else:
            lab.area(L(xb, ceil, pz), Z, Y, bz - pz, roof - ceil, "sandstone_wall")
        lab.area(L(xa, roof, pz), X, Z, span, LABYRINTH_D - pz, "sandstone_paving")     # roof
        outer = xb if side > 0 else xa
        d = Z if side > 0 else NZ
        z_start = pz if side > 0 else LABYRINTH_D
        lab.area(L(outer, ceil, z_start), d, Y, LABYRINTH_D - pz, roof - ceil, "sandstone_wall")
        lab.area(L(outer, terrace, wz if side > 0 else LABYRINTH_D), d, Y, LABYRINTH_D - wz, ceil - terrace, "sandstone_wall")
        lab.area(L(xb, terrace, LABYRINTH_D), NX, Y, span, roof - terrace, "sandstone_wall")
        floor.area(L(xa, terrace, pz), X, Z, span, wz - pz, "sandstone_paving")
        for x in LAB_COLUMNS:
            minoan_column(lab, P(side * x), P(pz + 14), P(terrace), ceil - terrace - 3 - 5 - 3)
        for z in (pz, LABYRINTH_D - 10):
            lab.box(L(xb - 10 if side > 0 else xa, roof, z), (10, 6, 10),
                    {f: "sandstone_wall" for f in ("front", "back", "left", "right", "top")})


def labyrinth_ring_at():
    """World x, z of the labyrinth's party ring, and the floor height under it."""
    rx, rz, _ = LABYRINTH_RING
    return LABYRINTH_AT[0] + P(rx), LABYRINTH_AT[1] + P(rz), -P(TERRACE_DROP * LABYRINTH_LEVEL)


# --------------------------------------------------------------------------
# Party rings: a glowing line on the floor round the spot where players stand together, at the
# labyrinth's mosaic and before the colosseum's golden gate. The line's texels are drawn by an
# emissive copy of the scenery material, so they glow at night too; HubGatherRing pulses them.

GATHER_RINGS = {"Lobby_GatherRing": LABYRINTH_RING[2], "Lobby_GatherRingSmall": 32}
GATHER_LIFT = 0.04                      # over the floor, clear of it


def build_gather_rings():
    gx, gy, gw, gh = REG["gather_glow"]
    rows = (gy + 1, gy + 7, gy + 13)                                # teal edge, white core, light inner edge
    for name, r in GATHER_RINGS.items():
        m = model(name)
        for j in range(-r, r):
            i = -r
            while i < r:
                d = math.hypot(i + 0.5, j + 0.5)
                band = int(r - d) if r - 3 < d <= r else None
                if band is None:
                    i += 1
                    continue
                n = 1
                while i + n < r and n < gw:
                    dn = math.hypot(i + n + 0.5, j + 0.5)
                    if not (r - 3 < dn <= r and int(r - dn) == band):
                        break
                    n += 1
                ty = rows[band]
                m.poly([(P(i), GATHER_LIFT, P(j)), (P(i), GATHER_LIFT, P(j + 1)), (P(i + n), GATHER_LIFT, P(j + 1)),
                        (P(i + n), GATHER_LIFT, P(j))],
                       [uv(gx, ty + 1), uv(gx, ty), uv(gx + n, ty), uv(gx + n, ty + 1)], facing=Y)
                i += n


# --------------------------------------------------------------------------
# The east way: paving from the agora's east gap, past the turned market hall (whose own floor
# stands 2 px over it), to the foot of the acropolis stairs, with a verge of grass round its
# open sides.

EAST_WALK = (125.0, 265.0, 275.0, 400.0)        # world x0, z0, x1, z1 of the paving
# Lawn under the rest of the acropolis's front wall, either side of the walk's far end. The user
# moved the acropolis by hand (2026-11-22): x 199.5, front wall at z 399.8, wings x 79.5 to 319.5.
ACRO_FOOT = (75.0, 365.0, 320.0, EAST_WALK[3])  # world x0, z0, x1, z1


def build_east_walk():
    m = model("Lobby_EastWalk")
    x0, z0, x1, z1 = EAST_WALK
    cells = ground_cells(PLAZA[2] + 10, z0 - 10, x1 + 10, z1)
    cells.update(ground_cells(*ACRO_FOOT))
    paint_ground(m, cells, lobby_ground)


# Fountain heights in pixels above the plaza: basin floor, water line, and the upper bowl's
# underside, lip and spill line.
FOUNTAIN_FLOOR = 4
FOUNTAIN_WATER = 12
FOUNTAIN_BOWL = 50
FOUNTAIN_LIP = 55
FOUNTAIN_SPILL = 53
# Half the upper bowl's width; a stream falls from the middle of each side, just outside it.
FOUNTAIN_BOWL_HALF = 20
FOUNTAIN_STREAM = 12


def build_fountain():
    """20 unit square basin: rim walls in relief with a coping, a closed basin (inner walls down
    to a mosaic floor under the water) and a column carrying an upper bowl that spills on all
    four sides. The water and the falls are their own models, on Loomville's water materials."""
    m = model("Lobby_Fountain")
    s, h, t = 64, 16, 4
    x0, x1 = -P(s // 2), P(s // 2)
    for o, ux in (((x0, 0, x0), X), ((x1, 0, x1), NX), ((x0, 0, x1), NZ), ((x1, 0, x0), Z)):
        rim = Relief()
        rim.tile(0, 0, s, h, "fountain_rim")
        m.relief(o, ux, Y, rim, (MITRE, MITRE))
    a0, a1 = x0 + P(t), x1 - P(t)
    rx, ry = REG["fountain_rim"][0], REG["fountain_rim"][1]
    # inner walls from the rim's top down to the basin floor: the rim's own panels and base
    inner = (rx, ry + FOUNTAIN_FLOOR, 32, h - FOUNTAIN_FLOOR)
    fy = P(FOUNTAIN_FLOOR)
    for o, ux in (((a1, fy, a0), NX), ((a0, fy, a1), X), ((a1, fy, a1), NZ), ((a0, fy, a0), Z)):
        m.area(o, ux, Y, s - 2 * t, h - FOUNTAIN_FLOOR, inner)
    pav = REG["marble_paving"]
    strip = (pav[0], pav[1], 32, t)
    for o, ux, uy, w in (((x0, P(h), x0), X, Z, s), ((x0, P(h), a1), X, Z, s),
                         ((a0, P(h), a0), Z, NX, s - 2 * t), ((a1, P(h), a1), NZ, X, s - 2 * t)):
        m.area(o, ux, uy, w, t, strip)
    m.area((a0, fy, a0), X, Z, s - 2 * t, s - 2 * t, "mosaic_floor")

    # the centrepiece: a stepped plinth just clear of the water, a column, and the upper bowl
    m.box((-P(16), fy, -P(16)), (32, FOUNTAIN_WATER + 2 - FOUNTAIN_FLOOR, 32),
          dict({f: "marble_steps" for f in ("front", "back", "left", "right")}, top="marble_paving"))
    round_column(m, 0.0, 0.0, P(FOUNTAIN_WATER + 2), FOUNTAIN_BOWL - FOUNTAIN_WATER - 2)
    b = FOUNTAIN_BOWL_HALF
    lip = FOUNTAIN_LIP - FOUNTAIN_BOWL
    # the bowl's sides show the rim's coping, whose blue line reads as water at the brim
    coping = ("fountain_rim", (0, REG["fountain_rim"][3] - lip))
    m.box((-P(b), P(FOUNTAIN_BOWL), -P(b)), (2 * b, lip, 2 * b),
          dict({f: coping for f in ("front", "back", "left", "right")}, bottom="marble_paving"))
    edge = 3
    for o, ux, uy, w in (((-P(b), P(FOUNTAIN_LIP), -P(b)), X, Z, 2 * b), ((-P(b), P(FOUNTAIN_LIP), P(b - edge)), X, Z, 2 * b),
                         ((-P(b - edge), P(FOUNTAIN_LIP), -P(b - edge)), Z, NX, 2 * (b - edge)),
                         ((P(b - edge), P(FOUNTAIN_LIP), P(b - edge)), NZ, X, 2 * (b - edge))):
        m.area(o, ux, uy, w, edge, strip)
    m.area((-P(b - edge), P(FOUNTAIN_LIP), -P(b - edge)), X, Z, 2 * (b - edge), 2 * (b - edge), "fountain_water")
    m.box((-P(4), P(FOUNTAIN_LIP), -P(4)), (8, 8, 8),
          {f: "gold_trim" for f in ("front", "back", "left", "right", "top")})

    # the basin's water: a grid fine enough for the wave shader to move, reaching a pixel under
    # the inner walls so the waves never open a gap. UVs repeat every 10 units like Loomville's
    # water tiles, and still land on whole atlas pixels.
    water = model("Lobby_FountainWater")
    lo, cells = a0 - PX, 8
    step = (a1 - a0 + 2 * PX) / cells
    wy = P(FOUNTAIN_WATER)
    for i in range(cells):
        for j in range(cells):
            xa, za = lo + step * i, lo + step * j
            xb, zb = xa + step, za + step
            water.poly([(xa, wy, za), (xa, wy, zb), (xb, wy, zb), (xb, wy, za)],
                       [(xa / 10, za / 10), (xa / 10, zb / 10), (xb / 10, zb / 10), (xb / 10, za / 10)], facing=Y)

    # the falls: a stream off the front and back of the bowl into the basin, narrow enough to
    # leave the column in view. The waterfall shader maps object x, y, so the prefab turns a
    # second copy for the sides.
    fall = model("Lobby_FountainFall")
    wr = REG["fountain_water"]
    half = FOUNTAIN_STREAM // 2
    for z in (-P(b) - 0.05, P(b) + 0.05):
        fall.quad((-P(half), wy, z), (P(2 * half), 0, 0), (0, P(FOUNTAIN_SPILL - FOUNTAIN_WATER), 0),
                  (wr[0], wr[1], 2 * half, 16))


def build_props():
    m = model("Lobby_Crate")
    m.box((-P(16), 0, -P(16)), (32, 32, 32), {f: "crate_side" for f in ("front", "back", "left", "right", "top")})
    m = model("Lobby_CrateSmall")
    m.box((-P(8), 0, -P(8)), (16, 16, 16), {f: "crate_top" for f in ("front", "back", "left", "right", "top")})
    m = model("Lobby_RopeCoil")
    m.image((-P(8), 0.02, -P(8)), X, Z, "rope_coil")
    squared(model("Lobby_Plinth"), "statue_plinth", top="marble_paving")
    m = model("Lobby_Bunting")
    rx, ry, rw, rh = REG["bunting"]
    for k in range(3):
        rect = (rx + 32 * (k % 2), ry, 32, rh)
        m.cloth((P(32 * k), 0, 0), X, Y, rect)
        m.cloth((P(32 * (k + 1)), 0, 0.01), NX, Y, rect, flip_u=True)
    m = model("Lobby_ArrivalsBoard")
    solid(m, (-P(24), P(12), 0.0), X, Y, "arrivals_board", depth=1)
    for x in (-P(20), P(16)):
        m.box((x, 0, P(1)), (4, 44, 4), {f: "dock_post" for f in ("front", "back", "left", "right")})
    m = model("Lobby_SignArch")
    for x in (-P(52), P(48)):
        m.box((x, 0, -P(2)), (4, 64, 4), {f: "dock_post" for f in ("front", "back", "left", "right")})
    solid(m, (-P(48), P(32), 0.0), X, Y, "docks_sign", depth=2)


# Props turned from their sprites (round, like Loomville's barrel) and props given their sprite's
# shape with thickness (like its signpost and anchor). None are billboards any more.
TURNED = {"Lobby_DockLamp": "dock_lamp", "Lobby_Bollard": "mooring_bollard",
          "Lobby_Barrel": "barrel", "Lobby_OlivePot": "olive_pot"}


def _statue_depth(region):
    """A statue is thick through the body and thin at the arms, on a solid block of a pedestal."""
    body = rounded(region, (0, 0, 32, 56), cap=5)
    return lambda x, y: 6 if y >= 56 else body(x, y)


SOLIDS = {
    "Lobby_StatueOrator": ("statue_orator", _statue_depth("statue_orator")),
    "Lobby_StatueChampion": ("statue_champion", _statue_depth("statue_champion")),
    "Lobby_Signpost": ("signpost", lambda x, y: 2 if 7 <= x <= 8 else 1),
    "Lobby_ArenaSign": ("arena_sign", 1),
    "Lobby_TournamentBoard": ("tournament_board", lambda x, y: 2 if (4 <= x <= 6 or 41 <= x <= 43) else 1),
    "Lobby_Bench": ("marble_bench", 4),
    "Lobby_Sacks": ("sacks", rounded("sacks", cap=3)),
    "Lobby_Anchor": ("anchor", 1),
}


def build_round_props():
    for name, region in TURNED.items():
        turned(model(name), region)
    amphora(model("Lobby_Amphora"))
    broken_column(model("Lobby_ColumnStump"))
    for name, (region, depth) in SOLIDS.items():
        solid(model(name), (-P(REG[region][2]) / 2, 0.0, 0.0), X, Y, region, depth=depth)
    # brazier: a turned bowl and stem on crossed tripod legs, its bowl empty for Unity's fire
    m = model("Lobby_Brazier")
    rx, ry = REG["brazier"][0], REG["brazier"][1]
    turned(m, "brazier", keep=lambda x, y: y <= 20, top_texel=(rx + 4, ry + 10))
    legs = (0, 21, 16, 11)
    solid(m, (-P(8), 0.0, 0.0), X, Y, "brazier", legs, depth=1)
    solid(m, (0.0, 0.0, -P(8)), Z, Y, "brazier", legs, depth=1)
    # pennant: a turned pole, and its flag as cloth on both sides so it still waves
    turned(model("Lobby_PennantPole"), "pennant_pole", keep=lambda x, y: x < 9)
    flag = model("Lobby_PennantFlag")
    rx, ry = REG["pennant_pole"][0], REG["pennant_pole"][1]
    rect = (rx + 9, ry + 4, 7, 10)
    flag.cloth((P(1), P(34), 0.0), X, Y, rect)
    flag.cloth((P(8), P(34), 0.01), NX, Y, rect, flip_u=True)


# Bazaar stalls: a painted counter with goods on it, four posts, a pitched striped canopy with
# a valance along each eave, a rug hung at the back and another down one side.
BAZAARS = {"Lobby_Bazaar_Spice": ("red", "spice", "bazaar_rug_a", "bazaar_rug_b"),
           "Lobby_Bazaar_Fruit": ("green", "fruit", "bazaar_rug_b", "bazaar_rug_a"),
           "Lobby_Bazaar_Rugs": ("purple", "rugs", "bazaar_rug_a", "bazaar_rug_b")}


def build_bazaars():
    for name, (colour, goods, back_rug, side_rug) in BAZAARS.items():
        m = model(name)
        counter = {f: "stall_counter" for f in ("front", "back", "left", "right")}
        counter["top"] = "dock_planks"
        m.box((-P(20), 0.0, -P(12)), (40, 12, 10), counter)
        post = {f: "dock_post" for f in ("front", "back", "left", "right", "top")}
        for x in (-P(21), P(18)):
            for z in (-P(13), P(10)):
                m.box((x, 0.0, z), (3, 34, 3), post)
        cloth = "canopy_" + colour
        eave_y, ridge_y, half, length = P(34), P(44), P(16), 48
        for side, along, start in ((-1, X, -P(24)), (1, NX, P(24))):
            eave = (start, eave_y, side * half)
            slope = math.dist(eave, (start, ridge_y, 0.0))
            n_px = int(round(slope / PX))
            roof_slab(m, eave, along, norm(sub((start, ridge_y, 0.0), eave)), length, n_px, slope / n_px,
                      thick=1, top=cloth, under=cloth)
            # the valance hangs from the eave, seen from outside and from under the canopy
            z = side * (half + 0.02)
            m.area((start, eave_y - P(16), z), along, Y, length, 16, "valance_" + colour)
            m.area((-start, eave_y - P(16), z - side * 0.02), mul(along, -1), Y, length, 16, "valance_" + colour)
        cx, cy = REG[cloth][0], REG[cloth][1]
        # the end cloths sit under the canopy's 1 px slab, not level with its top, which their
        # edges would show through
        below = P(1) * math.hypot(half, ridge_y - eave_y) / half
        for x, facing in ((-P(24), NX), (P(24), X)):
            tri = [(x, eave_y - below, -half), (x, eave_y - below, half), (x, ridge_y - below, 0.0)]
            uvs = [uv(cx, cy + 10), uv(cx + 32, cy + 10), uv(cx + 16, cy)]
            m.poly(tri, uvs, facing=facing)
            m.poly(tri, uvs, facing=mul(facing, -1))
        m.image((-P(16), P(4), P(11)), X, Y, back_rug, crop=(0, 0, 32, 30))
        m.image((P(16), P(4), P(11) + 0.02), NX, Y, back_rug, crop=(0, 0, 32, 30), flip_u=True)
        m.image((P(19.5), P(4), -P(12)), Z, Y, side_rug, crop=(4, 0, 24, 30))
        m.image((P(19.5) - 0.02, P(4), P(12)), NZ, Y, side_rug, crop=(4, 0, 24, 30), flip_u=True)
        top = P(12)
        if goods == "spice":
            for x, kind in ((-P(13), "spice_red"), (0.0, "spice_yellow"), (P(13), "spice_green")):
                turned(m, kind, (x, top, -P(7)))
            solid(m, (-P(36), 0.0, -P(5)), X, Y, "sacks", depth=rounded("sacks", cap=3))
        elif goods == "fruit":
            for x in (-P(13), 0.0, P(13)):
                turned(m, "fruit_basket", (x, top, -P(7)))
            m.box((P(22), 0.0, -P(14)), (12, 12, 12), {f: "crate_top" for f in ("front", "back", "left", "right", "top")})
        else:
            for x, rug_region in ((-P(12), back_rug), (P(2), side_rug)):
                rr = REG[rug_region]
                fold = (rr[0] + 4, rr[1] + 8, 12, 2)
                for level in range(3):
                    m.box((x - P(level), top + P(2 * level), -P(11) + P(level)), (12 - level, 2, 8 - level),
                          {f: fold for f in ("front", "back", "left", "right", "top")})
            for x in (P(26), P(32)):
                amphora(m, (x, 0.0, -P(6)))


# What stays a billboard: the banners. (The olive tree's leaves are one too, on its 3D trunk.)
BILLBOARDS = {
    "Lobby_BB_BannerRed": "banner_red", "Lobby_BB_BannerTeal": "banner_teal",
}

# Billboards that block movement: collision box (width, height, depth) in units and its layer.
BILLBOARD_SOLIDS = {}
# Prefabs that were billboards and are 3D now, under the names their instances move to.
RENAMED = {"Lobby_BB_Cypress": "Lobby_Cypress", "Lobby_BB_OliveTree": "Lobby_OliveTree", "Lobby_BB_Crane": "Lobby_Crane"}
# Prefabs whose instances the Harbor step removes: the flat water (Loomville's wave grid replaces
# it) and the sailboat billboards out at sea (a galley now waits at every berth).
RETIRED = ["Lobby_Water", "Lobby_BB_Sailboat"]
# Banners are free-hanging cloth with no collider: walkers pass through and push them aside.


def cloth_def(name, region, anchor, toward, mask, shift, wave, push=(0.0, 6.0, 0.0)):
    """A cloth material for Environment/ClothWindLit. anchor, toward and mask are pixels inside
    the region; the material carries them as atlas pixels (y down)."""
    rx, ry = REG[region][0], REG[region][1]
    return {"name": name,
            "anchor": [rx + anchor[0], ry + anchor[1], toward[0], toward[1]],
            "mask": [rx + mask[0], ry + mask[1], rx + mask[2], ry + mask[3]],
            "shift": [shift[0], shift[1], shift[2], PX],
            "wave": list(wave), "push": [push[0], push[1], push[2], 0.0]}


# Hanging cloth ripples sideways in whole texels; the pennant's flag is fixed at the pole and
# ripples up and down. Banners also part for walkers and flutter as they pass.
CLOTHS = [
    cloth_def("SocialLobby_Cloth_Bunting", "bunting", (0, 1), (0, 15), (0, 0, 64, 16), X, (2.5, 10, 1.0, 8)),
    cloth_def("SocialLobby_Cloth_BannerRed", "banner_red", (0, 3), (0, 45), (0, 3, 16, 48), X, (2.5, 16, 0.9, 0),
              push=(4.0, 6.0, 1.5)),
    cloth_def("SocialLobby_Cloth_BannerTeal", "banner_teal", (0, 3), (0, 45), (0, 3, 16, 48), X, (2.5, 16, 0.9, 0),
              push=(4.0, 6.0, 1.5)),
    cloth_def("SocialLobby_Cloth_Pennant", "pennant_pole", (9, 0), (7, 0), (9, 4, 16, 14), Y, (1.5, 6, 1.3, 0)),
    # olive leaves are rooted at the trunk and sway more toward the top, a row at a time; the long
    # wavelength keeps the crown moving together, and walkers do not disturb it
    cloth_def("SocialLobby_Cloth_OliveLeaves", "olive_tree", (24, OLIVE_LEAF_ROWS), (0, -OLIVE_LEAF_ROWS),
              (0, 0, 48, OLIVE_LEAF_ROWS), X, (1.6, 40, 0.5, 0), push=(0.0, 0.001, 0.0)),
    # the galley's sail hangs from its yard and ripples gently; nobody walks through it
    cloth_def("SocialLobby_Cloth_GalleySail", "galley_sail", (0, 2), (0, 43), (2, 3, 46, 46), X, (1.8, 24, 0.6, 0),
              push=(0.0, 0.001, 0.0)),
]
CLOTH_MATERIAL = {"Lobby_Bunting": "SocialLobby_Cloth_Bunting", "Lobby_BB_BannerRed": "SocialLobby_Cloth_BannerRed",
                  "Lobby_BB_BannerTeal": "SocialLobby_Cloth_BannerTeal", "Lobby_PennantFlag": "SocialLobby_Cloth_Pennant",
                  "Lobby_OliveLeaves": "SocialLobby_Cloth_OliveLeaves", "Lobby_GalleySail": "SocialLobby_Cloth_GalleySail"}

# The fountain uses Loomville's water: copies of its wave water and of the jungle waterfall's
# scrolling curtain, made by BuildSocialLobby.Prefabs. The basin is small and shallow, so its
# waves are a fraction of the harbour's; the falls keep the jungle's texel density and speed.
WATER_DIR = "Assets/Scripts/World/Environment/Runtime/Water/"
MATERIALS = [
    {"name": "SocialLobby_FountainWater", "template": WATER_DIR + "WaterWaves.mat",
     "floats": {"_WaveAmplitude": 0.06, "_WaveFrequency": 1.6, "_Wave2Amplitude": 0.05, "_Wave2Frequency": 2.6}},
    {"name": "SocialLobby_FountainFall", "template": WATER_DIR + "WaterfallScroll.mat", "floats": {}},
    # the party rings' line glows: the scenery material with the atlas as its emission too
    {"name": "SocialLobby_Glow", "template": "Assets/Sprites/World/SocialLobby/SocialLobby_Scenery.mat", "floats": {},
     "emission": 1.0},
]
PART_MATERIAL = dict(CLOTH_MATERIAL, Lobby_FountainWater="SocialLobby_FountainWater",
                     Lobby_FountainFall="SocialLobby_FountainFall",
                     **{name: "SocialLobby_Glow" for name in GATHER_RINGS})


def build_billboards():
    """Upright quads, pivot at the bottom centre, facing -z; SpriteBillboard turns them to the camera.
    Cloth billboards are built a texel at a time so they can wave, with a second side so a banner
    turned by hand in the Editor shows from behind too."""
    for name, region in BILLBOARDS.items():
        m = model(name)
        rw, rh = REG[region][2], REG[region][3]
        if name in CLOTH_MATERIAL:
            m.cloth((-P(rw) / 2, 0, 0), X, Y, REG[region])
            m.cloth((P(rw) / 2, 0, 0.01), NX, Y, REG[region], flip_u=True)
        else:
            m.image((-P(rw) / 2, 0, 0), X, Y, region)


# --------------------------------------------------------------------------
# Prefabs and placement

PREFABS = []
INSTANCES = []
TRIANGLES = {}
# Height of the olive leaves' pivot over the trunk's foot, set when the tree is built.
OLIVE_PIVOT = [0.0]


def prefab(name, parts, colliders=None, door=None):
    """door wires two of the parts as the leaves of a DoorController that opens for walkers."""
    PREFABS.append({"name": name, "parts": parts, "colliders": colliders or [], "door": door})


def part(model_name, layer, collider=True, billboard=False, offset=(0.0, 0.0, 0.0), rot=0.0, nested="",
         hidden=False, parent=""):
    """material is empty for the shared scenery material, else one from CLOTHS or MATERIALS.
    nested names a prefab the build makes on its own (the fountain's foam) to place instead of a model.
    hidden parts are colliders only (the slopes under the acropolis stairs). parent names another
    part to hang this one under (the crane's moving parts); its offset is then in that part's space."""
    return {"model": model_name, "layer": layer, "collider": collider, "billboard": billboard,
            "offset": [round(c, 5) for c in offset], "rotY": round(rot, 4),
            "material": PART_MATERIAL.get(model_name, ""), "prefab": nested, "hidden": hidden, "parent": parent}


def place(prefab_name, group, x, z, rot=0.0, y=0.0):
    """Places a prefab, and with it the fittings that hang on it (a house's sconce)."""
    INSTANCES.append({"prefab": prefab_name, "group": group,
                      "position": [round(x, 5), round(Y0 + y, 5), round(z, 5)], "rotY": rot})
    turn = math.radians(rot)
    for fitting in FITTINGS:
        if fitting["on"] == prefab_name:
            ox, oy, oz = fitting["offset"]
            place(fitting["prefab"], group, x + ox * math.cos(turn) + oz * math.sin(turn),
                  z - ox * math.sin(turn) + oz * math.cos(turn), rot=rot + fitting["rotY"], y=y + oy)


def yaw_for(d):
    """Y rotation that turns local +x onto direction d."""
    return math.degrees(math.atan2(d[0], d[2])) - 90.0


def define_prefabs():
    for name in ("Lobby_DockDeck", "Lobby_Road", "Lobby_Sidewalk", "Lobby_Grass", "Lobby_Plaza"):
        prefab(name, [part(name, "Ground")])
    for name in ("Lobby_DockSides", "Lobby_DockPosts", "Lobby_Station", "Lobby_House_A", "Lobby_House_B",
                 "Lobby_House_C", "Lobby_Aqueduct", "Lobby_Crate", "Lobby_CrateSmall", "Lobby_Plinth",
                 "Lobby_ArrivalsBoard", "Lobby_SignArch", "Lobby_Ferry"):
        prefab(name, [part(name, "Buildings")])
    # the crane's parts, each pivoting where it moves: the slew turns on the pedestal, the winch and
    # pulley on their axles; the rope (pivot at its top) and the load hang from the pulley
    wx, wy = CRANE_WINCH
    sx, sy = CRANE_SHEAVE
    hang = (P(sx + CRANE_SHEAVE_R), P(sy), 0.0)
    prefab("Lobby_Crane", [part("Lobby_CraneBase", "Buildings"),
                           part("Lobby_CraneSlew", "Buildings", offset=(0.0, P(CRANE_PEDESTAL), 0.0)),
                           part("Lobby_CraneWinch", "PartialOccluders", collider=False, offset=(P(wx), P(wy), 0.0),
                                parent="Lobby_CraneSlew"),
                           part("Lobby_CraneSheave", "PartialOccluders", collider=False, offset=(P(sx), P(sy), 0.0),
                                parent="Lobby_CraneSlew"),
                           part("Lobby_CraneRope", "PartialOccluders", collider=False, offset=hang, parent="Lobby_CraneSlew"),
                           part("Lobby_CraneLoad", "PartialOccluders", collider=False,
                                offset=add(hang, (0.0, -P(CRANE_ROPE), 0.0)), parent="Lobby_CraneSlew")])
    prefab("Lobby_Galley", [part("Lobby_Galley", "Buildings"),
                            part("Lobby_GalleySail", "PartialOccluders", collider=False, offset=galley_sail_offset(),
                                 rot=90.0)])
    prefab("Lobby_Temple", [part("Lobby_TemplePodium", "Ground"), part("Lobby_Temple", "Buildings")])
    prefab("Lobby_Stoa", [part("Lobby_Stoa", "Buildings"), part("Lobby_StoaFloor", "Ground")])
    for name in list(TURNED) + list(SOLIDS) + list(BAZAARS) + ["Lobby_Brazier", "Lobby_Amphora", "Lobby_ColumnStump"]:
        prefab(name, [part(name, "Buildings")])
    prefab("Lobby_Sconce", [part("Lobby_Sconce", "PartialOccluders", collider=False)])
    prefab("Lobby_Cypress", [part("Lobby_Cypress", "Trees")])
    prefab("Lobby_OliveTree", [part("Lobby_OliveTrunk", "Trees"),
                               part("Lobby_OliveLeaves", "Trees", collider=False, billboard=True,
                                    offset=(0.0, OLIVE_PIVOT[0], 0.0))])
    prefab("Lobby_Acropolis", [part("Lobby_AcropolisGround", "Ground"), part("Lobby_AcropolisWalls", "Buildings"),
                               part("Lobby_AcropolisStairs", "PartialOccluders", collider=False),
                               part("Lobby_AcropolisRamps", "Ground", hidden=True)])
    door_z = P(CELLA[1] + CELLA_WALL / 2.0)
    prefab("Lobby_Parthenon",
           [part("Lobby_Parthenon", "Buildings"), part("Lobby_ParthenonFloor", "Ground"),
            part("Lobby_ParthenonDoor_Left", "Buildings", offset=(-P(DOOR_W / 2), P(PARTHENON_STEPS), door_z)),
            part("Lobby_ParthenonDoor_Right", "Buildings", offset=(P(DOOR_W / 2), P(PARTHENON_STEPS), door_z))],
           # the leaves swing into the room when a walker comes within 14 units of the doorway
           door={"left": "Lobby_ParthenonDoor_Left", "right": "Lobby_ParthenonDoor_Right", "angle": -95.0,
                 "seconds": 1.2, "trigger": [0.0, 2.5, round(door_z, 5)], "radius": 14.0})
    prefab("Lobby_PennantPole", [part("Lobby_PennantPole", "Buildings"),
                                 part("Lobby_PennantFlag", "PartialOccluders", collider=False)])
    # foam and mist where each stream meets the basin, copied from the jungle waterfall's
    foam_y, foam_out = P(FOUNTAIN_WATER) + 0.1, P(FOUNTAIN_BOWL_HALF) + 0.3
    foam = [part("", "Water", collider=False, offset=(foam_out * sx, foam_y, foam_out * sz), rot=rot,
                 nested="Lobby_FountainFoam")
            for sx, sz, rot in ((0, -1, 0.0), (0, 1, 0.0), (-1, 0, 90.0), (1, 0, 90.0))]
    prefab("Lobby_Fountain", [part("Lobby_Fountain", "Buildings"),
                              part("Lobby_FountainWater", "Water", collider=False),
                              part("Lobby_FountainFall", "Water", collider=False),
                              part("Lobby_FountainFall", "Water", collider=False, rot=90.0)] + foam)
    prefab("Lobby_RopeCoil", [part("Lobby_RopeCoil", "PartialOccluders", collider=False)])
    # the west valley and the east way
    prefab("Lobby_WestGround", [part("Lobby_WestGround", "Ground")])
    prefab("Lobby_WestCliffs", [part("Lobby_WestCliffs", "Buildings")])
    prefab("Lobby_EastWalk", [part("Lobby_EastWalk", "Ground")])
    for name in ("Lobby_MinoanColumn", "Lobby_MinoanColumnBroken", "Lobby_MinoanColumnFallen", "Lobby_RuinBlocks",
                 "Lobby_Boulder"):
        prefab(name, [part(name, "Buildings")])
    prefab("Lobby_DryTuft", [part("Lobby_DryTuft", "PartialOccluders", collider=False)])
    prefab("Lobby_Labyrinth", [part("Lobby_Labyrinth", "Buildings"), part("Lobby_LabyrinthFloor", "Ground"),
                               part("Lobby_LabyrinthStairs", "PartialOccluders", collider=False),
                               part("Lobby_LabyrinthRamps", "Ground", hidden=True)])
    for name in GATHER_RINGS:
        prefab(name, [part(name, "PartialOccluders", collider=False)])
    prefab("Lobby_Bunting", [part("Lobby_Bunting", "PartialOccluders", collider=False)])

    parts = [part("Lobby_Colosseum", "Buildings"),
             part("Lobby_ArenaFloor", "Ground", offset=(-ROAD_X, 0, -COLOSSEUM_Z))]
    for k in GATE_FACES:
        o, d, n = face_frame(k)
        centre = add(o, mul(d, P(48)), mul(n, -P(8)))
        yaw = yaw_for(d)
        parts.append(part("Lobby_GoldenGate_Left", "Buildings", offset=add(centre, mul(d, -P(32))), rot=yaw))
        parts.append(part("Lobby_GoldenGate_Right", "Buildings", offset=add(centre, mul(d, P(32))), rot=yaw))
        parts.append(part("Lobby_GateThreshold", "PartialOccluders", collider=False,
                          offset=add(o, mul(d, P(48)), mul(n, P(8)), (0, 0.01, 0)), rot=yaw))
    prefab("Lobby_Colosseum", parts)

    for name in BILLBOARDS:
        cols = []
        if name in BILLBOARD_SOLIDS:
            sx, sy, sz, layer = BILLBOARD_SOLIDS[name]
            cols.append({"size": [sx, sy, sz], "center": [0, sy / 2, 0], "layer": layer})
        prefab(name, [part(name, "PartialOccluders", collider=False, billboard=True)], cols)


def layout():
    # harbour and docks
    place("Lobby_DockDeck", "Docks", 0, 0)
    place("Lobby_DockSides", "Docks", 0, 0)
    place("Lobby_DockPosts", "Docks", 0, 0)
    place("Lobby_Ferry", "Harbor", *FERRY_AT[:2], rot=FERRY_AT[2], y=WATER)
    place("Lobby_Station", "Station", -30, 12.5)
    place("Lobby_ArrivalsBoard", "Station", 18, 21)
    for x in (-48, -12.5, 1.25, 28):
        place("Lobby_DockLamp", "Docks", x, 1.5)
    for x in (-40, -20, 12, 22):
        place("Lobby_Bollard", "Docks", x, 1.25)
    place("Lobby_Bollard", "Docks", -8.5, -28)
    place("Lobby_Bollard", "Docks", -1.5, -28)
    place("Lobby_Crane", "Docks", 24, 6)
    place("Lobby_Crate", "Docks", 24, 27)
    place("Lobby_Crate", "Docks", 13.75, 27.5, rot=90)
    place("Lobby_CrateSmall", "Docks", 18.75, 25)
    place("Lobby_CrateSmall", "Docks", 18.75, 25, rot=15, y=P(16))
    place("Lobby_Barrel", "Docks", 27, 17)
    place("Lobby_Barrel", "Docks", 27, 12.5)
    place("Lobby_Sacks", "Docks", 8.75, 28)
    place("Lobby_Anchor", "Docks", -45, 7.5)
    place("Lobby_RopeCoil", "Docks", -36.25, 5)
    place("Lobby_RopeCoil", "Docks", 13.75, 3.75)
    place("Lobby_Signpost", "Docks", ROAD_X + 13.75, 31)

    # a galley at every berth, bollards to moor it, and lamps at the arms' ends
    for b in berths():
        place("Lobby_Galley", "Berths", *b["boat"], rot=b["rot"], y=WATER)
        lx, lz = b["ladder"]
        for dx in (-9.0, 9.0):
            place("Lobby_Bollard", "Berths", lx - 3.0 + dx, lz - b["side"] * 1.25)
    for north, south in ARMS:
        for x in ARM_X:
            place("Lobby_DockLamp", "Berths", x - math.copysign(1.5, x), (north + south) / 2.0)

    place("Lobby_Road", "Road", 0, 0)
    place("Lobby_Sidewalk", "Road", 0, 0)
    place("Lobby_Grass", "Road", 0, 0)

    # the road: buildings front the walkways, west side faces +x and east side -x
    west = [("Lobby_House_A", 52.5), ("Lobby_House_B", 75), ("Lobby_Temple", 105), ("Lobby_House_C", 137.5)]
    east = [("Lobby_House_B", 50), ("Lobby_Temple", 82.5), ("Lobby_House_A", 115), ("Lobby_House_C", 137.5)]
    for name, z in west:
        place(name, "Road", ROAD_X - 25, z, rot=-90)
    for name, z in east:
        place(name, "Road", ROAD_X + 25, z, rot=90)
    for z in (62.5, 95, 127.5):
        place("Lobby_Bunting", "Road", ROAD_X - 15, z, y=P(32))
        place("Lobby_PennantPole", "Road", ROAD_X - 15, z)
        place("Lobby_PennantPole", "Road", ROAD_X + 15, z)
    walkway = [(42.5, "Lobby_Cypress"), (57.5, "Lobby_Brazier"), (87.5, "Lobby_StatueOrator"),
               (112.5, "Lobby_Brazier"), (120, "Lobby_StatueChampion"), (150, "Lobby_Cypress")]
    for z, kind in walkway:
        place(kind, "Road", ROAD_X - 20, z, rot=-90)
        place(kind, "Road", ROAD_X + 20, z, rot=90)
    place("Lobby_Bench", "Road", ROAD_X + 20, 68.75, rot=90)
    place("Lobby_Amphora", "Road", ROAD_X - 20, 66.25)
    place("Lobby_OlivePot", "Road", ROAD_X - 20, 80)
    place("Lobby_OlivePot", "Road", ROAD_X + 20, 102.5)
    place("Lobby_ColumnStump", "Road", ROAD_X + 20, 132.5)
    for x, z in ((ROAD_X - 60, 40), (ROAD_X + 62.5, 45), (ROAD_X + 70, 95), (ROAD_X - 58, 145), (ROAD_X + 62.5, 140)):
        place("Lobby_OliveTree", "Road", x, z)
    for z in range(40, 151, 20):
        place("Lobby_Cypress", "Backdrop", ROAD_X + 85, z)

    # plaza: the fountain where the road arrives, then open paving up to the colosseum
    place("Lobby_Plaza", "Plaza", 0, 0)
    place("Lobby_Fountain", "Plaza", ROAD_X, 165)
    place("Lobby_TournamentBoard", "Plaza", ROAD_X + 32.5, 165)
    place("Lobby_ArenaSign", "Plaza", ROAD_X + 13.75, 152.5)
    for x in (ROAD_X - 13.75, ROAD_X + 13.75):
        place("Lobby_Brazier", "Plaza", x, 172.5)
    for x in (ROAD_X - 60, ROAD_X + 60):
        place("Lobby_Plinth", "Plaza", x, 170)
        place("Lobby_StatueChampion", "Plaza", x, 170, y=P(32))
    for x in (ROAD_X - 30, ROAD_X + 30):
        place("Lobby_Bench", "Plaza", x, 205)

    # colosseum at the far end, its one gateway facing back down the road
    gate_z = COLOSSEUM_Z - COL_APOTHEM
    place("Lobby_Colosseum", "Colosseum", ROAD_X, COLOSSEUM_Z)
    for side in (-1, 1):
        place("Lobby_Brazier", "Colosseum", ROAD_X + side * 13.75, gate_z - 5)
    for x, z in colosseum_banners():
        place("Lobby_BB_BannerRed" if x < ROAD_X + 0.01 else "Lobby_BB_BannerTeal", "Colosseum", x, z, y=BANNER_LIFT)

    # agora: market halls down both sides, fronts facing the square, with stalls and goods out front
    for z in (192.5, 240, 287.5, 335):
        place("Lobby_Stoa", "Agora", ROAD_X - 90, z, rot=-90)
        place("Lobby_Stoa", "Agora", ROAD_X + 90, z, rot=90)
    for side in (-1, 1):
        front = ROAD_X + side * 90
        for z, stall in ((215, "Lobby_Bazaar_Spice"), (310, "Lobby_Bazaar_Rugs")):
            place(stall, "Agora", front - side * 12.5, z + side * 6, rot=-90 * side)
        goods = [(180, "Lobby_Amphora"), (200, "Lobby_Sacks"), (230, "Lobby_Barrel"),
                 (252.5, "Lobby_OlivePot"), (277.5, "Lobby_Sacks"), (297.5, "Lobby_Amphora"),
                 (327.5, "Lobby_Barrel"), (345, "Lobby_OlivePot")]
        for z, kind in goods:
            place(kind, "Agora", front - side * 3.75, z if side < 0 else z + 2.5)
    place("Lobby_Bazaar_Fruit", "Agora", ROAD_X - 32.5, 162.5, rot=-90)
    place("Lobby_Bazaar_Spice", "Agora", ROAD_X + 55, 160, rot=90)

    # the bazaar: stalls in a ring round the arena, backs to its wall and fronts to the walkers,
    # leaving the approach to the golden gate open
    stalls = list(BAZAARS)
    for i, a in enumerate(BAZAAR_ANGLES):
        rad = math.radians(a)
        x, z = ROAD_X + BAZAAR_RADIUS * math.cos(rad), COLOSSEUM_Z + BAZAAR_RADIUS * math.sin(rad)
        place(stalls[i % len(stalls)], "Bazaar", x, z, rot=math.degrees(math.atan2(-math.cos(rad), -math.sin(rad))))

    # backdrop beyond the markets, and behind the colosseum either side of the acropolis stairs
    px0, pz0, px1, pz1 = PLAZA
    for z in range(165, 356, 19):
        place("Lobby_Cypress", "Backdrop", px0 - 5, z)
        place("Lobby_Cypress", "Backdrop", px1 + 5, z)
    for x in range(int(px0), int(px1) + 1, 22):
        if not ACRO_CLEAR[0] < x < ACRO_CLEAR[2]:
            place("Lobby_Cypress", "Backdrop", x, pz1 + 5)
    layout_acropolis()
    layout_west()
    layout_east()


def layout_west():
    """The west lawn, the aqueduct, the valley's ruins and the labyrinth's entrance."""
    def put(name, x, z, level=0, rot=0.0):
        place(name, "West", x, z, rot=rot, y=-P(TERRACE_DROP * level))

    put("Lobby_WestGround", 0, 0)
    put("Lobby_WestCliffs", 0, 0)
    put("Lobby_Aqueduct", *AQUEDUCT_AT, rot=270)
    lx, lz = LABYRINTH_AT
    put("Lobby_Labyrinth", lx, lz, LABYRINTH_LEVEL)
    gx, gz, _ = labyrinth_ring_at()
    put("Lobby_GatherRing", gx, gz, LABYRINTH_LEVEL)
    for side in (-1, 1):                    # amphorae before the parapets and at the forecourt's corners
        put("Lobby_Amphora", lx + side * P(92), lz + P(84), LABYRINTH_LEVEL)
        put("Lobby_Amphora", lx + side * P(88), lz + P(8), LABYRINTH_LEVEL)
    # ruins beside the path, more of them and more broken the further down the valley
    ruins = [("Lobby_MinoanColumnBroken", -190, 273, 0, 0), ("Lobby_MinoanColumn", -196, 300, 0, 0),
             ("Lobby_MinoanColumn", -222, 272.5, 1, 0), ("Lobby_MinoanColumnBroken", -230, 300.5, 1, 40),
             ("Lobby_MinoanColumnFallen", -236, 318, 1, 25), ("Lobby_RuinBlocks", -214, 250, 1, 10),
             ("Lobby_MinoanColumnBroken", -258, 272, 2, 110), ("Lobby_MinoanColumnBroken", -266, 302, 2, 200),
             ("Lobby_MinoanColumnFallen", -272, 256, 2, 70), ("Lobby_RuinBlocks", -262, 323, 2, -15),
             # an avenue of columns up to the forecourt
             ("Lobby_MinoanColumnBroken", -339, 303, 3, 30), ("Lobby_MinoanColumnBroken", -311, 303, 3, 150),
             ("Lobby_MinoanColumn", -345, 322, 3, 0), ("Lobby_MinoanColumn", -317, 322, 3, 0),
             ("Lobby_MinoanColumnFallen", -300, 330, 3, 40), ("Lobby_RuinBlocks", -365, 300, 3, 20)]
    for name, x, z, level, rot in ruins:
        put(name, x, z, level, rot)
    for x, z, level in ((-238, 245, 1), (-252, 245, 2), (-370, 260, 3), (-300, 250, 3), (-372, 380, 3),
                        (-290, 395, 3)):
        put("Lobby_Boulder", x, z, level, hashed(int(x), int(z), 5) % 360)
    tufts = [(-182, 262, 0), (-199, 312, 0), (-212, 290, 1), (-226, 326, 1), (-240, 262, 1), (-250, 290, 2),
             (-276, 318, 2), (-280, 248, 2), (-350, 250, 3), (-310, 262, 3), (-292, 345, 3), (-370, 340, 3),
             (-365, 410, 3), (-296, 425, 3)]
    for x, z, level in tufts:
        put("Lobby_DryTuft", x, z, level, hashed(int(x), int(z), 6) % 90)
    # the lawn: cypresses along its open ends, olives on the grass
    for x in (-125, -142, -159):
        put("Lobby_Cypress", x, 160)
        put("Lobby_Cypress", x, 375)
    for x, z in ((-140, 205), (-155, 240), (-133, 352)):
        put("Lobby_OliveTree", x, z)


def layout_east():
    """Paving from the agora's east gap to the acropolis stairs, cypresses along its far side.
    The acropolis itself stands where the user moved it in the scene (see ACRO_FOOT), not where
    layout_acropolis puts it."""
    place("Lobby_EastWalk", "East", 0, 0)
    for z in range(270, 361, 18):
        place("Lobby_Cypress", "East", 280, z)
    for x in (150, 205, 255):
        place("Lobby_OliveTree", "East", x, 259)


# What the West step changes in a scene that already has scenery: the agora's east side is
# mirrored across the road onto the west, the old two-piece aqueduct and the trees in the west
# path's way go, and a party ring is laid before the golden gate, where the queue opens on entry.
WEST_STEP = {"mirrorX": ROAD_X, "mirrorGroups": ["Agora", "Bazaar"], "beyond": 40.0,
             "cleared": [{"prefabs": ["Lobby_Cypress"], "rect": [-116.0, AGORA_GAPS[0] - 2.0, -100.0, 322.0]}],
             "retired": ["Lobby_Aqueduct"], "groups": ["West", "East"],
             "gateRing": {"prefab": "Lobby_GatherRingSmall", "ahead": 11.0, "trigger": [20.0, 5.0, 20.0]}}


# Trees standing here are in the way of the acropolis and its approach: world x0, z0, x1, z1.
ACRO_CLEAR = (ROAD_X - P(ACRO_APRON), PLAZA[3], ROAD_X + P(ACRO_APRON), ACRO_Z + P(ACRO_DEPTH))

# The ferry lies along the dock's front west of the pier, its bow out to sea; the ferry the
# manifest placed before (beside the old finger pier) moves here.
FERRY_AT = (-42.0, -11.5, 180.0)
FERRY_WAS = (-12.5, Y0 + WATER - P(5), -30.0, -90.0)
# Loomville's water: its wave material on a WaterPatchGrid of 10 unit tiles, over the harbour.
HARBOR_WATER = {"origin": [-110.0, round(Y0 + WATER, 5), -150.0], "tiles": [22, 19], "tileSize": 1.0, "pixelScale": 10.0,
                "material": "Assets/Scripts/World/Environment/Runtime/Water/WaterWaves.mat"}


def layout_acropolis():
    """The acropolis, its temple, and what lines the way up: braziers on the walls beside every
    flight, statues at the foot and head of the stairs, cypresses and olives on the grass."""
    low, high = ACRO_TIER, 2 * ACRO_TIER

    def put(name, x, z, level=0, rot=0.0, lift=0):
        """x, z in pixels from the middle of the acropolis's front wall; level and lift in pixels."""
        place(name, "Acropolis", ROAD_X + P(x), ACRO_Z + P(z), rot=rot, y=P(level + lift))

    def statue(kind, x, z, level):
        put("Lobby_Plinth", x, z, level)
        put(kind, x, z, level, lift=32)

    put("Lobby_Acropolis", 0, 0)
    put("Lobby_Parthenon", 0, PARTHENON_Z, high)
    (l0, l1), (r0, r1) = ACRO_LOWER
    u0, u1 = ACRO_UPPER
    for z in (8, ACRO_RUN - 8):                                  # braziers beside the lower flights
        for x in (l0 - 10, l1 + 10, r0 - 10, r1 + 10):
            put("Lobby_Brazier", x, z, low)
    for z in (ACRO_MID_Z + 8, ACRO_TOP_Z - 8):                   # and the upper one
        for x in (u0 - 10, u1 + 10):
            put("Lobby_Brazier", x, z, high)
    for side in (-1, 1):
        orator, champion = ("Lobby_StatueOrator", "Lobby_StatueChampion")[::side]
        statue(orator, side * 184, -20, 0)                       # at the foot, either side of the flights
        statue(champion, side * 124, ACRO_MID_Z - 20, low)       # on the landing, beside the upper flight
        statue(orator, side * 124, ACRO_TOP_Z + 20, high)        # at the head of the stairs
        put("Lobby_Brazier", side * 64, PARTHENON_Z - 16, high)  # before the temple's steps
        put("Lobby_Bench", side * 40, ACRO_MID_Z - 10, low)
        put("Lobby_Cypress", side * 40, 36, low)                 # the garden between the flights
        for x in (208, 256, 304, 352):                           # lower terraces: cypresses in front,
            put("Lobby_Cypress", side * x, 24, low)
        for x in (232, 328):                                     # olives behind
            put("Lobby_OliveTree", side * x, 92, low)
        for x in (224, 288, 352):                                # upper terraces
            put("Lobby_Cypress", side * x, ACRO_MID_Z + 24, high)
        for z in (300, 396, 492, 588):                           # an avenue down each side of the temple
            put("Lobby_Cypress", side * 216, z, high)
        for x, z in ((312, 260), (344, 440)):
            put("Lobby_OliveTree", side * x, z, high)
        put("Lobby_Amphora", side * 172, PARTHENON_Z - 10, high)
        put("Lobby_OlivePot", side * 60, PARTHENON_Z + CELLA[1] - 12, high, lift=PARTHENON_STEPS)
        put("Lobby_ColumnStump", side * 296, 520, high)
    put("Lobby_OliveTree", 0, 30, low)


def main():
    os.makedirs(MODEL_DIR, exist_ok=True)
    build_dock()
    build_ferry()
    build_crane()
    build_galley()
    build_road()
    build_plaza()
    build_station()
    build_houses()
    build_temple()
    build_stoa()
    build_colosseum()
    build_gate_leaves()
    build_aqueduct()
    build_west()
    build_minoan_ruins()
    build_labyrinth()
    build_gather_rings()
    build_east_walk()
    build_fountain()
    build_props()
    build_round_props()
    build_bazaars()
    build_sconce()
    build_cypress()
    OLIVE_PIVOT[0] = build_olive_tree()
    build_acropolis()
    build_parthenon()
    build_billboards()
    define_prefabs()
    layout()
    for m in MODELS.values():
        TRIANGLES[m.name] = m.write(MODEL_DIR)
    tris = sum(TRIANGLES.values())
    write_text(os.path.join(MODEL_DIR, "material.mtl"),
               ["newmtl scenery", "Ka 1.000000 1.000000 1.000000", "Kd 1.000000 1.000000 1.000000",
                "Ks 0.000000 0.000000 0.000000", "Tr 0.000000", "illum 0", "Ns 0.000000",
                "map_Kd ../" + ATLAS, "map_d ../" + ATLAS])
    used = {p["model"] for pf in PREFABS for p in pf["parts"] if not p["prefab"]}
    assert not used - set(MODELS), used - set(MODELS)
    prefab_names = {pf["name"] for pf in PREFABS}
    assert all(i["prefab"] in prefab_names for i in INSTANCES)
    assert set(CLOTH_MATERIAL.values()) == {c["name"] for c in CLOTHS}
    assert set(PART_MATERIAL.values()) == {c["name"] for c in CLOTHS} | {mt["name"] for mt in MATERIALS}
    fittings = [dict(f, offset=[round(c, 5) for c in f["offset"]]) for f in FITTINGS]
    cleared = [{"prefabs": ["Lobby_Cypress", "Lobby_OliveTree"], "rect": [round(c, 5) for c in ACRO_CLEAR]}]
    harbor = {"retired": RETIRED, "water": HARBOR_WATER,
              "moved": [{"prefab": "Lobby_Ferry", "from": [FERRY_WAS[0], round(FERRY_WAS[1], 5), FERRY_WAS[2]],
                         "fromRotY": FERRY_WAS[3], "to": [FERRY_AT[0], round(Y0 + WATER, 5), FERRY_AT[1]],
                         "rotY": FERRY_AT[2]}],
              "berths": [[b["spawn"][0], Y0, b["spawn"][1]] for b in berths()]}
    # fires: where each burns on its piece (the foot of the flame), and how large, for BuildSocialLobby.Fires
    rim = max(pt[1] for pts, _, _ in MODELS["Lobby_Brazier"].faces for pt in pts)
    fx, fy = REG["flame"][:2]
    fires = {"frame": [fx, fy, 16, 32], "frames": tex.FIRE_FRAMES,
             "on": {"Lobby_Brazier": {"at": [0.0, round(rim - P(3), 5), 0.0], "scale": 1.0},
                    "Lobby_Sconce": {"at": [0.0, round(P(5) - P(1), 5), round(-P(7), 5)], "scale": 0.55}}}
    manifest = {"y0": Y0, "pixel": PX, "cloths": CLOTHS, "materials": MATERIALS, "prefabs": PREFABS, "fires": fires,
                "renamed": RENAMED, "fittings": fittings, "cleared": cleared, "harbor": harbor, "west": WEST_STEP,
                "instances": INSTANCES}
    write_text(MANIFEST, json.dumps(manifest, indent=1).splitlines())
    print("models=%d triangles=%d prefabs=%d instances=%d colosseum r=%.2f centre z=%.2f front z=%.2f" %
          (len(MODELS), tris, len(PREFABS), len(INSTANCES), COL_R, COLOSSEUM_Z, COLOSSEUM_Z - COL_APOTHEM))
    for name, count in sorted(TRIANGLES.items(), key=lambda kv: -kv[1])[:8]:
        print("  %s %d" % (name, count))


if __name__ == "__main__":
    main()
