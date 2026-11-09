# Bottom-tier build-out v1

Proposals only. No repo file was edited. The fight numbers come from `bottom_tier_buildout_v1_sim.py`, which starts from `species_balance_v1_sim.py` and fixes four places that sim diverged from the snapshot engine. STAB is off. Seed 20261028, 48 trials. Every **[BT-…]** tag is checked against the snapshot or that sim.

The band used here: a wild common is in band at or above the fixed-sim wild-common mean (34.7%). An uncommon is in band at or above Kodiax (54.2%), the lowest uncommon who already beats the common class. The uncommon mean (39.4%) is dragged down by Humpacked and Forkrook, so it is a checkpoint, not the stop. Cofi is the boss and is exempt. The rule is to build the bottom. The top is not nerfed.

## Key findings

The bottom is four different failures, not one. Humpacked's hit uses Ranged Atk 36 while Ranged Def is 62. Rattlestake spends 60% of actions on AP Reserve, and nothing in the pool costs more than 2 AP. Balloom is a glass cannon that only presses Gas Bump. Forkrook is fast and frail, and the only Forked ranged move costs 4 AP, so the body presses Pulse Shot. Cinislug is already on the common mean, but Cinder Burst costs 3 AP and is never pressed. Kreechank is already inside the common cluster; Bug Payoff's +50% needs 2 debuffs, and the pool never applies one.

Solo rates overstate the lift. A button that farms today's bottom looks like it "reaches the band" until the other bottom species get buttons too. The joint package is the number that matters. In that robin nobody passes Hopoch. Hopoch stays first, at 80.2%. Deghoul, a healthy common today (40.9%), falls to 30.0% because the free wins go away. Rattlestake and Balloom clear the old common mean alone and fall back under it in the package.

**[BT-RATES]** base hopoch 81.3% gilarime 81.1% crackett 80.3% kitsauto 79.0% blockwyrm 76.3% minefolk 72.9% marrowhead 64.2% validape 57.2% kodiax 54.2% keyper 52.0% kreechank 45.8% deghoul 40.9% cinislug 34.4% forkrook 27.2% balloom 23.2% humpacked 12.1% rattlestake 11.9% cofi 5.9%.

**[BT-MEAN]** common mean 34.7% uncommon mean 39.4% kodiax band 54.2% rare floor 72.9% median 54.2%.

## What the sim had wrong

Four engine mismatches were fixed before the ladders. Species v1's table is the unfixed sim.

**[BT-DIV]** unfixed to fixed: blockwyrm 79.2% to 76.3%, kitsauto 77.0% to 79.0%, forkrook 30.3% to 27.2%, kreechank 43.0% to 45.8%. Hopoch stayed 81.3%. Cofi's 2v2 stayed 5.9%.

1. Debuff count. `MoveResolveProfile.CountStatuses` counts every `isDebuff` row, any origin. The old sim counted General only, so Corroded and Cascade Failure never fed Bug Payoff. `MoveResolveProfile.cs` around the `DebuffCountAtLeast` case.
2. Splinter. The engine spreads the next damaging move to every foe at x0.65, or x1.15 if only one foe is left (`CombatResolver.cs`, `splinterDamageMultiplier` / `splinterSingleTargetDamageMultiplier`). The old sim gave the focused target x1.15 and did not spread. That is why Forkrook fell and Kitsauto rose.
3. Cascade Failure. The third Glitched-into-Block application deals 25% max HP and can KO (`ChemistryResolver.cs`, `cascadeFailureMaxHpDamage`). That is the Blockwyrm drop and most of the Kreechank rise.
4. Heal percent. The resolver heals when the category is Support or `healPercentMaxHP > 0` (`CombatResolver.cs`). Bean Sip and Bug Fix were not healing. Cofi's 2v2 did not move, so this is not a balance result.

Species v1's "passive" ablation turned passives off for both sides of the fight. This round clears only that species' passives. Kreechank, Rattlestake, and Balloom have none, and their local passive number is 0.

**[BT-CITES]** debuff count line, splinter lines, cascade line, and the heal line are re-read by the check.

## Speed

Cuts follow the gaps in the roster. Fast is 72 and up. Mid is 46 to 68. The slow tail is 28, 24, and 16. Humpacked at 44 sits at the bottom of mid, just under Kodiax at 46.

**[BT-SPD]** crackett 92 forkrook 88 kitsauto 82 deghoul 72 keyper 68 marrowhead 64 validape 60 hopoch 58 rattlestake 57 kodiax 46 kreechank 52 balloom 52 gilarime 49 minefolk 48 humpacked 44 cinislug 28 blockwyrm 24 cofi 16.

Fights are short. Median end for these bodies is turn 3. A 4 AP signature that they never afford does not help them act before they die. A 2 AP or 0 AP button they actually press does.

## Causes

Points are base rate minus the rate with that factor replaced. Positive means the factor was adding wins. Stats replacement is the roster median of that stat. Passive clears only this species. Typing turns chemistry off both ways for this species. Pool replaces active slots with a generic 2 AP hit at the median 2 AP power (30). AI is damage-only: walls, banks, and setup score 0.

**[BT-ABL-H]** humpacked stats +3.6 passive +4.8 typing -0.9 pool -3.2 ai -1.2.
**[BT-ABL-R]** rattlestake stats +10.5 passive +0.0 typing +1.5 pool -12.3 ai -10.4.
**[BT-ABL-B]** balloom stats -9.2 passive +0.0 typing -1.5 pool +5.1 ai +0.0.
**[BT-ABL-F]** forkrook stats +2.8 passive +0.0 typing +4.8 pool -7.6 ai +0.0.
**[BT-ABL-C]** cinislug stats +4.5 passive +1.8 typing +6.1 pool -9.7 ai +0.0.
**[BT-ABL-K]** kreechank stats -11.5 passive +0.0 typing +2.1 pool +19.9 ai +0.0.

| Species | Rarity | Band | Cause | Speed | Acts before the KO? |
|---|---|---|---|---|---|
| Humpacked | Uncommon | Kodiax 54.2% | The button is Zipped Strikes (65% of actions) on Ranged Atk 36. Ranged Def is 62. The barrier blocks ranged hits. Most threats are melee. | 44, bottom of mid | Yes, 83% of battles. The action is the problem, not the turn. |
| Rattlestake | Common | 34.7% | AP Reserve is 60% of actions. Pool has no 3 AP attack. Removing the bank is worth +10.4. The pool is worth -12.3 against a generic hit. | 57, mid | They act, then bank. The action does not hit. |
| Balloom | Common | 34.7% | Low Melee Def is the stat drag (-12.4 if Def is set to the median, the rate rises). They press Gas Bump 100%. Gas Cloud and Gas War are never the plan. | 52, mid | Tempo 73%, the low end. They hit, then they pop. |
| Forkrook | Uncommon | Kodiax 54.2% | HP 104 is the stat drag. The pool is -7.6. Fork Split is 4 AP and 15% of actions. Pulse Shot is 77%. Rapid Strike is melee on Melee Atk 30. | 88, fast | Yes. They already move first. They need a 2 AP ranged button and more HP. |
| Cinislug | Common | Already on the mean (CI 33.1–35.8 includes 34.7%) | Pool is -9.7. Cinder Burst is 3 AP and 0% of actions. They press Pulse Shot, and Ember Wall about 10%. Kindling is worth +1.8. | 28, slow tail | Ember Wall is PRIOR, so the wall can go before normal hits. Forcing more walls loses. Speed is not the fix. |
| Kreechank | Common | Already in band at 45.8% | The pool helps (+19.9) because Bug Payoff is a 52-power hit. Low Ranged Def is the stat drag. The rider stays off: Defense Corrupt is 2% of actions, and it is a stage, not a debuff. | 52, mid | They already press the signature. The rider is a second-hit bonus, not a speed fix. |

**[BT-MIX]** humpacked zipped 65% lean 27% barrier 8%; rattlestake reserve 60% shot 36% baseline_jab 3%; balloom bump 100%; forkrook shot 77% split 15% rapid 8%; cinislug shot 90% wall 10%; kreechank payoff 98% corrupt 2%.

**[BT-COFI]** cofi 2v2 5.9% and the only win is rattlestake. Boss. Leave the pool.

## Option ladders

Same net on every stat reshape. A swap is listed only if `pool_rule` accepts it. 1v1 is the one-copy mirror. One-starter means a starter's team is that starter plus Kodiax (the median species); everyone else stays two copies. Intervals are 95% on the 17 matchup rates.

### Humpacked — stop at rung 3

Target 54.2%. Power 17 on Ranged Def reaches the contaminated mean and stops short of Kodiax. Power 22 on the same move reaches Kodiax.

| Rung | PROPOSAL | 2v2 | 95% | Verdict |
|---|---|---:|---|---|
| 1 | +16 Melee Atk, -16 Melee Def | 21.6% | 20.7–22.4 | Same shape species v1 tried. Not enough. |
| 1 | +34 Melee Atk, dump both defs | 12.5% | 11.2–13.8 | They then press Lean Hit. Worse. |
| 2 | Drop the barrier so Compression Trade fits | 14.7% | | Not enough. |
| 3 | Zipped Strikes uses Ranged Def, power stays 17 | 40.0% | 38.1–42.0 | Hits the mean. Not Kodiax. |
| 3 | Same, power 20 | 48.6% | | Still short. |
| 3 | Same, power 22 | 53.9% | 52.4–55.5 | Stops here. 1v1 54.1%. One-starter 55.5%. |
| 4 | Turn off the Def drop, keep the AP discount | 9.7% | | The discount was worth more than the Def. Worse. |
| 5 | New common Press, power 36, strikes with Melee Def | 24.6% | | Worse than building Zipped Strikes. Do not add it. |

**[BT-HUMP]** zipped rdef power 22 solo 53.9% ci 52.4-55.5 1v1 54.1% one-starter 55.5% tempo 0.83.
**[BT-HUMP17]** zipped rdef power 17 solo 40.0%.

PROPOSAL. Build Zipped Strikes, do not add a move. It stays Common, Compressed, ranged, 2 hits, 2 AP, accuracy 95. Power 17 becomes 22. `DamageOverrideAttackStat` true, `DamageAttackStat` RangedDef, the same hook Bulwark Blow uses for Melee Def. The 20% Speed stage stays. The card text says 25%; the row says 0.2. Align the card to the row. Do not treat that as the buff. Named statuses added: 0. The speed proc is a stage, not a status. Tempo: they already act in 83% of battles before their first KO. The proposal does not make them faster. It makes the hit they already land use Def 62 instead of Atk 36. Joint rate in the package is 50.8%, still above the package's Kodiax (44.4%).

### Rattlestake — stop at rung 4

Target 34.7%. There is no Staked common, so the on-band attacks are typeless. A new Staked common lost to a signature that actually hits.

| Rung | PROPOSAL | 2v2 | Verdict |
|---|---|---:|---|
| 1 | +15 Ranged Atk, paid from Def | 12.4% | They still bank. |
| 2 | Compound Guard out, Vector Shot in | 24.3% | Legal. They still bank 37%. |
| 4 | Never click the bank | 22.3% | Species v1's number. Holds. Short of the mean. |
| 4 | Bank leftovers after a real action | 22.3% | Same. Unspent AP is 0 if they spend 2. |
| 4 | The signature hits at power 26, then banks | 22.3% | Same damage as Pulse Shot. |
| 4 | Signature hit power 36 | 29.9% | Under the mean. |
| 4 | Signature hit power 40 | 36.6% | Stops here against today's field. CI 35.1–38.2. |
| 4 | Power 44 / 48 | 40.4% / 48.6% | Clears harder, and 48 starts to crowd Keyper. |
| 5 | New Stake Shot, Staked common, power 36, 2 AP | 24.0% | They still bank 32%. Worse than power 40 on the signature. |

**[BT-RATTLE]** ap reserve power 40 solo 36.6% ci 35.1-38.2 1v1 40.5% one-starter 37.0%.

PROPOSAL. AP Reserve becomes a damaging move and keeps the bank. The engine only deals damage for `DamagingMelee` or `DamagingRanged`, so the category has to change. The sim's "power > 0" shortcut is not how the resolver gates damage.

- id `ap_reserve`, display AP Reserve, category DamagingRanged, type Staked, rarity Legendary
- targeting SingleEnemy, contact Projectile, power 40, AP 0, accuracy 95, hits 1
- utility stays `BankAPUntilNextTurn:5:1:ap_reserve`
- effect text: Staked shot. Then bank up to 5 unspent AP and return it next turn with +1.
- Named statuses added: 0

One action per turn, so a 0 AP hit is once per turn, not an extra action. Power 40 on Ranged Atk 55 lands the species on the old common mean (36.6%) and does not pass Keyper (52.0%). 1v1 is 40.5%. One-starter is 37.0%. Neither flips the call. Tempo: the bank was 60% of actions. After this, the signature is 100% of actions, and it hits. They are speed 57, mid pack, so the hit lands before most slow walls. In the joint package the rate falls to 29.4%. The empty turn is fixed. The common-mean clear does not survive once Humpacked and Forkrook also hit. Do not chase power 48 to force the joint number. That is how a common walks up on Kodiax.

### Balloom — rung 3, with a 1v1 miss

| Rung | PROPOSAL | 2v2 | Verdict |
|---|---|---:|---|
| 1 | -12 HP, +12 Melee Def | 30.0% | Species v1's shape. Still under 34.7%. |
| 1 | -20 HP, +12 Melee Def, +8 Ranged Def | 30.0% | Same ceiling. |
| 2 | Swap Gas War for another common | 23.2% | They never leave Gas Bump. |
| 3 | Gas Cloud power 24 | 23.3% | Still not clicked. |
| 3 | Gas Cloud power 32 | 33.1% | CI touches the mean and does not clear it. |
| 3 | Gas Cloud power 36 | 39.0% | Clears 2v2. 1v1 is 32.0% and does not. |
| 3 | Gas Cloud power 40 | 54.4% | A common at Kodiax. Do not. |

**[BT-BALL]** gas cloud power 36 solo 39.0% ci 37.1-40.8 1v1 32.0% one-starter 36.6%.

PROPOSAL. Build Gas Cloud. Do not add a move, and do not pull Gas Bump. It stays Epic, Gas, 2 AP, all foes, accuracy 95. Power 0 becomes 36. Category becomes DamagingRanged so the resolver will deal the hit. Keep the Acc -1 and Eva -1 utility stages. Those are stages, not a new status. Named statuses added: 0.

Effect text: All foes take a Gas hit and lose Acc -1 and Eva -1.

They press it about 32% of the time and Gas Bump the rest. Speed 52 is mid. Tempo stays 73%. The cloud does not make them act sooner. It gives the turn they get a second target. That is why 1v1 flips: one foe means the epic AOE is just another hit, and 32.0% is under 34.7%. One-starter stays over the line (36.6%). A same-net +12 Melee Def on top of the cloud clears solo 1v1 (39.2%) but in the joint robin it knocks Deghoul from 30.0% to 24.6% while Balloom only reaches 31.6%. Default: ship the cloud, not the stat shift. Say the 1v1 miss out loud.

### Forkrook — no single rung reaches Kodiax

| Rung | PROPOSAL | 2v2 | Verdict |
|---|---|---:|---|
| 1 | +16 HP, -16 Melee Atk | 40.1% | Hits the contaminated mean. CI under Kodiax. |
| 2 | Rapid Strike out, Vector Shot in | 48.9% | Best single change. CI 46.9–50.9, still under 54.2. |
| 2 | Drop Pulse Shot so Fork Split gets used | 30.6% | Small. |
| 3 | Chain Fork power 12 to 18 | 27.2% | Not in the 4-move loadout. Dead edit. |
| 5 | New Tine Shot, Forked common, power 34, 2 AP | 44.0% | Worse than Vector Shot. Do not add it. |
| Pair | Rung 1 and rung 2 together | 56.2% | Clears Kodiax. This is the stop. |

**[BT-FORK]** hp+16 and vector shot solo 56.2% ci 54.7-57.8 1v1 51.3% one-starter 59.7%.
**[BT-FORK2]** vector shot only 48.9%.

PROPOSAL. Two edits, because one does not reach the uncommon band.

1. Same net on the asset. HP 104 to 120. Melee Atk 30 to 14. `Forkrook.asset`.
2. Pool: `rapid_strike` out, `refined_shot` in. Vector Shot is typeless, Uncommon, power 38, 2 AP, accuracy 90 (`Moves.csv` row `refined_shot`). Rapid Strike is the Rare melee they press 8% of the time. Replacing a Rare with an Uncommon trims the higher slot. The signature stays Fork Split, Legendary, 4 AP. Do not cut that AP. The 4 AP decision stands. The check shows the new pool passes the learn-pool band.

They are speed 88, with Crackett and Kitsauto. They already act first (tempo 94% with the pair). The proposal does not win a speed race. It gives them a 2 AP ranged button and 16 more HP so the first hit is not the last. 1v1 is 51.3%, under Kodiax's 1v1 of 54.8%, so the hard-band clear flips off in 1v1. The lift from 26.0% is still the whole point. One-starter goes to 59.7% and does not flip. Joint rate is 47.9%, above the package's Keyper (42.5%) and the package's Kodiax (44.4%).

### Cinislug — already on the mean; build the button anyway

The 3 AP cost is why Cinder Burst is never pressed. Power 8 at 2 AP still loses to Pulse Shot, so the mix does not change (34.4%). Power 10 is the first step where they press it. Power 12 goes to 54.5% and passes Keyper. Do not.

| Rung | PROPOSAL | 2v2 | Verdict |
|---|---|---:|---|
| 1 | +16 Speed, paid from Def | 28.9% | Worse. Do not buy speed. |
| 2 | Pulse Shot out, Scatter Shot in | 48.7% | A typeless AOE, not the Burned kit. |
| 2 | Kindling out, Focus Shot in | 34.8% | The auto-picker's trap. +0.4 for deleting the passive. Do not. |
| 3 | Cinder Burst AP 2, power 10 | 48.2% | They press it 90%. |
| 4 | Force the wall more often | 31.2% | Worse. |

**[BT-CIN]** cinder ap 2 power 10 solo 48.2% ci 46.7-49.8 1v1 56.8% one-starter 51.6%.

PROPOSAL. Cinder Burst stays Common, Burned, ranged, 2–4 hits, accuracy 95, and the 20% Atk -1 stage. AP 3 becomes 2. Power 15 becomes 10. Average three hits is 30 power, in line with a typed common, plus Kindling's existing burn. Named statuses added: 0. The kit still uses Kindled, which is already on Kindling. Do not add a status to the move.

Speed 28 is the slow tail, with Blockwyrm and Cofi. The proposal does not help them act sooner. Ember Wall is already PRIOR. What changes is the hit after the wall. Solo 1v1 is 56.8%, above Kodiax's 1v1. That is an upward flip. Joint 2v2 is 35.8%, which is the modest number: it keeps Cinislug from becoming the new hole when the others wake up. Power 8 never gets pressed, so there is no gentler step.

### Kreechank — in band; fix the rider

| Rung | PROPOSAL | 2v2 | Verdict |
|---|---|---:|---|
| 0 | Leave the rate | 45.8% | Already between Deghoul and Keyper. |
| 1 | More Ranged Def, same net | 52.2% | Real rate lever. Not needed to enter the band. |
| 2 | Swap the bench moves | 45.8% | They only press Bug Payoff. |
| 4 | Rider needs 1 debuff, not 2 | 48.4% | The card starts telling the truth. |
| 4 | Count Def stages as debuffs | 46.2% | Almost nothing. They do not apply the stage. |

**[BT-KREE]** rider at 1 solo 48.4% ci 46.9-49.9 1v1 45.6% one-starter 48.5%.

PROPOSAL. `bug_payoff` condition `DebuffCountAtLeast:2` becomes `DebuffCountAtLeast:1`. Multiplier stays x1.5. No new status. The rider then sees one chemistry debuff (Corroded into Node, Encrypted, or Burned; Cascade Failure into Block). Defense Corrupt stays a Def stage. Do not hang Staggered on it. Counting stages, the open question from species v1, moves the rate from 45.8% to 46.2%. It is not the lift. The threshold is.

Speed 52, mid. Tempo 73%. They already press the signature. The rider helps the second hit, after they have acted. It does not help them act before they die.

## Format

One-starter uses Kodiax as the partner on a starter's team. Base rates barely move: Cinislug 34.4% to 36.9%, Forkrook 27.2% to 27.5%, the others under half a point.

**[BT-1ST-BASE]** one-starter base humpacked 12.1% rattlestake 11.9% balloom 23.3% forkrook 27.5% cinislug 36.9% kreechank 46.2%.

No recommendation flips between the two-copy mirror and one starter. Humpacked 53.9% vs 55.5%. Rattlestake 36.6% vs 37.0%. Balloom's cloud 39.0% vs 36.6%. Forkrook's pair 56.2% vs 59.7%. Cinislug 48.2% vs 51.6%. Kreechank 48.4% vs 48.5%. All stay on the same side of the line they were judged on.

1v1 does flip two calls. Balloom's cloud clears 2v2 and misses 1v1 (32.0%). Cinislug's 1v1 (56.8%) runs hotter than 2v2 and passes Kodiax's 1v1. Forkrook's pair clears Kodiax in 2v2 and misses Kodiax's 1v1 (51.3% vs 54.8%) while still rising from 26.0%.

## Joint package

Shipped together, against each other:

| Species | Change | Solo 2v2 | Package 2v2 | Package 1v1 |
|---|---|---:|---:|---:|
| Humpacked | Zipped Strikes, Ranged Def, power 22 | 53.9% | 50.8% | 49.9% |
| Forkrook | +16 HP, -16 Melee Atk, Vector Shot | 56.2% | 47.9% | 44.2% |
| Kreechank | Rider at 1 debuff | 48.4% | 37.3% | 35.8% |
| Cinislug | Cinder Burst AP 2, power 10 | 48.2% | 35.8% | 51.9% |
| Rattlestake | AP Reserve power 40, then bank | 36.6% | 29.4% | 33.0% |
| Balloom | Gas Cloud power 36 | 39.0% | 24.4% | 16.3% |
| Deghoul | none | 40.9% | 30.0% | 26.7% |
| Kodiax | none | 54.2% | 44.4% | 47.1% |
| Keyper | none | 52.0% | 42.5% | 42.9% |
| Hopoch | none | 81.3% | 80.2% | 77.8% |

**[BT-PKG]** package hopoch 80.2% crackett 77.5% gilarime 73.7% blockwyrm 70.8% minefolk 70.6% kitsauto 69.7% marrowhead 58.2% validape 56.6% humpacked 50.8% forkrook 47.9% kodiax 44.4% keyper 42.5% kreechank 37.3% cinislug 35.8% deghoul 30.0% rattlestake 29.4% balloom 24.4% cofi 0.0%.

**[BT-PKG-MED]** package median 50.8%. Nobody above Hopoch. Hopoch 80.2% is still first.

**[BT-PKG1]** package 1v1 hopoch 77.8% humpacked 49.9% forkrook 44.2% kreechank 35.8% cinislug 51.9% rattlestake 33.0% balloom 16.3% deghoul 26.7% kodiax 47.1%.

The median moves from Kodiax 54.2% to Humpacked 50.8%. The top cluster loosens. Kitsauto 79.0% to 69.7%, Gilarime 81.1% to 73.7%, because those wins were the old bottom. Hopoch 81.3% to 80.2%. Crackett stays next to Hopoch. No species passes Hopoch's band.

Package common mean is 33.2%. Rattlestake 29.4% and Balloom 24.4% are under it. Their solo clears were wins over the other broken bodies. Deghoul pays 40.9% to 30.0% for the same reason. That is the cost of the package. It is not a 12% hole, and it is not a reason to nerf Deghoul.

Cofi goes to 0.0%. The only win was Rattlestake, and Rattlestake can hit now. Still do not teach the boss to win this table.

## Readability

No proposal adds a named status. One-off effects are stages or damage on the move.

| PROPOSAL | Named statuses added | Existing names the kit still uses |
|---|---:|---|
| Zipped Strikes uses Ranged Def | 0 | none on the move; Speed is a stage |
| AP Reserve hits, then banks | 0 | none |
| Gas Cloud deals damage | 0 | Acc and Eva are stages already |
| Forkrook HP and Vector Shot | 0 | Vector Shot has no status |
| Cinder Burst AP 2, power 10 | 0 | Kindled stays on Kindling; Atk drop is a stage |
| Bug Payoff at 1 debuff | 0 | reads Corroded or Cascade Failure when chemistry already applied them |

## Backlog

| # | PROPOSAL | Impact | Effort | Where | Predicted rate | Test |
|---|---|---|---|---|---|---|
| 1 | Zipped Strikes: power 22, strike with Ranged Def | Uncommon reaches Kodiax alone and stays above Kodiax in the package | S | `Moves.csv` `zipped_strikes` power, `DamageOverrideAttackStat`, `DamageAttackStat` | Solo 12.1% to 53.9%. Package 50.8% | `ZippedStrikes_StrikesWithRangedDef` asserts the damage stat is Ranged Def and power is 22 |
| 2 | Forkrook HP 120, Melee Atk 14, same net | The frail fast body stops falling over | S | `Forkrook.asset` `baseMaxHP` 104 to 120, `baseMeleeAtk` 30 to 14 | Part of the pair. Solo pair 56.2%. Package 47.9% | `Forkrook_SameNetHpFromMelee` asserts HP+MA is unchanged and HP is 120 |
| 3 | Forkrook learns Vector Shot instead of Rapid Strike | The 2 AP ranged button replaces a melee Rare they do not press | S | `SpeciesMovePools.csv` `forkrook` `rapid_strike` to `refined_shot` | Vector Shot alone 48.9%. Pair is the band clear | `Forkrook_VectorShotPassesBand` asserts `pool_rule` is empty and Rapid Strike is gone |
| 4 | AP Reserve deals a 40-power Staked shot, then banks | The turn is no longer empty | M | `Moves.csv` `ap_reserve`: category DamagingRanged, SingleEnemy, Projectile, power 40, AP 0, keep `BankAPUntilNextTurn:5:1` | Solo 11.9% to 36.6%. Package 29.4%, under the new common mean | `ApReserve_HitsThenBanks` asserts power 40, AP 0, and the bank utility remains |
| 5 | Gas Cloud power 36, category DamagingRanged, keep the stage drops | The signature becomes a hit | M | `Moves.csv` `gas_cloud` power 0 to 36, category DamagingRanged, utility stages unchanged | Solo 23.2% to 39.0%. 1v1 32.0% misses. Package 24.4% | `GasCloud_DealsDamageWithoutANewStatus` asserts power 36 and no new status id in the effect |
| 6 | Cinder Burst AP 2, power 10 | The Burned button fits one turn | S | `Moves.csv` `cinder_burst` AP 3 to 2, power 15 to 10 | Solo 34.4% to 48.2%. Package 35.8%. 1v1 56.8% runs hot | `CinderBurst_FitsATurn` asserts AP 2 and power 10, and a full AP bar can pay for it on turn 1 |
| 7 | Bug Payoff rider at 1 debuff | The signature text matches the fight | S | `Moves.csv` `bug_payoff` `DebuffCountAtLeast:2` to `:1` | Solo 45.8% to 48.4%. Package 37.3% | `BugPayoff_RiderAtOneDebuff` asserts the threshold is 1 and the multiplier is still 1.5 |
| 8 | Do not add Stake Shot, Tine Shot, or Press | New commons lost to building the move they have | S | no row | Stake Shot 24.0%. Tine Shot 44.0%. Press 24.6% | `NoNewCommonForTheBottom` asserts those ids are absent |
| 9 | Do not drop Kindling for Focus Shot | The +0.4 swap deletes the passive | S | no pool edit | 34.8% if you do it | `Cinislug_KeepsKindling` asserts `kindling` stays in the pool |
| 10 | Do not cut Fork Split, and do not buff Cofi | 4 AP legendaries stay. The boss stays exempt | S | no edit | Fork Split stays 4 AP. Cofi package 0.0% | `ForkSplit_StaysAtAp4` and `Cofi_ExemptFromThisPackage` |

Every pool change in this list is the Forkrook swap, and the check runs `pool_rule` on it. The other edits do not change membership. Current wild pools already pass the band, including the signature-above-the-body rule.

## What works, what does not, what could be better

What works. Building the move they already press beats a new common. Humpacked's Ranged Def, Rattlestake's empty signature, and Forkrook's dead Rapid Strike are real holes, and the ladders found them. The learn-pool band holds if Forkrook trades a Rare melee for an Uncommon typeless shot. The joint robin does not crown a new Hopoch. One starter per team does not flip a call. Kindling, the AP discount on Streamlined Flow, and Bug Payoff's 52-power hit are doing useful work and should stay.

What does not. Same-net attack swaps on Humpacked, the ones species v1 tried, still miss. Turning off Streamlined Flow's Def drop makes Humpacked worse. Forcing Ember Wall or Buffer Barrier more often makes those guards worse. A new Staked, Forked, or Compressed common loses to editing the signature or Zipped Strikes. Power 40 Gas Cloud puts a common on Kodiax. Solo "clears the mean" for Rattlestake and Balloom do not hold in the package. Cinislug at power 12, and Cinislug's 1v1 at power 10, run hotter than a common should. Counting Def stages does not turn Bug Payoff on.

What could be better. Score the signature by the damage it deals on this body, not by a generic per-AP price, so AP Reserve and Fork Split stop looking like a plan they cannot press. Give the joint robin the same weight as the solo ladder before a power number is locked. Balloom still needs a survival tool that is not "more AOE power." Deghoul should be watched after this package, not buffed in the same pass. The Zipped Strikes card should say 20%, matching the row.

## Questions only Cronus can answer

1. Is the uncommon stop Kodiax (54.2%), or the contaminated uncommon mean (39.4%)? Default: Kodiax. That is why Zipped Strikes goes to power 22 and Forkrook gets both the HP shift and Vector Shot. Power 17 alone would stop at 40.0%. Blocks the power and the pair.
2. May a 0 AP Legendary deal damage, given one action per turn? Default: yes, AP Reserve power 40, category DamagingRanged, bank kept. The empty turn is the bug. Do not chase power 48 to save the joint rate. Blocks the move edit.
3. Balloom's cloud clears 2v2 and misses 1v1. Ship the cloud only, or also move 12 HP into Melee Def? Default: cloud only. The stat shift helps solo 1v1 and, in the joint robin, drops Deghoul to 24.6% while Balloom reaches 31.6%. Blocks the asset edit.
4. Cinislug's 2v2 joint rate at Cinder Burst power 10 is 35.8%, and the 1v1 solo is 56.8%. Ship it? Default: yes. Power 8 is never pressed, so there is no gentler step that changes the mix. Blocks the AP edit.
5. Is one starter per team the format for this table? Default: keep judging the two-copy mirror. One-starter, with Kodiax as the partner, did not flip a recommendation. Blocks nothing in this package.
6. Bug Payoff at 1 debuff, or leave the threshold at 2? Default: 1. Stages-as-debuffs is 46.2% against 45.8% and is not the fix. Blocks the condition edit.
7. Deghoul falls from 40.9% to 30.0% in the package. Pay that back now? Default: no. Do not give Deghoul a new button in this pass, and do not nerf anyone. Blocks a follow-up buff.

## Check

The check re-reads the snapshot and re-runs the fixed sim at seed 20261028, 48 trials.

**[TALLY]** 46 PASS, 0 FAIL, 46 claims.
