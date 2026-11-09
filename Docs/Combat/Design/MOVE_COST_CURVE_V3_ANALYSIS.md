# Move cost curve, v3

Proposals only, except where a 2026-10-27 decision or the live engine already settled the point. Nothing here is applied. The source of truth is the snapshot `chainbound_combat_snapshot_slim_20261031_2224` (local tree, 2026-10-31 about 10:24 PM CDT, uncommitted work included). The repo checkout was not used. `Docs/GameTheory/` was not read.

Checker: 98 claims, 0 failing, against that snapshot. A check id in the text is the matching row in the tally. Sim: 72 deterministic fights in `move_cost_curve_v3_sim.py`. A blank attacker-KO means that side did not record a KO inside 12 turns.

## Headline

The cost curve is healthy in the middle and thin at the ends. Learnable typed moves, priced on the mid board with a spread counted on both foes, sit at 17.78 value per tempo-AP for Common (n=12), 18.28 for Uncommon (n=7), 23.92 for Rare (n=9), and 28.67 for Legendary (n=5). Epic has two learnable hits, so it has no curve of its own. Mythic has none in a pool. <!-- CHECK C-FIT --> <!-- CHECK C38 -->

By AP, the typed ladder is 25.67 at 1 AP, 20.6 at 2 AP, 19.06 at 3 AP, and 18.28 at 4 AP and up. A 3 AP move and a 4 AP move both miss turn 1, because a body opens at 0 and gains 2, cap 10. The 3 AP band is the slow one in the turn-order sim: first KO on turn 5 in the fast-versus-slow 1v1, against turn 3 for the 2 AP chip. The 4 AP band ties the 2 AP band's 2v2 first KO (turn 2) and does not beat it in 1v1 (turn 4 against turn 3). Banking the heavy is not the better click. <!-- CHECK C11 --> <!-- CHECK C59 -->

The worst lows are Bulwark Blow, Gas War, and Chain Arc. Bulwark Blow is 14.48 per tempo-AP, 0.605 of the Rare rate, and it still costs 3. Gas War is 13.61 against an Uncommon rate of 18.28 because the next-move surcharge is still on the row; RV2-D3 already decided to keep that surcharge, so this round does not take it off. Chain Arc is 0.800 of the Rare rate before Focus, and Focus pulls it back inside the 15% band, so it does not need power. The high outlier is Yield Spike, and the extra is HODLed's Defense stage on a hit that is already on the Legendary rate. RV2-D1 kept high-tier power, so this round does not cut it.

Signature-only chemistry is already the engine in this snapshot. The mode field is gone, each attacking type has one reaction, and Backlash applies nothing. Replaying the matrix asset's old status on the same fights does not move a single first-KO turn or winner in the 36 paired cells. The shift the October notes were waiting on has landed, and on these matchups it does not change time-to-kill. <!-- CHECK C-NO-MODE --> <!-- CHECK C-SIG --> <!-- CHECK C-BACKLASH --> <!-- CHECK C34 -->

The HP taper, still a proposal, adds about one turn to the 1 AP and 2 AP bands and does not slow the 3 AP or 4 AP bands. It also fails the fight that actually ends on turn 2: Kodiax clicking Ore Strike still KOs Keyper on turn 2 after the taper. The same taper moves the Deep Dig bank from turn 2 to turn 4. It slows the heavy and leaves the chip. That is the wrong lever for a curve whose fast kills are the 2 AP clicks.

## Top recommendations

Recommendations 1 through 4 are **PROPOSAL**. Recommendation 5 is already decided. None of them add a learn-pool member past the 3+1+strict-signature rule, and Ghost and Cofi stay skipped. <!-- CHECK C38 -->

1. **PROPOSAL. Bulwark Blow goes from 3 AP to 2 AP. Power stays 50. Rarity stays Epic. It still strikes with Melee Defense.** It is the one learnable Epic that falls under the Rare rate (ratio 0.605), and Solid Strike and Stone Barrage both beat it per AP. At 2 AP the same 43.45 damage is 21.73 per AP, which is 0.908 of the Rare rate (23.92) and still under Legendary. **Flag: this fills a skipped turn.** Blockwyrm acts on turn 1. Damage per cast does not go up, and 43.45 on a 136 HP mid body is not a KO. Do not also raise power.
2. **PROPOSAL. Transaction Tax drains 1 AP and does not give it to Deghoul. Cost stays 1. Rarity stays Epic. It stays the signature.** The steal is worth 57.39 on the denial scale because it blanks a chip and refunds a point. A drain is the chip only, 38.26. Kitsauto no longer learns Packet Skim, so the live Bot denial is the Drained reaction, which already skips a 2 AP cast in the hammer trace. Tax should not also hand the point back.
3. **PROPOSAL. Cryo Ray's Speed −2 becomes certain. Power stays 80. AP stays 3.** The hit is on the Legendary curve (27.21 against 28.67). Speed is priced at 0, so the curve will not move. Gilarime's Frost Shot and the Cryo Ray bank both KO Crackett on turn 2. The certain slow is what the bank buys that the 2 AP shot does not guarantee. It does not add damage.
4. **PROPOSAL. Add four typed commons at power 34, 2 AP, accuracy 95, one hit, no rider:** `ember_tap` (Burned, ranged) on Cinislug for Pulse Shot, `stake_line` (Staked, ranged) on Rattlestake for Pulse Shot, `node_tap` (Node, melee) on Validape for Snap Strike, `glitch_tap` (Glitched, melee) on Kreechank for Snap Strike. The typed common 2 AP single shelf is powers 33, 34, 34, 36, median 34. A power-34 body lands on the Common rate rather than above it. **Flag: those four kits get a harder turn-1 button than the typeless chip they press now, so those fights get shorter.** Do not also drop Cinder Burst to 2 AP. That would stack a second Burned click on the same turn. <!-- CHECK C-SHELF --> <!-- CHECK C-NOTAPS --> <!-- CHECK C-CINDER -->
5. **Do not take the surcharge off Gas War, and do not cut its AP.** RV2-D3 already kept the row. Measured cost of that decision: 13.61 per tempo-AP against 18.28, and Gas Bump still beats it (18.41 against 13.61). Removing the surcharge would put the same 73.59 hit at 18.4, on the Uncommon rate. Cutting the cost to 2 AP would put a 72-power hit on turn 1. That is the burst this round is not asking for. <!-- CHECK C54 --> <!-- CHECK C-GASWAR -->

## (b) What happened to the v2 findings

Status is against this snapshot. "Still true" is a fact that was not a defect. "Obsolete" means a later decision or a data change removed the premise.

| Id | V2 finding | Status |
| --- | --- | --- |
| V2-01 | Power-64 accuracy-95 1-hit 2 AP spine is gone | **fixed** |
| V2-02 | Catalog had ten 4 AP moves and one 6 AP move | **obsolete** |
| V2-03 | Chainlings open at 0 AP and gain 2, cap 10 | **still true** |
| V2-04 | Learnable Rare band sat at 23.82 SPR per AP | **obsolete** |
| V2-05 | Full 2 AP tier 17.09 and 4 AP tier 18.25, so banking was not paid | **obsolete** |
| V2-06 | Gas War is the worst learnable damaging rate because of the +1 surcharge | **still open** |
| V2-07 | Bulwark Blow is 3 AP and the only learnable Epic damaging move, under the 3 AP median | **still open** |
| V2-08 | Only Ember Wall can be clicked on turn 1; the other covers are 3 AP | **obsolete** |
| V2-09 | Transaction Tax steals 1 and matches Packet Skim's removal while also granting | **still open** |
| V2-10 | Cryo Ray's Speed -2 is 25%, so the bank buys nothing Frost Shot does not already do | **still open** |
| V2-11 | Leave Hammer Sync at 4 AP and power 80 | **obsolete** |
| V2-12 | Leave Deep Dig at 4 AP and power 72 | **still true** |
| V2-13 | Leave Chaos Strike's 1.5|0.75 swing | **still true** |
| V2-14 | Packet Skim is the Bot drain, 1 AP, Kitsauto only | **obsolete** |
| V2-15 | Do not republish the power-64 spine | **still true** |
| V2-16 | System Reset's card says the user skips the next action; recharge only locks that move | **still open** |
| V2-17 | Grind Tax's card does not state recharge | **still open** |
| V2-18 | Bean Beam stays 2 AP and Cofi stays out of scope | **still true** |
| V2-19 | Memory Leak stays a 2 AP Legendary denial with Speed +2 | **still true** |
| V2-20 | Barrier Wall is type None while Block is the barrier type | **still open** |
| V2-21 | Blink Lunge stays out of every pool | **still true** |
| V2-22 | Do not move MEV Extract or Thread Lock into Kitsauto | **still true** |
| V2-23 | All-In is Epic power 98 and in no pool | **obsolete** |
| V2-24 | Frost Shot beats Cryo Ray per AP | **obsolete** |
| V2-25 | Bulwark Blow cannot be paid on turn 1 | **still open** |

Still open as problems: Gas War's surcharge (kept on purpose by RV2-D3), Bulwark Blow at 3 AP, Transaction Tax still stealing, Cryo Ray's 25% slow, System Reset's card promising a skipped action the recharge does not apply, Grind Tax's card omitting recharge, and Buffer Barrier still typed None. Deep Dig staying at 4 AP / 72 is a recommendation that still holds, not a defect. <!-- CHECK C-BULWARK --> <!-- CHECK C53 --> <!-- CHECK C-CRYO-SLOW --> <!-- CHECK C-DEEP -->

## (c) The curve

### How a move is priced

Mid board is the median of the 17 playable non-boss species at Cycle 2, IV 0, no picks: HP 136, melee 60/54, ranged 56/50, speed 59. Late is Cycle 5, IV +5, picks 2 HP / 2 on the higher attack / 1 on that defense: HP 172, melee 70/63, ranged 64/59, speed 67. The taper runs from +36% at HP 102 to +28% at HP 168, bosses excluded. Ghost is HP 0 and is out. <!-- CHECK C-BOARD-MID --> <!-- CHECK C-BOARD-LATE --> <!-- CHECK C-TAPER --> <!-- CHECK C-PLAY -->

One hit follows `DamageCalculator`: power times attack/defense, roll averaged from 0.85 to 1.0, plus 1, crit 6.25% at ×1.5, accuracy as a hit chance, expected hits (min+max)/2. STAB is 1.0 because `enableStab` is 0. The 1.2 constant is not applied. A spread is priced at two foes. Riders are not doubled. <!-- CHECK C-STAB-OFF --> <!-- CHECK C-CRIT --> <!-- CHECK C14 -->

The 2 AP chip on that mid board, learnable singles, is 38.26. One AP of output, R, is half of that, 19.13. A damage-stat stage is half a chip, once, times its chance. Speed, accuracy, evasion, and priority are 0 HP. They show up in the sim. An action-time drain or steal of at least 1 enemy AP is worth one chip, because it blanks a 2 AP cast, plus 0.6 R per extra point. A gain is 1 R per point. A drain of an ally, which is what All-In does, is a cost with the sign flipped. A self next-move surcharge is minus 1 R per point. Recharge's skipped turns are max(0, authored recharge − 1), because the granting turn's end tick consumes one. Tempo AP is the printed cost plus skipped turns times 2. The fit divides field value by tempo AP. <!-- CHECK C-CHIP --> <!-- CHECK C12 -->

Type is a column, not the fit. The mean of 1.2 / 0.8 / 1.0 across the 14 types is reported and not baked in, so a wide chart is not an AP outlier. Typeless moves do not borrow a type in this curve. The engine does borrow the attacker's type in a fight, which is why the sim's typeless clicks still take chemistry. <!-- CHECK C-INHERIT -->

k is the median tempo value per AP of learnable typed damaging moves in that rarity. A move more than 15% off k is an outlier, and only when the rarity has at least four such moves. Epic and Mythic are judged against the next thicker tier below them.

### Fit

| Rarity | Mid n | Mid k | Late k | Outliers, mid |
| --- | ---: | ---: | ---: | --- |
| Common | 12 | 17.78 | 17.23 | cipher_burst low 0.834 |
| Uncommon | 7 | 18.28 | 18.28 | civet_beam low 0.695, volatile_shot low 0.745 |
| Rare | 9 | 23.92 | 23.4 | chain_arc low 0.8 |
| Epic | 2 | 20.46 | 20.46 | — |
| Legendary | 5 | 28.67 | 27.79 | yield_spike high 1.326 |
| Mythic | 0 | — | — | — |

Late does not change the outlier set. Common moves from 17.78 to 17.23, Rare from 23.92 to 23.4, Legendary from 28.67 to 27.79. The curve is not a late-game problem.

| AP | Typed n | Typed k | All learnable n | All learnable k |
| --- | ---: | ---: | ---: | ---: |
| 1 | 1 | 25.67 | 2 | 21.15 |
| 2 | 22 | 20.6 | 28 | 18.92 |
| 3 | 8 | 19.06 | 8 | 19.06 |
| 4+ | 4 | 18.28 | 4 | 18.28 |

Non-passive costs in the catalog: 0 AP × 4, 1 AP × 53, 2 AP × 90, 3 AP × 28, 4 AP × 8, 6 AP × 1. Four-AP moves left: volatile_shot, ember_shower, fork_split, recoil_strike, deep_dig, automation_burst, shard_scatter, all_in. No 5 AP move. Grind Tax is the only 6 AP move. Hammer Sync and Cryo Ray are 3 AP, which is RV2-D2. <!-- CHECK C03 --> <!-- CHECK C06 --> <!-- CHECK C07 --> <!-- CHECK C08 --> <!-- CHECK C-HAMMER --> <!-- CHECK C-CRYO -->

Catalog size is 214 moves, 82 with power above 0, 30 passives. Rarity counts: Common 63, Uncommon 44, Rare 44, Epic 30, Legendary 22, Mythic 11. Move assets match the CSV on power, AP, accuracy, rarity, recharge, and hits, 0 mismatches. `move_ap.ts` is not in this snapshot. <!-- CHECK C01 --> <!-- CHECK C02 --> <!-- CHECK C04 --> <!-- CHECK C10 --> <!-- CHECK C09 -->

### Outliers

| Move | Rarity | AP | Field value | Per AP | k | Ratio | Why |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| cipher_burst | Common | 3 | 44.46 | 14.82 | 17.78 | 0.834 | low; SingleEnemy |
| civet_beam | Uncommon | 2 | 25.4 | 12.7 | 18.28 | 0.695 | low; tempo Speed -1 @75% |
| volatile_shot | Uncommon | 4 | 54.46 | 13.61 | 18.28 | 0.745 | low; surcharge +1 |
| chain_arc | Rare | 3 | 57.41 | 19.14 | 23.92 | 0.8 | low; tempo Speed +1 @25% |
| yield_spike | Legendary | 2 | 76.01 | 38.01 | 28.67 | 1.326 | high; HODLed MeleeDef |
| bulwark_blow | Epic | 3 | 43.45 | 14.48 | 23.92 | 0.605 | low; SingleEnemy |

Bulwark Blow is the thin-rarity case: Epic n=2, so it is compared with Rare at 23.92. Bug Payoff, the other Epic, is 26.44, ratio 1.105 against that Rare rate, inside the band, and it is Kreechank's signature. It is not an outlier. <!-- CHECK C-KREE-SIG -->

Yield Spike's hit alone is 56.88 at 2 AP, which is 28.44 per AP against a Legendary k of 28.67. The HODLed Defense stage is the rest of the 38.01. Chain Arc's field value is 57.41 at 3 AP. Focus adds 15% on one of the two foes, about 4.31 more, which pulls the rate to about 20.57 and inside 15% of 23.92. Cipher Burst at 14.82 is just outside (0.834). A power raise on a 3 AP multi-hit is a turn-2 burst. Leave it.

Same-type rivals. A lower rarity at the same or lower AP, at least 95% of the higher card's rate:

| Type | Lower | AP | Per AP | Higher | AP | Per AP | Ratio |
| --- | --- | ---: | ---: | --- | ---: | ---: | ---: |
| Block | solid_strike (Rare) | 2 | 23.4 | bulwark_blow (Epic) | 3 | 14.48 | 1.616 |
| Gas | gas_bump (Common) | 2 | 18.41 | volatile_shot (Uncommon) | 4 | 13.61 | 1.353 |
| Block | stone_barrage (Common) | 2 | 17.05 | bulwark_blow (Epic) | 3 | 14.48 | 1.177 |
| Mined | pickaxe_flurry (Common) | 3 | 18.99 | deep_dig (Uncommon) | 4 | 18.28 | 1.039 |
| Forked | chain_fork (Common) | 2 | 18.92 | recoil_strike (Uncommon) | 4 | 18.28 | 1.035 |
| Forked | split_volley (Uncommon) | 3 | 19.46 | chain_arc (Rare) | 3 | 19.14 | 1.017 |
| Forked | chain_fork (Common) | 2 | 18.92 | chain_arc (Rare) | 3 | 19.14 | 0.989 |
| Forked | fork_spray (Common) | 2 | 17.78 | recoil_strike (Uncommon) | 4 | 18.28 | 0.973 |
| Forked | chain_fork (Common) | 2 | 18.92 | split_volley (Uncommon) | 3 | 19.46 | 0.972 |

Solid Strike and Stone Barrage over Bulwark Blow, and Gas Bump over Gas War, are the pairs that matter. Chain Fork against Chain Arc is 0.989, a Common almost matching a Rare, and Focus is what keeps the Rare from needing a buff. Split Volley against Chain Arc is two spreads at the same 3 AP, both under the Rare single-hit rate, not a Common jumping a Rare. Pickaxe Flurry against Deep Dig is 1.039. Deep Dig stays a turn-2 hit on a slow body. Do not discount it. <!-- CHECK C50 -->

### Walls, denial, and the other utilities

A wall or barrier saves its mitigation percent times one median learnable single hit of the contact it blocks, plus a heal or a Defense stage if the row has one. One hit, then the window is gone. Recharge 2 means one skipped turn, so tempo AP is printed AP plus 2. The learnable median is 5.62 per tempo-AP, which is a fraction of a 2 AP hit. That is what a one-hit partial block should cost. <!-- CHECK C-WALLS -->

| Move | AP | Contact | Cut | Value | Per tempo-AP | vs wall median | Learned |
| --- | ---: | --- | ---: | ---: | ---: | ---: | --- |
| barrier_wall | 1 | Ranged | 25% | 11.79 | 3.93 | 0.699 low | humpacked |
| vapor_barrier | 1 | Ranged | 30% | 14.15 | 4.72 | 0.84 low | — |
| blockade | 3 | Melee | 60% | 28.09 | 5.62 | 1.0 on | blockwyrm |
| ash_guard | 2 | Ranged | 35% | 23.31 | 5.83 | 1.037 on | — |
| ember_wall | 2 | Melee | 50% | 23.41 | 5.85 | 1.041 on | cinislug |
| ice_wall | 2 | Melee | 40% | 18.72 | 4.68 | 0.833 low | gilarime |
| compound_guard | 2 | Ranged | 35% | 35.64 | 8.91 | 1.585 high | cofi_lootwak, rattlestake |
| lattice_guard | 2 | Ranged | 40% | 18.87 | 4.72 | 0.84 low | — |

Blockade is the only cover that still misses turn 1. It is the Greater Wall, 60% of one melee hit, 3 AP, and it sits on the wall median. The v2 complaint that four covers spectate turn 1 is obsolete: Buffer Barrier is 1 AP, and the mid walls and barriers are 2 AP. Buffer Barrier is still type None. Block is the barrier type. This round does not retype it. Compound Barrier reads high because the Defense +1 is priced as half a chip on top of a 35% cut. That stage is the card, not a hole.

Denial, same HP units. Learned median value per printed AP is 24.57. <!-- CHECK C-DENIAL -->

| Move | Type | Rarity | AP | Value | Per AP | Learned | What was priced |
| --- | --- | --- | ---: | ---: | ---: | --- | --- |
| transaction_tax | Gas | Epic | 1 | 57.39 | 57.39 | deghoul | steal 1 |
| memory_leak | Encrypted | Legendary | 2 | 38.26 | 19.13 | keyper | tempo Speed +2 @100%, next-turn AP -2 |
| mev_extract | Bot | Rare | 2 | 76.52 | 38.26 | — | MEVExtracted ap -1 |
| multi_thread_shot | Bot | Uncommon | 2 | 1.91 | 0.96 | kitsauto | gain 1 |
| thread_lock | Bot | Legendary | 2 | 0.0 | 0 | — | — |
| bean_sip | Staked | Epic | 1 | 30.01 | 30.01 | cofi_lootwak | heal 8%, tempo Speed +1 @100%, gain 1 |
| packet_skim | Bot | Common | 1 | 38.26 | 38.26 | — | drain 1 |

Memory Leak removes 2 AP at the next turn start, which is one blanked chip (38.26) for 2 AP, plus Speed +2 that the curve prices at 0. It is on the denial scale and under Tax. Packet Skim, MEV Extract, and Thread Lock are real Bot rows in no pool. <!-- CHECK C-SKIM --> <!-- CHECK C-SKIM-POOL --> <!-- CHECK V2-22 -->

A fresh-board utility with no damage stage, no heal, and no AP opcode prices at 0 even when the opcode is real. System Reset strips statuses the target does not have yet. Gas Cloud's Accuracy and Evasion drops are tempo. AP Reserve's bank moves AP to next turn; only the +1 bonus is new output, worth one R. Fox Feint, Field Split, Isolation Tool, and the rest of that zero list are built cards whose value shows up when a status is already on the board, not in a cold price.

### Turn order

The band fight gives both sides the median per-target damage of that AP, typed as the species, accuracy certain: 26, 40, 44, and 73. Fast side is Crackett. Slow side is Kodiax. 2v2 adds Kitsauto to the fast side and Blockwyrm to the slow side. Live is the engine's Signature chart. Legacy replays the matrix asset's status id on the same advantage cells. The damage factor is 1.2 / 0.8 in both. Prime and Surge stay off. <!-- CHECK C-MARKS --> <!-- CHECK C35 --> <!-- CHECK C-CELLS -->

First-KO turn. Winner is the fast side when the cell says so. Live and legacy match in all 36 pairs, so the legacy column is omitted.

| Band | Format | HP | First KO | Fast side wins | Fight length |
| --- | --- | --- | ---: | --- | ---: |
| 1 AP (26) | 1v1 | base | 4 | yes | 4 |
| 1 AP (26) | 1v1 | taper | 5 | yes | 5 |
| 1 AP (26) | 2v2 | base | 2 | yes | 4 |
| 1 AP (26) | 2v2 | taper | 3 | yes | 5 |
| 2 AP (40) | 1v1 | base | 3 | yes | 3 |
| 2 AP (40) | 1v1 | taper | 4 | yes | 4 |
| 2 AP (40) | 2v2 | base | 2 | yes | 3 |
| 2 AP (40) | 2v2 | taper | 2 | yes | 3 |
| 3 AP (44) | 1v1 | base | 5 | yes | 5 |
| 3 AP (44) | 1v1 | taper | 5 | yes | 5 |
| 3 AP (44) | 2v2 | base | 3 | yes | 5 |
| 3 AP (44) | 2v2 | taper | 3 | yes | 5 |
| 4 AP (73) | 1v1 | base | 4 | yes | 4 |
| 4 AP (73) | 1v1 | taper | 4 | yes | 4 |
| 4 AP (73) | 2v2 | base | 2 | yes | 4 |
| 4 AP (73) | 2v2 | taper | 2 | yes | 4 |

The 2 AP chip is the fastest 1v1 kill (turn 3, turn 4 after the taper). The 3 AP band is the slowest (turn 5, and the taper does not add another). The 4 AP band kills on turn 4 in 1v1, one turn behind the chip, and on turn 2 in 2v2, tied with the chip, because both fast bodies throw 73 on the first turn they can pay. A 4 AP hit is not better than two 2 AP hits. In 2v2 it is not slower either, once both bodies are banking the same heavy.

Real kits. The attacker either clicks the 2 AP move every turn or passes until the heavy is affordable. The defender clicks their own 2 AP button. Live, base HP, then the taper's first KO.

| Attacker | Click | Move | Defender | First KO | Attacker KO | Winner | Taper first KO |
| --- | --- | --- | --- | ---: | ---: | --- | ---: |
| kodiax | chip | ore_strike | keyper cipher_shot | 2 | 2 | attacker | 2 |
| kodiax | bank | deep_dig | keyper cipher_shot | 2 | 2 | attacker | 4 |
| validape | chip | baseline_striker | kitsauto script_loop | 5 | — | defender | 6 |
| validape | bank | hammer_sync | kitsauto script_loop | 5 | — | defender | 6 |
| gilarime | chip | frost_shot | crackett seam_cut | 2 | 2 | attacker | 3 |
| gilarime | bank | cryo_ray | crackett seam_cut | 2 | 2 | attacker | 3 |
| deghoul | chip | gas_bump | kitsauto script_loop | 3 | 3 | attacker | 4 |
| deghoul | bank | volatile_shot | kitsauto script_loop | 4 | — | defender | 5 |
| forkrook | chip | fork_spray | deghoul gas_bump | 3 | — | defender | 3 |
| forkrook | bank | fork_split | deghoul gas_bump | 3 | — | defender | 3 |

Kodiax kills Keyper on turn 2 with Ore Strike, and the taper leaves that turn where it is. Deep Dig also kills on turn 2 before the taper and slips to turn 4 after it. The heavy is the cast the taper touches. The chip is the one that still ends the fight. Gilarime's Frost Shot and Cryo Ray bank are the same turn against Crackett, 2 before the taper and 3 after. Deghoul's Gas Bump wins on turn 3. Gas War loses, and the first KO is a turn later. Forkrook loses to Deghoul on turn 3 either way. The spread does not buy the bank.

Validape against Kitsauto, one seed, live, base HP. Kitsauto is faster and the move is Bot, so Drained cuts Validape's next regen from +2 to +1.

**Banking Hammer Sync.**

- t1 kitsauto script_loop -> validape 38 (134)
- t1 validape pass 2ap need 3
- t2 kitsauto script_loop -> validape 38 (96)
- t2 validape hammer_sync -> kitsauto 75 (78)
- t3 kitsauto script_loop -> validape 38 (58)
- t3 validape pass 1ap need 3
- t4 kitsauto script_loop -> validape 38 (20)
- t4 validape pass 2ap need 3
- t5 kitsauto script_loop -> validape 38 (-18)

Hammer lands once, for 75, and Validape never gets a second cast. Kitsauto's Script Loop, 38 a turn, KOs on turn 5.

**Clicking Snap Strike.**

- t1 kitsauto script_loop -> validape 38 (134)
- t1 validape baseline_striker -> kitsauto 28 (125)
- t2 kitsauto script_loop -> validape 38 (96)
- t2 validape wait 1ap
- t3 kitsauto script_loop -> validape 38 (58)
- t3 validape baseline_striker -> kitsauto 28 (97)
- t4 kitsauto script_loop -> validape 38 (20)
- t4 validape wait 1ap
- t5 kitsauto script_loop -> validape 38 (-18)

The chip also loses, on the same turn 5. Drained leaves Validape at 1 AP on the even turns, so a 2 AP move skips those turns too. The bank is not the click that wins, and it is not the click that loses harder. Hammer Sync at 3 AP is optional. Leave it there. <!-- CHECK C-HAMMER -->

## (d) Typed against typeless

Typed commons beat typeless commons on the learnable 2 AP singles. The curve does not let a typeless move borrow the attacker's type, which is the comparison the rule is about.

| Move | Type | Power | Field value | Per AP |
| --- | --- | ---: | ---: | ---: |
| precision_strike | Compressed | 34 | 36.85 | 18.42 |
| script_loop | Bot | 34 | 35.01 | 17.5 |
| gas_bump | Gas | 36 | 36.82 | 18.41 |
| baseline_striker | None | 30 | 30.76 | 15.38 |
| baseline_thrust | None | 26 | 31.43 | 15.72 |
| baseline_snipe | None | 30 | 29.36 | 14.68 |
| baseline_slam | None | 30 | 27.52 | 13.76 |
| baseline_shot | None | 26 | 26.88 | 13.44 |

Typed common singles run 35.01 to 36.85. Typeless commons run 26.88 to 31.43. Every typeless common in that table is under every typed common in it. Pulse Shot stays at power 26. No learnable rare typeless damaging move exists. The two catalog rare typeless 3 AP singles, Refined Slam at 41.11 and Overdraw Snipe at 42.21, are under a typed common 2 AP single per AP (13.7 and 14.07 against 18.41). They are in no pool. **PROPOSAL: do not buff them into a pool to force a lineup.** The chip rule is already doing the job. <!-- CHECK C-PULSE --> <!-- CHECK C-TYPED --> <!-- CHECK C05 -->

## (e) Empty and unbuilt moves

Nineteen moves have a blank CSV payload. All nineteen have an engine branch on the move id. There is no row whose card and whose code both do nothing. <!-- CHECK C-EMPTY -->

The five RV2-D6 rebuilds are in the data. Script Loop is a Bot common, power 34, 2 AP, with a ×1.15 that needs a debuff, so the fresh curve does not credit it. Viral Surge is a Meme Mythic spread, power 54, 3 AP. Wildcard Swap is a Meme common, power 33, 2 AP. Extraction Hit is a Mined rare, power 46, 2 AP, on Minefolk. Status Resistance is a rare end-of-turn self-cleanse on Hopoch. All-In is Mythic, power 100, 4 AP, recharge 2, and it drains allies rather than foes. It is in no pool. <!-- CHECK C-SCRIPT --> <!-- CHECK C-ALLIN --> <!-- CHECK C20 --> <!-- CHECK C-SCRIPT-COND -->

What is still unbuilt is a hit the card does not promise and the pool is waiting on.

| Move | Today | Pool | Proposal |
| --- | --- | --- | --- |
| `gas_cloud` | Epic Gas, 2 AP, power 0, Accuracy −1 and Evasion −1 on both foes. Balloom's signature. | Balloom | **PROPOSAL. Leave the damage at 0 this pass.** A power-36 spread, which an earlier build-out wanted, is a new AoE on a signature. Power 24 would already clear the Uncommon rate as a two-target hit. The stages match the name. Do not add a second effect. |
| `ap_reserve` | Legendary Staked, 0 AP, banks up to 5 and releases it next turn with +1. | Rattlestake | **PROPOSAL. Do not give it a power-40 hit.** A 0 AP damaging move is an uncapped rate, one action or not. `stake_line` is the damaging common. The bank stays. |
| `ember_tap`, `stake_line`, `node_tap`, `glitch_tap` | Not in the CSV. | Cinislug, Rattlestake, Validape, Kreechank, replacing a typeless common | **PROPOSAL.** Power 34, 2 AP, accuracy 95, one hit, no rider, typed to the body. See recommendation 4. |

System Reset's card still says the user skips the next action. Recharge 2 locks System Reset only. **PROPOSAL. Delete that sentence.** Grind Tax's card does not mention recharge 2. **PROPOSAL. Say it.** Both are text. Neither adds burst. <!-- CHECK V2-16 --> <!-- CHECK V2-17 -->

## (f) Proposals, ranked

| # | Proposal | Measured effect | Burst |
| --- | --- | --- | --- |
| 1 | `bulwark_blow` AP 3 → 2. Power 50. Epic. Melee Defense. | 14.48 per AP, ratio 0.605 of Rare, becomes 21.73, ratio 0.908. Turn 1 instead of turn 2. | Fills a skipped turn. Damage per cast stays 43.45. Do not raise power. |
| 2 | `transaction_tax` `StealAP:1` → `DrainAP:1`. AP 1. Epic. | Denial value 57.39 → 38.26. Deghoul stops gaining the point. | Removes tempo. Does not add damage. |
| 3 | `cryo_ray` Speed −2 chance 0.25 → 1. Power 80. AP 3. | Curve unchanged. Speed is 0 HP. The bank's turn-2 KO is already tied with Frost Shot. | No damage added. |
| 4 | Four new commons, power 34, 2 AP, no rider, replacing a typeless common. | Shelf median is 34.0. A 34 against Gas Bump's 36 is 34.77 damage, 17.39 per AP, on the Common rate of 17.78. | Those four kits hit harder on turn 1 than Pulse Shot or Snap Strike. Cinder Burst stays 3 AP. |
| 5 | Leave `volatile_shot` at 72 / 4 AP with the surcharge. | 13.61 per AP. Without the surcharge the same hit is 18.4, on the Uncommon rate. | An AP cut would be the burst. Do not make it. |
| 6 | Leave `yield_spike` at 56 / 2 AP with HODLed. | The hit is on the Legendary rate. The stage is the high outlier (38.01, ratio 1.326). | A power cut is a high-tier reopen. RV2-D1 said no. |
| 7 | Leave `chain_arc` at 28 / 3 AP. | 0.800 of Rare before Focus, inside the band after the +15% on one foe. | A power raise is a turn-2 spread. |
| 8 | Leave `cipher_burst` at 17 power, 3 AP. | 14.82 per AP, ratio 0.834. | Same reason. |
| 9 | Leave `deep_dig` at 72 / 4 AP. | The sim KO is turn 2 into Keyper, and turn 4 after the taper. Ore Strike is the click that stays on turn 2. | An AP cut makes the slow body play like the fast one. |
| 10 | Leave `hammer_sync` at 80 / 3 AP. | The bank and the chip both lose to Kitsauto on turn 5. | Do not make it 2 AP. |
| 11 | Leave `chaos_strike` at 1.5\|0.75, mean 1.125, in no pool. | Mythic, Candy only, since RV2-D8. | No pool change. |
| 12 | Leave `all_in` at Mythic 100, 4 AP, recharge 2, no pool. | Ally drain prices the cast negative (−40.36) once the bar wipe is a cost. | Do not put it in a pool. |
| 13 | System Reset and Grind Tax card text, as in (e). | No number changes. | None. |
| 14 | Do not ship the 36→28 HP taper as a cost-curve fix. | 2 AP 1v1 first KO moves from 3 to 4. Ore Strike into Keyper stays turn 2. 4 AP 2v2 stays turn 2. | The taper does not tax the chip that is already the fast kill. |
| 15 | Do not republish the power-64 spine. | Zero such rows. | Putting the damage back is a burst. |

## (g) Implementation handoff

Paste this only after Cronus accepts the proposals. Do not relitigate them. Do not widen the pass. If Cronus has not said to commit, leave the edits uncommitted. Do not push. Do not open a PR.

Do not touch `Docs/GameTheory/`, `AgentScripts/`, or `Supabase/supabase/.temp/`. Keep CRLF on every file you edit. Do not renormalize a file to LF. Re-export `gameplay-manifest.json` once, at the end, after the CSV and asset edits. Run `ApCostLadderTests` and the new tests below.

**Phase 1. Bulwark Blow, only if recommendation 1 is accepted.** `Docs/Specs/Combat/Data/Moves.csv` row `bulwark_blow` (line 209): APCost 3 → 2. Description stays a Defense hit. `Assets/Data/Combat/Moves/Move_bulwark_blow.asset` `apCost`. Test `MoveCostCurveV3Tests.BulwarkBlow_CostsTwo`: AP is 2, power is 50, rarity is Epic, attack-stat override is MeleeDef, Blockwyrm's signature is still `immutable_ledger`, and the pool is still five moves with that signature the only Legendary.

**Phase 2. Transaction Tax.** Same CSV, row `transaction_tax` (line 71): utility `StealAP:1:100%:SingleEnemy:transaction_tax` becomes `DrainAP:1:100%:SingleEnemy:transaction_tax`. Card: "Cut the target's AP by 1." Asset utility list matches. Test `MoveCostCurveV3Tests.TransactionTax_DrainsWithoutRefund`: utility is `DrainAP:1`, AP is 1, rarity is Epic, Deghoul's pool still has Tax as the unique top rarity.

**Phase 3. Cryo Ray.** Row `cryo_ray` (line 203): stage `Speed:-2:0.25:false` becomes `Speed:-2:1.0:false`. Card says the slow is certain. Asset stage matches. `ApCostLadderTests` already expects cryo_ray and hammer_sync at "3" (lines 497–498). Do not change those. Test `MoveCostCurveV3Tests.CryoRay_SpeedDropIsCertain`: stage is Speed −2 at chance 1, AP is 3, power is 80, Gilarime's signature is still the only Legendary.

**Phase 4. Four commons.** New CSV rows, then new `Move_*.asset` files, then `SpeciesMovePools.csv`:

| MoveId | Type | Category | Rarity | Power | AP | Accuracy | Hits | Targeting | Replaces | Pool stays |
| --- | --- | --- | --- | ---: | ---: | ---: | --- | --- | --- | --- |
| ember_tap | Burned | DamagingRanged | Common | 34 | 2 | 95 | 1–1 | SingleEnemy | baseline_shot on cinislug | ember_wall is the only Legendary |
| stake_line | Staked | DamagingRanged | Common | 34 | 2 | 95 | 1–1 | SingleEnemy | baseline_shot on rattlestake | ap_reserve is the only Legendary |
| node_tap | Node | DamagingMelee | Common | 34 | 2 | 95 | 1–1 | SingleEnemy | baseline_striker on validape | hammer_sync is the only Legendary |
| glitch_tap | Glitched | DamagingMelee | Common | 34 | 2 | 95 | 1–1 | SingleEnemy | baseline_striker on kreechank | bug_payoff is the only Epic |

No rider, no status, no recharge. Reimport pools so the species assets follow the CSV. Test `MoveCostCurveV3Tests.TypedCommons_MatchTheShelf`: each new row is power 34, AP 2, Common, the named type; each pool still has five moves; each signature is still the unique top rarity; `cinder_burst` is still AP 3.

**Phase 5. Cards.** `system_reset` description drops "skip your next action." Utility stays `StripAllStatuses`, AP stays 3, recharge stays 2. `grind_tax` description states recharge 2, keeps `BOSS_ONLY`, and stays out of every pool. Test `MoveCostCurveV3Tests.Cards_MatchTheClock` for both sentences.

**Phase 6. Manifest.** Re-export `gameplay-manifest.json` once. Do not edit it by hand.

Acceptance, beyond the new tests: `ApCostLadderTests` passes with hammer_sync and cryo_ray still "3" and all_in still Mythic. Learn-pool rarity breaks stay 0. No file under `Docs/GameTheory/`, `AgentScripts/`, or `Supabase/supabase/.temp/` changes. CRLF preserved.

## (h) Backlog, beside the other rounds

Six items, in the order they should land. All **PROPOSAL** except the first, which is already in the tree.

| # | Item | Why this order |
| --- | --- | --- |
| 1 | Signature-live handoff. Already in this snapshot: no mode field, one reaction per attacker, Backlash applies nothing, the Drained chip reads REGEN CUT, Prime and Surge off. Do not run that handoff again. <!-- CHECK C-DRAINED-CHIP --> | The cost curve was measured on the live chart. Redoing it would churn tests for a zero TTK delta. |
| 2 | Streamline leftovers that are still text or data, not a second chemistry flag. Gas War's card and the surcharge stay, per RV2-D3. System Reset and Grind Tax cards are phase 5 above. | Card lies are cheaper than another balance pass, and they do not touch damage. |
| 3 | This curve's phases 1–4: Bulwark Blow, Tax, Cryo Ray, the four commons. | The AP and the missing typed buttons. No power raise on a heavy. |
| 4 | Burst ceiling. Do not add the soft attack ratio in the same patch as phase 1. Bulwark Blow filling turn 1 is already a tempo gain. A ratio change on top of it moves every hit. | The 4 AP 2v2 band already first-KOs on turn 2. The ceiling work should not land in the same commit as a new turn-1 Epic. |
| 5 | HP taper. Do not ship it as the fix for short fights. It slows 1 AP and 2 AP mirror bands by about one turn and leaves Ore Strike's turn-2 KO of Keyper in place. | Survivability wants the chip slowed. This taper slows the heavy. |
| 6 | AI v3, after Tax is a drain if phase 2 lands. Utility still leads with category, and the trace shows Drained, not the personality, deciding Validape's even turns. | Teaching the bot a steal that is about to become a drain wastes the pass. |

Type-chemistry v3's four commons are item 3, not a separate chart edit. The 57 advantage arrows stay. Meme stays with no cells.

## (i) Questions only Cronus can answer

| # | Question | Suggested default | What it blocks |
| --- | --- | --- | --- |
| 1 | Bulwark Blow to 2 AP, power 50, knowing Blockwyrm acts on turn 1? | Yes. Do not raise power in the same pass. | Phase 1. |
| 2 | Transaction Tax from steal to drain? | Yes. Gas keeps a 1 AP denial. The point is not refunded. | Phase 2. |
| 3 | Cryo Ray's Speed −2 from 25% to certain? | Yes. Power and AP stay. | Phase 3. |
| 4 | Ship the four power-34 commons, knowing those kits get shorter? | Yes. 34 is the measured common shelf. Cinder Burst stays 3 AP. | Phase 4. |
| 5 | Reopen Gas War's surcharge? | No. RV2-D3 kept it. An AP cut is a 72-power turn-1 hit. | Nothing, if the default holds. |
| 6 | Give Gas Cloud or AP Reserve a damaging hit? | No. Cloud keeps the stage drops. Reserve keeps the bank. `stake_line` is Rattlestake's hit. | A Balloom or Rattlestake power edit. |
| 7 | Ship the 36→28 HP taper with this pass? | No. It does not move Ore Strike into Keyper off turn 2, and it does slow the 4 AP bank. | Species HP. |
| 8 | Cut Yield Spike or turn Focus off to flatten Chain Arc? | No to both. High-tier power stays. Focus is what makes the 3 AP spread fair. | Those two rows. |

## Check tally

Source: `move_cost_curve_v3_check.py` against the unzipped snapshot. Pass 98, fail 0, claims 98.

| Id | Result | Evidence |
| --- | --- | --- |
| C01 | PASS | Moves.csv rows=214 unique=214 file Docs/Specs/Combat/Data/Moves.csv |
| C02 | PASS | damaging power>0 = 82; passive = 30 |
| C03 | PASS | non-passive AP census 0:4, 1:53, 2:90, 3:28, 4:8, 6:1 |
| C04 | PASS | rarity census Common:63, Uncommon:44, Rare:44, Epic:30, Legendary:22, Mythic:11 |
| C05 | PASS | power-64 acc-95 1-hit 2-AP rows=0 [] |
| C06 | PASS | 4 AP non-passive (8): volatile_shot, ember_shower, fork_split, recoil_strike, deep_dig, automation_burst, shard_scatter, all_in |
| C07 | PASS | 5 AP non-passive count=0 [] |
| C08 | PASS | 6 AP non-passive=['grind_tax'] |
| C10 | PASS | move asset vs CSV mismatches=0 missing_assets=0 |
| C11 | PASS | regen +2 cap 10 CombatConstants.cs:10,11 |
| C35 | PASS | chemistry 1.2/0.8 CombatConstants.cs:24,25 |
| C-STAB-CONST | PASS | STAB constant 1.2 exists but is gated CombatConstants.cs:23 |
| C-FACTOR | PASS | progression damage factor 1 CombatConstants.cs:28 |
| C14 | PASS | power 0 returns 0 before the attack-stat override DamageCalculator.cs:98 |
| C-INHERIT | PASS | typeless moves inherit attacker.primaryType DamageCalculator.cs:548 |
| C-CRIT | PASS | base crit 0.0625 DamageCalculator.cs:356 |
| C-STAB-OFF | PASS | enableStab false in code gate DamageCalculator.cs:397 and CombatResolverConfig_Default.asset enableStab: 0 |
| C-NO-MODE | PASS | CombatResolverConfigSO has no chemistryOutputMode field (search line None) |
| C-MARKS | PASS | enableChainMarks defaults false CombatResolverConfigSO.cs:63 |
| C-DRAINED-CHIP | PASS | Drained chip wording is REGEN CUT CombatEffectChipFormatter.cs:417 |
| C-SIG | PASS | SignatureChemistryRules is one type, one reaction TypeChemistryMatrixSO.cs:189 |
| C-BACKLASH | PASS | Backlash returns Retired and applies nothing TypeChemistryMatrixSO.cs:91 |
| C-MEME-CODE | PASS | TryGetSignature has no Meme case; default returns false |
| C34 | PASS | chemistry asset cells where Meme is attacker or defender: 0 |
| C-CELLS | PASS | advantage cells in TypeChemistryMatrix.asset: 57 |
| C-WEIGHTS | PASS | ProgressionConfig_Default.asset moveLearnRarityWeights 1000,625,375,163,66.1,17.7 |
| C12 | PASS | recharge counts the granting turn's end tick CombatResolver.cs:1989 |
| C-PULSE | PASS | baseline_shot line 5 ok |
| C-HAMMER | PASS | hammer_sync line 201 ok |
| C-CRYO | PASS | cryo_ray line 203 ok |
| C-ALLIN | PASS | all_in line 194 ok |
| C-GASWAR | PASS | volatile_shot line 72 ok |
| C-BULWARK | PASS | bulwark_blow line 209 ok |
| C-TAX | PASS | transaction_tax line 71 ok |
| C-SKIM | PASS | packet_skim line 213 ok |
| C-ORE | PASS | ore_strike line 134 ok |
| C-LEAN | PASS | lean_hit line 156 ok |
| C-RAPID | PASS | rapid_strike line 117 ok |
| C-FORK | PASS | fork_split line 118 ok |
| C-DEEP | PASS | deep_dig line 136 ok |
| C-CINDER | PASS | cinder_burst line 107 ok |
| C-SCRIPT | PASS | script_loop line 166 ok |
| C-GASCLOUD | PASS | gas_cloud line 74 ok |
| C54 | PASS | Gas War utility still has surcharge line 72: NextMoveAPSurcharge:1:100%:Self:gas_war |
| C53 | PASS | Transaction Tax still steals line 71: StealAP:1:100%:SingleEnemy:transaction_tax |
| C-CRYO-SLOW | PASS | Cryo Ray Speed -2 at 25% line 203: Speed:-2:0.25:false |
| C19 | PASS | All-In spends the bar and drains allies line 194 |
| C20 | PASS | All-In holders=[] |
| C-CHAOS | PASS | Chaos Strike random line 171 mean 1.125 |
| C-SKIM-POOL | PASS | Packet Skim holders=[] |
| C-KIT-POOL | PASS | Kitsauto flagship fox_feint learn ['multi_thread_shot', 'script_loop', 'refined_striker'] excl ['fox_feint', 'blade_flurry'] |
| C-BALL-SIG | PASS | Balloom flagship gas_cloud line 22 |
| C-KREE-SIG | PASS | Kreechank flagship bug_payoff |
| C42 | PASS | Deghoul ['transaction_tax', 'volatile_shot', 'gas_bump', 'slipstream', 'baseline_striker'] Balloom ['gas_cloud', 'volatile_shot', 'gas_bump', 'slipstream', 'baseline_slam'] |
| C38 | PASS | learn-pool rarity-tier breaks=0 |
| C-BOARD-MID | PASS | mid median board hp 136 ma 60 md 54 ra 56 rd 50 spd 59 |
| C-BOARD-LATE | PASS | late median board hp 172 ma 70 md 63 ra 64 rd 59 spd 67 |
| C-CHIP | PASS | learnable 2 AP single chip mid=38.26 R=19.13 late chip=38.0 R=19.0 |
| C-FIT | PASS | typed learnable mid field tempo-VPA by rarity Common:17.78(n=12), Uncommon:18.28(n=7), Rare:23.92(n=9), Epic:20.46(n=2), Legendary:28.67(n=5), Mythic:None(n=0) |
| C-TYPED | PASS | typeless-beats-typed-median violations=0; rare-typeless vs typed-common catalog cells=0 |
| C50 | PASS | same-type per-AP rivals n=9 |
| C-EMPTY | PASS | csv-blank=19 engine-backed=19 no-engine=0 [] |
| C-WALLS | PASS | block windows=8 learnable median tempo-VPA=5.62 |
| C-DENIAL | PASS | AP-economy moves=20 learned median VPA=24.57 |
| V2-01 | PASS | fixed: remaining rows=0 |
| V2-02 | PASS | obsolete: 4 AP is now 8 (volatile_shot, ember_shower, fork_split, recoil_strike, deep_dig, automation_burst, shard_scatter, all_in); hammer_sync and cryo_ray are 3 AP |
| V2-03 | PASS | still true: still the rule CombatConstants.cs:10; this was a fact, not a defect |
| V2-04 | PASS | obsolete: Rare learnable tempo-VPA median is now 23.92 (n=9); RV2-D1 trimmed the 2 AP rares |
| V2-05 | PASS | obsolete: learnable tempo-VPA medians now AP1 21.15 AP2 18.92 AP3 19.06 AP4+ 18.28 |
| V2-06 | PASS | still open: volatile_shot tempo_vpa=13.61 utility still NextMoveAPSurcharge |
| V2-07 | PASS | still open: bulwark ap=3 tempo_vpa=14.48 epic k=20.46 |
| V2-08 | PASS | obsolete: turn-1 covers (AP<=2) now ['barrier_wall', 'vapor_barrier', 'ash_guard', 'ember_wall', 'ice_wall', 'compound_guard', 'lattice_guard']; still waiting until turn 2: ['blockade'] |
| V2-09 | PASS | still open: utility StealAP:1:100%:SingleEnemy:transaction_tax holders ['deghoul']; Packet Skim is no longer in a pool |
| V2-10 | PASS | still open: stages Speed:-2:0.25:false; cryo is now 3 AP / 80, Frost Shot is 46/2 |
| V2-11 | PASS | obsolete: RV2-D2 landed: hammer_sync is 3 AP power 80 line 201 |
| V2-12 | PASS | still true: deep_dig power 72 ap 4 holders ['kodiax'] |
| V2-13 | PASS | still true: mean 1.125 holders [] |
| V2-14 | PASS | obsolete: row remains line 213 but holders=[]; Kitsauto now learns script_loop |
| V2-15 | PASS | still true: spine rows=0 |
| V2-16 | PASS | still open: desc=Strip all target buffs and debuffs; skip your next action. recharge=2 |
| V2-17 | PASS | still open: recharge=2 desc has recharge=False |
| V2-18 | PASS | still true: civet_beam ap=2 holders=['cofi_lootwak'] |
| V2-19 | PASS | still true: ap=2 rarity=Legendary stages=Speed:2:1.0:true holders=['keyper'] |
| V2-20 | PASS | still open: now named Buffer Barrier type None ap 1 line 42 |
| V2-21 | PASS | still true: quick_lunge holders=[] |
| V2-22 | PASS | still true: mev holders=[] thread holders=[] |
| V2-23 | PASS | obsolete: RV2-D4 landed in the CSV: Mythic power 100 ap 4 holders=[] |
| V2-24 | PASS | obsolete: Frost Shot is no longer at or above Cryo Ray per AP |
| V2-25 | PASS | still open: ap=3; open AP is 2, so 3 AP waits until turn 2 |
| C-TAPER | PASS | taper low keyper 102 +36.0% -> 139; high blockwyrm 168 +28.0% -> 215 |
| C59 | PASS | learnable damaging moves that miss turn 1: ['bulwark_blow', 'chain_arc', 'cinder_burst', 'cipher_burst', 'cryo_ray', 'deep_dig', 'fork_split', 'hammer_sync', 'pickaxe_flurry', 'recoil_strike', 'split_volley', 'volatile_shot'] |
| C-SHELF | PASS | typed common 2 AP single powers=[33, 34, 34, 36] median=34.0 |
| C-NOTAPS | PASS | ember_tap, stake_line, node_tap, glitch_tap are not in Moves.csv |
| C09 | PASS | move_ap.ts is not in this snapshot; CSV is the cost source |
| C-PLAY | PASS | playable non-boss non-ghost=17 bosses=['cofi_lootwak'] ghosts=['ghost'] |
| C33 | PASS | priority damaging=['baseline_jab', 'quick_lunge', 'rapid_strike'] |
| C-CLOUD-BLANK-DMG | PASS | Gas Cloud is Epic signature with power 0 and stage utility line 74 |
| C-SCRIPT-COND | PASS | script_loop bonus needs a debuff, so the fresh-turn curve does not credit the 1.15 |

Re-run: `python3 move_cost_curve_v3_check.py <snapshot> MOVE_COST_CURVE_V3_ANALYSIS.md` then `python3 move_cost_curve_v3_sim.py <snapshot>`. The check prints PASS/FAIL per claim and confirms every check marker in this file. The sim is one deterministic fight per cell.
