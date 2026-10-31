# STATUS_REACTIONS_STREAMLINE_V1

**PROPOSAL.** Suggestions only. No code or data was changed. Source of truth: the 2026-10-28 snapshot (`chainbound_combat_snapshot_20261028_1818`), plus the round 23, round 22, and round 19 attachments. The GitHub checkout was not used for facts.

Check: `status_streamline_v1_check.py`. Sim: `status_streamline_v1_sim.py`. Tally: **66 PASS / 0 FAIL**.

## Key findings

The board currently asks a player to learn **41** named effects (19 chemistry reactions over 57 cells, plus the general statuses that have a producer, not counting Recharging). **12** words cover the rules that are not already a stat arrow, a shield, or a one-line rider. 29 of 57 chemistry cells already use their attacking type's most common reaction, and 11 types sit under 70% (Node, Gas, Block, Encrypted, Frozen, Forked, Mined, Staked, Compressed, Bot, Shard), so "one signature reaction per type" rewrites most of the chart. Bot is already the AP-denial type on 3 of 5 cells; the other two are Jammed and a Backlash token that nothing reads. Folding a timed status into today's permanent `StageChanges` does not throw the audited eff/AP out of band in this pass (band drops: none), and it does change the fight: with both sides forced to open on the move, the permanent side wins the 80-trial mirror by a wide margin on immovable_stance, sear_field, majority_pressure, bot_swarm, verification_lock, shard_partition, yield_spike, deflation_mark. The fold that keeps the rarity band and the fight is the card and the icon. The status row stays until a duration field exists.

## Top 5 recommendations

1. **Render stage-only statuses as arrows with a turn count.** Stop showing Sear Field, FUD, Gas Spike, Immovable, HODLed, Shard Partition, 51% Attacked, Bot Swarm, Jammed, Dusted, Slowed, and Corroded as their own icons. The player already knows -6..+6. Engine cost None. Bands and the 2v2 do not move.
2. **Twelve glossary words, in six families (DoT, AP, control, gates, damage, sustain).** Burn, Charged, Drained, Anchored, Isolated, Leak, Trapped, Glitched, Sealed, Locked, Exposed, Regen. Pumped and Yield share Charged. Drained and MEV share Drained. Kindled and Rugged share Burn. Drip and Siphoned share Regen. Thread Lock is a lock badge on Drained, not a thirteenth word.
3. **One Primed pip and the shield pip you already have.** Staggered, Surging, Broadcast, Splinter, and Damage Intercept are "your next action," not statuses a player should study. Firewall is the first-projectile shield, same family as a Wall, not a new status.
4. **Retire Backlash. Do not invent a body.** Burned>Bot and Bot>Mined keep advantage damage and lose a token that has no resolver. Deprecated rows stay in the enum and leave the player catalog.
5. **Do not data-fold onto permanent stages.** That payload uses an opcode that exists, and the 2v2 says it buffs the move. A later timed-stage field (`Stat:delta:chance:self:turns`) is a Small hook and has to land with Seal, DebuffCount, cleanse, and Defueled, after R02, R03, R05, and the R13 manifest export.

## Questions only Cronus can answer

1. **Twelve words, with Thread Lock as a badge on Drained, or thirteen with Thread Lock kept as its own word?** Default: twelve and a lock badge. Blocks the icon sheet.
2. **Keep the crypto name on the floating reaction line ("Rugged!") while the icon is the plain word (Burn)?** Default: yes. Blocks combat text. The chart stays crypto; the board stays small.
3. **Backlash cells: no reaction, or the attacker's signature?** Default: no reaction, no new power. Blocks the matrix edit.
4. **Bot>Glitched is Jammed (Accuracy -1). Remap it to Drained so every live Bot cell is AP denial?** Default: leave Jammed. Remapping would add a drain the cell does not have. Blocks the Bot row of the matrix.
5. **Cascade Failure: keep the 3-pip on Glitched>Block, or flatten that cell to Corroded?** Default: keep the pip. It is one cell, it can KO, and it is Glitched's only burst. Blocks that one cell.
6. **When a data-fold eventually happens, should Sealed also stop stat drops?** Default: yes, symmetric with Locked, and not in the display-only phase. Blocks proof_shield's value.
7. **Should "count debuffs" include lowered stats?** Default: no. Round 23 measured that change at about nothing for Kreechank and proposed a threshold edit instead. This proposal does not touch `bug_payoff`. Blocks that move, on purpose.
8. **Should cleanse also reset a lowered stat?** Default: no during the display phase. Cleanse still removes the status, and the status still owns the stage. Blocks `status_resistance` (C13 / R08).
9. **Text-only card fixes before or after the R13 manifest export?** Default: a Description change that does not touch effect fields can land anytime. Any `StatusEffects` or matrix edit waits until after R13-R16. Blocks scheduling.
10. **HODLed card: describe today's surviving +1, or the approved +2 from R02?** Default: do not rewrite `yield_spike` until R02 sets the duration. Then the card says the two end steps and the expiry. Blocks the Hopoch card.
11. **Primed pip, or text only for next-move riders?** Default: one pip, tooltip says the rider. Blocks the HUD.
12. **Burned Tokens stays a hidden mark because Kindled heals the applier?** Default: yes. The card describes the mark. The word "Burned Tokens" leaves the glossary. Do not edit the row until R03. Blocks `deflation_mark`.

## (a) What this round is

Cronus's concern is real: a one-producer effect is being taught as a status. The fix is not a smaller chemistry chart. The chart is the type system. The fix is that the board only names a rule when the rule cannot be drawn as an arrow, a shield, or a single line on the card.

Three models were checked against the matrix and the sims.

| Model | Player names | What it does to the 57 cells | Fight / band |
|---|---|---|---|
| R, recommended | 12 words + arrows + one Primed pip + the existing shield | Every current cell keeps its effect. Two Backlash cells become "advantage, no token." | Display-only. Eff unchanged. 2v2 unchanged. |
| One signature per attacking type | About 13 reaction names | Modal coverage is 29 / 57. Most types would change. | Rewrites matchups. Not simulated as a balance pass. Rejected. |
| Data-fold onto today's `StageChanges` | Arrows only, and they never expire | Stage statuses leave the status list | Permanent side wins the mirrors below. Rejected as the payload. |

## (b) Verified inventory

Counts are from the check script. Producer = a matrix cell, a `StatusEffects` or `ApplyChemistryStatus` token, or a hardcoded `ApplyStatus` / `ApplySlowedForTurns`. A refresh inside the generic applier is not a second producer.

| Measure | Value | Claim |
|---|---|---|
| StatusId values, excluding None | 65 | INV-01 |
| Enum ids with no CSV row | 7: BridgedOut, CompressedData, DustStorm, ForkedChain, MemeSurge, NodeRelay, Reinforced | INV-02 |
| Statuses.csv rows | 58 = 30 chemistry + 28 general | INV-03 |
| Matrix cells | 57 | INV-04 |
| Meme cells | 0 | INV-05 |
| Distinct reactions in the matrix | 19 | INV-08 |
| General statuses with a producer | 23 including Recharging | INV-09 |
| Player-facing names today | 41 | INV-10 |
| Moves with RechargeTurns > 0 | 16 | INV-24 |
| Moves with StageChanges | 52 | INV-24 |
| Moves with a ChangeStage utility | 20 | INV-24 |

Handoff cell lists match the asset (INV-11). Recipient on every cell matches Beneficial/Hybrid to the attacker and Harmful to the defender (INV-07). Single-source names, exactly one producer entry: BotSwarm, Broadcast, BurnedTokens, CascadeFailure, CipherLocked, Drip, EncryptedSeal, ExploitMark, FUD, FiftyOnePercentAttacked, Firewall, GasSpike, GlitchedMind, HODLed, Immovable, Kindled, MEVExtracted, SearField, ShardPartition, Siphoned, ThreadLock.

### Corrections to the handoff

| Claim | What the tree actually says |
|---|---|
| COR-01 | Damage Intercept is not in `Moves.csv` `StatusEffects` on `damage_intercept` or `signal_redirect`. `CombatResolver` applies it inside `ResolveDamageRedirect` for those two ids. |
| COR-02 | Yield is not "3 turns" on every producer. `rally_cry` applies 1, `refinery` applies 2, `yield_cycle` applies 3. The catalog default is 3. |
| COR-03 | `crash_routine` already applies `GlitchedMind:2` and Melee Atk -1. C20's data edit is already in this tree. Do not edit it again. |
| COR-04 | `majority_pressure` is already Block type and duration 2. `sear_field` is already duration 2. C22's data edit is in. The card still says accuracy (INV-19), which is R04. |
| COR-05 | There is no HODLed-only extra Def write left in `StatusProcessor`. The surviving peak is +1 because the last tick and the revert happen in the same end step. That is R02, and the v1 plan text that says "delete the extra write" is stale. |
| COR-06 | Shattered already writes an owned Def -1 for 2 turns, and it `Add`s a new instance per trigger, so the drops stack. The CSV row is still Instant / 0. R05 owns that bug. This proposal does not retune stacking. |
| COR-07 | Defueled removes one harmful chemistry status and reverts a temporary delta (and Slowed). It does not revert owned stages (Jammed, Dusted, Shattered, Corroded's ticks). |
| COR-08 | Exploit Mark has no ally check. Any attacker gets the 15%. The summary says "Allies." |
| COR-09 | Nothing in Runtime reads Immovable as swap immunity. The card still promises it. |
| COR-10 | Backlash has no body in the resolver, the status processor, the damage calculator, or the combat resolver. |

`IsNextActionStatus` is Staggered, Surging, Splinter, Amplified, Damage Intercept (INV-13). Broadcast and Anchored are not in that list (INV-14).

### Every named status

| Status | CSV line | Producers | Reach | Verdict | Folds into |
|---|---|---|---|---|---|
| Defueled | 7 | 3 | matrix | FOLD | float text, no icon |
| Anchored | 16 | 7 | learn | KEEP |  |
| Pumped | 2 | 4 | matrix | MERGE | Charged |
| Dusted | 18 | 4 | matrix | FOLD | Speed -3 and Evasion -3, 2 turns |
| Jammed | 10 | 8 | matrix | FOLD | Accuracy arrow, 2 turns |
| Isolated | 26 | 2 | matrix | KEEP |  |
| Drained | 3 | 5 | matrix | MERGE | Drained |
| Firewall | 27 | 1 | matrix | MERGE | shield pip (first projectile -30%) |
| Rugged | 4 | 5 | matrix | MERGE | Burn (escalating) |
| BacklashType | 20 | 2 | matrix | RETIRE |  |
| Slowed | 28 | 2 | matrix | FOLD | Speed -2, 2 turns |
| Splinter | 31 | 2 | matrix | MERGE | Primed: spread |
| Leaked | 6 | 2 | matrix | KEEP |  |
| Shattered | 29 | 4 | matrix | FOLD | 8% chip + Def -1 for 2 turns |
| FOMO | 13 | 2 | matrix | MERGE | Atk +1 and Burn on self |
| Drip | 30 | 1 | matrix | MERGE | Regen (6% max HP) |
| Siphoned | 14 | 1 | matrix | MERGE | Regen (25% of damage) |
| Corroded | 21 | 3 | matrix | FOLD | Def -1 at each end step, 2 turns |
| CascadeFailure | 25 | 1 | matrix | KEEP | 3-pip on the Glitched vs Block hit (not a 13th word) |
| GlitchedMind | 34 | 1 | candy | KEEP |  |
| FUD | 35 | 1 | candy | FOLD | Atk, Def, and Speed -1, 2 turns |
| HODLed | 36 | 1 | learn | FOLD | Def +1 at each end step, then it ends |
| FiftyOnePercentAttacked | 37 | 1 | candy | FOLD | Speed -1, 2 turns |
| MEVExtracted | 38 | 1 | candy | MERGE | Drained (you gain nothing) |
| BotSwarm | 40 | 1 | candy | FOLD | Atk -1 and Def -1, 1 turn |
| ShardPartition | 41 | 1 | learn | FOLD | team Speed +1, 2 turns |
| EncryptedSeal | 42 | 1 | candy | KEEP |  |
| BurnedTokens | 43 | 1 | candy | FOLD | the mark on Deflation Mark (Atk and the Kindled heal) |
| FrozenAssets | 44 | 2 | learn | KEEP |  |
| GasSpike | 45 | 1 | candy | FOLD | Atk +2, Def -2, 2 turns |
| ThreadLock | 46 | 1 | candy | MERGE | Drained lock badge |
| ExploitMark | 47 | 1 | learn | KEEP |  |
| Broadcast | 48 | 1 | candy | FOLD | Primed: spread |
| Yield | 49 | 3 | candy | MERGE | Charged |
| Immovable | 50 | 1 | learn | FOLD | Def +2, 2 turns |
| Staggered | 51 | 2 | learn | FOLD | Primed: next hit -10% |
| Surging | 52 | 2 | candy | FOLD | Primed: next hit +25% |
| DamageIntercept | 55 | 2 | candy | FOLD | Primed: redirect |
| Recharging | 56 | 1 | code | KEEP |  |
| SearField | 57 | 1 | candy | FOLD | Atk -1, 2 turns |
| Kindled | 58 | 1 | code | MERGE | Burn (6%) |
| CipherLocked | 59 | 1 | learn | KEEP |  |

Dead rows with no producer and no matrix cell (RETIRE from the player catalog, enum numbers stay): Overclocked, Bridged, Firewalled, Halted, Crashed, Evasive, Amplified, Narrowcast, LiquidityPump, TypeCoating, HypedTypeCoating, Rekt, Offline, Overleveraged, Unsealed, Relay.

Backlash is the one produced row with no body. Verdict RETIRE.

Recharging stays an engine timer. It is not a glossary word. Verdict KEEP, and it is not in the 12.

### Flag and text bugs that are still true

| Claim | Bug |
|---|---|
| INV-15 | Burned Tokens is not a debuff and its Atk stage repeats (`:false`). R03 owns the fix. |
| INV-16 | Gas Spike is neither buff nor debuff, so Cipher Lock's status check skips it. The Atk +2 still goes through `BuffGate` and can be blocked. The Def -2 cannot. |
| INV-17 | Unsealed is `IsBuff` true, has no producer, and the display name lacks `[Deprecated]`. R06 / C24 owns the label. |
| INV-18 | `bug_fix` applies Staggered to its user, so the user's own debuff count goes up. |
| INV-19 | Majority Pressure says accuracy. The status is Speed -1 only. |
| INV-20 | Immovable Stance says forced-swap immunity. No consumer. |
| INV-21, INV-22 | Encrypted Seal's summary says debuff immunity. The gate is `isDebuff` only, so stage drops land. |
| INV-23, COR-08 | Exploit Mark's summary says allies. The hit does not check. |

## (c) Glossary

Before: **41** named player-facing effects (INV-10). After: **12** words (GLOSS-01, GLOSS-02). Verdict mix on those 41: {'FOLD': 19, 'KEEP': 9, 'MERGE': 12, 'RETIRE': 1}.

| Family | Word | Rule |
|---|---|---|
| DoT | Burn | Percent of max HP at end step. Flat tier is today's Kindled (6%). Escalating tier is today's Rugged. FOMO's self chip uses the same icon. |
| DoT | Leak | Acting on a leaked side costs the actor 10% max HP. |
| AP | Charged | +1 AP at end step. Pumped and Yield. |
| AP | Drained | -1 AP at end step. Drained and MEV. A lock badge is Thread Lock: cannot gain AP. The spender still gains nothing back (SE-Q4). |
| Control | Anchored | Next move is single-target. |
| Control | Isolated | No ally heal, AP feed, or ally stage buff. |
| Control | Trapped | Cannot switch. Frozen Assets. |
| Control | Glitched | 50% mis-act. |
| Gate | Sealed | Debuff statuses fail. Stat drops still land, until Cronus says otherwise (question 6). |
| Gate | Locked | No buff statuses and no positive stages. Cipher Lock already does both. |
| Damage | Exposed | Incoming damage +15% from anyone. |
| Sustain | Regen | End-step heal (Drip, 6%) or heal on damage dealt (Siphoned, 25%). One icon, the tooltip says which. |

Not words: stat arrows (including timed ones), the Primed pip, the shield pip, Defueled's float line ("cleaned one reaction"), Cascade's 3-pip, Recharging on the move button.

A new player after one match should be able to name every icon. Arrows they already know from the 52 moves that set stages directly. Shields they know from Walls. The twelve words are the rest.

## (d) Chemistry readability

The matrix has 57 cells. Meme has zero (INV-05). Every non-Meme type has at least one pooled damaging move, so every cell is reachable in principle (INV-06). Good reactions go to the attacker and harmful ones to the defender on every cell (INV-07). That recipient rule should stay. It is already consistent. Do not add a second recipient style.

### One signature per attacking type

Modal means the reaction that type already uses on the most cells. Replacing every cell with the modal would keep 29 cells and rewrite the rest.

| Type | Cells | Distinct now | Modal | Modal cells | Share |
|---|---|---|---|---|---|
| Node | 4 | 4 | Defueled | 1 | 25% |
| Gas | 4 | 4 | Jammed | 1 | 25% |
| Block | 3 | 2 | Anchored | 2 | 67% |
| Encrypted | 4 | 3 | Jammed | 2 | 50% |
| Burned | 7 | 3 | Rugged | 5 | 71% |
| Frozen | 5 | 3 | Jammed | 3 | 60% |
| Forked | 4 | 3 | Splinter | 2 | 50% |
| Mined | 5 | 4 | FOMO | 2 | 40% |
| Staked | 3 | 3 | Anchored | 1 | 33% |
| Compressed | 3 | 3 | Dusted | 1 | 33% |
| Bot | 5 | 3 | Drained | 3 | 60% |
| Glitched | 4 | 2 | Corroded | 3 | 75% |
| Shard | 6 | 4 | Shattered | 3 | 50% |

That share is the coverage test. It fails. 11 types are under 70% (Node, Gas, Block, Encrypted, Frozen, Forked, Mined, Staked, Compressed, Bot, Shard). Burned and Glitched are the only attackers whose modal already covers at least 70% of their cells. Collapsing the rest makes the chart shorter and the types the same. **Rejected.**

What does stay reasonable:

- **Display families, not new effects.** Each cell keeps its status id and its numbers. The float line can still say "Jammed!" or "Rugged!". The icon that remains on the unit is Burn, an Accuracy arrow, Drained, and so on. Coverage of actual effects: 55 cells unchanged, 2 Backlash cells retired. Meme stays empty.
- **Bot.** 3 Drained, 1 Jammed, 1 Backlash (CHEM-02). Retire the Backlash cell to advantage-only. Leave Jammed unless Cronus wants the remap (question 4). Bot stays the AP-denial type without a new drain.
- **Burned.** Rugged on 5 of 7 (CHEM-03). Isolated into Staked is the anti-sustain exception and should stay. Backlash into Bot retires. Do not paint Isolated over as Rugged.
- **Glitched.** Corroded on three cells, Cascade on Block. Keep both. Cascade is the one burst.
- **Block.** Anchored twice, Firewall once. Firewall joins the shield pip. Anchored stays the anti-spread word. Do not turn Block's whole row into Firewall.

### Card and float template

One shape, used on the move card and on the reaction line:

`[What changed]. [Number]. [How long]. [Who].`

Examples, matching current payloads:

- Sear Field: "All foes: Atk -1 for 2 turns."
- Cipher Shot: "If a hit lands, Locked for 2 turns (no buffs, no stat raises)."
- Proof Shield: "Ally is Sealed for 1 turn. Debuff statuses fail. Stat drops still land."
- Reaction float: "Rugged! Burn, escalating, 3 turns."
- Reaction float: "Jammed! Accuracy -1 for 2 turns."

The crypto name is the headline. The glossary word is the icon. The number is always printed. No status gets to hide its duration in a catalog default that the move then overrides (Yield already does this; COR-02).

## (e) Folds and merges

Phase A is the recommendation. Change the Description (or the float line). Leave `StatusEffects`, the matrix, and the enum. Engine cost **None**. Gameplay value **unchanged**. Eff/AP unchanged because the row the pricer reads is unchanged. Learn pools unchanged (POOL-01). The 2v2 is not re-run for Phase A because the payload is the baseline side of the table below.

Phase B is the rejected shortcut: delete the status and write today's permanent `StageChanges`. Engine cost None, because the opcode exists, and the duration is wrong. The sim forces both sides to open with the move, then uses the parent AI, 80 trials, horizon 12, turn order by priority then speed. Side A is the timed status. Side B is the permanent stage. A rate outside 0.42-0.58 is a flag.

The parent projected-meta sim was wrong in two places and was not used raw (SIM-03). Kindled was applied for 2 turns; `CombatResolver` applies 1. Utility statuses were applied to the lowest-HP foe, so an AllAllies buff hit the enemy. `tempo_2v2_sim.py` and `walls_pvp_v2_sim.py` still speak `MitigationWindow` and never `BlockWindow` (SIM-04), so they were not used. This sim still does not apply chemistry reaction bodies, spread, or next-hit multipliers. Those moves are marked "not modeled."

### Audit band, permanent substitute

Reference 2 AP single on this snapshot, from `power_core` with `speed_frac` 0.25: 42.18 (BAND-00). Earlier audits used a different median. Do not mix the two. The band test below is before-versus-after inside this same model, against the published intervals. A drop means the move was inside its rarity interval before the permanent substitute and outside after. None drop (BAND-DROP). Several of these utilities were already outside the damaging-move band; the substitute does not pull them across the line. The 2v2 is the test that sees the duration.

| Move | Tier | Eff before | Eff after permanent | In band before | In band after | Band |
|---|---|---|---|---|---|---|
| fuel_surge | Mythic | n/a | n/a | None | None | holds |
| immovable_stance | Rare | 42.18 | 42.18 | False | False | holds |
| sear_field | Epic | 21.09 | 21.09 | False | False | holds |
| majority_pressure | Epic | 10.55 | 10.55 | False | False | holds |
| bot_swarm | Epic | 42.18 | 42.18 | False | False | holds |
| verification_lock | Epic | 65.39 | 65.39 | False | False | holds |
| shard_partition | Epic | 5.27 | 5.27 | False | False | holds |
| yield_spike | Legendary | 15.62 | 45.68 | False | False | holds |
| deflation_mark | Rare | 21.09 | 21.09 | False | False | holds |

`fuel_surge` is 0 AP, so eff/AP is n/a. The pricer still prices the rider. The band claim for it is "no drop," which is true because there was no per-AP interval to leave. The other rows keep the same eff because the audit prices one stage exchange either way. `yield_spike` is the exception: HODLed's repeating +1 is not the same as a flat Def +2, so eff moves from 15.62 to 45.68. It was already under the Legendary band and the flat substitute lands above it. That is not a "drop" under the inside-then-outside test, and it is still a bad substitute. The 2v2 is the test that sees duration on the rows whose eff does not move.

### 2v2, timed status vs permanent stages

| Move | Tier | Timed win | Permanent win | From 0.50 | |
|---|---|---|---|---|---|
| fuel_surge | Mythic | 0.500 | 0.500 | +0.000 | ok |
| immovable_stance | Rare | 0.000 | 1.000 | -0.500 | FLAG |
| sear_field | Epic | 0.000 | 1.000 | -0.500 | FLAG |
| majority_pressure | Epic | 0.175 | 0.825 | -0.325 | FLAG |
| bot_swarm | Epic | 0.000 | 1.000 | -0.500 | FLAG |
| verification_lock | Epic | 0.050 | 0.950 | -0.450 | FLAG |
| shard_partition | Epic | 0.263 | 0.738 | -0.237 | FLAG |
| yield_spike | Legendary | 0.075 | 0.925 | -0.425 | FLAG |
| deflation_mark | Rare | 0.188 | 0.812 | -0.312 | FLAG |

`fuel_surge` ties. Both sides take Atk +2 and Def -2 immediately, and the mirror ends inside the 2-turn window often enough that "forever" does not show. Do not read the tie as permission to make it permanent. `immovable_stance`, `sear_field`, and `bot_swarm` go to the permanent side every trial. `yield_spike`'s flat Def +2 is not the HODLed ramp; the permanent side wins 92.5%. That substitute is illegal on gameplay grounds even though the eff band holds. **Flag those fights. Do not ship Phase B.**

### Phase A text (the payload that should ship)

CSV change for every row in this table: the Description column only. `StatusEffects` stays. Where the sentence is already owned by a numbered bug (R02, R03, R04, R05), this proposal does not open a second edit.

| Move | Phase A text | Engine | Gameplay | Wait for |
|---|---|---|---|---|
| sear_field | All foes: Atk -1 for 2 turns. | None | unchanged | nothing, but it is the same sentence C22 already wants |
| majority_pressure | All foes: Speed -1 for 2 turns. | None | unchanged | R04. Do not also add Accuracy. |
| bot_swarm | All foes: Atk -1 and Def -1 for 1 turn. | None | unchanged | nothing. Do not extend it to 2. SE-Q8 named the other two moves. |
| verification_lock | For 2 turns the foe's Atk, Def, and Speed are -1, and its next move costs +1 AP. | None | unchanged | nothing |
| fuel_surge | Gain 3 AP now. Atk +2 and Def -2 for 2 turns. | None | unchanged | nothing |
| immovable_stance | Def +2 for 2 turns. | None | unchanged (the immunity was never real) | nothing |
| shard_partition | Your side: Speed +1 for 2 turns. | None | unchanged | nothing |
| yield_spike | Hit. Def +1 at each of the next two end steps, then the bonus ends. | None | unchanged only after R02 | R02 (`HODLed:3` or equivalent). Do not write this sentence onto today's +1 peak. |
| deflation_mark | For 2 turns the foe's Atk is -1 (it ends with the mark). Kindled damage on that foe heals you. | None | the sentence matches R03, not today's ramp | R03 |
| bug_fix | Heal 10%, cleanse 1 debuff, and your next move deals 10% less. | None | unchanged | nothing |
| risk_spike | Atk +2 and Def -1. Your next hit deals 25% more. | None | unchanged | nothing |
| broadcast | Your next move hits all foes, then this is used up. | None | unchanged | Primed pip is the HUD half |
| damage_intercept | Take the next single-target hit aimed at an ally. Holds through next turn. | None | unchanged | the status is applied in code, not in the CSV (COR-01) |
| signal_redirect | Redirect the next hit on an ally to yourself and gain Def +1. Holds through next turn. | None | unchanged | COR-01 |
| mev_extract | The foe loses 1 AP at each end step for 2 turns. You do not gain it. | None | unchanged | icon becomes Drained |
| thread_lock | The foe cannot gain AP next turn. | None | unchanged | icon becomes Drained with a lock badge |
| rally_cry | Allies gain Speed +1. You gain 1 AP at the next end step. | None | unchanged | COR-02, the payload is Yield for 1, not 3 |
| refinery | Gain Def +1. You gain 1 AP at each of the next 2 end steps. | None | unchanged | COR-02 |
| yield_cycle | You gain 1 AP at each of the next 3 end steps. | None | unchanged | COR-02 |
| proof_shield | Ally is Sealed for 1 turn. Debuff statuses fail. Stat drops still land. | None | unchanged | truth in text, not a power change |
| exploit_window | For 2 turns any attacker deals 15% more to the target. | None | unchanged | COR-08 |
| lock_assets | The foe cannot switch next turn. | None | unchanged | icon becomes Trapped |
| partition_shot | Ranged hit. The foe cannot switch next turn. | None | unchanged | icon becomes Trapped |
| cipher_shot | If a hit lands, Locked for 2 turns (no buffs, no stat raises). | None | unchanged | keep the word Locked |
| kindling | A damaging hit that leaves the foe alive applies Burn: 6% max HP at end of turn. | None | unchanged | icon becomes Burn |
| isolation_tool | The foe's next move must be single-target. | None | unchanged | the opcode stays `ApplyChemistryStatus:Anchored` |

Chemistry float lines (no matrix edit in Phase A):

| Reaction | Float line | Icon |
|---|---|---|
| Jammed | Jammed! Accuracy -1 for 2 turns. | arrow |
| Dusted | Dusted! Speed -3 and Evasion -3 for 2 turns. | arrows |
| Slowed | Slowed! Speed -2 for 2 turns. | arrow |
| Corroded | Corroded! Def -1 at each end step for 2 turns. | arrow |
| Shattered | Shattered! 8% of current HP, and Def -1 for 2 turns. | arrow + chip. Stacking stays R05's problem. |
| FOMO | FOMO! Atk +1, and Burn on yourself, for 3 turns. | arrow + Burn |
| Pumped | Pumped! Charged for 3 turns. | Charged |
| Drained | Drained! -1 AP at each end step for 3 turns. | Drained |
| Rugged | Rugged! Burn, escalating, 3 turns. | Burn |
| Drip | Drip! Regen 6% max HP for 3 turns. | Regen |
| Siphoned | Siphoned! Heal 25% of damage dealt for 3 turns. | Regen |
| Firewall | Firewall! First projectile each turn deals 30% less, 2 turns. | shield |
| Splinter | Splinter! Your next damaging move spreads. | Primed |
| Defueled | Defueled! Cleaned one reaction. | none |
| Anchored, Isolated, Leaked, Cascade | Keep the word. The rule is the word. | glossary icon, Cascade as a 3-pip |
| Backlash | No line. The cell deals advantage damage and applies nothing. | none |

Phase B, if anyone still wants the rows deleted later, needs one new field on `StageChanges`: a turn count that reverts, the same way an owned stage reverts today. That hook does not exist. `ChangeStage` and `StageChanges` write a stage and leave it. Calling that a fold changes the move. The sim is the evidence.

No proposal here changes a learn pool, a learn weight, a signature, or a rarity. The hard rule in `_plans/learn_pool_rarity_6d7ff36f.plan.md` (signature is the only move above the body band; weights never favor a higher tier) is untouched. Round 23's pool edit for Forkrook and its `bug_payoff` threshold are also untouched.

## (f) Side effects

Phase A breaks none of the gates, because the status id, the `isDebuff` / `isBuff` flags, and the apply path stay. Phase B breaks the following. The minimal fix is listed so a later patch does not discover it in playtest.

| System | What it keys off | What a data-fold breaks | Minimal fix |
|---|---|---|---|
| Encrypted Seal | `isDebuff` on the status row, in `StatusProcessor` and in `ChemistryResolver` (INV-22) | Jammed, Dusted, Slowed, Corroded, Shattered, Anchored, Isolated, Leaked, Rugged, Drained, FUD, Sear Field, Bot Swarm, 51%, Staggered, Frozen Assets, Exploit Mark, Thread Lock, Glitched Mind, MEV stop being blocked. Stage drops already bypass Seal today. | Teach Seal to refuse negative timed stages, or keep the status id. Do this in the same patch as the fold. |
| Cipher Lock | Buff statuses, and positive stages through `BuffGate` (INV-27) | Immovable, HODLed, Shard Partition, Yield, Pumped, Drip, Siphoned, Firewall, Surging, Broadcast, Splinter already get caught if they are buffs. A positive stage fold is still caught. Gas Spike's Atk +2 is caught and its Def -2 is not, same as today (INV-16). | No change for positive stages. Do not start treating Gas Spike's Def drop as a debuff by accident. |
| DebuffCountAtLeast | `MoveResolveProfile` counts `isDebuff` only (INV-25). Moves: momentum_drill, script_loop, bug_payoff. | Folding Corroded, Cascade, Jammed, or any other debuff into a bare stage makes Bug Payoff, Script Loop, and Momentum Drill see fewer debuffs. Kreechank's own `defense_corrupt` is already a stage and already does not count (R01). | Do not fold chemistry debuffs into bare stages. Do not add "count lowered stats" here. Round 23 owns the Kreechank threshold. |
| Cleanse / status_resistance | General debuffs, longest remaining first once C13 / R08 lands. Not stages. Not chemistry. | FUD, Sear Field, Bot Swarm, 51%, Staggered, Frozen Assets, and the other General debuffs stop being cleansable if they become bare stages. | Keep the status id, or teach cleanse to revert one timed negative stage. Not in Phase A. |
| Defueled | One harmful chemistry status. Reverts a temporary delta and Slowed only (COR-07). | A chemistry data-fold removes the thing Defueled searches for. Owned-stage reactions already survive Defueled today. That is a pre-existing hole, not a fold. | If chemistry ever becomes bare stages, Defueled has to revert one timed stage. Until then, leave it. |
| AI | `UtilityStatusAI` adds 15 per status on a utility move and 20 per status on a damaging move, and scores negative stages on their own (INV-26). | Deleting `StatusEffects` and adding `StageChanges` changes the score. A utility that was +15 for one status becomes +10 per point of foe-facing drop, or nothing if the stage is a self buff. | Phase A leaves the payload, so the score stays. Do not "fix" the AI in the text pass. |
| Narration | `Combat2BattlefieldPresenter.Pacing.cs` prints `def.displayName` (SIDE-03). Logs print the enum name in several end-step lines (`took N DoT from {statusId}`). | Renaming the player-facing string without a view-model map makes the log say "Sear Field" while the HUD says "Atk -1". | One formatter: if the status's only effect is stages, say the arrow and the turns; otherwise say the glossary word. |
| Popups that key off the id | Firewall's mitigation source is named `Chemistry.Firewall`. Exploit Mark, Siphoned, Leaked, Kindled, and Drip have their own log verbs. | A display rename does not break those verbs. Deleting the id does. | Keep the ids. Change the string the player reads. |
| Manifest | This snapshot has no `backend/` tree (INV-28). Supabase functions do not mention `StatusId`. | Nothing in Phase A changes a manifest hash. A later `StatusEffects` edit does, and it waits for R13. | Do the text pass without a re-export. |

`bug_fix` applying Staggered to itself (INV-18) means a cleanse on the user can eat the self-penalty, and DebuffCount on the user goes up. Phase A does not change that. It is worth a card that says "your next move deals 10% less" so the player expects the penalty. It is not worth a flag change in this proposal.

## (g) Ranked backlog

All of these are **PROPOSAL**. None of them edit a pool. Sequence them so they do not collide with C01-C24 / R01-R16 or with round 23's bottom-tier rows (`zipped_strikes`, `gas_cloud`, `cinder_burst`, `ap_reserve`, `bug_payoff`, the Forkrook pool).

| # | Action | Impact | Effort | Files / rows | Depends on | Test |
|---|---|---|---|---|---|---|
| 1 | HUD: stage-only statuses draw arrows and a turn count, not a unique name | Players stop learning 12 fake keywords | M | Status icon row in `HudCardView.cs` (the `StatusIconRow`); the formatter next to `Combat2BattlefieldPresenter.Pacing.cs` | None. No CSV. | `StageStatusRendersAsArrow`: a unit with Sear Field shows Atk -1 and the words "Sear Field" are absent |
| 2 | Float text uses the template in section (d). Icons use the 12 words | Reaction headlines stay crypto; the board matches the glossary | M | Chemistry apply log in `ChemistryResolver.cs`; status icon map | 1 | `ReactionFloatNamesTheArrow`: a Jammed apply logs "Accuracy -1" and the icon id is the arrow, not a 13th glyph |
| 3 | Card text, Phase A, for the rows that R04/R02/R03/R05 do not already own | The card matches the payload | S | `Moves.csv` Description on fuel_surge, immovable_stance, verification_lock, bot_swarm, shard_partition, bug_fix, risk_spike, mev_extract, thread_lock, rally_cry, refinery, yield_cycle, proof_shield, exploit_window, lock_assets, partition_shot, kindling, isolation_tool, broadcast, signal_redirect, damage_intercept | Do not touch majority_pressure (R04), yield_spike (R02), deflation_mark (R03), Shattered's row (R05) | `CardTextMatchesPayload`: every stat named in Description is in StageChanges or the status StageEffects. This is the same assertion R04 asks for. |
| 4 | Retire Backlash cells to no status | Two dead tokens leave the board. No power change. | S | `TypeChemistryMatrix.asset` cells Burned>Bot and Bot>Mined. Leave the enum. | After R13 if the matrix is in the manifest hash. If it is not exported, it can land earlier. | `BacklashCellsApplyNoStatus`: those two attacks still get x1.2 and add zero statuses |
| 5 | Mark deprecated rows in the catalog the way C24 already plans, and stop showing them | Dead names leave the glossary | S | Statuses.csv Rekt, Offline, Overleveraged, Unsealed, Relay, and the deprecated chemistry rows. C24 already lists Overleveraged and Unsealed. | Do this as C24, not as a second edit | `DeprecatedStatusHasNoProducer`: a row with no producer has `[Deprecated]` in the display name |
| 6 | Primed pip for Staggered, Surging, Broadcast, Splinter, Damage Intercept | Next-move riders stop looking like persistent ailments | M | HUD; `IsNextActionStatus` is the list (add Broadcast only if the pip should include it; today it is not in that set, INV-14) | 1 | `PrimedPipConsumedOnUse`: after the next move, the pip is gone and the spread or the multiplier has fired once |
| 7 | Firewall uses the shield pip, with tooltip "first projectile -30%, 2 turns" | One less status name. Walls and Firewall read as the same family | S | HUD only. Do not retune `firewallProjectileMitigation`. | 1 | `FirewallStillMitigatesFirstProjectile`: first projectile is reduced, the second in the same turn is not |
| 8 | Document Defueled's owned-stage hole. Do not fix it inside the streamline. | Stops a "cleanse" from being trusted to undo Jammed | S | A test only, unless Cronus wants the fix | None | `DefueledRemovesTheStatusAndLeavesOwnedJammedStage`: Accuracy stays -1 after the status is removed. Pin the current behavior so a later fold cannot pretend Defueled undoes arrows. |
| 9 | Timed-stage field on StageChanges, only if Cronus wants the rows deleted | Lets a later patch drop carrier ids without the 2v2 buff | L | Stage parser, `ApplyMoveStageChanges`, expiry pass beside `RevertChemistryStageEffects` | After R02, R03, R05, R13. Not this pass. | `TimedStageRevertsOnTheNamedTurn`: Atk -1 is present on the next turn and gone after the authored count, and a permanent stage with no count does not revert |
| 10 | If 9 happens: Seal, DebuffCount, cleanse, and Defueled learn timed stages in the same patch | The fold does not silently buff debuffs through Seal or starve Bug Payoff | M | `BuffGate` / Seal gate, `MoveResolveProfile.CountStatuses`, `StatusProcessor.Cleanse`, Defueled | 9, and round 23's bug_payoff decision already made | `SealedBlocksATimedStageDrop` and `DebuffCountStillSeesATimedDebuffStage` |
| 11 | Bot>Glitched stays Jammed unless question 4 is a yes | Bot's live non-AP cell stays an accuracy drop instead of becoming a free drain | S | One matrix cell, only if Cronus says yes | Question 4. Default is do nothing. | `BotVersusGlitchedStillAppliesJammed` |
| 12 | Re-baseline `status_economy_v2_check.py` and the projected-meta sim's Kindled duration and ally targeting | The next agent does not re-derive COR-02 or the Kindled duration bug | S | The check scripts, not the game | After the text pass, so the new sentences are the baseline | The Kindled assertion is duration 1; an AllAllies status lands on an ally |

Rarity v2 Codex order this must not step on: C01-C12 and C18 are pool, power, and signature edits (Kreechank `bug_payoff`, Kitsauto `refined_striker`). This proposal does not touch those rows' numbers or pools. C13 / R08 is the status_resistance cleanse; Phase A does not change what cleanse removes. C19 / R02 is HODLed's peak; we wait. C20 is already in the CSV (COR-03). C21 / R03 is Burned Tokens; we wait. C22's duration is already in the CSV (COR-04); the leftover sentence is R04. C23 / R05 is Shattered's row and its stack; we do not pick a stack rule. C24 is the deprecation text; backlog 5 is that task, not a twin. R13-R16 is the manifest export; no effect-field edit before it. Round 23's bottom-tier power and AP edits are a different backlog and win if both land, as long as nobody "helps" by adding a status to Zipped Strikes, Gas Cloud, or Cinder Burst. Those proposals already say named statuses added: 0.

## (h) What works, what doesn't, what could be better

**Works.** Stat arrows. The game already has dozens of moves that say "Atk -1" with no status name, and players can read them. Cipher Lock blocking raises as well as buffs is the right shape. The recipient rule (good reaction to you, bad reaction to them) is already true on all 57 cells. Meme having no chemistry is already true. Bot's three Drained cells are a readable identity. Kindled as a 6% burn tied to one passive is a good, small rule. Recharging on the move button, including on the bench, is the right place for that timer.

**Doesn't.** A unique display name for every stage bundle. Gas Spike, FUD, Sear Field, Immovable, HODLed, Shard Partition, Bot Swarm, and 51% Attacked are arrows wearing a costume. Backlash is a costume with no arrows. Yield vs Pumped and MEV vs Drained are the same rule with two names. The catalog default duration lying about what the move applies (Yield) will keep producing cards that say 3 and do 1. Defueled does not undo the stages it claims to clean. Exploit Mark and Encrypted Seal and Immovable say things the code does not do. The permanent `StageChanges` opcode looks like a fold and plays like a buff.

**Could be better.** One formatter so the log, the float text, and the icon cannot disagree. A turn count drawn on the arrow, so "2 turns" does not require a status name to be visible. Cascade as three pips rather than a paragraph. Firewall sitting with Walls. A single Primed pip whose tooltip is the rider, instead of five consumed statuses that all mean "wait until next action." Not better: shrinking the matrix to one reaction per type, counting stages as debuffs to "fix" Kreechank, or giving Backlash a new damaging body in a readability pass.

## (i) Questions

The twelve questions at the top are the full list. Each default is what this proposal assumes if Cronus does not answer. None of the defaults change a learn pool, a rarity, or a damage number.

## Check

Script: `status_streamline_v1_check.py`. Sim: `status_streamline_v1_sim.py` (80 trials, horizon 12, seed 20261029). Tally: **66 PASS / 0 FAIL**.

| Id | Result | Evidence | Detail |
|---|---|---|---|
| INV-01 | PASS | StatusId.cs | enum ids excluding None = 65 |
| INV-02 | PASS | StatusId.cs | enum-only BridgedOut,CompressedData,DustStorm,ForkedChain,MemeSurge,NodeRelay,Reinforced |
| INV-03 | PASS | Statuses.csv | rows=58 chemistry=30 general=28 csv-only=[] |
| INV-04 | PASS | TypeChemistryMatrix.asset | cells=57 |
| INV-05 | PASS | TypeChemistryMatrix.asset | meme cells=0 |
| INV-06 | PASS | SpeciesMovePools.csv | every non-Meme type has a pooled damaging move; missing= |
| INV-07 | PASS | TypeChemistryMatrixSO.cs GetPolarity | recipient mismatches 0 |
| INV-08 | PASS | TypeChemistryMatrix.asset | distinct live reactions=19 |
| INV-09 | PASS | Moves.csv + Runtime | general with a producer=23 |
| INV-10 | PASS | derived | player-facing names=41 (19 reactions + general producers except Recharging) |
| INV-11 | PASS | TypeChemistryMatrix.asset | handoff cell lists match |
| INV-12 | PASS | derived | single-source player-facing=21: BotSwarm,Broadcast,BurnedTokens,CascadeFailure,CipherLocked,Drip,EncryptedSeal,ExploitMark,FUD,FiftyOnePercentAttacked,Firewall,GasSpike,GlitchedMind,HODLed,Immovable,Kindled,MEVExtracted,SearField,ShardPartition,Siphoned,ThreadLock |
| COR-01 | PASS | Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs:7296 | Damage Intercept is not on either move's StatusEffects; ResolveDamageRedirect applies it |
| COR-02 | PASS | Moves.csv | Yield durations by move {'rally_cry': 1, 'refinery': 2, 'yield_cycle': 3}; catalog default is 3 |
| COR-03 | PASS | Moves.csv:172 | crash_routine already applies GlitchedMind for 2 and Atk -1 (C20 data is in this tree) |
| COR-04 | PASS | Moves.csv:129,100 | C22 duration and Block type are already in the CSV; the accuracy sentence is not |
| COR-05 | PASS | StatusProcessor.cs | no HODLed-only extra Def write remains; peak is the generic per-step stage plus same-step revert (R02) |
| COR-06 | PASS | ChemistryResolver.cs:492 | Shattered already adds a Duration-2 owned Def stage; CSV row is still Instant/0; each trigger adds another instance |
| COR-07 | PASS | ChemistryResolver.cs Defueled | cleanse reverts a temporary delta and Slowed; it does not revert owned stages |
| COR-08 | PASS | DamageCalculator.cs:163 | Exploit Mark multiplies the current hit; the code does not check that the attacker is an ally |
| COR-09 | PASS | Runtime | Immovable references=0; none read it as swap immunity |
| COR-10 | PASS | ChemistryResolver/StatusProcessor/DamageCalculator/CombatResolver | Backlash engine behavior hits=0 |
| INV-13 | PASS | StatusInstance.cs IsNextActionStatus | Staggered,Surging,Splinter,Amplified,DamageIntercept |
| INV-14 | PASS | StatusInstance.cs | Broadcast and Anchored are consumed but are not next-action holds |
| INV-15 | PASS | Statuses.csv:43 | Burned Tokens is neither buff nor debuff and its Atk stage repeats |
| INV-16 | PASS | Statuses.csv:45 | Gas Spike is neither buff nor debuff |
| INV-17 | PASS | Statuses.csv:53 | Unsealed is a buff, has no producer, and the display name is not marked deprecated |
| INV-18 | PASS | Moves.csv:175 | bug_fix puts a debuff on its user |
| INV-19 | PASS | Moves.csv:129 | Majority Pressure promises accuracy; the status only has Speed -1 |
| INV-20 | PASS | Moves.csv:79 | Gain Def +2 and forced-swap immunity for 2 turns. |
| INV-21 | PASS | Statuses.csv:42 | Seal summary says debuff immunity |
| INV-22 | PASS | StatusProcessor.cs:536 | Seal's apply gate checks isDebuff only |
| INV-23 | PASS | Statuses.csv:47 | summary says Allies |
| INV-24 | PASS | Moves.csv | RechargeTurns>0 moves=16; StageChanges moves=52; ChangeStage utility=20 |
| INV-25 | PASS | MoveResolveProfile.cs:768 | DebuffCount moves=momentum_drill,script_loop,bug_payoff |
| INV-26 | PASS | UtilityStatusAI.cs:92,131 | utility status score +15 each; damaging status score +20 each; stage drops scored separately |
| INV-27 | PASS | BuffGate.cs:9 | Cipher Lock filters positive stages as well as buff statuses |
| INV-28 | PASS | snapshot Supabase/ and backend/ | supabase status/chemistry files=0; backend present=False |
| POOL-01 | PASS | proposal | learn-pool edits in this proposal = 0 |
| CHEM-01 | PASS | TypeChemistryMatrix.asset | cells already on their attacker modal=29 of 57 |
| CHEM-02 | PASS | TypeChemistryMatrix.asset | Bot cells=5 Drained=3 Jammed=1 Backlash=1 |
| CHEM-03 | PASS | TypeChemistryMatrix.asset | Burned Rugged=5 of 7 |
| CHEM-04 | PASS | derived | types whose modal is under 70% of their cells (11): Node,Gas,Block,Encrypted,Frozen,Forked,Mined,Staked,Compressed,Bot,Shard |
| CHEM-06 | PASS | derived | modal at least 70%: Burned,Glitched |
| CHEM-05 | PASS | proposal map | unmapped reactions= |
| GLOSS-01 | PASS | proposal | glossary words=12 |
| GLOSS-02 | PASS | derived | before=41 after=12 |
| BAND-00 | PASS | power_core | reference 2 AP hit=42.18 |
| BAND-fuel_surge | PASS | Moves.csv:70 | eff n/a -> n/a tier=Mythic in_band None->None |
| BAND-immovable_stance | PASS | Moves.csv:79 | eff 42.18 -> 42.18 tier=Rare in_band False->False |
| BAND-sear_field | PASS | Moves.csv:100 | eff 21.09 -> 21.09 tier=Epic in_band False->False |
| BAND-majority_pressure | PASS | Moves.csv:129 | eff 10.55 -> 10.55 tier=Epic in_band False->False |
| BAND-bot_swarm | PASS | Moves.csv:158 | eff 42.18 -> 42.18 tier=Epic in_band False->False |
| BAND-verification_lock | PASS | Moves.csv:90 | eff 65.39 -> 65.39 tier=Epic in_band False->False |
| BAND-shard_partition | PASS | Moves.csv:178 | eff 5.27 -> 5.27 tier=Epic in_band False->False |
| BAND-yield_spike | PASS | Moves.csv:145 | eff 15.62 -> 45.68 tier=Legendary in_band False->False |
| BAND-deflation_mark | PASS | Moves.csv:98 | eff 21.09 -> 21.09 tier=Rare in_band False->False |
| BAND-DROP | PASS | power_core | permanent-fold band drops=none |
| SIM-01 | PASS | /opt/cursor/artifacts/status_streamline_v1_sim.json | trials=80 moves=9 horizon=12 |
| SIM-02 | PASS | /opt/cursor/artifacts/status_streamline_v1_sim.json | flagged=immovable_stance,sear_field,majority_pressure,bot_swarm,verification_lock,shard_partition,yield_spike,deflation_mark |
| SIM-03 | PASS | projected_meta_2v2_sim.py:384; CombatResolver.cs:5681 | parent sim marks Kindled for 2; the engine uses 1; this round's sim uses 1 |
| SIM-04 | PASS | tempo_2v2_sim.py, walls_pvp_v2_sim.py | those two sims still parse MitigationWindow and do not mention BlockWindow, so this round does not use them |
| SIDE-01 | PASS | Statuses.csv | neither-flag player names=3: Defueled,BurnedTokens,GasSpike |
| SIDE-02 | PASS | Statuses.csv | isDebuff player names=24 |
| SIDE-03 | PASS | Combat2BattlefieldPresenter.Pacing.cs:435 | combat text uses the status display name |
| GLOSS-03 | PASS | proposal | {'FOLD': 19, 'KEEP': 9, 'MERGE': 12, 'RETIRE': 1} |
