# Chainbound • Bindery artist guide

Open Bindery-v3.html in a current desktop browser. Choose the book before painting. Run python Tools/BoundBooks/package.py Bindery-v3.html from the repo to regenerate the standalone editor. Import a full wrap or choose **Front artwork** to fit an illustration without cropping it. Drag to inspect, check Back and Spine, then export. Reset discards edits to the current style. Save before closing; work stays local. The preview uses the exported geometry and a depth buffer. Unity projects it onto a masked canvas; lighting, depth ordering and opening are approximations in the viewer.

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

## v3 • Paint actual pixels

Export an opaque **1024 × 1024 RGB8 sRGB PNG**, ≤4 MiB, no mipmaps, point filtering, clamp. Paint only with the supplied Resurrect 64 palette. The offline tool matches imported artwork to its nearest palette colors; inspect before publishing. Existing v2 wraps cannot be assigned directly: crop the original illustration and bring it into the corresponding v3 style with Front artwork. Do not stretch an entire old wrap.

1. Pick the binding, then select a named region or click the map. Front artwork fits a PNG into the safe rectangle. Full wrap loads an opaque PNG for the selected model; always match its style ID.
2. Paint with the 64 swatches. Shift-click samples a shade. To recolor only the midtones, select a replacement shade, choose Replace color in region, then click the old shade. Undo and Restore region are scoped to the current book. Export saves to your device. No guide marks are baked in.
3. For Aseprite, open Wraps/<ID>-wrap.png, load Resurrect-64.gpl, and use the matching Regions/<ID>.csv for coordinates. Edit actual relief silhouettes, not their blank bounding-box corners. Reimport in Full wrap to rebuild bleed. Verify all angles, then send the style ID and PNG together.
4. Drag to test cloth inertia. The viewer is a software proof, not a Unity capture. The game uses the live dossier and unscaled input. Light and foil effects are separate from base art.

### Mapping

Pixel origin is top-left. Every length is in pixels unless marked as ticks. Coordinates exclude right and bottom. Use the selected model's W, H and D in ticks. Island coordinates are **not interchangeable across styles**.

| Surface | Top left | Size | Edge extrusion |
|---|---|---|---|
| Front | 8, 8 | 4W × 4H | 8 |
| Back | 432, 8 | 4W × 4H | 8 |
| Spine | 856, 8 | 4D × 4H | 8 |
| Relief, ribbons, page edges, reverse faces | See matching Layout.json or CSV, y ≥ 512 | Native aspect, per region | 2 |

Front safe rectangle: x 56…(8+4W−56), y 88…(8+4H−80). Back: x 488…(432+4W−48), same y. For spine bands leave 12 px either side of y=8+2H−4×band-center plus 4 px clearance. Check the Silk stitching in the model. Leave marks away from clasps and bevels. Grand Tome and Tide Atlas have hinge stitches. Field Notes and Silk Almanac carry a perimeter seam. The other four faces are clean. Seams are pixels in the front island; rework them like any other leather detail.

Boards, spine and featured reliefs (lock, ribbon, individual corners, upper/lower clasps, separate hinge bands) use 4 px/tick. A multi-piece relief uses **one continuous XY drawing** across its raised front faces. Do not stretch a swatch across subparts. Equal-size repeated side faces share by material, orientation and size. Rim, reverse and edge strips use 1 or 2 px/tick on both axes. The only rounding is the nearest pixel on diagonal bevel lengths. Hidden pixels behind raised pieces cannot be seen from the front.

## Crocotile replacement

1. Pick a reference pair. At OBJ scale 1, export in sixteenths, with +X from hinge toward fore-edge, +Y toward head, +Z toward front. Each OBJ has one mesh and a single material named 0. Bake transforms; never recenter the halves. Pivot is the midpoint of the spine hinge line, x=0, y=0. Both exports use local z=0 as their attachment plane.
2. Body: back board x 0…W, y ±H/2, z −3…0. Page block x 0…A, y ±B/2, z 0…D. Spine's outer wall is at x −4. Board: front slab x 0…W, y ±H/2, z 0…3; inside lining to z −1. The presenter adds D to the front board when closed; do not bake this translation. In a DCC, move the board +D/16 in Z to check fit. Keep trim clear of the safe rectangle. Body geometry below −H/2 retracts when opening.
3. Map UV0 in Crocotile. For local position (x,y,z) in ticks: pixel X=8+4x (front), 432+4(W−x) (back), 856+4z (spine); pixel Y=8+2H−4y. OBJ U=pixelX/1024, V=1−pixelY/1024. Map each featured accent with its island origin plus 4× local displacement. Preserve the aspect ratio of side faces. For an independently painted instance, allocate a new non-overlapping region and update the layout. Use outward winding and one UV0 set.
4. Keep flexible trim on the body, attached above the tail. Only body vertices below y=−H/2 bend. Cut the hanging cloth into horizontal strips of at most 3 ticks. Keep matching positions on adjoining rows and continuous UVs. Do not put rigid hardware below the tail unless it should follow the cloth.
5. Preserve .meta GUIDs when replacing a pair. For a new ID, add <ID>Board.obj, <ID>Body.obj, <ID>Trim.png and <ID>Layout.json with fresh Unity GUIDs under Assets/Resources/BoundTome, plus its dimensions, palette and style record in BookStyles.json. Use scale 1 and read/write on, no swap or secondary unwrap, remap slot 0 to TomeTrim.mat. The presenter supplies the matching stock texture on a per-book material instance. Add only reviewed cluster + recorded cover address assignments. Unknown IDs fall back to Tome.
6. Run python Tools/BoundBooks/validate.py (Pillow) for palette, padding, mapping and aspect checks. Use blender -b -t 1 --python-exit-code 1 -P Tools/BoundBooks/validate.py to import-check geometry. Rebuild the offline viewer and check the Play Mode preview. build.py --reference-only overwrites stock meshes, wraps and layouts; run only on clean reference copies, never over hand-authored art.
