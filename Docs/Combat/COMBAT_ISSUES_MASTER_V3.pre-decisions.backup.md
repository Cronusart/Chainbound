# Combat Issues Master V3: Implementation Plan (AP Race, Anti-Stall Guardrails, Drain Archetypes, Heavy Payoffs)

**Status: Proposal, awaiting decisions.** Everything in this file is a PROPOSAL. Nothing here is decided until Cronus marks a row in the Decision Register as `Decided (date)`. No code, CSV, or asset has been changed by this rewrite.

- **Date:** 2026-11-01 (America/Chicago).
- **Replaces:** the earlier layout of this same file. The original findings are kept word for word in **Appendix A**, and a byte copy of the original is at `Docs/Combat/COMBAT_ISSUES_MASTER_V3.backup.md`.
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
- **Hard constraints (unchanged):**
  - Keep the learn-pool rarity rule: `3 at body tier or lower + 1 at body tier or one step higher + 1 unique strictly-highest signature`. Starters need a unique top-rarity signature.
  - Existing moves only; no new move definitions.
  - Do not touch `Docs/GameTheory/`.
  - Keep CRLF line endings.
- **Design principle (Cronus, 2026-11-01):** no caps on Chainling upgrades or customization. No hard caps, clamps, PvP max-HP limits, or soft caps / diminishing-return knees. Stacking is limited by rates and by which HP pool a heal reads, not by thresholds (r40 section 1). Existing slot rules (2 passive moves, one Durability modifier per move) are not HP caps.

---

## 1. Problem Summary (PROPOSAL)

- **Drain timing fizzles moves after they are picked.**
  - `Fee Collector` drains inside `BuildActionQueue`, after both sides have picked (`CombatResolver.cs:1063`).
  - It hits the first opposing actor in execution order, which can be a swapper or a fast 1-AP poker, rather than the foe that is banking.
- **Drain sources can stack.** Drained regen cut, Transaction Tax, Fee Collector, Ember Wall and Memory Leak can stack with no per-turn cap. `Memory Leak` has `RechargeTurns = 0`, so a passer can be locked at 2 AP and a spender at 0 AP.
- **Team AP sharing is dead content.**
  - `ap_donation` and `ap_router` cost 2 AP, which is net +0.
  - Both are in no learn pool.
- **3 and 4 AP moves do not pay off.** Their median VPA declines with cost: 2 AP 20.60, 3 AP 19.06, 4 AP 18.28 (r35). Two 2 AP chips beat one 4 AP heavy and trigger chemistry twice.
- **Several passives are dead or misfire.** These are bug fixes:
  - The Low AP gates.
  - The `OnMiss` owner.
  - The Cipher Lock bypass.
  - `RandomEnemy` drain hitting self.
  - The `on_crit_bonus` trigger.
- **The AI never banks and its damage estimate is wrong.**
  - `AggressiveAI` never passes.
  - `AIHelpers.EstimateDamage` ignores Defense.
  - `UtilityStatusAI` scores Utility flat.
- **Fights are short, and HP is the approved lever.** Cronus approved the HP increase direction. D-01 is decided (2026-11-01): r40 option N (half taper plus the cap-free HP package, WP0b).

## 2. Goals (PROPOSAL)

1. **G-A: Drains are visible before selection.** No move fizzles after selection because of a passive or turn-start effect.
2. **G-B: Nobody gets locked out.** No living active Chainling enters ActionSelection below 1 AP, and no repeatable drain lock exists.
3. **G-C: Cost buys value.** 3 and 4 AP learnables beat banked 2 AP chips on value per AP (VPA ordering below), within the fight-length budget.
4. **G-D: Fight length stays in band.** Fight length is measured against the chosen HP taper:
   - No stall flag.
   - No two-turn flag.
   - Fight-shortening items do not give back more of the taper's gain than D-02 allows.
5. **G-E: Rarity and scope rules hold.** The learn-pool rarity rules and the r37 handoff exclusions hold unless a decision explicitly overrides them.

### 2.1 Shared acceptance metrics (used by every WP)

| Metric | Definition | Target | Source of threshold |
|---|---|---|---|
| **M1 No post-selection fizzle** | Count of `LogNoApActionFailed` events (`CombatResolver.cs:2055`, called at `:1769` / `:1877`) whose AP shortfall came from a passive, a turn-start effect, or the Fee Collector hook | `0` across the full 1v1 and 2v2 sim grids and the new EditMode tests | Goal G-A |
| **M2 AP floor** | Minimum `currentAP` of any living active Chainling at the moment `state.currentPhase = TurnPhase.ActionSelection` is set | `>= 1` in every turn of every sim and test (needs D-08 = floor on) | Goal G-B |
| **M3 VPA ordering** | Median learnable VPA by AP cost, measured by `move_cost_curve_v3_sim/check` | `VPA(3 AP) >= VPA(2 AP)` and `VPA(4 AP) >= VPA(2 AP)`; MC-02's own bar is 3 AP median `>= 22.0` and 4 AP median `>= 23.5`; the exact curve is D-17 | MC-02 (Appendix A) |
| **M4 Stall** | Share of fights past turn 7 and median turn of first KO per format/band cell | No cell with median over 7 or past-7 share `>= 0.08` | r38 stall line (stricter than r37's 20%) |
| **M5 Two-turn** | Share of fights with first KO by turn 2 | No cell at `>= 0.50` (r37 two-turn flag) | r37 |
| **M6 Taper budget** | Mid 1v1 by-turn-2 share with the taper + the WP, versus the taper alone and versus today (r38 baseline 0.4338) | As set by D-02 (recommended: keep at least half of the taper's reduction) | D-02 |
| **M7 Rarity** | `rarity_v2_impl_check` / `rarity_fit_check` | All PASS; every five-move pool keeps a unique strictly-highest signature | Hard constraint |

---

## 3. Decision Register

Every row is **Open** unless its Status says `Decided (date)`. Defaults are recommendations only. "Shortens" means the item makes fights shorter. Every such item is tied to **D-01** (taper size) and **D-02** (budget). Under the recommended half taper (+18% at 102 HP to +14% at 168 HP) there is less HP cushion to spend.

| ID | Question | Options | Recommended default | Rationale | Blocks | Status |
|---|---|---|---|---|---|---|
| **D-01** | HP taper size (HP-01) | A) Full +36%→+28%; B) Half +18%→+14%; C) None; N) r40 option N: half taper plus the cap-free HP package | **N** (adopted) | **Decision: option N from `HP_SCALING_NO_CAPS_ANALYSIS.md` (r40).** (1) Half taper (+18% at the lowest-HP species down to +14% at the highest, bosses excluded) as a fixed bonus on `baseMaxHP`; Cycle auto HP stays 5% of the pre-taper base per Cycle. (2) HP stat pick 5% → 3% of the pre-taper base (`cyclePickHpPercent 0.03`). (3) Core HP = tapered base + IV + Cycle auto HP (excludes picks and DUR); every self/ally heal, regen and barrier that scales with max HP reads Core HP. (4) Remove the 50% DUR clamp and retier DUR modifiers 8.1-a..e to 3-4 / 4-6 / 6-9 / 9-12 / 12-16%. (5) Damage that scales with the target's max HP stays on full max HP. All four changes ship together (r40 section 6: no single lever is enough). Principle: no caps on Chainling upgrades/customization. Accepted r40 Q defaults: rescale locked DUR rolls by roll position (where `effectValue` is persisted is still to verify); one free respec for existing HP picks; Core HP includes Cycle auto HP; PvP stat mutators also apply to Core HP; speed builds handled separately; future regen passives at most 3% of Core (do not ship `deep_sustain` at 6%); cross-Cycle gap handled by matchmaking, not HP; leave `RUGGED_TICK_CAP` unwired. Earlier basis: half taper was the r36 (line 302) / r37 default; r36 Q2: full taper plus current walls puts late 1v1 past-7 at 0.0809. | WP0b; fight-length acceptance of WP1–WP7 | **Decided (2026-11-01, Cronus)** |
| **D-02** | Fight-length budget: how much of the taper's gain may shortening items (D-13, D-16..D-24, D-27, D-29) give back? | A) None: shortening items must be offset; B) At most half of the taper's mid 1v1 by-turn-2 reduction; C) Anything, as long as the result stays at or below today's live numbers | **B) Keep at least half** | Cronus wants longer fights (the approved HP direction) and heavier swings. Splitting the gain serves both, and M6 can measure it. **Note (D-01 decided as N):** measure against N's baseline: 1v1 by-turn-2 share C0 / mid / late .382 / .331 / .191 (today .529 / .434 / .243), 2v2 .882 / .853 / .743 (r40). Under B, shortening items may push mid 1v1 back to at most about .383 (half of the .434 → .331 reduction). Still open. | WP3b, WP4, WP5, WP6 acceptance | Open |
| **D-03** | When do proactive drain passives (Fee Collector; Automated Pressure if D-05 = A) fire? | A) TurnStart: after regen and TurnStart triggers, before `CaptureBlockEligibilitySnapshot` and ActionSelection; B) Keep it in `BuildActionQueue` but skip any target whose queued action it would fizzle; C) Remove the passive | **A) TurnStart** | Only A makes the drain visible before selection (M1). B hides information. Note that three turn-start sites must all call the hook (see WP1). | WP1, WP2 | Open |
| **D-04** | Proactive drain target rule | A) Highest current AP, tie-break highest Speed, only if that foe's AP > holder's AP (original AP-01); B) Same but drop the "AP > holder" gate; C) Keep "first opposing actor" | **A** | It hits the banker, not the poker. Keeping the gate preserves the passive's identity. **Inconsistency to resolve:** the AP-01 test says a Turn 1 tie (both foes at 2 AP) drains the faster foe, but on Turn 1 the holder also has 2 AP, so the gate blocks the drain. With A, change that test to expect no drain; choose B to keep the test as written. | WP2 | Open |
| **D-05** | Automated Pressure rework (PS-04 second half) | A) TurnStart proactive 1 AP drain on the highest-AP foe (original PS-04); B) r38 Phase D: `DrainAP:1:100%:RandomEnemy` at end of turn; C) Keep the random stat drop | **A**, still unpooled | It shares the WP1/WP2 hook. An end-of-turn random drain often hits an empty bank. **Conflicts with r38 line 348 (B).** The item is in no learn pool, so it only reaches play through Candy equips. | WP2 | Open |
| **D-06** | Reactive toll (AP-02): rework `defensive_reflex`? Which effect? | A) Rework `defensive_reflex`: the first foe per turn that damages or targets the holder loses 1 AP, and the self-drain is removed; B) Same but apply `Taxed` +1; C) Defer | **A (lose 1 AP)**, counted against the G1 cap | It is the same rule Ember Wall already uses. `Taxed` is a `ChemistryOnly` status (`Statuses.csv:33`), so B needs extra plumbing. `defensive_reflex` (Legendary) is in no pool, so the impact is Candy-only. | WP2 | Open |
| **D-07** | G1 per-target enemy drain cap of 1 AP per turn (AP-03 part 1) | A) Yes, Memory Leak exempt; B) Yes, Memory Leak included; C) No | **A** | It stops 2v2 stacking (Transaction Tax plus Fee Collector or Ember Wall on one target). **Conflicts with r37 #8**: "Do not invent shielded AP, a second cap, or a new named status." The cap is a rule on existing drains, not a new status, but it is arguably "a second cap". Cronus must waive r37 #8 explicitly. | WP1 | Open |
| **D-08** | G2 protected 1 AP floor entering ActionSelection (AP-03 part 2) | A) Floor applies to every source, including Memory Leak's turn-start window; B) Floor applies, Memory Leak exempt; C) No floor | **A** | It is the only way to meet M2 for every source. Memory Leak still bites bankers (4→2). **Same r37 #8 conflict** ("shielded AP"): the floor is a clamp, not a resource, but Cronus must waive #8. | WP1 | Open |
| **D-09** | G3 Rest valve (AP-04) | A) Rest clears `Taxed` only; B) Rest grants +1 protected AP next turn only; C) Both (original); D) Neither | **A) Clear Taxed only** | With the D-08 floor, lockout is already solved. +1 AP for resting is effectively +3 regen, which speeds up heavies (shortens fights), and "protected AP" is what r37 #8 rejects. | WP1 | Open |
| **D-10** | G4 1-AP spark (Part 1.3 table; no issue row) | A) Audit only: list pools with no 1 AP action and rely on Rest plus the floor; B) Re-cost baseline pokes to 1 AP; C) Defer | **A) Audit only** | `baseline_jab` is already 1 AP at power 16 (`Moves.csv:4`). `baseline_shot` is 2 AP at 26 (`Moves.csv:5`), and re-costing it is a cost change in the spirit of r35's power-34 taps, which r37 held. Shortens fights if B. Pools with no 1 AP move at all: validape, cinislug, forkrook, hopoch, kodiax. | WP1 | Open |
| **D-11** | Memory Leak `RechargeTurns 0 → 2` (AP-06 / G5) | A) Yes; B) No | **A** | It breaks the infinite lock, and all analyses agree. It does not change cost, the window, or Speed +2. | WP1 | Open |
| **D-12** | Transaction Tax `StealAP:1 → DrainAP:1` (AP-07) | A) Yes; B) No | **A** | It removes Gas's ramp-plus-denial edge over Bot. r35 and r37 agree. Stays 1 AP, Epic. | WP2 | Open |
| **D-13** | `packet_skim` replaces `refined_striker` on Kitsauto (AP-08) | A) Yes; B) No | **A**, flagged | It restores Bot's active denial, which r37 supports. Starter rule OK: `fox_feint` stays the unique Epic. **Conflicts with the rarity plan** ("Leave their membership" for Validape and Kitsauto). Fight length: it swaps a 2 AP attack for a 1 AP drain, so it is roughly neutral and does not shorten fights; it is still measured. | WP2 | Open |
| **D-14** | `ap_router` rework (AP-05 part 1): 1 AP cost, gives an ally +2 AP, Recharge 1 (authored 2) | A) Yes; B) No | **A** | It turns dead content into a borrow tool. Needs both the transfer (`ResolveAPTransfer` moves `paidCost`) and the projection (`ResolveCommittedFasterGiftAp` adds the giver's cost) to change, so the gift is decoupled from cost. Shortens fights (Turn 1 heavies). | WP3a | Open |
| **D-15** | Put `ap_router` in Validape's pool? | A) No pool change this round (Candy-only); B) Replace `baseline_striker`; C) Replace another slot | **A** | **Conflicts with the rarity plan** ("Leave their membership"), with r38 Q8 ("Any new passive enters a learn pool? Default: no"; r38 applies the same caution to pool edits), and with r35's proposed `node_tap` swap of the same `baseline_striker` slot. Band-legal either way: Uncommon on a starter whose unique Legendary is `hammer_sync`. | WP3a | Open |
| **D-16** | Emergency partner borrow, 1 AP per turn (AP-05 part 2) | A) Ship now; B) Approve the design, build after WP4 sims show D-02 budget left; C) Reject | **B** | It is the biggest systemic fight-shortener (Turn 1 3 AP heavies), and it needs selection-UI and projection changes. | WP3b | Open |
| **D-17** | Adopt the nonlinear VPA target 0.90 / 1.00 / 1.15 / 1.25 (Part 1.4) | A) As a hard power target; B) As a guide for riders and the M3 floor only; C) Reject | **B** | A as a hard target raises many powers (shortens fights). B keeps M3 measurable. Note that the r35 and r37 ladders differ (r37: 2 AP 20.08, 3 AP 14.61, 4 AP 18.36). | WP4 | Open |
| **D-18** | Heavy power numbers | Deep Dig 72→80 (MC-02) / 82 (Part 1.4) / stay 72 (r35 #9). Hammer Sync 80→86 (Part 1.4) / stay 80 (r35 #10). Fork Split 56→62 (MC-02) / 64 (Part 1.4). Gas War / `volatile_shot` 72→84, or AoE 65%, or no change. | **Use MC-02 numbers:** Deep Dig 80, Fork Split 62, Hammer Sync stays 80, `volatile_shot` no change | MC-02 is the actionable row, and its numbers are the lower of the two internal versions. r35 kept Deep Dig at 72 because the taper slides its KO to turn 4, which argues for a modest bump once the taper ships. **Conflicts with r35 #9 and #10.** Shortens fights. | WP4 | Open |
| **D-19** | Cryo Ray slow 25% → 100% (MC-02 #1) | A) 100% only; B) 100% plus both foes or strip 1 buff (Part 1.4); C) Wait | **A** | It is a single-field edit, and the r35 proposal matches it. **Conflicts with r37 line 485** ("Cryo's certain slow can wait"). Mildly shortens fights. | WP4 | Open |
| **D-20** | Hammer Sync rider: +1 AP to the partner on hit (MC-02 #3) | A) Yes, as `GainAP:1:100%:SingleAlly`; B) No | **A**, gated by D-02 | It is the payoff for banking. It shortens fights in 2v2 (partner heavies). | WP4 | Open |
| **D-21** | Deep Dig rider | A) `Self:MeleeDef:+1`; B) Wall-shatter or bypass; C) None | **A** | B changes wall rules, which r36 and r37 keep fixed ("wall percent edits" are excluded). | WP4 | Open |
| **D-22** | Cinder Burst | A) 3 AP → 2 AP; B) Keep 3 AP and add a Detonate tick; C) Leave | **C** | A shortens fights (Turn 1 Burned hit), and Cinislug already has a 2 AP attack (`baseline_shot`). B adds a new mechanic. | WP4 | Open |
| **D-23** | Fork Split `Exposed` rider (Part 1.4 only) | A) Add; B) No | **B** | It is not in MC-02, and `Exposed` is a damage amplifier (shortens fights). | WP4 | Open |
| **D-24** | Bulwark Blow (MC-03) | A) 3 AP, power 65, plus 25% Armor for 1 hit; B) 2 AP at 50 (r35 #1); C) Keep 3 AP / 50 / Epic | **C) Keep** | **r37 #6** says "Leave it at 3 AP, power 50, Epic", and the r37 handoff excludes "Bulwark Blow's AP". A raises power (shortens fights). B gives a Turn 1 hit (shortens fights). | WP4 | Open |
| **D-25** | Heavy Overcharge (MC-01 / Part 1.4.3) | A) Ship all four upgrades; B) Ship the duration-only subset (`Shattered` / `Exposed` / `Slowed` / `Jammed` last 2 turns); C) Defer | **C) Defer** | **Conflicts with r38 line 304**: "Do not buff Burn, Shatter, Charged, or Discount. They are the part of chemistry that makes fights shorter." The Bot upgrade ("drains 1 unspent AP now") creates new mid-turn fizzles, against M1. Strongly shortens fights. | WP5 | Open |
| **D-26** | If D-25 ships: Charged (Node/Mined) upgrade wording | A) +2 AP to both self and ally (Part 1.4); B) +1 AP to both allies, or +2 if solo (MC-01) | **B** | It is the smaller of two internally inconsistent versions. MC-01 is the issue row. | WP5 | Open |
| **D-27** | Passive spread (Part 1.2 #3 / Track C distribution): which passives enter which pools? | Per item: Immutable Ledger on Blockwyrm; Conductive Counter on Forkrook or Kodiax; Shattered Armor or On Crit Bonus on Marrowhead or Minefolk; Uplink trigger expansion | **No pool edits this round.** Uplink trigger expansion deferred. | Immutable Ledger is already Blockwyrm's signature (no-op). Conductive Counter (Legendary) would duplicate Fork Split's top rarity on Forkrook, exceed Ore Strike's Rare signature on Kodiax, and is off-type there. Shattered Armor was removed from Marrowhead by the rarity plan, and Minefolk is "no change". **r38 Q8 default: no.** AP-ramp passives shorten fights (r38: Ledger +1 AP). | WP6 | Open |
| **D-28** | `low_ap_burst` payload Speed +3 → `GainAP:1` (PS-01 balance half) | A) Yes; B) Keep Speed +3, fix the gate only | **A** | The card describes AP help, and the item is Candy-only (in no pool). Mildly shortens fights. | WP6 | Open |
| **D-29** | AI heavy bank (AI-02) | A) Bank rule for AggressiveAI and UtilityStatusAI; B) Bank only for a harder AI tier; C) No bank (r34 Q1) | **C) No bank for the wild CPU this round** | **Conflicts with r34 Q1**: "Should the wild CPU stay on the chip, with no bank? … Suggested default: yes". r34 line 17: "Forcing that click earlier is the burst…". Banked heavies shorten fights. | WP7 | Open |
| **D-30** | Utility AI payload scoring (AI-03) | A) Yes; B) No | **A** | It fixes the boss throwing 64% of 1v1 decisions, with no balance-data change. | WP7 | Open |
| **D-31** | Soft Atk/Def ratio plus post-hit Shattered/Exposed (HP-02) | A) Ship with the taper; B) Defer | **B) Defer** | **r37 line 486**: the burst-ratio proposal and the taper "together they are the stall risk". Part 3 #5 of the original pairs them. **Note (D-01 decided as N):** judge it against N's baseline (late 1v1 over7 .015; all-wallDUR field .059, stall line .08; 1v1 by-turn-2 .382 / .331 / .191, 2v2 .882 / .853 / .743). Still open. | Deferred (section 6) | Open |
| **D-32** | Fragile Shell (HP-03) | A) Ship; B) Hold | **B) Hold** | The original already marks it as a hold-if-needed second lever. Adding it raises stall risk. **Note (D-01 decided as N):** N already reworks HP-stacking value (picks 3%, DUR retier, sustain on Core HP) with no caps; any Fragile Shell design must also be cap-free and is measured against N's baseline (all-wallDUR over7 .059, regen-wall mirror over7 .173; 1v1 by-turn-2 .382 / .331 / .191, 2v2 .882 / .853 / .743). Still open. | Deferred (section 6) | Open |
| **D-33** | Same-turn active drains (Transaction Tax, Packet Skim) from a faster foe can still fizzle the victim's queued move. Allowed? | A) Allowed: it is the speed read, capped by G1; B) Defer active drains to the victim's next bank; C) The victim's move still resolves | **A** | M1 is scoped to passive and turn-start sources. Active denial is the counterplay in the AP race. Note that D-25's Bot upgrade is the same kind of fizzle. | WP1 (M1 scope), WP2 | Open |

**Fight-shortening items:** D-10B, D-14, D-16, D-17A, D-18, D-19, D-20, D-22A, D-23, D-24A/B, D-25, D-27 (AP-ramp passives), D-28, D-29A, PS-05 (`on_crit_bonus` → `GainAP:1`). Each one is tied to **D-01** and **D-02** and measured with M4–M6 under the taper chosen in D-01.

**Stall-risk items:** D-07 and D-08 (lengthen denial fights), D-01A (full taper with walls), D-31, D-32. Each is measured with M4.

---

## 4. Work Packages (implementation order, all PROPOSAL)

General rules for every WP:

- Every WP is docs-approved before code starts.
- CSV edits go through `Docs/Specs/Combat/Data/*.csv` followed by the normal reimport, and tests go in the existing EditMode suites.
- Test names are the original acceptance names from Appendix A unless marked "(new)".
- "Ready" means the item is a bug fix with no open decision.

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
    - `on_crit_bonus` (`Moves.csv:48`, Rare, currently `TriggerCondition None`): set `OnCrit` with `GainAP:1`. The `GainAP` payload shortens fights, so it is listed under D-02 measurement.
    - Text fixes for `meme_momentum`, `streamlined_flow` and `firewall_passive`.
  - **PS-06:** Re-check V2 R01, R02, R04, R07 and R08, then apply the text and flag cleanups that are still open.
  - **AI-01:** `AIHelpers.EstimateDamage` (`AIHelpers.cs:229`; the live signature is `(ChainlingInstance attacker, MoveInstance insc)` with **no target parameter**).
    - Add a target-aware overload that divides by the target's effective defense stat and respects the attack-stat override (`MeleeDef` for Bulwark Blow).
    - Update its callers.
- **Dependencies:** none.
- **Acceptance:**
  - `DrainedCatalogRow_MatchesRegenCutRun…`, `MoveCards_MatchRechargeBehavior`, `PassiveStageRaise_RespectsCipherLock`, `AutomatedPressure_DrainsFoeNotSelf` (a RandomEnemy drain never targets the source), `MasterV2ResidualBugs_AllGreen` and the AI-01 estimate test from Appendix A.
  - Bulwark Blow is estimated with MeleeDef.
  - No sim regressions in `passives_statuses_v4_check` / `ai_decision_quality_v3_check`.
- **Tests:** the EditMode tests named above, plus `passives_statuses_v4_check.py` and `ai_decision_quality_v3_check.py`.
- **Risk:**
  - Low.
  - PS-05's AP gain and the AI-01 estimate change move fight length slightly. Rerun M4–M6.
- **Open decisions:** none (the PS-05 payload is labeled "Bug Fix" in the original and is measured under D-02).

### WP0b: HP baseline, r40 option N (HP-01; D-01 decided)

This is ordered first because every fight-length target is measured on top of it. All four parts ship together in one change; no part ships alone (r40 section 6). Source: `HP_SCALING_NO_CAPS_ANALYSIS.md` sections 3, 8 and 9.

- **Issues:** HP-01 (plus the HP-stacking and %-max-HP-sustain problems in r40 section 2).
- **Exact changes (r40 section 8):**
  1. **HP pick rate:** `ProgressionConfig_Default.asset:27` `cyclePickHpPercent: 0.05 -> 0.03`, and `CombatConstants.cs:61` `CYCLE_PICK_HP_PERCENT = 0.03f`. Already hashed (`BalanceConfigHashUtility.cs:104`). Check the editor preview (`ManualChainlingEntryDrawer.cs:246`, reads config) and tests that assert 5%.
  2. **Taper (r39 option D):** species HP for the 17 playable non-boss species gets a fixed bonus on `baseMaxHP`, `round(baseHP * (1 + p))` with `p` linear from +18% at 102 HP down to +14% at 168 HP; Cofi Lootwak and Ghost excluded. Cycle auto HP keys off the pre-taper base (5% per Cycle). DUR keys off `chainling.baseMaxHP`: decide raw vs tapered (the model uses raw).
  3. **Remove the DUR clamp:** delete it in `PassiveMaxHpUtility.ComputeFlatBonus` (`:18-42`, clamp at `:40`). Remove `maxPassiveMaxHpBonusPercent` from `CombatResolverConfigSO.cs:41/98/133`, `BalanceConfigHashUtility.cs:37`, `CombatConstants.cs:76` (`MAX_PASSIVE_MAX_HP_BONUS_PERCENT`) and `LeverBoardSystemTests.cs:257`.
  4. **Retier DUR:** `Assets/Data/Combat/Modifiers/Modifier_8_1-a..e.asset` effectMin/effectMax and `Modifiers.csv:127-131` to 3-4 / 4-6 / 6-9 / 9-12 / 12-16 % (2x Titan Heart = 28% mid, 32% max). Add the locked-roll remap: `new = newMin + (old - oldMin) / (oldMax - oldMin) * (newMax - newMin)` (a rescale, not a clamp). Verify where `effectValue` / `effectValueLocked` is persisted first.
  5. **Core HP:** add `ChainlingInstance.CoreMaxHP` = base + IV + `GetCycleAutoFlat(MaxHP)` (no picks, no `passiveMaxHpBonus`), with PvP stat mutators (`CombatRulesetSO.ApplyStatMutator`, `ChainlingInstance.cs:347, 1221`) applied to it too. Switch owner-scaled sustain sites from `EffectiveMaxHP` to `CoreMaxHP`: `CombatResolver.cs:3949, 4634, 5274, 6229-6230, 6566-6567`; `StatusProcessor.cs:189-191`; `UtilityEffectExecutor.cs:566, 634, 769`. Ally heals (`hub_heal`, `error_correction`) read the target's Core.
  6. **Leave on full `EffectiveMaxHP`:** %-max-HP damage and costs: Burn/Rugged 6/12% (`StatusProcessor.cs:136-143` -> `:47`), Kindled 6% (`CombatResolver.cs:5708`), cascade 25% (`ChemistryResolver.cs:711`), reactive ping 5% (`CombatResolver.cs:4726`), counter (`UtilityEffectExecutor.cs:618`), leak tax 10% (`CombatResolver.cs:5685`), HP costs (`CombatResolver.cs:2944`).
  7. **Config hash:** add a `sustainAnchor` field (Core / Max) to `CombatResolverConfigSO` and hash it in `BalanceConfigHashUtility` so PvP pairing (equal hashes, `pvp_rules.ts:269-275`) cannot mix rule sets. No Supabase migration for the HP math (only pick counts are stored) and no on-chain impact (r39).
  8. **UI:** heal, barrier and DUR tooltips say "% of Core HP" and show Core next to Max.
  9. **Live-ops:** one free Cycle-pick respec for players with HP picks when this ships.
  10. **Leave alone:** `RUGGED_TICK_CAP = 15` (`CombatConstants.cs:92`) stays unwired; future regen passives (`sustain_regen`, `deep_sustain`, `Moves.csv:50-51`) at most 3% of Core, and `deep_sustain` does not ship at 6%.
- **Dependencies:** **D-01** (Decided 2026-11-01: N).
- **Acceptance (r40 section 4, N column):**
  - `SpeciesHpTaper_MatchesFormula_BossesExcluded`: Cycle 0 Keyper 120, Blockwyrm 192; Cofi 168 unchanged.
  - Late (C5 IV5, 2 HP / 2 atk / 1 def picks) Keyper 157 / Blockwyrm 249; wall (5 HP picks) 166 / 264.
  - Maxed Blockwyrm (wall + 2x Titan Heart max roll) 318 HP, EHP 283; maxed tank regen per tick patience / Drip / PatchKit / barrier 11 / 14 / 19 / 35; Drip 4.4% of own MaxHP (Core HP 239).
  - Tank:fragile HP ratio about 1.60 (1.60 / 1.59 / 1.60 at C0 / late / wallDUR).
  - Stall: all-wallDUR field 1v1 over7 .059 (stall share <= 0.08); late 1v1 over7 .015; regen wall vs late field over7 .062; 3% EOT regen field on late+DUR bodies .059 (pass).
  - 1v1 by-turn-2 C0 / mid / late .382 / .331 / .191; 2v2 .882 / .853 / .743. M4 and M5 pass in every cell except the known 2v2 two-turn cells (2v2 burst is out of scope for HP, r40). Record these as the M6 baseline.
  - Build round robin spread .042 without DUR, .061 with DUR; every build between .476 and .536.
  - (new) PvP and server load paths reject invalid loadouts (more than one Durability modifier per move, more than 2 passive moves).
- **Tests:** `hp_no_caps_sim.py` (r40, `CB_SNAP=<snapshot> python3 hp_no_caps_sim.py`), `hp_survivability_v1_check.py`, `walls_barriers_v3_check.py`, `passives_statuses_v4_check.py`. Update tests that assert the 5% HP pick or the 50% DUR clamp (`LeverBoardSystemTests.cs:257`, any `cyclePickHpPercent` assertions), heal/barrier/regen tests that expect `EffectiveMaxHP` scaling, and DUR modifier range tests for 8.1-a..e. (new) `CoreMaxHP` excludes picks and DUR; sustain sites read Core while %-max-HP damage reads Max; locked DUR roll remap by roll position; `sustainAnchor` changes the balance hash.
- **Risks (r40 section 9):**
  - With the clamp gone, server-side loadout validation (`ModifierValidationService.cs:205-215`, one DUR per move; `MoveLoadoutSlotRules.cs:12`, 2 passives) is the only DUR bound. Any load path that skips validation (old saves, editor-made chainlings) could stack DUR.
  - Heals and barriers on HP-built tanks shrink in absolute terms (maxed Blockwyrm barrier 51 -> 35); mitigate with clear UI. Core vs Max is a new concept to teach.
  - Model limits: expected-damage clock, synthetic EOT regen. Playtest a maxed regen Blockwyrm mirror before shipping (modelled mirror over7 .173).
  - 2v2 burst unchanged (.85 at mid); out of scope for HP.
- **Open decisions:** D-02 (now measured against N's baseline).

### WP1: Anti-stall guardrails and drain timing

- **Issues:** AP-01 (timing half), AP-03, AP-04, AP-06, G4 (Part 1.3), G5 (Memory Leak).
- **Exact changes:**
  1. **Fee Collector timing (D-03 A):**
     - Remove the `ApplyFeeCollectorDrains` call from `BuildActionQueue` (`CombatResolver.cs:1063`; the method is at `:7214`, with the `DrainFeeCollectorHolders` and `FirstLivingOpposingActor` helpers in `:7214–7278`).
     - Call it after `ProcessStartOfTurnTriggersForTeam` and before `CaptureBlockEligibilitySnapshot` at **all three** turn-start sites:
       - `ExecuteTurnWithAI` (`:338–342`)
       - `ExecuteTurn2v2Internal` (`:379–383`)
       - `BeginTurn` (`:1285–1289`)
  2. **G1 cap (D-07):**
     - Track the enemy AP drained this turn per `ChainlingInstance` and reset it at TurnStart.
     - Clamp `CombatApService.Drain` (`CombatApService.cs:101`, which currently floors at 0 with no cap) and Steal for enemy sources: Drain/Steal effects, Fee Collector, Ember Wall's `ResolveWallStrikeApDrain` (`:7458`), and the reactive toll.
     - Memory Leak is exempt when D-07 = A.
  3. **G2 floor (D-08):** After all turn-start drains and the regen cut (`StatusProcessor.ProcessStartOfTurn`, regen at `StatusProcessor.cs:479`, cut through `StatusClock.IsTurnStartRegenCut`), clamp each living active Chainling to at least 1 AP before ActionSelection.
  4. **Rest (D-09):** On a committed `CombatAction.Pass` (UI: `CombatSelectionCoordinatorUGUI.cs:334`), clear `nextMoveApSurcharge` (`ChainlingInstance.cs:180`).
  5. **Memory Leak (D-11):** `Moves.csv:95` `memory_leak` `RechargeTurns 0 → 2`, plus a card text note.
  6. **G4 (D-10 A):** Produce an audit table of pools with no 1 AP action. No data change.
- **Dependencies:** WP0a (the PS-04 target fix). D-03, D-07, D-08, D-09, D-10, D-11.
- **Acceptance:**
  - **M1 = 0.** Fee Collector never causes `LogNoApActionFailed`.
  - **M2 >= 1** in every sim turn.
  - `AntiStall_ProtectedOneApFloor_AndPerTurnDrainCap`: 0 AP + Drained + Fee Collector enters selection at 1 AP, and a second enemy `DrainAP` in the same turn drains 0.
  - `MemoryLeak_HasOneTurnCooldown`: the victim reaches 4 AP on turn 3.
  - `RestAction_ClearsTaxAndGrantsOneProtectedAp`: rename to `RestAction_ClearsTax` if D-09 = A.
  - `FeeCollector_…BeforeSelection` (timing part).
  - The `ap_denial_endgame_check` lock cases are gone.
  - M4 passes.
- **Tests:** the EditMode tests above, (new) a regression asserting that turn-start code runs identically at all three sites, `ap_economy_tempo_v3_sim/check`, `ap_denial_endgame_check`.
- **Risk:**
  - Missing one of the three turn-start sites.
  - The floor and cap lengthen denial fights (watch M4).
  - Memory Leak loses power against low-AP targets under D-08 = A.
- **Open decisions:** D-03, D-07, D-08, D-09, D-10, D-11, D-33. **r37 #8** must be waived for D-07 and D-08.

### WP2: Drain archetypes

- **Issues:** AP-01 (target half), AP-02, AP-07, AP-08, PS-04 (Automated Pressure half).
- **Exact changes:**
  1. **Proactive target (D-04):** Replace `FirstLivingOpposingActor` (`CombatResolver.cs:7254`) in the Fee Collector path with a highest-current-AP selector (tie-break: Speed). Keep or drop the `firstFoe.currentAP <= holder.currentAP` gate per D-04.
  2. **Automated Pressure (D-05):**
     - `Moves.csv:163` `automated_pressure`: rework it to the proactive archetype on the WP1 hook, using the existing `DrainAP` payload.
     - The `fee_collector` branch already present in `DrainApEffect` (AllEnemies, higherApOnly) shows the payload path.
     - The item stays out of pools.
  3. **Reactive toll (D-06):**
     - `Moves.csv:49` `defensive_reflex` (Legendary; 20% mitigation plus `DrainAP:1` Self at end of turn): remove the self-drain.
     - Add a once-per-turn "first opposing attacker that damages or targets the holder" drain, counted against G1.
  4. **Transaction Tax (D-12):** `Moves.csv:71` (the original cites `:157`): `StealAP:1` → `DrainAP:1`, keeping 1 AP, Epic.
  5. **Packet Skim (D-13):** `SpeciesMovePools.csv:7` `kitsauto`: replace `refined_striker` with `packet_skim` (`Moves.csv:213`).
- **Dependencies:** WP1 (hook and cap), WP0a (the PS-04 bug). D-04, D-05, D-06, D-12, D-13, D-33.
- **Acceptance:**
  - `FeeCollector_DrainsHighestApFoeAtTurnStart_BeforeSelection`, with the Turn 1 tie expectation per D-04.
  - `ReactiveApToll_DrainsFirstAttackerOnly`.
  - `TransactionTax_DrainsWithoutSelfGain`.
  - `Kitsauto_LearnsPacketSkim_AndKeepsUniqueTopSignature`.
  - `AutomatedPressure_DrainsFoeNotSelf`.
  - M1 = 0 and M2 >= 1 still hold.
  - M7 passes.
- **Tests:** the above, plus `ap_economy_tempo_v3_check`, `passives_statuses_v4_check`, `rarity_v2_impl_check`, `rarity_fit_check`.
- **Risk:**
  - Fee Collector, Automated Pressure and Defensive Reflex are in **no learn pools**, so the archetypes only reach play through Candy equips.
  - The live drain sources in pools are Drained, Memory Leak, Transaction Tax and Ember Wall.
  - Packet Skim changes a starter pool.
- **Open decisions:** D-04, D-05, D-06, D-12, D-13, D-33. Conflicts: r38 line 348, and the rarity plan ("Leave their membership").

### WP3: AP borrow and router

- **Issues:** AP-05.
- **WP3a, router rework (D-14, D-15):**
  - `Moves.csv:63` `ap_router` (Node, Uncommon, currently 2 AP, "Move up to 2 AP between any two allies."): set cost 1, grant +2, Recharge 1 (authored 2).
  - Decouple the gift from the paid cost in both places:
    - `CombatResolver.ResolveAPTransfer` (about `:7326–7341`, which currently transfers `paidCost`).
    - `CombatActionEligibilityService.ResolveCommittedFasterGiftAp` (`:273`, body to about `:322`; the original calls it `ResolveProjectedSameTurnGiftAp` at `:294`). It adds the giver's effective cost only when the giver is faster and `giver.currentAP >= cost`.
  - Update the callers `CombatActionSelectorBridge.cs:614` / `:1050` and the test `ApCostLadderTests.cs:108–129` (line 124 asserts 2).
  - Pool placement follows D-15.
- **WP3b, partner borrow (D-16):** An active Chainling 1 AP short may borrow 1 unspent AP from its partner (max 1 per turn) if the partner's queued action leaves at least 1 AP. This needs a selection projection in `CombatActionEligibilityService`, execution in `CombatResolver`, and UI in the selector bridge.
- **Dependencies:** WP1 (the floor and cap interact with transfers), WP0b (baseline). D-14, D-15, D-16, D-02.
- **Acceptance:**
  - (new) `ApRouter_CostsOneGivesTwo`.
  - The updated `ApCostLadderTests`.
  - `PartnerBorrow_AllowsTurnOneThreeApHeavy` (WP3b only).
  - M1 = 0: a borrow or gift that the giver can't pay at execution must not fizzle the receiver's already-validated move, or the projection must refuse it.
  - M4–M6 within D-02.
- **Tests:** `ApCostLadderTests`, `ap_economy_tempo_v3_check`, `stack_2v2_sim`, `projected_meta_2v2_sim`.
- **Risk:**
  - Turn 1 heavies in 2v2 (shortens fights).
  - The projection and execution can disagree and cause a fizzle.
- **Open decisions:** D-14, D-15, D-16, D-02. Conflicts: the rarity plan, r38 Q8, r35 `node_tap`.

### WP4: Move cost and rider changes

- **Issues:** MC-02, MC-03, Part 1.4 #1–#2.
- **Exact changes (CSV only):**
  - `Moves.csv:203` `cryo_ray`: slow chance 0.25 → 1.0 (D-19).
  - `Moves.csv:136` `deep_dig`: power 72 → 80 (D-18), plus `Self:MeleeDef:+1` (D-21).
  - `Moves.csv:201` `hammer_sync`: add `GainAP:1:100%:SingleAlly` (D-20). Power per D-18.
  - `Moves.csv:118` `fork_split`: power 56 → 62 (D-18). No `Exposed` (D-23).
  - `Moves.csv:72` `volatile_shot` and `Moves.csv:107` `cinder_burst`: no change by default (D-18, D-22).
  - `Moves.csv:209` `bulwark_blow`: no change by default (D-24).
- **Dependencies:** WP0b (taper baseline), WP0a (the AI-01 estimate, so the AI values heavies correctly). D-17..D-24, D-02.
- **Acceptance:**
  - `HeavyMoves_ClearNonlinearVpaTarget` (3 AP median >= 22.0, 4 AP median >= 23.5).
  - M3 ordering.
  - `CryoRay_SpeedDropIsCertain`.
  - `BulwarkBlow_*` per D-24.
  - M4–M6 within D-02.
  - M7 unchanged (no rarity edits).
- **Tests:** `move_cost_curve_v3_sim/check`, `burst_ceiling_v1_check`, `type_chemistry_v3_check`, `species_balance_v1_check`, `proposal_stack_check`.
- **Risk:**
  - Shortens fights.
  - The internal inconsistencies (Deep Dig 80 vs 82, Fork Split 62 vs 64) are resolved by D-18.
- **Open decisions:** D-17..D-24. Conflicts: r35 #9, #10, #1; r37 #6, the r37 handoff and line 485.

### WP5: Heavy Overcharge

- **Issues:** MC-01, Part 1.4 #3.
- **Exact changes, if D-25 is not C:** In the signature chemistry application path (`SignatureChemistryRules`), when the move's base `apCost >= 3`, apply the upgraded signature per D-25 and D-26.
- **Dependencies:** WP4 measured against D-02. WP1 if the Bot upgrade ships (cap and M1).
- **Acceptance:**
  - `HeavyOvercharge_ThreeApAdvantageUpgradesSignature`.
  - M1 = 0 (the Bot "drain now" upgrade must not be shipped unless D-33 allows it).
  - M4–M6.
- **Tests:** `signature_live_v1_check`, `type_chemistry_v3_check`, `burst_ceiling_v1_check`, `proposal_stack_check`.
- **Risk:** High fight shortening. It directly contradicts r38 line 304.
- **Open decisions:** D-25, D-26, D-02, D-33.

### WP6: Passive spread and passive fixes

- **Issues:** Part 1.2 #3 / passive distribution, PS-01.
- **Exact changes:**
  - **PS-01:** `Moves.csv:56` `low_ap_surge` and `Moves.csv:57` `low_ap_burst`: change the condition `APAtMost:1` → `APAtMost:2`. The payload follows D-28.
  - **Passive spread (D-27):** none by default. If any item is approved, it goes in `SpeciesMovePools.csv` and must pass M7.
  - **Uplink** (`Moves.csv:211`): no trigger expansion by default.
- **Dependencies:** WP0a, WP1. D-27, D-28, D-02.
- **Acceptance:**
  - `LowApSurge_FiresWhenRegenLeavesTwoAp`.
  - `LowApBurst_GainsOneApNotThreeSpeed` (if D-28 = A).
  - M7 passes.
  - M4–M6.
- **Tests:** `passives_statuses_v4_sim/check`, `rarity_v2_impl_check`, `rarity_fit_check`, `rarity_v2_decisions_check`.
- **Risk:** Any pool edit risks the rarity rule. See the D-27 rationale.
- **Open decisions:** D-27, D-28. Conflicts: the rarity plan, r38 Q8.

### WP7: AI updates

- **Issues:** AI-02, AI-03 (AI-01 is in WP0a).
- **Exact changes:**
  - **AI-03:** In `UtilityStatusAI.cs`, replace the flat +30 Utility bonus with payload scoring for GainAP, DrainAP, Steal and Transfer. Score Taxed or `risk_marker` as 0 on targets that are already Taxed.
  - **AI-02:** `AggressiveAI.cs` / `UtilityStatusAI.cs` bank rule only if D-29 ≠ C.
  - If WP3 ships, the AI must also see router and borrow. That is part of AI-03 transfer scoring.
- **Dependencies:** WP0a (AI-01), WP1–WP3 (the AP rules the AI scores against). D-29, D-30.
- **Acceptance:**
  - `UtilityAi_DoesNotRecastTaxOnAlreadyTaxedFoes`.
  - `AiHeavyBank_BanksOnTurnOneWhenHeavySwingsTurnTwo` (only if D-29 ≠ C).
  - `ai_decision_quality_v3_check` shows a lower boss throw rate than 64% of 1v1 decisions.
  - M4–M6.
- **Tests:** `ai_decision_quality_v3_sim/check`.
- **Risk:** A banking AI raises burst (r34 line 17).
- **Open decisions:** D-29, D-30. Conflict: r34 Q1.

---

## 5. Sim and verification plan

Rerun the following scripts in `Docs/Combat/Design/` after each WP and compare against the WP0b baseline. M1 and M2 need a small counter added to the harness or test; see WP1.

| After | Scripts to rerun |
|---|---|
| WP0a | `passives_statuses_v4_sim.py` / `passives_statuses_v4_check.py`, `ai_decision_quality_v3_sim.py` / `ai_decision_quality_v3_check.py` |
| WP0b | `hp_no_caps_sim.py`, `hp_survivability_v1_sim.py` / `hp_survivability_v1_check.py`, `walls_barriers_v3_sim.py` / `walls_barriers_v3_check.py`, `walls_pvp_v2_check.py`, `armor_v1_check.py`, `passives_statuses_v4_check.py` |
| WP1, WP2 | `ap_economy_tempo_v3_sim.py` / `ap_economy_tempo_v3_check.py`, `ap_denial_endgame_check.py`, `passives_statuses_v4_check.py`, `issues_brief_check_v3.py` |
| WP3 | `ap_economy_tempo_v3_check.py`, `stack_2v2_sim.py`, `projected_meta_2v2_sim.py` |
| WP4, WP5 | `move_cost_curve_v3_sim.py` / `move_cost_curve_v3_check.py`, `burst_ceiling_v1_sim.py` / `burst_ceiling_v1_check.py`, `signature_live_v1_sim.py` / `signature_live_v1_check.py`, `type_chemistry_v3_sim.py` / `type_chemistry_v3_check.py`, `species_balance_v1_sim.py` / `species_balance_v1_check.py`, `proposal_stack_check.py` |
| WP6, any pool edit | `rarity_v2_impl_check.py`, `rarity_v2_decisions_check.py`, `rarity_v2_projected_meta_check.py`, `rarity_fit_check.py`, `rarity_power_v2_check.py` |
| WP7 | `ai_decision_quality_v3_sim.py` / `ai_decision_quality_v3_check.py` |
| Release gate | All of the above, plus `stack_2v2_sim.py` and `projected_meta_2v2_sim.py` for M4–M6 in 1v1 and 2v2, early/mid/late bands |

---

## 6. Out of scope / deferred (PROPOSAL)

- **Excluded by the r37 handoff:** income changes, cap changes, Bulwark Blow's AP (unless D-24 overrides it), new move ids (for example r35's `node_tap` and the power-34 taps), Thread Lock on a pool, wall percent edits, Prime and Surge.
- **HP-02** soft ratio (D-31) and **HP-03** Fragile Shell (D-32): deferred.
- **Not this round by default:** Heavy Overcharge (D-25 = C), partner borrow (D-16 = B, later), passive pool spread (D-27), the AI bank (D-29), and the G4 re-costs (D-10).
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

## 8. Conflict register

| Proposal item | Conflicts with | What the source says | Decision |
|---|---|---|---|
| G1 cap, G2 floor, G3 protected AP | r37 #8 | "Do not invent shielded AP, a second cap, or a new named status." | D-07, D-08, D-09 |
| MC-03 Option B (Bulwark 2 AP); r35 #1 | r37 #6 and handoff | "Leave it at 3 AP, power 50, Epic." | D-24 |
| Deep Dig 80/82; Hammer Sync 86 | r35 #9, #10 | "Leave `deep_dig` at 72 / 4 AP." / "Leave `hammer_sync` at 80 / 3 AP." | D-18 |
| Cryo certain slow, Bulwark cut, power-34 taps | r37 line 485 | These wait | D-19, D-24, section 6 |
| HP-01 + HP-02 together (Part 3 #5) | r37 line 486 | Burst ratio plus taper: "together they are the stall risk" | D-31 |
| Full taper (HP-01, Part 3 #5) | r36 line 302, r36 Q2 | Ship the half taper 18→14 with current walls; full taper plus walls defaults to no | D-01 (Decided 2026-11-01: N) |
| Heavy Overcharge | r38 line 304 | "Do not buff Burn, Shatter, Charged, or Discount. They are the part of chemistry that makes fights shorter." | D-25 |
| Automated Pressure TurnStart rule | r38 line 348 | EoT `DrainAP:1:100%:RandomEnemy` | D-05 |
| Passive spread into pools | r38 Q8, rarity plan | New passives into pools default no; Shattered Armor removed from Marrowhead; Minefolk no change | D-27 |
| `ap_router` into Validape; `packet_skim` onto Kitsauto | Rarity plan, r35 `node_tap` | Validape and Kitsauto: "Leave their membership." | D-13, D-15 |
| AI heavy bank | r34 Q1, line 17 | Wild CPU stays on the chip, no bank | D-29 |
| Internal: Deep Dig 82 vs 80; Fork Split 64 vs 62; Charged "+2 both" vs "+1 both / +2 solo"; AP-01 Turn 1 tie test vs the gate | This file | — | D-18, D-26, D-04 |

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
