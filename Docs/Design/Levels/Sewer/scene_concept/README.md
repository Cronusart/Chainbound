# Sewer `scene_concept` — stage designer pack

**Status:** Proposal. Mood board, wireframe and rough-draft map reference for the eventual `Sewers` scene build. Not final art, not approved scope.

**Scope:** scene-level only (layout, traversal, props, lighting, entry gating). Boss-fight mechanics are out of this folder. The cavern is a room / space only. The Academy basement is a **related but separate** space — not a sewer exit.

Revised 2026-12-02 after Cronus's scene-only answers (key consumed at the lid; `sewer_unclog` is its own quest after `coffee_and_beer`; Professor sends the player to Charker; no physical sewer–Academy connection; T4 is industrial Deep Works).

## Start here

1. [HANDOFF.md](HANDOFF.md) — for another agent elaborating concept architecture: reading order, source-of-truth rules, locked decisions, defaults, caveats, and constraints.
2. [SCENE_DESIGN_BRIEF.md](SCENE_DESIGN_BRIEF.md) — area-by-area brief, gating, props, lighting, Cassette Beasts principles, image caveats, remaining open questions.
3. [MOOD_BOARD.png](MOOD_BOARD.png) — contact sheet, grouped by area, with palettes and caveat callouts.
4. [WIREFRAME_LAYOUT.png](WIREFRAME_LAYOUT.png) — top-down plan + side section, graybox style. Companion: [WIREFRAME_LAYOUT.svg](WIREFRAME_LAYOUT.svg).
5. [map_draft/](map_draft/) — rough-draft **iso** pictorials and **ortho** plans of the whole map and each tier.

## Folder contents

| File | What it is |
|---|---|
| `HANDOFF.md` | Briefing for a later concept-architecture pass |
| `README.md` | This index |
| `SCENE_DESIGN_BRIEF.md` | Scene-level brief for the stage designer |
| [Ferryman salvage](FERRYMAN_SALVAGE.md) | Proposed pickup locations along the Long Drop for the starter ship |
| `MOOD_BOARD.png` | Mood / contact-sheet board |
| `WIREFRAME_LAYOUT.png` | Plan + section wireframe (proposal, not to scale) |
| `WIREFRAME_LAYOUT.svg` | Vector companion of the same layout |
| `images/` | The 13 original concept stills, **copied** and renamed in play-order |
| `map_draft/iso/` | Isometric rough drafts (full overview, per-tier models, T4 concepts) |
| `map_draft/ortho/` | Orthographic top-downs and a full side elevation (PNG + SVG) |
| `reference/` | Copies of related docs that still live elsewhere (not moved) |

### Original stills (flow order)

| # | File |
|---|---|
| 01 | `images/01_entry_locked_and_open.jpg` |
| 02 | `images/02_t1_upper_drains.jpg` |
| 03 | `images/03_hydraulic_plate_lamp_states.jpg` |
| 04 | `images/04_t2_hub_cistern_full_vs_drained.jpg` |
| 05 | `images/05_valve_wheel_states.jpg` |
| 06 | `images/06_t3_plank_raft.jpg` |
| 07 | `images/07_t3_raft_diverter.jpg` |
| 08 | `images/08_t3_sewage_waterfall_drop.jpg` |
| 09 | `images/09_cavern_space.jpg` (space only) |
| 10 | `images/10_exit_academy_basement_press.jpg` (**reframed:** Academy basement, not a sewer exit) |
| 11 | `images/11_npc_plunk_plumber.jpg` (proposed **plumber NPC**, not the boss) |
| 12 | `images/12_prop_sheet.jpg` |
| 13 | `images/13_clog_visual_SPACE_REFERENCE_ONLY.jpg` (clog mass only; not a fight board) |

Caveats on images 01, 02, 13 (and the image-10 reframe) are listed in the brief and marked on the mood board.

### Map drafts

See `map_draft/README.md` for the iso / ortho file list. If a pictorial iso and an ortho plan disagree, **trust the ortho plan and the wireframe for topology**.

## Related files (not in this folder)

- [`../../SEWER_LEVEL_CONCEPTS.md`](../../SEWER_LEVEL_CONCEPTS.md) — full concepts doc, including combat notes left aside here.
- [`../../SewerConcepts/`](../../SewerConcepts/) — original stills, unchanged.

## Layout in one line

Long Drop four-tier backbone, hub cistern on Tier 2, one diverter on the Tier 3 raft run, industrial Deep Works on Tier 4, one scene. Entry is the existing `Raised_Sewer_Entrance` / `Sewer_Lid` beside `signal_lab` in Loomville. The lid key is granted by Charker after the Professor sends the player (quest `sewer_unclog`, only after `coffee_and_beer`) and is **consumed at the lid**. The Academy basement is a separate stairway from the Academy, flooded by overflow, not joined to the sewer.
