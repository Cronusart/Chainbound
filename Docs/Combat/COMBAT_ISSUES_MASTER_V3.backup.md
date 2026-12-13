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
