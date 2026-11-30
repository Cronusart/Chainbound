# Speed, turn order, and priority (r54)

**Headline.** Speed and priority do different jobs, and the cards mix them up. The queue is a snapshot of `finalInt` taken after turn-start and before any action, then split into swaps, a priority block, the speed block, and capture. A speed stage landed during the turn cannot change that order. A priority action can, and in a same-kit mirror it beats a 1-point speed lead. Across the real 17-species roster the kit decides the fight: the faster side wins about half. Extra speed past +1 or +2 `finalInt` does not add mirror wins. A new 1 AP priority hit shortens fights, and a 1-turn wait does not pay that back.

Everything below that is not already in the master V3 decisions is a **PROPOSAL**. No gameplay file was edited. Numbers are from `speed_turn_order_check.py` (81/81) and `speed_turn_order_sim.py` on the 2026-11-04 snapshot.

## (a) Top 5 PROPOSALs

1. **Rewrite the initiative cards so they match the snapshot.** Speed Boost and Speed Reduction change the next queue, not this one. Hair Trigger and First Dibs jump the whole priority block, not "the speed tier." Last Gasp is certain under 30% HP, and it is not once per battle. No mechanic change. The queue-rebuild arm, which is the mechanic people reach for, moved zero fights.
2. **Make speed statuses skip the grant-turn tick, and keep their authored duration.** Slowed, Dusted, FUD, and 51% Attacked change a stat the current queue cannot see. Landing them before the target has acted burns a tick today, so going first gets the weaker slow. Holding through the grant turn gives that landing the same future queues as landing second. A same-kit mirror of one future queue versus two was the same length.
3. **Release a block reservation if its owner is knocked out before the wall resolves.** The reservation is taken in slot order and is not given back. The partner's legal wall then fails. A wall that gets to land prevents damage, so this does not shorten fights.
4. **Do not add a typed 1 AP priority hit.** Tempo Tap (power 16, PRIOR, Candy, on bodies with no priority attack) keeps the by-turn-2 count under the package-N ceiling and still shortens the mean. A recharge described as "wait 1 turn" does not pay it back. Node, Encrypted, Mined, Compressed, Bot, Glitched, and Meme stay without a priority attack.
5. **Leave the queue snapshot in place.** Re-sorting the remaining actors after each action was a delta of 0 on every cell. Speed's value is the next queue, and the buffer against a slow. Priority's value is the current block. Folding them together is the change that does nothing today and is the wrong lever later.

## (b) Verification

`speed_turn_order_check.py` against the snapshot: **81 pass, 0 fail.** Each claim below is tagged with its check id. The sim reproduced package N on all six cells within 0.0004 of the published by-turn-2 shares (`NCLK_MATCH yes`).

| Check | What it locks |
| --- | --- |
| C01–C04, C27–C28 | Queue is built once, from `finalInt`, after turn-start and Fee Collector, and the action loop does not re-sort |
| C05–C14 | Speed math: stage curve, integer truncation, floor of 1, stages −6..+6, Slowed = −2, +2 AP regen |
| C15–C23 | Sort is speed, stars, rebirth, then a seeded 50/50; execution is swap, priority, combat, capture |
| C24–C26, C56–C58 | Incoming swap cannot act; bench ticks recharge only; player-facing recharge is `rechargeTurns − 1` |
| C29–C35, C71–C74, C79, C81 | PRIOR / PRIO and modifiers 4.3-a/b, 1.1-a, 1.3-a/b, 1.2-a; the "within speed tier" and "may" / once-per-battle lines |
| C36–C42, C50–C51, C59–C60, C66, C75 | OnTargeted after the move has paid; end-step passives before status ticks; heals skip a KO'd target; Automated Pressure is the decided first-targeter and is in no pool |
| C44–C49, C67–C70 | Grant-turn hold, and Slowed / Dusted / FUD / 51% Attacked durations |
| C52–C55 | Block reservation is slot order; Fee Collector tie is speed, then earlier slot |
| C61–C65, C76–C78, C80 | Quick Jab, Blink Lunge, Rapid Strike, the two speed commons, 13 priority moves, 32 speed riders, one base-speed tie |

## (c) Turn-order pipeline

File:line cites are the snapshot, confirmed by the checker.

1. **Turn start, before anyone picks.** `ProcessPreSelectionTurnStart` (`CombatResolver.cs:485`, C03–C04) runs start-of-turn statuses and the +2 regen (`CombatConstants.cs:10`, C14; regen is applied in `StatusProcessor.cs:479`), then turn-start passives, then Fee Collector, then the block-eligibility snapshot. Low AP Surge is a turn-start passive, so its Speed +1 is already in the snapshot. A speed stage from a move is not.
2. **Speed number.** `GetStatBreakdown` (`ChainlingInstance.cs:370–374`, C05–C08) does `finalInt = max(1, (int)(preStage * stageMult))`. `preStage` is base + IV + cycle flats. The status scalar is hard-coded to 1. Positive stage `(2 + stage) / 2`, negative `2 / (2 + abs(stage))` (`:487` and `:489`, C09–C10). Stages clamp at −6 and +6 (C11–C12). Slowed is −2 stages (C13), applied as `old + (−2)` and removed by subtracting that same −2 (C47–C49).
3. **Who is in the queue.** Each living active slot on both teams gets one entry. 2v2 partners are not ordered by slot. They sit in the same list as the foes.
4. **Sort.** Speed descending, then stars, then rebirth, then instance id (`CombatResolver.cs:936`, C15–C16). `ProgressionTieBreakScore` is stored and unused (C17). Groups still tied on speed, stars, and rebirth roll `_rng.NextFloat()` and the higher roll goes first; equal rolls fall back to instance id (`:967`, C18–C19). The roll is the combat RNG, so a seed reproduces it. Fee Collector does not use this roll: equal AP goes to the higher `finalInt`, then the earlier slot (C54–C55).
5. **Phases.** Swaps, then the priority block, then everyone else, then capture (`:1060–1063`, C20–C23). Inside a phase the speed sort is kept. Priority is a bracket, not a re-sort of the whole turn.
6. **What gets priority.** A move tag `PRIOR` or `PRIO` (`:7712`, C29). Modifiers 4.3-a and 4.3-b always (`:7719`, C30–C31). 1.1-a, 1.3-a, and 1.3-b roll, default 8% (`:7730`, C32–C34). 1.2-a is certain while HP is strictly under 30% (`:6773` and `:7750`, C33, C35, C81). There is no "same speed tier" test. A successful proc is in the block with Quick Jab, ahead of every non-priority action, however fast.
7. **The snapshot sticks.** The action loop (`:384`, C28) does not read speed again. A Speed +2 from the first actor changes the next queue only.
8. **Resolution inside a hit.** The file header still says damage, then chemistry (C43). The hit path resolves chemistry, then the damage number (C42). OnTargeted passives fire after the actor has paid and before accuracy (`:1873` then `:2218`, C36–C39). End of turn runs passive ticks, then status ticks (C40–C41). That end-step order matches the design rule. The header line does not.
9. **Statuses and the bench.** Duration 1 always skips the grant-turn tick. A longer duration skips it only if the target has already acted (`StatusClock.cs:30`, C44). `hasActedThisTurn` is cleared at turn start (C46) and set when the action finishes. A slow landed by a faster actor therefore ticks at the end of the grant turn. Recharge ticks on the bench; other statuses pause (C25–C26). A voluntary or forced swap brings someone in who cannot act this turn, and the slot's current AP moves with them (C24, C56). Player-facing "wait N turns" is authored `rechargeTurns − 1` (C57–C58).

## (d) Priority and speed inventory

Thirteen moves carry PRIOR (C76). Thirty-two moves or passives write a speed stage or a speed-gated rider. Pools below are the snapshot's `SpeciesMovePools.csv`. Ghost and Cofi are outside the wild band. Cofi is the only holder of Bean Sip.

| Move | Type | Rarity | AP | What it does | In a pool |
| --- | --- | --- | --- | --- | --- |
| Quick Jab | typeless | Common | 1 | power 16 hit | Rattlestake, Crackett |
| Blink Lunge | typeless | Common | 2 | power 26 hit | none |
| Position Swap | typeless | Common | 1 | slot swap (engine special case, empty utility column) | none |
| Buffer Barrier | typeless | Uncommon | 1 | ranged barrier | Humpacked |
| Vapor Barrier | Gas | Uncommon | 1 | ranged barrier | none |
| Blockade | Block | Uncommon | 3 | melee wall | Blockwyrm |
| Ash Barrier | Burned | Uncommon | 2 | ranged barrier | none |
| Ember Wall | Burned | Legendary | 2 | melee wall, drains 1 AP | Cinislug |
| Ice Wall | Frozen | Uncommon | 2 | melee wall, AP if faster | Gilarime |
| Rapid Strike | Forked | Rare | 1 | power 24 hit | none |
| Compound Barrier | Staked | Uncommon | 2 | ranged barrier, Def +1 | Rattlestake, Cofi |
| Lattice Barrier | Shard | Uncommon | 2 | ranged barrier, reflect | none |
| Bean Sip | Staked | Epic | 1 | Speed +1 and +1 AP | Cofi only |

Attack priority in a wild pool is Quick Jab on two bodies. Every other pooled PRIOR move is a wall or a barrier. Rapid Strike, the one typed priority hit, is Candy.

**Per type.** No PRIOR move exists for Node, Encrypted, Mined, Compressed, Bot, Glitched, or Meme. Gas, Forked, and Shard have one, and it is unpooled (Vapor Barrier, Rapid Strike, Lattice Barrier). Burned, Block, Frozen, and Staked have a pooled wall. Typeless has the two jabs and Buffer Barrier. Bot's denial kit (Packet Skim, and Automated Pressure as a passive) is not a priority bracket. Meme has no chemistry and no playable body in the 17. Wildcard Swap is an unpooled Meme hit with a small speed rider, not a priority move.

**Speed riders that actually sit in pools.** Slipstream (Gas, Speed +2, Def −1) on Deghoul and Balloom. Cold Snap (Speed −2) is off-type on Crackett. Cryo Ray is Gilarime's signature and is Speed −2 on hit. Stone Barrage, Frost Shot, Frost Shards, Zipped Strikes, Chain Arc, and Solid Strike are low-chance speed stages on a hit. Memory Leak gives the user Speed +2 and is Keyper's signature. Parallel Passive can raise an ally's speed up to +2 and is on Crackett. Pack Rally raises ally speed and is on Validape. Compression Trade is Speed −1 on Humpacked. Low AP Surge, Speed Boost, Speed Reduction, Rally Cry, Momentum Shift, and Voltage Rush are not in a wild pool.

**Base speed, stage 0.** The only playable tie is Balloom and Kreechank at 52 (C78). Cycle flats add the same number to everyone, so they tie in every band (early 52, mid 54, late 62). Ghost's base is 0, so `finalInt` floors at 1 and a +1 stage does not move it (C77). Every playable base does move on +1 stage.

Mid `finalInt`, then the same body after Speed −1 and after Slowed (−2), and how many of the other 16 it still outspeeds (`BUFFER` lines):

| Body | Mid | After −1 (still ahead of) | After Slowed (still ahead of) | After +2 |
| --- | --- | --- | --- | --- |
| Crackett | 94 | 62 (10) | 47 (3) | 188 |
| Forkrook | 90 | 60 (9) | 45 (2) | 180 |
| Kitsauto | 84 | 56 (8) | 42 (2) | 168 |
| Deghoul | 74 | 49 (4) | 37 (2) | 148 |
| Balloom / Kreechank | 54 | 36 (2) | 27 (1) | 108 |
| Blockwyrm | 26 | 17 (0) | 13 (0) | 52 |

A +2 stage doubles speed. Slipstream on Balloom (108) passes an unbuffed Crackett (94) on the next queue. A +2 on Blockwyrm (52) still loses to Balloom's base. Slowed cuts Crackett from "ahead of everyone" to "ahead of 3."

## (e) First-mover advantage

The clock is the snapshot's package-N body: half taper, 3% HP picks, Core HP, expected damage at roll 0.925, signature chemistry, one action per active. N is `m.fight` with no priority block. The order clock adds speed order, the priority block, and the pooled drains. 272 pairs per cell (17×16). Mirror rows are the 17 species against themselves.

**Package N, reproduced.**

| Format | Band | By turn 2 | Published | Mean |
| --- | --- | --- | --- | --- |
| 1v1 | early | 104/272 = 0.3824 | 0.382 | 2.912 |
| 1v1 | mid | 90/272 = 0.3309 | 0.331 | 3.147 |
| 1v1 | late | 52/272 = 0.1912 | 0.191 | 3.647 |
| 2v2 | early | 240/272 = 0.8824 | 0.882 | 1.794 |
| 2v2 | mid | 232/272 = 0.8529 | 0.853 | 1.860 |
| 2v2 | late | 202/272 = 0.7426 | 0.743 | 2.118 |

**Order clock (the control for proposals).** It is longer than N, which is what the drain-aware clocks in earlier rounds already showed. 1v1 mid by-turn-2 is 62 against N's 90, mean 3.596. Swapping the tie-break from team-then-slot to the seeded 50/50 (`engine_tie`) changed no cell. One tied pair is not enough to move 272 fights.

**Roster result: speed is not the win condition.** On the 270 speed-edged pairs, the side with the higher `finalInt` wins:

| Format | Band | Faster side wins |
| --- | --- | --- |
| 1v1 | early / mid / late | 0.474 / 0.481 / 0.467 |
| 2v2 | early / mid / late | 0.548 / 0.519 / 0.504 |

The side that actually acts first wins 0.444 to 0.482. The 20+ bin is not kinder to the fast side than the 1–4 bin (1v1 mid: 0.457 at 20+, 0.471 at 1–4). Crackett is fast and not the best kit. Blockwyrm is slow and not a free loss. Priority casts on this clock are 40–68 per 272 fights, and they are walls: stripping PRIOR off attacks and leaving walls alone (`demote_hit_priority`) was a delta of 0.

**Mirror result: the first point of speed is the whole win, and it does not shorten the fight.** Same kit both sides. Team 0 is the faster side when the delta is positive. Engine tie-break, seed 20261104.

1v1, team-0 win rate:

| Band | Delta 0 | +1 | +2 | +5 | +10 | +20 | Priority on the slow side, at +0 and at +1 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| early | 0.412 | 0.882 | 0.882 | 0.882 | 0.882 | 0.882 | 0.059 / 0.059 |
| mid | 0.529 | 0.824 | 0.824 | 0.824 | 0.824 | 0.824 | 0.059 / 0.059 |
| late | 0.353 | 0.882 | 0.882 | 0.882 | 0.882 | 0.882 | 0.059 / 0.059 |

Mean turns do not move with the delta: early 5.000, mid 5.294, late 6.176, including the priority arms. 14 of 17 mirrors flip to the faster side at +1 and none of the other three flip by +20. The three that do not flip are kits whose own moves punish the first actor or ignore order; the sim does not name a further lever that +20 would buy.

2v2 is the same shape with one extra step. Early is flat from +1 (0.882). Mid goes 0.824 at +1 and 0.882 from +2 up. Late goes 0.882 at +1 and 0.941 from +2 up. Past +2 `finalInt`, no 2v2 mirror gains another win. Putting priority on every attack of the slower side drops the faster side to 0.000 or 0.059, including when that side is ahead by 1. That is the priority block doing what it is coded to do.

**Where speed is dead, and where it is decisive.**

- Dead as a roster stat. A 40-point base gap does not move the 272-pair win rate off a coin flip.
- Decisive in a mirror, and only for the first 1 `finalInt` in 1v1 or the first 2 in 2v2. The length of that mirror does not change.
- Dead again as a small stack of points once you already win the tie. The thing a large speed lead buys is staying ahead through a stage. After Slowed, Crackett still leads 3 bodies. After a single −1 stage it leads 10. A +5 cycle pick on one body does not do that job. A +2 stage does, and it arrives next queue.

## (f) Order-dependent bugs and dead riders

**Working as decided, not bugs.**

- Automated Pressure is the D-05 first-targeter (C66, C75). It fires after the foe has paid (C38), including on a miss or a blocked hit, once per holder per turn (C59–C60). An AoE that reaches two holders drains the attacker once per holder. The card is per holder.
- A heal on a KO'd target is skipped (`UtilityEffectExecutor.cs:663`, `CombatResolver.cs:3396`, C50–C51).
- A faster active drain can still empty the slower foe before that foe spends. That is D-33. The drainer's own move is paid before its drain is applied.
- Pooled walls are PRIOR, so they land before non-priority hits. A slower non-priority protect would be wasted. Guard Posture is armor, not PRIOR, and its card does not claim the bracket.

**Mismatches.**

1. **Speed Boost and Speed Reduction describe this turn.** "Act sooner" and "win turn order" (`Moves.csv:24` and `:29`, C64–C65, C80). The stage is written at resolve, into a queue that was already built. The stage is real next turn. It is not real for the turn you spent.
2. **Hair Trigger and First Dibs say "within speed tier."** `Modifiers.csv:93` and `:133` (C71–C72, C79). The resolver puts a successful proc in the priority block. The mirror shows what that means: the slower side wins 16 of 17 same-kit fights.
3. **Last Gasp says "may" and "once-per-battle intent."** `Modifiers.csv:94` (C74, C81). Under 30% HP the function returns the priority block every time, with no once-per-battle flag.
4. **Going first shortens a speed status.** `StatusClock.cs:30` (C44) skips the grant tick for duration 1, or for a longer status only if the target has already acted. Slowed, Dusted, FUD, and 51% Attacked are duration 2 (C67–C70) and their payload is a speed stage. The rest of the grant turn cannot change order, so the tick that DoTs want is a wasted queue for speed. The side that lands the slow first gets one future queue. The side that lands it second gets two.
5. **A block reservation survives its owner.** Reservations are taken in slot order so speed cannot steal a wall (`CombatResolver.cs:1164`, C52). If that owner is KO'd before the action, the reservation is not released, and the partner's wall fails closed (`CombatActionEligibilityService.cs:116`, C53).
6. **The header comment has chemistry after damage.** The hit path does the opposite (C42–C43). End-of-turn order is the one the design rule asks for.

**Dead riders on this clock.** Quick Jab is legal on Rattlestake and Crackett and the chooser almost never spends the turn on it. Forcing it when it would KO and the user is slower (`finisher`) fired 0–4 times per cell and moved the 1v1 early mean by −0.007. Stripping the tag changed nothing. Blink Lunge and Rapid Strike are unpooled, so they do not appear in the 272. Position Swap's utility column is empty because the engine special-cases the id; it is not an empty move to fill in.

## (g) Proposal catalogue

D-02 here is the reproduced N by-turn-2 count (mid and late must stay at or under 90 / 52 / 232 / 202) plus the same-engine mean against the order clock, slack 0.02. Jitter is ±3% on the hit, seeds 20261104–20261107. Pools stay as they are: five moves, signature the unique top rarity, no pulls. New moves in this note are Candy. Bot does not get a priority drain. Meme does not get a typed hit.

| ID | PROPOSAL | Pool | D-02 |
| --- | --- | --- | --- |
| P1 | Card text only. Speed Boost: "Speed +1 starting next turn." Speed Reduction: "Speed −1 starting next turn." Hair Trigger and First Dibs: delete "within speed tier." Last Gasp: "while under 30% HP, this move acts in the priority block," and drop the once-per-battle intent unless the code grows that gate. | No membership change. The two speed commons stay unpooled. | Neutral. No fight change. The rebuild arm, the mechanic alternative, was 0 on all six cells. |
| P2 | Speed-stage statuses always hold through the grant turn. Slowed, Dusted, FUD, and 51% Attacked keep duration 2, which then means two future queues whether or not the target had acted. Do not rebuild the current queue. | No move or pool change. Chemistry and general statuses only. | Mirror-neutral. Same kit, mid, one future queue of Speed −2 versus two: 1v1 mean 5.294 both, 2v2 mean 3.294 both, same win rates. This was not re-run on the 272. It adds no damage. |
| P3 | If the Chainling that reserved a block is KO'd before that action resolves, drop the reservation so the partner's wall can target the same ally. | No pool change. | Not on the 272 clock (it does not double-wall). A wall that lands stops damage, so the by-turn-2 count cannot rise from this fix. |
| P4 | Do not ship Tempo Tap. Typed Common, power 16, 1 AP, PRIOR, contact, Candy, on the 14 bodies with no priority attack (Bot excluded). | Would have been Candy, not a pool pull. | **Do not ship.** By-turn-2 stays under N (1v1 mid 62, late 32, 2v2 mid 196, late 162). The mean fails the 0.02 bar: deterministic 2v2 late −0.029, 2v2 early −0.037, 1v1 early −0.022. Jitter on 2v2 late is −0.007 to −0.022. Wait 1 turn (`rechargeTurns` 2) leaves those deterministic means in place. |
| P5 | Leave `BuildActionQueue` as a single snapshot. Do not re-sort after a mid-turn stage. | None. | The rebuild arm was by-turn-2 delta 0 and mean delta 0.000 on all six cells. |

P4 is recorded so the coverage gap is a decision and not an oversight. The typed common would have been legal next to Quick Jab (typed beats typeless at the same power, via chemistry). The clock says the KO it steals is not free.

## (h) Handoff appendix

```
PROPOSAL P1 — Initiative card alignment. No numbers.
Speed Boost: "Raise your Speed by 1. This changes turn order starting next turn."
Speed Reduction: "Lower the target's Speed by 1. This changes turn order starting next turn."
Hair Trigger (1.1-a) and First Dibs (1.3-a): a successful proc joins the priority block,
ahead of every action that does not have priority. Delete "within speed tier."
Last Gasp (1.2-a): while under 30% HP the move is in the priority block every time.
Drop "may" and the once-per-battle intent, or add the gate in ResolvePriorityForAction.
D-02: text only. Queue-rebuild arm was delta 0.

PROPOSAL P2 — Speed statuses hold through the grant turn.
Slowed, Dusted, FUD, and 51% Attacked always skip the end step of the turn they land.
Authored duration stays 2 and counts future queues. The current queue is not rebuilt.
D-02: same-kit mirror, 1 future queue vs 2, mean identical (1v1 mid 5.294, 2v2 mid 3.294).

PROPOSAL P3 — Release a block reservation when the owner is KO'd before it resolves.
Slot order still decides the reservation while both wallers are alive.
D-02: a wall that lands cannot raise the by-turn-2 count. Not on the 272 clock.

PROPOSAL P4 — No Tempo Tap.
Do not add a power-16, 1 AP, PRIOR contact hit to the types with no priority attack.
A wait of 1 turn did not pay the mean back (2v2 late −0.029 with and without the wait).
Bot does not get a priority drain. Meme does not get a new hit.

PROPOSAL P5 — Keep the one snapshot.
BuildActionQueue stays speed, stars, rebirth, seeded 50/50, then swap / priority / combat / capture.
Do not re-sort mid-turn. Measured delta 0.
```

## (i) Questions only Cronus can answer

1. **Chance priority.** Keep the full priority block and fix the "within speed tier" sentence, or limit 1.1-a and 1.3-a to a tied `finalInt` group? **Default:** keep the block and fix the sentence. The mirror is the reason the block exists: it beats a 1-point speed lead. Guaranteed PRIOR tags should stay in that block either way.
2. **Last Gasp once per battle.** The sheet says that was the intent. The function does not do it. **Default:** leave it repeatable and fix the sheet. A once-per-battle gate is a nerf and was not simmed.
3. **Two Automated Pressure holders and one AoE.** Both drain. **Default:** keep that. The card is "this Chainling," and D-05 already included multi-target.
4. **The extra slow queue.** P2 gives the fast landing the same two future queues the slow landing already gets. **Default:** do that, rather than cutting duration to one queue for both. The mirror could not tell one queue from two.
5. **The empty priority types.** Leave Node, Encrypted, Mined, Compressed, Bot, Glitched, and Meme without a priority attack. **Default:** yes. Tempo Tap failed the mean, and a priority drain on Bot would erase the "faster active drain" counterplay in D-33.
6. **Forkrook's rare slot.** The learn-pool plan names Rapid Strike there. The snapshot pool is Fork Split, Chain Arc, Split Volley, Fork Spray, Chain Fork. **Default:** do not pull the snapshot pool in this round. The band rule still holds; Rapid Strike stays Candy.
