# Chainbound • Bindery artist guide

Open Bindery.html in a current desktop browser. Choose the book before painting. Import a full wrap or choose **Front artwork** to fit an illustration without cropping it. Drag to inspect, check Back and Spine, then export. Reset discards edits to the current style. Save before closing; work stays local. The preview uses the exported geometry and a depth buffer. Unity projects it onto a masked canvas; lighting, depth ordering and opening are approximations in the viewer.

## Measurements

One construction tick is **1/16 Unity unit**, not a fixed number of screen pixels. Boards are each 3 ticks thick. Block is the physical page width × height × thickness between boards. Closed bounds include all hardware, bookmarks and tassels, at zero tilt. The finished book is not centered on the world origin.

| ID / name | Board (ticks) | Block (ticks) | Closed (ticks) | Closed (Unity units) |
|---|---|---|---|---|
| Tome / Grand Tome | 82 × 114 | 78 × 106 × 24 | 93 × 126 × 34 | 5.8125 × 7.875 × 2.125 |
| Field / Field Notes | 68 × 94 | 65 × 88 × 10 | 79 × 106 × 19 | 4.9375 × 6.625 × 1.1875 |
| Oak / Oak Ledger | 96 × 108 | 90 × 100 × 28 | 107 × 130 × 38 | 6.6875 × 8.125 × 2.375 |
| Star / Star Index | 78 × 124 | 74 × 116 × 18 | 85 × 147 × 27 | 5.3125 × 9.1875 × 1.6875 |
| Iron / Iron Vault | 90 × 116 | 84 × 108 × 36 | 101 × 138 × 46 | 6.3125 × 8.625 × 2.875 |
| Tide / Tide Atlas | 102 × 96 | 96 × 90 × 20 | 109 × 108 × 29 | 6.8125 × 6.75 × 1.8125 |
| Silk / Silk Almanac | 72 × 108 | 68 × 100 × 14 | 83 × 131 × 23 | 5.1875 × 8.1875 × 1.4375 |
| Ember / Ember Codex | 86 × 112 | 80 × 104 × 32 | 97 × 134 × 42 | 6.0625 × 8.375 × 2.625 |

## Paint regions

Use one opaque sRGB RGB8 PNG, 1024 × 512, ≤4 MiB. Top-left origin, bounds exclude the right and bottom. The **front** is x 16–344, **back** x 376–704, **spine** x 736–832; all run y 28–484. Keep everything upright. The front hinge is left and back hinge is right. Carry backgrounds through the whole island. Extrude each edge and corner 12 px, keeping the 32 px gaps. No guides on the finished texture.

The Grand Tome uses 4 texels per tick. Other models fit the same three rectangles: board density is 328/W by 456/H; spine is 96/D by 456/H. To preserve a circular seal, draw on a W × H working grid (or an integer multiple) and resize to the island with nearest-neighbor. Inspect on that model before delivery. Do not put a single illustration in the full-wrap slot.

| ID | Front safe x | Back safe x | Both safe y | Keep clear on spine: rib centers y (px) |
|---|---|---|---|---|
| Tome | 64–288 | 432–656 | 108–404 | 64, 160, 256, 352, 448 |
| Field | 74–276 | 444–646 | 126–386 | 72, 440 |
| Oak | 57–296 | 424–663 | 113–399 | 66, 256, 446 |
| Star | 67–285 | 435–653 | 102–410 | 61, 190, 322, 451 |
| Iron | 60–292 | 428–660 | 107–405 | 63, 142, 217, 295, 370, 449 |
| Tide | 55–298 | 422–665 | 123–389 | 71, 256, 441 |
| Silk | 71–280 | 440–649 | 113–399 | Thread stitches |
| Ember | 62–290 | 430–658 | 110–402 | 65, 191, 321, 447 |

Use x 752–816 for spine marks. Keep 3 × 456/H px plus 4 px clear on either side of each rib center. On Silk use the model preview to check thread spacing. The strongest highlights and the foil pass are presentation effects, not an emissive light source.

**Trim v2.** The old continuous swatch strip is retired. Use a fresh template for each style; for a legacy wrap copy only the three main islands. Trim interiors are 32 × 40, plus 4 px bleed on all sides. Paint or pattern them in Aseprite; a swatch click in the viewer replaces the whole tile with a solid color. Repeated pieces of the same family share a tile. To individualize a single corner, move its UV to an unused cell in Crocotile. The active cells vary by model. Frame colors affect the portrait fallback through the style palette. Slots 10 and 11 are spare in these models.

| y start | x 860 | x 900 | x 940 | x 980 |
|---|---|---|---|---|
| 20 | 0 Edge ink | 1 Board rim | 2 Hinge welt | 3 Binding stitches |
| 68 | 4 Head | 5 Tail | 6 Fore-edge | 7 Endpaper |
| 116 | 8 Paper shadow | 9 Paper glint | 10 Headband | 11 Rim glint |
| 164 | 12 Corner shade | 13 Corner face | 14 Corner highlight | 15 Rivet |
| 212 | 16 Spine rib | 17 Rib cap | 18 Spine inset | 19 Spine fastener |
| 260 | 20 Clasp strap | 21 Clasp plate | 22 Keyhole | 23 Clasp glint |
| 308 | 24 Ribbon A | 25 Ribbon B | 26 Ribbon seam | 27 Tassel cord |
| 356 | 28 Tassel bead | 29 Tassel skirt | 30 Tassel fringe | 31 Bookmark charm |
| 404 | 32 Inlay shadow | 33 Inlay face | 34 Inlay glint | 35 Wear |
| 452 | 36 Frame dark | 37 Frame bright | 38 Corner halo | 39 Corner core |

Head, tail and fore-edge are independently paintable. Preserve paper legibility; the actual dossier text and stats never come from the wrap. File names identify the style for handoff; the game selects it via the catalog, not the image name.

## Crocotile replacement

1. Pick a reference pair. At OBJ scale 1, export in sixteenths, with +X from hinge toward fore-edge, +Y toward head, +Z toward front. Each OBJ has one mesh and a single material named 0. Bake transforms; never recenter the halves. Pivot is the midpoint of the spine hinge line, x=0, y=0. Both exports use local z=0 as their attachment plane.
2. Body: back board x 0…W, y ±H/2, z −3…0. Page block x 0…A, y ±B/2, z 0…D. Spine's outer wall is at x −4. Board: front slab x 0…W, y ±H/2, z 0…3; inside lining to z −1. The presenter adds D to the front board when closed; do not bake this translation. In a DCC, move the board +D/16 in Z to check fit. Keep trim clear of the safe rectangle. Body geometry below −H/2 retracts when opening.
3. Map UV0 in the DCC. Pixel x is 16+328x/W on the front, 704−328x/W on the back and 736+96z/D on the spine. Pixel y is 256−456y/H. OBJ U=pixelX/1024, V=1−pixelY/512. W/H are board width/height, A/B block width/height and D block depth, in ticks. Keep bevels, paper and trim inside their own cells. Use outward winding, triangles or convex quads, no shared internal faces.
4. Replace the two matching OBJ files under Assets/Resources/BoundTome while preserving their .meta files. For a new style add a uniquely named pair (e.g. BirchBody.obj and BirchBoard.obj), fresh Unity GUIDs, and a BookStyles.json row with id Birch. Use ModelImporter scale 1, read/write on, no UV swap or secondary unwrap. Remap slot 0 to TomeTrim.mat. Texture: sRGB, no mips, clamp. The masked UI samples a per-book _BaseMap; never edit a shared material at runtime.
5. Run Tools/BoundBooks/validate.py, then Tools/BoundBooks/package.py to rebuild the offline preview. The optional build.py --reference-only regenerates stock geometry and palettes; never run it over manual edits. Test the Play Mode preview with the new ID and approved wrap before registering the real cluster and recorded cover address. No artist or style changes the Bind recipe.
