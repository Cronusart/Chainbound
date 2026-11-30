# Rarity vs Power Audit V1 (2026-10-27)

**Every change in this doc is a PROPOSAL.** None is approved or implemented. No gameplay code or data was edited. `COMBAT_ISSUES_MASTER.md` was not modified; its re-audit status table is in section 3 of this doc.

- **Snapshot:** local tree, branch `sync/local-20261020`, 2026-10-27 ~10:00 CT. It is diffed against the 2026-10-24 ~10:00 CT snapshot and the git log since then.
- **Checker:** `Docs/Combat/Design/rarity_power_audit_check.py`. It is read-only and writes nothing, not even `__pycache__`.
  - Run it with `python Docs/Combat/Design/rarity_power_audit_check.py`. Add `--tables` to print every table in this doc.
  - Result on the snapshot: **132 PASS / 0 FAIL**.
  - Checks named `F-*` pin a finding. When a fix lands, that check fails, which tells you this doc is out of date.
- **Pricing model:** the model from `rarity_fit_check.py` (reference 2-AP hit = 47.64 damage; 1 AP = 23.82), plus three additions. All three are **PROPOSED modelling assumptions**:
  1. **Uptime credit for conditional damage, and for riders behind `ResolveConditions`.** The prior model priced these at 0 or 100%. Uptimes used:
     - HP below 30 / 40 / 50%: 25 / 30 / 40%
     - 1+ / 2+ debuffs: 50 / 25%
     - 0 AP: 20%
     - faster than the target: 50%
     - Def stage above Atk stage: 30%
     - target has no buffs: 60%
     - buffed partner: 0.5 on average
  2. **Tempo factor:** 3–4 AP ×0.90, 5+ AP ×0.80, PRIOR ×1.05. A 4-AP hit on turn 2 should not price as if it beats two 2-AP hits from a faster foe.
  3. **All-In:** the AllAllies DrainAP is a **cost**, not a rider. Its value per AP is charged at 4 AP plus the ally's 2 AP.
  - **Sensitivity:** the headline (Legendary and Mythic medians below Epic; the biggest step is Uncommon→Rare) holds with uptimes at 0× and 2× (check D08).
- **Metric:** eff/AP = (damage + rider + conditional value) / AP × tempo factor, at Atk = Def = 60 against a 124 HP median target.

## 1. All-In: confirmed Mythic

**Verdict: confirmed.** All-In is Mythic and works to the decided spec in data, asset, engine and tests (checks B01–B12).

| Where | State | Check |
|---|---|---|
| `Moves.csv` `all_in` | Mythic · Meme · DamagingMelee · power 98 · AP 4 (minimum) · recharge 2 · `SpendRemainingAp` · `DrainAP:10:100%:AllAllies:all_in` · `ResolveBeforeFirstHit` | B01, B02 |
| `Move_all_in.asset` | rarity 5, DrainAP (effectType 4), targetOverride AllAllies (3) | B03 |
| Engine | The resolver spends the whole bank at cast. The executor's new AllAllies branch drains the caster's own active team (`sourceTeam`) and never the foes. It runs before the first hit, so it fires even on a miss. | A06, B04 |
| Tests | 5 `AllIn_*` tests: whole-bank spend and next-turn lock; slower ally's 1+ AP move fails and foe AP is untouched; faster/PRIOR allies resolve; slower ally's 0-AP move still resolves; wipe on a miss. | B05 |
| Pools | In no species pool. Candy-eligible, so it is 1 of 9 Mythics in the Known pool (decided 2026-10-26). | B07, B09 |
| Server | `move_ap.ts` 4; `stamp_rules.generated.ts` power 98 / AP 4 | B11, B12 |

**Balloom.** Balloom's signature `fuel_surge` is Mythic. The plan says the signature must be strictly the highest rarity, so a Mythic All-In in Balloom's learn pool would tie it. That breaks the rule at **any** learn chance, however low (F-B10). The only plan-legal ways back are:
- a non-pool grant path, or
- `OffTypeMoves`, if Cronus rules that it sits outside the five-move rule.

**Drift left over from the All-In move (all found and pinned; none of them were edited):**

| # | Item | Check |
|---|---|---|
| D1 | `backend/.../gameplay-manifest.json` still has `all_in` rarity **3 (Epic)**. It was regenerated on 2026-10-25 (`0abf8504`), before the Mythic change in `ce5c1974`. | F-B13 |
| D2 | `ApCostLadderTests.ImportedCatalog_MatchesTheCostLadderAndRaritySpread` was half updated. The CSV counts say Epic 30 / Mythic 11, but the **asset** counts still expect **Epic 31 / Mythic 10**, while the assets are 30 / 11. Expect this EditMode test to fail (not run here). | F-B20 |
| D3 | The All-In 2v2 tests build `all_in` in code. Spec test 6 (the imported asset carries the effect) is covered only by a text grep, not by a run. | F-B06 |
| D4 | The master text is stale. The verdict table row (L335) and the "Rarity conflicts" line (L576) both say Epic. | F-B17, F05 |
| D5 | Historical: `Balloom.asset` once said "Flagship All-In"; RV2-D7 replaced the signature with `gas_cloud` and removed the stale note. | F-B18 |
| D6 | Spec docs are stale. `COMBAT_Resolution.txt` L69 says "minimum 3 to use" (it is 4). `COMBAT_BalanceReview.txt` still describes 130 power with recoil and refund. `ROLL_REQUEST_VRF_DESIGN_v1.md` L119 still says "join only when that's decided". | F-B19 |

## 2. What changed since 2026-10-24

There are 17 commits since the last snapshot. The key ones (A07):
- `0abf8504`: All-In ally drain.
- `d22955df`: stamps respect the host move.
- `2c667464`: All-In availability note.
- `ce5c1974`: on-chain VRF roll tiers; All-In to Mythic.
- `4ecb051a`: Ultra curve decided.
- `0c0762c6`: Devnet Ultra odds set; 10/10 rolls verified.

The combat data is frozen apart from All-In (A01–A05):
- `Moves.csv` is byte-identical to Oct 24 apart from the `all_in` row.
- `SpeciesMovePools.csv`, `Statuses.csv`, `CombatResolverConfig_Default.asset`, `CombatResolver.cs`, `StatusProcessor.cs` and `CombatApService.cs` are unchanged.
- The only Engine change is the DrainAP AllAllies branch.
- `Modifiers.csv` and 13 `Modifier_*.asset` files changed for host-category limits (stamps, `d22955df`). That is outside this lens.
- Everything else in the diff is Solana, VRF, wallet or docs.

**The rarity curve change (decided 2026-10-26: Ultra).**
- Known rolls are rarity-weighted at Common 640,000 / Uncommon 250,000 / Rare 90,000 / Epic 17,000 / Legendary 2,800 / Mythic 200 ppm.
- The chain draws `u64_le(rand[0..8]) % 1,000,000` against the cumulative table [640000, 890000, 980000, 997000, 999800, 1000000] (checks C01–C04; draw 780545 → Uncommon, matching Devnet).
- The Unity and server configs have **not** been switched to Ultra yet:
  - `VendingConfig_Default.asset` and `vending_config.ts` are still on 45 / 30 / 17.5 / 5 / 2 / 0.5 %.
  - `known_pool.generated.ts` still exports the 10 baselines.
  - There is no per-tier export (F-B14–F-B16).

## 3. COMBAT_ISSUES_MASTER re-audit

The master has 128 issue rows:

| Status | Rows |
|---|---:|
| awaiting decision | 18 |
| partial | 2 |
| implemented, unverified | 58 |
| fixed in PR | 42 |
| deprecated | 4 |
| superseded | 4 |

The only master change since Oct 24 is the three All-In notes after L344 (F02).

**Re-audit result:**

| Result | Count | Rows |
|---|---:|---|
| Resolved this round | 0 | none |
| Still open, unchanged | 17 | E-28, MV-script_loop, MV-viral_surge, MV-wildcard_swap, MV-extraction_hit, E-13, NP-glitchedmind, E-11, NP-unsealed, E-23, DEC-S1, DEC-S2, DEC-S3, DEC-S4, DEC-S5, DEC-PACK, DEC-CD |
| Still open, changed or now quantified | 3 | DEC-AI, BAL-EPIC, BAL-EMPTY (see below) |
| Closed rows whose content changed | 3 | MV-all_in, POOL-COMMON, BAL-COST (see below) |
| Carried over (data and engine hash-identical, not re-run in Unity) | the other 102 | the remaining "implemented, unverified", "fixed in PR", deprecated and superseded rows |
| New items | 12 | N-01 … N-12 below |

Evidence checks against the current data (F04) all pass:
- `script_loop`, `viral_surge` and `wildcard_swap` still have no payload.
- `extraction_hit` has no id in Runtime.
- `StatusId.BurnedTokens` has no Runtime use (E-13).
- `StatusProcessor.cs` is hash-identical, so E-28 still stands.
- No move applies HODLed, GlitchedMind or Unsealed (E-11 and the two NP rows).
- `bulwark_blow` is still 3 AP / 50 power (BAL-EPIC).
- `hype_train` is still riderless (BAL-EMPTY).

**Changed rows:**

| Row | Was | Now |
|---|---|---|
| MV-all_in | fixed in PR: power 98, SpendRemainingAp, lock | Implemented to the 2026-10-22 decided spec (ally drain) and moved to **Mythic**. The row text predates both. Refresh the row. |
| BAL-EPIC | "only Epic damage move… several AP-3 Commons" | 8 Epic damaging moves now, since All-In left Epic (F06). `bulwark_blow` eff/AP is 13.0 against an Epic median of 27.4, the lowest typed Epic. See `bulwark_blow` in section 7. |
| BAL-EMPTY | partial: Hype Train riderless | Still riderless, and its 52 power equals a Rare (eff 23.8 vs Legendary band 28.25+). See `hype_train` in section 7. |
| DEC-AI | optional All-In AI penalty | Still not done. It now matters more, because All-In reaches players through Candy, and the AI can wipe its own ally's AP. |
| POOL-COMMON | "Balloom … no longer rolls All-In" | Still true. With All-In Mythic it cannot come back to the wild pool (section 1). |
| BAL-COST | 4-AP heavies decided case by case | Not changed. This doc proposes reversing 4 AP on four Legendaries (`hammer_sync`, `cryo_ray`, `fork_split`, `shard_scatter`; section 7). **Cronus call.** |

**New items (proposed for the master; not added there):**

| ID (proposed) | Item | Severity |
|---|---|---|
| N-01 | `gameplay-manifest.json` has `all_in` rarity Epic (D1) | data drift |
| N-02 | `ImportedCatalog_MatchesTheCostLadderAndRaritySpread` asset counts are stale; expected test failure (D2) | test |
| N-03 | Ultra ppm is not wired into `VendingConfig_Default.asset` / `vending_config.ts`; there is no per-tier Known export | economy |
| N-04 | The Stamp server still cuts at 45 / 30 / 17 / 5 / 2 / 1 %. Ultra for Stamp was confirmed, but is pending the move to `roll_request`. | economy |
| N-05 | **Dead cards are candy-eligible:** `viral_surge` (Mythic, no payload, 1 of 9 Mythics, so 11% of Mythic hits), `script_loop`, `wildcard_swap`, `extraction_hit`, and `status_resistance` (retired) (F-C09) | **high** before Ultra goes live |
| N-06 | The learn-weight floor flattens top signatures. A Legendary signature weighs 8×0.14 = 1.12 and a Mythic signature 8×0.06 = 0.48, floored to 1. Per draw, a Mythic signature is 1.2% (Balloom, Kreechank) vs 1.3–1.9% for a Legendary (F-C08). | balance |
| N-07 | All-In tests use a synthetic move (D3) | test |
| N-08 | Master stale text: L335, L576, and the 2026-10-22 stale-items table (all 8 checked values are still unrefreshed, F05) | docs |
| N-09 | Historical `Balloom.asset` note removed by RV2-D7 (`gas_cloud` signature). | docs |
| N-10 | Spec docs: COMBAT_Resolution min 3, BalanceReview 130/recoil, ROLL_REQUEST L119 (D6) | docs |
| N-11 | **The rarity power curve is not monotone.** The Legendary and Mythic medians are below Epic (section 5). | **high** (this round's lens) |
| N-12 | Same-pool inversions: Gilarime (`frost_shot` Rare beats `cryo_ray` Legendary signature), Kodiax and Minefolk (`pickaxe_flurry` Common beats Uncommon/Legendary), Forkrook (`rapid_strike` Rare beats `fork_split` Legendary signature), Hopoch (`yield_spike` signature barely above `stake_strike` Rare), Balloom and Deghoul (`gas_bump` Common beats `volatile_shot` Uncommon) | balance |

## 4. How hard each tier is to get (Ultra Known rolls)

The table uses the candy-eligible pool counts: not BOSS_ONLY, not NO_CANDY, not a signature (C05). One roll costs 5 RAM, and there is a cap of 10 rolls a day.

| Tier | ppm | eligible | 1 in (tier) | 1 in (one move) | days at 10/day | RAM (5/roll) | x vs one Common |
|---|---|---|---|---|---|---|---|
| Common | 640,000 | 62 | 1.6 | 97 | 9.7 | 484 | 1 |
| Uncommon | 250,000 | 42 | 4.0 | 168 | 16.8 | 840 | 2 |
| Rare | 90,000 | 42 | 11.1 | 467 | 46.7 | 2,333 | 5 |
| Epic | 17,000 | 26 | 58.8 | 1,529 | 152.9 | 7,647 | 16 |
| Legendary | 2,800 | 10 | 357.1 | 3,571 | 357.1 | 17,857 | 37 |
| Mythic | 200 | 9 | 5,000.0 | 45,000 | 4,500.0 | 225,000 | 465 |

- A specific Mythic is 1 in 45,000 rolls, about 12 years at the daily cap.
- A specific Legendary is 1 in 3,571 rolls.
- Measured per move against a specific Common, the step costs are about ×2 (Uncommon), ×5 (Rare), ×16 (Epic), ×37 (Legendary) and ×465 (Mythic). Measured per tier, they are ×2.6, ×7, ×38, ×229 and ×3,200.
- In wild learn pools, a signature's per-draw share is:
  - Mythic: 1.2%
  - Legendary: 1.3–1.9%
  - Epic: 2.6–3.2%
  - Rare: 4.3% (Kodiax)
- Acquisition difficulty rises steeply and monotonically. Power, measured next, does not.

## 5. Power curve per tier

Typed damaging moves, tempo-adjusted eff/AP (D-checks). All-In is priced on team AP (4 + 2):

| Tier | typed hits | median eff/AP | min | max | typeless median | proposed band | median after proposals |
|---|---|---|---|---|---|---|---|
| Common | 12 | 17.1 | 11.9 | 25.5 | 13.8 | 13.00-18.25 | 17.1 |
| Uncommon | 8 | 17.2 | 9.4 | 22.7 | 17.3 | 18.25-22.00 | 19.5 |
| Rare | 12 | 23.8 | 16.5 | 26.6 | 11.2 | 22.00-25.50 | 24.4 |
| Epic | 8 | 27.4 | 13.0 | 34.0 | n/a | 25.50-28.25 | 27.1 |
| Legendary | 9 | 23.1 | 17.7 | 28.7 | n/a | 28.25-30.75 | 28.4 |
| Mythic | 4 | 23.5 | 13.4 | 31.0 | n/a | 30.75-35.00 | 31.0 |

**Reading the curve.**
- **Common ≈ Uncommon.** The medians are 17.1 and 17.2 (F-D04). Uncommon costs 2.6× more to roll and buys nothing on average. The Uncommon 4-AP heavies (`deep_dig`, `recoil_strike`, `volatile_shot`, `automation_burst`) pay the tempo tax and land under the Common median.
- **The only real step is Uncommon → Rare (+38%)** (F-D05). Rare 2-AP hits at power 52 are the strongest value-for-cost in the game, at about 5× the roll cost of a specific Common.
- **Epic is the true peak (27.4).** Phantom Hack (34.0) and Interest Strike (27.9) carry it.
- **Legendary (23.1) is below both Epic and Rare.** **Mythic (23.5) is below Epic** (F-D06, F-D07). The 4-AP Legendary signatures (`hammer_sync` 18.1, `cryo_ray` 17.7), the riderless Legendaries (`hype_train`, `combustive_shift`) and `glitch_barrage` (Mythic, 17.2) pull them down.
- **Typeless Rares fall below even the typeless-Rare floor.** `overdraw_snipe` and `refined_slam` are about 11.2, against a typed-Common median of 17.1 (D09). The rule says a rare typeless move should be roughly a typed Common.
- **All-In** is the lowest Mythic by eff/AP (13.4) but the biggest single-action burst in the game: 89.3 damage, 72% of a 124 HP target (D03). It is a burst card, so it is judged on burst, not eff/AP.

**Flags: every typed damaging move** (OVER / UNDER = more than 3% outside its tier band; edge = inside 3%). The "rivals" column lists the higher tiers whose band the move reaches.

| Move | Tier | Type | AP | Power | dmg | rider | cond | eff/AP | flag | rivals | pools | sig | candy |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pickaxe_flurry | Common | Mined | 3 | 14 | 39.6 | 45.3 | 0.0 | 25.5 | OVER | Uncommon,Rare | kodiax,minefolk |  | Y |
| frost_shards | Common | Frozen | 2 | 12 | 34.2 | 6.8 | 0.0 | 20.5 | OVER | Uncommon | gilarime |  | Y |
| zipped_strikes | Common | Compressed | 2 | 18 | 33.6 | 5.7 | 0.0 | 19.6 | OVER | Uncommon | humpacked |  | Y |
| refined_volley | Common | None | 2 | 22 | 38.8 | 0.0 | 0.0 | 19.4 | OVER | typeless-Uncommon,typeless-Rare,typeless-Epic |  |  | Y |
| stone_barrage | Common | Block | 2 | 14 | 33.0 | 5.7 | 0.0 | 19.3 | OVER | Uncommon | blockwyrm |  | Y |
| compression_burst | Common | Compressed | 3 | 20 | 37.3 | 22.6 | 0.0 | 18.0 | in |  |  |  | Y |
| chain_fork | Common | Forked | 2 | 12 | 34.2 | 0.0 | 0.0 | 17.1 | in |  | forkrook |  | Y |
| blade_flurry | Common | Bot | 2 | 12 | 34.2 | 0.0 | 0.0 | 17.1 | in |  | kitsauto |  | Y |
| cinder_burst | Common | Burned | 3 | 15 | 42.2 | 13.6 | 0.0 | 16.7 | in |  | cinislug |  | Y |
| gas_bump | Common | Gas | 2 | 36 | 33.1 | 0.0 | 0.0 | 16.6 | in |  | balloom,deghoul |  | Y |
| precision_strike | Common | Compressed | 2 | 34 | 32.9 | 0.0 | 0.0 | 16.5 | in |  | marrowhead |  | Y |
| guardbreaker_combo | Common | None | 2 | 10 | 31.6 | 0.0 | 0.0 | 15.8 | edge+ | typeless-Uncommon,typeless-Rare |  |  | Y |
| baseline_jab | Common | None | 1 | 16 | 15.0 | 0.0 | 0.0 | 15.7 | edge+ | typeless-Uncommon,typeless-Rare | crackett,rattlestake |  | Y |
| baseline_volley | Common | None | 2 | 16 | 30.0 | 0.0 | 0.0 | 15.0 | in | typeless-Uncommon,typeless-Rare | forkrook |  | Y |
| baseline_thrust | Common | None | 2 | 26 | 24.1 | 5.7 | 0.0 | 14.9 | in | typeless-Uncommon,typeless-Rare | rattlestake |  | Y |
| refined_blast | Common | None | 3 | 28 | 49.1 | 0.0 | 0.0 | 14.7 | in | typeless-Uncommon,typeless-Rare |  |  | Y |
| lucky_scatter | Common | Meme | 3 | 17 | 39.7 | 6.8 | 0.0 | 13.9 | in |  |  |  | Y |
| baseline_striker | Common | None | 2 | 30 | 27.7 | 0.0 | 0.0 | 13.8 | in | typeless-Uncommon,typeless-Rare | deghoul,hopoch,kreechank,validape |  | Y |
| baseline_multi_strike | Common | None | 2 | 8 | 27.0 | 0.0 | 0.0 | 13.5 | in | typeless-Uncommon,typeless-Rare |  |  | Y |
| baseline_snipe | Common | None | 2 | 30 | 26.2 | 0.0 | 0.0 | 13.1 | in | typeless-Rare | marrowhead |  | Y |
| baseline_slam | Common | None | 2 | 30 | 24.8 | 0.0 | 0.0 | 12.4 | in |  | balloom,kodiax |  | Y |
| baseline_blast | Common | None | 3 | 22 | 41.0 | 0.0 | 0.0 | 12.3 | in |  |  |  | Y |
| baseline_shot | Common | None | 2 | 26 | 24.1 | 0.0 | 0.0 | 12.1 | in |  | cinislug,cofi_lootwak,forkrook,minefolk,rattlestake |  | Y |
| quick_lunge | Common | None | 2 | 26 | 22.9 | 0.0 | 0.0 | 12.0 | in |  |  |  | Y |
| cipher_burst | Common | Encrypted | 3 | 17 | 39.7 | 0.0 | 0.0 | 11.9 | UNDER |  | keyper |  | Y |
| baseline_barrage | Uncommon | None | 2 | 10 | 47.7 | 0.0 | 0.0 | 23.8 | OVER | typeless-Rare,typeless-Epic,typeless-Legendary |  |  | Y |
| civet_beam | Uncommon | Staked | 2 | 12 | 22.8 | 22.6 | 0.0 | 22.7 | OVER | Rare | cofi_lootwak |  | N |
| cipher_shot | Uncommon | Encrypted | 2 | 40 | 36.8 | 0.0 | 0.0 | 18.4 | in |  | keyper |  | Y |
| ember_shower | Uncommon | Burned | 4 | 38 | 70.0 | 11.3 | 0.0 | 18.3 | in |  |  |  | Y |
| refined_striker | Uncommon | None | 2 | 42 | 36.6 | 0.0 | 0.0 | 18.3 | OVER | typeless-Rare,typeless-Epic |  |  | Y |
| refined_thrust | Uncommon | None | 2 | 34 | 29.6 | 5.4 | 0.0 | 17.5 | in | typeless-Rare |  |  | Y |
| automation_burst | Uncommon | Bot | 4 | 38 | 70.0 | 6.8 | 0.0 | 17.3 | UNDER |  |  |  | Y |
| ap_drain | Uncommon | None | 2 | 16 | 15.0 | 19.2 | 0.0 | 17.1 | in | typeless-Rare |  |  | Y |
| multi_thread_shot | Uncommon | Bot | 2 | 12 | 28.5 | 5.7 | 0.0 | 17.1 | UNDER |  | kitsauto |  | Y |
| refined_shot | Uncommon | None | 2 | 38 | 33.2 | 0.0 | 0.0 | 16.6 | in | typeless-Rare | minefolk |  | Y |
| recoil_strike | Uncommon | Forked | 4 | 72 | 65.7 | 7.1 | 0.0 | 16.4 | UNDER |  | balloom |  | Y |
| refined_barrage | Uncommon | None | 3 | 12 | 54.0 | 0.0 | 0.0 | 16.2 | in | typeless-Rare |  |  | Y |
| deep_dig | Uncommon | Mined | 4 | 72 | 65.7 | 0.0 | 0.0 | 14.8 | UNDER |  | kodiax |  | Y |
| volatile_shot | Uncommon | Gas | 4 | 72 | 65.7 | -23.8 | 0.0 | 9.4 | UNDER |  | balloom,deghoul |  | Y |
| scorch_shot | Rare | Burned | 2 | 52 | 47.6 | 5.7 | 0.0 | 26.6 | OVER | Epic |  |  | Y |
| rapid_strike | Rare | Forked | 1 | 26 | 24.1 | 0.0 | 0.0 | 25.3 | in |  | forkrook |  | Y |
| solid_strike | Rare | Block | 2 | 52 | 47.6 | 2.8 | 0.0 | 25.2 | in |  | kodiax |  | Y |
| frost_shot | Rare | Frozen | 2 | 52 | 47.6 | 2.8 | 0.0 | 25.2 | in |  | gilarime |  | Y |
| lean_hit | Rare | Compressed | 1 | 26 | 24.1 | 0.0 | 0.0 | 24.1 | in |  | humpacked |  | Y |
| ore_strike | Rare | Mined | 2 | 52 | 47.6 | 0.0 | 0.0 | 23.8 | in |  | kodiax | Y | N |
| stake_strike | Rare | Staked | 2 | 52 | 47.6 | 0.0 | 0.0 | 23.8 | in |  | hopoch |  | Y |
| partition_shot | Rare | Shard | 2 | 52 | 47.6 | 0.0 | 0.0 | 23.8 | in |  | marrowhead |  | Y |
| seam_cut | Rare | Shard | 2 | 46 | 42.2 | 0.0 | 5.3 | 23.7 | in |  | crackett |  | Y |
| chaotic_resonance | Rare | Glitched | 3 | 54 | 49.4 | 0.0 | 7.4 | 17.0 | UNDER |  |  |  | Y |
| ap_siphon | Rare | Gas | 3 | 54 | 49.4 | 6.8 | 0.0 | 16.9 | UNDER |  |  |  | Y |
| coordinated_shot | Rare | Node | 3 | 56 | 51.3 | 0.0 | 3.8 | 16.5 | UNDER |  |  |  | Y |
| overdraw_snipe | Rare | None | 3 | 46 | 37.7 | 0.0 | 0.0 | 11.3 | UNDER |  |  |  | Y |
| refined_slam | Rare | None | 3 | 48 | 37.1 | 0.0 | 0.0 | 11.1 | UNDER |  |  |  | Y |
| phantom_hack | Epic | Encrypted | 2 | 52 | 47.6 | 20.4 | 0.0 | 34.0 | OVER | Legendary,Mythic |  |  | Y |
| interest_strike | Epic | Staked | 2 | 18 | 39.8 | 16.1 | 0.0 | 27.9 | in |  |  |  | Y |
| momentum_drill | Epic | Mined | 2 | 54 | 49.4 | 0.0 | 6.2 | 27.8 | in |  |  |  | Y |
| flame_charge | Epic | Burned | 2 | 52 | 47.6 | 4.5 | 2.9 | 27.5 | in |  |  |  | Y |
| rallying_slam | Epic | Block | 2 | 52 | 47.6 | 6.8 | 0.0 | 27.2 | in |  |  |  | Y |
| bug_payoff | Epic | Glitched | 2 | 52 | 47.6 | 0.0 | 6.0 | 26.8 | in |  |  |  | Y |
| crystal_bash | Epic | Shard | 2 | 44 | 40.5 | 0.0 | 10.1 | 25.3 | edge- |  |  |  | Y |
| bulwark_blow | Epic | Block | 3 | 50 | 43.5 | 0.0 | 0.0 | 13.0 | UNDER |  | blockwyrm |  | Y |
| deep_reap | Legendary | Mined | 2 | 58 | 53.1 | 4.2 | 0.0 | 28.7 | in |  | hopoch,minefolk | Y | N |
| yield_spike | Legendary | Staked | 2 | 56 | 51.3 | 0.0 | 0.0 | 25.6 | UNDER |  | hopoch | Y | N |
| hype_train | Legendary | Meme | 2 | 52 | 47.6 | 0.0 | 0.0 | 23.8 | UNDER |  |  |  | Y |
| fork_split | Legendary | Forked | 4 | 56 | 102.6 | 0.0 | 0.0 | 23.1 | UNDER |  | forkrook | Y | N |
| shard_scatter | Legendary | Shard | 4 | 22 | 102.5 | 0.0 | 0.0 | 23.1 | UNDER |  |  |  | Y |
| combustive_shift | Legendary | Gas | 2 | 22 | 41.0 | 0.0 | 0.0 | 20.5 | UNDER |  |  |  | Y |
| finish_burn | Legendary | Burned | 3 | 60 | 54.9 | 0.0 | 8.2 | 18.9 | UNDER |  |  |  | Y |
| hammer_sync | Legendary | Node | 4 | 80 | 73.1 | 0.0 | 7.3 | 18.1 | UNDER |  | validape | Y | N |
| cryo_ray | Legendary | Frozen | 4 | 80 | 73.1 | 5.7 | 0.0 | 17.7 | UNDER |  | gilarime | Y | N |
| jackpot_shot | Mythic | Meme | 2 | 58 | 62.0 | 0.0 | 0.0 | 31.0 | in |  |  |  | Y |
| chaos_strike | Mythic | Glitched | 2 | 58 | 59.7 | 0.0 | 0.0 | 29.9 | edge- |  | kreechank | Y | N |
| glitch_barrage | Mythic | Glitched | 3 | 18 | 50.4 | 6.8 | 0.0 | 17.2 | UNDER |  |  |  | Y |
| all_in | Mythic | Meme | 4(+ally) | 98 | 89.3 | 0.0 | 0.0 | 13.4 | UNDER |  |  |  | Y |

## 6. PROPOSED target bands

Bands are typed, tempo-adjusted eff/AP. Band edges sit at the midpoints between centres, so the bands neither overlap nor leave gaps (D10).

| Tier | Centre | Band | Step vs previous tier | Acquisition step (specific move) |
|---|---:|---|---:|---:|
| Common | 16.5 | 13.00–18.25 | — | — |
| Uncommon | 20.0 | 18.25–22.00 | +21% | ×1.7 |
| Rare | 24.0 | 22.00–25.50 | +20% | ×2.8 |
| Epic | 27.0 | 25.50–28.25 | +13% | ×3.3 |
| Legendary | 29.5 | 28.25–30.75 | +9% | ×2.3 |
| Mythic | 32.0 | 30.75–35.00 | +8% | ×12.6 |

**How the bands were set:**
- **Rare** is anchored on today's working Rare 2-AP hits (power 52, ≈23.8).
- **Common** is anchored on today's Common median.
- The power steps are about +20% per tier at the bottom, tapering to +8–9% at the top. High tiers then feel stronger without making a Mythic a stat check, and distinctness comes from the move's effect, not raw numbers. That is the "a move feels as good as it is hard to get" target without power creep.
- Mythic's top edge stays below a ×1.2 chemistry one-shot.

**Typeless:** tier *t* uses the typed band of *t−2* (a typeless Rare ≈ a typed Common). The Common and Uncommon typeless bands are 11.5–15.5 and 13.5–17.5.

**All-In is exempt:** it is judged on burst. It must stay the biggest single action, and, if Cronus agrees, be the only one-shot of a median foe at type advantage.

**Rules for the bands:**
- Effects stay simple and must match the name and type.
- A higher tier can buy its band with an effect instead of raw power.
- Speed and PRIOR are priced by the tempo factor.

## 7. Move PROPOSALS

There are **31 move proposals**. Each is priced in the checker, and E01 confirms each lands in its tier band.
- No rarity is changed (E02).
- No BOSS_ONLY move is touched (E03).
- After the proposals:
  - tier medians are monotone (E04: C 17.1 → U 19.5 → R 24.4 → E 27.1 → L 28.4 → M 31.0);
  - All-In is still the biggest burst (E05);
  - no candy-eligible Common or Uncommon reaches the Rare band (E06);
  - no OVER is left except `civet_beam` (NO_CANDY, Cofi Lootwak only) (E09);
  - no UNDER is left except `volatile_shot` (a question for Cronus) (E10).

Each proposal also needs matching updates:
- `move_ap.ts` / `stamp_rules` regeneration;
- the ApCostLadder test expectations;
- any MV-* row that pinned the old number.

| Move | Tier | Change (PROPOSAL) | eff before | eff after | band |
|---|---|---|---|---|---|
| pickaxe_flurry | Common | Atk +1 fires once per use (AfterMoveComplete), not after each hit; cap +2 kept | 25.5 | 18.7 | 13.00-18.25 |
| baseline_barrage | Uncommon | AP 2 -> 3 (matches refined_barrage; the "baseline" version must not beat the "refined" one) | 23.8 | 14.3 | 13.50-17.50 |
| frost_shards | Common | power 12 -> 10 | 20.5 | 17.7 | 13.00-18.25 |
| refined_volley | Common | power 22 -> 18 (typeless Common AoE) | 19.4 | 15.9 | 11.50-15.50 |
| zipped_strikes | Common | power 18 -> 16 | 19.6 | 17.8 | 13.00-18.25 |
| refined_striker | Uncommon | power 42 -> 40 (typeless Uncommon) | 18.3 | 17.4 | 13.50-17.50 |
| cipher_burst | Common | AP 3 -> 2, power 17 -> 14 per hit | 11.9 | 16.5 | 13.00-18.25 |
| stone_barrage | Common | power 14 -> 12 per hit | 19.3 | 17.1 | 13.00-18.25 |
| scorch_shot | Rare | power 52 -> 48 (keeps its burn rider) | 26.6 | 24.8 | 22.00-25.50 |
| phantom_hack | Epic | power 52 -> 44 and keep only Def -1 (drop Speed -1) | 34.0 | 27.0 | 25.50-28.25 |
| hammer_sync | Legendary | AP 4 -> 3, power 80 -> 94 (reverses its BAL-COST 4 AP: Cronus call) | 18.1 | 28.3 | 28.25-30.75 |
| cryo_ray | Legendary | AP 4 -> 3, power 80 -> 94 (reverses its BAL-COST 4 AP: Cronus call) | 17.7 | 27.4 | 28.25-30.75 |
| fork_split | Legendary | AP 4 -> 3, power 56 kept (AoE; reverses its BAL-COST 4 AP: Cronus call) | 23.1 | 30.8 | 28.25-30.75 |
| shard_scatter | Legendary | AP 4 -> 3, power 22 x2-3 kept (AoE; reverses MV-shard_scatter 4 AP: Cronus call) | 23.1 | 30.7 | 28.25-30.75 |
| deep_dig | Uncommon | AP 4 -> 3, power 72 kept | 14.8 | 19.7 | 18.25-22.00 |
| recoil_strike | Uncommon | AP 4 -> 3, power 72 kept (Hard Fork keeps its cleanse) | 16.4 | 21.9 | 18.25-22.00 |
| automation_burst | Uncommon | AP 4 -> 3, power 38 -> 34 (AoE) | 17.3 | 20.8 | 18.25-22.00 |
| multi_thread_shot | Uncommon | power 12 -> 14 per hit | 17.1 | 19.3 | 18.25-22.00 |
| all_in | Mythic | power 98 -> 120 (burst card: the only one-shot of a 124 HP foe at type advantage; Cronus call) | 13.4 | 16.4 | 30.75-35.00 |
| finish_burn | Legendary | AP 3 -> 2, power 60 -> 56 (keeps x1.5 under 40% HP) | 18.9 | 29.5 | 28.25-30.75 |
| combustive_shift | Legendary | power 22 -> 30 per hit (2 hits) | 20.5 | 27.7 | 28.25-30.75 |
| hype_train | Legendary | power 52 -> 60 (stops being a Rare clone) | 23.8 | 27.5 | 28.25-30.75 |
| yield_spike | Legendary | power 56 -> 62 (signature must clear stake_strike) | 25.6 | 28.4 | 28.25-30.75 |
| glitch_barrage | Mythic | AP 3 -> 2, power 18 -> 20 per hit | 17.2 | 31.4 | 30.75-35.00 |
| chaos_strike | Mythic | power 58 -> 60 | 29.9 | 31.0 | 30.75-35.00 |
| bulwark_blow | Epic | AP 3 -> 2, power 50 -> 60 (still strikes with Def; closes BAL-EPIC) | 13.0 | 26.0 | 25.50-28.25 |
| coordinated_shot | Rare | AP 3 -> 2, power 56 -> 50 | 16.5 | 24.7 | 22.00-25.50 |
| ap_siphon | Rare | AP 3 -> 2, power 54 -> 46 (keeps the Bot AP drain) | 16.9 | 24.5 | 22.00-25.50 |
| chaotic_resonance | Rare | AP 3 -> 2, power 54 -> 46 | 17.0 | 24.3 | 22.00-25.50 |
| overdraw_snipe | Rare | AP 3 -> 2, power -> 36 (typeless Rare ~ typed Common) | 11.3 | 14.8 | 13.00-18.25 |
| refined_slam | Rare | AP 3 -> 2, power -> 38 (keeps 80 acc; typeless Rare ~ typed Common) | 11.1 | 14.7 | 13.00-18.25 |

**Groups:**

1. **Trim the low-tier rivals.** These fix "a Common feels like a Rare":
   - `pickaxe_flurry`: its Atk rider fires once per use instead of per hit.
   - `baseline_barrage`: 3 AP, the same as `refined_barrage`.
   - `frost_shards`, `zipped_strikes`, `stone_barrage`, `refined_volley`, `refined_striker`: small power trims.
   - `scorch_shot` (Rare reaching Epic) and `phantom_hack` (Epic reaching Mythic): small trims.
   - Phantom Hack keeps its Def −1 and drops the Speed −1, which is the simpler "phantom" effect.
2. **Lift the high tiers that underdeliver.** These fix "a Legendary or Mythic feels like a Rare":
   - `hammer_sync`, `cryo_ray`: 3 AP / 94.
   - `fork_split`, `shard_scatter`: 3 AP, AoE power kept.
   - `finish_burn`: 2 AP / 56.
   - `combustive_shift`: 30 per hit.
   - `hype_train`: 60.
   - `yield_spike`: 62.
   - `glitch_barrage`: 2 AP.
   - `chaos_strike`: 60.
   - `all_in`: 120, so it one-shots a 124 HP foe at ×1.2 (the threshold is power 114, E08).
3. **Fix slow mid-tier hits that the tempo tax kills:**
   - `deep_dig`, `recoil_strike`, `automation_burst`: 4 → 3 AP.
   - `coordinated_shot`, `ap_siphon` (keeps the Bot AP drain), `chaotic_resonance`, `bulwark_blow` (closes BAL-EPIC): 3 → 2 AP.
   - `multi_thread_shot`: +2 per hit.
   - `cipher_burst`: 2 AP / 14.
4. **Typeless Rares to the typed-Common line:** `overdraw_snipe`, `refined_slam`.
5. **Not proposed:**
   - `volatile_shot`: at 4 AP plus a 100% self "+1 AP next move", it prices at 9.4 eff/AP. Nothing short of power ~92 at 3 AP fixes it, because the surcharge is the move's identity (Gas War). This is a question for Cronus.
   - `civet_beam`: OVER, but NO_CANDY and pool-exempt.
   - `interest_strike` (27.9) and `jackpot_shot` (31.0): in band.

**Utility moves are out of scope this round.** The model prices them coarsely; per-AP medians are C 23.8, U 9.5, R 23.8, E 23.8, L 11.9, M 35.7, which is noise, not signal. A utility pass needs its own value model.

## 8. Combat system overview (from this lens)

**AP economy.**
- Each turn grants +2 AP, up to a bank of 10, and every unit takes one action per turn. That makes a 2-AP move the natural "every turn" action.
- A 3–4 AP move means banking a turn. Against a faster foe pressing 2-AP hits, that turn is lost.
- The engine therefore rewards cheap, fast moves more than raw damage per AP shows. That is why the 4-AP heavies across every tier underperform.

**Damage scale.**
- Damage ≈ 0.914 × power at even stats, and the median HP is 124.
- A power-52 hit (≈47.6 damage) takes three hits to KO, or two plus chip.
- Chemistry ×1.2 / ×0.8 swings this by a full hit. Typed moves already carry more value than typeless ones because of it.
- Ticks resolve before chemistry and status ticks, and recharge ticks on the bench, so the per-turn models above hold.

**Bot is the AP-denial type.** Drain effects on Bot moves (for example `ap_siphon`) should keep that identity. All-In's AllAllies drain is a self/team cost, not denial, so it does not compete with Bot.

**Rarity today buys breadth, not strength.** The Ultra curve made high tiers very scarce (a specific Mythic is 465× a specific Common). The power curve does not answer that: the Legendary and Mythic medians sit below Epic and close to Rare. Under Ultra, the "I finally rolled it" moment is exactly where it disappoints.

**Signature design.** Several signatures are 4-AP heavies (BAL-COST). Under the tempo economy they are the weakest Legendaries, and a Rare in the same pool beats some of them (Gilarime, Forkrook). The plan needs the signature strictly highest in rarity. It should also *feel* the highest.

## 9. Top 5 recommendations (PROPOSALS)

1. **Make the power curve monotone and modest.** Adopt the bands in section 6 and the high-tier lifts in section 7, group 2. That takes the Legendary median from 23.1 to 28.4 and the Mythic median from 23.5 to 31.0. The biggest lever is pulling the 4-AP Legendary signatures to 3 AP, which is a Cronus call because it reverses BAL-COST for four moves.
2. **Trim low-tier rivals before Ultra goes live** (group 1). The worst is `pickaxe_flurry` (Common, 25.5, above the Rare median) in two wild pools, with a 2-AP `baseline_barrage` close behind.
3. **Pull dead cards from the Known/Candy pool, or build them out, before players can roll them** (N-05). `viral_surge` alone is 11% of all Mythic hits and does nothing. Building out is preferred over pulling, per the standing rule.
4. **Finish the All-In / Ultra rollout drift** (D1–D6, N-03, N-04):
   - regenerate the manifest;
   - wire Ultra ppm into VendingConfig and `vending_config.ts`, with a per-tier Known export;
   - fix the ImportedCatalog test's asset counts and add an asset-driven All-In test;
   - refresh the master row, the verdict line, the stale-items table, the Balloom note and the spec docs.
5. **Fix the tempo tax on slow mid-tier hits** (group 3), and fix the learn-weight floor (N-06) so a Mythic signature is not *more* likely to learn than a Legendary one relative to its tier. For example, floor at 0.25 instead of 1, or set the Mythic signature weight to 1.

## 10. Questions only Cronus can answer

1. **All-In power 98 → 120?** It would make All-In the game's only one-shot of a median foe at type advantage (threshold power 114). It would still not one-shot at neutral (109 damage < 124).
2. **Balloom All-In:** `fuel_surge` is a Mythic signature, so any wild-pool All-In ties it and breaks the plan. Options:
   - keep it out;
   - use `OffTypeMoves`, if that list sits outside the five-move rule;
   - make `fuel_surge`'s rarity a separate decision.
3. **4-AP Legendary signatures (`hammer_sync`, `cryo_ray`, `fork_split`, `shard_scatter`):** go to 3 AP as proposed (reversing BAL-COST)? Or keep 4 AP and accept that they sit under band, unless they get a rider? At 4 AP they would need power of about 125 or more, which exceeds All-In.
4. **`volatile_shot`:** keep the 100% "+1 AP next move" (then it needs power ~92 at 3 AP), lower it to 50%, or leave it as a deliberate trap card?
5. **Pricing assumptions:** accept the band centres (16.5 / 20 / 24 / 27 / 29.5 / 32), the tempo factor (×0.9 at 3–4 AP) and the uptime credits? Should spread (AoE) damage count fully on both foes, as here, or at a discount?
6. **Dead or retired cards in candy** (`viral_surge`, `script_loop`, `wildcard_swap`, `extraction_hit`, `status_resistance`): build them out first, or keep them out of the Known pool until they are built?
7. **Learn-weight floor:** lower it so Mythic signatures are rarer to learn than Legendary ones, or is the near-tie intended?

## 11. How to run the check

```
cd "C:\Users\mando\Downloads\UNITYGAMING\Signal Jam\Signal Jam 3D"
python Docs/Combat/Design/rarity_power_audit_check.py           # checks + TALLY
python Docs/Combat/Design/rarity_power_audit_check.py --tables  # plus every table in this doc
```

- It imports `rarity_fit_check.py` from the same folder for the base pricing. It is read-only and sets `dont_write_bytecode`.
- It ends with `TALLY: X PASS / Y FAIL` and exits 1 on any failure.
- **Section A pins** the Oct-24 hashes. They fail as soon as combat data changes. That is intended: re-baseline the hashes after reviewing the diff.
- **`F-*` checks pin findings.** They fail when a finding is fixed. Update the doc, then flip or remove the check.
- **`E*` checks price the PROPOSALS.** Edit the `PROPOSALS` dict to try alternatives.
