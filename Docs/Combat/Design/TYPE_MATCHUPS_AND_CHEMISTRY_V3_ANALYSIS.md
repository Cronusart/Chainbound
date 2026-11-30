# Type matchups and chemistry — v3

**PROPOSAL.** Re-measure of the type chart and chemistry after the Effects v2 streamline, the rarity v2 pools, and the HP, burst, and status rounds. Nothing here is a decision. No repo file was edited.

Source of truth: the snapshot `chainbound_combat_snapshot_slim_20261031_1223` (local tree, 2026-10-31 ~12:23 CDT). The repo checkout was not used. `type_chemistry_v3_check.py` re-verifies every current-code claim. `type_chemistry_v3_sim.py` wrote every fight number.

Check tally: **85 PASS / 0 FAIL / 85 checked.**

## (a) Headline

The live match is still the 57-cell v1 chart. Signature chemistry is in the code and off. STAB is off. Typeless moves still borrow the attacker's type, so they still take advantage, resist, and the reaction. Meme still has no cells and no playable body. Bot's signature is Drained, but the live Bot row is not all Drained, and a live Drained tick does nothing to a fighter who spent their 2 AP.

On real species, one action per turn, roll 0.925, no crit: legacy mid 1v1 median first KO is turn 3, with 40.4% of pairs done by turn 2 and 5.9% on turn 1 (272 pairs). Mid 2v2, both copies focusing the lower HP foe, median 2, by turn 2 92.6%, turn 1 28.7%. Late 1v1 median 3. Late 2v2 median 2. A potency inscription on the button moves mid 1v1 to median 2, by turn 2 61.0%.

The chart directions did not move since the 2026-10-20 v2 note. What changed is the kit around them: Forkrook's pool is spreads under legacy Splinter (a 0.65 cut on a move that already hits both foes), Cinislug's only typed hit is still 3 AP, and Rattlestake, Validape, and Kreechank still open on a typeless common because the typed common does not exist. Signature, if the flag were on today, moves mid 1v1 to median 3 and mid 2v2 to median 2.

Three problems, in order. First, typeless inheritance is still live, so the rule "typed beats typeless" is not what a Pulse Shot does. Second, three types have no common damaging move (Node, Glitched, Staked) and Burned has no 2 AP common, so the chart's best row is not what turn 1 presses. Third, live Drained is not AP denial against a 2 AP spender, and live Splinter cuts Forkrook's own spreads; Bot's identity and Forked's identity are both in the reactions, not in the damage factors.

The widest live type in this sim is Block at 87.5% mid 1v1. The narrowest is Gas at 9.4%. Those two are kits. On an equal body with the same power-46 hit, the chart's win rates sit in a narrow band, and that band is in section (d).

## (b) The chart that ships

Fourteen types. Advantage is a cell in `TypeChemistryMatrix.asset` and deals ×1.2. The reverse of a cell, with no cell of its own, is a resist and deals ×0.8. Anything else, including Meme and a typeless move once inheritance is off, is ×1.0. Dual types would collapse to one of those three; every species secondary type is 0. [C-MATRIX-N PASS] [C-CFG-ADV PASS] [C-CFG-DIS PASS] [C-MONO PASS] [C-NO-MUTUAL PASS] [C-NO-SELF PASS] [C-MEME-CELLS PASS]

Default chemistry mode is Legacy. The saved config does not store `chemistryOutputMode` or `enableChainMarks`, and the field initializers are Legacy and false. Legacy reads the asset's status, recipient, and the catalog duration. Signature keeps the same advantage arrows and replaces the status from `SignatureChemistryRules`, with three exceptions: any advantage into Forked is Anchored, Gas or Burned into Staked is Isolated, Mined into Block is Shattered, and Glitched into Block is Cascade Failure. [C-CFG-MODE-ABSENT PASS] [C-CFG-MODE-DEFAULT PASS] [C-CFG-MARKS-ABSENT PASS] [C-CFG-MARKS-DEFAULT PASS] [C-SIG-N PASS] [C-SIG-FORKED-ANCHOR PASS] [C-SIG-WALLS PASS] [C-ASSET-MATCHES-V1 PASS]

STAB is off. The authored multiplier is 1.2. `ResolveStabMultiplier` returns 1 when the resolved attack type is None, but `ResolveAttackType` returns the attacker's primary type when the move type is None, so a typeless move would get STAB if the flag were turned on. [C-CFG-STAB PASS] [C-CFG-STAB-MULT PASS] [C-INHERIT PASS] [C-STAB-NO-TYPELESS-GUARD PASS]

Chemistry runs on the hit, before damage. One action per active. Passives in the pool that this sim actually runs are Kindling, Patience, Immutable Ledger, and Streamlined Flow. Walls are not clicked. [C-CHEM-BEFORE-DMG PASS] [C-ONE-ACTION PASS] [C-RESOLVE-ATTACK-TYPE PASS]

Net is offensive advantages minus defensive weaknesses. Off average is the mean multiplier into all 14 types, self included. The v2 nets are unchanged. [C-V2-NETS PASS] [C-PROFILE-BEATS PASS]

| Type | Beats | Weak to | Net | Off avg | Taken avg | Usual legacy cell | Signature output |
| --- | --- | --- | ---: | ---: | ---: | --- | --- |
| Node | Frozen, Forked, Mined, Compressed | Gas, Bot, Glitched, Shard | 0 | 1.000 | 1.000 | Defueled | Pumped |
| Gas | Node, Block, Staked, Bot | Encrypted, Burned, Frozen, Mined | 0 | 1.000 | 1.000 | Jammed | Taxed |
| Block | Burned, Forked, Shard | Gas, Mined, Compressed, Bot, Glitched | -2 | 0.971 | 1.029 | Anchored | Anchored |
| Encrypted | Gas, Burned, Frozen, Bot | Mined, Compressed, Glitched, Shard | 0 | 1.000 | 1.000 | Jammed | Jammed |
| Burned | Gas, Frozen, Mined, Staked, Compressed, Bot, Shard | Block, Encrypted, Forked, Glitched | 3 | 1.043 | 0.957 | Rugged | Rugged |
| Frozen | Gas, Staked, Bot, Glitched, Shard | Node, Encrypted, Burned, Mined, Compressed | 0 | 1.000 | 1.000 | Jammed | Slowed |
| Forked | Burned, Mined, Bot, Glitched | Node, Block, Staked, Shard | 0 | 1.000 | 1.000 | Splinter | Splinter |
| Mined | Gas, Block, Encrypted, Frozen, Staked | Node, Burned, Forked, Bot, Shard | 0 | 1.000 | 1.000 | FOMO | Pumped |
| Staked | Forked, Compressed, Shard | Gas, Burned, Frozen, Mined, Bot | -2 | 0.971 | 1.029 | Anchored | Drip |
| Compressed | Block, Encrypted, Frozen | Node, Burned, Staked, Shard | -1 | 0.986 | 1.014 | Dusted | Discount |
| Bot | Node, Block, Mined, Staked, Glitched | Gas, Encrypted, Burned, Frozen, Forked | 0 | 1.000 | 1.000 | Drained | Drained |
| Glitched | Node, Block, Encrypted, Burned | Frozen, Forked, Bot, Shard | 0 | 1.000 | 1.000 | Corroded | Exposed |
| Shard | Node, Encrypted, Forked, Mined, Compressed, Glitched | Block, Burned, Frozen, Staked | 2 | 1.029 | 0.971 | Shattered | Shattered |
| Meme | none | none | — | 1 | 1 | none | none |

Cell counts, legacy asset, sum 57. [C-STATUS-SUM PASS]

| Output | Cells |
| --- | ---: |
| Jammed | 8 |
| Anchored | 6 |
| Drained | 5 |
| Rugged | 5 |
| Pumped | 4 |
| Dusted | 4 |
| Shattered | 4 |
| Defueled | 3 |
| Corroded | 3 |
| Isolated | 2 |
| BacklashType | 2 |
| Splinter | 2 |
| Leaked | 2 |
| FOMO | 2 |
| Firewall | 1 |
| Slowed | 1 |
| Drip | 1 |
| Siphoned | 1 |
| CascadeFailure | 1 |

### What the v2 note still gets right

The 57-cell asset still matches `COMBAT_Interaction_Matrix_v1.csv` and the v1 direction grid. No mutuals, no self cells, no Meme cells, factors 1.2 and 0.8, STAB off, every species mono-type, Rugged cap still 15, Cinder Burst still 3 AP, Pulse Shot still typeless power 26, and there is still no Staked, Node, or Glitched common damaging move and no Burned common at 2 AP. [C-ASSET-MATCHES-V1 PASS] [C-ASSET-MATCHES-V1-DIR PASS] [C-CINDER-AP PASS] [C-PULSE PASS] [C-NO-STAKED-COMMON PASS] [C-NO-NODE-COMMON PASS] [C-NO-GLITCHED-COMMON PASS] [C-NO-BURNED-COMMON-2 PASS] [C-CONST-RUGGED PASS] [C-RATTLE-NO-TYPED PASS]

### What is stale in that note

Signature mode, Taxed, Discount, Exposed, the regen-cut Drained, Focus, and the chain-mark flag did not exist as code on 2026-10-20. They exist now and they do not ship: the asset is Legacy and the marks flag is off. [C-SIG-BOT-DRAINED PASS] [C-TAXED-DEF PASS] [C-DISCOUNT-DEF PASS] [C-EXPOSED-DEF PASS] [C-CHAIN-MARKS-GATE PASS] Forkrook's pool is the spread pool (`fork_split`, `chain_arc`, `split_volley`, `fork_spray`, `chain_fork`), so the live Splinter body cuts those spreads. [C-SPLINTER-65 PASS] [C-FOCUS-SIG PASS] Shattered's CSV row is still Instant / 0 while the resolver writes a 2-turn Def drop. [C-SHATTER-CSV-INSTANT PASS] [C-SHATTER-LEGACY-2 PASS] Defueled still does not revert owned stages. [C-DEFUELED-HOLE PASS] Learn-pool weights are the 1000-scale curve, not the old fractions. [C-LEARN-WEIGHTS PASS] The wild pools in this snapshot satisfy the band as it is written on `SpeciesMovePools.csv`: the non-signature move may sit at the body tier, the signature only has to be the unique top, Ghost and Cofi are outside the rule. [C-POOL-BAND PASS] [C-GHOST-NO-POOL PASS] [C-COFI-BOSS PASS] [C-PLAYABLE-17 PASS]

Backlash cells still count as advantage and apply nothing. [C-BACKLASH-RETIRED PASS] [C-BACKLASH-EXCEPTION PASS]

## (c) Per-type identity

Coverage is advantages / neutral / resisted against the 14 types when this species attacks. Own-type uses damaging moves whose type is the species type. Union includes typeless moves, which inherit today, and off-type moves the species may equip. The button is the best damaging move they can afford with 2 AP. If the census banks for a heavier move instead, the row says so.

| Species | Type | HP | Button | Button type | AP | Own coverage | Union coverage |
| --- | --- | ---: | --- | --- | ---: | --- | --- |
| blockwyrm | Block | 168 | `stone_barrage` (census banks) | Block | 2 | 3/6/5 | 3/6/5 |
| kitsauto | Bot | 139 | `refined_striker` | None | 2 | 5/4/5 | 5/4/5 |
| cinislug | Burned | 134 | `baseline_shot` (census banks) | None | 2 | 7/3/4 | 7/3/4 |
| humpacked | Compressed | 128 | `zipped_strikes` | Compressed | 2 | 3/7/4 | 3/7/4 |
| keyper | Encrypted | 102 | `cipher_shot` | Encrypted | 2 | 4/6/4 | 4/6/4 |
| forkrook | Forked | 104 | `chain_fork` (census banks) | Forked | 2 | 4/6/4 | 4/6/4 |
| gilarime | Frozen | 161 | `frost_shot` (census banks) | Frozen | 2 | 5/4/5 | 5/4/5 |
| balloom | Gas | 130 | `gas_bump` (census banks) | Gas | 2 | 4/6/4 | 7/7/0 |
| deghoul | Gas | 106 | `gas_bump` (census banks) | Gas | 2 | 4/6/4 | 4/6/4 |
| kreechank | Glitched | 124 | `bug_payoff` | Glitched | 2 | 4/6/4 | 4/6/4 |
| kodiax | Mined | 124 | `ore_strike` (census banks) | Mined | 2 | 5/4/5 | 8/5/1 |
| minefolk | Mined | 124 | `deep_reap` | Mined | 2 | 5/4/5 | 5/4/5 |
| validape | Node | 156 | `baseline_striker` (census banks) | None | 2 | 4/6/4 | 4/6/4 |
| crackett | Shard | 112 | `seam_cut` | Shard | 2 | 6/4/4 | 6/4/4 |
| marrowhead | Shard | 108 | `partition_shot` | Shard | 2 | 6/4/4 | 8/4/2 |
| hopoch | Staked | 120 | `deep_reap` | Mined | 2 | 3/6/5 | 8/4/2 |
| rattlestake | Staked | 110 | `baseline_shot` | None | 2 | 0/14/0 | 3/6/5 |

Buttons that are not the species type: kitsauto `refined_striker` (None), cinislug `baseline_shot` (None), validape `baseline_striker` (None), hopoch `deep_reap` (Mined), rattlestake `baseline_shot` (None). Typeless 2 AP buttons: kitsauto, cinislug, validape, rattlestake. Rattlestake's own-type coverage is 0/14/0. Hopoch can press Staked moves, and its 2 AP button is still the off-type Mined hit.

Meme's only species is Ghost, HP 0, and it is not in the learn-pool file. [C-GHOST-MEME PASS] [C-MEME-NO-PLAYABLE PASS] No Meme cell exists, so Meme has no chemistry. That matches the rule.

Bot is Kitsauto. [C-BOT-SPECIES PASS] The signature output is Drained, which is the AP-denial shape once the flag is on. The live row is not only Drained: Drained 3, BacklashType 1, Jammed 1. [C-BOT-LEGACY-MIX PASS] [C-BOT-HAS-DRAINED PASS] Live Drained drains 1 AP at the end step for 3 turns. [C-DRAINED-CATALOG PASS] A fighter who spends 2 AP every turn is at 0 when that tick runs, so the drain misses. The sim prices that swing at 0 HP. Signature's regen cut is the denial that actually skips a 2 AP cast. Bot is the AP-denial type in the signature rules and not, today, in the fight.

Damaging moves in the catalog, by type and rarity. This is the shelf, not the pool.

| Type | Common | Uncommon | Rare | Epic | Legendary | Mythic |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Node | 0 | 0 | 1 | 0 | 1 | 0 |
| Gas | 1 | 1 | 1 | 0 | 1 | 0 |
| Block | 1 | 0 | 1 | 2 | 0 | 0 |
| Encrypted | 1 | 1 | 0 | 1 | 0 | 0 |
| Burned | 1 | 1 | 1 | 1 | 1 | 0 |
| Frozen | 1 | 0 | 1 | 0 | 1 | 0 |
| Forked | 2 | 2 | 2 | 0 | 1 | 0 |
| Mined | 1 | 1 | 2 | 1 | 1 | 0 |
| Staked | 0 | 1 | 1 | 1 | 2 | 0 |
| Compressed | 3 | 0 | 1 | 0 | 0 | 0 |
| Bot | 2 | 2 | 0 | 0 | 0 | 0 |
| Glitched | 0 | 0 | 1 | 1 | 0 | 2 |
| Shard | 0 | 0 | 2 | 1 | 1 | 0 |
| Meme | 2 | 0 | 0 | 0 | 1 | 3 |

Node, Glitched, Staked, and Shard show 0 in the Common column. Shard already has Rare 2 AP hits in the pools (`seam_cut`, `partition_shot`), so it is not the hole. Burned's common is not 2 AP. The empty commons the proposals build are Node, Glitched, and Staked, plus a Burned 2 AP common. Meme's commons have no species to learn them.

## (d) Matchup simulation

Assumptions, taken from `ProgressionConfig_Default.asset` and the species assets. Stars do not scale stats. [C-STARS-NO-SCALE PASS] [C-PROG-SUM PASS]

| Band | Cycle | IVs | Picks |
| --- | ---: | --- | --- |
| Mid | 2 | 0 | none |
| Late | 5 | +5 on every stat | 2 MaxHP, 2 on the higher attack, 1 on that defense |

Cycle HP is 5% of base per point of Cycle or pick. Other stats are +1 flat. [C-CYCLE-HP PASS] [C-CYCLE-STAT PASS] [C-CONST-REBIRTH PASS] Damage is `floor((power × Atk/Def × 0.925 + 1) × chemistry × riders)`, then mitigation, then the 10% floor on `power × Atk/Def` before chemistry. The level term in the damage comment is not what runs. [C-CFG-FACTOR PASS] [C-CFG-FLOOR PASS] [C-CFG-ROLL PASS] Crit is 6.25% × 1.5 and is off except where a row says loaded. [C-CRIT-CHANCE PASS] [C-CFG-CRIT PASS] AP starts at 0 and gains 2 at the start of the turn, cap 10. One action. A 3 AP move lands on turn 2. A 4 AP move lands on turn 2 as well if nothing else was spent, because turn 1 banks 2 and turn 2 adds 2. Time to kill is the turn the first fighter reaches 0 HP. The win rate is who clears the other side. In 1v1 those are the same turn. In 2v2 a side can land the first KO and still lose. [C-CFG-AP PASS] [C-ONE-ACTION PASS]

The taper, bosses excluded, is `36 − 8 × (HP − 102) / (168 − 102)` percent on base HP, then rounded. Ghost is not in it. Cofi is not in it. Starters are. [C-COFI-BOSS PASS]

Formula check on the median body the other rounds used (HP 124, melee 58/52): power 46 bare deals 48. Advantage deals 58. Advantage plus Exposed 1.15 deals 66. Shattered's Def −1 makes defense 34, and that advantage hit deals 88.

Potency, the modifier column, is the midpoint of the inscription band for the move's rarity (Overclock 6.5% through Critical Mass 25%; Mythic uses 30%). The grid always hits. Jammed's miss rate is in the chemistry table, not in these win rates. Speed ties break to side 0, then slot. Each ordered pair is one fight, so a tie gives each species the first move once across the two directions. The census banks a turn when a move it can afford next turn has at least 1.5× the power of the chip it could press now.

| Chart | Band | Format | Load | HP | Median KO | Turn 1 | By turn 2 | Stall ≥ 8 | Draws |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| legacy | mid | 1v1 | bare | live | 3 | 5.9% | 40.4% | 0.0% | 0.0% |
| legacy | mid | 2v2 | bare | live | 2 | 28.7% | 92.6% | 0.0% | 0.0% |
| legacy | late | 1v1 | bare | live | 3 | 0.7% | 22.8% | 0.7% | 0.0% |
| legacy | late | 2v2 | bare | live | 2 | 18.4% | 80.1% | 0.0% | 0.0% |
| legacy | mid | 1v1 | potency | live | 2 | 11.0% | 61.0% | 0.0% | 0.0% |
| legacy | mid | 2v2 | potency | live | 2 | 43.4% | 97.1% | 0.0% | 0.0% |
| legacy | late | 1v1 | potency | live | 3 | 4.4% | 33.1% | 0.0% | 0.0% |
| legacy | late | 2v2 | potency | live | 2 | 22.8% | 87.5% | 0.0% | 0.0% |
| legacy | mid | 1v1 | bare | taper | 3 | 0.7% | 23.5% | 1.5% | 0.0% |
| legacy | mid | 2v2 | bare | taper | 2 | 19.1% | 77.9% | 0.0% | 0.0% |
| legacy | late | 1v1 | bare | taper | 4 | 0.0% | 9.6% | 4.4% | 0.0% |
| legacy | late | 2v2 | bare | taper | 2 | 7.4% | 58.8% | 0.0% | 0.7% |
| signature | mid | 1v1 | bare | live | 3 | 5.9% | 40.4% | 0.0% | 0.0% |
| signature | mid | 2v2 | bare | live | 2 | 30.1% | 91.9% | 0.0% | 0.0% |
| signature | late | 1v1 | bare | live | 3 | 1.5% | 22.8% | 0.7% | 0.0% |
| signature | late | 2v2 | bare | live | 2 | 19.9% | 79.4% | 0.0% | 0.0% |
| legacy multipliers only | mid | 1v1 | bare | live | 3 | 2.9% | 37.5% | 0.0% | 0.0% |
| legacy multipliers only | mid | 2v2 | bare | live | 2 | 27.2% | 92.6% | 0.0% | 0.0% |
| legacy, typeless excluded | mid | 1v1 | bare | live | 3 | 5.9% | 42.6% | 0.0% | 0.0% |

Type win rates are the share of fights that type's species won when they were side 0. A type with two species is the mean of its directed pairs. Dominant here means a mid 1v1 bare win rate at or above 60%. Dead means at or below 40%, or a type with no typed damaging button.

| Type | Mid 1v1 | Median KO | By turn 2 | Mid 2v2 | Late 1v1 | Mid 1v1 taper | Mid 1v1 potency | Signature mid 1v1 | Equal-stat chart |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Block | 87.5% | 3 | 25.0% | 68.8% | 81.2% | 81.2% | 81.2% | 87.5% | 58.3% |
| Bot | 81.2% | 3 | 18.8% | 75.0% | 81.2% | 81.2% | 75.0% | 75.0% | 58.3% |
| Frozen | 81.2% | 3 | 31.2% | 81.2% | 81.2% | 81.2% | 81.2% | 87.5% | 58.3% |
| Shard | 81.2% | 2 | 75.0% | 81.2% | 71.9% | 71.9% | 81.2% | 81.2% | 66.7% |
| Node | 68.8% | 3 | 25.0% | 68.8% | 68.8% | 68.8% | 68.8% | 68.8% | 66.7% |
| Mined | 53.1% | 2 | 56.2% | 56.2% | 56.2% | 59.4% | 56.2% | 50.0% | 58.3% |
| Glitched | 50.0% | 2 | 62.5% | 62.5% | 56.2% | 56.2% | 50.0% | 56.2% | 66.7% |
| Burned | 37.5% | 3 | 12.5% | 31.2% | 43.8% | 50.0% | 50.0% | 43.8% | 66.7% |
| Encrypted | 37.5% | 2 | 62.5% | 43.8% | 37.5% | 43.8% | 37.5% | 37.5% | 66.7% |
| Forked | 31.2% | 3 | 37.5% | 43.8% | 25.0% | 18.8% | 31.2% | 25.0% | 66.7% |
| Staked | 31.2% | 3 | 18.8% | 31.2% | 43.8% | 37.5% | 34.4% | 31.2% | 58.3% |
| Compressed | 25.0% | 4 | 6.2% | 18.8% | 25.0% | 18.8% | 12.5% | 25.0% | 66.7% |
| Gas | 9.4% | 2 | 53.1% | 9.4% | 3.1% | 6.2% | 9.4% | 9.4% | 66.7% |

Equal-stat is a power-46, 2 AP, melee hit of that type into HP 124, melee 58/52, speed tied, so each directed fight gives that type the first move. It is the chart without the kits. Those win rates run from 58.3% to 66.7%. A type that is wide in the species column and ordinary on this row is a kit problem.

Dominant at the 60% line, legacy mid 1v1 bare: Block, Bot, Frozen, Node, Shard.

Dead at the 40% line: Burned, Compressed, Encrypted, Forked, Gas, Staked. Types whose own-type coverage is 0 advantages: none.

Multipliers only, mid 1v1, median KO 3 and by turn 2 37.5%. Full legacy reactions: median 3, by turn 2 40.4%. Mid 2v2 is median 2 and by turn 2 92.6% with the multiplier alone, and median 2 and 92.6% with the status riders. The second attacker is what pulls 2v2 inside two turns. The riders do not.

The taper on mid 1v1 moves the median from 3 to 3 and by-turn-2 from 40.4% to 23.5%. That is the same shape the HP round already reported. This round does not ship it.

## (e) Chemistry value

The standard hit is power 46 into HP 124, attack 58, defense 52, roll 0.925, no crit. Bare it deals 48. Advantage deals 58. Swing is the HP-equivalent of one application on that body. Live means the legacy asset can apply it today.

| Output | Live | HP swing | What the number is |
| --- | --- | ---: | --- |
| Rugged | yes | 45 | Three live ticks, 1/16 then 2/16 then 3/16 of 124. The cap 15 is not reached. |
| Rugged signature | no | 14 | Two 6% ticks. A re-hit steps the second tick to 12%. |
| Shattered melee | yes | 39 | 8% current chip plus the Def −1 on the same hit, versus advantage with no drop. |
| Exposed | no | 8 | The granting hit's extra 15% on top of advantage. Later hits add the same 15% again. |
| Kindled | yes | 7 | One 6% tick. Kindling refreshes it once a turn. |
| Leaked | yes | 12 | 10% of max HP when that side acts. A partner on a leaked side pays it too. |
| Drip | yes | 21 | Three live heals. Signature is two. |
| Pumped | yes | 72 | Three banked AP. Priced at half of the 48-point hit, because the move costs 2. |
| Pumped signature | no | 24 | One tick. Node gives it to the ally. |
| Drained legacy | yes | 0 | End-step −1 against an empty AP pool. A 2 AP move that is spent every turn loses nothing. |
| Drained signature | no | 24 | Next regen is +1 instead of +2, so a 2 AP move waits a turn. |
| Taxed | no | 24 | Next move costs 3. With 2 AP the cast waits. Signature Gas only. |
| Discount | no | 24 | Saves 1 AP. Does not grant a second action. Signature Compressed only. |
| FOMO | yes | 7 | Melee Atk +1 on the granting hit and the next ones, minus three self ticks of 1/16. |
| Slowed | yes | 0 | Speed −2. No damage. It changes who moves first next turn. |
| Dusted | yes | 0 | Speed −3. Damage in the deterministic grid ignores the evasion. The speed is the effect. |
| Jammed | yes | 16 | Not in the win-rate grid. A 95% move at Accuracy −1 connects about two times in three, so about one hit in three is lost. |
| Firewall | yes | 17 | First projectile each turn, 30% off, for two turns. |
| Splinter legacy single | yes | 9 | +15% on the next single-target hit. |
| Splinter legacy spread | yes | 20 | An already-spread move is cut to 65%. This is a loss, not a buff. |
| Cascade Failure | yes | 10 | The 25% pop only on the third stack. One stack is 0. |
| Siphoned | yes | 14 | A quarter of one advantage hit, healed. |
| Corroded | yes | 30 | One round of melee Def −1. The second tick is reverted before the next hit. Ranged defense is untouched. |
| BacklashType | yes | 0 | Advantage damage only. The status applies nothing. |
| Defueled | yes | 0 | Removes one harmful chemistry status and leaves owned stages in place. |
| Anchored | yes | 0 | A spread loses its second target. On a single-target move the sticker is the whole effect. |
| Isolated | yes | 0 | Blocks ally help. This sim has no ally heal to block. |

How often the legacy reaction fired in the mid 1v1 bare grid (applications, not fights):

| Output | Applications |
| --- | ---: |
| Shattered | 46 |
| Drained | 38 |
| Jammed | 38 |
| Pumped | 36 |
| Dusted | 34 |
| Anchored | 32 |
| FOMO | 28 |
| Rugged | 22 |
| Isolated | 18 |
| BacklashType | 16 |
| Defueled | 16 |
| Drip | 12 |
| Leaked | 12 |
| Corroded | 10 |
| Splinter | 8 |
| Slowed | 8 |
| Siphoned | 8 |
| CascadeFailure | 6 |
| Firewall | 4 |

Dead cells with no pool move of the attack type, even counting typeless inheritance: 0. [C-MATRIX-N PASS]

Cells whose only typed producer is a single move: 15. Cells that fire only because a typeless move inherits the type: 0.

| Cell | Only typed move | Also inherited typeless |
| --- | --- | --- |
| Burned>Bot | `cinder_burst` | baseline_shot |
| Burned>Compressed | `cinder_burst` | baseline_shot |
| Burned>Frozen | `cinder_burst` | baseline_shot |
| Burned>Gas | `cinder_burst` | baseline_shot |
| Burned>Mined | `cinder_burst` | baseline_shot |
| Burned>Shard | `cinder_burst` | baseline_shot |
| Burned>Staked | `cinder_burst` | baseline_shot |
| Glitched>Block | `bug_payoff` | baseline_striker |
| Glitched>Burned | `bug_payoff` | baseline_striker |
| Glitched>Encrypted | `bug_payoff` | baseline_striker |
| Glitched>Node | `bug_payoff` | baseline_striker |
| Node>Compressed | `hammer_sync` | baseline_striker |
| Node>Forked | `hammer_sync` | baseline_striker |
| Node>Frozen | `hammer_sync` | baseline_striker |
| Node>Mined | `hammer_sync` | baseline_striker |

Readable means a player can see the arrow and know the next thing that happens. Advantage ×1.2 is readable. Rugged's escalating fraction is not, and the cap of 15 never shows up in a fight this short. Shattered's Def drop landing on the same hit is a surprise: the arrow and the damage are one event. Exposed, if the flag flips, has the same surprise. Legacy Drained reads as AP denial and then does nothing when AP is already spent. Splinter reads as a spread setup and, on Forkrook, lowers the spread. Backlash reads as a reaction and applies nothing; the code already calls that retired.

Prime and Surge stay off. A 1v1 cannot spend the sticker. This sim does not turn the flag on. The status guide already priced one Surge as half a hit of banked AP, and the streamline audit already says to leave the flag false. No new number here changes that.

## (f) Typed versus typeless

There are 61 typed damaging moves and 21 typeless damaging moves. [C-TYPELESS-N PASS] [C-MOVE-ASSETS PASS] [C-MOVE-POWER-PARITY PASS] [C-MOVE-AP-PARITY PASS]

Equal stats, attack = defense = 60, so the ratio is 1, chemistry off, one expected hit-count. Median of `floor(power × 0.925 + 1) × hits`.

| Rarity | Typed n | Typed median | Typeless n | Typeless median |
| --- | ---: | ---: | ---: | ---: |
| Common | 15 | 32 | 13 | 25 |
| Uncommon | 9 | 36 | 6 | 28 |
| Rare | 14 | 43 | 2 | 44 |
| Epic | 8 | 49 | 0 | n/a |
| Legendary | 10 | 53 | 0 | n/a |
| Mythic | 5 | 61 | 0 | n/a |

Typed median is above typeless median at Common and Uncommon. Epic and above have no typeless damaging moves. Rare is the row to look at, because the rule says a rare typeless move sits near a typed common, not near a typed rare.

| Rare typeless | AP | Power | Hits | Acc | Equal-stat damage | Typed common, same AP and target, median | In a pool | Line |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| `refined_slam` | 3 | 48 | 1 | 80 | 45 | 34 | no | Moves.csv:13 |
| `overdraw_snipe` | 3 | 46 | 1 | 85 | 43 | 34 | no | Moves.csv:18 |

Moves whose expected power is above the median typed peer of the same rarity, AP, and targeting: 4.

| Move | Rarity | AP | Expected power | Typed peer median | Above the best peer | Line |
| --- | --- | ---: | ---: | ---: | --- | ---: |
| `refined_striker` | Uncommon | 2 | 40.0 | 38.75 | no | Moves.csv:12 |
| `guardbreaker_combo` | Common | 2 | 35.0 | 34.0 | no | Moves.csv:16 |
| `refined_volley` | Common | 2 | 18.0 | 17.0 | yes | Moves.csv:19 |
| `refined_barrage` | Uncommon | 3 | 30.0 | 27.5 | yes | Moves.csv:21 |

Common typed single-hit 2 AP powers are 33, 34, 34, 36. Median 34. The built moves below use that median so a new common does not jump the shelf.

## (g) Proposals

Each block is a **PROPOSAL**. The before/after for a new button is the mid 1v1 where each fighter presses the best damaging move they can afford this turn, without banking for a heavier one. The main census above still banks when a move they can reach next turn has at least 1.5× the power, which is why a signature can hide a new common. Chart directions stay. No new named status. Pools stay at five moves and inside the band: a new common replaces a typeless common, and the signature stays the unique top.

**PROPOSAL.** Stop typeless inheritance. `ResolveAttackType` returns None when the move type is None, and chemistry treats None as neutral with no reaction. Leave `enableStab` false in the same change. The rows below are species whose best 2 AP move is typeless. The win rates are the banking census from section (d), so a species that skips that move to bank for a typed one does not move.

| Species | Button | Live win | Excluded win | Live median KO | Excluded median KO |
| --- | --- | ---: | ---: | ---: | ---: |
| kitsauto | `refined_striker` | 81.2% | 81.2% | 3 | 3 |
| cinislug | `baseline_shot` | 37.5% | 37.5% | 3 | 3 |
| validape | `baseline_striker` | 68.8% | 68.8% | 3 | 3 |
| rattlestake | `baseline_shot` | 12.5% | 25.0% | 3 | 3 |

Whole grid: median KO 3 → 3, by turn 2 40.4% → 42.6%.
Rattlestake is the census row that moves, 12.5% to 25.0%. Borrowing Staked was a penalty: that chart is resisted into five types. Cinislug and Validape do not move here because the census banks for a typed move and never presses the typeless common.

**PROPOSAL.** Add `ember_tap`, a Burned common ranged hit, power 34, 2 AP, accuracy 95, one hit, no rider. Put it on Cinislug in place of `baseline_shot`. Leave `cinder_burst` at 3 AP. Cinislug's body is Common, Kindling is the one-step Uncommon, Ember Wall stays the Legendary signature. ember_tap: cinislug win rate 37.5% → 68.8%, median KO 3 → 2.5, by turn 2 31.2% → 50.0%.

**PROPOSAL.** Do not also drop Cinder Burst to 2 AP in the same pass. cinder at 2 AP: cinislug win rate 37.5% → 68.8%, median KO 3 → 2, by turn 2 31.2% → 68.8%. That is the spike the earlier stack note warned about. The new 2 AP common is the build-out. The AP cut is not.

**PROPOSAL.** Add `stake_line`, a Staked common ranged hit, power 34, 2 AP, accuracy 95. Ranged, because Rattlestake's ranged attack is the high stat and a melee common would lose to Pulse Shot on that body. Put it on Rattlestake in place of `baseline_shot`. The signature stays `ap_reserve`. There is no Staked common to reuse. stake_line: rattlestake win rate 12.5% → 18.8%, median KO 3 → 3, by turn 2 25.0% → 25.0%.

**PROPOSAL.** Add `node_tap`, a Node common melee hit, same numbers, on Validape in place of `baseline_striker`. Validape is a starter, so the band rule is only that Hammer Sync stays the unique top rarity. node_tap: validape win rate 56.2% → 68.8%, median KO 3 → 3, by turn 2 25.0% → 31.2%.

**PROPOSAL.** Add `glitch_tap`, a Glitched common melee hit, same numbers, on Kreechank in place of `baseline_striker`. `bug_payoff` stays the Epic signature. glitch_tap: kreechank win rate 56.2% → 56.2%, median KO 2 → 2, by turn 2 62.5% → 62.5%. If that win rate does not move, Kreechank was already pressing `bug_payoff`, which is a 2 AP Epic. The common is the button for the turns before that signature is learned, which is the usual folio, not the full-pool greedy line.

**PROPOSAL.** Do not flip `chemistryOutputMode` to Signature in this pass. Signature mid 1v1 median KO is 3 against legacy 3, and mid 2v2 is 2 against 2. Forkrook's spreads still eat the 0.65 cut until the streamline exemption lands. Shipping the flag first makes Forked's own pool worse and turns every Shard advantage into same-hit Shattered. Both of those are already on other backlogs. This round's test is that the default asset still omits the field.

**PROPOSAL.** Do not edit the 57 advantage arrows. The equal-stat chart is the check. Burned's +3 and Shard's +2 are real and they are the aggressor roles the profile doc already states. The species win rates that scare are the kits (who has a 2 AP typed button, who is faster, who has Patience), not a missing arrow. Adding a Meme arrow would break the no-chemistry rule. Removing a Burned arrow to 'fix' Cinislug would hide the missing 2 AP common.

**PROPOSAL.** Leave the two typeless rows that beat their typed peers, `refined_volley` and `refined_barrage`, alone unless a later pass finds them in a learn pool. They are above the typed peer on expected power. Cutting them is a catalog edit, not a pool edit, and it collides with nothing in the four open backlogs only if they stay out of pools. The check is membership. If either id is in `SpeciesMovePools.csv`, drop its expected power to the typed peer median in the same rarity and AP. If it is not, do not touch the row in this pass.

Pool membership from this snapshot: `refined_volley` is not in a playable pool, `refined_barrage` is not, `refined_slam` is not, `overdraw_snipe` is not.

## (h) Ranked backlog

Sequenced so it does not take the files the other open backlogs already named. Streamline owns the Splinter 0.65 cut, Defueled's stage revert, the status catalog, and the flag flip. Burst owns the attack/defense ratio, Shattered and Exposed timing, and the second stamp. HP owns the taper and the damage factor, both of which this round also leaves alone. Prime and Surge owns the chip words and the marks flag. None of the rows below set `chemistryOutputMode`, edit species HP, or change `CalculateDamage`'s ratio.

| # | PROPOSAL | Impact | Effort | Where | Test |
| --- | --- | --- | --- | --- | --- |
| 1 | Typeless moves stay neutral. No STAB change. | Pulse Shot and the other inherited buttons stop carrying a type. Grid median KO 3 → 3. | S | `DamageCalculator.ResolveAttackType` | `TypelessMove_StaysNeutral` asserts a Burned user of `baseline_shot` into Gas is relation Neutral and applies no status. |
| 2 | `ember_tap` on Cinislug, replacing `baseline_shot`. Power 34, 2 AP, Burned, ranged. Cinder stays 3 AP. | Cinislug win rate 37.5% → 68.8%. | M | `Moves.csv` new row; `SpeciesMovePools.csv` cinislug; `Cinislug.asset` pool | `Cinislug_Turn1_TypedBurned` asserts the pool contains a Burned damaging move of AP 2 and rarity Common, and still contains `cinder_burst` at AP 3. |
| 3 | `stake_line` on Rattlestake, replacing `baseline_shot`. | Rattlestake win rate 12.5% → 18.8%. | M | `Moves.csv`; `SpeciesMovePools.csv` rattlestake; `Rattlestake.asset` | `Rattlestake_HasStakedCommon` asserts a Staked Common damaging move is in the pool and `ap_reserve` is still the unique top rarity. |
| 4 | `node_tap` on Validape, replacing `baseline_striker`. | Validape win rate 56.2% → 68.8%. | M | `Moves.csv`; `SpeciesMovePools.csv` validape; `Validape.asset` | `Validape_TypedCommon_SignatureUnchanged` asserts a Node Common damaging move is in the pool and `hammer_sync` is the only Legendary. |
| 5 | `glitch_tap` on Kreechank, replacing `baseline_striker`. | Kreechank win rate 56.2% → 56.2%. | M | `Moves.csv`; `SpeciesMovePools.csv` kreechank; `Kreechank.asset` | `Kreechank_TypedCommon_SignatureUnchanged` asserts a Glitched Common damaging move is in the pool and `bug_payoff` is the unique top rarity. |
| 6 | Do not set `chemistryOutputMode` on the default asset. | Keeps Forkrook off the 0.65 surprise and keeps same-hit Shattered off the Shard row until those backlogs land. | S | No asset edit. A guard test only. | `DefaultChemistry_StaysLegacy` asserts `CombatResolverConfig_Default` leaves the mode at Legacy and `enableChainMarks` false. |
| 7 | Do not edit advantage arrows, and do not add a Meme cell. | The equal-stat chart already encodes the aggressor roles. A new arrow would be a second balance pass on top of the kit fills. | S | No matrix edit. | `Matrix_Stays57_NoMeme` asserts 57 cells and zero cells whose attacker or defender is Meme. |
| 8 | If `refined_volley` or `refined_barrage` is added to a pool later, price it at or under the typed peer median first. This pass does not change them while they are out of every pool. | Protects "typed beats typeless" at the shelf without a drive-by power edit. | S | `Moves.csv` only if a pool row starts naming them. | `TypelessPeer_NotInPool_Or_UnderTypedMedian` asserts each of those ids is absent from `SpeciesMovePools.csv` or its expected power is ≤ the typed median for that rarity and AP. |

Order: 1 first, because 2–5 are typed buttons and should be measured after typeless stops pretending. 2–5 can land together; they touch different species rows. 6 and 7 are guards and can land any time. 8 is a tripwire, not a power edit.

## (i) Questions only Cronus can answer

| # | Question | Suggested default | What it blocks |
| --- | --- | --- | --- |
| Q1 | Is typeless inheritance still unwanted? | Yes. Neutral, no reaction, STAB stays off. | Row 1. A "no" means Pulse Shot is a legal typed attack and rows 2–5 are optional flavor. |
| Q2 | Build the four common typed buttons, or keep those species on typeless commons on purpose? | Build them. Empty shelf, not a pull. | Rows 2–5. |
| Q3 | Is power 34 the right common 2 AP single-hit body for those four? | Yes. It is the median of the typed common 2 AP single hits that already exist. | The new `Moves.csv` rows. A different number needs a new sim. |
| Q4 | Flip Signature after the Splinter spread exemption, or keep Legacy as the live chart for another round? | Keep Legacy until that exemption is in. | Row 6. A "flip now" collides with the streamline backlog and makes this round's guards wrong. |
| Q5 | Should live Drained, while Legacy remains the default, cut the next regen the way Signature already does? | No. Do not fork the body. It lands with the flag. | A yes is a `StatusProcessor` edit the streamline audit already described as Signature-only. |
| Q6 | Are the rare typeless moves (`refined_slam`, `overdraw_snipe`) allowed to sit near typed rares, as long as they are not in a learn pool? | Yes, while they are out of pools. The "near a typed common" rule is for moves a species can learn. | Row 8's scope. |
| Q7 | Is the 60% / 40% line the right dominant / dead cut for a type, given kits differ this much inside one type? | Use it only on the equal-stat chart. Species win rate is a kit number. | How later rounds name a broken type. |

## Check tally

**85 PASS / 0 FAIL / 85 checked.**

Tagged claims in this file are a subset. The script checks the full set, including move-asset parity, the learn-weight curve, the profile beat lists, and the signature parser.

