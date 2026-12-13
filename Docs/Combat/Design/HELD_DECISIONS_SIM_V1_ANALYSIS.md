# Held decisions sim V1 (r58): D-16, D-20, D-25, D-32, and an adopted-decision regression check

Analysis only. Every recommendation here is a **PROPOSAL** for Cronus to accept or reject. No gameplay code or data was edited. No branch, commit, push or pull request was made. `Docs/GameTheory` was not opened. No `.env`, keypair or wallet file was read.

- Snapshot: the local tree at 2026-11-27 00:09 CT (`git ls-files -co` under `Assets/Data/Combat`, `Assets/Scripts/Combat`, `Docs/Combat`, `Docs/Specs/Combat`). Drift baseline: the r57 snapshot, 2026-11-05 06:41 CT.
- Sim: `held_decisions_sim_v1_sim.py` (this round), on the engines `held_items_d20_d25_d32_sim.py`, `drain_guard_zero_ap_sim.py`, `hp_no_caps_sim.py` and `hp_cycle_scaling_sim.py` already in `Docs/Combat/Design/`. Output: `held_decisions_sim_v1_sim.out`, `held_decisions_sim_v1_results.json`.
- Check: `held_decisions_sim_v1_check.py` and `held_decisions_sim_v1_check.out`. Every number in this doc comes from one of its PASS lines, or from a table row it renders and then finds verbatim in this doc.

## Verdicts (PROPOSAL)

| item | proposal | variant | matching cost | key numbers |
|---|---|---|---|---|
| D-16 partner borrow | **Revise, then ship** | (r) restore only | none needed | Only timing that passes D-02 in all 4 packages. Mean change -0.015..+0.000. 46 / 192 / 18 / 18 borrows (current / decided / drain / drain+counter). Drain holders' win rate +0.0 pp greedy, -0.9 pp bank. |
| D-20 Hammer Sync rider | **Ship** | `d20_stack` (on hit, living partner +1 AP, no reselect) | none needed | Passes every gate in all 4 packages. Mean change -0.015..+0.000. No type moves (Node +0.0 pp). The 4 AP price instead costs Node -4.7 / -6.2 pp. |
| D-25 Heavy Overcharge | **Drop** (close WP5); D-26 closes with it | none | n/a | Full rule fails bank 1v1 late in all 4 packages (-0.037 current). Duration subsets fire 38-1000 times per grid and are inert. Regen-tax versions are a nerf (+0.125, Forked -7.8 pp). |
| D-32 Fragile Shell | **Drop** as written | none | n/a | Lengthens every gated cell (+0.007..+0.419), but late 2v2 median stays 2.0 on every arm. 12% arms trip the M4 stall (1v1 late past-7 0.0809). |

D-16 and D-20 are compatible: (r) restores only drained AP at selection, and the Hammer Sync gift lands on hit after selection, so (r) must not count a pending gift as AP (unchanged from the r50 note).

## Lens 2: regression of adopted decisions (current local data)

All adopted items still hold. Two known gaps remain, both queued under WP8 and both unchanged since r57.

| decision | status on 2026-11-27 | check |
|---|---|---|
| D-01 half taper | `baseMaxHP` equals `tapered(raw, 102, 168)` on all 17 playable species. CofiLootwak (boss) stays at 168. | R01, R02 |
| D-01 3% HP picks | `cyclePickHpPercent 0.03`, `cycleAutoHpPercent 0.05` | R03 |
| D-01 heals and barriers read Core HP | `CoreMaxHP` = tapered base + IV + Cycle auto. `sustainAnchor` is Core. 9 engine call sites use `ResolveAnchor`. | R04 |
| D-01 DUR retier | 3-4 / 4-6 / 6-9 / 9-12 / 12-16% in assets. Reads the raw base, with no clamp. | R05, R06 |
| D-05 Automated Pressure | OnTargeted, DrainAP 1, first targeter only. The hook is dispatched. It is in no learn pool. | R08 |
| D-07 Double-Spend Guard | Not in the tree yet (WP8, pending; it was also absent at r57) | R09 |
| D-08 drains floor at 0 | Holds. The zero-AP moves are not in data yet (WP8, pending). | R10 |
| D-08 gap: 0-cost moves ignore denial | **Not implemented.** `GetEffectiveApCost` adds the Taxed surcharge to 0-cost moves. | R12 |
| D-08 gap: Crystal Focus 0 AP gate | **Not implemented.** The text says "At 0 AP", but there is no gate field and no zero-AP flag. | R11 |
| D-10 1 AP sparks | The damaging 1 AP moves are `baseline_jab`, `lean_hit` and `rapid_strike`. No spark rows yet (WP8, pending). | R13 |
| D-28 / PS-01 Low AP Burst | +1 AP at 1 AP or less (confirmed 2026-11-06); Surge gate at 2 or less | R25 |
| Learn-pool rarity plan | 17 pools. Wild bodies follow the 3+1+strict-signature band. Starters keep a unique top signature. 0 violations. No pool change since r57. | R18, R19, R20 |
| Learn weights | 1000 / 625 / 375 / 163 / 66.1 / 17.7, matching `CHAINLING_PROGRESSION_GRANTS.md` | R21 |
| Type-based equip eligibility | Typeless, primary, entangled, Meme, off-type exceptions and exclusives. No secondary-type path. Every species has `secondaryType 0`. | R23, R24 |
| D-02 ceilings | Master values unchanged. The N clock reproduces 104 / 90 / 52 and 240 / 232 / 202 of 272. | R26, S01 |
| Holds | Master V3 still marks D-16, D-20, D-25 and D-32 Held, and D-26 N/A. | R27 |

### Drift since r57 (2026-11-05 06:41 CT)

1. **Rapid Strike rework** (commit 352c2c44, 2026-11-08 19:27 CT, "rebalances Rapid Strike"; tests updated in 28179cba to 45 Uncommon and 43 Rare). It went from Rare melee, power 24, single target to Uncommon ranged, AllEnemies, power 10, 1 AP with priority. It is in no learn pool and no sim kit, so it moves none of these numbers (R14, R16, R17, S03). **Doc drift:** master V3 still lists it as Rare melee 24 (VPA 24.69), and that row is the D-10 1 AP pricing reference (R15).
2. `MatchmakingConfig_Default.turnForfeitMissedTurns` went from 2 to 3. This is a PvP timer, not a combat-balance number (R30).
3. Engine `.cs` changes are narration and logging only. 81 removed lines; every gameplay call reappears (an added optional log-tag argument, or a declaration split inside a narration cause scope). The turn-regen formula is unchanged (R32).
4. Nothing else changed: the move-pool, status and modifier CSVs are identical, and Moves.csv differs only in `rapid_strike` (R28, R29).

These are not drift, but are worth knowing:
- The five DUR descriptions say "% of Core HP" while the code (and D-01) use the raw base (R07). This is wording only.
- `Assets/Data/Combat/Modifiers/Catalog/ModifierCatalog 1.asset` is a stale copy holding 82 of the 109 modifiers. It is unchanged since r57 (R31).
- Forkrook's plan text still says "Rare Rapid Strike". The pool passes the band rule and predates r57 (R22).
- The r50 clock models Low AP Burst at 2 AP or less, but no sim kit carries it, so the clock is unaffected (S03). This explains the one stale expectation (A07) when the r50 check is rerun on current data: 1358 of 1359 pass.

## Method

- Clock: package N (raw HP through the D-01 taper, Core-anchored sustain). It reproduces the published M6 by-turn-2 ceilings exactly (S01). The decided greedy copy control equals the r50 held-items control, 68 / 38 / 198 / 162 (S02).
- Gates (D-02). The gated cells are 1v1 mid and late and 2v2 mid and late; early is reported but not gated. An arm fails a cell if:
  - its turn-2 KO count is above its own control's;
  - its turn-2 KO count is above the N ceiling count; or
  - its mean fight length is more than 0.02 turns below the control's.

  An arm is **inert** on a grid when every gated count and mean equals the control's. M4 stall means a median over 7, or a past-7 share of at least 0.08.
- Packages:
  - `current`: live pools only.
  - `decided`: the WP8 kit that is decided but not yet in the tree.
  - `drain`: the SR-WP8 drain kit (Fee Collector on Deghoul and Balloom; Automated Pressure and Packet Skim on Kitsauto).
  - `drain_counter`: the drain kit plus the decided counters.
- Policies: `greedy` (the wild CPU) and `bank` (the player lens). Layouts: `copy` (both slots the same species) and `cross` (each partner is the other species). D-32 and the drain packages run copy only, as in r50.
- Win rate by type uses copy-layout fights, so each species is credited with its own wins, and pools the gated cells. Several types have one species, so 1.6 pp is one fight in 64.
- D-16 timings, each with offsets:
  - (a): borrow at selection.
  - (b): borrow at cast when 1 AP short.
  - (c): reserve or lock with an insurance lock when a foe has a drain tool.
  - **(r)**: at selection, only when the borrower lost AP to a drain this turn, capped at the AP lost, to pay a move the pre-drain bar could pay.
  - (rcast): the (r) test applied at cast.
  - Offsets: `repay` cuts the borrower's next regen by 1, `repay2` by 2, and `once` allows one borrow per team per battle.
- D-20, D-25 and D-32 arms are the r50 definitions (`HELD_ITEMS_D20_D25_D32_ANALYSIS.md`). The live x1.2 buffed-partner rider is omitted from both control and arms.

## D-16 partner borrow: PROPOSAL revise to (r) and ship

- Every timing that can open a move the pre-drain bar could not pay shortens 2v2:
  - (a): -0.118 in current, -0.140 in decided.
  - (c): -0.110 and -0.147.
  - (b): -0.044 in current, -0.132 in drain+counter.
  - (rcast): -0.037 in current, -0.140 in drain+counter.
- The offsets do not rescue any of these. `repay` and `repay2` still fail the cross layout. `once` still fails bank cross and the drain lens. The closest, `b16_b_once_repay`, fails bank cross 2v2 in current (-0.022) and two decided cells (S05).
- (r) is the only timing that passes every gated cell in every package (S04):
  - mean change -0.015 to +0.000;
  - 46 / 192 / 18 / 18 borrows;
  - no type moves (S09).
- Effect on AP drain:
  - Drain holders' win rate is unchanged under greedy and -0.9 pp under bank (0.231 to 0.222).
  - AP drained is unchanged (2400 / 2696).
  - So (r) softens drain only when the drained body was about to use the AP. It does not undo Bot's AP-denial job.
- Proposed rule text: "Once per turn, a partner may give 1 AP to an ally that lost AP to a drain this turn, before actions resolve. The amount is capped at the AP lost, and the ally may use it only on a move that its bar could have paid before the drain."
- No matching cost is needed. The rider is small, and it will rarely fire for the wild CPU: it made 0 borrows under greedy copy in current or the drain lens.

## D-20 Hammer Sync partner rider: PROPOSAL ship `d20_stack`

- `d20_stack` passes every gate in all four packages, with mean change -0.015 to +0.000 (S06).
  - Gift counts: 420 / 332 / 264 / 208 across all grids.
  - No type's win rate moves by even one fight; Node (Validape) is +0.0 pp (S09).
  - Drain holders' bank win rate falls 0.6 pp.
- `d20_reselect` gives identical numbers, but it is a second selection rule on top of D-16 (r). Do not ship both.
- `d20_cover` also passes, with fewer gifts (288 in current).
- The matching-cost arms are not needed:
  - The `_pen` arms (next regen -1) are mostly inert. Where they move, the range is -0.015 (decided bank cross) to +0.037 (current bank cross).
  - `d20_ap4` lengthens fights (+0.000 to +0.081, S10) but costs Node -4.7 pp greedy and -6.2 pp bank.
- This matches the r50 revive verdict, now confirmed on current data and in the drain packages.

## D-25 Heavy Overcharge: PROPOSAL drop (close WP5); D-26 closes with it

- The full rule (`oc_all_a` / `oc_all_b`, both D-26 wordings) fails bank 1v1 late in all four packages. Current bank 1v1 late goes from 4.353 to 4.316; the turn-2 count stays at 28 (S07). This is the after-turn-2 shortening r38 warned about.
- Duration-only, 4 AP duration and Slowed+Jammed fire 38 to 1000 times per grid, yet are inert on every grid. They add rules text and give no fight outcome.
- `oc_burn_dur` passes, but it is the Burn tier II buff r38 said not to ship, and it moves current bank by -0.015.
- The regen-tax versions lengthen fights by up to +0.125 and cost Forked -7.8 pp. That makes them a nerf, not a payoff.
- Effect on AP drain: none (the drain holders' win rate is unchanged). The Bot drain-now clause is an active drain under D-33, and Bot already holds the denial job.

## D-32 Fragile Shell: PROPOSAL drop as written

- Every shell arm lengthens every gated cell. The minimum change is +0.007 and the maximum +0.419 (S10).
- No arm meets the shell's own acceptance test (`FragileShell_LiftsLate2v2MedianToThree`). The late 2v2 median stays 2.0 on every arm in current and decided (S08).
- `shell_12c` and `shell_12m` trip the M4 stall at 1v1 late: past-7 rises from 0.0368 to 0.0809.
- The stall-free arms are `shell_8c` (past-7 0.0588) and `shell_6c` (0.0515). They mostly help Forkrook: +6.2 and +4.7 pp bank (Forked bank control 0.266).
- Effect on AP drain: within 0.3 pp.
- If Cronus wants a fragile-body lever anyway, that needs a new acceptance test. `shell_6c` would then be the stall-free starting point. As in r50, a new innate must not enter a learn pool, because that would break the 3+1+signature band.

## Tables (rendered by the check)

### Baselines (control, PROPOSAL arms off)

| package | policy | layout | 1v1 mid k2 / mean | 1v1 late k2 / mean | 2v2 mid k2 / mean | 2v2 late k2 / mean |
|---|---|---|---|---|---|---|
| current | greedy | copy | 62 / 3.596 | 32 / 4.169 | 196 / 2.118 | 162 / 2.434 |
| current | greedy | cross | 62 / 3.596 | 32 / 4.169 | 174 / 2.390 | 132 / 2.794 |
| current | bank | copy | 56 / 3.721 | 28 / 4.353 | 188 / 2.228 | 158 / 2.522 |
| current | bank | cross | 56 / 3.721 | 28 / 4.353 | 162 / 2.493 | 120 / 2.934 |
| decided | greedy | copy | 68 / 3.574 | 38 / 4.154 | 198 / 2.110 | 162 / 2.419 |
| decided | greedy | cross | 68 / 3.574 | 38 / 4.154 | 182 / 2.346 | 136 / 2.735 |
| decided | bank | copy | 64 / 3.588 | 34 / 4.250 | 198 / 2.191 | 162 / 2.463 |
| decided | bank | cross | 64 / 3.588 | 34 / 4.250 | 178 / 2.404 | 138 / 2.809 |
| drain | greedy | copy | 62 / 4.191 | 32 / 4.794 | 170 / 2.559 | 144 / 2.868 |
| drain | bank | copy | 56 / 4.353 | 28 / 5.059 | 158 / 2.713 | 136 / 3.015 |
| drain_counter | greedy | copy | 68 / 4.154 | 38 / 4.772 | 174 / 2.522 | 144 / 2.853 |
| drain_counter | bank | copy | 64 / 4.235 | 34 / 4.934 | 172 / 2.640 | 142 / 2.963 |

N ceiling (turn-2 KOs of 272): 1v1 mid 90, 1v1 late 52, 2v2 mid 232, 2v2 late 202.

### D-16 partner borrow

| arm | package | gate failures (policy/layout: cells) | worst mean change | inert | effect count (all grids) |
|---|---|---|---|---|---|
| b16_a | current | greedy/copy: 2v2 mid, 2v2 late; greedy/cross: 2v2 mid, 2v2 late; bank/copy: 2v2 mid, 2v2 late; bank/cross: 2v2 mid, 2v2 late | -0.118 | no | 3320 |
| b16_a | decided | greedy/copy: 2v2 mid, 2v2 late; greedy/cross: 2v2 mid, 2v2 late; bank/copy: 2v2 mid, 2v2 late; bank/cross: 2v2 mid, 2v2 late | -0.140 | no | 4322 |
| b16_a | drain | greedy/copy: 2v2 mid, 2v2 late; bank/copy: 2v2 mid, 2v2 late | -0.074 | no | 992 |
| b16_a | drain_counter | greedy/copy: 2v2 mid, 2v2 late; bank/copy: 2v2 mid, 2v2 late | -0.213 | no | 1512 |
| b16_a_repay | current | greedy/copy: 2v2 late; greedy/cross: 2v2 mid, 2v2 late; bank/copy: 2v2 mid, 2v2 late | +0.000 | no | 3210 |
| b16_a_repay | decided | greedy/copy: 2v2 mid, 2v2 late; greedy/cross: 2v2 mid, 2v2 late | -0.059 | no | 3826 |
| b16_a_repay | drain | greedy/copy: 2v2 late; bank/copy: 2v2 mid, 2v2 late | +0.000 | no | 1118 |
| b16_a_repay | drain_counter | greedy/copy: 2v2 mid, 2v2 late; bank/copy: 2v2 mid | -0.085 | no | 1508 |
| b16_b | current | greedy/copy: 2v2 mid, 2v2 late; greedy/cross: 2v2 late; bank/copy: 2v2 mid, 2v2 late; bank/cross: 2v2 mid, 2v2 late | -0.044 | no | 636 |
| b16_b | decided | greedy/copy: 2v2 mid, 2v2 late; greedy/cross: 2v2 late; bank/copy: 2v2 mid, 2v2 late; bank/cross: 2v2 mid, 2v2 late | -0.051 | no | 568 |
| b16_b | drain | greedy/copy: 2v2 mid, 2v2 late; bank/copy: 2v2 mid, 2v2 late | -0.125 | no | 1038 |
| b16_b | drain_counter | greedy/copy: 2v2 mid, 2v2 late; bank/copy: 2v2 mid, 2v2 late | -0.132 | no | 878 |
| b16_c | current | greedy/copy: 2v2 mid, 2v2 late; greedy/cross: 2v2 mid, 2v2 late; bank/copy: 2v2 mid, 2v2 late; bank/cross: 2v2 mid, 2v2 late | -0.110 | no | 2440 |
| b16_c | decided | greedy/copy: 2v2 mid, 2v2 late; greedy/cross: 2v2 mid, 2v2 late; bank/copy: 2v2 mid, 2v2 late; bank/cross: 2v2 mid, 2v2 late | -0.147 | no | 3148 |
| b16_c | drain | greedy/copy: 2v2 mid, 2v2 late; bank/copy: 2v2 mid, 2v2 late | -0.074 | no | 692 |
| b16_c | drain_counter | greedy/copy: 2v2 mid, 2v2 late; bank/copy: 2v2 mid, 2v2 late | -0.107 | no | 1044 |
| b16_r | current | none | +0.000 | yes | 46 |
| b16_r | decided | none | -0.015 | no | 192 |
| b16_r | drain | none | -0.007 | no | 18 |
| b16_r | drain_counter | none | +0.000 | yes | 18 |
| b16_rcast | current | greedy/copy: 2v2 mid, 2v2 late; greedy/cross: 2v2 late; bank/copy: 2v2 mid; bank/cross: 2v2 mid, 2v2 late | -0.037 | no | 632 |
| b16_rcast | decided | greedy/copy: 2v2 mid, 2v2 late; greedy/cross: 2v2 mid, 2v2 late; bank/copy: 2v2 mid, 2v2 late; bank/cross: 2v2 mid, 2v2 late | -0.066 | no | 754 |
| b16_rcast | drain | greedy/copy: 2v2 mid, 2v2 late; bank/copy: 2v2 mid, 2v2 late | -0.132 | no | 954 |
| b16_rcast | drain_counter | greedy/copy: 2v2 mid, 2v2 late; bank/copy: 2v2 mid, 2v2 late | -0.140 | no | 820 |
| b16_b_repay | current | greedy/cross: 2v2 late; bank/cross: 2v2 mid, 2v2 late | -0.037 | no | 676 |
| b16_b_repay | decided | greedy/cross: 2v2 late; bank/cross: 2v2 mid, 2v2 late | -0.037 | no | 704 |
| b16_b_repay | drain | none | +0.000 | no | 1006 |
| b16_b_repay | drain_counter | none | +0.000 | no | 1388 |
| b16_c_repay | current | greedy/copy: 2v2 late; greedy/cross: 2v2 mid; bank/copy: 2v2 mid, 2v2 late | -0.051 | no | 2313 |
| b16_c_repay | decided | greedy/copy: 2v2 mid, 2v2 late; greedy/cross: 2v2 mid, 2v2 late; bank/copy: 2v2 late | -0.088 | no | 2813 |
| b16_c_repay | drain | greedy/copy: 2v2 late; bank/copy: 2v2 mid, 2v2 late | -0.059 | no | 705 |
| b16_c_repay | drain_counter | greedy/copy: 2v2 mid, 2v2 late; bank/copy: 2v2 mid, 2v2 late | -0.092 | no | 1034 |
| b16_rcast_repay | current | bank/cross: 2v2 mid, 2v2 late | -0.022 | no | 504 |
| b16_rcast_repay | decided | greedy/copy: 2v2 late; bank/copy: 2v2 mid, 2v2 late; bank/cross: 2v2 mid, 2v2 late | -0.044 | no | 556 |
| b16_rcast_repay | drain | none | +0.000 | no | 666 |
| b16_rcast_repay | drain_counter | greedy/copy: 2v2 mid, 2v2 late; bank/copy: 2v2 mid, 2v2 late | -0.118 | no | 388 |
| b16_b_repay2 | current | greedy/cross: 2v2 late; bank/cross: 2v2 mid, 2v2 late | -0.037 | no | 672 |
| b16_b_repay2 | decided | bank/cross: 2v2 mid | -0.029 | no | 540 |
| b16_b_repay2 | drain | none | +0.000 | no | 1050 |
| b16_b_repay2 | drain_counter | none | +0.000 | no | 678 |
| b16_rcast_repay2 | current | bank/cross: 2v2 mid, 2v2 late | -0.022 | no | 612 |
| b16_rcast_repay2 | decided | bank/copy: 2v2 late; bank/cross: 2v2 mid | -0.037 | no | 524 |
| b16_rcast_repay2 | drain | none | +0.000 | no | 954 |
| b16_rcast_repay2 | drain_counter | greedy/copy: 2v2 mid; bank/copy: 2v2 mid, 2v2 late | -0.088 | no | 404 |
| b16_b_once | current | bank/cross: 2v2 mid, 2v2 late | -0.022 | no | 352 |
| b16_b_once | decided | greedy/cross: 2v2 late; bank/copy: 2v2 mid, 2v2 late; bank/cross: 2v2 mid | -0.029 | no | 324 |
| b16_b_once | drain | greedy/copy: 2v2 mid; bank/copy: 2v2 mid | -0.051 | no | 300 |
| b16_b_once | drain_counter | greedy/copy: 2v2 mid; bank/copy: 2v2 mid, 2v2 late | -0.088 | no | 272 |
| b16_rcast_once | current | bank/cross: 2v2 mid | -0.007 | no | 340 |
| b16_rcast_once | decided | bank/copy: 2v2 mid, 2v2 late; bank/cross: 2v2 mid, 2v2 late | -0.029 | no | 482 |
| b16_rcast_once | drain | greedy/copy: 2v2 mid; bank/copy: 2v2 mid | -0.074 | no | 318 |
| b16_rcast_once | drain_counter | greedy/copy: 2v2 mid; bank/copy: 2v2 mid, 2v2 late | -0.103 | no | 278 |
| b16_b_once_repay | current | bank/cross: 2v2 mid, 2v2 late | -0.022 | no | 360 |
| b16_b_once_repay | decided | greedy/cross: 2v2 late; bank/cross: 2v2 mid | -0.022 | no | 322 |
| b16_b_once_repay | drain | none | +0.000 | no | 300 |
| b16_b_once_repay | drain_counter | bank/copy: 2v2 mid | -0.029 | no | 272 |

### D-20 Hammer Sync partner rider

| arm | package | gate failures (policy/layout: cells) | worst mean change | inert | effect count (all grids) |
|---|---|---|---|---|---|
| d20_stack | current | none | -0.007 | no | 420 |
| d20_stack | decided | none | -0.015 | no | 332 |
| d20_stack | drain | none | -0.015 | no | 264 |
| d20_stack | drain_counter | none | -0.007 | no | 208 |
| d20_reselect | current | none | -0.007 | no | 420 |
| d20_reselect | decided | none | -0.015 | no | 332 |
| d20_reselect | drain | none | -0.015 | no | 264 |
| d20_reselect | drain_counter | none | -0.007 | no | 208 |
| d20_cover | current | none | -0.007 | no | 288 |
| d20_cover | decided | none | -0.015 | no | 216 |
| d20_cover | drain | none | -0.015 | no | 164 |
| d20_cover | drain_counter | none | -0.007 | no | 124 |
| d20_stack_pen | current | none | +0.000 | no | 400 |
| d20_stack_pen | decided | none | -0.015 | no | 330 |
| d20_stack_pen | drain | none | +0.000 | yes | 258 |
| d20_stack_pen | drain_counter | none | +0.000 | yes | 204 |
| d20_reselect_pen | current | none | +0.000 | no | 400 |
| d20_reselect_pen | decided | none | -0.015 | no | 330 |
| d20_reselect_pen | drain | none | +0.000 | yes | 258 |
| d20_reselect_pen | drain_counter | none | +0.000 | yes | 204 |
| d20_cover_pen | current | none | +0.000 | no | 268 |
| d20_cover_pen | decided | none | -0.015 | no | 214 |
| d20_cover_pen | drain | none | +0.000 | yes | 158 |
| d20_cover_pen | drain_counter | none | +0.000 | yes | 120 |
| d20_ap4 | current | none | +0.000 | no | 344 |
| d20_ap4 | decided | none | +0.000 | no | 326 |
| d20_ap4 | drain | none | +0.000 | no | 194 |
| d20_ap4 | drain_counter | none | +0.000 | no | 164 |

### D-25 Heavy Overcharge

| arm | package | gate failures (policy/layout: cells) | worst mean change | inert | effect count (all grids) |
|---|---|---|---|---|---|
| oc_all_a | current | bank/copy: 1v1 late; bank/cross: 1v1 late | -0.037 | no | 2110 |
| oc_all_a | decided | bank/copy: 1v1 late; bank/cross: 1v1 late | -0.022 | no | 1794 |
| oc_all_a | drain | bank/copy: 1v1 late | -0.037 | no | 1300 |
| oc_all_a | drain_counter | bank/copy: 1v1 late | -0.022 | no | 1072 |
| oc_all_b | current | bank/copy: 1v1 late; bank/cross: 1v1 late | -0.037 | no | 2106 |
| oc_all_b | decided | bank/copy: 1v1 late; bank/cross: 1v1 late | -0.022 | no | 1788 |
| oc_all_b | drain | bank/copy: 1v1 late | -0.037 | no | 1298 |
| oc_all_b | drain_counter | bank/copy: 1v1 late | -0.022 | no | 1068 |
| oc_dur | current | none | +0.000 | yes | 2072 |
| oc_dur | decided | none | +0.000 | yes | 1722 |
| oc_dur | drain | none | +0.000 | yes | 1282 |
| oc_dur | drain_counter | none | +0.000 | yes | 1038 |
| oc_dur4 | current | none | +0.000 | yes | 620 |
| oc_dur4 | decided | none | +0.000 | yes | 588 |
| oc_dur4 | drain | none | +0.000 | yes | 338 |
| oc_dur4 | drain_counter | none | +0.000 | yes | 300 |
| oc_sj | current | none | +0.000 | yes | 2072 |
| oc_sj | decided | none | +0.000 | yes | 1722 |
| oc_sj | drain | none | +0.000 | yes | 1282 |
| oc_sj | drain_counter | none | +0.000 | yes | 1038 |
| oc_dur_pen | current | none | +0.000 | no | 1896 |
| oc_dur_pen | decided | none | -0.015 | no | 1642 |
| oc_dur_pen | drain | none | +0.000 | no | 1194 |
| oc_dur_pen | drain_counter | none | -0.007 | no | 964 |
| oc_sj_pen | current | none | +0.000 | no | 1896 |
| oc_sj_pen | decided | none | -0.015 | no | 1642 |
| oc_sj_pen | drain | none | +0.000 | no | 1194 |
| oc_sj_pen | drain_counter | none | -0.007 | no | 964 |
| oc_burn_dur | current | none | -0.015 | no | 2056 |
| oc_burn_dur | decided | none | +0.000 | yes | 1718 |
| oc_burn_dur | drain | none | -0.015 | no | 1276 |
| oc_burn_dur | drain_counter | none | +0.000 | yes | 1036 |

### D-32 Fragile Shell (lengthening side)

| arm | package | gate failures (policy/layout: cells) | worst mean change | inert | effect count (all grids) |
|---|---|---|---|---|---|
| shell_12c | current | none | +0.000 | no | 2938 |
| shell_12c | decided | none | +0.000 | no | 3386 |
| shell_12c | drain | none | +0.000 | no | 2722 |
| shell_12c | drain_counter | none | +0.000 | no | 3148 |
| shell_12m | current | none | +0.000 | no | 2938 |
| shell_12m | decided | none | +0.000 | no | 3386 |
| shell_12m | drain | none | +0.000 | no | 2722 |
| shell_12m | drain_counter | none | +0.000 | no | 3148 |
| shell_8c | current | none | +0.000 | no | 2702 |
| shell_8c | decided | none | +0.000 | no | 3108 |
| shell_8c | drain | none | +0.000 | no | 2514 |
| shell_8c | drain_counter | none | +0.000 | no | 2894 |
| shell_6c | current | none | +0.000 | no | 2630 |
| shell_6c | decided | none | +0.000 | no | 3042 |
| shell_6c | drain | none | +0.000 | no | 2446 |
| shell_6c | drain_counter | none | +0.000 | no | 2836 |
| shell_12mit | current | none | +0.000 | no | 0 |
| shell_12mit | decided | none | +0.000 | no | 0 |
| shell_12mit | drain | none | +0.000 | no | 0 |
| shell_12mit | drain_counter | none | +0.000 | no | 0 |
| shell_4c | current | none | +0.000 | no | 2492 |
| shell_4c | decided | none | +0.000 | no | 2922 |
| shell_4c | drain | none | +0.000 | no | 2312 |
| shell_4c | drain_counter | none | +0.000 | no | 2716 |

### D-16 borrows by package (all policy/layout grids of that package summed)

| arm | current | decided | drain lens | drain + counter | lender downgrades (all) | borrower fizzles after borrow (all) |
|---|---|---|---|---|---|---|
| b16_a | 3320 | 4322 | 992 | 1512 | 5680 | 858 |
| b16_a_repay | 3210 | 3826 | 1118 | 1508 | 5468 | 892 |
| b16_b | 636 | 568 | 1038 | 878 | 0 | 0 |
| b16_c | 2440 | 3148 | 692 | 1044 | 5622 | 0 |
| b16_r | 46 | 192 | 18 | 18 | 222 | 4 |
| b16_rcast | 632 | 754 | 954 | 820 | 234 | 0 |
| b16_b_repay | 676 | 704 | 1006 | 1388 | 0 | 0 |
| b16_c_repay | 2313 | 2813 | 705 | 1034 | 5378 | 0 |
| b16_rcast_repay | 504 | 556 | 666 | 388 | 220 | 0 |
| b16_b_repay2 | 672 | 540 | 1050 | 678 | 0 | 0 |
| b16_rcast_repay2 | 612 | 524 | 954 | 404 | 218 | 0 |
| b16_b_once | 352 | 324 | 300 | 272 | 0 | 0 |
| b16_rcast_once | 340 | 482 | 318 | 278 | 216 | 0 |
| b16_b_once_repay | 360 | 322 | 300 | 272 | 0 | 0 |

### AP-drain lens (drain package, copy layout, gated cells): drain holders' win rate and AP drained

| arm | holders' win rate greedy | change | holders' win rate bank | change | AP drained greedy | AP drained bank |
|---|---|---|---|---|---|---|
| off | 0.222 | +0.0 pp | 0.231 | +0.0 pp | 2400 | 2696 |
| b16_a | 0.219 | -0.3 pp | 0.225 | -0.6 pp | 2406 | 2626 |
| b16_a_repay | 0.219 | -0.3 pp | 0.225 | -0.6 pp | 2444 | 2716 |
| b16_b | 0.222 | +0.0 pp | 0.231 | +0.0 pp | 2330 | 2626 |
| b16_c | 0.219 | -0.3 pp | 0.225 | -0.6 pp | 2398 | 2618 |
| b16_r | 0.222 | +0.0 pp | 0.222 | -0.9 pp | 2400 | 2696 |
| b16_rcast | 0.222 | +0.0 pp | 0.222 | -0.9 pp | 2298 | 2614 |
| b16_b_repay | 0.216 | -0.6 pp | 0.225 | -0.6 pp | 2700 | 2972 |
| b16_c_repay | 0.219 | -0.3 pp | 0.225 | -0.6 pp | 2394 | 2586 |
| b16_rcast_repay | 0.222 | +0.0 pp | 0.222 | -0.9 pp | 2503 | 2803 |
| b16_b_repay2 | 0.209 | -1.2 pp | 0.219 | -1.3 pp | 3002 | 3182 |
| b16_rcast_repay2 | 0.212 | -0.9 pp | 0.212 | -1.9 pp | 2926 | 3108 |
| b16_b_once | 0.222 | +0.0 pp | 0.231 | +0.0 pp | 2418 | 2706 |
| b16_rcast_once | 0.222 | +0.0 pp | 0.222 | -0.9 pp | 2418 | 2698 |
| b16_b_once_repay | 0.222 | +0.0 pp | 0.231 | +0.0 pp | 2562 | 2844 |
| d20_stack | 0.222 | +0.0 pp | 0.225 | -0.6 pp | 2392 | 2688 |
| d20_reselect | 0.222 | +0.0 pp | 0.225 | -0.6 pp | 2392 | 2688 |
| d20_cover | 0.222 | +0.0 pp | 0.225 | -0.6 pp | 2392 | 2688 |
| d20_stack_pen | 0.222 | +0.0 pp | 0.225 | -0.6 pp | 2400 | 2696 |
| d20_reselect_pen | 0.222 | +0.0 pp | 0.225 | -0.6 pp | 2400 | 2696 |
| d20_cover_pen | 0.222 | +0.0 pp | 0.225 | -0.6 pp | 2400 | 2696 |
| d20_ap4 | 0.222 | +0.0 pp | 0.241 | +0.9 pp | 2456 | 2720 |
| oc_all_a | 0.222 | +0.0 pp | 0.231 | +0.0 pp | 2400 | 2698 |
| oc_all_b | 0.222 | +0.0 pp | 0.231 | +0.0 pp | 2400 | 2698 |
| oc_dur | 0.222 | +0.0 pp | 0.231 | +0.0 pp | 2400 | 2696 |
| oc_dur4 | 0.222 | +0.0 pp | 0.231 | +0.0 pp | 2400 | 2696 |
| oc_sj | 0.222 | +0.0 pp | 0.231 | +0.0 pp | 2400 | 2696 |
| oc_dur_pen | 0.222 | +0.0 pp | 0.234 | +0.3 pp | 2396 | 2658 |
| oc_sj_pen | 0.222 | +0.0 pp | 0.234 | +0.3 pp | 2396 | 2658 |
| oc_burn_dur | 0.222 | +0.0 pp | 0.231 | +0.0 pp | 2400 | 2696 |
| shell_12c | 0.222 | +0.0 pp | 0.234 | +0.3 pp | 2518 | 2824 |
| shell_12m | 0.222 | +0.0 pp | 0.234 | +0.3 pp | 2518 | 2824 |
| shell_8c | 0.222 | +0.0 pp | 0.231 | +0.0 pp | 2484 | 2778 |
| shell_6c | 0.222 | +0.0 pp | 0.228 | -0.3 pp | 2472 | 2760 |
| shell_12mit | 0.222 | +0.0 pp | 0.231 | +0.0 pp | 2496 | 2790 |
| shell_4c | 0.222 | +0.0 pp | 0.231 | +0.0 pp | 2432 | 2726 |

Drain holders in the drain lens: balloom, cinislug, deghoul, keyper, kitsauto.

### Win rate by type (current package, copy layout, gated cells pooled)

| arm | greedy: largest type shift | type | bank: largest type shift | type | bank: second | type |
|---|---|---|---|---|---|---|
| b16_a | -1.6 pp | Glitched | -4.7 pp | Forked | +1.6 pp | Block |
| b16_a_repay | +0.0 pp | Block | -6.2 pp | Forked | +1.6 pp | Burned |
| b16_b | +0.0 pp | Block | +0.0 pp | Block | +0.0 pp | Bot |
| b16_c | -1.6 pp | Glitched | -4.7 pp | Forked | +1.6 pp | Block |
| b16_r | +0.0 pp | Block | +0.0 pp | Block | +0.0 pp | Bot |
| b16_rcast | +0.0 pp | Block | +0.0 pp | Block | +0.0 pp | Bot |
| b16_b_repay | -3.1 pp | Encrypted | -3.1 pp | Encrypted | +0.0 pp | Block |
| b16_c_repay | +0.0 pp | Block | -6.2 pp | Forked | +1.6 pp | Block |
| b16_rcast_repay | +0.0 pp | Block | +0.0 pp | Block | +0.0 pp | Bot |
| b16_b_repay2 | -3.1 pp | Encrypted | -3.1 pp | Encrypted | +0.0 pp | Block |
| b16_rcast_repay2 | -3.1 pp | Encrypted | -3.1 pp | Encrypted | +0.0 pp | Block |
| b16_b_once | +0.0 pp | Block | +0.0 pp | Block | +0.0 pp | Bot |
| b16_rcast_once | +0.0 pp | Block | +0.0 pp | Block | +0.0 pp | Bot |
| b16_b_once_repay | +0.0 pp | Block | +0.0 pp | Block | +0.0 pp | Bot |
| d20_stack | +0.0 pp | Block | +0.0 pp | Block | +0.0 pp | Bot |
| d20_reselect | +0.0 pp | Block | +0.0 pp | Block | +0.0 pp | Bot |
| d20_cover | +0.0 pp | Block | +0.0 pp | Block | +0.0 pp | Bot |
| d20_stack_pen | +0.0 pp | Block | +0.0 pp | Block | +0.0 pp | Bot |
| d20_reselect_pen | +0.0 pp | Block | +0.0 pp | Block | +0.0 pp | Bot |
| d20_cover_pen | +0.0 pp | Block | +0.0 pp | Block | +0.0 pp | Bot |
| d20_ap4 | -4.7 pp | Node | -6.2 pp | Node | +3.1 pp | Burned |
| oc_all_a | -1.6 pp | Frozen | +0.0 pp | Block | +0.0 pp | Bot |
| oc_all_b | -1.6 pp | Frozen | +0.0 pp | Block | +0.0 pp | Bot |
| oc_dur | +0.0 pp | Block | +0.0 pp | Block | +0.0 pp | Bot |
| oc_dur4 | +0.0 pp | Block | +0.0 pp | Block | +0.0 pp | Bot |
| oc_sj | +0.0 pp | Block | +0.0 pp | Block | +0.0 pp | Bot |
| oc_dur_pen | +0.0 pp | Block | -7.8 pp | Forked | -4.7 pp | Burned |
| oc_sj_pen | +0.0 pp | Block | -7.8 pp | Forked | -4.7 pp | Burned |
| oc_burn_dur | +0.0 pp | Block | +0.0 pp | Block | +0.0 pp | Bot |
| shell_12c | +3.1 pp | Forked | +7.8 pp | Forked | +3.1 pp | Encrypted |
| shell_12m | +3.1 pp | Forked | +7.8 pp | Forked | +3.1 pp | Encrypted |
| shell_8c | -1.6 pp | Compressed | +6.2 pp | Forked | -1.6 pp | Burned |
| shell_6c | -1.6 pp | Compressed | +4.7 pp | Forked | -1.6 pp | Burned |
| shell_12mit | -1.6 pp | Compressed | +6.2 pp | Forked | -1.6 pp | Burned |
| shell_4c | -1.6 pp | Compressed | +3.1 pp | Forked | -1.6 pp | Compressed |

Control win rate by type (current, greedy copy, gated cells): Block 0.750, Bot 0.781, Burned 0.312, Compressed 0.219, Encrypted 0.359, Forked 0.125, Frozen 0.844, Gas 0.125, Glitched 0.578, Mined 0.586, Node 0.625, Shard 0.742, Staked 0.500.

Control win rate by type (current, bank copy, gated cells): Block 0.609, Bot 0.797, Burned 0.391, Compressed 0.219, Encrypted 0.359, Forked 0.266, Frozen 0.859, Gas 0.102, Glitched 0.531, Mined 0.570, Node 0.672, Shard 0.734, Staked 0.492.

Species per type: Block blockwyrm, Bot kitsauto, Burned cinislug, Compressed humpacked, Encrypted keyper, Forked forkrook, Frozen gilarime, Gas balloom/deghoul, Glitched kreechank, Mined kodiax/minefolk, Node validape, Shard crackett/marrowhead, Staked hopoch/rattlestake.

### D-32 acceptance (late 2v2 median >= 3, no M4 stall)

| arm | package | late 2v2 median | late 2v2 k2 | any stall cell | stall cells |
|---|---|---|---|---|---|
| off | current | 2.0 | 162 | no | - |
| off | decided | 2.0 | 162 | no | - |
| shell_12c | current | 2.0 | 150 | yes | 1v1 late |
| shell_12c | decided | 2.0 | 150 | yes | 1v1 late |
| shell_12m | current | 2.0 | 150 | yes | 1v1 late |
| shell_12m | decided | 2.0 | 150 | yes | 1v1 late |
| shell_8c | current | 2.0 | 152 | no | - |
| shell_8c | decided | 2.0 | 152 | no | - |
| shell_6c | current | 2.0 | 154 | no | - |
| shell_6c | decided | 2.0 | 154 | no | - |
| shell_12mit | current | 2.0 | 150 | no | - |
| shell_12mit | decided | 2.0 | 150 | no | - |
| shell_4c | current | 2.0 | 162 | no | - |
| shell_4c | decided | 2.0 | 162 | no | - |

### Arms that pass every gate in every package and are not inert

- D-16: b16_r (inert: none)
- D-20: d20_stack, d20_reselect, d20_cover, d20_stack_pen, d20_reselect_pen, d20_cover_pen, d20_ap4
- D-25: oc_dur_pen, oc_sj_pen, oc_burn_dur (inert: oc_dur, oc_dur4, oc_sj)
- D-32 acceptance met: none


## Questions only Cronus can answer

1. The Rapid Strike rework (Uncommon, ranged, hits all enemies, power 10, 1 AP, priority) was committed on 2026-11-08. Should master V3 and the D-10 1 AP pricing reference (VPA 24.69) be updated to the new card?
2. D-16: is (r) the partner borrow you want (only to restore drained AP, rarely fired by the CPU)? Or should D-16 be dropped, since every broader borrow shortens 2v2 even with a repay or once-per-battle cost?
3. D-20: ship `d20_stack` with no extra cost, alongside the live x1.2 buffed-partner damage? It changed no type's win rate on this clock.
4. D-25 and D-26: close WP5 for good? The alternative is to keep a heavy-move overcharge whose only clock-visible effect is shortening.
5. D-32: drop Fragile Shell? Or replace the late 2v2 median 3 acceptance test, which no arm can meet?
6. D-08: should the two open WP8 gaps stay queued as is? They are 0-cost moves still paying the Taxed surcharge in `GetEffectiveApCost`, and Crystal Focus "At 0 AP" with no gate. Should the DUR descriptions also say "base HP" instead of "Core HP"?

## Files

All new and uncommitted, in `Docs/Combat/Design/`:
- `HELD_DECISIONS_SIM_V1_ANALYSIS.md` (this doc)
- `held_decisions_sim_v1_sim.py` and `held_decisions_sim_v1_sim.out`
- `held_decisions_sim_v1_check.py` and `held_decisions_sim_v1_check.out`
- `held_decisions_sim_v1_results.json`
- `held_decisions_sim_v1_tables.md`

To rerun:
1. Run `CB_SNAP=<snapshot> OUT_DIR=<dir> python3 held_decisions_sim_v1_sim.py` (about 4 minutes).
2. Run `CB_SNAP=<snapshot> PREV_SNAP=<r57 snapshot> python3 held_decisions_sim_v1_check.py`.
