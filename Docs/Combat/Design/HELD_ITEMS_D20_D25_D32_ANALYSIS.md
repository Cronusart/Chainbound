# Held items D-20, D-25, D-32

Analysis only. Every recommendation is a **PROPOSAL**. No gameplay file was edited. No branch, commit, or pull request was opened. `Docs/GameTheory` was not opened.

Source of truth: the uploaded snapshot, extracted with Windows paths normalized. The GitHub checkout was not used. This round does not re-litigate package N, the WP8 roster, partner borrow, or the spark list. Those notes stand. This one only answers the three holds that still have no sim of their own.

Reproduce with:

```text
CB_SNAP=/tmp/chainbound_snapshot python3 held_items_d20_d25_d32_check.py
```

The check reads the snapshot and the sim JSON. The run that backs this note finished in 47.09 seconds. Lines tagged `CELL`, `NCLK`, `AUDIT`, `FACT`, `VERDICT`, and `BORROW` are the numbers the check asserts.

## What was held, and why

**D-20.** Part 1.4 and MC-02 ask Hammer Sync (Node, Legendary, 3 AP, power 80) to grant +1 AP to the partner on hit, on top of the live card. The live card is not that rider. It is power 80, 3 AP, accuracy 95, and +0.2 damage per buffed partner up to ×1.2 (`AUDIT hammer`). The master marks the rider **Held**: it is an AP rider, it is not in this round, and if it comes back it has to satisfy D-02. r35 #10 had already said to leave the move at 80 / 3 AP. D-18 then rejected the power raise to 86. The hold is the AP gift, not the power.

**D-25.** MC-01 / Part 1.4.3: when a damaging move with base AP cost at least 3 hits a chemistry advantage, upgrade that type's signature. Burn starts at tier II (12%). Bot's Drained also drains 1 unspent AP now. Node/Mined Charged pays both fighters, or more if the body is alone (D-26's two wordings). Shattered, Exposed, Slowed, and Jammed last 2 turns instead of 1. The master holds it, parks WP5, and points at r38: do not buff Burn, Shatter, Charged, or Discount, because that is the part of chemistry that makes fights shorter. The Bot drain-now clause is also an active drain under D-33. D-26 (Charged +2 to both, versus +1 to both and +2 solo) is N/A while D-25 is held.

**D-32.** HP-03, from the passives v4 note: an innate on the five species at or under 110 base HP (Deghoul, Forkrook, Keyper, Marrowhead, Rattlestake). Incoming hits deal 12% less, and a body that took damage heals 4% at end of turn after the burn tick. It was the optional second lever if the taper plus the soft attack/defense ratio still left 2v2 too fast. D-01 then took package N instead of the full taper. D-31 rejected the soft ratio. The hold says any later design has to be cap-free and measured against N. The acceptance name in the master is still `FragileShell_LiftsLate2v2MedianToThree`.

## Clock

Package N is on for every arm: half taper, HP picks at 3% of the raw base, heals off Core HP, DUR retier in the model and unused on the C0 / C2 / late builds. Early is C0, mid is C2, late is the r40 late build. 272 ordered species pairs, mirrors excluded. One action per active. Selection happens, then resolution in priority, Speed, team, slot. Damage is the expected hit at roll 0.925, no crit, STAB off. A fight ends on the first KO. That is the same end rule as the published M6 grid.

The published ceilings are the rounded N shares. The gate used here is the reproduced count from `drain_guard_zero_ap_sim.n_clock`, which is the package-N damage clock with no scripted denial. An arm fails a gated cell when its turn-2 KO count is higher than that count, or higher than the same-engine control (rider off, same package, same policy, same layout), or when its mean fight length drops by more than 0.02 turns (about six of the 272 fights ending one turn earlier). That last line is the shortening that shows up after turn 2. An arm that matches the control on every gated turn-2 count and every gated mean is inert: it is not a revival. Early is reported and is not gated. M4 stalls when the median is over 7 or the past-7 share is at least 0.08. M1 stays the passive / turn-start fizzle. M1b is a move that was legal at selection and illegal at resolution because AP fell. M2 is the zero-AP entry share on the CELL lines (`zshare`).

Two policies. `greedy` is the wild CPU: the highest expected damage it can pay for now. D-29 still says that CPU does not bank. `bank` is the player lens, using the rejected AI-02 threshold only as a measuring stick: if a 3+ AP hit is at least 1.35× the chip, not lethal this turn, and a pass or a 1 AP spark reaches it next turn, the fighter sets up. Sparks are preferred to a pure pass when the spark still reaches the heavy. This is how a Hammer Sync or a 4 AP dig actually comes out. The greedy cell is the D-02 cell. The bank cell is where the held rider is allowed to matter.

Two layouts. `copy` is the M6 grid: both actives of a team are the same species. `cross` gives each team the two species of the ordered pair, so the partner is a different body. Cross is the partner-rider lens. It is gated the same way, against the reproduced N counts and against the cross control.

The decided package equips the WP8 candy kit from the drain-guard clock: typed sparks, typeless Quick Shot and Twin Tap, Core Drill, Double-Spend Guard, the zero-AP moves, and Keepalive. The baseline package is learn pools only. Decided data that is already in the snapshot (Cryo Ray's certain Slow, Deep Dig's Defense +1, Low AP Burst's +1 AP, On Crit Bonus's GainAP, Tax as a drain, Leak's recharge) is in both, because the kits are built from that CSV. Nothing here edits a pool. Hammer Sync stays Validape's only Legendary.

### Reproduced N ceiling

NCLK 1v1 early k2=104/272 by2=0.3824 published=0.382 mean=2.912 med=3.000
NCLK 1v1 mid k2=90/272 by2=0.3309 published=0.331 mean=3.147 med=3.000
NCLK 1v1 late k2=52/272 by2=0.1912 published=0.191 mean=3.647 med=3.000
NCLK 2v2 early k2=240/272 by2=0.8824 published=0.882 mean=1.794 med=2.000
NCLK 2v2 mid k2=232/272 by2=0.8529 published=0.853 mean=1.860 med=2.000
NCLK 2v2 late k2=202/272 by2=0.7426 published=0.743 mean=2.118 med=2.000

### Snapshot facts the holds sit on

AUDIT hammer line=201 ap=3 power=80 acc=95 type=Node rarity=Legendary gainap=0 bonus=0.2 max=1.2
AUDIT cryo line=203 ap=3 power=80 stages=Speed:-2:1.0:false
AUDIT dig line=136 ap=4 power=72 stages=MeleeDef:1:1.0:true
AUDIT burst line=57 utility=GainAP:1:100%:Self:low_ap_burst pools=0
AUDIT crit line=48 trigger=OnCrit utility=GainAP:1:100%:Self:on_crit_bonus
AUDIT tax line=71 utility=DrainAP:1:100%:SingleEnemy:transaction_tax
AUDIT leak line=95 recharge=2
AUDIT shell deghoul=106,forkrook=104,keyper=102,marrowhead=108,rattlestake=110
AUDIT sig node_pumped_ally=1 mined_pumped_self=1 burn_rugged_2=1 bot_drained_1=1 slow_1=1 shatter_1=1 exposed_1=1 jam_1=1 meme_absent=1 overcharge_symbol=0
AUDIT ap_per_turn=2 ap_cap=10 playable=17 heavy=balloom,blockwyrm,cinislug,deghoul,forkrook,gilarime,keyper,kodiax,minefolk,validape
AUDIT d20_held=1 d25_held=1 d32_held=1 d26_na=1 m6_text=1 r38=1

Hammer Sync's utility cell is empty. There is no GainAP on the row. Signature chemistry has no overcharge branch. No species has a Fragile Shell passive. Double-Spend Guard and Lossless Spark are not in the snapshot; they exist only as the decided package on this clock, the same way SR-WP8 carried them.

## D-20 Hammer Sync partner rider

The engine selects, then resolves. A GainAP that lands on hit does not reopen the partner's pick. The same-turn chain in the Part 1.4 sentence, where the partner immediately fires their own heavy, needs a selection reopen the game does not have. Projecting an on-hit gift the way AP Router projects a committed gift would also fizzle when the hammer misses (accuracy 95) or the user never swings. That projection is not simulated as a ship candidate. It is the thing D-16's (r) timing was written to avoid.

Arms, all on the decided package unless noted:

- `d20_stack`: on hit, the living partner gains 1 AP. It stacks with Node's Pumped. No reopen. This is the engine-true reading of `GainAP:1:100%:SingleAlly`.
- `d20_reselect`: the same gift, and a partner who has not acted may pick again. This is the pitch, and it is not an engine rule. It is the upper bound.
- `d20_cover`: the gift fires only when this hit did not already Pumped the ally. Node advantage keeps today's Charged and does not add a second point. Neutral and resisted hits still sync 1 AP. No reopen.
- `d20_stack_pen`, `d20_reselect_pen`, `d20_cover_pen`: the same three, and the striker's next regen is cut by 1. That is the offsetting cost.
- `d20_ap4`: stack, and Hammer Sync costs 4 AP. Power stays 80. D-18's ban on a power raise stays. The cost moves to the AP, which is how a gift is priced.

The live ×1.2 buffed-partner damage rider is not in this damage number. Both the control and the arms omit it, so the delta is the AP. A buffed partner would make the hit larger than these rows, not smaller.

### Greedy copy (the D-02 cell)

CELL decided greedy copy off 1v1 early k2=80/272 by2=0.2941 mean=3.368 med=3.000 past7=0.0147 m4=ok m6=report m1b=70 zero=0/1832 zshare=0.0000
CELL decided greedy copy off 1v1 mid k2=68/272 by2=0.2500 mean=3.574 med=3.000 past7=0.0147 m4=ok m6=PASS m1b=70 zero=0/1944 zshare=0.0000
CELL decided greedy copy off 1v1 late k2=38/272 by2=0.1397 mean=4.154 med=4.000 past7=0.0368 m4=ok m6=PASS m1b=82 zero=0/2260 zshare=0.0000
CELL decided greedy copy off 2v2 early k2=208/272 by2=0.7647 mean=2.029 med=2.000 past7=0.0000 m4=ok m6=report m1b=84 zero=0/2208 zshare=0.0000
CELL decided greedy copy off 2v2 mid k2=198/272 by2=0.7279 mean=2.110 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=84 zero=0/2296 zshare=0.0000
CELL decided greedy copy off 2v2 late k2=162/272 by2=0.5956 mean=2.419 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=100 zero=0/2632 zshare=0.0000
CELL decided greedy copy d20_stack 1v1 early k2=80/272 by2=0.2941 mean=3.368 med=3.000 past7=0.0147 m4=ok m6=report m1b=70 zero=0/1832 zshare=0.0000
CELL decided greedy copy d20_stack 1v1 mid k2=68/272 by2=0.2500 mean=3.574 med=3.000 past7=0.0147 m4=ok m6=PASS m1b=70 zero=0/1944 zshare=0.0000
CELL decided greedy copy d20_stack 1v1 late k2=38/272 by2=0.1397 mean=4.154 med=4.000 past7=0.0368 m4=ok m6=PASS m1b=82 zero=0/2260 zshare=0.0000
CELL decided greedy copy d20_stack 2v2 early k2=208/272 by2=0.7647 mean=2.029 med=2.000 past7=0.0000 m4=ok m6=report m1b=84 zero=0/2208 zshare=0.0000
CELL decided greedy copy d20_stack 2v2 mid k2=198/272 by2=0.7279 mean=2.110 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=84 zero=0/2296 zshare=0.0000
CELL decided greedy copy d20_stack 2v2 late k2=162/272 by2=0.5956 mean=2.419 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=100 zero=0/2632 zshare=0.0000
CELL decided greedy copy d20_reselect 1v1 early k2=80/272 by2=0.2941 mean=3.368 med=3.000 past7=0.0147 m4=ok m6=report m1b=70 zero=0/1832 zshare=0.0000
CELL decided greedy copy d20_reselect 1v1 mid k2=68/272 by2=0.2500 mean=3.574 med=3.000 past7=0.0147 m4=ok m6=PASS m1b=70 zero=0/1944 zshare=0.0000
CELL decided greedy copy d20_reselect 1v1 late k2=38/272 by2=0.1397 mean=4.154 med=4.000 past7=0.0368 m4=ok m6=PASS m1b=82 zero=0/2260 zshare=0.0000
CELL decided greedy copy d20_reselect 2v2 early k2=208/272 by2=0.7647 mean=2.029 med=2.000 past7=0.0000 m4=ok m6=report m1b=84 zero=0/2208 zshare=0.0000
CELL decided greedy copy d20_reselect 2v2 mid k2=198/272 by2=0.7279 mean=2.110 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=84 zero=0/2296 zshare=0.0000
CELL decided greedy copy d20_reselect 2v2 late k2=162/272 by2=0.5956 mean=2.419 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=100 zero=0/2632 zshare=0.0000
CELL decided greedy copy d20_cover 1v1 early k2=80/272 by2=0.2941 mean=3.368 med=3.000 past7=0.0147 m4=ok m6=report m1b=70 zero=0/1832 zshare=0.0000
CELL decided greedy copy d20_cover 1v1 mid k2=68/272 by2=0.2500 mean=3.574 med=3.000 past7=0.0147 m4=ok m6=PASS m1b=70 zero=0/1944 zshare=0.0000
CELL decided greedy copy d20_cover 1v1 late k2=38/272 by2=0.1397 mean=4.154 med=4.000 past7=0.0368 m4=ok m6=PASS m1b=82 zero=0/2260 zshare=0.0000
CELL decided greedy copy d20_cover 2v2 early k2=208/272 by2=0.7647 mean=2.029 med=2.000 past7=0.0000 m4=ok m6=report m1b=84 zero=0/2208 zshare=0.0000
CELL decided greedy copy d20_cover 2v2 mid k2=198/272 by2=0.7279 mean=2.110 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=84 zero=0/2296 zshare=0.0000
CELL decided greedy copy d20_cover 2v2 late k2=162/272 by2=0.5956 mean=2.419 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=100 zero=0/2632 zshare=0.0000
CELL decided greedy copy d20_stack_pen 1v1 early k2=80/272 by2=0.2941 mean=3.368 med=3.000 past7=0.0147 m4=ok m6=report m1b=70 zero=0/1832 zshare=0.0000
CELL decided greedy copy d20_stack_pen 1v1 mid k2=68/272 by2=0.2500 mean=3.574 med=3.000 past7=0.0147 m4=ok m6=PASS m1b=70 zero=0/1944 zshare=0.0000
CELL decided greedy copy d20_stack_pen 1v1 late k2=38/272 by2=0.1397 mean=4.154 med=4.000 past7=0.0368 m4=ok m6=PASS m1b=82 zero=0/2260 zshare=0.0000
CELL decided greedy copy d20_stack_pen 2v2 early k2=208/272 by2=0.7647 mean=2.029 med=2.000 past7=0.0000 m4=ok m6=report m1b=84 zero=0/2208 zshare=0.0000
CELL decided greedy copy d20_stack_pen 2v2 mid k2=198/272 by2=0.7279 mean=2.110 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=84 zero=0/2296 zshare=0.0000
CELL decided greedy copy d20_stack_pen 2v2 late k2=162/272 by2=0.5956 mean=2.419 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=100 zero=0/2632 zshare=0.0000
CELL decided greedy copy d20_reselect_pen 1v1 early k2=80/272 by2=0.2941 mean=3.368 med=3.000 past7=0.0147 m4=ok m6=report m1b=70 zero=0/1832 zshare=0.0000
CELL decided greedy copy d20_reselect_pen 1v1 mid k2=68/272 by2=0.2500 mean=3.574 med=3.000 past7=0.0147 m4=ok m6=PASS m1b=70 zero=0/1944 zshare=0.0000
CELL decided greedy copy d20_reselect_pen 1v1 late k2=38/272 by2=0.1397 mean=4.154 med=4.000 past7=0.0368 m4=ok m6=PASS m1b=82 zero=0/2260 zshare=0.0000
CELL decided greedy copy d20_reselect_pen 2v2 early k2=208/272 by2=0.7647 mean=2.029 med=2.000 past7=0.0000 m4=ok m6=report m1b=84 zero=0/2208 zshare=0.0000
CELL decided greedy copy d20_reselect_pen 2v2 mid k2=198/272 by2=0.7279 mean=2.110 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=84 zero=0/2296 zshare=0.0000
CELL decided greedy copy d20_reselect_pen 2v2 late k2=162/272 by2=0.5956 mean=2.419 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=100 zero=0/2632 zshare=0.0000
CELL decided greedy copy d20_cover_pen 1v1 early k2=80/272 by2=0.2941 mean=3.368 med=3.000 past7=0.0147 m4=ok m6=report m1b=70 zero=0/1832 zshare=0.0000
CELL decided greedy copy d20_cover_pen 1v1 mid k2=68/272 by2=0.2500 mean=3.574 med=3.000 past7=0.0147 m4=ok m6=PASS m1b=70 zero=0/1944 zshare=0.0000
CELL decided greedy copy d20_cover_pen 1v1 late k2=38/272 by2=0.1397 mean=4.154 med=4.000 past7=0.0368 m4=ok m6=PASS m1b=82 zero=0/2260 zshare=0.0000
CELL decided greedy copy d20_cover_pen 2v2 early k2=208/272 by2=0.7647 mean=2.029 med=2.000 past7=0.0000 m4=ok m6=report m1b=84 zero=0/2208 zshare=0.0000
CELL decided greedy copy d20_cover_pen 2v2 mid k2=198/272 by2=0.7279 mean=2.110 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=84 zero=0/2296 zshare=0.0000
CELL decided greedy copy d20_cover_pen 2v2 late k2=162/272 by2=0.5956 mean=2.419 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=100 zero=0/2632 zshare=0.0000
CELL decided greedy copy d20_ap4 1v1 early k2=72/272 by2=0.2647 mean=3.426 med=3.000 past7=0.0221 m4=ok m6=report m1b=70 zero=0/1864 zshare=0.0000
CELL decided greedy copy d20_ap4 1v1 mid k2=64/272 by2=0.2353 mean=3.610 med=3.000 past7=0.0221 m4=ok m6=PASS m1b=70 zero=0/1964 zshare=0.0000
CELL decided greedy copy d20_ap4 1v1 late k2=34/272 by2=0.1250 mean=4.206 med=4.000 past7=0.0441 m4=ok m6=PASS m1b=84 zero=0/2288 zshare=0.0000
CELL decided greedy copy d20_ap4 2v2 early k2=204/272 by2=0.7500 mean=2.051 med=2.000 past7=0.0000 m4=ok m6=report m1b=84 zero=0/2232 zshare=0.0000
CELL decided greedy copy d20_ap4 2v2 mid k2=194/272 by2=0.7132 mean=2.132 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=84 zero=0/2320 zshare=0.0000
CELL decided greedy copy d20_ap4 2v2 late k2=156/272 by2=0.5735 mean=2.463 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=104 zero=0/2680 zshare=0.0000

### Player bank, copy

CELL decided bank copy off 1v1 early k2=78/272 by2=0.2868 mean=3.375 med=3.000 past7=0.0147 m4=ok m6=report m1b=50 zero=0/1836 zshare=0.0000
CELL decided bank copy off 1v1 mid k2=64/272 by2=0.2353 mean=3.588 med=3.000 past7=0.0221 m4=ok m6=PASS m1b=50 zero=0/1952 zshare=0.0000
CELL decided bank copy off 1v1 late k2=34/272 by2=0.1250 mean=4.250 med=4.000 past7=0.0662 m4=ok m6=PASS m1b=54 zero=0/2312 zshare=0.0000
CELL decided bank copy off 2v2 early k2=208/272 by2=0.7647 mean=2.132 med=2.000 past7=0.0000 m4=ok m6=report m1b=70 zero=0/2320 zshare=0.0000
CELL decided bank copy off 2v2 mid k2=198/272 by2=0.7279 mean=2.191 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=62 zero=0/2384 zshare=0.0000
CELL decided bank copy off 2v2 late k2=162/272 by2=0.5956 mean=2.463 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=70 zero=0/2680 zshare=0.0000
CELL decided bank copy d20_stack 1v1 early k2=78/272 by2=0.2868 mean=3.375 med=3.000 past7=0.0147 m4=ok m6=report m1b=50 zero=0/1836 zshare=0.0000
CELL decided bank copy d20_stack 1v1 mid k2=64/272 by2=0.2353 mean=3.588 med=3.000 past7=0.0221 m4=ok m6=PASS m1b=50 zero=0/1952 zshare=0.0000
CELL decided bank copy d20_stack 1v1 late k2=34/272 by2=0.1250 mean=4.250 med=4.000 past7=0.0662 m4=ok m6=PASS m1b=54 zero=0/2312 zshare=0.0000
CELL decided bank copy d20_stack 2v2 early k2=208/272 by2=0.7647 mean=2.125 med=2.000 past7=0.0000 m4=ok m6=report m1b=70 zero=0/2312 zshare=0.0000
CELL decided bank copy d20_stack 2v2 mid k2=198/272 by2=0.7279 mean=2.184 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=62 zero=0/2376 zshare=0.0000
CELL decided bank copy d20_stack 2v2 late k2=162/272 by2=0.5956 mean=2.463 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=70 zero=0/2680 zshare=0.0000
CELL decided bank copy d20_reselect 1v1 early k2=78/272 by2=0.2868 mean=3.375 med=3.000 past7=0.0147 m4=ok m6=report m1b=50 zero=0/1836 zshare=0.0000
CELL decided bank copy d20_reselect 1v1 mid k2=64/272 by2=0.2353 mean=3.588 med=3.000 past7=0.0221 m4=ok m6=PASS m1b=50 zero=0/1952 zshare=0.0000
CELL decided bank copy d20_reselect 1v1 late k2=34/272 by2=0.1250 mean=4.250 med=4.000 past7=0.0662 m4=ok m6=PASS m1b=54 zero=0/2312 zshare=0.0000
CELL decided bank copy d20_reselect 2v2 early k2=208/272 by2=0.7647 mean=2.125 med=2.000 past7=0.0000 m4=ok m6=report m1b=70 zero=0/2312 zshare=0.0000
CELL decided bank copy d20_reselect 2v2 mid k2=198/272 by2=0.7279 mean=2.184 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=62 zero=0/2376 zshare=0.0000
CELL decided bank copy d20_reselect 2v2 late k2=162/272 by2=0.5956 mean=2.463 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=70 zero=0/2680 zshare=0.0000
CELL decided bank copy d20_cover 1v1 early k2=78/272 by2=0.2868 mean=3.375 med=3.000 past7=0.0147 m4=ok m6=report m1b=50 zero=0/1836 zshare=0.0000
CELL decided bank copy d20_cover 1v1 mid k2=64/272 by2=0.2353 mean=3.588 med=3.000 past7=0.0221 m4=ok m6=PASS m1b=50 zero=0/1952 zshare=0.0000
CELL decided bank copy d20_cover 1v1 late k2=34/272 by2=0.1250 mean=4.250 med=4.000 past7=0.0662 m4=ok m6=PASS m1b=54 zero=0/2312 zshare=0.0000
CELL decided bank copy d20_cover 2v2 early k2=208/272 by2=0.7647 mean=2.125 med=2.000 past7=0.0000 m4=ok m6=report m1b=70 zero=0/2312 zshare=0.0000
CELL decided bank copy d20_cover 2v2 mid k2=198/272 by2=0.7279 mean=2.184 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=62 zero=0/2376 zshare=0.0000
CELL decided bank copy d20_cover 2v2 late k2=162/272 by2=0.5956 mean=2.463 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=70 zero=0/2680 zshare=0.0000
CELL decided bank copy d20_stack_pen 1v1 early k2=78/272 by2=0.2868 mean=3.375 med=3.000 past7=0.0147 m4=ok m6=report m1b=50 zero=0/1836 zshare=0.0000
CELL decided bank copy d20_stack_pen 1v1 mid k2=64/272 by2=0.2353 mean=3.588 med=3.000 past7=0.0221 m4=ok m6=PASS m1b=50 zero=0/1952 zshare=0.0000
CELL decided bank copy d20_stack_pen 1v1 late k2=34/272 by2=0.1250 mean=4.250 med=4.000 past7=0.0662 m4=ok m6=PASS m1b=54 zero=0/2312 zshare=0.0000
CELL decided bank copy d20_stack_pen 2v2 early k2=208/272 by2=0.7647 mean=2.132 med=2.000 past7=0.0000 m4=ok m6=report m1b=70 zero=0/2320 zshare=0.0000
CELL decided bank copy d20_stack_pen 2v2 mid k2=198/272 by2=0.7279 mean=2.191 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=62 zero=0/2384 zshare=0.0000
CELL decided bank copy d20_stack_pen 2v2 late k2=162/272 by2=0.5956 mean=2.463 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=70 zero=0/2680 zshare=0.0000
CELL decided bank copy d20_reselect_pen 1v1 early k2=78/272 by2=0.2868 mean=3.375 med=3.000 past7=0.0147 m4=ok m6=report m1b=50 zero=0/1836 zshare=0.0000
CELL decided bank copy d20_reselect_pen 1v1 mid k2=64/272 by2=0.2353 mean=3.588 med=3.000 past7=0.0221 m4=ok m6=PASS m1b=50 zero=0/1952 zshare=0.0000
CELL decided bank copy d20_reselect_pen 1v1 late k2=34/272 by2=0.1250 mean=4.250 med=4.000 past7=0.0662 m4=ok m6=PASS m1b=54 zero=0/2312 zshare=0.0000
CELL decided bank copy d20_reselect_pen 2v2 early k2=208/272 by2=0.7647 mean=2.132 med=2.000 past7=0.0000 m4=ok m6=report m1b=70 zero=0/2320 zshare=0.0000
CELL decided bank copy d20_reselect_pen 2v2 mid k2=198/272 by2=0.7279 mean=2.191 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=62 zero=0/2384 zshare=0.0000
CELL decided bank copy d20_reselect_pen 2v2 late k2=162/272 by2=0.5956 mean=2.463 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=70 zero=0/2680 zshare=0.0000
CELL decided bank copy d20_cover_pen 1v1 early k2=78/272 by2=0.2868 mean=3.375 med=3.000 past7=0.0147 m4=ok m6=report m1b=50 zero=0/1836 zshare=0.0000
CELL decided bank copy d20_cover_pen 1v1 mid k2=64/272 by2=0.2353 mean=3.588 med=3.000 past7=0.0221 m4=ok m6=PASS m1b=50 zero=0/1952 zshare=0.0000
CELL decided bank copy d20_cover_pen 1v1 late k2=34/272 by2=0.1250 mean=4.250 med=4.000 past7=0.0662 m4=ok m6=PASS m1b=54 zero=0/2312 zshare=0.0000
CELL decided bank copy d20_cover_pen 2v2 early k2=208/272 by2=0.7647 mean=2.132 med=2.000 past7=0.0000 m4=ok m6=report m1b=70 zero=0/2320 zshare=0.0000
CELL decided bank copy d20_cover_pen 2v2 mid k2=198/272 by2=0.7279 mean=2.191 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=62 zero=0/2384 zshare=0.0000
CELL decided bank copy d20_cover_pen 2v2 late k2=162/272 by2=0.5956 mean=2.463 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=70 zero=0/2680 zshare=0.0000
CELL decided bank copy d20_ap4 1v1 early k2=78/272 by2=0.2868 mean=3.397 med=3.000 past7=0.0147 m4=ok m6=report m1b=46 zero=0/1848 zshare=0.0000
CELL decided bank copy d20_ap4 1v1 mid k2=64/272 by2=0.2353 mean=3.632 med=3.000 past7=0.0147 m4=ok m6=PASS m1b=46 zero=0/1976 zshare=0.0000
CELL decided bank copy d20_ap4 1v1 late k2=32/272 by2=0.1176 mean=4.287 med=4.000 past7=0.0662 m4=ok m6=PASS m1b=50 zero=0/2332 zshare=0.0000
CELL decided bank copy d20_ap4 2v2 early k2=202/272 by2=0.7426 mean=2.147 med=2.000 past7=0.0000 m4=ok m6=report m1b=62 zero=0/2336 zshare=0.0000
CELL decided bank copy d20_ap4 2v2 mid k2=196/272 by2=0.7206 mean=2.206 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=62 zero=0/2400 zshare=0.0000
CELL decided bank copy d20_ap4 2v2 late k2=160/272 by2=0.5882 mean=2.485 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=70 zero=0/2704 zshare=0.0000

### Player bank, cross partners

CELL decided bank cross off 1v1 early k2=78/272 by2=0.2868 mean=3.375 med=3.000 past7=0.0147 m4=ok m6=report m1b=50 zero=0/1836 zshare=0.0000
CELL decided bank cross off 1v1 mid k2=64/272 by2=0.2353 mean=3.588 med=3.000 past7=0.0221 m4=ok m6=PASS m1b=50 zero=0/1952 zshare=0.0000
CELL decided bank cross off 1v1 late k2=34/272 by2=0.1250 mean=4.250 med=4.000 past7=0.0662 m4=ok m6=PASS m1b=54 zero=0/2312 zshare=0.0000
CELL decided bank cross off 2v2 early k2=190/272 by2=0.6985 mean=2.272 med=2.000 past7=0.0000 m4=ok m6=report m1b=38 zero=0/2472 zshare=0.0000
CELL decided bank cross off 2v2 mid k2=178/272 by2=0.6544 mean=2.404 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=44 zero=0/2616 zshare=0.0000
CELL decided bank cross off 2v2 late k2=138/272 by2=0.5074 mean=2.809 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=42 zero=0/3056 zshare=0.0000
CELL decided bank cross d20_stack 1v1 early k2=78/272 by2=0.2868 mean=3.375 med=3.000 past7=0.0147 m4=ok m6=report m1b=50 zero=0/1836 zshare=0.0000
CELL decided bank cross d20_stack 1v1 mid k2=64/272 by2=0.2353 mean=3.588 med=3.000 past7=0.0221 m4=ok m6=PASS m1b=50 zero=0/1952 zshare=0.0000
CELL decided bank cross d20_stack 1v1 late k2=34/272 by2=0.1250 mean=4.250 med=4.000 past7=0.0662 m4=ok m6=PASS m1b=54 zero=0/2312 zshare=0.0000
CELL decided bank cross d20_stack 2v2 early k2=190/272 by2=0.6985 mean=2.272 med=2.000 past7=0.0000 m4=ok m6=report m1b=38 zero=0/2472 zshare=0.0000
CELL decided bank cross d20_stack 2v2 mid k2=178/272 by2=0.6544 mean=2.397 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=42 zero=0/2608 zshare=0.0000
CELL decided bank cross d20_stack 2v2 late k2=138/272 by2=0.5074 mean=2.794 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=40 zero=0/3040 zshare=0.0000
CELL decided bank cross d20_reselect 1v1 early k2=78/272 by2=0.2868 mean=3.375 med=3.000 past7=0.0147 m4=ok m6=report m1b=50 zero=0/1836 zshare=0.0000
CELL decided bank cross d20_reselect 1v1 mid k2=64/272 by2=0.2353 mean=3.588 med=3.000 past7=0.0221 m4=ok m6=PASS m1b=50 zero=0/1952 zshare=0.0000
CELL decided bank cross d20_reselect 1v1 late k2=34/272 by2=0.1250 mean=4.250 med=4.000 past7=0.0662 m4=ok m6=PASS m1b=54 zero=0/2312 zshare=0.0000
CELL decided bank cross d20_reselect 2v2 early k2=190/272 by2=0.6985 mean=2.272 med=2.000 past7=0.0000 m4=ok m6=report m1b=38 zero=0/2472 zshare=0.0000
CELL decided bank cross d20_reselect 2v2 mid k2=178/272 by2=0.6544 mean=2.397 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=42 zero=0/2608 zshare=0.0000
CELL decided bank cross d20_reselect 2v2 late k2=138/272 by2=0.5074 mean=2.794 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=40 zero=0/3040 zshare=0.0000
CELL decided bank cross d20_cover 1v1 early k2=78/272 by2=0.2868 mean=3.375 med=3.000 past7=0.0147 m4=ok m6=report m1b=50 zero=0/1836 zshare=0.0000
CELL decided bank cross d20_cover 1v1 mid k2=64/272 by2=0.2353 mean=3.588 med=3.000 past7=0.0221 m4=ok m6=PASS m1b=50 zero=0/1952 zshare=0.0000
CELL decided bank cross d20_cover 1v1 late k2=34/272 by2=0.1250 mean=4.250 med=4.000 past7=0.0662 m4=ok m6=PASS m1b=54 zero=0/2312 zshare=0.0000
CELL decided bank cross d20_cover 2v2 early k2=190/272 by2=0.6985 mean=2.272 med=2.000 past7=0.0000 m4=ok m6=report m1b=38 zero=0/2472 zshare=0.0000
CELL decided bank cross d20_cover 2v2 mid k2=178/272 by2=0.6544 mean=2.397 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=42 zero=0/2608 zshare=0.0000
CELL decided bank cross d20_cover 2v2 late k2=138/272 by2=0.5074 mean=2.794 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=40 zero=0/3040 zshare=0.0000
CELL decided bank cross d20_stack_pen 1v1 early k2=78/272 by2=0.2868 mean=3.375 med=3.000 past7=0.0147 m4=ok m6=report m1b=50 zero=0/1836 zshare=0.0000
CELL decided bank cross d20_stack_pen 1v1 mid k2=64/272 by2=0.2353 mean=3.588 med=3.000 past7=0.0221 m4=ok m6=PASS m1b=50 zero=0/1952 zshare=0.0000
CELL decided bank cross d20_stack_pen 1v1 late k2=34/272 by2=0.1250 mean=4.250 med=4.000 past7=0.0662 m4=ok m6=PASS m1b=54 zero=0/2312 zshare=0.0000
CELL decided bank cross d20_stack_pen 2v2 early k2=190/272 by2=0.6985 mean=2.272 med=2.000 past7=0.0000 m4=ok m6=report m1b=38 zero=0/2472 zshare=0.0000
CELL decided bank cross d20_stack_pen 2v2 mid k2=178/272 by2=0.6544 mean=2.404 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=42 zero=0/2616 zshare=0.0000
CELL decided bank cross d20_stack_pen 2v2 late k2=138/272 by2=0.5074 mean=2.794 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=40 zero=0/3040 zshare=0.0000
CELL decided bank cross d20_reselect_pen 1v1 early k2=78/272 by2=0.2868 mean=3.375 med=3.000 past7=0.0147 m4=ok m6=report m1b=50 zero=0/1836 zshare=0.0000
CELL decided bank cross d20_reselect_pen 1v1 mid k2=64/272 by2=0.2353 mean=3.588 med=3.000 past7=0.0221 m4=ok m6=PASS m1b=50 zero=0/1952 zshare=0.0000
CELL decided bank cross d20_reselect_pen 1v1 late k2=34/272 by2=0.1250 mean=4.250 med=4.000 past7=0.0662 m4=ok m6=PASS m1b=54 zero=0/2312 zshare=0.0000
CELL decided bank cross d20_reselect_pen 2v2 early k2=190/272 by2=0.6985 mean=2.272 med=2.000 past7=0.0000 m4=ok m6=report m1b=38 zero=0/2472 zshare=0.0000
CELL decided bank cross d20_reselect_pen 2v2 mid k2=178/272 by2=0.6544 mean=2.404 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=42 zero=0/2616 zshare=0.0000
CELL decided bank cross d20_reselect_pen 2v2 late k2=138/272 by2=0.5074 mean=2.794 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=40 zero=0/3040 zshare=0.0000
CELL decided bank cross d20_cover_pen 1v1 early k2=78/272 by2=0.2868 mean=3.375 med=3.000 past7=0.0147 m4=ok m6=report m1b=50 zero=0/1836 zshare=0.0000
CELL decided bank cross d20_cover_pen 1v1 mid k2=64/272 by2=0.2353 mean=3.588 med=3.000 past7=0.0221 m4=ok m6=PASS m1b=50 zero=0/1952 zshare=0.0000
CELL decided bank cross d20_cover_pen 1v1 late k2=34/272 by2=0.1250 mean=4.250 med=4.000 past7=0.0662 m4=ok m6=PASS m1b=54 zero=0/2312 zshare=0.0000
CELL decided bank cross d20_cover_pen 2v2 early k2=190/272 by2=0.6985 mean=2.272 med=2.000 past7=0.0000 m4=ok m6=report m1b=38 zero=0/2472 zshare=0.0000
CELL decided bank cross d20_cover_pen 2v2 mid k2=178/272 by2=0.6544 mean=2.404 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=42 zero=0/2616 zshare=0.0000
CELL decided bank cross d20_cover_pen 2v2 late k2=138/272 by2=0.5074 mean=2.794 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=40 zero=0/3040 zshare=0.0000
CELL decided bank cross d20_ap4 1v1 early k2=78/272 by2=0.2868 mean=3.397 med=3.000 past7=0.0147 m4=ok m6=report m1b=46 zero=0/1848 zshare=0.0000
CELL decided bank cross d20_ap4 1v1 mid k2=64/272 by2=0.2353 mean=3.632 med=3.000 past7=0.0147 m4=ok m6=PASS m1b=46 zero=0/1976 zshare=0.0000
CELL decided bank cross d20_ap4 1v1 late k2=32/272 by2=0.1176 mean=4.287 med=4.000 past7=0.0662 m4=ok m6=PASS m1b=50 zero=0/2332 zshare=0.0000
CELL decided bank cross d20_ap4 2v2 early k2=190/272 by2=0.6985 mean=2.294 med=2.000 past7=0.0000 m4=ok m6=report m1b=36 zero=0/2496 zshare=0.0000
CELL decided bank cross d20_ap4 2v2 mid k2=172/272 by2=0.6324 mean=2.434 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=40 zero=0/2648 zshare=0.0000
CELL decided bank cross d20_ap4 2v2 late k2=136/272 by2=0.5000 mean=2.831 med=2.500 past7=0.0000 m4=ok m6=PASS m1b=38 zero=0/3080 zshare=0.0000

### Pool-only, no WP8 kit

CELL baseline greedy copy off 1v1 early k2=72/272 by2=0.2647 mean=3.390 med=3.000 past7=0.0147 m4=ok m6=report m1b=70 zero=24/1844 zshare=0.0130
CELL baseline greedy copy off 1v1 mid k2=62/272 by2=0.2279 mean=3.596 med=3.000 past7=0.0147 m4=ok m6=PASS m1b=70 zero=24/1956 zshare=0.0123
CELL baseline greedy copy off 1v1 late k2=32/272 by2=0.1176 mean=4.169 med=4.000 past7=0.0368 m4=ok m6=PASS m1b=82 zero=26/2268 zshare=0.0115
CELL baseline greedy copy off 2v2 early k2=206/272 by2=0.7574 mean=2.037 med=2.000 past7=0.0000 m4=ok m6=report m1b=84 zero=20/2216 zshare=0.0090
CELL baseline greedy copy off 2v2 mid k2=196/272 by2=0.7206 mean=2.118 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=84 zero=20/2304 zshare=0.0087
CELL baseline greedy copy off 2v2 late k2=162/272 by2=0.5956 mean=2.434 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=100 zero=20/2648 zshare=0.0076
CELL baseline greedy copy d20_stack 1v1 early k2=72/272 by2=0.2647 mean=3.390 med=3.000 past7=0.0147 m4=ok m6=report m1b=70 zero=24/1844 zshare=0.0130
CELL baseline greedy copy d20_stack 1v1 mid k2=62/272 by2=0.2279 mean=3.596 med=3.000 past7=0.0147 m4=ok m6=PASS m1b=70 zero=24/1956 zshare=0.0123
CELL baseline greedy copy d20_stack 1v1 late k2=32/272 by2=0.1176 mean=4.169 med=4.000 past7=0.0368 m4=ok m6=PASS m1b=82 zero=26/2268 zshare=0.0115
CELL baseline greedy copy d20_stack 2v2 early k2=206/272 by2=0.7574 mean=2.037 med=2.000 past7=0.0000 m4=ok m6=report m1b=84 zero=20/2216 zshare=0.0090
CELL baseline greedy copy d20_stack 2v2 mid k2=196/272 by2=0.7206 mean=2.118 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=84 zero=20/2304 zshare=0.0087
CELL baseline greedy copy d20_stack 2v2 late k2=162/272 by2=0.5956 mean=2.434 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=100 zero=20/2648 zshare=0.0076
CELL baseline greedy copy d20_reselect 1v1 early k2=72/272 by2=0.2647 mean=3.390 med=3.000 past7=0.0147 m4=ok m6=report m1b=70 zero=24/1844 zshare=0.0130
CELL baseline greedy copy d20_reselect 1v1 mid k2=62/272 by2=0.2279 mean=3.596 med=3.000 past7=0.0147 m4=ok m6=PASS m1b=70 zero=24/1956 zshare=0.0123
CELL baseline greedy copy d20_reselect 1v1 late k2=32/272 by2=0.1176 mean=4.169 med=4.000 past7=0.0368 m4=ok m6=PASS m1b=82 zero=26/2268 zshare=0.0115
CELL baseline greedy copy d20_reselect 2v2 early k2=206/272 by2=0.7574 mean=2.037 med=2.000 past7=0.0000 m4=ok m6=report m1b=84 zero=20/2216 zshare=0.0090
CELL baseline greedy copy d20_reselect 2v2 mid k2=196/272 by2=0.7206 mean=2.118 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=84 zero=20/2304 zshare=0.0087
CELL baseline greedy copy d20_reselect 2v2 late k2=162/272 by2=0.5956 mean=2.434 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=100 zero=20/2648 zshare=0.0076
CELL baseline greedy copy d20_cover 1v1 early k2=72/272 by2=0.2647 mean=3.390 med=3.000 past7=0.0147 m4=ok m6=report m1b=70 zero=24/1844 zshare=0.0130
CELL baseline greedy copy d20_cover 1v1 mid k2=62/272 by2=0.2279 mean=3.596 med=3.000 past7=0.0147 m4=ok m6=PASS m1b=70 zero=24/1956 zshare=0.0123
CELL baseline greedy copy d20_cover 1v1 late k2=32/272 by2=0.1176 mean=4.169 med=4.000 past7=0.0368 m4=ok m6=PASS m1b=82 zero=26/2268 zshare=0.0115
CELL baseline greedy copy d20_cover 2v2 early k2=206/272 by2=0.7574 mean=2.037 med=2.000 past7=0.0000 m4=ok m6=report m1b=84 zero=20/2216 zshare=0.0090
CELL baseline greedy copy d20_cover 2v2 mid k2=196/272 by2=0.7206 mean=2.118 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=84 zero=20/2304 zshare=0.0087
CELL baseline greedy copy d20_cover 2v2 late k2=162/272 by2=0.5956 mean=2.434 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=100 zero=20/2648 zshare=0.0076
CELL baseline greedy copy d20_stack_pen 1v1 early k2=72/272 by2=0.2647 mean=3.390 med=3.000 past7=0.0147 m4=ok m6=report m1b=70 zero=24/1844 zshare=0.0130
CELL baseline greedy copy d20_stack_pen 1v1 mid k2=62/272 by2=0.2279 mean=3.596 med=3.000 past7=0.0147 m4=ok m6=PASS m1b=70 zero=24/1956 zshare=0.0123
CELL baseline greedy copy d20_stack_pen 1v1 late k2=32/272 by2=0.1176 mean=4.169 med=4.000 past7=0.0368 m4=ok m6=PASS m1b=82 zero=26/2268 zshare=0.0115
CELL baseline greedy copy d20_stack_pen 2v2 early k2=206/272 by2=0.7574 mean=2.037 med=2.000 past7=0.0000 m4=ok m6=report m1b=84 zero=20/2216 zshare=0.0090
CELL baseline greedy copy d20_stack_pen 2v2 mid k2=196/272 by2=0.7206 mean=2.118 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=84 zero=20/2304 zshare=0.0087
CELL baseline greedy copy d20_stack_pen 2v2 late k2=162/272 by2=0.5956 mean=2.434 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=100 zero=20/2648 zshare=0.0076
CELL baseline bank copy off 1v1 early k2=66/272 by2=0.2426 mean=3.500 med=3.000 past7=0.0221 m4=ok m6=report m1b=60 zero=18/1904 zshare=0.0095
CELL baseline bank copy off 1v1 mid k2=56/272 by2=0.2059 mean=3.721 med=3.000 past7=0.0294 m4=ok m6=PASS m1b=60 zero=18/2024 zshare=0.0089
CELL baseline bank copy off 1v1 late k2=28/272 by2=0.1029 mean=4.353 med=4.000 past7=0.0735 m4=ok m6=PASS m1b=66 zero=20/2368 zshare=0.0084
CELL baseline bank copy off 2v2 early k2=196/272 by2=0.7206 mean=2.147 med=2.000 past7=0.0000 m4=ok m6=report m1b=68 zero=22/2336 zshare=0.0094
CELL baseline bank copy off 2v2 mid k2=188/272 by2=0.6912 mean=2.228 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=68 zero=22/2424 zshare=0.0091
CELL baseline bank copy off 2v2 late k2=158/272 by2=0.5809 mean=2.522 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=80 zero=26/2744 zshare=0.0095
CELL baseline bank copy d20_stack 1v1 early k2=66/272 by2=0.2426 mean=3.500 med=3.000 past7=0.0221 m4=ok m6=report m1b=60 zero=18/1904 zshare=0.0095
CELL baseline bank copy d20_stack 1v1 mid k2=56/272 by2=0.2059 mean=3.721 med=3.000 past7=0.0294 m4=ok m6=PASS m1b=60 zero=18/2024 zshare=0.0089
CELL baseline bank copy d20_stack 1v1 late k2=28/272 by2=0.1029 mean=4.353 med=4.000 past7=0.0735 m4=ok m6=PASS m1b=66 zero=20/2368 zshare=0.0084
CELL baseline bank copy d20_stack 2v2 early k2=196/272 by2=0.7206 mean=2.147 med=2.000 past7=0.0000 m4=ok m6=report m1b=68 zero=22/2336 zshare=0.0094
CELL baseline bank copy d20_stack 2v2 mid k2=188/272 by2=0.6912 mean=2.228 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=68 zero=22/2424 zshare=0.0091
CELL baseline bank copy d20_stack 2v2 late k2=158/272 by2=0.5809 mean=2.515 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=80 zero=26/2736 zshare=0.0095
CELL baseline bank copy d20_reselect 1v1 early k2=66/272 by2=0.2426 mean=3.500 med=3.000 past7=0.0221 m4=ok m6=report m1b=60 zero=18/1904 zshare=0.0095
CELL baseline bank copy d20_reselect 1v1 mid k2=56/272 by2=0.2059 mean=3.721 med=3.000 past7=0.0294 m4=ok m6=PASS m1b=60 zero=18/2024 zshare=0.0089
CELL baseline bank copy d20_reselect 1v1 late k2=28/272 by2=0.1029 mean=4.353 med=4.000 past7=0.0735 m4=ok m6=PASS m1b=66 zero=20/2368 zshare=0.0084
CELL baseline bank copy d20_reselect 2v2 early k2=196/272 by2=0.7206 mean=2.147 med=2.000 past7=0.0000 m4=ok m6=report m1b=68 zero=22/2336 zshare=0.0094
CELL baseline bank copy d20_reselect 2v2 mid k2=188/272 by2=0.6912 mean=2.228 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=68 zero=22/2424 zshare=0.0091
CELL baseline bank copy d20_reselect 2v2 late k2=158/272 by2=0.5809 mean=2.515 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=80 zero=26/2736 zshare=0.0095
CELL baseline bank copy d20_cover 1v1 early k2=66/272 by2=0.2426 mean=3.500 med=3.000 past7=0.0221 m4=ok m6=report m1b=60 zero=18/1904 zshare=0.0095
CELL baseline bank copy d20_cover 1v1 mid k2=56/272 by2=0.2059 mean=3.721 med=3.000 past7=0.0294 m4=ok m6=PASS m1b=60 zero=18/2024 zshare=0.0089
CELL baseline bank copy d20_cover 1v1 late k2=28/272 by2=0.1029 mean=4.353 med=4.000 past7=0.0735 m4=ok m6=PASS m1b=66 zero=20/2368 zshare=0.0084
CELL baseline bank copy d20_cover 2v2 early k2=196/272 by2=0.7206 mean=2.147 med=2.000 past7=0.0000 m4=ok m6=report m1b=68 zero=22/2336 zshare=0.0094
CELL baseline bank copy d20_cover 2v2 mid k2=188/272 by2=0.6912 mean=2.228 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=68 zero=22/2424 zshare=0.0091
CELL baseline bank copy d20_cover 2v2 late k2=158/272 by2=0.5809 mean=2.515 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=80 zero=26/2736 zshare=0.0095
CELL baseline bank copy d20_stack_pen 1v1 early k2=66/272 by2=0.2426 mean=3.500 med=3.000 past7=0.0221 m4=ok m6=report m1b=60 zero=18/1904 zshare=0.0095
CELL baseline bank copy d20_stack_pen 1v1 mid k2=56/272 by2=0.2059 mean=3.721 med=3.000 past7=0.0294 m4=ok m6=PASS m1b=60 zero=18/2024 zshare=0.0089
CELL baseline bank copy d20_stack_pen 1v1 late k2=28/272 by2=0.1029 mean=4.353 med=4.000 past7=0.0735 m4=ok m6=PASS m1b=66 zero=20/2368 zshare=0.0084
CELL baseline bank copy d20_stack_pen 2v2 early k2=196/272 by2=0.7206 mean=2.147 med=2.000 past7=0.0000 m4=ok m6=report m1b=68 zero=22/2336 zshare=0.0094
CELL baseline bank copy d20_stack_pen 2v2 mid k2=188/272 by2=0.6912 mean=2.228 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=68 zero=22/2424 zshare=0.0091
CELL baseline bank copy d20_stack_pen 2v2 late k2=158/272 by2=0.5809 mean=2.522 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=80 zero=26/2744 zshare=0.0095

FACT d20 d20_stack ok=1 fails=0 effect=136 gifts=136 reselects=0 reselect_heavy=0 follow_heavy=18 hammer=282 bank_spark=1652 bank_pass=954 m1b=356
FACT d20 d20_reselect ok=1 fails=0 effect=136 gifts=136 reselects=76 reselect_heavy=76 follow_heavy=18 hammer=282 bank_spark=1652 bank_pass=954 m1b=356
FACT d20 d20_cover ok=1 fails=0 effect=94 gifts=94 reselects=0 reselect_heavy=0 follow_heavy=16 hammer=282 bank_spark=1652 bank_pass=954 m1b=356
FACT d20 d20_stack_pen ok=0 fails=0 effect=132 gifts=132 reselects=0 reselect_heavy=0 follow_heavy=16 hammer=278 bank_spark=1658 bank_pass=962 m1b=356
FACT d20 d20_reselect_pen ok=0 fails=0 effect=132 gifts=132 reselects=74 reselect_heavy=66 follow_heavy=16 hammer=278 bank_spark=1666 bank_pass=962 m1b=356
FACT d20 d20_cover_pen ok=0 fails=0 effect=90 gifts=90 reselects=0 reselect_heavy=0 follow_heavy=14 hammer=278 bank_spark=1658 bank_pass=962 m1b=356
FACT d20 d20_ap4 ok=1 fails=0 effect=156 gifts=156 reselects=0 reselect_heavy=0 follow_heavy=22 hammer=302 bank_spark=1382 bank_pass=1286 m1b=336

**PROPOSAL. Revive D-20 as `d20_stack`.** It is the first arm in the list above that stays at or under the N turn-2 counts and at or under its own control, on the greedy copy cell, the bank copy cell, and the bank cross cell, and on the pool-only copy where that arm was run. The gift still happens (`effect` above is the bank-copy count).

Read of the mid rows. Greedy 1v1 copy, control k2=68 by2=0.2500, stack k2=68 by2=0.2500. Bank 2v2 copy mid, control k2=198 mean=2.191, stack k2=198 mean=2.184, reselect k2=198 mean=2.184, cover k2=198 mean=2.184. The ceiling for that cell is 232.

## D-25 Heavy Overcharge

The upgrade keys off the attacker's signature, which is what `SignatureChemistryRules` already returns. Meme has no signature, so a Meme heavy does not overcharge. A typeless heavy uses the attacker's primary type, same as the live chemistry rule. The clock applies the signature when the move is cast, which is this clock's rider convention (accuracy is in the damage, not in a miss roll).

Arms:

- `oc_all_a`: all four upgrades. Charged is D-26 wording A: +2 to the striker and the partner (solo +2).
- `oc_all_b`: all four. Charged is D-26 wording B: +1 to both, or +2 if the body is alone.
- `oc_dur`: only the duration upgrade, on any 3+ AP advantage hit. This still lengthens Shattered. r38 named Shatter.
- `oc_dur4`: the same duration upgrade, only when the move costs at least 4.
- `oc_burn_dur`: Burn starts at tier II and the four durations go to 2. No Charged bump and no Bot drain-now.
- `oc_sj`: only Slowed and Jammed go to 2 turns. Burn, Shatter, Charged, and Discount are untouched. This is the r38-clean subset.
- `oc_dur_pen` and `oc_sj_pen`: those duration rules, and the striker's next regen is cut by 1 when an overcharge cast happens.

Bot's drain-now goes through the same hostile-drain helper as Fee Collector. On the decided package every body has Double-Spend Guard, so the first 1 AP of hostile drain in a turn lands and the rest is blocked. A clean turn lets the overcharge drain land. A turn that already took a Tax or a Fee blocks it. That is the interaction, not a separate cap.

### Greedy copy

CELL decided greedy copy off 1v1 early k2=80/272 by2=0.2941 mean=3.368 med=3.000 past7=0.0147 m4=ok m6=report m1b=70 zero=0/1832 zshare=0.0000
CELL decided greedy copy off 1v1 mid k2=68/272 by2=0.2500 mean=3.574 med=3.000 past7=0.0147 m4=ok m6=PASS m1b=70 zero=0/1944 zshare=0.0000
CELL decided greedy copy off 1v1 late k2=38/272 by2=0.1397 mean=4.154 med=4.000 past7=0.0368 m4=ok m6=PASS m1b=82 zero=0/2260 zshare=0.0000
CELL decided greedy copy off 2v2 early k2=208/272 by2=0.7647 mean=2.029 med=2.000 past7=0.0000 m4=ok m6=report m1b=84 zero=0/2208 zshare=0.0000
CELL decided greedy copy off 2v2 mid k2=198/272 by2=0.7279 mean=2.110 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=84 zero=0/2296 zshare=0.0000
CELL decided greedy copy off 2v2 late k2=162/272 by2=0.5956 mean=2.419 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=100 zero=0/2632 zshare=0.0000
CELL decided greedy copy oc_all_a 1v1 early k2=80/272 by2=0.2941 mean=3.353 med=3.000 past7=0.0147 m4=ok m6=report m1b=68 zero=0/1824 zshare=0.0000
CELL decided greedy copy oc_all_a 1v1 mid k2=68/272 by2=0.2500 mean=3.566 med=3.000 past7=0.0147 m4=ok m6=PASS m1b=70 zero=0/1940 zshare=0.0000
CELL decided greedy copy oc_all_a 1v1 late k2=38/272 by2=0.1397 mean=4.140 med=4.000 past7=0.0368 m4=ok m6=PASS m1b=82 zero=0/2252 zshare=0.0000
CELL decided greedy copy oc_all_a 2v2 early k2=208/272 by2=0.7647 mean=2.029 med=2.000 past7=0.0000 m4=ok m6=report m1b=84 zero=0/2208 zshare=0.0000
CELL decided greedy copy oc_all_a 2v2 mid k2=198/272 by2=0.7279 mean=2.110 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=84 zero=0/2296 zshare=0.0000
CELL decided greedy copy oc_all_a 2v2 late k2=162/272 by2=0.5956 mean=2.419 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=100 zero=0/2632 zshare=0.0000
CELL decided greedy copy oc_all_b 1v1 early k2=80/272 by2=0.2941 mean=3.353 med=3.000 past7=0.0147 m4=ok m6=report m1b=68 zero=0/1824 zshare=0.0000
CELL decided greedy copy oc_all_b 1v1 mid k2=68/272 by2=0.2500 mean=3.566 med=3.000 past7=0.0147 m4=ok m6=PASS m1b=70 zero=0/1940 zshare=0.0000
CELL decided greedy copy oc_all_b 1v1 late k2=38/272 by2=0.1397 mean=4.140 med=4.000 past7=0.0368 m4=ok m6=PASS m1b=82 zero=0/2252 zshare=0.0000
CELL decided greedy copy oc_all_b 2v2 early k2=208/272 by2=0.7647 mean=2.029 med=2.000 past7=0.0000 m4=ok m6=report m1b=84 zero=0/2208 zshare=0.0000
CELL decided greedy copy oc_all_b 2v2 mid k2=198/272 by2=0.7279 mean=2.110 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=84 zero=0/2296 zshare=0.0000
CELL decided greedy copy oc_all_b 2v2 late k2=162/272 by2=0.5956 mean=2.419 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=100 zero=0/2632 zshare=0.0000
CELL decided greedy copy oc_dur 1v1 early k2=80/272 by2=0.2941 mean=3.368 med=3.000 past7=0.0147 m4=ok m6=report m1b=70 zero=0/1832 zshare=0.0000
CELL decided greedy copy oc_dur 1v1 mid k2=68/272 by2=0.2500 mean=3.574 med=3.000 past7=0.0147 m4=ok m6=PASS m1b=70 zero=0/1944 zshare=0.0000
CELL decided greedy copy oc_dur 1v1 late k2=38/272 by2=0.1397 mean=4.154 med=4.000 past7=0.0368 m4=ok m6=PASS m1b=82 zero=0/2260 zshare=0.0000
CELL decided greedy copy oc_dur 2v2 early k2=208/272 by2=0.7647 mean=2.029 med=2.000 past7=0.0000 m4=ok m6=report m1b=84 zero=0/2208 zshare=0.0000
CELL decided greedy copy oc_dur 2v2 mid k2=198/272 by2=0.7279 mean=2.110 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=84 zero=0/2296 zshare=0.0000
CELL decided greedy copy oc_dur 2v2 late k2=162/272 by2=0.5956 mean=2.419 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=100 zero=0/2632 zshare=0.0000
CELL decided greedy copy oc_dur4 1v1 early k2=80/272 by2=0.2941 mean=3.368 med=3.000 past7=0.0147 m4=ok m6=report m1b=70 zero=0/1832 zshare=0.0000
CELL decided greedy copy oc_dur4 1v1 mid k2=68/272 by2=0.2500 mean=3.574 med=3.000 past7=0.0147 m4=ok m6=PASS m1b=70 zero=0/1944 zshare=0.0000
CELL decided greedy copy oc_dur4 1v1 late k2=38/272 by2=0.1397 mean=4.154 med=4.000 past7=0.0368 m4=ok m6=PASS m1b=82 zero=0/2260 zshare=0.0000
CELL decided greedy copy oc_dur4 2v2 early k2=208/272 by2=0.7647 mean=2.029 med=2.000 past7=0.0000 m4=ok m6=report m1b=84 zero=0/2208 zshare=0.0000
CELL decided greedy copy oc_dur4 2v2 mid k2=198/272 by2=0.7279 mean=2.110 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=84 zero=0/2296 zshare=0.0000
CELL decided greedy copy oc_dur4 2v2 late k2=162/272 by2=0.5956 mean=2.419 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=100 zero=0/2632 zshare=0.0000
CELL decided greedy copy oc_burn_dur 1v1 early k2=80/272 by2=0.2941 mean=3.353 med=3.000 past7=0.0147 m4=ok m6=report m1b=68 zero=0/1824 zshare=0.0000
CELL decided greedy copy oc_burn_dur 1v1 mid k2=68/272 by2=0.2500 mean=3.574 med=3.000 past7=0.0147 m4=ok m6=PASS m1b=70 zero=0/1944 zshare=0.0000
CELL decided greedy copy oc_burn_dur 1v1 late k2=38/272 by2=0.1397 mean=4.154 med=4.000 past7=0.0368 m4=ok m6=PASS m1b=82 zero=0/2260 zshare=0.0000
CELL decided greedy copy oc_burn_dur 2v2 early k2=208/272 by2=0.7647 mean=2.029 med=2.000 past7=0.0000 m4=ok m6=report m1b=84 zero=0/2208 zshare=0.0000
CELL decided greedy copy oc_burn_dur 2v2 mid k2=198/272 by2=0.7279 mean=2.110 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=84 zero=0/2296 zshare=0.0000
CELL decided greedy copy oc_burn_dur 2v2 late k2=162/272 by2=0.5956 mean=2.419 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=100 zero=0/2632 zshare=0.0000
CELL decided greedy copy oc_sj 1v1 early k2=80/272 by2=0.2941 mean=3.368 med=3.000 past7=0.0147 m4=ok m6=report m1b=70 zero=0/1832 zshare=0.0000
CELL decided greedy copy oc_sj 1v1 mid k2=68/272 by2=0.2500 mean=3.574 med=3.000 past7=0.0147 m4=ok m6=PASS m1b=70 zero=0/1944 zshare=0.0000
CELL decided greedy copy oc_sj 1v1 late k2=38/272 by2=0.1397 mean=4.154 med=4.000 past7=0.0368 m4=ok m6=PASS m1b=82 zero=0/2260 zshare=0.0000
CELL decided greedy copy oc_sj 2v2 early k2=208/272 by2=0.7647 mean=2.029 med=2.000 past7=0.0000 m4=ok m6=report m1b=84 zero=0/2208 zshare=0.0000
CELL decided greedy copy oc_sj 2v2 mid k2=198/272 by2=0.7279 mean=2.110 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=84 zero=0/2296 zshare=0.0000
CELL decided greedy copy oc_sj 2v2 late k2=162/272 by2=0.5956 mean=2.419 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=100 zero=0/2632 zshare=0.0000
CELL decided greedy copy oc_dur_pen 1v1 early k2=80/272 by2=0.2941 mean=3.375 med=3.000 past7=0.0147 m4=ok m6=report m1b=66 zero=0/1836 zshare=0.0000
CELL decided greedy copy oc_dur_pen 1v1 mid k2=68/272 by2=0.2500 mean=3.559 med=3.000 past7=0.0147 m4=ok m6=PASS m1b=66 zero=0/1936 zshare=0.0000
CELL decided greedy copy oc_dur_pen 1v1 late k2=38/272 by2=0.1397 mean=4.162 med=4.000 past7=0.0368 m4=ok m6=PASS m1b=80 zero=0/2264 zshare=0.0000
CELL decided greedy copy oc_dur_pen 2v2 early k2=208/272 by2=0.7647 mean=2.029 med=2.000 past7=0.0000 m4=ok m6=report m1b=84 zero=0/2208 zshare=0.0000
CELL decided greedy copy oc_dur_pen 2v2 mid k2=198/272 by2=0.7279 mean=2.110 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=84 zero=0/2296 zshare=0.0000
CELL decided greedy copy oc_dur_pen 2v2 late k2=162/272 by2=0.5956 mean=2.419 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=100 zero=0/2632 zshare=0.0000
CELL decided greedy copy oc_sj_pen 1v1 early k2=80/272 by2=0.2941 mean=3.375 med=3.000 past7=0.0147 m4=ok m6=report m1b=66 zero=0/1836 zshare=0.0000
CELL decided greedy copy oc_sj_pen 1v1 mid k2=68/272 by2=0.2500 mean=3.559 med=3.000 past7=0.0147 m4=ok m6=PASS m1b=66 zero=0/1936 zshare=0.0000
CELL decided greedy copy oc_sj_pen 1v1 late k2=38/272 by2=0.1397 mean=4.162 med=4.000 past7=0.0368 m4=ok m6=PASS m1b=80 zero=0/2264 zshare=0.0000
CELL decided greedy copy oc_sj_pen 2v2 early k2=208/272 by2=0.7647 mean=2.029 med=2.000 past7=0.0000 m4=ok m6=report m1b=84 zero=0/2208 zshare=0.0000
CELL decided greedy copy oc_sj_pen 2v2 mid k2=198/272 by2=0.7279 mean=2.110 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=84 zero=0/2296 zshare=0.0000
CELL decided greedy copy oc_sj_pen 2v2 late k2=162/272 by2=0.5956 mean=2.419 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=100 zero=0/2632 zshare=0.0000

### Player bank, copy

CELL decided bank copy off 1v1 early k2=78/272 by2=0.2868 mean=3.375 med=3.000 past7=0.0147 m4=ok m6=report m1b=50 zero=0/1836 zshare=0.0000
CELL decided bank copy off 1v1 mid k2=64/272 by2=0.2353 mean=3.588 med=3.000 past7=0.0221 m4=ok m6=PASS m1b=50 zero=0/1952 zshare=0.0000
CELL decided bank copy off 1v1 late k2=34/272 by2=0.1250 mean=4.250 med=4.000 past7=0.0662 m4=ok m6=PASS m1b=54 zero=0/2312 zshare=0.0000
CELL decided bank copy off 2v2 early k2=208/272 by2=0.7647 mean=2.132 med=2.000 past7=0.0000 m4=ok m6=report m1b=70 zero=0/2320 zshare=0.0000
CELL decided bank copy off 2v2 mid k2=198/272 by2=0.7279 mean=2.191 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=62 zero=0/2384 zshare=0.0000
CELL decided bank copy off 2v2 late k2=162/272 by2=0.5956 mean=2.463 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=70 zero=0/2680 zshare=0.0000
CELL decided bank copy oc_all_a 1v1 early k2=78/272 by2=0.2868 mean=3.360 med=3.000 past7=0.0147 m4=ok m6=report m1b=50 zero=0/1828 zshare=0.0000
CELL decided bank copy oc_all_a 1v1 mid k2=64/272 by2=0.2353 mean=3.581 med=3.000 past7=0.0221 m4=ok m6=PASS m1b=50 zero=0/1948 zshare=0.0000
CELL decided bank copy oc_all_a 1v1 late k2=34/272 by2=0.1250 mean=4.228 med=4.000 past7=0.0588 m4=ok m6=PASS m1b=54 zero=0/2300 zshare=0.0000
CELL decided bank copy oc_all_a 2v2 early k2=208/272 by2=0.7647 mean=2.125 med=2.000 past7=0.0000 m4=ok m6=report m1b=70 zero=0/2312 zshare=0.0000
CELL decided bank copy oc_all_a 2v2 mid k2=198/272 by2=0.7279 mean=2.184 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=62 zero=0/2376 zshare=0.0000
CELL decided bank copy oc_all_a 2v2 late k2=162/272 by2=0.5956 mean=2.463 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=70 zero=0/2680 zshare=0.0000
CELL decided bank copy oc_all_b 1v1 early k2=78/272 by2=0.2868 mean=3.360 med=3.000 past7=0.0147 m4=ok m6=report m1b=50 zero=0/1828 zshare=0.0000
CELL decided bank copy oc_all_b 1v1 mid k2=64/272 by2=0.2353 mean=3.581 med=3.000 past7=0.0221 m4=ok m6=PASS m1b=50 zero=0/1948 zshare=0.0000
CELL decided bank copy oc_all_b 1v1 late k2=34/272 by2=0.1250 mean=4.228 med=4.000 past7=0.0588 m4=ok m6=PASS m1b=54 zero=0/2300 zshare=0.0000
CELL decided bank copy oc_all_b 2v2 early k2=208/272 by2=0.7647 mean=2.132 med=2.000 past7=0.0000 m4=ok m6=report m1b=70 zero=0/2320 zshare=0.0000
CELL decided bank copy oc_all_b 2v2 mid k2=198/272 by2=0.7279 mean=2.191 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=62 zero=0/2384 zshare=0.0000
CELL decided bank copy oc_all_b 2v2 late k2=162/272 by2=0.5956 mean=2.463 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=70 zero=0/2680 zshare=0.0000
CELL decided bank copy oc_dur 1v1 early k2=78/272 by2=0.2868 mean=3.375 med=3.000 past7=0.0147 m4=ok m6=report m1b=50 zero=0/1836 zshare=0.0000
CELL decided bank copy oc_dur 1v1 mid k2=64/272 by2=0.2353 mean=3.588 med=3.000 past7=0.0221 m4=ok m6=PASS m1b=50 zero=0/1952 zshare=0.0000
CELL decided bank copy oc_dur 1v1 late k2=34/272 by2=0.1250 mean=4.250 med=4.000 past7=0.0662 m4=ok m6=PASS m1b=54 zero=0/2312 zshare=0.0000
CELL decided bank copy oc_dur 2v2 early k2=208/272 by2=0.7647 mean=2.132 med=2.000 past7=0.0000 m4=ok m6=report m1b=70 zero=0/2320 zshare=0.0000
CELL decided bank copy oc_dur 2v2 mid k2=198/272 by2=0.7279 mean=2.191 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=62 zero=0/2384 zshare=0.0000
CELL decided bank copy oc_dur 2v2 late k2=162/272 by2=0.5956 mean=2.463 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=70 zero=0/2680 zshare=0.0000
CELL decided bank copy oc_dur4 1v1 early k2=78/272 by2=0.2868 mean=3.375 med=3.000 past7=0.0147 m4=ok m6=report m1b=50 zero=0/1836 zshare=0.0000
CELL decided bank copy oc_dur4 1v1 mid k2=64/272 by2=0.2353 mean=3.588 med=3.000 past7=0.0221 m4=ok m6=PASS m1b=50 zero=0/1952 zshare=0.0000
CELL decided bank copy oc_dur4 1v1 late k2=34/272 by2=0.1250 mean=4.250 med=4.000 past7=0.0662 m4=ok m6=PASS m1b=54 zero=0/2312 zshare=0.0000
CELL decided bank copy oc_dur4 2v2 early k2=208/272 by2=0.7647 mean=2.132 med=2.000 past7=0.0000 m4=ok m6=report m1b=70 zero=0/2320 zshare=0.0000
CELL decided bank copy oc_dur4 2v2 mid k2=198/272 by2=0.7279 mean=2.191 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=62 zero=0/2384 zshare=0.0000
CELL decided bank copy oc_dur4 2v2 late k2=162/272 by2=0.5956 mean=2.463 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=70 zero=0/2680 zshare=0.0000
CELL decided bank copy oc_burn_dur 1v1 early k2=78/272 by2=0.2868 mean=3.375 med=3.000 past7=0.0147 m4=ok m6=report m1b=50 zero=0/1836 zshare=0.0000
CELL decided bank copy oc_burn_dur 1v1 mid k2=64/272 by2=0.2353 mean=3.588 med=3.000 past7=0.0221 m4=ok m6=PASS m1b=50 zero=0/1952 zshare=0.0000
CELL decided bank copy oc_burn_dur 1v1 late k2=34/272 by2=0.1250 mean=4.250 med=4.000 past7=0.0662 m4=ok m6=PASS m1b=54 zero=0/2312 zshare=0.0000
CELL decided bank copy oc_burn_dur 2v2 early k2=208/272 by2=0.7647 mean=2.132 med=2.000 past7=0.0000 m4=ok m6=report m1b=70 zero=0/2320 zshare=0.0000
CELL decided bank copy oc_burn_dur 2v2 mid k2=198/272 by2=0.7279 mean=2.191 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=62 zero=0/2384 zshare=0.0000
CELL decided bank copy oc_burn_dur 2v2 late k2=162/272 by2=0.5956 mean=2.463 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=70 zero=0/2680 zshare=0.0000
CELL decided bank copy oc_sj 1v1 early k2=78/272 by2=0.2868 mean=3.375 med=3.000 past7=0.0147 m4=ok m6=report m1b=50 zero=0/1836 zshare=0.0000
CELL decided bank copy oc_sj 1v1 mid k2=64/272 by2=0.2353 mean=3.588 med=3.000 past7=0.0221 m4=ok m6=PASS m1b=50 zero=0/1952 zshare=0.0000
CELL decided bank copy oc_sj 1v1 late k2=34/272 by2=0.1250 mean=4.250 med=4.000 past7=0.0662 m4=ok m6=PASS m1b=54 zero=0/2312 zshare=0.0000
CELL decided bank copy oc_sj 2v2 early k2=208/272 by2=0.7647 mean=2.132 med=2.000 past7=0.0000 m4=ok m6=report m1b=70 zero=0/2320 zshare=0.0000
CELL decided bank copy oc_sj 2v2 mid k2=198/272 by2=0.7279 mean=2.191 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=62 zero=0/2384 zshare=0.0000
CELL decided bank copy oc_sj 2v2 late k2=162/272 by2=0.5956 mean=2.463 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=70 zero=0/2680 zshare=0.0000
CELL decided bank copy oc_dur_pen 1v1 early k2=78/272 by2=0.2868 mean=3.412 med=3.000 past7=0.0221 m4=ok m6=report m1b=50 zero=0/1856 zshare=0.0000
CELL decided bank copy oc_dur_pen 1v1 mid k2=64/272 by2=0.2353 mean=3.654 med=3.000 past7=0.0368 m4=ok m6=PASS m1b=50 zero=0/1988 zshare=0.0000
CELL decided bank copy oc_dur_pen 1v1 late k2=34/272 by2=0.1250 mean=4.331 med=4.000 past7=0.0662 m4=ok m6=PASS m1b=54 zero=0/2356 zshare=0.0000
CELL decided bank copy oc_dur_pen 2v2 early k2=208/272 by2=0.7647 mean=2.132 med=2.000 past7=0.0000 m4=ok m6=report m1b=70 zero=0/2320 zshare=0.0000
CELL decided bank copy oc_dur_pen 2v2 mid k2=198/272 by2=0.7279 mean=2.191 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=62 zero=0/2384 zshare=0.0000
CELL decided bank copy oc_dur_pen 2v2 late k2=162/272 by2=0.5956 mean=2.471 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=70 zero=0/2688 zshare=0.0000
CELL decided bank copy oc_sj_pen 1v1 early k2=78/272 by2=0.2868 mean=3.412 med=3.000 past7=0.0221 m4=ok m6=report m1b=50 zero=0/1856 zshare=0.0000
CELL decided bank copy oc_sj_pen 1v1 mid k2=64/272 by2=0.2353 mean=3.654 med=3.000 past7=0.0368 m4=ok m6=PASS m1b=50 zero=0/1988 zshare=0.0000
CELL decided bank copy oc_sj_pen 1v1 late k2=34/272 by2=0.1250 mean=4.331 med=4.000 past7=0.0662 m4=ok m6=PASS m1b=54 zero=0/2356 zshare=0.0000
CELL decided bank copy oc_sj_pen 2v2 early k2=208/272 by2=0.7647 mean=2.132 med=2.000 past7=0.0000 m4=ok m6=report m1b=70 zero=0/2320 zshare=0.0000
CELL decided bank copy oc_sj_pen 2v2 mid k2=198/272 by2=0.7279 mean=2.191 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=62 zero=0/2384 zshare=0.0000
CELL decided bank copy oc_sj_pen 2v2 late k2=162/272 by2=0.5956 mean=2.471 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=70 zero=0/2688 zshare=0.0000

### Player bank, cross

CELL decided bank cross off 1v1 early k2=78/272 by2=0.2868 mean=3.375 med=3.000 past7=0.0147 m4=ok m6=report m1b=50 zero=0/1836 zshare=0.0000
CELL decided bank cross off 1v1 mid k2=64/272 by2=0.2353 mean=3.588 med=3.000 past7=0.0221 m4=ok m6=PASS m1b=50 zero=0/1952 zshare=0.0000
CELL decided bank cross off 1v1 late k2=34/272 by2=0.1250 mean=4.250 med=4.000 past7=0.0662 m4=ok m6=PASS m1b=54 zero=0/2312 zshare=0.0000
CELL decided bank cross off 2v2 early k2=190/272 by2=0.6985 mean=2.272 med=2.000 past7=0.0000 m4=ok m6=report m1b=38 zero=0/2472 zshare=0.0000
CELL decided bank cross off 2v2 mid k2=178/272 by2=0.6544 mean=2.404 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=44 zero=0/2616 zshare=0.0000
CELL decided bank cross off 2v2 late k2=138/272 by2=0.5074 mean=2.809 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=42 zero=0/3056 zshare=0.0000
CELL decided bank cross oc_all_a 1v1 early k2=78/272 by2=0.2868 mean=3.360 med=3.000 past7=0.0147 m4=ok m6=report m1b=50 zero=0/1828 zshare=0.0000
CELL decided bank cross oc_all_a 1v1 mid k2=64/272 by2=0.2353 mean=3.581 med=3.000 past7=0.0221 m4=ok m6=PASS m1b=50 zero=0/1948 zshare=0.0000
CELL decided bank cross oc_all_a 1v1 late k2=34/272 by2=0.1250 mean=4.228 med=4.000 past7=0.0588 m4=ok m6=PASS m1b=54 zero=0/2300 zshare=0.0000
CELL decided bank cross oc_all_a 2v2 early k2=190/272 by2=0.6985 mean=2.272 med=2.000 past7=0.0000 m4=ok m6=report m1b=38 zero=0/2472 zshare=0.0000
CELL decided bank cross oc_all_a 2v2 mid k2=178/272 by2=0.6544 mean=2.404 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=44 zero=0/2616 zshare=0.0000
CELL decided bank cross oc_all_a 2v2 late k2=138/272 by2=0.5074 mean=2.809 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=40 zero=0/3056 zshare=0.0000
CELL decided bank cross oc_all_b 1v1 early k2=78/272 by2=0.2868 mean=3.360 med=3.000 past7=0.0147 m4=ok m6=report m1b=50 zero=0/1828 zshare=0.0000
CELL decided bank cross oc_all_b 1v1 mid k2=64/272 by2=0.2353 mean=3.581 med=3.000 past7=0.0221 m4=ok m6=PASS m1b=50 zero=0/1948 zshare=0.0000
CELL decided bank cross oc_all_b 1v1 late k2=34/272 by2=0.1250 mean=4.228 med=4.000 past7=0.0588 m4=ok m6=PASS m1b=54 zero=0/2300 zshare=0.0000
CELL decided bank cross oc_all_b 2v2 early k2=190/272 by2=0.6985 mean=2.272 med=2.000 past7=0.0000 m4=ok m6=report m1b=38 zero=0/2472 zshare=0.0000
CELL decided bank cross oc_all_b 2v2 mid k2=178/272 by2=0.6544 mean=2.404 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=44 zero=0/2616 zshare=0.0000
CELL decided bank cross oc_all_b 2v2 late k2=138/272 by2=0.5074 mean=2.809 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=40 zero=0/3056 zshare=0.0000
CELL decided bank cross oc_dur 1v1 early k2=78/272 by2=0.2868 mean=3.375 med=3.000 past7=0.0147 m4=ok m6=report m1b=50 zero=0/1836 zshare=0.0000
CELL decided bank cross oc_dur 1v1 mid k2=64/272 by2=0.2353 mean=3.588 med=3.000 past7=0.0221 m4=ok m6=PASS m1b=50 zero=0/1952 zshare=0.0000
CELL decided bank cross oc_dur 1v1 late k2=34/272 by2=0.1250 mean=4.250 med=4.000 past7=0.0662 m4=ok m6=PASS m1b=54 zero=0/2312 zshare=0.0000
CELL decided bank cross oc_dur 2v2 early k2=190/272 by2=0.6985 mean=2.272 med=2.000 past7=0.0000 m4=ok m6=report m1b=38 zero=0/2472 zshare=0.0000
CELL decided bank cross oc_dur 2v2 mid k2=178/272 by2=0.6544 mean=2.404 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=44 zero=0/2616 zshare=0.0000
CELL decided bank cross oc_dur 2v2 late k2=138/272 by2=0.5074 mean=2.809 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=42 zero=0/3056 zshare=0.0000
CELL decided bank cross oc_dur4 1v1 early k2=78/272 by2=0.2868 mean=3.375 med=3.000 past7=0.0147 m4=ok m6=report m1b=50 zero=0/1836 zshare=0.0000
CELL decided bank cross oc_dur4 1v1 mid k2=64/272 by2=0.2353 mean=3.588 med=3.000 past7=0.0221 m4=ok m6=PASS m1b=50 zero=0/1952 zshare=0.0000
CELL decided bank cross oc_dur4 1v1 late k2=34/272 by2=0.1250 mean=4.250 med=4.000 past7=0.0662 m4=ok m6=PASS m1b=54 zero=0/2312 zshare=0.0000
CELL decided bank cross oc_dur4 2v2 early k2=190/272 by2=0.6985 mean=2.272 med=2.000 past7=0.0000 m4=ok m6=report m1b=38 zero=0/2472 zshare=0.0000
CELL decided bank cross oc_dur4 2v2 mid k2=178/272 by2=0.6544 mean=2.404 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=44 zero=0/2616 zshare=0.0000
CELL decided bank cross oc_dur4 2v2 late k2=138/272 by2=0.5074 mean=2.809 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=42 zero=0/3056 zshare=0.0000
CELL decided bank cross oc_burn_dur 1v1 early k2=78/272 by2=0.2868 mean=3.375 med=3.000 past7=0.0147 m4=ok m6=report m1b=50 zero=0/1836 zshare=0.0000
CELL decided bank cross oc_burn_dur 1v1 mid k2=64/272 by2=0.2353 mean=3.588 med=3.000 past7=0.0221 m4=ok m6=PASS m1b=50 zero=0/1952 zshare=0.0000
CELL decided bank cross oc_burn_dur 1v1 late k2=34/272 by2=0.1250 mean=4.250 med=4.000 past7=0.0662 m4=ok m6=PASS m1b=54 zero=0/2312 zshare=0.0000
CELL decided bank cross oc_burn_dur 2v2 early k2=190/272 by2=0.6985 mean=2.272 med=2.000 past7=0.0000 m4=ok m6=report m1b=38 zero=0/2472 zshare=0.0000
CELL decided bank cross oc_burn_dur 2v2 mid k2=178/272 by2=0.6544 mean=2.404 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=44 zero=0/2616 zshare=0.0000
CELL decided bank cross oc_burn_dur 2v2 late k2=138/272 by2=0.5074 mean=2.809 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=42 zero=0/3056 zshare=0.0000
CELL decided bank cross oc_sj 1v1 early k2=78/272 by2=0.2868 mean=3.375 med=3.000 past7=0.0147 m4=ok m6=report m1b=50 zero=0/1836 zshare=0.0000
CELL decided bank cross oc_sj 1v1 mid k2=64/272 by2=0.2353 mean=3.588 med=3.000 past7=0.0221 m4=ok m6=PASS m1b=50 zero=0/1952 zshare=0.0000
CELL decided bank cross oc_sj 1v1 late k2=34/272 by2=0.1250 mean=4.250 med=4.000 past7=0.0662 m4=ok m6=PASS m1b=54 zero=0/2312 zshare=0.0000
CELL decided bank cross oc_sj 2v2 early k2=190/272 by2=0.6985 mean=2.272 med=2.000 past7=0.0000 m4=ok m6=report m1b=38 zero=0/2472 zshare=0.0000
CELL decided bank cross oc_sj 2v2 mid k2=178/272 by2=0.6544 mean=2.404 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=44 zero=0/2616 zshare=0.0000
CELL decided bank cross oc_sj 2v2 late k2=138/272 by2=0.5074 mean=2.809 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=42 zero=0/3056 zshare=0.0000
CELL decided bank cross oc_dur_pen 1v1 early k2=78/272 by2=0.2868 mean=3.412 med=3.000 past7=0.0221 m4=ok m6=report m1b=50 zero=0/1856 zshare=0.0000
CELL decided bank cross oc_dur_pen 1v1 mid k2=64/272 by2=0.2353 mean=3.654 med=3.000 past7=0.0368 m4=ok m6=PASS m1b=50 zero=0/1988 zshare=0.0000
CELL decided bank cross oc_dur_pen 1v1 late k2=34/272 by2=0.1250 mean=4.331 med=4.000 past7=0.0662 m4=ok m6=PASS m1b=54 zero=0/2356 zshare=0.0000
CELL decided bank cross oc_dur_pen 2v2 early k2=190/272 by2=0.6985 mean=2.272 med=2.000 past7=0.0000 m4=ok m6=report m1b=38 zero=0/2472 zshare=0.0000
CELL decided bank cross oc_dur_pen 2v2 mid k2=178/272 by2=0.6544 mean=2.404 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=44 zero=0/2616 zshare=0.0000
CELL decided bank cross oc_dur_pen 2v2 late k2=138/272 by2=0.5074 mean=2.809 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=42 zero=0/3056 zshare=0.0000
CELL decided bank cross oc_sj_pen 1v1 early k2=78/272 by2=0.2868 mean=3.412 med=3.000 past7=0.0221 m4=ok m6=report m1b=50 zero=0/1856 zshare=0.0000
CELL decided bank cross oc_sj_pen 1v1 mid k2=64/272 by2=0.2353 mean=3.654 med=3.000 past7=0.0368 m4=ok m6=PASS m1b=50 zero=0/1988 zshare=0.0000
CELL decided bank cross oc_sj_pen 1v1 late k2=34/272 by2=0.1250 mean=4.331 med=4.000 past7=0.0662 m4=ok m6=PASS m1b=54 zero=0/2356 zshare=0.0000
CELL decided bank cross oc_sj_pen 2v2 early k2=190/272 by2=0.6985 mean=2.272 med=2.000 past7=0.0000 m4=ok m6=report m1b=38 zero=0/2472 zshare=0.0000
CELL decided bank cross oc_sj_pen 2v2 mid k2=178/272 by2=0.6544 mean=2.404 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=44 zero=0/2616 zshare=0.0000
CELL decided bank cross oc_sj_pen 2v2 late k2=138/272 by2=0.5074 mean=2.809 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=42 zero=0/3056 zshare=0.0000

### Pool-only

CELL baseline greedy copy off 1v1 early k2=72/272 by2=0.2647 mean=3.390 med=3.000 past7=0.0147 m4=ok m6=report m1b=70 zero=24/1844 zshare=0.0130
CELL baseline greedy copy off 1v1 mid k2=62/272 by2=0.2279 mean=3.596 med=3.000 past7=0.0147 m4=ok m6=PASS m1b=70 zero=24/1956 zshare=0.0123
CELL baseline greedy copy off 1v1 late k2=32/272 by2=0.1176 mean=4.169 med=4.000 past7=0.0368 m4=ok m6=PASS m1b=82 zero=26/2268 zshare=0.0115
CELL baseline greedy copy off 2v2 early k2=206/272 by2=0.7574 mean=2.037 med=2.000 past7=0.0000 m4=ok m6=report m1b=84 zero=20/2216 zshare=0.0090
CELL baseline greedy copy off 2v2 mid k2=196/272 by2=0.7206 mean=2.118 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=84 zero=20/2304 zshare=0.0087
CELL baseline greedy copy off 2v2 late k2=162/272 by2=0.5956 mean=2.434 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=100 zero=20/2648 zshare=0.0076
CELL baseline greedy copy oc_all_b 1v1 early k2=72/272 by2=0.2647 mean=3.375 med=3.000 past7=0.0147 m4=ok m6=report m1b=68 zero=24/1836 zshare=0.0131
CELL baseline greedy copy oc_all_b 1v1 mid k2=62/272 by2=0.2279 mean=3.588 med=3.000 past7=0.0147 m4=ok m6=PASS m1b=70 zero=24/1952 zshare=0.0123
CELL baseline greedy copy oc_all_b 1v1 late k2=32/272 by2=0.1176 mean=4.154 med=4.000 past7=0.0368 m4=ok m6=PASS m1b=82 zero=26/2260 zshare=0.0115
CELL baseline greedy copy oc_all_b 2v2 early k2=206/272 by2=0.7574 mean=2.037 med=2.000 past7=0.0000 m4=ok m6=report m1b=84 zero=20/2216 zshare=0.0090
CELL baseline greedy copy oc_all_b 2v2 mid k2=196/272 by2=0.7206 mean=2.118 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=84 zero=20/2304 zshare=0.0087
CELL baseline greedy copy oc_all_b 2v2 late k2=162/272 by2=0.5956 mean=2.434 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=100 zero=20/2648 zshare=0.0076
CELL baseline greedy copy oc_dur 1v1 early k2=72/272 by2=0.2647 mean=3.390 med=3.000 past7=0.0147 m4=ok m6=report m1b=70 zero=24/1844 zshare=0.0130
CELL baseline greedy copy oc_dur 1v1 mid k2=62/272 by2=0.2279 mean=3.596 med=3.000 past7=0.0147 m4=ok m6=PASS m1b=70 zero=24/1956 zshare=0.0123
CELL baseline greedy copy oc_dur 1v1 late k2=32/272 by2=0.1176 mean=4.169 med=4.000 past7=0.0368 m4=ok m6=PASS m1b=82 zero=26/2268 zshare=0.0115
CELL baseline greedy copy oc_dur 2v2 early k2=206/272 by2=0.7574 mean=2.037 med=2.000 past7=0.0000 m4=ok m6=report m1b=84 zero=20/2216 zshare=0.0090
CELL baseline greedy copy oc_dur 2v2 mid k2=196/272 by2=0.7206 mean=2.118 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=84 zero=20/2304 zshare=0.0087
CELL baseline greedy copy oc_dur 2v2 late k2=162/272 by2=0.5956 mean=2.434 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=100 zero=20/2648 zshare=0.0076
CELL baseline greedy copy oc_sj 1v1 early k2=72/272 by2=0.2647 mean=3.390 med=3.000 past7=0.0147 m4=ok m6=report m1b=70 zero=24/1844 zshare=0.0130
CELL baseline greedy copy oc_sj 1v1 mid k2=62/272 by2=0.2279 mean=3.596 med=3.000 past7=0.0147 m4=ok m6=PASS m1b=70 zero=24/1956 zshare=0.0123
CELL baseline greedy copy oc_sj 1v1 late k2=32/272 by2=0.1176 mean=4.169 med=4.000 past7=0.0368 m4=ok m6=PASS m1b=82 zero=26/2268 zshare=0.0115
CELL baseline greedy copy oc_sj 2v2 early k2=206/272 by2=0.7574 mean=2.037 med=2.000 past7=0.0000 m4=ok m6=report m1b=84 zero=20/2216 zshare=0.0090
CELL baseline greedy copy oc_sj 2v2 mid k2=196/272 by2=0.7206 mean=2.118 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=84 zero=20/2304 zshare=0.0087
CELL baseline greedy copy oc_sj 2v2 late k2=162/272 by2=0.5956 mean=2.434 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=100 zero=20/2648 zshare=0.0076
CELL baseline bank copy off 1v1 early k2=66/272 by2=0.2426 mean=3.500 med=3.000 past7=0.0221 m4=ok m6=report m1b=60 zero=18/1904 zshare=0.0095
CELL baseline bank copy off 1v1 mid k2=56/272 by2=0.2059 mean=3.721 med=3.000 past7=0.0294 m4=ok m6=PASS m1b=60 zero=18/2024 zshare=0.0089
CELL baseline bank copy off 1v1 late k2=28/272 by2=0.1029 mean=4.353 med=4.000 past7=0.0735 m4=ok m6=PASS m1b=66 zero=20/2368 zshare=0.0084
CELL baseline bank copy off 2v2 early k2=196/272 by2=0.7206 mean=2.147 med=2.000 past7=0.0000 m4=ok m6=report m1b=68 zero=22/2336 zshare=0.0094
CELL baseline bank copy off 2v2 mid k2=188/272 by2=0.6912 mean=2.228 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=68 zero=22/2424 zshare=0.0091
CELL baseline bank copy off 2v2 late k2=158/272 by2=0.5809 mean=2.522 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=80 zero=26/2744 zshare=0.0095
CELL baseline bank copy oc_all_b 1v1 early k2=66/272 by2=0.2426 mean=3.463 med=3.000 past7=0.0221 m4=ok m6=report m1b=58 zero=18/1884 zshare=0.0096
CELL baseline bank copy oc_all_b 1v1 mid k2=56/272 by2=0.2059 mean=3.706 med=3.000 past7=0.0221 m4=ok m6=PASS m1b=60 zero=18/2016 zshare=0.0089
CELL baseline bank copy oc_all_b 1v1 late k2=28/272 by2=0.1029 mean=4.316 med=4.000 past7=0.0662 m4=ok m6=PASS m1b=68 zero=20/2348 zshare=0.0085
CELL baseline bank copy oc_all_b 2v2 early k2=196/272 by2=0.7206 mean=2.147 med=2.000 past7=0.0000 m4=ok m6=report m1b=68 zero=22/2336 zshare=0.0094
CELL baseline bank copy oc_all_b 2v2 mid k2=188/272 by2=0.6912 mean=2.228 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=68 zero=22/2424 zshare=0.0091
CELL baseline bank copy oc_all_b 2v2 late k2=158/272 by2=0.5809 mean=2.522 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=80 zero=26/2744 zshare=0.0095
CELL baseline bank copy oc_dur 1v1 early k2=66/272 by2=0.2426 mean=3.500 med=3.000 past7=0.0221 m4=ok m6=report m1b=60 zero=18/1904 zshare=0.0095
CELL baseline bank copy oc_dur 1v1 mid k2=56/272 by2=0.2059 mean=3.721 med=3.000 past7=0.0294 m4=ok m6=PASS m1b=60 zero=18/2024 zshare=0.0089
CELL baseline bank copy oc_dur 1v1 late k2=28/272 by2=0.1029 mean=4.353 med=4.000 past7=0.0735 m4=ok m6=PASS m1b=66 zero=20/2368 zshare=0.0084
CELL baseline bank copy oc_dur 2v2 early k2=196/272 by2=0.7206 mean=2.147 med=2.000 past7=0.0000 m4=ok m6=report m1b=68 zero=22/2336 zshare=0.0094
CELL baseline bank copy oc_dur 2v2 mid k2=188/272 by2=0.6912 mean=2.228 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=68 zero=22/2424 zshare=0.0091
CELL baseline bank copy oc_dur 2v2 late k2=158/272 by2=0.5809 mean=2.522 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=80 zero=26/2744 zshare=0.0095
CELL baseline bank copy oc_sj 1v1 early k2=66/272 by2=0.2426 mean=3.500 med=3.000 past7=0.0221 m4=ok m6=report m1b=60 zero=18/1904 zshare=0.0095
CELL baseline bank copy oc_sj 1v1 mid k2=56/272 by2=0.2059 mean=3.721 med=3.000 past7=0.0294 m4=ok m6=PASS m1b=60 zero=18/2024 zshare=0.0089
CELL baseline bank copy oc_sj 1v1 late k2=28/272 by2=0.1029 mean=4.353 med=4.000 past7=0.0735 m4=ok m6=PASS m1b=66 zero=20/2368 zshare=0.0084
CELL baseline bank copy oc_sj 2v2 early k2=196/272 by2=0.7206 mean=2.147 med=2.000 past7=0.0000 m4=ok m6=report m1b=68 zero=22/2336 zshare=0.0094
CELL baseline bank copy oc_sj 2v2 mid k2=188/272 by2=0.6912 mean=2.228 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=68 zero=22/2424 zshare=0.0091
CELL baseline bank copy oc_sj 2v2 late k2=158/272 by2=0.5809 mean=2.522 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=80 zero=26/2744 zshare=0.0095

FACT d25 oc_all_a ok=0 fails=3 effect=770 oc=770 casts=718 burn=100 drain=0 blocked=330 fizzle=0 dur=106 m1b=356 m1tax=0
FACT d25 oc_all_b ok=0 fails=3 effect=766 oc=766 casts=714 burn=100 drain=0 blocked=330 fizzle=0 dur=106 m1b=356 m1tax=0
FACT d25 oc_dur ok=0 fails=0 effect=738 oc=738 casts=686 burn=0 drain=0 blocked=330 fizzle=0 dur=106 m1b=356 m1tax=0
FACT d25 oc_dur4 ok=0 fails=0 effect=306 oc=306 casts=254 burn=0 drain=0 blocked=330 fizzle=0 dur=0 m1b=356 m1tax=0
FACT d25 oc_burn_dur ok=0 fails=0 effect=738 oc=738 casts=686 burn=100 drain=0 blocked=330 fizzle=0 dur=106 m1b=356 m1tax=0
FACT d25 oc_sj ok=0 fails=0 effect=738 oc=738 casts=686 burn=0 drain=0 blocked=330 fizzle=0 dur=106 m1b=356 m1tax=0
FACT d25 oc_dur_pen ok=0 fails=0 effect=740 oc=740 casts=688 burn=0 drain=0 blocked=330 fizzle=0 dur=116 m1b=356 m1tax=0
FACT d25 oc_sj_pen ok=0 fails=0 effect=740 oc=740 casts=688 burn=0 drain=0 blocked=330 fizzle=0 dur=116 m1b=356 m1tax=0

**PROPOSAL. Keep D-25 held, and leave D-26 N/A.** WP5 stays parked. The full upgrade, both Charged wordings, is the shape that shortens a gated fight: bank 1v1 late mean goes from 4.250 to 4.228 (turn-2 count stays 34, under the ceiling of 52). That is the shortening r38 named, arriving after turn 2, so it does not get a pass. Duration-only, the 4 AP duration cut, and Slowed+Jammed are identical to the decided-kit control on every gated cell. Burn-plus-duration is identical on those decided gated cells too. A regen tax on the duration rules lengthens fights; that is a nerf of a rule that was already safe, not a revival. Bot drain-now does not land on the decided kit: Double-Spend Guard has already spent the one allowed hostile point (330 blocked on the bank-copy counter, 0 overcharge fizzles). It is not a new M1b source while that guard is equipped. It would be the allowed point on a body with no guard.

Read of the mid rows. Greedy 1v1 copy, control k2=68, all-four wording B k2=68. Bank 2v2 copy mid, control k2=198 mean=2.191, all-four B k2=198 mean=2.191, duration k2=198 mean=2.191, Slowed+Jammed k2=198 mean=2.191. Ceiling 232.

## D-32 Fragile Shell

The five bodies are an innate list, not a stat cap and not a pool edit. Their raw bases are at or under 110. Package N already tapers those bases. The shell multiplies incoming damage after the usual attack/defense math and before the 10% floor, which is the v4 shell path. A hit that is already on the floor does not shrink further. The heal runs at end of turn after Kindled and Burn, because package N's end step burns first. D-01 says owner-scaled heals read Core HP. The original HP-03 sentence said max HP. Both anchors are in the table. Core equals max on C0 and C2, because those builds have no HP picks. Late is where they split.

Bodies under N (max / core):

FACT body blockwyrm raw=168 early=192/192 mid=209/209 late=249/239
FACT body deghoul raw=106 early=125/125 mid=136/136 late=163/157
FACT body forkrook raw=104 early=123/123 mid=133/133 late=160/154
FACT body keyper raw=102 early=120/120 mid=130/130 late=157/151
FACT body marrowhead raw=108 early=127/127 mid=138/138 late=165/159
FACT body rattlestake raw=110 early=129/129 mid=140/140 late=169/162
FACT body validape raw=156 early=179/179 mid=195/195 late=232/223

Arms, greedy copy, decided package: `shell_12c` is 12% and 4% of Core. `shell_12m` is 12% and 4% of full max. `shell_8c` is 8% and 2% of Core. `shell_6c` is 6% and 2% of Core. `shell_12mit` is 12% with no heal. `shell_4c` is the 4% Core heal with no mitigation.

The gate for a shell is the other direction from D-20. M6 fails only if turn-2 KOs rise. M4 fails if a cell stalls. The original acceptance test fails if late 2v2 median stays under 3. A revive has to hit that median without an M4 flag and without raising any gated turn-2 count.

CELL decided greedy copy off 1v1 early k2=80/272 by2=0.2941 mean=3.368 med=3.000 past7=0.0147 m4=ok m6=report m1b=70 zero=0/1832 zshare=0.0000
CELL decided greedy copy off 1v1 mid k2=68/272 by2=0.2500 mean=3.574 med=3.000 past7=0.0147 m4=ok m6=PASS m1b=70 zero=0/1944 zshare=0.0000
CELL decided greedy copy off 1v1 late k2=38/272 by2=0.1397 mean=4.154 med=4.000 past7=0.0368 m4=ok m6=PASS m1b=82 zero=0/2260 zshare=0.0000
CELL decided greedy copy off 2v2 early k2=208/272 by2=0.7647 mean=2.029 med=2.000 past7=0.0000 m4=ok m6=report m1b=84 zero=0/2208 zshare=0.0000
CELL decided greedy copy off 2v2 mid k2=198/272 by2=0.7279 mean=2.110 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=84 zero=0/2296 zshare=0.0000
CELL decided greedy copy off 2v2 late k2=162/272 by2=0.5956 mean=2.419 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=100 zero=0/2632 zshare=0.0000
CELL decided greedy copy shell_12c 1v1 early k2=70/272 by2=0.2574 mean=3.559 med=3.000 past7=0.0147 m4=ok m6=report m1b=72 zero=0/1936 zshare=0.0000
CELL decided greedy copy shell_12c 1v1 mid k2=62/272 by2=0.2279 mean=3.838 med=3.000 past7=0.0147 m4=ok m6=PASS m1b=80 zero=0/2084 zshare=0.0000
CELL decided greedy copy shell_12c 1v1 late k2=24/272 by2=0.0882 mean=4.515 med=4.000 past7=0.0809 m4=STALL m6=PASS m1b=86 zero=0/2448 zshare=0.0000
CELL decided greedy copy shell_12c 2v2 early k2=196/272 by2=0.7206 mean=2.096 med=2.000 past7=0.0000 m4=ok m6=report m1b=84 zero=0/2280 zshare=0.0000
CELL decided greedy copy shell_12c 2v2 mid k2=190/272 by2=0.6985 mean=2.169 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=88 zero=0/2360 zshare=0.0000
CELL decided greedy copy shell_12c 2v2 late k2=150/272 by2=0.5515 mean=2.581 med=2.000 past7=0.0074 m4=ok m6=PASS m1b=108 zero=0/2808 zshare=0.0000
CELL decided greedy copy shell_12m 1v1 early k2=70/272 by2=0.2574 mean=3.559 med=3.000 past7=0.0147 m4=ok m6=report m1b=72 zero=0/1936 zshare=0.0000
CELL decided greedy copy shell_12m 1v1 mid k2=62/272 by2=0.2279 mean=3.838 med=3.000 past7=0.0147 m4=ok m6=PASS m1b=80 zero=0/2084 zshare=0.0000
CELL decided greedy copy shell_12m 1v1 late k2=24/272 by2=0.0882 mean=4.515 med=4.000 past7=0.0809 m4=STALL m6=PASS m1b=86 zero=0/2448 zshare=0.0000
CELL decided greedy copy shell_12m 2v2 early k2=196/272 by2=0.7206 mean=2.096 med=2.000 past7=0.0000 m4=ok m6=report m1b=84 zero=0/2280 zshare=0.0000
CELL decided greedy copy shell_12m 2v2 mid k2=190/272 by2=0.6985 mean=2.169 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=88 zero=0/2360 zshare=0.0000
CELL decided greedy copy shell_12m 2v2 late k2=150/272 by2=0.5515 mean=2.581 med=2.000 past7=0.0074 m4=ok m6=PASS m1b=108 zero=0/2808 zshare=0.0000
CELL decided greedy copy shell_8c 1v1 early k2=74/272 by2=0.2721 mean=3.478 med=3.000 past7=0.0147 m4=ok m6=report m1b=72 zero=0/1892 zshare=0.0000
CELL decided greedy copy shell_8c 1v1 mid k2=62/272 by2=0.2279 mean=3.706 med=3.000 past7=0.0147 m4=ok m6=PASS m1b=72 zero=0/2016 zshare=0.0000
CELL decided greedy copy shell_8c 1v1 late k2=32/272 by2=0.1176 mean=4.360 med=4.000 past7=0.0588 m4=ok m6=PASS m1b=86 zero=0/2368 zshare=0.0000
CELL decided greedy copy shell_8c 2v2 early k2=202/272 by2=0.7426 mean=2.059 med=2.000 past7=0.0000 m4=ok m6=report m1b=84 zero=0/2240 zshare=0.0000
CELL decided greedy copy shell_8c 2v2 mid k2=194/272 by2=0.7132 mean=2.147 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=84 zero=0/2336 zshare=0.0000
CELL decided greedy copy shell_8c 2v2 late k2=152/272 by2=0.5588 mean=2.537 med=2.000 past7=0.0074 m4=ok m6=PASS m1b=108 zero=0/2760 zshare=0.0000
CELL decided greedy copy shell_6c 1v1 early k2=76/272 by2=0.2794 mean=3.441 med=3.000 past7=0.0147 m4=ok m6=report m1b=70 zero=0/1872 zshare=0.0000
CELL decided greedy copy shell_6c 1v1 mid k2=62/272 by2=0.2279 mean=3.684 med=3.000 past7=0.0147 m4=ok m6=PASS m1b=72 zero=0/2004 zshare=0.0000
CELL decided greedy copy shell_6c 1v1 late k2=32/272 by2=0.1176 mean=4.338 med=4.000 past7=0.0515 m4=ok m6=PASS m1b=86 zero=0/2356 zshare=0.0000
CELL decided greedy copy shell_6c 2v2 early k2=202/272 by2=0.7426 mean=2.051 med=2.000 past7=0.0000 m4=ok m6=report m1b=84 zero=0/2232 zshare=0.0000
CELL decided greedy copy shell_6c 2v2 mid k2=196/272 by2=0.7206 mean=2.140 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=84 zero=0/2328 zshare=0.0000
CELL decided greedy copy shell_6c 2v2 late k2=154/272 by2=0.5662 mean=2.515 med=2.000 past7=0.0074 m4=ok m6=PASS m1b=108 zero=0/2736 zshare=0.0000
CELL decided greedy copy shell_12mit 1v1 early k2=70/272 by2=0.2574 mean=3.478 med=3.000 past7=0.0147 m4=ok m6=report m1b=70 zero=0/1892 zshare=0.0000
CELL decided greedy copy shell_12mit 1v1 mid k2=62/272 by2=0.2279 mean=3.721 med=3.000 past7=0.0147 m4=ok m6=PASS m1b=74 zero=0/2024 zshare=0.0000
CELL decided greedy copy shell_12mit 1v1 late k2=30/272 by2=0.1103 mean=4.353 med=4.000 past7=0.0441 m4=ok m6=PASS m1b=86 zero=0/2364 zshare=0.0000
CELL decided greedy copy shell_12mit 2v2 early k2=200/272 by2=0.7353 mean=2.074 med=2.000 past7=0.0000 m4=ok m6=report m1b=84 zero=0/2256 zshare=0.0000
CELL decided greedy copy shell_12mit 2v2 mid k2=190/272 by2=0.6985 mean=2.169 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=88 zero=0/2360 zshare=0.0000
CELL decided greedy copy shell_12mit 2v2 late k2=150/272 by2=0.5515 mean=2.566 med=2.000 past7=0.0074 m4=ok m6=PASS m1b=108 zero=0/2792 zshare=0.0000
CELL decided greedy copy shell_4c 1v1 early k2=80/272 by2=0.2941 mean=3.426 med=3.000 past7=0.0147 m4=ok m6=report m1b=70 zero=0/1864 zshare=0.0000
CELL decided greedy copy shell_4c 1v1 mid k2=62/272 by2=0.2279 mean=3.654 med=3.000 past7=0.0147 m4=ok m6=PASS m1b=72 zero=0/1988 zshare=0.0000
CELL decided greedy copy shell_4c 1v1 late k2=36/272 by2=0.1324 mean=4.272 med=4.000 past7=0.0441 m4=ok m6=PASS m1b=84 zero=0/2320 zshare=0.0000
CELL decided greedy copy shell_4c 2v2 early k2=204/272 by2=0.7500 mean=2.044 med=2.000 past7=0.0000 m4=ok m6=report m1b=84 zero=0/2224 zshare=0.0000
CELL decided greedy copy shell_4c 2v2 mid k2=196/272 by2=0.7206 mean=2.118 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=84 zero=0/2304 zshare=0.0000
CELL decided greedy copy shell_4c 2v2 late k2=162/272 by2=0.5956 mean=2.441 med=2.000 past7=0.0074 m4=ok m6=PASS m1b=104 zero=0/2656 zshare=0.0000

Pool-only late row, so the candy kit is not what moved the median:

CELL baseline greedy copy off 1v1 early k2=72/272 by2=0.2647 mean=3.390 med=3.000 past7=0.0147 m4=ok m6=report m1b=70 zero=24/1844 zshare=0.0130
CELL baseline greedy copy off 1v1 mid k2=62/272 by2=0.2279 mean=3.596 med=3.000 past7=0.0147 m4=ok m6=PASS m1b=70 zero=24/1956 zshare=0.0123
CELL baseline greedy copy off 1v1 late k2=32/272 by2=0.1176 mean=4.169 med=4.000 past7=0.0368 m4=ok m6=PASS m1b=82 zero=26/2268 zshare=0.0115
CELL baseline greedy copy off 2v2 early k2=206/272 by2=0.7574 mean=2.037 med=2.000 past7=0.0000 m4=ok m6=report m1b=84 zero=20/2216 zshare=0.0090
CELL baseline greedy copy off 2v2 mid k2=196/272 by2=0.7206 mean=2.118 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=84 zero=20/2304 zshare=0.0087
CELL baseline greedy copy off 2v2 late k2=162/272 by2=0.5956 mean=2.434 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=100 zero=20/2648 zshare=0.0076
CELL baseline greedy copy shell_12c 1v1 early k2=66/272 by2=0.2426 mean=3.559 med=3.000 past7=0.0147 m4=ok m6=report m1b=72 zero=24/1936 zshare=0.0124
CELL baseline greedy copy shell_12c 1v1 mid k2=58/272 by2=0.2132 mean=3.846 med=3.000 past7=0.0147 m4=ok m6=PASS m1b=80 zero=24/2088 zshare=0.0115
CELL baseline greedy copy shell_12c 1v1 late k2=22/272 by2=0.0809 mean=4.544 med=4.000 past7=0.0809 m4=STALL m6=PASS m1b=86 zero=28/2464 zshare=0.0114
CELL baseline greedy copy shell_12c 2v2 early k2=192/272 by2=0.7059 mean=2.118 med=2.000 past7=0.0000 m4=ok m6=report m1b=84 zero=20/2304 zshare=0.0087
CELL baseline greedy copy shell_12c 2v2 mid k2=186/272 by2=0.6838 mean=2.191 med=2.000 past7=0.0000 m4=ok m6=PASS m1b=88 zero=20/2384 zshare=0.0084
CELL baseline greedy copy shell_12c 2v2 late k2=150/272 by2=0.5515 mean=2.596 med=2.000 past7=0.0074 m4=ok m6=PASS m1b=108 zero=26/2824 zshare=0.0092

FACT d32 shell_12c ok_len=0 hits_median=0 stall=1 fails=0 late_med=2.000 late_k2=150 late_by2=0.5515 past7=0.0074 shell_med=3.000 shell_n=42 heals=1674
FACT d32 shell_12m ok_len=0 hits_median=0 stall=1 fails=0 late_med=2.000 late_k2=150 late_by2=0.5515 past7=0.0074 shell_med=3.000 shell_n=42 heals=1674
FACT d32 shell_8c ok_len=1 hits_median=0 stall=0 fails=0 late_med=2.000 late_k2=152 late_by2=0.5588 past7=0.0074 shell_med=3.000 shell_n=42 heals=1534
FACT d32 shell_6c ok_len=1 hits_median=0 stall=0 fails=0 late_med=2.000 late_k2=154 late_by2=0.5662 past7=0.0074 shell_med=3.000 shell_n=42 heals=1508
FACT d32 shell_12mit ok_len=1 hits_median=0 stall=0 fails=0 late_med=2.000 late_k2=150 late_by2=0.5515 past7=0.0074 shell_med=3.000 shell_n=42 heals=0
FACT d32 shell_4c ok_len=1 hits_median=0 stall=0 fails=0 late_med=2.000 late_k2=162 late_by2=0.5956 past7=0.0074 shell_med=2.000 shell_n=42 heals=1440

**PROPOSAL. Keep D-32 held.** Package N already took the survivability job D-01 assigned it, and M5 already accepts the fast 2v2 cells that remain. The shell's own acceptance test is a roster late 2v2 median of 3. None of the arms reach that median. M4 trips on shell_12c 1v1 late past7=0.0809 med=4.000; shell_12m 1v1 late past7=0.0809 med=4.000. The fragile-side KO median does move (see `shell_med` on the FACT lines), which is the personal effect from the v4 note, and it is not the acceptance test. Do not put the shell in a learn pool. The five wild bodies are already on the 3+1+signature band, and a new passive in the pool would break that band or delete a move. Core versus full max does not change a KO count on this grid, so the D-01 heal anchor is not the lever that decides it.

Late 2v2 copy, control med=2.000 k2=162 past7=0.0000 shell-on-KO med=2.000 n=42. 12% Core shell med=2.000 k2=150 past7=0.0074 shell-on-KO med=3.000 n=42. M4 trips at past-7 0.08 or median over 7.

## Interactions

**Drain guards.** Double-Spend Guard is on every body in the decided package and on nobody in the pool-only package. It does not stop Drained's regen cut or Taxed's cost bump. It does stop a second hostile drain. Bot overcharge drain-now counts as that hostile drain. On a clean turn it is the one allowed point, so the queued slower move can still fizzle (M1b, D-33). On a turn where Tax, Fee, Leak, or Pressure already took the point, the overcharge drain is the blocked one. The `blocked` and `fizzle` counts on the D-25 FACT lines are that split. Keepalive and the zero-AP moves do not fire on a clean bank; they fire when a turn starts at 0. An overcharge drain that leaves 0 does not reopen the current selection into Lossless Spark. The spark is available next turn, which is the D-08 rule already measured in SR-WP8.

**0-AP moves.** Trickle Charge, Lossless Spark, Backtrace, and gated Crystal Focus are in the decided package. The control's zero-AP entry share is on the CELL counters indirectly through fight length. None of the D-20 gifts spend the partner down to 0. The Bot upgrade can. That is a reason the full overcharge rule is a denial tool wearing a heavy-move label, and Bot already has that job without it.

**Partner borrow.** SR-D16's lean is (r): borrow 1 from the active partner only to pay a move the post-regen, pre-drain bar could already pay. A clean 2 AP bar does not open a 3 AP heavy.

BORROW clean_ap=2 heavy=3 borrow=0 drained_ap=2 pre_drain=3 spare=1 borrow_after=1 gift_projects=0

Hammer Sync's gift is not that borrow. It is not visible at selection, and (r) must not treat it as projected AP. Stacking them does not open a turn-1 heavy on a clean bar: (r) refuses, and the gift lands only if the hammer actually resolves later in the turn. A same-turn reopen (`d20_reselect`) would be a second selection rule on top of (r). Do not ship both. The arm that passes is the no-reopen gift.

**Sparks.** On the bank policy the setup click is a 1 AP spark when the decided kit has one, and a pass when it does not. The pool-only tables are the pass version. Twin Tap and Quick Shot are typeless, so every body in the decided package can set up. That does not by itself fail M6: the control row is the same kit without the held rider. A rider that only looks neutral because the spark replaced a 2 AP chip is still visible as `bank_spark` versus `bank_pass` on the FACT lines. Core Drill stays the 10% Mined hit with chemistry skipped, so it does not overcharge.

**Low AP Burst.** The snapshot card is already the decided one: at turn start, at 2 AP or less after regen, gain 1 AP. It is in no learn pool (`AUDIT burst`). A partner gift lands during the turn, after that check. Next turn the extra AP can push the partner over the `APAtMost:2` gate so the passive does not fire. The gift and the passive are substitutes, not a stack, on the turn after a sync. This clock does not equip the passive on every body, because D-27 kept it Candy-only.

**Speed.** Reselect only changes a partner who has not acted, which is the slower partner (or the later slot on a tie). The engine-true gift ignores that order and sits in the bar for the next turn. Cover refuses the gift when Node advantage already aimed Pumped at the ally, so the fast Node mirror does not get both the end-of-turn point and an immediate point.

## Verdicts

VERDICT D-20 revive variant=d20_stack
VERDICT D-25 keep_held variant=none
VERDICT D-26 na
VERDICT D-32 keep_held variant=none

1. **PROPOSAL.** D-20: revive as `d20_stack`.
2. **PROPOSAL.** D-25: keep held. D-26 stays N/A.
3. **PROPOSAL.** D-32: keep held.

## Questions only Cronus can answer

1. D-20's passing arm is `d20_stack`, the engine-true gift with no selection reopen and no extra cost. The same-turn reopen does not change the KO clock. Is the banked point the partner effect you want, or is the live ×1.2 buffed-partner damage already the whole sync?
2. D-25 stays held and D-26 stays N/A. The full upgrade shortens the late 1v1 tail without moving turn-2 KOs, and the narrowed duration rules do not move the clock at all. Should WP5 be closed, or do you still want a heavy-only signature change whose payoff is not a faster KO?
3. D-32 stays held. N does not lift late 2v2 median to 3, and the shell arms that were tried do not hit that median without a stall or do not hit it at all. Is median 3 still the goal for 2v2, or is N's accepted 2v2 speed the end of this lever?
4. Partner borrow stays on SR-D16's (r) timing, separate from these three. Confirm a future Hammer Sync rider must not be treated as projected AP at selection.
5. Low AP Burst is already the decided +1 AP card in this snapshot and is in no pool. Confirm it stays Candy-only, so a partner gift is not also required to stack with it.

