# Species balance v1

Proposals only. Nothing in the repo was edited. The source is the 2026-10-28 combat snapshot. The fight numbers come from `species_balance_v1_sim.py`, which starts from `projected_meta_2v2_sim.py` and follows the snapshot engine where that sim did not. Every bracketed id is a claim this check re-verifies. STAB is off. Typeless moves take the attacker's primary type, because that is what `DamageCalculator.ResolveAttackType` does.

## Key findings

Hopoch is the top of a cluster, not an island. On the fixed sim its 2v2 rate is 81.3%, and Gilarime 81.1%, Crackett 80.3%, Blockwyrm 79.2%, and Kitsauto 77.0% sit inside a few points of it. The old sim's 88.8% Hopoch rate is reproduced if you run that file unchanged, and it was a damage race without chemistry reactions. Hopoch's edge is the Staked chart plus Yield Spike: it sweeps the species Staked beats and goes to 0.0% against Gilarime and 6.2% against Kitsauto. Patience is worth about 7.4 points of field rate. Capping the Def ramp at +2, the smallest change, moves Hopoch to 78.0%. The roster median is 52.8%. Validape, the third starter, is 57.2%, a slight edge. Gilarime and Kitsauto are not. They are there because the body is net 460, and the button they actually press is not the 3 AP legendary. The wide hole is the bottom: Humpacked 12.1%, Rattlestake 11.9%, Cofi 5.9%. Kit value does not rank this table. Kreechank's priced kit is high because Bug Payoff is priced as if its debuff rider were live, and the pool never turns that rider on.

## Top changes

1. **PROPOSAL.** Cap Patience's Def ramp at +2. Hopoch moves from 81.3% to 78.0%, into the Blockwyrm band, and a Rare stops sitting on the Legendary. Effort S. `Docs/Specs/Combat/Data/Moves.csv` `patience_passive` `ChangeStage` cap `6` to `2`, then reimport the move. Test: `Patience_DefRampCapsAtPlus2` asserts the third end step does not raise Melee Def past +2, and the idle 5% heal still happens.
2. **PROPOSAL.** Do not ban Hopoch and do not pull Status Resistance. Removing the cleanse moves the field rate to 80.9%. Removing Patience entirely moves it to 74.0%, which is more than this cluster needs. The 0% into Gilarime is the Frozen chart plus a 460 body, and it should stay.
3. **PROPOSAL.** Leave `hammer_sync` and `cryo_ray` at 3 AP. Gilarime's actions are Frost Shot, not Cryo Ray. Validape already sits just above the median; Gilarime and Kitsauto do not, and the ablation says the 460 body is the reason. Do not cut those stats until Cronus says whether one starter per team is in force. This mirror fields two copies, so it is an upper bound if that cap is real.
4. **PROPOSAL.** Stop treating Rattlestake's signature as a turn of setup. AP Reserve is most of its actions, and a kit that cannot press it wins 22.3% instead of 11.9%. The learn pool has to keep the Legendary signature. The move should not spend the action when nothing in the pool costs more than 2 AP. Effort M. `Moves.csv` `ap_reserve`. Test: a Rattlestake with only its baselines and Compound Guard wins more field games than one that can spend the turn banking.
5. **PROPOSAL.** Humpacked needs attack inside the same 376 net, not a nerf of the top. Moving 16 points from melee defense to melee attack lifts it from 12.1% to 21.6%, still under the wild-common mean of 34.2%. Turning off Streamlined Flow's per-action Def drop goes to 8.8%, which is not a fix. Effort S for the stat shape, and it is not enough by itself. File `Assets/Data/Combat/ChainlingSpecies/Humpacked.asset`.

## Roster

Stats, rarity, starter flag, type, and role are the species asset. `rarity` is `RarityTier` (0 Common through 5 Mythic). Starters and Cofi also carry that field; the asset tooltip says starters and bosses sit outside the ladder, and the September archetype note still says starters are net 460 and one per team. Ghost is a zero-HP placeholder and is not in the table. Pools are `SpeciesMovePools.csv`. The 4-move loadout is rebirth 0 (`MoveLoadoutSlotRules` gives 4 slots): flagship, every passive, Uplink's ally-attack buff if Uplink is equipped, a guard's strongest wall, then the remaining moves by expected HP per AP on this body. Kit value is power_core tempo-adjusted value per AP of the active moves in that loadout, plus each passive's absolute value divided by the loadout's active AP. Power_core prices Patience as one Def stage, not six turns of ramp. The fight value of the ramp is in the sim, not in that price.

| Species | Rarity | Starter | Type | Role | HP | MA | MD | RA | RD | SPD | Net | Flagship | Loadout | Kit | 2v2 | 95% | 1v1 |
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|---:|---:|---|---:|
| Hopoch | Rare | no | Staked | MeleeStriker | 120 | 72 | 58 | 36 | 52 | 58 | 396 | `yield_spike` | yield_spike patience_passive stake_strike status_resistance | 25.4 | 81.3% | 79.7%-82.9% | 80.6% |
| Gilarime | Common | yes | Frozen | RangedGuard | 161 | 54 | 71 | 65 | 60 | 49 | 460 | `cryo_ray` | frost_shot ice_wall frost_shards cryo_ray | 19.2 | 81.1% | 79.5%-82.8% | 76.6% |
| Crackett | Epic | no | Shard | MeleeStriker | 112 | 86 | 46 | 38 | 42 | 92 | 416 | `shard_partition` | shard_partition seam_cut parallel_passive baseline_jab | 14.7 | 80.3% | 79.4%-81.2% | 75.0% |
| Blockwyrm | Legendary | no | Block | MeleeGuard | 168 | 58 | 86 | 32 | 72 | 24 | 440 | `immutable_ledger` | immutable_ledger bulwark_blow blockade stone_barrage | 16.4 | 79.2% | 77.9%-80.4% | 84.7% |
| Kitsauto | Common | yes | Bot | Speed | 139 | 76 | 54 | 60 | 49 | 82 | 460 | `fox_feint` | multi_thread_shot refined_striker fox_feint blade_flurry | 15.6 | 77.0% | 75.5%-78.4% | 78.9% |
| Minefolk | Rare | no | Mined | RangedStriker | 124 | 48 | 52 | 74 | 50 | 48 | 396 | `deep_reap` | deep_reap extraction_hit baseline_shot pickaxe_flurry | 19.6 | 72.5% | 71.2%-73.8% | 70.8% |
| Marrowhead | Uncommon | no | Shard | RangedStriker | 108 | 40 | 42 | 78 | 44 | 64 | 376 | `field_split` | field_split partition_shot precision_strike baseline_snipe | 12.8 | 64.2% | 62.6%-65.8% | 63.5% |
| Validape | Common | yes | Node | Support | 156 | 70 | 60 | 54 | 60 | 60 | 460 | `hammer_sync` | baseline_striker uplink hammer_sync pack_rally | 12.2 | 57.2% | 55.7%-58.7% | 53.8% |
| Kodiax | Uncommon | no | Mined | MeleeStriker | 124 | 70 | 52 | 36 | 48 | 46 | 376 | `ore_strike` | ore_strike deep_dig pickaxe_flurry baseline_slam | 17.1 | 53.6% | 51.9%-55.2% | 54.5% |
| Keyper | Common | no | Encrypted | Disrupt | 102 | 32 | 40 | 70 | 48 | 68 | 360 | `memory_leak` | memory_leak cipher_shot cipher_burst key_rotation | 17.7 | 52.0% | 50.0%-53.9% | 52.0% |
| Kreechank | Common | no | Glitched | Unspecified | 124 | 63 | 51 | 37 | 32 | 52 | 359 | `bug_payoff` | bug_payoff defense_corrupt bug_fix baseline_striker | 23.7 | 43.0% | 41.5%-44.6% | 43.4% |
| Deghoul | Common | no | Gas | Disrupt | 106 | 72 | 36 | 40 | 34 | 72 | 360 | `transaction_tax` | transaction_tax volatile_shot gas_bump baseline_striker | 15.5 | 40.9% | 39.4%-42.5% | 38.1% |
| Cinislug | Common | no | Burned | Unspecified | 134 | 31 | 54 | 63 | 42 | 28 | 352 | `ember_wall` | ember_wall kindling cinder_burst baseline_shot | 17.1 | 34.4% | 33.1%-35.8% | 44.7% |
| Forkrook | Uncommon | no | Forked | RangedStriker | 104 | 30 | 42 | 68 | 44 | 88 | 376 | `fork_split` | fork_split rapid_strike baseline_shot baseline_volley | 19.9 | 30.3% | 28.7%-31.9% | 28.1% |
| Balloom | Common | no | Gas | Disrupt | 130 | 68 | 34 | 40 | 32 | 52 | 356 | `gas_cloud` | gas_cloud volatile_shot gas_bump baseline_slam | 12.4 | 23.2% | 22.0%-24.3% | 25.5% |
| Humpacked | Uncommon | no | Compressed | MeleeGuard | 128 | 36 | 70 | 36 | 62 | 44 | 376 | `streamlined_flow` | streamlined_flow lean_hit barrier_wall zipped_strikes | 16.9 | 12.1% | 11.0%-13.2% | 9.6% |
| Rattlestake | Common | no | Staked | Support | 110 | 28 | 58 | 55 | 52 | 57 | 360 | `ap_reserve` | ap_reserve baseline_shot baseline_jab baseline_thrust | 13.7 | 11.9% | 10.7%-13.2% | 14.5% |
| Cofi Lootwak | Common | no | Staked | RangedGuard | 168 | 18 | 84 | 24 | 84 | 16 | 394 | `bean_sip` | civet_beam compound_guard baseline_shot bean_sip | 13.9 | 5.9% | 5.9%-5.9% | 5.9% |

**[SP-hopoch]** Hopoch Rare Staked MeleeStriker starter=0 net=396 HP 120 MA 72 MD 58 RA 36 RD 52 SPD 58 flagship yield_spike loadout yield_spike|patience_passive|stake_strike|status_resistance kit 25.4 2v2 81.3% ci 79.7%-82.9% 1v1 80.6%.

**[SP-gilarime]** Gilarime Common Frozen RangedGuard starter=1 net=460 HP 161 MA 54 MD 71 RA 65 RD 60 SPD 49 flagship cryo_ray loadout frost_shot|ice_wall|frost_shards|cryo_ray kit 19.2 2v2 81.1% ci 79.5%-82.8% 1v1 76.6%.

**[SP-crackett]** Crackett Epic Shard MeleeStriker starter=0 net=416 HP 112 MA 86 MD 46 RA 38 RD 42 SPD 92 flagship shard_partition loadout shard_partition|seam_cut|parallel_passive|baseline_jab kit 14.7 2v2 80.3% ci 79.4%-81.2% 1v1 75.0%.

**[SP-blockwyrm]** Blockwyrm Legendary Block MeleeGuard starter=0 net=440 HP 168 MA 58 MD 86 RA 32 RD 72 SPD 24 flagship immutable_ledger loadout immutable_ledger|bulwark_blow|blockade|stone_barrage kit 16.4 2v2 79.2% ci 77.9%-80.4% 1v1 84.7%.

**[SP-kitsauto]** Kitsauto Common Bot Speed starter=1 net=460 HP 139 MA 76 MD 54 RA 60 RD 49 SPD 82 flagship fox_feint loadout multi_thread_shot|refined_striker|fox_feint|blade_flurry kit 15.6 2v2 77.0% ci 75.5%-78.4% 1v1 78.9%.

**[SP-minefolk]** Minefolk Rare Mined RangedStriker starter=0 net=396 HP 124 MA 48 MD 52 RA 74 RD 50 SPD 48 flagship deep_reap loadout deep_reap|extraction_hit|baseline_shot|pickaxe_flurry kit 19.6 2v2 72.5% ci 71.2%-73.8% 1v1 70.8%.

**[SP-marrowhead]** Marrowhead Uncommon Shard RangedStriker starter=0 net=376 HP 108 MA 40 MD 42 RA 78 RD 44 SPD 64 flagship field_split loadout field_split|partition_shot|precision_strike|baseline_snipe kit 12.8 2v2 64.2% ci 62.6%-65.8% 1v1 63.5%.

**[SP-validape]** Validape Common Node Support starter=1 net=460 HP 156 MA 70 MD 60 RA 54 RD 60 SPD 60 flagship hammer_sync loadout baseline_striker|uplink|hammer_sync|pack_rally kit 12.2 2v2 57.2% ci 55.7%-58.7% 1v1 53.8%.

**[SP-kodiax]** Kodiax Uncommon Mined MeleeStriker starter=0 net=376 HP 124 MA 70 MD 52 RA 36 RD 48 SPD 46 flagship ore_strike loadout ore_strike|deep_dig|pickaxe_flurry|baseline_slam kit 17.1 2v2 53.6% ci 51.9%-55.2% 1v1 54.5%.

**[SP-keyper]** Keyper Common Encrypted Disrupt starter=0 net=360 HP 102 MA 32 MD 40 RA 70 RD 48 SPD 68 flagship memory_leak loadout memory_leak|cipher_shot|cipher_burst|key_rotation kit 17.7 2v2 52.0% ci 50.0%-53.9% 1v1 52.0%.

**[SP-kreechank]** Kreechank Common Glitched Unspecified starter=0 net=359 HP 124 MA 63 MD 51 RA 37 RD 32 SPD 52 flagship bug_payoff loadout bug_payoff|defense_corrupt|bug_fix|baseline_striker kit 23.7 2v2 43.0% ci 41.5%-44.6% 1v1 43.4%.

**[SP-deghoul]** Deghoul Common Gas Disrupt starter=0 net=360 HP 106 MA 72 MD 36 RA 40 RD 34 SPD 72 flagship transaction_tax loadout transaction_tax|volatile_shot|gas_bump|baseline_striker kit 15.5 2v2 40.9% ci 39.4%-42.5% 1v1 38.1%.

**[SP-cinislug]** Cinislug Common Burned Unspecified starter=0 net=352 HP 134 MA 31 MD 54 RA 63 RD 42 SPD 28 flagship ember_wall loadout ember_wall|kindling|cinder_burst|baseline_shot kit 17.1 2v2 34.4% ci 33.1%-35.8% 1v1 44.7%.

**[SP-forkrook]** Forkrook Uncommon Forked RangedStriker starter=0 net=376 HP 104 MA 30 MD 42 RA 68 RD 44 SPD 88 flagship fork_split loadout fork_split|rapid_strike|baseline_shot|baseline_volley kit 19.9 2v2 30.3% ci 28.7%-31.9% 1v1 28.1%.

**[SP-balloom]** Balloom Common Gas Disrupt starter=0 net=356 HP 130 MA 68 MD 34 RA 40 RD 32 SPD 52 flagship gas_cloud loadout gas_cloud|volatile_shot|gas_bump|baseline_slam kit 12.4 2v2 23.2% ci 22.0%-24.3% 1v1 25.5%.

**[SP-humpacked]** Humpacked Uncommon Compressed MeleeGuard starter=0 net=376 HP 128 MA 36 MD 70 RA 36 RD 62 SPD 44 flagship streamlined_flow loadout streamlined_flow|lean_hit|barrier_wall|zipped_strikes kit 16.9 2v2 12.1% ci 11.0%-13.2% 1v1 9.6%.

**[SP-rattlestake]** Rattlestake Common Staked Support starter=0 net=360 HP 110 MA 28 MD 58 RA 55 RD 52 SPD 57 flagship ap_reserve loadout ap_reserve|baseline_shot|baseline_jab|baseline_thrust kit 13.7 2v2 11.9% ci 10.7%-13.2% 1v1 14.5%.

**[SP-cofi_lootwak]** Cofi Lootwak Common Staked RangedGuard starter=0 net=394 HP 168 MA 18 MD 84 RA 24 RD 84 SPD 16 flagship bean_sip loadout civet_beam|compound_guard|baseline_shot|bean_sip kit 13.9 2v2 5.9% ci 5.9%-5.9% 1v1 5.9%.

## Win rates

2v2 is two copies versus two copies, no mirrors, 48 trials, seed 20261028. The interval is a 95% normal interval on the mean of the 17 matchup rates, using binomial variance inside each matchup. 1v1 is the same pairs with one copy. The policy picks the highest expected HP per AP. A surcharge is charged to the move that applies it, so a 4 AP heavy does not beat two cleaner 2 AP hits of the same power per AP. Bulwark Blow uses Melee Def.

**[SIM-SEED]** trials 48 seed 20261028.

**[SIM-MEDIAN]** roster median 2v2 52.8%.

The previous artifact sim, unchanged, still prints the published top. That file parses a BlockWindow's third number as extra hits. The engine forces one hit and uses that number as the turn budget.

**[SIM-LEGACY]** unchanged projected sim, 40 trials, seed 20261028: hopoch 88.8% crackett 82.4% gilarime 80.0% kitsauto 77.8% minefolk 73.8% validape 73.5%.

**[FIX-WALL]** ApplyBlockWindow sets hitsRemaining = 1 at UtilityEffectExecutor.cs:957. The importer forces hitBudget = 1 at Combat2DataImporter.cs:1025.

**[FIX-PATIENCE]** Patience heals 5% max HP when the user used no damaging move. Call site CombatResolver.cs:4737. The Def +1 is the move's ChangeStage, cap 6.

**[FIX-KINDLE]** Kindling applies Kindled for 1 end step at CombatResolver.cs:5681. The old sim used 2.

**[FIX-CLEANSE]** CleanseLongestRemaining keeps only General-origin debuffs. StatusProcessor.cs:931. Chemistry statuses stay. Status Resistance is a 50% roll.

**[FIX-STAB]** enableStab is 0 at CombatResolverConfig_Default.asset:24.

**[FIX-SLOTS]** rebirth 0 has 4 move slots. MoveLoadoutSlotRulesTests.cs:12.

Ablation replays that species against the field with one factor set to the roster median, same pair seeds. Stats: each of the six base stats set to the roster median of that stat. Passive: passives stay equipped and do nothing. Typing: chemistry multiplier 1 and no reaction, both ways. Pool: the active slots become generic 2 AP hits at the median 2 AP power in these loadouts, typed as the species, passives kept. A positive number is how many points of win rate that factor was adding.

**[ABL-MED-STATS]** median base stats hp=124 ma=56 md=53 ra=47 rd=48 spd=54, generic power 30.

| Species | Stats | Passive | Typing | Pool |
|---|---:|---:|---:|---:|
| Hopoch | +12.3 | +3.2 | -0.1 | +29.2 |
| Gilarime | +35.3 | -4.7 | -9.9 | +19.0 |
| Crackett | +19.5 | -1.6 | -5.4 | +15.0 |
| Blockwyrm | +42.3 | +20.3 | -11.9 | +19.7 |
| Kitsauto | +41.4 | -6.1 | +5.0 | +16.8 |
| Minefolk | +11.8 | +0.0 | +6.6 | +23.3 |
| Marrowhead | +9.4 | -0.6 | +0.1 | +18.1 |
| Validape | +24.3 | -4.4 | -4.2 | +1.3 |
| Kodiax | +3.6 | -2.9 | +2.5 | +13.1 |
| Keyper | +24.1 | -0.1 | +2.5 | +18.5 |
| Kreechank | -10.7 | -4.7 | -0.5 | +15.7 |
| Deghoul | +35.0 | +0.7 | +1.7 | +15.7 |
| Cinislug | +4.5 | +1.7 | +6.1 | -9.7 |
| Forkrook | -1.3 | +0.1 | +7.8 | -7.8 |
| Balloom | -9.2 | +0.9 | -1.5 | +5.1 |
| Humpacked | +2.1 | +3.2 | -0.7 | -3.2 |
| Rattlestake | +10.5 | -4.8 | +1.7 | -12.3 |
| Cofi Lootwak | -0.4 | +0.0 | +0.0 | -11.8 |

**[ABL-hopoch]** hopoch ablation points stats +12.3 passive +3.2 typing -0.1 pool +29.2.

**[ABL-gilarime]** gilarime ablation points stats +35.3 passive -4.7 typing -9.9 pool +19.0.

**[ABL-crackett]** crackett ablation points stats +19.5 passive -1.6 typing -5.4 pool +15.0.

**[ABL-blockwyrm]** blockwyrm ablation points stats +42.3 passive +20.3 typing -11.9 pool +19.7.

**[ABL-kitsauto]** kitsauto ablation points stats +41.4 passive -6.1 typing +5.0 pool +16.8.

**[ABL-minefolk]** minefolk ablation points stats +11.8 passive +0.0 typing +6.6 pool +23.3.

**[ABL-marrowhead]** marrowhead ablation points stats +9.4 passive -0.6 typing +0.1 pool +18.1.

**[ABL-validape]** validape ablation points stats +24.3 passive -4.4 typing -4.2 pool +1.3.

**[ABL-kodiax]** kodiax ablation points stats +3.6 passive -2.9 typing +2.5 pool +13.1.

**[ABL-keyper]** keyper ablation points stats +24.1 passive -0.1 typing +2.5 pool +18.5.

**[ABL-kreechank]** kreechank ablation points stats -10.7 passive -4.7 typing -0.5 pool +15.7.

**[ABL-deghoul]** deghoul ablation points stats +35.0 passive +0.7 typing +1.7 pool +15.7.

**[ABL-cinislug]** cinislug ablation points stats +4.5 passive +1.7 typing +6.1 pool -9.7.

**[ABL-forkrook]** forkrook ablation points stats -1.3 passive +0.1 typing +7.8 pool -7.8.

**[ABL-balloom]** balloom ablation points stats -9.2 passive +0.9 typing -1.5 pool +5.1.

**[ABL-humpacked]** humpacked ablation points stats +2.1 passive +3.2 typing -0.7 pool -3.2.

**[ABL-rattlestake]** rattlestake ablation points stats +10.5 passive -4.8 typing +1.7 pool -12.3.

**[ABL-cofi_lootwak]** cofi_lootwak ablation points stats -0.4 passive +0.0 typing +0.0 pool -11.8.

## Hopoch

Patience is a real Def ramp. The utility is `ChangeStage:MeleeDef:1:100%:Self:6`, so the cap is +6, which is also the global stage cap, so the field does not bind. The resolver also heals 5% max HP on an end step with no damaging move. In this policy Hopoch only presses Yield Spike, so the heal almost never fires and the ramp does. Yield Spike applies HODLed for 2 end steps. The status's stage is repeating, and the expiring step reverts it, so the Def that survives into an action window is +1. Status Resistance cleanses one General debuff at 50%, longest remaining. It does not cleanse chemistry, and it does not cleanse HODLed.

**[HOP-DATA]** patience_passive utility contains ChangeStage:MeleeDef:1:100%:Self:6 at Moves.csv:142. yield_spike applies HODLed:2 at Moves.csv:145. HODLed stage MeleeDef:1:false at Statuses.csv:36.

Matchups, Hopoch's win rate. This is a chart gap with a sturdy body, not a 100% format.

| Foe | Hopoch |
|---|---:|
| Gilarime | 0.0% |
| Crackett | 100.0% |
| Blockwyrm | 89.6% |
| Kitsauto | 6.2% |
| Minefolk | 49.0% |
| Marrowhead | 95.8% |
| Validape | 100.0% |
| Kodiax | 87.5% |
| Keyper | 72.9% |
| Kreechank | 100.0% |
| Deghoul | 81.2% |
| Cinislug | 100.0% |
| Forkrook | 100.0% |
| Balloom | 100.0% |
| Humpacked | 100.0% |
| Rattlestake | 100.0% |
| Cofi Lootwak | 100.0% |

**[HOP-MU]** gilarime 0.0% crackett 100.0% blockwyrm 89.6% kitsauto 6.2% minefolk 49.0% marrowhead 95.8% validape 100.0% kodiax 87.5% keyper 72.9% kreechank 100.0% deghoul 81.2% cinislug 100.0% forkrook 100.0% balloom 100.0% humpacked 100.0% rattlestake 100.0% cofi_lootwak 100.0%.

Variants are the same field, Hopoch only changed.

| Variant | Field rate |
|---|---:|
| Def cap +2 | 78.0% |
| Def cap +3 | 79.4% |
| ramp only if no attack | 74.0% |
| Patience off | 74.0% |
| Status Resistance off | 80.9% |
| HODLed duration 3 | 81.9% |

**[HOP-VAR]** cap2 78.0% cap3 79.4% idle 74.0% no_patience 74.0% no_sr 80.9% hodl3 81.9%.

Cap +2 is the smallest fix that puts Hopoch (78.0%) next to Blockwyrm (79.2%) instead of above the cluster. The other seventeen species each pick up about 0.2 points on average, because Hopoch is one of seventeen opponents. HODLed at duration 3, the open +2 peak, moves Hopoch to 81.9%. That is not a species-balance lever.

## Bottom

Wild common mean is 34.2%. The species under that, and the uncommons under the commons, are the hole. Cofi is not in that mean.

**[BOT-COMMON]** wild common mean 34.2%.

Rattlestake (11.9%) spends the fight on AP Reserve. Nothing else in the pool costs more than 2. A loadout that cannot press the bank wins 22.3%. Rule applied: build the weak common, do not nerf a higher tier to hide it. The band still requires the Legendary signature in the learn pool, so the change is the move, not the pool membership.

Humpacked (12.1%) is Uncommon and under every wild common except Rattlestake. Offenses are 36 and 36. A same-net shift of 16 into melee attack reaches 21.6%. Removing the Def drop on Streamlined Flow reaches 8.8%. Neither reaches the common mean. The legal damaging swaps do not beat the moves it already has on a neutral board. Rule applied: build the uncommon that is losing to commons. Do not nerf Crackett or Blockwyrm to manufacture a gap. A new Compressed common would break the learn-pool plan's 'existing moves only' line, so that stays a question.

Balloom (23.2%) presses Gas Bump, not Gas Cloud and not Volatile Shot. Replacing Volatile Shot with Impact Knuckle, which passes the band, goes to 22.7%. That is not a gain. Shifting 12 net from HP to melee defense goes to 30.0%. Small, and it stays a common. Worth doing only as a shape fix, not as a rescue.

Deghoul (40.9%) is already one of the better commons. The same Impact Knuckle swap goes to 43.1%. Not enough to spend a pool edit. Forkrook (30.3%) is Uncommon and under several commons. The same swap goes to 30.6%. Fork Split stays at 4 AP because 4 AP Legendaries were not cut. The body is ranged, so a melee knuckle does not feed it.

Cinislug (34.4%) is a slow common whose wall is the signature and whose damage button is Pulse Shot. Kodiax (53.6%) and Keyper (52.0%) sit on the median. Kreechank (43.0%) presses Bug Payoff and the rider stays off. Counting Def stages as the missing debuff moves it to 42.5%. The open question does not fix the species.

Cofi (5.9%) beats Rattlestake and loses every other mirror. It is the uncatchable boss. This 2v2 does not get healthier if the boss learns to win it. Leave the pool, which is exempt from the band.

**[PROBE]** balloom_md 30.0% balloom_refined 22.7% deghoul_refined 43.1% forkrook_refined 30.6% humpacked_ma 21.6% humpacked_no_def 8.8% rattlestake_no_bank 22.3%.

**[KREE-Q]** kreechank with Def stages counted as debuffs 42.5% versus base 43.0%.

**[BAND-balloom]** balloom replacing volatile_shot with refined_striker band failures none.

**[BAND-deghoul]** deghoul replacing volatile_shot with refined_striker band failures none.

**[BAND-forkrook]** forkrook replacing baseline_shot with refined_striker band failures none.

**[BAND-NOW]** current pool band failures none.

## Starters

The median is 52.8%. Validape is 57.2% (+4.5 points). Gilarime is 81.1% (+28.4). Kitsauto is 77.0% (+24.2). Validape is the slight edge. The other two are in the top cluster.

**[ST-EDGE]** median 52.8% validape 57.2% gilarime 81.1% kitsauto 77.0%.

Gilarime's stat ablation removes +35.3 points and its pool removes +19.0. Kitsauto's stat ablation removes +41.4. Both bodies are net 460. Cryo Ray and Hammer Sync are 3 AP, and that decision stands. The action mix is the reason not to relitigate it: Gilarime does not press Cryo Ray, and Validape presses Hammer Sync as the leftover when it has 3 AP, not as the whole plan.

**[ST-MIX]** gilarime frost_shot 100% ; kitsauto refined_striker 60%, fox_feint 25%, multi_thread_shot 14% ; validape baseline_striker 83%, hammer_sync 11%, pack_rally 5%.

**[ST-AP]** hammer_sync AP 3 at Moves.csv:198. cryo_ray AP 3 at Moves.csv:200.

**[ST-WHO]** isStarter species with HP gilarime, kitsauto, validape.

## Rarity and strength

There is a species rarity field. `SpeciesDefinitionSO.rarity` is a `RarityTier`. The September archetype note said no species had one. The assets have it now. Starters are flagged `isStarter` and the field on those assets is still Common. Cofi's field is Common and the design note calls it the boss outside the ladder. Ghost has the field and zero HP.

**[RAR-FIELD]** rarity field present on 19 species assets. Ghost HP 0.

**[RAR-SEC]** every playable species has secondary type None. The sim's dual-type relation score does not change a result.

Wild ladder only. Starters and Cofi are out. Mean 2v2 by the asset tier:

| Tier | N | Mean | Low | High |
|---|---:|---:|---:|---:|
| Common | 6 | 34.2% | 11.9% | 52.0% |
| Uncommon | 4 | 40.0% | 12.1% | 64.2% |
| Rare | 2 | 76.9% | 72.5% | 81.3% |
| Epic | 1 | 80.3% | 80.3% | 80.3% |
| Legendary | 1 | 79.2% | 79.2% | 79.2% |

**[RAR-TIER]** Common n=6 mean 34.2% low 11.9% high 52.0% ; Uncommon n=4 mean 40.0% low 12.1% high 64.2% ; Rare n=2 mean 76.9% low 72.5% high 81.3% ; Epic n=1 mean 80.3% low 80.3% high 80.3% ; Legendary n=1 mean 79.2% low 79.2% high 79.2%.

Harder is not cleanly stronger. Rare Hopoch is above Legendary Blockwyrm before the Patience cap, and Epic Crackett is level with that Legendary. Uncommon Humpacked and Forkrook lose to Common Keyper, Kreechank, and Deghoul. The move-rarity rule was that power tracks obtain difficulty and you trim the cheap end. Here the cheap wilds are mostly already the weak end, so the trim is Hopoch's ramp, not another pass at commons. The uncommons that lost to commons get built, not the legendaries buffed. Mythic has no species. That matches the empty Mythic slot in the archetype note. No new species-rarity scale is proposed. The field is already there. It is not what the win rate follows.

## Backlog

| # | Proposal | Impact | Effort | Where | Predicted rate | Test |
|---|---|---|---|---|---|---|
| 1 | Patience Def cap +2 | Hopoch off the top of the cluster | S | Moves.csv:142 patience_passive cap 6 to 2 | Hopoch 81.3% to 78.0% | Patience_DefRampCapsAtPlus2 |
| 2 | Do not spend the turn on AP Reserve when the pool has no 3 AP attack | Rattlestake stops skipping | M | Moves.csv ap_reserve | Rattlestake 11.9% to 22.3% if the action is not taken | Rattlestake_BankIsNotTheOnlyAction |
| 3 | Humpacked +16 melee attack, -16 melee defense, same net | Uncommon stops being the floor | S | Humpacked.asset | Humpacked 12.1% to 21.6% | Humpacked_SameNetMeleeShift |
| 4 | Balloom +12 melee defense, -12 HP, same net | Common glass cannon, small | S | Balloom.asset | Balloom 23.2% to 30.0% | Balloom_SameNetDefenseShift |
| 5 | Leave hammer_sync and cryo_ray at 3 AP | Stops a relitigation | S | Moves.csv:198 and Moves.csv:200 | No rate change. The buttons are Frost Shot and Impact Knuckle | StarterHeavies_StayAtAp3 |
| 6 | Do not replace Volatile Shot with Impact Knuckle | Tested, no gain | S | SpeciesMovePools.csv balloom and deghoul | Balloom 22.7%, Deghoul 43.1% | Band check already passes; do not ship it |
| 7 | Do not replace Forkrook's Pulse Shot with Impact Knuckle | Tested, flat | S | SpeciesMovePools.csv forkrook | Forkrook 30.6% | Band check passes; the body is ranged |
| 8 | Leave Bug Payoff's stage rule alone for this pass | Open question, no species lift | S | MoveResolveProfile.CountStatuses | Kreechank 43.0% to 42.5% | DefenseCorrupt_DoesNotIncrementDebuffCount today |
| 9 | Leave HODLed at the move's 2 steps | Open question, Hopoch barely moves | S | Moves.csv:145 | Hopoch 81.9% if duration 3 | YieldSpike_HODLedPeaksAtPlus1_OnThisCsv |
| 10 | Leave Cofi's pool | Boss, not a PvP body | S | SpeciesMovePools.csv cofi_lootwak, exempt | Cofi 5.9%, only beats Rattlestake | Cofi_ExemptFromBodyBand |

## What works, what does not, what could be better

What works. The wild stat ladder is real: Legendary Blockwyrm and Epic Crackett are in the top cluster for stat reasons, and the ablation says so. Minefolk, the Rare that was drawn as Hopoch's check, splits that matchup. Typed chemistry is doing the job the chart asked for. Starters were not given a second copy of a 3 AP win button. Validape landed where a slight edge looks like a slight edge. The learn-pool band holds on every current pool. No true species is missing a rarity field anymore.

What does not. Hopoch's ramp still lets a Rare farm every Staked-beats matchup at 100%, and the cap of 6 never binds. Rattlestake's signature is a turn of nothing. Humpacked's 376 points are in defense on a body whose attacks are small, so an Uncommon loses to commons. Kit value from power_core will keep lying about Bug Payoff until the rider can turn on inside the pool. The old 2v2, with multi-hit walls and no reactions, made Hopoch look like a format problem it is not, once the engine is what the fight uses.

What could be better. Score support on the turn it creates, not as a second copy of the best hit, so Validape's Pack Rally is a plan and not 5% of actions. Give Rattlestake one legal heavy before the bank is a signature. Give Humpacked a Compressed hit that is allowed to be better than Zipped Strikes without a new move, if one exists that this search missed, or allow one new common. Run the next robin with one starter per team if that cap is real, because two Gilarime is not the format the 460 budget was written for.

**[LOCKS]** three denied actions after a drain, by species: cinislug 48 deghoul 59 hopoch 9 kreechank 2.

## Questions only Cronus can answer

1. Is one starter per team actually enforced in the 2v2 this table is about? Default: yes, so do not cut the 460 bodies off a two-copy mirror. Gilarime at median stats falls to 45.8%, which is under the roster median, so a blunt stat wipe overshoots the slight edge. Blocks a starter stat trim.
2. Cap Patience at +2, or leave the ramp because the cluster already overlaps? Default: cap at +2. Hopoch 81.3% to 78.0%. Blocks the Moves.csv edit.
3. HODLed persistent peak +1 or +2? Default: leave the move at 2 steps. Duration 3 moves Hopoch to 81.9%. Blocks nothing else in this table.
4. Does Bug Payoff count Def stages? Default: leave it open. Kreechank goes to 42.5% if stages count, from 43.0%. Blocks nothing you would ship for species rate.
5. May Humpacked get a new Compressed common, given existing moves do not lift it to the common mean? Default: no new move. Ship the same-net melee shift only, and accept the species stays soft. Blocks a pool add.
6. Should AP Reserve stay a full action in a pool with no expensive attack? Default: no. Keep it as the signature in the learn pool so the band still holds, and stop it consuming the turn. Blocks the move edit, not the pool.
7. Viral Surge versus the Mythic median, and Burned Tokens' debuff flag? Default: unchanged. Neither is in a species pool here, so neither moves a win rate. Blocks nothing in this round.

## Check

**[TALLY]** 65 PASS, 0 FAIL, 65 claims.

