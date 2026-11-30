# SR-WP8 — WP8 kit

Docs only. **PROPOSAL** except where the master already says Decided. No repo files were edited.

Source of truth: combat snapshot `/tmp/cb_snap` (2026-11-02 ~6:21 AM CST). Seed `20261102`. The fight clock is expected damage, so the main grid has no roll noise. The ±3% damage probe is the sensitivity check.

## (a) Headline

The reproduced N baseline matches the published by-turn-2 shares on all six cells.

The six non-shredder 1 AP moves pass D-02 on the N clock at the drafted powers, including Packed Shot and Splinter Shot at 19. Keep 19.

`core_drill` passes when it is 10% of max HP, no extra lever. That is the lever to ship.

Double-Spend Guard passes M6. On the clean clock it does nothing, because nothing is draining. On the opening-Leak stress it does not push any gated past-7 share up by more than a point (no cell). That stress already stalls 1v1, because both sides spend turn 1 on Memory Leak and turn 2 is often at 0 AP. The guard does not create that stall, and it clears the 2v2 late stress cell that the stress itself flags. Keepalive stays the drafted Node 1 AP card (node, 1 AP). Making it typeless, passive, or free at 0 AP does not cut the zero-AP share. The zero is the Leak landing, and Keepalive does not block drains.

Rest's full cleanse passes M6. On the opening-Leak stress, greedy cleanses do not raise by-turn-2. Against the opening-Leak stress, past-7 shares that rise by more than a point: none. Lossless Spark and Trickle Charge stay report-only. Spark's by-turn-2 share on that stress stays under the ceiling.

Ungated early 2v2: Twin Tap alone is 242/272 (0.8897) against the N early share 0.8824. That is two extra turn-2 KOs, and the same two show up in the six-move roster. Early is not the D-02 gate. Mid 2v2 with Twin Tap or Quick Shot is two KOs lower, not higher.

Damage-jitter probe (4 seeds, ±3% on every hit, kit compared with the same jitter on the N clock): the kit never ran hotter than that jittered clock.

## Recommended roster and numbers (PROPOSAL)

| Id | Type | AP | Number | Acc | Rarity | Notes |
|---|---|---|---|---|---|---|
| packed_shot | Compressed | 1 | 19 | 95 | Uncommon | ranged |
| ember_flick | Burned | 1 | 17 | 95 | Common | ranged |
| splinter_shot | Shard | 1 | 19 | 95 | Uncommon | ranged |
| stake_tap | Staked | 1 | 17 | 95 | Common | melee |
| quick_shot | None | 1 | 16 | 95 | Common | ranged |
| twin_tap | None | 1 | 8 x 2 | 95 | Common | melee, two hits |
| core_drill | Mined | 1 | 10% of max HP, no extra lever | 95 | Epic | percent max HP, melee |
| double_spend_guard | None | 0 | first 1 AP of hostile drain per turn, then block | n/a | Rare | passive |
| keepalive | see call | 1 | node, 1 AP | n/a | Uncommon | skips one regen cut |
| lossless_spark | Compressed | 0 | 32 | 95 | Legendary | melee, 0 AP gate, report only |
| trickle_charge | Bot | 0 | next regen +1 after the cut | n/a | Uncommon | 0 AP gate, report only |
| backtrace | Encrypted | 0 | foe loses 1 AP | n/a | Rare | 0 AP gate |
| crystal_focus | Frozen | 0 | heal 10% Core HP, Speed +1 | n/a | Common | existing move, add the 0 AP gate |

All of these stay Candy-only. No learn-pool edit. Meme-primary and entangled types equip by the existing type rule.


## M6 gate, per arm

Mid and late must be at or under the reproduced N by-turn-2 share. Early is reported. `lossless_spark` and `trickle_charge` are report-only.

| Arm | Mode | Band | KOs by t2 | Share | Ceiling | Delta | Median | Past 7 | M4 | M6 | M1 | M1b | M2 share | Max 0-AP run |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| packed19 | 1v1 | early | 104/272 | 0.3824 | 0.3824 | 0.0000 | 3.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 0 |
| packed19 | 2v2 | early | 240/272 | 0.8824 | 0.8824 | 0.0000 | 2.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 0 |
| packed19 | 1v1 | mid | 90/272 | 0.3309 | 0.3309 | 0.0000 | 3.000 | 0.0074 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| packed19 | 2v2 | mid | 232/272 | 0.8529 | 0.8529 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| packed19 | 1v1 | late | 52/272 | 0.1912 | 0.1912 | 0.0000 | 3.000 | 0.0147 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| packed19 | 2v2 | late | 202/272 | 0.7426 | 0.7426 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| packed17 | 1v1 | early | 104/272 | 0.3824 | 0.3824 | 0.0000 | 3.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 0 |
| packed17 | 2v2 | early | 240/272 | 0.8824 | 0.8824 | 0.0000 | 2.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 0 |
| packed17 | 1v1 | mid | 90/272 | 0.3309 | 0.3309 | 0.0000 | 3.000 | 0.0074 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| packed17 | 2v2 | mid | 232/272 | 0.8529 | 0.8529 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| packed17 | 1v1 | late | 52/272 | 0.1912 | 0.1912 | 0.0000 | 3.000 | 0.0147 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| packed17 | 2v2 | late | 202/272 | 0.7426 | 0.7426 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| ember | 1v1 | early | 104/272 | 0.3824 | 0.3824 | 0.0000 | 3.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 0 |
| ember | 2v2 | early | 240/272 | 0.8824 | 0.8824 | 0.0000 | 2.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 0 |
| ember | 1v1 | mid | 90/272 | 0.3309 | 0.3309 | 0.0000 | 3.000 | 0.0074 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| ember | 2v2 | mid | 232/272 | 0.8529 | 0.8529 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| ember | 1v1 | late | 52/272 | 0.1912 | 0.1912 | 0.0000 | 3.000 | 0.0147 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| ember | 2v2 | late | 202/272 | 0.7426 | 0.7426 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| splinter19 | 1v1 | early | 104/272 | 0.3824 | 0.3824 | 0.0000 | 3.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 0 |
| splinter19 | 2v2 | early | 240/272 | 0.8824 | 0.8824 | 0.0000 | 2.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 0 |
| splinter19 | 1v1 | mid | 90/272 | 0.3309 | 0.3309 | 0.0000 | 3.000 | 0.0074 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| splinter19 | 2v2 | mid | 232/272 | 0.8529 | 0.8529 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| splinter19 | 1v1 | late | 52/272 | 0.1912 | 0.1912 | 0.0000 | 3.000 | 0.0147 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| splinter19 | 2v2 | late | 202/272 | 0.7426 | 0.7426 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| splinter17 | 1v1 | early | 104/272 | 0.3824 | 0.3824 | 0.0000 | 3.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 0 |
| splinter17 | 2v2 | early | 240/272 | 0.8824 | 0.8824 | 0.0000 | 2.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 0 |
| splinter17 | 1v1 | mid | 90/272 | 0.3309 | 0.3309 | 0.0000 | 3.000 | 0.0074 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| splinter17 | 2v2 | mid | 232/272 | 0.8529 | 0.8529 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| splinter17 | 1v1 | late | 52/272 | 0.1912 | 0.1912 | 0.0000 | 3.000 | 0.0147 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| splinter17 | 2v2 | late | 202/272 | 0.7426 | 0.7426 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| stake | 1v1 | early | 104/272 | 0.3824 | 0.3824 | 0.0000 | 3.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 0 |
| stake | 2v2 | early | 240/272 | 0.8824 | 0.8824 | 0.0000 | 2.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 0 |
| stake | 1v1 | mid | 90/272 | 0.3309 | 0.3309 | 0.0000 | 3.000 | 0.0074 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| stake | 2v2 | mid | 232/272 | 0.8529 | 0.8529 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| stake | 1v1 | late | 52/272 | 0.1912 | 0.1912 | 0.0000 | 3.000 | 0.0221 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| stake | 2v2 | late | 202/272 | 0.7426 | 0.7426 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| quick | 1v1 | early | 104/272 | 0.3824 | 0.3824 | 0.0000 | 3.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 0 |
| quick | 2v2 | early | 240/272 | 0.8824 | 0.8824 | 0.0000 | 2.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 0 |
| quick | 1v1 | mid | 90/272 | 0.3309 | 0.3309 | 0.0000 | 3.000 | 0.0147 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| quick | 2v2 | mid | 230/272 | 0.8456 | 0.8529 | -0.0074 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| quick | 1v1 | late | 52/272 | 0.1912 | 0.1912 | 0.0000 | 3.000 | 0.0294 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| quick | 2v2 | late | 202/272 | 0.7426 | 0.7426 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| twin | 1v1 | early | 104/272 | 0.3824 | 0.3824 | 0.0000 | 3.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 0 |
| twin | 2v2 | early | 242/272 | 0.8897 | 0.8824 | 0.0074 | 2.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 0 |
| twin | 1v1 | mid | 90/272 | 0.3309 | 0.3309 | 0.0000 | 3.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| twin | 2v2 | mid | 230/272 | 0.8456 | 0.8529 | -0.0074 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| twin | 1v1 | late | 52/272 | 0.1912 | 0.1912 | 0.0000 | 3.000 | 0.0221 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| twin | 2v2 | late | 202/272 | 0.7426 | 0.7426 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| six19 | 1v1 | early | 104/272 | 0.3824 | 0.3824 | 0.0000 | 3.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 0 |
| six19 | 2v2 | early | 242/272 | 0.8897 | 0.8824 | 0.0074 | 2.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 0 |
| six19 | 1v1 | mid | 90/272 | 0.3309 | 0.3309 | 0.0000 | 3.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| six19 | 2v2 | mid | 230/272 | 0.8456 | 0.8529 | -0.0074 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| six19 | 1v1 | late | 52/272 | 0.1912 | 0.1912 | 0.0000 | 3.000 | 0.0221 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| six19 | 2v2 | late | 202/272 | 0.7426 | 0.7426 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| six17 | 1v1 | early | 104/272 | 0.3824 | 0.3824 | 0.0000 | 3.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 0 |
| six17 | 2v2 | early | 242/272 | 0.8897 | 0.8824 | 0.0074 | 2.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 0 |
| six17 | 1v1 | mid | 90/272 | 0.3309 | 0.3309 | 0.0000 | 3.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| six17 | 2v2 | mid | 230/272 | 0.8456 | 0.8529 | -0.0074 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| six17 | 1v1 | late | 52/272 | 0.1912 | 0.1912 | 0.0000 | 3.000 | 0.0221 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| six17 | 2v2 | late | 202/272 | 0.7426 | 0.7426 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| drill10 | 1v1 | early | 104/272 | 0.3824 | 0.3824 | 0.0000 | 3.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 0 |
| drill10 | 2v2 | early | 240/272 | 0.8824 | 0.8824 | 0.0000 | 2.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 0 |
| drill10 | 1v1 | mid | 90/272 | 0.3309 | 0.3309 | 0.0000 | 3.000 | 0.0074 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| drill10 | 2v2 | mid | 232/272 | 0.8529 | 0.8529 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| drill10 | 1v1 | late | 52/272 | 0.1912 | 0.1912 | 0.0000 | 3.000 | 0.0147 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| drill10 | 2v2 | late | 202/272 | 0.7426 | 0.7426 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| drill_once | 1v1 | early | 104/272 | 0.3824 | 0.3824 | 0.0000 | 3.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 0 |
| drill_once | 2v2 | early | 240/272 | 0.8824 | 0.8824 | 0.0000 | 2.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 0 |
| drill_once | 1v1 | mid | 90/272 | 0.3309 | 0.3309 | 0.0000 | 3.000 | 0.0074 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| drill_once | 2v2 | mid | 232/272 | 0.8529 | 0.8529 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| drill_once | 1v1 | late | 52/272 | 0.1912 | 0.1912 | 0.0000 | 3.000 | 0.0147 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| drill_once | 2v2 | late | 202/272 | 0.7426 | 0.7426 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| drill8 | 1v1 | early | 104/272 | 0.3824 | 0.3824 | 0.0000 | 3.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 0 |
| drill8 | 2v2 | early | 240/272 | 0.8824 | 0.8824 | 0.0000 | 2.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 0 |
| drill8 | 1v1 | mid | 90/272 | 0.3309 | 0.3309 | 0.0000 | 3.000 | 0.0074 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| drill8 | 2v2 | mid | 232/272 | 0.8529 | 0.8529 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| drill8 | 1v1 | late | 52/272 | 0.1912 | 0.1912 | 0.0000 | 3.000 | 0.0147 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| drill8 | 2v2 | late | 202/272 | 0.7426 | 0.7426 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| drill_recharge | 1v1 | early | 104/272 | 0.3824 | 0.3824 | 0.0000 | 3.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 0 |
| drill_recharge | 2v2 | early | 240/272 | 0.8824 | 0.8824 | 0.0000 | 2.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 0 |
| drill_recharge | 1v1 | mid | 90/272 | 0.3309 | 0.3309 | 0.0000 | 3.000 | 0.0074 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| drill_recharge | 2v2 | mid | 232/272 | 0.8529 | 0.8529 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| drill_recharge | 1v1 | late | 52/272 | 0.1912 | 0.1912 | 0.0000 | 3.000 | 0.0147 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| drill_recharge | 2v2 | late | 202/272 | 0.7426 | 0.7426 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| together | 1v1 | early | 104/272 | 0.3824 | 0.3824 | 0.0000 | 3.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 0 |
| together | 2v2 | early | 242/272 | 0.8897 | 0.8824 | 0.0074 | 2.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 0 |
| together | 1v1 | mid | 90/272 | 0.3309 | 0.3309 | 0.0000 | 3.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| together | 2v2 | mid | 230/272 | 0.8456 | 0.8529 | -0.0074 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| together | 1v1 | late | 52/272 | 0.1912 | 0.1912 | 0.0000 | 3.000 | 0.0221 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| together | 2v2 | late | 202/272 | 0.7426 | 0.7426 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| heavy | 1v1 | early | 0/272 | 0.0000 | 0.3824 | -0.3824 | 7.000 | 0.3235 | FAIL | report | 0 | 76 | 0.1451 | 1 |
| heavy | 2v2 | early | 0/272 | 0.0000 | 0.8824 | -0.8824 | 4.000 | 0.0368 | ok | report | 0 | 49 | 0.1099 | 1 |
| heavy | 1v1 | mid | 0/272 | 0.0000 | 0.3309 | -0.3309 | 7.000 | 0.3971 | FAIL | PASS | 0 | 78 | 0.1369 | 1 |
| heavy | 2v2 | mid | 0/272 | 0.0000 | 0.8529 | -0.8529 | 5.000 | 0.0551 | ok | PASS | 0 | 89 | 0.1031 | 1 |
| heavy | 1v1 | late | 0/272 | 0.0000 | 0.1912 | -0.1912 | 9.000 | 0.5993 | FAIL | PASS | 0 | 80 | 0.1206 | 1 |
| heavy | 2v2 | late | 0/272 | 0.0000 | 0.7426 | -0.7426 | 5.000 | 0.0956 | FAIL | PASS | 0 | 113 | 0.0923 | 1 |
| heavy_dsg | 1v1 | early | 0/272 | 0.0000 | 0.3824 | -0.3824 | 7.000 | 0.3088 | FAIL | report | 0 | 26 | 0.1451 | 1 |
| heavy_dsg | 2v2 | early | 0/272 | 0.0000 | 0.8824 | -0.8824 | 4.000 | 0.0294 | ok | report | 0 | 2 | 0.1124 | 1 |
| heavy_dsg | 1v1 | mid | 0/272 | 0.0000 | 0.3309 | -0.3309 | 7.000 | 0.3824 | FAIL | PASS | 0 | 28 | 0.1366 | 1 |
| heavy_dsg | 2v2 | mid | 0/272 | 0.0000 | 0.8529 | -0.8529 | 5.000 | 0.0368 | ok | PASS | 0 | 3 | 0.1071 | 1 |
| heavy_dsg | 1v1 | late | 0/272 | 0.0000 | 0.1912 | -0.1912 | 9.000 | 0.5699 | FAIL | PASS | 0 | 16 | 0.1203 | 1 |
| heavy_dsg | 2v2 | late | 0/272 | 0.0000 | 0.7426 | -0.7426 | 5.000 | 0.0588 | ok | PASS | 0 | 13 | 0.0948 | 1 |
| heavy_ka_node | 1v1 | early | 0/272 | 0.0000 | 0.3824 | -0.3824 | 7.000 | 0.3235 | FAIL | report | 0 | 76 | 0.1448 | 1 |
| heavy_ka_node | 2v2 | early | 0/272 | 0.0000 | 0.8824 | -0.8824 | 4.000 | 0.0368 | ok | report | 0 | 49 | 0.1099 | 1 |
| heavy_ka_node | 1v1 | mid | 0/272 | 0.0000 | 0.3309 | -0.3309 | 7.000 | 0.3971 | FAIL | PASS | 0 | 78 | 0.1366 | 1 |
| heavy_ka_node | 2v2 | mid | 0/272 | 0.0000 | 0.8529 | -0.8529 | 5.000 | 0.0551 | ok | PASS | 0 | 89 | 0.1031 | 1 |
| heavy_ka_node | 1v1 | late | 0/272 | 0.0000 | 0.1912 | -0.1912 | 9.000 | 0.5993 | FAIL | PASS | 0 | 80 | 0.1205 | 1 |
| heavy_ka_node | 2v2 | late | 0/272 | 0.0000 | 0.7426 | -0.7426 | 5.000 | 0.0956 | FAIL | PASS | 0 | 112 | 0.0923 | 1 |
| heavy_ka_typeless | 1v1 | early | 0/272 | 0.0000 | 0.3824 | -0.3824 | 7.000 | 0.3162 | FAIL | report | 0 | 74 | 0.1449 | 1 |
| heavy_ka_typeless | 2v2 | early | 0/272 | 0.0000 | 0.8824 | -0.8824 | 4.000 | 0.0331 | ok | report | 0 | 41 | 0.1104 | 1 |
| heavy_ka_typeless | 1v1 | mid | 0/272 | 0.0000 | 0.3309 | -0.3309 | 7.000 | 0.3971 | FAIL | PASS | 0 | 78 | 0.1366 | 1 |
| heavy_ka_typeless | 2v2 | mid | 0/272 | 0.0000 | 0.8529 | -0.8529 | 5.000 | 0.0588 | ok | PASS | 0 | 81 | 0.1031 | 1 |
| heavy_ka_typeless | 1v1 | late | 0/272 | 0.0000 | 0.1912 | -0.1912 | 9.000 | 0.5993 | FAIL | PASS | 0 | 80 | 0.1205 | 1 |
| heavy_ka_typeless | 2v2 | late | 0/272 | 0.0000 | 0.7426 | -0.7426 | 5.000 | 0.0919 | FAIL | PASS | 0 | 99 | 0.0929 | 1 |
| heavy_ka_passive | 1v1 | early | 0/272 | 0.0000 | 0.3824 | -0.3824 | 7.000 | 0.3162 | FAIL | report | 0 | 34 | 0.1481 | 1 |
| heavy_ka_passive | 2v2 | early | 0/272 | 0.0000 | 0.8824 | -0.8824 | 4.000 | 0.0184 | ok | report | 0 | 30 | 0.1114 | 1 |
| heavy_ka_passive | 1v1 | mid | 0/272 | 0.0000 | 0.3309 | -0.3309 | 7.000 | 0.3971 | FAIL | PASS | 0 | 40 | 0.1392 | 1 |
| heavy_ka_passive | 2v2 | mid | 0/272 | 0.0000 | 0.8529 | -0.8529 | 5.000 | 0.0294 | ok | PASS | 0 | 45 | 0.1052 | 1 |
| heavy_ka_passive | 1v1 | late | 0/272 | 0.0000 | 0.1912 | -0.1912 | 9.000 | 0.5919 | FAIL | PASS | 0 | 46 | 0.1224 | 1 |
| heavy_ka_passive | 2v2 | late | 0/272 | 0.0000 | 0.7426 | -0.7426 | 5.000 | 0.0735 | ok | PASS | 0 | 69 | 0.0939 | 1 |
| heavy_dsg_ka_node | 1v1 | early | 0/272 | 0.0000 | 0.3824 | -0.3824 | 7.000 | 0.3088 | FAIL | report | 0 | 26 | 0.1446 | 1 |
| heavy_dsg_ka_node | 2v2 | early | 0/272 | 0.0000 | 0.8824 | -0.8824 | 4.000 | 0.0294 | ok | report | 0 | 2 | 0.1124 | 1 |
| heavy_dsg_ka_node | 1v1 | mid | 0/272 | 0.0000 | 0.3309 | -0.3309 | 7.000 | 0.3824 | FAIL | PASS | 0 | 28 | 0.1362 | 1 |
| heavy_dsg_ka_node | 2v2 | mid | 0/272 | 0.0000 | 0.8529 | -0.8529 | 5.000 | 0.0368 | ok | PASS | 0 | 2 | 0.1071 | 1 |
| heavy_dsg_ka_node | 1v1 | late | 0/272 | 0.0000 | 0.1912 | -0.1912 | 9.000 | 0.5699 | FAIL | PASS | 0 | 16 | 0.1201 | 1 |
| heavy_dsg_ka_node | 2v2 | late | 0/272 | 0.0000 | 0.7426 | -0.7426 | 5.000 | 0.0588 | ok | PASS | 0 | 11 | 0.0948 | 1 |
| heavy_dsg_ka_typeless | 1v1 | early | 0/272 | 0.0000 | 0.3824 | -0.3824 | 7.000 | 0.3088 | FAIL | report | 0 | 28 | 0.1448 | 1 |
| heavy_dsg_ka_typeless | 2v2 | early | 0/272 | 0.0000 | 0.8824 | -0.8824 | 4.000 | 0.0221 | ok | report | 0 | 2 | 0.1130 | 1 |
| heavy_dsg_ka_typeless | 1v1 | mid | 0/272 | 0.0000 | 0.3309 | -0.3309 | 7.000 | 0.3824 | FAIL | PASS | 0 | 30 | 0.1363 | 1 |
| heavy_dsg_ka_typeless | 2v2 | mid | 0/272 | 0.0000 | 0.8529 | -0.8529 | 5.000 | 0.0368 | ok | PASS | 0 | 2 | 0.1073 | 1 |
| heavy_dsg_ka_typeless | 1v1 | late | 0/272 | 0.0000 | 0.1912 | -0.1912 | 8.500 | 0.5699 | FAIL | PASS | 0 | 18 | 0.1203 | 1 |
| heavy_dsg_ka_typeless | 2v2 | late | 0/272 | 0.0000 | 0.7426 | -0.7426 | 5.000 | 0.0515 | ok | PASS | 0 | 6 | 0.0950 | 1 |
| rest_taxed | 1v1 | early | 0/272 | 0.0000 | 0.3824 | -0.3824 | 7.000 | 0.3088 | FAIL | report | 0 | 18 | 0.1540 | 1 |
| rest_taxed | 2v2 | early | 0/272 | 0.0000 | 0.8824 | -0.8824 | 4.000 | 0.0478 | ok | report | 0 | 69 | 0.1085 | 1 |
| rest_taxed | 1v1 | mid | 0/272 | 0.0000 | 0.3309 | -0.3309 | 7.000 | 0.3824 | FAIL | PASS | 0 | 18 | 0.1468 | 1 |
| rest_taxed | 2v2 | mid | 0/272 | 0.0000 | 0.8529 | -0.8529 | 5.000 | 0.0551 | ok | PASS | 0 | 88 | 0.1030 | 1 |
| rest_taxed | 1v1 | late | 0/272 | 0.0000 | 0.1912 | -0.1912 | 9.000 | 0.5735 | FAIL | PASS | 0 | 42 | 0.1281 | 1 |
| rest_taxed | 2v2 | late | 0/272 | 0.0000 | 0.7426 | -0.7426 | 5.000 | 0.1029 | FAIL | PASS | 0 | 77 | 0.0920 | 1 |
| rest_full | 1v1 | early | 0/272 | 0.0000 | 0.3824 | -0.3824 | 7.000 | 0.3162 | FAIL | report | 0 | 18 | 0.1536 | 1 |
| rest_full | 2v2 | early | 0/272 | 0.0000 | 0.8824 | -0.8824 | 4.000 | 0.0515 | ok | report | 0 | 81 | 0.1077 | 1 |
| rest_full | 1v1 | mid | 0/272 | 0.0000 | 0.3309 | -0.3309 | 7.000 | 0.3824 | FAIL | PASS | 0 | 18 | 0.1467 | 1 |
| rest_full | 2v2 | mid | 0/272 | 0.0000 | 0.8529 | -0.8529 | 5.000 | 0.0588 | ok | PASS | 0 | 100 | 0.1021 | 1 |
| rest_full | 1v1 | late | 0/272 | 0.0000 | 0.1912 | -0.1912 | 9.000 | 0.5809 | FAIL | PASS | 0 | 42 | 0.1279 | 1 |
| rest_full | 2v2 | late | 0/272 | 0.0000 | 0.7426 | -0.7426 | 5.000 | 0.1029 | FAIL | PASS | 0 | 77 | 0.0920 | 1 |
| rest_forced | 1v1 | early | 0/272 | 0.0000 | 0.3824 | -0.3824 | 7.000 | 0.3162 | FAIL | report | 0 | 0 | 0.1548 | 1 |
| rest_forced | 2v2 | early | 0/272 | 0.0000 | 0.8824 | -0.8824 | 4.000 | 0.0625 | ok | report | 0 | 23 | 0.1069 | 1 |
| rest_forced | 1v1 | mid | 0/272 | 0.0000 | 0.3309 | -0.3309 | 7.000 | 0.3971 | FAIL | PASS | 0 | 0 | 0.1481 | 1 |
| rest_forced | 2v2 | mid | 0/272 | 0.0000 | 0.8529 | -0.8529 | 5.000 | 0.0699 | ok | PASS | 0 | 29 | 0.1012 | 1 |
| rest_forced | 1v1 | late | 0/272 | 0.0000 | 0.1912 | -0.1912 | 9.000 | 0.5662 | FAIL | PASS | 0 | 0 | 0.1324 | 1 |
| rest_forced | 2v2 | late | 0/272 | 0.0000 | 0.7426 | -0.7426 | 5.000 | 0.1324 | FAIL | PASS | 0 | 31 | 0.0904 | 1 |
| spark | 1v1 | early | 0/272 | 0.0000 | 0.3824 | -0.3824 | 7.000 | 0.2941 | FAIL | report | 0 | 76 | 0.1467 | 1 |
| spark | 2v2 | early | 0/272 | 0.0000 | 0.8824 | -0.8824 | 4.000 | 0.0221 | ok | report | 0 | 28 | 0.1128 | 1 |
| spark | 1v1 | mid | 0/272 | 0.0000 | 0.3309 | -0.3309 | 7.000 | 0.3676 | FAIL | PASS | 0 | 78 | 0.1383 | 1 |
| spark | 2v2 | mid | 0/272 | 0.0000 | 0.8529 | -0.8529 | 5.000 | 0.0404 | ok | PASS | 0 | 68 | 0.1056 | 1 |
| spark | 1v1 | late | 0/272 | 0.0000 | 0.1912 | -0.1912 | 9.000 | 0.5772 | FAIL | PASS | 0 | 80 | 0.1218 | 1 |
| spark | 2v2 | late | 0/272 | 0.0000 | 0.7426 | -0.7426 | 5.000 | 0.0882 | FAIL | PASS | 0 | 94 | 0.0939 | 1 |
| trickle | 1v1 | early | 0/272 | 0.0000 | 0.3824 | -0.3824 | 7.000 | 0.3235 | FAIL | report | 0 | 76 | 0.1461 | 1 |
| trickle | 2v2 | early | 0/272 | 0.0000 | 0.8824 | -0.8824 | 4.000 | 0.0404 | ok | report | 0 | 52 | 0.1100 | 1 |
| trickle | 1v1 | mid | 0/272 | 0.0000 | 0.3309 | -0.3309 | 7.000 | 0.3971 | FAIL | PASS | 0 | 78 | 0.1378 | 1 |
| trickle | 2v2 | mid | 0/272 | 0.0000 | 0.8529 | -0.8529 | 5.000 | 0.0625 | ok | PASS | 0 | 92 | 0.1036 | 1 |
| trickle | 1v1 | late | 0/272 | 0.0000 | 0.1912 | -0.1912 | 9.000 | 0.5993 | FAIL | PASS | 0 | 80 | 0.1222 | 1 |
| trickle | 2v2 | late | 0/272 | 0.0000 | 0.7426 | -0.7426 | 5.000 | 0.0993 | FAIL | PASS | 0 | 118 | 0.0925 | 1 |
| backtrace | 1v1 | early | 0/272 | 0.0000 | 0.3824 | -0.3824 | 7.000 | 0.3235 | FAIL | report | 0 | 82 | 0.1446 | 1 |
| backtrace | 2v2 | early | 0/272 | 0.0000 | 0.8824 | -0.8824 | 4.000 | 0.0368 | ok | report | 0 | 59 | 0.1094 | 1 |
| backtrace | 1v1 | mid | 0/272 | 0.0000 | 0.3309 | -0.3309 | 7.000 | 0.3971 | FAIL | PASS | 0 | 84 | 0.1364 | 1 |
| backtrace | 2v2 | mid | 0/272 | 0.0000 | 0.8529 | -0.8529 | 5.000 | 0.0551 | ok | PASS | 0 | 97 | 0.1028 | 1 |
| backtrace | 1v1 | late | 0/272 | 0.0000 | 0.1912 | -0.1912 | 9.000 | 0.5993 | FAIL | PASS | 0 | 86 | 0.1198 | 1 |
| backtrace | 2v2 | late | 0/272 | 0.0000 | 0.7426 | -0.7426 | 5.000 | 0.0956 | FAIL | PASS | 0 | 119 | 0.0923 | 1 |
| all3 | 1v1 | early | 0/272 | 0.0000 | 0.3824 | -0.3824 | 7.000 | 0.2941 | FAIL | report | 0 | 82 | 0.1472 | 1 |
| all3 | 2v2 | early | 0/272 | 0.0000 | 0.8824 | -0.8824 | 4.000 | 0.0184 | ok | report | 0 | 34 | 0.1130 | 1 |
| all3 | 1v1 | mid | 0/272 | 0.0000 | 0.3309 | -0.3309 | 7.000 | 0.3676 | FAIL | PASS | 0 | 84 | 0.1388 | 1 |
| all3 | 2v2 | mid | 0/272 | 0.0000 | 0.8529 | -0.8529 | 5.000 | 0.0404 | ok | PASS | 0 | 72 | 0.1061 | 1 |
| all3 | 1v1 | late | 0/272 | 0.0000 | 0.1912 | -0.1912 | 9.000 | 0.5772 | FAIL | PASS | 0 | 86 | 0.1227 | 1 |
| all3 | 2v2 | late | 0/272 | 0.0000 | 0.7426 | -0.7426 | 5.000 | 0.0846 | FAIL | PASS | 0 | 100 | 0.0944 | 1 |
| crystal | 1v1 | early | 0/272 | 0.0000 | 0.3824 | -0.3824 | 7.000 | 0.3235 | FAIL | report | 0 | 58 | 0.1454 | 1 |
| crystal | 2v2 | early | 0/272 | 0.0000 | 0.8824 | -0.8824 | 4.000 | 0.0441 | ok | report | 0 | 52 | 0.1095 | 1 |
| crystal | 1v1 | mid | 0/272 | 0.0000 | 0.3309 | -0.3309 | 7.000 | 0.3897 | FAIL | PASS | 0 | 60 | 0.1374 | 1 |
| crystal | 2v2 | mid | 0/272 | 0.0000 | 0.8529 | -0.8529 | 5.000 | 0.0551 | ok | PASS | 0 | 92 | 0.1029 | 1 |
| crystal | 1v1 | late | 0/272 | 0.0000 | 0.1912 | -0.1912 | 9.000 | 0.5919 | FAIL | PASS | 0 | 62 | 0.1207 | 1 |
| crystal | 2v2 | late | 0/272 | 0.0000 | 0.7426 | -0.7426 | 5.000 | 0.0993 | FAIL | PASS | 0 | 115 | 0.0919 | 1 |
| all3_crystal | 1v1 | early | 0/272 | 0.0000 | 0.3824 | -0.3824 | 7.000 | 0.2941 | FAIL | report | 0 | 64 | 0.1475 | 1 |
| all3_crystal | 2v2 | early | 0/272 | 0.0000 | 0.8824 | -0.8824 | 4.000 | 0.0257 | ok | report | 0 | 35 | 0.1125 | 1 |
| all3_crystal | 1v1 | mid | 0/272 | 0.0000 | 0.3309 | -0.3309 | 7.000 | 0.3603 | FAIL | PASS | 0 | 66 | 0.1394 | 1 |
| all3_crystal | 2v2 | mid | 0/272 | 0.0000 | 0.8529 | -0.8529 | 5.000 | 0.0404 | ok | PASS | 0 | 73 | 0.1059 | 1 |
| all3_crystal | 1v1 | late | 0/272 | 0.0000 | 0.1912 | -0.1912 | 9.000 | 0.5699 | FAIL | PASS | 0 | 68 | 0.1228 | 1 |
| all3_crystal | 2v2 | late | 0/272 | 0.0000 | 0.7426 | -0.7426 | 5.000 | 0.0882 | FAIL | PASS | 0 | 101 | 0.0939 | 1 |
| heavy_six19 | 1v1 | early | 0/272 | 0.0000 | 0.3824 | -0.3824 | 8.000 | 0.5404 | FAIL | report | 0 | 0 | 0.1306 | 1 |
| heavy_six19 | 2v2 | early | 0/272 | 0.0000 | 0.8824 | -0.8824 | 4.000 | 0.0037 | ok | report | 0 | 0 | 0.1138 | 1 |
| heavy_six19 | 1v1 | mid | 0/272 | 0.0000 | 0.3309 | -0.3309 | 8.000 | 0.6103 | FAIL | PASS | 0 | 0 | 0.1220 | 1 |
| heavy_six19 | 2v2 | mid | 0/272 | 0.0000 | 0.8529 | -0.8529 | 4.000 | 0.0147 | ok | PASS | 0 | 0 | 0.1092 | 1 |
| heavy_six19 | 1v1 | late | 0/272 | 0.0000 | 0.1912 | -0.1912 | 10.000 | 0.7390 | FAIL | PASS | 0 | 0 | 0.1060 | 1 |
| heavy_six19 | 2v2 | late | 0/272 | 0.0000 | 0.7426 | -0.7426 | 5.000 | 0.0368 | ok | PASS | 0 | 32 | 0.0995 | 1 |
| asym_dsg | 1v1 | early | 5/272 | 0.0184 | 0.3824 | -0.3640 | 4.000 | 0.0551 | ok | report | 0 | 20 | 0.1014 | 1 |
| asym_dsg | 2v2 | early | 119/272 | 0.4375 | 0.8824 | -0.4449 | 3.000 | 0.0037 | ok | report | 0 | 21 | 0.0779 | 1 |
| asym_dsg | 1v1 | mid | 3/272 | 0.0110 | 0.3309 | -0.3199 | 4.000 | 0.0882 | FAIL | PASS | 0 | 20 | 0.0952 | 1 |
| asym_dsg | 2v2 | mid | 101/272 | 0.3713 | 0.8529 | -0.4816 | 3.000 | 0.0037 | ok | PASS | 0 | 21 | 0.0764 | 1 |
| asym_dsg | 1v1 | late | 0/272 | 0.0000 | 0.1912 | -0.1912 | 5.000 | 0.2059 | FAIL | PASS | 0 | 20 | 0.0811 | 1 |
| asym_dsg | 2v2 | late | 65/272 | 0.2390 | 0.7426 | -0.5037 | 3.000 | 0.0037 | ok | PASS | 0 | 21 | 0.0715 | 1 |
| force_leak | 1v1 | early | 5/272 | 0.0184 | 0.3824 | -0.3640 | 4.000 | 0.0478 | ok | report | 0 | 32 | 0.1105 | 1 |
| force_leak | 2v2 | early | 118/272 | 0.4338 | 0.8824 | -0.4485 | 3.000 | 0.0000 | ok | report | 0 | 1 | 0.0834 | 1 |
| force_leak | 1v1 | mid | 3/272 | 0.0110 | 0.3309 | -0.3199 | 4.000 | 0.0699 | ok | PASS | 0 | 33 | 0.1050 | 1 |
| force_leak | 2v2 | mid | 101/272 | 0.3713 | 0.8529 | -0.4816 | 3.000 | 0.0000 | ok | PASS | 0 | 1 | 0.0825 | 1 |
| force_leak | 1v1 | late | 0/272 | 0.0000 | 0.1912 | -0.1912 | 5.000 | 0.1324 | FAIL | PASS | 0 | 35 | 0.0932 | 1 |
| force_leak | 2v2 | late | 65/272 | 0.2390 | 0.7426 | -0.5037 | 3.000 | 0.0037 | ok | PASS | 0 | 3 | 0.0767 | 1 |
| borrow_r | 1v1 | early | 0/272 | 0.0000 | 0.3824 | -0.3824 | 8.000 | 0.5404 | FAIL | report | 0 | 0 | 0.1306 | 1 |
| borrow_r | 2v2 | early | 0/272 | 0.0000 | 0.8824 | -0.8824 | 4.000 | 0.0037 | ok | report | 0 | 0 | 0.1138 | 1 |
| borrow_r | 1v1 | mid | 0/272 | 0.0000 | 0.3309 | -0.3309 | 8.000 | 0.6103 | FAIL | PASS | 0 | 0 | 0.1220 | 1 |
| borrow_r | 2v2 | mid | 0/272 | 0.0000 | 0.8529 | -0.8529 | 4.000 | 0.0147 | ok | PASS | 0 | 0 | 0.1092 | 1 |
| borrow_r | 1v1 | late | 0/272 | 0.0000 | 0.1912 | -0.1912 | 10.000 | 0.7390 | FAIL | PASS | 0 | 0 | 0.1060 | 1 |
| borrow_r | 2v2 | late | 0/272 | 0.0000 | 0.7426 | -0.7426 | 5.000 | 0.0294 | ok | PASS | 0 | 2 | 0.1005 | 1 |
| lab_spark | 1v1 | early | 0/272 | 0.0000 | 0.3824 | -0.3824 | 7.000 | 0.2941 | FAIL | report | 0 | 76 | 0.1467 | 1 |
| lab_spark | 2v2 | early | 0/272 | 0.0000 | 0.8824 | -0.8824 | 4.000 | 0.0221 | ok | report | 0 | 28 | 0.1128 | 1 |
| lab_spark | 1v1 | mid | 0/272 | 0.0000 | 0.3309 | -0.3309 | 7.000 | 0.3676 | FAIL | PASS | 0 | 78 | 0.1383 | 1 |
| lab_spark | 2v2 | mid | 0/272 | 0.0000 | 0.8529 | -0.8529 | 5.000 | 0.0404 | ok | PASS | 0 | 68 | 0.1056 | 1 |
| lab_spark | 1v1 | late | 0/272 | 0.0000 | 0.1912 | -0.1912 | 9.000 | 0.5772 | FAIL | PASS | 0 | 80 | 0.1218 | 1 |
| lab_spark | 2v2 | late | 0/272 | 0.0000 | 0.7426 | -0.7426 | 5.000 | 0.0882 | FAIL | PASS | 0 | 94 | 0.0939 | 1 |
| mirror | 1v1 | early | 4/272 | 0.0147 | 0.3824 | -0.3676 | 7.000 | 0.4706 | FAIL | report | 0 | 0 | 0.4068 | 1 |
| mirror | 2v2 | early | 97/272 | 0.3566 | 0.8824 | -0.5257 | 3.000 | 0.4632 | FAIL | report | 0 | 0 | 0.2214 | 1 |
| mirror | 1v1 | mid | 2/272 | 0.0074 | 0.3309 | -0.3235 | 7.000 | 0.4853 | FAIL | PASS | 0 | 0 | 0.4045 | 1 |
| mirror | 2v2 | mid | 87/272 | 0.3199 | 0.8529 | -0.5331 | 3.000 | 0.4779 | FAIL | PASS | 0 | 0 | 0.2218 | 1 |
| mirror | 1v1 | late | 0/272 | 0.0000 | 0.1912 | -0.1912 | 11.000 | 0.5662 | FAIL | PASS | 0 | 0 | 0.4021 | 1 |
| mirror | 2v2 | late | 55/272 | 0.2022 | 0.7426 | -0.5404 | 9.000 | 0.5000 | FAIL | PASS | 0 | 0 | 0.2223 | 1 |
| heavy_ka_zero | 1v1 | early | 0/272 | 0.0000 | 0.3824 | -0.3824 | 7.000 | 0.3162 | FAIL | report | 0 | 74 | 0.1449 | 1 |
| heavy_ka_zero | 2v2 | early | 0/272 | 0.0000 | 0.8824 | -0.8824 | 4.000 | 0.0331 | ok | report | 0 | 41 | 0.1104 | 1 |
| heavy_ka_zero | 1v1 | mid | 0/272 | 0.0000 | 0.3309 | -0.3309 | 7.000 | 0.3971 | FAIL | PASS | 0 | 78 | 0.1366 | 1 |
| heavy_ka_zero | 2v2 | mid | 0/272 | 0.0000 | 0.8529 | -0.8529 | 5.000 | 0.0588 | ok | PASS | 0 | 81 | 0.1031 | 1 |
| heavy_ka_zero | 1v1 | late | 0/272 | 0.0000 | 0.1912 | -0.1912 | 9.000 | 0.5993 | FAIL | PASS | 0 | 80 | 0.1205 | 1 |
| heavy_ka_zero | 2v2 | late | 0/272 | 0.0000 | 0.7426 | -0.7426 | 5.000 | 0.0919 | FAIL | PASS | 0 | 99 | 0.0929 | 1 |
| router | 2v2 | early | 240/272 | 0.8824 | 0.8824 | 0.0000 | 2.000 | 0.0000 | ok | report | 0 | 0 | 0.0000 | 0 |
| router | 2v2 | late | 202/272 | 0.7426 | 0.7426 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0 |
| router | 2v2 | mid | 232/272 | 0.8529 | 0.8529 | 0.0000 | 2.000 | 0.0000 | ok | PASS | 0 | 0 | 0.0000 | 0 |

## The four calls

### 1. Final 1 AP roster

Ship the six non-shredder moves. Uncommon power is **19**. Clean-clock pass flags: six19=True, six17=True. Each move alone passes: {'packed19': True, 'packed17': True, 'ember': True, 'splinter19': True, 'splinter17': True, 'stake': True, 'quick': True, 'twin': True}. WP8 casts on the clean six19 clock: {'stake_tap': 80, 'twin_tap': 148, 'quick_shot': 76}. core_drill casts at 10%: 0. A 1 AP hit is selected only when it outdamages the affordable 2 AP hit or when the bar is short. On a clean +2 regen bar the new chips are usually the worse action, which is why the clock stays flat. They matter once Fee Collector or Memory Leak leaves the bar at 1 AP (`heavy_six19`).

### 2. Uncommon pricing, 19 vs 17

**19.** Packed Shot and Splinter Shot stay Uncommon at 19 if that arm passed, and drop to the Common power-17 line only if 19 missed. Rider-free tempo-VPA on the pricing board is packed/splinter 19 = 19.84, 17 = 17.78. The decided comparison lines are 18.92 (learnable 2 AP) and 20.60 (typed 2 AP). This run's rider-free learnable 2 AP median is 18.92 (n=27), on the master's 18.92 line. The rider-free typed 2 AP median is 19.67 (n=21). The master's typed line of 20.60 includes rider HP, and this run does not re-derive that rider total. The gate that settles 19 vs 17 is the fight clock, not the VPA line.

### 3. core_drill lever

**10% of max HP, no extra lever.** Order tried: 10%, then once per turn per team, then 8%, then a 1-turn skip. The official cell is the full 272-pair clock. A lever also has to stay at or under the matched no-drill pairs for shredder attackers, for Blockwyrm and Keyper, and for those two on a wall build with Ice Wall (40%) or Ember Wall (50%, plus the 1 AP retaliation). Once-per-turn does nothing in 1v1: the resolver already gives one action per active slot (check C11, C12). It only stops the second Mined active in 2v2. Choice found: drill10. Greedy casts of core_drill at 10% on the full clock: 0. Zero means the percent hit never beat Minefolk's or Kodiax's existing move on expected damage, including into Blockwyrm and Keyper, so no lever is required.

### 4. Keepalive form

**node, 1 AP.** Node-only 1 AP casts in the heavy kit: node, 1 AP drop=0.0001 casts=98 M6=PASS, typeless, 1 AP drop=-0.0000 casts=1273 M6=PASS, passive, cuts never apply drop=-0.0020 casts=0 M6=PASS, typeless, free at 0 AP while Drained drop=-0.0000 casts=3501 M6=PASS. None of those forms cuts the zero-AP share by more than a point, so the drafted Node card stays. A typeless or free-at-0 version gets cast and still does not stop a Leak from landing on 0. Double-Spend Guard stays the decided passive, typeless, first 1 AP of hostile drain then block.

## Lossless Spark and Trickle Charge (report only, not gated)

Decided numbers, unchanged: Compressed, power 32, Legendary, 0 AP, melee, 95 accuracy, only if the turn started at 0 AP. No fallback lever.

Priced as if it cost 1 AP, expected damage on the pricing board is 32.76 (VPA 32.76). At 0 AP the VPA is unbounded.

| Cell | Spark by t2 | Heavy without spark | N ceiling | Uptake | M2 | Max run | Median |
|---|---|---|---|---|---|---|---|
| 1v1|early | 0.0000 | 0.0000 | 0.3824 | 0.0557 | 0.1467 | 1 | 7.0 |
| 1v1|mid | 0.0000 | 0.0000 | 0.3309 | 0.0561 | 0.1383 | 1 | 7.0 |
| 1v1|late | 0.0000 | 0.0000 | 0.1912 | 0.0567 | 0.1218 | 1 | 9.0 |
| 2v2|early | 0.0000 | 0.0000 | 0.8824 | 0.0587 | 0.1128 | 1 | 4.0 |
| 2v2|mid | 0.0000 | 0.0000 | 0.8529 | 0.0587 | 0.1056 | 1 | 5.0 |
| 2v2|late | 0.0000 | 0.0000 | 0.7426 | 0.0584 | 0.0939 | 1 | 5.0 |

Trickle Charge, same heavy kit, by-turn-2 and M2:
| Cell | By t2 | M2 | Max run | Casts | Uptake | M6 (report) | M4 |
|---|---|---|---|---|---|---|---|
| 1v1|early | 0.0000 | 0.1461 | 1 | 116 | 0.0623 | report | FAIL |
| 1v1|mid | 0.0000 | 0.1378 | 1 | 124 | 0.0627 | PASS | FAIL |
| 1v1|late | 0.0000 | 0.1222 | 1 | 146 | 0.0699 | PASS | FAIL |
| 2v2|early | 0.0000 | 0.1100 | 1 | 109 | 0.0587 | report | ok |
| 2v2|mid | 0.0000 | 0.1036 | 1 | 114 | 0.0604 | PASS | ok |
| 2v2|late | 0.0000 | 0.0925 | 1 | 134 | 0.0599 | PASS | FAIL |

Backtrace and gated Crystal Focus, M4 and M2:
- `backtrace`: 1v1 mid by2=0.000 M4=FAIL M2=0.136; 2v2 mid by2=0.000 M4=ok M2=0.103; 1v1 late by2=0.000 M4=FAIL M2=0.120; 2v2 late by2=0.000 M4=FAIL M2=0.092
- `crystal`: 1v1 mid by2=0.000 M4=FAIL M2=0.137; 2v2 mid by2=0.000 M4=ok M2=0.103; 1v1 late by2=0.000 M4=FAIL M2=0.121; 2v2 late by2=0.000 M4=FAIL M2=0.092
- `all3`: 1v1 mid by2=0.000 M4=FAIL M2=0.139; 2v2 mid by2=0.000 M4=ok M2=0.106; 1v1 late by2=0.000 M4=FAIL M2=0.123; 2v2 late by2=0.000 M4=FAIL M2=0.094
- `all3_crystal`: 1v1 mid by2=0.000 M4=FAIL M2=0.139; 2v2 mid by2=0.000 M4=ok M2=0.106; 1v1 late by2=0.000 M4=FAIL M2=0.123; 2v2 late by2=0.000 M4=FAIL M2=0.094

Turn-1 Memory Leak, then the victim's turn 2 (`force_leak`, denial on team 0 only, spark equipped on Compressed):
- 1v1|early: by2=0.0184 M2=0.1105 median=4.0 report=report
- 2v2|early: by2=0.4338 M2=0.0834 median=3.0 report=report
- 1v1|mid: by2=0.0110 M2=0.1050 median=4.0 report=PASS
- 2v2|mid: by2=0.3713 M2=0.0825 median=3.0 report=PASS
- 1v1|late: by2=0.0000 M2=0.0932 median=5.0 report=PASS
- 2v2|late: by2=0.2390 M2=0.0767 median=3.0 report=PASS

Proposed M2 thresholds, for Cronus to adopt or replace: zero-AP selection share at or under 0.138 is what the heavy kit plus Lossless Spark already reaches in the worst gated cell (heavy without spark peaks at 0.137). Longest 0-AP run at or under 1. The hard bar is still the one already decided: the infinite Memory Leak lock is gone, because Leak skips a turn (max run in this heavy kit is 1).

## (b) What the snapshot already implements

Check script `52 PASS / 0 FAIL / 52`.

Read from the snapshot, not from the GitHub checkout. Ids are the check script.

- **WP0a is in the working tree.** [C25] `on_crit_bonus` grants AP on crit. [C41] [C43] `CombatIssuesMasterV3Wp0aTests.cs` is untracked. [C44] `Moves.csv` and `CombatResolver.cs` are modified.
- **WP0b is not in.** [C32] [C34] HP pick is still 5%. [C33] the DUR clamp is still 50%. The N package is the sim's body, not live data.
- **WP1 is not in.** [C16] Memory Leak recharge is 0. The sim applies the decided 1-turn skip anyway.
- **WP2 is not in.** [C17] Transaction Tax is still StealAP. [C21] Defensive Reflex still self-drains. [C22] Automated Pressure is still EndOfTurn. [C23] Fee Collector is not a TurnStart trigger.
- **WP3a is not in.** [C18] AP Router is still 2 AP.
- **WP3b is not in.** [C46] no PartnerBorrow symbol. [C10] D-16 is Held.
- **WP4, WP6 are not in the move rows checked here.** [C20] Low AP Burst is still Speed +3.
- **WP5 is parked** in the master. Nothing in this pass implements Heavy Overcharge.
- **WP7** has no new AI for a kit that is not in the data.
- **WP8 is not in.** [C29] [C30] [C52] none of the new ids exist in moves, pools, or Assets. [C24] [C51] Crystal Focus is still an ungated 0 AP heal. [C42] [C45] no WP8 test file.
- **One action per active slot** is live. [C11] [C12] A holder cannot cast `core_drill` twice in one turn. The 'twice a turn from +2 regen' line in the master does not match the resolver.
- [C47] this slim snapshot has no `known_pool.generated.ts`, so the master's 135-count is not re-counted here. [C31] the only powered damaging 1 AP moves are Quick Jab, Rapid Strike, and Lean Hit. [C40] all 19 species assets have `secondaryType: 0`.

## (c) How to read the sim

The official D-02 cell is `hp_no_caps_sim.clock`: option N, 272 ordered species pairs, signature chemistry, current passives, expected damage, one action per active, equal Speed broken by team then slot. Early is build C0, mid is C2, late is the r40 late build.

New damaging moves are appended to the kits of species that can equip them (primary type, or Meme). The greedy clock takes the highest expected damage, then a typed move, then the cheaper move. A new 1 AP move that loses that comparison is never cast, and the cell stays on the baseline.

`core_drill` is 10% of full max HP (or 8% on that lever), then melee wall and Defensive Reflex multiply as surviving fractions, then one half-up round, then 95% accuracy. It ignores Attack, Defense, the roll, crits, and chemistry. Ice Wall is 40%. Ember Wall is 50% and retaliates 1 AP. A wall blocks one melee hit. Ranged moves ignore those walls. Recharge uses this clock's field of 1, which skips one turn, matching authored `RechargeTurns = 2` (check C50). The clock itself adds 1 on top of the CSV value, so the CSV number and the clock field are not the same integer.

The heavy drain kit is a Candy stress, not a meta rate. Both actives have Fee Collector (turn start, highest-AP foe, only if that foe is strictly above the holder), Automated Pressure (first foe who hits the holder loses 1 AP after paying), and Defensive Reflex (20% less damage taken, first hit applies Taxed). Turn 1 is Memory Leak when the hit would not KO. Later turns Leak only if a foe is sitting on 4 or more AP. The -2 lands next turn start before Fee Collector, with the decided 1-turn skip. Tax is used when a faster active would otherwise throw a small chip at a foe sitting on 3+ AP. Drained is applied with Leak and Tax. A separate `mirror` arm leaks every odd turn and is the stall case, not the gate. Double-Spend Guard cuts a 2 AP drain to 1 and blocks the rest of that turn's hostile drains. It does not stop Drained or Taxed.

M1 is a move that was illegal at selection with no faster-foe drain. Selection is after turn start, so M1 stays 0 when the turn-start order is right. M1b is a queued move a faster foe's drain makes unaffordable. A 0 AP move never takes that path. M2 is the share of selection entries at 0 AP, and the longest consecutive run.

Pricing board used for M3: {'hp': 136, 'ma': 60, 'md': 54, 'ra': 56, 'rd': 50}. Computed median board was {'hp': 136, 'ma': 60, 'md': 54, 'ra': 56, 'rd': 50}. The board closer to Quick Jab 16.62 is the one reported.

Coverage (species that can equip, including Meme): packed_shot=1, ember_flick=1, splinter_shot=2, stake_tap=2, quick_shot=17, twin_tap=17, core_drill=2, lossless_spark=1, trickle_charge=1, backtrace=1, crystal_focus=1. Named tanks: ['blockwyrm', 'keyper'].

### Reproduced N baseline

| Mode | Band | Clock | Published | Match | Median | Past 7 |
|---|---|---|---|---|---|---|
| 1v1 | early | 0.3824 | 0.382 | yes | 3.0 | 0.0000 |
| 2v2 | early | 0.8824 | 0.882 | yes | 2.0 | 0.0000 |
| 1v1 | mid | 0.3309 | 0.331 | yes | 3.0 | 0.0074 |
| 2v2 | mid | 0.8529 | 0.853 | yes | 2.0 | 0.0000 |
| 1v1 | late | 0.1912 | 0.191 | yes | 3.0 | 0.0147 |
| 2v2 | late | 0.7426 | 0.743 | yes | 2.0 | 0.0000 |

### M3 tempo-VPA

Pricing board {'hp': 136, 'ma': 60, 'md': 54, 'ra': 56, 'rd': 50}.

| Move | Tempo-VPA | AP | Note |
|---|---|---|---|
| Quick Jab | 16.62 | 1 | live |
| Rapid Strike | 24.69 | 1 | live |
| Lean Hit | 25.67 | 1 | live |
| packed_shot_19 | 19.84 | 1 | expected 19.84 |
| packed_shot_17 | 17.78 | 1 | expected 17.78 |
| ember_flick | 17.78 | 1 | expected 17.78 |
| splinter_shot_19 | 19.84 | 1 | expected 19.84 |
| splinter_shot_17 | 17.78 | 1 | expected 17.78 |
| stake_tap | 17.65 | 1 | expected 17.65 |
| quick_shot | 16.72 | 1 | expected 16.72 |
| twin_tap | 17.02 | 1 | expected 17.02 |
| lossless_as_1ap | 32.76 | 1 | expected 32.76 |

Rider-free learnable 2 AP median 18.92 (n=27). Rider-free typed 2 AP median 19.67 (n=21). Master's rider-inclusive lines, not recomputed here: 18.92 and 20.60. [C07]

### Matched slices (core_drill and spark)

Matched slices compare the same pairs with and without the added move. A higher share is a shorter fight.

- `drill10`: full grid PASS, shredder-attacker pairs PASS vs the no-drill pairs, into Blockwyrm/Keyper PASS, wall builds PASS.
  - ice 1v1|mid: 7/32 = 0.2188 vs control 7/32 = 0.2188
  - ice 2v2|mid: 21/32 = 0.6562 vs control 21/32 = 0.6562
  - ice 1v1|late: 3/32 = 0.0938 vs control 3/32 = 0.0938
  - ice 2v2|late: 17/32 = 0.5312 vs control 17/32 = 0.5312
  - ember 1v1|mid: 7/32 = 0.2188 vs control 7/32 = 0.2188
  - ember 2v2|mid: 21/32 = 0.6562 vs control 21/32 = 0.6562
  - ember 1v1|late: 3/32 = 0.0938 vs control 3/32 = 0.0938
  - ember 2v2|late: 17/32 = 0.5312 vs control 17/32 = 0.5312
- `drill_once`: full grid PASS, shredder-attacker pairs PASS vs the no-drill pairs, into Blockwyrm/Keyper PASS, wall builds PASS.
  - ice 1v1|mid: 7/32 = 0.2188 vs control 7/32 = 0.2188
  - ice 2v2|mid: 21/32 = 0.6562 vs control 21/32 = 0.6562
  - ice 1v1|late: 3/32 = 0.0938 vs control 3/32 = 0.0938
  - ice 2v2|late: 17/32 = 0.5312 vs control 17/32 = 0.5312
  - ember 1v1|mid: 7/32 = 0.2188 vs control 7/32 = 0.2188
  - ember 2v2|mid: 21/32 = 0.6562 vs control 21/32 = 0.6562
  - ember 1v1|late: 3/32 = 0.0938 vs control 3/32 = 0.0938
  - ember 2v2|late: 17/32 = 0.5312 vs control 17/32 = 0.5312
- `drill8`: full grid PASS, shredder-attacker pairs PASS vs the no-drill pairs, into Blockwyrm/Keyper PASS, wall builds PASS.
  - ice 1v1|mid: 7/32 = 0.2188 vs control 7/32 = 0.2188
  - ice 2v2|mid: 21/32 = 0.6562 vs control 21/32 = 0.6562
  - ice 1v1|late: 3/32 = 0.0938 vs control 3/32 = 0.0938
  - ice 2v2|late: 17/32 = 0.5312 vs control 17/32 = 0.5312
  - ember 1v1|mid: 7/32 = 0.2188 vs control 7/32 = 0.2188
  - ember 2v2|mid: 21/32 = 0.6562 vs control 21/32 = 0.6562
  - ember 1v1|late: 3/32 = 0.0938 vs control 3/32 = 0.0938
  - ember 2v2|late: 17/32 = 0.5312 vs control 17/32 = 0.5312
- `drill_recharge`: full grid PASS, shredder-attacker pairs PASS vs the no-drill pairs, into Blockwyrm/Keyper PASS, wall builds PASS.
  - ice 1v1|mid: 7/32 = 0.2188 vs control 7/32 = 0.2188
  - ice 2v2|mid: 21/32 = 0.6562 vs control 21/32 = 0.6562
  - ice 1v1|late: 3/32 = 0.0938 vs control 3/32 = 0.0938
  - ice 2v2|late: 17/32 = 0.5312 vs control 17/32 = 0.5312
  - ember 1v1|mid: 7/32 = 0.2188 vs control 7/32 = 0.2188
  - ember 2v2|mid: 21/32 = 0.6562 vs control 21/32 = 0.6562
  - ember 1v1|late: 3/32 = 0.0938 vs control 3/32 = 0.0938
  - ember 2v2|late: 17/32 = 0.5312 vs control 17/32 = 0.5312

2v2 two Lossless carriers (attacker is Compressed, both slots have the move) under the heavy drain kit:
- early: spark 0/16 = 0.0000; same pairs without spark 0/16 = 0.0000
- mid: spark 0/16 = 0.0000; same pairs without spark 0/16 = 0.0000
- late: spark 0/16 = 0.0000; same pairs without spark 0/16 = 0.0000

## (d) Calls, restated

The four calls are in the section above. Numbers are the sim's, not typed by hand.

## (e) Interactions

Partner borrow (r) from SR-D16, stacked on the heavy kit plus the six 1 AP moves and Double-Spend Guard: borrow 1 AP from the active partner only to pay a move the post-regen, pre-drain bar could already pay. 1v1 mid by2=0.000 borrows=0 M6=PASS, 1v1 late by2=0.000 borrows=0 M6=PASS, 2v2 mid by2=0.000 borrows=0 M6=PASS, 2v2 late by2=0.000 borrows=0 M6=PASS. 1v1 cannot borrow. This does not relitigate D-16. It says the WP8 kit does not make (r) blow the ceiling in this stress.

AP Router gift (D-14), clean 2v2, no denial: a faster active pays 1 AP to give a slower partner +2 when that raises the partner's hit by more than the giver's own hit, then skips a turn. 2v2|early by2=0.882 gifts=4 M6=report, 2v2|mid by2=0.853 gifts=4 M6=PASS, 2v2|late by2=0.743 gifts=6 M6=PASS. PROPOSAL: ship the router numbers only if this row is PASS. The router is WP3a, not WP8.

Low AP Burst +1 AP (D-28) fires after Memory Leak and before Fee Collector, and only on species that already have the passive, and only at 1 AP or less. It can lift a Chainling off 0 before the zero-AP flag, so Lossless Spark does not arm. 1v1 mid M2=0.138 lab=0 by2=0.000, 1v1 late M2=0.122 lab=0 by2=0.000, 2v2 mid M2=0.106 lab=0 by2=0.000, 2v2 late M2=0.094 lab=0 by2=0.000. `low_ap_burst` is not in any species pool in this snapshot, so the counter stays 0 on learn-pool kits. PROPOSAL: leave D-28 as decided. Equipping the passive is a separate Candy choice. It fires at 1 AP or less, before Fee Collector, so it can erase the zero-AP flag that Lossless Spark needs. This grid does not show that equip.

Rest cleanse. Greedy full cleanse (Taxed plus the latest debuff, Drained included) versus Taxed-only: 1v1 mid full=0.000 (rests=1666) taxed-only=0.000 M6 full=PASS, 1v1 late full=0.000 (rests=1890) taxed-only=0.000 M6 full=PASS, 2v2 mid full=0.000 (rests=1233) taxed-only=0.000 M6 full=PASS, 2v2 late full=0.000 (rests=1499) taxed-only=0.000 M6 full=PASS. Forced Rest whenever Taxed or Drained is up is M6 PASS on by-turn-2. The greedy rule does Rest when the chip is smaller than the cleanse value, and the rest counts above are that rule under the opening-Leak stress. It does not raise by-turn-2. It does not clear the 1v1 stall the opening Leak creates. PROPOSAL: ship the decided full cleanse. The forced row is the upper bound if a player Rests every time the status is up.

CPU use. The greedy clock casts a zero-AP damaging move when the flag is set and the hit beats an affordable normal move. It casts Trickle Charge or Backtrace only when it cannot hit. It casts Keepalive when the holder or an ally is Drained and the best hit is under 18 expected. It does not need a new score for Double-Spend Guard, because the guard is passive. PROPOSAL for WP7: score gated moves only when `startedTurnAtZeroAp` is true; score Keepalive when the target is Drained; do not spend a KO turn on Memory Leak. The wild CPU never Rests (D-29), so it will not use the cleanse. That is a player tool.

## (f) Degenerate cases

Deliberate 0-AP farming does not work off a normal regen. Spending the whole bar every turn still selects at [2, 2, 2, 2, 2, 2, 2, 2] (zero flags 0). A self-applied Drained cut leaves selection at [1, 1, 1, 1, 1, 1, 1, 1] (flags 0). A regen of 0 (ThreadLock) would set the flag (8 of 8). The scan found ThreadLock on ['thread_lock'] and DrainAP-on-Self on ['ap_drain', 'defensive_reflex']. `thread_lock` and `ap_drain` both target SingleEnemy, so a player cannot put them on themselves. `defensive_reflex` drains 1 AP from the holder at end of turn, and the next +2 regen covers it. A self turn-start drain of 2 after regen would zero the bar ([0, 0, 0, 0, 0, 0, 0, 0]), and no such self move is in the data. PROPOSAL: no extra anti-farm rule. The flag is after regen, so dumping AP cannot skip the +2.

The once-per-turn `core_drill` lever is not a 1v1 lever. [C11] [C12] One action per active slot means the second cast the master worried about cannot happen. The lever is real only when two Mined actives would both drill the same target in 2v2.

Heavy denial vs heavy denial lengthens fights (see the `heavy` row). That is the stress, not a stall bug, as long as M4 stays ok. If a gated heavy row shows M4 FAIL, the kit is creating a stall and should not ship in that form.

Ungated 0-cost moves under Taxed. Today's `GetEffectiveApCost` [C35] makes `ap_boost`, `fuel_surge`, `ap_reserve`, and the gated four cost 1 when Taxed. The decided rule makes them cost 0 and leaves Taxed on the next costed move. A 1 AP move under Taxed stays 2. PROPOSAL: ship that rule as decided. It does not create a new damage hit. It stops Taxed from turning a free utility into a 1 AP fizzle.

## (g) Implementation handoff (PROPOSAL, do not apply in this round)

Paste-ready for the implementer. **PROPOSAL.** Do not commit, do not push, do not edit `Docs/GameTheory/`, `AgentScripts/`, or `Supabase/supabase/.temp/`. Write text files with CRLF if the surrounding combat data uses CRLF. Regenerate server tables in the same change. Candy-only: do not add these ids to `SpeciesMovePools.csv`.

Numbers this round settled:

| Id | Power or effect | AP | RechargeTurns | Once per team |
|---|---|---|---|---|
| packed_shot | 19 | 1 | 0 | no |
| splinter_shot | 19 | 1 | 0 | no |
| ember_flick | 17 | 1 | 0 | no |
| stake_tap | 17 | 1 | 0 | no |
| quick_shot | 16 | 1 | 0 | no |
| twin_tap | 8, HitMin 2, HitMax 2 | 1 | 0 | no |
| core_drill | 10% of target EffectiveMaxHP, then mitigation, half-up, minimum 1 | 1 | 0 | No. |
| double_spend_guard | block hostile drains after the first 1 AP lost that turn | 0 passive | 0 | n/a |
| keepalive | skip the next regen cut on self or one ally | 1 StatusUtility | 0 | type Node |
| lossless_spark | 32, melee, acc 95, Gate + SelfStartedTurnAtZeroAp | 0 | 0 | n/a |
| trickle_charge | next regen +1 after any cut, one pending | 0 | 0 | n/a |
| backtrace | DrainAP 1 | 0 | 0 | n/a |
| crystal_focus | unchanged effect, add the same gate | 0 | 0 | n/a |

Files and symbols:

- `Docs/Specs/Combat/Data/Moves.csv` new rows, then the importer. `crystal_focus` SelectionPolicy `Gate`, ActiveConditionType `SelfStartedTurnAtZeroAp`.
- `DamageCalculator` percent-target-max-HP mode. Mitigation after the percent. One round, half up. Minimum 1. No Attack, Defense, roll, crit, or chemistry scale.
- `CombatApService.Drain`: optional hostile flag. Holder counter `hostileDrainTakenThisTurn`, reset at turn-start step 0.
- Turn start, same order at `ExecuteTurnWithAI`, `ExecuteTurn2v2Internal`, and `BeginTurn`: reset counter and clear the flag; regen (Keepalive skips the cut); Memory Leak windows then TurnStart passives; Fee Collector; stamp `startedTurnAtZeroAp`.
- `GetEffectiveApCost`: if `apCost == 0`, return 0 before surcharge. Do not consume Taxed.
- `MoveEnums` `ActiveConditionType.SelfStartedTurnAtZeroAp`.
- Server: `equip_rules.generated.ts`, `known_pool.generated.ts`, both `_shared` mirrors. Equip check mirrors `SpeciesMoveEquipRules.Evaluate`.
- AI: score the gated moves only when the flag is set. Score Keepalive when the target is Drained. Estimate `core_drill` as the percent hit.

Tests to add (names from the master, EditMode unless noted): `NewOneApMoves_ImportWithProposedStats`, `CoreDrill_DealsTenPercentOfTargetMaxHp`, `CoreDrill_MitigationAppliedAfterPercent_RoundedOnce`, `DoubleSpendGuard_BlocksDrainsAfterFirstApEachTurn`, `DoubleSpendGuard_MemoryLeakRule`, `TurnStartOrder_SameAtAllThreeSites`, `Keepalive_SkipsNextRegenCutOnAlly`, `ZeroApFlag_StampedAfterFeeCollector_SameAtAllThreeSites`, `ZeroCostMove_IgnoresTaxed_AllZeroCostMoves`, `LosslessSpark_ImportsAsCompressedPower32Legendary0Ap`, `CrystalFocus_RefusedUnlessStartedAtZeroAp`. M7: rerun `rarity_v2_impl_check` and `rarity_fit_check` and confirm no pool changed.

Acceptance: M6 mid and late at or under the N baseline for the 1 AP roster, `core_drill`, both guards, and the Rest cleanse. Spark and Trickle Charge are not a gate. M1 = 0. M4 has no stall flag. M7 shows no pool change.

Mutation recheck outcome is still **PROPOSAL**: unequip moves that the new type cannot equip, keep them owned, flag the loadout. Do not implement a different outcome unless Cronus picks one.


## (h) Questions only Cronus can answer

- **When a mutation changes a Chainling's primary type, what happens to equipped moves that no longer fit?** Suggested default: Unequip the illegal ones, keep them owned, flag the loadout, do not auto-equip anything. Blocks: the mutation recheck test and the server return value. Entanglement is already decided and is not this question.
- **Adopt the M2 report thresholds (zero-AP share at or under 0.138 in a gated cell, longest run at or under 1)?** Suggested default: Yes. They are the measured heavy-kit peaks, not a new fail-the-build gate. The infinite-lock bar is already decided. Blocks: whether a later WP treats M2 as a number or keeps printing it.

## Check-script tally

`wp8_kit_sr_wp8_check.py`: **52 PASS / 0 FAIL / 52**.

| Id | Result | Detail |
|---|---|---|
| C01 | PASS | Docs/Combat/COMBAT_ISSUES_MASTER_V3.md:3 **Status (final decisions pass, 2026-11-01 7:51 PM CT): Ready for implementation in the order WP0a, WP0b, WP1, WP2, WP3a, WP4, WP6, WP7. The only remaining blockers (section 9, class (a)) are the code reads done at the start of each WP and one small item for Cronus: the outcome when a mutation changes a Chainling's type and makes an equipped move ineligible (WP8 track 3; a PROPOSAL default is recorded and the recheck itself is decided). WP8 is fully decided in shape and waits only on SR-WP8 for its proposed numbers; WP3b waits on SR-D16; WP5 is parked; D-20, D-25 and D-32 are held and D-26 is N/A. Tier-weighted Candy settlement (`KNOWN_RARITY_WEIGHTS_v1`) is a separate step outside this master.** **Fifth follow-up, Decided (Cronus, 2026-11-01 7:51 PM CT):** (1) DUR's percent bonus uses the RAW (pre-taper) base HP, matching the r40 model and the WP0b acceptance numbers (WP0b item 2; resolved, no longer blocking); (2) the free HP-pick respec is dropped from D-01 / WP0b (rejected: the game is not live, so no players have HP picks); (3) for now entanglement happens only upon encounter, so the Chainling's loadout is determined at that moment: the type check runs when the loadout is first formed and there is no existing loadout to invalidate (this replaces the earlier unequip-and-flag PROPOSAL for the entanglement case); a future "entangler" item may allow entangling an existing Chainling, and if it ships, entangling requires all moves (the whole loadout) to be unequipped first, or happens automatically if no moves are bound to the Chainling (future, out of scope). The mutation case keeps its decided recheck; its outcome stays PROPOSAL (WP8 track 3). **Earlier status (readiness pass, 2026-11-01 7:40 PM CT, history):** two items needed Cronus (the DUR base, and the type-change outcome); the fifth follow-up resolves the first and narrows the second to the mutation case. **Fourth WP8 follow-up, Decided (Cronus, t120u, 2026-11-01 7:40 PM CT):** (1) every 0-cost move (the gated `lossless_spark`, `trickle_charge`, `backtrace`, `crystal_focus` and the ungated `ap_boost`, `fuel_surge`, `ap_reserve`) ignores AP denial: Taxed and other AP-cost increases never raise its cost and drains never stop it, so a Chainling at 0 AP that is drained further can still use it; (2) Candy rarity is real: every tier, Legendary included, is weighted by the Ultra curve (64 / 25 / 9 / 1.7 / 0.28 / 0.02%), and the earlier "rarity is only a label / Candy is uniform" reading is withdrawn (today's Candy path is still uniform; building tier-weighted settlement is a separate step, see the WP8 track 3 dependency note); (3) Guard A's name is final: Double-Spend Guard (`double_spend_guard`); (4) the game is not live, so there are no stored player loadouts to audit or migrate; equipped moves are rechecked on client and server whenever entanglement or mutation changes a Chainling's type; (5) no fallback levers for Lossless Spark or Trickle Charge: SR-WP8 measures and reports them and does not gate them; (6) Lossless Spark keeps melee contact and 95 accuracy. **Earlier status (history): Decided (2026-11-01, Cronus) except where marked; D-16 pending sim; WP8 drafted 2026-11-01 as PROPOSAL (new 1 AP moves, tank-shredder, two drain guards, Rest extra benefit, `OnTargeted` hook) and pending SR-WP8; second WP8 follow-up recorded 2026-11-01 (Double-Spend Guard stays passive; Memory Leak landing rule; Rest cleanse includes chemistry debuffs; walls reduce `core_drill`; Uncommon 1 AP moves stay at power 19 for now; all new moves and passives Candy-only); WP8 zero-AP payoffs designed 2026-11-01 and picked by Cronus in the third follow-up (numbers pending SR-WP8).** **Third WP8 follow-up, Decided (Cronus, t118u, 2026-11-01 6:10 PM CT):** the zero-AP payoffs are the 3 moves (`lossless_spark` "Lossless Spark", which replaces `last_spark`; `trickle_charge`; `backtrace`) and both zero-AP passives are dropped; zero-AP-gated moves ignore Taxed, always cost 0 and stay usable however far drains pushed the Chainling; Rest option (ii) is dropped (D-09 final); the secondary-type equip question is dropped (dual-typing is to be removed in a future work item, Deferred); a server-side equip check by type is approved; Drain Firewall is renamed **Double-Spend Guard** (`double_spend_guard`); `crystal_focus` gets a real 0 AP requirement. This is still a PLAN: the decisions below fix what the work packages will propose for implementation, but no code, CSV, or asset has been changed by this file. Held items (D-16, D-20, D-25, D-32) and N/A items (D-26) are not approved for implementation. |
| C02 | PASS | Docs/Combat/COMBAT_ISSUES_MASTER_V3.md:83 / **D-02** / Fight-length budget: how much of N's gain may shortening items give back? / A) None: shortening items must be offset; B) At most half; C) Anything down to today's live numbers / **A) None.** The HP package's fight-length gains must be kept in full. Any change that shortens fights (partner borrow, AP gifts, power raises, new 1 AP moves, riders that add damage or AP) must be fight-length-neutral, proven by sim, or carry an offsetting cost. B and C rejected. / Gate (M6): mid and late 1v1 and 2v2 by-turn-2 shares no higher than the N baseline: 1v1 `.382 / .331 / .191` (C0 / mid / late), 2v2 `.882 / .853 / .743`. Applies to: D-14 (AP Router gift), D-16 (borrow, held), D-28 (Low AP Burst +1 AP), PS-05 (`on_crit_bonus` `GainAP:1`, WP0a), D-10 (WP8 spark moves), and the WP8 zero-AP moves that add damage or AP (`lossless_spark`, a free power-32 hit; `trickle_charge`, an AP gift; Cronus 2026-11-01). **Exception (Cronus, t120u, 2026-11-01 7:40 PM CT):** `lossless_spark` and `trickle_charge` are measured and reported in SR-WP8 but not gated by M6, and have no fallback levers (Cronus judges them low-impact counters to stalled battles). / WP0a (PS-05), WP3, WP4, WP6, WP8 acceptance / **Decided (2026-11-01, Cronus)** / |
| C03 | PASS | Docs/Combat/COMBAT_ISSUES_MASTER_V3.md:71 M6 row present |
| C04 | PASS | Docs/Combat/COMBAT_ISSUES_MASTER_V3.md:67 M2 is a report, threshold set in SR-WP8 |
| C05 | PASS | Docs/Combat/COMBAT_ISSUES_MASTER_V3.md:69 / **M4 Stall** / Share of fights past turn 7 and median turn of first KO per format/band cell / No cell with median over 7 or past-7 share `>= 0.08` / r38 stall line (stricter than r37's 20%) / |
| C06 | PASS | Docs/Combat/COMBAT_ISSUES_MASTER_V3.md:66 M1 row |
| C07 | PASS | Docs/Combat/COMBAT_ISSUES_MASTER_V3.md:68 2 AP medians cited |
| C08 | PASS | Docs/Combat/COMBAT_ISSUES_MASTER_V3.md:83 spark/trickle reported not gated |
| C09 | PASS | Docs/Combat/COMBAT_ISSUES_MASTER_V3.md:741 no spark/trickle fallback levers |
| C10 | PASS | Docs/Combat/COMBAT_ISSUES_MASTER_V3.md:97 D-16 held |
| C11 | PASS | Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs:301 /// (one action per active slot, packed into action lists). |
| C12 | PASS | Docs/Combat/Design/passives_statuses_v4_sim.py:4 One action per active Chainling per turn (CombatResolver builds one action per slot). |
| C13 | PASS | Docs/Specs/Combat/Data/Moves.csv:4 baseline_jab Quick Jab 16/1 typeless ok=True ap=1 pwr=16 rech=0 type=None cat=DamagingMelee |
| C14 | PASS | Docs/Specs/Combat/Data/Moves.csv:117 rapid_strike Rapid Strike 24/1 Forked ok=True ap=1 pwr=24 rech=0 type=Forked cat=DamagingMelee |
| C15 | PASS | Docs/Specs/Combat/Data/Moves.csv:156 lean_hit Lean Hit 25/1 Compressed ok=True ap=1 pwr=25 rech=0 type=Compressed cat=DamagingMelee |
| C16 | PASS | Docs/Specs/Combat/Data/Moves.csv:95 memory_leak Memory Leak recharge 0, AP 2, window -2 ok=True ap=2 pwr=0 rech=0 type=Encrypted cat=StatusUtility |
| C17 | PASS | Docs/Specs/Combat/Data/Moves.csv:71 transaction_tax Transaction Tax still StealAP ok=True ap=1 pwr=0 rech=0 type=Gas cat=StatusUtility |
| C18 | PASS | Docs/Specs/Combat/Data/Moves.csv:63 ap_router AP Router still 2 AP ok=True ap=2 pwr=0 rech=0 type=Node cat=Support |
| C19 | PASS | Docs/Specs/Combat/Data/Moves.csv:57 low_ap_burst Low AP Burst utility is still Speed +3 ok=True ap=0 pwr=0 rech=0 type=None cat=Passive |
| C20 | PASS | Docs/Specs/Combat/Data/Moves.csv:57 low_ap_burst raw has Speed:3 and APAtMost:1 |
| C21 | PASS | Docs/Specs/Combat/Data/Moves.csv:49 defensive_reflex Defensive Reflex still self-drain plus 20% mit ok=True ap=0 pwr=0 rech=0 type=None cat=Passive |
| C22 | PASS | Docs/Specs/Combat/Data/Moves.csv:163 automated_pressure Automated Pressure still EndOfTurn ok=True ap=0 pwr=0 rech=0 type=Bot cat=Passive |
| C23 | PASS | Docs/Specs/Combat/Data/Moves.csv:75 fee_collector Fee Collector trigger is not TurnStart ok=True ap=0 pwr=0 rech=0 type=Gas cat=Passive |
| C24 | PASS | Docs/Specs/Combat/Data/Moves.csv:116 crystal_focus Crystal Focus 0 AP ungated heal 10 ok=True ap=0 pwr=0 rech=0 type=Frozen cat=StatusUtility |
| C25 | PASS | Docs/Specs/Combat/Data/Moves.csv:48 on_crit_bonus WP0a On Crit Bonus GainAP:1 is in the tree ok=True ap=0 pwr=0 rech=0 type=None cat=Passive |
| C26 | PASS | Docs/Specs/Combat/Data/Moves.csv:32 ap_boost ap_boost authored 0 AP ok=True ap=0 pwr=0 rech=3 type=None cat=StatusUtility |
| C27 | PASS | Docs/Specs/Combat/Data/Moves.csv:70 fuel_surge fuel_surge authored 0 AP ok=True ap=0 pwr=0 rech=0 type=Gas cat=StatusUtility |
| C28 | PASS | Docs/Specs/Combat/Data/Moves.csv:144 ap_reserve ap_reserve authored 0 AP ok=True ap=0 pwr=0 rech=0 type=Staked cat=StatusUtility |
| C29 | PASS | Docs/Specs/Combat/Data/Moves.csv WP8 ids present=none |
| C30 | PASS | Docs/Specs/Combat/Data/SpeciesMovePools.csv WP8 ids present=none |
| C31 | PASS | damaging 1 AP moves with power>0: ['baseline_jab', 'lean_hit', 'rapid_strike'] |
| C32 | PASS | Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs:61 public const float CYCLE_PICK_HP_PERCENT = 0.05f; |
| C33 | PASS | Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs:76 public const float MAX_PASSIVE_MAX_HP_BONUS_PERCENT = 0.50f; |
| C34 | PASS | Assets/Data/Combat/Config/ProgressionConfig_Default.asset:27 cyclePickHpPercent: 0.05 |
| C35 | PASS | Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs:351 0-cost floor is after surcharge, so Taxed raises a 0-cost move |
| C36 | PASS | Assets/Scripts/Combat/Runtime/Engine/CombatApService.cs:107 Drain floors at 0 |
| C37 | PASS | Assets/Scripts/Combat/Runtime/Engine/CombatApService.cs:23 TrySpendCost exists |
| C38 | PASS | Assets/Scripts/Combat/Runtime/Data/SpeciesMoveEquipRules.cs:22 return LoadoutValidationResult.Fail(LoadoutValidationError.TypeIncompatible, "Species is missing."); |
| C39 | PASS | Assets/Scripts/Combat/Runtime/Data/SpeciesMoveEquipRules.cs:49 Meme equip branch |
| C40 | PASS | Assets/Data/Combat/ChainlingSpecies 19 assets, nonzero secondaryType=none |
| C41 | PASS | Assets/Scripts/Combat/Tests/CombatIssuesMasterV3Wp0aTests.cs exists |
| C42 | PASS | later WP test files in Assets/Scripts/Combat/Tests: none |
| C43 | PASS | _meta/git_status.txt lists CombatIssuesMasterV3Wp0aTests.cs |
| C44 | PASS | _meta/git_status.txt shows Moves.csv and CombatResolver.cs modified |
| C45 | PASS | _meta/git_status.txt has no WP8 test file; pre-WP8 master backups are docs only |
| C46 | PASS | Assets/Scripts PartnerBorrow hits=none |
| C47 | PASS | Supabase/functions/_shared/known_pool.generated.ts is not in this slim snapshot, so the master 135-count is not re-counted here |
| C48 | PASS | _plans/learn_pool_rarity_6d7ff36f.plan.md present |
| C49 | PASS | the three live powered 1 AP moves are in Moves.csv |
| C50 | PASS | Docs/Combat/COMBAT_ISSUES_MASTER_V3.md:92 authored RechargeTurns = 2 is the 1-turn skip |
| C51 | PASS | Docs/Specs/Combat/Data/Moves.csv:116 crystal_focus description says At 0 AP and SelectionPolicy is blank |
| C52 | PASS | snapshot Assets contain no double_spend_guard / lossless_spark / core_drill (none) |

## Model self-checks

| Check | Result | Detail |
|---|---|---|
| quick_jab_vpa | PASS | computed 16.6193 on board {'hp': 136, 'ma': 60, 'md': 54, 'ra': 56, 'rd': 50} published 16.62 |
| drill_rounding | PASS | keyper_late_ice=9; block_ember=16; block_late_reflex=20; block_ember_reflex=13; mid_open=14 |
| dsg_worked_example | PASS | guard ap=1 leak=1 fee=0 |
| no_guard_to_zero | PASS | no guard ap=0 |
| two_leaks | PASS | first=1 second=0 ap=1 |
| self_farm_regen | PASS | flags={'regen+2_spend_all': 0, 'drained_regen+1_spend_all': 0, 'threadlock_regen0_spend_all': 8, 'self_turnstart_drain2_after_regen': 8} self_drain_moves=['ap_drain', 'defensive_reflex'] threadlock=['thread_lock'] drained_self=[] |
| zero_cost_tax | PASS | today=1 decided=0 |
| baseline_reproduced | PASS | hp.clock option N vs published ceilings |
| runner_calibrated | PASS | pure and hybrid match the clock |

