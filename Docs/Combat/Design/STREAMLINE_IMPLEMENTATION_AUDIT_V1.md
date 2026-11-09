Superseded 2026-10-31: Signature is the only chemistry mode. The four pair overrides are removed. Legacy chemistry is gone. Prime and Surge stay off.
# STREAMLINE_IMPLEMENTATION_AUDIT_V1

**PROPOSAL.** Audit of the committed Effects v2 streamline. No repo file was edited. No PR.

Source of truth: the snapshot `chainbound_combat_snapshot_slim_20261031_0221` (local working tree, uncommitted work included). Commit under audit: `57312dce` (2026-10-30 20:00 CDT), which is HEAD in `_meta/git_log.txt`. Engine files for the streamline are clean in `_meta/git_status.txt`. `HudCardView.cs` is still dirty, so the arrow row described below is working-tree state on top of that commit. [C-GIT-HEAD] [C-GIT-ENGINE-CLEAN] [C-GIT-HUD-DIRTY]

Check: `streamline_impl_audit_v1_check.py`. Tally: **101 PASS / 3 FAIL / 104 claims**. Sim: `streamline_impl_audit_v1_sim.py`. The three failures are real data holes, not script errors.

The shipping config is still Legacy. Signature chemistry, Focus, Taxed, Discount, Exposed, the regen cut, and the chemistry-aware AI are in the code and off. The Forkrook pool change is in the data and on. [C-DEFAULT-LEGACY] [C-DEFAULT-MARKS] [C-POOL-FORK]

## (a) Headline

The chart Cronus decided is in the code, cell for cell, and the live match is still the old chart. `SignatureChemistryRules` matches all 57 cells of the V3 diff, the chemistry asset still holds the legacy outputs, and `CombatResolverConfig_Default.asset` leaves `chemistryOutputMode` and `enableChainMarks` at their defaults (Legacy, off). [C-PLAN-57] [C-PLAN-MATCHES-CODE] [C-MATRIX-57] [C-MATRIX-LEGACY] [C-SIG-13]

What players get today is the new Forkrook pool sitting under Legacy Splinter. A spread move that already hits every foe is multiplied by `splinterDamageMultiplier` 0.65. The three new spread moves are in that pool. Signature Focus, which would put +15% on the picked foe and leave the other foe at full spread damage, does not run. [C-FOCUS-LEGACY-65] [C-FOCUS-SIG] [C-FOCUS-15] [C-CFG-SPREAD-TAX] [C-FORK-SPRAY]

On the median body (HP 124, melee 58/52, ranged 54/48), a bare Rare 2 AP hit of power 46 still KOs on turn 3. The HP taper at its median +33.3% (HP 165) moves that bare fight to turn 4. Kindled and Leak do not. Kindled is 11.3% of the damage in that 3-turn soak and 12.7% after the taper. Leak is 19.4% either way. Signature Burn and legacy Rugged both finish on turn 2, and the taper puts both back on turn 3. Melee Shattered stays a turn-2 kill after the taper, because the Def −1 lands on the same hit. None of that is live until the flag flips, except the Forkrook 0.65 cut, which is live now.

### Top recommendations

1. **Do not flip Signature on while Legacy Splinter still cuts an already-spread move by 0.65.** Exempt moves whose targeting is already `AllEnemies`, or make Focus the body in both modes. `CombatResolver.cs:2217`.
2. **Keep the HP taper and the 6% / 10% DoT percents where they are.** This remeasure does not show a new stall, and it does show melee Shattered still killing on turn 2 after +33.3% HP.
3. **Fix Defueled so it reverts owned stages.** Legacy is still the default, which is the case V3 said was worth the small patch. `ChemistryResolver.cs:673`.
4. **Stop the utility AI from preferring `risk_marker` over a chip once both foes are Taxed.** The flat utility score is 29. The already-taxed Fork Spray score in the sim is 18.6.
5. **Delete or rebuild the 51-entry `StatusCatalog.asset`.** The catalog under `StatusDef/Catalog/` has 61 entries, matching the status defs. The shorter file is a subset.

### Questions

Listed in (j). The ones that block a flag flip are the Splinter 0.65 cut, the `mev_extract` card, and whether Exposed should multiply the hit that applied it.

## (b) Plan vs snapshot

The 57-cell table in V3 §4.4 matches `SignatureChemistryRules` (0 mismatches) and the legacy half matches `TypeChemistryMatrix.asset` (0 mismatches). Meme has no cell. [C-PLAN-MATCHES-CODE] [C-MATRIX-LEGACY] [C-MATRIX-MEME] [C-SIG-MEME-ABSENT]

| Item | Verdict | Evidence |
|---|---|---|
| D1. Signature behind a flag, display first | Done | Default asset omits the field. Code default is Legacy. [C-DEFAULT-LEGACY] |
| D2. Forked weakness applies Anchored, before wall-breakers | Done, Signature only | `TypeChemistryMatrixSO.cs:220`. [C-SIG-FORKED-FIRST] |
| D3. No ailment slot | Done | Several statuses still coexist. No slot rule in the resolver. |
| D4. Drained is regen +1 for 1 turn | Done in Signature. Catalog unchanged, which is what §5.6 asked | `StatusProcessor.cs:333`. Catalog row is still duration 3, EoT −1. [C-DRAIN-CUT] [C-ROW-DRAINED-CATALOG] [C-CLOCK-DRAIN-HOLD] |
| D5. Gas signature is Taxed | Done | `Taxed = 132`. [C-ID-TAXED] [C-SIG-13] |
| D6. Glitched signature is Exposed, sharing Exploit Mark's ×1.15 | Done, with a same-hit burst | `DamageCalculator.cs:165`. Resolve runs before the damage call, so the applying hit is included. [C-EXPOSED-BODY] [C-ORDER-CHEM-BEFORE-HIT] |
| D7. Node feeds the ally | Done | `AttackerAlly = 2` at `TypeChemistryMatrixSO.cs:12`. [C-RECIPIENT-ALLY] |
| D8. Path 3 harness only | Done, off | [C-DEFAULT-MARKS] |
| D9. Manifest bump | Not started | Exporter file is present. No bump is recorded as shipped. [C-MANIFEST-EXPORTER] |
| D10. Focus keeps the Splinter id, +15% on the picked foe of a spread | Done in Signature. Legacy still spreads or cuts | `CombatResolver.cs:2206` and `:2221` and the 1.15 apply on the picked foe. [C-FOCUS-SIG] [C-FOCUS-15] [C-CFG-FOCUS] |
| D11. Chemistry durations are one turn or one use. Burn and Regen tick twice | Done via `durationOverride`. Move rows keep their own durations | Jammed/Slowed/Isolated/Drained/Shattered overrides are 1. Burn and Drip are 2. Cascade Failure override is 0, so it keeps the counter. [C-SIG-13] [C-SIG-WALL-CASCADE] |
| D12. Burn re-hit steps to 12%, cap 2 | Done | `CombatConstants` 0.06 and 0.12. Re-hit does `beforeCounter + 1`. [C-BURN-6-12] [C-BURN-REHIT] |
| D13. `mev_extract` uses the regen cut for 2 turns, then a price pass | Partial | Payload is `MEVExtracted:2` (`Moves.csv:162`). Signature skips the end-step drain and cuts regen. The card still says "The foe loses 1 AP at each end step for 2 turns. You do not gain it." No reprice. [C-MEV-PAYLOAD] [C-MEV-TEXT-LEGACY] [C-ROW-MEV] |
| D14. `risk_marker` taxes both foes, stays 1 AP | Done, not repriced | `Moves.csv` Targeting AllEnemies, AP 1, Rare. Asset targeting matches. The utility override stays `SingleEnemy`, and the move loop already visits each foe, so both get the surcharge. [C-RISK-TARGET] [C-RISK-TEXT] [C-MOVE-PARITY] |
| D15. `Math.Max` surcharge. Discount is its own field | Done | `ChainlingInstance.cs:199`. Discount is applied after the passive floor and can reach 0. Recharge moves and passives never take it. [C-TAX-MAX] [C-DISCOUNT-FLOOR] [C-DISCOUNT-RECHARGE] [C-SPEND-BOTH] |
| D16. Forked spread pool with Signature | Done in the data, live under Legacy | Pool is `fork_split \| chain_arc \| split_volley \| fork_spray \| chain_fork`. [C-POOL-FORK] [C-FORK-SPRAY] [C-FORK-VOLLEY] [C-FORK-ARC] |
| D17. Minefolk unchanged | Done | No Minefolk species file in the dirty list. FOMO stays a legacy cell. |
| Phase 0 card text | Partial | `mev_extract` still describes the legacy drain. No move description names Backlash, Dusted, Defueled, Corroded, FOMO, Leaked, or Siphoned. [C-TEXT-RETIRED-WORDS] [C-MEV-TEXT-LEGACY] |
| Phase 1 one formatter, four chips, preview | Partial | `CombatEffectChipFormatter` has the words, the pill, "ALREADY TAXED", "PINS FORKED", and "WALL BREAK". The dirty `HudCardView` clears the text strip and draws type-tinted arrows from those chips. Y opens the wording. [C-CHIP-TAXED-PILL] [C-CHIP-FOCUS] [C-HUD-ARROWS] [C-HUD-PILL] |
| Phase 2 one clock | Done | Broadcast, Anchored, Taxed, and Discount are next-action statuses. Kindled, Rugged, and Drip are end-step ticks and do not hold. `broadcast` payload is `Broadcast:1`. [C-NEXT-BROADCAST] [C-NEXT-ANCHORED] [C-NEXT-TAXED] [C-NEXT-DISCOUNT] [C-CLOCK-ENDSTEP] [C-BROADCAST] |
| Phase 3b pulls | Diverged from the learn-pool rule | `rapid_strike` and `baseline_volley` are in no pool. The rule says prefer building empty moves over pulling them. The buildout itself matches D16. [C-POOL-RAPID-GONE] [C-POOL-VOLLEY-GONE] |
| Phase 4 chain marks | Done, off | [C-DEFAULT-MARKS] |
| Pricing pass | Not started | Recorded as not done in V3 §13.4. This audit did not invent eff/AP numbers. |
| Defueled owned-stage hole | Not started, and Legacy is the default | `ChemistryResolver.cs:673` reverts `temporaryStageDelta` and the Slowed fallback. It does not walk `ownedStageDeltas`. [C-DEFUELED-HOLE] |
| V1 (round 24) rec 1, stage arrows | Partial | Dirty HUD arrows plus a turn count. The glossary word is on Y and on the pill, not on the compact arrow. [C-HUD-ARROWS] |
| V1 rec 2, twelve words | Partial | Sole-producer names are still in the catalog. List in (g). |
| V1 rec 3 and 6, Primed pip including Broadcast | Done | [C-NEXT-BROADCAST] [C-CHIP-FOCUS] |
| V1 rec 4, Backlash applies nothing | Done in Legacy. Signature replaces those cells | Retired exception on Backlash. Signature Burned→Bot is Burn. Signature Bot→Mined is Drained. [C-BACKLASH-RETIRED] |
| V1 rec 5, `[Deprecated]` on dead rows | Done for the phase 0 set, and for older dead rows | Display names include Overclocked, Bridged, Firewalled, Halted, Crashed, Evasive, Amplified, Narrowcast, BacklashType, LiquidityPump, TypeCoating, HypedTypeCoating, Rekt, Offline, Overleveraged, Unsealed, Relay. [C-DEPRECATED-MARKS] |
| V1 rec 8, document the Defueled hole, do not fix it in the text pass | The hole is still there | See the Defueled row above. |
| V1 rec 9–10, timed-stage opcode | Not started | Stages still ride status ids. Expiry reverts owned deltas. [C-REVERT] |
| V1 rec 11, Bot→Glitched stays Jammed | Diverged in Signature, kept on the asset | Legacy cell is status 108 (Jammed). Signature output is Drained. [C-BOT-LEGACY-JAMMED] [C-BOT-SIG] |
| V1 rec 12, rebaseline the old check scripts | Not started | `status_economy_v2_check.py` is still the prior round's script. |

Wall-breakers match the decided list: Gas or Burned into Staked is Isolated for 1, Mined into Block is Shattered for 1, Glitched into Block is Cascade Failure with duration 0. [C-SIG-WALL-ISOLATED] [C-SIG-WALL-SHATTER] [C-SIG-WALL-CASCADE]

## (c) Consistency

Moves: 214 CSV rows, 214 move assets, 0 diffs on id, power, AP, and targeting. [C-MOVE-PARITY]

Statuses: the enum has 68 ids besides None. The CSV and the `StatusDef_*.asset` files have 61. Missing from both: Reinforced, DustStorm, BridgedOut, ForkedChain, CompressedData, MemeSurge, NodeRelay. [C-STATUSDEF-COUNT] [C-STATUSCSV-ENUM] Reinforced, DustStorm, CompressedData, and MemeSurge are named in `CombatEffectChipFormatter`. Reinforced is also in the chemistry family map. Nothing can apply them, because they have no definition. BridgedOut, ForkedChain, and NodeRelay have no `StatusId.` use outside the enum. Crashed, Evasive, Overclocked, and Overleveraged are deprecated rows with no runtime consumer. [C-ORPHAN-CONSUMER]

Two catalogs. `StatusDef/Catalog/StatusCatalog.asset` has 61 guids, equal to the def count. `StatusDef/StatusCatalog.asset` has 51 and is a subset. `.meta` files are not in this snapshot, so this audit cannot see which guid a scene points at. [C-CATALOG] [C-CATALOG-STALE]

New ids are present and stable: Exposed 131, Taxed 132, Discount 133. Pumped is still 100. Drained is still 101. [C-ID-EXPOSED] [C-ID-TAXED] [C-ID-DISCOUNT] [C-ID-PUMPED] [C-ID-DRAINED] Taxed, Discount, and Exposed have catalog rows at duration 1. [C-ROW-TAXED] [C-ROW-DISCOUNT] [C-ROW-EXPOSED]

Producer census (exact token in `StatusEffects` or `UtilityEffects`, plus the legacy matrix and the signature table). These have no move token and no chemistry cell: Amplified, Bridged, BridgedOut, CompressedData, Crashed, DustStorm, Evasive, Firewalled, ForkedChain, Halted, HypedTypeCoating, LiquidityPump, MemeSurge, Narrowcast, NodeRelay, Offline, Overclocked, Overleveraged, Reinforced, Rekt, Relay, TypeCoating, Unsealed. Kindled is applied in code by `TryApplyKindling`, not by a CSV token. Damage Intercept is applied in the resolver. Discount, Taxed, and Exposed are signature outputs. The legacy matrix still produces Dusted, Defueled, Corroded, FOMO, Leaked, Backlash, and Siphoned. Under Signature those outputs stop, and the ids stay. [C-ORPHAN-PRODUCER]

No move description names those retired chemistry words. [C-TEXT-RETIRED-WORDS] The card that disagrees with Signature is `mev_extract`, and only after the flag flips. The Drained and Rugged catalog summaries still describe the legacy bodies. That is correct while Legacy is the default, and wrong in the pill if a Signature battle reads the catalog summary instead of `DescribeStatus`. The formatter branches on the mode, so the chip text follows the flag. [C-CHIP-DRAIN] [C-CHIP-EXPOSED]

Presentation vs the arrow. `CombatMatchupMarker.cs` and `Combat2BattlefieldPresenter.Matchup.cs` are not in the tree. Targeting is `CombatTargetIndicatorPresenter` plus `Combat2BattlefieldPresenter.TargetIndicators.cs`. The arrow sets a break label only for `WallBreaker`. The Forked pin is the pill text `(PINS FORKED)`, not a separate arrow mark. `CombatEffectGlyphs` is a white arrow and a white shield, used when the card has no authored sprite. The battle canvas prefab is not in this snapshot, so the authored break-label string was not checked. [C-NO-MATCHUP-MARKER] [C-ARROW-WALL] [C-GLYPHS-ARROW-ONLY]

`CombatEffectsV2StreamlineTests` is in the commit and covers the Forked rule and Already Taxed. [C-TEST-FILE] [C-TEST-FORK] [C-TEST-TAXED] This audit did not re-run Unity.

## (d) Rule compliance

| Rule | Result |
|---|---|
| Move, modifier, and passive ticks before chemistry and status ticks | End step order is passive `EndOfTurn`, then mitigation and barrier timers, then status ticks. Kindled's 6% runs before the chemistry loop inside that status pass. [C-ORDER-EOT] [C-KINDLED-FIRST] [C-KINDLED-6] |
| Same-hit order | `_chemistry.Resolve` at `CombatResolver.cs:2366` applies the reaction, then `CalculateDamageDetailed` runs. Exposed's ×1.15 and Shattered's chip and Melee Def −1 land on the hit that caused them. [C-ORDER-CHEM-BEFORE-HIT] |
| Recharge ticks on the bench | `TickBenchedRecharge` skips actives and ticks only `Recharging`. [C-RECHARGE-BENCH] |
| Timed stat changes end with the status | `RevertChemistryStageEffects` walks owned core and combat stages. [C-REVERT] Defueled does not use that path. [C-DEFUELED-HOLE] |
| Meme has no chemistry | No Meme cell in the asset. No Meme case in the signature switch. [C-MATRIX-MEME] [C-SIG-MEME-ABSENT] |
| Bot is the AP-denial type | Signature Bot, including Bot into Glitched, is Drained. The live asset cell Bot into Glitched is still Jammed. [C-BOT-SIG] [C-BOT-LEGACY-JAMMED] |
| Typed moves beat typeless | No power edit in this commit changed that. 0 move-asset diffs. [C-MOVE-PARITY] |
| Surcharge does not stack | Highest value wins. [C-TAX-MAX] |

Leak is still 10% of the actor's max HP when their side acts. `CombatResolver.cs:5705`. [C-LEAK-10]

## (e) AI

`AIChemistryContext` is installed only when the resolver is in Signature mode. Legacy CPU scoring is unchanged. [C-AI-FLAG] The scorer does not name Backlash, Dusted, or Corroded. [C-AI-NO-RETIRED] It also does not tell Burn from Taxed from Exposed. A defender reaction is +6, an attacker-side reaction is +4, an ally feed is +6, and a Forked or wall exception is +2 more. Already Taxed clears `WouldApply`, so the +6 drops and the advantage share of the hit remains. [C-AI-FLAT] [C-ALREADY-TAXED]

`UtilityStatusAI` adds that preview only on damaging moves. A utility move gets +30, plus 15 per status effect, and never reads the preview. `risk_marker` has no status effect. Its score is 29. [C-AI-UTILITY-IGNORES-PREVIEW] [C-AI-RISK-FLAT]

Sim scores, one estimated hit, median melee, chemistry weights copied from `AIChemistryContext`:

| Choice | Score |
|---|---:|
| Fork Spray, advantage foe plus a resist foe, summed | 6.0 |
| Fork Spray, both foes advantage, summed | 19.2 |
| Focus, scoring only the picked advantage foe | 9.6 |
| `chain_fork` one hit of power 12, advantage (the move is 2–4 hits; this line is one hit) | 8.6 |
| `risk_marker` | 29 |
| Rare power 46, already Taxed, full utility score | 48.6 |
| Fork Spray estimate, already Taxed, full utility score | 18.6 |

Focus makes a spread pick a primary, which is the right target select. [C-AI-FOCUS-PICK] The score for that action is one foe. Two advantage foes are worth 19.2 summed and 9.6 once Focus is up. `risk_marker` loses to the Rare hit (48.6) and beats the already-taxed Fork Spray chip (18.6). The +10 lethal bonus uses the unfocused estimate, so a foe who would die only because of the +15% does not get it. On full median HP that band is empty (`focus_15_would_ko_without_lethal_bonus` is false). It shows up when remaining HP sits between the normal hit and the focused hit.

Aggressive and Defensive add `sa.score` onto damage per AP. They inherit the flat +6 and the one-foe Focus score. They do not have a separate retired-status table.

## (f) Balance deltas

Existing move power, AP, and targeting match the CSV (0 diffs). The fold did not retune a number on an old damaging move. The behavior deltas are the ones below. [C-MOVE-PARITY]

Live now, because the pool shipped and the flag did not:

- Forkrook's button is mostly spread. Legacy Splinter on a move that already spreads multiplies every foe by 0.65 and consumes the status. That is a power cut on `fork_spray` (17), `split_volley` (11, 2–3 hits), and `chain_arc` (28), after any advantage hit that granted Splinter (Forked into Mined, Forked into Bot).
- `rapid_strike` (Rare, 1 AP, power 24, priority) and `baseline_volley` are in no pool. `baseline_shot` stayed on other species.

Signature only, measured as one button into a still median body. Attacker acts first. Roll 0.925. No crit. Hits use the HP-round formula (factor 1, STAB off, +1 inside the multipliers, 10% floor). Rare 2 AP power is the median of 8 such moves: 46. A hit at melee 58/52 is 48 bare, 58 at ×1.2, 66 at ×1.2×1.15, 86 at ×1.2 with Melee Def −1.

| Rider | KO turn now | KO turn at HP 165 | Taken DoT share now |
|---|---:|---:|---:|
| Bare | 3 | 4 | 0 |
| Chemistry ×1.2 only | 3 | 3 | 0 |
| Signature Burn, re-hit each turn | 2 | 3 | 0.065 (scheduled chips 21, taken 8) |
| Legacy Rugged, ticks of k/16 | 2 | 3 | 0.065 (scheduled 22, taken 8) |
| Exposed, ×1.15 on the applying hit and the next turn | 2 | 3 | 0 (the extra is inside the hit) |
| Legacy Corroded, Def −1 from the next turn | 2 | 3 | 0 |
| Melee Shattered, 8% current chip then Def −1 on that hit | 2 | 2 | 0.089 |
| Ranged Shattered, chip only (the drop is Melee Def) | 2 | 3 | 0.105 |

Burn does not shorten the fight relative to Rugged. Exposed does not shorten it relative to Corroded. Both pairs are turn 2 now and turn 3 after the taper. The shape changes: Exposed front-loads (66 then 66). Corroded waits a turn and then hits for 86.

Shattered on a melee hit is the burst that survives the taper. Signature gives that body to every Shard advantage, including cells that were Leaked or Dusted. Leak's own soak lasts 3 turns. Replacing Leak with melee Shattered is a new turn-2 kill on those cells. A ranged Shard hit does not get the Def −1, and the taper puts that soak back on turn 3.

Burned into Bot was Backlash, which applies nothing. Signature makes it Burn, which is a turn-2 finish on this soak. That cell got shorter. Forked into Glitched was Leaked and becomes Focus, which does not damage the foe. That cell got longer.

Charged (+1 AP once) and the regen cut are not in the damage table. The tempo trace is.

Tempo, one deterministic trace, median HP, bare damage, no chemistry multiplier. Fast side is speed 65 and throws the power-46 move for 2 AP. Slow side is speed 57 and throws the median 4 AP move, power 64 (8 such moves). Fast acts first. Two bodies a side.

| Script | First KO | Turns the 4 AP move actually fired |
|---|---:|---|
| Neither | 2 | turn 2 |
| Tax (+1 on the slow side's next move) | 2 | never |
| Regen cut on the slow side's turn-2 regen | 2 | never |
| Both | 2 | never |

The faster pair already takes the first KO on turn 2. Tax and the regen cut do not move that. They do erase the heavy's answer. A 4 AP hit is not a win against two faster 2 AP hits on this body, with or without the new AP riders.

Species and passive numbers from SPECIES_BALANCE_V1 and PASSIVES_V3 were not re-simulated as a 17-species field. This pass did not find a base-stat edit. The passive that shares a name with Discount, `streamlined_flow`, is still the HP-threshold AP cut plus a Melee Def drop. It is not the signature status. The two stack if both are up: the passive applies before the floor of 1, and the status discount applies after and can reach 0.

The 1,200-battle win rates in V3 §13.3 were not re-run. This audit does not treat them as a measured result.

## (f2) Percent DoT and the taper

Kindled is still 6% of max at end of turn, one tick, applied by the kindling passive. Leak is still 10% of max when the leaked side acts. Drip is 6%. Cascade Failure is 25%. Shattered's chip is 8% of current HP and cannot KO. Signature Burn is 6%, then 12% after a re-hit, on max HP. The engine truncates with `(int)(maxHP * percent)`. 6% of 124 is 7. 12% is 14. 10% is 12. [C-KINDLED-6] [C-LEAK-10] [C-BURN-6-12]

Same soak as (f). Share is damage actually taken, so a tick that only needed 1 HP to finish counts as 1.

| Effect | KO now | Share now | KO at 165 | Share at 165 |
|---|---:|---:|---:|---:|
| Kindled, one 6% tick on each attacker turn, no chemistry | 3 | 0.113 | 3 | 0.127 |
| Leak, 10% when the defender would act | 3 | 0.194 | 3 | 0.194 |
| Signature Burn | 2 | 0.065 | 3 | 0.170 |
| Legacy Rugged | 2 | 0.065 | 3 | 0.182 |

The taper adds one turn to the bare fight and to Burn, and it does not add a turn to Kindled or Leak. Their share of the kill moves by about one point (Kindled) or not at all (Leak), because the chip scales with the new HP. A longer Burn fight is where the 12% tick actually shows up: share 0.065 on the 2-turn kill, 0.170 once the taper stretches it to 3. That is the backlog-8 result. Leave the percents. Do not ship the taper to "make DoTs fair." Melee Shattered would still be a turn-2 kill after it.

Signature, once on, stops producing Leak on the two cells that have it today (Forked into Glitched, Shard into Node). Kindled does not go through chemistry, so the streamline does not change it. Under the live Legacy flag, both DoTs still happen on the old cells.

No reaction in this soak creates a turn-2 kill that its legacy analogue did not already create, except Shard cells moving from Leak or Dusted onto Shattered, and Burned into Bot moving from an empty Backlash onto Burn.

## (g) Readability

The formatter can say the twelve-word idea. The compact HUD in the working tree does not. Arrows are buff, debuff, and shield, tinted by the type that caused them, with a turn count. The word is on the Y details list and on the preview pill. `CombatEffectGlyphs` is not a twelve-glyph sheet. [C-GLYPHS-ARROW-ONLY] [C-HUD-ARROWS]

A new player still meets these one-producer names. Proposed card text, **PROPOSAL**, ids kept:

| Still a named row | One producer | Proposed player line |
|---|---|---|
| Sear Field | `sear_field` | Melee Atk −1 until this turn ends. |
| FUD | `verification_lock` | Melee Atk −1, Melee Def −1, Speed −1 for 2 turns. |
| Gas Spike | `fuel_surge` | Melee Atk +2, Melee Def −2. |
| Immovable | `immovable_stance` | Melee Def +2. Forced switches fail. |
| HODLed | `yield_spike` | Melee Def +1 at each end step, then it ends. |
| Shard Partition | `shard_partition` | Speed +1. |
| Bot Swarm | `bot_swarm` | Melee Atk −1 and Melee Def −1 on the foe's side. |
| 51% Attacked | `majority_pressure` | Speed −1. |
| Staggered | `bug_fix` | Your next move deals 10% less, then this is gone. |
| Surging | `risk_spike` | Your next move deals 25% more, then this is gone. |
| Broadcast | `broadcast` | Your next damaging move hits both foes, then this is gone. |
| Thread Lock | `thread_lock` | This Chainling gains no AP. |
| Cipher Lock | `cipher_shot` | Buffs and stat raises fail. |
| Encrypted Seal | `proof_shield` | Debuffs fail. Stat drops still land. |
| Exploit Mark | `exploit_window` | Takes 15% more damage from any attacker for 2 turns. |
| MEV Extracted | `mev_extract` | Signature: next regen is +1 instead of +2, for 2 turns. You do not gain the AP. |
| Kindled | kindling passive | Burns 6% max HP at the next end step. |
| Burned Tokens | `deflation_mark` | Melee Atk −1. The burn tick heals whoever applied it. |
| Glitched Mind | `crash_routine` | May act wrong. |

Exposed, Taxed, Discount, Anchored, Isolated, and the Burn and Regen lines are the glossary. They should stay words. MEV should say Drained. Kindled should say Burn. Exploit Mark and Exposed already share a chip line. [C-CHIP-EXPOSED]

`proof_shield` says "Sealed for 1 turn." Duration 1 now holds through the grant turn, so the seal also covers the next turn. The card is short of the clock. That wants a price look, not a new status.

## (h) Ranked backlog

All **PROPOSAL**. None of these edit `bug_payoff`, `refined_striker`, the RV2-D1 power rows, or learn weights. The Forkrook pool is already changed. Do not pull another move.

| # | Action | Impact | Effort | Where | Test |
|---|---|---|---|---|---|
| 1 | Legacy Splinter does not multiply a move that already targets all foes. | Stops the live 0.65 cut on Forkrook's new spread buttons. | S | `CombatResolver.cs:2217` | `LegacySplinter_LeavesAnAlreadySpreadMoveAtFullDamage` |
| 2 | One status catalog, the 61-guid file. | Removes the subset catalog. | S | `StatusDef/StatusCatalog.asset` | `StatusCatalog_CountEqualsDefs` (61) |
| 3 | A CSV and StatusDef row for the seven enum ids that have neither, or delete the formatter cases. Do not renumber. | Stops chips from naming a status the catalog cannot load. | S | `Statuses.csv`, `StatusDef_*.asset`, `CombatEffectChipFormatter.cs` | `EveryStatusId_HasARow` |
| 4 | Defueled calls the same revert as expiry. | A cleanse undoes Jammed's Accuracy drop while Legacy is the default. | S | `ChemistryResolver.cs:673` | `Defueled_RevertsOwnedAccuracy` |
| 5 | Utility AI treats a redundant Tax as score 0, including `risk_marker`. | Stops a 1 AP button beating Fork Spray once both foes are Taxed (29 vs 18.6). | M | `UtilityStatusAI.cs` | `RiskMarker_LosesToForkSpray_WhenAlreadyTaxed` |
| 6 | Focus scoring adds both foes' damage and the +15% on the picked foe. The lethal bonus uses the focused hit. | A two-weakness spread counts as 19.2, not 9.6. | M | `AIHelpers.cs`, `AIChemistryContext.cs` | `FocusSpread_ScoresBothFoesPlusFifteenOnPrimary` |
| 7 | Rewrite `mev_extract` in the same change as a Signature default, and run the pricer before any AP edit. | The card matches the regen cut. | S | `Moves.csv:162` | `MevExtract_TextSaysRegenCut_OnlyInSignature` |
| 8 | Leave Kindled at 6% and Leak at 10%. | Shares stay about 0.11–0.13 and 0.19 on the median soak. | S | No edit. `StatusProcessor.cs:122`, `CombatResolver.cs:5705` | `Kindled_Still6Percent_OfMax` |
| 9 | Do not apply the HP taper from this remeasure. | Bare Rare 2 AP is already turn 3. Melee Shattered stays turn 2 at HP 165. | S | No species asset. | `Rare2AP_MedianTurn_Stays3` and `MeleeShatter_StaysTurn2_AfterTaper` |
| 10 | Arrow details use the glossary word. Keep the arrow row. | Y is not required to tell Burn from Taxed. | M | `HudCardEffectArrowsView`, formatter labels | `ArrowDetail_SaysBurn_ForSignatureRugged` |
| 11 | Stage-costume cards use the proposed lines in (g). Do not delete ids. | Twelve words get closer without a payload edit. | S | Description column only. Manifest does not hash Description. | `CardText_NamesTheArrow_NotASecondKeyword` |
| 12 | Pricer pass, no pool edits: `risk_marker`, `mev_extract`, `fork_spray`, `split_volley`, `chain_arc`, `proof_shield`. | The double tax, the regen cut, the new spreads, and the held seal get a band check. | M | Those CSV rows, after item 1. | Band assertion per row, not a hand-picked AP. |

Order: 1 before any flag flip. 2, 3, and 4 beside it. They do not touch learn pools. 5 and 6 after the flag is the mode the AI actually runs. 7 with the flip. 8 and 9 are explicit non-edits so a later HP pass does not land in the same patch. 10 and 11 are text and HUD. 12 after 1, because pricing Forkrook under the 0.65 cut prices the wrong move.

## (i) What works, what doesn't, what could be better

**Works.** The decided chart is implemented and matches the 57-cell table. Ids were not renumbered. Legacy is the default, so the old fight is still the fight, except Forkrook's pool. The clock split (end-step ticks versus hold-through-grant) is real. Discount can reach 0 and does not touch recharge. The preview pill can say the pin, the wall break, and "already Taxed." Bench recharge still ticks. Meme is still empty. Kindled still ticks before the other end-step statuses.

**Doesn't.** Shipping the spread pool under Legacy Splinter. The 0.65 multiplier now hits the moves the pool was built to use. Defueled still leaves owned stages behind, and Legacy is the mode players are in. Two status catalogs. Seven enum ids with no row. The utility AI will spend `risk_marker` on a foe Gas already Taxed when the alternative is a small spread. The compact HUD no longer shows the four text chips. That part is uncommitted.

**Could be better.** Focus as the only Splinter body, including Legacy, so the pool and the reaction agree. Exposed waiting until the next hit, if the same-hit ×1.2×1.15 is more burst than the "help, don't decide" line. Shard melee Shattered called out on its own, because the taper does not move it. One catalog. Arrow details that say the word.

## (j) Questions only Cronus can answer

| # | Question | Default if unanswered | What it blocks |
|---|---|---|---|
| Q1 | Should Legacy Splinter stop cutting moves that already spread, before any flag flip? | Yes. Item 1. | The flag flip, and any price on the new Forked moves. |
| Q2 | Is it acceptable that `rapid_strike` and `baseline_volley` are now in no pool? | Leave them out. Do not pull more. | Further pool edits. |
| Q3 | Should Exposed multiply the hit that applied it? | No. The ×1.2 on that hit is the advantage. The ×1.15 starts on the next hit. | A one-line order change. Shattered's chip stays on the triggering hit, because that was already true. |
| Q4 | Does `risk_marker` stay 1 AP now that it hits both foes? | Yes, until the pricer says otherwise. | Item 12. |
| Q5 | Rewrite `mev_extract` only when Signature becomes the default? | Yes. Same patch as the flip. | Item 7. |
| Q6 | Fix Defueled while Legacy is still the default? | Yes. | Item 4. |
| Q7 | Delete the 51-entry catalog? | Yes, after confirming nothing references it. This snapshot has no `.meta`, so the reference was not proven. | Item 2. |
| Q8 | Keep the uncommitted arrow row, with words on Y? | Yes. Put the glossary word on the detail line. Do not bring the text strip back. | Item 10. |
| Q9 | Ship the HP taper? | No. | Item 9. A yes reopens Cofi and the glass matchups from the HP round. |
| Q10 | Change Kindled or Leak because fights might get longer? | No. | Item 8. |

## Check

`python3 streamline_impl_audit_v1_check.py <snapshot>`

**101 PASS / 3 FAIL / 104 claims.**

The three failures:

- [C-STATUSDEF-COUNT] 61 assets, 68 enum ids. Missing Reinforced, DustStorm, BridgedOut, ForkedChain, CompressedData, MemeSurge, NodeRelay.
- [C-STATUSCSV-ENUM] The same seven names are absent from `Statuses.csv`.
- [C-CATALOG-STALE] `StatusDef/StatusCatalog.asset` has 51 guids. `StatusDef/Catalog/StatusCatalog.asset` has 61. The shorter set is a subset.

Sim numbers in (e), (f), and (f2) come from `streamline_impl_audit_v1_sim.py` (JSON beside it). Median body HP 124, melee 58/52, ranged 54/48, speed 57. Taper percent 33.3333, tapered HP 165. Rare 2 AP median power 46 (n=8). Heavy 4 AP median power 64 (n=8).
