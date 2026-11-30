Superseded 2026-10-31: Signature is the only chemistry mode. The four pair overrides are removed. Legacy chemistry is gone. Prime and Surge stay off.
# STATUS_REACTIONS_STREAMLINE_PROPOSALS_V2

**PROPOSAL. Suggestions only.** No code or data was changed. Date 2026-10-29. Nothing here records a decision for Cronus.

Brief: [STATUS_REACTIONS_STREAMLINE_HANDOFF.md](STATUS_REACTIONS_STREAMLINE_HANDOFF.md). Builds on [STATUS_REACTIONS_STREAMLINE_V1.md](STATUS_REACTIONS_STREAMLINE_V1.md) (66 PASS inventory check) and [STATUS_REACTIONS_STREAMLINE_PROPOSALS_V1.md](STATUS_REACTIONS_STREAMLINE_PROPOSALS_V1.md). This pass re-reads the live combat runtime and HUD (`ChemistryResolver`, `StatusProcessor`, `DamageCalculator`, `CombatResolver`, `HudCardView`, `ChemistryStatusPresentation`, `CombatWallPopupLabelUtility`) and applies that reading to the handoff inventory.

Goal from Cronus: battles that are fun and dynamic enough for competitive players, and simple enough for casual players to read. His concern, in his words: a heap of effects and reactions that are hard to track, including one-time applications that would be clearer as move text than as a new named status.

## How to read this document

Four parts, in order:

1. How combat actually resolves today, and four codebase findings that explain the tracking problem.
2. Three directions for statuses and chemistry, each with mechanics, player read, and competitive use.
3. A side-by-side of those directions.
4. One umbrella for the player-facing language, shipped in phases. The chemistry rules can change later, behind a flag.

---

## Part 1. Full combat system analysis, applied to the handoff

### 1. How Chainbound combat works under the hood

**2v2 turn loop and action queue (`CombatResolver.cs`).** Both teams field 2 active Chainlings (4 on the board) and submit 1 action per active slot. Resolution order is swaps (by Speed), then PRIOR moves (by Speed), then standard actions (by Speed). Each Chainling regenerates AP at the start of the turn (`StatusProcessor.ProcessStartOfTurn`, `apPerTurn`; the handoff and the resolution spec treat this as +2, hard cap 10). Moves cost 1-4 AP. Loadout is 4 move slots, plus 1 per rebirth (max 9).

**Fast time-to-kill.** Per `Docs/Combat/Design/STATUS_ECONOMY_AND_PRODUCER_GAPS_V2.md` (`VAL-10`), at real median HP (124), two reference 2 AP attacks KO a Chainling in about 2.47 turns. A 3-tick ramp (`Rugged`, `HODLed`, `Corroded`) or an end-of-turn AP drain against a fighter who already spent their bank (`Drained`, `MEV Extracted`) often fails to deliver its paper value. The tempo analysis cited in `STATUS_REACTIONS_STREAMLINE_PROPOSALS_V1.md` matches this: fragile bodies die to a 2 AP Rare hit on turns 1-2, and 4 AP heavies come online on turn 2. What decides games is this turn and next turn: speed order, AP on the next turn, whether the next hit lands, and whether the target can be swapped or protected.

**Damage and mitigation (`DamageCalculator.cs`, roughly lines 126-216).**

- Base damage is power times Atk/Def (stage-scaled) times the level factor times a roll, then STAB, then chemistry (advantage x1.2, resisted x0.8), then crit (x1.5).
- Consumed next-move riders multiply after that: `Staggered` (about -10%), `Surging` (about +25%), `Amplified` (x2). `ExploitMark` then multiplies incoming damage (about x1.15) with no ally check (`DamageCalculator.cs:161-170`).
- Mitigation sources (`BlockWindow`, `Firewall`, passives) stack multiplicatively. Each source caps at 30%, and at least 10% of the damage gets through. Walls absorb by hit count. Multi-hit breaks walls.

**Chemistry (`ChemistryResolver.Resolve`, lines 36-154).**

- 13 typed types plus Meme (0 cells). The matrix holds 57 directed advantage cells. Every current species is mono-type, so a filled cell is a pure advantage and the reverse cell is a pure resist. Dual-type evaluation exists and collapses to one relation; nothing in the live roster uses it.
- There is no reaction roll. If the relation is Advantage and a cell is selected, that cell's one `ChemistryOutput` applies (`ChemistryResolver.cs` around the relation check near line 108). The cap is one attacker reaction and one defender reaction per action.
- Recipient rule, already true on every cell: beneficial and hybrid reactions go to the attacker; harmful reactions go to the defender (`TypeChemistryMatrixSO.cs` `IsRecipientValid`, lines 153-161). Meme has no chemistry.
- Gates: `EncryptedSeal` blocks a reaction whose row has `isDebuff` (`ChemistryResolver.cs:248`). `CipherLocked` blocks buff reactions through `BuffGate` (`ChemistryResolver.cs:271`, `BuffGate.cs`). Stat-stage drops still land through Seal. Positive stages are blocked by Cipher Lock.

**The status layer, in the handoff's own counts.**

| Fact | Count | What it means for the player |
|---|---|---|
| Named effects on the board | 41 (19 reactions + 22 general, excluding Recharging) | Too many names to learn in one match |
| Effects with exactly one producer | 21 | Mostly one move, passive, or cell dressed up as a status |
| Reachable only through Candy | 13 general statuses | Many players never meet them, then meet them in PvP |
| Effects that are only stat arrows | about 14 (handoff class a, plus near-duplicates in class b) | Players already have a language for this: the 52 moves that write `StageChanges` directly |
| Ongoing rules worth a word | about 15 (handoff class c) | The real vocabulary |
| Text vs code mismatches | 8 | The card says something the resolver does not do |

Server counterpart: none. Combat resolves in the Unity client. Any model has to say what it costs to port later. Status ids are referenced by the battle-service manifest. This proposal never renumbers them. Retire, alias, or mark `[Deprecated]`.

### 2. Four critical codebase findings

The 41 names are a symptom. Four facts in the runtime and the HUD explain why the board feels like a heap. Two of them are easy to miss if the pass only reads `Statuses.csv`.

#### Finding A. The phantom HUD

Active statuses and stat stages are not drawn on the Chainling card.

`HudCardView` creates a `StatusIconRow`, and `BindChainling` only fills the wall/barrier chip:

```csharp
// HudCardView.BindChainling — Assets/Scripts/Combat/Runtime/UI/UGUI/HudCardView.cs
UpdateVitals(instance.displayHP, instance.EffectiveMaxHP, instance.displayAP, CombatConstants.AP_CAP);
SetBlockStatusChip(CombatWallPopupLabelUtility.FormatHolderChip(instance));
SetKO(!instance.isAlive);
```

`ChemistryStatusPresentation.GetCompactBehavior` prints a parenthetical rule for 6 of the 41 statuses (`Firewall`, `Slowed`, `Kindled`, `CascadeFailure`, `Splinter`, `Isolated`). Everything else floats as a display name, or as `FAMILY · NAME`, and then leaves the card.

```csharp
// ChemistryStatusPresentation.GetCompactBehavior
// Assets/Scripts/Combat/Runtime/Presentation/ChemistryStatusPresentation.cs
case StatusId.Firewall:       return "PROJECTILE -30%";
case StatusId.Slowed:         return "SPD -2";
case StatusId.Kindled:        return "6% BURN";
case StatusId.CascadeFailure: return "3 = 25% MAXHP";
case StatusId.Splinter:       return "65% SPREAD / +15% SOLO";
case StatusId.Isolated:       return "NO ALLY SUPPORT";
default:                      return string.Empty;
```

When `51% Attacked`, `Bot Swarm`, `FUD`, `Dusted`, or `Jammed` lands, the player sees a crypto name in float text and then has to remember the remaining turns. The persistent card still shows HP, AP, stars, type, and a wall chip. That is the tracking problem Cronus described, before any new keyword is invented.

#### Finding B. The walls already solved this

`CombatWallPopupLabelUtility` is the pattern to copy.

- Moves keep flavor names (`Ember Wall`, `Ice Wall`, `Blockade`, `Lattice Guard`).
- The move card badge is a grammar: `WALL · GREATER · PRIOR`, `BARRIER · MID`.
- The HUD chip is parameterized: `WALL 50% · MELEE · 2 hits · 2 turns` (`FormatHolderChip`).
- No unique status id was created per wall move.

Cronus's request maps onto that pattern directly. A one-shot or a stat bundle is card text plus a chip. A keyword exists only when the rule cannot be drawn as an arrow, a shield, or a single line.

#### Finding C. Three stage lifetimes in one processor

Stat changes currently live in three buckets that do not share expiry, cleanse, or swap behavior.

1. **Permanent `StageChanges`.** 52 moves. `ApplyMoveStageChanges` writes a stage and leaves it. `V1` simulated folding a timed status into this opcode: the permanent side wins the forced-open mirrors by a wide margin (`immovable_stance`, `sear_field`, `majority_pressure`, `bot_swarm`, `verification_lock`, `shard_partition`, `yield_spike`, `deflation_mark`). That fold is a buff. Do not ship it.
2. **Owned stage deltas** (`StatusInstance.ownedStageDeltas`). Used by apply-once rows (`Jammed`, `Dusted`, `FUD`, `Immovable`, `Sear Field`, and similar) and by repeating end-step ramps (`Corroded`, `HODLed`). Expiry and `Cleanse` call `RevertChemistryStageEffects`. Two holes remain. `Defueled` (`ChemistryResolver.cs` around 500-529) reverts `hasTemporaryStageDelta` and `Slowed`, and leaves owned stages in place (`V1` COR-07). Swap-out (`CombatResolver.ResetChemistrySwapState`, around 7098) removes `CascadeFailure` and `CipherLocked` only, so owned stages survive a swap (`STATUS_ECONOMY` TIME-08).
3. **Temporary stage deltas** (`hasTemporaryStageDelta`). Used by `FOMO` and `Slowed`, specifically so `Defueled` can see them. That is a special case, not a model.

`Shattered` is the sharpest example of the split. The CSV row is `Instant` / duration 0. The resolver chips 8% current HP (cannot KO) and then adds a Duration-2 instance that owns a Def -1, and each trigger adds another instance, so the drops stack (`ChemistryResolver.cs` around 485-497; `V1` COR-06 / R05).

#### Finding D. Three timing hacks for "one turn"

End-of-turn ticks run at the end of the round (`StatusProcessor.ProcessEndOfTurn`). A duration-1 status applied by a slower Chainling can expire before the next action queue. The engine papers over that in three different ways.

1. **`StatusInstance.IsNextActionStatus`** (`StatusInstance.cs:155-161`) holds `Staggered`, `Surging`, `Splinter`, `Amplified`, and `DamageIntercept` through the granting turn's end tick. `Broadcast` and `Anchored` are consumed next-action effects and are **not** in that list (`V1` INV-14). They survive by padded catalog durations (Broadcast consumed 2, Anchored consumed 3).
2. **`CombatResolver.IsTurnStartPendingStatus`** (`CombatResolver.cs` around 4310) queues `FrozenAssets` and `ThreadLock` onto `pendingTurnStartStatuses` so they apply at the start of the next turn.
3. **Unprotected duration 1.** `BotSwarm` (and, in older notes, `Sear Field` / `51% Attacked` before their duration edits) is real only if someone still acts after the apply. `STATUS_ECONOMY` `VAL-07` and `VAL-08` measure the queue miss. `ThreadLock` adds a further recast gap: on expiry, `threadLockBlockedUntilTurn = turn + 2`.

A readability pass that only renames icons leaves these three clocks in place. Players still cannot tell whether "1 turn" means "rest of this round," "until they act," or "queued for next turn start."

### 3. Critique of V1 and PROPOSALS_V1

Both earlier passes are useful. They disagree with each other, and each misses part of the runtime.

| Dimension | `STATUS_REACTIONS_STREAMLINE_V1.md` | `STATUS_REACTIONS_STREAMLINE_PROPOSALS_V1.md` | This proposal |
|---|---|---|---|
| Core approach | Conservative text and HUD pass. Keep all 57 cells and all status rows. 12 words, arrows, one Primed pip, existing shield pip. Phase A changes descriptions only. | Ladder A then B then C. A adds one ailment slot and tiers. B rewrites 37 of 57 cells so each type has one signature. C adds a Mark and a Chain detonation. | One language umbrella first (chips, preview, one clock). Chemistry identity second, with a wall-breaker exception so types do not become copies of each other. Combo layer last, in the harness. |
| What it gets right | The permanent-stage fold is illegal. The 2v2 mirror is the test that sees duration. R13, rarity bands, and learn pools stay untouched in the text pass. Backlash stays retired. | The 57-cell prediction problem is real. The target preview chip is the highest-value UI idea in either doc. Crypto headline plus plain body is the right float-text split. | Keep V1's safety on folds, bands, and ids. Keep PROPOSALS_V1's preview chip and the "name a rule only if it cannot be drawn" rule. |
| Where it falls short | The chart stays 57 arbitrary outputs. Even with 12 icons, a competitive player still memorizes which Node cell pumps, defuels, anchors, or dusts. The HUD finding (cards do not show statuses) is implied, not treated as the first bug. | Direction A's "different ailment fizzles" punishes 2v2 focus fire, because reactions are automatic on every advantage hit, not a chosen move. Direction B's modal-or-signature collapse deletes role counters (Burned into Staked as Isolated; Glitched into Block as Cascade). V1 rejected one-signature-per-type for coverage (29 of 57 cells already match the modal; 11 types under 70%). That test measures rewrite size. It does not by itself prove signatures are unreadable. It does prove a naive modal collapse makes Gas, Encrypted, and Frozen all "Jammed." | Predictability comes from a preview plus a small set of type headlines, with explicit exceptions for walls. The ailment slot, if it exists, must pay the ally who brought a different keyword. |

`V1`'s glossary (Burn, Leak, Charged, Drained, Anchored, Isolated, Trapped, Glitched, Sealed, Locked, Exposed, Regen) is the right size. `PROPOSALS_V1`'s 11-word set is the same family with Anchored and Leak moved onto pips or kept as words. This document does not invent a thirteenth vocabulary. It changes what those words are allowed to represent, and what the board is required to draw.

---

## Part 2. Three directions

They share a floor (Part 4). They differ in how much of the 57-cell chart changes, and in where competitive skill is allowed to live.

Reference games, used as lessons only:

| Game | What it does with statuses and type effects | Lesson for Chainbound |
|---|---|---|
| Pokemon mainline, VGC doubles, Pokemon Champions (same battle rules) | One major status per Pokemon. It does not stack with a second major status. Minor effects (Taunt, Encore, Leech Seed, confusion) are move text. Stages are arrows. The type chart changes damage. Doubles depth is redirection, speed control, Protect, and Fake Out. | One slot keeps per-unit tracking small. Speed control and redirection are the doubles headline, and Chainbound already has Slowed, Damage Intercept, and walls. A fizzle rule copied from Pokemon is a poor fit when the status is an automatic reaction rather than a chosen move. |
| Cassette Beasts | Closest ancestor. AP, melee/ranged split, a type chart that applies a status or changes type, and stat buffs as timed statuses. | If reactions are automatic, show them before commit. Pick one model for timed stat changes. Parameterized chips beat a unique name per bundle. |
| Temtem | Doubles by default. Stamina, a short condition list, and synergy techniques that pay off when the ally is a given type. | Ally-type payoff can live on the card. A short condition list is enough for a competitive scene. |
| Honkai: Star Rail | Each of 7 elements has exactly one break effect. The matchup decides whether; the element decides what. | One signature per type is learnable in a session. Chainbound's wall types are the reason a pure signature chart deletes useful exceptions. |
| Genshin / Genius Invokation TCG, and SMT press-turn games | An aura or a weakness hit sets up a second action that detonates for tempo or burst. | Two-step chemistry is a plan. It also adds burst. Chainbound fights already end on turns 1-2, so the payoff has to be tempo or a consumed prime, and it has to be measured. |
| Slay the Spire | A handful of keywords, a number on the icon, and intents shown before you commit. | Keyword plus number. Telegraphing creates decisions without new rules. PvE-only intents are a tutorial tool, never a PvP rule. |
| Siralim / Monster Sanctuary | Hundreds of traits. Specialists love it. Most players cannot read a board. | Depth should come from combining a few rules. |

```mermaid
flowchart TD
    subgraph Today["Current state: 41 named effects"]
        T1["14 costume stage bundles\nSear Field, FUD, Dusted, Jammed, and similar"]
        T2["6 next-action riders\nSurging, Staggered, Splinter, Broadcast, and similar"]
        T3["Ongoing rules plus 57 matrix cells\n19 reactions across those cells"]
    end

    subgraph Umbrella["Shared floor: Combat Effects v2"]
        U1["Timed stat chips\nAtk down 1 for 2 turns"]
        U2["Stance and shield chips\nnext-action riders plus walls"]
        U3["Target preview before commit\nadvantage, resist, and the reaction"]
    end

    Today --> Umbrella
    Umbrella --> P1["Path 1. Parameterized grammar\nCassette Beasts and the walls chip\n10 keywords, 57 cells unchanged"]
    Umbrella --> P2["Path 2. Role signatures and a cash-in slot\nVGC plus Star Rail\n13 headlines, wall-breaker exceptions"]
    Umbrella --> P3["Path 3. Prime and Surge\nGenshin TCG and doubles tempo\n7 families already in ChemistryStatusRules"]
```

### Path 1. Tactical grammar and parameterized riders

**References.** Cassette Beasts (timed stats, visible chemistry) and Chainbound's own wall chip (`WALL 50% · MELEE · 2 hits · 2 turns`).

**Pitch.** Keep the 57-cell outputs. Stop teaching stat bundles and one-turn riders as named statuses. The player learns 3 chip grammars and about 10 keywords. Competitive planning comes from the target preview, which prints the cell before AP is spent. This is V1's Phase A plus the HUD that Phase A assumed, and it refuses the permanent-stage fold V1 already disproved.

#### Mechanics and data

1. **Timed stat chips replace costume statuses (about 14 names leave the glossary).**
   - `Sear Field`, `51% Attacked`, `Bot Swarm`, `FUD`, `Gas Spike`, `Immovable`, `HODLed`, `Shard Partition`, `Burned Tokens`'s Atk line, `Jammed`, `Dusted`, `Slowed`, `Corroded`, and the Def half of `Shattered` draw as chips: `ATK down 1 · 2 turns`, `SPD down 2 · 2 turns`, `DEF up 2 · 2 turns`.
   - The status id can stay as an alias until a timed-stage field exists (`V1` backlog item 9: a turn count on `StageChanges` that reverts the way an owned stage reverts today). Deleting the row and writing today's permanent `StageChanges` is the fold the mirror rejected.
   - Duration-1 debuffs that are meant to matter on the next action use the same hold-through-grant rule as `Surging`, so `Bot Swarm` stops missing the queue when the applier is slower than the target.
2. **Next-action riders become one Primed chip and the shield chip that already exists.**
   - `Surging`, `Staggered`, `Broadcast`, `Splinter`, `Anchored`, and `Damage Intercept` are "the next action," held through the granting turn, consumed on use.
   - `Broadcast` and `Anchored` join `IsNextActionStatus`. Their padded durations stop being the clock.
   - `Firewall` sits with walls: shield chip, tooltip "first projectile -30%, 2 turns."
   - Card text is the rider: "Your next hit deals 25% more." "The foe's next move must be single-target."
3. **About 10 keywords for rules that cannot be drawn.**
   - AP: `Charged` (+1 AP at end step; `Pumped` and `Yield`), `Drained` (-1 AP at end step; chemistry `Drained` and `MEV Extracted`). `Thread Lock` is a lock badge on that family (cannot gain AP), not an eleventh icon, matching V1's default.
   - Damage over time and sustain: `Burn` (flat 6% Kindled, or escalating Rugged, tooltip says which), `Leak` (10% max HP to act on that side), `Regen` (Drip's 6% end-step heal, or Siphoned's 25% of damage dealt; one icon, tooltip says which).
   - Control, gates, vulnerability: `Trapped` (`Frozen Assets`), `Isolated`, `Glitched`, `Exposed` (`Exploit Mark`, text fixed to "any attacker"), `Sealed`, `Locked`.
   - Not words: `Recharging` (timer on the move button), `Defueled` (float line "cleaned one reaction"), `Cascade Failure` (3 pips on that one cell if it is kept), `Backlash` (retired; no body).

#### How players read it

**Casual.** After one match the card shows four kinds of mark: a wall/shield chip, a primed chip, stat chips with a turn count, and a short list of red or green words. Float text keeps the crypto headline and then the plain rule: `Rugged! Burn, 3 turns.` `Jammed! Accuracy -1 for 2 turns.`

**Competitive.** The 19 underlying reactions are still spread over 57 cells, so the preview is part of the path, not a nice-to-have. On target select, each foe shows the relation and the output: advantage and `Drained`, resist and no status, or neutral. The player plans the next hit from the chip. They do not memorize the matrix. The AI can score the same read-only call.

**What this path does not do.** It does not make "Bot drains, Frozen slows" true. A player who wants type identity still has to read the preview every time. That is acceptable for a first ship, and it is the reason Paths 2 and 3 exist.

#### Migration, balance, server

| System | Change |
|---|---|
| `Statuses.csv` / `StatusId` | No renumbering. Costume rows stay as aliases that the HUD renders as chips. Merged names (`Yield`/`Pumped`, `MEV`/`Drained`, `Kindled`/`Rugged`) share an icon and keep their ids. Dead rows and the 7 enum-only ids get `[Deprecated]` and no new producers. |
| Engine in the first slice | None, if the slice is formatter, card `Description`, icon map, and preview. Gameplay unchanged. Eff/AP unchanged because the pricer still reads the same payloads. |
| Engine if rows are later deleted | Timed-stage field, and in the same patch: Seal, `DebuffCountAtLeast`, cleanse, and `Defueled` learn timed stages (`V1` backlog 9 and 10). |
| Cleanse / reflect | Phase-1 display leaves cleanse on general debuff ids. A later fold teaches cleanse to revert one timed negative stage, or the id stays. |
| Debuff-count riders | `momentum_drill`, `script_loop`, `bug_payoff` keep counting `isDebuff` rows. Do not count lowered stats in this path. V1's default was "no," and round 23 measured the Kreechank change as about nothing. |
| AI | `UtilityStatusAI` adds a flat +15 per utility status and +20 per damaging-move status (`UtilityStatusAI.cs` around 92 and 131). A display rename does not change that score. Deleting `StatusEffects` does. Leave the AI alone in the text pass. |
| Manifest | Description-only edits can land before R13. `StatusEffects` and matrix edits wait if they change the manifest hash. |
| Server port | Small: 10 keyword bodies, chip payloads that are stages plus a turn count, one preview function. |

**Balance.** Display-only. No move leaves its rarity band because no payload changes. Known text bugs stay with their owners: R02 HODLed peak, R03 Burned Tokens, R04 majority_pressure accuracy sentence, R05 Shattered stacking. This path does not open a second edit on those rows.

### Path 2. Role-signature chemistry and a cash-in slot

**References.** Honkai: Star Rail (one break effect per element), Pokemon VGC / Champions (one major status, readable type immunities), Temtem (deterministic durations). This path keeps PROPOSALS_V1's "the type decides what fires" idea and changes the two rules that fight 2v2.

**Pitch.** A casual player learns one sentence per type, printed on the type badge: "Bot drains. Frozen slows. Burned burns." A competitive player builds a pair around those headlines and around one allowed exception: when the defender is a wall type, the cell may fire a wall-breaker instead of the signature. The 57 cells keep their positions and their x1.2 / x0.8 graph. Outputs change. The preview chip from Path 1 still prints the result, so nobody has to trust memory on the exception cells.

V1 rejected "replace every cell with the attacker's most common reaction" because modal coverage is 29 of 57 and 11 types sit under 70%. That rejection still holds for a **modal** collapse: Gas, Encrypted, and Frozen would all become Jammed, and Node's modal is a single Defueled cell. Path 2 does not use the modal. It assigns a distinct, on-theme headline, and it keeps a wall-breaker cell where the type profile already depends on one (`COMBAT_TypeProfiles.md`: walls win by anchoring and sustain; aggressors convert coverage into pressure).

#### Mechanics and data

**Signature rule.** Each of the 13 typed types has one signature. Good effects still go to the attacker's side. Harmful effects still go to the defender. Meme stays empty.

**Wall-breaker rule.** `Block` and `Staked` are the wall-forward types (3 wins, 5 weaknesses in the type-profile targets). A type may keep one non-signature output when the defender is `Block` or `Staked`, if that output is the type's answer to a wall. The preview badges it (a cracked-shield mark plus the plain rule). Every other advantage cell of that type uses the signature. That is the difference from PROPOSALS_V1 Direction B, which rewrote Isolated, Cascade, and similar into the signature and then had to ask whether those words still had a producer.

**AP denial that works in a 2-turn fight.** `STATUS_ECONOMY` `VAL-02` and `VAL-03`: a fighter who spends the 2 AP they regen loses 0 AP to end-step `Drained` and `MEV Extracted`. The drain still delays a 4 AP heavy from turn 2 to turn 3, which is real, and it is invisible. Path 2 changes the **body** of `Drained` (proposal): next turn's start-of-turn regen is 1 instead of 2, for the printed duration, or the next move costs +1 AP (the engine already has `NextMoveAPSurcharge` on `verification_lock`). Surcharges do not stack past +1. End-step drain of an empty bank stops being the headline effect. This is a power change. It needs the pricer and the 2v2 sim. It is named here because the current drain is the effect competitive players cannot see working.

**One major ailment, with cash-in instead of fizzle.** Major ailments, proposal: `Burn`, `Drained`, `Isolated`, `Exposed`, `Glitched`, `Leak`. A Chainling holds at most one.

- The same ailment again refreshes and can step to tier II (cap II), same idea as PROPOSALS_V1.
- A **different** major ailment does not fizzle. It overwrites, and it immediately pays one remaining tick of the old ailment (Burn's 6% as a chip, Drained's missing regen as an immediate -1 if the bank can pay, and so on). Advantage damage still applies.
- Why this is the 2v2 rule: reactions are automatic. If ally 1 is Burned and ally 2 is Bot, both will hit the same weakness target on purpose. A fizzle line ("Already Burned") tells the second player their chemistry did nothing. A cash-in tells them the focus fire converted the setup. Pokemon can fizzle because the second status move was a choice. Chainbound cannot copy that choice structure while chemistry fires on every advantage hit.

**Optional, Pokemon-style (practical).** A type is immune to its own signature from chemistry. Under mono-typing, cells never pair a type with itself, so this matters when a move or modifier applies the same keyword. One sentence on the type badge.

#### The 13 signatures (proposal)

Choices follow `COMBAT_TypeProfiles.md` and prefer an effect that changes the next action. Wall-breaker cells are the only outputs that are allowed to differ.

| Type | Float headline | Signature (plain rule) | Grammar | Who | Wall-breaker exception | Why this type |
|---|---|---|---|---|---|---|
| Node | "Synced!" | Ally (or self, if no ally) gains Charged once: +1 AP at end step | Charged | Attacker's side | none | Team coordinator. The one signature that feeds the partner. PROPOSALS_V1 asked to widen "good goes to the attacker" to "good goes to the attacker's side." This path says yes, for Node only. |
| Gas | "Gas Spike!" | Target's next move costs +1 AP | Red primed chip, Taxed | Defender | vs Staked: Isolated, 2 turns | Fees. Anti-sustain into the leech wall. Surcharge does not stack with `verification_lock` past +1. |
| Block | "Anchored!" | Target's next move must be single-target | Red primed chip | Defender | none | Already 2 of Block's 3 cells. Anti-spread wall. |
| Encrypted | "Jammed!" | Accuracy -1 for 2 turns | Stat chip | Defender | none | Hidden target. Already 2 of 4 cells. Alternative, if sims want more lock: Locked for 1 turn. |
| Burned | "Rugged!" | Burn, 6% max HP per end step, 2 turns. Tier II 12% on reapply. Escalation past that retires. | Ailment | Defender | vs Staked: Isolated, 2 turns | Already 5 of 7 cells are Rugged. Isolated into Staked stays, because it is the anti-sustain answer in the type profile. |
| Frozen | "Frozen!" | Speed -2 for 2 turns | Stat chip | Defender | none | Speed control in a turn-1-2 meta. Watch Frozen into Shard. Drop to -1 if the sweep runs hot. |
| Forked | "Splinter!" | Next damaging move spreads at 65%; one foe takes +15% | Yellow primed chip | Attacker | none | Already 2 of 4 cells. A fork splits. |
| Mined | "Block Reward!" | Charged once (+1 AP at end step) | Charged | Attacker | vs Block: Shattered (8% current HP, cannot KO, Def -1 for 2 turns, no extra stacks) | Mining pays. The Block cell keeps the armor break. One-shot Charged is weaker than Pumped's 3 ticks on purpose. |
| Staked | "Drip!" | Regen 6% max HP per end step, 2 turns | Boon | Attacker | none | Staking yield. Siphoned's lifesteal can remain the tooltip variant on the Shard cell or fold into the same Regen icon. |
| Compressed | "Compressed!" | Next move costs -1 AP (minimum 0, and not on recharge moves) | Yellow primed chip | Attacker | none | The quiet type gets an identity. Mirror of Gas. Discount needs a signed hook: today's surcharge clamps at 0 (`PROPOSALS_V1` verification note). |
| Bot | "Drained!" | Regen next turn is -1, for 2 turns (the body change above) | Ailment | Defender | none | Already 3 of 5 cells. Backlash into Mined retires. Jammed into Glitched becomes Drained unless Cronus keeps that one accuracy cell. |
| Glitched | "Exploited!" | Exposed, +15% damage taken, 2 turns | Ailment | Defender | vs Block: Cascade Failure kept as the 3-pip, or Exposed if Cascade moves to a passive | Found bug. The Block cell is Glitched's burst. PROPOSALS_V1 retired it from chemistry and offered a passive later. This path keeps it as the wall-breaker until that passive exists. |
| Shard | "Shattered!" | 8% current HP (cannot KO) and Def -1 for 2 turns, refresh, no extra stack | Chip + stat chip | Defender | none | Already 3 of 6 cells. The no-stack rule is the R05 fix for this output. Drop the chip to 5% if the sweep runs hot. |
| Meme | — | No chemistry | — | — | — | Out of this pass. |

Under this chart, chemistry's on-board words are Burn, Drained, Exposed, Charged, Regen, plus stat chips and primed chips. Move-only words stay Glitched, Trapped, Sealed, Locked. Isolated and Leak stay in the glossary because wall-breaker cells and any move that already wants them still produce them. They do not need a rescue producer the way they do in a pure signature rewrite.

**Rough cell movement.** PROPOSALS_V1 counted 20 cells kept and 37 changed under a strict signature list. Path 2 keeps those signature assignments and additionally keeps the wall-breaker cells called out above (Burned→Staked Isolated, Gas→Staked Isolated, Mined→Block Shattered, Glitched→Block Cascade). Expect on the order of 30 cells to change output and the rest to keep their current reaction. Exact kept-cell tally belongs in a matrix diff before anyone edits `TypeChemistryMatrix.asset`. No cell changes position or damage factor.

#### How players read it

**Casual.** The type badge tooltip and the Archive line are one sentence: "Signature: Drained (next turn gains 1 less AP)." Hitting a weakness does that thing. The preview still shows it, including the cracked-shield line when the exception fires: advantage, Isolated, "allies cannot help this target."

**Competitive.** Team building is "which two signatures do we bring," plus coverage into Block and Staked. Node feeding the partner's heavy, Frozen cutting Crackett's speed, Bot cutting next turn's regen, and Burned isolating a Staked wall are all readable without a 57-cell chart. Sequencing matters because the cash-in pays the second hitter. Swapping still clears Cascade and Cipher Lock, as it does today; extending swap-clear to the major ailment is a separate toggle and should be simulated before it is assumed.

**Float and color.** Crypto headline, plain body, same as Path 1. Red ailment, blue AP, green boon, gold gate, amber primed chip. One formatter builds the HUD tooltip, the float, the log, and the card, so the 8 text-versus-code mismatches cannot regrow.

#### Migration, balance, server

| System | Change |
|---|---|
| Matrix | Output edits behind `chemistryOutputMode: Legacy / Signature` so `Combat2_TestHarness` can compare both. Wait for R13 if the matrix is in the manifest hash. |
| New or reused bodies | Taxed reuses `NextMoveAPSurcharge`. Discount needs a signed field. Node's ally recipient is a new recipient in `TypeChemistryMatrixSO` (today the enum is Defender or Attacker only). Exposed reuses the Exploit Mark damage path. Drained's regen cut is a change to the end-step AP body, shared by MEV. |
| Status ids | New ids only for bodies that do not exist (Taxed, Discount, a chemistry Exposed alias if the general id cannot be reused). Taken from free numbers. Retired reaction ids stay reserved. |
| Moves | `isolation_tool` (`ApplyChemistryStatus:Anchored`) still works. Tripwire's Slowed still works. `kindling` points at Burn. |
| Seal / Lock | Taxed, Exposed, Burn, Drained, Isolated are harmful (Seal stops them). Synced, Charged, Discount, Splinter, Regen are boons (Lock stops them). |
| AI | Score = damage times factor plus signature value, using the preview call. Cash-in is worth the tick it pays. A fizzle is worth 0, and this path tries not to fizzle. |
| Sims | Per-type Legacy vs Signature sweep after the projected-meta sim's Kindled duration and ally-target bugs are fixed (`V1` SIM-03). |
| Server port | 13 signature bodies, the keyword table, one slot rule, one cash-in tick. Still a small rule table. Larger than Path 1. Smaller than Path 3. |

**Balance risks (type level; the pricer reads move rows, so a matrix-only edit does not by itself move an eff/AP band).**

| Type | Direction | Watch |
|---|---|---|
| Burned | Nerf on the Rugged cells if escalation (about 6.25% then 12.5% then 18.75%) becomes Burn 6% / 12% | Cinislug and `kindling`. Burned is the widest attacker. The Isolated wall-breaker is the compensation into Staked. |
| Frozen | Buff. Speed -2 on most of 5 cells | Turn-1-2 KOs. Frozen into Shard. |
| Gas | Buff in denial if Taxed replaces Jammed, Pumped, Drained, Isolated on non-wall cells | Stacking with `verification_lock`. Cap at +1. |
| Compressed | Buff, from almost no identity to a tempo discount | 0 AP spam. Floor at 0. Skip recharge moves. |
| Node / Mined | Pumped's 3 ticks become one Charged, except Mined→Block stays Shattered | Node feeding Validape's Hammer Sync a turn early. |
| Bot | More Drained cells if Jammed and Backlash fold in | Combined with Gas Taxed. Check the AP floor notes in the status-economy doc. |
| Glitched | Corroded ramp becomes Exposed, Cascade stays on Block | If Cascade later moves to a passive, this cell becomes Exposed in the same pass. |
| Shard | More Shattered cells | Already an aggressor. Chip 8% to 5% is the lever. |
| Drained body | End-step -1 becomes regen -1 or a surcharge | This **does** re-price anything whose payload is Drained or MEV. Name `mev_extract` (Rare) and any future pool move. Run the pricer. Bands: Rare 22-25.5. |

`proof_shield` only moves if Sealed starts blocking stat drops in the same release. That is an umbrella rule (Part 4), not a matrix rule. If it ships, Uncommon 2 AP (band 18.25-22) may need a turn-count cut or a step to Rare.

### Path 3. 2v2 resonance: Prime and Surge

**References.** Cassette Beasts (chemistry as a combo, not only a damage factor), Genshin / Genius Invokation (aura, then a second element detonates), SMT press-turn (a weakness hit generates team tempo immediately).

**Pitch.** Path 1 makes the board readable. Path 2 makes the chart learnable. Path 3 asks a different question: in a fight that lasts about 2.5 turns, should chemistry leave a 3-turn passenger at all? This path uses the seven core families already enumerated in `ChemistryStatusRules.GetFamily` (`Liquidity`, `Volatility`, `Latency`, `Structure`, `Exposure`, `Sustain`, `Contagion`) as a two-step prime. The prime is visible. The follow-up spends it for an immediate 2v2 effect, so the HUD clears itself.

**Label: speculative.** Prototype in `Combat2_TestHarness` behind `enableChainMarks` (or a sibling flag). Ship only if the turn-1-2 KO rate does not rise and the AI can sequence. This is the same caution PROPOSALS_V1 put on Direction C, and it is stricter here because the payoff is immediate.

#### Mechanics (proposal)

1. **Prime.** An advantage hit applies its Path 1 or Path 2 output **and** stamps the defender with the attacker's chemistry family glyph. One prime per target. A newer prime replaces the old one. It lasts until the end of the next turn. Swapping out clears it. The swap hook already exists for Cascade and Cipher Lock (`ResetChemistrySwapState`).
2. **Surge.** A damaging hit from a **different** Chainling (normally the ally), of a **different** type, that is not resisted, against a primed target, consumes the prime. At most one surge per target per turn. A Chainling does not detonate its own prime, so the combo wants two actors or a later turn.
3. **Payoff, by family.** Immediate, not a new 3-turn status.
   - Liquidity: steal 1 AP onto the detonator's team, or +1 AP to the detonator if the target bank is empty.
   - Volatility: if the target has Burn, deal that tick now (about 6% or 12% max HP) and consume the Burn. If there is no Burn, a small chip (proposal: 6% max HP, cannot KO) so the family still does something.
   - Structure: strip one wall or barrier charge, and apply Exposed for the rest of the turn.
   - Latency: the target acts last next turn, or Anchored plus Speed -1 if a full turn-order rewrite is too large for the harness.
   - The other families (Exposure, Sustain, Contagion) need one line each before a prototype: Exposure as the Volatility chip, Sustain as a 6% heal to the detonator, Contagion as the detonator's next hit cleaving at 65%. Do not invent three more keywords to say that.
4. **Recommended payoff shape if only one number is allowed:** +1 AP to the detonator, for every family, and let the family change the float line only. PROPOSALS_V1's Chain option (i). Damage surges and wall-strips are the exciting version and the ones most likely to move turn-1-2 KOs. The harness can A/B them. The default to simulate first is the AP refund.

#### How players read it

**Casual.** Hitting the weakness still does the Path 2 signature (or the current cell, if this is prototyped on Legacy). A glyph appears on the foe. The second Chainling's target preview says the bonus in one line: `Surge: +1 AP` or `Surge: burn ticks now`. Ignoring the glyph is legal. The fight still makes sense.

**Competitive.** The fast ally primes. The slow ally detonates. Speed and PRIOR order become a pairing choice. The defender spends the swap phase to clear the glyph, which is a real read because swaps already resolve first. Team building looks for two types that both have advantage into the same common targets (every column has several attackers). A mono-type last Chainling wants one off-type move to detonate, which is coverage in the Pokemon sense. Counterplay is Sealed (blocks the harmful prime), Anchored or Taxed (disrupts the detonator), and Slowed (flips who acts second).

**What this costs.**

| Area | Impact |
|---|---|
| Engine | Prime state (one chemistry id or a family field), a check after relation in `ChemistryResolver`, once-per-turn, swap-clear, forensic log. Large. |
| AI | Ally sequencing and "swap to break a prime." Largest AI task of the three paths. `UtilityStatusAI` does not model this today. |
| Balance | AP refund pulls 4 AP heavies forward. Damage and wall-strip raise the KO rate. Full 2v2 sweep required. |
| Readability | Two extra words: Prime, Surge. One line each. The board stays smaller than today because the surge consumes the prime. |
| Server | Per-target state across actions. Hardest of the three to port. |
| Without Path 2 | Possible: the surge triggers whatever the cell says, and the glyph is only "a combo is available." The glyph then teaches less. Prefer Path 2's headline under the glyph. |

---

## Part 3. Side-by-side

| Criterion | Path 1. Parameterized grammar | Path 2. Role signatures and cash-in | Path 3. Prime and Surge |
|---|---|---|---|
| Names a player must learn | About 10 keywords, plus stat chips, one primed chip, one shield chip | Same keywords. At most one major ailment icon per Chainling | 7 family glyphs the code already has, plus the Path 1 chips. Prime and Surge are the only new words |
| Chemistry facts | 57 cells, each printed by the preview before commit | 13 signatures, plus a wall-breaker badge on Block and Staked | 13 signatures (if built on Path 2) and 1 surge rule. Or 7 families and 1 surge rule if the cell output stays legacy |
| Fits a ~2.5 turn fight | Fixes the 1-turn queue miss. Leaves 3-turn DoTs and the empty-bank drain in place until a later body change | Regen-cut or surcharge makes AP denial visible. Cash-in pays a tick immediately, so a setup that will not survive 3 turns still did something | Highest. The passenger status is spent on the partner's hit |
| 2v2 | Preserves the current meta. Preview makes focus fire informed | Focus fire is paid (tier II or a cashed tick). Node's signature targets the ally. Wall-breakers keep anti-sustain and anti-armor | Sequencing, swap clears, and coverage moves. Closest to VGC doubles skill |
| Casual read | Best first session, because nothing they knew about matchups changes | Best long-term casual read, because the type badge is the whole chart | Good if the preview states the surge. Worse if the glyph is unexplained |
| Competitive depth | Planning from perfect information (the preview). Less new decision | Team signatures, slot priority, cash-in order | Speed order, swap reads, ally combos |
| Engine cost | Low for display. Medium when timed stages replace alias rows | Medium. Matrix flag, a few bodies, slot rule | High. New state, detonation, AI |
| Balance risk | Low in the display slice. The timed-stage fold is a separate, gated change | Medium. On the order of 30 cell outputs change. Drained's new body re-prices its moves | High until the payoff is AP-only and the KO rate is measured |
| Server port | Smallest rule table if chemistry stays a cell lookup | Small rule table plus one slot | Stateful combo across actions |
| Disagreement with earlier docs | Agrees with V1 that the fold onto permanent stages is illegal, and that Backlash gets no new body | Disagrees with V1's rejection of signatures, because the test here is "distinct headline plus wall exception," not "modal coverage ≥ 70%." Disagrees with PROPOSALS_V1's fizzle | Agrees with PROPOSALS_V1 that a chain is harness-only. Prefers spending an existing family glyph over a new Mark type |

**Count, if the floor and Path 2 both land.**

| | Today | After Path 1 | After Path 2 | After Path 3 (harness) |
|---|---|---|---|---|
| Words in the glossary | 41 | about 10, plus chips | about 10, plus chips | about 10, plus Prime / Surge |
| Chemistry facts a player memorizes | 57 | 57, printed on the target | 13, plus wall-breaker preview | 13 + 1 rule |
| Persistent marks per Chainling, worst case | Unbounded list, and today most of them are not drawn | Stat chips + primed + shield + a handful of keywords | One ailment + chips | One prime glyph + one ailment + chips |

---

## Part 4. One umbrella, shipped in phases

**Recommendation (proposal).** Yes, one umbrella for what the player sees and for the clocks behind it. No, not one release that rewrites the matrix, the CSV, the AI, and the HUD together.

Call the umbrella **Combat Effects v2**. Statuses and chemistry keep different jobs.

- A status is chosen. A move, passive, or modifier says what it does.
- Chemistry is the type chart's payoff. Under Path 1 it stays a cell. Under Path 2 it is 13 signatures plus wall-breakers.
- They share words, chips, and the formatter. The engine keeps `ChemistryOnly` versus `General` so Seal, cleanse, and logs can still tell them apart.

Path 3 stays a harness experiment. Path 2's cash-in is the combo-shaped rule that can ship without a second detonation system. If cash-in already makes focus fire feel good in sims, Path 3 has to beat that before it earns a default-on flag.

### Why the umbrella is one system

The current friction is a set of one-off clocks and one-off drawers:

- `Slowed` has its own stage write in `ChemistryResolver` and `StatusProcessor.ApplySlowedForTurns`.
- `Shattered` is Instant in the CSV and Duration-2 in the resolver, and it stacks.
- `DamageIntercept` is applied in `ResolveDamageRedirect`, not from `Moves.csv` `StatusEffects` (`V1` COR-01).
- `Broadcast` and `Anchored` are consumed next-action effects outside `IsNextActionStatus`.
- `FrozenAssets` and `ThreadLock` use `pendingTurnStartStatuses` because duration 1 dies at end of turn.
- `HudCardView` draws the wall chip and does not draw the status list or the stage line.
- `Defueled` cleans a chemistry debuff and misses owned stages.
- `UtilityStatusAI` scores "number of status rows," so a costume status and `Isolated` look similar to the CPU.

Renaming icons one ticket at a time leaves six clocks. The umbrella is four invariants. Everything in Paths 1-3 is required to obey them.

### Invariant 1. Four chip types, and that is the whole HUD row

Extend `HudCardView`'s `StatusIconRow` the way `FormatHolderChip` already works. Every live effect on a Chainling is one of:

| Chip | Color | Examples | Never |
|---|---|---|---|
| Shield | Cyan, same family as today's wall chip | `WALL 50% · 2 hits`, `FIREWALL 30%`, `GUARDING` (Damage Intercept) | A new status name per wall move |
| Primed | Amber | `PRIMED +25%`, `PRIMED -10%`, `SPREAD`, `ANCHORED`, `TAXED +1 AP` | A persistent ailment icon for a one-shot rider |
| Stat | Blue up, orange down | `ATK down 1 · 2T`, `SPD down 2 · 2T`, `DEF up 2` | Sear Field, FUD, 51% Attacked, Bot Swarm, Immovable, Jammed, Dusted as their own glyphs |
| Keyword | Red ailment, green boon, gold gate, blue if it is only AP | The ~10 words in Path 1 | A keyword whose entire effect is a stage bundle |

Crypto names stay on the float line. The chip uses the plain word or the arrow. Turn pips sit on the chip (two dots, they fade). A blocked apply says why: "Sealed" or "Already Burned" (only if a fizzle rule exists; Path 2 prefers cash-in, and the float then says "Burn pays out · Drained").

### Invariant 2. The target preview is a resolver call with no side effects

Add a read-only evaluation on `ChemistryResolver` that returns relation, damage factor, status id, and the plain chip string. It is the same loop as `Resolve` (defender types, forward cell, reverse cell, one selected output) and it does not apply, refresh, or log a status.

`CombatSelectionCoordinatorUGUI` shows it on the hovered foe while a damaging move is selected: `advantage · Drained` or `resisted` or nothing. The AI uses the same function so its targeting and the player's preview cannot drift. This invariant ships in every path, including a world where zero matrix cells change.

### Invariant 3. One clock for "this affects an action"

Anything with duration 1, or `StatusClass.Consumed`, that changes the next action or the next hit (`Bot Swarm`, `Frozen Assets`, `Thread Lock`, `Encrypted Seal`, `Broadcast`, `Anchored`, `Staggered`, `Surging`, `Splinter`, `Damage Intercept`) uses hold-through-grant, or an explicit "apply at next turn start" that is the same queue. The player-facing number is always the number of **enemy actions** or **end steps** the card printed, and the catalog default is not allowed to disagree with the move (Yield's 1 / 2 / 3 split, `V1` COR-02, is the bug this invariant exists to kill).

`Recharging` stays the exception that ticks on the bench. It is a move-button timer, not a keyword.

### Invariant 4. Gates and cleanse match the chip

- **Locked** (Cipher Lock) already blocks buff statuses and positive stages. Keep that.
- **Sealed** (Encrypted Seal) today blocks `isDebuff` and lets stage drops through. Phase 1 tells the truth on the card: "Debuff statuses fail. Stat drops still land." A later phase may block negative timed chips too. That makes `proof_shield` stronger; re-price it in the same patch (Uncommon band 18.25-22, or a shorter duration).
- **Cleanse and Defueled** revert the chip they claim to remove. `Defueled` calls the same revert path as cleanse for owned stages (`Jammed`, `Dusted`, `Shattered`, `Corroded`). Until that patch, the card and the float say "removes one chemistry status" and do not promise the stages return. Pin the current hole with a test so a later fold cannot pretend it is already fixed (`V1` backlog 8).
- **Gas Spike** is neither buff nor debuff, so Cipher Lock's status check skips it while `BuffGate` still catches the Atk +2 (`V1` INV-16). Under the umbrella it is two timed chips: the raise is Lock-blocked, the drop is Seal-blocked only after Seal learns stages.
- **Immovable's** forced-swap sentence has no consumer. Drop the sentence. The chip is Def +2 for 2 turns. Build "cannot be forced to swap" only when a forced-swap move exists.
- **Debuff count** (`momentum_drill`, `script_loop`, `bug_payoff`) counts keyword chips that are harmful, not every stat chip, unless a timed-stage fold has already deleted the debuff ids. If that fold happens, switch the condition to "hindered N" (ailment + control + each lowered stat) and re-price those three moves in the same patch. Bands: Common 13-18.25 (`script_loop`), Epic 25.5-28.25 (`momentum_drill`, `bug_payoff`). V1's default was to leave `bug_payoff` alone. This proposal agrees until the fold. PROPOSALS_V1's "count stages" default applies only after arrows are timed and the old debuff ids are gone.

### Phased rollout

Each phase leaves the game shippable. Phases 0 and 1 change what is drawn and what is written on the card. They do not change who wins a mirror.

| Phase | What ships | Gameplay | Engine | Gate before the next phase |
|---|---|---|---|---|
| 0. Truth | V1 Phase A card text for rows that R02, R03, R04, and R05 do not already own. Backlash cells apply advantage and no status. `[Deprecated]` on producerless display names (C24). | None. Backlash had no body | Small | A test that every stat named in a Description exists on the payload |
| 1. Display umbrella | One formatter. Chip sheet for shield, primed, stat, keyword. `GetCompactBehavior` filled in for every live status. **Target preview.** Crypto float plus plain body. `HudCardView` actually draws the row | None | Medium, UI | A new player can name every chip after one match |
| 2. One clock, and the Defueled hole | `Broadcast` and `Anchored` join the next-action hold. Duration-1 debuffs hold through the grant turn when the target has already acted. `Defueled` reverts owned stages. Still no matrix rewrite | Yes, small. Queue-miss fixes are buffs to those moves; say so and re-price if a band moves | Medium | 2v2 mirrors for `bot_swarm`, `thread_lock`, `lock_assets`, `broadcast` stay inside 0.42-0.58, or the band change is accepted on purpose. After R13 for any effect-field edit |
| 3. Path 2, flagged | `chemistryOutputMode: Signature` in the harness, then default if the sweep passes. Wall-breaker cells listed in the Path 2 table stay. Drained body becomes regen-cut or surcharge, with the pricer on `mev_extract`. Cash-in slot behind the same flag | Yes | Medium | Per-type Legacy vs Signature. Watch Frozen, Compressed, Shard, Burned, and the AP-denial pair Gas+Bot |
| 4. Path 3, harness only | `enableChainMarks` in `Combat2_TestHarness`. First payoff is +1 AP to the detonator | Harness only | Large | Turn-1-2 KO rate does not rise. AI can sequence. Cronus playtests it |
| 5. Server | Port the rule table that actually shipped (chips + keywords, and signatures if phase 3 defaulted on) | — | Medium | Parity tests by status id. Ids were never renumbered |

### Open questions

These are proposals' defaults, not decisions.

1. **Umbrella order.** Phases 0 through 2, then Path 2 behind a flag, Path 3 in the harness only. Default: yes.
2. **Ailment conflict.** Cash-in (overwrite and pay one tick) rather than fizzle. Default: cash-in, and only if Path 2's slot ships. Path 1 has no slot.
3. **Drained's body.** Regen -1 next turn, or +1 AP on the next move. Default: regen -1, because it is visible on the AP pips at turn start. Surcharge is the fallback if regen -1 locks too many 1 AP moves.
4. **Wall-breaker list.** Burned→Staked and Gas→Staked stay Isolated. Mined→Block stays Shattered. Glitched→Block stays Cascade until a passive owns that burst. Default: that list, and no other exceptions.
5. **Bot→Glitched.** Today it is Jammed. Path 2 would make it Drained. Default: leave Jammed until the signature flag is on, then Drained. V1's default was "leave Jammed" for a no-power-change pass. This proposal agrees until phase 3.
6. **Own-type immunity.** Default: yes, under Path 2 only. One sentence on the badge.
7. **Glitched Mind's coin flip.** 50% mis-act, or "next move picks a random legal target." Default: random legal target when the keyword text is rewritten, so competitive losses are readable. Power stays in the same band; `crash_routine` is Legendary and already applies 2 turns plus Atk -1 (`V1` COR-03).
8. **Isolated and Leak.** Under Path 2 they keep producers via wall-breakers (Isolated) and should keep Leak only if a move or a remaining cell still applies it. Default: if the signature pass deletes Leak's two cells (Forked→Glitched, Shard→Node), retire Leak unless a move adopts it in that same pass.
9. **Cascade.** Keep as Glitched's Block wall-breaker. Default: do not build a new passive in this streamline.
10. **Immovable swap immunity.** Default: delete the sentence. Do not build the check.
11. **Sealed versus stat drops.** Default: truth in text during phases 0-1. Symmetric Seal (blocks negative chips) only in the same patch as a `proof_shield` re-price.
12. **Chain payoff if Path 3 is prototyped.** Default: +1 AP to the detonator. Damage and wall-strip are alternate harness toggles, not the first one.

### What this pass did not re-measure

- No eff/AP numbers were recomputed. Band risks above are names for the pricer.
- Cell "kept vs changed" counts for Path 2 are estimates from the handoff producer lists plus the wall-breaker exceptions. A matrix diff should replace that estimate before an asset edit.
- V1's 66 PASS inventory (COR-01 through COR-10, the 41-name count, Backlash's empty body, Yield's 1/2/3 durations) is taken as the inventory baseline. This pass spot-checked the HUD, the three stage lifetimes, the three one-turn clocks, Seal, Lock, Defueled, and the chemistry relation path.
- Reference-game notes are public-mechanic summaries, for design lessons only.
