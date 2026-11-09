# Rarity vs Power Audit V2: trim the low tiers (2026-10-27)

**Every change in this doc is a PROPOSAL.** None is approved or implemented. No gameplay code or data was edited. Nothing under `Docs/GameTheory/` was touched. Nothing was committed.

- **Round brief:** Cronus's answers to the V1 questions. In short:
  - All-In at 100, not 120.
  - All-In stays out of pools.
  - No AP cut yet. Trim the cheap, accessible moves first, keep power on the high tiers, and then show whether an AP change is still justified.
  - Leave volatile_shot if it fits Gas.
  - Keep empty moves out of candy.
  - Mythic must be the hardest tier to learn, aligned to the roll curve.
- **Snapshot:** the live local tree on 2026-10-27 (~15:00 CT). It has the same input hashes as the V1 snapshot.
- **Checker:** `Docs/Combat/Design/rarity_power_v2_check.py`. It is read-only and writes nothing, not even `__pycache__`.
  - Result: **105 PASS / 0 FAIL / 0 SKIP**.
  - It does not depend on V1. It imports `rarity_fit_check.py` and reads V1's `PROPOSALS` dict from `rarity_power_audit_check.py` with `ast`, without executing it.
- **Model:** the V1 pricing (ref 2-AP hit 47.64; uptime credit; tempo ×0.90 at 3–4 AP and ×0.80 at 5+; All-In priced at team AP 6), restated in section D.
- **Additions this round:**
  - **F1:** an exact KO DP for E[casts to KO], at 124 HP and Atk = Def = 60.
  - **F2/F3:** a seeded 2v2 duel engine.
    - Each slot takes one action per turn, as CombatResolver says ("Each team provides one action per active slot").
    - AP: +2 per turn, cap 10.
    - Stages, once-per-target riders, the faster and buffed-partner bonuses, and the volatile surcharge are modelled.
    - Focus fire on the lowest HP; 2000 seeds per cell.
  - **Caveat:** these are archetype duels with neutral 124-HP bodies, no chemistry, and one-move kits. They do not predict real matches.

## 1. Balloom and All-In availability

- **All-In is in no species pool** (B01).
- **Historical audit state:** Balloom's signature was `fuel_surge`. RV2-D7 subsequently made `gas_cloud` the signature and removed the stale asset note.
- **Your rewrite condition is false.** Balloom is *not* the only Common-body Chainling with a Mythic signature: **Kreechank** has `chaos_strike` (Mythic) (F-B02).
  - Common-body signature tiers:
    - **Epic:** Cofi, Deghoul, Kitsauto
    - **Legendary:** Cinislug, Gilarime, Keyper, Rattlestake, Validape
    - **Mythic:** Balloom, Kreechank
- **The real difference:** Kreechank *starts* with chaos_strike (F-B03). Balloom is the one Common body that has to *learn* a Mythic. Under the learn weights proposed in section 7, that becomes the rarest learn in the game.
- **No mandatory rewrite.** If you want Balloom to line up with the other Common bodies (an Epic or Legendary signature), two **existing** Gas moves fit (B05). No new move definitions are needed, as the learn-pool plan requires:
  - `gas_cloud` (Epic, AoE Acc/Eva −1). It was Balloom's old list entry in the plan.
  - `combustive_shift` (Legendary, 22×2 hits).
  - Either swap is an open question (section 10).

## 2. All-In at 100 (vs live 98, vs V1's 120)

| Power | Mean hit | P(1HKO) at 124 HP | P(2HKO) at 124 HP |
|---|---|---|---|
| 98 (live) | 89.3 | 0.059 | 0.908 |
| **100 (Cronus)** | 91.3 | 0.059 | 0.908 |
| 120 (V1, rejected) | 109.3 | 0.059 | 0.908 |

- **98 → 100 crosses no breakpoint at any real species HP** (102–168).
  - The largest 2HKO change is 0.001 (at HP 139), and the largest 1HKO change is 0.008 (F-C02/C03/C04).
  - In the duel engine, All-In at 98 and at 100 give identical results.
- **120 would have been dangerous.** It one-shots Keyper (102 HP) 89% of the time (+0.891), so your instinct was right.
- **Verdict:** 100 is a safe cosmetic +2. It is still the biggest single-action burst in the game (72% of 124 HP), and it still costs the ally's AP. Leaving it at 98 is equally fine.

## 3. The trim set (V2) and before / V1 / V2 tiers

**V2 rule (PROPOSED):**
- Every typed Common / Uncommon / Rare hit at 2+ AP must sit strictly **below the next tier's V2 median**.
- Rare is measured against the kept Legendary median, 23.06.
- Legendary and Mythic keep their power. No move gets a power lift.
- Riders stay simple and on-type.

| Move | Tier / type | V2 change | eff before → V1 → V2 |
|---|---|---|---|
| pickaxe_flurry | C Mined | power 14 → 12; Atk +1 once per use, not per hit (`ResolveUtilityTiming` AfterMoveComplete) | 25.5 → 18.7 → **17.0** |
| frost_shards | C Frozen | 12 → 11; Speed −1 rolls once per target (`MoveEffectsOncePerTarget`) | 20.5 → 17.7 → **16.8** |
| zipped_strikes | C Compressed | 18 → 17; self Speed +1 25% → 20%, once per use | 19.6 → 17.8 → **17.0** |
| stone_barrage | C Block | 14 → 13; Speed −1 once per target | 19.3 → 17.1 → **16.5** |
| compression_burst | C Compressed | 20 → 18 | 18.0 → 18.0 → **16.9** |
| refined_volley | C typeless | 22 → 18 | 19.4 → 15.9 → **15.9** |
| baseline_barrage | U typeless | AP 2 → 3 (as refined_barrage) | 23.8 → 14.3 → **14.3** |
| civet_beam | U Staked (Cofi, NO_CANDY) | AoE Speed −1 100% → 75% | 22.7 → 22.7 → **19.9** |
| refined_striker | U typeless | 42 → 40 | 18.3 → 17.4 → **17.4** |
| ore_strike / stake_strike / partition_shot | R | 52 → 47 | 23.8 → 23.8 → **21.6** |
| solid_strike / frost_shot | R | 52 → 46 (Speed −1 25% kept) | 25.2 → 25.2 → **22.5** |
| scorch_shot | R Burned | 52 → 46; Def −1 25% → 10% | 26.6 → 24.8 → **22.2** |
| seam_cut | R Shard | **power 46 kept**; ×1.25 when faster → ×1.15 | 23.7 → 23.7 → **22.7** |
| phantom_hack | E Encrypted | **power 52 kept**; drop the Speed −1, Def −1 100% → 50% (NoBuffs gate kept) | 34.0 → 20.3 → **27.2** |

**Why some moves were not trimmed further:**
- **Rare power floor:** power 46 is the 3HKO line at 124 HP. E[casts] is 3.20 at 46 and 3.36 at 45 (F-F1-02). That is why seam_cut keeps 46 and loses part of its speed bonus instead.
- **1-AP Rares left alone:** rapid_strike (25.3) and lean_hit (24.1) price high per AP. But with one action per slot, a 24-power hit needs about 6 turns to KO, so per-AP eff overrates them (F-E04).

**Typed hit medians (eff/AP) and spread:**

| Tier | Median before / V1 / V2 | IQR before | IQR V1 | IQR V2 | Lower-tier hits ≥ next median (before / V1 / V2) |
|---|---|---|---|---|---|
| Common | 17.1 / 17.1 / **16.8** | 16.5–19.6 | 16.5–17.8 | 16.5–17.0 | 5 / 0 / **0** |
| Uncommon | 17.2 / 19.5 / **17.2** | 15.2–18.4 | 18.3–21.6 | 15.2–18.4 | 0 / 0 / 0 |
| Rare | 23.8 / 24.4 / **21.9** | 18.7–25.2 | 23.8–25.1 | 18.2–22.6 | 0 / 0 / 0 (7 Rares ≥ the Legendary median before, 0 in V2) |
| Epic | 27.4 / 27.0 / **27.2** | 25.7–27.9 | 25.5–27.7 | 25.7–27.7 | 7 / 0 / 7 |
| Legendary | 23.1 / 28.4 / **23.1** | 18.5–24.7 | 27.6–30.1 | 18.5–24.7 | 3 / 0 / 3 |
| Mythic | 23.5 / 31.0 / **23.5** | 14.3–30.7 | 20.0–31.3 | 14.3–30.7 | – |

**What V2 achieves, compared with V1:**
- **Low tiers are clean.** V2 clears every Common/Uncommon/Rare overlap (E09). No typed C–E hit and no typeless hit is OVER its band (E05/E06). V1-band rivals drop 7 → V1 3 → V2 **0** (E10).
- **Rare→Legendary gap opens without lifting the top.** Rare now sits 1.2 below Legendary instead of 0.7 above it.
- **C→U is still nearly flat:** 0.08 → 0.40 (F-E08). U→R shrinks 6.64 → 4.72.
- **Trims cannot fix the top inversion.** Epic (27.2) still beats Legendary (23.1) and Mythic (23.5) (F-E07). The 7 Epic and 3 Legendary overlaps are all that inversion. Lifting or re-tiering the top is still a separate decision. V1 fixed it only by lifting.

**KO floors and fight length (F1, F2):**
- **Commons stay 4HKO.** All 12 typed single-target Commons take ≤ 4.55 casts; the slowest is stone_barrage at 4.51.
  - V1's cuts pushed frost_shards, zipped_strikes and stone_barrage toward 5HKO (4.86 / 4.65 / 4.86).
  - V2 keeps them at 4.48 / 4.31 / 4.51.
- **Trimmed Rares stay 3HKO.** The worst is 3.20 casts. P(KO within 3) is 0.817 at 46, 0.852 at 47 and 0.864 at 52.
- **Starter initial moves** stay no slower than Validape's baseline_striker (5.05):
  - Gilarime's frost_shards: 4.15 → 4.48.
  - Kitsauto's blade_flurry: 4.09, unchanged.
- **Fights do not drag.** Mean turns in 2v2 mirrors, before → V1 → V2:

  | Mirror | Before | V1 | V2 | V2 vs before |
  |---|---|---|---|---|
  | Common | 6.05 | 6.56 | 6.36 | +0.3 turns |
  | Rare | 4.61 | 4.65 | 4.74 | +0.1 |
  | Starters | 6.26 | 6.61 | 6.43 | +0.2 |

- **Starters stay usable, and the widest starter gap narrows** from 0.45 to 0.43.
  - Gilarime v Validape: 95% → 82%. Gilarime v Kitsauto: 69% → 41%.
  - Validape's typeless baseline_striker still loses every starter duel. That is pre-existing: Validape leans on hammer_sync (F-F2-05).
- **Tiers still feel distinct.** Trimmed Rare spam still beats trimmed Common spam: frost_shot v pickaxe_flurry 100%, stake_strike v gas_bump 96%.

## 4. Is an AP change still justified? (hammer_sync, cryo_ray, fork_split, shard_scatter)

| Move | Power / AP | eff | V2 Rare median | Per-AP case for 4 → 3 AP? |
|---|---|---|---|---|
| hammer_sync (Validape) | 80 / 4 | 18.1 | 21.9 | **yes** |
| cryo_ray (Gilarime) | 80 / 4 | 17.7 | 21.9 | **yes** |
| fork_split (Forkrook) | 56 AoE / 4 | 23.1 | 21.9 | no |
| shard_scatter | 22×n AoE / 4 | 23.1 | 21.9 | no |

**Duels** (heavy-only kit banking AP vs 2-AP spam, same speed; heavy side win %):

| cryo_ray variant | vs Common gas_bump | vs Rare frost_shot 52 (before) | vs Rare frost_shot 46 (V2) | vs Rare stake_strike 47 (V2) |
|---|---|---|---|---|
| live AP 4 / 80 | 49% | 3% | 4% | 4% |
| AP 3 / 80 | **79%** | 6% | 8% | 7% |
| V1 AP 3 / 94 | 81% | 9% | 11% | 11% |

**Tempo race** (your rule: a 4-AP heavy on turn 2 must not auto-win). Heavy side at Speed 50 vs a faster side at Speed 60 landing two 2-AP hits with riders:

| cryo_ray variant | vs fast frost_shot 46 (Speed −1 25%) | vs fast frost_shards 11 (Speed −1 20%) |
|---|---|---|
| live AP 4 / 80 | 1% | 39% |
| AP 3 / 80 | 2% | 56% |
| V1 AP 3 / 94 | 2% | 59% |

So no variant auto-wins. The worst case is a Legendary edging a faster Common 59/41 (F3-07).

**What the numbers say:**
1. **Trimming the low tiers barely helps the heavies.** Live cryo_ray vs Rare spam goes 3% → 4% (F-F3-04).
2. **Trims alone cannot close the gap.** Live cryo_ray only reaches parity (≥ 45%) when the Rare's power falls to ≤ 36, which is a 4.18-cast, Common-level 4HKO (F-F3-05). Sweep: 46: 6%, 44: 20%, 42: 38%, 40: 40%, 38: 43%, 36: 49%.
3. **Two trimmed Rare hits still out-value one cryo_ray for the same 4 AP** (90.0 vs 78.8). Before the trim it was 100.9 vs 78.8 (F-F3-03).
4. **AP 3 at the same power 80 is what lets a Legendary beat a Common** (49% → 79%). It does not need V1's power 94 (F-F3-06).
5. **Every 4-AP hit loses to trimmed Rares,** not just cryo_ray: fork_split 3%, hammer_sync 3%, All-In 5% (F-F3-08). With one action per slot, a 4-AP move costs a whole turn. The ×0.90 tempo factor understates this.

**Verdict (your call; the evidence is above):**
- An AP cut is **still justified for hammer_sync and cryo_ray**, as **AP 4 → 3 at power 80.** No power lift is needed. It does not create an auto-win.
- It is **not justified for fork_split or shard_scatter.** They already price above the trimmed Rare median.
- No AP change fixes the Rare matchup. That is structural tempo.

## 5. volatile_shot: leave it

- **Live:** Uncommon Gas, power 72, AP 4, "your next move costs +1 AP".
- **The +1 AP is a self-surcharge,** so it is a cost, not a rider. eff is 9.4 with it and 14.8 if it were free. Both are **UNDER** the Uncommon band (18.2–22.0) (H01, F-H03).
- **It fits the Gas self-trade profile.** It is the Gas move that trades its own AP for output (H02).
- **Verdict:** there is no case for moving it up a tier. Leave it as is.

## 6. Empty moves out of candy

There are exactly **5 candy-eligible moves with no payload** (no power, status, stage, heal, utility or HP cost) and no runtime id reference (I01/I02):

| Move | Tier |
|---|---|
| `viral_surge` | Mythic |
| `extraction_hit` | Rare |
| `status_resistance` | Rare |
| `script_loop` | Common |
| `wildcard_swap` | Common |

- **Candy counts after exclusion** (C/U/R/E/L/M) go from 62 / 42 / 42 / 26 / 10 / 9 to **60 / 42 / 40 / 26 / 10 / 8** (I04).
- **Rolls per specific move:** C 1/94, U 1/168, R 1/444, E 1/1,529, L 1/3,571, **M 1/40,000** (was 1/45,000) (I05).
- **Hook:** `knownPoolExcludeIds` exists only in `KNOWN_RARITY_WEIGHTS_v1.md`. No code reads it yet (F-I03). It is the natural place to land this list once implemented. Otherwise, tag the five NO_CANDY.

## 7. Learn weights: Mythic hardest, aligned to Ultra

**How the resolver works today** (J01–J03):
- weight = `Max(1, RoundToInt(authored × moveLearnRarityWeights[tier]))`.
- All 18 species assets have 5 entries: a signature with weight 8 (24 at five stars) and others at 23, with minStar 0, maxStar 5 and excludeIfOwned 0.
- There is no upper clamp, so large weights are legal.

**Today (`[1, 0.72, 0.48, 0.28, 0.14, 0.06]`) it fails your rule** (F-J05/F-J05b):
- 8 × 0.06 rounds to 0 and is floored to 1. So a Mythic signature (Balloom's fuel_surge) gets weight 1 of 87, or **1.15% per draw.**
- That is the **same** as a Legendary signature (8 × 0.14 = 1.12 → 1) and 57× Ultra's 0.02% Mythic rate.
- Epic signatures (2.3–2.9%) are already easier than Legendary ones.

**PROPOSED: `moveLearnRarityWeights = Ultra ppm ÷ 64 = [10000, 3906.25, 1406.25, 265.625, 43.75, 3.125]`** (J04/J05):
- Every tier step is exactly the Ultra ratio, so every entry gets a distinct, integer-safe weight. Weights are signature/other:
  - **Mythic:** 25 / 75 at five stars.
  - **Legendary:** 350 / 1050; Legendary other 1006.
  - **Epic:** 2125; Epic other 6109.
  - **Rare:** 11250; Rare other 32344.
  - **Uncommon:** other 89844.
  - **Common:** other 230000.
- **Learn chance strictly decreases by tier in every pool,** at stars 0–4 and at five stars. Every Mythic share sits below every Legendary share across all pools (0.0032% vs ≥ 0.0449% at stars 0–4).
- **Why not small numbers:** the same ratios with Common = 1 round Legendary and Mythic to 1 and break the order (F-J08).
- **Side effect:** `BalanceConfigHashUtility` hashes the learn weights, so the config hash changes and needs a server sync (J09). `ChainlingProgressionGrantTests` builds its own config in code, so this change does not break it.

**The catch: it is extremely rare** (F-J07):
- Balloom's fuel_surge drops to 0.0032% per draw. With the 20% next-star folio gate, that is **1 in ~156,000 folios**. At five-star mastery (24 weight, 50% gate) it is 1 in ~20,800.
- **Softer option** (also checked, J05c): `[1000, 625, 375, 163, 66.1, 17.7]`, i.e. half the Ultra log-slope.
  - It keeps the same strict order.
  - Mythic signature 0.17% per draw (1 in ~2,900 folios); Legendary signatures 0.63–1.05%.

**Signature share per draw for each pool:**

| Species | Signature (tier) | Now 0-4★ | Now 5★ | Proposed 0-4★ | Proposed 5★ | Soft 0-4★ | Soft 5★ | Proposed per-tier share 0-4★ |
|---|---|---|---|---|---|---|---|---|
| validape | hammer_sync (Legendary) | 1.33% | 3.90% | 0.0700% | 0.2098% | 0.79% | 2.34% | C 46.01%, U 53.92%, L 0.07% |
| gilarime | cryo_ray (Legendary) | 1.33% | 3.90% | 0.0601% | 0.1800% | 0.76% | 2.25% | C 78.96%, U 15.42%, R 5.55%, L 0.06% |
| kitsauto | fox_feint (Epic) | 2.27% | 7.53% | 0.2717% | 0.8108% | 1.54% | 4.48% | C 88.24%, U 11.49%, E 0.27% |
| kreechank | chaos_strike (Mythic) | 1.15% | 1.15% | 0.0032% | 0.0096% | 0.17% | 0.51% | C 88.48%, U 11.52%, M 0.00% |
| cinislug | ember_wall (Legendary) | 1.15% | 3.37% | 0.0449% | 0.1345% | 0.63% | 1.87% | C 88.44%, U 11.52%, L 0.04% |
| rattlestake | ap_reserve (Legendary) | 1.15% | 3.37% | 0.0449% | 0.1345% | 0.63% | 1.87% | C 88.44%, U 11.52%, L 0.04% |
| humpacked | streamlined_flow (Legendary) | 1.33% | 3.90% | 0.0601% | 0.1800% | 0.76% | 2.25% | C 78.96%, U 15.42%, R 5.55%, L 0.06% |
| crackett | shard_partition (Epic) | 2.86% | 9.33% | 0.4034% | 1.2004% | 2.02% | 5.82% | C 87.32%, R 12.28%, E 0.40% |
| keyper | memory_leak (Legendary) | 1.15% | 3.37% | 0.0449% | 0.1345% | 0.63% | 1.87% | C 88.44%, U 11.52%, L 0.04% |
| deghoul | transaction_tax (Epic) | 2.27% | 7.53% | 0.2717% | 0.8108% | 1.54% | 4.48% | C 88.24%, U 11.49%, E 0.27% |
| forkrook | fork_split (Legendary) | 1.23% | 3.61% | 0.0484% | 0.1451% | 0.68% | 2.00% | C 95.48%, R 4.48%, L 0.05% |
| cofi_lootwak | bean_sip (Epic) | 2.63% | 8.64% | 0.4236% | 1.2601% | 1.93% | 5.59% | C 45.85%, U 53.73%, E 0.42% |
| blockwyrm | immutable_ledger (Legendary) | 1.72% | 5.00% | 0.0976% | 0.2922% | 1.05% | 3.09% | C 64.13%, U 25.05%, R 9.02%, E 1.70%, L 0.10% |
| hopoch | yield_spike (Legendary) | 1.59% | 4.62% | 0.0909% | 0.2723% | 0.96% | 2.82% | C 59.76%, U 23.34%, R 16.81%, L 0.09% |
| minefolk | deep_reap (Legendary) | 1.33% | 3.90% | 0.0601% | 0.1800% | 0.76% | 2.25% | C 78.96%, U 15.42%, R 5.55%, L 0.06% |
| marrowhead | field_split (Legendary) | 1.23% | 3.61% | 0.0484% | 0.1451% | 0.68% | 2.00% | C 95.48%, R 4.48%, L 0.05% |
| kodiax | ore_strike (Rare) | 4.44% | 12.24% | 1.4221% | 4.1483% | 3.47% | 9.74% | C 87.22%, U 11.36%, R 1.42% |
| balloom | fuel_surge (Mythic) | 1.15% | 1.15% | 0.0032% | 0.0096% | 0.17% | 0.51% | C 88.48%, U 11.52%, M 0.00% |

- The full per-move shares for all 18 pools are printed by the checker (proposed by default; current with `--tables`).
- "Per-tier share" is the chance that one draw lands on a move of that tier in that pool. A 0.00% Mythic entry rounds from 0.0032%.

## 8. Top 5 recommendations (PROPOSALS)

1. **Adopt the V2 trim set (section 3) instead of V1's lifts as the first experiment.**
   - It clears every Common/Uncommon/Rare overlap and every typed-band rival. The high tiers keep their power, Commons stay 4HKO, Rares stay 3HKO, and fights lengthen by at most 0.3 turns.
   - The biggest single fixes are pickaxe_flurry (25.5 → 17.0) and baseline_barrage (23.8 → 14.3).
2. **Set the learn weights to the Ultra ratios** (section 7). Pick between the strict ×10000 curve and the soft curve. Either way, Mythic becomes strictly the hardest to learn in every pool. Re-sync the server config hash.
3. **Take hammer_sync and cryo_ray from AP 4 to AP 3 at power 80, only if you accept the evidence in section 4.**
   - Do not cut AP for fork_split or shard_scatter, and do not lift any power.
   - Also re-derive the ×0.90 tempo factor from the duel engine: one action per slot makes 4-AP moves cost more than it says.
4. **Pull the five empty moves from candy** via `knownPoolExcludeIds` once implemented, or with NO_CANDY tags now. Leave volatile_shot alone. Set All-In to 100 or leave it at 98; either is safe.
5. **Next round: tackle the top inversion separately.** Epic (27.2) still beats Legendary (23.1) and Mythic (23.5). Trims cannot fix it. Options are re-tiering the Epic outliers or targeted high-tier rider work, never generic lifts. RV2-D7 later removed Balloom's stale note and made `gas_cloud` its signature.

## 9. What changed vs V1

- **Dropped from V1:**
  - All 31 lifts, including All-In 120, cryo_ray 94/AP 3 and the Legendary/Mythic lifts.
  - V1's deeper Common cuts on frost_shards, zipped_strikes and stone_barrage (10 / 16 / 12), which drifted toward 5HKO.
  - V1's phantom_hack cut, which left it under the Epic band.
- **New in V2:**
  - Rare trims to the 3HKO line.
  - seam_cut keeps its power and trims its speed bonus instead.
  - civet_beam 75%.
  - The Ultra-aligned learn weights. V1 had floated "floor at 0.25"; you rejected easing the top.

## 10. Questions only Cronus can answer

1. **Learn curve:** the strict Ultra ratio (Mythic signature ~1 in 156k folios) or the soft curve (~1 in 2.9k)? Or should signatures get their own weight on top of the curve?
2. **Balloom:** keep fuel_surge (Mythic), or swap to an existing `gas_cloud` (Epic) or `combustive_shift` (Legendary) to match the other Common bodies? Kreechank also has a Mythic signature but starts with it.
3. **AP 3 at power 80** for hammer_sync and cryo_ray: yes, or hold until the V2 trims have been playtested?
4. **The top inversion** (Epic above Legendary and Mythic): re-tier the Epic outliers down, or lift specific Legendary/Mythic riders? This is the next round's scope.
5. **Empty moves:** pull them from candy now (NO_CANDY), or wait for `knownPoolExcludeIds`? And should they be built out later rather than retired?

## 11. How to run the check

```
cd "C:\Users\mando\Downloads\UNITYGAMING\Signal Jam\Signal Jam 3D"
python Docs/Combat/Design/rarity_power_v2_check.py           # checks + TALLY
python Docs/Combat/Design/rarity_power_v2_check.py --tables  # plus per-move eff and current learn shares
```

- The script is read-only and sets `dont_write_bytecode`. It ends with `TALLY: X PASS / Y FAIL / Z SKIP` and exits 1 on any failure.
- **Sections:**
  - A: inputs and hashes.
  - B: Balloom.
  - C: All-In.
  - D: pricing core.
  - E: V2 vs V1.
  - F1: KO floors.
  - F2: duels.
  - F3: AP question.
  - G: named re-checks.
  - H: volatile_shot.
  - I: candy.
  - J: learn weights.
- **`F-*` checks pin findings.** They fail when a finding is fixed: update the doc, then flip the check.
- **Edit the `V2` dict** (section E) to try alternatives. The duel engine is seeded (`random.Random`, base seed 20261027), so results reproduce exactly.
