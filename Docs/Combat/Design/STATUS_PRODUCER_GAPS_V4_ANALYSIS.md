# Status producer gaps v4

**PROPOSAL** except where a line cites a decision already in the tree. No move, status, pool, or engine file was edited. No branch, no commit, no pull request.

Source of truth: snapshot `cb_snap_r60_20261127_0212` (local tree, 2026-11-27 about 2:12 AM CST, uncommitted work included). The GitHub checkout was not used. Facts are check ids from `status_producer_gaps_v4_check.py` or lines from `status_producer_gaps_v4_sim.py`. `Docs/GameTheory` was not opened. [GT-01]

This round builds on V3 (2026-11-03). It does not repeat the move-cost, AI, AP-economy, held-decision, or type-chemistry lenses. Those stays stand: signature chemistry (one reaction per attacking type, Meme has none), package N, the drain kit, and the learn-pool band. Held items D-16, D-20, D-25, D-26, and D-32 are not proposed.

## (a) Headline

The November 27 catalog is the same producer map V3 measured. Sixty-one statuses, twenty-one that reach a learn pool or a signature, fourteen that exist only as candy, nine dormant chemistry rows, seventeen deprecated rows. None of V3's five data edits landed. What is new in the reading, not in the data, is the band test: **none of the 25 profile-key cells has an on-type Common or Uncommon move inside a learn pool.** The keys that reach a fight do it through a signature, a Rare-or-higher move, or a move of the wrong type. On the published fight clock the only general statuses that actually land are HODLed, Cipher Lock, Frozen Assets, and Kindled. Bot Swarm, MEV Extracted, Surging, Glitched Mind, Yield, FUD, and Exploit Mark land zero times.

2v2 is still short. Mid 2v2 mean is 1.860 turns, and 0.147 of pairs are still going at turn 3. A status that needs two end steps mostly finishes in 1v1 and mostly does not in 2v2.

### Top 5

1. **PROPOSAL. `debuff_script` applies Bot Swarm for 1 turn, and the permanent Atk/Def stages come off.** It stays Bot, Common, 1 AP, single foe, and it stays out of Kitsauto. The paid opener lengthens every gated cell. A free copy of the drop shortens all four. Do not put Bot Swarm on a damaging hit.
2. **PROPOSAL. `hype_train` applies self Surging for the next damaging hit.** It stays Meme, Legendary, power 52, 2 AP, ranged, single foe, and it stays out of every learn list. The rider against that same hit does not fail the gate. Putting the hit on every body does.
3. **PROPOSAL. Make four sentences match clocks that already run.** MEV Extracted is a regen cut, not an end-step drain. Drip heals Core HP, not full max HP. Splinter is Focus, not a 65% splash. Burned Tokens heals the applier on Kindled and on Rugged. No number changes.
4. **PROPOSAL. Do not give the nine dormant chemistry rows a producer.** A free FOMO fails every gated cell on every seed. A free Dusted fails 2v2 mid and 2v2 late. Rest already strips a debuff.
5. **PROPOSAL. The smallest D-07 / D-08 build-out is one candy passive and one gate, not three new moves.** Add `double_spend_guard` (typeless Rare passive, no new status, no pool) and a zero-AP select condition, then point the existing `crystal_focus` at that gate. Do not add Lossless Spark, Trickle Charge, or Backtrace in this pass. The published clock never starts a living turn at 0 AP, so the gate casts nothing there. The guard matches the priority clock on every cell because this clock does not resolve the drains the guard would block. The row still needs the engine hook. A CSV line alone does not create it.

## (b) Verification

```
CB_SNAP=/tmp/cb_snap_r60 python3 status_producer_gaps_v4_check.py
CB_SNAP=/tmp/cb_snap_r60 python3 status_producer_gaps_v4_sim.py
```

**Tally: 127 PASS / 0 FAIL / 127 claims.**

The fight numbers are `status_producer_gaps_v4_sim.py` (seeds 20261127–20261130, roll factors 1.00, 0.97, 1.03, 0.99). The published package-N counts reproduce exactly: 1v1 104/272, 90/272, 52/272 and 2v2 240/272, 232/272, 202/272. [SIM-01]

| Id | What it locks |
|---|---|
| INV-01..05 | 61 catalog rows, 61 assets, 69 enum members including None, 7 enum names with no row |
| SIG-01..14 | 13 signatures, Meme absent, the recipient and duration on each type |
| MAT-01, MAT-03 | 57 non-zero matrix fields, 2 of them Backlash; the fight uses the signature |
| DEP-01..02, GAP-01, DIFF-10 | 17 deprecated, 9 dormant, 21 learn, 14 candy, 0 with no definition |
| POOL-01..10, BAND-01 | The named candy moves are unpooled. Every wild pool passes the 3+1 band. Starters keep a unique top rarity. Ghost and Cofi stay outside the rule |
| CU-01..05 | 25 profile-key cells. Zero of them have an on-type Common or Uncommon move in a learn pool. Encrypted Seal's Uncommon exists and is unpooled |
| DIFF-01..09, CLK-01..04 | V3's three payload edits are still absent. Splinter, Drip, and Burned Tokens sentences are stale. Next-action, end-step, and queued clocks are the ones in code. Move and passive burns run before chemistry |
| ZERO-01..05 | The WP8 move ids are absent. No zero-AP symbol and no Double-Spend Guard symbol. Crystal Focus is a 0 AP Common whose gate columns are empty |
| WALL-01..07, HP-05..06 | Eight family moves are blocks, not statuses. Firewall the status has no move. Heals and the 6.7-c pool read Core. Every secondary type is 0 |
| DEAD-01..03, CON-*, TYPE-*, EMPTY-* | Dead payoffs, learn-dead consumers, the six engine-id empty rows, cross-type Frozen Assets and FUD and Exploit Mark |
| SIM-01..16 | Baseline match, rider and free-drop gates, crystal and guard, seed spread, zero 0-AP entries, the learn clock never applies the candy keys |

## (c) Status inventory

Class is what the check computed. **Learn** means a signature, or a move in some species' learnable, exclusive, flagship, initial, or off-type list. **Candy** means a move exists and that list does not contain it. **Dormant** means chemistry the signature chart does not emit. **Deprecated** means the catalog sentence says so. Duration is the catalog default. A signature duration in parentheses is the override the fight uses. [SIG-01..14] [GAP-01]

Tick names come from the clock. Next-action statuses hold through the granting turn. End-step statuses tick once per duration. Drained and MEV cut the next turn-start regen. Frozen Assets and Thread Lock are queued to the next turn start. Recharging advances on the bench. Move and passive burns run before chemistry and the other status ticks. [CLK-01] [CLK-02] [CLK-03] [CLK-04] [MEV-01]

### Learn-reachable

| Status | Effect the fight runs | Tick | Producers (type / tier) | Who reads it | Reach |
|---|---|---|---|---|---|
| Pumped | +1 AP at end step | End step. Sig duration 1 (catalog 3) | Node signature to the ally, or self if alone. Mined signature to self | End-step AP | Any Node or Mined advantage hit |
| Drained | Next regen is +1 instead of +2 | Turn-start regen cut, duration 1 | Bot signature | Regen | Any Bot advantage hit |
| Rugged | 6% max HP, 12% if the same burn is reapplied | End step. Sig duration 2 (catalog 3) | Burned signature | End-step damage. Burned Tokens also heals the applier | Any Burned advantage hit |
| Jammed | Accuracy −1, owned | Duration. Sig 1 (catalog 2) | Encrypted signature | Accuracy stage | Any Encrypted advantage hit |
| Anchored | Next damaging move is single-target | Next action | Block signature. `isolation_tool`, Shard Common, in Crackett and Marrowhead | Resolver target list. AI target pick | Signature, plus two Shard learn lists |
| Slowed | Speed −2, owned | Duration. Sig 1 (catalog 2). Modifier 6.6-a Tripwire on escape is a second, gated producer | Frozen signature | Speed stage | Any Frozen advantage hit |
| Shattered | 8% current HP and Def −1 before the hit | Instant chip. Sig duration 1 | Shard signature | Chemistry resolver | Any Shard advantage hit |
| Drip | Heal 6% of Core at end step. The catalog still says max HP | End step. Sig duration 2 (catalog 3) | Staked signature | End-step heal via the Core anchor | Any Staked advantage hit |
| Splinter | Focus: the picked foe of a spread takes more. The catalog still says a 65% splash | Next action. Sig 1 | Forked signature | Resolver spread. AI target pick | Any Forked advantage hit. No move writes it |
| Exposed | +15% damage taken. Same read as Exploit Mark. They do not stack | Duration 1 | Glitched signature | Damage | Any Glitched advantage hit |
| Taxed | Next move costs +1 AP | Next action | Gas signature | AP spend | Any Gas advantage hit |
| Discount | Next move costs 1 less, not on a recharge move | Next action | Compressed signature | AP spend | Any Compressed advantage hit |
| HODLed | Def +1 at each end step. Visible peak +2 because the expiring tick writes the point and reverts it | End step, token duration 3 | `yield_spike`, Staked Legendary, Hopoch's signature, self | End-step stage | Hopoch only |
| ShardPartition | Team Speed +1, then it ends | Duration 2 | `shard_partition`, Shard Epic, Crackett's signature | Speed stage | Crackett only |
| FrozenAssets | Blocks a voluntary switch | Queued to next turn start, duration 1 | `partition_shot`, Shard Rare, in Marrowhead. `lock_assets`, Frozen Rare, is candy | Switch check | One Shard learn list. The Frozen card is unpooled |
| ExploitMark | +15% damage taken | Duration 2 | `exploit_window`, Mined Rare, in Minefolk | Shared damage read with Exposed | Minefolk only. The clock never casts it (power 0) |
| Immovable | Def +2, then it ends | Duration 2 | `immovable_stance`, Block Rare, in Blockwyrm | Def stage | Blockwyrm only. The clock casts it 0 times |
| Staggered | Next move −10% | Next action | `bug_fix`, Glitched Common, in Kreechank, on self. Modifier 6.1-c Suppress, Rare, on hit | Damage | One learn list, and it debuffs the user. The foe-facing producer is a modifier |
| Kindled | 6% max HP once, ahead of Burn | End step, duration 1 | Kindling, Burned Uncommon passive, in Cinislug | End-step damage. Burned Tokens heals the applier. Utility AI skips a foe that already has it | Cinislug. 414 new applies on the baseline clock |
| CipherLocked | No new buffs | Duration 2 | `cipher_shot`, Encrypted Uncommon, in Keyper | Buff gate | Keyper. 182 new applies on the baseline clock |
| Recharging | The move is on cooldown | Bench tick only | Any non-passive with recharge > 0, including the walls that are in pools | Recharge gate | Those pooled recharge moves |

Cryo Ray's certain slow is a Speed −2 stage on the move, not the Slowed status. That is the decided D-19 landing. It is not a second Slowed producer.

### Candy only

A producer exists. No learn list contains it. [GAP-01]

| Status | Effect | Tick | Producer (type / tier) | Who reads it | Reach |
|---|---|---|---|---|---|
| GlitchedMind | 50% mis-act | Duration 2 | `crash_routine`, Glitched Legendary | Resolver action check | 0 species |
| FUD | Atk −1, Def −1, Speed −1. The move also writes Taxed by utility | Duration 2 | `verification_lock`, Encrypted Epic. Burned's profile names this status. The move is not Burned | Stages | 0. Wrong type for the profile key |
| FiftyOnePercentAttacked | Speed −1 | Duration 2 | `majority_pressure`, Block Epic | Speed stage | 0 |
| MEVExtracted | Regen cut of 1, held so it covers two regens. Card and catalog say an end-step drain. The chip says the regen cut | Turn-start regen cut, duration 2 | `mev_extract`, Bot Rare | Regen, same path as Drained | 0 |
| BotSwarm | Atk −1 and Def −1, owned | Duration 1. The hold rule is what makes 1 turn reach the next action | `bot_swarm`, Bot Epic. `debuff_script` is the Common and it writes permanent stages instead | Stages owned by the status | 0 |
| EncryptedSeal | Incoming debuff statuses fail. Stages still land | Duration 1 | `proof_shield`, Encrypted Uncommon | Apply gate | 0. This is the only profile key with an on-type Common or Uncommon move, and that move is candy |
| BurnedTokens | Owned Atk −1. Kindled and Rugged ticks heal the applier. The summary names Kindled only | Duration 2 | `deflation_mark`, Burned Rare | The heal on those two ticks | 0. Cinislug learns Kindling and does not learn the mark, so the heal does not meet the burn in the learn kit |
| GasSpike | Atk +2 and Def −2. The move also grants 3 AP | Duration 2 | `fuel_surge`, Gas Mythic. Balloom's signature is `gas_cloud`, not this | Stages | 0. A Mythic cannot sit under an Epic signature |
| ThreadLock | Blocks AP gain, including regen | Queued, duration 1 | `thread_lock`, Bot Legendary | AP gain | 0 |
| Broadcast | Next damaging move hits all foes | Next action | `broadcast`, typeless Rare | Resolver target list | 0. A rare typeless sits near a typed common, and this one has no typed twin |
| Yield | +1 AP at end step. Same job as Pumped | End step, duration 3 | `rally_cry` typeless Uncommon, `refinery` Mined Rare, `yield_cycle` Staked Rare | End-step AP | 0 |
| Surging | Next move +25% | Next action | `risk_spike`, Forked Mythic, plus modifier 6.2-c Crit Feed, Legendary, on crit | Damage | 0 learn lists. `hype_train` is the empty Meme Legendary that should carry it and does not |
| DamageIntercept | Redirects the next single-target hit | Next action | `damage_intercept` typeless Uncommon and `signal_redirect` Node Uncommon, both by move id. Both CSV status cells are empty | Resolver redirect | 0. Filling the CSV cell would stack a second apply on the move-id apply |
| SearField | Atk −1 | Duration 2 | `sear_field`, Burned Epic | Atk stage | 0 |

### Dormant chemistry

No signature and no move. The resolver still has a body for each, so a producer would turn the body on. [DEP-02]

Leaked (on action, 10% of own max HP), Defueled (instant strip of one harmful chemistry status), FOMO (Atk +1 and a self tick), Siphoned (heal 25% of damage dealt), Dusted (Evasion −3 and Speed −3), Corroded (Def −1 at end step), Cascade Failure (counter, 25% max HP on the third), Isolated (blocks ally support), Firewall (first projectile each turn takes 30% less).

### Deprecated, and the seven dead enum names

Do not author a producer. Overclocked, Bridged, Firewalled, Halted, Crashed, Evasive, Amplified, Narrowcast, BacklashType, LiquidityPump, TypeCoating, HypedTypeCoating, Rekt, Offline, Overleveraged, Unsealed, Relay. [DEP-01]

Enum only, no row and no asset: BridgedOut, CompressedData, DustStorm, ForkedChain, MemeSurge, NodeRelay, Reinforced. [INV-03]

Six power-0 rows have an empty payload and are still engine moves by id: `position_swap`, `ap_donation`, `ap_redistribution`, `damage_intercept`, `effect_relay`, `relay_packet`. [EMPTY-02] Leave those cells empty.

No combat runtime file both mentions a held item and applies a status. [HELD-01]

## (d) Diff vs V3

Every V3 reach class is unchanged: 21 learn, 14 candy, 9 dormant, 17 deprecated. [DIFF-10] [GAP-01] The wild pools still pass the band. [BAND-01] Kitsauto's five is still `multi_thread_shot`, `script_loop`, `refined_striker`, `fox_feint`, `blade_flurry`. [POOL-02] Hopoch's flagship is still `yield_spike`. Balloom's flagship is still `gas_cloud`, not `fuel_surge`. [POOL-03] [POOL-04]

V3's five recommendations, current state:

| V3 recommendation | State on this snapshot |
|---|---|
| MEV sentence matches the regen cut | Open. Catalog still says "Drain 1 AP per turn". The card still says an end step. The chip and `StatusClock` already say the regen cut. [DIFF-03] [MEV-04] [MEV-05] [MEV-06] |
| `debuff_script` applies Bot Swarm for 1 turn | Open. It still writes permanent Atk −1 and Def −1 and no status. [DIFF-01] [BOT-01] |
| `hype_train` applies self Surging | Open. Status cell is empty. Power 52, Meme, Legendary. [DIFF-02] [HYPE-01] |
| Do not produce the nine dormant rows | Still true. They have no move. [DEP-02] |
| Leave `yield_spike` at `HODLed:3` | Still duration 3. The stage write (line 248) is still before the duration tick (line 273), so the visible peak stays +2. [DIFF-04] [HODL-01] [HODL-05] |

Nothing new was added to the catalog. No WP8 id exists: `double_spend_guard`, `lossless_spark`, `trickle_charge`, `backtrace`, `keepalive`, `core_drill`, and the six 1 AP spark ids are all absent. [ZERO-01] No runtime symbol for a zero-AP start or for Double-Spend Guard. [ZERO-02]

Two sentence gaps V3 did not lock, still open, and the code is already the other way:

- Splinter's summary still says the next damaging move spreads at 65% power. The resolver comment at `CombatResolver.cs:2160` is Focus: it rides a spread, it does not create one. [DIFF-05] [DIFF-06]
- Drip's summary still says 6% of max HP. The tick calls `SustainHpUtility.ResolveAnchor`, and the config anchor is Core (`sustainAnchor: 0`). [DIFF-07] [DIFF-08] [HP-05]
- Burned Tokens' summary names Kindled only. The heal flag is passed for both the Kindled tick and the Rugged tick. [DIFF-09]

No producer was removed. The cross-type reaches V3 named are still the reaches: Frozen Assets through Marrowhead's Shard move, Exploit Mark through Minefolk's Mined move, FUD through an Encrypted move, Staggered through Kreechank's self Glitched move. [TYPE-03] [TYPE-04] [TYPE-05] [TYPE-06]

## (e) Dead payoffs and dead setup

A **dead payoff** is a status the engine still reads, with no producer at all. A **learn-dead** status has a reader and only an unpooled producer, so a learn-pool fight never feeds it. **Dead setup** would be a producer whose status nothing reads. The check found none. Every produced status has a stage, an end-step number, or a named reader. [DEAD-03]

Dead payoffs, 14: Leaked, Defueled, FOMO, Siphoned, Dusted, Corroded, Cascade Failure, Isolated, Firewall, Amplified, Rekt, Offline, Unsealed, Relay. [DEAD-01] Amplified, Relay, Unsealed, Rekt, and Offline are deprecated and still have readers. The nine dormant rows are the rest. Defueled would have been the chemistry strip. Rest already cleanses the most recent debuff, chemistry included, at `CombatResolver.cs:1624`. [CON-04]

Learn-dead, the candy pile a wild fight does not apply: Glitched Mind, MEV Extracted, Encrypted Seal, Burned Tokens, Thread Lock, Broadcast, Yield, Surging, Damage Intercept. [DEAD-02] The baseline clock agrees. Its apply line contains none of Bot Swarm, Surging, MEV Extracted, Glitched Mind, Yield, FUD, or Exploit Mark. [SIM-16]

`script_loop` is in Kitsauto and deals more into a debuffed foe. The greedy clock casts it 0 times, so that rider does not fire. That is the chooser, not a missing status. [CON-08]

Burned Tokens' heal is learn-dead in the other direction. Kindled is in Cinislug's pool. The mark that would pay the healer is not. The consumer runs only if someone candies `deflation_mark`.

## (f) Type ownership

A profile key is "inside the band" only when an on-type Common or Uncommon move that writes it sits in a learn list. Signature chemistry is a separate producer. It is not a move, and it only fires on an advantage hit. Dual-typing is already gone in the data: every `secondaryType` is 0. Proposals below do not use a second type. [HP-06] Meme has no chemistry. [SIG-06] Bot's signature is Drained, the AP-denial status. [SIG-02]

25 profile-key cells. On-type Common or Uncommon moves inside a learn pool: none. [CU-01] [CU-05]

| Type | Species (primary) | Signature status | Profile keys | On-type C/U in a pool | What actually reaches |
|---|---|---|---|---|---|
| Node | Validape, starter | Pumped, to the ally | HODLed, Immovable | No move of either | The signature. No Node move writes either key |
| Gas | Balloom, Deghoul, both Common | Taxed | Gas Spike, MEV | None | Taxed on advantage. Gas Spike is Mythic candy. Balloom's signature is `gas_cloud` |
| Block | Blockwyrm, Legendary | Anchored | HODLed, Immovable, 51% Attacked | None | Anchored on advantage. Immovable is Rare, in Blockwyrm, cast 0 times here. 51% is Epic candy |
| Encrypted | Keyper, Common | Jammed | Encrypted Seal, MEV | Seal's Uncommon exists and is unpooled | Jammed on advantage. Cipher Lock is the Uncommon that is learned, and it is not the profile key |
| Burned | Cinislug, Common | Rugged | Burned Tokens, FUD | None | Rugged, and Kindled via Kindling. FUD's only move is Encrypted. The token mark is Rare candy |
| Frozen | Gilarime, starter | Slowed | Frozen Assets, HODLed | None | Slowed on advantage. The learned lock is Marrowhead's Shard move. `lock_assets` is Rare candy |
| Forked | Forkrook, Uncommon | Splinter | Splinter | No move | The signature only |
| Mined | Kodiax Uncommon, Minefolk Rare | Pumped, to self | FOMO | None | Pumped. FOMO has no move. Exploit Mark is Minefolk's Rare, and it is Glitched's key |
| Staked | Rattlestake Common, Hopoch Rare, Cofi outside the rule | Drip | HODLed, Yield | None | Drip. HODLed is Hopoch's Legendary signature. Yield's three moves are candy |
| Compressed | Humpacked, Uncommon | Discount | None. The profile cell is empty | — | Discount on advantage |
| Bot | Kitsauto, starter | Drained | Bot Swarm, MEV, Thread Lock | None. `debuff_script` is the Common and it does not write the status | Drained on advantage. All three keys are candy. Kitsauto's five stays as decided |
| Glitched | Kreechank, Common | Exposed | Glitched Mind, Exploit Mark | None | Exposed. Glitched Mind is Legendary candy. Exploit Mark is a Mined move. The learned Glitched status is self Staggered on Bug Fix |
| Shard | Crackett Epic, Marrowhead Uncommon | Shattered | Shard Partition | None at Common or Uncommon | Shattered, plus Crackett's Epic signature for the partition |
| Meme | Ghost, 0 HP, not a fighter | None | Staggered, Surging | None | No living primary. A fighter equips a Meme move only while entangled to Meme. `hype_train` is the empty Legendary |

The Common and Uncommon statuses that do reach a pool are not the profile keys of their type. Cipher Lock is Encrypted Uncommon in Keyper. Kindled is Burned Uncommon in Cinislug. Anchored's move is Shard Common in Crackett and Marrowhead. Staggered's move is Glitched Common in Kreechank, on self. [SPC-02] [ROW lines]

Opening a pool to drop one of those keys in means replacing a move in a band that already passes, or breaking Kitsauto's settled five. This round does not do that. [BAND-01] [POOL-02]

## (g) Walls, barriers, and the drain-guard / 0-AP follow-up

### Walls

The eight family moves are blocks, not statuses. Each utility cell is a `BlockWindow`. None of them writes a status. [WALL-01] Firewall, the chemistry status that reduces the first projectile, is dormant and has no move. The wall family did not become that status. [WALL-02]

| Move | What it is | In a pool | Status? | Core HP |
|---|---|---|---|---|
| Ember Wall, Ice Wall, Blockade, Buffer Barrier, Vapor Barrier, Compound Barrier, Ash Barrier, Lattice Barrier | Melee wall or ranged barrier, one hit | Ember in Cinislug, Ice in Gilarime, Blockade in Blockwyrm, Buffer in Humpacked, Compound in Rattlestake and Cofi. Vapor, Ash, and Lattice are candy | No | The block is a percent of the hit, not a pool of HP |
| Ash Barrier | Also heals 5% on cast. The card says Core HP | No | No | The heal path uses the sustain anchor, which is Core |
| Compound Barrier | Also writes Melee Def +1. The stage is not owned by the block, so it does not end when the block ends | Rattlestake, Cofi | No | — |
| Guard Posture | Armor, 25% of the next hit, 1 hit or 2 turns | No | No | — |
| 6.7-c post-cast barrier | A damage-threshold pool | Modifier, not a move | No | The pool is the sustain anchor times the percent, at `CombatResolver.cs:6713` |

[WALL-03] [WALL-04] [WALL-05] [WALL-06] [WALL-07] [HP-05]

**PROPOSAL.** Leave the eight family numbers, the one-hit rule, and Guard Posture's unpooled Armor shape. Do not turn a wall into a status. Do not give the dormant Firewall a producer so that it can impersonate a barrier. The one follow-up that is a status sentence, not a wall change: Drip and Ash already read Core, and Drip's catalog line should say so. Compound Barrier's Def +1 staying after the block is a real stickiness. This round does not clear it. Clearing a stage that the current card grants would be a power cut, and the walls round already left the number.

The support walls are power 0, so this clock never casts them. That is the same limit as the walls pass. On the speed-ordered clock the only priority-tagged damaging move that lands is Quick Jab, 50 times. When priority resolves first, priority-tagged casts rise to 62. [PRIORITY_CASTS] [PRIORITY_CASTS_PRIO]

### Drain guard and 0 AP

D-07 asked for a holder passive that lets the first 1 AP of hostile drain land and blocks the rest of that turn's drains. Regen cuts and Taxed still apply. D-08 allows drains to 0 AP and asked for niche payoffs that only work from a 0-AP start. D-10's 1 AP sparks are a different pass. None of those move ids exist. [ZERO-01] [ZERO-02]

What does exist is `crystal_focus`: Frozen, Common, 0 AP, heal 10% and Speed +1. The description says "At 0 AP". `ActiveConditionType` and `SelectionPolicy` are empty. The only active condition in the enum is `SelfHPBelowPercent`. There is no zero-AP member. The move is in no learn list. [ZERO-03] [ZERO-04] [ZERO-05] [POOL-09] Hibernate is the other Frozen Common self button, also unpooled, and it is a skip-and-heal rather than a 0-AP gate.

The published clock records 0 living turns at 0 AP out of 11560 entries. [SIM-15] [ZERO_AP] It does not resolve Memory Leak, Transaction Tax, Fee Collector, or Automated Pressure as AP loss. Drained only cuts regen, and that is not enough to empty the bar. A guard passive the clock does not read matches the priority clock on every cell. [SIM-14] [GUARD_MATCHES_PRIO] That is neutrality on this instrument, not proof that the guard is useless in a fight that actually drains.

**PROPOSAL.** Smallest build-out, candy only, no learn-pool edit, no new status id:

- New move `double_spend_guard`. Passive, typeless, Rare, 0 AP, self. "Passive - after you lose 1 AP to drains in a turn, further drains that turn are blocked. Does not stop regen cuts or AP-cost increases." Engine hook: a per-turn counter on hostile `Drain` only. Not a catalog status. Not in any species list.
- New `ActiveConditionType.SelfStartedTurnAtZeroAp`, selection policy Gate. Set it on `crystal_focus` so the card and the selector match. Do not change its heal, its type, its Common tier, or its 0 AP cost.
- Do not add `lossless_spark`, `trickle_charge`, or `backtrace` until that gate exists. An ungated 0 AP power-32 hit is the shortening case D-02 already names. This round does not measure those three, and it does not add them.

If Crystal Focus is simply dropped into every kit with the gate still missing, the greedy chooser casts it 116 times on a clock where nobody started at 0 AP. By-turn-2 counts stay even with the priority clock. 1v1 means get longer by 0.015, 0.007, and 0.007. That passes the "do not shorten" test and still violates the card, which is why the gate is the proposal and the ungated equip is not. [CRYSTAL] [CASTS_CRYSTAL]

## (h) Sim results

Instrument. Package N is on. 17 playable species, Ghost and Cofi out, mirrors excluded, 272 ordered pairs. One action per active. Damage is roll 0.925, no separate crit, STAB off, signature chemistry, riders on. The published baseline is `m.fight` with speed order and no priority block. Proposal arms resolve by priority, then Speed, then team, then slot. A gated cell fails when its by-turn-2 count rises above that arm's control, or its mean drops by more than 0.02 turns. Gated cells are mid and late, 1v1 and 2v2. Early is reported.

The published instrument still spreads Splinter at 65% and expires it on a single target. The live resolver is Focus and does not create a splash. [DIFF-06] This round does not re-sim Focus. The Splinter counts below are the instrument's, not the live rule. The sentence fix in (a) is text.

### Baseline, package N

| Format | Band | Turn-2 KOs | Published | Mean | Share still going at turn 3 | Share still going at turn 4 |
|---|---|---:|---:|---:|---:|---:|
| 1v1 | early | 104/272 | 104 | 2.912 | 0.618 | 0.206 |
| 1v1 | mid | 90/272 | 90 | 3.147 | 0.669 | 0.294 |
| 1v1 | late | 52/272 | 52 | 3.647 | 0.809 | 0.485 |
| 2v2 | early | 240/272 | 240 | 1.794 | 0.118 | 0.007 |
| 2v2 | mid | 232/272 | 232 | 1.860 | 0.147 | 0.022 |
| 2v2 | late | 202/272 | 202 | 2.118 | 0.257 | 0.037 |

[NCLK] Team 0 acts first in 822 of 1632 fights (0.504), because team 0 wins a speed tie. [FIRST_ACTOR] Rider casts, a move that carries a stage or a status, are 3320. Quick Jab, the only priority damaging move the learn lists actually throw, is cast 50 times. [RIDER_CASTS] [PRIORITY_CASTS]

New applies on that clock, the ones above zero: Pumped 628, Kindled 414, HODLed 258, Discount 240, Taxed 252, Splinter 226, Cipher Lock 182, Shattered 168, Frozen Assets 164, Drip 144, Rugged 120, Anchored 110, Slowed 96, Jammed 60, Drained 60, Exposed 48. Bot Swarm, Surging, MEV, Glitched Mind, Yield, FUD, and Exploit Mark are absent. `yield_spike` 550, `cipher_shot` 512, `partition_shot` 398, `exploit_window` 0, `immovable_stance` 0, `bug_fix` 0, `script_loop` 0. [STATUS_NCLK] [CASTS_N]

Priority order, same kits, is slightly longer and stays under the ceiling: 1v1 mid 88/272, mean 3.169. [PRIO] [PRIO_VS_N_FAILS 0] Quick Jab's priority casts rise from 50 to 62. [PRIORITY_CASTS_PRIO]

### D-02 by proposal

Controls: N is the published ceiling. Priority is the control for arms that already resolve in priority order. A paired arm names its own control.

| Arm | What it is | 1v1 mid | 1v1 late | 2v2 mid | 2v2 late | Gate |
|---|---|---|---|---|---|---|
| Priority vs N | Same kits, priority then Speed | 88/272, mean +0.022 | 52/272, +0.029 | 226/272, +0.029 | 200/272, +0.022 | Pass. Longer |
| Hype hit, no Surging, on every kit, vs N | The power-52 move added everywhere | 108/272, +18, mean −0.301 | 56/272, +4, −0.309 | 256/272, +24, −0.213 | 238/272, +36, −0.176 | **Fail, 4 gated cells.** This is why the move stays out of learn pools |
| Surging on that same hit, vs the hit with no rider | Payload only | 104 vs 108, mean +0.007 | 54 vs 56, +0.007 | 256 vs 256, +0.000 | 234 vs 238, +0.015 | Pass against the unpaired move. 3771 Surging applies, because the move is on every body |
| Free Bot Swarm | Foe starts dropped, nobody paid, vs priority | 108/272, +20, mean −0.147 | 54/272, +2, −0.074 | 234/272, +8, −0.132 | 203/272, +3, −0.026 | **Fail, 4.** Do not put Bot Swarm on a damaging move |
| Paid Bot Swarm opener | Team 0 spends turn 1 on the timed drop, vs priority | 53/272, −35, mean +0.346 | 20/272, −32, +0.412 | 221/272, −5, +0.169 | 180/272, −20, +0.202 | Pass. Lengthens. The lost hit is the cost |
| Free FOMO | Attacker starts with Atk +1 and the self tick, vs priority | 127/272, +39, mean −0.430 | 79/272, +27, −0.482 | 253/272, +27, −0.261 | 230/272, +30, −0.217 | **Fail, 4** |
| Free Dusted | Foe starts at Speed −3 for 2 turns, vs priority | 88/272, +0, mean −0.011 | 51/272, −1, +0.022 | 229/272, +3, −0.015 | 204/272, +4, −0.018 | **Fail, 2v2 mid and 2v2 late** |
| Crystal Focus on every kit, ungated, vs priority | 0 AP, power 0, the chooser can see it | 88/272, +0, mean +0.007 | 52/272, +0, +0.007 | 226/272, +0, +0.000 | 200/272, +0, +0.000 | Pass. 116 casts. By-turn-2 does not move. 1v1 gets slightly longer |
| Double-Spend Guard passive on every kit, vs priority | The clock does not read the passive | Matches priority on all six cells, mean delta 0.000 | | | | Pass. Neutral on this instrument |

[HYPE_OFF_VS_N_FAILS 4] [HYPE_SURGE_FAILS 0] [BOTSWARM_FREE_FAILS 4] [BOT_TIMED_OPEN_FAILS 0] [FOMO_FREE_FAILS 4] [DUSTED_FREE_FAILS 2] [CRYSTAL_FAILS 0] [GUARD_FAILS 0]

The three payload edits that ship (MEV sentence, `debuff_script` retarget, Surging on `hype_train`) touch no learn-pool move, so the learn clock stays on the N row. The MEV edit is text. The Surging rider was measured on a kit that already had the power-52 hit. That paired comparison passes, and it is not an invitation to add the move to a pool.

Seed spread, mid only, 12 arms (4 rolls × Surging-vs-unpaired, paid Bot opener, free FOMO): **the two shipping arms fail 0. Free FOMO fails both mid formats on every seed.** Surging's worst mid mean move is −0.007 at roll ×0.97, with by-turn-2 still down (100 vs 102), inside the slack. The paid opener lengthens on every roll. [JITTER_FAIL_ARMS 4/12]

## (i) Paste-ready handoff

PROPOSAL. Data only, except the two engine hooks named at the bottom. No learn-pool membership edits. No new status ids.

`Docs/Specs/Combat/Data/Moves.csv`

- `mev_extract` description becomes: "The foe's next two turn-start regens are +1 instead of +2. You do not gain that AP." Status token stays `MEVExtracted:2:1.0:`. Type Bot, Rare, 2 AP, single foe. Not added to a pool.
- `debuff_script`: clear `StageChanges`. Set `StatusEffects` to `BotSwarm:1:1.0:`. Description becomes: "Foe loses Atk and Def. It holds through this turn and expires at the end of the next turn." Stays Bot, Common, 1 AP, single foe. Not added to Kitsauto.
- `hype_train`: set `StatusEffects` to `Surging:1:1.0:Self`. Description becomes: "Heavy ranged hit. Your next damaging move deals 25% more, then this is used up." Stays Meme, Legendary, power 52, 2 AP, ranged, single foe. Not added to a pool.
- `bot_swarm` stays Epic, all foes, `BotSwarm:1:1.0:`. Do not add it to `script_loop` or any damaging row.
- `crystal_focus` stays Frozen, Common, 0 AP, heal 10, Speed +1. After the enum below exists, set `SelectionPolicy` to Gate and `ActiveConditionType` to `SelfStartedTurnAtZeroAp`.
- New row `double_spend_guard`: Passive, type None, Rare, self, power 0, AP 0, accuracy 0. Description: "Passive - after you lose 1 AP to drains in a turn, further drains that turn are blocked. Does not stop regen cuts or AP-cost increases." No status token. Not added to a pool.

`Docs/Specs/Combat/Data/Statuses.csv`

- `MEVExtracted` effect summary becomes: "Next two turn-start regens are reduced by 1."
- `Drip` effect summary becomes: "Heal 6% of Core HP at end of turn."
- `Splinter` effect summary becomes: "Your next spread hits the picked foe for more. A one-target move keeps this for a later spread."
- `BurnedTokens` effect summary becomes: "Melee Atk −1. Kindled and Burn ticks heal the applier."
- `HODLed` stays duration 3 and the summary stays "max +2".

`StatusId.cs` comment on `MEVExtracted`: "Regen cut, 1 AP, for its duration. The attacker gains none." Comment only.

Engine hooks, both **PROPOSAL**, both required before the new rows do what the cards say:

- `ActiveConditionType.SelfStartedTurnAtZeroAp`. The selector treats it as a Gate. Stamp the flag at turn start, after regen and the turn-start drains, before move selection. 0-cost moves that do not carry the gate stay selectable, which is how AP Boost, Fuel Surge, and AP Reserve work today. Crystal Focus is the one that gains the gate.
- Double-Spend Guard. On a hostile AP drain against the holder, if the holder has already lost 1 AP to drains this turn, the further drain is 0. A single 2 AP drain is cut to 1. Regen cuts and `nextMoveApSurcharge` are not drains. No new `StatusId`.

Do not fill the CSV payload on `position_swap`, `ap_donation`, `ap_redistribution`, `damage_intercept`, `effect_relay`, or `relay_packet`.

Do not insert `mev_extract`, `bot_swarm`, `debuff_script`, `hype_train`, `fuel_surge`, `lock_assets`, `crash_routine`, `thread_lock`, `proof_shield`, `crystal_focus`, `double_spend_guard`, `rapid_strike`, or a Yield move into a species list.

Do not add `lossless_spark`, `trickle_charge`, `backtrace`, `keepalive`, or `core_drill` in this pass.

## (j) Findings, recommendations, questions

### Key findings

1. The producer map did not move since V3. 21 learn, 14 candy, 9 dormant, 17 deprecated. The three payload edits and the MEV sentence are still unlanded. [DIFF-10] [DIFF-01] [DIFF-02] [DIFF-03]
2. None of the 25 profile keys has an on-type Common or Uncommon move in a learn pool. The one on-type Uncommon that exists, Proof Shield, is candy. [CU-01] [CU-02]
3. On the published clock the candy keys land zero times. The general statuses that land are HODLed, Cipher Lock, Frozen Assets, and Kindled, plus the thirteen signatures. [SIM-16] [STATUS_NCLK]
4. Four catalog sentences disagree with the clock that already runs: MEV, Drip, Splinter, and Burned Tokens. [DIFF-03] [DIFF-05] [DIFF-07] [DIFF-09]
5. A free FOMO or a free Bot Swarm shortens every gated cell. A free Dusted shortens both 2v2 gated cells. Paying a turn for Bot Swarm lengthens them. [FOMO_FREE_FAILS 4] [BOTSWARM_FREE_FAILS 4] [DUSTED_FREE_FAILS 2] [BOT_TIMED_OPEN_FAILS 0]
6. Double-Spend Guard, the 0-AP sparks, and the zero-AP select flag do not exist. Crystal Focus is a 0 AP heal whose "At 0 AP" line is not enforced. The N clock never reaches 0 AP. [ZERO-01] [ZERO-04] [SIM-15]
7. Walls are blocks. The dormant Firewall status is not a stand-in for them. Heals and the percent-pool barrier read Core HP. Every species secondary type is already 0. [WALL-01] [WALL-02] [HP-05] [HP-06]

### Top recommendations

Ship the three unlanded payload edits and the four sentence fixes. Leave every learn list alone. Add the guard as a candy passive and the zero-AP gate on Crystal Focus, and leave the three 0-AP damage moves for a pass that can put the gate under them. Do not author the dormant chemistry rows.

### Questions only Cronus can answer

1. Keep the nine dormant chemistry rows with no producer, or delete them? **Default:** keep them, author nothing. A free FOMO or Dusted shortens fights.
2. Delete the seventeen deprecated rows, or the seven enum-only names? **Default:** leave the enum values so old assets still deserialize. Do not author producers.
3. Is candy the long-term home for Bot Swarm, MEV, Thread Lock, Gas Spike, FUD, Burned Tokens, Encrypted Seal, Glitched Mind, Yield, Sear Field, Broadcast, 51% Attacked, and Damage Intercept? **Default:** yes. Every current pool already passes the band, and Kitsauto's five stays as decided.
4. FUD is Burned's profile key, and the only move is Encrypted. Retype the move, or fix the profile sentence? **Default:** leave `verification_lock` Encrypted. The profile cell is the stale line.
5. Marrowhead's Shard move is the Frozen Assets players actually learn. Should `lock_assets` stay candy? **Default:** yes. Do not open Gilarime's list.
6. Ghost is the only Meme primary and has 0 HP. Is entanglement the way a living fighter equips `hype_train` after Surging is added? **Default:** yes. Do not put the move on a learn list.
7. `debuff_script`'s permanent stages outlive the Epic. Is the rarity fix worth making the Common expire? **Default:** yes. The paid opener lengthens either way.
8. Burned Tokens heals both Kindled and Rugged, and the summary names Kindled only. Narrow the heal, or fix the sentence? **Default:** fix the sentence. Leave `deflation_mark` unpooled.
9. Crystal Focus says "At 0 AP" and the selector does not check. Add the gate, or rewrite the card to a free heal? **Default:** add the gate. Do not rewrite it into a free heal. The ungated chooser already presses it when nobody is at 0 AP.
10. Double-Spend Guard still has no move and no symbol. Add the candy passive now, or wait for a drain-on clock? **Default:** add the candy passive and the engine hook. Do not put it in a pool. This instrument cannot show the drains it blocks.

## Sources

Snapshot root used by both scripts. Check ids are the PASS lines. Fight numbers are the sim lines named above.

- `Docs/Specs/Combat/Data/Statuses.csv`, `Moves.csv`, `SpeciesMovePools.csv`, `Modifiers.csv`
- `Docs/Specs/Combat/COMBAT_TypeProfiles.md`
- `Assets/Scripts/Combat/Runtime/Data/StatusId.cs`, `StatusInstance.cs`, `MoveEnums.cs`
- `Assets/Scripts/Combat/Runtime/Engine/StatusClock.cs`, `StatusProcessor.cs`, `CombatResolver.cs`, `DamageCalculator.cs`, `BuffGate.cs`
- `Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs`, `CombatResolverConfigSO.cs`
- `Assets/Scripts/Combat/Runtime/Services/SustainHpUtility.cs`
- `Assets/Data/Combat/Config/CombatResolverConfig_Default.asset`, `ProgressionConfig_Default.asset`
- `Assets/Data/Combat/ChainlingSpecies/*.asset`
- `Docs/Combat/COMBAT_ISSUES_MASTER_V3.md` for the settled decisions this round does not reopen
- `Docs/Combat/Design/STATUS_PRODUCER_GAPS_V3_ANALYSIS.md` as the prior round, not as the live numbers
- `_plans/learn_pool_rarity_6d7ff36f.plan.md` as the band constraint. The snapshot's pools are the membership this round measured
