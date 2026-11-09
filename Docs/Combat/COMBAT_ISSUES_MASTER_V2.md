Superseded 2026-10-31: Signature is the only chemistry mode. The four pair overrides are removed. Legacy chemistry is gone. Prime and Surge stay off.
# Combat issues master V2

**Status: PROPOSAL.** Nothing in this file is decided unless it cites a dated decision by Cronus. Every task says whether it is a **bug fix (ready to implement)** or a **balance proposal (needs Cronus's approval)**.

- Date: 2026-10-28 (America/Chicago).
- Supersedes for new work: [COMBAT_ISSUES_MASTER.md](COMBAT_ISSUES_MASTER.md) (v1). V1 is left unchanged as the history of decisions up to 2026-10-27. Its line 616 ("Nothing is implemented") is stale: the working tree already carries most rarity v2 data.
- Evidence base: [RARITY_V2_IMPL_AUDIT_V1.md](Design/RARITY_V2_IMPL_AUDIT_V1.md) (C-numbers below are v1's Codex plan ids), [RARITY_V2_PROJECTED_META_V1.md](Design/RARITY_V2_PROJECTED_META_V1.md), [STATUS_ECONOMY_AND_PRODUCER_GAPS_V2.md](Design/STATUS_ECONOMY_AND_PRODUCER_GAPS_V2.md).
- Slice for a separate agent: [STATUS_REACTIONS_STREAMLINE_HANDOFF.md](Design/STATUS_REACTIONS_STREAMLINE_HANDOFF.md) (Part B only).
- Branch `sync/local-20261020`, uncommitted working tree. Line numbers are from that tree on 2026-10-28; re-locate by the quoted text if they move.
- Hard constraints: the learn-pool rules in `learn_pool_rarity_6d7ff36f.plan.md` (Mythic is hardest to learn; learn weights never favor a higher tier). The audit found the learn-pool rule clean (deep_reap on Hopoch is the equip-only OffType exception). Do not touch `Docs/GameTheory/`. CRLF.

## Part A. Rarity v2 corrections

Order: bugs (R01-R09), test gaps (R10-R12), manifest and parity sequencing (R13-R16), tier rebalance proposals (R17-R25), tooling and script re-baselines (R26-R29). Paths are repo-relative; `Moves.csv`, `Statuses.csv` and `SpeciesMovePools.csv` live in `Docs/Specs/Combat/Data/`; engine files in `Assets/Scripts/Combat/Runtime/`; tests in `Assets/Scripts/Combat/Tests/`.

### A1. Bugs

R01-R03 are the three projected-meta bug fixes (projected meta backlog 1-3). Cronus said to hold off on them earlier; they are outlined here as **ready to implement, Cronus to confirm**.

| ID | Task | Evidence | Proposed fix | Acceptance (incl. the test that would have caught it) | Label |
|---|---|---|---|---|---|
| R01 | Bug Payoff's x1.5 never fires inside Kreechank's own kit | `Moves.csv:171` bug_payoff `DebuffCountAtLeast:2`; `Runtime/Data/MoveResolveProfile.cs:749-775` `CountStatuses` counts only statuses whose definition `isDebuff`; defense_corrupt `Moves.csv:167` is a Def -2 **stage**, no status; Kreechank pool `SpeciesMovePools.csv:8`. Same blind spot for script_loop `Moves.csv:163` (x1.15, `DebuffCountAtLeast:1`) and momentum_drill `Moves.csv:128`. | Two options (Cronus picks; see Part B S6): (a) count each lowered stat as one debuff in `CountStatuses`; (b) keep the code and reword the cards and the Kreechank sentence so Bug Payoff is not said to pair with Defense Corrupt. Projected-meta default was (b). | EditMode: target with Def -2 from defense_corrupt and no status. Today x1.0. After (a): Def -2 + one debuff status gives x1.5. After (b): the card text no longer claims the pairing, and a test pins x1.0. | Bug fix, ready to implement. **Cronus to confirm** option. |
| R02 | HODLed peaks at +1, not the approved +2 | yield_spike `Moves.csv:145` applies `HODLed:2`; `Runtime/Engine/StatusProcessor.cs:251-268` applies the per-step stage and `:275-283` reverts on the expiring step, so the surviving peak is +1; `Statuses.csv:36` default is 3; `CombatDecisionRoundTests.cs:190-212` still asserts a transient +2. SE-Q1 (2026-10-27) decided peak +2. | `HODLed:3` on yield_spike (or move apply uses the catalog 3). Replace the old assertion. | New `YieldSpike_HODLedPeaksAtPlus2_AndReverts`: Def +1 after step 1, +2 after step 2, 0 after step 3. | Bug fix, ready to implement. **Cronus to confirm.** |
| R03 | Burned Tokens ramps and is not a debuff | `Statuses.csv:43` `MeleeAtk:-1:false` (repeat each end step, then revert) and `IsDebuff=false`; cleanse and `DebuffCountAtLeast` ignore it. SE-Q9 / RV2-OQ8 decided one owned Atk -1, Kindled-only heal. | `MeleeAtk:-1:true` (apply once), `IsDebuff=true`; re-import `StatusDef_BurnedTokens.asset`. | New `BurnedTokens_HealsKindledTickOnly` using the **real catalog def** (the current test at `CombatDecisionRoundTests.cs:263` uses a synthetic def, which is why it missed this): Atk -1 after step 1 and step 2, 0 after expiry; `isDebuff` true; Kindled heals, Rugged does not. | Bug fix, ready to implement. **Cronus to confirm.** |
| R04 | Majority Pressure promises accuracy it does not apply (C22) | `Moves.csv:129` "Foes lose Speed and accuracy"; `Statuses.csv:37` has only `Speed:-1`. | Bug fix: reword the card to "Speed -1". Alternative (balance proposal): add `Accuracy:-1` to the row and re-price the Epic. | Card-text check in `no_effect_moves_check.py`: every stat named in a description exists in the move's or status's StageEffects. | Reword: bug fix, ready. Add accuracy: balance proposal. |
| R05 | Shattered's catalog row is wrong and its Def -1 stacks (C23) | `Statuses.csv:29` Instant / 0; runtime adds a Duration-2 instance with an owned Def -1 per trigger, so repeat Shattered stacks -1s; `CombatChemistryReactionRedesignTests.cs:94` never asserts whether the triggering hit uses the lowered Def. SE-Q3 decided an owned 2-turn stage. | Make the row describe the 2-turn Def -1. Stacking (refresh vs stack) is a balance proposal (see Part B S4). | `Shattered_DefenseDropEndsAfterTwoTurns`; plus an assert on whether the triggering hit's damage uses the old or new Def. | Row text: bug fix, ready. Stacking: balance proposal. |
| R06 | Unsealed is flagged a buff with a dead consumer (C24) | `Statuses.csv:53` IsBuff=true, no producer, display name lacks [Deprecated]; dead branch `Runtime/Engine/CombatResolver.cs:7526`. Same for Relay (`:7519`), Rekt (`:1512`), Offline (`StatusProcessor.cs:443`, `CombatResolver.cs:7843`). SE-Q7 decided deprecation. | Deprecation text on Unsealed and Overleveraged; keep enum ids reserved; leave or remove dead branches. | Catalog test: every row with IsBuff or IsDebuff has a producer or a [Deprecated] name. | Bug fix, ready (decided 2026-10-27). |
| R07 | Crash Routine is tagged DMG with no damage | `Moves.csv:172` tags `UTIL|TRIG|DMG`, power 0. | Drop `DMG`. | Data test: no move with Power 0 carries `DMG`. | Bug fix, ready. |
| R08 | status_resistance card omits the 50% (C13) | `Moves.csv:52` "may cleanse one status effect"; payload `Cleanse:1:50%`. RV2-OQ10 decided 50%, longest-remaining first. | Card: "50% chance to cleanse your longest-lasting debuff at end of turn." | Card-text check: any `%` in the payload appears in the description. | Bug fix, ready. |
| R09 | Five stale card texts (projected meta backlog 5) | pickaxe_flurry `Moves.csv:136` "each can raise Atk"; zipped_strikes `:155` "25%"; scorch_shot `:99` says 25% but payload is 0.1; phantom_hack `:96` "Def and Speed"; viral_surge `:188` "one target". | Rewrite to match the fields. | Same card-text check as R04 and R08. | Bug fix, ready. |

### A2. Test gaps

| ID | Task | Evidence | Proposed fix | Acceptance | Label |
|---|---|---|---|---|---|
| R10 | Kreechank signature guard is weak (C18) | `ApCostLadderTests.cs:1025-1032` does not assert "no Common body's FlagshipMove is Mythic" or "Kreechank initial move is baseline_striker". | Add both asserts (or a new `SpeciesSignatureTierTests`). | Reverting `SpeciesMovePools.csv:8` to chaos_strike turns the test red. | Bug fix (test), ready. |
| R11 | Burned Tokens test uses a synthetic def (C21) | `CombatDecisionRoundTests.cs:263`. | Load the real catalog row (pairs with R03). | Test goes red on today's `Statuses.csv:43`. | Bug fix (test), ready. |
| R12 | Shattered test misses timing and expiry (C23) | `CombatChemistryReactionRedesignTests.cs:94`. | Add triggering-hit Def and 2-turn expiry asserts (pairs with R05). | Red on a permanent or stacking Def write. | Bug fix (test), ready. |

### A3. Manifest and parity sequencing (in this order)

| ID | Task | Evidence | Step | Acceptance | Label |
|---|---|---|---|---|---|
| R13 | **C17: re-export the manifest, first.** After R01-R12 land. | `backend/Chainbound.BattleService/manifests/gameplay-manifest.json` dated 2026-10-25, sha `f6788b09...abeb9e`; missing all_in rarity 5 / power 100 and hammer_sync, cryo_ray apCost 3; `rarity_v2_impl_check.py` T12 PENDING. | Run `AuthoritativeGameplayManifestExporter`. | T12 IMPLEMENTED; `ManifestParityTests`, `ManifestEncounterAuthorityTests` green. | Sequenced step (Cronus runs or approves the export). |
| R14 | Regenerate the TS headers (C10/C11). | The 8 generated TS headers stamp the stale manifest hash (both `Supabase/functions/_shared` and `Supabase/supabase/functions/_shared`). | Re-run `CombatServerTablesExporter` after R13. | Headers carry the new hash; both copies identical. | Sequenced step. |
| R15 | Run the parity suite. | `move_ap_parity_test.ts`, `known_pool_parity_test.ts` and Unity `ManifestParityTests` are expected red until R13-R14. | `deno test` in each `_shared` copy; Unity EditMode; `dotnet test backend/Chainbound.BattleService.Tests`. | All green. | Sequenced step. |
| R16 | **C16: devnet set-odds. Cronus only.** | v1 master C16 (`roll.cjs set-odds ... --kind known` then `--kind stamp`, odds_version 2, ppm 640000/250000/90000/17000/2800/200). The parent brief says "via Squads"; v1 says no Squads mode exists (single signer). **Cronus to confirm which.** | Not automated. Uses the pool hash from R14. | `show-odds` output pasted into the PR. | Cronus step. |

### A4. Tier rebalance proposals (needs Cronus's approval)

Eff/AP bands (rarity v2): C 13-18.25, U 18.25-22, R 22-25.5, E 25.5-28.25, L 28.25-30.75, M 30.75-35. All numbers are from the audit's `power_core` model.

| ID | Proposal | Evidence | Proposed change | Acceptance | Label |
|---|---|---|---|---|---|
| R17 | Lift Legendaries (F-E07) | Legendary median eff/AP 23.1 vs Epic 27.2, while Legendary odds are about 5x rarer. | +10-15% power on Legendary hits, one by one inside the band. | `rarity_power_v2_check.py`: Legendary median above Epic median. | Balance proposal. |
| R18 | glitch_barrage (Bit Rot, Mythic) | 16.9, below the Common ceiling. SE-Q10: no new status. | 3 to 2 AP, power 18 to about 22. | Inside the Mythic band. | Balance proposal. |
| R19 | yield_spike (Legendary) | 15.6 even before R02. | After R02, power 56 to about 62. | Inside the Legendary band with HODLed priced. | Balance proposal. |
| R20 | finish_burn and combustive_shift | 18.9 and 20.5. | finish_burn 3 to 2 AP, about 56 power; combustive_shift 22x2 to about 31x2. | Inside their bands. | Balance proposal. |
| R21 | hammer_sync and cryo_ray (starter signatures) | 24.1 and 23.4 after the 3-AP change (RV2-D2; RV2-OQ6 accepted the duel gap). | Option: power 80 to about 96. Option: accept as starter signatures. | Choice recorded. | Balance proposal. |
| R22 | 3-AP Rares and over-band Rares | chaotic_resonance 17.0, ap_siphon 16.6, coordinated_shot 16.5; lean_hit 23.2 and rapid_strike 23.4 sit above most Legendaries (after RV2-D2 trims). | About +14 power on the three 3-AP Rares; re-check lean_hit and rapid_strike once R17 lands. | All inside the Rare band. | Balance proposal. |
| R23 | all_in (Mythic, Meme) | 13.7 at the decided power 100 (RV2-D4); no pool until a Meme body exists (RV2-OQ2). | Accept, or revisit when a Meme body exists. | Choice recorded. | Balance proposal. |
| R24 | Sub-floor moves | bulwark_blow 13.0 (verify with a Def-scaled model first), volatile_shot 10.0, overdraw_snipe 11.3, refined_slam 11.1. | Re-price each to its band floor. | Inside bands. | Balance proposal. |
| R25 | Species outliers (playtest) | Field sims: Kitsauto 77.8%, Hopoch 88.8%, Balloom 6.6%; Validape vs Kitsauto 7.5%. Projected meta Q7 default: no Patience change in this landing; RV2-OQ11 playtest first. | Playtest; no data change in this landing. | Playtest notes. | Balance proposal. |

### A5. Tooling and script re-baselines

| ID | Task | Evidence | Proposed fix | Acceptance | Label |
|---|---|---|---|---|---|
| R26 | `Docs/Combat/no_effect_moves_check.py` is stale | 95 PASS / 26 FAIL on the current CSV (expects pre-v2 rows). | Re-baseline; add the card-text checks from R04, R08, R09. | 0 FAIL on the current tree. | Tooling, ready. |
| R27 | `rarity_v2_projected_meta_check.py` reads an archive snapshot | 86 / 9; reads `_meta/git_status.txt` from the archive instead of the live tree. | Read `git status` live, or take the snapshot as an argument. | Same result as a live run. | Tooling, ready. |
| R28 | `status_economy_v2_check.py` cannot import `power_core` | Module missing in-repo; a scratch copy gives 84 / 7. | Commit `power_core` next to the checks, or fix the import path; then re-baseline the 7. | Runs from the repo root. | Tooling, ready. |
| R29 | Docs drift | The learn-pool plan's multipliers are superseded by RV2-D5 (`1000, 625, 375, 163, 66.1, 17.7`); v1 line 616 is stale. | Note here (v1 stays untouched); update the plan file only if Cronus wants. | Reviewed. | Doc fix. |

Other check results today (for reference): `rarity_v2_decisions_check.py` 55 PASS, `rarity_power_v2_check.py` 105 PASS, species check 65 PASS, `rarity_v2_impl_check.py` 38 IMPLEMENTED / 1 PENDING (T12 = R13). CSV vs assets: 0 diffs.

## Part B. Chemistry and status effects (PROPOSAL, suggestions only)

Cronus's concern, in his words: "It currently seems like we have a heap of effects/reactions that may become very difficult to track. Some of the status effects are just one-time applications that are individually applied by one move/passive/modifier, etc.. I feel like there is an easier way to just describe this as an effect of the move itself than to go about creating a whole new status effect for it that muddies how players understand combat."

Classes used below: **(a)** one-shot or single-producer, could be folded into the move's text; **(b)** duplicate or near-duplicate of another status or of a stat stage; **(c)** a distinct persistent mechanic worth keeping; **(d)** dead or unreachable.

### B1. Inventory: chemistry reactions (19 live, 57 matrix cells)

Source of truth: `Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset` (cells), `Docs/Specs/Combat/Data/Statuses.csv` (rows; line = CSV line), `Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs` (resolution), `Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs:110-161` (recipient rules). Recipient: A = attacker (Beneficial/Hybrid), D = defender (Harmful). Pool reach = can a learn-pool body's damaging move of that type trigger it (all 13 non-Meme types have at least one pooled damaging move, so every cell is reachable in principle; thin types noted). Server counterpart: **none for any row** (combat resolves only in the Unity client; no status or chemistry logic in `backend/Chainbound.BattleService` or Supabase functions).

| # | Reaction (CSV line) | To | Effect in code | Producers (n: cells) | Pool reach | Duration / stacking | Flag | Text vs code | Class |
|---|---|---|---|---|---|---|---|---|---|
| X1 | Jammed (L10) | D | Accuracy -1 stage | 8: Gas>Node, Enc>Frozen, Enc>Bot, Frozen>Gas, Frozen>Bot, Frozen>Glitched, Compressed>Frozen, Bot>Glitched | yes | 2t; refresh, no stack | debuff OK | matches | (b) = Accuracy stage |
| X2 | Anchored (L16) | D | Next move must be single-target | 6 cells (Node/Block/Staked/Shard>Forked, Block>Shard, Frozen>Shard) + `isolation_tool` opcode `ApplyChemistryStatus` | yes (also isolation_tool on Crackett, Marrowhead) | Consumed, 3; not in `IsNextActionStatus` (`StatusInstance.cs:155-161`) | debuff OK | matches | (c) control |
| X3 | Drained (L3) | D | -1 AP at end of turn | 5: Gas>Bot, Enc>Gas, Bot>Node, Bot>Block, Bot>Staked | yes | 3t; refresh | debuff OK | end-step drain removes 0 AP from a spender (status economy doc) | (c) keep; absorbs MEV |
| X4 | Rugged (L4) | D | Escalating MaxHP DoT from 6.25% | 5: Burned>Gas/Frozen/Mined/Compressed/Shard | Burned only via cinder_burst (thin) | 3t; reapply refreshes without escalating (`ChemistryResolver.cs:303-336`) | debuff OK | matches | (c) DoT; near Kindled |
| X5 | Pumped (L2) | A | +1 AP at end of turn | 4: Node>Mined, Gas>Block, Mined>Gas, Compressed>Enc | Node only via hammer_sync (thin) | 3t; refresh | buff OK | matches | (c) keep; absorbs Yield |
| X6 | Dusted (L18) | D | Speed -3, Evasion -3 stages | 4: Node>Compressed, Mined>Frozen, Compressed>Block, Shard>Compressed | yes | 2t; refresh | debuff OK | matches | (b) = Speed/Eva stages |
| X7 | Shattered (L29) | D | Chip 8% current HP (cannot KO) + owned Def -1 | 4: Mined>Block, Shard>Enc, Shard>Mined, Shard>Glitched | yes | CSV says Instant/0; runtime adds a Duration-2 instance each trigger, so Def -1s **stack** | debuff OK | CSV duration wrong (see R05) | (b) = chip + Def stage |
| X8 | Defueled (L7) | A | Cleanse one Harmful chemistry status from self; reverts temp stages (`ChemistryResolver.cs:511-526`) | 3: Node>Frozen, Enc>Burned, Forked>Burned | yes | Instant | neither (fine for an instant) | matches | (a) one-shot effect, not a state |
| X9 | Corroded (L21) | D | Def -1 per end step (ramping, owned, reverts) | 3: Glitched>Node/Enc/Burned | Glitched only via bug_payoff (thin) | 2t | debuff OK | matches | (b) = Def stage ramp |
| X10 | Isolated (L26) | D | Blocks ally support, AP transfer, healing, ally stage buffs | 2: Gas>Staked, Burned>Staked | yes | 2t | debuff OK | verify each block path | (c) distinct |
| X11 | Backlash[Type] (L20) | D | **No runtime effect** ("Token. No contact damage.") | 2: Burned>Bot, Bot>Mined | yes | 3t | debuff | text implies an effect; code has none | (d) dead body |
| X12 | Splinter (L31) | A | Next damaging move spreads at 65%; single-target x1.15 | 2: Forked>Mined, Forked>Bot | yes | Consumed 1, holds through next turn | buff OK | matches | (b) = Broadcast |
| X13 | Leaked (L6) | D | Each action on that side costs actor 10% MaxHP | 2: Forked>Glitched, Shard>Node | yes | 3t | debuff OK | matches | (c) distinct |
| X14 | FOMO (L13) | A | Atk +1 and 6.25% self DoT | 2: Mined>Enc, Mined>Staked | yes | 3t | buff (it is Hybrid; also a self-DoT) | matches | (b) = Atk stage + DoT |
| X15 | Firewall (L27) | A | First projectile hit each turn -30% | 1: Block>Burned | yes | 2t | buff OK | matches | (a)/(b) single cell, barrier-like |
| X16 | Slowed (L28) | D | Speed -2 (config, no StageEffects in CSV) | 2: Frozen>Staked + Tripwire modifier 6.6-a (`StatusProcessor.cs:778`, `CombatResolver.cs:6800`) | yes | 2t | debuff OK | matches | (b) = Speed stage |
| X17 | Drip (L30) | A | Heal 6% MaxHP at end of turn | 1: Staked>Compressed | yes | 3t | buff OK | matches | (c) regen (single cell) |
| X18 | Siphoned (L14) | A | Heal 25% of damage dealt | 1: Staked>Shard | yes | 3t | buff OK | matches | (c) lifesteal (single cell) |
| X19 | Cascade Failure (L25) | D | Counter; 3rd application deals 25% MaxHP, can KO; resets on swap | 1: Glitched>Block | Glitched thin | Counter 3 | debuff OK | matches | (c) distinct, hard to read |

Gates on reactions: Encrypted Seal blocks a reaction whose row has `isDebuff` (`ChemistryResolver.cs:248`); Cipher Locked blocks buff reactions (`ChemistryResolver.cs:271`, `BuffGate.cs:16`). One reaction per hit; at most one attacker reaction and one defender reaction per action. Meme has no chemistry.

### B2. Inventory: general statuses (23 live with a producer)

Producers are `Moves.csv` lines unless noted. "Candy" = the move is in the Known (Candy) pool (`Supabase/functions/_shared/known_pool.generated.ts`), so it is obtainable but not learnable. No row has a server counterpart.

| # | Status (CSV line) | Effect in code | Producers (n: list) | Pool reach | Duration / stacking | Flag | Text vs code | Class |
|---|---|---|---|---|---|---|---|---|
| G1 | Kindled (L58) | 6% MaxHP DoT at end of turn | 1: kindling passive L209 (`CombatResolver.cs:5679-5681`) | yes (Cinislug) | 1t, re-applied by the passive | debuff OK | matches | (b) DoT, near Rugged |
| G2 | Cipher Lock (L59) | Blocks buff statuses **and** positive stages (`BuffGate.cs`) | 1: cipher_shot L91 | yes (Keyper) | 2t | debuff OK | text says "buffs"; also blocks + stages | (c) gate |
| G3 | Encrypted Seal (L42) | Blocks `isDebuff` statuses and reactions only; stat-stage drops still land (`StatusProcessor.cs:535-560`) | 1: proof_shield L88 | Candy | 1t | buff OK | "Debuff immunity" over-promises: stage drops pass | (c) gate |
| G4 | Frozen Assets (L44) | Prevents switches | 2: lock_assets L109 (Candy), partition_shot L179 | yes (Marrowhead) | 1t | debuff OK | matches | (c) control |
| G5 | Exploit Mark (L47) | Target takes x1.15 from **any** attacker (`DamageCalculator.cs:163-171`) | 1: exploit_window L130 | yes (Minefolk) | 2t | debuff OK | text says "Allies" | (c) "Exposed" |
| G6 | Thread Lock (L46) | Target cannot gain AP | 1: thread_lock L165 | Candy (SE-Q5: stays out of pools) | 1t | debuff OK | matches | (c) AP lock |
| G7 | Glitched Mind (L34) | 50% chance to mis-act | 1: crash_routine L172 | Candy | 2t | debuff OK | matches | (c) control |
| G8 | Staggered (L51) | Next move -10% power | 2: bug_fix L175 (self), Suppress modifier 6.1-c (Rare, on hit 15-25%) | yes (Kreechank; modifier) | Consumed 1, holds through next turn | debuff (bug_fix puts a debuff on its own user) | matches | (a) next-move rider |
| G9 | Surging (L52) | Next move +25% power | 2: risk_spike "Leverage Up" L120 (Mythic, Candy), Crit Feed modifier 6.2-c (Legendary, on crit) | modifier only | Consumed 1, holds | buff OK | matches | (a) next-move rider |
| G10 | Damage Intercept (L55) | Redirect next single-target hit | 2: damage_intercept L41, signal_redirect L64 (`CombatResolver.cs:2853`) | Candy | Consumed 1, holds | buff OK | matches | (a) move rider |
| G11 | Broadcast (L48) | Next move hits all foes | 1: broadcast L37 | Candy | Consumed 2; not in `IsNextActionStatus` | buff OK | matches | (a) = Splinter |
| G12 | Yield (L49) | +1 AP at end of turn | 3: rally_cry L45, refinery L132, yield_cycle L138 | Candy (SE-Q6: no pool) | 3t | buff OK | matches | (b) = Pumped |
| G13 | MEV Extracted (L38) | -1 AP at end of turn (drain, no gain) | 1: mev_extract L159 | Candy | 2t | debuff OK | matches | (b) = Drained |
| G14 | Gas Spike (L45) | Atk +2, Def -2 | 1: fuel_surge L70 (Mythic, Candy since RV2-OQ4) | Candy | 2t | **neither**: not blocked by Cipher Lock's status check, not counted as buff or debuff | flag | (a) = two stages |
| G15 | Immovable (L50) | Def +2 stage only | 1: immovable_stance L79 | yes (Blockwyrm) | 2t | buff OK | **"Immune to forced swap" has no code consumer** | (a) = Def stage |
| G16 | HODLed (L36) | Def +1 per end step, owned, reverts | 1: yield_spike L145 (applies 2) | yes (Hopoch) | CSV 3t vs move 2t; persistent peak is +1 (R02) | buff OK | peak mismatch | (a) = Def stage ramp |
| G17 | Shard Partition (L41) | Team Speed +1 | 1: shard_partition L178 | yes (Crackett) | 2t | buff OK | matches | (a) = Speed stage |
| G18 | Sear Field (L57) | Atk -1 | 1: sear_field L100 | Candy | 2t | debuff OK | matches | (a) = Atk stage |
| G19 | 51% Attacked (L37) | Speed -1 only | 1: majority_pressure L129 | Candy | 2t | debuff OK | **move text promises accuracy** (R04) | (a) = Speed stage |
| G20 | Bot Swarm (L40) | Atk -1, Def -1 | 1: bot_swarm L158 | Candy | 1t ("rest of this turn"; queue-miss risk, SE-Q8) | debuff OK | matches | (a) = two stages |
| G21 | FUD (L35) | Atk -1, Def -1, Speed -1 | 1: verification_lock L90 | Candy | 2t | debuff OK | "Broad stat pressure" is vague | (a) = three stages |
| G22 | Burned Tokens (L43) | Atk -1 **re-applied each end step then reverted**; Kindled damage heals applier | 1: deflation_mark L98 | Candy | 2t | **IsDebuff false** | ramp vs "owned Atk penalty" (R03) | (a) Atk stage + Kindled link |
| G23 | Recharging (L56) | Per-move recharge timer | 16 moves with RechargeTurns (e.g. ice_wall, ember_wall, blockade, barrier_wall, fox_feint, system_reset) | yes | engine timer | neither (correct: not a status to the player) | n/a | (c) system marker, not a keyword |

### B3. Inventory: dead or unreachable

| Group | Ids | Notes | Class |
|---|---|---|---|
| Deprecated legacy chemistry rows | Overclocked L5, Bridged L8, Firewalled L9, Halted L11, Crashed L12, Evasive L15, Narrowcast L19, LiquidityPump L22 | marked [Deprecated]; no matrix cell | (d) |
| Chemistry rows with no producer | Amplified L17 (live code `DamageCalculator.cs:158`), TypeCoating L23, HypedTypeCoating L24 (barred) | Amplified is in `IsNextActionStatus` | (d) |
| General rows with no producer | Rekt L32 (`CombatResolver.cs:1512`), Offline L33 (`StatusProcessor.cs:443`, `CombatResolver.cs:7843`), Overleveraged L39, Unsealed L53 (IsBuff true, display name lacks [Deprecated]; `CombatResolver.cs:7526`), Relay L54 (`CombatResolver.cs:7519`) | SE-Q7 decided deprecation 2026-10-27 | (d) |
| Produced but no body | Backlash[Type] L20 | 2 matrix cells fire it; nothing reads it | (d) |
| Enum-only ids (no CSV row) | DustStorm 207, BridgedOut 209, ForkedChain 210, CompressedData 211, MemeSurge 213, NodeRelay 218, Reinforced 121 (`Assets/Scripts/Combat/Runtime/Data/StatusId.cs`) | no producer, no row | (d) |

Not statuses but part of the same player load (effects that act on statuses): cleanse / strip / transfer / reflect moves and passives (cleanse, status_resistance, purge_protocol, recoil_strike, crystal_extraction, ore_restoration, error_correction, glitch_feedback, system_reset, hype_burst, chilling_retort, effect_relay, relay_packet, spite_counter, extend_protocol, stake_refund); status-count conditions (`DebuffCountAtLeast` on momentum_drill L128, script_loop L163, bug_payoff L171; `NoBuffs` on phantom_hack L96); 52 moves that already use plain `StageChanges`.

### B4. Totals

| Measure | Count |
|---|---|
| `StatusId` enum ids | 65 (7 enum-only) |
| `Statuses.csv` rows | 58 = 30 ChemistryOnly + 28 General |
| Live reactions (in matrix) | 19 over 57 cells; 5 occupy one cell (Firewall, Drip, Siphoned, Cascade Failure, Slowed; Slowed also comes from the Tripwire modifier) |
| Live general statuses with a producer | 23 (22 player-facing + Recharging) |
| Player-facing named effects today | 41 (19 reactions + 22 general) |
| Single-producer (exactly one cell, move, passive or modifier) | 21 (Firewall, Drip, Siphoned, Cascade Failure + 17 general: Kindled, Cipher Lock, Encrypted Seal, Exploit Mark, Thread Lock, Glitched Mind, Broadcast, MEV, Gas Spike, Immovable, HODLed, Shard Partition, Sear Field, 51%, Bot Swarm, FUD, Burned Tokens) |
| Reachable only through Candy (no learn pool) | 13 general: Encrypted Seal, Thread Lock, Glitched Mind, Damage Intercept, Broadcast, Yield, MEV, Gas Spike, Sear Field, 51%, Bot Swarm, FUD, Burned Tokens (Surging only via modifier) |
| Class (a) fold into move text | 14 (Broadcast, Staggered, Surging, Damage Intercept, Gas Spike, Immovable, HODLed, Shard Partition, Sear Field, 51%, Bot Swarm, FUD, Burned Tokens, Defueled) |
| Class (b) duplicate / near-duplicate | 11 (MEV, Yield, Jammed, Dusted, Slowed, Shattered, Corroded, Splinter, FOMO, Firewall, Kindled) |
| Class (c) distinct, worth keeping | 16 (Pumped, Drained, Rugged, Anchored, Isolated, Leaked, Drip, Siphoned, Cascade Failure, Glitched Mind, Thread Lock, Frozen Assets, Cipher Lock, Encrypted Seal, Exploit Mark, Recharging) |
| Class (d) dead / unreachable | 17 CSV rows (16 no-producer + Backlash) + 7 enum-only ids |
| Flag problems | 4: Burned Tokens (Atk drop, not a debuff), Gas Spike (neither), Unsealed (IsBuff, dead), Staggered (debuff self-applied by bug_fix, counts against your own user) |
| Text-vs-code mismatches | 8: Backlash, Immovable swap immunity, 51% accuracy, HODLed peak, Burned Tokens ramp, Shattered duration, Encrypted Seal vs stage drops, Exploit Mark "allies" |
| **Projected player-facing named effects after folding** | **about 10-12 keywords** (15 class-(c) minus Recharging, merged into keyword families; see B5) |

### B5. SUGGESTIONS (open-ended; nothing here is decided)

Everything in this section is a **suggestion** for Cronus and the follow-up design agent. Each item lists options and trade-offs. None of it is approved, and none of it should be implemented before Cronus picks a direction.

**S1. A fixed keyword vocabulary (about 8-12 named effects).** Only effects that are a real persistent rule get a name and an icon. Everything else is described on the move card. A starting sketch of 12, grouped:

| Group | Keyword (working name) | Rule | Absorbs today's |
|---|---|---|---|
| Buff | Charged | +1 AP at end step | Pumped, Yield |
| Buff | Regen | Heal % MaxHP at end step | Drip (Siphoned as a "heal on hit" variant, or a move rider) |
| Buff | Sealed | Debuffs cannot be applied | Encrypted Seal |
| Debuff | Drained | -1 AP at end step | Drained, MEV Extracted (Thread Lock as a stronger tier, optional) |
| Debuff | Exposed | Takes +15% damage | Exploit Mark |
| Debuff | Locked | Cannot gain buffs or raise stats | Cipher Lock |
| Debuff | Isolated | Allies cannot help it | Isolated |
| Control | Anchored | Next move must be single-target | Anchored |
| Control | Trapped | Cannot switch out | Frozen Assets |
| Control | Glitched | May mis-act | Glitched Mind |
| DoT | Burn | % MaxHP damage at end step (an "escalating" tier for reactions) | Kindled, Rugged, FOMO's self-burn |
| DoT | Leak | Pay HP to act | Leaked |

Trade-offs: 12 is learnable and every keyword maps to an existing rule. The cost is flavor: crypto names (Rugged, Pumped, FOMO) disappear from the keyword layer. One option keeps them as the **reaction's name** ("Rugged! Burn, escalating") while the keyword stays generic. Cascade Failure and Thread Lock are the two judgment calls: keep as a 13th/14th keyword, fold Thread Lock into a Drained tier, or turn Cascade Failure into a reaction rider ("3rd Glitched hit on a Block deals 25% MaxHP").

**S2. Move riders that use stat stages.** One-shot and single-producer statuses become plain stage changes on the card, using the -6..+6 stage system that 52 moves already use. Examples: Sear Field becomes "Foes: Atk -1 for 2 turns"; FUD becomes "Atk, Def, Speed -1"; Immovable becomes "Def +2"; Gas Spike becomes "Atk +2, Def -2"; HODLed becomes "Def +1 at each end step (max +2)"; Shard Partition becomes "Team Speed +1". Next-move effects (Surging, Staggered, Broadcast, Splinter, Damage Intercept, Amplified) become one "Primed" marker that shows the pending rider on hover, or are shown only in the move text. Option A: stages from riders are permanent until swap, like move stages today. Option B: timed stages that revert (today's "owned stage"). A is simpler to read; B keeps current balance numbers.

**S3. Reactions on the same vocabulary.** Each of the 19 reactions keeps its name as a **headline** but resolves into keywords or stages: Jammed = Accuracy -1; Dusted = Speed -3, Evasion -3; Slowed = Speed -2; Corroded = Def -1 per end step; Shattered = 8% chip + Def -1; FOMO = Atk +1 + Burn on self; Splinter = Primed (spread); Firewall = a 30% projectile shield rider; Defueled = "cleanse one reaction" (no status); Backlash = retire or give it a real body. Trade-off: the reaction table stays flavorful, but the board only ever shows the 12 keyword icons plus stage arrows.

**S4. One duration and stacking rule.** Candidate rule: "Every keyword lasts 2 end steps. Re-applying refreshes it; the same keyword never stacks. Stages stack up to the -6..+6 cap." Exceptions would need a printed number on the card (Burn escalating, Charged 3). Today's spread is 1, 2, 3 turns plus Consumed and Counter, and some rows disagree with their move (HODLed 3 vs 2, Shattered Instant vs 2). Trade-off: a single rule moves balance on Pumped/Drained/Rugged/Drip/Siphoned/Leaked/FOMO (all 3 today) and on 1-turn rows (Encrypted Seal, Frozen Assets, Thread Lock, Bot Swarm, Kindled).

**S5. Icons and tooltips.** One icon per keyword, a +/- arrow badge per stage, a single "Primed" pip for next-move riders, and the reaction headline as floating combat text. Tooltip format: "Burn: lose 6% max HP at each end step. 2 turns." Recharging stays on the move button as a cooldown, not as a status icon.

**S6. How "count debuffs" reads after merging** (bug_payoff, script_loop, momentum_drill). Options: (1) count debuff keywords only (today's rule; stage-only kits like Kreechank's defense_corrupt never trigger bug_payoff); (2) count each stat that is below 0 as one debuff; (3) count total negative stage points. Option 2 matches what a player sees (red arrows) and fixes R01 by design; option 3 makes FUD-style spreads very strong. Card text would read "if the target has 2+ debuffs (keywords or lowered stats)".

**S7. Encrypted Seal and Cipher Lock with a smaller set.** Today Cipher Lock blocks buff statuses **and** positive stages, while Encrypted Seal blocks debuff statuses only, so stage drops pass through a "debuff immunity". With S2 most debuffs become stages, so Sealed would block almost nothing unless it also blocks negative stages. Options: (a) symmetric: Sealed blocks debuff keywords and stat drops, Locked blocks buff keywords and stat raises; (b) keep keyword-only for both and print "does not stop stat drops"; (c) Sealed blocks keywords plus the next stat drop only. (a) is the most readable; it raises Sealed's value, so proof_shield's 1-turn duration and Candy-only status would need a look.

**S8. Cleanse, reflect and transfer moves.** Cleanse today removes General statuses only, never stages. If statuses become stages, cleanse, status_resistance, purge_protocol, error_correction, chilling_retort, spite_counter and effect_relay lose targets. Options: "cleanse removes one debuff keyword or resets one lowered stat to 0", or leave cleanse keyword-only and accept the nerf.

**S9. Dead rows.** Retire the 16 no-producer rows and Backlash from the player catalog; keep the enum numbers reserved (never renumber) so logs and any persisted ids stay stable.

### B6. Risks

- **Ids and persistence.** `StatusId` values (100-130, 200-219, 300-312, 900) appear in `backend/Chainbound.BattleService/manifests/gameplay-manifest.json` and `ServiceModels.cs`. No status id was found in save code or on-chain programs (search: `git grep` for status names under `backend`, `Supabase`, persistence). Renumbering is unsafe; retiring or aliasing is safe if ids stay reserved.
- **Manifest and parity tests.** Any CSV or StageEffects change changes the manifest hash; `ManifestParityTests`, `ManifestEncounterAuthorityTests`, `move_ap_parity_test.ts` and `known_pool_parity_test.ts` must be regenerated after the change (same sequencing as R14-R16).
- **Later server parity.** The battle service has no status or chemistry engine yet. A smaller vocabulary is cheaper to port; designing it before the port avoids porting 41 effects twice.
- **Balance numbers that move.** AI status scoring counts statuses (`UtilityStatusAI.cs:92`); `DebuffCountAtLeast` riders (bug_payoff, script_loop, momentum_drill); cleanse value (status_resistance on Hopoch was tuned against status-rider kits); Shattered and Corroded stacking; any duration normalisation (3t reactions to 2t); sims in `status_economy_v2_check.py`, `projected_meta_2v2_sim.py`, `rarity_v2_impl_check.py` model statuses by id and need updating; eff/AP pricing of moves whose rider changes (rarity v2 bands C 13-18.25 ... M 30.75-35).
- **Gates.** Changing Seal/Lock scope changes cipher_shot (Keyper) and proof_shield values and every chemistry buff/debuff block.
- **Identity.** Chemistry is the game's type signature; over-genericising reaction names could flatten it (mitigated by S3's headline names).

### B7. Open questions for Cronus

1. Target size: about 10, about 12, or "as few as the rules need"?
2. Keyword names: plain (Burn, Regen, Exposed) or crypto-flavored (Rugged, Pumped, Exploited)? Or plain keywords with crypto reaction headlines?
3. Should one-shot status effects become stage changes on the move card (S2)? If yes: permanent-until-swap stages or timed stages that revert?
4. Should "debuffs" in card text include lowered stats (S6 option 2)?
5. Seal and Lock: symmetric and stage-aware (S7 a), or keyword-only with a printed caveat?
6. One duration rule (S4), or per-keyword durations printed on cards?
7. Keep Cascade Failure and Thread Lock as named mechanics, or fold them?
8. Next-move riders: one "Primed" marker, or text only?
9. Should cleanse effects also reset lowered stats?
10. Retire Backlash, or give it a real effect?
11. Should the streamline land before or after the rarity v2 manifest re-export (R14)? Landing after avoids a second manifest churn in the same week.
