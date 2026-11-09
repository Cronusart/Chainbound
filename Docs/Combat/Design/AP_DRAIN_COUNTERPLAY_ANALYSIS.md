# AP-drain counterplay (r52)

Analysis only. Every new row below is a **PROPOSAL**. No gameplay file was edited. No branch, commit, or pull request was opened.

Source of truth: the 2026-11-04 ~6:15 AM CT snapshot, Windows paths normalized. The repo checkout was not used. `Docs/GameTheory` was not opened.

This round builds on `DRAIN_GUARD_ZERO_AP_COUNTERPLAY_ANALYSIS.md` and `SPARK_1AP_MOVES_MASTER_V3_ANALYSIS.md`. Those notes already priced Double-Spend Guard, the three zero-AP moves, Keepalive, and the seven Candy sparks. They are still absent from the data. This note does not re-design them. It checks what the newer tree actually contains, then measures the holes those notes left open: a shield for the move a faster drain would fizzle, a niche zero-AP passive, and learn-pool sparks.

Reproduce with:

```text
CB_SNAP=/tmp/cb_snap python3 ap_drain_counterplay_check.py
```

`ap_drain_counterplay_check.py` re-reads the snapshot and runs `ap_drain_counterplay_sim.py`. The run behind this note finished in about 38 seconds. Tally: **66 pass, 0 fail**. Tags in the check output (`CELL`, `MATCH`, `BOT`, `CAST`, `NCLK`, `TEMPOLOG`, `TRACELOG`, `SEEDSPAN`, `SLOTS`) are the lines cited below.

Neutral, for a **new** proposal, means every gated cell keeps its by-turn-2 count at or under the reproduced package-N ceiling, and the paired mean does not fall by more than 0.02 turns (about 5 of 272 fights). Gated cells are mid and late, 1v1 and 2v2. Early is reported. The published M6 gate is the ceiling alone. Where a package clears the ceiling and still misses 0.02, both results are written.

## (a) Headline

Double-Spend Guard is still the holder limit that belongs in the game, and it is still not in the snapshot. A shield that lets the already chosen move resolve after a faster drain shortens fights and spends the AP the drain was going to take. Candy 1 AP sparks stay fight-length neutral. Putting those sparks into learn pools shortens 1v1 mid by 0.029 turns. A Bot-only zero-AP passive and a Bot-only zero-AP hit are neutral because they almost never come up.

### Top 5 PROPOSALs

1. **Ship Double-Spend Guard as already decided.** Typeless, Rare, passive, 0 AP, Candy, any species. After the holder loses 1 AP to hostile drains in a turn, further hostile drains that turn are blocked. A 2 AP drain is cut to 1. Regen cuts and Taxed still apply. There is no global cap. On 1v1 mid the mean moves −0.007, by-turn-2 goes from 62 to 66 against a ceiling of 90, the 0-AP start rate goes to 0, and 42 AP are blocked. Memory Leak and Transaction Tax still cast. Kitsauto's learned kit goes from 12/16 to 13/16.
2. **Ship the seven Candy sparks, and leave every learn pool alone.** Packed Shot 19, Ember Flick 17, Splinter Shot 19, Stake Tap 17, Quick Shot 16, Twin Tap 8+8, Core Drill 10% with chemistry off. No priority, no pool edit. 1v1 mid mean moves +0.007 and by-turn-2 stays 62. Passes fall from 42 to 24. Ping Strike, a Bot power-14 gated hit, changes nothing and is left out.
3. **Hold a 1 AP gate as the cost if the decided stack's mean has to stay inside 0.02.** The ungated decided stack (guard + the three zero-AP moves + sparks + Keepalive) clears the M6 ceiling (68 versus 90) and shortens 1v1 mid by 0.022, which misses this round's 0.02 bar. Gating the sparks to "only while you have 1 AP or less" brings that to −0.007. The costed powers (16 and drill 8%) bring 1v1 mid to 0.000. Four jitter seeds keep both of those inside the bar.
4. **Leave the fizzle hole in place.** Pending Transaction, Chip Post, a half-damage cost, and a skipped next turn all miss 0.02 on every gated cell, on all four seeds. Pending Transaction cuts 1v1 mid by 0.228 and drops Transaction Tax's landed AP from 134 to 12. Spark Post, which only covers a selected move of base cost 0 or 1, deferred 0 AP. The moves that fizzle cost 2.
5. **Add Dry Fire and Last Packet as optional Candy, and leave Power Save and Backpressure rejected.** Dry Fire is a Bot Uncommon passive: a turn that started at 0 AP acts in the priority block. Last Packet is a Bot Rare ranged hit, power 12, accuracy 90, 0 AP, only on that same turn, wait 1 turn after casting. 1v1 mid mean does not move. Each is used twice. They do not go in Kitsauto's pool.

## (b) Verification

| Id | What it locks |
|---|---|
| C00 | `Docs/GameTheory` was not opened |
| C01–C02 | `CombatApService.Drain` floors at 0 and has no per-turn allowance [C01] [C02] |
| C03–C04, C59 | A 0 AP move costs 0 untaxed and 1 under Taxed. The decided "0 stays 0 under Taxed" exemption is not in `GetEffectiveApCost` [C03] [C04] [C59] |
| C05–C17 | No `SelfStartedTurnAtZeroAp`, no `startedTurnAtZeroAp`, and none of the WP8 ids or this round's new ids are in scripts or `Moves.csv` [C05] [C06] |
| C18–C25 | Drained and MEV Extracted cut regen by 1. The MEV comment still says a drain. Regen is +2, cap 10, STAB off, recharge ticks on the bench, Fee Collector is a resolver call [C18] [C19] [C20] [C21] [C22] [C23] [C24] [C25] |
| C26–C42 | Live drain rows and where they are learned [C26]–[C42] |
| C43–C46 | Three damaging 1 AP moves. No damaging 0 AP move. Sixteen blank rows, none of them an unused damaging stub. Uplink, Kindling, and Immutable Ledger are already in pools [C43] [C44] [C45] [C46] |
| C47–C50 | Every wild pool passes 3+1+strict-signature. Starters keep one top rarity. Ghost and Cofi are outside the rule. Playable raw HP is 102–168 across 17 species. Kitsauto's pool has no skim [C47] [C48] [C49] [C50] |
| C51–C57b | D-07 is holder guards, no global cap. WP8 is Candy-only. Power Save and Backpressure are rejected. D-02 keeps package N in full. The learn-pool plan is the band. Meme has no signature [C51] [C52] [C53] [C54] [C55] [C57] [C57b] |
| C61–C63 | The fight clock matches the unmodified drain clock on all 272 mid 1v1 pairs. Package N's by-turn-2 shares come back within 0.0005. Every printed `m6` flag matches the 0.02 rule [C61] [C62] [C63] |

**Tally: 66 pass, 0 fail.**

Package N, no scripted drains, by-turn-2 counts (`NCLK`):

| Format | Band | Reproduced | Published | Ceiling count | Mean |
|---|---|---|---|---|---|
| 1v1 | early | 0.3824 | 0.382 | 104 | 2.912 |
| 1v1 | mid | 0.3309 | 0.331 | 90 | 3.147 |
| 1v1 | late | 0.1912 | 0.191 | 52 | 3.647 |
| 2v2 | early | 0.8824 | 0.882 | 240 | 1.794 |
| 2v2 | mid | 0.8529 | 0.853 | 232 | 1.860 |
| 2v2 | late | 0.7426 | 0.743 | 202 | 2.118 |

The drain-aware baseline, which scripts Memory Leak, Transaction Tax, and Ember Wall, is already longer than that clock: 1v1 mid mean 3.596, by-turn-2 62. Proposals are judged against that baseline and against the ceiling counts above.

## (c) Inventory

### What the engine does

Hostile AP loss is `max(0, current - amount)` with no holder counter and no global cap [C01] [C02]. Regen is +2, the cap is 10, Drained cuts that regen by 1, and MEV Extracted uses the same cut [C18] [C19] [C20] [C21]. The MEV card and the `StatusId` comment still say an end-step drain [C25] [C33]. The status-producer note already asked for the sentence to match the code. This round does not reopen it. Nothing in the pool baseline applies MEV Extracted, so the fight clock's leftover end-step line does not move a result.

Taxed is a surcharge. A move whose base cost is 0 becomes 1. A move whose base cost is 1 becomes 2 [C04]. The decided exemption, a 0-cost move stays 0 and does not consume Taxed, is not in the function [C59]. The zero-AP proposals below assume that exemption, which is already decided and still unbuilt.

Turn start is regen, then Memory Leak's armed window, then turn-start passives, then Fee Collector [C24]. Automated Pressure drains 1 after the actor has paid, the first time the holder is targeted that turn [C29] [C60]. Recharge ticks on the bench [C22]. A loadout is 4 moves and at most 2 passives. One action per active. Priority, then Speed, then team, then slot. Typed moves use their type. Typeless moves use the wielder's primary type. Meme has no signature [C57].

The only active-condition enum values are `None` and `SelfHPBelowPercent` [C05]. Crystal Focus's card says "At 0 AP" and both gate columns are blank, so the heal is legal at any AP [C34] [C39].

### Drain sources

| Move | AP | Type | Rarity | What it takes | Where it is learned | Check |
|---|---|---|---|---|---|---|
| Memory Leak | 2 | Encrypted | Legendary | 2 AP at the target's next turn start. Speed +2 for the user. Wait 1 turn after casting (`RechargeTurns` 2) | Keyper's signature | C26, C41 |
| Transaction Tax | 1 | Gas | Epic | 1 AP now. Not a steal | Deghoul's signature | C27, C41 |
| Ember Wall | 2 | Burned | Legendary | Priority. Next melee hit deals 50%. The attacker loses 1. Wait 1 turn after casting | Cinislug's signature | C31, C41 |
| Packet Skim | 1 | Bot | Common | 1 AP now | Candy. No pool | C28, C40 |
| Automated Pressure | 0 | Bot | Rare | Passive. First foe to target the holder loses 1 | Candy. No pool | C29, C40 |
| Fee Collector | 0 | Gas | Rare | Passive. After regen, the opposing active with the most AP loses 1 if that AP is higher than the holder's | Candy. No pool | C30, C30b, C40 |
| MEV Extract | 2 | Bot | Rare | Applies MEV Extracted for 2 turns. Live effect is a regen cut, same as Drained | Candy. No pool | C33, C18 |
| AP Drain | 2 | None | Uncommon | Power 16, and 1 AP, with a 25% chance the user gains 1 | Candy. No pool | C32, C58 |

Defensive Reflex is Taxed, not a drain [C35]. Power Drain lowers Attack. It is not an AP drain.

On 1v1 mid the pool tools cast Memory Leak 40 times (68 AP landed), Transaction Tax 152 times (134 AP landed), and Ember Wall 32 times. With Fee Collector, Automated Pressure, and Packet Skim added, Packet Skim casts 260 times and accounts for 228 of 508 drained AP. Kitsauto's win rate falls from 12/16 to 0/16 and the mean rises from 3.688 to 8.563. That stall is the skim. The learned Bot kit, with no skim, is the one that wins.

### What is already decided and still absent

| Piece | Status in this snapshot |
|---|---|
| Double-Spend Guard | Decided. No row, no symbol [C07] [C06] |
| Keepalive | Decided shape, absent [C13] |
| Lossless Spark, Trickle Charge, Backtrace | Decided. Absent [C08] [C09] [C10] |
| Crystal Focus gate | Decided. Columns still blank [C39] |
| 0-cost ignores Taxed | Decided. Live cost is 1 [C04] [C59] |
| Seven Candy sparks and Core Drill | Decided. Absent [C11] [C12] |
| Power Save, Backpressure | Rejected. Stay rejected [C53] |
| Learn-pool placement of any of the above | Decided Candy-only [C52] |
| D-20, D-25, D-32 | Held. This round does not equip them |

### 1 AP and 0 AP hits that exist

Damaging 1 AP moves: Quick Jab (typeless, Common, power 16, priority; Rattlestake and Crackett), Rapid Strike (Forked, Rare, power 24, priority; Candy), Lean Hit (Compressed, Rare, power 25; Humpacked) [C36] [C37] [C38] [C42] [C43]. No damaging move costs 0 [C44]. Fourteen of the seventeen clock species have no damaging 1 AP move in the pool.

### Empty rows

Sixteen rows have no power, status, stage, utility, or heal [C45]: `position_swap`, `ap_donation`, `damage_intercept`, `effect_relay`, `ap_redistribution`, `reactive_ping`, `spite_counter`, `relay_packet`, `fee_collector`, `immutable_ledger`, `conductive_counter`, `shattered_armor`, `double_or_nothing`, `meme_momentum`, `uplink`, `kindling`. Uplink, Kindling, and Immutable Ledger are already in pools [C46]. The other thirteen are support or passive ids the resolver already special-cases. There is no empty damaging stub to turn into a spark. New ids are the delivery that leaves those jobs in place.

### Bands

Every wild pool passes the plan: three moves at the body tier or lower, one at that tier or one step higher, signature strictly highest. Starters keep a single top rarity. Ghost and Cofi are untouched [C47] [C55]. Kitsauto's signature is Fox Feint, and the plan says to leave that membership [C50].

## (d) Proposal catalogue

Equip rule for every typed row: primary type, or Meme. Typeless on anyone. No proposal uses a second type. A species has two passive slots. A signature passive stays. Hopoch, which already has Patience and Status Resistance, drops Patience to hold one new passive (`SLOTS`).

### D-07 holder guards

No global cap. Each line is the holder's own effect.

| Id | Name | Kind | Type | Rarity | AP | Pool | Verdict |
|---|---|---|---|---|---|---|---|
| `double_spend_guard` | Double-Spend Guard | Passive | None | Rare | 0 | Candy | **PROPOSAL to ship.** Decided shape, still unbuilt |
| `spark_post` | Spark Post | Passive | None | Rare | 0 | Candy | Measured. Deferred 0 AP. Does not ship |
| `chip_post` | Chip Post | Passive | None | Rare | 0 | Candy | Measured. Fails 0.02. Does not ship |
| `pending_tx` | Pending Transaction | Passive | None | Rare | 0 | Candy | Measured. Fails 0.02 and cuts Tax. Does not ship |
| `pending_half` | Pending Transaction, half damage | Same passive, the saved hit deals half | None | Rare | 0 | Candy | Measured. Still fails 0.02. The cost is not enough |
| `pending_skip` | Pending Transaction, skip next turn | Same passive, the holder passes next turn | None | Rare | 0 | Candy | Measured. The skip arrives after the KO. Still fails |

Card text:

- Double-Spend Guard: "Passive - after you lose 1 AP to drains in a turn, further drains that turn are blocked. Does not stop regen cuts or AP-cost increases."
- Spark Post: "Passive - a move that costs 1 AP or less still resolves if a foe drains you after you have chosen it. The drain hits whatever AP is left."
- Chip Post: "Passive - a move that costs 2 AP or less still resolves if a foe drains you after you have chosen it. The drain hits whatever AP is left."
- Pending Transaction: "Passive - the move you already chose still resolves if a foe drains you. The drain hits whatever AP is left."

Engine, **PROPOSAL**, for the guard that ships:

- Per holder, `hostileDrainTakenThisTurn`, reset at the start of the turn before regen.
- `CombatApService.Drain` allows `max(0, 1 - taken)` for that holder when the passive is equipped, then adds the AP actually lost. A blocked steal grants 0.
- Turn-start drains and action-phase drains share the counter. The holder's own costs, Drained, and Taxed do not.
- No new status. Log "Double-Spend Guard blocked N AP."

Spark Post's engine would queue action-phase drains until the selected 0–1 AP move finishes, then take what is left. Turn-start Leak and Fee Collector would still land immediately. The clock deferred 0 AP with that rule, including on the stack that also has the sparks (`defer_landed=0`). The fizzles that do happen are 2 AP moves: baseline 1v1 mid fizzle 70, and Spark Post leaves that 70 in place. Chip Post and Pending Transaction are the same queue with a wider selection. They are how the hole would be closed, and section (e) is why it stays open.

Keyper versus Humpacked, mid, one fight (`TRACELOG`):

- Baseline, turn 2 start: Humpacked has 1 AP after Leak.
- Double-Spend Guard: Humpacked has 2 AP. The fight still ends on turn 5. Blocked AP on that fight is 2.
- Spark Post: Humpacked has 1 AP, the same bar as the baseline.

### D-08 zero-AP payoffs

The decided three moves stay at the numbers Cronus set. This clock casts Trickle Charge twice on 1v1 mid and does not cast Lossless Spark, Backtrace, or Crystal Focus. That is the niche the decision asked for. Power 32 is not retuned. The earlier fallback levers stay rejected.

Power Save and Backpressure stay rejected [C53]. Fume Refund did not cast. Reboot Ping cast twice and did not move the mean. This round's pair is narrower than Reboot Ping: the priority is a passive, the hit is weaker, and the hit waits a turn.

| Id | Name | Kind | Type | Rarity | AP | Effect | Who equips | Pool |
|---|---|---|---|---|---|---|---|---|
| `lossless_spark` | Lossless Spark | Move | Compressed | Legendary | 0 | Melee, power 32, accuracy 95. Only if the turn started at 0 AP | Compressed or Meme | Candy |
| `trickle_charge` | Trickle Charge | Move | Bot | Uncommon | 0 | Same gate. Next regen is +1 after any cut. One pending point | Bot or Meme | Candy |
| `backtrace` | Backtrace | Move | Encrypted | Rare | 0 | Same gate. One foe loses 1 AP. Double-Spend Guard applies | Encrypted or Meme | Candy |
| `crystal_focus` | Crystal Focus | Move | Frozen | Common | 0 | Existing heal 10% of Core HP and Speed +1, plus the same gate | Frozen or Meme | Candy, already |
| `dry_fire` | Dry Fire | Passive | Bot | Uncommon | 0 | If the turn started at 0 AP, this turn's action is in the priority block. No damage, no AP | Bot or Meme | Candy. Not Kitsauto's pool |
| `last_packet` | Last Packet | Move | Bot | Rare | 0 | Ranged, power 12, accuracy 90. Same gate. Wait 1 turn after casting | Bot or Meme | Candy. Not Kitsauto's pool |

Card text, **PROPOSAL**:

- Dry Fire: "Passive - if you started this turn at 0 AP, you act first."
- Last Packet: "Only if you started your turn at 0 AP. A thin last packet. Wait 1 turn after casting."
- Lossless Spark, Trickle Charge, Backtrace, and the Crystal Focus gate keep the sentences already in the master.

Shared rules, matching the decision:

- Stamp `startedTurnAtZeroAp` after regen, Leak, turn-start passives, and Fee Collector, before selection. A switch-in does not have it. Gaining AP later does not clear it.
- A move whose base cost is 0 costs 0 under Taxed, does not consume Taxed, and can be selected at 0 AP. The gated moves still need the flag.
- Drains still floor at 0.
- Using one of these moves is the action for the turn.
- New enum value `ActiveConditionType.SelfStartedTurnAtZeroAp`. Selection policy `Gate`.
- Last Packet's `RechargeTurns` is 2, the same field Memory Leak uses for "wait 1 turn after casting."

Dry Fire does not fit beside Double-Spend Guard and another passive. Kitsauto has a free passive slot, so Dry Fire can sit with the guard. A species that already has two passives chooses.

### D-10 sparks

The ship list is the decided Candy list. No priority. No authored rider. An advantage hit still applies the attacker's signature. Core Drill does not: a percent hit that also granted Mined's Pumped would be an AP gift. Quick Shot on a Bot uses Bot as its attack type and can apply Drained. That is the live typeless rule, and Quick Shot stays at power 16.

| Id | Name | Type | Rarity | Contact | Power | Acc | Pool |
|---|---|---|---|---|---|---|---|
| `packed_shot` | Packed Shot | Compressed | Uncommon | Ranged | 19 | 95 | none |
| `ember_flick` | Ember Flick | Burned | Common | Ranged | 17 | 95 | none |
| `splinter_shot` | Splinter Shot | Shard | Uncommon | Ranged | 19 | 95 | none |
| `stake_tap` | Stake Tap | Staked | Common | Melee | 17 | 95 | none |
| `quick_shot` | Quick Shot | None | Common | Ranged | 16 | 95 | none |
| `twin_tap` | Twin Tap | None | Common | Melee, two hits | 8 and 8 | 95 | none |
| `core_drill` | Core Drill | Mined | Epic | Melee | 10% of max HP, then walls, chemistry off | 95 | none |

Card text, **PROPOSAL**:

- Packed Shot: "A cheap, steady ranged shot."
- Ember Flick: "A quick flick of embers."
- Splinter Shot: "A fast, precise shard shot."
- Stake Tap: "A quick, low-cost strike."
- Quick Shot: "A quick ranged poke."
- Twin Tap: "Strikes twice."
- Core Drill: "Deals 10% of the target's max HP, reduced by Walls and damage reduction. Ignores Attack and Defense."

Optional gate, **PROPOSAL**, only if the mean bar in section (e) is required: `ActiveConditionType.SelfAPAtMost`, threshold 1, selection policy `Gate`. Text added to each spark: "Only while you have 1 AP or less."

`ping_strike` (Bot, Common, ranged, power 14, 1 AP, that same gate) was measured because Bot had no damaging 1 AP move. 1v1 mid mean does not move, and the cast list has no Ping Strike. Kitsauto's multi-hit kit is the button. It does not ship, and it does not enter Kitsauto's pool.

### Learn-pool placement

**PROPOSAL: do not edit a pool.** Candy is the standing decision [C52], the blank rows are not damaging stubs [C45], and the swaps below fail the 0.02 bar or, with the gate, delete a real move and raise passes from 42 to 76.

If that decision is reopened, the only swaps that stay inside the band are replacements of a typeless filler by an on-type spark at or under the body tier. Signatures stay. Validape, Kitsauto, Ghost, and Cofi stay. Each drop id is in the current pool.

| Species | Body | Remove | Add | Why the band still holds | This clock |
|---|---|---|---|---|---|
| Cinislug | Common | `baseline_shot` | Ember Flick, Common | Signature stays Legendary. The step stays Kindling | Part of `pool`, which fails 0.02 |
| Deghoul | Common | `baseline_striker` | Toll Flick, Gas Common, ranged 17 | Signature stays Transaction Tax | same |
| Balloom | Common | `baseline_slam` | Toll Flick | Signature stays Gas Cloud | same |
| Kreechank | Common | `baseline_striker` | Glitch Tap, Glitched Common, melee 17 | Signature stays Bug Payoff | same |
| Rattlestake | Common | `baseline_thrust` | Stake Tap | Quick Jab stays. Signature stays AP Reserve | same |
| Marrowhead | Uncommon | `baseline_snipe` | Splinter Shot, Uncommon | The Rare step stays Partition Shot | same |
| Kodiax | Uncommon | `baseline_slam` | Ore Tap, Mined Common, melee 17 | Signature Ore Strike is Rare. An Epic drill would outrank it | same |
| Hopoch | Rare | `baseline_striker` | Stake Tap | Signature stays Yield Spike | same |
| Minefolk | Rare | `baseline_shot` | Ore Tap | Signature stays Deep Reap. Core Drill would be the legal Epic step-up and is not used | same |

`pool_gate` is those same swaps, legal only at 1 AP or less. It passes 0.02 by lengthening 1v1 mid by 0.015, and passes rise from 42 to 76 because the power-26 or power-30 move is gone on the turns that can pay for it. That is a worse kit. The gate is the matching cost, and the cost is the reason to leave the pools alone.

Toll Flick, Glitch Tap, and Ore Tap exist only as those swaps. They are not in the Candy ship list. Gas and Glitched still apply Taxed or Exposed on an advantage hit, which is the engine.

## (e) Sim results

The clock is the snapshot's package-N body and the drain-aware action loop. Roll 0.925, no crit, STAB off, signature chemistry on, one action per active, first KO, cap 12. Builds are C0, C2, and late (5 Cycle, IV 5, 2 HP picks, 2 on the higher attack, 1 on the matching defense). No DUR on those builds. Baseline parity against the unmodified drain clock is 272/272 [C61].

Jitter is ±3% on each hit, seeds 20261104 through 20261107, compared with the jittered baseline. `shorts` is how many of the four seeds miss 0.02.

### D-02

1v1 mid is the main cell. `dMean` is the package minus the drain-aware baseline.

| Package | Mean | dMean | By-turn-2 count | Ceiling 90 | 0-AP rate | Passes | Fizzles | Drained AP | m6 |
|---|---|---|---|---|---|---|---|---|---|
| baseline | 3.596 | 0 | 62 | pass | 0.0123 | 42 | 70 | 202 | pass |
| dsg | 3.588 | −0.007 | 66 | pass | 0 | 40 | 70 | 176 | pass |
| sparks | 3.603 | +0.007 | 62 | pass | 0.0122 | 24 | 70 | 202 | pass |
| sparks_gate | 3.596 | 0.000 | 62 | pass | 0.0123 | 32 | 70 | 202 | pass |
| zero | 3.603 | +0.007 | 62 | pass | 0.0122 | 42 | 70 | 206 | pass |
| dry | 3.596 | 0.000 | 62 | pass | 0.0123 | 40 | 70 | 202 | pass |
| decided | 3.574 | −0.022 | 68 | pass | 0 | 0 | 70 | 168 | **FAIL** the 0.02 bar |
| stack (decided + gate) | 3.588 | −0.007 | 68 | pass | 0.0020 | 12 | 70 | 176 | pass |
| stack_cost | 3.596 | 0.000 | 66 | pass | 0.0020 | 12 | 70 | 176 | pass |
| pool | 3.566 | −0.029 | 62 | pass | 0.0124 | 32 | 62 | 196 | **FAIL** |
| pool_gate | 3.610 | +0.015 | 62 | pass | 0.0122 | 76 | 66 | 202 | pass |
| spark_post | 3.596 | 0.000 | 62 | pass | 0.0123 | 42 | 70 | 202 | pass, and inert |
| chip_post | 3.375 | −0.221 | 74 | pass | 0.0131 | 42 | 2 | 84 | **FAIL** |
| pending_tx | 3.368 | −0.228 | 74 | pass | 0.0131 | 42 | 0 | 80 | **FAIL** |
| pending_half | 3.529 | −0.066 | 64 | pass | 0.0125 | 42 | 0 | 86 | **FAIL** |
| pending_skip | 3.493 | −0.103 | 62 | pass | 0.0126 | 82 | 0 | 136 | **FAIL** |
| denial | 4.191 | +0.596 | 62 | pass | 0.0097 | 38 | 182 | 508 | pass |
| denial_stack | 4.162 | +0.566 | 68 | pass | 0.0018 | 10 | 182 | 440 | pass |
| bot_ping | 3.596 | 0.000 | 62 | pass | 0.0123 | 42 | 70 | 202 | pass, and inert |

The other gated cells, for the packages that are candidates:

| Package | Cell | dMean | By-turn-2 | Ceiling | m6 |
|---|---|---|---|---|---|
| dsg | 1v1 late | 0.000 | 38 | 52 | pass |
| dsg | 2v2 mid | 0.000 | 196 | 232 | pass |
| dsg | 2v2 late | 0.000 | 162 | 202 | pass |
| sparks | 1v1 late | +0.022 | 32 | 52 | pass |
| sparks | 2v2 mid | 0.000 | 196 | 232 | pass |
| sparks | 2v2 late | −0.007 | 162 | 202 | pass |
| decided | 1v1 late | −0.015 | 38 | 52 | pass |
| decided | 2v2 mid | −0.007 | 198 | 232 | pass |
| decided | 2v2 late | −0.015 | 162 | 202 | pass |
| stack | 1v1 late | +0.015 | 38 | 52 | pass |
| stack | 2v2 mid | +0.007 | 196 | 232 | pass |
| stack | 2v2 late | −0.007 | 162 | 202 | pass |
| stack_cost | 1v1 late | +0.015 | 38 | 52 | pass |
| stack_cost | 2v2 mid | +0.007 | 196 | 232 | pass |
| stack_cost | 2v2 late | −0.007 | 162 | 202 | pass |
| dry | all four | 0.000 | same as baseline | — | pass |
| pool | 1v1 late | +0.015 | 32 | 52 | pass |
| pool | 2v2 mid | −0.007 | 196 | 232 | pass |
| pool | 2v2 late | −0.007 | 162 | 202 | pass |
| pending_tx | 1v1 late | −0.265 | 40 | 52 | FAIL |
| pending_tx | 2v2 mid | −0.140 | 206 | 232 | FAIL |
| pending_tx | 2v2 late | −0.154 | 170 | 202 | FAIL |
| pending_half | 2v2 mid | −0.103 | 202 | 232 | FAIL |
| pending_skip | 2v2 mid | −0.103 | 200 | 232 | FAIL |

Seed span on 1v1 mid (`SEEDSPAN`, four seeds):

| Package | dMean min | dMean max | Seeds that miss 0.02 |
|---|---|---|---|
| dsg | −0.015 | 0.000 | 0 |
| sparks_gate | 0.000 | 0.000 | 0 |
| dry | 0.000 | 0.000 | 0 |
| stack | −0.018 | 0.000 | 0 |
| stack_cost | −0.011 | +0.007 | 0 |
| pool | −0.029 | −0.022 | 4 |
| pool_gate | +0.015 | +0.018 | 0 |
| pending_tx | −0.232 | −0.224 | 4 |
| pending_half | −0.066 | −0.055 | 4 |
| chip_post | −0.224 | −0.217 | 4 |
| denial_stack | +0.559 | +0.577 | 0 |

No jittered gated cell crossed its package-N ceiling (`overs=0` on every span).

What the 0.02 miss on `decided` means: the earlier note called −0.022 neutral under a tenth-of-a-turn band, and it does clear the published ceiling (68 ≤ 90). This round's bar for a new shorten is 0.02. The matching cost is already measured. Gating the sparks (`stack`) or printing them at the costed powers (`stack_cost`) both clear 0.02, and both still take the 0-AP start rate from 0.0123 to 0.0020. Lossless Spark and Trickle Charge did not create the 0.022. The rich spark clicks did. On `sparks` alone the mean rises. The dip shows up when the guard and the sparks are on together, because the guard is what leaves a 1 AP bar the spark can spend.

`stack` still equips Spark Post. It deferred 0 AP. On Humpacked and Blockwyrm the signature passive stays, so Spark Post takes the slot and Double-Spend Guard does not (`SLOTS`). The length result does not depend on Spark Post firing.

### Drain stays viable

1v1 mid win rate of the drain side:

| Package | Pairing | Wins | Mean |
|---|---|---|---|
| baseline | drain vs neutral | 0.190 (42 pairs) | 4.214 |
| dsg | mixed vs anti | 0.167 | 4.167 |
| stack | mixed vs anti | 0.167 | 4.191 |
| denial | drain vs neutral | 0.150 (60 pairs) | 4.800 |
| denial_stack | mixed vs anti | 0.115 (52 pairs) | 5.173 |
| pending_tx | mixed vs anti | 0.190 | 3.643 |

Double-Spend Guard does not hand the field a blowout. The drain side's cross-match win rate moves from 0.190 to 0.167, and neutral mirrors stay at mean 3.242. Leak casts go from 40 to 50, and Leak's landed AP falls from 68 to 42. Tax casts stay 152 and Tax still lands 134 AP. Blocked AP on that cell is 42.

The Candy denial package is a different identity. Packet Skim still casts 260 times under `denial_stack`, and skim AP landed goes from 228 to 238. Fizzles stay 182. The mean stays about 4.16, which is 0.57 turns longer than the pool baseline. Kitsauto wins 0/16 either way, mean 8.5625. Putting the counter stack on the victims does not erase the skim, and it does not rescue the skim into a winning Bot. The Bot that wins is the learned one: 12/16 on the baseline, 12/16 on `stack`, 13/16 on Double-Spend Guard alone, mean 3.6875.

Pending Transaction keeps the 0.190 win rate and destroys the tool. Tax landed AP falls from 134 to 12, because the point is spent on the hit that was about to fizzle (`defer_lost` 72, `defer_landed` 8). Half damage still lands the hit (`half=104` on 1v1 mid) and still misses 0.02. A skipped next turn adds passes (82) and still misses 0.02, because this clock ends on the first KO and the saved hit is often that KO.

### Casts, 1v1 mid

| Package | What actually fired |
|---|---|
| sparks | Quick Shot 18, Twin Tap 22, Stake Tap 12. Ember Flick, Splinter Shot, Packed Shot, and Core Drill do not appear |
| sparks_gate | Quick Shot 4, Twin Tap 8, Stake Tap 4. The rich clicks are the ones the gate removes |
| pool | Ember Flick 56, Stake Tap 20, Ore Tap 4, Glitch Tap 2. Ember Flick replaced Pulse Shot, so it is a normal attack |
| zero | Trickle Charge 2. No Lossless Spark |
| zero_plus | Reboot Ping 2. No Fume Refund |
| dry | Last Packet 2. Dry Fire priority 2 |
| decided | Quick Shot 20, Twin Tap 32, Stake Tap 12, Ember Flick 2, Splinter Shot 2, Keepalive 2. No Lossless Spark, no Core Drill |
| denial | Packet Skim 260, Tax 172, Leak 42, Ember Wall 32 |
| bot_ping | No Ping Strike. Blade Flurry 2, Multi-Thread Shot 22, the rest of Kitsauto's kit as usual |

### Tempo

A 4 AP hit on turn 2 is not the thing that happens when the foe is faster.

Kodiax is the slowest species with a 4 AP damaging move: base Speed 46, Deep Dig, power 72, 4 AP. Crackett's base Speed is 92. On the mid board the fight speeds are 48 and 94. The slice is 2v2, two Kodiax against two Crackett. Kodiax's script passes on turn 1 to bank toward 4 AP. Both Crackett act first, each with Seam Cut (Shard, power 46, 2 AP).

- Crackett slot 0: Kodiax slot 0 from 157 HP to 26, and Shattered.
- Crackett slot 1: that same Kodiax from 26 to 0.

The fight ends on turn 1. Deep Dig is never selected. Shattered is Shard's signature on the advantage hit. Seam Cut's card also deals more when the user is faster; this clock's hit does not apply that extra multiplier, and the two hits still KO. A spark and a drain guard do not change this order. They change the turn where someone has 1 AP left, which is a different problem from a slow 4 AP move racing two faster 2 AP hits.

## (f) Paste-ready handoff (PROPOSAL)

Do not import the pool table. Do not add Spark Post, Chip Post, Pending Transaction, Ping Strike, Fume Refund, or Reboot Ping. Power Save and Backpressure stay out.

**Still decided, still absent, ship when that pass is scheduled:**

- `double_spend_guard`. Passive, None, Rare, AP 0. `hostileDrainTakenThisTurn` on the holder, reset before regen, checked in `CombatApService.Drain`. Allowance 1 of AP actually lost. No new status. Card: "Passive - after you lose 1 AP to drains in a turn, further drains that turn are blocked. Does not stop regen cuts or AP-cost increases."
- Candy sparks at Packed Shot 19, Ember Flick 17, Splinter Shot 19, Stake Tap 17, Quick Shot 16, Twin Tap 8+8, accuracy 95, AP 1, no priority. Core Drill AP 1, 10% of max HP, melee, accuracy 95, chemistry skipped, walls apply after the percent.
- `lossless_spark` Compressed Legendary, melee power 32, accuracy 95, AP 0, gate `SelfStartedTurnAtZeroAp`.
- `trickle_charge` Bot Uncommon, AP 0, same gate, next regen +1 after any cut.
- `backtrace` Encrypted Rare, AP 0, same gate, foe loses 1 AP.
- `crystal_focus` gains the same gate. The heal and Speed +1 stay.
- `keepalive` Node Uncommon, AP 1, self or one ally, the next regen ignores a regen cut.
- `GetEffectiveApCost`: when `apCost` is 0, return 0 before Taxed. Taxed stays on the next costed move.
- Stamp `startedTurnAtZeroAp` after regen, Leak, turn-start passives, and Fee Collector, at all three turn-start sites. New enum value on `ActiveConditionType`.
- No learn-pool edits. Ghost, Cofi, Validape, and Kitsauto stay as they are.

**This round, optional, Candy only:**

- `dry_fire`. Passive, Bot, Uncommon, AP 0. After the stamp, if the flag is set, the holder's action this turn joins the priority block. Card: "Passive - if you started this turn at 0 AP, you act first."
- `last_packet`. DamagingRanged, Bot, Rare, power 12, accuracy 90, AP 0, projectile. Gate `SelfStartedTurnAtZeroAp`. `RechargeTurns` 2. Card: "Only if you started your turn at 0 AP. A thin last packet. Wait 1 turn after casting."

**Lever, only if the 1v1 mid mean of the full stack must stay inside 0.02:**

- Either set the seven sparks and Core Drill to selection policy `Gate` with `SelfAPAtMost` 1, or print Packed Shot and Splinter Shot at 16, the commons at 16, and Core Drill at 8%. Quick Shot and Twin Tap stay. The gate is the one that also cuts the rich clicks (Quick Shot 20 to 6 on the stack, 1v1 mid).

## (g) Questions only Cronus can answer

1. The published gate is the by-turn-2 ceiling. The ungated decided stack clears it (68 versus 90) and shortens 1v1 mid by 0.022. This round's extra bar is 0.02 on the mean. Is the ceiling the whole of D-02 here? **Default:** yes. Ship the sparks ungated. Hold the 1 AP gate, which brings the mean to −0.007, if a later pass wants the mean flat.
2. Nine band-legal pool swaps exist. Ungated, they shorten 1v1 mid by 0.029 on all four seeds. Gated, they lengthen it by 0.015 and raise passes from 42 to 76. Reopen Candy-only? **Default:** no.
3. A faster 1 AP drain still fizzles a committed 2 AP move (70 fizzles with or without Double-Spend Guard). Closing that hole shortens 1v1 mid by 0.228, or by 0.066 if the saved hit deals half. Leave the hole? **Default:** yes.
4. Dry Fire and Last Packet are neutral and used twice each. Add them on top of the decided three, as Candy, Bot only? **Default:** yes. Power Save and Backpressure stay rejected.
5. Crystal Focus's 0 AP line is still not a gate, and a Taxed 0-cost move still costs 1. Land both decided rules with the WP8 pass? **Default:** yes.
