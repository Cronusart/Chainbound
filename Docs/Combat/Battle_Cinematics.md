# Battle Cinematics

Camera, time, screen, light, particle and volume effects layered on top of the move VFX so moves land with weight: a
push toward the user on wind-up, a punch, pan and directional kick on contact, a short hit-stop, pixel focus lines, a
flash burst, signal-tear bands, lens and chromatic punches, a type-coloured light flash on the stage, pixel particle
bursts and a background dim. The victory banner gets a looping celebration. Everything stays on the Resurrect 64
palette: colours come from the move's type (`CombatTypeColors`, snapped with `Resurrect64Palette.Snap`), coverage is
binary per art pixel (ordered dither), particles use the existing palette particle sheets. Original effects; Cassette
Beasts was a feel reference only.

## Pieces

| Piece | File | Role |
| --- | --- | --- |
| Profile | `Cinematics/CombatCinematicsProfileSO.cs`, asset `Assets/Data/Combat/VFX/Cinematics/CombatCinematicsProfile.asset` | All tuning, per beat and per weight; layer switches; shader, particle-sheet and texture references (keeps them in builds). Referenced by `CombatVFXLibrary.Cinematics`. |
| Beats | `Cinematics/CombatCinematicBeat.cs` | `CombatCinematicBeat` (kind, weight, type, source, target, crit, KO, wall, damage share, winner) and `CombatCinematicWeightResolver`. |
| Director | `Cinematics/CombatCinematicsDirector.cs` | Added to the presenter's GameObject at runtime. Turns beats into effects on unscaled time. |
| Screen pass | `Cinematics/CombatScreenFxPass.cs`, `Assets/Sprites/Shaders/CombatScreenFx.shader` | One full-screen triangle before post-processing: tinted vignette, flash burst, focus lines, signal tears, on a 180-row art-pixel grid. Enqueued only while active. |
| Particles | `Cinematics/CombatCinematicParticles.cs` | Pooled world-space systems on the palette particle sheets (sparks, embers, dust, glints, shards, bits, snow, bubbles, coins, confetti), emitted by code: aimed bursts, converging motes, rising glints, ground rings. |
| Victory | `Cinematics/CombatVictoryCelebration.cs`, `Assets/Sprites/Shaders/CombatVictoryRays.shader` | UI half of the victory loop (rays, confetti, shine, twinkles, card pop); calls the director's scene half. |
| Dim | `CombatBackgroundDimController.cs` (+ pass, volume component) | Now driven by the director: constant + per-move pulse, beat spikes, a victory override. |

## Beats (emitted by `Combat2BattlefieldPresenter`)

| Beat | Where | What plays |
| --- | --- | --- |
| MoveStart | `HandleMoveUsed` after the announce hold | Camera push and pan toward the user; heavy and signature casts add a dark type-tinted vignette, a dim spike, a type glow light and converging motes; signature casts add focus lines on the user. Support moves: soft glow and rising motes. |
| Release | ranged release frame | Small kick back along the shot; signature shots flick focus lines. |
| Contact | melee contact frame | Reserved (the hit beat carries the punch). |
| Hit | `HandleDamage` on `DamageDealt` (not DoT or recoil) | Hit-stop, FOV punch, pan toward the target, kick along the hit, focus lines on the target, flash burst, signal tears (crits, signature), lens and chromatic punch, dim spike, light flash, sparks, type bits, dust ring. Scaled by damage / max HP; crits and knockouts hit harder. |
| Miss | `HandleMiss`, `HandleDodge` | A small whiff pan. |
| Blocked | `HandleBarrierBlocked` | A clang: short punch, sparks and shards. |
| Support | each recipient of a utility move | Type glow light and rising glints. |
| KnockOut | `HandleChainlingKO` | 0.3 time scale for 0.32 s (slow motion), big punch, tears, rising glints. |
| BattleEnded | `HandleBattleEnded` | Clears transient effects. |

Weights: `VFXEntry.cinematicWeight` (Auto, Light, Heavy, Signature). Auto treats prefab names with `_Sig_` as
Signature and `Heavy` or `ImpactBlast` impacts as Heavy.

The ten Mythic signature animations (see Pixel_Battle_VFX_System.md, Mythic signatures) are `PF_VFX_Sig_*` prefabs,
so they play Signature beats. Those that build up at the target as a strike or projectile hold the hit with the
entry's `impactDelay` until their climax frame, so the Hit beat (punch, hit-stop, flash) lands on it.

## Camera and time

- The camera is never fought: the director changes field of view and position in `RenderPipelineManager.beginCameraRendering`
  for the combat camera (and the overlay cameras in its stack) and restores them in `endCameraRendering`. A camera that
  began a render without ending it is restored on the next frame, so a skipped render can never block later punches.
- A beat applies on the frame it fires (`Play` recomputes the frame), so the impact spawn frame already shows it.
- Hit-stop sets `Time.timeScale` (0.05 to 0.06) for 45 to 90 ms of unscaled time; it restores the previous scale only if
  nothing else changed it meanwhile (a pause menu wins). Presentation coroutines simply wait longer.

## Victory celebration

`CombatPostBattleReportController` starts it with the banner page for Victory and Capture outcomes and ends it when the
page exits. On a 2.6 s loop: the banner card pops, a shine sweeps across it, confetti bursts fall in front, glints
twinkle around it, thin dithered gold rays turn behind it (kept out of the banner band); in the scene the winners hop in
turn, fireworks burst at fixed screen spots, glints rise around the winners, the camera slowly pushes in (0.86 FOV) and
pans toward them, a warm light glows over them and the background dim deepens.

## Accessibility and switches

- Profile layer switches: camera motion, hit-stop, screen effects, volume punches, lights, particles, background dim.
- `CombatCinematicsSettings.ReduceMotion` (no push, punch, kick, hit-stop) and `ReduceFlashes` (no flash, tears or light
  flashes) are runtime statics for a settings menu.

## Projectile tips and strike depth (same change)

- `CombatMoveVFX.travelLeadPixels`: canvas pixels from the canvas centre to an effect's leading point. Travel lands that
  point, not the centre, on its start and end anchors, so a projectile leaves the muzzle and stops at the target.
  `AgentScripts/AuthorCombatCinematics.cs` `Leads` measures it from every travelling projectile strip's PNG (median
  rightmost opaque column, tip row); a projectile-phase effect played in place at the target has no tip. Cipher Shot's bolt tip sat 45 px (about 5 world units) ahead of its centre and flew past targets.
- Cipher Shot, Pulse Shot and Flame Charge fly at body height (spawn offset Y 2.5) with no centre offsets; Quick Jab's
  strike moves toward the camera like every other strike (it was hidden behind its target) and starts at the user.
  `CombatCinematicsTests` guards both rules.

## Authoring and verifying

- `unity command run_script --file AgentScripts/AuthorCombatCinematics.cs --entry AuthorCombatCinematics.All`
  (Profile, Entries, Leads). `ProfileFromDefaults` resets the asset's tuning to the code defaults.
- Tests: `CombatCinematicsTests` (weights, defaults, wiring, depth, tips, shaders compile).
- Live: `AgentScripts/MockCombatVfxBattle.cs`. `Begin` injects a scripted battle; when the open harness already starts
  its own encounter, `Attach` scripts that battle instead (plan for the monke/gecko vs keyper/marrowhead lineup, a
  knockout finale, victory captures with `ScreenCapture` so the HUD and banner are included).

## Cost and limits

- One full-screen ALU pass only while an effect is active; two pooled point lights (URP per-pixel additional lights);
  one particle system per sheet; one runtime volume (lens distortion, chromatic aberration) at weight 0 when idle.
- Lights and the stage dim interact: the dim multiplies the lit stage, so light flashes read as local glows.
- Running EditMode tests through the pipeline with an unsaved open scene saves that scene; check
  `SceneManager.GetActiveScene().isDirty` first.
