# AI decision quality under master V3

Analysis only. Nothing here is implemented. Items that are not already decided are **PROPOSAL**. No gameplay file was edited. `Docs/GameTheory/` was not read. No pull request.

Source of truth for the engine is the uploaded snapshot (`code/` and `Docs_Combat/`, unzipped to `/tmp/cb`). That zip has no `Moves.csv` and no move assets. The GitHub checkout sheet is older than the snapshot's EditMode tests and older than `MOVE_COST_CURVE_V4_ANALYSIS.md`, which recorded the local sheet on 2026-11-03. Probes use the numbers those snapshot sources state. The checkout is cited only where it disagrees.

Checker: `ai_decision_quality_v3_check.py`. Every fight number below is produced by `ai_decision_quality_v3_sim.py` and re-checked there. The clock is a mean-roll dummy: attack 60, defense 54 unless a probe says otherwise, roll 0.925, crit 6.25% at 1.5x, then floored. It is not the 272-pair N grid. The published by-turn-2 ceilings stay the master's (1v1 `.382 / .331 / .191`, 2v2 `.882 / .853 / .743`). This round does not re-judge D-02.

## (a) Headline

The wild CPU still prices a hit as damage per printed AP. On a neutral 0 AP bar, Aggressive clicks trickle_charge (score 0.1) over lossless_spark (score 0). Spark alone with a bench, Aggressive swaps (score 0.05). Taxed at 0 AP under today's cost, Spark is illegal and the click is none. After the decided 0 cost, Utility still clicks Trickle Charge, because a 0-cost hit adds no damage to its score and a status move still starts at 30. Utility at 2 AP with Crystal Focus ungated clicks crystal_focus (score 40) over gas_bump.

The same hole hides Core Drill. `EstimateDamage` returns 0 when power is 0, so late Blockwyrm drill 23, Lean Hit 14, Aggressive clicks lean_hit_ref. A slower Quick Jab KOs at 16 and Aggressive clicks gas_bump, because Quick Jab's damage per AP is 16.89 and Gas Bump's is 19, and nothing in the score asks who moves first. Live chemistry is on, and targeting misses 4 of 5 constructed boards: a KO in slot 1 is not taken, a resisted KO loses to an advantage hit on a healthy foe, and a 50% wall on slot 0 is ignored.

Memory Leak is the other script. Utility Leak recharge 0 deals 0 damage across 10 turns. The snapshot test requires authored recharge 2, which is the decided 1-turn skip. Utility Leak recharge 2 KOs on turn 10; Aggressive chips to a KO on turn 5. Aggressive never casts Leak. Utility casts it whenever it is legal, because a clean foe makes Leak 38 and Gas Bump 36. Neither personality reads the recharge, the guard, or Automated Pressure.

On a bar of Lean Hit and Gas Bump, both affordable at 2 AP, the damage-per-AP click is Lean Hit. Lean Hit dummy KO in 7 turns, Gas Bump greedy KO in 5. That is the AP waste that is legal under D-29: it is not a Pass. The leftover point never buys a heavier move. Giving the same bar a 4 AP Deep Dig changes the picture. Jab, jab, Deep Dig ties a 2-turn Snap Strike lookahead at 6 turns on 157 HP. The accidental bank pays the jab back before the KO. D-01 lengthens the correct Gas Bump race from 4 turns on 136 HP to 5 turns on 157 HP. The Lean Hit miss stays +2 turns on both clocks. Keyper taper 120 from 102; Blockwyrm taper 192 from 168.

## (b) What the CPU actually scores

Wild battles construct Aggressive unless the encounter says otherwise. The controller turns `AIChemistryContext` on whenever the resolver has a chemistry object. Defensive and Utility exist and are not the default. D-29 still holds for Aggressive: it never passes in order to bank. Defensive and Utility still pass when a block mitigates more than half, costs more than the 2 AP regen, and is not yet affordable.

| Rule | Decided | In this snapshot's code | What the scorer does |
|---|---|---|---|
| Damage estimate | Target defense, and a wall cuts the hit | Target defense is in. Power 0 returns 0. No wall | Aggressive uses the target. Defensive's non-lethal attack still divides by 100 |
| 0 AP hit | Cost 0, and Spark is legal only after a 0 AP start | `GetEffectiveApCost` adds Taxed first, so a 0-cost move becomes 1. No `startedTurnAtZeroAp` | Printed cost 0 makes `DamagePerAP` return 0. Non-damage scores 0.1. Swap scores 0.05 |
| Crystal Focus | Same 0 AP gate. Heal 10% of Core HP | Checkout row is 0 AP, empty policy, heal 10. The gate is not in eligibility | Utility treats it as any status move: 30, plus 10 if the foe has no status |
| Memory Leak | Authorised recharge 2, one skipped turn. The -2 lands next turn start | WP1 test requires recharge 2. GitHub recharge is 0. No scorer reads the timer | Utility's flat 30 beats Gas Bump on a clean foe. Aggressive scores Leak at 0.1 |
| Transaction Tax | Drain 1, Epic, not a steal | WP2 test requires the drain. GitHub text still says the user gains it | Utility scores 39 on a clean foe and does not ask whether the foe has AP, or whether the user is faster |
| Automated Pressure | First foe who targets the holder loses 1 AP, after that foe has paid | `OnTargeted` is in the resolver and the WP2 test. GitHub is still an end-of-turn random stage drop | No personality prices the toll. Equal foes: the click is slot 0, the holder |
| Double-Spend Guard | First hostile drain of the turn takes at most 1. A 2-point Leak lands as 1 | Not in `code/` | The guard does not change a click. Utility still prefers Tax (39) to Leak (38) to Gas Bump (36). Aggressive still chips |
| 1 AP sparks and Core Drill | Candy, not in learn pools. Drill is 10% of full max HP, then mitigation, no attack or defense | Not in the scorer. Drill has power 0 | Any positive damage-per-AP move beats the drill, including into a wall |
| Recharge on the bench | The bench ticks `Recharging` | `TickBenchedRecharge` runs at end of turn | Swap stays 0.05. A legal chip is never given up so a benched attacker can come in |
| Priority | PRIOR acts before the speed block, after swaps | That order is in `BuildActionQueue` | The tag is not in the score |
| D-30 payload scoring | Decided for Utility | Not present | Gain, Drain, Steal, and Transfer are unread |
| D-01 / D-02 | Half taper, and the longer race is kept | Taper formula reproduces Keyper 120 from 102 and Blockwyrm 192 from 168 | The scorer uses current HP for the lethal check and does not know the race got longer |

GitHub Lean Hit power is 46. The local contract used here is power 25 at 1 AP. GitHub Memory Leak recharge is 0. GitHub Deep Dig is 3 AP. The local contract is 72 power at 4 AP. GitHub Hammer Sync is 72 at 2 AP. The local contract is 80 at 3 AP. Scoring the checkout powers would invent a different CPU. The structural bugs (0-cost division, the flat 30, slot 0, no priority, no wall) do not depend on which of those two sheets is equipped.

## (c) Probes

Board, unless a row says otherwise: attack 60, melee defense 54, HP 157, accuracy 95, one action, regen +2, cap 10. Chemistry multiplier is 1.2 / 0.8 when a row says advantage or resist. Oracle damage is the floored mean. Aggressive's own estimate has no roll and no crit, which is why Snap Strike's estimate is 31.67 and the floored mean is 30.

### 0 AP and Taxed

The bar is Spark, Trickle Charge, Backtrace, Crystal Focus, in that order. Decided legality is used except for the Taxed-today row. A neutral foe gives Spark a chemistry score of 0, so the hit scores 0. Trickle Charge scores 0.1. The first 0.1 wins.

| Board | Aggressive | Utility |
|---|---|---|
| 0 AP, flag set, neutral, bench or no bench | trickle_charge at 0.1 | trickle_charge at 40 |
| 0 AP, Spark only, bench present | swap at 0.05 | swap at 1 |
| 0 AP, advantage reaction on | lossless_spark at 19.51 | trickle_charge at 40 |
| 0 AP, Taxed, today's cost | none (Spark illegal) | none |
| 0 AP, Taxed, decided cost 0 | trickle_charge | trickle_charge |
| 2 AP, flag clear, Focus still ungated, Gas Bump on the bar | gas_bump at 190 | crystal_focus at 40 |
| 1 AP, flag set, foe at 20 HP, Spark and Quick Jab | baseline_jab at 168.89 | baseline_jab at 32.78 |

Spark's mean hit on this board floors to 32, which KOs the 20 HP foe. Quick Jab floors to 16 and does not. The CPU spends the point anyway. The lethal +50 is applied to Spark (score 50) and still loses to Jab's damage per AP. Utility does not have the +50 at all.

### Affordable AP, not a Pass

Lean Hit is 25.39 damage per AP on the AI estimate (mean hit 25). Gas Bump is 19 per AP (mean hit 36). At 2 AP both are legal. Aggressive clicks Lean Hit every turn and the dummy falls on turn 7. A greedy click of Gas Bump falls on turn 5. Two extra turns, and the unspent AP is still unspent next turn because nothing on the bar costs 3.

The same Aggressive policy on Quick Jab (16.89 per AP), Snap Strike (15.83 per AP), and Deep Dig (18 per AP, 4 AP, mean hit large enough to matter) clicks jab, jab, then Deep Dig. A lookahead that only sees two turns clicks Snap Strike every turn and never reaches the heavy. Both KOs land on turn 6. The jab is a waste only when the leftover point does not buy a better later click. D-29 already forbids a Pass to force that bank. It does not forbid this cheaper click.

Snap Strike against a foe at 31 HP is the false lethal. The estimate says 31.67, the floored mean is 30, and the false lethal band is HP 31 only. The +50 then scores Snap Strike at 208.3 against Quick Jab at 168.9, so the CPU spends 2 AP on a hit that does not KO. One HP wide. It is not the reason the 0 AP turns go wrong.

### Targeting, walls, priority, the drill

Chemistry off, the action has no target, and the resolver's fallback is the first living foe. The lethal bonus was computed on the low HP foe. The hit still lands on slot 0.

Chemistry on, which is the live controller, a neutral matchup gives every foe the same score, including the +50 if any one of them would die to the un-multiplied estimate. Strict greater-than keeps the first action. Slot 0 wins the tie. A 20 HP foe in slot 1 stays at 20. The 36-point hit lands on the 157 HP body.

An advantage foe at full HP against a resisted foe at 20 HP flips the other way. The chemistry term is large enough to move the click, and the lethal bonus was attached to every copy of the move rather than to the foe who actually dies. The resisted foe takes a floored 28, which is the KO. The CPU hits the healthy foe for 43.

A 50% wall on slot 0 is ignored. Both foes are at 80 HP, so the vulnerable-target tie is also slot 0. The open foe would take 36. The walled foe takes 18. Defensive's non-lethal path is a separate miss: it still divides by 100, so into melee defense 90 and ranged defense 40 it prefers Snap Strike (mean 18) to Pulse Shot (mean 35).

Priority is the speed case. The user is slower, the foe's hit KOs the user, and Quick Jab is PRIOR so it would land in the priority block. Jab's mean of 16 KOs a 16 HP foe. Gas Bump's mean of 36 would also KO, but only if the user lived to the speed block. Aggressive clicks Gas Bump.

Core Drill on the master's late Blockwyrm row (249 HP, defense 97) floors to 23 after the 10% and the 95 accuracy. Lean Hit floors to 14. The drill's AI estimate is 0, its damage per AP is 0, and Lean Hit scores 14.69 per AP. The CPU clicks Lean Hit. That is the tank the drill was written for.

### Drains

| Script | Clicks in 10 turns or until KO | Result |
|---|---|---|
| Aggressive, Leak recharge 0 or 2, plus Gas Bump, Spark, Focus | 5 Gas Bump | KO on turn 5. Leak casts: 0 |
| Utility, Leak recharge 0, same bar, decided gate so Focus is off at 2 AP | 10 Leak | Foe still at 157. Zero damage |
| Utility, Leak recharge 2 | 5 Leak, 5 Gas Bump | KO on turn 10 |

Leak scores 38 on a clean foe (30, plus 10 because no status is on them, minus the 2 AP). Gas Bump scores 36. A drain does not add a status in this model, so the clean-target bonus never turns off and Utility keeps Leaking. Recharge 2 is what inserts the chip turns. Recharge 0, which is still the GitHub row, is a 10-turn stall on a foe that does not even hit back.

Automated Pressure: two equal foes, the holder in slot 0, the user faster. The toll would take 1 AP after the user pays, so the equal hit belongs on the other foe. Aggressive clicks the holder. Double-Spend Guard does not move Utility off Transaction Tax or Aggressive off Gas Bump. Tax is the drain that still fully lands through the guard. Leak's second point would be cut. The CPU does not know that. It prefers Tax because Tax costs 1 and Leak costs 2.

Fee Collector's new highest-AP target is also unread. The CPU does not keep its own AP under the holder's in order to skip the toll, and it does not aim a same-turn Tax at the body Fee Collector will not reach.

Bench recharge does not create a new reason to stay in. The tick means a swapped-out Leak keeps cooling. The miss is the opposite: swap at 0.05 never beats a legal chip, so a ready benched attacker stays benched while the active body clicks Lean Hit. That was already true before the bench tick. The tick removes the old reason to stay in only to finish a cooldown, and no scorer was using that reason anyway.

## (d) Proposals

Ranked. The first four are scoring changes in the personalities that already exist. None of them add a Pass for the wild CPU.

1. **PROPOSAL.** Score a damaging move with printed cost 0 as the hit, not as damage divided by AP. On a 0 AP turn, that hit outranks a 0.1 status click and a 0.05 swap. Keep the decided gate: Spark, Trickle Charge, Backtrace, and Crystal Focus are legal only when the turn started at 0 AP. Do this in the same change as the cost fix. Today's cost makes the move illegal while Taxed, so a scorer-only patch never sees it at 0 AP. After the cost fix, Utility's `effectiveCost > 0` branch still records 0 damage and Trickle Charge still wins.
2. **PROPOSAL, and D-30 is already decided.** Replace Utility's flat 30 with the AP the payload actually moves. A clean-foe Leak at 38 must not beat Gas Bump at 36. Crystal Focus at 40 must not beat a chip at full HP while the gate is still absent. Do not cast Leak on a turn a legal hit KOs. Recharge belongs in the score: a move that will be illegal next turn is worth less than the same drain every turn. The recharge-0 script is 10 turns of 0 damage. Recharge 2 still doubles this dummy (turn 10 against turn 5) because Utility spends every legal turn on Leak.
3. **PROPOSAL.** Put the lethal bonus on the foe the action will hit, and break a tied chemistry score toward that foe. An untargeted action is resolved to slot 0, so either stamp the vulnerable slot onto the action or stop adding the +50 when the action does not name that slot. Multiply the estimate by the preview's damage multiplier and by the wall. The walled probe is 18 against an open 36. The live neutral probe leaves a 20 HP foe unkilled.
4. **PROPOSAL.** If the user is slower and a PRIOR move KOs, take it. Quick Jab at 16.89 per AP loses to Gas Bump at 19, and the user dies in the speed block holding the bigger number. This is a one-ply read of the queue order the resolver already uses. It is not a Pass.
5. **PROPOSAL.** Estimate Core Drill as 10% of the target's full max HP, then the same mitigation a melee contact hit would take, with no attack and no defense. On late Blockwyrm that is 23 against Lean Hit's 14. Until that estimate exists, the drill is a dead button on any bar that also has a real chip.
6. **PROPOSAL.** When two affordable moves are on the bar and the unspent AP does not reach a heavier move, score the click by the hit, not by the hit per AP. Lean Hit versus Gas Bump is the case: 7 turns against 5. Do not add a wild Pass to bank. The Deep Dig trace is why: jab, jab, Deep Dig ties the two-turn lookahead at 6 turns, and D-29 already closed the Pass.
7. **PROPOSAL.** A drain into Double-Spend Guard scores the AP that will land. Leak's 2 becomes 1, and a second drain in that turn scores 0. Automated Pressure scores 1 AP against the user when the user is the first foe who will target the holder, and 0 when someone faster already will. Fee Collector scores 1 against the user when the user is the highest AP on the side and above the holder. None of these are on the wild learn pools. They still decide the click once Candy puts them on a CPU bar, or once a boss kit does.
8. **PROPOSAL.** Defensive's non-lethal attack should use the target-defense estimate Aggressive already uses. The 100-defense path picks an 18-point melee hit over a 35-point ranged hit. Leave the 20% swap and the 40% heal where they are unless a live encounter is actually assigned Defensive. This snapshot's controller default is Aggressive.

Not proposed: teaching the wild CPU to Pass, teaching it partner borrow while D-16 is held, or retuning powers. The 272-pair gate was not re-run. A scorer that starts clicking Spark, the drill, and Leak less often can move fight length, and that still has to clear M6 before it ships.

## (e) Questions only the designer can answer

1. On a 0 AP turn whose bar has both Lossless Spark and Trickle Charge, is Spark the click whenever its hit is larger than the extra AP Trickle Charge would add next turn?
2. Is a bench swap ever the right 0 AP click while Spark is legal, or only when no 0 AP hit is on the bar?
3. D-29 forbids a Pass to bank. Clicking Lean Hit and leaving 1 AP, when Gas Bump was affordable and nothing costs 3, is not a Pass. Is that leftover a miss?
4. Should the wild CPU ever spend Memory Leak on a turn a legal hit would KO? Utility does. Aggressive does not.
5. Automated Pressure drains the first foe who targets the holder. When the other foe is an equal hit, should the faster CPU avoid the holder?
6. Crystal Focus is still ungated in eligibility, and Utility clicks it at full HP. Is that in scope for the AI pass before the gate lands, or only after?
7. Partner borrow is still held. Confirm the CPU is not taught to borrow in this pass.
