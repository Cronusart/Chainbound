# Partner borrow SR-D16

Docs only. Source is the 2026-11-02 snapshot. No repo files were edited.

## Headline

Ship **PROPOSAL (r)**: at selection, a Chainling may borrow 1 AP from its active partner only to pay a move its post-regen bar could already pay before this turn's turn-start drain. A clean 2 AP bar cannot open a 3 AP heavy.

The scripted pick is `r`. It is the passing rule with the largest drain-restore count on the 2v2 stress kit (151 restores across early, mid, and late). M1 is 0 on every cell.

(a) borrow-at-selection and (c) reserve-at-selection both fund that clean-bar heavy. On the no-drain 2v2 grid they raise the mid turn-2 KO share from 0.831 to 0.860 and the late share from 0.735 to 0.772. Both miss D-02. The published ceilings are mid .853 and late .743.

(b) borrow-on-cast stays on the no-borrow fight length and does not create those heavies. Once Fee Collector is before selection, (b) almost never fires: mid stress-kit rescues are 4 out of 14 post-selection fizzle chances, across 272 fights. Turn-start drains are already on the bar when the player picks, so there is no fizzle for (b) to catch.

## D-02 gate

The existing `hp_no_caps_sim.py` clock, option N, reproduces the published by-turn-2 shares (yes on all six cells). early is the C0 build, mid is C2, late is the r40 late build. 272 ordered species pairs.

| Mode | Band | Clock by-turn-2 | Published | Match | Median | Past turn 7 |
|---|---|---:|---:|---|---:|---:|
| 1v1 | early | 0.382 | 0.382 | yes | 3.0 | 0.000 |
| 1v1 | mid | 0.331 | 0.331 | yes | 3.0 | 0.007 |
| 1v1 | late | 0.191 | 0.191 | yes | 3.0 | 0.015 |
| 2v2 | early | 0.882 | 0.882 | yes | 2.0 | 0.000 |
| 2v2 | mid | 0.853 | 0.853 | yes | 2.0 | 0.000 |
| 2v2 | late | 0.743 | 0.743 | yes | 2.0 | 0.000 |

The borrow engine uses the same HP bodies and the same expected-damage hits, then splits selection from resolution (priority, then Speed, then team, then slot). Its no-borrow row sits on or under that clock. The gap is overkill: both partners choose the current lowest-HP foe before anyone has hit, so the second hit often lands on a foe the first hit already KO'd. The r38 clock retargets after the first hit. Equal Speed uses team then slot, the same tie-break as that clock. Seed 20261102.

| Mode | Band | Borrow-engine no-borrow | Clock |
|---|---|---:|---:|
| 1v1 | early | 0.360 | 0.382 |
| 1v1 | mid | 0.324 | 0.331 |
| 1v1 | late | 0.191 | 0.191 |
| 2v2 | early | 0.882 | 0.882 |
| 2v2 | mid | 0.831 | 0.853 |
| 2v2 | late | 0.735 | 0.743 |

A variant passes D-02 when, on every mid and late cell, both formats, both kits, its by-turn-2 share is at or under the published ceiling and at or under this engine's no-borrow, kit-off row. The second test keeps a variant from spending the small gap above. Early is reported and is not gated. 1v1 borrow cannot fire, so those rows copy the no-borrow fight.

## What the snapshot implements

[C04] Assets/Scripts has no PartnerBorrow symbol.

[C05] Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs:60 selection adds extraAvailableAp on top of currentAP.
[C06] Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs:273 projects a committed gift; Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs:271 skips a slower ally.
[C07] Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs:328 the projected gift moves are ap_donation and ap_router.
[C08] Assets/Scripts/Combat/Runtime/UI/UGUI/CombatActionSelectorBridge.cs:614 the selector asks for projected gift AP before the move panel opens.
[C10] Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs:7326 ResolveAPTransfer grants the paid cost; ap_router branch Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs:7343.
[C09] Docs/Specs/Combat/Data/Moves.csv:63 ap_router is still 2 AP and transfers up to 2.
[C19] LogNoApActionFailed calls Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs:1769 and Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs:1877; definition Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs:2055.
[C11] Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs:1063 Fee Collector runs inside BuildActionQueue on the finished execution order; target helper Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs:7239 is still the first living opposing actor.
[C12] Assets/Scripts/Combat/Runtime/Engine/CombatApService.cs:107 Drain floors at 0 with no cap; TrySpendCost Assets/Scripts/Combat/Runtime/Engine/CombatApService.cs:23 accepts a 0 cost.
[C13] Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs:107 two actives per team, roster 3 at Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs:109; Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs:270 the third Chainling is benched and is not the partner.
[C20] Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs:1057 resolution order is swaps, then the PRIOR block, then the speed block, then capture.

Work packages in this snapshot:

- WP0a: present in the working tree. [C15] WP0a markers are in the tree: Docs/Specs/Combat/Data/Moves.csv:48 OnCrit GainAP:1; Docs/Specs/Combat/Data/Statuses.csv:3 Drained regen text; Assets/Scripts/Combat/Runtime/AI/AIHelpers.cs:229 EstimateDamage overload. [C21] _meta/git_status.txt lists untracked WP0a tests plus modifications to Moves.csv and CombatResolver.cs. No later WP test file is listed.
- WP0b: absent. [C14] Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs:61 HP pick is still 5%; Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs:76 DUR clamp is still 50%. WP0b is not in this tree.
- WP1, WP2, WP4, WP6: absent from the move rows. [C16] WP1/WP2/WP4/WP6 rows are still the live ones: memory_leak recharge 0 at Docs/Specs/Combat/Data/Moves.csv:95; transaction_tax StealAP Docs/Specs/Combat/Data/Moves.csv:71; cryo 25% Docs/Specs/Combat/Data/Moves.csv:203; low_ap_burst Speed +3 Docs/Specs/Combat/Data/Moves.csv:57; defensive_reflex self-drain Docs/Specs/Combat/Data/Moves.csv:49; automated_pressure EndOfTurn Docs/Specs/Combat/Data/Moves.csv:163; fee text Docs/Specs/Combat/Data/Moves.csv:75.
- WP3a: absent. AP Router is still the live 2 AP transfer of the paid cost. [C09] [C10]
- WP3b: absent. [C04]
- WP5: parked in the master, and there is no Heavy Overcharge implementation in this pass.
- WP7: no borrow for the AI to call. Wild CPU banking stays rejected in the master (D-29).
- WP8: absent. [C17] Docs/Specs/Combat/Data/Moves.csv has no lossless_spark, trickle_charge, or double_spend row. WP8 is not in this tree.

[C01] Docs/Combat/COMBAT_ISSUES_MASTER_V3.md:97 D-16 is Held pending SR-D16.
[C02] Docs/Combat/COMBAT_ISSUES_MASTER_V3.md:83 M6 ceiling 1v1 .382/.331/.191 and 2v2 .882/.853/.743.
[C03] metrics M1 Docs/Combat/COMBAT_ISSUES_MASTER_V3.md:66, M1b mention Docs/Combat/COMBAT_ISSUES_MASTER_V3.md:114, M4 Docs/Combat/COMBAT_ISSUES_MASTER_V3.md:69.

## Sim table

2v2, 272 fights per cell. Kit off is learn-pool attacks only. Kit on is a Candy stress: every active has Fee Collector (turn start, highest-AP foe, only if that foe is above the holder), Automated Pressure (first foe to hit the holder loses 1 AP after paying), Defensive Reflex (first hit applies Taxed), and may spend its action on Transaction Tax or Memory Leak. That is a full-field stress, not a meta rate. M1 counts a fizzle of a move that was legal at selection and then lost AP to a turn-start effect. M1 total across the grid is 0.

Fight length. M6 is the D-02 result for mid and late. Early is reported.

| Variant | Band | Kit | By turn 2 | No-borrow | Published | Median KO | Past 7 | M4 | M6 |
|---|---|---|---:|---:|---:|---:|---:|---|---|
| 0 | early | off | 0.882 | 0.882 | 0.882 | 2.0 | 0.000 | ok | report |
| 0 | early | on | 0.728 | 0.882 | 0.882 | 2.0 | 0.000 | ok | report |
| 0 | mid | off | 0.831 | 0.831 | 0.853 | 2.0 | 0.000 | ok | PASS |
| 0 | mid | on | 0.684 | 0.831 | 0.853 | 2.0 | 0.007 | ok | PASS |
| 0 | late | off | 0.735 | 0.735 | 0.743 | 2.0 | 0.000 | ok | PASS |
| 0 | late | on | 0.426 | 0.735 | 0.743 | 3.0 | 0.007 | ok | PASS |
| a | early | off | 0.897 | 0.882 | 0.882 | 2.0 | 0.000 | ok | report |
| a | early | on | 0.801 | 0.882 | 0.882 | 2.0 | 0.000 | ok | report |
| a | mid | off | 0.860 | 0.831 | 0.853 | 2.0 | 0.000 | ok | FAIL |
| a | mid | on | 0.761 | 0.831 | 0.853 | 2.0 | 0.000 | ok | PASS |
| a | late | off | 0.772 | 0.735 | 0.743 | 2.0 | 0.000 | ok | FAIL |
| a | late | on | 0.526 | 0.735 | 0.743 | 2.0 | 0.000 | ok | PASS |
| b | early | off | 0.882 | 0.882 | 0.882 | 2.0 | 0.000 | ok | report |
| b | early | on | 0.728 | 0.882 | 0.882 | 2.0 | 0.000 | ok | report |
| b | mid | off | 0.831 | 0.831 | 0.853 | 2.0 | 0.000 | ok | PASS |
| b | mid | on | 0.684 | 0.831 | 0.853 | 2.0 | 0.000 | ok | PASS |
| b | late | off | 0.735 | 0.735 | 0.743 | 2.0 | 0.000 | ok | PASS |
| b | late | on | 0.426 | 0.735 | 0.743 | 3.0 | 0.000 | ok | PASS |
| c | early | off | 0.897 | 0.882 | 0.882 | 2.0 | 0.000 | ok | report |
| c | early | on | 0.809 | 0.882 | 0.882 | 2.0 | 0.000 | ok | report |
| c | mid | off | 0.860 | 0.831 | 0.853 | 2.0 | 0.000 | ok | FAIL |
| c | mid | on | 0.772 | 0.831 | 0.853 | 2.0 | 0.000 | ok | PASS |
| c | late | off | 0.772 | 0.735 | 0.743 | 2.0 | 0.000 | ok | FAIL |
| c | late | on | 0.529 | 0.735 | 0.743 | 2.0 | 0.007 | ok | PASS |
| r | early | off | 0.882 | 0.882 | 0.882 | 2.0 | 0.000 | ok | report |
| r | early | on | 0.735 | 0.882 | 0.882 | 2.0 | 0.000 | ok | report |
| r | mid | off | 0.831 | 0.831 | 0.853 | 2.0 | 0.000 | ok | PASS |
| r | mid | on | 0.691 | 0.831 | 0.853 | 2.0 | 0.007 | ok | PASS |
| r | late | off | 0.735 | 0.735 | 0.743 | 2.0 | 0.000 | ok | PASS |
| r | late | on | 0.449 | 0.735 | 0.743 | 3.0 | 0.007 | ok | PASS |
| p | early | off | 0.882 | 0.882 | 0.882 | 2.0 | 0.000 | ok | report |
| p | early | on | 0.728 | 0.882 | 0.882 | 2.0 | 0.000 | ok | report |
| p | mid | off | 0.831 | 0.831 | 0.853 | 2.0 | 0.000 | ok | PASS |
| p | mid | on | 0.684 | 0.831 | 0.853 | 2.0 | 0.000 | ok | PASS |
| p | late | off | 0.735 | 0.735 | 0.743 | 2.0 | 0.000 | ok | PASS |
| p | late | on | 0.426 | 0.735 | 0.743 | 3.0 | 0.000 | ok | PASS |
| a_repay | early | off | 0.897 | 0.882 | 0.882 | 2.0 | 0.000 | ok | report |
| a_repay | early | on | 0.801 | 0.882 | 0.882 | 2.0 | 0.000 | ok | report |
| a_repay | mid | off | 0.853 | 0.831 | 0.853 | 2.0 | 0.000 | ok | FAIL |
| a_repay | mid | on | 0.757 | 0.831 | 0.853 | 2.0 | 0.000 | ok | PASS |
| a_repay | late | off | 0.757 | 0.735 | 0.743 | 2.0 | 0.000 | ok | FAIL |
| a_repay | late | on | 0.518 | 0.735 | 0.743 | 2.0 | 0.011 | ok | PASS |
| a_repay2 | early | off | 0.890 | 0.882 | 0.882 | 2.0 | 0.000 | ok | report |
| a_repay2 | early | on | 0.787 | 0.882 | 0.882 | 2.0 | 0.000 | ok | report |
| a_repay2 | mid | off | 0.853 | 0.831 | 0.853 | 2.0 | 0.000 | ok | FAIL |
| a_repay2 | mid | on | 0.721 | 0.831 | 0.853 | 2.0 | 0.000 | ok | PASS |
| a_repay2 | late | off | 0.750 | 0.735 | 0.743 | 2.0 | 0.000 | ok | FAIL |
| a_repay2 | late | on | 0.478 | 0.735 | 0.743 | 3.0 | 0.007 | ok | PASS |
| a_t2 | early | off | 0.897 | 0.882 | 0.882 | 2.0 | 0.000 | ok | report |
| a_t2 | early | on | 0.801 | 0.882 | 0.882 | 2.0 | 0.000 | ok | report |
| a_t2 | mid | off | 0.853 | 0.831 | 0.853 | 2.0 | 0.000 | ok | FAIL |
| a_t2 | mid | on | 0.754 | 0.831 | 0.853 | 2.0 | 0.000 | ok | PASS |
| a_t2 | late | off | 0.743 | 0.735 | 0.743 | 2.0 | 0.000 | ok | FAIL |
| a_t2 | late | on | 0.504 | 0.735 | 0.743 | 2.0 | 0.000 | ok | PASS |

Borrow, fizzle, and partner disruption. Counts are events over 272 fights.

| Variant | Band | Kit | M1 | M1b | Fizzle rescues | Tempo borrows | Turn 1–2 heavies | Partner downgrades | Partner fizzles | Unused reserve |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | early | off | 0 | 0 | 0/0 | 0 | 0 | 0 | 0 | 0.000 |
| 0 | early | on | 0 | 13 | 0/13 | 0 | 0 | 0 | 0 | 0.000 |
| 0 | mid | off | 0 | 0 | 0/0 | 0 | 0 | 0 | 0 | 0.000 |
| 0 | mid | on | 0 | 20 | 0/20 | 0 | 0 | 0 | 0 | 0.000 |
| 0 | late | off | 0 | 0 | 0/0 | 0 | 0 | 0 | 0 | 0.000 |
| 0 | late | on | 0 | 24 | 0/24 | 0 | 0 | 0 | 0 | 0.000 |
| a | early | off | 0 | 0 | 0/0 | 45 | 44 | 38 | 0 | 0.000 |
| a | early | on | 0 | 17 | 0/17 | 241 | 170 | 60 | 0 | 0.000 |
| a | mid | off | 0 | 0 | 0/0 | 46 | 44 | 38 | 0 | 0.000 |
| a | mid | on | 0 | 24 | 0/24 | 263 | 175 | 63 | 0 | 0.000 |
| a | late | off | 0 | 0 | 0/0 | 58 | 52 | 42 | 0 | 0.000 |
| a | late | on | 0 | 22 | 0/22 | 367 | 206 | 77 | 2 | 0.000 |
| b | early | off | 0 | 0 | 0/0 | 0 | 0 | 0 | 0 | 0.000 |
| b | early | on | 0 | 10 | 3/13 | 0 | 0 | 0 | 0 | 0.000 |
| b | mid | off | 0 | 0 | 0/0 | 0 | 0 | 0 | 0 | 0.000 |
| b | mid | on | 0 | 10 | 4/14 | 0 | 0 | 0 | 0 | 0.000 |
| b | late | off | 0 | 0 | 0/0 | 0 | 0 | 0 | 0 | 0.000 |
| b | late | on | 0 | 10 | 6/16 | 0 | 0 | 0 | 0 | 0.000 |
| c | early | off | 0 | 0 | 0/0 | 45 | 44 | 38 | 0 | 0.196 |
| c | early | on | 0 | 10 | 0/10 | 243 | 180 | 190 | 0 | 0.611 |
| c | mid | off | 0 | 0 | 0/0 | 46 | 44 | 38 | 0 | 0.179 |
| c | mid | on | 0 | 10 | 0/10 | 260 | 186 | 200 | 0 | 0.617 |
| c | late | off | 0 | 0 | 0/0 | 58 | 52 | 42 | 0 | 0.147 |
| c | late | on | 0 | 10 | 0/10 | 364 | 216 | 250 | 0 | 0.618 |
| r | early | off | 0 | 0 | 0/0 | 0 | 0 | 0 | 0 | 0.000 |
| r | early | on | 0 | 20 | 0/20 | 33 | 8 | 2 | 0 | 0.000 |
| r | mid | off | 0 | 0 | 0/0 | 0 | 0 | 0 | 0 | 0.000 |
| r | mid | on | 0 | 28 | 0/28 | 39 | 8 | 1 | 0 | 0.000 |
| r | late | off | 0 | 0 | 0/0 | 0 | 0 | 0 | 0 | 0.000 |
| r | late | on | 0 | 28 | 0/28 | 79 | 8 | 8 | 0 | 0.000 |
| p | early | off | 0 | 0 | 0/0 | 0 | 0 | 0 | 0 | 0.000 |
| p | early | on | 0 | 10 | 3/13 | 0 | 0 | 0 | 0 | 0.000 |
| p | mid | off | 0 | 0 | 0/0 | 0 | 0 | 0 | 0 | 0.000 |
| p | mid | on | 0 | 10 | 4/14 | 0 | 0 | 0 | 0 | 0.000 |
| p | late | off | 0 | 0 | 0/0 | 0 | 0 | 0 | 0 | 0.000 |
| p | late | on | 0 | 10 | 6/16 | 0 | 0 | 0 | 0 | 0.000 |

1v1 is N/A for borrow. The roster's third Chainling is benched [C13], and nothing in the resolver lends bench AP [C04]. A 1v1 clock has one active and no partner, so every variant copies the no-borrow fight. Kit-off 1v1 by-turn-2 is early 0.360, mid 0.324, late 0.191. The full-field drain kit stalls 1v1 (M4): past-turn-7 shares early 0.081, mid 0.096, late 0.132, with medians 4.0 / 5.0 / 5.0. 2v2 under the same kit stays under the stall line. Borrow cannot help the 1v1 stall.

Learn pools: 3 of 17 playable species have a 1 AP attack (crackett, humpacked, rattlestake). 10 have a 3 AP or heavier attack. None have a 0 AP attack. A partner that wants to lend usually Passes or clicks a cheaper move. That is enough for (a) and (c) to miss the gate: mid, kit off, they land 44 turn-1 or turn-2 heavies the borrower's own bar could not pay.

(c) on the stress kit locks a reserve on tight spends. Mid unused-reserve share is 0.617 with 200 partner downgrades. The reserve often locks AP that the borrower never needs, and the partner has already clicked the cheaper move.

If Fee Collector stayed where the live code runs it, after selection [C11], those drains would be M1 fizzles. On the no-borrow stress kit the sim counts selections that would have fizzled that way: mid 106, late 188. WP1 moves that drain to before selection, which is why (b) stops seeing it and (r) can.

## Interactions

AP Router (D-14, not in this tree [C09] [C10]). Turn 1 both bars are at 2. The decided router spends 1 and gives 2, so the receiver ends at 4 and can pay a 3 or a 4 without borrow. Borrow alone takes the receiver to 3 and cannot pay a 4. Stacking the giver's leftover 1 on top of the gift takes the receiver to 5 and the giver to 0. Live projection only counts a faster ally's gift (ResolveCommittedFasterGiftAp). A slower router's +2 is not spendable at selection. Borrow of the giver's leftover 1 can be selected only if that leftover is already unspent, which a 1-cost router leaves. (r) looks at the bar after that projection. A clean gift that already pays the move does not also borrow.

Double-Spend Guard and Keepalive are WP8 and are not in this tree [C17]. They would stop some of the drains (r) restores. They do not create a clean-bar heavy. Borrow and the guards answer different turns: the guard keeps the AP, (r) gives 1 back when the guard did not.

Zero-AP moves. TrySpendCost accepts a cost of 0 [C12], so a 0-cost move ignores AP denial and never enters M1 or M1b. No playable learn-pool attack has cost 0. Lossless Spark is a WP8 move and is not in Moves.csv [C17].

Rest (D-09) is not in this tree. [C18] Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs:1607 Pass logs the pass and does not clear nextMoveApSurcharge. D-09 Rest is not in this tree. Taxed still rides until it expires. A later Rest that clears Taxed is an alternative to borrowing for a +1 surcharge, and it gives no damage, so it is safe under D-02. (r) should not borrow to pay Taxed if the player can Rest; the sim's Taxed comes from Defensive Reflex on the stress kit and is paid by the normal cost check.

AI. D-29 says the wild CPU does not bank. (a) and (c) ask the partner to click a cheaper move on purpose. A greedy picker that spends its best move will lend only when that move already left 1 AP over. (r) in this grid barely needs a downgrade (mid stress kit 1 downgrade, 39 restores), so a greedy partner that already has surplus can fund it. Teaching the wild CPU to Pass so a partner can open a heavy would recreate (a) and miss D-02. The player UI can offer (r). The wild CPU should take it only when the surplus is already there.

Speed. [C22] Docs/Specs/Combat/Data/Moves.csv:4 Quick Jab carries the PRIOR tag. Quick Jab is the only PRIOR attack inside the 17 learn pools the clock uses (the sim's priority list is baseline_jab). Same-species partners share Speed, so slot 0 resolves before slot 1. (r) moves the AP at selection, so that order does not decide whether the point exists. (b) moves it at cast, so the earlier slot can take the later slot's bar. In this grid those takes were spare AP: (b) partner fizzles are 0 / 0 / 0 on the stress kit.

## Offsets for the rules that miss D-02

PROPOSAL costs tried on top of (a), same gate. None of them pass every mid and late cell.

| Offset | Mid kit-off by-turn-2 | Late kit-off | Published mid / late | Same-engine mid / late | Result |
|---|---:|---:|---|---|---|
| (a) no extra cost | 0.860 | 0.772 | 0.853 / 0.743 | 0.831 / 0.735 | FAIL |
| PROPOSAL borrower next regen -1 | 0.853 | 0.757 | 0.853 / 0.743 | 0.831 / 0.735 | FAIL |
| PROPOSAL borrower next regen -2 | 0.853 | 0.750 | 0.853 / 0.743 | 0.831 / 0.735 | FAIL |
| PROPOSAL no tempo borrow on turn 1 | 0.853 | 0.743 | 0.853 / 0.743 | 0.831 / 0.735 | FAIL |
| (c) reserve, no extra cost | 0.860 | 0.772 | 0.853 / 0.743 | 0.831 / 0.735 | FAIL |

Regen -1 and regen -2 still leave the late kit-off share above .743. Banning turn-1 tempo lands late at 0.743, under the published .743, and mid at 0.853, under the published .853, while both stay above this engine's no-borrow row (0.831 and 0.735). Turn-2 heavies are exactly what the by-turn-2 gate measures, so a turn-1 ban does not hold the line. The change that does hold it is (r): do not lend for a move the clean bar could not pay.

## How it reads on the bars

- (a). The partner's bar drops 1 as soon as the borrower confirms. The heavy is lit whenever the partner has 1 unspent. The second slot has to see that drop before it confirms, or it will queue a move the bar no longer pays.
- (b). Both bars look normal at selection. During resolution the partner loses 1 and can fizzle with the existing no-AP popup. The borrower gets no warning at pick time.
- (c). The partner's bar shows a locked pip, and the borrower's card says the move may borrow 1. If the cast pays from the borrower's own AP, the pip returns. The partner's click was already the cheaper one, so the returned point does not give them their original move back.
- (r). On a clean bar the heavy stays unaffordable, the same as today. After a turn-start drain of 1, the move the pre-drain bar could pay lights with a borrow tag, and confirming greys one surplus pip on the partner. The partner's own queued cost stays payable.

## WP3b handoff for (r)

PROPOSAL, for after Cronus accepts (r). Depends on WP1, because Fee Collector has to run before selection. Shipping (r) on top of the live queue-build drain misses the drain and leaves the M1 fizzle in place [C11].

- `CombatActionEligibilityService.EvaluateMoveSelection` already takes `extraAvailableAp` [C05]. Add a sibling of `ResolveCommittedFasterGiftAp` [C06], for example `ResolvePartnerRestoreAp`. It returns 1 only when all of these hold: the actor is exactly 1 short of a move its post-regen AP could pay; a turn-start drain (Fee Collector, a Memory Leak window, not signature Drained) made that gap; the active partner's current AP minus that partner's queued move cost is at least 1; this actor has not borrowed yet this turn. A slower router's gift stays out of the projection [C06]. A faster router's projected gift counts as AP in hand, and this method does not add a second point on top of a gift that already pays the move.
- Call it from `CombatActionSelectorBridge` where `ResolveCommittedFasterGiftAp` is already called [C08], and add the result to `extraAvailableAp`.
- On confirm, move 1 AP in the resolver before the queue is built, and store the loan on the action so execution spends the borrower's own bar. Do not take the point again at cast. `TrySpendCost` then sees a legal cost [C12]. A failed loan must not reach `LogNoApActionFailed` [C19].
- The partner's queued move is validated against the bar after the loan. If it would not pay, the borrow is refused.
- Cap 1 per borrower per turn. Bench Chainlings are not lenders [C13].
- Acceptance: `PartnerBorrow_RestoresOneAfterTurnStartDrain` (borrower at 3, Fee Collector at turn start leaves 2, partner queued a 1 AP move and has 1 left, borrower selects and fires the 3 AP move, partner still fires the 1 AP move). `PartnerBorrow_DoesNotFundCleanBarThreeAp` (both at 2, no turn-start drain, the 3 AP move stays illegal even if the partner queued a 1 AP move). `PartnerBorrow_RefusesWhenPartnerMoveWouldFizzle`. `PartnerBorrow_OneApDoesNotCoverATwoPointLeak`. M1 stays 0. The old `PartnerBorrow_AllowsTurnOneThreeApHeavy` describes (a), which misses D-02, so it is not the ship test.
- Match the newline style already in the file. `CombatResolver.cs` and `CombatActionEligibilityService.cs` in this snapshot are LF.
- No edits under `Docs/GameTheory/`, `AgentScripts/`, or `Supabase/supabase/.temp/`. No commits and no pushes from the implementer.

## Questions only Cronus can answer

1. Accept PROPOSAL (r) as the WP3b rule? Default: yes. Blocks the borrow implementation.
2. Should (r) also undo signature Drained's regen cut? Default: no. Drained is the Bot chemistry payoff, and the N baseline already includes it. Blocks the restore formula.
3. May the partner be forced off their best move, or only lend AP their queued move does not need? Default: surplus only. Blocks the lender check. This run's (r) almost never needed a downgrade.
4. Does the wild CPU use (r)? Default: only when its greedy move already left the surplus. It does not Pass in order to lend. Blocks the WP7 follow-up.
5. Does a faster ally's AP Router gift count as AP in hand before (r) is considered? Default: yes, and (r) adds nothing when the gift already pays the move. Blocks the projection order next to [C06].
6. Can a benched Chainling lend? Default: no, active partner only [C13]. Blocks the lender search.
7. Retire `PartnerBorrow_AllowsTurnOneThreeApHeavy`? Default: yes, replace it with the four tests in the handoff. Blocks the WP3b acceptance list.

## Check tally

Code and snapshot claims: 22 PASS, 0 FAIL, 22 total.

- C01 PASS. Docs/Combat/COMBAT_ISSUES_MASTER_V3.md:97 D-16 is Held pending SR-D16
- C02 PASS. Docs/Combat/COMBAT_ISSUES_MASTER_V3.md:83 M6 ceiling 1v1 .382/.331/.191 and 2v2 .882/.853/.743
- C03 PASS. metrics M1 Docs/Combat/COMBAT_ISSUES_MASTER_V3.md:66, M1b mention Docs/Combat/COMBAT_ISSUES_MASTER_V3.md:114, M4 Docs/Combat/COMBAT_ISSUES_MASTER_V3.md:69
- C04 PASS. Assets/Scripts has no PartnerBorrow symbol
- C05 PASS. Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs:60 selection adds extraAvailableAp on top of currentAP
- C06 PASS. Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs:273 projects a committed gift; Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs:271 skips a slower ally
- C07 PASS. Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs:328 the projected gift moves are ap_donation and ap_router
- C08 PASS. Assets/Scripts/Combat/Runtime/UI/UGUI/CombatActionSelectorBridge.cs:614 the selector asks for projected gift AP before the move panel opens
- C09 PASS. Docs/Specs/Combat/Data/Moves.csv:63 ap_router is still 2 AP and transfers up to 2
- C10 PASS. Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs:7326 ResolveAPTransfer grants the paid cost; ap_router branch Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs:7343
- C11 PASS. Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs:1063 Fee Collector runs inside BuildActionQueue on the finished execution order; target helper Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs:7239 is still the first living opposing actor
- C12 PASS. Assets/Scripts/Combat/Runtime/Engine/CombatApService.cs:107 Drain floors at 0 with no cap; TrySpendCost Assets/Scripts/Combat/Runtime/Engine/CombatApService.cs:23 accepts a 0 cost
- C13 PASS. Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs:107 two actives per team, roster 3 at Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs:109; Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs:270 the third Chainling is benched and is not the partner
- C14 PASS. Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs:61 HP pick is still 5%; Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs:76 DUR clamp is still 50%. WP0b is not in this tree
- C15 PASS. WP0a markers are in the tree: Docs/Specs/Combat/Data/Moves.csv:48 OnCrit GainAP:1; Docs/Specs/Combat/Data/Statuses.csv:3 Drained regen text; Assets/Scripts/Combat/Runtime/AI/AIHelpers.cs:229 EstimateDamage overload
- C16 PASS. WP1/WP2/WP4/WP6 rows are still the live ones: memory_leak recharge 0 at Docs/Specs/Combat/Data/Moves.csv:95; transaction_tax StealAP Docs/Specs/Combat/Data/Moves.csv:71; cryo 25% Docs/Specs/Combat/Data/Moves.csv:203; low_ap_burst Speed +3 Docs/Specs/Combat/Data/Moves.csv:57; defensive_reflex self-drain Docs/Specs/Combat/Data/Moves.csv:49; automated_pressure EndOfTurn Docs/Specs/Combat/Data/Moves.csv:163; fee text Docs/Specs/Combat/Data/Moves.csv:75
- C17 PASS. Docs/Specs/Combat/Data/Moves.csv has no lossless_spark, trickle_charge, or double_spend row. WP8 is not in this tree
- C18 PASS. Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs:1607 Pass logs the pass and does not clear nextMoveApSurcharge. D-09 Rest is not in this tree
- C19 PASS. LogNoApActionFailed calls Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs:1769 and Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs:1877; definition Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs:2055
- C20 PASS. Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs:1057 resolution order is swaps, then the PRIOR block, then the speed block, then capture
- C21 PASS. _meta/git_status.txt lists untracked WP0a tests plus modifications to Moves.csv and CombatResolver.cs. No later WP test file is listed
- C22 PASS. Docs/Specs/Combat/Data/Moves.csv:4 Quick Jab carries the PRIOR tag

Sim checks: clock reproduction PASS; M1 total 0 (PASS); recommended variant r passes D-02 (PASS).

Numbers in this file come from `partner_borrow_sr_d16_sim.py` via `partner_borrow_sr_d16_results.json`.

