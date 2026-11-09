Superseded 2026-10-31: Signature is the only chemistry mode. The four pair overrides are removed. Legacy chemistry is gone. Prime and Surge stay off.
# STATUS_REACTIONS_STREAMLINE_PROPOSALS_V1

**PROPOSAL. Suggestions only.** No code or data was changed. Date 2026-10-29. Brief: [STATUS_REACTIONS_STREAMLINE_HANDOFF.md](STATUS_REACTIONS_STREAMLINE_HANDOFF.md). Builds on, and in one place disagrees with, the earlier pass [STATUS_REACTIONS_STREAMLINE_V1.md](STATUS_REACTIONS_STREAMLINE_V1.md) (66 PASS inventory check). Nothing here records a decision for Cronus.

Goal from Cronus: battles that are fun and dynamic enough for competitive players, and simple enough for casual players to read.

## 0. Summary

**The problem is bigger than the number of icons.** The 41 named effects are a symptom. The real load is three things:

1. **Chemistry can't be predicted.** A reaction fires on every advantage hit, and 19 reactions are spread over 57 cells. To know what a hit will do, a player has to remember 57 cell facts. Competitive players want to plan their next hit. Casual players want "hit the weakness, something good happens." Neither group gets that today.
2. **Three kinds of effect share one costume.** Stat arrows (Sear Field, FUD, Gas Spike...), real ongoing rules (Drained, Isolated...) and one-time riders (Surging, Broadcast...) all show up as "a status."
3. **Every status has its own rules.** Durations are 1, 2 or 3 turns. Some are consumed, some count up, some refresh and some stack. Some stat changes are owned and some are temporary. Seal leaks stat drops and Defueled leaks owned stages. Each exception is one more fact to learn.

**Three directions.** They build on each other: each step up the ladder adds depth and cost.

| | A. Clean Vocabulary | B. Signature Chemistry | C. Chain Reactions |
|---|---|---|---|
| Idea | One effect language. 11 words, arrows and 3 pips. One Ailment slot per chainling. One duration rule. | Each type owns **one** signature reaction. The matrix decides *whether* it fires; the type decides *what* fires. | B, plus an advantage hit leaves a **Mark**. A different-type hit on a Marked foe sets off a **Chain** (bonus). It's a 2v2 combo layer. |
| Chemistry facts to learn | 57 (cells unchanged) | **13** (one per type) | 13 + 1 rule |
| Casual read | Good | Best | Good (the Chain is optional upside) |
| Competitive depth | + (slot and tier decisions) | ++ (team building around signatures) | +++ (sequencing, swap reads, ally combos) |
| Engine cost | M (timed-stage field, slot rule, gates) | M (matrix rewrite, 3 small reaction bodies) | L (new state, detonation, AI sequencing) |
| Balance risk | Low-medium | Medium (37 of 57 cell outputs change) | High (burst and tempo in a turn-1-2 KO meta) |
| Server port | Small rule table | Smallest rule table | Adds a stateful combo |

**Recommendation (proposal):** treat it as **one umbrella for the player-facing language** ("Effects v2": one glossary, one duration rule, one formatter, one icon system). Ship it in **separate phases**: A's display and rules first, then B as a flagged matrix pass, with C prototyped in `Combat2_TestHarness` only after B has been simulated. Section 11 has the phases.

**Where this disagrees with V1:** V1 rejected "one reaction per type" because only 29 of 57 cells already use their type's most common reaction. That measures how much the chart changes, not how readable it becomes. Using the most common reaction would also give Jammed to Gas, Encrypted and Frozen alike, which defeats the purpose. The test that matters is whether each type gets a **distinct, on-theme word**. B is built on that test.

---

## 1. How Chainbound combat plays today

Verified against the specs and code paths listed in the handoff (§3), plus the files cited below.

### 1.1 The loop

| Piece | Rule | Source |
|---|---|---|
| Format | 2v2. Each active slot submits one action per turn. | `CombatResolver.cs:298-352` |
| Turn order | Swaps (by Speed), then PRIOR moves (by Speed), then everything else (by Speed). Ties go to the coin flip. | `COMBAT_Resolution.txt` §9 |
| AP | +2 at start of turn, hard cap 10. Moves cost 1-4 AP. AP is the game's signature resource, the same idea as Cassette Beasts AP and Temtem stamina. | §1, §1.3 |
| Loadout | 4 move slots, plus 1 per rebirth (max 9). | `MOVE_LOADOUT_RULES_AND_UI_SPEC.md` |
| Move catalog | 211 rows: 79 damaging, 74 StatusUtility, 28 Support, 30 Passive. Only **23** carry `StatusEffects`; **52** use plain `StageChanges`. | `Moves.csv` |
| Modifiers (stamps) | 143 rows, ~22 mention a status (Tripwire → Slowed, Suppress → Staggered, Crit Feed → Surging...). | `Modifiers.csv` |
| Damage | Power × Atk/Def (stage-scaled) × roll, then chemistry ×1.2 / ×0.8, then crit ×1.5. Mitigation multiplies, each source caps at 30%, and at least 10% of the damage always gets through. Walls absorb by hit count; multi-hit breaks walls. | `COMBAT_Resolution.txt` §3, §6, §8, §10 |
| Stats | Atk/Def (melee and ranged split), Speed, Accuracy, Evasion on stages -6..+6. | handoff §1 |

### 1.2 Chemistry

- 13 typed types plus Meme (no chemistry). Every species is mono-type, so every filled cell is a pure Advantage and every reverse cell a pure Resist. The dual-type code exists but nothing uses it.
- **A reaction always fires on advantage.** There is no roll (`ChemistryResolver.cs:73`, relation must be Advantage). It's capped at one foe-side and one self-side reaction per action.
- The chart is a one-way counter graph with no mutual pairs. Burned (7 wins) and Shard (6) are the aggressors; Block and Staked (3 wins, 5 weaknesses) are the walls; Compressed is the quiet type (6 neutrals); Meme is empty (`COMBAT_SYSTEMS_ANALYSIS.md` §1).
- Reaction spread is lopsided. Jammed is on 8 cells and Anchored on 6. Five reactions sit on one cell each, and a player who never brings that exact pair never sees them.

### 1.3 Pace

The 2v2 tempo analysis (`TEMPO_COUNTERPLAY_2V2_ANALYSIS.md`) shows fragile bodies (Deghoul, Keyper) dying to a 2 AP Rare hit on turns 1-2, and 4 AP heavies coming online on turn 2. **Fights are short.** That changes what a status is worth:

- A 3-tick ramp like Rugged (6.25% → 12.5% → 18.75%) or HODLed often doesn't finish.
- What decides games is **this turn and next turn**: speed order, AP on the next turn, whether the next hit lands, whether the target can be swapped or protected.
- Chemistry already acts as counterplay. Gas→Node Jammed plus Bot→Node Drained cut Validape's Hammer Sync land rate from 67% to 6% in that sim. **AP denial and speed control are the effects that move outcomes.** They should be the clearest words on the board.

### 1.4 The status layer, applied to the handoff

| Fact | Count | What it means for the player |
|---|---|---|
| Named effects on the board | 41 | Too many to learn in one match |
| Effects with exactly one producer | 21 | Mostly one-off move text dressed up as a status |
| Reachable only through Candy | 13 | Many players will never meet them, then get surprised in PvP |
| Effects that are only stat arrows | 14 (class a/b) | Players already read arrows from the 52 stage moves |
| Ongoing rules worth a word | ~15 (class c) | The real vocabulary |
| Text vs code mismatches | 8 | Trust problem: the card says something the game doesn't do |

---

## 2. Diagnosis: seven problems to design against

1. **Prediction.** Automatic reactions with 57 cell-specific outputs. You can't see the effect before you commit.
2. **Free riders, not decisions.** Reactions reward a matchup you already chose and already get ×1.2 for (Pumped on a hit you win is a double reward). They add bookkeeping, not choices.
3. **One costume for three things.** Arrows, rules and riders all look like statuses.
4. **No common rules.** Durations, stacking and gates differ per status. Encrypted Seal stops debuff statuses but not stat drops, and Cipher Lock stops both. That's asymmetric.
5. **Fights too short for slow effects.** Ramps and 3-turn DoTs are tuned for longer fights.
6. **2v2 is underused.** Almost every reaction is attacker → defender. Only Leaked (whole side), Isolated (ally support), Splinter and Damage Intercept touch the partner. The doubles games players love (VGC, Temtem) are built on ally interplay.
7. **Crypto flavour sits on the icon, not the headline.** "FUD", "51% Attacked" and "MEV Extracted" are great headlines and poor rule names. The rule a player has to remember should be a plain word.

---

## 3. What other turn-based creature games teach

| Game | How statuses / type effects work | Lesson for Chainbound |
|---|---|---|
| **Pokémon (mainline, VGC doubles; Pokémon Champions uses the same battle rules)** | One *major* status per Pokémon (burn, paralysis, poison, sleep, freeze), and it can't be stacked or replaced. Minor effects (confusion, Taunt, Encore, Leech Seed) are move text. Stat stages ±6 show as arrows. The type chart changes damage only. Some types are immune to a matching status (Fire can't be burned, Electric can't be paralysed). Payoff moves read statuses (Hex). Doubles depth comes from redirection, speed control (Tailwind, Trick Room), Protect and Fake Out. | **One-slot rule** keeps per-mon tracking tiny. **Type immunity to a matching status** is memorable. Speed control and redirection are the doubles headline effects, and Chainbound already has Slowed, Damage Intercept and walls. |
| **Cassette Beasts** | The closest ancestor. AP economy, melee/ranged split, a type chart where a hit triggers a status or changes the target's type, and stat buffs/debuffs as **timed statuses**, not stages. | Chainbound mixes permanent stages and timed costume statuses, so pick one model for stat changes. If reactions are automatic, **show them before the player commits**. |
| **Temtem** | Doubles by default. Stamina pays for techniques, and over-spending costs HP and a turn. Under 20 conditions, each a clear rule. **Synergy** moves get a bonus when the *ally* is a given type. | Ally-type synergy makes doubles team building matter and is readable on the card. A short condition list with clear durations is enough for a deep competitive scene. |
| **Honkai: Star Rail** | Each of 7 elements has **exactly one** break effect (Fire→Burn, Ice→Freeze, Wind→Wind Shear, Lightning→Shock, Physical→Bleed, Quantum→Entanglement, Imaginary→Imprisonment). | **One signature per type** is the fastest mapping to learn: seven facts, learned in a session. The matchup decides *whether*; the type decides *what*. That's Direction B. |
| **Genshin TCG (Genius Invokation)** | Two steps: one element is applied as an aura, then a second element triggers a named reaction. | Two-step chemistry turns reactions into a **plan** (setup then payoff) and a team combo, with the aura on the target as the telegraph. That's Direction C. |
| **Slay the Spire** | A handful of keywords (Vulnerable, Weak, Strength, Poison, Block), a number on each icon, and enemy **intents** shown in advance. | A keyword plus a number reads at a glance. Telegraphing creates decisions without new rules. |
| **Siralim / Monster Sanctuary** (warning) | Hundreds of traits and buffs. Min-maxers love it; most players can't read a board. | Depth should come from **combining a few rules**, not from many rules. |

---

## 4. The umbrella: a readability contract (applies to every direction)

Recommended as the single umbrella, "Effects v2". These rules are about what the player sees. The engine can keep `ChemistryOnly` vs `General` origin for gates and logging.

1. **Three grammars, nothing else gets an icon.**
   - **Arrows**: stat stages, with a small turn pip when timed (`Atk ▼1 ·2`).
   - **Keywords**: ongoing rules that can't be drawn as an arrow (the glossary).
   - **Pips**: a **Next-move pip** (yellow = your next move is better, red = your next move is restricted or taxed) and the **Shield pip** (walls, barriers, Firewall, Guarding).
2. **Name a rule only if it can't be drawn.** A stat bundle is never a status name again.
3. **One line, one duration, one stacking rule per keyword.** Default: *lasts 2 end steps (this turn and next); re-applying refreshes; it never stacks unless the keyword has a tier.* A card may print a different number. The number is always printed and never hidden in a catalog default (Yield's 1/2/3 problem, V1 COR-02).
4. **Show it before commit.** Target select shows `×1.2 · Drained` (or `×0.8`, or nothing) on each target.
5. **Crypto headline, plain body.** Float text: **"MEV Extracted!"** then *Drained: -1 AP at end step, 2 turns.* The icon is always the plain word.
6. **Prefer decisions over bookkeeping.** An effect should change what someone does next turn: switch, cleanse, focus, save AP, or reorder.
7. **Fit short fights.** Prefer effects that matter this turn or next. Retire slow ramps or make them front-loaded.
8. **Never renumber `StatusId`.** Retire, alias or mark `[Deprecated]`. Ids stay readable for the manifest and old saves.

---

## 5. Direction A: Clean Vocabulary (status slots)

**Pitch.** The chart stays exactly as it is. Every effect, from a move or a reaction, speaks one small language with shared rules. This goes past V1's display-only Phase A in four ways, each meant to add a competitive decision while lowering what a casual player has to track:

1. **One Ailment slot per chainling** (Pokémon's major-status rule). Ailments: **Burn, Drained, Exposed, Glitched**. A chainling holds at most one.
   - The same ailment again **upgrades to tier II** (cap II) and refreshes.
   - A *different* ailment on an occupied slot **fizzles** with the line "Already Drained". Advantage damage still applies.
   - Competitive layer: which ailment you land first matters, cleansing the slot reopens it, and focus fire with the same type pays off (tier II).
   - Casual layer: never more than one red keyword per chainling.
2. **Tiers instead of stacks.** Burn I 6% / II 12% MaxHP per end step. Drained I -1 AP / II -1 AP and can't gain AP (that's Thread Lock). Exposed I +15% / II +25%. Glitched I 25% mis-act / II 50%.
3. **Gates become symmetric and stage-aware.** **Sealed**: harmful keywords *and* stat drops fail. **Locked**: boons *and* stat raises fail (Cipher Lock already blocks raises).
4. **Timed arrows replace costume statuses in the engine,** not only on the HUD. This needs the timed-stage field from V1 backlog #9 (`Stat:delta:chance:target:turns`). Without it, V1's sim shows a permanent fold buffs the move badly. That's why A is a rules change and not just a text pass.

### 5.1 Glossary A (11 words + arrows + 2 pips)

| Group | Word | One-line rule | Default length |
|---|---|---|---|
| Ailment (1 slot) | **Burn** | Lose 6% MaxHP at end step (II: 12%). | 2 end steps |
| Ailment | **Drained** | Lose 1 AP at end step (II: also can't gain AP). | 2 end steps |
| Ailment | **Exposed** | Takes +15% damage from anyone (II: +25%). | 2 end steps |
| Ailment | **Glitched** | 25% chance the move misfires (II: 50%). | 2 end steps |
| Control | **Trapped** | Can't switch. | 1 turn (printed) |
| Control | **Isolated** | Allies can't heal it, feed it AP or raise its stats. | 2 end steps |
| Side | **Leak** | On that side, each chainling pays 10% of its MaxHP whenever it acts. | 2 end steps |
| Gate | **Sealed** | Harmful keywords and stat drops fail. | 1 turn (printed) |
| Gate | **Locked** | Boons and stat raises fail. | 2 end steps |
| Boon | **Charged** | Gain 1 AP at end step. | printed per source |
| Boon | **Regen** | Heal 6% MaxHP at end step. | 2 end steps |
| Symbol | **Arrows** | Stat stage, with a turn pip if timed. | per card |
| Symbol | **Next-move pip** | Yellow: Surging, Splinter, Broadcast. Red: Anchored, Staggered. Tooltip names it. | until used or end of next turn |
| Symbol | **Shield pip** | Walls, barriers, Firewall, Guarding (Damage Intercept). | per source |

Not words: Recharging (lives on the move button), Defueled (float line "Cleaned 1 effect"), Cascade Failure (3-pip counter on the target if kept).

### 5.2 How it reads

- **HUD per chainling (4 on the board):** one Ailment icon with tier and turn pips, at most 2 other keyword icons, an arrow row, one Next-move pip, one Shield pip. Worst case is about 6 elements per unit, against an open-ended list today.
- **Move card:** `[Effect]. [Number]. [Turns]. [Who].` Example: *"All foes: Atk ▼1 for 2 turns."*
- **Float:** crypto headline, plain body: *"Rugged! Burn II."*
- **Colours:** red = ailment and control, green = boon, blue = AP (Charged, Drained), gold = gates, yellow and red = next-move pip.

### 5.3 Migration impact

| System | Change |
|---|---|
| `Statuses.csv` / `StatusId` | No renumbering. Costume rows (Sear Field, FUD, Gas Spike, Immovable, HODLed, Shard Partition, 51%, Bot Swarm, Jammed, Dusted, Slowed, Corroded, Shattered) keep their ids as **aliases** that write timed arrows. Merged rows (Yield/Pumped → Charged, MEV/Drained → Drained, Kindled/Rugged → Burn, Drip/Siphoned → Regen, Exploit Mark → Exposed, Thread Lock → Drained II) keep their ids and point at one keyword body. 17 dead rows plus 7 enum-only ids get `[Deprecated]`. |
| Engine | Timed-stage field (L). Ailment slot plus tier logic in `StatusProcessor` apply gates (M). Seal checks negative stages (S). |
| Cleanse / reflect | Cleanse removes the Ailment slot **and** negative timed arrows. Reflect and transfer moves (`effect_relay`, `spite_counter`, `chilling_retort`) move the slot or the arrows. Defueled becomes "cleanse 1 effect", which closes the owned-stage hole (V1 COR-07). |
| Debuff-count riders | With one Ailment slot, `DebuffCountAtLeast:2` can almost never come true from keywords alone. Proposal: a new condition, **Hindered N** = ailment (1) + controls + each lowered stat. That re-prices `bug_payoff`, `script_loop` and `momentum_drill` (below). |
| AI | `UtilityStatusAI` gives a flat +15 / +20 per status. Replace it with a per-keyword value table, and score tier-ups and fizzles (an ailment into an occupied slot is worth 0). |
| Manifest / parity tests | Effect-field edits wait for the R13 export (V1 Q9). Parity tests are keyed by id, and aliases keep ids. |
| Sims | Re-run the projected-meta 2v2 with timed arrows and the slot rule. Fix the Kindled duration and ally-target bugs V1 found first (SIM-03). |
| Server port | About 11 keyword bodies, one duration rule, one slot rule. Small. |

### 5.4 Balance risks

- **Rugged's escalation is retired** (37.5% over 3 ticks → Burn I 12% over 2, or II 24%). That **nerfs Burned's 5 Rugged cells.** Burned is already the widest attacker, so this is probably healthy, but it needs a check.
- **Thread Lock (Legendary, 2 AP) becomes Drained II.** If it applies tier II straight away it keeps its power. Re-price it in the Legendary band (28.25-30.75).
- **Symmetric Sealed** makes `proof_shield` (Uncommon, 2 AP, band 18.25-22) stronger, because it now stops stat drops too. It may leave Uncommon. Options: keep it at 1 turn and re-price, or move it to Rare.
- **Hindered N** makes payoffs easier to trigger:
  - `script_loop` (Common, 1+, ×1.15) would be nearly always on, which risks leaving the Common band (13-18.25).
  - `momentum_drill` (Epic, 1+, ×1.25) sits in the same spot.
  - `bug_payoff` (Epic, 2+, ×1.5) is fine at 2 and may need 3.
  - Run the pricer on all three.
- **Glitched I at 25%** nerfs `crash_routine` (Legendary) unless it applies II. Default: it applies II, so no change.
- The `yield_spike` HODLed ramp substitute was flagged by V1 (eff 15.62 → 45.68). Wait for R02 before converting it.

---

## 6. Direction B: Signature Chemistry (one reaction per type)

**Pitch.** Every typed type owns **one** signature reaction, printed on its type badge. The 57 cells keep their positions (same ×1.2 / ×0.8 graph, same wins and weaknesses). Only the **output** of each cell changes, to the attacker type's signature. A casual player learns "Bot drains, Frozen slows, Burned burns." A competitive player builds teams around *which signatures* they bring and how the two partners' signatures combine.

B uses A's vocabulary. It can ship on A's display layer before A's rule changes land.

### 6.1 The 13 signatures (proposal)

The recipient rule is kept: good effects go to the attacker's side, harmful ones to the defender. Choices favour **type identity** (from `COMBAT_TypeProfiles.md`) and **decisions this turn or next**.

| Type | Headline (float) | Signature (plain rule) | Grammar | Who | Why this type |
|---|---|---|---|---|---|
| **Node** | "Synced!" | Your **ally** gets Charged: +1 AP at end step, once. | Charged | Attacker's ally (falls back to self if no ally) | Node is the team coordinator that routes AP. The only signature that targets a partner, so it makes 2v2 matter. |
| **Gas** | "Gas Spike!" | Target's next move costs **+1 AP**. | Red next-move pip ("Taxed") | Defender | Gas fees. The engine already has `NextMoveAPSurcharge` (`verification_lock`). Delays heavies by a turn, which is the counter the tempo doc wanted. |
| **Block** | "Anchored!" | Target's next move must be single-target. | Red next-move pip | Defender | Already 2 of Block's 3 cells. Anti-spread wall identity. |
| **Encrypted** | "Jammed!" | Accuracy ▼1 for 2 turns. | Arrow | Defender | Hidden target, so less accurate. Already 2 of 4 cells. (Alternative: Locked for 1 turn, see Q3.) |
| **Burned** | "Rugged!" | **Burn** (6% MaxHP per end step, 2 turns). | Ailment | Defender | Already 5 of 7 cells. Fewer, simpler ticks nerf the widest attacker. |
| **Frozen** | "Frozen!" | Speed ▼2 for 2 turns. | Arrow | Defender | Frozen means slow. Speed decides turn-1 KOs, so this is real counterplay against fast aggressors (Crackett, Shard). |
| **Forked** | "Splinter!" | Your next damaging move spreads to both foes at 65% (single foe: +15%). | Yellow next-move pip | Attacker | Already 2 of 4 cells. A fork splits into two. |
| **Mined** | "Block Reward!" | You get Charged: +1 AP at end step, once. | Charged | Attacker | Mining pays out. One-time, so weaker than Pumped's 3 ticks. |
| **Staked** | "Drip!" | **Regen** 6% MaxHP per end step, 2 turns. | Boon | Attacker | Staking yield. Sustain for the wall type. |
| **Compressed** | "Compressed!" | Your next move costs **-1 AP** (min 0). | Yellow next-move pip | Attacker | Efficiency identity. Lifts the quietest type. Mirror image of Gas. |
| **Bot** | "Drained!" | **Drained** (-1 AP at end step, 2 turns). | Ailment | Defender | Already 3 of 5 cells. The AP-denial type. |
| **Glitched** | "Exploited!" | **Exposed** (+15% damage taken, 2 turns). | Ailment | Defender | A found bug is an exploit. Gives a focus-fire setup the ally can cash in. (Alternative: keep Corroded's Def ramp, see Q3.) |
| **Shard** | "Shattered!" | 8% of current HP (can't KO) and Def ▼1 for 2 turns, no stacking. | Chip + arrow | Defender | Already 3 of 6 cells. The no-stack rule fixes R05 by design. |
| Meme | — | No chemistry (unchanged). | — | — | Out of the chemistry pass, as today. |

Chemistry vocabulary under B: **5 keywords** (Burn, Drained, Exposed, Charged, Regen), **3 arrow kinds** and **4 next-move pips**. Move-only words: Glitched, Trapped, Sealed, Locked, and Isolated/Leak if a move adopts them.

**Optional rule (practical, Pokémon-style): a type is immune to its own signature.** Bot can't be Drained by chemistry, Frozen can't be slowed by chemistry, Burned can't be burned by chemistry. One sentence, and it adds team-building texture. Under mono-typing it only matters if a move or modifier applies the same keyword, because cells never pair a type with itself.

### 6.2 What changes on the chart

Counted from the 57 cells in handoff §4.1: **20 cells keep their current reaction, and 37 change output** (23 and 34 if Glitched keeps Corroded). No cell changes position or damage factor.

| Type | Cells | Kept | Becomes signature |
|---|---|---|---|
| Node | 4 | 0 | Mined (Pumped), Frozen (Defueled), Forked (Anchored), Compressed (Dusted) → Synced |
| Gas | 4 | 0 | Node (Jammed), Block (Pumped), Staked (Isolated), Bot (Drained) → Taxed |
| Block | 3 | 2 | Burned (Firewall) → Anchored |
| Encrypted | 4 | 2 | Gas (Drained), Burned (Defueled) → Jammed |
| Burned | 7 | 5 | Staked (Isolated), Bot (Backlash) → Burn |
| Frozen | 5 | 1 | Gas, Bot, Glitched (Jammed), Shard (Anchored) → Slowed |
| Forked | 4 | 2 | Burned (Defueled), Glitched (Leaked) → Splinter |
| Mined | 5 | 1 | Block (Shattered), Encrypted, Staked (FOMO), Frozen (Dusted) → Charged |
| Staked | 3 | 1 (Drip) | Forked (Anchored), Shard (Siphoned) → Regen |
| Compressed | 3 | 0 | Encrypted (Pumped), Block (Dusted), Frozen (Jammed) → Discount |
| Bot | 5 | 3 | Glitched (Jammed), Mined (Backlash) → Drained |
| Glitched | 4 | 0 | Node, Encrypted, Burned (Corroded), Block (Cascade) → Exposed |
| Shard | 6 | 3 | Node (Leaked), Forked (Anchored), Compressed (Dusted) → Shattered |

Reactions that leave chemistry under B: Dusted, Defueled, Corroded (if Glitched takes Exposed), Isolated, Backlash, Leaked, FOMO, Firewall, Siphoned, Cascade Failure, and Pumped/Drip/Rugged as separate names. Isolated and Leaked would then have **no producer**. Either a move adopts them (one Burned anti-sustain move, one Forked/Shard move) or they retire. Default in Q6: retire them unless a move takes them on.

### 6.3 Migration impact

| System | Change |
|---|---|
| `TypeChemistryMatrix.asset` | 37 cell outputs edited, ideally behind a config flag (`chemistryOutputMode: Legacy / Signature`) so the harness can compare both. Matrix edits wait for R13 if the matrix is part of the manifest hash. |
| New reaction bodies | **Taxed**: reuse `nextMoveApSurcharge` (`ChainlingInstance.cs:180`) (S). **Discount**: the surcharge is clamped at 0 today (`CombatActionEligibilityService.cs:356`, `CombatResolver.cs:1860`), so it needs a signed field or a separate discount (S). **Synced**: a new recipient, AttackerAlly, in `TypeChemistryMatrixSO` recipient rules (`:110-161`), with a fallback to self (S-M). **Exposed**: a ChemistryOnly twin row reusing the Exploit Mark damage path (`DamageCalculator.cs:163-171`) (S). |
| Status ids | New ids for Taxed, Discount, Synced and Exposed-chem, taken from free numbers. Retired reaction ids stay as `[Deprecated]` aliases. |
| Moves and modifiers touching reactions | `isolation_tool` (`ApplyChemistryStatus:Anchored`) still works. Tripwire 6.6-a (Slowed) still works. `kindling` → Burn. |
| Seal / Lock | Unchanged from A. Taxed and Exposed are harmful (Seal stops them). Synced, Charged, Discount, Splinter and Regen are boons (Lock stops them). |
| AI | Needs reaction-aware targeting, which the target preview call (§10) gives it for free: score = damage × factor + signature value. |
| Sims | Per-type 2v2 sweep: Legacy vs Signature mode for each attacking type, using the projected-meta sim once fixed. |
| Server port | 13 signature bodies plus A's keywords. The smallest model to port. |

### 6.4 Balance risks

The pricer reads move rows, not the matrix, so **no move's eff/AP band moves from the matrix edit alone.** The risk sits at species and type level:

| Type | Direction | Watch |
|---|---|---|
| Burned | Nerf (Rugged 37.5% → Burn ~12% per application) on 5 cells, plus 2 new Burn cells | Cinislug and the `kindling` passive. Burned may need a small buff elsewhere if it drops too far. |
| Frozen | **Buff** (Speed ▼2 on 5 cells) | Speed control in a turn-1-2 KO meta is strong. Watch Frozen into Shard (Crackett speed 92). Consider ▼1 if sims run hot. |
| Gas | Buff in denial (Taxed on 4 cells) | Stacking with `verification_lock`'s surcharge. Proposal: surcharges don't stack (max +1). |
| Compressed | **Buff** (from 0 identity to a tempo discount) | 0 AP moves becoming spammable. Discount can't go below 0 and doesn't apply to recharge moves. |
| Node / Mined | AP gain changes from 3 ticks (Pumped) to 1 | Mined loses AP on Mined→Gas and gains it on 4 cells. Node feeds the partner's heavy a turn early, so watch Validape's Hammer Sync lines. |
| Bot | Buff (+2 Drained cells) | AP lockouts with Gas Taxed in the same team. Check the AP-denial endgame doc's "AP floor" findings. |
| Glitched | Even (flat Exposed instead of the Corroded ramp). Loses Cascade's 25% burst on Block. | Cascade could move to a Glitched passive (Q7). |
| Shard | Buff (+3 Shattered cells) | Shard is already an aggressor. Consider an 8% → 5% chip. |

---

## 7. Direction C: Chain Reactions (two-step combo chemistry)

**Pitch.** B gives every hit a predictable signature. C adds a second, optional layer that makes **2v2 coordination** the skill expression, the way Genshin TCG's two-step reactions or StS's "Vulnerable then big hit" do.

### 7.1 Rules (proposal)

1. **Mark.** An advantage hit applies its signature (as in B) **and** leaves a Mark of the attacker's type: the type glyph shown on the target. Each target holds one Mark, and a newer Mark replaces it. The Mark lasts until the end of the next turn. **Swapping out clears it.**
2. **Chain.** A damaging hit of a **different type** that isn't Resisted, against a Marked target, sets off a Chain and uses up the Mark. At most one Chain per target per turn.
3. **Chain payoff** (three options, see Q9):
   - (i) **+1 AP to the detonator** ("Chain! +1 AP"). Recommended: a tempo payoff, not burst.
   - (ii) +25% damage on the detonating hit. The most exciting option, and the riskiest in a meta where KOs happen on turns 1-2.
   - (iii) The Mark's signature applies again at tier II (only works with A's tiers).
4. A chainling can't detonate its own Mark, so it takes two actors (usually both partners) or a later turn.

### 7.2 Why it's fun, and for whom

- **Casual:** nothing new is required. Hitting the weakness still does the B signature. The glyph on the foe is a hint: "hit me with a different type for a bonus."
- **Competitive:**
  - **Sequencing**: the faster ally Marks, the slower ally detonates. Speed and PRIOR order matter more.
  - **Reads**: the defender can swap in the Swap phase to clear the Mark, which is a real mind game.
  - **Team building**: pick two types that both have advantage into common targets. Every column has 3-5 attackers, so many pairs work.
  - **Coverage moves**: a mono-type last chainling needs an off-type move to detonate, which is Pokémon's coverage logic.
  - **Counterplay hooks**: Sealed blocks Marks, Anchored and Taxed disrupt the detonator, Slowed flips the order.

### 7.3 Costs and risks

| Area | Impact |
|---|---|
| Engine | New Mark state (ChemistryOnly id), a detonation check after relation in `ChemistryResolver`, a once-per-turn limit, swap-clear, and forensic logging (L). |
| AI | Has to learn ally sequencing and when to swap to break a Mark. This is the largest AI task in the doc. |
| Balance | Option (ii) inflates burst. Option (i) inflates AP, so watch 4 AP heavies on turn 2 → turn 1-2. Needs a full 2v2 sweep. |
| Readability | +2 concepts (Mark, Chain). Still one line each. |
| Server port | Adds per-target state across actions. The hardest of the three to port. |
| Can C ship without B? | Yes, if the Chain triggers whatever the cell says, but the Mark glyph then tells the player less. Not recommended. |

**Label: speculative.** Prototype in `Combat2_TestHarness.unity` behind `enableChainMarks`. Ship only if harness playtests and sims show coordination without a jump in turn-1-2 KOs.

---

## 8. Should it all be one umbrella?

**Yes for the language, no for the release.**

- **One umbrella for what the player sees and the rules behind it:** one glossary, one duration rule, one formatter used by the HUD, float text, combat log and move cards, one icon sheet, one target preview. That's what fixes Cronus's concern. A one-off effect becomes card text or an arrow, never a new status.
- **Statuses and chemistry keep different jobs:**
  - **Statuses are chosen.** A move or passive says what it does.
  - **Chemistry is the type system's payoff.** Under B it's 13 signatures, one per type.
  - They share words, and the engine keeps their origin tag for gates and logs.
- **Ship it in phases** (§11). A single big change would touch the matrix, the CSVs, the manifest, the AI, the sims and the UI at once, and nobody could tell which part broke the balance.

---

## 9. Full before / after mapping

### 9.1 Chemistry reactions (19)

A = Direction A. B = Direction B (C inherits B and adds the Mark).

| # | Today | A | B |
|---|---|---|---|
| X1 | Jammed (8 cells) | Accuracy ▼1 timed arrow, headline "Jammed!" | Encrypted's signature (2 cells). Other 6 cells take their attacker's signature. |
| X2 | Anchored (6) | Red next-move pip "Anchored" | Block's signature (2). Others → Synced, Regen, Shattered, Slowed. `isolation_tool` keeps it. |
| X3 | Drained (5) | **Drained** (ailment) | Bot's signature (3). Gas→Bot → Taxed, Encrypted→Gas → Jammed. |
| X4 | Rugged (5) | **Burn** (ailment). Escalation retired; tier II on reapply. | Burned's signature on all 7 Burned cells. |
| X5 | Pumped (4) | **Charged** | Mined's signature, once. Other cells → Synced, Taxed, Discount. |
| X6 | Dusted (4) | Speed ▼3, Evasion ▼3 timed arrows | Retired as a reaction. |
| X7 | Shattered (4) | 8% chip + Def ▼1 timed arrow, no stacking | Shard's signature (6). Mined→Block → Charged. |
| X8 | Defueled (3) | Float line "Cleaned 1 effect" (cleanses ailment or arrows) | Retired as a reaction. Cleanse lives on moves. |
| X9 | Corroded (3) | Def ▼1 each end step (ramp arrow) | Retired. Glitched → Exposed (alternative: keep Corroded). |
| X10 | Isolated (2) | **Isolated** (control) | Leaves chemistry. Needs a move producer or it retires. |
| X11 | Backlash (2) | Retired (no body) | Retired |
| X12 | Splinter (2) | Yellow next-move pip | Forked's signature (4). |
| X13 | Leaked (2) | **Leak** (side) | Leaves chemistry. Needs a move producer or it retires. |
| X14 | FOMO (2) | Atk ▲1 arrow + Burn on self | Retired (Mined → Charged). |
| X15 | Firewall (1) | Shield pip | Retired (Block→Burned → Anchored). Firewall can live on a Block move. |
| X16 | Slowed (1 + Tripwire) | Speed ▼2 timed arrow | Frozen's signature (5). Tripwire unchanged. |
| X17 | Drip (1) | **Regen** | Staked's signature (Regen). |
| X18 | Siphoned (1) | **Regen** (tooltip: heal 25% of damage dealt) | Retired. Staked→Shard → Regen. |
| X19 | Cascade Failure (1) | 3-pip counter (kept) or retired | Retired as a reaction. Candidate Glitched passive (Q7). |

### 9.2 General statuses (22 player-facing + Recharging). Same in A and B.

| # | Today | After |
|---|---|---|
| G1 | Kindled | **Burn** (I). `kindling` passive unchanged. |
| G2 | Cipher Lock | **Locked** (boons and raises fail) |
| G3 | Encrypted Seal | **Sealed** (harmful keywords and stat drops fail). Re-price `proof_shield`. |
| G4 | Frozen Assets | **Trapped** |
| G5 | Exploit Mark | **Exposed** (text fixed: from *any* attacker) |
| G6 | Thread Lock | **Drained II** (A) / Drained with a lock badge (display-only) |
| G7 | Glitched Mind | **Glitched** (`crash_routine` applies II) |
| G8 | Staggered | Red next-move pip "-10%". Stops counting as a debuff on its own user (`bug_fix`). |
| G9 | Surging | Yellow next-move pip "+25%" |
| G10 | Damage Intercept | Shield pip "Guarding" |
| G11 | Broadcast | Yellow next-move pip "spread" |
| G12 | Yield | **Charged** (duration printed per move: 1 / 2 / 3) |
| G13 | MEV Extracted | **Drained** |
| G14 | Gas Spike | Atk ▲2, Def ▼2 timed arrows (raise is Lock-blocked, drop is Seal-blocked) |
| G15 | Immovable | Def ▲2 timed arrow. Drop the swap-immunity text, or build it (Q11). |
| G16 | HODLed | Def ▲1 each end step (ramp arrow). Wait for R02. |
| G17 | Shard Partition | Team Speed ▲1 timed arrow |
| G18 | Sear Field | Atk ▼1 timed arrow |
| G19 | 51% Attacked | Speed ▼1 timed arrow (fix the accuracy text, R04) |
| G20 | Bot Swarm | Atk ▼1, Def ▼1 timed, 1 turn |
| G21 | FUD | Atk, Def, Speed ▼1 timed |
| G22 | Burned Tokens | Atk ▼1 timed arrow, plus card rider "Burn damage on this foe heals you" (R03) |
| G23 | Recharging | Timer on the move button, not a word |

### 9.3 Dead and unreachable (all directions)

Retire from the player catalog: 16 CSV rows with no producer (Overclocked, Bridged, Firewalled, Halted, Crashed, Evasive, Narrowcast, LiquidityPump, Amplified, TypeCoating, HypedTypeCoating, Rekt, Offline, Overleveraged, Unsealed, Relay), Backlash[Type], and the 7 enum-only ids (DustStorm, BridgedOut, ForkedChain, CompressedData, MemeSurge, NodeRelay, Reinforced). Keep every id. Mark display names `[Deprecated]` (C24 already owns this). Add no producers.

### 9.4 Count

| | Today | A | B | C |
|---|---|---|---|---|
| Words a player must learn | 41 | 11 | 9-11 | 9-11 + Mark/Chain |
| Chemistry facts | 57 | 57 (each now reads as a known word) | 13 | 13 + 1 rule |
| Icons per chainling (worst case) | unbounded | ~6 | ~6 | ~7 |

---

## 10. Ideas beyond the seeds

| Idea | Label | What it is |
|---|---|---|
| **Target preview chip** | Practical, top value | On target select, each foe shows `▲ ×1.2 · Drained`, `▼ ×0.8` or nothing. It removes chart memorisation in every direction. Needs a side-effect-free evaluate call in `ChemistryResolver` (relation plus selected reaction, no apply). The AI can use the same call. |
| **Type badge = signature** | Practical (B) | Each type's badge tooltip and Archive entry reads "Signature: Drained (-1 AP)". One line per type, learned on first capture. |
| **Fizzle feedback** | Practical (A) | "Already Burned" or "Sealed" float. A blocked effect explains itself instead of silently not happening. |
| **Turn pips on icons** | Practical | Two dots for two end steps. They fade as they tick. |
| **Colour language** | Practical | Red ailment, gold gate, blue AP, green boon, yellow/red next-move. The same colours on cards, HUD, floats and log. |
| **One formatter** | Practical | A single `EffectTextFormatter` builds HUD tooltip, float, log and card from the payload, so they can't disagree again (8 mismatches today). |
| **Own-type immunity** | Practical (B) | A type is immune to its own signature. One sentence, Pokémon-style texture. |
| **Tiers, not stacks** | Practical (A) | I/II on ailments. Rewards focusing one target with the same type and stays readable. |
| **Deterministic Glitched** | Practical | Replace "50% misfire" with "next move picks a random legal target". Same chaos, fewer coin-flip losses, which competitive players dislike (Pokémon full paralysis and confusion are the common complaints). |
| **Intents for PvE** | Speculative | Wild and boss chainlings show next-move icons (StS style) on easy difficulty only. A tutorial and accessibility setting, never in PvP. |
| **Tutorial ladder** | Practical | Fight 1 teaches arrows, fight 2 one ailment (Drained, because AP is the game's core), fight 3 type signatures with the preview chip on, fight 4 next-move pips. Each fight adds one icon kind. |
| **Ally Synergy riders** | Speculative | Temtem-style card text "Synergy (Node ally): +1 AP". Adds 2v2 team building without a new status, because it's move text. Use sparingly on Rare+ moves. |
| **Market conditions (field effects)** | Speculative | One side-wide or field banner at a time (for example "Congestion: all moves +1 AP for 2 turns", a Gas field). Pokémon weather and Trick Room are the doubles headline mechanics, and Chainbound has none. A separate content pass, not part of this streamline. |
| **Meme as wildcard** | Speculative | Meme hits copy the target's most recent signature. Gives Meme chemistry without a row. Only when Meme gets its own pass. |
| **Replay "why" lines** | Practical | Battle report line: "Drained (Bot ▶ Node advantage) cost Validape 1 AP: Hammer Sync delayed to T3." Teaches cause and effect after the match. |

---

## 11. Recommendation and phased rollout

**Recommended end state (proposal): A + B under the Effects v2 umbrella. C as a harness experiment.**

Why: A alone fixes the board but leaves 57 chart facts. B alone gives a readable chart but leaves costume statuses. Together they give 9-11 words, 13 signatures and three symbols. That's the "name every icon after one match" bar, with real decisions added: the slot, tiers, team signatures, and AP and speed denial. C has the highest ceiling, but it's the only option that adds burst or tempo to a meta that already ends on turns 1-2, so it has to earn its place in the harness.

| Phase | What ships | Gameplay change | Engine | Gate before the next phase |
|---|---|---|---|---|
| **0. Truth pass** (now) | V1 Phase A card text. Bugs R02-R05 fixed by their owners. Backlash cells → no status. `[Deprecated]` names (C24). | None (Backlash had no body) | None-S | Card-text-matches-payload test green |
| **1. Display umbrella** | One formatter. 11-word icon sheet. Arrows with turn pips for costume statuses. Next-move pip and Shield pip. **Target preview chip.** Crypto headlines plus plain bodies. | None | M (UI) | Playtest: a new player names every icon after one match |
| **2. A rules** | Timed-stage field and costume rows as aliases. One duration rule. Ailment slot and tiers. Symmetric Sealed/Locked. Cleanse covers arrows. Hindered N. | Yes | L | Pricer re-run (`proof_shield`, `thread_lock`, `script_loop`, `momentum_drill`, `bug_payoff`, `crash_routine`), 2v2 sim within 0.42-0.58 mirrors, after R13 |
| **3. B signatures** | Matrix in Signature mode behind a flag. Taxed, Discount, Synced, Exposed-chem bodies. Optional own-type immunity. | Yes | M | Per-type Legacy vs Signature sweep. Frozen, Compressed and Shard watched. |
| **4. C prototype** (optional) | `enableChainMarks` in `Combat2_TestHarness` only | Harness only | L | Turn-1-2 KO rate doesn't rise. AI can sequence. Cronus playtests it. |
| **5. Server port** | Port the small rule table (13 signatures + ~11 keywords + 1 duration rule) when the battle service gains a status engine | — | M | Client/server parity tests by id |

Each phase leaves the game shippable. Phases 0-1 change no outcomes. Phases 2 and 3 are each one config or data flip with a sim gate.

---

## 12. Open questions for Cronus (each with a suggested default)

1. **Umbrella and order:** Effects v2 as one language, released as phases 0 → 3, with C in the harness? *Default: yes.*
2. **Ailment slot:** first ailment sticks (a different one fizzles, the same one tiers up), or the newest replaces the oldest? *Default: first sticks.* It's readable and gives a real decision, and the ally anti-synergy is the cost.
3. **Signature choices:** Encrypted = Jammed (or Locked 1 turn)? Glitched = Exposed (or keep Corroded)? Shard chip 8% or 5%? *Default: Jammed, Exposed, 8% with sims ready to drop to 5%.*
4. **Node's ally recipient:** OK to widen "good goes to the attacker" to "good goes to the attacker's side"? *Default: yes.* It's the one 2v2-native signature.
5. **Burn:** retire Rugged's escalation for Burn I/II (a Burned nerf)? *Default: yes.*
6. **Isolated and Leak:** they lose their only producers under B. Give each to one existing move, or retire them? *Default: retire unless a move adopts them in the same pass.*
7. **Cascade Failure:** retire, or move to a Glitched passive ("every 3rd chemistry hit you land on a target deals 25% MaxHP")? *Default: move it to a passive candidate, and don't build it in this streamline.*
8. **Hindered N (stat drops count for payoff moves):** *Default: yes, once arrows are timed (Phase 2), with re-pricing of `bug_payoff`, `script_loop` and `momentum_drill`.* This differs from V1's default "no", because under A many former debuff statuses become arrows and would otherwise stop counting.
9. **Chain payoff (C):** AP refund, damage, or tier-up? *Default: +1 AP refund, harness only.*
10. **Own-type immunity:** *Default: yes under B.*
11. **Immovable's swap immunity:** build "can't be forced to swap", or drop the text? *Default: drop the text (no forced-swap moves are live to make it matter).*
12. **Glitched:** keep the 50% misfire roll, or switch to "next move picks a random legal target"? *Default: switch to the random-target version for PvP readability.*

---

## 13. Verification notes

- Inventory counts and V1's corrections COR-01 to COR-10 were taken as verified (V1 check: 66 PASS). This pass spot-checked: reactions fire only on Advantage with no roll (`ChemistryResolver.cs:73`); AP +2/turn and cap 10, and the swap → PRIOR → speed order (`COMBAT_Resolution.txt` §1, §9); loadout 4-9 (`MOVE_LOADOUT_RULES_AND_UI_SPEC.md`); move category counts and the 23 / 52 split (`Moves.csv`); rarities of the moves named in §5.4.
- **New note for the handoff:** `NextMoveAPSurcharge` exists (`verification_lock`, `ChainlingInstance.cs:180`) but is clamped at 0 or above (`CombatActionEligibilityService.cs:356`, `CombatResolver.cs:1860`). Gas's Taxed can reuse it as is. Compressed's Discount needs a small signed hook.
- Cell counts in §6.2 come from the handoff §4.1 producer lists (sum 57). The "kept" count assumes the signature list in §6.1.
- No move's eff/AP was re-priced in this pass. Every band risk above is named for the pricer to confirm, not measured.
- Reference-game descriptions are summaries of publicly known mechanics, used for design lessons only.
