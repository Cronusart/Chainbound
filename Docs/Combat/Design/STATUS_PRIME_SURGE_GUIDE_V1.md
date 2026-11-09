Superseded 2026-10-31: Signature is the only chemistry mode. The four pair overrides are removed. Legacy chemistry is gone. Prime and Surge stay off.
# Prime, Surge, and the status effects

A player's guide to the current Chainbound combat statuses, plus the harness-only Prime and Surge marks. Facts are from the local snapshot at HEAD `57312dce` (Effects v2 streamline) with the uncommitted work included. Numbers are from `status_prime_surge_v1_sim.py`. Proposals are marked **PROPOSAL**. Nothing here is a decision.

## (a) The short version

Each Chainling takes one action per turn. They start the turn with 2 AP, and AP they do not spend is saved, up to 10. A saved point does not give them a second swing that turn.

A damaging hit checks the type chart. Advantage deals ×1.2 and, on most of those 57 cells, also applies one reaction. A resist deals ×0.8 and applies nothing. Meme has no chemistry. Two Backlash cells still count as advantage and apply no status.

The fight players are in today is **Legacy**. **Signature** (one reaction per attacking type) is built and tested, and the flag is off. **Prime and Surge** are a second flag, also off. The saved combat config does not even store those two fields, so the game uses the code defaults: Legacy, and chain marks off.

Prime is a stamp of the attacker's type on the foe. Surge is what happens when a partner spends that stamp: the partner gains 1 AP. Neither word is a status. The status list does have **Surging** (your next hit deals 25% more) and **MemeSurge** (an old id with no card and no move).

## (b) Prime and Surge, in plain words

Picture a sticker of your type on the foe.

- An advantage hit puts your type sticker on them. If they already had a sticker, yours replaces it.
- The sticker stays for the rest of this turn and all of the next turn. At the end of that next turn it falls off. If they switch out, it falls off immediately.
- A partner can peel the sticker. The partner has to be a different Chainling, using a different type, and the hit cannot be a resist. The partner gets **+1 AP**, once per foe per turn.
- If that peeling hit is also advantage, a new sticker goes on, of the partner's type.
- You cannot peel your own sticker. In a 1v1 the sticker sits there and expires. Surge never happens.
- The +1 AP is saved. The partner still only acts once this turn. The point helps a move that costs more than they had. It is not a free second attack.

Under the hood the fields are `chainPrimeType`, `chainPrimeSourceId`, `chainPrimeTurn`, and `chainSurgeTurn` on the Chainling. `HasChainPrime` is true when the type is anything but None. `CanDetonateChainPrime` checks the four rules above. `ResolveChainMark` spends the sticker first, grants the AP, then writes a new sticker if the hit was advantage. `ExpireStaleChainPrime` runs at the end step, after status durations tick. The preview pill adds "SURGE +1 AP" only while `enableChainMarks` is on. The log line is "Surge! {name} spends {foe}'s {type} prime: +1 AP."

The test that pins this is `ChainMarks_OnlyADifferentAttackerOfADifferentTypeSurgesOncePerTurn`.

### What the sim says the payoff is worth

The standard hit in the sim is a 2 AP, one-hit melee move of power 45 (the median of 18 such moves), accuracy 95, no crit, no STAB. One of those hits is worth **42.22** HP at Cycle 2 and **42.07** HP at Cycle 5, on the median body. A banked AP is priced at half of that hit, because the move costs 2.

| What happened | Cycle 2, 2v2 | Cycle 5, 2v2 | 1v1 |
|---|---:|---:|---:|
| One Surge, then the sticker is gone | 21.11 | 21.03 | 0.00 |
| The pair keeps landing advantage hits for the whole window (4 Surges) | 84.43 | 84.13 | 0.00 |

All of that value is banked AP. The HP totals do not move. Four Surges in a row is a strong tempo tool if a team is built to keep it going. One Surge is half a hit sitting in the bank.

## (c) The statuses

There are three clocks. Learn these and the names get easier.

1. **Next move.** The effect waits for the next damaging move, then it is gone. If you never use it, it falls off at the end of the next turn. Tax, Discount, Surging, Staggered, Broadcast, Anchored, Splinter, and Damage Intercept work this way.
2. **End-step ticks.** Burn, regen, the +1 AP charge, Corroded, and HODLed. The number is how many end steps fire, including the end step of the turn it landed. Damage and AP from the last tick stay. A stat change on the tick that also expires is put on and taken off in the same breath, so the next hit never sees it.
3. **Turns.** For everything else, a duration of 1, or a target who has already moved this turn, skips the end step of the turn it landed. So "1 turn" on a foe who has not moved yet means the rest of this turn and the next turn.

Signature shortened several reactions from 2 turns to 1 at the same time as this hold rule. For Jammed, Slowed, Shattered, and Exposed, the hits that actually see the effect match the old longer number, as long as the reaction lands before that foe has moved.

Stat changes end when the status ends. Recharge keeps ticking on the bench. Other statuses pause on the bench. Kindled burns before the other end-step effects. Move, modifier, and passive ticks are meant to land before chemistry and status ticks.

A stage of +1 is ×1.5. A stage of −1 is ×2/3, so the foe takes 50% more from that stat or deals about two-thirds. A stage of +2 is ×2. A stage of −2 is ×1/2. That is why a defense arrow is often worth more than a burn.

### Reactions you get from a type advantage (Legacy, the live chart)

The cell picks the status. Reapplying usually refreshes the timer. Rugged's burn step goes up when it refreshes. Shattered's defense drop refreshes in Signature and does not stack. Cascade Failure counts to 3 instead of using a timer.

| Name | In one sentence | The numbers | Clock |
|---|---|---|---|
| Pumped | You gain 1 AP at the end step. | 3 ticks live. Signature is 1 tick, and Node gives it to your ally. | End step |
| Drained | You lose 1 AP at the end step. | 3 ticks live. If you already spent your AP, the loss hits 0 and does nothing. Signature cuts the next regen from 2 to 1, once. | End step live; next regen in Signature |
| Rugged | A burn that gets worse each end step. | Live: 1/16, then 2/16, then 3/16 of max HP. Signature: 6% twice; a second hit steps it to 12% and refreshes both ticks. | End step |
| Leaked | Acting hurts. | 10% max HP, and if one fighter on the side is Leaked, the partner pays it too when they act. | 3 turns |
| Jammed | Your hits miss more. | Accuracy −1. A 95% move lands about two times in three. | 2 turns live, 1 in Signature, same hits if they have not moved |
| Dusted | You are slow and easier to hit. | Speed −3 and evasion −3 for 2 turns. On a 95% move the evasion only fills the last 5% miss chance. The speed is the real effect. | 2 turns |
| Slowed | You move later. | Speed −2. | 2 turns live, 1 in Signature |
| Corroded | Your defense slips at the end step. | Defense −1 per tick, for 2 ticks. The second tick is undone before the next hit, so one round of hits sees −1. | End step |
| Shattered | A chip and a soft defense. | 8% of current HP now. It will not knock you out. Defense −1 after that. | 2-turn rider live; Signature refreshes a 1-turn rider and does not stack |
| Drip | You heal at the end step. | 6% max HP. 3 ticks live, 2 in Signature. | End step |
| Siphoned | You heal when you deal damage. | 25% of damage dealt, for 3 turns. | Turns |
| Firewall | The first projectile each turn is softer. | 30% off that one hit, for 2 turns. A melee hit ignores it. | 2 turns |
| Anchored | Your next hit stays on one foe. | A spread loses its second target. A move that was already single-target only loses the sticker. | Next move |
| Splinter | Your next hit changes shape. | Live: +15% if the move hits one foe. If the move already hits every foe, it deals 65% instead, which is a cut. Signature Focus: +15% to the foe you picked on a spread. A single-target move does not use Focus. | Next move |
| FOMO | You hit harder and you burn. | Attack +1, and 1/16 max HP to yourself each end step, 3 ticks. | End step |
| Cascade Failure | Three advantage hits pop a chunk. | The third hit deals 25% max HP, then the count resets. Switching out resets it. One stack alone deals 0. | Counter |
| Isolated | Your ally cannot help you. | No ally heal, AP gift, or stat raise. | 2 turns live; 1 on the Signature wall-break |
| Defueled | Wipe one bad reaction. | Instant. If nothing harmful is there, it does nothing. It does not always undo the stat the reaction already applied. That fix is already on the streamline audit list. | Instant |
| Exposed | You take extra damage from everyone. | +15%. Signature only (Glitched). Same body as Exploit Mark. They do not stack. | 1 turn |
| Taxed | Your next move costs 1 more AP. | Signature only (Gas). A 2 AP move costs 3, so with only 2 AP you skip it and hold the AP. Highest surcharge wins. | Next move |
| Discount | Your next move costs 1 less AP, down to 0. | Signature only (Compressed). You still act once, so you save 1 AP. Not on a recharge move. | Next move |

Backlash cells (2 of the 57) deal the ×1.2 and apply nothing, in both modes.

Signature, when the flag is on, ignores the per-cell list and uses one output per attacking type: Node charges an ally, Gas taxes, Block anchors, Encrypted jams, Burned burns, Frozen slows, Forked focuses, Mined charges itself, Staked regens, Compressed discounts, Bot cuts regen, Glitched exposes, Shard shatters. Any advantage into Forked anchors them. Gas or Burned into Staked isolates them. Mined into Block shatters. Glitched into Block adds a Cascade stack. Meme stays empty.

### Statuses a move or passive applies

These are not chemistry. One move or one passive is the usual source. Cronus's rule still holds: if a move is the only source, the card should read as that move's effect. The ids can stay.

| Name | In one sentence | The numbers | Who applies it | Clock |
|---|---|---|---|---|
| Yield | You gain 1 AP at the end step. | The move picks 1, 2, or 3 ticks. Rally Cry is 1, Refinery is 2, Yield Cycle is 3. | Those three moves | End step |
| Surging | Your next hit deals 25% more. | This is not Surge. | `risk_spike` | Next move |
| Staggered | Your next hit deals 10% less. | | `bug_fix`, and modifier 6.1-c | Next move |
| Broadcast | Your next damaging move hits every foe. | Worth a full extra hit in 2v2, and nothing in 1v1. | `broadcast` | Next move |
| Exploit Mark | Everyone hits you 15% harder. | 2 turns. Does not stack with Exposed. | `exploit_window` | Turns |
| Thread Lock | You gain no AP next turn. | It is queued so it lands before regen. It cannot be stacked right away. | `thread_lock` | Next turn start |
| Frozen Assets | You cannot switch next turn. | Queued the same way. | `lock_assets`, `partition_shot` | Next turn start |
| FUD | Attack, defense, and speed all drop 1. | | `verification_lock` | 2 turns |
| Bot Swarm | Attack and defense drop 1. | "1 turn" plus the hold rule covers this turn and the next if they have not moved, which is why it ties FUD on damage. FUD also slows them. | `bot_swarm` | 1 turn, held |
| HODLed | Defense climbs at each end step, then it all falls off. | +1 per tick. The last +1 is undone before the next hit. | `yield_spike` | 3 end steps |
| Immovable | Defense +2 while it lasts. | It does not stop a switch. The old comment that says it does is stale. | `immovable_stance` | 2 turns, and it is up before the foe moves |
| Sear Field | Attack −1. | | `sear_field` | 2 turns |
| Burned Tokens | Attack slips at the end step. | −1 per tick, with the same "last tick vanishes" hole. If they are also Kindled, that burn heals the one who applied this. | `deflation_mark` | End step, 2 ticks |
| Gas Spike | Attack +2 and defense −2. | You hit twice as hard and take twice as much. Into two attackers that trade is a large loss. | `fuel_surge` | 2 turns |
| Shard Partition | Speed +1. | | `shard_partition` | 2 turns |
| 51% Attacked | Speed −1. | The summary text still says accuracy. The payload is speed only. | `majority_pressure` | 2 turns |
| Glitched Mind | You may act at random. | 50% chance. The score below assumes that action deals no damage. A real mis-act can still be a hit, so this is the ceiling. | `crash_routine` | 2 turns |
| MEV Extracted | Live: lose 1 AP at each of 2 end steps. You do not gain it. | Same empty-pool hole as Drained. Signature: regen is +1 instead of +2 for 2 turns. | `mev_extract` | 2 turns |
| Encrypted Seal | Debuff statuses fail. Stat drops still land. | | `proof_shield` | 1 turn, held through the next turn |
| Cipher Lock | No new buffs and no stat raises. | Falls off if you switch out. | `cipher_shot` | 2 turns |
| Kindled | A short burn. | 6% max HP once, at the next end step, before the other statuses. | the kindling passive | 1 end step |
| Damage Intercept | You take the next single-target hit aimed at a partner. | On two equal bodies the team's HP does not change. It matters when one of you is about to fall, or one of you is tougher. | `damage_intercept` (applied in code, not the status column) | Next hit |
| Recharging | That move is on a timer. | Keeps counting on the bench. | the move that spent the recharge | Timer |

### Names that are not in a real fight

Seven ids are in the enum and nowhere else. No row, no asset, no move: **Reinforced, DustStorm, BridgedOut, ForkedChain, CompressedData, MemeSurge, NodeRelay.**

These have a row and nothing that applies them anymore: Amplified (the next hit would deal double), Rekt (25% chance to lose the action), Offline (sleep, and a hit wakes you), Overleveraged, Unsealed, Relay, and the old chemistry ids Overclocked, Bridged, Firewalled, Halted, Crashed, Evasive, Narrowcast, Liquidity Pump, Type Coating, and Hyped Type Coating. Backlash is the retired cell described above.

The long status catalog has 61 entries. A shorter catalog next to it has 51. That duplicate is already on the streamline audit list. This round does not reopen it.

## (d) How to simplify

**PROPOSAL.** Three player rules, and no new status names.

1. **Next move, end-step ticks, or a turn.** Say which one on the chip. Do not say "2T" for both a burn and a slow.
2. **A stage is an arrow, not a second name.** Immovable, FUD, Bot Swarm, Sear Field, Gas Spike, HODLed, Shard Partition, Burned Tokens, and 51% Attacked are one move's stat change. The streamline audit already owns the card-text pass for those lines. This round does not edit those descriptions again.
3. **Do not teach Prime as a word until the chip stops using PRIMED for Surging.** Players already see PRIMED for "next hit +25%". A second PRIMED that means "a type sticker worth 1 AP" will get mixed up with it.

Two clocks disagree with the number we print:

- Corroded's second defense drop, HODLed's third defense rise, and Burned Tokens' last attack drop are applied and removed in the same end step. The hit after that never sees them.
- Legacy Drained and live MEV take 1 AP at the end step. A fighter who spent their 2 AP is sitting on 0, so the drain does nothing. Signature's regen cut is the version that actually skips a 2 AP move.

Gas Spike is the outlier the other way. Attack +2 and defense −2, into two attackers, is a large self-inflicted loss on the median body. The card should say the trade in stat words. Do not invent a new status for it.

## (e) How it should look

What exists today is text chips, not a sheet of status icons. The HUD loads two white glyphs, an arrow and a shield, and tints them. This snapshot has no PNG bytes for those paths. Chips cap at 5, then "+N". A stat bundle (FUD, the slows, the defense buffs, Shattered's defense half, and the rest of that list) draws as an arrow, not as a word. Next-move chips omit the turn count. The chain-mark chip, if the flag is on, is the words `PRIMED FROZEN` in the AP blue, which is a third use of "primed."

Colors already chosen: shield `#6FE3FF`, your next-move `#FFC24A`, their next-move `#FF6B5E`, stat up `#6FA8FF`, stat down `#FF9A3C`, ailment `#FF5A5A`, boon `#5BE38C`, gate `#F2D25C`, AP `#7FB2FF`.

**PROPOSAL.** Keep that palette. Change the shapes so a player can tell the clocks apart without reading.

| Moment | What the player sees |
|---|---|
| A stage lands | The arrow pops on the HP bar, blue up or orange down, with the stage number. If a timer owns the whole stage, a small turn number sits on it. No extra word. |
| A burn, regen, or AP tick | A flame, a plus, or an AP pip with a tick count, not a "T". The count drops at the end step. On the last tick the pip flashes and the floating number shows the HP or the AP. |
| A next-move effect | A charged badge on the fighter who will spend it. Amber if it helps them, red if it hurts them. The text is the result: `NEXT +25%`, `NEXT −10%`, `NEXT +1 AP`, `NEXT −1 AP`, `BOTH FOES`, `ONE FOE`. When the move goes off, the badge cracks and the float repeats the result. |
| A gate | A gold lock or seal on the bar: `NO BUFFS`, `NO DEBUFFS`, `NO AP`, `NO SWITCH`. It does not look like a stat arrow. |
| Firewall | The shield glyph, `30%`, and `1H` refilled at the start of the turn. It is already close to this. |
| The type sticker (only if the flag is ever on) | The attacker's type icon, small, on the foe's bar, with a ring that empties next turn. Do not write PRIMED. When a partner spends it, a burst on the partner says `+1 AP` in the AP blue, and the log uses the same words. The cause and the AP have to be the same color. |
| About to fall off | The turn or tick number is 1, and the chip pulses once at the start of that turn. |
| Tooltip and log | The tooltip is the one-line rule the formatter already has (`GetPlainRule`). The log uses the same words as the float, so a player can match them. |

The apply moment is one float, in the category color. Do not also pop the internal id.

## (f) How strong they are

The sim puts the same median fighter on both sides. Median of 18 species with HP: base HP 124, melee attack 56, melee defense 53, speed 55. Stars do not multiply stats. Cycle 2 (mid) adds 2 to each non-HP stat and 5% HP per Cycle, so the body is HP 136, attack 58, defense 55. Cycle 5 (late) is HP 155, attack 61, defense 58. No IVs, no stat picks. Each fighter acts once per turn with the power-45 melee hit. The window is the turn the effect lands, plus three more turns. Damage is not thrown away when someone would have fainted, so a burn still counts. Leftover AP is worth half a hit.

Stage effects barely change from Cycle 2 to Cycle 5, because attack and defense both gain 1 per Cycle. Burns and heals grow with HP.

The tier is the **live** number at Cycle 5 in a 2v2, except Taxed, Discount, and Exposed, which exist only in Signature, and except One Surge and Kept Surge, which exist only with the chain-mark flag. A tier step is one standard hit (about 42 HP): S is at least one hit, A is at least half, B is at least a fifth, C is at least a twentieth, D is under that. Gas Spike is D because it is a loss for the user.

| Tier | Effect | Cycle 2 | Cycle 5 | Read it as |
|---|---|---:|---:|---|
| S | Immovable | 125.04 | 124.69 | Defense +2. Incoming hits are cut in half for the whole window. |
| S | FUD | 94.64 | 94.32 | Attack, defense, and speed −1. |
| S | Bot Swarm | 94.64 | 94.32 | Attack and defense −1. Ties FUD because the hold rule covers the same hits. |
| S | Leaked | 78.00 | 90.00 | Both foes pay 10% when they act. |
| S | Shattered | 75.73 | 77.64 | 8% chip plus defense −1. Much bigger in 2v2 because both attackers enjoy the soft defense. |
| S | HODLed | 69.17 | 69.29 | Defense climbs, then falls off. |
| S | Pumped | 63.32 | 63.10 | Three banked AP. Not three extra attacks. |
| S | Yield | 63.32 | 63.10 | Same, for the 3-tick move. A 1-tick Yield is one banked AP, about 21. |
| S | Rugged | 50.00 | 57.00 | The worsening 1/16 burn. Signature burn is 18.00 at Cycle 5. |
| S | Corroded | 43.82 | 43.76 | One round of defense −1. The second tick does not land on a hit. |
| S | Glitched Mind | 42.22 | 42.07 | Ceiling. Assumes the mis-act deals no damage. |
| S | Thread Lock | 42.22 | 42.07 | One missed turn of AP, so one missed 2 AP attack. |
| S | Broadcast | 42.22 | 42.07 | The extra foe in 2v2. In 1v1 this is 0. |
| A | Firewall | 38.48 | 38.30 | Against projectiles. Against melee this is 0. |
| A | Siphoned | 30.00 | 30.00 | A quarter of damage dealt, healed. |
| A | Sear Field | 28.92 | 28.68 | Attack −1. |
| A | Jammed | 28.14 | 28.04 | Accuracy −1 on a 95% move. |
| A | Drip | 24.00 | 27.00 | Three heals of 6%. Signature is two heals, 18.00 at Cycle 5. |
| A | Taxed | 21.11 | 21.03 | Skips one 2 AP attack and is left holding AP. Signature only. |
| A | Discount | 21.11 | 21.03 | Saves 1 AP. Does not grant a second attack. Signature only. |
| B | Anchored | 20.84 | 20.78 | Denies one splash from a power-22 spread. On a single-target move this is 0. |
| B | Exposed | 19.06 | 19.15 | +15% taken. Signature only. Three hits see it in 2v2. |
| B | Exploit Mark | 19.06 | 19.15 | Same body, live, from a move. |
| B | Burned Tokens | 14.46 | 14.34 | The attack drops that actually land. |
| B | FOMO | 17.92 | 13.97 | The attack buff, minus the self burn. The burn grows with HP, so late is worse. |
| B | Cascade Failure | 11.33 | 12.67 | One third of the 25% pop. You only get the pop on the third stack. |
| B | Surging | 10.63 | 10.63 | +25% on one hit. |
| B | Kindled | 8.00 | 9.00 | One 6% burn. |
| C | Dusted | 6.67 | 6.64 | Only the miss chance a 95% move still had. The speed −3 is not in this number. |
| C | Splinter | 6.35 | 6.38 | +15% on the next single-target hit. Signature Focus on that same hit is 0. |
| C | Staggered | 4.30 | 4.25 | −10% on one hit. |
| D | Drained | 0.00 | 0.00 | Live drain hits an empty AP pool. Signature scores 21.03. |
| D | Slowed | 0.00 | 0.00 | Speed only. In a race that is about to end, moving first is worth up to one hit. |
| D | MEV Extracted | 0.00 | 0.00 | Same empty-pool hole. Signature scores 42.07. |
| D | Shard Partition | 0.00 | 0.00 | Speed +1. Tempo, not damage. |
| D | 51% Attacked | 0.00 | 0.00 | Speed −1. The accuracy line in the summary is not in the payload. |
| D | Gas Spike | -175.99 | -166.37 | The user takes the doubled hits from both foes. |

Also 0 in this fight, for a reason that is not "the effect is fake": Isolated (nobody tried to help), Encrypted Seal and Cipher Lock (the foe only attacked), Frozen Assets (nobody tried to switch), Damage Intercept (equal bodies, the hit changed seats), Defueled (nothing to clean), Offline (a faster foe hits first and the sleep wakes). Amplified would be about one extra hit, and nothing in the game applies it.

Outliers: Immovable and the defense drops are stronger than the named burns. Gas Spike is the trap. Legacy Drained is the effect whose name promises something the empty-pool case does not do. Leaked is quietly a team tax.

## (g) What to do, in order

These sit beside the streamline audit and the burst-ceiling list. They do not edit the splinter cut, the status catalogs, Defueled's stage revert, the AI scores, the `mev_extract` card, the damage formula, Kindled's percent, or species HP.

| # | PROPOSAL | Impact | Effort | Where | Test |
|---|---|---|---|---|---|
| 1 | The next-hit badges say the result, not PRIMED. `NEXT +25%`, `NEXT x2`, `NEXT −10%`. | Players stop reading Surging as Prime. | S | `CombatEffectChipFormatter.cs` `AddPrimedChips` | `NextHitChip_DoesNotSayPrimed` asserts Surging's chip text is `NEXT +25%`. |
| 2 | If the chain-mark flag is ever shown, the sticker says `MARKED {TYPE}` and the pill says `+1 AP`. Leave `enableChainMarks` false. | The harness cannot collide with the live badge. | S | Same file, the `HasChainPrime` chip and `FormatPreviewPill`. After item 1. | `ChainMarkChip_SaysMarked` asserts the chip text starts with `MARKED` and the pill does not contain `SURGE`. |
| 3 | The Signature Drained chip says `REGEN 1`, not `REGEN +1`. | A debuff stops looking like a buff. | S | `TryGetKeyword` in the same file. After item 1. | `SignatureDrainedChip_HasNoPlus` asserts the word does not contain `+`. |
| 4 | End-step effects show `2 TICKS`. Turn effects show `2T`. | The two clocks stop sharing a letter. | S | `CombatEffectChip.Label` and `FormatPreviewPill`. | `BurnPreview_SaysTicks` asserts a Signature Rugged preview contains `TICKS` and a Slowed preview contains `T`. |
| 5 | A stat tick that expires in the same end step still affects the next round of hits, or the printed tick count drops the wasted one. | Corroded, HODLed, and Burned Tokens match what the player was promised. | M | `StatusProcessor.ProcessEndOfTurn`, the stage apply and the expiry revert. Not the Shattered order, and not the splinter branch. | `Corroded_SecondTick_LowersTheNextHit` asserts defense is still −2 on the action after the second tick, or the chosen shorter count is what the chip shows. |
| 6 | When live Drained or MEV drains 0 because AP is already 0, the log says so. | Players see the fizzle instead of trusting the name. | S | The end-step AP block in `StatusProcessor`. After item 5. | `LegacyDrained_OnEmptyAp_LogsNoApLeft` asserts a log line and that AP stays 0. |
| 7 | Teach Immovable as defense +2. Do not teach a swap lock. The resolver never checks it. | The card stops promising a wall the code does not have. The audit's suggested line that says switches fail should be dropped. | S | A test only, plus the stale comment on `StatusId.Immovable`. Do not edit `immovable_stance`'s description in the same patch as audit item 11. | `Immovable_AllowsAVoluntarySwap` asserts a swap still resolves. |
| 8 | The 51% Attacked summary matches the payload: speed −1, no accuracy. | The manifest text stops claiming a miss chance the move does not have. | S | `StatusDef_FiftyOnePercentAttacked.asset` `effectSummary`, and the matching `Statuses.csv` row. This is summary text, not the move description audit item 11 owns. | `FiftyOne_StageIsSpeedOnly` asserts one stage, speed, −1, and that the summary does not contain "accuracy". |

Order: 1, then 2 and 3 and 4 in the same formatter file. 5, then 6 in `StatusProcessor`. 7 and 8 can land any time. None of them flip `chemistryOutputMode` or `enableChainMarks`.

## (h) Questions only Cronus can answer

| # | Question | Default if you skip it | What it blocks |
|---|---|---|---|
| Q1 | Do Prime and Surge stay harness-only? | Yes. Leave the flag off. | Item 2's art, and any build that turns the flag on. |
| Q2 | Is +1 AP still the Surge payoff, knowing it does not grant a second action? | Yes. A bigger payoff would push the early-KO rate the old gate was watching. | Whether the harness payoff changes at all. |
| Q3 | Does "1 turn" mean "the rest of this turn and the next" when it lands before they move? | Yes. That is the hold rule. Say that sentence on the chip. | Item 4's copy. |
| Q4 | Should Corroded's last tick actually soften the next hit? | Yes. A tick you show should change a hit. | Item 5. |
| Q5 | Is Immovable only defense +2? | Yes. That is what the asset does. | Item 7, and any later swap-lock work. Do not add a new status for it. |
| Q6 | Is 51% Attacked speed only? | Yes. Fix the summary. Do not add accuracy back. | Item 8. |
| Q7 | Do we leave live Drained as a no-op on an empty AP pool until Signature is the default? | Yes. Log the fizzle. Do not change the body in the same patch as the flag flip's card rewrite. | Item 6, versus a real regen-cut change in Legacy. |
| Q8 | Does Gas Spike stay a move that hurts its user in a 2v2? | Yes. Say the trade on the card. Do not retune the stages in this pass. | A power change, which this round is not asking for. |

## Appendix: how the score was built

Cycle flats come from `ProgressionConfig_Default`: +1 stat per Cycle, +5% max HP per Cycle, no percent on the other stats, no picks. The damage line is `floor((power × attack/defense × roll + 1))` with the roll uniform on [0.85, 1.0), averaged over 32 bins. Stage math is `(2 + stage) / 2` when the stage is positive, and `2 / (2 + |stage|)` when it is negative. The fight does not roll crits and does not apply STAB.

One Surge's value is entirely the banked AP. Kept Surge is the same rule firing once per foe per turn while both partners keep advantage.

Signature rows that move the Cycle 5 2v2 number: Pumped 63.10 down to 21.03, Rugged 57.00 down to 18.00, Drip 27.00 down to 18.00, Drained 0.00 up to 21.03, MEV Extracted 0.00 up to 42.07, Splinter 6.38 down to 0.00 on a single-target hit. Jammed and Shattered stay on the live number, because the shorter Signature duration is held through the grant turn.

## Check

`python3 status_prime_surge_v1_check.py <snapshot> STATUS_PRIME_SURGE_GUIDE_V1.md status_prime_surge_v1_sim.json`

Tally: 108 PASS / 0 FAIL / 108 claims

Claim ids: [C-NO-STATUS-PRIME] [C-SURGING-ID] [C-MEMESURGE-ID] [C-PRIME-FIELDS] [C-SURGE-TURN] [C-HAS-PRIME] [C-PRIME-LIFETIME] [C-FLAG-DEFAULT] [C-MODE-DEFAULT] [C-RESET-FLAGS] [C-ASSET-OMITS-FLAGS] [C-STAB-OFF] [C-AP-PER-TURN] [C-DETONATE-RULES] [C-SURGE-THEN-STAMP] [C-SWAP-CLEARS] [C-ONE-ACTION] [C-LEAK-SIDE] [C-PREVIEW-SURGE] [C-BACKLASH-RETIRED] [C-SIGNATURE-TABLE] [C-MEME-NO-CHEM] [C-FORKED-ANCHOR] [C-WALL-GAS] [C-MODE-ENUM] [C-CLOCK-HOLD] [C-REGEN-CUT] [C-KINDLED-FIRST] [C-BURN-TIERS] [C-PRIME-EXPIRES-EOT] [C-REGEN-MATH] [C-THREADLOCK-BEFORE-REGEN] [C-THREADLOCK-BLOCKS-GAIN] [C-CHIP-PRIMED-WORD] [C-CHIP-SURGING] [C-CHIP-SURGE-PILL] [C-TONE-AMBER] [C-TONE-RED] [C-TONE-AP] [C-DRAINED-PLUS] [C-GLYPHS] [C-GLYPH-PNG-ABSENT] [C-ORPHAN-SEVEN] [C-ENUM-COUNT] [C-FIFTYONE-SUMMARY] [C-FIFTYONE-SPEED-ONLY] [C-IMMOVABLE-DEF] [C-IMMOVABLE-NO-SWAP-CHECK] [C-CONST-ADV] [C-CONST-RES] [C-CONST-ROLL] [C-CONST-BURN1] [C-CONST-BURN2] [C-CONST-SHATTER] [C-CONST-SPLINTER] [C-CONST-FOCUS] [C-STAGE-MULT] [C-STAGE-MULT-NEG] [C-CYCLE-HP] [C-CYCLE-FLAT] [C-CYCLE-STAT-PCT] [C-SCALE-ONE] [C-MATRIX-57] [C-BACKLASH-CELLS] [C-TEST-CHAIN] [C-HARNESS-TOOLTIP] [C-CATALOG-61] [C-CATALOG-51] [C-NO-GAMETHEORY] [C-SIM-TABLE] [C-GUIDE-TAGS]
