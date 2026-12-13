"""Converts the legacy one-PNG-per-frame folders under Assets/Sprites/Combat/Moves into
palette-exact strips: off-palette colours snap to the nearest Resurrect 64 colour, partial
alpha becomes an ordered dither, and white masks that used to be tinted by additive presets
get their intended colour baked into the pixels."""
import glob
import math
import os
import re

from PIL import Image

from core import Frame, PALETTE_HEX, BAYER4, rgb

MOVES = "Assets/Sprites/Combat/Moves"
PREFABS = "Assets/Prefabs/Combat/VFX/PixelBattle"

# id, out folder, source (prefab name or folder[:prefix]), fps, bake
LEGACY = [
    ("vfx_shared_legacy_pulse_shot", "Shared", "prefab:PF_PixelBattle_ProjectileBolt", None),
    ("vfx_shared_legacy_striker", "Shared", "prefab:PF_PixelBattle_StrikeSlash", None),
    ("vfx_shared_legacy_striker_burst", "Shared", "folder:baseline_striker:baseline_striker", None),
    ("vfx_shared_legacy_chargeup", "Shared", "prefab:PF_PixelBattle_Chargeup", None),
    ("vfx_shared_legacy_quicklunge", "Shared", "prefab:PF_PixelBattle_QuickLunge", None),
    ("vfx_shared_legacy_quickjab", "Shared", "prefab:PF_PixelBattle_QuickJab", None),
    ("vfx_shared_legacy_blast_l", "Shared", "prefab:PF_PixelBattle_ImpactBlast", None),
    ("vfx_shared_legacy_blast_l2", "Shared", "folder:impact_l_blast2", None),
    ("vfx_shared_legacy_wave_l", "Shared", "folder:impact_l_wave", None),
    ("vfx_shared_legacy_blast_m", "Shared", "prefab:PF_PixelBattle_ImpactBurst", "amber"),
    ("vfx_shared_legacy_slash_m", "Shared", "prefab:PF_PixelBattle_ImpactSlash", None),
    ("vfx_sig_flame_charge", "Signature", "prefab:PF_PixelBattle_FlameCharge", None),
    ("vfx_block_legacy_impact", "Types/Block", "folder:impact_block_fallback", None),
    ("vfx_bot_legacy_impact", "Types/Bot", "prefab:Impact_Bot_Fallback", None),
    ("vfx_burned_legacy_impact", "Types/Burned", "prefab:Impact_Burned_Fallback", None),
    ("vfx_compressed_legacy_impact", "Types/Compressed", "folder:impact_compressed_fallback", None),
    ("vfx_forked_legacy_impact", "Types/Forked", "prefab:Impact_Forked_Fallback", None),
    ("vfx_frozen_legacy_impact", "Types/Frozen", "prefab:Impact_Frozen_Fallback", None),
    ("vfx_gas_legacy_impact", "Types/Gas", "prefab:Impact_Gas_Fallback", None),
    ("vfx_glitched_legacy_impact", "Types/Glitched", "folder:impact_glitched_fallback", None),
    ("vfx_node_legacy_impact", "Types/Node", "prefab:Impact_Node_Fallback", None),
    ("vfx_shard_legacy_impact", "Types/Shard", "folder:impact_shard_fallback", None),
    ("vfx_staked_legacy_impact", "Types/Staked", "prefab:Impact_Staked_Fallback", None),
]

BAKES = {
    # white-mask frames that the old additive ImpactBurst preset tinted orange (1, 0.54, 0.22) x2
    "amber": ("f79617", "f9c22b"),
}

_PAL = [(hx, rgb(hx)) for hx in PALETTE_HEX]


def nearest(r, g, b):
    best, best_d = None, 1e18
    for hx, (pr, pg, pb) in _PAL:
        # plain RGB distance: luminance-weighted metrics pull neutral greys towards green
        d = (r - pr) ** 2 + (g - pg) ** 2 + (b - pb) ** 2
        if d < best_d:
            best, best_d = hx, d
    return best


def natural_key(path):
    name = os.path.basename(path)
    return [int(tok) if tok.isdigit() else tok for tok in re.split(r"(\d+)", name)]


def guid_index(repo):
    index = {}
    for meta in glob.glob(os.path.join(repo, MOVES, "**", "*.png.meta"), recursive=True):
        with open(meta, encoding="utf-8") as fh:
            m = re.search(r"guid: (\w+)", fh.read())
        if m:
            index[m.group(1)] = meta[:-5]
    return index


def source_frames(repo, source, index):
    """Returns (unique frame paths in strip order, playback sequence of indices, prefab fps or None)."""
    kind, _, rest = source.partition(":")
    if kind == "prefab":
        path = os.path.join(repo, PREFABS, rest + ".prefab")
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        guids = re.findall(r"- \{fileID: 21300000, guid: (\w+), type: 3\}", text)
        fps = float(re.search(r"^  spriteFPS: ([\d.]+)", text, re.M).group(1))
        files, seq = [], []
        for g in guids:
            p = index[g]
            if p not in files:
                files.append(p)
            seq.append(files.index(p))
        return files, seq, fps
    folder, _, prefix = rest.partition(":")
    files = sorted(glob.glob(os.path.join(repo, MOVES, folder, "*.png")), key=natural_key)
    if prefix:
        files = [p for p in files if re.fullmatch(re.escape(prefix) + r"\d+\.png", os.path.basename(p))]
    return files, list(range(len(files))), None


def convert_frame(img, cw, ch, bake):
    """Centres img in a cw x ch cell, snaps colours to the palette and dithers partial alpha."""
    img = img.convert("RGBA")
    f = Frame(cw, ch)
    ox = (cw - img.width) // 2
    oy = (ch - img.height) // 2
    px = img.load()
    cache = {}
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            cx, cy = x + ox, y + oy
            if a < 255 and (BAYER4[cy & 3][cx & 3] + 0.5) / 16.0 >= a / 255.0:
                continue
            key = (r, g, b)
            if key not in cache:
                cache[key] = nearest(r, g, b)
            f.set(cx, cy, cache[key])
    if bake:
        edge_col, fill_col = BAKES[bake]
        for (x, y) in list(f.px):
            edge = any((x + dx, y + dy) not in f.px for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            f.px[(x, y)] = edge_col if edge else fill_col
    return f


def build(repo):
    """Yields dicts: id, folder, frames (Frame list), fps, sequence, source."""
    index = guid_index(repo)
    for eid, folder, source, bake in LEGACY:
        files, seq, fps = source_frames(repo, source, index)
        imgs = [Image.open(p) for p in files]
        cw = max(im.width for im in imgs)
        ch = max(im.height for im in imgs)
        frames = [convert_frame(im, cw, ch, bake) for im in imgs]
        yield {
            "id": eid,
            "folder": folder,
            "frames": frames,
            "fps": fps or 12.0,
            "sequence": seq,
            "source": source,
        }
