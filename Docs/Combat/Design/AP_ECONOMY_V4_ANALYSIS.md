# AP economy v4

Analysis only. Nothing here is implemented. Items that are not already decided are **PROPOSAL**. No repo file was edited. No branch, no commit, no pull request. `Docs/GameTheory/` was not read.

Source of truth: the unzipped snapshot `chainbound_combat_snapshot_slim_20261105_0641` (local tree, 2026-11-05 about 6:41 AM CST). The repo checkout was not used for facts. Every number below is printed by `ap_economy_v4_check.py` or `ap_economy_v4_sim.py` (seed 20261105). Check ids are in square brackets.

## (a) Headline and top 5 PROPOSALs

The wild AP bar is not overflowing and it is not stuck at 0. On the package-N clock, selection averages 2.111 AP, the cap is never touched, and a living body enters selection at 0 AP on 0 of 11,560 looks. The by-turn-2 line is the published N baseline exactly: 1v1 104 / 90 / 52 and 2v2 240 / 232 / 202 out of 272. What D-11 fixed is the infinite lock. What it did not fix is the landing turn. Memory Leak still removes 2 after the +2 regen, so a body that spent down to 0 selects at 0 on every other turn (4 of 8, longest run 1). A 1 AP spark cannot be clicked on that turn. The old recharge-0 lock was 7 zeros in a row.

The decided counter that turns that turn into a click is Double-Spend Guard: the same landing leaves 1 AP, a spark fires, and the zero run drops to 0. If the regen was already cut to +1, the guard still leaves 0, because it allows the first 1 AP of drain. Lossless Spark is the click that still fires on that turn. Neither row exists yet. Giving Quick Shot to the 14 pools that have no damaging 1 AP move does not push a gated cell over N. It moves early 2v2 from 240 to 242, and that cell is not gated.

1. **PROPOSAL. Implement the decided Double-Spend Guard, and do not add a global drain cap.** On a clean Leak landing the guard cuts 2 to 1, so a spark is legal and the 8-turn spender records 0 zeros instead of 4. On the package-N clock with no denial click, the guard matches N on every cell. In a scripted world where Keyper and Deghoul actually click their denial, the guard moves 1v1 mid from 64/272 to 68/272, still 22 under the ceiling of 90. A Drained regen (+1) plus Leak still selects at 0 even with the guard.
2. **PROPOSAL. Leave the 1 AP sparks out of every learn pool, and do not retune the decided candy powers for this clock.** Quick Shot on the 14 gap bodies, Quick Shot on all 17, and the full candy roster including Core Drill all keep gated by-turn-2 counts at or under N (1v1 mid and late stay 90 and 52; 2v2 mid and late are 230 and 202). Early 2v2 goes 240 to 242. The rarity band has 0 breaks.
3. **PROPOSAL. Gate Crystal Focus to a 0-AP start before the 0-cost Taxed exemption.** The row is 0 AP, heals 10% of Core HP, and has no active condition, while the sentence says "At 0 AP." Live cost math turns a 0-cost move into 1 under Taxed, so the exemption (cost stays 0) is not in the code. Shipping the exemption first makes that heal legal at 0 AP and under Tax.
4. **PROPOSAL. Score Memory Leak's armed window as a 2 AP removal, and do not teach Aggressive to click it.** Utility's payload list does not include `ArmUtilityWindow`, so Leak still takes the flat non-damage score. Aggressive divides by the printed AP and scores a 0-cost hit as 0. A scripted policy that always clicks Leak and Transaction Tax lengthens every cell (1v1 mid 90 to 64) and creates 224 zero-AP selections. That policy is not the wild CPU.
5. **PROPOSAL. Leave the cost-curve outliers where they are.** Cipher Burst is 0.833 of Common, Gas War (`volatile_shot`) is 0.664 of Uncommon, Chain Arc is 0.801 of Rare, Yield Spike is 1.321 of Legendary, and Bulwark Blow is 0.606 of Rare. Lean Hit's exposed Rare ratio is 2.146. No AP column edit.

## (b) Verification

Re-run from the snapshot root:

```
CB_SNAP=/tmp/cb_snap python3 ap_economy_v4_check.py
CB_SNAP=/tmp/cb_snap python3 ap_economy_v4_sim.py
```

Check tally: **87 PASS / 0 FAIL** (87 claims). The sim's one-fight match against the snapshot clock returned turn 5 and turn 5. `BASELINE_PUBLISHED_MATCH True`.

The damage clock is the snapshot's expected-damage clock (package N, roll 0.925, no crit, STAB off, one action per active). It is not the Unity resolver. The denial arms are a scripted click, not `AggressiveAI`. Leak's calendar uses the live recharge (authored 2, the cast turn's end tick consumes one). Seed 20261105. A ±3% damage jitter on 1v1 mid, seeds 20261105, 20261122, 20261139, 20261156, 20261173, spans 91 to 93 by-turn-2 KOs around the deterministic 90.

## (c) AP code map

Start, income, cap. `currentAP` is an unset int, so a new body starts at 0. `[C-START]` `ChainlingInstance.cs:95`. Regen is +2 minus a regen cut, and only the active slot is walked. `[C-AP-REGEN]` `CombatConstants.cs:10`. `[C-REGEN-CALL]` `StatusProcessor.cs:479`. `[C-REGEN-ACTIVE]` `CombatResolver.cs:463`. The asset agrees (`apPerTurn: 2`, `apCap: 10`). `[C-CFG]`. Gain clamps to the cap. `[C-GAIN-CAP]` `CombatApService.cs:82`. Clamp also floors at 0. `[C-CLAMP]` `ChainlingInstance.cs:569`. Thread Lock blocks Gain. `[C-THREADLOCK]` `CombatApService.cs:65`. Drained's card now matches the clock: next regen is reduced by 1, duration 1. `[C-DRAINED-CARD]`.

Spend and the 0-cost rule. A spend fails when `currentAP < cost`. `[C-SPEND-FAIL]` `CombatApService.cs:30`. Selection fails when the effective cost is greater than available AP, so a true 0-cost move is legal at 0 AP. `[C-ZERO-BLOCK]` `CombatActionEligibilityService.cs:61`. Taxed is added before that test, and a 0-cost move is not forced back to 0: `apCost <= 0` keeps `max(0, cost + surcharge)`. `[C-TAXED-ZERO]` `CombatActionEligibilityService.cs:379`. The decided exemption (every 0-cost move stays 0 and is never blocked) is not in this function. There is no `startedTurnAtZeroAp` flag. `[C-NO-ZERO-FLAG]`.

Drains. `Drain` subtracts and floors at 0. It has no per-turn cap and no guard. `[C-DRAIN-FLOOR]` `CombatApService.cs:107`. `[C-NO-GLOBAL-CAP]`. No `StealAP` row remains. `[C-NO-STEAL]`. Turn start order is regen, then turn-start triggers (where Memory Leak's window lands), then Fee Collector, then the block snapshot. `[C-FEE-AFTER]` `CombatResolver.cs:491`, inside `ProcessPreSelectionTurnStart` at lines 485–492. Fee Collector fires only if the foe's AP is strictly higher, and a tie goes to the faster foe. `[C-FEE-GATE]` `CombatResolver.cs:7278`. `[C-FEE-TIE]` `CombatResolver.cs:7310`. The card text matches. The utility cell is empty; the effect is the method. `[C-FEE-TEXT]` `Moves.csv:75`. It is in no pool. `[C-FEE-OUT]`.

Automated Pressure drains 1 on `OnTargeted`, the first foe to target the holder. `[C-PRESSURE-TRIG]` `Moves.csv:163`. `[C-ONTARGET]` `CombatResolver.cs:4455`. It is in no pool. `[C-PRESSURE-OUT]`.

Memory Leak costs 2, arms `OwnerTurnStart` for −2, recharge 2, and the description says "1-turn recharge." `[C-LEAK]` `Moves.csv:95`. Keyper is the only pool. `[C-LEAK-POOL]`. Transaction Tax is `DrainAP:1`, not a steal. `[C-TAX]` `Moves.csv:71`. Deghoul is the only pool. `[C-TAX-POOL]`.

Recharge and swap. Recharge ticks on the bench. `[C-BENCH-TICK]` `StatusProcessor.cs:320`, called at `CombatResolver.cs:583`. `[C-BENCH-CALL]`. A voluntary swap copies the outgoing body's current AP onto the incoming body. `[C-SWAP-SLOT]` `CombatResolver.cs:7114` (the comment at 7106 calls it slot continuity). The same copy is used when a removed active is replaced from the bench. `[C-SWAP]` `TeamState.cs:220`. The bench does not regen, so the copy is whatever the slot held at the swap.

Other decided rows that are in the data and in no pool unless noted. Low AP Burst is `GainAP:1` gated by `APAtMost:1`. `[C-BURST]` `Moves.csv:57`. `[C-BURST-OUT]`. AP Router costs 1, transfers 2, recharge 2. `[C-ROUTER]` `Moves.csv:63`. `[C-ROUTER-OUT]`. Defensive Reflex is 20% mitigation plus `NextMoveAPSurcharge:1` on the foe, with no self `DrainAP`. `[C-REFLEX]` `Moves.csv:49`. `[C-REFLEX-OUT]`. Cryo Ray is 3 AP, power 80, Speed −2 at 100%. `[C-CRYO]` `Moves.csv:203`. Deep Dig is 4 AP, power 72, self Melee Def +1. `[C-DIG]` `Moves.csv:136`. Bulwark Blow is 3 AP, power 50, strikes with Melee Def. `[C-BULWARK]` `Moves.csv:209`. AP Boost, Fuel Surge, and AP Reserve are the other 0-AP actives; only AP Reserve is pooled (Rattlestake). `[C-BOOST]` `[C-RESERVE]` `[C-BOOST-OUT]` `[C-FUEL-OUT]` `[C-RESERVE-IN]`.

Crystal Focus is the row that does not match its sentence. It is 0 AP, heal 10, no active condition, empty utility, and the description says "At 0 AP heal 10% of Core HP and gain Speed +1." `[C-FOCUS-UNGATED]` `Moves.csv:116`. Nothing in the runtime scripts names the move. It is in no pool. `[C-FOCUS-OUT]`. A cast that resolves a heal percent will heal. The 0-AP gate is not data.

AI. Aggressive scores a damaging move as printed damage per `apCost`, times 10, plus 50 if the estimate kills, and scores anything else at 0.1. A 0-cost damaging move scores 0. It never calls the block-bank helper. `[C-AGG-DPA]` `AIHelpers.cs:269`. `[C-AGG-ZERO-DPA]` `AIHelpers.cs:259`. `[C-AGG-01]` `AggressiveAI.cs:66`. `[C-AGG-NOBANK]`. The block bank still requires mitigation above 50% and a cost above the +2 income. `[C-BANK-BLOCK]` `AIHelpers.cs:325`. Utility scores `DrainAP`, `GainAP`, `StealAP`, `TransferAP`, `BankAPUntilNextTurn`, and a foe Tax. It does not score `ArmUtilityWindow`, which is how Memory Leak removes AP. `[C-UTIL-DRAIN]` `[C-UTIL-NO-ARM]`.

STAB is off. `[C-STAB]`. The chemistry matrix has 57 advantage cells and no Meme cell. `[C-CELLS]` `[C-MEME]`. Cycle HP pick in the constants is already 3% of base. `[C-PICK-HP]` `CombatConstants.cs:61`. The mid median board under N is 157 HP. `[C-BOARD-MID]`.

The comment ceilings still disagree with the catalog. Damaging max is written as 5 and utility max as 2. `[C-AP-DMG-MAX]` `[C-AP-UTIL-MAX]`. Non-passive costs are 0:4, 1:54, 2:89, 3:28, 4:8, 5:0, 6:1. The 6 is Grind Tax. Utility rows above 2 are Rally Cry, Hub Heal, Blockade, System Reset, Team Buffer, and Pack Rally. `[C-HIST]` `[C-CONST-GAP]`. 214 move rows, assets for the AP keys match the CSV. `[C-ROWS]` `[C-ASSET-AP]`.

## (d) Prior-finding status

| Id | Was | Status in this snapshot |
| --- | --- | --- |
| Tempo v3 E1 / AP-START | Start 0, +2, cap 10, bench does not regen | Still true. `[C-START]` `[C-AP-REGEN]` `[C-AP-CAP]` `[C-REGEN-ACTIVE]` |
| E8 bench recharge | Fixed in v3 | Still fixed. `[C-BENCH-TICK]` |
| E9 no drain cap | Open | Still open as a global rule, and that is the decision. Holder guards are not built. `[C-NO-GLOBAL-CAP]` `[C-WP8-ABSENT]` |
| D1 Memory Leak lock | Recharge 0, passer stuck, spender stuck | **Fixed as an infinite lock.** Recharge 2, player-facing wait 1. A spender is still at 0 on the landing turn, longest run 1, not 7. `[C-LEAK]` sim `CAL` |
| D2 Tax steals | Deghoul banks the point | **Fixed.** Drain, not steal. No `StealAP` row. `[C-TAX]` `[C-NO-STEAL]` |
| D5 Kitsauto denial | Packet Skim left the pool | Still true, and D-13 decided to leave it. `[C-KITS]` `[C-SKIM-OUT]` |
| D7 Drained card | Card said end-step −1 | **Fixed.** Card says the next regen is cut by 1. `[C-DRAINED-CARD]` |
| V2-6 constant mismatch | Damaging ceiling 5, utility ceiling 2 | Still open as a comment. `[C-CONST-GAP]` |
| r55 outliers | Cipher 0.833, Gas War 0.664, Chain Arc 0.801, Yield 1.321, Bulwark 0.606 of Rare, Lean exposed 2.146 | **Still the same ratios.** `[C-OUTLIERS]` `[C-LEAN-EXPOSED]` `[C-BULWARK-RARE]` |
| r55 gap spark | Early 2v2 240 to 242, gated cells hold | **Reconfirmed** on this tree. See (e). |
| r55 empty support rows | Leave them | Not re-litigated. No empty damaging stub was required for this round. |
| r56 printed divisor | Aggressive divides by printed AP | Still true. `[C-AGG-DPA]` |
| r56 Leak scores +30 | `ArmUtilityWindow` not an AP payload | Still true. `[C-UTIL-NO-ARM]` |
| r56 do not add Pass | A Pass lookahead fails 2v2 | Not re-run. D-29 still matches the code. `[C-AGG-NOBANK]` |
| WP8 roster | Twelve candy rows absent | Still absent. `[C-WP8-ABSENT]` |
| D-08 engine exemption | 0-cost ignores Taxed | **Not built.** `[C-TAXED-ZERO]` |
| Crystal Focus gate | Decided, not in the row | **Not built, and the ungated heal is live data.** `[C-FOCUS-UNGATED]` |
| System Reset sentence | "skip your next action" vs recharge on that move only | Still open. `[C-RESET-TEXT]` `Moves.csv:94` |

Decided and present, so they are not open work: D-03/D-04 Fee Collector, D-05 OnTargeted, D-06 Reflex, D-11 Leak recharge, D-12 Tax drain, D-14 Router shape, D-19 Cryo, D-21 Deep Dig's Def +1, D-24 Bulwark, D-28 Low AP Burst's +1 AP. Held, and not simulated as a ship: D-16 partner borrow, D-20 Hammer Sync's partner AP, D-25 Heavy Overcharge, D-32 Fragile Shell.

New, relative to those docs:

- The landing turn of Leak is a 0-AP selection even after D-11. A spark does not cover it. The guard does, unless regen was cut to +1.
- The wild clock's 0-AP rate is 0. The live miss is 112 selections at exactly 1 AP, and all 112 pass.
- Four drains stacked onto a body that carried 4 AP end at 1 with no guard (0 if regen was cut). The guard stops the stack after the first 1.
- Lossless Spark on Humpacked, the only legal holder, casts 6 times in the denial grid and does not move a by-turn-2 count.

## (e) Issue catalogue

### The wild bar

Package N, greedy damage, no scripted denial. 17 species, 272 pairs, six cells.

| Cell | By turn 2 | Mean turns |
| --- | ---: | ---: |
| 1v1 early | 104/272 (0.3824) | 2.9118 |
| 1v1 mid | 90/272 (0.3309) | 3.1471 |
| 1v1 late | 52/272 (0.1912) | 3.6471 |
| 2v2 early | 240/272 (0.8824) | 1.7941 |
| 2v2 mid | 232/272 (0.8529) | 1.8603 |
| 2v2 late | 202/272 (0.7426) | 2.1176 |

Across those fights: 11,560 selections, mean AP 2.111, 0 at 0 AP, longest 0-AP run 0, 112 passes, 9,853 casts, 50 spark casts, mean spent 2.034, mean leftover 0.166, 0 regen lost to the cap. The AP histogram at selection is 1:112, 2:10534, 3:564, 4:254, 5:70, 6:20, 7:4, 8:2. The 112 passes are the 112 looks at exactly 1 AP. Nothing in this policy clicks Memory Leak or Transaction Tax, which matches Aggressive's 0.1 score on a non-damaging move. `[C-AGG-01]`

Learnable typed tempo-VPA medians on the mid board: 1 AP 25.67 (n=1, Lean Hit; Quick Jab is typeless and is not in that median), 2 AP 20.59 (n=20), 3 AP 19.03 (n=8), 4+ 23.01 (n=3). The 2 AP chip used as the tempo reference is 37.83. `[C-VPA-AP]` `[C-CHIP]`.

### Who can spark

Damaging 1 AP rows are Quick Jab (typeless, Common, power 16, Rattlestake and Crackett), Rapid Strike (Forked, Rare, power 24, no pool), and Lean Hit (Compressed, Rare, power 25, Humpacked). `[C-SPARKS-NOW]` `[C-RAPID-OUT]`. The other 14 playable pools have no damaging 1 AP move: Balloom, Blockwyrm, Cinislug, Deghoul, Forkrook, Gilarime, Hopoch, Keyper, Kitsauto, Kodiax, Kreechank, Marrowhead, Minefolk, Validape. `[C-SPARK-GAPS]`. Catalog types with no damaging 1 AP row include Node, Gas, Block, Encrypted, Frozen, Bot, Glitched, and Meme. `[C-SPARK-TYPES]`. The learn-pool band has 0 breaks, Ghost and Cofi are outside it, and every secondary type is 0. `[C-POOL-BAND]` `[C-DUAL]` `[C-PLAY]`. Putting a new spark into one of those 14 pools would spend the band. D-10 already kept them Candy-only.

### Leak, after the recharge

Selection AP is after regen and after the armed window. A passer with the live recharge selects at 2, 2, 4, 4, 6, 6, 8, 8 and is never at 0. Turn 3 is 4, which is the decided "leak-free regen" turn. A spender who pays 2 whenever they can selects at 0 on turns 2, 4, 6, and 8 (4/8, longest run 1) and spends 8. The same spender with recharge 0 spends 2 once and then sits at 0 for 7 turns. A spark without the guard does not fire on the landing turn, because selection is 0, and the spend total stays 8. Lossless Spark fires on those four turns and the selection is still 0. The guard makes the landing select at 1, the spark fires, spend rises to 12, and the zero count is 0.

### Stacked drains, one turn

No global cap. Order is Leak 2, Fee 1, Pressure 1, Tax 1. From a carried 0 and a full +2, Leak empties the bar and the other three whiff (end 0). The guard leaves 1, and the other three still whiff. From a carried 0 and a Drained +1, both versions end at 0. From a carried 4 and a full +2, the bar is 6 before drains and ends at 1 with no guard (2+1+1+1). The guard takes only the first 1 and ends at 5. From a carried 4 and a cut regen, no guard ends at 0; the guard ends at 4. Fee Collector, Automated Pressure, and the guard are unpooled, so this stack is a built team, not a wild pool.

### Scripted denial on the fight clock

This is not Aggressive. Keyper clicks Memory Leak whenever it is off the live recharge and can pay 2. Deghoul clicks Transaction Tax whenever it can pay 1. Everyone else plays the same greedy damage line.

| Cell | Base | Denial click | Denial + guard |
| --- | ---: | ---: | ---: |
| 1v1 early | 104 | 78 | 82 |
| 1v1 mid | 90 | 64 | 68 |
| 1v1 late | 52 | 32 | 38 |
| 2v2 early | 240 | 220 | 224 |
| 2v2 mid | 232 | 212 | 216 |
| 2v2 late | 202 | 174 | 182 |

Denial lengthens every cell. It records 224 zero-AP selections (1.71% of 13,072), longest run 1, 1,518 denial clicks, 294 Leak landings, 1,532 AP drained. The guard cuts zeros to 0, drained AP to 936, and gives back 4, 4, and 6 by-turn-2 KOs on the three 1v1 bands. All of those cells stay under N. Lossless Spark on Humpacked only adds 6 casts. Every by-turn-2 count and the 1v1 mid mean (3.6544) match the denial line with no spark. The guard with no denial click matches N on all six cells.

### Sparks on the same clock

| Cell | Base | Gap Quick Shot (14 bodies) | Notes |
| --- | ---: | ---: | --- |
| 1v1 early / mid / late | 104 / 90 / 52 | 104 / 90 / 52 | Means 2.9485 / 3.1765 / 3.7132, all longer than base |
| 2v2 early / mid / late | 240 / 232 / 202 | 242 / 230 / 202 | Early +2 is not gated. Mid is 2 under the ceiling |

Quick Shot on all 17 bodies prints the same six counts and the same means as the 14-body gap. The candy roster (typed sparks plus Quick Shot plus Core Drill at 10% of max HP) prints the same counts; late 1v1 mean is 3.7059 instead of 3.7132. Passes fall from 112 to 0. Spark casts rise from 50 to 292. Gated M6 does not fail. Core Drill does not move a by-turn-2 count on this clock, because a 10% hit is smaller than the heavy the greedy line already clicks when it can pay, and the 1 AP looks were already filled by Quick Shot.

## (f) Proposal catalogue

Each row is **PROPOSAL** except where it only restates a decision. D-02 uses this run's N ceiling. A negative delta is fewer by-turn-2 KOs than N (longer). Gated cells are 1v1 mid, 1v1 late, 2v2 mid, 2v2 late.

| Proposal | What would change | D-02, by-turn-2 vs N |
| --- | --- | --- |
| P1. Implement Double-Spend Guard. First 1 AP of drains in a turn lands; further drains that turn do not. Regen cuts and Taxed are untouched. Candy, typeless, no pool edit. | No new global cap. `Drain` consults the holder's remaining allowance. | No denial in the kit: all six cells delta 0, fail_m6 false. Scripted denial plus the guard: 1v1 mid 68 vs 90 (delta −22), 1v1 late 38 vs 52, 2v2 mid 216 vs 232, 2v2 late 182 vs 202. fail_m6 false. |
| P2. Do not add sparks to learn pools. Ship the decided candy list at the current powers when that pass is scheduled. | No `SpeciesMovePools.csv` edit. No power edit on Quick Jab, Lean Hit, or the absent candy ids. | Gap, all-bodies, and the roster: gated counts 90 / 52 / 230 / 202. Early 2v2 242 vs 240. fail_m6 false. |
| P3. Add the 0-AP start flag, put it on Crystal Focus and on the decided 0-AP moves, and make effective cost 0 for every authored 0-cost move even under Taxed. Do the gate in the same change as the exemption. | `GetEffectiveApCost` returns 0 when `apCost <= 0`. Crystal Focus's heal does not resolve unless the flag is set. | Not a wild-pool change. Humpacked plus Lossless under scripted denial: 6 casts, 1v1 mid stays 64, the same as denial with no spark. The decided exception says Lossless is reported, not gated. The wild clock does not contain the row. |
| P4. Teach Utility to score an `ArmUtilityWindow` that removes AP as that removal. Leave Aggressive's pick as the highest damaging move it can pay for. | No Pass branch. No "click Leak first" branch. | The scripted click-denial policy, which this proposal does **not** ship, moves 1v1 mid from 90 to 64. Shipping only the Utility score does not touch the 272-pair Aggressive clock. |
| P5. No AP edit on Cipher Burst, Gas War, Chain Arc, Yield Spike, Bulwark Blow, Deep Dig, or Lean Hit. | Data stays. | The N line is the baseline above. An AP cut is the edit that would hand the CPU a heavy it currently skips; that edit is not in this run. |

Pseudo-diff, not applied:

```
CombatApService.Drain
  if holder has double_spend_guard and drain_used_this_turn >= 1: return 0
  drain_used_this_turn += taken
  // do not count Drained or Taxed toward drain_used_this_turn

GetEffectiveApCost
  if move.apCost <= 0: return 0   // Taxed and discounts do not raise it

crystal_focus / lossless_spark / trickle_charge / backtrace
  legal only when startedTurnAtZeroAp is set after regen, windows, and Fee Collector

Moves.csv
  add the decided candy ids with no SpeciesMovePools.csv membership
  crystal_focus: require the 0-AP flag; do not leave the 10% heal unconditional
```

P1 does not cover the Drained-plus-Leak turn. That turn stays a 0-AP selection. P3 is what clicks on it. They are not substitutes.

## (g) Paste-ready handoff (PROPOSAL)

Paste nothing from this round into `Moves.csv`, a move asset, a learn pool, or `CombatApService`. Do not push. Do not open a PR.

When the WP8 pass is actually scheduled, the order that matches this clock is:

1. Stamp `startedTurnAtZeroAp` after regen, armed windows, and Fee Collector. Gate Crystal Focus with it before any other 0-AP move exists. The current row heals on an ordinary cast.
2. Make authored 0-cost moves cost 0 under Taxed, in the same change as the gate. `ap_boost`, `fuel_surge`, `ap_reserve`, and Crystal Focus are the four 0-AP actives today.
3. Add Double-Spend Guard as a holder passive. First 1 AP of real drains in the turn lands; the rest of that turn's drains do not. Do not block Drained and do not block Taxed. Do not add a global cap. On this clock it is neutral when nobody is draining, and it stays under N when Keyper and Deghoul drain on purpose.
4. Add the decided candy sparks and Core Drill with no pool membership. This clock does not ask for a power change. Early 2v2 moves by two fights. The gated cells do not go over. The 14 gap pools stay inside the rarity band only if the sparks stay out of them.
5. Score `ArmUtilityWindow` AP removal in Utility. Do not add Pass to Aggressive, and do not make the wild CPU prefer Leak over a chip.

System Reset's extra sentence can come off whenever the card is touched. The payload stays `StripAllStatuses`, the cost stays 3, the recharge stays 2. That sentence is not an AP change.

## (h) Questions only Cronus can answer

| # | Question | Default |
| --- | --- | --- |
| 1 | Crystal Focus heals 10% with no condition, and the sentence says "At 0 AP." Gate it to a 0-AP start before the 0-cost Taxed exemption? | Yes. The row is in no pool, so the wild clock does not see it. An ungated 0-cost heal becomes legal at 0 AP the day the exemption lands. |
| 2 | Ship the decided candy sparks at these powers, including early 2v2 moving from 240/272 to 242/272? | Yes. Gated cells stay at or under N. Do not put the sparks in learn pools. |
| 3 | Ship Double-Spend Guard as specified, knowing a scripted denial world gives back 4 of the 26 mid 1v1 KOs that denial removed, and the wild clock does not move? | Yes. 68 is still under 90, and the no-denial clock matches N. It does not save a turn whose regen was already cut to +1. |
| 4 | Score Leak's window as a 2 AP removal in Utility, and keep Aggressive on the chip? | Yes. The click-denial policy lengthens every cell and is not the wild CPU. |
| 5 | Delete System Reset's "skip your next action" sentence? | Yes. Recharge already locks only that move. Cost stays 3. No fight number changes. |

Re-run: `CB_SNAP=/tmp/cb_snap python3 ap_economy_v4_check.py` then `CB_SNAP=/tmp/cb_snap python3 ap_economy_v4_sim.py`. The check prints PASS/FAIL per claim and ends in `TALLY`. The sim reprints the N line, the calendars, the stack, and each arm's gate.
