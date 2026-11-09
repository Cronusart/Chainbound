# Combat issues master

Date: 2026-10-19; decisions updated 2026-10-27. Index of the combat audit and design notes on this branch. Detail stays in the linked section; implemented rows remain unverified until the manual battle smoke is recorded. Reconciliation plan: `C:\Users\mando\.cursor\plans\audit_reconciliation_v1.plan.md`; automated evidence: [audit_reconciliation_v1_tests.md](Audits/audit_reconciliation_v1_tests.md).

> **2026-10-22 update:** see [Moves with no working effect: implement or rewrite (2026-10-22)](#moves-with-no-working-effect-implement-or-rewrite-2026-10-22) at the end of this page. It holds the decided All-In spec, PROPOSAL verdicts for every move with no working effect, and the stale rows to refresh. Checker: `Docs/Combat/no_effect_moves_check.py`. **2026-10-27 update:** [Rarity V2 decisions (2026-10-27)](#rarity-v2-decisions-2026-10-27), also at the end, supersedes parts of it (All-In power, the four move PROPOSALs, status_resistance) and holds the readiness review and open questions for the implementation plan. Checker: `Docs/Combat/Design/rarity_v2_decisions_check.py`.

## How to use

Pick up a row. Read the linked section before editing code or data. This page is the list. The source section is the spec.

**Status**

| Status | What an implementing agent should do |
|---|---|
| fixed in PR | Already landed on this branch. Do not redo it. |
| open | The defect is identified and the source states the expected behavior. It is not landed. |
| awaiting decision | Change, remove, or implement is still a human call, or a design option is unchosen. Do not start the work. |
| approved proposal | The developer approved this design. It is not in the game yet. |
| implemented, unverified | EditMode tests passed locally. A manual battle smoke test is still required before `fixed in PR`. |

**Work** is what a landing needs. `none` means nothing left to build. `data` means CSV, catalog, spec, or comment text. `engine` means resolver, status processor, AI, or a new status id. `both` means the landing needs engine and data. For an awaiting-decision move, Work is the cost of **Implement**. Change and Remove are data. Do not treat that column as permission to implement.

**Rules that stay in force**

- Ash Guard, Compound Guard, Ice Wall, and Blockade use `hitsRemaining == -1` for unlimited hits during their authored turn window (E-17). `0` remains inactive.
- Self-damage is shelved. The affected cards now use non-HP tradeoffs recorded in [SELF_DAMAGE_SHELF.md](Design/SELF_DAMAGE_SHELF.md); future self-damage work must retain the boss mutual-wipe rule.
- Stamp modifiers `3.2-b`, `3.2-c`, `7.2-c`, `10.1-d`, `10.2-b`, and `10.2-c` are another agent's work (E-23). Do not edit them.
- Do not edit `Docs/GameTheory/`.
- Group Hug modifier `4.5-a` is not Uplink. Uplink pays +1 AP to an ally this Chainling just buffed. Group Hug pays +1 AP to each living active ally after any Support.
- When a row lands, leave the row. Use `implemented, unverified` until a manual battle smoke test is noted, then `fixed in PR`.

**Later notes override earlier proposals**

- Node passive is Uplink (`uplink`, APR-RELAY). Partner Beacon, Relay Dividend, Node Beacon, Link Pulse, and Open Line are withdrawn. Do not build them. Catalog status Relay stays.
- Burned passive is Kindling at 6% (APR-KIND). Cinder Idle and Scorch Echo are withdrawn. Sear Echo is the unchosen alternative, not an approval.
- Compressed C1–C7 and Bot D1–D7 were drafted before the typed-pool rule and were not re-cut. They are not approved (DEC-CD).
- The twenty design-idea moves and mechanics M1–M6 are not approved (DEC-PACK). `node_beacon` and `cinder_idle` in that list are the withdrawn passives above.

**Stale text an agent can misread**

- `Audits/combat_species_pool_routing_inventory.md` marks empty-payload rows `GapType none` because the asset matches the CSV. Both sides are empty. See DEC-STALE.
- `Validape.asset` design notes no longer call Extend Protocol an exclusive. Extend Protocol recharge is 2. The E-02 sentence that leaves it at 3 is historical.
- `UNIMPLEMENTED_MOVE_EFFECTS.md` says `system_reset` spends 2 AP. `Moves.csv` `APCost` is 3 (MV-system_reset).
- `COMBAT_SYSTEMS_ANALYSIS.md` still names Node Beacon and Cinder Idle. Type-gap proposals replaced both.
- `Audits/moves_import_validation.md` records the Ice Wall comma errors as resolved. The hit budget is still E-17. `Audits/resolver_seven_buckets_playtest.md` is a playtest checklist, not an open-issue list.

**Named decisions**

| Topic | Row |
|---|---|
| 6 AP Bean Beam | DEC-BEAM |
| Hit budgets of 0 | E-17 |
| HODLed double Def | E-11 |
| System Reset AP mismatch | MV-system_reset |
| Relay | APR-RELAY |
| Kindling | APR-KIND |

## Counts

| | Rows |
|---|---:|
| All rows | 128 |
| fixed in PR | 42 |
| implemented, unverified | 58 |
| awaiting decision | 10 |
| approved proposal | 9 |
| superseded | 4 |
| deprecated | 3 |
| partial | 2 |
| Work `none` | 91 |
| Work `data` | 28 |
| Work `engine` | 4 |
| Work `both` | 5 |

| Group | Rows |
|---|---:|
| Fixed in this PR | 7 |
| Combat balance follow-up v1 | 10 |
| Correctness still open | 11 |
| Empty payloads and half cards | 28 |
| Hits whose rider or cost does not run | 31 |
| Status bodies that do not match | 7 |
| Statuses with no producer | 13 |
| Balance flags | 6 |
| Open design decisions | 13 |
| Approved proposals | 2 |

E-18 is the empty Accuracy / Evasion bucket (7 moves). E-19 is the missing-payload bucket (the 13 whole cards, plus the rider rows). Those finding ids are the group headers below, not extra rows. E-27 is the producer list, not an extra row. Recounted from the tables on 2026-10-27. Recounted again on 2026-10-27 after Cronus answered the open questions: E-13, E-11, NP-glitchedmind and NP-unsealed moved from awaiting decision to approved proposal, and E-13 moved from Work `engine` to `both`. The 10 rows still awaiting decision (E-28, BAL-EPIC, DEC-S1–S5, DEC-PACK, DEC-CD, DEC-AI) are older backlog calls outside the RV2 and status economy questions; no plan task depends on them. The [Rarity V2 decisions](#rarity-v2-decisions-2026-10-27) rows (RV2-D1–D11, all `approved proposal`) and the Codex plan tasks are not in these counts.

## Fixed in this PR

| ID | Summary | Category | Status | Work | Source |
|---|---|---|---|---|---|
| E-01 | Bean Sip stays `rechargeTurns` 2, the card says 1 skipped turn, and the move grants +1 AP. No 6 AP beam was added. | correctness | fixed in PR | none | [E-01](Audits/BATTLE_EFFECTS_CORRECTNESS_AUDIT.md#e-01--bean-sip-recharge-sentence) |
| E-02 | AP Boost stays at 3. Extend Protocol is recharge 2 (one skipped turn). Fox Feint stays at 999 and the log says once per battle. Gecko Guard's unused 999 was left. | correctness | fixed in PR | none | [E-02](Audits/BATTLE_EFFECTS_CORRECTNESS_AUDIT.md#e-02--same-recharge-sentence-on-the-other-recharge-moves) |
| E-15 | Apply-once and repeating stages are owned by the status and revert when it expires. Refresh does not reapply apply-once stages. | correctness | fixed in PR | none | [E-15](Audits/BATTLE_EFFECTS_CORRECTNESS_AUDIT.md#e-15--for-n-turns-stages-that-never-revert) |
| E-16 | Ice Wall's description comma is quoted, so both opcodes import. Its mitigation now uses the E-17 unlimited hit budget. | correctness | fixed in PR | none | [E-16](Audits/BATTLE_EFFECTS_CORRECTNESS_AUDIT.md#e-16--ice-wall-csv-comma-breaks-the-import) |
| E-22 | Group Hug no longer copies a Support. Each living active ally gains +1 AP. The host move stays single-target. | correctness | fixed in PR | none | [E-22](Audits/BATTLE_EFFECTS_CORRECTNESS_AUDIT.md#e-22--group-hug-does-not-reduce-potency) |
| E-26 | FUD's stages revert with the status. | correctness | fixed in PR | none | [E-26](Audits/BATTLE_EFFECTS_CORRECTNESS_AUDIT.md#e-26--fud-and-reinforced-duration-versus-a-permanent-stage) |
| E-29 | Bench recharge ticks. Other statuses still pause. Spec §1.2 matches. | correctness | fixed in PR | none | [E-29](Audits/BATTLE_EFFECTS_CORRECTNESS_AUDIT.md#e-29--bench-pause-spec-line-versus-the-clock-the-tests-lock) |

## Combat balance follow-up v1

These changes are implemented and covered by focused automated tests. They stay unverified until the manual battle smoke is recorded.

| ID | Summary | Category | Status | Work | Source |
|---|---|---|---|---|---|
| SD-SHELF | Self-damage remains shelved. Hard Fork, Gas War, Bit Rot, and Leverage Up keep their old ids but use non-HP costs/riders; Guard Stance's recoil clause was removed. | design decision | implemented, unverified | none | [Self-damage shelf](Design/SELF_DAMAGE_SHELF.md) |
| CL-312 | `CipherLocked = 312` is a two-turn General debuff that blocks new buff statuses, buff extension, passive/chemistry ramps, and positive stages while preserving existing buffs and negative/reversion deltas. | correctness | implemented, unverified | none | [Baseline and verification](Audits/followups_v1_baseline_tests.md) |
| PR9-INTEG | PR #9 behavior is integrated once: Bean Sip +1 AP, Group Hug active-ally AP, bench recharge ticking, stage ownership/reversion, recharge copy, Sear Field 310, and Kindled 311. | integration | implemented, unverified | none | [Baseline and verification](Audits/followups_v1_baseline_tests.md) |
| ACC-TUNE | Resolve profiles carry reusable accuracy tuning. Precision Strike authors `SureHit`, ignores Evasion, and clamps to at least 95% hit chance. | engine/data | implemented, unverified | none | [CSV/asset parity](Audits/moves_csv_asset_parity.md) |
| BOSS-DRAW | Boss mutual wipes use KO order; a missing/tied order is a player loss. Non-boss mutual wipes remain draws. | correctness | implemented, unverified | none | [Self-damage shelf](Design/SELF_DAMAGE_SHELF.md) |
| POOL-COMMON | Every authored species pool contains 4–5 moves, includes a Common damaging move, and retains every InitialMove; Balloom opens with Gas Bump and no longer rolls All-In. | balance/data | implemented, unverified | none | [Baseline and verification](Audits/followups_v1_baseline_tests.md) |
| SUPA-AP | Supabase AP, boss-only flags, Known pool, and event grant tables are generated from the imported Unity data/manifest instead of hand-copied values. Both shared-table suites pass 36/36 against manifest SHA-256 `92D83D7D37CA6614ACF4170869B645BB9B94F57F1C30AC5FDF563E4C41CB6F02`. | server parity | fixed in PR | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| BOSS-ONLY | `BOSS_ONLY` moves are excluded from pools, progression, candy/Known rolls, captures, PvP parties, and the ownership-card catalog. | correctness | implemented, unverified | none | [Baseline and verification](Audits/followups_v1_baseline_tests.md) |
| GRIND-TAX | Cofi's authored encounter kit includes the 6 AP, boss-only Grind Tax: three team hits and Speed -1 once per foe per cast, with payoff AI priority and Charging/Ready tells. | boss balance | implemented, unverified | none | [CSV/asset parity](Audits/moves_csv_asset_parity.md) |
| SRV-PARITY | Gameplay manifest v3 exports move resolve/accuracy/effect flags, the reconciliation opcodes, and every `StatusId`; `ManifestParityTests`, the .NET build/verification tool, and both 36/36 Deno suites pass. | server parity | fixed in PR | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |

## Correctness still open

| ID | Summary | Category | Status | Work | Source |
|---|---|---|---|---|---|
| E-03 | Slowed's compact label matches the Speed −2-only body and does not promise an action skip (`SlowedLabel_DoesNotPromiseAnActionSkip`). | correctness | fixed in PR | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| E-04 | Drip heals 6% MaxHP on every end step for 3 ticks, including the granting turn. Spec §7.6 still says "once". | correctness | implemented, unverified | data | [E-04](Audits/BATTLE_EFFECTS_CORRECTNESS_AUDIT.md#e-04--drip-once-versus-every-end-of-turn) |
| E-05 | Cascade Failure's code comment says KO. The third apply deals 25% MaxHP and can KO only if HP hits 0. | correctness | implemented, unverified | data | [E-05](Audits/BATTLE_EFFECTS_CORRECTNESS_AUDIT.md#e-05--cascade-failure-comment-says-ko) |
| E-06 | FUD's comment now matches its Atk/Def/Spd −1 payload. | correctness | fixed in PR | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| E-20 | Streamlined Flow has one conditional Def −1 write plus its AP discount above 70% HP. | correctness | implemented, unverified | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| E-21 | Compression Burst applies move effects once per target, so its two hits lower Def once. | correctness | implemented, unverified | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| E-23 | Five empty stamp modifiers were retired. Setup Feed (`7.2-c`) is authored and remains unverified. | correctness | partial | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| EOT-ORDER | End-of-turn passives resolve before status durations tick; Kindled remains first inside the status pass. | correctness | implemented, unverified | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| E-24 | Tripwire applies owned Slowed for one turn, refreshes without stacking, and unrelated Frozen assets do not trigger it (`Tripwire_AppliesSlowedForOneTurnAndRefreshDoesNotStack`, `Tripwire_RefreshDoesNotStackSpeed`, `Tripwire_FrozenAssetsAndOtherSectionsDoNotSlow`). | correctness | fixed in PR | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| E-25 | Charged Relay reads team-wide distinct hits, so an ally's spread can satisfy its two-target payoff. | correctness | implemented, unverified | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| E-28 | A passive status with a non-self `targetOverride` still applies to the owner. No live passive authors that override. | correctness | awaiting decision | engine | [E-28](Audits/BATTLE_EFFECTS_CORRECTNESS_AUDIT.md#e-28--passive-status-target-override-is-ignored) |

## Empty payloads and half cards

E-18: the stage column cannot name Accuracy or Evasion. `ChangeStage` already accepts both, so an Implement of a plain Acc/Eva stage is data. E-19: blank `StatusEffects`, `StageChanges`, and `UtilityEffects` are copied through as empty lists. The asset matches the CSV. The payload was never authored. Each row is still change, remove, or implement.

### Accuracy and Evasion only (E-18)

| ID | Summary | Category | Status | Work | Source |
|---|---|---|---|---|---|
| MV-accuracy_focus | Common, 1 AP. Tooltip is own Acc +2. Spends AP and applies nothing. | empty payload | implemented, unverified | data | [Empty Acc/Eva](Audits/UNIMPLEMENTED_MOVE_EFFECTS.md#empty-accuracy-and-evasion-moves) |
| MV-evasion_maneuver | Common, 1 AP. Tooltip is own Eva +2. Empty payload. | empty payload | implemented, unverified | data | [Empty Acc/Eva](Audits/UNIMPLEMENTED_MOVE_EFFECTS.md#empty-accuracy-and-evasion-moves) |
| MV-accuracy_disrupt | Common, 1 AP. Tooltip is target Acc −1. Empty payload. | empty payload | implemented, unverified | data | [Empty Acc/Eva](Audits/UNIMPLEMENTED_MOVE_EFFECTS.md#empty-accuracy-and-evasion-moves) |
| MV-evasion_pin | Common, 1 AP. Tooltip is target Eva −1. Empty payload. | empty payload | implemented, unverified | data | [Empty Acc/Eva](Audits/UNIMPLEMENTED_MOVE_EFFECTS.md#empty-accuracy-and-evasion-moves) |
| MV-gas_cloud | Epic, 2 AP, AllEnemies. Acc −1 and Eva −1 payload is implemented. | empty payload | implemented, unverified | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| MV-dust_fees | Epic, 1 AP. Target Acc −1 and Eva −1 payload is implemented. | empty payload | implemented, unverified | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| MV-optimize_aim | Common, 1 AP. Tooltip is Acc +2. Empty payload. | empty payload | implemented, unverified | data | [Empty Acc/Eva](Audits/UNIMPLEMENTED_MOVE_EFFECTS.md#empty-accuracy-and-evasion-moves) |

### Half the card (E-18 riders)

| ID | Summary | Category | Status | Work | Source |
|---|---|---|---|---|---|
| MV-chain_seal | Speed −1 is real. The Eva −1 sentence does not run. | unimplemented move | implemented, unverified | data | [Half card](Audits/UNIMPLEMENTED_MOVE_EFFECTS.md#accuracy-or-evasion-is-only-half-of-the-card) |
| MV-key_rotation | Def +1 is real. Eva +1 does not run. | unimplemented move | implemented, unverified | data | [Half card](Audits/UNIMPLEMENTED_MOVE_EFFECTS.md#accuracy-or-evasion-is-only-half-of-the-card) |
| MV-zip_step | Only Def −1 runs, so the card's downside is the whole move. Eva +2 does not. | unimplemented move | implemented, unverified | data | [Half card](Audits/UNIMPLEMENTED_MOVE_EFFECTS.md#accuracy-or-evasion-is-only-half-of-the-card) |
| MV-pivot_line | Epic, 1 AP. Acc +1, Eva +1, and Speed +1 are implemented. | unimplemented move | implemented, unverified | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| MV-precision_strike | Power 34, accuracy 100, 2 AP. Reusable `SureHit` tuning ignores Evasion and enforces a 95% hit floor (`SureHitTuningIgnoresEvasionAndKeepsNinetyFivePercentFloor`). | unimplemented move | fixed in PR | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| MV-shard_scatter | Power 18, 2–3 hits, AllEnemies. The unsupported per-hit Eva sentence was removed; the approved 4 AP decision is tested. | unimplemented move | fixed in PR | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |

### Whole card does not run (E-19)

| ID | Summary | Category | Status | Work | Source |
|---|---|---|---|---|---|
| MV-ap_drain | Common, 2 AP, power 16. Drains 1 AP and the 25% self gain only occurs on a landed hit (`ApDrain_HitsForSixteenCutsOneAndGainsOnlyOnTheHit`). | empty payload | fixed in PR | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| MV-transaction_tax | Epic, 1 AP. Steals 1 AP from the target. | empty payload | implemented, unverified | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| MV-extend_protocol | Extends the shortest eligible ally buff without paying Uplink; logs when no buff qualifies. Recharge 2 means one skipped turn (`ExtendProtocol_ExtendsTheShortestBuffAndDoesNotPayUplink`, `ExtendProtocol_LogsWhenNothingQualifies`). | empty payload | fixed in PR | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| MV-blockade | Common, 3 AP. Grants 25% mitigation for two turns with unlimited hits. | empty payload | implemented, unverified | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| MV-script_loop | Common, 1 AP. Does not extend debuffs when the target has 2 or more. Decided 2026-10-27: rebuild as a Common Bot ranged hit 34/2 for Kitsauto ([RV2-D6](#new-move-designs-rv2-d6-proposal)). | empty payload | approved proposal | data | [Whole card](Audits/UNIMPLEMENTED_MOVE_EFFECTS.md#whole-card-does-not-run) |
| MV-network_sync | Common, 2 AP, AllAllies. `RaiseLowestStage` raises each ally's lowest stage with deterministic tie and +6-cap behavior (`RaiseLowestStage_RespectsTiesAndCap`, `Uplink_PaysEachChangedAllyOnceAndSkipsExtendAndCap`). | empty payload | fixed in PR | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| MV-system_reset | Common, 3 AP. Strips every General buff/debuff from one foe and uses recharge 2; live in Keyper. | empty payload | implemented, unverified | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| MV-status_resistance | Retired. No effect; no pool references. Decided 2026-10-27: un-retire as a Rare EOT 50% self-cleanse passive for Hopoch ([RV2-D6](#new-move-designs-rv2-d6-proposal)). | empty payload | approved proposal | data | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| MV-isolation_tool | Common, 1 AP. Applies Anchored for one turn through the chemistry-status opcode. | empty payload | implemented, unverified | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| MV-viral_surge | Common, 1 AP. No AP coin flip and no random stage. Decided 2026-10-27: Mythic Meme ranged AoE 54/3, no pool ([RV2-D6](#new-move-designs-rv2-d6-proposal)). | empty payload | approved proposal | data | [Whole card](Audits/UNIMPLEMENTED_MOVE_EFFECTS.md#whole-card-does-not-run) |
| MV-wildcard_swap | Common, 1 AP. Does not swap a stage with the target. Decided 2026-10-27: Common Meme melee 33/2 with a Speed tempo swap, no pool ([RV2-D6](#new-move-designs-rv2-d6-proposal)). | empty payload | approved proposal | data | [Whole card](Audits/UNIMPLEMENTED_MOVE_EFFECTS.md#whole-card-does-not-run) |
| MV-hype_burst | Common, 2 AP. Strips up to two foe buffs and grants Atk +1 per buff removed; live in Cinislug. | empty payload | implemented, unverified | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| MV-crystal_extraction | Common, 2 AP. Heals the user 5% MaxHP per General debuff on the foe, then cleanses the foe; live in Kodiax. | empty payload | implemented, unverified | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| MV-purge_protocol | Common, 2 AP. Cleanses all General debuffs from one ally and grants Def +1; ungranted. | empty payload | implemented, unverified | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| MV-extraction_hit | Passive. Hits do not raise Atk, and Atk +3 does not also grant Speed. Decided 2026-10-27: rebuild as a Rare Mined ranged hit 46/2 for Minefolk ([RV2-D6](#new-move-designs-rv2-d6-proposal)). | empty payload | approved proposal | data | [Whole card](Audits/UNIMPLEMENTED_MOVE_EFFECTS.md#whole-card-does-not-run) |

## Hits whose rider or cost does not run

The hit itself resolves. The extra sentence does not. Missing costs on `all_in`, `recoil_strike`, and `volatile_shot` are also BAL-COST. Do not retune other powers off these indices.

| ID | Summary | Category | Status | Work | Source |
|---|---|---|---|---|---|
| MV-all_in | Power 98, minimum 4 AP. Decided 2026-10-27: Mythic, power 100, no species pool ([RV2-D4](#rarity-v2-decisions-2026-10-27)); data not landed. `SpendRemainingAp` spends the whole bank and recharge text states the one-turn lock; recoil and KO refund are shelved (`AllIn_SpendsRemainingApAndSkipsTheNextTurn`). | unimplemented move | fixed in PR | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| MV-recoil_strike | Renamed Hard Fork: 72-power contact hit, then cleanse one General debuff from self. HP recoil is shelved. | unimplemented move | implemented, unverified | none | [Self-damage shelf](Design/SELF_DAMAGE_SHELF.md) |
| MV-volatile_shot | Renamed Gas War: 72-power ranged hit, then the user's next move costs +1 AP. HP loss is shelved. | unimplemented move | implemented, unverified | none | [Self-damage shelf](Design/SELF_DAMAGE_SHELF.md) |
| MV-jackpot_shot | Power 64, AP 2. Seeded `RandomDamageMultipliers` runs the double / normal / half branch. | unimplemented move | implemented, unverified | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| MV-hype_train | Text cut to its implemented 52-power ranged hit. Riderless Legendary remains tracked in `rarity_rivals.md`. | unimplemented move | fixed in PR | none | [Rarity rivals](Audits/rarity_rivals.md) |
| MV-lucky_scatter | Rare, power 18, 1–4 hits. Its 25% per-hit `RandomStageChange` is implemented. | unimplemented move | implemented, unverified | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| MV-crystal_bash | Epic, Power 44, Def-scaled, ×2 below 30% target HP; ungranted. | unimplemented move | implemented, unverified | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| MV-glitch_barrage | Renamed Bit Rot: Mythic, power 18, 2–4 hits; each hit has a 25% chance to lower one random foe stat. The self-hit concept is shelved. | unimplemented move | implemented, unverified | none | [Self-damage shelf](Design/SELF_DAMAGE_SHELF.md) |
| MV-cipher_shot | Uncommon, power 40, AP 2. The first landed hit per target applies guaranteed Cipher Lock for 2 turns (`CipherLockBlocksNewBuffsAndPositiveStagesWithoutRemovingExistingBuffs`, plus the imported-row parity test). | unimplemented move | fixed in PR | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| MV-cipher_burst | Text cut to its implemented 2–3-hit body; rarity comparison stays in `rarity_rivals.md`. | unimplemented move | fixed in PR | none | [Rarity rivals](Audits/rarity_rivals.md) |
| MV-ap_siphon | Power 56, AP 3. The 50% drain of 1 AP does not run. `DrainAP` exists. | unimplemented move | implemented, unverified | data | [Riders](Audits/UNIMPLEMENTED_MOVE_EFFECTS.md#a-real-hit-with-a-cost-or-rider-that-does-not-run) |
| MV-deep_dig | Text cut to its implemented 72-power contact hit. | unimplemented move | fixed in PR | none | [Rarity rivals](Audits/rarity_rivals.md) |
| MV-momentum_drill | Power 64, AP 2. No +25% versus a debuffed target. `DebuffCountAtLeast` already gates `bug_payoff`. | unimplemented move | implemented, unverified | data | [Riders](Audits/UNIMPLEMENTED_MOVE_EFFECTS.md#a-real-hit-with-a-cost-or-rider-that-does-not-run) |
| MV-ore_strike | Text cut to its implemented contact hit. | unimplemented move | fixed in PR | none | [Rarity rivals](Audits/rarity_rivals.md) |
| MV-stake_strike | Text cut to its implemented contact hit. | unimplemented move | fixed in PR | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| MV-yield_spike | Text cut to its implemented strong contact hit; tags are now only `DMG`. | unimplemented move | fixed in PR | none | [Rarity rivals](Audits/rarity_rivals.md) |
| MV-interest_strike | Rare, power 18, 2–3 hits, index 42.75. No AP grant when Def stage exceeds Atk. | unimplemented move | implemented, unverified | data | [Riders](Audits/UNIMPLEMENTED_MOVE_EFFECTS.md#a-real-hit-with-a-cost-or-rider-that-does-not-run) |
| MV-rallying_slam | Rare, power 64, AP 2. No +1 AP when Def stage exceeds Atk. | unimplemented move | implemented, unverified | data | [Riders](Audits/UNIMPLEMENTED_MOVE_EFFECTS.md#a-real-hit-with-a-cost-or-rider-that-does-not-run) |
| MV-pickaxe_flurry | Power 16, 2–4 hits. Hits do not raise Atk, and there is no +2 cap. | unimplemented move | implemented, unverified | data | [Riders](Audits/UNIMPLEMENTED_MOVE_EFFECTS.md#a-real-hit-with-a-cost-or-rider-that-does-not-run) |
| MV-combustive_shift | Text cut to its implemented two-hit body. Riderless Legendary remains tracked in `rarity_rivals.md`. | unimplemented move | fixed in PR | none | [Rarity rivals](Audits/rarity_rivals.md) |
| MV-crash_routine | Text cut to its implemented body: lower target Atk by 1. | unimplemented move | fixed in PR | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| MV-glitch_feedback | The +1 AP surcharge runs. The cleanse of 1 debuff does not. `Cleanse` exists. | unimplemented move | implemented, unverified | data | [Riders](Audits/UNIMPLEMENTED_MOVE_EFFECTS.md#a-real-hit-with-a-cost-or-rider-that-does-not-run) |
| MV-bug_fix | Heal 10%, cleanse one General debuff, then apply self Staggered for the next damaging move. | unimplemented move | implemented, unverified | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| MV-dice_roll | Text cut to its implemented body: heal an ally for 20% MaxHP. | unimplemented move | fixed in PR | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| MV-recursive_backup | Text cut to its implemented body: below 50% HP, heal 20% now. | unimplemented move | fixed in PR | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| MV-data_scramble | Costs 1 AP; self Atk −1, self Speed −1, and +2 AP run. | unimplemented move | implemented, unverified | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| MV-risk_spike | Renamed Leverage Up: Atk +2, Def −1, and Surging grants +25% power to the next hit. HP recoil is shelved. | unimplemented move | implemented, unverified | none | [Self-damage shelf](Design/SELF_DAMAGE_SHELF.md) |
| MV-guard_stance | Def +2 runs. The unimplemented contact-recoil sentence was removed while self-damage remains shelved. | unimplemented move | implemented, unverified | none | [Self-damage shelf](Design/SELF_DAMAGE_SHELF.md) |
| MV-rally_cry | Allies gain Speed +1; the user gains one Yield end-step AP tick. | unimplemented move | implemented, unverified | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| MV-refinery | Def +1 remains; the user gains Yield for two end steps. | unimplemented move | implemented, unverified | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| MV-double_or_nothing | Text cut to the implemented passive: end turn 60% +1 AP, 40% −1 AP. | unimplemented move | fixed in PR | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |

## Status bodies that do not match

The move or the chemistry cell applies the status. The extra sentence on the status does not run. Shared bodies are one row, not one row per move.

| ID | Summary | Category | Status | Work | Source |
|---|---|---|---|---|---|
| E-07 | Jammed applies an owned Accuracy −1 for two turns; refresh does not stack and expiry reverts it. | status body | implemented, unverified | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| E-08 | Leaked taxes only the acting Chainling on that side for 10% MaxHP and does not tick the bench (`Leaked_TaxesOnlyActorsOnThatSide`). | status body | fixed in PR | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| E-09 | Backlash text now matches its token-only body: no contact damage. | status body | fixed in PR | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| E-10 | Dusted owns clamped Evasion −3 and Speed −3 deltas, does not stack them on refresh, and reverts both at expiry (`Dusted_OwnsClampedEvasionAndDoesNotStackOnRefresh`). | status body | fixed in PR | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| E-12 | MEV Extracted text now says drain 1 AP per turn, matching the body. | status body | fixed in PR | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| E-13 | `deflation_mark` applies Burned Tokens and a permanent Atk −1. Enemy DoT does not heal the user. The status has no resolver body. Decided 2026-10-27 (RV2-OQ8, SE-Q9): status economy backlog 6. BurnedTokens heals its applier for the full Kindled tick only, and the Atk −1 becomes a stage the status owns, so it ends when BurnedTokens expires (plan C21). | status body | approved proposal | both | [Burned Tokens](Audits/UNIMPLEMENTED_MOVE_EFFECTS.md#status-text-the-move-applies-and-the-status-body-does-not-match) |
| E-14 | Superseded by SD-SHELF. Overleveraged is shelved and status id 208 remains reserved. | status body | superseded | none | [Self-damage shelf](Design/SELF_DAMAGE_SHELF.md) |

## Statuses with no producer

E-27. Rekt, Offline, and Relay are explicitly deprecated; seven unused catalog-only definitions were removed while their enum ids remain reserved. The remaining awaiting-decision entries still need a producer or an explicit retirement call. Deprecated chemistry ids in `COMBAT_Chemistry.txt` §7 are a different list. HODLed's double ramp is E-11 in this table. Decided 2026-10-27 (SE-Q7): Overleveraged is deprecated too, Unsealed is marked deprecated in text with no producer, and GlitchedMind gets a producer instead (status economy backlog 4 and 10; plan C20, C24).

| ID | Summary | Category | Status | Work | Source |
|---|---|---|---|---|---|
| NP-rekt | Retained enum/catalog id; display row is deprecated and has no producer. | no producer | deprecated | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| NP-offline | Retained enum/catalog id; display row is deprecated and has no producer. | no producer | deprecated | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| NP-glitchedmind | Mis-act at 50% is implemented. The Glitched profile still names it. No move. Decided 2026-10-27 (SE-Q7 default): `crash_routine` applies `GlitchedMind:2:1.0:` (status economy backlog 4, plan C20). | no producer | approved proposal | data | [GlitchedMind](Audits/CATALOG_STATUSES_WITHOUT_PRODUCERS.md#glitchedmind) |
| E-11 | No move and no v1 cell applies HODLed. No stat-drop immunity. Repeating Def +1 plus an extra +1 while Def is below +3, so the first end tick can reach +2. Both writes revert if it expires. No new body this round (2026-10-19). Decided 2026-10-27: SE-Q1 yes (delete the extra write, so two turns peak at +2), SE-Q2 no immunity; `yield_spike` applies `HODLed:2:1.0:Self` (status economy backlog 5, plan C19). | design decision | approved proposal | both | [E-11](Audits/BATTLE_EFFECTS_CORRECTNESS_AUDIT.md#e-11--hodled-ramps-twice-and-does-not-stop-at-3), [HODLed](Audits/CATALOG_STATUSES_WITHOUT_PRODUCERS.md#hodled) |
| NP-duststorm | Removed from the live status catalog; the enum id remains reserved. | no producer | fixed in PR | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| NP-forkedchain | Removed from the live status catalog; the enum id remains reserved. | no producer | fixed in PR | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| NP-compresseddata | Removed from the live status catalog; the enum id remains reserved. | no producer | fixed in PR | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| NP-memesurge | Removed from the live status catalog; the enum id remains reserved. | no producer | fixed in PR | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| NP-noderelay | Removed from the live status catalog; the enum id remains reserved. This remains distinct from passive `uplink`. | no producer | fixed in PR | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| NP-unsealed | Resolver consumes it for a 50% barrier bypass. Spec §10.1 says support moves apply it. No move does. Decided 2026-10-27 (SE-Q7 default): marked deprecated in text, no producer added (status economy backlog 10, plan C24). | no producer | approved proposal | data | [Unsealed](Audits/CATALOG_STATUSES_WITHOUT_PRODUCERS.md#unsealed) |
| NP-relay-status | Retained enum/catalog id; display row is deprecated and has no producer. This is not passive `uplink`. | no producer | deprecated | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| NP-bridgedout | Removed from the live status catalog; the enum id remains reserved. | no producer | fixed in PR | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| NP-reinforced | Removed from the live status catalog; the enum id remains reserved. | no producer | fixed in PR | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |

## Balance flags

Value model and the historical out-of-order tables are in the balance audit. The AP ladder and this reconciliation supersede the broad rarity flags; remaining rivals are tracked in `rarity_rivals.md`.

| ID | Summary | Category | Status | Work | Source |
|---|---|---|---|---|---|
| BAL-RARE | Superseded by the AP ladder and the written typeless/typed band rule. | balance | superseded | none | [Rarity rivals](Audits/rarity_rivals.md) |
| BAL-SPREAD | Superseded by the AP ladder and current rarity-rival review. | balance | superseded | none | [Rarity rivals](Audits/rarity_rivals.md) |
| BAL-EPIC | `bulwark_blow` is the only Epic damage move (index 45.00 at 3 AP, attacks with MeleeDef). The Def column is real. On an attacker the Atk index stays under several AP-3 Commons. Leave it until a retune. | balance | awaiting decision | data | [Strictly worse](Audits/BATTLE_MOVE_BALANCE_BY_RARITY.md#strictly-worse-as-shipped) |
| BAL-COST | Cost ladder retuned case by case. Typed Commons now occupy the 30–40 power spine; Hard Fork, Gas War, All-In, Fork Split, Shard Scatter, Hammer Sync, and Coordinated Shot have explicit impact-based costs. | balance | implemented, unverified | none | [AP ladder follow-up](Audits/AP_COST_LADDER_IMPLEMENTATION_AUDIT.md#8-decisions--follow-ups-2026-10-18) |
| BAL-EMPTY | Partial: Hype Train remains riderless; the other reviewed cards are implemented, retired, or tracked in `rarity_rivals.md`. | balance | partial | none | [Rarity rivals](Audits/rarity_rivals.md) |
| BAL-61 | Spec §6.1 now states that rarity tracks power and availability, typed moves beat typeless, and Rare typeless aligns with typed Common. | balance | fixed in PR | none | [COMBAT_Moves.txt](../Specs/Combat/COMBAT_Moves.txt) |

## Open design decisions

Proposals only, except where a row above is already the defect. Do not ship a shortlist item, a design-idea card, or a Compressed / Bot concept from this table.

| ID | Summary | Category | Status | Work | Source |
|---|---|---|---|---|---|
| E-17 | Ash Guard, Compound Guard, Ice Wall, and Blockade use unlimited hit budget −1 for their authored turn windows. | design decision | implemented, unverified | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| DEC-BEAM | Resolved by keeping the longer Cofi fight and adding boss-only Grind Tax at 6 AP instead of a stronger beam. Bean Sip supplies +1 AP; boss AI prioritizes the payoff when legal and emits Charging/Ready tells. | design decision | implemented, unverified | none | [GRIND-TAX](#combat-balance-follow-up-v1) |
| DEC-S1 | Shortlist 1, not approved. Data-only opcode pack: Fee Tap, Cipher Skim, Relay Cut, Brace Yield, Mempool Mark, Aim Lock. | design decision | awaiting decision | data | [Shortlist](Design/COMBAT_DESIGN_IDEAS.md#5-shortlist) |
| DEC-S2 | Shortlist 2, not approved. Utility AI subtracts for recharge and can bonus an AP threshold. This does not add the 6 AP beam. | design decision | awaiting decision | engine | [Shortlist](Design/COMBAT_DESIGN_IDEAS.md#5-shortlist) |
| DEC-S3 | Shortlist 3, not approved. Two 1 AP chips, Gas Vent and Anchor Tap. Rapid Strike's number stays until the cost rows are decided. | design decision | awaiting decision | data | [Shortlist](Design/COMBAT_DESIGN_IDEAS.md#5-shortlist) |
| DEC-S4 | Shortlist 4, not approved. One above-band utility priced with `rechargeTurns` 2. Depends on DEC-S2. Does not change Fox Feint's 999. | design decision | awaiting decision | data | [Shortlist](Design/COMBAT_DESIGN_IDEAS.md#5-shortlist) |
| DEC-S5 | Shortlist 5, not approved. A 1 AP toll on a voluntary swap. KO swaps and forced swaps stay free. | design decision | awaiting decision | engine | [Shortlist](Design/COMBAT_DESIGN_IDEAS.md#5-shortlist) |
| DEC-PACK | The other design-idea moves (20) and mechanics M1–M6 are not approved. `node_beacon` and `cinder_idle` in that list are withdrawn. Finality and Reorg stay held back. | design decision | awaiting decision | both | [New moves](Design/COMBAT_DESIGN_IDEAS.md#2-new-move-ideas), [Mechanics](Design/COMBAT_DESIGN_IDEAS.md#3-new-mechanics) |
| DEC-CD | Compressed C1–C7 and Bot D1–D7 are not approved. They were drafted before the typed-pool rule and were not re-cut. | design decision | awaiting decision | both | [Recommended picks](Design/TYPE_GAP_PROPOSALS.md#recommended-picks) |
| DEC-AI | Systems proposals A–E are not approved: write the target slot, a Utility lethal check, defense and chemistry in `EstimateDamage`, recharge and hurt-ally weights, and Defensive personality on walls. | design decision | awaiting decision | engine | [AI proposals](Design/COMBAT_SYSTEMS_ANALYSIS.md#proposals) |
| DEC-CHEM | Superseded: ×1.2 / ×0.8 stays; Jammed's Accuracy −1 body is implemented. Meme stays out. | design decision | superseded | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| DEC-PACE | The longer Cofi fight was intentionally kept; Grind Tax is its 6 AP pressure payoff. Other pacing proposals remain unchosen. | design decision | implemented, unverified | none | [Pacing](Design/COMBAT_SYSTEMS_ANALYSIS.md#do-regen-recharge-and-healing-drag-or-snowball) |
| DEC-STALE | The species-pool inventory's `GapType none` on empty payloads is stale, and Validape's design note still calls Extend Protocol an exclusive. The empty-payload investigation is the current finding. | design decision | implemented, unverified | data | [Other sources](Audits/EMPTY_PAYLOAD_INVESTIGATION.md#other-sources) |

## Approved proposals

Uplink and Kindling are in the resolver and the pools. Their rows stay here until a manual battle smoke test. Everything else in the design docs is a proposal or a withdrawal.

| ID | Summary | Category | Status | Work | Source |
|---|---|---|---|---|---|
| APR-RELAY | Uncommon Node passive `uplink`. When this Chainling applies a buff to an ally, that ally gains +1 AP once per ally per turn. It is granted on Validape in place of `ap_router`; it is not Group Hug. | approved proposal | implemented, unverified | none | [Reconciliation tests](Audits/audit_reconciliation_v1_tests.md) |
| APR-KIND | Uncommon Burned passive `kindling`, approved at 6% MaxHP. A damaging hit that leaves a living foe applies Kindled for one end step. Keep the stack with Rugged. The optional shared-end-step trim was not adopted. Sear Echo was not chosen. | approved proposal | implemented, unverified | both | [Kindling](Design/TYPE_GAP_PROPOSALS.md#kindling-recommended), [Approval](Design/TYPE_GAP_PROPOSALS.md#guardrails-and-the-recommendation) |

## Moves with no working effect: implement or rewrite (2026-10-22)

Snapshot: local tree, 2026-10-22 ~09:30 CDT. Every move fact below (rarity, type, AP, power, payload, pool membership, species tier) is asserted by `Docs/Combat/no_effect_moves_check.py`, which reads `Docs/Specs/Combat/Data/Moves.csv`, `SpeciesMovePools.csv`, `Statuses.csv`, the species assets, and greps `Assets/Scripts/Combat/Runtime` for id literals. Run it from the repo root with `python Docs/Combat/no_effect_moves_check.py`.

**Status.** All-In is **decided** (Cronus, 2026-10-22) and is written as an implementation spec. Every other recommendation in this section is a **PROPOSAL**. It is not approved and nothing here is implemented. None of the rows above were changed. They are listed for refresh in [Stale master items (to refresh)](#stale-master-items-to-refresh).

**Hard constraints used.**
- Learn pools follow `C:\Users\mando\.cursor\plans\learn_pool_rarity_6d7ff36f.plan.md`:
  - A wild pool is five moves: three at the body tier or lower, one at that tier or one step higher, and a signature that is strictly the highest rarity.
  - Starters only need a unique top-rarity signature. Ghost and Cofi Lootwak are outside the rule.
  - Moves stay inside the type profile and species role. The plan uses existing moves only.
- No self-damage. Typed moves beat typeless. Build out empty moves rather than pulling them.
- Rarity tracks power and availability (BAL-61). A lower-rarity move must not rival a higher-rarity one.
- Type identities are from `Docs/Specs/Combat/COMBAT_TypeProfiles.md` (summary table).

### Sweep: what does nothing or only part of its card

Method:
- A non-damaging row counts as blank when `StatusEffects`, `StageChanges`, `UtilityEffects` and `HealPercentMaxHP` are all empty.
- It also needs no `"move_id"` string literal anywhere under `Assets/Scripts/Combat/Runtime`. Passives and the 2v2 supports are id-driven, so the literal is how they run.
- Damaging rows with no payload were read by hand.

| Result | Moves |
|---|---|
| Card does nothing | `script_loop`, `viral_surge`, `wildcard_swap`, `extraction_hit` (passive) |
| Already retired, no action | `status_resistance` (MV-status_resistance, deprecated; text says "Retired. No effect."). **Superseded 2026-10-27: un-retired by RV2-D6.** |
| Half the card runs | `deflation_mark`. Atk −1 runs. `BurnedTokens` has no body: its `Statuses.csv` row has no stage effects, 0 end-of-turn damage and AP, and is neither buff nor debuff. `StatusId.BurnedTokens` appears nowhere in Runtime code. |
| Works today, in scope by request | `all_in` (decided change below), `recoil_strike` / Hard Fork |
| Blank payload but the card is a plain hit, so it works | `quick_lunge` (PRIOR), `chain_fork`, `shard_scatter`, `hype_train`, `combustive_shift` and other riderless hits |

Also seen, not in scope here:
- `hype_train` and `combustive_shift` are riderless Legendaries (BAL-EMPTY, `rarity_rivals.md`).
- `hype_train` and `ore_strike` carry a `TRIG` tag with no trigger.

**Meme reaches no one.** Four of the seven moves below are Meme. No Meme move is in any learn pool. The only Meme species is Ghost, which is outside the pool rule and has no `SpeciesMovePools.csv` row. Meme is also outside the chemistry pass (`COMBAT_TypeProfiles.md`). Under the "stay inside the type profile" rule, every Meme verdict below only matters once a Meme body exists, or a rule exception is granted. That is an open question, not a proposal.

### Verdict table

| Move (id) | Rarity · type · AP · power | Learned by | Verdict | Proposed effect (one line) | Engine cost |
|---|---|---|---|---|---|
| All-In (`all_in`) | Mythic · Meme · 4 (min) · 98 → **100 (RV2-D4)** · recharge 2 | No pool | **DECIDED: change** | On cast, drain all AP from the caster and its active ally; enemy AP untouched | Small (one branch) |
| Script Loop (`script_loop`) | Common · Bot · 1 · 0 | No pool | **Superseded 2026-10-27 by RV2-D6** (Common ranged hit, Kitsauto). Was: PROPOSAL: implement, trimmed | If the target has 2+ General debuffs, add 1 turn to its shortest General debuff; RechargeTurns 2 (1-turn recharge) | Small (new opcode) |
| Viral Surge (`viral_surge`) | Mythic · Meme · 1 · 0 | No pool | **Superseded 2026-10-27 by RV2-D6** (Mythic AoE hit, no pool). Was: PROPOSAL: rewrite | Gain Surging (next hit +25%) and +1 to a random stat; 50% chance to gain +2 AP | None (data) |
| Wildcard Swap (`wildcard_swap`) | Common · Meme · 2 · 0 | No pool | **Superseded 2026-10-27 by RV2-D6** (Common melee hit, no pool). Was: PROPOSAL: rewrite | Lower one random foe stat by 1 and raise one random own stat by 1 | None (data) |
| Extraction Hit (`extraction_hit`) | Rare · Mined · passive | No pool (left Kodiax in the pool plan) | **Superseded 2026-10-27 by RV2-D6** (Rare ranged hit, Minefolk). Was: PROPOSAL: implement as written | First landed damaging hit each turn: Atk +1, passive cap +3; the first time Atk reaches +3, Speed +1 | Small (passive-by-id pattern) |
| Deflation Mark (`deflation_mark`) | Rare · Burned · 1 · 0 | No pool (left Cinislug in the pool plan) | PROPOSAL: implement as written. **Superseded 2026-10-27 by RV2-OQ8** (status economy backlog 6, plan C21) | Burned Tokens body: end-of-turn DoT on the marked foe heals the marker for 50% of the tick; keep Atk −1 | New hook |
| Hard Fork (`recoil_strike`) | Uncommon · Forked · 4 · 72 | Balloom, off-type only | PROPOSAL: keep as is | No recoil. The Forked profile asks for cleanup "without recoil stacking" | None |

### All-In: DECIDED, implementation spec (Codex)

> **Implemented 2026-10-25.** `DrainApEffect` has the `AllAllies` branch, the `all_in` row carries `DrainAP:10:100%:AllAllies:all_in` with `ResolveBeforeFirstHit`, and the asset, gameplay manifest, and server move tables are regenerated (CSV/asset parity: 0 diffs). Tests: four `AllIn_*` 2v2 tests in `ApCostLadderTests.cs` (slower ally fails for no AP and foes keep AP; faster and PRIOR allies resolve; a 0-AP ally move resolves; a miss still wipes). The optional AI penalty is not done.
>
> **Rarity and Candy (decided 2026-10-26, Cronus, later the same day).** All-In is now **Mythic** (it's the highest-damage move in the pool). It joins the rarity-weighted Candy Machine Known pool under the rule in [KNOWN_RARITY_WEIGHTS_v1.md](../Specs/Economy/KNOWN_RARITY_WEIGHTS_v1.md). It still stays out of species pools. This supersedes the Candy part of the note below.
>
> **Availability (decided 2026-10-26, Cronus; Candy part superseded by the note above, species-pool part reconfirmed 2026-10-27 in RV2-D4).** All-In stays out of every species pool until a Meme species exists, and out of the Candy Machine Known pool (`VendingConfigSO.knownPoolMoveIds`, today ten typeless baselines rolled 1-in-10) until rarity-weighted Known rolls are designed. Until then no player can obtain it.

**Decision.** On cast, All-In drains **all** AP from the caster **and** its active ally. Enemy AP is untouched. This is the full wipe, not the 2 AP partial.

**Today.**
- `Moves.csv` row `all_in`: Epic, Meme, DamagingMelee, power 98, APCost 4, RechargeTurns 2. (2026-10-27: the CSV now says Mythic; power goes to 100 per RV2-D4.)
- Tags `DMG|APMAN|SpendRemainingAp`. `UtilityEffects` and `ResolveUtilityTiming` are blank.
- `CombatResolver.cs:1740` pays the cost. Lines 1757–1761 then spend the remainder, so the caster is already at 0.
- RechargeTurns 2 is the one-turn lock. Test: `ApCostLadderTests.AllIn_SpendsRemainingApAndSkipsTheNextTurn` (`Assets/Scripts/Combat/Tests/ApCostLadderTests.cs:133`).

**Why it cancels a slower ally's move.** AP is checked again and paid when an action executes, not when it is queued.
- `ResolveMove` calls `EvaluateMoveSelection` (`CombatResolver.cs:1636`).
- That returns `InsufficientAP` when cost > current AP (`Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs:58-60`).
- The resolver then logs `LogNoApActionFailed` (`CombatResolver.cs:1641`, body at `:1907`), sets `hasActedThisTurn`, and returns before paying (`:1740`).

So a slower ally at 0 AP fails **any** move that costs 1 AP or more. Only 0-AP moves survive: `ap_boost`, `fuel_surge`, `crystal_focus`, `ap_reserve`. AP Reserve then banks 0. Swaps resolve earlier in the turn, so they are unaffected.

**Engine change.** In `Assets/Scripts/Combat/Runtime/Engine/UtilityEffectExecutor.cs`, `DrainApEffect` (lines 1041–1078), add a branch after the `AllEnemies` block (1053–1073) and before `ResolveUtilityTarget` (1075):

```csharp
if (effect != null && effect.targetOverride == MoveTargeting.AllAllies)
{
    TeamState allies = context?.sourceTeam;
    if (allies == null)
        return;
    List<ChainlingInstance> actives = allies.GetActiveChainlings();
    for (int i = 0; i < actives.Count; i++)
    {
        ChainlingInstance ally = actives[i];
        if (ally == null || !ally.isAlive)
            continue;
        int drained = _apService.Drain(ally, amount, turn, move.definitionId);
        LogDrain(source, ally, move, drained, turn);
    }
    return;
}
```

- **Return early, or the drain hits the enemy.** `ResolveUtilityTarget` (1214–1232) has no ally case and falls back to the move's target, which is the enemy. Authoring `DrainAP:…:AllAllies` without this branch would wipe the foe.
- **The caster is included on purpose.** It is already 0 after `SpendRemainingAp`, so the drain is a no-op that keeps the log honest.
- `context.sourceTeam` is filled by `ApplyDamagingMoveUtilityEffects` through `CreateUtilityContext` (`CombatResolver.cs:3593-3606`).
- `Drain` floors at 0 (`Assets/Scripts/Combat/Runtime/Engine/CombatApService.cs:101-115`). The amount 10 equals `apCap: 10` in `Assets/Data/Combat/Config/CombatResolverConfig_Default.asset`, so it wipes any bank.
- **Timing.** `ResolveBeforeFirstHit` runs at `CombatResolver.cs:2103-2104`, before the hit-chance roll at 2112, so the wipe fires even on a miss. Bounce targets are excluded at 2084–2088. All-In is single-target, so the effect runs once.
- No new effect id. `DrainAP` and `MoveTargeting.AllAllies` both exist. The importer already parses `AllAllies` for `DrainAP` (`Assets/Scripts/Combat/Editor/Importers/Combat2DataImporter.cs:1744-1756`).

**Data change.** Edit the `all_in` row in `Docs/Specs/Combat/Data/Moves.csv`:
- `UtilityEffects` = `DrainAP:10:100%:AllAllies:all_in`
- `ResolveUtilityTiming` = `ResolveBeforeFirstHit`
- `Description` = `Spends all your AP (min 4). On cast, your ally's AP also drops to 0. Can't use All-In again next turn.`
- Power, AP, recharge, rarity, type and tags stay as they are. `move_ap.ts` is unchanged at 4.

**Then:**
1. Run the Combat Data Importer.
2. Run the CSV/asset parity audit (`Assets/Scripts/Combat/Editor/Importers/CombatMovesCsvParityAuditor.cs` → `Docs/Combat/Audits/moves_csv_asset_parity.md`; expect 0 field diffs).
3. Re-export the gameplay manifest. `AuthoritativeGameplayManifestExporter.cs:373` writes the utility string.
4. Run `ManifestParityTests` (`Assets/Scripts/Editor/Tests/Combat/ManifestParityTests.cs`) and the Deno `move_ap_parity_test.ts`.

**Optional AI penalty.**
- `Assets/Scripts/Combat/Runtime/AI/UtilityStatusAI.cs` already prices `SpendRemainingAp` at the caster's current AP (`ResolveScoringCost`, line 154; used at 84).
- Add a score penalty for living active allies' `currentAP`, and a larger one when `queuedBySlot` (lines 23–62) holds an ally action that costs 1+ AP and that ally is slower.
- Leave the other AIs alone. Low priority while All-In is in no pool.

**Tests (6).** Add these to `ApCostLadderTests.cs`, next to the existing All-In tests at :133, :530 and :690.
1. A slower ally's queued 1+ AP move fails with the no-AP failure after All-In. The ally ends at 0 AP and is marked acted.
2. A faster ally in the normal block, and a PRIOR ally, both resolve normally. Only their leftover AP is wiped.
3. A slower ally's 0-AP move (`ap_boost`) still resolves after the wipe.
4. A forced miss on All-In still wipes the ally's AP (`ResolveBeforeFirstHit`).
5. Both foes' AP is unchanged.
6. With no ally (1v1), behavior is unchanged and the existing `AllIn_SpendsRemainingApAndSkipsTheNextTurn` still passes. The imported `all_in` asset carries `DrainAP`, `AllAllies`, amount 10, timing `ResolveBeforeFirstHit`.

**Interactions.**
- **Turn order** is swaps, then the PRIOR block, then normal, then capture (`CombatResolver.cs:984-1005`).
  - Ally PRIOR moves resolve before All-In and keep their effect. That covers the whole wall/barrier family, Rapid Strike, Blink Lunge, Bean Sip and Position Swap.
  - A PRIOR wall or barrier on the All-In user is the natural pairing.
- **A faster ally** has already paid and only loses its leftover bank.
- **Swaps.** A voluntary swap copies the outgoing AP to the incoming Chainling, and swaps resolve first. The incoming active is what gets wiped. Benched Chainlings are untouched.
- **Next turn.** Regen is +2 (`StatusProcessor.cs:457`), so the ally restarts at 2 and any saved bank is lost. AP gained after the wipe in the same turn still lands, for example Group Hug or Uplink.
- **Not a lock.** It only touches your own team, and RechargeTurns 2 blocks a back-to-back cast. It is an AP drawback, not HP, so it complies with SD-SHELF.
- **1v1** is unchanged. The drawback only exists in 2v2.
- **Rarity flag.** (2026-10-27: All-In is now Mythic at 100 per RV2-D4, so this flag is resolved.) Epic All-In at 98 power is above Legendary Hammer Sync at 80 (4 AP, ×1.2 with a buffed partner, so 96). The whole-bank spend, the ally wipe and the recharge are the price. Keep that in mind in the next rarity-rivals review.
- **Narration.** The ally's failure uses the generic no-AP message. The `LogDrain` line is the only All-In attribution. A clearer line is optional.
- **Open question: pool.** (Decided 2026-10-27, RV2-D4: no pool until a Meme Chainling is authored.) `all_in` is in no species pool. It is referenced only by `MoveDatabase.asset`, so the change reaches no one until it is pooled. Under the pool plan it could only join a Meme body (see "Meme reaches no one" above). No placement is proposed here.

### Script Loop: PROPOSAL, implement (trimmed)

- **Superseded 2026-10-27 by [RV2-D6](#new-move-designs-rv2-d6-proposal).** **Card.** "If target has 2+ debuffs extend all by 1 turn." Common, Bot, StatusUtility, 1 AP, SingleEnemy. Payload is blank.
- **Bot profile.** Automated pressure: AP denial, multi-hit attrition. Keywords: automation, AP denial, multi-thread, attrition. Statuses: BotSwarm, MEV Extracted, ThreadLock.
- **Bot pool today:**
  - Debuff Script (Common, 1 AP, Atk −1 and Def −1 as stages)
  - Bot Swarm (Epic, 2 AP, BotSwarm)
  - MEV Extract (Rare, 2 AP, MEVExtracted)
  - Automated Pressure (Rare passive, random foe stat −1 each end of turn)
  - Multi-Thread Shot (Uncommon, 2 AP, power 12 × 2–3, 10% +1 AP)
  - Automation Burst (Uncommon, 4 AP, power 38 AOE, 25% random stat)
  - Recursive Backup (Common, heal 20% below 50% HP)
  - Thread Lock (Legendary, 2 AP)
  - Self-Repair Protocol (Uncommon, heal 15%)
  - Blade Flurry (Common, power 12 × 3)
  - Fox Feint (Epic, dodge and counter once)
  - Packet Skim (Common, 1 AP, drain 1)
- **What's missing.** Bot applies debuffs but has nothing that amplifies or extends them. Script Loop would be distinct. It is the only debuff extender in the game; Node's Extend Protocol extends ally buffs.
- **Learned by.** No pool. The only Bot body is Kitsauto, a starter with a full five-move pool and Fox Feint (Epic) as its unique top. A Common is legal there as a non-signature slot, but placement is not proposed.
- **Rarity conflict as written.** Extending **all** debuffs at Common, recharge 0, would beat Epic Extend Protocol, which adds 1 turn to one ally buff at 1 AP with recharge 2. Trim it to one debuff.
- **Proposed effect.** Gate on `ResolveConditions` = `Target:DebuffCountAtLeast:2:None:MeleeAtk:MeleeAtk` (the same predicate as `bug_payoff` / `momentum_drill`). Add 1 turn to the target's shortest General **debuff**. `RechargeTurns` 2.
  - Common gated ≤ Epic ungated, so no conflict.
  - It only counts and extends debuff *statuses*. Confirm in a test that stage-only debuffs (Debuff Script) are not counted.
- **Engine (small):**
  1. Append `ExtendDebuff` at the **end** of `UtilityEffectType` (`Assets/Scripts/Combat/Runtime/Data/MoveEnums.cs:263-319`, after `BlockReflect`) so serialized ints stay stable.
  2. Add `StatusProcessor.TryExtendShortestDebuff`, mirroring `TryExtendShortestBuff` (`Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs:711-758`) with `def.isDebuff` and General origin, and no Cipher Lock gate.
  3. Add an executor case beside `ExtendBuff` (`UtilityEffectExecutor.cs:180-185`).
  4. Add the parse case in `Combat2DataImporter.cs` and the format case in `Assets/Scripts/Combat/Editor/Importers/CombatCsvRoundTrip.cs` (near 504). The manifest carries the string.
  5. Data: `UtilityEffects` `ExtendDebuff:script_loop`, plus `ResolveConditions` and RechargeTurns as above.
  6. Tests: gate fails at 1 debuff; extends the shortest; logs when there is none; recharge.

### Viral Surge: PROPOSAL, rewrite

- **Superseded 2026-10-27 by [RV2-D6](#new-move-designs-rv2-d6-proposal).** **Card.** "Randomly gain +2 AP or lose 1 AP; always gain +1 random stat." Mythic, Meme, StatusUtility, Self, 1 AP. Payload is blank.
- **Meme profile.** Universal wildcard: random, hype effects, all-in plays. Statuses: Staggered, Surging. Outside the chemistry pass.
- **Meme pool today:**
  - Jackpot Shot (Mythic, 2 AP, power 58, ×2 / ×1 / ×0.5)
  - All-In (Mythic, 98 → 100 per RV2-D4)
  - Lucky Scatter (Common, 3 AP, power 17 × 1–4, 25% random self buff per hit)
  - Double-or-Nothing (Mythic passive, end of turn 60% +1 AP / 40% −1 AP)
  - Meme Momentum (Mythic passive)
  - Hype Train (Legendary, power 52, riderless)
  - Dice Roll (Common, ally heal 20%)
  - Meme Magic (Uncommon, ally heal 20%)
  - Wildcard Swap (blank)
- **As written it duplicates other Meme moves.** The AP coin flip is Double-or-Nothing on an active. The random +1 is Lucky Scatter's rider. It also needs an exclusive either/or AP branch, which no opcode does; independent rolls give four outcomes.
- **Rarity conflict as written.** Net expected value is +0.5 AP plus one random stat for 1 AP. That is below Epic AP Boost (0 AP, +2 AP, recharge 3), so a Mythic would sit under an Epic.
- **Proposed effect.**
  - `StatusEffects` = `Surging:1:1.0:Self`
  - `UtilityEffects` = `RandomStageChange:1:1:100%:Self:6:viral_surge|GainAP:2:50%:Self:viral_surge_ap`
  - Card: "Gain Surging (next hit +25%) and +1 to a random stat; 50% chance to gain +2 AP."
- **Why this version.** It uses Meme's own Surging status, which no Meme move produces today. It sits next to Mythic Leverage Up (Atk +2, Def −1, Surging, 1 AP) rather than under an Epic. No self-damage.
- **Engine.** None. Every piece is authored elsewhere: Surging on Self (`risk_spike`), `RandomStageChange` on Self (`lucky_scatter`), chance-gated `GainAP` (`multi_thread_shot`).
- **Pool.** None. See "Meme reaches no one."

### Wildcard Swap: PROPOSAL, rewrite

- **Superseded 2026-10-27 by [RV2-D6](#new-move-designs-rv2-d6-proposal).** **Card.** "Randomly swap one of your stage changes with target." Common, Meme, StatusUtility, SingleEnemy, 2 AP. Payload is blank.
- **As written it is distinct** (nothing swaps stages), but it is a new hook. Stages owned by statuses revert on expiry (E-15). Swapping an owned stage between two Chainlings breaks that bookkeeping, so it needs ownership transfer rules, not just a new opcode.
- **Proposed effect.** `UtilityEffects` = `RandomStageChange:-1:-1:100%:SingleEnemy:-6:wildcard_swap_foe|RandomStageChange:1:1:100%:Self:6:wildcard_swap_self`. Card: "Lower one random foe stat by 1 and raise one random own stat by 1."
  - It reads as a stat "swap", keeps Meme's randomness, and Meme has no foe-facing debuff today.
  - Bot (Automated Pressure, Automation Burst) and Glitched (Bit Rot) already roll random foe stats. This version is two-sided, which keeps it Meme.
- **Rarity check.** Common, 2 AP, two random ±1 stages. That is below Common Debuff Script (1 AP, two chosen −1s) per AP, and far below Epic Pivot Line or Mythic Data Scramble. No conflict.
- **Engine.** None.
- **Pool.** None. See "Meme reaches no one."

### Extraction Hit: PROPOSAL, implement as written

- **Superseded 2026-10-27 by [RV2-D6](#new-move-designs-rv2-d6-proposal)** (an active ranged hit, so no passive-by-id work). **Card.** "Passive - hits can raise Atk; at Atk +3 also gain Speed." Rare, Mined, Passive. Payload is blank, and there is no `"extraction_hit"` literal in Runtime.
- **Mined profile.** Ramp attacker; crashes tanks. Keywords: physical ramp, extraction, scaling. Status: FOMO.
- **Mined pool today:**
  - Pickaxe Flurry (Common, 3 AP, power 14 × 2–4, Atk +1 per hit, cap +2)
  - Deep Dig (Uncommon, 4 AP, power 72)
  - Ore Strike (Rare, 2 AP, power 52)
  - Exploit Window (Rare, ExploitMark)
  - Refinery (Rare, Def +1, Yield)
  - Momentum Drill (Epic, 2 AP, power 54, ×1.25 vs debuffed)
  - Majority Pressure (Epic, AOE Speed −1)
  - Deep Reap (Legendary, 2 AP, power 58, 20% lifesteal)
  - Crystal Extraction (Common)
  - Ore Restoration (Uncommon)
- **Fit.** Ramp is the type's core, but only one Common move ramps today, and Mined has no working passive. A ramp passive is on-profile and distinct, because it rewards any hit, not one multi-hit move.
- **Proposed effect.** The first landed damaging hit each turn gives Atk +1, up to a passive cap of +3. The first time Atk reaches +3, Speed +1, once per battle. Numbers are tunable. "Can raise" did not name a chance, so once per turn keeps multi-hits in check.
- **Rarity check.** Rare passive ramp vs Uncommon Kindling (6% DoT mark) and Legendary Immutable Ledger or Conductive Counter. No conflict.
- **Engine (small, existing pattern).**
  - Add a `TryApplyExtractionHit` beside `TryApplyKindling` (`CombatResolver.cs:5550`, called at 2380). Use `HasEquippedPassive`, `MarkOncePerTurn` (as `shattered_armor` does at `CombatResolver.cs:4519`), and the normal stage write so Cipher Lock still blocks it.
  - Card text only in the CSV.
  - Tests: one raise per turn, cap +3, Speed once, Cipher Lock blocks.
- **Learn-pool check (hard rule).**
  - Kodiax (Uncommon body) **cannot** take it as-is. Its signature is Ore Strike (Rare), so a second Rare breaks "strictly highest". That is why the plan removed it.
  - Minefolk (Rare body, signature Deep Reap, Legendary) could legally hold it in a ≤Rare slot or the Rare/Epic slot, but the pool is full. No placement is proposed. (2026-10-27: RV2-D6 places the rebuilt hit in Minefolk, replacing refined_shot.)

### Deflation Mark (Burned Tokens): PROPOSAL, implement as written

> **Superseded 2026-10-27 (RV2-OQ8).** Cronus chose status economy backlog item 6 instead of this PROPOSAL: BurnedTokens heals its applier for the full Kindled tick on the marked foe and for no other DoT, and the Atk −1 becomes a stage BurnedTokens owns, so it ends when the status expires. See plan C21. The text below is kept for history.

- **Card.** "Apply Burned Tokens so enemy DoT heals you; lower Atk -1." Rare, Burned, StatusUtility, SingleEnemy, 1 AP. `StatusEffects` `BurnedTokens:2:1.0:` and `StageChanges` `MeleeAtk:-1:1.0:false`. Only the Atk −1 runs (E-13).
- **Burned profile.** DoT pressure; wins long attrition lanes. Keywords: DoT, burn, coating setups. Key statuses: **BurnedTokens**, FUD.
- **Burned pool today:**
  - Cinder Burst (Common, 3 AP, power 15 × 2–4, 20% Atk −1)
  - Hype Burst (Common)
  - Kindling (Uncommon passive, Kindled 6%)
  - Ember Shower (Uncommon, 4 AP, power 38 AOE)
  - Ash Barrier (Uncommon, Mid Barrier, heals 5%)
  - Scorch Shot (Rare, power 52)
  - Sear Field (Epic)
  - Flame Charge (Epic, power 52)
  - Finish Burn (Legendary, power 60, ×1.5 below 40%)
  - Ember Wall (Legendary)
- **Fit.** Burned Tokens is a named profile status with no producer that works. Burned has burn pressure but almost no payoff for its own DoT. Healing off the burn is a distinct attrition-sustain role and pairs with Kindling.
- **Proposed effect.** While a foe holds Burned Tokens (2 turns), each end-of-turn DoT tick on it heals the status source for 50% of the damage dealt. Keep Atk −1.
  - Set `BurnedTokens` `IsDebuff` = true in `Statuses.csv`, so cleanses and debuff counts see it.
  - Card: "Mark a foe for 2 turns: DoT it takes heals you for half. Lower its Atk −1."
- **Rarity check.** Kindled 6% gives a 3% MaxHP heal per tick, under Legendary Deep Reap's 20% lifesteal. No conflict.
- **Engine (new hook).**
  - Heal the source in `StatusProcessor.ApplyEndOfTurnDamage` (`Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs:34`; Kindled's tick calls it at 93).
  - `StatusInstance.sourceId` exists (`Assets/Scripts/Combat/Runtime/Data/StatusInstance.cs:33`). The processor needs a way to resolve that id to a living Chainling.
  - Tests: heal equals half the tick, no heal after expiry or source KO, cleanse removes it.
- **Cheaper fallback (PROPOSAL, data only).** Replace `BurnedTokens` with `HealSelfPerTargetDebuff:5:100%:deflation_mark`. It is less distinct, because it is Crystal Extraction's opcode without the cleanse.
- **Learn-pool check (hard rule).**
  - The only Burned body is Cinislug (Common). Its non-signature slots allow Common, plus one Common or Uncommon (Kindling). A Rare does not fit, which is why the plan removed it.
  - No Burned body can hold it today. Placement is an open question.

### Hard Fork (formerly Recoil Strike): PROPOSAL, keep as is

- **Card.** "Heavy contact hit; then remove one debuff from yourself." Uncommon, Forked, DamagingMelee, 4 AP, power 72. `Cleanse:1:100%:Self:hard_fork`, `AfterMoveComplete`. It works. HP recoil was shelved (SD-SHELF).
- **Forked profile.** "Infrastructure spreader. Chain splits propagate pressure or route a defensive cleanup **without recoil stacking**."
- **Forked pool today:**
  - Rapid Strike (Rare, 1 AP, power 26, PRIOR)
  - Fork Split (Legendary, 4 AP, power 56 AOE)
  - Chain Fork (Common, 2 AP, power 12 × 2–4)
  - Voltage Rush (Mythic)
  - Leverage Up (Mythic)
  - Pivot Line (Epic)
  - Conductive Counter (Legendary passive)
  - Charged Relay (Epic)
  - Surge Recovery (Uncommon)
- **Fit.** Hard Fork is Forked's only single-target heavy, and its self-cleanse is the profile's "defensive cleanup". It is distinct.
- **Optional recoil flavor (not recommended).** Add a self Def −1 stage, `MeleeDef:-1:1.0:true` as Key Rotation authors it. That is not HP and not a debuff status, so the Cleanse won't undo it. It would match Gas War's drawback, but the type profile explicitly avoids recoil.
- **Rarity.** All three Uncommon 4 AP power-72 heavies share a rarity: Hard Fork (cleanse), Deep Dig (none) and Gas War (+1 surcharge). Hard Fork is the best of the three, but that is not a cross-rarity conflict.
- **Learn-pool.** Off-type exception on Balloom only. The plan says "Hard Fork stays off-type only". No Forked body learns it.

### Rarity conflicts found

- Viral Surge **as written**: a Mythic under Epic AP Boost. The rewrite fixes it.
- Script Loop **as written**: a Common that would beat Epic Extend Protocol. The one-debuff trim with RechargeTurns 2 fixes it.
- All-In **today and after the change**: Epic power 98 is above Legendary Hammer Sync at 80. This is priced by the drawback, not fixed here. (2026-10-27: resolved by RV2-D4, Mythic at 100.)
- None of the proposals creates a new conflict.

### Stale master items (to refresh)

The rows above were not rewritten. Line numbers are current, after the two-line pointer insert; the pre-insert number is in brackets. Values are from `Moves.csv` on 2026-10-22, re-verified on 2026-10-27; rows that changed since are marked 2026-10-27.

| Where | Master says | Current value |
|---|---|---|
| L25 [L23] rule; L272 [L270] E-17 | Ash Guard, Compound Guard, Ice Wall and Blockade use `hitsRemaining == -1` (unlimited) | Eight-move `BlockWindow` family. Walls block melee, barriers block ranged. 1 hit, 2 turns, PRIOR, RechargeTurns 2 (1-turn recharge), one block per Chainling. Renamed Ash Barrier, Compound Barrier, Lattice Barrier, Buffer Barrier (`barrier_wall`). |
| L96 [L94] E-16 | Ice Wall uses the unlimited budget | Mid Wall `BlockWindow:40%:Melee`, 2 AP, +1 AP to the holder if faster (once) |
| L168 [L166] MV-blockade | Common, 3 AP, 25% for two turns, unlimited hits | Uncommon, 3 AP, Greater Wall `BlockWindow:60%:Melee`, 1 hit, PRIOR |
| Missing | No Armor row | `guard_posture` tag `ARMOR`, key `armor_guard_posture`, 25% for 1 hit or 2 turns, stacks with a block. Flat Armor 12/16 is only a proposal (`Design/ARMOR_MECHANIC_V1_ANALYSIS.md`). |
| Missing | No AP-denial rows | Chained Memory Leak is a true lock. V3 proposals: Memory Leak recharge, Transaction Tax to `DrainAP:1`, no drain cap (`Design/AP_DENIAL_ENDGAME_ANALYSIS.md`, `Design/COMBAT_ISSUES_DECISION_BRIEF_V3.md`) |
| Missing | No typeless row | Typeless rule decided but not built; V3 reports `ResolveAttackType` still uses the attacker's type |
| L165 [L163] | ap_drain Common | Uncommon |
| L170 [L168] | network_sync Common | Epic (Node) |
| L174 [L172] | viral_surge Common | Mythic, 1 AP, empty card today. RV2-D6 (2026-10-27): Meme Mythic ranged AoE 54/3. |
| L175 [L173] | wildcard_swap 1 AP | 2 AP, Common, empty card today. RV2-D6 (2026-10-27): Meme Common melee hit 33/2. |
| L190 [L188] | jackpot_shot power 64 | Mythic, power 58 |
| L192 [L190] | lucky_scatter Rare, power 18 | Common, power 17, 3 AP |
| L159 [L157] | shard_scatter power 18 | Legendary, power 22, 4 AP |
| L197 [L195] | ap_siphon power 56, drain doesn't run | Rare, power 54, `DrainAP:1:50%` authored |
| L199 [L197] | momentum_drill power 64, no +25% | Epic, power 54, ×1.25 vs debuffed authored |
| L203 [L201] | interest_strike Rare, no AP grant | Epic, conditional `GainAP` authored |
| L204 [L202] | rallying_slam Rare, power 64, no AP grant | Epic, power 52, conditional `GainAP` authored |
| L205 [L203] | pickaxe_flurry power 16, no Atk raise | Common, power 14, 3 AP, Atk +1 per hit, cap +2. RV2-D1 (2026-10-27): 12, Atk +1 once per use. |
| L208 [L206] | glitch_feedback cleanse doesn't run | `Cleanse:1` authored |
| L154–156 [L152–154] | chain_seal, key_rotation, zip_step: Evasion half doesn't run | `ChangeStage:Evasion` authored on all three |
| L142–148 [L140–146] | Accuracy/Evasion rows "empty payload", Work = data | `ChangeStage:Accuracy` / `Evasion` authored; Work should be `none` |
| L261 [L259] BAL-EPIC | bulwark_blow is the only Epic damage move (index 45) | bulwark_blow power 50, 3 AP. 2026-10-27: eight Epic damaging moves (All-In went Mythic): rallying_slam, phantom_hack, flame_charge, momentum_drill, interest_strike, bug_payoff, crystal_bash, bulwark_blow. |
| L3 header; Counts block L58–85 [L56–83] | Dated 2026-10-19 | Counts recounted on 2026-10-27 (L58–74); header date still 2026-10-19 because the rows above were not rewritten |

## Rarity V2 decisions (2026-10-27)

Decided by Cronus on 2026-10-27. Evidence: [RARITY_POWER_AUDIT_V2.md](Design/RARITY_POWER_AUDIT_V2.md) (`Design/rarity_power_v2_check.py`, 105 PASS / 0 FAIL) and the decisions check `Design/rarity_v2_decisions_check.py` (55 PASS / 0 FAIL on the 2026-10-27 snapshot, re-run after Cronus answered the open questions). Implementation probes and the item 3/6/7/8 analysis: `Design/rarity_v2_impl_check.py` (20 PASS / 0 FAIL, 39 required probes PENDING), see the [Codex implementation plan](#codex-implementation-plan-2026-10-27). Run both from the repo root, for example `python Docs/Combat/Design/rarity_v2_decisions_check.py`. Status economy context: [STATUS_ECONOMY_AND_PRODUCER_GAPS_V2.md](Design/STATUS_ECONOMY_AND_PRODUCER_GAPS_V2.md); V1 history: [RARITY_POWER_AUDIT_V1.md](Design/RARITY_POWER_AUDIT_V1.md).

**Status.** Every row here is a decision for implementation. Nothing is implemented. Each row is `approved proposal` until it lands, then follows the How to use rules. Where a row says PROPOSAL, the number or placement is a design draft that the decision asked for. Cronus has not signed off on it.

**Rules used.** These are the same hard constraints as the 2026-10-22 section:
- The learn-pool rules come from `C:\Users\mando\.cursor\plans\learn_pool_rarity_6d7ff36f.plan.md`.
- POOL-COMMON: 4–5 moves, a Common damaging move, and every InitialMove kept.
- No self-damage.
- Typed moves beat typeless.
- V2 bands, in eff per AP: C 13–18.25, U 18.25–22, R 22–25.5, E 25.5–28.25, L 28.25–30.75, M 30.75–35.
- Typed C/U/R hits of 2+ AP stay below the next tier's V2 median (C < 17.18, R < 23.06). 1-AP hits are exempt (F-E04).
- Commons KO in ≤ 4.55 casts.
- The 3HKO line is power 46 at 124 HP (3.20 casts).

**Landing steps shared by every data row** (the same chain as the All-In spec above):
1. Edit `Docs/Specs/Combat/Data/Moves.csv` or `SpeciesMovePools.csv`.
2. Run the Combat Data Importer.
3. Run the CSV/asset parity audit and expect 0 diffs.
4. Re-export `backend/Chainbound.BattleService/manifests/gameplay-manifest.json`.
5. Regenerate the server tables in both copies (`Supabase/functions/_shared/` and `Supabase/supabase/functions/_shared/`): `move_ap.ts`, `stamp_rules.generated.ts`, `ownership_card_catalog.generated.ts`.
6. Run `ManifestParityTests`, the Deno `move_ap_parity_test.ts`, `rarity_power_v2_check.py` and `rarity_v2_decisions_check.py`.

### Decisions

| ID | Decision | Target files | Acceptance check |
|---|---|---|---|
| RV2-D1 | **Adopt the V2 low-tier trims exactly** ([V2 §3](Design/RARITY_POWER_AUDIT_V2.md#3-the-trim-set-v2-and-before--v1--v2-tiers)). Rares: ore_strike, stake_strike and partition_shot 52→47; solid_strike and frost_shot 52→46; scorch_shot 52→46 with Def −1 25%→10%; seam_cut stays 46 with ×1.25→×1.15 when faster. Commons/Uncommons: pickaxe_flurry 14→12 with Atk +1 once per use; frost_shards 12→11 once per target; zipped_strikes 18→17 with self Speed +1 20% once per use; stone_barrage 14→13 once per target; compression_burst 20→18; refined_volley 22→18; baseline_barrage AP 2→3; civet_beam Speed −1 100%→75%; refined_striker 42→40. phantom_hack keeps 52 and goes to Def −1 50% with no Speed. High tiers keep their power. | `Moves.csv` rows: pickaxe_flurry L136, frost_shards L114, zipped_strikes L155, stone_barrage L85, compression_burst L154, refined_volley L19, baseline_barrage L9, civet_beam L205, refined_striker L12, ore_strike L131, stake_strike L143, partition_shot L179, solid_strike L82, frost_shot L112, scorch_shot L99, seam_cut L207, phantom_hack L96. Then the shared landing steps. `Move_*.asset` files regenerate. | `rarity_power_v2_check.py` passes with every row in its V2 `V2` dict matching the CSV. Every typed Common 2+ AP hit is ≤ 4.55 casts. Every typed Rare 2-AP hit is ≤ 3.20 casts (3HKO). Parity audit: 0 diffs. |
| RV2-D2 | **hammer_sync and cryo_ray: 4 AP → 3 AP at power 80.** This gives the starters a slight edge. fork_split and shard_scatter stay at 4 AP. To keep cryo_ray (eff 23.63) ahead of every Rare on eff per AP: **rapid_strike 26→24** (25.33→23.38) and **lean_hit 26→25** (24.13→23.20). These are the only two Rares that out-price cryo_ray. Both are 1-AP, stay in the Rare band, and stay above Uncommon. Both keep the F-E04 1-AP exemption, so the 3HKO line does not move. All seven 2-AP Rares already price under cryo_ray after D1 (seam_cut 22.67 is the highest). Duel limit: see RV2-OQ6. | `Moves.csv` hammer_sync L198, cryo_ray L200, rapid_strike L117, lean_hit L153. `move_ap.ts` (both copies): hammer_sync L107 and cryo_ray L59 → 3; fork_split L93 and shard_scatter L183 unchanged. `stamp_rules.generated.ts` L188, L236. `ApCostLadderTests.cs` L494–495 → `"3"`. Legacy seed `Combat2DataImporter.cs:577-590` still says cryo_ray Rare/110/2 AP; align it or delete it. | decisions check 1.01–1.09 pass: no Rare out-prices cryo_ray or hammer_sync at 3 AP; rapid_strike and lean_hit are in the Rare band; cryo_ray wins ≥ 99% of duels against both. `ApCostLadderTests` and `move_ap_parity_test.ts` pass. |
| RV2-D3 | **volatile_shot unchanged.** Uncommon Gas, 72, 4 AP, +1 AP self-surcharge. It works as intended ([V2 §5](Design/RARITY_POWER_AUDIT_V2.md#5-volatile_shot-leave-it)). | none | `Moves.csv` row unchanged; V2 H01–H03 still pass. |
| RV2-D4 | **All-In: Mythic, power 100.** It stays in no species pool until a Meme Chainling exists. The live CSV is already Mythic at 98, so only the power changes. 98→100 crosses no KO breakpoint (2-cast KO 90.8% at both; 2.04 casts). The Candy Known-pool part is unchanged from the 2026-10-26 note above. | `Moves.csv` all_in L191 (Power 100). `stamp_rules.generated.ts` L137 (98→100). `ownership_card_catalog.generated.ts` L1170–1173 (both copies). `gameplay-manifest.json` L399–411 still says rarity 3 / power 98 and needs a re-export. `ApCostLadderTests.cs` L466 (`all_in` Mythic) and the asset-count block L553–558, whose L556 (Epic 31) and L558 (Mythic 10) are wrong; assets are 30 / 11 (plan task C01). | decisions check 2.01–2.02 pass. Manifest `all_in` is rarity 5 with power 100. `ApCostLadderTests` passes with corrected counts. No `SpeciesMovePools.csv` row names `all_in`. |
| RV2-D5 | **Learn weights: soft curve `[1000, 625, 375, 163, 66.1, 17.7]` (C→M).** It keeps rewarding players who level by battling. The floor fix is below. | `ProgressionConfig_Default.asset` L38–44; `ProgressionConfigSO.cs` defaults L15–21; `ChainlingProgressionPoolResolver.cs` L147–158 (comment only); `BalanceBoardValidator.cs` `ValidateProgression` L75–76; `ChainlingProgressionGrantTests.cs` L11–59; `SpeciesMovePools.csv` header L3; `Docs/Specs/Combat/CHAINLING_PROGRESSION_GRANTS.md:21`. `BalanceConfigHashUtility.cs:102` hashes the weights, so a server config sync is needed. | decisions check 5.01–5.06 pass: strict tier order in every pool at stars 0–4 and at 5 stars; max Mythic share < min Legendary share < min Epic share; Mythic signature weight 142 (425 at 5 stars). The rewritten grant test passes. The validator rejects a non-decreasing curve. |
| RV2-D6 | **Build the five empty moves and pool them. Do not exclude them from Candy.** See the five rows below. Each fills a gap in its type and has no same-type twin at a similar shape and power. This supersedes the 2026-10-22 PROPOSALs for Script Loop, Viral Surge, Wildcard Swap and Extraction Hit, and the `deprecated` status of MV-status_resistance. | See [New move designs](#new-move-designs-rv2-d6-proposal) | decisions check 3.01–3.09 and 4.01–4.04 pass. Once landed, the five 3.00 "empty today" checks and V2 I01–I05 (five empty moves) flip by design; update them to expect 0. |
| RV2-D7 | **Balloom's signature becomes gas_cloud** (Epic Gas, AoE Acc −1 and Eva −1). fuel_surge leaves Balloom's pool and becomes Candy-only. This reverses the old plan note "Gas Cloud leaves learn list". Remove the stale "Flagship All-In" design note. Kreechank's chaos_strike is decided in RV2-D8. | `SpeciesMovePools.csv` L22: `gas_cloud\|volatile_shot\|gas_bump\|slipstream\|baseline_slam`, flagship `gas_cloud`, initial `gas_bump`. `Balloom.asset`: flagshipMove L38 → gas_cloud, isSignature entry L46 → gas_cloud, designNotes L91–93 (delete "Flagship All-In"). Also refresh "Flagship All-In" in `Design/RARITY_POWER_AUDIT_V1.md:49,135` and `Design/RARITY_POWER_AUDIT_V2.md:29,250` as history notes. | decisions check 4.01 (Balloom legal: E signature over U/C/C/C) and 5.06 (gas_cloud weight 1304, 1.54% per draw, 1 in 325 folios) pass. V2 F-B04 flips (no "Flagship All-In" in `Balloom.asset`). Parity audit: 0 diffs. |
| RV2-D8 | **Kreechank's signature becomes bug_payoff** (Epic Glitched melee 52/2, ×1.5 when the target has 2+ debuffs; it pairs with Kreechank's own defense_corrupt). chaos_strike (Mythic) leaves Kreechank's pool and becomes Candy-only. Kreechank now starts with baseline_striker (Common) instead of its signature. Decided 2026-10-27 (RV2-OQ1, option a). With RV2-D7, no species keeps a Mythic signature. | `SpeciesMovePools.csv` L8 → `kreechank,bug_payoff\|error_correction\|defense_corrupt\|bug_fix\|baseline_striker,,bug_payoff,baseline_striker,`. `Kreechank.asset` flagshipMove L36, initialMoves L38, isSignature entry L40–44 regenerate with Import Species Pools. No `Moves.csv` change (bug_payoff L171, baseline_striker L2). Plan C18. | decisions check 4.01-kreechank (E signature over U/C/C/C, initial baseline_striker), 4.05 and 5.07 (bug_payoff weight 1304, 1.540% per draw, 1 in 325 folios) pass. Impl T14 ×2. V2 F-B02 and F-B03 and `stack_2v2_sim.py:173` flip by design. |
| RV2-D9 | **Kitsauto: waive P-SCRIPT-POOL; debuff_script → refined_striker.** Decided 2026-10-27 (RV2-OQ9). With C08a (multi_thread_shot 12→15) this is fix G+E: race index 0.88 → 1.00 (sim 0.997), head-to-head 80% vs Validape and 36% vs Gilarime, mean 58%. debuff_script leaves every pool and becomes Candy-only. P-SCRIPT-POOL is waived for this swap only. The status economy doc still states it (L225, and backlog 1's test clause "Kitsauto membership is unchanged" at L274); that doc is not edited here, so read those lines as superseded by this row. Final pool: fox_feint*(E), blade_flurry (C, initial), multi_thread_shot (U, 15), refined_striker (U, 40 after RV2-D1), script_loop (C). | `SpeciesMovePools.csv` L7; `ApCostLadderTests.cs` L518–520 and the GUID block L565–569; `Kitsauto.asset` regenerates. Plan C08b. | decisions check 4.01-kitsauto and 4.03 pass; impl E04 and E05 pass; T13 (required). `status_economy_v2_check.py` P-SCRIPT-POOL and POOL-01 flip by design: rerun, do not edit. |
| RV2-D10 | **status_resistance stays Rare at 50%; the passive cleanse takes the debuff with the longest remaining duration first.** Decided 2026-10-27 (RV2-OQ10). | `StatusProcessor.Cleanse` L889–908 (passive path), EOT passive pass `CombatResolver` L509. Plan C13. | C13 unit tests. |
| RV2-D11 | **Every other default accepted (2026-10-27):** RV2-OQ2 wait for a Meme body; RV2-OQ3 accept the packet_skim loss; RV2-OQ4 the Candy-only list is OK; RV2-OQ5 Hopoch; RV2-OQ6 accept the duel gap, tempo stays out of scope; RV2-OQ7 1000 scale in config; RV2-OQ8 status economy backlog 6; RV2-OQ11 playtest first, no change; SE-Q1–SE-Q10 at their defaults. | See [Decisions recorded 2026-10-27](#decisions-recorded-2026-10-27). Plan C18–C24. | Per task. |

**RV2-D5 floor fix (exact implementation).** The bug is the curve scale, not `Max(1, …)`. At the old fractional scale, 8 × 0.06 and 8 × 0.14 both round to 0 or 1 and floor to 1, which ties Mythic with Legendary. At the 1000 scale the smallest product is 8 × 17.7 = 141.6 → 142, so the floor never binds and every tier keeps its own integer weight. The largest product is 24 × 1000 = 24 000, so nothing overflows. The preview uses ratios and is unaffected.
1. `ProgressionConfig_Default.asset` L39–44 and `ProgressionConfigSO.DefaultMoveLearnRarityWeights` (L15–21): `1000f, 625f, 375f, 163f, 66.1f, 17.7f`. `NormalizeFloatArray` only floors at 0, so it keeps these values.
2. `ChainlingProgressionPoolResolver.cs` L154–157: the formula stays. Replace the comment:
   ```csharp
   if (authoredWeight > 0 && rarityWeight > 0f)
   {
       // Learn rarity weights are authored on a 1000 scale (ProgressionConfigSO), so the smallest
       // product is 8 x 17.7 = 142 and tiers never tie. Max(1, ...) is only a guard; the validator
       // rejects a curve that would let it bind.
       weight = Mathf.Max(1, Mathf.RoundToInt(authoredWeight * rarityWeight));
   }
   ```
3. `BalanceBoardValidator.ValidateProgression`, after L76:
   ```csharp
   else
   {
       float[] w = c.moveLearnRarityWeights;
       for (int i = 1; i < w.Length; i++)
           if (!(w[i] < w[i - 1]))
               Issue(report, ref issues, path, $"moveLearnRarityWeights not strictly decreasing at {(RarityTier)i}");
       // The smallest authored weight (signature 8) must not round to the Max(1) floor or tie the next tier.
       if (Mathf.RoundToInt(SpeciesProgressionPoolWeights.Signature * w[5]) < 100)
           Issue(report, ref issues, path, "moveLearnRarityWeights Mythic x signature weight < 100: tiers can tie at the floor");
   }
   ```
4. `ChainlingProgressionGrantTests` L11–59: rename to `MythicSignature_KeepsOwnWeight_AndUsesStarFiveWeight`. Use the soft curve. Assert a Mythic signature of 142 before five stars and 425 at five stars, a Common of 23 000, and a Legendary signature (529) above the Mythic one. Keep the early-path assertions, rescaled.
5. `SpeciesMovePools.csv` header L3: replace "floors a positive result at 1" with "uses the 1000-scale learn curve, so every tier keeps a distinct weight". `CHAINLING_PROGRESSION_GRANTS.md:21`: same sentence.

Per-draw signature odds (soft curve, from the check). The gate is 20% for a next-star folio and 50% for five-star mastery:

| Species | Signature (tier) | Per draw, stars 0–4 | Folios per signature | Per draw, 5 stars | Folios per signature |
|---|---|---|---|---|---|
| cinislug, keyper, rattlestake | L | 0.630% | 1 in 793 | 1.867% | 1 in 107 |
| validape | hammer_sync (L) | 0.794% | 1 in 630 | 2.342% | 1 in 85 |
| gilarime | cryo_ray (L) | 0.761% | 1 in 657 | 2.247% | 1 in 89 |
| blockwyrm / hopoch | L | 1.05% / 1.07% | 1 in 475 / 467 | 3.09% / 3.14% | 1 in 65 / 64 |
| balloom, kreechank | gas_cloud / bug_payoff (E) | 1.540% | 1 in 325 | 4.482% | 1 in 45 |
| kodiax | ore_strike (R) | 3.473% | 1 in 144 | 9.743% | 1 in 21 |

The check prints the full table for all 18 species. After RV2-D7 and RV2-D8 no species has a Mythic signature, so the Mythic signature weight (142, or 425 at 5 stars) applies to no pool and the 5.05 Mythic lines pass trivially. Kitsauto's fox_feint (starter, Epic) is 1.715% per draw (1 in 292) with refined_striker in the pool.

### New move designs (RV2-D6, PROPOSAL)

All five ids, display names and tiers are kept. The numbers are priced with the V2 model. The check asserts each row. "Gap" means no same-type move of the same category and targeting is within ±15% power.

| ID | Design (one line) | Pools | Gap filled / not a twin of | V2 price | Target rows | Acceptance check |
|---|---|---|---|---|---|---|
| MV-extraction_hit | Mined **Rare ranged hit**, 2 AP, power 46, acc 95. On hit, 15% chance self RangedAtk +1, cap +2: `ChangeStage:RangedAtk:1:15%:Self:2:false:extraction_hit`, `AfterMoveComplete`. Category DamagingRanged, Projectile, Tags `DMG`. Replaces the passive card. | **Minefolk**, replacing `refined_shot` (typeless U, same role). Pool: deep_reap*(L), extraction_hit (R), exploit_window (R), baseline_shot (C, initial), pickaxe_flurry (C). | Mined has no ranged single hit below Legendary deep_reap. ore_strike (R) is melee 47. It matches Minefolk's RangedAtk 74. | eff 22.79 (R band, < 23.06 ceiling, < cryo_ray 23.63); 3.20 casts (keeps 3HKO) | `Moves.csv` L127; `SpeciesMovePools.csv` L19; `Minefolk.asset` pool entries; `Move_extraction_hit.asset` | Hit lands for 46 power; the stage roll fires at most once per cast and stops at +2; Cipher Lock blocks it. Checks 3.01, 3.03, 3.06, 4.01. |
| MV-script_loop | Bot **Common ranged hit**, 2 AP, power 34, acc 95. ×1.15 if the target has 1+ debuff: `ConditionalDamageConditions` `Target:DebuffCountAtLeast:1:None:RangedAtk:RangedAtk`, max ×1.15. Tags `DMG\|TRIG`. Drops the debuff-extend card. ExtendDebuff is no longer needed. | **Kitsauto**, replacing `packet_skim`. After RV2-D9, debuff_script also leaves for refined_striker (P-SCRIPT-POOL waived). Final pool: fox_feint*(E), blade_flurry (C, initial), multi_thread_shot (U, 15 after C08a), refined_striker (U), script_loop (C). | Bot has no Common single-target ranged hit. blade_flurry is melee 12×3, so ranged avoids a same-power melee twin. It pays off Bot's debuffs (debuff_script itself becomes Candy-only under RV2-D9). | eff 16.81 (C band, < U median 17.18); 4.28 casts | `Moves.csv` L163; `SpeciesMovePools.csv` L7; `Kitsauto.asset` | ×1.15 applies with exactly 1 debuff and not with 0; stage-only debuffs do not count unless the predicate counts them (confirm, as with momentum_drill). Checks 3.01, 3.02, 3.05, 4.01, 4.03 (debuff_script leaves, RV2-D9). |
| MV-status_resistance | Typeless **Rare passive**. At end of turn, 50% chance to cleanse 1 General debuff from self: `Cleanse:1:50%:Self:status_resistance`, TriggerCondition `EndOfTurn`, Tags `PAS\|TRIG`. Un-retire it. | **Hopoch**, replacing `stake_heal` (stake_heal stays on Cofi). Pool: yield_spike*(L), patience_passive (R), stake_strike (R, initial), status_resistance (R), baseline_striker (C). | No passive cleanses today. Cleanse exists only on eight actives (cleanse, purge_protocol, recoil_strike, crystal_extraction, ore_restoration, glitch_feedback, bug_fix, error_correction). It fits Hopoch's patient Staked body. | rider value 7.15, inside the typeless Rare passive range 1.49–18.60 | `Moves.csv` L52; `SpeciesMovePools.csv` L18; `Hopoch.asset` | The cleanse runs in the EOT passive pass (EOT-ORDER), removes at most 1 General debuff, never chemistry statuses or stages, and does nothing at 0 debuffs. Checks 3.07, 3.08, 4.01. |
| MV-viral_surge | Meme **Mythic ranged AoE**, 3 AP, power 54, acc 95, AllEnemies. Each foe hit has a 25% chance to lose a random stat: `RandomStageChange:-1:-1:25%:SingleEnemy:-6:viral_surge`, `AfterEachConfirmedHit` (the automation_burst pattern). Tags `DMG\|AOE`. | **None** until a Meme body exists (same rule as All-In). Candy-eligible. | Meme has no AoE. jackpot_shot is single-target ranged. | eff 31.69 (M band, above the Legendary band) | `Moves.csv` L188 | Both foes take damage; each rolls its own stage; the check keeps it out of every pool. Checks 3.01, 3.04, 4.04. |
| MV-wildcard_swap | Meme **Common melee hit**, 2 AP, power 33, acc 95. On hit, 15% chance to swap tempo: target Speed −1 and self Speed +1 (`StageChanges` `Speed:-1:0.15:false\|Speed:1:0.15:true`, `MoveEffectsOncePerTarget` true). Tags `DMG`. | **None** until a Meme body exists. Candy-eligible. | Meme has no Common melee hit. lucky_scatter is ranged. | eff 16.96 (C band, < 17.18); 4.50 casts | `Moves.csv` L192 | Each half rolls once per cast; the hit is 33 power. Checks 3.01, 3.02, 3.05. |

Consequences:
- `packet_skim` and `refined_shot` leave every pool and become Candy-only. This also applies to `fuel_surge` (RV2-D7), `chaos_strike` (RV2-D8) and `debuff_script` (RV2-D9). `refined_striker` (Kitsauto) and `bug_payoff` (Kreechank) join pools, so they leave the Candy list.
- The status economy doc lists Packet Skim as Bot's working AP denial ([§h](Design/STATUS_ECONOMY_AND_PRODUCER_GAPS_V2.md#h-what-works-what-doesnt-what-could-be-better)), so that loss was RV2-OQ3. Cronus accepted it on 2026-10-27.
- The pricing model treats `RandomStageChange` and `Cleanse` at a flat value whatever the chance. That is why wildcard_swap uses deterministic Speed stages, not random ones.

### Mythic and Legendary signatures (verified 2026-10-27)

Sources:
- `SpeciesMovePools.csv` `FlagshipMove`.
- `Assets/Data/Combat/ChainlingSpecies/<Species>.asset` `flagshipMove` and `isSignature`, with body `rarity` at the line shown.
- Move tier from `Moves.csv`.

| Signature | Tier | Species | Body tier (asset line) |
|---|---|---|---|
| fuel_surge → **gas_cloud (Epic) per RV2-D7** | Mythic | Balloom (`Balloom.asset` flagshipMove L38, isSignature L46, initial gas_bump L40) | Common (L89) |
| chaos_strike → **bug_payoff (Epic) per RV2-D8** | Mythic | Kreechank (`Kreechank.asset` flagshipMove L36, initialMoves L38 = chaos_strike → baseline_striker, isSignature L44) | Common (L87) |
| hammer_sync | Legendary | Validape (starter) | Common (L88) |
| cryo_ray | Legendary | Gilarime (starter) | Common (L88) |
| ember_wall | Legendary | Cinislug | Common (L87) |
| ap_reserve | Legendary | Rattlestake | Common (L88) |
| memory_leak | Legendary | Keyper | Common (L88) |
| fork_split | Legendary | Forkrook | Uncommon (L88) |
| streamlined_flow | Legendary | Humpacked | Uncommon (L88) |
| field_split | Legendary | Marrowhead | Uncommon (L88) |
| yield_spike | Legendary | Hopoch | Rare (L89) |
| deep_reap | Legendary | Minefolk | Rare (L88) |
| immutable_ledger | Legendary | Blockwyrm | Legendary (L87) |

Both are true: Balloom's signature is `fuel_surge` (Mythic, `Move_fuel_surge.asset:20`), and Kreechank's is `chaos_strike` (Mythic). Both are Common bodies. Kreechank also starts with its signature. The other signatures are Epic or lower: fox_feint (Kitsauto), bean_sip (Cofi), transaction_tax (Deghoul), shard_partition (Crackett), and ore_strike (Kodiax, Rare). Ghost has no flagship. Both are decided: once RV2-D7 and RV2-D8 land, Balloom has gas_cloud and Kreechank has bug_payoff (both Epic), Kreechank starts with baseline_striker, and no Common body keeps a Mythic signature.

### Readiness review (2026-10-27, re-run after the Codex plan below)

**Fixed in place in the first edit** (line numbers above are unchanged):
- The header now points here.
- All-In "Epic · 98" in the verdict table, the Meme pool list, the rarity flag and the rarity conflicts now says "Mythic, 100 (RV2-D4)". The live CSV is already Mythic at 98.
- The 2026-10-26 Availability note is marked superseded where it conflicts with the Candy note above it.
- E-19 rows MV-script_loop, MV-viral_surge, MV-wildcard_swap, MV-extraction_hit and MV-status_resistance now point to RV2-D6. MV-all_in points to RV2-D4.
- The four 2026-10-22 PROPOSAL sections and their verdict rows are marked superseded by RV2-D6.

**Fixed in this edit (docs only):** the Counts block (L58–72) is recounted from the tables; the [Stale master items](#stale-master-items-to-refresh) table is re-verified against `Moves.csv` and four rows are refreshed (BAL-EPIC, pickaxe_flurry, viral_surge, wildcard_swap); RV2-D4's test line numbers are corrected.

**Recorded after Cronus's answers (2026-10-27, docs only):** RV2-OQ9 decided as RV2-D9 (P-SCRIPT-POOL waived; C08b is a normal task); RV2-OQ1 decided as RV2-D8 (plan C18); RV2-OQ10 as RV2-D10; the other RV2 and SE defaults as RV2-D11 and the [decisions table](#decisions-recorded-2026-10-27); new plan tasks C18–C24 for the defaults that imply work; E-13, E-11, NP-glitchedmind and NP-unsealed moved to approved proposal and the Counts block was recounted; the Deflation Mark PROPOSAL is marked superseded. `rarity_v2_decisions_check.py` and `rarity_v2_impl_check.py` were updated to match (T13 required, probes T14–T20 added).

**Former blockers, now planned:**

| # | Blocker | Status | Plan task |
|---|---|---|---|
| 1 | `ApCostLadderTests.cs` asset-count block expects Epic 31 / Mythic 10; assets are 30 / 11. The CSV block (L458–464) is already right. The two wrong lines are **L556 and L558**, not L544. | Planned | C01 |
| 2 | `gameplay-manifest.json` is stale: all_in (rarity, power, apCost) = (3, 98, 4); hammer_sync and cryo_ray apCost 4. | Planned, last step | C17 |
| 3 | Vending and stamp odds still 45/30/17.5/5/2/0.5. Target 64/25/9/1.7/0.28/0.02. Devnet RollOdds PDAs already hold the target ppm (deploy matched the local .so at 7:59 PM CT on 2026-10-27); only the Known `pool_hash` is missing. | Planned | C09, C16 (Cronus) |
| 4 | Stale master items table. | Done in this edit | — |
| 5 | Legacy starter seeds in `Combat2DataImporter.cs` can overwrite `Moves.csv` values (cryo_ray Rare / 110 / 2 AP at L577–590). They are reachable editor buttons, not dead code. | Planned | C02 |

**Verdict: ready for implementation (re-run 2026-10-27 after Cronus's answers).** No open decision is left. Cronus decided RV2-OQ9 (waive P-SCRIPT-POOL, RV2-D9) and accepted every other default on 2026-10-27 (RV2-D8, RV2-D10, RV2-D11 and the [decisions table](#decisions-recorded-2026-10-27)). The only remaining item is RV2-OQ11 (Gilarime vs Validape), which needs a playtest and changes nothing until then. C08b is a normal task now. Every task below has a required acceptance probe in `Design/rarity_v2_impl_check.py`, section A (`T01`–`T20`, 39 probes; T13 is no longer conditional). Today all 39 are PENDING and the analysis checks are 20 PASS / 0 FAIL. The 10 table rows still marked awaiting decision (E-28, BAL-EPIC, DEC-S1–S5, DEC-PACK, DEC-CD, DEC-AI) are older backlog calls outside this plan; no task depends on them.

**Not blockers, but check during landing:**
- gas_cloud's row is AllEnemies with `ChangeStage …:SingleEnemy` overrides. That is the automation_burst convention (per-target), so the acceptance test should confirm both foes get both stages.
- Checks that assert today's data and flip by design when this lands: `rarity_power_v2_check.py` F-B02, F-B03 (Kreechank starts with chaos_strike, RV2-D8), F-B04, F-J06 and the Balloom share lines (L643–660), the C/U/R rows of its trim tables, and I01–I05; `rarity_v2_decisions_check.py` 3.00 and 4.x (they read the current CSV plus the proposed swaps). Re-baseline them in the landing PR. `stack_2v2_sim.py:173` (Kreechank kit). `status_economy_v2_check.py` POOL-01, the P-SCRIPT-POOL claim (waived by RV2-D9) and the SE PROPOSAL claims that C19–C24 land, and `Docs/Combat/no_effect_moves_check.py` should be rerun, not edited.
- `STATUS_ECONOMY_AND_PRODUCER_GAPS_V2.md` L225 and backlog 1's test clause at L274 ("Kitsauto membership is unchanged (P-SCRIPT-POOL, POOL-01)") still describe P-SCRIPT-POOL. RV2-D9 waives it for the refined_striker swap; that doc is not edited. If backlog 1 (the debuff_script / bot_swarm inversion fix) is built later, drop that clause from its test, because debuff_script will no longer be in any pool.

### Codex implementation plan (2026-10-27)

**Scope.** Docs and analysis are done; Codex implements. Do the tasks in this order: C01–C14, then C18–C24, then C15, C16 and C17 (the manifest re-export stays last). Line numbers are from the `sync/local-20261020` working tree on 2026-10-27; re-locate by the quoted text if they have moved. Keep CRLF. Do not touch `Docs/GameTheory/`. Do not sign anything with a wallet. After each task, run its probe: `python Docs/Combat/Design/rarity_v2_impl_check.py` (from the repo root) and confirm the task's `T` line flips from PENDING to IMPLEMENTED. The file must still end at `0 FAIL`.

**Source of truth.** `Docs/Specs/Combat/Data/Moves.csv` and `SpeciesMovePools.csv` are the only authored source. Assets are generated with the Combat Data Importer (`Tools/Chainbound/Combat/Data Importer`): **Import Moves (CSV)** (`ImportMovesFromCSV`, L1456), then **Import Species Pools (CSV)** (`ImportSpeciesPoolsFromCSV`, L2601), or **Import All From Data** (`ImportAllFromData`, L2780). Then run **Audit Moves CSV vs Assets** and expect 0 diffs. Server tables come from `CombatServerTablesExporter.cs` and the manifest from `AuthoritativeGameplayManifestExporter.cs` (writes `backend/Chainbound.BattleService/manifests/gameplay-manifest.json`, L25–26).

| # | Task | Exact files and lines | Target | Acceptance |
|---|---|---|---|---|
| C01 | Fix the ApCostLadderTests rarity counts (item 1). Independent of RV2. | `Assets/Scripts/Combat/Tests/ApCostLadderTests.cs` L556 `Assert.AreEqual(31, assetCounts[(int)RarityTier.Epic]);`, L558 `Assert.AreEqual(10, …Mythic]);` | L556 → `30`, L558 → `11`. Leave L458–464 (already 62/43/43/30/21/11) and L466 (`all_in` Mythic). | T01 IMPLEMENTED; `ApCostLadderTests` green. |
| C02 | Make the CSV the only source (item 5). Delete the legacy seed buttons and methods, which hard-code moves and pools that disagree with the CSV. | `Assets/Scripts/Combat/Editor/Importers/Combat2DataImporter.cs`: buttons L251 "Generate Starter Species", L256 "Generate Starter Stamped moves (4 each)", L265 "Import Species Move Pools (Spec 06)"; methods `GenerateStarterSpecies` L398, `GenerateStarterStampedMovesAndAssign` L485–~812 (cryo_ray seed L577–590), `AssignStarterMoves` L814, `ImportSpeciesMovePools` L868 (txt Spec 06) and `StarterIds` L857 if unused after. | Methods and buttons removed (or, if Cronus wants them kept, guarded by a `DisplayDialog` that says they overwrite CSV values). | T02 IMPLEMENTED; project compiles; Import All From Data + audit: 0 diffs. |
| C03 | RV2-D1 trims. | `Moves.csv` rows listed in RV2-D1 (L9, L12, L19, L82, L85, L96, L99, L112, L114, L131, L136, L143, L153–155, L179, L205, L207). Values: RV2-D1 row and V2 §3. | 17 rows match V2. | T03 IMPLEMENTED (lists the rows that still differ); `rarity_power_v2_check.py` passes. |
| C04 | RV2-D2 AP and Rare trims. | `Moves.csv` hammer_sync L198 and cryo_ray L200 APCost 3; rapid_strike L117 Power 24; lean_hit L153 Power 25. `move_ap.ts` both copies: cryo_ray L59 and hammer_sync L107 → 3. `stamp_rules.generated.ts` L188, L236 (regenerate). `ApCostLadderTests.cs` L494–495 `"4"` → `"3"`. | as stated | T04 ×3 IMPLEMENTED; `ApCostLadderTests`, `move_ap_parity_test.ts`. |
| C05 | RV2-D4 All-In power. | `Moves.csv` all_in L191 Power 100; `stamp_rules.generated.ts` L137; `ownership_card_catalog.generated.ts` L1170–1173 (both copies, regenerate). | 100 | T05 IMPLEMENTED. |
| C06 | RV2-D5 soft curve and floor fix. | `ProgressionConfig_Default.asset` L39–44; `ProgressionConfigSO.cs` L15–21; resolver comment L154–157; validator after L76; `ChainlingProgressionGrantTests` L11–59; `SpeciesMovePools.csv` L3; `CHAINLING_PROGRESSION_GRANTS.md:21`. See the RV2-D5 floor fix above. | `1000, 625, 375, 163, 66.1, 17.7` | T06 IMPLEMENTED; `ChainlingProgressionGrantTests`. Config hash changes (`BalanceConfigHashUtility.cs:102`): sync the server config. |
| C07 | RV2-D6 five moves and three pool swaps. | `Moves.csv` extraction_hit L127, script_loop L163, status_resistance L52, viral_surge L188, wildcard_swap L192 (rows in [New move designs](#new-move-designs-rv2-d6-proposal)). `SpeciesMovePools.csv` Kitsauto L7 (packet_skim → script_loop), Hopoch L18 (stake_heal → status_resistance), Minefolk L19 (refined_shot → extraction_hit). `ApCostLadderTests.cs` L518–520 learnable `{ "multi_thread_shot", "script_loop", "debuff_script" }` (C08b then swaps debuff_script); L478 keeps packet_skim Common; L565–569 GUID check: `Move_packet_skim.asset` → `Move_script_loop.asset`. | as designed | T07 ×8 IMPLEMENTED; decisions check 3.x/4.x; re-baseline the flipping checks. |
| C08a | Kitsauto pricing fix (item 7). | `Moves.csv` multi_thread_shot Power 12 → 15 (eff 17.08 is below its own Uncommon band; 15 gives 20.40, inside 18.25–22). Regenerate `stamp_rules` / catalog. | 15 | Impl check E (fix E legal); T13 together with C08b. |
| C08b | Kitsauto parity fix (RV2-D9, decided 2026-10-27: P-SCRIPT-POOL waived for this swap). Do it after C07 and C08a. | `SpeciesMovePools.csv` L7 learnable `multi_thread_shot\|script_loop\|debuff_script` (after C07) → `multi_thread_shot\|script_loop\|refined_striker` (refined_striker is typeless U 42/2, 40 after RV2-D1); exclusive `fox_feint\|blade_flurry` and initial blade_flurry unchanged. `ApCostLadderTests.cs` L518–520 → `{ "multi_thread_shot", "script_loop", "refined_striker" }`; in the GUID block (L565–569) also assert that `Move_refined_striker.asset`'s guid is in `Kitsauto.asset` and `Move_debuff_script.asset`'s is not. Run **Import Species Pools (CSV)** so `Kitsauto.asset` regenerates; audit 0 diffs. | Pool fox_feint*(E), blade_flurry (C, initial), multi_thread_shot (U, 15), refined_striker (U), script_loop (C) | T13 IMPLEMENTED (required); impl E04 and E05 (race index 1.00, sim 0.997; head-to-head mean 58%, inside 35–65%); decisions 4.01-kitsauto and 4.03; `ApCostLadderTests` green. |
| C09 | Roll odds 64/25/9/1.7/0.28/0.02 (item 3). | `VendingConfigSO.cs` L28 (comment), L31 and L47 (`45f, 30f, 17.5f, 5f, 2f, 0.5f`); `VendingConfig_Default.asset` L17–22; `ModifierBalanceOverlaySO.cs` L37 and L134; `vending_config.ts` L11 (both `_shared` copies); `ownership_spine.ts` L1057–1069 cut-offs `4500/7500/9200/9700/9900` → `6400/8900/9800/9970/9998` (both copies); `DevCandyMachineInventory.cs` `FormatOdds` L264–273 `0.#` → `0.##` (else 0.28 shows 0.3 and 0.02 shows 0); `ProgressionConfig` is not involved. `BalanceConfigHashUtility.cs:114` hashes the vending curve: sync the server config. | `64f, 25f, 9f, 1.7f, 0.28f, 0.02f`; basis points 6400/2500/900/170/28/2 (float32 RoundToInt is exact) | T09 ×7 IMPLEMENTED; `DevCandyMachineInventoryTests`, `StampModifierPipelineTests`, `ownership_spine_test.ts`. This also removes a pre-existing drift: the old spine cut-offs were 45/30/17/5/2/1, not the config curve. |
| C10 | Candy-only list derived, not hand-kept (item 6). | `CombatServerTablesExporter.cs` `BuildKnownPools` L183: Known pool = obtainable moves (not `BOSS_ONLY`, not `NO_CANDY`) that are in no `SpeciesMovePools.csv` row and are no signature. | 135 moves after C07, C08b and C18 (C 34, U 27, R 30, E 23, L 10, M 11), stubs 0. C08b trades refined_striker (out of the list) for debuff_script (in); C18 trades bug_payoff (out) for chaos_strike (in), so the total stays 135. | T10 IMPLEMENTED; list equals impl check section D; `known_pool_parity_test.ts`. |
| C11 | Exporter emits the Known pool hash. | `CombatServerTablesExporter.cs` writes `poolHash` into `known_pool.generated.ts` (both copies). | 32-byte hex, the value `roll.cjs set-odds --pool-hash` takes | T11 IMPLEMENTED. |
| C12 | RV2-D7 Balloom. | `SpeciesMovePools.csv` L22; `Balloom.asset` L38, L46, L91–93; history notes in `RARITY_POWER_AUDIT_V1.md:49,135`, `RARITY_POWER_AUDIT_V2.md:29,250`. | flagship gas_cloud | T08 ×2 IMPLEMENTED. |
| C13 | status_resistance tuning (item 8). | Runtime cleanse for passives: pick the debuff with the **longest remaining duration** (not newest-first as `StatusProcessor.Cleanse` L889–908 does), keep 50%. It must run in the EOT passive pass (`CombatResolver` L509), which is before `StatusProcessor.ProcessEndOfTurn` L522, so it can cleanse Kindled before its 6% tick. Keep it before patience_passive in slot order (sim: after-patience loses 0.9 pts). | 50%, longest-remaining first | Unit test: 0 debuffs → no-op; stages and chemistry statuses untouched; Kindled cleansed before the tick. |
| C14 | Refresh the stale VRF docs (item 4). | `Docs/Specs/Economy/KNOWN_RARITY_WEIGHTS_v1.md` L170 cites the old bytecode sha `ef089a72…`; the program was rebuilt at 7:50 PM CT on 2026-10-27 (HEAD commits 423417a0 / fdf9f88d) and deployed at 7:59 PM CT. `Docs/Specs/Solana/MAINNET_VRF_READINESS_PLAN.md` L179 still says "not deployed yet". | cite the new build; mark odds as set on devnet | doc review |
| C18 | RV2-D8 Kreechank signature bug_payoff (RV2-OQ1). | `SpeciesMovePools.csv` L8 `kreechank,chaos_strike\|error_correction\|defense_corrupt\|bug_fix\|baseline_striker,,chaos_strike,chaos_strike,` → `kreechank,bug_payoff\|error_correction\|defense_corrupt\|bug_fix\|baseline_striker,,bug_payoff,baseline_striker,`. No `Moves.csv` edit (bug_payoff L171, baseline_striker L2 exist). Run **Import Species Pools (CSV)** so `Kreechank.asset` regenerates: flagshipMove L36 → bug_payoff's guid, initialMoves L38 → baseline_striker, the isSignature entry L40–44 → bug_payoff; audit 0 diffs. Tests: add an EditMode assertion (next to the Kitsauto block in `ApCostLadderTests`, or a new `SpeciesSignatureTierTests`) that no Common body's `FlagshipMove` is Mythic and that Kreechank's initial move is baseline_striker. Re-baseline `rarity_power_v2_check.py` F-B02 / F-B03 and `stack_2v2_sim.py:173`. Server tables: `CombatServerTablesExporter` re-export (C10/C11 pick up chaos_strike in the Known pool). | flagship bug_payoff, initial baseline_striker | T14 ×2 IMPLEMENTED; decisions 4.01-kreechank, 4.05, 5.07; the new test is green. |
| C19 | HODLed (SE-Q1 yes, SE-Q2 no; status economy backlog 5; E-11). | `StatusProcessor.cs` L242–260: delete the extra Def write block (comment L242–243); keep the +1 per end step ramp and its revert on expiry. `StatusId.cs` L50 comment and `Statuses.csv` L36 `EffectSummary`: drop "Immune to stat drops". `Moves.csv` yield_spike L145 `StatusEffects` `HODLed:2:1.0:Self`, and the card text names it. No pool edit. | two end steps peak at Def +2; no immunity | T15 IMPLEMENTED; test `YieldSpike_HODLedPeaksAtPlus2_AndReverts` (a drop still applies during the status); `rarity_power_v2_check.py`: yield_spike stays in the Legendary band. |
| C20 | crash_routine GlitchedMind rider (SE-Q7 default; backlog 4; NP-glitchedmind). | `Moves.csv` crash_routine L172 `StatusEffects` `GlitchedMind:2:1.0:` (keeps MeleeAtk −1); card text names the mis-act. No pool edit (Candy-only). | GlitchedMind 2 turns | T16 IMPLEMENTED; test `CrashRoutine_AppliesGlitchedMind_NotASkip`; crash_routine stays in the Legendary band. |
| C21 | BurnedTokens body (RV2-OQ8, SE-Q9; backlog 6; E-13). Supersedes the 2026-10-22 Deflation Mark PROPOSAL. | Engine: in `StatusProcessor.cs` where the Kindled end-of-turn tick runs (L91–93, `ApplyEndOfTurnDamage` L34), if the ticking unit has BurnedTokens, heal the unit that applied it by the full Kindled tick (no heal if that unit is KO'd); no other DoT heals. Data: `Moves.csv` deflation_mark L98 removes `StageChanges` `MeleeAtk:-1:1.0:false`; `Statuses.csv` L43 BurnedTokens gets `StageEffects` MeleeAtk −1 (same format as the other owned-stage rows) and a matching `EffectSummary`; `StatusId.cs` L62 comment. Move stays out of Cinislug (POOL-03). | Kindled tick heals 100% to the applier; Atk −1 lasts as long as the status | T17 IMPLEMENTED; test `BurnedTokens_HealsKindledTickOnly`: a 7 HP Kindled tick on 124 HP heals the applier 7, a Rugged tick heals 0, and the Atk stage is gone when BurnedTokens expires. |
| C22 | "Rest of this turn" statuses last two turns (SE-Q8; backlogs 2 and 9). | `Moves.csv` majority_pressure L129 `StatusEffects` `FiftyOnePercentAttacked:2:1.0:` and `BaseType` Mined → Block (no pool holds it; P-FIFTY-POOL); sear_field L100 `SearField:2:1.0:`; both card texts say two turns. `Statuses.csv` L37 FiftyOnePercentAttacked and L57 SearField `Duration` 1 → 2, and drop L37's "for the rest of this turn". | duration 2 | T18 IMPLEMENTED; tests `MajorityPressure_IsBlock_AndSpeedReachesNextQueue` and `SearField_AttackDropReachesNextQueue`; both moves stay in band. |
| C23 | Shattered's Def drop ends (SE-Q3; backlog 12). | `ChemistryResolver.cs` L485–495: replace the permanent `defender.SetStage(CoreStat.MeleeDef, oldDef + shatteredDefenseStages)` with a Def −1 stage owned for 2 turns (the owned-stage mechanism statuses use); keep the 8% chip and the TIME-10 timing. | Def −1 for 2 turns | T19 IMPLEMENTED; test `Shattered_DefenseDropEndsAfterTwoTurns` (the triggering hit still uses the lowered Def; the chip still cannot KO). |
| C24 | Text, catalog and the Thread Lock guard (SE-Q4, SE-Q5, SE-Q7; backlogs 10 and 11). | `StatusId.cs` L52 MEVExtracted "Steal 1 AP per turn" → "Drain 1 AP per turn (the attacker gains none)"; L54 Overleveraged comment marked deprecated. `Statuses.csv` L39 Overleveraged `DisplayName` gets `[Deprecated]` (as Relay L54 does) and L53 Unsealed `EffectSummary` says deprecated, no producer. Rekt L32, Offline L33 and Relay L54 are already deprecated. New EditMode test `NoLearnPoolContainsThreadLock`: no `SpeciesMovePools.csv` learnable or exclusive list names `thread_lock`. SE-Q6 and SE-Q10 need no work. | as stated | T20 ×2 IMPLEMENTED; the INV-07 set is unchanged; the new test is green. |
| C15 | Re-run every check and test (list below). | — | all green | — |
| C16 | **Cronus runs this himself (devnet, signs with the program authority).** Do not automate. After C11 emits the hash: | `node tools/vrf-efficacy/roll.cjs set-odds --keypair <program-authority keypair path> --kind known --odds ultra --pool-hash <hex> --dry-run`, then the same without `--dry-run`; then both for `--kind stamp`; then `node tools/vrf-efficacy/roll.cjs show-odds`. | `odds_version` 2; ppm 640000/250000/90000/17000/2800/200 | `show-odds` output pasted into the PR. No Squads mode exists, so this is a single-signer step. |
| C17 | **Last step: re-export the manifest.** | Run `AuthoritativeGameplayManifestExporter` → `backend/Chainbound.BattleService/manifests/gameplay-manifest.json`. | all_in rarity 5, power 100; hammer_sync and cryo_ray apCost 3 | T12 IMPLEMENTED; `ManifestParityTests`, `ManifestEncounterAuthorityTests`. |

**Tests to run headless (C15 and after C17).**
- Unity EditMode, batchmode (`Unity -batchmode -nographics -projectPath . -runTests -testPlatform EditMode -testFilter <name>`): `ApCostLadderTests`, `LeverBoardSystemTests`, `ManifestParityTests`, `DevCandyMachineInventoryTests`, `StampModifierPipelineTests`, `ChainlingProgressionGrantTests`, `WalletSignInFlowTests`.
- Deno, in each `_shared` copy: `deno test move_ap_parity_test.ts ownership_spine_test.ts known_pool_parity_test.ts`.
- .NET: `dotnet test backend/Chainbound.BattleService.Tests` (`ManifestEncounterAuthorityTests`).
- Python, from the repo root: `rarity_v2_impl_check.py` (all 39 probes IMPLEMENTED, T13 included), `rarity_v2_decisions_check.py`, `rarity_power_v2_check.py`, `status_economy_v2_check.py`, `Docs/Combat/no_effect_moves_check.py`.

### Analysis results behind the plan (2026-10-27)

All numbers are from `Design/rarity_v2_impl_check.py` (stdlib; status-aware 2v2 engine, 1,500 battles a cell, seed 20261027). Baseline on the snapshot: decisions check 52 PASS / 0 FAIL, V2 check 105 / 0, status check 91 / 0, impl check 19 PASS / 0 FAIL with 30 PENDING probes. Re-run after Cronus's answers (2026-10-27): decisions 55 / 0, V2 105 / 0, impl 20 PASS / 0 FAIL with 39 required probes PENDING.

**Roll odds (item 3).** 64 + 25 + 9 + 1.7 + 0.28 + 0.02 = 100. Basis points 6400/2500/900/170/28/2, cumulative 6400/8900/9800/9970/9998/10000, which equals the on-chain cumulative ppm ÷ 100. In plain English: 1 roll in 40 is Legendary or better before this change, and 1 in 333 after; Mythic goes from 1 in 200 to 1 in 5,000.

**Candy-only (item 6).** Rule: a move is Candy-only if it can be obtained (no `BOSS_ONLY`, no `NO_CANDY`), sits in no learn pool, and is no signature. After RV2-D6–D9 that is 135 moves (C 34, U 27, R 30, E 23, L 10, M 11); the impl check prints the full list by tier. It includes packet_skim, refined_shot, fuel_surge, debuff_script, chaos_strike, all_in, viral_surge and wildcard_swap. It excludes stake_heal (Cofi keeps it), script_loop, extraction_hit, status_resistance, gas_cloud, refined_striker and bug_payoff.

**Starter parity (item 7).** Race index = turns a starter pair survives a neutral Uncommon pair ÷ turns it needs to KO two neutral 124-HP dummies; higher is better, and it does not depend on AI choices.

| Starter | Tier-sum | Race index | Head-to-head mean* |
|---|---|---|---|
| Validape | 7 | 1.64 | 12% |
| Gilarime | 7 | 1.76 | 86% |
| Kitsauto | 4 | 0.88 | 52% |

*Head-to-head swings with the AI policy, and support moves (hub_heal, pack_rally, ice_wall, chilling_retort, uplink) are not modelled, so Validape and Gilarime are undervalued there. Use the race index for the verdict.

Kitsauto falls short: half the race index, no Rare+ hit, an Epic utility signature against two Legendary 80-power signatures, and the smallest body (HP 139). Fixes tried, race index and head-to-head vs Validape / Gilarime:
- script_loop 34→40: illegal (breaks the Common ceiling 17.18).
- multi_thread_shot 12→15: 0.88, no change in fights, but it is a pricing bug fix (C08a).
- script_loop or multi_thread_shot → refined_striker: 0.84.
- **debuff_script → refined_striker: 1.00; 80% / 36%; mean 58%** (C08b, best legal pool fix). Cronus waived P-SCRIPT-POOL for it on 2026-10-27 (RV2-D9).
- Body HP 139→152, MDef 54→58, RDef 49→56 on top: 1.09; 85% / 39%.
- Without the pool swap, 15-power multi_thread_shot plus that body: 0.97, but still 5% vs Gilarime.
No legal single move closes the full race gap to ~1.7; closing it would need a body change or a damaging signature.

**status_resistance on Hopoch (item 8).** Hopoch pair (yield_spike, stake_strike, patience_passive + a fifth slot) against debuff-heavy mirrors:
- vs control and stage-only kits: +0.0% (Cleanse removes General statuses only, never stages).
- vs status-rider kits (CipherLocked, FUD, ExploitMark, MEVExtracted, Kindled): +2.7% mean, about 1.1 cleanses a battle.
- stake_heal in the same slot: −19.8% (a heal turn loses the damage race).
- Rare passives in the same slot: sustain_regen +1.3%, deep_sustain +3.3%. status_resistance sits inside that range, so **Rare at 50% fits**.
- Variants: longest-remaining first is equal at 50% and wastes fewer cleanses; 75% gives +3.3% (top of Rare), 100% gives +4.0% (too strong for Rare); after patience_passive gives +1.5%.
- Where it runs: EOT passives fire at `CombatResolver` L509 (all actives first, in slot order), before `StatusProcessor.ProcessEndOfTurn` L522, where the Kindled tick runs. So it can clear Kindled before the tick. Pending FrozenAssets / ThreadLock are not cleansable at EOT, and CipherLocked blocks patience_passive's positive stage, so clearing it first matters.

**Status questions in plain English (item 9).** Cronus accepted every default below on 2026-10-27.
- SE-Q1: HODLed should give at most +2 Def over two turns, not +3. Default: yes, delete the extra write.
- SE-Q2: HODLed does not also block stat drops. Default: no immunity.
- SE-Q3: Shattered's Def −1 wears off after two turns instead of sticking forever. Default: owned 2-turn stage.
- SE-Q4: MEV takes AP away from the target; the attacker does not gain it. Default: yes.
- SE-Q5: Thread Lock stays a Candy-only move. Default: yes.
- SE-Q6: No Yield move goes back on a learn pool. Default: no.
- SE-Q7: Retire the four statuses nothing produces (Rekt, Offline, Relay, Overleveraged). Default: yes.
- SE-Q8: "Rest of this turn" statuses simply last two turns. Default: duration 2.
- SE-Q9: Burned Tokens heals only from the Kindled tick. Default: yes.
- SE-Q10: The big hitters keep no extra status. Default: yes.

### Decisions recorded 2026-10-27

Cronus answered on 2026-10-27 at 9:12 PM CT: "Swap debuff_script for refined_striker on Kitsauto, and go with every other default." Every question below is decided on that date. Status economy backlog items 1, 3, 7 and 8 have no question dependency and stay PROPOSALs outside this plan.

| ID | Question | Decision (2026-10-27) | Plan task |
|---|---|---|---|
| RV2-OQ1 | Kreechank: Common body with a Mythic signature (chaos_strike) that it also starts with. | Option (a): signature `bug_payoff` (Epic); chaos_strike becomes Candy-only; initial move baseline_striker (RV2-D8). | C18 |
| RV2-OQ2 | Meme moves (all_in, viral_surge, wildcard_swap): off-type pool exception, or wait for a Meme body? | Wait. No pool until a Meme body exists. | none |
| RV2-OQ3 | Kitsauto loses packet_skim (Bot's working AP denial). | Accept. | none (C07 as planned) |
| RV2-OQ4 | fuel_surge, packet_skim and refined_shot become Candy-only. | Yes. With RV2-D8/D9, chaos_strike and debuff_script join them. | C10 |
| RV2-OQ5 | status_resistance on Hopoch or Minefolk? | Hopoch (replacing stake_heal). | C07 |
| RV2-OQ6 | Duel gap: cryo_ray at 3 AP loses ~92% of one-move duels to 2-AP Rares. | Accept: starters win on eff per AP and against 1-AP and 3-AP Rares. Tempo stays out of scope. | none |
| RV2-OQ7 | Curve at the 1000 scale in config, or fractions times `LearnWeightScale`? | 1000 scale in config. | C06 |
| RV2-OQ8 | E-13 / Deflation Mark: status economy backlog 6 or the 2026-10-22 PROPOSAL? | Status economy backlog 6 (Kindled-only heal; Atk −1 owned by the status). The PROPOSAL is superseded. | C21 |
| RV2-OQ9 | Kitsauto parity: waive P-SCRIPT-POOL and swap, change the body, or accept the gap? | **Waive P-SCRIPT-POOL for this swap:** debuff_script → refined_striker, plus multi_thread_shot 15 (RV2-D9). Body unchanged. | C08a, C08b |
| RV2-OQ10 | status_resistance: 50% with longest-remaining first, or 75%? | 50%, longest-remaining first (RV2-D10). | C13 |
| RV2-OQ11 | Gilarime wins 77% of head-to-heads with Validape in the sim (supports not modelled). | Playtest first; no change. **Still open as a playtest item**; it blocks nothing. | none (playtest) |
| SE-Q1 | Delete HODLed's extra Def write so two turns peak at +2? ([status economy §i](Design/STATUS_ECONOMY_AND_PRODUCER_GAPS_V2.md#i-questions-only-cronus-can-answer)) | Yes. | C19 |
| SE-Q2 | Add stat-drop immunity to HODLed? | No. Remove the immunity text. | C19 |
| SE-Q3 | Shattered's Def −1: permanent chip, or an owned 2-turn stage? | Owned 2-turn stage; keep the 8% chip and the TIME-10 timing. | C23 |
| SE-Q4 | MEV stays a drain (the spender gains 0 AP)? | Yes; fix the enum comment. | C24 |
| SE-Q5 | Thread Lock stays out of learn pools? | Yes; add the guard test. | C24 |
| SE-Q6 | Put a Yield move back on a learn pool? | No. | none |
| SE-Q7 | Deprecate Rekt, Offline, Relay and Overleveraged? | Yes. Overleveraged and Unsealed get deprecation text; GlitchedMind gets crash_routine as its producer (backlog 4). | C20, C24 |
| SE-Q8 | "Rest of this turn" statuses: duration 2, or a turn-start pending queue? | Duration 2 (majority_pressure, sear_field). | C22 |
| SE-Q9 | BurnedTokens heals only the Kindled tick? | Yes. | C21 |
| SE-Q10 | Leave bulwark_blow, the 4 AP heavies, combustive_shift, glitch_barrage and all_in without a new status? | Yes. | none |
