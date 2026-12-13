# WALLS, BARRIERS, AND MITIGATION V4

Snapshot: `cb_snap_r63_20261127_0512` (local working tree, 2026-11-27 ~5:12 AM CST). Facts about current code and data are tagged with check ids. `walls_barriers_v4_check.py` re-reads that snapshot. `walls_barriers_v4_sim.py` produced every fight number below. Nothing in the recommendation sections is a decision. Those rows are marked **PROPOSAL**.

**Check tally: 131 PASS / 0 FAIL / 131 claims.**

This round does not reopen speed, the move-cost curve, AI scoring, the AP economy, held items, type chemistry, status producers, or passives. It checks the 2026-10-20 wall rules, the V3 follow-ups, the PvP V2 package, and Armor V1, then prices what is still open against the package-N clock.

## (a) Headline

The eight family walls are in the data, the assets, the resolver, and the tests. A flat-point Armor mechanic is not. Guard Posture is still a 25% window with its own tag, and it is in no learn pool.

On the package-N clock the later rounds already use (roll 0.925, no crit, signature chemistry, walls not cast by the greedy picker), the published by-turn-2 counts reproduce: 1v1 104/272, 90/272, 52/272 and 2v2 240/272, 232/272, 202/272. A pilot who does cast the learned walls does not shorten that clock. Gated by-turn-2 moves to 90, 50, 226, and 194. Jitter on four seeds fails 0/4. Blockade is cast twice in the whole grid. Ember Wall's 1 AP drain lands 0 times and whiffs 96.

**PROPOSAL.** Leave the eight wall numbers where they are. Add flat Armor as a catalog opcode (Guard Posture 12, Guard Stance 16, one hit, after the wall percent, then the existing floor, cap 16) and do not put it in a learn pool. Put the first-hit breaker sentence on Breach Rush, Pellet Storm, and Ricochet Storm, still catalog-only.

## Top 5 PROPOSALs

1. **No percent, AP, hit, or recharge change on the eight family walls.** The pilot arm passes D-02. Raising percents inside the old tier bands adds eight Compound Barrier casts and still casts Blockade twice.
2. **Flat Armor, one hit, after the percent product, cap 16, catalog only.** Typeless Guard Posture subtracts 12. Typed Guard Stance subtracts 16. No priority and no recharge. The 15% cast bar passes D-02. The eager bar (cast whenever 8 damage is saved) also passes D-02 and lifts late 1v1 past-7 from 0.0147 to 0.0515, so it is not the default.
3. **Do not pull Snap Strike or Stone Barrage to make a home for Armor.** Both swaps keep the learn-pool band. Stone Barrage is Blockwyrm's 2.5-hit move, and pulling it leaves Blockwyrm with one damaging attack. The band is already full. Candy or the catalog is the home.
4. **First hit of Breach Rush, Pellet Storm, and Ricochet Storm skips the block percent and still consumes the block.** Armor still applies. No new status and no pool row. Applying that skip to every live multi-hit does not raise by-turn-2. A Blade Flurry soak against a Cinislug who always walls goes from turn 7 to turn 6.
5. **Leave Ember Wall's drain at 1, able to whiff at 0 AP.** The pilot clock is 96 whiffs and 0 lands. That is D-08. Do not move the miss onto the next regen.

## (b) Verification

`walls_barriers_v4_check.py` reads `CB_SNAP` (this run: `/tmp/cb_snap_r63`). Each claim prints PASS or FAIL, the id, and a file:line or a CSV row.

| Id family | What it locks | Result |
| --- | --- | --- |
| `W4-MOVE-*`, `W4-POOL-*`, `W4-FLAG-ember` | Eight family rows and who learns them | PASS |
| `W4-ARMOR-*`, `W4-STANCE-*`, `W4-SHATTER-*`, `W4-NO-FLAT-OPCODE` | Guard Posture is still 25%. No flat opcode | PASS |
| `W4-ADDBLOCK-*`, `W4-OVERRIDE-ORIGIN`, `W4-ELIG-*`, `W4-SAFETY-ORDER`, `W4-UI-*` | One hit, one block, selection denial, no AP | PASS |
| `W4-ASSET-*` | Reimported BlockWindow assets, empty sprites, armor sound id | PASS |
| `W4-TEST-*` | Tiered v1 test names present | PASS |
| `W4-POOL-BAND` | 14 wild pools, 0 band breaks | PASS |
| `W4-BREAK-*`, `W4-NO-CORE`, `W4-MODROW-*`, `W4-67-ADDBARRIER` | Empty breaker text, no Core Breach row, 6.7 still a barrier pool | PASS |
| `W4-HELD-*` | D-16, D-20, D-25/D-26, D-32 still held in the v4 brief | PASS |

**Tally: 131 PASS / 0 FAIL / 131 claims.**

`walls_barriers_v4_sim.py` prints `SIM baseline_match by2=true`. The wall-off overlay matches `m.fight` on mid 1v1 with 0 mismatches. Unit row: equal-stat power 40 is 38, 50% is 19, 90% stops at the floor of 4, a 60% wall plus flat 12 or flat 16 also stops at 4, flat 12 with no wall is 26.

## (c) Landing status

| Prior item | Status | Evidence |
| --- | --- | --- |
| V2 rule: walls melee, barriers ranged, one hit, 2 turns, recharge 1 authored as 2, PRIOR, one block | **Landed** | `W4-MOVE-ember_wall` through `W4-MOVE-lattice_guard`. `AddBlock` forces `hitsRemaining = 1` at ChainlingInstance.cs:678 |
| V2 renames: Buffer, Compound, Ash, Lattice Barrier | **Landed** | Same move rows. Assets use those display names and `effectType` 31 (`BlockWindow`) |
| V2 D1: Wallbreaker and Ignore Walls skip the block percent and do not consume it. Armor still applies | **Landed** | CombatResolver.cs sets `barrierBypassChance` for 4.3-b and 4.8-a. Consume is `consumeBlocks: !bypassBarrier` |
| V2 D2: Core Breach row, `ignoreMitigation`, consumes neither | **Not landed** | `W4-NO-CORE`. The test builds the move in memory (`W4-TEST-IGNORE-SET`) |
| V2 D3: no Greater barrier | **Landed** | Highest barrier percent is Lattice at 40 |
| V2 D4: Compound Barrier's Melee Def +1 stacks on recast and outlives the block | **Landed** | `MeleeDef:1` on the row. Test `CompoundBarrier_MeleeDefStacksOnRecast` |
| V2 decision 12: Guard Posture leaves the family, numbers unchanged until the Armor round | **Landed** as a separate percent | Moves.csv:36 `MitigationWindow:25%:2:1:armor_guard_posture`, tag ARMOR, no PRIOR, no pool |
| V2 player line "Armor is flat mitigation" | **Partial** | The stack is separate and multiplies with a block. The number is still 25%, which decision 12 froze. Point subtraction was Armor V1, and it is not in the enum (`W4-NO-FLAT-OPCODE`) |
| V2 open: Armor + Blockade combined floor | **Not landed**, and idle | No second floor. Guard Posture is unpooled, so the stack is not a learnable kit |
| V3 proposal 1: no number change | **Landed** | Percents, AP, hits, and recharge match the V3 table |
| V3 proposal 2: if HP ships, use the half taper and do not raise walls | **Landed** as D-01 | Package N is the clock this round reproduces. Walls were not raised |
| V3 proposal 3: breaker opcode on Breach Rush, Pellet Storm, Ricochet Storm | **Not landed** | Utility column empty, no pool (`W4-BREAK-*`) |
| V3 proposal 4: leave the Melee Def stage | **Landed** | Stage is still on the row |
| V3 proposal 5: leave Ember's drain at 1 | **Landed** | `WallHitRetaliation:1:wall_ember` |
| V3 proposal 6: leave the CPU on Aggressive | **Landed** | CombatBattleController.cs:85. No combat asset assigns Defensive (`W4-NO-DEF-ASSET`) |
| V3 proposal 7: sprites are an art pass | **Not landed** | Every family `wallSprite` is fileID 0, and so is Guard Posture |
| V3 proposal 8: delete the chemistry-advantage bypass sentence | **Not landed** | CombatResolver.cs:7655 still lists chemistry advantage. `CheckBarrierBypass` does not read `chemResult` (`W4-BYPASS-NO-CHEM`) |
| V3: ordinary casts still pass `@override: true` | **Fixed since V3** | UtilityEffectExecutor.cs:985 overrides only for Passive or Modifier origin |
| Armor V1: flat 12 / 16, one hit, after the wall, cap 16 | **Not landed** | No flat opcode. Guard Posture magnitude is 0.25 |
| Armor V1: Deghoul and Blockwyrm pool swaps | **Not landed** | Neither move is in a pool (`W4-ARMOR-UNPOOLED`, `W4-STANCE-UNPOOLED`) |
| Armor V1: six stamps become small flat Armor | **Not landed** | Brace, Grit Guard, Sparse Ward, Shield Link, Cover Ally, and Fade Guard are still percent sources. This round does not move them |
| Armor V1: Shattered Armor becomes a shred, Core Breach gets a row, both catalog-only | **Not landed** | Shattered Armor is still the empty-utility 5% passive (CombatResolver.cs:4756). No `core_breach` row |
| Armor V1: reimport assets before playtests | **Partial** | Family assets match BlockWindow. Guard Posture's stack key is `armor_guard_posture`. Its `wallSfxId` is still `wall_guard_posture`. Sprites are empty |
| Armor V1: the thirteen missing plan tests | **Landed** | `WallsBarriersTieredV1Tests.cs` has the one-hit, Ice Wall AP, reflect, swap, timer, and safety-net names |
| Armor V1: do not ship all-hits flat or a point pool | **Landed** as an absence | Nothing authors either shape |
| PvP redesign v1 Protect / Screen / Shield package | **Obsolete** | The tiered decision is what the rows run. Not reopened |

Held items stay held. The v4 decision brief still marks D-16, D-20, D-25/D-26, and D-32 held (`W4-HELD-D16` through `W4-HELD-D32`). This round does not resim them.

## (d) Settled-decision verification

These are the 2026-10-20 locks. They are checked, not reopened.

| Lock | Verdict | Where |
| --- | --- | --- |
| Ember Wall is melee-only | **Holds** | `BlockWindow:50%:Melee:2:wall_ember`. A ranged hit does not match `UtilityContactFilter.Contact` |
| One hit. Later hits of a multi-hit are full | **Holds** | `hitsRemaining = 1` at add time. Consume decrements on the matching hit. Test `Block_MitigatesTierPercent_OnOneHit_ThenConsumed` |
| Recharge 1, authored as 2 | **Holds** | `RechargeTurns` is 2. The card says Recharge 1. `FormatPlayerFacingRecharge` subtracts one for the granting turn's end tick (CombatResolver.cs, `skippedTurns = rechargeTurns - 1`) |
| Guard Posture is a separate Armor that stacks with a wall | **Holds as a percent** | Tag ARMOR, stack key `armor_guard_posture`, not a `wall_` / `barrier_` prefix, so it does not occupy the one-block slot. Test `GuardPosture_IsArmor_StacksWithBlock_NotABlockTarget`. The mitigation is 25%, which decision 12 left in place. Point-flat is still a **PROPOSAL** |
| A wall grants at most 1 AP, and only for the hit it blocks | **Holds** | Ice Wall's `GainApOnDamageIfSpeedHigher` is 1, copied onto the block, and paid once on consume when the holder is faster. `ApplyReactiveApWindow` returns early when the move places a block, so the same move does not also open a second window. Ember drains 1. No family row grants more than 1 |
| One block per Chainling | **Holds** | `AddBlock` returns false when an intact block exists and `@override` is false |
| A block move cannot target a Chainling that already has a block. No AP, and the cast does not resolve | **Holds** | Eligibility returns `BlockAlreadyActive`, `BlockAlreadyQueued`, or `AllTargetsBlocked`. The move-select path shows "Every target already has a block." and returns without leaving Move Select. The resolver safety net at line 1816 returns before `TrySpendCost` at line 1891 |
| Passives and modifiers may replace an intact block | **Holds** | Override is limited to those two origins. A second move cast does not replace |
| After the block breaks or expires, a new block is legal | **Holds** | `HasIntactBlock` is false once `hitsRemaining` is 0 or the turn budget hits 0. Test `Block_ConsumedOrExpired_TargetSelectableAgain` |

Two notes that are true and are not regressions. Mitigation timers run before status ticks (CombatResolver `ProcessMitigationTimers` then `ProcessEndOfTurn`), and DoT is logged as `BlockIgnoredDot`. Swap and KO call `ClearTemporaryDefenses`. Recharge ticks on the bench via `TickRechargeWhileBenched`. Ash Barrier's 5% heal reads the sustain anchor, and the resolver asset has `sustainAnchor: 0` (Core). The V3 writeup said max HP. The card now says Core HP, which matches D-01.

## (e) Armor

A flat-point Armor mechanic does not exist. Sources still multiply: `surviving *= 1f - capped` in DamageCalculator. The floor is 10% of `power * (atk / def)` and ignores the roll. Final damage has a minimum of 1. Guard Posture, Guard Stance, the percent passives, and the 6.7 barrier pools are all percents or stages.

| Source | Today | Pool |
| --- | --- | --- |
| Guard Posture | 25% of one hit, any category, 2 turns, 1 AP, self, no recharge | none |
| Guard Stance | Melee Def +2, 1 AP, self. Not a wall and not Armor | none |
| Immutable Ledger | Empty utility. Resolver fallback: 20% on the first hit of the turn and +1 AP | Blockwyrm signature |
| Cipher Screen (`firewall_passive`) | Authored 25% on projectile hits | none |
| Defensive Reflex | Authored 20% on any contact, and the first attacker is Taxed. The V3 self-drain is gone | none |
| Shattered Armor | Empty utility. Hardcoded 5% for the turn and +1 AP on a super-effective hit | none |
| 6.7-a/b/c | `AddBarrier`, so the one-block rule does not see them | stamps |

**PROPOSAL. Order on one hit, if flat Armor is added:**

1. Power, attack/defense, roll, chemistry, crit, and conditional damage stay as they are.
2. Wall or barrier percent, then other percents (Ledger, Cipher Screen, Defensive Reflex), as the product that already exists.
3. Subtract flat Armor. Sum of flat sources on that Chainling caps at 16.
4. Apply the existing unrolled 10% floor, then the minimum of 1.
5. Consume the one-hit block and the one-hit armor. Later hits of the same move are full.

No priority on Armor. A faster attack lands before a slower body finishes armoring. Walls keep PRIOR. Recasting Armor is allowed. It still eats one hit. It does not occupy the block slot, and a block does not occupy the armor slot.

**PROPOSAL. Two catalog rows, no pool edit.**

| Move | Type | Rarity | AP | Flat | Duration | Priority | Recharge | Card |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Guard Posture | None | Common | 1 | 12 | 1 hit or 2 turns | no | 0 | "Armor. The next hit deals 12 less, after a Wall or Barrier. Any attack spends it. Armor on this Chainling adds up to 16." |
| Guard Stance | Block | Common | 1 | 16 | 1 hit or 2 turns | no | 0 | Same sentence with 16. Drop the Melee Def +2 |

Typed 16 beats typeless 12. Both stay Common, so the typed move is the larger number without a rarity jump. The Melee Def +2 on Guard Stance is a stage that doubles melee defense for its whole life. Replacing it with a readable 16 is the point of the conversion. Shattered Armor stays the 5% passive. Core Breach stays absent. A full `ignoreMitigation` row skips every source and skips the consume, which is harsher than the name of any live move needs.

Why catalog only. Deghoul can legally replace Snap Strike with Guard Posture (body Common, signature Transaction Tax stays Epic, Volatile Shot stays the one step up). Blockwyrm can legally replace Stone Barrage with Guard Stance (body Legendary, Immutable Ledger stays the only Legendary). `W4-POOL-BAND` is 0 breaks today, and both swaps would keep that. The default is still no swap. Stone Barrage is a 2.5-hit move, and after the pull Blockwyrm has one damaging attack left (`attacks_left=1` in the sim). Snap Strike is a tempo common. The learn-pool plan says existing moves only, and the master says new kit is Candy-only with no displaced moves. Armor can live on the catalog until a Candy grant exists.

Sim of the swap anyway, so the cost is visible. Removing the two attacks and never casting Armor (`swap_greedy`) does not raise gated by-turn-2. Casting flat 12/16 only when the save is at least 15% of current HP (`swap_armor15`, 138 armor casts) moves gated by-turn-2 to 88, 48, 218, and 192. All four are under the baseline. Casting whenever 8 damage is saved (`swap_eager`, 660 armor casts) also stays under the baseline (86, 44, 214, 188) and is the stall tail: late 1v1 past-7 becomes 0.0515, and mid 1v1 past-7 becomes 0.0294. Jitter on that eager arm fails 0/4, meaning it does not shorten under ±3% either. It lengthens. Lengthening into a 0.0515 tail is why eager is not the default. Because the default is catalog-only, the published clock does not move at all, and no extra AP cost is required. If Cronus later puts Armor in a pool, the 15% bar is the cast rule that does not grow that tail, and the move stays 1 AP.

Worked stack, mid, Deep Dig (power 72, 4 AP) into Blockwyrm: open 52, Blockade 60% leaves 21, 60% then today's 25% leaves 15, 60% then flat 12 leaves 9, 60% then flat 16 leaves 5, flat 12 with no wall leaves 40. Flat 12 gives the heavy back damage the 25% window was hiding, and the floor still binds once both are up. On an equal-stat power-40 hit the same stack binds at 4 for both 12 and 16, so the extra 4 points matter on heavies, not on a walled chip.

## (f) Per-move value

Damage column: top three matching hits at mid, attacker AP set to 6 so a 3 AP or 4 AP heavy is visible, one hit, roll 0.925. `per AP` is that mean cut divided by the wall's AP. Soak column: the defender never attacks, three attackers of the matching category use their real kits, package-N mid HP. `turns / AP` is added turns of life divided by AP spent on the wall. Pilot casts are the count across all six roster cells (1,632 fights per arm, six formats and bands).

| Move | Learned | AP | % | Top-3 cut | Per AP | Soak no → yes | Turns / AP | Pilot casts | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Vapor Barrier | no | 1 | 30 | 19.67 | 19.67 | 7.00 → 8.00 | 0.273 | 0 | Best per AP. Typed, catalog only. Beats Buffer, as the typeless rule requires |
| Ember Wall | Cinislug, signature | 2 | 50 | 39.00 | 19.50 | 5.33 → 6.33 | 0.250 | 128 | Best learned wall. Melee only, so a ranged attacker ignores it. Drain whiffs |
| Lattice Barrier | no | 2 | 40 | 35.67 | 17.83 | 4.67 → 5.33 | 0.250 | 0 | Fine per AP, weakest soak delta (0.67). Catalog |
| Buffer Barrier | Humpacked | 1 | 25 | 16.33 | 16.33 | 7.00 → 8.00 | 0.273 | 78 | Best learned efficiency. Typeless, correctly under Vapor |
| Compound Barrier | Rattlestake, and Cofi outside the band | 2 | 35 | 31.33 | 15.67 | 6.00 → 7.33 | 0.200 | 108 | Real pick. The Melee Def +1 does not grow a stall on this clock |
| Ash Barrier | no | 2 | 35 | 31.00 | 15.50 | 5.33 → 6.67 | 0.222 | 0 | Catalog. The 5% Core heal is already in the soak |
| Ice Wall | Gilarime | 2 | 40 | 28.33 | 14.17 | 6.67 → 8.00 | 0.167 | 48 | Honest mid wall. +1 AP fired 30 times on the pilot clock, only when the holder was faster |
| Blockade | Blockwyrm | 3 | 60 | 27.00 | 9.00 | 8.67 → 11.00 | 0.167 | 2 | Dead pick on the roster. Long only in a soak where Blockwyrm never attacks |

The top-3 cuts are single-hit heavies (Hammer Sync, Deep Dig, Cryo Ray, Fork Split). Fork Split is a spread: the wall covers one body, and the other target is open. Live multi-hits (Stone Barrage 2.5, Cinder Burst 3, Frost Shards 3, Blade Flurry 3, Pickaxe Flurry 3, Zipped Strikes 2, and the others listed in the sim) pay the percent on hit 1 and full damage after. The only PRIOR damaging moves in the learn pools are Quick Jab on Crackett and on Rattlestake. A PRIOR jab and a PRIOR wall in the same turn sort by Speed, so a faster jab lands before a slower wall is raised. The wall is still there for the next hit.

Wrong category is a cut of 0. That is the whole counter for a one-category kit, and it is why Ember on a ranged Cinislug is a situational button rather than a lock.

**Verdicts.** No learned wall is oppressive on the package-N roster. Medians stay 3 (late 1v1 moves from 3 to 4) and 2. Past-7 on late 1v1 moves from 0.0147 to 0.0221. Blockade is the dead learned pick: 3 AP, the worst damage per AP, and two casts. Its soak to turn 11 is the "never attack" case, and the pilot does not play that case. Vapor, Ash, and Lattice are not picks because they are in no pool. Lattice is the weak catalog barrier on soak length. Vapor is the strong catalog barrier and should stay out of Humpacked's pool: the pool is full, Streamlined Flow is the Legendary signature, and Buffer is the legal typeless uncommon already in the slot.

**PROPOSAL.** Do not retune Blockade down to try to make it cast more often, and do not raise it. The 3 AP cost is the Greater tax, and it is doing that job. A percent raise (Blockade 70, Ice 50, Compound and Ash 45, Lattice 50, Ember and Buffer unchanged) passes D-02 and still casts Blockade twice. It is not worth a data edit.

## (g) Counterplay

What already answers a block, with no new status:

| Answer | Where it lives | What it does to a block |
| --- | --- | --- |
| The other category | The block's contact filter | Cut is 0. The block stays up |
| Multi-hit | Stone Barrage, Cinder Burst, Frost Shards, Blade Flurry, Pickaxe Flurry, Zipped Strikes, Cipher Burst, and the other pooled moves with hits above 1 | Hit 1 pays the percent and consumes the block. Later hits are full |
| Spread | Fork Split and the other AllEnemies hits | One ally is covered. The other is not |
| PRIOR jab | Quick Jab on Crackett and Rattlestake | If it is faster, it lands before the wall is raised that turn |
| DoT | Rugged, Kindled | Timers run first. The block does not stop the tick. `BlockIgnoredDot` narrates it |
| Wallbreaker 4.3-b, Ignore Walls 4.8-a | Stamps | First hit skips the block percent and does not consume it. Armor still applies |
| Slipstream 4.6-a | Stamp | 20–35% chance of that same first-hit skip |
| Bleedthrough 4.7-a | Stamp | 20–35% of damage penetrates old barrier absorption. It is the `BarrierInstance` path, not the BlockWindow percent |
| Speed | Armor has no PRIOR | A faster swing lands before the armor action |
| Swap or KO | `ClearTemporaryDefenses` | The block and any mitigation source drop |
| Drains | Memory Leak, Transaction Tax, Drained | A wall does not stop them. Ember's own drain whiffs after the attacker has paid |

Gaps. Breach Rush, Pellet Storm, and Ricochet Storm still say they batter barriers, and their utility is empty. Rapid Pummel's 2–5 hits already make the sentence true without an opcode. `ignoreMitigation` would also skip Armor and skip the consume. That is the wrong flag. 6.7 stamps are a second hit pool beside a block. Nothing in the learn pools is a typed "the first hit ignores the wall and breaks it" move.

**PROPOSAL.** Three catalog sentences, no new status, no pool row.

- Breach Rush (`guardbreaker_combo`, Moves.csv:16): "The first hit ignores a Wall or Barrier and breaks it. Later hits are ordinary. Armor still applies."
- Pellet Storm (`baseline_barrage`, Moves.csv:9) and Ricochet Storm (`refined_barrage`, Moves.csv:21): the same sentence, ranged.
- Rapid Pummel stays as it is. Hit 1 already pays, and the hits after it are full.

On the roster clock, treating every live multi-hit that way (`pilot_break`) leaves gated by-turn-2 at 90, 50, 226, and 194, the same counts as the pilot with current walls. Late 1v1 past-7 falls back to 0.0147. The Blade Flurry soak, where Cinislug walls whenever Ember matches and Kitsauto has only Blade Flurry (power 12, 3 hits), goes from turn 7 to turn 6. That is the niche. It does not need a matching cost, because the 272-pair clock does not shorten past the baseline.

**PROPOSAL.** Leave 6.7 on `AddBarrier`. Folding those stamps into the flat cap is a stamp pass, not this one. Leave Shattered Armor as the 5% passive. Do not add `core_breach`.

## (h) Sim

Engine: the package-N expected-damage clock (`passives_statuses_v4_sim.py` with the `hp_no_caps_sim.py` body). Seventeen playable species. Ghost and Cofi are out. Roll 0.925, no crit, STAB off, signature chemistry on, mitigation floor 0.10, minimum 1. One action per Chainling. The published picker does not cast walls. The pilot casts a learned wall when the faster foe's best move matches the category, the cut is at least 15% of the target's current HP, and the caster is not giving up a KO. Walls are PRIOR, so they resolve before non-priority actions that turn. Recharge is the real one: authored 2, legal again the turn after next. A block lasts two end-of-turn ticks or one hit. Seeded jitter is ±3% on seeds 20261127 through 20261130.

### Baseline

`SIM baseline_match by2=true`. This is the r58–r62 ceiling.

| Format | Band | By turn 2 | Share | Median | Past 7 |
| --- | --- | --- | --- | --- | --- |
| 1v1 | early | 104/272 | 0.3824 | 3 | 0 |
| 1v1 | mid | 90/272 | 0.3309 | 3 | 0.0074 |
| 1v1 | late | 52/272 | 0.1912 | 3 | 0.0147 |
| 2v2 | early | 240/272 | 0.8824 | 2 | 0 |
| 2v2 | mid | 232/272 | 0.8529 | 2 | 0 |
| 2v2 | late | 202/272 | 0.7426 | 2 | 0 |

D-02 gates mid and late. A higher by-turn-2 count, or a mean more than 0.02 below the baseline, fails. Early is reported.

### Arms

| Arm | What it is | Gated by-turn-2 (1v1 mid, 1v1 late, 2v2 mid, 2v2 late) | Gate | Note |
| --- | --- | --- | --- | --- |
| baseline | Published picker, no walls | 90, 52, 232, 202 | match | |
| pilot_current | Learned walls, current numbers | 90, 50, 226, 194 | pass | 364 casts. Blockade 2. Ember drain 0 land / 96 whiff. Ice grant 30. Jitter 0/4 |
| pilot_raise | **PROPOSAL** rejected. Percents up inside the bands | 88, 50, 226, 192 | pass | 372 casts. Blockade still 2. Not worth the edit |
| swap_greedy | **PROPOSAL** sensitivity. Pull Snap Strike and Stone Barrage, never cast Armor | 90, 52, 226, 202 | pass | The pull itself does not shorten |
| swap_armor15 | **PROPOSAL** sensitivity. Same pull, flat 12/16, cast at the 15% bar | 88, 48, 218, 192 | pass | 138 armor casts. Past-7 stays at the baseline on the gated cells |
| swap_eager | **PROPOSAL** rejected as the cast rule. Cast when 8 damage is saved | 86, 44, 214, 188 | pass | 660 armor casts. Late 1v1 past-7 0.0515. Jitter 0/4. Lengthens, and grows the tail |
| pilot_break | **PROPOSAL**. Every live multi-hit's first hit skips the percent and consumes the block | 90, 50, 226, 194 | pass | Same KO counts as pilot_current. Late past-7 returns to 0.0147 |

No fight-affecting arm raised a gated by-turn-2 count, so none of them needs a paired AP increase to satisfy D-02. The eager Armor rule is rejected because of the tail, not because of a shortening. The default Armor proposal does not enter the clock, because it does not enter a pool.

Scripted niche: Ember versus Blade Flurry only, Cinislug walls whenever the category matches. Plain turn 7, first-hit skip turn 6, three casts and three blocks either way.

Unit floor: open 38, half 19, 90% mitigation 4, 60% then flat 12 is 4, 60% then flat 16 is 4, flat 12 alone is 26.

## (i) Diff vs V3

V3 measured live HP and a taper that had not shipped. Mid 1v1 with no walls was by-turn-2 0.4118, median 3. This round's baseline is package N: mid 1v1 is 90/272 (0.3309), median 3. The half taper V3 asked to pair with unchanged walls is the clock that is already in the species' raw-versus-tapered HP, and the walls were not raised. That part of V3 landed.

V3's pilot was a different body and a different HP. It cast walls about 0.39 times per mid 1v1 fight and moved by-turn-2 from 0.4118 to 0.4044. This pilot, on package N, casts 364 times across 1,632 fights and moves gated by-turn-2 down, not up. The conclusion is the same: do not buff the percents. The stall V3 saw from a percent raise plus the full taper is not this clock. The eager Armor tail (0.0515) is the new one, and it is avoided by not using that cast rule.

Ember's drain was 14 whiffs and 12 lands in V3's mid 1v1. Here it is 96 and 0. Attackers are at 0 AP after they pay, more often, under +2 regen. The recommendation does not change. Leave the 1, and let it whiff.

Blockade's melee soak was 5.0 to 7.33 in V3. Here it is 8.67 to 11.00, because package-N bodies are larger and the defender still never attacks. The roster pilot casts it twice. The soak got longer. The pick got deader. Do not "fix" that by making Blockade cheaper.

Since V3, ordinary block casts no longer pass `@override: true`. Ash heal reads Core HP. Defensive Reflex no longer drains the holder; it Taxes the first attacker and is still unpooled. Cipher Screen's 25% projectile mitigation is authored on the row. Family assets are BlockWindow, not the old full-absorb data. Guard Posture's stack key is `armor_guard_posture`. The sound id and the sprites were not part of that reimport. The chemistry comment, the empty breaker utilities, the missing Core Breach row, and the 6.7 `AddBarrier` path are unchanged.

## (j) Handoff

Paste-ready. The implementer does not commit from this note. Line endings on edited text and CSV are CRLF. Do not edit `Docs/GameTheory/`. Phase A touches no gameplay data.

### Phase A — comment only

File: `Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs`, the doc comment immediately above `ResolveWallStrikeApDrain` (snapshot line 7655).

Remove the sentence that lists chemistry advantage as a bypass source. `CheckBarrierBypass` (snapshot line 7779) does not read `chemResult`.

Acceptance: `rg -n "chemistry advantage" Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs` returns no line. Relay, Unsealed, and `barrierBypassChance` stay. No CSV edit.

### Phase B — flat Armor opcode, only if Cronus accepts proposal 2

New utility, name it for the points it subtracts. Do not reuse `MitigationWindow` and do not reuse `ignoreMitigation`.

Resolve order in `DamageCalculator.CalculateDamageDetailed`, after the percent product and before the mitigation floor: subtract the sum of flat Armor sources, capped at 16, then apply the existing floor, then `minimumFinalDamage`.

Consume one hit of Armor on the same hit that consumes a block. A bypass that skips `blockKind` does not skip Armor. `ignoreMitigation` still skips both and still skips the consume. Do not point any live move at `ignoreMitigation`.

Data, CRLF, these rows only:

- `Docs/Specs/Combat/Data/Moves.csv` line 36, `guard_posture`. Keep type None, rarity Common, AP 1, self, recharge 0, no PRIOR. Replace `MitigationWindow:25%:2:1:armor_guard_posture` with the flat opcode at 12 points, 1 hit, 2 turns, stack key `armor_guard_posture`. Card: "Armor · 1 AP. The next hit deals 12 less, after a Wall or Barrier. Lasts 1 hit or 2 turns. Any attack spends it. Armor on this Chainling adds up to 16."
- `guard_stance` (Moves.csv:86). Keep type Block, rarity Common, AP 1, self, recharge 0. Remove `MeleeDef:2:1.0:true`. Same opcode at 16 points. Card uses 16.
- `Move_guard_posture.asset` `wallSfxId`: change `wall_guard_posture` to `armor_guard_posture` when the asset is reimported. Stack key stays `armor_guard_posture`.

Do not edit `SpeciesMovePools.csv`. Do not add `core_breach`. Do not edit Shattered Armor. Do not edit the 6.7 rows.

Tests:

- `Armor_Flat12_AfterWall60_ThenFloor`. Deep Dig into Blockwyrm, the package-N mid body, roll 0.925, no crit: open 52, Blockade then flat 12 is 9, flat 12 alone is 40.
- `Armor_Cap16_StancePlusASmallerSource_Subtracts16`.
- `Armor_OneHit_LaterHitsFull`. A 3-hit move spends Armor on hit 1.
- `Armor_DoesNotOccupyTheBlockSlot`. A Chainling with Guard Posture is still a legal block target.
- `LearnPool_Unchanged`. Ember Wall is still Cinislug's only top rarity. `guard_posture` and `guard_stance` are in no pool.

### Phase C — breaker sentence, only if Cronus accepts proposal 4

One resolve flag: on hit index 0, skip `blockKind != None` sources and still consume the block. Do not reuse `ignoreMitigation`.

Wire it where `bypassBlockMitigation` is set and where `consumeBlocks: !bypassBarrier` is passed. For this flag, hit 0 skips the block percent, consumes the block, and still applies Armor.

Data, CRLF:

- `guardbreaker_combo` (Moves.csv:16). Keep power 10, AP 2, hits 3–4, type None, rarity Common.
- `baseline_barrage` (Moves.csv:9). Keep the spread.
- `refined_barrage` (Moves.csv:21). Keep the spread.

No pool edit. Do not edit `baseline_multi_strike`.

Tests: `BreachRush_FirstHitSkipsBlockPercent_AndConsumesIt`, `BreachRush_ArmorStillApplies`, `PelletStorm_SameRule_OnARangedBlock`, `RapidPummel_PaysTheFirstHit_ThenBreaks`.

### Explicit non-changes

Do not edit AP, percent, recharge, or hit budget on `ember_wall`, `blockade`, `ice_wall`, `barrier_wall`, `vapor_barrier`, `compound_guard`, `ash_guard`, or `lattice_guard`. Do not assign `AIPersonality.Defensive`. Do not edit species HP. Do not add a second mitigation floor for "block plus Armor." Do not edit `Docs/GameTheory/`.

## (k) Questions only Cronus can answer

1. **[No.]** Raise percents inside the tier bands? The raise passes D-02 and still casts Blockade twice. Default leaves every family number alone.
2. **[Yes, catalog only.]** Add flat Armor at 12 and 16, one hit, after the wall, cap 16? Default does not touch learn pools. The 15% cast bar is the rule if a pilot later uses it. The eager bar is the one that grows late 1v1 past-7 to 0.0515.
3. **[No.]** Put Guard Posture on Deghoul by pulling Snap Strike, or Guard Stance on Blockwyrm by pulling Stone Barrage? Both keep the band. Stone Barrage is the 2.5-hit answer, and the pull leaves one damaging move. Default is Candy or the catalog, later.
4. **[Yes.]** Write the first-hit breaker sentence onto Breach Rush, Pellet Storm, and Ricochet Storm, with no pool add? The roster clock does not shorten. The Blade Flurry soak goes from 7 to 6.
5. **[No.]** Move Ember's missed drain onto the next regen? The pilot split was 96 whiffs and 0 lands. Bot owns the regen cut.
6. **[No.]** Are empty wall sprites, or the `wall_guard_posture` sound id, a gate on Phase A? Default is no. Phase A is the comment. The sound id rides along with a Phase B reimport.
7. **[No.]** Fold the 6.7 stamps into the flat cap in this pass? Default leaves `AddBarrier` until a stamp pass.

## Key findings

- The 2026-10-20 wall rules are in the snapshot. The miss is point-flat Armor, which was never given a number in that decision.
- Package N still reproduces 104/90/52 and 240/232/202. A pilot who casts current walls does not shorten it (jitter 0/4).
- Blockade is the dead learned pick (2 casts, 9.00 damage per AP). No learned wall is oppressive on this roster. The soak to turn 11 is Blockwyrm never attacking.
- Ember's drain does not land on this clock (0 / 96). Ice Wall's +1 AP does land (30 grants).
- Flat 12 after a 60% wall is a different hit from today's 25% (Deep Dig into Blockwyrm: 9 versus 15) and gives the naked heavy back damage (40 versus the 25% window). It binds at the floor of 4 on a walled chip, same as flat 16.
- The learn-pool band has 0 breaks. Armor fits the band only by pulling a move. The default is not to pull.
- Vapor Barrier is strictly ahead of Buffer Barrier and is in no pool. That is the typeless rule, working.

## Top recommendations

1. Ship no wall-number change.
2. If Armor ships, ship flat 12 / 16, one hit, after the percent, cap 16, catalog only, 15% cast bar.
3. Ship the three breaker sentences as catalog text, or ship none of them. Do not add `core_breach`.
4. Delete the chemistry-advantage comment. Leave sprites for art.
5. Leave 6.7, Shattered Armor, Defensive Reflex, Cipher Screen, and Immutable Ledger on their current percents.
