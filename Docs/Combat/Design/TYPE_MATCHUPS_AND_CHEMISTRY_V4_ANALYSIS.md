# Type matchups and chemistry — v4

**PROPOSAL** except where the master already says Decided. Docs only. No repo file was edited.

Source of truth: the snapshot `chainbound_combat_snapshot_slim_20261102_1422` (local tree, 2026-11-02 ~2:22 PM CST). The repo checkout was not used. `type_chemistry_v4_check.py` re-verifies every current-code claim. `type_chemistry_v4_sim.py` wrote every fight number. Jitter seeds are `20261102` plus 0..3. The fight clock is the official N clock (`hp_no_caps_sim` on `passives_statuses_v4_sim`): expected damage, roll 0.925, no crit, one action per active, signature chemistry.

Check tally: **48 PASS / 0 FAIL / 48 checked.**

## (a) Headline

The chart is healthy under master V3, and chemistry keeps D-02. The reproduced N by-turn-2 shares match the published ceiling on all six cells. Signature reactions, the advantage multiplier, the settled 1 AP kit, and same-hit Shattered and Exposed do not push a gated cell over that ceiling. Where a single pairing ends a turn earlier because of a reaction, the grid total does not.

Reproduced signature N by-turn-2, 1v1 early/mid/late 0.3824 / 0.3309 / 0.1912, 2v2 0.8824 / 0.8529 / 0.7426. Published match: yes.

Against a neutral chart on the same N bodies, signature chemistry does shorten some cells: 1v1 mid +16 fights (0.0588), 1v1 late +36 fights (0.1324), 2v2 mid +2 fights (0.0074), 2v2 late +2 fights (0.0074). That shortening is already inside the published ceiling, because the ceiling was measured with signature chemistry on. It is not an extra cut on top of D-02.

The pre-master v3 headline reproduces on raw HP: legacy mid 1v1 median 3 and by-turn-2 0.404, mid 2v2 median 2 and 0.926. Package N on that same legacy census is the movement table in section (c).

Top recommendations, each a **PROPOSAL** unless it only says to leave a Decided row alone:

1. Leave the 57 arrows and the signature table. Do not retune a type to chase the species win rates. Those rates are kits. The equal-stat chart is the type chart, and it is in section (c).
2. Stop typeless inheritance. `quick_shot` and `twin_tap` are typeless Candy commons, and today they borrow the attacker's type, so they take the arrow and the reaction. A typed spark should be the move that does that. The no-inheritance grid is at or under the ceiling.
3. Keep `core_drill` off chemistry, as SR-WP8 already settled. It is a percent hit. It must not become a free Mined reaction.
4. Leave same-hit Shattered and Exposed. Holding them off the granting hit gives back two 1v1 turn-2 KOs, inside the 90-to-93 seed band, and does not move 2v2. The readability note is that the arrow and the extra damage are one event.
5. When the scored cost is 0, the chemistry per-AP term should use the same zero as `DamagePerAP`, and keep only the flat +4 or +6 when a reaction would actually apply. Lossless Spark is report-only under D-02. This is a picker fix, not a damage fix.

## (b) What the snapshot implements

Fourteen types. Advantage is a cell in `TypeChemistryMatrix.asset` and deals ×1.2. The reverse of a cell, with no cell of its own, is a resist and deals ×0.8. Anything else, including Meme, is ×1.0. [C4-MATRIX-57 PASS] [C4-FACTORS PASS] [C4-NO-MEME PASS] [C4-NO-SELF PASS] [C4-NO-MUTUAL PASS] [C4-MONO PASS]

The live resolver is signature, not the legacy asset status. `TryGetReaction` keeps the advantage arrow, retires Backlash, and otherwise writes the attacker's one signature. There is no `chemistryOutputMode` field left to flip. [C4-LIVE-IS-SIGNATURE PASS] [C4-NO-MODE-FIELD PASS] [C4-BACKLASH-RETIRED PASS] [C4-SIG-TABLE PASS] [C4-SIG-BOT PASS] [C4-MEME-NO-SIG PASS] [C4-CASCADE-UNREACHABLE PASS]

STAB is off. Chain marks are off. A typeless move still inherits the attacker's primary type, so it still takes the arrow and the reaction. [C4-STAB-OFF PASS] [C4-STAB-DEFAULT PASS] [C4-MARKS-OFF PASS] [C4-MARKS-DEFAULT PASS] [C4-INHERIT PASS]

Package N is already stored. Playable `baseMaxHP` is the half taper of `rawBaseMaxHP` (+18% at 102 down to +14% at 168, bosses excluded). Cycle auto HP is 5% of the raw base. The HP pick is 3%. DUR no longer has the 50% clamp, reads the raw base, and the five tiers are 3–4, 4–6, 6–9, 9–12, 12–16. [C4-HP-N-STORED PASS] [C4-PICK-3 PASS] [C4-PICK-CONST PASS] [C4-DUR-NO-CLAMP PASS] [C4-DUR-RETIER PASS] [C4-COFI-UNTAPERED PASS]

The settled WP8 move ids are not in `Moves.csv`. The sim layers them onto the clock. They stay Candy-only. [C4-WP8-NOT-IN-CATALOG PASS] [C4-D10-CANDY PASS] [C4-CRYSTAL-EXISTS PASS] [C4-EQUIP-TYPE PASS]

Order inside a damaging hit: the modifier context is built, the hit is rolled, chemistry resolves, defensive passive mitigation is applied, then damage is calculated. End-of-turn status ticks run after the action queue. Recharge ticks on the bench. Drained cuts the next regen and does not also drain at the end step. [C4-HIT-ORDER PASS] [C4-EOT-AFTER-MOVES PASS] [C4-ONE-ACTION PASS] [C4-RECHARGE-BENCH PASS] [C4-DRAINED-REGEN PASS] [C4-DRAINED-SKIPS-EOT-AP PASS] [C4-DRAINED-CSV PASS] [C4-SHATTER-ON-RESOLVE PASS] [C4-EXPOSED-BODY PASS]

Shattered's Def drop and Exposed's ×1.15 are applied inside chemistry resolve, which returns before `CalculateDamage`. The granting hit sees both. That is the same-hit order. Rugged, Drip, and Pumped tick at the end step, after the move. Drained waits until the next turn's regen. [C4-SHATTER-ON-RESOLVE PASS] [C4-EXPOSED-BODY PASS]

The asset still stores `splinterDamageMultiplier` 0.65 and `splinterSingleTargetDamageMultiplier` 1.15. The resolver uses the 1.15 focus on a spread's primary target. The N clock still spreads a single-target move at 0.65. [C4-SPLINTER-BOTH PASS]

CPU chemistry is `(multiplier - 1) * per-AP * 2`, then +6 for a foe or an ally and +4 for a self buff. The divisor is `max(1, cost)`, so a 0 AP move is not zeroed. Utility's damage term and `DamagePerAP` are 0 when the cost is 0. [C4-AI-CHEM PASS] [C4-AI-ZERO-DIVISOR PASS] [C4-UTIL-ZERO-COST PASS] [C4-DAMAGE-PER-AP-ZERO PASS]

Meme's only species is Ghost, HP 0, with no learn-pool row and no signature. [C4-GHOST-MEME PASS] [C4-GHOST-NO-POOL PASS] [C4-LEARN-PLAN PASS]

Bot's signature is Drained. The live Bot row is not five Drained cells. It is whatever arrows the matrix gives Bot, and each of those arrows now applies Drained. The asset's old mixed statuses are not what resolves.

| Type | Beats | Weak to | Net | Off avg | Taken avg | Signature |
| --- | --- | --- | ---: | ---: | ---: | --- |
| Node | Frozen, Forked, Mined, Compressed | Gas, Bot, Glitched, Shard | 0 | 1.000 | 1.000 | Pumped, ally, 1 |
| Gas | Node, Block, Staked, Bot | Encrypted, Burned, Frozen, Mined | 0 | 1.000 | 1.000 | Taxed, foe, 1 |
| Block | Burned, Forked, Shard | Gas, Mined, Compressed, Bot, Glitched | -2 | 0.971 | 1.029 | Anchored, foe, 1 |
| Encrypted | Gas, Burned, Frozen, Bot | Mined, Compressed, Glitched, Shard | 0 | 1.000 | 1.000 | Jammed, foe, 1 |
| Burned | Gas, Frozen, Mined, Staked, Compressed, Bot, Shard | Block, Encrypted, Forked, Glitched | 3 | 1.043 | 0.957 | Rugged, foe, 2 |
| Frozen | Gas, Staked, Bot, Glitched, Shard | Node, Encrypted, Burned, Mined, Compressed | 0 | 1.000 | 1.000 | Slowed, foe, 1 |
| Forked | Burned, Mined, Bot, Glitched | Node, Block, Staked, Shard | 0 | 1.000 | 1.000 | Splinter, self, 1 |
| Mined | Gas, Block, Encrypted, Frozen, Staked | Node, Burned, Forked, Bot, Shard | 0 | 1.000 | 1.000 | Pumped, self, 1 |
| Staked | Forked, Compressed, Shard | Gas, Burned, Frozen, Mined, Bot | -2 | 0.971 | 1.029 | Drip, self, 2 |
| Compressed | Block, Encrypted, Frozen | Node, Burned, Staked, Shard | -1 | 0.986 | 1.014 | Discount, self, 1 |
| Bot | Node, Block, Mined, Staked, Glitched | Gas, Encrypted, Burned, Frozen, Forked | 0 | 1.000 | 1.000 | Drained, foe, 1 |
| Glitched | Node, Block, Encrypted, Burned | Frozen, Forked, Bot, Shard | 0 | 1.000 | 1.000 | Exposed, foe, 1 |
| Shard | Node, Encrypted, Forked, Mined, Compressed, Glitched | Block, Burned, Frozen, Staked | 2 | 1.029 | 0.971 | Shattered, foe, 1 |
| Meme | none | none | 0 | 1.000 | 1.000 | none |

## (c) Tables

### D-02 gate, signature chemistry, package N

Mid and late are the gate. Early is reported. The Wilson interval is the pair-sampling interval on the 272 ordered pairs. The clock itself is deterministic.

| Format | Band | KOs by t2 | Share | Published | Match | Median | Past 7 | Wilson 95% |
| --- | --- | --- | ---: | ---: | --- | ---: | ---: | --- |
| 1v1 | early | 104/272 | 0.3824 | 0.382 | yes | 3.0 | 0.0000 | 0.3266–0.4414 |
| 1v1 | mid | 90/272 | 0.3309 | 0.331 | yes | 3.0 | 0.0074 | 0.2777–0.3888 |
| 1v1 | late | 52/272 | 0.1912 | 0.191 | yes | 3.0 | 0.0147 | 0.1489–0.2421 |
| 2v2 | early | 240/272 | 0.8824 | 0.882 | yes | 2.0 | 0.0000 | 0.8386–0.9154 |
| 2v2 | mid | 232/272 | 0.8529 | 0.853 | yes | 2.0 | 0.0000 | 0.8059–0.8901 |
| 2v2 | late | 202/272 | 0.7426 | 0.743 | yes | 2.0 | 0.0000 | 0.6876–0.7910 |

### Baseline versus chemistry layers

Neutral drops the arrow and the reaction. Damage-only keeps ×1.2 and ×0.8 and applies no status. Live is the pre-N body (raw HP, 5% picks, no taper) with signature chemistry, on this same clock. WP8 adds the six 1 AP moves and `core_drill` at 10% with chemistry skipped. No-inherit is that kit with typeless moves staying neutral. Delay holds Shattered's Def drop and Exposed's ×1.15 off the granting hit. Focus uses the live +15% splinter on a real spread instead of the clock's 0.65 single-target splash.

| Layer | Format | Band | KOs by t2 | Share | Versus signature | Median |
| --- | --- | --- | --- | ---: | ---: | ---: |
| signature | 1v1 | early | 104/272 | 0.3824 | +0 | 3.0 |
| signature | 1v1 | mid | 90/272 | 0.3309 | +0 | 3.0 |
| signature | 1v1 | late | 52/272 | 0.1912 | +0 | 3.0 |
| signature | 2v2 | early | 240/272 | 0.8824 | +0 | 2.0 |
| signature | 2v2 | mid | 232/272 | 0.8529 | +0 | 2.0 |
| signature | 2v2 | late | 202/272 | 0.7426 | +0 | 2.0 |
| neutral | 1v1 | early | 90/272 | 0.3309 | -14 | 3.0 |
| neutral | 1v1 | mid | 74/272 | 0.2721 | -16 | 3.0 |
| neutral | 1v1 | late | 16/272 | 0.0588 | -36 | 3.5 |
| neutral | 2v2 | early | 240/272 | 0.8824 | +0 | 2.0 |
| neutral | 2v2 | mid | 230/272 | 0.8456 | -2 | 2.0 |
| neutral | 2v2 | late | 200/272 | 0.7353 | -2 | 2.0 |
| damage_only | 1v1 | early | 92/272 | 0.3382 | -12 | 3.0 |
| damage_only | 1v1 | mid | 80/272 | 0.2941 | -10 | 3.0 |
| damage_only | 1v1 | late | 38/272 | 0.1397 | -14 | 4.0 |
| damage_only | 2v2 | early | 236/272 | 0.8676 | -4 | 2.0 |
| damage_only | 2v2 | mid | 230/272 | 0.8456 | -2 | 2.0 |
| damage_only | 2v2 | late | 198/272 | 0.7279 | -4 | 2.0 |
| live HP | 1v1 | early | 144/272 | 0.5294 | +40 | 2.0 |
| live HP | 1v1 | mid | 118/272 | 0.4338 | +28 | 3.0 |
| live HP | 1v1 | late | 66/272 | 0.2426 | +14 | 3.0 |
| live HP | 2v2 | early | 260/272 | 0.9559 | +20 | 1.0 |
| live HP | 2v2 | mid | 250/272 | 0.9191 | +18 | 2.0 |
| live HP | 2v2 | late | 210/272 | 0.7721 | +8 | 2.0 |
| wp8 kit | 1v1 | early | 104/272 | 0.3824 | +0 | 3.0 |
| wp8 kit | 1v1 | mid | 90/272 | 0.3309 | +0 | 3.0 |
| wp8 kit | 1v1 | late | 52/272 | 0.1912 | +0 | 3.0 |
| wp8 kit | 2v2 | early | 242/272 | 0.8897 | +2 | 2.0 |
| wp8 kit | 2v2 | mid | 230/272 | 0.8456 | -2 | 2.0 |
| wp8 kit | 2v2 | late | 202/272 | 0.7426 | +0 | 2.0 |
| wp8 no inherit | 1v1 | mid | 84/272 | 0.3088 | -6 | 3.0 |
| wp8 no inherit | 1v1 | late | 48/272 | 0.1765 | -4 | 4.0 |
| wp8 no inherit | 2v2 | mid | 224/272 | 0.8235 | -8 | 2.0 |
| wp8 no inherit | 2v2 | late | 190/272 | 0.6985 | -12 | 2.0 |
| delay same-hit | 1v1 | mid | 88/272 | 0.3235 | -2 | 3.0 |
| delay same-hit | 1v1 | late | 50/272 | 0.1838 | -2 | 3.0 |
| delay same-hit | 2v2 | mid | 232/272 | 0.8529 | +0 | 2.0 |
| delay same-hit | 2v2 | late | 202/272 | 0.7426 | +0 | 2.0 |
| focus splinter | 1v1 | mid | 90/272 | 0.3309 | +0 | 3.0 |
| focus splinter | 1v1 | late | 52/272 | 0.1912 | +0 | 3.0 |
| focus splinter | 2v2 | mid | 232/272 | 0.8529 | +0 | 2.0 |
| focus splinter | 2v2 | late | 202/272 | 0.7426 | +0 | 2.0 |

Early is not the D-02 gate. WP8 2v2 early +2.

On 1v1 the split is readable. Mid: neutral 74, multipliers only 80, full signature 90. The arrow adds 6 turn-2 KOs. The statuses add 10 more. Late: neutral 16, multipliers only 38, signature 52. The arrow adds 22. The statuses add 14. The tick-and-chip share in the reaction table is a few percent of HP, so the status shortening is Drained, Shattered, Discount, and Taxed changing what gets cast, not the DoT.

### Seed spread

Four seeds, ±3% on every hit, keyed by the fighter, the move, and current HP so two arms do not share a call-order stream. A gated cell is hot when that seed's KO count is above the unjittered signature count. One extra fight is 0.0037.

| Seed | Format | Band | KOs by t2 | Share | Above signature |
| --- | --- | --- | --- | ---: | ---: |
| 20261102 | 1v1 | mid | 93/272 | 0.3419 | +3 |
| 20261102 | 2v2 | mid | 232/272 | 0.8529 | +0 |
| 20261102 | 1v1 | late | 50/272 | 0.1838 | -2 |
| 20261102 | 2v2 | late | 202/272 | 0.7426 | +0 |
| 20261103 | 1v1 | mid | 90/272 | 0.3309 | +0 |
| 20261103 | 2v2 | mid | 232/272 | 0.8529 | +0 |
| 20261103 | 1v1 | late | 51/272 | 0.1875 | -1 |
| 20261103 | 2v2 | late | 202/272 | 0.7426 | +0 |
| 20261104 | 1v1 | mid | 92/272 | 0.3382 | +2 |
| 20261104 | 2v2 | mid | 232/272 | 0.8529 | +0 |
| 20261104 | 1v1 | late | 51/272 | 0.1875 | -1 |
| 20261104 | 2v2 | late | 202/272 | 0.7426 | +0 |
| 20261105 | 1v1 | mid | 92/272 | 0.3382 | +2 |
| 20261105 | 2v2 | mid | 232/272 | 0.8529 | +0 |
| 20261105 | 1v1 | late | 51/272 | 0.1875 | -1 |
| 20261105 | 2v2 | late | 202/272 | 0.7426 | +0 |

The signature clock itself moves under ±3% damage. Mid 1v1 runs 90 to 93 turn-2 KOs against the unjittered 90. That spread is the noise band. A layer whose unjittered gated share is under the unjittered ceiling, or inside this band, is neutral. The published gate is the unjittered match.

### Pre-master census versus package N

This is the v3 picker (legacy reactions, banking rule, integer HP), not the N clock. Raw HP is the pre-taper body that census called live. The 2026-10-31 headline is the comparison.

| Census | Median KO | By turn 2 | Turn 1 | n |
| --- | ---: | ---: | ---: | ---: |
| raw HP, legacy, mid 1v1 | 3.0 | 0.4044 | 0.0588 | 272 |
| raw HP, legacy, mid 2v2 | 2.0 | 0.9265 | 0.2868 | 272 |
| raw HP, legacy, late 1v1 | 3.0 | 0.2279 | 0.0074 | 272 |
| raw HP, legacy, late 2v2 | 2.0 | 0.8015 | 0.1838 | 272 |
| package N, legacy, mid 1v1 | 3.0 | 0.3015 | 0.0294 | 272 |
| package N, legacy, mid 2v2 | 2.0 | 0.8603 | 0.2206 | 272 |
| package N, legacy, late 1v1 | 3.0 | 0.1838 | 0.0074 | 272 |
| package N, live signature table, v3 picker, mid 1v1 | 3.0 | 0.3088 | 0.0294 | 272 |

### Per-type value, signature, package N, mid

Win rate counts both directions. Spread is the best foe minus the worst foe. Live-HP win is the same clock before the taper, so a type that rises under N is one the longer fight helps.

| Type | N win | N median | N by t2 | Best foe | Worst foe | Spread | Live win | N minus live |
| --- | ---: | ---: | ---: | --- | --- | ---: | ---: | ---: |
| Block | 87.5% | 4.5 | 6.2% | Shard 100% | Mined 50% | 50% | 87.5% | +0.0% |
| Frozen | 81.2% | 3.0 | 31.2% | Staked 100% | Block 0% | 100% | 81.2% | +0.0% |
| Shard | 71.9% | 2.0 | 68.8% | Node 100% | Block 0% | 100% | 75.0% | -3.1% |
| Bot | 68.8% | 3.0 | 0.0% | Staked 100% | Block 0% | 100% | 75.0% | -6.2% |
| Node | 62.5% | 3.5 | 18.8% | Mined 100% | Block 0% | 100% | 56.2% | +6.2% |
| Burned | 56.2% | 3.0 | 6.2% | Staked 100% | Block 0% | 100% | 37.5% | +18.8% |
| Glitched | 56.2% | 3.0 | 43.8% | Node 100% | Block 0% | 100% | 56.2% | +0.0% |
| Mined | 56.2% | 3.0 | 43.8% | Gas 100% | Bot 0% | 100% | 56.2% | +0.0% |
| Staked | 43.8% | 3.0 | 18.8% | Forked 100% | Bot 0% | 100% | 46.9% | -3.1% |
| Encrypted | 37.5% | 2.5 | 50.0% | Gas 100% | Block 0% | 100% | 31.2% | +6.2% |
| Gas | 21.9% | 3.0 | 46.9% | Forked 100% | Block 0% | 100% | 25.0% | -3.1% |
| Compressed | 12.5% | 4.0 | 12.5% | Forked 100% | Block 0% | 100% | 18.8% | -6.2% |
| Forked | 0.0% | 3.0 | 37.5% | Staked 0% | Block 0% | 0% | 0.0% | +0.0% |

Longer fights promote Burned +18.8%, Node +6.2%, Encrypted +6.2%. They bury Bot -6.2%, Compressed -6.2%, Shard -3.1%, Staked -3.1%, Gas -3.1%. A zero in that column is a type the extra HP did not move.

### Equal-stat chart

One power-46, 2 AP, accuracy-100 hit. Same body, same speed, no passives, package N, mid, signature on. Each type is side 0 and side 1 once per opponent, so the speed-tie rule cancels. This is the chart without the kits.

| Type | Win | By turn 2 |
| --- | ---: | ---: |
| Burned | 61.5% | 100.0% |
| Shard | 57.7% | 100.0% |
| Node | 50.0% | 100.0% |
| Gas | 50.0% | 100.0% |
| Encrypted | 50.0% | 100.0% |
| Frozen | 50.0% | 100.0% |
| Forked | 50.0% | 100.0% |
| Mined | 50.0% | 100.0% |
| Bot | 50.0% | 100.0% |
| Glitched | 50.0% | 100.0% |
| Meme | 50.0% | 100.0% |
| Compressed | 46.2% | 100.0% |
| Block | 42.3% | 100.0% |
| Staked | 42.3% | 100.0% |

Equal-stat wins run from 42.3% to 61.5%. Every equal-stat fight is over by turn 2, so this row is who wins a two-turn race, not who survives a long one. Meme on this row is the same body with no arrow, not Ghost. Forked's species win is 0.0% on the mid grid and 50.0% on this row. That gap is the kit, not the chart.

### Reactions, signature N clock

Trigger rate is reaction applications divided by fights. Damage share is end-step Rugged plus Kindled plus the Shattered chip, divided by that plus expected hit loss. Drip is a heal and is not in the damage share.

| Format | Band | Fights | Reactions | Per fight | Drained | Shattered | Exposed | Rugged | Hit loss | Tick+chip | Share |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1v1 | early | 272 | 508 | 1.87 | 36 | 56 | 24 | 48 | 68559 | 1575 | 2.2% |
| 1v1 | mid | 272 | 560 | 2.06 | 42 | 56 | 26 | 56 | 73506 | 1954 | 2.6% |
| 1v1 | late | 272 | 660 | 2.43 | 50 | 68 | 28 | 64 | 85103 | 2718 | 3.1% |
| 2v2 | early | 272 | 586 | 2.15 | 36 | 56 | 26 | 52 | 72494 | 1065 | 1.4% |
| 2v2 | mid | 272 | 600 | 2.21 | 42 | 56 | 26 | 52 | 74830 | 1178 | 1.6% |
| 2v2 | late | 272 | 696 | 2.56 | 46 | 68 | 28 | 68 | 87370 | 1718 | 1.9% |

### Bot

Kitsauto is the only Bot. On the signature N mid 1v1 grid its fair win rate is 68.8% over 32 games, median KO 3.0. Under live HP it was 75.0%.

Across the signature N grids, Drained regens 142, of which 112 leave the fighter under 2 AP and 0 leave 0 AP. Drained passes 26. Cheap hits while Drained: 8. Signature Drained cuts regen from 2 to 1. It does not zero a fighter who started the turn from the normal regen, so Lossless Spark's 0 AP gate does not open off Drained alone.

### Cheap hits

Press counts are how often the N clock's picker chose the move, summed over the six WP8 cells.

| Move | Presses |
| --- | ---: |
| `packed_shot` | 0 |
| `ember_flick` | 0 |
| `splinter_shot` | 0 |
| `stake_tap` | 80 |
| `quick_shot` | 76 |
| `twin_tap` | 148 |
| `core_drill` | 0 |

The picker never pressed `packed_shot`, `ember_flick`, `splinter_shot`, or `core_drill`. The presses are `twin_tap`, `stake_tap`, and `quick_shot`. The two typeless presses are the inheritance path. `core_drill` does not enable a reaction on this clock because it is never the button, and the arm skips chemistry on it anyway.

Lossless Spark, priced as the decided power-32 accuracy-95 0 AP Compressed hit on an even Attack/Defense body: estimated damage 30.40. Chemistry adds 16.16 because the divisor is 1 and the arrow is ×1.2 (`(0.2) * 30.40 * 2 + 4`). Utility's damage term is 0.00. `DamagePerAP` is 0.00. A typed power-34 2 AP common, neutral chart, scores 32.30 on that same Utility damage term. The 0 AP hit's chemistry term is the part that can outrank a real button when the damage term has been zeroed.

### Speed

Scripted N mid 1v1, damage multipliers only, same type so the arrow is neutral. The heavy is power 70 at 4 AP. The chip is power 46 at 2 AP. Speeds 100 and 92. Fast listed first: first team 0, KO turn 2, killer 0. Fast listed second: first team 1, KO turn 2, killer 1. Killer 0 is the side listed first.

The clock does not model priority. Quick Jab's priority flag would move that hit ahead of a faster foe, and this grid does not give it that turn. A 4 AP move that could not be paid on turn 1 is two of the faster foe's actions behind, not a turn-2 win by itself.

## (d) Problems

Each example is replayable on this clock: expected damage, roll 0.925, no crit, package N, the pair, the band. There is no RNG seed on the main grid. Jitter seeds are listed in section (c).

**1. Typeless Candy pokes inherit a type and a reaction**

Live `ResolveAttackType` returns the attacker's primary type when the move type is None. On the WP8 grid the picker pressed `quick_shot` 76 times and `twin_tap` 148 times. WP8 with inheritance, mid 1v1, is 90/272 turn-2 KOs. The same kit with inheritance off is 84/272. Replay the rule, not a pair: Burned user, move type None, defender Gas, relation Advantage, Rugged applied. The same hit with inheritance off is Neutral and applies nothing.

Smallest fix, **PROPOSAL**: Return None from ResolveAttackType when the move type is None and there is no override.

D-02: No-inherit minus signature, gated KO counts: 1v1 mid -6, 1v1 late -4, 2v2 mid -8, 2v2 late -12. At or under the ceiling is neutral for D-02.

**2. Shattered and Exposed land on the hit that applied them**

Chemistry resolve writes Shattered's Def stage and the Exposed status, then CalculateDamage reads both. Holding those two off the granting hit, mid 1v1 by-turn-2 is 88/272 against signature 90/272. The order is what the code does. It is not a hidden end-step tick.

Smallest fix, **PROPOSAL**: Leave it. The delay gives back two 1v1 turn-2 KOs and does not move 2v2. That is inside the seed band, so it is a feel change, not a length fix.

D-02: Delay minus signature, gated KO counts: 1v1 mid -2, 1v1 late -2, 2v2 mid +0, 2v2 late +0.

**3. The N clock still splashes Splinter at 0.65**

The live resolver uses +15% on the primary target of a spread and does not turn a single-target move into a splash. The signature N clock marked 20 single-target Splinter casts. The focus arm, mid 1v1, is 90/272 against the clock's 90/272.

Smallest fix, **PROPOSAL**: Point the next balance clock at the live focus rule. Do not change the player-facing multiplier in this pass.

D-02: Focus minus signature, gated KO counts: 1v1 mid +0, 1v1 late +0, 2v2 mid +0, 2v2 late +0. The published ceiling is the old clock. A focus arm at or under it does not break D-02.

**4. A few pairs end sooner with the reaction than without it**

Mid 1v1, package N, signature versus a neutral chart. crackett (Shard) vs humpacked (Compressed), signature KO turn 2, neutral turn 4; crackett (Shard) vs validape (Node), signature KO turn 2, neutral turn 4; forkrook (Forked) vs validape (Node), signature KO turn 2, neutral turn 4; humpacked (Compressed) vs crackett (Shard), signature KO turn 2, neutral turn 4; humpacked (Compressed) vs validape (Node), signature KO turn 2, neutral turn 4. These are the longest shortenings. They are single ordered pairs on the expected-damage clock, roll 0.925.

Smallest fix, **PROPOSAL**: Do not pull the arrow for these pairs. The grid total is the gate, and it matches.

D-02: Signature mid 1v1 90/272 versus neutral 74/272. The difference is inside the ceiling that was defined with signature on.

**5. A 0 AP advantage is scored as a full per-AP hit**

Lossless Spark estimate 30.40 at cost 0. Chemistry score 16.16. Utility damage term 0.00. DamagePerAP 0.00. A neutral power-34 2 AP common scores 32.30 on the Utility damage term. The chemistry term is the one that still sees the free hit.

Smallest fix, **PROPOSAL**: When the scored cost is 0, skip the per-AP chemistry term. Keep the flat +4 or +6 only if the reaction applies.

D-02: No change on this fight clock. The clock's picker is not UtilityStatusAI. Report-only, same as Lossless Spark itself.

## (e) New concepts

**PROPOSAL.** Do not add a fifteenth arrow or a Meme cell. Meme has no chemistry, and Ghost has no body to measure. A Meme reaction would break that rule and has no D-02 reading because the species never enters the clock.

**PROPOSAL.** Do not add a second Bot drain on top of Drained. The decided counterplay is the 1 AP spark and the 0 AP gate, not a harder lock. Drained already turns a 2 AP turn into a 1 AP turn. A spark spends that 1. A second drain would be the stall the master refused.

**PROPOSAL.** A typed common called `type_tap` is not needed in the learn pools. D-10 already put the sparks in Candy and left the pools alone. The wild button stays what the pool says. The Candy typeless pokes are the drained turn, and they should stay typeless once inheritance is off, so they do not silently become the signature applicator.

**PROPOSAL.** No new status. The signature table is already one word per type: Pumped, Taxed, Anchored, Jammed, Rugged, Slowed, Splinter, Drip, Discount, Drained, Exposed, Shattered. A new reaction would be a second chart.

## (f) Implementation handoff

All of this is **PROPOSAL**. The implementer does not edit `Docs/GameTheory/`, `AgentScripts/`, or `Supabase/supabase/.temp/`. CRLF where the surrounding file uses it. No commit from this note.

**1. Typeless stays neutral.**

- File: `Assets/Scripts/Combat/Runtime/Engine/DamageCalculator.cs`, `ResolveAttackType`. When `move.baseType` is `None` and there is no attack-type override, return `None` instead of `attacker.primaryType`.
- Chemistry already treats a `None` attack type as no cell. No matrix edit.
- Leave `enableStab` false.
- Test: `TypelessMove_StaysNeutral`. A Burned user of a typeless damaging move into Gas is relation Neutral, multiplier 1, and applies no status. The same user with `ember_flick` into Gas is Advantage and applies Rugged.
- Acceptance: the WP8 no-inherit column in section (c) stays at or under the reproduced signature ceiling on mid and late 1v1 and 2v2. Re-run `type_chemistry_v4_sim.py` after the code change if the picker starts choosing different buttons.

**2. Chemistry score of a 0 AP move.**

- File: `Assets/Scripts/Combat/Runtime/AI/AIChemistryContext.cs`, `ScoreTarget`. When `effectiveCost <= 0`, skip the `(multiplier - 1) * perAp * 2` term. Keep the flat +4 or +6 only when `preview.WouldApply` is true.
- Do not change `DamagePerAP`. It is already 0.
- Test: `ChemistryScore_ZeroAp_SkipsPerApTerm`. Lossless Spark at 0 AP into an advantage target scores 4 (self recipient, Compressed is Discount on the attacker) and does not add `0.4 * estimate`. A 2 AP advantage hit still adds the per-AP term.
- Acceptance: no fight-clock change. This does not move M6. It stops the picker treating a free hit as a full per-AP advantage.

**3. Guard the chart.**

- Test: `Matrix_Stays57_SignatureTable`. 57 cells, no Meme cell, no self cell, no mutual, Backlash cells return `ChemistryRuleException.Retired`, and `SignatureChemistryRules` still maps Bot to Drained for 1 turn on the defender. `enableChainMarks` stays false. `core_drill` does not call `ChemistryResolver.Resolve`.
- No data row changes for this guard.

**4. Clock splinter, when the next balance sim is touched.**

- The live multiplier is `splinterSingleTargetDamageMultiplier` 1.15 on the primary target of a spread. A single-target move keeps Splinter and does not splash.
- The 0.65 field is stored and hashed and is not what `ResolveDamagingMove` applies. Do not delete it in this pass. Point the next fight clock at the 1.15 path so M6 is not re-measured on a spread the game does not do.
- Test: existing `CombatChemistryReactionRedesignTests` focus cases. Acceptance: the focus column in section (c) is the behavior to match, and it did not fail the gate.

## (g) Questions only Cronus can answer

| # | Question | Suggested default | What it blocks |
| --- | --- | --- | --- |
| Q1 | Is typeless inheritance still wanted, now that `quick_shot` and `twin_tap` are the universal 1 AP pokes? | No. Typeless stays neutral and applies no reaction. STAB stays off. | Handoff 1. A yes means those two pokes are legal typed attacks for every species. |
| Q2 | Should the granting hit keep Shattered's Def drop and Exposed's ×1.15? | Yes. Leave the same-hit order. | A delay-the-drop change. The delay grid lengthens 1v1 by two fights and does not move 2v2. That is inside the seed band, so it is not a D-02 lever. |
| Q3 | Should wild pools grow a typed common, or does Candy remain the only new button? | Candy only. D-10 already decided that. | Any pool edit. This round does not reopen it. |
| Q4 | On a 0 AP move, should chemistry add the per-AP term? | No. Flat +4 or +6 only when the reaction applies. | Handoff 2. |

## Check tally

**48 PASS / 0 FAIL / 48 checked.**

Tagged claims in the prose are the ones the sentences rely on. The script checks the full set.

