# Spark 1 AP moves — Master V3 analysis

Every roster line, number, and pool note below is a **PROPOSAL**. No gameplay file was edited. No branch, commit, or pull request was opened.

Source of truth: the local snapshot extracted from `uploads/snapshot.zip` (Windows paths normalized). The GitHub checkout was not used. The prior round is `DRAIN_GUARD_ZERO_AP_COUNTERPLAY_ANALYSIS.md` (r47). Where that note and this snapshot disagree, this snapshot wins. `Docs/GameTheory` was not opened.

Reproduce every tagged line with:

```text
CB_SNAP=/tmp/chainbound_snap python3 spark_1ap_check.py
```

`spark_1ap_check.py` reads the snapshot and calls `spark_1ap_sim.py`. The sim reuses the snapshot's package-N body and the drain-aware clock in `Docs/Combat/Design/drain_guard_zero_ap_sim.py`. The run that backs this note finished in about 7 seconds and wrote `spark_1ap_check.out` (259 lines) beside the scripts. Tags (`ENGINE`, `AUDIT`, `BAND`, `SWAP`, `PRICE`, `BOARD`, `LADDER`, `NCLK`, `CELL`, `CHOICE`, `CASTS`) are lines from that run.

## Answer

Ship the seven Candy sparks Cronus already shaped in D-10, at the prices below, with no priority tag and no learn-pool edit. The snapshot has three damaging 1 AP moves and zero blank damaging rows, and every wild pool is already a legal five, so a new spark is a new Candy id. Equip stays by type: primary, entangled, or Meme, and typeless on anyone (`SpeciesMoveEquipRules.cs:40–50`).

On the package-N clock the seven sparks do not give back the HP package. 1v1 mid mean fight length moves from 3.596 to 3.603 turns (`dMean +0.007`). By-turn-2 stays 0.2279, under the reproduced ceiling 0.3309. Passes on that cell fall from 42 to 24. Pressing a 1 AP move on every turn, including turns that can pay for a real hit, lengthens 1v1 mid by 3.140 turns. That is a self-nerf, so the spam risk is a longer fight.

Sparks answer the bar that still has 1 AP. They do not answer a bar at 0, and Taxed still prices them at 2. Bot's Packet Skim stays the button the denial AI presses (260 casts in 1v1 mid, zero casts of a Bot damage spark while the skim is equipped). Replacing the skim with a power-17 Bot hit gives the denial package's extra length back. The spark does not trivialize Bot. Dropping the skim does.

## How the clock prices a hit

Package N is on for every arm. Half taper, HP picks at 3% of the raw base, Core HP for owner-scaled heals, DUR retier present in the model and unused on the C0 / C2 / late builds. That is the published M6 grid. Damage in the price table is the v3 expected hit: 21 rolls from 0.85 to 1.0, crit 6.25% at 1.5×, accuracy as a chance, STAB off, then divided by AP. The fight clock uses one roll, 0.925, and no crit, and it ends on the first KO.

The package-N mid board this snapshot actually produces is HP 157, Core 157, melee 60/54, ranged 56/50, speed 59 (`BOARD mid`). Late is HP 188, Core 181, melee 70/63, ranged 64/59, speed 67. Core equals max HP at mid because that build has no HP picks. The decision doc's older 136 HP board is the pre-N curve. Prices below use 157.

The reproduced no-drain clock matches the published by-turn-2 shares within 0.0004, one fight in 272 (`NCLK`, `NCLK_GAP`).

| Format | Band | Reproduced by-turn-2 | Published | Mean turns |
|---|---|---|---|---|
| 1v1 | early | 0.3824 | 0.382 | 2.912 |
| 1v1 | mid | 0.3309 | 0.331 | 3.147 |
| 1v1 | late | 0.1912 | 0.191 | 3.647 |
| 2v2 | early | 0.8824 | 0.882 | 1.794 |
| 2v2 | mid | 0.8529 | 0.853 | 1.860 |
| 2v2 | late | 0.7426 | 0.743 | 2.118 |

D-02's gate is mid and late by-turn-2 at or under those ceilings. This note also reports the paired mean against the drain-aware baseline. A negative `dMean` is a shorter fight.

Engine lines the check confirmed (`ENGINE`):

| Fact | Where |
|---|---|
| `power * (atk / def) * levelFactor * randomRoll + additive` | `DamageCalculator.cs:128` |
| Crit base 6.25%, multiplier 1.5 | `DamageCalculator.cs:356`, `CombatConstants.cs:30` |
| Roll 0.85–1.0, STAB off, mitigation floor 0.10, advantage 1.2 | `CombatResolverConfig_Default.asset:18–30` |
| Regen 2, cap 10 | `CombatConstants.cs:10–11`, `apPerTurn: 2` on the same asset |
| Drains floor at 0 | `CombatApService.cs:107` |
| A positive base cost floors at 1 after Taxed; a 0 cost stays at `max(0, cost + Taxed)` | `CombatActionEligibilityService.cs:379` |
| Swaps, then the PRIOR block, then the combat block | `CombatResolver.cs:1058–1062` |
| Inside a block, higher Speed goes first | `CombatResolver.cs:934–937` |
| Speed stages use `(2 + stage) / 2` | `ChainlingInstance.cs:484–487` |
| Typeless moves use the attacker's primary type | `DamageCalculator.cs:545–548` |
| Meme has no signature | `TypeChemistryMatrixSO.cs:195–216` |
| OnTargeted runs after AP is paid and before accuracy and damage | `CombatResolver.cs:1873`, `:2218`, comment at `:4429–4431` |
| End-of-turn passives run, then the status pass | `CombatResolver.cs:529` then `:542` |
| Recharge keeps ticking on the bench | `StatusProcessor.cs:320` |
| Drained cuts regen by 1 | `CombatConstants.cs:95` |

## 1. Inventory

214 moves, 18 pool rows, 19 species. 34 moves cost 0 AP. 54 cost 1 AP. Three of those 54 deal damage (`AUDIT`).

### Damaging 1 AP moves that exist today

| Move | Line | Type | Rarity | Power / acc | Priority | Tempo-VPA on the 157 board | Where it is learned |
|---|---|---|---|---|---|---|---|
| Quick Jab `baseline_jab` | `Moves.csv:4` | None | Common | 16 / 95 | PRIOR | 16.62 | Rattlestake, Crackett |
| Rapid Strike `rapid_strike` | `Moves.csv:117` | Forked | Rare | 24 / 95 | PRIOR | 24.69 | Candy only |
| Lean Hit `lean_hit` | `Moves.csv:156` | Compressed | Rare | 25 / 95 | none | 25.67 | Humpacked |

Quick Jab is in two learn lists, so the Candy pool does not offer it. Fourteen of the seventeen species the clock fights have no damaging 1 AP move in the pool (`POOL_DMG1 has=False` on everyone except Crackett, Humpacked, and Rattlestake). Cofi's pool has none either. Ghost has an empty pool and 0 HP and stays outside the clock.

Typed learnable tempo-VPA on this board, median of the distribution (`MEDIAN`):

| AP | Median | n |
|---|---|---|
| 1 | 25.67 | 1 (Lean Hit; Rapid Strike is Candy) |
| 2 | 19.67 | 21 |
| 3 | 19.14 | 8 |
| 4 | 18.40 | 3 |

The decision doc's 18.92 is the older curve. 19.67 is the number this snapshot's package-N board produces for typed learnable 2 AP moves. Lean Hit and Rapid Strike sit above it. That is the line this roster does not copy.

### 0 AP and 1 AP by type

Counts are every move of that cost, passives included (`AUDIT_TYPE`).

| Type | 0 AP | 1 AP | Damaging 1 AP | The 1 AP tool the type already has |
|---|---|---|---|---|
| None | 15 | 16 | 1 | Quick Jab, plus a bench of stage utilities at 1 AP |
| Node | 1 | 3 | 0 | AP Router, 1 AP, Candy, ally +2 (`Moves.csv:63`) |
| Gas | 2 | 3 | 0 | Transaction Tax, 1 AP, Epic, Deghoul's signature (`Moves.csv:71`) |
| Block | 1 | 4 | 0 | Immovable Stance, 1 AP, Rare, Blockwyrm |
| Encrypted | 1 | 2 | 0 | Key Rotation, 1 AP, Common, Keyper. Memory Leak is 2 AP |
| Burned | 1 | 1 | 0 | No 1 AP action in Cinislug's pool. Kindling is the 0 AP passive |
| Frozen | 2 | 3 | 0 | Chilling Retort and Cold Snap, both 1 AP utilities |
| Forked | 1 | 4 | 1 | Rapid Strike, Candy, priority |
| Mined | 0 | 1 | 0 | Exploit Window, 1 AP, Rare, Minefolk |
| Staked | 3 | 2 | 0 | AP Reserve, 0 AP, Rattlestake's signature. Rattlestake also learns Quick Jab |
| Compressed | 1 | 5 | 1 | Lean Hit. Streamlined Flow discounts other moves to a floor of 1 while HP is above 70% (`Moves.csv:159`, `CombatActionEligibilityService.cs:394–419`) |
| Bot | 1 | 4 | 0 | Packet Skim, 1 AP, Common, Candy (`Moves.csv:213`). Automated Pressure is the 0 AP OnTargeted passive (`Moves.csv:163`) |
| Glitched | 1 | 4 | 0 | Bug Fix and Defense Corrupt, both 1 AP, both in Kreechank |
| Shard | 2 | 1 | 0 | Isolation Tool, 1 AP, Common, Crackett and Marrowhead |
| Meme | 2 | 1 | 0 | No damaging 1 AP move. Meme's signature function returns false |

The four live 0 AP *actions* are AP Boost (Epic, typeless, +2 now, skips two turns, `Moves.csv:32`), Fuel Surge (Mythic, Gas, +3 now, Candy, `Moves.csv:70`), Crystal Focus (Common, Frozen, the card says "At 0 AP" and the gate columns are blank, Candy, `Moves.csv:116`), and AP Reserve (Legendary, Staked, Rattlestake's signature, `Moves.csv:144`). D-08's 0-cost Taxed exemption is not in `GetEffectiveApCost`. A Taxed 0-cost move costs 1 today (`LADDER taxed_on_0ap_cost=1`).

### Learn-pool bands

The rarity rule in `_plans/learn_pool_rarity_6d7ff36f.plan.md` is the constraint: a wild pool is five moves, three at the body tier or lower, one at that tier or one step higher, and a signature that is strictly the highest rarity. Starters keep a unique top rarity and skip the 3+1 count. Ghost and Cofi stay outside the rule.

Every wild pool in `SpeciesMovePools.csv` passes (`BAND ok=True`). The three starters pass once the exclusive signature is counted with the learn list: Cryo Ray is Gilarime's only Legendary, Fox Feint is Kitsauto's only Epic, Hammer Sync is Validape's only Legendary.

The plan file's replacement list and the CSV are not the same pool. The CSV, which is what the game imports, still has Kreechank's signature as Bug Payoff (Epic), Balloom's as Gas Cloud (Epic), Forkrook without Rapid Strike, and Minefolk with Extraction Hit. Those rows pass the band as they sit. This note holds the CSV fixed.

One off-type learn-list row is already live: Marrowhead (Shard) learns Precision Strike (Compressed) (`BAND_OFFTYPE`). New sparks stay on-type.

There is no empty tier slot. A pool placement replaces a move that already does something.

### Blank rows

Sixteen rows have no power, status, stage, utility, heal, or conditional (`AUDIT blank_payload=16 blank_damaging=0`). Ten are passives whose body is the move id (Fee Collector, Kindling, Uplink, Immutable Ledger, and the rest of that list). Six are support or utility moves the resolver special-cases (`position_swap`, the AP transfers, `damage_intercept`, `effect_relay`, `relay_packet`).

A spark cannot be built by filling a blank damaging stub. Filling one of those sixteen would erase a card that already has a job. The build-out preference, applied to this snapshot, ends at "leave those rows alone." The sparks are new Candy ids. That is an add. It is the add that leaves every learn list untouched, which is what D-10 and D-27 already require.

## 2. PROPOSAL roster

D-10's shape is the ship set: one more Compressed 1 AP hit, damaging 1 AP hits in three more types, two typeless 1 AP hits, and one rarer typed percent hit. Prices sit on the live 1 AP line. Commons match Quick Jab or sit one point over it. The two Uncommons are the moves that clear the 2 AP median and have to earn that on the clock. No new move has a priority tag. No new move has an authored rider. On an advantage hit the engine still applies the attacker's signature (`TypeChemistryMatrixSO.cs:198–216`), and a typeless move uses the wielder's primary type (`DamageCalculator.cs:548`). Core Drill is the exception: the percent hit does not roll chemistry, so it does not grant Mined's Pumped.

| Id | Name | Type | Rarity | Contact | Power | Acc | Per cast | VPA | vs 2 AP median 19.67 | Who equips | Pool slot |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `packed_shot` | Packed Shot | Compressed | Uncommon | Ranged | 19 | 95 | 19.84 | 19.84 | above | Compressed, Compressed-entangled, Meme | none |
| `ember_flick` | Ember Flick | Burned | Common | Ranged | 17 | 95 | 17.78 | 17.78 | under | Burned, Burned-entangled, Meme | none |
| `splinter_shot` | Splinter Shot | Shard | Uncommon | Ranged | 19 | 95 | 19.84 | 19.84 | above | Shard, Shard-entangled, Meme | none |
| `stake_tap` | Stake Tap | Staked | Common | Melee | 17 | 95 | 17.65 | 17.65 | under | Staked, Staked-entangled, Meme | none |
| `quick_shot` | Quick Shot | None | Common | Ranged | 16 | 95 | 16.72 | 16.72 | under | any | none |
| `twin_tap` | Twin Tap | None | Common | Melee, 2 hits of 8 | 8+8 | 95 each | 17.02 | 17.02 | under | any | none |
| `core_drill` | Core Drill | Mined | Epic | Melee | 10% of full max HP | 95 | 15.20 on the mid board | — | under Quick Jab on the median body | Mined, Mined-entangled, Meme | none |

Card text, all **PROPOSAL**:

- Packed Shot: "A cheap, steady ranged shot."
- Ember Flick: "A quick flick of embers."
- Splinter Shot: "A fast, precise shard shot."
- Stake Tap: "A quick, low-cost strike."
- Quick Shot: "A quick ranged poke."
- Twin Tap: "Strikes twice."
- Core Drill: "Deals 10% of the target's max HP, reduced by Walls and damage reduction. Ignores Attack and Defense."

Costed fallback, held unless a hit-roll resolver sim pushes by-turn-2 through the ceiling: the two Uncommons and the two typed commons drop to power 16, and Core Drill drops to 8%. Quick Shot and Twin Tap stay. On this clock the costed package and the 19/17 package share the same 1v1 mid mean.

### What each type gets

| Type | Ship | Signature the hit still applies on advantage | Why this is the whole type |
|---|---|---|---|
| None | Quick Shot, Twin Tap | The wielder's own signature, because the move is typeless | Quick Jab already exists and is priority. These two are the Candy copies a species that never learns Quick Jab can own |
| Compressed | Packed Shot, ranged | Discount (next move cheaper) | Lean Hit is the melee. Humpacked's Streamlined Flow already discounts a 2 AP move to 1 while healthy, so Packed Shot is the contact-free button for after that gate drops, and for a Compressed entanglement |
| Burned | Ember Flick | Rugged, 6% max HP | Cinislug's pool has no 1 AP action. The card does not add a second burn |
| Shard | Splinter Shot | Shattered, defense down | Isolation Tool stays the 1 AP utility. This is the hit |
| Staked | Stake Tap | Drip, a heal off Core | Rattlestake already learns Quick Jab. Stake Tap is the typed hit for Hopoch, Cofi's type, and a Staked entanglement. The leech is the signature, not an extra card line |
| Mined | Core Drill, chemistry off | none, on purpose | Pumped would be +1 AP at the end step (`hp_no_caps_sim.py` end step). A 1 AP move that also grants AP is an economy gift under D-02. The percent hit skips that |
| Forked | nothing new | Splinter, if Rapid Strike is the hit | Rapid Strike is already the rare priority 1 AP move, and it is Candy. Forkrook's step-up slot is Chain Arc |
| Gas | nothing new | Taxed, if a Gas spark existed | Transaction Tax is the 1 AP move, and it is the signature. A damaging Gas 1 AP move would be a second Taxed button |
| Encrypted | nothing new | Jammed | Keyper is the drainer. Memory Leak is the 2 AP signature. A 1 AP Encrypted hit would give the drainer a filler on the turns Leak is recharging |
| Bot | nothing new | Drained | Packet Skim is the 1 AP move. See the denial section |
| Frozen | nothing new | Slowed, and Slowed can skip the action (`slowedLoseActionChance: 0.25`) | A 1 AP Frozen hit would put that skip on the cheap button |
| Glitched | nothing new | Exposed, ×1.15 on the next hit | The amp is the reason a Glitched chip is above its power line |
| Block | nothing new | Anchored | Blockwyrm's 1 AP move is Immovable Stance. A cheap Block hit is a wall that also swings every turn |
| Node | nothing new | Pumped on an ally, which is +1 AP | Validape's membership stays. An ally AP gift on a 1 AP hit is a D-02 item by itself |
| Meme | nothing new | none | Meme equips every row above. Ghost stays out of the band |

### Pool slots, if Candy-only is reopened

These swaps are **PROPOSAL** and they conflict with the standing Candy-only decision. Each one deletes a filled move. The band result is from `SWAP`.

| Species | Body | Remove | Add | Band |
|---|---|---|---|---|
| Cinislug | Common | Pulse Shot, typeless Common, power 26 | Ember Flick, Common | passes. Ember Wall stays the Legendary signature |
| Rattlestake | Common | Pressure Point, typeless Common, power 26 | Stake Tap, Common | passes. Quick Jab stays, so the pool would hold two 1 AP hits. AP Reserve stays the signature |
| Marrowhead | Uncommon | Focus Shot, typeless Common, power 30 | Splinter Shot, Uncommon | passes. Uncommon is the body tier. Partition Shot stays the Rare step-up. Field Split stays the signature |
| Humpacked | Uncommon | Zipped Strikes, Compressed Common | Packed Shot, Uncommon | passes. Lean Hit stays the Rare step-up |
| Minefolk | Rare | Pulse Shot | Core Drill, Epic | passes. Epic is the one step above a Rare body. Deep Reap stays the Legendary signature |
| Kodiax | Uncommon | Body Check | Core Drill, Epic | fails. Epic sits above the Rare signature Ore Strike, and it is two steps above the body |

Forkrook cannot take Rapid Strike without a second move above Uncommon, unless Chain Arc is the move removed. That pull is not in the table.

## 3. D-02, fight length

Neutral on this note means the paired mean is at least −0.10 turns versus the drain-aware baseline, and mid/late by-turn-2 stays at or under the N ceiling. The ceiling is the decided gate. The tenth of a turn is only a report.

1v1 mid is the main cell. `dMean` is the package minus the drain-aware baseline.

| Package | Mean | dMean | By-turn-2 | Ceiling 0.3309 | 0-AP rate | Starve | Passes | Fizzles |
|---|---|---|---|---|---|---|---|---|
| baseline | 3.596 | 0 | 0.2279 | pass | 0.0123 | 0.0225 | 42 | 70 |
| sparks (the ship list) | 3.603 | +0.007 | 0.2279 | pass | 0.0122 | 0.0122 | 24 | 70 |
| sparks_cost | 3.603 | +0.007 | 0.2279 | pass | 0.0122 | 0.0122 | 24 | 70 |
| priority (same list, PRIOR on) | 3.603 | +0.007 | 0.2279 | pass | 0.0122 | 0.0122 | 24 | 70 |
| full_types (a 17-power spark in every skipped type too) | 3.603 | +0.007 | 0.2279 | pass | 0.0122 | 0.0122 | 24 | 70 |
| spam (always the 1 AP hit when one is affordable) | 6.735 | +3.140 | 0.0000 | pass | 0.0005 | 0.0005 | 2 | 4 |
| pool (the band-legal pulls) | 3.566 | −0.029 | 0.2279 | pass | 0.0124 | 0.0175 | 32 | 62 |
| dsg (Double-Spend Guard only) | 3.588 | −0.007 | 0.2426 | pass | 0.0000 | 0.0215 | 40 | 70 |
| decided (guard + zero-AP trio + sparks + Keepalive) | 3.574 | −0.022 | 0.2500 | pass | 0.0000 | 0.0000 | 0 | 70 |

Gated cells for the ship list and the stack:

| Package | Cell | Mean | dMean | By-turn-2 | Ceiling | Gate |
|---|---|---|---|---|---|---|
| sparks | 1v1 late | 4.191 | +0.022 | 0.1176 | 0.1912 | pass |
| sparks | 2v2 mid | 2.118 | 0.000 | 0.7206 | 0.8529 | pass |
| sparks | 2v2 late | 2.426 | −0.007 | 0.5956 | 0.7426 | pass |
| decided | 1v1 late | 4.154 | −0.015 | 0.1397 | 0.1912 | pass |
| decided | 2v2 mid | 2.110 | −0.007 | 0.7279 | 0.8529 | pass |
| decided | 2v2 late | 2.419 | −0.015 | 0.5956 | 0.7426 | pass |
| spam | 1v1 late | 7.919 | +3.750 | 0.0000 | 0.1912 | pass |
| pool | 1v1 late | 4.184 | +0.015 | 0.1176 | 0.1912 | pass |

Every gated cell in every package passed. The ship list lengthens 1v1 mid by 0.007 turns. The shortening that does show up is the pool pulls, −0.029 on 1v1 mid, and the decided stack, −0.022. Both sit inside the tenth-of-a-turn report, and both stay under the ceiling. The stack's by-turn-2 rise (0.2279 to 0.2500) is 0.081 under the ceiling. r47 measured the same stack at the same two figures.

What the casts say on 1v1 mid (`CASTS sparks`): Quick Shot 18, Twin Tap 22, Stake Tap 12. Ember Flick, Splinter Shot, Packed Shot, and Core Drill do not appear. The optimal chooser takes them only when they beat the species' real hit or when that hit is unaffordable. Across all six cells the chooser picked a proposal spark 152 times while holding 2 or more AP, and 96 times while holding exactly 1 (`CHOICE sparks`). The rich clicks are the D-02 exposure. They did not shorten the mean.

Core Drill on full max HP, 10%, melee mitigation, one half-up round, then accuracy 95 (`PRICE_SHIP`, `BODY`):

| Body | HP | Drill expected | Quick Jab on that body | Snap Strike on that body |
|---|---|---|---|---|
| Mid board | 157 | 15.20 | 16.62 | — |
| Late board | 188 | 18.05 | — | — |
| Mid board behind Ice Wall 40% | 157 | 8.55 | reduced by the same wall | |
| Mid board behind Ember Wall 50% | 157 | 7.60 | melee only; a ranged spark ignores this wall | |
| Keyper, C2 | 130 | 12.35 | 12.24 | 22.55 |
| Keyper, late | 157 | 15.20 | 12.70 | 23.34 |
| Blockwyrm, C2 | 209 | 19.95 | 10.37 | 19.05 |
| Blockwyrm, late | 249 | 23.75 | 10.98 | 20.17 |

On the median body the drill is the weakest 1 AP hit in the ship list. On Blockwyrm it is the strongest per cast, and it clears Snap Strike's per-cast damage from C2 on. The optimal chooser still casts it zero times in the sparks package, because a Mined attacker who can pay for Ore Strike, Deep Dig, or Deep Reap does. The spam arm casts it 122 times in 1v1 mid and the fights get longer, which is the same self-nerf as the rest of that arm. Two drills a turn are not in the engine: one action per slot (`passives_statuses_v4_sim.py` header; the resolver queues one action per active slot).

DUR is the piece of D-01 this grid does not roll. A maxed Blockwyrm is fatter than the late row above, and the drill scales with that HP. The drill's chemistry-off flag is what keeps the extra HP from also feeding Pumped.

## 4. Drain, the r47 kit, and Bot

A spark costs 1. The situations it changes are the ones that leave 1 AP at selection, and the ones where the player selected the spark on purpose.

Arithmetic, one action, regen +2, cap 10, start at 0 (`LADDER`):

| Situation | Bar at selection | Spark |
|---|---|---|
| Always spark, end of each turn | 1, 2, 3, 4, 5, 6, 7, 8, 9, 9 | Legal every turn. The bar climbs by 1 until the cap, because regen is 2 and the action spends 1 |
| Memory Leak's −2 onto a bar that regen just filled from 0 | 0 | Illegal. The spark costs 1 |
| The same Leak through Double-Spend Guard, cut to −1 | 1 | Legal |
| Faster Transaction Tax or Packet Skim, bar was 2, spark was the selected move | 1 when the spark resolves | The spark still pays |
| Same Tax, and the selected move costs 2 | 1 | The 2 AP move fizzles (D-33). Selection already happened, so the spark is not a mid-resolution substitute |
| Taxed (`nextMoveApSurcharge`) | cost becomes 2 | The spark is priced out of a 1 AP bar. `CombatActionEligibilityService.cs:379` |

So the spark resists Fee Collector, a guarded Leak, Drained's regen cut when the leftover bar is 1, and a faster 1-point drain aimed at a move the player already chose to be the spark. It leaves a full Leak, a selected heavy, and Taxed in place. That is the "partly" in D-10.

Automated Pressure drains 1 after the spark has paid (`CombatResolver.cs:2218`). The spark resolves. The point is missing on the next decision. Ember Wall is PRIOR (`Moves.csv:106`), so it acts in the priority block before any non-priority spark, melee or ranged. The melee sparks (Stake Tap, Twin Tap, Core Drill, and the live Quick Jab and Lean Hit) then hit the wall, take 50%, and the attacker loses 1 AP to the retaliation. The ranged sparks ignore that wall.

r47's guard and the spark do different jobs, and they stack:

- Guard alone, 1v1 mid: 0-AP rate 0, mean −0.007, by-turn-2 up to 0.2426, 42 AP blocked, passes 40. The guard creates the 1 AP bar. It does not spend it.
- Sparks alone: 0-AP rate stays 0.0122, passes 24, mean +0.007. They spend a 1 AP bar and they do nothing for a 0 AP bar.
- The decided stack: 0-AP rate 0, passes 0, mean −0.022, by-turn-2 0.2500. 1v1 mid casts are Quick Shot 20, Twin Tap 32, Stake Tap 12, Ember Flick 2, Splinter Shot 2, Keepalive 2. No Core Drill. No Lossless Spark in that cast list. The shortening is the stack, and it is the same −0.022 r47 reported.

Denial, which adds the Candy drains that already exist (Fee Collector on the Gas species, Automated Pressure and Packet Skim on Kitsauto):

| Package | 1v1 mid mean | dMean vs pool baseline | Passes | Packet Skim casts | Bot damage spark |
|---|---|---|---|---|---|
| denial | 4.191 | +0.596 | 38 | 260 | — |
| sparks on top of denial | 4.184 | +0.588 | 22 | 260 | — |
| denial plus a power-17 Bot hit, skim still equipped | 4.191 | +0.596 | 38 | 260 | 0 |
| skim removed, power-17 Bot hit equipped | 3.625 | +0.029 | 50 | 0 | 6 |

The spark list on top of denial gives back 0.008 turns of the 0.596 the drains added, and it cuts passes from 38 to 22. The drains still own the length. While Packet Skim is equipped, the scripted AI never casts the Bot hit: the skim wins whenever a foe has 2 or more AP (`drain_guard_zero_ap_sim.py` pick order). Taking the skim away and leaving the hit collapses that extra length to +0.029, and the hit itself is cast 6 times. Bot's denial identity is the skim, the pressure passive, and Drained. A 1 AP damage spark does not replace them. A player who unequips the skim in favor of the spark is the player who gave the identity up.

The typeless sparks are the subtler version of the same question. Quick Shot on Kitsauto uses Bot as its attack type and can apply Drained on an advantage hit. On this grid the optimal chooser casts Quick Shot 18 times in the whole 1v1 mid sparks cell, across every species, so the inherited Drained is rare. It is still the engine rule, and it is the reason the typeless pair stays at power 16 and 8+8.

## 5. Tempo

One action per turn. Regen is 2. A 1 AP action therefore banks 1 AP every turn until the cap (the ladder ends 9, 9, because 10 − 1 = 9). A 2 AP action spends the whole regen and can be repeated every turn from turn 1. Both patterns act every turn. Fight length then follows damage per cast, not damage per AP. A spark shortens a fight when its per-cast damage beats the move it replaces, or when the turn would otherwise be a pass.

Quick Shot's 16.72 per cast loses to a power-26 or power-30 common. The optimal chooser leaves it for the turns that cannot pay 2. That is why 1v1 mid mean does not fall. The spam arm forces the cheap button anyway: 1v1 mid mean 6.735, `dMean +3.140`, by-turn-2 0, Twin Tap cast 1253 times and Quick Shot 1000 times in that one cell. The cap on that arm is the fight cap (12), not the AP cap. Players who mash the spark are playing a longer game. A gate of "only while you have 1 AP" would remove the rich clicks (152 across the six cells) and would also remove the legal choice to pick the spark because a faster Tax is coming. This note does not add that gate.

Priority. New sparks have none, so they share the combat block with Transaction Tax and Packet Skim and lose the block outright to Ember Wall. Inside the block, Speed decides (`CombatResolver.cs:937`), then stars, then rebirth, then a coin flip (`:945–977`). Turning PRIOR on for the whole ship list changes a handful of 1v1 mid casts (Quick Shot 18 to 20, Twin Tap 22 to 26) and leaves every cell's mean and by-turn-2 identical to the non-priority list. This clock ends on expected damage and the first KO, so a one-hit race that priority would steal has to be large enough to move the KO turn. It was not, on this grid. The engine would still let a priority spark pay and hit before Tax. Quick Jab and Rapid Strike already have that privilege. Copying it onto a spark that also carries a signature (Rugged, Shattered, Drip, Discount, or the wielder's inherited signature) is the tempo lever this roster leaves off.

The types left out of the ship list are left out because their signature is a tempo or economy effect, not because they failed a damage check. `full_types` adds a power-17 spark for Gas, Glitched, Frozen, Block, Bot, Node, Encrypted, and a Mined common beside the drill. 1v1 mid mean does not move. The new ids are cast 6, 2, 4, and 2 times (Bot, Glitched, Node, Ore Tap). The chooser almost never prefers them to the real kit. Shipping them would still put Slowed, Taxed, Exposed, Pumped, and Drained on a 1 AP button for the turns the bar is at 1. The typeless pair already covers that emergency for every species, at the lower power, and the cast counts say that emergency is small.

## 6. Recommendations

1. **Ship the seven Candy sparks at 19 / 17 / 16 / 8+8 / 10%, with no priority tag, no authored rider, and no pool edit.** 1v1 mid mean rises 0.007. By-turn-2 does not rise. Passes on that cell fall from 42 to 24. The build-out search found zero blank damaging moves, so new ids are the delivery that respects the full pools.
2. **Keep Core Drill's chemistry off and its home in Candy.** On late Blockwyrm it expects 23.75, above Snap Strike's 20.17 on that body, and the optimal chooser still casts it zero times. Kodiax's pool cannot hold an Epic under a Rare signature. Minefolk's pool can, and that pull is the package that shortens fights.
3. **Hold the costed numbers (power 16, drill 8%) as the fallback.** This clock does not need them. 1v1 mid is identical. Use them if a hit-roll resolver sim pushes mid or late by-turn-2 through the N ceiling.
4. **Leave Bot, Gas, Encrypted, Frozen, Glitched, Block, Node, Meme, and Forked without a new damaging 1 AP move.** Forked already has Rapid Strike. The others already have a 1 AP identity, or their signature is the effect that should stay on a committed move. `full_types` did not change a single cell.
5. **Pair the sparks with Double-Spend Guard if that guard ships, and let each stand if the other slips.** The guard is what turns Leak's −2 into a bar a spark can pay. The spark is what spends a 1 AP bar the guard did not create. Together, 1v1 mid shortens 0.022 and stays 0.081 under the ceiling. r47's zero-AP trio stays the answer at 0 AP. A spark is the wrong tool for that bar.
6. **Leave Taxed on the spark.** A Taxed spark costs 2. That is Gas and Defensive Reflex still mattering after the cheap hit exists. The D-08 exemption is for base cost 0.
7. **Do not pull Pulse Shot, Pressure Point, Focus Shot, Zipped Strikes, or Body Check.** The pool arm is the spark delivery that shortens 1v1 mid (−0.029), because it deletes a power-26 or power-30 move and then casts Ember Flick 56 times as a normal attack.

## 7. Questions only Cronus can answer

1. Candy-only is the standing decision, and six band-legal pulls exist. The pull package shortens 1v1 mid by 0.029 and still passes the ceiling. Which delivery should the sparks use?
2. Packed Shot and Splinter Shot at 19.84 sit above this board's typed 2 AP median of 19.67, and above the decision doc's 18.92. This clock calls them neutral (same 1v1 mid mean as power 16). Keep 19, or drop to 16 before a hit-roll pass?
3. Core Drill on late Blockwyrm expects 23.75 per cast and is cast zero times by the optimal chooser. Keep 10% with chemistry off?
4. Quick Shot and Twin Tap inherit the wielder's signature, so a Bot holding Quick Shot can apply Drained. Is that universal chip acceptable, or should the typeless pair skip chemistry the way Core Drill does?
5. Taxed raises a spark from 1 to 2. Should the spark keep that price?
6. The new sparks have no PRIOR. Quick Jab and Rapid Strike keep theirs. The priority arm matched the non-priority mean on this clock, and the clock can miss a one-hit race. Is the identical mean enough to leave PRIOR off?
7. `SpeciesMovePools.csv` and `_plans/learn_pool_rarity_6d7ff36f.plan.md` disagree on Kreechank, Balloom, Forkrook, and Minefolk. The CSV bands all pass. Which file is the pool that stays fixed?
8. Mashing the spark lengthens 1v1 mid by 3.140 turns. The optimal chooser still picks a proposal spark 152 times while holding 2 or more AP. Is that rich click part of the move, or should a spark be legal only at 1 AP?
9. The decided stack, which this note did not retune, raises 1v1 mid by-turn-2 from 0.2279 to 0.2500 and shortens the mean by 0.022, under the ceiling 0.3309. Is "under the N ceiling" the whole of D-02 here?

## Output summary

`spark_1ap_check.py` exit 0. 259 tagged lines in `spark_1ap_check.out`.

Confirmed by the run, and used above:

- `AUDIT damaging_1ap=3`, `blank_damaging=0`, `blank_payload=16`.
- `BOARD mid hp=157` and `BOARD late hp=188`.
- `PRICE_LIVE` Quick Jab 16.62, Rapid Strike 24.69, Lean Hit 25.67.
- `MEDIAN` typed learnable 2 AP = 19.67 (n=21).
- `NCLK` within 0.0004 of every published by-turn-2 share.
- `CELL sparks 1v1 mid` mean 3.603, `dMean=+0.007`, by2 0.2279, m6=pass, passes=24.
- `CELL spam 1v1 mid` mean 6.735, `dMean=+3.140`, by2 0.0000, m6=pass.
- `CELL pool 1v1 mid` mean 3.566, `dMean=-0.029`, m6=pass.
- `CELL decided 1v1 mid` mean 3.574, `dMean=-0.022`, by2 0.2500, m6=pass, passes=0.
- `CELL denial 1v1 mid` `dMean=+0.596`. `CELL sparks_on_denial` `dMean=+0.588`. `CELL bot_noskim` `dMean=+0.029` with `bot_tap=6` and `tax_packet_skim=0`.
- `SWAP` passes for Cinislug, Rattlestake, Marrowhead, Humpacked, and Minefolk. Kodiax fails.
- `BAND ok=True` for every wild pool and, with exclusives counted, for Gilarime, Kitsauto, and Validape.

The clock is an expected-damage model. It does not roll hit or crit, it does not bench anyone, it offers the whole pool rather than four slots, and it ends on the first KO. A four-move loadout has to spend a slot on the spark before any of these cast counts exist.
