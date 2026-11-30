# PASSIVES V5

**PROPOSAL.** Docs only. No combat file was edited. No branch, no commit, no push, no pull request. Facts are the snapshot `chainbound_combat_snapshot_slim_20261104_1022` (local tree, 2026-11-04 ~10:22). `passives_v5_check.py` re-reads that tree. `passives_v5_sim.py` wrote every fight number below.

This round starts after Passives v3, Passives and Statuses v4, and the decided master V3 package. Those notes already covered the thirty-passive inventory, the Low AP gate, Automated Pressure's on-target drain, Fee Collector's turn-start target, package N, and the unbuilt drain-guard kit. What follows is what the current engine still does, how the unbuilt passives sit on top of each other, and the per-type set that survives a fight-length gate.

## (a) Headline

Thirty passives are in the data, seven are in a learn pool, and the tick order already matches the design rule: end-step passives, then status ticks, with recharge still ticking on the bench. The holes that are still open are a dodge passive that fires on every miss, a second Sustain Regen wearing the name Deep Sustain, a Compressed discount that charges Def on a 1 AP move it cannot cheapen, and the decided drain guard, which is still not in the snapshot. A Mined attack passive shortens fights. A speed-only Gecko Guard does not show up on the clock. The guard Cronus already named stays inside the package-N by-turn-2 ceiling.

### Top 5 PROPOSALs

1. **Ship Double-Spend Guard as already decided, and leave Script Cap unbuilt.** Typeless, Rare, passive, 0 AP, Candy, any species. After the holder loses 1 AP to hostile drains in a turn, further hostile drains that turn are blocked. A 2 AP drain is cut to 1. Regen cuts and Taxed still apply. There is no global cap. Script Cap is the same allowance of 1 on a Bot body, so the two names together still block 1 AP (`ALLOW both=1`). M6 stays under the reproduced N ceiling (1v1 mid 66 of 272 against a ceiling of 90; 1v1 late 38 against 52). The same-engine by-turn-2 count does rise (62 to 66 mid, 32 to 38 late). That rise is the AP the guard hands back, and it is the delta the prior drain-guard clock already measured. Hopoch keeps Patience and drops Status Resistance if both passive slots are full.
2. **Fire Reactive Ping only on a dodge.** The card already says "when you dodge." The resolver calls the OnDodge point on every miss, dodge or accuracy fail. The fix deletes damage instances. It cannot raise the by-turn-2 share. The move stays Candy.
3. **Make Deep Sustain the low-HP heal, so it stops copying Sustain Regen.** Both cards currently heal 3% of Core HP at end of turn, both Rare, both unpooled. **PROPOSAL:** Deep Sustain heals 5% of Core HP at end of turn only while the holder is under 50% HP. Greedy equip on every body with a free slot (Hopoch drops Status Resistance) lengthens fights: 1v1 mid mean +0.147, by-turn-2 count 62 to 54, 1v1 late past-7 share 0.0515, median still 4.00. Candy only.
4. **Charge Streamlined Flow's Def drop only when the discount reduced the AP paid.** Above 70% HP the passive lowers cost by 1 and then floors a positive cost at 1, so Lean Hit stays 1 AP and still loses 1 Def. The honest rule leaves that Def in place. Every gated cell is delta 0, including the four jitter seeds. Humpacked's pool does not change.
5. **Leave Mined without a new passive, and leave Patience's Def cap at 6.** Hashrate (once a turn, a landed hit raises Melee Atk +1 up to +2 and drops Melee Def -1) shortens the turn-order clock: 1v1 mid mean −0.096 and by-turn-2 62 to 74, and the Def cost does not bring it back. Patience capped at +2 is delta 0 on every cell. The cap is not buying length, and the card's ramp stays.

## (b) Verification

`python3 passives_v5_check.py` with `CB_SNAP` pointed at the snapshot. Tally after this file is in place: **TALLY pass=64 fail=0 claims=64**.

Check ids: C01 C02 C03 C04 C05 C06 C07 C08 C09 C10 C11 C12 C13 C14 C20 C21 C22 C23 C24 C30 C31 C32 C33 C34 C35 C36 C37 C38 C39 C40 C41 C42 C43 C44 C45 C46 C47 C48 C49 C50 C51 C52 C53 C54 C55 C56 C57 C58 C59 C60 C61 C62 C63 C64 C65 C66 C67 C68 C69 C70 C71 C72 C73 C74.

| Id | What it locks |
|---|---|
| C01 C02 C03 | 30 passives, no Common, 2/18/3/5/2 by rarity, every AP cost 0 |
| C04 C53 C54 C55 C56 | Pooled set is Uplink, Kindling, Streamlined Flow, Parallel Passive, Immutable Ledger, Patience, Status Resistance |
| C05 | Eleven playable species have no pooled passive |
| C06 | Every species secondary type is 0. No proposal uses a second type |
| C07 C08 | Two passive slots. A passive cannot be selected as an action |
| C09 C10 C11 C66 C67 | Sustain anchor is Core. HP picks are 3% of the pre-taper base. Regen is +2, cap 10. Heals read Core HP |
| C12 C13 C14 C69 | Double-Spend Guard, Dry Fire, Script Cap, Escrow Seal, Cold Wallet, Pending Transaction, Spark Post, Chip Post, Ledger Floor, and Keepalive are absent. No fragile-shell species note |
| C20 C21 C22 C23 C24 | End-step passives then status. Bench recharge. Fee Collector after turn-start passives. On a hit: chemistry, then passive mitigation, then the damage number, then Kindling only if the foe lived |
| C30 C35 C36 C37 C38 | Deep Sustain copies Sustain Regen. Kindling's card says Burn and the engine applies Kindled for 1 turn at 6% of full max HP. Unstable Code always rolls |
| C31 C32 C33 C34 | Reactive Ping's OnDodge call is outside the dodge branch. Meme Momentum sets stages with no Cipher Lock gate. Desperation Surge and Gecko Guard go through that gate |
| C39 C40 C41 C42 | Streamlined Flow's floor. Low AP pair gates at 2 and stays unpooled. Automated Pressure is the on-target Bot drain and stays out of Kitsauto. Fee Collector is the special turn-start drain and stays unpooled |
| C43 C44 C45 C46 | Gecko Guard's once-per-battle Def +2 and Speed +1. Patience's Def cap is 6 and the idle heal is 5% of the sustain anchor. Spite Counter has one call site, on move-applied debuffs. Double-or-Nothing is a 60% coin |
| C47 C48 C49 C50 | Ledger's first-hit mitigation and AP. Precision Focus refunds the attacker who missed, which matches its card. Meme has zero chemistry cells. A passive with a utility payload skips the old id branch |
| C51 C52 C57 C58 C59 C60 | Status Resistance cleanses the longest debuff. Cipher Screen is the projectile cut. Turn Start AP Gain is +1 AP, Epic, unpooled. Defensive Reflex mitigates every hit and taxes the first. Conductive Counter is contact, once a turn. Uplink pays an ally for a buff status or a positive stage |
| C61 C62 C63 C64 C65 C68 C70 | Every passive has a Move asset. Wild pools pass the 3+1+signature band. Starters keep a single top rarity. Hopoch's design note still calls Patience the signature while the pool flagship is Yield Spike. Kitsauto's signature stays Fox Feint. Meme Momentum's card already states the miss drain |
| C71 C72 C73 C74 | This file contains every check id, every sim line, and every inventory line, and it is labeled PROPOSAL |

## (c) Passive inventory

Holder `-` means the id is in no species pool. `engine-id` means the CSV row has no utility or stage payload and the resolver branches on the id. Trigger rates on the turn-order clock, mid 1v1, 272 fights: Patience raised Def on 82 of 106 holder end-steps, Streamlined Flow dropped Def 60 times across 70 holder turns spent above 70% HP, and Immutable Ledger marked a first hit 136 times across 168 holder turns (`TRIG`).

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
```

Playable species with no passive in the pool (C05): Balloom, Deghoul, Forkrook, Gilarime, Keyper, Kitsauto, Kodiax, Kreechank, Marrowhead, Minefolk, Rattlestake. Ghost and Cofi Lootwak sit outside the band and are not given a new passive here.

## (d) Mismatch, dead, and broken

These are the rows where the card, the name, or the trigger does not match the code. Each one is still true in this snapshot.

| Id | What is wrong | Evidence | PROPOSAL |
|---|---|---|---|
| `reactive_ping` | Card: when you dodge, deal 5% of the attacker's max HP. Engine: OnDodge runs for every miss, including an accuracy fail | C31 C32 | Call OnDodge only when `isDodge` is true. Candy. Removes damage, so the by-turn-2 share cannot rise. The expected-damage clock does not roll misses, so this arm has no fight line |
| `deep_sustain` | Same heal, same trigger, same rarity, and the same sentence as Sustain Regen | C30 | Retune. See section (f). The live pair is dead weight under two names |
| `streamlined_flow` | Def −1 fires on every action above 70% HP. A 1 AP move pays that Def and keeps its cost, because a positive cost floors at 1 | C39 C55 | Def drops only when the passive discount changed the AP paid. Delta 0 |
| `kindling` | Card says the hit applies Burn. Engine applies Kindled for 1 turn, 6% of full max HP, and only if the foe survived the hit | C24 C35 C36 C37 C53 | Card text only: "Passive - a damaging hit that leaves a foe alive applies Kindled for 1 turn (6% max HP at end of turn)." No status merge |
| `unstable_code` | Card says the turn start "can" raise a stat. The utility is a 100% random stage of +1 or +2 | C38 | Card text: "Passive - at turn start, raise one random stat by 1 or 2." No power change |
| `meme_momentum` | Raises and drops skip Cipher Lock. The miss drain is already on the card | C33 C34 C70 | Route the positive stages through the same gate the other passive stages use. A blocked raise removes attack. No Meme species is in the 17-body clock (C49), so the arm does not move a fight |
| `spite_counter` | Mirrors a move-applied debuff at 33%. Chemistry statuses do not call it. Trigger column is None | C45 | Leave the mirror on move debuffs. A chemistry mirror would add a second reaction path and is not proposed |
| `double_or_nothing` | 60% gain 1 AP, 40% lose 1 AP. Expected value is +0.2 AP at each end step. Mythic, unpooled, Meme | C46 | Leave the coin. A larger gain is an AP gift. No Meme body to place it on |
| `turn_start_ap_gain` | +1 AP every turn start. Epic, typeless, unpooled. That is half of a turn's regen, with no condition | C57 | Leave it Candy. Do not pool it. An unconditional AP gift is in the class D-02 already treats as shortening |
| Hopoch design note | The species asset still says the signature is Patience. The pool flagship is Yield Spike | C64 | Rewrite that note. The pool row is already the legal one (C62) |

What earlier rounds asked for, and this tree already did: Low AP Surge and Low AP Burst gate at 2 AP after regen (C40). Automated Pressure drains 1 AP from the first foe to target the holder (C41) and is not in Kitsauto's pool (C65). Fee Collector drains the highest-AP foe at turn start, after regen and turn-start passives, only if that foe has more AP (C22 C42). Passive stage changes from the CSV column go through Cipher Lock (C34). Precision Focus refunds the attacker who missed, and the card says that (C48). End-step order and bench recharge are already right (C20 C21).

Patience's Def cap of 6 is still the authored cap (C44). Capping it at 2 changes no KO on this clock (`GATE patience_cap2`). The ramp still fires (82 raises). **PROPOSAL:** leave the cap.

## (e) Interaction matrix of proposed passives

Everything in this table is still unbuilt (C12 C13 C69) unless the row says the move is already live. Held items D-16, D-20, D-25, D-26, and D-32 stay sensitivity arms. Fragile Shell stays unbuilt (C14). No row needs a second type (C06).

| Proposed id | Kind | Overlaps | Stack rule | This round |
|---|---|---|---|---|
| `double_spend_guard` | Typeless Rare passive, allowance 1 | Script Cap is the same allowance. Escrow Seal, if it were pressed, sets the same allowance for a turn. Low AP Burst is a separate turn-start +1 and does not raise the allowance. Cold Wallet's allowance 0 plus a regen cut stays rejected | One counter of AP actually lost. A blocked steal grants 0. Drained and Taxed ignore it. Two copies do not add | **PROPOSAL to ship.** Candy. M6 pass. Same-engine by-turn-2 rises and stays under N |
| `script_cap` | Bot Rare passive, allowance 1 | Duplicate of the guard | `ALLOW both=1` | Leave unbuilt. Bot's typed denial is Automated Pressure plus, if wanted, Dry Fire |
| `dry_fire` | Bot Uncommon passive. A turn that started at 0 AP acts in the priority block | Does not grant AP or damage. Sits in the second slot beside Automated Pressure (`SLOT kitsauto_dry_fire`) | Priority only. The hit, if any, is a separate move | Optional Candy from the prior counterplay note. Versus the denial clock every cell is delta 0. Not in Kitsauto's pool |
| `cold_wallet` | Allowance 0 and regen +1 | Replaces the guard's allowance and taxes regen | The stall shape | Stays rejected |
| `pending_tx`, `spark_post`, `chip_post` | Let a chosen move resolve after a faster drain | Spend the AP the drain was going to take | Prior clocks failed the length test | Stay rejected. This clock does not rerun them |
| `keepalive` | Node active, not a passive. Next regen ignores a regen cut | Does not block a drain and does not grant AP | Complements the guard. It is a move | Not a passive. Left for its own pass |
| `escrow_seal` | Bot active, not a passive | Same allowance as the guard, for a short window, and it cannot be used at 0 AP | Redundant while the guard is equipped | Not a passive. Leave it out of this set |
| Live `low_ap_burst` / `low_ap_surge` | Turn start, at 2 AP or less after regen | The guard can leave the holder at 1 AP so the burst still qualifies next turn if regen did not fill past 2 | Slot order decides which TurnStart passive sees the bank first. Both are legal Candy | No number change. Do not pool |
| Live `automated_pressure` | First foe to target the holder loses 1 AP, after that foe has paid | The guard can block that 1 if the holder already lost 1 AP earlier in the turn | The pressure drain is hostile, so the allowance counts it | Keep. Still out of Kitsauto's pool |
| Live `fee_collector` | Turn-start drain of the richest foe | A second tax on top of Transaction Tax | The guard can block it | Keep Candy. Do not return it to Deghoul or Balloom |
| D-32 fragile shell | Innate on five bodies, not a passive row | Would spend no passive slot and would stack with every passive | Held | Do not build it into a passive and do not put it in a pool |

Hopoch is the only body with two pooled passives. Equipping the guard drops one. Keeping Patience and dropping Status Resistance is the loadout this note uses (`SLOT hopoch_dsg_keep_patience`). Dropping Patience instead produces the same by-turn-2 rise, so the rise is the guard, and Patience is still the passive to keep because it is the one that raises Def 82 times.

## (f) Proposal catalogue per type

Pool rule, restated as a hard constraint: wild pools stay on three moves at the body tier or lower, one at that tier or one step higher, and a signature that is strictly the highest rarity. Starters keep a single top rarity. Ghost and Cofi stay untouched. This snapshot already passes that test (C62 C63). **No proposal below changes a learn-pool membership.** New passives are Candy. A typed passive equips on its primary type or on Meme. Typeless equips on anyone. Two slots.

| Type | Live passive that carries the identity | Where it sits | PROPOSAL this round |
|---|---|---|---|
| Node | Uplink. An ally you buffed gains 1 AP, once per ally per turn | Validape's pool (C56 C60) | Keep. No second Node passive |
| Gas | Fee Collector. Turn start, the foe with the most AP loses 1 if it has more than you | Candy (C42) | Keep Candy. Deghoul's signature stays Transaction Tax. A second tax in the pool breaks the band and stacks a drain |
| Block | Immutable Ledger. First hit each turn deals 20% less and grants 1 AP | Blockwyrm's signature (C47) | Keep. Do not add a damage rider |
| Encrypted | Cipher Screen. Projectile hits, including spreads, deal 25% less | Candy (C52) | Keep Candy. Keyper's signature stays Memory Leak. A second drain passive is not added |
| Burned | Kindling. A hit that leaves the foe alive applies Kindled, 6% max HP for 1 end step | Cinislug's pool (C53) | Card says Kindled, not Burn. No number change |
| Frozen | Gecko Guard. Once, below 50% HP, Def +2 and Speed +1 | Candy, not in Gilarime's pool (C43) | Leave the numbers. Putting the live effect on Gilarime lengthens slightly (1v1 mid mean +0.015) and would add a second Legendary beside Cryo Ray. A Speed +2 retune with the Def removed is delta 0, so it gives up the only effect the clock can see. The name Guard matches the Def |
| Forked | Conductive Counter. Once a turn, 15% of contact damage taken comes back and the holder gains 1 AP | Candy (C59) | Keep Candy. Forkrook's signature is already Legendary. A second Legendary breaks the band |
| Mined | None | Kodiax and Minefolk have empty passive slots and full move bands | No new passive. Hashrate shortens (section g) |
| Staked | Patience (Def +1 at end of turn, cap +6; 5% Core HP if you did not attack) and Status Resistance (50% to cleanse the longest debuff) | Both on Hopoch (C44 C51) | Leave both numbers. The guard, if equipped, replaces Status Resistance |
| Compressed | Streamlined Flow. Above 70% HP, cost −1, floor 1, and Def −1 | Humpacked's signature (C55) | Def −1 only when the discount reduced the AP paid |
| Bot | Automated Pressure. First foe to target you this turn loses 1 AP | Candy (C41 C65) | Keep out of Kitsauto's pool. Dry Fire may share the Candy slot list. Script Cap does not |
| Glitched | Unstable Code. Turn start, one random stat +1 or +2 | Candy (C38) | Card drops the word "can." Kreechank's band stays as it is |
| Shard | Parallel Passive on Crackett (25% Speed +1 on an ally hit, cap +2). Shattered Armor is the Candy counter: a super-effective hit grants 5% mitigation for the rest of the turn and 1 AP, once a turn | Pool plus Candy | Keep both. Do not add a Speed rider |
| Meme | Double-or-Nothing and Meme Momentum. No chemistry (C49). No Meme species in the playable seventeen | Candy | Cipher Lock on Meme Momentum's raises. Leave the coin at +0.2 AP expected. Do not invent a Meme body |

Typeless Candy that any species can hold, and that this round does not retune: Sustain Regen (3% Core at end of turn), Emergency Recovery (15% Core once, below 25%), Low AP Surge, Low AP Burst, Precision Focus, On Hit Momentum, On Crit Bonus, Desperation Surge, Defensive Reflex, Spite Counter, Turn Start AP Gain. Defensive Reflex remains the strong mitigation-plus-tax legendary. It lengthens the holder. It stays Candy.

**PROPOSAL, Deep Sustain, the one retune:** Rare, typeless, 0 AP, Candy. "Passive - while you are under 50% HP, heal 5% of Core HP at end of turn." It replaces the cloned 3% line. It does not enter a pool.

## (g) Sim results and D-02

The package-N clock is `m.fight` on the snapshot's HP body: half taper, 3% HP picks, Core HP for the patience heal, DUR off on these builds, expected damage at roll 0.925, signature chemistry, one action per active. It reproduces the published by-turn-2 shares to three decimals. The ceilings used here are the reproduced counts: 1v1 early/mid/late 104/90/52 out of 272, 2v2 240/232/202. Early is reported and is not gated.

The turn-order clock is the same bodies with speed order, a priority block, pool drains (Memory Leak, Transaction Tax, Ember Wall when the picker takes them), and the same riders. Its control is already longer than N (1v1 mid by-turn-2 62 against the N count of 90). Deltas below are against that control, except `denial_dry_fire` and `denial_dsg`, which are against the denial arm. Jitter is ±3% on each hit, seeds 20261104 through 20261107, keyed so the same hit state rolls the same factor. A same-engine fail is a gated by-turn-2 count above the comparison arm, or a mean more than 0.02 turns shorter. M6 is the N count.

| Arm | What it is | 1v1 mid | D-02 |
|---|---|---|---|
| N clock | Package N, no turn-order sort | by2_n 90, mean 3.147 | The ceiling |
| Turn-order control | Pools only | by2_n 62, mean 3.596 | Comparison arm |
| `dsg_keep_patience` | Guard on every body; Hopoch keeps Patience | 66, mean 3.588 (d −0.007) | M6 pass. Same-engine by-turn-2 +4 mid and +6 late. Both counts stay under N (66≤90, 38≤52). Jitter keeps the +4 mid |
| `dsg_drop_patience` | Same guard; Hopoch drops Patience | 66, mean 3.588 | Same rise. The rise is the guard |
| `patience_cap2` | Def ramp stops at +2 | 62, mean 3.596, delta 0 | Pass. Do not ship the cap |
| `honest_flow` | No Def drop on a 1 AP action | delta 0 on every cell and every seed | Pass. Ship the rule |
| `gecko_live` | Gilarime also has the live once-per-battle Def +2 Speed +1 | mean +0.015, by2 unchanged in 1v1 | Pass, and it lengthens. Do not pool it |
| `gecko_speed` | That once-per-battle effect becomes Speed +2 only | delta 0 | Pass, and it does nothing visible. Do not retune |
| `hashrate` | Kodiax and Minefolk: Atk +1 (cap +2) and Def −1 on the first cast each turn | 74, mean 3.500 (d −0.096) | M6 pass (74≤90) and same-engine fail. The Def cost does not pay it back. Do not ship |
| `deep_sustain` | 5% Core heal at end of turn under 50% HP, every free slot | 54, mean 3.743 (d +0.147) | Pass. Lengthens. 1v1 late past7 0.0515, median 4.00 |
| `denial` | Fee Collector on the Gas bodies, Automated Pressure and Packet Skim on Kitsauto | mean +0.596, by2 62 | Sensitivity. Lengthens. 1v1 late past7 0.1324. Not a proposal |
| `denial_dry_fire` | Denial, plus Dry Fire on Kitsauto | delta 0 versus denial, all seeds | Pass versus denial. Optional Candy. The clock never needs the priority |
| `denial_dsg` | Denial, plus the guard, Patience kept | versus denial: 1v1 mid 66 (d +4, mean −0.007); 2v2 mid mean −0.022 | M6 pass (66≤90, 2v2 mid 170≤232). Same-engine fail on the by-turn-2 rise and on that 0.022. The rise matches the pool-clock guard. Ship under the N ceiling, with no extra cost |

Reactive Ping, the Kindling sentence, the Unstable Code sentence, and Meme Momentum's Cipher Lock gate have no fight line. The first removes damage. The next two change no payload. The last blocks a raise on a type with no playable body. None of them can raise a by-turn-2 count.

Full lines, verbatim from `passives_v5_sim.out`:

```
NCLK 1v1 early n=272 by2_n=104 by2=0.3824 mean=2.912 median=3.00 past7=0.0000 published_by2=0.382
NCLK 2v2 early n=272 by2_n=240 by2=0.8824 mean=1.794 median=2.00 past7=0.0000 published_by2=0.882
NCLK 1v1 mid n=272 by2_n=90 by2=0.3309 mean=3.147 median=3.00 past7=0.0074 published_by2=0.331
NCLK 2v2 mid n=272 by2_n=232 by2=0.8529 mean=1.860 median=2.00 past7=0.0000 published_by2=0.853
NCLK 1v1 late n=272 by2_n=52 by2=0.1912 mean=3.647 median=3.00 past7=0.0147 published_by2=0.191
NCLK 2v2 late n=272 by2_n=202 by2=0.7426 mean=2.118 median=2.00 past7=0.0000 published_by2=0.743
CTRL 1v1 early n=272 by2_n=72 by2=0.2647 mean=3.390 median=3.00 past7=0.0147
CTRL 2v2 early n=272 by2_n=206 by2=0.7574 mean=2.037 median=2.00 past7=0.0000
CTRL 1v1 mid n=272 by2_n=62 by2=0.2279 mean=3.596 median=3.00 past7=0.0147
CTRL 2v2 mid n=272 by2_n=196 by2=0.7206 mean=2.118 median=2.00 past7=0.0000
CTRL 1v1 late n=272 by2_n=32 by2=0.1176 mean=4.169 median=4.00 past7=0.0368
CTRL 2v2 late n=272 by2_n=162 by2=0.5956 mean=2.434 median=2.00 past7=0.0000
TRIG mid1v1 fights=272 patience_holder_turns=106 patience_def_raises=82 flow_above70_turns=70 flow_def_drops=60 ledger_holder_turns=168 ledger_first_hits=136
ARM 1v1 early n=272 by2_n=76 by2=0.2794 mean=3.382 median=3.00 past7=0.0147 name=dsg_keep_patience d_by2_n=4 d_mean=-0.007
ARM 2v2 early n=272 by2_n=206 by2=0.7574 mean=2.037 median=2.00 past7=0.0000 name=dsg_keep_patience d_by2_n=0 d_mean=+0.000
ARM 1v1 mid n=272 by2_n=66 by2=0.2426 mean=3.588 median=3.00 past7=0.0147 name=dsg_keep_patience d_by2_n=4 d_mean=-0.007
ARM 2v2 mid n=272 by2_n=196 by2=0.7206 mean=2.118 median=2.00 past7=0.0000 name=dsg_keep_patience d_by2_n=0 d_mean=+0.000
ARM 1v1 late n=272 by2_n=38 by2=0.1397 mean=4.176 median=4.00 past7=0.0368 name=dsg_keep_patience d_by2_n=6 d_mean=+0.007
ARM 2v2 late n=272 by2_n=162 by2=0.5956 mean=2.434 median=2.00 past7=0.0000 name=dsg_keep_patience d_by2_n=0 d_mean=+0.000
GATE dsg_keep_patience M6 PASS under N by2 SAME_ENGINE FAIL 1v1 late: by2_n 38>32 vs control | 1v1 mid: by2_n 66>62 vs control
JITTER dsg_keep_patience seed=20261104 1v1 mid d_by2_n=4 d_mean=-0.007
JITTER dsg_keep_patience seed=20261104 1v1 late d_by2_n=4 d_mean=+0.022
JITTER dsg_keep_patience seed=20261104 2v2 mid d_by2_n=0 d_mean=+0.000
JITTER dsg_keep_patience seed=20261104 2v2 late d_by2_n=0 d_mean=+0.000
JITTER dsg_keep_patience seed=20261105 1v1 mid d_by2_n=4 d_mean=-0.007
JITTER dsg_keep_patience seed=20261105 1v1 late d_by2_n=6 d_mean=-0.007
JITTER dsg_keep_patience seed=20261105 2v2 mid d_by2_n=0 d_mean=+0.000
JITTER dsg_keep_patience seed=20261105 2v2 late d_by2_n=0 d_mean=+0.007
JITTER dsg_keep_patience seed=20261106 1v1 mid d_by2_n=4 d_mean=-0.007
JITTER dsg_keep_patience seed=20261106 1v1 late d_by2_n=6 d_mean=-0.007
JITTER dsg_keep_patience seed=20261106 2v2 mid d_by2_n=0 d_mean=+0.000
JITTER dsg_keep_patience seed=20261106 2v2 late d_by2_n=0 d_mean=+0.000
JITTER dsg_keep_patience seed=20261107 1v1 mid d_by2_n=4 d_mean=-0.007
JITTER dsg_keep_patience seed=20261107 1v1 late d_by2_n=6 d_mean=+0.015
JITTER dsg_keep_patience seed=20261107 2v2 mid d_by2_n=0 d_mean=+0.000
JITTER dsg_keep_patience seed=20261107 2v2 late d_by2_n=0 d_mean=+0.007
ARM 1v1 early n=272 by2_n=76 by2=0.2794 mean=3.382 median=3.00 past7=0.0147 name=dsg_drop_patience d_by2_n=4 d_mean=-0.007
ARM 2v2 early n=272 by2_n=206 by2=0.7574 mean=2.037 median=2.00 past7=0.0000 name=dsg_drop_patience d_by2_n=0 d_mean=+0.000
ARM 1v1 mid n=272 by2_n=66 by2=0.2426 mean=3.588 median=3.00 past7=0.0147 name=dsg_drop_patience d_by2_n=4 d_mean=-0.007
ARM 2v2 mid n=272 by2_n=196 by2=0.7206 mean=2.118 median=2.00 past7=0.0000 name=dsg_drop_patience d_by2_n=0 d_mean=+0.000
ARM 1v1 late n=272 by2_n=38 by2=0.1397 mean=4.169 median=4.00 past7=0.0368 name=dsg_drop_patience d_by2_n=6 d_mean=+0.000
ARM 2v2 late n=272 by2_n=162 by2=0.5956 mean=2.434 median=2.00 past7=0.0000 name=dsg_drop_patience d_by2_n=0 d_mean=+0.000
GATE dsg_drop_patience M6 PASS under N by2 SAME_ENGINE FAIL 1v1 late: by2_n 38>32 vs control | 1v1 mid: by2_n 66>62 vs control
JITTER dsg_drop_patience seed=20261104 1v1 mid d_by2_n=4 d_mean=-0.007
JITTER dsg_drop_patience seed=20261104 1v1 late d_by2_n=4 d_mean=+0.015
JITTER dsg_drop_patience seed=20261104 2v2 mid d_by2_n=0 d_mean=+0.000
JITTER dsg_drop_patience seed=20261104 2v2 late d_by2_n=0 d_mean=+0.000
JITTER dsg_drop_patience seed=20261105 1v1 mid d_by2_n=4 d_mean=-0.007
JITTER dsg_drop_patience seed=20261105 1v1 late d_by2_n=6 d_mean=-0.015
JITTER dsg_drop_patience seed=20261105 2v2 mid d_by2_n=0 d_mean=+0.000
JITTER dsg_drop_patience seed=20261105 2v2 late d_by2_n=0 d_mean=+0.007
JITTER dsg_drop_patience seed=20261106 1v1 mid d_by2_n=4 d_mean=-0.007
JITTER dsg_drop_patience seed=20261106 1v1 late d_by2_n=4 d_mean=-0.007
JITTER dsg_drop_patience seed=20261106 2v2 mid d_by2_n=0 d_mean=+0.000
JITTER dsg_drop_patience seed=20261106 2v2 late d_by2_n=2 d_mean=-0.007
JITTER dsg_drop_patience seed=20261107 1v1 mid d_by2_n=4 d_mean=-0.007
JITTER dsg_drop_patience seed=20261107 1v1 late d_by2_n=6 d_mean=+0.015
JITTER dsg_drop_patience seed=20261107 2v2 mid d_by2_n=0 d_mean=+0.000
JITTER dsg_drop_patience seed=20261107 2v2 late d_by2_n=0 d_mean=+0.007
ARM 1v1 early n=272 by2_n=72 by2=0.2647 mean=3.390 median=3.00 past7=0.0147 name=patience_cap2 d_by2_n=0 d_mean=+0.000
ARM 2v2 early n=272 by2_n=206 by2=0.7574 mean=2.037 median=2.00 past7=0.0000 name=patience_cap2 d_by2_n=0 d_mean=+0.000
ARM 1v1 mid n=272 by2_n=62 by2=0.2279 mean=3.596 median=3.00 past7=0.0147 name=patience_cap2 d_by2_n=0 d_mean=+0.000
ARM 2v2 mid n=272 by2_n=196 by2=0.7206 mean=2.118 median=2.00 past7=0.0000 name=patience_cap2 d_by2_n=0 d_mean=+0.000
ARM 1v1 late n=272 by2_n=32 by2=0.1176 mean=4.169 median=4.00 past7=0.0368 name=patience_cap2 d_by2_n=0 d_mean=+0.000
ARM 2v2 late n=272 by2_n=162 by2=0.5956 mean=2.434 median=2.00 past7=0.0000 name=patience_cap2 d_by2_n=0 d_mean=+0.000
GATE patience_cap2 M6 PASS under N by2 SAME_ENGINE PASS
JITTER patience_cap2 seed=20261104 1v1 mid d_by2_n=0 d_mean=+0.000
JITTER patience_cap2 seed=20261104 1v1 late d_by2_n=0 d_mean=+0.000
JITTER patience_cap2 seed=20261104 2v2 mid d_by2_n=0 d_mean=+0.000
JITTER patience_cap2 seed=20261104 2v2 late d_by2_n=0 d_mean=+0.000
JITTER patience_cap2 seed=20261105 1v1 mid d_by2_n=0 d_mean=+0.000
JITTER patience_cap2 seed=20261105 1v1 late d_by2_n=0 d_mean=+0.000
JITTER patience_cap2 seed=20261105 2v2 mid d_by2_n=0 d_mean=+0.000
JITTER patience_cap2 seed=20261105 2v2 late d_by2_n=0 d_mean=+0.000
JITTER patience_cap2 seed=20261106 1v1 mid d_by2_n=0 d_mean=+0.000
JITTER patience_cap2 seed=20261106 1v1 late d_by2_n=0 d_mean=+0.007
JITTER patience_cap2 seed=20261106 2v2 mid d_by2_n=0 d_mean=+0.000
JITTER patience_cap2 seed=20261106 2v2 late d_by2_n=0 d_mean=+0.000
JITTER patience_cap2 seed=20261107 1v1 mid d_by2_n=0 d_mean=+0.000
JITTER patience_cap2 seed=20261107 1v1 late d_by2_n=0 d_mean=+0.007
JITTER patience_cap2 seed=20261107 2v2 mid d_by2_n=0 d_mean=+0.000
JITTER patience_cap2 seed=20261107 2v2 late d_by2_n=0 d_mean=+0.000
ARM 1v1 early n=272 by2_n=72 by2=0.2647 mean=3.390 median=3.00 past7=0.0147 name=honest_flow d_by2_n=0 d_mean=+0.000
ARM 2v2 early n=272 by2_n=206 by2=0.7574 mean=2.037 median=2.00 past7=0.0000 name=honest_flow d_by2_n=0 d_mean=+0.000
ARM 1v1 mid n=272 by2_n=62 by2=0.2279 mean=3.596 median=3.00 past7=0.0147 name=honest_flow d_by2_n=0 d_mean=+0.000
ARM 2v2 mid n=272 by2_n=196 by2=0.7206 mean=2.118 median=2.00 past7=0.0000 name=honest_flow d_by2_n=0 d_mean=+0.000
ARM 1v1 late n=272 by2_n=32 by2=0.1176 mean=4.169 median=4.00 past7=0.0368 name=honest_flow d_by2_n=0 d_mean=+0.000
ARM 2v2 late n=272 by2_n=162 by2=0.5956 mean=2.434 median=2.00 past7=0.0000 name=honest_flow d_by2_n=0 d_mean=+0.000
GATE honest_flow M6 PASS under N by2 SAME_ENGINE PASS
JITTER honest_flow seed=20261104 1v1 mid d_by2_n=0 d_mean=+0.000
JITTER honest_flow seed=20261104 1v1 late d_by2_n=0 d_mean=+0.000
JITTER honest_flow seed=20261104 2v2 mid d_by2_n=0 d_mean=+0.000
JITTER honest_flow seed=20261104 2v2 late d_by2_n=0 d_mean=+0.000
JITTER honest_flow seed=20261105 1v1 mid d_by2_n=0 d_mean=+0.000
JITTER honest_flow seed=20261105 1v1 late d_by2_n=0 d_mean=+0.000
JITTER honest_flow seed=20261105 2v2 mid d_by2_n=0 d_mean=+0.000
JITTER honest_flow seed=20261105 2v2 late d_by2_n=0 d_mean=+0.000
JITTER honest_flow seed=20261106 1v1 mid d_by2_n=0 d_mean=+0.000
JITTER honest_flow seed=20261106 1v1 late d_by2_n=0 d_mean=+0.000
JITTER honest_flow seed=20261106 2v2 mid d_by2_n=0 d_mean=+0.000
JITTER honest_flow seed=20261106 2v2 late d_by2_n=0 d_mean=+0.000
JITTER honest_flow seed=20261107 1v1 mid d_by2_n=0 d_mean=+0.000
JITTER honest_flow seed=20261107 1v1 late d_by2_n=0 d_mean=+0.000
JITTER honest_flow seed=20261107 2v2 mid d_by2_n=0 d_mean=+0.000
JITTER honest_flow seed=20261107 2v2 late d_by2_n=0 d_mean=+0.000
ARM 1v1 early n=272 by2_n=72 by2=0.2647 mean=3.404 median=3.00 past7=0.0147 name=gecko_live d_by2_n=0 d_mean=+0.015
ARM 2v2 early n=272 by2_n=206 by2=0.7574 mean=2.037 median=2.00 past7=0.0000 name=gecko_live d_by2_n=0 d_mean=+0.000
ARM 1v1 mid n=272 by2_n=62 by2=0.2279 mean=3.610 median=3.00 past7=0.0221 name=gecko_live d_by2_n=0 d_mean=+0.015
ARM 2v2 mid n=272 by2_n=194 by2=0.7132 mean=2.125 median=2.00 past7=0.0000 name=gecko_live d_by2_n=-2 d_mean=+0.007
ARM 1v1 late n=272 by2_n=32 by2=0.1176 mean=4.184 median=4.00 past7=0.0441 name=gecko_live d_by2_n=0 d_mean=+0.015
ARM 2v2 late n=272 by2_n=162 by2=0.5956 mean=2.434 median=2.00 past7=0.0000 name=gecko_live d_by2_n=0 d_mean=+0.000
GATE gecko_live M6 PASS under N by2 SAME_ENGINE PASS
JITTER gecko_live seed=20261104 1v1 mid d_by2_n=0 d_mean=+0.015
JITTER gecko_live seed=20261104 1v1 late d_by2_n=0 d_mean=+0.015
JITTER gecko_live seed=20261104 2v2 mid d_by2_n=-2 d_mean=+0.007
JITTER gecko_live seed=20261104 2v2 late d_by2_n=0 d_mean=+0.000
JITTER gecko_live seed=20261105 1v1 mid d_by2_n=0 d_mean=+0.015
JITTER gecko_live seed=20261105 1v1 late d_by2_n=0 d_mean=+0.015
JITTER gecko_live seed=20261105 2v2 mid d_by2_n=-2 d_mean=+0.007
JITTER gecko_live seed=20261105 2v2 late d_by2_n=0 d_mean=+0.000
JITTER gecko_live seed=20261106 1v1 mid d_by2_n=0 d_mean=+0.015
JITTER gecko_live seed=20261106 1v1 late d_by2_n=0 d_mean=+0.015
JITTER gecko_live seed=20261106 2v2 mid d_by2_n=-2 d_mean=+0.007
JITTER gecko_live seed=20261106 2v2 late d_by2_n=0 d_mean=+0.000
JITTER gecko_live seed=20261107 1v1 mid d_by2_n=0 d_mean=+0.015
JITTER gecko_live seed=20261107 1v1 late d_by2_n=0 d_mean=+0.022
JITTER gecko_live seed=20261107 2v2 mid d_by2_n=-2 d_mean=+0.007
JITTER gecko_live seed=20261107 2v2 late d_by2_n=0 d_mean=+0.000
ARM 1v1 early n=272 by2_n=72 by2=0.2647 mean=3.390 median=3.00 past7=0.0147 name=gecko_speed d_by2_n=0 d_mean=+0.000
ARM 2v2 early n=272 by2_n=206 by2=0.7574 mean=2.037 median=2.00 past7=0.0000 name=gecko_speed d_by2_n=0 d_mean=+0.000
ARM 1v1 mid n=272 by2_n=62 by2=0.2279 mean=3.596 median=3.00 past7=0.0147 name=gecko_speed d_by2_n=0 d_mean=+0.000
ARM 2v2 mid n=272 by2_n=196 by2=0.7206 mean=2.118 median=2.00 past7=0.0000 name=gecko_speed d_by2_n=0 d_mean=+0.000
ARM 1v1 late n=272 by2_n=32 by2=0.1176 mean=4.169 median=4.00 past7=0.0368 name=gecko_speed d_by2_n=0 d_mean=+0.000
ARM 2v2 late n=272 by2_n=162 by2=0.5956 mean=2.434 median=2.00 past7=0.0000 name=gecko_speed d_by2_n=0 d_mean=+0.000
GATE gecko_speed M6 PASS under N by2 SAME_ENGINE PASS
JITTER gecko_speed seed=20261104 1v1 mid d_by2_n=0 d_mean=+0.000
JITTER gecko_speed seed=20261104 1v1 late d_by2_n=0 d_mean=+0.000
JITTER gecko_speed seed=20261104 2v2 mid d_by2_n=0 d_mean=+0.000
JITTER gecko_speed seed=20261104 2v2 late d_by2_n=0 d_mean=+0.000
JITTER gecko_speed seed=20261105 1v1 mid d_by2_n=0 d_mean=+0.000
JITTER gecko_speed seed=20261105 1v1 late d_by2_n=0 d_mean=+0.000
JITTER gecko_speed seed=20261105 2v2 mid d_by2_n=0 d_mean=+0.000
JITTER gecko_speed seed=20261105 2v2 late d_by2_n=0 d_mean=+0.000
JITTER gecko_speed seed=20261106 1v1 mid d_by2_n=0 d_mean=+0.000
JITTER gecko_speed seed=20261106 1v1 late d_by2_n=0 d_mean=+0.000
JITTER gecko_speed seed=20261106 2v2 mid d_by2_n=0 d_mean=+0.000
JITTER gecko_speed seed=20261106 2v2 late d_by2_n=0 d_mean=+0.000
JITTER gecko_speed seed=20261107 1v1 mid d_by2_n=0 d_mean=+0.000
JITTER gecko_speed seed=20261107 1v1 late d_by2_n=0 d_mean=+0.000
JITTER gecko_speed seed=20261107 2v2 mid d_by2_n=0 d_mean=+0.000
JITTER gecko_speed seed=20261107 2v2 late d_by2_n=0 d_mean=+0.000
ARM 1v1 early n=272 by2_n=82 by2=0.3015 mean=3.316 median=3.00 past7=0.0147 name=hashrate d_by2_n=10 d_mean=-0.074
ARM 2v2 early n=272 by2_n=210 by2=0.7721 mean=2.022 median=2.00 past7=0.0000 name=hashrate d_by2_n=4 d_mean=-0.015
ARM 1v1 mid n=272 by2_n=74 by2=0.2721 mean=3.500 median=3.00 past7=0.0147 name=hashrate d_by2_n=12 d_mean=-0.096
ARM 2v2 mid n=272 by2_n=200 by2=0.7353 mean=2.096 median=2.00 past7=0.0000 name=hashrate d_by2_n=4 d_mean=-0.022
ARM 1v1 late n=272 by2_n=40 by2=0.1471 mean=4.051 median=4.00 past7=0.0368 name=hashrate d_by2_n=8 d_mean=-0.118
ARM 2v2 late n=272 by2_n=166 by2=0.6103 mean=2.419 median=2.00 past7=0.0000 name=hashrate d_by2_n=4 d_mean=-0.015
GATE hashrate M6 PASS under N by2 SAME_ENGINE FAIL 1v1 late: by2_n 40>32 vs control; mean 4.051<4.149 | 2v2 late: by2_n 166>162 vs control | 1v1 mid: by2_n 74>62 vs control; mean 3.500<3.576 | 2v2 mid: by2_n 200>196 vs control; mean 2.096<2.098
JITTER hashrate seed=20261104 1v1 mid d_by2_n=10 d_mean=-0.088
JITTER hashrate seed=20261104 1v1 late d_by2_n=8 d_mean=-0.125
JITTER hashrate seed=20261104 2v2 mid d_by2_n=4 d_mean=-0.015
JITTER hashrate seed=20261104 2v2 late d_by2_n=4 d_mean=-0.015
JITTER hashrate seed=20261105 1v1 mid d_by2_n=10 d_mean=-0.088
JITTER hashrate seed=20261105 1v1 late d_by2_n=8 d_mean=-0.118
JITTER hashrate seed=20261105 2v2 mid d_by2_n=4 d_mean=-0.022
JITTER hashrate seed=20261105 2v2 late d_by2_n=4 d_mean=-0.015
JITTER hashrate seed=20261106 1v1 mid d_by2_n=12 d_mean=-0.096
JITTER hashrate seed=20261106 1v1 late d_by2_n=8 d_mean=-0.118
JITTER hashrate seed=20261106 2v2 mid d_by2_n=4 d_mean=-0.022
JITTER hashrate seed=20261106 2v2 late d_by2_n=4 d_mean=-0.015
JITTER hashrate seed=20261107 1v1 mid d_by2_n=10 d_mean=-0.088
JITTER hashrate seed=20261107 1v1 late d_by2_n=8 d_mean=-0.118
JITTER hashrate seed=20261107 2v2 mid d_by2_n=4 d_mean=-0.022
JITTER hashrate seed=20261107 2v2 late d_by2_n=4 d_mean=-0.015
ARM 1v1 early n=272 by2_n=72 by2=0.2647 mean=3.537 median=3.00 past7=0.0221 name=deep_sustain d_by2_n=0 d_mean=+0.147
ARM 2v2 early n=272 by2_n=202 by2=0.7426 mean=2.066 median=2.00 past7=0.0000 name=deep_sustain d_by2_n=-4 d_mean=+0.029
ARM 1v1 mid n=272 by2_n=54 by2=0.1985 mean=3.743 median=3.00 past7=0.0368 name=deep_sustain d_by2_n=-8 d_mean=+0.147
ARM 2v2 mid n=272 by2_n=188 by2=0.6912 mean=2.154 median=2.00 past7=0.0000 name=deep_sustain d_by2_n=-8 d_mean=+0.037
ARM 1v1 late n=272 by2_n=24 by2=0.0882 mean=4.441 median=4.00 past7=0.0515 name=deep_sustain d_by2_n=-8 d_mean=+0.272
ARM 2v2 late n=272 by2_n=160 by2=0.5882 mean=2.471 median=2.00 past7=0.0074 name=deep_sustain d_by2_n=-2 d_mean=+0.037
GATE deep_sustain M6 PASS under N by2 SAME_ENGINE PASS
JITTER deep_sustain seed=20261104 1v1 mid d_by2_n=-6 d_mean=+0.147
JITTER deep_sustain seed=20261104 1v1 late d_by2_n=-6 d_mean=+0.265
JITTER deep_sustain seed=20261104 2v2 mid d_by2_n=-12 d_mean=+0.044
JITTER deep_sustain seed=20261104 2v2 late d_by2_n=-2 d_mean=+0.029
JITTER deep_sustain seed=20261105 1v1 mid d_by2_n=-6 d_mean=+0.154
JITTER deep_sustain seed=20261105 1v1 late d_by2_n=-6 d_mean=+0.265
JITTER deep_sustain seed=20261105 2v2 mid d_by2_n=-12 d_mean=+0.066
JITTER deep_sustain seed=20261105 2v2 late d_by2_n=-2 d_mean=+0.044
JITTER deep_sustain seed=20261106 1v1 mid d_by2_n=-8 d_mean=+0.154
JITTER deep_sustain seed=20261106 1v1 late d_by2_n=-4 d_mean=+0.250
JITTER deep_sustain seed=20261106 2v2 mid d_by2_n=-8 d_mean=+0.037
JITTER deep_sustain seed=20261106 2v2 late d_by2_n=0 d_mean=+0.029
JITTER deep_sustain seed=20261107 1v1 mid d_by2_n=-5 d_mean=+0.143
JITTER deep_sustain seed=20261107 1v1 late d_by2_n=-6 d_mean=+0.272
JITTER deep_sustain seed=20261107 2v2 mid d_by2_n=-10 d_mean=+0.051
JITTER deep_sustain seed=20261107 2v2 late d_by2_n=-2 d_mean=+0.044
ARM 1v1 early n=272 by2_n=70 by2=0.2574 mean=3.971 median=3.00 past7=0.0956 name=denial d_by2_n=-2 d_mean=+0.581
ARM 2v2 early n=272 by2_n=182 by2=0.6691 mean=2.441 median=2.00 past7=0.0221 name=denial d_by2_n=-24 d_mean=+0.404
ARM 1v1 mid n=272 by2_n=62 by2=0.2279 mean=4.191 median=3.00 past7=0.0956 name=denial d_by2_n=0 d_mean=+0.596
ARM 2v2 mid n=272 by2_n=170 by2=0.6250 mean=2.559 median=2.00 past7=0.0221 name=denial d_by2_n=-26 d_mean=+0.441
ARM 1v1 late n=272 by2_n=32 by2=0.1176 mean=4.794 median=4.00 past7=0.1324 name=denial d_by2_n=0 d_mean=+0.625
ARM 2v2 late n=272 by2_n=144 by2=0.5294 mean=2.868 median=2.00 past7=0.0221 name=denial d_by2_n=-18 d_mean=+0.434
GATE denial M6 PASS under N by2 SAME_ENGINE PASS
ARM 1v1 early n=272 by2_n=70 by2=0.2574 mean=3.971 median=3.00 past7=0.0956 name=denial_dry_fire d_by2_n=0 d_mean=+0.000
ARM 2v2 early n=272 by2_n=182 by2=0.6691 mean=2.441 median=2.00 past7=0.0221 name=denial_dry_fire d_by2_n=0 d_mean=+0.000
ARM 1v1 mid n=272 by2_n=62 by2=0.2279 mean=4.191 median=3.00 past7=0.0956 name=denial_dry_fire d_by2_n=0 d_mean=+0.000
ARM 2v2 mid n=272 by2_n=170 by2=0.6250 mean=2.559 median=2.00 past7=0.0221 name=denial_dry_fire d_by2_n=0 d_mean=+0.000
ARM 1v1 late n=272 by2_n=32 by2=0.1176 mean=4.794 median=4.00 past7=0.1324 name=denial_dry_fire d_by2_n=0 d_mean=+0.000
ARM 2v2 late n=272 by2_n=144 by2=0.5294 mean=2.868 median=2.00 past7=0.0221 name=denial_dry_fire d_by2_n=0 d_mean=+0.000
GATE denial_dry_fire M6 PASS under N by2 SAME_ENGINE PASS
JITTER denial_dry_fire seed=20261104 1v1 mid d_by2_n=0 d_mean=+0.000
JITTER denial_dry_fire seed=20261104 1v1 late d_by2_n=0 d_mean=+0.000
JITTER denial_dry_fire seed=20261104 2v2 mid d_by2_n=0 d_mean=+0.000
JITTER denial_dry_fire seed=20261104 2v2 late d_by2_n=0 d_mean=+0.000
JITTER denial_dry_fire seed=20261105 1v1 mid d_by2_n=0 d_mean=+0.000
JITTER denial_dry_fire seed=20261105 1v1 late d_by2_n=0 d_mean=+0.000
JITTER denial_dry_fire seed=20261105 2v2 mid d_by2_n=0 d_mean=+0.000
JITTER denial_dry_fire seed=20261105 2v2 late d_by2_n=0 d_mean=+0.000
JITTER denial_dry_fire seed=20261106 1v1 mid d_by2_n=0 d_mean=+0.000
JITTER denial_dry_fire seed=20261106 1v1 late d_by2_n=0 d_mean=+0.000
JITTER denial_dry_fire seed=20261106 2v2 mid d_by2_n=0 d_mean=+0.000
JITTER denial_dry_fire seed=20261106 2v2 late d_by2_n=0 d_mean=+0.000
JITTER denial_dry_fire seed=20261107 1v1 mid d_by2_n=0 d_mean=+0.000
JITTER denial_dry_fire seed=20261107 1v1 late d_by2_n=0 d_mean=+0.000
JITTER denial_dry_fire seed=20261107 2v2 mid d_by2_n=0 d_mean=+0.000
JITTER denial_dry_fire seed=20261107 2v2 late d_by2_n=0 d_mean=+0.000
ARM 1v1 early n=272 by2_n=74 by2=0.2721 mean=3.963 median=3.00 past7=0.0956 name=denial_dsg d_by2_n=4 d_mean=-0.007
ARM 2v2 early n=272 by2_n=182 by2=0.6691 mean=2.419 median=2.00 past7=0.0221 name=denial_dsg d_by2_n=0 d_mean=-0.022
ARM 1v1 mid n=272 by2_n=66 by2=0.2426 mean=4.184 median=3.00 past7=0.0956 name=denial_dsg d_by2_n=4 d_mean=-0.007
ARM 2v2 mid n=272 by2_n=170 by2=0.6250 mean=2.537 median=2.00 past7=0.0221 name=denial_dsg d_by2_n=0 d_mean=-0.022
ARM 1v1 late n=272 by2_n=38 by2=0.1397 mean=4.794 median=4.00 past7=0.1324 name=denial_dsg d_by2_n=6 d_mean=+0.000
ARM 2v2 late n=272 by2_n=144 by2=0.5294 mean=2.868 median=2.00 past7=0.0221 name=denial_dsg d_by2_n=0 d_mean=+0.000
GATE denial_dsg M6 PASS under N by2 SAME_ENGINE FAIL 1v1 late: by2_n 38>32 vs control | 1v1 mid: by2_n 66>62 vs control | 2v2 mid: mean 2.537<2.539
JITTER denial_dsg seed=20261104 1v1 mid d_by2_n=4 d_mean=-0.007
JITTER denial_dsg seed=20261104 1v1 late d_by2_n=4 d_mean=+0.015
JITTER denial_dsg seed=20261104 2v2 mid d_by2_n=0 d_mean=-0.022
JITTER denial_dsg seed=20261104 2v2 late d_by2_n=0 d_mean=+0.000
JITTER denial_dsg seed=20261105 1v1 mid d_by2_n=4 d_mean=-0.007
JITTER denial_dsg seed=20261105 1v1 late d_by2_n=6 d_mean=-0.015
JITTER denial_dsg seed=20261105 2v2 mid d_by2_n=0 d_mean=-0.022
JITTER denial_dsg seed=20261105 2v2 late d_by2_n=0 d_mean=+0.000
JITTER denial_dsg seed=20261106 1v1 mid d_by2_n=4 d_mean=-0.007
JITTER denial_dsg seed=20261106 1v1 late d_by2_n=6 d_mean=-0.015
JITTER denial_dsg seed=20261106 2v2 mid d_by2_n=0 d_mean=-0.022
JITTER denial_dsg seed=20261106 2v2 late d_by2_n=0 d_mean=+0.000
JITTER denial_dsg seed=20261107 1v1 mid d_by2_n=4 d_mean=-0.007
JITTER denial_dsg seed=20261107 1v1 late d_by2_n=6 d_mean=+0.007
JITTER denial_dsg seed=20261107 2v2 mid d_by2_n=0 d_mean=-0.022
JITTER denial_dsg seed=20261107 2v2 late d_by2_n=0 d_mean=+0.000
ALLOW dsg=1 script=1 both=1 cold=0
SLOT hopoch_dsg_keep_patience passives=patience_passive,double_spend_guard
SLOT hopoch_dsg_drop_patience passives=status_resistance,double_spend_guard
SLOT kitsauto_dry_fire passives=automated_pressure,dry_fire
```

## (h) Paste-ready handoff (PROPOSAL)

Nothing here is applied. Implementers touch data and the resolver only after Cronus accepts a line.

**Double-Spend Guard.** New move `double_spend_guard`. Category Passive, type None, rarity Rare, AP 0, Candy, any species, not in a learn pool. Per holder, `hostileDrainTakenThisTurn`, reset at turn start before regen. `CombatApService.Drain` allows `max(0, 1 - taken)` of AP actually lost for that holder. A blocked steal grants 0. Drained and Taxed do not increment it. Card: "Passive - after you lose 1 AP to drains in a turn, further drains that turn are blocked. Does not stop regen cuts or AP-cost increases."

**Script Cap.** Do not add the move.

**Reactive Ping.** In `CombatResolver`, the OnDodge `CheckPassiveTriggers` call moves inside `if (isDodge)`. Card stays: "Passive - when you dodge an attack deal 5% Max HP to the attacker."

**Deep Sustain.** `Moves.csv` `deep_sustain`. Heal stays a Core-HP percent. Add a self HP-below-50 condition. Percent becomes 5. Card: "Passive - while you are under 50% HP, heal 5% of Core HP at end of turn." Not pooled.

**Streamlined Flow.** The Def −1 utility runs only when `GetEffectiveApCost` with the passive discount is lower than the same cost without it. A 1 AP move above 70% HP no longer loses Def. Card can stay; the floor sentence is already there.

**Kindling card.** "Passive - a damaging hit that leaves a foe alive applies Kindled for 1 turn (6% max HP at end of turn)."

**Unstable Code card.** "Passive - at turn start, raise one random stat by 1 or 2."

**Meme Momentum.** `ApplyMemeStage` sends a positive delta through `BuffGate.FilterPositiveStage` before `SetStage`. Negative deltas on a miss stay.

**Hopoch design note.** The signature sentence names Yield Spike. Patience stays in the pool.

**Do not touch.** Learn pools. Patience's cap. Gecko Guard's stages. Hashrate, and any new Mined passive. Fee Collector's pool. Kitsauto's membership. Ledger's numbers. The coin on Double-or-Nothing. Turn Start AP Gain's numbers. Held items. Fragile Shell.

## (i) Questions only Cronus can answer

1. **Ship Double-Spend Guard with the by-turn-2 rise it already showed (1v1 mid 62 to 66, late 32 to 38), since both stay under the N counts of 90 and 52?** Default: yes. It blocks a second cost on the guard. The 2v2 denial mean dip of 0.022 is the same AP coming back.
2. **When Hopoch holds the guard, drop Status Resistance and keep Patience?** Default: yes.
3. **Retune Deep Sustain to 5% Core HP under 50% HP, Candy only?** Default: yes. The greedy equip lengthens and the late 1v1 past-7 share is 0.0515.
4. **Gate Reactive Ping on a real dodge?** Default: yes.
5. **Drop Streamlined Flow's Def only when the discount saved AP?** Default: yes. The sim is flat.
6. **Leave every learn pool's membership as it is?** Default: yes. The bands already pass.
7. **Leave Patience's Def cap at 6?** Default: yes. A cap of 2 changes no fight on this clock.
8. **Leave Gecko Guard's Def +2 and Speed +1, and leave it out of Gilarime's pool?** Default: yes. A speed-only version is invisible here.
9. **Add Dry Fire as optional Bot Candy, still outside Kitsauto's pool?** Default: yes, and it is optional. Versus denial it changes nothing on this clock.
10. **Leave Script Cap, Cold Wallet, Pending Transaction, Spark Post, Chip Post, and a new Mined passive unbuilt?** Default: yes.
