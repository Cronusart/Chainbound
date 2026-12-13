# Pixel Battle VFX System

## Purpose

Pixel Battle VFX renders combat move effects on billboarded quads. It has two modes:

- **Palette-exact (all combat move VFX since 2026-11).** Effects are pixel-art strips drawn on the project palette (Resurrect 64). The shader samples one virtual pixel per source texel (`_PixelCells` = 0, the native grid), keeps every colour exactly as drawn, and turns fades into a 4x4 ordered dither instead of blending. See [Palette-Exact Pipeline](#palette-exact-pipeline).
- **UV grid (legacy).** A virtual low-resolution grid (`_PixelCells` > 0) applied to any source texture, with tint, emission, posterize and alpha blending. Kept for smooth source art and the older presets; do not use it for palette art.

The shader quantizes local quad or particle UVs before applying `_MainTex_ST`, so sprite atlas frames, sliced strips and `CombatMoveVFX` sequences remain compatible.

## Palette-Exact Pipeline

### Why effects used to look off-colour

Measured 2026-11-25 in `Combat2_TestHarness` with post-processing off: the old setup kept 0-1% of effect pixels on the palette; the palette set keeps 100%. Causes, in order:

1. 13 of 16 prefabs used `M_PixelBattle_Additive` (SrcAlpha / One): colours were added onto the background, so dark outline tones vanished and everything washed toward pale salmon.
2. Presets tinted and overdrove the art (`PixelBattle_ImpactBlast` (1, 0.34, 0.11) x2 emission, `ImpactBurst` (1, 0.54, 0.22) x2, `ImpactSlash` mint x2, `CastPulse` x1.6), and HDR values above 1 fed bloom.
3. A fixed 64-cell grid (`PixelBattle_CombatStyle` 16 x multiplier 4) resampled every canvas: 96 px frames dropped every third column, 47 px frames doubled pixels.
4. Semi-transparent source pixels (flame_charge 51%, baseline_shot 37%) alpha-blended into off-palette mixes.

Texture compression was not a cause: the frames import as RGBA32 on Android and Standalone.

### Rules

- Every opaque pixel is a Resurrect 64 colour and alpha is 0 or 255. Colour lives in the pixels; the preset tint stays white and emission 1.
- Fades come from the shader: `_PaletteExact` multiplies colour by tint and vertex colour, then clips alpha against a 4x4 Bayer threshold keyed on the sprite's own pixel, so the dither moves, scales and mirrors with the art. Particle colour-over-lifetime gradients use **Fixed** mode and only step alpha.
- `M_PixelBattle_Palette.mat`: `_PaletteExact` 1, `_PixelCells` 0, SrcAlpha / OneMinusSrcAlpha, ZWrite off, ZTest LessEqual. `PixelBattle_Palette.asset` preset: that material, **Native Pixel Grid** on, white tint. Additive stays reserved for deliberate glow accents.
- One strip pixel equals one creature pixel: Chainlings are 64 px on a 5-unit quad under the library's 1.2 world scale, so a prefab's **Sprite Size** is canvas px x 5/64 with aspect mode `Stretch` and phase `scaleMultiplier` 1. Make an effect bigger with a bigger canvas (96 px heavy impacts), not with scale.
- The world grade (`Global Volume Profile`, weight 1 on the combat camera's Volume layer) still applies to effects, creatures and stage alike, so the final image shifts every palette colour; with post-processing on no pixel stays exactly on palette. Effects are graded consistently with the creatures. The grade was measured, not changed.

### Layout

Strips are horizontal rows of equal cells, one cell per frame, under `Assets/Sprites/Combat/VFX/`:

| Folder | Contents |
| --- | --- |
| `Shared/` | typeless set (`vfx_shared_*`): impact, impact_heavy, impact_multi, strike (slash), strike_blunt, strike_pierce, dash, projectile, cast, aura; converted legacy art (`vfx_shared_legacy_*`) |
| `Types/<Type>/` | per type (`vfx_<type>_*`): cast (charge gather), aura (utility flourish on the user), strike, projectile (loop, faces right), impact, impact_heavy (96 px), impact_multi (48 px), plus the converted legacy impact where one existed |
| `Roles/` | recipient side of utility moves (`vfx_role_*`): heal, buff, debuff, wall, barrier, armor, apgain, apdrain, swap, cleanse, utility |
| `Signature/` | one-off move effects (`vfx_sig_*`): rail, cryo_ray, hammer, jackpot, dice, fork_storm, shard_rain, bot_swarm, bean_beam, bean_sip, flame_charge; the big Mythic set fuel_surge, voltage_rush, leverage_up, chaos_strike, data_scramble, bit_rot, viral_surge, jackpot_slots, all_in, finish_burn (see Mythic signatures) |
| `Particles/` | 8 x 8 particle sheets (`vfx_particles_*`): embers, snow, bits, coins, bubbles, sparks, glints, confetti, hearts, dust, shards, pluses |

Auras and the ground-ring role effects (heal, buff, debuff, apgain, cleanse, utility) use a tall 64 x 96 canvas at the same pixel density, so they climb from the feet past a Chainling's head; their offset puts the ring at the feet (3.1 above the anchor; 1.4 for 64 px ground-ring effects such as barrier and wall; 2.0 for body-centred effects such as swap, armor, apdrain, Bot Swarm and Dice Roll). Converted legacy impacts burst up from the bottom of their canvas, so as AoE impacts they sit 3.0 above the anchor.

Import settings: Sprite, Multiple, grid-sliced into `<id>_00..`, point filter, uncompressed, no mipmaps, Full Rect mesh, centred pivot, 12.8 PPU. Prefabs mirror the folders under `Assets/Prefabs/Combat/VFX/` as `PF_VFX_<Group>_<Name>` (for example `Types/Burned/PF_VFX_Burned_ImpactHeavy`). The 16 older `PixelBattle/` prefabs keep their GUIDs and root file IDs but now play the converted strips on the palette preset. The original one-PNG-per-frame folders under `Assets/Sprites/Combat/Moves/` were removed on 2026-11-25 (moved to the Recycle Bin; restore them from git if needed). Only `Walls/` remains, used by `CombatWallVisualProfile`. The legacy conversion (`combat_vfx/legacy.py`, `--legacy`) and the old-versus-new comparison in `AgentScripts/ProbeCombatVfxPalette.cs` need those folders restored from git first; regenerating without `--legacy` keeps the converted strips' manifest entries, and the probe skips the old quads when the frames are missing.

Type identity follows the type icons: Node network beads and links, Gas clouds and bubbles, Block isometric cubes, Encrypted gold padlock and lilac cipher runes, Burned flame tongues and embers, Frozen ice spikes and snowflakes, Forked branching lightning, Mined rock chunks and gold glints, Staked coins and stakes, Compressed converging arrows and square rings, Bot gears and binary bits, Glitched RGB-split bars, Shard crystal shards, Meme comic bursts, hearts and confetti. Role colours follow the HUD: heal, buff and AP gain green, debuff purple, AP drain red, wall and barrier blue, cleanse cyan.

### Regenerating

1. `python AgentScripts/combat_vfx_sprites.py [--legacy] [--sheet DIR] [--only ID_PART ...]` draws every strip with Pillow (`AgentScripts/combat_vfx/`: `core.py` palette, ramps, primitives and glyphs; `fx_common.py` motifs and shapes; `fx_punch.py` the flash, shockwave and spark layer and the impact / gather / aura skeletons; `fx_types.py` the per-type sets; `fx_extra.py` roles, signatures and particle sheets; `fx_mythic.py` the big Mythic signatures; `legacy.py` the folder converter). It asserts every pixel is on palette and writes `AgentScripts/combat_vfx_manifest.json` (cell size, frames, fps, loop, playback sequence). `--sheet` writes contact sheets for review; `--legacy` re-converts the old frame folders (snaps off-palette colours, dithers partial alpha, bakes the old amber tint into the white `impact_m_blast` mask).
2. With the Editor open, run each entry of `AgentScripts/AuthorCombatVfx.cs` in order: `ImportA`..`ImportF`, `Materials`, `PrefabsA`..`PrefabsD`, `Legacy`, `PostFx`, `Library`, `Fallbacks`, `Report`, for example `unity command run_script --file AgentScripts/AuthorCombatVfx.cs --entry AuthorCombatVfx.ImportA`. Every entry is idempotent, saves only the assets it touches and logs to `Temp/author_combat_vfx.txt`.
3. `Library` rewrites every recipe entry but never the hand-tuned `baseline_striker`, `cipher_shot`, `baseline_shot`, `flame_charge` and `baseline_jab` entries. To hand-tune another move, add its id to `HandTunedEntries` first.

### Library recipe

Every non-passive move has an explicit entry built from its type (palette and motif) and intent:

- **Melee damage**: Strike = type strike (typeless moves pick slash, blunt for slam/check/crash/knuckle/pummel/rush, or pierce for thrust/point/lunge); Cast = dash streaks for priority moves or the type gather for heavy ones.
- **Ranged damage**: Cast = type gather at the projectile origin; Projectile = looping type projectile on Travel (0.3 s, 0.35 arc; lobbed 0.42 s / 2.2 arc for Gas and Meme; 0.2 s flat rail for ray / beam / rail / snipe / laser names).
- **Impact**: multi-hit uses `impact_multi`, heavy (power 50+ or Legendary / Mythic, single hit) uses `impact_heavy` plus the type's post-FX cue, AoE uses the type's converted legacy impact where one exists, otherwise `impact`.
- **Utility and support**: Cast = the type aura on the user; Impact = the role effect on each recipient (wall at the barrier anchor; heal that targets a foe shows a drain on the foe).
- **Signatures**: Cryo Ray, Rail Spike / Focus Shot, Hammer Sync, Fork Split, Shard Scatter, Bean Beam, Bean Sip, Dice Roll and Bot Swarm swap in their own strips; the ten Mythic signatures are described below.

`CombatVFXFallbacks` covers moves without an entry: every typed melee and ranged row (Cast, Strike or Projectile, Impact), every role slot (aura Cast + role Impact) and the global melee, ranged and utility defaults. The typeless rows stay hand-authored.

### Hybrid layers

- Impacts and heavy impacts carry a pixel ParticleSystem using their type's particle sheet (white start colour, stepped Fixed alpha, texture-sheet animation, Hierarchy scaling so they share the world scale). Burned, Frozen, Forked, Gas and Staked projectiles emit a trail by distance.
- Heavy hits play `Assets/Data/Combat/PostFX/VFX/PostFxCue_Hit_<Type>` (0.03 s in, 0.1 s hold, 0.3 s out): a type-dark vignette, a type-light bloom tint and light chromatic aberration (strong for Glitched). They blend on the combat-owned volume like `FireAttack` and never touch the world grade.

### Punch pass (animation feel)

Since 2026-11-26 every generated effect is drawn for a flashy, dynamic read: big shapes, a white-hot hit frame, fast attacks and weighted break-up. Cassette Beasts was the feel reference only; every effect is original, generated in `AgentScripts/combat_vfx/`, and stays on Resurrect 64 (the flash white is the palette's `ffffff`).

Every hit follows one beat structure (`fx_punch.py`):

- **Flash**, 1 frame: a jagged palette-white star with a one-pixel rim in the type colour (the light tone when the highlight is already white) and a long four-ray glint. This is the frame that reads as the hit, on top of the Chainling's own white hit silhouette.
- **Peak**, 2 frames: the type's own shape held still while a thick shockwave (circle; diamond for Block, square for Compressed, none for Gas and Glitched) and the sparks keep moving, which gives a hit-stop feel without stopping the battle clock.
- **Break**: the shockwave thins and breaks into arcs, sparks become streaks whose length follows their speed, debris falls with gravity, heavy hits leave smoke in the type's tones (`SMOKE` in `fx_types.py`), and the last frame still holds a few pixels.

| Kind | Canvas | Frames @ fps | Shape of the animation |
| --- | --- | --- | --- |
| impact / multi / heavy | 64 / 48 / 96 px | 10 / 7 / 13 @ 24 | flash, held peak, break (heavy adds 12 sparks and smoke) |
| strike (slash) | 64 px | 7 @ 24 | white glint traces the swing, smear lands thick with a white edge and speed lines, erodes from the trailing end while sparks fly off along the swing |
| strike blunt / pierce | 64 px | 7 @ 24 | speed lines into a white contact star, held burst in a shockwave, spark spray; pierce adds a burst at the tip |
| bespoke type strikes | 64 px | 6 @ 24 | the type art plus a small contact burst and sparks (`CONTACT` in `fx_types.py`) |
| projectile | 48 x 24 | 4 @ 20, loop | ghost afterimages behind the head, white core, front glint every other frame |
| cast | 64 px | 12 @ 20 | motifs accelerate inward on lengthening streaks, a white core swells and pulses, then a release burst under the type's finish shape, a shockwave and an afterglow |
| aura | 64 x 96 | 13 @ 18 | white ground flash, a dithered light pillar shooting up the body, white-headed streaks, rising motifs, a crown of sparkles |
| roles | 64 x 96 / 64 px | 11-13 @ 18 | aura-based roles as above; debuff, AP drain, wall, barrier, armor and swap open on a flash frame |
| signatures | as before | | Hammer Sync, Jackpot, Dice Roll and Fork Storm burst white under their slam or landing frame and spray sparks |

Tune the beats in `fx_punch.py` (`white_burst`, `glint`, `shock`, `draw_sparks`, `smoke_puff` and the skeletons), frame counts in `fx_types.py` (`CAST_FRAMES`, `AURA_FRAMES`, `make_impact`) and fps in `combat_vfx_sprites.py`, then regenerate and rerun the authoring entries.

### Utility moves on the battlefield

Utility and support moves read as a type flourish on the user, then the role effect on each recipient. After the utility cast hold, `Combat2BattlefieldPresenter` spawns the Impact phase on every recipient the move targets: the user for Self, the chosen ally or foe for single targets, each bound active slot of a side for AllAllies / AllEnemies, every slot for Field, and both slots for Position Swap. A recipient standing behind a wall still gets the effect on its body unless one of the move's queued outcomes is a real wall intercept (`QueuedOutcomeHitsWall`); before 2026-11-26 a debuff such as Cold Snap played on the wall while the stage drop landed on the Chainling. Damage Impact phases remain outcome-driven. The Animation Previewer mirrors this: a utility move's Impact lands on the attacker for Self and ally targeting.

### Mythic signatures (2026-11-26)

The ten rarest moves (the nine active Mythic moves and the Legendary Finish Burn) play big bespoke animations from `AgentScripts/combat_vfx/fx_mythic.py`: canvases 128 to 160 px wide and 140 to 188 px tall, with art reaching up to about 130 px above the target's feet (two to two and a half times a Chainling's height), 16 to 26 frames (0.8 to 1.3 s), each built on the move's name, effect and type. Cassette Beasts was the reference for scale and energy only; the art is original and stays on Resurrect 64.

| Move | Strip | Canvas, frames @ fps | Plays as | What it shows |
| --- | --- | --- | --- | --- |
| Fuel Surge (Gas, self) | `vfx_sig_fuel_surge` | 128 x 188, 24 @ 20 | Impact on the user | A giant fuel gauge swings from E to F and bursts, a gas-fire pillar roars up around the user, +3 and AP chevrons climb out of it |
| Voltage Rush (Forked, self) | `vfx_sig_voltage_rush` | 128 x 188, 24 @ 20 | Impact on the user | A storm cloud strikes the user three times, a crackling cocoon, then a double chevron dashes forward on speed streaks |
| Leverage Up (Forked, self) | `vfx_sig_leverage_up` | 144 x 188, 26 @ 20 | Impact on the user | A trading chart unfolds, candles climb with x2 and x5 tags, a huge x10 arrow shoots up, then the panel cracks and shatters (the Def drop) |
| Chaos Strike (Glitched, melee) | `vfx_sig_chaos_strike` | 160 x 156, 24 @ 22 | Strike, hit on frame 3 | A giant X slash with an RGB split tears into shifted glitch bands and error boxes, a low second sweep and a diamond flash, then a collapse into pixel shards and scan tears |
| Data Scramble (Glitched, debuff) | `vfx_sig_data_scramble` | 144 x 156, 26 @ 20 | Impact on the foe | A ring of 0s and 1s spirals around the foe under scan bars, a big ? flickers, the bits implode into static and two stat-down arrows (Atk, Speed) drop |
| Bit Rot (Glitched, 2-4 hits) | `vfx_sig_bit_rot` | 128 x 140, 16 @ 20 | Impact on every hit, hit on frame 2 | Corrupted blocks rain in, a rot blooms in holes and dead pixels around a skull, then crumbles |
| Viral Surge (Meme, all foes) | `vfx_sig_viral_surge` | 160 x 156, 24 @ 20 | Impact on each foe, hit on frame 2 | A torrent of likes slams down, a notification badge counts to 99+ while likes multiply in generations (1, 2, 4, 8), then the swarm sprays out and pops |
| Jackpot Shot (Meme, ranged) | `vfx_sig_jackpot_slots` | 160 x 172, 24 @ 18 | Projectile phase at the target, hit on frame 4 | A golden slot machine drops onto the foe, the reels spin and lock on 7 7 7, then it blows a fountain of coins |
| All-In (Meme, melee) | `vfx_sig_all_in` | 144 x 188, 26 @ 20 | Strike, hit on frame 9 | Poker chips slide in and stack into a tower over the foe, the tower slams down, the chips burst out and clatter to rest |
| Finish Burn (Burned, ranged) | `vfx_sig_finish_burn` | 160 x 188, 24 @ 20 | Projectile phase at the target, hit on frame 6 | A meteor with a tapered comet tail slams down, a fire pillar roars inside a ring of flames, then a billowing smoke column |

- Placement: every canvas puts its ground row 18 px above the bottom edge and the body centre 22 px above that. `MythicPhase` in `AuthorCombatVfx.cs` anchors the strip on the target's impact anchor (1 unit above its slot) without travel, centred, and lifted by (cell height / 2 - 18) x 5/64 x the library world scale. The canvas is a camera-facing billboard, so its lower rows lean toward the camera and the ground row lands about 2 px above the target's feet on screen. Rows down to about 14 px under the ground row draw over the floor in front of the target (the front arcs of ground rings, the lower rays of bursts) and the floor hides the rest, so the canvas's bottom edge never shows. With a 6 px pad it did: hit bursts ended in a flat cut under the feet.
- Hit timing: the strikes and projectiles that build up at the target first (Chaos Strike, All-In, Jackpot Shot, Finish Burn) set the entry's `impactDelay` to their climax frame, so the hit reaction, damage number and Hit beat land on it; they keep their type impact on top. The per-foe and per-hit impacts (Viral Surge, Bit Rot) land their blow on frame 2. The utility ones play on each recipient like the role effects they replace.
- Framing: every animation shows something from frame 0, and content dithers out over the last 6 px of the left, right and top edges (`soften_edges`) instead of ending in a straight cut at the sprite bounds. In a live battle (2026-11-26) the combat camera kept about 140 art px above the ground row in view through every Mythic animation: it slides about a unit toward the acting side and pulls back about a unit, and its fov stayed 32.57. The art keeps what matters under about 130 px; only things that arrive from above (the slot machine, the meteor, the like torrent) or rise away (smoke, coins) pass that.
- Back slots: the back slots (x +-15) sit near the sides of the screen. On a 16:9 screen a big effect there would cross the edge, so the Mythic prefabs use Keep In View (`CombatMoveVFX.keepInViewHalfWidthPixels`: the half-width holding 95% of the art in its widest frame, measured from the strip by `AuthorCombatVfx`). At spawn the effect moves sideways toward the middle of the view, keeping 3% of the width clear, by at most 24 art px (2.25 units), so the target stays inside it. On a phone-shaped 20:9 screen (the Seeker's 2.225) nothing moves, and the front slots never move.
- Facing: casts from the right-hand team mirror the whole effect. The five whose art reads one way (Fuel Surge, Leverage Up, Data Scramble, Viral Surge, Jackpot Shot) keep their authored facing (`CombatMoveVFX.keepAuthoredFacing`, set from `KeepFacingMythicStrips` in `AuthorCombatVfx.cs`); before that the right-hand team cast "01x", a flipped E/F gauge and backwards 7s. Voltage Rush, Chaos Strike, All-In, Finish Burn and Bit Rot have a direction and mirror.
- `AgentScripts/ProbeMythicFraming.cs` checks the framing in Unity without touching the open scene: a preview scene with the live camera pose (or the punch), a floor, real species at the slots and each move's library phase placed as the presenter places it, stepped to chosen frames (entries `A`, `B` front slots, `PunchA`, `PunchB`, `BackA`, `BackB` back slots at 16:9; shots, a sheet and per-frame headroom and Keep In View shift under `Temp/mythic_probe/`).
- Cinematics: the prefabs are `PF_VFX_Sig_*`, so the beats resolve to the Signature weight.
- Authoring: `python AgentScripts/combat_vfx_sprites.py --only vfx_sig_<name> ...` (add `--sheet DIR` for contact sheets), then the `AuthorCombatVfx.cs` entries `ImportMythic`, `PrefabsMythic` and `LibraryMythic`; the last rewrites only these ten entries. The move-to-strip map, the playing phase and the climax time live in `MythicSignatures` there. The old `vfx_sig_jackpot` strip is no longer used by any move.

### Verifying

- EditMode: `CombatVfxPaletteTests` (strips on palette with binary alpha, palette material and preset, prefab sizing and preset, sprite looping, utility recipients per targeting, every usable move resolves an explicit effect) beside `CombatVFXLibraryPhaseTests`, `CombatVfxFallbackTests` and `CombatVfxPhaseFillTests`. `CombatMythicSignatureTests` checks the ten Mythic entries (strip, phase, placement on the target's feet, Signature weight, climax hold). `CombatHitPresentationOrderTests` covers the hit order (see Hit timing).
- Play Mode: in `Combat2_TestHarness`, `AgentScripts/ProbeCombatVfxPalette.cs` (`Measure`, `Gallery`) renders the combat camera into a 1280 x 720 texture with old-style and palette quads and reports the share of effect pixels on palette with post-processing off and on.
- Live mock battle: entering Play Mode in `Combat2_TestHarness` starts no battle by itself ("No encounter provider was available for this battle scene"). `AgentScripts/MockCombatVfxBattle.cs` injects a snapshot party and encounter of real species carrying the moves under test, swaps both AIs for a scripted turn plan (AP, HP and recharge topped up so every planned move fires, from both sides so mirroring is covered), and saves a combat-camera shot at cast, mid-flight, hit and impact of every effect. Run `Begin`, then `AutoAdvanceNarration` (the harness narration profile waits for a confirm on every page), `Status`, `Finish`. Optional AppDomain data `MockCombatVfxBattle.ShotDir` (folder) and `MockCombatVfxBattle.DimCompare` (`"0,0.18,0.4|move_id,..."`) redirect shots and add background-dim A/B renders of the same frame. No scene is saved. The auto-run loop stops at turn 100; `ExecuteNextTurn` continues. `BeginMythic` runs the ten Mythic signatures from both sides instead and shoots four frames across each (0.05, 0.3, 0.6, 0.95 s). When the open harness starts its own battle (it does once an encounter is configured in the scene), use `Attach`, or `AttachMythic`, which adds the ten Mythic moves to every Chainling's runtime move list first (no asset change). After a victory the game loads `player_room`, so read anything you need from the battle before it ends. Shots are 1280 px wide at the camera's own aspect, so they show what the screen shows; Mythic shots also log the camera pose and how many art px above the ground row are in view. Each shot makes its frame about 80 ms long, so a hit due just after a shot age measures late: time hits with `AgentScripts/WatchHitClimax.cs` (frame log) rather than the shot log.
- Hit timing: the impact VFX, hit flash and damage number are outcome-driven (`HandleDamage` on `DamageDealt`). The resolver logs `TargetsResolved`, on-hit `ChemistryStatusApplied` and `StageChanged`, and for multi-hit moves `MultiHitStart`, ahead of the hits. Since 2026-11-26 `HandleMoveUsed` reorders a damaging move's queued events with `CombatHitPresentationOrder` (`PresentHitsBeforeTheirCallouts`): each hit outcome (`DamageDealt`, `Miss`, `Dodge`, `BarrierBlocked`) plays ahead of those events, so a ranged hit lands as its projectile arrives and its status and stage callouts follow, and melee hits reach `DrainMeleeHitOutcomes`, so every hit gets its own strike cycle and lands while the attacker is in front of the target. Before, each callout held the hit back about 0.8 s (Frost Shot's impact spawned 1.96 s after its projectile, now 0.33 s), and `TargetsResolved` at the head of the queue kept every melee hit out of the strike cycle until the attacker had walked back (Bulwark Blow's impact 0.80 s after its strike, now 0.45 s; Chain Fork and Breach Rush played one strike, then all their hits). A `SystemMessage` counts as bookkeeping too: it names no move, plays as a no-op and stays off the battle text, and the resolver logs one when a move's conditional damage bonus or conditional effects are skipped. It used to stop the scan: Finish Burn above 40% HP logs "conditional damage skipped" after that hit's chemistry status, so against a Gas, Frozen, Mined, Staked, Compressed or Shard foe the 0.8 s status callout played first and the impact spawned 1.25 s after the meteor instead of on its 0.30 s climax, and Interest Strike, whose condition can fail on every hit, logs one between its hits, which kept its later hits out of the strike cycles. A hit never moves past a KO, a passive, AP or another move's events. AP that the move's resolve logged before its first hit plays at cast instead: `HandleMoveUsed` takes it off the queue (`CombatHitPresentationOrder.TakeApBeforeFirstHit`) and `PresentApAtCast` plays it right after the move announce, before the attacker moves or the projectile leaves, then turns the camera back to the attacker. All-In drains its ally there (`DrainAP`, `ResolveBeforeFirstHit`); the drain used to keep the hit out of the strike cycle, so the strike played, the attacker walked back, the ally's AP popup held and only then did the foe take the hit, 1.5 to 2.0 s after the strike. Only the leading run counts (AP among the events a hit may pass, before the first hit or the first event a hit may not pass): AP after a passive stays with it (Immutable Ledger's +1 AP), and AP after a hit keeps its place, so Interest Strike's +1 AP after a hit, when its condition holds, still keeps the next hit out of the strike cycle. Measured in the Mythic mock battle by each phase's own playback clock at the impact's spawn: All-In 0.453 s (climax 0.45), Chaos Strike 0.141 (0.136), Jackpot Shot 0.244 and 0.254 (0.222), Finish Burn 0.38 to 0.40 (0.30) with its bonus skipped or applied. Hit sounds keep the same beat: a hit's outcome sound (the entry's `impactSound`, else the catalog's hit sound) plays in the frame the hit is presented, with its impact, hit flash and damage number. Until 2026-11-26 the melee sequence played it before each strike cycle, as the swing began, so every melee hit sounded early by the contact marker plus `impactDelay` (Snap Strike and Hammer Sync 0.89 s, Quick Jab 1.28 s), and the outcome-sound batch reached ahead to the later hits of an area or multi-hit move, so a second target sounded about 0.9 s before its hit and later hits on one target made no sound (Pellet Storm). `PresentMeleeHitOutcome` now plays the sound after the strike cycle, and a batch stops at the next hit, miss, dodge, block, heal or damage tick (`StartsOwnSoundBeat` in `Combat2BattlefieldPresenter.SfxBatching.cs`, covered by `CombatOutcomeSoundTimingTests`); a knockout of a batched target and status stings still join with the catalog's after-impact delays. Measured in the harness mock battle (`Attach`), every hit sound now starts in its hit's frame; the clips peak 0.06 s (the catalog hit) to 0.15 s in. Phase sounds still start with their phase: Snap Strike's strike-phase `Combat_SFX_Damage_Sword` begins with the slash, 0.44 s before contact, and Quick Jab's cast sound plays at cast. Ranged and single-hit moves take the same total time as before; a multi-hit melee move now plays a strike cycle per hit, about 0.85 s more per extra hit (each hit still holds for the pacing profile's damage hold). The action's narration closing pages wait until every event in its range has played (`HasQueuedEventThrough`). Area moves still land one target at a time, about 0.9 s apart. The recorder logs every effect spawn to `Temp/mock_combat_vfx.txt`, which is the quickest way to time a phase. Its own Mythic shots (0.05, 0.3, 0.6, 0.95 s) each make the next frame about 80 ms long, so a hit due at one of those ages lands a long frame late: Finish Burn's hit is due about 0.31 to 0.33 s in and measures 0.38 to 0.40. `AgentScripts/WatchHitClimax.cs`, run beside it, reads each Mythic phase's own clock when its impact spawns and logs frame times, HUD AP drops (with a shot), every sound played (a logging bridge in front of the phase and outcome audio bridges, Play session only), hit flashes and the engine's outcomes to `Temp/hit_climax_watch.txt`.

## Battle Cinematics

Camera punch and kick, hit-stop, pixel focus lines, flash bursts, signal tears, lens and chromatic punches, light flashes, particle bursts, the background dim and the victory celebration play on top of these effects. See [Battle_Cinematics.md](Battle_Cinematics.md). The background dim below is now wired by `CombatCinematicsDirector` (constant 0.12, move pulse 0.24, beat spikes); projectile tips (`CombatMoveVFX.travelLeadPixels`) are covered there too.

## Background Dim (prototype)

URP post-processing (every Volume override, including the world grade and the combat post-FX cues) grades the whole frame, so a volume-only dim also darkens the Chainlings. Vignette only darkens the frame edges and depth of field blurs by distance; neither separates the stage from the creatures.

The prototype dims the stage but not the Chainlings or the move VFX:

- `CombatBackgroundDim` (VolumeComponent, `Chainbound/Combat Background Dim`): `intensity` 0..1 and `tint` (palette dark 2e222f). Any combat volume can carry it, so a post-FX cue profile can fade it with its own weight.
- `CombatBackgroundDimPass` (Render Graph raster pass, after the skybox, before transparents): one full-screen triangle with `Blend DstColor Zero` multiplies everything drawn so far (stage, props, sky) toward the tint, then redraws the Chainling layer at its own depth so creatures keep full contrast. Walls, popups and move VFX draw afterwards. No colour-buffer copy; the cost is one full-screen multiply plus a redraw of the four Chainling quads, and nothing runs while the intensity is 0.
- `CombatBackgroundDimController`: add it to the combat camera (or any combat object with the camera assigned). It owns a global Volume on the Volume layer (priority 90) with the override and injects the pass into that camera only (`beginCameraRendering` + `EnqueuePass`), so the shared URP renderer assets stay untouched. Modes: Constant, MovePulse (rises while the presenter's event queue is busy, holds through short gaps, falls after the last outcome) and ConstantPlusPulse. `SetPreviewIntensity` renders a fixed level for A/B captures.

Measured 2026-11-25 in the mock battle: at 40% the stage and sky drop to about half their luminance while every Chainling, move VFX and popup pixel is unchanged; the live pulse rises from 0.15 to 0.40 in about 0.15 s when a move starts and returns about 0.35 s after the last outcome. Suggested starting values: constant 0.15, pulse +0.25 (peak 0.40), fade in 0.12 s, out 0.35 s. The controller is not wired into any scene or prefab yet.

Known limits: the battle device (`Hardware_Wallet` and its screen mesh) is an opaque prop on the Ground layer, so it dims with the stage; sparing it needs its own layer added to **Keep Undimmed Layers**. Transparent stage elements draw after the pass and stay undimmed.

The combat implementation uses:

- `PixelBattle_CombatStyle.asset` for the shared base pixel-cell count.
- `M_PixelBattle_Alpha` and `M_PixelBattle_Additive` for render state only.
- one `PixelBattleVfxPresetSO` per visual role for color, emission, grid multiplier, alpha, dissolve, and optional source override.
- `PixelBattleVfxApplicator` on a renderer or prefab child to assign the material and property block.

## Authoring

1. Pick the alpha or additive shared material.
2. Create or duplicate a preset and assign `PixelBattle_CombatStyle`.
3. Set `pixelCellMultiplier`: lower values create chunkier blocks; higher values preserve more texture detail.
4. Leave `overrideSourceTexture` off for sprite sequences, particle sheet animation, and flipbooks. Their renderer-provided texture remains the source.
5. Enable the override only for a static particle or mesh effect that intentionally owns its source shape.
6. Tune tint, emission, alpha cutoff, and optional dissolve in the preset. Render queue, blending, and depth test belong to the shared material.

`PixelBattleVfxApplicator` makes source ownership explicit. Its **Source Texture Authority** is `Preset Override` for normal static effects, or `Renderer` when an author wants to preserve the renderer source. A renderer with a source owner, such as `CombatMoveVFX` with a sprite sequence, always preserves its live frame regardless of that applicator setting. The applicator applies the shared pixel style, while the sequence writes `_MainTex` and `_MainTex_ST` through its own property block.

Do not use the shared material's texture field to diagnose an animated effect: it remains a static fallback. Select the spawned `CombatMoveVFX` clone during playback and inspect **Runtime Sprite Playback**. **Authored Texture** is the selected frame asset, while **Applied Slot Texture** is the texture actually present in the renderer's indexed material property block. Those values should match during sequence playback.

`CombatMoveVFX` and `PixelBattleVfxApplicator` must target the same material slot. This is important because Unity treats renderer-level and indexed material property blocks as different scopes, with the indexed block taking precedence. Sprite billboarding is enabled per move prefab; live combat and the Animation Previewer provide their active camera while preserving the child quad's authored local rotation.

For a frame-authored `CombatMoveVFX` sequence, set **Sprite Size (World Units)**, **Sprite Canvas Size (Pixels)**, and **Sprite Aspect Mode** on the prefab component instead of compensating in the Pixel Battle material. `Sprite Size` is the base width/height envelope in world units before phase/root scale; a zero component falls back to the child renderer's authored local scale. `Sprite Canvas Size` is the shared pixel canvas for the sequence, so all frames resolve the same aspect even if a future importer reports a different frame rect. `PF_PixelBattle_StrikeSlash` explicitly uses `96 x 69` for its authored frames. `Stretch` preserves a fixed mesh exactly. `Preserve Authored Height` keeps the configured height and derives width from the canvas. `Preserve Authored Width` does the inverse. `Fit Inside Authored Bounds` contains the canvas inside the configured envelope. These settings do not crop transparent padding or normalize opaque content; they affect only the sprite-renderer child. Phase scale, Travel scale curves, offsets, and billboard rotation continue to operate normally on their existing owners. Runtime code can use `SetSpriteSize`, matching `CombatChainlingVisual.SetSpriteSize`, and `SetSpriteCanvasSize` for pixel-space metadata.

The shader's **Pixel Cells** value is the horizontal virtual-pixel density. The shader derives the vertical cell count from **Pixel Canvas Size**, keeping virtual pixels square on rectangular canvases. For the 96 x 69 strike canvas, a 64-cell horizontal grid becomes approximately 64 x 46 cells instead of a distorted 64 x 64 grid. `CombatMoveVFX` writes the explicit canvas and frame UV transform into its indexed property block every time it changes frames. `SpriteFlipbookVfxPlayer` does the same and exposes a shared `spriteCanvasSize` field for padded or texture-sheet frames. When no animated source owner exists, `PixelBattleVfxApplicator` infers the canvas from the selected source texture; its optional **Pixel Canvas Size Override** is the authoring escape hatch for texture-sheet cells or other framed sources.

Use point filtering for deliberately authored pixel sprites. Use bilinear filtering for smooth source art that should become broad, clean UV-grid blocks. Palette strips are grid-sliced sprite sheets (see [Palette-Exact Pipeline](#palette-exact-pipeline)); every cell keeps Mesh Type **Full Rect**, a centered pivot, point filtering and no compression, and `CombatMoveVFX` reads each cell's texture rect. Full Rect keeps the transparent canvas available to the quad; do not use a tight sprite mesh. The `baseline_striker` frames are all `96 x 69` and retain transparent padding around their opaque pixel bounds. A 1 x 1 quad with a 96 x 69 canvas must have a 96:69 world-space envelope; that non-uniform transform is the correct representation of the canvas and does not itself stretch pixels. Do not force uniform child scale to solve a shader-grid problem.

## Combat Composition

`CombatVFXLibrary` is the canonical move registry. Each entry contains four independent phase configs:

- Cast: move startup or charge.
- Strike: melee contact.
- Projectile: ranged release and travel.
- Impact: hit, miss, dodge, or barrier resolution.

The library selects prefabs, anchors, attachment, delay, scale, spawn offset, depth offset, sorting offset, and optional world-space Travel. `spawnOffset` is a world-space correction applied after anchor resolution, so a positive Y value raises a phase to compensate for a billboarded Chainling visual origin without changing the reusable prefab. `CombatMoveVFX` owns the spawned prefab lifecycle and can combine a sprite sequence, particles, and shared phase travel. **Loop Sprite Sequence** repeats the sequence for the whole lifetime instead of holding the last frame; travelling projectiles use it with Travel sprite timing `Preserve Prefab FPS`. This keeps choreography in combat data while shader appearance stays reusable.

The starter proof entries are `baseline_striker` (Cast, Strike, Impact) and `cipher_shot` (Cast, Projectile, Impact). `PF_PixelBattle_StrikeSlash` intentionally uses its authored `spriteSequence` as the source texture; its preset does not replace those frames.

The shared `CombatVFXLibrary` has a **World Scale Multiplier**, currently `1.2` to match the `Combat2Battlefield` Chainling `Billboard` visual child. It scales each spawned phase root, so sprite sequences, particles, trails, and world-space Travel share the same combat pixel scale in both live combat and the Animation Previewer. This is world geometry calibration only; it does not change the authored pixel canvas or the shader's virtual grid. Use a phase's existing `scaleMultiplier` for an intentional per-move adjustment on top of the shared baseline.

Each phase also has a **Phase Scale Curve** beside its `scaleMultiplier`. The curve is evaluated from `0` to `1` over the phase's authored effect lifetime, or over its resolved Travel duration when Travel is enabled, with its value multiplied by the composed world-plus-phase scale. A constant `1` curve preserves the current size. Values below `1` create a shrink or grow-in, values above `1` create an overshoot, and the curve can be edited directly in the Combat VFX Library inspector. For travelling phases, this phase-lifetime curve composes with Travel's independent start/end scale curve; it does not alter the path, sprite canvas, or shader grid.

Combat phase anchors must stay in the Chainling visual space. In particular, `ImpactAnchor` resolves from the slot's `CameraFocus`/visual root; the `Targeter` transform is a ground-selection indicator and must not be used for strike or impact VFX placement.

### Facing And Mirroring

Phase positions and offsets are authored from the player's non-mirrored perspective. At spawn time, live combat and the Animation Previewer read the attacking Chainling's existing `CombatChainlingVisual.FlipX` value. When it is enabled, they negate authored X offsets while preserving Y and camera-depth corrections, then call `CombatMoveVFX.SetMirrorX` on the complete VFX instance. This mirrors sprite meshes, particles, trails, and child presentation together, including travel phases whose scale is updated every frame. Prefabs therefore need only one authored orientation; opponent attacks automatically use the opposite facing.

## Travel Authoring

Every phase config has static placement plus an optional **Travel** section. Static placement owns the phase anchor, attachment policy, shared `spawnOffset`, camera-depth offset, sorting offset, and base scale. Enable Travel only when the whole spawned prefab should cross battlefield space.

- **Start / End**: choose independent anchors and endpoint offsets. The shared `spawnOffset` and depth correction apply to both endpoints; endpoint offsets are the additional move-specific correction.
- **Follow Anchor**: off by default, taking a deterministic snapshot at spawn. Enable it for a moving target, tether, or homing visual. `Midpoint` has no single transform and therefore always behaves as a snapshot.
- **Duration Source**: `Sprite Frame Span` uses `(frame count - 1) / FPS`, so the final sprite frame arrives at the end. `Effect Lifetime` uses the full authored lifetime. `Explicit Seconds` ignores prefab timing. `Constant Speed` derives duration from the resolved path length and `Speed Units Per Second`.
- **Travel Progress / Velocity Profile**: the cumulative curve controls path progress and therefore acceleration/deceleration; it starts at 0 and ends at 1. World Y Arc adds a world-space parabola on top. Keep a zero arc for contact slashes.
- **Sprite Timing**: `Preserve Prefab FPS` keeps the authored sequence speed. `Fit Frame Span To Travel` makes the final unique frame arrive at the endpoint. `Fit Effect Lifetime To Travel` fits the final-frame display interval into the travel duration.
- **Scale**: start/end scale multipliers are applied to the prefab's authored root scale and interpolated through the Travel scale curve. The phase's separate Phase Scale Curve can animate the complete phase on top of that travel scaling.

Travel is always world-space. It never attaches the spawned VFX to a combatant after spawn, although either endpoint can optionally follow its live anchor. Constant-speed duration is resolved from the spawn-time endpoint snapshot; following anchors continue to move the path without changing that duration. Keep local sprite-frame motion in the prefab for slash smears and expressive animation; use Travel for the distance between combatants.

The proof entries demonstrate both timing modes: `baseline_striker` moves its Strike from `AttackerCameraFocus` to `TargetImpact` using the authored sprite-frame span, while `cipher_shot` moves its Projectile from `AttackerProjectileOrigin` to `TargetImpact` over 0.35 seconds with a 0.35 world-Y arc.

For a speed-authored projectile, enable Travel, choose `Constant Speed`, set `Speed Units Per Second` to `10`, and leave the default linear progress curve in place. A 5-unit resolved path lasts about 0.5 seconds; changing the target distance changes the duration while preserving the configured average speed. Add a shallow ease-in/ease-out progress curve when the projectile should accelerate and decelerate, then use `Fit Frame Span To Travel` when its final authored frame must arrive exactly at the target.

## Frame Events And Previewing

Frame-authored `VFX_Sprite` events remain `SpriteFlipbookVfxDefinitionSO` events. Assign its optional `pixelBattlePreset` to render with the shared pixel system; this does not convert the event into a `CombatMoveVFX` prefab.

The current `baseline_striker` move track is empty, so `Baseline_Striker_VFX.asset` is not dispatched during the canonical phase preview or live move path. It remains available as an isolated flipbook definition for explicit `VFX_Sprite` events; it does not overwrite `PF_PixelBattle_StrikeSlash`.

Use `Tools/Chainbound/Combat/Animation Previewer` and `Play Attack Pair` to test move phases. Use a temporary `VFX_Sprite` event to test a frame-authored flipbook. For both paths, verify source frames, lifetime alpha, grid chunkiness, and front-of-body depth before promoting content into a saved track or library entry.
