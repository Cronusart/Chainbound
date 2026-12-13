# Sewer Level — Design Concepts v2 (PROPOSAL)

**Status:** Proposal only. Nothing here is approved scope, and no code, scene or asset changes were made.
**Revised:** 2026-11-26, after Cronus answered the v1 open questions.
**Scene:** one scene, `Sewers` (working name). There are no in-level scene splits (§7).

Labels used throughout:

- **[EXISTS]**: verified in the repo, with the path cited.
- **[NEW]**: a component, asset or rule that doesn't exist yet.
- **[SUGGESTION]**: an invented name, line or number for Cronus to accept, change or cut.

## Decisions recorded (Cronus, 2026-11-26)

| Topic | Decision |
|---|---|
| Layout | The **Long Drop** four-tier backbone, with the **Hub Cistern on Tier 2** and **one diverter on the Tier 3 raft run** |
| Boss | **The Backlog is a wave of enemies**, not one big monster |
| Gating | The sewer entry sits **next to the Loom Lab in Loomville**. It stays **locked until Prof Charker assigns the quest**. That's only possible **after `coffee_and_beer` is completed**. Charker gives the player a **sewer key** that unlocks the entry |
| Scenes | **One scene.** Waterfall drops are in-scene raft rides or teleports |
| Concept art | Go ahead (see §10) |

---

## 0. What the project already has (research summary)

| Area | Found | Path |
|---|---|---|
| Story hook | Prof Charker: "The basement is flooded, so the workshop has taken up swimming" / "The old sewer pipes are acting up again" / "Plumbers should be on their way." | `Assets/Scripts/NPC/Interaction/Academy/ProfCharker/Dial_ProfCharker_FloodedBindery.asset` |
| Planned follow-up | "A later bindery quest can add a profile rule without replacing this NPC." | `Assets/Scripts/Editor/ProfCharkerAuthoring.cs` (~line 147) |
| Charker's profile | `prof_charker_academy_profile.asset` (`QuestInteractionProfileSO`), npcId `prof_charker`, in `Academy_Interior` | `Assets/Scripts/NPC/Interaction/Academy/ProfCharker/` |
| Basement blocker | `BasementCollider`, `BasementCollider (1)` | `Assets/Scenes/Academy_Interior.unity` |
| Bindery role | Binds a Chainling dossier into a Bound archive book. No Press Charge. | `Docs/Specs/Economy/BINDERY_FOLIO_AND_PRESS_CHARGE_v1.md` |
| Sewer entry and Loom Lab | See §1.1 for the exact objects and positions | `Assets/Scenes/Loomville.unity` |
| Water | `WaterWaves_Sewers.mat`, `WaterfallScroll.shader/.mat`, the `WaterPixelArt` shader with Mobile and Low presets, `WaterRespawnZone`, `WaterStreamInteractor`, `MovementSurfaceVolume` | `Assets/Scripts/World/Environment/Runtime/Water/`, `.../Runtime/MovementSurfaceVolume.cs` |
| Player | `PlayerMovement3D`: Rigidbody top-down movement with a hold-and-release hop. **No moving-platform carry, no climbing.** | `Assets/Scripts/Movement/PlayerMovement3D.cs` |
| Doors and gates | `DoorController` (Swing / SlideDouble / SwingDouble with UnityEvents; **no lock state**), `DoorTrigger` (auto or interact; **no condition**), `SceneTransitionOnDoor`, `SceneTransitionTrigger`. The Mart's closed-door intercept pattern (`SeqTrigger_MartDoorClosed`, `TransitionCollider`) is a working precedent | `Assets/Scripts/World/Doors/`, `Assets/Scripts/Core/Services/SceneTransitionTrigger.cs`, `Assets/Scripts/Editor/CoffeeMartGateAuthoring.cs` |
| Quest gating | `QuestInteractionResolver` rules can require quest lifecycle masks (including `Completed`), world-flag predicates and **`bagItemPredicates`** (item quantity checks through `ProfileBagQuantity`) | `Assets/Scripts/Interactable/QuestInteractionResolver.cs` |
| Items | Quest items are defined in `PlayerItemCatalogSeed.cs` (`PlayerItemCategory.Quest`, for example `coffee_beans`, `cold_beer`, `tobys_delivery`, `lucky_crayon`) **and** allow-listed server-side | `Assets/Scripts/Combat/Runtime/Data/PlayerItemCatalogSeed.cs`, `Supabase/migrations/20260930120000_profile_item_delta.sql` |
| Grant step | `Step_ApplyProfileItemDelta` (idempotency key, grants and consumes, writes `lastItemDeltaOk`), `Step_ShowItemObtain` | `Assets/Scripts/Narrative/Sequences/Steps/` |
| Flags and steps | `Step_SetProfileWorldFlag`, `Step_StartQuest`, `Step_StartEncounter` (writes `lastEncounterOutcome`: Win / Lose / Escaped / Capture), `Step_SetColliderState`, `Step_EnableGameObject`, `Step_PlayCameraShot`, `Step_LockInput`, `ConditionWorldFlag`, `ConditionQuestState`, `ProfileWorldFlagObjectGate`, `WorldPresenceBinding` | `Assets/Scripts/Narrative/...` |
| Boss support | `ManualEncounterProviderSO` (roster list, `difficulty`, `fleePolicy`, `bossIntroDialogueAsset`, `capturePolicy`, `victoryKnownGrants`), `EncounterFleePolicy` (Boss can't be fled by default), `BOSS_ONLY` tag, `BossTell` event, `CombatState.isBossBattle` | `Assets/Scripts/Chainlings/Encounters/`, `Assets/Scripts/Combat/Runtime/Data/` |
| Boss precedent | Cofi Lootwak: the `coffee_cofi_lootwak` encounter, flags `world.coffee.cofi_lootwak.defeated` / `.player_lost`, and Zeb retry advice | `Assets/Scripts/Editor/CoffeeCourierHuntAuthoring.cs`, `Assets/Data/Combat/BattleProviders/CofiLootwak_Encounter.asset` |
| HP carry-over | PvE HP is saved after every battle (win, flee or defeat). The next battle starts at the saved HP. | `Docs/Specs/Combat/CHAINLING_HP_STATE.md` |
| Rewards | Server reward tiers `standard`, `elite`, `boss` per battle (RAM 3 / 15 / 50) | `Supabase/migrations/20261008231918_battle_reward_service_rpcs.sql`, `Docs/Specs/Security/EconomyAudits/01_RAM_ledger_and_balances.md` |
| Sanctuary | `SanctuaryLatchZone` (Hub/Portal), `SanctuarySpawnDirector`, `SanctuaryStateService` | `Assets/Scripts/World/Environment/Runtime/`, `Assets/Scripts/Core/Services/` |
| Camera and lighting | `CameraZoneTrigger`, `CameraProfile`, `CameraShotController`, `FadeOccludersBetweenCameraAndPlayer`, `IndoorZoneTrigger`, `SceneFogOverride`, `ServerLightFlicker`, `EmissionPulse`, `WindowBeamController` | `Assets/Scripts/Camera/`, `Assets/Scripts/World/Environment/` |
| Combat stages | Only `Jungle`, `Link1` and `Loomville` exist | `Assets/Prefabs/Combat/Stages/` |

**Gaps (all [NEW]):** hydraulic plate + rhythm clock + platform carry, plank raft, cistern level controller, valve interactable, `sewer_key` item, the sewer quest, a lock hookup on the lid, the wave sequence, a `Sewers` combat stage prefab, sewer encounter assets, sewer audio, and the dry-basement art.

---

## 1. Premise, entry and the gating chain

**Story, from existing lore:** the Academy basement holds the bindery and the press. It's flooded, and Charker blames the old sewer pipes. The sewer runs under Loomville, and its entry sits beside the Loom Lab.

**[SUGGESTION]:** the plumbers went down and never came up. One is the first tip NPC underground (§5.1). Something has packed the main line below the cavern: **the Backlog**, a clog full of Chainlings.

### 1.1 Where the entry is (verified in `Loomville.unity`)

| Object | What it is | Transform |
|---|---|---|
| `signal_lab` | Prefab instance of `Assets/Prefabs/World/Buildings/signal_lab.prefab`, the **Loom Lab building**. Its `lab_trigger` loads scene `loom_lab` at spawn `lab_from_loomville` | Child of `Buildings`. Local position (-79.9, 26.41, 29.12), rotated 180° on Y |
| `Raised_Sewer_Entrance` | Prefab instance (from `Assets/Sprites/Loomville/Raised_Sewer_Entrance.obj`) | Child of the same `Buildings`. Local position (-101.44, 39.19, 38.58). About **23.5 m from the lab** on the ground plane, and about 12.8 m higher (it's raised) |
| `Sewer_Lid` | Prefab instance (from `Sewer_Lid.obj`) | Child of `LidAnchor`, which is a child of the `Raised_Sewer_Entrance` instance. Local position (6.83, -0.02, 0.81), 90° Y hint |
| `loomville_from_loomlab` | SpawnPoint `loomville_from_lab` (return from the lab) | Root, (-40.28, 6.79, 52.3) |

Neither sewer object has a door, trigger or interact component today. They're static meshes.

### 1.2 Flag chain [mostly NEW, built on existing patterns]

**Step 0: coffee and beer completes [EXISTS].**
- In `coffee_toby_handoff_sequence` (`CoffeeCourierHuntAuthoring.AuthorTobyHandoffSequence`), the player hands over `tobys_delivery` (item delta key `quest:coffee_and_beer:toby_handoff`).
- That sequence sets `world.coffee.holding_tobys_delivery` to false and **`world.coffee.toby_delivery_accepted` to true**, and completes objective `deliver_to_toby`.
- `Assets/Scripts/Narrative/Quests/Quest_CoffeeAndBeer.asset` (`questId: coffee_and_beer`) has `autoCompleteWhenObjectivesComplete: 1`, so the quest's lifecycle becomes **Completed** there.
- **Proposed gate:** quest `coffee_and_beer` lifecycle = Completed. `world.coffee.toby_delivery_accepted` is the backup flag.

**Step 1: Charker assigns the quest [NEW].**
- Add a rule to `prof_charker_academy_profile.asset`: quest `coffee_and_beer` lifecycle mask `Completed`, AND `world.sewer.key_granted` is false.
- The rule runs `sewer_charker_assign_sequence`:
  1. `Step_PlayDialogue`: Charker's ask.
  2. `Step_StartQuest`: new `Quest_SewerUnclog.asset` (`questId: sewer_unclog` [SUGGESTION]).
  3. `Step_ApplyProfileItemDelta`: grant `sewer_key` ×1, idempotency key `quest:sewer_unclog:sewer_key`.
  4. If `lastItemDeltaOk` is true: `Step_ShowItemObtain`, then `Step_SetProfileWorldFlag` `world.sewer.key_granted` = true. Otherwise reset and retry, like the Toby handoff does.
- The existing flooded-bindery line stays as the default, and it's the only line he has before coffee is done.

**Step 2: the key item [NEW].**
- `Def("sewer_key", "Sewer Key", "<flavor>", PlayerItemCategory.Quest, PlayerItemEffectFamily.None, maxStack: 1)` in `PlayerItemCatalogSeed.cs`.
- It also needs a **new Supabase migration** adding `sewer_key` to the profile item delta allow-list, the same way `20260930120000_profile_item_delta.sql` lists `coffee_beans`.
- Flavor [SUGGESTION]: "Heavy. Smells like a bad decision."

**Step 3: unlocking the lid [NEW host + existing pieces].**
- Put an interact volume on `Raised_Sewer_Entrance`, using the Mart closed-door intercept pattern.
- **Without the key:** it plays a "locked" line. The intercept stays on.
- **With the key** (`bagItemPredicates`: `sewer_key` ≥ 1) and `world.sewer.entry_unlocked` false: run `sewer_lid_unlock_sequence`:
  1. Padlock SFX.
  2. `Step_SetProfileWorldFlag` `world.sewer.entry_unlocked` = true.
  3. `Sewer_Lid` swings open through a `DoorController` (Swing mode, `hingePivot` at the lid edge).
- A `ProfileWorldFlagObjectGate` or `WorldPresenceBinding` keyed on `world.sewer.entry_unlocked` hides the padlock prop, keeps the lid open on reload, and turns on the descend trigger.

**Step 4: descending.**
- A `SceneTransitionTrigger` (RequireInteract) [EXISTS] with target `Sewers`, spawn `sewers_from_loomville` [NEW spawn].
- A matching `loomville_from_sewers` SpawnPoint goes beside the entrance for the way back.

**Gaps:**
- `DoorController` has no locked state, and `DoorTrigger` has no flag or item condition, so the lock lives in the narrative or interaction layer as above. A small reusable `FlagGatedDoor` (a flag check that triggers `DoorController.Open`) would tidy this up [NEW, optional].
- **Verify:** that a `QuestInteractionProfileSO` can sit on a non-NPC prop host, not just an `NPCController`. The Mart door used sequence triggers instead, which is the fallback.
- Decide whether the key is consumed on unlock or kept as a keepsake (open question).

```mermaid
flowchart TD
    A[coffee_toby_handoff_sequence<br/>world.coffee.toby_delivery_accepted = true] --> B[Quest coffee_and_beer = Completed<br/>autoCompleteWhenObjectivesComplete]
    B --> C{Talk to Prof Charker<br/>rule: coffee Completed AND key_granted false}
    C --> D[Step_StartQuest sewer_unclog]
    D --> E[Step_ApplyProfileItemDelta +sewer_key<br/>key quest:sewer_unclog:sewer_key]
    E --> F[world.sewer.key_granted = true]
    F --> G{Raised_Sewer_Entrance interact<br/>bagItem sewer_key >= 1}
    G -->|no key| G1[Locked line]
    G -->|key| H[world.sewer.entry_unlocked = true<br/>Sewer_Lid DoorController opens]
    H --> I[SceneTransitionTrigger -> Sewers]
    I --> J[... tiers ... Backlog waves]
    J --> K[world.sewer.clog.defeated]
    K --> L[world.academy.basement.restored<br/>BasementCollider off, Charker new rule]
```

---

## 2. Chosen layout: The Long Drop, with a Tier 2 hub and a Tier 3 diverter

| Tier | Name [SUGGESTION] | Core idea | Exit |
|---|---|---|---|
| T1 | Upper Drains | Wading channels, the first single hydraulic plate on a slow beat, the plumber NPC, a valve shortcut grate back toward the Loomville entry | Plate stairs down into the hub |
| T2 | **Hub Cistern** | A round cistern with 2 spoke tunnels (Pump Hall: synced plates; Lockworks: valve and gate puzzle). Each spoke's valve lowers the hub one level (**Full → Low → Dry**). Dry shows the floor route to the Tier 3 dock | Raft dock (one-way) |
| T3 | The Falls | An on-rails plank raft run with **one diverter**. One branch leads to a secret alcove (pickup) and loops back to the dock. The other leads to the big waterfall | Waterfall drop (in-scene ride) |
| T4 | Deep Works | Fast syncopated plates around pump machinery, a service lift shortcut to T2, and the **Sanctuary portal** | Cavern gate |
| Cavern | The Backlog | The wave-sequence boss with valves between waves (§4) | Ladder into the Academy basement |

```mermaid
flowchart TD
    L[Loomville: Raised_Sewer_Entrance<br/>beside signal_lab] --> T1[T1 Upper Drains]
    T1 -->|valve| S1((Shortcut grate<br/>near entry))
    T1 --> H((T2 Hub Cistern<br/>Full))
    H --> P1[Spoke: Pump Hall<br/>plates] -->|valve 1| H2((Hub Low))
    H2 --> P2[Spoke: Lockworks<br/>gates] -->|valve 2| H3((Hub Dry))
    H3 --> DK[Raft dock]
    DK -->|raft| DV{T3 Diverter}
    DV -->|branch A| SEC[Secret alcove<br/>pickup] -->|loop| DK
    DV -->|branch B| WF[Big waterfall<br/>in-scene ride]
    WF --> T4[T4 Deep Works]
    T4 -->|service lift| H
    T4 --> SP{{Sanctuary portal}}
    SP --> C[Cavern: Backlog waves]
    C -->|world.sewer.clog.defeated| AB[Academy basement<br/>binding press]
```

The other layouts are not chosen and are trimmed to Appendix A.

---

## 3. Mechanic designs

### 3.1 Hydraulic plates on a rhythmic timer [NEW]

- **Components:**
  - `RhythmConductor`: one clock per area that all plates subscribe to.
  - `HydraulicPlate`: kinematic Rigidbody moved with `MovePosition`, states Low → Rising → High → Lowering, with a phase offset in beats.
  - `PlatformCarry`: applies the plate's movement to the grounded player. `PlayerMovement3D` has no platform support. **This is the top technical risk, so prototype it first.**
- **Patterns:**
  - Metronome (T1): 4 beats, 2 up and 2 down.
  - Stairs (T2 Pump Hall): 3 plates offset by 1 beat each.
  - Piston pair: opposite phases, so one is always up.
  - Syncopated (T4): a 5-beat cycle in a 4-beat room.
- **Telegraph:** a hiss 1 beat early plus a clunk at the stop (`SoundEventSO`), a lamp going red → amber → green (`EmissionPulse` or a beat-driven variant), a steam puff, and an optional `HapticFeedback` tick.
- **Mobile:** the top rest lasts at least 1.5 s early on and at least 1.0 s late. Plates are walk-on and flush, so no jump is required (the jump is hold-and-release). Add a short edge grace window.
- **Safe-fail:** `WaterRespawnZone` [EXISTS] under each plate field, with a per-room `spawnIdPrefix` (for example `sewer_t1_plates_`). It costs about 5 s, with no damage and no RAM loss.
- See concept image `03_hydraulic_plate_lamp_states.jpg`.

### 3.2 Plank raft and waterfalls (in-scene) [NEW]

- `PlankRaft`: on-rails spline movement at a fixed speed, with 3 lanes steered by the movement pad (`MobileInputManager` [EXISTS]). Input is locked to the raft during the ride (`InputLockService`, `Step_LockInput` [EXISTS]).
- **Waterfall drop, in-scene:** the raft spline continues down the falls face. A `Step_PlayCameraShot` [EXISTS] frames the drop, and the ride lands in the T4 splash pool. Players can't go back up except by the T4 service lift.
- **Fallback for very long drops:** a quick fade and teleport to a T4 SpawnPoint, the same way `WaterRespawnZone` teleports: lock input, move, blink, unlock. That hides geometry streaming and avoids authoring a huge vertical shaft.
- **Diverter (one, on T3):** a lever at the dock sets the spline branch index, and a painted arrow plate shows the state. Branch A loops back to the dock through a secret. Branch B is the falls. See `08_raft_diverter_junction.jpg`.
- **Wipeout:** a debris hit throws you off. A `WaterRespawnZone` returns you to that run's start dock with a fresh plank. No RAM loss.

### 3.3 Hub cistern fill and drain (Tier 2) [NEW]

- `CisternLevelController` with levels **Full / Low / Dry**. Each level lerps the water height (`WaterWaves_Sewers.mat`), switches walkway colliders and `WaterRespawnZone` volumes, and shows or hides doors.
- Valve 1 (Pump Hall) sets Low. Valve 2 (Lockworks) sets Dry. Both are saved as `world.sewer.hub.valve1_open` / `valve2_open`.
- Readability: painted level marks on the walls, plus a gauge at each valve. Draining always opens something and never strands the player.
- See `04_hub_cistern_full_vs_drained.jpg`.

### 3.4 Valves and shortcuts

- **Valve interactable** [NEW, small], built on `PlayerInteractor` [EXISTS]. It fires `DoorController` [EXISTS] UnityEvents, cistern levels and plates. See `05_valve_wheel_states.jpg`.
- **Persistent shortcuts:** T1 grate to the entry, T4 service lift to T2, and the post-boss ladder to the Academy basement, saved as `world.sewer.shortcut.t1_grate`, `.t4_lift`, `.basement_ladder`.

### 3.5 Pickups and secrets

- `WorldPickupGrant` [EXISTS] with `world.pickup.sewer.*` flags, using existing catalog items only (for example Signal Orbs). Spots: the Dry hub alcove, the diverter Branch A alcove, and a syncopated plate room reached by an optional jump.

---

## 4. Boss: The Backlog (a wave sequence)

**Concept:** the clog is a packed mass of Chainlings and junk. Each wave breaks off a layer. Between waves the player turns a cavern valve, the water drops and the clog visibly shrinks. Every enemy is an **existing species**. See `09_boss_cavern_clog.jpg` and `10_backlog_waves_and_clog_states.jpg`.

### 4.1 Proposed waves (3, plus an optional core)

| Wave | Name [SUGGESTION] | Roster (real species, type) | Why it fits | Proposed difficulty |
|---|---|---|---|---|
| 1 | Scum Line | **Deghoul** (Gas) + **Balloom** (Gas) | Sewer gas. Gas taxes AP (Taxed: next move +1 AP; GasSpike self-trade) | Elite |
| 2 | Debris Layer | **Cinislug** (Burned) + **Forkrook** (Forked) | Burned DoT pressure plus Forked spread, like junk breaking apart | Elite |
| 3 | Packed Core | **Humpacked** (Compressed) + **Keyper** (Encrypted) | Compressed soft wall plus Encrypted AP drain (MEVExtracted, EncryptedSeal): the "backlog" itself | **Boss** |
| 4? | The Core | **Open question:** a final "core" unit. Option a: none, and Wave 3 ends it. Option b: a new uncatchable species like Cofi, with its own `BOSS_ONLY` payoff | **Open question; no new species is assumed** | Boss |

- **Counterplay:** the tiers teach the answers. Gas loses to Encrypted, Burned, Frozen and Mined. Compressed loses to Node, Burned, Staked and Shard (`COMBAT_TypeProfiles.md`). Keyper, Cinislug, Kodiax, Minefolk and Marrowhead can all be caught on the way down.
- **Format:** each wave is a normal 2v2 battle (`ManualEncounterProviderSO.roster` with 2 entries). `capturePolicy` stays `Disabled` (the default), so wave enemies can't be caught.

### 4.2 Between waves (overworld, in the Cavern)

1. The player wins wave N, and the scene returns to the Cavern.
2. A short sequence plays: camera shot on the clog, the wave N stage flag is set (`world.sewer.clog.wave1_cleared`, `.wave2_cleared`), and a cavern valve is unlocked.
3. The player turns that valve. The cavern water drops one level (`CisternLevelController`, the same component as T2), and the clog mesh swaps to a smaller state (`WorldPresenceBinding` keyed on the wave flag).
4. The player steps onto the clog to start wave N+1.

- **Healing between waves:** HP carries over automatically (`CHAINLING_HP_STATE.md`, saved after every PvE battle). Proposal: bag items are allowed between waves, and there's no free heal. **Open question.**
- **On a loss:** the normal Sanctuary wake at the T4 portal. Cleared-wave flags persist, so the player **resumes at the failed wave** (proposal). `world.sewer.clog.player_lost` drives retry advice from the plumber NPC, the same way `world.coffee.cofi_lootwak.player_lost` drives Zeb's.

### 4.3 Flags and reward

- Final wave won: **`world.sewer.clog.defeated`** → drain cinematic → **`world.academy.basement.restored`**.
- In `Academy_Interior`: `Step_SetColliderState` or a flag gate turns off `BasementCollider` / `BasementCollider (1)`, the dry floor shows, and Charker gets a "press is dry" rule. The `sewer_unclog` quest completes. The basement ladder shortcut opens.
- The Luminarian repair quest becomes available after that drain sequence completes. The final clog battle uses the authority encounter ID `sewer_clog_final`. The repair quest's verified completion records the profile's Workbench unlock. [Equipment progression and server hook](../../Specs/Economy/PLAYER_EQUIPMENT_WORKBENCH_v1.md)
- **Rewards:** per-battle server tiers. Proposal: Elite (15 RAM) for waves 1–2 and Boss (50 RAM) for wave 3, which is 80 RAM total and within the daily cap rules. An optional `EncounterVictoryKnownGrant` on the final wave must fit the learn-pool rarity plan. **Open.**

#The Ferryman’s skiff uses sewer salvage collected before or after the repair. In the planned `Sewers` scene, place the four debris anchors from `Assets/Resources/Ships/DockLocations.json` along the exploration route. Each cache pays once per profile. Author sewer battle encounter IDs with the `sewer_` prefix. A victory or capture awards one random salvage unit. The first hull costs eight planks and four brackets. Rigging costs five ropes and three tarp scraps. Target 30–60 minutes of ordinary exploration across sessions. Launch has no time condition.

## 4.4 Existing support for a multi-battle wave sequence (rechecked)

| Need | Status | Notes |
|---|---|---|
| Chain battles | **EXISTS** | `Step_StartEncounter` → branch on `lastEncounterOutcome` (Win/Lose) → next `Step_StartEncounter`, exactly as the Cofi sequence does (`IfEquals("lastEncounterOutcome","Win",…)`) |
| No flee on every wave | **EXISTS** | `EncounterFleePolicy` blocks fleeing for `Boss` difficulty by default. For the Elite waves, set `fleePolicy` explicitly to locked on each `ManualEncounterProviderSO`, and set `Step_StartEncounter.canRun = false` |
| Boss intro dialogue | **Partial** | `bossIntroDialogueAsset` + `BattleIntroBossDialogueBridge.playOnlyForBoss` only fire on `Boss` difficulty. Elite waves need `playOnlyForBoss` off or a `preEncounterDialogue` on the trigger (`NpcEncounterTriggerZone`) |
| Boss warning (`BossTell`) | **GAP** | `CombatResolver` only emits `BossTell` for an actor holding a `BOSS_ONLY` move, and the message text is hard-coded Cofi flavor ("grinder starts to rattle…"). Normal wild species in waves never trigger it. Needs per-encounter tell text, a wave-start banner, or a `BOSS_ONLY` move on the optional core |
| Mutual wipe resolution | **Partial** | `isBossBattle` (KO-order resolution) is only on for `Boss` difficulty waves |
| Wave counter UI ("Wave 2/3") | **GAP** | Nothing exists. Could be a simple overworld banner through dialogue or a toast [NEW] |
| Per-battle scene round trip | **Cost** | Every wave loads the battle scene (`Combat2_TestHarness` by default) and returns to `Sewers`. That's acceptable, but there are 3 loads in a row, so keep the `Sewers` scene's reload light (§7) |
| Rewards per wave | **Policy** | The server pays per battle and tier. Three Boss-tier waves would pay 150 RAM, so use the Elite, Elite, Boss split above |
| Defeat penalty | **Policy** | Each lost wave is a PvE defeat with the normal RAM loss. Decide if that's OK for multi-wave content |
| Combat stage | **GAP** | A `Sewers` (or `SewerCavern`) stage prefab in `Assets/Prefabs/Combat/Stages/` |

---

## 5. Encounters and NPCs

| Tier | Species (type), all existing | Theme |
|---|---|---|
| T1 | Deghoul (Gas), Balloom (Gas), Cinislug (Burned) | Sewer gas, sludge |
| T2 | Humpacked (Compressed), Rattlestake (Staked), Keyper (Encrypted) | Still water, locked valves |
| T3 | Forkrook (Forked), Kreechank (Glitched), Cinislug | Branching pipes, broken machinery |
| T4 | Kodiax (Mined), Minefolk (Mined, Rare), Marrowhead (Shard, Rare, night) | Digging, bones in the dark |

- Weights follow the Link1 pattern (Common 450 / Uncommon 220 / Rare 100) with time-of-day variants through `EncounterTriggerZone` [EXISTS]. The sewer area and zone assets are [NEW].
- The wave rosters reuse T1–T3 species on purpose, so players meet them first in the wild.

### 5.1 The plumber NPC (renamed; "Gus" is taken)

Name options [SUGGESTION]:
1. **Plunk** (proposed pick): short, plumbing-flavored, and has the same deadpan ring as Bert, Zeb and Momo.
2. **Dribble**: sillier, and leans into the Graveyard Keeper tone.
3. **Murk**: drier and moodier.

**Plunk, the plumber who came** (T1, by the first valve):
> "Charker sent for plumbers. I'm the plumbers."
> "Pipes go down. So do I, apparently."
> Choice: **Help?** / **Pass**
> → Help: "Turn the wheel. Water goes where you tell it. Mostly."
> → Pass: "Fair. I wouldn't help me either."

After `world.sewer.clog.player_lost`:
> "Clog's got layers. Like a bad onion."
> "Gas first. Bring something that hates Gas."

The other tip NPCs from v1 carry over unchanged as suggestions: Tilly (plates), Old Moss (hub cistern), Wick (Taxed warning), Pell (raft), and Brother Dregs (Sanctuary). Concept sprite: `12_npc_plunk_plumber.jpg`.

---

## 6. Art, lighting and audio

- **Style match:** the project uses pixel-art textures on low-poly 3D (Crocotile tile sets, for example `Assets/Sprites/Loomville/Loomville_bonkhouse.png`) and 24×24 chibi NPC sprites (for example `charker_idle_down1.png`). The concept images follow that look.
- **Palette:** wet red-brown brick, verdigris pipes, green-brown `WaterWaves_Sewers.mat`, amber lamps. The Cavern adds bioluminescent green and teal data-cube glints in the clog.
- **Lighting:** `IndoorZoneTrigger` + an `IndoorVisualProfileSO` per tier, `SceneFogOverride`, `ServerLightFlicker`, `EmissionPulse`, and `WindowBeamController` light shafts through street grates.
- **Audio:** `sewer_ambience` [NEW], `waterfall_ambience` [EXISTS], splash footsteps through `MovementSurfaceVolume`, plate hiss and clunk [NEW], and a sewer track entry in `SceneSoundtrackCatalog` [NEW].
- **Camera:** a `CameraProfile` per tier through `CameraZoneTrigger`, wider framing in plate rooms, and a cinematic shot for the waterfall and each wave start.

## 7. Performance and streaming (one scene)

- **Spread the tiers sideways, not just stacked.** Offset each tier horizontally so the top-down camera never frames two tiers at once. The waterfall ride or teleport bridges the gap.
- **Activate tiers on demand:** a small `TierActivator` [NEW] trigger keeps only the current tier and its neighbors active (renderers, audio, particles, plates). The `RhythmConductor` pauses with its tier. `OverworldStreamVolume` [EXISTS] does additive chunk streaming. That would split the level into chunks, so keep it only as a fallback if memory demands it later.
- **Bake:** occlusion culling (tunnels cull very well), static batching, baked lightmaps and light probes per tier, and one NavMesh surface per tier, only where NPCs walk.
- **Water:** use the Mobile or Low presets of the water shader, one water plane per visible area, scrolling-UV waterfalls (no particle sheets), and small pooled splash and steam.
- **Wave round trips (§4.4):** the `Sewers` reload after each wave should restore at the Cavern spawn quickly. Keep the Cavern's startup work small and avoid heavy `Awake` work in tier objects.

## 8. Build-out plan

| Phase | Goal | Reuse [EXISTS] | Build [NEW] |
|---|---|---|---|
| 0 | Approve v2 and answer §9 | — | — |
| 1 Gating | Charker rule, key, lid unlock, transition | `QuestInteractionProfileSO`, `Step_StartQuest`, `Step_ApplyProfileItemDelta`, `Step_ShowItemObtain`, `Step_SetProfileWorldFlag`, `DoorController`, `SceneTransitionTrigger`, `WorldPresenceBinding`, the Mart intercept pattern | `Quest_SewerUnclog`, `sewer_key` (catalog + Supabase migration), lid interact host, padlock prop, spawn points |
| 2 Graybox | All tiers in one `Sewers` scene, Cavern, basement exit | `SpawnService`, `CameraZoneTrigger`, `WaterRespawnZone` | `Sewers.unity`, camera profiles, `TierActivator` |
| 3 Mechanics | Plates (carry first), cistern, valves, raft + diverter + falls | `PlayerMovement3D`, `MobileInputManager`, `InputLockService`, `Step_PlayCameraShot` | `RhythmConductor`, `HydraulicPlate`, `PlatformCarry`, `CisternLevelController`, valve, `PlankRaft` |
| 4 Encounters and NPCs | Wild zones, Plunk and the tip NPCs, pickups | `EncounterTriggerZone`, the Link1 authoring pattern, `NPCController`, `WorldPickupGrant` | Sewer encounter assets, `Sewers` combat stage, dialogues |
| 5 Backlog | 3 wave encounters, between-wave valves, flags, restoration | `ManualEncounterProviderSO`, `Step_StartEncounter`, `EncounterFleePolicy`, the Cofi sequence pattern, `Step_SetColliderState` | Wave providers, clog state meshes, wave banner, tell text, Academy dry-basement art, Charker post-rule |
| 6 Polish | Lighting, audio, VFX, Seeker pass | Indoor and fog systems, water presets | Ambience, music, SFX, steam |

## 9. Open questions (remaining)

1. **The Backlog core:** end on Wave 3, or add a 4th "core" unit as a new uncatchable species with a `BOSS_ONLY` payoff (which would also fix the `BossTell` gap)?
2. Are 3 waves the right length, and are the rosters right (Gas pair → Burned + Forked → Compressed + Encrypted)?
3. Between waves: bag items only, or a free partial heal?
4. Rewards: Elite, Elite, Boss (80 RAM) OK? Does each lost wave cost RAM like a normal PvE defeat? Should the final wave grant a Known move?
5. Should the sewer key be consumed on unlock, or kept?
6. Should the quest have its own id (`sewer_unclog`), or be a stage of a larger bindery quest?
7. Where do the Sanctuary portals go: T4 only, or also at the T2 hub?
8. Raft drops: always ride the falls, or teleport on the longest drop?
9. Is **Plunk** OK (or Dribble / Murk)?
10. Should the post-boss ladder into `Academy_Interior` be a permanent two-way shortcut?

## 10. Concept images

All of these are in `Docs/Design/Levels/SewerConcepts/`. They're AI-generated concept references, not final art.

| # | File | Shows |
|---|---|---|
| 1 | [01_sewer_entrance_locked_open.jpg](SewerConcepts/01_sewer_entrance_locked_open.jpg) | The raised entrance beside the lab, locked vs open |
| 2 | [02_tier1_upper_drains_mood.jpg](SewerConcepts/02_tier1_upper_drains_mood.jpg) | T1 tunnel mood |
| 3 | [03_hydraulic_plate_lamp_states.jpg](SewerConcepts/03_hydraulic_plate_lamp_states.jpg) | Plate low/rising/high with red/amber/green lamp |
| 4 | [04_hub_cistern_full_vs_drained.jpg](SewerConcepts/04_hub_cistern_full_vs_drained.jpg) | T2 hub at Full vs Dry |
| 5 | [05_valve_wheel_states.jpg](SewerConcepts/05_valve_wheel_states.jpg) | Valve closed/turning/open, plus a seized variant |
| 6 | [06_plank_raft.jpg](SewerConcepts/06_plank_raft.jpg) | Plank raft: docked, riding, exploded |
| 7 | [07_sewage_waterfall_drop.jpg](SewerConcepts/07_sewage_waterfall_drop.jpg) | Raft going over the falls |
| 8 | [08_raft_diverter_junction.jpg](SewerConcepts/08_raft_diverter_junction.jpg) | The T3 diverter lever, gate and branches |
| 9 | [09_boss_cavern_clog.jpg](SewerConcepts/09_boss_cavern_clog.jpg) | The Cavern arena, clogged pipes and valve pillars |
| 10 | [10_backlog_waves_and_clog_states.jpg](SewerConcepts/10_backlog_waves_and_clog_states.jpg) | Clog shrinking over 3 waves with existing species |
| 11 | [11_restored_basement_binding_press.jpg](SewerConcepts/11_restored_basement_binding_press.jpg) | Dry basement with the binding press |
| 12 | [12_npc_plunk_plumber.jpg](SewerConcepts/12_npc_plunk_plumber.jpg) | Plunk sprite concept |
| 13 | [13_sewer_prop_sheet.jpg](SewerConcepts/13_sewer_prop_sheet.jpg) | Pipes, grates, lamps, ladders, crates, debris, pictogram signs, the key |

---

## Appendix A: layouts not chosen (v1)

- **Hub Cistern as the whole level:** three spokes and a four-step hub drain. Only a 2-spoke version survives, at T2.
- **Flow Loop:** a full raft network with several diverters. Only one diverter survives, at T3.
