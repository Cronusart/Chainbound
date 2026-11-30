# PASSIVES V3 — re-audit after rarity v2

**PROPOSAL.** Nothing here is approved. No combat file was edited. Facts are the snapshot `chainbound_combat_snapshot_20261028_1818` plus the attached round docs. The check script is `passives_v3_check.py`. The 2v2 extension is `passives_v3_sim.py` (16 trials per pair, 153 pairs, seed 20261029).

CHECK_TALLY: 131 PASS / 0 FAIL / 131 claims

## (a) Headline

Thirty passive moves exist. Seven sit in a species pool, and twenty-three are in no pool. Immutable Ledger is the passive that makes a species: with it, Blockwyrm wins 79.8% of the 2v2 field, and without it that rate is 58.8% (**+20.96** points, one-sided). Patience is the other real one (**+7.35** on Hopoch). Streamlined Flow helps Humpacked (**+3.86**) and the species is still at 11.6%. Kindling (**+1.29**) and Status Resistance (**+1.84**) are small. Uplink (**-1.10**) and Parallel Passive (**-0.37**) show no gain at 16 trials. Twelve species have no passive at all, including the Bot starter and the Frozen starter. Two Rare candy passives, Low AP Surge and Low AP Burst, cannot fire after a normal turn's +2 AP. A Mythic coin-flip, Double-or-Nothing, is worth +0.20 AP a turn. The tick order is the one the design rules ask for. The misses are text, a dead gate, a Bot passive that drops a stat instead of AP, and two self-stage raises that skip Cipher Lock.

### Top recommendations

1. **PROPOSAL.** Repair Low AP Surge and Low AP Burst together, in data only. Gate both at `APAtMost:2`. Keep Surge at Speed +1. Change Burst from Speed +3 to `GainAP:1`. A lone gate fix would hand Burst a free Speed +3 every turn the bank was empty.
2. **PROPOSAL.** Make On-Miss passives belong to the fighter who was missed, and put Meme Momentum's miss drain on the card. Precision Focus and Reactive Ping currently answer both sides of every miss.
3. **PROPOSAL.** Rebuild Automated Pressure as "one living foe loses 1 AP at end of turn." Bot is the AP-denial type, and this is the only Bot passive. Leave it out of Kitsauto's pool.
4. **PROPOSAL.** Do not nerf Patience or Immutable Ledger in this round. Cap-2 Patience is **-2.94** on Hopoch (82.7% to 79.8%) and Hopoch stays with Blockwyrm. Round 23's rule is to build the bottom first. Measure that package, then decide the cap.
5. **PROPOSAL.** Send the passive `stageChanges` path through the same Cipher Lock gate utility stages already use. Desperation Surge and Gecko Guard skip it.

### Questions only Cronus can answer

Each default is what this proposal uses until he says otherwise.

1. **Low AP Burst, once the gate can fire: Speed +1, or +1 AP?** Default: +1 AP, Surge keeps Speed +1. Blocks the two dead rares. Doing only the gate makes Burst a tempo cheat.
2. **On a miss, who owns Precision Focus and Reactive Ping?** Default: the fighter who was attacked. Blocks the card text. The code today pays both sides.
3. **Meme Momentum's miss drains 1 AP and resolves once at end of turn. Keep that, and fix the card?** Default: yes. No Meme species yet (RV2-OQ2). Blocks the Mythic text only.
4. **Should Spite Counter also mirror chemistry ailments?** Default: no. Chemistry is the matchup. Blocks a hook in `ChemistryResolver`.
5. **Patience's Def cap, now or after the bottom-tier package?** Default: after. A cap of +2 is about 3 points and is not this round's work. Blocks Hopoch's row.
6. **Automated Pressure becomes a 1 AP drain on one foe, and stays out of every pool?** Default: yes. Blocks Kitsauto, which C08b just set, and it blocks a one-line fix in `DrainApEffect`.
7. **Kindling's player word becomes Burn, 6%, one end step, status id kept?** Default: yes, as round 24 backlog item 3, not a second edit. Blocks the glossary and nothing in the resolver.
8. **Any of the new passive concepts enter a learn pool in this round?** Default: no. The wild pools already pass the 3+1+signature band. Blocks every species that has an empty passive slot.
9. **Gecko Guard returns to Gilarime?** Default: no. It is Legendary, and Cryo Ray is already the only top rarity on that starter. A speed-trade rewrite can stay candy.
10. **Streamlined Flow's minimum cost of 1 stays?** Default: yes. Say it on the card. A 1 AP move becoming free would be a second action. Blocks Humpacked's text, not `zipped_strikes`.

## (b) Inventory

`MoveCategory.Passive` rows in `Moves.csv`: **30** (PV3-COUNT). No Common. Uncommon 2, Rare 18, Epic 3, Legendary 5, Mythic 2 (PV3-BAND-NONE-COMMON). The check script also asserts each move's trigger and that `Move_<id>.asset` exists. Pooled ids are exactly Uplink, Kindling, Streamlined Flow, Parallel Passive, Immutable Ledger, Patience Passive, Status Resistance (PV3-POOLED). The other 23 are in no species column (PV3-ORPHAN). A passive costs 0 AP, the bank caps at 10 (PV3-PASSIVE-CAP-CONST), and a Chainling can equip 2 (PV3-MAX-2). A passive cannot be selected as an action (PV3-NO-CAST).

Eighteen `Modifiers.csv` rows have Scope Passive (PV3-MOD-SCOPE). Those are inscriptions on a host move (swap-in, swap-out, Max HP%, Sticky Mirror, Tripwire, Parting Shot). They are not species passives. All-Stat Burn's own text says it is retired. This round does not re-rank them.

| Move | Rarity / type | Trigger | What the code does | Pool |
|---|---|---|---|---|
| Turn Start AP Gain | Epic / None | TurnStart | `GainAP:1` (PV3-PAY-AP) | none |
| On Hit Momentum | Rare / None | OnHit | 25% Atk +1, cap +3 (PV3-PAY-MOM). The id branch is skipped because a payload exists (PV3-DEFID-SKIP) | none |
| On Crit Bonus | Rare / None | None | No payload (PV3-PAY-EMPTY-CRIT). Id branch grants +1 AP on crit | none |
| Defensive Reflex | Legendary / None | EndOfTurn | 20% mitigation on any hit, and −1 AP at end of turn (PV3-PAY-REFLEX) | none |
| Sustain Regen | Rare / None | EndOfTurn | Heal 3% (PV3-PAY-REGEN) | none |
| Deep Sustain | Rare / None | EndOfTurn | Heal 6%, same rarity as Sustain Regen (PV3-PAY-DEEP) | none |
| Status Resistance | Rare / None | EndOfTurn | 50% cleanse, longest General debuff (PV3-PAY-SR, PV3-CLEANSE-LONG) | Hopoch |
| Emergency Recovery | Rare / None | HP ≤ 25, once | Heal 15% (PV3-PAY-EMERG) | none |
| Precision Focus | Rare / None | OnMiss | No payload. 75% refund 1 AP. Fires for both sides of the miss (PV3-MISS-BOTH, PV3-PAY-EMPTY-PING) | none |
| Reactive Ping | Rare / None | OnMiss | No payload. 5% max HP to the other fighter, both sides of the miss | none |
| Low AP Surge | Rare / None | TurnStart | Speed +1 if AP ≤ 1 after regen (PV3-PAY-SURGE, PV3-PAY-LOW) | none |
| Low AP Burst | Rare / None | TurnStart | Speed +3 on the same gate (PV3-PAY-BURST) | none |
| Spite Counter | Rare / None | None | 33% mirror of a move-applied debuff (PV3-SPITE-MOVE). Chemistry does not call it (PV3-SPITE-NO-CHEM) | none |
| Desperation Surge | Epic / None | HP ≤ 33, once | Melee Atk +2 and +1 AP (PV3-PAY-DESP). The stage write skips Cipher Lock (PV3-BUFFGATE-SKIP) | none |
| Fee Collector | Rare / Gas | None | No payload (PV3-PAY-EMPTY-FEE). Drains 1 from the first opposing actor who has more AP, before actions resolve (PV3-FEE-BEFORE-ACT, PV3-FEE-NOT-IMPLICIT) | none |
| Immutable Ledger | Legendary / Block | OnDamageTaken | No payload (PV3-PAY-EMPTY-LEDGER). First hit of the turn: 20% less, +1 AP (PV3-LEDGER-FIRST) | Blockwyrm, flagship |
| Firewall Passive | Rare / Encrypted | OnDamageTaken | Projectile hits, including spread, 25% less (PV3-PAY-FIRE) | none |
| Conductive Counter | Legendary / Forked | OnDamageTaken | Once a turn, 15% of contact damage back, +1 AP | none |
| Patience Passive | Rare / Staked | EndOfTurn | Def +1, cap +6 (PV3-PAY-PAT), and 5% heal if you dealt no damage | Hopoch |
| Stake Refund | Epic / Staked | OnBuffExpired | +1 AP (PV3-PAY-STAKE) | none |
| Streamlined Flow | Legendary / Compressed | OnAction | −1 AP while HP is above 70, cost floors at 1 (PV3-PAY-FLOW, PV3-STREAM-FLOOR). That action also drops Def 1 | Humpacked, flagship |
| Automated Pressure | Rare / Bot | EndOfTurn | Random foe, random core stat, −1 (PV3-PAY-BOT, PV3-RAND-SPEED) | none |
| Unstable Code | Rare / Glitched | TurnStart | Random core stat +1 or +2, every turn (PV3-PAY-GLITCH) | none |
| Parallel Passive | Rare / Shard | OnAllyHit | 25% Speed +1, cap +2 (PV3-PAY-PAR) | Crackett |
| Shattered Armor | Rare / Shard | OnHit | Super-effective hit: 5% mitigation this turn and +1 AP, once a turn | none |
| Double-or-Nothing | Mythic / Meme | EndOfTurn | 60% +1 AP, 40% −1 AP. Expected value +0.20 AP (PV3-DON-EV) | none |
| Meme Momentum | Mythic / Meme | EndOfTurn | A landed hit: both Atk +2 and +2 AP. An attack that missed: both Atk −1 and −1 AP (PV3-MEME-DRAIN). Once, at end of turn | none |
| Gecko Guard | Legendary / Frozen | HP ≤ 50, once | Def +2 and Speed +1. `RechargeTurns` 999 is unused because the move cannot be cast (PV3-PAY-GECKO) | none |
| Uplink | Uncommon / Node | OnAction | No payload (PV3-PAY-EMPTY-KIND). An ally you buffed gains 1 AP, once per ally per turn (PV3-UPLINK) | Validape |
| Kindling | Uncommon / Burned | OnHit | No payload. A damaging hit that leaves the foe alive applies Kindled for 1 end step at 6% (PV3-KINDLED-APPLY, PV3-KINDLED-ROW, PV3-KINDLED-TICK) | Cinislug |

Low AP Surge and Low AP Burst are dead in ordinary play (PV3-LOWAP-DEAD). Turn regen is +2 and it runs before turn-start passives (PV3-AP-PER-TURN, PV3-ORDER-AP-THEN-PASSIVE). A fighter who ended at 0 opens at 2, and the gate asks for 1 or fewer. The gate can still pass while Thread Lock blocks the regen.

Kindling on Cinislug's 134 HP truncates to 8 (PV3-KINDLE-CHIP). Patience's Def +6 is a 4.0× defense multiplier; a cap of +2 is 2.0× (PV3-STAGE-CAP6).

Wild learn pools pass the 3+1+signature band, off-type exceptions excluded (PV3-POOL-BAND). Twelve pooled species carry no Passive move: Balloom, Cofi Lootwak, Deghoul, Forkrook, Gilarime, Keyper, Kitsauto, Kodiax, Kreechank, Marrowhead, Minefolk, Rattlestake (PV3-NO-PASSIVE-SPECIES).

## (c) Power, by species and by rarity

The sim strips one passive from that species only. Opponents keep theirs. Delta is win rate with the passive, minus win rate without it, in percentage points. 16 trials, 153 pairs (PV3-SIM-DELTAS).

| Passive | Species | With | Without | Delta |
|---|---|---|---|---|
| Immutable Ledger | Blockwyrm, Legendary | 79.8% | 58.8% | **+20.96** |
| Patience Passive | Hopoch, Rare | 82.7% | 75.4% | **+7.35** |
| Streamlined Flow | Humpacked, Uncommon | 11.6% | 7.7% | **+3.86** |
| Status Resistance | Hopoch, Rare | 82.7% | 80.9% | **+1.84** |
| Kindling | Cinislug, Common | 33.1% | 31.8% | **+1.29** |
| Parallel Passive | Crackett, Epic | 81.2% | 81.6% | **-0.37** |
| Uplink | Validape, Common starter | 58.1% | 59.2% | **-1.10** |
| Patience cap +2 (both still equipped) | Hopoch | 82.7% | 79.8% | **-2.94** |

Blockwyrm without Ledger falls into the middle of the field. The passive is the species, and it is a Legendary signature on a Legendary wall. That is the right place for a make-or-break passive.

Patience is a Rare on a Rare, and +6 Def by the late fight is a 4× defense. It is the reason Hopoch leads. Status Resistance on the same body is a small cleanse. Kindling is a real Burned rule and a small 2v2 number, which matches an 8 HP chip on a 134 HP body beside Rugged. Streamlined Flow is doing its job on a body whose attack stat is the problem round 23 already named. Uplink and Parallel are not carrying their species. Crackett is an Epic striker with or without the speed coin-flip. Validape's Uplink is the decided Node routing passive (an ally you buffed, not any Support). The slot still replaces a hit, and at 16 trials the passive does not pay that slot back.

Rarity outliers among the unpooled cards, from the payloads rather than the robin (the species sim does not run them):

- **High for the band.** Turn Start AP Gain is a typeless Epic that grants +1 AP every turn. Deep Sustain is the same Rare as Sustain Regen at double the heal. Low AP Burst's Speed +3 is a 2.5× speed multiplier if the dead gate is opened and the 3 is left alone. Meme Momentum, on a hit, is both Atk +2 (2.0×) and +2 AP.
- **Low for the band.** Double-or-Nothing is Mythic for +0.20 AP a turn. On Crit Bonus is a Rare that pays only on a crit. Emergency Recovery is one 15% heal. Parallel's 25% Speed +1 did not move Crackett.

Fee Collector is the Gas passive and it is in no pool (PV3-FEE-ORPHAN). Deghoul's signature is Transaction Tax, an Epic active steal of 1 AP (PV3-GAS-TAX-ACTIVE). Putting Fee Collector back would stack a second tax and would break the band: it is Rare on a Common body. Leave it candy.

## (d) Readability

Round 24's glossary is Burn, Charged, Drained, Anchored, Isolated, Leak, Trapped, Glitched, Sealed, Locked, Exposed, Regen. Kindled merges into Burn. One-off effects stay in the passive's own sentence. This pass does not data-fold a stage onto a status, which round 24 already rejected.

Passives that create or depend on a named status round 24 wants to fold or stop teaching:

| Passive | Status | Round 24 | Rewritten text (**PROPOSAL**) |
|---|---|---|---|
| Kindling | Creates Kindled, duration 1, 6% | MERGE into Burn. Keep the id | "A damaging hit that leaves a foe alive Burns them for 6% max HP at end of turn." |
| Status Resistance | Cleanses one General debuff | Keep the ids. Do not fold them into bare stages | "At end of turn, 50% chance to clear your longest ailment. Stat arrows stay. Chemistry stays." |
| Spite Counter | Mirrors a debuff status | Same. A stage-fold would make this see fewer ailments | "When a move puts a harmful ailment on you, 33% chance to put the same ailment on the attacker." |
| Stake Refund | Pays when a buff status ends | Buffs that are real statuses still end. A permanent-stage fold would kill this | "When a buff on you ends, gain 1 AP." |
| Firewall Passive | Does not apply the Firewall status. The display name collides with it | Firewall the chemistry shield keeps its own pip | Display name **Cipher Screen**. "Projectile hits, including spread, deal 25% less." |

Uplink, Patience, Ledger, Streamlined Flow, and the heal passives already say the effect in their own sentence. Meme Momentum's rewrite, if question 3 stays yes: "At end of turn, if you landed a hit, both Atk rise by 2 and you gain 2 AP. If you attacked and missed, both Atk fall by 1 and you lose 1 AP." Streamlined Flow's rewrite: "While you are above 70% HP, your moves cost 1 less AP (minimum 1) and each action drops your Def by 1."

Kindling's sentence is round 24 backlog item 3. Do not edit `kindling`'s numbers, and do not add a status to `cinder_burst`.

## (e) Type identity

Profiles are `COMBAT_TypeProfiles.md`. Bot is AP denial. Meme has no chemistry. A typed passive has to be the thing the typeless version cannot do.

| Passive | Profile | Fit |
|---|---|---|
| Uplink | Node routes AP | Fits. It pays the ally you buffed. It does not pay for a heal. That was the withdrawn Relay Dividend, and it stays withdrawn |
| Kindling | Burned attrition | Fits. Decided at 6%. Do not replace it |
| Patience Passive | Staked patience | Fits, and the uncapped ramp is why the Rare leads |
| Immutable Ledger | Block wall | Fits. First hit hurts less and pays 1 AP |
| Streamlined Flow | Compressed efficiency | Fits. The floor at 1 AP is what keeps it a discount instead of a free action |
| Parallel Passive | Shard team scaling | A speed coin-flip is thin next to Shard Partition. It does not step on another type. It also does not carry Crackett |
| Automated Pressure | Bot AP denial | **Miss.** It drops a random stat. That is Glitched's job. Kitsauto, the only Bot, has no passive (PV3-BOT-NOT-POOLED) |
| Fee Collector | Gas taxes AP | Fits the profile and is unpooled, because Transaction Tax already is the Gas signature |
| Firewall Passive | Encrypted protection | Fits, and it is Rare, so it cannot legally enter Common Keyper |
| Conductive Counter | Forked spread | A contact reflect is adjacent, not the spread. Unpooled Legendary |
| Gecko Guard | Frozen speed control | **Miss.** One Def +2 is a wall button. Gilarime has no passive (PV3-GECKO-ORPHAN) |
| Unstable Code | Glitched chaos | Fits. It always rolls, which the word "can" softens |
| Shattered Armor | Shard precision | Fits a super-effective payoff. The learn-pool pass already took it off Marrowhead |
| Double-or-Nothing, Meme Momentum | Meme risk | Fit, and they stay unpooled until a Meme body exists (PV3-MEME-ORPHAN) |
| The typeless Rare pile | — | On Hit Momentum, the regens, the miss pair, Spite, and the dead Low AP pair are candy. They do not give a type its identity |

## (f) Resolution order

The tick rule holds.

- End-of-turn passives run at `CombatResolver.cs:525`, then status ticks at `:538` (PV3-ORDER-EOT). Kindled's 6% is inside that status pass, at `StatusProcessor.cs:122`, so Status Resistance can clear it first (PV3-KINDLED-TICK). That is the C13 order, already in this snapshot.
- Bench recharge runs after the active end step, at `CombatResolver.cs:564`, and it skips active fighters (PV3-ORDER-BENCH, PV3-ORDER-BENCH-SKIP).
- Owned status stages revert when the status expires (`StatusProcessor.cs`, PV3-REVERT). Passive stage writes are permanent. Patience's Def does not end. That is why the cap matters, and it is not a status-tick bug.
- Turn AP (+2) is granted in `StatusProcessor.cs:467` before turn-start passives (PV3-ORDER-AP-THEN-PASSIVE). Low AP reads the post-regen bank on purpose.

On a hit, the order is chemistry (`CombatResolver.cs:2321`), then passive mitigation (`:2360`), then the damage number, then Kindling if the foe lived (`:2501`), then on-hit and on-damage passives (`:2665`) (PV3-ORDER-HIT). Chemistry on the hit is the reaction, not a tick. Passive mitigation is inside the damage number. Kindling's burn waits for the end step, after passives. No passive tick races a status tick.

Two gaps are real and they are not tick-order bugs:

- `TriggerPassiveMove` (`CombatResolver.cs:4519`) writes `stageChanges` with no Cipher Lock check. Utility `ChangeStage` does check. Desperation Surge and Gecko Guard use the open path (PV3-BUFFGATE-SKIP).
- `DrainApEffect` resolves its target with no rng and no context (`UtilityEffectExecutor.cs:1112`). `RandomEnemy` therefore falls through to whatever target the trigger passed. An end-of-turn passive's target is the owner. A `DrainAP` aimed at `RandomEnemy` would drain you (PV3-DRAIN-RANDOM). No current passive uses that shape. Automated Pressure uses `RandomStageChange`, which does pass context, so the live Bot passive hits a foe.

## (g) Proposals

All **PROPOSAL**. None of these enter a learn pool. The band is already legal, and round 23 plus C07, C08b, and C18 own the rows a swap would touch. Sim deltas below are the 16-trial strip where the passive is already equipped. Grafts that the sim does not run are marked "not in the robin."

### Build out what is empty or partial

**1. Low AP Surge and Low AP Burst. Engine: None.**

`Moves.csv` `low_ap_surge` and `low_ap_burst`.

- Surge condition `Self:APAtMost:1` → `Self:APAtMost:2`. Utility stays `ChangeStage:Speed:1:100%:Self:6:false:low_ap_surge`.
- Burst condition the same. Utility becomes `GainAP:1:100%:Self:low_ap_burst`.
- Text, Surge: "After turn AP gain, if you have 2 AP or fewer, Speed +1."
- Text, Burst: "After turn AP gain, if you have 2 AP or fewer, gain 1 AP."

Sim delta: not in the robin. Both are worth 0 today. After the change, an empty bank is Speed +1 or +1 AP, which is inside a Rare and under the Epic that grants +1 AP every turn.

**2. Automated Pressure. Engine: Small.**

`UtilityEffectExecutor.DrainApEffect` must pass rng and context into `ResolveUtilityTarget`, the way `ApplyRandomStageChange` already does. Then the row becomes:

`DrainAP:1:100%:RandomEnemy:automated_pressure`

Text: "At end of turn, one living foe loses 1 AP."

Do not use `AllEnemies`. That opcode already works and would tax both foes every turn, which is above a Rare. Sim delta: not in the robin. Kitsauto's pool is not touched.

**3. Gecko Guard. Engine: None.**

Clear `StageChanges` and `RechargeTurns`. Keep `TriggerOnce` and `HPBelowThreshold` 50. Utility:

`ChangeStage:Speed:1:100%:Self:6:false:gecko_self|ChangeStage:Speed:-1:100%:SingleEnemy:-6:false:gecko_foe`

Text: "Once, the first time you drop to half HP, your Speed rises by 1 and the attacker's Speed falls by 1."

The on-damage trigger passes the attacker as the other fighter, and `ChangeStage` with `SingleEnemy` uses that target. Cipher Lock will see the self raise, because this path is utility. It stays candy. Two Legendaries cannot sit on Gilarime. Sim delta: not in the robin.

**4. On Crit Bonus. Engine: None.**

Set trigger to `OnCrit` and utility `GainAP:1:100%:Self:on_crit_bonus`. The payload suppresses the id branch (PV3-DEFID-SKIP), and the gain still happens. Text stays "Crits grant +1 AP." Sim delta: not in the robin.

**5. Patience, deferred. Engine: None, when it is time.**

`ChangeStage:MeleeDef:1:100%:Self:6` → cap `2`. Text: "At end of turn, Def +1, up to +2. If you did not attack, heal 5% max HP." The 16-trial cost is **-2.94**. Not this round.

### New concepts for species with no good passive

These are concepts, not pool edits. Each uses an opcode that already runs.

**6. Forked — Split Dividend. Engine: None. Do not give it to Forkrook yet.**

The opcode `GainApIfDistinctTargetsHitAtLeast` already runs, and from a passive it counts the **side's** distinct foes, because `sourceTeam` is set. The card has to say that.

- Id `split_dividend`, Passive, Forked, Uncommon, trigger `EndOfTurn`, utility `GainApIfDistinctTargetsHitAtLeast:2:1:split_dividend`.
- Text: "At end of turn, if your side hit two different foes this turn, gain 1 AP."
- Sim delta: not in the robin. Forkrook's pool is a round 23 row. Charged Relay is the Epic version of a related payoff; this is the smaller passive, and it waits for a free Uncommon slot.

**7. Staked support — Quiet Yield. Engine: Small. Do not give it to Rattlestake yet.**

Rattlestake has no passive. Patience's idle heal is the right shape, and the Def ramp is the part that should stay on Hopoch.

- Needs one resolve condition, `Self:NoDamagingMove`, the same ledger check `ApplyPatienceHeal` already uses.
- Id `quiet_yield`, Passive, Staked, Uncommon, trigger `EndOfTurn`, heal 4, condition that new token.
- Text: "At end of turn, if you did not attack, heal 4% max HP."
- Sim delta: not in the robin. `ap_reserve` is round 23's Rattlestake row. This concept waits.

**8. Encrypted — no new row.** Cipher Screen is Firewall Passive with a display name. Keyper is Common, the passive is Rare, and the band allows one move at Uncommon above the body. Demoting it is a separate rarity call. Default: leave the Rare in candy.

**9. Mined, Glitched, Gas, Shard bow, second Mined.** No new passive. Extraction Hit was decided as an active (RV2-D6). Spite Counter is the Glitched mirror and it is typeless candy. Fee Collector must not join Transaction Tax. Shattered Armor already left Marrowhead so the band would hold.

## (h) Ranked backlog

**PROPOSAL.** Effort is S/M/L. Dependencies are the Codex tasks C01–C24 and round 24's R-items. Tests are names plus the assertion. None of these edit a pool.

| # | Action | Impact | Effort | Files | Depends on | Test |
|---|---|---|---|---|---|---|
| 1 | Low AP gate `APAtMost:2`; Burst becomes `GainAP:1` | Two dead rares start matching their cards, and Burst is not Speed +3 | S | `Moves.csv` `low_ap_surge`, `low_ap_burst` | None. Not a C-task row | `LowApSurge_FiresWhenRegenLeavesTwoAp`: end at 0, regen to 2, Speed becomes +1. `LowApBurst_GainsOneApNotThreeSpeed`: same setup, AP +1, Speed unchanged |
| 2 | On-Miss passives run for the fighter who was hit | Precision Focus and Reactive Ping match "they missed me" | S | `CombatResolver.cs` the pair of `OnMiss` calls at 2301 and 2302 | None | `OnMissPassive_BelongsToTheDefender`: the attacker's miss refunds nothing and pings nothing on the attacker |
| 3 | Meme Momentum card names the miss drain and the end step | The Mythic says what it does | S | `Moves.csv` `meme_momentum` Description | Question 3. No pool. RV2-OQ2 | `MemeMomentumCard_NamesTheMissDrain`: description contains "lose 1 AP" |
| 4 | Streamlined Flow card names the floor of 1 | Humpacked's signature stops reading as a free move | S | `Moves.csv` `streamlined_flow` Description | Do not touch `zipped_strikes` | `StreamlinedCard_SaysMinimumOne`: description contains "minimum 1" |
| 5 | Kindling sentence uses Burn, 6%, one end step | Glossary, no number change | S | `Moves.csv` `kindling` Description | Round 24 item 3. Not a second edit. C21 stays the Burned Tokens heal | `KindlingCard_SaysBurnAndSixPercent`: description contains "6%" and does not contain "Kindled" |
| 6 | Status Resistance sentence | Players stop hunting a status name | S | `Moves.csv` `status_resistance` Description | After C13. Behavior stays 50%, longest, General only | `StatusResistanceCard_DoesNotNameAStatus`: description has no status enum |
| 7 | Cipher Screen display name | Encrypted passive stops wearing the Firewall status's name | S | `Moves.csv` `firewall_passive` DisplayName | Round 24's Firewall pip is HUD-only. This is the passive's name | `FirewallPassive_DisplayNameIsCipherScreen` |
| 8 | Automated Pressure drains 1 AP from one foe | Bot's only passive matches AP denial | S engine, S data | `UtilityEffectExecutor.cs` `DrainApEffect`; `Moves.csv` `automated_pressure` | Question 6. Not Kitsauto. Not C08b | `AutomatedPressure_DrainsOneFoeNotSelf`: end step, one foe −1 AP, owner AP unchanged |
| 9 | Passive `stageChanges` use `BuffGate` | Cipher Lock covers Desperation Surge and Gecko Guard | S | `CombatResolver.cs` `TriggerPassiveMove` near 4519 | Same file as C13. Land after C13, different method | `PassiveStageRaise_RespectsCipherLock`: Desperation Surge applies 0 Atk while Cipher Locked, and still grants the AP |
| 10 | On Crit Bonus becomes a real `OnCrit` + `GainAP` row | The effect survives without the id branch | S | `Moves.csv` `on_crit_bonus` | None | `OnCritBonus_GrantsApFromPayload`: crit grants 1 AP and the move's trigger is `OnCrit` |
| 11 | Gecko Guard speed trade, recharge cleared, still unpooled | Frozen candy matches speed control | S | `Moves.csv` `gecko_guard` | Question 9. Not Gilarime's pool | `GeckoGuard_TradesSpeedOnceAndIsNotInGilarime` |
| 12 | Patience cap +2 | Hopoch comes off a 4× defense | S, **deferred** | `Moves.csv` `patience_passive` cap `6` → `2` | After round 23's bottom package is measured. Question 5 | `Patience_DefRampCapsAtPlus2`: third end step does not pass Def +2, idle heal still happens |

C01–C12, C18, and C15–C17 are counts, pools, signatures, odds, and the manifest. This backlog does not edit those rows. C13 is Status Resistance's cleanse; item 6 is text after that behavior. C19 is HODLed, and Patience's cap is not a stealth edit to `yield_spike`. C21 is Burned Tokens; Kindling's 6% and duration 1 stay. C24 is deprecation text. Round 24 items 1, 2, 4–12 are HUD, chemistry cells, and timed-stage hooks. Item 5 here is their item 3. Round 23 owns `zipped_strikes`, `gas_cloud`, `cinder_burst`, `ap_reserve`, `bug_payoff`, and the Forkrook pool. Items 1–12 do not touch them.

## (i) What works, what doesn't, what could be better

**Works.** The end step is in the right order: passives, then status, and recharge still ticks on the bench. Ledger, Patience, Kindling, Uplink, and Streamlined Flow do what their payloads and id branches say, including Kindling's "only if they lived" and the 1-turn Burn. The learn pools that have a passive put it inside the band. Meme's two passives are unpooled, which matches "no Meme body yet." Uplink did not slide back into "any Support pays."

**Doesn't.** Low AP Surge and Low AP Burst are candy that cannot happen. Precision Focus and Reactive Ping pay the wrong fighter half the time. Meme Momentum drains AP on a miss and the card is silent. Automated Pressure is a stat drop wearing a Bot label. Desperation Surge and Gecko Guard ignore Cipher Lock. Double-or-Nothing is a Mythic for a fifth of an AP. Deep Sustain is Sustain Regen again at twice the rate and the same rarity. Twelve species, including both non-Node starters, have no passive.

**Could be better.** One Bot drain, one Frozen speed trade, and two honest Low AP cards, all without a pool edit. Patience's cap is the real balance knob, and it can wait until the bottom of the field can hit. Parallel and Uplink do not need a number change until a longer trial says the 1-point dip is real. Fee Collector can stay candy beside Transaction Tax.

## (j) Questions

The ten questions, with the defaults this proposal is using, are in section (a). They block the Low AP pair, the miss passives, the Meme card, chemistry-mirroring, Hopoch's cap, the Bot drain, Kindling's word, any pool edit, Gecko Guard's species, and Streamlined Flow's floor.

## Check

`python3 passives_v3_check.py` reads the snapshot and this file. `python3 passives_v3_sim.py` is the 16-trial strip. The species sim's import path is `/tmp/species_balance/round22/`; this run points that path at the snapshot's `projected_meta_2v2_sim.py` and round 22's `power_core.py`. The species sim does not fight Fee Collector, the Low AP pair, the miss pair, Meme Momentum, Conductive Counter, Spite, Defensive Reflex, or Firewall Passive, because none of them are in a learned loadout. Its `add_stage` also refuses a raise under Cipher Lock, which matches utility stages and does not match the passive `stageChanges` path. Those two ids are not in the robin.

CHECK_TALLY: 131 PASS / 0 FAIL / 131 claims
