# Combat issues decision brief v4

Source of truth: snapshot `cb_snap_r62_20261127_0410` (local tree, 2026-11-27 ~4:10 AM CST, uncommitted work included). The GitHub checkout was not used. `Docs/GameTheory/` was not opened. This note is the open-items lens. It does not redo r54 speed, r55 move costs, r56 AI, r57 AP economy, r58 held decisions, r59 type chemistry, r60 status producers, or r61 passives. Those rounds already measured their own arms. Where one of their proposals is still the right fix, this note names it and does not re-run it.

`issues_brief_v4_check.py` recomputes every current-code claim below against the snapshot. **119 PASS / 0 FAIL.** `issues_brief_v4_sim.py` is the package-N clock (17 playable species, mirrors excluded, 272 pairs, roll 0.925, signature chemistry, one damaging action per active). It reproduces the r58/r61 by-turn-2 counts and the r59/r61 turn-order, rider, priority, and signature counts.

## (a) Headline

The November 1 master still says it is a plan and that no code or CSV has changed. The snapshot has already landed the decided WP0a–WP7 rows: HP package N, Fee Collector at turn start, OnTargeted, the Tax drain, Memory Leak's recharge, the router gift, Cryo's certain slow, Deep Dig's Defense, Low AP Burst's +1 AP, and Rest's cleanse. What is still open is smaller than the master header, and it is not a regression of those rows.

The rule that is still missing from the engine is the one the October brief already named: a typeless move inherits the attacker's type. Making it neutral lengthens every gated cell. The empty October cards now have payloads. The cards that still lie are sentences, one wrong stat on Hype Burst, and a debuff counter that ignores lowered stages. The WP8 candy kit is still absent. The published clock never selects at 0 AP, so gating Crystal Focus cannot shorten it.

### Top 5 PROPOSALs

1. **PROPOSAL. Typeless damaging moves are neutral.** `ResolveAttackType` returns the move's own type. A `baseType` of None does not read `primaryType`. STAB stays off. On the package-N clock every gated cell gets longer: 1v1 mid 90→84, 1v1 late 52→48, 2v2 mid 232→222, 2v2 late 202→192, out of 272. All four jitter seeds stay under that seed's own baseline. No matching cost. [C52] [SIM typeless_neutral]
2. **PROPOSAL. Count a lowered stage inside `DebuffCountAtLeast`.** `script_loop` (Kitsauto) and `bug_payoff` (Kreechank's signature) already promise a harder hit into a hindered foe, and the counter only sees statuses with `isDebuff`. The stage-only bonus fires 18 times on this clock and moves no by-turn-2 count. Every jitter seed is +0. [C65] [C87] [C92] [SIM stage_debuff]
3. **PROPOSAL. Hype Burst grants Ranged Atk.** Cinislug learns it. The payload names `MeleeAtk`. Change that one stat to `RangedAtk`. Power stays 0, so the damage clock casts it 0 times. [C70] [C91] [SIM hype_casts=0]
4. **PROPOSAL. One text pass, and one Burned Tokens flag.** System Reset, Zipped Strikes, Scorch Shot, Phantom Hack, Pickaxe Flurry, Kindling, Drip, Splinter, and MEV Extracted get sentences that match the clocks that already run. Burned Tokens applies its Atk −1 once and becomes a debuff. No power, AP, or pool edit. [C42] [C66] [C67] [C68] [C69] [C71] [C73] [C74] [C75] [C76]
5. **PROPOSAL. Gate Crystal Focus, then add Double-Spend Guard, and leave the three new 0-AP moves out of this pass.** The published clock has 0 selections at 0 AP. Crystal Focus is in no learn list, and `double_spend_guard` does not exist. Gating the heal cannot raise a by-turn-2 count on this clock. Do not add `lossless_spark`, `trickle_charge`, or `backtrace` beside that gate. An ungated power-32 hit is the shortening case the master already names, and this brief does not re-measure it. The 0-cost Taxed exemption lands after the gate, in the same order r57 asked for. [C53] [C54] [C55] [C95] [SIM zero_ap_selections=0]

## (b) Verification

```
CB_SNAP=/tmp/cb_snap_r62 python3 issues_brief_v4_check.py
CB_SNAP=/tmp/cb_snap_r62 python3 issues_brief_v4_sim.py
```

**Check tally: 119 PASS / 0 FAIL / 119 claims.**

| Id | What it locks |
|---|---|
| C01–C03 | 214 moves, 61 statuses, 18 pool rows |
| C04–C12 | Master header still says "ready for implementation" and "no code, CSV, or asset has been changed"; D-16/D-20/D-25 Held, D-26 N/A, SR-D16 and SR-WP8 still listed, mutation outcome still class (a) |
| C13–C36 | Leak recharge 2, Tax is DrainAP, Fee Collector only at turn start (three sites), highest-AP target, OnTargeted, Reflex has no self-drain, router is 1 AP / +2 / recharge 2, Cryo slow is certain, Deep Dig is Def +1 at power 72, Hammer stays 80/3 with the 0.2 partner damage rider and no GainAP, Fork Split and Cinder and Bulwark unchanged, Low AP gates, On Crit +1 AP, Precision Focus refund, OnMiss maps to the attacker's miss |
| C37–C51 | Drained card and `EoTAPChange` 0, Rest clears Taxed and cleanses any debuff including chemistry, generic Cleanse stays General-only, Grind Tax names its recharge, HP pick constant 0.03, Core HP anchor, Rugged cap still 15 |
| C52–C64 | Typeless still inherits; 0-cost plus Taxed is not forced to 0; no zero-AP flag and no WP8 ids; Crystal Focus ungated; E-28 both branches are the owner |
| C65–C81 | Debuff counter is statuses only; the stale sentences; Kindling's engine apply is Kindled; MEV is a regen cut while the summary says a drain; Drip heals through the Core anchor; Splinter's code comment is Focus; Burned Tokens ramps and is not a debuff; HODLed duration 3, no special double-write |
| C82–C90 | script_loop, viral_surge, wildcard_swap, extraction_hit, crash_routine's Glitched Mind, bug_payoff, momentum_drill, debuff_script, hype_train |
| C91–C101 | Pools, Rapid Strike's live row versus the master's old 24-power line, three damaging 1 AP rows, every `secondaryType` is 0, learn-pool band has 0 problems |
| C102–C118 | Sixteen power-0 rows are empty in CSV and run by id; zero rows are empty with no runtime literal; no Supabase tree in the snapshot; client equip rule present; Shattered refreshes and does not stack; Cipher Lock filters the passive stage loop; DrainApEffect takes rng |

Sim ids are the `SIM` and `JITTER` lines in `issues_brief_v4_sim.out`.

## (c) Open-items inventory

Claimed status is what that master row still says. Verified status is this snapshot. Evidence is a check id or a file:line the check printed. Severity is beta-blocker, gameplay-wrong, balance, or polish-text. Effort is data-only, small resolver, or engine.

### V3 work packages and the decision register

| Id | Source | Claimed | Verified | Evidence | Severity | Effort |
|---|---|---|---|---|---|---|
| D-01 / WP0b | V3 §3 line 82, WP0b | Decided, listed as not yet implemented | **resolved-but-not-marked** | Half taper is what the N clock reproduces; pick rate 0.03 [C48]; Core anchor [C49] | — | — |
| D-03 / D-04 / WP1 timing | V3 §3 lines 84–85, WP1 | Decided, not built | **resolved-but-not-marked** | Fee Collector runs only from turn start [C17] [C18]; highest AP, gate kept [C19] [C20] | — | — |
| D-05 OnTargeted | V3 §3 line 86, WP2 | Decided, hook absent | **resolved-but-not-marked** | `automated_pressure` is OnTargeted DrainAP 1 [C21]; hook dispatched [C22] | — | — |
| D-06 Reflex | V3 §3 line 87 | Decided | **resolved-but-not-marked** | Mitigation 20% and Taxed, no self-drain [C23] | — | — |
| D-09 Rest | V3 §3 line 90, WP1 item 4 | Decided | **resolved-but-not-marked** | Pass clears the surcharge and cleanses the newest debuff, chemistry included [C38] [C39]; generic Cleanse stays General-only [C40] | — | — |
| D-11 Leak | V3 §3 line 92 | Decided, recharge was 0 | **resolved-but-not-marked** | `Moves.csv:95` recharge 2, card says 1-turn recharge [C13] | — | — |
| D-12 Tax | V3 §3 line 93 | Decided | **resolved-but-not-marked** | `DrainAP:1`, no `StealAP` row [C14] [C15] | — | — |
| D-14 / D-15 router | V3 §3 lines 95–96 | Decided | **resolved-but-not-marked** | Cost 1, `TransferAP:2`, recharge 2, in no pool [C24] [C95] | — | — |
| D-19 Cryo | V3 §3 line 100 | Decided | **resolved-but-not-marked** | Speed −2 at 100%, power 80, 3 AP [C25] | — | — |
| D-21 Deep Dig | V3 §3 line 102 | Decided | **resolved-but-not-marked** | Self Melee Def +1, power still 72 [C26] | — | — |
| D-22 Cinder | V3 §3 line 103 | Decided: leave at 3 AP | **resolved-but-not-marked** (the October "make it 2 AP" proposal was declined) | `Moves.csv:107` ap 3 power 15 [C29] | — | — |
| D-23 / D-24 / D-18 | V3 §3 | No Exposed, Bulwark stays, no heavy power raises | **resolved-but-not-marked** | Fork Split empty, Bulwark 3/50 Epic striking with Def [C28] [C30] | — | — |
| D-28 / PS-01 | V3 §3 line 109, WP6 | Decided | **resolved-but-not-marked** | Surge `APAtMost:2`; Burst `GainAP:1` at `APAtMost:1` [C31] [C32] | — | — |
| PS-02 | WP0a | OnMiss owner, empty Precision Focus | **resolved-but-not-marked** | OnMiss maps to `OnAttackMissed` [C35]; refund payload [C34] | — | — |
| PS-03 | WP0a | Cipher Lock skips passive stages | **resolved-but-not-marked** | Filter sits in the passive stage loop, `CombatResolver.cs:4667` [C116] | — | — |
| PS-04 | WP0a | DrainApEffect missing rng | **resolved-but-not-marked** | Signature takes rng and context, `UtilityEffectExecutor.cs:1095` [C117] | — | — |
| PS-05 | WP0a, note 2026-11-06 | Ship, measured, not M6-gated | **resolved-but-not-marked** | `on_crit_bonus` is OnCrit `GainAP:1` [C33] | — | — |
| AI-01 | WP0a | EstimateDamage has no target | **resolved-but-not-marked** | Target-aware overload divides by defense [C43] | — | — |
| D-30 | V3 §3 line 111, WP7 | Utility scores real AP | **partial** | Gain/Drain/Steal/Transfer are scored [C46]. `ArmUtilityWindow` still takes the flat +30 [C45]. r56's finish-the-opcodes proposal still stands | gameplay-wrong | small resolver |
| D-29 | V3 §3 line 110 | Wild CPU does not bank | **resolved-but-not-marked** | Pass is the empty default; a damaging move scores above it [C47] | — | — |
| AP-09 Drained | WP0a | Card and `EoTAPChange` | **resolved-but-not-marked** | Summary is the regen cut, `EoTAPChange` 0, duration 1 [C37] | — | — |
| MC-04 Grind Tax | WP0a | Card omits recharge | **resolved-but-not-marked** | Recharge 2 and the card says so; BOSS_ONLY [C41] | — | — |
| MC-04 System Reset | WP0a, `Moves.csv:94` | Card should name the recharge | **partial** | Recharge 2 is in the card, and so is "skip your next action" [C42] | polish-text | data-only |
| D-10 sparks / WP8 track 3 | V3 §3 line 91, §4 WP8, §5.1 | Decided shape, pending SR-WP8 | **still open** | Damaging 1 AP rows are `baseline_jab`, `rapid_strike`, `lean_hit` only [C99]. `core_drill`, `packed_shot`, `splinter_shot` absent [C60] [C61] [C62] | balance | data-only for the rows, after the engine gate |
| D-07 Double-Spend Guard | V3 §3 line 88, WP8 track 1 | Decided passive, numbers pending SR-WP8 | **still open** | No `double_spend_guard` symbol [C54] | balance | engine |
| D-07 Keepalive | WP8 track 1 | PROPOSAL | **still open** | `keepalive` absent [C63] | balance | small resolver |
| D-08 zero-AP moves | V3 §3 line 89, WP8 track 2 | Picked, not in data | **still open** | `lossless_spark`, `trickle_charge`, `backtrace` absent [C56] [C57] [C58] | balance | data-only once the flag exists |
| D-08 Crystal Focus gate | WP8 track 2, `Moves.csv:116` | Decided | **still open** | 0 AP, heal 10, empty gate columns, card says "At 0 AP" [C55] | gameplay-wrong | small resolver |
| D-08 0-cost ignores Taxed | V3 §3 line 89, conflict register | Decided | **still open** | `GetEffectiveApCost` keeps `max(0, cost + surcharge)` for a 0-cost move, `CombatActionEligibilityService.cs:379` [C53] | gameplay-wrong | small resolver |
| D-08 zero-AP flag | WP8 track 2 | Decided plumbing | **still open** | `startedTurnAtZeroAp` is absent [C54]. This clock's selections at 0 AP: 0 [SIM] | balance | small resolver |
| SR-D16 | V3 §5.1 line 771 | Pending sim | **partial** | The master still lists it. r58 already ran a timing study. The feature is not in code. This brief does not re-decide it | balance | engine, held |
| SR-WP8 | V3 §5.1 line 772 | Pending sim | **partial** | The rows are still absent [C56–C63]. r57 and r60 already measured guard, gate, and spark arms. The master label "no sim yet" is stale; the data is not | balance | — |
| D-16 | V3 §3 line 97 | Held | **held** | Not built. Report only | balance | engine |
| D-20 | V3 §3 line 101 | Held | **held** | Hammer has the 0.2 damage rider and cap 1.2, and no partner GainAP [C27] [C118] | balance | data-only if revived |
| D-25 / D-26 | V3 §3 lines 106–107 | Held / N/A | **held** | WP5 parked. No overcharge symbol in this pass | balance | engine if revived |
| D-32 | V3 §3 line 113 | Held | **held** | No Fragile Shell symbol [C118] | balance | engine if revived |
| §9(a) mutation outcome | V3 line 894 | Awaiting Cronus | **still open** | The recheck is decided; the outcome is still a PROPOSAL in the master [C12] | gameplay-wrong | engine |
| §9(a) code reads | V3 §9 | Block the start of each WP | **resolved-but-not-marked** | The reads were the implementation. Fee Collector, Rest, DUR/Core, and the passive filters are in the tree | — | — |
| Server equip check | V3 conflict register, WP8 track 3 | Decided | **still open** | Snapshot has no `Supabase/` tree [C107]. Client rule is `SpeciesMoveEquipRules.cs` and does not read a secondary type [C108] | gameplay-wrong | engine |
| Dual-type removal | V3 §6 | Deferred | **deferred** | All 19 species assets have `secondaryType: 0` [C100]. No proposal here depends on a second type | — | — |
| Candy tier weights | V3 §6 | Separate step | **out of scope** | Not in this tree's combat CSVs. Left as the master left it | — | — |
| Rugged cap 3 | older notes; D-01 says leave unwired | Open in old notes | **resolved by D-01** | Cap constant and asset are 15 [C50] [C51]. Not reopened | — | — |
| Master Rapid Strike row | V3 WP8 table line 412 | Rare melee power 24, VPA 24.69 | **stale** | Live row `Moves.csv:117` is Uncommon, ranged, power 10, both foes, PRIOR, in no pool [C97] [C98] | polish-text | docs |

### V1 and V2 rows the later masters did not close

| Id | Source | Claimed | Verified | Evidence | Severity | Effort |
|---|---|---|---|---|---|---|
| Typeless inherit | V1 design rule; V3 brief backlog 3 | Awaiting the engine | **still open** | `DamageCalculator.cs:530` comment, return at `:548` [C52] | gameplay-wrong | small resolver |
| E-28 | V1 line 133 | Awaiting | **still open** | Both branches assign the owner, `CombatResolver.cs:4706` [C64]. No live passive authors a non-self status override | polish-text | small resolver |
| MV-hype_burst | V1 line 177; V3 brief backlog 7 | Implemented, unverified; wrong stat | **still open** | `Moves.csv:101` `MeleeAtk`; Cinislug learns it [C70] [C91] | gameplay-wrong | data-only |
| R01 / script_loop / bug_payoff | V2 line 23 | Bug, Cronus to confirm | **still open** | Counter skips non-debuff definitions, `MoveResolveProfile.cs` [C65]. script_loop x1.15 at 1 status [C82]; bug_payoff x1.5 at 2 [C87]. Pools: Kitsauto, Kreechank [C92] | gameplay-wrong | small resolver |
| R03 / E-13 Burned Tokens | V2 line 25; V1 line 232 | Approved: one owned Atk −1, and a debuff | **partial** | Stage `MeleeAtk:-1:false`, `IsDebuff` false [C76]. Heal of the applier already runs on Kindled and on Rugged [C77]. `deflation_mark` is in no pool [C95] | gameplay-wrong | data-only |
| MV-system_reset sentence | V1 line 172 | Implemented, unverified | **partial** | Same row as MC-04 above [C42] | polish-text | data-only |
| reactive_ping / OnDodge | V1 empty-payload note; r61 | Card says dodge | **partial** | Payload empty, id-driven [C105] [C113]. The miss path calls OnDodge for every miss, dodge or not [C36] | gameplay-wrong | small resolver |
| E-12 / MEV summary | V1; r60 | Comment said steal | **partial** | Body is a regen cut [C73]. Summary still says "Drain 1 AP per turn" and `EoTAPChange` is −1, which the clock skips | polish-text | data-only |
| Drip summary | r60 | Says MaxHP | **partial** | Heal uses the Core anchor [C74]. Summary still says MaxHP | polish-text | data-only |
| Splinter summary | r60 | Says 65% splash | **partial** | Code comment is Focus, `CombatResolver.cs:2160` [C75] | polish-text | data-only |
| Kindling sentence | Cinislug pool | Says "Burn: 6%" | **partial** | Engine applies Kindled [C71] [C72] | polish-text | data-only |
| R09 scorch_shot | V2 line 30, `Moves.csv:99` | 25% on the card, 0.1 in the payload | **still open** | [C66]. Unpooled [C94] | polish-text | data-only |
| R09 phantom_hack | V2, `Moves.csv` | "Def and Speed" | **still open** | Def −1 at 50%, and only with no buffs [C67]. Unpooled [C96] | polish-text | data-only |
| R09 zipped_strikes | V2 line 30, `Moves.csv:158` | 25% each hit | **still open** | Chance 0.2, and `MoveEffectsOncePerTarget` true [C68]. Humpacked learns it [C93] | polish-text | data-only |
| pickaxe_flurry | V1 rider row | "each can raise" | **partial** | The raise is 100%, cap +2 [C69]. Minefolk and Kodiax [C93] | polish-text | data-only |
| streamlined_flow | V1 E-20; r61 | Walks Def to −6 | **still open** | `TriggerOnce` false, stage cap −6 [C112]. r61's honest-flow proposal (drop Def only when the discount changed the AP paid) is the fix. Not re-simulated here | gameplay-wrong | small resolver |
| MV-script_loop | V1 line 170 | Empty / approved rebuild | **resolved-but-not-marked** | Common Bot ranged 34, x1.15 when the foe has a debuff status [C82] | — | — |
| MV-viral_surge | V1 line 175 | Empty | **resolved-but-not-marked** | Mythic Meme AoE power 54 plus a 25% stage, no pool [C83] | — | — |
| MV-wildcard_swap | V1 line 176 | Empty | **resolved-but-not-marked** | Common Meme melee 33 with a 15% Speed swap, no pool [C84] | — | — |
| MV-extraction_hit | V1 line 180 | Empty | **resolved-but-not-marked** | Rare Mined ranged 46, 15% self Ranged Atk, Minefolk [C85] | — | — |
| NP-glitchedmind | V1 line 242 | No producer | **resolved-but-not-marked** | `crash_routine` applies `GlitchedMind:2` [C86] | — | — |
| NP-unsealed | V1 line 249 | No producer | **partial** | Name says deprecated [C78]. `IsBuff` is still true | polish-text | data-only |
| E-11 HODLed | V1 line 243 | Extra ramp and a false immunity | **resolved-but-not-marked** | No special HODLed write left [C81]. Catalog duration 3, summary "max +2", `yield_spike` applies `HODLed:3` [C79] [C80] | — | — |
| R04 majority_pressure | V2 | Card promised accuracy | **resolved-but-not-marked** | Card says Speed −1. Status stage is Speed −1 [C114] | — | — |
| R05 Shattered | V2 | Catalog wrong, stacks | **resolved in engine** | Refresh 1 turn, no stack, `ChemistryResolver.cs:647` [C115]. Catalog duration is still 0 | polish-text | data-only |
| E-17 walls | V1 line 273 | Unlimited hits, unverified | **resolved-but-not-marked** | Superseded before this snapshot. Not re-opened | — | — |
| BAL-EPIC | V1 line 262 | Awaiting a Bulwark retune | **resolved by D-24** | Stays 3 AP, power 50 [C30] | — | — |
| DEC-AI | V1 line 282 | Awaiting | **partial** | Damage estimate is target-aware [C43]. Damaging moves still have an untargeted legal-action path when chemistry scoring is off (`AIHelpers.cs` emits `UseMove` without a slot). r56's aim-the-foe proposal still stands. A Pass lookahead stays out: D-29 | gameplay-wrong | engine |
| DEC-S1…S5, DEC-PACK, DEC-CD | V1 lines 275–281 | Awaiting, not approved | **still open as do-not-build** | Not in the move list as those ids. V3 brief's default stands: do not build them | polish-text | — |
| debuff_script | r60 | Stages only | **still open** | Atk −1 and Def −1, no Bot Swarm, no pool [C89] [C96]. r60's proposal stands: apply Bot Swarm for 1 turn and take the permanent stages off | balance | data-only |
| hype_train | r60 | Riderless Legendary | **still open** | Power 52, empty payload, no pool [C90] [C96]. r60's proposal stands: self Surging for the next hit | balance | data-only |
| Learn-pool band | rarity plan | Must hold | **holds** | 0 problems, Ghost and Cofi outside [C101] | — | — |

No adopted WP0a–WP7 row was found regressed. Rapid Strike's change is a later rebalance the master did not absorb, not a broken fix.

## (d) Resolved but not marked

The master header can drop "no code or CSV has been changed" and "ready for implementation in the order WP0a…". These are in the tree:

- WP0b / D-01: 3% HP picks, Core HP sustain anchor, package-N fight length reproduced exactly.
- WP1: Fee Collector at all three turn-start sites, highest-AP target, the AP gate, Memory Leak recharge 2, Rest's Taxed clear and chemistry-inclusive cleanse.
- WP2: OnTargeted and Automated Pressure, Defensive Reflex without the self-drain, Transaction Tax as a drain.
- WP3a: AP Router costs 1, gives +2, recharge 2, Candy-only.
- WP4: Cryo Ray's slow is certain. Deep Dig grants Def +1 at power 72. Hammer, Fork Split, Cinder Burst, and Bulwark Blow match the decided "no raise / no extra rider" rows. Hammer's existing +0.2 per buffed partner, cap 1.2, is the live damage rider and is not D-20.
- WP6: Low AP Surge at 2, Low AP Burst +1 AP at 1.
- WP0a bugs: OnMiss owner, Precision Focus refund, Cipher Lock on passive stages, DrainApEffect rng, On Crit +1 AP, target-aware damage estimate, Drained's card, Grind Tax's recharge sentence.
- V1 cards that were empty on 2026-10-22: `script_loop`, `viral_surge`, `wildcard_swap`, `extraction_hit`.
- Glitched Mind has a producer. HODLed's special double-write is gone. Majority Pressure's card matches Speed −1. The learn-pool band has 0 breaks.

Section 5.1 can say the sims were run in r57, r58, and r60, and the rows are still unbuilt. It should not say no sim exists.

## (e) Still open, partial, or regressed, with a PROPOSAL each

Regressed: none among the landed decisions.

**Typeless inherit. PROPOSAL.** In `DamageCalculator.ResolveAttackType`, a move whose `baseType` is None stays None. Do not read `attacker.primaryType`. Leave `enableStab` off. The October brief's test still fits: Pulse Shot from a Burned user into Gas is ×1.0 and applies no Rugged; a typed Burned move into Gas stays ×1.2 and Rugged. This clock: gated cells 84 / 48 / 222 / 192 against 90 / 52 / 232 / 202. Means move from 3.1471 / 3.6471 / 1.8603 / 2.1176 to 3.2279 / 3.8015 / 1.8971 / 2.1765. Past-7 stays 0.0074 and 0.0147 on 1v1 mid and late, and 0 on 2v2. Team 0 still acts first in 822 of 1632 fights. Priority casts stay 50. Signature applications fall from 3616 to 2838, which is the inherit going away. Rider casts rise from 3320 to 3414 because the picker takes different chips. Jitter seeds 20261127–20261130: every gated delta is negative (longest fights), seed fails 0/4. No matching cost.

**Debuff count. PROPOSAL.** `CountStatuses` in `MoveResolveProfile` also counts each negative stage as one, capped at one per stat, and still counts an `isDebuff` status. `script_loop` (×1.15 at 1), `bug_payoff` (×1.5 at 2), and `momentum_drill` (×1.25 at 1, unpooled) then see a hindered foe the way the cards read. On this clock the extra bonus, applied only when the stage count meets the threshold and the status count does not, fires 18 times and leaves every cell on its baseline count and mean. Jitter deltas are +0 on all four seeds. Pools stay as they are.

**Hype Burst. PROPOSAL.** `UtilityEffects` becomes `StripBuffsThenStage:2:100%:SingleEnemy:RangedAtk:1:hype_burst`. Description: "Remove up to 2 target buffs; gain Ranged Atk +1 for each." Cinislug's five stays. The damage clock casts it 0 times.

**Text and Burned Tokens. PROPOSAL.** Values are in section (j). No AP, power, pool, or recharge edit. `deflation_mark` is unpooled, so the Burned Tokens flag is off this clock.

**Crystal Focus gate, then the Taxed exemption, then Double-Spend Guard. PROPOSAL.** Order:

1. Add `ActiveConditionType.SelfStartedTurnAtZeroAp` and the `startedTurnAtZeroAp` flag, stamped after regen, armed windows, TurnStart passives, and Fee Collector, before selection. Set Crystal Focus to `SelectionPolicy=Gate` and that condition. Heal stays 10% of Core, Speed +1, 0 AP, Frozen, Common, Candy, no pool.
2. Then `GetEffectiveApCost` returns 0 for any move whose authored `apCost` is 0, before Taxed is added, and that move does not consume Taxed. This is the decided exemption. It waits until the gate exists so the heal is not a free action under Tax.
3. Then add `double_spend_guard` as the decided passive: typeless, Rare, 0 AP, Candy, no pool, no new status. After the holder loses its first 1 AP to a hostile drain in a turn, further hostile drains that turn are blocked. A 2-AP drain is cut to 1. Regen cuts and Taxed are not drains. The counter resets at the start of the turn, before Leak lands.

This clock selects at 0 AP zero times, and none of these rows are in a learn list, so none of them can raise the published by-turn-2 counts. Keepalive, the seven sparks, `core_drill`, and the three 0-AP moves stay out of this batch. r60 already asked for that smallest cut. r57 already ran the denial grid those rows need. This brief does not recompute that grid.

**OnDodge. PROPOSAL.** Call the defender's OnDodge only when the miss is a dodge (`isDodge` at `CombatResolver.cs` just above the current unconditional call). Precision Focus stays on the attacker's OnMiss. The expected-damage clock does not roll misses, so this arm has no fight line. r61 already named this fix.

**E-28. PROPOSAL.** The non-self branch of the passive-status ternary uses the other Chainling the trigger already has, which is the foe for OnHit and OnDamageTaken. Self stays the owner. No new passive uses it this round.

**Streamlined Flow, Deep Sustain, Zero Balance.** r61's proposals stand and are not re-simulated. Honest Flow drops Def only when the discount reduced the AP actually paid. Deep Sustain heals 5% of Core while under half HP. Zero Balance is the Candy 0-AP end-of-turn heal, and it is a heal, not an AP gift. They are still absent [C112] [C54].

**debuff_script and hype_train.** r60's proposals stand. `debuff_script` applies Bot Swarm for 1 turn and loses the permanent Atk/Def stages. `hype_train` applies self Surging for the next damaging hit. Both stay unpooled. Not re-simulated.

**D-30 remainder and DEC-AI.** r56's proposals stand: score `ArmUtilityWindow` as a 2 AP removal, put the damage term on the foe the action will hit, and do not teach Aggressive to Pass. This brief does not add a Pass.

**Held items, report only.** D-16, D-20, D-25, D-26, and D-32 stay Held. r58's sensitivity, which this brief does not re-run and does not adopt: borrow timing (r) was the arm that passed that round's packages; the Hammer +1 AP rider passed that round's packages; Heavy Overcharge and Fragile Shell were the arms that round recommended dropping. None of that is a decision here. Hammer's live partner rider remains the damage percent, cap 1.2 [C27].

**Do not build.** DEC-S1 through DEC-S5, DEC-PACK, DEC-CD, a Node or Staked Common, a second type, a Rugged cap of 3, and a global drain cap.

## (f) No-working-effect moves

The October sweep's four empty cards now do something. A fresh sweep of power-0 rows with an empty payload found 16 that the resolver runs by id, and 0 that have neither a payload nor a runtime literal [C102] [C103].

| Move | Today | PROPOSAL |
|---|---|---|
| `script_loop` | Built. Kitsauto. ×1.15 when the foe has a debuff status. Power 34, 2 AP, Bot, ranged [C82] | Keep the hit. Count a lowered stage, section (e) |
| `viral_surge` | Built. Mythic Meme AoE 54, 3 AP, 25% stage on one foe, no pool [C83] | Leave |
| `wildcard_swap` | Built. Common Meme melee 33, 15% Speed either way, no pool [C84] | Leave |
| `extraction_hit` | Built. Rare Mined ranged 46, 15% self Ranged Atk, Minefolk [C85] | Leave |
| `position_swap`, `ap_donation`, `ap_redistribution`, `damage_intercept`, `effect_relay`, `relay_packet` | CSV payload empty. Resolver runs them by id [C102] | Leave the cells empty, as r59 concluded. Filling the CSV would stack a second apply |
| `fee_collector`, `uplink`, `kindling`, `immutable_ledger`, `conductive_counter`, `shattered_armor`, `double_or_nothing`, `meme_momentum`, `spite_counter`, `reactive_ping` | CSV payload empty. Each has a runtime literal [C102] [C104] [C105] [C106] | Leave the cells empty. `reactive_ping`'s trigger fix is the OnDodge proposal, not a new payload |
| `hype_burst` | Runs, and grants the wrong stat | Ranged Atk, section (e) |
| `system_reset` | Runs | Drop the skip sentence |
| `crystal_focus` | Runs at any AP | Gate it |
| `zipped_strikes`, `scorch_shot`, `phantom_hack`, `pickaxe_flurry`, `kindling` | The hit or the passive runs. The sentence does not | Section (j) sentences |
| `hype_train`, `debuff_script` | The hit or the stages run. The r60 rider is absent | r60's riders, unpooled |

There is no move left whose card promises an effect and whose click does nothing at all.

## (g) Sim results

Clock: `issues_brief_v4_sim.py` on `passives_statuses_v4_sim.fight`, package N, the same published grid r59 and r61 used. 17 species, 272 ordered pairs, six cells, 1632 fights. Team 0 wins a speed tie.

### Baseline, and the match to r58 / r61

| Cell | By turn 2 | Share | Mean | Past 7 |
|---|---:|---:|---:|---:|
| 1v1 early | 104/272 | 0.3824 | 2.9118 | 0 |
| 1v1 mid | 90/272 | 0.3309 | 3.1471 | 0.0074 |
| 1v1 late | 52/272 | 0.1912 | 3.6471 | 0.0147 |
| 2v2 early | 240/272 | 0.8824 | 1.7941 | 0 |
| 2v2 mid | 232/272 | 0.8529 | 1.8603 | 0 |
| 2v2 late | 202/272 | 0.7426 | 2.1176 | 0 |

`SIM baseline_match by2=true order=true`. That is the D-02 ceiling: 1v1 `.382 / .331 / .191` and 2v2 `.882 / .853 / .743`. Turn order: team 0 acts first in **822 of 1632** fights. Rider casts (a move that carries a stage or a status): **3320**. Priority-tagged casts: **50**. Signature applications: **3616**. Typeless damaging casts: 2244. Selections at 0 AP: **0**. Hype Burst casts: **0**. These order, rider, priority, and signature counts are the r59/r61 figures.

Jitter on the baseline (±3% per hit, seeds 20261127–20261130), gated cells only: mid/late 1v1 and 2v2 were 89/48/230/202, 91/50/230/204, 88/52/230/202, and 91/52/232/200.

### Per proposal

A gated cell fails when its by-turn-2 count is higher than the baseline, or its mean is more than 0.02 turns shorter. Early is reported.

| Arm | 1v1 mid | 1v1 late | 2v2 mid | 2v2 late | Gate | Notes |
|---|---:|---:|---:|---:|---|---|
| baseline | 90 | 52 | 232 | 202 | — | Match |
| typeless neutral | 84 (−6) | 48 (−4) | 222 (−10) | 192 (−10) | pass | Means 3.2279, 3.8015, 1.8971, 2.1765. Early 92 and 232, also longer. Priority stays 50. First-actor stays 822. Signatures 2838. Riders 3414 |
| stage-as-debuff | 90 (+0) | 52 (+0) | 232 (+0) | 202 (+0) | pass | 18 bonus hits. Means unchanged. Order counts unchanged |
| Hype Burst stat | — | — | — | — | no fight line | 0 casts. Power 0, not in the damage kit |
| text pass, Burned Tokens flag | — | — | — | — | no fight line | `deflation_mark` unpooled. Sentences do not change resolution |
| Crystal Focus gate, Taxed exemption, Double-Spend Guard | — | — | — | — | cannot raise this clock | 0 selections at 0 AP. Rows absent from every learn list. This clock's kits do not click Leak or Tax |

Jitter, same four seeds, against that seed's own baseline: typeless neutral seed fails **0/4** (every gated delta is negative, from −2 to −12). Stage-as-debuff seed fails **0/4** (every gated delta is +0).

## (h) Landing order before beta

Batches ship in this order. A later batch does not need an earlier one to be correct, except batch 6, which is ordered inside itself.

1. **Docs.** Mark the section (d) rows resolved in the master. Correct the Rapid Strike reference at V3 line 412 to Uncommon, ranged, power 10, both foes, priority, no pool. Say SR-D16 and SR-WP8 were run in later rounds and the rows are still unbuilt. No gameplay diff.
2. **Text and flags.** Section (j) sentences, Unsealed `IsBuff=false`, Shattered's summary naming the 1-turn refresh, Burned Tokens `MeleeAtk:-1:true` and `IsDebuff=true`. Test: a card-text check that the named sentences match the payloads, and `BurnedTokens_AppliesAtkOnceAndIsADebuff`.
3. **Typeless neutral.** The resolver change in section (e). Test: `TypelessMove_IsNeutralAndAppliesNoReaction`. Pools unchanged. D-02 already passed, including jitter.
4. **Hype Burst stat, then the debuff-count change.** Two small diffs, two tests: `HypeBurst_GrantsRangedAtkPerBuffRemoved` (Cinislug's pool unchanged) and `DebuffCount_CountsALoweredStage` (Def −2 and no status: script_loop ×1.15, bug_payoff still ×1.0 until a second lowered stat). D-02 passed for the count.
5. **OnDodge and E-28.** `ReactivePing_FiresOnADodgeOnly` (a plain miss does not ping). `PassiveStatus_NonSelfOverrideHitsTheOther` (a synthetic non-self effect applies to the foe; no live card changes).
6. **Crystal Focus gate, then the 0-cost exemption, then Double-Spend Guard.** Tests from the master: the flag is false after a mid-turn drain to 0 and true only when AP is 0 at the stamp step; Crystal Focus is illegal at 2 AP and legal after a 0-AP start; a 0-cost move stays 0 under Taxed and does not clear Taxed; a Guard holder hit by Leak's −2 loses 1, and a second drain that turn loses 0. No learn-pool edit. M7 stays green [C101].
7. **Held and deferred.** D-16, D-20, D-25, D-32 stay off the beta list until Cronus picks. The server type check waits on a tree that contains the server. The mutation outcome waits on the question in (k). r61's Flow / Deep Sustain / Zero Balance and r60's Bot Swarm / Surging riders can follow batch 4 if Cronus wants those rounds' proposals; they are not blockers for batches 1–3.

## (i) Diff vs brief v3 and vs the master

Brief v3 is 2026-10-22, checker 138/138, snapshot `chainbound_combat_snapshot_20261022_0010`. This snapshot is 2026-11-27.

What v3 treated as open and this tree has closed:

- Memory Leak recharge is 2, and the card says so. v3's top proposal landed. [C13]
- Transaction Tax is `DrainAP:1`. The steal is gone. [C14] [C15]
- `script_loop`, `viral_surge`, `wildcard_swap`, and `extraction_hit` have payloads. [C82–C85]
- Glitched Mind has a producer. Unsealed's name says deprecated. [C78] [C86]
- HODLed's special extra write is gone. The catalog says max +2 and `yield_spike` applies duration 3. [C79–C81]
- OnMiss is the attacker's miss. Precision Focus has its refund. [C34] [C35]
- The wild learn-pool band still has 0 failures. [C101]

What v3 asked for that a later decision declined:

- Cinder Burst stays 3 AP, power 15. D-22. [C29]
- Bulwark Blow stays 3 AP, power 50. D-24. [C30]
- A drain cap stays out. D-07.

What v3 asked for that is still true:

- Typeless moves inherit `primaryType`. [C52] This brief's sim says removing that inherit lengthens fights, so the October proposal can ship under D-02.
- The AI still has an untargeted damaging-move path, and Utility still gives a flat +30 to an opcode it does not understand (`ArmUtilityWindow`). [C45] r56 owns that fix.
- Hype Burst is still Melee Atk, in Cinislug's pool. [C70] [C91]

Against the master (2026-11-01, plus the 2026-11-06 PS-05 exemption already written into it):

- The header says the file is ready to implement and that the file itself changed no code or CSV. Both are historically true of the file. They are no longer true of the tree. WP0a–WP7's decided data and hooks are present, as section (d) lists. The Nov 8 commit message in `_meta/git_log.txt` is `352c2c44` "Combat: Issues V3 balance and effects rework".
- Section 5.1 still says SR-D16 and SR-WP8 are pending sims. The implementation is pending. The "nobody has simulated this" reading is stale: r58 simulated the held items, and r57/r60 simulated the guard, the gate, and the sparks. This brief does not paste those rounds' fight counts as its own.
- Section 9 class (a) still has one real Cronus item, the mutation outcome. The "code read before you start the WP" rows are done, because the WPs landed.
- Section 8's gates on `packed_shot`, `splinter_shot`, `core_drill`, `lossless_spark`, and `trickle_charge` are gates on rows that do not exist. Holding them is right. Calling the sim unrun is the stale half.
- Line 412 still prices `rapid_strike` as Rare melee power 24, VPA 24.69. The live row is Uncommon ranged power 10, both foes, priority, no pool. [C97] [C98]
- D-16, D-20, D-25, and D-32 are still Held in the register, and they are still absent from the moves. That part of the header matches the tree.
- No landed decision was found undone.

## (j) Paste-ready handoff

Everything under a PROPOSAL heading is a proposal. Checks are the ids above plus the new test names.

### PROPOSAL. Typeless is neutral

- File: `Assets/Scripts/Combat/Runtime/Engine/DamageCalculator.cs`, `ResolveAttackType` (the return is line 548).
- Change: if `move.baseType` is `ChainlingType.None` and there is no modifier attack-type override, return `ChainlingType.None`.
- Leave STAB off (`enableStab` stays 0).
- Check: `TypelessMove_IsNeutralAndAppliesNoReaction`. Pulse Shot (typeless) from a Burned user into Gas deals ×1.0 and applies no Rugged. A Burned typed move into Gas stays ×1.2 and applies Rugged.
- D-02: passed. Gated by-turn-2 84/48/222/192. Jitter 0/4 seed fails.

### PROPOSAL. Lowered stages count as debuffs

- File: `Assets/Scripts/Combat/Runtime/Data/MoveResolveProfile.cs`, `CountStatuses` (the `isDebuff` skip is the line the check found).
- Change: when `requireDebuff` is set, add one for each stat whose stage is negative, in addition to each non-expired status whose definition `isDebuff` is true. One per stat.
- Do not edit `script_loop`, `bug_payoff`, or `momentum_drill` numbers. Do not edit pools.
- Check: `DebuffCount_CountsALoweredStage`. A foe with Melee Def −2 and no status: script_loop's 1.15 multiplier applies, bug_payoff's 1.5 does not. A foe with two lowered stats: bug_payoff's 1.5 applies.
- D-02: passed. Delta 0 on every cell. 18 bonus hits. Jitter 0/4.

### PROPOSAL. Hype Burst

- File: `Docs/Specs/Combat/Data/Moves.csv` row `hype_burst` (file line 101).
- `UtilityEffects`: `StripBuffsThenStage:2:100%:SingleEnemy:RangedAtk:1:hype_burst`
- `Description`: `Remove up to 2 target buffs; gain Ranged Atk +1 for each.`
- Pool: Cinislug unchanged.
- Check: `HypeBurst_GrantsRangedAtkPerBuffRemoved`. Two buffs removed, Ranged Atk +2, Melee Atk unchanged.
- D-02: no fight line. 0 casts on the damage clock.

### PROPOSAL. Sentences and Burned Tokens

| Row | Field | Target |
|---|---|---|
| `system_reset` `Moves.csv:94` | Description | `Strip all target buffs and debuffs. 1-turn recharge.` |
| `zipped_strikes` `Moves.csv:158` | Description | `2 ranged hits. 20% chance to raise your Speed once.` |
| `scorch_shot` `Moves.csv:99` | Description | `Ranged hit with a 10% chance to lower Def.` |
| `phantom_hack` | Description | `If the target has no buffs, lower Def.` |
| `pickaxe_flurry` | Description | `2-4 hits. Each hit raises your Atk, cap +2.` |
| `kindling` | Description | `Passive - a damaging hit that leaves a foe alive applies Kindled: 6% max HP at end of turn.` |
| `Drip` | EffectSummary | `Heal 6% of Core HP at end of turn.` |
| `Splinter` | EffectSummary | `Focus: your next spread move hits the foe you picked harder. Holds through the next turn if unused.` |
| `MEVExtracted` `Statuses.csv:41` | EffectSummary | `Next turn AP regen is reduced by 1.` |
| `MEVExtracted` | EoTAPChange | `0` |
| `BurnedTokens` `Statuses.csv:46` | StageEffects | `MeleeAtk:-1:true` |
| `BurnedTokens` | IsDebuff | `true` |
| `Unsealed` | IsBuff | `false` |
| `Shattered` | EffectSummary | `Chip 8% current HP and Def -1 for 1 turn. Refresh does not stack.` |

Check: `CardText_MatchesThePayload` for those move sentences, and `BurnedTokens_AppliesAtkOnceAndIsADebuff` (Atk −1 after step 1 and step 2, back to 0 when it expires, `isDebuff` true). No pool edit. No D-02 line: the damaging rows that change are text-only, and `deflation_mark` is unpooled.

### PROPOSAL. Crystal Focus gate, then the 0-cost rule, then Double-Spend Guard

Engine, in this order:

1. `MoveEnums` adds `SelfStartedTurnAtZeroAp`. `ChainlingInstance` gains `startedTurnAtZeroAp`, cleared at the start of the turn-start sequence and set true only when `currentAP == 0` after regen, armed windows, TurnStart passives, and Fee Collector. Same three sites that already call `ProcessPreSelectionTurnStart` (`CombatResolver.cs:346`, `:383`, `:1302`).
2. `crystal_focus` (`Moves.csv:116`): `SelectionPolicy=Gate`, `ActiveConditionType=SelfStartedTurnAtZeroAp`, `ActiveConditionThreshold=0`. Heal 10, Speed +1, AP 0, Frozen, Common stay. Description stays the "At 0 AP" sentence, and it becomes true.
3. After that gate is in, `GetEffectiveApCost` (`CombatActionEligibilityService.cs:371`) returns 0 when `move.apCost <= 0`, before the surcharge is added, and does not clear `nextMoveApSurcharge`.
4. New move row `double_spend_guard`:

| Field | Target |
|---|---|
| MoveId | `double_spend_guard` |
| DisplayName | Double-Spend Guard |
| Category | Passive |
| BaseType | None |
| Rarity | Rare |
| Targeting | Self |
| APCost | 0 |
| Tags | `PAS` |
| Description | `Passive - after you lose 1 AP to drains in a turn, further drains that turn are blocked. Does not stop regen cuts or AP-cost increases.` |
| Pool | none |

`CombatApService.Drain` takes a hostile flag. The holder's `hostileDrainTakenThisTurn` starts at 0 each turn, before Leak. The first hostile point lands. Further hostile points that turn are blocked, and a single drain larger than the remaining allowance is cut to that allowance (Leak's 2 becomes 1 when it is first). Log `Double-Spend Guard blocked N AP.` No new status. No learn-pool row.

Checks: `CrystalFocus_LegalOnlyAfterAZeroApStart`. `ZeroCostMove_StaysZeroUnderTaxed`. `DoubleSpendGuard_CutsLeakToOneAndBlocksTheNextDrain`. D-02 on this clock: 0 selections at 0 AP, so the gate adds no cast. The guard is not on the published kits.

### Explicitly not in this handoff

`lossless_spark`, `trickle_charge`, `backtrace`, `keepalive`, `core_drill`, `packed_shot`, `splinter_shot`, any new learn-pool member, a Pass for the wild CPU, D-16, D-20, D-25, D-32, a second type, STAB.

## (k) Key findings, recommendations, questions

### Key findings

- The master describes an unbuilt plan. WP0a through WP7's decided rows are in the snapshot, and none of those rows was found regressed.
- Typeless moves still inherit the attacker's type. Making them neutral lengthens every gated fight on the package-N clock, which is the D-02 direction that is allowed.
- The October empty cards are built. The remaining card bugs are sentences, Hype Burst's stat, Crystal Focus's missing gate, and a debuff counter that skips stages.
- The published clock matches r58/r61 exactly: 104/90/52 and 240/232/202, team 0 first in 822/1632, 3320 riders, 50 priority casts, 3616 signatures. Selections at 0 AP: 0.
- WP8's new moves are absent. Gating Crystal Focus and adding Double-Spend Guard cannot move this clock. The three new 0-AP moves stay out until a later pass measures them on purpose.
- The learn-pool band has 0 breaks. Every secondary type is 0. D-16, D-20, D-25, and D-32 are still Held and still unbuilt.
- The one master line that will mislead the next implementer on a live move is Rapid Strike: the table still says Rare melee 24, and the row is Uncommon ranged 10.

### Top recommendations

Ship batches 1 through 4 before any new candy move: the text pass, typeless neutral, Hype Burst's stat, and the stage-aware debuff count. Then the dodge fix and E-28. Then Crystal Focus's gate, the 0-cost exemption, and Double-Spend Guard, with no new 0-AP attack beside them. Update the master so the next agent does not rebuild WP1.

### Questions only Cronus can answer

| # | Question | Default, listed first | Blocks |
|---|---|---|---|
| Q1 | Ship typeless-as-neutral in the next combat pass, with STAB left off? | [Yes. Fights get longer on every gated cell, and the jitter stays under each seed's own baseline.] A no leaves the inherit in place | Batch 3 |
| Q2 | When a mutation makes an equipped move illegal for the new type, unequip those moves, keep them owned, and flag the loadout? | [Yes. That is the default already written in section 9. The recheck itself stays.] | The mutation recheck only |
| Q3 | Is the next drain-counterplay batch Crystal Focus's gate plus Double-Spend Guard, with Lossless Spark, Trickle Charge, and Backtrace left out? | [Yes. This clock never selects at 0 AP, and those three moves are the ones that add a free hit or an AP gift.] | Batch 6 |
| Q4 | Do D-16, D-20, D-25, and D-32 stay Held? | [Yes. r58's sensitivity is on file. This brief does not pick a timing, a Hammer rider, Overcharge, or Fragile Shell.] | WP3b and WP5 stay parked |
| Q5 | Burned Tokens: one owned Atk −1, and it is a debuff? | [Yes. The card already says the penalty ends with the status. The heal on Kindled and on Rugged already runs.] | The Tokens row only. It is unpooled |
| Q6 | Should `DebuffCountAtLeast` count a lowered stage? | [Yes. script_loop and Kreechank's signature then match their cards, and the N clock does not move.] | Batch 4 |

## Check tally

`issues_brief_v4_check.py` against this snapshot. **119 PASS / 0 FAIL / 119 claims.**

Sim: `issues_brief_v4_sim.py`. Baseline match true. Typeless-neutral gate true, jitter seed fails 0/4. Stage-debuff gate true, jitter seed fails 0/4.
