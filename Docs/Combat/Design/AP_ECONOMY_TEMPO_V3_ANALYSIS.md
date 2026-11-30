# AP economy and tempo, v3

**PROPOSAL** except where a line is marked as already decided or already in this snapshot. Nothing here edits gameplay data. The source of truth is the unzipped snapshot `chainbound_combat_snapshot_slim_20261101_0627` (local tree, 2026-11-01 about 6:27 AM CST, uncommitted work included). The repo checkout was not used for facts.

Checker: `ap_economy_tempo_v3_check.py`. **97 PASS, 0 FAIL, 97 claims.** A check id in the text is that row. Sim: `ap_economy_tempo_v3_sim.py`. Every fight number below is from that script. Unfinished fights count as turn 12 in the median. The sim is a bounded mirror (one action, Speed order, signature rider bodies, expected hit at roll 0.925). It is not the Unity resolver.

## (a) Headline

The AP economy is readable and it is not the lever that makes mid and late fights short. A body still opens at 0 and gains 2, cap 10, and only the active fighter gains it. On the greedy click, which is what Aggressive actually does, the full mid 1v1 pair grid (272 fights) has a first KO on turn 3.0 and 48.5% are over by turn 2. The bounded mid 2v2 sample (22 team pairs, both bodies swing, focus the lowest HP, expected damage so a hit does not whiff) is turn 1.0, 100.0% by turn 2. Late is 3.0 in 1v1 and 2.0 in 2v2. The faster side does not own these KOs: mid 1v1 faster-side first KO is 46.7%, and the 2v2 sample is 57.1%. Speed matters inside the turn. It is not a first-mover lock. Making heavies cost one more AP (`heavy1`) leaves the mid 1v1 greedy median at 3.0 and the two-turn share at 44.1%. The chip is 2 AP, it is legal on turn 1, and the heavy is never the click. Cutting income to 1 (`income1`) does lengthen the same cell to median 4.0 and 5.1% by turn 2, because the chip itself waits. Stacked on the HP taper that cell goes to median 6.0 with 26.5% still going past 7, and late 1v1 goes to median 7.0 with 45.6% past 7. That is the stall edge. The HP taper alone keeps the mid 1v1 median at 3.0 and cuts the two-turn share from 48.5% to 32.4%. Mid 2v2 moves from 1.0 to 2.0 and 95.5% are still over by turn 2. Signature-only is already the engine. Replaying the old matrix statuses (`legacy`) on the same greedy mid 1v1 lands at 3.0 against the live 3.0.

The worst problems that are actually about AP are not the regen rate. They are the denial tools that do not belong to Bot, and the Bot kit that no longer has a denial button. Memory Leak still removes 2 after regen with no recharge, so a passer sits at 2 forever and a body that spends 2 sits at 0. Transaction Tax still steals the point it removes, so Deghoul banks while the victim does not. Kitsauto's learned moves are Fox Feint, Blade Flurry, Multi-Thread Shot, Script Loop, and a typeless strike. Packet Skim, Thread Lock, and MEV Extract are in the catalog and in no pool. Bot's live denial is the Drained reaction, and it only lands on an advantage hit. [AP-LEAK] [AP-TAX-STEAL] [AP-KITS-NO-DRAIN] [AP-SKIM-UNPOOLED] [AP-SIG-BOT]

AP pacing is a poor survivability lever next to the HP taper. Raising the cost of 3 AP and 4 AP moves does not touch the turn-1 chip that ends the short fights. Slowing everyone's income does touch that chip, and it is also the change that walks the long 1v1s into the stall flag. Do not ship a full income cut and the full taper together. The taper is the lever that cuts two-turn kills without taking the chip off turn 1. It does not, by itself, get this 2v2 sample off turn 2.

Opening the first turn at 1 AP and then returning to +2 (`open1`) is the only pacing proposal that aims at turn 1 without taxing every later turn. The mid 1v1 median stays 3.0 while the two-turn share falls from 48.5% to 16.9%. With the taper the median is 4.0 and 6.6% are over by turn 2, and the past-7 share is 0.7%. It is still a **PROPOSAL**, and it changes the feel of turn 1: the 2 AP chip is not legal until turn 2. `heavy1` plus the taper stays at median 3.0 on that same cell, which is the taper doing the work.

On the five species that learn a wall, opening with that wall moves the live median from 3.0 to 4.0 (by turn 2 31.2% to 8.8%). The taper on those same tanks, with no wall click, moves the median from 3.0 to 4.0. Wall plus taper lands at 5.0, and 15.0% of those fights run past 7. The wall helps the body that spends the turn casting it. It is not what pulls the full 2v2 sample off turn 2, and stacking it on the full taper is the long-fight cell.

## What is already in this snapshot

Checked before any proposal. The 2026-10-31 chemistry decisions are in the engine. The HP taper, the v3 cost-curve edits, and the v3 wall edits are not.

- Signature is the only reaction path. `TryGetReaction` reads `SignatureChemistryRules` and does not read the cell's authored status. There is no chemistry mode switch. Backlash returns `Retired` and applies nothing. [AP-SIG-LIVE] [AP-NO-OVERRIDE-BRANCH] [AP-BACKLASH-RETIRED]
- Prime and Surge stay off. `enableChainMarks` defaults false, the asset does not turn it on, and the resolver gates the call. [AP-CHAINMARKS-OFF] [AP-SURGE-GATED]
- The HP taper is not applied. Keyper is still 102, Validape 156, Blockwyrm 168, Cofi 168. Ghost is 0. [AP-HP-NOT-TAPERED] [AP-GHOST-0]
- Bulwark Blow is still 3 AP, power 50. Transaction Tax still steals 1. Cryo Ray's Speed −2 is still 25%. The four proposed power-34 taps are not in the catalog. Ember Wall is still 50% melee, 2 AP, and a 1 AP retaliate. [AP-BULWARK] [AP-TAX-STEAL] [AP-CRYO] [AP-NO-TAPS] [AP-EMBER]
- Hammer Sync is 3 AP, power 80, Legendary, Validape's signature. All-In is Mythic, power 100, minimum 4, ally AP wipe, recharge 2, and in no pool. The power-64 2 AP spine is gone. [AP-HAMMER-3] [AP-ALLIN] [AP-ALLIN-UNPOOLED] [AP-SPINE-GONE]
- Fuel Surge is in no pool. AP Reserve is Rattlestake's signature. [AP-FUEL-UNPOOLED] [AP-RESERVE-POOLED]

No failing claims.

## (b) Status of the earlier AP and tempo findings

Status is against this snapshot. "Still true" is a fact. "Obsolete" means the catalog or the engine moved. "Still open" means a proposal or a defect that is still sitting there. Check ids are the rows that pin the current fact.

### AP economy, 2026-10-17

| Id | Finding | Status |
| --- | --- | --- |
| E1 | Start at 0, gain +2, cap 10, bench does not regen | **Still true** [AP-START-ZERO] [AP-REGEN-CONST] [AP-CAP-CONST] [AP-ACTIVE-ONLY] |
| E2 | Turn 1 window is 2 AP, so a 3 needs a pass | **Still true**, and it is the whole heavy calendar |
| E3 | Catalog tops out at 3 AP and the power-64 2 AP spine is the early nuke | **Obsolete.** Costs run through 6. The spine is gone. [AP-HAS-COST-4] [AP-SPINE-GONE] |
| E4 | All-In is a free 98-power common | **Obsolete.** Mythic, 4 AP minimum, power 100, unpooled. [AP-ALLIN] |
| E5 | Denial does not meet the 2 AP hit, because it lands after the spend | **Partly obsolete.** Drained now cuts the next regen instead of ticking at the end step, so a maintained Drained does skip the following 2 AP chip. A same-turn drain still cannot unpay a move. [AP-DRAINED-IS-REGENCUT] |
| E6 | Thread Lock expires before it can block the next regen | **Still true as a gap, and the move is unpooled.** The clock queues it, and the service blocks Gain, but no pool learns it. [AP-THREADLOCK] [AP-THREAD-UNPOOLED] |
| E7 | Aggressive scores non-damage at 0.1 and will not press denial | **Still true.** [AP-AGG-01] |
| E8 | AP Boost recharge freezes on the bench | **Fixed.** Recharge ticks on the bench. [AP-BENCH-RECHARGE] |
| E9 | Cap drains at 2 per target and refund a whiff | **Still open.** Drain still floors at 0 and has no counter. [AP-DRAIN-FLOOR] [AP-NO-DRAIN-CAP] |

### AP economy v2, 2026-10-19

| Id | Finding | Status |
| --- | --- | --- |
| V2-1 | Ten moves at 4 AP, one at 6, none at 5, 211 rows | **Changed.** None at 5 is still true. The 4 AP and 6 AP counts moved with the ladder. See the histogram in (c). [AP-NO-COST-5] [AP-ROWCOUNT] |
| V2-2 | Keep the 4 AP heavies; a move to 6 kills them | **Still the right call, and several of those heavies are no longer 4.** Hammer Sync is 3. Deep Dig and Gas War are still 4. [AP-HAMMER-3] [AP-DEEP-4] [AP-GASWAR-4] |
| V2-3 | Gas War is ranged on melee bodies and the surcharge makes it lose to Gas Bump | **Still open**, and RV2-D3 already kept the surcharge. This round does not take it off. [AP-GASWAR-4] |
| V2-4 | Cryo Ray and Deep Dig lose per AP to their own 2 AP rares | **Changed for Cryo Ray's cost.** Cryo Ray is 3 AP, power 80. The 25% slow is still the open hole. Deep Dig is still 4 / 72. [AP-CRYO] [AP-DEEP-4] |
| V2-5 | AI may pass only for a threshold heavy | **Still open, and the later AI round narrowed it further.** Aggressive still has no bank. [AP-AGG-NO-BANK] |
| V2-6 | System Reset text and the constants disagree with the rows | **Still open as a docs mismatch.** The damaging ceiling constant is 5 and the utility ceiling constant is 2, while the catalog uses 0 through 6. [AP-DMG-MAX] [AP-UTIL-MAX] |

### AP denial endgame, 2026-10-22

| Id | Finding | Status |
| --- | --- | --- |
| D1 | Memory Leak every turn holds a passer at 2 and a 2 AP spender at 0. The 4 AP hammer never comes | **Still true, at the new costs.** The calendar below is the same shape for a 3 AP hammer. Leak has no recharge and Keyper still learns it. [AP-LEAK] [AP-LEAK-POOLED] |
| D2 | Tax alone or Skim alone delays a hammer to about turn 4. Together, if both are faster, the bar stays at 0 | **Tax is still true. Skim is unpooled**, so the two-move lock is not a learned pair. [AP-TAX-POOLED] [AP-SKIM-UNPOOLED] |
| D3 | A cap of 2 removed AP does not break the leak lock | **Still true.** The leak is 2, equal to the cap, so the cap never fires. |
| D4 | One-turn recharge on Leak frees a passer on the gap turn | **Still open.** Recharge is 0. [AP-LEAK] |
| D5 | Bot's learned denial is Packet Skim, and that is the right size | **Obsolete, and the identity got worse.** Skim left every pool. Kitsauto's signature is Fox Feint, a once-per-battle dodge, not a drain. [AP-KITS-NO-DRAIN] [AP-SKIM-EXISTS] |
| D6 | The lock that ends games is Encrypted, not Bot | **Still true.** |
| D7 | Drained is −1 at each end step for 3 turns | **Obsolete as a clock.** Drained cuts the next turn-start regen by 1. The CSV still says duration 3 and end-step −1. The code skips that end-step when the regen cut applies. [AP-DRAINED-IS-REGENCUT] [AP-DRAINED-CATALOG-STALE] |
| D8 | Ember's drain lands after the move is paid and often whiffs | **Still true.** [AP-EMBER] |

### Tempo and counterplay, 2026-10-20

| Id | Finding | Status |
| --- | --- | --- |
| T1 | A 4 AP heavy is not what makes fights short. A 2 AP hit on turn 1 into a fragile body is | **Still true, and the heavy is often 3 AP now.** The greedy grid's two-turn share is the chip, not the bank. |
| T2 | Ember Wall shuts a banked heavy and does not stop a faster turn-1 hit | **Still true.** This sim's wall subset does not move the short fights off turn 2 by itself. |
| T3 | Fragile bodies drive the outcomes | **Still true.** The taper spends its largest percent on those bodies. It is still the better lever. |
| T4 | Memory Leak plus Packet Skim locks a lone banker and still loses the 2v2 because both defenders spend the action | **Half obsolete.** Skim is unpooled. Leak alone is still the lock. |
| T5 | Fuel Surge plus a melee heavy is a real bank one-shot | **Obsolete as a learned line.** Fuel Surge is in no pool. [AP-FUEL-UNPOOLED] |

## (c) Inventory

### Rules

| Rule | Value | Where |
| --- | --- | --- |
| Start AP | 0 | `ChainlingInstance.currentAP` is an unset int. [AP-START-ZERO] |
| Active income | +2 at the start of the turn, including turn 1, after pending turn-start statuses | `apPerTurn: 2`, `AP_PER_TURN`, `ProcessStartOfTurn`. [AP-REGEN-ASSET] [AP-REGEN-CALL] |
| Bench income | None. The bench keeps the AP it left with until a swap overwrites it | Regen walks `activeIndices` only. [AP-ACTIVE-ONLY] [AP-BENCH-NO-REGEN] |
| Cap | 10, applied inside Gain and ClampAP | [AP-CAP-CLAMP] [AP-CAP-ASSET] |
| Carry-over | Yes, up to the cap. Nothing decays at the end of the turn | Gain only adds |
| Swap cost | 0. The incoming body copies the outgoing slot's current AP | [AP-SWAP-FREE] [AP-SWAP-INHERIT] |
| KO replacement | The corpse's AP is what the slot already held. Not re-measured as a second pool | Same slot continuity |
| Recharge | Ticks at end of turn and on the bench. Player-facing skipped turns are authored recharge minus 1. A sentinel of 999 is once per battle | [AP-BENCH-RECHARGE] [AP-BOOST] |
| Drained | Cuts that regen by 1. It does not also drain at the end step | [AP-DRAIN-CUT] [AP-DRAINED-IS-REGENCUT] |
| Floor | 0 | [AP-DRAIN-FLOOR] |
| STAB | Off | [AP-STAB-OFF] |
| Chemistry | Advantage 1.2, disadvantage 0.8. Signature status, one per attacking type. Meme has no signature | [AP-CHEM-12] [AP-MEME-NO-SIG] |

Non-passive catalog costs, from this snapshot's `Moves.csv`: {'0': 4, '1': 53, '2': 90, '3': 28, '4': 8, '6': 1}.

Constants still say a damaging move tops out at 5 and a utility move at 2. The catalog does not obey either sentence. That is a comment mismatch, not a second ruleset. [AP-DMG-MAX] [AP-UTIL-MAX] [AP-SUPPORT-MAX]

### Mid and late boards the sim priced

Median of the 17 playable non-boss species. Mid is Cycle 2, IV 0, no picks. Late is Cycle 5, IV 5, 2 HP picks and 2 on the higher attack plus 1 on that defense. The taper is not in these boards.

| Band | HP | Melee atk/def | Ranged atk/def | Speed |
| --- | ---: | --- | --- | ---: |
| Mid | 136 | 60 / 54 | 56 / 50 | 59 |
| Late | 172 | 70 / 63 | 64 / 59 | 67 |

Taper formula used when a cell says taper: +36% at base HP 102 down to +28% at base HP 168, linear, bosses excluded, applied to the base before Cycle growth. Playable ids: balloom, blockwyrm, cinislug, crackett, deghoul, forkrook, gilarime, hopoch, humpacked, keyper, kitsauto, kodiax, kreechank, marrowhead, minefolk, rattlestake, validape.

### Damage per AP, learnable typed hits, mid board, neutral

Expected hit at roll 0.925, crit 6.25% × 1.5, accuracy as a chance, expected hits. No chemistry.

| Slice | n | Median damage per AP |
| --- | ---: | ---: |
| AP 1 | 1 | 25.53 |
| AP 2 | 20 | 20.08 |
| AP 3 | 8 | 14.61 |
| AP 4 | 3 | 18.36 |
| Common | 12 | 17.63 |
| Epic | 2 | 20.49 |
| Legendary | 5 | 27.11 |
| Rare | 8 | 23.75 |
| Uncommon | 5 | 18.38 |

### Every AP gain, refund, drain, and denial source on a move row

Operational means the opcode exists on `UtilityEffectExecutor` or a named resolver method, not that an AI will press it. Empty utility cells are called out. Pool membership is this snapshot's `SpeciesMovePools.csv`.

| Move | Type | Rarity | AP | What it does to AP | Learned by |
| --- | --- | --- | ---: | --- | --- |
| `immutable_ledger` | Block | Legendary | 0 | AP mentioned in text, utility cell empty | blockwyrm |
| `rallying_slam` | Block | Epic | 2 | GainAP 1 | no pool |
| `mev_extract` | Bot | Rare | 2 | MEVExtracted | no pool |
| `multi_thread_shot` | Bot | Uncommon | 2 | GainAP 1 | kitsauto |
| `packet_skim` | Bot | Common | 1 | DrainAP 1 | no pool |
| `thread_lock` | Bot | Legendary | 2 | ThreadLock | no pool |
| `flame_charge` | Burned | Epic | 2 | GainAP 1 | no pool |
| `risk_marker` | Compressed | Rare | 1 | NextMoveAPSurcharge 1 | no pool |
| `streamlined_flow` | Compressed | Legendary | 0 | AP discount while HP high | humpacked |
| `memory_leak` | Encrypted | Legendary | 2 | Window -2 next turn start | keyper |
| `verification_lock` | Encrypted | Epic | 1 | NextMoveAPSurcharge 1 | no pool |
| `conductive_counter` | Forked | Legendary | 0 | AP mentioned in text, utility cell empty | no pool |
| `voltage_rush` | Forked | Mythic | 1 | NextMoveAPSurcharge 1 | no pool |
| `ap_siphon` | Gas | Rare | 3 | DrainAP 1 | no pool |
| `fee_collector` | Gas | Rare | 0 | AP mentioned in text, utility cell empty | no pool |
| `fuel_surge` | Gas | Mythic | 0 | GainAP 3 | no pool |
| `transaction_tax` | Gas | Epic | 1 | StealAP 1 | deghoul |
| `volatile_shot` | Gas | Uncommon | 4 | NextMoveAPSurcharge 1 | balloom, deghoul |
| `data_scramble` | Glitched | Mythic | 1 | GainAP 2 | no pool |
| `glitch_feedback` | Glitched | Epic | 1 | NextMoveAPSurcharge 1 | no pool |
| `all_in` | Meme | Mythic | 4 | DrainAP 10 | no pool |
| `double_or_nothing` | Meme | Mythic | 0 | AP mentioned in text, utility cell empty | no pool |
| `meme_momentum` | Meme | Mythic | 0 | AP mentioned in text, utility cell empty | no pool |
| `uplink` | Node | Uncommon | 0 | AP mentioned in text, utility cell empty | validape |
| `ap_boost` | None | Epic | 0 | GainAP 2 | no pool |
| `ap_drain` | None | Uncommon | 2 | GainAP 1; DrainAP 1 | no pool |
| `defensive_reflex` | None | Legendary | 0 | DrainAP 1 | no pool |
| `desperation_surge` | None | Epic | 0 | GainAP 1 | no pool |
| `low_ap_burst` | None | Rare | 0 | AP mentioned in text, utility cell empty | no pool |
| `low_ap_surge` | None | Rare | 0 | AP mentioned in text, utility cell empty | no pool |
| `on_crit_bonus` | None | Rare | 0 | AP mentioned in text, utility cell empty | no pool |
| `precision_focus` | None | Rare | 0 | AP mentioned in text, utility cell empty | no pool |
| `turn_start_ap_gain` | None | Epic | 0 | GainAP 1 | no pool |
| `shattered_armor` | Shard | Rare | 0 | AP mentioned in text, utility cell empty | no pool |
| `ap_reserve` | Staked | Legendary | 0 | BankAPUntilNextTurn | rattlestake |
| `bean_sip` | Staked | Epic | 1 | GainAP 1 | cofi_lootwak |
| `interest_strike` | Staked | Epic | 2 | GainAP 1 | no pool |
| `stake_refund` | Staked | Epic | 0 | GainAP 1 | no pool |

Hardcoded, so they are operational even with an empty utility cell:

- `immutable_ledger` grants +1 AP on the first hit the holder takes each turn, and that hit is cut 20%. Learned by Blockwyrm. [AP-LEDGER-EMPTY-UTIL]
- `uplink` grants +1 AP to an ally this Chainling just buffed, once per ally per turn. Learned by Validape. [AP-UPLINK-HARDCODED]
- Modifier section 3.1 (Spare Change, Rebate, Full Refund) refunds 1 AP on a roll. `CheckAPRefund` is the resolver path. It is a stamp, not a move.
- Chemistry, live: Gas applies Taxed (next move +1). Compressed applies Discount (next move −1, not a recharge move). Bot applies Drained (next regen −1). Node and Mined apply Pumped (+1 AP at the end step). [AP-SIG-GAS] [AP-SIG-COMPRESSED] [AP-SIG-BOT] [AP-SIG-NODE] [AP-SIG-MINED] [AP-PUMPED-EOT]
- `precision_focus` still describes a miss refund and ships an empty utility cell. It is not operational. [AP-FOCUS-EMPTY]
- Narration covers AP gained, AP refunded, and the blocked-gain line. The HUD draws up to 10 pips. [AP-NARR-GAIN] [AP-NARR-BLOCK] [AP-HUD-PIPS]

`Statuses.csv` still describes Drained as an end-step −1 for 3 turns. The clock does not do that. The card and the code disagree. [AP-DRAINED-CATALOG-STALE]

## (d) Measurement

### When the best damage line is payable

"Best" is the pool hit with the highest expected damage into the median body of that band. "Pass" means they spend nothing until it is affordable. "Greedy never" means a body that spends its cheapest chip whenever it can never holds enough AP for that best hit inside 8 turns. That is the Aggressive calendar.

| Band | Rule | Median turn the best hit is payable if they pass | Payable on turn 2 or earlier | Greedy chip never pays it |
| --- | --- | ---: | ---: | ---: |
| mid | current | 2 | 17 of 17 | 9 of 17 |
| mid | income1 | 3 | 8 of 17 | 12 of 17 |
| mid | heavy1 | 2 | 13 of 17 | 9 of 17 |
| mid | open1 | 2 | 13 of 17 | 4 of 17 |
| late | current | 2 | 17 of 17 | 9 of 17 |
| late | income1 | 3 | 8 of 17 | 12 of 17 |
| late | heavy1 | 2 | 13 of 17 | 9 of 17 |
| late | open1 | 2 | 13 of 17 | 4 of 17 |

Under current income, a pass pays almost every best hit on turn 2, because the best hit is usually 2 or 3 AP and turn 2 opens at 4. `income1` pushes that pass out. `heavy1` only moves the hits that already cost 3 or more. `open1` makes turn 1 a 1 AP window, so a 2 AP best hit waits until turn 2 and a 3 AP best hit still fits on turn 2 (1 + 2 = 3).

The greedy column is the important one. A 2 AP chip spends the regen every turn, so a 3 AP or 4 AP move stays unaffordable for as long as the chip is legal. Slowing income is the change that makes the greedy body actually touch its heavy. It does that by taking the chip away, not by making the heavy better.

### Denial calendars, current income

Action AP at the moment the victim would act. The denier is faster, so Tax and Skim resolve before the victim. Leak is armed on turn 1 and fires after regen from turn 2. Drained is applied on turn 1 and cuts later regens. Eight turns. A hammer of 3 is legal when the window is 3 or more. A hammer of 4 needs 4.

| Pressure | Pass, action AP | Spend 2 whenever able |
| --- | --- | --- |
| None | 2, 4, 6, 8, 10, 10, 10, 10 | 2, 2, 2, 2, 2, 2, 2, 2 |
| Drained, reapplied | 2, 3, 4, 5, 6, 7, 8, 9 | 2, 1, 2, 1, 2, 1, 2, 1 |
| Tax or Skim, 1 | 1, 2, 3, 4, 5, 6, 7, 8 | 1, 2, 1, 2, 1, 2, 1, 2 |
| Memory Leak, −2 after regen | 2, 2, 2, 2, 2, 2, 2, 2 | 2, 0, 0, 0, 0, 0, 0, 0 |

Leak is the lock: the pass column stays at 2, so a 3 AP move never becomes legal, and the spend-2 column falls to 0 after the first chip. Tax or Skim, alone, does not hold the bar at 0. On a passer the window steps 1, 2, 3, so a 3 AP move is one turn later than the unpressured pass (turn 2 at 4). Drained on a passer still climbs. Drained on a body that spends 2 makes the next regen 1, so the chip is legal every other turn. That delay is already what Bot's chemistry does on an advantage hit. It is not a lock.

### Scripted 1v1, denial on versus riders stripped

Same damage and the same 1.2, with the status body removed in the "off" column. First-KO turn. A blank means the fight hit 12 with no KO. Policy `deny` leads with Leak or Tax when that move is in the kit.

| Pair | Band | HP | Riders on, A attacks / B attacks | Riders off, A attacks / B attacks |
| --- | --- | --- | --- | --- |
| blockwyrm (greedy) vs cinislug (greedy) | mid | live | 2 / 2 | 2 / 2 |
| blockwyrm (greedy) vs cinislug (greedy) | mid | taper | 3 / 3 | 3 / 3 |
| deghoul+kitsauto vs validape+gilarime | mid | live | 2 / no KO by 12 | 2 / no KO by 12 |
| gilarime (greedy) vs crackett (greedy) | mid | live | 2 / 2 | 2 / 2 |
| gilarime (greedy) vs crackett (greedy) | mid | taper | 3 / 3 | 3 / 3 |
| keyper+kitsauto vs validape+gilarime | mid | live | 2 / no KO by 12 | 2 / no KO by 12 |
| kodiax (greedy) vs keyper (greedy) | mid | live | 2 / 2 | 2 / 2 |
| kodiax (greedy) vs keyper (greedy) | mid | taper | 2 / 2 | 2 / 2 |
| validape (bank) vs deghoul (deny) | mid | live | 6 / 6 | 6 / 6 |
| validape (bank) vs deghoul (deny) | mid | taper | 6 / 6 | 6 / 6 |
| validape (bank) vs keyper (deny) | mid | live | no KO by 12 / no KO by 12 | no KO by 12 / no KO by 12 |
| validape (bank) vs keyper (deny) | mid | taper | no KO by 12 / no KO by 12 | no KO by 12 / no KO by 12 |
| validape (bank) vs kitsauto (greedy) | mid | live | 4 / 4 | 4 / 4 |
| validape (bank) vs kitsauto (greedy) | mid | taper | 5 / 5 | 5 / 5 |
| validape (greedy) vs kitsauto (greedy) | mid | live | 4 / 4 | 4 / 4 |
| validape (greedy) vs kitsauto (greedy) | mid | taper | 5 / 5 | 5 / 5 |

"No KO by 12" means the fight was still going at the cap. The first number is side A moving first in the seat list. The second number is the same pair with the seats swapped, and it is "no KO by 12" on a 2v2 row because that row was only run in one direction. Riders off keeps the 1.2 and drops the status body. A Leak click is a move, not a rider, so turning riders off does not stop Keyper from spending the turn on Leak. Compare the Leak row with the chip row, not the riders-off column, to see what the button costs.

### The grid

272 ordered 1v1 pairs of the 17 playable species. 22 bounded 2v2 team pairs (a rotation plus five scripted teams), no bench, focus the lowest HP foe. Greedy picks the highest expected damaging move it can pay. Bank passes for one turn when a move it can pay next turn deals at least 1.25× that, and it will spend a 0 AP setup if the kit has one. Signature is the live chart. Legacy replays the matrix asset's old status on the same advantage cell, with current effect bodies. That column is a counterfactual. The engine cannot select it.

Stall flag: median over 7, or at least 20% of fights still going past 7. Two-turn flag: at least half the fights KO by turn 2. First-mover flag: the faster side scores the first KO on at least 80% of speed-edged fights, and the cell is also a two-turn cell.

#### Greedy

| Format | Band | AP rule | HP | Chemistry | Policy | Median | By turn 2 | Past 7 | Faster side KO | Flags |
| --- | --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| 1v1 | mid | current | live | signature | greedy | 3.0 | 48.5% | 0.0% | 46.7% |  |
| 1v1 | mid | current | live | legacy | greedy | 3.0 | 46.3% | 0.7% | 46.7% |  |
| 1v1 | mid | current | taper | signature | greedy | 3.0 | 32.4% | 0.7% | 45.2% |  |
| 1v1 | mid | current | taper | legacy | greedy | 3.0 | 29.4% | 1.5% | 47.4% |  |
| 1v1 | mid | income1 | live | signature | greedy | 4.0 | 5.1% | 11.8% | 42.2% |  |
| 1v1 | mid | income1 | live | legacy | greedy | 5.0 | 2.9% | 12.5% | 43.3% |  |
| 1v1 | mid | income1 | taper | signature | greedy | 6.0 | 0.7% | 26.5% | 42.4% | stall |
| 1v1 | mid | income1 | taper | legacy | greedy | 6.0 | 0.7% | 30.1% | 45.5% | stall |
| 1v1 | mid | heavy1 | live | signature | greedy | 3.0 | 44.1% | 0.0% | 48.1% |  |
| 1v1 | mid | heavy1 | live | legacy | greedy | 3.0 | 41.9% | 0.7% | 46.7% |  |
| 1v1 | mid | heavy1 | taper | signature | greedy | 3.0 | 28.7% | 1.5% | 46.7% |  |
| 1v1 | mid | heavy1 | taper | legacy | greedy | 3.0 | 25.7% | 2.2% | 47.4% |  |
| 1v1 | mid | open1 | live | signature | greedy | 3.0 | 16.9% | 0.0% | 45.9% |  |
| 1v1 | mid | open1 | live | legacy | greedy | 3.0 | 13.2% | 0.7% | 48.1% |  |
| 1v1 | mid | open1 | taper | signature | greedy | 4.0 | 6.6% | 0.7% | 45.9% |  |
| 1v1 | mid | open1 | taper | legacy | greedy | 4.0 | 4.4% | 1.5% | 47.4% |  |
| 1v1 | late | current | live | signature | greedy | 3.0 | 32.4% | 0.0% | 45.2% |  |
| 1v1 | late | current | live | legacy | greedy | 3.0 | 27.9% | 0.7% | 44.4% |  |
| 1v1 | late | current | taper | signature | greedy | 4.0 | 13.2% | 2.2% | 43.0% |  |
| 1v1 | late | current | taper | legacy | greedy | 4.0 | 9.6% | 3.7% | 45.2% |  |
| 1v1 | late | income1 | live | signature | greedy | 6.0 | 1.5% | 25.7% | 42.9% | stall |
| 1v1 | late | income1 | live | legacy | greedy | 6.0 | 0.7% | 28.7% | 44.0% | stall |
| 1v1 | late | income1 | taper | signature | greedy | 7.0 | 0.0% | 45.6% | 37.8% | stall |
| 1v1 | late | income1 | taper | legacy | greedy | 8.0 | 0.0% | 53.7% | 40.9% | stall |
| 1v1 | late | heavy1 | live | signature | greedy | 3.0 | 29.4% | 0.7% | 46.7% |  |
| 1v1 | late | heavy1 | live | legacy | greedy | 3.0 | 25.7% | 1.5% | 45.2% |  |
| 1v1 | late | heavy1 | taper | signature | greedy | 4.0 | 13.2% | 2.9% | 43.7% |  |
| 1v1 | late | heavy1 | taper | legacy | greedy | 4.0 | 9.6% | 4.4% | 45.2% |  |
| 1v1 | late | open1 | live | signature | greedy | 4.0 | 7.3% | 0.7% | 46.7% |  |
| 1v1 | late | open1 | live | legacy | greedy | 4.0 | 4.4% | 1.5% | 47.4% |  |
| 1v1 | late | open1 | taper | signature | greedy | 4.5 | 4.4% | 2.2% | 44.4% |  |
| 1v1 | late | open1 | taper | legacy | greedy | 5.0 | 2.9% | 4.4% | 45.9% |  |
| 2v2 | mid | current | live | signature | greedy | 1.0 | 100.0% | 0.0% | 57.1% | two-turn |
| 2v2 | mid | current | live | legacy | greedy | 1.0 | 100.0% | 0.0% | 52.4% | two-turn |
| 2v2 | mid | current | taper | signature | greedy | 2.0 | 95.5% | 0.0% | 42.9% | two-turn |
| 2v2 | mid | current | taper | legacy | greedy | 2.0 | 90.9% | 0.0% | 47.6% | two-turn |
| 2v2 | mid | income1 | live | signature | greedy | 2.5 | 50.0% | 0.0% | 52.4% | two-turn |
| 2v2 | mid | income1 | live | legacy | greedy | 2.0 | 59.1% | 0.0% | 52.4% | two-turn |
| 2v2 | mid | income1 | taper | signature | greedy | 3.5 | 31.8% | 0.0% | 38.1% |  |
| 2v2 | mid | income1 | taper | legacy | greedy | 4.0 | 22.7% | 0.0% | 38.1% |  |
| 2v2 | mid | heavy1 | live | signature | greedy | 1.5 | 100.0% | 0.0% | 57.1% | two-turn |
| 2v2 | mid | heavy1 | live | legacy | greedy | 1.0 | 100.0% | 0.0% | 52.4% | two-turn |
| 2v2 | mid | heavy1 | taper | signature | greedy | 2.0 | 90.9% | 0.0% | 47.6% | two-turn |
| 2v2 | mid | heavy1 | taper | legacy | greedy | 2.0 | 86.4% | 0.0% | 52.4% | two-turn |
| 2v2 | mid | open1 | live | signature | greedy | 2.0 | 90.9% | 0.0% | 52.4% | two-turn |
| 2v2 | mid | open1 | live | legacy | greedy | 2.0 | 86.4% | 0.0% | 52.4% | two-turn |
| 2v2 | mid | open1 | taper | signature | greedy | 2.0 | 59.1% | 0.0% | 33.3% | two-turn |
| 2v2 | mid | open1 | taper | legacy | greedy | 2.0 | 54.5% | 0.0% | 28.6% | two-turn |
| 2v2 | late | current | live | signature | greedy | 2.0 | 95.5% | 0.0% | 42.9% | two-turn |
| 2v2 | late | current | live | legacy | greedy | 2.0 | 95.5% | 0.0% | 42.9% | two-turn |
| 2v2 | late | current | taper | signature | greedy | 2.0 | 81.8% | 0.0% | 47.6% | two-turn |
| 2v2 | late | current | taper | legacy | greedy | 2.0 | 81.8% | 0.0% | 42.9% | two-turn |
| 2v2 | late | income1 | live | signature | greedy | 3.0 | 31.8% | 0.0% | 38.1% |  |
| 2v2 | late | income1 | live | legacy | greedy | 4.0 | 22.7% | 0.0% | 38.1% |  |
| 2v2 | late | income1 | taper | signature | greedy | 4.0 | 18.2% | 0.0% | 42.9% |  |
| 2v2 | late | income1 | taper | legacy | greedy | 4.0 | 13.6% | 4.5% | 33.3% |  |
| 2v2 | late | heavy1 | live | signature | greedy | 2.0 | 95.5% | 0.0% | 42.9% | two-turn |
| 2v2 | late | heavy1 | live | legacy | greedy | 2.0 | 95.5% | 0.0% | 42.9% | two-turn |
| 2v2 | late | heavy1 | taper | signature | greedy | 2.0 | 77.3% | 0.0% | 47.6% | two-turn |
| 2v2 | late | heavy1 | taper | legacy | greedy | 2.0 | 77.3% | 0.0% | 42.9% | two-turn |
| 2v2 | late | open1 | live | signature | greedy | 2.0 | 63.6% | 0.0% | 33.3% | two-turn |
| 2v2 | late | open1 | live | legacy | greedy | 2.0 | 59.1% | 0.0% | 33.3% | two-turn |
| 2v2 | late | open1 | taper | signature | greedy | 3.0 | 22.7% | 0.0% | 38.1% |  |
| 2v2 | late | open1 | taper | legacy | greedy | 3.0 | 18.2% | 0.0% | 38.1% |  |

#### Bank, signature only

| Format | Band | AP rule | HP | Chemistry | Policy | Median | By turn 2 | Past 7 | Faster side KO | Flags |
| --- | --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| 1v1 | mid | current | live | signature | bank | 3.0 | 42.6% | 0.0% | 51.1% |  |
| 1v1 | mid | current | taper | signature | bank | 3.0 | 27.6% | 0.7% | 48.9% |  |
| 1v1 | mid | income1 | live | signature | bank | 5.0 | 8.1% | 7.3% | 48.9% |  |
| 1v1 | mid | income1 | taper | signature | bank | 6.0 | 2.2% | 24.3% | 43.7% | stall |
| 1v1 | mid | heavy1 | live | signature | bank | 3.0 | 36.8% | 0.0% | 50.4% |  |
| 1v1 | mid | heavy1 | taper | signature | bank | 4.0 | 25.0% | 2.9% | 51.1% |  |
| 1v1 | mid | open1 | live | signature | bank | 3.5 | 13.2% | 0.0% | 51.1% |  |
| 1v1 | mid | open1 | taper | signature | bank | 4.0 | 2.9% | 0.7% | 45.9% |  |
| 1v1 | late | current | live | signature | bank | 3.0 | 27.6% | 0.0% | 48.9% |  |
| 1v1 | late | current | taper | signature | bank | 4.0 | 13.2% | 2.9% | 48.9% |  |
| 1v1 | late | income1 | live | signature | bank | 6.0 | 2.9% | 23.5% | 45.2% | stall |
| 1v1 | late | income1 | taper | signature | bank | 6.5 | 0.0% | 47.1% | 44.4% | stall |
| 1v1 | late | heavy1 | live | signature | bank | 4.0 | 25.0% | 1.5% | 51.8% |  |
| 1v1 | late | heavy1 | taper | signature | bank | 4.0 | 13.2% | 5.9% | 48.1% |  |
| 1v1 | late | open1 | live | signature | bank | 4.0 | 3.7% | 0.7% | 45.9% |  |
| 1v1 | late | open1 | taper | signature | bank | 5.0 | 0.0% | 5.1% | 48.1% |  |
| 2v2 | mid | current | live | signature | bank | 2.0 | 100.0% | 0.0% | 66.7% | two-turn |
| 2v2 | mid | current | taper | signature | bank | 2.0 | 86.4% | 0.0% | 61.9% | two-turn |
| 2v2 | mid | income1 | live | signature | bank | 3.0 | 45.5% | 0.0% | 47.6% |  |
| 2v2 | mid | income1 | taper | signature | bank | 3.0 | 27.3% | 0.0% | 33.3% |  |
| 2v2 | mid | heavy1 | live | signature | bank | 2.0 | 100.0% | 0.0% | 66.7% | two-turn |
| 2v2 | mid | heavy1 | taper | signature | bank | 2.0 | 90.9% | 0.0% | 61.9% | two-turn |
| 2v2 | mid | open1 | live | signature | bank | 2.0 | 81.8% | 0.0% | 42.9% | two-turn |
| 2v2 | mid | open1 | taper | signature | bank | 2.0 | 59.1% | 0.0% | 38.1% | two-turn |
| 2v2 | late | current | live | signature | bank | 2.0 | 90.9% | 0.0% | 57.1% | two-turn |
| 2v2 | late | current | taper | signature | bank | 2.0 | 54.5% | 0.0% | 61.9% | two-turn |
| 2v2 | late | income1 | live | signature | bank | 3.0 | 31.8% | 0.0% | 33.3% |  |
| 2v2 | late | income1 | taper | signature | bank | 4.0 | 13.6% | 0.0% | 47.6% |  |
| 2v2 | late | heavy1 | live | signature | bank | 2.0 | 90.9% | 0.0% | 61.9% | two-turn |
| 2v2 | late | heavy1 | taper | signature | bank | 2.0 | 54.5% | 0.0% | 71.4% | two-turn |
| 2v2 | late | open1 | live | signature | bank | 2.0 | 63.6% | 0.0% | 33.3% | two-turn |
| 2v2 | late | open1 | taper | signature | bank | 3.0 | 13.6% | 0.0% | 47.6% |  |

Cells the flags marked:

- 1v1 mid|income1|taper|signature|greedy median 6.0 over7 26.5%
- 1v1 mid|income1|taper|signature|bank median 6.0 over7 24.3%
- 1v1 mid|income1|taper|legacy|greedy median 6.0 over7 30.1%
- 1v1 mid|income1|taper|legacy|bank median 6.0 over7 26.5%
- 1v1 late|income1|live|signature|greedy median 6.0 over7 25.7%
- 1v1 late|income1|live|signature|bank median 6.0 over7 23.5%
- 1v1 late|income1|live|legacy|greedy median 6.0 over7 28.7%
- 1v1 late|income1|live|legacy|bank median 6.0 over7 24.3%
- 1v1 late|income1|taper|signature|greedy median 7.0 over7 45.6%
- 1v1 late|income1|taper|signature|bank median 6.5 over7 47.1%
- 1v1 late|income1|taper|legacy|greedy median 8.0 over7 53.7%
- 1v1 late|income1|taper|legacy|bank median 8.0 over7 51.5%

Current-rule greedy cells that are still two-turn fights:

- 2v2 mid|current|live|signature|greedy by2 100.0%
- 2v2 mid|current|live|legacy|greedy by2 100.0%
- 2v2 mid|current|taper|signature|greedy by2 95.5%
- 2v2 mid|current|taper|legacy|greedy by2 90.9%
- 2v2 late|current|live|signature|greedy by2 95.5%
- 2v2 late|current|live|legacy|greedy by2 95.5%
- 2v2 late|current|taper|signature|greedy by2 81.8%
- 2v2 late|current|taper|legacy|greedy by2 81.8%

Wall subset, mid, current AP, signature. The defender is one of the species that actually learns a wall (blockwyrm, cinislug, gilarime, humpacked, rattlestake), and the attacker is every other playable species. `greedy` is the same pairs with no wall click. `wall` spends the first legal turn on the wall, then greeds. This is a soak of those tanks, not the full 2v2 grid.

| HP | Defender policy | Median | By turn 2 | Past 7 |
| --- | --- | ---: | ---: | ---: |
| live | greedy | 3.0 | 31.2% | 0.0% |
| live | opens with the wall | 4.0 | 8.8% | 6.2% |
| taper | greedy | 4.0 | 13.8% | 2.5% |
| taper | opens with the wall | 5.0 | 2.5% | 15.0% |

Matrix cells in the asset: 57. Cells with Meme as the attacker: 0. The signature function returns no reaction for Meme, so those cells do not gain a status. Meme stays the type with no chemistry package. [AP-MEME-NO-SIG]

## (e) AI

The wild and ranked brain is Aggressive. It passes only when the slot is empty or no legal move scored above zero. A damaging move scores damage per AP, plus a KO bonus, plus the chemistry preview that was added on the action. A non-damaging move scores 0.1. There is no "pass so the heavy is legal next turn" branch. [AP-AGG-NO-BANK] [AP-AGG-01]

`AIHelpers.ShouldBankForGreaterBlock` is the only bank, and Defensive and Utility call it. It passes only for a block above 50% mitigation that costs more than 2 AP and is not yet affordable. Ember Wall is 50% and 2 AP, so the gate skips it. Blockade is 60% and 3 AP, so the gate can pass, and the next click is then whatever else scored higher. Walls v3 already measured that the CPU does not cast these. [AP-BANK-BLOCK-ONLY]

Utility, which is the boss personality, scores a utility or support move at a flat 30 before it reads the opcode. Transaction Tax, AP Reserve, and a real chip land in that bucket for the category, not for the AP they move. The AI v3 proposal to score `GainAP`, `StealAP`, `DrainAP`, and `BankAPUntilNextTurn` as the AP they actually change is the right fix. This round does not add a second scorer.

What that means for tempo: the enemy does not bank, and it does not deny, unless the denial is a rider on a damaging move (Drained on a Bot advantage hit) or the personality is Utility and the category bonus happens to pick Tax. A proposal that only makes 4 AP moves come out later will not change a wild fight. The body is clicking the 2 AP move.

## (f) Bot

Bot is the AP-denial type on the type profile, and the starter triangle is still Node beats Frozen, Frozen beats Bot, Bot beats Node. The learned kit does not say denial.

Kitsauto learns `fox_feint` (Epic signature, once per battle, a dodge window), `blade_flurry` (Common, 2 AP, three hits of 12), `multi_thread_shot` (a small chance to gain 1 AP per hit), `script_loop`, and `refined_striker`. No drain, no steal, no Thread Lock. [AP-KITS-NO-DRAIN]

The denial Bot actually delivers in a fight is Drained, from the signature chart, on an advantage. It cuts the next regen by 1. Maintained, a 2 AP victim acts every other turn. That is fair, readable, and typed: you see the Drained pip, and you can spend a 1 AP move on the short turn. It is not a lock. It also only happens into the types Bot beats. Into a resist, Bot is just a fast multi-hit.

The tools that would lock are elsewhere, and two of them are signatures of other types:

- Memory Leak, Encrypted, Keyper, −2 after regen, every turn, plus a permanent Speed +2 on the user. No recharge. This is the lock. [AP-LEAK]
- Transaction Tax, Gas, Deghoul, steals 1. Same removal as Packet Skim, and Deghoul keeps the point. [AP-TAX-STEAL]
- Packet Skim, Thread Lock, MEV Extract, AP Drain, and AP Siphon are real cards with real opcodes and no pool. [AP-SKIM-UNPOOLED] [AP-THREAD-UNPOOLED] [AP-MEV-UNPOOLED]

That split fails the type rule. Bot should be the denial you can read. Encrypted and Gas should be the smaller, rarer versions, not the lock and the refund.

Counterplay that exists today: a 1 AP move still fits under Drained; a swap copies the slot AP and does not cost AP, so it does not escape a leak that will be recast; cleanse does not remove a chemistry Drained; Thread Lock is the hard version and nobody learns it, so there is no lockout loop in a learned Bot kit. The lockout loop that does exist is Keyper clicking Leak.

## (g) PROPOSALS

Ranked. None of these is a decision. Learn-pool rarity tiers stay a hard constraint. Starters keep a unique top-rarity signature. Wild pools stay three at the body tier or lower, one at that tier or one step up, and a signature that is strictly the highest. No new move ids. Build out cards that already exist.

1. **PROPOSAL. Do not change start AP, income, or the cap in this package.** Leave them at 0 / +2 / 10. `heavy1` does not lengthen the greedy fight. `income1` lengthens it by delaying the chip and is the cell that walks into stall once the taper is also on (late 1v1 median 7.0). `open1` is the only income edit that aims at turn 1 without taxing later turns, and it still makes turn 1 a poke turn. Hold it until Cronus says the taper was not enough. Do not ship `open1` and the full taper together without looking at Blockwyrm.

2. **PROPOSAL. The survivability package is the HP taper, not an AP retune, and not a wall percent.** Prefer the half taper the walls round already asked for if the full +36% to +28% feels long on Blockwyrm in Cronus's own play. This sim's full taper keeps the mid 1v1 greedy median at 3.0 and cuts the two-turn share from 48.5% to 32.4%. Late 1v1 moves to 4.0. Mid 2v2 in the sample moves from 1.0 to 2.0 and 95.5% are still over by turn 2. Walls stay at their current numbers. Opening a wall and also taking the full taper is the long cell on the tank subset (median 5.0, 15.0% past 7). Bosses stay out of the taper. Cofi's 168 does not move.

3. **PROPOSAL. Memory Leak gains a recharge of 1 (the card's "next turn" is one skipped recast).** Power stays 0, cost stays 2, the Speed +2 stays, the −2 stays. Rarity stays Legendary, and it stays Keyper's signature, so the pool band does not change. A passer who spends the open turn can pay a 3. A body that spends the open turn on a chip does not get the hammer, which is the fair version the denial round already described. Do not cut the −2 to −1 in the same change. One lever.

4. **PROPOSAL. Transaction Tax drains 1 and does not grant it.** Cost stays 1, rarity stays Epic, Deghoul stays the signature. The victim's calendar matches Skim. Deghoul stops banking a heavy off the same click that denied one. This is the cost-curve proposal, and it is still open. It does not add damage.

5. **PROPOSAL. Put `packet_skim` back on Kitsauto in place of `refined_striker`.** Skim is Bot, Common, 1 AP, drain 1, and the opcode already runs. Kitsauto is a starter, so the 3+1 wild band does not apply. Fox Feint stays the only Epic, so the unique-top rule holds. The other three stay. This is a membership change that obeys the starter rule, and it builds a card that already exists instead of inventing a tap. Do not also add Thread Lock or MEV Extract. Those are the lock and the unpooled end-step, and either one would fight Fox Feint for the top rarity or sit a second denial on the same starter. Script Loop's text can stay. Skim is the button that says denial.

6. **PROPOSAL. Do not drop Bulwark Blow to 2 AP in this package.** The cost-curve round wanted that because the move is under its rarity rate. It is also the change that gives Blockwyrm a turn-1 hit. That shortens the tank mirror this package is trying to leave alone. Leave it at 3 AP, power 50, Epic. If it is retuned later, retune it in a curve pass, not in the survivability pass.

7. **PROPOSAL. Do not add the four power-34 typed commons in this package.** They would be a legal common-for-common swap on four kits, and they would also be a harder turn-1 button than the typeless chip those kits press now. That is the opposite of a longer fight. Cryo Ray's Speed −2 becoming certain does not change the damage and does not change the AP calendar. It can ride along with a later Frozen pass. It is not a tempo lever. Gas War's surcharge stays, because RV2-D3 already kept it. Do not cut Gas War to 2 AP. That puts 72 power on turn 1.

8. **PROPOSAL. Leave the empty AP cards empty of new mechanics.** `precision_focus` can gain the miss-refund it already describes (refund 1 on a miss, no new status). That is a build-out, it is self-only, and it is not in a pool, so it does not need a pool edit. Do not give it a denial. Do not invent shielded AP, a second cap, or a new named status.

9. **PROPOSAL. Fix the Drained card so it matches the clock.** The status row should say the next regen is 1 lower, once, not "−1 at end of turn" for 3 turns. No mechanical change. The live clock is the one the sim used.

Combined package, in one sentence: keep +2, ship a taper (half if the full one stalls the tank), put one skipped turn on Memory Leak, make Tax a drain, and give Kitsauto Packet Skim back. Leave walls, heavy costs, and income alone. That lengthens the chip fight by about the taper's one turn, removes the lock, and makes Bot's denial a button you can read, without a second clock.

## (h) Implementation handoff

Paste-ready. The implementer does not commit or push. CRLF line endings on edited text files. Do not edit `Docs/GameTheory/`, `AgentScripts/`, or `Supabase/supabase/.temp/`. Re-export `gameplay-manifest.json` once, after the CSV and asset edits, not after each row.

**Phase 1, data only, no engine.** Edit `Docs/Specs/Combat/Data/Moves.csv` and `Docs/Specs/Combat/Data/SpeciesMovePools.csv`, then reimport.

- `memory_leak`: set `RechargeTurns` from 0 to 2 so the player-facing skip is 1. Leave AP 2, the window `ArmUtilityWindow:OwnerTurnStart:1:1:-2`, and the self Speed +2. Description says the foe loses 2 AP next turn and this move cannot be used again next turn.
- `transaction_tax`: replace `StealAP:1:100%:SingleEnemy:transaction_tax` with `DrainAP:1:100%:SingleEnemy:transaction_tax`. Cost stays 1. Description says it cuts 1 AP and does not give it to the user.
- Kitsauto's pool: replace `refined_striker` with `packet_skim` in the learnable list. Flagship stays `fox_feint`. Do not add `thread_lock` or `mev_extract`.
- `precision_focus`: add the utility the description already states, a 1 AP refund on a miss, using the existing refund hook. No new status id.
- `Statuses.csv` Drained: effect summary becomes "Next regen is reduced by 1." Leave the status id. Do not change Duration in a way that fights `StatusClock.IsTurnStartRegenCut`.

Acceptance, asserted, not described:

- Memory Leak's imported recharge is 2, and a cast on turn 1 cannot be selected on turn 2.
- Transaction Tax moves 1 AP off the target and the user's AP does not rise from that effect.
- Kitsauto's pool contains `packet_skim` and does not contain `refined_striker`. Fox Feint is the unique highest rarity in that pool.
- A Bot advantage hit still applies Drained, and the next turn-start regen is `apPerTurn - 1`.
- Start AP is 0, `apPerTurn` is 2, `apCap` is 10. This phase does not touch `CombatResolverConfig_Default.asset`.

**Phase 2, only if Cronus picks a taper.** Species base HP, bosses excluded, Ghost excluded. The full taper is `round(hp * (1 + p))` with p from 0.36 at HP 102 to 0.28 at HP 168. The half taper is half those percents. One formula, not a hand-typed per-species list. Reimport species. Do not edit Cofi. Do not edit wall percents in the same phase.

Acceptance: Keyper's base HP is the tapered value and Blockwyrm's is the tapered value. Cofi stays 168. A mid-board Rare 2 AP into the median body takes one more turn than the pre-taper soak, and a fight that was already past 7 does not gain a second extra turn from a wall percent change, because no wall percent changed.

**Phase 3, export.** Reimport moves, pools, statuses, and species. Regenerate the gameplay manifest once. Run the AP ladder tests, the chemistry streamline tests, and a pool-rule test that fails if a wild pool breaks 3+1+strict signature or a starter has two moves at the top rarity.

Do not do these in this handoff: income changes, cap changes, Bulwark Blow's AP, new move ids, Thread Lock on a pool, wall percent edits, Prime and Surge.

## (i) Backlog

Sequenced against the handoffs that already exist. All of these are **PROPOSAL**.

1. Signature-live follow-through that is already in the engine stays put. Do not reopen overrides. The remaining chemistry text bug is the Drained card (proposal 9), and it is a one-line status copy fix in phase 1.
2. HP survivability taper, phase 2 here, after Cronus picks full or half. Walls v3 asked for the half taper beside unchanged walls. This round agrees that walls do not move the clock and that the taper does. Do not merge a wall-percent pass into it.
3. This round's denial fixes (Leak recharge, Tax drain, Skim on Kitsauto) can land in phase 1 before the taper, because they do not change damage and they do not depend on the HP numbers.
4. Cost-curve v3's Bulwark Blow cut and the four power-34 taps wait. They shorten the turn-1 click. Cryo Ray's certain slow can wait with them. Gas War's surcharge stays decided.
5. Burst ceiling's damage-ratio proposal is a different lever. It is not required for this package. If it lands, re-measure the taper, because both add turns and together they are the stall risk.
6. AI v3's payload scorer stays its own pass. After phase 1, Utility will still over-score Tax unless that scorer lands, but Tax will at least be a drain, so the mistaken click removes 1 instead of removing 1 and granting 1. Do not block phase 1 on the AI rewrite. Aggressive will not press Skim until a denial score exists. That is acceptable: the chemistry Drained still fires, and the button is there for the player and for a later scorer.
7. Empty-move build-out from the walls round (the breaker text on three catalog moves) does not interact with AP. It can land whenever. It is not this package.

## (j) Questions only Cronus can answer

1. **Is one more turn on the mid 1v1 enough, or do 2v2 fights also have to leave turn 2?** The taper moves 1v1 and leaves this sim's mid 2v2 median at 2.0. Default: accept that. A 2v2 still has two attackers. Slowing income to push 2v2 off turn 2 is the stall package. Blocks the choice between "taper only" and "taper plus open1".
2. **Full taper (+36% to +28%) or the half taper walls v3 asked for?** Default: half, bosses excluded, because the full taper plus any income cut is the cell this sim flags, and the full taper spends its biggest absolute HP on the bodies that were already slow. Blocks phase 2.
3. **Does turn 1 have to keep a 2 AP chip?** Default: yes. Keep +2. `open1` is the escape hatch if the taper is declined. Blocks proposal 1.
4. **May Kitsauto lose `refined_striker` for `packet_skim`?** Default: yes. The starter rule still holds, Fox Feint stays the unique Epic, and Bot gets a denial button that already exists. Blocks proposal 5.
5. **Is Memory Leak allowed to skip its next recast?** Default: yes, recharge authored 2, one skipped turn, the −2 unchanged. Blocks proposal 3. If the answer is no, the lock stays and no other legal denial tool in this package removes it.
6. **Does Tax keep the stolen point?** Default: no. It becomes a drain. Deghoul's signature stays the denial, it just stops refunding the denier. Blocks proposal 4.

## Reproduce

```
python3 ap_economy_tempo_v3_check.py /tmp/cb_snap /opt/cursor/artifacts
python3 ap_economy_tempo_v3_sim.py /tmp/cb_snap /opt/cursor/artifacts
python3 ap_economy_tempo_v3_sim.py --doc /opt/cursor/artifacts
```

**97 PASS, 0 FAIL, 97 claims.**
