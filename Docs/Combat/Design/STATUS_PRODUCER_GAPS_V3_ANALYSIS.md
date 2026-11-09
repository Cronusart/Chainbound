# Status producer gaps v3

**PROPOSAL** except where a line cites a decision that is already in the tree. No move, status, pool, or engine file was edited. No branch, no commit, no pull request.

Source of truth: the snapshot `chainbound_combat_snapshot_slim_20261103_2214` (local tree, 2026-11-03 about 10:14 PM CST, uncommitted work included). The GitHub checkout was not used. Facts below are check ids from `status_producer_gaps_v3_check.py` or `SIMLINE` rows from `status_producer_gaps_v3_sim.py`.

This round does not repeat the producer audits, the passives v4 pass, or the decided master V3 package. Those already landed: signature chemistry (one reaction per attacking type, Meme has none), package N (half taper, 3% HP picks, Core HP for heals, DUR retier), the drain kit (Drained is a regen cut, Memory Leak recharges, Transaction Tax drains, Rest cleanses), and the learn-pool band. Held items D-16, D-20, D-25, D-26, and D-32 are not proposed here.

## (a) Headline

Sixty-one catalog statuses. Twenty-one already reach a real fight through a signature or a move in a learn pool. Fourteen more have a move, and that move is in no learn pool. Nine chemistry rows are left over from the chart the signature replaced, and seventeen rows are marked deprecated. Nothing in the live catalog is missing a definition. The gap is reachability, a few cards that describe a different clock than the one that runs, and one Common that writes a permanent stage the Epic status only rents.

Package N made 1v1 longer and left 2v2 short. On the reproduced baseline, 1v1 mid first-KO is mean 3.147 turns and 0.669 of pairs are still going at turn 3. 1v1 late is mean 3.647, and 0.485 are still going at turn 4. 2v2 mid is mean 1.860, and only 0.147 reach turn 3. A status that needs two or three end steps mostly finishes in 1v1 and mostly does not in 2v2. Percent-of-max burns grew in hit points with the taller bodies. Drip, which heals Core HP, is a smaller share of the bar once HP picks exist (late Keyper 9 on 157, 5.73%).

The learn pools are already legal fives. Kitsauto's membership is a settled decision. The smallest set does not open those pools.

### Top 5

1. **PROPOSAL. Say what MEV Extracted already does.** The chip and `StatusClock` cut the next regens by 1. The catalog and `mev_extract` still say an end-step drain. Make the words match the regen cut. Do not put the move in a pool. Clock delta is zero.
2. **PROPOSAL. `debuff_script` applies Bot Swarm for 1 turn instead of a permanent Atk −1 and Def −1.** `bot_swarm` stays the Epic spread of that same one-turn status. Neither move enters Kitsauto. Paying the turn lengthens fights. A free copy of the drop shortens them, so the status stays off damaging hits.
3. **PROPOSAL. `hype_train` applies self Surging.** The rider, against the same power-52 move without it, does not fail the gate (1v1 mid 104/272 versus 108/272, mean +0.007). Do not add the move to a learn pool. Putting that hit on every body shortens fights (1v1 mid 108/272 versus the priority baseline 88/272). Only Ghost, at 0 HP, has Meme as a primary type, so a living fighter equips this when entangled to Meme.
4. **PROPOSAL. Do not give the nine leftover chemistry rows a producer.** A free FOMO on the attacker fails every gated cell (1v1 mid +39 turn-2 KOs). A free Dusted fails 2v2 mid and 2v2 late. Rest is already the consumer that can strip a chemistry debuff. Deleting the rows is a question, not this proposal.
5. **PROPOSAL. Leave `yield_spike` at `HODLed:3`.** The card's visible Def peak of +2 is what a duration of 3 produces, because the expiring tick writes the next point and reverts it in the same end step. Cutting the token to 2 moves no KO (mean delta 0.000 on every cell) and would leave a visible peak of +1. Do not add a second HODLed card for Node, Block, or Frozen.

## (b) Verification

`CB_SNAP=/tmp/chainbound_snapshot python3 status_producer_gaps_v3_check.py`

**Tally: 71 PASS / 0 FAIL / 71 claims.**

The fight numbers are `status_producer_gaps_v3_sim.py` (seed spread 20261103–20261106, roll factors 1.00, 0.97, 1.03, 0.99). The published package-N counts reproduce exactly: 1v1 104/272, 90/272, 52/272 and 2v2 240/272, 232/272, 202/272. `SIM-01`.

| Id | What it locks |
|---|---|
| INV-01..05 | 61 catalog rows, 61 assets, 69 enum members including None, 7 enum names with no row |
| SIG-01..06 | 13 signatures, Meme absent, Node Pumped to the ally, Bot Drained, Glitched Exposed, Shard Shattered, Gas Taxed |
| MAT-01..03 | 57 non-zero matrix fields, 2 of them Backlash, fight lookup uses the signature |
| DEP-01..02 | 17 deprecated rows; 9 chemistry rows the signature does not produce |
| POOL-01..06 | Thread Lock, MEV, Packet Skim, `debuff_script`, `fuel_surge`, `hype_train`, `crash_routine`, `bot_swarm`, `lock_assets` are in no learn list. Kitsauto's five is unchanged. Hopoch's flagship is `yield_spike`. Marrowhead learns `partition_shot`. |
| HP-01..05 | Keyper 102→120, Blockwyrm 168→192, HP pick 3%, sustain anchor Core. Ghost is the only Meme primary, at 0 HP. |
| MEV-01..06, DRN-01 | MEV and Drained are regen cuts of 1. The MEV card and catalog still say a drain. |
| HODL-01..05 | Token duration 3, card says max +2, stage write at `StatusProcessor.cs:236` is before the tick at `:261` |
| BOT-01..03, HYPE-01 | `debuff_script` is a permanent stage. `bot_swarm` is Bot Swarm for 1. `hype_train` is an empty Meme Legendary power 52. |
| GAP-01..09, PROF-02, BAND-01 | The reachability classes below. Every wild and starter pool already satisfies the band. |
| CON-01..05, ENG-01..02, HELD-01 | Mis-act, the shared Exposed body, Burned Tokens' heal, Rest's cleanse, the hold list, engine-backed empty CSV rows. No held-item status applier. |
| SIM-01..04 | Baseline match, HODLed duration cut is gate-flat, free FOMO fails, recommendation keeps duration 3 |

## (c) Status inventory

Class is what the check computed. **Learn** means a signature, or a move in some species' learnable, exclusive, flagship, or initial list. **Candy** means a move exists and that list does not contain it. **Dormant** means chemistry the signature chart does not emit. **Deprecated** means the catalog sentence says so. Duration is the catalog default. A signature duration in parentheses is the override the fight uses.

| Status | Class | Dur | Producer that actually reaches | Body the fight runs |
|---|---|---:|---|---|
| Pumped | Learn | 3 (sig 1) | Node signature, to the ally or self if alone. Mined signature, to self | +1 AP at end step |
| Drained | Learn | 1 | Bot signature | Next regen +1 instead of +2 |
| Rugged | Learn | 3 (sig 2) | Burned signature | 6% max HP, 12% if the same burn is reapplied |
| Jammed | Learn | 2 | Encrypted signature | Accuracy −1, owned |
| Anchored | Learn | 1 | Block signature, and `isolation_tool` in Crackett and Marrowhead | Next damaging move is single-target |
| Slowed | Learn | 2 (sig 1) | Frozen signature. Modifier 6.6-a Tripwire on escape is a second, gated producer | Speed −2, owned |
| Shattered | Learn | 0 | Shard signature | 8% current HP and Def −1 before the hit |
| Drip | Learn | 3 (sig 2) | Staked signature | Heal 6% of Core at end step |
| Splinter | Learn | 1 | Forked signature, on the attacker | Next damaging move spreads |
| Exposed | Learn | 1 | Glitched signature | +15% damage taken. Same read as Exploit Mark. They do not stack |
| Taxed | Learn | 1 | Gas signature | Next move costs +1 AP |
| Discount | Learn | 1 | Compressed signature | Next move costs 1 less, not on a recharge move |
| HODLed | Learn | 3 | `yield_spike`, Hopoch's signature, self | Def +1 at each end step. Visible peak +2. See (e) |
| ShardPartition | Learn | 2 | `shard_partition`, Crackett's signature | Team Speed +1, then it ends |
| FrozenAssets | Learn, cross-type | 1 | `partition_shot` in Marrowhead (Shard). `lock_assets` (Frozen) is candy | Queued. Blocks a voluntary switch |
| ExploitMark | Learn, cross-type | 2 | `exploit_window` in Minefolk (Mined). Glitched's profile names it | +15% damage taken |
| Immovable | Learn | 2 | `immovable_stance` in Blockwyrm | Def +2, then it ends. The greedy clock never casts it (`CASTS immovable_stance=0`) |
| Staggered | Learn, off-profile | 1 | `bug_fix` in Kreechank, on self. Modifier 6.1-c Suppress is the foe-facing producer | Next move −10% |
| Kindled | Learn | 1 | Kindling, Cinislug's pool, in code | 6% max HP once, ahead of Burn |
| CipherLocked | Learn | 2 | `cipher_shot` in Keyper | No new buffs |
| Recharging | Learn | 0 | Any non-passive with `rechargeTurns` > 0, including the walls in pools | Bench tick advances this only |
| GlitchedMind | Candy | 2 | `crash_routine` (Glitched Legendary) | 50% mis-act. The resolver reads it |
| FUD | Candy | 2 | `verification_lock` (Encrypted Epic, not Burned) | Atk −1, Def −1, Speed −1, and the move also Taxes |
| FiftyOnePercentAttacked | Candy | 2 | `majority_pressure` (Block Epic) | Speed −1 |
| MEVExtracted | Candy | 2 | `mev_extract` (Bot Rare) | Regen cut, same amount as Drained, held so it covers two regens. Card says an end-step drain |
| BotSwarm | Candy | 1 | `bot_swarm` (Bot Epic) | Atk −1 and Def −1, owned. Duration 1 holds through the grant, so the next action sees it |
| EncryptedSeal | Candy | 1 | `proof_shield` (Encrypted Uncommon) | Incoming debuff statuses fail. Stages still land |
| BurnedTokens | Candy | 2 | `deflation_mark` (Burned Rare) | Owned Atk −1. Kindled and Rugged ticks heal the applier |
| GasSpike | Candy | 2 | `fuel_surge` (Gas Mythic, not in Balloom's pool) | Atk +2 and Def −2, and the move grants 3 AP |
| ThreadLock | Candy | 1 | `thread_lock` (Bot Legendary) | Queued. Blocks AP gain, including regen |
| Broadcast | Candy | 1 | `broadcast` (typeless Rare) | Next damaging move hits all foes. It is in the hold list |
| Yield | Candy | 3 | `rally_cry`, `refinery`, `yield_cycle`, all unpooled | +1 AP at end step. Same job as Pumped, General origin |
| Surging | Candy + modifier | 1 | `risk_spike` (Forked Mythic, unpooled) and modifier 6.2-c Crit Feed (Legendary, on crit) | Next move +25% |
| DamageIntercept | Candy | 1 | `damage_intercept` and `signal_redirect`, by move id. Both unpooled. CSV status cell empty | Redirects the next single-target hit |
| SearField | Candy | 2 | `sear_field` (Burned Epic) | Atk −1 |
| Leaked, Defueled, FOMO, Siphoned, Dusted, Corroded, CascadeFailure, Isolated, Firewall | Dormant | catalog | No signature, no move | Bodies still exist in the resolver. The fight does not apply them |
| Overclocked, Bridged, Firewalled, Halted, Crashed, Evasive, Amplified, Narrowcast, BacklashType, LiquidityPump, TypeCoating, HypedTypeCoating, Rekt, Offline, Overleveraged, Unsealed, Relay | Deprecated | catalog | None | Do not author a producer |
| BridgedOut, CompressedData, DustStorm, ForkedChain, MemeSurge, NodeRelay, Reinforced | Enum only | — | No row, no asset | Dead names |

Cryo Ray's certain slow is a Speed −2 stage on the move, not the Slowed status. That is the decided D-19 landing, including into types Frozen does not beat. It is not a second Slowed producer.

Six CSV rows have an empty payload and are still engine moves by id: `position_swap`, `ap_donation`, `ap_redistribution`, `damage_intercept`, `effect_relay`, `relay_packet`. `CombatResolver.cs:2841`, `:2875`, `:2882`, `:2889`. Filling `damage_intercept`'s status cell would stack a second apply on top of the move-id apply. Leave the cell empty.

No combat runtime file applies a status from a held item. `HELD-01`.

### What package N changed about the ones that already run

| Effect | Where it reads | On this snapshot's bodies |
|---|---|---|
| Kindled, Rugged | Full max HP | Mid Keyper 7, late Keyper 9, late Blockwyrm 14 at 6% and 29 at 12% |
| Drip, other Core heals | Core HP | Late Keyper Core 151 versus max 157 (5.73% of the bar). Late Blockwyrm Core 239 versus max 249 (5.62%) |
| Drained, MEV | Regen +2, cut by 1 | More regens exist in a 3.6-turn 1v1 than in a 1.9-turn 2v2. The second MEV regen often never arrives in 2v2 |
| Shattered, Exposed, Taxed, Jammed, Slowed | The hit they modify | They already sit inside the baseline clock. This round does not retune them |

`RUGGED_TICK_CAP` is still the unwired constant. D-01 left it that way.

## (d) Gap classification

**Learn-reachable, on the type that owns the fantasy.** The thirteen signatures, plus HODLed (Staked), Shard Partition (Shard), Immovable (Block), Kindled (Burned), Cipher Lock (Encrypted), Anchored's move (`isolation_tool`, Shard, on top of Block's signature), and Recharging. These do not need a new producer.

**Learn-reachable, wrong type or wrong button.**

- Frozen Assets is in Marrowhead's pool on a Shard hit. The Frozen card `lock_assets` is candy. Gilarime's band is already legal, and Cryo Ray is its only Legendary.
- Exploit Mark is in Minefolk's pool on a Mined move. Glitched's own key, Glitched Mind, is candy. Exposed already does the +15% job on Glitched advantage hits.
- Staggered's pooled producer is a self-tax on Kreechank's Bug Fix. The foe-facing producer is a Rare-or-better modifier. Meme's profile names Staggered. Meme has no chemistry, and the only Meme primary is Ghost.
- Immovable is in Blockwyrm's pool. Across the priority grid it was cast 0 times. The wild CPU picks the damaging move. That is D-29, not a missing producer.

**Candy only. A producer exists. A learn pool does not.** Glitched Mind, FUD, 51% Attacked, MEV Extracted, Bot Swarm, Encrypted Seal, Burned Tokens, Gas Spike, Thread Lock, Broadcast, Yield, Surging's move, Damage Intercept, Sear Field. Bot's three profile keys are this whole set. Gas Spike left Balloom when `gas_cloud` stayed the flagship. A Mythic `fuel_surge` cannot sit beside an Epic signature without becoming the signature.

**Profile key with no on-type learn producer.** Node: HODLed, Immovable. Gas: Gas Spike, MEV. Block: HODLed, 51% Attacked. Encrypted: Encrypted Seal, MEV. Burned: Burned Tokens, FUD. Frozen: Frozen Assets, HODLed. Mined: FOMO. Staked: Yield. Bot: Bot Swarm, MEV, Thread Lock. Glitched: Glitched Mind, Exploit Mark. Meme: Staggered, Surging. Shard and Forked are covered by their signatures. Compressed's profile cell is empty, and Discount is the signature.

Giving each of those a learn-pool slot means replacing a move in a band that already passes. That is a larger change than this round's evidence supports. Candy is the home master V3 already chose for new tools, and D-13 keeps Kitsauto's five.

**Dormant chemistry.** Leaked, Defueled, FOMO, Siphoned, Dusted, Corroded, Cascade Failure, Isolated, Firewall. The matrix asset still stores old ids. `TryGetSignature` replaces them. `TypeChemistryMatrixSO.cs:283`.

**Deprecated, and the seven dead enum names.** No producer. Last resort would be deleting them. That is a question.

**Duplicates.** MEV is a longer Drained (two regens versus one) wearing a drain sentence. Yield is Pumped's General twin. Exposed and Exploit Mark share one damage read. Bot Swarm and `debuff_script` are the same Atk/Def pair, one timed and one permanent.

**Consumer-less, or the consumer cannot see it.**

- Dormant rows have bodies and no apply, so their consumers never run. Defueled would be the chemistry strip. Rest already cleanses the most recent debuff, chemistry included. `CombatResolver.cs:1606`.
- Backlash is deprecated and applies nothing.
- `script_loop` hits harder into a debuffed foe and was cast 0 times, because Kitsauto's other hits are better.
- Burned Tokens' heal runs for Kindled and for Rugged. Cinislug learns Kindling and does not learn `deflation_mark`, so the heal does not meet the burn unless someone candies the mark.

**Single-type.** Most candy statuses have one typed move. MEV, 51% Attacked, Gas Spike, Thread Lock, Sear Field, Glitched Mind, FUD, Encrypted Seal, and Burned Tokens are each a single type. Yield has a typeless move plus Mined and Staked moves, all candy. Broadcast is the typeless Rare, which is the band that should sit near a typed Common. Damage Intercept has a typeless move and a Node move.

## (e) Sim results

Instrument. Package N is on: raw HP, half taper, 3% HP picks, Core heals, DUR retier present and unused on the C0 / C2 / late builds. 17 playable species, mirrors excluded, 272 ordered pairs. One action per active. Damage is roll 0.925, no separate crit, STAB off, signature chemistry, riders on. The published baseline is `m.fight` with no priority block. Proposal arms resolve by priority, then Speed, then team, then slot, because a priority jab changes who is hit before a status ticks. A gated cell fails when its turn-2 KO count rises above that arm's control, or its mean length drops by more than 0.02 turns. Gated cells are mid and late, 1v1 and 2v2. Early is reported. Stall is a median past 7 or a past-7 share of at least 0.08. Nothing here trips it. The hottest past-7 share in the proposal arms is 0.0257.

The model does not swap, so Frozen Assets changes no KO. Hit chance in the shared clock reads the attacker's evasion stage, so Dusted's evasion half is not in the fight number. The speed half is. The greedy chooser never casts a power-0 utility.

### Baseline

| Format | Band | Turn-2 KOs | Published | Mean | Share still going at turn 3 | Share still going at turn 4 |
|---|---|---:|---:|---:|---:|---:|
| 1v1 | early | 104/272 | 104 | 2.912 | 0.618 | 0.206 |
| 1v1 | mid | 90/272 | 90 | 3.147 | 0.669 | 0.294 |
| 1v1 | late | 52/272 | 52 | 3.647 | 0.809 | 0.485 |
| 2v2 | early | 240/272 | 240 | 1.794 | 0.118 | 0.007 |
| 2v2 | mid | 232/272 | 232 | 1.860 | 0.147 | 0.022 |
| 2v2 | late | 202/272 | 202 | 2.118 | 0.257 | 0.037 |

Priority order, same kits, is slightly longer (1v1 mid 88/272, mean 3.169). It stays under the published ceiling. Proposal deltas below are against this priority clock, or against the paired control named in the row.

`yield_spike` was cast 554 times, `cipher_shot` 514, `partition_shot` 398, `stake_strike` 0. The signature hit is what Hopoch throws, and HODLed is on it.

### D-02 by proposal

| Arm | What it is | 1v1 mid | 1v1 late | 2v2 mid | 2v2 late | Gate |
|---|---|---|---|---|---|---|
| HODL2 | `yield_spike` token duration 3 → 2 | 88/272, mean +0.000 | 52/272, +0.000 | 226/272, +0.000 | 200/272, +0.000 | Flat. Do not ship. The visible peak would fall to +1 |
| MEV text | Catalog and card only | 0 | 0 | 0 | 0 | Pass. No mechanical change |
| BOT_TIMED_OPEN | Team 0 spends turn 1 on Atk −1 / Def −1 that reverts | 53/272, mean +0.346 | 20/272, +0.412 | 221/272, +0.169 | 180/272, +0.202 | Pass. Lengthens |
| BOT_PERM_OPEN | Same opener, stages never revert | 53/272, mean +0.320 | 20/272, +0.382 | 221/272, +0.173 | 180/272, +0.202 | Pass versus baseline. Shorter than the timed opener by about 0.026 in 1v1 mid, which is the permanent stage outlasting the status |
| UTILITY_OPEN | Turn 1 spent, no debuff | 52/272, mean +0.327 | 25/272, +0.423 | 218/272, +0.184 | 177/272, +0.199 | Pass. The lost hit is the cost |
| BOTSWARM_FREE | Foe starts with the drop, nobody paid | 108/272, mean −0.147 | 54/272, −0.074 | 234/272, −0.132 | 203/272, −0.026 | Fail, 4 gated cells. Do not put Bot Swarm on a damaging move |
| HYPE_SURGE vs HYPE_OFF | Surging on the next hit, same power-52 move in every kit | 104 vs 108, mean +0.007 | 54 vs 56, +0.007 | 256 vs 256, +0.000 | 234 vs 238, +0.015 | Pass against the unpaired move |
| HYPE_OFF vs priority baseline | The power-52 move added to every kit, no Surging | 108 vs 88, mean −0.324 | 56 vs 52, −0.338 | 256 vs 226, −0.243 | 238 vs 200, −0.199 | Fail. This is why the move stays out of learn pools |
| HYPE_SURGE_RECHARGE | Surging plus recharge column 2, versus the move with no rider | mean longer on every gated cell, turn-2 counts down | | | | Pass, and it is a harsher cost than the rider needs |
| FOMO_FREE | Attacker starts with Atk +1 and the 6.25% self tick | 127/272, mean −0.430 | 79/272, −0.482 | 253/272, −0.261 | 230/272, −0.217 | Fail, 4 gated cells |
| DUSTED_FREE | Foe starts at Speed −3 for 2 turns | 88/272, mean −0.011 | 51/272, +0.022 | 229/272, −0.015 | 204/272, −0.018 | Fail, 2v2 mid (+3) and 2v2 late (+4) |

Seed spread on the mid gate, 12 arms (4 rolls × HODL2, HYPE_SURGE, BOT_TIMED_OPEN): **0 failed.** HODL2 stayed mean +0.000 on every roll. HYPE_SURGE's largest mid mean move was +0.029 (roll ×1.03, 1v1), which is a longer fight. BOT_TIMED_OPEN lengthened on every roll.

The proposals that ship are the MEV sentence, the `debuff_script` retarget, and Surging on `hype_train` with no pool edit and no recharge. HODLed stays at duration 3. The dormant rows stay unproduced. None of those three moves is in a learn pool, so the learn-pool clock does not move. The MEV edit is text. The Surging rider was measured on a kit that already had the power-52 hit, and that paired comparison passes.

## (f) Paste-ready handoff

PROPOSAL. Data only. No learn-pool membership edits. No new move ids.

`Docs/Specs/Combat/Data/Moves.csv`

- `mev_extract` description becomes: "The foe's next two turn-start regens are +1 instead of +2. You do not gain that AP." Status token stays `MEVExtracted:2:1.0:`.
- `debuff_script`: clear `StageChanges`. Set `StatusEffects` to `BotSwarm:1:1.0:`. Description becomes: "Foe loses Atk and Def. It holds through this turn and expires at the end of the next turn."
- `hype_train`: set `StatusEffects` to `Surging:1:1.0:Self`. Description becomes: "Heavy ranged hit. Your next damaging move deals 25% more, then this is used up."
- `bot_swarm` stays Epic, all foes, `BotSwarm:1:1.0:`. Description can stay "for 1 turn." The hold rule is what makes 1 turn reach the next action.

`Docs/Specs/Combat/Data/Statuses.csv`

- `MEVExtracted` effect summary becomes: "Next two turn-start regens are reduced by 1."
- `HODLed` stays duration 3 and the summary stays "max +2".

`StatusId.cs` comment on `MEVExtracted`: "Regen cut, 1 AP, for its duration. The attacker gains none." Comment only.

Assets to reimport with those rows: `Move_mev_extract`, `Move_debuff_script`, `Move_hype_train`, `StatusDef_MEVExtracted`. `Move_yield_spike` stays duration 3. `Move_bot_swarm` stays duration 1.

Do not add `BotSwarm` to `script_loop` or any other damaging row. The free-drop arm fails the gate. Do not insert `mev_extract`, `bot_swarm`, `debuff_script`, `hype_train`, `fuel_surge`, `lock_assets`, `crash_routine`, `thread_lock`, or a Yield move into a species list.

## (g) Questions only Cronus can answer

1. Keep the nine dormant chemistry rows in the catalog with no producer, or delete them? **Default:** keep them, author nothing. A free FOMO or Dusted shortens fights.
2. Delete the seventeen deprecated rows, or the seven enum-only names? **Default:** leave the enum values so old assets still deserialize. Do not author producers. Rekt, Offline, Relay, Unsealed, and Amplified stay cut.
3. Is Candy the long-term home for Bot Swarm, MEV, Thread Lock, Gas Spike, FUD, Burned Tokens, Encrypted Seal, Glitched Mind, Yield, Sear Field, Broadcast, 51% Attacked, and Damage Intercept? **Default:** yes. Every current pool already passes the band, and Kitsauto's five stays as decided.
4. FUD is Burned's profile key and Encrypted's only move of that name. Retype the move, or fix the profile sentence? **Default:** leave `verification_lock` Encrypted. The profile cell is the stale line.
5. Marrowhead's Shard flagship is the Frozen Assets players actually learn. Should `lock_assets` stay Candy? **Default:** yes. Do not open Gilarime's band.
6. Ghost is the only Meme primary and has 0 HP. Is entanglement the way a living fighter equips `hype_train` after Surging is added? **Default:** yes. Do not put the move on Balloom or any other learn list.
7. Glitched Mind is a 50% mis-act on an unpooled Legendary, and Exposed is the signature. Add a mis-act to Kreechank? **Default:** no. The pool's Glitched status is the self Staggered on Bug Fix, and Exposed already punishes the type's advantage hits.
8. Yield's three moves are candy, and Pumped already grants the same +1 AP from Node and Mined advantage. Put Yield on a pooled Staked move? **Default:** no. An extra AP source is the kind of change the fight-length rule gates, and Hopoch's signature is already HODLed.
9. `debuff_script`'s permanent stages are the stronger candy button, and the timed status is the one that matches the Epic. Is the rarity fix worth making the Common expire? **Default:** yes. The paid opener lengthens either way. The permanent stage is what lets a Common outlive an Epic.
10. Burned Tokens heals both Kindled and Rugged, and the summary names Kindled only. Narrow the heal, or fix the sentence? **Default:** fix the sentence to "Kindled and Burn ticks heal the applier." Leave `deflation_mark` unpooled so Cinislug's Kindling does not gain a free heal in the learn kit.

## Sources

Snapshot root used by both scripts. Check ids are the PASS lines. Fight numbers are the SIMLINE rows.

- `Docs/Specs/Combat/Data/Statuses.csv`, `Moves.csv`, `SpeciesMovePools.csv`
- `Docs/Specs/Combat/COMBAT_TypeProfiles.md` key-status column
- `Assets/Scripts/Combat/Runtime/Data/StatusId.cs`, `StatusInstance.cs`
- `Assets/Scripts/Combat/Runtime/Engine/StatusClock.cs`, `StatusProcessor.cs`, `CombatResolver.cs`, `DamageCalculator.cs`
- `Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs`
- `Assets/Data/Combat/StatusDef/StatusDef_*.asset`, `Assets/Data/Combat/Moves/Move_yield_spike.asset`, `Move_bot_swarm.asset`
- `Assets/Data/Combat/ChainlingSpecies/*.asset`, `ProgressionConfig_Default.asset`, `CombatResolverConfig_Default.asset`
- `Docs/Combat/COMBAT_ISSUES_MASTER_V3.md` for the settled decisions this round does not reopen
- `Docs/Combat/Design/STATUS_PRODUCER_GAPS_ANALYSIS.md`, `STATUS_ECONOMY_AND_PRODUCER_GAPS_V2.md`, `PASSIVES_AND_STATUSES_V4_ANALYSIS.md` as the prior rounds, not as the live numbers
- `_plans/learn_pool_rarity_6d7ff36f.plan.md` as the band constraint. The snapshot's pools are the membership this round measured
