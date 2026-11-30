# Rarity v2 / status economy implementation audit (V1)

Read-only audit of `sync/local-20261020` working tree (HEAD fd1a395a, 2026-10-27 23:45 CT) against `COMBAT_ISSUES_MASTER.md` C01–C24. Written 2026-10-28. Uncommitted. Every fix below is a **PROPOSAL**; nothing was changed.

Data source of truth: `Docs/Specs/Combat/Data/Moves.csv`, `Statuses.csv`, `SpeciesMovePools.csv`. Eff/AP figures come from the repo's `power_core` model (ref 42.18) on today's CSV.

## (a) C tasks incomplete or wrong

| Task | State | Evidence |
|---|---|---|
| C17 manifest re-export | **Not done** (expected last step). | `backend/Chainbound.BattleService/manifests/gameplay-manifest.json` dated Oct 25, sha256 `f6788b09…abeb9e`. Real diffs vs CSV: all_in (3, 98, 4); hammer_sync / cryo_ray apCost 4; baseline_barrage AP 2 (CSV 3); majority_pressure Mined (CSV Block); ~17 RV2-D1 power trims; scorch_shot / zipped_strikes / civet_beam chances; extraction_hit, script_loop, viral_surge, wildcard_swap old shape; yield_spike HODLed and crash_routine GlitchedMind missing; status rows HODLed, FiftyOnePercentAttacked (dur 1), SearField (dur 1), BurnedTokens, Unsealed, Overleveraged old text. |
| C10/C11 generated TS | **Inconsistent.** | All 8 generated headers (both `_shared` copies) stamp `manifestHash=f6788b09…` (the stale manifest) while their bodies already match the new CSV (move_ap 0 diffs vs CSV). After C17 the headers must be regenerated or `move_ap_parity_test` hash assertion fails. |
| C18 test | **Weaker than specified.** | `ApCostLadderTests.cs:1025–1032` only asserts the bug_payoff / baseline_striker GUIDs appear *somewhere* in `Kreechank.asset` (baseline_striker is also learnable, so the initial-move check is vacuous). The spec's "no Common body's FlagshipMove is Mythic" assertion is missing. Data itself is correct (`Kreechank.asset` L36 flagship bug_payoff, L38 initial baseline_striker). |
| C19 HODLed | **Implemented as written, but the spec's "peak +2" is never live.** | `StatusProcessor.cs:251–268` ramps, then L275–283 ticks and reverts in the same end step. With yield_spike's 2 turns (`Moves.csv:145`), Def is +1 during turn 2 only; +2 exists for zero actions. `CombatDecisionRoundTests.cs:190–212` asserts the transient +2 log event, so it locks this in. `Statuses.csv:36` default duration 3 vs move 2. |
| C21 BurnedTokens | **Heal done; Atk body wrong.** | Heal: `StatusProcessor.cs:44,74–77,122`, `CombatResolver.cs:4075`. But `Statuses.csv:43` StageEffects `MeleeAtk:-1:false` = per-EOT ramp (applyOnce=false), so no Atk drop on application; −1 at EOT1, −2 at EOT2 then reverted → effectively Atk −1 for one turn. `IsDebuff=false` → not cleansable, not counted by DebuffCountAtLeast. `BurnedTokens_HealsKindledTickOnly` (`CombatDecisionRoundTests.cs:263`) builds a synthetic def, so it does not test the real row. |
| C22 | Data done; **card/status text wrong.** | `Moves.csv:129` majority_pressure "Foes lose Speed and accuracy"; `Statuses.csv:37` FiftyOnePercentAttacked has only `Speed:-1`; no Engine reader of the status (only `StatusId.cs:51`, comment "Team slow & acc down"). Accuracy part does not exist. |
| C23 Shattered | Done (owned 2-turn stage, `ChemistryResolver.cs:485–497`; test `CombatChemistryReactionRedesignTests.cs:94`). Notes: `Statuses.csv:29` still Class Instant / Duration 0 while runtime builds a Duration-2 instance; each new Mined→Block reaction adds another instance (no refresh), so repeated triggers stack −1s. The test does not assert "the triggering hit uses the lowered Def". |
| C13 | Done; one combined test instead of three named cases (acceptable). `Moves.csv:52` description omits the 50%. |
| C24 | Done (`StatusId.cs:52,54`; Overleveraged `[Deprecated]`; Unsealed summary deprecated; `NoLearnPoolContainsThreadLock` `ApCostLadderTests.cs:1010`). Unsealed keeps IsBuff=true and a live consumer at `CombatResolver.cs:7526` (dead path, no producer). |
| C01, C02, C03–C09, C12, C14 | Clean. C01 `ApCostLadderTests.cs:556,558` = 30/11. C02 legacy seed buttons/methods gone. C09 64/25/9/1.7/0.28/0.02 in `VendingConfig_Default.asset` L17–23, `VendingConfigSO.cs:47`, both `vending_config.ts` L11. C06 curve in `ProgressionConfig_Default.asset` L28–34, validator `BalanceBoardValidator.cs:75–88`. C14: stale sha / "not deployed yet" no longer present. KNOWN_POOL_HASH `a73693d8…` recomputes from the 135 ids. |
| C15 | Not runnable here (no Unity/Deno); see (f). C16 not done by design. |

Docs drift (not a violation): the plan file's multipliers 1/.72/.48/.28/.14/.06 are superseded by the decided curve; master doc L616 "Nothing is implemented" is stale.

## (b) Moves not working as intended (by severity)

1. **bug_payoff (Kreechank signature, Epic)** — `Moves.csv:171` needs 2+ debuff *statuses*; `MoveResolveProfile.cs:473,617,749–775` counts only `isDebuff` statuses, not stages. Kreechank's kit (`SpeciesMovePools.csv:8`) produces none: defense_corrupt is a stage only (`Moves.csv:167`), bug_fix/error_correction cleanse. Solo it is a plain 52/2. PROPOSAL: count negative stages as one debuff each, or give Kreechank a status producer.
2. **yield_spike (Hopoch signature, Legendary)** — HODLed delivers Def +1 for one turn (see C19). PROPOSAL: apply HODLed for 3 turns (matches `Statuses.csv:36`) so +1/+2 are each live for a turn, and fix the test to assert stage values at action time.
3. **deflation_mark (Rare)** — Atk −1 does not land on hit, ramps, and is not a debuff (see C21). PROPOSAL: `Statuses.csv:43` → `MeleeAtk:-1` (applyOnce) and IsDebuff=true.
4. **majority_pressure (Epic)** — "accuracy down" is unimplemented. PROPOSAL: fix text, or add an accuracy stage.
5. **script_loop (Common)** — condition DebuffCountAtLeast:1 (`Moves.csv:163`) has no producer in Kitsauto's pool; same stage-blindness as bug_payoff. Low impact.
6. **crash_routine** — tags `UTIL|TRIG|DMG` with power 0 (`Moves.csv:172`). Cosmetic mislabel.
7. **Shattered** stacking on repeat reactions (see C23). Low; verify intent.

## (c) Tier misalignments (eff/AP, ranked)

V2 bands: C 13–18.25, U 18.25–22, R 22–25.5, E 25.5–28.25, L 28.25–30.75, M 30.75–35. Typed medians today: C 16.5, U 17.6, R 22.1, **E 27.2, L 23.1**, M 29.9.

1. **Whole Legendary tier below Epic** — no Legendary reaches its band (max deep_reap 26.6); phantom_hack 28.8, interest_strike 27.8, momentum_drill 27.8, flame_charge 27.4 beat every Legendary. Already tracked as undecided F-E07. PROPOSAL: decide F-E07; lift Legendaries ~+10–15% power rather than trimming Epics.
2. **glitch_barrage (Mythic) 16.9** — Common-level. PROPOSAL: 3 → 2 AP with power 18 → ~22 (≈30.8 eff).
3. **all_in (Mythic) 13.7** with team AP counted — not in any pool, so low risk. PROPOSAL: accept as a meme pick or document it as intentionally below band.
4. **yield_spike (Legendary) 15.6** in the model (HODLed priced −20; even at 0 it is 25.6, Epic level). PROPOSAL: fix HODLed per (b)2, then power 56 → ~62.
5. **finish_burn (L) 18.9** and **combustive_shift (L) 20.5** — below the Rare median. PROPOSAL: finish_burn 3 → 2 AP at ~56 power (≈29); combustive_shift 22×2 → ~31×2 (≈28.9).
6. **hammer_sync 24.1 / cryo_ray 23.4 (L starter signatures)** — Rare-level; rarity_power_v2 F3 notes cryo_ray loses to frost_shot spam. PROPOSAL: power 80 → ~96 at 3 AP to reach 28.25, or accept starter signatures as below band and record it.
7. **Rare 3-AP hits at Common level** — chaotic_resonance 17.0, ap_siphon 16.6, coordinated_shot 16.5; Rare lean_hit 23.2 / rapid_strike 23.4 beat most Legendaries. PROPOSAL: 3-AP Rares +~14 power (or 2 AP at current power); leave 1-AP Rares.
8. **bulwark_blow (Epic) 13.0** on a neutral board (uses Def, likely fine on Blockwyrm). PROPOSAL: verify with a Def-scaled model before tuning.
9. **volatile_shot (U) 10.0**, typeless Rares overdraw_snipe 11.3 / refined_slam 11.1 — below the Common floor. PROPOSAL: review in the next trim pass.

Learn-pool rule (plan hard constraint): all 18 pool rows pass the band rule with a strict-top signature; learn weights strictly favour lower tiers (Mythic hardest). Clean. Note: Hopoch's OffType exception deep_reap (Legendary, `SpeciesMovePools.csv:18`) is equip-only, not a learn-pool entry, and outperforms its own signature.

## (d) Manifest / parity

- CSV ↔ Move assets: 0 diffs. Pools CSV ↔ species assets: 0 mismatches. Statuses CSV ↔ StatusDef assets: 0 real diffs.
- CSV ↔ manifest: stale (see C17). `move_ap_parity_test.ts`, `known_pool_parity_test.ts` and Unity `ManifestParityTests` are expected to FAIL until C17 + TS regeneration.

## (e) Known bugs

1. Bug Payoff unreachable: **still exists** (b1).
2. HODLed ramp: **still exists** (b2).
3. BurnedTokens Atk body: **still exists** (b3).

## (f) Check scripts

| Script | Result |
|---|---|
| rarity_v2_impl_check.py | 38 IMPLEMENTED / 1 PENDING (T12 = C17); 20 PASS / 0 FAIL |
| rarity_v2_decisions_check.py | 55 PASS / 0 FAIL |
| rarity_power_v2_check.py | 105 PASS / 0 FAIL |
| species check | 65 PASS / 0 FAIL |
| no_effect_moves_check.py | 95 PASS / 26 FAIL; all 26 are pre-change expectations (e.g. P-extraction_hit-unpooled, R-hammer_sync 4 AP, F-all_in-stats, D-stale-*). Needs re-baseline. |
| projected_meta | 86 PASS / 9 FAIL; FAILs read an archive snapshot (`_meta/git_status.txt`, no backend dir) and are environmental/stale. Sim: Kitsauto 77.8%, Hopoch 88.8%, Balloom 6.6%; Validape vs Kitsauto 7.5%. |
| status_economy_v2_check.py | **Fails in-repo: `power_core` module missing** (not fixed). With a scratch copy outside the repo: 84 PASS / 7 FAIL; TIME-11, TIME-16, BODY-01, P-SCRIPT-POOL, INV-08, INV-11 are stale pre-fix claims; INV-07 is the expected orphan list. |
| Unity / Deno tests | Not run (no runtime here). |
