# PASSIVES_AND_STATUSES_V4

**PROPOSAL.** Docs only. No combat file was edited. No branch, no commit, no PR.

Source of truth: the snapshot `chainbound_combat_snapshot_slim_20261101_1026` (local tree, 2026-11-01 ~10:26 AM CST), unzipped outside the repo. The GitHub checkout was not used for facts. `passives_statuses_v4_check.py` re-reads that tree. `passives_statuses_v4_sim.py` wrote every fight number. The verbatim block is at the end. Check ids in the text are the script's claims.

CHECK_TALLY: 54 PASS / 0 FAIL / 54 claims

## (a) Headline

Passives and statuses are in better shape than the last audit, and they are a weak survivability tool.

The engine already runs the decided chemistry: one reaction per attacking type, the four pair overrides gone, legacy chemistry mode deleted, Prime and Surge off. The HP taper, the cost-curve tap moves, and the AP-tempo package are not in the data. Walls are still the recorded percents (Blockade is still 60%). Thirty passive moves exist. Seven are in a learn pool. Eleven playable species have none, and the boss Cofi Lootwak has none either. Of 61 catalog statuses, 21 are operational in a real fight, 13 have a move that nobody learns, 10 have no live producer, 17 are deprecated on purpose, and 7 enum names have no catalog row.

On the bare clock (one action per fighter per turn, roll 0.925, no crit, no potency inscription, no walls, hit chance applied as expected damage), mid 1v1 first KO is median 3.00 and 0.4338 of pairs are over by turn 2. Mid 2v2 is median 2.00 and 0.9191 are over by turn 2. That 2v2 share matches the no-wall figure from the walls round, which is a cross-check on this model. The faster side does not win too often: when speeds differ, the first mover gets the KO in 0.4741 to 0.5407 of the mid live-HP rows.

Stripping the pooled passives does not lengthen that clock. Patience, Status Resistance, Parallel Passive, and Uplink move the mid 1v1 by-turn-2 share by 0.0000. Immutable Ledger shortens it: removing Ledger drops the share by 0.0294, because the +1 AP is the part that matters inside a 3-turn fight and the 20% first-hit cut does not buy a turn. Kindling and Streamlined Flow each add about 0.0074 to the by-turn-2 share. Signature reactions, compared with the same advantage and resist multipliers and no status, raise mid 1v1 by-turn-2 from 0.3824 to 0.4338. Burn, Shatter, Exposed, and Charged outweigh Drained, Jammed, Taxed, Slowed, and Drip.

The HP taper (36% at 102 HP down to 28% at 168 HP) is the lever that moves the roster. Mid 1v1 by-turn-2 falls from 0.4338 to 0.2500 and the median stays 3.00. Late 1v1 median moves from 3.00 to 4.00 and by-turn-2 falls from 0.2426 to 0.0588. Mid 2v2 stays median 2.00 (by-turn-2 0.7647). A **PROPOSAL** shell on the five species at or under 110 base HP (12% less damage taken, and 4% max HP back at end of turn if they were hit) gets those bodies from a personal median of 2.00 to 3.00 on live HP, and together with the taper it is the cell that lifts late 2v2 from median 2.00 to 3.00. Nothing in that package crosses the stall line (fights past 7 turns stay under 0.07, and no fight is still going at the turn-12 cap). Flipping Exposed and softening Slowed barely moves the roster. Do not do that. Do not add burst to Ledger.

So: keep the signature list, fix the passive cards and the two dead gates that are still wrong, and do not ask passives or new named statuses to do the job the HP taper does. A small innate shell on the five fragile species is the only passive-shaped add that earns its place, and it still leaves mid 2v2 at a 2-turn median.

## What this snapshot already decided

These are implemented. They are not proposals.

| Decision | In this tree | Check |
|---|---|---|
| Signature is the only chemistry. One attacking type, one reaction. | `SignatureChemistryRules.TryGetSignature` replaces the matrix cell. 13 cases. Meme returns false. | PV4-SIG-LIVE, PV4-SIG-N, PV4-SIG-MEME |
| The four pair overrides are gone. | Node→Forked is Pumped, Gas→Staked is Taxed, Burned→Staked is Rugged, Mined→Block is Pumped. Block→Forked stays Anchored because that is Block's own signature. | PV4-SIG-LIVE |
| Legacy chemistry mode is deleted. | `CombatResolverConfigSO` has no `chemistryOutputMode`. | PV4-NO-MODE |
| Backlash keeps the damage and applies nothing. | 2 matrix cells still store status 118. The lookup marks them Retired. | PV4-BACKLASH, PV4-MATRIX-N |
| Prime and Surge stay off. | `enableChainMarks = false`. | PV4-PRIME-OFF |
| Effects v2 streamline is in the git log (`57312dce`). | End step is passives, then status ticks, then bench recharge that skips the active fighter. | PV4-ORDER-EOT, PV4-ORDER-BENCH, PV4-ORDER-BENCH-SKIP |

The matrix asset still stores the old per-cell status ids. The fight does not apply them. A 2-argument lookup would. Anything that still calls the 2-argument form would resurrect legacy chemistry. The resolver's fight path uses the 3-argument form.

Not implemented, still proposals from earlier rounds:

- The HP taper. Keyper is still 102 and Blockwyrm is still 168. (PV4-HP-LIVE)
- The four typed common taps from the cost-curve round (`ember_tap`, `node_tap`, and the other two). (PV4-NO-TAP-MOVES)
- Any change to turn regen. It is still +2, cap 10. (PV4-AP2)
- Wall percents. Blockade is still a 60% melee wall. (PV4-WALL-60) The walls round's proposal was to leave those numbers alone, so this is consistent with that proposal, not a new wall pass.

## (b) Earlier findings

### Passives V3

| Finding | Now | Check |
|---|---|---|
| Low AP Surge and Low AP Burst gate on 1 AP after a +2 regen, so they do not fire. Burst is still Speed +3. | Still open | PV4-LOWAP, PV4-LOWAP-TEXT |
| On-miss passives run for the attacker and the defender. | Still open | PV4-ONMISS-BOTH |
| Automated Pressure drops a random stat. Bot is the AP-denial type. | Still open | PV4-BOT-STAT |
| Passive `stageChanges` skip Cipher Lock. Desperation Surge and Gecko Guard use that path. | Still open | PV4-CIPHER-SKIP |
| Kindling's card should say Burn, 6%, one end step. | Fixed. The card says that. The id and the 6% are unchanged. | PV4-KINDLE-TEXT, PV4-BURN-6 |
| Meme Momentum's card omits the miss AP drain. | Still open | PV4-MEME-TEXT |
| Streamlined Flow's card omits the floor of 1 AP. | Still open | PV4-FLOW-TEXT |
| Firewall Passive wears the Firewall status's name. | Still open. It is not in a pool. | PV4-FIREWALL-NAME |
| On Crit Bonus is an id branch with trigger None and no payload. | Still open | PV4-CRIT-TRIGGER |
| Gecko Guard is unpooled, recharge 999, Def +2 and Speed +1. | Still open, and it should stay unpooled. Gilarime's only top rarity is Cryo Ray. | PV4-GECKO |
| Patience cap +6, deferred. | Still deferred. The strip does not see it on a 3-turn clock. | PV4-PATIENCE-CAP |
| Fee Collector, Double-or-Nothing, and Meme Momentum stay out of pools. | Still true. No Meme body. | PV4-FEE-UNPOOLED, PV4-MEME-UNPOOLED |
| End step is passives then statuses. Bench recharge skips the active. | Still true. Line numbers moved with the streamline. The order did not. | PV4-ORDER-EOT, PV4-ORDER-BENCH |
| Twelve species have no passive, counting Cofi. | Eleven playable, plus Cofi. The playable list lost nobody and gained nobody. | PV4-NO-PASSIVE-SPECIES, PV4-COFI-NO-PASSIVE |
| `DrainAp` aimed at a random foe can hit the owner, because the fallback does not roll a foe. | Still true. No current passive uses that shape. The Bot rewrite needs the fix first. | PV4-DRAIN-RANDOM |

The V3 sim deltas (Ledger +20.96 win rate, Patience +7.35) were win rates in a different model. This round measures turns to first KO. Ledger's win-rate lead can be real and still not buy a turn of survival, which is what the strip shows.

### Passives and statuses v1, and the producer-gap notes

Fixed since those notes, do not rebuild:

- Bench recharge ticks on the bench only. (PV4-ORDER-BENCH)
- End-of-turn passives run before status ticks. (PV4-ORDER-EOT)
- Kindled is 6% and the card says Burn. (PV4-KINDLE-TEXT)
- Burned Tokens heals the applier of Burn and Kindled ticks. (PV4-BURN-HEAL)
- Immovable's card says Melee Def +2 for 2 turns. The swap-immunity sentence is gone. The code blocks switches on Frozen Assets, not on Immovable, which now matches the card. (PV4-IMMOVABLE-TEXT, PV4-IMMOVABLE-SWAP)
- HODLed has a producer, and it is in a pool: Hopoch's signature `yield_spike`. (PV4-HODL-PROD)
- `crash_routine` applies Glitched Mind. It is not in a pool. (PV4-GLITCH-PROD)
- `debuff_script` is no longer in Kitsauto's pool, so the "Common permanent stage beats the Epic status inside the pool" inversion is obsolete. The move itself is still a permanent Atk −1 and Def −1 with no duration. (PV4-DEBUFF-OUT)
- Drained is no longer an end-step drain that removes 0 from a spender. It cuts the next turn's regen from +2 to +1. (PV4-DRAINED-CUT)
- Signature burn is 6% per tick, 12% if the same burn is reapplied, for 2 ticks. The old escalating 1/16 Rugged is not what the fight runs. (PV4-BURN-6)
- Jammed is Accuracy −1. That fix from the producer-gap round held.

Still open:

- Low AP pair, on-miss owner, Bot passive shape, Cipher Lock on passive stages, the three card sentences above.
- `hype_train` still has an empty status cell. The Surging proposal was never applied. (PV4-HYPE-EMPTY)
- `bot_swarm` is still Bot Swarm for 1 turn, and it is in no pool. (PV4-BOTSWARM-1)
- Yield has move producers and none of them are in a pool. Charged from Mined and Node covers the same +1 AP job in fights that actually happen.
- Thread Lock still sets `threadLockBlockedUntilTurn = turn + 2`, so a recast does not lock every turn. It is unpooled. Do not put it on Kitsauto. (PV4-THREAD-GAP)
- Shattered's chip and Def −1 still land before the triggering hit's damage. That is burst on Shard advantage. It is the decided signature, not a regression to relitigate.
- Defueled, Leaked, FOMO, Dusted, Corroded, Isolated, Firewall, Cascade Failure, and Siphoned have no live producer. The matrix still names some of them. The fight applies the signature instead. Do not build those cells back.

Obsolete:

- Rebuilding Jammed, cipher shot's payload, the end-step order, or an Overleveraged recoil.
- Giving producers to Rekt, Offline, Relay, Unsealed, the coating statuses, or Backlash. They are marked deprecated. (See the deprecated list below.)
- The v1 "statuses tick, then passives" complaint.

## (c) Inventory

### Passives

`MoveCategory.Passive` rows in `Moves.csv`: 30. No Common. The seven in a species pool are Uplink (Validape), Kindling (Cinislug), Streamlined Flow (Humpacked, signature), Parallel Passive (Crackett), Immutable Ledger (Blockwyrm, signature), Patience Passive (Hopoch), and Status Resistance (Hopoch). (PV4-PASSIVE-N, PV4-PASSIVE-POOLED)

Playable species with no passive: Balloom, Deghoul, Forkrook, Gilarime, Keyper, Kitsauto, Kodiax, Kreechank, Marrowhead, Minefolk, Rattlestake. (PV4-NO-PASSIVE-SPECIES)

| Move | Rarity / type | Trigger | What it does | Pool | Fires in a fight? |
|---|---|---|---|---|---|
| Turn Start AP Gain | Epic / None | Turn start | +1 AP | none | Would, if equipped. Candy. |
| On Hit Momentum | Rare / None | On hit | 25% Atk +1, cap +3 | none | Candy. Payload skips the id branch. |
| On Crit Bonus | Rare / None | None | Id branch grants +1 AP on crit | none | The trigger column does not say On Crit. (PV4-CRIT-TRIGGER) |
| Defensive Reflex | Legendary / None | End of turn | 20% less damage, −1 AP at end of turn | none | Candy. The AP cost fights the mitigation. |
| Sustain Regen | Rare / None | End of turn | Heal 3% | none | Candy. |
| Deep Sustain | Rare / None | End of turn | Heal 6%, same rarity as Sustain Regen | none | Candy. Out of line with its twin. |
| Status Resistance | Rare / None | End of turn | 50% cleanse of one General debuff | Hopoch | Runs. Signature statuses are chemistry, so it does not clear them. Strip delta 0. |
| Emergency Recovery | Rare / None | HP ≤ 25, once | Heal 15% | none | Candy. |
| Precision Focus | Rare / None | On miss | 75% refund 1 AP, both sides of the miss | none | Would fire, on the wrong fighter half the time. |
| Reactive Ping | Rare / None | On miss | 5% max HP to the other fighter, both sides | none | Same miss bug. |
| Low AP Surge | Rare / None | Turn start | Speed +1 if AP ≤ 1 after regen | none | Does not fire after a normal +2 regen. (PV4-LOWAP) |
| Low AP Burst | Rare / None | Turn start | Speed +3 on the same gate | none | Same dead gate. Opening it as written is a tempo cheat. |
| Spite Counter | Rare / None | None | 33% mirror of a move-applied debuff | none | Chemistry does not call it. Candy. |
| Desperation Surge | Epic / None | HP ≤ 33, once | Atk +2 and +1 AP. Stage write skips Cipher Lock. | none | Candy. (PV4-CIPHER-SKIP) |
| Fee Collector | Rare / Gas | None | Drains 1 from the first opposing actor who has more AP | none | Would fire. Leave it out. Deghoul's signature is already Transaction Tax. |
| Immutable Ledger | Legendary / Block | On damage taken | First hit of the turn: 20% less, +1 AP | Blockwyrm | Runs. The AP is the part the clock feels. |
| Firewall Passive | Rare / Encrypted | On damage taken | Projectile hits, including spread, 25% less | none | Would fire. Name collides with the Firewall status. |
| Conductive Counter | Legendary / Forked | On damage taken | Once a turn, 15% of contact damage back, +1 AP | none | Candy. |
| Patience Passive | Rare / Staked | End of turn | Melee Def +1 up to +6, and 5% heal if you dealt no damage | Hopoch | Runs. Melee Def does nothing to ranged hits. The cap is not reached before the KO. |
| Stake Refund | Epic / Staked | On buff expired | +1 AP | none | Candy. |
| Streamlined Flow | Legendary / Compressed | On action | −1 AP while HP is above 70, cost floors at 1, and that action drops Melee Def 1 | Humpacked | Runs. The card does not say the floor. (PV4-FLOW-TEXT) |
| Automated Pressure | Rare / Bot | End of turn | Random foe, random core stat, −1 | none | Would fire, and it is the wrong effect for Bot. |
| Unstable Code | Rare / Glitched | Turn start | Random core stat +1 or +2 every turn | none | Candy. |
| Parallel Passive | Rare / Shard | On ally hit | 25% Speed +1, cap +2 | Crackett | Runs in 2v2. Strip delta 0. |
| Shattered Armor | Rare / Shard | On hit | Super-effective hit: 5% mitigation this turn and +1 AP, once a turn | none | Left Marrowhead so the learn-pool band would hold. Leave it out. |
| Double-or-Nothing | Mythic / Meme | End of turn | 60% +1 AP, 40% −1 AP | none | Expected value is a fifth of an AP. No Meme body. |
| Meme Momentum | Mythic / Meme | End of turn | Hit: both Atk +2 and +2 AP. Miss: both Atk −1 and −1 AP. The card omits the AP. | none | Same. (PV4-MEME-TEXT) |
| Gecko Guard | Legendary / Frozen | HP ≤ 50, once | Def +2 and Speed +1. Recharge 999 is unused because it cannot be cast. | none | Candy. Not a speed-control passive. |
| Uplink | Uncommon / Node | On action | An ally you buffed gains 1 AP, once per ally per turn | Validape | Runs only if Validape buffs. A damage-greedy turn never does. Strip delta 0. |
| Kindling | Uncommon / Burned | On hit | A damaging hit that leaves the foe alive applies Burn, 6% at end of turn | Cinislug | Runs. Small on the clock. |

A passive costs 0 AP and cannot be selected as an action. Modifier rows with scope Passive (swap-in mitigation, Max HP% inscriptions, Sticky Mirror) are inscriptions on a host move. They are not species passives. This round does not re-rank them. All-Stat Burn's text still says it is retired.

### Statuses

`Statuses.csv` has 61 rows. `StatusId.cs` has 68 names besides None. There are 61 status assets. No CSV id is missing from the enum. Enum names with no CSV row and no asset: BridgedOut, CompressedData, DustStorm, ForkedChain, MemeSurge, NodeRelay, Reinforced. Dead names. No proposal. (PV4-STATUS-N, PV4-ENUM-ONLY, PV4-CSV-ONLY)

The matrix has 57 advantage cells and 2 Backlash cells. (PV4-MATRIX-N, PV4-BACKLASH)

**Operational** (a live producer, and the engine reads the effect). Signature duration is the override in `SignatureChemistryRules`, not the catalog default.

| Status | Live producer | Duration in the fight | What the player gets |
|---|---|---|---|
| Pumped | Node advantage, to the ally (or self if no ally). Mined advantage, to self. | 1 end step, +1 AP | Charged |
| Taxed | Gas advantage, on the foe | Next move costs +1 AP | The move text can say it. The pip is the record. |
| Anchored | Block advantage, on the foe. Also `isolation_tool`, which Crackett and Marrowhead learn. | Next damaging move is single-target | Matters in 2v2 |
| Jammed | Encrypted advantage | Accuracy −1, holds through the next turn | Fewer hits land |
| Rugged | Burned advantage | 2 end steps, 6% max HP, 12% if reapplied | Burn |
| Slowed | Frozen advantage | Speed −2, holds through the next turn | Turn order, not damage |
| Splinter | Forked advantage, on the attacker | Next damaging move splashes | Focus |
| Drip | Staked advantage, on the attacker | 2 end steps, heal 6% | Regen |
| Discount | Compressed advantage, on the attacker | Next move costs 1 less, not on a recharge move | Tempo for the attacker |
| Drained | Bot advantage | Next regen is +1 instead of +2 | AP denial |
| Exposed | Glitched advantage | +15% damage taken, holds through the next turn. Shares a body with Exploit Mark and does not stack with it. | This shortens fights |
| Shattered | Shard advantage | Chip 8% current HP and Melee Def −1 before the hit | This shortens fights |
| HODLed | `yield_spike`, Hopoch's signature, on self for 2 | Melee Def +1 each end step, reverts when it expires | A wall button on a hit |
| Shard Partition | `shard_partition`, Crackett's signature | Team Speed +1, reverts | Tempo |
| Frozen Assets | `partition_shot`, in Marrowhead's pool | Blocks a voluntary switch | Trap |
| Exploit Mark | `exploit_window`, in Minefolk's pool | +15% damage taken for 2 turns | Same body as Exposed |
| Immovable | `immovable_stance`, in Blockwyrm's pool, 1 AP | Melee Def +2 for 2 turns, then it reverts | Real, and the damage-greedy clock skips it unless told to open with it |
| Staggered | `bug_fix`, in Kreechank's pool, on self | Next move −10% | A self-tax on the cleanse |
| Kindled | Kindling, Cinislug's pool | 6% once, the same end step | Burn. One tick. |
| Cipher Locked | `cipher_shot`, Keyper's pool | Cannot receive buffs for 2 turns | Does not stop damage |
| Recharging | Any move with a recharge column, including the walls in pools | The recharge timer | Bench tick advances this and nothing else |

**Ungranted** (a move exists, and no learn pool contains it): Glitched Mind (`crash_routine`), FUD (`verification_lock`), 51% Attacked (`majority_pressure`, now Block, duration 2), MEV Extracted (`mev_extract`), Bot Swarm (`bot_swarm`, duration 1), Encrypted Seal (`proof_shield`), Burned Tokens (`deflation_mark`; the heal body exists and the move is unpooled), Gas Spike (`fuel_surge`, left Balloom's pool on purpose), Thread Lock (`thread_lock`), Broadcast, Yield (`rally_cry`, `refinery`, `yield_cycle`), Surging (`risk_spike`), Sear Field (`sear_field`).

**No live producer.** The classifier looks at `StatusEffects`, the signature table, Kindling, and recharge. Damage Intercept is the exception: `CombatResolver` applies it when the move id is `damage_intercept` or `signal_redirect`, and neither move is in a pool. (PV4-INTERCEPT) The other nine are Leaked, Defueled, FOMO, Siphoned, Dusted, Corroded, Cascade Failure, Isolated, and Firewall. Firewall the status is not Firewall Passive. Do not reconnect these to the matrix.

**Deprecated, leave them:** Overclocked, Bridged, Firewalled, Halted, Crashed, Evasive, Amplified, Narrowcast, Backlash, Liquidity Pump, Type Coating, Hyped Type Coating, Rekt, Offline, Overleveraged, Unsealed, Relay.

Tick order, this tree: turn regen (with the Drained cut) before turn-start passives; on a hit, chemistry then the damage number; end of turn, passives, then mitigation and barrier timers, then status ticks (Kindled before Burn), then buff-expired passives, then bench recharge. Owned stages revert when the status expires. Move-column stages still have no duration. Patience's Def does not end. That is why a cap would matter in a long fight, and this clock is not a long fight.

## (d) Measurement

`passives_statuses_v4_sim.py`. Directed pairs of the 17 playable species, mirrors excluded, n=272. Ghost (HP 0) and Cofi are out. Mid is Cycle 2, IV 0, no stat picks. Late is Cycle 5, IV +5, 2 HP picks, 2 picks on the higher attack, 1 pick on that defense. Stars do not scale stats. One action per active fighter per turn, which is what `BuildActionQueue` does. Both sides spend that action on the affordable damaging move with the highest expected damage into the lowest-HP foe. Typed wins a tie. Spread is a tiebreak, not a reason to give up the focus hit. Chemistry is the live signature chart, or the same 1.2 / 0.8 multipliers with no status (`damage_only`). Roll 0.925, no crit, STAB off, mitigation floor 10% of `power × atk/def`. A power-46 hit at attack 60 vs defense 54 is 48 before mitigation. (FORMULA line.)

The shell species are the ones at or under the 25th-percentile base HP, which is 110: Deghoul 106, Forkrook 104, Keyper 102, Marrowhead 108, Rattlestake 110. The shell is 12% less damage taken, and 4% max HP restored at end of turn if they were hit. Soften changes Slowed so the slowed fighter's hits deal 10% less, and changes Exposed from +15% damage taken to −15%. Those two numbers are proposal knobs, not live data. Package is shell plus soften. Guard makes Blockwyrm open with Immovable Stance. `no_riders` turns off statuses that ride damaging moves (HODLed and the rest) and leaves signature chemistry on.

Stall, for this round, is a median past 7 or a share of fights past 7 of at least 0.08. The turn cap is 12. Unfinished fights count as 13.

### The cells that matter

Mid, live HP, signature chemistry.

| Clock | Median | By turn 2 | Past 7 | First mover, when faster | Stall |
|---|---:|---:|---:|---:|---|
| 1v1 current | 3.00 | 0.4338 | 0.0000 | 0.4741 | no |
| 1v1 no passives | 3.00 | 0.3897 | 0.0074 | 0.5037 | no |
| 1v1 shell | 3.00 | 0.3750 | 0.0000 | 0.5111 | no |
| 1v1 soften | 3.00 | 0.4265 | 0.0000 | 0.4593 | no |
| 1v1 open with Immovable | 3.00 | 0.4044 | 0.0000 | 0.4889 | no |
| 1v1 package | 3.00 | 0.3676 | 0.0000 | 0.5111 | no |
| 1v1 damage only, passives on | 3.00 | 0.3824 | 0.0000 | 0.4741 | no |
| 2v2 current | 2.00 | 0.9191 | 0.0000 | 0.5333 | no |
| 2v2 shell | 2.00 | 0.8824 | 0.0000 | 0.5407 | no |
| 2v2 package | 2.00 | 0.8824 | 0.0000 | 0.5407 | no |

Signature statuses shorten the 1v1 clock by 0.0514 of pairs (0.4338 versus 0.3824). Passives shorten it by 0.0441 (0.4338 versus 0.3897). The shell gives some of that back. Soften gives almost none.

The taper, signature chemistry, 1v1 and 2v2.

| Clock | Median | By turn 2 | Past 7 |
|---|---:|---:|---:|
| Mid 1v1, taper, current passives | 3.00 | 0.2500 | 0.0147 |
| Mid 1v1, taper, shell | 4.00 | 0.1912 | 0.0221 |
| Mid 1v1, taper, package | 4.00 | 0.1838 | 0.0221 |
| Mid 2v2, taper, current | 2.00 | 0.7647 | 0.0000 |
| Mid 2v2, taper, package | 2.00 | 0.7059 | 0.0000 |
| Late 1v1, live, current | 3.00 | 0.2426 | 0.0074 |
| Late 1v1, taper, current | 4.00 | 0.0588 | 0.0221 |
| Late 1v1, taper, shell | 4.00 | 0.0588 | 0.0662 |
| Late 2v2, live, current | 2.00 | 0.7721 | 0.0000 |
| Late 2v2, taper, current | 2.00 | 0.5882 | 0.0000 |
| Late 2v2, taper, shell | 3.00 | 0.4853 | 0.0000 |
| Late 2v2, taper, package | 3.00 | 0.4779 | 0.0000 |

The only stall flag in the whole grid is late 1v1, taper, damage-only, and passives off: past-7 share 0.0809. That cell turns the sustain off. It is not a proposal. Late 1v1 taper plus the shell is 0.0662 and stays under the line. No cell leaves a fight unfinished at a rate that matters (the highest unfinished share on the taper-plus-shell cells is 0).

Fragile species, as the side being hit, mid 1v1. `owner_down` is the median turn they die.

| HP | Package | Their median down | Fight median |
|---|---|---:|---:|
| Live | current | 2.00 | 3.00 |
| Live | shell | 3.00 | 3.00 |
| Taper | current | 3.00 | 3.00 |
| Taper | shell | 3.00 | 4.00 |

The taper alone moves those five off a turn-2 death. The shell alone does the same. Stacking them moves the fight median to 4 and does not move their personal median past 3.

### What each pooled passive adds

Strip one passive, mid, live HP, signature, everyone else unchanged. Delta is stripped minus current. A negative by-turn-2 delta means the passive was making fights end sooner.

| Passive | 1v1 by turn 2 | Delta | 2v2 delta |
|---|---:|---:|---:|
| Immutable Ledger | 0.4044 | −0.0294 | −0.0074 |
| Patience Passive | 0.4338 | 0.0000 | 0.0000 |
| Status Resistance | 0.4338 | 0.0000 | 0.0000 |
| Kindling | 0.4265 | −0.0074 | −0.0074 |
| Streamlined Flow | 0.4265 | −0.0074 | −0.0074 |
| Parallel Passive | 0.4338 | 0.0000 | 0.0000 |
| Uplink | 0.4338 | 0.0000 | 0.0000 |

No strip moves the median. Ledger, Kindling, and Streamlined Flow are the offensive side of the passive list. Patience does not buy a turn before the KO, because Melee Def does not apply to ranged hits and the fight ends before Def +6 exists. Status Resistance does not see chemistry ailments. Uplink does not fire when the turn is spent on a hit. Parallel's 25% Speed +1 does not change who dies first.

`no_riders` matches `current` on mid 1v1 by-turn-2 (0.4338). HODLed and the other damaging-move riders are not what ends these fights. The signature chart is.

## (e) Readability

Cronus wants one-off effects in the move's own sentence, and a short list of named statuses. The glossary already does this for the signature set: Burn, Charged, Drained (regen cut), Regen, Exposed, Isolated, Trapped, Glitched, Sealed, Locked, Leak. Keep those words. Do not add a name.

Earn a name, because more than one move or a type's whole advantage applies them, and the pip has to last:

- Burn (Rugged and Kindled). One word, two rates, 6% and 12%.
- Charged (Pumped, and Yield if a pooled move ever grants it).
- Drained (Drained and MEV Extracted). The chip should keep saying regen cut, not "+1".
- Regen (Drip, and Siphoned if it ever has a producer again).
- Exposed (Exposed and Exploit Mark). One pip, they do not stack.
- The gates: Sealed, Locked, Isolated, Trapped, Glitched.

Fold into the move's own sentence, and stop teaching them as a separate name where the move is the only producer:

- Taxed, Discount, Anchored, Jammed, Slowed, Splinter, Shattered. They are the signature reactions. The HUD can keep a short pip (the streamline already does for several). The move and the type chart should say the effect in one line: "Gas taxes the next move +1 AP", "Shard chips 8% and drops Def 1 before the hit". Do not invent a second status for any of them.
- HODLed on `yield_spike`. The sentence can be "Def +1 at each end step for 2 turns, then it ends." The name HODLed is optional. Hopoch already has Patience, which is a different Def and does not end. Those two Defs on one body are the readability problem, not the power problem. See the questions.
- Immovable. The card already says the effect. The status name can stay as the pip for "Def +2, 2 turns" because Blockwyrm opens with it. Do not add swap immunity back.
- Staggered on `bug_fix`. The card should say "your next move deals 10% less." It already is a self-tax. No new name.
- Cipher Locked. "The foe cannot gain buffs for 2 turns" belongs on `cipher_shot`. Locked is a fine one-word pip.
- Shard Partition, Frozen Assets. One move each, both pooled. The sentence on the move is enough. The pip can stay because the effect lasts two turns or blocks a switch.
- Every ungranted status in the list above. Do not add a name, and do not add a producer, unless a later round builds the move for its type and the effect is still one sentence.

Do not fold a stage into a status just to have a pip. Patience's Def is the passive's sentence. Streamlined Flow's discount and Def drop are the passive's sentence.

## (f) AI

The enemy AI does not play around passives, and it only half-plays statuses.

`UtilityStatusAI` adds score for Kindling's expected chip and for Uplink when the move buffs an ally. (PV4-AI-KINDLE, PV4-AI-UPLINK) No personality names Patience, Ledger, Status Resistance, Streamlined Flow, or a cleanse. (PV4-AI-NO-CLEANSE) `EstimateDamage` is power times attack over 100, times accuracy. The comment says it ignores chemistry. It also ignores defense, so a Def +2 wall looks like a normal target. (PV4-AI-ESTIMATE)

What it does handle: `AIHelpers` will not treat a spread as a free double hit while the actor is Anchored or holding Splinter, and it asks `AIChemistryContext` for a per-target score when that context is set. (PV4-AI-ANCHOR) `DefensiveAI` takes a lethal hit first, banks for a greater block, swaps under 20% HP, and heals an ally under 40%. It does not value Immovable, a Def stage, or a damage-reduction passive. `AggressiveAI` picks the efficient hit and does not read status payloads.

So a foe with Ledger is not focused, a foe with Patience is not played around, a cleanse is not saved for Burn, and Taxed is not respected except insofar as the eligibility check rejects a move the actor cannot afford. That is a real gap. It is not why fights are short. Fixing the estimate to include defense would make the AI play the walls that already exist. It would not create those walls.

## (g) Proposals

All **PROPOSAL**. None of these change a learn-pool membership. The wild pools are already on the 3+1+signature band. The five fragile species are Common or Uncommon, and their one-step-higher slot is already filled. A new passive in the pool would break that band or delete a move the rarity plan just placed. The shell, if it ships, is an innate on the species, not a `Moves.csv` row and not a pool edit.

Ranked.

**1. Do not ask passives or statuses to replace the HP taper.** The taper is what moves mid 1v1 by-turn-2 from 0.4338 to 0.2500 and late 1v1 median from 3 to 4. This round does not re-litigate the taper's shape. It says the passive list cannot do that job. Ship the taper from `HP_SURVIVABILITY_V1.md` when Cronus wants the clock moved, and leave wall percents and the +2 regen where they are.

**2. Innate shell on the five fragile species, and only if the taper is not doing that job alone.** Deghoul, Forkrook, Keyper, Marrowhead, Rattlestake. Incoming damage is 12% lower. If they took damage this turn, they heal 4% max HP at end of turn, after the burn tick, so a 6% Burn does not erase the heal. No new status name. The species description says it. On live HP their personal median moves from 2.00 to 3.00. With the taper, do not also ship the shell unless the goal is late 2v2 median 3 (by-turn-2 0.4853, past-7 share 0.0000). Mid 2v2 stays median 2 either way. This does not add burst. It does not stall on this clock.

**3. Leave the signature chart alone.** Do not flip Exposed. Do not add a damage cut to Slowed. Soften moved mid 1v1 by-turn-2 from 0.4338 to 0.4265. That is not worth touching a decided reaction. Do not buff Burn, Shatter, Charged, or Discount. They are the part of chemistry that makes fights shorter.

**4. Repair the passive candy that is lying, without putting any of it in a pool.**

- Low AP Surge: gate `APAtMost:2`. Keep Speed +1.
- Low AP Burst: same gate, and the effect becomes +1 AP, not Speed +3. A lone gate fix is a tempo cheat.
- On-miss passives belong to the fighter who was missed.
- Automated Pressure becomes "one living foe loses 1 AP at end of turn", after `DrainAp` can actually pick a random foe. It stays out of Kitsauto's pool.
- Passive `stageChanges` go through the same Cipher Lock gate as utility stages.
- Cards: Meme Momentum names the miss AP loss. Streamlined Flow names the floor of 1. Firewall Passive's display name becomes Cipher Screen. On Crit Bonus gets trigger On Crit and a `GainAP` payload so the id branch is not load-bearing.

**5. Do not cap Patience in this round.** The strip is 0.0000. A cap of +2 is a real nerf in a long fight and a no-op in this one. Revisit it only after the taper (and the shell, if it ships) is on the clock and Hopoch is still ending fights by Def stacking. HODLed already gives Hopoch a Def that ends. Patience's Def does not. That is the sentence to fix, not the number.

**6. Do not build producers for the dead or deprecated list.** Prefer building out empty moves when a type is missing its job. The moves that are empty of a status and were already named for one (`hype_train` and Surging, `bot_swarm` at duration 1) stay candy until a round that is allowed to touch their rarity and their pool. Giving `hype_train` a +25% next-hit rider adds burst. Do not do it in a survivability round. Extending Bot Swarm to 2 turns on an unpooled Epic does not change a fight anyone plays.

**7. AI, after the AI v3 handoff, not before.** `EstimateDamage` should divide by the foe's defense. That is the change that makes Patience, HODLed, and Immovable visible. Scoring a cleanse against Burn can wait until a pooled cleanse exists that sees chemistry. Status Resistance does not.

What this package does not do: it does not get mid 2v2 off a 2-turn median. Two bodies focusing one body still delete someone on turn 2 in 0.7059 of mid taper-plus-package fights and in 0.8824 of mid live-HP shell fights. If that is the clock Cronus wants moved, the taper has to be larger than 36-to-28, or 2v2 damage has to come down some other way. A new passive will not do it. Flag: any proposal that raises Ledger's AP, opens Low AP Burst as Speed +3, or adds Surging to a pooled hit is burst. This list does none of those.

## (h) Implementation handoff

Paste-ready. The implementer does not commit and does not push. CRLF line endings on every text file they touch. Re-export `gameplay-manifest.json` once, at the end, after the data edits. Do not edit anything under `Docs/GameTheory/`, `AgentScripts/`, or `Supabase/supabase/.temp/`. Do not edit a learn pool. Do not add a named status.

**Phase A. Cards only. No numbers.**

- `Docs/Specs/Combat/Data/Moves.csv` row `meme_momentum`. Description names the miss: both Atk fall by 1 and you lose 1 AP, at end of turn.
- Same file, row `streamlined_flow`. Description includes "minimum 1".
- Same file, row `firewall_passive`. DisplayName becomes `Cipher Screen`. The move id stays. Description stays the 25% projectile line.
- Acceptance: `MemeMomentumCard_NamesTheMissDrain` asserts the description contains "lose 1 AP". `StreamlinedCard_SaysMinimumOne` asserts "minimum 1". `FirewallPassive_DisplayNameIsCipherScreen` asserts the display name. No pool contains `firewall_passive`.

**Phase B. Low AP pair. Data only.**

- Row `low_ap_surge`: resolve condition `Self:APAtMost:1` becomes `Self:APAtMost:2`. Utility stays Speed +1.
- Row `low_ap_burst`: same gate. Utility becomes `GainAP:1:100%:Self:low_ap_burst`. Description says +1 AP, not Speed +3.
- Acceptance: `LowApSurge_FiresWhenRegenLeavesTwoAp` ends at 0 AP, regen grants 2, Speed becomes +1. `LowApBurst_GainsOneApNotThreeSpeed` on the same setup gains 1 AP and does not change Speed.

**Phase C. On-miss owner. One call site.**

- `CombatResolver` miss path. The `OnMiss` trigger runs for the fighter who was attacked, not for the attacker.
- Acceptance: `OnMissPassive_BelongsToTheDefender`. The attacker's miss refunds nothing on the attacker and pings nothing on the attacker.

**Phase D. Bot drain. Small engine, then data. Still unpooled.**

- `UtilityEffectExecutor.DrainAp`: pass rng and context into the single-target resolve the way the random stage change already does, so `RandomEnemy` is a foe.
- Row `automated_pressure` becomes `DrainAP:1:100%:RandomEnemy:automated_pressure`. Description: "At end of turn, one living foe loses 1 AP."
- Acceptance: `AutomatedPressure_DrainsOneFoeNotSelf`. Not in Kitsauto's pool before or after.

**Phase E. Cipher Lock on passive stages.**

- `CombatResolver.TriggerPassiveMove`, the `stageChanges` loop, filters a positive stage through `BuffGate` the way the utility path already does.
- Acceptance: `PassiveStageRaise_RespectsCipherLock`. Desperation Surge applies 0 Atk while Cipher Locked and still grants the AP.

**Phase F. Shell, only if Cronus says yes. Not a move.**

- On Deghoul, Forkrook, Keyper, Marrowhead, and Rattlestake, incoming hits deal 12% less after the usual mitigation math, still subject to the 10% floor, and an end-of-turn heal of 4% max HP runs if they took damage, after Kindled and Burn.
- Do not add a row to `Moves.csv`. Do not edit `SpeciesMovePools.csv`. The species description states the effect in one sentence. No status id.
- Acceptance: `FragileShell_KeyperTakesTwelvePercentLess` and `FragileShell_DoesNotHealIfUntouched`. A species at 112 HP or more (Crackett is 112) does not get it. Re-run the sim's shell cell: mid 1v1 live signature shell stays near by-turn-2 0.3750 and past-7 0.0000.

Stop after the phase Cronus picks. If he picks A through E only, do not invent Phase F. Re-export the manifest once after the last data edit.

## (i) Backlog

Sequenced against the other open handoffs. Effort is the size of the edit, not a calendar.

| # | What | After | Why this order |
|---|---|---|---|
| 1 | Card sentences (Phase A) | Nothing | No balance. Can land beside the signature handoff, which is already in the code. |
| 2 | Low AP pair, on-miss owner, Cipher Lock gate (Phases B, C, E) | Phase A | Candy fixes. They do not touch pools, the taper, or walls. |
| 3 | HP taper, as already proposed | The signature code, which is in. Not after a new passive. | It is the lever that moves 1v1. This round does not rewrite it. |
| 4 | Fragile shell (Phase F) | A decision on question 1. Not in the same patch as a wall-percent raise. | Only if the taper is not the whole answer for those five bodies. |
| 5 | Bot drain (Phase D) | The `DrainAp` fix, and not Kitsauto's pool (AI v3 and the learn-pool plan own that row) | Right effect, wrong place to equip it. |
| 6 | AI defense estimate | AI v3's scorer, not a new scorer | Patience and Immovable stay invisible until damage estimates divide by defense. |
| 7 | Patience cap +2 | After the taper is measured and Hopoch still stalls | The strip is 0 today. A cap now is a nerf nobody can feel. |
| 8 | `hype_train` Surging, Bot Swarm duration, Yield in a pool | Not this round | Each one is either burst or a pool edit. The survivability list does not need them. |

Walls v3 said leave the percents. Cost-curve v3's tap moves are not in this tree and are not required for any row above. AP tempo v3's combined package is the taper plus the current walls plus the current regen. This backlog does not add a third sustain system on top of that.

## (j) Questions only Cronus can answer

Each default is what this proposal uses until he says otherwise.

1. **Is the clock you want moved the 2v2 fight, which stays median 2.00 on live HP no matter which passive package this sim tried?** Default: yes, and that means passives are the wrong primary tool. It blocks Phase F as a substitute for the taper. It does not block Phase F as a small extra on the five fragile species.
2. **Ship the innate shell on Deghoul, Forkrook, Keyper, Marrowhead, and Rattlestake?** Default: only if the taper is not shipping in the same patch. If both ship, late 2v2 median becomes 3.00 and mid 2v2 stays 2.00. Blocks Phase F.
3. **Low AP Burst, once the gate can fire: +1 AP, or Speed +1?** Default: +1 AP. Surge keeps Speed +1. Blocks Phase B. Speed +3 stays rejected.
4. **On a miss, who owns Precision Focus and Reactive Ping?** Default: the fighter who was attacked. Blocks Phase C.
5. **Automated Pressure becomes a 1 AP drain on one foe and stays out of every pool?** Default: yes. Blocks Phase D. It does not block Kitsauto's current pool.
6. **Patience's Def cap, now or after the taper is on the clock?** Default: after. Blocks item 7. A cap now does not change this sim.
7. **Hopoch has Patience (Def that does not end) and HODLed on the signature (Def that ends). Keep both?** Default: yes, and say both in the sentences. Do not delete HODLed's producer. Blocks any "one Def" cleanup.
8. **Any new passive enters a learn pool?** Default: no. Blocks every pool edit, including giving Forkrook, Kitsauto, or Gilarime a passive by swapping a move.
9. **Flip Exposed to a damage cut, or add a damage cut to Slowed?** Default: no. The signature chart stays. Blocks the soften cell.

## Check

`python3 passives_statuses_v4_check.py` reads the snapshot and this file. It re-runs the sim and requires every SIM, STRIP, SHELL, FORMULA, and PLAYABLE line below to appear verbatim. `python3 passives_statuses_v4_sim.py` prints that block.

The fight model is a clock, not the Unity resolver. It does not cast walls, does not roll crits, and does not apply potency inscriptions. Those are why a loaded fight in the burst and walls rounds can be shorter than the bare row here. The mid 2v2 by-turn-2 share of 0.9191 lining up with the walls round's no-wall cell is the cross-check. It is not a claim that the two sims are the same model.

## Sim block

```
SHELL threshold=110 species=deghoul,forkrook,keyper,marrowhead,rattlestake
SIM mid 1v1 live signature current n=272 median=3.00 by2=0.4338 over7=0.0000 unfinished=0.0000 first_faster=0.4741 ties=2 stall=0
SIM mid 1v1 live signature no_passive n=272 median=3.00 by2=0.3897 over7=0.0074 unfinished=0.0000 first_faster=0.5037 ties=2 stall=0
SIM mid 1v1 live signature no_riders n=272 median=3.00 by2=0.4338 over7=0.0000 unfinished=0.0000 first_faster=0.4889 ties=2 stall=0
SIM mid 1v1 live signature shell n=272 median=3.00 by2=0.3750 over7=0.0000 unfinished=0.0000 first_faster=0.5111 ties=2 stall=0
SIM mid 1v1 live signature soften n=272 median=3.00 by2=0.4265 over7=0.0000 unfinished=0.0000 first_faster=0.4741 ties=2 stall=0
SIM mid 1v1 live signature guard n=272 median=3.00 by2=0.4044 over7=0.0000 unfinished=0.0000 first_faster=0.4889 ties=2 stall=0
SIM mid 1v1 live signature package n=272 median=3.00 by2=0.3676 over7=0.0000 unfinished=0.0000 first_faster=0.5111 ties=2 stall=0
SIM mid 1v1 live damage_only current n=272 median=3.00 by2=0.3824 over7=0.0000 unfinished=0.0000 first_faster=0.4741 ties=2 stall=0
SIM mid 1v1 live damage_only no_passive n=272 median=3.00 by2=0.3529 over7=0.0074 unfinished=0.0000 first_faster=0.4963 ties=2 stall=0
SIM mid 1v1 live damage_only no_riders n=272 median=3.00 by2=0.3824 over7=0.0000 unfinished=0.0000 first_faster=0.4815 ties=2 stall=0
SIM mid 1v1 live damage_only shell n=272 median=3.00 by2=0.3309 over7=0.0000 unfinished=0.0000 first_faster=0.5185 ties=2 stall=0
SIM mid 1v1 live damage_only soften n=272 median=3.00 by2=0.3824 over7=0.0000 unfinished=0.0000 first_faster=0.4741 ties=2 stall=0
SIM mid 1v1 live damage_only guard n=272 median=3.00 by2=0.3529 over7=0.0000 unfinished=0.0000 first_faster=0.4815 ties=2 stall=0
SIM mid 1v1 live damage_only package n=272 median=3.00 by2=0.3309 over7=0.0000 unfinished=0.0000 first_faster=0.5185 ties=2 stall=0
SIM mid 1v1 taper signature current n=272 median=3.00 by2=0.2500 over7=0.0147 unfinished=0.0000 first_faster=0.4519 ties=2 stall=0
SIM mid 1v1 taper signature no_passive n=272 median=3.00 by2=0.2426 over7=0.0294 unfinished=0.0000 first_faster=0.5037 ties=2 stall=0
SIM mid 1v1 taper signature no_riders n=272 median=3.00 by2=0.2426 over7=0.0221 unfinished=0.0000 first_faster=0.4593 ties=2 stall=0
SIM mid 1v1 taper signature shell n=272 median=4.00 by2=0.1912 over7=0.0221 unfinished=0.0000 first_faster=0.4741 ties=2 stall=0
SIM mid 1v1 taper signature soften n=272 median=3.00 by2=0.2426 over7=0.0147 unfinished=0.0000 first_faster=0.4519 ties=2 stall=0
SIM mid 1v1 taper signature guard n=272 median=3.00 by2=0.2500 over7=0.0221 unfinished=0.0000 first_faster=0.4519 ties=2 stall=0
SIM mid 1v1 taper signature package n=272 median=4.00 by2=0.1838 over7=0.0221 unfinished=0.0000 first_faster=0.4741 ties=2 stall=0
SIM mid 1v1 taper damage_only current n=272 median=3.00 by2=0.1985 over7=0.0074 unfinished=0.0000 first_faster=0.4741 ties=2 stall=0
SIM mid 1v1 taper damage_only no_passive n=272 median=4.00 by2=0.1985 over7=0.0221 unfinished=0.0000 first_faster=0.5111 ties=2 stall=0
SIM mid 1v1 taper damage_only no_riders n=272 median=3.50 by2=0.1985 over7=0.0147 unfinished=0.0000 first_faster=0.4815 ties=2 stall=0
SIM mid 1v1 taper damage_only shell n=272 median=4.00 by2=0.1250 over7=0.0147 unfinished=0.0000 first_faster=0.5111 ties=2 stall=0
SIM mid 1v1 taper damage_only soften n=272 median=3.00 by2=0.1985 over7=0.0074 unfinished=0.0000 first_faster=0.4741 ties=2 stall=0
SIM mid 1v1 taper damage_only guard n=272 median=4.00 by2=0.1985 over7=0.0147 unfinished=0.0000 first_faster=0.4741 ties=2 stall=0
SIM mid 1v1 taper damage_only package n=272 median=4.00 by2=0.1250 over7=0.0147 unfinished=0.0000 first_faster=0.5111 ties=2 stall=0
SIM mid 2v2 live signature current n=272 median=2.00 by2=0.9191 over7=0.0000 unfinished=0.0000 first_faster=0.5333 ties=2 stall=0
SIM mid 2v2 live signature no_passive n=272 median=2.00 by2=0.9044 over7=0.0000 unfinished=0.0000 first_faster=0.5407 ties=2 stall=0
SIM mid 2v2 live signature no_riders n=272 median=2.00 by2=0.9191 over7=0.0000 unfinished=0.0000 first_faster=0.5556 ties=2 stall=0
SIM mid 2v2 live signature shell n=272 median=2.00 by2=0.8824 over7=0.0000 unfinished=0.0000 first_faster=0.5407 ties=2 stall=0
SIM mid 2v2 live signature soften n=272 median=2.00 by2=0.9191 over7=0.0000 unfinished=0.0000 first_faster=0.5333 ties=2 stall=0
SIM mid 2v2 live signature guard n=272 median=2.00 by2=0.8824 over7=0.0000 unfinished=0.0000 first_faster=0.5185 ties=2 stall=0
SIM mid 2v2 live signature package n=272 median=2.00 by2=0.8824 over7=0.0000 unfinished=0.0000 first_faster=0.5407 ties=2 stall=0
SIM mid 2v2 live damage_only current n=272 median=2.00 by2=0.8971 over7=0.0000 unfinished=0.0000 first_faster=0.5185 ties=2 stall=0
SIM mid 2v2 live damage_only no_passive n=272 median=2.00 by2=0.8824 over7=0.0000 unfinished=0.0000 first_faster=0.5333 ties=2 stall=0
SIM mid 2v2 live damage_only no_riders n=272 median=2.00 by2=0.8971 over7=0.0000 unfinished=0.0000 first_faster=0.5556 ties=2 stall=0
SIM mid 2v2 live damage_only shell n=272 median=2.00 by2=0.8529 over7=0.0000 unfinished=0.0000 first_faster=0.5259 ties=2 stall=0
SIM mid 2v2 live damage_only soften n=272 median=2.00 by2=0.8971 over7=0.0000 unfinished=0.0000 first_faster=0.5185 ties=2 stall=0
SIM mid 2v2 live damage_only guard n=272 median=2.00 by2=0.8603 over7=0.0000 unfinished=0.0000 first_faster=0.5111 ties=2 stall=0
SIM mid 2v2 live damage_only package n=272 median=2.00 by2=0.8529 over7=0.0000 unfinished=0.0000 first_faster=0.5259 ties=2 stall=0
SIM mid 2v2 taper signature current n=272 median=2.00 by2=0.7647 over7=0.0000 unfinished=0.0000 first_faster=0.4963 ties=2 stall=0
SIM mid 2v2 taper signature no_passive n=272 median=2.00 by2=0.7721 over7=0.0000 unfinished=0.0000 first_faster=0.5259 ties=2 stall=0
SIM mid 2v2 taper signature no_riders n=272 median=2.00 by2=0.7647 over7=0.0000 unfinished=0.0000 first_faster=0.5407 ties=2 stall=0
SIM mid 2v2 taper signature shell n=272 median=2.00 by2=0.7132 over7=0.0000 unfinished=0.0000 first_faster=0.5185 ties=2 stall=0
SIM mid 2v2 taper signature soften n=272 median=2.00 by2=0.7574 over7=0.0000 unfinished=0.0000 first_faster=0.4963 ties=2 stall=0
SIM mid 2v2 taper signature guard n=272 median=2.00 by2=0.7353 over7=0.0000 unfinished=0.0000 first_faster=0.5111 ties=2 stall=0
SIM mid 2v2 taper signature package n=272 median=2.00 by2=0.7059 over7=0.0000 unfinished=0.0000 first_faster=0.5185 ties=2 stall=0
SIM mid 2v2 taper damage_only current n=272 median=2.00 by2=0.7426 over7=0.0000 unfinished=0.0000 first_faster=0.4889 ties=2 stall=0
SIM mid 2v2 taper damage_only no_passive n=272 median=2.00 by2=0.7426 over7=0.0000 unfinished=0.0000 first_faster=0.5111 ties=2 stall=0
SIM mid 2v2 taper damage_only no_riders n=272 median=2.00 by2=0.7426 over7=0.0000 unfinished=0.0000 first_faster=0.5259 ties=2 stall=0
SIM mid 2v2 taper damage_only shell n=272 median=2.00 by2=0.6912 over7=0.0000 unfinished=0.0000 first_faster=0.5407 ties=2 stall=0
SIM mid 2v2 taper damage_only soften n=272 median=2.00 by2=0.7426 over7=0.0000 unfinished=0.0000 first_faster=0.4889 ties=2 stall=0
SIM mid 2v2 taper damage_only guard n=272 median=2.00 by2=0.7059 over7=0.0000 unfinished=0.0000 first_faster=0.4889 ties=2 stall=0
SIM mid 2v2 taper damage_only package n=272 median=2.00 by2=0.6912 over7=0.0000 unfinished=0.0000 first_faster=0.5407 ties=2 stall=0
SIM late 1v1 live signature current n=272 median=3.00 by2=0.2426 over7=0.0074 unfinished=0.0000 first_faster=0.4296 ties=2 stall=0
SIM late 1v1 live signature no_passive n=272 median=3.00 by2=0.2353 over7=0.0221 unfinished=0.0000 first_faster=0.4815 ties=2 stall=0
SIM late 1v1 live signature no_riders n=272 median=3.00 by2=0.2353 over7=0.0074 unfinished=0.0000 first_faster=0.4370 ties=2 stall=0
SIM late 1v1 live signature shell n=272 median=3.00 by2=0.1765 over7=0.0074 unfinished=0.0000 first_faster=0.4370 ties=2 stall=0
SIM late 1v1 live signature soften n=272 median=3.00 by2=0.2353 over7=0.0074 unfinished=0.0000 first_faster=0.4296 ties=2 stall=0
SIM late 1v1 live signature guard n=272 median=3.00 by2=0.2426 over7=0.0221 unfinished=0.0000 first_faster=0.4370 ties=2 stall=0
SIM late 1v1 live signature package n=272 median=3.00 by2=0.1691 over7=0.0074 unfinished=0.0000 first_faster=0.4370 ties=2 stall=0
SIM late 1v1 live damage_only current n=272 median=3.00 by2=0.1838 over7=0.0000 unfinished=0.0000 first_faster=0.4667 ties=2 stall=0
SIM late 1v1 live damage_only no_passive n=272 median=3.50 by2=0.1838 over7=0.0147 unfinished=0.0000 first_faster=0.4963 ties=2 stall=0
SIM late 1v1 live damage_only no_riders n=272 median=3.00 by2=0.1838 over7=0.0000 unfinished=0.0000 first_faster=0.4741 ties=2 stall=0
SIM late 1v1 live damage_only shell n=272 median=4.00 by2=0.0956 over7=0.0000 unfinished=0.0000 first_faster=0.4889 ties=2 stall=0
SIM late 1v1 live damage_only soften n=272 median=3.00 by2=0.1838 over7=0.0000 unfinished=0.0000 first_faster=0.4667 ties=2 stall=0
SIM late 1v1 live damage_only guard n=272 median=3.00 by2=0.1838 over7=0.0147 unfinished=0.0000 first_faster=0.4741 ties=2 stall=0
SIM late 1v1 live damage_only package n=272 median=4.00 by2=0.0956 over7=0.0000 unfinished=0.0000 first_faster=0.4889 ties=2 stall=0
SIM late 1v1 taper signature current n=272 median=4.00 by2=0.0588 over7=0.0221 unfinished=0.0000 first_faster=0.4370 ties=2 stall=0
SIM late 1v1 taper signature no_passive n=272 median=4.00 by2=0.0588 over7=0.0735 unfinished=0.0000 first_faster=0.4741 ties=2 stall=0
SIM late 1v1 taper signature no_riders n=272 median=4.00 by2=0.0588 over7=0.0368 unfinished=0.0000 first_faster=0.4296 ties=2 stall=0
SIM late 1v1 taper signature shell n=272 median=4.00 by2=0.0588 over7=0.0662 unfinished=0.0000 first_faster=0.4148 ties=2 stall=0
SIM late 1v1 taper signature soften n=272 median=4.00 by2=0.0588 over7=0.0221 unfinished=0.0000 first_faster=0.4370 ties=2 stall=0
SIM late 1v1 taper signature guard n=272 median=4.00 by2=0.0588 over7=0.0441 unfinished=0.0000 first_faster=0.4370 ties=2 stall=0
SIM late 1v1 taper signature package n=272 median=4.00 by2=0.0588 over7=0.0662 unfinished=0.0000 first_faster=0.4148 ties=2 stall=0
SIM late 1v1 taper damage_only current n=272 median=4.00 by2=0.0147 over7=0.0221 unfinished=0.0000 first_faster=0.4741 ties=2 stall=0
SIM late 1v1 taper damage_only no_passive n=272 median=4.00 by2=0.0147 over7=0.0809 unfinished=0.0000 first_faster=0.5037 ties=2 stall=1
SIM late 1v1 taper damage_only no_riders n=272 median=4.00 by2=0.0147 over7=0.0368 unfinished=0.0000 first_faster=0.4667 ties=2 stall=0
SIM late 1v1 taper damage_only shell n=272 median=5.00 by2=0.0147 over7=0.0515 unfinished=0.0000 first_faster=0.4667 ties=2 stall=0
SIM late 1v1 taper damage_only soften n=272 median=4.00 by2=0.0147 over7=0.0221 unfinished=0.0000 first_faster=0.4741 ties=2 stall=0
SIM late 1v1 taper damage_only guard n=272 median=4.00 by2=0.0147 over7=0.0515 unfinished=0.0000 first_faster=0.4741 ties=2 stall=0
SIM late 1v1 taper damage_only package n=272 median=5.00 by2=0.0147 over7=0.0515 unfinished=0.0000 first_faster=0.4667 ties=2 stall=0
SIM late 2v2 live signature current n=272 median=2.00 by2=0.7721 over7=0.0000 unfinished=0.0000 first_faster=0.4889 ties=2 stall=0
SIM late 2v2 live signature no_passive n=272 median=2.00 by2=0.7721 over7=0.0000 unfinished=0.0000 first_faster=0.5185 ties=2 stall=0
SIM late 2v2 live signature no_riders n=272 median=2.00 by2=0.7721 over7=0.0000 unfinished=0.0000 first_faster=0.5407 ties=2 stall=0
SIM late 2v2 live signature shell n=272 median=2.00 by2=0.7426 over7=0.0000 unfinished=0.0000 first_faster=0.5111 ties=2 stall=0
SIM late 2v2 live signature soften n=272 median=2.00 by2=0.7647 over7=0.0000 unfinished=0.0000 first_faster=0.4963 ties=2 stall=0
SIM late 2v2 live signature guard n=272 median=2.00 by2=0.7426 over7=0.0000 unfinished=0.0000 first_faster=0.5111 ties=2 stall=0
SIM late 2v2 live signature package n=272 median=2.00 by2=0.7353 over7=0.0000 unfinished=0.0000 first_faster=0.5185 ties=2 stall=0
SIM late 2v2 live damage_only current n=272 median=2.00 by2=0.7353 over7=0.0000 unfinished=0.0000 first_faster=0.4963 ties=2 stall=0
SIM late 2v2 live damage_only no_passive n=272 median=2.00 by2=0.7353 over7=0.0000 unfinished=0.0000 first_faster=0.5111 ties=2 stall=0
SIM late 2v2 live damage_only no_riders n=272 median=2.00 by2=0.7353 over7=0.0000 unfinished=0.0000 first_faster=0.5259 ties=2 stall=0
SIM late 2v2 live damage_only shell n=272 median=2.00 by2=0.7206 over7=0.0000 unfinished=0.0000 first_faster=0.5259 ties=2 stall=0
SIM late 2v2 live damage_only soften n=272 median=2.00 by2=0.7353 over7=0.0000 unfinished=0.0000 first_faster=0.4963 ties=2 stall=0
SIM late 2v2 live damage_only guard n=272 median=2.00 by2=0.6985 over7=0.0000 unfinished=0.0000 first_faster=0.4963 ties=2 stall=0
SIM late 2v2 live damage_only package n=272 median=2.00 by2=0.7206 over7=0.0000 unfinished=0.0000 first_faster=0.5259 ties=2 stall=0
SIM late 2v2 taper signature current n=272 median=2.00 by2=0.5882 over7=0.0000 unfinished=0.0000 first_faster=0.5037 ties=2 stall=0
SIM late 2v2 taper signature no_passive n=272 median=2.00 by2=0.5515 over7=0.0000 unfinished=0.0000 first_faster=0.5111 ties=2 stall=0
SIM late 2v2 taper signature no_riders n=272 median=2.00 by2=0.5882 over7=0.0000 unfinished=0.0000 first_faster=0.5259 ties=2 stall=0
SIM late 2v2 taper signature shell n=272 median=3.00 by2=0.4853 over7=0.0000 unfinished=0.0000 first_faster=0.5185 ties=2 stall=0
SIM late 2v2 taper signature soften n=272 median=2.00 by2=0.5809 over7=0.0000 unfinished=0.0000 first_faster=0.4963 ties=2 stall=0
SIM late 2v2 taper signature guard n=272 median=2.00 by2=0.5588 over7=0.0000 unfinished=0.0000 first_faster=0.5111 ties=2 stall=0
SIM late 2v2 taper signature package n=272 median=3.00 by2=0.4779 over7=0.0000 unfinished=0.0000 first_faster=0.5111 ties=2 stall=0
SIM late 2v2 taper damage_only current n=272 median=2.00 by2=0.5441 over7=0.0000 unfinished=0.0000 first_faster=0.4963 ties=2 stall=0
SIM late 2v2 taper damage_only no_passive n=272 median=2.00 by2=0.5074 over7=0.0000 unfinished=0.0000 first_faster=0.5111 ties=2 stall=0
SIM late 2v2 taper damage_only no_riders n=272 median=2.00 by2=0.5441 over7=0.0000 unfinished=0.0000 first_faster=0.5333 ties=2 stall=0
SIM late 2v2 taper damage_only shell n=272 median=3.00 by2=0.4338 over7=0.0000 unfinished=0.0000 first_faster=0.5037 ties=2 stall=0
SIM late 2v2 taper damage_only soften n=272 median=2.00 by2=0.5441 over7=0.0000 unfinished=0.0000 first_faster=0.4963 ties=2 stall=0
SIM late 2v2 taper damage_only guard n=272 median=2.00 by2=0.5147 over7=0.0000 unfinished=0.0000 first_faster=0.5037 ties=2 stall=0
SIM late 2v2 taper damage_only package n=272 median=3.00 by2=0.4338 over7=0.0000 unfinished=0.0000 first_faster=0.5037 ties=2 stall=0
STRIP mid 1v1 immutable_ledger median=3.00 by2=0.4044 d_median=0.00 d_by2=-0.0294
STRIP mid 1v1 patience_passive median=3.00 by2=0.4338 d_median=0.00 d_by2=0.0000
STRIP mid 1v1 status_resistance median=3.00 by2=0.4338 d_median=0.00 d_by2=0.0000
STRIP mid 1v1 kindling median=3.00 by2=0.4265 d_median=0.00 d_by2=-0.0074
STRIP mid 1v1 streamlined_flow median=3.00 by2=0.4265 d_median=0.00 d_by2=-0.0074
STRIP mid 1v1 parallel_passive median=3.00 by2=0.4338 d_median=0.00 d_by2=0.0000
STRIP mid 1v1 uplink median=3.00 by2=0.4338 d_median=0.00 d_by2=0.0000
STRIP late 1v1 immutable_ledger median=3.00 by2=0.2426 d_median=0.00 d_by2=0.0000
STRIP late 1v1 patience_passive median=3.00 by2=0.2426 d_median=0.00 d_by2=0.0000
STRIP late 1v1 status_resistance median=3.00 by2=0.2426 d_median=0.00 d_by2=0.0000
STRIP late 1v1 kindling median=3.00 by2=0.2426 d_median=0.00 d_by2=0.0000
STRIP late 1v1 streamlined_flow median=3.00 by2=0.2353 d_median=0.00 d_by2=-0.0074
STRIP late 1v1 parallel_passive median=3.00 by2=0.2426 d_median=0.00 d_by2=0.0000
STRIP late 1v1 uplink median=3.00 by2=0.2426 d_median=0.00 d_by2=0.0000
STRIP mid 2v2 immutable_ledger median=2.00 by2=0.9118 d_median=0.00 d_by2=-0.0074
STRIP mid 2v2 patience_passive median=2.00 by2=0.9191 d_median=0.00 d_by2=0.0000
STRIP mid 2v2 status_resistance median=2.00 by2=0.9191 d_median=0.00 d_by2=0.0000
STRIP mid 2v2 kindling median=2.00 by2=0.9118 d_median=0.00 d_by2=-0.0074
STRIP mid 2v2 streamlined_flow median=2.00 by2=0.9118 d_median=0.00 d_by2=-0.0074
STRIP mid 2v2 parallel_passive median=2.00 by2=0.9191 d_median=0.00 d_by2=0.0000
STRIP mid 2v2 uplink median=2.00 by2=0.9191 d_median=0.00 d_by2=0.0000
STRIP late 2v2 immutable_ledger median=2.00 by2=0.7794 d_median=0.00 d_by2=0.0074
STRIP late 2v2 patience_passive median=2.00 by2=0.7721 d_median=0.00 d_by2=0.0000
STRIP late 2v2 status_resistance median=2.00 by2=0.7721 d_median=0.00 d_by2=0.0000
STRIP late 2v2 kindling median=2.00 by2=0.7647 d_median=0.00 d_by2=-0.0074
STRIP late 2v2 streamlined_flow median=2.00 by2=0.7721 d_median=0.00 d_by2=0.0000
STRIP late 2v2 parallel_passive median=2.00 by2=0.7721 d_median=0.00 d_by2=0.0000
STRIP late 2v2 uplink median=2.00 by2=0.7721 d_median=0.00 d_by2=0.0000
SHELL_FOCUS_HEADER band format hp passive owner_down median_ko
SHELL_FOCUS mid 1v1 live current owner_down=2.00 median_ko=3.00 n=80
SHELL_FOCUS mid 1v1 live shell owner_down=3.00 median_ko=3.00 n=80
SHELL_FOCUS mid 1v1 live package owner_down=3.00 median_ko=3.00 n=80
SHELL_FOCUS mid 1v1 taper current owner_down=3.00 median_ko=3.00 n=80
SHELL_FOCUS mid 1v1 taper shell owner_down=3.00 median_ko=4.00 n=80
SHELL_FOCUS mid 1v1 taper package owner_down=3.00 median_ko=4.00 n=80
SHELL_FOCUS late 1v1 live current owner_down=3.00 median_ko=3.00 n=80
SHELL_FOCUS late 1v1 live shell owner_down=3.00 median_ko=3.50 n=80
SHELL_FOCUS late 1v1 live package owner_down=3.00 median_ko=3.50 n=80
SHELL_FOCUS late 1v1 taper current owner_down=4.00 median_ko=4.00 n=80
SHELL_FOCUS late 1v1 taper shell owner_down=4.00 median_ko=4.00 n=80
SHELL_FOCUS late 1v1 taper package owner_down=4.00 median_ko=4.00 n=80
SHELL_FOCUS mid 2v2 live current owner_down=2.00 median_ko=2.00 n=80
SHELL_FOCUS mid 2v2 live shell owner_down=2.00 median_ko=2.00 n=80
SHELL_FOCUS mid 2v2 live package owner_down=2.00 median_ko=2.00 n=80
SHELL_FOCUS mid 2v2 taper current owner_down=2.00 median_ko=2.00 n=80
SHELL_FOCUS mid 2v2 taper shell owner_down=2.00 median_ko=2.00 n=80
SHELL_FOCUS mid 2v2 taper package owner_down=2.00 median_ko=2.00 n=80
FORMULA power=46 atk=60 def=54 roll=0.925 chem=1 mit=0 damage=48
PLAYABLE n=17 hp_min=102 hp_max=168
```
