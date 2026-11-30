Superseded 2026-10-31: Signature is the only chemistry mode. The four pair overrides are removed. Legacy chemistry is gone. Prime and Surge stay off.
# HP_SURVIVABILITY_V1

**PROPOSAL.** Balance round on max HP, durability, and time-to-kill. No numbers in this file were typed by hand. `hp_survivability_v1_sim.py` wrote them. `hp_survivability_v1_check.py` re-checks the current engine and the tagged figures.

Source of truth: the attached snapshot `chainbound_combat_snapshot_slim_20261030_2339` (local tree, 2026-10-30 ~23:39 CDT). Prior sims in the round19 and round22 zips were used only as a formula check. The live damage factor is 1 and STAB is off, which those sims already assumed. This sim adds the mitigation floor, the +1 inside the multipliers, per-hit accuracy, and crit.

## (a) Headline

The other agent's sentence is not true for a median body. Mid and late damaging moves, bare (no inscription, neutral chemistry, no crit, STAB off, roll 0.925), do not one-shot and do not KO by turn 2: n=38 one-shot 0.0% by turn 2 0.0% median turn 3.0. Early-tier moves on that body are slower: n=43 one-shot 0.0% by turn 2 0.0% median turn 4. A potency inscription moves mid+late to n=38 one-shot 2.6% by turn 2 28.9% median turn 3.0. The loaded package (potency, chemistry advantage 1.2, expected crit, accuracy) is the first place the sentence shows up: n=38 one-shot 2.6% by turn 2 60.5% median turn 2.0. A high roll with no crit, still on the median body: n=38 one-shot 0.0% by turn 2 10.5% median turn 3.0. A guaranteed crit at roll 1.0: n=38 one-shot 7.9% by turn 2 68.4% median turn 2.0, one-shots among those moves: 3. Cronus's taper, applied as its median +33.3% HP, moves bare mid+late to n=38 one-shot 0.0% by turn 2 0.0% median turn 4.0. Rare 2 AP goes from median turn 3 to 4. That is a one-turn slowdown of a fight that was already in a 3–4 turn band, not a rescue from one-shots.

Stars do not change HP or damage. Cycle rebirth does, and only a little: +5% of base HP per Cycle, +1 to each combat stat per Cycle. The damage formula's level term in the comment is not what the code runs. `progressionDamageFactor` is 1. [HP-FORMULA] [HP-STARS] [HP-CYCLE]

Recommended target, as a proposal: leave the median where it is. Rare 2 AP already takes 3 turns there. Do not ship the 36→28 taper as a global time-to-kill fix, and do not cut the damage factor. The sentence is real only for a loaded hit and for a high attack into a low defense. Those are in (b) and (f).

## (b) Does "one-shot or two turns" hold?

### Where max HP comes from

Effective MaxHP is base + IV + Cycle auto + Cycle pick + passive DUR flat. Stages do not touch HP. [HP-EFFECTIVE]

| Piece | Rule | Scales with a base-HP multiplier? |
|---|---|---|
| Species base | `SpeciesDefinitionSO.baseMaxHP` on the asset. There is no species-stat CSV. | This is the number to edit. |
| IV | −5 to +5 flat, not a percent. [HP-IV] | No. A +5 IV is a smaller share of a larger base. |
| Cycle auto | `round(base × 0.05 × rebirth)`. Flat HP auto is 0. Rebirth 0–5. [HP-CYCLE] | Yes, because it is a percent of base. |
| Cycle pick | `round(base × 0.05 × points)`. One point per Cycle, six stats. [HP-CYCLE] | Yes. |
| Stars | `GetStatScaleMultiplier` returns 1. Stars only break initiative ties. [HP-STARS] | No star curve exists. |
| Passive DUR | `round(baseMaxHP × clamped %)`, cap 50% of base, sections 8.1-a through 8.1-e. [HP-DUR] | Yes. It keys off base, not off the post-Cycle total. |
| Battle ruleset | `ApplyStatMutator` after the total. | Only if that mutator is a percent. Default path is the total above. |

Playable non-boss species: 17. Bosses excluded: Cofi Lootwak. Ghost is HP 0 and is a placeholder, not a boss and not in the taper. [HP-BOSS] [HP-GHOST]

Median Cycle 0 body used for the move curve: HP 124, melee 58/52, ranged 54/48. Offense and defense are both the median of the playable roster, so the ratio is not a glass cannon.

### Damage formula that was actually run

`floor` of: `((round(power × powerMult) × atk/def × progressionDamageFactor × roll) + 1) × STAB × chemistry × crit × preMitigation`, then × `(1 − mitigation)`, then raised to the mitigation floor `power × atk/def × factor × 0.10` if that is higher, then × final multiplier. Minimum 1. [HP-FORMULA]

Live defaults: factor 1.0, STAB off, roll uniform 0.85–1.00 (tables use the mean 0.925), crit chance 6.25% and crit damage 1.5, chemistry 1.2 / 0.8, AP +2 at the start of the turn from 0, cap 10. [HP-AP] [HP-CRIT]

The comment on `CalculateDamage` still says `(Level + 37) / 100`. At level 50 that factor is 0.87. At level 100 it is 1.37. The code does not do that. A report that followed the comment would mis-state late damage. This round uses the code.

A cast can happen more than once in a turn when AP remains. A 2 AP move is one cast per turn if it is spent immediately. A 4 AP move first lands on turn 2 and again on turn 4. A 5 AP move first lands on turn 3. "Within 2 turns" means the KO cast's turn is 1 or 2. A one-shot is one cast, which for a 4 AP move is still turn 2.

### Move curve, Cycle 0, bare

| Rarity | AP | n | Median power | One-shot | KO by turn 2 | Median turn | Median casts |
|---|---:|---:|---:|---:|---:|---:|---:|
| Common | 1 | 1 | 16 | 0.0% | 0.0% | 4 | 8 |
| Common | 2 | 20 | 22 | 0.0% | 0.0% | 4 | 4 |
| Common | 3 | 7 | 17 | 0.0% | 0.0% | 6 | 4 |
| Uncommon | 2 | 7 | 34 | 0.0% | 0.0% | 4 | 4 |
| Uncommon | 3 | 3 | 11 | 0.0% | 0.0% | 8 | 5 |
| Uncommon | 4 | 5 | 72 | 0.0% | 0.0% | 4 | 2 |
| Rare | 1 | 2 | 24.5 | 0.0% | 0.0% | 3 | 5 |
| Rare | 2 | 8 | 46 | 0.0% | 0.0% | 3 | 3 |
| Rare | 3 | 6 | 51 | 0.0% | 0.0% | 5 | 3 |
| Epic | 2 | 7 | 52 | 0.0% | 0.0% | 3 | 3 |
| Epic | 3 | 1 | 50 | 0.0% | 0.0% | 5 | 3 |
| Legendary | 2 | 4 | 54 | 0.0% | 0.0% | 3 | 3 |
| Legendary | 3 | 3 | 80 | 0.0% | 0.0% | 3 | 2 |
| Legendary | 4 | 2 | 39 | 0.0% | 0.0% | 6 | 3 |
| Mythic | 2 | 2 | 58 | 0.0% | 0.0% | 3 | 3 |
| Mythic | 3 | 2 | 36 | 0.0% | 0.0% | 5 | 3 |
| Mythic | 4 | 1 | 100 | 0.0% | 0.0% | 5 | 2 |

All damaging non-boss moves on that body: n=81 one-shot 0.0% by turn 2 0.0% median turn 4.

### Same moves with modifiers, and at later Cycles

Potency is the midpoint of the inscription band for that rarity (Overclock 6.5% through Critical Mass 25%; Mythic uses Glass Overclock 30%). Loaded adds chemistry advantage and the expected crit, and misses at the move's accuracy. Def +2 is a stage multiplier of 2 on the matching defense. Walls are 40% and 60% mitigation with the 10% floor still applied.

| Board | Package | Mid+late |
|---|---|---|
| Cycle 0 | bare | n=38 one-shot 0.0% by turn 2 0.0% median turn 3.0 |
| Cycle 0 | potency | n=38 one-shot 2.6% by turn 2 28.9% median turn 3.0 |
| Cycle 0 | loaded | n=38 one-shot 2.6% by turn 2 60.5% median turn 2.0 |
| Cycle 0 | defender Def +2 | n=38 one-shot 0.0% by turn 2 0.0% median turn 6.0 |
| Cycle 0 | 40% wall | n=38 one-shot 0.0% by turn 2 0.0% median turn 5.0 |
| Cycle 0 | 60% wall | n=38 one-shot 0.0% by turn 2 0.0% median turn 7.0 |
| Cycle 2, auto only | bare | n=38 one-shot 0.0% by turn 2 0.0% median turn 3.0 |
| Cycle 2, auto only | potency | n=38 one-shot 0.0% by turn 2 15.8% median turn 3.0 |
| Cycle 2, auto only | loaded | n=38 one-shot 2.6% by turn 2 36.8% median turn 3.0 |
| Cycle 2, auto only | defender Def +2 | n=38 one-shot 0.0% by turn 2 0.0% median turn 6.0 |
| Cycle 2, auto only | 40% wall | n=38 one-shot 0.0% by turn 2 0.0% median turn 5.0 |
| Cycle 2, auto only | 60% wall | n=38 one-shot 0.0% by turn 2 0.0% median turn 8.0 |
| Cycle 5, auto only | bare | n=38 one-shot 0.0% by turn 2 0.0% median turn 4.0 |
| Cycle 5, auto only | potency | n=38 one-shot 0.0% by turn 2 2.6% median turn 3.0 |
| Cycle 5, auto only | loaded | n=38 one-shot 2.6% by turn 2 18.4% median turn 3.0 |
| Cycle 5, auto only | defender Def +2 | n=38 one-shot 0.0% by turn 2 0.0% median turn 7.0 |
| Cycle 5, auto only | 40% wall | n=38 one-shot 0.0% by turn 2 0.0% median turn 6.0 |
| Cycle 5, auto only | 60% wall | n=38 one-shot 0.0% by turn 2 0.0% median turn 9.0 |
| Cycle 5, attacker +5 picks and +5 IV on the attack stat, defender HP is auto only | bare | n=38 one-shot 0.0% by turn 2 0.0% median turn 3.0 |
| Cycle 5, attacker +5 picks and +5 IV on the attack stat, defender HP is auto only | potency | n=38 one-shot 2.6% by turn 2 18.4% median turn 3.0 |
| Cycle 5, attacker +5 picks and +5 IV on the attack stat, defender HP is auto only | loaded | n=38 one-shot 2.6% by turn 2 36.8% median turn 3.0 |
| Cycle 5, attacker +5 picks and +5 IV on the attack stat, defender HP is auto only | defender Def +2 | n=38 one-shot 0.0% by turn 2 0.0% median turn 6.0 |
| Cycle 5, attacker +5 picks and +5 IV on the attack stat, defender HP is auto only | 40% wall | n=38 one-shot 0.0% by turn 2 0.0% median turn 5.0 |
| Cycle 5, attacker +5 picks and +5 IV on the attack stat, defender HP is auto only | 60% wall | n=38 one-shot 0.0% by turn 2 0.0% median turn 8.0 |
| Cycle 5, defender +5 def picks, +5 def IV, +5 HP picks | bare | n=38 one-shot 0.0% by turn 2 0.0% median turn 5.0 |
| Cycle 5, defender +5 def picks, +5 def IV, +5 HP picks | potency | n=38 one-shot 0.0% by turn 2 0.0% median turn 5.0 |
| Cycle 5, defender +5 def picks, +5 def IV, +5 HP picks | loaded | n=38 one-shot 0.0% by turn 2 0.0% median turn 4.0 |
| Cycle 5, defender +5 def picks, +5 def IV, +5 HP picks | defender Def +2 | n=38 one-shot 0.0% by turn 2 0.0% median turn 10.0 |
| Cycle 5, defender +5 def picks, +5 def IV, +5 HP picks | 40% wall | n=38 one-shot 0.0% by turn 2 0.0% median turn 8.0 |
| Cycle 5, defender +5 def picks, +5 def IV, +5 HP picks | 60% wall | n=38 one-shot 0.0% by turn 2 0.0% median turn 12 |

Resisted chemistry (0.8) at Cycle 0, mid+late, bare power: n=38 one-shot 0.0% by turn 2 0.0% median turn 4.0.

Lopsided board, Cycle 0: HP at the 25th percentile (110), attack at the 75th (melee 70, ranged 65), defense at the 25th (melee 42, ranged 42). Bare mid+late: n=38 one-shot 7.9% by turn 2 65.8% median turn 2.0. Loaded: n=38 one-shot 39.5% by turn 2 81.6% median turn 2.0. This is the matchup the sentence is about. A strong attacker into a frail defender, bare, still has median turn 2, and 65.8% of mid+late moves finish by turn 2. Loaded, that share is 81.6%.

Reading. On a median body the bare hit is a three-turn kill for mid and late 2 AP moves, and a four-turn kill for Common 2 AP. One-shots are absent until a crit on a very large power, and even a guaranteed crit at roll 1.0 does not make one-shots the usual case. Potency alone does not flip the median. Potency plus advantage chemistry does: it shaves the median from 3 turns to 2. That is one turn, which is what a 1.2 chemistry and a ~15% inscription should do. The other report's missing modifiers hid this, and they also were not required for a false one-shot claim. Def +2 and a real wall are what stretch a fight. A 40% wall is softer than its label whenever the 10% damage floor binds.

Cycle growth does not create a late-game kill spike. HP grows by 5% of base per Cycle. Attack grows by +1. By Cycle 5 with no picks, bare mid+late median turn is 4, slower than Cycle 0, because the HP percent outruns the +1 attack. A damage-invested attacker (picks and IV in the attack stat, defender on auto HP only) is back at median turn 3. "Mid-to-late" here is move rarity, not level. There is no level term in the damage that ships.

### Species button vs itself

Each species uses the best damaging move in its pool for its role (flagship gets a small tie break). Damage is that body into its own defense and HP. Bare, Cycle 0.

| Species | HP | Button | Rarity | AP | Power | Cast / HP | Turn | One-shot | Turn after taper | Turn loaded, before | Turn loaded, after |
|---|---:|---|---|---:|---:|---:|---:|---|---:|---:|---:|
| Balloom | 130 | `gas_bump` | Common | 2 | 36 | 52% | 2 | no | 3 | 2 | 3 |
| Blockwyrm | 168 | `bulwark_blow` | Epic | 3 | 50 | 28% | 6 | no | 8 | 5 | 6 |
| Cinislug | 134 | `cinder_burst` | Common | 3 | 15 | 47% | 5 | no | 5 | 3 | 5 |
| Crackett | 112 | `seam_cut` | Rare | 2 | 46 | 71% | 2 | no | 2 | 2 | 2 |
| Deghoul | 106 | `gas_bump` | Common | 2 | 36 | 63% | 2 | no | 3 | 2 | 2 |
| Forkrook | 104 | `fork_split` | Legendary | 4 | 56 | 78% | 4 | no | 4 | 2 | 4 |
| Gilarime | 161 | `cryo_ray` | Legendary | 3 | 80 | 50% | 3 | no | 5 | 3 | 3 |
| Hopoch | 120 | `yield_spike` | Legendary | 2 | 56 | 54% | 2 | no | 3 | 2 | 2 |
| Humpacked | 128 | `lean_hit` | Rare | 1 | 25 | 9% | 6 | no | 8 | 4 | 6 |
| Keyper | 102 | `cipher_shot` | Uncommon | 2 | 40 | 53% | 2 | no | 3 | 2 | 2 |
| Kitsauto | 139 | `refined_striker` | Uncommon | 2 | 40 | 38% | 3 | no | 4 | 3 | 3 |
| Kodiax | 124 | `ore_strike` | Rare | 2 | 47 | 48% | 3 | no | 3 | 2 | 3 |
| Kreechank | 124 | `bug_payoff` | Epic | 2 | 52 | 48% | 3 | no | 3 | 2 | 2 |
| Marrowhead | 108 | `partition_shot` | Rare | 2 | 47 | 72% | 2 | no | 2 | 2 | 2 |
| Minefolk | 124 | `deep_reap` | Legendary | 2 | 58 | 65% | 2 | no | 3 | 2 | 2 |
| Rattlestake | 110 | `baseline_shot` | Common | 2 | 26 | 24% | 5 | no | 6 | 4 | 5 |
| Validape | 156 | `hammer_sync` | Legendary | 3 | 80 | 56% | 3 | no | 5 | 3 | 3 |

Self-KO by one cast: 0 of 17. Self-KO by turn 2: 7 before the taper, 2 after. Buttons that remove at least half of their own HP in one cast: 10. At least 60%: 5. Crackett and Marrowhead stay at 2 turns after the taper because one cast is still over half their new HP. On the bare cast, Hopoch, Minefolk, Balloom, Deghoul, and Keyper move to 3. With the loaded package, Minefolk, Hopoch, Keyper, and Deghoul go back to 2. Balloom stays at 3. Blockwyrm was never on this line.

## (c) The taper, per species

Default reading: `bonus% = 36 − 8 × (HP − HPmin) / (HPmax − HPmin)`, then `newBase = round(base × (1 + bonus/100))`. HPmin 102 (keyper), HPmax 168 (blockwyrm). Cofi and Ghost are out. Starters are in. They are not bosses.

Apply the multiplier to `baseMaxHP` on the species asset. Cycle auto, Cycle pick, and DUR all key off that base, so the bonus stays the same percent at every Cycle, apart from the flat IV. Multiplying only the finished Effective MaxHP would also scale the IV and would desync DUR, which uses base. Do not add a second runtime multiplier on top of a base edit.

Rank variant: same 36→28, linear in average rank index, ties share a rank. It is in the last columns.

| Species | Rarity | Starter | Role | Base HP | % | New base | Δ | Rank | New rank | Rank-taper % | Rank-taper HP | Cycle 0 old | Cycle 2 old | Cycle 5 old | Cycle 5 +5 HP picks old | Cycle 5 new base |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Keyper | Common | no | Disrupt | 102 | 36.00 | 139 | 37 | 17 | 17 | 36.00 | 139 | 102 | 112 | 128 | 154 | 174 |
| Forkrook | Uncommon | no | RangedStriker | 104 | 35.76 | 141 | 37 | 16 | 16 | 35.50 | 141 | 104 | 114 | 130 | 156 | 176 |
| Deghoul | Common | no | Disrupt | 106 | 35.52 | 144 | 38 | 15 | 15 | 35.00 | 143 | 106 | 117 | 133 | 160 | 180 |
| Marrowhead | Uncommon | no | RangedStriker | 108 | 35.27 | 146 | 38 | 14 | 14 | 34.50 | 145 | 108 | 119 | 135 | 162 | 182 |
| Rattlestake | Common | no | Support | 110 | 35.03 | 149 | 39 | 13 | 13 | 34.00 | 147 | 110 | 121 | 138 | 166 | 186 |
| Crackett | Epic | no | MeleeStriker | 112 | 34.79 | 151 | 39 | 12 | 12 | 33.50 | 150 | 112 | 123 | 140 | 168 | 189 |
| Hopoch | Rare | no | MeleeStriker | 120 | 33.82 | 161 | 41 | 11 | 11 | 33.00 | 160 | 120 | 132 | 150 | 180 | 201 |
| Kodiax | Uncommon | no | MeleeStriker | 124 | 33.33 | 165 | 41 | 8 | 8 | 32.00 | 164 | 124 | 136 | 155 | 186 | 206 |
| Kreechank | Common | no | Unspecified | 124 | 33.33 | 165 | 41 | 9 | 9 | 32.00 | 164 | 124 | 136 | 155 | 186 | 206 |
| Minefolk | Rare | no | RangedStriker | 124 | 33.33 | 165 | 41 | 10 | 10 | 32.00 | 164 | 124 | 136 | 155 | 186 | 206 |
| Humpacked | Uncommon | no | MeleeGuard | 128 | 32.85 | 170 | 42 | 7 | 7 | 31.00 | 168 | 128 | 141 | 160 | 192 | 212 |
| Balloom | Common | no | Disrupt | 130 | 32.61 | 172 | 42 | 6 | 6 | 30.50 | 170 | 130 | 143 | 162 | 194 | 215 |
| Cinislug | Common | no | Unspecified | 134 | 32.12 | 177 | 43 | 5 | 5 | 30.00 | 174 | 134 | 147 | 168 | 202 | 221 |
| Kitsauto | Common | yes | Speed | 139 | 31.52 | 183 | 44 | 4 | 4 | 29.50 | 180 | 139 | 153 | 174 | 209 | 229 |
| Validape | Common | yes | Support | 156 | 29.45 | 202 | 46 | 3 | 3 | 29.00 | 201 | 156 | 172 | 195 | 234 | 253 |
| Gilarime | Common | yes | RangedGuard | 161 | 28.85 | 207 | 46 | 2 | 2 | 28.50 | 207 | 161 | 177 | 201 | 241 | 259 |
| Blockwyrm | Legendary | no | MeleeGuard | 168 | 28.00 | 215 | 47 | 1 | 1 | 28.00 | 215 | 168 | 185 | 210 | 252 | 269 |

Largest absolute HP gap between the value taper and the rank taper: 3 points. Old adjacent gaps run 0–17 (median 3). New gaps run 0–19 (median 3.5). Rank order does not flip under the value taper except where rounding ties two species. The rank taper is not a different design. Use the value formula.

Bosses, not scaled:

- Cofi Lootwak (`cofi_lootwak`) base HP 168. Story boss. Uncatchable via encounter capturePolicy Disabled. BST exception 394 including HP (wall soak). Kit is exclusive; Utility AI + Bean Sip recharge 2 yields sip-then-beam ca

## (d) After the change

Target band this round suggests: Rare 2 AP takes 3 or 4 turns on the Cycle 0 median body. Common 2 AP can stay faster than that only if it is clearly weaker than Rare. A 4 AP move may KO in two casts (turn 4), not on the first cast.

| Package on Cycle 0 median HP | Mid+late by turn 2 | Rare 2 AP median turn | Legendary 2 AP median turn | Common 2 AP median turn |
|---|---:|---:|---:|---:|
| Current | 0.0% | 3 | 3 | 4 |
| Current + potency | 28.9% | 3 | 2 | 4 |
| Current loaded | 60.5% | 2 | 2 | 3.5 |
| Taper at its median +33.3% HP | 0.0% | 4 | 3 | 5.5 |
| Flat +32% HP | 0.0% | 4 | 3 | 5.5 |
| +25% HP | 0.0% | 4 | 3 | 5 |
| +40% HP | 0.0% | 4 | 3.5 | 5.5 |
| +50% HP | 0.0% | 4 | 4 | 6 |
| +100% HP | 0.0% | 6 | 5 | 8 |

Read the table against a 3–4 turn band. Current Rare 2 AP is already at 3. The taper, the flat +32%, and +25% all move it to 4, which is the slow edge of that band, and they push Common 2 AP from 4 to 5.5. +100% HP and a damage cut to 0.50 leave the band entirely. None of these rows are a rescue from one-shots, because the one-shot rate on this body is already zero.

Named bodies, median offense into that body's defense, bare:

| Body | Old HP | New HP | Mid+late by turn 2, before | After | Rare 2 AP turn, before | After |
|---|---:|---:|---:|---:|---:|---:|
| Balloom | 130 | 172 | 60.5% | 13.2% | 2 | 3 |
| Blockwyrm | 168 | 215 | 0.0% | 0.0% | 6 | 7.5 |
| Hopoch | 120 | 161 | 0.0% | 0.0% | 3 | 4 |
| Humpacked | 128 | 170 | 0.0% | 0.0% | 4 | 5 |
| Keyper | 102 | 139 | 50.0% | 13.2% | 2.5 | 3 |
| Kitsauto | 139 | 183 | 0.0% | 0.0% | 3 | 4 |
| Kreechank | 124 | 165 | 31.6% | 5.3% | 2.5 | 3.5 |

Low defense is where mid+late hits already land inside two turns. Balloom's bare mid+late "by turn 2" rate falls from 60.5% to 13.2%. Keyper falls from 50.0% to 13.2%. Blockwyrm's Rare 2 AP turn goes from 6 to 7.5, which is a stall getting longer. The taper spends its biggest absolute HP on the bodies that were not dying fast, and its biggest percent on the frail bodies, where it does buy about one turn.

## (e) What the taper breaks or inflates

Percent-of-max-HP effects scale with the new total. Their ticks-to-empty do not change. Flat effects get weaker per point of HP. The fight getting longer is what changes their value, not the percent itself.

| Effect | Percent | Chip on median HP now | Chip after median taper | Ticks to empty from full |
|---|---:|---:|---:|---:|
| kindled | 6.00% | 7 | 9 | 17 |
| leak | 10.00% | 12 | 16 | 10 |
| drip | 6.00% | 7 | 9 | 17 |
| cascade | 25.00% | 31 | 41 | 4 |
| shattered_current | 8.00% | 9 | 13 | n/a, percent of current |
| rugged_t1 | 6.25% | 7 | 10 | 16 |
| signature_burn_t1 | 6.00% | 7 | 9 | 17 |
| signature_burn_t2 | 12.00% | 14 | 19 | 9 |

Kindled is 6% at end of turn in `StatusProcessor` (the signature Burn tiers are 6% and 12% when that chemistry mode is on). Leak is 10% of the actor's max HP when their side acts. Drip heals 6%. Cascade Failure is 25%. Shattered chips 8% of current HP, so it does not scale the same way as a max-HP tick. [HP-PCT]

On the median body the taper adds about one turn (Rare 2 AP, 3 to 4). That is one extra Kindled tick and one extra Leak action, not a new stall game. A damage cut to 0.67 would add more. Do not retune those percents in the same change as the status streamline. They already move when HP moves, and the streamline is in progress.

DUR passives (Spare Heart through Titan Heart, +5–8% up to +25–33%, cap 50% of base) scale with the new base. A Titan Heart on an already tapered body is a second multiplier. That stacks. If the goal is a controlled TTK, do not leave a 33% max-HP inscription on top of a 30% species buff without looking at it. [HP-DUR]

Walls and Def stages already create turns on the median body. A bare mid+late hit into Def +2 has median turn 6. A 60% wall has median turn 7. Patience ramps Melee Def +1 at each end step, cap 6, and heals 5% max HP on a turn with no damaging move. Immutable Ledger cuts the first hit of the turn by 20% and grants +1 AP. [HP-PASSIVE] The soak table ignores that ramp. The 1v1 duel does not. Hopoch's self-fight is the tell: the deterministic button is a 2-turn kill, and the duel, with Patience ticking, is longer, and it gets longer again after the HP bump. Stretching HP makes the ramp worth more stages before the KO. Blockwyrm's Ledger refunds AP into a fight that was already the long one.

A 60% melee wall gets stronger in turns-survived when the pool is also larger, because the unblocked 40% is a smaller share of the new HP, and the 10% floor still leaves a chip. Threshold Guard's barrier is 15–25% of max HP, so its absolute size grows with the taper. On the median body a Rare 2 AP already takes 3 turns, so a 2 AP wall can be up before the KO. On Crackett's own button the KO is turn 2, so the wall and the second hit arrive together and speed decides it.

Bot and AP denial matter when they push a cast across a turn boundary. A 2 AP move that fires every turn loses nothing to a 1 AP drain. A 3 AP or 4 AP move slips a turn. On the median body a 4 AP move is not a one-shot. Legendary 4 AP median turn is in the rarity table, and it is not turn 2. The design rule already holds there: the heavy is not an automatic win against two 2 AP hits. The taper does not change that relationship much. It does make a drained 3 AP cast miss a slightly longer window. Leave Bot's numbers alone until a real length change exists.

Capture uses the remaining HP ratio, not absolute HP. At half HP the probability is 33.8% at base rate 45, before and after. [HP-CAPTURE] After one bare cast of `ore_strike` into the median body, the remaining ratio is 60% now (catch 31.4%) and 70% after the median taper (catch 29.2%). The formula does not need a retune. A one-hit catch gets slightly worse because more HP is left. KO captures stay at 100%.

PvP vs PvE. Both wild and player species take the taper, so a mirror only lengthens by about the one turn in the tables. Cofi is excluded. Player HP goes up, Cofi's 168 does not, and player damage is unchanged, so the boss becomes easier to survive and the same speed to kill. That is the sharp PvE miss. DEC-BEAM kept the long Cofi fight. A player-only HP bump shortens the felt danger of that fight.

Species balance. Low HP gets +36%, high HP gets +28%, so the relative gap shrinks slightly and the absolute gap grows. Glass bodies gain more soak than walls. That is a small nudge toward the bottom of the HP list, not a fix for the SPECIES_BALANCE_V1 win-rate hole. Humpacked and Rattlestake are losing because their buttons are weak, not because 128 and 110 HP are a few points short of 168.

Bounded 2v2, 24 trials, seed 20261031, two actives, no bench, one button each, chemistry multiplier only (reaction statuses such as Rugged are not applied), Patience / Ledger / Firewall if they are in the pool. This is a soak test of the taper, not a replacement for the species-balance sim.

| Match | Team A | Team B | A win rate before | After | Median length before | After | First KO before | After |
|---|---|---|---:|---:|---:|---:|---:|---:|
| top_vs_bottom | hopoch, kitsauto | humpacked, rattlestake | 100.0% | 100.0% | 3 | 4 | 2 | 2 |
| wall_vs_striker | blockwyrm, gilarime | crackett, marrowhead | 100.0% | 100.0% | 2 | 3 | 2 | 2 |
| glass_vs_drain | balloom, deghoul | keyper, cinislug | 41.7% | 20.8% | 4.5 | 5 | 2 | 2 |
| starter_vs_mid | validape, minefolk | kodiax, forkrook | 100.0% | 100.0% | 3 | 3 | 2 | 2 |

1v1 self-fights, 12 trials, same button, median length:

| Species | Button | Turns before | Turns after |
|---|---|---:|---:|
| balloom | `gas_bump` | 2 | 3 |
| blockwyrm | `bulwark_blow` | 6 | 7 |
| cinislug | `cinder_burst` | 3 | 5 |
| crackett | `seam_cut` | 2 | 2 |
| deghoul | `gas_bump` | 2 | 3 |
| forkrook | `fork_split` | 4 | 4 |
| gilarime | `cryo_ray` | 3 | 5 |
| hopoch | `yield_spike` | 3 | 6 |
| humpacked | `lean_hit` | 5 | 7 |
| keyper | `cipher_shot` | 2 | 3 |
| kitsauto | `refined_striker` | 3 | 4 |
| kodiax | `ore_strike` | 3 | 3 |
| kreechank | `bug_payoff` | 3 | 3 |
| marrowhead | `partition_shot` | 2 | 2 |
| minefolk | `deep_reap` | 2 | 3 |
| rattlestake | `baseline_shot` | 5 | 6 |
| validape | `hammer_sync` | 3 | 5 |

The lopsided teams stay at 100%. Length grows by about one turn, and the first KO stays on turn 2 in every scripted match. The close match, Balloom and Deghoul against Keyper and Cinislug, is the one the taper moves: Keyper receives the largest percent, so the glass side's win rate drops. Patience is why some 1v1 lengths jump by more than the soak table. Hopoch's duel includes the Def ramp. The soak table does not.

## (f) Alternatives

Same Cycle 0 median body, bare unless noted.

| Alternative | Mid+late by turn 2 | Rare 2 AP median turn | Legendary 2 AP median turn | Common 2 AP median turn |
|---|---:|---:|---:|---:|
| Current | 0.0% | 3 | 3 | 4 |
| Value taper 36→28 at its median HP | 0.0% | 4 | 3 | 5.5 |
| Damage ×0.85 | 0.0% | 4 | 3 | 5 |
| Damage ×0.75 | 0.0% | 4 | 3.5 | 5.5 |
| Damage ×0.67 | 0.0% | 4 | 4 | 6 |
| Damage ×0.55 | 0.0% | 5 | 4 | 7.5 |
| Damage ×0.50 | 0.0% | 6 | 5 | 8 |
| Def ×1.15 | 0.0% | 3 | n/a | 5 |
| Def ×1.25 | 0.0% | 4 | n/a | 5 |
| Per-hit cap 45% of max HP | 0.0% | 3 | 3 | n/a |
| Median taper + 45% cap | 0.0% | 4 | 3 | n/a |
| Per-hit cap 40% | 0.0% | 3 | 3 | n/a |

A flatter late-move curve, meaning a damage cut only on Epic and above, does not touch the median Rare 2 AP row. That row is already at 3 turns. Cutting it would miss the actual outliers, which are high attack/defense ratios, not a Rare power that is secretly a one-shot.

Def ×1.15 leaves Rare 2 AP at 3 turns and slows Common. Def ×1.25 moves Rare to 4 and buffs guards, which stacks with Patience. It is a wall buff, not a time-to-kill fix.

A 45% per-hit cap does not move the median Rare or Legendary 2 AP row. Those casts are already under 45% of the median pool. It would bind on the self-buttons that remove 60–70% of their own HP (Crackett, Marrowhead, and a loaded Fork Split). A 40% cap is the same story on this median. The cap is the only tested lever that hits the lopsided kill and leaves the median band alone.

**Recommendation: change neither the damage factor nor every species' HP.** The median fight is already the 3–4 turn band the taper was supposed to create. Shipping the taper slows that band by a turn, lengthens Blockwyrm, makes Cofi relatively easier, and still leaves Crackett and Marrowhead on a 2-turn self-KO.

Why not the taper. It is linear in base HP, so the largest absolute grant goes to the highest HP, which is the body that already takes 6 turns to fall to its own button. The percent is largest at the bottom, and that part does work: Keyper and Balloom drop out of the "most mid+late moves kill by turn 2" bucket. It is not enough for a cast that is already ~70% of HP. A +35% pool turns 71% into about 53%, which is still two hits and still turn 2 for a 2 AP move.

Why not a 0.67 damage cut. Rare 2 AP would go from 3 turns to 4, and Common 2 AP from 4 toward 6. That leaves the target band on the slow side and makes the wall species a stall. It also does not aim at the glass ratio.

What to do if the glass mirrors are the thing that felt like one-shots. Prefer a 45% cap on one hit's share of max HP, after mitigation, or a targeted HP edit on the two or three bodies whose button exceeds 60% of their own HP, sized so that cast falls under 50%. Do not taper the roster to get there. Do not turn STAB on. Chemistry at 1.2 is a decided rule and should keep shaving about one turn off a bare hit. That loaded median of 2 turns is the modifier doing its job, not a broken curve.

## (g) Ranked backlog

All of these are **PROPOSAL**. Sequence them after the in-progress status streamline (do not edit Kindled, Leak, Rugged, or Drip percents here) and beside rarity v2 only where a species asset is not already dirty. Learn-pool rarity tiers are a hard constraint. None of these rows add or move a move.

| # | Action | Impact | Effort | Files | Test |
|---|---|---|---|---|---|
| 1 | Do not change `progressionDamageFactor` and do not apply the 36→28 taper. Median Rare 2 AP is already turn 3. | Avoids slowing a healthy band and avoids making Cofi easier. | S | No species CSV. No asset edit. | `Rare2AP_MedianTurn_Stays3` on the Cycle 0 median body in this sim. |
| 2 | Delete or rewrite the `(Level + 37) / 100` comment on `CalculateDamage` so the next report uses the factor that ships. | Stops a false late-game curve. | S | `DamageCalculator.cs` summary comment above `CalculateDamage`. | Comment does not contain `Level + 37`. |
| 3 | Only if the glass mirrors are the problem: cap one hit at 45% of the defender's max HP, after mitigation. Grind Tax is three hits, so check the boss separately. Do not also taper HP. | Binds on a 70% self-cast and does not move median Rare 2 AP, which is already under 45%. | M | `DamageCalculator.CalculateDamageDetailed` after the mitigation floor. | `HitCap45_MedianRare2_Unchanged` and `CrackettSelfCast_DropsUnderHalf`. |
| 4 | If a HP pass is insisted on anyway, edit `baseMaxHP` with the value formula, skip Cofi and Ghost, and re-export the manifest. Expect Rare 2 AP to move 3→4 and Crackett's self-KO to stay at 2. | Documents the shape. Not the recommended row. | S | `Assets/Data/Combat/ChainlingSpecies/*.asset` `baseMaxHP`. There is no species-stat CSV. Then `AuthoritativeGameplayManifestExporter`. | `NonBossBaseHp_MatchesValueTaper` and `Cofi_BaseHp_Unchanged`. |
| 5 | Cap Patience's end-step Def ramp at +2 if any TTK stretch ships. The species-balance note already measured the uncapped ramp. | Stops a 4-turn fight from becoming a Def ×3. | S | `patience_passive` utility `ChangeStage` cap in `Moves.csv`, then the imported move asset. CSV first. | `Patience_StageCap_Is2`. |
| 6 | Re-sim Bot denial (Thread Lock, the skim that is still legal) after the damage scale, not before. | AP denial's value depends on which cast gets pushed. Doing it first tunes a two-turn game. | M | No data yet. Use `hp_survivability_v1_sim.py` duel with a forced AP skip. | `ThreadLock_Delays4AP_ByOneTurn` and a win-rate bound, not a new move. |
| 7 | Leave capture weights alone. The formula is a ratio. Revisit only if the damage scale makes one-hit catches rare and Cronus wants the old catch curve. | Avoids a fake HP coupling. | S | `CaptureRateCalculator.cs` only if a later pass says so. | `Capture_AtHalfHp_Unchanged` at base rate 45. |
| 8 | Leave percent DoTs alone until the streamline lands. Then re-measure Kindled and Leak ticks per fight under the new length. | A longer fight is a buff to 6% and 10% even if the percents stay. | S | No edit this round. `StatusProcessor` Kindled 0.06 and `CombatResolver.ApplyLeakedActionTax` 0.10. | `Kindled_Still6Percent_OfMax`. |
| 9 | DUR cap stays 50%. If species HP is ever raised, lower Titan Heart's band or the cap in the same pass so 33% does not stack on 30%. | Prevents a hidden second taper. | S | `Modifiers.csv` rows 8.1-a–8.1-e, then modifier assets. `MAX_PASSIVE_MAX_HP_BONUS_PERCENT`. | `DurCap_Still50_UntilHpPass`. |
| 10 | PvE boss check after any player-only durability. If HP is raised for non-bosses, either raise Cofi by the high end of the taper or accept a shorter boss. DEC-BEAM wanted the long fight. | Keeps the boss from getting easier by omission. | S | `CofiLootwak.asset` `baseMaxHP` only if the taper ships. Grind Tax stays boss-only. | `Cofi_Included_Or_ExplicitlyExempt`. |

## (h) What works, what does not, what could be better

Works. A bare mid or late 2 AP hit takes about three turns on a median body. Common takes about four. That is a curve, not a coin flip. STAB is an explicit off switch. Cycle HP is a percent of base, so a base edit would scale. Chemistry at 1.2 shaves about one turn and then stops. Walls and Def +2 are real extra turns. Species HP order is doing a job: Keyper is frail, Blockwyrm is not.

Does not work. The sentence "mid-to-late moves one-shot or kill in two turns" does not survive contact with the median body, with or without a potency inscription. It does survive a loaded hit, and it survives Crackett and Marrowhead hitting themselves. The taper treats those as the same problem as Blockwyrm's 168 HP. They are not. The damage comment still describes a level curve the code does not run. Stars do nothing to combat stats, so there is no early level, only a weaker move.

Could be better. Leave the median. If a glass mirror is actually miserable in play, cap that hit or raise that body. Do not hand every species 30% HP to fix two ratios. Do not cut all damage to fix a claim that was about modifiers and matchups.

## (i) Questions only Cronus can answer

| # | Question | Default if unanswered | What it blocks |
|---|---|---|---|
| Q1 | Is a 3-turn Rare 2 AP on the median body acceptable, given that it is already the live number? | Yes. Do not slow it. | Row 1. A "no" reopens the taper and the damage cut. |
| Q2 | Ship the 36→28 taper anyway, as a survivability pass rather than a time-to-kill fix? | No. | Row 4. A yes means Cofi's relative length and the glass-vs-drain win rate both move. |
| Q3 | Should Cofi stay exempt from any HP change? | Yes. If a HP pass happens anyway, raise Cofi by the same percent as the highest non-boss so the boss does not get easier. | Row 10. |
| Q4 | Are starters inside a future HP pass? | Yes. They are not bosses. Their net 460 stays a separate argument. | Who is in the taper table. |
| Q5 | Is STAB staying off? | Yes. Leave `enableStab` false. Turning it on is about a 1.2× damage buff on typed moves and would make this problem worse. | Do not "fix" TTK by enabling STAB. |
| Q6 | If fights get longer, cap Patience at Def +2? | Yes, in the same patch as any real TTK stretch. Not before. | Row 5. |
| Q7 | If the glass self-KOs are unacceptable, is a 45% per-hit cap allowed, or must the fix be HP on those bodies only? | Neither, until a playtest says the mirror feels wrong. If forced to pick, the cap, because it does not move the median. | Row 3. |
| Q8 | Should loaded modifiers (potency, advantage, Surging, Execute) be allowed to break the turn band? | They may shorten by about one turn. They may not return a bare three-turn fight to a one-shot. | How hard row 3 has to be. |

## Check ids

The check script prints PASS or FAIL per id. This draft's tally line is replaced when the check runs.

- [HP-FORMULA] live factor 1, STAB off, +1 inside the multipliers, floor 10%, roll 0.85–1.
- [HP-STARS] stat scale multiplier is 1. Stars do not grow HP.
- [HP-CYCLE] HP Cycle is 5% of base per auto Cycle and per pick. Combat stats are +1 flat.
- [HP-EFFECTIVE] Effective MaxHP is base + IV + Cycle + DUR. No stage.
- [HP-DUR] passive max HP percent uses `baseMaxHP`, cap 50%.
- [HP-IV] IV is a flat −5..+5.
- [HP-AP] +2 AP at turn start, cap 10, start at 0.
- [HP-CRIT] base crit 6.25%, crit damage 1.5.
- [HP-BOSS] Cofi is the story boss. Grind Tax is the only `BOSS_ONLY` move.
- [HP-GHOST] Ghost base HP is 0.
- [HP-PCT] Kindled 6%, Leak 10% of max on action, Drip 6%, Cascade 25%, Shattered 8% of current.
- [HP-CAPTURE] capture probability depends on the HP ratio.
- [HP-PASSIVE] Patience ramps Def. Ledger mitigates the first hit and grants AP.
- [HP-POOL] Hopoch's pool lists `status_resistance`, not stake heal, in `SpeciesMovePools.csv`.
- [HP-TTK] the tagged sim figures in the machine block match a fresh run.

## Machine block

```
HP-TTK-MIDLATE-BARE-WITHIN2=0.0000
HP-TTK-MIDLATE-POTENCY-WITHIN2=0.2895
HP-TTK-MIDLATE-LOADED-WITHIN2=0.6053
HP-TTK-EARLY-BARE-WITHIN2=0.0000
HP-TTK-RARE2-TURN=3.0
HP-TTK-TAPER-RARE2-TURN=4.0
HP-TTK-TAPER-MIDLATE-WITHIN2=0.0000
HP-TTK-DMG67-RARE2-TURN=4.0
HP-SPECIES-PLAYABLE=17
HP-SPECIES-MIN=102
HP-SPECIES-MAX=168
HP-MEDIAN-HP=124
HP-N-DAMAGING=81
HP-BOSS-COUNT=1
HP-RANK-MAX-ABS-DELTA=3
HP-TTK-SKEW-BARE-WITHIN2=0.6579
HP-TTK-SKEW-LOADED-WITHIN2=0.8158
HP-TTK-CRIT-ONE-SHOTS=3
HP-SELF-TURN2=7
HP-SELF-TURN2-AFTER=2
```

TALLY: 31 PASS / 9 FAIL (40 claims)
