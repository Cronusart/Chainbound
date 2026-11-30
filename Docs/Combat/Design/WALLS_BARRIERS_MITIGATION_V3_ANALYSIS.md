# WALLS_BARRIERS_MITIGATION_V3

Snapshot: `chainbound_combat_snapshot_slim_20261101_0224` (local working tree, 2026-11-01 ~2:24 AM CDT). Facts about current code and data are tagged with check ids. `walls_barriers_v3_check.py` re-reads that snapshot. `walls_barriers_v3_sim.py` produced every fight number below. Nothing in the recommendation sections is a decision. Those rows are marked **PROPOSAL**.

**Check tally: 244 PASS / 0 FAIL / 244 claims.**

The slim snapshot has combat scripts, move CSV, species assets, and narration. It does not contain the UGUI selection scripts, `gameplay-manifest.json`, or `move_ap.ts` [W3-UI-ABSENT] [W3-MANIFEST-ABSENT] [W3-MOVEAP-ABSENT]. Those three surfaces are unverified here. `walls_pvp_v2_check.py` cannot finish on this zip for the same reason: it opens `CombatSelectionCoordinatorUGUI.cs` and stops.

## (a) Headline

Walls and barriers are a working category read. They are a weak survivability lever for the fights that end on turn 2.

On the live roster, with signature chemistry already in the resolver, a competent pilot, roll 0.925, no crit and no stamps:

- Mid 1v1, no walls: median first KO is 3.0, and 0.4118 of fights are over by turn 2.
- The same grid with current walls: median 3.0, share by turn 2 is 0.4044. Wall casts average 0.39 per fight.
- Mid 2v2 (two copies of one species versus two copies of another): median 2.0 either way. The by-turn-2 share moves from 0.9191 with no walls to 0.8603 with current walls.

The HP taper moves that clock further than any wall change in this sim. Mid 1v1 by-turn-2 falls from 0.4118 to 0.2353 with the taper and no walls. Mid 2v2 falls from 0.9191 to 0.7868 and the median stays 2.0. Current walls on top of the full taper leave the medians there and raise the share of mid 1v1 fights that run past 7 turns from 0.0147 to 0.0515. Late 1v1 with the taper and current walls has 0.0809 of fights past 7 turns. That is the stall tail.

A matching wall does buy time when the holder spends the action on it and the attacker stays in that category. In the soak (the defender never attacks), Ember Wall adds 2.0 turns against melee and 0.0 against ranged. Blockade adds 2.33 melee turns and pushes that soak from 5.0 turns to 7.33, which is past the 7-turn line, at 0.259 turns per AP. A ranged barrier adds about 1 turn and does nothing to melee. The wrong category is a blank card.

**PROPOSAL.** Keep the current wall numbers. Do not raise percents, and do not give a block a second hit. If an HP change ships later, use the smaller 18-to-14 taper beside these numbers, and expect 2v2 to stay a 2-turn median. The full 36-to-28 taper plus a stronger wall is the cell that grows the long fights.

The shipped CPU does not cast these moves. Aggressive scores a non-damaging action at 0.1 and a damaging action off damage-per-AP [W3-AI-AGG]. No checked-in encounter assigns Defensive [W3-NO-DEF-ASSET]. The live CPU is the "no walls" column.

## What is already in the snapshot

Three 2026-10-31 chemistry decisions are in the code. `TryGetReaction` uses `SignatureChemistryRules` and treats a Backlash cell as retired [W3-SIG-RULES] [W3-SIG-BACKLASH]. Each attacking type has one output. Meme has none. Firewall is not a chemistry output [W3-SIG-MEME] [W3-SIG-NO-FIREWALL]. There is no chemistry mode switch [W3-NO-MODE]. The sim's "current" and "signature-only" columns are the same ruleset. A second column would duplicate every cell.

Prime and Surge stay off. `enableChainMarks` defaults false and the resolver asset omits the field [W3-NO-MODE] [W3-ASSET-CHEM].

The HP taper is not on the species. Keyper is still 102 HP, Blockwyrm and Cofi are still 168, Ghost is 0 [W3-HP-keyper] [W3-HP-blockwyrm] [W3-HP-cofi] [W3-HP-ghost]. Seventeen playable bodies run 102 to 168 [W3-HP-RANGE].

The cost-curve proposals are not on the rows. Bulwark Blow is still power 50 at 3 AP, striking with Melee Defense [W3-BULWARK]. Transaction Tax still steals 1 AP [W3-TAX]. Cryo Ray's Speed −2 is still 25% [W3-CRYO]. The four typed power-34 commons are absent [W3-NO-TAPS].

The burst-ceiling ratio is not in the calculator. Damage is still `power * (atk / def) * levelFactor * randomRoll + 1` [W3-RATIO-LINEAR] [W3-MIN-DMG].

The decided wall rules from 2026-10-20 are on the data and in the resolver. See section (b).

## (b) Status of the earlier walls findings

The October 20 analysis described unlimited hit budgets, a full-absorb Ember Wall, an invisible Blockade, and stacking percent windows. The PvP redesign's Protect / Screen / Shield package was a proposal. The tiered v2 document then recorded Cronus's decision: walls are melee, barriers are ranged, one hit, two turns, recharge 1 (authored as 2), one block per Chainling, PRIOR on the family, Guard Posture leaves the family and becomes Armor. That decision is what the snapshot runs. The Protect package is obsolete.

| Earlier finding | Status now | Where |
| --- | --- | --- |
| Hit budget −1 on Blockade, Ash Guard, Compound Guard, Ice Wall | Obsolete. `AddBlock` forces `hitsRemaining = 1` | [W3-ADDBLOCK-HITS1] |
| Ember Wall is a 3-hit full absorb with an AP drain | Obsolete. Mid Wall, 50% of one melee hit, drain on consume | [W3-MOVE-ember_wall-util] [W3-NO-ABSORB-ember_wall] |
| Blockade stack key `blockade`, blank sound id, invisible to wall UI | Fixed for the tag and the sound. Stack key and `wallSfxId` are `wall_blockade` | [W3-MOVE-blockade-util] [W3-SFX-blockade] |
| Wall tag is a substring, so Chemistry Firewall counts and Blockade does not | Fixed. Tags match the `wall_` / `barrier_` prefix | [W3-PREFIX] [W3-NO-SUBSTRING] |
| Every wall sprite is unauthored | Still open. All nine family assets, plus Guard Posture, have `wallSprite` fileID 0 | [W3-SPRITE-ember_wall] and the other `W3-SPRITE-*` ids |
| A 3 AP wall cannot be cast on turn 1 | Still true for Blockade, and it is the decided Greater trade. Ice Wall is 2 AP | [W3-MOVE-blockade-ap] [W3-MOVE-ice_wall-ap] [W3-AP-CONST] |
| Ice Wall expires at the end of the turn it is cast | Fixed. Turn budget 2, PRIOR, recharge authored 2 | [W3-MOVE-ice_wall-util] [W3-MOVE-ice_wall-prior] [W3-RECHARGE-TEXT] |
| Ice Wall text says "if you are faster" while the holder is checked | Fixed on the card. The grant fires when the holder is faster, once, on consume | [W3-MOVE-ice_wall-one] [W3-ICE-GRANT] [W3-ICE-BIND] |
| Two different percent walls stack | Superseded. A second block is denied at selection. Passives and Armor still multiply | [W3-ELIG-ACTIVE] [W3-ELIG-QUEUED] [W3-ELIG-ALL] |
| `Ignore Walls` ignores barriers and leaves percent walls | Changed by decision D1, and the code matches D1. 4.8-a and 4.3-b set a guaranteed first-hit bypass. The bypass skips block mitigation and does not consume the block. Armor still applies | [W3-BYPASS-43] [W3-BYPASS-FLAG] [W3-CONSUME-SKIP] |
| DoT, statuses, and chemistry go through walls | Still true, and DoT is now narrated | [W3-DOT-EVENT] [W3-NARR-DOT] |
| Wall timers run after status ticks | Fixed. Mitigation timers run before `ProcessEndOfTurn` | [W3-TIMERS-BEFORE-STATUS] |
| Walls stick to the bench | Fixed. `ResolveSwap` clears them (CombatResolver.cs:7071). KO clears them. The bench ticks recharge only | [W3-SWAP-CLEAR] [W3-KO-CLEAR] [W3-BENCH-RECHARGE] |
| Four "barrier" moves have empty breaker opcodes | Still open as text. Under the 1-hit rule a matching hit already consumes the block, so the old hole is smaller. See (f) | [W3-BARRAGE-baseline_barrage] and the other `W3-BARRAGE-*` ids |
| Core Breach, catalog-only `ignoreMitigation` | Not in the CSV. The EditMode test name exists. `ignoreMitigation` would also skip the consume | [W3-NO-CORE] [W3-TEST-CoreBreach_IgnoresArmorAndBlock_ConsumesNeither] [W3-IGNORE-SKIP-CONSUME] |
| Lattice Guard at 1 AP | Fixed. Lattice Barrier, 2 AP, 40% ranged, 20% reflect of prevented damage | [W3-MOVE-lattice_guard-ap] [W3-MOVE-lattice_guard-util] |
| Ash Guard must stay out of Cinislug | Kept. Ash Barrier is in no pool | [W3-POOL-ash_guard] |
| Guard Stance stays out of pools | Kept. MeleeDef +2, no wall opcode | [W3-STANCE] |
| Full absorb should still grant reactive AP | Obsolete. The family has no full absorb. Ice Wall's AP is bound to the block consume | [W3-ICE-BIND] |
| One wall-tagged percent source, a new cast replaces the old | Superseded by denial at selection. A passive or modifier origin may override | [W3-OVERRIDE-ORIGIN] [W3-SAFETY-NET] |
| AI should cast the wall on the ally who will be hit | Still open. Score exists. Aggressive does not take it. Defensive only looks once an ally is under 40% HP, and the bank for a block above 50% that costs more than 2 AP does not then spend Blockade | [W3-AI-SCORE] [W3-AI-ESTIMATE] [W3-AI-BANK] [W3-AI-DEF-40] [W3-AI-DEF-BANK] |
| `CheckBarrierBypass` comment still says chemistry advantage bypasses | Still open, and the comment now sits on `ResolveWallStrikeApDrain` (CombatResolver.cs:7455). The bypass method does not read its chemistry argument | [W3-BYPASS-COMMENT] [W3-BYPASS-CHEM-UNUSED] |
| Spec cap of 30% and "multi-hit is the counter" | The cap in data is 1.0. Multi-hit is a counter again, because hit 1 consumes the block and later hits are full | [W3-ASSET-CHEM] [W3-TEST-Block_MitigatesTierPercent_OnOneHit_ThenConsumed] |
| Protect + category Screens + HP Shields (the first PvP redesign) | Obsolete. The tiered decision replaced it, and the tiered decision is what shipped | section 1 of `WALLS_BARRIERS_PVP_REDESIGN_V2.md`, matched by `W3-MOVE-*` |
| V2 open item: Armor + Blockade needs a combined floor | Still open, and idle. Guard Posture is in no pool, so the stack is not in a learnable kit | [W3-POOL-guard_posture] |
| V2 open item: scripted Memory Leak holding a lone Blockwyrm | Not a wall rule. Left for AP denial | |
| Chemistry Firewall narrates as a move wall | Obsolete. Block's signature is Anchored, and the wall tag is a prefix | [W3-SIG-Block] [W3-PREFIX] |

## (c) Inventory

Learnable pools below are `SpeciesMovePools.csv`. Wild pools still satisfy the 3+1+strict-signature rule. Starters keep a unique top rarity. Ghost and Cofi stay outside it [W3-POOL-RULE]. No recommendation below changes membership.

Family moves. All eight are SingleAlly, PRIOR, recharge authored 2 (the card says Recharge 1), one hit, two turns. The card line "Only one Wall or Barrier can be on a Chainling at a time" is on each row.

| MoveId | Name | Kind | Type | Rarity | AP | % | Category | Extra | Pools | End to end |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `ember_wall` | Ember Wall | Wall, Mid | Burned | Legendary | 2 | 50 | Melee | 1 AP drain on consume | Cinislug, and it is the flagship | Data, resolver, eligibility, narration. Sprite empty. Manifest not in this zip |
| `blockade` | Blockade | Wall, Greater | Block | Uncommon | 3 | 60 | Melee | none | Blockwyrm | Same. Sound id `wall_blockade` is set. Sprite empty |
| `ice_wall` | Ice Wall | Wall, Mid | Frozen | Uncommon | 2 | 40 | Melee | +1 AP to the holder if the holder is faster, once | Gilarime | Same |
| `barrier_wall` | Buffer Barrier | Barrier, Lower | None | Uncommon | 1 | 25 | Ranged | none | Humpacked | Same. Typeless, under Vapor's 30% |
| `vapor_barrier` | Vapor Barrier | Barrier, Lower | Gas | Uncommon | 1 | 30 | Ranged | none | none | Catalog only |
| `compound_guard` | Compound Barrier | Barrier, Mid | Staked | Uncommon | 2 | 35 | Ranged | MeleeDef +1 on the target. The stage is not cleared when the barrier ends | Rattlestake, Cofi Lootwak | Same. Cofi is outside the pool rule |
| `ash_guard` | Ash Barrier | Barrier, Mid | Burned | Uncommon | 2 | 35 | Ranged | heal 5% max HP on cast | none | Catalog only |
| `lattice_guard` | Lattice Barrier | Barrier, Mid | Shard | Uncommon | 2 | 40 | Ranged | attacker takes 20% of the damage the barrier prevented | none | Catalog only |

[W3-MOVE-ember_wall-name] through [W3-MOVE-lattice_guard-util], [W3-POOL-ember_wall] through [W3-POOL-lattice_guard], [W3-COMPOUND-STAGE], [W3-ASH-HEAL], [W3-FLAG-ember_wall].

Armor, not a block. It does not grey out a block target.

| MoveId | Name | Type | Rarity | AP | Effect | Pools |
| --- | --- | --- | --- | --- | --- | --- |
| `guard_posture` | Guard Posture | None | Common | 1 | `MitigationWindow:25%:2:1:armor_guard_posture`. Any category, 1 hit, 2 turns, no recharge, self | none |

[W3-ARMOR-guard] [W3-POOL-guard_posture]

Passives that mitigate. They stack with a block by multiplication. They are not wall tags.

| MoveId | What the snapshot does | Pool |
| --- | --- | --- |
| `immutable_ledger` | Payload empty. Resolver fallback: first hit of the turn is 20% less, and that hit grants +1 AP. Blockwyrm's flagship | Blockwyrm |
| `defensive_reflex` | Authored 20% on any contact, and drain 1 AP from self at end of turn | none |
| `firewall_passive` | Authored 25% on projectile hits | none |
| `shattered_armor` | Payload empty. On a super-effective hit, hardcoded 5% mitigation for the turn (`hitsRemaining` −1) and +1 AP | none |
| `gecko_guard` | Below 50% HP, MeleeDef +2 and Speed +1 once. Not a wall | not a wall move |

[W3-LEDGER-EMPTY] [W3-LEDGER-HARD] [W3-REFLEX] [W3-FIREWALL-P] [W3-SHATTER-EMPTY] [W3-SHATTER-HARD] [W3-GECKO] [W3-POOL-ledger] [W3-POOL-reflex] [W3-POOL-firewallp] [W3-POOL-shatter]

Lookalikes. Guard Stance is MeleeDef +2 on self, Common, 1 AP, no pool [W3-STANCE]. Proof Shield applies Encrypted Seal, no mitigation opcode, no pool [W3-PROOF].

Moves whose text still talks about barriers, with an empty utility:

| MoveId | Name | Type | Rarity | AP | Power | Hits | Contact | Pool |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `baseline_barrage` | Pellet Storm | None | Uncommon | 3 | 10 | 2–3 | Ranged, all enemies | none |
| `baseline_multi_strike` | Rapid Pummel | None | Common | 2 | 8 | 2–5 | Melee | none |
| `guardbreaker_combo` | Breach Rush | None | Common | 2 | 10 | 3–4 | Melee | none |
| `refined_barrage` | Ricochet Storm | None | Uncommon | 3 | 12 | 2–3 | Ranged, all enemies | none |

[W3-BARRAGE-baseline_barrage] [W3-BARRAGE-baseline_multi_strike] [W3-BARRAGE-guardbreaker_combo] [W3-BARRAGE-refined_barrage]

Modifiers that still touch mitigation or old barriers. Resolver branches exist for each section id below [W3-MOD-4.3-b] through [W3-MOD-7.1-b].

| Id | Name | Rarity | What it does now |
| --- | --- | --- | --- |
| 4.3-b | Wallbreaker | Legendary | PRIOR, and the first hit bypasses a block without consuming it |
| 4.8-a | Ignore Walls | Epic | Same bypass, no PRIOR on the row |
| 4.6-a | Slipstream | Rare | 20–35% chance of that first-hit bypass |
| 4.7-a | Bleedthrough | Epic | 20–35% of damage penetrates old barrier absorption |
| 6.7-a | Afterguard | Uncommon | After a hit, a 1-hit `BarrierInstance` for 2 turns |
| 6.7-b | Double Guard | Rare | A 2-hit `BarrierInstance` for 3 turns |
| 6.7-c | Threshold Guard | Epic | A damage pool of 15–25% max HP for 2 turns |
| 6.3-c | Grit Guard | Rare | Below 30% HP, 15–25% mitigation |
| 6.4-a | Brace | Common | On swap in, 10–15% |
| 6.4-d | Cover Ally | Uncommon | On swap in, an ally gains 8–12% |
| 6.4-g | Fade Guard | Uncommon | On swap out, the replacement gains 5–10% |
| 6.8-e | Sparse Ward | Uncommon | Mitigation per empty bench slot |
| 7.1-b | Shield Link | Rare | An ally gains 12–18% for the rest of this turn |

The 6.7 rows still call `AddBarrier`. They do not go through `AddBlock`, so the one-block rule does not see them [W3-67-BARRIER]. Shield Link, Brace, Grit Guard, and Sparse Ward use `AddMitigationSource` with a `Modifier.` tag. That tag is not a `wall_` / `barrier_` prefix, so the wall chip stays quiet. They are the Armor round's list. This round does not move them.

Engine constants the sim uses: advantage 1.2, disadvantage 0.8, mitigation floor 0.10, single-source cap 1.0, STAB off, progression factor 1, random 0.85–1.0, 2 AP per turn, cap 10, exclusive barriers flag still 1 [W3-ASSET-CHEM] [W3-AP-CONST]. Minimum final damage defaults to 1, so a percent block cannot zero a hit [W3-MIN-DMG]. Burn is 6% max HP, or 12% at tier II [W3-BURN-CONST]. Exposed is 1.15 on the granting hit [W3-EXPOSED]. Cycle growth is 5% of base HP per cycle and +1 per cycle on the other stats [W3-PROG].

## (d) Measurement

`walls_barriers_v3_sim.py`. Seventeen playable species, Ghost and Cofi left out. No species has a second type. Mid is cycle 2 with no IVs and no picks. Late is cycle 5, IV 5, two HP picks, two picks on the higher attack, one pick on that defense. The taper is `36 − 8 × (HP − 102) / (168 − 102)`, applied to base HP before cycle growth. The half taper is the same line with 18 and 4. Bosses stay out. Roll is 0.925. Crits, STAB, potency stamps, and accuracy misses are off. Jammed's accuracy drop is not modelled. Chemistry is the live signature table, including Rugged, Drained's regen cut, Slowed, Exposed on the granting hit, Shattered's chip and defense drop, Taxed, Discount, Anchored, Splinter, Pumped, and Drip.

Turn order is PRIOR, then normal, each sorted by Speed. Every family wall is PRIOR, so it resolves before a normal attack in the same turn. Casting it spends the action. Recharge authored 2 means the move is legal again on the turn after next. One block per Chainling. A block ticks down at end of turn before the burn. A matching hit consumes one hit; a multi-hit's later hits are full; the other category ignores it. The pilot casts a wall when the prevented damage on the focused ally is at least 15% of that ally's current HP, the category matches, and the caster is not giving up a kill. The attacker switches category when another affordable move is at least 70% of the blocked move's power. This is a pilot. It is not Aggressive.

Cap is 12. A fight still going at 12 counts as 13 in the median. A wall-loop is 4 or more wall casts and a first KO after turn 7. Stall, for this round, is a median past 7, a by-turn-2 problem that flips into a large over-7 share, or that loop flag.

Unit checks inside the sim all passed: equal-stat power 40 is 38, 50% mitigation makes it 19, 90% mitigation stops at the floor of 4, a ranged hit leaves a melee wall up, a melee hit consumes it, a 2-hit move consumes on hit 1, and Ember's drain whiffs when the attacker has 0 AP left after paying for the move.

### Roster grid

272 ordered pairs per cell. Share columns are fractions of those 272.

| policy | HP | band | format | median KO | by turn 2 | over 7 | unfinished | wall casts | wall-loop |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| none | live | mid | 1v1 | 3.0 | 0.4118 | 0.0 | 0.0 | 0.0 | 0.0 |
| none | live | mid | 2v2 | 2.0 | 0.9191 | 0.0 | 0.0 | 0.0 | 0.0 |
| none | live | late | 1v1 | 3.0 | 0.2279 | 0.0074 | 0.0 | 0.0 | 0.0 |
| none | live | late | 2v2 | 2.0 | 0.8162 | 0.0 | 0.0 | 0.0 | 0.0 |
| none | taper | mid | 1v1 | 3.0 | 0.2353 | 0.0147 | 0.0 | 0.0 | 0.0 |
| none | taper | mid | 2v2 | 2.0 | 0.7868 | 0.0 | 0.0 | 0.0 | 0.0 |
| none | taper | late | 1v1 | 4.0 | 0.0882 | 0.0515 | 0.0 | 0.0 | 0.0 |
| none | taper | late | 2v2 | 2.0 | 0.5956 | 0.0 | 0.0 | 0.0 | 0.0 |
| none | half | mid | 1v1 | 3.0 | 0.3162 | 0.0074 | 0.0 | 0.0 | 0.0 |
| none | half | mid | 2v2 | 2.0 | 0.8676 | 0.0 | 0.0 | 0.0 | 0.0 |
| none | half | late | 1v1 | 4.0 | 0.1765 | 0.0294 | 0.0 | 0.0 | 0.0 |
| none | half | late | 2v2 | 2.0 | 0.7279 | 0.0 | 0.0 | 0.0 | 0.0 |
| current | live | mid | 1v1 | 3.0 | 0.4044 | 0.0221 | 0.0 | 0.39 | 0.0221 |
| current | live | mid | 2v2 | 2.0 | 0.8603 | 0.0 | 0.0 | 0.522 | 0.0 |
| current | live | late | 1v1 | 3.0 | 0.2132 | 0.0588 | 0.0 | 0.39 | 0.0147 |
| current | live | late | 2v2 | 2.0 | 0.8088 | 0.0 | 0.0 | 0.544 | 0.0 |
| current | taper | mid | 1v1 | 3.0 | 0.2206 | 0.0515 | 0.0 | 0.397 | 0.0147 |
| current | taper | mid | 2v2 | 2.0 | 0.7721 | 0.0 | 0.0 | 0.596 | 0.0 |
| current | taper | late | 1v1 | 4.0 | 0.0882 | 0.0809 | 0.0 | 0.397 | 0.0368 |
| current | taper | late | 2v2 | 2.0 | 0.5882 | 0.0 | 0.0 | 0.588 | 0.0 |
| current | half | mid | 1v1 | 3.0 | 0.3162 | 0.0441 | 0.0 | 0.39 | 0.0294 |
| current | half | mid | 2v2 | 2.0 | 0.8235 | 0.0 | 0.0 | 0.544 | 0.0 |
| current | half | late | 1v1 | 4.0 | 0.1691 | 0.0882 | 0.0 | 0.426 | 0.0221 |
| current | half | late | 2v2 | 2.0 | 0.6912 | 0.0 | 0.0 | 0.551 | 0.0 |
| proposed | live | mid | 1v1 | 3.0 | 0.4044 | 0.0368 | 0.0 | 0.434 | 0.0368 |
| proposed | live | mid | 2v2 | 2.0 | 0.8603 | 0.0 | 0.0 | 0.566 | 0.0 |
| proposed | live | late | 1v1 | 3.0 | 0.2132 | 0.0588 | 0.0 | 0.463 | 0.0368 |
| proposed | live | late | 2v2 | 2.0 | 0.7868 | 0.0 | 0.0 | 0.61 | 0.0 |
| proposed | taper | mid | 1v1 | 3.0 | 0.2206 | 0.0588 | 0.0 | 0.485 | 0.0368 |
| proposed | taper | mid | 2v2 | 2.0 | 0.7647 | 0.0 | 0.0 | 0.662 | 0.0 |
| proposed | taper | late | 1v1 | 4.0 | 0.0882 | 0.0882 | 0.0 | 0.456 | 0.0368 |
| proposed | taper | late | 2v2 | 2.0 | 0.5882 | 0.0 | 0.0 | 0.61 | 0.0 |
| proposed | half | mid | 1v1 | 3.0 | 0.3088 | 0.0441 | 0.0 | 0.434 | 0.0368 |
| proposed | half | mid | 2v2 | 2.0 | 0.8088 | 0.0 | 0.0 | 0.603 | 0.0 |
| proposed | half | late | 1v1 | 4.0 | 0.1691 | 0.0882 | 0.0 | 0.522 | 0.0441 |
| proposed | half | late | 2v2 | 2.0 | 0.6838 | 0.0 | 0.0 | 0.691 | 0.0 |
| twohit | live | mid | 1v1 | 3.0 | 0.3897 | 0.0221 | 0.0 | 0.449 | 0.0221 |
| twohit | live | mid | 2v2 | 2.0 | 0.8456 | 0.0 | 0.0 | 0.559 | 0.0 |
| twohit | live | late | 1v1 | 3.0 | 0.2132 | 0.0662 | 0.0074 | 0.419 | 0.0221 |
| twohit | live | late | 2v2 | 2.0 | 0.7794 | 0.0 | 0.0 | 0.596 | 0.0 |
| twohit | taper | mid | 1v1 | 3.0 | 0.2206 | 0.0662 | 0.0074 | 0.441 | 0.0221 |
| twohit | taper | mid | 2v2 | 2.0 | 0.75 | 0.0 | 0.0 | 0.662 | 0.0 |
| twohit | taper | late | 1v1 | 4.0 | 0.0882 | 0.0882 | 0.0074 | 0.426 | 0.0368 |
| twohit | taper | late | 2v2 | 2.0 | 0.5809 | 0.0 | 0.0 | 0.625 | 0.0 |
| twohit | half | mid | 1v1 | 3.0 | 0.3015 | 0.0441 | 0.0074 | 0.441 | 0.0294 |
| twohit | half | mid | 2v2 | 2.0 | 0.8088 | 0.0 | 0.0 | 0.603 | 0.0 |
| twohit | half | late | 1v1 | 4.0 | 0.1691 | 0.0882 | 0.0074 | 0.449 | 0.0221 |
| twohit | half | late | 2v2 | 2.0 | 0.6838 | 0.0 | 0.0 | 0.588 | 0.0 |

`proposed` raises percents inside the decided bands and leaves Ember at 50% and Buffer at 25%, so typed stays ahead of typeless. `twohit` gives every block 2 hits and reopens the decided one-hit rule. It is a sensitivity, and it is not the recommendation.

Reading the grid:

- No wall policy moves a median. 1v1 stays 3 at mid and 3 or 4 at late. 2v2 stays 2 in every cell, including the full taper.
- The taper is what cuts the by-turn-2 share. Walls shave a few hundredths.
- Current walls on live HP already create a small loop share (0.0221 of mid 1v1). The full taper plus current walls raises late 1v1 over-7 to 0.0809. **PROPOSAL** percent raises push that same cell to 0.0882 and push Rattlestake's own mid 1v1 loop share to 0.1875, because Compound Barrier is cast more often and its MeleeDef +1 stays after the barrier ends.
- `twohit` leaves 2v2 at median 2 and leaves 0.0074 of several 1v1 cells unfinished at the cap. That is the stall signal for reopening the one-hit rule. Do not ship it.
- Ember's drain, across the 272 mid 1v1 fights with current walls: 14 whiffs and 12 lands. In mid 2v2: 24 whiffs and 8 lands. The attacker has usually spent the AP on the swing.

### Soak: turns of life, mid, live HP, current numbers

The defender only walls or passes. The attacker uses their kit. Figures are the mean of Crackett, Kitsauto, and Kodiax (melee) or Forkrook, Gilarime, and Marrowhead (ranged). `no` is the death turn with no wall. `yes` is the death turn when the wall is used whenever it matches. `turns_per_ap` is the added turns divided by AP spent on the wall.

| Wall | Holder | AP | Melee no → yes (delta) | AP spent | Turns per AP | Ranged no → yes (delta) |
| --- | --- | --- | --- | --- | --- | --- |
| Ember Wall | Cinislug | 2 | 4.33 → 6.33 (2.0) | 6.66 | 0.300 | 3.33 → 3.33 (0.0) |
| Blockade | Blockwyrm | 3 | 5.0 → 7.33 (2.33) | 9.0 | 0.259 | 6.67 → 6.67 (0.0) |
| Ice Wall | Gilarime | 2 | 5.0 → 6.67 (1.67) | 6.66 | 0.251 | 5.0 → 5.0 (0.0) |
| Buffer Barrier | Humpacked | 1 | 4.0 → 4.0 (0.0) | 0 | 0 | 4.33 → 5.33 (1.0) |
| Compound Barrier | Rattlestake | 2 | 3.33 → 3.33 (0.0) | 0 | 0 | 4.0 → 5.0 (1.0) |
| Vapor Barrier | on Humpacked, unlearned | 1 | 4.0 → 4.0 (0.0) | 0 | 0 | 4.33 → 5.33 (1.0) |
| Ash Barrier | on Cinislug, unlearned | 2 | 4.33 → 4.33 (0.0) | 0 | 0 | 3.33 → 4.33 (1.0) |
| Lattice Barrier | on Marrowhead, unlearned | 2 | 2.67 → 2.67 (0.0) | 0 | 0 | 2.67 → 4.33 (1.67) |
| Guard Posture | on Blockwyrm, unlearned | 1 | 5.0 → 6.33 (1.33) | 6.33 | 0.210 | 6.67 → 8.67 (2.0) |

Blockade's melee soak crosses 7 (7.33). Guard Posture's ranged soak crosses 7 (8.67) because it has no recharge and works on both categories. Guard Posture is not in a pool. **PROPOSAL:** leave it there. Late soaks are longer by about one more turn on the melee walls (Ember's melee delta becomes 3.0, from 5.0 to 8.0) and stay inside one extra turn on the barriers.

**PROPOSAL** percents at mid add nothing to Ember or Blockade's soak delta (Ember stays 2.0, Blockade stays 2.33). Ice goes from 1.67 to 2.0. Compound and Ash go from 1.0 to 1.67. Lattice goes from 1.67 to 2.0. That is a fraction of a turn in a soak where the attacker never leaves the matching category, paid for with a higher loop rate once the defender also has to fight.

### Wall users, when they are the defender

Each row is that species as side B against the other 16, mid, live HP, 1v1. `b` is the median turn that side dies (13 means they were still up when the fight ended, usually because they won). `ko` is the median first KO.

| Holder | Policy | b | ko | by turn 2 | over 7 | loop | wall casts |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Cinislug | none | 3.0 | 3.0 | 0.125 | 0.0 | 0.0 | 0.0 |
| Cinislug | current | 4.0 | 3.0 | 0.125 | 0.0625 | 0.0625 | 1.0 |
| Blockwyrm | none | 13.0 | 3.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| Blockwyrm | current | 13.0 | 3.5 | 0.0 | 0.0625 | 0.0625 | 0.938 |
| Gilarime | none | 13.0 | 3.0 | 0.3125 | 0.0 | 0.0 | 0.0 |
| Gilarime | current | 13.0 | 3.0 | 0.3125 | 0.0 | 0.0 | 0.5 |

Ember buys Cinislug about one turn of personal survival and does not change the by-turn-2 share. Blockade makes Blockwyrm's fights slightly longer because Blockwyrm spends the action, and Blockwyrm was not the one dying. Ice Wall does not move Gilarime's median at all.

One scripted 2v2, not a sample: the holder plus Kitsauto versus Crackett plus Forkrook. Cinislug's line is still a turn-2 KO with or without Ember (one wall cast, holder down on turn 3 at mid live). Rattlestake's line moves the holder's death from turn 3 to turn 4 and the first KO stays on turn 2. The wall covers one category. The other attacker does not care.

## (e) AI

`AIHelpers.EstimateDamage` is `power * (attack / 100) * average hits * accuracy` [W3-AI-ESTIMATE]. It does not read defense, the +1, chemistry, a wall, or an attack-stat override. Bulwark Blow is scored from Melee Attack.

`ScoreBlockValue` multiplies that estimate by the block percent and returns it when the prevented amount is at least 15% of the target's current HP [W3-AI-SCORE]. The target loop does not ask which ally the enemy will hit. Because the estimate ignores the defender, every ally scores the same, and the first legal slot wins a tie.

`GetLegalActions` does emit one block action per legal ally [the call at AIHelpers.cs:43]. Aggressive then throws that score away and keeps any damaging move [W3-AI-AGG]. The default CPU personality on `CombatBattleController` is Aggressive [W3-CPU-DEFAULT]. Authoritative encounters in this snapshot do not assign Defensive [W3-NO-DEF-ASSET].

Defensive and Utility call `ShouldBankForGreaterBlock` [W3-AI-DEF-BANK]. The bank requires mitigation above 0.50 and a cost above 2 AP [W3-AI-BANK]. Ember is 50%, so it never banks. Blockade is 60% and 3 AP, so it banks. On the following turn the block is affordable, the bank returns false, and Defensive attacks unless an ally is under 40% HP [W3-AI-DEF-40]. Utility returns the block's score directly [W3-AI-UTIL-BLOCK], which can lose to a damaging move scored from the same blind estimate. Cofi is the Utility species in the earlier AI writeup. Cofi's wall is Compound Barrier at 35%, which also fails the bank test.

**PROPOSAL.** Do not assign Defensive in order to make walls show up. A pilot who does cast them still leaves 2v2 at median 2. The estimate fix belongs to the AI v3 handoff. This round does not add a second scorer.

## (f) Counterplay

Every live block has a counter that already exists. None of them need a new named status.

| Wall | What answers it | Notes |
| --- | --- | --- |
| Melee wall (Ember, Blockade, Ice) | A ranged move. The block does not see it | The soak delta on the wrong category is 0.0 |
| Ranged barrier (Buffer, Vapor, Compound, Ash, Lattice) | A melee move | Same |
| Either, if the foe has only one category | The second hit of a multi-hit, or the partner in 2v2 | Hit 1 pays the percent and consumes the block. Later hits are full. Unit test `UNIT-multi-break` |
| Either | DoT. Rugged and Kindled tick after the block timer and ignore the block | Narrated [W3-DOT-EVENT] [W3-NARR-DOT] |
| Either | The other attacker | The scripted 2v2 stays on turn 2 |
| Either | 4.8-a Ignore Walls, 4.3-b Wallbreaker, 4.6-a Slipstream | First hit skips the percent and leaves the block up [W3-BYPASS-43] [W3-CONSUME-SKIP] |
| Either | Bot's Drained, which cuts the next regen | That is the AP-denial type. A wall that costs 2 or 3 is the action Drained is aimed at |
| Armor (Guard Posture), if it is ever learned | `ignoreMitigation`, which no move has | Stamps 4.8-a do not skip Armor [W3-BYPASS-FLAG] |

Rapid Pummel's description is now accurate without an opcode: it is 2 to 5 melee hits, and a melee wall dies on hit 1. Pellet Storm and Ricochet Storm are the same shape for a barrier. Breach Rush's name says it shreds, and today hit 1 still pays the percent.

**PROPOSAL.** Build that difference onto the empty moves, catalog only, no pool edit. The first hit ignores the block percent and consumes the block. Armor still applies. Later hits are ordinary. Do not add `core_breach`. `ignoreMitigation` skips every mitigation source and skips the consume [W3-IGNORE-SKIP-CONSUME], which is a different and harsher effect than the name Breach Rush needs. Do not put any of the four into a pool. The pools are full and legal [W3-POOL-RULE].

6.7 stamp barriers are the messy counterplay. They are a second hit-pool on `BarrierInstance`, and a block can be up at the same time [W3-67-BARRIER]. **PROPOSAL.** Leave them for the Armor round. Do not let a survivability pass add another layer beside them.

Ember's drain is a poor counter to the attacker. It fires after the attacker has paid, and it whiffs at 0 AP (14 whiffs, 12 lands, mid 1v1). **PROPOSAL.** Leave the 1. Making it cut the next regen would copy Bot's Drained onto a Burned signature.

## (g) PROPOSALS

Ranked. Learn-pool membership stays put. Rarity and type stay put. The decided shape stays: melee wall, ranged barrier, one hit, two turns, recharge 1, one block, PRIOR, Guard Posture as Armor.

1. **PROPOSAL. No percent, AP, duration, or hit-budget change on the eight family moves or on Guard Posture.** The roster median does not move when they are cast well. Raising percents inside the tier bands adds a fraction of a soak turn and raises Rattlestake's loop share to 0.1875. A second hit leaves 2v2 at median 2 and leaves fights unfinished at the cap.

2. **PROPOSAL. If an HP change ships, ship the half taper (18% at 102 HP down to 14% at 168 HP, bosses out) beside the current walls, and do not also raise walls.** Full taper, no walls, already does the real by-turn-2 cut (mid 1v1 0.4118 → 0.2353) and keeps over-7 at 0.0147. Full taper plus current walls moves that over-7 share to 0.0515 at mid and 0.0809 at late. Half taper plus current walls holds mid 1v1 by-turn-2 at 0.3162, the same as the half taper alone, with over-7 at 0.0441. 2v2 median stays 2.0 in every one of these cells. Walls are not what gets 2v2 off turn 2.

3. **PROPOSAL. Build the empty breaker text on three catalog moves, and stop there.** `guardbreaker_combo` (Breach Rush, Moves.csv:16), `baseline_barrage` (Pellet Storm, Moves.csv:9), `refined_barrage` (Ricochet Storm, Moves.csv:21). First hit: skip block mitigation, consume the block, leave Armor. No new status, no `ignoreMitigation`, no pool row. Rapid Pummel (Moves.csv:11, hits 2–5) needs no opcode. The first melee hit already breaks a one-hit wall, and the hits after it are full. This does not lengthen fights. It makes the name true on the hit that breaks the block.

4. **PROPOSAL. Leave Compound Barrier's MeleeDef +1 as a stage.** It outlives the barrier, which is why extra casts stall. Do not raise the 35%. Do not tie the stage's lifetime to the barrier. That would be a second rule on one move.

5. **PROPOSAL. Leave Ember's drain at 1, and leave it able to whiff at 0 AP.** Do not retarget it onto the next regen.

6. **PROPOSAL. Leave the CPU on Aggressive.** Do not assign Defensive so that Blockade appears. The bank-then-don't-spend bug matters only if that personality is assigned. It is not [W3-NO-DEF-ASSET].

7. **PROPOSAL. Sprites stay an art pass.** Sound ids are populated, including Blockade [W3-SFX-blockade]. Every `wallSprite` is fileID 0. Narration already has the break line and the fade line [W3-NARR-BROKE] [W3-NARR-FADED].

8. **PROPOSAL. Delete or move the stale bypass comment** on `ResolveWallStrikeApDrain` (CombatResolver.cs:7455). Chemistry does not bypass. The method that checks bypass does not read chemistry [W3-BYPASS-CHEM-UNUSED].

Out of scope, on purpose: the burst-ceiling ratio, Bulwark Blow to 2 AP, Transaction Tax as a drain, the typed power-34 commons, a new Core Breach row, and any learn-pool edit.

## (h) Implementation handoff

Paste-ready. The implementer does not commit or push. Line endings on edited text and CSV files are CRLF. Do not edit `Docs/GameTheory/`, `AgentScripts/`, or `Supabase/supabase/.temp/`. Re-export `gameplay-manifest.json` once, at the end, only if Phase B lands. Phase A touches no gameplay data, so it does not re-export.

### Phase A — comment only

File: `Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs`, the doc comment immediately above `ResolveWallStrikeApDrain` (snapshot line 7455).

Remove the sentence that lists chemistry advantage as a bypass source. The bypass list lives on `CheckBarrierBypass` (snapshot line 7579), and that method does not read `chemResult`.

Acceptance: `rg -n "chemistry advantage" Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs` returns no line. `CheckBarrierBypass` still returns on Relay, Unsealed, and `barrierBypassChance`. No CSV edit. No manifest export.

### Phase B — breaker opcode, only if Cronus accepts proposal 3

Add one resolve flag, name it for what it does: the first hit skips block mitigation and still consumes the block. Do not reuse `ignoreMitigation`. That flag zeros every mitigation source and the resolver skips `ConsumeMitigationHitBudgets` when it is set.

Wire it in `CombatResolver` where `bypassBlockMitigation` is set (snapshot line 2395) and where `consumeBlocks: !bypassBarrier` is passed (snapshot line 2429). For this flag, on hit index 0: skip `blockKind != None` sources, still consume the block, still apply Armor and other non-block mitigation.

Data, CRLF, these rows only:

- `Docs/Specs/Combat/Data/Moves.csv` line 16, `guardbreaker_combo`. Keep power 10, AP 2, hits 3–4, type None, rarity Common, no pool edit. Set the new flag.
- Line 9, `baseline_barrage`. Same flag. Keep the spread.
- Line 21, `refined_barrage`. Same flag.

Do not edit `SpeciesMovePools.csv`. Do not add `core_breach`. Do not change `baseline_multi_strike` (Moves.csv:11, hits 2–5). That move already breaks a one-hit wall on the first hit.

Reimport the three move assets. Then re-export `gameplay-manifest.json` once.

Tests, assertions:

- `BreachRush_FirstHitSkipsBlockPercent_AndConsumesIt`. A melee block at 60% is up. Breach Rush's first hit equals the unblocked number. The block's hit budget is then 0. A following hit in the same move is also unblocked because the block is gone.
- `BreachRush_ArmorStillApplies`. Guard Posture at 25% is up with no block. The hit is 25% smaller.
- `PelletStorm_SameRule_OnARangedBlock`. A 25% ranged barrier. First pellet is unblocked and the barrier is consumed.
- `RapidPummel_PaysTheFirstHit_ThenBreaks`. No new flag. Authored hit count stays 2–5. First hit is mitigated, later hits are not, block is consumed on hit 1.
- `MoveCatalog_RarityTypePoolsUnchanged` still passes. Ember Wall is still Cinislug's only top rarity.

### Explicit non-changes

Do not edit AP, percent, recharge, or hit budget on `ember_wall`, `blockade`, `ice_wall`, `barrier_wall`, `vapor_barrier`, `compound_guard`, `ash_guard`, `lattice_guard`, or `guard_posture`. Do not edit species HP. Do not assign `AIPersonality.Defensive`. Do not edit `Docs/GameTheory/`.

## (i) Backlog

Six items, in the order they should be touched relative to the other open handoffs. All of them are **PROPOSAL** except the note that signature chemistry is already live.

1. **Signature chemistry is already in this tree.** Do not put a wall retune in that handoff. It has landed [W3-SIG-RULES].
2. **HP, if it ships at all, ships without a wall-number change.** The full 36-to-28 taper is what cuts by-turn-2. Current walls on top of it are what grow the over-7 share (late 1v1, 0.0809). The half taper is the size that does not ask the walls to do more. This sits after the signature work and before any wall percent experiment. The burst-ceiling ratio is a bigger clock change than either, and it is still the linear `atk/def` formula today [W3-RATIO-LINEAR]. Do not land that ratio, a taper, and a wall buff in one patch.
3. **Cost curve v3 stays an offense pass.** Bulwark Blow is still 3 AP, power 50 [W3-BULWARK]. Moving it to 2 AP lets Blockwyrm swing on turn 1. Leave Blockade at 3 AP so the Greater wall still cannot be the turn-1 click.
4. **AI v3's estimate, then stop.** Fixing `EstimateDamage` matters for targets and for Bulwark. It will not make Aggressive cast Ember Wall, and it should not. Assigning Defensive is a separate decision and the default here is to leave it unassigned [W3-NO-DEF-ASSET].
5. **Armor round, still queued by the tiered decision.** Guard Posture, the percent stamps (Brace, Grit Guard, Sparse Ward, Shield Link), and the 6.7 `BarrierInstance` rows. Guard Posture's soak on a Blockwyrm against ranged attacks runs to 8.67 turns. That is the stall case if it ever enters a pool. The one-block rule does not cover 6.7 [W3-67-BARRIER].
6. **Catalog breaker opcode (handoff Phase B), then sprites.** The opcode is readability. The sprites are fileID 0 on every family move. Neither one is the survivability patch.

## (j) Questions only Cronus can answer

1. **Is the clock you want to move the 2v2 fight, which has median 2 in every cell of this sim?** Suggested default: yes. That answer means a wall percent change is the wrong tool. It blocks proposal 1's "do nothing to the numbers" only if you say the 1v1 soak is the real target.
2. **Does the full 36-to-28 HP taper ship beside the current walls?** Suggested default: no. Late 1v1 over-7 becomes 0.0809. If the taper ships, use 18 down to 14 and keep these wall numbers. Blocks the HP handoff's size.
3. **Reopen the one-hit rule?** Suggested default: no. Two hits leave the 2v2 median at 2 and leave 0.0074 of late 1v1 fights unfinished at turn 12. Blocks any "make Ember absorb again" follow-up.
4. **Raise percents inside the existing tier bands (Blockade 60→70, Ice 40→50, Compound and Ash 35→45, Lattice 40→50)?** Suggested default: no. Blockade's mid soak delta stays 2.33. Rattlestake's loop share becomes 0.1875. Blocks proposal 1.
5. **Should Compound Barrier's MeleeDef +1 end when the barrier ends?** Suggested default: no. Stages are a separate system, and that was already the call. Do not raise the percent either. Blocks a "fix the Rattlestake loop by deleting the stage" patch.
6. **Build the first-hit consume onto Breach Rush, Pellet Storm, and Ricochet Storm, with no pool add?** Suggested default: yes, as Phase B, after you accept that it does not lengthen fights. Blocks the handoff's only gameplay edit.
7. **Assign Defensive so the CPU casts Blockade?** Suggested default: no. The pilot column already shows what that casting is worth. Blocks an AI personality change in this pass.
8. **Should Ember's missed drain cut the next turn's regen instead of whiffing at 0 AP?** Suggested default: no. Bot owns that denial. The mid 1v1 split was 14 whiffs and 12 lands. Blocks a signature change on Cinislug.
9. **Are the empty wall sprites in this pass?** Suggested default: no. Sound ids and narration are already there. Blocks art being a gate on the comment fix or on Phase B.

## Check script

`walls_barriers_v3_check.py` reads the unzipped snapshot (argument, or `CB_SNAP`, default `/tmp/chainbound_snap`). It prints `PASS` or `FAIL`, the claim id, and a file:line or CSV row. Exit code is 0 only when every claim passes.

**Tally: 244 PASS / 0 FAIL / 244 claims.**

`walls_barriers_v3_sim.py` writes the grid, the soak, and the slices. Both unit rows in that script passed (`UNIT_FAILS []`).
