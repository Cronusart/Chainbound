# AI decision quality v5

Analysis only. Nothing here is implemented. Items that are not already decided are **PROPOSAL**. No repo file was edited. No branch, no commit, no pull request. `Docs/GameTheory/` was not read.

Source of truth: the snapshot `chainbound_combat_snapshot_slim_20261105_0217` (local tree, 2026-11-05 about 2:17 AM CST), unzipped to `/tmp/cb_snapshot`. Seed `20261105`. Every fight number is written by `ai_decision_quality_v5_sim.py`. Every current-code claim is re-checked by `ai_decision_quality_v5_check.py`.

The wild CPU is still Aggressive, and it is one divisor away from the package-N clock. That clock reproduces the published by-turn-2 counts on all six cells: 1v1 104/272, 90/272, 52/272 and 2v2 240/272, 232/272, 202/272. The live score, damage per printed AP, does not cross the ceiling. It leaves 1v1 mid at 88/272 and 1v1 late at 50/272. Humpacked is the gap. Streamlined Flow charges Zipped Strikes at 1 AP above 70% HP, and the score still divides by the printed 2, so Lean Hit wins on 15 of 16 foes. Scoring the AP actually charged puts both cells back on 90/272 and 52/272 and does not go past them.

D-30 has landed for Gain, Drain, Steal, Transfer, a foe Tax, and a boss-move lookahead. On a quiet mirror, Utility no longer taxes, banks, or feints. The flat +30 is still the score for an `ArmUtilityWindow`, so Memory Leak is 38 and it beats Cipher Shot into Blockwyrm (35.0). A 0 AP hit still adds nothing from the damage term. The lethal bonus is still computed on the most vulnerable foe and then copied onto every copy of the move, so a 20 HP foe in slot 1 stays unkilled when slot 0 ties the score. Rattlestake, slower and about to be KO'd, clicks Pulse Shot over Quick Jab on 8 of 8 of those boards. A lookahead that is allowed to Pass raises 2v2 mid from 232/272 to 238/272 and fails D-02. The wild CPU stays off Pass, which is D-29.

## (a) Headline and top 5 PROPOSALs

1. **PROPOSAL. Divide Aggressive's damage term by the AP actually charged.** Printed Zipped Strikes scores 138.6 against Lean Hit at 229.5. Charged, the same pair is 261.3 against 229.5, and the clock hit is 28.5 against 24.7. 1v1 mid goes from 88/272 to 90/272. No gated cell goes over the ceiling.
2. **PROPOSAL. Put the damage term and the +50 on the foe the action will hit.** Both slots currently score 221.927 when slot 1 is at 20 HP, and strict `>` keeps slot 0. That is the Automated Pressure holder when the passive is equipped there. An equal hit belongs on the other foe.
3. **PROPOSAL. If the user is slower, a PRIOR move's clock hit KOs, and the foe's hit KOs the user, take the PRIOR move.** Rattlestake clicks Pulse Shot on all 8 of those boards. The same override does not move a gated cell of the package-N clock, so D-02 is neutral there. Do not add a Pass.
4. **PROPOSAL. Score a 0 AP damaging move as the hit, and score a self Gain AP on the next turn.** Lossless Spark's estimate is 27.5 and its Utility damage term is 0, so Trickle Charge at 24.5 wins. Bean Sip at 2 AP scores 4.47 against Bean Beam at 3.47 because the +1 is treated as a beam the sip can spend now. Wild pools contain neither card, so the 272-pair clock does not move.
5. **PROPOSAL. Finish D-30 for the opcodes it still skips, and do not teach the wild CPU to Pass.** Memory Leak, Fox Feint, and Crystal Focus still take the flat +30. Leak at 38 beats Cipher Shot at 35.0 into Blockwyrm. AP Reserve scores 0, under a swap at 1. A lookahead that may Pass fails D-02 on every 2v2 cell (early +4, mid +6, late +4). Leave D-29 in place.

## (b) Verification

```text
CB_SNAP=/tmp/cb_snapshot python3 ai_decision_quality_v5_check.py
CB_SNAP=/tmp/cb_snapshot python3 ai_decision_quality_v5_sim.py
```

Check tally: **93 PASS / 0 FAIL / 93 checked.** A check id in the text is that row. Sim lines are the `CELL`, `GATE`, `PROBE`, and `UTIL` rows in `ai_decision_quality_v5_sim.out`. Seed `20261105`. The fight clock is the package-N clock already in the snapshot (`hp_no_caps_sim` on `passives_statuses_v4_sim`): roll 0.925, no separate crit, signature chemistry, one action per active body. The AI score beside it is the live one: `power * (attack/defense) * average hits * accuracy / printed AP * 10`, plus 50 when that estimate meets the focus foe's HP, plus the chemistry term. Held items D-16, D-20, D-25, D-26, and D-32 are not equipped.

| Id | What it locks |
| --- | --- |
| C01–C04 | Aggressive is damage-per-AP times 10, strict `>`, non-damage 0.1, swap 0.05, no bank, lethal bonus on `PickTarget` MostVulnerable |
| C05–C08 | `DamagePerAP` is 0 at printed cost 0 and divides by printed AP. `EstimateDamage` is 0 at power 0. It uses defense and the attack-stat override. Pass exists only when nothing is legal |
| C09–C17 | D-30 replaces +30 only for Gain, Drain, Steal, Transfer, Bank, and a foe Tax. `ArmUtilityWindow` is outside that list. Bank falls through the switch and scores 0. Self Gain AP is scored on the post-pay bar. Transfer ignores speed. Boss lookahead is called |
| C18–C21 | Defensive's non-lethal attack uses the no-target divisor. The block bank is Utility and Defensive only. A 0-cost move still adds Taxed before the floor. There is no 0-AP start flag |
| C22–C25 | Fee Collector runs once, at turn start, on the highest-AP foe above the holder. OnTargeted is dispatched. Recharge ticks on the bench. `CreateAI` does not read difficulty |
| C30–C34 | Typeless inherits the primary type. The chemistry score has no Meme branch. Meme cells are 0. Every secondary type is 0 |
| C36–C45 | Leak recharges 2 and is a window, not `DrainAP`. Tax is `DrainAP:1`. Pressure is `OnTargeted`. Crystal Focus is an ungated 0 AP heal. Low AP Burst is `GainAP:1` at `APAtMost:1`. The WP8 ids are absent |
| C47–C58, C64 | Jab is 1 AP power 16 with PRIOR. Lean Hit is 1/25. Zipped Strikes is 2/17. Streamlined Flow discounts 1 above 70% HP. Humpacked learns all three |
| C74, C76, C79, C84, C93 | Chemistry divides by the effective cost. `ScoreAction` never mentions recharge. The WP7 tests cover Tax, the router, and "Aggressive never banks." No AI file reads PRIOR. The queue has a priority block |

## (c) AI code map

Wild and authoritative battles construct Aggressive [C26]. Cofi is Utility, personality 3 [C27]. The intro is Aggressive and the manual provider is Random [C28]. The harness has the same five-way switch [C29]. Nothing under `Runtime/AI` reads `EncounterDifficulty` [C25] [C85]. One personality drives every active on the team. The block bank in `ShouldBankForGreaterBlock` is called by Utility and Defensive only [C19]. Aggressive never calls it [C03].

**Legal list.** `AIHelpers.GetLegalActions` (`AIHelpers.cs:15`) keeps a move the eligibility service accepts, then adds swaps, then adds Pass only when that list is empty [C08]. With chemistry on, a damaging move becomes one action per living foe, and a plain spread stays one untargeted action scored by the sum [C77] [C78]. The slot is written on those actions. Non-damage moves stay untargeted unless Utility's AP-payload expander rewrites them (`UtilityStatusAI.cs:183`).

**Aggressive** (`AggressiveAI.cs:53`). Damaging moves score `DamagePerAP * 10` plus the chemistry score on the action, plus 50 if `EstimateDamage` against the most vulnerable foe meets that foe's HP [C01] [C04]. The vulnerable foe is `1 - HP fraction` on the first two actives [C86]. It is not the action's target. Anything else scores 0.1. A swap scores 0.05. The first strict `>` wins, so a tie keeps list order. There is no type comparison [C92] and no PRIOR read [C84].

**The estimate** (`AIHelpers.cs:238`). `power * (attack/defense) * average hits * accuracy`. Defense comes from `ResolveDamageStats`, so Bulwark Blow uses Melee Defense as the attack stat [C07]. Power 0 returns 0 [C06]. There is no wall, no Defensive Reflex 20%, no percent-of-max, no roll, and no crit. `DamagePerAP` (`AIHelpers.cs:259` and `:269`) divides by the printed `apCost` and returns 0 when that cost is 0 [C05]. The chemistry term divides the same estimate by `max(1, effectiveCost)` [C74]. One click uses two divisors.

**Utility** (`UtilityStatusAI.cs:69`). A swap scores 1. Pass scores 0 [C13]. If the move is not damaging and `HasApPayload` hits, the flat +30 is skipped and the payload is scored [C09]. The payload list is Gain, Drain, Steal, Transfer, Bank, and a foe `NextMoveAPSurcharge` [C10]. `ArmUtilityWindow` is not on it, so Memory Leak, Fox Feint, Chilling Retort, Network Response, and Overflow Reboot still take +30, plus 10 when the foe's status list is empty, minus the cost. Bank is on the list, and the scoring switch has no Bank case, so AP Reserve is 0 [C11]. A drain that does not blank is 4 AP of carry, then `* 2 / max(2, cost)` [C73]. "Acts first" is raw speed `>` [C14]. A self Gain AP adds an immediate unlock on the post-pay bar [C17] and, separately, the boss-move lookahead [C15]. A transfer scores the ally's current AP plus the gift with no speed test [C16]. Damaging moves use `EstimateDamage / effectiveCost * 2` when the cost is positive and 0 otherwise, against the least-debuffed foe rather than the action's target [C12]. A boss-only move the actor can afford adds 60 [C13].

**Defensive** (`DefensiveAI.cs`). The ladder is unchanged: a lethal on the weakest foe using the target-aware estimate, then the block bank, then the first swap under 20% HP, then the first support, then the first self buff, then `DamagePerAP(actor, move)` with no target [C18]. That no-target overload divides by 100.

**What the engine already does, and the score does not read.** Fee Collector is turn-start, after regen, on the highest-AP foe who is above the holder [C22] [C87]. It is in no learn pool [C63]. Automated Pressure drains the first foe who targets the holder, after that foe has paid, and it is in no pool [C38] [C63]. Recharge ticks on the bench [C23] [C24]. A 0-cost move with Taxed still costs 1, because the surcharge is added before the floor [C20]. There is no `startedTurnAtZeroAp` flag [C20]. The four non-passive 0 AP rows are `ap_boost`, `fuel_surge`, `crystal_focus`, and `ap_reserve` [C89]. The three damaging 1 AP moves are Quick Jab, Rapid Strike, and Lean Hit [C90]. Rapid Strike is in no pool [C65]. The WP8 candy ids are absent [C45].

**Meme.** Meme is type 14, Ghost's primary, and the matrix has no Meme cell [C32] [C33]. `ScoreTarget` calls `ResolveAttackType` and has no Meme branch [C31]. A typed Meme move therefore scores no reaction. A typeless move inherits the attacker's primary type [C30], so a Gas body's typeless copy of Gas Bump takes Gas's chemistry. That is the live inherit rule, not a Meme reaction. Every species secondary type is 0 [C34]. No proposal here depends on a second type.

## (d) Prior-finding status

Status is against this snapshot. v4 is `AI_DECISION_QUALITY_V4_ANALYSIS.md` (2 Nov). The master is `COMBAT_ISSUES_MASTER_V3.md`.

| Earlier finding | Status now |
| --- | --- |
| Aggressive never Passes to bank (D-29) | Still true, and decided. `AggressiveAi_StillNeverBanks` is in the WP7 tests [C03] [C79]. A lookahead that may Pass fails the 2v2 gate. Do not reopen it. |
| `EstimateDamage` ignores defense | Fixed for the target-aware overload, including Bulwark's attack stat [C07]. The WP0a test locks it [C81]. Walls, Reflex's 20%, percent-of-max, the roll, and the crit are still out [C06]. |
| Defensive's non-lethal hit divides by 100 | Still open [C18]. On Blockwyrm into Validape the bad divisor and the real one both pick Bulwark (legacy 13.2 per AP versus 21.3). The number is wrong. This pair's click is not. |
| `DamagePerAP` is 0 at cost 0 | Still open [C05]. No wild damaging move has printed cost 0 [C89], so the pool clock never sees it. The candy probe does. |
| Utility flat +30, and payloads unread (D-30) | Partly fixed. Gain, Drain, Steal, Transfer, foe Tax, and the boss lookahead are scored, and the WP7 tests pin Tax and the router [C09] [C79]. Windows, empty utilities, Crystal Focus, and strips still take +30 [C10]. |
| Utility Deghoul taxes all 8 quiet turns | Fixed on a mirror. Tax scores 3.0, Gas Bump scores 64.6, and the quiet line is Gas Bump eight times. A faster blank at foe AP 2 scores Tax at 65.6 against 64.6, which is the landed test, not the old category bonus. |
| Utility Rattlestake banks all 8 turns | Fixed when a chip is legal. Reserve scores 0 against Pulse Shot at 24.1. New hole: 0 loses to a swap at 1, so a bench replaces the bank when nothing else is legal. |
| Fox Feint wins the 39-tie | The click is fixed. Feint still scores 39.0. Refined Striker scores 48.1, so the quiet line is the striker. The 39 is still what an empty window is worth. |
| Memory Leak recharge 0, and Utility leaks for 10 turns | The row is fixed: recharge 2, card text included [C36]. The score is not. Leak is still +30 because it is an `ArmUtilityWindow` [C10]. On a Keyper mirror Cipher Shot scores 52.7 and the line is the chip. Into Blockwyrm the chip falls to 35.0 and Leak at 38 wins. Recharge is never a penalty [C76]. |
| Fee Collector drains the first actor in the queue | Fixed. One call, from turn start, highest AP, and only if that foe is above the holder [C22]. The score still does not read it. It is not in a pool [C63]. |
| Transaction Tax is a steal the CPU cannot see | The row is `DrainAP:1` [C37]. Utility scores that drain. Aggressive still scores the move at 0.1, and Deghoul's fight line is Gas Bump (552 casts, the only move). |
| Automated Pressure is a random end-of-turn drop | The row is `OnTargeted` drain 1, first foe, after they pay [C38]. The score still has no such term. The tie still keeps slot 0. This is newly a live mis-target rather than a hypothetical card. |
| Defensive Reflex drains itself | Fixed on the row: 20% mitigation and Tax on the first hit, no self drain [C43]. The 20% is still outside `EstimateDamage` [C06]. |
| AP Router is 2 AP and unscored | The row is 1 AP, `TransferAP:2`, recharge 2 [C42]. Utility scores the unlock. It does not ask who moves first [C16]. |
| Low AP Burst is Speed +3 | Fixed on the row: `GainAP:1` [C40]. The 2026-11-04 test pins the gate at `APAtMost:1`, so a normal regen to 2 does not open it; a Drained regen does [C80]. It is in no pool [C63]. No personality scores the passive. |
| Spark, Core Drill, and the drain guards score 0 | Still open, and the rows are still absent [C45] [C06]. The probe below uses the decided numbers only as a score, not as a catalog row. |
| 0-cost under Taxed costs 1, and there is no 0-AP start flag | Still open against the decided package [C20]. |
| No priority and no recharge in the score | Still open [C84] [C14] [C76]. The queue's priority block is real [C93]. Rattlestake's fight casts of Quick Jab are the 1 AP turns, not the KO turns. |
| Slot 0 and the lethal bonus on the wrong foe | Still open for the damage term [C04]. Chemistry now writes a slot [C78], and then Aggressive adds one shared damage number on top. |
| Bench recharge is unread | The tick is in [C23]. Swap is still 0.05 or 1 [C02]. A legal chip is never given up so a benched attacker can come in. |
| One personality, difficulty unread | Still open [C25] [C85]. Not proposed as a new class. |
| Typeless can win a tie over a typed move | One opening board in 272 has a typeless click whose expected damage is at least matched by a typed alternative, and that typed move is not more than half a HP better. Not a gate. |

## (e) Misplay catalogue

### The clock

272 ordered pairs, mirrors skipped. M6 gates mid and late. Early is a report. "Over" means the by-turn-2 count is higher than the reproduced greedy ceiling. The live policies below do not go over a gated cell. The lookahead does, on 2v2 only.

| Policy | 1v1 early | 1v1 mid | 1v1 late | 2v2 early | 2v2 mid | 2v2 late |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Greedy, the N clock | 104 | 90 | 52 | 240 | 232 | 202 |
| Printed AP, the wild score | 104 | 88 | 50 | 238 | 232 | 202 |
| Charged AP | 104 | 90 | 52 | 238 | 232 | 202 |
| Lookahead, Pass allowed | 100 | 88 | 48 | 244 | 238 | 206 |
| Random legal, seed 20261105 | 64 | 54 | 10 | 222 | 207 | 172 |
| PRIOR override, gated cells |  | 88 | 50 |  | 232 | 202 |

Means, 1v1 mid: greedy 3.1471, printed 3.1618, charged 3.1544. The charged policy is shorter than the live score by 0.0074 and longer than greedy by 0.0073, with the same 90 finishes. 1v1 late means: greedy 3.6471, printed 3.7206, charged 3.6618. Past-7 on the printed 1v1 late cell is 0.0221, under the 0.08 stall line. Random 1v1 mid is 54/272 and the mean is 0.4485 longer than greedy. The live score is not that brain. It is the chip, two finishes behind the clock.

### Opening picks, bar of 2, mid, 272 pairs

Fourteen species click one move on all 16 foes. The printed score disagrees with total expected damage on 19 of 272 pairs. Fifteen are Humpacked clicking Lean Hit where Zipped Strikes deals more (Balloom 23.75 against 34.2, Keyper 24.7 against 28.5). Two are Marrowhead clicking Partition Shot over Precision Strike (28.5 against 33.0, and 42.75 against 49.0). One is Forkrook, Fork Spray 24.7 against Chain Fork 25.65. One is Kitsauto, Refined Striker 36.9 against Blade Flurry 37.05. Exact score ties: 0. At a bar of 1 the same census passes 224 times, clicks Quick Jab 32 times, Lean Hit 15, and Zipped Strikes once.

At a bar of 4, 6, and 10 the score does take Bulwark Blow, Cinder Burst, Fork Split, Cryo Ray, and Hammer Sync, all 16 foes. It still refuses Gas War, Deep Dig, Cipher Burst, and Pickaxe Flurry at 10 AP. Those four lose on damage per printed AP to Gas Bump, Ore Strike, Cipher Shot, and Deep Reap. An AP cut would hand the CPU the heavy. D-18 already closed that cut. This round does not reopen it.

Across the printed-score fights the chip is the whole line for Balloom (Gas Bump 503), Cinislug (Pulse Shot 590), Crackett (Seam Cut 450), Deghoul (Gas Bump 552), Gilarime (Frost Shot 672), Hopoch (Yield Spike 550), Keyper (Cipher Shot 534), Kreechank, Marrowhead, and Minefolk. Cinder Burst, Cryo Ray, Fork Split, and Cipher Burst are cast 0 times. At a forced bar of 4 those four are the click, so the fight never hands them the AP. Bulwark Blow is cast 518 times and Stone Barrage 318, which means Blockwyrm's bar does reach 3 often enough for the score to take the heavy it already prefers at a bar of 4. Quick Jab is cast 68 times. Those are the turns the bar is at 1, not the turns the jab would have landed first.

### Humpacked, the charged-AP split

Both moves are legal at 2 AP. Lean Hit is power 25, 1 hit, printed 1, charged 1, estimate 21.49, clock hit 24.7, score 229.5 either way. Zipped Strikes is power 17, 2 hits, printed 2, charged 1, estimate 24.55, clock hit 28.5, printed score 138.6, charged score 261.3. Chemistry uses the charged cost already [C74]. The damage term does not [C05]. The click follows the damage term.

### Priority

No full-HP pair is one-shot by the foe, so the "jab or die" band is not the opener (0 boards checked). Set the user's HP to the foe's hit and the foe's HP to Quick Jab's clock hit. Rattlestake is the slower body with a pooled PRIOR attack. All 8 of those boards click Pulse Shot. The jab's clock hit is the foe's remaining HP (6.65 to 12.35 on the stored examples) and the user is the one who dies if Pulse Shot waits for the speed block. Crackett also learns the jab and is faster than the field, so priority is not what keeps Crackett alive. The PRIOR override, added on top of the printed score, does not change a gated cell: the counts and the means match the printed row. The constructed losses are real. They are not what moves the 272-pair gate.

### Targets, Automated Pressure, walls

Kitsauto into two Blockwyrms, Refined Striker, slot 1 at 20 HP and slot 0 at full. The vulnerable foe is slot 1. The estimate on that foe is 31.91, so both actions take the +50. Chemistry is 12.382 on each. Both actions score 221.927. Strict `>` keeps the first, which is slot 0 [C04]. The clock hit on slot 1 is 28.8, which KOs 20 HP. The hit is delivered to the healthy body. If slot 0 is holding Automated Pressure, that is also the foe whose toll fires after the attacker pays [C38]. An equal hit on the other foe skips the toll and gets the KO. The package-N clock always strikes the lowest-HP foe no matter what the score picked, so this miss is not inside the table above.

Cinislug's Pulse Shot estimates 21.70 into Blockwyrm. A 50% wall would make that 10.85. The estimate does not change when the wall is up [C06]. Cinislug's own fight line never clicks Ember Wall, because a wall is not a damaging move and Aggressive scores it 0.1. The wall matters when a player has already put it up.

### Utility payloads, the ones D-30 reached and the ones it did not

| Board | Utility on the utility | Utility on the chip | Who wins |
| --- | ---: | ---: | --- |
| Deghoul mirror, Tax, foe at 2 AP, same speed | 3.0 | Gas Bump 64.6 | chip |
| Deghoul faster, foe at 2 AP, the drain blanks | 65.6 | 64.6 | Tax, by 1.0 |
| Deghoul faster, foe at 6 AP | 3.0 | 64.6 | chip |
| Deghoul, foe at 0 AP | −1.0 | 64.6 | chip |
| Keyper mirror, Leak | 38.0 | Cipher Shot 52.7 | chip |
| Keyper into Blockwyrm, Leak | 38.0 | Cipher Shot 35.0 | Leak |
| Rattlestake, Reserve | 0.0 | Pulse Shot 24.1 | chip, and Reserve loses to a swap at 1 |
| Kitsauto, Fox Feint | 39.0 | Refined Striker 48.1 | chip |
| Deghoul, Crystal Focus, ungated, at 2 AP | 40.0 | Gas Bump 64.6 | chip |
| Cofi base stats, Sip versus Beam, at 2 AP | Sip 4.47 | Beam 3.47 | Sip, and Beam's estimate is 5.47 |
| Cofi, same pair, at 4 AP | Sip 34.57 | Beam 3.47 | Sip, now from the grind lookahead (grind estimate 41.04) |

The quiet mirrors, eight turns, foe never swings: Aggressive and Utility both click Gas Bump, Cipher Shot, Pulse Shot, and Refined Striker for all eight. That is the v4 stall, closed, on those four boards. The tank board is the one the flat 30 still takes. Leak deals no damage and the score does not know it will be illegal next turn.

Eight bodies are faster than Rattlestake and would be told they act before Rattlestake's Quick Jab [C14]. The jab costs 1, so a 1 AP drain from a bar of 2 does not blank it even under the speed test. The false "you go first" matters for a 2 AP PRIOR move. Blink Lunge is that move, and it is in no pool. The wild blank error is narrow. The ordering error is not.

### 0 AP, Meme, the bench

Humpacked at 0 AP, Keyper defending, using the decided Spark numbers as a score and not as a row. Spark's estimate is 27.51. Aggressive's damage-per-AP is 0, and the chemistry term, which divides by `max(1, cost)`, adds 17.00 because the matchup is an advantage [C74]. Utility's damage term is 0. Trickle Charge, scored as a self Gain AP, is 24.55. Utility clicks Trickle. Aggressive clicks Spark only because of that chemistry leftover, not because it priced 27.51. On a neutral foe the chemistry leftover is 0 and Spark loses to the 0.1 non-damage floor, and to a swap at 0.05 if Spark is the only damaging button. Swap at 0.05 never beats a legal chip [C02]. The bench ticks recharge [C23] and the score never asks whether the benched body is ready.

Wildcard Swap, type Meme, into the same Gas-advantage foe: chemistry 0.0, score 131.8. A typeless copy of Gas Bump on that Gas body takes the same chemistry Gas Bump takes, 11.75. The AI does not invent a Meme reaction [C31] [C33].

## (f) Proposal catalogue

No proposal adds a move to a learn pool, edits an AP column, or equips a held item. The lookahead is a baseline, not a ship.

| Id | Change | D-02 |
| --- | --- | --- |
| P1 | Aggressive divides by the AP charged this turn, the same divisor the chemistry term already uses. Printed cost stays on the card. | Gated by-turn-2 matches the ceiling: 1v1 mid 90, 1v1 late 52, 2v2 mid 232, 2v2 late 202. Against the live score that is 88 to 90 and 50 to 52. The mean stays within +0.03 of greedy. It shortens the bad click back onto the ceiling and does not go past it. 2v2 early stays 238, which is a report cell. |
| P2 | The damage term and the +50 use the action's target. When two foes take the same hit, the one who is not the Automated Pressure holder wins the tie. | Not on the package-N clock, because that clock already strikes the lowest-HP foe. An equal-HP retarget deals the same hit, so that case is length-neutral. Taking the 20 HP KO instead of the healthy body can shorten a 2v2. That shorten is the KO the score was dropping. It needs a target-faithful clock before anyone calls it gated. |
| P3 | If the user is slower, the PRIOR move's clock hit KOs, and the foe's hit KOs the user, add enough to take the PRIOR move. No Pass. | The override matches the live score on every gated cell, counts and means. Neutral on this clock. The 8 constructed Rattlestake boards are the fights it is for. |
| P4 | A damaging move with printed cost 0 scores the hit, once, not per AP and not only through the chemistry leftover. Utility's `effectiveCost > 0` branch does the same. The decided 0-AP gate and the decided Taxed exemption stay in eligibility, which this round does not edit. | No such move is in a wild pool [C89] [C45]. The 272-pair clock does not change. The candy probe is the evidence, and it is not equipped. |
| P5 | Self Gain AP scores the next turn after regen. The boss lookahead that is already in `BossMoveLookaheadValue` stays for a boss-only hit. Transfer AP scores the ally's unlock only when the giver acts first. | Cofi is outside the 17. Bean Sip at 2 AP stops beating a 5.47 beam by pretending the gained point is spent this turn. The wild gate does not move. At 4 AP the lookahead is already 34.57 against 3.47, which is the grind ramp and is left alone. |
| P6 | `ArmUtilityWindow` joins the payload score. Leak scores the 2 AP it removes, after the recharge, and loses to a chip whose hit is larger. An empty utility and Crystal Focus do not get +30. AP Reserve scores above a swap while it is storing AP. | Wild Aggressive already scores Leak at 0.1 and never casts it (Keyper's fight line is Cipher Shot, 534). The wild gate does not move. The board that changes is Utility Keyper into Blockwyrm, 38 against 35.0. Fixing that adds the chip's damage, so that one pair can get shorter. It is not a wild-pool cell, and it is the direction D-30 already decided. |
| Not shipped | A two-turn lookahead that may Pass. | Fails D-02. 2v2 early 244, mid 238, late 206, against 240, 232, 202. 1v1 goes the other way (100, 88, 48). The Pass is what D-29 kept off the wild CPU. |

P1 is the only proposal that moves the published gate, and it moves it onto the ceiling from underneath. P3 is neutral on that gate. P2 can shorten 2v2 and is not measured here. P4 and P5 do not touch the 17. P6 does not touch Aggressive.

## (g) Paste-ready handoff (PROPOSAL)

The implementer does not commit and does not push. C# files in this tree are CRLF. Do not renormalize a file to LF. Do not edit `Docs/GameTheory/`. Do not add a move to a learn pool. Do not give Aggressive a Pass. Do not equip a held item. Do not retune Lean Hit, Gas War, Deep Dig, Cipher Burst, or Pickaxe Flurry.

**1. One divisor.** In `AIHelpers.DamagePerAP`, divide by `GetEffectiveApCost` for the actor and the move. A printed cost of 0 still returns the hit when `basePower > 0`, not 0. Keep the defense divisor and `ResolveDamageStats`. Callers: `AggressiveAI.GenerateActions` and `DefensiveAI.FindBestAttack` (pass the foe). `AIChemistryContext.ScoreTarget` already divides by the effective cost [C74].

Acceptance: Humpacked above 70% HP scores Zipped Strikes above Lean Hit. Lean Hit still wins when the discount is off. A 0 AP power-32 hit scores above a 0-cost Gain AP of 1 on a neutral foe, and below a legal 2 AP chip.

**2. The foe on the action.** In `AggressiveAI`, the estimate, the per-AP term, and the +50 use the chainling named by `targetSlotIndex` when the action has one. Do not add the +50 when the action does not name that foe. On a tie, keep strict `>`. If one of the tied foes is holding Automated Pressure and the hits match, keep the other foe.

Acceptance: slot 1 at 20 HP and slot 0 at full HP, same species, the click is slot 1. Both foes full and equal, the holder of Automated Pressure is not the click.

**3. The jab that has to land first.** After the per-AP score, if the user's speed is strictly under the foe's, the foe's best affordable hit is at least the user's HP, and a legal PRIOR damaging move's clock hit is at least the foe's HP, that PRIOR move wins. Do not read this as a Pass.

Acceptance: the eight Rattlestake boards click Quick Jab. `AggressiveAi_StillNeverBanks` still passes. A gated package-N cell does not gain a by-turn-2 KO.

**4. The rest of D-30.** In `HasApPayload` and `TryScoreApPayload`, an `ArmUtilityWindow` that removes AP is scored as that removal, and a move with `rechargeTurns > 0` is not scored as if it will be legal again next turn. Delete the flat +30 for a move whose utility list is empty. Crystal Focus scores the heal at the target's missing HP, and only when a 0-AP start flag says it is legal. `BankAPUntilNextTurn` scores above 1 while the stored AP changes a later hit, so it beats a swap and loses to a chip. Self `GainAP` uses the post-regen bar, not `actorApAfter + gained` as a same-turn spend. `TransferAP` adds the unlock only when the giver's speed is strictly above the ally's, or the ally has not yet acted.

Acceptance: Keyper into Blockwyrm clicks Cipher Shot, not Memory Leak. Bean Sip at 2 AP does not beat Bean Beam. Bean Sip at 4 AP can still win on the grind lookahead. AP Reserve does not lose to a swap when it is the only move.

**5. What not to do.** Do not add Pass to `AggressiveAI`. Do not turn `EncounterDifficulty` into a new class. Do not put WP8 moves in learn pools. Partner borrow stays off the CPU while D-16 is held.

## (h) Questions only Cronus can answer

| # | Question | Default |
| --- | --- | --- |
| 1 | Should Aggressive divide by the AP it will actually pay, so Humpacked clicks Zipped Strikes while the discount is on? | Yes. Lean Hit stays 1 AP and power 25. The CPU change lands on the ceiling (90 and 52) and does not go over. |
| 2 | Does D-29 stay, given a Pass-capable lookahead raises 2v2 mid from 232 to 238? | Yes. The wild CPU does not Pass. The two 1v1 finishes it gives up are the printed divisor, not a missing bank. |
| 3 | Is a 0 AP hit scored as the hit, with the decided gate and the Taxed exemption, before those cards exist as rows? | Yes, in the same change as the gate. Until the rows exist the wild clock cannot see it. Without the score, Spark loses to Trickle Charge on the day the rows land. |
| 4 | Should self Gain AP be worth the next turn only, leaving the boss lookahead in place? | Yes. Sip at 2 AP stops beating a beam it could have used. Sip at 4 AP can still be the grind setup. |
| 5 | On an equal hit, should the CPU avoid the Automated Pressure holder? | Yes. The hits match, so the race does not get shorter. Taking the low-HP slot when the scores were tied can shorten a 2v2, and that was not measured on this clock. |
| 6 | Is Utility's Leak-into-Blockwyrm (38 against 35) in scope while Leak's only wild holder is Keyper? | Yes. It is the same function, and Keyper is the holder. Aggressive already chips, so the wild gate does not depend on it. |

Re-run: `CB_SNAP=/tmp/cb_snapshot python3 ai_decision_quality_v5_check.py` then `CB_SNAP=/tmp/cb_snapshot python3 ai_decision_quality_v5_sim.py`. The check prints PASS/FAIL per claim. The sim reprints the ceiling and the five policies.
