# HANDOFF — Sewer scene concept pack, for concept-architecture elaboration

**Status:** Proposal pack only. This folder is a self-contained brief for a later agent (or a stage designer) to elaborate concept architecture: spaces, circulation, structure, landmarks, materials, and how the tiers read as a place.

It is **not** approved scope, not a build ticket, and not a license to edit gameplay code, scenes, or prefabs.

**Date locked in:** 2026-12-02 (Cronus answers t141u; pack gathered t142u).

---

## What this folder is

A scene-level mood board, wireframe, brief, and rough-draft map of the proposed `Sewers` scene for Chainbound (Unity). Boss-fight mechanics were deliberately left aside. The cavern is a **room / space** only.

Originals that this pack was compiled from were **copied, not moved or deleted**:

- Parent concepts doc still lives at `Docs/Design/Levels/SEWER_LEVEL_CONCEPTS.md`. A copy is in [`reference/SEWER_LEVEL_CONCEPTS.md`](reference/SEWER_LEVEL_CONCEPTS.md). Combat / wave / boss sections in that doc are **out of scope for this pass**.
- Original concept stills still live in `Docs/Design/Levels/SewerConcepts/`. Flow-ordered copies are in [`images/`](images/).

---

## Reading order

1. **This file** — constraints, locked decisions, source-of-truth rules.
2. [`README.md`](README.md) — folder index.
3. [`SCENE_DESIGN_BRIEF.md`](SCENE_DESIGN_BRIEF.md) — area-by-area intent, gating, props, lighting, Cassette Beasts principles, image caveats, remaining open questions.
4. [`WIREFRAME_LAYOUT.png`](WIREFRAME_LAYOUT.png) (and the [`.svg`](WIREFRAME_LAYOUT.svg)) — graybox plan + side section.
5. [`map_draft/`](map_draft/) — iso pictorials, programmatic iso massing, and ortho plans. Start with `map_draft/README.md`.
6. [`MOOD_BOARD.png`](MOOD_BOARD.png) — visual language, palettes, caveat callouts.
7. [`images/`](images/) and [`map_draft/iso/`](map_draft/iso/) — stills and concept drafts.
8. [`reference/SEWER_LEVEL_CONCEPTS.md`](reference/SEWER_LEVEL_CONCEPTS.md) — earlier parent write-up, **for background only**. Prefer this pack when the two disagree on scene layout or connections. Skip or ignore its combat / wave / boss sections for this pass.

---

## Source-of-truth priority (topology)

When a pictorial and a plan disagree, use this order:

1. [`WIREFRAME_LAYOUT.png`](WIREFRAME_LAYOUT.png) / [`.svg`](WIREFRAME_LAYOUT.svg)
2. [`map_draft/iso/iso_00_full_massing.png`](map_draft/iso/iso_00_full_massing.png) (programmatic isometric block-out)
3. [`map_draft/ortho/ortho_00_full_plan.png`](map_draft/ortho/ortho_00_full_plan.png) and [`ortho_01_elevation.png`](map_draft/ortho/ortho_01_elevation.png)
4. Per-tier ortho plans in `map_draft/ortho/`
5. Pictorial isometric stills in `map_draft/iso/` and the mood-board / `images/` frames — **mood, materials, and silhouette**, not exact topology

Known pictorial caveats: the full-overview iso is vertically flattened; the T3 drop and the diverter Y are split across two stills (`iso_t3_diverter.jpg`, `iso_t3_raft_falls.jpg`); the cavern's rear door is the incoming **T4 gate**, not an Academy exit.

Plans are **not to scale**. A proposed graybox grid step is about **10 m**. Tiers should be **offset sideways** so the top-down camera rarely frames two tiers at once.

---

## Locked decisions (Cronus, t141u)

Treat these as recorded, not open:

- The sewer key is **consumed at the lid** when the entrance is unlocked.
- `sewer_unclog` is **its own quest**, available only after `coffee_and_beer` is completed.
- Quest start: **the Professor** asks the player to visit **Charker at the Academy**. Charker explains the flooded basement and grants the lid key.
- The Academy basement is **not physically connected** to the sewers. It is a **separate space**, reached by a **stairway from the Academy**. The clog causes a **plumbing overflow** in the basement. There is **no ladder, stair, tunnel, or shortcut from the sewer into the Academy**.
- After the clog is cleared, the basement flood recedes and the binding press becomes usable (`world.academy.basement.restored` is a suggested flag). Mood-board image 10 is that **restored basement**, not a sewer exit.
- **Plunk** is the **proposed plumber NPC** in Tier 1, **not the boss**.
- Tier 4 **Deep Works** is industrial sewage works: pump machinery, heavy steam, syncopated / timed pressure plates, heavy steel pipes, equipment, valves. Stick to the mood-board palette and pixel-on-low-poly language, with a heavier steel / rust / steam material shift in T4.
- **One scene** (`Sewers`). No in-level scene splits for the first graybox.
- Chosen layout: **Long Drop** four-tier backbone, **hub cistern on Tier 2**, **one diverter on the Tier 3 raft run**.

Required flow: Loomville lid → T1 Upper Drains → T2 Hub Cistern (spokes in either order, water Full → Low → Dry) → T3 raft / diverter Branch B → waterfall → T4 Deep Works → cavern (space only). Return via the T4 service lift and the T1 shortcut grate, back to the Loomville lid.

---

## Proposal defaults (still open questions)

These are sensible defaults already drawn on the plans. They are **not** locked. Keep them labeled as proposals and do not invent a third option as if it were decided.

1. **Sanctuary portal:** default **Tier 4 only**, just before the cavern gate. A second portal at the T2 hub is still an open question.
2. **Waterfall:** default an **in-scene raft ride** (the set-piece). A fade-and-teleport remains a Seeker performance fallback if the shaft is too tall — still an open question.
3. **Which Professor** sends the player to Charker: suggested **Prof Toby**, after the coffee-and-beer handoff, because he is already at that beat. Not confirmed.

Suggested shortcut flags (proposals): `world.sewer.shortcut.t1_grate`, `world.sewer.shortcut.t4_lift`. There is **no** `basement_ladder`.

---

## Out of scope for this pass

- Boss-fight mechanics, wave composition, Backlog combat, heals between waves, core unit, encounter volumes as a fight board.
- Do not treat image 13 as combat design. The right-hand padlock silhouette is **not Keyper** (or any enemy). Use it only for clog-mass shrinking silhouettes and debris language. Image 09 is the cavern space reference.
- Gameplay implementation (scripts, scenes, prefabs, quest assets). This pack can *name* existing hooks and proposed flags; it must not edit them.
- `Docs/GameTheory/` — do not read or write it.

---

## Image caveats (do not author these into the world)

1. **Image 01** — a tiny warning sign in the locked panel picked up stray lettering. Pictograms only. No worded or branded signs.
2. **Image 02** — more painterly / cinematic than the project's pixel-art-on-low-poly look. Use it for mood, wet brick, lamp color, and channel layout, not as a lighting or texture target.
3. **Image 13** — space reference only, as above.
4. **Image 10** — authored before the "no physical connection" decision. Use it for the restored Academy basement only. Any hatch in that still is overflow plumbing, not a travel connection.

Art language to stay on: pixel-art textures on low-poly 3D (Crocotile), 24×24 chibi NPCs, wet red-brown brick, verdigris, green-brown water, amber lamps, heavy steel in T4, teal biolume in the cavern.

---

## Constraints for the elaborating agent

- Everything you add is a **proposal / rough draft** unless Cronus has already locked it (see above).
- **No gameplay edits.** Do not change Unity scenes, prefabs, scripts, quest assets, or catalogs.
- **Do not touch `Docs/GameTheory/`.**
- **Do not move or delete** the originals in `Docs/Design/Levels/SewerConcepts/` or `Docs/Design/Levels/SEWER_LEVEL_CONCEPTS.md`. Put new work in this `scene_concept` folder (or a clearly named subfolder beside the existing drafts).
- Keep markdown and SVG as **CRLF**. Leave the work **uncommitted** unless Cronus explicitly asks for a commit.
- Do not invent new quests, biomes, or travel connections that contradict the locked decisions (especially no sewer–Academy path).
- NPC names and flavor lines in the brief are suggestions, except where noted as existing (Charker, the coffee-and-beer quest, Prof Toby as an existing NPC).
- Cassette Beasts was a **level-design** reference only (compact themed spaces, environmental systems, shortcuts that stay open, readable silhouettes). Do not copy their assets, architecture, characters, or puzzles beat-for-beat. Sources are listed in §11 of the brief.

---

## What "concept architecture elaboration" can usefully add

Without reopening locked decisions, a later pass can deepen:

- Massing, structural logic, and how each tier is built (what holds the cistern, how the industrial hall is framed, how the waterfall shaft reads in section).
- Circulation diagrams, sightlines, camera-framing notes, and landmark placement at a finer grain than the graybox.
- Material / kit breakdowns for brick, steel, water, steam, and the Academy basement overflow dressing.
- A tighter T4 Deep Works architectural language (pump hall, catwalks, plate field, lift, portal niche, cavern gate).
- Clarifying drawings of the overflow as a **cause-and-effect** relationship, not a player path.

Leave the three open questions listed above as open questions, unless Cronus answers them first.
