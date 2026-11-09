# HP Taper × Cycle Growth: Scaling Analysis (r39)

**Status: PROPOSAL.** This is analysis only. No code or data was changed. Every number comes from `hp_cycle_scaling_sim.py`, which sits next to this file. It reuses the r38 clock `passives_statuses_v4_sim.py` and the 2026-11-01 10:26 combat snapshot.

**Validation:** the override reproduces the r38 baseline. LIVE, C2, 1v1 gives by-turn-2 = **0.4338**, the same as the r38 baseline cited in `COMBAT_ISSUES_MASTER_V3.md` M6.

## 1. Direct answer

**Did r28–r38 include the Cycle 5% growth? Yes.**

- **r28** (`hp_survivability_v1_sim.py:81-88`) modeled C0, C2 and C5, plus pick bodies.
- **r30–r38** ran two bands:
  - **"mid"**: Cycle 2, IV 0, no picks. HP is the tapered base × 1.10, and combat stats get +2.
  - **"late"**: Cycle 5, IV 5, 2 HP picks, 2 attack picks, 1 defense pick.
- Those sims applied the taper to the species base first and then took the 5% per Cycle from the tapered base, so the two **multiply**. This is option A below. Examples: r38 `passives_statuses_v4_sim.py:235-264`, r37 `ap_economy_tempo_v3_sim.py:220-245`, r36 `walls_barriers_v3_sim.py:96-112`.
- The headline fight-length numbers came from the **mid band (Cycle 2)**: mid 1v1 first KO around turn 3, with 41–48% of fights over by turn 2.

## 2. How Cycle works today (live code and data)

| Item | Live rule | Ref |
|---|---|---|
| What a Cycle is | Rebirth: `rebirthCount` runs 0..5. 5 is "Max Cycle". It needs 5 stars. | `CombatConstants.cs:50`; `ChainlingProgressionUtility.cs:16-19`; migration `20260719120000_cycle_flat_progression_contract.sql:48,51-52` |
| MaxHP auto | `cycleAutoHpFlat*n + round(speciesBase × cycleAutoHpPercent × n)`. Live values are flat 0 and **5%**. This is linear, not compounding, and keyed off the *species base*. | `ChainlingProgressionUtility.cs:32-52` (HP branch :44-48); `ProgressionConfig_Default.asset:19-27`; `CombatConstants.cs:59` |
| MaxHP pick | 1 allocation point per Cycle (`REBIRTH_IV_BONUS_PER_REBIRTH` 1). An HP point adds `round(base × 5%)`. | `ChainlingProgressionUtility.cs:58-79`; `CombatConstants.cs:52,61` |
| Other stats | +1 flat per Cycle (auto) and +1 per pick. Percent is 0. | `CombatConstants.cs:56-57`; asset :19-22 |
| Final MaxHP | base + IV(−5..+5) + Cycle auto + Cycle pick + passive DUR flat, then the ruleset stat mutator. Stages never touch HP. | `ChainlingProgressionUtility.cs:84-95`; `ChainlingInstance.cs:321,330-366` |
| Passive DUR | Up to +50% of `chainling.baseMaxHP`. If the taper is written into `baseMaxHP`, DUR keys off the tapered base too. | `PassiveMaxHpUtility.cs:40-41,50`; `CombatConstants.cs:76` |
| Max stack today | +25% (auto) + 25% (5 HP picks) + 50% (DUR) = **+100% of base**, plus IV. | as above |
| Stars | Stars have no effect on stats (`GetStatScaleMultiplier` returns 1). | `ChainlingProgressionUtility.cs:24-27` |
| Move slots | min(9, 4 + Cycle) | `ChainlingLoadout.cs:13,105` |
| Wild opponents | Always Cycle 0. The fallback also defaults to 0. | `ZoneEncounterProvider.cs:18,75,94-100` |
| Bosses / trainers | Rebirth is set per entry by hand. Cofi Lootwak is the story boss and is excluded from the taper. | `CofiLootwak.asset:17,90`; `ManualChainlingEntryDrawer.cs:245-251` |
| PvP | Parties load `rebirth_count` and `rebirth_iv_bonuses` unchanged. **There is no Cycle-based matchmaking and no stat normalization.** All three ruleset assets have `statMutators: []`. | `pvp_party.ts:12,16,84,148,155`; `Ruleset_PvP_Casual.asset:19`, `Ruleset_PvP_Ranked.asset:19`; `CombatRulesetSO.cs:8-15,51-69` |
| Persistence | Supabase stores only `rebirth_count` and the per-stat pick **counts**. "MaxHP application is client/combat-side only." No derived HP is stored. | migration :27,56-77; `profile_rebirth_chainling/index.ts:25-26,126` |
| On-chain | The Anchor program has no rebirth, Cycle or HP fields. The only "cycle" hits are lifecycle messages at `lib.rs:3565,3571`. | `backend/chainbound_game/programs/chainbound_game/src/lib.rs` |

**Stale comment:** the migration header (:4-5, :112) says "+5 MaxHP per Cycle" (a flat amount). The live rule is 5% of base.

## 3. Options (half taper, Keyper 102 = fragile, Blockwyrm 168 = tank)

**Profiles:**
- **C0 / C2 / C5**: auto Cycles only.
- **late**: C5, IV 5, 2 HP picks, 2 attack picks, 1 defense pick.
- **wall**: C5, IV 5, all 5 picks into HP.

**Columns:**
- **HTK**: median hits-to-KO from every attacker's best expected hit.
- **EHP ratio**: tank HP × avg Def ÷ fragile HP × avg Def.
- **by2** and **over7**: from the r38 clock with signature chemistry and current passives.

| Opt | Rule | Keyper / Blockwyrm HP C0 → C5 → wall | Ratio C0 / C5 / wall | HTK frag–tank C0 → C5 | EHP ratio C0 → late | 1v1 by2 C0 / C2 / late | late 1v1 over7 |
|---|---|---|---|---|---|---|---|
| LIVE | no taper, 5% | 102/168 → 128/210 → 159/257 | 1.65 / 1.64 / 1.62 | 2–6 → 2–7 | 2.96 → 2.66 | .529 / .434 / .243 | .007 |
| **A** | taper + 5% of **tapered** base (what r30–38 ran) | 120/192 → 150/240 → 185/293 | 1.60 / 1.60 / 1.58 | 2–6 → 3–8 | 2.87 → 2.60 | .382 / .316 / **.132** | .022 |
| B1 | taper earned only through Cycles | 102/168 → 146/234 → 177/281 | 1.65 / 1.60 / 1.59 | 2–6 → 2.5–8 | 2.96 → 2.61 | **.529** / .382 / .169 | .015 |
| B2 | taper + tapered Cycle % (6→4%) | 120/192 → 156/230 → 197/273 | 1.60 / **1.47 / 1.39** | 2–6 → 3–7.5 | 2.87 → **2.35** | n/r | n/r |
| C | taper + flat +7 HP per Cycle/pick | 120/192 → 155/227 → 195/267 | 1.60 / **1.47 / 1.37** | 2–6 → 3–7.5 | 2.87 → **2.32** | .382 / .316 / .118 | .015 |
| **D** | taper as a fixed bonus; 5% of **pre-taper** base | 120/192 → 146/234 → 177/281 | 1.60 / 1.60 / 1.59 | 2–6 → 2.5–8 | 2.87 → 2.61 | .382 / .331 / .169 | .015 |
| E1 | taper + diminishing 6/5/4/3/2% | 120/192 → 144/230 → 179/283 | 1.60 / 1.60 / 1.58 | 2–6 → 2.5–7.5 | 2.87 → 2.59 | .382 / .309 / .169 | .015 |
| E2 | A, then 50% above a 220 HP knee | 120/192 → 150/230 → 185/256 | 1.60 / 1.53 / **1.38** | 2–6 → 3–7.5 | 2.87 → **2.38** | .382 / .316 / .132 | .015 |
| **F** | D + cap on (HP picks + DUR) at +50% of pre-taper base | same as D without DUR; with DUR 50%: 202/323 | 1.60 / 1.60 / 1.60 | same as D | same as D | same as D | .015 |

n/r = not run on the clock (the static metrics already rule it out).

**Full taper** for reference: A late 1v1 by2 = .059, D late 1v1 by2 = .103, and late over7 = .022 for both. Under full taper, C5 bodies are Keyper 139 → 174 (A) vs 165 (D) and Blockwyrm 215 → 269 (A) vs 257 (D).

**2v2:** this clock still ends most 2v2 games by turn 2 under every option: C2 by2 is .85, late by2 is .71–.74. Cycle HP rules cannot fix 2v2 on their own.

**Cross-Cycle PvP** (C5 vs a C0 opponent, 1v1, win share of the C5 side):
- LIVE: .647; A: .647; D and F: .643.
- wall vs C0: A .761, D .750.

The choice of option hardly changes the Cycle advantage. That advantage mostly comes from the +1 combat stats.

## 4. What the numbers say

1. **Today's 5% rule already keeps the tank-to-fragile ratio constant**, at about 1.60 at every Cycle under A, D, E1 and F. The tank does **not** gain relatively more per Cycle.
   - The absolute gap does grow: 72 → 90 HP from C0 to C5, and 108 for a wall.
   - In hits-to-KO the gap grows from 2 vs 6 to 3 vs 8.
   - The EHP ratio actually *shrinks* slightly (2.87 → 2.60), because the +1 flat Def per Cycle helps low-Def bodies more.
2. **Tapering the Cycle % or going flat (B2, C, E2) bulks up the fragile bodies.**
   - The HP ratio falls from 1.60 to 1.37–1.47, and the EHP ratio from 2.87 to about 2.3.
   - That is exactly the "fragile no longer feels fragile" outcome the brief wants to avoid.
3. **B1 (folding the taper into Cycles) removes the taper where it is needed most.** Wild fights are always C0 (`ZoneEncounterProvider.cs:75`), and C0 1v1 by2 stays at today's .529.
4. **The real compounding is taper × Cycle (A).**
   - The 5% is taken from the already-tapered base, so the late body is about 2.5% of base bigger than intended: Blockwyrm 240 vs 234, Keyper 150 vs 146.
   - Late 1v1 by2 falls to .132 (.059 under full taper), against .169 under D.
   - The taper was derived from C0 bodies (r28 `hp_survivability_v1_sim.py:727`), so it should not also act as a growth base.
5. **The exploit surface is the stack, not the per-Cycle rule.**
   - Under A, a wall Blockwyrm with DUR 50% reaches **389 HP**, which is **3.24×** a fresh half-taper Keyper (120).
   - Owner-scaled %-max-HP effects then grow with it:
     - patience regen 5% = 19 per tick
     - drip 6% = 23
     - 6.7-c barrier 15% = 58
   - The leak tax (10%) also scales, but it is self-damage.
   - %-max-HP damage against the target (DoTs, cascade 25%, reactive ping 5%, counter damage) is anti-tank and partly offsets this.

## 5. Recommendation (PROPOSAL): option F = D + stack cap

**1. Taper as a fixed C0 bonus, not a growth base.**
- Keep species `baseMaxHP` raw.
- Apply the D-01 taper as a separate flat bonus computed from the raw base: half taper = `round(base × (0.18 − 0.04 × (base − 102)/66))`. It is fixed across Cycles.
- Cycle auto and pick HP stay at **5% of the pre-taper base**, which is unchanged from live.
- Per Cycle: Keyper +5.2 HP, Blockwyrm +8.4 HP, so rebirths feel exactly as they do today.
- Resulting HP, half taper:

| | C0 | C2 | C5 | late | wall |
|---|---|---|---|---|---|
| Keyper | 120 | 130 | 146 | 161 | 177 |
| Blockwyrm | 192 | 209 | 234 | 256 | 281 |

- The ratio stays at 1.59–1.61 at every step.

**2. Stack cap.** HP picks plus passive DUR together may add at most **+50% of the pre-taper base** (today the maximum is +75%). Each source alone is untouched: picks max +25%, DUR max +50%.
- Wall + DUR body: Blockwyrm 365 → **323** (2.69× a fresh Keyper instead of 3.04–3.24×), Keyper 228 → 202.
- Tighter caps: 40% gives 306 (2.55×) and 30% gives 289 (2.41×).

**3. Leave PvP mutators empty for now.** `absoluteCap` is a single number for all species, so it would clip only tanks. Keep it as an emergency lever for ranked, for example MaxHP `absoluteCap` 320, which only touches a fully stacked Blockwyrm, Gilarime or Validape.

**4. Fix the stale "+5 MaxHP" migration comment** in a later docs pass.

**Why not just A?** A also works: the ratio is fine and it needs no code change. But it adds roughly 2.5% of base to every high-Cycle body. It also lowers late 1v1 by2 to .132 (.059 under full taper), pushing toward the D-01 stall worry. And through DUR, which keys off `baseMaxHP`, the taper would compound a third time. If the team prefers no code change, A plus the stack cap is the fallback.

## 6. Implementation and migration notes (PROPOSAL, not done)

- **Code:** keep the taper out of the species assets.
  - Add a taper flat in `ChainlingProgressionUtility.ComputeProgressedStat` for MaxHP, using config fields such as `speciesHpTaperTop` (0.18) and `speciesHpTaperSpan` (0.04), with bosses excluded.
  - Add the stack cap where `passiveMaxHpBonus` is combined (`ChainlingInstance.cs:330-366`) or in `PassiveMaxHpUtility.ComputeFlatBonus`, as `min(dur, cap×base − pickHp)`.
  - The WP0b acceptance test then checks *effective C0 MaxHP*: Keyper 120, Blockwyrm 192, Cofi 168. It no longer checks the `baseMaxHP` field.
- **Data:** no Supabase migration is needed. Only Cycle and pick **counts** are stored, and HP is derived client-side. Existing Chainlings' displayed and effective HP change on the next load.
  - `current_hp` is NULL after a rebirth. Other saved `current_hp` values may need clamping to the new maximum, which happens naturally if the code clamps on load.
- **Hashes and PvP:** the new progression fields must go into `BalanceConfigHashUtility` (as `:97-104` does for the current fields). PvP pairing requires equal `configHash`, `resolverHash`, `rulesetHash` and `buildStamp` (`pvp_rules.ts:269-275`), so old and new builds cannot be paired.
- **On-chain:** no impact found. The Anchor program has no Cycle or HP state. NFT anchoring (`ChainlingPlayerTerms.cs:54-61`) stores the mint and archive time, not stats (not exhaustively confirmed).

## 7. Exploit risks to watch

- **HP picks + DUR + high base** is the max-HP build. It is capped in F.
- **Owner-scaled heals:**
  - `ApplyPatienceHeal` 5% (`CombatResolver.cs:5274`)
  - Drip 6% (`StatusProcessor.cs:190`)
  - PatchKit 8% (`CombatResolver.cs:6230`)
  - `HealPercent` and stage-threshold heals (`UtilityEffectExecutor.cs:566,634`)
  - `move.healPercentMaxHP` (`CombatResolver.cs:3949,4634`)
  - 6.7-c barrier 15% of max HP (`CombatResolver.cs:6567`)
  
  These are ratio-neutral against % damage but grow in absolute terms against flat-power hits. Stalling a wall with patience regen is the case to playtest.
- **Neutral or anti-tank:** HP costs (`CombatResolver.cs:2944`) and DoTs (`StatusProcessor.cs:47,157`), cascade failure 25% (`ChemistryResolver.cs:711`), reactive ping 5% of the other side's max HP (`CombatResolver.cs:4726`), counter damage from the event source's max HP (`UtilityEffectExecutor.cs:618`), leak tax 10% self (`CombatResolver.cs:5685`).
- **Cross-Cycle PvP** without Cycle matchmaking: C5 beats C0 about 64% of the time, and a wall beats C0 about 75%, under every option. That is a matchmaking question, not an HP-rule question.

## 8. Open questions (default in bold)

| # | Question | Default |
|---|---|---|
| Q1 | Taper as a separate fixed bonus (D/F, code change) or written into `baseMaxHP` (A, data only)? | **D/F (separate bonus)** |
| Q2 | Stack cap on HP picks + DUR, and its level? | **Yes, +50% of pre-taper base** (40% if playtests show wall stalls) |
| Q3 | Keep the per-Cycle HP percent at 5%? | **Yes.** It is ratio-neutral, and flat or tapered variants compress identity. |
| Q4 | Full or half taper (D-01)? | **Half** (unchanged from D-01). With F, the half taper's late 1v1 by2 is .169. |
| Q5 | Cycle brackets in PvP matchmaking? | **Not in this change.** Track it separately. |
| Q6 | PvP ruleset MaxHP `absoluteCap`? | **None for now.** Keep 320 as the ranked emergency lever. |
| Q7 | Should DUR key off the pre-taper base? | **Yes** (automatic under D/F, since `baseMaxHP` stays raw) |

## Files

- `HP_CYCLE_SCALING_ANALYSIS.md`: this file.
- `hp_cycle_scaling_sim.py`: the model. It imports `passives_statuses_v4_sim.py` from the same folder. Run it as `CB_SNAP=<snapshot root> python3 hp_cycle_scaling_sim.py`.
