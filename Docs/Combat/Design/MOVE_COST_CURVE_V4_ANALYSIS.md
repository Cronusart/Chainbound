# Move cost curve, v4

Proposals only, except where master V3 already decided the point. Nothing here is applied. The source of truth is the snapshot `chainbound_combat_snapshot_slim_20261103_0016` (local tree, 2026-11-03 about 12:16 AM CST, uncommitted work included). The repo checkout was not used. `Docs/GameTheory/` was not read.

Checker: 59 claims, 0 failing, against that snapshot. A check id in the text is the matching row in the tally. Sim seed 20261103. The fight clock is the published package N clock: roll 0.925, no separate crit, signature chemistry, one action per active body. The curve prices the mean of the 0.85–1.0 roll and the 6.25% crit. Those are different instruments, and each number below names which one produced it.

## (a) Headline

On the package N mid board the learnable typed curve, with a spread counted on both foes and a priority premium when the holder would otherwise act second, sits at 17.79 value per tempo-AP for Common (n=12), 20.58 for Uncommon (n=5), 23.91 for Rare (n=8), and 28.68 for Legendary (n=5). Epic has two learnable hits, so it is judged against Rare. Mythic has none in a wild pool. The board is HP 157, melee 60/54, ranged 56/50, speed 59. Core HP equals that HP because the mid build takes no HP picks. <!-- CHECK C-FIT --> <!-- CHECK C-BOARD-MID --> <!-- CHECK C-HP-N -->

By AP the typed ladder is 25.67 at 1 AP (n=1), 20.59 at 2 AP (n=20), 19.03 at 3 AP (n=8), and 23.01 at 4 AP and up (n=3). The 4 AP figure is three cards and the middle one is Deep Dig with its Defense +1 already on the row. The 3 AP band is still the flat part of the sheet. The fight clock is the test of whether that sheet rate arrives. <!-- CHECK C-DEEP -->

Across 48 chip-versus-heavy cells, the heavy records the earlier attacker KO in 14, the same turn in 24, and a later turn or no attacker KO in 10. Mid 1v1: kodiax chip ore_strike t2 attacker, heavy deep_dig t2 attacker; validape chip baseline_striker t6 defender, heavy hammer_sync t6 defender; gilarime chip frost_shot t2 attacker, heavy cryo_ray t3 attacker; deghoul chip gas_bump t4 attacker, heavy volatile_shot t5 defender; forkrook chip fork_spray t3 defender, heavy fork_split t3 defender; blockwyrm chip stone_barrage t4 attacker, heavy bulwark_blow t3 attacker; humpacked chip lean_hit t3 defender, heavy zipped_strikes t3 defender; crackett chip baseline_jab t3 defender, heavy seam_cut t2 attacker. <!-- CHECK S04 -->

The package N baseline reproduces. By-turn-2 KOs are 1v1 104/272 / 90/272 / 52/272 and 2v2 240/272 / 232/272 / 202/272, which is the published .382 / .331 / .191 and .882 / .853 / .743. <!-- CHECK S01 -->

The six 1 AP moves plus `core_drill` at 10%, layered on and not in the CSV, land at 1v1 early 104/272 (+0), 1v1 mid 90/272 (+0), 1v1 late 52/272 (+0), 2v2 early 242/272 (+2), 2v2 mid 230/272 (-2), 2v2 late 202/272 (+0). Mid and late stay at or under the baseline. Early 2v2 is the reported cell that moves, by two fights. A +/-3% damage jitter on four seeds, 20261103 through 20261106, puts 6 of 8 cells over the point estimate. The hottest is 1v1 mid seed 20261103 at +4 KOs. The gate is the unjittered clock, and that clock matches the published counts. <!-- CHECK S02 --> <!-- CHECK S06 -->

The decided WP8 rows are not in `Moves.csv` or the move assets. The six 1 AP moves and `core_drill` at 10% were layered onto this clock as Candy buttons. `lossless_spark`, `trickle_charge`, `backtrace`, `double_spend_guard`, `keepalive`, and the Crystal Focus gate are absent the same way. A 0-cost move still pays Taxed, because `GetEffectiveApCost` adds the surcharge before the zero floor. <!-- CHECK C-WP8-ABSENT --> <!-- CHECK C-ZERO-TAX --> <!-- CHECK C-CRYSTAL-UNGATED -->

### Top 5

1. **PROPOSAL. Leave Cipher Burst at 3 AP, power 17.** It is 0.833 of the Common rate, just outside the band. Cutting it to 2 AP puts the multi-hit on turn 1 and raises a gated by-turn-2 count. The low rate is the price of keeping that hit off turn 1. <!-- CHECK S03 -->
2. **DECIDED, not in this snapshot. Add the six 1 AP moves and `core_drill` at 10% as Candy, with no pool edits.** Gated cells are a pass. Early 2v2 is two KOs over the reported baseline, and mid 2v2 is two under. Presses: packed_shot 0, ember_flick 0, splinter_shot 0, stake_tap 80, quick_shot 76, twin_tap 148, core_drill 0. Lossless Spark and Trickle Charge stay report-only, the way D-02 already classed them. <!-- CHECK S02 -->
3. **DECIDED, not in this snapshot. A 0-cost move ignores Taxed and ignores a drain to 0.** Today the surcharge is added first, so Taxed turns `ap_boost`, `fuel_surge`, `ap_reserve`, and a gated spark into a 1 AP action, and that action fizzles at 0 AP. A body that empties a 2 AP bar on turn 1 is at 0 AP after Leak on turn 2, and the spark is the cast. A 1 AP click leaves a point, Leak takes the bar from 3 to 1, and the jab still fires. <!-- CHECK C-ZERO-TAX --> <!-- CHECK S05 -->
4. **PROPOSAL. Do not retune Bulwark Blow, Gas War, Chain Arc, Yield Spike, Deep Dig, Hammer Sync, Fork Split, or Cinder Burst.** D-24, D-18, D-22, and D-19 already set those cards. The tempo table is where a heavy earns its turn, and a power raise is not the lever.
5. **PROPOSAL. System Reset's card drops the skipped-action sentence. The six blank support rows stay, with no new damage.** Recharge already locks only System Reset. The blank rows are live in code. Pulling them, or giving Gas Cloud a hit, is a different move. <!-- CHECK C-RESET-CARD --> <!-- CHECK C-EMPTY -->

## (b) Verification

Pass 59, fail 0, claims 59. Sim pass 6, fail 0, claims 6.

Package N is stored on the species. Playable `baseMaxHP` is the half taper of `rawBaseMaxHP`, +18% at 102 down to +14% at 168, bosses excluded. Keyper is 120 from 102. Blockwyrm is 192 from 168. Cofi stays 168. Ghost stays 0. Cycle auto HP is 5% of the raw base. The HP pick is 3%. Keyper late, two HP picks, is 157 effective and 151 Core. Blockwyrm late is 249 effective and 239 Core. Heals in the curve read Core. A percent-of-max hit reads full HP. <!-- CHECK C-HP-ANCHOR --> <!-- CHECK C-HP-LATE --> <!-- CHECK C-PICK-3 --> <!-- CHECK C-AUTO-5 --> <!-- CHECK C-PICK-CONST -->

The catalog is 214 moves, 82 with power above 0, 30 passives. Assets match the CSV on power, AP, accuracy, hits, recharge, and rarity, 0 mismatches. Non-passive costs: 0 AP × 4, 1 AP × 54, 2 AP × 89, 3 AP × 28, 4 AP × 8, 6 AP × 1. <!-- CHECK C01 --> <!-- CHECK C02 --> <!-- CHECK C03 --> <!-- CHECK C10 --> <!-- CHECK C06 --> <!-- CHECK C08 --> <!-- CHECK C-NO-5 -->

Decided rows already on the sheet: Transaction Tax drains 1, Cryo Ray's slow is certain, Bulwark Blow is 3 AP power 50 striking with Defense, Deep Dig is 72 / 4 AP with Defense +1, Hammer Sync is 80 / 3 AP, Cinder Burst is 3 AP, Fork Split is 56 / 4 AP, Memory Leak recharges 2, AP Router is 1 AP and gives 2 with recharge 2. <!-- CHECK C-TAX --> <!-- CHECK C-CRYO --> <!-- CHECK C-BULWARK --> <!-- CHECK C-DEEP --> <!-- CHECK C-HAMMER --> <!-- CHECK C-CINDER --> <!-- CHECK C-FORK --> <!-- CHECK C-LEAK --> <!-- CHECK C-ROUTER -->

Low AP Burst is still Speed +3. D-28 decided Gain AP +1. That payload is not on the row. Crystal Focus is a 0 AP heal with no gate. The zero-AP condition is not in the eligibility service. <!-- CHECK C-LOWBURST --> <!-- CHECK C-CRYSTAL --> <!-- CHECK C-ZERO-GATE-ABSENT -->

Recharge stamps `turnsRemaining` with the authored value, and the cast turn's end tick consumes one. The player-facing skip is authored recharge minus 1. Memory Leak at recharge 2 is one full turn of regen without Leak, which is D-11. Fee Collector runs at pre-selection turn start, after the OwnerTurnStart window. Regen is the `TurnRegen` gain inside the turn-start status pass, and a Drained body loses 1 of the +2. <!-- CHECK C12 --> <!-- CHECK C-FEE --> <!-- CHECK C-LEAK-WINDOW --> <!-- CHECK C-REGEN-ORDER --> <!-- CHECK C11 -->

Learn-pool rarity breaks: 0. Seventeen playable non-boss bodies. Advantage cells: 57. Meme cells: 0. STAB is off. Crit base is 6.25%. <!-- CHECK C38 --> <!-- CHECK C-PLAY --> <!-- CHECK C-CELLS --> <!-- CHECK C-MEME --> <!-- CHECK C-STAB-OFF --> <!-- CHECK C-CRIT -->

## (c) The curve

### How a move is priced

Mid is Cycle 2, IV 0, no picks, on the tapered base. Late is Cycle 5, IV +5, two HP picks, two picks on the higher attack, one pick on that defense. Early is the raw tapered base with no Cycle. The 2 AP chip is the median expected damage of learnable 2 AP singles, 37.83 on 25 moves. One AP of output, R, is half of that, 18.92. A damage-stat stage is half a chip, once, times its chance. A priority move adds the chance the holder is slower than the other playable body, times the smaller of this hit and one chip. That chance is 0.4963 across the 272 ordered pairs, and it is computed per holder when the move is in a wild pool. Speed, accuracy, and evasion stages stay at 0 HP. The sim is where a slow lands. <!-- CHECK C-CHIP --> <!-- CHECK C-PSECOND -->

An action-time drain of at least 1 enemy AP is worth one chip, plus 0.6 R per extra point. A gain is 1 R per point. A self surcharge is minus 1 R. Recharge's skipped turns are max(0, authored recharge − 1). Tempo AP is the printed cost plus skipped turns times 2. Under Drained the regen is +1, so a 2 AP move waits until turn 2, a 3 AP move until turn 3, and a 4 AP move until turn 4. That extra wait times 2 is the drain column. It is not folded into the rarity fit. A 1 AP move has no extra wait.

Type is a column. The fit does not bake the 1.2 / 0.8 chart in, so a wide matchup is not an AP outlier. Typeless moves do not borrow a type on this sheet. The fight clock does, because the resolver gives a typeless move the attacker's type. <!-- CHECK C-INHERIT --> <!-- CHECK C-STAB-GATE -->

k is the median tempo value per AP, priority included, of learnable typed damaging moves in that rarity. A move more than 15% off k is an outlier when the rarity has at least four such moves. Epic is compared with Rare. Cofi's moves are off this fit. The wild curve is the seventeen playable bodies.

### Fit

| Rarity | Mid n | Mid k | Late k | Outliers, mid |
| --- | ---: | ---: | ---: | --- |
| Common | 12 | 17.79 | 17.23 | cipher_burst low 0.833 |
| Uncommon | 5 | 20.58 | 19.93 | volatile_shot low 0.664 |
| Rare | 8 | 23.91 | 23.66 | chain_arc low 0.801 |
| Epic | 2 | 20.45 | 20.45 | — |
| Legendary | 5 | 28.68 | 27.79 | yield_spike high 1.321 |
| Mythic | 0 | — | — | — |

| AP | Typed n | Typed k | All learnable n | All learnable k |
| --- | ---: | ---: | ---: | ---: |
| 1 | 1 | 25.67 | 2 | 23.23 |
| 2 | 20 | 20.59 | 26 | 18.91 |
| 3 | 8 | 19.03 | 8 | 19.03 |
| 4+ | 3 | 23.01 | 3 | 23.01 |

Late does not move the outlier set. Common goes from 17.79 to 17.23, Rare from 23.91 to 23.66, Legendary from 28.68 to 27.79.

### Outliers

| Move | Rarity | AP | Per AP | Reference | Ratio | Call |
| --- | --- | ---: | ---: | --- | ---: | --- |
| bulwark_blow | Epic | 3 | 14.48 | Rare 23.91 | 0.606 | leave, decided |
| volatile_shot | Uncommon | 4 | 13.67 | Uncommon 20.58 | 0.664 | leave, decided |
| yield_spike | Legendary | 2 | 37.9 | Legendary 28.68 | 1.321 | leave, decided |
| chain_arc | Rare | 3 | 19.14 | Rare 23.91 | 0.801 | leave, decided |
| cipher_burst | Common | 3 | 14.82 | Common 17.79 | 0.833 | leave, the grid shortens |

Bulwark Blow at 14.48 is 0.606 of the Rare rate. D-24 keeps it at 3 AP and power 50. Gas War at 13.67 carries the surcharge D-18 left in place, and a power raise is closed. Chain Arc at 19.14 is 0.801 of Rare before Focus; the +15% on a real spread is the rider, and this round does not add power. Yield Spike's hit is the Legendary rate and the HODLed Defense stage is the rest of the 37.9. That stage stays. <!-- CHECK C-BULWARK --> <!-- CHECK C-GASWAR -->

Same-type rivals, a lower rarity at the same or lower AP and at least 95% of the higher card:

| Type | Lower | AP | Per AP | Higher | AP | Per AP | Ratio |
| --- | --- | ---: | ---: | --- | ---: | ---: | ---: |
| Gas | gas_bump (Common) | 2 | 18.41 | volatile_shot (Uncommon) | 4 | 13.67 | 1.347 |
| Block | stone_barrage (Common) | 2 | 17.05 | bulwark_blow (Epic) | 3 | 14.48 | 1.177 |
| Forked | split_volley (Uncommon) | 3 | 19.46 | chain_arc (Rare) | 3 | 19.14 | 1.017 |
| Forked | chain_fork (Common) | 2 | 18.91 | chain_arc (Rare) | 3 | 19.14 | 0.988 |
| Forked | chain_fork (Common) | 2 | 18.91 | split_volley (Uncommon) | 3 | 19.46 | 0.972 |

<!-- CHECK C50 -->

### Typed against typeless

Same rarity, same AP, learnable singles. A typeless card has to sit under the typed floor of that shelf. <!-- CHECK C-TYPED -->

| Move | Type | Rarity | Power | Per AP |
| --- | --- | --- | ---: | ---: |
| chain_fork | Forked | Common | 12 | 18.91 |
| blade_flurry | Bot | Common | 12 | 18.91 |
| precision_strike | Compressed | Common | 34 | 18.43 |
| gas_bump | Gas | Common | 36 | 18.41 |
| zipped_strikes | Compressed | Common | 17 | 17.79 |
| frost_shards | Frozen | Common | 11 | 17.52 |
| script_loop | Bot | Common | 34 | 17.5 |
| stone_barrage | Block | Common | 13 | 17.05 |
| baseline_thrust | None | Common | 26 | 15.69 |
| baseline_striker | None | Common | 30 | 15.38 |
| baseline_snipe | None | Common | 30 | 14.68 |
| baseline_slam | None | Common | 30 | 13.76 |
| baseline_shot | None | Common | 26 | 13.44 |
| refined_striker | None | Uncommon | 40 | 19.34 |

Rare typeless singles are not in a wild pool. Refined Slam is 13.7 per AP and Rail Spike is 14.07, both under the typed Common rate of 17.79. A rare typeless card sits with a typed common, under it on this board. **PROPOSAL: leave both out of every pool.** <!-- CHECK C-TYPED -->

### 1 AP shelf and the decided kit

| Move | Where | Type | Rarity | AP | Power | Field | Per AP |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: |
| baseline_jab | catalog | None | Common | 1 | 16 | 20.78 | 20.78 |
| rapid_strike | catalog | Forked | Rare | 1 | 24 | 24.69 | 24.69 |
| lean_hit | catalog | Compressed | Rare | 1 | 25 | 25.67 | 25.67 |
| packed_shot | decided, not in the CSV | Compressed | Uncommon | 1 | 19 | 19.84 | 19.84 |
| ember_flick | decided, not in the CSV | Burned | Common | 1 | 17 | 17.78 | 17.78 |
| splinter_shot | decided, not in the CSV | Shard | Uncommon | 1 | 19 | 19.84 | 19.84 |
| stake_tap | decided, not in the CSV | Staked | Common | 1 | 17 | 17.65 | 17.65 |
| quick_shot | decided, not in the CSV | None | Common | 1 | 16 | 16.72 | 16.72 |
| twin_tap | decided, not in the CSV | None | Common | 1 | 8 | 17.02 | 17.02 |
| lossless_spark | decided, not in the CSV | Compressed | Legendary | 0 | 32 | 32.76 | — |
| core_drill | decided, not in the CSV | Mined | Epic | 1 | 10% HP | 15.2 | 15.2 |

`core_drill` is 10% of full HP, half-up, then accuracy 95, with attack, defense, the roll, crits, and chemistry skipped. On the mid effective HP of 157 that is 15.2. On the late effective HP of 188 it is 18.05. Quick Jab is 16.62 before its priority premium. Lean Hit is 25.67. The drill is under both on the median body. <!-- CHECK C-DRILL --> <!-- CHECK C-JAB --> <!-- CHECK C-LEAN --> <!-- CHECK C-RAPID -->

Kodiax clicking `core_drill` versus Ore Strike, same clock damage, no wall. The drill is the bigger hit in 0 of 9 band-and-foe cells. Mid: blockwyrm drill 19.95 on 209.0 HP, Ore Strike 32.3; keyper drill 12.35 on 130.0 HP, Ore Strike 85.5; crackett drill 13.3 on 142.0 HP, Ore Strike 49.4. On the full WP8 grid the drill was pressed 0 times.

Packed Shot and Splinter Shot at power 19 are 19.84 per AP, under the typed 2 AP rate of 20.59. Ember Flick is 17.78 and Stake Tap is 17.65, on the Common rate of 17.79. Quick Shot, typeless, is 16.72. Twin Tap, typeless, two hits of 8, is 17.02. Both sit under the typed Common floor. Lossless Spark priced as if it cost 1 AP is 32.76. At 0 AP the rate is unbounded, which is why the gate and the report-only D-02 class exist.

### Walls and denial

| Move | AP | Contact | Cut | Value | Per tempo-AP | Learned |
| --- | ---: | --- | ---: | ---: | ---: | --- |
| barrier_wall | 1 | Ranged | 25% | 9.75 | 3.25 | yes |
| vapor_barrier | 1 | Ranged | 30% | 11.7 | 3.9 | no |
| blockade | 3 | Melee | 60% | 22.7 | 4.54 | yes |
| ash_guard | 2 | Ranged | 35% | 21.5 | 5.38 | no |
| ember_wall | 2 | Melee | 50% | 18.91 | 4.73 | yes |
| ice_wall | 2 | Melee | 40% | 15.13 | 3.78 | yes |
| compound_guard | 2 | Ranged | 35% | 32.57 | 8.14 | yes |
| lattice_guard | 2 | Ranged | 40% | 15.6 | 3.9 | no |

A wall saves its cut times one median learnable 2 AP hit of the contact it blocks, plus a heal off Core HP or a Defense stage. Recharge 2 adds one skipped turn, so tempo AP is the printed cost plus 2. These rates sit far under a damaging click. That is what a one-hit partial block should cost. Blockade is the cover that still misses turn 1.

| Move | AP | Field | Per tempo-AP | Learned | What was priced |
| --- | ---: | ---: | ---: | --- | --- |
| transaction_tax | 1 | 37.83 | 37.83 | yes | drain 1 |
| memory_leak | 2 | 37.83 | 9.46 | yes | tempo Speed +2 @100%; next-turn AP -2 |
| ap_reserve | 0 | 18.92 | — | yes | bank bonus +1 |
| multi_thread_shot | 2 | 41.23 | 20.61 | yes | gain 1 |
| bean_sip | 1 | 31.48 | 10.49 | no | heal 8%; tempo Speed +1 @100%; gain 1 |
| packet_skim | 1 | 37.83 | 37.83 | no | drain 1 |

Tax is one chip for 1 AP, and the point is not refunded. Memory Leak is the same chip of denial spread over tempo AP 4, because recharge 2 skips a turn, plus a Speed stage the sheet prices at 0. Packet Skim is the same drain and it is in no pool. AP Reserve's only new output is the +1 it releases; the banked points were already the user's. <!-- CHECK C-TAX -->

### Empty rows

Six non-passive rows have a blank CSV payload: position_swap, ap_donation, damage_intercept, effect_relay, ap_redistribution, relay_packet. Each id appears in the combat scripts. The card is implemented in code rather than in the utility column. **PROPOSAL: do not pull them, and do not add a damaging hit to fill the cell.** A later paste can copy the live effect into the CSV. That paste does not change a number. <!-- CHECK C-EMPTY -->

System Reset's card still says the user skips the next action. Recharge 2 locks System Reset only. **PROPOSAL: delete that sentence.** Grind Tax's card already states the recharge. <!-- CHECK C-RESET-CARD --> <!-- CHECK C-GRIND-CARD -->

Gas Cloud remains a 0-power signature with Accuracy −1 and Evasion −1. **PROPOSAL: leave the damage at 0.** The stages match the name. A power on that signature would be a new spread.

## (d) Tempo

Each plan is the only damaging move on that body, so a heavy plan passes until it can pay and a chip plan clicks every turn it can. The defender clicks their own named 2 AP button. Chemistry, passives, and package N HP are the clock's. Early is Cycle 0, mid is Cycle 2, late is Cycle 5 with the late picks. 2v2 is two copies of the same species. A blank attacker-KO means that side did not record the first KO inside 12 turns.

| Attacker | Plan | Move | Defender | Band | Format | First KO | Who |
| --- | --- | --- | --- | --- | --- | ---: | --- |
| kodiax | chip | ore_strike | keyper cipher_shot | mid | 1v1 | 2 | attacker |
| kodiax | heavy | deep_dig | keyper cipher_shot | mid | 1v1 | 2 | attacker |
| kodiax | chip | ore_strike | keyper cipher_shot | mid | 2v2 | 1 | attacker |
| kodiax | heavy | deep_dig | keyper cipher_shot | mid | 2v2 | 2 | defender |
| validape | chip | baseline_striker | kitsauto script_loop | mid | 1v1 | 6 | defender |
| validape | heavy | hammer_sync | kitsauto script_loop | mid | 1v1 | 6 | defender |
| validape | chip | baseline_striker | kitsauto script_loop | mid | 2v2 | 3 | defender |
| validape | heavy | hammer_sync | kitsauto script_loop | mid | 2v2 | 3 | defender |
| gilarime | chip | frost_shot | crackett seam_cut | mid | 1v1 | 2 | attacker |
| gilarime | heavy | cryo_ray | crackett seam_cut | mid | 1v1 | 3 | attacker |
| gilarime | chip | frost_shot | crackett seam_cut | mid | 2v2 | 1 | attacker |
| gilarime | heavy | cryo_ray | crackett seam_cut | mid | 2v2 | 2 | attacker |
| deghoul | chip | gas_bump | kitsauto script_loop | mid | 1v1 | 4 | attacker |
| deghoul | heavy | volatile_shot | kitsauto script_loop | mid | 1v1 | 5 | defender |
| deghoul | chip | gas_bump | kitsauto script_loop | mid | 2v2 | 2 | attacker |
| deghoul | heavy | volatile_shot | kitsauto script_loop | mid | 2v2 | 2 | defender |
| forkrook | chip | fork_spray | deghoul gas_bump | mid | 1v1 | 3 | defender |
| forkrook | heavy | fork_split | deghoul gas_bump | mid | 1v1 | 3 | defender |
| forkrook | chip | fork_spray | deghoul gas_bump | mid | 2v2 | 2 | defender |
| forkrook | heavy | fork_split | deghoul gas_bump | mid | 2v2 | 2 | attacker |
| blockwyrm | chip | stone_barrage | keyper cipher_shot | mid | 1v1 | 4 | attacker |
| blockwyrm | heavy | bulwark_blow | keyper cipher_shot | mid | 1v1 | 3 | attacker |
| blockwyrm | chip | stone_barrage | keyper cipher_shot | mid | 2v2 | 2 | attacker |
| blockwyrm | heavy | bulwark_blow | keyper cipher_shot | mid | 2v2 | 2 | attacker |
| humpacked | chip | lean_hit | kodiax ore_strike | mid | 1v1 | 3 | defender |
| humpacked | heavy | zipped_strikes | kodiax ore_strike | mid | 1v1 | 3 | defender |
| humpacked | chip | lean_hit | kodiax ore_strike | mid | 2v2 | 2 | defender |
| humpacked | heavy | zipped_strikes | kodiax ore_strike | mid | 2v2 | 2 | defender |
| crackett | chip | baseline_jab | kodiax ore_strike | mid | 1v1 | 3 | defender |
| crackett | heavy | seam_cut | kodiax ore_strike | mid | 1v1 | 2 | attacker |
| crackett | chip | baseline_jab | kodiax ore_strike | mid | 2v2 | 2 | attacker |
| crackett | heavy | seam_cut | kodiax ore_strike | mid | 2v2 | 1 | attacker |

Early and late, attacker KO turn, chip then heavy:

| Attacker | Format | Early chip | Early heavy | Late chip | Late heavy |
| --- | --- | --- | --- | --- | --- |
| kodiax | 1v1 | t2 attacker | t2 attacker | t2 attacker | t4 attacker |
| kodiax | 2v2 | t1 attacker | t2 defender | t1 attacker | t2 attacker |
| validape | 1v1 | t5 defender | t5 defender | t7 defender | t7 defender |
| validape | 2v2 | t3 defender | t3 defender | t4 defender | t3 attacker |
| gilarime | 1v1 | t2 attacker | t2 attacker | t3 attacker | t3 attacker |
| gilarime | 2v2 | t1 attacker | t2 attacker | t2 attacker | t2 attacker |
| deghoul | 1v1 | t4 defender | t4 defender | t5 attacker | t6 defender |
| deghoul | 2v2 | t2 defender | t2 defender | t3 defender | t3 defender |
| forkrook | 1v1 | t3 defender | t3 defender | t4 defender | t4 attacker |
| forkrook | 2v2 | t2 defender | t2 attacker | t2 defender | t2 attacker |
| blockwyrm | 1v1 | t3 attacker | t2 attacker | t4 attacker | t3 attacker |
| blockwyrm | 2v2 | t2 attacker | t2 attacker | t2 attacker | t2 attacker |
| humpacked | 1v1 | t3 defender | t3 defender | t4 defender | t3 defender |
| humpacked | 2v2 | t2 defender | t2 defender | t3 defender | t3 defender |
| crackett | 1v1 | t3 attacker | t2 attacker | t4 attacker | t2 attacker |
| crackett | 2v2 | t2 attacker | t1 attacker | t2 attacker | t1 attacker |

Mid 1v1, read as the attacker KO. kodiax's deep_dig against keyper is t2 attacker where ore_strike is t2 attacker. validape's hammer_sync against kitsauto is t6 defender where baseline_striker is t6 defender. gilarime's cryo_ray against crackett is t3 attacker where frost_shot is t2 attacker. deghoul's volatile_shot against kitsauto is t5 defender where gas_bump is t4 attacker. forkrook's fork_split against deghoul is t3 defender where fork_spray is t3 defender. blockwyrm's bulwark_blow against keyper is t3 attacker where stone_barrage is t4 attacker. humpacked's zipped_strikes against kodiax is t3 defender where lean_hit is t3 defender. crackett's seam_cut against kodiax is t2 attacker where baseline_jab is t3 defender.

### Drained, Leak, and a 0-cost move

Humpacked into Kodiax, mid, 1v1. Drained cuts regen from +2 to +1 for the whole fight.

| Button | Drained | First KO | Who |
| --- | --- | ---: | --- |
| lean_hit | false | 3 | defender |
| lean_hit | true | 3 | defender |
| zipped_strikes | false | 3 | defender |
| zipped_strikes | true | 3 | defender |

Kodiax still records the first KO on turn 3 in all four rows. Drained does not move that pairing, because Kodiax is faster and Ore Strike is the kill. The bar is the part that moves. A Drained turn 1 has 1 AP. Spending that 1 keeps every later selection at 1, so a 2 AP move never comes up. Passing turn 1 banks to 2 on turn 2.

| Bar | Turn | Selection AP | Spent | Could pay 2 | Could pay 4 |
| --- | ---: | ---: | ---: | --- | --- |
| clean, spend 2 | 1 | 2 | 2 | true | false |
| clean, spend 2 | 2 | 2 | 2 | true | false |
| clean, spend 2 | 3 | 2 | 2 | true | false |
| clean, spend 2 | 4 | 2 | 2 | true | false |
| drained, spend 1 | 1 | 1 | 1 | false | false |
| drained, spend 1 | 2 | 1 | 1 | false | false |
| drained, spend 1 | 3 | 1 | 1 | false | false |
| drained, spend 1 | 4 | 1 | 1 | false | false |
| drained, bank for 2 | 1 | 1 | 0 | false | false |
| drained, bank for 2 | 2 | 2 | 2 | true | false |
| drained, bank for 2 | 3 | 1 | 0 | false | false |
| drained, bank for 2 | 4 | 2 | 2 | true | false |

Humpacked after a turn-1 Memory Leak. Regen lands, then the window removes 2. One action per turn. The spend line casts the move that empties the bar. The chip line casts the 1 AP jab and keeps the leftover point. The gated spark is the action only at 0 AP.

| Line | Turn | After regen | After Leak | Cast | AP left |
| --- | ---: | ---: | ---: | --- | ---: |
| spend | 1 | 2 | 2 | zipped_strikes | 0 |
| spend | 2 | 2 | 0 | lossless_spark | 0 |
| spend | 3 | 2 | 2 | zipped_strikes | 0 |
| spend | 4 | 2 | 2 | zipped_strikes | 0 |
| chip | 1 | 2 | 2 | lean_hit | 1 |
| chip | 2 | 3 | 1 | lean_hit | 0 |
| chip | 3 | 2 | 2 | lean_hit | 1 |
| chip | 4 | 3 | 3 | lean_hit | 2 |

Lossless Spark's expected hit, Humpacked into Kodiax: early spark 19.95 versus Lean Hit 16.15 into Kodiax (145.0 HP), mid spark 19.95 versus Lean Hit 16.15 into Kodiax (157.0 HP), late spark 21.85 versus Lean Hit 17.1 into Kodiax (188.0 HP).

Taxed, from the eligibility code as it stands and from the decided rule:

| Base AP | Cost today, with Taxed | Cost under the decided 0-cost rule |
| ---: | ---: | ---: |
| 0 | 1 | 0 |
| 1 | 2 | 2 |
| 2 | 3 | 3 |
| 3 | 4 | 4 |

The spend line reaches selection AP 0 on turn 2 and the cast is lossless_spark. The chip line reaches selection AP 1 and casts lean_hit, because a 1 AP click on turn 1 leaves a point and Leak removes 2 from 3. Today a 0-cost move with Taxed costs 1, so it fizzles at 0 AP and still fires at 1 AP. The decided rule costs 0, fires at 0 AP, and leaves Taxed on the next costed move. A Taxed 1 AP move costs 2 on either rule. On the Drained bar, turn 1 can pay 1 AP and cannot pay 2 AP. <!-- CHECK C-ZERO-TAX --> <!-- CHECK S05 -->

## (e) Mis-costed moves

| Move | Today | Proposal | D-02 |
| --- | --- | --- | --- |
| bulwark_blow | 3 AP, power 50, 14.48 per AP, 0.606 of Rare | PROPOSAL none. D-24 keeps 3 AP and power 50. | No change. Baseline stands. |
| volatile_shot | 4 AP, power 72, surcharge +1, 13.67 per AP | PROPOSAL none. D-18 bars a power raise. An AP cut would be a 72-power turn-1 hit. | No change. Baseline stands. |
| chain_arc | 3 AP, power 28, 19.14 per AP, 0.801 of Rare before Focus | PROPOSAL none. Focus is the rider. No power raise. | No change. Baseline stands. |
| yield_spike | 2 AP, power 56, 37.9 per AP with HODLed | PROPOSAL none. The hit is the Legendary rate. The stage is the card. | No change. Baseline stands. |
| cipher_burst | 3 AP, power 17, 14.82 per AP, ratio 0.833 | PROPOSAL: leave the AP. The cut shortens a gated cell. | FAIL. Presses 486. Deltas 1v1 early +2, 1v1 mid +0, 1v1 late +2, 2v2 early +0, 2v2 mid +0, 2v2 late +0. |
| system_reset | Card says the user skips the next action. Recharge 2 locks this move only. | PROPOSAL: delete that sentence. No AP change. | No damage and no AP. The grid does not move. |

A locked row stays at its decided cost. Cipher Burst is the only move this sheet sends to the grid as an AP edit. The D-02 column is that grid against the reproduced baseline, mid and late, 1v1 and 2v2. Early is in the same run and is not the gate. <!-- CHECK S01 --> <!-- CHECK S03 -->

## (f) Handoff

Paste this only after Cronus accepts a proposal. Decided rows that are already on the sheet stay untouched. Do not relitigate D-18, D-22, D-23, or D-24. Do not push. Do not open a PR. Keep CRLF on every file you edit.

**No AP column edits.** Cipher Burst stays 3. The decided locks stay. Do not add the four typed commons from the v3 handoff. Pools do not change.

**System Reset card.** Description becomes "Strip all target buffs and debuffs." Utility stays `StripAllStatuses`, AP stays 3, recharge stays 2.

**Already decided, and not in this tree, so this handoff does not invent the rows.** When that pass is scheduled: the six 1 AP moves at Packed Shot 19, Ember Flick 17, Splinter Shot 19, Stake Tap 17, Quick Shot 16, Twin Tap 8×2; `core_drill` at 1 AP, 10% of full max HP, chemistry skipped; Lossless Spark power 32, 0 AP, melee, accuracy 95, gated on a 0 AP turn start; Trickle Charge, Backtrace, Double-Spend Guard, and Keepalive as the master specifies; Crystal Focus gains the same gate; `GetEffectiveApCost` returns 0 when `apCost` is 0, before Taxed; Low AP Burst's utility becomes `GainAP:1` per D-28. Candy only. No learn-pool edits.

Re-export `gameplay-manifest.json` once, after any CSV edit that Cronus actually accepts. Do not edit it in this round. This round edits nothing in the repo.

## (g) Questions only Cronus can answer

| # | Question | Default | What it blocks |
| --- | --- | --- | --- |
| 1 | Leave Cipher Burst at 3 AP and power 17? | Yes. Leave it at 3 AP. | The only open AP edit. |
| 2 | Land the decided 0-cost rule, so Taxed does not turn a 0 AP move into a fizzle? | Yes. The rule is already decided. This round measured the turn it matters. | GetEffectiveApCost. |
| 3 | Add the Crystal Focus gate and the rest of the WP8 Candy kit at the decided numbers? | Yes for the six and the drill, they held the baseline. Spark and Trickle Charge stay report-only. | Moves.csv rows that are not in this snapshot. |
| 4 | Put Low AP Burst's decided Gain AP +1 on the row? | Yes. The row still says Speed +3. It is not in a wild pool, so the seventeen-body clock does not move until someone equips it. | The D-28 payload. |
| 5 | Reopen Bulwark Blow, Gas War, or Yield Spike? | No. D-24, D-18, and the high-tier power stay. | Those three rows. |
| 6 | Give Gas Cloud a damaging hit, or pull the six blank support moves? | No to both. Cloud keeps the stage drops. The blank rows stay, because the code already has them. | A Balloom power edit, or a move deletion. |

## Check tally

Source: `move_cost_curve_v4_check.py` against the unzipped snapshot. Pass 59, fail 0, claims 59.

| Id | Result | Evidence |
| --- | --- | --- |
| C01 | PASS | Moves.csv rows=214 unique=214 file Docs/Specs/Combat/Data/Moves.csv |
| C02 | PASS | damaging power>0 = 82; passive = 30 |
| C03 | PASS | non-passive AP census 0:4, 1:54, 2:89, 3:28, 4:8, 6:1 |
| C04 | PASS | rarity census Common:63, Uncommon:44, Rare:44, Epic:30, Legendary:22, Mythic:11 |
| C10 | PASS | move asset vs CSV mismatches=0 missing_assets=0 |
| C-HP-N | PASS | playable tapered base matches +18% at 102 to +14% at 168; mismatches=0 |
| C-HP-ANCHOR | PASS | keyper 120/102 blockwyrm 192/168 cofi untapered 168 ghost 0 |
| C-HP-LATE | PASS | keyper late effective 157 core 151; blockwyrm late 249 core 239 |
| C-PICK-3 | PASS | cyclePickHpPercent 0.03 ProgressionConfig_Default.asset:27 |
| C-AUTO-5 | PASS | cycleAutoHpPercent 0.05 ProgressionConfig_Default.asset:25 |
| C-STAB-OFF | PASS | enableStab 0 CombatResolverConfig_Default.asset:24 |
| C-CORE | PASS | sustainAnchor field CombatResolverConfig_Default.asset:32 |
| C11 | PASS | regen +2 cap 10 CombatConstants.cs:10,11 |
| C-PICK-CONST | PASS | CYCLE_PICK_HP_PERCENT 0.03 CombatConstants.cs:61 |
| C-CRIT | PASS | base crit 0.0625 DamageCalculator.cs:356 |
| C-STAB-GATE | PASS | STAB gated on enableStab DamageCalculator.cs:397 |
| C-INHERIT | PASS | typeless path touches primaryType DamageCalculator.cs:404 |
| C-ZERO-TAX | PASS | 0-cost still adds Taxed before the floor CombatActionEligibilityService.cs:378; floor 379 |
| C-ZERO-GATE-ABSENT | PASS | SelfStartedTurnAtZeroAp in eligibility: None |
| C12 | PASS | recharge stamps turnsRemaining=rechargeTurns CombatResolver.cs:1993; player-facing skip is recharge-1 :598 |
| C-FEE | PASS | Fee Collector drains at pre-selection turn start CombatResolver.cs:491 |
| C-LEAK-WINDOW | PASS | OwnerTurnStart armed window runs after regen, before Fee Collector CombatResolver.cs:480 |
| C-REGEN-ORDER | PASS | turn AP gain is TurnRegen inside ProcessStartOfTurn StatusProcessor.cs:479 |
| C-TAX | PASS | transaction_tax line 71 ap=1 power=0 utility=DrainAP:1:100%:SingleEnemy:transaction_tax stages= |
| C-CRYO | PASS | cryo_ray line 203 ap=3 power=80 utility= stages=Speed:-2:1.0:false |
| C-BULWARK | PASS | bulwark_blow line 209 ap=3 power=50 utility= stages= |
| C-DEEP | PASS | deep_dig line 136 ap=4 power=72 utility= stages=MeleeDef:1:1.0:true |
| C-HAMMER | PASS | hammer_sync line 201 ap=3 power=80 utility= stages= |
| C-CINDER | PASS | cinder_burst line 107 ap=3 power=15 utility= stages=MeleeAtk:-1:0.2:false |
| C-GASWAR | PASS | volatile_shot line 72 ap=4 power=72 utility=NextMoveAPSurcharge:1:100%:Self:gas_war stages= |
| C-LEAK | PASS | memory_leak line 95 ap=2 power=0 utility=ArmUtilityWindow:OwnerTurnStart:1:1:-2:0%:MeleeAtk:0:SingleEnemy:0%:false:0:memo stages=Speed:2:1.0:true |
| C-ROUTER | PASS | ap_router line 63 ap=1 power=0 utility=TransferAP:2:100%:SingleAlly:ap_router stages= |
| C-CRYSTAL | PASS | crystal_focus line 116 ap=0 power=0 utility= stages=Speed:1:1.0:true |
| C-LOWBURST | PASS | low_ap_burst line 57 ap=0 power=0 utility=ChangeStage:Speed:3:100%:Self:6:false:low_ap_burst stages= |
| C-FORK | PASS | fork_split line 118 ap=4 power=56 utility= stages= |
| C-JAB | PASS | baseline_jab line 4 ap=1 power=16 utility= stages= |
| C-RAPID | PASS | rapid_strike line 117 ap=1 power=24 utility= stages= |
| C-LEAN | PASS | lean_hit line 156 ap=1 power=25 utility= stages= |
| C-RESET-CARD | PASS | system_reset line 94 ap=3 power=0 utility=StripAllStatuses:100%:SingleEnemy:system_reset stages= |
| C-GRIND-CARD | PASS | grind_tax line 215 recharge=2 desc mentions recharge=True |
| C-WP8-ABSENT | PASS | WP8 ids in catalog or assets: none |
| C-CRYSTAL-UNGATED | PASS | crystal_focus CSV row has no Gate and no SelfStartedTurnAtZeroAp |
| C38 | PASS | learn-pool rarity-tier breaks=0 |
| C-PLAY | PASS | playable non-boss non-ghost=17 |
| C-CELLS | PASS | advantage cells in TypeChemistryMatrix.asset: 57 |
| C-MEME | PASS | Meme cells=0 |
| C-BOARD-MID | PASS | mid median board hp 157 core 157 ma 60 md 54 ra 56 rd 50 spd 59 |
| C-BOARD-LATE | PASS | late median board hp 188 core 181 ma 70 md 63 ra 64 rd 59 spd 67 |
| C-CHIP | PASS | learnable 2 AP single chip mid=37.83 R=18.92 n=25 late chip=37.83 R=18.92 |
| C-FIT | PASS | typed learnable mid tempo-VPA with priority by rarity Common:17.79(n=12), Uncommon:20.58(n=5), Rare:23.91(n=8), Epic:20.45(n=2), Legendary:28.68(n=5), Mythic:None(n=0) |
| C-TYPED | PASS | same-rarity typeless singles at or above the typed floor: 0 |
| C-DRILL | PASS | core_drill 10% of mid effective HP 157 expected 15.2; late HP 188 expected 18.05 |
| C-EMPTY | PASS | csv-blank non-passive=6 no-engine=0 ['position_swap', 'ap_donation', 'damage_intercept', 'effect_relay', 'ap_redistribution', 'relay_packet'] |
| C50 | PASS | same-type per-AP rivals n=5 |
| C59 | PASS | learnable damaging moves that miss turn 1 on a clean +2: ['bulwark_blow', 'chain_arc', 'cinder_burst', 'cipher_burst', 'cryo_ray', 'deep_dig', 'fork_split', 'hammer_sync', 'pickaxe_flurry', 'split_volley', 'volatile_shot'] |
| C06 | PASS | 4 AP non-passive (8): all_in, automation_burst, deep_dig, ember_shower, fork_split, recoil_strike, shard_scatter, volatile_shot |
| C08 | PASS | 6 AP non-passive=['grind_tax'] |
| C-NO-5 | PASS | 5 AP non-passive count=0 |
| C-PSECOND | PASS | mid package N ordered pairs where the attacker is slower: 135/272 = 0.4963 |

Sim claims from `move_cost_curve_v4_sim.py`, seed 20261103. Pass 6, fail 0, claims 6.

| Id | Result | Evidence |
| --- | --- | --- |
| S01 | PASS | published by-turn-2 1v1 early 104/272, 1v1 mid 90/272, 1v1 late 52/272, 2v2 early 240/272, 2v2 mid 232/272, 2v2 late 202/272 |
| S02 | PASS | WP8 six plus core_drill gated over ceiling=False presses packed_shot 0, ember_flick 0, splinter_shot 0, stake_tap 80, quick_shot 76, twin_tap 148, core_drill 0 |
| S03 | PASS | cipher_burst 3 to 2 fail=True presses=486 |
| S04 | PASS | tempo cells=96 heavy-earlier=14 same=24 later=10 |
| S05 | PASS | spend line turn 2 after Leak AP 0 cast lossless_spark; chip line AP 1 cast lean_hit |
| S06 | PASS | jitter +/-3% seeds 20261103..20261106 on mid 1v1 and late 2v2, cells over the point estimate: 6 of 8; hottest 1v1 mid +4 |

Re-run: `python3 move_cost_curve_v4_check.py <snapshot>` then `python3 move_cost_curve_v4_sim.py`. The check prints PASS/FAIL per claim. The sim reprints the baseline and refuses to write the doc if the published by-turn-2 counts move.
