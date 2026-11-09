# Drain guard and zero-AP counterplay under master V3

Analysis only. Every proposal below is a **PROPOSAL**. No gameplay file was edited. No branch, commit, or pull request was opened.

Source of truth: the 2026-11-03 10:14 AM CT snapshot (`snapshot_0c73.zip`), extracted with Windows paths normalized. The repo checkout was not used. `Docs/GameTheory` was not opened.

Reproduce every number in this note with:

```text
CB_SNAP=/tmp/chainbound_snapshot python3 drain_guard_zero_ap_check.py
```

That script parses the snapshot and runs the fight clock in `drain_guard_zero_ap_sim.py`. The run that backs this note finished in 8.6 seconds and wrote `drain_guard_zero_ap_results.json` beside the script. Tags in parentheses (`AUDIT`, `NCLK`, `CELL`, `CASTS`, `SLICE`, `MATCH`, `BAND`, `TRACELOG`) are lines from that run.

## Summary

The snapshot already has the drain reworks Cronus decided: Memory Leak recharges, Transaction Tax drains 1 and does not steal, Automated Pressure drains the first Chainling who targets the holder, Fee Collector drains at turn start, and Rest cleanses without granting AP. The counterplay kit is still only in the decision doc. There is no Double-Spend Guard, no Lossless Spark, no Trickle Charge, no Backtrace, no spark row, and no `startedTurnAtZeroAp` flag. Crystal Focus still heals at any AP. A 0-cost move under Taxed still costs 1.

On a clock that keeps HP package N in full, the pool drain species (Keyper, Deghoul, Cinislug) win 19.0% of 1v1 mid cross-matches. They do not own the format. What they do own is the occasional 0-AP start (1.23% of living turn-entries on the 1v1 mid baseline) and the pass that follows. Double-Spend Guard, the decided allowance of 1 hostile AP per turn, takes that 0-AP rate to 0.00% and shortens mean fight length by 0.007 turns. The full decided stack (guard + Candy sparks + the three zero-AP moves + Keepalive) shortens 1v1 mid by 0.022 turns and raises the by-turn-2 KO share from 0.2279 to 0.2500. Both stay under the reproduced package-N ceiling of 0.3309. A guard that blocks every drain and cuts regen to +1 lengthens 1v1 mid by 2.426 turns and leaves 40% of entries unable to attack. That one fails the spirit of the game even though it satisfies the "do not shorten" test.

The name Drain Firewall is already settled. The master calls the passive Double-Spend Guard and marks that name final. The snapshot has not created the move. This note does not offer a replacement name.

## Current-state audit

### What the engine does with a drain

`CombatApService.Drain` sets AP to `max(0, current - amount)` (`AUDIT drain_floors_at_0=True`). There is no negative AP and no per-turn cap in that function. `GetEffectiveApCost` adds Taxed before it floors. A move whose base cost is 0 becomes 1 when Taxed, and a 1 AP move becomes 2 (`AUDIT zero_cost_taxed_today=1`, `one_cost_taxed_today=2`). Regen is +2, the cap is 10, and STAB is off (`AUDIT ap_per_turn=2`, `ap_cap=10`, `stab_off=0`). A loadout holds 4 move slots before rebirth and at most 2 passives (`AUDIT base_move_slots=4`, `max_passive=2`).

Chemistry is the attacker's signature reaction on any advantage damaging hit, once per action. Bot's signature output is Drained. Gas's is Taxed (`AUDIT bot_signature_drained=True`, `gas_signature_taxed=True`). The Meme arm is absent from `SignatureChemistryRules`, so Meme produces no reaction. Typeless moves use the attacker's primary type (`DamageCalculator.ResolveAttackType`).

Turn start in the resolver is regen, then armed windows (Memory Leak), then turn-start passives, then `ApplyFeeCollectorDrains`. `OnTargeted` runs after the actor has paid and before accuracy and damage, once per targeted holder (`AUDIT ontargeted_before_damage=True`). Recharge keeps ticking on the bench (`AUDIT recharge_ticks_on_bench=True`).

### Drain moves as they sit in the snapshot

| Move | Snapshot fact | Where it lives |
|---|---|---|
| Memory Leak | AP 2, Encrypted, Legendary. `RechargeTurns` 2. Window `OwnerTurnStart` with AP delta -2, armed on the target, so it lands at that Chainling's next turn start. Self Speed +2 for 1 turn. Not a steal. | Keyper's signature (`AUDIT memory_leak_*`) |
| Transaction Tax | `DrainAP:1`. Text is "Target loses 1 AP." AP 1, Gas, Epic. Not a steal. | Deghoul's signature |
| Automated Pressure | Passive, Bot, Rare. Trigger `OnTargeted`. `DrainAP:1` with `TargetedThisTurnAtMost: 1`. The first foe action that targets the holder, including a spread and a priority action, pays the drain. The payer's own move is not fizzled. | In no learn pool |
| Fee Collector | Passive, Gas, Rare. CSV utility is empty. The effect is `ApplyFeeCollectorDrains`: after regen, the opposing active with the most AP loses 1 if that AP is higher than the holder's. Speed breaks ties. | In no learn pool |
| Packet Skim | Bot, Common, AP 1, `DrainAP:1`. | In no learn pool |
| Ember Wall | Burned, Legendary, AP 2, recharge 2, priority. Melee hit takes 50% and the attacker loses 1. | Cinislug's signature |
| MEV Extract | Bot, Rare, AP 2. Applies `MEVExtracted`, which drains 1 at end of turn for its duration. Not a regen cut. | In no learn pool |

Fee Collector, Automated Pressure, and Packet Skim are Candy tools. A species that never buys them never sees them. The three pool drains are Keyper, Deghoul, and Cinislug.

### D-08 as implemented

| Decided piece | Snapshot |
|---|---|
| Lossless Spark, Trickle Charge, Backtrace | No rows (`AUDIT move_present_*=False`) |
| Power Save and Backpressure | Absent, which matches the drop |
| Rest's +1 AP | The Pass case clears `nextMoveApSurcharge` and calls `CleanseMostRecentDebuffForRest`. It does not grant AP (`AUDIT rest_grants_ap_in_pass=False`) |
| 0-cost moves ignore Taxed | Not implemented. Cost becomes 1 |
| Drains floor at 0, and a 0-cost move still fires | The floor is implemented. The 0-cost exemption is not, so Taxed can still price a free move out of an empty bar |
| Crystal Focus requires a 0 AP start | Text says "At 0 AP heal 10% of Core HP and gain Speed +1." `SelectionPolicy` and `ActiveConditionType` are blank. Heal is 10, Speed +1, AP 0, Frozen, Common. It is in no pool (`AUDIT crystal_focus_*`) |
| `SelfStartedTurnAtZeroAp` | Not in `MoveEnums`. The only active condition is `SelfHPBelowPercent` |
| `startedTurnAtZeroAp` | Not in the resolver, the AP service, or the eligibility service |

The four live 0-AP actives are AP Boost, Fuel Surge, Crystal Focus, and AP Reserve. All four are selectable at any AP, and Taxed raises each of them to 1.

### D-10 as implemented

Three damaging 1 AP moves exist (`AUDIT damaging_1ap`):

| Move | Type | Rarity | Power | Notes |
|---|---|---|---|---|
| Quick Jab `baseline_jab` | None | Common | 16 | Priority. Rattlestake, Crackett |
| Rapid Strike `rapid_strike` | Forked | Rare | 24 | Priority. In no pool |
| Lean Hit `lean_hit` | Compressed | Rare | 25 | Humpacked |

Of the 17 species the clock fights, 14 pools have no damaging 1 AP move: Validape, Gilarime, Kitsauto, Kreechank, Cinislug, Keyper, Deghoul, Forkrook, Blockwyrm, Hopoch, Minefolk, Marrowhead, Kodiax, Balloom. Cofi's pool also has none. Cofi and Ghost are outside the clock.

### Empty payloads

Sixteen CSV rows have no power, utility, status, stage, or heal (`AUDIT csv_empty_payload`). Every one of those ids is referenced from combat C# (Fee Collector, Kindling, Immutable Ledger, Uplink, and the support moves). None is an unused damaging stub sitting in a learn pool. A spark cannot be "built out" of an empty pool move. A pool placement has to replace a move that already does something.

### HP package N, which the clock keeps

Species assets already store the tapered `baseMaxHP` and keep the pre-taper value in `rawBaseMaxHP`. Keyper is raw 102 / base 120. The playable raw range is 102 to 168 (`AUDIT playable=17 raw_hp_lo=102 raw_hp_hi=168`). The clock feeds the raw value into option N: half taper (18% down to 14%), Cycle auto HP at 5% of the pre-taper base, HP picks at 3%, Core HP for the heals the clock does apply, DUR retier available and unused on the C0 / C2 / late builds. That is the same body as the published M6 grid.

The reproduced package-N clock, with no scripted drains, matches the published by-turn-2 shares (`NCLK`):

| Format | Band | n | Reproduced by-turn-2 | Published | Mean turns |
|---|---|---|---|---|---|
| 1v1 | early | 272 | 0.3824 | 0.382 | 2.912 |
| 1v1 | mid | 272 | 0.3309 | 0.331 | 3.147 |
| 1v1 | late | 272 | 0.1912 | 0.191 | 3.647 |
| 2v2 | early | 272 | 0.8824 | 0.882 | 1.794 |
| 2v2 | mid | 272 | 0.8529 | 0.853 | 1.860 |
| 2v2 | late | 272 | 0.7426 | 0.743 | 2.118 |

Deltas versus the published shares are at most 0.0004, which is one fight in 272.

### Name of the guard

`COMBAT_ISSUES_MASTER_V3.md` names the D-07 passive Double-Spend Guard (`double_spend_guard`) and records that name as final. Nonce Lock and Rate Limiter were considered and set aside. The snapshot has no move, no asset, and no engine symbol for it (`AUDIT doc_says_name_final=True`, `code_has_double_spend=False`). **PROPOSAL:** keep the name. This note does not rename it.

## PROPOSAL — D-07 drain guards

There is still no global cap. Each guard is a holder-only effect. Hostile drains are foe `Drain` calls: Memory Leak's landing, Transaction Tax, Packet Skim, Fee Collector, Automated Pressure, Ember Wall's retaliation, MEV Extract's end step, and Backtrace. They do not include the holder's own costs, a self-bank, Drained's regen cut, or Taxed.

Clock expected damage, used only to price the sparks below, is `floor(power * atk/def * 0.925 + 1) * 0.95 * hits` on melee 60/54 or ranged 56/50, with no crit and no chemistry (`AUDIT clock_expected`).

| Id | Name | Kind | Type | Rarity | AP | Rule |
|---|---|---|---|---|---|---|
| `double_spend_guard` | Double-Spend Guard | Passive | None | Rare | 0 | Allowance 1. The first hostile AP lost this turn lands. A single 2 AP drain is cut to 1. Further hostile drains this turn are blocked. A blocked steal would grant 0, because nothing was taken. Regen cuts and Taxed still apply. Any species. Decided shape. |
| `ledger_floor` | Ledger Floor | Passive | None | Uncommon | 0 | Allowance 2. Memory Leak's -2 lands whole if it is the first drain. A second source that turn is blocked. Weaker than the decided guard, and cheaper. |
| `cold_wallet` | Cold Wallet | Passive | None | Epic | 0 | Allowance 0, and regen is +1 while it is equipped. Drained can cut that +1 to 0. The matching cost is the missing regen point. |
| `script_cap` | Script Cap | Passive | Bot | Rare | 0 | The same allowance-1 rule, equippable only by Bot (and Meme, and a Bot-entangled Chainling). |
| `escrow_seal` | Escrow Seal | Status utility | Bot | Uncommon | 1 | For the rest of this turn and the next turn, hostile drains on the user are capped at 1. Cannot be used at 0 AP. It is the preventive form, for the turn before Leak lands. |
| `keepalive` | Keepalive | Status utility | Node | Uncommon | 1 | The user's or one ally's next regen ignores a regen cut. It does not block drains and does not grant AP. Decided complement. |

Card text, all **PROPOSAL** except the decided sentences Cronus already wrote:

- Double-Spend Guard: "Passive - after you lose 1 AP to drains in a turn, further drains that turn are blocked. Does not stop regen cuts or AP-cost increases."
- Ledger Floor: "Passive - the first 2 AP you lose to drains in a turn land. Further drains that turn are blocked."
- Cold Wallet: "Passive - hostile drains are blocked. Your AP regen is 1."
- Script Cap: "Passive - after you lose 1 AP to drains in a turn, further drains that turn are blocked."
- Escrow Seal: "For the rest of this turn and next turn, you lose at most 1 AP to drains."
- Keepalive: "Choose yourself or an ally. Its AP regen next turn can't be reduced."

If a species already has 2 passives, the clock drops a non-signature passive to make room (Hopoch drops Status Resistance). A signature passive is kept.

### How each guard meets the live drains

Worked 1v1 mid trace, Keyper versus Humpacked. Humpacked has Streamlined Flow, so Zipped Strikes costs 1 while healthy. Both end turn 1 at low AP. Turn 2 start (`TRACELOG`):

- Baseline: Humpacked regen +2 onto 1 leftover AP, then Leak's -2, enters the turn at 1 AP.
- Double-Spend Guard: the same regen, Leak cut to -1, enters at 2 AP. By turn 4 the guarded bar is at 5 and the unguarded bar is at 3. The fight still ends on turn 5, because Humpacked was never on 0 and the KO was damage, not a lock.

That is the guard doing the one job Leak creates. Transaction Tax is a 1 AP drain, so it spends the allowance and a later Fee Collector or Automated Pressure on that same turn is the part that gets blocked. Automated Pressure still fires on the first targeting action of the turn, including a priority move and each holder a spread actually targets. The payer has already paid, so the pressure drain does not fizzle that action. Two pressure holders hit by one spread each take their own 1, and a guard on the attacker caps the pair at 1 total.

Ledger Floor lets Leak's full -2 through. It only starts to matter when a second drain arrives the same turn, which on this roster is a 2v2 stack (Fee plus Leak, or two Leaks). Cold Wallet stops the trace's drain and also cuts Keyper's own regen to +1, which is why its grid looks like a stall.

## PROPOSAL — D-08 zero-AP counterplay

The decided three moves stay, with the numbers Cronus already set for Lossless Spark. The others are the numbers already drafted in WP8 track 2, kept because this clock does not show a reason to retune them.

| Id | Name | Type | Rarity | AP | Effect | Who can equip |
|---|---|---|---|---|---|---|
| `lossless_spark` | Lossless Spark | Compressed | Legendary | 0 | Melee contact, power 32, accuracy 95. Only if the turn started at 0 AP. | Humpacked, Compressed-entangled, Meme |
| `trickle_charge` | Trickle Charge | Bot | Uncommon | 0 | Same gate. Next regen is +3 before a regen cut, +2 if Drained cut the base +2 first. The extra point can be drained. One pending bonus. | Kitsauto, Bot-entangled, Meme |
| `backtrace` | Backtrace | Encrypted | Rare | 0 | Same gate. One foe loses 1 AP. Double-Spend Guard applies. It can fizzle a slower foe's queued move. | Keyper, Encrypted-entangled, Meme |
| `crystal_focus` | Crystal Focus | Frozen | Common | 0 | Existing effect, plus the same gate. Heal 10% of Core HP and Speed +1. | Gilarime, Frozen-entangled, Meme |

Shared rules, **PROPOSAL** matching the decision:

- The flag is stamped after regen, Leak, turn-start passives, and Fee Collector, and before selection. A mid-turn Tax does not set it. A Chainling that switches in mid-turn does not have it. Gaining AP later in the turn does not clear it.
- Every move whose base AP cost is 0 costs 0 under Taxed, does not consume Taxed, and can be selected at 0 AP. The gated four still require the flag. AP Boost, Fuel Surge, and AP Reserve pick up the cost rule and stay ungated.
- Drains still floor at 0. The flag is true whenever AP is 0 at the stamp, including a Leak that wanted to take more than the bar held.
- Using one of these moves is the action for the turn. Rest's cleanse does not also happen.
- Lossless Spark and Trickle Charge stay report-only for the M6 gate, as Cronus already decided. This clock reports them with the rest.

Two additions, both **PROPOSAL**, both still niche:

| Id | Name | Type | Rarity | AP | Effect |
|---|---|---|---|---|---|
| `fume_refund` | Fume Refund | Gas | Common | 0 | Gate. Clear Taxed. No damage, no AP. Gas is the type that applies Taxed, so the refund reads as the type. |
| `reboot_ping` | Reboot Ping | Bot | Rare | 0 | Gate. Ranged, power 14, accuracy 95, priority. A starved Bot acts in the priority block, before a slower foe's normal drain. Clock expected damage 14.25 on the reference board, under Quick Jab's 16.15. |

Power Save and Backpressure stay dropped. A typeless free hit for every species was considered and left out: Lossless Spark is already the damage button, and a common typeless copy would stop being niche.

Clock expected damage for Lossless Spark on the reference melee board is 31.35 per cast before chemistry (`AUDIT clock_expected spark32_melee`). On a turn that would otherwise pass, that is a real hit. On this grid it did not come up: 1v1 mid zero-AP starts are 1.23% of entries, and the Keyper-Humpacked trace never reaches 0 because of Streamlined Flow. `CASTS zero` records Trickle Charge twice and no Lossless Spark. `CASTS zero_plus` records Reboot Ping twice. The moves are as niche as the design asked.

Crystal Focus's gate is a nerf of a move that is not in a pool. The clock does not equip it on the baseline, so the nerf does not move the grid. It still wants the gate, because the card already claims the rule.

## PROPOSAL — D-10 sparks

Typed moves are the ones that should carry the 1 AP strike. A typed common is priced at power 17 (clock expected 17.10 melee or ranged). A typeless common stays on Quick Jab's line, power 16 (16.15) or Twin Tap's 8+8 (17.10, the extra point coming from the per-hit +1). An uncommon typed spark stays at power 19 (19.00) in the uncapped package and drops to 16 in the costed package. Core Drill is 10% of the target's full max HP, then melee mitigation, then one half-up round, accuracy 95, ignoring Attack, Defense, the roll, crits, and chemistry. On a 136 HP board with no wall that is 13.3 expected. The 8% costed version is 10.45. A 318 HP bar takes 32 before accuracy (`AUDIT core_drill_*`).

Candy roster, equip by primary type, entangled type, or Meme. Typeless on anyone. No pool edits. This matches the Candy-only decision already in the master.

| Id | Name | Type | Rarity | AP | Contact | Power |
|---|---|---|---|---|---|---|
| `packed_shot` | Packed Shot | Compressed | Uncommon | 1 | Ranged | 19 (16 if costed) |
| `ember_flick` | Ember Flick | Burned | Common | 1 | Ranged | 17 (16 if costed) |
| `splinter_shot` | Splinter Shot | Shard | Uncommon | 1 | Ranged | 19 (16 if costed) |
| `stake_tap` | Stake Tap | Staked | Common | 1 | Melee | 17 (16 if costed) |
| `quick_shot` | Quick Shot | None | Common | 1 | Ranged | 16 |
| `twin_tap` | Twin Tap | None | Common | 1 | Melee, 2 hits | 8 and 8 |
| `core_drill` | Core Drill | Mined | Epic | 1 | Melee | 10% max HP (8% if costed) |

Card text stays the short WP8 lines ("A quick flick of embers.", "Strikes twice.", "Deals 10% of the target's max HP, reduced by Walls and damage reduction. Ignores Attack and Defense.").

Core Drill does not join a pool on Kodiax. Kodiax's signature, Ore Strike, is Rare. An Epic move would sit above that signature and break the strict-highest rule. Minefolk's signature is Legendary and Minefolk's body is Rare, so an Epic move is exactly the one step-up slot. Replacing Baseline Shot with Core Drill is band-legal (`BAND_DRILL minefolk ok=True`). The clock cast it twice in the whole 1v1 mid grid (`CASTS pool_drill cast_core_drill=2`) and the mean did not move. **PROPOSAL:** leave Core Drill Candy-only.

### Pool placements, if Candy-only is reopened

These are **PROPOSAL** and they conflict with the standing Candy-only decision. They are here because a pool spread was in scope, and only where the learn-pool rule still holds: wild bodies keep a signature that is strictly the highest rarity, three moves at the body tier or lower, and one move at the body tier or one step higher. Starters Validape and Kitsauto are untouched. Ghost and Cofi are untouched. Each swap replaces one filled move. There was no empty damaging stub to build out.

| Species | Body | Remove | Add | Why the band holds |
|---|---|---|---|---|
| Cinislug | Common | `baseline_shot` (None, Common, power 26) | Ember Flick (Burned, Common, 17) | `BAND cinislug ok=True` |
| Deghoul | Common | `baseline_striker` (None, Common, 30) | Toll Flick, a new Gas common ranged 17 | ok |
| Balloom | Common | `baseline_slam` (None, Common, 30) | the same Toll Flick | ok |
| Kreechank | Common | `baseline_striker` | Glitch Tap, a new Glitched common melee 17 | ok |
| Rattlestake | Common | `baseline_thrust` (None, Common, 26) | Stake Tap | ok. Quick Jab stays, so the pool keeps a 1 AP move |
| Marrowhead | Uncommon | `baseline_snipe` (None, Common, 30) | Splinter Shot (Uncommon) | ok. Uncommon is still within the body tier |
| Kodiax | Uncommon | `baseline_slam` | Ore Tap, a new Mined common melee 17 | ok |
| Hopoch | Rare | `baseline_striker` | Stake Tap | ok |
| Minefolk | Rare | `baseline_shot` | Ore Tap | ok |

Toll Flick, Glitch Tap, and Ore Tap are the three new typed commons the Candy list did not already name. Toll Flick and Glitch Tap are typed, so an advantage hit still applies Gas's Taxed or Glitched's Exposed. That rider is the engine, not an extra line on the card. Forkrook cannot take Rapid Strike without a second move above Uncommon, unless Chain Arc (the existing Rare step-up) is the move removed. That pull is not proposed. Humpacked already has Lean Hit. Crackett already has Quick Jab.

The costed Candy package keeps typeless sparks off any species that already has a damaging 1 AP move, and prints the typed sparks at power 16 with Core Drill at 8%.

## Sim method

`drain_guard_zero_ap_sim.py` imports the snapshot's package-N body (`hp_no_caps_sim`) and its expected-damage hit (`passives_statuses_v4_sim`). Every arm uses that body. Builds are C0 early, C2 mid, and the late split (5 Cycle, IV 5, 2 HP picks, 2 on the higher attack, 1 on the matching defense). No DUR on those builds.

Each fight is one action per living active. Selection uses the AP after turn start. Resolution is a priority block, then speed, then team, then slot. Inside a hit the clock uses roll 0.925, no crit, accuracy as a fraction, chemistry on advantage, and the snapshot's signature chart. A fight ends on the first KO, same rule as the published N grid, cap 12. There is no RNG, so each of the 272 ordered pairs is fought once.

Turn start follows the decided order: reset the drain allowance, regen (+2, or +1 with Cold Wallet, minus 1 if Drained or MEV Extracted, plus Trickle's pending point), land Memory Leak, Fee Collector, then stamp the 0-AP flag. Recharge uses the authored value: Leak's 2 means the cast turn ticks it to 1, the next turn is locked, and the turn after that it is usable. Leak's Speed +2 is a one-turn stage that expires with the status. Ember Wall is priority, blocks one melee hit at 50%, and retaliates 1 AP.

The AI uses Leak on turn 1 and again when a foe has 3 or more AP, unless a hit would KO. It uses Transaction Tax or Packet Skim when a foe has 2 or more AP and the hit would not KO. It uses Ember Wall on turn 1 or 2 if no wall is up. Otherwise it takes the highest expected-damage affordable move. At 0 AP it may take a gated damaging move when that hit beats an affordable normal hit. A queued move whose cost is no longer payable after a faster drain fizzles and is counted.

The baseline equips learn-pool tools only. Denial adds the Candy drains that already exist: Fee Collector on Deghoul and Balloom, Automated Pressure and Packet Skim on Kitsauto. Packages then add the proposals on top, respecting the 2-passive cap and type equip.

What this clock is not: it is not the Unity resolver. It does not roll hit or crit, it does not bench anyone, it offers the whole pool rather than 4 slots, and speed ties break by team then slot instead of a coin flip. First-KO expected-damage fights are short (1v1 mid median is 3), so a long AP lock rarely gets to decide the KO. Cold Wallet is the check that a real stall still shows up.

Neutral, for this note, means the paired mean turn delta versus the drain-aware baseline is greater than or equal to -0.10 turns. The decided M6 gate is separate: mid and late by-turn-2 must stay at or under the reproduced N ceiling.

## Sim results

### Fight length versus the drain-aware baseline

Paired over the same 272 pairs. `dMean` is package minus baseline. Negative means shorter. `m6` compares by-turn-2 with the reproduced N ceiling, not with the baseline.

1v1 mid, the main cell:

| Package | Mean | dMean | By-turn-2 | dBy2 | N ceiling 0.3309 | 0-AP rate | Starve rate | Passes | AP drained | AP blocked |
|---|---|---|---|---|---|---|---|---|---|---|
| baseline | 3.596 | 0 | 0.2279 | 0 | pass | 0.0123 | 0.0225 | 42 | 202 | 0 |
| dsg | 3.588 | -0.007 | 0.2426 | +0.0147 | pass | 0.0000 | 0.0215 | 40 | 176 | 42 |
| ledger2 | 3.596 | 0.000 | 0.2279 | 0 | pass | 0.0123 | 0.0225 | 42 | 202 | 0 |
| cold | 6.022 | +2.426 | 0.0000 | -0.2279 | pass | 0.0031 | 0.4000 | 1244 | 0 | 94 |
| script_cap | 3.603 | +0.007 | 0.2279 | 0 | pass | 0.0112 | 0.0224 | 42 | 202 | 4 |
| escrow | 3.596 | 0.000 | 0.2279 | 0 | pass | 0.0112 | 0.0215 | 40 | 200 | 2 |
| keepalive | 3.596 | 0.000 | 0.2279 | 0 | pass | 0.0123 | 0.0225 | 40 | 202 | 0 |
| zero | 3.603 | +0.007 | 0.2279 | 0 | pass | 0.0122 | 0.0235 | 42 | 206 | 0 |
| zero_plus | 3.596 | 0.000 | 0.2279 | 0 | pass | 0.0123 | 0.0204 | 40 | 202 | 0 |
| sparks | 3.603 | +0.007 | 0.2279 | 0 | pass | 0.0122 | 0.0122 | 24 | 202 | 0 |
| sparks_cost | 3.603 | +0.007 | 0.2279 | 0 | pass | 0.0122 | 0.0122 | 24 | 202 | 0 |
| pool | 3.566 | -0.029 | 0.2279 | 0 | pass | 0.0124 | 0.0175 | 32 | 196 | 0 |
| pool_drill | 3.596 | 0.000 | 0.2279 | 0 | pass | 0.0123 | 0.0215 | 40 | 202 | 0 |
| decided | 3.574 | -0.022 | 0.2500 | +0.0221 | pass | 0.0000 | 0.0000 | 0 | 168 | 34 |
| decided_cost | 3.588 | -0.007 | 0.2426 | +0.0147 | pass | 0.0000 | 0.0000 | 0 | 168 | 34 |
| denial | 4.191 | +0.596 | 0.2279 | 0 | pass | 0.0097 | 0.0168 | 38 | 508 | 0 |
| denial_counter | 4.154 | +0.559 | 0.2500 | +0.0221 | pass | 0.0000 | 0.0000 | 0 | 460 | 162 |

Gated cells for the stack that would actually ship:

| Package | Cell | Mean | dMean | By-turn-2 | N ceiling | m6 |
|---|---|---|---|---|---|---|
| decided | 1v1 late | 4.154 | -0.015 | 0.1397 | 0.1912 | pass |
| decided | 2v2 mid | 2.110 | -0.007 | 0.7279 | 0.8529 | pass |
| decided | 2v2 late | 2.419 | -0.015 | 0.5956 | 0.7426 | pass |
| decided_cost | 1v1 late | 4.154 | -0.015 | 0.1397 | 0.1912 | pass |
| decided_cost | 2v2 mid | 2.110 | -0.007 | 0.7279 | 0.8529 | pass |
| decided_cost | 2v2 late | 2.426 | -0.007 | 0.5956 | 0.7426 | pass |
| dsg | 1v1 late | 4.169 | 0.000 | 0.1397 | 0.1912 | pass |
| dsg | 2v2 mid | 2.118 | 0.000 | 0.7206 | 0.8529 | pass |
| dsg | 2v2 late | 2.434 | 0.000 | 0.5956 | 0.7426 | pass |
| sparks | 1v1 late | 4.191 | +0.022 | 0.1176 | 0.1912 | pass |
| sparks | 2v2 mid | 2.118 | 0.000 | 0.7206 | 0.8529 | pass |
| sparks | 2v2 late | 2.426 | -0.007 | 0.5956 | 0.7426 | pass |

Every gated cell in every package passed M6. The largest shortening versus the drain-aware baseline on a gated cell is the pool package's -0.029 on 1v1 mid, and the decided stack's -0.022. Both sit inside the 0.10 neutral band. Cold Wallet is the outlier in the other direction.

The drain-aware baseline is already longer than the no-utility N clock (1v1 mid 3.596 versus 3.147, by-turn-2 0.2279 versus 0.3309). Scripting Leak, Tax, and Ember Wall spends turns that the N clock spent on damage. Proposals are judged against both: they must not climb back through the N ceiling, and they must not give away the baseline's length by more than a tenth of a turn.

### Who wins

1v1 mid, baseline. Drain is Keyper, Deghoul, and Cinislug. Everyone else is neutral (`MATCH`).

| Attacker | Defender | n | Attacker win | Mean turns |
|---|---|---|---|---|
| drain | neutral | 42 | 0.190 | 4.214 |
| neutral | drain | 42 | 0.810 | 4.214 |
| drain | drain | 6 | 0.500 | 5.667 |
| neutral | neutral | 182 | 0.500 | 3.242 |

Drain-versus-drain is the long cell (5.667). Drain-versus-neutral is longer than neutral mirrors (4.214 versus 3.242) and the drain side loses four fights in five.

With Double-Spend Guard on everyone, the same three species are "mixed" and the field is "anti". Mixed versus anti is 0.167 wins for the drain side, mean 4.167. The guard does not hand the drain species a comeback, and it does not rescue the field into a blowout beyond the 0.810 they already had. Neutral mirrors stay at mean 3.242. The length change is concentrated on the drain matches, and it is a few hundredths of a turn.

Denial (Fee Collector, Automated Pressure, Packet Skim added to the legal species) makes five drain species. Drain versus neutral falls to 0.150 wins over 60 pairs, mean 4.800. Neutral versus drain is 0.817. Packet Skim is cast 260 times in 1v1 mid and accounts for 228 of the 508 drained AP (`CASTS denial`). Kitsauto spends the turn skimming. The fights get longer and the drain side wins less often. That is the greedy-denial tax: the turn you spend draining is a turn you do not hit.

The decided stack on top of that denial (`denial_counter`) keeps the length (1v1 mid mean 4.154, still +0.559 versus the pool baseline) and spends the guard: 162 AP blocked, 0-AP rate 0, passes 0, fizzles still 182. The first 1 AP of a skim still lands, so a move that was exactly 1 AP short still fizzles. The guard's job starts at the second point.

### What actually gets cast

1v1 mid baseline: Memory Leak 40 casts, 68 AP landed; Transaction Tax 152 casts, 134 AP landed; Ember Wall 32. Zero-AP starts 1.23%, starvation 2.25%, 42 passes, 70 fizzles, longest 0-AP run 1.

Double-Spend Guard: Leak still casts (50) but only 42 AP land, and 42 AP are blocked. Zero-AP starts and the longest run both go to 0. Passes fall from 42 to 40. Mean moves -0.007.

Ledger Floor blocks 0 AP on 1v1 mid and 40 AP on 2v2 mid. A lone Leak of 2 fits inside an allowance of 2, so the 1v1 grid cannot see it. The second drain in 2v2 can.

Sparks, 1v1 mid: Quick Shot 18, Twin Tap 22, Stake Tap 12. Passes fall from 42 to 24. Starvation falls from 0.0225 to 0.0122. Mean does not fall. The costed list casts Quick Shot 32 times and Stake Tap 20 times and also does not shorten the mean. Core Drill is absent from the Candy spark cast list. It loses the expected-damage comparison to Minefolk's and Kodiax's real moves on almost every selection.

Pool swaps cast Ember Flick 56 times, because it replaced Baseline Shot and so it is a normal attack, not only a 1 AP patch. That is the package whose mean dips 0.029. It is still inside the neutral band, and it is the package that deletes a power-26 move to get there.

Decided stack, 1v1 mid: passes 0, starvation 0, 0-AP rate 0, 34 AP blocked, Leak damage landed cut from 68 to 34. Quick Shot 20, Twin Tap 32, Stake Tap 12, Ember Flick 2, Splinter Shot 2, Keepalive 2. No Lossless Spark. The stack's shortening is 0.022 turns, and its by-turn-2 rise is 0.022, still 0.081 under the N ceiling.

### D-02 check

HP package N is on for every arm. The reproduced N by-turn-2 ceilings are the table in the audit. No proposal's mid or late by-turn-2 share exceeds them.

Mean fight length versus the drain-aware baseline:

- Double-Spend Guard, the spark lists, the zero-AP moves, Script Cap, Escrow Seal, Keepalive, Ledger Floor, and Core Drill on Minefolk are neutral or longer.
- The decided stack is neutral under the 0.10 rule (-0.022 on 1v1 mid, -0.015 on 1v1 late, -0.007 and -0.015 on 2v2). It does raise by-turn-2. The costed stack gives about half of that by-turn-2 rise back (-0.007 mean on 1v1 mid, by-turn-2 0.2426 instead of 0.2500) and still clears 0-AP starts.
- The pool swaps are the largest shortening that is still inside the band (-0.029 on 1v1 mid). They are not required for the spark effect. Candy sparks get the starvation cut without that dip.
- Cold Wallet lengthens 1v1 mid by 2.426 turns. It passes a "do not shorten" test by stalling. It is not a candidate.
- Adding the existing Candy drains lengthens 1v1 mid by 0.596. Putting the decided stack on top of those drains gives back 0.037 of that (4.191 to 4.154) and removes the 0-AP starts. The HP package's longer fights are still there.

Nothing in the recommended set needs a further power cut to satisfy D-02 on this clock. The costed spark numbers are the lever to pull if a later resolver sim shows the by-turn-2 rise crossing the N ceiling. Lossless Spark and Trickle Charge did not create that rise here, because they barely cast.

## Risks

- This clock ends on the first KO and uses expected damage. A real fight that goes long enough for a repeated Leak will feel the guard more than the mean-turn delta shows. The other direction is also true: Lossless Spark's 31.35 expected damage matters on the turns it is legal, and those turns were rare here. A resolver sim with hit rolls could create more 0-AP starts and make that hit show up.
- Double-Spend Guard does not stop the first point. Denial fizzles stay at 182 with or without the counter stack. A foe who only needed to be 1 AP short still fizzles.
- Offering the whole pool plus Candy moves overstates a 4-slot loadout. Sparks look available every time the bar is at 1. On a real 4-move loadout the player has to have put the spark in the slot.
- Gas and Glitched 1 AP hits still apply Taxed or Exposed on an advantage hit, because that is how chemistry works. Toll Flick and Glitch Tap are stronger than their power line in those matchups.
- Core Drill with chemistry left on would also grant Mined's Pumped, which is +1 AP at end of turn. The proposal turns chemistry off for that move. Shipping the percent hit without that flag adds an AP gift the clock did not measure.
- Cold Wallet's stall is the failure mode of any allowance-0 passive that also taxes regen. Do not "fix" a short fight by shipping it.
- Pool swaps delete real moves (Baseline Shot at 26, Baseline Striker at 30) to make room. The band check passes. The power drop is a real kit change, which is why Candy is the cleaner delivery.
- Hopoch must drop a passive to hold a third one. The clock drops Status Resistance. A player who wants both rare passives and the guard has a real choice the card should not hide.
- Crystal Focus's gate removes a free heal-and-Speed from anyone who owns it. It is the right reading of the card, and it is a nerf.

## Key findings

1. The drain reworks are in the snapshot. The counterplay kit is not. Crystal Focus's 0-AP line is flavor text. A 0-cost move under Taxed costs 1.
2. Package N reproduces. The published by-turn-2 shares come back within one fight in 272. The drain-aware baseline is longer than that N clock, because Leak, Tax, and Ember Wall spend turns.
3. Pool drain species win 19.0% of 1v1 mid cross-matches. Adding Packet Skim, Fee Collector, and Automated Pressure lengthens 1v1 mid by 0.596 turns and drops the drain side's cross-match win rate to 15.0%. Denial spends the turn.
4. Zero-AP starts are 1.23% of 1v1 mid entries, and the longest run is 1. Double-Spend Guard takes the rate to 0 and blocks 42 AP, with a mean change of -0.007 turns.
5. Allowance 2 does not touch a lone Leak. Allowance 0 plus regen +1 stalls the format (starve rate 0.40, +2.426 turns).
6. Candy sparks cut starvation from 2.25% to 1.22% and passes from 42 to 24 without shortening the mean. The decided stack drives passes, starvation, and 0-AP starts to 0, shortens 1v1 mid by 0.022 turns, and stays 0.081 under the N by-turn-2 ceiling.
7. Lossless Spark, at 31.35 expected on the reference board, did not cast in the 1v1 mid grid. The turns it is for are rare on this clock.
8. No empty damaging move is waiting in a pool. Nine typed swaps are band-legal. They are the only pool spread that respects the rarity rule, and they are a worse delivery than Candy because they delete filled moves.
9. Core Drill is band-legal on Minefolk only, and the clock cast it twice. Kodiax cannot take it without outranking Ore Strike.
10. The name is already Double-Spend Guard.

## Top recommendations

1. **Ship Double-Spend Guard as decided.** Typeless, Rare, passive, 0 AP, allowance 1, Leak's -2 cut to 1 on the landing turn, no effect on Drained or Taxed. Keep the name. It is the only variant that removes 0-AP starts without stalling, and its mean-turn delta is -0.007.
2. **Ship the Candy spark list at power 17 / 16 / 19, Core Drill at 10% with chemistry off.** Do not put them in learn pools. The 1v1 mid mean does not fall, starvation halves, and M6 passes. Hold the costed numbers (power 16, drill 8%, no second typeless spark on a species that already has Quick Jab or Lean Hit) as the fallback if a resolver sim pushes by-turn-2 through the N ceiling.
3. **Implement the 0-AP flag, the gate, and the 0-cost Taxed exemption, then add Lossless Spark, Trickle Charge, and Backtrace, and gate Crystal Focus.** They are fight-length neutral here because they are rare. That is the niche working, not a reason to delete them. Leave Power Save and Backpressure out.
4. **Ship Keepalive as the regen-cut partner.** Node, Uncommon, 1 AP, self or ally, one regen. Uptake on this clock is 2 casts. It covers the hole the guard leaves open, and it does not move the mean.
5. **Do not ship Cold Wallet. Do not make Ledger Floor the primary guard.** Cold Wallet stalls. Ledger Floor lets the -2 through, which is the drain players actually meet in 1v1.
6. **Leave Script Cap and Escrow Seal as optional Bot Candy, lower priority.** They are legal, typed, and almost invisible on the grid (4 and 2 blocked AP). Escrow Seal is the one a player can press the turn before Leak lands, which the passive cannot do from 0 AP. It is a supplement, not the answer.
7. **If pools are reopened later, use only the nine swaps in the table, all typed commons or the one Uncommon Splinter Shot, and do not pull a signature.** Prefer not to. Candy already covers the 14 pools that have no 1 AP hit, including Forkrook, without breaking Validape, Kitsauto, Ghost, or Cofi.

## Questions only Cronus can answer

1. The decided stack raises 1v1 mid by-turn-2 from 0.2279 to 0.2500 while staying under the N ceiling of 0.3309, and the mean falls 0.022 turns. Is "under the N ceiling" enough, or should by-turn-2 versus the drain-aware baseline also be flat? If it must be flat, the costed spark list is the lever (by-turn-2 0.2426, mean -0.007).
2. Candy-only is the standing decision, and nine band-legal pool swaps exist if that decision is reopened. Which delivery should the sparks use?
3. Core Drill can legally replace Minefolk's Baseline Shot and almost never casts. Should it stay Candy-only?
4. Crystal Focus's gate is a nerf of a move the card already describes. Confirm it still ships.
5. Lossless Spark did not cast on the 1v1 mid grid. Power 32 is a large hit on the turn it is legal. Keep 32, knowing this clock cannot see it, or is the rarity and the gate enough that the power should stay?
6. Double-Spend Guard leaves the first drained point in place, so Packet Skim and Transaction Tax still fizzle a move that was exactly 1 AP short (denial fizzles stay at 182). Is that hole accepted?
7. Fume Refund and Reboot Ping are extra niche tools on top of the decided three. Do either of them belong, or is the decided three the whole zero-AP list?
