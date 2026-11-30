# AI decision quality v4

Docs only. Nothing here is implemented. Items that are not already decided are **PROPOSAL**. The repo was not edited. `Docs/GameTheory/` was not read.

Source of truth: the unzipped combat snapshot at `/tmp/cb_snap` (local tree, 2026-11-02 ~10:14). Seed `20261102`. Every fight number is written by `ai_decision_quality_v4_sim.py`. Every current-code claim is re-checked by `ai_decision_quality_v4_check.py`.

## (a) Headline

The wild CPU is not ready to play the master V3 kit, and D-02 still holds for that CPU on the N clock. Queued Aggressive, the brain wild fights actually run, does not push an unjittered gated by-turn-2 share over the reproduced N ceiling and does not stall. The click is still the chip. About 34% of those clicks are still dominated by a one-ply oracle, because the estimate is not the real hit. Lossless Spark, `core_drill`, and Memory Leak are mis-priced, so the new cards do not do the work a player would, and they also do not shorten the race. The hottest of four +/-3% seeds touches one fight over the ceiling in mid 1v1 (0.3346) and late 2v2 (0.7463). That is noise. The point estimate stays a pass.

Reproduced N by-turn-2, 1v1 early/mid/late 0.3824 / 0.3309 / 0.1912, 2v2 0.8824 / 0.8529 / 0.7426. Published match: yes.

Under the CPU, the six 1 AP moves, `core_drill` at 10%, and the spark trio do not fail a gated M6 cell. The CPU leaves them on the shelf, so the race stays on the chip. That is a quality miss. It is not a shorter race. Immediate greedy with the six plus the drill matches the late 2v2 ceiling. Queued greedy late 2v2 is two KOs over that ceiling (both hits land on the same target). Two fights is the early twin-tap shape. It is not a CPU failure, and it is inside the jitter band of the neighbouring cells, so the call on that one cell is neutral.

The opening-Leak mirror is a script, not the wild CPU. On the stress kit the greedy script leaks on turn 1 from both sides in 272 of 272 1v1 fights, and the 1v1 stress cells stall. Queued Aggressive arm A does that in 0 fights. Arm B does it in 0. Utility arm A, the boss brain with the flat +30, does it in 12. Wild learn-pool Aggressive Memory Leak casts on the mid 1v1 full-pool grid: 0.

Top AI changes, all **PROPOSAL**, smallest scoring edits first:

1. Score a 0 AP damaging move and `core_drill` as the hit. `DamagePerAP` returns 0 when `apCost` is 0, and `EstimateDamage` returns 0 when `basePower` is 0, so Spark and the drill lose to any chip and lose to a utility scored at 0.1. Gate the 0 AP moves on `startedTurnAtZeroAp` or the same formula dead-casts them at 1 or 2 AP.
2. Replace Utility's flat +30 with the payload. D-30 is already decided and it is not in `UtilityStatusAI`. With defense now inside the estimate, a real chip often outscores that 30, so the quiet lines stay on the chip. The 30 is still the whole score of AP Reserve (39 on the probe) and it is why a gated 0-cost utility gets clicked when the chip is unaffordable.
3. Do not cast Memory Leak on a turn a legal hit KOs. Arm B does this. It does not ask the wild CPU to Pass.
4. Multiply the estimate by the foe's wall and by Defensive Reflex's 20% when those are up. The snapshot estimate already divides by defense and already reads Bulwark's attack override. It still ignores the wall, which is the rest of AI-01.
5. Score Double-Spend Guard as a smaller drain, and score Keepalive only while someone is Drained. Leave the wild CPU with no Pass (D-29). Do not teach it to bank a heavy. Partner borrow (r) stays off the wild CPU while D-16 is held.

## (b) Port and what the snapshot already implements

The Python scorer is Aggressive and Utility from this snapshot, with chemistry on. Weights checked against the source: damage-per-AP times 10 [C03], lethal +50 [C04], non-damage 0.1 [C05], swap 0.05 [C06], strict greater-than [C08], damage-per-AP of a 0-cost move is 0 [C02]. Utility +30 [C09], status times 15 [C10], debuff stage times 10 [C11], clean target +10 [C12], support +15 [C13], damage estimate over cost times 2 [C14], status times 20 [C15], cost penalty 1 per AP [C16], boss +60 [C17], swap 1 [C18], Pass 0 [C19]. Chemistry is `(multiplier - 1) * per-AP * 2` plus 4 or 6 [C22]. Hammer Sync is 3 AP and power 80 [C48]. Quick Jab carries PRIOR [C49]. Crystal Focus is 0 AP and heals 10% [C42]. The published ceilings are the ones in the master [C43]. GainAP, DrainAP, Steal, and Transfer are not read. Today's effective cost of a 0-cost move while Taxed is 1; the decided package cost is 0. Probes:

| Probe | Result |
|---|---|
| Bulwark estimate | 110.0 (hand 110.0, legacy /100 27.0, match True) |
| Utility Tax vs the chip | tax 39.0, leak 38.0, beats chip False |
| Aggressive chip vs Leak | bulwark_blow 352.0 vs leak 0.1 |
| Spark at 2 AP vs chip | A 0.0 B 50.6667 chip 352.0 spark wins A False |
| Spark at 0 AP | A 0.0 B 50.6667 |
| Drill into a 50% wall | A score 4.0 (estimate 0.0) B score 80.0 expected 7.6 chip oracle 55.8 drill oracle 7.6 |
| Tie | first bulwark_blow picked bulwark_blow first wins True |
| Wild Rest | picked stone_barrage passed False |
| Taxed 0-cost | today 1 decided 0 |
| AP Reserve Utility | A 39.0 B 1.0 |

Swap scores are not on this grid (no bench): Aggressive 0.05, Utility 1, Utility Pass 0. Those are the returns in the source. [C06] [C18] [C19]

What is already in the snapshot, and what this round only layers in the sim:

| Package | Snapshot | Check |
|---|---|---|
| AI-01 estimate | Target defense and Bulwark's MeleeDef override are in. No +1, no 0.925, no wall. | C01 C38 C55 C56 |
| AI-03 payloads / D-30 | Decided. Utility still adds 30 and does not read Gain, Drain, Steal, or Transfer. | C09 C21 C41 |
| D-29 no wild bank | Already true. Aggressive never calls the block bank and scores Pass only when nothing is legal. | C07 C40 |
| Wild / boss / intro / manual | Authoritative Aggressive. Cofi personality 3 (Utility). Intro 1. Manual 4 (Random). Difficulty is unread. | C24 C25 C26 C27 C28 C29 C30 |
| Fee Collector | Still the first opposing actor in the queue, not TurnStart, not highest AP. It is in no learn pool. Regen is 2 and the cap is 10. | C35 C34 C39 |
| Memory Leak recharge | CSV recharge 0. The sim uses the decided 1-turn skip. | C31 C32 |
| Transaction Tax | In Deghoul's pool. Steal 1. The CPU does not score the steal. | C33 |
| Automated Pressure / Reflex | CSV is still the random end-of-turn drop, and Reflex still drains itself. | C53 C54 |
| AP Router | CSV is still 2 AP, 'move up to 2'. The sim's router arm uses the decided 1 AP gift of 2. | C52 |
| Rest cleanse | Pass logs the pass. It does not clear Taxed and it does not cleanse. | C51 |
| WP8 ids | No `startedTurnAtZeroAp`, no `OnTargeted`, no `double_spend_guard` in the scripts. The kit is sim-only. | C36 C37 C50 |
| Low AP Burst / on-crit | Low AP Burst is still Speed +3. `on_crit_bonus` is already OnCrit GainAP 1 in the CSV. The CPU scores neither payload. | C57 C58 |
| 0-cost and Taxed | A 0 AP move with Taxed costs 1 today. The decided rule costs 0 and leaves Taxed up. | C23 |

Tiers, from the code rather than from a new personality: there is still no difficulty switch. Rookie would be Dumb and nothing in the checked encounters asks for it. Standard is Aggressive, and D-29 keeps the Pass off. Elite is not assigned. Boss is Utility plus the existing +60 on a boss-only move, which this grid does not field because Cofi is outside the 17. Defensive is implemented, banks for a block above 50% that costs more than 2, and is on no checked encounter. [C20] [C44] [C45] [C46]

## (c) Tables

The reproduced ceiling is the immediate greedy clock (`hp.clock`), 272 ordered pairs, mirrors skipped. M6 gates mid and late. Early is a report. NEUTRAL means the share is over the ceiling by at most one fight, or every +/-3% jitter seed is back under the ceiling. The main grid has no roll, so a clean PASS or FAIL is not a confidence interval. Jitter is the sensitivity.

### Reproduced N baseline

| Mode | Band | Clock | Published | Match | Median | Past 7 |
|---|---|---|---|---|---|---|
| 1v1 | early | 0.3824 | 0.382 | yes | 3.0 | 0.0000 |
| 1v1 | mid | 0.3309 | 0.331 | yes | 3.0 | 0.0074 |
| 1v1 | late | 0.1912 | 0.191 | yes | 3.0 | 0.0147 |
| 2v2 | early | 0.8824 | 0.882 | yes | 2.0 | 0.0000 |
| 2v2 | mid | 0.8529 | 0.853 | yes | 2.0 | 0.0000 |
| 2v2 | late | 0.7426 | 0.743 | yes | 2.0 | 0.0000 |

Immediate loop versus `hp.clock`, early 1v1 mismatched turns: 0. The immediate clock loop matches hp.clock on every early 1v1 pair.

### M6 and M4

Queued selection is how the CPU actually commits: every active picks on the turn-start board, then the queue resolves in speed order. Immediate selection is the gate clock: the later Chainling sees the earlier hit and can retarget. Chooser-only rows keep immediate resolution so the only change is the score.

| Arm | Mode | Band | By t2 | Share | Ceiling | Delta | Median | Past 7 | M4 | M6 | M1 | M1b | M2 | Regret | Dominated | Blunders |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| q_cpu_a | 1v1 | early | 98/272 | 0.3603 | 0.3824 | -0.0221 | 3.000 | 0.0000 | ok | report | 8 | 0 | 0.0000 | 7.4131 | 0.3383 | 0.0000 |
| q_cpu_a | 2v2 | early | 238/272 | 0.8750 | 0.8824 | -0.0074 | 2.000 | 0.0000 | ok | report | 6 | 0 | 0.0000 | 10.6496 | 0.3603 | 0.0000 |
| q_cpu_a | 1v1 | mid | 86/272 | 0.3162 | 0.3309 | -0.0147 | 3.000 | 0.0000 | ok | PASS | 8 | 0 | 0.0000 | 7.2900 | 0.3403 | 0.0000 |
| q_cpu_a | 2v2 | mid | 228/272 | 0.8382 | 0.8529 | -0.0147 | 2.000 | 0.0000 | ok | PASS | 6 | 0 | 0.0000 | 10.5921 | 0.3605 | 0.0000 |
| q_cpu_a | 1v1 | late | 50/272 | 0.1838 | 0.1912 | -0.0074 | 4.000 | 0.0221 | ok | PASS | 10 | 0 | 0.0000 | 7.6560 | 0.3615 | 0.0000 |
| q_cpu_a | 2v2 | late | 202/272 | 0.7426 | 0.7426 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 6 | 0 | 0.0000 | 10.4992 | 0.3720 | 0.0000 |
| q_cpu_b | 1v1 | early | 98/272 | 0.3603 | 0.3824 | -0.0221 | 3.000 | 0.0000 | ok | report | 8 | 0 | 0.0000 | 7.4131 | 0.3383 | 0.0000 |
| q_cpu_b | 2v2 | early | 238/272 | 0.8750 | 0.8824 | -0.0074 | 2.000 | 0.0000 | ok | report | 6 | 0 | 0.0000 | 10.6496 | 0.3603 | 0.0000 |
| q_cpu_b | 1v1 | mid | 86/272 | 0.3162 | 0.3309 | -0.0147 | 3.000 | 0.0000 | ok | PASS | 8 | 0 | 0.0000 | 7.2900 | 0.3403 | 0.0000 |
| q_cpu_b | 2v2 | mid | 228/272 | 0.8382 | 0.8529 | -0.0147 | 2.000 | 0.0000 | ok | PASS | 6 | 0 | 0.0000 | 10.5921 | 0.3605 | 0.0000 |
| q_cpu_b | 1v1 | late | 50/272 | 0.1838 | 0.1912 | -0.0074 | 4.000 | 0.0221 | ok | PASS | 10 | 0 | 0.0000 | 7.6560 | 0.3615 | 0.0000 |
| q_cpu_b | 2v2 | late | 202/272 | 0.7426 | 0.7426 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 6 | 0 | 0.0000 | 10.4992 | 0.3720 | 0.0000 |
| q_vs_a | 1v1 | early | 98/272 | 0.3603 | 0.3824 | -0.0221 | 3.000 | 0.0037 | ok | report | 8 | 0 | 0.0000 | 7.1144 | 0.3012 | 0.0000 |
| q_vs_a | 2v2 | early | 239/272 | 0.8787 | 0.8824 | -0.0037 | 2.000 | 0.0000 | ok | report | 6 | 0 | 0.0000 | 10.3401 | 0.3201 | 0.0000 |
| q_vs_a | 1v1 | mid | 87/272 | 0.3199 | 0.3309 | -0.0110 | 3.000 | 0.0037 | ok | PASS | 8 | 0 | 0.0000 | 6.9887 | 0.3024 | 0.0000 |
| q_vs_a | 2v2 | mid | 228/272 | 0.8382 | 0.8529 | -0.0147 | 2.000 | 0.0000 | ok | PASS | 6 | 0 | 0.0000 | 10.2590 | 0.3194 | 0.0000 |
| q_vs_a | 1v1 | late | 51/272 | 0.1875 | 0.1912 | -0.0037 | 3.500 | 0.0184 | ok | PASS | 10 | 0 | 0.0000 | 7.2746 | 0.3134 | 0.0000 |
| q_vs_a | 2v2 | late | 202/272 | 0.7426 | 0.7426 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 6 | 0 | 0.0000 | 10.2695 | 0.3313 | 0.0000 |
| i_cpu_a | 1v1 | early | 104/272 | 0.3824 | 0.3824 | 0.0000 | 3.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 7.6104 | 0.3356 | 0.0000 |
| i_cpu_a | 2v2 | early | 238/272 | 0.8750 | 0.8824 | -0.0074 | 2.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 11.2694 | 0.3614 | 0.0000 |
| i_cpu_a | 1v1 | mid | 88/272 | 0.3235 | 0.3309 | -0.0074 | 3.000 | 0.0074 | ok | PASS | 0 | 0 | 0.0000 | 7.3679 | 0.3363 | 0.0000 |
| i_cpu_a | 2v2 | mid | 232/272 | 0.8529 | 0.8529 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 11.1625 | 0.3538 | 0.0000 |
| i_cpu_a | 1v1 | late | 50/272 | 0.1838 | 0.1912 | -0.0074 | 3.500 | 0.0221 | ok | PASS | 0 | 0 | 0.0000 | 7.6855 | 0.3581 | 0.0000 |
| i_cpu_a | 2v2 | late | 202/272 | 0.7426 | 0.7426 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 11.0668 | 0.3634 | 0.0000 |
| i_cpu_b | 1v1 | early | 104/272 | 0.3824 | 0.3824 | 0.0000 | 3.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 7.6104 | 0.3356 | 0.0000 |
| i_cpu_b | 2v2 | early | 238/272 | 0.8750 | 0.8824 | -0.0074 | 2.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 11.2694 | 0.3614 | 0.0000 |
| i_cpu_b | 1v1 | mid | 88/272 | 0.3235 | 0.3309 | -0.0074 | 3.000 | 0.0074 | ok | PASS | 0 | 0 | 0.0000 | 7.3679 | 0.3363 | 0.0000 |
| i_cpu_b | 2v2 | mid | 232/272 | 0.8529 | 0.8529 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 11.1625 | 0.3538 | 0.0000 |
| i_cpu_b | 1v1 | late | 50/272 | 0.1838 | 0.1912 | -0.0074 | 3.500 | 0.0221 | ok | PASS | 0 | 0 | 0.0000 | 7.6855 | 0.3581 | 0.0000 |
| i_cpu_b | 2v2 | late | 202/272 | 0.7426 | 0.7426 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 11.0668 | 0.3634 | 0.0000 |
| i_greedy | 1v1 | early | 104/272 | 0.3824 | 0.3824 | 0.0000 | 3.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| i_greedy | 2v2 | early | 240/272 | 0.8824 | 0.8824 | 0.0000 | 2.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| i_greedy | 1v1 | mid | 90/272 | 0.3309 | 0.3309 | 0.0000 | 3.000 | 0.0074 | ok | PASS | 0 | 0 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| i_greedy | 2v2 | mid | 232/272 | 0.8529 | 0.8529 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| i_greedy | 1v1 | late | 52/272 | 0.1912 | 0.1912 | 0.0000 | 3.000 | 0.0147 | ok | PASS | 0 | 0 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| i_greedy | 2v2 | late | 202/272 | 0.7426 | 0.7426 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| i_wp8_g | 1v1 | early | 104/272 | 0.3824 | 0.3824 | 0.0000 | 3.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| i_wp8_g | 2v2 | early | 242/272 | 0.8897 | 0.8824 | 0.0074 | 2.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| i_wp8_g | 1v1 | mid | 90/272 | 0.3309 | 0.3309 | 0.0000 | 3.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| i_wp8_g | 2v2 | mid | 230/272 | 0.8456 | 0.8529 | -0.0074 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| i_wp8_g | 1v1 | late | 52/272 | 0.1912 | 0.1912 | 0.0000 | 3.000 | 0.0221 | ok | PASS | 0 | 0 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| i_wp8_g | 2v2 | late | 202/272 | 0.7426 | 0.7426 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| wp8_g | 1v1 | early | 98/272 | 0.3603 | 0.3824 | -0.0221 | 3.000 | 0.0000 | ok | report | 8 | 0 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| wp8_g | 2v2 | early | 242/272 | 0.8897 | 0.8824 | 0.0074 | 2.000 | 0.0000 | ok | report | 6 | 0 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| wp8_g | 1v1 | mid | 88/272 | 0.3235 | 0.3309 | -0.0074 | 3.000 | 0.0000 | ok | PASS | 8 | 0 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| wp8_g | 2v2 | mid | 228/272 | 0.8382 | 0.8529 | -0.0147 | 2.000 | 0.0000 | ok | PASS | 6 | 0 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| wp8_g | 1v1 | late | 52/272 | 0.1912 | 0.1912 | 0.0000 | 3.000 | 0.0147 | ok | PASS | 10 | 0 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| wp8_g | 2v2 | late | 204/272 | 0.7500 | 0.7426 | 0.0074 | 2.000 | 0.0000 | ok | FAIL | 6 | 0 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| wp8_a | 1v1 | early | 92/272 | 0.3382 | 0.3824 | -0.0441 | 3.000 | 0.0074 | ok | report | 2 | 0 | 0.0000 | 10.0212 | 0.4211 | 0.0000 |
| wp8_a | 2v2 | early | 236/272 | 0.8676 | 0.8824 | -0.0147 | 2.000 | 0.0000 | ok | report | 2 | 0 | 0.0000 | 13.6623 | 0.4237 | 0.0000 |
| wp8_a | 1v1 | mid | 86/272 | 0.3162 | 0.3309 | -0.0147 | 3.000 | 0.0074 | ok | PASS | 2 | 0 | 0.0000 | 10.0819 | 0.4191 | 0.0000 |
| wp8_a | 2v2 | mid | 228/272 | 0.8382 | 0.8529 | -0.0147 | 2.000 | 0.0000 | ok | PASS | 2 | 0 | 0.0000 | 13.9350 | 0.4358 | 0.0000 |
| wp8_a | 1v1 | late | 50/272 | 0.1838 | 0.1912 | -0.0074 | 4.000 | 0.0294 | ok | PASS | 4 | 0 | 0.0000 | 10.3742 | 0.4308 | 0.0000 |
| wp8_a | 2v2 | late | 200/272 | 0.7353 | 0.7426 | -0.0074 | 2.000 | 0.0000 | ok | PASS | 2 | 0 | 0.0000 | 13.2735 | 0.4346 | 0.0000 |
| wp8_b | 1v1 | early | 92/272 | 0.3382 | 0.3824 | -0.0441 | 3.000 | 0.0074 | ok | report | 2 | 0 | 0.0000 | 10.0201 | 0.4211 | 0.0000 |
| wp8_b | 2v2 | early | 236/272 | 0.8676 | 0.8824 | -0.0147 | 2.000 | 0.0000 | ok | report | 2 | 0 | 0.0000 | 13.6623 | 0.4237 | 0.0000 |
| wp8_b | 1v1 | mid | 86/272 | 0.3162 | 0.3309 | -0.0147 | 3.000 | 0.0074 | ok | PASS | 2 | 0 | 0.0000 | 10.1975 | 0.4195 | 0.0000 |
| wp8_b | 2v2 | mid | 228/272 | 0.8382 | 0.8529 | -0.0147 | 2.000 | 0.0000 | ok | PASS | 2 | 0 | 0.0000 | 14.0537 | 0.4361 | 0.0000 |
| wp8_b | 1v1 | late | 50/272 | 0.1838 | 0.1912 | -0.0074 | 4.000 | 0.0368 | ok | PASS | 4 | 0 | 0.0000 | 10.4601 | 0.4310 | 0.0000 |
| wp8_b | 2v2 | late | 200/272 | 0.7353 | 0.7426 | -0.0074 | 2.000 | 0.0000 | ok | PASS | 2 | 0 | 0.0000 | 13.3788 | 0.4346 | 0.0000 |
| spark_g | 1v1 | early | 98/272 | 0.3603 | 0.3824 | -0.0221 | 3.000 | 0.0000 | ok | report | 8 | 0 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| spark_g | 2v2 | early | 240/272 | 0.8824 | 0.8824 | 0.0000 | 2.000 | 0.0000 | ok | report | 6 | 0 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| spark_g | 1v1 | mid | 88/272 | 0.3235 | 0.3309 | -0.0074 | 3.000 | 0.0000 | ok | PASS | 8 | 0 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| spark_g | 2v2 | mid | 228/272 | 0.8382 | 0.8529 | -0.0147 | 2.000 | 0.0000 | ok | PASS | 6 | 0 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| spark_g | 1v1 | late | 52/272 | 0.1912 | 0.1912 | 0.0000 | 3.000 | 0.0147 | ok | PASS | 10 | 0 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| spark_g | 2v2 | late | 202/272 | 0.7426 | 0.7426 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 6 | 0 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| spark_a | 1v1 | early | 98/272 | 0.3603 | 0.3824 | -0.0221 | 3.000 | 0.0000 | ok | report | 12 | 0 | 0.0000 | 7.5350 | 0.3407 | 0.0025 |
| spark_a | 2v2 | early | 238/272 | 0.8750 | 0.8824 | -0.0074 | 2.000 | 0.0000 | ok | report | 10 | 0 | 0.0000 | 10.7495 | 0.3623 | 0.0020 |
| spark_a | 1v1 | mid | 86/272 | 0.3162 | 0.3309 | -0.0147 | 3.000 | 0.0000 | ok | PASS | 12 | 0 | 0.0000 | 7.4007 | 0.3426 | 0.0023 |
| spark_a | 2v2 | mid | 228/272 | 0.8382 | 0.8529 | -0.0147 | 2.000 | 0.0000 | ok | PASS | 10 | 0 | 0.0000 | 10.6847 | 0.3624 | 0.0019 |
| spark_a | 1v1 | late | 50/272 | 0.1838 | 0.1912 | -0.0074 | 4.000 | 0.0221 | ok | PASS | 18 | 0 | 0.0000 | 7.8274 | 0.3654 | 0.0039 |
| spark_a | 2v2 | late | 202/272 | 0.7426 | 0.7426 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 10 | 0 | 0.0000 | 10.5736 | 0.3737 | 0.0017 |
| spark_b | 1v1 | early | 98/272 | 0.3603 | 0.3824 | -0.0221 | 3.000 | 0.0000 | ok | report | 8 | 0 | 0.0000 | 7.4225 | 0.3383 | 0.0000 |
| spark_b | 2v2 | early | 238/272 | 0.8750 | 0.8824 | -0.0074 | 2.000 | 0.0000 | ok | report | 6 | 0 | 0.0000 | 10.6496 | 0.3603 | 0.0000 |
| spark_b | 1v1 | mid | 86/272 | 0.3162 | 0.3309 | -0.0147 | 3.000 | 0.0000 | ok | PASS | 8 | 0 | 0.0000 | 7.4302 | 0.3410 | 0.0000 |
| spark_b | 2v2 | mid | 228/272 | 0.8382 | 0.8529 | -0.0147 | 2.000 | 0.0000 | ok | PASS | 6 | 0 | 0.0000 | 10.7251 | 0.3610 | 0.0000 |
| spark_b | 1v1 | late | 50/272 | 0.1838 | 0.1912 | -0.0074 | 4.000 | 0.0294 | ok | PASS | 10 | 0 | 0.0000 | 7.7628 | 0.3620 | 0.0000 |
| spark_b | 2v2 | late | 202/272 | 0.7426 | 0.7426 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 6 | 0 | 0.0000 | 10.6063 | 0.3720 | 0.0000 |
| denial_g | 1v1 | early | 2/272 | 0.0074 | 0.3824 | -0.3750 | 6.000 | 0.1250 | FAIL | report | 12 | 0 | 0.1587 | 0.0000 | 0.0000 | 0.0000 |
| denial_g | 2v2 | early | 2/272 | 0.0074 | 0.8824 | -0.8750 | 4.000 | 0.0000 | ok | report | 6 | 0 | 0.1237 | 0.0000 | 0.0000 | 0.0000 |
| denial_g | 1v1 | mid | 0/272 | 0.0000 | 0.3309 | -0.3309 | 7.000 | 0.1691 | FAIL | PASS | 10 | 0 | 0.1519 | 0.0000 | 0.0000 | 0.0000 |
| denial_g | 2v2 | mid | 0/272 | 0.0000 | 0.8529 | -0.8529 | 4.000 | 0.0147 | ok | PASS | 6 | 0 | 0.1197 | 0.0000 | 0.0000 | 0.0000 |
| denial_g | 1v1 | late | 0/272 | 0.0000 | 0.1912 | -0.1912 | 7.000 | 0.3603 | FAIL | PASS | 10 | 0 | 0.1357 | 0.0000 | 0.0000 | 0.0000 |
| denial_g | 2v2 | late | 0/272 | 0.0000 | 0.7426 | -0.7426 | 5.000 | 0.0257 | ok | PASS | 6 | 0 | 0.1056 | 0.0000 | 0.0000 | 0.0000 |
| denial_a | 1v1 | early | 14/272 | 0.0515 | 0.3824 | -0.3309 | 4.000 | 0.0588 | ok | report | 6 | 0 | 0.0000 | 4.9962 | 0.2625 | 0.0000 |
| denial_a | 2v2 | early | 198/272 | 0.7279 | 0.8824 | -0.1544 | 2.000 | 0.0000 | ok | report | 6 | 0 | 0.0000 | 8.3335 | 0.3040 | 0.0000 |
| denial_a | 1v1 | mid | 10/272 | 0.0368 | 0.3309 | -0.2941 | 4.000 | 0.0809 | FAIL | PASS | 6 | 0 | 0.0000 | 4.7089 | 0.2572 | 0.0000 |
| denial_a | 2v2 | mid | 184/272 | 0.6765 | 0.8529 | -0.1765 | 2.000 | 0.0000 | ok | PASS | 6 | 0 | 0.0000 | 8.0884 | 0.3000 | 0.0000 |
| denial_a | 1v1 | late | 4/272 | 0.0147 | 0.1912 | -0.1765 | 5.000 | 0.1176 | FAIL | PASS | 6 | 0 | 0.0000 | 4.8115 | 0.2544 | 0.0000 |
| denial_a | 2v2 | late | 114/272 | 0.4191 | 0.7426 | -0.3235 | 3.000 | 0.0000 | ok | PASS | 6 | 0 | 0.0000 | 7.5044 | 0.2838 | 0.0000 |
| denial_b | 1v1 | early | 14/272 | 0.0515 | 0.3824 | -0.3309 | 4.000 | 0.0588 | ok | report | 6 | 0 | 0.0000 | 4.9962 | 0.2625 | 0.0000 |
| denial_b | 2v2 | early | 198/272 | 0.7279 | 0.8824 | -0.1544 | 2.000 | 0.0000 | ok | report | 6 | 0 | 0.0000 | 8.3335 | 0.3040 | 0.0000 |
| denial_b | 1v1 | mid | 10/272 | 0.0368 | 0.3309 | -0.2941 | 4.000 | 0.0809 | FAIL | PASS | 6 | 0 | 0.0000 | 4.7089 | 0.2572 | 0.0000 |
| denial_b | 2v2 | mid | 184/272 | 0.6765 | 0.8529 | -0.1765 | 2.000 | 0.0000 | ok | PASS | 6 | 0 | 0.0000 | 8.0884 | 0.3000 | 0.0000 |
| denial_b | 1v1 | late | 4/272 | 0.0147 | 0.1912 | -0.1765 | 5.000 | 0.1176 | FAIL | PASS | 6 | 0 | 0.0000 | 4.8115 | 0.2544 | 0.0000 |
| denial_b | 2v2 | late | 114/272 | 0.4191 | 0.7426 | -0.3235 | 3.000 | 0.0000 | ok | PASS | 6 | 0 | 0.0000 | 7.5055 | 0.2832 | 0.0000 |
| denial_util_a | 1v1 | early | 14/272 | 0.0515 | 0.3824 | -0.3309 | 4.500 | 0.1176 | FAIL | report | 8 | 0 | 0.1221 | 7.7684 | 0.3084 | 0.0000 |
| denial_util_a | 2v2 | early | 176/272 | 0.6471 | 0.8824 | -0.2353 | 2.000 | 0.0368 | ok | report | 6 | 0 | 0.0810 | 10.8419 | 0.3589 | 0.0007 |
| denial_util_a | 1v1 | mid | 10/272 | 0.0368 | 0.3309 | -0.2941 | 5.000 | 0.1250 | FAIL | PASS | 8 | 0 | 0.1212 | 7.6065 | 0.3066 | 0.0000 |
| denial_util_a | 2v2 | mid | 165/272 | 0.6066 | 0.8529 | -0.2463 | 2.000 | 0.0404 | ok | PASS | 7 | 0 | 0.0798 | 10.6622 | 0.3542 | 0.0007 |
| denial_util_a | 1v1 | late | 2/272 | 0.0074 | 0.1912 | -0.1838 | 5.000 | 0.1691 | FAIL | PASS | 12 | 0 | 0.1141 | 7.4906 | 0.3061 | 0.0000 |
| denial_util_a | 2v2 | late | 106/272 | 0.3897 | 0.7426 | -0.3529 | 3.000 | 0.0404 | ok | PASS | 6 | 0 | 0.0729 | 9.9505 | 0.3378 | 0.0000 |
| denial_util_b | 1v1 | early | 14/272 | 0.0515 | 0.3824 | -0.3309 | 4.000 | 0.0588 | ok | report | 8 | 0 | 0.0128 | 5.0450 | 0.2381 | 0.0000 |
| denial_util_b | 2v2 | early | 195/272 | 0.7169 | 0.8824 | -0.1654 | 2.000 | 0.0000 | ok | report | 6 | 0 | 0.0088 | 8.2868 | 0.2592 | 0.0000 |
| denial_util_b | 1v1 | mid | 10/272 | 0.0368 | 0.3309 | -0.2941 | 5.000 | 0.0809 | FAIL | PASS | 8 | 0 | 0.0119 | 4.8606 | 0.2396 | 0.0000 |
| denial_util_b | 2v2 | mid | 181/272 | 0.6654 | 0.8529 | -0.1875 | 2.000 | 0.0000 | ok | PASS | 6 | 0 | 0.0087 | 8.1011 | 0.2574 | 0.0000 |
| denial_util_b | 1v1 | late | 2/272 | 0.0074 | 0.1912 | -0.1838 | 5.000 | 0.1176 | FAIL | PASS | 10 | 0 | 0.0114 | 4.9693 | 0.2433 | 0.0000 |
| denial_util_b | 2v2 | late | 112/272 | 0.4118 | 0.7426 | -0.3309 | 3.000 | 0.0000 | ok | PASS | 6 | 0 | 0.0070 | 7.6215 | 0.2564 | 0.0000 |
| full_util_a | 1v1 | early | 90/272 | 0.3309 | 0.3824 | -0.0515 | 3.000 | 0.0368 | ok | report | 6 | 16 | 0.0000 | 13.9062 | 0.4955 | 0.0034 |
| full_util_a | 2v2 | early | 230/272 | 0.8456 | 0.8824 | -0.0368 | 2.000 | 0.0074 | ok | report | 4 | 24 | 0.0000 | 17.9223 | 0.5258 | 0.0055 |
| full_util_a | 1v1 | mid | 78/272 | 0.2868 | 0.3309 | -0.0441 | 3.000 | 0.0515 | ok | PASS | 6 | 16 | 0.0000 | 14.2883 | 0.5053 | 0.0021 |
| full_util_a | 2v2 | mid | 222/272 | 0.8162 | 0.8529 | -0.0368 | 2.000 | 0.0074 | ok | PASS | 4 | 24 | 0.0000 | 18.0401 | 0.5319 | 0.0035 |
| full_util_a | 1v1 | late | 46/272 | 0.1691 | 0.1912 | -0.0221 | 3.000 | 0.0662 | ok | PASS | 8 | 16 | 0.0000 | 14.0235 | 0.4963 | 0.0009 |
| full_util_a | 2v2 | late | 196/272 | 0.7206 | 0.7426 | -0.0221 | 2.000 | 0.0074 | ok | PASS | 4 | 24 | 0.0000 | 17.3513 | 0.5229 | 0.0016 |
| full_util_b | 1v1 | early | 98/272 | 0.3603 | 0.3824 | -0.0221 | 3.000 | 0.0000 | ok | report | 8 | 0 | 0.0000 | 7.3305 | 0.2995 | 0.0050 |
| full_util_b | 2v2 | early | 236/272 | 0.8676 | 0.8824 | -0.0147 | 2.000 | 0.0000 | ok | report | 6 | 0 | 0.0000 | 10.8223 | 0.3125 | 0.0101 |
| full_util_b | 1v1 | mid | 88/272 | 0.3235 | 0.3309 | -0.0074 | 3.000 | 0.0074 | ok | PASS | 8 | 0 | 0.0000 | 7.4121 | 0.3051 | 0.0046 |
| full_util_b | 2v2 | mid | 228/272 | 0.8382 | 0.8529 | -0.0147 | 2.000 | 0.0000 | ok | PASS | 6 | 0 | 0.0000 | 10.6638 | 0.3110 | 0.0116 |
| full_util_b | 1v1 | late | 52/272 | 0.1912 | 0.1912 | 0.0000 | 3.000 | 0.0368 | ok | PASS | 10 | 0 | 0.0000 | 7.6460 | 0.3185 | 0.0030 |
| full_util_b | 2v2 | late | 202/272 | 0.7426 | 0.7426 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 6 | 0 | 0.0000 | 10.5740 | 0.3305 | 0.0093 |
| router_g | 2v2 | early | 240/272 | 0.8824 | 0.8824 | 0.0000 | 2.000 | 0.0000 | ok | report | 6 | 0 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| router_g | 2v2 | mid | 228/272 | 0.8382 | 0.8529 | -0.0147 | 2.000 | 0.0000 | ok | PASS | 6 | 0 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| router_g | 2v2 | late | 202/272 | 0.7426 | 0.7426 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 6 | 0 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| router_a | 2v2 | early | 238/272 | 0.8750 | 0.8824 | -0.0074 | 2.000 | 0.0000 | ok | report | 6 | 0 | 0.0000 | 10.6461 | 0.3603 | 0.0000 |
| router_a | 2v2 | mid | 228/272 | 0.8382 | 0.8529 | -0.0147 | 2.000 | 0.0000 | ok | PASS | 6 | 0 | 0.0000 | 10.5896 | 0.3605 | 0.0000 |
| router_a | 2v2 | late | 202/272 | 0.7426 | 0.7426 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 6 | 0 | 0.0000 | 10.4201 | 0.3703 | 0.0000 |
| borrow_g | 2v2 | mid | 218/272 | 0.8015 | 0.8529 | -0.0515 | 2.000 | 0.0000 | ok | PASS | 6 | 13 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| borrow_g | 2v2 | late | 180/272 | 0.6618 | 0.7426 | -0.0809 | 2.000 | 0.0000 | ok | PASS | 6 | 16 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| borrow_a | 2v2 | mid | 218/272 | 0.8015 | 0.8529 | -0.0515 | 2.000 | 0.0000 | ok | PASS | 6 | 12 | 0.0000 | 10.7809 | 0.3664 | 0.0000 |
| borrow_a | 2v2 | late | 182/272 | 0.6691 | 0.7426 | -0.0735 | 2.000 | 0.0000 | ok | PASS | 6 | 15 | 0.0000 | 10.5920 | 0.3719 | 0.0000 |

### Jitter, four seeds, +/-3% on every hit

| Arm | Mode | Band | Point | Min | Max | All seeds under ceiling |
|---|---|---|---|---|---|---|
| q_cpu_a | 1v1 | mid | 0.3162 | 0.3235 | 0.3346 | 0 |
| q_cpu_a | 2v2 | mid | 0.8382 | 0.8382 | 0.8419 | 1 |
| q_cpu_a | 1v1 | late | 0.1838 | 0.1728 | 0.1838 | 1 |
| q_cpu_a | 2v2 | late | 0.7426 | 0.7426 | 0.7463 | 0 |
| wp8_a | 1v1 | mid | 0.3162 | 0.3125 | 0.3125 | 1 |
| wp8_a | 2v2 | mid | 0.8382 | 0.8382 | 0.8419 | 1 |
| wp8_a | 1v1 | late | 0.1838 | 0.1765 | 0.1838 | 1 |
| wp8_a | 2v2 | late | 0.7353 | 0.7316 | 0.7426 | 1 |
| spark_a | 1v1 | mid | 0.3162 | 0.3235 | 0.3346 | 0 |
| spark_a | 2v2 | mid | 0.8382 | 0.8382 | 0.8419 | 1 |
| spark_a | 1v1 | late | 0.1838 | 0.1728 | 0.1838 | 1 |
| spark_a | 2v2 | late | 0.7426 | 0.7426 | 0.7463 | 0 |
| denial_a | 1v1 | mid | 0.0368 | 0.0368 | 0.0368 | 1 |
| denial_a | 2v2 | mid | 0.6765 | 0.6728 | 0.6838 | 1 |
| denial_a | 1v1 | late | 0.0147 | 0.0147 | 0.0147 | 1 |
| denial_a | 2v2 | late | 0.4191 | 0.4191 | 0.4375 | 1 |

The zeroes in "all seeds under" for queued Aggressive are mid 1v1 (max 0.3346 versus 0.3309) and late 2v2 (max 0.7463 versus 0.7426). The spark arm shows the same two touches because, with no 0 AP start, it plays the same clicks. Each hottest seed is one fight over. The unjittered rows pass. Call those touches neutral under the damage noise, not a D-02 miss.

### Length versus the clock

Queued Aggressive A 1v1 mid median 3.0 versus clock 3.0 (the same length), by-turn-2 0.3162 versus 0.3309. Queued Aggressive A 1v1 late median 4.0 versus clock 3.0 (longer), by-turn-2 0.1838 versus 0.1912. Queued Aggressive A 2v2 mid median 2.0 versus clock 2.0 (the same length), by-turn-2 0.8382 versus 0.8529. Queued Aggressive A 2v2 late median 2.0 versus clock 2.0 (the same length), by-turn-2 0.7426 versus 0.7426. Immediate Aggressive A 1v1 mid median 3.0 versus clock 3.0 (the same length), by-turn-2 0.3235 versus 0.3309. Immediate Aggressive A 1v1 late median 3.5 versus clock 3.0 (longer), by-turn-2 0.1838 versus 0.1912. Immediate Aggressive A 2v2 mid median 2.0 versus clock 2.0 (the same length), by-turn-2 0.8529 versus 0.8529. Immediate Aggressive A 2v2 late median 2.0 versus clock 2.0 (the same length), by-turn-2 0.7426 versus 0.7426. Immediate greedy 1v1 mid median 3.0 versus clock 3.0 (the same length), by-turn-2 0.3309 versus 0.3309. Immediate greedy 1v1 late median 3.0 versus clock 3.0 (the same length), by-turn-2 0.1912 versus 0.1912. Immediate greedy 2v2 mid median 2.0 versus clock 2.0 (the same length), by-turn-2 0.8529 versus 0.8529. Immediate greedy 2v2 late median 2.0 versus clock 2.0 (the same length), by-turn-2 0.7426 versus 0.7426. Tempo vignette, queued Aggressive, validape (base speed 60) vs crackett (base speed 92), fight ends turn 2 winner side 1. Clicks: [(1, 'crackett', 'seam_cut', 2, 142.0), (1, 'validape', 'baseline_striker', 2, 77.2), (2, 'crackett', 'seam_cut', 2, 109.7)]. A heavy that is not yet affordable is not the click. The faster foe's chip lands in the same turns the banker would be saving.

### Quiet lines, mid, foe never swings, eight turns

| Species | Aggressive A | Utility A | Utility B |
|---|---|---|---|
| balloom | gas_bump, gas_bump, gas_bump, gas_bump, gas_bump, gas_bump, gas_bump, gas_bump | slipstream, slipstream, slipstream, slipstream, slipstream, slipstream, slipstream, slipstream | gas_bump, gas_bump, gas_bump, gas_bump, gas_bump, gas_bump, gas_bump, gas_bump |
| blockwyrm | stone_barrage, stone_barrage, stone_barrage, stone_barrage, stone_barrage, stone_barrage, stone_barrage, stone_barrage | immovable_stance, bulwark_blow, immovable_stance, bulwark_blow, immovable_stance, bulwark_blow, immovable_stance, bulwark_blow | stone_barrage, stone_barrage, stone_barrage, stone_barrage, stone_barrage, stone_barrage, stone_barrage, stone_barrage |
| cinislug | baseline_shot, baseline_shot, baseline_shot, baseline_shot, baseline_shot, baseline_shot, ember_wall, hype_burst | baseline_shot, baseline_shot, baseline_shot, baseline_shot, baseline_shot, baseline_shot, hype_burst, hype_burst | baseline_shot, baseline_shot, baseline_shot, baseline_shot, baseline_shot, baseline_shot, pass, cinder_burst |
| crackett | seam_cut, seam_cut, seam_cut, seam_cut, seam_cut, seam_cut, seam_cut, seam_cut | seam_cut, seam_cut, seam_cut, seam_cut, seam_cut, seam_cut, seam_cut, seam_cut | seam_cut, seam_cut, seam_cut, seam_cut, seam_cut, seam_cut, seam_cut, seam_cut |
| deghoul | gas_bump, gas_bump, gas_bump, gas_bump, gas_bump, gas_bump, gas_bump, gas_bump | gas_bump, gas_bump, gas_bump, gas_bump, gas_bump, gas_bump, gas_bump, gas_bump | gas_bump, gas_bump, gas_bump, gas_bump, gas_bump, gas_bump, gas_bump, gas_bump |
| forkrook | fork_spray, fork_spray, fork_spray, fork_spray, fork_spray, fork_spray, fork_spray, fork_spray | fork_spray, fork_spray, fork_spray, fork_spray, fork_spray, fork_spray, fork_spray, fork_spray | fork_spray, fork_spray, fork_spray, fork_spray, fork_spray, fork_spray, fork_spray, fork_spray |
| gilarime | frost_shot, frost_shot, frost_shot, frost_shot, frost_shot, frost_shot, frost_shot, frost_shot | frost_shot, frost_shot, frost_shot, frost_shot, frost_shot, frost_shot, frost_shot, frost_shot | frost_shot, frost_shot, frost_shot, frost_shot, frost_shot, frost_shot, frost_shot, frost_shot |
| hopoch | yield_spike, yield_spike, yield_spike, yield_spike, yield_spike, yield_spike, yield_spike, yield_spike | yield_spike, yield_spike, yield_spike, yield_spike, yield_spike, yield_spike, yield_spike, yield_spike | yield_spike, yield_spike, yield_spike, yield_spike, yield_spike, yield_spike, yield_spike, yield_spike |
| humpacked | lean_hit, lean_hit, lean_hit, lean_hit, lean_hit, lean_hit, lean_hit, lean_hit | zipped_strikes, zipped_strikes, zipped_strikes, zipped_strikes, zipped_strikes, zipped_strikes, zipped_strikes, zipped_strikes | zipped_strikes, zipped_strikes, zipped_strikes, zipped_strikes, zipped_strikes, zipped_strikes, zipped_strikes, zipped_strikes |
| keyper | cipher_shot, cipher_shot, cipher_shot, cipher_shot, cipher_shot, cipher_shot, cipher_shot, cipher_shot | cipher_shot, cipher_shot, cipher_shot, cipher_shot, cipher_shot, cipher_shot, cipher_shot, cipher_shot | cipher_shot, cipher_shot, cipher_shot, cipher_shot, cipher_shot, cipher_shot, cipher_shot, cipher_shot |
| kitsauto | refined_striker, refined_striker, refined_striker, refined_striker, refined_striker, refined_striker, refined_striker, refined_striker | refined_striker, refined_striker, refined_striker, refined_striker, refined_striker, refined_striker, refined_striker, refined_striker | refined_striker, refined_striker, refined_striker, refined_striker, refined_striker, refined_striker, refined_striker, refined_striker |
| kodiax | ore_strike, ore_strike, ore_strike, ore_strike, ore_strike, ore_strike, ore_strike, ore_strike | ore_strike, ore_strike, ore_strike, ore_strike, ore_strike, ore_strike, ore_strike, ore_strike | ore_strike, ore_strike, ore_strike, ore_strike, ore_strike, ore_strike, ore_strike, ore_strike |
| kreechank | bug_payoff, bug_payoff, bug_payoff, bug_payoff, bug_payoff, bug_payoff, bug_payoff, bug_payoff | bug_payoff, bug_payoff, bug_payoff, bug_payoff, bug_payoff, bug_payoff, bug_payoff, bug_payoff | bug_payoff, bug_payoff, bug_payoff, bug_payoff, bug_payoff, bug_payoff, bug_payoff, bug_payoff |
| marrowhead | partition_shot, partition_shot, partition_shot, partition_shot, partition_shot, partition_shot, partition_shot, partition_shot | partition_shot, partition_shot, partition_shot, partition_shot, partition_shot, partition_shot, partition_shot, partition_shot | partition_shot, partition_shot, partition_shot, partition_shot, partition_shot, partition_shot, partition_shot, partition_shot |
| minefolk | deep_reap, deep_reap, deep_reap, deep_reap, deep_reap, deep_reap, deep_reap, deep_reap | deep_reap, deep_reap, deep_reap, deep_reap, deep_reap, deep_reap, deep_reap, deep_reap | deep_reap, deep_reap, deep_reap, deep_reap, deep_reap, deep_reap, deep_reap, deep_reap |
| rattlestake | baseline_shot, baseline_shot, baseline_shot, baseline_shot, baseline_shot, baseline_shot, baseline_shot, baseline_shot | ap_reserve, ap_reserve, ap_reserve, ap_reserve, ap_reserve, ap_reserve, ap_reserve, ap_reserve | baseline_shot, baseline_shot, baseline_shot, baseline_shot, baseline_shot, baseline_shot, baseline_shot, baseline_shot |
| validape | baseline_striker, baseline_striker, baseline_striker, baseline_striker, baseline_striker, baseline_striker, baseline_striker, baseline_striker | baseline_striker, baseline_striker, baseline_striker, baseline_striker, baseline_striker, baseline_striker, baseline_striker, baseline_striker | baseline_striker, baseline_striker, baseline_striker, baseline_striker, baseline_striker, baseline_striker, baseline_striker, baseline_striker |

## (d) Blunder catalog

Regret is oracle expected damage minus the click, on the board the click saw. Dominated means the regret is more than 2 HP and more than 8% of the oracle. The oracle is one ply: real expected damage from the same clock, a KO bonus, a denial only when it removes AP, and a Pass only when the saved hit is at least 1.5 times the chip and the body is not in KO range. It is not a full search.

| Class | Arm | Mode | Band | Seed | Turn | Pair | State | Click | Oracle | Regret |
|---|---|---|---|---|---|---|---|---|---|---|
| leak_on_ko | denial_util_a | 2v2 | early | 20261102 | 4 | forkrook vs cinislug | AP 2 HP 123.0 | memory_leak | fork_spray | 83.9 |
| pass_when_hit | full_util_b | 2v2 | early | 20261102 | 2 | blockwyrm vs crackett | AP 2 HP 192.0 | pass | stone_barrage | 70.125 |
| dead_gate | spark_a | 1v1 | early | 20261102 | 2 | kitsauto vs balloom | AP 2 HP 112.55 | trickle_charge | pass | 50.49 |

Queued wild A mid 1v1: dominated 0.3403, blunder 0.0000, flags none. Queued wild A mid 2v2: dominated 0.3605, blunder 0.0000, flags none. Queued wild B mid 1v1: dominated 0.3403, blunder 0.0000, flags none. Utility A full pool mid 1v1: dominated 0.5053, blunder 0.0021, flags pass_when_hit 4. Utility B full pool mid 1v1: dominated 0.3051, blunder 0.0046, flags pass_when_hit 8. Spark A mid 1v1: dominated 0.3426, blunder 0.0023, flags dead_gate 4. Denial Utility A mid 1v1: dominated 0.3066, blunder 0.0000, flags none. Probe: Spark's arm A score at 2 AP is 0.0, under the chip at 352.0, so the dead cast shows up when the chip is unaffordable and the flag is false. Drill's arm A score into a wall is 4.0 because the estimate is 0.0. Arm B scores 80.0. Smallest fixes are the five in the headline. None of them add a Pass to the wild CPU.

## (e) Opening-Leak stall

Stress kit, both sides holding Memory Leak, Fee Collector, Automated Pressure, and Defensive Reflex, queued. Script turn-1 mirrors 272 of 272. 1v1 mid M4 FAIL median 7.0 by2 0.0000 leak casts 558. 1v1 late M4 FAIL median 7.0 by2 0.0000 leak casts 560. Leak is forced onto every species in this stress. That is the stall reproduction, not a legal equip. Aggressive A mirrors 0. 1v1 mid M4 FAIL median 4.0 by2 0.0368 leak casts 0. Aggressive B mirrors 0. 1v1 mid M4 FAIL median 4.0 by2 0.0368 leak casts 0. Utility A mirrors 12. 1v1 mid M4 FAIL median 5.0 by2 0.0368 leak casts 442. Utility B mirrors 0. 1v1 mid M4 FAIL median 5.0 by2 0.0368 leak casts 56. The 1v1 M4 flag stays when Aggressive never clicks Leak, so that stall is the passive kit on every body, not the mirror. The mirror is what drives the script's by-turn-2 share to 0. Wild full-pool Aggressive leak casts 0. Only Keyper learns Leak. Keyper's quiet Aggressive line is cipher_shot cipher_shot cipher_shot cipher_shot cipher_shot cipher_shot cipher_shot cipher_shot. Keyper's quiet Utility A line is cipher_shot cipher_shot cipher_shot cipher_shot cipher_shot cipher_shot cipher_shot cipher_shot. Smallest fix, **PROPOSAL**, AI first: do not offer Leak when a legal hit KOs, and do not pay it a flat 30. Aggressive already prefers the chip, so it does not walk into the mirror. A card change is not required for D-02. The decided recharge already ends the infinite lock. The passive-kit 1v1 stall is a stress result, not a learn-pool result.

## (f) WP7 handoff (PROPOSAL)

Copy from here. The implementer does not commit and does not push. C# files in this tree are CRLF, including `UtilityStatusAI.cs` [C47]. Do not renormalize a file to LF. Do not edit `Docs/GameTheory/`, `AgentScripts/`, or `Supabase/supabase/.temp/`. Do not add a move to a learn pool. Do not give the wild CPU a Pass.

### 1. Eligibility the score assumes

File: `Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs`, `GetEffectiveApCost`.

A move with `apCost <= 0` returns 0 before Taxed is added, and the cast does not clear Taxed. Gated ids (`lossless_spark`, `trickle_charge`, `backtrace`, `crystal_focus`) are legal only when `startedTurnAtZeroAp` is set, after regen, Leak windows, and Fee Collector. This is the decided package, not a new rule.

Acceptance: `ZeroCost_IgnoresTaxed`. `GatedMove_Illegal_WhenFlagFalse`.

### 2. The hit, for Aggressive and for Utility's damage term

File: `Assets/Scripts/Combat/Runtime/AI/AIHelpers.cs`, `EstimateDamage` and `DamagePerAP`.

- Keep the current defense divisor and `ResolveDamageStats` override.
- Multiply by the target's active wall mitigation and by Defensive Reflex's 20% when that passive is on the target.
- If the move deals a percent of max HP, return that expected hit (walls and Reflex after the percent, accuracy included) instead of 0.
- `DamagePerAP` of a 0 AP damaging move returns the hit, not 0. Do not invent a cost.
- Callers: `AggressiveAI.GenerateActions`, `UtilityStatusAI.ScoreAction`.

Acceptance: `CoreDrill_ScoresPercent_NotZero`. `Spark_BeatsAUtility_AtZeroAp`. `Spark_LosesToAChip_WhenTheChipIsLegal`. `Bulwark_StillUsesDefense`.

### 3. Utility payloads (D-30)

File: `Assets/Scripts/Combat/Runtime/AI/UtilityStatusAI.cs`, `ScoreAction`.

- Remove the flat +30.
- A status the target already has adds 0. A stage already at the cap adds 0.
- `DrainAP`, `StealAP`, and Memory Leak's window score the AP they remove after Double-Spend Guard. They score below a legal hit that KOs.
- `GainAP` and `BankAPUntilNextTurn` score the hit they unlock, or a small constant when they only store AP.
- AP Router scores the ally's newly unlocked hit minus the router's own hit. A slower router does not pretend the gift is spendable this turn.
- Keepalive scores only when the holder or an ally is Drained.
- Taxed / `NextMoveAPSurcharge` on a foe who is already Taxed scores 0.
- On a tie, keep today's strict `>` so tests can pin list order. A typed tie-break is not part of this handoff.

Acceptance: `Utility_LeakLosesToChip_OnAKoTurn`. `Utility_TaxLosesToChip_WhenTheStealRemovesNothing`. `Utility_ReserveDoesNotBeatAChip_OnAFullBar`. `Keepalive_ScoresOnlyWhenDrained`.

### 4. What not to do

- Do not add a Pass to `AggressiveAI`. `Standard_DoesNotPass_WhenA2ApMoveIsLegal`.
- Do not turn `EncounterDifficulty` into a new class in this handoff. Boss stays Utility. The +60 on a boss-only move stays.
- Do not equip WP8 moves in learn pools.
- Partner borrow (r) is not an AI action while D-16 is held. If it ships later, the wild CPU takes it only when the surplus is already on the partner and the move is one the post-regen bar could pay. It does not Pass to create that surplus.

## (g) Questions only Cronus can answer

- **Does Utility ship the payload score before any boss is on the new kit?** Suggested default: yes, D-30 is already the decision. Blocks the Cofi line and the Leak mirror. The wild gate does not depend on it.
- **Is a 0 AP hit scored as the hit, with the gate on?** Suggested default: yes. Blocks Spark and `crystal_focus`. Without it the cards are dead on the CPU and live for a player.
- **Is `core_drill` the percent hit in the estimate, walls after the percent?** Suggested default: yes, that is the settled card. Blocks the wall case, where today's estimate is 0.
- **Does the wild CPU stay off Memory Leak unless the denial outscores the chip, and never on a KO turn?** Suggested default: yes. Blocks a boss Leak mirror and does not create a Pass.
- **Is the opening-Leak stall left as an AI miss rather than a card change?** Suggested default: yes. The decided recharge already stops the infinite lock. The mirror is both sides choosing Leak. Blocks a mechanics patch.
- **Does AP Router stay a player card for this CPU?** Suggested default: yes. Aggressive scores it at 0.1, under the chip. Teaching a Pass so the partner can router would reopen D-29. Blocks WP3a AI work.
- **Is partner borrow (r) still held, CPU excluded?** Suggested default: yes. SR-D16 asked for (r) and D-16 is held. Blocks WP3b on the CPU. The borrow rows in this file are a sensitivity, not a ship call.

## Check-script tally

62 PASS / 0 FAIL / 62 checked

```
python3 ai_decision_quality_v4_check.py
```

Claim ids cited above are re-read from the snapshot by that script. A FAIL there means a sentence in this file is ahead of the source.

<!-- NUMS
base|1v1|early|by2 0.382353
base|1v1|early|match 1
base|1v1|mid|by2 0.330882
base|1v1|mid|match 1
base|1v1|late|by2 0.191176
base|1v1|late|match 1
base|2v2|early|by2 0.882353
base|2v2|early|match 1
base|2v2|mid|by2 0.852941
base|2v2|mid|match 1
base|2v2|late|by2 0.742647
base|2v2|late|match 1
cell|q_cpu_a|1v1|early|by2 0.360294
cell|q_cpu_a|1v1|early|m6 report
cell|q_cpu_a|1v1|early|m4 ok
cell|q_cpu_a|1v1|early|dominated 0.338272
cell|q_cpu_a|1v1|early|blunder 0.000000
cell|q_cpu_a|1v1|early|regret 7.413126
cell|q_cpu_a|1v1|early|median 3.000000
cell|q_cpu_a|1v1|early|m1 8
cell|q_cpu_a|1v1|early|m1b 0
cell|q_cpu_a|1v1|early|m2 0.000000
cell|q_cpu_a|2v2|early|by2 0.875000
cell|q_cpu_a|2v2|early|m6 report
cell|q_cpu_a|2v2|early|m4 ok
cell|q_cpu_a|2v2|early|dominated 0.360324
cell|q_cpu_a|2v2|early|blunder 0.000000
cell|q_cpu_a|2v2|early|regret 10.649637
cell|q_cpu_a|2v2|early|median 2.000000
cell|q_cpu_a|2v2|early|m1 6
cell|q_cpu_a|2v2|early|m1b 0
cell|q_cpu_a|2v2|early|m2 0.000000
cell|q_cpu_a|1v1|mid|by2 0.316176
cell|q_cpu_a|1v1|mid|m6 PASS
cell|q_cpu_a|1v1|mid|m4 ok
cell|q_cpu_a|1v1|mid|dominated 0.340278
cell|q_cpu_a|1v1|mid|blunder 0.000000
cell|q_cpu_a|1v1|mid|regret 7.289978
cell|q_cpu_a|1v1|mid|median 3.000000
cell|q_cpu_a|1v1|mid|m1 8
cell|q_cpu_a|1v1|mid|m1b 0
cell|q_cpu_a|1v1|mid|m2 0.000000
cell|q_cpu_a|2v2|mid|by2 0.838235
cell|q_cpu_a|2v2|mid|m6 PASS
cell|q_cpu_a|2v2|mid|m4 ok
cell|q_cpu_a|2v2|mid|dominated 0.360465
cell|q_cpu_a|2v2|mid|blunder 0.000000
cell|q_cpu_a|2v2|mid|regret 10.592088
cell|q_cpu_a|2v2|mid|median 2.000000
cell|q_cpu_a|2v2|mid|m1 6
cell|q_cpu_a|2v2|mid|m1b 0
cell|q_cpu_a|2v2|mid|m2 0.000000
cell|q_cpu_a|1v1|late|by2 0.183824
cell|q_cpu_a|1v1|late|m6 PASS
cell|q_cpu_a|1v1|late|m4 ok
cell|q_cpu_a|1v1|late|dominated 0.361493
cell|q_cpu_a|1v1|late|blunder 0.000000
cell|q_cpu_a|1v1|late|regret 7.656034
cell|q_cpu_a|1v1|late|median 4.000000
cell|q_cpu_a|1v1|late|m1 10
cell|q_cpu_a|1v1|late|m1b 0
cell|q_cpu_a|1v1|late|m2 0.000000
cell|q_cpu_a|2v2|late|by2 0.742647
cell|q_cpu_a|2v2|late|m6 PASS
cell|q_cpu_a|2v2|late|m4 ok
cell|q_cpu_a|2v2|late|dominated 0.372014
cell|q_cpu_a|2v2|late|blunder 0.000000
cell|q_cpu_a|2v2|late|regret 10.499152
cell|q_cpu_a|2v2|late|median 2.000000
cell|q_cpu_a|2v2|late|m1 6
cell|q_cpu_a|2v2|late|m1b 0
cell|q_cpu_a|2v2|late|m2 0.000000
cell|q_cpu_b|1v1|mid|by2 0.316176
cell|q_cpu_b|1v1|mid|m6 PASS
cell|q_cpu_b|1v1|mid|m4 ok
cell|q_cpu_b|1v1|mid|dominated 0.340278
cell|q_cpu_b|1v1|mid|blunder 0.000000
cell|q_cpu_b|1v1|mid|regret 7.289978
cell|q_cpu_b|1v1|mid|median 3.000000
cell|q_cpu_b|1v1|mid|m1 8
cell|q_cpu_b|1v1|mid|m1b 0
cell|q_cpu_b|1v1|mid|m2 0.000000
cell|q_cpu_b|2v2|mid|by2 0.838235
cell|q_cpu_b|2v2|mid|m6 PASS
cell|q_cpu_b|2v2|mid|m4 ok
cell|q_cpu_b|2v2|mid|dominated 0.360465
cell|q_cpu_b|2v2|mid|blunder 0.000000
cell|q_cpu_b|2v2|mid|regret 10.592088
cell|q_cpu_b|2v2|mid|median 2.000000
cell|q_cpu_b|2v2|mid|m1 6
cell|q_cpu_b|2v2|mid|m1b 0
cell|q_cpu_b|2v2|mid|m2 0.000000
cell|q_cpu_b|1v1|late|by2 0.183824
cell|q_cpu_b|1v1|late|m6 PASS
cell|q_cpu_b|1v1|late|m4 ok
cell|q_cpu_b|1v1|late|dominated 0.361493
cell|q_cpu_b|1v1|late|blunder 0.000000
cell|q_cpu_b|1v1|late|regret 7.656034
cell|q_cpu_b|1v1|late|median 4.000000
cell|q_cpu_b|1v1|late|m1 10
cell|q_cpu_b|1v1|late|m1b 0
cell|q_cpu_b|1v1|late|m2 0.000000
cell|q_cpu_b|2v2|late|by2 0.742647
cell|q_cpu_b|2v2|late|m6 PASS
cell|q_cpu_b|2v2|late|m4 ok
cell|q_cpu_b|2v2|late|dominated 0.372014
cell|q_cpu_b|2v2|late|blunder 0.000000
cell|q_cpu_b|2v2|late|regret 10.499152
cell|q_cpu_b|2v2|late|median 2.000000
cell|q_cpu_b|2v2|late|m1 6
cell|q_cpu_b|2v2|late|m1b 0
cell|q_cpu_b|2v2|late|m2 0.000000
cell|q_vs_a|1v1|mid|by2 0.319853
cell|q_vs_a|1v1|mid|m6 PASS
cell|q_vs_a|1v1|mid|m4 ok
cell|q_vs_a|1v1|mid|dominated 0.302433
cell|q_vs_a|1v1|mid|blunder 0.000000
cell|q_vs_a|1v1|mid|regret 6.988725
cell|q_vs_a|1v1|mid|median 3.000000
cell|q_vs_a|1v1|mid|m1 8
cell|q_vs_a|1v1|mid|m1b 0
cell|q_vs_a|1v1|mid|m2 0.000000
cell|q_vs_a|2v2|mid|by2 0.838235
cell|q_vs_a|2v2|mid|m6 PASS
cell|q_vs_a|2v2|mid|m4 ok
cell|q_vs_a|2v2|mid|dominated 0.319417
cell|q_vs_a|2v2|mid|blunder 0.000000
cell|q_vs_a|2v2|mid|regret 10.259010
cell|q_vs_a|2v2|mid|median 2.000000
cell|q_vs_a|2v2|mid|m1 6
cell|q_vs_a|2v2|mid|m1b 0
cell|q_vs_a|2v2|mid|m2 0.000000
cell|q_vs_a|1v1|late|by2 0.187500
cell|q_vs_a|1v1|late|m6 PASS
cell|q_vs_a|1v1|late|m4 ok
cell|q_vs_a|1v1|late|dominated 0.313433
cell|q_vs_a|1v1|late|blunder 0.000000
cell|q_vs_a|1v1|late|regret 7.274587
cell|q_vs_a|1v1|late|median 3.500000
cell|q_vs_a|1v1|late|m1 10
cell|q_vs_a|1v1|late|m1b 0
cell|q_vs_a|1v1|late|m2 0.000000
cell|q_vs_a|2v2|late|by2 0.742647
cell|q_vs_a|2v2|late|m6 PASS
cell|q_vs_a|2v2|late|m4 ok
cell|q_vs_a|2v2|late|dominated 0.331336
cell|q_vs_a|2v2|late|blunder 0.000000
cell|q_vs_a|2v2|late|regret 10.269483
cell|q_vs_a|2v2|late|median 2.000000
cell|q_vs_a|2v2|late|m1 6
cell|q_vs_a|2v2|late|m1b 0
cell|q_vs_a|2v2|late|m2 0.000000
cell|i_cpu_a|1v1|mid|by2 0.323529
cell|i_cpu_a|1v1|mid|m6 PASS
cell|i_cpu_a|1v1|mid|m4 ok
cell|i_cpu_a|1v1|mid|dominated 0.336300
cell|i_cpu_a|1v1|mid|blunder 0.000000
cell|i_cpu_a|1v1|mid|regret 7.367912
cell|i_cpu_a|1v1|mid|median 3.000000
cell|i_cpu_a|1v1|mid|m1 0
cell|i_cpu_a|1v1|mid|m1b 0
cell|i_cpu_a|1v1|mid|m2 0.000000
cell|i_cpu_a|2v2|mid|by2 0.852941
cell|i_cpu_a|2v2|mid|m6 PASS
cell|i_cpu_a|2v2|mid|m4 ok
cell|i_cpu_a|2v2|mid|dominated 0.353827
cell|i_cpu_a|2v2|mid|blunder 0.000000
cell|i_cpu_a|2v2|mid|regret 11.162548
cell|i_cpu_a|2v2|mid|median 2.000000
cell|i_cpu_a|2v2|mid|m1 0
cell|i_cpu_a|2v2|mid|m1b 0
cell|i_cpu_a|2v2|mid|m2 0.000000
cell|i_cpu_a|1v1|late|by2 0.183824
cell|i_cpu_a|1v1|late|m6 PASS
cell|i_cpu_a|1v1|late|m4 ok
cell|i_cpu_a|1v1|late|dominated 0.358090
cell|i_cpu_a|1v1|late|blunder 0.000000
cell|i_cpu_a|1v1|late|regret 7.685491
cell|i_cpu_a|1v1|late|median 3.500000
cell|i_cpu_a|1v1|late|m1 0
cell|i_cpu_a|1v1|late|m1b 0
cell|i_cpu_a|1v1|late|m2 0.000000
cell|i_cpu_a|2v2|late|by2 0.742647
cell|i_cpu_a|2v2|late|m6 PASS
cell|i_cpu_a|2v2|late|m4 ok
cell|i_cpu_a|2v2|late|dominated 0.363351
cell|i_cpu_a|2v2|late|blunder 0.000000
cell|i_cpu_a|2v2|late|regret 11.066800
cell|i_cpu_a|2v2|late|median 2.000000
cell|i_cpu_a|2v2|late|m1 0
cell|i_cpu_a|2v2|late|m1b 0
cell|i_cpu_a|2v2|late|m2 0.000000
cell|i_cpu_b|1v1|mid|by2 0.323529
cell|i_cpu_b|1v1|mid|m6 PASS
cell|i_cpu_b|1v1|mid|m4 ok
cell|i_cpu_b|1v1|mid|dominated 0.336300
cell|i_cpu_b|1v1|mid|blunder 0.000000
cell|i_cpu_b|1v1|mid|regret 7.367912
cell|i_cpu_b|1v1|mid|median 3.000000
cell|i_cpu_b|1v1|mid|m1 0
cell|i_cpu_b|1v1|mid|m1b 0
cell|i_cpu_b|1v1|mid|m2 0.000000
cell|i_cpu_b|2v2|mid|by2 0.852941
cell|i_cpu_b|2v2|mid|m6 PASS
cell|i_cpu_b|2v2|mid|m4 ok
cell|i_cpu_b|2v2|mid|dominated 0.353827
cell|i_cpu_b|2v2|mid|blunder 0.000000
cell|i_cpu_b|2v2|mid|regret 11.162548
cell|i_cpu_b|2v2|mid|median 2.000000
cell|i_cpu_b|2v2|mid|m1 0
cell|i_cpu_b|2v2|mid|m1b 0
cell|i_cpu_b|2v2|mid|m2 0.000000
cell|i_cpu_b|1v1|late|by2 0.183824
cell|i_cpu_b|1v1|late|m6 PASS
cell|i_cpu_b|1v1|late|m4 ok
cell|i_cpu_b|1v1|late|dominated 0.358090
cell|i_cpu_b|1v1|late|blunder 0.000000
cell|i_cpu_b|1v1|late|regret 7.685491
cell|i_cpu_b|1v1|late|median 3.500000
cell|i_cpu_b|1v1|late|m1 0
cell|i_cpu_b|1v1|late|m1b 0
cell|i_cpu_b|1v1|late|m2 0.000000
cell|i_cpu_b|2v2|late|by2 0.742647
cell|i_cpu_b|2v2|late|m6 PASS
cell|i_cpu_b|2v2|late|m4 ok
cell|i_cpu_b|2v2|late|dominated 0.363351
cell|i_cpu_b|2v2|late|blunder 0.000000
cell|i_cpu_b|2v2|late|regret 11.066800
cell|i_cpu_b|2v2|late|median 2.000000
cell|i_cpu_b|2v2|late|m1 0
cell|i_cpu_b|2v2|late|m1b 0
cell|i_cpu_b|2v2|late|m2 0.000000
cell|i_greedy|1v1|mid|by2 0.330882
cell|i_greedy|1v1|mid|m6 PASS
cell|i_greedy|1v1|mid|m4 ok
cell|i_greedy|1v1|mid|dominated 0.000000
cell|i_greedy|1v1|mid|blunder 0.000000
cell|i_greedy|1v1|mid|regret 0.000000
cell|i_greedy|1v1|mid|median 3.000000
cell|i_greedy|1v1|mid|m1 0
cell|i_greedy|1v1|mid|m1b 0
cell|i_greedy|1v1|mid|m2 0.000000
cell|i_greedy|2v2|mid|by2 0.852941
cell|i_greedy|2v2|mid|m6 PASS
cell|i_greedy|2v2|mid|m4 ok
cell|i_greedy|2v2|mid|dominated 0.000000
cell|i_greedy|2v2|mid|blunder 0.000000
cell|i_greedy|2v2|mid|regret 0.000000
cell|i_greedy|2v2|mid|median 2.000000
cell|i_greedy|2v2|mid|m1 0
cell|i_greedy|2v2|mid|m1b 0
cell|i_greedy|2v2|mid|m2 0.000000
cell|i_greedy|1v1|late|by2 0.191176
cell|i_greedy|1v1|late|m6 PASS
cell|i_greedy|1v1|late|m4 ok
cell|i_greedy|1v1|late|dominated 0.000000
cell|i_greedy|1v1|late|blunder 0.000000
cell|i_greedy|1v1|late|regret 0.000000
cell|i_greedy|1v1|late|median 3.000000
cell|i_greedy|1v1|late|m1 0
cell|i_greedy|1v1|late|m1b 0
cell|i_greedy|1v1|late|m2 0.000000
cell|i_greedy|2v2|late|by2 0.742647
cell|i_greedy|2v2|late|m6 PASS
cell|i_greedy|2v2|late|m4 ok
cell|i_greedy|2v2|late|dominated 0.000000
cell|i_greedy|2v2|late|blunder 0.000000
cell|i_greedy|2v2|late|regret 0.000000
cell|i_greedy|2v2|late|median 2.000000
cell|i_greedy|2v2|late|m1 0
cell|i_greedy|2v2|late|m1b 0
cell|i_greedy|2v2|late|m2 0.000000
cell|i_wp8_g|1v1|mid|by2 0.330882
cell|i_wp8_g|1v1|mid|m6 PASS
cell|i_wp8_g|1v1|mid|m4 ok
cell|i_wp8_g|1v1|mid|dominated 0.000000
cell|i_wp8_g|1v1|mid|blunder 0.000000
cell|i_wp8_g|1v1|mid|regret 0.000000
cell|i_wp8_g|1v1|mid|median 3.000000
cell|i_wp8_g|1v1|mid|m1 0
cell|i_wp8_g|1v1|mid|m1b 0
cell|i_wp8_g|1v1|mid|m2 0.000000
cell|i_wp8_g|2v2|mid|by2 0.845588
cell|i_wp8_g|2v2|mid|m6 PASS
cell|i_wp8_g|2v2|mid|m4 ok
cell|i_wp8_g|2v2|mid|dominated 0.000000
cell|i_wp8_g|2v2|mid|blunder 0.000000
cell|i_wp8_g|2v2|mid|regret 0.000000
cell|i_wp8_g|2v2|mid|median 2.000000
cell|i_wp8_g|2v2|mid|m1 0
cell|i_wp8_g|2v2|mid|m1b 0
cell|i_wp8_g|2v2|mid|m2 0.000000
cell|i_wp8_g|1v1|late|by2 0.191176
cell|i_wp8_g|1v1|late|m6 PASS
cell|i_wp8_g|1v1|late|m4 ok
cell|i_wp8_g|1v1|late|dominated 0.000000
cell|i_wp8_g|1v1|late|blunder 0.000000
cell|i_wp8_g|1v1|late|regret 0.000000
cell|i_wp8_g|1v1|late|median 3.000000
cell|i_wp8_g|1v1|late|m1 0
cell|i_wp8_g|1v1|late|m1b 0
cell|i_wp8_g|1v1|late|m2 0.000000
cell|i_wp8_g|2v2|late|by2 0.742647
cell|i_wp8_g|2v2|late|m6 PASS
cell|i_wp8_g|2v2|late|m4 ok
cell|i_wp8_g|2v2|late|dominated 0.000000
cell|i_wp8_g|2v2|late|blunder 0.000000
cell|i_wp8_g|2v2|late|regret 0.000000
cell|i_wp8_g|2v2|late|median 2.000000
cell|i_wp8_g|2v2|late|m1 0
cell|i_wp8_g|2v2|late|m1b 0
cell|i_wp8_g|2v2|late|m2 0.000000
cell|wp8_g|1v1|mid|by2 0.323529
cell|wp8_g|1v1|mid|m6 PASS
cell|wp8_g|1v1|mid|m4 ok
cell|wp8_g|1v1|mid|dominated 0.000000
cell|wp8_g|1v1|mid|blunder 0.000000
cell|wp8_g|1v1|mid|regret 0.000000
cell|wp8_g|1v1|mid|median 3.000000
cell|wp8_g|1v1|mid|m1 8
cell|wp8_g|1v1|mid|m1b 0
cell|wp8_g|1v1|mid|m2 0.000000
cell|wp8_g|2v2|mid|by2 0.838235
cell|wp8_g|2v2|mid|m6 PASS
cell|wp8_g|2v2|mid|m4 ok
cell|wp8_g|2v2|mid|dominated 0.000000
cell|wp8_g|2v2|mid|blunder 0.000000
cell|wp8_g|2v2|mid|regret 0.000000
cell|wp8_g|2v2|mid|median 2.000000
cell|wp8_g|2v2|mid|m1 6
cell|wp8_g|2v2|mid|m1b 0
cell|wp8_g|2v2|mid|m2 0.000000
cell|wp8_g|1v1|late|by2 0.191176
cell|wp8_g|1v1|late|m6 PASS
cell|wp8_g|1v1|late|m4 ok
cell|wp8_g|1v1|late|dominated 0.000000
cell|wp8_g|1v1|late|blunder 0.000000
cell|wp8_g|1v1|late|regret 0.000000
cell|wp8_g|1v1|late|median 3.000000
cell|wp8_g|1v1|late|m1 10
cell|wp8_g|1v1|late|m1b 0
cell|wp8_g|1v1|late|m2 0.000000
cell|wp8_g|2v2|late|by2 0.750000
cell|wp8_g|2v2|late|m6 FAIL
cell|wp8_g|2v2|late|m4 ok
cell|wp8_g|2v2|late|dominated 0.000000
cell|wp8_g|2v2|late|blunder 0.000000
cell|wp8_g|2v2|late|regret 0.000000
cell|wp8_g|2v2|late|median 2.000000
cell|wp8_g|2v2|late|m1 6
cell|wp8_g|2v2|late|m1b 0
cell|wp8_g|2v2|late|m2 0.000000
cell|wp8_a|1v1|mid|by2 0.316176
cell|wp8_a|1v1|mid|m6 PASS
cell|wp8_a|1v1|mid|m4 ok
cell|wp8_a|1v1|mid|dominated 0.419134
cell|wp8_a|1v1|mid|blunder 0.000000
cell|wp8_a|1v1|mid|regret 10.081878
cell|wp8_a|1v1|mid|median 3.000000
cell|wp8_a|1v1|mid|m1 2
cell|wp8_a|1v1|mid|m1b 0
cell|wp8_a|1v1|mid|m2 0.000000
cell|wp8_a|2v2|mid|by2 0.838235
cell|wp8_a|2v2|mid|m6 PASS
cell|wp8_a|2v2|mid|m4 ok
cell|wp8_a|2v2|mid|dominated 0.435824
cell|wp8_a|2v2|mid|blunder 0.000000
cell|wp8_a|2v2|mid|regret 13.934978
cell|wp8_a|2v2|mid|median 2.000000
cell|wp8_a|2v2|mid|m1 2
cell|wp8_a|2v2|mid|m1b 0
cell|wp8_a|2v2|mid|m2 0.000000
cell|wp8_a|1v1|late|by2 0.183824
cell|wp8_a|1v1|late|m6 PASS
cell|wp8_a|1v1|late|m4 ok
cell|wp8_a|1v1|late|dominated 0.430769
cell|wp8_a|1v1|late|blunder 0.000000
cell|wp8_a|1v1|late|regret 10.374214
cell|wp8_a|1v1|late|median 4.000000
cell|wp8_a|1v1|late|m1 4
cell|wp8_a|1v1|late|m1b 0
cell|wp8_a|1v1|late|m2 0.000000
cell|wp8_a|2v2|late|by2 0.735294
cell|wp8_a|2v2|late|m6 PASS
cell|wp8_a|2v2|late|m4 ok
cell|wp8_a|2v2|late|dominated 0.434564
cell|wp8_a|2v2|late|blunder 0.000000
cell|wp8_a|2v2|late|regret 13.273483
cell|wp8_a|2v2|late|median 2.000000
cell|wp8_a|2v2|late|m1 2
cell|wp8_a|2v2|late|m1b 0
cell|wp8_a|2v2|late|m2 0.000000
cell|wp8_b|1v1|mid|by2 0.316176
cell|wp8_b|1v1|mid|m6 PASS
cell|wp8_b|1v1|mid|m4 ok
cell|wp8_b|1v1|mid|dominated 0.419501
cell|wp8_b|1v1|mid|blunder 0.000000
cell|wp8_b|1v1|mid|regret 10.197505
cell|wp8_b|1v1|mid|median 3.000000
cell|wp8_b|1v1|mid|m1 2
cell|wp8_b|1v1|mid|m1b 0
cell|wp8_b|1v1|mid|m2 0.000000
cell|wp8_b|2v2|mid|by2 0.838235
cell|wp8_b|2v2|mid|m6 PASS
cell|wp8_b|2v2|mid|m4 ok
cell|wp8_b|2v2|mid|dominated 0.436069
cell|wp8_b|2v2|mid|blunder 0.000000
cell|wp8_b|2v2|mid|regret 14.053661
cell|wp8_b|2v2|mid|median 2.000000
cell|wp8_b|2v2|mid|m1 2
cell|wp8_b|2v2|mid|m1b 0
cell|wp8_b|2v2|mid|m2 0.000000
cell|wp8_b|1v1|late|by2 0.183824
cell|wp8_b|1v1|late|m6 PASS
cell|wp8_b|1v1|late|m4 ok
cell|wp8_b|1v1|late|dominated 0.431034
cell|wp8_b|1v1|late|blunder 0.000000
cell|wp8_b|1v1|late|regret 10.460132
cell|wp8_b|1v1|late|median 4.000000
cell|wp8_b|1v1|late|m1 4
cell|wp8_b|1v1|late|m1b 0
cell|wp8_b|1v1|late|m2 0.000000
cell|wp8_b|2v2|late|by2 0.735294
cell|wp8_b|2v2|late|m6 PASS
cell|wp8_b|2v2|late|m4 ok
cell|wp8_b|2v2|late|dominated 0.434564
cell|wp8_b|2v2|late|blunder 0.000000
cell|wp8_b|2v2|late|regret 13.378844
cell|wp8_b|2v2|late|median 2.000000
cell|wp8_b|2v2|late|m1 2
cell|wp8_b|2v2|late|m1b 0
cell|wp8_b|2v2|late|m2 0.000000
cell|spark_g|1v1|mid|by2 0.323529
cell|spark_g|1v1|mid|m6 PASS
cell|spark_g|1v1|mid|m4 ok
cell|spark_g|1v1|mid|dominated 0.000000
cell|spark_g|1v1|mid|blunder 0.000000
cell|spark_g|1v1|mid|regret 0.000000
cell|spark_g|1v1|mid|median 3.000000
cell|spark_g|1v1|mid|m1 8
cell|spark_g|1v1|mid|m1b 0
cell|spark_g|1v1|mid|m2 0.000000
cell|spark_g|2v2|mid|by2 0.838235
cell|spark_g|2v2|mid|m6 PASS
cell|spark_g|2v2|mid|m4 ok
cell|spark_g|2v2|mid|dominated 0.000000
cell|spark_g|2v2|mid|blunder 0.000000
cell|spark_g|2v2|mid|regret 0.000000
cell|spark_g|2v2|mid|median 2.000000
cell|spark_g|2v2|mid|m1 6
cell|spark_g|2v2|mid|m1b 0
cell|spark_g|2v2|mid|m2 0.000000
cell|spark_g|1v1|late|by2 0.191176
cell|spark_g|1v1|late|m6 PASS
cell|spark_g|1v1|late|m4 ok
cell|spark_g|1v1|late|dominated 0.000000
cell|spark_g|1v1|late|blunder 0.000000
cell|spark_g|1v1|late|regret 0.000000
cell|spark_g|1v1|late|median 3.000000
cell|spark_g|1v1|late|m1 10
cell|spark_g|1v1|late|m1b 0
cell|spark_g|1v1|late|m2 0.000000
cell|spark_g|2v2|late|by2 0.742647
cell|spark_g|2v2|late|m6 PASS
cell|spark_g|2v2|late|m4 ok
cell|spark_g|2v2|late|dominated 0.000000
cell|spark_g|2v2|late|blunder 0.000000
cell|spark_g|2v2|late|regret 0.000000
cell|spark_g|2v2|late|median 2.000000
cell|spark_g|2v2|late|m1 6
cell|spark_g|2v2|late|m1b 0
cell|spark_g|2v2|late|m2 0.000000
cell|spark_a|1v1|mid|by2 0.316176
cell|spark_a|1v1|mid|m6 PASS
cell|spark_a|1v1|mid|m4 ok
cell|spark_a|1v1|mid|dominated 0.342593
cell|spark_a|1v1|mid|blunder 0.002315
cell|spark_a|1v1|mid|regret 7.400655
cell|spark_a|1v1|mid|median 3.000000
cell|spark_a|1v1|mid|m1 12
cell|spark_a|1v1|mid|m1b 0
cell|spark_a|1v1|mid|m2 0.000000
cell|spark_a|2v2|mid|by2 0.838235
cell|spark_a|2v2|mid|m6 PASS
cell|spark_a|2v2|mid|m4 ok
cell|spark_a|2v2|mid|dominated 0.362403
cell|spark_a|2v2|mid|blunder 0.001938
cell|spark_a|2v2|mid|regret 10.684748
cell|spark_a|2v2|mid|median 2.000000
cell|spark_a|2v2|mid|m1 10
cell|spark_a|2v2|mid|m1b 0
cell|spark_a|2v2|mid|m2 0.000000
cell|spark_a|1v1|late|by2 0.183824
cell|spark_a|1v1|late|m6 PASS
cell|spark_a|1v1|late|m4 ok
cell|spark_a|1v1|late|dominated 0.365422
cell|spark_a|1v1|late|blunder 0.003929
cell|spark_a|1v1|late|regret 7.827370
cell|spark_a|1v1|late|median 4.000000
cell|spark_a|1v1|late|m1 18
cell|spark_a|1v1|late|m1b 0
cell|spark_a|1v1|late|m2 0.000000
cell|spark_a|2v2|late|by2 0.742647
cell|spark_a|2v2|late|m6 PASS
cell|spark_a|2v2|late|m4 ok
cell|spark_a|2v2|late|dominated 0.373720
cell|spark_a|2v2|late|blunder 0.001706
cell|spark_a|2v2|late|regret 10.573564
cell|spark_a|2v2|late|median 2.000000
cell|spark_a|2v2|late|m1 10
cell|spark_a|2v2|late|m1b 0
cell|spark_a|2v2|late|m2 0.000000
cell|spark_b|1v1|mid|by2 0.316176
cell|spark_b|1v1|mid|m6 PASS
cell|spark_b|1v1|mid|m4 ok
cell|spark_b|1v1|mid|dominated 0.341014
cell|spark_b|1v1|mid|blunder 0.000000
cell|spark_b|1v1|mid|regret 7.430185
cell|spark_b|1v1|mid|median 3.000000
cell|spark_b|1v1|mid|m1 8
cell|spark_b|1v1|mid|m1b 0
cell|spark_b|1v1|mid|m2 0.000000
cell|spark_b|2v2|mid|by2 0.838235
cell|spark_b|2v2|mid|m6 PASS
cell|spark_b|2v2|mid|m4 ok
cell|spark_b|2v2|mid|dominated 0.361004
cell|spark_b|2v2|mid|blunder 0.000000
cell|spark_b|2v2|mid|regret 10.725053
cell|spark_b|2v2|mid|median 2.000000
cell|spark_b|2v2|mid|m1 6
cell|spark_b|2v2|mid|m1b 0
cell|spark_b|2v2|mid|m2 0.000000
cell|spark_b|1v1|late|by2 0.183824
cell|spark_b|1v1|late|m6 PASS
cell|spark_b|1v1|late|m4 ok
cell|spark_b|1v1|late|dominated 0.362035
cell|spark_b|1v1|late|blunder 0.000000
cell|spark_b|1v1|late|regret 7.762806
cell|spark_b|1v1|late|median 4.000000
cell|spark_b|1v1|late|m1 10
cell|spark_b|1v1|late|m1b 0
cell|spark_b|1v1|late|m2 0.000000
cell|spark_b|2v2|late|by2 0.742647
cell|spark_b|2v2|late|m6 PASS
cell|spark_b|2v2|late|m4 ok
cell|spark_b|2v2|late|dominated 0.372014
cell|spark_b|2v2|late|blunder 0.000000
cell|spark_b|2v2|late|regret 10.606311
cell|spark_b|2v2|late|median 2.000000
cell|spark_b|2v2|late|m1 6
cell|spark_b|2v2|late|m1b 0
cell|spark_b|2v2|late|m2 0.000000
cell|denial_g|1v1|early|by2 0.007353
cell|denial_g|1v1|early|m6 report
cell|denial_g|1v1|early|m4 FAIL
cell|denial_g|1v1|early|dominated 0.000000
cell|denial_g|1v1|early|blunder 0.000000
cell|denial_g|1v1|early|regret 0.000000
cell|denial_g|1v1|early|median 6.000000
cell|denial_g|1v1|early|m1 12
cell|denial_g|1v1|early|m1b 0
cell|denial_g|1v1|early|m2 0.158693
cell|denial_g|2v2|early|by2 0.007353
cell|denial_g|2v2|early|m6 report
cell|denial_g|2v2|early|m4 ok
cell|denial_g|2v2|early|dominated 0.000000
cell|denial_g|2v2|early|blunder 0.000000
cell|denial_g|2v2|early|regret 0.000000
cell|denial_g|2v2|early|median 4.000000
cell|denial_g|2v2|early|m1 6
cell|denial_g|2v2|early|m1b 0
cell|denial_g|2v2|early|m2 0.123740
cell|denial_g|1v1|mid|by2 0.000000
cell|denial_g|1v1|mid|m6 PASS
cell|denial_g|1v1|mid|m4 FAIL
cell|denial_g|1v1|mid|dominated 0.000000
cell|denial_g|1v1|mid|blunder 0.000000
cell|denial_g|1v1|mid|regret 0.000000
cell|denial_g|1v1|mid|median 7.000000
cell|denial_g|1v1|mid|m1 10
cell|denial_g|1v1|mid|m1b 0
cell|denial_g|1v1|mid|m2 0.151885
cell|denial_g|2v2|mid|by2 0.000000
cell|denial_g|2v2|mid|m6 PASS
cell|denial_g|2v2|mid|m4 ok
cell|denial_g|2v2|mid|dominated 0.000000
cell|denial_g|2v2|mid|blunder 0.000000
cell|denial_g|2v2|mid|regret 0.000000
cell|denial_g|2v2|mid|median 4.000000
cell|denial_g|2v2|mid|m1 6
cell|denial_g|2v2|mid|m1b 0
cell|denial_g|2v2|mid|m2 0.119718
cell|denial_g|1v1|late|by2 0.000000
cell|denial_g|1v1|late|m6 PASS
cell|denial_g|1v1|late|m4 FAIL
cell|denial_g|1v1|late|dominated 0.000000
cell|denial_g|1v1|late|blunder 0.000000
cell|denial_g|1v1|late|regret 0.000000
cell|denial_g|1v1|late|median 7.000000
cell|denial_g|1v1|late|m1 10
cell|denial_g|1v1|late|m1b 0
cell|denial_g|1v1|late|m2 0.135735
cell|denial_g|2v2|late|by2 0.000000
cell|denial_g|2v2|late|m6 PASS
cell|denial_g|2v2|late|m4 ok
cell|denial_g|2v2|late|dominated 0.000000
cell|denial_g|2v2|late|blunder 0.000000
cell|denial_g|2v2|late|regret 0.000000
cell|denial_g|2v2|late|median 5.000000
cell|denial_g|2v2|late|m1 6
cell|denial_g|2v2|late|m1b 0
cell|denial_g|2v2|late|m2 0.105590
cell|denial_a|1v1|early|by2 0.051471
cell|denial_a|1v1|early|m6 report
cell|denial_a|1v1|early|m4 ok
cell|denial_a|1v1|early|dominated 0.262522
cell|denial_a|1v1|early|blunder 0.000000
cell|denial_a|1v1|early|regret 4.996170
cell|denial_a|1v1|early|median 4.000000
cell|denial_a|1v1|early|m1 6
cell|denial_a|1v1|early|m1b 0
cell|denial_a|1v1|early|m2 0.000000
cell|denial_a|2v2|early|by2 0.727941
cell|denial_a|2v2|early|m6 report
cell|denial_a|2v2|early|m4 ok
cell|denial_a|2v2|early|dominated 0.303982
cell|denial_a|2v2|early|blunder 0.000000
cell|denial_a|2v2|early|regret 8.333473
cell|denial_a|2v2|early|median 2.000000
cell|denial_a|2v2|early|m1 6
cell|denial_a|2v2|early|m1b 0
cell|denial_a|2v2|early|m2 0.000000
cell|denial_a|1v1|mid|by2 0.036765
cell|denial_a|1v1|mid|m6 PASS
cell|denial_a|1v1|mid|m4 FAIL
cell|denial_a|1v1|mid|dominated 0.257188
cell|denial_a|1v1|mid|blunder 0.000000
cell|denial_a|1v1|mid|regret 4.708884
cell|denial_a|1v1|mid|median 4.000000
cell|denial_a|1v1|mid|m1 6
cell|denial_a|1v1|mid|m1b 0
cell|denial_a|1v1|mid|m2 0.000000
cell|denial_a|2v2|mid|by2 0.676471
cell|denial_a|2v2|mid|m6 PASS
cell|denial_a|2v2|mid|m4 ok
cell|denial_a|2v2|mid|dominated 0.300000
cell|denial_a|2v2|mid|blunder 0.000000
cell|denial_a|2v2|mid|regret 8.088350
cell|denial_a|2v2|mid|median 2.000000
cell|denial_a|2v2|mid|m1 6
cell|denial_a|2v2|mid|m1b 0
cell|denial_a|2v2|mid|m2 0.000000
cell|denial_a|1v1|late|by2 0.014706
cell|denial_a|1v1|late|m6 PASS
cell|denial_a|1v1|late|m4 FAIL
cell|denial_a|1v1|late|dominated 0.254351
cell|denial_a|1v1|late|blunder 0.000000
cell|denial_a|1v1|late|regret 4.811494
cell|denial_a|1v1|late|median 5.000000
cell|denial_a|1v1|late|m1 6
cell|denial_a|1v1|late|m1b 0
cell|denial_a|1v1|late|m2 0.000000
cell|denial_a|2v2|late|by2 0.419118
cell|denial_a|2v2|late|m6 PASS
cell|denial_a|2v2|late|m4 ok
cell|denial_a|2v2|late|dominated 0.283847
cell|denial_a|2v2|late|blunder 0.000000
cell|denial_a|2v2|late|regret 7.504417
cell|denial_a|2v2|late|median 3.000000
cell|denial_a|2v2|late|m1 6
cell|denial_a|2v2|late|m1b 0
cell|denial_a|2v2|late|m2 0.000000
cell|denial_b|1v1|mid|by2 0.036765
cell|denial_b|1v1|mid|m6 PASS
cell|denial_b|1v1|mid|m4 FAIL
cell|denial_b|1v1|mid|dominated 0.257188
cell|denial_b|1v1|mid|blunder 0.000000
cell|denial_b|1v1|mid|regret 4.708884
cell|denial_b|1v1|mid|median 4.000000
cell|denial_b|1v1|mid|m1 6
cell|denial_b|1v1|mid|m1b 0
cell|denial_b|1v1|mid|m2 0.000000
cell|denial_b|2v2|mid|by2 0.676471
cell|denial_b|2v2|mid|m6 PASS
cell|denial_b|2v2|mid|m4 ok
cell|denial_b|2v2|mid|dominated 0.300000
cell|denial_b|2v2|mid|blunder 0.000000
cell|denial_b|2v2|mid|regret 8.088350
cell|denial_b|2v2|mid|median 2.000000
cell|denial_b|2v2|mid|m1 6
cell|denial_b|2v2|mid|m1b 0
cell|denial_b|2v2|mid|m2 0.000000
cell|denial_b|1v1|late|by2 0.014706
cell|denial_b|1v1|late|m6 PASS
cell|denial_b|1v1|late|m4 FAIL
cell|denial_b|1v1|late|dominated 0.254351
cell|denial_b|1v1|late|blunder 0.000000
cell|denial_b|1v1|late|regret 4.811494
cell|denial_b|1v1|late|median 5.000000
cell|denial_b|1v1|late|m1 6
cell|denial_b|1v1|late|m1b 0
cell|denial_b|1v1|late|m2 0.000000
cell|denial_b|2v2|late|by2 0.419118
cell|denial_b|2v2|late|m6 PASS
cell|denial_b|2v2|late|m4 ok
cell|denial_b|2v2|late|dominated 0.283177
cell|denial_b|2v2|late|blunder 0.000000
cell|denial_b|2v2|late|regret 7.505490
cell|denial_b|2v2|late|median 3.000000
cell|denial_b|2v2|late|m1 6
cell|denial_b|2v2|late|m1b 0
cell|denial_b|2v2|late|m2 0.000000
cell|denial_util_a|1v1|mid|by2 0.036765
cell|denial_util_a|1v1|mid|m6 PASS
cell|denial_util_a|1v1|mid|m4 FAIL
cell|denial_util_a|1v1|mid|dominated 0.306569
cell|denial_util_a|1v1|mid|blunder 0.000000
cell|denial_util_a|1v1|mid|regret 7.606456
cell|denial_util_a|1v1|mid|median 5.000000
cell|denial_util_a|1v1|mid|m1 8
cell|denial_util_a|1v1|mid|m1b 0
cell|denial_util_a|1v1|mid|m2 0.121168
cell|denial_util_a|2v2|mid|by2 0.606618
cell|denial_util_a|2v2|mid|m6 PASS
cell|denial_util_a|2v2|mid|m4 ok
cell|denial_util_a|2v2|mid|dominated 0.354195
cell|denial_util_a|2v2|mid|blunder 0.000688
cell|denial_util_a|2v2|mid|regret 10.662209
cell|denial_util_a|2v2|mid|median 2.000000
cell|denial_util_a|2v2|mid|m1 7
cell|denial_util_a|2v2|mid|m1b 0
cell|denial_util_a|2v2|mid|m2 0.079780
cell|denial_util_a|1v1|late|by2 0.007353
cell|denial_util_a|1v1|late|m6 PASS
cell|denial_util_a|1v1|late|m4 FAIL
cell|denial_util_a|1v1|late|dominated 0.306135
cell|denial_util_a|1v1|late|blunder 0.000000
cell|denial_util_a|1v1|late|regret 7.490566
cell|denial_util_a|1v1|late|median 5.000000
cell|denial_util_a|1v1|late|m1 12
cell|denial_util_a|1v1|late|m1b 0
cell|denial_util_a|1v1|late|m2 0.114110
cell|denial_util_a|2v2|late|by2 0.389706
cell|denial_util_a|2v2|late|m6 PASS
cell|denial_util_a|2v2|late|m4 ok
cell|denial_util_a|2v2|late|dominated 0.337838
cell|denial_util_a|2v2|late|blunder 0.000000
cell|denial_util_a|2v2|late|regret 9.950481
cell|denial_util_a|2v2|late|median 3.000000
cell|denial_util_a|2v2|late|m1 6
cell|denial_util_a|2v2|late|m1b 0
cell|denial_util_a|2v2|late|m2 0.072855
cell|denial_util_b|1v1|mid|by2 0.036765
cell|denial_util_b|1v1|mid|m6 PASS
cell|denial_util_b|1v1|mid|m4 FAIL
cell|denial_util_b|1v1|mid|dominated 0.239650
cell|denial_util_b|1v1|mid|blunder 0.000000
cell|denial_util_b|1v1|mid|regret 4.860567
cell|denial_util_b|1v1|mid|median 5.000000
cell|denial_util_b|1v1|mid|m1 8
cell|denial_util_b|1v1|mid|m1b 0
cell|denial_util_b|1v1|mid|m2 0.011943
cell|denial_util_b|2v2|mid|by2 0.665441
cell|denial_util_b|2v2|mid|m6 PASS
cell|denial_util_b|2v2|mid|m4 ok
cell|denial_util_b|2v2|mid|dominated 0.257426
cell|denial_util_b|2v2|mid|blunder 0.000000
cell|denial_util_b|2v2|mid|regret 8.101138
cell|denial_util_b|2v2|mid|median 2.000000
cell|denial_util_b|2v2|mid|m1 6
cell|denial_util_b|2v2|mid|m1b 0
cell|denial_util_b|2v2|mid|m2 0.008663
cell|denial_util_b|1v1|late|by2 0.007353
cell|denial_util_b|1v1|late|m6 PASS
cell|denial_util_b|1v1|late|m4 FAIL
cell|denial_util_b|1v1|late|dominated 0.243316
cell|denial_util_b|1v1|late|blunder 0.000000
cell|denial_util_b|1v1|late|regret 4.969261
cell|denial_util_b|1v1|late|median 5.000000
cell|denial_util_b|1v1|late|m1 10
cell|denial_util_b|1v1|late|m1b 0
cell|denial_util_b|1v1|late|m2 0.011364
cell|denial_util_b|2v2|late|by2 0.411765
cell|denial_util_b|2v2|late|m6 PASS
cell|denial_util_b|2v2|late|m4 ok
cell|denial_util_b|2v2|late|dominated 0.256359
cell|denial_util_b|2v2|late|blunder 0.000000
cell|denial_util_b|2v2|late|regret 7.621479
cell|denial_util_b|2v2|late|median 3.000000
cell|denial_util_b|2v2|late|m1 6
cell|denial_util_b|2v2|late|m1b 0
cell|denial_util_b|2v2|late|m2 0.007028
cell|full_util_a|1v1|mid|by2 0.286765
cell|full_util_a|1v1|mid|m6 PASS
cell|full_util_a|1v1|mid|m4 ok
cell|full_util_a|1v1|mid|dominated 0.505297
cell|full_util_a|1v1|mid|blunder 0.002119
cell|full_util_a|1v1|mid|regret 14.288264
cell|full_util_a|1v1|mid|median 3.000000
cell|full_util_a|1v1|mid|m1 6
cell|full_util_a|1v1|mid|m1b 16
cell|full_util_a|1v1|mid|m2 0.000000
cell|full_util_a|2v2|mid|by2 0.816176
cell|full_util_a|2v2|mid|m6 PASS
cell|full_util_a|2v2|mid|m4 ok
cell|full_util_a|2v2|mid|dominated 0.531915
cell|full_util_a|2v2|mid|blunder 0.003546
cell|full_util_a|2v2|mid|regret 18.040108
cell|full_util_a|2v2|mid|median 2.000000
cell|full_util_a|2v2|mid|m1 4
cell|full_util_a|2v2|mid|m1b 24
cell|full_util_a|2v2|mid|m2 0.000000
cell|full_util_a|1v1|late|by2 0.169118
cell|full_util_a|1v1|late|m6 PASS
cell|full_util_a|1v1|late|m4 ok
cell|full_util_a|1v1|late|dominated 0.496269
cell|full_util_a|1v1|late|blunder 0.000933
cell|full_util_a|1v1|late|regret 14.023518
cell|full_util_a|1v1|late|median 3.000000
cell|full_util_a|1v1|late|m1 8
cell|full_util_a|1v1|late|m1b 16
cell|full_util_a|1v1|late|m2 0.000000
cell|full_util_a|2v2|late|by2 0.720588
cell|full_util_a|2v2|late|m6 PASS
cell|full_util_a|2v2|late|m4 ok
cell|full_util_a|2v2|late|dominated 0.522943
cell|full_util_a|2v2|late|blunder 0.001582
cell|full_util_a|2v2|late|regret 17.351274
cell|full_util_a|2v2|late|median 2.000000
cell|full_util_a|2v2|late|m1 4
cell|full_util_a|2v2|late|m1b 24
cell|full_util_a|2v2|late|m2 0.000000
cell|full_util_b|1v1|mid|by2 0.323529
cell|full_util_b|1v1|mid|m6 PASS
cell|full_util_b|1v1|mid|m4 ok
cell|full_util_b|1v1|mid|dominated 0.305104
cell|full_util_b|1v1|mid|blunder 0.004640
cell|full_util_b|1v1|mid|regret 7.412141
cell|full_util_b|1v1|mid|median 3.000000
cell|full_util_b|1v1|mid|m1 8
cell|full_util_b|1v1|mid|m1b 0
cell|full_util_b|1v1|mid|m2 0.000000
cell|full_util_b|2v2|mid|by2 0.838235
cell|full_util_b|2v2|mid|m6 PASS
cell|full_util_b|2v2|mid|m4 ok
cell|full_util_b|2v2|mid|dominated 0.311047
cell|full_util_b|2v2|mid|blunder 0.011628
cell|full_util_b|2v2|mid|regret 10.663843
cell|full_util_b|2v2|mid|median 2.000000
cell|full_util_b|2v2|mid|m1 6
cell|full_util_b|2v2|mid|m1b 0
cell|full_util_b|2v2|mid|m2 0.000000
cell|full_util_b|1v1|late|by2 0.191176
cell|full_util_b|1v1|late|m6 PASS
cell|full_util_b|1v1|late|m4 ok
cell|full_util_b|1v1|late|dominated 0.318540
cell|full_util_b|1v1|late|blunder 0.002959
cell|full_util_b|1v1|late|regret 7.645991
cell|full_util_b|1v1|late|median 3.000000
cell|full_util_b|1v1|late|m1 10
cell|full_util_b|1v1|late|m1b 0
cell|full_util_b|1v1|late|m2 0.000000
cell|full_util_b|2v2|late|by2 0.742647
cell|full_util_b|2v2|late|m6 PASS
cell|full_util_b|2v2|late|m4 ok
cell|full_util_b|2v2|late|dominated 0.330508
cell|full_util_b|2v2|late|blunder 0.009322
cell|full_util_b|2v2|late|regret 10.574039
cell|full_util_b|2v2|late|median 2.000000
cell|full_util_b|2v2|late|m1 6
cell|full_util_b|2v2|late|m1b 0
cell|full_util_b|2v2|late|m2 0.000000
cell|router_g|2v2|mid|by2 0.838235
cell|router_g|2v2|mid|m6 PASS
cell|router_g|2v2|mid|m4 ok
cell|router_g|2v2|mid|dominated 0.000000
cell|router_g|2v2|mid|blunder 0.000000
cell|router_g|2v2|mid|regret 0.000000
cell|router_g|2v2|mid|median 2.000000
cell|router_g|2v2|mid|m1 6
cell|router_g|2v2|mid|m1b 0
cell|router_g|2v2|mid|m2 0.000000
cell|router_g|2v2|late|by2 0.742647
cell|router_g|2v2|late|m6 PASS
cell|router_g|2v2|late|m4 ok
cell|router_g|2v2|late|dominated 0.000000
cell|router_g|2v2|late|blunder 0.000000
cell|router_g|2v2|late|regret 0.000000
cell|router_g|2v2|late|median 2.000000
cell|router_g|2v2|late|m1 6
cell|router_g|2v2|late|m1b 0
cell|router_g|2v2|late|m2 0.000000
cell|router_a|2v2|mid|by2 0.838235
cell|router_a|2v2|mid|m6 PASS
cell|router_a|2v2|mid|m4 ok
cell|router_a|2v2|mid|dominated 0.360465
cell|router_a|2v2|mid|blunder 0.000000
cell|router_a|2v2|mid|regret 10.589617
cell|router_a|2v2|mid|median 2.000000
cell|router_a|2v2|mid|m1 6
cell|router_a|2v2|mid|m1b 0
cell|router_a|2v2|mid|m2 0.000000
cell|router_a|2v2|late|by2 0.742647
cell|router_a|2v2|late|m6 PASS
cell|router_a|2v2|late|m4 ok
cell|router_a|2v2|late|dominated 0.370307
cell|router_a|2v2|late|blunder 0.000000
cell|router_a|2v2|late|regret 10.420121
cell|router_a|2v2|late|median 2.000000
cell|router_a|2v2|late|m1 6
cell|router_a|2v2|late|m1b 0
cell|router_a|2v2|late|m2 0.000000
cell|borrow_g|2v2|mid|by2 0.801471
cell|borrow_g|2v2|mid|m6 PASS
cell|borrow_g|2v2|mid|m4 ok
cell|borrow_g|2v2|mid|dominated 0.000000
cell|borrow_g|2v2|mid|blunder 0.000000
cell|borrow_g|2v2|mid|regret 0.000000
cell|borrow_g|2v2|mid|median 2.000000
cell|borrow_g|2v2|mid|m1 6
cell|borrow_g|2v2|mid|m1b 13
cell|borrow_g|2v2|mid|m2 0.000000
cell|borrow_g|2v2|late|by2 0.661765
cell|borrow_g|2v2|late|m6 PASS
cell|borrow_g|2v2|late|m4 ok
cell|borrow_g|2v2|late|dominated 0.000000
cell|borrow_g|2v2|late|blunder 0.000000
cell|borrow_g|2v2|late|regret 0.000000
cell|borrow_g|2v2|late|median 2.000000
cell|borrow_g|2v2|late|m1 6
cell|borrow_g|2v2|late|m1b 16
cell|borrow_g|2v2|late|m2 0.000000
cell|borrow_a|2v2|mid|by2 0.801471
cell|borrow_a|2v2|mid|m6 PASS
cell|borrow_a|2v2|mid|m4 ok
cell|borrow_a|2v2|mid|dominated 0.366445
cell|borrow_a|2v2|mid|blunder 0.000000
cell|borrow_a|2v2|mid|regret 10.780894
cell|borrow_a|2v2|mid|median 2.000000
cell|borrow_a|2v2|mid|m1 6
cell|borrow_a|2v2|mid|m1b 12
cell|borrow_a|2v2|mid|m2 0.000000
cell|borrow_a|2v2|late|by2 0.669118
cell|borrow_a|2v2|late|m6 PASS
cell|borrow_a|2v2|late|m4 ok
cell|borrow_a|2v2|late|dominated 0.371931
cell|borrow_a|2v2|late|blunder 0.000000
cell|borrow_a|2v2|late|regret 10.591999
cell|borrow_a|2v2|late|median 2.000000
cell|borrow_a|2v2|late|m1 6
cell|borrow_a|2v2|late|m1b 15
cell|borrow_a|2v2|late|m2 0.000000
jitter|q_cpu_a|1v1|mid|lo 0.323529
jitter|q_cpu_a|1v1|mid|hi 0.334559
jitter|q_cpu_a|2v2|mid|lo 0.838235
jitter|q_cpu_a|2v2|mid|hi 0.841912
jitter|q_cpu_a|1v1|late|lo 0.172794
jitter|q_cpu_a|1v1|late|hi 0.183824
jitter|q_cpu_a|2v2|late|lo 0.742647
jitter|q_cpu_a|2v2|late|hi 0.746324
jitter|wp8_a|1v1|mid|lo 0.312500
jitter|wp8_a|1v1|mid|hi 0.312500
jitter|wp8_a|2v2|mid|lo 0.838235
jitter|wp8_a|2v2|mid|hi 0.841912
jitter|wp8_a|1v1|late|lo 0.176471
jitter|wp8_a|1v1|late|hi 0.183824
jitter|wp8_a|2v2|late|lo 0.731618
jitter|wp8_a|2v2|late|hi 0.742647
jitter|spark_a|1v1|mid|lo 0.323529
jitter|spark_a|1v1|mid|hi 0.334559
jitter|spark_a|2v2|mid|lo 0.838235
jitter|spark_a|2v2|mid|hi 0.841912
jitter|spark_a|1v1|late|lo 0.172794
jitter|spark_a|1v1|late|hi 0.183824
jitter|spark_a|2v2|late|lo 0.742647
jitter|spark_a|2v2|late|hi 0.746324
jitter|denial_a|1v1|mid|lo 0.036765
jitter|denial_a|1v1|mid|hi 0.036765
jitter|denial_a|2v2|mid|lo 0.672794
jitter|denial_a|2v2|mid|hi 0.683824
jitter|denial_a|1v1|late|lo 0.014706
jitter|denial_a|1v1|late|hi 0.014706
jitter|denial_a|2v2|late|lo 0.419118
jitter|denial_a|2v2|late|hi 0.437500
match_baseline 1
wild_m6_fails 0
kit_m6_fails 1
wild_m4_fails 0
script_both_turn1 272
cpu_a_both_turn1 0
cpu_b_both_turn1 0
util_a_both_turn1 12
wild_leak_casts 0
bulwark_estimate 110.000000
taxed_zero_today 1
taxed_zero_world 0
spark_a_full 0.000000
drill_a 4.000000
drill_b 80.000000
tie_first 1
no_rest 1
NUMS -->

