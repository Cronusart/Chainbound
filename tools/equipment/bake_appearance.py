"""Bake Bonky's registered frames and wearable parts, and the 64x64 inventory icon for each wearable.

Run from any directory with Pillow. Garment inks are Resurrect 64. An icon is the garment as worn in Bonky's
down-facing idle frame, cropped, scaled up by a whole number, centred and outlined in #2e222f like the item icons.
A new icon gets a .meta copied from Items/orb.png (point-filtered single sprite); an existing .meta is kept so
references survive a re-bake.
"""
import json
import re
import uuid
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "Assets/Resources/Equipment"
OUT = RES / "Appearance"
SIZE = 24
COLS = 6
ICONS = ROOT / "Assets/Sprites/UI/PlayerMenu/Inventory/Wearables"
ICON_META_TEMPLATE = ROOT / "Assets/Sprites/UI/PlayerMenu/Inventory/Items/orb.png.meta"
ICON_SIZE = 64
ICON_FIT = 56
ICON_POSE = "BONKY_D1"
OUTLINE = (46, 34, 47, 255)  # #2e222f
# Fill, shadow, trim for each garment, all Resurrect 64 inks (Resurrect64Palette.cs). Layer sheets are ordered back,
# main, foreground.
STYLES = {
    "tidebound_headband": ("band", "#0b8a8f", "#0b5e65", "#8ff8e2"),
    "apprentices_cap": ("cap", "#905ea9", "#45293f", "#fbb954"),
    "surveyors_goggles": ("goggles", "#cd683d", "#3e3546", "#8ff8e2"),
    "trailkeepers_hood": ("hood", "#547e64", "#374e4a", "#b2ba90"),
    "signal_visor": ("visor", "#4d65b4", "#323353", "#8fd3ff"),
    "prism_seeker_lens": ("lens", "#7f708a", "#484a77", "#eaaded"),
    "tutors_headset": ("headset", "#484a77", "#323353", "#fbb954"),
    "salvage_foremans_helm": ("helm", "#e6904e", "#9e4539", "#fbff86"),
    "cinderwatch_crown": ("crown", "#cd683d", "#7a3045", "#f9c22b"),
    "forkreaders_circlet": ("circlet", "#92a984", "#374e4a", "#fbff86"),
    "courier_jacket": ("jacket", "#4d65b4", "#323353", "#fbb954"),
    "field_medic_apron": ("apron", "#9babb2", "#625565", "#b33831"),
    "salvagers_high_collar_coat": ("collar", "#0b8a8f", "#323353", "#ab947a"),
    "handlers_vest": ("vest", "#966c6c", "#45293f", "#fdcbb0"),
    "reserve_field_rig": ("rig", "#7f708a", "#323353", "#8ff8e2"),
    "salvage_mesh_bib": ("mesh", "#ab947a", "#625565", "#c7dcd0"),
    "ledgerkeepers_waistcoat": ("waistcoat", "#694f62", "#3e3546", "#fbb954"),
    "pathfinders_mantle": ("mantle", "#547e64", "#313638", "#cddf6c"),
    "deepcore_smock": ("smock", "#625565", "#323353", "#e6904e"),
    "emberline_rescue_coat": ("rescue", "#cd683d", "#6e2727", "#fbff86"),
}

def garment(pose, slot, style):
    kind, fill, shade, trim = style
    back, main, front = [Image.new("RGBA", (SIZE, SIZE)) for _ in range(3)]
    left, top, right, bottom = pose[1].getchannel("A").getbbox()
    name = pose[0]
    face = name.split("_")[-1].rstrip("0123456789").replace("UP", "U")
    side = face in ("L", "R")
    cx = (left + right - 1) // 2
    h = bottom - top
    # Coordinates below are relative to the middle of the head or the shoulder seam.
    y = top + (max(1, h // 5) if slot == "head" else round(h * .59))
    def polygon(layer, coords, color, outline=None):
        ImageDraw.Draw(layer).polygon([(cx + x, y + v) for x, v in coords], fill=color, outline=outline)
    def line(layer, coords, color):
        ImageDraw.Draw(layer).line([(cx+x,y+v) for x,v in coords],fill=color)
    if slot == "head":
        if kind == "band":
            direction = -1 if face == "R" else 1
            tails = main if face == "U" else back
            for k in [0, 2]:
                polygon(tails, [(direction*x,z+k) for x,z in [(5,0),(8,1),(11,5),(9,6),(7,4)]], fill, shade)
        if kind in ("cap","helm","hood","crown","circlet"):
            shape = {
                "cap":[(-8,1),(-8,-1),(-4,-4),(4,-4),(7,-2),(9,1)],
                "helm":[(-9,1),(-7,-2),(-3,-4),(4,-4),(7,-2),(9,1)],
                "hood":[(-8,6),(-9,1),(-7,-3),(-2,-4),(4,-4),(8,-1),(8,5),(5,1),(0,-1),(-5,1)],
                "crown":[(-8,-3),(-5,-1),(-2,-4),(0,-1),(4,-4),(6,-1),(8,-3),(7,2),(-7,2)],
                "circlet":[(-8,0),(-5,-2),(-3,0),(0,-3),(3,0),(6,-2),(8,0),(1,2),(-2,2)]}[kind]
            polygon(main, shape, fill, shade)
        if kind != "hood":
            line(main,[(-8,0),(-4,1),(4,1),(8,0)],shade)
            line(main,[(-8,1),(-4,2),(4,2),(8,1)],fill)
        fx = (-4 if face=="L" else 4) if side else 0
        if kind in ("goggles","visor","lens") and face != "U":
            for eye in ([fx] if side or kind=="lens" else [-4,4]):
                polygon(main,[(eye-2,1),(eye+2,1),(eye+2,4),(eye-2,4)],trim,shade)
        elif kind=="headset":
            for ear in ([-6,6] if not side else [-fx]):
                polygon(main,[(ear-1,-1),(ear+1,-1),(ear+1,4),(ear-1,4)],fill,shade)
        elif face!="U":
            line(front,[(fx,0),(fx+1,0)],trim)
    else:
        # Leave the hands, feet and face in the base artwork visible.
        hem = min(6,bottom-y-4)
        w = 3 if side else 4
        if kind in ("mantle","collar","rescue","rig"):
            polygon(back,[(-5,0),(5,0),(8,hem+2),(-7,hem+1)],shade)
        if kind in ("jacket","rescue","collar","smock"):
            polygon(main,[(-5,0),(5,0),(6,2),(4,3),(3,hem),(-4,hem),(-4,3),(-6,2)],fill,shade)
        else:
            polygon(main,[(-w,0),(w,0),(w-1,2),(w,hem),(-w,hem),(-w+1,2)],fill,shade)
        if kind in ("jacket","waistcoat","vest"):
            line(main,[(-2,0),(0,2),(2,0)],trim)
            line(main,[(0,2),(0,hem)],shade)
        elif kind in ("rig","mantle","smock"):
            line(main,[(-w+1,0),(w-1,hem-1)],trim)
        elif kind=="apron" and face!="U":
            line(main,[(0,1),(0,3)],trim)
            line(main,[(-1,2),(1,2)],trim)
        elif kind=="mesh":
            for x in range(-w+1,w,2):
                line(main,[(x,2),(x+1,3)],trim)
        elif kind=="rescue":
            line(main,[(-w,3),(w,3)],trim)
        if kind=="collar":
            polygon(front,[(-6,-2),(-3,-1),(0,1),(4,-2),(6,-2),(5,1),(1,3),(-3,2)],trim,shade)
    return back,main,front

def icon(pose, slot, style):
    """The garment's layers as worn in the pose, cropped, scaled up, centred and outlined."""
    worn = Image.new("RGBA", pose[1].size)
    for layer in garment(pose, slot, style):
        worn.alpha_composite(layer)
    crop = worn.crop(worn.getchannel("A").getbbox())
    scale = max(1, min(ICON_FIT // crop.width, ICON_FIT // crop.height))
    big = crop.resize((crop.width * scale, crop.height * scale), Image.NEAREST)
    out = Image.new("RGBA", (ICON_SIZE, ICON_SIZE))
    out.alpha_composite(big, ((ICON_SIZE - big.width) // 2, (ICON_SIZE - big.height) // 2))
    px = out.load()
    edge = [(x, y) for y in range(ICON_SIZE) for x in range(ICON_SIZE) if px[x, y][3] == 0 and any(
        0 <= x + dx < ICON_SIZE and 0 <= y + dy < ICON_SIZE and px[x + dx, y + dy][3] == 255
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    for x, y in edge:
        px[x, y] = OUTLINE
    return out


def ensure_icon_meta(png):
    meta = png.with_name(png.name + ".meta")
    if meta.exists():
        return
    raw = ICON_META_TEMPLATE.read_bytes()
    newline = "\r\n" if b"\r\n" in raw else "\n"
    text = raw.decode("utf-8").replace("\r\n", "\n")
    text = re.sub(r"(?m)^guid: [0-9a-f]{32}$", "guid: " + uuid.uuid4().hex, text, count=1)
    text = re.sub(r"(?ms)^  internalIDToNameTable:\n.*?(?=^  externalObjects:)", "  internalIDToNameTable: []\n", text)
    text = re.sub(r"(?ms)^    sprites:\n.*?(?=^    outline: \[\]$)", "    sprites: []\n", text)
    text = re.sub(r"(?m)^    spriteID: [0-9a-f]{32}$", "    spriteID: " + uuid.uuid4().hex, text, count=1)
    meta.write_text(text, encoding="utf-8", newline=newline)


def save(sheet, name):
    # TextAsset carries lossless RGBA; load once when the equipped appearance changes.
    sheet.save(OUT / (name + ".bytes"), format="PNG", optimize=True)

def main():
    OUT.mkdir(exist_ok=True)
    frames=[(p.stem,Image.open(p).convert("RGBA")) for p in sorted((ROOT/"Assets/Sprites/player").glob("BONKY*.png"))]
    rows=(len(frames)+COLS-1)//COLS
    size=(COLS*SIZE,rows*SIZE)
    base=Image.new("RGBA",size)
    for i,(name,frame) in enumerate(frames):
        if frame.size!=(SIZE,SIZE): raise ValueError(name)
        base.paste(frame,((i%COLS)*SIZE,(i//COLS)*SIZE))
    save(base,"Base")
    (OUT/"Frames.json").write_text(json.dumps({"size":SIZE,"columns":COLS,"frames":[n for n,_ in frames]},indent=2)+"\n")
    recipes=json.loads((RES/"Catalog.json").read_text())["recipes"]
    assert {r["definition_id"] for r in recipes}==set(STYLES)
    for recipe in recipes:
        name=recipe["definition_id"]
        stack=Image.new("RGBA",(size[0],size[1]*3))
        for i,pose in enumerate(frames):
            for z,img in enumerate(garment(pose,recipe["slot"],STYLES[name])):
                stack.paste(img,((i%COLS)*SIZE,(i//COLS)*SIZE+z*size[1]))
        save(stack,name)
    ICONS.mkdir(parents=True, exist_ok=True)
    pose = next(p for p in frames if p[0] == ICON_POSE)
    for recipe in recipes:
        png = ICONS / ("wearable_" + recipe["definition_id"] + ".png")
        icon(pose, recipe["slot"], STYLES[recipe["definition_id"]]).save(png)
        ensure_icon_meta(png)

if __name__=="__main__":
    main()
