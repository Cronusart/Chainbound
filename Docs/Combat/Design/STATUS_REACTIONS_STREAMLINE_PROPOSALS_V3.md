Superseded 2026-10-31: Signature is the only chemistry mode. The four pair overrides are removed. Legacy chemistry is gone. Prime and Surge stay off.
# STATUS_REACTIONS_STREAMLINE_PROPOSALS_V3

**Status: proposal with Cronus's decisions recorded (2026-10-29).** The decisions in §1 are Cronus's: D1-D9 from the V2 review and D10-D17 from the §11 round, both 2026-10-29. Everything else is still a proposal, mainly specs and implementation detail. No code or data was changed.

Builds on:
- [STATUS_REACTIONS_STREAMLINE_HANDOFF.md](STATUS_REACTIONS_STREAMLINE_HANDOFF.md) (brief and inventory)
- [STATUS_REACTIONS_STREAMLINE_V1.md](STATUS_REACTIONS_STREAMLINE_V1.md) (66 PASS inventory check, permanent-stage fold rejected)
- [STATUS_REACTIONS_STREAMLINE_PROPOSALS_V1.md](STATUS_REACTIONS_STREAMLINE_PROPOSALS_V1.md) (Directions A/B/C, target preview)
- [STATUS_REACTIONS_STREAMLINE_PROPOSALS_V2.md](STATUS_REACTIONS_STREAMLINE_PROPOSALS_V2.md) (runtime findings, Paths 1-3, Effects v2 invariants)

V2 stays the reference for the combat analysis: the HUD that draws no statuses, three stage lifetimes, three "one turn" clocks, gates, and the reference-game lessons. V3 does not repeat that analysis. It records the decisions, corrects six V2 points against the code, and turns the chosen path into specs that can be planned.

---

## 0. The plan in one paragraph

Ship the **Effects v2 display umbrella** first: chips, turn pips, the target preview, and one formatter, all from V2 Path 1 and Part 4. Then move chemistry to **one signature per type** (V2 Path 2) behind `chemistryOutputMode: Legacy / Signature`. Keep three exception rules:
- the wall-breaker cells into Block and Staked
- a new **Forked rule**: every weakness hit on Forked Anchors it
- Meme has no chemistry

The ailment slot and cash-in are **parked** for the future Combat Details screen. **Path 3** (Prime and Surge) stays on the roadmap as a harness-only experiment after Signature mode. Chemistry reactions follow one principle: **they help, they don't decide**. They last one turn or one use, so players win by re-applying good matchups, not by landing the first hit.

---

## 1. Decision log (Cronus, 2026-10-29)

| # | Question | Decision | What it means for the plan |
|---|---|---|---|
| D1 | Destination | Path 2 signatures are the goal. Path 1's display work and indicators ship first either way. | Phase order in §9 is fixed: display, then clock fixes, then Signature mode behind a flag. |
| D2 | Forked | Every weakness hit on Forked applies Anchored. Forked becomes a niche spread specialist whose moves should mostly target all enemies, so an Anchored hit feels disruptive. | New defender-keyed exception (§4.2). Forked move-pool buildout becomes a follow-up (§5.1). Forked's own signature needs a fix, because Splinter does nothing on moves that already spread (§5.1). |
| D3 | Ailment slot and cash-in | Leave out for now. Park in the bucket for the future Combat Details screens, opened with the **Y** button (PSG1) or the matching mobile HUD button. | No slot rule in Signature mode. Several effects can sit on one Chainling, as today. §7 lists the parked bucket. |
| D4 | Drained's body | Regen -1 for **1 turn**. Players should keep re-applying strong typed moves. A reaction should not feel decisive on the first hit, since advantage damage is already ×1.2. | Spec in §5.2. Cronus's reasoning becomes the general duration principle proposed in §5.6. |
| D5 | Gas | Keep Taxed (target's next move costs +1 AP). Rework `risk_marker`. | Spec and rework options in §5.3. |
| D6 | Glitched | Switch to Exposed. | Spec in §5.4. Corroded leaves chemistry. |
| D7 | Node | Yes: Node's reaction feeds the attacker's ally. | New recipient `AttackerAlly` (§5.5). |
| D8 | Path 3 | Keep on the roadmap for now. | Harness-only, after Signature mode. Revised mechanics in §8. |
| D9 | Manifest | Batch the phase 0/1 status-text edits into one manifest bump. | Manifest plan in §10. A second bump is unavoidable for Signature mode, and §10 explains why. |
| D10 | Forked signature | **Focus:** your next spread move also deals +15% to the foe you picked. | Keeps the `Splinter` id with a new body (§5.1). |
| D11 | Duration rule | One rule for the whole chart: **chemistry lasts one turn or one use; Burn and Regen tick twice.** | §5.6 is now the rule. Jammed, Slowed, Exposed, Isolated and the Shattered Def drop go to 1 turn. |
| D12 | Burn re-hit | A re-hit refreshes the 2 ticks and steps to tier II (12%), capped there. | §4.1 Burned row and §5.6. |
| D13 | `mev_extract` | Same regen-cut body for its own 2 turns, re-priced. | A buff (guaranteed -2 AP). Pricer check against Rare 22-25.5 (§5.2). |
| D14 | `risk_marker` | Option A: both foes' next moves cost +1 AP. | AllEnemies. Re-price in the Rare band, or raise to 2 AP (§5.3). |
| D15 | Surcharge rule | **Keep today's `Math.Max`.** One field, highest value wins. Discount gets its own field. | §5.3: being Taxed absorbs your own drawback (accepted), and no surcharge split. |
| D16 | Forked pool timing | Build the spread pool with Signature mode (phase 3b). | §5.1 and §9. |
| D17 | Minefolk | Flag for the next species-balance pass. No change in this streamline. | §4.5. |

---

## 2. Corrections to V2 (verified against the code)

These change V2's Path 2 as written. They are already folded into §4 and §5.

1. **V2's Path 2 deleted the cleanest role counter in the chart.** All 4 of Forked's weaknesses apply Anchored today: Node→Forked, Block→Forked, Staked→Forked and Shard→Forked (`TypeChemistryMatrix.asset`, decoded). V2 kept only Block's. D2 fixes this with the Forked rule.
2. **Cash-in had nothing to pay for half the slot.** Isolated, Exposed and Glitched have no per-turn tick. The slot is also a nerf to focus fire compared with today, where Burn and Drained can coexist. This is moot while D3 parks the slot. If the slot comes back, the sim baseline is "today: effects coexist", not "fizzle".
3. **Taxed overlaps four existing moves, and surcharges don't stack.** `UtilityEffectExecutor.cs:827` sets `nextMoveApSurcharge = Math.Max(current, amount)`. So:
   - `risk_marker` (Rare, 1 AP, payload is only the surcharge) does nothing on a target Gas already Taxed.
   - The surcharge half of `verification_lock` and `glitch_feedback` (both Epic) is wasted the same way.
   - `volatile_shot`'s self-drawback (Uncommon, 4 AP, `Self` surcharge) is absorbed if the user was already Taxed.
   - Compressed's Discount cannot share this field while it takes the maximum.

   See §5.3.
4. **Path 3's family glyphs don't exist per type.**
   - `ChemistryStatusRules.GetFamily` maps statuses, not types: Burned's cells already span Volatility (Rugged) and Latency (Isolated).
   - `IsCoreFamily` covers Liquidity..Contagion, which includes Cleanse, so there are 8 core families, not 7.
   - Under Signature mode, Exposed (Exploit Mark), Taxed and Discount have no family.

   §8 uses the attacker's **type icon** as the marker instead.
5. **Manifest scope is not what V2 assumed** (`AuthoritativeGameplayManifestExporter.cs` 158-173, 416-424, 672-678).
   - The matrix is **not** in the manifest.
   - Status rows are, including `displayName`, `effectSummary`, `defaultDuration`, `statusClass`, `isBuff`, `isDebuff` and `endOfTurnApChange`.
   - Move rows are, including `statusEffects` and `utilityEffects`. Move `Description` is not.

   So matrix edits never force a bump. Status text, status durations, Drained's new body, new status ids and the `risk_marker` payload all do. See §10.
6. **Units and counts.**
   - V2's Invariant 3 measures in "enemy actions or end steps". V3 uses exactly two units: **turns** for timed effects and **next action** for one-use effects (§3).
   - V2 estimated about 30 changed cells. Exact counts under the decided chart are in §4.4: 30 change output, 14 kept, 13 keep their id but get a new body.
   - Glitched is the only type whose signature (Exposed) is not its current majority reaction (Corroded, 3 of 4 cells). D6 accepts that.

V2 findings that held up, re-checked for this pass:
- `HudCardView.BindChainling` draws only the wall chip (`HudCardView.cs:305`). No UI class draws the status list.
- `IsNextActionStatus` is Staggered, Surging, Splinter, Amplified and DamageIntercept only (`StatusInstance.cs:155-161`).
- `IsTurnStartPendingStatus` is FrozenAssets and ThreadLock (`CombatResolver.cs:4310`).
- `ResetChemistrySwapState` clears only Cascade Failure and Cipher Lock (`CombatResolver.cs:7098`).
- `ChemistryRecipient` is Defender = 0 and Attacker = 1 only.
- `UtilityStatusAI` adds +15 per utility status and +20 per damaging-move status.
- Block and Staked each have 3 wins and 5 weaknesses.

---

## 3. Effects v2 umbrella (phases 0-2, unchanged in intent from V2)

V2 Part 4 stands. The display slice changes no gameplay. Summary, with the V3 unit fix:

**Four chip types are the whole HUD row** (`HudCardView`'s `StatusIconRow`, built the way `CombatWallPopupLabelUtility.FormatHolderChip` is built):

| Chip | Color | Examples |
|---|---|---|
| Shield | Cyan | `WALL 50% · 2 hits`, `FIREWALL 30%`, `GUARDING` |
| Primed (next action) | Amber when it's yours, red when it's on a foe | `PRIMED +25%`, `SPREAD`, `ANCHORED`, `TAXED +1 AP`, `DISCOUNT -1 AP` |
| Stat | Blue up, orange down | `ATK ▼1 · 1T`, `SPD ▼2 · 1T`, `DEF ▲2 · 2T` |
| Keyword | Red ailment, green boon, gold gate, blue AP | Burn, Drained, Exposed, Charged, Regen, Isolated, Trapped, Glitched, Sealed, Locked |

**Two clocks, and only two (V3 fix to Invariant 3):**
- **Turns.** A timed effect prints `N turns`. It always lasts through the rest of the turn it lands in, then through N more end steps. Applying it after the target has already acted no longer loses it (the `Bot Swarm` queue miss).
- **Next action.** A one-use effect lasts until the holder's next eligible action uses it. If unused, it expires at the end of the holder's next turn. `Broadcast` and `Anchored` join `IsNextActionStatus` so their padded catalog durations stop being the clock.
- `Recharging` stays a timer on the move button, not a keyword.

**Target preview.** A read-only `ChemistryResolver` evaluation that returns relation, factor, output and chip text. It is shown on the hovered foe while a damaging move is selected, and the AI uses the same call.
- It must show the exception rules: a cracked-shield mark for wall-breakers, and an anchor mark for the Forked rule.
- It must show "already Taxed" (no effect) when a surcharge would be absorbed.

**Float text.** Crypto headline, then the plain rule: `Drained! Next turn +1 AP instead of +2.` One formatter builds the chip, float, log, card text and the future details screen, so the 8 text-versus-code mismatches cannot come back.

**Gates and cleanse** (V2 Invariant 4, unchanged):
- Locked blocks buffs and positive stages.
- Sealed blocks harmful statuses. Stat drops still get through until a later patch, which re-prices `proof_shield` (Uncommon band 18.25-22).
- Debuff-count conditions (`script_loop`, `momentum_drill`, `bug_payoff`) keep counting harmful statuses only, until timed stages replace the old stat-bundle status ids.

**Note on the `Defueled` hole (V2 Phase 2).** Under Signature mode, Defueled leaves chemistry entirely (§4.5). The fix that makes Defueled revert owned stages only matters for Legacy mode. Proposal: keep it as a small patch only if Legacy stays the default for more than one release. Otherwise skip it and pin the hole with a test.

---

## 4. The Signature chart (decided shape)

### 4.1 Signatures

Recipient rule unchanged: good effects go to the attacker's side (D7 widens "attacker" to "attacker's side" for Node only). Harmful effects go to the defender. Durations follow the §5.6 rule (D11).

| Type | Float headline | Signature | Recipient | Duration | Source |
|---|---|---|---|---|---|
| Node | "Synced!" | Charged: +1 AP at the next end step | Attacker's ally (attacker if no living ally) | Once | D7 |
| Gas | "Gas Spike!" | Taxed: next move costs +1 AP | Defender | Next action | D5 |
| Block | "Anchored!" | Next damaging move hits one target only | Defender | Next action | V2 |
| Encrypted | "Jammed!" | Accuracy -1 | Defender | 1 turn (today 2) | V2, D11 |
| Burned | "Rugged!" | Burn: 6% max HP per end step; re-hit refreshes and steps to tier II (12%), capped there | Defender | 2 ticks | V2, D11, D12 |
| Frozen | "Frozen!" | Speed -2 (Slowed) | Defender | 1 turn (today 2) | V2, D11 |
| Forked | "Focus!" | Focus: your next spread move also deals +15% to the foe you picked (`Splinter` id, new body) | Attacker | Next action | D10 |
| Mined | "Block Reward!" | Charged: +1 AP at the next end step | Attacker | Once | V2 |
| Staked | "Drip!" | Regen: heal 6% max HP per end step | Attacker | 2 ticks | V2, D11 |
| Compressed | "Compressed!" | Discount: next move costs 1 AP less (minimum 0, not on recharge moves) | Attacker | Next action | V2 |
| Bot | "Drained!" | Next turn's AP regen is +1 instead of +2 | Defender | 1 turn | D4 |
| Glitched | "Exploited!" | Exposed: +15% damage taken from any attacker | Defender | 1 turn | D6, D11 |
| Shard | "Shattered!" | 8% current HP chip (cannot KO) and Def -1. Refreshes, never stacks | Defender | 1 turn for the Def drop | V2, R05 fix, D11 |
| Meme | — | No chemistry | — | — | — |

### 4.2 Exception rules (the only cells that don't follow the attacker's signature)

1. **Forked rule (D2).** Any advantage hit on Forked applies **Anchored**, whatever the attacker's type. Preview shows an anchor mark. This is a defender-side rule: "Forked's weakness is being pinned." It covers 4 cells.
2. **Wall-breakers (V2, unchanged list).** 4 cells:
   - Gas→Staked: Isolated
   - Burned→Staked: Isolated
   - Mined→Block: Shattered (with the no-stack fix)
   - Glitched→Block: Cascade Failure, until a passive owns that burst

   Preview shows a cracked-shield mark.
3. **Meme.** No chemistry in either direction.

Order of precedence if two rules ever overlap: Forked rule, then wall-breaker, then signature. No cell overlaps today, because no wall-breaker targets Forked.

### 4.3 What a player has to learn

- 13 one-line signatures, printed on each type badge.
- 2 exception sentences: "Hitting Forked's weakness pins it" and "Some types crack walls (Block, Staked)."
- The preview prints the result anyway, so nobody has to trust memory on the 8 exception cells.

### 4.4 Full 57-cell diff (Legacy → Signature)

Decoded from `Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset`. Recipient: A = attacker, D = defender.

- **Kept:** same status id and same body.
- **Same id, new body:** the id stays, but the effect changes (Rugged loses escalation and becomes Burn; Pumped becomes one-shot Charged; Drained becomes the regen cut; Shattered stops stacking; Drip becomes the 2-tick Regen).

| Attacker | Defender | Legacy | Signature | Rule | Class |
|---|---|---|---|---|---|
| Node | Frozen | Defueled (A) | Charged → ally | signature | changed |
| Node | Forked | Anchored (D) | Anchored | Forked rule | kept |
| Node | Mined | Pumped (A) | Charged → ally | signature | changed (recipient) |
| Node | Compressed | Dusted (D) | Charged → ally | signature | changed |
| Gas | Node | Jammed (D) | Taxed | signature | changed |
| Gas | Block | Pumped (A) | Taxed | signature | changed |
| Gas | Staked | Isolated (D) | Isolated | wall-breaker | kept |
| Gas | Bot | Drained (D) | Taxed | signature | changed |
| Block | Burned | Firewall (A) | Anchored | signature | changed |
| Block | Forked | Anchored (D) | Anchored | Forked rule | kept |
| Block | Shard | Anchored (D) | Anchored | signature | kept |
| Encrypted | Gas | Drained (D) | Jammed | signature | changed |
| Encrypted | Burned | Defueled (A) | Jammed | signature | changed |
| Encrypted | Frozen | Jammed (D) | Jammed | signature | kept |
| Encrypted | Bot | Jammed (D) | Jammed | signature | kept |
| Burned | Gas | Rugged (D) | Burn | signature | same id, new body |
| Burned | Frozen | Rugged (D) | Burn | signature | same id, new body |
| Burned | Mined | Rugged (D) | Burn | signature | same id, new body |
| Burned | Staked | Isolated (D) | Isolated | wall-breaker | kept |
| Burned | Compressed | Rugged (D) | Burn | signature | same id, new body |
| Burned | Bot | Backlash (D) | Burn | signature | changed |
| Burned | Shard | Rugged (D) | Burn | signature | same id, new body |
| Frozen | Gas | Jammed (D) | Slowed | signature | changed |
| Frozen | Staked | Slowed (D) | Slowed | signature | kept |
| Frozen | Bot | Jammed (D) | Slowed | signature | changed |
| Frozen | Glitched | Jammed (D) | Slowed | signature | changed |
| Frozen | Shard | Anchored (D) | Slowed | signature | changed |
| Forked | Burned | Defueled (A) | Focus (Splinter id) | signature | changed |
| Forked | Mined | Splinter (A) | Focus (Splinter id) | signature | kept |
| Forked | Bot | Splinter (A) | Focus (Splinter id) | signature | kept |
| Forked | Glitched | Leaked (D) | Focus (Splinter id) | signature | changed |
| Mined | Gas | Pumped (A) | Charged | signature | same id, new body |
| Mined | Block | Shattered (D) | Shattered | wall-breaker | kept |
| Mined | Encrypted | FOMO (A) | Charged | signature | changed |
| Mined | Frozen | Dusted (D) | Charged | signature | changed |
| Mined | Staked | FOMO (A) | Charged | signature | changed |
| Staked | Forked | Anchored (D) | Anchored | Forked rule | kept |
| Staked | Compressed | Drip (A) | Regen | signature | same id, new body |
| Staked | Shard | Siphoned (A) | Regen | signature | changed |
| Compressed | Block | Dusted (D) | Discount | signature | changed |
| Compressed | Encrypted | Pumped (A) | Discount | signature | changed |
| Compressed | Frozen | Jammed (D) | Discount | signature | changed |
| Bot | Node | Drained (D) | Drained | signature | same id, new body |
| Bot | Block | Drained (D) | Drained | signature | same id, new body |
| Bot | Mined | Backlash (D) | Drained | signature | changed |
| Bot | Staked | Drained (D) | Drained | signature | same id, new body |
| Bot | Glitched | Jammed (D) | Drained | signature | changed |
| Glitched | Node | Corroded (D) | Exposed | signature | changed |
| Glitched | Block | Cascade Failure (D) | Cascade Failure | wall-breaker | kept |
| Glitched | Encrypted | Corroded (D) | Exposed | signature | changed |
| Glitched | Burned | Corroded (D) | Exposed | signature | changed |
| Shard | Node | Leaked (D) | Shattered | signature | changed |
| Shard | Encrypted | Shattered (D) | Shattered | signature | same id, new body |
| Shard | Forked | Anchored (D) | Anchored | Forked rule | kept |
| Shard | Mined | Shattered (D) | Shattered | signature | same id, new body |
| Shard | Compressed | Dusted (D) | Shattered | signature | changed |
| Shard | Glitched | Shattered (D) | Shattered | signature | same id, new body |

**Totals: 30 changed, 14 kept, 13 same id with a new body (57).** No cell changes position or damage factor. Mined→Block counts as "kept" but also picks up Shattered's no-stack fix.

### 4.5 Statuses that leave chemistry in Signature mode

None of these has a move or modifier producer today (`Moves.csv` and `Modifiers.csv` searched). Under Signature mode they become producerless. Their ids stay reserved and their rows get `[Deprecated]` **in Signature mode only**, so Legacy mode still works during the A/B. Never renumber.

| Status | Legacy cells | Note |
|---|---|---|
| Dusted | 4 | Stage-bundle costume. Its job moves to Shattered's Def drop. |
| Defueled | 3 | Chemistry cleanse leaves the chart. Makes the Defueled-hole fix Legacy-only (§3). |
| Corroded | 3 | Replaced by Exposed (D6). |
| FOMO | 2 | Minefolk's design note says its stat spread gives FOMO's melee stage "a stat to spend". Flagged for the next species-balance pass (D17). |
| Leaked | 2 | V2 Q8 default: retire Leak unless a move adopts it. Nothing does today. |
| Backlash | 2 | Already had no body. Retired. |
| Siphoned | 1 | Folds into the Regen icon. |
| Firewall (chemistry cell) | 1 | Firewall stays as a move-produced shield chip. Only the Block→Burned cell changes. |

---

## 5. Specs for the decided items

### 5.1 Forked: spread specialist, and the Anchored rule (D2)

**Cronus's intent.** Forked is a niche type for spread-damage playstyles. A Forked Chainling's goal is always to spread damage across both enemies effectively. Most, if not all, of its moves should target all enemies, so an Anchored hit is real disruption.

**What the engine does today** (`CombatResolver.cs` around 2119-2148):
- Anchored is **consumed by the next damaging move even when that move was single-target**. Today Forkrook can shrug off Anchored by spending a cheap single-target move: `chain_fork` (Common, 2 AP) or `rapid_strike` (Rare, 1 AP). The Forked rule only feels disruptive once the pool is mostly spread moves. That's Cronus's stated direction, so the rule and the pool buildout belong together.
- Anchored on a spread move picks the chosen defender, or the first living foe. The Anchored move still pays its full AP cost.
- Splinter (the current Forked signature) makes the next damaging move hit all foes, and it is **consumed even if the move already targets all enemies**. On a spread-first Forked Chainling, its own signature does nothing.

**Today's Forked footprint.** Forkrook is the only Forked species.
- Its pool: `fork_split` (Legendary, AllEnemies, 4 AP), `baseline_volley` (typeless Common, AllEnemies), `baseline_shot` (typeless, single), `chain_fork` (Common, single) and `rapid_strike` (Rare, single).
- Across all Forked-type damaging moves, 1 of 4 targets all enemies.

**Proposals:**
1. **Forked rule ships with Signature mode.** All 4 Forked-weakness cells already apply Anchored, so there's no matrix change, only a preview mark and a badge sentence.
2. **Rework the Forked signature** so it pays off spread moves instead of turning single-target moves into spread. Options that were considered:
   - **(a) Focus:** your next spread move also deals +15% to the foe you picked. This keeps Splinter's existing "+15% to one foe" half and drops the spread half.
   - **(b) Momentum:** your next spread move costs 1 AP less. This overlaps Compressed's Discount, so it's not recommended.
   - **(c) Keep Splinter as written:** it helps off-type single-target moves only. Weak.

   **Decided (D10): (a) Focus.** Keep the `Splinter` id with a new body. Engine change: while Focus is held, a spread damaging move adds +15% on the chosen defender and consumes Focus. Focus no longer turns single-target moves into spread.
3. **Forked pool buildout ships with Signature mode as phase 3b (D16)**, run through the `chainbound-combat-move-design` workflow: more Forked-type AllEnemies damaging moves at each rarity, priced inside rarity v2 bands. Spread moves already pay a spread tax in power, so check eff/AP per target hit as well as total.
4. **Counterplay check.** Anchored becomes Forked's hard counter, and every Forked weakness type delivers it. Sim Forkrook into Node, Block, Staked and Shard with a spread-heavy pool before Signature mode turns on by default.

### 5.2 Drained: regen -1 for 1 turn (D4)

**Body.**
- At the start of the holder's next turn, AP regen is +1 instead of +2 (`StatusProcessor.ProcessStartOfTurn`, `apPerTurn`). Then it expires.
- It does not stack. A re-hit before that turn start does nothing extra. A re-hit on the next turn sets it up again for the turn after.
- The end-of-turn AP drain (`EoTAPChange -1`) is removed from the chemistry row. Chip: `Drained · next regen +1`.

**Why it reads well.** The effect shows on the AP pips at turn start, where the player is already looking. Keeping it up means landing Bot hits every turn, which is the re-application loop Cronus wants.

**Engine.** One branch in start-of-turn regen. No new state beyond the status instance. With the §3 clock, "1 turn" applied on turn N affects turn N+1's regen even if the Bot attacker was slower.

**`mev_extract` (Rare, 2 AP, `MEVExtracted:2`)** is a chosen move, not a free reaction. **Decided (D13):** it uses the same regen-cut body for its own 2 turns. A paid move should outlast a reaction. That is a **power change**: today a target that spends its bank loses about 0 AP to end-of-turn drain (`STATUS_ECONOMY` VAL-02/03), and the new body guarantees -2 over 2 turns. Run the pricer (Rare band 22-25.5) in the same patch.

**Gas + Bot together.** A target that is Drained and Taxed regens +1 and pays +1 on its next move, so a 2 AP move needs 3 AP. This is the AP-denial pair to watch in the sim. The 1-turn duration keeps it from becoming a lock without constant re-application.

### 5.3 Taxed, and the `risk_marker` rework (D5)

**Taxed** is the keyword for every "next move costs +1 AP" effect: the Gas signature, `risk_marker`, `verification_lock` and `glitch_feedback`. One chip, `TAXED +1 AP`, red, held until the holder's next action.

**Surcharge field semantics (decided, D15): keep today's `Math.Max`.**
- One `nextMoveApSurcharge` field. The highest value wins, whether it comes from a foe's Tax or your own drawback. Taxes never stack, so the anti-lock guard stays.
- Accepted consequence: a Taxed Chainling that uses `volatile_shot` (or rolls `voltage_rush`'s 25%) pays +1 in total, not +2, so the Tax absorbs the drawback.
- Accepted consequence: `risk_marker`, `verification_lock` or `glitch_feedback` add no Tax to a foe Gas already Taxed. Under D14, `risk_marker` still taxes the other foe.
- **Discount (Compressed) gets its own field:** `cost = base + nextMoveApSurcharge - discount`, floor 0, never on recharge moves. The two existing clamp sites (`CombatActionEligibilityService.cs:356`, `CombatResolver.cs:1860`) read both fields. Taxed and Discount on the same Chainling cancel to the base cost.
- The preview shows "already Taxed" when a new Tax would add nothing.

**`risk_marker` rework.** Today: Rare, 1 AP, StatusUtility, SingleEnemy, `NextMoveAPSurcharge:1`, "The target's next move costs +1 AP." Once Gas taxes on every weakness hit, a Gas team gets this for free. It does nothing on a target that is already Taxed. Options:

| Option | New text | Why | Risk |
|---|---|---|---|
| **A. Tax both foes (recommended)** | "Both foes' next moves cost +1 AP." Targeting AllEnemies. | Distinct from Gas, which taxes only the Chainling it hit. Reads as a doubles tempo play. Still one keyword. | Worth more than today, since it hits two targets. Re-price inside Rare 22-25.5, or raise to 2 AP. |
| B. Tax that lasts | "The target is Taxed for its next 2 moves." | Survives a Gas re-tax, so the move keeps value on Gas teams. | Two-move tax plus Bot drain nears a lock. Needs the sim. |
| C. Heavy tax | "The target's next move costs +2 AP." | Beats Gas's +1 under the max rule. | Shuts off 4 AP heavies for a turn on a 1 AP move. Highest swing. |

**Decided (D14): A.** `verification_lock` and `glitch_feedback` keep their surcharge riders unchanged. Their main payloads (FUD, Cleanse) carry them, and the preview tells the player when the Tax half adds nothing.

### 5.4 Glitched → Exposed (D6)

**Body.** Reuse the Exploit Mark damage path (`DamageCalculator.cs:161-170`, incoming ×1.15, no ally check).
- Card and chip text says "from any attacker". The current Exploit Mark text says "allies", which is one of the 8 text bugs.
- Chemistry Exposed and `exploit_window`'s Exploit Mark are **one effect**. Applying either refreshes the duration and never stacks past ×1.15. If the engine needs a separate chemistry id to keep `ChemistryOnly` versus `General` for Seal and logs, add an alias id with the same body. Pick a free number at implementation time and never renumber.

**Duration.** 1 turn from chemistry (D11). `exploit_window` keeps its paid 2 turns.

**Glitched→Block** stays Cascade Failure (wall-breaker) until a passive owns that burst. If that happens, the cell becomes Exposed in the same pass.

**Risk.** ×1.15 on every damage source for a turn, in a fight that lasts about 2.5 turns, is a real burst lever. Glitched applies Exposed on 3 cells (Node, Encrypted, Burned). Watch the turn-1-2 KO rate with Glitched leads.

### 5.5 Node → attacker's ally (D7)

**Engine.**
- Append `ChemistryRecipient.AttackerAlly = 2`. Don't renumber 0 and 1.
- `IsRecipientValid` accepts `AttackerAlly` for beneficial outputs only.
- At resolve time, pick the attacker's living active ally. If there is none, fall back to the attacker.
- Locked (Cipher Lock) and `BuffGate` check the Chainling that receives the effect, not the attacker.

**Body.** Charged: +1 AP at the next end step, once. It reuses Pumped's id with a 1-tick body. Mined's signature is the same Charged, but on the attacker.

**Read.** Float on the ally card: `Synced! +1 AP from {Node}`. The preview on Node's target line shows `→ ally +1 AP`.

**Watch.** Node feeding a 4 AP heavy a turn early, for example Validape's Hammer Sync. Node has 3 Charged cells (Node→Forked follows the Forked rule).

### 5.6 Duration rule for chemistry (decided: D4, D11, D12)

Cronus's reasoning for D4, extended to the whole chart by D11: chemistry should help, not decide. Advantage damage is already ×1.2. The rule, one sentence on the glossary page:

> **Chemistry lasts one turn or one use. Burn and Regen tick twice.**

| Effect | Today | Signature mode | Why |
|---|---|---|---|
| Drained | 3 turns, end-of-turn drain | 1 turn, regen cut | **D4** |
| Exposed | (Exploit Mark 2) | 1 turn | Burst lever. Re-apply to keep it. |
| Jammed | 2 turns | 1 turn | Same principle |
| Slowed | 2 turns | 1 turn | Speed control for the next turn's order, which is where it matters |
| Shattered Def drop | 2 turns, stacking | 1 turn, refresh, no stack | R05 fix plus principle |
| Taxed, Anchored, Discount, Focus | Consumed | Next action | Already one use |
| Charged | Pumped 3 ticks | Once | One use |
| Burn | Rugged 3 turns, escalating | 2 ticks at 6%. Re-hit refreshes and steps to tier II (12%), capped there (D12) | One 6% tick is about 7 HP at median HP, too small to read |
| Regen | Drip 3 turns | 2 ticks at 6% | Same reason as Burn |
| Isolated (wall-breaker) | Catalog value | 1 turn | Same principle |
| Cascade Failure | 3-pip counter | Unchanged | Its own counter rule. Swap still clears it. |

Moves and passives that apply these keywords keep the durations on their own rows. Only the chemistry outputs change.

---

## 6. How players read it (decided chart)

**Casual.**
- Hitting a weakness does what the type badge says: "Bot drains. Frozen slows. Gas taxes."
- The effect shows on the foe's card as a chip with one pip and is gone next turn unless you hit again.
- The preview prints `advantage · Drained` before AP is spent.
- Two exception sentences cover the rest: Forked gets pinned, walls get cracked.

**Competitive.**
- Team building is "which two signatures do we bring," plus coverage into Block, Staked and Forked.
- One-turn effects make **re-application and speed order** the skill: a Frozen lead slows the foe before the ally's Bot hit drains next turn's regen. A Node partner feeds the heavy hitter.
- Forked teams play around Anchored with swap timing, and Forked's opponents plan which weakness hitter lands first.
- Gas + Bot is the AP-denial pair, and it only holds if you keep hitting.

---

## 7. Parked: Combat Details screen bucket (D3)

Cronus plans detail screens opened with **Y** (PSG1) or the matching mobile HUD button, which temporarily show in-depth combat information. These items are parked there. They aren't rejected, and none blocks phases 0-3:

| Item | Origin | Why it fits the details screen |
|---|---|---|
| Ailment slot and cash-in rule | V2 Path 2, D3 | Revisit once chips are live and playtests show whether the card is still cluttered |
| Full 57-cell matrix view (Legacy or Signature) | V1 / V2 | Reference for competitive players. The card relies on the preview. |
| Tooltip variants: Burn tier, Regen source, Taxed sources | V2 Path 1 | The card shows the keyword, the details screen shows where it came from |
| Turn order and speed after stage changes | New | Makes Slowed and Frozen leads readable |
| Effect history per Chainling (what landed, what was blocked by Seal or Lock, what expired) | V2 float rules | Replaces "did that do anything?" questions |
| Path 3 prime state, if prototyped | §8 | One more line per Chainling |

The details screen uses the same formatter as the chips. For layout and input, use the `unity-mobile-psg1-ui` skill when that work starts.

---

## 8. Path 3 on the roadmap (D8, revised)

Harness-only, in `Combat2_TestHarness` behind `enableChainMarks`, and only after Signature mode is in. V2 mechanics, with three V3 changes:

1. **The marker is the attacker's type icon,** not a family glyph (correction 4). An advantage hit stamps the defender with the attacker's type icon. No new art set and no family mapping.
2. **One payoff to test first: +1 AP to the hitter that sets it off,** for every type. It's tempo, not burst, so it fits the help-not-decide principle. Damage and wall-strip payoffs are later harness toggles.
3. **Same lifetime as the rest of chemistry:** the mark lasts 1 turn (§3 clock) and swapping out clears it.

Trigger, from V2: a damaging, non-resisted hit from a different Chainling of a different type, against a marked foe, consumes the mark. Once per target per turn.

Gate to keep it past the harness: the turn-1-2 KO rate does not rise, the AI can sequence the combo, and Cronus playtests it.

---

## 9. Phased rollout (updated)

| Phase | What ships | Gameplay | Manifest | Gate before the next phase |
|---|---|---|---|---|
| 0. Truth | Card and status text matches code for rows R02-R05 don't own. Backlash cells: advantage, no status. `[Deprecated]` on producerless display names. | None | **Bump 1** (batched with phase 1, D9) | Test: every stat named in a description exists on the payload |
| 1. Display umbrella | One formatter, four chip types, turn pips, `GetCompactBehavior` for every live status, `HudCardView` draws the row, **target preview** with exception marks | None | **Bump 1** | A new player can name every chip after one match |
| 2. One clock | §3 clocks: hold through the turn it lands, `Broadcast`/`Anchored` join `IsNextActionStatus`. Defueled fix only if Legacy stays default (§3) | Small buffs (queue-miss fixes) | Bump 2 if catalog durations or classes change. Batch it with phase 3 if both are ready together. | 2v2 mirrors for `bot_swarm`, `thread_lock`, `lock_assets`, `broadcast` stay inside 0.42-0.58, or the band change is accepted on purpose |
| 3. Signature mode, flagged | `chemistryOutputMode: Signature` in the harness. §4 chart, §5 bodies, `AttackerAlly`, Discount field, Focus body, `risk_marker` rework (D14), §5.6 durations. Default-on once the sweep passes. | Yes | **Bump 2:** new status rows (Taxed, Discount, any Exposed alias), changed rows (Drained, Rugged, Pumped, Shattered, Drip, Jammed, Slowed), `risk_marker` and `mev_extract` payloads | Per-type Legacy vs Signature sweep. Watch Forked (with a spread pool), Gas+Bot, Glitched, Frozen, Compressed, Shard and Burned |
| 3b. Forked pool buildout | New and repriced Forked spread moves (§5.1) | Yes | Part of bump 2 (D16) | Rarity v2 bands. Forked into its 4 weaknesses |
| 4. Path 3, harness only | §8 | Harness only | None (harness flag) | KO rate, AI, playtest |
| 5. Server | Port what shipped, if PvP is unparked | — | Parity tests by status id | Ids never renumbered |

---

## 10. Manifest plan (D9)

What the hash covers (correction 5): status rows (text, class, duration, flags, end-of-turn AP and damage) and move rows (status effects, utility effects, targeting, cost). The chemistry matrix and move descriptions are not covered.

- **Bump 1 = phases 0 + 1.** All status `displayName`/`effectSummary` edits and `[Deprecated]` markers in one batch. Phase 1's chips read their text from the formatter, so they don't need extra status-row edits. Keep crypto display names on the floats: changing a `displayName` is optional, not required.
- **Bump 2 = phase 3 (plus phase 2 if it's ready).** Signature mode adds and changes status rows and move payloads, so it needs a bump. The matrix edit itself does not. Because the flag defaults to Legacy until the sweep passes, the new rows can ship in bump 2 before the default flips. Flipping the default is a config change, not another bump.
- **Each bump, per the battle-service rollout notes:**
  1. Export the manifest.
  2. Deploy the Cloud Run revision from a staged context.
  3. Move traffic to it explicitly. A deploy alone gets 0% traffic.
  4. Confirm `/health/ready` reports the same `manifestHash` as `AuthoritativeCombatServiceConfig.asset`. `BattleSessionManager` rejects any mismatch.
- **The matrix isn't hashed.** That's convenient for the A/B, but the server can't check which chart a client used. Fine while combat resolves on the client and PvP is parked. Note it for phase 5.

---

## 11. Questions resolved (2026-10-29)

All eight V3 questions were answered. They are logged as D10-D17 in §1.

| # | Question | Answer |
|---|---|---|
| D10 | Forked signature body | Focus (+15% to the picked foe on your next spread move) |
| D11 | Duration rule | Whole chart: one turn or one use; Burn and Regen tick twice |
| D12 | Burn re-hit | Refresh and step to tier II (12%), capped |
| D13 | `mev_extract` | Regen cut for 2 turns, re-priced |
| D14 | `risk_marker` | Option A, tax both foes |
| D15 | Surcharge rule | Keep `Math.Max`; Discount gets its own field |
| D16 | Forked pool | Ships with Signature mode (3b) |
| D17 | Minefolk | Flag for the species-balance pass |

**Still open (implementation detail, not design):**
- Whether `risk_marker` stays 1 AP after the pricer run, or moves to 2 AP to stay inside Rare 22-25.5.
- Whether chemistry Exposed needs its own alias id, or can reuse Exploit Mark's id without breaking Seal and log origin checks (§5.4).
- Whether phase 2 lands in bump 2 with phase 3, or needs a bump of its own (§10).

---

## 12. Verification notes

- The 57-cell diff (§4.4) was decoded from `TypeChemistryMatrix.asset` using `ChainlingType` and `StatusId` enum values, with a throwaway script in the session scratchpad. Re-run a diff before any asset edit.
- Producer search (§4.5): `Moves.csv` and `Modifiers.csv` substring search for each status name. Passives authored on species assets were only spot-checked (Minefolk's design note).
- Engine references re-read this pass:
  - `HudCardView.cs:282-307`
  - `StatusInstance.cs:155-161`
  - `CombatResolver.cs` 2119-2148, 3318-3330, 4310 and 7098
  - `UtilityEffectExecutor.cs:827`
  - `CombatActionEligibilityService.cs:356`
  - `TypeChemistryMatrixSO.cs` 7-155
  - `UtilityStatusAI.cs` (+15 and +20)
  - `CombatConstants.cs` (AP_PER_TURN 2, AP_CAP 10)
  - `AuthoritativeGameplayManifestExporter.cs` 158-173, 416-424 and 672-678
- No eff/AP numbers were recomputed and no sims were run. Every "re-price" and "watch" above is a name for the pricer and the 2v2 sim.
- Status ids are never renumbered. Retired chemistry ids stay reserved with `[Deprecated]` in Signature mode.

---

## 13. Implementation record (2026-10-29)

This section records what was built from `.cursor/plans/combat_effects_v2_streamline_plan_4a99274e.plan.md`, phases 0-4. Nothing is committed. **The shipped config stays on Legacy** (the `chemistryOutputMode` default) until Cronus flips it, and Prime and Surge stays off (`enableChainMarks`).

### 13.1 Plan gaps and how each was handled

| Gap | Resolution |
|---|---|
| 1. Focus and Anchored on spread moves had no target pick | `CombatSelectionCoordinatorUGUI.BuildTargetsForMove` now opens target select when a spread move is Anchored, or carries Signature Focus, and 2+ foes are alive. `CombatResolver` applies Focus's ×1.15 only to the picked foe. The other foe takes normal spread damage. |
| 2. The one-turn clock could double-tick or whiff | New `StatusClock`, with three rules. **End-step tick statuses never hold**, so N turns means exactly N ticks: Burn/Rugged, Kindled, Regen/Drip, Charged/Pumped, Yield, FOMO, Corroded, HODLed, and anything with an end-step damage, AP, or ramp body. **Every other timed status holds through the grant turn** when N is 1 or the target has already acted. **Signature Drained and MEV Extracted always hold**, so the cut lands on next turn's regen. Frozen Assets and Thread Lock keep their turn-start queue. |
| 3. Move select showed the raw AP cost | The detail line and the library card use `GetEffectiveApCost` and show the reason: "(+1 Taxed)", "(-1 Discount)" or "(-N passive)". |
| 4. Discount could not reach 0 AP | `nextMoveApDiscount` applies after the passive floor of 1 and can reach 0. Recharge moves and passives never take it. Taxed (`Math.Max`, D15) and Discount share the next-action clock through the `*GrantedTurn` fields, and both expire at the end of the turn after they were granted. |
| 5. AttackerAlly would have hit the defender | Added `ChemistryRecipient.AttackerAlly = 2`, `ChemistryStatusRules.IsAttackerSideRecipient`, and an `attackerAlly` argument on `ChemistryResolver.Resolve(...)`. Ally reactions count against the attacker-side cap. With no living ally, Node feeds itself. |
| 6. Ids for Exposed, Taxed and Discount | `Exposed = 131`, `Taxed = 132`, `Discount = 133`, all `ChemistryOnly`. Exposed shares Exploit Mark's ×1.15 in `DamageCalculator` and never stacks with it. |
| 7. Burned Tokens and chemistry Burn | Signature Burn ticks through `ApplyEndOfTurnDamage(..., healBurnedTokensApplier: true)`. Legacy Rugged is unchanged. |

### 13.2 What shipped, by phase

**Phase 0: card and status text (manifest bump 1)**
- Rewrote 22 `Moves.csv` descriptions to match their payloads: V1's Phase A list, minus the rows R02-R05 own.
- Added `[Deprecated]` to Unsealed, Amplified, TypeCoating, HypedTypeCoating and Backlash.
- The Exploit Mark, Encrypted Seal and Immovable summaries now match what the code does.
- Backlash cells keep advantage damage and apply nothing (`ChemistryRuleException.Retired`), in both modes.
- **New finding:** stat stages are split into melee and ranged. Sear Field, FUD, Bot Swarm, Gas Spike, Immovable, Shattered and the other stat bundles write **Melee** Atk/Def only, so they do nothing to a ranged attacker's damage. Card text now says "Melee Atk". Whether those bundles should hit both stages is a balance question for Cronus.

**Phase 1: display**
- `CombatEffectChipFormatter` is now the single formatter. It builds shield, primed, stat and keyword chips with turn counts, a plain rule for every live status, and the preview pill.
- `HudCardView` draws the full chip row (rich text, with "+N" overflow) and a preview pill above the card.
- Float labels now read "HEADLINE · plain rule".
- `ChemistryResolver.PreviewReaction` has no side effects. It drives a pill on every live foe while a damaging move is hovered or a target is being picked.
- The move info panel reads the active chart.

**Phase 2: clocks (bump 2)**
- Added `StatusClock`.
- Broadcast, Anchored, Taxed and Discount joined `IsNextActionStatus`.
- Set the Broadcast and Anchored catalog durations to 1, and the `broadcast` move's payload to `Broadcast:1`.
- Unused surcharges and discounts now expire on the next-action clock.

**Phase 3: Signature chemistry (bump 2)**
- Added `chemistryOutputMode` to `CombatResolverConfigSO`. It is hashed only when it isn't the default, so the Legacy hash is unchanged.
- `SignatureChemistryRules` picks each output in this order: the Forked rule, then the wall-breakers, then the 13 signatures, each with its own duration. The authored matrix still decides advantage and resist.
- New bodies:
  - Drained and MEV Extracted cut next turn's regen.
  - Burn ticks twice at 6%, or 12% after a re-hit.
  - Focus, Taxed, Discount and Exposed.
  - Shattered refreshes instead of stacking.
  - Charged gives +1 AP once; Node sends it to the ally.
  - Regen ticks twice.
  - Jammed, Slowed and Isolated last 1 turn.
- `risk_marker` now targets AllEnemies (D14) and stays at 1 AP.

**Phase 3b: Forked pool**
- Three new Forked spread moves:
  - `fork_spray`: Common, 2 AP, 17 power, hits all foes.
  - `split_volley`: Uncommon, 3 AP, 11 power ×2-3, hits all foes, pressures barriers.
  - `chain_arc`: Rare, 3 AP, 28 power, contact, hits all foes, 25% chance per foe hit to gain Speed +1.
- Forkrook's pool is now `fork_split | chain_arc | split_volley | fork_spray | chain_fork`: 4 of 5 moves spread. Its initial move is `fork_spray`.
- No Epic was added. The five-move pool rule allows only one slot above Forkrook's Uncommon body tier.
- `rapid_strike`, `baseline_shot` and `baseline_volley` left Forkrook's pool. `rapid_strike` is now in no pool at all.

**AI**
- `AIChemistryContext` lets `AIHelpers.GetLegalActions` score each damaging target with the preview: the advantage share, plus the reaction's value, plus nothing when the reaction is blocked or the target is already Taxed.
- The Utility, Aggressive and Defensive AIs add that score.
- The battle controller turns the context on only in Signature mode, so Legacy CPU behaviour is unchanged.

**Phase 4: Prime and Surge (harness only)**
- Behind `enableChainMarks`.
- An advantage hit stamps the foe with the attacker's type icon.
- A non-resisted hit from a different Chainling of a different type spends the mark for +1 AP, at most once per target per turn.
- Swapping out clears the mark, and it fades at the end of the next turn.
- `Combat2TestHarness` has inspector toggles for chart mode and chain marks.
- The preview pill adds "SURGE +1 AP", and the card shows "PRIMED {TYPE}".

### 13.3 Verification

- **Unity recompile:** zero errors across Runtime, Editor and Tests.
- **EditMode tests (`Chainbound.Combat.Tests`):**
  - Final run: 890 tests, 876 passed, 14 failed. Every failure was already failing before this work (presentation timing, audio, post-FX, VFX classifier, one CSV/asset parity test). Two timing-sensitive SFX tests passed this run; that is not counted as a fix.
  - Count pins updated for the three new Forked moves: `ApCostLadderTests` (214 moves; Common 63, Uncommon 44, Rare 44) and `CombatVfxFallbackTests` (214). `LivePoolPayloadReview.csv` gained rows for the new moves with Reviewer `Pending`, and lost `rapid_strike` and `baseline_volley`, which are no longer in any live pool.
  - Two tests were updated for intended changes: the `mev_extract`/Backlash text pin, and Sear Field's 1-turn clock.
  - New test class `CombatEffectsV2StreamlineTests` covers the 57-cell diff, Node's ally feed, Taxed, Drained, Burn tiers, Shattered, the Forked rule, Backlash, Discount, Exposed, the preview, the clock, the formatter, chain marks and the chemistry-aware AI.
- **Moves CSV/asset parity:** 214 rows, 0 diffs after import.
- **2v2 sweep** (`AgentScripts/StatusStreamlineSweep.cs`): 1,200 paired battles per mode. All 18 wild species at 3 stars with full pools, Aggressive vs Utility AI with seats alternating, and the chemistry-aware AI in every mode.

| Mode | Avg turns | First KO turn | KO by turn 2 | Surges |
|---|---|---|---|---|
| Legacy | 6.96 | 2.17 | 76.4% | 0 |
| Signature | 6.92 | 2.20 | 74.5% | 0 |
| Signature + chain marks | 6.89 | 2.19 | 74.6% | 1,609 |

Win-rate change by type, Signature minus Legacy:
- Up: Bot +3.3, Encrypted +2.5, Burned +1.8, Frozen +1.8, Block +1.0, Forked +1.0.
- Down: Staked -0.1, Gas -0.4, Shard -0.6, Node -1.0, Glitched -1.5, Mined -1.9, Compressed -2.8.

The largest single-species change is Kodiax (Mined) at -4.0. Two runs with identical seeds differed by about 0.5 points.

### 13.4 Not done, and why

- **No eff/AP pricing.** The rarity pricer (`power_core`) isn't in the repo. These all need a pricing pass against the rarity v2 bands:
  - `risk_marker`, which stays at 1 AP.
  - `mev_extract`, which keeps its current row.
  - The three new Forked moves.
  - `proof_shield`, whose 1-turn Seal now also covers the next turn under the new clock.
- **No manifest export or deploy.** Bump 1 (status text) changes the hash. So does bump 2: new status rows, durations, the `broadcast` and `risk_marker` payloads, the new moves and the pool change. Exporting and moving Cloud Run traffic is outward-facing and was left for Cronus.
- **Signature is not the default yet.** To flip it:
  1. Set `chemistryOutputMode` on `CombatResolverConfig_Default.asset`.
  2. Rewrite `mev_extract`'s card text for the regen cut.
  3. Re-run the sweep.
- **Watch list from the sweep:** Kitsauto (Bot) +3.3, Humpacked (Compressed) -2.8, Kodiax (Mined) -4.0.
