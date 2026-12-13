# Type matchups and chemistry — v6

**PROPOSAL** except where a line cites a decision already in the master. Docs only. No repo file was edited. No branch, no commit, no pull request.

Source of truth: the snapshot `cb_snap_r59_20261127_0119` (local tree, 2026-11-27 about 1:19 AM CST, uncommitted work included). The repo checkout was not used. `Docs/GameTheory/` was not read.

This round starts from V5 (`TYPE_CHEMISTRY_V5_ANALYSIS.md`, 2026-11-04) and does not repeat the move-cost, AI, AP-economy, or held-decision lenses. What changed in the data since that clock, and what V5 did not inventory, is the point: roster-weighted coverage, the full tick order, every secondary-type read, learn-pool service by type and tier, and status producers by the type that should own them.

`type_chemistry_v6_check.py` re-verifies every current-code claim. `type_chemistry_v6_sim.py` wrote every fight number. The fight clock is the package-N clock: raw HP tapered between 102 and 168, expected damage, roll 0.925, no crit, one damaging action per active, signature chemistry. Jitter seeds are `20261127` through `20261130`, ±3% on each hit.

Check tally: **66 PASS / 0 FAIL / 66 checked.**

## (a) Headline

The 57-arrow chart is still the role table, and the package-N fight lengths reproduce exactly: 1v1 104/272, 90/272, 52/272 and 2v2 240/272, 232/272, 202/272. Burned still advantages 11 of the 17 playable species and Shard 7, but Cinislug wins only 9/16 of mid 1v1 and Forkrook wins 0/16. The wide arrows are not the same thing as the kits. No species has a second type, so collapsing dual-typing changes no matchup. The code that still reads a secondary type is the fallout.

Two catalog sentences still describe a clock the resolver does not run. Splinter's summary says a 65% splash. The resolver focuses an existing spread at +15% and never reads the 0.65 factor. MEV Extract's card says an end-step drain. The clock cuts the next regens by 1. Both edits are text. The live-focus arm moves no KO.

Putting the attacker's signature back on the two retired Backlash cells (Burned into Bot, Bot into Mined) raises 2v2 mid from 232/272 to 234/272 and 2v2 late from 202/272 to 204/272. All four jitter seeds stay at 234 on 2v2 mid. That fails D-02. They stay retired.

Top recommendations, each a **PROPOSAL**:

1. Rewrite the Splinter summary to the live focus rule. Do not change `splinterSingleTargetDamageMultiplier` (1.15) and do not start applying the stored 0.65. The focus arm is +0 on every cell.
2. Rewrite the MEV Extract card and the `MEVExtracted` summary so they say the next regens are +1 instead of +2. Do not put the move in a pool. The learn-pool clock does not include it.
3. Point `debuff_script` at `BotSwarm` for 1 turn and clear the permanent Atk/Def stages. Leave it out of Kitsauto and every other pool. A free copy of that drop fails the gate (1v1 mid 108/272, 2v2 mid 234/272).
4. Leave the 57 arrows and the two Backlash cells. Restoring the signature fails both 2v2 gated cells, and the mid +2 does not jitter away.
5. When dual-typing is removed, stop reading `secondaryType` in chemistry, the PvP type filter, ruleset eligibility, and species lookup. Keep every species on its current primary. The roster collapse is +0. Do not author a second type before that removal.

## (b) Verification

```text
CB_SNAP=/tmp/cb_snap_r59 python3 type_chemistry_v6_check.py
CB_SNAP=/tmp/cb_snap_r59 python3 type_chemistry_v6_sim.py
```

**Tally: 66 PASS / 0 FAIL / 66 claims.**

| Id | What it locks |
|---|---|
| C01 | Fourteen types, Meme = 14 |
| C02–C06 | 57 cells, no Meme cell, no self cell, no mutual, Backlash on Burned→Bot and Bot→Mined |
| C07–C10 | Advantage ×1.2, resist ×0.8, STAB off, chain marks off, focus 1.15 stored and 0.65 stored |
| C11–C15 | Thirteen signatures, Meme has none, Backlash returns retired, the fight writes the signature, typeless inherits the primary, Exposed is the ×1.15 body |
| C16–C19 | Chemistry resolves before damage, Shattered chips inside that resolve, Splinter focuses a spread, the resolver never reads the 0.65 factor |
| C20–C26 | End-step order, Kindled before Rugged, recharge shares the duration pass, bench recharge, modifier context before chemistry, on-hit passives after damage |
| C27–C31 | Dual types sum to one flat relation, 19 species, every secondary is 0, 17 playable, Ghost is Meme at 0 HP |
| C32–C33 | Matrix beats match the type-profile lists; Burned advantages 11 playable species, Compressed 3 |
| C34–C42 | Equip ignores secondary; chemistry, STAB, the PvP filter, ruleset eligibility, and species lookup still read it; 19 files mention it; the equip file does not |
| C43–C49 | 214 moves, the WP8 ids are still absent, Rapid Strike is now an Uncommon power-10 priority spread, Gas Cloud drops Accuracy and Evasion, `relay_packet` has an empty CSV payload, MEV still says an end step, `debuff_script` is a permanent stage, `hype_train` is an empty power-52 |
| C50–C55 | Rapid Strike is not in Forkrook, Kitsauto's five is unchanged, every wild and starter pool passes the band, Node and Staked have no Common, Meme is in no playable pool, typed-common chip median 36 versus typeless-common 26 |
| C56–C66 | Six CSV-blank moves are engine moves by id, 61 statuses, Splinter's summary still says 65%, the profile-key gaps, FUD's only move is Encrypted, Frozen Assets in a pool is a Shard move, D-02 and the deferred dual-type removal |

Held items D-16, D-20, D-25, D-26, and D-32 are not on this clock. No proposal here equips one.

## (c) Type chart, chemistry inventory, tick order

Fourteen types. A cell in `TypeChemistryMatrix.asset` is Advantage and deals ×1.2. The reverse of a cell, with no cell of its own, is a resist and deals ×0.8. Anything else, including Meme and a type against itself, is ×1.0. [C02] [C03] [C07]

The live resolver keeps the arrow, retires a Backlash cell, and otherwise writes the attacker's one signature. Meme has no signature. [C11] [C12] [C13]

Off avg and taken avg include the mirror as ×1.0. `species_adv` is how many of the 17 playable species that type hits for ×1.2. Cofi and Ghost are off that count. [C29] [C33]

| Type | Beats | Weak to | Net | Off avg | Taken avg | Species adv | Species weak | Roster |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Node | Frozen, Forked, Mined, Compressed | Gas, Bot, Glitched, Shard | 0 | 1.000 | 1.000 | 5 | 6 | 1 |
| Gas | Node, Block, Staked, Bot | Encrypted, Burned, Frozen, Mined | 0 | 1.000 | 1.000 | 5 | 5 | 2 |
| Block | Burned, Forked, Shard | Gas, Mined, Compressed, Bot, Glitched | −2 | 0.971 | 1.029 | 4 | 7 | 1 |
| Encrypted | Gas, Burned, Frozen, Bot | Mined, Compressed, Glitched, Shard | 0 | 1.000 | 1.000 | 5 | 6 | 1 |
| Burned | Gas, Frozen, Mined, Staked, Compressed, Bot, Shard | Block, Encrypted, Forked, Glitched | +3 | 1.043 | 0.957 | 11 | 4 | 1 |
| Frozen | Gas, Staked, Bot, Glitched, Shard | Node, Encrypted, Burned, Mined, Compressed | 0 | 1.000 | 1.000 | 8 | 6 | 1 |
| Forked | Burned, Mined, Bot, Glitched | Node, Block, Staked, Shard | 0 | 1.000 | 1.000 | 5 | 6 | 1 |
| Mined | Gas, Block, Encrypted, Frozen, Staked | Node, Burned, Forked, Bot, Shard | 0 | 1.000 | 1.000 | 7 | 6 | 2 |
| Staked | Forked, Compressed, Shard | Gas, Burned, Frozen, Mined, Bot | −2 | 0.971 | 1.029 | 4 | 7 | 2 |
| Compressed | Block, Encrypted, Frozen | Node, Burned, Staked, Shard | −1 | 0.986 | 1.014 | 3 | 6 | 1 |
| Bot | Node, Block, Mined, Staked, Glitched | Gas, Encrypted, Burned, Frozen, Forked | 0 | 1.000 | 1.000 | 7 | 6 | 1 |
| Glitched | Node, Block, Encrypted, Burned | Frozen, Forked, Bot, Shard | 0 | 1.000 | 1.000 | 4 | 5 | 1 |
| Shard | Node, Encrypted, Forked, Mined, Compressed, Glitched | Block, Burned, Frozen, Staked | +2 | 1.029 | 0.971 | 7 | 5 | 2 |
| Meme | none | none | 0 | 1.000 | 1.000 | 0 | 0 | 0 |

Burned is one species and eleven good targets. Compressed is one species and three. That is the role table the profiles asked for, weighted by who is actually on the roster. [C32] [C33]

### Reactions

Trigger for every row: a damaging hit whose attack type has an advantage cell into the defender. Chemistry runs before damage, so Shattered's chip and Def drop, and Exposed's ×1.15, are on the granting hit. A Backlash cell keeps ×1.2 and applies nothing. One reaction per action per side. [C06] [C12] [C16] [C17]

| Type | Status | Who | Dur | What the fight runs | When |
| --- | --- | --- | ---: | --- | --- |
| Node | Pumped | ally, or self if alone | 1 | +1 AP | End step, after Kindled |
| Gas | Taxed | foe | 1 | Next move costs +1 AP, then the surcharge is consumed | The foe's next move |
| Block | Anchored | foe | 1 | Next damaging move is one target, then it is consumed | That move |
| Encrypted | Jammed | foe | 1 | Accuracy −1, owned by the status | On the hit; the stage ends with the status |
| Burned | Rugged | foe | 2 | 6% of max HP, 12% if the same burn is reapplied | End step, after Kindled. Not on Burned→Bot |
| Frozen | Slowed | foe | 1 | Speed −2 | On the hit; the stage ends with the status |
| Forked | Splinter | self | 1 | The picked foe of a later spread takes ×1.15. A one-target move keeps Splinter | That spread. The 65% splash does not run |
| Mined | Pumped | self | 1 | +1 AP | End step. Bot→Mined applies nothing when Bot is the attacker |
| Staked | Drip | self | 2 | Heal 6% of Core | End step |
| Compressed | Discount | self | 1 | Next move costs 1 less, not on a recharge move | The attacker's next move |
| Bot | Drained | foe | 1 | Next regen is +1 instead of +2 | Turn start. Not on Bot→Mined |
| Glitched | Exposed | foe | 1 | ×1.15 damage taken, same read as Exploit Mark | The granting hit and later hits while it holds |
| Shard | Shattered | foe | 1 | 8% of current HP, leaving at least 1, and Def −1 | Inside chemistry resolve, before the hit's damage |
| Meme | none | — | — | No cell and no signature | Never |

Catalog durations are longer for Pumped (3), Rugged (3), Drip (3), Jammed (2), and Slowed (2). The fight uses the override above. Drained's catalog duration is already 1. Rugged's catalog fraction is 0.0625. [C25] [C58]

Since V5, `rapid_strike` is an Uncommon Forked power-10 priority spread, not the Rare power-24 single hit that check locked. It is not in Forkrook. `gas_cloud` now drops Accuracy and Evasion, and it is still power 0. [C44] [C45] [C50]

### Tick order

The design rule is that move, modifier, and passive ticks resolve before chemistry and status ticks. The end step does that for the scheduled passive and for mitigation and barrier timers. Two later timers are the ambiguity.

| Step | What runs | Versus the rule |
| --- | --- | --- |
| 1 | `EndOfTurn` passives | Before chemistry and status. Matches. [C20] |
| 2 | Mitigation timers, including walls | Modifier tick, before status. Matches. [C20] |
| 3 | Barrier timers | Modifier tick, before status. Matches. [C20] |
| 4 | Kindled, 6% of max HP | The move/passive burn, ahead of the chemistry burn. Matches. [C22] |
| 5 | Other status effects: Rugged, other DoTs, Drip, Pumped and Yield AP, per-turn stages | Chemistry and status. After steps 1–4. Matches. [C22] |
| 6 | Duration decrement, including `Recharging`, then stale AP adjustments | The move's recharge count shares this pass, after the chemistry damage. [C22] |
| 7 | `OnBuffExpired` passives | After the status tick that expired the buff. It is the reaction to that expiry. [C21] |
| 8 | Accuracy timers, then reactive-AP timers, then armed-window ticks | These modifier expiries run after the status pass. [C21] |
| 9 | Bench recharge only. Other statuses stay paused | Recharge ticks on the bench. Matches. [C21] |

On a damaging hit the order is different from the end step, and it is the one the chip needs: the modifier context is built, the hit is rolled, chemistry resolves, damage is calculated, then `OnHit` passives run. [C26]

**PROPOSAL.** Do not reorder steps 6 or 8 in this pass. Recharge and the accuracy timers do not deal the chemistry damage, and this clock does not model them, so a reorder has no measured KO to trade. The scheduled passive, the wall timers, and Kindled already land before Rugged. Leave `OnBuffExpired` after the expiry that causes it.

## (d) Dual-typing removal fallout

Every one of the 19 species assets has `secondaryType: 0`. There is no dual-typed row to collapse, and no primary to choose. The primary already on the asset is the one to keep. Ghost stays Meme. Cofi stays Staked and off the band. [C28] [C30]

| Species | Primary to keep | Secondary now | Coverage change if the field is ignored |
| --- | --- | ---: | --- |
| Validape | Node | 0 | none |
| Deghoul, Balloom | Gas | 0 | none |
| Blockwyrm | Block | 0 | none |
| Keyper | Encrypted | 0 | none |
| Cinislug | Burned | 0 | none |
| Gilarime | Frozen | 0 | none |
| Forkrook | Forked | 0 | none |
| Minefolk, Kodiax | Mined | 0 | none |
| Hopoch, Rattlestake, Cofi Lootwak | Staked | 0 | none |
| Humpacked | Compressed | 0 | none |
| Kitsauto | Bot | 0 | none |
| Kreechank | Glitched | 0 | none |
| Crackett, Marrowhead | Shard | 0 | none |
| Ghost | Meme | 0 | none |

Equip already ignores the secondary type. A typed move matches the primary, the entangled type on that specimen, or any type when the primary is Meme, plus the per-species off-type exceptions. The Kodiax fixture sets a Gas secondary and still refuses a Gas move that is not the off-type exception. [C34] [C40] [C63]

These paths still read it. Nineteen files mention the field. The equip rule is not one of them. [C42]

| Path | What a non-zero secondary would do | After removal |
| --- | --- | --- |
| `ChainlingInstance.GetResolvedTypes` | Chemistry sees primary and secondary, unless a coating replaces both | Primary only, coating still replaces it |
| `ChemistryResolver.EvaluateRelation` | Each defender type adds +1 for an advantage cell and −1 for a resist. The sum collapses to one of Advantage, Neutral, or Resisted. The first advantage owns the reaction, and a mixed pair becomes Neutral and applies nothing | The cancel cannot happen |
| `DamageCalculator` STAB | Would count the secondary. `enableStab` is 0, so it does not run | Delete the read with the field |
| `PvpEligibilityEvaluator` type rule | The filter unions the secondary | Primary only, matching equip |
| `CombatRulesetSO.IsChainlingEligible` | A ruleset type matches the secondary | Primary only |
| `SpeciesDatabaseSO` | A type query returns a species whose secondary matches | Primary only |
| Tests | `SpeciesMovePoolRulesTests` pins the equip refusal. `CombatChemistryReactionRedesignTests` pins two advantages collapsing to one ×1.2 | Keep the equip pin. Retire the dual-defender chemistry test with the field |

Entangled type is not a second species type. It is per specimen, and equip already counts it. Coating is not a species type either: while it is up, chemistry sees only the coat. Both coating statuses are deprecated and have no producer. Removing `secondaryType` does not remove either of those. [C34] [C35]

The snapshot contains no `equip_rules` export, so the server mirror is not in this tree to re-verify. The client rule is the one above. The master already says the server check should mirror equip and ignore the secondary. [C64] [C65]

**PROPOSAL.** Keep every primary in the table. Do not pick a different one. The removal work item stops the five reads. Until that lands, do not set a secondary on any species: a resist on the second type would erase an advantage and its signature. The fight clock cannot show a delta, because there is no second type to drop. [C27] [C28]

## (e) Learn-pool service by type and tier

The band is a hard constraint. Wild pools are three moves at the body tier or lower, one at that tier or one step higher, and a signature that is strictly the highest rarity. Starters only have to keep a unique top rarity. Ghost and Cofi stay outside the band. Every wild and starter pool already passes. No new move definition is allowed. [C52] [C53]

Counts are catalog / playable-pool. Playable pools are the wild bodies and the three starters. Ghost and Cofi are excluded. `c` is the catalog, `p` is unique moves sitting in those pools.

| Type | Common | Uncommon | Rare | Epic | Legendary | Mythic | Read |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Typeless | 26/6 | 14/2 | 14/1 | 4/0 | 1/0 | 0/0 | The common hit for types with no common of their own |
| Node | 0/0 | 6/3 | 1/0 | 3/0 | 2/1 | 0/0 | No Common exists. Validape's basic hit is typeless |
| Gas | 2/2 | 2/1 | 2/0 | 2/2 | 1/0 | 1/0 | Both species are Common bodies. Their signatures are Epic and power 0 |
| Block | 3/1 | 1/1 | 2/1 | 4/1 | 1/1 | 0/0 | Blockwyrm's Legendary body carries the high signature |
| Encrypted | 4/3 | 2/1 | 1/0 | 2/0 | 1/1 | 0/0 | Keyper's band is full of Encrypted commons |
| Burned | 2/2 | 3/1 | 2/0 | 2/0 | 2/1 | 0/0 | Cinislug's signature is the wall, not a hit |
| Frozen | 5/2 | 1/1 | 3/1 | 0/0 | 2/1 | 0/0 | No Epic in the catalog |
| Forked | 2/2 | 4/1 | 1/1 | 2/0 | 2/1 | 2/0 | Two Mythics, neither in the pool. Rapid Strike is the Uncommon priority spread and it is candy |
| Mined | 2/2 | 2/1 | 4/3 | 1/0 | 1/1 | 0/0 | The heaviest Rare presence in a playable pool |
| Staked | 0/0 | 3/1 | 3/2 | 4/0 | 3/2 | 0/0 | No Common exists. The plan already says so |
| Compressed | 6/3 | 0/0 | 2/1 | 0/0 | 1/1 | 0/0 | Six of nine moves are Common. No Uncommon and no Epic |
| Bot | 5/2 | 3/1 | 2/0 | 2/1 | 1/0 | 0/0 | Kitsauto's signature is Epic. The Legendary denial move is candy |
| Glitched | 2/2 | 1/1 | 2/0 | 2/1 | 1/0 | 3/0 | Three Mythics, none in the pool |
| Shard | 1/1 | 2/0 | 4/3 | 2/1 | 2/1 | 0/0 | No Uncommon in a playable pool |
| Meme | 3/0 | 1/0 | 0/0 | 0/0 | 1/0 | 5/0 | Nothing in a playable pool. Five Mythics |

On expected chip (power × average hits), typed commons sit at a median of 36 and typeless commons at 26, across 15 and 13 damaging moves. Typed commons beat typeless commons on that chip. The two rare typeless hits are `refined_slam` (48, 3 AP) and `overdraw_snipe` (46, 3 AP). That is the "rare typeless near a typed common" band, and it belongs to the cost curve. This round does not retune those powers. A power raise is the direction D-02 rejects. [C55]

The six CSV rows with an empty payload are not empty moves. The resolver already runs them by id: position swap, the two AP transfers, damage intercept, effect relay, and `relay_packet` (one General status moved between allies). Filling the CSV status cell on top of that id would stack a second apply where the resolver also writes stages. Leave the cells empty. Do not add `relay_packet` to Validape. The plan leaves that membership. [C46] [C56] [C66]

**PROPOSAL.** Do not add a Node Common or a Staked Common. The plan bars new move definitions, records that Staked has no Common, and leaves Validape's five. The typeless commons in those slots are the service, not a hole to fill with a new id.

## (f) Status producer gaps by type

A profile key with no move of that type is the gap. Chemistry signatures are a producer when the type lands an advantage, and they are marked that way. "Pool" means some species list, including Cofi. Candy means the move exists and no list contains it.

| Type | Key | Same-type move | In a pool | What covers it today |
| --- | --- | --- | --- | --- |
| Node | HODLed, Immovable | none | — | Staked `yield_spike` (Hopoch's signature). Block `immovable_stance` |
| Gas | Gas Spike | `fuel_surge`, Mythic | no | Candy. Balloom's signature is Gas Cloud, power 0 |
| Gas | MEV Extracted | none | — | Bot `mev_extract`, candy, and the card says the wrong clock |
| Block | HODLed | none | — | Staked, as above |
| Block | Immovable | `immovable_stance` | Blockwyrm | On the type that owns it |
| Block | 51% Attacked | `majority_pressure`, Epic | no | Candy |
| Encrypted | Encrypted Seal | `proof_shield` | no | Candy |
| Encrypted | MEV Extracted | none | — | The Bot card |
| Burned | Burned Tokens | `deflation_mark` | no | Candy. Cinislug learns Kindling, not the mark |
| Burned | FUD | none | — | `verification_lock` is Encrypted |
| Frozen | Frozen Assets | `lock_assets` | no | `partition_shot` is in Marrowhead, and it is Shard |
| Frozen | HODLed | none | — | Staked |
| Forked | Splinter | chemistry only | signature | The focus rule. No move writes the status |
| Mined | FOMO | none | — | Dormant. No move. A free copy fails the gate in the earlier producer pass; this round does not re-grant it |
| Staked | HODLed | `yield_spike` | Hopoch | On the type |
| Staked | Yield | `yield_cycle` | no | Candy, plus a typeless and a Mined card, also candy |
| Compressed | — | Discount is the signature | signature | The profile cell is empty |
| Bot | Bot Swarm, MEV, Thread Lock | `bot_swarm`, `mev_extract`, `thread_lock` | no | All candy. Kitsauto's five has none of them |
| Glitched | Glitched Mind | `crash_routine`, Legendary | no | Candy. Exposed is the signature |
| Glitched | Exploit Mark | none | — | `exploit_window` is in Minefolk, and it is Mined |
| Shard | Shard Partition | `shard_partition` | Crackett | On the type |
| Meme | Staggered | none | — | `bug_fix` is in Kreechank, on self, and it is Glitched |
| Meme | Surging | none | — | `risk_spike` is Forked candy. `hype_train` is an empty Meme Legendary |

Eleven keys have no move of the owning type: Node's HODLed and Immovable, Gas's MEV, Block's HODLed, Encrypted's MEV, Burned's FUD, Frozen's HODLed, Mined's FOMO, Glitched's Exploit Mark, and Meme's Staggered and Surging. [C59] [C60] [C61]

**PROPOSAL.** Do not add a move for any of the eleven. HODLed, Immovable, Frozen Assets, Exploit Mark, and Staggered already reach a learn pool on a different type, and opening a second pool slot means breaking a band that already passes. FOMO stays unproduced. FUD stays on the Encrypted move until Cronus says otherwise.

**PROPOSAL.** The three text or payload edits in section (a) are the whole producer change: Splinter's sentence, MEV's sentence, and `debuff_script` pointing at Bot Swarm for one turn. None of those three moves enters a learn list.

## (g) Sim results

Seventeen playable species, mirrors excluded, 272 ordered pairs. Cofi and Ghost are off the clock. One damaging action per living active. A fight ends on the first KO, cap 12. The baseline orders by Speed, then team, then slot. Team 0 wins a speed tie. Across the six cells, team 0 acts first in 822 of 1632 fights. Rider casts, a move that carries a stage or a status, are 3320. Signature applications are 3616: Pumped 628, Taxed 424, Shattered 360, Rugged 340, Splinter 338, Drip 304, Drained 252, Slowed 248, Discount 240, Jammed 176, Exposed 158, Anchored 148.

### Baseline, package N

The reproduced counts match the published ceiling on every cell. Mid and late are the gate. Early is reported.

| Format | Band | KOs by t2 | Share | Mean | Median | Past 7 | Published | Delta |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1v1 | early | 104/272 | 0.3824 | 2.9118 | 3.0 | 0.0000 | 104 | +0 |
| 1v1 | mid | 90/272 | 0.3309 | 3.1471 | 3.0 | 0.0074 | 90 | +0 |
| 1v1 | late | 52/272 | 0.1912 | 3.6471 | 3.0 | 0.0147 | 52 | +0 |
| 2v2 | early | 240/272 | 0.8824 | 1.7941 | 2.0 | 0.0000 | 240 | +0 |
| 2v2 | mid | 232/272 | 0.8529 | 1.8603 | 2.0 | 0.0000 | 232 | +0 |
| 2v2 | late | 202/272 | 0.7426 | 2.1176 | 2.0 | 0.0000 | 202 | +0 |

Equal-stat bodies, one power-46 hit, both directions, mid: Burned 16/26, Shard 15/26, every net-zero type including Meme 13/26, Compressed 12/26, Block and Staked 11/26. Twelve of those 182 fights end by turn 2. The chart ranking is the equal-stat ranking. The species ranking is not.

Mid 1v1 species wins, team 0: Block 13/16, Frozen 13/16, Shard 23/32, Bot 11/16, Node 10/16, Mined 19/32, Burned 9/16, Glitched 9/16, Staked 14/32, Encrypted 6/16, Gas 7/32, Compressed 2/16, Forked 0/16. Mid 2v2: Frozen 15/16, Bot 14/16, Shard 24/32, Block 11/16, Glitched 10/16, Node 10/16, Mined 18/32, Staked 14/32, Encrypted 5/16, Burned 4/16, Compressed 4/16, Gas 6/32, Forked 1/16. Forkrook's spreads are the low powers. Live focus does not change that row.

### D-02 by proposal

A gated cell fails when its by-turn-2 count is higher than the reproduced baseline. Early is reported and not gated.

| Arm | What it changes | 1v1 mid | 1v1 late | 2v2 mid | 2v2 late | Gate |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| Baseline | Live signature chart | 90 | 52 | 232 | 202 | Match |
| Live focus | Splinter is +15% on the picked foe of a spread, no 0.65 splash | 90 | 52 | 232 | 202 | Pass. +0 on every cell, including early |
| Dual-type collapse | Ignore secondary. Every species is already 0 | 90 | 52 | 232 | 202 | Pass. Identical |
| MEV sentence | Card text only | 90 | 52 | 232 | 202 | Pass. Identical |
| `debuff_script` not in a pool | Kitsauto stays the five it has | 90 | 52 | 232 | 202 | Pass. Identical |
| Planned speed | Everyone commits, then Speed order. The control for the next row | 88 | 52 | 226 | 200 | Pass. Longer than the sequential clock |
| Priority block | Same commit, Quick Jab first. 62 priority casts | 88 | 52 | 226 | 200 | Pass. +0 versus planned speed on every gated cell |
| Backlash signatures | Burned→Bot gains Rugged, Bot→Mined gains Drained | 90 | 52 | 234 | 204 | **Fail.** +2 and +2 |
| Free permanent Atk/Def −1 | The foe starts dropped, nobody paid | 108 | 54 | 234 | 203 | **Fail.** Four gated cells |
| Free timed Atk/Def −1 | The drop reverts after turn 1, nobody paid | 99 | 49 | 235 | 201 | **Fail.** 1v1 mid +9, 2v2 mid +3 |

The two text edits and the off-pool `debuff_script` retarget do not shorten a fight. The free drop does, which is why Bot Swarm stays off damaging hits. Restoring Backlash shortens 2v2. Quick Jab's priority block does not, once the commit-all order is the control. The support priority moves in pools (Ice Wall, Ember Wall, Compound Barrier, Buffer Barrier, Blockade) are power 0, so this clock never casts them. That is the wall pass, not this one. [C62]

### Seed spread

Four seeds, ±3% on every hit. Unjittered 1v1 mid is 90. The seeds land at 91, 92, 91, and 90. Unjittered 2v2 late is 202. The seeds land at 202, 201, 202, and 203. The noise on this clock is about two 1v1 mid fights and one 2v2 late fight, in the longer direction as often as the shorter.

Backlash 2v2 mid is 234 on all four seeds, against 232. That +2 does not fall back into the baseline. 2v2 late lands at 204, 203, 204, and 205. The late cell touches the baseline noise and the mid cell does not. Both gated 2v2 cells fail in the unjittered grid. It does not ship.

## (h) Paste-ready handoff

**PROPOSAL.** No matrix edit. No learn-pool edit. No new move id. No power change.

`Docs/Specs/Combat/Data/Statuses.csv`

- `Splinter` effect summary becomes: "Your next spread hits the picked foe for 15% more. A one-target move keeps this for a later spread."
- `MEVExtracted` effect summary becomes: "Next two turn-start regens are reduced by 1."

`Docs/Specs/Combat/Data/Moves.csv`

- `mev_extract` description becomes: "The foe's next two turn-start regens are +1 instead of +2. You do not gain that AP." Status token stays `MEVExtracted:2:1.0:`.
- `debuff_script`: clear `StageChanges`. Set `StatusEffects` to `BotSwarm:1:1.0:`. Description becomes: "Foe loses Atk and Def. It holds through this turn and expires at the end of the next turn."

Do not fill the CSV payload on `position_swap`, `ap_donation`, `ap_redistribution`, `damage_intercept`, `effect_relay`, or `relay_packet`. The resolver already runs them by id.

Do not add `debuff_script`, `mev_extract`, `bot_swarm`, `thread_lock`, `fuel_surge`, `lock_assets`, `hype_train`, or `rapid_strike` to a species list.

Guard, if a later pass touches the matrix:

- Keep Burned → Bot and Bot → Mined as status Backlash (status id 118). `TryGetReaction` keeps returning `ChemistryRuleException.Retired` for those two.
- Acceptance: the N clock stays 1v1 104/272, 90/272, 52/272 and 2v2 240/272, 232/272, 202/272. The restore arm is the failure to avoid: 2v2 mid 234/272 and 2v2 late 204/272, and 2v2 mid stays 234 on seeds 20261127–20261130.

Dual-type removal, when that work item is scheduled, not in this data pass:

- Stop reading `secondaryType` in `GetResolvedTypes`, the STAB check, `PvpEligibilityEvaluator`'s type rule, `CombatRulesetSO.IsChainlingEligible`, and `SpeciesDatabaseSO`.
- Leave equip as it is. It already uses primary, entangled, and Meme.
- Do not change any species' `primaryType`. Every `secondaryType` is already 0.

## (i) Findings, recommendations, questions

### Key findings

1. The package-N ceiling still reproduces on this snapshot: 1v1 104/90/52 and 2v2 240/232/202 out of 272. [sim baseline]
2. Burned advantages 11 playable species and wins 9/16 in mid 1v1. Shard advantages 7 and wins 23/32. Forked wins 0/16 and 1/16. The chart and the kits are different rankings. [C33] [sim]
3. End-step passives, mitigation, and barriers already run before chemistry and status damage. Accuracy and reactive-AP timers run after that pass. [C20] [C21] [C22]
4. No species is dual-typed. Chemistry, the PvP filter, and ruleset eligibility would still honor a secondary if one were authored, and a resist on that second type would cancel the primary's advantage. Equip would not. [C27] [C34] [C37]
5. Node and Staked have no Common in the catalog. Meme has no move in a playable pool. The bands that exist all pass. [C52] [C54]
6. Splinter's summary and the MEV card describe a clock the resolver does not run. The 0.65 factor is stored and unread. [C10] [C19] [C47] [C57]
7. A free Atk/Def drop shortens fights. Restoring the two Backlash signatures shortens 2v2, and the mid +2 is stable across the four seeds.

### Top recommendations

1. **PROPOSAL.** Fix the Splinter sentence. Leave the 1.15 focus number.
2. **PROPOSAL.** Fix the MEV sentence. Leave the move in candy.
3. **PROPOSAL.** Make `debuff_script` apply Bot Swarm for one turn. Do not add it to a pool, and do not put the drop on a damaging hit.
4. **PROPOSAL.** Leave the 57 arrows and the retired Backlash cells.
5. **PROPOSAL.** On the dual-type removal, delete the secondary reads and keep every current primary. Do not add a Node or Staked Common.

### Questions only Cronus can answer

| # | Question | Default |
| --- | --- | --- |
| Q1 | Remove `secondaryType` in the deferred work item, or keep the field forever as long as it stays 0? | Remove the reads in that work item. Leave the serialized 0 until then. Do not change a primary. |
| Q2 | Node and Staked have no Common, and the plan filled those slots with typeless commons. Add a typed Common later? | No. New move definitions are barred, and Validape's five stays. |
| Q3 | FUD's only move is Encrypted, and the profile says Burned. Retype the move, or fix the profile sentence? | Leave `verification_lock` Encrypted. The profile line is the stale one. |
| Q4 | Accuracy timers and reactive-AP timers run after the status pass. Move them ahead of Rugged? | No. They do not change this clock. Kindled, the walls, and the end-step passives are already in front. |
| Q5 | Forkrook is 0/16 in mid 1v1 and 1/16 in mid 2v2, and live focus does not move the gate. Raise a spread's power? | No. That is a power raise, and the spreader's low chip is the kit. |
| Q6 | The two Backlash cells are advantage with no reaction. Restore the signature? | No. 2v2 mid goes to 234/272 on every jitter seed. |
| Q7 | Ghost is the only Meme primary, at 0 HP. Is entanglement the way a living fighter equips a Meme move? | Yes. Do not give Meme a chemistry row, and do not put `hype_train` on a learn list. |

## Check tally

**66 PASS / 0 FAIL / 66 checked.**
