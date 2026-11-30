# HP Scaling Without Caps (r40) - PROPOSAL

Status: PROPOSAL (docs only, no code or data changed). Date: 2026-11-01 (America/Chicago).
Follows `HP_CYCLE_SCALING_ANALYSIS.md` (r39). Script: `hp_no_caps_sim.py` (this folder); it imports
`passives_statuses_v4_sim.py` (r38 clock) and `hp_cycle_scaling_sim.py` (r39 taper helpers) from the
same folder. Run: `CB_SNAP=<combat snapshot root> python3 hp_no_caps_sim.py` (about 12 s). Every
number below comes from its output (`hp_no_caps_sim.out`, snapshot at git HEAD 57312dce).

## 1. Owner constraint

> "I want to stray away from caps -- both for simplicity and also for value-creation on unique
> builds. Give me a proposal that does not rely on caps and still hits on the same issue."

Rejected: hard caps, clamps, PvP max-HP limits, and soft caps or diminishing-return knees ("HP above X
counts half"). r39 option F (D + stack cap on HP picks + DUR) is out. Option D (taper as a fixed bonus,
5% of the pre-taper base per Cycle) stays.

Same issue as r39: keep tank:fragile HP near 1.6, stop HP-stacked walls with %-max-HP regen from
stalling, keep the longer fights the taper bought, and let unusual builds be worth playing.

Finding: live already has a cap on this axis. Passive DUR is clamped to 50% of `baseMaxHP`
(`PassiveMaxHpUtility.cs:40-41`, `CombatConstants.cs:76` `MAX_PASSIVE_MAX_HP_BONUS_PERCENT = 0.50f`,
config `CombatResolverConfigSO.cs:41`, hashed `BalanceConfigHashUtility.cs:37`). A cap-free package
should remove it, so stacking must be limited by the values instead.

## 2. Why HP stacking runs away (what the package has to break)

1. The HP pick out-earns a stat pick. An HP pick adds 5% of base (Keyper +5, Blockwyrm +8;
   `ChainlingProgressionUtility.cs:71-75`). Every other pick adds +1 flat (`:77-78`,
   `ProgressionConfig_Default.asset:22-23,27`). In the no-DUR build round robin, the all-HP build is the
   top build under LIVE, D and F (section 5).
2. Bulk buys sustain. Every owner-scaled heal and barrier is a percent of `EffectiveMaxHP`, so each
   HP point also raises regen. That includes patience 5% (`CombatResolver.cs:5274`), Drip 6%
   (`StatusProcessor.cs:189-191`), PatchKit 8% (`CombatResolver.cs:6229-6230`), `healPercentMaxHP`
   (`CombatResolver.cs:3949, 4634`; `UtilityEffectExecutor.cs:566, 634, 769`), barrier 15%
   (`CombatResolver.cs:6566-6567`), and Moves.csv `sustain_regen` 3% / `deep_sustain` 6% /
   `emergency_recovery` 15%.
3. DUR is a large free multiplier. Titan Heart is 25-33% per modifier (Modifiers.csv:127-131), with two
   passive moves (`MoveLoadoutSlotRules.cs:12`) and one Durability modifier per move
   (`ModifierValidationService.cs:205-215`). Unclamped, that is 58% at the mid roll and 66% at the max
   roll, which is why live clamps it.

## 3. PROPOSAL "N": four rate changes, no caps

| # | Lever | Change | Where |
|---|---|---|---|
| N1 | Taper (kept from D) | Half taper is a fixed bonus on `baseMaxHP` (Keyper 102->120, Blockwyrm 168->192). Cycle auto HP stays 5% of the pre-taper base | r39 option D |
| N2 | HP pick rate | Cycle HP pick = **3%** of pre-taper base (was 5%). Keyper +3, Blockwyrm +5 per point. Stat picks stay +1 | `ProgressionConfig_Default.asset:27` `cyclePickHpPercent: 0.03`; `CombatConstants.cs:61` default |
| N3 | Sustain anchor ("Core HP") | Every owner-scaled heal, regen and barrier keys off **Core HP** = tapered base + IV + Cycle auto HP, not `EffectiveMaxHP`. HP picks and DUR add bulk only, not sustain | heal/barrier sites in section 2.2 + new `ChainlingInstance.CoreMaxHP` |
| N4 | DUR | **Delete the 50% clamp.** Retier 8.1-a..e to 3-4 / 4-6 / 6-9 / 9-12 / 12-16 % of `baseMaxHP` (2x Titan Heart = 28% mid, 32% max) | `PassiveMaxHpUtility.cs:40-41`; Modifier_8_1-a..e.asset effectMin/Max; Modifiers.csv:127-131 |
| (kept) | Counterplay | %-max-HP damage stays on full `EffectiveMaxHP`: Burn/Rugged 6/12% (`StatusProcessor.cs:136-143` -> `:47`), Kindled 6% (`CombatResolver.cs:5708`), cascade 25% (`ChemistryResolver.cs:711`), reactive ping 5% (`CombatResolver.cs:4726`), counter (`UtilityEffectExecutor.cs:618`), leak tax 10% (`CombatResolver.cs:5685`), HP costs (`CombatResolver.cs:2944`) | no change |

Why this is cap-free: no threshold, clamp or knee exists anywhere. Every HP pick and every DUR roll
adds HP linearly, forever. The changes are rates (3% instead of 5%, smaller DUR tiers) and which pool a
heal reads from. Stacking stays legal and still pays off in bulk. It stops paying in sustain, because
regen keys off Core, and %-max-HP damage taken grows with the bigger body.

The one bound left is the existing loadout rule: 2 passive moves (`MoveLoadoutSlotRules.cs:12`) and one
Durability modifier per move (`ModifierValidationService.cs:205-215`). These are slot rules that
apply to every modifier family, not HP limits.

## 4. Comparison (half taper; fragile = Keyper, tank = Blockwyrm)

Bodies: C5 = Cycle 5, no picks; late = C5 IV5 with 2 HP / 2 atk / 1 def picks; wall = C5 IV5 with 5 HP
picks; wallDUR = wall + 2x Titan Heart at the max roll. EHP = MaxHP x avg(mdef, rdef) / 100.

| Metric | LIVE | D | F (rejected) | **N (PROPOSAL)** |
|---|---|---|---|---|
| Keyper / Blockwyrm C0 | 102 / 168 | 120 / 192 | 120 / 192 | **120 / 192** |
| Keyper / Blockwyrm late | 143 / 232 | 161 / 256 | 161 / 256 | **157 / 249** |
| Keyper / Blockwyrm wall | 159 / 257 | 177 / 281 | 177 / 281 | **166 / 264** |
| Maxed Blockwyrm HP (wallDUR) | 341 | 365 | 323 | **318** |
| Maxed Blockwyrm EHP | 303 | 325 | 287 | **283** |
| Maxed Blockwyrm vs fresh Keyper | 3.34x | 3.04x | 2.69x | **2.65x** |
| Tank:fragile HP ratio (C0 / late / wallDUR) | 1.65 / 1.62 / 1.62 | 1.60 / 1.59 / 1.60 | 1.60 / 1.59 / 1.60 | **1.60 / 1.59 / 1.60** |
| EHP ratio (C0 / late) | 2.96 / 2.66 | 2.87 / 2.61 | 2.87 / 2.61 | **2.87 / 2.60** |
| Maxed tank regen per tick: patience 5 / Drip 6 / PatchKit 8 / barrier 15 | 17 / 20 / 27 / 51 | 18 / 22 / 29 / 54 | 16 / 19 / 26 / 48 | **11 / 14 / 19 / 35** |
| Drip as % of own MaxHP | 5.9% | 6.0% | 5.9% | **4.4%** |
| 1v1 turn-2 share C0 / C2 (mid) / late | .529 / .434 / .243 | .382 / .331 / .169 | .382 / .331 / .169 | **.382 / .331 / .191** |
| 2v2 turn-2 share C0 / C2 / late | .956 / .919 / .772 | .882 / .853 / .735 | .882 / .853 / .735 | **.882 / .853 / .743** |
| Late 1v1 past-turn-7 (over7) | .007 | .015 | .015 | **.015** |
| All-wallDUR field 1v1 over7 (stall line .08) | .066 | .118 STALL | .059 | **.059** |
| Regen wall (wallDUR + 6% EOT) vs late field: win / over7 | .699 / .059 | .699 / .090 | .647 / .069 | **.630 / .062** |
| Regen-wall mirror over7 | .232 | .301 | .211 | **.173** |
| Field all on 3% EOT regen, late+DUR / wall bodies over7 | .103 / .154 | .162 / .176 | .125 / .125 | **.059 (pass) / .096** |
| Build round robin spread, no DUR (best build) | .106 (HP) | .072 (HP) | .072 (HP) | **.042 (HP .532)** |
| Build round robin spread, both sides DUR (best) | .083 (HP) | .065 (HP) | .039 (atk) | **.061 (HP .536)** |
| wallDUR vs fresh C0 win share | .848 | .820 | .792 | **.792** |

Turn-2 share = share of fights with the first KO by turn 2 (r38 clock, signature chemistry, current
passives, 272 ordered species pairs). Stall = median > 7 or over7 >= .08 (`summarize` in the r38 sim).

### Read-out

- **Ratio:** N holds 1.59-1.60 at every stage. The taper sets it, and N2 and N4 scale with species base
  HP, so they do not compress or stretch it.
- **Stacking:** maxed Blockwyrm is 318 HP, below F's capped 323 and below LIVE's clamped 341, with no
  cap anywhere. D without a cap change (DUR still clamped) reaches 365. Removing the clamp alone
  (`D+noclamp`) reaches 392 and stalls (.162).
- **Regen:** a maxed tank heals 11 / 14 / 35 (patience / Drip / barrier) instead of 16 / 19 / 48 under F,
  because Core HP (239) ignores picks and DUR. Its Drip falls to 4.4% of its own pool, so stacking HP
  now dilutes sustain instead of multiplying it.
- **Stalls:** N clears the all-wall field (.059, same as F) and is the best option on every regen stress
  test. It is the only option where a field of 3% regen (the `sustain_regen` value) on late+DUR bodies
  passes (.059). Every option, F included, still stalls if every unit carries 6% EOT regen, so section 7
  flags that as a regen-value question.
- **Short fights:** N keeps D's gains (mid 1v1 turn-2 share .434 -> .331; late .243 -> .191). 2v2 at
  .85 is unchanged by any HP option, same as r39. That is a damage/AP problem, not an HP problem.

## 5. Build diversity

1v1 round robin at C5 IV5 with 5 pick points, all 17x17 species pairs including mirrors. Score = win +
unfinished/2, averaged against the other four builds. Builds: bal (2 HP / 2 atk / 1 def), hp5, atk5
(higher attack), def5 (3 matching + 2 other defense), spd5.

| Option | bal | hp5 | atk5 | def5 | spd5 | spread |
|---|---|---|---|---|---|---|
| LIVE | .535 | **.571** | .491 | .487 | .465 | .106 |
| D | .522 | **.552** | .503 | .496 | .480 | .072 |
| F | .522 | **.552** | .503 | .496 | .480 | .072 |
| **N** | .524 | **.532** | .514 | .506 | .490 | **.042** |
| LIVE +DUR | .531 | **.553** | .508 | .494 | .469 | .083 |
| D +DUR | .526 | **.544** | .510 | .500 | .479 | .065 |
| F +DUR | .513 | .492 | **.531** | .524 | .506 | .039 |
| **N +DUR** | .532 | **.536** | .513 | .511 | .476 | .061 |

- Without DUR, N is the flattest set measured: the HP build's edge over a +1 stat build drops from
  .552 to .532, with no build punished.
- With DUR on both sides, F looks flatter (.039), but only because its cap pushes the HP build below
  average (.492), which is the opposite of value for unique builds. Under N every build stays between
  .476 and .536.
- Speed picks stay the weakest build under every option (the clock only uses speed for turn order).
  That is a separate lever (section 7, Q5).
- Rejected alternative "parity" (every stat pick = +X% of species base, `cyclePickStatPercent`):
  at 5% the attack build dominates (spread .093-.113). At 3% with HP 3% (`N-pct3`) the spread is
  .057 / .064. Neither beats N, and both change every existing stat pick.

## 6. Ablation (each lever alone, all cap-free; from `.out`)

| Variant | Maxed tank HP | Drip/tick | All-wallDUR over7 | Regen wall vs late over7 | Mirror over7 |
|---|---|---|---|---|---|
| D+noclamp | 392 | 24 | .162 | .100 | .367 |
| D+core (N3 only) | 392 | 14 | n/a | .080 | .260 |
| D+retier (N4 only) | 335 | 20 | n/a | .076 | .232 |
| N-liveDUR (N2+N3, old DUR tiers, no clamp) | 375 | 14 | n/a | .076 | .232 |
| **N (all)** | **318** | **14** | **.059** | **.062** | **.173** |

No single lever is enough. N3 (Core HP) cuts regen and N4 (retier) cuts bulk, so all four ship together.

## 7. Open questions (with defaults)

1. **Already-locked DUR rolls.** Owned Titan Hearts with `effectValueLocked` (e.g. 33) would exceed the
   new tier once the clamp is gone. Default: remap on load by roll position,
   `new = newMin + (old - oldMin) / (oldMax - oldMin) * (newMax - newMin)`. That is a rescale, not a clamp.
2. **Players who already spent picks on HP** lose 2% of base per HP point (Blockwyrm with 5 HP picks:
   -17 HP). Default: one free Cycle-pick respec when the change ships.
3. **Core HP definition.** Default: tapered base + IV + Cycle auto HP. Tested alternatives: the tapered
   base only, or the raw species base. In an exploratory run outside this script, they cut the 6%-regen field stall a little more (.118 vs .154)
   but make Cycles stop growing sustain. Keep the default.
4. **PvP stat mutators.** Should `CombatRulesetSO.ApplyStatMutator` (`ChainlingInstance.cs:347, 1221`)
   also apply to Core HP? Default: yes, apply the same mutator so sustain tracks the ruleset.
5. **Speed picks** are the weakest build under every option. Default: leave them alone in this change
   and review them with the speed/turn-order work.
6. **Regen values.** A field with 6% EOT regen on every unit stalls under every option. `sustain_regen`
   and `deep_sustain` are in Moves.csv:50-51 but in no species pool and have no handler in
   Assets/Scripts (git grep finds nothing). Default: if they ship, use 3% of Core (that passes, .059) and
   do not ship `deep_sustain` at 6%.
7. **Cross-Cycle gap.** Maxed walls still beat a fresh C0 79% of the time (same as F). Default: handle
   it with matchmaking or brackets, not HP. Note that a matchmaking limit is not an HP cap.
8. **`RUGGED_TICK_CAP = 15`** (`CombatConstants.cs:92`, config `CombatResolverConfigSO.cs:58`, hashed
   `BalanceConfigHashUtility.cs:49`) has no consumer in the burn path that git grep could find. It does
   not limit %-max-HP burn today. Default: leave it as is and confirm it is dead config separately.
   Do not wire it up, because it would cap the counterplay this package relies on.

## 8. Code and data changes needed (for a later implementation pass)

1. `ProgressionConfig_Default.asset:27` `cyclePickHpPercent: 0.05 -> 0.03`, and `CombatConstants.cs:61`
   `CYCLE_PICK_HP_PERCENT = 0.03f`. This is already hashed (`BalanceConfigHashUtility.cs:104`).
   Check the editor preview (`ManualChainlingEntryDrawer.cs:246`, which reads config) and tests that
   assert 5%.
2. Taper as in r39 option D: a fixed bonus on `baseMaxHP`, with Cycle HP keyed off the pre-taper base.
   Per r39, DUR keys off `chainling.baseMaxHP`, so decide whether that is the raw or tapered base. The
   model uses raw.
3. Delete the clamp in `PassiveMaxHpUtility.ComputeFlatBonus` (`:18-42`, clamp at `:40`). Remove
   `maxPassiveMaxHpBonusPercent` from `CombatResolverConfigSO.cs:41/98/133`,
   `BalanceConfigHashUtility.cs:37`, `CombatConstants.cs:76` and `LeverBoardSystemTests.cs:257`.
4. Retier `Assets/Data/Combat/Modifiers/Modifier_8_1-a..e.asset` effectMin/effectMax and Modifiers.csv
   127-131 to 3-4 / 4-6 / 6-9 / 9-12 / 12-16. Add the locked-roll remap from Q1.
5. Add `ChainlingInstance.CoreMaxHP` = base + IV + `GetCycleAutoFlat(MaxHP)` (no picks, no
   `passiveMaxHpBonus`). Switch these owner-scaled sustain sites from `EffectiveMaxHP` to `CoreMaxHP`:
   `CombatResolver.cs:3949, 4634, 5274, 6229-6230, 6566-6567`; `StatusProcessor.cs:189-191`;
   `UtilityEffectExecutor.cs:566, 634, 769`. Leave the damage and cost sites on `EffectiveMaxHP`.
   Ally heals (hub_heal, error_correction) read the target's Core.
6. Add a `sustainAnchor` field (Core / Max) to `CombatResolverConfigSO` and hash it in
   `BalanceConfigHashUtility` so PvP pairing (equal hashes, `pvp_rules.ts:269-275`) cannot mix rule
   sets. Per r39, no Supabase migration is needed for the HP math (only pick counts are stored) and
   there is no on-chain impact. The locked DUR roll remap (Q1) needs a check on where `effectValue`
   is persisted.
7. UI: tooltips for heals, barriers and DUR should say "% of Core HP" and show Core next to Max.

## 9. Risks

- **No backstop if validation is bypassed.** With the clamp gone, only `ModifierValidationService`
  (one DUR per move) and the 2-passive rule bound DUR. Any load path that skips validation (old saves,
  editor-made chainlings) could stack DUR. Add a test that the PvP and server load path rejects
  invalid loadouts.
- **Heals feel smaller on tanks.** Heals and barriers on HP-built bodies shrink in absolute terms
  (maxed Blockwyrm barrier 51 -> 35). Players may read that as a nerf. Mitigate with clear UI.
- **Two HP numbers to teach.** Core vs Max adds a concept. The upside is that it explains the trade-off
  directly ("HP builds are bulky, Core builds heal").
- **Model limits.** This is an expected-damage clock, not the full resolver. Barrier, PatchKit and
  emergency_recovery appear only as per-tick values, and the regen stress tests use a synthetic EOT
  regen. Playtest a maxed regen Blockwyrm mirror before shipping.
- **2v2 burst is unchanged** (.85 at mid). That is out of scope for HP.
