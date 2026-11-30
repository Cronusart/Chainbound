# Rarity v2 projected meta

Proposals only. The source of truth is the 2026-10-28 02:15 snapshot plus the attached checkers and the 2v2 sims. Nothing in the repo checkout was edited. Every bracketed id is a claim the check script re-verifies against that snapshot. Numbers below are copied from those claims.

## Key findings

The combat data for the rarity v2 plan is already in the snapshot, and most of the code is too. The master still says the work is not implemented. A post-plan overlay of move fields changes nothing, because the CSV already matches the targets. What is left is three engine mismatches the probes do not execute, a Mythic median that now sits above Epic because Viral Surge is a real hit, and a 2v2 tempo shift that rewards the starters' 3 AP heavies and punishes Kreechank for losing Chaos Strike.

**[ID-03]** The master still says nothing is implemented.
**[ID-01]** rarity_power_v2_check.py says the live CSV is already the V2 trim set.
**[ID-02]** git status marks Moves.csv modified. The archive does not keep the 22:32 mtime.
**[C-DATA-01]** Priced and status data targets that differ from the snapshot: none. Overlay changes 0 move fields.
**[ID-04]** 11 of 11 plan files are marked modified in git status.
**[ID-05]** The manifest is not in the archive and is not listed as modified, so C17 is not visible.
**[ID-06]** git status marks the nested _shared copy modified, but that directory is not in this archive.

The archive does not preserve a 22:32 timestamp on Moves.csv. The bytes match the data rows of C03, C04, C05, C07, C08a, C08b, C12, and the CSV halves of C18 through C22. C01, C02, C06, C09, C10, C11, C13, C14's odds doc, C19's deleted extra write, C20, C21's hook, C23, and C24's text and thread-lock test are in the tree as well. C16 is Cronus's devnet step and was not re-checked on chain. C17, the manifest re-export, is the step that is not visible.

## What to change before anyone treats the landing as done

These are **PROPOSAL** amendments. The plan stays. The order is by what will be wrong in a real fight or a red test suite.

1. **PROPOSAL.** Make Bug Payoff's condition true for Defense Corrupt, or stop saying they pair. Defense Corrupt is a Def stage. The debuff counter only sees statuses. Kreechank's own kit never turns the x1.5 on. Impact high, effort S. Files: `Moves.csv` row `defense_corrupt` or `MoveResolveProfile.CountStatuses`. Test: two Def stages and zero debuff statuses do not satisfy `DebuffCountAtLeast` today; after the change, Defense Corrupt plus one debuff status does.
**[GAP-05]** DebuffCountAtLeast counts statuses whose definition isDebuff is true. It does not count negative stages.
**[GAP-06]** defense_corrupt is a Def -2 stage and applies no status. bug_payoff's x1.5 therefore does not fire off Kreechank's own kit.

2. **PROPOSAL.** Make HODLed's persistent peak +2, and update the old test. Yield Spike applies the status for 2 end steps. The expiring step applies the stage and then reverts it, so the buff that survives is +1. The catalog duration is still 3, which would persist at +2. `CombatDecisionRoundTests` still expects the deleted extra write. Impact high, effort S. Default: put `HODLed:3` on Yield Spike so two end steps stick, and replace the old assertion with `YieldSpike_HODLedPeaksAtPlus2_AndReverts`.
**[GAP-01]** yield_spike applies HODLed for 2 end steps. With apply-then-revert on the expiring step, the stage after each end step is [1, 0]. The persistent peak is +1, not +2.
**[GAP-02]** HODLed catalog duration is 3 and StageEffects is MeleeDef:1:false. A duration-3 apply would persist at +2, then the third step reverts.
**[GAP-03]** CombatDecisionRoundTests still expects the first HODLed end step to reach Def +2, and that test file is not in git status.
**[GAP-18]** The plan's named tests YieldSpike_HODLedPeaksAtPlus2_AndReverts and BurnedTokens_HealsKindledTickOnly are not in the Tests folder.

3. **PROPOSAL.** Burned Tokens should be one owned Atk -1 for the life of the status, and it should be a debuff. The CSV uses the repeating-stage flag and `IsDebuff` false, so the drop stacks and then vanishes, and neither Cleanse nor Bug Payoff sees it. Impact high, effort S. File: `Statuses.csv` BurnedTokens, then re-import `StatusDef_BurnedTokens.asset`. Test: `BurnedTokens_HealsKindledTickOnly` plus an assertion that Atk is -1 after the first end step and still -1 after the second, and that the status's `isDebuff` is true.
**[GAP-04]** BurnedTokens IsDebuff is false and StageEffects is MeleeAtk:-1:false. The false flag is apply-once false, so the Atk drop repeats every end step and then reverts. Cleanse and DebuffCountAtLeast both ignore it.
**[GAP-19]** None of YieldSpike_HODLedPeaksAtPlus2_AndReverts, BurnedTokens_HealsKindledTickOnly, or Shattered_DefenseDropEndsAfterTwoTurns is present.

4. **PROPOSAL.** Do not buff Legendaries in this landing. Do decide whether Viral Surge is allowed to pull the Mythic median above Epic. The low tiers are ordered. Legendary value per AP is still under Epic, while Legendary is several times rarer on the new odds. Viral Surge is the new high Mythic hit. Leaving it matches the approved 54 power. Trimming it is the only way to put the Mythic median back under Epic without raising Legendaries, which this plan refused. Impact medium, effort S if the power changes, none if you keep 54.
**[FIT-02]** Legendary median value per AP 25.62 is below Epic 27.17.
**[FIT-03]** Mythic median value per AP 29.87 is above Epic 27.17. Sample size is 5.
**[FIT-07]** Roll odds [64, 25, 9, 1.7, 0.28, 0.02] make each tier C->U 2.56x rarer, U->R 2.78x rarer, R->E 5.29x rarer, E->L 6.07x rarer, L->M 14.00x rarer. Value per AP steps the other way are 1.11x, 1.18x, 1.23x, 0.94x, 1.17x.
**[FIT-18]** Mythic typed hits before the empty cards were built: jackpot_shot 31.0, chaos_strike 29.9, glitch_barrage 19.1, all_in 14.9. After: viral_surge 35.0, jackpot_shot 31.0, chaos_strike 29.9, glitch_barrage 18.8, all_in 15.2.
**[FIT-15]** viral_surge value per AP is 34.95 at 3 AP. all_in is 15.21 because the ally wipe is priced as team AP 6.

5. **PROPOSAL.** Re-baseline the checks that still describe empty or retired cards before anyone treats C15 as green. Impact high for the suite, effort S. `AuditReconciliationV1Tests` loads the move asset and expects the retired sentence. `no_effect_moves_check.py` and `rarity_fit_check.py` still do too. The master both demands that script stay green and says not to edit it.
**[GAP-08]** AuditReconciliationV1Tests expects status_resistance description 'Retired. No effect.' The asset and CSV now say 'At the end of each turn the user may cleanse one status effect.'.
**[GAP-09]** no_effect_moves_check.py still requires the status_resistance description to start with Retired. C15 lists that script as a green gate.
**[GAP-10]** rarity_fit_check.py RETIRED_IDS still contains status_resistance.
**[GAP-16]** The master tells C15 to run no_effect_moves_check.py as part of all-green, and also says to rerun it and not edit it, even though its assertions describe the empty cards.

## Overlay

Applying every C-task target onto the snapshot changes no priced move field. The pools named in the plan are already the post-plan pools. Ambiguities that remain are in behavior and in tests, not in two tasks writing different powers.

**[C-DATA-01]** Priced and status data targets that differ from the snapshot: none. Overlay changes 0 move fields.
**[C-POOL-01]** Kitsauto pool is multi_thread_shot|script_loop|refined_striker exclusive fox_feint|blade_flurry.
**[C-POOL-02]** Kreechank flagship bug_payoff, initial baseline_striker, learnable bug_payoff|error_correction|defense_corrupt|bug_fix|baseline_striker.
**[C-POOL-03]** Balloom flagship gas_cloud, learnable gas_cloud|volatile_shot|gas_bump|slipstream|baseline_slam.
**[C-POOL-04]** Hopoch learnable yield_spike|patience_passive|stake_strike|status_resistance|baseline_striker.
**[C-POOL-05]** Minefolk learnable deep_reap|extraction_hit|baseline_shot|pickaxe_flurry|exploit_window.
**[C-POOL-06]** all_in is in no species pool.
**[C-POOL-07]** viral_surge, wildcard_swap and all_in are in no pool.

Code that the plan's probes look for is present, except the manifest and the nested Supabase copy, which this archive does not contain.

**[C-CODE-01]** Asset-count asserts Epic Assert.AreEqual(30, assetCounts[(int)RarityTier.Epic]); and Mythic Assert.AreEqual(11, assetCounts[(int)RarityTier.Mythic]);.
**[C-CODE-02]** Legacy starter seed methods and the cryo_ray literal are gone from the importer.
**[C-CODE-03]** move_ap.ts has both starters at 3.
**[C-CODE-04]** stamp_rules.generated.ts has all_in at power 100.
**[C-CODE-05]** ProgressionConfig_Default moveLearnRarityWeights is [1000.0, 625.0, 375.0, 163.0, 66.1, 17.7].
**[C-CODE-06]** VendingConfigSO defaults are the new odds.
**[C-CODE-07]** VendingConfig_Default.asset odds are [64.0, 25.0, 9.0, 1.7, 0.28, 0.02].
**[C-CODE-08]** ownership_spine.ts cut-offs are [6400, 8900, 9800, 9970, 9998].
**[C-CODE-09]** known_pool.generated.ts emits KNOWN_POOL_HASH.
**[C-CODE-10]** The exporter derives the Known pool from obtainable moves that are in no species list.
**[C-CODE-11]** The HODLed extra Def write is gone and BurnedTokens is referenced in StatusProcessor.
**[C-CODE-12]** Shattered applies an owned Def stage instead of a permanent SetStage.
**[C-CODE-13]** status_resistance passive cleanses longest-remaining first. Other cleanses still walk newest-first.
**[C-CODE-14]** ApCostLadderTests has NoLearnPoolContainsThreadLock.
**[C-CODE-15]** FormatOdds prints two decimals.
**[C-CODE-16]** This archive has no backend directory, so the manifest re-export cannot be read.
**[C-CANDY-01]** CSV candy-only count is 135. Plan target is 135.
**[C-CANDY-02]** Candy-only by tier: C 34, U 27, R 30, E 23, L 10, M 11.
**[C-CANDY-03]** Candy list includes the moves that left pools and excludes the moves that joined pools.
**[C-CANDY-04]** known_pool.generated.ts has 135 ids; CSV derivation has 135; symmetric difference [].

C02's 'delete or guard with a dialog' choice is already resolved by deletion. C13's longest-remaining cleanse is in `UtilityEffectExecutor` for the status_resistance passive only. The plan text also says to slot that passive before Patience. The Hopoch row lists Patience first. Battle slot order is the loadout, not the CSV order, so this is a sentence conflict, not a second pool.
**[GAP-12]** C13 says keep status_resistance before patience_passive. The Hopoch CSV lists patience_passive first. Loadout order is what the battle uses; the two plan sentences disagree.
**[GAP-11]** rarity_v2_impl_check.py simulates a longest-remaining cleanse. It never reads UtilityEffectExecutor or StatusProcessor for that call.
**[GAP-17]** ImportSpeciesPoolsFromCSV reads SpeciesMovePools.csv. The legacy Spec 06 button is gone.

Card text on five rows still describes the pre-trim rider. The field probes never read `Description`.
**[GAP-07]** Stale card text the field probes do not read: pickaxe_flurry row 136 still says 'each can raise Atk'; zipped_strikes row 155 still says '25%'; scorch_shot row 99 still says '25%'; phantom_hack row 96 still says 'Def and Speed'; viral_surge row 188 still says 'one target'.

Phantom Hack's NoBuffs gate still blocks the rider, not the hit. The Speed drop is gone. The card still mentions Speed.
**[GAP-13]** phantom_hack still gates its rider on NoBuffs and no longer lowers Speed. Damage is applied before ShouldApplyMoveEffectsAtResolve, so the gate does not block the 52-power hit.

## Rarity fit

Value per AP is `power_core.price` on typed damaging moves, boss moves excluded. The pre-plan column puts the checker's PRE rows back onto the snapshot so the trim, the AP cuts, All-In's power, the five built moves, and the status riders can be compared. Tempo-adjusted eff multiplies by the same 0.90 at 3 AP and 0.80 at 5 AP the core uses.

**[FIT-00]** The pre-plan rows are the PRE_D2 / PRE_D4 / PRE_D6 tables in rarity_power_v2_check.py.
**[FIT-REF]** power_core reference 2-AP hit is 42.18.
**[FIT-17]** Pre-plan typed value per AP medians: C 17.84, U 18.32, R 23.82, E 27.51, L 23.82, M 24.47.
**[FIT-01]** Snapshot typed value per AP medians: C 16.79 (n=14), U 18.66 (n=8), R 22.09 (n=13), E 27.17 (n=8), L 25.62 (n=9), M 29.87 (n=5).
**[FIT-16]** Value per AP IQR by tier: C 16.4-17.3, U 16.8-19.8, R 20.3-22.5, E 25.7-27.8, L 20.8-26.3, M 17.0-33.0.
**[FIT-04]** Tempo-adjusted eff medians: C 16.51, U 17.55, R 22.09, E 27.17, L 23.08, M 29.87.
**[FIT-05]** Pre-plan Legendary value per AP median 23.82 rises to 25.62 after hammer_sync and cryo_ray go to 3 AP.
**[FIT-06]** Pre-plan Rare median 23.82 falls to 22.09 after the trims.

Low tiers are in order, and no Common, Uncommon, or Rare hit at 2 or more AP reaches the next tier's median. That part of the plan landed. Legendary did not catch Epic. Mythic's median crossed above Epic only after Viral Surge became a hit. Before that, the Mythic median was the lower one.

**[FIT-09]** Common, Uncommon and Rare 2+ AP hits at or above the next median: none.
**[FIT-02]** Legendary median value per AP 25.62 is below Epic 27.17.
**[FIT-03]** Mythic median value per AP 29.87 is above Epic 27.17. Sample size is 5.
**[FIT-18]** Mythic typed hits before the empty cards were built: jackpot_shot 31.0, chaos_strike 29.9, glitch_barrage 19.1, all_in 14.9. After: viral_surge 35.0, jackpot_shot 31.0, chaos_strike 29.9, glitch_barrage 18.8, all_in 15.2.
**[FIT-08]** Typed 2+ AP hits at or above the next tier median: rallying_slam 26.98 >= Legendary 25.62, phantom_hack 28.83 >= Legendary 25.62, flame_charge 27.36 >= Legendary 25.62, momentum_drill 27.80 >= Legendary 25.62, interest_strike 27.82 >= Legendary 25.62, bug_payoff 26.80 >= Legendary 25.62
**[FIT-10]** Epic or Legendary hits still at or above the next median: rallying_slam 26.98 >= Legendary 25.62, phantom_hack 28.83 >= Legendary 25.62, flame_charge 27.36 >= Legendary 25.62, momentum_drill 27.80 >= Legendary 25.62, interest_strike 27.82 >= Legendary 25.62, bug_payoff 26.80 >= Legendary 25.62.
**[FIT-11]** Outliers more than 15% from their tier median: Common low cipher_burst 13.2/3AP high  | Uncommon low volatile_shot 11.2/4AP high  | Rare low coordinated_shot 18.4/3AP, ap_siphon 18.5/3AP high  | Epic low bulwark_blow 14.5/3AP high  | Legendary low yield_spike 15.6/2AP, combustive_shift 20.5/2AP, finish_burn 21.1/3AP high  | Mythic low all_in 15.2/6AP, glitch_barrage 18.8/3AP high viral_surge 35.0/3AP.

The new roll odds get much steeper from Rare upward. Value per AP does not. A Rare typeless hit still prices under a typed Common, which matches the design rule. Cryo Ray at 3 AP is no longer under a Rare, and neither is Hammer Sync.

**[FIT-07]** Roll odds [64, 25, 9, 1.7, 0.28, 0.02] make each tier C->U 2.56x rarer, U->R 2.78x rarer, R->E 5.29x rarer, E->L 6.07x rarer, L->M 14.00x rarer. Value per AP steps the other way are 1.11x, 1.18x, 1.23x, 0.94x, 1.17x.
**[FIT-12]** Typeless Rare median value per AP 12.47 (n=2) is below typed Common 16.79.
**[FIT-13]** cryo_ray tempo-adjusted eff is 23.44. Rares above it: none.
**[FIT-14]** hammer_sync tempo-adjusted eff is 24.13. No Rare is above it.
**[FIT-15]** viral_surge value per AP is 34.95 at 3 AP. all_in is 15.21 because the ally wipe is priced as team AP 6.

Bug Payoff's 26.80 value per AP includes the core's 25% uptime on two debuffs. Kreechank does not supply those debuffs, so that number is the candy-board price, not the signature's in-kit price.

## 2v2 tempo

The artifact sim is `projected_meta_2v2_sim.py`. It is not the round-19 tempo sim. That older file still gives Ember Wall three full absorbs and treats every chemistry cell as advantage. This one uses a forward cell as advantage and a reverse cell as a resist, a 50% one-hit melee wall, priority hits that do not consume the wall, one action per Chainling per turn, and STAB off. Typeless moves take the attacker's primary type for chemistry, because that is what the calculator does. There is no bench. Each team is two copies of one species. The AI banks one regen for a heavier hit. Forty trials share one seed for the before and after runs, so the delta is the data, not the luck.

**[SIM-10]** round19 tempo_2v2_sim.py still models Ember Wall as 3 full absorbs. The artifact sim uses the decided 50% one-hit melee wall.
**[GAP-14]** stabMultiplier is 1.2 and enableStab is 0, so the projected fights have no STAB.
**[GAP-15]** ResolveAttackType turns a typeless move into the attacker's primary type, so chemistry still applies. The design rule says typeless is excluded.

Before is the PRE row reconstruction and the pool membership the plan's swaps reverse. After is the snapshot. The overlay itself would be a tie.

**[SIM-01]** Post-plan species win rates (40 trials, seed 20261028, two copies versus two copies): hopoch 88.8%, crackett 82.4%, gilarime 80.0%, kitsauto 77.8%, minefolk 73.8%, validape 73.5%, blockwyrm 72.5%, marrowhead 71.3%, keyper 55.0%, forkrook 46.9%, kreechank 46.2%, cinislug 34.9%, kodiax 32.7%, humpacked 22.5%, rattlestake 19.7%, deghoul 10.9%, balloom 6.6%, cofi_lootwak 4.4%.
**[SIM-02]** Biggest win-rate movers, pre-plan reconstruction to snapshot: validape +10.6 pts (62.9% to 73.5%), gilarime +8.8 pts (71.2% to 80.0%), cofi_lootwak +2.1 pts (2.4% to 4.4%), hopoch +1.8 pts (87.1% to 88.8%), forkrook -4.9 pts (51.8% to 46.9%), humpacked -6.5 pts (29.0% to 22.5%), kreechank -10.0 pts (56.2% to 46.2%).
**[SIM-SP-validape]** validape win rate 62.9% before the plan data and 73.5% on the snapshot.
**[SIM-SP-gilarime]** gilarime win rate 71.2% before the plan data and 80.0% on the snapshot.
**[SIM-SP-kitsauto]** kitsauto win rate 76.5% before the plan data and 77.8% on the snapshot.
**[SIM-SP-kreechank]** kreechank win rate 56.2% before the plan data and 46.2% on the snapshot.
**[SIM-SP-balloom]** balloom win rate 7.4% before the plan data and 6.6% on the snapshot.

The starters' slight edge shows up as field win rate, not as a new lock. Validape and Gilarime rise. Forkrook, whose heavy stays at 4 AP, falls. That is the tempo case the plan described: a 3 AP heavy comes back a turn sooner than a 4 AP heavy, and the fast 2 AP lines have less time alone.
**[SIM-09]** Forkrook, whose signature fork_split stays at 4 AP, wins 46.9% of its snapshot games. Validape at 3 AP wins 73.5%.

Kitsauto was already winning on this metric before the swap, because it acts every turn. The refined_striker swap moves its field rate by about a point. The head-to-head triangle is lopsided and, in this sim, non-transitive. Forty trials on one pairing is a noisy cell. The field rates above are the stabler read. This sim does not reproduce the plan's race index, which measured time to knock out neutral dummies. Both can be true: Kitsauto kills fast, and it still lacks a Legendary 80-power signature.
**[SIM-03]** Starter triangle on the snapshot: Validape vs Gilarime 97.5%, Validape vs Kitsauto 7.5%, Gilarime vs Kitsauto 100.0%.
**[SIM-04]** Same triangle before the plan data: Validape vs Gilarime 97.5%, Validape vs Kitsauto 0.0%, Gilarime vs Kitsauto 90.0%.

Kreechank drops because Chaos Strike leaves and Bug Payoff's rider does not turn on. Balloom stays near the bottom. Gas Cloud and the old Fuel Surge are both non-damaging signatures, and the damage kit did not change. All-In at 100 power with the ally wipe is a bad 2v2 action. It stays out of every pool, which is the right call until a Meme body exists.
**[SIM-08]** A Validape pair that replaces hammer_sync with all_in wins 0.0% against a normal Validape pair and 2.5% against Gilarime (80 trials). all_in stays out of every pool.
**[C-POOL-06]** all_in is in no species pool.

First KOs come early because both attackers focus the same target. Match length is the better clock. Hopoch and Crackett are the long dominant lines. Hopoch was already there before status_resistance replaced stake_heal. Patience's Def ramp is the body, not the new passive. No true lock showed up. Wall recasts were not counted.
**[SIM-05]** Median turn of the first KO, post-plan, by species: crackett 1, hopoch 1, keyper 1, kitsauto 1, kreechank 1, marrowhead 1, minefolk 1, balloom 2, cinislug 2, deghoul 2, forkrook 2, gilarime 2, humpacked 2, kodiax 2, rattlestake 2, validape 2, blockwyrm 3, cofi_lootwak 4.
**[SIM-11]** Median turn the match ends, post-plan, by species: crackett 2, deghoul 2, forkrook 2, kreechank 2, marrowhead 2, minefolk 2, balloom 3, cinislug 3, gilarime 3, hopoch 3, keyper 3, kitsauto 3, kodiax 3, validape 3, humpacked 4, rattlestake 4, blockwyrm 5, cofi_lootwak 8.
**[SIM-06]** Species at or above 62% win rate on the snapshot: blockwyrm 72.5%, crackett 82.4%, gilarime 80.0%, hopoch 88.8%, kitsauto 77.8%, marrowhead 71.3%, minefolk 73.8%, validape 73.5%.
**[SIM-07]** True-lock flags (three denied actions in a row after a drain, not a wall recast) across the post-plan robin: 0.

## Learn weights

The soft curve is in the config, the resolver, and the validator. Mythic is the smallest multiplier. Inside every real pool, a higher tier has the smaller effective weight at both star bands. The five pools the plan touches still pass the learn-pool rule: five moves for a wild body, signature strictly on top, at most one move one step above the body, a Common damaging move, initial move kept. Starters only have to keep a unique top signature. Ghost is absent and Cofi is exempt. No pool holds a Mythic, so the Mythic signature weight has nothing to attach to. All-In, Viral Surge, and Wildcard Swap stay candy-only until a Meme body exists.

**[LEARN-04]** Soft curve [1000, 625, 375, 163, 66.1, 17.7] is strictly decreasing, so a higher tier always has the smaller multiplier.
**[LEARN-03]** Mythic signature weight is 142 before five stars and 425 at five stars. Legendary signature weight is 529. Epic signature weight is 1304.
**[LEARN-02]** Higher tiers never out-weigh a lower tier inside a pool. Violations: none.
**[LEARN-01]** Pool-rule failures: none. Every non-exempt pool passes the learn-pool plan.
**[LEARN-05]** The five pools the plan edits are inside the hard constraint.
**[LEARN-06]** No pool contains a Mythic move, so the Mythic learn weight applies to no live signature.
**[C-POOL-07]** viral_surge, wildcard_swap and all_in are in no pool.
**[C-CODE-05]** ProgressionConfig_Default moveLearnRarityWeights is [1000.0, 625.0, 375.0, 163.0, 66.1, 17.7].

## Gaps the plan's probes miss

Short list. The plan is otherwise the right landing.

| Gap | Where | Probe that stays green | Suggested test |
|---|---|---|---|
| HODLed persists at +1 | `Moves.csv` yield_spike; `StatusProcessor` tick then revert | T15 checks the status string and that `currentDef < 3` is gone | `YieldSpike_HODLedPeaksAtPlus2_AndReverts`: after two end steps the Def stage that is still applied equals the intended peak, and the expiring step does not leave it |
| Old HODLed test | `CombatDecisionRoundTests` first end step expects Def +2 | Not in the impl check | That test fails on the current processor |
| Burned Tokens repeats and is not a debuff | `Statuses.csv` BurnedTokens `MeleeAtk:-1:false`, IsDebuff false | T17 checks the heal hook and that the stage string contains MeleeAtk | Atk is -1 for the whole duration, `isDebuff` is true, a Rugged tick heals 0 |
| Debuff count ignores stages | `MoveResolveProfile.CountStatuses` | None. The plan said to confirm this | Defense Corrupt alone does not raise Bug Payoff's multiplier |
| status_resistance test is stale | `AuditReconciliationV1Tests` description equality | T07 only checks the move is non-empty and pooled | Description is the cleanse sentence, and a longest-remaining cleanse removes the longer debuff |
| C13 has no source probe | `UtilityEffectExecutor` calls `CleanseLongestRemaining` only for this passive | The impl check simulates the policy. It does not read the call | A passive-origin cleanse picks the longer debuff; an active Cleanse still walks from the end |
| Empty-card checks | `no_effect_moves_check.py`, `rarity_fit_check.py` RETIRED_IDS | C15 says run them green | Re-baseline both, or drop them from the green list |
| Named C19–C23 tests are absent | `Assets/Scripts/Combat/Tests/` | T15–T19 are string probes | Add the three tests the plan already named |
| Stale descriptions | five `Moves.csv` rows | T03 compares power and stage fields | A description audit fails while a row mentions a rider the fields removed |
| Manifest | not in this archive, not in git status as modified | T12 would be pending here | After C17, all_in is rarity 5, power 100, and both starters are AP 3 |

**[GAP-01]** yield_spike applies HODLed for 2 end steps. With apply-then-revert on the expiring step, the stage after each end step is [1, 0]. The persistent peak is +1, not +2.
**[GAP-03]** CombatDecisionRoundTests still expects the first HODLed end step to reach Def +2, and that test file is not in git status.
**[GAP-04]** BurnedTokens IsDebuff is false and StageEffects is MeleeAtk:-1:false. The false flag is apply-once false, so the Atk drop repeats every end step and then reverts. Cleanse and DebuffCountAtLeast both ignore it.
**[GAP-05]** DebuffCountAtLeast counts statuses whose definition isDebuff is true. It does not count negative stages.
**[GAP-08]** AuditReconciliationV1Tests expects status_resistance description 'Retired. No effect.' The asset and CSV now say 'At the end of each turn the user may cleanse one status effect.'.
**[GAP-09]** no_effect_moves_check.py still requires the status_resistance description to start with Retired. C15 lists that script as a green gate.
**[GAP-10]** rarity_fit_check.py RETIRED_IDS still contains status_resistance.
**[GAP-11]** rarity_v2_impl_check.py simulates a longest-remaining cleanse. It never reads UtilityEffectExecutor or StatusProcessor for that call.
**[GAP-18]** The plan's named tests YieldSpike_HODLedPeaksAtPlus2_AndReverts and BurnedTokens_HealsKindledTickOnly are not in the Tests folder.
**[GAP-19]** None of YieldSpike_HODLedPeaksAtPlus2_AndReverts, BurnedTokens_HealsKindledTickOnly, or Shattered_DefenseDropEndsAfterTwoTurns is present.
**[GAP-07]** Stale card text the field probes do not read: pickaxe_flurry row 136 still says 'each can raise Atk'; zipped_strikes row 155 still says '25%'; scorch_shot row 99 still says '25%'; phantom_hack row 96 still says 'Def and Speed'; viral_surge row 188 still says 'one target'.
**[ID-05]** The manifest is not in the archive and is not listed as modified, so C17 is not visible.
**[C-CODE-16]** This archive has no backend directory, so the manifest re-export cannot be read.

## Ranked backlog

| # | PROPOSAL | Impact | Effort | Files | Test |
|---|---|---|---|---|---|
| 1 | Count a negative stage as a debuff, or give Defense Corrupt a real debuff status, and rewrite the Kreechank sentence to match | High. The signature rider is dead in-kit | S | `MoveResolveProfile.cs` or `Moves.csv` defense_corrupt; master RV2-D8 | Bug Payoff stays at x1 with only Defense Corrupt applied |
| 2 | Yield Spike applies HODLed for long enough that +2 Def survives an end step; fix `CombatDecisionRoundTests` | High. The approved peak does not survive | S | `Moves.csv` yield_spike; `CombatDecisionRoundTests.cs` | `YieldSpike_HODLedPeaksAtPlus2_AndReverts` |
| 3 | Burned Tokens: apply-once Atk -1, IsDebuff true | High. The status does not match the decision | S | `Statuses.csv` BurnedTokens; re-import the asset | Atk -1 holds for the duration and is gone when it expires; Kindled heals, Rugged does not |
| 4 | Re-baseline empty-card and retired-card checks; add the missing named tests | High for CI, no player-facing change | S | `AuditReconciliationV1Tests.cs`, `no_effect_moves_check.py`, `rarity_fit_check.py` | Those three go green on the current CSV |
| 5 | Refresh the five stale descriptions | Low power, high trust | S | `Moves.csv` rows 96, 99, 136, 155, 188 | Description no longer names a rider the fields removed |
| 6 | Leave Viral Surge at 54 unless you want the Mythic median back under Epic | Medium. It is the median flip | S if trimmed | `Moves.csv` viral_surge | Median of the five Mythic hits versus the Epic median, from `power_core` |
| 7 | Export the manifest last, as C17 already says | Required to ship | S | `gameplay-manifest.json` | all_in rarity 5 power 100; hammer_sync and cryo_ray apCost 3 |
| 8 | Confirm the nested `Supabase/supabase/functions/_shared` copy matches the one in the archive | Required if that tree still exists | S | both `_shared` copies | move_ap, spine cut-offs, and vending odds match |
| 9 | Do not retune Hopoch or Patience in this landing | The dominant line is pre-existing | — | none | Field win rate stays in the same band after a Patience change, measured later |
| 10 | Keep fork_split and shard_scatter at 4 AP | Already decided. The sim shows the cost | — | none | Forkrook's field rate stays below the 3 AP starters |

## What works, what does not, what could be better

What works. The low-tier trims clear the Common-to-Rare ladder. Cryo Ray and Hammer Sync at 3 AP sit above every Rare on the tempo-adjusted price, and their field win rates move up. The soft learn curve keeps every higher tier harder to learn. The five empty moves are real cards in legal pools, except the two Meme cards, which correctly have no pool. Candy-only is 135 and the generated Known pool matches the CSV rule. All-In at 100 with the ally wipe is a bad doubles button and is not in a pool. No true lock appeared. Shattered's permanent Def write is gone. The vending odds and the spine cut-offs match the approved curve.

What does not. The master says nothing is implemented, and the working tree already contains the data. Legendary value per AP is still under Epic while the odds say Legendary is far rarer. Mythic's median is above Epic because Viral Surge joined a five-move set. Bug Payoff does not pair with Defense Corrupt. HODLed from Yield Spike does not stick at +2. Burned Tokens is a repeating stage and not a debuff. Three EditMode or python checks will fail on the current text. The manifest re-export is not visible.

What could be better. Price Bug Payoff and Script Loop without the debuff uptime when you judge them inside their own kits. Script Loop's x1.15 has the same stage-blind counter, and Kitsauto no longer has a move that applies a debuff status either. Say so on the card or accept that both riders are for a partner to set up. Patience's Def ramp makes Hopoch the format's sturdy outlier; that is a later round. STAB is off, which matches an undecided rule, but the 1.2 multiplier is sitting in the config for the day someone flips the flag.

**[GAP-14]** stabMultiplier is 1.2 and enableStab is 0, so the projected fights have no STAB.
**[GAP-06]** defense_corrupt is a Def -2 stage and applies no status. bug_payoff's x1.5 therefore does not fire off Kreechank's own kit.
**[SIM-07]** True-lock flags (three denied actions in a row after a drain, not a wall recast) across the post-plan robin: 0.
**[SIM-06]** Species at or above 62% win rate on the snapshot: blockwyrm 72.5%, crackett 82.4%, gilarime 80.0%, hopoch 88.8%, kitsauto 77.8%, marrowhead 71.3%, minefolk 73.8%, validape 73.5%.

## Questions only Cronus can answer

1. Should HODLed from Yield Spike persist at Def +2, or is a surviving +1 acceptable? Suggested default: duration 3 on the move, so two end steps stick at +2 and the third step reverts. Blocks the C19 test and the old `CombatDecisionRoundTests` assertion.
2. Should `DebuffCountAtLeast` count negative stages? Suggested default: no, keep the code, and amend the Kreechank sentence so Bug Payoff is not described as pairing with Defense Corrupt. The other default, if the pair must work, is to count one negative stage as one debuff. Blocks whether the signature does anything in Kreechank's kit.
3. Is Burned Tokens one Atk -1 for the whole status, and is that status a debuff? Suggested default: yes to both. Blocks the C21 assertion meaning, Cleanse, and Bug Payoff.
4. May Viral Surge leave the Mythic median above Epic? Suggested default: yes, keep power 54. The decision already priced it there. Blocks any further Mythic trim in this landing.
5. Leave STAB off? Suggested default: yes, `enableStab` stays 0 until you decide the rule. Blocks nothing in C01–C24.
6. Should a typeless move keep using the attacker's primary type for chemistry? Suggested default: leave the calculator. The design sentence says typeless is excluded. Blocks how Impact Knuckle is reviewed on Kitsauto, because today it chemistries as Bot.
7. Is Hopoch's win rate a problem for this landing? Suggested default: no. It was already the top body before the pool swap. Blocks a Patience change.
8. Is the nested Supabase `_shared` tree still a second source of truth? Suggested default: if the directory exists on your machine, it must match the copy this archive contains. This zip does not include it, and git status says it was modified. Blocks C04 and C09 for that copy.

## Check script

Run `python3 rarity_v2_projected_meta_check.py <snapshot> RARITY_V2_PROJECTED_META_V1.md`. The sim extension is `projected_meta_2v2_sim.py`. Both read the snapshot and write nothing inside it.

TALLY: 96 PASS / 0 FAIL / 96 claims. That line is what the script prints when this file is passed as the second argument, after the doc-link check.

