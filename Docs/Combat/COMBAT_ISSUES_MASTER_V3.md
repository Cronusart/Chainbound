# Combat Issues Master V3: Implementation Plan (AP Race, Anti-Stall Guardrails, Drain Archetypes, Heavy Payoffs)

**Status (final decisions pass, 2026-11-01 7:51 PM CT): Ready for implementation in the order WP0a, WP0b, WP1, WP2, WP3a, WP4, WP6, WP7. The only remaining blockers (section 9, class (a)) are the code reads done at the start of each WP and one small item for Cronus: the outcome when a mutation changes a Chainling's type and makes an equipped move ineligible (WP8 track 3; a PROPOSAL default is recorded and the recheck itself is decided). WP8 is fully decided in shape and waits only on SR-WP8 for its proposed numbers; WP3b waits on SR-D16; WP5 is parked; D-20, D-25 and D-32 are held and D-26 is N/A. Tier-weighted Candy settlement (`KNOWN_RARITY_WEIGHTS_v1`) is a separate step outside this master.** **Fifth follow-up, Decided (Cronus, 2026-11-01 7:51 PM CT):** (1) DUR's percent bonus uses the RAW (pre-taper) base HP, matching the r40 model and the WP0b acceptance numbers (WP0b item 2; resolved, no longer blocking); (2) the free HP-pick respec is dropped from D-01 / WP0b (rejected: the game is not live, so no players have HP picks); (3) for now entanglement happens only upon encounter, so the Chainling's loadout is determined at that moment: the type check runs when the loadout is first formed and there is no existing loadout to invalidate (this replaces the earlier unequip-and-flag PROPOSAL for the entanglement case); a future "entangler" item may allow entangling an existing Chainling, and if it ships, entangling requires all moves (the whole loadout) to be unequipped first, or happens automatically if no moves are bound to the Chainling (future, out of scope). The mutation case keeps its decided recheck; its outcome stays PROPOSAL (WP8 track 3). **Earlier status (readiness pass, 2026-11-01 7:40 PM CT, history):** two items needed Cronus (the DUR base, and the type-change outcome); the fifth follow-up resolves the first and narrows the second to the mutation case. **Fourth WP8 follow-up, Decided (Cronus, t120u, 2026-11-01 7:40 PM CT):** (1) every 0-cost move (the gated `lossless_spark`, `trickle_charge`, `backtrace`, `crystal_focus` and the ungated `ap_boost`, `fuel_surge`, `ap_reserve`) ignores AP denial: Taxed and other AP-cost increases never raise its cost and drains never stop it, so a Chainling at 0 AP that is drained further can still use it; (2) Candy rarity is real: every tier, Legendary included, is weighted by the Ultra curve (64 / 25 / 9 / 1.7 / 0.28 / 0.02%), and the earlier "rarity is only a label / Candy is uniform" reading is withdrawn (today's Candy path is still uniform; building tier-weighted settlement is a separate step, see the WP8 track 3 dependency note); (3) Guard A's name is final: Double-Spend Guard (`double_spend_guard`); (4) the game is not live, so there are no stored player loadouts to audit or migrate; equipped moves are rechecked on client and server whenever entanglement or mutation changes a Chainling's type; (5) no fallback levers for Lossless Spark or Trickle Charge: SR-WP8 measures and reports them and does not gate them; (6) Lossless Spark keeps melee contact and 95 accuracy. **Earlier status (history): Decided (2026-11-01, Cronus) except where marked; D-16 pending sim; WP8 drafted 2026-11-01 as PROPOSAL (new 1 AP moves, tank-shredder, two drain guards, Rest extra benefit, `OnTargeted` hook) and pending SR-WP8; second WP8 follow-up recorded 2026-11-01 (Double-Spend Guard stays passive; Memory Leak landing rule; Rest cleanse includes chemistry debuffs; walls reduce `core_drill`; Uncommon 1 AP moves stay at power 19 for now; all new moves and passives Candy-only); WP8 zero-AP payoffs designed 2026-11-01 and picked by Cronus in the third follow-up (numbers pending SR-WP8).** **Third WP8 follow-up, Decided (Cronus, t118u, 2026-11-01 6:10 PM CT):** the zero-AP payoffs are the 3 moves (`lossless_spark` "Lossless Spark", which replaces `last_spark`; `trickle_charge`; `backtrace`) and both zero-AP passives are dropped; zero-AP-gated moves ignore Taxed, always cost 0 and stay usable however far drains pushed the Chainling; Rest option (ii) is dropped (D-09 final); the secondary-type equip question is dropped (dual-typing is to be removed in a future work item, Deferred); a server-side equip check by type is approved; Drain Firewall is renamed **Double-Spend Guard** (`double_spend_guard`); `crystal_focus` gets a real 0 AP requirement. This is still a PLAN: the decisions below fix what the work packages will propose for implementation, but no code, CSV, or asset has been changed by this file. Held items (D-16, D-20, D-25, D-32) and N/A items (D-26) are not approved for implementation.

- **Date:** 2026-11-01 (America/Chicago). Decision pass recorded 2026-11-01. WP8 follow-up decisions (D-05 hook, D-06, D-07 guards, D-09 Rest, D-10 roster) recorded 2026-11-01. Second WP8 follow-up (Double-Spend Guard form, Memory Leak landing rule, Rest cleanse scope, `core_drill` vs walls, Uncommon pricing, Candy-only placement, zero-AP payoff design) recorded 2026-11-01. Third WP8 follow-up (zero-AP picks and Lossless Spark, Taxed and drains for zero-AP moves, Rest (ii) dropped, dual-type deferred, server equip check, Drain Firewall renamed to Double-Spend Guard, `crystal_focus` gate) recorded 2026-11-01 6:10 PM CT (Cronus, t118u). Fourth WP8 follow-up (0-cost moves ignore AP denial, Ultra-curve Candy rarity, Double-Spend Guard name final, type-change loadout recheck, no Lossless Spark / Trickle Charge fallback levers, Lossless Spark contact and accuracy) and the readiness pass (section 9) recorded 2026-11-01 7:40 PM CT (Cronus, t120u). Fifth follow-up (DUR on the raw base, HP-pick respec dropped, entanglement only on encounter and the future entangler rule) recorded 2026-11-01 7:51 PM CT (Cronus); section 9 and the Status line updated.
- **Replaces:** the earlier layout of this same file. The original findings are kept word for word in **Appendix A**, and a byte copy of the original is at `Docs/Combat/COMBAT_ISSUES_MASTER_V3.backup.md`. The pre-decision version of this plan is at `Docs/Combat/COMBAT_ISSUES_MASTER_V3.pre-decisions.backup.md`. The version before the WP8 follow-up is at `Docs/Combat/COMBAT_ISSUES_MASTER_V3.pre-WP8.backup.md`. The version before the second WP8 follow-up is at `Docs/Combat/COMBAT_ISSUES_MASTER_V3.pre-WP8b.backup.md`. The version before the third WP8 follow-up is at `Docs/Combat/COMBAT_ISSUES_MASTER_V3.pre-WP8c.backup.md`. The version before the fourth follow-up and the readiness pass is at `Docs/Combat/COMBAT_ISSUES_MASTER_V3.pre-final.backup.md`. The version before the fifth follow-up is at `Docs/Combat/COMBAT_ISSUES_MASTER_V3.pre-final2.backup.md`.
- **Supersedes for new work:** [COMBAT_ISSUES_MASTER_V2.md](COMBAT_ISSUES_MASTER_V2.md).
- **Sources:**
  - Original findings in this file (Appendix A).
  - [PASSIVES_AND_STATUSES_V4_ANALYSIS.md](Design/PASSIVES_AND_STATUSES_V4_ANALYSIS.md) (r38)
  - [AP_ECONOMY_TEMPO_V3_ANALYSIS.md](Design/AP_ECONOMY_TEMPO_V3_ANALYSIS.md) (r37)
  - [MOVE_COST_CURVE_V3_ANALYSIS.md](Design/MOVE_COST_CURVE_V3_ANALYSIS.md) (r35)
  - [WALLS_BARRIERS_MITIGATION_V3_ANALYSIS.md](Design/WALLS_BARRIERS_MITIGATION_V3_ANALYSIS.md) (r36)
  - [AI_DECISION_QUALITY_V3_ANALYSIS.md](Design/AI_DECISION_QUALITY_V3_ANALYSIS.md) (r34)
  - [BURST_CEILING_DURABILITY_V1.md](Design/BURST_CEILING_DURABILITY_V1.md)
  - [HP_SCALING_NO_CAPS_ANALYSIS.md](Design/HP_SCALING_NO_CAPS_ANALYSIS.md) (r40; option N, adopted by D-01)
  - The learn-pool rarity plan (`learn_pool_rarity_6d7ff36f.plan.md`)
  - Live code at HEAD `57312dce` plus the uncommitted working tree as of 2026-11-01. Code refs were checked with `git grep` and targeted reads; see section 7.
- **Hard constraints (unchanged except the WP8 scope note, 2026-11-01):**
  - Keep the learn-pool rarity rule: `3 at body tier or lower + 1 at body tier or one step higher + 1 unique strictly-highest signature`. Starters need a unique top-rarity signature. Moves stay inside the species' type profile and role. Ghost and Cofi Lootwak are not edited.
  - Existing moves only; no new move definitions **in WP0a–WP7**. WP8 is the only place new move or passive definitions are designed (D-07, D-08, D-10). **All WP8 moves and passives are Candy-only: none go into species learn pools and none displace existing moves (Cronus, 2026-11-01).** The rarity plan's "Existing moves only; no new move definitions." line governs pool composition, so with no pool placement it is not exercised; D-10's override of that line (Cronus, 2026-11-01) stays on record but needs no pool exception. The rest of the rarity plan (band, signature, type profile and role, Ghost/Cofi, Validape/Kitsauto membership) still holds for pools, which WP8 does not change. See the conflict register.
  - Do not touch `Docs/GameTheory/`.
  - Keep CRLF line endings.
- **Design principle (Cronus, 2026-11-01):** no caps on Chainling upgrades or customization. No hard caps, clamps, PvP max-HP limits, or soft caps / diminishing-return knees. Stacking is limited by rates and by which HP pool a heal reads, not by thresholds (r40 section 1). Existing slot rules (2 passive moves, one Durability modifier per move) are not HP caps. The same principle decided D-07 (no per-turn drain cap), D-08 (no AP floor) and D-31 (no Atk/Def ratio limit).
- **Fight-length principle (D-02, Cronus, 2026-11-01):** the HP package's fight-length gains are kept in full. Anything that shortens fights must be proven fight-length-neutral by sim or carry an offsetting cost (M6).

---

## 1. Problem Summary (PROPOSAL)

- **Drain timing fizzles moves after they are picked.**
  - `Fee Collector` drains inside `BuildActionQueue`, after both sides have picked (`CombatResolver.cs:1063`).
  - It hits the first opposing actor in execution order, which can be a swapper or a fast 1-AP poker, rather than the foe that is banking.
- **Drain sources can stack.** Drained regen cut, Transaction Tax, Fee Collector, Ember Wall and Memory Leak can stack with no per-turn cap. `Memory Leak` has `RechargeTurns = 0`, so a passer can be locked at 2 AP and a spender at 0 AP. Decided direction: no global cap or floor (D-07, D-08); the Memory Leak lock is broken by a recharge (D-11), and counterplay comes from the WP8 kit (drain guards, zero-AP payoffs, 1 AP spark moves).
- **Team AP sharing is dead content.**
  - `ap_donation` and `ap_router` cost 2 AP, which is net +0.
  - Both are in no learn pool.
- **3 and 4 AP moves do not pay off.** Their median VPA declines with cost: 2 AP 20.60, 3 AP 19.06, 4 AP 18.28 (r35). Two 2 AP chips beat one 4 AP heavy and trigger chemistry twice. Decided direction: riders only, no power raises (D-17, D-18).
- **Several passives are dead or misfire.** These are bug fixes:
  - The Low AP gates.
  - The `OnMiss` owner.
  - The Cipher Lock bypass.
  - `RandomEnemy` drain hitting self.
  - The `on_crit_bonus` trigger.
- **The AI never banks and its damage estimate is wrong.**
  - `AggressiveAI` never passes (stays that way for the wild CPU, D-29).
  - `AIHelpers.EstimateDamage` ignores Defense.
  - `UtilityStatusAI` scores Utility flat.
- **Fights are short, and HP is the approved lever.** Cronus approved the HP increase direction. D-01 is decided (2026-11-01): r40 option N (half taper plus the cap-free HP package, WP0b). D-02 keeps all of N's gain.

## 2. Goals (PROPOSAL)

1. **G-A: Passive and turn-start drains are visible before selection.** No move fizzles after selection because of a passive or a turn-start effect. A faster foe's **active** drain may still fizzle a queued move (D-33, speed counterplay).
2. **G-B: No repeatable drain lock without counterplay.** Drains may reach 0 AP (D-08: no floor; D-07: no per-turn cap). The infinite Memory Leak lock is removed (D-11), and the WP8 kit gives drained Chainlings counterplay (drain guards, zero-AP payoffs, 1 AP spark moves). *(Changed 2026-11-01: the earlier "nobody enters selection below 1 AP" goal is withdrawn.)*
3. **G-C: Heavies get riders, not bigger numbers.** 3 and 4 AP payoffs come only from the decided riders (D-19, D-21); no power raises (D-17, D-18). VPA by cost is reported, not gated (M3).
4. **G-D: Fight length keeps all of N's gain.** Fight length is measured against the r40 option N baseline:
   - No stall flag.
   - No two-turn flag beyond the known 2v2 cells.
   - Fight-shortening items give back **none** of N's gain (D-02, M6).
5. **G-E: Rarity and scope rules hold.** The learn-pool rarity rules and the r37 handoff exclusions hold unless a decision explicitly overrides them. No learn-pool membership changes in WP0a–WP7 this round (D-05, D-13, D-15, D-27).

### 2.1 Shared acceptance metrics (used by every WP)

| Metric | Definition | Target | Source of threshold |
|---|---|---|---|
| **M1 No post-selection fizzle (passive / turn-start)** | Count of `LogNoApActionFailed` events (`CombatResolver.cs:2055`, called at `:1769` / `:1877`) whose AP shortfall came from a passive, a turn-start effect, or the Fee Collector hook | `0` across the full 1v1 and 2v2 sim grids and the new EditMode tests. **Excluded (D-33):** fizzles caused by a faster foe's active drain (Transaction Tax, Packet Skim, any other active `DrainAP`). Report those separately as M1b. | Goal G-A, D-33 |
| **M2 Zero-AP exposure (report)** | *(Changed 2026-11-01; was "AP floor >= 1", withdrawn by D-08.)* Per format/band cell: share of turns a living active Chainling enters `TurnPhase.ActionSelection` at 0 AP, and the longest run of consecutive 0-AP entries for one Chainling | Reported in every WP sim. Hard target: the `ap_denial_endgame_check` infinite-lock cases (Memory Leak D1) are gone. Any numeric threshold on the share or the run length is set in the WP8 design/sim round, not here. | Goal G-B, D-07, D-08, D-11 |
| **M3 VPA by cost (report)** | Median learnable VPA by AP cost, measured by `move_cost_curve_v3_sim/check` | *(Changed 2026-11-01.)* Report only. The x0.90 / 1.00 / 1.15 / 1.25 curve is a guide for riders (D-17); with no power raises (D-18) the MC-02 bar (3 AP median `>= 22.0`, 4 AP `>= 23.5`) is **not** a gate. Also used by WP8 (D-10, updated 2026-11-01): Cronus asked that new 1 AP moves be priced in line with the existing 1 AP moves (Quick Jab 16.62; Rapid Strike 24.69; Lean Hit 25.67). Any new 1 AP move above the current learnable 2 AP median (18.92; typed 20.60) must be shown sim-neutral in SR-WP8 (M6). The tank-shredder (`core_drill`) is target-dependent and is reported separately (WP8). | D-17, D-18, D-10 |
| **M4 Stall** | Share of fights past turn 7 and median turn of first KO per format/band cell | No cell with median over 7 or past-7 share `>= 0.08` | r38 stall line (stricter than r37's 20%) |
| **M5 Two-turn** | Share of fights with first KO by turn 2 | No cell at `>= 0.50` (r37 two-turn flag), except the known 2v2 cells that are already over it under N (r40) | r37 |
| **M6 Fight-length neutrality (D-02)** | By-turn-2 KO share with N + the WP, per cell | **Mid and late 1v1 and 2v2 no higher than the N baseline:** 1v1 C0 / mid / late `.382 / .331 / .191`; 2v2 `.882 / .853 / .743` (gate on mid and late; report C0). An item that fails must carry an offsetting cost that brings it back under, or it does not ship. | D-02 (Decided 2026-11-01) |
| **M7 Rarity** | `rarity_v2_impl_check` / `rarity_fit_check` | All PASS; every five-move pool keeps a unique strictly-highest signature | Hard constraint |

---

## 3. Decision Register

Statuses are `Decided (2026-11-01, Cronus)`, `Held`, or `N/A`. "Shortens" means the item makes fights shorter. Under D-02 every shortening item must be fight-length-neutral by M6 or carry an offsetting cost. The "Options offered" column keeps the options that were on the table; declined options are marked as rejected in the Decision column.

| ID | Question | Options offered | Decision (Cronus, 2026-11-01) | Notes / implementation consequences | Blocks | Status |
|---|---|---|---|---|---|---|
| **D-01** | HP taper size (HP-01) | A) Full +36%→+28%; B) Half +18%→+14%; C) None; N) r40 option N: half taper plus the cap-free HP package | **N** (adopted) | **Decision: option N from `HP_SCALING_NO_CAPS_ANALYSIS.md` (r40).** (1) Half taper (+18% at the lowest-HP species down to +14% at the highest, bosses excluded) as a fixed bonus on `baseMaxHP`; Cycle auto HP stays 5% of the pre-taper base per Cycle. (2) HP stat pick 5% → 3% of the pre-taper base (`cyclePickHpPercent 0.03`). (3) Core HP = tapered base + IV + Cycle auto HP (excludes picks and DUR); every self/ally heal, regen and barrier that scales with max HP reads Core HP. (4) Remove the 50% DUR clamp and retier DUR modifiers 8.1-a..e to 3-4 / 4-6 / 6-9 / 9-12 / 12-16%. (5) Damage that scales with the target's max HP stays on full max HP. All four changes ship together (r40 section 6: no single lever is enough). **DUR base (Decided, Cronus, 2026-11-01 7:51 PM CT):** DUR's percent bonus uses the raw (pre-taper) base HP, matching the r40 model and the WP0b acceptance numbers. Principle: no caps on Chainling upgrades/customization. Accepted r40 Q defaults: rescale locked DUR rolls by roll position (where `effectValue` is persisted is still to verify); one free respec for existing HP picks (**rejected / removed, Cronus, 2026-11-01 7:51 PM CT:** the game is not live, so no players have HP picks); Core HP includes Cycle auto HP; PvP stat mutators also apply to Core HP; speed builds handled separately; future regen passives at most 3% of Core (do not ship `deep_sustain` at 6%); cross-Cycle gap handled by matchmaking, not HP; leave `RUGGED_TICK_CAP` unwired. Earlier basis: half taper was the r36 (line 302) / r37 default; r36 Q2: full taper plus current walls puts late 1v1 past-7 at 0.0809. | WP0b; fight-length acceptance of WP1–WP8 | **Decided (2026-11-01, Cronus)** |
| **D-02** | Fight-length budget: how much of N's gain may shortening items give back? | A) None: shortening items must be offset; B) At most half; C) Anything down to today's live numbers | **A) None.** The HP package's fight-length gains must be kept in full. Any change that shortens fights (partner borrow, AP gifts, power raises, new 1 AP moves, riders that add damage or AP) must be fight-length-neutral, proven by sim, or carry an offsetting cost. B and C rejected. | Gate (M6): mid and late 1v1 and 2v2 by-turn-2 shares no higher than the N baseline: 1v1 `.382 / .331 / .191` (C0 / mid / late), 2v2 `.882 / .853 / .743`. Applies to: D-14 (AP Router gift), D-16 (borrow, held), D-28 (Low AP Burst +1 AP), PS-05 (`on_crit_bonus` `GainAP:1`, WP0a), D-10 (WP8 spark moves), and the WP8 zero-AP moves that add damage or AP (`lossless_spark`, a free power-32 hit; `trickle_charge`, an AP gift; Cronus 2026-11-01). **Exception (Cronus, t120u, 2026-11-01 7:40 PM CT):** `lossless_spark` and `trickle_charge` are measured and reported in SR-WP8 but not gated by M6, and have no fallback levers (Cronus judges them low-impact counters to stalled battles). **Exception (Cronus, 2026-11-06):** PS-05 `on_crit_bonus` (+1 AP per crit) is also measured and reported, not gated. The M6 rerun (WP0a section) failed all four gated cells by +0.4 to +0.6 points with every Chainling carrying it, and the 50% / once-per-turn / once-per-battle levers did not bring it under. | WP0a (PS-05), WP3, WP4, WP6, WP8 acceptance | **Decided (2026-11-01, Cronus)** |
| **D-03** | When does Fee Collector fire? | A) TurnStart; B) Keep in `BuildActionQueue` but skip fizzling targets; C) Remove | **A) TurnStart:** after the +2 regen, before move selection, targeting the opposing active Chainling with the most current AP, tie broken by highest Speed (rule detail in D-04). B and C rejected. | Must be called at **all three** turn-start sites: `ExecuteTurnWithAI` (`CombatResolver.cs:338–342`), `ExecuteTurn2v2Internal` (`:379–383`), `BeginTurn` (`:1285–1289`), after `ProcessStartOfTurnTriggersForTeam` and before `CaptureBlockEligibilitySnapshot`. Card text (`Moves.csv:75`, now "the foe who acts first loses 1 AP if they have more AP than you") changes; proposed: "Passive - at turn start, the foe with the most AP loses 1 AP if it has more AP than you (ties: the faster foe)." Automated Pressure no longer uses this hook (D-05). | WP1, WP2 | **Decided (2026-11-01, Cronus)** |
| **D-04** | Proactive drain target rule | A) Highest current AP, tie-break highest Speed, only if that foe's AP > holder's AP; B) Drop the gate; C) Keep "first opposing actor" | **A:** highest-AP foe, ties to the faster foe, only if it has more AP than the holder (keep the existing check). B and C rejected. | Fix the AP-01 Turn 1 tie test to expect **no drain** (holder and both foes are at 2 AP, so the gate blocks it). | WP2 | **Decided (2026-11-01, Cronus)** |
| **D-05** | Automated Pressure rework (PS-04 second half) | A) TurnStart drain on the highest-AP foe; B) r38 Phase D EoT `RandomEnemy` drain; C) Keep the random stat drop | **New rule (none of A–C):** drains 1 AP from the **first** Chainling to target the caster/holder each turn. Includes multi-target attacks. "First" is resolution order (priority / Speed, whichever reaches the holder first). Update its description. Stays out of all learn pools (no pool changes). A, B and C rejected. | Reactive, on-target (not on-hit; contrast D-06). There is no on-targeted passive trigger today (`PassiveTriggerPoint`, `CombatResolver.cs:4813–4827`: TurnStart, BeforeDamage, AfterDamage, OnHit, OnCrit, OnMiss, OnKO, AllyKO, EndOfTurn, OnAllyHit, OnBuffExpired, OnAction), so a resolution-time "targeted by a foe" hook is needed. For M1 the drain applies after the targeting foe has paid for its move, so it cannot fizzle that move. Proposed card text: "Passive - the first foe to target this Chainling each turn loses 1 AP." Candy-only. **Engine hook (Cronus, 2026-11-01): add a reusable `OnTargeted` trigger point so more moves can use the same mechanism; Automated Pressure is its first consumer.** Firing rules and order: WP2 item 2 (PROPOSAL). | WP2 | **Decided (2026-11-01, Cronus)** |
| **D-06** | Reactive toll (AP-02): Defensive Reflex | A) First foe that damages or targets loses 1 AP; B) Same but apply `Taxed` +1; C) Defer | **B, on hit:** the first foe to **hit** the holder each turn gets `Taxed` +1. Distinct from Automated Pressure's on-target drain. A (lose 1 AP) and C rejected. | Follows option B, so the self-drain `DrainAP:1:100%:Self:defensive_reflex_ap` (`Moves.csv:49`) is removed and the 20% mitigation stays. Plumbing: `Taxed` is `ChemistryOnly` (`Statuses.csv:33`), but the existing `NextMoveAPSurcharge:1` utility payload (used by `risk_marker`, `Moves.csv:155`) writes the same `nextMoveApSurcharge` field (`ChainlingInstance.cs:180`, highest wins at `:199`), so no new status is needed. Proposed card text: "Passive - hits deal 20% less damage. The first foe to hit this Chainling each turn is Taxed (+1 AP on its next move)." Candy-only (in no pool). **Self-drain removal confirmed "for testing" (Cronus, 2026-11-01).** | WP2 | **Decided (2026-11-01, Cronus)** |
| **D-07** | G1 per-target enemy drain cap (AP-03 part 1) | A) Yes, Leak exempt; B) Yes, Leak included; C) No | **C) No per-turn drain limit rule.** Instead, add design work for passives and/or moves whose effect limits AP drains on **their holder** per turn (drain guards). A and B rejected. | G1 rejected. **Drain guards (Cronus, 2026-11-01): two moves.** Guard A (Cronus's rule): after the holder loses its first 1 AP to drains in a turn, further drains on it that turn are blocked; it does not stop next-turn regen cuts (Drained) or AP-cost increases (Taxed). Guard B: Grok's proposal, protects the holder's or an ally's next regen from regen cuts. Both are holder-only move effects, not a global rule. r37 #8 ("no shielded AP, second cap, new named status") is overridden by Cronus for these. IDs, numbers and text are PROPOSAL (WP8 track 1), pending SR-WP8. **Follow-up (Cronus, 2026-11-01): Guard A stays a passive.** **Renamed (Cronus, t118u, 2026-11-01 6:10 PM CT): Drain Firewall is now Double-Spend Guard (`double_spend_guard`; WP8 track 1).** **Name confirmed final (Cronus, t120u, 2026-11-01 7:40 PM CT); the alternates are not used.** Memory Leak: the cast turn is unaffected (the cast applies no AP loss, so the Guard neither blocks anything nor uses its allowance); on the turn the delayed -2 lands, the Guard cuts it to 1 if no other drain hit the holder that turn, and blocks it entirely if 1 AP was already drained that turn. The deterministic turn-start order (Leak lands before Fee Collector) is in WP8 track 1 (PROPOSAL). | WP1 (removed), WP8 | **Decided (2026-11-01, Cronus)** |
| **D-08** | G2 protected 1 AP floor (AP-03 part 2) | A) Floor for every source; B) Floor, Leak exempt; C) No floor | **C) No 1 AP floor; drains may reach 0 AP.** Add design work for niche counterplay: passives that grant benefits when the Chainling starts a turn with 0 AP, and moves usable only when the Chainling starts the turn at 0 AP. A and B rejected. | G2 rejected. M2 changes from a floor gate to a report (section 2.1). Zero-AP payoffs are designed in WP8. **Design pass done (Cronus asked for it in this update, 2026-11-01):** WP8 track 2 proposes 2 passives and 3 moves, all Candy-only, gated by a `startedTurnAtZeroAp` flag stamped after the full turn-start sequence; IDs, numbers and text are PROPOSAL pending SR-WP8. **Picked (Cronus, t118u, 2026-11-01 6:10 PM CT), Decided:** keep the 3 moves and drop both passives (`power_save` and `backpressure` rejected). `last_spark` becomes **Lossless Spark** (`lossless_spark`): Compressed, power 32, Legendary, 0 AP, usable only if the Chainling started its turn at 0 AP. `trickle_charge` (Bot, +1 AP regen next turn) and `backtrace` (Encrypted, target foe loses 1 AP) stay. Zero-AP-gated moves ignore Taxed (always cost 0) and stay usable however far drains pushed the Chainling: drains floor at 0, and the flag is set if AP is 0 at the flag step whatever the drain amount. `crystal_focus` gets the same gate. **Fourth follow-up (Cronus, t120u, 2026-11-01 7:40 PM CT), Decided:** the AP-denial exemption covers **every 0-cost move**, gated or not (`ap_boost`, `fuel_surge`, `ap_reserve` too): its effective cost is always 0 and AP never blocks it (engine rule, WP8 track 2). Lossless Spark keeps melee contact and 95 accuracy. Lossless Spark and Trickle Charge have no fallback levers; SR-WP8 measures and reports them, not as a gate. | WP1 (removed), WP8, M2 | **Decided (2026-11-01, Cronus)** |
| **D-09** | G3 Rest valve (AP-04) | A) Rest clears `Taxed` only; B) +1 protected AP; C) Both; D) Neither | **A) Rest clears Taxed; no protected AP.** B, C and D rejected. **Updated (Cronus, 2026-11-01): Rest also gets one more benefit: cleanse the 1 most recently applied debuff, including chemistry-applied debuffs such as Drained (WP8 follow-up, 2026-11-01). Cleanse is the chosen default.** **(ii) +1 AP next turn: dropped (Cronus, t118u, 2026-11-01 6:10 PM CT).** D-09 final: Rest clears Taxed and cleanses the most recent debuff, chemistry debuffs included. | **Finding to check in WP1:** an unused surcharge already lapses at the end of the turn after it was granted (`ChainlingInstance.ExpireStaleNextMoveApAdjustments`, `ChainlingInstance.cs:235–241`; "Holds through the next turn if unused", `Statuses.csv:33`). Clearing it on a committed Rest may therefore change little in play; the WP1 test must show the case where it matters (or the item is recorded as a UI/clarity change). The extra benefit gives Rest value even where the Taxed clear is redundant. Options, plumbing and recommendation: WP1 item 4 (PROPOSAL). (ii) is dropped and is not an SR-WP8 arm. Rest's cleanse needs a chemistry-inclusive variant of `StatusProcessor.Cleanse` (WP1 item 4). | WP1, SR-WP8 | **Decided, final (2026-11-01, Cronus; (ii) dropped 6:10 PM CT, t118u): Rest clears Taxed and cleanses the most recent debuff, chemistry debuffs included** |
| **D-10** | G4 1 AP "spark" moves | A) Audit only; B) Re-cost baseline pokes; C) Defer | **Add more 1 AP "spark" moves across move pools:** quick, effective strikes partially resistant to AP-drain strategies. Must obey D-02 (VPA at or below current 2 AP moves unless sim-neutral) and the learn-pool rarity rules (hard constraint). Pool placement needs a per-move rarity check. **Placement (Cronus, WP8 follow-up, 2026-11-01): none of the new moves go into species learn pools and none displace existing moves; all are Candy-only, equipped under the normal type rule (typed moves on Chainlings of that type, typeless moves on any Chainling).** A, B (re-costing `baseline_shot`) and C rejected. | Designed in WP8. Rarity plan constraints that apply: the 3+1+strict-signature band per wild body; starter top-rarity unique; moves inside type profile and role; Ghost and Cofi untouched; Validape and Kitsauto "leave their membership". **Override (Cronus, 2026-11-01), clarified:** D-10 overrode the rarity plan's "existing moves only" line, but that line is about pool composition. With every new move Candy-only (no pool placement), it is not exercised and no pool exceptions are needed (conflict register). **Roster (Cronus, 2026-11-01):** one more Compressed 1 AP damaging move; 1 AP damaging moves in 3 more types; 2 typeless 1 AP moves (one ranged, one 2-hit chip); one rarer typed 1 AP "tank-shredder" that deals 10% of the target's max HP. Price all but the shredder in line with the existing 1 AP moves. Verified count of damaging 1 AP moves today: 3 (`baseline_jab`, `rapid_strike`, `lean_hit`). The proposed table is in WP8 track 3 (PROPOSAL); there is no pool placement (Candy-only). Uncommon `packed_shot` / `splinter_shot` stay at power 19 for now (Cronus, 2026-11-01), pending SR-WP8. Context: `baseline_jab` is already 1 AP / 16 (`Moves.csv:4`); pools with no 1 AP move: validape, cinislug, forkrook, hopoch, kodiax (these pools stay as they are; Candy is their route to a 1 AP move). **Third follow-up (Cronus, t118u, 2026-11-01 6:10 PM CT):** equip eligibility is by TYPE, not species (primary type, entangled type, the Meme rule, plus the per-species off-type exceptions and exclusive moves), because entangled and Meme-type Chainlings exist; a server-side check by type is approved (WP8 track 3, server equip check); the secondary-type question is dropped because dual-typing is to be removed (section 6, Deferred). **Fourth follow-up (Cronus, t120u, 2026-11-01 7:40 PM CT):** the game is not live, so there are no stored loadouts to audit or migrate; equipped moves are rechecked on client and server whenever entanglement or mutation changes a Chainling's type (WP8 track 3). **Fifth follow-up (Cronus, 2026-11-01 7:51 PM CT):** entanglement happens only upon encounter, so the loadout is formed, and type-checked, at that moment, with no existing loadout to invalidate; a future "entangler" item (out of scope) would require the whole loadout to be unequipped first, or apply automatically if no moves are bound. The mutation recheck stays decided; its outcome is PROPOSAL (WP8 track 3). | WP8 | **Decided (2026-11-01, Cronus)** |
| **D-11** | Memory Leak recharge (AP-06 / G5) | A) Yes; B) No | **A, as a player-facing rule:** cast, then wait 1 full turn, then castable again ("1-turn recharge" in the description); opponents get a full turn of AP regen without Leak in between. Implementation: set whatever `RechargeTurns` value produces exactly that. B rejected. | **Verified: `RechargeTurns = 2`** (the cast turn counts). The cast stamps `Recharging` with `turnsRemaining = rechargeTurns` (`CombatResolver.cs:1991–1997`); the cast turn's own end-of-turn tick consumes one (`StatusProcessor.cs:261–267`, `StatusInstance.Tick` at `StatusInstance.cs:106–116`; Recharging does not use `holdThroughGrantTurn`); selection is blocked while it is live (`CombatActionEligibilityService.cs:65`, `IsMoveRecharging` at `:418`). With 2: cast T1 (1 left after T1), blocked T2 (expires at end of T2), castable T3. The log reads "Memory Leak now recharging (1 turn)" (`FormatPlayerFacingRecharge`, `CombatResolver.cs:591–603`, `skippedTurns = rechargeTurns - 1` at `:597`). Pinned by `CombatRuntimeFixTests.TwoTurnRechargeTicksOncePerActiveEndOfTurn` (`CombatRuntimeFixTests.cs:220`) and `CombatDecisionRoundTests.PlayerFacingRechargeCountsUpcomingSkippedTurns` (`CombatDecisionRoundTests.cs:23–28`). Benched Chainlings keep ticking recharge (`StatusProcessor.TickRechargeWhileBenched`, `:320`). Leak's -2 lands at the victim's next turn start, so the victim gets Leak-free regen on T3 (a passer is at 4 AP on T3). | WP1 | **Decided (2026-11-01, Cronus)** |
| **D-12** | Transaction Tax `StealAP:1 → DrainAP:1` (AP-07) | A) Yes; B) No | **A) Drains 1 AP (not steal).** B rejected. | Stays 1 AP, Epic. Card text "Steal 1 AP from the target." (`Moves.csv:71`) → "Target loses 1 AP." | WP2 | **Decided (2026-11-01, Cronus)** |
| **D-13** | `packet_skim` replaces `refined_striker` on Kitsauto (AP-08) | A) Yes; B) No | **B) No.** Keep Kitsauto's pool unchanged; AP-08 is rejected. A rejected. | Consistent with the rarity plan ("Leave their membership"). `packet_skim` stays in no pool. | WP2 (removed) | **Decided (2026-11-01, Cronus)** |
| **D-14** | `ap_router` rework (AP-05 part 1) | A) 1 AP cost, ally +2 AP, Recharge 1 (authored 2); B) No | **A.** Costs 1 AP, gives an ally +2 AP, recharge 1. Both the transfer and the same-turn projection code change. B rejected. | This is an **AP gift** (net +1 team AP) and must satisfy D-02 (M6 neutral or offset). Authored `RechargeTurns = 2` gives the player-facing "1-turn recharge" by the same semantics as D-11. Candy-only (D-15). | WP3 | **Decided (2026-11-01, Cronus)** |
| **D-15** | Put `ap_router` in Validape's pool? | A) No pool change (Candy-only); B) Replace `baseline_striker`; C) Replace another slot | **A) AP Router stays Candy-only; not in Validape's pool.** B and C rejected. | Consistent with the rarity plan and r38 Q8. | WP3 | **Decided (2026-11-01, Cronus)** |
| **D-16** | Emergency partner borrow, 1 AP per turn (AP-05 part 2) | A) Ship now; B) Approve design, build after sims; C) Reject | **Held pending a sim round.** Cronus wants partner borrow as counterplay to drain, but the timing is unresolved. A and C not chosen. | Sim round SR-D16 (section 5.1) tests three timings for fizzle rate, partner disruption and fight length vs D-02: **(a)** borrow at selection (can pick a 3 AP move with 2 AP; the partner's bar shows -1 immediately); **(b)** borrow on cast as a fizzle safety net (only when drained short; the partner loses 1 AP mid-turn and may fizzle its own move); **(c)** reserve at selection, take on cast (move flagged "may borrow 1"; the partner's 1 AP is locked in reserve, consumed only if needed, released otherwise). Grok's lean: (c). Limits kept from the original: max 1 AP per turn, the partner must have unspent AP. | WP3b | **Held (2026-11-01, Cronus): pending SR-D16** |
| **D-17** | Nonlinear VPA target 0.90 / 1.00 / 1.15 / 1.25 | A) Hard power target; B) Guide for riders and the M3 floor; C) Reject | **Guide for riders only; no power raises.** A rejected; B narrowed (not an M3 floor). | M3 becomes report-only. | WP4, M3 | **Decided (2026-11-01, Cronus)** |
| **D-18** | Heavy power numbers | Deep Dig 72→80/82; Hammer Sync 80→86; Fork Split 56→62/64; `volatile_shot` 72→84 or AoE 65% | **No power raises on heavies** (Deep Dig, Fork Split, Hammer Sync, `volatile_shot`, etc.). All raise options rejected. | Consistent with r35 #9 and #10. `HeavyMoves_ClearNonlinearVpaTarget` is no longer a gate (M3 report). | WP4 | **Decided (2026-11-01, Cronus)** |
| **D-19** | Cryo Ray slow 25% → 100% (MC-02 #1) | A) 100% only; B) 100% plus both foes or strip 1 buff; C) Wait | **A) Speed -2 always lands (100%).** B and C rejected. | Overrides r37 line 485 ("Cryo's certain slow can wait"). Measured under M6. | WP4 | **Decided (2026-11-01, Cronus)** |
| **D-20** | Hammer Sync rider: +1 AP to partner on hit | A) Yes; B) No | **Held.** | Not implemented this round. If revived, it is an AP rider and must satisfy D-02. | WP4 | **Held (2026-11-01, Cronus)** |
| **D-21** | Deep Dig rider | A) `Self:MeleeDef:+1`; B) Wall-shatter or bypass; C) None | **A) Self Defense +1.** B and C rejected. | No power change (D-18). | WP4 | **Decided (2026-11-01, Cronus)** |
| **D-22** | Cinder Burst | A) 3 AP → 2 AP; B) Detonate tick; C) Leave | **C) Leave.** A and B rejected. | — | WP4 | **Decided (2026-11-01, Cronus)** |
| **D-23** | Fork Split `Exposed` rider | A) Add; B) No | **B) No Exposed rider.** A rejected. | — | WP4 | **Decided (2026-11-01, Cronus)** |
| **D-24** | Bulwark Blow (MC-03) | A) 3 AP / 65 + Armor; B) 2 AP / 50; C) Keep | **C) Stays 3 AP, power 50.** A and B rejected. | Consistent with r37 #6 and the r37 handoff. | WP4 | **Decided (2026-11-01, Cronus)** |
| **D-25** | Heavy Overcharge (MC-01) | A) All four; B) Duration-only subset; C) Defer | **Held.** | WP5 is parked. Consistent with r38 line 304. | WP5 | **Held (2026-11-01, Cronus)** |
| **D-26** | If D-25 ships: Charged upgrade wording | A) +2 both; B) +1 both / +2 solo | **N/A** (moot while D-25 is held). | — | WP5 | **N/A (2026-11-01, Cronus)** |
| **D-27** | Passive spread into learn pools | Per item (Immutable Ledger, Conductive Counter, Shattered Armor / On Crit Bonus, Uplink expansion) | **No learn-pool changes for passives this round.** All spread options rejected for this round; Uplink trigger expansion not done. | Also applies to any WP8 passive this round: WP8 designs are Candy-only until a later pool decision. WP8 moves are also Candy-only (D-10 placement, Cronus 2026-11-01). | WP6, WP8 | **Decided (2026-11-01, Cronus)** |
| **D-28** | `low_ap_burst` payload Speed +3 → `GainAP:1` | A) Yes; B) Keep Speed +3 | **A) Low AP Burst gives +1 AP (Candy-only).** B rejected. | AP gain: must satisfy D-02 (M6). | WP6 | **Decided (2026-11-01, Cronus)** |
| **D-29** | AI heavy bank (AI-02) | A) Bank for both AIs; B) Harder tier only; C) No bank | **C) Wild CPU does not bank AP.** A and B rejected. | Consistent with r34 Q1. AI-02 is not implemented. | WP7 | **Decided (2026-11-01, Cronus)** |
| **D-30** | Utility AI payload scoring (AI-03) | A) Yes; B) No | **A) Yes:** Utility AI scores AP moves by actual AP effect. B rejected. | — | WP7 | **Decided (2026-11-01, Cronus)** |
| **D-31** | Soft Atk/Def ratio plus post-hit Shattered/Exposed (HP-02) | A) Ship with the taper; B) Defer | **Rejected:** no attack/defense ratio limit, consistent with the no-caps principle. | HP-02 is closed, not deferred. | — | **Decided (2026-11-01, Cronus): rejected** |
| **D-32** | Fragile Shell (HP-03) | A) Ship; B) Hold | **B) Held.** | Any later design must be cap-free and measured against N's baseline. | Deferred (section 6) | **Held (2026-11-01, Cronus)** |
| **D-33** | Can a faster foe's same-turn active drain fizzle a queued move? | A) Allowed; B) Defer to the victim's next bank; C) The victim's move still resolves | **A) Allowed** (speed counterplay). With no floor (D-08), 0 AP is possible. B and C rejected. | M1 excludes these fizzles (reported as M1b). No G1 cap applies (D-07). Packet Skim stays unpooled (D-13), so the pooled same-turn active drain is Transaction Tax. | WP1 (M1 scope), WP2 | **Decided (2026-11-01, Cronus)** |

**Fight-shortening items (each gated by M6 under D-02):** D-14 (AP Router gift), D-16 (borrow, held), D-19 (Cryo certain slow, mild), D-28 (Low AP Burst +1 AP), PS-05 (`on_crit_bonus` → `GainAP:1`, WP0a; measured and reported, not gated, per Cronus 2026-11-06), WP8 new 1 AP moves (D-10, including the `core_drill` tank-shredder, which scales with the HP that N adds), WP8 drain guards (they keep AP that drains would remove), and the WP8 zero-AP moves that add damage or AP (`lossless_spark`, a free power-32 Legendary hit, and `trickle_charge`, an AP gift; Cronus 2026-11-01; these two are measured and reported in SR-WP8, not gated, per Cronus t120u). Rejected or held, so not shipping this round: Rest option (ii) +1 AP (dropped, D-09), D-10B, D-17A, D-18, D-20, D-22A, D-23, D-24A/B, D-25, D-27, D-29A.

**Stall / lock-risk items (measured with M2 and M4):** no per-turn drain cap and no floor (D-07, D-08: drain stacking to 0 AP is allowed; watch M2 and denial-fight length), D-21 (Deep Dig Def +1, mild), D-33 fizzles, WP8 drain guards (can lengthen or shorten denial fights; measured both ways in SR-WP8), Rest cleanse (chosen default, now including chemistry debuffs such as Drained; mild), the WP8 zero-AP move that drains foes (`backtrace`; measured with M4 and M2) and `crystal_focus`'s heal (now gated to 0-AP starts, so less uptime than today; M4). `power_save` and `backpressure` were dropped (Cronus, 2026-11-01). D-31 is rejected and D-32 is held.

---

## 4. Work Packages (implementation order, all PROPOSAL)

General rules for every WP:

- Every WP is docs-approved before code starts.
- CSV edits go through `Docs/Specs/Combat/Data/*.csv` followed by the normal reimport, and tests go in the existing EditMode suites.
- Test names are the original acceptance names from Appendix A unless marked "(new)".
- "Ready" means the item is a bug fix with no open decision.
- Decisions D-02..D-33 were recorded 2026-11-01 (Cronus); see section 3. Declined options are struck through or marked "rejected" below rather than deleted, so the history stays readable.
- Every item that adds damage or AP is gated by M6 (D-02): mid and late by-turn-2 shares no higher than the N baseline, or the item carries an offsetting cost.

### WP0a: Ready bug fixes (no decision needed, can start now)

- **Issues:** AP-09, MC-04, PS-02, PS-03, PS-04 (the `DrainApEffect` fallback half only), PS-05, PS-06, AI-01.
- **Exact changes:**
  - **AP-09:** `Docs/Specs/Combat/Data/Statuses.csv:3` `Drained`.
    - Set the summary to "Next turn AP regen is reduced by 1."
    - Set `EoTAPChange` to 0.
    - Set the duration to match the engine. The original says 1. Confirm against `StatusClock.IsTurnStartRegenCut`, which treats Drained and MEV Extracted as regen cuts.
  - **MC-04:** `Moves.csv:94` `system_reset` card text (the original cites `:89`) and `Moves.csv:215` `grind_tax` card text, adding Recharge (the original cites `:143`). `grind_tax` is tagged BOSS_ONLY.
  - **PS-02:**
    - Run `OnMiss` only for the intended owner in `CombatResolver`, or split it into `OnAttackMissed` / `OnDodge`.
    - Fill `precision_focus`'s empty utility cell (`Moves.csv:54`; the card says "75% chance to refund 1 AP").
  - **PS-03:** In `CombatResolver.TriggerPassiveMove` (method at `:4548`, `stageChanges` loop at about `:4572–4601`), filter positive stages through `BuffGate.FilterPositiveStage`.
  - **PS-04 (bug half):**
    - `UtilityEffectExecutor.DrainApEffect` (method at `:1058`; the call is `ResolveUtilityTarget(source, target, effect);` at `:1112`): pass `_rng` and `context`.
    - The Steal path is inline at `:109` (`_apService?.Steal(source, ResolveUtilityTarget(source, target, effect), …)`); there is no `StealAp` method. Pass `_rng` and `context` there too.
  - **PS-05:**
    - `on_crit_bonus` (`Moves.csv:48`, Rare, currently `TriggerCondition None`): set `OnCrit` with `GainAP:1`. The `GainAP` payload shortens fights, so it is gated by M6 (D-02 = A: give back none of N's gain). If it fails M6 it needs an offsetting cost or it does not ship. **M6 result and exemption (2026-11-06):** the M6 rerun on the SR-WP8 runner (live tree, N baseline reproduced exactly, 20 seeds, base crit 6.25%, +1 AP per crit hit) failed all four gated cells: with every Chainling carrying it, 1v1 mid / late +0.39 / +0.39 points and 2v2 mid / late +0.63 / +0.55 points; with one side carrying it, three of four cells still fail. Offsetting levers (50% trigger, once per turn, once per battle) all still fail, because the gain comes from a turn-1 crit enabling a turn-2 heavy. **Decided (Cronus, 2026-11-06): ship as is; PS-05 is measured and reported, not gated by M6**, like `lossless_spark` and `trickle_charge` (D-02 exception).
    - Text fixes for `meme_momentum`, `streamlined_flow` and `firewall_passive`.
  - **PS-06:** Re-check V2 R01, R02, R04, R07 and R08, then apply the text and flag cleanups that are still open.
  - **AI-01:** `AIHelpers.EstimateDamage` (`AIHelpers.cs:229`; the live signature is `(ChainlingInstance attacker, MoveInstance insc)` with **no target parameter**).
    - Add a target-aware overload that divides by the target's effective defense stat and respects the attack-stat override (`MeleeDef` for Bulwark Blow).
    - Update its callers.
- **Dependencies:** none.
- **Acceptance:**
  - `DrainedCatalogRow_MatchesRegenCutRun…`, `MoveCards_MatchRechargeBehavior`, `PassiveStageRaise_RespectsCipherLock`, `AutomatedPressure_DrainsFoeNotSelf` (a RandomEnemy drain never targets the source; this tests the generic `DrainApEffect` fallback fix, since Automated Pressure itself is reworked to an on-targeted drain in WP2 per D-05), `MasterV2ResidualBugs_AllGreen` and the AI-01 estimate test from Appendix A.
  - Bulwark Blow is estimated with MeleeDef.
  - No sim regressions in `passives_statuses_v4_check` / `ai_decision_quality_v3_check`.
- **Tests:** the EditMode tests named above, plus `passives_statuses_v4_check.py` and `ai_decision_quality_v3_check.py`.
- **Risk:**
  - Low.
  - PS-05's AP gain and the AI-01 estimate change move fight length slightly. Rerun M4–M6; PS-05 is reported under M6, not gated (Cronus, 2026-11-06).
- **Open decisions:** none (the PS-05 payload is labeled "Bug Fix" in the original; it failed M6 and is exempt from the gate, measured and reported only, per Cronus 2026-11-06).

### WP0b: HP baseline, r40 option N (HP-01; D-01 decided)

This is ordered first because every fight-length target is measured on top of it. All four parts ship together in one change; no part ships alone (r40 section 6). Source: `HP_SCALING_NO_CAPS_ANALYSIS.md` sections 3, 8 and 9.

- **Issues:** HP-01 (plus the HP-stacking and %-max-HP-sustain problems in r40 section 2).
- **Exact changes (r40 section 8):**
  1. **HP pick rate:** `ProgressionConfig_Default.asset:27` `cyclePickHpPercent: 0.05 -> 0.03`, and `CombatConstants.cs:61` `CYCLE_PICK_HP_PERCENT = 0.03f`. Already hashed (`BalanceConfigHashUtility.cs:104`). Check the editor preview (`ManualChainlingEntryDrawer.cs:246`, reads config) and tests that assert 5%.
  2. **Taper (r39 option D):** species HP for the 17 playable non-boss species gets a fixed bonus on `baseMaxHP`, `round(baseHP * (1 + p))` with `p` linear from +18% at 102 HP down to +14% at 168 HP; Cofi Lootwak and Ghost excluded. Cycle auto HP keys off the pre-taper base (5% per Cycle). **DUR base (Decided, Cronus, 2026-11-01 7:51 PM CT): raw.** DUR's percent bonus uses the raw (pre-taper) base HP, matching the r40 model and the acceptance numbers below. DUR keys off `chainling.baseMaxHP` today, so if the taper is written into `baseMaxHP`, DUR must read the pre-taper value instead.
  3. **Remove the DUR clamp:** delete it in `PassiveMaxHpUtility.ComputeFlatBonus` (`:18-42`, clamp at `:40`). Remove `maxPassiveMaxHpBonusPercent` from `CombatResolverConfigSO.cs:41/98/133`, `BalanceConfigHashUtility.cs:37`, `CombatConstants.cs:76` (`MAX_PASSIVE_MAX_HP_BONUS_PERCENT`) and `LeverBoardSystemTests.cs:257`.
  4. **Retier DUR:** `Assets/Data/Combat/Modifiers/Modifier_8_1-a..e.asset` effectMin/effectMax and `Modifiers.csv:127-131` to 3-4 / 4-6 / 6-9 / 9-12 / 12-16 % (2x Titan Heart = 28% mid, 32% max). Add the locked-roll remap: `new = newMin + (old - oldMin) / (oldMax - oldMin) * (newMax - newMin)` (a rescale, not a clamp). Verify where `effectValue` / `effectValueLocked` is persisted first.
  5. **Core HP:** add `ChainlingInstance.CoreMaxHP` = base + IV + `GetCycleAutoFlat(MaxHP)` (no picks, no `passiveMaxHpBonus`), with PvP stat mutators (`CombatRulesetSO.ApplyStatMutator`, `ChainlingInstance.cs:347, 1221`) applied to it too. Switch owner-scaled sustain sites from `EffectiveMaxHP` to `CoreMaxHP`: `CombatResolver.cs:3949, 4634, 5274, 6229-6230, 6566-6567`; `StatusProcessor.cs:189-191`; `UtilityEffectExecutor.cs:566, 634, 769`. Ally heals (`hub_heal`, `error_correction`) read the target's Core.
  6. **Leave on full `EffectiveMaxHP`:** %-max-HP damage and costs: Burn/Rugged 6/12% (`StatusProcessor.cs:136-143` -> `:47`), Kindled 6% (`CombatResolver.cs:5708`), cascade 25% (`ChemistryResolver.cs:711`), reactive ping 5% (`CombatResolver.cs:4726`), counter (`UtilityEffectExecutor.cs:618`), leak tax 10% (`CombatResolver.cs:5685`), HP costs (`CombatResolver.cs:2944`).
  7. **Config hash:** add a `sustainAnchor` field (Core / Max) to `CombatResolverConfigSO` and hash it in `BalanceConfigHashUtility` so PvP pairing (equal hashes, `pvp_rules.ts:269-275`) cannot mix rule sets. No Supabase migration for the HP math (only pick counts are stored) and no on-chain impact (r39).
  8. **UI:** heal, barrier and DUR tooltips say "% of Core HP" and show Core next to Max.
  9. ~~**Live-ops:** one free Cycle-pick respec for players with HP picks when this ships.~~ **Removed (rejected, Cronus, 2026-11-01 7:51 PM CT):** the game is not live, so no players have HP picks and no respec is needed.
  10. **Leave alone:** `RUGGED_TICK_CAP = 15` (`CombatConstants.cs:92`) stays unwired; future regen passives (`sustain_regen`, `deep_sustain`, `Moves.csv:50-51`) at most 3% of Core, and `deep_sustain` does not ship at 6%.
- **Dependencies:** **D-01** (Decided 2026-11-01: N).
- **Acceptance (r40 section 4, N column):**
  - `SpeciesHpTaper_MatchesFormula_BossesExcluded`: Cycle 0 Keyper 120, Blockwyrm 192; Cofi 168 unchanged.
  - Late (C5 IV5, 2 HP / 2 atk / 1 def picks) Keyper 157 / Blockwyrm 249; wall (5 HP picks) 166 / 264.
  - Maxed Blockwyrm (wall + 2x Titan Heart max roll) 318 HP, EHP 283; maxed tank regen per tick patience / Drip / PatchKit / barrier 11 / 14 / 19 / 35; Drip 4.4% of own MaxHP (Core HP 239).
  - Tank:fragile HP ratio about 1.60 (1.60 / 1.59 / 1.60 at C0 / late / wallDUR).
  - Stall: all-wallDUR field 1v1 over7 .059 (stall share <= 0.08); late 1v1 over7 .015; regen wall vs late field over7 .062; 3% EOT regen field on late+DUR bodies .059 (pass).
  - 1v1 by-turn-2 C0 / mid / late .382 / .331 / .191; 2v2 .882 / .853 / .743. M4 and M5 pass in every cell except the known 2v2 two-turn cells (2v2 burst is out of scope for HP, r40). Record these as the M6 baseline. Under D-02 (none given back) these are the ceilings every later WP is measured against.
  - Build round robin spread .042 without DUR, .061 with DUR; every build between .476 and .536.
  - (new) PvP and server load paths reject invalid loadouts (more than one Durability modifier per move, more than 2 passive moves).
- **Tests:** `hp_no_caps_sim.py` (r40, `CB_SNAP=<snapshot> python3 hp_no_caps_sim.py`), `hp_survivability_v1_check.py`, `walls_barriers_v3_check.py`, `passives_statuses_v4_check.py`. Update tests that assert the 5% HP pick or the 50% DUR clamp (`LeverBoardSystemTests.cs:257`, any `cyclePickHpPercent` assertions), heal/barrier/regen tests that expect `EffectiveMaxHP` scaling, and DUR modifier range tests for 8.1-a..e. (new) `CoreMaxHP` excludes picks and DUR; sustain sites read Core while %-max-HP damage reads Max; locked DUR roll remap by roll position; DUR's percent bonus is computed from the raw (pre-taper) base HP; `sustainAnchor` changes the balance hash.
- **Risks (r40 section 9):**
  - With the clamp gone, server-side loadout validation (`ModifierValidationService.cs:205-215`, one DUR per move; `MoveLoadoutSlotRules.cs:12`, 2 passives) is the only DUR bound. Any load path that skips validation (old saves, editor-made chainlings) could stack DUR.
  - Heals and barriers on HP-built tanks shrink in absolute terms (maxed Blockwyrm barrier 51 -> 35); mitigate with clear UI. Core vs Max is a new concept to teach.
  - Model limits: expected-damage clock, synthetic EOT regen. Playtest a maxed regen Blockwyrm mirror before shipping (modelled mirror over7 .173).
  - 2v2 burst unchanged (.85 at mid); out of scope for HP.
- **Open decisions:** none in the register. D-02 decided 2026-11-01 (A: none of N's gain given back; M6). The DUR base is decided: raw, pre-taper (item 2; Cronus, 2026-11-01 7:51 PM CT). The HP-pick respec is removed (item 9). No open items; the code read in item 4 is listed in section 9 (a).


### WP1: Drain timing, Rest and Memory Leak (no cap, no floor)

*(Retitled 2026-11-01. Was "Anti-stall guardrails and drain timing". The G1 cap and G2 floor were rejected by D-07 and D-08; their counterplay moves to WP8.)*

- **Issues:** AP-01 (timing half), AP-04, AP-06, G5 (Memory Leak). AP-03 (G1/G2) is rejected; G4 (Part 1.3) is superseded by WP8 (D-10).
- **Exact changes:**
  1. **Fee Collector timing (D-03 = TurnStart):**
     - Remove the `ApplyFeeCollectorDrains` call from `BuildActionQueue` (`CombatResolver.cs:1063`; the method is at `:7214`, with the `DrainFeeCollectorHolders` and `FirstLivingOpposingActor` helpers in `:7214–7278`).
     - Call it after the +2 regen and `ProcessStartOfTurnTriggersForTeam`, and before `CaptureBlockEligibilitySnapshot` (so before move selection), at **all three** turn-start sites:
       - `ExecuteTurnWithAI` (`:338–342`)
       - `ExecuteTurn2v2Internal` (`:379–383`)
       - `BeginTurn` (`:1285–1289`)
     - The target rule (highest-AP foe, ties to the faster foe, only if above the holder) is WP2 (D-04).
     - Update the `fee_collector` description (`Moves.csv:75`) to the D-03 text in section 3.
  2. ~~**G1 cap (D-07)**~~ **Rejected (D-07 = C):** no per-turn drain cap; `CombatApService.Drain` (`CombatApService.cs:101`) keeps flooring at 0 with no cap. Drain guards on the holder are designed in WP8.
  3. ~~**G2 floor (D-08)**~~ **Rejected (D-08 = C):** no 1 AP floor; drains may take a Chainling to 0 AP before selection. Zero-AP payoffs are designed in WP8.
  4. **Rest (D-09 = A plus cleanse; final 2026-11-01, (ii) dropped):**
     - On a committed `CombatAction.Pass` (UI: `CombatSelectionCoordinatorUGUI.cs:334`; engine: `case CombatActionType.Pass`, `CombatResolver.cs:1607`), clear `nextMoveApSurcharge` (`ChainlingInstance.cs:180`). No protected AP. Check first how much this adds over the existing expiry (`ExpireStaleNextMoveApAdjustments`, `ChainlingInstance.cs:235–241`); see the D-09 note.
     - **Plus one extra benefit: cleanse 1 (Cronus, 2026-11-01; decided, chemistry debuffs included per the WP8 follow-up):**
       - **(i) Cleanse 1, decided:** remove the most recently applied debuff on the resting Chainling, **including chemistry-applied debuffs such as Drained** (Cronus, 2026-11-01). Plumbing (PROPOSAL): `StatusProcessor.Cleanse(target, 1, turn)` (`StatusProcessor.cs:912`) walks `statuses` from the newest entry but removes only `General`-origin debuffs (`:919`), so Rest needs a variant that also accepts `Chemistry`-origin debuffs (for example an `includeChemistry` parameter). The `Cleanse:N` payload (`UtilityEffectExecutor.ApplyCleanse`, `:715`) and the `cleanse` move stay General-only. "Debuff" means a status whose definition has `isDebuff`. Taxed is the `nextMoveApSurcharge` field, not a status entry, and the first half of Rest already clears it, so the cleanse is always spent on a status. Removing Drained also removes its pending regen cut, because the cut reads the live status (`StatusProcessor.ResolveTurnStartRegenCut`, `:303–315`). Timing: when the Pass resolves in queue order, so it can catch a debuff landed earlier that turn. Why: it adds no damage and no AP, so it cannot shorten fights (D-02-safe). Card text (PROPOSAL): "Rest: skip your move. Clears Taxed and removes your most recent debuff."
       - ~~**(ii) +1 AP next turn**~~ **Dropped (Cronus, t118u, 2026-11-01 6:10 PM CT):** Rest has no +1 AP option, not even as an SR-WP8 arm. (It would have been an AP gift under D-02.) After this, `trickle_charge` (WP8 track 2) is the only +1-regen effect, and only after a 0-AP start.
  5. **Memory Leak (D-11):** `Moves.csv:95` `memory_leak` `RechargeTurns 0 → 2` (verified: 2 gives cast, one full blocked turn, castable again; see D-11 and section 7). Card text adds "1-turn recharge."
  6. ~~**G4 (D-10 A) audit only**~~ **Superseded (D-10):** new 1 AP spark moves are designed in WP8. The pool audit (pools with no 1 AP action: validape, cinislug, forkrook, hopoch, kodiax) is carried into WP8 as an input.
- **Dependencies:** WP0a (the PS-04 target fix). D-03, D-09, D-11 (all decided).
- **Acceptance:**
  - **M1 = 0** (passive / turn-start scope). Fee Collector never causes `LogNoApActionFailed`. Fizzles from a faster foe's active drain are allowed (D-33) and reported as M1b.
  - **M2 reported** (zero-AP exposure). No floor gate.
  - ~~`AntiStall_ProtectedOneApFloor_AndPerTurnDrainCap`~~ **Removed** (D-07, D-08 rejected the cap and floor).
  - (new) `FeeCollector_TurnStartDrainCanReachZero`: when the target foe has exactly 1 AP after regen and turn-start drains and the holder has less, the foe is drained to 0 before selection (no floor, D-08), and no picked move fizzles (none is picked yet).
  - `MemoryLeak_HasOneTurnCooldown`: cast on T1, not selectable on T2, selectable on T3; the victim reaches 4 AP on turn 3 (passer case).
  - `RestAction_ClearsTax` (renamed from `RestAction_ClearsTaxAndGrantsOneProtectedAp`; D-09 = A): a committed Rest clears `nextMoveApSurcharge`.
  - (new) `RestAction_CleansMostRecentDebuff`: with two debuffs applied X then Y, a committed Rest removes Y only, keeps X, and grants no AP; with no debuff it does nothing extra.
  - (new) `RestAction_CleansChemistryDebuff` (Cronus, 2026-11-01): with a General debuff X then Drained, Rest removes Drained and the next regen is the full +2; with Drained then a General debuff Y, Rest removes Y and Drained stays.
  - (new) `CleanseMove_StaysGeneralOnly`: the `cleanse` move and the `Cleanse:N` payload still skip chemistry debuffs.
  - ~~`RestAction_GrantsOneExtraApNextTurn`~~ **Removed** ((ii) dropped, D-09 final).
  - `FeeCollector_…BeforeSelection` (timing part).
  - The `ap_denial_endgame_check` infinite-lock cases (Memory Leak) are gone.
  - M4 passes.
- **Tests:** the EditMode tests above, (new) a regression asserting that turn-start code runs identically at all three sites, `ap_economy_tempo_v3_sim/check`, `ap_denial_endgame_check`.
- **Risk:**
  - Missing one of the three turn-start sites.
  - Without a cap or floor, stacked drains can still hold a Chainling at 0 AP for a turn or more; only Memory Leak's infinite lock is removed here. Watch M2 and M4 until WP8 ships counterplay.
  - D-09's Taxed clear may change little in play because Taxed already lapses (see the D-09 note); the cleanse covers that. Option (ii) is dropped.
- **Open decisions:** none for Rest: the cleanse (chemistry debuffs included) is the chosen default (Cronus, 2026-11-01); (ii) is dropped (Cronus, t118u, 2026-11-01 6:10 PM CT). r37 #8 no longer needs a waiver for G1/G2 (both rejected); for WP8's drain guards it is overridden by Cronus (conflict register).

### WP2: Drain archetypes

- **Issues:** AP-01 (target half), AP-02, AP-07, PS-04 (Automated Pressure half). AP-08 is rejected (D-13).
- **Exact changes:**
  1. **Proactive target (D-04 = A):** Replace `FirstLivingOpposingActor` (`CombatResolver.cs:7254`) in the Fee Collector path with a highest-current-AP selector over opposing active Chainlings, ties to the higher Speed. **Keep** the gate: drain only if that foe's AP is greater than the holder's.
  2. **Automated Pressure (D-05, new rule):**
     - `Moves.csv:163` `automated_pressure` (currently EndOfTurn `RandomStageChange`): rework to drain 1 AP from the **first** Chainling to target the holder each turn. Multi-target attacks count; "first" is resolution order.
     - Needs a resolution-time "targeted by a foe" hook; `PassiveTriggerPoint` (`CombatResolver.cs:4813–4827`) has no such trigger today. Apply the drain after the targeting foe has paid for its move (M1).
     - **2a. Reusable `OnTargeted` trigger (D-05 engine hook, Cronus 2026-11-01; design PROPOSAL):**
       - Add `OnTargeted` to `PassiveTriggerPoint` and dispatch it through `CheckPassiveTriggers`, like `OnAction` (`CombatResolver.cs:1979`).
       - **Fires when** a foe's action resolves with the holder among its resolved targets. This covers single-target, multi-target and AoE moves (the target list from `BuildResolvedTargetsForMove`, called at `:1944` for power moves; the utility/status branch needs the same call) and random-target picks once resolved. It fires once per action per targeted holder; a multi-hit move fires once, not per hit.
       - **Does not fire** for the holder's own actions, ally or self targeting, swaps, Pass, or non-action effects (status ticks, Fee Collector, Ember Wall retaliation, other passives).
       - **Resolution, not selection:** a foe that picked the holder but was KO'd, fizzled or lost its target before resolving does not trigger it. Only resolved targets count.
       - **Where in the action:** after AP payment (`TrySpendCost`, `:1875`), the `MoveUsed` event and target resolution, and before accuracy, damage and the move's own utility effects. So it fires on a miss or a blocked hit, and a drain it causes can never fizzle the move that triggered it (M1).
       - **Order:** actions resolve in queue order (priority, then Speed). Within one multi-target action, targeted holders are processed in resolved-target order (slot order). Each holder's passives fire for that holder.
       - **Bookkeeping:** the hook passes holder, targeting foe, move and turn, plus a per-holder `targetedCountThisTurn` that resets at turn start. Once-per-turn rules (Automated Pressure: "first foe") live in the consumer, not in the hook.
       - **First consumer:** Automated Pressure (drain the targeting foe 1 AP when `targetedCountThisTurn == 1`). Later consumers can be WP8 moves.
     - Update the description (section 3 text). The item stays out of pools.
  3. **Reactive toll (D-06 = B, on hit):**
     - `Moves.csv:49` `defensive_reflex` (Legendary; 20% mitigation plus `DrainAP:1` Self at end of turn): remove the self-drain; keep the 20% mitigation.
     - Add a once-per-turn rule: the first foe to **hit** the holder gets `Taxed` +1, using the existing `NextMoveAPSurcharge:1` payload (as `risk_marker`, `Moves.csv:155`). No new status. Not counted against any cap (D-07).
  4. **Transaction Tax (D-12 = A):** `Moves.csv:71` (the original cites `:157`): `StealAP:1` → `DrainAP:1`, keeping 1 AP, Epic. Card text "Target loses 1 AP."
  5. ~~**Packet Skim (D-13)**~~ **Rejected (D-13 = B):** Kitsauto's pool (`SpeciesMovePools.csv:7`) is unchanged; `packet_skim` (`Moves.csv:213`) stays in no pool.
- **Dependencies:** WP1 (the turn-start hook), WP0a (the PS-04 bug). D-04, D-05, D-06, D-12, D-33 (all decided).
- **Acceptance:**
  - `FeeCollector_DrainsHighestApFoeAtTurnStart_BeforeSelection`. **Turn 1 tie case (D-04): holder and both foes at 2 AP → no drain.** (new) tied-above case: two foes tied at the highest AP and above the holder → the faster one is drained.
  - (new) `AutomatedPressure_DrainsFirstFoeToTargetHolder`: only the first foe to target the holder that turn (resolution order, multi-target included) loses 1 AP, after paying; a second targeting foe loses nothing.
  - (new) `OnTargeted_FiresOncePerActionPerTargetedHolder`: single-target, 2-target AoE (both holders fire) and a 3-hit move (fires once).
  - (new) `OnTargeted_FiresAfterCostBeforeAccuracy`: fires on a miss and on a wall-blocked hit; the triggering move never fizzles from its consumer.
  - (new) `OnTargeted_NotFiredBySelfAllyOrPassiveEffects` and `OnTargeted_NotFiredWhenAttackerKoBeforeResolving`.
  - `ReactiveTaxToll_TaxesFirstAttackerOnly` (renamed from `ReactiveApToll_DrainsFirstAttackerOnly`): the first foe to hit is Taxed +1; a foe that targets and misses is not; the holder no longer loses AP.
  - `TransactionTax_DrainsWithoutSelfGain`.
  - ~~`Kitsauto_LearnsPacketSkim_AndKeepsUniqueTopSignature`~~ **Removed** (D-13 rejected).
  - `AutomatedPressure_DrainsFoeNotSelf`.
  - M1 = 0 (passive / turn-start scope); M1b and M2 reported.
  - M7 passes (no pool edits).
- **Tests:** the above, plus `ap_economy_tempo_v3_check`, `passives_statuses_v4_check`, `rarity_v2_impl_check`, `rarity_fit_check`.
- **Risk:**
  - Fee Collector, Automated Pressure and Defensive Reflex are in **no learn pools**, so the archetypes only reach play through Candy equips.
  - The live drain sources in pools are Drained, Memory Leak, Transaction Tax and Ember Wall.
  - The new `OnTargeted` hook is new, reusable engine surface (first consumer Automated Pressure); later consumers must each be checked for M1.
- **Open decisions:** none. r38 line 348 is overridden by D-05; the rarity plan holds (D-13).

### WP3: AP router (WP3a) and partner borrow (WP3b, held)

- **Issues:** AP-05.
- **WP3a, router rework (D-14 = A, D-15 = A):**
  - `Moves.csv:63` `ap_router` (Node, Uncommon, currently 2 AP, "Move up to 2 AP between any two allies."): set cost 1, grant +2 to an ally, Recharge 1 (authored `RechargeTurns = 2`, same semantics as D-11). Card text "Give an ally +2 AP. 1-turn recharge."
  - Decouple the gift from the paid cost in both places:
    - Transfer: `CombatResolver.ResolveAPTransfer` (about `:7326–7341`, which currently transfers `paidCost`).
    - Projection: `CombatActionEligibilityService.ResolveCommittedFasterGiftAp` (`:273`, body to about `:322`; the original calls it `ResolveProjectedSameTurnGiftAp` at `:294`). It adds the giver's effective cost only when the giver is faster and `giver.currentAP >= cost`.
  - Update the callers `CombatActionSelectorBridge.cs:614` / `:1050` and the test `ApCostLadderTests.cs:108–129` (line 124 asserts 2).
  - **No pool change (D-15):** AP Router stays Candy-only.
  - This is an AP gift (net +1 team AP): it must pass M6 (D-02) or carry an offsetting cost.
- **WP3b, partner borrow (D-16): HELD pending SR-D16 (section 5.1).** Not implemented until Cronus picks a timing variant from the sim. Fixed limits: max 1 AP per turn; the partner must have unspent AP. Variants under test: (a) borrow at selection, (b) borrow on cast as a fizzle safety net, (c) reserve at selection, take on cast (Grok's lean). Whatever ships needs a selection projection in `CombatActionEligibilityService`, execution in `CombatResolver`, and UI in the selector bridge.
- **Dependencies:** WP1 (turn-start hook), WP0b (baseline). D-14, D-15 decided; D-16 held.
- **Acceptance (WP3a):**
  - (new) `ApRouter_CostsOneGivesTwo` (also asserts the recharge blocks it for one full turn).
  - The updated `ApCostLadderTests`.
  - M1 = 0: a gift that the giver can't pay at execution must not fizzle the receiver's already-validated move, or the projection must refuse it.
  - M6 (D-02) passes in mid and late 1v1 and 2v2, or an offsetting cost is added.
- **Acceptance (WP3b, after SR-D16 only):** `PartnerBorrow_AllowsTurnOneThreeApHeavy`, plus the SR-D16 pass criteria.
- **Tests:** `ApCostLadderTests`, `ap_economy_tempo_v3_check`, `stack_2v2_sim`, `projected_meta_2v2_sim`.
- **Risk:**
  - The router gift shortens 2v2 fights (M6).
  - The projection and execution can disagree and cause a fizzle.
- **Open decisions:** D-16 (held, SR-D16). The rarity plan and r38 Q8 hold (D-15).

### WP4: Rider changes (no power raises)

- **Issues:** MC-02, MC-03, Part 1.4 #1–#2.
- **Decided scope (D-17 guide for riders only; D-18 no power raises):**
  - `Moves.csv:203` `cryo_ray`: slow chance 0.25 → 1.0 (D-19): Speed -2 always lands.
  - `Moves.csv:136` `deep_dig`: add `Self:MeleeDef:+1` (D-21). **Power stays 72** (D-18; the 80/82 raise is rejected).
  - `Moves.csv:201` `hammer_sync`: ~~add `GainAP:1:100%:SingleAlly`~~ **held (D-20)**; power stays 80 (D-18).
  - `Moves.csv:118` `fork_split`: **no change**. Power stays 56 (D-18; 62/64 rejected); no `Exposed` rider (D-23).
  - `Moves.csv:72` `volatile_shot` and `Moves.csv:107` `cinder_burst`: no change (D-18, D-22).
  - `Moves.csv:209` `bulwark_blow`: no change; stays 3 AP / power 50 (D-24).
- **Dependencies:** WP0b (taper baseline), WP0a (the AI-01 estimate, so the AI values heavies correctly). D-17..D-24 (decided or held).
- **Acceptance:**
  - ~~`HeavyMoves_ClearNonlinearVpaTarget` (3 AP median >= 22.0, 4 AP median >= 23.5)~~ **No longer a gate** (D-17, D-18). M3 is reported.
  - `CryoRay_SpeedDropIsCertain`.
  - (new) `DeepDig_GrantsSelfDefenseOnUse`: Deep Dig grants the user Def +1 (MeleeDef stage) and its power is still 72.
  - `BulwarkBlow_Unchanged_ThreeApPowerFifty` (D-24 = keep).
  - M6 (D-02) passes for the Cryo change; M4 for Deep Dig's Def +1.
  - M7 unchanged (no rarity edits).
- **Tests:** `move_cost_curve_v3_sim/check`, `burst_ceiling_v1_check`, `type_chemistry_v3_check`, `species_balance_v1_check`, `proposal_stack_check`.
- **Risk:**
  - Cryo's certain slow shortens fights slightly (speed control).
  - Without power raises the r35 VPA decline by cost stays; heavies rely on riders.
- **Open decisions:** D-20 (held). r35 #9 / #10 and r37 #6 are now consistent with the decisions; r37 line 485 is overridden for Cryo by D-19.

### WP5: Heavy Overcharge (parked)

**Parked: D-25 held, D-26 N/A.** Nothing in this WP is approved for implementation. The original scope is kept for reference only.

- **Issues:** MC-01, Part 1.4 #3.
- **Scope if D-25 is revived:** In the signature chemistry application path (`SignatureChemistryRules`), when the move's base `apCost >= 3`, apply an upgraded signature (wording per D-26 at that time).
- **Constraints if revived:** must pass M6 (D-02); a Bot "drain now" upgrade would be an active drain and falls under D-33; r38 line 304 still advises against it.
- **Tests if revived:** `HeavyOvercharge_ThreeApAdvantageUpgradesSignature`, `signature_live_v1_check`, `type_chemistry_v3_check`, `burst_ceiling_v1_check`, `proposal_stack_check`.
- **Open decisions:** D-25 (held).

### WP6: Passive fixes (no spread)

- **Issues:** PS-01. Passive distribution (Part 1.2 #3) is rejected for this round (D-27).
- **Exact changes:**
  - **PS-01:** `Moves.csv:56` `low_ap_surge`: change the condition `APAtMost:1` → `APAtMost:2`. `Moves.csv:57` `low_ap_burst` **keeps `APAtMost:1`** (requested 2026-11-04, confirmed by Cronus 2026-11-06): it fires at 1 AP or less after regen, so only a cut or drained regen opens it. Pinned by `CombatIssuesMasterV3Wp6Tests.LowApBurst_GainsOneApNotThreeSpeed`.
  - **Low AP Burst payload (D-28 = A):** Speed +3 → `GainAP:1`. Candy-only (no pool). Card text per section 3.
  - ~~**Passive spread (D-27)**~~ **Rejected:** no `SpeciesMovePools.csv` edits for passives.
  - **Uplink** (`Moves.csv:211`): no trigger expansion (D-27).
- **Dependencies:** WP0a, WP1. D-27, D-28 (decided).
- **Acceptance:**
  - `LowApSurge_FiresWhenRegenLeavesTwoAp`.
  - `LowApBurst_GainsOneApNotThreeSpeed`.
  - M6 (D-02) passes with Low AP Burst's +1 AP, or it carries an offsetting cost.
  - M7 passes (no pool edits).
- **Tests:** `passives_statuses_v4_sim/check`, `rarity_v2_impl_check`, `rarity_fit_check`, `rarity_v2_decisions_check`.
- **Risk:** With drains allowed to reach 0 (D-08), Low AP Surge's `APAtMost:2` gate and Low AP Burst's `APAtMost:1` gate fire more often; they overlap with WP8's zero-AP payoffs, so WP8 must design around them.
- **Open decisions:** none. The rarity plan and r38 Q8 hold.

### WP7: AI updates

- **Issues:** AI-03 (AI-01 is in WP0a). AI-02 is rejected (D-29 = C).
- **Exact changes:**
  - **AI-03 (D-30 = A):** In `UtilityStatusAI.cs`, replace the flat +30 Utility bonus with payload scoring for GainAP, DrainAP, Steal and Transfer (by actual AP effect). Score Taxed or `risk_marker` as 0 on targets that are already Taxed.
  - ~~**AI-02** bank rule~~ **Rejected (D-29 = C):** the wild CPU does not bank AP.
  - The AI must also see the reworked router (WP3a) through AI-03 transfer scoring. Borrow (WP3b) is held.
- **Dependencies:** WP0a (AI-01), WP1–WP3a (the AP rules the AI scores against). D-29, D-30 (decided).
- **Acceptance:**
  - `UtilityAi_DoesNotRecastTaxOnAlreadyTaxedFoes`.
  - ~~`AiHeavyBank_BanksOnTurnOneWhenHeavySwingsTurnTwo`~~ **Removed** (D-29 = C).
  - (new) `AggressiveAi_StillNeverBanks`: the wild CPU never chooses Pass to bank.
  - `ai_decision_quality_v3_check` shows a lower boss throw rate than 64% of 1v1 decisions.
  - M4–M6.
- **Tests:** `ai_decision_quality_v3_sim/check`.
- **Risk:** Low; better AP scoring may raise AI burst slightly (watch M6).
- **Open decisions:** none. Consistent with r34 Q1.

### WP8: Anti-drain counterplay kit (drafted 2026-11-01, PROPOSAL)

*(Added 2026-11-01 from D-07, D-08 and D-10; drafted 2026-11-01 from Cronus's WP8 answers; second follow-up recorded 2026-11-01.)* **Status: PROPOSAL, pending SR-WP8 (section 5.1).** Cronus decided the shape: the D-10 roster, two drain guards (D-07), Rest's extra benefit (D-09), the `OnTargeted` hook (D-05, WP2) and the Defensive Reflex change (D-06). **Second follow-up (Cronus, 2026-11-01), Decided:** Double-Spend Guard stays a passive; the Memory Leak landing rule (track 1); Rest's cleanse includes chemistry debuffs (WP1 item 4); Walls reduce `core_drill` after the 10% (track 3); `packed_shot` and `splinter_shot` stay at power 19 (VPA 19.84, Uncommon) for now, pending SR-WP8; every new move and passive is Candy-only, with no pool placement and no displaced moves; zero-AP payoffs are designed in this pass (track 2). **Third follow-up (Cronus, t118u, 2026-11-01 6:10 PM CT), Decided:** (1) the zero-AP payoffs are the 3 moves, with `last_spark` replaced by Lossless Spark (`lossless_spark`: Compressed, power 32, Legendary, 0 AP), and both passives are dropped; (2) zero-AP-gated moves ignore Taxed, always cost 0 and stay usable however far drains pushed the Chainling; (3) Rest (ii) is dropped; (4) the secondary-type equip question is dropped and dual-typing is to be removed later (Deferred); (5) a server-side equip check by type is approved; (6) Drain Firewall is renamed Double-Spend Guard (`double_spend_guard`); (7) `crystal_focus` gets the real 0 AP gate. **Fourth follow-up (Cronus, t120u, 2026-11-01 7:40 PM CT), Decided:** (1) every 0-cost move ignores AP denial (track 2); (2) Candy rarity is weighted by the Ultra curve once tier-weighted Candy settlement ships, a separate step outside this master (track 3 dependency note); (3) the name Double-Spend Guard is final; (4) no stored loadouts to audit (the game is not live); equipped moves are rechecked when entanglement or mutation changes a Chainling's type (track 3; the entanglement case is refined by the fifth follow-up); (5) no fallback levers for Lossless Spark or Trickle Charge (measured and reported only); (6) Lossless Spark is melee contact with 95 accuracy. **Fifth follow-up (Cronus, 2026-11-01 7:51 PM CT), Decided:** entanglement happens only upon encounter, so the loadout is formed and type-checked then; a future entangler item (out of scope) requires the whole loadout unequipped first, or applies automatically if no moves are bound; the mutation recheck outcome stays PROPOSAL (track 3). Every ID, name, number, rarity and card text below is **PROPOSAL** (Grok, 2026-11-01) unless marked Cronus. Nothing is approved for implementation until SR-WP8 reports and Cronus decides.

- **Why:** Cronus rejected a global drain cap (D-07) and a 1 AP floor (D-08), so drains can stack to 0 AP. Counterplay comes from kit choices instead of global rules.
- **Tracks:**
  1. **Drain guards (D-07):** Double-Spend Guard (passive; form decided) and Keepalive; specs and the turn-start order below.
  2. **Zero-AP payoffs (D-08):** 3 moves (`lossless_spark`, `trickle_charge`, `backtrace`), picked by Cronus 2026-11-01; both passives dropped; `crystal_focus` gets the same gate. Numbers pending SR-WP8.
  3. **New 1 AP moves (D-10):** roster below (7 moves), all Candy-only.
  4. **Rest extra benefit (D-09):** cleanse, chemistry debuffs included (decided, final; (ii) dropped); specified in WP1 item 4; sim-checked here.
  5. **Server-side equip check by type (Cronus, 2026-11-01):** the server validates every equip by type, mirroring the client rule (track 3, server equip check).
- **Constraints:**
  - **D-02 / M6:** anything that adds damage or AP must be fight-length-neutral by sim or carry an offsetting cost.
  - **Pricing (D-10, Cronus 2026-11-01):** price new 1 AP moves in line with the existing 1 AP moves. Any move above the learnable 2 AP median (18.92) must be shown sim-neutral (M3, M6).
  - **Rarity and placement (Cronus, 2026-11-01):** every WP8 move and passive is Candy-only. None goes into a species learn pool and none displaces an existing move, so the rarity plan's pool rules (the 3+1+strict-signature band, starter signatures, type profile and role, Ghost/Cofi, Validape/Kitsauto membership) are untouched, no exceptions are needed, and M7 should show no change. Equip eligibility follows the existing type rule (typed moves on Chainlings whose primary or entangled type matches, any type on Meme-primary Chainlings, plus per-species off-type exceptions and exclusive moves; typeless on any; verified in track 3). It will also be enforced server-side (Cronus, 2026-11-01).
  - **D-27 and D-10 placement:** WP8 passives and moves are all Candy-only.
  - **No caps (principle):** drain guards are holder-only move effects; no global cap, floor, clamp or knee.
  - **r37 #8 is overridden by Cronus for the drain guards** (conflict register). Still avoid new named statuses where a flag or window works.
  - Must not reintroduce post-selection fizzles from passives or turn-start effects (M1). Must not create a new repeatable lock (M2, M4).

#### Track 3: New 1 AP moves (D-10)

**Existing damaging 1 AP moves (verified against live `Moves.csv`; Cronus's count of 3 is correct):**

| Move | `Moves.csv` line | Type | Rarity | Contact | Power / Acc | Tempo-VPA (mid board) | In pools |
|---|---|---|---|---|---|---|---|
| `baseline_jab` Quick Jab | 4 | None | Common | Melee | 16 / 95, priority | **16.62** | rattlestake, crackett |
| `rapid_strike` Rapid Strike | 117 | Forked | Rare | Melee | 24 / 95, priority | **24.69** | none |
| `lean_hit` Lean Hit | 156 | Compressed | Rare | Melee | 25 / 95 | **25.67** | humpacked |

- VPA is r35 tempo-VPA: expected damage on the mid board (hp 136, Melee 60/54, Ranged 56/50) over the 0.85–1.0 roll, 6.25% crit at 1.5x and accuracy, with no chemistry, divided by AP. It comes from `move_cost_curve_v3_check.py` rerun on the live CSVs (98 PASS).
- Reference medians (live): learnable 1 AP 21.15 (n=2), 2 AP **18.92**, 3 AP 19.06, 4+ AP 18.28. Typed 1 AP 25.67 (n=1), typed 2 AP **20.60**. By rarity: Common 17.78, Uncommon 18.28, Rare 23.92, Epic 20.46, Legendary 28.67.
- **Pricing rule (PROPOSAL):** Common at the Quick Jab line (16.6–17.8 VPA), at or under the 2 AP median. Uncommon at 19.8, between Quick Jab and the Rare line and under the typed 2 AP median, but above 18.92, so SR-WP8 must show it is sim-neutral. No new plain Rare hitter at the 24.7–25.7 Rare line: two already exist, and more of them is the biggest D-02 risk.

**Proposed roster (all PROPOSAL; all Candy-only, with no learn-pool placement and no displaced moves, Cronus 2026-11-01):**

| # | ID | Name | Type | AP | Contact | Power / effect | Acc | VPA (mid) | Rarity | Card text | Availability and who can equip |
|---|---|---|---|---|---|---|---|---|---|---|---|
| (a) | `packed_shot` | Packed Shot | Compressed | 1 | Ranged | 19 (stays for now, Cronus 2026-11-01; pending SR-WP8) | 95 | 19.84 | Uncommon | "A cheap, steady ranged shot." | Candy-only; Compressed Chainlings (equip rule below) |
| (b1) | `ember_flick` | Ember Flick | Burned | 1 | Ranged | 17 | 95 | 17.78 | Common | "A quick flick of embers." | Candy-only; Burned Chainlings |
| (b2) | `splinter_shot` | Splinter Shot | Shard | 1 | Ranged | 19 (stays for now, Cronus 2026-11-01; pending SR-WP8) | 95 | 19.84 | Uncommon | "A fast, precise shard shot." | Candy-only; Shard Chainlings |
| (b3) | `stake_tap` | Stake Tap | Staked | 1 | Melee contact | 17 | 95 | 17.65 | Common | "A quick, low-cost strike." | Candy-only; Staked Chainlings |
| (c1) | `quick_shot` | Quick Shot | None | 1 | Ranged | 16 | 95 | 16.72 | Common | "A quick ranged poke." | Candy-only; any Chainling (typeless) |
| (c2) | `twin_tap` | Twin Tap | None | 1 | Melee contact | 8 x 2 (always 2 hits) | 95 per hit | 17.02 | Common | "Strikes twice." | Candy-only; any Chainling (typeless) |
| (d) | `core_drill` | Core Drill | Mined | 1 | Melee contact | 10% of the target's full max HP, then reduced by Walls and mitigation (see below) | 95 | 13.3 on the mid board with no wall (depends on target) | **Epic** | "Deals 10% of the target's max HP, reduced by Walls and damage reduction. Ignores Attack and Defense." | Candy-only; Mined Chainlings |

- **Type choices for (b), with rationale (Burned, Shard, Staked):** every type except Forked and Compressed lacks a damaging 1 AP move today.
  - **Burned** (DoT aggressor) has no 1 AP action in cinislug's pool. A cheap chip fills AP around Cinder Burst (3) and Hype Burst (2). No Burn rider, because chemistry statuses are Signature-only.
  - **Shard** (precision single-target aggressor) is a single-target ranged hit. Marrowhead has no damaging 1 AP move.
  - **Staked** (sustain leech wall) gets a cheap finisher for wall species, which helps close stalled wall fights (M4). The leech rider is deliberately left off, because extra sustain on a wall lengthens fights.
  - **Not picked:** Mined takes the tank-shredder instead. Node (team coordinator) has one species, Validape, so a Node move would reach only one Chainling. Frozen, Bot and Glitched 1 AP hits would carry Speed, AP or defense riders that are riskier at 1 AP. Encrypted and Gas already own drain tools at 1 AP.
- **Why (a) is ranged:** the existing Compressed 1 AP is melee (Lean Hit). A ranged version fits "precision efficiency" and gives contact-free Compressed builds a 1 AP option.
- **Twin Tap notes:** each hit is a separate hit. The first hit breaks a Wall or Barrier, per-hit `OnHit` effects and contact retaliation can trigger twice, and its VPA includes the +1 per-hit flat (8 x 2 prices at 17.02 vs 16.62 for a single 16).
- **Coverage (changed 2026-11-01):** no learn pool changes. The pools with no 1 AP action (validape, cinislug, forkrook, hopoch, kodiax) stay as they are; those Chainlings get a 1 AP move only from Candy, and only one their equip rule allows (the typeless `quick_shot` and `twin_tap` fit every Chainling).
- ~~**Optional, needs an exception:** `rapid_strike` onto forkrook.~~ **Withdrawn (2026-11-01):** no pool changes in WP8, so no exception is proposed.
- **No swaps (Cronus, 2026-11-01):** no existing move is displaced. M7 is rerun only to confirm that no pool changed.

**Candy-only placement and the equip rule (verified 2026-11-01):**

- **How the new moves reach players:** `CombatServerTablesExporter.BuildKnownPools` (`CombatServerTablesExporter.cs:183–186`) builds the Candy pool with `BuildCandyOnlyPool` (`:225–242`): every player-obtainable move (`MoveAvailability.IsPlayerObtainable`, `MoveAvailability.cs:25`) that is not tagged `NO_CANDY` and is not in any species' `learnableMoves`, `exclusiveMoves` or `flagshipMove`. A new move with no pool placement therefore joins the Candy pool automatically. `KNOWN_POOL_HASH` (`:209`, `ComputePoolHash` `:253`) changes, so `Supabase/functions/_shared/known_pool.generated.ts` (135 entries today, rechecked 2026-11-01) must be regenerated and deployed with the server tables.
- **Candy rarity (Decided, Cronus, t120u, 2026-11-01 7:40 PM CT): weighted by the Ultra curve.** Every Candy tier, Legendary included, is weighted 64% Common / 25% Uncommon / 9% Rare / 1.7% Epic / 0.28% Legendary / 0.02% Mythic, and the move is then picked within its tier, so a WP8 move's rarity sets how often a Candy pull gives it. The earlier "rarity on a Candy-only move is only a card label" reading is withdrawn. Verified state (2026-11-01):
  - **On-chain tier roll, deployed on devnet:** the VRF tier roll `roll_tier` (program `lib.rs:2771–2783`), with odds set by `update_roll_odds` (`lib.rs:1295–1339`). The Known `RollOdds` account `CVCKchtRhzva72kXLS45cE1pQJr22H9KkQGr9bXySPg3` is at `odds_version` 2 with the Ultra weights 640000 / 250000 / 90000 / 17000 / 2800 / 200 ppm, and its `pool_hash` (`a73693d8…7067`) equals the local `KNOWN_POOL_HASH`.
  - **Candy path today, still uniform:** `ownership_roll_known` → `deriveKnownResult` (`ownership_spine.ts:474–475`) picks `KNOWN_POOL[readU32(digest, 0) % KNOWN_POOL.length]` over the whole pool from HMAC entropy and never calls the VRF. `known_pool.generated.ts` has no rarity field. `KNOWN_RARITY_WEIGHTS_v1.md:5` marks server settlement, per-tier pools and the Unity reveal as "Not started", and the deployed edge function (v44, Oct 28) has only the 10 baseline moves. The local pool has 135 entries.
  - **Per-move odds once tier settlement ships (2026-11-01 investigation):** Lossless Spark (Legendary, 1 of 11) about 1 in 3,929 pulls; `core_drill` (Epic, 1 of 24) about 1 in 1,412; a Common move about 1 in 53. Until then a pull is uniform over the pool: WP8 adds 12 Candy-only entries (7 here, 2 guards, 3 zero-AP moves; `power_save` and `backpressure` are dropped; `crystal_focus` is already in the pool), so 135 + 12 = 147 entries at 1/147 each.
  - **Dependency, out of scope here (Cronus, t120u):** WP8's rarity labels assume tier-weighted Candy settlement per `KNOWN_RARITY_WEIGHTS_v1`, which is a separate step tracked outside this master. This plan does not scope that work. Touch point: regenerating the pool for WP8 changes `KNOWN_POOL_HASH`, which today matches the on-chain `pool_hash`.
- **Equip rule, Cronus vs code** (`SpeciesMoveEquipRules.Evaluate`, `SpeciesMoveEquipRules.cs:13–58`; called by `ChainlingLoadout.CanEquip`, `ChainlingLoadout.cs:135`, `Evaluate` call `:143–151`; equip panel `ChainlingMoveEquipPanel.cs:160`, `:401`, `DescribeFit` `:474`):

| Rule part | Cronus (2026-11-01) | Code | Match? |
|---|---|---|---|
| Typeless move | Any Chainling | Valid for any species (`:40–41`) | **Matches** |
| Typed move, primary type | Any Chainling of that type | Valid when the move type equals the species' primary type (`:43–44`) | **Matches** |
| Typed move, secondary type of a dual-type Chainling | **Question dropped (Cronus, t118u, 2026-11-01 6:10 PM CT):** dual-type Chainlings should not exist; dual-typing is to be removed in a future work item (section 6, Deferred) | Not valid: `SpeciesMovePoolRulesTests.cs:35` pins that the kodiax test fixture (secondary Gas set at `:21`) cannot equip a Gas move. No shipped species has a secondary type: all 19 `Assets/Data/Combat/ChainlingSpecies/*.asset` have `secondaryType: 0` (line 19) | **Not relevant** (no change; the server check mirrors the code and ignores the secondary type) |
| Entangled type | Counts (Cronus, 2026-11-01: equip by type, entangled included) | Also valid (`:46–47`; test `:33`) | **Matches** |
| Meme-primary species | Counts (Cronus, 2026-11-01) | Equips any type (`:49–50`; test `:42`) | **Matches** |
| Per-species off-type exceptions | — | Each species may list 1–2 off-types that also equip (`:52–53`; test `:34`) | Extra permission in code |
| Exclusive moves | — | A move in another species' `exclusiveMoves` equips only on that species (`:28–38`) | Not relevant: no WP8 move is exclusive |
| Otherwise | — | `TypeIncompatible` (`:55–57`) | — |

- **Server gap: fix decided (Cronus, t118u, 2026-11-01 6:10 PM CT).** No type check exists server-side today: `prepareLockedParty` (`Supabase/functions/_shared/pvp_party.ts:165–187`) checks only boss-only moves (`:175`) and a known AP cost (`:176–177`), and the equip write path (`profile_set_loadout` → `profile_set_loadout_atomic`) checks ownership and slots but not type. The plan is below (server equip check).
- **No client equip code change is needed** for the WP8 moves; the rule already covers them.

**Server equip check by type (Decided: yes (Cronus, t118u, 2026-11-01 6:10 PM CT); design PROPOSAL):**

- **Rule (Cronus):** validate by the Chainling's TYPE, not its species ID, because entangled Chainlings and Meme-type Chainlings exist. The server mirrors `SpeciesMoveEquipRules.Evaluate` (`SpeciesMoveEquipRules.cs:13–58`) step for step, in the same order:
  1. Exclusive moves: a move in another species' `exclusiveMoves` equips only on that species (`:28–38`).
  2. Typeless move (`baseType` None): valid on any Chainling (`:40–41`).
  3. Move type equals the species' primary type (`:43–44`).
  4. Entangled specimen whose `entangledType` equals the move type (`:46–47`). Entangled type is per Chainling, not per species (`ChainlingLoadout.cs:45`).
  5. Meme-primary species: any type (`:49–50`). Ghost is the Meme-primary species today (`Ghost.asset:18`, `primaryType: 14`).
  6. Per-species off-type exceptions (`:52–53`; `offTypeMoveExceptions`, `SpeciesDefinitionSO.cs:87`, at most 2 per `:139`). Non-empty today on Balloom, Crackett, Hopoch, Kodiax and Marrowhead (line 27 of each species asset).
  7. Otherwise reject (`TypeIncompatible`, `:55–57`).
  The secondary type is not read (as in the client code today; dual-typing is deferred for removal).
- **Shared rule data, so client and server cannot drift:** add an `equip_rules.generated.ts` output to `CombatServerTablesExporter.BuildCurrentTables` (`CombatServerTablesExporter.cs:42–56`, next to `move_ap.ts`, `move_flags.generated.ts`, `known_pool.generated.ts` and `stamp_rules.generated.ts`). It holds, per species, `speciesId`, `primaryType`, `offTypeMoveExceptions` and `exclusiveMoves`; per move, `moveId` and `baseType`; the entangled type name → enum map (hand-written today in `pvp_party.ts:23`, used at `:160`); and an `EQUIP_RULES_HASH`. The exporter already writes both mirrors (`Supabase/functions/_shared` and `Supabase/supabase/functions/_shared`, `:16–17`) with the `manifestHash` header (`:48`). It should also write a golden-vector file (every species x move x {not entangled, entangled as each type}, with the C# `Evaluate` result) that both test suites read.
- **Where the server checks (every load path):**
  - **Equip write:** `profile_set_loadout` (`Supabase/functions/profile_set_loadout/index.ts`, RPC call at `:45`). The SQL function `profile_set_loadout_atomic` (`Supabase/migrations/20261013234258_unified_move_inventory.sql:403`) checks ownership, slot, seal, escrow, duplicates and the 2-passive cap, but not type. Check in the edge function before the RPC (the RPC is granted to `service_role` only, `:582`), or in SQL from a generated table. New error `move_type_incompatible` (add it to `statusFor`, `index.ts:68`).
  - **Starter commit:** `profile_commit_starter` (`move_ids`, `index.ts:19`).
  - **PvP lock:** `prepareLockedParty` (`pvp_party.ts:165–187`), next to the boss-only (`:175`) and AP-cost (`:176–177`) checks; reject with `party_move_type_incompatible`. The wire row already has `speciesId`, `isEntangled` and `entangledType` (`:159–160`). It is the backstop for any load path that skips the write check.
  - **Battle service:** `backend/Chainbound.BattleService` reads `manifests/gameplay-manifest.json` (species with `primaryType` / `secondaryType`, `ServiceModels.cs:72`). If it accepts party move lists, it validates against the same exported data (to verify); `AuthoritativeGameplayManifestExporter` (`:352`, `:673`) would add the exceptions and exclusive moves.
- **Hashes and the known pool:** `KNOWN_POOL_HASH` does not depend on the equip table (the pool is "player-obtainable and in no species list", `BuildCandyOnlyPool` `:225–242`), but it changes anyway when the WP8 moves land (147 entries). `EQUIP_RULES_HASH` changes whenever a species' type, exceptions or exclusive moves change, or a move's type changes. Publish it where the client can compare it (for example alongside the PvP config; where that config is served is to verify), so a client whose local rules differ refuses to queue instead of failing at lock. Every Candy-only move is in `KNOWN_POOL`, so any player can own any of them; the server type check, not ownership, is what stops an off-type Candy equip.
- **Existing data (Decided, Cronus, t120u, 2026-11-01 7:40 PM CT):** the game is not live, so there are no stored player loadouts to audit or migrate. The audit step and its failure-handling question are dropped; dev and test loadouts are simply rejected by the new checks on first use.
- **Type change and the loadout (recheck Decided, Cronus, t120u, 2026-11-01 7:40 PM CT; entanglement rule Decided, Cronus, 2026-11-01 7:51 PM CT; mutation outcome PROPOSAL):**
  - **Entanglement (Decided, Cronus, 2026-11-01 7:51 PM CT):** for now entanglement happens only upon encounter, so the Chainling's loadout is determined at that moment. The type check (the equip rule above, on the client via `ChainlingLoadout.CanEquip`, `ChainlingLoadout.cs:135`, and on the server via the shared evaluator built from `equip_rules.generated.ts`) runs when the loadout is first formed, by the entangled type; there is no existing loadout to invalidate. This replaces the earlier PROPOSAL for the entanglement case (unequip ineligible moves, keep them owned, flag the loadout), which is withdrawn for entanglement.
  - **Future "entangler" item (future, out of scope; Cronus, 2026-11-01 7:51 PM CT):** a later item may allow entangling an existing Chainling. If that ships, entangling requires all moves (the whole loadout) to be unequipped first, or happens automatically if no moves are bound to the Chainling. Not designed or scoped in this master (section 6).
  - **Mutation (recheck Decided, Cronus, t120u, 2026-11-01 7:40 PM CT; outcome PROPOSAL):** whenever a mutation changes a Chainling's type (its primary type), its equipped moves are rechecked against the equip rule above, on the client and on the server, as part of the same change. Cronus has not addressed the outcome for this case.
    - **Default outcome (PROPOSAL, the simplest):** every now-ineligible move is unequipped (it stays owned and goes back to inventory) and the loadout is flagged, so the UI can say which moves came off and why ("Type changed: N moves unequipped"). Eligible moves stay in their slots and nothing is auto-equipped. The PvP lock check still rejects anything that slips through.
    - **Suggestion only (Grok, not decided):** Cronus's entanglement rule could carry over to mutation: a type-changing mutation would require the whole loadout to be unequipped first, or apply automatically if no moves are bound, so the recheck becomes a guard that never has to unequip anything. Cronus to confirm either this or the default above (section 9 (a)).
  - **To locate at implementation:** the client and server code paths that form a Chainling's loadout when it is entangled on encounter, and those that apply a type-changing mutation (not yet referenced in this file).
  - **Tests:** (new) `EquipCheck_EntangledOnEncounter_LoadoutFormedByEntangledType` (C#: a Chainling entangled as Burned on encounter can have `ember_flick` in its first loadout, and an off-type typed move is rejected at that point); (new) `EquipRecheck_OnMutationTypeChange_UnequipsIneligibleAndFlags` (C#, tests the PROPOSAL default: a Burned-primary Chainling with `ember_flick` equipped is mutated to another type; `ember_flick` is unequipped and still owned, the loadout is flagged, typeless moves stay; rewrite if Cronus picks another outcome); (new) Deno `equip_recheck_on_mutation_test.ts` (the server change returns the unequipped list, and the stored loadout then passes `prepareLockedParty`).
- **Tests:**
  - C# (exporter, EditMode): `EquipRulesExport_MatchesSpeciesMoveEquipRules` (every golden vector equals `SpeciesMoveEquipRules.Evaluate`) and `EquipRulesExport_HashStable` (same data, same hash; a changed exception changes it).
  - Deno: `equip_rules_test.ts` (the server evaluator returns every golden vector's result: typeless, primary, entangled, Meme, off-type exception, exclusive owner and reject); `pvp_party` test (`prepareLockedParty` rejects an off-type typed move with `party_move_type_incompatible` and accepts the entangled and Meme cases); `profile_set_loadout` test (`move_type_incompatible`); a mirror parity test that both `_shared` copies are identical (next to `known_pool_parity_test.ts`).

**Dual-type: Deferred for removal (Cronus, t118u, 2026-11-01 6:10 PM CT).** Cronus's intent: dual-type Chainlings should not exist, and dual-typing will be removed in a future work item (not WP8). No shipped species uses it: all 19 `Assets/Data/Combat/ChainlingSpecies/*.asset` have `secondaryType: 0`, and the equip rule does not read it, so WP8 and the server check need nothing from that work item. Where it still appears (git grep, 2026-11-01): data model `SpeciesDefinitionSO.cs:58`, `ChainlingInstance.cs:31`, `:288`, `:481–482` (the type list, which chemistry reads; `CombatChemistryReactionRedesignTests.cs:211` sets a secondary Encrypted defender), `ChainlingLoadout.cs:40`, `:98`, `CombatForensicLogModels.cs:341`; engine `CombatFactory.cs:30`, `:210`, `RosterSlotUtility.cs:117`, `:161`, `CombatResolver.cs:792`, `DamageCalculator.cs:404–405` (same-type bonus, inactive while `enableStab: 0`, `CombatResolverConfig_Default.asset:24`), `CombatRulesetSO.cs:71–81` (ruleset eligibility), `SpeciesDatabaseSO.cs:31` (species-by-type lookup); export and server `AuthoritativeGameplayManifestExporter.cs:352`, `:673`, `backend/Chainbound.BattleService/ServiceModels.cs:72`, `gameplay-manifest.json` (19 fields, none nonzero); UI `ChainlingMoveEquipPanel.cs:275`, `:343–345`, `StarterOption.cs:75`, `StarterSelectionUI.cs:49–50`, `:543–544` (the badge is already hidden), `ChainlingPartyColumnShell.cs` (16 hits), `ChainlingPartyColumnSummary.cs`, `ChainlingPartyDetailDisplayUtility.cs`, `ChainlingPartyEntryViewLayout.cs`, `ChainlingsPartyColumnVisualSyncEditor.cs`; tests `SpeciesMovePoolRulesTests.cs:21`, `:35`, `ChainlingPartyColumnVariantTests.cs:497–530`.

**Tank-shredder `core_drill` (D-10, Cronus: "1 typed attack, at 1 AP, that hits for 10% of the opponents max HP"; details PROPOSAL):**

- **Type: Mined.** The Mined profile is "Ramp attacker. Crashes tanks; spikes into soft typings." Mined has ChemAdv over Block and Staked (the wall types), plus Gas, Encrypted and Frozen. Fixed %-max-HP damage that ignores Defense literally "crashes tanks".
  - Runners-up: Compressed (beats Block, Encrypted, Frozen; already gets (a)) and Glitched (defense corruption).
- **Rarity: Epic.** It is rarer than the Rare 1 AP line and sits below Legendary. It is Candy-only, so the species-pool learn weight (0.28 vs 1.00 for Common) does not apply; its Candy odds come from the Ultra curve's Epic tier (1.7%): about 1 in 1,412 pulls (1 of 24 Epics) once tier-weighted Candy settlement ships (Candy rarity note above; today's Candy path is still uniform).
- **Damage rule (Cronus, 2026-11-01: walls reduce it; formula and rounding PROPOSAL):**
  - **Step 1:** `raw = 0.10 x target EffectiveMaxHP`, using full max HP, not Core HP (D-01 (5)). Not rounded.
  - **Step 2:** `mitigated = raw x (1 - M)`, where `M` is the target's combined mitigation for a melee contact hit from the normal `CalculateMitigation` path (`DamageCalculator.cs:181–197`, `:455–496`): an active melee Wall (Ice Wall 40%, Ember Wall 50%), `IncomingDamageMitigation` that covers contact (for example Defensive Reflex 20%), Armor and any other live mitigation source, combined exactly as for any other hit (surviving fractions multiply). Ranged-only Barriers (Barrier Wall 25%, Vapor Barrier 30%) and projectile-only mitigation (`firewall_passive`) do not apply, because `core_drill` is melee contact.
  - **Step 3:** round once at the end, to the nearest whole number with halves up, minimum 1. No rounding between steps. (Normal hits floor at the end, `DamageCalculator.cs:218`; rounding to nearest keeps the unwalled hit equal to the 10% figure. SR-WP8 may switch to floor.)
  - Ignores Attack, Defense, stat stages, the damage roll, crits and the type/chemistry multiplier. The power-based mitigation floor (`:199–206`) computes 0 for a power-0 move and has no effect.
  - The 95 accuracy applies, so Evasion applies.
  - A Wall blocks 1 hit and breaks on it, as for any melee hit; Ember Wall's retaliation still drains the attacker 1 AP.
- **Chemistry interaction (PROPOSAL):** chemistry is Signature-only and `core_drill` is not a signature, so it applies no reaction. ChemAdv and ChemDis do not scale its damage. If it is ever made a signature, the reaction would apply on an advantage hit as normal, but the damage would still not scale.
- **Engine:** no %-max-HP damage payload exists for moves today. The only max-HP fields are `healPercentMaxHP` and `counterDamagePercentMaxHP`. It needs a new damage mode (for example `DamageMode: PercentTargetMaxHP:10`) in `DamageCalculator`, the importer and the parity auditor, plus an AI estimate (WP7 `AIHelpers.EstimateDamage`).
- **Damage under N, and comparison** (attacker on the mid board, Melee Atk 60; the comparison moves use the target's r35 mid- or late-band Defense, so they are approximate; unrounded values in brackets; the wall columns apply the rule below and assume the hit lands):

| Target (N HP) | Max HP | Core Drill hit (no wall) | Expected (x0.95) | Behind Ice Wall (40%) | Behind Ember Wall (50%) | Lean Hit (1 AP, 25) vs same target | Quick Jab (1 AP, 16) | Baseline Striker per AP (2 AP, 30) |
|---|---|---|---|---|---|---|---|---|
| Mid board | 136 | 14 (13.6) | 13.3 | 8 (8.16) | 7 (6.80) | 25.67 | 16.62 | 15.38 |
| Keyper C0 | 120 | 12 (12.0) | 11.4 | 7 (7.20) | 6 (6.00) | 32.9 (mid Def 42) | 21.2 | 19.7 |
| Keyper late | 157 | 16 (15.7) | 14.9 | 9 (9.42) | 8 (7.85) | 27.7 (late Def 50) | 17.9 | 16.6 |
| Keyper wall build | 166 | 17 (16.6) | 15.8 | 10 (9.96) | 8 (8.30) | ~27.7 | ~17.9 | ~16.6 |
| Blockwyrm C0 | 192 | 19 (19.2) | 18.1 | 12 (11.52) | 10 (9.60) | 15.9 (mid Def 88) | 10.4 | 9.5 |
| Blockwyrm late | 249 | 25 (24.9) | 23.7 | 15 (14.94) | 12 (12.45) | 14.6 (late Def 97) | 9.4 | 8.7 |
| Blockwyrm wall build | 264 | 26 (26.4) | 24.7 | 16 (15.84) | 13 (13.20) | ≤14.6 | ≤9.4 | ≤8.7 |
| Blockwyrm maxed | 318 | 32 (31.8) | 30.2 | 19 (19.08) | 16 (15.90) | ≤14.6 | ≤9.4 | ≤8.7 |

- **Reading the table:**
  - Against soft or average targets it is the weakest 1 AP move (13.3 on the mid board vs 16.6–25.7 for the existing 1 AP moves, and below the 2 AP medians of 18.92 and 20.60).
  - Against walls it is the best 1 AP move by far: about 1.6x Lean Hit and 2.7x Baseline Striker per AP on late Blockwyrm, and about 2x Lean Hit on maxed Blockwyrm.
  - Against Blockwyrm it beats the 2 AP medians from C0 on.
  - Behind a Wall it drops by the Wall's %: late Blockwyrm takes 15 behind Ice Wall and 12 behind Ember Wall. The comparison columns are unwalled; a Wall reduces those moves by the same %.
  - **Rounding order (PROPOSAL):** the 10% is not rounded before mitigation. Keyper late (157) behind Ice Wall: 15.7 x 0.6 = 9.42 → 9; rounding first (16 x 0.6 = 9.6 → 10) is not the rule. Blockwyrm late (249) with Defensive Reflex (20%): 24.9 x 0.8 = 19.92 → 20. Blockwyrm maxed (318) behind Ember Wall with Defensive Reflex: sources multiply, 1 - (0.5 x 0.8) = 0.60 mitigation, 31.8 x 0.4 = 12.72 → 13.
- **D-02 risk (flag):**
  - N's fight-length gain comes from more HP, and `core_drill` scales with exactly that HP, so it hands back N's gain in the matchups where N added the most: walls and the late band (1v1 late .191, 2v2 late .743).
  - With +2 regen a holder can cast it twice a turn, for 20% of max HP per turn whatever the target's HP or Defense. Two holders focusing one target in 2v2 deal 40% per turn, so a wall falls in about 3 turns to shredders alone.
  - It also stacks with other %-max-HP sources (Leaked, cascade effects).
  - **Fallback levers, in order (PROPOSAL; SR-WP8 picks the first that passes M6):** (1) once per turn per user (a move rule, not a cap on Chainlings); (2) 8% instead of 10%; (3) Recharge 1 (authored `RechargeTurns = 2`, D-11 semantics). Walls now reduce it (Cronus), which trims the first hit into a walled target but not a second hit that turn, because a Wall blocks 1 hit.

#### Track 1: Drain guards (D-07)

**What counts as a drain (PROPOSAL):**
- **Counts:** any AP loss through `CombatApService.Drain` (`CombatApService.cs:101`) caused by a foe or a foe's effect. That covers:
  - active `DrainAP` (Transaction Tax, Packet Skim; `UtilityEffectExecutor.cs:1086–1113`)
  - the drain half of Steal (`Steal` calls `Drain`, `CombatApService.cs:117`; modifier steal `CombatResolver.cs:5550`)
  - Fee Collector (`CombatResolver.cs:7241`)
  - Automated Pressure (new, D-05)
  - Ember Wall `WallHitRetaliation` (`CombatResolver.cs:7474`)
  - Memory Leak's -2, which lands as a drain at the victim's turn start through an armed window (`UtilityEffectExecutor.cs:583`). Cronus (2026-11-01): it counts on the landing turn only; the cast turn has no AP loss
- **Does not count:**
  - Next-turn regen cuts (Drained; `StatusProcessor.ResolveTurnStartRegenCut`, `:303`, applied at `:473`)
  - AP-cost increases (Taxed / `nextMoveApSurcharge`)
  - The holder's own costs and self-drains (bank, self `DrainAP`)
- **Plumbing:** `Drain` has no source argument today. Add an optional source actor or hostile flag so guards can ignore self and ally drains.

**Guard A: `double_spend_guard` "Double-Spend Guard"** (formerly Drain Firewall, `drain_firewall`; rename asked for (Cronus, t118u, 2026-11-01 6:10 PM CT); rule, passive form and name (final, Cronus t120u) from Cronus; numbers and text PROPOSAL)

| Field | Proposal |
|---|---|
| Name | **Double-Spend Guard** (`double_spend_guard`), **Decided (Cronus, t120u, 2026-11-01 7:40 PM CT)**. Flavor: a drain may "spend" the holder's AP only once per turn; a second spend in the same turn is rejected, like a double-spend. Alternates considered and not used: **Nonce Lock** (`nonce_lock`; each turn's nonce can be used once) and **Rate Limiter** (`rate_limiter`; "rate limit" already names infrastructure code, `Supabase/functions/solana_rpc_proxy/index.ts` and `backend/Chainbound.BattleService/Program.cs`, so it reads less uniquely). Clash check (git grep, 2026-11-01, in `Assets/Data`, `Assets/Scripts`, `Supabase/functions`, `backend`, `Docs/Combat`): no `double_spend`, `DoubleSpend` or `nonce_lock` anywhere, and no "Firewall" in the name, so it no longer clashes with the chemistry status Firewall (`StatusProcessor.cs:432`) or `firewall_passive`. |
| Kind / AP | **Passive (Decided, Cronus 2026-11-01)**, 0 AP, always on while equipped |
| Type / rarity | None (typeless, so any Chainling can equip it as drain counterplay) / Rare |
| Pools | Candy-only (D-27) |
| Targeting / duration | Holder only; every turn |
| Rule (Cronus) | Each turn, after the holder loses its first 1 AP to drains, further drains on it that turn are blocked. It does not stop next-turn regen cuts (Drained) or AP-cost increases (Taxed). |
| Edge cases | A single 2-AP drain is cut to 1. A blocked Steal gives the thief nothing, because Steal grants only what was drained. **Memory Leak (Cronus, 2026-11-01):** on the cast turn nothing happens (the cast applies no AP loss, so the allowance is not used); on the turn the -2 lands at the victim's turn start, it is cut to -1 if it is the holder's first drain that turn, and blocked entirely if 1 AP was already drained that turn. The allowance resets once at the very start of the turn, before any turn-start drain; turn-start drains then resolve in the fixed order below, and whichever reaches the holder first is that turn's first drain. |
| Plumbing | Per-holder `hostileDrainTakenThisTurn` counter checked in `CombatApService.Drain`; no new status; log "Double-Spend Guard blocked N AP." |
| Card text | "Passive - after you lose 1 AP to drains in a turn, further drains that turn are blocked. Does not stop regen cuts or AP-cost increases." |
| Why passive | **Decided: passive (Cronus, 2026-11-01).** An active guard cannot be cast at 0 AP, which is exactly the state it exists for. |

**Turn-start order (PROPOSAL; deterministic and identical at all three turn-start sites, `ExecuteTurnWithAI` `:338–342`, `ExecuteTurn2v2Internal` `:379–383`, `BeginTurn` `:1285–1289`):**
0. Reset every active Chainling's `hostileDrainTakenThisTurn` (both teams) and clear `startedTurnAtZeroAp`. This happens once, before any turn-start AP change.
1. `ProcessStartOfTurnForTeam` for team 0, then team 1 (`CombatResolver.cs:459–478`): reset `hitsTakenThisTurn`, apply pending turn-start statuses, then for each active slot `StatusProcessor.ProcessStartOfTurn` (`StatusProcessor.cs:422`): Offline and Thread Lock checks, then the +2 regen minus any regen cut (`:473–479`; Keepalive skips the cut). Regen cuts are not drains, so nothing here uses the Guard's allowance.
2. `ProcessStartOfTurnTriggersForTeam` for team 0, then team 1 (`:480–492`), per active slot in slot order: that Chainling's `OwnerTurnStart` armed windows first (`ProcessArmedWindows` `:489` → `ApplyArmedWindowEffects`, `UtilityEffectExecutor.cs:570–583`; **this is where Memory Leak's delayed -2 lands, as a drain**), then its `TurnStart` passives (`:490`; for example Low AP Surge and Low AP Burst). If one Chainling has two delayed drains (two Leaks in 2v2), they land one after the other (the window list is walked from the end, `CombatResolver.cs:3771`); with the Guard the first is cut to -1 and the second is blocked.
3. Fee Collector (D-03, new call): holders on team 0 in slot order, then team 1, each draining its D-04 target.
4. Stamp `startedTurnAtZeroAp` (track 2): true if `currentAP == 0` here, whatever drained it and however large the drains were (drains floor at 0; Cronus, 2026-11-01).
5. ~~Fire the `TurnStartAtZeroAp` passives~~ **Not needed:** Cronus dropped both zero-AP passives (2026-11-01), so no `TurnStartAtZeroAp` trigger point is added. The step number is kept so references stay valid.
6. `CaptureBlockEligibilitySnapshot`, then move selection.

- **Result:** Memory Leak's -2 always resolves before Fee Collector, so on a Leak landing turn the Leak is the holder's first drain. Against a Double-Spend Guard holder, Leak is cut to -1 and Fee Collector is then blocked. With no Leak, Fee Collector is the first drain and takes 1. Active drains later in the turn (Transaction Tax, Automated Pressure, Ember Wall, Steal) are blocked once the allowance is used.
- **Worked example:** a Guard holder is Leaked on T1 and ends T1 at 0 AP. T2: regen +2 → 2; Leak -2 is the first drain, cut to -1 → 1; Fee Collector (holder at 0 AP; 1 > 0) is blocked → 1; it enters selection at 1 AP. Without the Guard: 2, then Leak → 0, then Fee Collector's gate fails (0 is not above the holder's 0) → 0, and `startedTurnAtZeroAp` is set.

**Guard B: `keepalive` "Keepalive"** (Grok's proposal: it blocks next-turn regen cuts and can target an ally)

| Field | Proposal |
|---|---|
| Kind / AP | Status utility move, 1 AP, no recharge |
| Type / rarity | Node (team coordinator, AP routing) / Uncommon |
| Pools | Candy-only this round. The only Node species is Validape, whose membership is kept; pooling it later needs Cronus's override. |
| Targeting | Self or one ally |
| Duration | Until the target's next turn start (one regen) |
| Effect | The target's next turn-start AP regen cannot be reduced: regen cuts (Drained and any `StatusClock.IsTurnStartRegenCut` status) are skipped for that one regen. The status itself stays. It does not block drains (Guard A's job) or Taxed, and grants no AP. |
| Plumbing | One-shot flag on the target (for example `regenCutImmuneOnTurn`) read in `StatusProcessor.ResolveTurnStartRegenCut` (`:303`); no new named status. |
| Card text | "Choose yourself or an ally. Its AP regen next turn can't be reduced." |
| Why this one | It covers exactly the gap Cronus left in Guard A (next-turn regen cuts), so the two guards are complementary rather than overlapping. Targeting an ally gives 2v2 a partner answer when the drained Chainling is short on AP. It is simple: one flag, one read site, no AP granted. Rejected alternatives: an ally-targeted copy of Guard A (redundant), and converting the first drain into something else (harder to read and harder to price). |

- **D-02 / M2:** both guards keep AP that drains would remove, which can shorten denial fights (more damage per turn). They also make drain decks weaker, which can lengthen fights if the drained side is the wall. SR-WP8 measures M6 and M4 both ways and reports M2.

#### Track 2: Zero-AP payoffs (D-08), picked by Cronus 2026-11-01

Cronus asked for niche, fun drain counterplay that only works when a Chainling starts its turn at 0 AP. **Decided (Cronus, t118u, 2026-11-01 6:10 PM CT):** keep the 3 moves and drop both passives (`power_save` and `backpressure` are rejected). `last_spark` becomes **Lossless Spark** (`lossless_spark`): Compressed, power 32, Legendary, 0 AP, usable only if the Chainling started its turn at 0 AP. `trickle_charge` and `backtrace` stay as designed. `crystal_focus` gets the same gate (below). All are Candy-only, follow the equip rule in track 3 and add no new named status. Lossless Spark's type, power, rarity, cost, melee contact and 95 accuracy are Cronus's (contact and accuracy confirmed t120u); the other IDs, numbers and card text are **PROPOSAL** (Grok, 2026-11-01). Lossless Spark and Trickle Charge are measured and reported in SR-WP8, not gated, and have no fallback levers (Cronus, t120u, 2026-11-01 7:40 PM CT).

**Engine hooks:**
- **"Started the turn at 0 AP" flag:** a per-Chainling bool `startedTurnAtZeroAp`. It is cleared at step 0 and stamped at step 4 of the turn-start order (track 1): after the regen and any regen cut, delayed drains (Memory Leak), `TurnStart` passives and Fee Collector, and before `CaptureBlockEligibilitySnapshot` and selection. It is true only if `currentAP == 0` at that point. It does not change for the rest of the turn: gaining AP later (an ally gift) keeps it true, and a mid-turn drain to 0 (Transaction Tax) does not set it. A Chainling that swaps in mid-turn has it false. Same code at all three turn-start sites. This is the M2 entry point, so M2 can count the flag directly.
- **Drains past 0 (Decided, Cronus 2026-11-01):** drains floor at 0 (`CombatApService.Drain`, `CombatApService.cs:101`), so a Chainling "drained past 0" is simply at 0. The flag is set whenever AP is 0 at step 4, whatever the drain amount, and the zero-AP moves stay usable.
- **0-AP-only moves:** add `ActiveConditionType.SelfStartedTurnAtZeroAp` (`MoveEnums.cs:148–152` has only `None` and `SelfHPBelowPercent`), evaluated in `EvaluateActiveCondition` (`CombatActionEligibilityService.cs:439–459`). The moves are authored with `SelectionPolicy = Gate` (`MoveSelectionPolicy`, `MoveEnums.cs:139–143`), so selection refuses them with `ActiveConditionNotMet` (`:68–74`) and the UI greys them out with the reason "Only if you started your turn at 0 AP." The resolve-time recheck (`EvaluateActiveConditionAtResolve`, `:413`) reads the same flag, which cannot change mid-turn, so they never fizzle after selection (M1).
- **0-cost moves ignore AP denial (Decided: gated moves Cronus t118u, 2026-11-01 6:10 PM CT; extended to every 0-cost move Cronus t120u, 2026-11-01 7:40 PM CT):**
  - **Scope:** every move whose authored base `apCost` is 0: the gated `lossless_spark`, `trickle_charge`, `backtrace`, `crystal_focus` and the ungated `ap_boost`, `fuel_surge`, `ap_reserve` (and any later 0-cost move). Moves that cost 1 AP or more are unchanged.
  - **Engine rule 1, effective cost:** `GetEffectiveApCost` (`CombatActionEligibilityService.cs:351–364`) returns 0 for a move with base `apCost == 0`, before any surcharge or discount is applied. Today it computes `apCost + surcharge - passiveDiscount` and floors a 0-cost move at 0 (`:359`), so Taxed raises it to 1. A 0-cost move does not consume Taxed (`nextMoveApSurcharge`), which stays for the next costed move. Every caller then sees 0: selection (`:61`), the faster-gift projection (`:315`), the resolver (`CombatResolver.cs:1783`, `:2027`, `:2080`), the AI (`AIHelpers.cs:114`, `UtilityStatusAI.cs:169`) and the UI cost display (`CombatSelectionCoordinatorUGUI.cs:752`, `:1182`).
  - **Engine rule 2, eligibility:** the InsufficientAP check (`:60–62`) never blocks a 0-cost move, at any `currentAP`, 0 included. Only AP reasons are skipped: the Gate condition (`SelfStartedTurnAtZeroAp` for the gated four), recharge, once-per-battle and every other non-AP check still apply.
  - **Engine rule 3, drains:** drains floor at 0 (`CombatApService.Drain`, `CombatApService.cs:101`) and `TrySpendCost` accepts a cost of 0 (`CombatApService.cs:23–31`), so a Chainling at 0 AP that is drained further (at turn start, or by a faster foe's active drain after selection, D-33) still fires its 0-cost move. It can never fizzle for AP (no `LogNoApActionFailed`), so 0-cost moves never appear in M1 or M1b.
  - **Behaviour change for the ungated three:** today a Taxed Chainling pays 1 AP for `ap_boost`, `fuel_surge` or `ap_reserve`; after this it pays 0 and keeps Taxed. SR-WP8 reports the effect (report only).
- ~~**Zero-AP passives** (`TurnStartAtZeroAp` trigger point)~~ **Not needed:** both passives are dropped (track 1, step 5).
- **Rest:** Rest (Pass) stays available at 0 AP. A Chainling takes one action per turn, so using a zero-AP move replaces Rest that turn: no Taxed clear and no cleanse. Rest does not change the flag.
- **Double-Spend Guard:** no special rule. The Guard limits drains to 1 AP per turn, so a holder usually reaches 0 only through regen cuts, its own spending, or one drain after a cut regen. The Guard and the zero-AP moves are alternative answers to the same deck.
- **Fee Collector:** the flag is stamped after Fee Collector, so a Fee Collector drain to 0 counts. A Chainling at 0 AP cannot be Fee-collected further (0 is never above the holder's AP).
- **Memory Leak:** its -2 lands at step 2, so a Leak to 0 counts, including a Leak cast on turn 1 that lands on turn 2 (2 → 0).
- **WP6 low-AP passives:** Low AP Burst (+1 AP at 1 AP or less, D-28) fires at step 2 and can lift a Chainling off 0, so its holder rarely sets the flag. Recorded, not changed.
- **AI (WP7 follow-up):** the Utility AI scores gated moves only when the flag is true. The wild CPU never passes (D-29); at 0 AP it may use a zero-AP move it has.
- **Wording:** every card uses the same phrase, "Only if you started your turn at 0 AP."

**Zero-AP moves (set decided by Cronus, 2026-11-01; Candy-only):**

| # | ID | Name | Kind | Type (who can equip) | AP | Effect | Rarity | Card text | D-02 class | D-02 risk |
|---|---|---|---|---|---|---|---|---|---|---|
| (Z3) | `lossless_spark` (was `last_spark`) | **Lossless Spark** (Cronus) | Move, damaging, melee contact (Cronus, t120u) | Compressed (Compressed-primary or Compressed-entangled Chainlings, and Meme-primary; today Humpacked is the Compressed species, `Humpacked.asset:18`) | 0, ignores AP denial (Taxed, drains) | Only if it started its turn at 0 AP. **Power 32 (Cronus)**, 95 accuracy (Cronus, t120u), single enemy, no rider. | **Legendary (Cronus)**; the Ultra curve's Legendary tier, about 1 in 3,929 Candy pulls once tier settlement ships (Candy rarity note) | "Only if you started your turn at 0 AP. A lossless burst: full power, zero AP." | **Damage, free.** About 32.7 expected per use on the mid board (table below), on a turn that would otherwise deal none. | Measured and reported in SR-WP8, not gated (Cronus, t120u). |
| (Z4) | `trickle_charge` | Trickle Charge | Move, status utility, self | Bot (Bot Chainlings) | 0, ignores AP denial (Taxed, drains) | Only if it started its turn at 0 AP. Its next turn-start regen is +3 instead of +2. The +1 is added with the regen, after any regen cut, and can be drained like any AP, so it is not protected AP. One pending bonus at a time. | Uncommon | "Only if you started your turn at 0 AP. Your AP regen next turn is +1." | **AP gift (shortens).** It costs that turn's Rest (no cleanse). | Measured and reported in SR-WP8, not gated (Cronus, t120u). Now the only +1-regen effect (Rest (ii) is dropped). |
| (Z5) | `backtrace` | Backtrace | Move, status utility | Encrypted (Encrypted Chainlings) | 0, ignores AP denial (Taxed, drains) | Only if it started its turn at 0 AP. One target foe loses 1 AP: an active `DrainAP:1`, so Double-Spend Guard and the drain rules apply, and it can fizzle a slower foe's queued move (D-33, reported as M1b). | Rare | "Only if you started your turn at 0 AP. Target foe loses 1 AP." | **Non-damage, foe tempo -1.** It lengthens rather than shortens fights. | Low for M6. Watch M4 and M2 on the target: it can push a foe toward 0, which can chain into the foe's own zero-AP moves. |

- **Dropped (Cronus, 2026-11-01):** (Z1) `power_save` "Power Save" (passive, 25% less damage after a 0-AP start) and (Z2) `backpressure` "Backpressure" (passive, Taxes the highest-AP foe after a 0-AP start). The `TurnStartAtZeroAp` trigger point goes with them.

**Lossless Spark damage under N (approximate; r35 tempo-VPA method on the mid board, attacker Melee Atk 60, 0.85–1.0 roll, 6.25% crit at 1.5x, 95 accuracy; no chemistry; no same-type bonus because `enableStab: 0`, `CombatResolverConfig_Default.asset:24`):**

- Mid board: a linear fit through Quick Jab (16 → 16.62) and Lean Hit (25 → 25.67) gives +1.006 per point of power, so power 32 → **32.7 expected per use**. The other rows scale the `core_drill` table's Lean Hit column by 32/25 (a slight overestimate, because the fit has a small fixed part). The `move_cost_curve_v3` check must confirm these.

| Target (N HP) | Max HP | Lossless Spark, expected per use | Share of max HP | Lean Hit (1 AP, 25), same target | `core_drill` expected (no wall) |
|---|---|---|---|---|---|
| Mid board | 136 | **32.7** | 24% | 25.67 | 13.3 |
| Keyper C0 | 120 | ~42.1 (mid Def 42) | ~35% | 32.9 | 11.4 |
| Keyper late | 157 | ~35.5 (late Def 50) | ~23% | 27.7 | 14.9 |
| Blockwyrm C0 | 192 | ~20.4 (mid Def 88) | ~11% | 15.9 | 18.1 |
| Blockwyrm late | 249 | ~18.7 (late Def 97) | ~7.5% | 14.6 | 23.7 |

- **Type advantage not included:** Compressed has ChemAdv over Block, Encrypted and Frozen (track 3). Blockwyrm is Block (`Blockwyrm.asset:18`) and Keyper is Encrypted (`Keyper.asset:18`), so the real hits on those rows are higher by the type multiplier. Chemistry reactions do not apply (signature-only).
- **Pricing:** priced as if it cost 1 AP, it would be 32.7 VPA: above every 1 AP move (best: Lean Hit 25.67), above the Legendary median (28.67) and well above the 2 AP median (18.92). At 0 AP its VPA has no upper bound.

**SR-WP8 reporting (Decided, Cronus, t120u, 2026-11-01 7:40 PM CT):** Lossless Spark and Trickle Charge are measured and reported in SR-WP8 (M6, M2, uptake), not gated. Cronus judges both low-impact counters to stalled battles.
- Note for the sim: Lossless Spark is a power-32 hit at 0 AP (about 32.7 expected on the mid board), so SR-WP8 reports it on its own as well as with the other payoffs.
- ~~**Fallback levers**~~ **Rejected (Cronus, t120u, 2026-11-01 7:40 PM CT):** none for Lossless Spark (the earlier list: Recharge 1, once per battle, foe-caused 0-AP starts only, power 28 / 25, accuracy 85) and none for Trickle Charge (Recharge 1, the below-2 condition, drop it).

**Candy rarity (Decided, Cronus, t120u, 2026-11-01 7:40 PM CT; replaces the earlier "rarity is a label" finding):** Lossless Spark's Legendary means Legendary odds: the Ultra curve's 0.28% tier, about 1 in 3,929 pulls (1 of 11 Legendaries) once tier-weighted Candy settlement ships. Today's Candy path (`deriveKnownResult`, `ownership_spine.ts:474–475`) is still a uniform pick over the pool and does not call the deployed devnet VRF tier roll; the facts and the out-of-scope dependency note are in track 3 (Candy rarity). The 64 / 25 / 9 / 1.7 / 0.28 / 0.02% roll in `ownership_spine.ts:1057–1068` is the stamp-result rarity of a Known move, a separate roll on the same curve.

**`crystal_focus`: real 0 AP requirement (Decided (Cronus, t118u, 2026-11-01 6:10 PM CT); changes PROPOSAL):**
- **Today:**
  - `Moves.csv:116`: `crystal_focus,Crystal Focus,StatusUtility,Frozen,Common,Self,None,0,0,0,1,1,0,,Speed:1:1.0:true,UTIL|TRIG,None,0,false,10,At 0 AP heal 10% MaxHP and gain Speed +1.,…`. It is Frozen, Common, self-targeted and 0 AP; it heals 10% max HP (`HealPercentMaxHP 10`) and gives Speed +1 to self; `SelectionPolicy` is blank and it has no `ActiveConditionType` and no `ResolveConditions`.
  - The asset matches (`Assets/Data/Combat/Moves/Move_crystal_focus.asset`: `rarity: 0`, `apCost: 0`, `selectionPolicy: 0`, `activeConditionType: 0`, `resolveConditions: []`, `healPercentMaxHP: 10`, Speed +1 self).
  - So the "At 0 AP" in its text is not enforced: it is a free heal plus Speed +1 at any AP.
  - Candy-only (not in `SpeciesMovePools.csv`): `known_pool.generated.ts:38`, `move_ap.ts:62`, `stamp_rules.generated.ts:191` (tags `UTIL`, `TRIG`), `gameplay-manifest.json:3427`.
- **Change:**
  - `Moves.csv:116`: `SelectionPolicy` → `Gate`, `ActiveConditionType` → `SelfStartedTurnAtZeroAp` (the same gate as the moves above).
  - Description → "Only if you started your turn at 0 AP. Heal 10% of your max HP and gain Speed +1." The heal reads Core HP under D-01 (3).
  - AP stays 0, rarity stays Common, effects are unchanged. As a gated zero-AP move it ignores Taxed.
  - Reimport the asset (the importer parses `ActiveConditionType` at `Combat2DataImporter.cs:857` and `:905`; parity auditor `CombatMovesCsvParityAuditor.cs:184`, `:265`).
  - Not via `ResolveConditions=Self:APAtMost:0` (the suggestion at `rarity_fit_check.py:2372`): `APAtMost` is a resolve-time check (`MoveResolveProfile.cs:554`), so it would not gate selection and would read AP after the turn start instead of the flag.
- **Ripple:**
  - Regenerate the server tables if the description or card catalog changes (the `TRIG` tag at `stamp_rules.generated.ts:191` becomes accurate).
  - Update `rarity_fit_check.py:1975–1979` (C23 asserts "At 0 AP" with empty `ResolveConditions`; C12 and C25 list it as a false TRIG).
  - Update `no_effect_moves_check.py:211` (R-zero-ap-moves expects exactly `ap_boost`, `fuel_surge`, `crystal_focus`, `ap_reserve`; it must also accept the 3 new 0 AP moves).
  - `BATTLE_MOVE_BALANCE_BY_RARITY.md:325` lists it as Uncommon; it is Common (stale; not edited here).
- **D-02:** a nerf (less uptime for a heal and Speed). It can lengthen drain fights only; M4 report.
- **Tests:** `CrystalFocus_RefusedUnlessStartedAtZeroAp` (refused with `ActiveConditionNotMet` at 2 AP on a normal turn; legal when the flag is true); `CrystalFocus_CostsZeroWhenTaxed_AndKeepsTaxed`; `CrystalFocus_HealsTenPercentCoreHp_SpeedPlusOne`; a CSV parity row; the two script updates above.

- **Why all are 0 AP:** they exist for the turn a Chainling has no AP, so any cost would make them unusable.
- **Why each is a one-off:** each effect lasts at most until the next turn start and is written in full on the card. None adds a status to remember except Taxed, which already exists.
- **Candy dilution:** three more Candy-only moves (plus the 7 from track 3 and the 2 guards) take the pool from 135 to 147 entries. Under today's uniform draw each entry is 1/147; under tier-weighted settlement a new move dilutes only its own tier (track 3, Candy rarity).

#### Tests to add (WP8, EditMode unless noted)

- `NewOneApMoves_ImportWithProposedStats`: the 7 rows import with the table's AP, power, hits, accuracy and contact. Also a CSV parity audit row for each.
- r35 check claim (script): each new non-shredder 1 AP move's tempo-VPA is within ±0.5 of the table; report the new 1 AP median.
- `TwinTap_AlwaysHitsTwice_EachHitTriggersOnHit` (and breaks a Wall on hit 1).
- `CoreDrill_DealsTenPercentOfTargetMaxHp`: with no mitigation, Keyper at 120 max HP takes 12; Blockwyrm at 318 takes 32; result unchanged by Atk/Def stages, roll seed, crit and ChemAdv.
- `CoreDrill_UsesEffectiveMaxHpNotCoreHp` (D-01 (5)).
- `CoreDrill_MissesPerAccuracy`.
- `CoreDrill_MitigationAppliedAfterPercent_RoundedOnce` (Cronus, 2026-11-01): Keyper at 157 behind Ice Wall takes 9 (15.7 x 0.6 = 9.42; not 10 from rounding first); Blockwyrm at 318 behind Ember Wall takes 16; Blockwyrm at 249 with Defensive Reflex (20%) takes 20; Ember Wall plus Defensive Reflex on Blockwyrm at 318 takes 13 (x 0.4); the Wall breaks on the hit and a second `core_drill` that turn deals the full 25 to the 249 target; a ranged Barrier and `firewall_passive` do not reduce it.
- `DoubleSpendGuard_BlocksDrainsAfterFirstApEachTurn`:
  - Transaction Tax then Fee Collector in one turn: only 1 AP lost.
  - A blocked Steal gives the thief 0.
  - The allowance resets next turn.
- `DoubleSpendGuard_MemoryLeakRule` (Cronus, 2026-11-01):
  - Cast turn: the cast applies no AP loss and leaves the allowance unused (a Transaction Tax later that turn still takes 1).
  - Landing turn, first drain: -2 becomes -1.
  - Landing turn, 1 AP already drained that turn (for example a second Memory Leak window landing first in 2v2): the -2 is blocked entirely.
  - Leak then Fee Collector at turn start: Leak lands first and is cut to -1, Fee Collector is blocked; 1 AP lost in total.
- `TurnStartOrder_SameAtAllThreeSites`: regen, delayed drains, TurnStart passives, Fee Collector, zero-AP flag, block snapshot, in that order (no zero-AP passive step; both passives dropped), at `ExecuteTurnWithAI`, `ExecuteTurn2v2Internal` and `BeginTurn`.
- `DoubleSpendGuard_DoesNotBlockRegenCutOrTaxed` and `DoubleSpendGuard_IgnoresSelfDrains`.
- `Keepalive_SkipsNextRegenCutOnAlly`: a Drained ally regens +2 once, then the cut applies again. Also `Keepalive_DoesNotBlockDrainsOrGrantAp`.
- Rest tests: WP1 (`RestAction_CleansMostRecentDebuff`; `RestAction_GrantsOneExtraApNextTurn` removed because (ii) is dropped).
- `OnTargeted` tests: WP2.
- M7: `rarity_v2_impl_check`, `rarity_fit_check` confirm no pool changed. `CandyPool_IncludesNewWp8Moves` (exporter test): after regeneration every new WP8 move and passive is in `KNOWN_POOL` (147 entries), none is in a species pool, and the client and server `KNOWN_POOL_HASH` match. `EquipRules_NewTypedMoves_FollowTypeRule`: `ember_flick` equips on a Burned-primary Chainling and on a Burned-entangled one, and on a Meme-primary one, and not on an off-type one; `lossless_spark` equips on Humpacked (Compressed) and is refused on a non-Compressed, non-entangled, non-Meme Chainling; typeless `quick_shot` and `double_spend_guard` equip on any Chainling. (The secondary-type case is dropped; dual-typing is deferred for removal.)
- Server equip check (track 3): `EquipRulesExport_MatchesSpeciesMoveEquipRules`, `EquipRulesExport_HashStable` (C#); `equip_rules_test.ts`, the `prepareLockedParty` and `profile_set_loadout` rejection tests, and the `_shared` mirror parity test (Deno).
- Zero-AP payoffs (track 2):
  - `ZeroApFlag_StampedAfterFeeCollector_SameAtAllThreeSites`: Memory Leak to 0 sets it; Fee Collector to 0 sets it; a drain larger than the AP left (floored at 0) sets it; a Low AP Burst +1 at step 2 leaves the Chainling at 1, so it is not set.
  - `ZeroApFlag_NotSetByMidTurnDrain` (Transaction Tax to 0 mid-turn) and `ZeroApFlag_FalseForMidTurnSwapIn`.
  - `ZeroApMove_RefusedUnlessFlag`: refused with `ActiveConditionNotMet` when the flag is false; legal at 0 AP when true.
  - `ZeroApMove_NeverFizzlesAtResolve`: still resolves after the user gains AP earlier in the turn (M1).
  - `ZeroApMove_CostsZeroWhenTaxed_AndKeepsTaxed` (Decided, Cronus 2026-11-01): a Taxed Chainling at 0 AP with the flag uses `lossless_spark` at cost 0, and its next costed move still pays the surcharge.
  - `ZeroApMove_UsableAfterDrainPastZero`: a Chainling at 1 AP hit by a -2 Memory Leak landing (floored at 0) can use `lossless_spark`.
  - (new) `ZeroCostMove_IgnoresTaxed_AllZeroCostMoves` (Cronus, t120u): for each of the 7 0-cost moves, a Taxed Chainling sees effective cost 0 (`GetEffectiveApCost`), can select it at 0 AP (the gated four with the flag set), pays 0, and still has Taxed for its next costed move; a 1 AP move under Taxed still costs 2.
  - (new) `ZeroCostMove_FiresAtZeroAfterFurtherDrain`: a Chainling at 0 AP with `ap_boost` queued is hit first by a faster foe's Transaction Tax (floored at 0); `ap_boost` still resolves with no `LogNoApActionFailed`; the same holds for `lossless_spark` after a turn-start drain to 0.
  - (new) `ZeroCostMove_UngatedNotBlockedByInsufficientAp`: `fuel_surge` and `ap_reserve` are selectable at 0 AP while Taxed; their non-AP checks still apply.
  - Keep `Discount_CanReachZeroButSkipsRechargeMoves` (`CombatEffectsV2StreamlineTests.cs:230–246`, which uses a 1 AP move) passing unchanged.
  - `ZeroApMove_ReplacesRestThatTurn`: using one means no Taxed clear and no cleanse that turn.
  - `LosslessSpark_ImportsAsCompressedPower32Legendary0Ap` (type Compressed, power 32, rarity Legendary, AP 0, melee contact, accuracy 95, Gate + `SelfStartedTurnAtZeroAp`) and the r35 check row priced as if 1 AP (expected about 32.7 on the mid board).
  - `TrickleCharge_NextRegenPlusOne`: next regen +3; a Drained cut applies first; the extra AP can be drained; one pending bonus at a time.
  - `Backtrace_DrainsOne_RespectsDoubleSpendGuard`: a Guard holder that already lost 1 AP that turn loses nothing.
  - `crystal_focus` tests: see track 2 (`CrystalFocus_RefusedUnlessStartedAtZeroAp`, `CrystalFocus_CostsZeroWhenTaxed_AndKeepsTaxed`, `CrystalFocus_HealsTenPercentCoreHp_SpeedPlusOne`), plus the `rarity_fit_check.py` and `no_effect_moves_check.py` updates.

- **Acceptance (for SR-WP8):** M6 passes (mid and late no higher than the N baseline) for the 1 AP roster, `core_drill`, both guards and the Rest cleanse, alone and together. `lossless_spark` and `trickle_charge` are measured and reported (M6, M2, uptake), not gated (Cronus, t120u). M4 has no stall flag. M1 = 0 (zero-AP moves never fizzle at resolve). M2 is reported with and without the payoffs, with any thresholds proposed for Cronus. M3 is reported. M7 shows no pool changed.
- **Dependencies:** WP1 (Rest, drain timing), WP2 (`OnTargeted` hook, drain rules), WP0b (N baseline), WP6 (low-AP gates), WP7 (AI scoring for `core_drill`, the guards and the zero-AP moves). Track 2 depends on the track 1 turn-start order (the flag is stamped after Fee Collector). Server tables: regenerate `known_pool.generated.ts` and `KNOWN_POOL_HASH` when the new moves land, and add `equip_rules.generated.ts` with `EQUIP_RULES_HASH` for the server equip check (track 3).
- **Decided in the second follow-up (Cronus, 2026-11-01):**
  1. Guard A is a **passive** (not an active move).
  2. Memory Leak vs Guard A: no effect on the cast turn (no AP loss then); on the landing turn the -2 is cut to 1 if it is the first drain that turn, and blocked entirely if 1 AP was already drained that turn (track 1, with the turn-start order).
  3. Rest's cleanse also removes chemistry-origin debuffs such as Drained (WP1 item 4).
  4. `core_drill` is reduced by Walls and mitigation: 10% of the target's full max HP first, then the mitigation % (track 3).
  5. `packed_shot` and `splinter_shot` stay at power 19 (VPA 19.84, Uncommon) for now, pending SR-WP8.
  6. No pool exceptions: every new move is Candy-only (the kodiax and forkrook exceptions are withdrawn).
  7. No pool swaps: no existing move is displaced.
  8. Zero-AP payoffs are designed in this pass (track 2, PROPOSAL).
- **Decided in the third follow-up (Cronus, t118u, 2026-11-01 6:10 PM CT):**
  1. Zero-AP payoffs: the 3 moves; both passives dropped (`power_save`, `backpressure`). `last_spark` becomes Lossless Spark (`lossless_spark`): Compressed, power 32, Legendary, 0 AP, only after a 0-AP turn start. `trickle_charge` and `backtrace` stay.
  2. Zero-AP-gated moves ignore Taxed (always cost 0; Taxed is kept for the next costed move) and stay usable however far drains pushed the Chainling (drains floor at 0; the flag is set if AP is 0 at the flag step).
  3. Rest option (ii) +1 AP is dropped; D-09 final.
  4. The secondary-type equip question is dropped; dual-typing is to be removed in a future work item (Deferred note in track 3).
  5. Server-side equip check by TYPE (primary, entangled, Meme, off-type exceptions, exclusive moves), mirroring `SpeciesMoveEquipRules.cs:13–58` from exported rule data (track 3).
  6. Guard A is renamed: default **Double-Spend Guard** (`double_spend_guard`), alternates Nonce Lock and Rate Limiter.
  7. `crystal_focus` gets the real 0 AP gate (`SelfStartedTurnAtZeroAp`; track 2).
- **Decided in the fourth follow-up (Cronus, t120u, 2026-11-01 7:40 PM CT):** (the six questions left by the third follow-up are closed)
  1. Every 0-cost move, gated or not (`ap_boost`, `fuel_surge`, `ap_reserve` included), ignores AP denial: effective cost 0, never blocked for AP, and it still fires at 0 AP after further drains (track 2 engine rule).
  2. Candy rarity is weighted by the Ultra curve for every tier, Legendary included. Tier-weighted Candy settlement (`KNOWN_RARITY_WEIGHTS_v1`) is a separate step outside this master (track 3 dependency note).
  3. Guard A is Double-Spend Guard (`double_spend_guard`), final.
  4. No stored loadouts exist (the game is not live), so the audit and failure-handling question is dropped. Equipped moves are rechecked on client and server whenever entanglement or mutation changes a Chainling's type; default outcome (PROPOSAL): unequip ineligible moves and flag the loadout (track 3). (The entanglement case is superseded by the fifth follow-up below.)
  5. No fallback levers for Lossless Spark or Trickle Charge; SR-WP8 measures and reports them, not as a gate.
  6. Lossless Spark is melee contact with 95 accuracy.
- **Decided in the fifth follow-up (Cronus, 2026-11-01 7:51 PM CT):**
  1. Entanglement happens only upon encounter, so the Chainling's loadout is determined at that moment: the type check runs when the loadout is first formed, and there is no existing loadout to invalidate. The unequip-and-flag PROPOSAL no longer applies to entanglement.
  2. A future "entangler" item may allow entangling an existing Chainling; if it ships, entangling requires the whole loadout to be unequipped first, or happens automatically if no moves are bound (future, out of scope).
  3. The mutation case keeps its recheck (decided); its outcome is still PROPOSAL (track 3).
- **Open decisions (for Cronus):** no design questions remain. To confirm: the outcome when a mutation changes a Chainling's type (track 3, PROPOSAL default, with a suggestion to reuse the entanglement rule; section 9 (a)). SR-WP8 settles the proposed numbers.

---

## 5. Sim and verification plan

Rerun the following scripts in `Docs/Combat/Design/` after each WP and compare against the WP0b (option N) baseline. Every run reports M6 against the N by-turn-2 baseline (1v1 `.382 / .331 / .191`, 2v2 `.882 / .853 / .743`). M1, M1b and M2 need a small counter added to the harness or test; see WP1.

| After | Scripts to rerun |
|---|---|
| WP0a | `passives_statuses_v4_sim.py` / `passives_statuses_v4_check.py`, `ai_decision_quality_v3_sim.py` / `ai_decision_quality_v3_check.py` (PS-05 measured under M6) |
| WP0b | `hp_no_caps_sim.py`, `hp_survivability_v1_sim.py` / `hp_survivability_v1_check.py`, `walls_barriers_v3_sim.py` / `walls_barriers_v3_check.py`, `walls_pvp_v2_check.py`, `armor_v1_check.py`, `passives_statuses_v4_check.py` |
| WP1, WP2 | `ap_economy_tempo_v3_sim.py` / `ap_economy_tempo_v3_check.py`, `ap_denial_endgame_check.py` (M2 report, Memory Leak lock gone), `passives_statuses_v4_check.py`, `issues_brief_check_v3.py` |
| WP3a | `ap_economy_tempo_v3_check.py`, `stack_2v2_sim.py`, `projected_meta_2v2_sim.py` (router gift under M6) |
| WP4 | `move_cost_curve_v3_sim.py` / `move_cost_curve_v3_check.py` (M3 report), `burst_ceiling_v1_sim.py` / `burst_ceiling_v1_check.py`, `type_chemistry_v3_sim.py` / `type_chemistry_v3_check.py`, `species_balance_v1_sim.py` / `species_balance_v1_check.py`, `proposal_stack_check.py` |
| WP6 | `passives_statuses_v4_sim.py` / `passives_statuses_v4_check.py` (Low AP Burst +1 AP under M6), `rarity_v2_impl_check.py`, `rarity_fit_check.py` |
| WP7 | `ai_decision_quality_v3_sim.py` / `ai_decision_quality_v3_check.py` |
| WP8 | All WP1/WP2 scripts, `ap_denial_endgame_check.py` (M2 with and without the zero-AP payoffs; payoff uptake), `move_cost_curve_v3_sim/check` (new 1 AP rows: VPA vs the existing 1 AP band and the 2 AP medians; `lossless_spark` at power 32 priced as if 1 AP), `hp_no_caps_sim.py` (`core_drill` %-max-HP vs the N HP package, walls applied after the 10%), `walls_barriers_v3_sim.py` / `walls_barriers_v3_check.py` (`core_drill` into Ice Wall / Ember Wall), `stack_2v2_sim.py` / `projected_meta_2v2_sim.py` (2v2 shredder focus, partner Keepalive), `rarity_v2_impl_check.py`, `rarity_v2_decisions_check.py`, `rarity_v2_projected_meta_check.py`, `rarity_fit_check.py`, `rarity_power_v2_check.py` (confirm no pool changed; all WP8 moves are Candy-only), `no_effect_moves_check.py` (0 AP move list incl. `crystal_focus`'s gate) |
| Release gate | All of the above, plus `stack_2v2_sim.py` and `projected_meta_2v2_sim.py` for M4–M6 in 1v1 and 2v2, early/mid/late bands |

### 5.1 Pending sim rounds

| Round | For | What it tests | Metrics / pass bar | Output |
|---|---|---|---|---|
| **SR-D16** | D-16 partner borrow (held) | Three timings, each with max 1 AP borrowed per turn and the partner required to have unspent AP: **(a)** borrow at selection (a 3 AP move can be picked with 2 AP; the partner shows -1 immediately); **(b)** borrow on cast as a fizzle safety net (only when drained short; the partner loses 1 AP mid-turn and may fizzle its own move); **(c)** reserve at selection, take on cast (the move is flagged "may borrow 1"; the partner's 1 AP is held in reserve, used only if needed, released otherwise). Grok's lean: (c). | Fizzle rate (M1 / M1b) for both the borrower and the partner; partner disruption (partner fizzles, partner moves downgraded); fight length vs D-02 (M6 mid and late no higher than the N baseline); M4; 1v1 and 2v2, early/mid/late bands, with and without the WP1/WP2 drain kit | A short report for Cronus to pick a variant (or reject); then WP3b is specified |
| **SR-WP8** | WP8 kit (D-05 hook consumers, D-07, D-08, D-09, D-10) | Against the decided drain kit (no cap, no floor) and the N baseline, 1v1 and 2v2, early/mid/late: **(1)** each new 1 AP move alone and the 6 non-shredder moves together (D-02 neutrality), with `packed_shot` / `splinter_shot` at power 19 (Cronus: stay for now) and, as the fallback arm, at the Common line (power 17); **(2)** `core_drill` at 10% with walls and mitigation applied after the 10% (Cronus, 2026-11-01), plus the fallback levers (once per turn per user, 8%, Recharge 1), with wall-heavy cells (Blockwyrm, Keyper wall builds, Ice Wall / Ember Wall up) and 2v2 double-shredder focus; **(3)** Double-Spend Guard (passive) and Keepalive, alone and together, vs Transaction Tax / Fee Collector / Memory Leak / Drained stacks, using the WP8 turn-start order (Leak lands before Fee Collector); **(4)** Rest: cleanse with chemistry debuffs (decided, final) vs the Taxed-only baseline ((ii) dropped, no arm); **(5)** zero-AP moves (picked by Cronus): `lossless_spark` (power 32), `trickle_charge` and `backtrace`, each alone and all 3 together, plus `crystal_focus` gated, in drain-heavy cells (Memory Leak + Fee Collector + Transaction Tax + Drained); report uptake (share of 0-AP turn starts where a payoff fired or was used), M2 (zero-AP share and longest run) with and without them, M6 for `lossless_spark` and `trickle_charge` as a report, not a gate (Cronus, t120u; also by-turn-2 KOs after a turn-1 Memory Leak, a self-inflicted 0-AP start search, and 2v2 with two Lossless carriers; no fallback levers), M4 for `backtrace` and gated `crystal_focus`, and the ungated 0-cost moves under Taxed (report) | **M6 mid and late no higher than the N baseline for every new 1 AP move, both drain guards and the Rest cleanse (D-02 neutrality); `lossless_spark` and `trickle_charge` reported, not gated (Cronus, t120u)**; M4 no stall flag; M1 = 0; M2 (zero-AP share and longest run) reported, thresholds proposed; M3 VPA reported vs the 1 AP band and the 2 AP medians; M7 confirms no pool changed | Sim report for Cronus: final roster, the Uncommon pricing call, the `core_drill` lever, Keepalive's form, and the Lossless Spark / Trickle Charge report (no fallback levers) |

---

## 6. Out of scope / rejected / held (PROPOSAL)

- **Rejected (Cronus, 2026-11-01):**
  - G1 per-turn drain cap (D-07) and G2 1 AP floor (D-08); replaced by WP8 design work.
  - Rest protected AP (D-09 B/C).
  - G4 audit-only / re-costing `baseline_shot` (D-10 A/B); replaced by WP8 spark moves.
  - Packet Skim onto Kitsauto, AP-08 (D-13).
  - AP Router into Validape or any pool (D-15 B/C).
  - Using the cost curve as a hard power target or M3 floor (D-17 A/B).
  - All heavy power raises: Deep Dig, Hammer Sync, Fork Split, `volatile_shot` (D-18).
  - Cryo's extra riders (D-19 B), Deep Dig wall-shatter (D-21 B), Cinder Burst 2 AP or detonate (D-22), Fork Split `Exposed` (D-23), Bulwark Blow changes (D-24 A/B).
  - Passive spread into learn pools and Uplink trigger expansion (D-27).
  - AI heavy bank, AI-02 (D-29).
  - HP-02 soft Atk/Def ratio (D-31).
  - Zero-AP passives `power_save` and `backpressure` (D-08; (Cronus, t118u, 2026-11-01 6:10 PM CT)).
  - Rest option (ii) +1 AP next turn (D-09; (Cronus, t118u, 2026-11-01 6:10 PM CT)).
  - Fallback levers for Lossless Spark and Trickle Charge (Cronus, t120u, 2026-11-01 7:40 PM CT).
  - The stored-loadout audit before the server equip check (the game is not live; Cronus, t120u, 2026-11-01 7:40 PM CT).
  - The free HP-pick respec in D-01 / WP0b (the game is not live, so no players have HP picks; Cronus, 2026-11-01 7:51 PM CT).
  - The unequip-and-flag outcome for entanglement type changes (entanglement happens only upon encounter, so the loadout is formed and checked then; Cronus, 2026-11-01 7:51 PM CT).
- **Held (not this round):** partner borrow (D-16, pending SR-D16), Hammer Sync partner rider (D-20), Heavy Overcharge (D-25; D-26 N/A), Fragile Shell HP-03 (D-32).
- **Deferred (future work item, not WP8):** removing dual-typing (secondary type) entirely (Cronus, t118u, 2026-11-01 6:10 PM CT); where it lives in code is listed in WP8 track 3 (dual-type note).
- **Out of scope, separate step (Cronus, t120u, 2026-11-01 7:40 PM CT):** tier-weighted Candy settlement per `KNOWN_RARITY_WEIGHTS_v1` (server settlement, per-tier pools, Unity reveal). WP8's rarity labels assume it; see WP8 track 3 (Candy rarity).
- **Future, out of scope (Cronus, 2026-11-01 7:51 PM CT):** an "entangler" item that entangles an existing Chainling. Rule recorded for when it ships: the whole loadout must be unequipped first, or entangling happens automatically if no moves are bound (WP8 track 3).
- **Picked by Cronus, numbers pending SR-WP8:** WP8 zero-AP moves (track 2: `lossless_spark`, `trickle_charge`, `backtrace`) and `crystal_focus`'s gate. **Decided, design PROPOSAL:** the server equip check by type (track 3). **Drafted, pending SR-WP8 (PROPOSAL):** WP8 new 1 AP moves and `core_drill` (all Candy-only), Keepalive, and Double-Spend Guard's numbers (its passive form and its name are decided; name final per Cronus t120u). Rest's cleanse, including chemistry debuffs, is decided and final (D-09).
- **Still excluded by the r37 handoff:** income changes, cap changes, Bulwark Blow's AP, Thread Lock on a pool, wall percent edits, Prime and Surge. New move ids are excluded for WP0a–WP7; WP8 is the decided exception (D-10 overrides the rarity plan's "existing moves only" line, Cronus 2026-11-01); all WP8 moves are Candy-only, so no learn pool changes.
- `Docs/GameTheory/`: untouched.

## 7. Code-ref verification (2026-11-01, `git grep` and reads on the live tree)

| Original ref | Verified | Correct ref |
|---|---|---|
| `CombatResolver.cs:1063` `ApplyFeeCollectorDrains` | Correct | Call at 1063; method at 7214; `FirstLivingOpposingActor` defined at 7254 |
| `CombatResolver.cs:7214–7278` | Correct | — |
| Ember Wall `:7455` (Appendix A §1.1) | Approximately right | `ResolveWallStrikeApDrain` is at **7458**; 7455 is inside its stale doc comment |
| `TriggerPassiveMove :4572–4601` | Correct (loop) | Method starts at 4548 |
| `CombatActionEligibilityService.cs:294` `ResolveProjectedSameTurnGiftAp` | **Wrong name** | `ResolveCommittedFasterGiftAp` at **273**; 294 is mid-method |
| `CombatApService.cs:101` `Drain` | Correct | — |
| `UtilityEffectExecutor.DrainAp :1112` | **Method name wrong** | `DrainApEffect` at **1058**; the `ResolveUtilityTarget(source, target, effect);` call at 1112 is correct |
| `StealAp` (PS-04) | **No such method** | Inline `_apService?.Steal(...)` at `UtilityEffectExecutor.cs:109` |
| Rest `CombatSelectionCoordinatorUGUI.cs:322` | Slightly off | `Commit(CombatAction.Pass(_actingTeamIndex));` at **334**; 322 starts the confirm handler |
| `AIHelpers.EstimateDamage(actor, target, move)` | **Signature wrong** | `EstimateDamage(ChainlingInstance attacker, MoveInstance insc)` at `AIHelpers.cs:229`; there is no target parameter |
| `Moves.csv:150` `memory_leak` | **Wrong** | **95** |
| `Moves.csv:157` `transaction_tax` | **Wrong** | **71** |
| `Moves.csv:89` `system_reset` | **Wrong** | **94** |
| `Moves.csv:143` `grind_tax` | **Wrong** | **215** (BOSS_ONLY) |
| `Moves.csv:40` `ap_donation`, `:63` `ap_router`, `:163` `automated_pressure`, `:209` `bulwark_blow` | Correct | — |
| `SpeciesMovePools.csv:7` kitsauto, `Statuses.csv:3` Drained | Correct | — |
| G4 "make `baseline_jab` … cost 1 AP" | Already true | `baseline_jab` is already 1 AP, power 16 (`Moves.csv:4`) |
| Turn-start hook "right after `ProcessStartOfTurnForTeam`" | Incomplete | Three sites: `ExecuteTurnWithAI` 338–342, `ExecuteTurn2v2Internal` 379–383, `BeginTurn` 1285–1289 |
| (D-11) `RechargeTurns` meaning | Verified | Cast stamps `Recharging` with `turnsRemaining = rechargeTurns` (`CombatResolver.cs:1991–1997`); end-of-turn tick at `StatusProcessor.cs:261–267` (`StatusInstance.Tick`, `StatusInstance.cs:106–116`); selection block `CombatActionEligibilityService.cs:65` / `IsMoveRecharging` `:418`; log text `FormatPlayerFacingRecharge` `CombatResolver.cs:591–603` (`skippedTurns = rechargeTurns - 1`, `:597`); bench ticking `StatusProcessor.TickRechargeWhileBenched` `:320`; tests `CombatRuntimeFixTests.cs:220`, `CombatDecisionRoundTests.cs:23–28`. **"Cast, wait 1 full turn, castable again" = `RechargeTurns = 2`** (Memory Leak is 0 today at `Moves.csv:95`). |
| (D-03) Fee Collector card text | Verified | `Moves.csv:75`: "the foe who acts first loses 1 AP if they have more AP than you." |
| (D-05) Passive trigger points | Verified | `PassiveTriggerPoint`, `CombatResolver.cs:4813–4827`: no on-targeted trigger exists |
| (D-06) Taxed plumbing | Verified | `Statuses.csv:33` Taxed is `ChemistryOnly`; `NextMoveAPSurcharge:1` payload used by `risk_marker` (`Moves.csv:155`); field `nextMoveApSurcharge` at `ChainlingInstance.cs:180` (highest wins `:199`); stale expiry `ChainlingInstance.cs:235–241` |
| (D-28) Low AP Burst | Verified | `Moves.csv:57` `low_ap_burst`: Speed +3, `APAtMost:1` |
| (WP8) Drain chokepoint | Verified | Every AP drain goes through `CombatApService.Drain` (`CombatApService.cs:101`); `Steal` calls it (`:117`). Callers: `CombatResolver.cs:4755`, `:5230`, `:5550`, `:7241`, `:7474`; `UtilityEffectExecutor.cs:109`, `:458`, `:583`, `:1086`, `:1106`, `:1113`; `StatusProcessor.cs:218`. Regen cuts are a separate path (`StatusProcessor.ResolveTurnStartRegenCut` `:303`, applied `:473`). `Drain` has no source parameter. |
| (WP8 / D-09) Cleanse order, Pass | Verified | `StatusProcessor.Cleanse` (`:912`) walks `statuses` from the end (newest first) and removes `General`-origin debuffs only; `CleanseLongestRemaining` at `:933`; `UtilityEffectExecutor.ApplyCleanse` `:715`. Engine Pass branch `case CombatActionType.Pass` at `CombatResolver.cs:1607`. |
| (D-05) `OnTargeted` insertion points | Verified | Move cost `TrySpendCost` `CombatResolver.cs:1875`; `BuildResolvedTargetsForMove` call `:1944` (power branch); `OnAction` dispatch `:1979`; `OnHit` dispatch `:2698`. |
| (D-10) %-max-HP damage | Verified absent | Only `healPercentMaxHP` and `counterDamagePercentMaxHP` exist (`UtilityEffectPayload.cs:28–29`, `MoveInstance.cs:101`); `core_drill` needs a new damage mode. |
| (WP8) Candy equip rule | Verified | `SpeciesMoveEquipRules.Evaluate` `SpeciesMoveEquipRules.cs:13–58` (summary `:6–9`): exclusive owner `:28–38`, typeless `:40–41`, primary type `:43–44`, entangled type `:46–47`, Meme primary `:49–50`, per-species off-type exceptions `:52–53`, else `TypeIncompatible` `:55–57`. Caller `ChainlingLoadout.CanEquip` `ChainlingLoadout.cs:135` (`Evaluate` call `:143–151`); equip panel `ChainlingMoveEquipPanel.cs:160`, `:401` (`DescribeFit` `:474`). Test `SpeciesMovePoolRulesTests.cs:11–43`: entangled passes `:33`, off-type exception passes `:34`, secondary type fails `:35` (question dropped, Cronus 2026-11-01), Meme any `:42`. Off-type lookup `:91–96`; exceptions non-empty on Balloom, Crackett, Hopoch, Kodiax, Marrowhead (species asset line 27); Ghost is Meme-primary (`Ghost.asset:18`). No server-side type check (fix decided, WP8 track 3): `pvp_party.ts:165–187` (`prepareLockedParty`: boss-only `:175`, known AP cost `:176–177`). |
| (WP8) Candy pool | Verified | `CombatServerTablesExporter.BuildKnownPools` `CombatServerTablesExporter.cs:183–186` → `BuildCandyOnlyPool` `:225–242` (player-obtainable via `MoveAvailability.IsPlayerObtainable` `MoveAvailability.cs:25`, not tagged `NO_CANDY` (for example `Moves.csv:207`, `:208`, `:215`), and in no species `learnableMoves` / `exclusiveMoves` / `flagshipMove`). `KNOWN_POOL_HASH` `:209`, `ComputePoolHash` `:253`; generated `Supabase/functions/_shared/known_pool.generated.ts` (135 entries, rechecked 2026-11-01). Today's draw is uniform: `deriveKnownResult`, `ownership_spine.ts:474–475` (`KNOWN_POOL[readU32(digest, 0) % KNOWN_POOL.length]`, HMAC entropy, no VRF call); Ultra-curve tier weighting is decided (Cronus, t120u), and its settlement is a separate step. |
| (WP8) Turn-start order | Verified | `ProcessStartOfTurnForTeam` `CombatResolver.cs:459–478` (per slot `StatusProcessor.ProcessStartOfTurn` `StatusProcessor.cs:422`; regen with cut `:473–479`); `ProcessStartOfTurnTriggersForTeam` `CombatResolver.cs:480–492` (per slot: `OwnerTurnStart` armed windows `:489`, then `TurnStart` passives `:490`); `ProcessArmedWindows` `:3761–3786` (walks the list from the end, `:3771`); Memory Leak window `activateOnTurn = turn + 1` (`UtilityEffectExecutor.cs:419`), drain in `ApplyArmedWindowEffects` `:570–583`; payload `ArmUtilityWindow:OwnerTurnStart:1:1:-2:…` (`Moves.csv:95`). Regen cut reads the live status (`StatusProcessor.ResolveTurnStartRegenCut` `:303–315`). |
| (WP8) Zero-AP gate hooks | Verified | `ActiveConditionType` has only `None`, `SelfHPBelowPercent` (`MoveEnums.cs:148–152`); Gate refusal `ActiveConditionNotMet` `CombatActionEligibilityService.cs:68–74`; `EvaluateActiveCondition` `:439–459`; resolve-time `EvaluateActiveConditionAtResolve` `:413`; `GetEffectiveApCost` `:351–364` (0-cost moves floor at 0, `:359`; a surcharge raises them); `TrySpendCost` accepts cost 0 (`CombatApService.cs:23–31`). 0-AP actives already ship: `ap_boost`, `fuel_surge`, `crystal_focus`, `ap_reserve`. `crystal_focus` ("At 0 AP heal 10% MaxHP and gain Speed +1.") has no `ActiveConditionType`, so it is usable at any AP (gate decided, Cronus 2026-11-01). Drains floor at 0 (`CombatApService.cs:101`, `:107`). |
| (WP8) `crystal_focus` today | Verified | `Moves.csv:116` (Frozen, Common, 0 AP, heal 10% max HP, Speed +1 self, no `SelectionPolicy` / `ActiveConditionType` / `ResolveConditions`); `Move_crystal_focus.asset` matches; Candy-only (`known_pool.generated.ts:38`, `move_ap.ts:62`, `stamp_rules.generated.ts:191`, `gameplay-manifest.json:3427`); importer `Combat2DataImporter.cs:857`, `:905`; parity `CombatMovesCsvParityAuditor.cs:184`, `:265`; `APAtMost` is resolve-time only (`MoveResolveProfile.cs:554`); scripts `rarity_fit_check.py:1975–1979`, `:2372`, `no_effect_moves_check.py:211`; `BATTLE_MOVE_BALANCE_BY_RARITY.md:325` says Uncommon (stale). |
| (WP8) Candy rarity, same-type bonus | Verified (rarity facts rechecked 2026-11-01) | Candy draw today is uniform (`ownership_roll_known` → `deriveKnownResult`, `ownership_spine.ts:474–475`, HMAC entropy, no VRF call; `known_pool.generated.ts` has no rarity field; 135 entries). Devnet VRF tier roll deployed: `lib.rs` `roll_tier` `:2771–2783`, `update_roll_odds` `:1295–1339`; Known `RollOdds` `CVCKchtRhzva72kXLS45cE1pQJr22H9KkQGr9bXySPg3`, `odds_version` 2, Ultra weights 640000 / 250000 / 90000 / 17000 / 2800 / 200 ppm, `pool_hash` `a73693d8…7067` = local `KNOWN_POOL_HASH`. `KNOWN_RARITY_WEIGHTS_v1.md:5`: server settlement, per-tier pools and Unity reveal "Not started"; the deployed edge function (v44, Oct 28) has 10 baseline moves. Ultra-curve weighting decided (Cronus, t120u); settlement out of scope. `ownership_spine.ts:1057–1068` (the same 64 / 25 / 9 / 1.7 / 0.28 / 0.02% curve) is the stamp-result rarity of Known moves. Same-type bonus off: `enableStab: 0` (`CombatResolverConfig_Default.asset:24`; `stabMultiplier` 1.2; `DamageCalculator.cs:404–405`). Humpacked is the only Compressed-primary species (`Humpacked.asset:18`); Blockwyrm is Block (`primaryType: 3`), Keyper Encrypted (4). |
| (WP8) Server equip paths | Verified | `profile_set_loadout/index.ts` (RPC `profile_set_loadout_atomic` `:45`, `statusFor` `:68`); SQL `Supabase/migrations/20261013234258_unified_move_inventory.sql:403` (ownership, slot, seal, escrow, duplicate, passive cap 2 `:533`; no type check; `service_role` grant `:582`; mirror in `Supabase/supabase/migrations`); `profile_commit_starter/index.ts:19`; `pvp_party.ts` entangled map `:23` (used `:160`), `prepareLockedParty` `:165–187`; `CombatServerTablesExporter.cs` paths `:15–17`, `BuildCurrentTables` `:42–56`, header `manifestHash` `:48`; battle service `ServiceModels.cs:72`. |
| (WP8) Dual-type references | Verified | All 19 species assets `secondaryType: 0` (line 19); full list in WP8 track 3 (dual-type note). |
| (WP8) Guard A rename clash check | Verified | git grep: 0 hits for `double_spend`, `DoubleSpend`, `nonce_lock`, `lossless`; "rate limit" appears in `solana_rpc_proxy/index.ts`, `solana_rpc_proxy_test.ts`, `backend/Chainbound.BattleService/Program.cs`. Chemistry `Firewall` status `StatusProcessor.cs:432`. |
| (WP8 / D-09) Cleanse origin | Verified | `StatusProcessor.Cleanse` removes only `StatusOrigin.General` debuffs (`StatusProcessor.cs:919`); `CleanseLongestRemaining` likewise (`:933`). Rest's chemistry-inclusive cleanse needs a variant. |
| (WP8) `core_drill` mitigation path | Verified | `DamageCalculator.cs:181–197`: `CalculateMitigation` (`:455–496`) multiplies surviving fractions of every live mitigation source that matches the contact type (each source limited by the existing `mitigationSingleSourceCap`), then damage `x (1 - mitigation)`; power-based mitigation floor `:199–206`; final `Math.Floor` `:218`. Melee walls: Ice Wall 40%, Ember Wall 50% (+1 AP retaliation drain). Ranged-only barriers: Barrier Wall 25%, Vapor Barrier 30%. `firewall_passive` is projectile-only (`Moves.csv` `UtilityEffects`). |

## 8. Conflict register

| Proposal item | Conflicts with | What the source says | Decision / status |
|---|---|---|---|
| G1 cap, G2 floor, G3 protected AP | r37 #8 | "Do not invent shielded AP, a second cap, or a new named status." | **Resolved:** D-07 and D-08 rejected the cap and floor; D-09 = A (no protected AP). No waiver needed. |
| WP8 drain guards (Double-Spend Guard, formerly Drain Firewall; Keepalive) | r37 #8 | As above | **Overridden (Cronus, 2026-11-01):** Cronus asked for two drain-guard moves. Guard A is a holder-only per-turn drain limit (the "second cap" r37 #8 rules out) and Guard B protects regen. Both are proposed as flags with no new named status. |
| WP8 zero-AP payoffs | r37 #8 | As above | **Checked (2026-11-01, PROPOSAL design):** no shielded AP, no cap, no new named status. The design adds one turn-scoped flag (`startedTurnAtZeroAp`) and one active condition; the passive trigger point is no longer needed (both passives dropped, Cronus 2026-11-01). One-off effects are written in the card text; no new status is applied (Backpressure's Taxed went with it). `trickle_charge`'s +1 lands with the regen and can be drained, so it is not shielded AP. No waiver needed. |
| WP8 new 1 AP moves (D-10) | Rarity plan, r37 handoff, this file's header | "Existing moves only; no new move definitions" | **Overridden, then not exercised (Cronus, 2026-11-01):** D-10 overrode the rarity plan's "existing moves only" line. Cronus has since decided that every WP8 move is Candy-only: no species learn-pool placement and no displaced moves. That line is a pool-composition rule, so with no pool placement it is not exercised, and no pool exceptions are needed. The two exceptions flagged earlier (`core_drill` on kodiax, `rapid_strike` on forkrook) are withdrawn. |
| WP8 Uncommon 1 AP moves at 19.84 VPA | M3 / D-10 bar (at or below the 2 AP median 18.92 unless sim-neutral) | Cronus asked for alignment with the existing 1 AP moves (16.6–25.7) | **Gate (Cronus, 2026-11-01: `packed_shot` and `splinter_shot` stay at power 19 for now):** SR-WP8 must show them sim-neutral (M6), or they drop to the Common line. |
| `core_drill` 10% max HP | D-02 (keep all of N's gain), D-01 (5) (target-max-HP damage stays on full max HP) | Scales with the HP N adds | **Gate:** SR-WP8 M6 at 10%, then the fallback levers in order. Walls and mitigation reduce it after the 10% (Cronus, 2026-11-01; WP8 track 3). |
| Rest option (ii) +1 AP next turn | D-09 B rejected (protected AP); D-02 | B was "+1 protected AP" | **Resolved (Cronus, t118u, 2026-11-01 6:10 PM CT):** (ii) is dropped; D-09 final is Taxed clear plus cleanse. |
| Rest cleanse removes chemistry debuffs | `StatusProcessor.Cleanse` is General-only (`StatusProcessor.cs:919`); the `cleanse` move reads "Remove up to 3 General duration debuffs" | Chemistry-origin statuses are outside cleanse today | **Decided (Cronus, 2026-11-01):** Rest's cleanse includes chemistry debuffs such as Drained. Proposed as a Rest-only variant; the `cleanse` move and the `Cleanse:N` payload stay General-only (WP1 item 4). |
| Candy equip rule as Cronus stated it ("typed moves on any Chainling of that type, typeless on any") | `SpeciesMoveEquipRules.Evaluate` (`SpeciesMoveEquipRules.cs:13–58`) | Code: typeless on anyone; typed on the **primary** or the **entangled** type; Meme-primary species equip any type; 1–2 per-species off-type exceptions; the **secondary** type does not count (`SpeciesMovePoolRulesTests.cs:35`) | **Resolved (Cronus, t118u, 2026-11-01 6:10 PM CT):** the rule is by TYPE, and entangled and Meme-type Chainlings count, which matches the code. The secondary-type question is dropped: dual-typing is to be removed (Deferred). No client code change. |
| Equip rule enforced only on the client | `Supabase/functions/_shared/pvp_party.ts:165–187` (`prepareLockedParty`) | The server checks boss-only moves (`:175`) and a known AP cost (`:176–177`), not type eligibility | **Decided (Cronus, t118u, 2026-11-01 6:10 PM CT):** add a server-side check by type, mirroring the client rule from exported data (WP8 track 3). 12 more Candy-only moves make an off-type equip more tempting. |
| `core_drill` "Epic, learn weight 0.28" | Candy draw (`ownership_spine.ts:474–475`) | Candy draws are uniform over `KNOWN_POOL` today | **Resolved (Cronus, t120u, 2026-11-01 7:40 PM CT):** the species learn weight does not apply (no pool placement), but Candy rarity is weighted by the Ultra curve, so `core_drill` at Epic is about 1 in 1,412 pulls once tier-weighted Candy settlement ships. Today's Candy draw is still uniform; that settlement is a separate step outside this master (WP8 track 3). |
| "Drain Firewall" name | Chemistry status `Firewall` (`StatusProcessor.cs:432`, projectile mitigation) and `firewall_passive` (`Moves.csv`, projectile hits 25% less) | Three different "Firewall" rules | **Resolved (Cronus, t118u, 2026-11-01 6:10 PM CT):** renamed to Double-Spend Guard (`double_spend_guard`); name confirmed final (Cronus, t120u, 2026-11-01 7:40 PM CT). No clash found. |
| `lossless_spark` (power 32, 0 AP, Legendary) | D-02 (keep all of N's gain); M3 / D-10 bar (at or below the 2 AP median 18.92 unless sim-neutral) | A free hit of about 32.7 expected on the mid board, above every 1 AP move and the Legendary median 28.67 | **Resolved (Cronus, t120u, 2026-11-01 7:40 PM CT):** Cronus's numbers stand, with melee contact and 95 accuracy. No fallback levers. SR-WP8 measures and reports M6 (incl. turn-2 KOs and 2v2 double carriers), not as a gate. `trickle_charge` (AP gift) is treated the same way. |
| Ungated 0-cost moves (`ap_boost`, `fuel_surge`, `ap_reserve`) ignore Taxed | `GetEffectiveApCost` today (`CombatActionEligibilityService.cs:351–364`) | Taxed raises a 0-cost move to 1 AP | **Decided (Cronus, t120u, 2026-11-01 7:40 PM CT):** every 0-cost move costs 0 under Taxed and is never blocked for AP (WP8 track 2). SR-WP8 reports the effect. |
| `crystal_focus` 0 AP gate | `rarity_fit_check.py:1975–1979` (C23, C12/C25) and `no_effect_moves_check.py:211` assume today's ungated row | Scripts pin the current data | **Recorded:** update the scripts with the data change (WP8 track 2). |
| M2 "AP floor >= 1" metric, Goal G-B | D-08 (no floor) | The metric assumed the G2 floor | **Resolved:** M2 rewritten as a zero-AP exposure report; G-B rewritten. |
| M3 / MC-02 VPA bar (22.0 / 23.5) | D-17, D-18 | Riders only, no power raises | **Resolved:** M3 report-only; `HeavyMoves_ClearNonlinearVpaTarget` not a gate. |
| D-09 Rest clears Taxed | Existing Taxed expiry (`ChainlingInstance.cs:235–241`) | Unused surcharge already lapses at the end of the next turn | **Addressed (Cronus, 2026-11-01):** Rest also cleanses the most recent debuff, chemistry debuffs included (chosen default, WP8 follow-up), so Rest has value even where the Taxed clear is redundant. The WP1 test still records when the Taxed clear matters. |
| D-33 active-drain fizzle | Goal G-A / M1 "no post-selection fizzle" | M1 counted every fizzle | **Resolved:** M1 scoped to passive / turn-start sources; active-drain fizzles reported as M1b. |
| D-06 B removes Defensive Reflex's self-drain | Original WP2 change 3 | Original paired the self-drain removal with option A | **Resolved (Cronus, 2026-11-01):** self-drain removal accepted "for testing." |
| MC-03 Option B (Bulwark 2 AP); r35 #1 | r37 #6 and handoff | "Leave it at 3 AP, power 50, Epic." | **Resolved:** D-24 keep. |
| Deep Dig 80/82; Hammer Sync 86 | r35 #9, #10 | "Leave `deep_dig` at 72 / 4 AP." / "Leave `hammer_sync` at 80 / 3 AP." | **Resolved:** D-18 no raises. |
| Cryo certain slow, Bulwark cut, power-34 taps | r37 line 485 | These wait | **Resolved:** D-19 overrides for Cryo (ships); D-24 keeps Bulwark; taps stay out. |
| HP-01 + HP-02 together (Part 3 #5) | r37 line 486 | Burst ratio plus taper: "together they are the stall risk" | **Resolved:** D-31 rejected HP-02. |
| Full taper (HP-01, Part 3 #5) | r36 line 302, r36 Q2 | Ship the half taper 18→14 with current walls; full taper plus walls defaults to no | D-01 (Decided 2026-11-01: N) |
| Heavy Overcharge | r38 line 304 | "Do not buff Burn, Shatter, Charged, or Discount. They are the part of chemistry that makes fights shorter." | **Held:** D-25. |
| Automated Pressure TurnStart rule | r38 line 348 | EoT `DrainAP:1:100%:RandomEnemy` | **Resolved:** D-05 new on-targeted rule overrides both. |
| Passive spread into pools | r38 Q8, rarity plan | New passives into pools default no; Shattered Armor removed from Marrowhead; Minefolk no change | **Resolved:** D-27 no spread. |
| `ap_router` into Validape; `packet_skim` onto Kitsauto | Rarity plan, r35 `node_tap` | Validape and Kitsauto: "Leave their membership." | **Resolved:** D-13 and D-15 keep pools. |
| AI heavy bank | r34 Q1, line 17 | Wild CPU stays on the chip, no bank | **Resolved:** D-29 no bank. |
| AP gifts (D-14, D-28, PS-05) | D-02 = A (none given back) | Every AP gain shortens fights | **Gate:** each must pass M6 or carry an offsetting cost. 2026-11-06 rerun: D-14 and D-28 pass (delta 0); PS-05 fails and is exempt, measured and reported only (Cronus, 2026-11-06). |
| Internal: Deep Dig 82 vs 80; Fork Split 64 vs 62; Charged "+2 both" vs "+1 both / +2 solo"; AP-01 Turn 1 tie test vs the gate | This file | — | **Resolved:** D-18 (no raises), D-26 (N/A), D-04 (tie expects no drain). |

**Implementation order (proposal):** WP0a, WP0b, WP1, WP2, WP3a, WP4, WP6, WP7. WP8 after SR-WP8 and Cronus's decisions. WP3b after SR-D16. WP5 parked. (WP numbering unchanged.)

## 9. Implementation readiness (readiness pass, 2026-11-01 7:40 PM CT; updated 2026-11-01 7:51 PM CT after the fifth follow-up)

Every item still Open, Held, pending or "to verify" in this file after the fifth follow-up. Classes: **(a)** blocks implementation now (needs Cronus or a code read first); **(b)** settled by a sim round (SR-D16, SR-WP8) or by a WP's own M6 acceptance sim, and does not block other WPs; **(c)** deferred or out of scope. No new decisions are made here.

**(a) Blocks implementation now**

| Item | Where | What is needed | Blocks |
|---|---|---|---|
| Outcome when a mutation changes a Chainling's type and makes an equipped move ineligible | WP8 track 3 (type change, mutation) | Cronus confirms the PROPOSAL default (unequip ineligible moves, keep them owned, flag the loadout) or picks another outcome; a suggestion to reuse the entanglement rule (unequip the whole loadout first, or automatic if no moves are bound) is noted there. The recheck itself is decided, and the entanglement case is decided (loadout formed and checked on encounter). | The mutation recheck code only |
| Code reads at the start of their WP (no Cronus decision) | WP0a AP-09 (`Drained` duration vs `StatusClock.IsTurnStartRegenCut`); WP0b item 4 (where `effectValue` / `effectValueLocked` is persisted, before the locked DUR remap); WP1 item 4 (how much Rest's Taxed clear adds over `ExpireStaleNextMoveApAdjustments`); WP8 track 3 (whether `Chainbound.BattleService` accepts party move lists; where the PvP config that would carry `EQUIP_RULES_HASH` is served; the code paths that form the loadout when a Chainling is entangled on encounter, and that apply a type-changing mutation) | A `git grep` or read by the implementer | Only the sub-step each one names |

**Resolved since the readiness pass (Cronus, 2026-11-01 7:51 PM CT):** the DUR base (raw, pre-taper; WP0b item 2) and the entanglement case of the type-change outcome (loadout formed and checked on encounter; WP8 track 3). The free HP-pick respec (WP0b item 9) is removed.

**(b) Settled by a sim round; does not block other WPs**

- D-16 partner borrow (Held): SR-D16; blocks WP3b only.
- WP8 proposed numbers: SR-WP8 (the 1 AP roster, `packed_shot` / `splinter_shot` at 19 vs the Common line, the `core_drill` lever, Double-Spend Guard's and Keepalive's numbers and Keepalive's form, `trickle_charge` and `backtrace` numbers, M2 thresholds). WP8 starts after SR-WP8 (implementation order above).
- `lossless_spark` and `trickle_charge`: measured and reported in SR-WP8, not gated (Cronus, t120u).
- WP-level M6 gates (D-02) on the D-14 router gift, D-19 Cryo slow, D-28 Low AP Burst and PS-05 `on_crit_bonus`: checked by each WP's own sim rerun (section 5). They gate that WP's acceptance, not the start of any WP. **Rerun 2026-11-06:** D-14, D-19 and D-28 pass (delta 0 in every gated cell). PS-05 fails and is exempt from the gate, measured and reported only (Cronus, 2026-11-06).

**(c) Deferred or out of scope**

- Held: D-20 (Hammer Sync rider), D-25 (Heavy Overcharge; WP5 parked), D-32 (Fragile Shell). D-26 is N/A.
- Removing dual-typing (future work item).
- Tier-weighted Candy settlement per `KNOWN_RARITY_WEIGHTS_v1` (Cronus: separate step); WP8's rarity labels assume it.
- A future "entangler" item for existing Chainlings (Cronus, 2026-11-01 7:51 PM CT; rule recorded in WP8 track 3).
- `BATTLE_MOVE_BALANCE_BY_RARITY.md:325` lists `crystal_focus` as Uncommon (stale; not edited here).

---

## Appendix A: Original findings (verbatim, all PROPOSAL)

The text below is the original file unchanged. IDs S01–S07, AP-01..AP-09, MC-01..MC-04, PS-01..PS-06, HP-01..HP-03, AI-01..AI-03 and G1–G5 keep their meaning. Where it says "Recommended Default: Yes", section 3 supersedes it as an open decision. Code refs are corrected in section 7.

# Combat Issues Master V3: AP Race, Passives, Anti-Stall Guardrails & Heavy Payoffs

**Status: PROPOSAL.** Nothing in this file is decided unless it cites a dated decision by Cronus. Every task explicitly states whether it is a **bug fix (ready to implement)** or a **balance/design proposal (needs Cronus's approval)**.

- **Date:** 2026-11-01 (America/Chicago).
- **Supersedes for new work:** [COMBAT_ISSUES_MASTER_V2.md](COMBAT_ISSUES_MASTER_V2.md) (Part B of V2 was already superseded on 2026-10-31 when Signature-only chemistry landed in the engine).
- **Evidence base:**
  - [PASSIVES_AND_STATUSES_V4_ANALYSIS.md](Design/PASSIVES_AND_STATUSES_V4_ANALYSIS.md) (54 PASS check, passive/status clock & strip sims)
  - [AP_ECONOMY_TEMPO_V3_ANALYSIS.md](Design/AP_ECONOMY_TEMPO_V3_ANALYSIS.md) (97 PASS check, AP calendars & denial locks)
  - [MOVE_COST_CURVE_V3_ANALYSIS.md](Design/MOVE_COST_CURVE_V3_ANALYSIS.md) (98 PASS check, VPA curve & 1-4 AP ladder)
  - [WALLS_BARRIERS_MITIGATION_V3_ANALYSIS.md](Design/WALLS_BARRIERS_MITIGATION_V3_ANALYSIS.md) (244 PASS check, 1-hit walls & HP taper soak)
  - [AI_DECISION_QUALITY_V3_ANALYSIS.md](Design/AI_DECISION_QUALITY_V3_ANALYSIS.md) (AI chip-lock and Utility boss audit)
  - [BURST_CEILING_DURABILITY_V1.md](Design/BURST_CEILING_DURABILITY_V1.md) (soft Atk/Def ratio & same-hit rider audit)
- **Hard constraints:** Preserve the learn-pool rarity rules (`3 at body tier or lower + 1 at body tier or one step higher + 1 unique strictly-highest signature`; starters keep a unique top-rarity signature). Do not touch `Docs/GameTheory/`. Maintain CRLF line endings.

---

## Executive Thesis: Reframing Combat Around the "AP Race"

The V3/V4 simulation scripts (`ap_economy_tempo_v3_sim.py`, `move_cost_curve_v3_sim.py`, `passives_statuses_v4_sim.py`) exposed a critical gap between **how the sims model combat** and **how Chainbound is meant to be played**:

1. **Why 2 AP Chips Beat 3–4 AP Heavies Today:**
   - In `MOVE_COST_CURVE_V3_ANALYSIS.md` (`§c`), learnable typed value-per-AP (VPA) is **flat-to-inverted** as AP cost rises:
     - **1 AP:** `25.67` VPA
     - **2 AP:** `20.60` VPA
     - **3 AP:** `19.06` VPA
     - **4+ AP:** `18.28` VPA
   - Because every Chainling starts at `0 AP` and gains `+2 AP/turn`, a 2 AP move fires on Turn 1 and every turn thereafter. A 3 AP or 4 AP move requires giving up Turn 1's attack (passing or clicking a 0 AP utility), yet delivers **less damage per AP** than two 2 AP chips!
   - Furthermore, the sims assume a "greedy 1v1 click" where active passives that accelerate AP (`turn_start_ap_gain`, `immutable_ledger`, `uplink`, `conductive_counter`, `shattered_armor`, `ap_reserve`) or team AP transfers (`ap_donation`, `ap_router`) are either unpooled, ignored by `AggressiveAI`, or absent from 11 of the 17 playable species.
2. **The Intended Core Loop (The Dual AP Contest):**
   - **Contest 1 — The Ramp Race:** *"Who can reach 3–4 AP faster (via passives, partner AP borrowing, or chemistry `Charged`/`Discount`) to land a battle-swinging heavy hit instead of a 2 AP poke?"*
   - **Contest 2 — The Denial Race:** *"Who can tax or drain the right enemy slot at the right moment to delay their 3–4 AP swing turn—without both teams locking each other at 0 AP and stalling the match?"*

This document lays out the exact mechanics, targeting rules, team-borrowing systems, heavy-move payoffs, and anti-stall guardrails needed to make that vision real, followed by the consolidated V3 Master Issue Tables.

---

## Part 1. Deep-Dive Proposals: Passive AP Drain, Team AP Borrowing, Anti-Stall Guardrails & Heavy Payoffs

### 1.1 Passive AP Drain Targeting: How It Works Today & How It Should Be Reasoned With

 Cronus asked: *"When a chainling has a passive that drains AP from an enemy, how is this action reasoned with? Which of the opposing chainlings has their AP drained? Is it the chainling on the opponent's team that acts first that should get their AP drained, or should it be the first opponent that targets the chainling with this equipped passive?"*

#### What the Engine Actually Does Today (Code Audit)
Right now, the codebase has **three incompatible passive AP-drain patterns**, and two of them are broken or hidden from the player:

1. **`Fee Collector` (`CombatResolver.cs:1063`, `7214–7278` — First Opposing Actor in Speed Queue):**
   - **When it fires:** Inside `BuildActionQueue`—**after** both players have already locked in their moves for the turn, right before actions execute!
   - **Who it targets:** `FirstLivingOpposingActor(executionOrder, team.teamIndex)` — the fastest living enemy in the action queue, *if* `firstFoe.currentAP > holder.currentAP`.
   - **Why this is a problem:** Because it fires *after* move selection, the victim selected a 2 AP move that was legal when they clicked it, and then `Fee Collector` silently drains 1 AP before their turn and causes their move to **fizzle (`LogNoApActionFailed`)**! And if the fastest enemy is executing a `0 AP` Swap or `1 AP` poke while the *slower* enemy is banking `4 AP` for a nuke, `Fee Collector` drains the fast poke and ignores the banker.
2. **`Automated Pressure` (`Moves.csv:163`, `UtilityEffectExecutor.cs:1060–1115` — Random Foe at End of Turn):**
   - Currently drops a random stat, and `PASSIVES_AND_STATUSES_V4_ANALYSIS.md` (`Phase D`) proposed changing it to `DrainAP:1:100%:RandomEnemy` at End of Turn.
   - **Why End-of-Turn Random Drain is weak:** A random target removes player agency, and an End-of-Turn drain hits `0 AP` against any opponent who spent their 2 AP that turn (`STATUS_ECONOMY_AND_PRODUCER_GAPS_V2` `VAL-02`).
3. **`Ember Wall` (`CombatResolver.cs:7455` — Reactive Drain on the Attacker Who Hits You):**
   - Drains 1 AP from the attacker when they strike the wall.

#### The Proposal: Split Passive AP Drain into Two Deterministic, Telegraphed Archetypes

In competitive 2v2 (*Cassette Beasts*, *Pokémon VGC*, *Pokémon TCG*), resource denial is only fun when **both players can reason about it before locking in their turn**. Random drains feel like noise; hidden post-selection fizzles feel like bugs. We should establish **two clear targeting rules** mapped to type identity:

```mermaid
flowchart TD
    subgraph Proactive["Archetype A: Proactive Turn-Start Tax (Bot / Gas Identity)"]
        P1["Fires at TurnStart (AFTER +2 AP Regen, BEFORE Action Selection)"]
        P2["Target Rule: Enemy with HIGHEST Current AP\n(Tie-breaker: Fastest Speed)"]
        P3["Player Read: Player sees actual available AP (e.g. 1 AP instead of 2)\non the HUD BEFORE choosing moves. Zero surprise fizzles!"]
    end

    subgraph Reactive["Archetype B: Reactive Contact/Target Toll (Block / Encrypted / Staked Identity)"]
        R1["Fires OnBeingTargeted or OnDamageTaken (Once Per Turn)"]
        R2["Target Rule: The FIRST enemy that targets or hits the Passive Holder"]
        R3["Player Read: Telegraphed on Target Preview ('TOLL: -1 AP' or 'Surcharge +1 AP').\nOpponent can play around it by targeting the partner!"]
    end
```

* **Archetype A — Proactive Turn-Start Drain ("Highest AP, Tie-Break Fastest Speed"):**
  * **Used by:** `Fee Collector` (Gas) and `Automated Pressure` (Bot).
  * **Timing change:** Move `ApplyFeeCollectorDrains` from `BuildActionQueue` (`CombatResolver.cs:1063`) to **`ProcessStartOfTurn` (right after `+2 AP` TurnRegen, before `TurnPhase.ActionSelection`)**.
  * **Target rule:** Drain 1 AP from the opposing active Chainling with the **Highest Current AP** (breaking ties by **Highest Speed**, i.e., the one that acts first).
  * **Why "Highest AP -> Fastest" beats "Acts First":**
    * On Turn 1 (when both foes have 2 AP), it deterministically drains the **foe that acts first** (your first option!), stopping their Turn-1 2 AP tempo play.
    * On Turn 2+, if Enemy A spent down to 2 AP while Enemy B banked up to 4 AP for a heavy move, it smartly drains **Enemy B (the 4 AP banker)** instead of wasting the drain on a fast Enemy A who only wanted to click a 1 AP move or swap!
    * Because it resolves before `ActionSelection`, the drained player sees their true AP bar when picking moves—no surprise action-fizzles.
* **Archetype B — Reactive Target Toll ("First Opponent That Targets/Hits This Chainling"):**
  * **Used by:** Defensive/Control passives or thorny tanks (e.g., a reworked `Defensive Reflex` or `Spite Counter` / `Ember Wall`).
  * **Target rule:** The **first opposing Chainling that targets or damages this Chainling** each turn loses 1 AP (or gains `Taxed +1 AP` on their next move).
  * **Why this creates great 2v2 dynamics:** It acts as a **soft taunt / deterrent** (like *Pokémon TCG*'s Rocky Helmet / *Cassette Beasts*'s contact triggers). The attacker *chooses* whether to pay the 1 AP toll to focus down the passive holder, or redirect their attack into the partner!

---

### 1.2 Team AP "Borrowing" & Acceleration: Reference to *Cassette Beasts* and *Pokémon TCG*

Cronus asked: *"On the flip side, we should also be looking into our AP gain passives, and how players can use the team dynamics to 'borrow' AP from partners to overcome some of the AP drain tactics. Look to Cassette Beasts moves/abilities for reference as they use a very similar combat structure. We may also look into Pokemon TCG and how they value energy cards and all the energy gain/drain strategies."*

#### How *Cassette Beasts* and *Pokémon TCG* Solve This
* **In *Cassette Beasts*:**
  * Base regen is +2 AP/turn (max 10), and heavy signature moves cost 4–5 AP (`Headshot`, `Last Rites`).
  * Players overcome AP drain and reach 4–5 AP on Turn 1–2 via **0-AP / 1-AP AP-Share & Passive Triggers**:
    * **`AP Factory` / `AP Starter`:** Passive +1 AP at turn start or battle start so a support monster naturally overflows AP.
    * **`Broadcast` / `AP Donate` / `Fuse`:** One partner acts as the **Battery**, funneling their AP into the **Carry** so the Carry can fire a 4 AP move on Turn 1 or overcome an enemy `AP Drain`.
    * **`Roll Again` / `Critical AP`:** Triggered AP generation on crits or type-advantage hits.
* **In *Pokémon TCG*:**
  * Standard attachment is strictly 1 Energy per turn (the equivalent of +2 AP regen). Crushing Hammer / Team Flare Grunt (Energy denial) can stall a lone attacker forever *if* you only attach 1 Energy from hand.
  * The entire competitive meta revolves around **Energy Acceleration Engines** (*Baxcalibur*, *Gardevoir ex*, *Archeops*, *Dark Patch*) and **Energy Switch / Tag Team** routing: moving Energy from a benched/support Pokémon onto the active attacker during the same turn so the attacker goes from 1 Energy to 3–4 Energy immediately, bypassing disruption.

#### What Chainbound Already Has in Code (That Nobody Can Use Today!)
When we inspect `CombatActionEligibilityService.cs:294–350`, **your engine already has a brilliant "Same-Turn AP Gift Projection" system coded!**
- If Ally A is faster than Ally B and queues `ap_donation` (2 AP) or `ap_router` (2 AP) targeting Ally B, `CombatActionEligibilityService.ResolveProjectedSameTurnGiftAp` **adds +2 AP to Ally B's available AP during move selection on that exact same turn!**
- That means on Turn 1 (both allies at 2 AP), a fast Ally A can click `ap_donation` (giving 2 AP to Ally B), and a slower Ally B can **immediately select and fire a 4 AP heavy move on Turn 1!**
- **Why does this never happen in battles or sims?**
  1. **Neither `ap_donation` nor `ap_router` is in ANY species learn pool!** (`SpeciesMovePools.csv` has 0 holders for both; they are Candy-only).
  2. **The Net-AP Math is +0:** `ap_donation` costs 2 AP and transfers `paidCost` (2 AP). You spend 100% of Ally A's turn and 2 AP just to move 2 AP to Ally B (Net team AP = 0). If Ally A was drained to 1 AP by Bot/Gas, **Ally A can't even cast `ap_donation` or `ap_router` because they cost 2 AP!**

#### Concrete Proposals for Team AP Borrowing & AP Gain Passives

1. **Introduce the "Spotter / Overclock Borrow" Mechanic (1 AP Cost -> Grants Partner +2 AP, or Free 1-AP Borrow Toggle):**
   - **Rework `ap_router` (Node, Uncommon) & `ap_donation` (Typeless, Uncommon) so they work under AP Drain:**
     - Change `ap_router` to cost **1 AP** and grant the ally **+2 AP** (Net +1 Team AP, `Recharge: 1` / authored 2). Now, even if your Node support (`Validape`) was hit by `Drained` (regen cut to +1 AP) or `Packet Skim` (drained to 1 AP), it can **still spend its 1 remaining AP** to boost its partner by +2 AP!
     - Put `ap_router` into `Validape`'s learnable pool (or make it an innate Node support option) so players actually have access to same-turn AP projection.
2. **Add the "Partner Battery / Relay Borrow" Rule (Inspired by *Pokémon TCG* Energy Switch & *Cassette Beasts*):**
   - **Mechanic — "Emergency Borrow (Overdraft)":** When selecting a move for Chainling B, if Chainling B is **1 AP short** of a move (e.g., at 1 AP trying to cast a 2 AP move due to enemy AP drain, or at 2 AP trying to cast a 3 AP move), Chainling B can **Borrow 1 AP directly from their active partner's unspent AP pool** (max 1 AP borrowed per turn, only if the partner has $\ge 1$ unspent AP after their queued action, or if the partner chooses `Rest / Pass`).
   - **Why this solves both problems at once:**
     - **Breaks AP Drain Locks:** If an opponent drains your main attacker down to 1 AP, your partner can take a cheap 1 AP poke (leaving 1 AP unspent) and let your main attacker **borrow that 1 AP** to still fire their 2 AP or 3 AP move!
     - **Accelerates 3–4 AP Heavies:** On Turn 1, if Partner A clicks a **1 AP move** (leaving 1 AP in their bank), Partner B (at 2 AP) can borrow Partner A's leftover 1 AP to fire a **3 AP Heavy Move on Turn 1** without Partner A having to completely pass their turn!
3. **Expand Active AP-Gain Passives Across the Roster (11 Species Currently Have 0 Passives):**
   - Right now, only 7 passives are in learn pools, and `Passives V4` showed 11 playable species have **zero passives**.
   - Give distinct, conditional **+1 AP acceleration passives** (capped at +1 AP per turn per passive) to the archetypes meant to ramp into 3–4 AP heavies:
     - **Tank / Bruiser Ramp (`Immutable Ledger` on Blockwyrm, `Conductive Counter` on Forkrook/Kodiax):** Gain +1 AP the first time you take damage each turn. Attacking into the tank literally charges their 3–4 AP heavy move for Turn 2!
     - **Synergy / Support Ramp (`Uplink` on Validape):** Expand `Uplink` so it triggers (+1 AP to ally) not just on stat buffs, but whenever the holder applies `Charged`, heals an ally, or uses a 1 AP setup move.
     - **Precision / Aggressor Ramp (`Shattered Armor` / `On Crit Bonus` on Minefolk/Marrowhead):** Landing a super-effective or critical hit grants +1 AP (once per turn), letting a Turn-1 2 AP poke chain into a Turn-2 3 AP heavy.

---

### 1.3 Anti-Stall Guardrails: Preventing Mutual 0-AP Lockouts

Cronus noted: *"Now, this should also lead to the eventual stall out theory where both players just end up draining AP from one another where it renders them both action-less every turn. So there should definitely be guardrails in place, and those require a lot of thinking through."*

Here are the **five concrete guardrails** that guarantee AP denial remains a high-skill tempo tool (delaying a 3–4 AP heavy by a turn) and **can never lock a Chainling out of acting**:

| Guardrail | Exact Rule | What It Prevents |
|---|---|---|
| **G1. Per-Target AP Loss Cap (-1 AP/turn from Foes)** | A Chainling can lose at most **1 AP per turn from enemy active/passive drains** (`DrainAP`, `StealAP`, `Fee Collector`, `Ember Wall`), and at most **1 AP from `Drained` regen-cut**. (Exceptions: `Memory Leak` is -2 AP with a mandatory 1-turn cooldown so it cannot be cast back-to-back). | Prevents 2v2 double-drain stacking (e.g., `Transaction Tax` + `Packet Skim` or `Fee Collector` + `Drained`) from wiping 2–3 AP every single turn. |
| **G2. The "Protected 1-AP Floor" on Turn Regen** | No combination of `Drained`, `MEV Extracted`, or turn-start passives (`Fee Collector`) can reduce a Chainling's **Start-of-Turn available AP below 1 AP**. Even if you ended last turn at 0 AP, were hit by `Drained` (+1 regen instead of +2), and face an enemy `Fee Collector`, your floor at the start of `ActionSelection` is **1 AP**. | Guarantees an active Chainling **always has at least 1 AP** on their turn unless they voluntarily spent it all on `All-In`. |
| **G3. "Rest / Overclock" Pass Action (Anti-Stall Valve)** | When a player selects the **`Rest` (Pass)** row in `MoveSelect` (`CombatSelectionCoordinatorUGUI.cs:322`), instead of doing nothing, the Chainling gains **+1 Bonus Protected AP at the start of next turn** (cannot be drained by enemy passives/moves this turn) OR removes `Taxed`/`Drained`. | In *Pokémon TCG* or *Cassette Beasts*, passing a turn builds resources. If you are taxed/drained and choose `Rest`, you are guaranteed to break out with 3+ AP on the next turn. |
| **G4. Every Pool Has a 1-AP "Spark" Move (or 0-AP Basic)** | Audit every species learn pool so that if a Chainling is drained to 1 AP, they are not forced to Pass. Alternatively, make basic typeless pokes (`baseline_jab`, `baseline_shot`) cost **1 AP** (at ~20–22 power) across the board. | Ensures `1 AP` (the Protected Floor from G2) always translates into a real combat action that advances the HP clock. |
| **G5. Cooldown on Heavy Denial (`Memory Leak` Recharge 1)** | `memory_leak` (Keyper, -2 AP next turn start) gets `RechargeTurns = 2` (1 skipped recast turn), and `transaction_tax` (Deghoul) becomes `DrainAP:1` instead of `StealAP:1`. | Eliminates the infinite 1v1 `Memory Leak` lock (`AP_ECONOMY_TEMPO_V3` `D1`, where a victim stays at `2,2,2,2` or `0,0,0,0` forever) and stops Deghoul from ramping while draining. |

---

### 1.4 Making 3 AP and 4 AP Moves Feel Like True Battle-Swingers

Cronus stated: *"We want moves that require more AP to ultimately feel like they do way more to swing a battle in your favor, damage and effects included."*

#### Why 3 AP and 4 AP Moves Underperform Today (The Math)
Look at the current VPA ladder in `MOVE_COST_CURVE_V3_ANALYSIS.md`:
- A **2 AP** move has a median VPA of **`20.60`** (about `41` damage on the mid board) and fires on **Turn 1** with zero setup risk.
- A **3 AP** move has a median VPA of **`19.06`** (about `57` damage) and requires either passing Turn 1 or generating +1 bonus AP.
- A **4 AP** move has a median VPA of **`18.28`** (about `73` damage) and requires two turns of AP (equivalent to two 2 AP moves that would have dealt `41 + 41 = 82` damage *and* triggered Chemistry twice!).
- **In short:** Two 2 AP moves deal **more total damage (`82` vs `73`)** and trigger **two Chemistry reactions instead of one**, with zero risk of getting interrupted by AP drain while banking!

#### Proposal: The "Nonlinear AP Payoff Curve" & "Overcharge Riders"

In *Pokémon TCG* and *Cassette Beasts*, paying 3–4 resources on a single attack isn't linear (`2x cost = 2x damage`); it is **super-linear (`2x cost = 2.25x value`)** because of the **tempo risk and opportunity cost** of banking AP.

1. **Step Up the Target VPA Curve by AP Cost (+10% at 3 AP, +20% at 4 AP):**
   - Instead of flat/declining VPA (`20.6 -> 19.1 -> 18.3`), anchor the rarity-adjusted VPA multiplier to AP cost:
     - **1 AP (Poke / Utility Setup):** `0.90x` base rarity VPA (~16–18 VPA). Low damage, used for priority finishes, 1-AP drain turns, or utility riders.
     - **2 AP (Standard Bread-and-Butter):** `1.00x` base rarity VPA (~20.5 VPA, ~41 dmg). Reliable, keeps the clock moving.
     - **3 AP (Heavy Swing):** `1.15x` base rarity VPA (~23.5 VPA, ~70 dmg **plus a guaranteed high-impact rider**). Worth banking +1 AP or borrowing 1 AP from a partner!
     - **4 AP (Finisher / Haymaker):** `1.25x` base rarity VPA (~25.5 VPA, ~95–102 effective value across damage + battlefield swing). Landing a 4 AP move should feel like an Ultimate!
2. **Give Every Learnable 3 AP and 4 AP Move a Guaranteed "Battle-Swing Rider":**
   - A 3–4 AP move should never just be "a slightly bigger number that can still whiff its 25% secondary effect":
     - **`Cryo Ray` (3 AP, Frozen Legendary):** Make `Speed -2` **100% guaranteed** (up from 25%, `MOVE_COST_CURVE_V3` Proposal 3) and apply to both foes or strip 1 buff.
     - **`Hammer Sync` (3 AP, Node Legendary):** Power 80 -> **86**, and on hit grants **+1 AP (`Charged`) to your partner** (stacking with Node chemistry so your partner immediately chains their own 3–4 AP heavy!).
     - **`Deep Dig` (4 AP, Mined Uncommon):** Power 72 -> **82**, **bypasses Walls/Barriers** (or shatters the target's active Wall before dealing damage) and grants self `Def +1`.
     - **`Volatile Shot / Gas War` (4 AP, Gas Uncommon):** Power 72 -> **84** (or change from single-target to `AllEnemies` splash at 65% to justify the 4 AP + self-surcharge).
     - **`Fork Split` (4 AP, Forked Legendary):** Hits `AllEnemies` at Power 56 -> **64** and applies `Exposed` (or double-triggers `Focus` +15% on the primary target).
     - **`Cinder Burst` (3 AP, Burned Common):** Either drop to **2 AP** (so Cinislug has a Turn-1 Burned attack) OR keep at **3 AP**, raise hits/power, and make it immediately trigger **1 tick of active `Burn` on the target** ("Detonate").
3. **chemistry "Heavy Overcharge" Rule (Systemic Bonus for 3+ AP Typed Moves):**
   - **Rule:** Because two 2 AP moves trigger Chemistry twice while one 4 AP move only triggers Chemistry once, **any damaging move that costs $\ge 3$ AP and hits for Chemistry Advantage triggers an "Overcharged" version of its Type Signature!**
     - **Examples:**
       - **Burned (3+ AP Advantage):** Applies **Burn Tier II (12%)** immediately on the first hit (instead of Tier I 6%).
       - **Bot (3+ AP Advantage):** Applies `Drained` (next regen -1) **AND** immediately drains 1 unspent AP if the target hasn't acted yet.
       - **Node / Mined (3+ AP Advantage):** Grants **+2 AP (`Charged` to both self and ally)** at end of turn instead of +1.
       - **Shard / Glitched (3+ AP Advantage):** `Shattered` / `Exposed` lasts **2 turns** instead of 1 turn.
   - **Why this is a game-changer:** It requires **zero new status icons** (it uses the exact same Signature statuses already in the engine!) and gives players an immediate, visceral reason to race to 3–4 AP instead of spamming 2 AP moves!

---

## Part 2. Consolidated V3 Master Issue & Proposal Tables

This section updates the master tracking tables from `COMBAT_ISSUES_MASTER_V2.md` with everything verified as landed on 2026-10-31 / 2026-11-01 and organizes the remaining work into five actionable tracks.

### Track S: Already Landed Since Master V2 (Do Not Rebuild)

| ID | System | What Landed in the Engine (Verified by V3/V4 Checkers) | Verification Tag |
|---|---|---|---|
| S01 | Chemistry | **Signature-only chemistry is live.** `SignatureChemistryRules.TryGetSignature` maps each of the 13 types to 1 reaction; `Meme` has 0; the 4 pair overrides and `chemistryOutputMode` are removed. | `PV4-SIG-LIVE`, `AP-SIG-LIVE`, `C-SIG` |
| S02 | Chemistry | **Backlash retired.** The 2 `BacklashType` cells deal 1.2x advantage damage and apply no status. | `PV4-BACKLASH`, `C-BACKLASH` |
| S03 | Statuses | **Drained is now a Start-of-Turn Regen Cut (-1).** Cuts next turn's `TurnRegen` from +2 to +1 instead of whiffing at End of Turn on an empty bank. Chip reads `REGEN CUT`. | `PV4-DRAINED-CUT`, `C-DRAINED-CHIP` |
| S04 | Statuses | **Signature Burn (Rugged) & Kindled.** Burn ticks for 6% MaxHP (12% on reapply) for 2 ticks; `BurnedTokens` heals the applier on both Kindled and Burn ticks; Kindling card updated. | `PV4-BURN-6`, `PV4-BURN-HEAL`, `PV4-KINDLE-TEXT` |
| S05 | Statuses | **Immovable Stance card fixed.** Promised swap-immunity text removed; grants `MeleeDef +2` for 2 turns and reverts. | `PV4-IMMOVABLE-TEXT` |
| S06 | Moves | **Rarity V2 Cost & Rebuild Edits.** `hammer_sync` and `cryo_ray` are 3 AP; `all_in` is Mythic 4 AP power 100 (ally AP wipe); `script_loop`, `viral_surge`, `wildcard_swap`, `extraction_hit`, `status_resistance` payloads are live. | `C-HAMMER`, `C-CRYO`, `C-ALLIN`, `C-SCRIPT` |
| S07 | Walls | **1-Hit Tiered `BlockWindow` Family.** All 8 walls/barriers are 1-hit, 2-turn, `PRIOR`, recharge 1 (authored 2), exclusive 1-block-per-unit. Swap and KO clear blocks. | `W3-ADDBLOCK-HITS1`, `W3-SWAP-CLEAR` |

---

### Track A: AP Economy, Drain Targeting, Team Borrowing & Anti-Stall Guardrails

| ID | Task | Current State / Evidence | Proposed Fix / Rule | Acceptance Test | Label |
|---|---|---|---|---|---|
| **AP-01** | **Move `Fee Collector` to TurnStart & Target Highest-AP Foe** | `CombatResolver.cs:1063`, `7214–7278` runs `ApplyFeeCollectorDrains` inside `BuildActionQueue` *after* players select moves, causing surprise move fizzles and draining a fast 1-AP poker instead of a slower 4-AP banker. | Move `ApplyFeeCollectorDrains` to `TurnStart` right after `ProcessStartOfTurnForTeam` (+2 AP regen) and **before** `ActionSelection`. Target the opposing active Chainling with the **Highest Current AP** (tie-break: highest Speed), if their AP > holder's AP. | `FeeCollector_DrainsHighestApFoeAtTurnStart_BeforeSelection`: Foe A (Speed 80, 2 AP) and Foe B (Speed 50, 4 AP); Fee Collector drains Foe B to 3 AP before move selection; on Turn 1 tie (both 2 AP), drains faster Foe A. | **Design & Engine Proposal (needs Cronus's approval)** |
| **AP-02** | **Reactive AP Toll Archetype ("First Foe That Targets/Hits Holder")** | No passive currently implements the reactive "drain the enemy that attacks me" rule (`Defensive Reflex` drains the *holder's* own AP at EoT!). | Rework `defensive_reflex` (or add a reactive trigger option) so the **first opposing Chainling that damages/targets the holder each turn** loses 1 AP (or gets `Taxed +1 AP`), removing the self-AP drain on `defensive_reflex`. | `ReactiveApToll_DrainsFirstAttackerOnly`: Foe A hits holder and loses 1 AP; Foe B hits holder same turn and loses 0 AP; Foe A hitting holder's partner loses 0 AP. | **Design Proposal (needs Cronus's approval)** |
| **AP-03** | **Anti-Stall Guardrail 1 & 2: Per-Target Drain Cap (-1/turn) & Protected 1-AP Turn Floor** | `CombatApService.cs:101` (`Drain`) floors at `0` with no per-turn cap (`AP-NO-DRAIN-CAP`). Stacking `Drained` (regen -1) + `Transaction Tax` (-1) or `Fee Collector` (-1) leaves a victim at `0 AP` before they can act. | 1) Track `apDrainedByFoesThisTurn` on `ChainlingInstance`; cap non-Leak enemy drains at **1 AP per target per turn**.<br>2) In `ProcessStartOfTurn`, enforce a **Protected 1-AP Floor** so turn-start regen cuts + turn-start passive drains can never drop a living Chainling below `1 AP` entering `ActionSelection`. | `AntiStall_ProtectedOneApFloor_AndPerTurnDrainCap`: A Chainling at 0 AP with `Drained` facing `Fee Collector` still enters `ActionSelection` with 1 AP; a second enemy `DrainAP` in the same turn drains 0. | **Design & Engine Proposal (needs Cronus's approval)** |
| **AP-04** | **Anti-Stall Guardrail 3: `Rest` (Pass) Grants +1 Protected AP / Clears Tax** | Passing a turn (`CombatAction.Pass`) currently does nothing except leave unspent AP vulnerable to enemy drains. | When a Chainling executes a voluntary `Pass` (`Rest`), clear `Taxed` (`nextMoveApSurcharge = 0`) and grant **+1 Protected AP** at the start of their next turn (immune to `DrainAP` during the rest turn). | `RestAction_ClearsTaxAndGrantsOneProtectedAp`: Taxed actor chooses Rest; surcharge clears and next turn opens with +1 bonus AP. | **Design Proposal (needs Cronus's approval)** |
| **AP-05** | **Team AP Borrowing ("Partner Overclock / 1-AP Borrow")** | `CombatActionEligibilityService.cs:294` supports same-turn gift AP from `ap_donation` / `ap_router`, but both cost 2 AP (net +0) and are in **0 learn pools** (`Moves.csv:40,63`). | 1) Change `ap_router` (Node) to **1 AP cost, grants Ally +2 AP, Recharge 1 (authored 2)** and place it in `Validape`'s pool.<br>2) Optional systemic rule: Allow an active Chainling that is **1 AP short** of a move to **Borrow 1 unspent AP** from their partner (max 1/turn) if the partner's queued action leaves $\ge 1$ AP unspent. | `PartnerBorrow_AllowsTurnOneThreeApHeavy`: Partner A (2 AP) queues a 1 AP move; Partner B (2 AP) borrows Partner A's 1 leftover AP to legally select and fire a 3 AP move on Turn 1. | **Design Proposal (needs Cronus's approval)** |
| **AP-06** | **Break the `Memory Leak` Infinite Lock (`RechargeTurns = 2`)** | `memory_leak` (`Moves.csv:150`, Keyper signature) removes 2 AP at next turn start with `RechargeTurns = 0`. Repeated casts lock a passer at `2,2,2,2` and a spender at `0,0,0,0` forever (`AP-LEAK`). | Set `RechargeTurns = 2` (1 skipped recast turn) on `memory_leak`. Keep 2 AP cost, -2 AP window, and `Speed +2`. Update description to note 1-turn recharge. | `MemoryLeak_HasOneTurnCooldown`: Cast on Turn 1 cannot be selected on Turn 2; victim reaches 4 AP on Turn 3. | **Balance Proposal (needs Cronus's approval)** |
| **AP-07** | **Change `Transaction Tax` from `StealAP:1` to `DrainAP:1`** | `transaction_tax` (`Moves.csv:157`, Deghoul signature) steals 1 AP (`AP-TAX-STEAL`), giving Gas a better AP denial + ramp button than Bot. | Replace `StealAP:1:100%:SingleEnemy:transaction_tax` with `DrainAP:1:100%:SingleEnemy:transaction_tax`. Cost stays 1 AP, Epic. | `TransactionTax_DrainsWithoutSelfGain`: Target loses 1 AP; Deghoul's AP does not increase. | **Balance Proposal (needs Cronus's approval)** |
| **AP-08** | **Restore Bot's Active Denial Button: `packet_skim` on Kitsauto** | Kitsauto (`SpeciesMovePools.csv:7`) has 0 active AP-drain moves (`AP-KITS-NO-DRAIN`); `packet_skim` (Bot, Common, 1 AP, `DrainAP:1`) is in no pool. | In `SpeciesMovePools.csv`, replace `refined_striker` with `packet_skim` on `kitsauto`. `fox_feint` remains the unique Epic signature. | `Kitsauto_LearnsPacketSkim_AndKeepsUniqueTopSignature`. | **Balance Proposal (needs Cronus's approval)** |
| **AP-09** | **Update `Statuses.csv` `Drained` Summary to Match Live Code** | `Statuses.csv:3` still says `Duration: 3`, `EoTAPChange: -1`, `"-1 AP at End of Turn"` while the engine runs a 1-turn Start-of-Turn regen cut (`AP-DRAINED-CATALOG-STALE`). | Update `Statuses.csv` row `Drained`: `Duration = 1`, `EoTAPChange = 0`, `EffectSummary = "Next turn AP regen is reduced by 1."` | `DrainedCatalogRow_MatchesRegenCutRuntime`. | **Bug Fix (ready to implement)** |

---

### Track B: Move Cost Curve & Heavy Move (3–4 AP) Payoffs

| ID | Task | Current State / Evidence | Proposed Fix / Rule | Acceptance Test | Label |
|---|---|---|---|---|---|
| **MC-01** | **Systemic "Heavy Overcharge" on 3+ AP Typed Advantage Hits** | Two 2 AP moves deal more damage (`82` vs `73`) and trigger Chemistry twice, making 3–4 AP moves suboptimal in `MOVE_COST_CURVE_V3` (`§c`). | When a damaging move with base `apCost >= 3` triggers a Chemistry Advantage reaction, upgrade the reaction to **Overcharged**:<br>- `Burn`: applies Tier II (12%) on hit 1<br>- `Drained`: cuts next regen by 1 AND drains 1 unspent AP now<br>- `Charged` (Node/Mined): grants +1 AP to *both* allies (or +2 AP if solo)<br>- `Shattered`/`Exposed`/`Slowed`/`Jammed`: duration becomes 2 turns instead of 1. | `HeavyOvercharge_ThreeApAdvantageUpgradesSignature`: A 3 AP Burned hit into Gas applies Tier II Burn (12%); a 2 AP hit applies Tier I (6%). | **Design Proposal (needs Cronus's approval)** |
| **MC-02** | **Upgrade 3–4 AP Learnable Heavy Move Riders & Power** | `cryo_ray` (3 AP) has only a 25% slow (`C-CRYO-SLOW`); `deep_dig` (4 AP) and `fork_split` (4 AP) lose to 2 AP chips on tempo VPA. | 1) `cryo_ray`: `Speed:-2:0.25:false` -> `Speed:-2:1.0:false` (100% slow).<br>2) `deep_dig` (4 AP): Power `72 -> 80` and add `Self:MeleeDef:+1` (or Wall-shatter rider).<br>3) `hammer_sync` (3 AP): Add `+1 AP to partner on hit` (`GainAP:1:100%:SingleAlly`).<br>4) `fork_split` (4 AP): Power `56 -> 62`. | `HeavyMoves_ClearNonlinearVpaTarget`: 3 AP learnable median VPA $\ge 22.0$; 4 AP learnable median VPA $\ge 23.5$; `CryoRay_SpeedDropIsCertain`. | **Balance Proposal (needs Cronus's approval)** |
| **MC-03** | **`Bulwark Blow` Cost 3 AP -> 2 AP (or Keep 3 AP & Add Shield Rider)** | `bulwark_blow` (`Moves.csv:209`, Blockwyrm Epic) is 3 AP, Power 50, VPA `14.48` (0.605 of Rare rate, `V2-07`). Note: `AP_ECONOMY_TEMPO_V3` warned dropping it to 2 AP gives Blockwyrm a Turn-1 hit, while `MOVE_COST_CURVE_V3` recommended 2 AP. | **Two options for Cronus:**<br>- **Option A (Tempo):** Keep at **3 AP**, raise Power `50 -> 65`, and grant self `25% Armor` for 1 hit so banking to Turn 2 feels like a true Epic tank haymaker.<br>- **Option B (Cost Curve V3):** Drop AP `3 -> 2` at Power 50. | Option A: `BulwarkBlow_ThreeApTankSwing`. Option B: `BulwarkBlow_CostsTwo`. | **Balance Proposal (Cronus to pick A or B)** |
| **MC-04** | **`System Reset` & `Grind Tax` Card Text Fixes** | `system_reset` (`Moves.csv:89`) says "skip your next action" (it only recharges the move for 1 turn, `V2-16`); `grind_tax` (`Moves.csv:143`) omits `Recharge 1` (`V2-17`). | Update `Description` on both rows in `Moves.csv` and reimport assets. | `MoveCards_MatchRechargeBehavior`. | **Bug Fix (ready to implement)** |

---

### Track C: Passives & Statuses V4 Fixes and Roster Distribution

| ID | Task | Current State / Evidence | Proposed Fix / Rule | Acceptance Test | Label |
|---|---|---|---|---|---|
| **PS-01** | **Fix `Low AP Surge` and `Low AP Burst` Dead Gates** | Both gate on `Self:APAtMost:1` at `TurnStart`, which runs *after* `+2 AP` regen (`PV4-LOWAP`), so they can never fire from 0 AP. `Low AP Burst` also grants `Speed +3` (`PV4-LOWAP-TEXT`). | Change both conditions to `Self:APAtMost:2`. Change `low_ap_burst` payload from `Speed +3` to `GainAP:1:100%:Self:low_ap_burst` ("When a turn starts with 2 or less AP, gain +1 AP"). | `LowApSurge_FiresWhenRegenLeavesTwoAp` and `LowApBurst_GainsOneApNotThreeSpeed`. | **Bug Fix + Balance Proposal (ready on confirm)** |
| **PS-02** | **Fix `OnMiss` Passive Owner (`Precision Focus` & `Reactive Ping`)** | `CombatResolver.cs` triggers `PassiveTriggerPoint.OnMiss` on both the attacker who missed and the defender who dodged (`PV4-ONMISS-BOTH`), and `precision_focus` has an empty CSV utility cell (`AP-FOCUS-EMPTY`). | Run `OnMiss` for the fighter who was attacked (or split `OnAttackMissed` for `precision_focus` vs `OnDodge` for `reactive_ping`), and populate `precision_focus`'s CSV utility cell. | `OnMissPassives_FireForCorrectOwner`. | **Bug Fix (ready to implement)** |
| **PS-03** | **Route Passive `stageChanges` Through `BuffGate` (Cipher Lock)** | `CombatResolver.TriggerPassiveMove` (`:4572–4601`) writes `stageChanges` directly without calling `BuffGate.FilterPositiveStage` (`PV4-CIPHER-SKIP`). | Filter positive `clampedChange` through `BuffGate.FilterPositiveStage` in `TriggerPassiveMove`, matching utility stages. | `PassiveStageRaise_RespectsCipherLock`. | **Bug Fix (ready to implement)** |
| **PS-04** | **Fix `DrainAp` RandomEnemy Fallback & Rework `Automated Pressure`** | `UtilityEffectExecutor.DrainAp` (`:1112`) calls `ResolveUtilityTarget(source, target, effect)` without `_rng` or `context`, so `RandomEnemy` falls back to `source` (draining yourself, `PV4-DRAIN-RANDOM`). | Pass `_rng, context` into `ResolveUtilityTarget` in `DrainAp` and `StealAp`. Rework `automated_pressure` to `TurnStart` proactive 1 AP drain on the highest-AP foe (pairing with `AP-01`). | `AutomatedPressure_DrainsFoeNotSelf`. | **Bug Fix (`DrainAp`) + Proposal (`automated_pressure`)** |
| **PS-05** | **Fix `On Crit Bonus` Trigger Column & 3 Passive Card Descriptions** | `on_crit_bonus` has `TriggerCondition = None` (`PV4-CRIT-TRIGGER`); `meme_momentum` omits miss AP drain (`PV4-MEME-TEXT`); `streamlined_flow` omits `minimum 1 AP` (`PV4-FLOW-TEXT`); `firewall_passive` collides with `Firewall` status name (`PV4-FIREWALL-NAME`). | Set `on_crit_bonus` trigger to `OnCrit` with `GainAP:1`; update descriptions on `meme_momentum` and `streamlined_flow`; rename `firewall_passive` display name to `Cipher Screen`. | `PassiveCardsAndTriggers_MatchRuntime`. | **Bug Fix (ready to implement)** |
| **PS-06** | **Remaining Master V2 Status Bugs (`R01–R08`)** | Check which of V2's `R01` (`bug_payoff` vs lowered stats), `R02` (`HODLed` peak +2), `R04` (`majority_pressure` text), `R07` (`crash_routine` DMG tag), `R08` (`status_resistance` 50% text) are still open in `Moves.csv`/`Statuses.csv`. | Apply the remaining text/flag cleanups in the same CSV batch before the manifest export. | `MasterV2ResidualBugs_AllGreen`. | **Bug Fix (ready to implement)** |

---

### Track D: Survivability, HP Taper & Burst Ceiling

| ID | Task | Current State / Evidence | Proposed Fix / Rule | Acceptance Test | Label |
|---|---|---|---|---|---|
| **HP-01** | **Apply the HP Taper (+36% at 102 HP to +28% at 168 HP, or Half-Taper)** | Cronus confirmed in this prompt that the HP increase proposal is a good idea. Currently `Keyper` is 102 HP and `Blockwyrm` is 168 HP (`PV4-HP-LIVE`). Full taper (+36% to +28%) lifts Mid 1v1 by-turn-2 from `43.4%` to `25.0%` and Late 1v1 median from `3.0` to `4.0` without crossing the stall threshold (`PASSIVES_AND_STATUSES_V4` `§d`). | Apply `round(baseHP * (1 + p))` across the 17 playable non-boss species (`p = 0.36` at 102 HP linearly down to `0.28` at 168 HP; Cofi Lootwak and Ghost excluded). | `SpeciesHpTaper_MatchesFormula_BossesExcluded`: Keyper base HP = 139, Blockwyrm = 215, Cofi = 168. | **Approved Direction (Cronus to confirm Full vs Half %)** |
| **HP-02** | **Optional: Soft Attack/Defense Ratio `(2 * Atk) / (Atk + Def)` & Post-Hit `Shattered`/`Exposed`** | `BURST_CEILING_DURABILITY_V1` showed that glass-cannon melee (`Crackett`) into low defense (`Keyper`) still 1-shots on Turn 1 even after the HP taper unless the linear `Atk/Def` ratio is softened and `Shattered`'s Def -1 applies *after* the triggering hit. | 1) In `DamageCalculator.cs`, evaluate `(2f * atk) / (atk + def)` (equal stats still = `1.0x`, extreme mismatch caps under `2.0x`).<br>2) Apply `Shattered` Def -1 and `Exposed` 1.15x starting on the *next* hit after the reaction triggers. | `BurstCeiling_CrackettDoesNotOneShotKeyperOnTurnOne`. | **Balance Proposal (needs Cronus's approval)** |
| **HP-03** | **Optional: Innate Fragile Shell on Base HP $\le 110$ Bodies** | `PASSIVES_AND_STATUSES_V4` (`§g #2`) proposed a 12% damage cut + 4% EoT heal when hit on the 5 lowest-HP species (`Deghoul`, `Forkrook`, `Keyper`, `Marrowhead`, `Rattlestake`). Together with the HP taper, this is the only cell that lifts Late 2v2 median from `2.0` to `3.0`. | Hold as an optional second lever if the HP Taper (`HP-01`) + Soft Ratio (`HP-02`) still leave 2v2 too fast in playtesting. | `FragileShell_LiftsLate2v2MedianToThree`. | **Balance Proposal (needs Cronus's approval)** |

---

### Track E: AI Decision Quality (Teaching the AI to Bank, Borrow & Deny)

| ID | Task | Current State / Evidence | Proposed Fix / Rule | Acceptance Test | Label |
|---|---|---|---|---|---|
| **AI-01** | **Fix `AIHelpers.EstimateDamage` (Include Defense, Attack-Stat Override & Chemistry)** | `AI_DECISION_QUALITY_V3_ANALYSIS.md` (`§b`) proved `EstimateDamage` ignores target Defense, `MeleeDef` attack overrides (`Bulwark Blow` scores 27 instead of 59.4), and walls (`PV4-AI-ESTIMATE`). | Update `AIHelpers.EstimateDamage(actor, target, move)` to divide by `target.GetEffectiveStat(defStat)`, respect `overrideAttackStat`, and multiply by active Wall/Barrier mitigation. | `AiEstimateDamage_RespectsDefenseAndStatOverride`. | **Bug Fix / AI Improvement (ready to implement)** |
| **AI-02** | **Teach `AggressiveAI` & `UtilityStatusAI` the "1-Turn Heavy Bank" Rule** | `AggressiveAI` never passes (`AP-AGG-NO-BANK`) and clicks a 2 AP chip every turn, locking itself out of 3–4 AP heavies on 10 of 17 species (`C-BANK`). | Allow AI to choose `Rest / Pass` (or a 1-AP setup/borrow) when: (a) a 3–4 AP move in its kit becomes affordable next turn, (b) that heavy deals $\ge 1.35\times$ the damage+rider value of the best legal 2 AP chip, and (c) the actor is not in lethal range this turn. | `AiHeavyBank_BanksOnTurnOneWhenHeavySwingsTurnTwo`. | **AI Proposal (needs Cronus's approval)** |
| **AI-03** | **Score AP Gain, Drain, Steal & Partner Transfer by Actual AP Swung (`UtilityStatusAI`)** | `UtilityStatusAI` (used by Bosses) gives a flat `+30` to any Utility move and ignores `GainAP`/`DrainAP` payloads, causing it to throw 64% of 1v1 decisions (`AI_DECISION_QUALITY_V3` `§a`). | Replace the flat `+30` category bonus with payload-based scoring: score `DrainAP` high only when it drops an enemy below their 2 AP or 3–4 AP threshold; score `Taxed`/`risk_marker` as `0` if targets are already Taxed. | `UtilityAi_DoesNotRecastTaxOnAlreadyTaxedFoes`. | **AI Proposal (needs Cronus's approval)** |

---

## Part 3. Summary of Decisions for Cronus

To move from analysis into implementation cleanly, here are the key design choices with recommended defaults:

1. **Passive AP Drain Targeting (`AP-01`, `AP-02`):**
   - **Proactive passives (`Fee Collector`, `Automated Pressure`):** Fire at **TurnStart (after +2 AP regen, before Move Select)** and target the enemy with the **Highest Current AP (tie-breaker: Fastest Speed)**.
   - **Reactive passives (`Defensive Reflex` / thorny tanks):** Fire **once per turn on the first enemy that targets/hits the holder**.
   - *Recommended Default:* **Yes to both.**
2. **Team AP Borrowing (`AP-05`):**
   - Make `ap_router` cost **1 AP to grant an ally +2 AP (Recharge 1)** and put it in `Validape`'s pool, **AND/OR** allow an active Chainling that is 1 AP short of a move to **Borrow 1 unspent AP** from their partner (max 1/turn).
   - *Recommended Default:* **Ship the `ap_router` 1->2 AP rework + allow 1-AP Partner Borrowing when the partner has unspent AP.**
3. **Anti-Stall Guardrails (`AP-03`, `AP-04`, `AP-06`, `AP-07`):**
   - Cap enemy drains at **-1 AP per target per turn** (except `Memory Leak`, which gets `Recharge 1`), enforce a **Protected 1-AP Floor** at TurnStart, make **`Rest` (Pass) clear `Taxed` and grant +1 Protected AP next turn**, and change `Transaction Tax` from `StealAP` to `DrainAP`.
   - *Recommended Default:* **Yes to all four guardrails.**
4. **Heavy Move (3–4 AP) Payoffs (`MC-01`, `MC-02`, `MC-03`):**
   - Add the **Heavy Overcharge** rule (3+ AP typed advantage hits apply the upgraded/2-turn version of their Type Signature) and buff the 3–4 AP move riders (`Cryo Ray` 100% slow, `Hammer Sync` +1 ally AP, `Deep Dig` power 80 + Def +1, `Bulwark Blow` 3 AP power 65 + Armor).
   - *Recommended Default:* **Yes.**
5. **Survivability Package (`HP-01`, `HP-02`):**
   - Ship the **HP Taper (+36% at 102 HP to +28% at 168 HP)** alongside the **Soft Attack/Defense Ratio `(2 * Atk) / (Atk + Def)`** so fragile bodies survive Turn 1–2 without causing late-game tank stalls.
   - *Recommended Default:* **Yes.**
