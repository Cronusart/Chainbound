# AI decision quality v3

Snapshot: `chainbound_combat_snapshot_slim_20261031_1813` (local tree, 2026-10-31 ~6:13 PM CDT). Every code claim is re-checked by `ai_decision_quality_v3_check.py`. Every fight number is written by `ai_decision_quality_v3_sim.py`. The repo checkout was not used. `Docs/GameTheory/` was not read.

This is a docs-only balance round. Nothing here is implemented. Items that are not already decided are marked **PROPOSAL**.

The three chemistry decisions from 2026-10-31 are already in this tree. `ChemistryOutputMode` is gone. `TryGetWallBreaker` and `ForkedAnchor` are gone. An advantage hit applies `SignatureChemistryRules.TryGetSignature`, and a Backlash cell returns `Retired` and applies nothing. `CombatBattleController` sets `AIChemistryContext` whenever the resolver has chemistry. Prime and Surge stay off (`enableChainMarks = false`). The "projected Signature-only" lens is the live engine. The legacy column in the tables is a reconstruction of the matrix asset's old cell outputs. The engine cannot select it.

## (a) Headline

The wild and ranked brain is still Aggressive, and it is a competent chip player. At mid progression it wins 51.5% of 1v1 pairs and 58.5% of 2v2 pairs against a greedy baseline that uses real expected damage, a one-turn bank, and a KO bonus. First KO is turn 3 in 1v1 and turn 2 in 2v2. That is the same pace as two greedy players against each other. The click is still wrong on 19.5% of 1v1 decisions and 35.8% of 2v2 decisions. Most of those mistakes do not decide the race, because a legal 2 AP hit is usually the right race.

The brain that throws fights is Utility, and Utility is the boss. Cofi is personality 3, difficulty Boss. Utility wins 28.7% of mid 1v1 pairs and 32.7% of mid 2v2 pairs. 64.0% of its 1v1 decisions are strictly worse than the baseline on the baseline's own score. It leads with the move's category. Transaction Tax, Hype Burst, AP Reserve, Crystal Extraction, and Immovable Stance become the whole line. The opcodes under those names are not what the score reads.

Signature-only chemistry does not break this. Replaying the same Aggressive brain on the reconstructed old chart moves the mid 1v1 win rate from 51.5% to 51.1%. The risk that already landed is narrower. The only chemistry left is a small add on a damaging move, `(multiplier − 1) × damage-per-AP × 2`, plus 4 or 6 if the reaction would apply. The personality that should play Taxed, Drained, Focus, and Exposed never reads those payloads. A second Tax on a damaging move is correctly worth nothing. The same Tax from `risk_marker` still scores 29 on a board where both foes are already Taxed, and the chip next to it scores 3.4.

The tapered HP raise, bosses excluded, adds about one turn and does not make the chooser worse. Mid 1v1 first KO moves from 3 to 4. The dominated share moves from 19.5% to 18.9%. Do not treat a smarter click on 3 AP moves as free damage. When Hammer Sync is already affordable, Aggressive does click it. Forcing that click earlier is the burst this round is not asking for. Against Kitsauto, a Validape who banks for the hammer still dies, and the fox is left at 54 HP.

## How the numbers were made

`ai_decision_quality_v3_sim.py` loads the snapshot through the signature-live parsers, then reimplements Dumb, Aggressive, Defensive, and Utility with the chemistry preview on. Side 1 is the baseline. Damage is `floor((power × Atk/Def × 0.925 + 1) × chemistry × riders)`, then mitigation, then the 10% floor, then the move's accuracy as expected value. Crits are off. STAB is off. Typeless moves inherit the attacker's type. One action per turn. Cap 10 turns.

The formula check, before any fight, is power 46 into attack 58 / defense 52: bare 48, advantage 58, advantage plus Exposed 66, Shattered defense 34, that hit 88. That matches `DamageCalculator` at the mean roll.

Mid is Cycle 2, IV 0, no picks. Late is Cycle 5, +5 IV on every stat, picks 2 Max HP, 2 on the higher attack, 1 on that defense. The taper is `36 − 8 × (HP − 102) / (168 − 102)` percent on base HP. Ghost and Cofi are outside the 17-species grid. Pools are 5 moves on 13 species and 6 on 4. Mid has 6 move slots and late has 9, so the whole pool is equipped. Cofi is scored on the encounter kit `bean_sip`, `civet_beam`, `grind_tax`.

The baseline is not the shipped AI and not a full search. It values expected HP, a KO, a wall that matches the foe's contact, a denial that actually blanks a move, and a pass when a move it can afford next turn deals at least 1.5× the chip it could press now and it will not die first. In 2v2 its second slot sees the first slot's committed damage. The shipped personalities do not.

## (b) V2 findings

V2 is `AI_DECISION_QUALITY_V2_ANALYSIS.md` (24 Oct 2026). Status is against this snapshot.

| V2 finding | Status | What this snapshot does |
|---|---|---|
| Damage moves leave the target at −1, so every hit goes to slot 0 | **Partly fixed** | With the preview on, a damaging move emits one action per living foe, and Aggressive keeps that action. A plain spread stays one untargeted action and hits everyone. Non-damage, non-block moves are still untargeted. On 17 full-HP boards (resist in front, advantage behind) Aggressive's target is the back on 16 and a spread on 1. Slot 0 is chosen 0 times. [C-TARGET] |
| Nothing can Pass to bank a heavy | **Still open, and the heavy is usually the wrong click** | Defensive and Utility still Pass only for a block above 50% that costs more than 2. Aggressive still has no Pass. On an 8-turn quiet line, 10 of 17 species never cast a damaging move of 3 AP or more. At 6 AP, with the heavy already legal, Aggressive does cast Hammer, Cinder, Cryo Ray, Bulwark, and Fork Split. The baseline's bank-miss rate on the mid 1v1 grid is 0. A Validape who saves for Hammer still loses to Kitsauto. [C-BANK] [C-AGG-NO-PASS] |
| `EstimateDamage` ignores defense, the +1, chemistry, walls, and the attack-stat override | **Still open** | The formula is unchanged. Chemistry is a separate add, not part of the estimate. Bulwark Blow strikes with Melee Defense 88 and is scored from Melee Attack 60: estimate 27.0, oracle 59.4 into mid Validape, ratio 0.455. [C-ESTIMATE] |
| `DamagePerAP` returns 0 at cost 0 | **Still open** | The source still returns 0. [C-DPA-ZERO] |
| Steal, Drain, Gain, and armed windows are unscored | **Still open for the payload. The Kitsauto skim line is obsolete** | Utility does not name `StealAP`, `DrainAP`, `GainAP`, or `BlockWindow`. It reads `NextMoveAPSurcharge` only as extra cost on itself. `packet_skim` is in no learn pool. Utility Deghoul still clicks Transaction Tax for all 8 quiet turns. [C-UTILITY-OPCODE] [C-NO-SKIM-POOL] |
| No Speed, priority, or recharge in the score | **Still open** | Tempo misses are 2.2% of Aggressive mid 1v1 decisions. The chooser still does not read Speed. |
| No chemistry, and typeless inherits the attacker's type | **Chemistry add landed. The estimate is still blind** | The preview is on in live battles. Advantage versus resist does move the target, because both targets share the same damage-per-AP and the add is the only difference. It rarely moves the move: chemistry-outranked is 0.5% of Aggressive mid 1v1 decisions. Typeless still beats a typed move of equal oracle damage on 3.4% of those decisions, by list order. [C-AI-SET] [C-CHEM-SCORE] |
| No read of the foe's wall or of Armor | **Still open** | The estimate still ignores both. Aggressive scores every non-damage move at 0.1, so the wall-wrong counter on the grid is 0 because the wall is almost never the click. Cinislug's quiet line is Pulse Shot. Ember Wall does not appear. |
| Cipher lock and the +6 cap are unread | **Still open** | Status-repeat is 8.0% of Aggressive mid 1v1 decisions and 6.3% of Utility's. Utility does hit a full stage on 1.0% of its mid 1v1 decisions. Bean Sip still scores 39 at 6 AP. |
| One personality, difficulty unread, `cpuAI` unused, Defensive unused | **Still open** | Authoritative battles and the snapshot default are Aggressive. Cofi is Utility and Boss. The intro is Aggressive. The manual provider is Random. No checked-in encounter uses Defensive. No AI file reads `EncounterDifficulty`. The serialized `cpuAI` field is not what `CreateAI` reads. [C-AUTH] [C-DEFAULT] [C-COFI] [C-NO-DEF-ASSET] [C-DIFF] [C-CPUAI] |
| Boss +60 does not change the quiet loop | **Changed** | The encounter line is Sip, Beam, Sip, Grind Tax, and the same four again. At 6 AP, Grind Tax scores 69.4 and Sip scores 39. The +60 is why the boss move wins when both are legal. [C-BOSS-60] |
| Fox Feint wins a 39-tie with Packet Skim | **Obsolete** | Packet Skim is not in Kitsauto's pool. Utility Kitsauto opens Feint, then Refined Striker for the other 7 quiet turns. |
| Both low-HP actives swap to the same bench index | **Code remains. This grid did not re-count it** | Defensive still takes the first legal swap below 20% HP. The fight grid has no bench, and the swap rate is 0. [C-SWAP-FIRST] |
| `CombatStateEvaluator.Evaluate` is unused | **Still open** | [C-EVAL] |
| Bean Sip grants 1 AP, and recharge ticks on the bench | **Still true, and still unread** | The chooser does not read the bench clock. [C-BENCH] |
| The boss tell reads AP before the spend | **Still fixed** | `EmitBossPayoffTell` is the first call in `ResolveAction`. [C-TELL] |
| Block moves can name an ally | **Still fixed** | Block actions still carry the ally slot. |
| Random draws the combat RNG | **Still true** | `RandomAI` still takes `CombatRng`. |
| Glitched Mind draws the legal list | **Still true, and the list is now per target** | `BuildRandomLegalMisAct` still calls `GetLegalActions`. With the preview on, that list has one entry per foe for a single-target move, so the status's odds are not the October odds. [C-GLITCH] |

What got worse, or only shows up because the kit and the chemistry changed:

- Signature is the only chart, so a miss on Taxed, Drained, Focus, or Exposed is a miss on every advantage of that type. There is no second chart saving the fight.
- Focus makes a spread pick a primary. The score for that action is one foe. The move still hits both, with +15% on the primary. The summed score the AI used a moment earlier is gone. [C-FOCUS] [C-FOCUS-15]
- Bulwark's gap got easier to see because the move is the click at 6 AP, and the estimate is still the attack stat. 27 against an oracle of 59.4.
- Hammer Sync is 3 AP, not the 4 AP in the October writeup. The chip lock is the same shape at the new cost. [C-HAMMER]

## (c) Decision audit

272 ordered pairs per cell. Side 0 is the personality. Side 1 is the baseline. Win rate is side 0. "Dominated" means the baseline's action was better than the click by more than 2 HP and more than 8% of its value. "Overspend" means the click leaves next turn unable to afford any move, and some other legal action would not have. That rate is 0 in every cell below. The chip lock is a different fact, measured on the quiet lines.

### Aggressive, the brain wild and ranked fights actually run

| Band | Format | Chemistry | HP | Win rate | First KO | By turn 2 | Dominated | Lethal ignored | Status reapplied | Tempo miss |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| Mid | 1v1 | Live | Base | 51.5% | 3 | 37.5% | 19.5% | 1.3% | 8.0% | 2.2% |
| Mid | 1v1 | Live | Taper | 52.6% | 4 | 21.3% | 18.9% | 0.4% | 7.7% | 1.9% |
| Mid | 1v1 | Legacy, reconstructed | Base | 51.1% | 3 | 36.4% | 19.9% | 1.2% | 7.5% | 2.4% |
| Mid | 2v2 | Live | Base | 58.5% | 2 | 68.8% | 35.8% | 0.1% | 7.7% | 1.8% |
| Mid | 2v2 | Live | Taper | 61.0% | 2 | | 34.0% | | | |
| Late | 1v1 | Live | Base | 52.2% | 4 | | 18.5% | | | |
| Late | 1v1 | Live | Taper | 51.5% | 4 | | 18.1% | | | |
| Late | 2v2 | Live | Base | 58.1% | 2 | | 35.9% | | | |
| Late | 2v2 | Live | Taper | 57.7% | 3 | 31.3% | 34.1% | | | end median 5, stall 14.7% |

Two greedy players, mid 1v1, live chemistry, base HP: first KO turn 3, 37.5% by turn 2, 1.5% still going at turn 8. Aggressive against the baseline has the same first-KO median and the same 37.5% by turn 2. The personality is not what makes mid fights short.

The 2v2 win rate above 50% is the baseline spending turns on banks and setup while two attackers are swinging. It is not evidence that Aggressive's click is the better click. 35.8% of those 2v2 decisions lose to the baseline's own score. The extra gap versus 1v1 is the target and the second body.

Denial missed, on the same Aggressive mid 1v1 cell: 1.6%. Chemistry-outranked (an affordable move has both a better multiplier and at least 15% more oracle damage): 0.5%. Typeless chosen over a typed move that deals at least as much: 3.4%. Bank missed: 0. True banks, where the click and the baseline agree to Pass: 0.8%.

### Utility, the boss

| Band | Format | Chemistry | HP | Win rate | First KO | Dominated |
|---|---|---|---|---:|---:|---:|
| Mid | 1v1 | Live | Base | 28.7% | 3 | 64.0% |
| Mid | 2v2 | Live | Base | 32.7% | 3 | 71.4% |
| Mid | 1v1 | Legacy, reconstructed | Base | 30.5% | 3 | 61.6% |
| Late | 1v1 | Live | Taper | 30.5% | 5 | 54.4% |

The taper makes the boss fight longer. It does not make Utility play. Late 1v1 with the taper still stalls 19.1% of pairs to turn 8 or later, and the dominated share is 54.4%.

Quiet lines, mid, foe never swings, 8 turns. This is the click with no KO bonus:

| Species | Aggressive | Utility | Defensive |
|---|---|---|---|
| Validape | Snap Strike, all 8. Hammer absent | Snap Strike | Snap Strike |
| Cinislug | Pulse Shot, all 8. Cinder and Ember absent | Hype Burst, all 8 | Pulse Shot |
| Kitsauto | Refined Striker, all 8 | Feint, then Refined Striker | Refined Striker |
| Deghoul | Gas Bump | Transaction Tax, all 8 | Slipstream, all 8 |
| Keyper | Cipher Shot | Cipher Shot, all 8 | Key Rotation, all 8 |
| Blockwyrm | Stone Barrage. Bulwark absent | Pass, then Immovable Stance | Pass, then Bulwark, and Pass again. Blockade never |
| Gilarime | Frost Shot. Cryo absent | Chilling Retort and Cryo Ray, alternating | Frost Shot |
| Rattlestake | Pulse Shot | AP Reserve, all 8 | Pulse Shot |
| Kodiax | Solid Strike | Crystal Extraction, all 8 | Solid Strike |
| Minefolk | Deep Reap | Exploit Window, all 8 | Deep Reap |
| Balloom | Gas Bump | Slipstream, all 8 | Slipstream |
| Forkrook | Fork Spray. Fork Split absent | Fork Spray | Fork Spray |

At 6 AP the Aggressive click changes for the bodies whose heavy is now legal: Validape Hammer Sync, Cinislug Cinder Burst, Gilarime Cryo Ray, Blockwyrm Bulwark Blow, Forkrook Fork Split. The quiet line never reaches 6 AP, because the 2 AP move spends the regen. Gilarime's Utility line is the exception that shows the mechanism. Chilling Retort costs 1, so the bar is allowed to reach Cryo Ray at 3, and the two alternate. A 1 AP status move accidentally does the banking a 2 AP chip forbids.

Cofi, encounter kit, Utility, 8 quiet turns: Sip, Beam, Sip, Grind Tax, and the same four again. Aggressive Cofi beams all 8. At 6 AP, Utility scores Grind Tax 69.4, Sip 39.0, Bean Beam 9.0. The boss bonus is the whole reason the 6 AP move wins that tie. Sip's score does not know that the sip is AP-neutral or that Speed is already capped.

### The lenses the brief asked for

**Lethal.** Aggressive ignores a real KO on 1.3% of mid 1v1 decisions (11 of 825). The estimate is usually too low to see a KO the oracle sees, and the fights are over before that band is common. The miss is real on Bulwark and on soft targets. It is not the reason most pairs end.

**Overspend.** 0% on every reported cell. After a 2 AP chip and +2 regen, a 2 AP chip is legal again. The AI can always act. It cannot reach a 3 AP move while the chip exists. 10 species, 14 heavy moves, 0 of them cast on the quiet lines.

**Status into an existing status, or a full stage.** 8.0% of Aggressive mid 1v1 decisions reapply a status the target already has. That is mostly a damaging move that is also the best chip, Cipher Shot being the quiet-line case, so zeroing the rider would not change the click. Utility reapplied on 6.3% and buffed into a full stage on 0.95%. The score still pays the rider in full. `risk_marker` on two already-Taxed foes scores 29. The Fork Spray beside it scores 3.4. The oracle has them at 4.0 and 24.7. `risk_marker` is not in a pool. This is a scoring probe, not a pull. [C-RISK] [C-CHEM-TAX]

**Type advantage and Backlash.** Same-move targeting follows the arrow. On 17 full-HP boards, slot 0 was the resist and slot 1 the advantage. Aggressive hit slot 1 sixteen times and spread once. The baseline wanted the front, the resist, on 7 of those 17, because that body's defense made the hit bigger and the estimate cannot see defense. Backlash is scored correctly as damage with no reaction: the preview returns before `WouldApply`. The 1.2 is still only the small add, on top of an estimate that ignores defense.

**Tempo.** A 4 AP story is the wrong cost now. Hammer is 3 AP, power 80. Snap Strike is 2 AP. On a quiet line Hammer never becomes legal. In a real mid 1v1, Kitsauto (Bot, faster) against that Validape: the AI ape clicks Snap Strike twice, Passes twice, and Hammers once, and dies on turn 5. The Passes are not a plan. Bot into Node applies Drained, regen drops from +2 to +1, and the 2 AP chip no longer fits. A baseline Validape that Passes on purpose still dies, on turn 4, and Kitsauto is left at 54. The heavy on turn 2 is not the better line. The design rule holds, and the AI never makes the choice. Its Pass is the regen cut it did not read. [C-DRAIN-CUT]

**Swaps, bench recharge, walls, denial.** The grid has no bench, so the double-swap was not re-counted. The code still swaps to the first bench index and still does not read the recharge clock. Walls: Ember is 50% and 2 AP, so the bank gate skips it. Blockade is 60% and 3 AP, so the gate Passes, and the next click is Immovable Stance or Bulwark Blow. Blockade is never cast. Denial: the Bot species the AI equips does not have Packet Skim. Deghoul's Utility line is Tax every turn, which is the category bonus, not the `StealAP` opcode. Aggressive Deghoul is Gas Bump and never taxes. Bot's live denial is the Drained that lands on an advantage hit, and the score for that is +6 on the damaging move if the preview says it would apply.

**`risk_marker` and chemistry.** Covered above. Focus, as a separate chemistry miss: with Splinter up, every Forkrook spread is scored as one foe. `fork_split` into the neutral foe scores 0 on that foe and −3.7 on the other, and the click is the neutral foe. The move still hits both. The +15% is not in the score.

**Taper as a sensitivity column.** It does the job the HP note describes. One extra turn at mid 1v1, first KO 3 to 4, by-turn-2 37.5% to 21.3%. Dominated stays in the same band. Late 2v2 with the taper is the first cell whose first KO is turn 3 and whose end median is 5, with 14.7% still going at turn 8. Longer fights do not reveal a new planning collapse in Aggressive. They give Utility more turns to click the same status.

## (d) AI tiers

There is still no tier. `EncounterDifficulty` exists (Standard, Elite, Boss) and changes rewards and flee rules. No AI reads it. Personality is the encounter field. One instance drives both CPU actives. The serialized `cpuAI` field is not that field.

What players actually meet:

| Source | Personality | Difficulty used for AI? |
|---|---|---|
| Snapshot default, and authoritative battles | Aggressive | No |
| Intro encounter | Aggressive | No |
| Cofi encounter | Utility | Boss is stored. The AI ignores it, except the +60 on a boss-only move |
| Manual provider | Random | No |
| Defensive | Unused on every checked-in encounter | |

**PROPOSAL.** One scorer, four switches, no sixth class. Personality only multiplies a term the tier already turned on.

| Tier | Who | What is on |
|---|---|---|
| Rookie | A tutorial or a scripted loss | Dumb. First legal damaging move. List order. |
| Standard | Wild, and the default ranked CPU | Today's Aggressive, after the estimate fix and the typed tie-break. No bank. The chip stays the click unless the heavy is already affordable and wins on the real hit. |
| Elite | Optional. Not assigned until Standard is measured | Standard, plus the foe's wall, the attack-stat override, and "this status is already there." Still no search. |
| Boss | Cofi, and any later boss | Utility after the payload fix, plus the existing +60. The quiet line has to be allowed to change. Grind Tax should win when it is the best hit, and lose to Sip when Sip is only spending a point it gets back and the stage is capped. |

Do not give Standard the one-turn bank. The baseline's own bank does not win the Validape mirror, and turning it on for every wild body is how 3 AP moves become every-turn clicks. That is burst. Elite and Boss can Pass for one turn when the saved move's expected damage, with the foe's speed included, beats the chip by the 1.5× line and the body will live to spend it.

## (e) Proposals

Ranked by what the sim actually moved. None of these add a move to a learn pool. None of these turn Prime or Surge on.

**1. PROPOSAL — score the payload in `UtilityStatusAI.ScoreAction`.** This is the boss, and it is 64% dominated.

- A status the target already has adds 0, unless it is Rugged stepping a tier.
- A stage already at +6 or −6 adds 0. Sip's Speed adds 0 at the cap.
- `StealAP`, `DrainAP`, and a foe `NextMoveAPSurcharge` score the hit they blank, or 0 if the foe's bar is already empty and the floor removes nothing. Tax stops being an automatic 29.
- `GainAP`, `BankAPUntilNextTurn`, and Crystal Extraction's heal score only the move they unlock or the HP they return. AP Reserve and Fuel Surge stop winning on the category.
- Hype Burst and Strip-then-stage score 0 on a foe with no buffs.
- Fox Feint scores the incoming hit it will actually dodge. It does not win a tie against a swing when nothing is coming.
- On a tie, a typed damaging move beats an empty utility.
- Kindling's chip is added once, on the move that would apply it.

Expected effect, from the quiet lines and the probe: Utility Deghoul stops taxing a foe it should be hitting, Utility Cinislug stops clicking Hype on a clean board, Utility Blockwyrm's Pass is allowed to become Blockade, and `risk_marker` at 29 loses to Fork Spray at an oracle of 24.7 once both foes are Taxed. Cofi's Sip score falls once Speed is capped, so Grind Tax does not need the +60 to be the only reason the boss move exists.

**2. PROPOSAL — replace `AIHelpers.EstimateDamage` with a side-effect-free hit, and use it in Aggressive and in Defensive's lethal test.** Keep `AIChemistryContext` as the reaction read. Do not call `ChemistryResolver.Resolve` or `CalculateDamageDetailed`.

The hit includes attack and defense, the +1, the 0.925 roll, average hits, accuracy, the 1.2 / 0.8 / 1.0 multiplier, the attack-stat override, Exposed's 1.15 if it is already on the foe, the foe's current wall, and a cap at current HP. Bulwark must use Melee Defense. The chemistry add stays, so two targets of the same move still separate. A typed move wins a tie against a typeless move.

Expected effect: the Bulwark ratio stops being 0.455. On the 7 full-HP boards where the baseline wanted the resist in front, the click can follow the bigger hit instead of the arrow alone. Lethal ignores, already only 1.3%, get a number that can see them. This does not, by itself, make Hammer the quiet-line click. Damage-per-AP of Hammer at 3 is already enough to win once 3 AP is in hand.

**3. PROPOSAL — the block bank has to be allowed to spend itself.** Local to `ShouldBankForGreaterBlock` and the turn after it.

If the Pass was for Blockade, the turn Blockade is affordable it has to beat Immovable Stance and Bulwark Blow. Otherwise Utility's quiet line stays Pass then Stance, and Defensive's stays Pass then Bulwark. Ember at 50% is not a greater block under the current `<= 0.5` test. **PROPOSAL:** treat mitigation of 0.5 or more as worth the Pass, or leave Ember off the bank and accept that Aggressive Cinislug will not wall. Do not lengthen Ember's recharge. It is already 2.

**4. PROPOSAL — turn those switches on with `EncounterDifficulty` in both `CreateAI` copies** (`CombatBattleController` and `Combat2TestHarness`). No new class. The table in (d) is the spec. The `cpuAI` inspector field stays unused until someone deletes it on purpose. Deleting it is not required for the tier.

**5. PROPOSAL — one team pass, not a search.** After both slots have chosen, if slot A's single-target hit KOs slot 0, slot B rescores without that foe. If both slots swap to the same bench index, slot B picks again. This is the 2v2 dominated gap (35.8% versus 19.5%), and it is the lower priority because chip-spam still won the pairs. Do it after the estimate is real, or the rescore uses the same blind number.

### What the Signature handoff must still change in AI

The chemistry handoff's AI edits are already in this snapshot. Do not redo them, and do not put the mode gate back.

- `AIChemistryContext.Set` already runs whenever chemistry exists. `IsSignatureChemistry` is already gone. The +2 for a forked-anchor or a wall-breaker is already gone.
- `UtilityStatusAI` was explicitly left alone by that handoff. That deferral is now the live bug. Proposal 1 is the missing AI phase. Without it, deleting Legacy does not change the boss's line, which is what the 30.5% versus 28.7% legacy-versus-live Utility result says.
- Focus: score the sum of both foes, then keep the primary the preview picked. A one-target move must not consume Splinter and must not gain 15%. That is already the resolver. The score should match it.
- Exposed: the applying hit includes the 1.15 in the resolver. The estimate should include it when the mark is already up, and the reaction value should not pretend the mark is a second hit.
- Drained: the regen cut is real (`StatusClock.IsTurnStartRegenCut`). The score does not read it. The Validape Passes in the Kitsauto fight are that cut, suffered, not chosen. Proposal 1 values it. Proposal 2's hit does not need to, as long as the AP model knows next turn is +1.
- Backlash: leave the preview as it is. Advantage damage, no status. Do not add a status bonus on Burned into Bot or Bot into Mined.
- Prime and Surge stay off. `ScoreTarget` does not read `wouldSurge`. Leave that. Turning the flag on later without a score for the detonation is a separate decision.
- Glitched Mind draws the per-target list. Any further change to `GetLegalActions` changes that status's odds. Call that out in the test, and do not build a second list unless the test says so.

## (f) Appendix — implementation handoff

Copy from here. The implementer does not commit and does not push. Line endings on every C# file are CRLF. Do not renormalize a file to LF.

Do not read or edit `Docs/GameTheory/`. Do not edit `AgentScripts/`. Do not edit `Supabase/supabase/.temp/`. Do not add a move to a learn pool. Do not change species HP. Do not turn `enableChainMarks` on. Do not reintroduce `ChemistryOutputMode`.

### Phase 1 — Utility payloads

File: `Assets/Scripts/Combat/Runtime/AI/UtilityStatusAI.cs`, method `ScoreAction`.

- If the targeted foe already has the move's status, add 0 for that status. Rugged may still add its step.
- If the stage is already at the cap in the direction the move pushes, add 0.
- Read `StealAP`, `DrainAP`, `GainAP`, `NextMoveAPSurcharge` on a foe, `BankAPUntilNextTurn`, `HealSelfPerTargetDebuff`, `StripBuffsThenStage`, and `BlockWindow` from `utilityEffects`. A denial scores the threat it removes, or 0 at an empty bar. A self bank scores the move it unlocks, or 0.
- On a tie, prefer a typed damaging move over an empty utility.
- Kindling adds its chip on one damaging move, not on a move that would not spread it.

Acceptance:

- `RiskMarker_LosesToForkSpray_WhenAlreadyTaxed`: both foes have `nextMoveApSurcharge >= 1`. Utility's score for `risk_marker` is below its score for `fork_spray`.
- `Tax_ScoresZero_WhenFoeApIsZero`: `transaction_tax` scores below a legal damaging move when the foe's AP is 0.
- `Sip_ScoresBelowTax_WhenSpeedIsCapped_AndHpIsFull`: Bean Sip's stage term is 0 at Speed +6. The test uses the encounter kit and does not depend on a hand-picked total beyond the ordering.
- `Feint_DoesNotBeatASwing_WithNoIncomingHit`: on a quiet board, `fox_feint` loses to `refined_striker` after it has already been used, and it loses on the first turn as well if the test board has no incoming damage. The current quiet line opens Feint. This test is the change.

### Phase 2 — the hit estimate

File: `Assets/Scripts/Combat/Runtime/AI/AIHelpers.cs`, method `EstimateDamage`. Callers: `AggressiveAI.GenerateActions`, `DefensiveAI.FindLethalBlow`, `DefensiveAI.FindBestAttack`.

- Include defense, the +1, the mean roll 0.925, chemistry's damage multiplier from `AIChemistryContext` (do not apply the reaction), the attack-stat override, and a cap at the target's current HP.
- Do not call `ChemistryResolver.Resolve` or `DamageCalculator.CalculateDamageDetailed`.
- `DamagePerAP` of a 0 AP move stays 0. Do not invent a cost.
- Tie-break: a typed move beats a typeless move.

Acceptance:

- `Bulwark_UsesDefense`: against the mid Validape body this round used (Melee Defense 62, Blockwyrm Melee Defense 88, Melee Attack 60), the new estimate is closer to 59 than to 27. The old estimate is 27.0.
- `Lethal_UsesTheTargetOnTheAction`: a KO the estimate sees on slot 1 produces an action whose target slot is 1.
- `Typed_WinsATie`: two damaging moves with equal estimates, one typed and one typeless. The typed move is chosen.

### Phase 3 — the block spends itself

File: `Assets/Scripts/Combat/Runtime/AI/AIHelpers.cs`, `ShouldBankForGreaterBlock`. Files: `DefensiveAI.cs`, `UtilityStatusAI.cs`.

- The turn the banked block is affordable, that block's action beats Immovable Stance and Bulwark Blow.
- **PROPOSAL inside the proposal:** the gate is mitigation of 0.5 or more, so Ember Wall qualifies. If that is rejected, leave the 0.5 test and only fix the spend.

Acceptance:

- `Blockade_IsCast_TheTurnAfterThePass`: Blockwyrm at 2 AP against a melee kit Passes, and at 4 AP the next click is Blockade, not Immovable Stance and not Bulwark Blow.
- `Ember_Qualifies_IfGateIsOneHalf`: only if the gate change is accepted. Cinislug at 0 AP, Ember in the kit, the bank returns true.

### Phase 4 — difficulty switches

Files: `CombatBattleController.CreateAI`, `Combat2TestHarness.CreateAI`.

- Read `EncounterDifficulty` from the encounter. Standard uses Aggressive plus the phase 2 estimate. Boss uses Utility plus phase 1. Rookie, if a caller asks for it, uses Dumb.
- Do not add a class. Do not give Standard a Pass.

Acceptance:

- `Standard_DoesNotPass_WhenA2ApMoveIsLegal`.
- `Boss_UsesUtility_AndScoresThePayload`: the Cofi encounter still selects Utility, and the phase 1 tests pass with that instance.

### Phase 5 — second slot

After both actives have chosen, one pass. If slot A's single-target hit KOs the foe in slot 0, slot B chooses again without that foe. If both chose the same bench index, slot B chooses again.

Acceptance:

- `SecondSlot_Retargets_AfterAKo`.
- `SecondSlot_DoesNotSwap_ToTheSameBench`.

Leave Glitched Mind on `GetLegalActions`. Add `GlitchedMind_StillDrawsTheLegalList` so a per-target list is an explicit, reviewed change in the draw count, not an accident.

## (g) Ranked backlog

Six items, in the order they should land relative to the other open balance work.

1. **Utility payloads (proposal 1).** The Signature handoff's AI phase that was deferred. Do it now that Signature is the only chart. It does not wait on the HP taper, and it does not reopen the chemistry decision. The streamline audit's `risk_marker` item (29 versus the chip, once both foes are Taxed) is this item.
2. **Hit estimate (proposal 2).** The wild brain. Lands with or immediately after 1. Does not add a bank, so it does not fight the burst-ceiling note. Bulwark and the 7 mistargeted full-HP boards are the acceptance.
3. **Blockade spends itself (proposal 3).** Small. Only matters once Defensive or Utility is the personality in the chair. Cofi does not have Blockade. Do not let this outrank 1.
4. **Difficulty switches (proposal 4).** After 1 and 2 exist, so a tier has a real term to turn on. The October tier doc's Rookie / Tactician / Mastermind names are not adopted here. Standard and Boss match the enum the game already has.
5. **Second-slot retarget (proposal 5).** After the estimate is real. Modest. The 2v2 dominated gap is 35.8% against 19.5%, and the pairs still went to the chip brain.
6. **Leave the taper, the burst ceiling, and the learn pools on their own tracks.** The taper adds one turn and does not expose a new AI failure. Shipping it is an HP decision, not an AI decision. Do not pull Packet Skim, Thread Lock, or `risk_marker` into a pool to make the CPU look clever. The learn-pool rarity rule is a hard constraint. Do not turn Prime and Surge on to give the score something new to misread.

The streamline audit's "do not flip Signature while a spread is cut by 0.65" is obsolete in this tree. The 0.65 branch is gone, and Signature is already the only mode. [C-NO-065] [C-NO-MODE]

## (h) Questions only Cronus can answer

1. **Should the wild CPU stay on the chip, with no bank?** The baseline does not beat Aggressive in 1v1 (51.5%), and a Validape who saves for Hammer still dies to Kitsauto. Suggested default: yes. Standard gets the real hit estimate and no Pass. This blocks proposal 4's Standard row, and it blocks any "teach it the heavies" follow-up.
2. **Is the Cofi cadence allowed to change?** Today it is Sip, Beam, Sip, Grind Tax, and the +60 is why Grind wins at 6 AP. Suggested default: yes, let the payload score change it. Sip at a capped Speed should lose. This blocks proposal 1's boss tests.
3. **On a full-HP pair, does the CPU follow the type arrow or the bigger hit?** It currently follows the arrow (16 of 17). The baseline wants the softer defense on 7 of those. Suggested default: the bigger hit, and the arrow breaks a tie. This blocks how proposal 2 weights chemistry against defense.
4. **Does Ember's 50% count as a block worth a Pass?** The gate says no. Aggressive Cinislug would not wall either way. Suggested default: leave the card, and only fix the spend for blocks that already qualify, unless Defensive is about to be assigned. This blocks the Ember half of proposal 3.
5. **Is Defensive still a personality we will assign?** It is on no encounter. Its visible line is the Blockade Pass spent on Bulwark. Suggested default: keep the class, do not assign it, and do not fix it until question 4 is yes. This blocks whether proposal 3 is in the first PR.
6. **Glitched Mind's draw list grew a target per foe when the preview landed.** Suggested default: accept that shift, and do not build a second list. This blocks any `GetLegalActions` split in the tests.
7. **Does the HP taper ship on its own, without an AI change?** It adds one turn and the dominated rate does not rise. Suggested default: yes, keep it on the HP track. This blocks nothing in the AI handoff. It does block anyone treating the taper as a way to hide Utility's 64%.

## Check script

`ai_decision_quality_v3_check.py` re-reads the snapshot for every code claim and checks the numeric anchors in this file against `ai_decision_quality_v3_results.json`.

```
python3 ai_decision_quality_v3_check.py
```

The tally from the run against this snapshot and this file:

```
SUMMARY 54 PASS / 0 FAIL / 54 checked
```

<!-- NUM aggressive|mid|1v1|live|base win_rate 0.5147 -->
<!-- NUM aggressive|mid|1v1|live|base median_first_ko 3.0 -->
<!-- NUM aggressive|mid|1v1|live|base dominated_rate 0.1952 -->
<!-- NUM aggressive|mid|1v1|live|base lethal_ignore_rate 0.0133 -->
<!-- NUM aggressive|mid|1v1|live|base by_turn_2 0.375 -->
<!-- NUM aggressive|mid|1v1|live|base status_repeat_rate 0.08 -->
<!-- NUM aggressive|mid|1v1|live|base tempo_miss_rate 0.0218 -->
<!-- NUM aggressive|mid|1v1|live|base chem_outranked_rate 0.0048 -->
<!-- NUM aggressive|mid|1v1|live|base typeless_over_typed_rate 0.0339 -->
<!-- NUM aggressive|mid|1v1|live|base denial_miss_rate 0.0158 -->
<!-- NUM aggressive|mid|1v1|live|base overspend_rate 0.0 -->
<!-- NUM aggressive|mid|1v1|live|base bank_miss_rate 0.0 -->
<!-- NUM aggressive|mid|1v1|live|taper win_rate 0.5257 -->
<!-- NUM aggressive|mid|1v1|live|taper median_first_ko 4.0 -->
<!-- NUM aggressive|mid|1v1|live|taper dominated_rate 0.1886 -->
<!-- NUM aggressive|mid|1v1|live|taper by_turn_2 0.2132 -->
<!-- NUM aggressive|mid|1v1|legacy|base win_rate 0.511 -->
<!-- NUM aggressive|mid|1v1|legacy|base dominated_rate 0.1988 -->
<!-- NUM aggressive|mid|2v2|live|base win_rate 0.5846 -->
<!-- NUM aggressive|mid|2v2|live|base median_first_ko 2.0 -->
<!-- NUM aggressive|mid|2v2|live|base dominated_rate 0.358 -->
<!-- NUM aggressive|mid|2v2|live|base by_turn_2 0.6875 -->
<!-- NUM aggressive|mid|2v2|live|taper win_rate 0.6103 -->
<!-- NUM aggressive|mid|2v2|live|taper dominated_rate 0.3396 -->
<!-- NUM aggressive|late|1v1|live|base win_rate 0.5221 -->
<!-- NUM aggressive|late|1v1|live|base median_first_ko 4.0 -->
<!-- NUM aggressive|late|1v1|live|base dominated_rate 0.185 -->
<!-- NUM aggressive|late|1v1|live|taper win_rate 0.5147 -->
<!-- NUM aggressive|late|1v1|live|taper median_first_ko 4.0 -->
<!-- NUM aggressive|late|1v1|live|taper dominated_rate 0.1809 -->
<!-- NUM aggressive|late|2v2|live|base win_rate 0.5809 -->
<!-- NUM aggressive|late|2v2|live|taper win_rate 0.5772 -->
<!-- NUM aggressive|late|2v2|live|taper median_first_ko 3.0 -->
<!-- NUM aggressive|late|2v2|live|taper median_end 5.0 -->
<!-- NUM aggressive|late|2v2|live|taper by_turn_2 0.3125 -->
<!-- NUM aggressive|late|2v2|live|taper stall_8 0.1471 -->
<!-- NUM aggressive|late|2v2|live|taper dominated_rate 0.3409 -->
<!-- NUM utility|mid|1v1|live|base win_rate 0.2868 -->
<!-- NUM utility|mid|1v1|live|base dominated_rate 0.6402 -->
<!-- NUM utility|mid|1v1|live|base median_first_ko 3.0 -->
<!-- NUM utility|mid|1v1|live|base status_repeat_rate 0.0625 -->
<!-- NUM utility|mid|1v1|live|base stage_cap_rate 0.0095 -->
<!-- NUM utility|mid|2v2|live|base win_rate 0.3272 -->
<!-- NUM utility|mid|2v2|live|base dominated_rate 0.7139 -->
<!-- NUM utility|mid|1v1|legacy|base win_rate 0.3051 -->
<!-- NUM utility|late|1v1|live|taper median_first_ko 5.0 -->
<!-- NUM utility|late|1v1|live|taper dominated_rate 0.5443 -->
<!-- NUM utility|late|1v1|live|taper stall_8 0.1912 -->
<!-- NUM utility|late|1v1|live|taper win_rate 0.3051 -->
<!-- NUM defensive|mid|1v1|live|base win_rate 0.489 -->
<!-- NUM defensive|mid|1v1|live|base dominated_rate 0.2844 -->
<!-- NUM pace median_first_ko 3.0 -->
<!-- NUM pace by_turn_2 0.375 -->
<!-- NUM pace stall_8 0.0147 -->
<!-- NUM bulwark estimate 27.0 -->
<!-- NUM bulwark oracle 59.4 -->
<!-- NUM bulwark ratio 0.455 -->
<!-- NUM full_hp n 17 -->
<!-- NUM full_hp ai_target_slot1 16 -->
<!-- NUM full_hp ai_target_slot0 0 -->
<!-- NUM split n 17 -->
<!-- NUM split ai_target_slot0 0 -->
<!-- NUM split ai_target_matches_oracle 6 -->
<!-- NUM risk utility_risk 29.0 -->
<!-- NUM risk utility_spray 3.426 -->
<!-- NUM risk oracle_spray 24.7 -->
<!-- NUM heavy species 10 -->
<!-- NUM heavy moves 14 -->
<!-- NUM heavy clicked 0 -->
