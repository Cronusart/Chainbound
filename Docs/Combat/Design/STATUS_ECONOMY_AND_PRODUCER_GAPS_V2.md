# STATUS_ECONOMY_AND_PRODUCER_GAPS_V2

Proposals only. No repo edit, no branch, no PR.

Source of truth: the 2026-10-27 ~10:00 CDT snapshot (`chainbound_combat_snapshot_20261027_1000`), plus the same-day rarity audit and the 2026-10-24 round-19 sims. Facts below are from that tree, not from GitHub and not from the 2026-10-18 status note. Every current-code claim is a PASS line in `status_economy_v2_check.py`. Re-run:

`python3 status_economy_v2_check.py <snapshot root>`

**Tally: 91 PASS / 0 FAIL / 91 claims.** Each id below is one of those lines. Numbers are the script's prints, not hand totals.

The value numbers are an analytical ledger inside that script (expected hit over 16 roll steps and the crit mixture, an AP spender ledger, an AP banker ledger, and truncated DoTs). A first embedded 2v2 fight was discarded: it wiped, mis-signed self AP, applied Firewall mitigation to melee, and reset HP on swap. It is not the source of any number here. Round-19's tempo sim was not re-used as the published model for the same reason. Real HP is reported beside the 4× scale. No check threshold was relaxed to hide the difference (VAL-10).

Ultra roll odds are 64 / 25 / 9 / 1.7 / 0.28 / 0.02% (RAR-05). The rarity-audit bands used as the yardstick are Common 13–18.25, Uncommon 18.25–22, Rare 22–25.50, Epic 25.50–28.25, Legendary 28.25–30.75, Mythic 30.75–35. The audit's reference 2 AP hit is 47.64 (RAR-01, 210 non-boss moves priced). This ledger's median-species power-52 hit is 50.23 (VAL-01). Those are different bodies. Do not mix them.

## (a) Headline

The status economy's live bugs are timing and empty bodies. The end-of-turn order v1 complained about is fixed. What is still wrong:

- A foe who spends the 2 AP they regen every turn loses **0 AP** to Drained and to MEV Extracted (VAL-02, VAL-03). Thread Lock is the denial that removes a future action, and it is not a lock: optimal recast locks turns **[2, 5]** in a 6-turn fight and denies exactly 2 AP (VAL-04, VAL-05).
- "Rest of this turn" statuses expire at the granting end step, before the next action queue. FiftyOne Percent Attacked is Speed only, and speed is not in the damage formula, so the live card changes neither damage nor turn order (VAL-07). Bot Swarm's Atk−1/Def−1 is real only if someone still acts after the apply: one exchange is 42.56 damage-eq, two exchanges are 85.11 (VAL-08).
- Kitsauto's Common `debuff_script` writes Atk−1 and Def−1 with no duration, and it is in a learn pool. Epic `bot_swarm` is ungranted and lasts one turn (INV-08, INV-10). The common permanent stage beats the epic status.
- Eighteen statuses have no producer (INV-07). BurnedTokens still does not heal (BODY-01). HODLed's immunity sentence is false (TIME-07). Immovable's swap-immunity sentence is false; its Def +2 is real and reverts (BODY-04, BODY-05).
- On real median HP (124), two bodies fall to two reference hits a turn in **2.47 turns**. A 3-tick DoT is partly cut off. At 4× HP the same fight lasts **9.87 turns** (VAL-10).
- Legendary/Mythic holes are mostly power and tempo. A status rider is the right lift for `hype_train` and `crash_routine` only. It is the wrong fix for the 4 AP heavies, `combustive_shift`, `glitch_barrage`, `bulwark_blow`, and `all_in`.

Highest-value **PROPOSAL**s, in order: (1) move `debuff_script` onto `BotSwarm:2` and set `bot_swarm` to duration 2, (2) set `majority_pressure` to duration 2 and retitle it Block, (3) add self Surging to `hype_train`, (4) add GlitchedMind to `crash_routine`, (5) add a 2-turn HODLed to `yield_spike` and delete HODLed's extra Def write. None of these edits a learn-pool membership (P-POOL, POOL-01).

### v1 (2026-10-18), rechecked

FIXED, do not rebuild: end-step passives before status ticks (TIME-01); bench tick is recharge only (TIME-03); Cleanse reverts owned stages (TIME-05); Jammed writes Accuracy −1 and the reference hit falls from 50.23 to 33.49 (FIX-01, VAL-09); `cipher_shot` applies CipherLocked (FIX-02); `purge_protocol` is `Cleanse:99` (FIX-03); `bug_fix` cleanses 1 and applies self Staggered (FIX-04); `system_reset` and `hype_burst` payloads (FIX-05); `all_in` is Mythic with `DrainAP:10` on all allies (FIX-06); HODLed's extra Def is owned (TIME-16); Corroded's repeating Def drop is owned (TIME-17); Shard Partition's Speed +1 reverts (TIME-18); Immovable's Def +2 lives on the status, and the move stage column is empty (BODY-05); MEV card text says drain (BODY-08); `voltage_rush` and `risk_marker` no longer apply Overleveraged (INV-09).

Still OPEN: stat-drop immunity absent (TIME-07); Defueled does not revert owned stages (TIME-06); Shattered's Def −1 is a raw SetStage and it lands before the triggering hit's damage (TIME-11, TIME-10); swap-out and KO do not revert status stages (TIME-08, TIME-09); move-column stages do not end (INV-10, INV-11); BurnedTokens has no heal body (BODY-01); Backlash is a token (BODY-06); Immovable has no forced-swap check (BODY-04); the orphan set in INV-07, now including Overleveraged; Thread Lock's recast gap (VAL-05); end-step drains on an empty bank (VAL-02, VAL-03); duration-1 queue miss (VAL-07, VAL-08); the Common-beats-Epic inversion (INV-08); Yield has no granted producer; GlitchedMind is a mis-act, not a skip (VAL-12).

Moot: rebuilding Jammed, cipher shot, purge, bug_fix, the end-step order, or an Overleveraged recoil. Self-damage stays shelved. Do not put Thread Lock on Kitsauto (POOL-02). Do not put Unsealed on `field_split` (P-FIELD). Do not build Relay. Do not add Meme chemistry (INV-04).

## (b) Inventory

`Statuses.csv` has 58 rows, `StatusId.cs` has 65 ids excluding None, and there are 58 assets (INV-01). CSV ids missing from the enum: none (INV-03). Chemistry matrix CSV and `TypeChemistryMatrix.asset` both have 57 filled cells (INV-06). Meme cells: 0 (INV-04). Unmapped cells: none (INV-05).

Enum-only, no CSV row and no asset (INV-02): BridgedOut, CompressedData, DustStorm, ForkedChain, MemeSurge, NodeRelay, Reinforced. Dead names. No proposal.

`ApplyStatus` rejects ChemistryOnly origins (P-CHEM-GUARD, StatusProcessor.cs:464). The one move path that may apply a chemistry status is the utility opcode `ApplyChemistryStatus` (P-CHEM-OPCODE, UtilityEffectExecutor.cs:132). Today that is `isolation_tool`: `ApplyChemistryStatus:Anchored:1:100%:SingleEnemy:isolation_tool`. **PROPOSAL:** do not add new chemistry riders, and do not put Slowed, Jammed, or Rugged on a move `StatusEffects` cell.

Cell counts, CSV order of the producer dump: Jammed 8, Anchored 6, Drained 5, Rugged 5, Pumped 4, Dusted 4, Shattered 4, Defueled 3, Corroded 3, Isolated 2, BacklashType 2, Splinter 2, Leaked 2, FOMO 2, Firewall 1, Slowed 1, Drip 1, Siphoned 1, CascadeFailure 1.

### Chemistry statuses

Origin is ChemistryOnly for every row. Payoff is the CSV effect summary unless a claim says the runtime differs. Cleanse of an owned stage reverts that stage (TIME-05). Defueled does not (TIME-06).

| Status | Class / dur | Cells | Payoff in this tree | Note |
| --- | --- | --- | --- | --- |
| Pumped | Duration 3 | 4 | +1 AP at end step | Same empty-bank limit as Yield if the fighter spends regen. Not measured as its own ledger row. |
| Drained | Duration 3 | 5 | −1 AP at end step | Removes 0 from a spender; delays a 4 AP heavy from turn 2 to turn 3 (VAL-02, VAL-06). |
| Rugged | Duration 3 | 5 | Escalating MaxHP DoT, cap 15 | Three ticks sum 45 HP at median 124, 186 at 4× (VAL-10). |
| Overclocked | Duration 3 | 0 | Legacy recoil, no longer authored | Orphan (INV-07). Do not rebuild. |
| Leaked | Duration 3 | 2 | 10% own MaxHP on action while any active ally is Leaked | 12 HP per action at median 124 (VAL-10). |
| Defueled | Instant 0 | 3 | Removes one harmful chemistry status from self | Does not revert owned stages (TIME-06). |
| Bridged | Consumed 3 | 0 | Legacy spread marker | Orphan. |
| Firewalled | Duration 2 | 0 | Legacy projectile immunity | Orphan. |
| Jammed | Duration 2 | 8 | Accuracy combat-stage −1, apply-once | FIXED vs v1. Reference hit 50.23 → 33.49 (FIX-01, VAL-09). |
| Halted | Duration 1 | 0 | Legacy guaranteed skip | Orphan. Do not rebuild a skip. |
| Crashed | Instant 0 | 0 | Legacy 50% current HP | Orphan. |
| FOMO | Duration 3 | 2 | Atk +1 and self DoT | Chemistry only. |
| Siphoned | Duration 3 | 1 | Heal 25% of damage dealt | Chemistry only. |
| Evasive | Duration 3 | 0 | Legacy evasion spike | Orphan. |
| Anchored | Consumed 3 | 6 | Next move must be single-target | Also `isolation_tool` (P-CHEM-OPCODE). Not in `IsNextActionStatus` (TIME-13). The force still runs (TIME-14, CombatResolver.cs:2103). |
| Amplified | Consumed 1 | 0 | Next move ×2, holds through the grant-turn tick | Engine-ready (DamageCalculator) and in `IsNextActionStatus` (TIME-13). No producer. Barred chemistry. Do not put it on a move. |
| Dusted | Duration 2 | 4 | Eva −3 and Spd −3 | Owned while the status lasts. Defueled will not give the stages back (TIME-06). |
| Narrowcast | Consumed 3 | 0 | Legacy Anchored duplicate | Orphan. |
| BacklashType | Duration 3 | 2 | Token. No contact damage | BODY-06. Leave it. |
| Corroded | Duration 2 | 3 | Def −1 at end step, repeating, owned | FIXED vs v1 (TIME-17). |
| LiquidityPump | Duration 3 | 0 | Legacy bulk heal | Orphan. |
| TypeCoating | Duration 3 | 0 | Mono-type override | Orphan. Barred. Do not build. |
| HypedTypeCoating | Duration 3 | 0 | Universal type override | Orphan. Barred. Do not build. |
| CascadeFailure | Counter | 1 | At 3 counters, 25% MaxHP; swap removes it | Swap does not call revert (TIME-08). This status has no stage. |
| Isolated | Duration 2 | 2 | Blocks ally support, AP transfer, heals, ally stage buffs | Chemistry only. |
| Firewall | Duration 2 | 1 | First projectile each turn takes 30% less | Chemistry only. Not re-audited as a wall. |
| Slowed | Duration 2 | 1 | Speed −2 | Frozen→Staked, plus `ApplySlowedForTurns` (StatusProcessor.cs:768 / :783) and modifier 6.6-a Tripwire, whose text says "Slow" and does not name the status id (MOD-03). |
| Shattered | Instant 0 | 4 | 8% current HP chip and Def −1 | Def drop is a raw `SetStage` before the triggering hit's damage (TIME-11, ChemistryResolver.cs:485). The stage has no status left to end with. |
| Drip | Duration 3 | 1 | Heal 6% MaxHP at end step | Chemistry only. |
| Splinter | Consumed 1 | 2 | Next damaging move spreads at 65% | In `IsNextActionStatus` (TIME-13). Chemistry only. Cannot be a move rider. |

### General statuses

| Status | Class / dur | Producer | Runtime | Gap |
| --- | --- | --- | --- | --- |
| Rekt | Duration 2 | None | Runtime read at CombatResolver.cs:1496 | Deprecated orphan. **PROPOSAL:** do not give it a producer. |
| Offline | Duration 2 | None | Runtime reads at StatusProcessor.cs:433 and CombatResolver.cs:7824 | Deprecated orphan. **PROPOSAL:** do not produce it. |
| GlitchedMind | Duration 2 | None | 50% chance to replace the action with a uniform legal action (CombatResolver.cs:1524, VAL-12) | Not a skip. A one-attack kit loses no damage. |
| FUD | Duration 2 | `verification_lock` Encrypted Epic, 1 AP, ungranted, `FUD:2:1.0:` | Broad stat pressure, duration 2 | Model eff/AP 73.8. That is the model's price, not this ledger's damage. Live duration is 2. |
| HODLed | Duration 3 | None | Asset is repeating Def +1. Engine adds another +1 while Def < 3, and that extra write is owned (TIME-16, StatusProcessor.cs:244). Peak is Def +4 over 3 end steps (VAL-13). `SetStage` does not read HODLed (TIME-07, ChainlingInstance.cs:328) | Card says immune to stat drops. The code does not. |
| FiftyOnePercentAttacked | Duration 1 | `majority_pressure` Mined Epic, 2 AP, ungranted, `FiftyOnePercentAttacked:1:1.0:` | Speed stage | Does nothing to damage or to the next queue (VAL-07). Type profile wants this on Block, not Mined. |
| MEVExtracted | Duration 2 | `mev_extract` Bot Rare, 2 AP, ungranted, `MEVExtracted:2:1.0:` | End-step −1 AP. Card and CSV say drain (BODY-08) | Enum comment still says steal (StatusId.cs:52). Removes 0 AP from a spender (VAL-03). Model eff 7.1, under the Rare band. |
| Overleveraged | Consumed 2 | None | 0 runtime reads. Constant only at CombatConstants.cs:95 (BODY-02, BODY-03) | v1 producers are gone (INV-09). Self-damage stays shelved. Leave it an orphan. |
| BotSwarm | Duration 1 | `bot_swarm` Bot Epic, 2 AP, ungranted, `BotSwarm:1:1.0:` | Atk −1 and Def −1 | One exchange 42.56 if someone still acts after the apply. Duration 1 misses the next queue (VAL-08). Model eff 47.6, same price the model gives the Common permanent stage. |
| ShardPartition | Duration 2 | `shard_partition` Shard Epic, 2 AP, Crackett flagship and learnable | Speed +1 apply-once, owned, reverts (TIME-18) | Model eff 6.0. The stage works. No change. |
| EncryptedSeal | Duration 1 | `proof_shield` Encrypted Uncommon, 2 AP, ungranted | Debuff immunity for the duration | Model eff 0.0. Ungranted. Candy-only is enough. |
| BurnedTokens | Duration 2 | `deflation_mark` Burned Rare, 1 AP, ungranted, `BurnedTokens:2:1.0:` | 0 runtime reads (BODY-01) | Card says enemy DoT heals the user. It does not. The move also writes Atk −1 with no duration (INV-11). Not in the Cinislug pool (POOL-03). |
| FrozenAssets | Duration 1 | `lock_assets` Frozen Rare, 1 AP, ungranted; `partition_shot` Shard Rare, power-band hit, 2 AP, Marrowhead initial and learnable | Queued to next turn start (TIME-15). Blocks voluntary swap (ResolveSwap, CombatResolver.cs:6954). Not an action lock | `lock_assets` model eff 0.0. `partition_shot` model eff 23.8 and is the granted producer. |
| GasSpike | Duration 2 | `fuel_surge` Gas Mythic, 0 AP, Balloom flagship and learnable, `GasSpike:2:1.0:Self` | Atk +2 / Def −2 for 2 turns, owned | Model eff is None because the move costs 0 AP. No change. |
| ThreadLock | Duration 1 | `thread_lock` Bot Legendary, 2 AP, ungranted | Blocks `Gain`, including regen (BODY-07, CombatApService.cs:65). On natural expiry, `threadLockBlockedUntilTurn = expiry+2` (VAL-05, StatusProcessor.cs:284) | Denies 2 AP and drops attacks from 6 to 5. Locks turns [2, 5], not every turn. Not a true lock. Adding it to Kitsauto is illegal (POOL-02). Model eff 7.1. |
| ExploitMark | Duration 2 | `exploit_window` Mined Rare, 1 AP, Minefolk learnable | Allies deal +15% to the target (CSV summary) | Model eff 7.1. Leave the move. It is already granted. |
| Broadcast | Consumed 2 | `broadcast` typeless Rare, 2 AP, ungranted | Next move hits all foes. Not in `IsNextActionStatus` (TIME-13) | Duration 2 is what survives the grant end step. Model eff 0.0. Typeless Rare should stay near a typed Common. Do not add power. |
| Yield | Duration 3 | `rally_cry` typeless Uncommon 3 AP; `refinery` Mined Rare 2 AP; `yield_cycle` Staked Rare 1 AP. All ungranted | +1 AP at end step per stack of duration | No learn pool contains a Yield move. v1's pool homes were removed by the learn-pool plan. Do not put them back (P-POOL). Model eff 23.8 on `yield_cycle` and `refinery`, 7.1 on `rally_cry`. |
| Immovable | Duration 2 | `immovable_stance` Block Rare, 1 AP, Blockwyrm initial and learnable, `Immovable:2:1.0:Self` | Asset MeleeDef +2 apply-once. Move stage column empty. Def ends with the status (BODY-05). Reference hit 50.23 → 25.36 while up (VAL-11) | ResolveSwap checks FrozenAssets, not Immovable (BODY-04). The immunity sentence is false. The Def sentence is true. |
| Staggered | Consumed 1 | `bug_fix` Glitched Common, 1 AP, Kreechank learnable, self; modifier 6.1-c Suppress on hit (MOD-01, CombatResolver.cs:5506) | Next move −10% power. Holds through the grant-turn tick (TIME-13) | The self Staggered on `bug_fix` is the "−10% next move" and it is a self-debuff. Model eff 19.5. No change. |
| Surging | Consumed 1 | `risk_spike` Forked Mythic, 1 AP, ungranted, self; modifier 6.2-c Crit Feed (MOD-02, CombatResolver.cs:5538) | Next move +25%. Holds through the grant-turn tick | General origin, not chemistry (P-MEME). Model eff 35.7 on `risk_spike`. The clean Meme home is `hype_train`, below. |
| Unsealed | Duration 2 | None | 50% chance to bypass a single-hit barrier (CombatResolver.cs:7507) | Orphan. `field_split` already has `FieldEntryStageChange:Evasion:-1:2:100%:field_split` (P-FIELD). Do not add Unsealed to it. |
| Relay | Consumed 1 | None | Consumed on use (CombatResolver.cs:7500) | Not in `IsNextActionStatus`. Duration 1 dies at the granting end step. Withdrawn moves stay withdrawn. Do not build a producer. |
| DamageIntercept | Consumed 1 | Move ids `damage_intercept` and `signal_redirect` only, both ungranted, no StatusEffects cell (MOD-04, CombatResolver.cs:2837 and :7277) | Redirects the next single-target hit. Holds through the grant-turn tick | Model eff 8.3 and 20.2. Leave ungranted. |
| Recharging | Consumed 0 | The recharge column on ap_boost, barrier_wall, extend_protocol, vapor_barrier, blockade, system_reset, ash_guard, ember_wall, ice_wall, compound_guard, lattice_guard, all_in, gecko_guard, fox_feint, bean_sip, grind_tax | Bench tick advances this status only (TIME-03) | Working. Not a producer gap. |
| SearField | Duration 1 | `sear_field` Burned Epic, 2 AP, ungranted, `SearField:1:1.0:` | Atk −1 for the rest of this turn | Same queue miss as Bot Swarm, except Atk −1 does change damage if someone still acts. Model eff 23.8, under the Epic band. Card text says "for the turn." |
| Kindled | Duration 1 | Kindling passive, in code, not a StatusEffects cell (CombatResolver.cs:5662) | 6% MaxHP once, first end-step damage, ahead of Rugged (TIME-12). One tick is 7 HP at 124 and 29 at 4× (VAL-10) | Decided. Stays 6%. |
| CipherLocked | Duration 2 | `cipher_shot` Encrypted Uncommon, power-band hit, 2 AP, Keyper initial and learnable, `CipherLocked:2:1.0:` | Blocks buffs. Swap removes it (TIME-08) | FIXED vs v1's empty payload (FIX-02). Model eff 18.4. |

Boss-only producers: none of the status moves in the shape dump are boss-flagged. Boss-only moves stay out of pools and candy. This round adds none.

## (c) Tick order

End of turn, `ProcessEndOfTurnForTeam` (TIME-01, TIME-02, TIME-03, TIME-12):

1. EndOfTurn passives (CombatResolver.cs:509).
2. Mitigation timers, then barrier timers.
3. Status `ProcessEndOfTurn` (CombatResolver.cs:522). Inside that, Kindled is the first damage tick, ahead of Rugged (StatusProcessor.cs:91).
4. `OnBuffExpired` (CombatResolver.cs:540). This runs after the status tick because it reacts to expiry. That is not a violation.
5. Bench recharge (CombatResolver.cs:548), and that tick advances only Recharging (StatusProcessor.cs:304).

Turn start (TIME-04, TIME-15): pending turn-start statuses apply before regen and before `BuildActionQueue` (CombatResolver.cs:450, queue build at :371). The only pending statuses are FrozenAssets and ThreadLock (CombatResolver.cs:4291).

On a landed hit (TIME-10): `ChemistryResolver.Resolve` (CombatResolver.cs:2305) runs before `CalculateDamageDetailed`. Kindling is applied after HP loss. After-damage modifiers run after damage.

`IsNextActionStatus` holds Staggered, Surging, Splinter, Amplified, and DamageIntercept through the grant-turn tick (StatusInstance.cs:155, TIME-13). Broadcast and Anchored are not in that list. Anchored still forces single target by its own check (TIME-14).

### Violations

The design rule is that move, modifier, and passive ticks resolve before chemistry and status ticks, and that a timed status's stat changes end with the status.

Compliant now: the end step (TIME-01). v1's "statuses tick, then passives" is false in this tree. Bench recharge (TIME-03). Cleanse revert (TIME-05). HODLed extra write, Corroded, Shard Partition, Immovable Def, and Jammed Accuracy all end with the status (TIME-16, TIME-17, TIME-18, BODY-05, FIX-01).

Still violated:

- Shattered's Def −1 is applied inside chemistry, before the triggering hit is calculated, and it is a raw `SetStage` with no owned delta (TIME-10, TIME-11, ChemistryResolver.cs:485). The chip is instant, so there is no status left to expire the stage.
- Defueled removes the chemistry status and does not call `RevertChemistryStageEffects` (TIME-06, ChemistryResolver.cs:497). Dusted's owned Speed and Evasion leak.
- `SetStage` does not consult HODLed (TIME-07). The immunity sentence has no consumer.
- Swap-out removes only CascadeFailure and CipherLocked, and does not revert stages (TIME-08, CombatResolver.cs:1408). Those two statuses have no stages, so this is latent.
- KO `ClearTemporaryDefenses` drops walls and barriers only (TIME-09, ChainlingInstance.cs:670).
- A move `StageChanges` cell has no duration field (INV-10, MoveInstance.cs). `debuff_script`'s trailing `false` means TargetsSelf, not "temporary." `deflation_mark`'s Atk −1 is the same kind of write (INV-11).

No true lock. Thread Lock's recast gap is two turns (VAL-05). Continuous wall recast is accepted and was not re-audited. Offline would be lock-adjacent if someone produced it and the bearer was never hit. It has no producer.

## (d) 2v2 value

Median of 18 species with HP above 0: HP 124, melee attack 56, melee defense 53, speed 54.5 (VAL-00). One AP of credit on this body is 25.12. The reference 2 AP power-52 expected hit is 50.23 (VAL-01), crit chance 0.0625. Two real bodies are 248 HP and fall to two such hits a turn in 2.47 turns. The same pair at 4× HP (496) lasts 9.87 turns (VAL-10). The 4× column exists so a 3-tick DoT is visible. It is not the live game.

Stage cases on that reference hit: Atk −1 deals 33.38, Atk −2 deals 25.36, a hit into Def −1 deals 75.94 to us, a hit into Def +2 deals 25.36, Jammed deals 33.49 (script print under VAL-01).

| Effect | Ledger | Read |
| --- | --- | --- |
| Drained, −1 × 3 end steps | 0 AP removed, 6 attacks either way, against a foe who spends the 2 regen every turn | Too weak to bother with against a spender (VAL-02). |
| Same foe banking for a 4 AP heavy | First heavy moves from turn 2 to turn 3 | Real against a banker, because the spend happens before the end-step drain (VAL-06). |
| MEV, −1 × 2 end steps | 0 AP removed, 6 attacks | Same empty bank. Packet Skim drains during the turn, before the spend (VAL-03). Model prices MEV at 7.1 and Packet Skim (Common, granted) at 14.3. |
| Thread Lock | Denies the next regen (2 AP). Attacks 5, not 6. Caster speed does not matter | The one AP denial that removes a future action. Recast locks [2, 5] only (VAL-04, VAL-05). |
| Bot Swarm, one exchange | Foe hit 33.38 vs 50.23, our hit into Def −1 is 75.94, exchange 42.56 | Pays only if someone still acts after the apply (VAL-08). |
| Bot Swarm, two exchanges | 85.11 | What duration 2 buys, because it also covers the next queue. |
| FiftyOne, duration 1 | No damage change, no turn-order change, whether you are faster or slower | Speed is outside the damage formula and the stage is gone before the next queue (VAL-07). |
| Jammed | 50.23 → 33.49 | Worth the chemistry (VAL-09). |
| Immovable Def +2 | 50.23 → 25.36 while up, then revert | Worth the 1 AP (VAL-11). The swap-immunity line is not. |
| Kindled | 7 HP once at 124; 29 at 4× | Small on real HP. Decided (VAL-10). |
| Rugged, 3 ticks | 45 real / 186 at 4×, `int(tick/16 × MaxHP)` cap 15 | The 4× number is the uncut DoT. Real fights often end first (VAL-10). |
| Leaked | 12 HP per action at 124 | A real tax while the side stays in (VAL-10). |
| HODLed as coded | Def +4 after 3 end steps | The extra write while Def < 3. Two ticks with that write removed peak at +2 (VAL-13). |
| GlitchedMind | 0 damage lost when every legal action is a hit | Value is the gap between the chosen move and a uniform legal action, not 50% of a turn (VAL-12). |

Producer eff/AP from the rarity model (script table). UNDER means a damaging typed move more than 3% under its band. Utility eff is the model's price, not dealt damage.

| Move | Type | Rarity | AP | Category | eff | Flag | Granted |
| --- | --- | --- | --- | --- | --- | --- | --- |
| fuel_surge | Gas | Mythic | 0 | StatusUtility | None | | yes |
| verification_lock | Encrypted | Epic | 1 | StatusUtility | 73.8 | | no |
| bot_swarm | Bot | Epic | 2 | StatusUtility | 47.6 | | no |
| majority_pressure | Mined | Epic | 2 | StatusUtility | 11.9 | | no |
| sear_field | Burned | Epic | 2 | StatusUtility | 23.8 | | no |
| thread_lock | Bot | Legendary | 2 | StatusUtility | 7.1 | | no |
| mev_extract | Bot | Rare | 2 | StatusUtility | 7.1 | | no |
| exploit_window | Mined | Rare | 1 | StatusUtility | 7.1 | | yes |
| yield_cycle | Staked | Rare | 1 | StatusUtility | 23.8 | | no |
| immovable_stance | Block | Rare | 1 | StatusUtility | 47.6 | | yes |
| cipher_shot | Encrypted | Uncommon | 2 | DamagingRanged | 18.4 | | yes |
| broadcast | None | Rare | 2 | StatusUtility | 0.0 | | no |
| shard_partition | Shard | Epic | 2 | StatusUtility | 6.0 | | yes |
| partition_shot | Shard | Rare | 2 | DamagingRanged | 23.8 | | yes |
| lock_assets | Frozen | Rare | 1 | StatusUtility | 0.0 | | no |
| deflation_mark | Burned | Rare | 1 | StatusUtility | 23.8 | | no |
| crash_routine | Glitched | Legendary | 2 | StatusUtility | 11.9 | | no |
| hype_train | Meme | Legendary | 2 | DamagingRanged | 23.8 | UNDER | no |
| combustive_shift | Gas | Legendary | 2 | DamagingRanged | 20.5 | UNDER | no |
| glitch_barrage | Glitched | Mythic | 3 | DamagingRanged | 17.2 | UNDER | no |
| bulwark_blow | Block | Epic | 3 | DamagingMelee | 13.0 | UNDER | yes |
| hammer_sync | Node | Legendary | 4 | DamagingMelee | 18.1 | UNDER | yes |
| cryo_ray | Frozen | Legendary | 4 | DamagingRanged | 17.7 | UNDER | yes |
| fork_split | Forked | Legendary | 4 | DamagingRanged | 23.1 | UNDER | yes |
| risk_spike | Forked | Mythic | 1 | StatusUtility | 35.7 | | no |
| bug_fix | Glitched | Common | 1 | StatusUtility | 19.5 | | yes |
| debuff_script | Bot | Common | 1 | StatusUtility | 47.6 | | yes |
| packet_skim | Bot | Common | 1 | StatusUtility | 14.3 | | yes |
| all_in | Meme | Mythic | 4 | DamagingMelee | 13.4 | UNDER | no |
| field_split | Shard | Legendary | 2 | StatusUtility | 0.0 | | yes |
| proof_shield | Encrypted | Uncommon | 2 | Support | 0.0 | | no |
| voltage_rush | Forked | Mythic | 1 | StatusUtility | 17.9 | | no |
| risk_marker | Compressed | Rare | 1 | StatusUtility | 14.3 | | no |
| damage_intercept | None | Uncommon | 2 | Support | 8.3 | | no |
| signal_redirect | Node | Uncommon | 2 | Support | 20.2 | | no |
| cleanse | None | Common | 1 | StatusUtility | 7.1 | | no |
| rally_cry | None | Uncommon | 3 | Support | 7.1 | | no |
| refinery | Mined | Rare | 2 | StatusUtility | 23.8 | | no |

`hype_train` exact model eff is 23.820684523809522, under Legendary 28.25–30.75 (RAR-02). `yield_spike` is 25.640104166666664, also under, and it is not in the watch print because it currently has no status (RAR-04). `all_in` at 13.4 is a caster-plus-ally AP wipe on a Mythic (FIX-06). That is a burst card. Do not hang a status on it to chase the band.

A faster fighter landing two 2 AP reference hits beats a slow 4 AP heavy on real HP because the fight ends in about 2.5 turns (VAL-10). That is why `hammer_sync`, `cryo_ray`, and `fork_split` look bad, and why a status rider will not repair them.

## (e) Producer proposals

Every payload uses a General status id. No pool membership changes. Current pools already pass the body band (POOL-01). Ghost and cofi_lootwak stay skipped. Engine cost is None unless named.

**PROPOSAL P-SCRIPT.** `debuff_script` (Bot Common, 1 AP, stays in the Kitsauto pool, P-SCRIPT-POOL). Clear the stage column. Set `StatusEffects` to `BotSwarm:2:1.0:`. The Common becomes one foe for two turns. The permanent Atk−1/Def−1 goes away (INV-10).

**PROPOSAL P-BOT.** `bot_swarm` (Bot Epic, 2 AP, ungranted, P-BOT-POOL). Change `BotSwarm:1:1.0:` to `BotSwarm:2:1.0:`. Leave targeting alone. Duration 2 is what makes the second exchange (85.11) exist at the next queue (VAL-08). Epic remains the both-foes card if the move is already both-foes; this proposal does not retarget it. Common is one foe at 1 AP. That restores typed-rarity order without a new move.

**PROPOSAL P-FIFTY.** `majority_pressure` (currently Mined Epic, 2 AP, ungranted, P-FIFTY-POOL). Set `StatusEffects` to `FiftyOnePercentAttacked:2:1.0:` and set `BaseType` to Block. The type profile calls 51% Attacked a Block status. Retitling an ungranted move touches no pool. Duration 2 is what lets the Speed stage exist at the next `BuildActionQueue` (VAL-07). Speed still does no damage. The card has to stop saying the drop is only "for the turn," or the text will be wrong.

**PROPOSAL P-SURGE.** `hype_train` (Meme Legendary, 2 AP, damaging, no rider, ungranted). Add `Surging:1:1.0:Self`. Surging is General, not chemistry (P-MEME). No Meme chemistry (INV-04). No pool edit. Ledger check (RAR-03): 23.82 plus 25% of the model reference hit 47.64, spread over this move's 2 AP, is 29.78, inside 28.25–30.75. Assumption: the next move is that reference hit. If the follow-up is weaker, the lift is smaller. AP stays 2.

**PROPOSAL P-GLITCH.** `crash_routine` (Glitched Legendary, 2 AP, ungranted, model eff 11.9, current status cell empty). Add `GlitchedMind:2:1.0:` and keep the existing Atk −1 stage. Engine cost None. This is a control card. It does not lift `glitch_barrage`'s 17.2, because a mis-act is not lost damage (VAL-12). Do not add it to a learn pool. Kreechank's signature is a Mythic; this proposal does not touch membership.

**PROPOSAL P-HODL.** `yield_spike` (Staked Legendary, Hopoch signature, model eff 25.64, no rider, RAR-04). Add `HODLed:2:1.0:Self`. Also delete the extra "while Def < 3, write another +1" in StatusProcessor.cs. Two end steps then peak at Def +2, the same magnitude as Immovable, and revert (VAL-13). Duration 2, not 3, so a Legendary signature does not hand out the current +4 peak. The rider is defense, not more damage on the hit, so it will not move the damage eff/AP into band. That is acceptable: the hole on this signature is a missing Staked status, and Yield itself has no legal pool slot. Do not add stat-drop immunity in this proposal (TIME-07). No pool edit. Engine cost Small, one branch deleted.

**PROPOSAL P-BURN.** `deflation_mark` stays ungranted and stays out of Cinislug (POOL-03). Small hook: when a Kindled tick deals damage, heal the applier of BurnedTokens for that tick only (the 6% figure, 7 HP at median 124). Do not heal Rugged, Leaked, or the Shattered chip. Remove the durationless Atk −1, or give it a 2-turn owned stage so it ends with the status (INV-11). Engine cost Small. Do not add self-damage.

**PROPOSAL P-DEFUEL.** Defueled calls `RevertChemistryStageEffects` for the status it removes (ChemistryResolver.cs:497). Engine cost Small. This is the design rule, not a new status. Dusted's Speed and Evasion then return.

**PROPOSAL P-SEAR.** `sear_field` duration token from `SearField:1:1.0:` to `SearField:2:1.0:`. Ungranted. Engine cost None. Same reason as Bot Swarm: Atk −1 has to survive one queue. Update the "for the turn" line on the card.

**PROPOSAL P-SHATTER.** Keep the 8% current-HP chip and keep it before the triggering hit (that timing is the chemistry hit, and this round does not reorder the hit path). Make the Def −1 an owned stage that ends after 2 turns, instead of a raw `SetStage` that stays (TIME-11). Engine cost Small.

Explicitly not proposed:

- Unsealed on `field_split` (P-FIELD). The move already has `FieldEntryStageChange:Evasion:-1:2:100%:field_split`. The rarity model prices the move at eff 0.0.
- Thread Lock, MEV, Proof Shield, Broadcast, or `lock_assets` inside a learn pool. Thread Lock on Kitsauto fails the one-step rule (POOL-02). Candy is the home.
- A Yield move put back onto Hopoch or Rattlestake. The learn-pool plan removed those slots. The in-pool Staked status is the HODLed rider on the existing signature.
- Relay, Rekt, Offline, Overleveraged, Amplified, the coatings, or any other INV-07 row as a new producer.
- A status on `all_in`, `bulwark_blow`, `combustive_shift`, `glitch_barrage`, `hammer_sync`, `cryo_ray`, or `fork_split`. Armor, still awaiting Cronus, is the bulwark answer. The 4 AP holes are tempo. GlitchedMind will not raise a damage curve.
- Meme chemistry, or a ChemistryOnly id on a move `StatusEffects` cell (P-CHEM-GUARD).

## (f) AI scoring

`UtilityStatusAI` adds +15 per status entry on a utility and +20 per status entry on a damaging move, and it does not read which status (AI-01, UtilityStatusAI.cs:92). It adds +10 when the least-debuffed enemy has zero statuses, not when that enemy lacks the status this move applies (AI-08, :103). With Kindling equipped, every damaging move adds one un-Kindled foe's 6% MaxHP, so the passive lifts all damaging moves by the same amount and does not pick the move (AI-06, :225).

The AI sources do not name ThreadLock (AI-02), DrainAP (AI-03), Yield (AI-04), FrozenAssets (AI-05), or GlitchedMind (AI-07). A mis-act rider scores as one more status entry, the same as a skip.

This does not redo `AI_DECISION_QUALITY_V2_ANALYSIS.md`. Minimal **PROPOSAL** hints only:

- Score Thread Lock as one missed regen, about one 2 AP hit (2 AP of the 25.12 credit, or the model's 47.64 if that AI is already on the audit body), not a flat +15. Do not score it as a lock. The gap is turns where regen returns (VAL-05).
- Score a during-turn drain (Packet Skim) by the AP the foe still holds this turn. Score an end-step drain (MEV, Drained) as ~0 when the bank will be empty, and as a delayed heavy when the foe is banking (VAL-02, VAL-03, VAL-06).
- Score Yield and Pumped as future AP only if a later turn will spend them, and subtract the action the setup spent.
- Do not pay for a status the target already has. CipherLocked, ShardPartition, and FrozenAssets are the ones the current +15 will happily re-buy.
- A duration-1 stage is worth one exchange only if a fighter still acts after the apply. It is worth nothing for next turn's queue (VAL-07, VAL-08).
- Kindling is 6% once per target, not a reason to prefer one damaging move over another (AI-06). The live code already skips a foe who has Kindled. Keep that, and stop treating the flat add as move selection.
- GlitchedMind is not a 50% skip (VAL-12, AI-07). Score it as the gap between the chosen move and a uniform legal action. Score it at 0 when every legal action is a hit.

## (g) Ranked backlog

All twelve are **PROPOSAL**s. Effort is S for a data cell, M for a small hook plus tests. None is L. "Depends" names the question in section (i). Default is the default written there, so a row with a default can be built without waiting if Cronus accepts the default.

1. **Inversion fix.** Impact: the granted Common stops outlasting the Epic, and Bot Swarm's second exchange (85.11) becomes real. Effort S. Files: `Moves.csv` rows `debuff_script` and `bot_swarm`. Depends: none. Test `DebuffScript_AppliesBotSwarmForTwoTurns_AndWritesNoStage`: after the move, the foe has BotSwarm duration 2 and no new Atk or Def stage; `bot_swarm`'s token is `BotSwarm:2:1.0:`; Kitsauto membership is unchanged (P-SCRIPT-POOL, POOL-01).
2. **51% Attacked exists at the next queue, and it is Block.** Impact: the live card stops being a no-op (VAL-07) and matches the Block profile. Effort S. Files: `Moves.csv` row `majority_pressure`. Depends: Q8, default duration 2. Test `MajorityPressure_IsBlock_AndSpeedReachesNextQueue`: BaseType is Block, and the Speed stage is still present when the next `BuildActionQueue` runs. Pools unchanged (P-FIFTY-POOL).
3. **`hype_train` Surging rider.** Impact: a scarce Legendary moves from 23.82 to 29.78 eff/AP under the RAR-03 assumption, with no new move and no chemistry. Effort S. Files: `Moves.csv` row `hype_train`, `StatusEffects` `Surging:1:1.0:Self`. Depends: none. Test `HypeTrain_AppliesSelfSurging`: caster has Surging after the cast; origin of Surging is General; Meme chemistry cell count stays 0 (INV-04).
4. **`crash_routine` GlitchedMind rider.** Impact: the empty Legendary control move gets the mis-act that already exists. It does not fix `glitch_barrage`. Effort S. Files: `Moves.csv` row `crash_routine`, `GlitchedMind:2:1.0:`. Depends: Q7, default yes, this is the mis-act and Rekt stays empty. Test `CrashRoutine_AppliesGlitchedMind_NotASkip`: the replacement action comes from the legal-action list (VAL-12); a kit with only hits still deals a hit.
5. **`yield_spike` HODLed, and delete the extra Def write.** Impact: the Staked signature gets a status, and the body stops peaking at +4. Effort S. Files: `Moves.csv` row `yield_spike`, `HODLed:2:1.0:Self`; `StatusProcessor.cs` HODLed block (line 244). Depends: Q1 default yes, Q2 default no. Test `YieldSpike_HODLedPeaksAtPlus2_AndReverts`: two end steps reach Def +2 and expiry returns the stage; `SetStage` still applies a drop during the status (immunity stays absent).
6. **BurnedTokens heals the Kindled tick only.** Impact: the card becomes true for the one DoT that is a flat percent, and the stray Atk −1 ends. Effort M. Files: Kindled tick in `StatusProcessor.cs`; `Moves.csv` row `deflation_mark`. Depends: Q9. Test `BurnedTokens_HealsKindledTickOnly`: a 7 HP Kindled tick on 124 HP heals the applier 7; a Rugged tick heals 0; the Atk stage is gone when BurnedTokens expires. Move stays out of Cinislug (POOL-03).
7. **Defueled reverts owned stages.** Impact: Dusted stops leaking Speed and Evasion. Effort S. Files: `ChemistryResolver.cs` around line 497. Depends: none. This is the existing rule. Test `Defueled_RevertsOwnedDustedStages`: after Defueled removes Dusted, Speed and Evasion are back to the pre-Dusted stages.
8. **AI hints in section (f).** Impact: the bot stops pricing Thread Lock, an empty-bank drain, and a mis-act as a flat status count. Effort M. Files: `UtilityStatusAI.cs`. Depends: none. Test `UtilityAI_ThreadLockScoresOneMissedRegen`: Thread Lock's score equals one missed regen and not `+15`; an empty end-step drain scores near 0; a foe who already has CipherLocked does not get the full status bonus again.
9. **Sear Field duration 2.** Impact: Burned Epic Atk −1 survives one queue. Model eff 23.8 is still under Epic; this does not pretend to close that gap, it makes the printed effect happen. Effort S. Files: `Moves.csv` row `sear_field`. Depends: Q8. Test `SearField_AttackDropReachesNextQueue`: Atk −1 is present at the next `BuildActionQueue`.
10. **Deprecate the empty catalog rows in text.** Impact: designers stop re-proposing Rekt, Offline, Relay, Overleveraged, and the barred chemistry rows. Effort S. Files: the effect-summary column already says deprecated or legacy for most of them; extend that sentence to Overleveraged, GlitchedMind's "no producer" line, and Unsealed. No new producer. Depends: Q7. Test: the INV-07 set is unchanged after the text edit.
11. **Thread Lock stays ungranted.** Impact: avoids an illegal pool and avoids a lock that is not a lock. Effort S, content note only. Depends: Q5. Test `NoLearnPoolContainsThreadLock`: POOL-02's Kitsauto add still fails, and no current row lists `thread_lock` (the shape dump already shows UNGRANTED).
12. **Shattered's Def drop ends.** Impact: an instant chemistry reaction stops leaving a permanent stage. Effort S. Files: `ChemistryResolver.cs` around line 485. Depends: Q3. Test `Shattered_DefenseDropEndsAfterTwoTurns`: the triggering hit still uses the lowered Def (TIME-10 stays); two turns later Def is back. The 8% chip still cannot KO.

## (h) What works, what doesn't, what could be better

What works. The end step is in the right order, recharge ticks on the bench, and Cleanse gives stages back. Jammed, Cipher Lock, Corroded, Shard Partition, and Immovable's Def do what the new data says. System Reset, Hype Burst, and All-In are built. Kindling is 6% and ticks first. Packet Skim is the AP denial that hits a fighter who spends. Thread Lock removes exactly one regen and then gets out of the way. Learn pools pass the body band. Meme has no chemistry. There is no true lock in the produced set.

What doesn't. End-step drains do nothing to a spender. Duration-1 "this turn" stages miss the next queue, and the Speed one misses damage entirely. The granted Common Bot stage is permanent and the Epic Bot status is a one-turn ungranted move. BurnedTokens, HODLed's immunity, Immovable's swap immunity, and Backlash are text without a body. GlitchedMind, Yield, MEV, Thread Lock, Proof Shield, Broadcast, and Sear Field are either unproduced or ungranted, so the player never sees the statuses the type list advertises. The AI scores a status as a count. High-rarity damage holes are real and most of them are not status holes. On live HP a three-tick DoT is often cut short by the KO at 2.47 turns.

What could be better. One rule for "rest of this turn": duration 2, and the card says two turns. Every stage a status claims is owned and ends with it, including chemistry cleanses and Shattered. HODLed peaks at +2, like Immovable, and does not pretend to be immunity. GlitchedMind is priced as action quality. Bot's denial stays Packet Skim plus a non-stacking Thread Lock, not an end-step drain of an empty bank.

## (i) Questions only Cronus can answer

1. Delete HODLed's extra Def write so two turns peak at +2? **Default: yes.** Blocks backlog 5's magnitude. Leaving the write makes the signature rider peak at +4 (VAL-13).
2. Add stat-drop immunity to HODLed? **Default: no.** `SetStage` is shared by every stage path (TIME-07). Blocks a wide engine change. Backlog 5 does not add it.
3. Shattered's Def −1: leave it as a permanent chip, or make it an owned stage that ends? **Default: keep the 8% chip and the pre-damage timing; make the Def drop an owned 2-turn stage.** Blocks backlog 12.
4. MEV stays a drain, matching the card, even though a spender loses 0 AP? **Default: yes. Do not revert the text to steal.** Blocks a Rare redesign. Candy-only is acceptable. The enum comment that still says steal should be corrected to drain either way (BODY-08).
5. Thread Lock stays out of learn pools? **Default: yes.** Kitsauto cannot legally take it (POOL-02). Blocks backlog 11 and any pool edit.
6. Put a Yield move back on a learn pool? **Default: no.** The in-pool Staked status is HODLed on `yield_spike`. Blocks a pool edit that would reopen the learn-pool plan.
7. Deprecate Rekt, Offline, Relay, and Overleveraged instead of producing them? **Default: yes.** Offline is lock-adjacent. Overleveraged would be self-damage, which is shelved. GlitchedMind is the mis-act. Blocks backlog 4 and 10.
8. "Rest of this turn" statuses: duration 2, or a new turn-start pending queue? **Default: duration 2, and change the card off "for the turn."** Engine cost None. Blocks backlog 2 and 9, and the Bot Swarm half of backlog 1.
9. BurnedTokens heals only the Kindled 6% tick, not other DoTs? **Default: yes.** Blocks how wide backlog 6's hook is.
10. Leave `bulwark_blow`, the 4 AP heavies, `combustive_shift`, `glitch_barrage`, and `all_in` without a new status? **Default: yes.** Armor remains the open bulwark question from that round. All-In is a burst (FIX-06). A mis-act will not lift a damage curve (VAL-12). Blocks this round from relitigating the rarity audit.

## Check tally

`status_economy_v2_check.py` against the snapshot: **91 PASS / 0 FAIL / 91 claims.** Ids: INV-01–INV-11, FIX-01–FIX-06, TIME-01–TIME-18, BODY-01–BODY-08, POOL-01–POOL-03, VAL-00–VAL-13, RAR-01–RAR-05, P-GLITCH, P-SURGE, P-BOT, P-SCRIPT, P-FIFTY, P-HODL, P-MEME, P-POOL, P-FIFTY-POOL, P-BOT-POOL, P-CHEM-GUARD, P-CHEM-OPCODE, P-FIELD, P-SCRIPT-POOL, AI-01–AI-08, MOD-01–MOD-04.
