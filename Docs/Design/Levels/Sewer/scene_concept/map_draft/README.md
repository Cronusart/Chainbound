# Sewer map drafts (PROPOSAL / ROUGH DRAFT)

Isometric pictorials, a programmatic iso massing, and orthographic graybox plans for the proposed `Sewers` scene.

If a pictorial iso and an ortho plan disagree, **trust the ortho plan, the iso massing, and** [`../WIREFRAME_LAYOUT.png`](../WIREFRAME_LAYOUT.png) **for topology**.

All files are proposals, not final art and not approved scope. Boss-fight mechanics are out of this pack. The Academy basement is a related space, not a sewer exit.

## `iso/` — isometric drafts

| File | What it is |
|---|---|
| `iso_00_full_overview.jpg` | Pictorial isometric overview of the whole map (AI, mood-board look). Tiers are somewhat flattened; use the massing for height offsets. |
| `iso_00_full_massing.png` | Programmatic isometric block-out of the full map (topology source of truth). SVG: `iso_00_full_massing.svg` |
| `iso_t1_upper_drains.jpg` | T1 level-model draft |
| `iso_t2_hub_cistern.jpg` | T2 hub level-model draft |
| `iso_t3_diverter.jpg` | T3 diverter junction (the Y-flap is clearest here) |
| `iso_t3_raft_falls.jpg` | T3 dock, raft, and waterfall drop |
| `iso_t4_deep_works_level.jpg` | T4 industrial hall level-model (pumps, timed plates, portal niche, cavern gate) |
| `iso_t4_pump_hall_concept.jpg` | T4 pump-hall concept still |
| `iso_t4_plates_steam_concept.jpg` | T4 syncopated plates, steam, and valves |
| `iso_cavern_space.jpg` | Cavern space. The rear door is the incoming T4 gate, not an Academy exit. |

Pictorial stills have a caption bar. They are mood-board-consistent (pixel-on-low-poly, established palette) and may flatten vertical offsets or soften a junction; captions call those out.

## `ortho/` — orthographic graybox (PNG + SVG)

| File | What it is |
|---|---|
| `ortho_00_full_plan.png` + `.svg` | Top-down of the whole map: tiers, routes, gates, puzzles, shortcuts, landmarks, overflow (not a path) |
| `ortho_01_elevation.png` + `.svg` | Side elevation of the Long Drop, including the waterfall and the disconnected Academy basement |
| `ortho_t1_upper_drains.png` + `.svg` | T1 zoomed plan |
| `ortho_t2_hub_cistern.png` + `.svg` | T2 zoomed plan |
| `ortho_t3_falls.png` + `.svg` | T3 raft / diverter / falls plan |
| `ortho_t4_deep_works.png` + `.svg` | T4 industrial Deep Works plan |
| `ortho_cavern.png` + `.svg` | Cavern space plan (no Academy exit) |

Color key: tan Loomville, brick T1, teal T2, olive T3, steel T4, slate cavern, cream Academy inset. Solid arrows are required flow; dashed blue is a shortcut inside `Sewers`; dashed rust is plumbing overflow (not a player path). Approximate scale: one graybox grid step is about 10 m.

## Layout in one line

Loomville lid (key consumed) → T1 Upper Drains → T2 Hub Cistern → T3 raft / diverter / falls → T4 Deep Works → cavern (space only). Return via the T4 lift and the T1 grate. No physical path into the Academy.
