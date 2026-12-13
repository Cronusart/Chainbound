# Sewer Scene Design Brief (PROPOSAL)

**Status:** Proposal only. This pack is a mood board, wireframe and rough-draft map reference for the stage designer. Nothing here is approved scope, and no gameplay code, scenes or prefabs were changed.

**Audience:** stage / level / sprite authoring.

**Scope:** scene-level layout, traversal, landmarks, props, lighting and entry gating as world state. **Boss-fight mechanics are out of scope** (no wave composition, no Backlog combat, no heals between waves, no core unit). The cavern appears only as a room / space.

**Date:** 2026-12-02, revised after Cronus's scene-only answers (t141u).  
**Working scene name (proposal):** `Sewers` — **one scene**, no in-level scene splits.

**Parent design doc (left in place, not moved):** [`../../SEWER_LEVEL_CONCEPTS.md`](../../SEWER_LEVEL_CONCEPTS.md)  
**Original concept stills (left in place):** [`../../SewerConcepts/`](../../SewerConcepts/)  
**Rough-draft maps:** [`map_draft/`](map_draft/)

Labels used here:

- **[EXISTS]:** verified in the project, with the path cited.
- **[NEW]:** a component, asset or hook that does not exist yet.
- **[SUGGESTION]:** an invented name, line or number for Cronus to accept, change or cut.

## Decisions recorded (Cronus, t141u)

| Topic | Decision |
|---|---|
| Sewer key | **Consumed at the lid** when the entrance is unlocked |
| Quest | `sewer_unclog` is **its own quest**, available only after `coffee_and_beer` is completed |
| How the quest starts | **The Professor** asks the player to visit **Charker at the Academy**. Meeting Charker is how the player is briefed and granted the lid key. Proposed pointer NPC: **Prof Toby**, after the coffee-and-beer handoff [SUGGESTION, see §4] |
| Charker's brief | The Academy basement is flooded. He asks the player to check the problem and grants the sewer lid key |
| Academy basement | **Not physically connected** to the sewers. It is a **separate space**, reached by a **stairway from the Academy**. The clog causes a **plumbing overflow** in the basement. There is **no ladder or shortcut from the sewer into the Academy** |
| Plunk | **Not the boss.** Plunk remains the **proposed plumber NPC** in Tier 1 (the parent conversation already clarified this) |
| Tier 4 look | **Industrial sewage works:** pump machinery, heavy steam, syncopated / timed pressure plates, heavy steel pipes, equipment, valves. Stick to the mood-board palette and pixel-on-low-poly language |
| Map drafts | Rough iso + ortho drafts, informed by Cassette Beasts level-design principles, in our established visual aesthetic (see §11 and `map_draft/`) |

**Defaults still marked as proposals** (not answered in t141u, kept as open questions in §9):

- **Sanctuary portal:** default to **Tier 4 only**, just before the cavern gate, as a rest / orientation point. A second portal at the T2 hub is not assumed.
- **Waterfall drop:** default to an **in-scene raft ride** (the set-piece). A fade-and-teleport remains a Seeker performance fallback if the shaft is too tall.

---

## 1. Chosen layout (recorded)

The **Long Drop** four-tier backbone, plus:

- a **Hub Cistern on Tier 2** with two spoke tunnels
- **one diverter on the Tier 3 raft run**

Other v1 layouts (full hub-as-the-whole-level, full flow-loop) were **not chosen**. See the appendix in the parent concepts doc.

Use [`WIREFRAME_LAYOUT.png`](WIREFRAME_LAYOUT.png) (and the [`.svg`](WIREFRAME_LAYOUT.svg)) plus [`map_draft/`](map_draft/) as the graybox plan. Plans are **not to scale**. A proposed grid step is about **10 m**. Tiers should be **offset sideways** so the top-down camera rarely frames two tiers at once.

| Tier | Name [SUGGESTION] | Intent | Exit |
|---|---|---|---|
| Entry (Loomville) | Raised lid beside the Loom Lab | Town-scale landmark; locked until the key is used and consumed | `SceneTransitionTrigger` into `Sewers` |
| T1 | Upper Drains | Teach water, the first valve, and one slow hydraulic plate. Narrow, phone-readable corridors | Plate stairs down into the hub |
| T2 | Hub Cistern | The largest indoor volume until the cavern. Two spokes. Water steps **Full → Low → Dry** | Raft dock (one-way) |
| T3 | The Falls | On-rails plank raft, **one diverter**, one-way waterfall | Default: in-scene ride into the T4 splash pool (fade-teleport is a fallback / open question) |
| T4 | Deep Works | Industrial pump hall: heavy steel, steam, syncopated timed plates, valves and equipment. Service lift back to T2. Default Sanctuary portal (proposal) | Gate into the cavern |
| Cavern | Space only | Largest chamber. Clog mass, outflow pipes, platform, valve pillars — **set dressing / landmarks**, not a fight board. **Dead end for traversal:** no playable path into the Academy | Scene complete / return the way you came (via shortcuts) |
| Related space (not in `Sewers`) | Academy basement | Separate room in `Academy_Interior`, reached by a **stairway from the Academy**. Overflow from the clog floods it; after the clog is cleared, the flood recedes and the binding press is usable | Not a sewer connection |

---

## 2. Area-by-area intent

### 2.1 Loomville entry [EXISTS objects; NEW lock hookup]

Verified in `Assets/Scenes/Loomville.unity`, both under the `Buildings` object, about **23.5 m** apart on the ground and about **12.8 m** apart in height (the entrance is raised):

| Object | What it is | Notes |
|---|---|---|
| `signal_lab` | Prefab `Assets/Prefabs/World/Buildings/signal_lab.prefab` — the **Loom Lab** | Local position about (-79.9, 26.41, 29.12). `lab_trigger` loads scene `loom_lab` at spawn `lab_from_loomville` |
| `Raised_Sewer_Entrance` | Prefab from `Assets/Sprites/Loomville/Raised_Sewer_Entrance.obj` | Local position about (-101.44, 39.19, 38.58) |
| `Sewer_Lid` | Prefab from `Sewer_Lid.obj` | Nested under `LidAnchor` inside the entrance |
| `loomville_from_loomlab` | SpawnPoint `loomville_from_lab` | Return from the lab; root of the scene |

Neither sewer object has a door, trigger or interact component today. They are static meshes.

**Look:** a raised brick plinth, a round iron lid, a padlock while locked, a ladder once open. Sit it clearly **beside** the lab so the two landmarks read as a pair. See mood-board image 01 (and the caveat on stray sign lettering). The key is **used up at this lid**.

### 2.2 Tier 1 — Upper Drains

Narrow wet brick tunnels with a shallow **wading channel** down the middle and stone walkways on each side. Amber caged lamps. Daylight (and later moonlight) shafts through **street grates** from Loomville. The first **single hydraulic plate** on a slow 4-beat metronome (2 up, 2 down), lined up flush so the player can **walk on** — do not require the hold-and-release jump. **Plunk** [SUGGESTION] stands by the first valve. A **shortcut grate** later leads back toward the Loomville entry.

Missed plates drop the player into sewage; a `WaterRespawnZone` [EXISTS] with a per-room `spawnIdPrefix` (for example `sewer_t1_plates_`) returns them nearby. No damage, no RAM cost from a miss.

### 2.3 Tier 2 — Hub Cistern

A round chamber with a ring walkway, **painted water-level marks** on the walls, and a **gauge** at each valve.

- **Spoke: Pump Hall** — synced plates (stairs, piston pairs). Valve 1 lowers the hub to **Low**.
- **Spoke: Lockworks** — gate puzzle using `DoorController` [EXISTS]. Valve 2 lowers the hub to **Dry**.

Dry reveals the floor route and the **raft dock**. Draining should always open something and never strand the player. Persistent flags [SUGGESTION]: `world.sewer.hub.valve1_open`, `world.sewer.hub.valve2_open`.

This is the Cassette Beasts-style "water system" room: changing the cistern rewrites which routes exist, the way Waterloop Station's grates and waterwheel rewrite access (see §11).

### 2.4 Tier 3 — Raft run, diverter, waterfall

An on-rails `PlankRaft` [NEW] at a fixed speed, **three lanes** steered with the movement pad. Spare planks stacked at the dock (props, not inventory).

**One diverter** at the dock: a lever, a flap gate, and a **pictogram arrow plate** (no words).

- **Branch A:** secret alcove (a unique pickup via `WorldPickupGrant` [EXISTS], `world.pickup.sewer.*`) that **loops back to the dock**.
- **Branch B:** the **big waterfall** — the major vertical beat. **Default [proposal]:** the raft spline continues down the face in-scene, with a camera shot, and lands in the T4 splash pool. A fade-and-teleport remains a Seeker fallback if the shaft is too tall (**still an open question**).

The drop is **one-way**. The way back up is the T4 service lift. A wipeout uses `WaterRespawnZone` back at that run's start dock, with a fresh plank. No RAM cost.

Waterfalls should use the existing scrolling-UV shader (`WaterfallScroll.shader` [EXISTS]), not a particle sheet. Ambience: `waterfall_ambience` [EXISTS].

### 2.5 Tier 4 — Deep Works (industrial)

This is the industrial heart of the sewage system. Stick to the mood-board palette (brick, verdigris, amber, green-brown water) but shift the materials toward **heavy steel, rust, and steam**.

**Graybox and author:**

- A pump hall of large-diameter steel pipes, pump housings, flywheels, pressure tanks, catwalks
- **Heavy steam** (low-count pooled particles) from pistons, vents and pipe joints
- A field of **syncopated / timed hydraulic plates** (a 5-beat cycle in a 4-beat room), walk-on and flush, lamps telegraphing red → amber → green
- Clusters of heavy valves and gauges, grated floors, industrial amber lighting in steam haze
- A **service lift** shortcut back to T2 (`world.sewer.shortcut.t4_lift` [SUGGESTION])
- A **Sanctuary portal** [proposal, default here] as a rest niche before the cavern gate
- A heavy door / gate onward into the cavern
- Wider camera so two or three plates are visible at once

See `map_draft/iso/` for the new Deep Works concepts and the level-model still. There was no T4 still in the original mood board; these drafts fill that gap.

### 2.6 Cavern — space only

The largest chamber, where several outflow pipes converge. Landmarks: a lumpy **clog mass** (sludge, planks, rope, crates, faint teal fragments), a flat stone platform, three **valve pillars**, bioluminescent fungus.

Do **not** block this space out as a combat arena with wave marks. Encounter design is later. Image 09 is the space reference. Image 13 may be used only for the clog mass's shrinking silhouettes and debris language (see caveats).

**No playable exit to the Academy.** The cavern is the bottom of the sewer. Players leave by the T4 lift and the earlier shortcuts, back to the Loomville lid.

### 2.7 Academy basement — a related space, not a sewer exit

Existing scene `Academy_Interior.unity` already has `BasementCollider` and `BasementCollider (1)` blocking the basement. The basement is reached by a **stairway from the Academy**, not from the sewers.

The clog in the cavern causes a **plumbing overflow** here: backed-up drains, flooded floor, the bindery workshop "taking up swimming" (Charker's existing line). After `world.academy.basement.restored` [SUGGESTION], the flood recedes, those colliders turn off, and the **binding press** is the hero prop of a dry room.

Mood-board image 10 (`10_exit_academy_basement_press.jpg`) is **reframed**: it is a concept of the **restored basement as a separate Academy space**, not a sewer exit. If a hatch or drain appears in that still, treat it as a **flooded plumbing fixture**, not a travel connection. Do not author a ladder from the cavern into this room.

---

## 3. Traversal and connections

**Required flow (solid on the wireframe):**  
Loomville lid → T1 → T2 hub (spokes in either order, water lowers) → raft dock → diverter Branch B → waterfall → T4 → cavern.

**Return flow:** cavern → T4 lift → T2 → T1 grate → Loomville lid. There is **no** path from the sewer into `Academy_Interior`.

**Shortcuts (dashed, persistent once opened) [SUGGESTION]:**

- `world.sewer.shortcut.t1_grate` — T1 grate back toward the entry
- `world.sewer.shortcut.t4_lift` — T4 service lift back to T2

**One-way gates:** the raft leaving the dock, and the waterfall drop.

**Safe-fails:** `WaterRespawnZone` [EXISTS] under plate fields and under the raft run, with per-room spawn prefixes. `SpawnService` / `SpawnPoint` [EXISTS] for entries and shortcuts.

**Player movement [EXISTS]:** `PlayerMovement3D` is a Rigidbody top-down hopper (hold-and-release jump). There is **no moving-platform carry and no climbing** today. Plates should be walk-on and flush. A `PlatformCarry` component is [NEW] and is the main technical risk for plates — the graybox can still place the volumes now.

**Camera [EXISTS]:** `CameraZoneTrigger` + a `CameraProfile` per tier. Wider framing in plate rooms. A `CameraShotController` shot for the waterfall. `FadeOccludersBetweenCameraAndPlayer` / `CinematicOccluder` for stacked pipes and walkways.

---

## 4. Entry gating as world state (proposal)

Built on existing quest, item and door patterns. Several pieces are still [NEW].

**Step 0 — coffee and beer completes [EXISTS].**  
Quest `coffee_and_beer` (`Assets/Scripts/Narrative/Quests/Quest_CoffeeAndBeer.asset`) has `autoCompleteWhenObjectivesComplete: 1`. The last objective, `deliver_to_toby`, is completed in `coffee_toby_handoff_sequence`, which also sets **`world.coffee.toby_delivery_accepted`**. Use quest lifecycle **Completed** as the gate, with that flag as a backup.

**Step 1 — the Professor sends the player to Charker [NEW].**  
Cronus: the Professor asks the player to visit Charker at the Academy, which is how they are put on this problem. **Proposed pointer [SUGGESTION]:** Prof Toby, because he is the handoff at the end of `coffee_and_beer`. A new rule on Toby's profile (coffee Completed, `world.sewer.key_granted` still false) points the player to Charker at the Academy. `sewer_unclog` may become **Available** here, and start when Charker is spoken to.

**Step 2 — Charker briefs and grants the key [NEW].**  
A new rule on `prof_charker_academy_profile.asset`: coffee Completed, and `world.sewer.key_granted` is false. He explains that the basement is flooded from a sewer-pipe / overflow problem (his existing flooded-bindery line can stay as the lead-in), asks for help, starts quest `sewer_unclog`, grants `sewer_key` with `Step_ApplyProfileItemDelta` (idempotency `quest:sewer_unclog:sewer_key`), shows the obtain popup, and sets `world.sewer.key_granted`. The existing flooded-bindery line stays as the default until then.

**Step 3 — the key item [NEW].**  
Catalog entry `sewer_key`, `PlayerItemCategory.Quest`, max stack 1, in `PlayerItemCatalogSeed.cs`, **plus** a Supabase allow-list migration (same pattern as `coffee_beans` in `20260930120000_profile_item_delta.sql`). Flavor [SUGGESTION]: "Heavy. Smells like a bad decision."

**Step 4 — unlocking the lid, key consumed [NEW host + existing pieces].**  
`DoorController` [EXISTS] has **no lock state**, and `DoorTrigger` has **no condition**. Follow the Mart closed-door intercept pattern (`CoffeeMartGateAuthoring`: `SeqTrigger_MartDoorClosed`, `TransitionCollider`). Without the key: a locked line. With `sewer_key` in the bag (`bagItemPredicates` on `QuestInteractionResolver` [EXISTS]) and `world.sewer.entry_unlocked` still false: **consume** `sewer_key` (`Step_ApplyProfileItemDelta` consume, same idempotency family, for example `quest:sewer_unclog:sewer_key_used`), set `world.sewer.entry_unlocked`, swing `Sewer_Lid` with `DoorController` (Swing, hinge at the lid edge), hide the padlock with `WorldPresenceBinding` / `ProfileWorldFlagObjectGate` [EXISTS], and arm the descend trigger.

**Step 5 — descending [EXISTS trigger type; NEW scene and spawns].**  
`SceneTransitionTrigger` (RequireInteract), target scene `Sewers`, spawn `sewers_from_loomville`. A matching `loomville_from_sewers` SpawnPoint sits beside the entrance for the way back.

**Gaps to flag for later implementation (not for this graybox blockout):** `sewer_key` catalog + migration; `Quest_SewerUnclog`; Toby (or whichever professor) pointer rule; whether a `QuestInteractionProfileSO` can sit on a non-NPC prop (the Mart used sequence triggers — that is the fallback); an optional small `FlagGatedDoor` helper.

---

## 5. NPC placement (scene only)

All sewer-resident names and lines below are **[SUGGESTION]**. "Gus" was retired because the name is taken. **Plunk is the proposed plumber NPC in Tier 1, not the boss.**

| NPC | Where | Role in the space |
|---|---|---|
| **Plunk** (proposed) | T1, by the first valve | The plumber who went down and did not come back up. Teaches valves. Sprite concept: image 11 |
| Tilly | T1 plate room | Points at the plate hiss / lamp telegraph |
| Old Moss | T2 hub ring | Talks about draining vs filling the cistern |
| Wick | T1 / T2 near the gas-y stretches | A one-line status tip (keep placement even if combat copy comes later) |
| Pell | T3 raft dock | Points at the plank and the falls |
| Brother Dregs | T4, by the Sanctuary portal (default placement) | Points at the portal |

Tone (standing rule): short Pokémon Red lines, dry Graveyard Keeper humor, one-word choice buttons, real in-game terms. Full line drafts live in the parent concepts doc; this pack only needs **where they stand**.

**Academy (outside the sewer scene):** Prof Toby (proposed) points the player at Charker. Charker, in `Academy_Interior`, briefs the overflow and grants the key. Neither lives in the sewers.

---

## 6. Props, tiles and objects to author

Match the project's **pixel-art textures on low-poly 3D** (Crocotile), as in `Assets/Sprites/Loomville/Loomville_bonkhouse.png`, and 24×24 chibi NPCs, as in Charker's idle frames. Concept stills and map drafts are AI or diagram references, not final art.

**Reuse if you can [EXISTS]:** `Raised_Sewer_Entrance`, `Sewer_Lid`, `WaterWaves_Sewers.mat`, `WaterfallScroll.shader` / `.mat`, `WaterPatchGrid`, `waterfall_ambience`, `DoorController`, street-adjacent Loomville / lab materials.

**Hero props (see the mood board, the T4 drafts, and image 12):**

- Raised entrance plinth, round lid, padlock, ladder down from the lid, brass `sewer_key`
- Hydraulic plate (riveted iron, two pistons) with a caged lamp in red / amber / green, plus a steam puff
- Valve wheel in closed / turning / open, plus a seized mossy variant; pressure gauges
- Diverter lever, flap gate, pictogram arrow plate (no letters)
- Plank raft (mismatched boards, rope, hooks) and a dockside spare-plank stack
- Cistern wall **level marks**, ring walkway, stairs revealed when Dry
- Street-ceiling grates with light shafts; floor grates
- Verdigris copper and rusty iron pipes (straight, elbow, T, leaking, wall outflow)
- **T4 industrial kit:** large steel pipes, pump housings, flywheels, pressure tanks, catwalks, steam vents, heavy valve clusters, grated flooring
- Caged amber lamp and a broken flickering lamp (`ServerLightFlicker` [EXISTS] can drive the broken one)
- Stone and iron **internal** ladders / catwalks (not a cavern-to-Academy climb)
- Crates, broken crate, barrel, rope coil, soggy plank-and-paper debris, moss, mushrooms, puddle decals
- Pictogram signs only: arrow, water, hazard triangle, ladder — **no worded or branded signs**
- Sanctuary portal housing (match existing sanctuary language), placed in T4 by default
- Cavern clog mass, outflow pipe mouths, valve pillars
- Binding press and archive shelves for the **Academy basement** (separate space); mop, bucket, overflowing drain / backed-up plumbing as overflow dressing, not as a travel hatch

**Tiles / materials:** wet red-brown brick in T1–T3; heavy steel, rust and steam in T4; green-brown sewage water (`WaterWaves_Sewers.mat`); amber lamp emission; cream / sage academy wood for the restored basement. Palettes are sampled on [`MOOD_BOARD.png`](MOOD_BOARD.png).

---

## 7. Lighting, mood and audio

- **Indoor** for the whole `Sewers` scene: `IndoorZoneTrigger` + an `IndoorVisualProfileSO` per tier [EXISTS].
- Amber work-lamp pools; `EmissionPulse` [EXISTS] (or a beat-driven variant [NEW]) on plate lamps.
- T4: stronger steam haze, industrial bounce light off steel, fewer cozy brick shafts and more practical fixtures.
- `SceneFogOverride` [EXISTS] in the deep and the cavern.
- `ServerLightFlicker` on broken lamps.
- `WindowBeamController` shafts through street grates in T1, following TimeOfDay (daylight by day, moonlight by night) if that hooks up cleanly.
- `DustMoteApplier` or a damp-mist variant; low-count drip and steam particles, pooled.
- `FanSpin` on ventilation fans if you place any.
- Audio: `sewer_ambience` [NEW] (drips, distant flow, pipe groans); T4 adds hiss, pump thuds and steam; `waterfall_ambience` [EXISTS] at the falls; splash footsteps through `MovementSurfaceVolume` [EXISTS]; plate hiss and clunk [NEW]; a sewer track entry in `SceneSoundtrackCatalog` [NEW].

**Performance (Seeker, one scene):** Mobile or Low water-shader presets; one water plane per visible area; scrolling-UV waterfalls, not particle sheets; kinematic plates with simple box colliders and one `RhythmConductor` per area [NEW]; bake lighting; few realtime lights; occlusion culling in tunnels; NavMesh only where NPCs walk. A `TierActivator` [NEW] can keep only the current tier and its neighbors active. `OverworldStreamVolume` [EXISTS] is a fallback if memory demands it later — it would split the level into chunks, so do not assume it for the first graybox.

---

## 8. Image index and caveats

Stills in [`images/`](images/) are **copies**, flow-ordered. The originals in `Docs/Design/Levels/SewerConcepts/` were not moved or deleted. New T4 and map drafts live in [`map_draft/`](map_draft/).

| # | File | Use |
|---|---|---|
| 01 | `images/01_entry_locked_and_open.jpg` | Loomville lid beside the lab, locked vs open |
| 02 | `images/02_t1_upper_drains.jpg` | T1 tunnel mood |
| 03 | `images/03_hydraulic_plate_lamp_states.jpg` | Plate low / rising / high and lamp colors |
| 04 | `images/04_t2_hub_cistern_full_vs_drained.jpg` | Hub cistern Full vs Dry |
| 05 | `images/05_valve_wheel_states.jpg` | Valve states + seized variant |
| 06 | `images/06_t3_plank_raft.jpg` | Raft docked, riding, exploded |
| 07 | `images/07_t3_raft_diverter.jpg` | Diverter junction |
| 08 | `images/08_t3_sewage_waterfall_drop.jpg` | Waterfall drop |
| 09 | `images/09_cavern_space.jpg` | Cavern as a **space** (outflows, clog, platform). Ignore any read of a surface exit |
| 10 | `images/10_exit_academy_basement_press.jpg` | **Reframed:** restored **Academy basement** (separate space, stairway from the Academy). Not a sewer exit. Any hatch is overflow plumbing, not a travel connection |
| 11 | `images/11_npc_plunk_plumber.jpg` | Plunk, the **proposed plumber NPC** (not the boss) |
| 12 | `images/12_prop_sheet.jpg` | Authoring kit |
| 13 | `images/13_clog_visual_SPACE_REFERENCE_ONLY.jpg` | Clog mass shrinking states — **space reference only** |

**Caveats (also marked on the mood board):**

1. **Image 01 — stray sign lettering.** A tiny warning sign in the locked panel picked up letters. Do not author branded or worded signs. Pictograms only.
2. **Image 02 — painterly lighting.** More cinematic than the project's pixel-on-low-poly look. Use it for mood, wet brick, lamp color and channel layout — not as a lighting or texture target.
3. **Image 13 — space reference only.** The right-hand padlock silhouette was a stand-in and is **not Keyper** (or any enemy). Do not treat the three panels as wave compositions, rosters or boss-fight direction. The clog mass, waterline and debris are fair game for set dressing. Image 09 is the cavern space reference.
4. **Image 10 — not an exit.** Authored before the "no physical connection" decision. Use it for the restored press room only.

Map-draft stills are rough and may flatten vertical offsets; trust the ortho plans and the wireframe for topology if an iso pictorial and a plan disagree.

---

## 9. Scene-only open questions

Resolved in t141u and removed: key consume vs keep; own quest vs bindery stage; plumber-vs-boss confusion around Plunk; sewer–Academy ladder / two-way shortcut; T4 having no visual direction.

Still open (defaults above are proposals):

1. Sanctuary portals: is **Tier 4 only** (the default) enough, or should the **T2 hub** also have one?
2. Waterfall: lock in the **in-scene ride** (the default), or use a **fade-teleport** on the longest drop for Seeker performance?
3. Is **Prof Toby** the right Professor to send the player to Charker, or should a different Academy NPC do that pointer?

---

## 10. Suggested graybox order (scene only)

1. Block out all tiers in **one** `Sewers` scene, with sideways offsets, starting from the Loomville lid transition. Do **not** join the cavern to `Academy_Interior`.
2. Place spawn points, `WaterRespawnZone` volumes, camera zones and a first-pass lighting volume per tier.
3. Rough in the T2 cistern water-height marks (even as three static meshes) and the T3 raft path / diverter fork / waterfall.
4. Block T4 as an industrial pump hall (machines, steam volumes, plate field, lift, portal niche, cavern gate).
5. Leave plate and raft **mechanics** for a later prototype; volumes and paths can be represented now.
6. Leave encounter volumes and the cavern as space. Do not block out a boss-fight layout yet.
7. In `Academy_Interior`, treat the basement as a separate stairway-accessed room with overflow dressing, unlocked later by the restoration flag.

---

## 11. Cassette Beasts principles adopted (not their assets)

These are level-design habits borrowed for the sewer graybox. **Do not copy Cassette Beasts art, architecture, characters, or puzzles beat-for-beat.** Our look stays on the mood board: pixel-art textures on low-poly 3D, our palette, our props.

1. **A compact, themed "station," not a sprawling wilderness.** Mer-Line stations are short, distinct interiors, usually unlocked from the overworld, with their own monster set and a culminating chamber (Platform B). **Apply:** one `Sewers` scene; each tier is a readable chunk; the cavern is the culminating **space** (fight design is out of scope here). Source: [Mer-Line station](https://wiki.cassettebeasts.com/wiki/Mer-Line_station).

2. **The dungeon unlock is an overworld beat.** Stations are typically opened by a task outside, then entered. **Apply:** completing `coffee_and_beer`, being sent to Charker, and consuming the lid key in Loomville are the unlock beat, all before the `Sewers` scene. Same source.

3. **Inside, gate with environmental verbs, then leave shortcuts open.** Recording a monster in Cassette Beasts grants a permanent traversal tool (glide, dash, swim, and so on) that opens routes and carves shortcuts; a flipped lever often stays available on a return visit (Cherry Cross). **Apply:** after the lid key is spent, the sewer uses plates, valves, cistern water levels, the raft and the diverter — not a chain of new keys. The T1 grate and T4 lift stay open. Sources: [overworld abilities guide](https://www.thegamer.com/cassette-beasts-overworld-puzzle-abilities-guide/), [Cherry Cross Station](https://wiki.cassettebeasts.com/wiki/Cherry_Cross_Station).

4. **A visible environmental system that rewrites the space.** Waterloop Station asks the player to lower grates so a stream can run a waterwheel and unlock the next platform. **Apply:** T2's Full → Low → Dry cistern reveals floors and the raft dock; the T3 diverter chooses the current's path; T4's timed plates are a compact, readable rhythm room. Source: [Waterloop Station](https://wiki.cassettebeasts.com/wiki/Waterloop_Station).

5. **Compact interconnected rooms with distinct silhouettes and landmarks.** Glowcester Road is a short linear switch-and-platform cave; Cherry Cross is a handful of tight trial rooms. **Apply:** each tier should have a unique silhouette (channels, the round hub, the Y-canal and falls, the industrial hall, the cavern) and a landmark (the lid, Plunk's valve, the gauges, the diverter, the waterfall, the pump stacks, the clog mass). Sources: [Glowcester Road Station](https://wiki.cassettebeasts.com/wiki/Glowcester_Road_Station), [Cherry Cross Station](https://wiki.cassettebeasts.com/wiki/Cherry_Cross_Station).

6. **A rest / orientation point before the culminating chamber.** Stations have an attendant and Platform A before Platform B. **Apply (proposal, default):** one Sanctuary portal in T4, just before the cavern gate. A second portal at T2 is still an open question. Source: [Mer-Line station](https://wiki.cassettebeasts.com/wiki/Mer-Line_station).
