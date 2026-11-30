# BURST_CEILING_DURABILITY_V1

**PROPOSAL.** Combat balance round. Nothing here is a decision, a patch, or a pool edit. Numbers come from `burst_ceiling_v1_sim.py` on the unzipped snapshot `chainbound_combat_snapshot_slim_20261031_0625`. The repo checkout was not read.

## (a) Headline

A bare hit on the median body is still a 3-turn kill. Power 46 into HP 124, melee 58/52, roll 0.925, no chemistry, no crit, deals 48 and KOs on turn 3. [C-DMG-ORDER-POWER] [C-PROG-FACTOR] The short fights are not that body. They are Crackett's melee into a low defense, and two attackers focusing one target.

Signature chart, one action per Chainling. Cycle 5 even, 1v1 bare: median kill 6, 10th percentile 3, turn-1 0.3%. The one turn-1 pair in that cell is real: Crackett into Keyper dies on turn 1. Cycle 2, 2v2 focus, bare: median 2, 10th percentile 1, turn-1 14.9%. Cycle 5, 2v2 focus, max stamps (Glass Overclock and Pile-On): median 2, turn-1 24.6%. The fastest eight pairs in that cell are all Crackett.

The earlier HP soak let a Chainling cast again in the same turn whenever AP remained. The resolver plans one action per active slot. [C-ONE-ACTION] [C-HP-SIM-MULTICAST] This census uses one action. A 2 AP move lands every turn. A 1 AP move does not land twice.

### Top recommendations

1. **PROPOSAL. Replace the linear attack/defense ratio with `(2 × Atk) / (Atk + Def)`.** Equal stats stay at 1. This is the lever that moves Crackett into Keyper off turn 1 in a 1v1, and it lifts the Cycle 2 2v2 bare median from 2 to 3. Blockwyrm's mirror gets one turn shorter, not longer. It does not touch the type chart.
2. **PROPOSAL. Move Shattered's Defense drop to after the hit, and start Exposed on the next hit.** The granting hit keeps chemistry 1.2 and, for Shattered, the 8% chip. [C-CHEM-LINE-BEFORE-DMG] [C-SHATTER-SAME] [C-EXPOSED-BODY] On the formula check the same-hit Shattered melee hit is 88 plus a 9 chip. After the order fix that hit uses the unstaged defense. Alone, the order fix does not clear Cycle 2 Crackett into Keyper. With the soft ratio, it does.
3. **PROPOSAL. Halve the second offensive stamp's bonus.** Two stamps stay legal. [C-STAMP-MAX] Glass Overclock × Pile-On (1.35 × 1.50) becomes 1.35 × 1.25. This cuts the Cycle 5 2v2 max-stamp turn-1 share and does not move a bare fight. Do not put chemistry inside the cap.
4. **PROPOSAL. Do not ship the +36% to +28% HP taper in this patch.** It does not clear Crackett into Keyper at Cycle 2 (still turn 1), it pushes the Cycle 5 1v1 bare median from 6 to 8, and Blockwyrm's mirror goes from 10 to 12. The one-attacker median body only needed one more turn. It already has it at Cycle 5.
5. **PROPOSAL. Leave the item-12 moves' AP where it is.** `seam_cut` prices at the rare typed median. `fork_spray`, `split_volley`, and `chain_arc` price under their typed medians. The pricer uses attack = defense = 60, so it cannot see Crackett into Keyper. Repricing those rows does not fix the ratio. [C-MOVE-seam_cut] [C-MOVE-fork_spray]

What the package does not do: two max-stamped Crackett still kill Keyper on turn 1 in 2v2, because the second hit is a full hit. A one-hit wall eats only one of them. Keyper does not learn a melee wall. Giving every species Ice Wall would be a pool edit, and even that hypothetical leaves this pair at turn 1 while the single hit still one-shots.

## (b) Where the short kills come from

### Assumptions

Playable species: 17. Ghost (HP 0) and Cofi Lootwak are out. [C-PLAYABLE-17] [C-HP-ghost] [C-HP-cofi_lootwak] Stars do not scale stats. [C-STARS-SCALE] Cycle auto is +1 per stat per Cycle and +5% of base HP. Picks are the same shape, and a Cycle 5 body has 5 pick points. [C-CYCLE-HP] [C-CYCLE-STAT] [C-REBIRTH-MAX] [C-PROG-ASSET-HP]

| Band | Cycle | IVs | Picks |
| --- | --- | --- | --- |
| Mid | 2 | 0 | unspent |
| Late even | 5 | +5 on every stat | 2 MaxHP, 2 on the higher attack, 1 on the matching defense |
| Glass | 5 | attacker +5 on the button's attack stat only | attacker puts all 5 points on that attack. Defender is Cycle 5 auto, IV 0 |

Cycle 0 medians, used only for the formula check and the DoT soak: HP 124, melee 58/52, ranged 54/48, speed 57. [C-HP-MEDIAN-124] Damage is `floor(power × (Atk/Def) × roll + 1)`, then chemistry, crit, stamps, mitigation, then the 10% floor on `power × (Atk/Def)` before chemistry. [C-DMG-FLOOR] [C-DMG-FLOOR-CONST] STAB is off. [C-STAB-OFF] Crit is 6.25% × 1.5 and is off in the deterministic grid. [C-CRIT-CHANCE] [C-CRIT-MULT] Roll in that grid is 0.925, and the hit connects. A separate note below covers high rolls.

Each species may use every damaging move in its pool. Passives in the pool are equipped (Patience, Immutable Ledger, Streamlined Flow). Each turn they cast the strongest move they can afford. They skip a turn only to bank one regen for a move whose power is at least 1.5× the chip. 2v2 is two copies versus two copies. Both attackers focus the lower-HP foe. Speed ties break to side 0, then slot 0. Kill turn is the turn the defender's first Chainling reaches 0 HP. A fight that never kills is recorded as turn 13.

The live chemistry flag is Legacy. [C-SIG-MODE-DEFAULT] The committed streamline chart is Signature: Glitched applies Exposed, Shard applies Shattered, on the same hit. [C-SIG-EXPOSED] [C-SIG-SHATTER] Both grids are below. The package is scored on Signature, because that is the chart the flag turns on, and checked against Legacy so it does not only fix a switch.

### Formula check

| Case | Hit |
| --- | --- |
| Bare power 46, melee 58/52, roll 0.925 | 48 |
| Same, chemistry 1.2 and Exposed 1.15 | 66 |
| Same, Shattered Defense −1 first (effective defense 34), chemistry 1.2 | 88 plus a 9 chip |

Two bare hits are 96, under 124, so one attacker needs a third cast. Two Exposed hits are 132, which is a turn-2 kill for one attacker and a turn-1 kill if both 2v2 attackers connect. The Shattered melee hit is 88 after a 9 chip, so the second cast finishes. That matches the streamline audit's shape without using its soak schedule.

### Kill-turn census

Median and 10th percentile are across the 17×17 pairs, deterministic. Turn-1 and by-turn-2 are shares of those pairs.

| Chart | Band | Load | Format | Median | P10 | Turn 1 | By turn 2 | Stall (≥8) | Blockwyrm mirror |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| legacy | mid | bare | 1v1 | 5 | 2 | 2.4% | 18.3% | 47.8% | 9 |
| legacy | mid | bare | 2v2 | 2 | 1 | 13.8% | 51.6% | 36.7% | 5 |
| legacy | mid | typical | 1v1 | 5 | 2 | 3.8% | 28.0% | 47.4% | 7 |
| legacy | mid | typical | 2v2 | 2 | 1 | 21.1% | 53.3% | 37.7% | 5 |
| legacy | mid | max | 1v1 | 4 | 2 | 6.6% | 32.9% | 47.1% | 7 |
| legacy | mid | max | 2v2 | 2 | 1 | 29.8% | 60.2% | 37.0% | 3 |
| legacy | late | bare | 1v1 | 6 | 3 | 0.3% | 9.0% | 48.1% | 10 |
| legacy | late | bare | 2v2 | 3 | 2 | 8.3% | 40.8% | 34.9% | 6 |
| legacy | late | typical | 1v1 | 6 | 2 | 1.7% | 14.9% | 47.8% | 9 |
| legacy | late | typical | 2v2 | 3 | 1 | 11.1% | 46.4% | 36.7% | 5 |
| legacy | late | max | 1v1 | 5 | 2 | 2.1% | 20.4% | 46.7% | 8 |
| legacy | late | max | 2v2 | 2 | 1 | 24.6% | 56.4% | 37.7% | 4 |
| legacy | glass | bare | 1v1 | 5 | 2 | 1.7% | 17.3% | 45.7% | 8 |
| legacy | glass | bare | 2v2 | 2 | 1 | 12.5% | 52.6% | 32.2% | 5 |
| legacy | glass | typical | 1v1 | 4 | 2 | 3.8% | 28.4% | 43.6% | 7 |
| legacy | glass | typical | 2v2 | 2 | 1 | 21.5% | 58.8% | 31.1% | 5 |
| legacy | glass | max | 1v1 | 4 | 2 | 5.9% | 33.9% | 43.3% | 7 |
| legacy | glass | max | 2v2 | 2 | 1 | 29.8% | 62.6% | 34.3% | 3 |
| signature | mid | bare | 1v1 | 5 | 2 | 2.4% | 18.3% | 47.4% | 9 |
| signature | mid | bare | 2v2 | 2 | 1 | 14.9% | 51.2% | 37.4% | 5 |
| signature | mid | typical | 1v1 | 5 | 2 | 4.2% | 27.3% | 47.4% | 7 |
| signature | mid | typical | 2v2 | 2 | 1 | 21.8% | 53.3% | 37.4% | 5 |
| signature | mid | max | 1v1 | 4 | 2 | 7.3% | 32.5% | 47.1% | 7 |
| signature | mid | max | 2v2 | 2 | 1 | 29.4% | 60.2% | 37.0% | 3 |
| signature | late | bare | 1v1 | 6 | 3 | 0.3% | 9.3% | 48.4% | 10 |
| signature | late | bare | 2v2 | 3 | 2 | 9.0% | 40.1% | 35.3% | 6 |
| signature | late | typical | 1v1 | 6 | 2 | 1.7% | 15.2% | 47.8% | 9 |
| signature | late | typical | 2v2 | 3 | 1 | 12.1% | 46.0% | 36.7% | 5 |
| signature | late | max | 1v1 | 5 | 2 | 2.1% | 20.4% | 47.4% | 8 |
| signature | late | max | 2v2 | 2 | 1 | 24.6% | 55.4% | 38.1% | 4 |
| signature | glass | bare | 1v1 | 5 | 2 | 1.7% | 17.0% | 45.0% | 8 |
| signature | glass | bare | 2v2 | 2 | 1 | 13.5% | 52.6% | 32.2% | 5 |
| signature | glass | typical | 1v1 | 4 | 2 | 4.2% | 27.7% | 43.3% | 7 |
| signature | glass | typical | 2v2 | 2 | 1 | 21.1% | 58.5% | 31.5% | 5 |
| signature | glass | max | 1v1 | 4 | 2 | 6.6% | 33.6% | 43.6% | 7 |
| signature | glass | max | 2v2 | 2 | 1 | 29.8% | 62.6% | 34.3% | 3 |

### What each multiplier is worth

Removed one at a time from Signature, Cycle 5 even, 2v2, max stamps. `saved` is how much the by-turn-2 share falls. Overlap is real: chemistry, the ratio, and the same-hit rider often sit on the same KO.

| Source removed | Median | P10 | Turn 1 | By turn 2 | Saved by-turn-2 | Saved turn-1 |
| --- | --- | --- | --- | --- | --- | --- |
| wall_ice | 3 | 2 | 0.7% | 34.3% | 21.1% | 23.9% |
| no_stamps | 3 | 2 | 9.0% | 40.1% | 15.2% | 15.6% |
| wall_own | 3 | 1 | 23.2% | 46.0% | 9.3% | 1.4% |
| taper | 2 | 1 | 13.1% | 50.5% | 4.8% | 11.4% |
| cap150 | 2 | 1 | 19.0% | 53.3% | 2.1% | 5.5% |
| cap135_ratio | 2 | 1 | 22.5% | 54.7% | 0.7% | 2.1% |
| deffloor | 2 | 1 | 19.4% | 54.7% | 0.7% | 5.2% |
| chem_off | 2 | 1 | 23.5% | 55.0% | 0.3% | 1.0% |
| shatter_after | 2 | 1 | 24.6% | 55.4% | 0.0% | 0.0% |
| dr | 2 | 1 | 22.8% | 55.4% | 0.0% | 1.7% |
| exposed_next | 2 | 1 | 24.2% | 55.7% | -0.3% | 0.3% |
| soft | 2 | 1 | 20.8% | 55.7% | -0.3% | 3.8% |

Reading. This ablation is the Cycle 5 2v2 max-stamp field, so a lever that only matters on Shard or Glitched pairs looks small. `no_stamps` is the wide cut there: Pile-On is the second attacker's multiplier. `wall_ice` is a hypothetical where every partner opens on a 40% one-hit melee wall, and it is the only row that nearly clears turn-1. It is not a legal kit. `taper` is the next real cut and it does not zero the share. `soft` and `deffloor` move turn-1 more than they move the median, which is the glass tail. `shatter_after` and `exposed_next` barely move this 289-pair table. They still change the hit in section (b): the same-hit Shattered number is 88, and Crackett into Keyper is the pair, not the average.

Stage math is `(2+stage)/2` up and `2/(2+|stage|)` down, then truncated. [C-STAGE] [C-STAGE-NEG] [C-STAGE-INT] Defense −1 is a 1.5× ratio change, not a 10% nick. That is why melee Shattered survives a HP bump.

Fastest Signature pairs, Cycle 5 even, 2v2, max stamps:

| Attacker | Defender | Kill turn |
| --- | --- | --- |
| crackett | balloom | 1 |
| crackett | cinislug | 1 |
| crackett | crackett | 1 |
| crackett | deghoul | 1 |
| crackett | forkrook | 1 |
| crackett | hopoch | 1 |
| crackett | humpacked | 1 |
| crackett | keyper | 1 |

Fastest Signature pairs, glass 1v1, max stamps:

| Attacker | Defender | Kill turn |
| --- | --- | --- |
| crackett | balloom | 1 |
| crackett | deghoul | 1 |
| crackett | forkrook | 1 |
| crackett | humpacked | 1 |
| crackett | keyper | 1 |
| crackett | kodiax | 1 |
| crackett | kreechank | 1 |
| crackett | marrowhead | 1 |

Crackett into Keyper, Signature late even bare 1v1, is in the grid cell `keyper_from_crackett` = 1. Crackett into Balloom is 2. Crackett's own mirror is 3. Marrowhead's mirror is 3.

## (c) Levers

Each row is Signature. Median is the kill turn. P10 is the 10th percentile across pairs. Turn-1 is the share that die on turn 1.

| Package | 1v1 late bare median | 2v2 late bare median | 2v2 late bare P10 | 2v2 late max turn-1 | 2v2 late max by turn 2 | Glass 1v1 max turn-1 | Blockwyrm 1v1 late bare |
| --- | --- | --- | --- | --- | --- | --- | --- |
| baseline | 6 | 3 | 2 | 24.6% | 55.4% | 6.6% | 10 |
| taper | 8 | 4 | 2 | 13.1% | 50.5% | 1.7% | 12 |
| dr | 6 | 3 | 2 | 22.8% | 55.4% | 6.6% | 10 |
| cap150 | 6 | 3 | 2 | 19.0% | 53.3% | 6.6% | 10 |
| soft | 6 | 3 | 2 | 20.8% | 55.7% | 0.3% | 9 |
| cap135_ratio | 6 | 3 | 2 | 22.5% | 54.7% | 0.0% | 10 |
| deffloor | 6 | 3 | 2 | 19.4% | 54.7% | 0.0% | 10 |
| order | 6 | 3 | 2 | 24.2% | 55.7% | 5.2% | 10 |
| wall_own | 6 | 4 | 2 | 23.2% | 46.0% | 6.6% | 10 |
| wall_ice | 6 | 4 | 2 | 0.7% | 34.3% | 6.6% | 10 |
| order_soft | 6 | 3 | 2 | 20.4% | 56.1% | 0.0% | 9 |
| order_dr | 6 | 3 | 2 | 22.5% | 55.7% | 5.2% | 10 |
| order_soft_dr | 6 | 3 | 2 | 15.2% | 54.0% | 0.0% | 9 |
| taper_order | 8 | 4 | 2 | 12.8% | 50.5% | 0.7% | 12 |
| taper_soft | 9 | 4 | 2 | 8.0% | 48.4% | 0.0% | 11 |
| taper_order_soft | 9 | 4 | 2 | 8.0% | 48.4% | 0.0% | 11 |
| taper_order_soft_dr | 9 | 4 | 2 | 5.9% | 43.3% | 0.0% | 11 |
| order_soft_dr_wall | 6 | 4 | 2 | 14.2% | 45.0% | 0.0% | 9 |

Mid band, same packages, 1v1 bare median / 2v2 bare median / 2v2 max turn-1:

| Package | 1v1 mid bare | 2v2 mid bare | 2v2 mid max turn-1 |
| --- | --- | --- | --- |
| baseline | 5 | 2 | 29.4% |
| taper | 7 | 3 | 23.5% |
| dr | 5 | 2 | 26.6% |
| cap150 | 5 | 2 | 25.6% |
| soft | 5 | 3 | 26.3% |
| cap135_ratio | 5 | 2 | 28.4% |
| deffloor | 5 | 3 | 26.3% |
| order | 5 | 2 | 29.4% |
| wall_own | 5 | 3 | 28.7% |
| wall_ice | 5 | 4 | 3.8% |
| order_soft | 5 | 3 | 26.3% |
| order_dr | 5 | 2 | 26.6% |
| order_soft_dr | 5 | 3 | 25.6% |
| taper_order | 7 | 3 | 23.2% |
| taper_soft | 6 | 3 | 17.3% |
| taper_order_soft | 6 | 3 | 17.0% |
| taper_order_soft_dr | 6 | 3 | 13.1% |
| order_soft_dr_wall | 5 | 3 | 24.2% |

### What each lever does to the other clocks

| Soak on the Cycle 0 median body | Bare turns | Kindled share | Leak share | Drip turns | 2 AP with Bot regen cut | 4 AP heavy | 4 AP with Bot regen cut |
| --- | --- | --- | --- | --- | --- | --- | --- |
| baseline | 3 | 0.113 | 0.226 | 3 | 6 | 4 | 8 |
| soft | 3 | 0.113 | 0.274 | 4 | 6 | 4 | 8 |
| taper_hp | 4 | 0.127 | 0.291 | 5 | 8 | 6 | 12 |

Kindled is 6% of max at end of turn, truncated. [C-KINDLED] Leak is 10% of max when that side acts, truncated. [C-LEAK] Drip heals 6%, rounded away from zero. [C-DRIP] Signature Drained cuts turn-start regen by 1, so a 2 AP move is cast every other turn and a 4 AP move waits until 4 AP has trickled in. [C-DRAIN-CUT] On the median soak that doubles the kill turn (3 to 6 for the 2 AP hit, 4 to 8 for the 4 AP hit). It does not shrink the hit. It also does not save a target who dies on the attacker's first cast.

| Tempo, median defenses | Fast power 46 / 2 AP / speed 65 kills the slow side |
| --- | --- |
| baseline 1v1 | turn 3 |
| baseline 2v2 | turn 2 |
| soft 1v1 | turn 3 |
| soft 2v2 | turn 2 |

The slow side is power 64 at 4 AP and speed 57. It cannot cast on turn 1. Two fast 2 AP hits are the race the design rule already names. Softening the ratio slows both, because both use the same curve.

### Pricer

Reference 2 AP single from `rarity_fit_check.Model`, equal stats, is 42.18 expected damage. Equal-stat pricer (atk=def=60). It does not price the atk/def curve or same-hit Shattered.

| Tier | Typed n | Typed median per AP | Typed P75 | Typeless n | Typeless median per AP |
| --- | --- | --- | --- | --- | --- |
| Common | 15 | 16.7 | 17.1 | 13 | 13.84 |
| Uncommon | 9 | 18.41 | 19.0 | 6 | 16.88 |
| Rare | 14 | 21.56 | 22.34 | 2 | 12.46 |
| Epic | 8 | 23.82 | 23.82 | 0 | None |
| Legendary | 9 | 24.37 | 25.64 | 0 | None |
| Mythic | 5 | 30.99 | 34.95 | 0 | None |

| Move | Tier | Type | AP | Power | Damage | Value | Per AP | Shape |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| blockade | Uncommon | Block | 3 | 0 | 0.0 | 25.31 | 8.44 | single |
| proof_shield | Uncommon | Encrypted | 2 | 0 | 0.0 | 0.0 | 0.0 | single |
| ice_wall | Uncommon | Frozen | 2 | 0 | 0.0 | 16.87 | 8.44 | single |
| fork_split | Legendary | Forked | 4 | 56 | 102.56 | 102.56 | 25.64 | spread |
| fork_spray | Common | Forked | 2 | 17 | 31.76 | 31.76 | 15.88 | spread |
| split_volley | Uncommon | Forked | 3 | 11 | 52.33 | 52.33 | 17.44 | spread-multi |
| chain_arc | Rare | Forked | 3 | 28 | 51.81 | 54.31 | 18.1 | spread |
| ore_strike | Rare | Mined | 2 | 47 | 43.12 | 43.12 | 21.56 | single |
| risk_marker | Rare | Compressed | 1 | 0 | 0.0 | 12.66 | 12.66 | spread |
| mev_extract | Rare | Bot | 2 | 0 | 0.0 | 12.66 | 6.33 | single |
| bug_payoff | Epic | Glitched | 2 | 52 | 47.64 | 47.64 | 23.82 | single |
| partition_shot | Rare | Shard | 2 | 47 | 43.12 | 43.12 | 21.56 | single |
| all_in | Mythic | Meme | 4 | 100 | 91.26 | 211.49 | 52.87 | single |
| hammer_sync | Legendary | Node | 3 | 80 | 73.11 | 73.11 | 24.37 | single |
| cryo_ray | Legendary | Frozen | 3 | 80 | 73.11 | 78.12 | 26.04 | single |
| seam_cut | Rare | Shard | 2 | 46 | 42.18 | 42.18 | 21.09 | single |

Typed medians sit above typeless medians in every tier that has both. That is the typed-beats-typeless rule on this pricer. A rare typeless move is not a license to jump the typed rare median. None of the six backlog-12 moves are a turn-1 KO button in the census. `fork_spray` is Forkrook's turn-1 chip at power 17. `chain_arc` and `split_volley` cost 3, so they wait until turn 2. `risk_marker` is 1 AP and deals no damage. `proof_shield` is a seal, not a hit. `mev_extract` is a Bot drain. A regen cut of 1 doubles the median soak, and it is not a damage outlier. All-In prices at 52.87 per AP on this model because the ally wipe is scored as value. RV2-D4 already locked it at Mythic power 100 and out of every pool. This round does not reopen it. [C-MOVE-chain_arc] [C-MOVE-split_volley] [C-MOVE-mev_extract] [C-MOVE-proof_shield] [C-MOVE-all_in]

Stamp rarity is rolled on its own. `CanApply` does not check the move's rarity. A high stamp roll can put Glass Overclock on a common chip. [C-STAMP-RARITY-INDEPENDENT] [C-CANAPPLY-IGNORES-MINRARITY] Typical load in the grid is one potency at the move's own rarity midpoint. Max load is Glass Overclock and Pile-On, which is legal when both stamp rolls clear Epic.

## (d) Recommended package

**PROPOSAL package, three levers, no species HP edit, no AP edit:**

1. Damage ratio and the mitigation floor both use `(2 × Atk) / (Atk + Def)`.
2. Exposed's 1.15 and Shattered's Defense −1 apply on the next hit. The granting hit still gets chemistry 1.2. Shattered still chips 8% of current HP, and that chip still cannot KO. Legacy Shattered keeps stacking until the signature flag is on. Signature already refreshes. [C-SHATTER-CHIP]
3. Second offensive stamp: half of its bonus. Chemistry 1.2 and crit 1.5 stay outside the rule.

Before and after, Signature:

| Slice | Before median | After median | Before P10 | After P10 | Before turn-1 | After turn-1 | Before by turn 2 | After by turn 2 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Mid 1v1 bare | 5 | 5 | 2 | 3 | 2.4% | 0.0% | 18.3% | 8.7% |
| Mid 2v2 bare | 2 | 3 | 1 | 2 | 14.9% | 8.7% | 51.2% | 47.8% |
| Late 1v1 bare | 6 | 6 | 3 | 3 | 0.3% | 0.0% | 9.3% | 2.8% |
| Late 2v2 bare | 3 | 3 | 2 | 2 | 9.0% | 2.8% | 40.1% | 34.3% |
| Late 2v2 max | 2 | 2 | 1 | 1 | 24.6% | 15.2% | 55.4% | 54.0% |
| Glass 1v1 bare | 5 | 5 | 2 | 3 | 1.7% | 0.0% | 17.0% | 6.2% |
| Glass 1v1 max | 4 | 4 | 2 | 2 | 6.6% | 0.0% | 33.6% | 19.4% |
| Glass 2v2 max | 2 | 2 | 1 | 1 | 29.8% | 23.5% | 62.6% | 60.6% |

Named pairs, Signature. Crackett into Keyper, late even bare 1v1: turn 1 before, turn 2 after. Crackett into Balloom: 2 then 3. Crackett's own mirror: 3 then 3. Marrowhead's mirror: 3 then 3. Blockwyrm's mirror: 10 then 9.

Cycle 2 2v2 bare median goes from 2 to 3. Cycle 5 1v1 bare median stays 6. Turn-1 on Cycle 5 1v1 bare goes from 0.3% to 0.0%. Turn-1 on Cycle 5 1v1 max stamps goes from 2.1% to 0.0%.

The unmet cell is 2v2 focus with max stamps. Cycle 5 median stays 2, turn-1 falls from 24.6% to 15.2%, and Crackett into Keyper stays turn 1. Two hits still clear that body. The taper on top (`taper_order_soft_dr`) moves the Cycle 5 1v1 bare median to 9 and Blockwyrm to 11, and Crackett into Keyper in 2v2 max stamps is still turn 1. More HP does not buy that pair.

High rolls and crits are not in the deterministic grid. Crit is 1.5 on 6.25% of hits. The 10th percentile above is the fragile matchups, not a lucky roll inside one matchup.

## (e) Rules and side effects

| Rule | What this package does |
| --- | --- |
| Typed beats typeless | The curve and the stamp rule apply to both. The pricer's typed median stays above typeless. No typeless power was raised. |
| Rare typeless near a typed common | Not moved. The pricer table is the check. |
| Effects match the name | Exposed still means the foe takes more on the following hit. Shattered still chips and then cracks defense. Neither becomes a new named status. |
| Bot is AP denial | Regen cut stays 1. No new drain. |
| Meme has no chemistry | The matrix has 0 Meme cells. [C-MEME-CELLS-0] [C-MATRIX-CELLS] The package does not add one. |
| Move, modifier, and passive ticks before chemistry and status ticks | Unchanged. The proposal only moves two riders to after the granting hit's damage, which is still before end-of-turn ticks. |
| Recharge ticks on the bench | Unchanged. Not simulated. |
| Timed stat changes end with the status | Shattered's Defense drop still reverts when the status ends. |
| No new named statuses | None added. |
| Learn-pool rarity | No pool edits. No moves pulled. Empty moves stay built. Withdrawn moves stay out of pools. [C-WITHDRAWN-POOLS] [C-POOL-HEADER] |
| AP is case by case | No AP edits in the package. The pricer pass is a no-change. |
| All-In stays Mythic, full caster and ally AP wipe, no pool | Untouched. [C-MOVE-all_in] |
| Walls stay one hit, one contact, PRIOR | Untouched. Ice Wall is already 2 AP. [C-MOVE-ice_wall] [C-ICE-HITBUDGET] Blockade stays 3 AP. [C-MOVE-blockade] |

Kindled and Leak shares on the median soak move by about a point when the hit shrinks, because the percents are of max HP and the hits are what get smaller. Do not retune 6% or 10% in this package. The streamline audit already asked to leave them. Drip does not become a stall on the median body: the soak table is the bound.

Streamlined Flow drops the user's melee defense by 1 on each action while they are above 70% HP, down to −6, and cuts 1 AP. That is a self-glass lever on Humpacked. It is live code, not part of this package. Patience still ramps melee defense at each end step, cap 6. Immutable Ledger still cuts the first hit of the turn by 20% and refunds 1 AP. [C-LEDGER-20] [C-PATIENCE-HEAL]

Cofi is excluded from the taper and from this package. A later yes on the taper still makes the boss easier to survive and the same speed to kill. That warning stands.

## (f) Ranked backlog

All **PROPOSAL**. Sequenced after the streamline audit items 1–12 and after Codex plan tasks in COMBAT_ISSUES_MASTER.md. Item 12 of that audit is the pricer pass. This round's answer to item 12 is no AP change. Do not land a second edit on those rows.

| # | Action | Impact | Effort | Where | Test |
| --- | --- | --- | --- | --- | --- |
| 1 | Shattered's melee Defense −1 is applied after `CalculateDamageDetailed` returns, on the same hit. The 8% chip stays before the hit and still cannot KO. Signature refresh stays. | Removes the same-hit 1.5× defense spike. The next hit still sees Defense −1. | S | `ChemistryResolver.ApplyInstantChemistry` and the hit loop in `CombatResolver` around the Resolve call at line 2366 | `Shatter_DefenseDrop_HitsOnTheNextStrike`: one melee advantage hit into defense 52 deals the unstaged ratio; the following hit uses defense `floor(52 × 2/3)` |
| 2 | Exposed and Exploit Mark multiply the next hit, not the granting hit. They still do not stack with each other. | Cuts the Glitched same-hit 1.2 × 1.15. | S | `DamageCalculator` exploit loop, gated on a grant-turn flag set by the chemistry apply | `Exposed_DoesNotMultiplyTheGrantingHit`: first hit equals chemistry-only; second hit is ×1.15 |
| 3 | Damage ratio and the mitigation floor both use `(2×Atk)/(Atk+Def)`. | Glass pairs lose the linear spike. Equal stats unchanged. | M | `DamageCalculator.CalculateDamageDetailed` | `SoftRatio_EqualStats_MatchLinear`: atk 52 def 52 matches the old hit. `SoftRatio_SeventyIntoFortyTwo`: ratio is 140/112, not 70/42 |
| 4 | When a move has two offensive multipliers (power stamp and conditional or Pile-On), the smaller bonus is halved. One stamp is unchanged. | Max 2v2 second hit stops being 1.35 × 1.50. | M | stamp apply in `CombatResolver` where `damageMultiplier` and `powerMultiplier` are combined | `SecondStamp_HalfBonus`: 1.35 and 1.50 resolve to 1.35 × 1.25. A lone 1.35 stays 1.35 |
| 5 | No AP change on `risk_marker`, `mev_extract`, `fork_spray`, `split_volley`, `chain_arc`, `proof_shield`. Record it as the item-12 result. | Stops a later pass from repricing the wrong lever. | S | no row edit | `Backlog12_ApUnchanged` reads those CSV rows |
| 6 | Do not change species base HP in this patch. | Keeps Blockwyrm and Cofi out of a global bump. | S | no species asset | `PlayableBaseHp_Unchanged` against the current asset HP list |
| 7 | Leave Kindled at 6% and Leak at 10%. | Shares stay hit-dominated on the median soak. | S | no edit | `Kindled_Still6Percent_OfMax` and `Leak_Still10Percent_OfMax` |
| 8 | Streamlined Flow's Defense drop applies once while above 70% HP, not once per action down to −6. | Stops Humpacked from deleting their own defense. Confirm the stack before writing the cap. | S | `streamlined_flow` stage payload | `StreamlinedFlow_DefenseDrop_Once`: five actions above 70% HP leave melee defense at −1, not −5 |
| 9 | Utility AI opens a wall on the focused ally when the kit has a PRIOR block and the foe's button matches that contact. | Uses the decided one-hit wall. Does not change the field median by itself. | M | `UtilityStatusAI` | `Ai_WallsTheFocus_WhenContactMatches` |
| 10 | After 1–4, remeasure Crackett, Marrowhead, Balloom, Keyper, and the Blockwyrm mirror on this script's bands. | Confirms the glass pairs gained a turn and the wall did not become a stall. | S | this sim, pointed at the new formula | `GlassPairs_NotTurn1_OnLateEvenBare` and `BlockwyrmMirror_Under10` |

Do not combine item 6 with a yes on the taper. Do not combine item 5 with a hand-picked AP. Items 1 and 2 touch the hit loop and should land together so Exposed and Shattered do not drift. Item 3 is the same function as the floor. Item 4 is independent and can follow. Item 8 is a bug confirm, not a balance dial. Item 9 waits on DEC-AI, which is still an open decision, so it does not block 1–4.

## (g) What works, what doesn't, what could be better

**Works.** The median body is a three-hit kill, and a Cycle 5 1v1 bare median of 6 means the late game is not universally a one-shot. Type advantage at 1.2 is a readable edge. One action per turn keeps a 4 AP move off turn 1. Signature Shattered does not stack its own defense drops. The one-hit wall is a tempo tool, and the design already said it loses to a second hit.

**Doesn't.** The HP taper as the fix for Crackett. At Cycle 2, Crackett into Keyper is still turn 1 after the taper. Same-hit Shattered, because Defense −1 is a 1.5× ratio on the hit that applied it, and on Cycle 5 that is the difference between turn 1 and turn 2 into Keyper. Linear attack/defense on the bodies whose defense is in the 30s and 40s. A pricer pass that sets attack equal to defense. Expecting Ice Wall to hold a focus when the unblocked hit still kills. [C-MOVE-ice_wall]

**Could be better.** The lethal policy banks one turn for a heavy when it is at least 1.5× the chip. A player who clicks the chip every turn never throws Hammer Sync, so this census is the ceiling, not the average click. Off-type equip exceptions are in the kit, so Hopoch can press Deep Reap. High rolls and crits will still delete a hurt target. Legacy Shattered still stacks if the flag stays off.

## (h) Questions only Cronus can answer

| # | Question | Suggested default | What it blocks |
| --- | --- | --- | --- |
| Q1 | After one Crackett hit is no longer lethal, is a turn-1 kill from the second Crackett acceptable? | Yes. The taper still leaves that 2v2 pair on turn 1 and stretches every 1v1. | Item 6. |
| Q2 | Exposed and Shattered Defense on the next hit, chip on this hit? | Yes. | Items 1 and 2. |
| Q3 | Soft ratio `(2×Atk)/(Atk+Def)`, or a defense floor at 85% of attack? | Soft ratio. The floor also clears 1v1 turn-1 and is a cliff. The soft curve matches the old hit when the stats are equal. | Item 3. |
| Q4 | Half the second stamp's bonus, or a hard product cap? | Half the second bonus. A 1.35 cap also taxes a single Glass Overclock. | Item 4. |
| Q5 | Ship the HP taper as well? | No. Cycle 2 Crackett into Keyper stays turn 1, and Blockwyrm's mirror goes to 12. | Item 6. A yes reopens Cofi. |
| Q6 | Change any AP on the item-12 list, or on `seam_cut`? | No. `seam_cut` is at the rare median on the equal-stat pricer. | Item 5. |
| Q7 | Turn Signature chemistry on in the same patch as items 1 and 2? | Yes. Legacy Shattered still stacks until that flag flips. Streamline item 1 owns the flip. This round does not flip it. | The flag, not this backlog. |
| Q8 | Should Streamlined Flow's defense drop happen once, or keep falling every action? | Once, if the card is the rule. Humpacked is on the turn-1 victim list. | Item 8. |

## Check

Factual claims about current code and data are tagged in the text and re-read by `burst_ceiling_v1_check.py`. The tally is written next to this file when the check runs. Sim numbers are not hand-copied. They are the grid in `burst_ceiling_v1_results.json`.

HP-round divergence, stated once: `hp_survivability_v1_sim.py` spends leftover AP on a second cast in the same turn. This script does not. `rarity_power_audit_check.py` still expects learn weights `1, 0.72, 0.48, 0.28, 0.14, 0.06`. The asset is the RV2-D5 curve `1000, 625, 375, 163, 66.1, 17.7`. [C-AUDIT-WEIGHTS-STALE] [C-LEARN-WEIGHTS] The pricer function used here does not read those weights.

TALLY pass=90 fail=0

FAIL rows: 0.

