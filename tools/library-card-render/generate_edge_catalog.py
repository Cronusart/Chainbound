"""Generate the server-side catalog used by Stamp metadata publication.

The Edge renderer deliberately consumes generated, reviewable data rather than
trusting move/modifier labels submitted by Unity.

Outputs:
- `ownership_card_catalog.generated.ts`: small data module (move/modifier
  catalogs and MOVE_AUTHORITY). Safe to import from any function.
- `ownership_card_layers.generated.ts`: the few small layers every render needs,
  embedded, plus a manifest of the large layers by sha256.
- `edge-layers/<sha256>.png`: the large layers (move cards, learned deltas,
  type stickers, modifier ink). Upload this folder to the Storage location in
  `CARD_LAYER_STORE` before deploying functions that use a new manifest. Paths
  are content-addressed, so uploads never replace an object a deployed
  function still reads.

Supabase Edge Functions are capped at 20 MB bundled, which the embedded
1280px move cards alone exceeded.

`--from-generated PATH` re-splits a legacy single-file catalog without
re-rendering. render.py seeds rolled-card ink distress with Python's
per-process randomized str hash, so a fresh render changes rolled-card pixels;
re-splitting keeps already published art byte-identical. `--add-missing`
renders only Known pool moves that have no card yet and keeps the rest.
"""
from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import io
import json
import re
import sys
from pathlib import Path

from PIL import Image, ImageSequence


REPO = Path(__file__).resolve().parents[2]
KNOWN_POOL_SOURCE = REPO / "Supabase/functions/_shared/known_pool.generated.ts"
MOVES = REPO / "Assets/Data/Combat/Moves"
MODIFIERS = REPO / "Docs/Specs/Combat/Data/Modifiers.csv"
BASE_CARD = REPO / "Assets/Sprites/UI/LibraryCards/librarycard_front.png"
LEARNED_BASE_CARD = REPO / "Assets/Sprites/UI/LibraryCards/librarycard_learned_front.png"
SCANLINE_BG = REPO / "Assets/Sprites/UI/LibraryCards/card_scanline_bg.gif"
SHARED = REPO / "supabase/functions/_shared"
MIRROR_SHARED = REPO / "Supabase/supabase/functions/_shared"
DATA_MODULE = "ownership_card_catalog.generated.ts"
LAYERS_MODULE = "ownership_card_layers.generated.ts"
LAYER_DIR = Path(__file__).resolve().parent / "edge-layers"
# Public metadata bucket (20260930210000_ownership_metadata_bucket.sql). The
# layers are unmodified card art; every stamped render of them is public.
DEFAULT_LAYER_BUCKET = "chainbound-ownership-metadata"
DEFAULT_LAYER_PREFIX = "render-layers/sha256"
sys.path.insert(0, str(Path(__file__).resolve().parent))


TYPE_NAMES = [
    "Typeless",
    "Node",
    "Gas",
    "Block",
    "Encrypted",
    "Burned",
    "Frozen",
    "Forked",
    "Mined",
    "Staked",
    "Compressed",
    "Bot",
    "Glitched",
    "Shard",
    "Meme",
]
TYPE_ICON_FILES = [
    "typeless.png",
    "node_type.png",
    "gas_type.png",
    "block_type.png",
    "encrypted_type.png",
    "burned_type.png",
    "frozen_type.png",
    "forked_type.png",
    "mined_type.png",
    "staked_type.png",
    "compressed_type.png",
    "bot_type.png",
    "glitched_type.png",
    "shard_type.png",
    "meme_type.png",
]
MOVE_CATEGORY_NAMES = [
    "Damaging Melee",
    "Damaging Ranged",
    "Status Utility",
    "Support",
    "Passive",
]
# Exports of the legacy single-file catalog.
LEGACY_EXPORTS = [
    "MOVE_CARD_PNG_BASE64",
    "LEARNED_CARD_FRONT_PNG_BASE64",
    "LEARNED_MOVE_CARD_DELTA_PNG_BASE64",
    "TYPE_STICKER_PNG_BASE64",
    "MODIFIER_INK_PNG_BASE64",
    "RARITY_DOT_PNG_BASE64",
    "SCANLINE_FRAME_PNG_BASE64",
    "MOVE_CARD_CATALOG",
    "MODIFIER_CARD_CATALOG",
    "MOVE_AUTHORITY",
]


def render_category(category_id: int) -> str:
    if category_id in (0, 1):
        return "attack"
    if category_id == 4:
        return "passive"
    return "utility"


def effect_line(category_id: int) -> str:
    if category_id == 3:
        return "Support"
    if category_id == 4:
        return "Passive"
    return "Utility"


def png_base64(image: Image.Image) -> str:
    output = io.BytesIO()
    image.save(output, format="PNG", optimize=True)
    return base64.b64encode(output.getvalue()).decode("ascii")


def delta_overlay(base: Image.Image, composed: Image.Image) -> Image.Image:
    """Keep only pixels changed by a deterministic card render.

    Library-card faces are opaque, so changed pixels can be stored as exact
    replacement pixels on a transparent layer and composited server-side.
    This avoids embedding the learned paper face once per move.
    """
    base_rgba = base.convert("RGBA")
    composed_rgba = composed.convert("RGBA")
    if base_rgba.size != composed_rgba.size:
        raise RuntimeError("Card face and rendered card dimensions differ")
    overlay = Image.new("RGBA", base_rgba.size, (0, 0, 0, 0))
    base_pixels = base_rgba.load()
    composed_pixels = composed_rgba.load()
    overlay_pixels = overlay.load()
    width, height = base_rgba.size
    for y in range(height):
        for x in range(width):
            if base_pixels[x, y] != composed_pixels[x, y]:
                if composed_pixels[x, y][3] != 255:
                    raise RuntimeError("Learned card delta requires an opaque composed face")
                overlay_pixels[x, y] = composed_pixels[x, y]
    return overlay


def cropped_layer(image: Image.Image) -> dict[str, object]:
    """Store a transparent overlay at its smallest lossless bounding box."""
    rgba = image.convert("RGBA")
    bounds = rgba.getchannel("A").getbbox()
    if bounds is None:
        return {"x": 0, "y": 0, "png": png_base64(Image.new("RGBA", (1, 1), (0, 0, 0, 0)))}
    left, top, right, bottom = bounds
    return {
        "x": left,
        "y": top,
        "png": png_base64(rgba.crop((left, top, right, bottom))),
    }


def scalar(text: str, field: str, default: str = "") -> str:
    match = re.search(rf"^  {re.escape(field)}:\s*(.*)$", text, re.MULTILINE)
    return match.group(1).strip() if match else default


def known_pool_move_ids() -> list[str]:
    known_pool_source = KNOWN_POOL_SOURCE.read_text(encoding="utf-8")
    pool_match = re.search(r"const KNOWN_POOL[^=]*= \[(.*?)\] as const;", known_pool_source, re.DOTALL)
    if not pool_match:
        raise RuntimeError("KNOWN_POOL was not found")
    return re.findall(r'moveId:\s*"([^"]+)"', pool_match.group(1))


def read_move(move_id: str) -> dict[str, object]:
    text = (MOVES / f"Move_{move_id}.asset").read_text(encoding="utf-8-sig")
    category_id = int(scalar(text, "category", "0"))
    type_id = int(scalar(text, "baseType", "0"))
    if type_id < 0 or type_id >= len(TYPE_NAMES):
        raise RuntimeError(f"Unsupported ChainlingType {type_id} on {move_id}")
    if category_id < 0 or category_id >= len(MOVE_CATEGORY_NAMES):
        raise RuntimeError(f"Unsupported MoveCategory {category_id} on {move_id}")
    return {
        "displayName": scalar(text, "displayName", move_id.replace("_", " ").title()),
        "power": int(scalar(text, "power", "0")),
        "accuracy": int(scalar(text, "accuracy", "0")),
        "category": category_id,
        "categoryName": MOVE_CATEGORY_NAMES[category_id],
        "typeId": type_id,
        "typeName": TYPE_NAMES[type_id],
        "typeIconPath": f"Assets/Sprites/UI/{TYPE_ICON_FILES[type_id]}",
    }


def front_data(move_id: str, move: dict[str, object]) -> dict[str, object]:
    return {
        "moveId": move_id,
        "moveName": move["displayName"],
        "typeId": move["typeId"],
        "category": render_category(int(move["category"])),
        "power": move["power"],
        "accuracy": move["accuracy"],
        "effectLine": effect_line(int(move["category"])),
        "mods": [],
        "moveRarity": "Common",
    }


def render_move_cards(
    moves: dict[str, dict[str, object]], learned_card_front: Image.Image
) -> tuple[dict[str, str], dict[str, dict[str, object]]]:
    """Render the rolled card and the learned-face delta for each move."""
    import render as card_renderer

    move_cards = {
        move_id: png_base64(card_renderer.render_front(front_data(move_id, move), "rolled"))
        for move_id, move in moves.items()
    }
    learned_move_card_deltas = {
        move_id: cropped_layer(delta_overlay(
            learned_card_front,
            card_renderer.square_pad(card_renderer.render_front(front_data(move_id, move), "learned")),
        ))
        for move_id, move in moves.items()
    }
    return move_cards, learned_move_card_deltas


def render_type_stickers(type_ids: set[int]) -> dict[str, dict[str, object]]:
    import render as card_renderer

    return {
        str(type_id): cropped_layer(card_renderer.render_type_sticker_overlay(
            f"Assets/Sprites/UI/{TYPE_ICON_FILES[type_id]}"
        ))
        for type_id in sorted(type_ids)
    }


def move_authority() -> dict[str, dict[str, int]]:
    authority: dict[str, dict[str, int]] = {}
    for path in sorted(MOVES.glob("Move_*.asset")):
        text = path.read_text(encoding="utf-8-sig")
        move_id = scalar(text, "moveId")
        if not move_id:
            continue
        tags_match = re.search(r"^  tags:\s*\n((?:  - .*\n)*)", text, re.MULTILINE)
        tags = re.findall(r"^  -\s*(.+?)\s*$", tags_match.group(1), re.MULTILINE) if tags_match else []
        if any(tag.upper() == "BOSS_ONLY" for tag in tags):
            continue
        authority[move_id] = {
            "element": int(scalar(text, "baseType", "0")),
            "basePower": int(scalar(text, "power", "0")),
        }
    return authority


def render_catalog() -> dict[str, object]:
    """Render every export from the Unity move assets and the card renderer."""
    import render as card_renderer

    moves = {move_id: read_move(move_id) for move_id in known_pool_move_ids()}

    modifiers: dict[str, dict[str, str]] = {}
    with MODIFIERS.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = (line for line in handle if not line.lstrip().startswith("#") and line.strip())
        for row in csv.DictReader(rows):
            section_id = (row.get("SectionId") or "").strip()
            if section_id:
                modifiers[section_id] = {
                    "displayName": (row.get("DisplayName") or section_id).strip(),
                    "effect": (row.get("EffectDescription") or "").strip(),
                }

    learned_card_front = card_renderer.square_pad(Image.open(LEARNED_BASE_CARD).convert("RGBA"))
    move_cards, learned_move_card_deltas = render_move_cards(moves, learned_card_front)
    type_sticker_layers = render_type_stickers({int(move["typeId"]) for move in moves.values()})
    modifier_layers = {
        modifier_id: cropped_layer(card_renderer.render_modifier_overlay({
            "displayName": modifier["displayName"],
            "effectDescription": modifier["effect"],
        }, face="rolled"))
        for modifier_id, modifier in modifiers.items()
    }
    rarity_names = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic"]
    rarity_layers = {
        str(index): cropped_layer(card_renderer.render_rarity_overlay(name))
        for index, name in enumerate(rarity_names)
    }
    scanline_frames: list[str] = []
    with Image.open(SCANLINE_BG) as gif:
        for frame in ImageSequence.Iterator(gif):
            scanline_frames.append(png_base64(frame.convert("RGBA")))

    return {
        "MOVE_CARD_PNG_BASE64": move_cards,
        "LEARNED_CARD_FRONT_PNG_BASE64": png_base64(learned_card_front),
        "LEARNED_MOVE_CARD_DELTA_PNG_BASE64": learned_move_card_deltas,
        "TYPE_STICKER_PNG_BASE64": type_sticker_layers,
        "MODIFIER_INK_PNG_BASE64": modifier_layers,
        "RARITY_DOT_PNG_BASE64": rarity_layers,
        "SCANLINE_FRAME_PNG_BASE64": scanline_frames,
        "MOVE_CARD_CATALOG": moves,
        "MODIFIER_CARD_CATALOG": modifiers,
        "MOVE_AUTHORITY": move_authority(),
    }


def load_legacy_catalog(path: Path) -> dict[str, object]:
    """Read every export of a legacy single-file catalog, preserving its bytes."""
    source = path.read_text(encoding="utf-8")
    pattern = re.compile(r"^export const (\w+) = (.*?) as const;$", re.MULTILINE | re.DOTALL)
    values = {match.group(1): json.loads(match.group(2)) for match in pattern.finditer(source)}
    missing = [name for name in LEGACY_EXPORTS if name not in values]
    if missing:
        raise RuntimeError(f"Legacy catalog is missing exports: {', '.join(missing)}")
    return values


def read_exports(path: Path) -> dict[str, object]:
    source = path.read_text(encoding="utf-8")
    pattern = re.compile(r"^export const (\w+) = (.*?) as const;$", re.MULTILINE | re.DOTALL)
    return {match.group(1): json.loads(match.group(2)) for match in pattern.finditer(source)}


def stored_png(sha256: str) -> str:
    data = (LAYER_DIR / f"{sha256}.png").read_bytes()
    if hashlib.sha256(data).hexdigest() != sha256:
        raise RuntimeError(f"edge-layers/{sha256}.png does not match its hash")
    return base64.b64encode(data).decode("ascii")


def load_split_catalog() -> dict[str, object]:
    """Read the current split outputs back into render_catalog's shape, keeping every byte."""
    data = read_exports(SHARED / DATA_MODULE)
    layers = read_exports(SHARED / LAYERS_MODULE)

    def inline(entries: dict[str, dict[str, object]]) -> dict[str, dict[str, object]]:
        return {
            key: {"x": entry["x"], "y": entry["y"], "png": stored_png(str(entry["sha256"]))}
            for key, entry in entries.items()
        }

    return {
        "MOVE_CARD_PNG_BASE64": {
            move_id: stored_png(str(entry["sha256"])) for move_id, entry in layers["MOVE_CARD_LAYERS"].items()
        },
        "LEARNED_CARD_FRONT_PNG_BASE64": layers["LEARNED_CARD_FRONT_PNG_BASE64"],
        "LEARNED_MOVE_CARD_DELTA_PNG_BASE64": inline(layers["LEARNED_MOVE_CARD_DELTA_LAYERS"]),
        "TYPE_STICKER_PNG_BASE64": inline(layers["TYPE_STICKER_LAYERS"]),
        "MODIFIER_INK_PNG_BASE64": inline(layers["MODIFIER_INK_LAYERS"]),
        "RARITY_DOT_PNG_BASE64": layers["RARITY_DOT_PNG_BASE64"],
        "SCANLINE_FRAME_PNG_BASE64": layers["SCANLINE_FRAME_PNG_BASE64"],
        "MOVE_CARD_CATALOG": data["MOVE_CARD_CATALOG"],
        "MODIFIER_CARD_CATALOG": data["MODIFIER_CARD_CATALOG"],
        "MOVE_AUTHORITY": data["MOVE_AUTHORITY"],
    }


def add_missing_cards() -> dict[str, object]:
    """Render only Known pool moves that have no card yet.

    A full render changes every rolled card's ink (see the module docstring), so
    new moves are added on top of the current outputs instead. MOVE_AUTHORITY is
    rebuilt from the move assets, which is deterministic.
    """
    import render as card_renderer

    values = load_split_catalog()
    missing = {
        move_id: read_move(move_id)
        for move_id in known_pool_move_ids()
        if move_id not in values["MOVE_CARD_PNG_BASE64"]
    }
    learned_card_front = card_renderer.square_pad(Image.open(LEARNED_BASE_CARD).convert("RGBA"))
    move_cards, learned_deltas = render_move_cards(missing, learned_card_front)
    stickers = values["TYPE_STICKER_PNG_BASE64"]
    new_types = {int(move["typeId"]) for move in missing.values()} - {int(type_id) for type_id in stickers}
    stickers.update(render_type_stickers(new_types))
    values["MOVE_CARD_PNG_BASE64"].update(move_cards)
    values["LEARNED_MOVE_CARD_DELTA_PNG_BASE64"].update(learned_deltas)
    values["MOVE_CARD_CATALOG"].update(missing)
    values["MOVE_AUTHORITY"] = move_authority()
    print(f"Rendered {len(missing)} missing cards: {', '.join(sorted(missing)) or 'none'}")
    return values


def store_layer(png_b64: str, written: dict[str, int]) -> str:
    """Write one large layer as `<sha256>.png` and return its hash."""
    data = base64.b64decode(png_b64, validate=True)
    digest = hashlib.sha256(data).hexdigest()
    path = LAYER_DIR / f"{digest}.png"
    if not path.is_file() or path.read_bytes() != data:
        path.write_bytes(data)
    written[digest] = len(data)
    return digest


def stored_layers(layers: dict[str, dict[str, object]], written: dict[str, int]) -> dict[str, dict[str, object]]:
    return {
        key: {"x": layer["x"], "y": layer["y"], "sha256": store_layer(str(layer["png"]), written)}
        for key, layer in layers.items()
    }


def write_outputs(values: dict[str, object], bucket: str, prefix: str) -> None:
    LAYER_DIR.mkdir(parents=True, exist_ok=True)
    written: dict[str, int] = {}
    move_cards = {
        move_id: {"sha256": store_layer(str(png), written)}
        for move_id, png in dict(values["MOVE_CARD_PNG_BASE64"]).items()
    }
    learned_deltas = stored_layers(dict(values["LEARNED_MOVE_CARD_DELTA_PNG_BASE64"]), written)
    type_stickers = stored_layers(dict(values["TYPE_STICKER_PNG_BASE64"]), written)
    modifier_inks = stored_layers(dict(values["MODIFIER_INK_PNG_BASE64"]), written)
    stale = [path for path in LAYER_DIR.glob("*.png") if path.stem not in written]
    for path in stale:
        path.unlink()

    header = "// Generated by tools/library-card-render/generate_edge_catalog.py. Do not edit by hand.\n"
    data_module = (
        header
        + f"export const MOVE_CARD_CATALOG = {json.dumps(values['MOVE_CARD_CATALOG'], indent=2)} as const;\n\n"
        + f"export const MODIFIER_CARD_CATALOG = {json.dumps(values['MODIFIER_CARD_CATALOG'], indent=2)} as const;\n\n"
        + f"export const MOVE_AUTHORITY = {json.dumps(values['MOVE_AUTHORITY'], indent=2)} as const;\n"
    )
    store = {"bucket": bucket, "prefix": prefix}
    layers_module = (
        header
        + "// Large layers live in Storage at `${CARD_LAYER_STORE.prefix}/${sha256}.png`;\n"
        + "// upload tools/library-card-render/edge-layers/ there before deploying.\n"
        + f"export const CARD_LAYER_STORE = {json.dumps(store, indent=2)} as const;\n\n"
        + f"export const MOVE_CARD_LAYERS = {json.dumps(move_cards, indent=2)} as const;\n\n"
        + f"export const LEARNED_MOVE_CARD_DELTA_LAYERS = {json.dumps(learned_deltas, indent=2)} as const;\n\n"
        + f"export const TYPE_STICKER_LAYERS = {json.dumps(type_stickers, indent=2)} as const;\n\n"
        + f"export const MODIFIER_INK_LAYERS = {json.dumps(modifier_inks, indent=2)} as const;\n\n"
        + "export const LEARNED_CARD_FRONT_PNG_BASE64 = "
        + f"{json.dumps(values['LEARNED_CARD_FRONT_PNG_BASE64'])} as const;\n\n"
        + f"export const RARITY_DOT_PNG_BASE64 = {json.dumps(values['RARITY_DOT_PNG_BASE64'], indent=2)} as const;\n\n"
        + "export const SCANLINE_FRAME_PNG_BASE64 = "
        + f"{json.dumps(values['SCANLINE_FRAME_PNG_BASE64'], indent=2)} as const;\n"
    )
    for shared in (SHARED, MIRROR_SHARED):
        if shared.is_dir():
            (shared / DATA_MODULE).write_text(data_module, encoding="utf-8", newline="\n")
            (shared / LAYERS_MODULE).write_text(layers_module, encoding="utf-8", newline="\n")
    print(
        f"Wrote {DATA_MODULE} ({len(dict(values['MOVE_CARD_CATALOG']))} moves, "
        f"{len(dict(values['MODIFIER_CARD_CATALOG']))} modifiers, "
        f"{len(dict(values['MOVE_AUTHORITY']))} authorities), {LAYERS_MODULE}, and "
        f"{len(written)} layers ({sum(written.values())} bytes) in {LAYER_DIR.relative_to(REPO)}; "
        f"removed {len(stale)} stale layers"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--from-generated", type=Path, help="re-split a legacy single-file catalog instead of rendering")
    parser.add_argument("--add-missing", action="store_true", help="render only Known pool moves without a card")
    parser.add_argument("--layer-bucket", default=DEFAULT_LAYER_BUCKET)
    parser.add_argument("--layer-prefix", default=DEFAULT_LAYER_PREFIX)
    args = parser.parse_args()
    if args.from_generated:
        values = load_legacy_catalog(args.from_generated)
    elif args.add_missing:
        values = add_missing_cards()
    else:
        values = render_catalog()
    write_outputs(values, args.layer_bucket, args.layer_prefix.strip("/"))


if __name__ == "__main__":
    main()
