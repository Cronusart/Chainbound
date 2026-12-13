# PASSIVES V6

**PROPOSAL.** Docs only. No combat file was edited. No branch, no commit, no push, no pull request. Facts are the snapshot `cb_snap_r61_20261127_0309` (local tree, 2026-11-27 ~3:09 AM CST). `passives_v6_check.py` re-reads that tree. `passives_v6_sim.py` wrote every fight number below.

This round starts from Passives v5 (2026-11-04). The lens is still passives. Speed, the move-cost curve, AI, the AP economy, held decisions, type chemistry, and status producers are not re-litigated. What follows is the live set of thirty, what changed in the seven weeks after V5, and the proposals that survive the same package-N ceiling.

## (a) Headline

Thirty passives are still in the data, the same thirty V5 named, and seven are still in a learn pool. The package-N fight length reproduces on this snapshot: 1v1 early/mid/late **104/90/52** and 2v2 **240/232/202** out of 272. That is the ceiling the type-chemistry v6 round and the rounds before it used. Team 0 acts first in 822 of 1632 fights, rider casts are 3320, and priority-tagged casts are 50.

Four V5 holes are still open: Reactive Ping fires on every miss, Deep Sustain is still a second Sustain Regen, Streamlined Flow still drops Def on a 1 AP move it cannot cheapen, and Double-Spend Guard is still not in the tree. The one real data change since V5 is Low AP Burst. V5 recorded both low-AP gates at 2. Burst now opens only at 1 AP after regen, so a normal +2 regen does not pay it and a cut regen does. Mined is still the only type with no passive. Common is still an empty rarity tier. Putting Turn Start AP Gain on every body shortens fights hard (1v1 mid 90 to 132). A 0 AP end-of-turn heal lengthens them.

### Top 5 PROPOSALs

1. **Ship Double-Spend Guard, and do not add the regen tax.** Typeless, Rare, passive, 0 AP, Candy, any species. After the holder loses 1 AP to hostile drains in a turn, further hostile drains that turn are blocked. Regen cuts and Taxed still apply. There is no global cap. Script Cap stays unbuilt. On the drain clock the guard raises 1v1 mid from 62 to 66 and 1v1 late from 32 to 38. Both stay under the reproduced N ceiling (66 against 90, 38 against 52). A next-turn regen cut after a block does not buy those turns back (same 66 and 38). Hopoch keeps Patience and drops Status Resistance if both slots are full. Seeds stay under N.
2. **Make Deep Sustain the low-HP heal.** Both cards currently heal 3% of Core HP at end of turn. **PROPOSAL:** while under 50% HP, heal 5% of Core HP at end of turn. Candy. Equipping it in every free slot lengthens fights: 1v1 mid 90 to 78, 1v1 late 52 to 40, 2v2 mid 232 to 224. Every seed stays under its own baseline.
3. **Charge Streamlined Flow's Def drop only when the discount reduced the AP paid.** Above 70% HP the passive lowers cost by 1 and then floors a positive cost at 1, so a 1 AP move keeps its cost and still loses 1 Def. The honest rule leaves that Def in place. Every unjittered cell is delta 0, and every seed matches that seed's baseline. Humpacked's pool does not change.
4. **Fire Reactive Ping only on a dodge.** The card already says "when you dodge." The resolver calls OnDodge on every miss. The fix deletes damage instances, so the by-turn-2 share cannot rise. The expected-damage clock does not roll misses, so this arm has no fight line. Candy.
5. **Add Zero Balance as the 0 AP payoff.** Typeless, Rare, passive, 0 AP, Candy. At end of turn, if you have 0 AP, heal 4% of Core HP. It uses the existing heal and an `APAtMost:0` gate. No new status. On the N clock, 1v1 mid goes from 90 to 80. On the drain clock, 1v1 mid goes from 62 to 56. Seeds stay under baseline. This is the niche payoff D-08 left room for. It is not an AP gift. Turn Start AP Gain, given to every body, fails D-02 (1v1 mid 132).

## (b) Verification

`python3 passives_v6_check.py` with `CB_SNAP` pointed at the snapshot. The tally is printed by that script and copied at the bottom of this file after the run that includes this document.

Check ids: C01 C02 C03 C04 C05 C06 C07 C08 C09 C10 C11 C12 C13 C14 C20 C21 C22 C23 C24 C30 C31 C32 C33 C34 C35 C36 C37 C38 C39 C40 C41 C42 C43 C44 C45 C46 C47 C48 C49 C50 C51 C52 C53 C54 C55 C56 C57 C58 C59 C60 C61 C62 C63 C64 C65 C66 C67 C68 C69 C70 C71 C72 C73 C74 C75 C76 C77 C78 C79 C80 C81 C82 C83 C84 C85 C86 C87 C88 C89 C92.

| Id | What it locks |
|---|---|
| C01 C02 C03 | 30 passives, same ids as V5, no Common, 2/18/3/5/2 by rarity, every AP cost 0 |
| C04 C53 C54 C55 C56 C87 | Pooled set is Uplink, Kindling, Streamlined Flow, Parallel Passive, Immutable Ledger, Patience, Status Resistance. Hopoch learns both Staked passives under Yield Spike |
| C05 C06 C86 | Eleven playable species have no pooled passive. 17 playable, 19 in the database. Every secondary type is 0 |
| C07 C08 | Two passive slots. Typeless equips on anyone. A typed passive equips on its primary type, or on a Meme primary, or as an off-type exception. No passive is an off-type exception |
| C09 C10 C11 C12 | Mined has no passive. Meme passives equip on ghost only, so zero playable holders. Common is empty |
| C13 C14 C69 | Double-Spend Guard, Dry Fire, Script Cap, Cold Wallet, and the rejected post moves are absent |
| C20 C21 C22 | End-step passives, then status ticks, then bench recharge. Regen runs before turn-start passives. Fee Collector runs after those passives |
| C23 C24 | On a hit: chemistry, then passive mitigation, then the damage number, then Kindling only if the foe lived |
| C30 C35 C36 C37 C38 | Deep Sustain copies Sustain Regen. Kindling's card says Burn. There is no Burn status. The engine applies Kindled for 1 turn at 6% of full max HP. Unstable Code always rolls |
| C31 C32 C33 C34 | Reactive Ping's OnDodge call is outside the dodge branch. Meme Momentum sets stages with no Cipher Lock gate. Desperation Surge and Gecko Guard go through that gate |
| C39 C40 C75 C76 | Streamlined Flow's floor. Surge gates at 2. Burst gates at 1, which is the 2026-11-04 retune. V5 had recorded both at 2 |
| C41 C42 C65 | Automated Pressure is the on-target Bot drain and stays out of Kitsauto. Fee Collector is the turn-start drain of a richer foe, speed breaks ties, and it stays unpooled |
| C43 C44 C45 C46 | Gecko Guard's once-per-battle Def +2 and Speed +1. Patience's Def cap is 6 and the idle heal is 5% of the sustain anchor. Spite Counter has one call site, on move-applied debuffs. Double-or-Nothing is a 60% coin |
| C47 C48 C49 C50 C92 | Ledger's first-hit gate and AP. Precision Focus refunds the attacker who missed. Meme has zero chemistry cells. A passive with a utility payload skips the old id branch. The first-hit tax still sees a count of 1 because the increment happens before the trigger and the test is `<=` |
| C51 C52 C57 C58 C59 C60 | Status Resistance cleanses the longest debuff at 50%. Cipher Screen is the projectile cut. Turn Start AP Gain is +1 AP, Epic, unpooled. Defensive Reflex mitigates every hit and taxes the first. Conductive Counter is contact, 15%, once a turn, plus 1 AP. Uplink pays an ally for a buff status or a positive stage |
| C61 C62 C63 C64 | Every passive has a Move asset and the asset category count is 30. Wild pools pass the 3+1+signature band. Starters keep a single top rarity. Hopoch's design note still calls Patience the signature |
| C66 C67 C77 | Heals read Core HP. Emergency Recovery's once-per-battle flag is stored even when the heal cannot land because HP is already 0 |
| C78 C79 C80 | One intact block unless an override removes it. Armor is ordinary mitigation and is not cleared by a new block. Authored wall hit drains are 1 AP. DUR 8.1-a through 8.1-e are the passive MaxHP% modifiers |
| C81 C82 C83 C84 C85 | Blockwyrm's note still names Bulwark Blow. Marrowhead's note still lists Shattered Armor. Balloom's note still names Desperation Surge. Shattered Armor and Stake Refund stay unpooled |
| C68 C70 C86 | Inventory is 30 lines. Meme Momentum's card already states the miss drain |
| C71 C72 C73 C74 C88 C89 | This file contains every check id, every sim line, every inventory line, and every hold line, it is labeled PROPOSAL, and it does not change a learn pool |

## (c) Passive inventory

A holder of `-` means the id is in no species pool. `engine-id` means the CSV row has no utility or stage payload and the resolver branches on the id. `playable` is how many of the 17 battle species can equip it with no entanglement. `all` adds Ghost and Cofi Lootwak. Ghost is Meme, so it can hold every typed passive, and it is the only body that can hold the two Meme passives. No proposal changes a learn-pool membership.

Trigger counts on the N clock, mid 1v1, 272 fights: Patience raised Def on 62 of 70 holder end-steps, Streamlined Flow dropped Def on all 42 holder actions spent above 70% HP, and Immutable Ledger marked a first hit 144 times (`TRIG`).

```
INV turn_start_ap_gain | Turn Start AP Gain | None | Epic | TurnStart | - | GainAP:1:100%:Self:turn_start_ap_gain
INV on_hit_momentum | On Hit Momentum | None | Rare | OnHit | - | ChangeStage:MeleeAtk:1:25%:Self:3:false:on_hit_momentum
INV on_crit_bonus | On Crit Bonus | None | Rare | OnCrit | - | GainAP:1:100%:Self:on_crit_bonus
INV defensive_reflex | Defensive Reflex | None | Legendary | OnDamageTaken | - | IncomingDamageMitigation:20%:Any:defensive_reflex/NextMoveAPSurcharge:1:100%:SingleEnemy:defensive_reflex_tax
INV sustain_regen | Sustain Regen | None | Rare | EndOfTurn | - | heal3
INV deep_sustain | Deep Sustain | None | Rare | EndOfTurn | - | heal3
INV status_resistance | Status Resistance | None | Rare | EndOfTurn | hopoch | Cleanse:1:50%:Self:status_resistance
INV emergency_recovery | Emergency Recovery | None | Rare | HPBelowThreshold | - | heal15
INV precision_focus | Precision Focus | None | Rare | OnMiss | - | RefundAP:1:75%:Self:precision_focus
INV reactive_ping | Reactive Ping | None | Rare | OnDodge | - | engine-id
INV low_ap_surge | Low AP Surge | None | Rare | TurnStart | - | ChangeStage:Speed:1:100%:Self:6:false:low_ap_surge
INV low_ap_burst | Low AP Burst | None | Rare | TurnStart | - | GainAP:1:100%:Self:low_ap_burst
INV spite_counter | Spite Counter | None | Rare | None | - | engine-id
INV desperation_surge | Desperation Surge | None | Epic | HPBelowThreshold | - | GainAP:1:100%:Self:desperation_surge
INV fee_collector | Fee Collector | Gas | Rare | None | - | engine-id
INV immutable_ledger | Immutable Ledger | Block | Legendary | OnDamageTaken | blockwyrm | engine-id
INV firewall_passive | Cipher Screen | Encrypted | Rare | OnDamageTaken | - | IncomingDamageMitigation:25%:Projectile:firewall_passive
INV conductive_counter | Conductive Counter | Forked | Legendary | OnDamageTaken | - | engine-id
INV patience_passive | Patience Passive | Staked | Rare | EndOfTurn | hopoch | ChangeStage:MeleeDef:1:100%:Self:6:false:patience_def
INV stake_refund | Stake Refund | Staked | Epic | OnBuffExpired | - | GainAP:1:100%:Self:stake_refund
INV streamlined_flow | Streamlined Flow | Compressed | Legendary | OnAction | humpacked | MoveAPDiscountWhileHPAbove:1:70:streamlined_discount/ChangeStage:MeleeDef:-1:100%:Self:-6:false:streamlined_def
INV automated_pressure | Automated Pressure | Bot | Rare | OnTargeted | - | DrainAP:1:100%:SingleEnemy:automated_pressure
INV unstable_code | Unstable Code | Glitched | Rare | TurnStart | - | RandomStageChange:1:2:100%:Self:6:unstable_code
INV parallel_passive | Parallel Passive | Shard | Rare | OnAllyHit | crackett | ChangeStage:Speed:1:25%:Self:2:false:parallel_passive
INV shattered_armor | Shattered Armor | Shard | Rare | OnHit | - | engine-id
INV double_or_nothing | Double-or-Nothing | Meme | Mythic | EndOfTurn | - | engine-id
INV meme_momentum | Meme Momentum | Meme | Mythic | EndOfTurn | - | engine-id
INV gecko_guard | Gecko Guard | Frozen | Legendary | HPBelowThreshold | - | MeleeDef:2:1.0:true/Speed:1:1.0:true
INV uplink | Uplink | Node | Uncommon | OnAction | validape | engine-id
INV kindling | Kindling | Burned | Uncommon | OnHit | cinislug | engine-id
HOLD turn_start_ap_gain | None | learn=- | playable=17 | all=19
HOLD on_hit_momentum | None | learn=- | playable=17 | all=19
HOLD on_crit_bonus | None | learn=- | playable=17 | all=19
HOLD defensive_reflex | None | learn=- | playable=17 | all=19
HOLD sustain_regen | None | learn=- | playable=17 | all=19
HOLD deep_sustain | None | learn=- | playable=17 | all=19
HOLD status_resistance | None | learn=hopoch | playable=17 | all=19
HOLD emergency_recovery | None | learn=- | playable=17 | all=19
HOLD precision_focus | None | learn=- | playable=17 | all=19
HOLD reactive_ping | None | learn=- | playable=17 | all=19
HOLD low_ap_surge | None | learn=- | playable=17 | all=19
HOLD low_ap_burst | None | learn=- | playable=17 | all=19
HOLD spite_counter | None | learn=- | playable=17 | all=19
HOLD desperation_surge | None | learn=- | playable=17 | all=19
HOLD fee_collector | Gas | learn=- | playable=2 | all=3
HOLD immutable_ledger | Block | learn=blockwyrm | playable=1 | all=2
HOLD firewall_passive | Encrypted | learn=- | playable=1 | all=2
HOLD conductive_counter | Forked | learn=- | playable=1 | all=2
HOLD patience_passive | Staked | learn=hopoch | playable=2 | all=4
HOLD stake_refund | Staked | learn=- | playable=2 | all=4
HOLD streamlined_flow | Compressed | learn=humpacked | playable=1 | all=2
HOLD automated_pressure | Bot | learn=- | playable=1 | all=2
HOLD unstable_code | Glitched | learn=- | playable=1 | all=2
HOLD parallel_passive | Shard | learn=crackett | playable=2 | all=3
HOLD shattered_armor | Shard | learn=- | playable=2 | all=3
HOLD double_or_nothing | Meme | learn=- | playable=0 | all=1
HOLD meme_momentum | Meme | learn=- | playable=0 | all=1
HOLD gecko_guard | Frozen | learn=- | playable=1 | all=2
HOLD uplink | Node | learn=validape | playable=1 | all=2
HOLD kindling | Burned | learn=cinislug | playable=1 | all=2
```

The other passive-shaped systems are not rows in that list.

- **DUR MaxHP%** (`8.1-a` Spare Heart through `8.1-e` Titan Heart) is an inscription. `PassiveMaxHpUtility` sums sections whose id starts with `8.1-` into a flat MaxHP bonus off progression base HP. One Durability slot per move. It is not a Chainling passive and it does not take a passive slot. [C80]
- **Passive-scope modifiers** (swap-in, swap-out, on-escape) are inscriptions with `ModifierScope.Passive`. They are not in the thirty.
- There is no separate passive registry. The category on the move, the id branches in `CombatResolver`, and the utility executor are the implementation.

## (d) Coverage

Rarity of the thirty: Common 0, Uncommon 2 (Uplink, Kindling), Rare 18, Epic 3 (Turn Start AP Gain, Desperation Surge, Stake Refund), Legendary 5 (Defensive Reflex, Immutable Ledger, Conductive Counter, Streamlined Flow, Gecko Guard), Mythic 2 (Double-or-Nothing, Meme Momentum). [C02]

Learnable, by the pool, not by who could equip them:

| Type | Learnable passive | Candy-only identity | Playable holders of the typed row |
|---|---|---|---|
| Node | Uplink on Validape | none | 1 |
| Gas | none | Fee Collector | 2 (Balloom, Deghoul) |
| Block | Immutable Ledger on Blockwyrm, and it is the signature | none | 1 |
| Encrypted | none | Cipher Screen | 1 (Keyper) |
| Burned | Kindling on Cinislug | none | 1 |
| Frozen | none | Gecko Guard | 1 (Gilarime) |
| Forked | none | Conductive Counter | 1 (Forkrook) |
| Mined | none | none | 0 |
| Staked | Patience and Status Resistance, both on Hopoch | Stake Refund | 2 (Hopoch, Rattlestake) |
| Compressed | Streamlined Flow on Humpacked, and it is the signature | none | 1 |
| Bot | none | Automated Pressure | 1 (Kitsauto) |
| Glitched | none | Unstable Code | 1 (Kreechank) |
| Shard | Parallel Passive on Crackett | Shattered Armor | 2 (Crackett, Marrowhead) |
| Meme | none | Double-or-Nothing, Meme Momentum | 0 |

Typeless candy can sit on all 17 playable species. The eleven with an empty passive slot in the pool are Balloom, Deghoul, Forkrook, Gilarime, Keyper, Kitsauto, Kodiax, Kreechank, Marrowhead, Minefolk, and Rattlestake. [C05]

Common is empty on purpose of the current data, not because a Common passive would break a band. A Common passive could legally fill a "body tier or lower" slot. **No proposal changes a learn-pool membership**, so this round does not spend that slot. New rows are Candy.

## (e) Broken and mismatched

| Id | What is wrong | Evidence | PROPOSAL |
|---|---|---|---|
| `reactive_ping` | Card: when you dodge, deal 5% of the attacker's max HP. Engine: OnDodge runs for every miss, including an accuracy fail | C31 C32 | Call OnDodge only when `isDodge` is true. Candy |
| `deep_sustain` | Same heal, same trigger, same rarity, and the same sentence as Sustain Regen | C30 | Retune. See (i) and (k). The live pair is one effect under two names |
| `streamlined_flow` | Def −1 fires on every action above 70% HP. A 1 AP move pays that Def and keeps its cost, because a positive cost floors at 1 | C39 | Def drops only when the passive discount changed the AP paid. Delta 0 |
| `kindling` | Card says the hit applies Burn. There is no Burn status. Engine applies Kindled for 1 turn, 6% of full max HP, and only if the foe survived | C24 C35 C36 C37 | Card text only: "Passive - a damaging hit that leaves a foe alive applies Kindled for 1 turn (6% max HP at end of turn)." |
| `unstable_code` | Card says the turn start "can" raise a stat. The utility is a 100% random stage of +1 or +2 | C38 | Card text: "Passive - at turn start, raise one random stat by 1 or 2." |
| `meme_momentum` | Raises and drops skip Cipher Lock. The miss drain is already on the card | C33 C34 C70 | Route the positive stages through the same gate the other passive stages use |
| `emergency_recovery` | Below 25% HP, heal 15% of Core once. If the hit that crosses the line also sets HP to 0, the heal cannot land and the once flag is still spent | C77 | Spend the once flag only when the heal lands |
| `spite_counter` | Mirrors a move-applied debuff at 33%. Chemistry statuses do not call it. Trigger column is None | C45 | Leave the mirror on move debuffs |
| Hopoch, Blockwyrm, Marrowhead, Balloom notes | The species notes still describe older signatures and pools | C64 C81 C82 C83 | Rewrite the notes. The pool rows are already the legal ones |

What earlier rounds asked for, and this tree already did: Surge gates at 2 AP after regen, and Burst now gates at 1 (C40 C76). Automated Pressure drains 1 AP from the first foe to target the holder and is not in Kitsauto's pool (C41 C65). Fee Collector drains the highest-AP foe at turn start, after regen and turn-start passives, only if that foe has more AP, with Speed breaking ties (C22 C42). Passive stage changes from the CSV column go through Cipher Lock (C34). Precision Focus refunds the attacker who missed (C48). End-step order and bench recharge are already right (C20 C21).

Patience's Def cap of 6 is still the authored cap (C44). The ramp fires (62 raises) and stripping it changes no by-turn-2 count. **PROPOSAL:** leave the cap.

## (f) Dominant and dead

The N clock is expected damage at roll 0.925, package-N HP, one action per active, signature chemistry, speed then team then slot. It models Kindling, Streamlined Flow's discount and Def drop, Ledger's +1 AP, Patience's Def and idle heal, and Parallel Passive's speed. It does not cast the ally buff Uplink pays for, and it does not cleanse, so Uplink and Status Resistance read as zero here. Parallel's speed also moves no KO. That zero is "the damage clock cannot see it," not "the effect is unimplemented."

Stripping a pooled passive, 1v1 mid holder win rate as team 0 (16 foes), and the by-turn-2 delta versus the 90/232 baseline:

| Passive | 1v1 mid by2 delta | Holder wins, with then without | Reading |
|---|---|---|---|
| Kindling | −2 (88), 2v2 mid −2 | Cinislug 9/16 then 5/16 | The live damage passive. Dominant for its holder, and it shortens the field a little |
| Streamlined Flow | −2 mid and −2 late in 1v1 | Humpacked 2/16 then 4/16 | The discount shortens fights. The holder wins more without the passive, because the Def drop is real and the discount is spent getting KO'd |
| Immutable Ledger | −2 in 1v1 mid, −6 in 2v2 mid | Blockwyrm 13/16 then 10/16 | The AP the clock models is worth wins. Adding the live 20% first-hit cut on top (`ledger_full`) leaves 1v1 mid at 90 and moves 2v2 mid from 232 to 230 |
| Patience | 0 | Hopoch 12/16 then 12/16 | Fires 62 times and does not move a KO. Keep it. It is the Staked line and the card matches the code |
| Uplink | 0 | Validape 10/16 then 10/16 | Clock-blind. The engine path is real (C60) |
| Status Resistance | 0 | Hopoch 12/16 then 12/16 | Clock-blind. The cleanse is real (C51) |
| Parallel Passive | 0, including 2v2 | Crackett 12/16 then 12/16 | The speed bump does not flip a KO on this clock |

Candy put on every legal body, as a sensitivity rather than a pool change:

| Arm | 1v1 mid | D-02 |
|---|---|---|
| Turn Start AP Gain on every body | 132 (d +42) | Fail. Do not hand this out. Leave it Candy and unpooled |
| Defensive Reflex, 20% on every hit, every body | 48 (d −42) | Pass, and it is the dominant defensive candy. Leave it Candy. Do not pool a Legendary mitigation |
| Gecko Guard on Gilarime only | 90, 2v2 mid 230 (d −2) | Pass. It lengthens slightly in 2v2. Do not pool it beside Cryo Ray |
| Bedrock, 10% on every hit, Kodiax and Minefolk | 88 (d −2), late stays 52 | Unjittered pass. Three late seeds go +2 against that seed's own baseline, because the two strikers live long enough to take the KO. **Do not ship** |

## (g) Interactions

**AP.** Regen is applied in the start-of-turn status pass, and the code comment says turn-start passives run after it so Low AP Surge sees the granted AP. [C22] Surge then opens at 2 or less. Burst opens at 1 or less, which a full +2 regen from 0 does not reach and a Drained regen does. [C40] Fee Collector runs after those passives, so a turn-start AP gift is already in the bank when the richest-foe test happens. [C22] D-05, D-07, D-08, and D-10 are unchanged by this tree: there is still no global drain cap, drains can still reach 0, and the guard that was supposed to replace the cap is still absent. [C13] Zero Balance is the 0 AP payoff that does not grant AP. Low AP Burst is already the cut-regen payoff, and it stays unpooled.

**Walls, barriers, Armor.** `AddBlock` refuses a second intact block unless the caller passes override. [C78] The authored wall-hit drains in Moves.csv are all 1 AP. [C79] Armor is ordinary mitigation. A new block does not clear it. Passive mitigation (Defensive Reflex, Cipher Screen, Ledger, Shattered Armor) is applied as `additionalMitigation` and multiplies with the wall and Armor total. [C78] One block, 1 AP on the blocked hit, Armor stacking beside it: that part of the settled rules is in the code. None of the thirty passives place a block.

**Statuses.** Kindling is a producer of Kindled, not of a status named Burn, and only on a hit that leaves the foe alive. [C24 C37] Status Resistance is a consumer: 50% at end of turn to cleanse the longest debuff. [C51] Spite Counter mirrors a move debuff at 33% and does not see chemistry. [C45] Uplink pays 1 AP when the holder's action puts a buff status or a positive stage on an ally, once per ally per turn. [C60] End-of-turn order is passive triggers, then status ticks, so a Kindled applied on the hit waits for the status tick that follows the passive tick. [C20]

**Chemistry.** The hit resolves chemistry before passive mitigation and before Kindling. [C23] Meme has no chemistry cells. [C49] No proposal adds a Meme body or a second type. Dual-type removal stays deferred, and every secondary type is already 0. [C06]

**Turn order and riders.** The N clock orders by speed, then team, then slot. Team 0 wins a speed tie, which is why team 0 acts first in 822 of 1632 fights. Rider casts, a move that carries a stage or a status, are 3320. Priority-tagged casts are 50. The N clock does not give those 50 a separate block. The drain clock does: it sorts a priority block ahead of speed, then applies pool drains (Memory Leak, Transaction Tax, Ember Wall when the picker takes them). Dry Fire, which would put a 0 AP turn into that priority block, changes no KO on that clock (`dry_fire` delta 0 versus the drain control).

**Bench.** Recharge ticks on benched Chainlings after the end step. [C21] Passives do not tick on the bench. Turn-start and end-of-turn passives run on the active slots only.

## (h) Diff vs V5

V5's inventory and this inventory are the same thirty ids. [C01] No passive was added or removed. The learn-pool membership of the seven is unchanged. [C04]

| V5 recommendation | State now |
|---|---|
| Ship Double-Spend Guard. Leave Script Cap unbuilt | Not built. Script Cap still absent. [C13 C14] |
| OnDodge only when the miss is a dodge | Not done. [C31] |
| Deep Sustain heals 5% Core under 50% HP | Not done. It still copies the 3% line. [C30] |
| Def −1 only when the discount reduced the AP paid | Not done. [C39] |
| No new Mined passive. Leave Patience's cap at 6 | Still true. [C09 C44] |
| Kindling card says Kindled, not Burn | Not done. [C35] |
| Unstable Code card drops "can" | Not done. [C38] |
| Cipher Lock on Meme Momentum's raises | Not done. [C33] |
| Rewrite Hopoch's signature note | Not done. Blockwyrm, Marrowhead, and Balloom notes are stale in the same way. [C64 C81 C82 C83] |
| Both low-AP gates at 2, and both stay unpooled | **Changed.** Surge is still 2. Burst is `APAtMost:1`, requested 2026-11-04, so only a cut regen opens it. Both stay unpooled. [C40 C75 C76] |
| Do not pool Turn Start AP Gain, Fee Collector, Automated Pressure, or Gecko Guard | Still unpooled. [C42 C43 C57 C65] |

## (i) New passive concepts

All of these are Candy. **No proposal changes a learn-pool membership.** A typed passive equips on its primary type or on Meme. Typeless equips on anyone. Two slots. One-off effects are written in the passive's own sentence. No new named status.

| Id | Type, rarity | Effect | Why | Sim |
|---|---|---|---|---|
| `double_spend_guard` | None, Rare | After you lose 1 AP to hostile drains this turn, further hostile drains this turn are blocked. A 2 AP drain is cut to 1. Regen cuts and Taxed ignore it | D-07. The decided guard is still missing | Under N. Drain clock +4 mid, +6 late. Seeds under N. Ship. Do not add the regen tax |
| `zero_balance` | None, Rare | At end of turn, if you have 0 AP, heal 4% of Core HP | D-08. A 0 AP payoff that does not grant AP | N clock 1v1 mid 80. Drain clock 1v1 mid 56. Seeds pass. Ship |
| `dry_fire` | Bot, Uncommon | A turn whose bank is 0 after regen acts in the priority block. No damage and no AP | Niche tempo against a drain that actually zeros the bar | Delta 0 versus the drain control. Optional Candy. Not in Kitsauto's pool |
| `bedrock` | Mined, Rare | Hits deal 10% less damage | Would have been Mined's first passive | Unjittered 1v1 mid 88. Three late seeds are +2 against that seed's baseline. The strikers live to swing. **Do not ship** |

A 15% cut on only the first hit of the turn, on the same two bodies, changed zero fights. That version is invisible, so it is not a row either.

Script Cap stays unbuilt. It is the same allowance of 1 on a Bot body. Bot's typed denial remains Automated Pressure, plus Dry Fire if the optional row is taken.

Common stays empty. A Common passive could fit a wild band's low slots, and filling one would mean editing a pool. That edit is not in this round.

## (j) Sim results and D-02

The package-N clock is `m.fight` on this snapshot's HP body: half taper, 3% HP picks, Core HP for the Patience heal, expected damage at roll 0.925, signature chemistry, one action per active, speed order. It reproduces the published by-turn-2 counts exactly.

```
BASE match=true published=104/90/52 240/232/202 first_team0=822/1632 riders=3320 priority_casts=50
```

The ceiling used below is that reproduced count: 1v1 early/mid/late 104/90/52, 2v2 240/232/202, each out of 272. Early is reported and is not gated. A gated cell fails when its by-turn-2 count is higher than the baseline, or its mean is more than 0.02 turns shorter. Jitter is ±3% on each hit, seeds 20261127 through 20261130. A seed fails when that seed's by-turn-2 count is higher than the same seed's baseline. The baseline's own late ceiling under jitter is 52, and its 2v2 late ceiling is 204.

The drain clock is the speed-and-priority fight with pool drains. Its control is already longer than N (1v1 mid 62 against 90). Deltas labeled `d_drain` are against that control. D-02 is still against N.

Full lines, verbatim from `passives_v6_sim.out`:

```
SIM burst_patch live gate is APAtMost 1; no arm equips low_ap_burst
SIM species 17 pairs 272 hp_lo 102 hp_hi 168 opt N
SIM baseline 1v1 early by2=104/272 share=0.3824 mean=2.9118 median=3.0 past7=0.0 published=104 d_pub=+0 d_base=+0 gate=report
SIM baseline 1v1 mid by2=90/272 share=0.3309 mean=3.1471 median=3.0 past7=0.0074 published=90 d_pub=+0 d_base=+0 gate=pass
SIM baseline 1v1 late by2=52/272 share=0.1912 mean=3.6471 median=3.0 past7=0.0147 published=52 d_pub=+0 d_base=+0 gate=pass
SIM baseline 2v2 early by2=240/272 share=0.8824 mean=1.7941 median=2.0 past7=0.0 published=240 d_pub=+0 d_base=+0 gate=report
SIM baseline 2v2 mid by2=232/272 share=0.8529 mean=1.8603 median=2.0 past7=0.0 published=232 d_pub=+0 d_base=+0 gate=pass
SIM baseline 2v2 late by2=202/272 share=0.7426 mean=2.1176 median=2.0 past7=0.0 published=202 d_pub=+0 d_base=+0 gate=pass
BASE match=true published=104/90/52 240/232/202 first_team0=822/1632 riders=3320 priority_casts=50
TRIG mid1v1 patience_holders=70 patience_raises=62 flow_above=42 flow_drops=42 ledger_first=144
SIM jitter baseline envelope
JITTER baseline 20261127 1v1_mid=90 1v1_late=50 2v2_mid=232 2v2_late=202
JITTER baseline 20261128 1v1_mid=93 1v1_late=50 2v2_mid=232 2v2_late=204
JITTER baseline 20261129 1v1_mid=90 1v1_late=50 2v2_mid=232 2v2_late=202
JITTER baseline 20261130 1v1_mid=93 1v1_late=52 2v2_mid=232 2v2_late=202
SIM jitter_ceiling 1v1_mid=93 1v1_late=52 2v2_mid=232 2v2_late=204
CONTRIB strip uplink 1v1 mid by2=90 d_by2=+0 d_mean=+0.0000
CONTRIB strip uplink 1v1 late by2=52 d_by2=+0 d_mean=+0.0000
CONTRIB strip uplink 2v2 mid by2=232 d_by2=+0 d_mean=+0.0000
CONTRIB strip uplink 2v2 late by2=202 d_by2=+0 d_mean=+0.0000
CONTRIB holder uplink validape 1v1 mid base_w=10/16 stripped_w=10/16
CONTRIB strip kindling 1v1 mid by2=88 d_by2=-2 d_mean=+0.0441
CONTRIB strip kindling 1v1 late by2=52 d_by2=+0 d_mean=+0.0735
CONTRIB strip kindling 2v2 mid by2=230 d_by2=-2 d_mean=+0.0073
CONTRIB strip kindling 2v2 late by2=202 d_by2=+0 d_mean=+0.0074
CONTRIB holder kindling cinislug 1v1 mid base_w=9/16 stripped_w=5/16
CONTRIB strip streamlined_flow 1v1 mid by2=88 d_by2=-2 d_mean=+0.0588
CONTRIB strip streamlined_flow 1v1 late by2=50 d_by2=-2 d_mean=+0.1176
CONTRIB strip streamlined_flow 2v2 mid by2=232 d_by2=+0 d_mean=+0.0073
CONTRIB strip streamlined_flow 2v2 late by2=202 d_by2=+0 d_mean=+0.0148
CONTRIB holder streamlined_flow humpacked 1v1 mid base_w=2/16 stripped_w=4/16
CONTRIB strip parallel_passive 1v1 mid by2=90 d_by2=+0 d_mean=+0.0000
CONTRIB strip parallel_passive 1v1 late by2=52 d_by2=+0 d_mean=+0.0000
CONTRIB strip parallel_passive 2v2 mid by2=232 d_by2=+0 d_mean=+0.0000
CONTRIB strip parallel_passive 2v2 late by2=202 d_by2=+0 d_mean=+0.0000
CONTRIB holder parallel_passive crackett 1v1 mid base_w=12/16 stripped_w=12/16
CONTRIB strip immutable_ledger 1v1 mid by2=88 d_by2=-2 d_mean=+0.0367
CONTRIB strip immutable_ledger 1v1 late by2=52 d_by2=+0 d_mean=+0.0955
CONTRIB strip immutable_ledger 2v2 mid by2=226 d_by2=-6 d_mean=+0.0221
CONTRIB strip immutable_ledger 2v2 late by2=202 d_by2=+0 d_mean=+0.0221
CONTRIB holder immutable_ledger blockwyrm 1v1 mid base_w=13/16 stripped_w=10/16
CONTRIB strip patience_passive 1v1 mid by2=90 d_by2=+0 d_mean=+0.0000
CONTRIB strip patience_passive 1v1 late by2=52 d_by2=+0 d_mean=-0.0074
CONTRIB strip patience_passive 2v2 mid by2=232 d_by2=+0 d_mean=+0.0000
CONTRIB strip patience_passive 2v2 late by2=202 d_by2=+0 d_mean=+0.0000
CONTRIB holder patience_passive hopoch 1v1 mid base_w=12/16 stripped_w=12/16
CONTRIB strip status_resistance 1v1 mid by2=90 d_by2=+0 d_mean=+0.0000
CONTRIB strip status_resistance 1v1 late by2=52 d_by2=+0 d_mean=+0.0000
CONTRIB strip status_resistance 2v2 mid by2=232 d_by2=+0 d_mean=+0.0000
CONTRIB strip status_resistance 2v2 late by2=202 d_by2=+0 d_mean=+0.0000
CONTRIB holder status_resistance hopoch 1v1 mid base_w=12/16 stripped_w=12/16
SIM honest_flow 1v1 early by2=104/272 share=0.3824 mean=2.9118 median=3.0 past7=0.0 published=104 d_pub=+0 d_base=+0 gate=report
SIM honest_flow 1v1 mid by2=90/272 share=0.3309 mean=3.1471 median=3.0 past7=0.0074 published=90 d_pub=+0 d_base=+0 gate=pass
SIM honest_flow 1v1 late by2=52/272 share=0.1912 mean=3.6471 median=3.0 past7=0.0147 published=52 d_pub=+0 d_base=+0 gate=pass
SIM honest_flow 2v2 early by2=240/272 share=0.8824 mean=1.7941 median=2.0 past7=0.0 published=240 d_pub=+0 d_base=+0 gate=report
SIM honest_flow 2v2 mid by2=232/272 share=0.8529 mean=1.8603 median=2.0 past7=0.0 published=232 d_pub=+0 d_base=+0 gate=pass
SIM honest_flow 2v2 late by2=202/272 share=0.7426 mean=2.1176 median=2.0 past7=0.0 published=202 d_pub=+0 d_base=+0 gate=pass
GATE honest_flow D02 PASS
SIM elapsed honest_flow 0.2s
JITTER honest_flow 20261127 1v1_mid=90(+0) 1v1_late=50(+0) 2v2_mid=232(+0) 2v2_late=202(+0)
JITTER honest_flow 20261128 1v1_mid=93(+0) 1v1_late=50(+0) 2v2_mid=232(+0) 2v2_late=204(+0)
JITTER honest_flow 20261129 1v1_mid=90(+0) 1v1_late=50(+0) 2v2_mid=232(+0) 2v2_late=202(+0)
JITTER honest_flow 20261130 1v1_mid=93(+0) 1v1_late=52(+0) 2v2_mid=232(+0) 2v2_late=202(+0)
GATE honest_flow SEEDS PASS
SIM deep_live 1v1 early by2=100/272 share=0.3676 mean=3.0662 median=3.0 past7=0.0074 published=104 d_pub=-4 d_base=-4 gate=report
SIM deep_live 1v1 mid by2=84/272 share=0.3088 mean=3.2794 median=3.0 past7=0.0147 published=90 d_pub=-6 d_base=-6 gate=pass
SIM deep_live 1v1 late by2=46/272 share=0.1691 mean=3.875 median=4.0 past7=0.0294 published=52 d_pub=-6 d_base=-6 gate=pass
SIM deep_live 2v2 early by2=236/272 share=0.8676 mean=1.8235 median=2.0 past7=0.0 published=240 d_pub=-4 d_base=-4 gate=report
SIM deep_live 2v2 mid by2=232/272 share=0.8529 mean=1.8603 median=2.0 past7=0.0 published=232 d_pub=+0 d_base=+0 gate=pass
SIM deep_live 2v2 late by2=200/272 share=0.7353 mean=2.1471 median=2.0 past7=0.0 published=202 d_pub=-2 d_base=-2 gate=pass
GATE deep_live D02 PASS
SIM elapsed deep_live 0.2s
SIM deep_low 1v1 early by2=100/272 share=0.3676 mean=3.0809 median=3.0 past7=0.0074 published=104 d_pub=-4 d_base=-4 gate=report
SIM deep_low 1v1 mid by2=78/272 share=0.2868 mean=3.3162 median=3.0 past7=0.0221 published=90 d_pub=-12 d_base=-12 gate=pass
SIM deep_low 1v1 late by2=40/272 share=0.1471 mean=3.9044 median=4.0 past7=0.0221 published=52 d_pub=-12 d_base=-12 gate=pass
SIM deep_low 2v2 early by2=234/272 share=0.8603 mean=1.8309 median=2.0 past7=0.0 published=240 d_pub=-6 d_base=-6 gate=report
SIM deep_low 2v2 mid by2=224/272 share=0.8235 mean=1.8897 median=2.0 past7=0.0 published=232 d_pub=-8 d_base=-8 gate=pass
SIM deep_low 2v2 late by2=198/272 share=0.7279 mean=2.1544 median=2.0 past7=0.0 published=202 d_pub=-4 d_base=-4 gate=pass
GATE deep_low D02 PASS
SIM elapsed deep_low 0.2s
JITTER deep_low 20261127 1v1_mid=79(-11) 1v1_late=40(-10) 2v2_mid=224(-8) 2v2_late=200(-2)
JITTER deep_low 20261128 1v1_mid=84(-9) 1v1_late=44(-6) 2v2_mid=222(-10) 2v2_late=202(-2)
JITTER deep_low 20261129 1v1_mid=79(-11) 1v1_late=40(-10) 2v2_mid=218(-14) 2v2_late=198(-4)
JITTER deep_low 20261130 1v1_mid=84(-9) 1v1_late=42(-10) 2v2_mid=220(-12) 2v2_late=198(-4)
GATE deep_low SEEDS PASS
SIM bedrock 1v1 early by2=98/272 share=0.3603 mean=2.9338 median=3.0 past7=0.0 published=104 d_pub=-6 d_base=-6 gate=report
SIM bedrock 1v1 mid by2=88/272 share=0.3235 mean=3.1618 median=3.0 past7=0.0074 published=90 d_pub=-2 d_base=-2 gate=pass
SIM bedrock 1v1 late by2=52/272 share=0.1912 mean=3.6691 median=3.5 past7=0.0147 published=52 d_pub=+0 d_base=+0 gate=pass
SIM bedrock 2v2 early by2=240/272 share=0.8824 mean=1.8015 median=2.0 past7=0.0 published=240 d_pub=+0 d_base=+0 gate=report
SIM bedrock 2v2 mid by2=232/272 share=0.8529 mean=1.8676 median=2.0 past7=0.0 published=232 d_pub=+0 d_base=+0 gate=pass
SIM bedrock 2v2 late by2=202/272 share=0.7426 mean=2.1176 median=2.0 past7=0.0 published=202 d_pub=+0 d_base=+0 gate=pass
GATE bedrock D02 PASS
SIM elapsed bedrock 0.2s
JITTER bedrock 20261127 1v1_mid=90(+0) 1v1_late=52(+2) 2v2_mid=232(+0) 2v2_late=202(+0)
JITTER bedrock 20261128 1v1_mid=89(-4) 1v1_late=52(+2) 2v2_mid=232(+0) 2v2_late=204(+0)
JITTER bedrock 20261129 1v1_mid=86(-4) 1v1_late=52(+2) 2v2_mid=230(-2) 2v2_late=202(+0)
JITTER bedrock 20261130 1v1_mid=89(-4) 1v1_late=50(-2) 2v2_mid=230(-2) 2v2_late=202(+0)
GATE bedrock SEEDS FAIL 20261127 1v1 late +2, 20261128 1v1 late +2, 20261129 1v1 late +2
SIM zero_balance 1v1 early by2=100/272 share=0.3676 mean=3.1029 median=3.0 past7=0.0147 published=104 d_pub=-4 d_base=-4 gate=report
SIM zero_balance 1v1 mid by2=80/272 share=0.2941 mean=3.3162 median=3.0 past7=0.0221 published=90 d_pub=-10 d_base=-10 gate=pass
SIM zero_balance 1v1 late by2=46/272 share=0.1691 mean=3.9338 median=4.0 past7=0.0368 published=52 d_pub=-6 d_base=-6 gate=pass
SIM zero_balance 2v2 early by2=234/272 share=0.8603 mean=1.8309 median=2.0 past7=0.0 published=240 d_pub=-6 d_base=-6 gate=report
SIM zero_balance 2v2 mid by2=226/272 share=0.8309 mean=1.8897 median=2.0 past7=0.0 published=232 d_pub=-6 d_base=-6 gate=pass
SIM zero_balance 2v2 late by2=200/272 share=0.7353 mean=2.1544 median=2.0 past7=0.0 published=202 d_pub=-2 d_base=-2 gate=pass
GATE zero_balance D02 PASS
SIM elapsed zero_balance 0.2s
JITTER zero_balance 20261127 1v1_mid=82(-8) 1v1_late=42(-8) 2v2_mid=228(-4) 2v2_late=200(-2)
JITTER zero_balance 20261128 1v1_mid=82(-11) 1v1_late=48(-2) 2v2_mid=226(-6) 2v2_late=200(-4)
JITTER zero_balance 20261129 1v1_mid=82(-8) 1v1_late=46(-4) 2v2_mid=224(-8) 2v2_late=198(-4)
JITTER zero_balance 20261130 1v1_mid=82(-11) 1v1_late=46(-6) 2v2_mid=226(-6) 2v2_late=200(-2)
GATE zero_balance SEEDS PASS
SIM ap_gift 1v1 early by2=154/272 share=0.5662 mean=2.5809 median=2.0 past7=0.0 published=104 d_pub=+50 d_base=+50 gate=report
SIM ap_gift 1v1 mid by2=132/272 share=0.4853 mean=2.7721 median=3.0 past7=0.0 published=90 d_pub=+42 d_base=+42 gate=FAIL
SIM ap_gift 1v1 late by2=90/272 share=0.3309 mean=3.2279 median=3.0 past7=0.0074 published=52 d_pub=+38 d_base=+38 gate=FAIL
SIM ap_gift 2v2 early by2=254/272 share=0.9338 mean=1.5074 median=1.0 past7=0.0 published=240 d_pub=+14 d_base=+14 gate=report
SIM ap_gift 2v2 mid by2=248/272 share=0.9118 mean=1.625 median=2.0 past7=0.0 published=232 d_pub=+16 d_base=+16 gate=FAIL
SIM ap_gift 2v2 late by2=238/272 share=0.875 mean=1.8235 median=2.0 past7=0.0 published=202 d_pub=+36 d_base=+36 gate=FAIL
GATE ap_gift D02 FAIL 1v1 mid: by2 132>90; mean 2.7721<3.1271; by2 132>jitter_ceiling 93 | 1v1 late: by2 90>52; mean 3.2279<3.6271; by2 90>jitter_ceiling 52 | 2v2 mid: by2 248>232; mean 1.6250<1.8403; by2 248>jitter_ceiling 232 | 2v2 late: by2 238>202; mean 1.8235<2.0976; by2 238>jitter_ceiling 204
SIM elapsed ap_gift 0.2s
SIM reflex 1v1 early by2=70/272 share=0.2574 mean=3.4412 median=3.0 past7=0.0147 published=104 d_pub=-34 d_base=-34 gate=report
SIM reflex 1v1 mid by2=48/272 share=0.1765 mean=3.75 median=3.5 past7=0.0221 published=90 d_pub=-42 d_base=-42 gate=pass
SIM reflex 1v1 late by2=16/272 share=0.0588 mean=4.4118 median=4.0 past7=0.0515 published=52 d_pub=-36 d_base=-36 gate=pass
SIM reflex 2v2 early by2=208/272 share=0.7647 mean=2.0368 median=2.0 past7=0.0 published=240 d_pub=-32 d_base=-32 gate=report
SIM reflex 2v2 mid by2=200/272 share=0.7353 mean=2.1691 median=2.0 past7=0.0 published=232 d_pub=-32 d_base=-32 gate=pass
SIM reflex 2v2 late by2=150/272 share=0.5515 mean=2.5441 median=2.0 past7=0.0 published=202 d_pub=-52 d_base=-52 gate=pass
GATE reflex D02 PASS
SIM elapsed reflex 0.2s
SIM ledger_full 1v1 early by2=104/272 share=0.3824 mean=2.9338 median=3.0 past7=0.0074 published=104 d_pub=+0 d_base=+0 gate=report
SIM ledger_full 1v1 mid by2=90/272 share=0.3309 mean=3.1544 median=3.0 past7=0.0147 published=90 d_pub=+0 d_base=+0 gate=pass
SIM ledger_full 1v1 late by2=52/272 share=0.1912 mean=3.6691 median=3.0 past7=0.0221 published=52 d_pub=+0 d_base=+0 gate=pass
SIM ledger_full 2v2 early by2=240/272 share=0.8824 mean=1.8015 median=2.0 past7=0.0 published=240 d_pub=+0 d_base=+0 gate=report
SIM ledger_full 2v2 mid by2=230/272 share=0.8456 mean=1.875 median=2.0 past7=0.0 published=232 d_pub=-2 d_base=-2 gate=pass
SIM ledger_full 2v2 late by2=202/272 share=0.7426 mean=2.1176 median=2.0 past7=0.0 published=202 d_pub=+0 d_base=+0 gate=pass
GATE ledger_full D02 PASS
SIM elapsed ledger_full 0.2s
SIM gecko_live 1v1 early by2=104/272 share=0.3824 mean=2.9265 median=3.0 past7=0.0 published=104 d_pub=+0 d_base=+0 gate=report
SIM gecko_live 1v1 mid by2=90/272 share=0.3309 mean=3.1691 median=3.0 past7=0.0147 published=90 d_pub=+0 d_base=+0 gate=pass
SIM gecko_live 1v1 late by2=52/272 share=0.1912 mean=3.6618 median=3.0 past7=0.0221 published=52 d_pub=+0 d_base=+0 gate=pass
SIM gecko_live 2v2 early by2=240/272 share=0.8824 mean=1.7941 median=2.0 past7=0.0 published=240 d_pub=+0 d_base=+0 gate=report
SIM gecko_live 2v2 mid by2=230/272 share=0.8456 mean=1.8676 median=2.0 past7=0.0 published=232 d_pub=-2 d_base=-2 gate=pass
SIM gecko_live 2v2 late by2=202/272 share=0.7426 mean=2.1176 median=2.0 past7=0.0 published=202 d_pub=+0 d_base=+0 gate=pass
GATE gecko_live D02 PASS
SIM elapsed gecko_live 0.2s
SIM drain_clock control is speed plus priority plus pool drains, not the N ceiling
SIM drain_control 1v1 early by2=72/272 share=0.2647 mean=3.3897 median=3.0 past7=0.0147 published=104 d_pub=-32 d_base=-32 gate=report
SIM drain_control 1v1 mid by2=62/272 share=0.2279 mean=3.5956 median=3.0 past7=0.0147 published=90 d_pub=-28 d_base=-28 gate=pass
SIM drain_control 1v1 late by2=32/272 share=0.1176 mean=4.1691 median=4.0 past7=0.0368 published=52 d_pub=-20 d_base=-20 gate=pass
SIM drain_control 2v2 early by2=206/272 share=0.7574 mean=2.0368 median=2.0 past7=0.0 published=240 d_pub=-34 d_base=-34 gate=report
SIM drain_control 2v2 mid by2=196/272 share=0.7206 mean=2.1176 median=2.0 past7=0.0 published=232 d_pub=-36 d_base=-36 gate=pass
SIM drain_control 2v2 late by2=162/272 share=0.5956 mean=2.4338 median=2.0 past7=0.0 published=202 d_pub=-40 d_base=-40 gate=pass
SIM elapsed drain_control 0.4s
SIM dsg 1v1 early by2=76/272 share=0.2794 mean=3.3824 median=3.0 past7=0.0147 published=104 d_pub=-28 d_base=-28 gate=report
SIM dsg 1v1 mid by2=66/272 share=0.2426 mean=3.5882 median=3.0 past7=0.0147 published=90 d_pub=-24 d_base=-24 gate=pass
SIM dsg 1v1 late by2=38/272 share=0.1397 mean=4.1765 median=4.0 past7=0.0368 published=52 d_pub=-14 d_base=-14 gate=pass
SIM dsg 2v2 early by2=206/272 share=0.7574 mean=2.0368 median=2.0 past7=0.0 published=240 d_pub=-34 d_base=-34 gate=report
SIM dsg 2v2 mid by2=196/272 share=0.7206 mean=2.1176 median=2.0 past7=0.0 published=232 d_pub=-36 d_base=-36 gate=pass
SIM dsg 2v2 late by2=162/272 share=0.5956 mean=2.4338 median=2.0 past7=0.0 published=202 d_pub=-40 d_base=-40 gate=pass
GATE dsg D02 PASS
CONTRIB dsg_vs_drain 1v1 mid by2=66 d_drain=+4 d_mean=-0.0074
CONTRIB dsg_vs_drain 1v1 late by2=38 d_drain=+6 d_mean=+0.0074
CONTRIB dsg_vs_drain 2v2 mid by2=196 d_drain=+0 d_mean=+0.0000
CONTRIB dsg_vs_drain 2v2 late by2=162 d_drain=+0 d_mean=+0.0000
SIM dsg_cost 1v1 early by2=76/272 share=0.2794 mean=3.375 median=3.0 past7=0.0147 published=104 d_pub=-28 d_base=-28 gate=report
SIM dsg_cost 1v1 mid by2=66/272 share=0.2426 mean=3.5809 median=3.0 past7=0.0147 published=90 d_pub=-24 d_base=-24 gate=pass
SIM dsg_cost 1v1 late by2=38/272 share=0.1397 mean=4.1471 median=4.0 past7=0.0368 published=52 d_pub=-14 d_base=-14 gate=pass
SIM dsg_cost 2v2 early by2=206/272 share=0.7574 mean=2.0368 median=2.0 past7=0.0 published=240 d_pub=-34 d_base=-34 gate=report
SIM dsg_cost 2v2 mid by2=196/272 share=0.7206 mean=2.1176 median=2.0 past7=0.0 published=232 d_pub=-36 d_base=-36 gate=pass
SIM dsg_cost 2v2 late by2=162/272 share=0.5956 mean=2.4265 median=2.0 past7=0.0 published=202 d_pub=-40 d_base=-40 gate=pass
GATE dsg_cost D02 PASS
CONTRIB dsg_cost_vs_drain 1v1 mid by2=66 d_drain=+4
CONTRIB dsg_cost_vs_drain 1v1 late by2=38 d_drain=+6
CONTRIB dsg_cost_vs_drain 2v2 mid by2=196 d_drain=+0
CONTRIB dsg_cost_vs_drain 2v2 late by2=162 d_drain=+0
SIM dry_fire 1v1 early by2=72/272 share=0.2647 mean=3.3897 median=3.0 past7=0.0147 published=104 d_pub=-32 d_base=-32 gate=report
SIM dry_fire 1v1 mid by2=62/272 share=0.2279 mean=3.5956 median=3.0 past7=0.0147 published=90 d_pub=-28 d_base=-28 gate=pass
SIM dry_fire 1v1 late by2=32/272 share=0.1176 mean=4.1691 median=4.0 past7=0.0368 published=52 d_pub=-20 d_base=-20 gate=pass
SIM dry_fire 2v2 early by2=206/272 share=0.7574 mean=2.0368 median=2.0 past7=0.0 published=240 d_pub=-34 d_base=-34 gate=report
SIM dry_fire 2v2 mid by2=196/272 share=0.7206 mean=2.1176 median=2.0 past7=0.0 published=232 d_pub=-36 d_base=-36 gate=pass
SIM dry_fire 2v2 late by2=162/272 share=0.5956 mean=2.4338 median=2.0 past7=0.0 published=202 d_pub=-40 d_base=-40 gate=pass
GATE dry_fire D02 PASS
CONTRIB dry_fire_vs_drain 1v1 mid d_drain=+0
CONTRIB dry_fire_vs_drain 1v1 late d_drain=+0
CONTRIB dry_fire_vs_drain 2v2 mid d_drain=+0
CONTRIB dry_fire_vs_drain 2v2 late d_drain=+0
SIM zero_balance_drain 1v1 early by2=72/272 share=0.2647 mean=3.5074 median=3.0 past7=0.0147 published=104 d_pub=-32 d_base=-32 gate=report
SIM zero_balance_drain 1v1 mid by2=56/272 share=0.2059 mean=3.7206 median=3.0 past7=0.0294 published=90 d_pub=-34 d_base=-34 gate=pass
SIM zero_balance_drain 1v1 late by2=26/272 share=0.0956 mean=4.4191 median=4.0 past7=0.0588 published=52 d_pub=-26 d_base=-26 gate=pass
SIM zero_balance_drain 2v2 early by2=204/272 share=0.75 mean=2.0441 median=2.0 past7=0.0 published=240 d_pub=-36 d_base=-36 gate=report
SIM zero_balance_drain 2v2 mid by2=188/272 share=0.6912 mean=2.1544 median=2.0 past7=0.0 published=232 d_pub=-44 d_base=-44 gate=pass
SIM zero_balance_drain 2v2 late by2=160/272 share=0.5882 mean=2.4485 median=2.0 past7=0.0 published=202 d_pub=-42 d_base=-42 gate=pass
GATE zero_balance_drain D02 PASS
JITTER dsg 20261127 1v1_mid=66(-24) 1v1_late=36(-16) 2v2_mid=198(-34) 2v2_late=162(-40)
JITTER dsg 20261128 1v1_mid=69(-21) 1v1_late=36(-16) 2v2_mid=196(-36) 2v2_late=164(-38)
JITTER dsg 20261129 1v1_mid=66(-24) 1v1_late=36(-16) 2v2_mid=196(-36) 2v2_late=162(-40)
JITTER dsg 20261130 1v1_mid=67(-23) 1v1_late=38(-14) 2v2_mid=196(-36) 2v2_late=162(-40)
GATE dsg SEEDS PASS
JITTER dsg_cost 20261127 1v1_mid=66(-24) 1v1_late=36(-16) 2v2_mid=198(-34) 2v2_late=162(-40)
JITTER dsg_cost 20261128 1v1_mid=69(-21) 1v1_late=36(-16) 2v2_mid=196(-36) 2v2_late=164(-38)
JITTER dsg_cost 20261129 1v1_mid=66(-24) 1v1_late=36(-16) 2v2_mid=196(-36) 2v2_late=162(-40)
JITTER dsg_cost 20261130 1v1_mid=67(-23) 1v1_late=38(-14) 2v2_mid=196(-36) 2v2_late=162(-40)
GATE dsg_cost SEEDS PASS
SIM total_s 10.8
```

Reading the gates. Honest Flow is delta 0 and its seeds match the baseline seed for seed. Deep Sustain at 5% under 50% lengthens every gated cell, and the live 3% clone would too, which is why the retune is a differentiation and not a power-up the clock needs in order to be safe. Zero Balance lengthens on both clocks. Double-Spend Guard stays under N on every seed. The regen tax does not reduce the drain-clock rise, so the tax is not the cost that pays it back. The rise is the AP the guard keeps in the bank, and it is the same rise V5 measured. Bedrock's unjittered grid passes and its late seeds do not. Turn Start AP Gain fails by dozens of KOs. Defensive Reflex lengthens by a large margin and stays Candy. Dry Fire does nothing the clock can see. Reactive Ping, the Kindling sentence, the Unstable Code sentence, the Meme Momentum gate, and the Emergency Recovery flag have no fight line. The first removes damage. The next two change no payload. The gate blocks a raise on a type with no playable body. The flag fix gives a heal only to a body that is already at 0 HP and about to be marked KO, unless a revive brings it back.

## (k) Handoff

**PROPOSAL** rows. Do not import these until Cronus accepts them. No species pool line changes.

`deep_sustain` edit the existing row. HealPercentMaxHP `5`. ResolveConditions `Self:HPBelowPercent:50`. Description `Passive - while you are under 50% HP, heal 5% of Core HP at end of turn.` Trigger stays EndOfTurn. Rarity Rare. Type None. AP 0. Not added to a pool.

`streamlined_flow` keep the CSV. Engine: when the action resolves, apply the Melee Def −1 only if the passive discount changed the AP actually paid. A move whose positive cost is already 1, or whose cost is 0, keeps its Def. The discount and the 1 AP floor stay.

`reactive_ping` keep the CSV. Engine: the OnDodge trigger runs only when `isDodge` is true (`armedDodge` or evasion beating accuracy). An accuracy miss does not ping.

`kindling` description only: `Passive - a damaging hit that leaves a foe alive applies Kindled for 1 turn (6% max HP at end of turn).`

`unstable_code` description only: `Passive - at turn start, raise one random stat by 1 or 2.`

`meme_momentum` keep the numbers. Engine: positive stages in `ApplyMemeStage` go through `BuffGate.FilterPositiveStage`, the same gate the CSV stage column uses. The miss drop and the AP lines stay.

`emergency_recovery` keep the numbers. Engine: add the instance id to `triggeredPassiveIds` only when the heal's actual HP gained is above 0.

New row, Candy, not in any pool:

```
zero_balance,Zero Balance,Passive,None,Rare,Self,None,0,0,0,1,1,0,,,PAS,EndOfTurn,0,false,4,Passive - at end of turn, if you have 0 AP, heal 4% of Core HP.,,,,Self:APAtMost:0
```

The heal percent plus `APAtMost:0` is enough. No id branch and no new status.

New row, Candy, not in any pool. This one needs the allowance the drain clock already models. Hostile drains only. Regen cuts and Taxed do not count. Two copies do not stack. A blocked drain grants nothing.

```
double_spend_guard,Double-Spend Guard,Passive,None,Rare,Self,None,0,0,0,1,1,0,,,PAS,None,0,false,,Passive - after you lose 1 AP to hostile drains this turn, further hostile drains this turn are blocked.,,,,
```

Optional Candy, not in Kitsauto's pool. Engine: if the holder's AP is 0 after regen and the turn-start drains, that turn's action sorts in the priority block. No damage bonus and no AP.

```
dry_fire,Dry Fire,Passive,Bot,Uncommon,Self,None,0,0,0,1,1,0,,,PAS,TurnStart,0,false,,Passive - a turn that starts at 0 AP after regen acts in the priority block.,,,,
```

Do not add `bedrock`. The 10% all-hit version fails the late seed gate. The 15% first-hit version moves zero fights.

Notes to rewrite, no mechanical change: Hopoch's signature is Yield Spike, and the pool is Yield Spike, Patience, Stake Strike, Status Resistance, and the typeless striker, with Deep Reap off-type. Blockwyrm's signature is Immutable Ledger. Marrowhead's pool does not contain Shattered Armor. Balloom does not learn Desperation Surge.

## (l) Key findings, recommendations, questions

**Findings**

1. The package-N ceiling still reproduces: 104/90/52 and 240/232/202. Team 0 is first in 822/1632. Riders 3320. Priority-tagged casts 50.
2. The thirty passives are unchanged as a set. The only rule that moved since V5 is Low AP Burst, from 2 AP down to 1.
3. Kindling is the pooled passive that wins games for its holder. Streamlined Flow shortens fights and its holder wins more often without it. Patience, Uplink, Status Resistance, and Parallel Passive do not move this clock.
4. Turn Start AP Gain on every body is a 42-KO jump at 1v1 mid. Defensive Reflex on every body is a 42-KO drop. Both stay Candy.
5. Double-Spend Guard is still the missing D-07 piece. It stays under N. A regen tax does not pay back the drain-clock rise.
6. Mined has no passive. A 10% always-on cut on the two Mined strikers fails the late seed gate. Common has no passive, and filling it would mean a pool edit this round does not make.
7. Four cards or triggers still disagree with the code: Reactive Ping, Deep Sustain, Streamlined Flow's Def drop, and Kindling's "Burn." Emergency Recovery can spend its once flag on a 0 HP body.

**Recommendations, in order**

1. Ship Double-Spend Guard as typeless Rare Candy. Do not ship the regen tax. Do not build Script Cap.
2. Retune Deep Sustain to 5% Core under 50% HP. Leave Sustain Regen at 3%.
3. Apply Streamlined Flow's Def drop only when the discount changed the AP paid.
4. Call OnDodge only for a real dodge. Fix the Kindling and Unstable Code sentences. Put Cipher Lock on Meme Momentum's raises. Spend Emergency Recovery only when the heal lands.
5. Add Zero Balance as the Candy 0 AP heal. Leave Turn Start AP Gain unpooled.
6. Rewrite the four stale species notes. Do not add Bedrock. Do not edit a learn pool.

**Questions only Cronus can answer**

1. [Ship Double-Spend Guard as typeless Rare Candy, with no extra regen tax] The tax did not buy the turns back, and 66 and 38 stay under 90 and 52. The other option is to keep the guard unbuilt until a cost shows up on the drain clock.
2. [Keep Low AP Burst at 1 AP after regen] That is the 2026-11-04 retune, and it is the cut-regen payoff. Moving it back to 2 would open it on a normal empty bar.
3. [Rewrite the Hopoch, Blockwyrm, Marrowhead, and Balloom notes to match the pools] The pool rows are already legal. The other option is to leave the notes until the next species pass.
4. [Leave Mined without a new passive] Bedrock at 10% fails late seeds, and a 15% first-hit cut is invisible. The other option is a Mined passive that does not help a striker land the KO, which this round did not find a number for.
5. [Leave the Common tier empty] A Common passive could fit a wild band, and this round does not edit pools. The other option is to design that Common in a pool pass, not here.
6. [Add Dry Fire as optional Bot Candy, still out of Kitsauto's pool] It is delta 0. The other option is to leave the priority idea unbuilt, since the clock never needs it.

No proposal changes a learn-pool membership.

## Check tally

`passives_v6_check.py` against this file: **TALLY pass=80 fail=0 claims=80**.
