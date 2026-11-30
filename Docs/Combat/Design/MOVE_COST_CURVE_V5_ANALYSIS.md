# Move AP cost curve, v5

Proposals only, except where master V3 already decided the point. Nothing here is applied. The source of truth is the snapshot `chainbound_combat_snapshot_slim_20261104_1818` (local tree, 2026-11-04 about 6:18 PM CST, uncommitted work included). The repo checkout was not used.

Checker: 73 data claims, 0 failing, against that snapshot. With this file attached the checker adds C-DOC, 81 anchors and 0 missing, and the tally is 74 pass, 0 fail. A check id in the text is the matching row in the tally. Sim seed 20261105. The fight clock is the published package N clock: roll 0.925, no separate crit, signature chemistry, one action per active body. The curve prices the mean of the 0.85–1.0 roll and the 6.25% crit. Those are different instruments, and each number below names which one produced it.

This round does not reopen the v4 locks. Cipher Burst, Gas War, Chain Arc, Yield Spike, Bulwark Blow, Deep Dig, Hammer Sync, Fork Split, and Cinder Burst stay at the prices those decisions already set. Low AP Burst's decided Gain AP +1 is now on the row. The six WP8 candy moves, Core Drill, Lossless Spark, Trickle Charge, Backtrace, Double-Spend Guard, and Keepalive are still absent.

## (a) Headline

On the package N mid board the learnable typed curve, with a spread counted on both foes and a priority premium when the holder would otherwise act second, sits at 17.79 value per tempo-AP for Common (n=12), 20.58 for Uncommon (n=5), 23.91 for Rare (n=8), and 28.68 for Legendary (n=5). Epic has two learnable hits, so it is judged against Rare. Mythic has none in a wild pool. The board is HP 157, melee 60/54, ranged 56/50, speed 59. Core HP equals that HP because the mid build takes no HP picks. <!-- CHECK C-FIT --> <!-- CHECK C-BOARD-MID --> <!-- CHECK C-HP-N -->

A 1 AP drain at selection, which D-08 allows on a bar that opened at 2, fizzles every move that costs 2 or more and still lets a 1 AP move fire. Pricing that lost turn as 2 tempo-AP leaves the 1 AP band at 25.67 (n=1, Lean Hit) and drops the typed 2 AP band from 20.59 to 10.30 (n=20). Lean Hit then sits at 2.146 of the exposed Rare rate. The CPU already takes that click: at every bar from 2 AP through 10 AP, Humpacked's printed damage-per-AP score picks Lean Hit on 15 of 16 foes.

The package N baseline reproduces. By-turn-2 KOs are 1v1 104/272, 90/272, 52/272 and 2v2 240/272, 232/272, 202/272, which is the published .382 / .331 / .191 and .882 / .853 / .743. Sim line S01.

Raising Lean Hit from 1 AP to 2 AP is flat on the greedy clock that publishes that baseline: every cell delta is 0. On the printed damage-per-AP clock, which is the wild CPU, 1v1 mid is 88/272 with Lean Hit at 1 and 90/272 with Lean Hit at 2. The raise lands on the ceiling and gives back the two fights the cheap click was keeping past turn 2. Four jitter seeds, 20261105 through 20261108, keep that raised click at 90/272.

### Top 5

1. **PROPOSAL. Leave the clean-sheet outliers at the prices already decided.** Cipher Burst is 0.833 of Common, Gas War is 0.664 of Uncommon, Chain Arc is 0.801 of Rare, Yield Spike is 1.321 of Legendary, and Bulwark Blow is 0.606 of Rare. Late moves the same set: Common 17.23, Rare 23.66, Legendary 27.79. No AP column edit.
2. **PROPOSAL. Leave Lean Hit at 1 AP and power 25.** The exposed Rare ratio of 2.146 is the D-08 premium for a click that still fires when selection AP is 1. The greedy gate is flat if the price becomes 2 (S04). The printed-AP CPU gives back two 1v1 mid KOs, 88 to 90 (S02, S05). Humpacked has no heavier move for the leftover point to buy, and Streamlined Flow already makes Zipped Strikes cost 1 above 70% HP while the scorer still divides by the printed 2.
3. **PROPOSAL. Do not add a power-16 typed spark to the 14 bodies with no damaging 1 AP move.** Gated cells stay at or under the ceiling and the 1v1 means get longer. Early 2v2 moves from 240/272 to 242/272 (S06). The eight types with no catalog 1 AP hit and no decided candy spark are Node, Gas, Block, Encrypted, Frozen, Bot, Glitched, and Meme. The decided seven stay Candy, and they are still absent. <!-- CHECK C-GAP --> <!-- CHECK C-WP8-ABSENT -->
4. **PROPOSAL. Do not build a damaging hit onto the six blank support rows.** The CSV payload is empty and the resolver already returns on the id. There is no empty damaging stub. The description on each row already names the live effect. A utility-column paste would be a second copy of a branch that returns first. <!-- CHECK C-EMPTY --> <!-- CHECK C-NO-STUB -->
5. **PROPOSAL. Leave Gas War, Deep Dig, and Cipher Burst unclicked.** At a bar of 10 AP the printed score still picks Gas Bump, Ore Strike, and Cipher Shot, 16 of 16 foes. The heavy is affordable and loses on damage per printed AP. An AP cut is the edit that would hand the CPU the heavy, and D-18 plus the v4 cipher grid already closed that edit. This snapshot's rows are unchanged. <!-- CHECK C-GASWAR --> <!-- CHECK C-DEEP --> <!-- CHECK C-CIPHER -->

## (b) Verification

Data claims: 73 pass, 0 fail. C-DOC on this file: 81 anchors, 0 missing, 0 failed. Combined tally: 74 pass, 0 fail. Sim lines S01–S07 are in `move_cost_curve_v5_sim.out`. Seed 20261105.

The catalog is 214 moves, 82 with power above 0, 30 passives. Assets match the CSV on power, AP, accuracy, hits, recharge, and rarity, 0 mismatches. Non-passive costs: 0 AP × 4, 1 AP × 54, 2 AP × 89, 3 AP × 28, 4 AP × 8, 6 AP × 1. `grind_tax` is the 6 AP row and the one boss row kept out of the fit. <!-- CHECK C01 --> <!-- CHECK C02 --> <!-- CHECK C03 --> <!-- CHECK C10 --> <!-- CHECK C08 --> <!-- CHECK C07 -->

Package N is stored on the species. Playable `baseMaxHP` is the half taper of `rawBaseMaxHP`, +18% at 102 down to +14% at 168. Keyper is 120 from 102. Blockwyrm is 192 from 168. Cofi stays 168. Ghost stays 0. The HP pick is 3% of the raw base. Cycle auto HP is 5%. Keyper late, two HP picks, is 157 effective and 151 Core. Blockwyrm late is 249 effective and 239 Core. Heals in the curve read Core when the board says so. Mid Core equals effective HP. A percent-of-max hit reads full HP. <!-- CHECK C-HP-ANCHOR --> <!-- CHECK C-HP-LATE --> <!-- CHECK C-PICK-3 --> <!-- CHECK C-AUTO-5 --> <!-- CHECK C-PICK-CONST -->

STAB is off. Crit base is 6.25%. A typeless damaging move inherits the attacker's primary type. Every species secondary type is 0, so no proposal here uses a second type. Advantage cells: 57. Meme cells: 0. Learn-pool rarity breaks: 0. Seventeen playable non-boss bodies. Starters, which keep a unique top rarity and sit outside the 3+1 band, are Gilarime, Kitsauto, and Validape. <!-- CHECK C-STAB-OFF --> <!-- CHECK C-CRIT --> <!-- CHECK C-INHERIT --> <!-- CHECK C-DUAL --> <!-- CHECK C-CELLS --> <!-- CHECK C-MEME --> <!-- CHECK C38 --> <!-- CHECK C-PLAY --> <!-- CHECK C-STARTERS -->

Regen is +2, cap 10. Recharge stamps `turnsRemaining` with the authored value, and the player-facing skip is authored recharge minus 1. A 0-cost move still pays Taxed, because `GetEffectiveApCost` adds the surcharge before the zero floor. There is no 0-AP start flag in eligibility. Crystal Focus is a 0 AP heal whose card says "at 0 AP" and whose gate columns are empty. <!-- CHECK C11 --> <!-- CHECK C12 --> <!-- CHECK C-ZERO-TAX --> <!-- CHECK C-ZERO-GATE-ABSENT --> <!-- CHECK C-CRYSTAL --> <!-- CHECK C-CRYSTAL-UNGATED -->

Aggressive scores `DamagePerAP` times 10. That helper divides by the printed `apCost` and returns 0 when the printed cost is 0. `EstimateDamage` returns 0 when power is 0. <!-- CHECK C-AGG --> <!-- CHECK C-DPA-PRINTED --> <!-- CHECK C-EST-ZERO -->

Decided rows already on the sheet: Transaction Tax drains 1, Cryo Ray's slow is certain, Bulwark Blow is 3 AP power 50 striking with Defense, Deep Dig is 72 / 4 AP with Defense +1, Hammer Sync is 80 / 3 AP with no Gain AP, Cinder Burst is 3 AP, Fork Split is 56 / 4 AP, Memory Leak recharges 2, AP Router is 1 AP and gives 2 with recharge 2, Low AP Burst grants +1 AP and is in no pool. <!-- CHECK C-TAX --> <!-- CHECK C-CRYO --> <!-- CHECK C-BULWARK --> <!-- CHECK C-HAMMER --> <!-- CHECK C-CINDER --> <!-- CHECK C-FORK --> <!-- CHECK C-LEAK --> <!-- CHECK C-ROUTER --> <!-- CHECK C-LOWBURST --> <!-- CHECK C-LOWBURST-OUT -->

System Reset's card still says the user skips the next action. Recharge 2 locks only that move. Grind Tax's card already states the recharge. Gas Cloud is still 0 power. <!-- CHECK C-RESET --> <!-- CHECK C-RESET-CARD --> <!-- CHECK C-GRIND-CARD --> <!-- CHECK C-CLOUD -->

Damaging 1 AP moves in the catalog: Quick Jab (typeless, Common, power 16, priority; Rattlestake and Crackett), Rapid Strike (Forked, Rare, power 24, priority; no pool), Lean Hit (Compressed, Rare, power 25; Humpacked). Kitsauto's five is unchanged and contains no drain. Packet Skim and Automated Pressure are in no pool. <!-- CHECK C-SPARKS-NOW --> <!-- CHECK C-JAB --> <!-- CHECK C-RAPID --> <!-- CHECK C-LEAN --> <!-- CHECK C-JAB-IN --> <!-- CHECK C-LEAN-IN --> <!-- CHECK C-RAPID-OUT --> <!-- CHECK C-KITS --> <!-- CHECK C-SKIM-OUT --> <!-- CHECK C-PRESSURE-OUT -->

### Still open from v4

| Item | This snapshot |
| --- | --- |
| System Reset card says the user skips the next action | Still open. Recharge 2 locks the move only. <!-- CHECK C-RESET-CARD --> |
| Crystal Focus gate, and a 0-cost move ignoring Taxed | Still open. Decided, unbuilt. Live Taxed cost of a 0 AP move is 1. The decided cost is 0. <!-- CHECK C-TAX-TABLE --> |
| Six 1 AP sparks, Core Drill, Lossless Spark, Trickle Charge, Backtrace, Double-Spend Guard, Keepalive | Still absent from `Moves.csv` and the move assets. <!-- CHECK C-WP8-ABSENT --> |
| Low AP Burst payload | Closed on this tree. The utility is `GainAP:1`. v4 recorded Speed +3. <!-- CHECK C-LOWBURST --> |
| Six blank support rows | Still blank in the utility column, still implemented by id. <!-- CHECK C-EMPTY --> |

### Check tally

| Id | Result | Evidence |
| --- | --- | --- |
| C01 | PASS | Moves.csv rows=214 unique=214 file Docs/Specs/Combat/Data/Moves.csv |
| C02 | PASS | damaging power>0 = 82; passive = 30 |
| C03 | PASS | non-passive AP census 0:4, 1:54, 2:89, 3:28, 4:8, 6:1 |
| C04 | PASS | rarity census Common:63, Uncommon:44, Rare:44, Epic:30, Legendary:22, Mythic:11 |
| C10 | PASS | move asset vs CSV mismatches=0 missing_assets=0 [] |
| C06 | PASS | 4 AP non-passive (8): all_in, automation_burst, deep_dig, ember_shower, fork_split, recoil_strike, shard_scatter, volatile_shot |
| C07 | PASS | 5 AP non-passive count=0 [] |
| C08 | PASS | 6 AP non-passive=['grind_tax'] |
| C-HP-N | PASS | playable tapered base matches +18% at 102 to +14% at 168; mismatches=0 [] |
| C-HP-ANCHOR | PASS | keyper 120/102 blockwyrm 192/168 cofi 168 ghost 0 |
| C-HP-LATE | PASS | keyper late effective 157 core 151; blockwyrm late 249 core 239 |
| C-PICK-3 | PASS | cyclePickHpPercent 0.03 ProgressionConfig_Default.asset:27 |
| C-AUTO-5 | PASS | cycleAutoHpPercent 0.05 ProgressionConfig_Default.asset:25 |
| C-STAB-OFF | PASS | enableStab 0 CombatResolverConfig_Default.asset:24 |
| C-CORE | PASS | sustainAnchor field CombatResolverConfig_Default.asset:32 |
| C11 | PASS | regen +2 cap 10 CombatConstants.cs:10,11 |
| C-PICK-CONST | PASS | CYCLE_PICK_HP_PERCENT CombatConstants.cs:61 |
| C-CRIT | PASS | base crit 0.0625 DamageCalculator.cs:356 |
| C-STAB-GATE | PASS | STAB gated on enableStab DamageCalculator.cs:397 |
| C-INHERIT | PASS | typeless move inherits primaryType DamageCalculator.cs:548 |
| C-ZERO-TAX | PASS | 0-cost still adds Taxed before the floor CombatActionEligibilityService.cs:378; floor 379 |
| C-ZERO-GATE-ABSENT | PASS | SelfStartedTurnAtZeroAp in eligibility: None |
| C12 | PASS | recharge stamps turnsRemaining=rechargeTurns CombatResolver.cs:1989; player-facing skip is recharge-1 :598 |
| C-DPA-PRINTED | PASS | DamagePerAP divides by printed apCost and returns 0 when apCost<=0 AIHelpers.cs:259,260 |
| C-EST-ZERO | PASS | EstimateDamage returns 0 when power is 0 AIHelpers.cs:243 |
| C-AGG | PASS | Aggressive scores DamagePerAP times 10 AggressiveAI.cs:53 |
| C-WP8-ABSENT | PASS | WP8 ids in catalog or assets: none |
| C-LOWBURST | PASS | low_ap_burst line 57 ap=0 power=0 recharge=0 utility=GainAP:1:100%:Self:low_ap_burst stages= |
| C-CRYSTAL | PASS | crystal_focus line 116 ap=0 power=0 recharge=0 utility= stages=Speed:1:1.0:true |
| C-TAX | PASS | transaction_tax line 71 ap=1 power=0 recharge=0 utility=DrainAP:1:100%:SingleEnemy:transaction_tax stages= |
| C-CRYO | PASS | cryo_ray line 203 ap=3 power=80 recharge=0 utility= stages=Speed:-2:1.0:false |
| C-BULWARK | PASS | bulwark_blow line 209 ap=3 power=50 recharge=0 utility= stages= |
| C-DEEP | PASS | deep_dig line 136 ap=4 power=72 recharge=0 utility= stages=MeleeDef:1:1.0:true |
| C-HAMMER | PASS | hammer_sync line 201 ap=3 power=80 recharge=0 utility= stages= |
| C-GASWAR | PASS | volatile_shot line 72 ap=4 power=72 recharge=0 utility=NextMoveAPSurcharge:1:100%:Self:gas_war stages= |
| C-FORK | PASS | fork_split line 118 ap=4 power=56 recharge=0 utility= stages= |
| C-CINDER | PASS | cinder_burst line 107 ap=3 power=15 recharge=0 utility= stages=MeleeAtk:-1:0.2:false |
| C-LEAK | PASS | memory_leak line 95 ap=2 power=0 recharge=2 utility=ArmUtilityWindow:OwnerTurnStart:1:1:-2:0%:MeleeAtk:0:SingleEnemy:0%:false:0:memo stages=Speed:2:1.0:true |
| C-ROUTER | PASS | ap_router line 63 ap=1 power=0 recharge=2 utility=TransferAP:2:100%:SingleAlly:ap_router stages= |
| C-CIPHER | PASS | cipher_burst line 97 ap=3 power=17 recharge=0 utility= stages= |
| C-JAB | PASS | baseline_jab line 4 ap=1 power=16 recharge=0 utility= stages= |
| C-RAPID | PASS | rapid_strike line 117 ap=1 power=24 recharge=0 utility= stages= |
| C-LEAN | PASS | lean_hit line 156 ap=1 power=25 recharge=0 utility= stages= |
| C-CLOUD | PASS | gas_cloud line 74 ap=2 power=0 recharge=0 utility=ChangeStage:Accuracy:-1:100%:SingleEnemy:-6:false:gas_cloud_acc/ChangeStage:Evas stages= |
| C-RESET | PASS | system_reset line 94 ap=3 power=0 recharge=2 utility=StripAllStatuses:100%:SingleEnemy:system_reset stages= |
| C-RESET-CARD | PASS | system_reset line 94 still says the user skips the next action |
| C-GRIND-CARD | PASS | grind_tax line 215 recharge=2 desc mentions recharge |
| C-CRYSTAL-UNGATED | PASS | crystal_focus line 116 card says at 0 AP and the utility/gate columns are empty |
| C38 | PASS | learn-pool rarity-tier breaks=0 [] |
| C-PLAY | PASS | playable non-boss non-ghost=17 |
| C-DUAL | PASS | secondary type non-zero: none |
| C-CELLS | PASS | advantage cells in TypeChemistryMatrix.asset: 57 |
| C-MEME | PASS | Meme cells=0 |
| C-EMPTY | PASS | csv-blank non-passive=6 no-engine=0 ['position_swap', 'ap_donation', 'damage_intercept', 'effect_relay', 'ap_redistribution', 'relay_packet'] |
| C-NO-STUB | PASS | empty damaging stubs=none |
| C-SPARKS-NOW | PASS | damaging 1 AP now: baseline_jab:None:Common:p16, rapid_strike:Forked:Rare:p24, lean_hit:Compressed:Rare:p25 |
| C-KITS | PASS | kitsauto members=['multi_thread_shot', 'script_loop', 'refined_striker', 'fox_feint', 'blade_flurry'] |
| C-SKIM-OUT | PASS | packet_skim pools=[] |
| C-PRESSURE-OUT | PASS | automated_pressure pools=[] |
| C-LOWBURST-OUT | PASS | low_ap_burst pools=[] |
| C-RAPID-OUT | PASS | rapid_strike pools=[] |
| C-LEAN-IN | PASS | lean_hit pools=['humpacked'] |
| C-JAB-IN | PASS | baseline_jab pools=['rattlestake', 'crackett'] |
| C-BOARD-MID | PASS | mid median board hp 157 core 157 ma 60 md 54 ra 56 rd 50 spd 59 |
| C-BOARD-LATE | PASS | late median board hp 188 core 181 ma 70 md 63 ra 64 rd 59 spd 67 |
| C-CHIP | PASS | learnable 2 AP single chip mid=37.83 R=18.91 late chip=37.83 R=18.91 |
| C-FIT | PASS | typed learnable mid tempo-VPA with priority by rarity Common:17.79(n=12), Uncommon:20.58(n=5), Rare:23.91(n=8), Epic:20.45(n=2), Legendary:28.68(n=5), Mythic:None(n=0) |
| C-TYPED | PASS | same-rarity same-AP typeless singles above the typed floor: 0 [] |
| C50 | PASS | same-type per-AP rivals n=5 |
| C-GAP | PASS | types with no catalog 1 AP hit and no decided candy spark: ['Node', 'Gas', 'Block', 'Encrypted', 'Frozen', 'Bot', 'Glitched', 'Meme'] |
| C-V4-OPEN | PASS | system_reset card still says the user skips the next action; recharge 2 locks only this move / low_ap_burst D-28 payload is now on the row (v4 had Speed +3); not still open / crystal_focus gate still absent / WP8 candy rows still absent |
| C-TAX-TABLE | PASS | taxed costs live/decided {'0': {'live': 1, 'decided': 0}, '1': {'live': 2, 'decided': 2}, '2': {'live': 3, 'decided': 3}, '3': {'live': 4, 'decided': 4}} |
| C-STARTERS | PASS | isStarter playable=['gilarime', 'kitsauto', 'validape'] |

Sim claims from `move_cost_curve_v5_sim.py`, seed 20261105. The greedy clock is the package N publisher. `dpa_printed` is Aggressive's live divisor. `dpa_effective` divides by the AP the clock actually charges, including Streamlined Flow.

| Id | Result | Evidence |
| --- | --- | --- |
| S01 | PASS | published by-turn-2 1v1 104/272, 90/272, 52/272 and 2v2 240/272, 232/272, 202/272. Means 2.9118, 3.1471, 3.6471 and 1.7941, 1.8603, 2.1176 |
| S02 | PASS | printed damage-per-AP vs that baseline: 1v1 mid 88/272 (delta −2, mean +0.0147), 1v1 late 50/272 (delta −2, mean +0.0735). No gated cell over the ceiling |
| S03 | PASS | effective-cost divisor: 1v1 mid 90/272 (delta 0, mean +0.0073). 2v2 early 238/272 |
| S04 | PASS | Lean Hit at 2 AP on the greedy clock: every cell delta 0 |
| S05 | PASS | Lean Hit at 2 AP on the printed-AP CPU: 1v1 mid 90/272, mean +0.0073 against the N baseline. Against S02 that is 88 to 90 |
| S06 | PASS | power-16 typed spark on 14 bodies: gated cells at or under the ceiling, 1v1 means longer, early 2v2 242/272 (delta +2) |
| S07 | PASS | opening bar of 2, printed score disagrees with total damage on 19 of 272 pairs. 14 species always click one move. At selection AP 1 the CPU passes 224 of 272 |

## (c) The curve

### How a move is priced

Mid is Cycle 2, IV 0, no picks, on the tapered base. Late is Cycle 5, IV +5, two HP picks, two picks on the higher attack, one pick on that defense. Early is the raw tapered base with no Cycle. The 2 AP chip is the median expected damage of learnable 2 AP singles, 37.83 on the mid board. One AP of output, R, is half of that, 18.91. A damage-stat stage is half a chip, once, times its chance. A priority move adds the chance the holder is slower than the other playable body, times the smaller of this hit and one chip. That premium is computed per holder when the move is in a wild pool. Speed, accuracy, and evasion stages stay at 0 HP. The sim is where a slow lands. <!-- CHECK C-CHIP -->

An action-time drain of at least 1 enemy AP is worth one chip, plus 0.6 R per extra point. A gain is 1 R per point. A self surcharge is minus 1 R. Recharge's skipped turns are max(0, authored recharge − 1). Tempo AP is the printed cost plus skipped turns times 2.

Two drain columns sit beside that sheet. They are not folded into the clean rarity fit.

- **Drained regen.** Under Drained the regen is +1, so a 2 AP move waits until turn 2, a 3 AP move until turn 3, and a 4 AP move until turn 4 if the body banks. That extra wait times 2 is the drained column from v4, recomputed here. A 1 AP move has no extra wait.
- **D-08 selection drain.** A 1 AP drain that lands before the click, on a bar that opened at 2, leaves selection AP at 1. A move that costs 2 or more fizzles for the turn. That lost turn is priced at 2 tempo-AP and added to the tempo denominator. A 1 AP move still fires, so its exposed denominator equals its tempo AP. A 0 AP move still fires. This is the conditional price of one pre-click drain, not a roster probability. Tax, Memory Leak, and Ember Wall are the learned tools that can create it. Fee Collector, Automated Pressure, and Packet Skim are Candy and are not in the pool baseline. <!-- CHECK C-SKIM-OUT --> <!-- CHECK C-PRESSURE-OUT -->

Taxed, from the eligibility code as it stands and from the decided rule:

| Base AP | Cost today, with Taxed | Cost under the decided 0-cost rule |
| ---: | ---: | ---: |
| 0 | 1 | 0 |
| 1 | 2 | 2 |
| 2 | 3 | 3 |
| 3 | 4 | 4 |

<!-- CHECK C-TAX-TABLE -->

Type is a column. The fit does not bake the 1.2 / 0.8 chart in, so a wide matchup is not an AP outlier. Typeless moves do not borrow a type on this sheet. The fight clock does, because the resolver gives a typeless move the attacker's type. <!-- CHECK C-INHERIT --> <!-- CHECK C-STAB-GATE -->

k is the median tempo value per AP, priority included, of learnable typed damaging moves in that rarity. A move more than 15% off k is an outlier when the rarity has at least four such moves. Epic is compared with Rare. Cofi's moves are off this fit. The wild curve is the seventeen playable bodies.

### Fit

| Rarity | Mid n | Mid k | Late k | Exposed k | Outliers, clean mid |
| --- | ---: | ---: | ---: | ---: | --- |
| Common | 12 | 17.79 | 17.23 | 9.05 | cipher_burst low 0.833 |
| Uncommon | 5 | 20.58 | 19.93 | 10.31 | volatile_shot low 0.664 |
| Rare | 8 | 23.91 | 23.66 | 11.96 | chain_arc low 0.801 |
| Epic | 2 | 20.45 | 20.45 | 10.96 | — |
| Legendary | 5 | 28.68 | 27.79 | 16.33 | yield_spike high 1.321 |
| Mythic | 0 | — | — | — | — |

| AP | Typed n | Clean k | Exposed k |
| --- | ---: | ---: | ---: |
| 1 | 1 | 25.67 | 25.67 |
| 2 | 20 | 20.59 | 10.30 |
| 3 | 8 | 19.03 | 11.41 |
| 4+ | 3 | 23.01 | 15.34 |

The exposed Common fit's only >15% point is Pickaxe Flurry high at 1.254 (11.35 on a 3 AP move). Cipher Burst, which is low on the clean sheet, falls inside the exposed Common band at 8.89 against 9.05, ratio 0.982. The lost turn pulls the 2 AP commons down onto the 3 AP common. Lean Hit is the exposed Rare outlier at 2.146 because it is the one Rare that does not pay that lost turn. Deep Dig is high against the exposed Uncommon rate at 1.488, and that Defense stage is the D-21 rider already on the row. Fork Split and Yield Spike are both just over the exposed Legendary band, at 1.171 and 1.160. Fork Split's clean rate is the Legendary median, 28.68, so the exposed flag is the lost turn landing on a 4 AP spread. The price stays.

Late does not move the clean outlier set.

### Outliers

| Move | Rarity | AP | Clean per AP | Reference | Ratio | Exposed per AP | Call |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- |
| bulwark_blow | Epic | 3 | 14.48 | Rare 23.91 | 0.606 | 8.69 | leave, D-24 |
| volatile_shot (Gas War) | Uncommon | 4 | 13.67 | Uncommon 20.58 | 0.664 | 9.11 | leave, D-18 |
| yield_spike | Legendary | 2 | 37.9 | Legendary 28.68 | 1.321 | 18.95 | leave, the HODLed stage is the card |
| chain_arc | Rare | 3 | 19.14 | Rare 23.91 | 0.801 | 11.48 | leave, the speed rider is the card |
| cipher_burst | Common | 3 | 14.82 | Common 17.79 | 0.833 | 8.89 | leave, the v4 cut shortened a gated cell |
| lean_hit | Rare | 1 | 25.67 | Rare 23.91 | 1.074 | 25.67 | inside the clean band, high once a 1 AP drain is priced. Leave at 1 |

Bulwark Blow's sheet value is struck with Defense on the curve and with Melee Attack inside the package N clock. The CPU's `EstimateDamage` uses the Defense override, so at a bar of 4, 6, and 10 Blockwyrm clicks Bulwark Blow on 16 of 16 foes. The published clock's damage number for that click is still the attack-scaled hit. D-24 keeps 3 AP and power 50 either way.

Same-type rivals, a lower rarity at the same or lower AP and at least 95% of the higher card. Five pairs. <!-- CHECK C50 -->

| Type | Lower | AP | Per AP | Higher | AP | Per AP | Ratio |
| --- | --- | ---: | ---: | --- | ---: | ---: | ---: |
| Gas | gas_bump (Common) | 2 | 18.41 | volatile_shot (Uncommon) | 4 | 13.67 | 1.347 |
| Block | stone_barrage (Common) | 2 | 17.05 | bulwark_blow (Epic) | 3 | 14.48 | 1.177 |
| Forked | split_volley (Uncommon) | 3 | 19.46 | chain_arc (Rare) | 3 | 19.14 | 1.017 |
| Forked | chain_fork (Common) | 2 | 18.91 | chain_arc (Rare) | 3 | 19.14 | 0.988 |
| Forked | chain_fork (Common) | 2 | 18.91 | split_volley (Uncommon) | 3 | 19.46 | 0.972 |

### Typed against typeless

Same rarity, same AP, learnable singles. A typeless card has to sit under the typed floor of that shelf. Zero typeless singles clear that floor. <!-- CHECK C-TYPED -->

| Move | Type | Rarity | AP | Power | Per AP |
| --- | --- | --- | ---: | ---: | ---: |
| chain_fork | Forked | Common | 2 | 12 | 18.91 |
| blade_flurry | Bot | Common | 2 | 12 | 18.91 |
| precision_strike | Compressed | Common | 2 | 34 | 18.43 |
| gas_bump | Gas | Common | 2 | 36 | 18.41 |
| zipped_strikes | Compressed | Common | 2 | 17 | 17.79 |
| frost_shards | Frozen | Common | 2 | 11 | 17.52 |
| script_loop | Bot | Common | 2 | 34 | 17.50 |
| stone_barrage | Block | Common | 2 | 13 | 17.05 |
| baseline_thrust | None | Common | 2 | 26 | 15.69 |
| baseline_striker | None | Common | 2 | 30 | 15.38 |
| baseline_snipe | None | Common | 2 | 30 | 14.68 |
| baseline_slam | None | Common | 2 | 30 | 13.76 |
| baseline_shot | None | Common | 2 | 26 | 13.44 |
| refined_striker | None | Uncommon | 2 | 40 | 19.34 |
| cipher_shot | Encrypted | Uncommon | 2 | 40 | 20.58 |
| multi_thread_shot | Bot | Uncommon | 2 | 15 | 20.61 |

Quick Jab is the typeless 1 AP priority hit, 20.78 per AP after a 4.16 priority premium, so 16.62 before that premium. It has no typed 1 AP common to sit under. Rapid Strike, unpooled, is 24.69 with no holder premium. Lean Hit, pooled, is 25.67. A rare typeless single is not in a wild pool. Refined Slam is 13.7 per AP and Rail Spike is 14.07, both under the typed Common rate of 17.79. **PROPOSAL: leave both out of every pool.**

### Full sheet

Every non-boss row is below. Line is the `Moves.csv` row. Tempo VPA is the clean per-tempo-AP figure with the priority premium. Exposed VPA adds the D-08 lost turn when printed AP is 2 or more. A dash is a row whose gross is 0 or whose AP is 0, so the ratio is undefined. `grind_tax` is the boss row at line 215: Staked, Legendary, 6 AP, power 30, recharge 2, three hits, Speed −1. It is outside the fit.

| Move | Line | Type | Rarity | AP | Recharge | Power | Priority | Tempo VPA | Exposed VPA | Pools |
| --- | ---: | --- | --- | ---: | ---: | ---: | --- | ---: | ---: | --- |
| baseline_striker | 2 | None | Common | 2 | 0 | 30 | no | 15.38 | 7.69 | validape, kreechank, deghoul, hopoch |
| baseline_slam | 3 | None | Common | 2 | 0 | 30 | no | 13.76 | 6.88 | kodiax, balloom |
| baseline_jab | 4 | None | Common | 1 | 0 | 16 | yes | 20.78 | 20.78 | rattlestake, crackett |
| baseline_shot | 5 | None | Common | 2 | 0 | 26 | no | 13.44 | 6.72 | cinislug, rattlestake, cofi_lootwak, minefolk |
| baseline_snipe | 6 | None | Common | 2 | 0 | 30 | no | 14.68 | 7.34 | marrowhead |
| baseline_volley | 7 | None | Common | 2 | 0 | 16 | no | 16.71 | 8.36 | — |
| baseline_blast | 8 | None | Common | 3 | 0 | 22 | no | 15.22 | 9.13 | — |
| baseline_barrage | 9 | None | Uncommon | 3 | 0 | 10 | no | 17.76 | 10.65 | — |
| baseline_thrust | 10 | None | Common | 2 | 0 | 26 | no | 15.69 | 7.84 | rattlestake |
| baseline_multi_strike | 11 | None | Common | 2 | 0 | 8 | no | 14.89 | 7.45 | — |
| refined_striker | 12 | None | Uncommon | 2 | 0 | 40 | no | 19.34 | 9.67 | kitsauto |
| refined_slam | 13 | None | Rare | 3 | 0 | 48 | no | 13.70 | 8.22 | — |
| quick_lunge | 14 | None | Common | 2 | 0 | 26 | yes | 12.62 | 6.31 | — |
| refined_thrust | 15 | None | Uncommon | 2 | 0 | 34 | no | 18.82 | 9.41 | — |
| guardbreaker_combo | 16 | None | Common | 2 | 0 | 10 | no | 17.51 | 8.76 | — |
| refined_shot | 17 | None | Uncommon | 2 | 0 | 38 | no | 18.52 | 9.26 | — |
| overdraw_snipe | 18 | None | Rare | 3 | 0 | 46 | no | 14.07 | 8.44 | — |
| refined_volley | 19 | None | Common | 2 | 0 | 18 | no | 17.82 | 8.91 | — |
| refined_blast | 20 | None | Common | 3 | 0 | 28 | no | 18.28 | 10.97 | — |
| refined_barrage | 21 | None | Uncommon | 3 | 0 | 12 | no | 20.05 | 12.03 | — |
| power_surge | 22 | None | Common | 1 | 0 | 0 | no | 18.91 | 18.91 | — |
| defensive_stance | 23 | None | Common | 1 | 0 | 0 | no | 18.91 | 18.91 | — |
| speed_boost | 24 | None | Common | 1 | 0 | 0 | no | 0.00 | 0.00 | — |
| accuracy_focus | 25 | None | Common | 1 | 0 | 0 | no | 0.00 | 0.00 | — |
| evasion_maneuver | 26 | None | Common | 1 | 0 | 0 | no | 0.00 | 0.00 | — |
| power_drain | 27 | None | Common | 1 | 0 | 0 | no | 18.91 | 18.91 | — |
| defense_break | 28 | None | Common | 1 | 0 | 0 | no | 18.91 | 18.91 | — |
| speed_reduction | 29 | None | Common | 1 | 0 | 0 | no | 0.00 | 0.00 | — |
| accuracy_disrupt | 30 | None | Common | 1 | 0 | 0 | no | 0.00 | 0.00 | — |
| evasion_pin | 31 | None | Common | 1 | 0 | 0 | no | 0.00 | 0.00 | — |
| ap_boost | 32 | None | Epic | 0 | 3 | 0 | no | — | — | — |
| ap_drain | 33 | None | Uncommon | 2 | 0 | 16 | no | 29.64 | 14.82 | — |
| cleanse | 34 | None | Common | 1 | 0 | 0 | no | 0.00 | 0.00 | — |
| position_swap | 35 | None | Common | 1 | 0 | 0 | yes | 0.00 | 0.00 | — |
| guard_posture | 36 | None | Common | 1 | 0 | 0 | no | 0.00 | 0.00 | — |
| broadcast | 37 | None | Rare | 2 | 0 | 0 | no | 0.00 | 0.00 | — |
| heal_ally | 38 | None | Uncommon | 2 | 0 | 0 | no | 11.78 | 5.89 | — |
| buff_ally | 39 | None | Uncommon | 2 | 0 | 0 | no | 18.91 | 9.46 | — |
| ap_donation | 40 | None | Uncommon | 2 | 0 | 0 | no | 0.00 | 0.00 | — |
| damage_intercept | 41 | None | Uncommon | 2 | 0 | 0 | no | 0.00 | 0.00 | — |
| barrier_wall | 42 | None | Uncommon | 1 | 2 | 0 | yes | 11.03 | 11.03 | humpacked |
| effect_relay | 43 | None | Uncommon | 2 | 0 | 0 | no | 0.00 | 0.00 | — |
| ap_redistribution | 44 | None | Uncommon | 2 | 0 | 0 | no | 0.00 | 0.00 | — |
| rally_cry | 45 | None | Uncommon | 3 | 0 | 0 | no | 12.61 | 7.57 | — |
| momentum_shift | 60 | None | Epic | 1 | 0 | 0 | no | 18.91 | 18.91 | — |
| relay_packet | 61 | Node | Uncommon | 2 | 0 | 0 | no | 0.00 | 0.00 | — |
| hub_heal | 62 | Node | Uncommon | 3 | 0 | 0 | no | 7.85 | 4.71 | validape |
| ap_router | 63 | Node | Uncommon | 1 | 2 | 0 | no | 0.00 | 0.00 | — |
| signal_redirect | 64 | Node | Uncommon | 2 | 0 | 0 | no | 9.46 | 4.73 | — |
| network_sync | 65 | Node | Epic | 2 | 0 | 0 | no | 0.00 | 0.00 | — |
| coordinated_shot | 66 | Node | Rare | 3 | 0 | 56 | no | 19.12 | 11.47 | — |
| extend_protocol | 67 | Node | Epic | 1 | 2 | 0 | no | 0.00 | 0.00 | — |
| network_response | 68 | Node | Epic | 1 | 0 | 0 | no | 0.00 | 0.00 | — |
| overflow_reboot | 69 | Node | Legendary | 2 | 0 | 0 | no | 7.85 | 3.92 | — |
| fuel_surge | 70 | Gas | Mythic | 0 | 0 | 0 | no | — | — | — |
| transaction_tax | 71 | Gas | Epic | 1 | 0 | 0 | no | 37.83 | 37.83 | deghoul |
| volatile_shot | 72 | Gas | Uncommon | 4 | 0 | 72 | no | 13.67 | 9.11 | deghoul, balloom |
| slipstream | 73 | Gas | Common | 1 | 0 | 0 | no | 18.91 | 18.91 | deghoul, balloom |
| gas_cloud | 74 | Gas | Epic | 2 | 0 | 0 | no | 0.00 | 0.00 | balloom |
| ap_siphon | 76 | Gas | Rare | 3 | 0 | 54 | no | 24.75 | 14.85 | — |
| combustive_shift | 77 | Gas | Legendary | 2 | 0 | 22 | no | 22.83 | 11.41 | — |
| vapor_barrier | 78 | Gas | Uncommon | 1 | 2 | 0 | yes | 0.00 | 0.00 | — |
| immovable_stance | 79 | Block | Rare | 1 | 0 | 0 | no | 37.83 | 37.83 | blockwyrm |
| chain_seal | 80 | Block | Common | 1 | 0 | 0 | no | 0.00 | 0.00 | — |
| dust_fees | 81 | Block | Epic | 1 | 0 | 0 | no | 0.00 | 0.00 | — |
| solid_strike | 82 | Block | Rare | 2 | 0 | 46 | no | 23.41 | 11.70 | kodiax |
| blockade | 83 | Block | Uncommon | 3 | 2 | 0 | yes | 7.57 | 5.40 | blockwyrm |
| stone_barrage | 85 | Block | Common | 2 | 0 | 13 | no | 17.05 | 8.52 | blockwyrm |
| guard_stance | 86 | Block | Common | 1 | 0 | 0 | no | 37.83 | 37.83 | — |
| rallying_slam | 87 | Block | Epic | 2 | 0 | 52 | no | 35.90 | 17.95 | — |
| proof_shield | 88 | Encrypted | Uncommon | 2 | 0 | 0 | no | 0.00 | 0.00 | — |
| purge_protocol | 89 | Encrypted | Common | 2 | 0 | 0 | no | 9.46 | 4.73 | — |
| verification_lock | 90 | Encrypted | Epic | 1 | 0 | 0 | no | 18.91 | 18.91 | — |
| cipher_shot | 91 | Encrypted | Uncommon | 2 | 0 | 40 | no | 20.58 | 10.29 | keyper |
| key_rotation | 92 | Encrypted | Common | 1 | 0 | 0 | no | 18.91 | 18.91 | keyper |
| system_reset | 94 | Encrypted | Common | 3 | 2 | 0 | no | 0.00 | 0.00 | keyper |
| memory_leak | 95 | Encrypted | Legendary | 2 | 2 | 0 | no | 9.46 | 6.30 | keyper |
| phantom_hack | 96 | Encrypted | Epic | 2 | 0 | 52 | no | 31.35 | 15.68 | — |
| cipher_burst | 97 | Encrypted | Common | 3 | 0 | 17 | no | 14.82 | 8.89 | keyper |
| deflation_mark | 98 | Burned | Rare | 1 | 0 | 0 | no | 18.91 | 18.91 | — |
| scorch_shot | 99 | Burned | Rare | 2 | 0 | 46 | no | 24.54 | 12.27 | — |
| sear_field | 100 | Burned | Epic | 2 | 0 | 0 | no | 9.46 | 4.73 | — |
| hype_burst | 101 | Burned | Common | 2 | 0 | 0 | no | 0.00 | 0.00 | cinislug |
| ash_guard | 102 | Burned | Uncommon | 2 | 2 | 0 | yes | 1.96 | 1.31 | — |
| finish_burn | 103 | Burned | Legendary | 3 | 0 | 60 | no | 20.50 | 12.30 | — |
| ember_shower | 104 | Burned | Uncommon | 4 | 0 | 38 | no | 20.73 | 13.82 | — |
| flame_charge | 105 | Burned | Epic | 2 | 0 | 52 | no | 36.08 | 18.04 | — |
| ember_wall | 106 | Burned | Legendary | 2 | 2 | 0 | yes | 8.87 | 5.91 | cinislug |
| cinder_burst | 107 | Burned | Common | 3 | 0 | 15 | no | 17.00 | 10.20 | cinislug |
| cold_snap | 108 | Frozen | Common | 1 | 0 | 0 | no | 0.00 | 0.00 | crackett |
| lock_assets | 109 | Frozen | Rare | 1 | 0 | 0 | no | 0.00 | 0.00 | — |
| stasis_field | 110 | Frozen | Rare | 2 | 0 | 0 | no | 0.00 | 0.00 | — |
| ice_wall | 111 | Frozen | Uncommon | 2 | 2 | 0 | yes | 6.50 | 4.33 | gilarime |
| frost_shot | 112 | Frozen | Rare | 2 | 0 | 46 | no | 23.59 | 11.79 | gilarime |
| hibernate | 113 | Frozen | Common | 2 | 0 | 0 | no | 38.54 | 19.27 | — |
| frost_shards | 114 | Frozen | Common | 2 | 0 | 11 | no | 17.52 | 8.76 | gilarime |
| chilling_retort | 115 | Frozen | Common | 1 | 0 | 0 | no | 0.00 | 0.00 | gilarime |
| crystal_focus | 116 | Frozen | Common | 0 | 0 | 0 | no | — | — | — |
| rapid_strike | 117 | Forked | Rare | 1 | 0 | 24 | yes | 24.69 | 24.69 | — |
| fork_split | 118 | Forked | Legendary | 4 | 0 | 56 | no | 28.68 | 19.12 | forkrook |
| fork_spray | 119 | Forked | Common | 2 | 0 | 17 | no | 17.79 | 8.89 | forkrook |
| split_volley | 120 | Forked | Uncommon | 3 | 0 | 11 | no | 19.46 | 11.68 | forkrook |
| chain_arc | 121 | Forked | Rare | 3 | 0 | 28 | no | 19.14 | 11.48 | forkrook |
| voltage_rush | 122 | Forked | Mythic | 1 | 0 | 0 | no | -18.91 | -18.91 | — |
| risk_spike | 123 | Forked | Mythic | 1 | 0 | 0 | no | 56.74 | 56.74 | — |
| recoil_strike | 124 | Forked | Uncommon | 4 | 0 | 72 | no | 18.28 | 12.19 | balloom |
| pivot_line | 125 | Forked | Epic | 1 | 0 | 0 | no | 0.00 | 0.00 | — |
| chain_fork | 126 | Forked | Common | 2 | 0 | 12 | no | 18.91 | 9.46 | forkrook |
| charged_relay | 128 | Forked | Epic | 2 | 0 | 0 | no | 3.92 | 1.96 | — |
| surge_recovery | 129 | Forked | Uncommon | 2 | 0 | 0 | no | 11.78 | 5.89 | — |
| extraction_hit | 130 | Mined | Rare | 2 | 0 | 46 | no | 25.01 | 12.51 | minefolk |
| momentum_drill | 131 | Mined | Epic | 2 | 0 | 54 | no | 27.46 | 13.73 | — |
| majority_pressure | 132 | Block | Epic | 2 | 0 | 0 | no | 0.00 | 0.00 | — |
| exploit_window | 133 | Mined | Rare | 1 | 0 | 0 | no | 0.00 | 0.00 | minefolk |
| ore_strike | 134 | Mined | Rare | 2 | 0 | 47 | no | 23.91 | 11.96 | kodiax |
| refinery | 135 | Mined | Rare | 2 | 0 | 0 | no | 47.28 | 23.64 | — |
| deep_dig | 136 | Mined | Uncommon | 4 | 0 | 72 | no | 23.01 | 15.34 | kodiax |
| crystal_extraction | 137 | Mined | Common | 2 | 0 | 0 | no | 0.00 | 0.00 | kodiax |
| deep_reap | 138 | Mined | Legendary | 2 | 0 | 58 | no | 29.72 | 14.86 | hopoch, minefolk |
| pickaxe_flurry | 139 | Mined | Common | 3 | 0 | 12 | no | 18.92 | 11.35 | minefolk, kodiax |
| ore_restoration | 140 | Mined | Uncommon | 2 | 0 | 0 | no | 15.70 | 7.85 | — |
| yield_cycle | 141 | Staked | Rare | 1 | 0 | 0 | no | 75.66 | 75.66 | — |
| stake_heal | 142 | Staked | Uncommon | 2 | 0 | 0 | no | 19.62 | 9.81 | cofi_lootwak |
| compound_guard | 143 | Staked | Uncommon | 2 | 2 | 0 | yes | 7.09 | 4.73 | rattlestake, cofi_lootwak |
| ap_reserve | 144 | Staked | Legendary | 0 | 0 | 0 | no | — | — | rattlestake |
| stake_strike | 146 | Staked | Rare | 2 | 0 | 47 | no | 23.91 | 11.96 | hopoch |
| compound_returns | 147 | Staked | Epic | 2 | 0 | 0 | no | 26.77 | 13.38 | — |
| yield_spike | 148 | Staked | Legendary | 2 | 0 | 56 | no | 37.90 | 18.95 | hopoch |
| interest_strike | 150 | Staked | Epic | 2 | 0 | 18 | no | 31.57 | 15.79 | — |
| precision_strike | 151 | Compressed | Common | 2 | 0 | 34 | no | 18.43 | 9.21 | marrowhead |
| compression_trade | 152 | Compressed | Common | 1 | 0 | 0 | no | 37.83 | 37.83 | humpacked |
| optimize_aim | 153 | Compressed | Common | 1 | 0 | 0 | no | 0.00 | 0.00 | — |
| zip_step | 154 | Compressed | Common | 1 | 0 | 0 | no | 18.91 | 18.91 | — |
| risk_marker | 155 | Compressed | Rare | 1 | 0 | 0 | no | -18.91 | -18.91 | — |
| lean_hit | 156 | Compressed | Rare | 1 | 0 | 25 | no | 25.67 | 25.67 | humpacked |
| compression_burst | 157 | Compressed | Common | 3 | 0 | 18 | no | 18.75 | 11.25 | — |
| zipped_strikes | 158 | Compressed | Common | 2 | 0 | 17 | no | 17.79 | 8.89 | humpacked |
| debuff_script | 160 | Bot | Common | 1 | 0 | 0 | no | 37.83 | 37.83 | — |
| bot_swarm | 161 | Bot | Epic | 2 | 0 | 0 | no | 18.91 | 9.46 | — |
| mev_extract | 162 | Bot | Rare | 2 | 0 | 0 | no | 37.83 | 18.91 | — |
| multi_thread_shot | 164 | Bot | Uncommon | 2 | 0 | 15 | no | 20.61 | 10.31 | kitsauto |
| automation_burst | 165 | Bot | Uncommon | 4 | 0 | 38 | no | 19.55 | 13.03 | — |
| script_loop | 166 | Bot | Common | 2 | 0 | 34 | no | 17.50 | 8.75 | kitsauto |
| recursive_backup | 167 | Bot | Common | 2 | 0 | 0 | no | 15.70 | 7.85 | — |
| thread_lock | 168 | Bot | Legendary | 2 | 0 | 0 | no | 0.00 | 0.00 | — |
| self_repair_protocol | 169 | Bot | Uncommon | 1 | 0 | 0 | no | 23.55 | 23.55 | — |
| defense_corrupt | 170 | Glitched | Common | 1 | 0 | 0 | no | 37.83 | 37.83 | kreechank |
| chaos_strike | 171 | Glitched | Mythic | 2 | 0 | 58 | no | 32.99 | 16.50 | — |
| chaotic_resonance | 172 | Glitched | Rare | 3 | 0 | 54 | no | 18.45 | 11.07 | — |
| bug_payoff | 174 | Glitched | Epic | 2 | 0 | 52 | no | 26.43 | 13.22 | kreechank |
| crash_routine | 175 | Glitched | Legendary | 2 | 0 | 0 | no | 9.46 | 4.73 | — |
| glitch_feedback | 176 | Glitched | Epic | 1 | 0 | 0 | no | -18.91 | -18.91 | — |
| data_scramble | 177 | Glitched | Mythic | 1 | 0 | 0 | no | 75.66 | 75.66 | — |
| bug_fix | 178 | Glitched | Common | 1 | 0 | 0 | no | 15.70 | 15.70 | kreechank |
| glitch_barrage | 179 | Glitched | Mythic | 3 | 0 | 18 | no | 18.81 | 11.29 | — |
| error_correction | 180 | Glitched | Uncommon | 2 | 0 | 0 | no | 11.78 | 5.89 | kreechank |
| shard_partition | 181 | Shard | Epic | 2 | 0 | 0 | no | 0.00 | 0.00 | crackett |
| partition_shot | 182 | Shard | Rare | 2 | 0 | 47 | no | 24.10 | 12.05 | marrowhead |
| team_buffer | 183 | Shard | Uncommon | 3 | 0 | 0 | no | 6.30 | 3.78 | — |
| field_split | 184 | Shard | Legendary | 2 | 0 | 0 | no | 0.00 | 0.00 | marrowhead |
| isolation_tool | 185 | Shard | Common | 1 | 0 | 0 | no | 0.00 | 0.00 | crackett, marrowhead |
| crystal_bash | 188 | Shard | Epic | 2 | 0 | 44 | no | 20.25 | 10.13 | — |
| lattice_guard | 189 | Shard | Uncommon | 2 | 2 | 0 | yes | 0.00 | 0.00 | — |
| shard_scatter | 190 | Shard | Legendary | 4 | 0 | 22 | no | 28.54 | 19.02 | — |
| viral_surge | 191 | Meme | Mythic | 3 | 0 | 54 | no | 36.90 | 22.14 | — |
| dice_roll | 192 | Meme | Common | 1 | 0 | 0 | no | 31.40 | 31.40 | — |
| jackpot_shot | 193 | Meme | Mythic | 2 | 0 | 58 | no | 34.78 | 17.39 | — |
| all_in | 194 | Meme | Mythic | 4 | 2 | 100 | no | -6.46 | -4.85 | — |
| wildcard_swap | 195 | Meme | Common | 2 | 0 | 33 | no | 16.87 | 8.44 | — |
| hype_train | 198 | Meme | Legendary | 2 | 0 | 52 | no | 26.62 | 13.31 | — |
| lucky_scatter | 199 | Meme | Common | 3 | 0 | 17 | no | 14.82 | 8.89 | — |
| meme_magic | 200 | Meme | Uncommon | 2 | 0 | 0 | no | 15.70 | 7.85 | — |
| hammer_sync | 201 | Node | Legendary | 3 | 0 | 80 | no | 27.00 | 16.20 | validape |
| pack_rally | 202 | Node | Uncommon | 3 | 0 | 0 | no | 6.30 | 3.78 | validape |
| cryo_ray | 203 | Frozen | Legendary | 3 | 0 | 80 | no | 27.21 | 16.33 | gilarime |
| blade_flurry | 205 | Bot | Common | 2 | 0 | 12 | no | 18.91 | 9.46 | kitsauto |
| fox_feint | 206 | Bot | Epic | 1 | 999 | 0 | no | 0.00 | 0.00 | kitsauto |
| bean_sip | 207 | Staked | Epic | 1 | 2 | 0 | yes | 10.49 | 10.49 | cofi_lootwak |
| civet_beam | 208 | Staked | Uncommon | 2 | 0 | 12 | no | 12.70 | 6.35 | cofi_lootwak |
| bulwark_blow | 209 | Block | Epic | 3 | 0 | 50 | no | 14.48 | 8.69 | blockwyrm |
| seam_cut | 210 | Shard | Rare | 2 | 0 | 46 | no | 23.41 | 11.70 | crackett |
| packet_skim | 213 | Bot | Common | 1 | 0 | 0 | no | 37.83 | 37.83 | — |
| gas_bump | 214 | Gas | Common | 2 | 0 | 36 | no | 18.41 | 9.21 | deghoul, balloom |

Passives, all 0 AP, none of them in the tempo fit:

| Move | Line | Type | Rarity | Pools |
| --- | ---: | --- | --- | --- |
| turn_start_ap_gain | 46 | None | Epic | — |
| on_hit_momentum | 47 | None | Rare | — |
| on_crit_bonus | 48 | None | Rare | — |
| defensive_reflex | 49 | None | Legendary | — |
| sustain_regen | 50 | None | Rare | — |
| deep_sustain | 51 | None | Rare | — |
| status_resistance | 52 | None | Rare | hopoch |
| emergency_recovery | 53 | None | Rare | — |
| precision_focus | 54 | None | Rare | — |
| reactive_ping | 55 | None | Rare | — |
| low_ap_surge | 56 | None | Rare | — |
| low_ap_burst | 57 | None | Rare | — |
| spite_counter | 58 | None | Rare | — |
| desperation_surge | 59 | None | Epic | — |
| fee_collector | 75 | Gas | Rare | — |
| immutable_ledger | 84 | Block | Legendary | blockwyrm |
| firewall_passive | 93 | Encrypted | Rare | — |
| conductive_counter | 127 | Forked | Legendary | — |
| patience_passive | 145 | Staked | Rare | hopoch |
| stake_refund | 149 | Staked | Epic | — |
| streamlined_flow | 159 | Compressed | Legendary | humpacked |
| automated_pressure | 163 | Bot | Rare | — |
| unstable_code | 173 | Glitched | Rare | — |
| parallel_passive | 186 | Shard | Rare | crackett |
| shattered_armor | 187 | Shard | Rare | — |
| double_or_nothing | 196 | Meme | Mythic | — |
| meme_momentum | 197 | Meme | Mythic | — |
| gecko_guard | 204 | Frozen | Legendary | — |
| uplink | 211 | Node | Uncommon | validape |
| kindling | 212 | Burned | Uncommon | cinislug |


## (d) Outliers and what the CPU clicks

The opening census is 17×16 ordered pairs, mid package N bodies, full HP, one foe. The score is the live one: `power × (attack/defense) × average hits × accuracy / printed AP × 10`, plus 50 when that estimate meets the foe's current HP, plus the chemistry term `(multiplier − 1) × per AP × 2` and +6 on an advantage that would apply. Legality uses the effective cost, so Streamlined Flow and Taxed change what is legal and do not change the printed divisor. The pair order is the seed. No combat RNG is drawn.

At a bar of 2, fourteen species always click one move. The disagreements with a total-damage click are 19 of 272 pairs: Humpacked prints Lean Hit where the total click is Zipped Strikes on 15 foes, Marrowhead prints Partition Shot where the total click is Precision Strike on 2, Forkrook prints Fork Spray where the total click is Chain Fork on 1, and Kitsauto prints Impact Knuckle where the total click is Blade Flurry on 1.

| Species | Bar of 2 | Bar of 4, 6, and 10 |
| --- | --- | --- |
| balloom | gas_bump 16 | gas_bump 16 |
| deghoul | gas_bump 16 | gas_bump 16 |
| blockwyrm | stone_barrage 16 | bulwark_blow 16 |
| cinislug | baseline_shot 16 | cinder_burst 16 |
| crackett | seam_cut 16 | seam_cut 16 |
| forkrook | fork_spray 14, chain_fork 2 | fork_split 16 |
| gilarime | frost_shot 16 | cryo_ray 16 |
| hopoch | yield_spike 16 | yield_spike 16 |
| humpacked | lean_hit 15, zipped_strikes 1 | lean_hit 15, zipped_strikes 1 |
| keyper | cipher_shot 16 | cipher_shot 16 |
| kitsauto | refined_striker 14, multi_thread_shot 2 | same |
| kodiax | ore_strike 16 | ore_strike 16 |
| kreechank | bug_payoff 16 | bug_payoff 16 |
| marrowhead | partition_shot 16 | partition_shot 16 |
| minefolk | deep_reap 16 | deep_reap 16 |
| rattlestake | baseline_shot 16 | baseline_shot 16 |
| validape | baseline_striker 16 | hammer_sync 16 |

The heavies the CPU takes once it can pay are Bulwark Blow, Cinder Burst, Fork Split, Cryo Ray, and Hammer Sync. The heavies it still refuses at a bar of 10 are Gas War, Deep Dig, Cipher Burst, and Pickaxe Flurry.

Gas War loses because it is ranged on a melee body. Against Keyper, Deghoul's Gas Bump estimate scores 301 and Gas War scores 144. Cutting Gas War from 4 AP to 2 AP would still leave it under Gas Bump on that board (144 × 2 = 288). The contact stat is the price. D-18 already bars a power raise.

Deep Dig against the same Keyper scores 293 against Ore Strike's 383. The ratio is the printed powers, 72/4 against 47/2. Cipher Burst scores 220 against Cipher Shot's 311. Pickaxe Flurry scores 195 against Ore Strike's 383. None of those become the click by waiting for a fuller bar.

Humpacked above 70% HP is the one place the printed divisor and the charged cost disagree. Zipped Strikes is legal at 1 AP and Lean Hit is legal at 1 AP. The printed score is 167 for Lean Hit and 123 for Zipped Strikes. The effective-cost score is 167 and 245. The CPU clicks Lean Hit. Scoring the AP actually paid would click Zipped Strikes, and that policy's 1v1 mid count is 90 against the printed policy's 88 (S02, S03). The length sits in the printed divisor. This round does not retune the move to chase the effective-cost click, and it does not ship a scorer change. The AI note already owns the scorer.

At selection AP 1, the same census passes 224 times. Quick Jab is clicked 32 times (Crackett and Rattlestake, 16 each). Lean Hit is clicked 15 times. Zipped Strikes is clicked once, on the foe where the estimate is lethal. Fourteen bodies have nothing legal. That is the D-10 hole on a drained bar. The package N clock regens +2 and spends 2, so it rarely stands on that bar unless a drain put it there.

### One-rival tempo, mid 1v1

Each plan is the only damaging move on that body. The rival is the next species id, clicking its own lowest-AP damaging move. Package N, signature chemistry, greedy resolution. A body whose damaging moves all share one AP has no separate heavy and is omitted (Hopoch, Kitsauto).

| Attacker | Plan | Move | AP | Defender | First KO | Who |
| --- | --- | --- | ---: | --- | ---: | --- |
| balloom | chip | gas_bump | 2 | blockwyrm stone_barrage | 5 | defender |
| balloom | heavy | volatile_shot | 4 | blockwyrm stone_barrage | 5 | defender |
| blockwyrm | chip | stone_barrage | 2 | cinislug baseline_shot | 5 | attacker |
| blockwyrm | heavy | bulwark_blow | 3 | cinislug baseline_shot | 4 | attacker |
| cinislug | chip | baseline_shot | 2 | crackett baseline_jab | 3 | attacker |
| cinislug | heavy | cinder_burst | 3 | crackett baseline_jab | 3 | attacker |
| crackett | chip | baseline_jab | 1 | deghoul gas_bump | 3 | defender |
| crackett | heavy | seam_cut | 2 | deghoul gas_bump | 2 | attacker |
| deghoul | chip | gas_bump | 2 | forkrook fork_spray | 3 | attacker |
| deghoul | heavy | volatile_shot | 4 | forkrook fork_spray | 5 | defender |
| forkrook | chip | fork_spray | 2 | gilarime frost_shot | 3 | defender |
| forkrook | heavy | fork_split | 4 | gilarime frost_shot | 3 | defender |
| gilarime | chip | frost_shot | 2 | hopoch yield_spike | 3 | attacker |
| gilarime | heavy | cryo_ray | 3 | hopoch yield_spike | 3 | attacker |
| humpacked | chip | lean_hit | 1 | keyper cipher_shot | 6 | defender |
| humpacked | heavy | zipped_strikes | 2 | keyper cipher_shot | 5 | attacker |
| keyper | chip | cipher_shot | 2 | kitsauto refined_striker | 3 | attacker |
| keyper | heavy | cipher_burst | 3 | kitsauto refined_striker | 3 | defender |
| kodiax | chip | ore_strike | 2 | kreechank bug_payoff | 3 | defender |
| kodiax | heavy | deep_dig | 4 | kreechank bug_payoff | 4 | defender |
| minefolk | chip | deep_reap | 2 | rattlestake baseline_jab | 2 | attacker |
| minefolk | heavy | pickaxe_flurry | 3 | rattlestake baseline_jab | 6 | attacker |
| rattlestake | chip | baseline_jab | 1 | validape baseline_striker | 5 | defender |
| rattlestake | heavy | baseline_thrust | 2 | validape baseline_striker | 5 | defender |
| validape | chip | baseline_striker | 2 | balloom gas_bump | 5 | defender |
| validape | heavy | hammer_sync | 3 | balloom gas_bump | 4 | attacker |

Read as the attacker KO. Humpacked's Zipped Strikes records the attacker KO on turn 5 where Lean Hit records the defender KO on turn 6. Crackett's Seam Cut records the attacker on turn 2 where Quick Jab records the defender on turn 3. Deghoul's Gas War records the defender on turn 5 where Gas Bump records the attacker on turn 3. Keyper's Cipher Burst hands the KO to the defender on the same turn Cipher Shot was winning it. Minefolk's Pickaxe Flurry arrives on turn 6 where Deep Reap arrived on turn 2. Those are the prices the locks are already holding.

### Fight-length of the live score

Replacing the clock's total-damage choice with the printed damage-per-AP score lengthens the published clock. 1v1 mid goes from 90/272 to 88/272, mean +0.0147. 1v1 late goes from 52/272 to 50/272, mean +0.0735. No gated cell crosses the ceiling (S02). Dividing by the AP actually charged, so Humpacked's Zipped Strikes scores as a 1 AP move while it is discounted, returns 1v1 mid to 90/272 (S03). The printed divisor is the longer of the two.

## (e) Spark and empty-move coverage

Damaging 1 AP moves that exist today, and the decided candy that is still absent:

| Type | In the catalog | In a wild pool | Decided candy, absent |
| --- | --- | --- | --- |
| None | baseline_jab | rattlestake, crackett | quick_shot, twin_tap |
| Node | — | — | — |
| Gas | — | — | — |
| Block | — | — | — |
| Encrypted | — | — | — |
| Burned | — | — | ember_flick |
| Frozen | — | — | — |
| Forked | rapid_strike | — | — |
| Mined | — | — | core_drill |
| Staked | — | — | stake_tap |
| Compressed | lean_hit | humpacked | packed_shot |
| Bot | — | — | — |
| Glitched | — | — | — |
| Shard | — | — | splinter_shot |
| Meme | — | — | — |

<!-- CHECK C-GAP --> <!-- CHECK C-SPARKS-NOW -->

Fourteen of the seventeen clock species have no damaging 1 AP move in the pool: everyone except Crackett, Rattlestake, and Humpacked. At selection AP 1 those fourteen pass. The eight types in the gap column have no 1 AP damaging move even as Candy in the decided roster. Rapid Strike is the Forked priority hit and it is in no pool. Meme has no chemistry and no playable body on this clock. <!-- CHECK C-MEME -->

A measured fill, not a ship candidate: one typed power-16, accuracy 95, 1 AP, non-priority spark added to each of those 14 kits, primary type, no pool edit. The greedy clock barely clicks it, because a bar of 2 can already pay the real chip and the spark's total damage loses. Gated by-turn-2 counts stay at or under the baseline. 1v1 means move longer (mid +0.0294, late +0.0661). Early 2v2 moves from 240 to 242. Jitter on 1v1 mid, seeds 20261105–20261108, is 91, 91, 90, 90, the same four counts as the unedited clock. The pass on the gated cells is the spark staying off the greedy click. It is not a measurement of the spark as the button a drained bar would press. Pool placement is closed by the rarity plan and by the Candy-only decision on D-10. This round does not add the row.

Empty non-passive rows, utility column blank, each id branched in `CombatResolver` or the eligibility service:

| Move | Line | AP | Rarity | What the engine already does |
| --- | ---: | ---: | --- | --- |
| position_swap | 35 | 1 | Common | Priority slot swap with the partner |
| ap_donation | 40 | 2 | Uncommon | Transfer the paid AP to the active partner |
| damage_intercept | 41 | 2 | Uncommon | Take the next single-target hit aimed at the partner |
| effect_relay | 43 | 2 | Uncommon | Move one General debuff from the ally onto self |
| ap_redistribution | 44 | 2 | Uncommon | Move up to 2 AP between allies |
| relay_packet | 61 | 2 | Uncommon | Move one General buff or debuff between allies |

None of them is in a wild pool. None of them is a damaging stub. Building a hit onto Position Swap, or onto any of the five transfer rows, would give the name a second effect. The descriptions already match the id branch. **PROPOSAL: leave the utility column blank and leave them out of every pool.**

## (f) Proposal catalogue

No proposal edits a learn pool. The 3+1+strict-signature band has 0 breaks, starters keep one top rarity, and Ghost and Cofi stay outside the rule. New move definitions are Candy-only under D-10, and this round does not add one. Held items D-16, D-20, D-25, D-26, and D-32 are not equipped. <!-- CHECK C38 --> <!-- CHECK C-DUAL -->

| Id | Change | Pool | D-02 |
| --- | --- | --- | --- |
| P1 | No AP edit on cipher_burst, volatile_shot, chain_arc, yield_spike, bulwark_blow, deep_dig, hammer_sync, fork_split, cinder_burst | none | Baseline stands. S01 |
| P2 | Leave lean_hit at 1 AP, power 25 | Humpacked, already there | The raise to 2 was measured and is not shipped. Greedy delta 0 (S04). Printed-AP CPU 1v1 mid 88 → 90 (S02, S05). Jitter of the raise stays at 90 |
| P3 | Do not add gap_spark, power 16, 1 AP, typed, no priority | none. Would have been Candy on 14 bodies | Not shipped. Gated cells at or under the ceiling, early 2v2 +2 (S06). Jitter matches the baseline's own 91/91/90/90 |
| P4 | Do not put a damaging payload on the six blank support ids | none | No damage and no AP. The grid does not move |
| P5 | Leave gas_bump, ore_strike, and cipher_shot as the clicks at a bar of 10 | already the pools | No AP edit. An unmeasured cut would be the change that makes the heavy the click, and the locks already forbid it |

P2's "not shipped" is the result. The number that was tested is Lean Hit at 2 AP. It does not cross the N ceiling. It does erase the two 1v1 mid fights the current CPU click was holding, and the exposed ratio is the drain premium a 1 AP move is supposed to have. The price stays.

P3's early 2v2 cell is the one that moves the wrong way. The master gate is mid and late, and those pass. The spark still does not ship, because the decided roster is the seven candy sparks and this fill is an eighth-and-beyond set the speed round already kept off the priority bracket.

## (g) Handoff

Paste nothing from this round into `Moves.csv`, the move assets, or a learn pool. Do not relitigate D-18, D-19, D-21, D-22, or D-24. Do not push. Do not open a PR.

**No AP column edits.** Lean Hit stays 1. Cipher Burst stays 3. Gas War stays 4. Deep Dig stays 4. The decided locks stay.

**System Reset card, still the open sentence from v4.** If Cronus accepts it, the description becomes "Strip all target buffs and debuffs." Utility stays `StripAllStatuses`, AP stays 3, recharge stays 2. That paste changes no fight number.

**Already decided, and not in this tree.** When that pass is scheduled, the six 1 AP moves, Core Drill, the zero-AP kit, Double-Spend Guard, Keepalive, the Crystal Focus gate, and the 0-cost Taxed exemption land as Candy. No learn-pool edits. This round does not add an eighth spark family for Node, Gas, Block, Encrypted, Frozen, Bot, Glitched, or Meme.

Re-export `gameplay-manifest.json` only after a CSV edit Cronus actually accepts. This round edits nothing in the repo.

## (h) Questions only Cronus can answer

| # | Question | Default |
| --- | --- | --- |
| 1 | Leave Lean Hit at 1 AP and power 25, including under the exposed Rare ratio of 2.146? | Yes. The raise gives back two 1v1 mid KOs on the CPU clock. |
| 2 | Leave Cipher Burst, Gas War, Chain Arc, Yield Spike, and Bulwark Blow at the decided prices? | Yes. The ratios on this snapshot match the locks. |
| 3 | Add a non-priority 1 AP spark for Node, Gas, Block, Encrypted, Frozen, Bot, Glitched, or Meme? | No. Early 2v2 moves up by two fights, and the decided roster is the seven candy sparks. |
| 4 | Delete System Reset's "skip your next action" sentence? | Yes. Recharge already locks only that move. No AP change. |
| 5 | Should Humpacked's CPU keep dividing by the printed AP, so Lean Hit wins while Zipped Strikes is discounted to 1? | Yes for this round. Scoring the charged AP returns 1v1 mid from 88 to 90. An AI change still has to clear the same gate on its own pass. |
| 6 | Cut Gas War's AP so a melee body will click it? | No. Even at 2 AP the ranged estimate loses to Gas Bump on Deghoul, and D-18 bars a power raise. |

Re-run: `python3 move_cost_curve_v5_check.py <snapshot> MOVE_COST_CURVE_V5_ANALYSIS.md` then `python3 move_cost_curve_v5_sim.py`. The check prints PASS/FAIL per claim. The sim reprints the baseline and the five arms.
