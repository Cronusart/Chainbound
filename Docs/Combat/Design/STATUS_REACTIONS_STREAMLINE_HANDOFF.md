Superseded 2026-10-31: Signature is the only chemistry mode. The four pair overrides are removed. Legacy chemistry is gone. Prime and Surge stay off.
# Status and reactions streamline: handoff

**Status: PROPOSAL input. Suggestions only. No code changes.** Date 2026-10-28 (America/Chicago). This file is self-contained: a design agent with no other context should be able to work from it. Parent docs: [COMBAT_ISSUES_MASTER_V2.md](../COMBAT_ISSUES_MASTER_V2.md) Part B (same inventory) and [STATUS_ECONOMY_AND_PRODUCER_GAPS_V2.md](STATUS_ECONOMY_AND_PRODUCER_GAPS_V2.md).

## 1. Combat primer (one paragraph)

Chainbound is a 2v2 turn-based creature battler resolved in the Unity client. Each chainling has one type (14 types: Node, Gas, Block, Encrypted, Burned, Frozen, Forked, Mined, Staked, Compressed, Bot, Glitched, Shard, Meme; every current species is mono-type) and spends **AP** each turn on moves (most cost 1-4 AP). Stats move on **stat stages from -6 to +6** (Atk, Def, Speed, Accuracy, Evasion); 52 moves already change stages directly. **Chemistry** is the type system: a damaging hit checks the attacker-type to defender-type matrix (57 cells); if the net relation is an advantage the hit does x1.2 (resisted x0.8) and fires that cell's **reaction**. At most **one reaction per hit** (and one attacker plus one defender reaction per action). **Good reactions go to the attacker, harmful ones to the defender.** Meme has no chemistry. Moves, passives and stamp modifiers can also apply **general statuses**. Two gates exist: Encrypted Seal blocks debuff statuses; Cipher Lock blocks buff statuses and stat raises. Some moves scale on "target has N+ debuffs" (`DebuffCountAtLeast`), which today counts debuff statuses only, not lowered stats.

## 2. Cronus's concern (his words)

> "It currently seems like we have a heap of effects/reactions that may become very difficult to track. Some of the status effects are just one-time applications that are individually applied by one move/passive/modifier, etc.. I feel like there is an easier way to just describe this as an effect of the move itself than to go about creating a whole new status effect for it that muddies how players understand combat."

He wants suggestions only, left open-ended, "so that our eventual agent can start strategizing for innovative ideas that can streamline our effects and make them player-readable".

## 3. Where to verify (all repo-relative)

- Status rows: `Docs/Specs/Combat/Data/Statuses.csv` (58 rows; "L" numbers below are CSV lines).
- Status ids: `Assets/Scripts/Combat/Runtime/Data/StatusId.cs` (65 ids).
- Matrix cells: `Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset`; recipient rules `Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs:110-161`.
- Resolution: `Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs` (36-154 resolution, 248 Seal gate, 271 Lock gate, 303-336 refresh, 511-526 Defueled).
- Status engine: `Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs` (240-290 end-step stage ticks and expiry, 528-560 apply gates); `BuffGate.cs`; next-move list `Assets/Scripts/Combat/Runtime/Data/StatusInstance.cs:155-161`.
- Consumers: `CombatResolver.cs`, `DamageCalculator.cs` (Amplified 158, Exploit Mark 163-171); debuff counting `Assets/Scripts/Combat/Runtime/Data/MoveResolveProfile.cs:749-775`; AI `Assets/Scripts/Combat/Runtime/AI/UtilityStatusAI.cs:92`.
- Moves and pools: `Docs/Specs/Combat/Data/Moves.csv` ("L" numbers are CSV lines), `SpeciesMovePools.csv`, `Modifiers.csv`; Candy list `Supabase/functions/_shared/known_pool.generated.ts`.
- `SE-Qn` and `RV2-OQn` tags are decisions Cronus recorded on 2026-10-27 in `Docs/Combat/COMBAT_ISSUES_MASTER.md` ("Decisions recorded 2026-10-27").
- Use `git grep` (rg is not installed). Do not run a recursive directory listing from the repo root. Ignore `.claude/worktrees/`.

## 4. Inventory

### 4.1 Inventory: chemistry reactions (19 live, 57 matrix cells)

Source of truth: `Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset` (cells), `Docs/Specs/Combat/Data/Statuses.csv` (rows; line = CSV line), `Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs` (resolution), `Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs:110-161` (recipient rules). Recipient: A = attacker (Beneficial/Hybrid), D = defender (Harmful). Pool reach = can a learn-pool body's damaging move of that type trigger it (all 13 non-Meme types have at least one pooled damaging move, so every cell is reachable in principle; thin types noted). Server counterpart: **none for any row** (combat resolves only in the Unity client; no status or chemistry logic in `backend/Chainbound.BattleService` or Supabase functions).

| # | Reaction (CSV line) | To | Effect in code | Producers (n: cells) | Pool reach | Duration / stacking | Flag | Text vs code | Class |
|---|---|---|---|---|---|---|---|---|---|
| X1 | Jammed (L10) | D | Accuracy -1 stage | 8: Gas>Node, Enc>Frozen, Enc>Bot, Frozen>Gas, Frozen>Bot, Frozen>Glitched, Compressed>Frozen, Bot>Glitched | yes | 2t; refresh, no stack | debuff OK | matches | (b) = Accuracy stage |
| X2 | Anchored (L16) | D | Next move must be single-target | 6 cells (Node/Block/Staked/Shard>Forked, Block>Shard, Frozen>Shard) + `isolation_tool` opcode `ApplyChemistryStatus` | yes (also isolation_tool on Crackett, Marrowhead) | Consumed, 3; not in `IsNextActionStatus` (`StatusInstance.cs:155-161`) | debuff OK | matches | (c) control |
| X3 | Drained (L3) | D | -1 AP at end of turn | 5: Gas>Bot, Enc>Gas, Bot>Node, Bot>Block, Bot>Staked | yes | 3t; refresh | debuff OK | end-step drain removes 0 AP from a spender (status economy doc) | (c) keep; absorbs MEV |
| X4 | Rugged (L4) | D | Escalating MaxHP DoT from 6.25% | 5: Burned>Gas/Frozen/Mined/Compressed/Shard | Burned only via cinder_burst (thin) | 3t; reapply refreshes without escalating (`ChemistryResolver.cs:303-336`) | debuff OK | matches | (c) DoT; near Kindled |
| X5 | Pumped (L2) | A | +1 AP at end of turn | 4: Node>Mined, Gas>Block, Mined>Gas, Compressed>Enc | Node only via hammer_sync (thin) | 3t; refresh | buff OK | matches | (c) keep; absorbs Yield |
| X6 | Dusted (L18) | D | Speed -3, Evasion -3 stages | 4: Node>Compressed, Mined>Frozen, Compressed>Block, Shard>Compressed | yes | 2t; refresh | debuff OK | matches | (b) = Speed/Eva stages |
| X7 | Shattered (L29) | D | Chip 8% current HP (cannot KO) + owned Def -1 | 4: Mined>Block, Shard>Enc, Shard>Mined, Shard>Glitched | yes | CSV says Instant/0; runtime adds a Duration-2 instance each trigger, so Def -1s **stack** | debuff OK | CSV duration wrong (known bug, being fixed separately) | (b) = chip + Def stage |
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

### 4.2 Inventory: general statuses (23 live with a producer)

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
| G16 | HODLed (L36) | Def +1 per end step, owned, reverts | 1: yield_spike L145 (applies 2) | yes (Hopoch) | CSV 3t vs move 2t; persistent peak is +1 (known bug, being fixed separately) | buff OK | peak mismatch | (a) = Def stage ramp |
| G17 | Shard Partition (L41) | Team Speed +1 | 1: shard_partition L178 | yes (Crackett) | 2t | buff OK | matches | (a) = Speed stage |
| G18 | Sear Field (L57) | Atk -1 | 1: sear_field L100 | Candy | 2t | debuff OK | matches | (a) = Atk stage |
| G19 | 51% Attacked (L37) | Speed -1 only | 1: majority_pressure L129 | Candy | 2t | debuff OK | **move text promises accuracy** (known bug, being fixed separately) | (a) = Speed stage |
| G20 | Bot Swarm (L40) | Atk -1, Def -1 | 1: bot_swarm L158 | Candy | 1t ("rest of this turn"; queue-miss risk, SE-Q8) | debuff OK | matches | (a) = two stages |
| G21 | FUD (L35) | Atk -1, Def -1, Speed -1 | 1: verification_lock L90 | Candy | 2t | debuff OK | "Broad stat pressure" is vague | (a) = three stages |
| G22 | Burned Tokens (L43) | Atk -1 **re-applied each end step then reverted**; Kindled damage heals applier | 1: deflation_mark L98 | Candy | 2t | **IsDebuff false** | ramp vs "owned Atk penalty" (known bug, being fixed separately) | (a) Atk stage + Kindled link |
| G23 | Recharging (L56) | Per-move recharge timer | 16 moves with RechargeTurns (e.g. ice_wall, ember_wall, blockade, barrier_wall, fox_feint, system_reset) | yes | engine timer | neither (correct: not a status to the player) | n/a | (c) system marker, not a keyword |

### 4.3 Inventory: dead or unreachable

| Group | Ids | Notes | Class |
|---|---|---|---|
| Deprecated legacy chemistry rows | Overclocked L5, Bridged L8, Firewalled L9, Halted L11, Crashed L12, Evasive L15, Narrowcast L19, LiquidityPump L22 | marked [Deprecated]; no matrix cell | (d) |
| Chemistry rows with no producer | Amplified L17 (live code `DamageCalculator.cs:158`), TypeCoating L23, HypedTypeCoating L24 (barred) | Amplified is in `IsNextActionStatus` | (d) |
| General rows with no producer | Rekt L32 (`CombatResolver.cs:1512`), Offline L33 (`StatusProcessor.cs:443`, `CombatResolver.cs:7843`), Overleveraged L39, Unsealed L53 (IsBuff true, display name lacks [Deprecated]; `CombatResolver.cs:7526`), Relay L54 (`CombatResolver.cs:7519`) | SE-Q7 decided deprecation 2026-10-27 | (d) |
| Produced but no body | Backlash[Type] L20 | 2 matrix cells fire it; nothing reads it | (d) |
| Enum-only ids (no CSV row) | DustStorm 207, BridgedOut 209, ForkedChain 210, CompressedData 211, MemeSurge 213, NodeRelay 218, Reinforced 121 (`Assets/Scripts/Combat/Runtime/Data/StatusId.cs`) | no producer, no row | (d) |

Not statuses but part of the same player load (effects that act on statuses): cleanse / strip / transfer / reflect moves and passives (cleanse, status_resistance, purge_protocol, recoil_strike, crystal_extraction, ore_restoration, error_correction, glitch_feedback, system_reset, hype_burst, chilling_retort, effect_relay, relay_packet, spite_counter, extend_protocol, stake_refund); status-count conditions (`DebuffCountAtLeast` on momentum_drill L128, script_loop L163, bug_payoff L171; `NoBuffs` on phantom_hack L96); 52 moves that already use plain `StageChanges`.

### 4.4 Totals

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
| **Projected player-facing named effects after folding** | **about 10-12 keywords** (15 class-(c) minus Recharging, merged into keyword families; see 5.1) |

## 5. Classification and starter seeds

The classes in the tables above are a first pass, not a decision. Seeds for you to challenge, extend or replace:

- **Seed 1. Keyword vocabulary of about 8-12** grouped buff / debuff / control / DoT (sketch in 5.1).
- **Seed 2. Move riders on stat stages.** One-shot statuses become "Atk -1 for 2 turns" style text on the card.
- **Seed 3. Reactions keep their names as headlines** but resolve into keywords or stages.
- **Seed 4. One duration and stacking rule** ("keywords last 2 end steps, refresh, never stack; stages stack to the cap").
- **Seed 5. Icons and tooltips**: one icon per keyword, arrows for stages, one "Primed" pip for next-move riders.
- **Seed 6. "Count debuffs"** for bug_payoff / script_loop / momentum_drill: keywords only, or each lowered stat counts as one.
- **Seed 7. Seal and Lock** with a smaller set: symmetric and stage-aware, or keyword-only with a printed caveat.
- **Seed 8. Cleanse/reflect moves** (cleanse, status_resistance, purge_protocol, error_correction, chilling_retort, spite_counter, effect_relay) need a target if statuses become stages.

### 5.1 Seed vocabulary sketch (12)

| Group | Keyword | Rule | Absorbs |
|---|---|---|---|
| Buff | Charged | +1 AP at end step | Pumped, Yield |
| Buff | Regen | Heal % MaxHP at end step | Drip (Siphoned as a variant or rider) |
| Buff | Sealed | Debuffs cannot be applied | Encrypted Seal |
| Debuff | Drained | -1 AP at end step | Drained, MEV Extracted (Thread Lock as a tier?) |
| Debuff | Exposed | Takes +15% damage | Exploit Mark |
| Debuff | Locked | Cannot gain buffs or raise stats | Cipher Lock |
| Debuff | Isolated | Allies cannot help it | Isolated |
| Control | Anchored | Next move must be single-target | Anchored |
| Control | Trapped | Cannot switch | Frozen Assets |
| Control | Glitched | May mis-act | Glitched Mind |
| DoT | Burn | % MaxHP at end step (escalating tier) | Kindled, Rugged, FOMO self-burn |
| DoT | Leak | Pay HP to act | Leaked |

Open: Cascade Failure, Thread Lock, Backlash, and whether Siphoned / Firewall stay named.

## 6. Constraints

- Suggestions only. Write no code and change no data files.
- Keep rarity v2 intact (eff/AP bands C 13-18.25, U 18.25-22, R 22-25.5, E 25.5-28.25, L 28.25-30.75, M 30.75-35) and the learn-pool rules (Mythic is hardest to learn; learn weights never favor a higher tier). If an idea would re-price a move, say so and name the band.
- Player readability first: a new player should name every icon on the board after one match.
- Keep chemistry's identity: type matchups must still feel distinct and crypto-flavored.
- Do not touch `Docs/GameTheory/`. Do not read `.env` files or keypairs.
- Status ids are referenced by the battle-service manifest; never propose renumbering. Retire or alias instead.
- The server has no status or chemistry engine yet; note what your model costs to port.
- Write CRLF line endings. Leave your file uncommitted. No commits, no pushes.
- Label everything as a proposal; do not record decisions on Cronus's behalf.

---

## PROMPT (paste-ready)

You are a combat design agent for Chainbound (Unity, repo root is the current directory; branch `sync/local-20261020` with uncommitted work). Read `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_HANDOFF.md` in full first; it is your only brief. Your job is to propose how to streamline status effects and chemistry reactions so players can read combat at a glance. Suggestions only.

1. **Verify the inventory.** Using `git grep` and the files in section 3, confirm or correct every row in section 4: effect, producers and count, pool reach, duration/stacking, buff/debuff flag, text-vs-code mismatch. List each correction with file and line.
2. **Propose 2-3 alternative streamlining models.** For example: (A) a fixed keyword vocabulary; (B) reactions mapped onto stat stages plus a minimal keyword set; (C) a rider system where effects live on the move card and only a handful of persistent states get icons. You may replace these with better ones. For each model give:
   - the full before/after mapping for all 41 player-facing effects and the 17 dead rows;
   - the player glossary it produces (names, one-line rules, durations);
   - migration impact (CSV rows, StatusId reservations, manifest and parity tests, AI scoring, sims, cleanse/reflect moves, Seal/Lock gates, debuff-count riders);
   - balance risks, naming which moves would leave their rarity band;
   - how it reads in the UI (icons, tooltips, combat text, move cards).
3. **Add innovative ideas beyond the seeds** in section 5 (for example: reaction combos, keyword tiers, telegraphing, colour language, tutorial hooks). Mark each as speculative or practical.
4. **Recommend one model** with reasoning and a phased rollout that keeps the game shippable at each step.
5. **List open questions** only Cronus can answer, each with a suggested default.

Deliverable: a new file `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V1.md`, CRLF, uncommitted. Change no other file. No code changes. Label everything as a proposal.
