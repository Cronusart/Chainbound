# Type matchups and chemistry — v5

**PROPOSAL** except where a line cites a decision already in the master. Docs only. No repo file was edited. No branch, no commit, no pull request.

Source of truth: the snapshot `chainbound_combat_snapshot_slim_20261104_0217` (local tree, 2026-11-04 about 2:17 AM CST, uncommitted work included). The repo checkout was not used. `Docs/GameTheory/` was not read.

`type_chemistry_v5_check.py` re-verifies every current-code claim. `type_chemistry_v5_sim.py` wrote every fight number. The fight clock is the package-N clock (`hp_no_caps_sim` on `passives_statuses_v4_sim`): expected damage, roll 0.925, no crit, one action per active, signature chemistry. Jitter seeds are `20261104` through `20261107`, ±3% on each hit. The drain clock adds the learned pool tools (Memory Leak, Transaction Tax, Ember Wall), a priority block, and the same riders.

Check tally: **57 PASS / 0 FAIL / 57 checked.**

## (a) Headline

The 57-arrow chart is still the role table under package N, and the learned drain kit makes fights longer. The reproduced N by-turn-2 counts match the published ceiling on all six cells. Equal-stat wins on that same N body are Burned 16/26, Shard 15/26, the net-zero types 13/26, Compressed 12/26, and Block and Staked 11/26. Species win rates sit on top of that chart and move when a kit spends the turn on a drain.

Two advantage cells still store Backlash. They deal ×1.2 and apply no signature. Putting the attacker's signature on those two cells raises 2v2 mid from 232/272 to 234/272 and 2v2 late from 202/272 to 204/272. That fails D-02. They stay retired.

Drained, at one regen cut or at two, does not move a gated KO count. The denial package (Fee Collector on the two Gas species, plus Packet Skim and Automated Pressure on Kitsauto) drops Bot's mid 1v1 win from 12/16 to 0/16 and the mean from 3.6875 turns to 8.5625. The learned multi-hit kit is the Bot that wins. The skim is the button that stalls.

Top recommendations, each a **PROPOSAL**:

1. Leave the 57 arrows and the thirteen signature words. Species rates are kits. The equal-stat row is the chart.
2. Leave the two Backlash cells retired (Burned into Bot, Bot into Mined). Restoring the signature on them fails the 2v2 gate by two fights in mid and two in late.
3. Leave Drained at one regen cut. Do not put `packet_skim` or `automated_pressure` on Kitsauto. Duration 2 is flat on the gate. The denial package, which also puts Fee Collector on Deghoul and Balloom, is the stall (Bot 0/16, mean 8.5625).
4. Leave Transaction Tax and Ember Wall as turns that are not hits. On the pool-drain clock, 1v1 mid falls from 90/272 to 62/272 and the mean rises from 3.15 to 3.60. Gas's win falls from 7/32 to 4/32. Burned's falls from 9/16 to 5/16. That length is the D-02 direction. A damage rider would spend it.
5. Leave Node's ally Pumped, and leave the words whose mute moves the gate by zero: Anchored, Slowed, Splinter, Drip, Discount, Exposed, and Mined's self Pumped. Node's ally gift is the one reaction that shortens every gated cell, and the full signature clock is the ceiling. Forked stays the spreader. Live Splinter focus is +0 on every cell.

## (b) Verification

```text
CB_SNAP=/tmp/cb_snap python3 type_chemistry_v5_check.py
CB_SNAP=/tmp/cb_snap python3 type_chemistry_v5_sim.py
```

**Tally: 57 PASS / 0 FAIL / 57 claims.**

| Id | What it locks |
|---|---|
| C01 | Fourteen types, Meme = 14 |
| C02–C06 | 57 cells, no Meme cell, no self cell, no mutual, two Backlash cells (Burned→Bot, Bot→Mined) |
| C07–C09 | Advantage ×1.2, resist ×0.8, STAB off, chain marks off |
| C10–C12 | Thirteen signatures, Meme has none, Backlash returns retired, the fight writes the signature |
| C13–C18 | Typeless inherits the primary type, Exposed is the ×1.15 body, chemistry resolves before damage, Shattered chips inside that resolve, Splinter is +15% on the picked foe of a spread |
| C19–C23 | End-step passives then status ticks, recharge ticks on the bench, Drained cuts regen by 1 from a base of 2 |
| C24–C32 | HP pick 3%, cycle auto 5%, Keyper 102→120, Blockwyrm 168→192, Ghost is the only Meme primary at 0 HP, every secondary type is 0, DUR reads the raw base with no 50% clamp, tiers 3–4 / 4–6 / 6–9 / 9–12 / 12–16 |
| C33–C43 | 214 moves. The decided spark, drill, Lossless Spark, Trickle Charge, Backtrace, Double-Spend Guard, and Keepalive rows are absent. Leak, Tax, Ember Wall, Packet Skim, Automated Pressure, and Fee Collector are the rows they already are. A 0 AP move still costs 1 under Taxed. There is no 0-AP start flag |
| C44–C47 | Kitsauto's five is unchanged and contains no drain. Pool drains are Leak, Tax, and Ember Wall. Every wild and starter pool passes the learn-pool band |
| C48–C52 | 61 statuses. Catalog Drained is 1, Rugged's fraction is 0.0625. The learn-pool plan bars new move definitions. Six support rows are blank and already have jobs |
| C53–C57 | Kitsauto's Bot-typed hits are `multi_thread_shot`, `script_loop`, and `blade_flurry`. `recursive_backup` and `self_repair_protocol` are already heals. `debuff_script` is a permanent stage. `gas_cloud` is a 0-power accuracy stage |

Held items D-16, D-20, D-25, D-26, and D-32 are not on this clock. No proposal here equips one.

## (c) Type chart and chemistry inventory

Fourteen types. A cell in `TypeChemistryMatrix.asset` is Advantage and deals ×1.2. The reverse of a cell, with no cell of its own, is a resist and deals ×0.8. Anything else, including Meme, is ×1.0. [C02] [C03] [C07]

The live resolver keeps the arrow, retires a Backlash cell, and otherwise writes the attacker's one signature. There is no mode field left to flip. Meme has no signature. [C10] [C11] [C12]

Trigger: a damaging hit whose attack type has an advantage cell into the defender. Chemistry runs before damage, so Shattered's chip and Def drop, and Exposed's ×1.15, are on the granting hit. End-step passives run, then status ticks. Recharge ticks on the bench. Drained cuts the next regen and does not also drain at the end step. [C15] [C16] [C19] [C20] [C21]

STAB is off. Chain marks are off. A typeless move still inherits the attacker's primary type. [C08] [C09] [C13]

| Type | Beats | Weak to | Net | Off avg | Taken avg | Signature |
| --- | --- | --- | ---: | ---: | ---: | --- |
| Node | Frozen, Forked, Mined, Compressed | Gas, Bot, Glitched, Shard | 0 | 1.000 | 1.000 | Pumped, ally, 1 |
| Gas | Node, Block, Staked, Bot | Encrypted, Burned, Frozen, Mined | 0 | 1.000 | 1.000 | Taxed, foe, 1 |
| Block | Burned, Forked, Shard | Gas, Mined, Compressed, Bot, Glitched | −2 | 0.971 | 1.029 | Anchored, foe, 1 |
| Encrypted | Gas, Burned, Frozen, Bot | Mined, Compressed, Glitched, Shard | 0 | 1.000 | 1.000 | Jammed, foe, 1 |
| Burned | Gas, Frozen, Mined, Staked, Compressed, Bot, Shard | Block, Encrypted, Forked, Glitched | +3 | 1.043 | 0.957 | Rugged, foe, 2 |
| Frozen | Gas, Staked, Bot, Glitched, Shard | Node, Encrypted, Burned, Mined, Compressed | 0 | 1.000 | 1.000 | Slowed, foe, 1 |
| Forked | Burned, Mined, Bot, Glitched | Node, Block, Staked, Shard | 0 | 1.000 | 1.000 | Splinter, self, 1 |
| Mined | Gas, Block, Encrypted, Frozen, Staked | Node, Burned, Forked, Bot, Shard | 0 | 1.000 | 1.000 | Pumped, self, 1 |
| Staked | Forked, Compressed, Shard | Gas, Burned, Frozen, Mined, Bot | −2 | 0.971 | 1.029 | Drip, self, 2 |
| Compressed | Block, Encrypted, Frozen | Node, Burned, Staked, Shard | −1 | 0.986 | 1.014 | Discount, self, 1 |
| Bot | Node, Block, Mined, Staked, Glitched | Gas, Encrypted, Burned, Frozen, Forked | 0 | 1.000 | 1.000 | Drained, foe, 1 |
| Glitched | Node, Block, Encrypted, Burned | Frozen, Forked, Bot, Shard | 0 | 1.000 | 1.000 | Exposed, foe, 1 |
| Shard | Node, Encrypted, Forked, Mined, Compressed, Glitched | Block, Burned, Frozen, Staked | +2 | 1.029 | 0.971 | Shattered, foe, 1 |
| Meme | none | none | 0 | 1.000 | 1.000 | none |

Off avg and taken avg include the type against itself as ×1.0. Burned→Bot and Bot→Mined are the two Backlash cells. They are in the arrow counts above and they apply no status. [C06] [C11]

Signature duration in the table is the override the fight uses. The catalog default is longer for Pumped (3), Rugged (3), and Drip (3). Drained's catalog duration is already 1. Rugged's catalog fraction is 0.0625 of max HP. [C49] [C50]

### What each type can actually do

Pool membership is the learn list plus the exclusive and the flagship. Candy is a move that exists and is on no learn list. The band check is clean. [C47]

| Type | Species on the clock | Learned shape | Drain in the pool | Damaging 1 AP in the pool | Signature lands when |
| --- | --- | --- | --- | --- | --- |
| Node | Validape | Hammer Sync, heals, Uplink | no | no | a Node hit is advantage; Pumped goes to the ally, or to the attacker if alone |
| Gas | Deghoul, Balloom | Tax is Deghoul's flagship. Balloom's flagship is Gas Cloud, power 0 | Transaction Tax on Deghoul. Fee Collector is candy | no | a Gas hit is advantage. Taxed is the next move's +1 cost |
| Block | Blockwyrm | Ledger, Bulwark Blow, Immovable Stance | no | no | a Block hit is advantage; Anchored forces the next damaging move to one target |
| Encrypted | Keyper | Memory Leak is the flagship | Memory Leak, recharge 2, lands next turn start | no | an Encrypted hit is advantage; Jammed is Accuracy −1 |
| Burned | Cinislug | Ember Wall is the flagship, Kindling, Cinder Burst | Ember Wall, priority, 50% melee block, 1 AP back | no | a Burned hit is advantage, except Burned→Bot, which is the retired cell |
| Frozen | Gilarime | Cryo Ray, frost shots, Ice Wall | no | no | a Frozen hit is advantage; Slowed is Speed −2 |
| Forked | Forkrook | Fork Split and three spreads, plus Chain Fork | no | Rapid Strike is candy, priority, and not in the pool | a Forked hit is advantage; Splinter waits for a spread |
| Mined | Minefolk, Kodiax | Deep Reap, Ore Strike, Deep Dig | no | no | a Mined hit is advantage, except Bot→Mined is the other retired cell when Bot is the attacker |
| Staked | Hopoch, Rattlestake | Yield Spike, AP Reserve, Quick Jab on Rattlestake | no | Quick Jab, typeless, priority, on Rattlestake | a Staked hit is advantage; Drip heals 6% of Core |
| Compressed | Humpacked | Streamlined Flow, Lean Hit | no | Lean Hit, power 25, Rare | a Compressed hit is advantage; Discount cuts the next cost by 1 |
| Bot | Kitsauto | Fox Feint plus three Bot hits and a typeless Uncommon | no. Packet Skim and Automated Pressure are candy | no | a Bot hit is advantage, except Bot→Mined |
| Glitched | Kreechank | Bug Payoff and the glitch utilities | no | no | a Glitched hit is advantage; Exposed is ×1.15 |
| Shard | Crackett, Marrowhead | Partition, seams, Isolation Tool. Crackett also has Quick Jab | no | Quick Jab on Crackett | a Shard hit is advantage; Shattered chips 8% of current HP and drops Def |
| Meme | Ghost, 0 HP, off the clock | no learn row | no | no | never |

`recursive_backup` (heal 20% of Core below 50% HP) and `self_repair_protocol` (heal 15% of Core) are Bot utilities with a payload, and they are not in Kitsauto. There is no blank damaging stub to turn into a spark. [C52] [C54] [C55] [C33]

## (d) Over-tuned, under-tuned, identity

A reaction is judged by the mute: the same N clock with that one signature removed and the arrow left in place. A negative gated delta means the status was adding turn-2 KOs. The equal-stat row is one power-46, 2 AP, accuracy-100 hit, both directions, package N, mid, signature on. 12 of those 182 ordered fights end by turn 2, so this row is the longer body, and the ranking still matches the role table.

| Reaction | Gated KO delta when removed (1v1 mid, 1v1 late, 2v2 mid, 2v2 late) | Own 1v1 mid win, with → without | Class |
| --- | --- | ---: | --- |
| Node Pumped, ally | −4, −4, −4, −6 | 0.625 → 0.562 | Fine, and it is the length lever. Inside the ceiling |
| Shattered | −6, −10, 0, 0 | 0.719 → 0.719 | Fine on who wins. It shortens 1v1 only |
| Rugged | −2, 0, −2, −4 | 0.562 → 0.438 | Fine. Burned's win uses it. Inside the ceiling |
| Taxed | +2, 0, +4, +4 | 0.219 → 0.219 | Fine. The surcharge lengthens the race |
| Jammed | 0, 0, 0, +2 | 0.375 → 0.312 | Fine. One late 2v2 cell |
| Anchored, Slowed, Splinter, Drip, Discount, Exposed, Mined Pumped, Drained | 0, 0, 0, 0 | Drained stays 0.688. Mined 0.594 → 0.562. The others do not move their own win, except where the table already shows a zero | Identity words. They do not set the fight length |

**Fine matchups.** Burned and Shard are the wide arrows, and they win the equal-stat row at 16/26 and 15/26. Block and Staked are the narrow arrows, and they win it at 11/26. Compressed is 12/26. Every net-zero type, including Meme on this synthetic body, is 13/26. That is the chart the role table asked for.

**Kit rates, which are not the chart.** On the N clock, mid 1v1, Block and Frozen win 13/16, Shard 23/32, Bot 11/16, Node 10/16, Mined 19/32, Burned and Glitched 9/16, Staked 14/32, Encrypted 6/16, Gas 7/32, Compressed 2/16, Forked 0/16. Frozen's Slowed mute is zero, so the 13/16 is Cryo Ray and the frost shots. Block's Anchored mute is zero, so the 13/16 is the ledger and Bulwark Blow. Forked's Splinter mute is zero, and Forked is 1/16 in 2v2 mid. The spreader's 1v1 is the low spread powers. Live focus, which puts +15% on the picked foe of a real spread and does not splash a single-target move at 0.65, leaves every cell at the N count and moves Forked's 2v2 mid win from 1/16 to 2/16.

**Under the drain kit the tempo types pay for the turn.** Pool Leak, Tax, and Ember Wall, with priority, move 1v1 mid from 90/272 to 62/272 and 2v2 mid from 232/272 to 196/272. Means rise from 3.15 to 3.60 and from 1.86 to 2.12. Priority alone is the small piece: 1v1 mid 88/272 and 2v2 mid 228/272, with 42 priority casts across the six cells. The rest of the length is the drain turn. Gas falls from 7/32 to 4/32 because Deghoul taxes instead of hitting, and Taxed applications across the six cells fall from 424 to 206. Burned falls from 9/16 to 5/16 because Ember Wall takes the early turns, and Rugged applications fall from 340 to 246. Encrypted stays 6/16. The Leak does not make Keyper the format. Bot rises from 11/16 to 12/16, because the other side is the one spending the turn.

**Identity.** Bot, Gas, and Encrypted each touch AP with a different word. Drained is a regen cut and, muted or extended to two turns, changes no gated KO and no Bot win. Taxed is a cost surcharge and it lengthens. Jammed is accuracy. The pool drains are a third thing, and only Gas and Encrypted learn one. Kitsauto's five has no `DrainAP` row. [C45] [C53]

Node and Mined both say Pumped. The ally gift is the reaction that shortens every gated cell. The self gift moves Mined's win by one game in 32 and moves the gate by zero. They are two recipients.

Meme has no cell, no signature, and no body on the clock. Ghost is the only Meme primary, at 0 HP. Every species has `secondaryType` 0. Nothing below depends on a second type. [C03] [C10] [C27] [C28]

The two retired cells are the inconsistency in the chart: every other advantage applies the signature, and these two apply nothing. Filling them in is the change that fails the gate, so the inconsistency stays. See (e).

## (e) Sim results

Seventeen playable species, mirrors excluded, 272 ordered pairs. Cofi and Ghost are off the clock. One action per living active. A fight ends on the first KO, cap 12. The N clock orders by Speed, then team, then slot. The drain clock orders a priority block first, then Speed, then team, then slot. Riders on moves that carry a stage or a status are applied; the N grid counted 3320 such casts and the drain grid 3397.

### D-02 gate, signature chemistry, package N

The reproduced counts match the published ceiling on every cell. Mid and late are the gate. Early is reported.

| Format | Band | KOs by t2 | Share | Mean | Median | Past 7 | Published | Delta |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1v1 | early | 104/272 | 0.3824 | 2.9118 | 3.0 | 0.0000 | 104 | +0 |
| 1v1 | mid | 90/272 | 0.3309 | 3.1471 | 3.0 | 0.0074 | 90 | +0 |
| 1v1 | late | 52/272 | 0.1912 | 3.6471 | 3.0 | 0.0147 | 52 | +0 |
| 2v2 | early | 240/272 | 0.8824 | 1.7941 | 2.0 | 0.0000 | 240 | +0 |
| 2v2 | mid | 232/272 | 0.8529 | 1.8603 | 2.0 | 0.0000 | 232 | +0 |
| 2v2 | late | 202/272 | 0.7426 | 2.1176 | 2.0 | 0.0000 | 202 | +0 |

Neutral drops the arrow and the reaction. Damage-only keeps ×1.2 and ×0.8 and applies no status. On 1v1 mid the split is neutral 74, multipliers only 80, signature 90. On 1v1 late it is 16, 38, 52. The arrow and the statuses are both inside the ceiling, because the ceiling was measured with both on.

Twelve mid 1v1 pairs end at least two turns earlier with signature chemistry than on a neutral chart. The longest of those are two turns: Crackett into Humpacked, Crackett into Validape, Forkrook into Validape, Humpacked into Crackett, Humpacked into Validape, and the same pairs the other way where the table lists them. The grid total is the gate, and it matches.

### Drain kit, priority, and the denial sensitivity

| Clock | 1v1 early | 1v1 mid | 1v1 late | 2v2 early | 2v2 mid | 2v2 late |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| N signature | 104 | 90 | 52 | 240 | 232 | 202 |
| Priority, no pool drain | 98 | 88 | 52 | 240 | 228 | 202 |
| Pool Leak, Tax, Ember Wall | 72 | 62 | 32 | 206 | 196 | 162 |
| Those three plus Fee Collector, Packet Skim, Automated Pressure | 70 | 62 | 32 | 182 | 170 | 144 |

Means on the pool-drain clock: 1v1 3.3897 / 3.5956 / 4.1691, 2v2 2.0368 / 2.1176 / 2.4338. Every gated cell is under the published ceiling. On that clock, dropping the arrow as well (neutral) moves 1v1 mid from 62 to 48 and 1v1 late from 32 to 6. Damage-only, arrow and no status, is 50 and 20. 2v2 mid stays 196 with the arrow and no status, and 194 with neither. The statuses are still a 1v1 lengthener under the drains, and they are still inside the ceiling.

Bot on the denial sensitivity, mid 1v1: win 0.000, n 16, mean 8.5625. The picker takes the skim. That arm is not a ship candidate.

### D-02 by proposal

A gated cell fails when its by-turn-2 count is higher than the reproduced N count. The drain-clock column is the same arm measured with Leak, Tax, and Ember Wall on, and it is reported against the pool-drain baseline.

| Arm | What it changes | N gated deltas (1v1 mid, 1v1 late, 2v2 mid, 2v2 late) | Drain-clock deltas | Gate |
| --- | --- | --- | --- | --- |
| Baseline | The live signature chart | 0, 0, 0, 0 | — | Match |
| Focus | Live Splinter: +15% on the picked foe of a spread, no 0.65 splash | 0, 0, 0, 0 | 0, 0, 0, 0 | Pass. Forked 2v2 mid 1/16 → 2/16 on the N clock |
| Drained duration 2 | Bot's signature lasts through a second regen | 0, 0, 0, 0 | 0, 0, 0, 0 | Pass, and it does nothing. Do not ship |
| Rugged, no 12% reapply | The tick stays at 6% | −2, 0, −2, 0 | 0, 0, 0, 0 | Pass. Burned's mid win stays 0.562. Do not ship. The escalate is two 1v1 KOs and two 2v2 KOs |
| No typeless inheritance | A typeless hit stays neutral | −6, −4, −10, −10 | not re-run | Pass. This is the open v4 item. This round does not reopen it |
| Backlash cells apply the signature | Burned→Bot gains Rugged, Bot→Mined gains Drained | 0, 0, +2, +2 | 0, 0, 0, 0 | **Fail.** 2v2 mid 234/272, 2v2 late 204/272 |

### Seed spread

Four seeds, ±3% on every hit, keyed by fighter, move, and current HP. The unjittered N mid 1v1 count is 90. The four seeds land at 87, 92, 91, and 93. 2v2 late lands at 204, 203, 201, and 202 against 202. Drained duration 2 and live focus produce the same four seeds, because those arms do not move the unjittered grid. The noise band on this clock is about three 1v1 mid fights and two 2v2 late fights. The Backlash restore is +2 on both 2v2 gated cells with no jitter of its own. +2 sits on the edge of that 2v2 noise and it is in the failing direction on two cells at once, so it does not ship.

## (f) Paste-ready handoff

**PROPOSAL.** No `Moves.csv` row changes. No learn-pool edit. No matrix edit. The two arms that would have been data edits fail the brief: restoring the Backlash signatures fails D-02, and extending Drained does not change a fight.

Guard, if a later pass touches the matrix:

- Keep the cell Burned → Bot and the cell Bot → Mined as status Backlash (status id 118). `TryGetReaction` keeps returning `ChemistryRuleException.Retired` for those two, and it does not call `TryGetSignature` on them.
- Acceptance: the N clock stays 1v1 104/272, 90/272, 52/272 and 2v2 240/272, 232/272, 202/272. The restore arm in section (e) is the failure to avoid: 2v2 mid 234/272 and 2v2 late 204/272.
- Do not add `packet_skim` or `automated_pressure` to Kitsauto. The denial arm is Bot 0/16 and mean 8.56 in mid 1v1.
- Do not add a damaging payload to `transaction_tax` or `ember_wall`.
- Do not change `SignatureChemistryRules` durations. Drained stays 1. Rugged stays 2. Node's Pumped stays ally, 1. Mined's Pumped stays self, 1.
- `core_drill`, the six 1 AP spark ids, `lossless_spark`, `trickle_charge`, `backtrace`, `double_spend_guard`, and `keepalive` stay absent until their own decided pass lands them. This round does not add them.

## (g) Questions only Cronus can answer

| # | Question | Suggested default |
| --- | --- | --- |
| Q1 | Kitsauto wins 11/16 in mid 1v1 with a multi-hit kit, and Drained does not move that win. Is the learned Bot the hitter, with denial left in Candy? | Yes. Leave the five. Leave Drained at one regen cut. |
| Q2 | The two Backlash cells are advantage with no reaction. Restoring the signature fails 2v2 by two fights in mid and two in late. Leave them retired? | Yes. |
| Q3 | Deghoul and Cinislug win less when they spend the turn on Tax and Ember Wall, and the format gets longer. Add a hit to either card? | No. The length is the point of the drain turn. |
| Q4 | Node's ally Pumped is the reaction that shortens every gated cell, and the full clock matches the ceiling. Cut it? | No. Mined's self Pumped is a different recipient and does not move the gate. |
| Q5 | Forkrook is 0/16 in 1v1 and 1/16 in 2v2 mid, and live focus makes that 2/16 without moving the gate. Is that the spreader? | Yes. Do not raise a spread's power in this pass. |
| Q6 | Typeless inheritance is still on, and turning it off lengthens the base-kit clock (1v1 mid −6, 2v2 mid −10). Reopen that v4 edit here? | No. Leave the code line for the pass that owns the typeless sparks. |

## Check tally

**57 PASS / 0 FAIL / 57 checked.**
