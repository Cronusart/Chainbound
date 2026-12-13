#!/usr/bin/env python3
"""Draws Chainbound's combat move VFX as palette-exact pixel-art strips.

Each effect is a horizontal strip of equal cells, one cell per frame, written to
Assets/Sprites/Combat/VFX/<Folder>/<id>.png where <id> is vfx_<group>_<name>:

  Shared/          typeless hits, slashes, dash, projectile (group "shared")
  Types/<Type>/    one set per Chainling type: cast, aura, strike, projectile, impact,
                   impact_heavy, impact_multi (+ the converted legacy impact)
  Roles/           recipient side of utility moves: heal, buff, debuff, wall, barrier, armor,
                   apgain, apdrain, swap, cleanse, utility
  Signature/       one-off effects for specific moves (rail, cryo_ray, hammer, jackpot...) and the big
                   Mythic set (fx_mythic.py: fuel_surge, voltage_rush, leverage_up, chaos_strike,
                   data_scramble, bit_rot, viral_surge, jackpot_slots, all_in, finish_burn)
  Particles/       8x8 particle sheets for pixel ParticleSystem layers

Every opaque pixel is a Resurrect 64 colour and alpha is 0 or 255; fades are left to the
PixelBattleVfx shader's palette-exact ordered dither. Projectiles and beams are authored
facing right and loop. AgentScripts/combat_vfx_manifest.json lists every strip (cell size,
frame count, fps, loop, playback sequence) for AuthorCombatVfx.cs.

    python AgentScripts/combat_vfx_sprites.py [--legacy] [--sheet DIR] [--only ID_SUBSTRING ...]

--legacy also converts the old one-PNG-per-frame folders in Assets/Sprites/Combat/Moves
(read only; the folders are left in place).
"""
import argparse
import json
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "combat_vfx"))

from core import PALETTE, RAMPS, rgb  # noqa: E402
import fx_types as T  # noqa: E402
import fx_extra as X  # noqa: E402
import fx_mythic as MY  # noqa: E402
import legacy as L  # noqa: E402

REPO = os.path.dirname(HERE)
VFX_ROOT = "Assets/Sprites/Combat/VFX"
MANIFEST = os.path.join(HERE, "combat_vfx_manifest.json")


def specs():
    out = []

    def add(eid, folder, fps, loop, fn, kind, tag):
        out.append({"id": eid, "folder": folder, "fps": fps, "loop": loop, "fn": fn, "kind": kind, "tag": tag})

    for t in T.TYPE_NAMES:
        g, folder = T.GROUP[t], T.FOLDER[t]
        add(f"vfx_{g}_impact", folder, 24, False, lambda t=t: T.make_impact(t), "impact", t)
        add(f"vfx_{g}_impact_heavy", folder, 24, False, lambda t=t: T.make_heavy(t), "impact_heavy", t)
        add(f"vfx_{g}_impact_multi", folder, 24, False, lambda t=t: T.make_multi(t), "impact_multi", t)
        add(f"vfx_{g}_strike", folder, 24, False, lambda t=t: T.make_strike(t), "strike", t)
        add(f"vfx_{g}_projectile", folder, 20, True, lambda t=t: T.make_projectile(t), "projectile", t)
        add(f"vfx_{g}_cast", folder, 20, False, lambda t=t: T.make_cast(t), "cast", t)
        add(f"vfx_{g}_aura", folder, 18, False, lambda t=t: T.make_aura(t), "aura", t)
    none = RAMPS["none"]
    add("vfx_shared_strike_blunt", "Shared", 24, False, lambda: T.strike_blunt(none, "none-blunt"), "strike", "none")
    add("vfx_shared_strike_pierce", "Shared", 24, False, lambda: T.strike_pierce(none, "none-pierce"), "strike", "none")
    add("vfx_shared_dash", "Shared", 24, False, T.make_dash, "cast", "none")
    for role, fn in X.ROLES.items():
        add(f"vfx_role_{role}", "Roles", 18, False, fn, "role", role)
    for name, (fn, fps, loop) in X.SIGNATURES.items():
        add(f"vfx_sig_{name}", "Signature", fps, loop, fn, "signature", name)
    for name, (fn, fps, loop) in MY.MYTHIC.items():
        assert name not in X.SIGNATURES, name
        add(f"vfx_sig_{name}", "Signature", fps, loop, fn, "signature", name)
    for p in X.PARTICLES:
        add(f"vfx_particles_{p}", "Particles", 0, False, lambda p=p: X.particle_sheet(p), "particles", p)
    return out


def to_strip(frames):
    w, h = frames[0].w, frames[0].h
    im = Image.new("RGBA", (w * len(frames), h), (0, 0, 0, 0))
    px = im.load()
    for i, f in enumerate(frames):
        assert (f.w, f.h) == (w, h), "every cell in a strip must share one size"
        for (x, y), c in f.px.items():
            assert c in PALETTE, c
            r, g, b = rgb(c)
            px[i * w + x, y] = (r, g, b, 255)
    assert im.width <= 4096, im.width
    return im


def check_palette(path):
    im = Image.open(path).convert("RGBA")
    for (r, g, b, a) in im.getdata():
        if a == 0:
            continue
        assert a == 255, (path, a)
        assert "%02x%02x%02x" % (r, g, b) in PALETTE, (path, (r, g, b))


def write_bytes(path, data):
    """Plain 'wb' fails with Errno 22 on existing files in this checkout, so rewrite in place."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.exists(path):
        with open(path, "r+b") as fh:
            fh.write(data)
            fh.truncate()
    else:
        with open(path, "xb") as fh:
            fh.write(data)


def write(path, im):
    import io
    buf = io.BytesIO()
    im.save(buf, "PNG")
    write_bytes(path, buf.getvalue())


def contact_sheet(rows, path, scale=3):
    gap, label_w = 4, 170
    width = label_w + max(im.width * scale for _, im in rows)
    height = sum(im.height * scale + gap for _, im in rows)
    out = Image.new("RGBA", (width, height), (20, 16, 24, 255))
    d = ImageDraw.Draw(out)
    y = 0
    for name, im in rows:
        big = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
        panel = Image.new("RGBA", big.size, (46, 34, 47, 255))
        half = Image.new("RGBA", (big.width, big.height // 2), (155, 171, 178, 255))
        panel.alpha_composite(half, (0, big.height - half.height))
        panel.alpha_composite(big)
        out.alpha_composite(panel, (label_w, y))
        d.text((2, y + 2), name, fill=(255, 255, 255, 255))
        y += big.height + gap
    out.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=VFX_ROOT, help="strip root, relative to the repo")
    ap.add_argument("--legacy", action="store_true", help="also convert the old frame folders")
    ap.add_argument("--sheet", help="write contact sheets to this folder")
    ap.add_argument("--only", nargs="*", help="only ids containing one of these substrings")
    ap.add_argument("--manifest", default=MANIFEST, help="manifest path (defaults next to this script)")
    args = ap.parse_args()

    entries = []
    sheets = {}
    jobs = []
    for s in specs():
        jobs.append((s, None))
    if args.legacy:
        for item in L.build(REPO):
            jobs.append((item, "legacy"))

    previous = {}
    if os.path.exists(args.manifest):
        with open(args.manifest, encoding="utf-8") as fh:
            previous = {e["id"]: e for e in json.load(fh).get("strips", [])}

    for s, origin in jobs:
        if args.only and not any(tok in s["id"] for tok in args.only):
            if s["id"] in previous:
                entries.append(previous[s["id"]])
            continue
        frames = s["frames"] if origin == "legacy" else s["fn"]()
        im = to_strip(frames)
        rel = f"{args.out}/{s['folder']}/{s['id']}.png"
        path = os.path.join(REPO, rel)
        write(path, im)
        check_palette(path)
        entry = {
            "id": s["id"],
            "path": rel,
            "folder": s["folder"],
            "cell": [frames[0].w, frames[0].h],
            "frames": len(frames),
            "fps": s["fps"],
            "loop": bool(s.get("loop", False)),
            "kind": s.get("kind", "legacy"),
            "tag": s.get("tag", ""),
        }
        if origin == "legacy":
            entry["sequence"] = s["sequence"]
            entry["source"] = s["source"]
        entries.append(entry)
        sheets.setdefault(s["folder"].split("/")[0] if not s["folder"].startswith("Types") else s["folder"], []).append(
            (s["id"], im))
        print(f"{rel}  {frames[0].w}x{frames[0].h} x{len(frames)}")

    if not args.legacy:
        for e in previous.values():
            if e.get("kind") == "legacy" and all(x["id"] != e["id"] for x in entries):
                entries.append(e)
    entries.sort(key=lambda e: (e["folder"], e["id"]))
    text = json.dumps({"palette": "Resurrect 64", "pixelsPerUnit": 12.8, "strips": entries}, indent=1) + "\n"
    write_bytes(args.manifest, text.encode("utf-8"))
    print(f"{len(entries)} strips -> {args.manifest}")

    if args.sheet:
        os.makedirs(args.sheet, exist_ok=True)
        for group, rows in sheets.items():
            name = group.replace("/", "_")
            contact_sheet(rows, os.path.join(args.sheet, f"sheet_{name}.png"), scale=2 if group != "Particles" else 6)


if __name__ == "__main__":
    main()
