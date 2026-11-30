# Signature live, no overrides

Three things are already decided. Signature is the only chemistry mode. The four pair overrides come out, so one attacking type applies one reaction. Legacy chemistry is removed, including the mode switch. This file measures that world and hands an implementer the edit list. Follow-ups below are marked **PROPOSAL**. Prime and Surge stay off.

Source of truth: the snapshot `chainbound_combat_snapshot_slim_20261031_1223` (local tree, 2026-10-31 ~12:23 CDT), unzipped to a scratch directory. The repo checkout was not used. `signature_live_v1_check.py` re-reads the snapshot for every current-code claim. `signature_live_v1_sim.py` is the v3 fight model with a third column, and it wrote every fight number. The opening-button census matches the v3 list with an empty drift list, and the damage check is 48 / 58 / 66 bare, advantage, and Exposed, with Shattered defense 34 and that hit at 88.

Check tally: **63 PASS / 0 FAIL / 63 checked.**

## (a) Headline

Advantage is still the 57-cell chart, ×1.2, and the reverse of a cell with no cell of its own is still ×0.8. STAB stays off. Meme still has no cells. After the overrides go, each of the thirteen typed attackers applies one status on every advantage that is not a Backlash cell.

Node charges the ally, or itself when no ally is alive. Gas taxes the next move. Block anchors, and that includes Block into Forked, because Anchored is Block's own signature. Encrypted jams. Burned burns for two ticks. Frozen slows. Forked focuses: the +15% lands on the picked foe only when the spread has two targets. Mined charges itself. Staked regens for two ticks. Compressed discounts the next move. Bot cuts the next regen from +2 to +1. Glitched exposes. Shard shatters on the same hit. The two Backlash cells, Burned into Bot and Bot into Mined, still deal ×1.2 and apply nothing. [C-SIG-BODIES PASS] [C-BACKLASH-N PASS] [C-MATRIX-N PASS]

On the real species, one action, roll 0.925, no crit, full learn pools, typeless moves still inheriting the attacker's type: mid 1v1 median first KO is turn 3, and 40.4% of pairs are done by turn 2. Legacy and Signature-with-overrides print the same two figures. Mid 2v2 median is 2 in all three columns. By turn 2 is 92.6% on Legacy and 91.9% after the overrides come off. The median does not move. Fights were already ending in one or two turns, and this decision leaves that median where it is.

The risk that shows up in the fights is Block. Mid 1v1 Block is 87.5% on Legacy, 87.5% with the overrides still in, and 100.0% once they are gone. Late 1v1 is the same shutout under the decision. The equal-stat chart, one power-46 hit on one body, leaves Block at 58.3% in all three columns, so the shutout is the kit around the lost Mined-into-Block shatter, not a new arrow. Forked's mid 1v1 rate is 31.2% today, 25.0% with Signature and the overrides, and 25.0% after the overrides go. Staked is 31.2%, 31.2%, and 28.1%.

Two smaller risks sit in the same change. The live Drained chip says "DRAINED · REGEN +1", which reads as a boon next to real regen. And the CPU only reads the chemistry preview when the mode is Signature; deleting the mode without always turning that preview on would leave the playtest chemistry-blind. [C-DRAINED-WORD PASS] [C-AI-MODE-GATE PASS]

## (b) What each advantage applies

The asset labels 19 distinct statuses across the 57 cells, counting Backlash. Legacy applies 18 of them. Backlash is the one label that applies nothing. Signature with the four overrides still in the engine applies 14 distinct statuses, and it also overwrites the two Backlash cells with the attacker's signature. The decision applies 12. [C-LEGACY-SUM PASS] [C-DISTINCT-LEGACY PASS] [C-DISTINCT-SIG PASS] [C-DISTINCT-PURE PASS] [C-SIG-OVERWRITES-BACKLASH PASS]

| Chart | Distinct statuses applied | Which |
| --- | ---: | --- |
| Legacy (today) | 18 | Anchored, CascadeFailure, Corroded, Defueled, Drained, Drip, Dusted, FOMO, Firewall, Isolated, Jammed, Leaked, Pumped, Rugged, Shattered, Siphoned, Slowed, Splinter |
| Signature with overrides | 14 | Anchored, CascadeFailure, Discount, Drained, Drip, Exposed, Isolated, Jammed, Pumped, Rugged, Shattered, Slowed, Splinter, Taxed |
| Signature, overrides removed | 12 | Anchored, Discount, Drained, Drip, Exposed, Jammed, Pumped, Rugged, Shattered, Slowed, Splinter, Taxed |

Legacy cell labels, 57 cells. [C-LEGACY-SUM PASS]

| Output | Cells |
| --- | ---: |
| Jammed | 8 |
| Anchored | 6 |
| Drained | 5 |
| Rugged | 5 |
| Dusted | 4 |
| Pumped | 4 |
| Shattered | 4 |
| Corroded | 3 |
| Defueled | 3 |
| BacklashType | 2 |
| FOMO | 2 |
| Isolated | 2 |
| Leaked | 2 |
| Splinter | 2 |
| CascadeFailure | 1 |
| Drip | 1 |
| Firewall | 1 |
| Siphoned | 1 |
| Slowed | 1 |

One output per attacking type after the decision. Recipient is who receives it. Block into Forked stays Anchored because that is Block's signature. [C-ONE-OUTPUT PASS]

| Type | Cells | After | Recipient | Duration |
| --- | ---: | --- | --- | ---: |
| Node | 4 | Pumped | AttackerAlly | 1 |
| Gas | 4 | Taxed | Defender | 1 |
| Block | 3 | Anchored | Defender | 1 |
| Encrypted | 4 | Jammed | Defender | 1 |
| Burned | 7 | Rugged | Defender | 2 |
| Frozen | 5 | Slowed | Defender | 1 |
| Forked | 4 | Splinter | Attacker | 1 |
| Mined | 5 | Pumped | Attacker | 1 |
| Staked | 3 | Drip | Attacker | 2 |
| Compressed | 3 | Discount | Attacker | 1 |
| Bot | 5 | Drained | Defender | 1 |
| Glitched | 4 | Exposed | Defender | 1 |
| Shard | 6 | Shattered | Defender | 1 |
| Meme | 0 | none | — | — |

The eight former override cells, and the two Backlash cells. "Signature + overrides" is what the engine does today if the flag is on. "After" is the decision.

| Cell | Legacy asset | Legacy applies | Signature + overrides | After |
| --- | --- | --- | --- | --- |
| Node → Forked (forked-override) | Anchored | Anchored | Anchored | Pumped |
| Gas → Staked (wall-override) | Isolated | Isolated | Isolated | Taxed |
| Block → Forked (forked-override) | Anchored | Anchored | Anchored | Anchored |
| Burned → Staked (wall-override) | Isolated | Isolated | Isolated | Rugged |
| Burned → Bot (backlash) | BacklashType | nothing | Rugged | nothing |
| Mined → Block (wall-override) | Shattered | Shattered | Shattered | Pumped |
| Staked → Forked (forked-override) | Anchored | Anchored | Anchored | Drip |
| Bot → Mined (backlash) | BacklashType | nothing | Drained | nothing |
| Glitched → Block (wall-override) | CascadeFailure | CascadeFailure | CascadeFailure | Exposed |
| Shard → Forked (forked-override) | Anchored | Anchored | Anchored | Shattered |

All 57 cells. "nothing" in the After column is a Backlash cell.

| Cell | Legacy applies | Signature + overrides | After |
| --- | --- | --- | --- |
| Node → Frozen | Defueled | Pumped | Pumped |
| Node → Forked | Anchored | Anchored | Pumped |
| Node → Mined | Pumped | Pumped | Pumped |
| Node → Compressed | Dusted | Pumped | Pumped |
| Gas → Node | Jammed | Taxed | Taxed |
| Gas → Block | Pumped | Taxed | Taxed |
| Gas → Staked | Isolated | Isolated | Taxed |
| Gas → Bot | Drained | Taxed | Taxed |
| Block → Burned | Firewall | Anchored | Anchored |
| Block → Forked | Anchored | Anchored | Anchored |
| Block → Shard | Anchored | Anchored | Anchored |
| Encrypted → Gas | Drained | Jammed | Jammed |
| Encrypted → Burned | Defueled | Jammed | Jammed |
| Encrypted → Frozen | Jammed | Jammed | Jammed |
| Encrypted → Bot | Jammed | Jammed | Jammed |
| Burned → Gas | Rugged | Rugged | Rugged |
| Burned → Frozen | Rugged | Rugged | Rugged |
| Burned → Mined | Rugged | Rugged | Rugged |
| Burned → Staked | Isolated | Isolated | Rugged |
| Burned → Compressed | Rugged | Rugged | Rugged |
| Burned → Bot | nothing | Rugged | nothing |
| Burned → Shard | Rugged | Rugged | Rugged |
| Frozen → Gas | Jammed | Slowed | Slowed |
| Frozen → Staked | Slowed | Slowed | Slowed |
| Frozen → Bot | Jammed | Slowed | Slowed |
| Frozen → Glitched | Jammed | Slowed | Slowed |
| Frozen → Shard | Anchored | Slowed | Slowed |
| Forked → Burned | Defueled | Splinter | Splinter |
| Forked → Mined | Splinter | Splinter | Splinter |
| Forked → Bot | Splinter | Splinter | Splinter |
| Forked → Glitched | Leaked | Splinter | Splinter |
| Mined → Gas | Pumped | Pumped | Pumped |
| Mined → Block | Shattered | Shattered | Pumped |
| Mined → Encrypted | FOMO | Pumped | Pumped |
| Mined → Frozen | Dusted | Pumped | Pumped |
| Mined → Staked | FOMO | Pumped | Pumped |
| Staked → Forked | Anchored | Anchored | Drip |
| Staked → Compressed | Drip | Drip | Drip |
| Staked → Shard | Siphoned | Drip | Drip |
| Compressed → Block | Dusted | Discount | Discount |
| Compressed → Encrypted | Pumped | Discount | Discount |
| Compressed → Frozen | Jammed | Discount | Discount |
| Bot → Node | Drained | Drained | Drained |
| Bot → Block | Drained | Drained | Drained |
| Bot → Mined | nothing | Drained | nothing |
| Bot → Staked | Drained | Drained | Drained |
| Bot → Glitched | Jammed | Drained | Drained |
| Glitched → Node | Corroded | Exposed | Exposed |
| Glitched → Block | CascadeFailure | CascadeFailure | Exposed |
| Glitched → Encrypted | Corroded | Exposed | Exposed |
| Glitched → Burned | Corroded | Exposed | Exposed |
| Shard → Node | Leaked | Shattered | Shattered |
| Shard → Encrypted | Shattered | Shattered | Shattered |
| Shard → Forked | Anchored | Anchored | Shattered |
| Shard → Mined | Shattered | Shattered | Shattered |
| Shard → Compressed | Dusted | Shattered | Shattered |
| Shard → Glitched | Shattered | Shattered | Shattered |

### Statuses chemistry stops applying

These leave the chemistry chart. None of them has a `Moves.csv` status or utility token, and none is constructed by `ApplyStatus` or `new StatusInstance` in runtime code outside the chemistry rules. What remains in runtime is handler code: a `HasStatus` check, a tick, or a chip. They are producerless once Legacy and the overrides are gone. They are not the same thing as the seven enum ids that have no catalog row at all. [C-NO-MOVE-PRODUCER PASS] [C-ORPHAN-7 PASS]

The seven existing orphans, enum present and `Statuses.csv` absent: BridgedOut, CompressedData, DustStorm, ForkedChain, MemeSurge, NodeRelay, Reinforced. Leave those integers alone. Do not renumber.

| Status | Why it leaves | Move or passive still applies it | Id orphaned from chemistry |
| --- | --- | --- | --- |
| Isolated | Gas or Burned into Staked override | none | yes, candidate for a later removal |
| CascadeFailure | Glitched into Block override | none | yes, candidate for a later removal |
| Leaked | Legacy Shard cell | none | yes, candidate for a later removal |
| Dusted | Legacy cells | none | yes, candidate for a later removal |
| Corroded | Legacy Glitched cells | none | yes, candidate for a later removal |
| Siphoned | Legacy Staked cell | none | yes, candidate for a later removal |
| Firewall | Legacy Block cell. `firewall_passive` is a mitigation opcode, not this status | none | yes, candidate for a later removal |
| FOMO | Legacy Mined cells | none | yes, candidate for a later removal |
| Defueled | Legacy cells. The owned-stage hole is on this id | none | yes, candidate for a later removal |
| BacklashType | Still the marker on two cells. The status itself is not applied | none | the id stays as the cell marker; it is not applied |

`isolation_tool` still applies Anchored, and Anchored stays, because it is Block's signature and a move. Handlers for Isolated, Leak, Firewall, and the others can stay until a later pass deletes the ids. Deleting them here would mix a catalog purge into the mode change.

## (c) Fights

Same assumptions as the v3 sim, re-checked against this snapshot. Stars do not scale stats. Mid is cycle 2, IV 0, no picks. Late is cycle 5, +5 on every stat, picks 2 Max HP, 2 on the higher attack, 1 on that defense. Cycle HP is 5% of base. Other stats are +1 flat. Damage is `floor((power × Atk/Def × 0.925 + 1) × chemistry × riders)`, then mitigation, then the 10% floor. Crit is off. AP starts at 0 and gains 2 at the start of the turn. One action. The census banks when a move it can afford next turn has at least 1.5× the power of the chip it could press now. In 2v2 both copies focus the lower HP foe. Typeless moves inherit the attacker's type, which is still what the engine does. The taper, bosses excluded, is `36 − 8 × (HP − 102) / (168 − 102)` percent on base HP. Ghost and Cofi are outside the grid. [C-PLAYABLE-17 PASS] [C-COFI-BOSS PASS] [C-GHOST-MEME PASS]

Formula check on HP 124, melee 58/52, power 46: bare 48, advantage 58, advantage plus Exposed 66, Shattered defense 34, that hit 88.

Opening buttons match the v3 census, including the four typeless buttons (Kitsauto, Cinislug, Validape, Rattlestake) and Hopoch's off-type `deep_reap`. Button drift against that list: 0.

### Pace

| Column | Band | Format | HP | Median KO | Turn 1 | By turn 2 | Stall ≥ 8 | Draws |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| Legacy | mid | 1v1 | live | 3 | 5.9% | 40.4% | 0.0% | 0.0% |
| Legacy | mid | 1v1 | taper | 3 | 0.7% | 23.5% | 1.5% | 0.0% |
| Legacy | mid | 2v2 | live | 2 | 28.7% | 92.6% | 0.0% | 0.0% |
| Legacy | mid | 2v2 | taper | 2 | 19.1% | 77.9% | 0.0% | 0.0% |
| Legacy | late | 1v1 | live | 3 | 0.7% | 22.8% | 0.7% | 0.0% |
| Legacy | late | 1v1 | taper | 4 | 0.0% | 9.6% | 4.4% | 0.0% |
| Legacy | late | 2v2 | live | 2 | 18.4% | 80.1% | 0.0% | 0.0% |
| Legacy | late | 2v2 | taper | 2 | 7.4% | 58.8% | 0.0% | 0.7% |
| Signature + overrides | mid | 1v1 | live | 3 | 5.9% | 40.4% | 0.0% | 0.0% |
| Signature + overrides | mid | 1v1 | taper | 3 | 1.5% | 23.5% | 1.5% | 0.0% |
| Signature + overrides | mid | 2v2 | live | 2 | 30.1% | 91.9% | 0.0% | 0.0% |
| Signature + overrides | mid | 2v2 | taper | 2 | 20.6% | 76.5% | 0.0% | 0.0% |
| Signature + overrides | late | 1v1 | live | 3 | 1.5% | 22.8% | 0.7% | 0.0% |
| Signature + overrides | late | 1v1 | taper | 4 | 0.0% | 9.6% | 4.4% | 0.0% |
| Signature + overrides | late | 2v2 | live | 2 | 19.9% | 79.4% | 0.0% | 0.0% |
| Signature + overrides | late | 2v2 | taper | 2 | 8.8% | 58.8% | 0.0% | 0.7% |
| Signature, no overrides | mid | 1v1 | live | 3 | 5.9% | 40.4% | 0.0% | 0.0% |
| Signature, no overrides | mid | 1v1 | taper | 3 | 2.2% | 23.5% | 1.5% | 0.0% |
| Signature, no overrides | mid | 2v2 | live | 2 | 30.1% | 91.9% | 0.0% | 0.0% |
| Signature, no overrides | mid | 2v2 | taper | 2 | 20.6% | 76.5% | 0.0% | 0.0% |
| Signature, no overrides | late | 1v1 | live | 3 | 2.2% | 22.8% | 0.7% | 0.0% |
| Signature, no overrides | late | 1v1 | taper | 4 | 0.0% | 9.6% | 3.7% | 0.0% |
| Signature, no overrides | late | 2v2 | live | 2 | 19.9% | 79.4% | 0.0% | 0.0% |
| Signature, no overrides | late | 2v2 | taper | 2 | 8.8% | 58.1% | 0.0% | 1.5% |

Mid 1v1 by-turn-2 is 40.4% on Legacy, 40.4% with overrides, and 40.4% after. The taper moves that same mid 1v1 figure to 23.5%. That is the HP round's shape. This round does not ship the taper.

### Type win rates, real species

A type's rate is the share of fights its species won as side 0. Two species in one type are pooled. Dominant means mid 1v1 live at or above 60%. Dead means at or below 40%. Each one-species type has 16 fights. Gas, Mined, Shard, and Staked have 32.

| Type | Legacy mid 1v1 | Sig+overrides mid 1v1 | No overrides mid 1v1 | Mid 2v2 after | Late 1v1 after | Mid 1v1 taper after | Equal-stat 1v1 after |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Node | 68.8% | 68.8% | 68.8% | 68.8% | 68.8% | 68.8% | 66.7% |
| Gas | 9.4% | 9.4% | 9.4% | 9.4% | 9.4% | 9.4% | 66.7% |
| Block | 87.5% | 87.5% | 100.0% | 81.2% | 100.0% | 100.0% | 58.3% |
| Encrypted | 37.5% | 37.5% | 37.5% | 43.8% | 31.2% | 43.8% | 66.7% |
| Burned | 37.5% | 43.8% | 37.5% | 31.2% | 50.0% | 50.0% | 66.7% |
| Frozen | 81.2% | 87.5% | 87.5% | 87.5% | 81.2% | 81.2% | 58.3% |
| Forked | 31.2% | 25.0% | 25.0% | 50.0% | 25.0% | 18.8% | 66.7% |
| Mined | 53.1% | 50.0% | 46.9% | 50.0% | 50.0% | 53.1% | 58.3% |
| Staked | 31.2% | 31.2% | 28.1% | 25.0% | 34.4% | 31.2% | 58.3% |
| Compressed | 25.0% | 25.0% | 25.0% | 18.8% | 25.0% | 18.8% | 66.7% |
| Bot | 81.2% | 75.0% | 81.2% | 75.0% | 81.2% | 81.2% | 58.3% |
| Glitched | 50.0% | 56.2% | 56.2% | 62.5% | 56.2% | 56.2% | 66.7% |
| Shard | 81.2% | 81.2% | 81.2% | 81.2% | 71.9% | 71.9% | 66.7% |

Legacy, mid 1v1: dominant Block, Bot, Frozen, Node, Shard. Dead Burned, Compressed, Encrypted, Forked, Gas, Staked.
Signature + overrides, mid 1v1: dominant Block, Bot, Frozen, Node, Shard. Dead Compressed, Encrypted, Forked, Gas, Staked.
Signature, no overrides, mid 1v1: dominant Block, Bot, Frozen, Node, Shard. Dead Burned, Compressed, Encrypted, Forked, Gas, Staked.

No new type crosses 60% when the overrides come off. Burned is 43.8% with the overrides, which puts it above the 40% line, and 37.5% after, which puts it back under. Gas stays 9.4%. The equal-stat 1v1 and 2v2 win rates are the same list in all three columns, from 58.3% to 66.7%. Statuses change a few median KO turns on that chart (Shard 3 to 2, Burned 2.5 to 2) and do not change who wins.

### Block, Forked, Staked, and the override pairs

Blockwyrm's two mid 1v1 losses today are Minefolk and Hopoch. Both are the Mined-into-Block shatter. Minefolk is Mined. Hopoch is Staked and its 2 AP button is `deep_reap`, a Mined hit, so the wall-breaker is what that button does to Block. With the override gone, that hit charges Mined's user instead of shattering Block. Blockwyrm wins both, including the one where Hopoch moves first. The fight that used to reach turn 6 (Blockwyrm moving first into Hopoch) ends on turn 3. Kreechank into Block does not flip: Cascade Failure and Exposed both lose that pair.

| Matchup (side 0) | Legacy | Signature + overrides | No overrides |
| --- | --- | --- | --- |
| validape → forkrook | win, KO 2 | win, KO 2 | win, KO 2 |
| blockwyrm → forkrook | win, KO 3 | win, KO 3 | win, KO 3 |
| hopoch → forkrook | win, KO 4 | win, KO 4 | win, KO 4 |
| rattlestake → forkrook | win, KO 4 | win, KO 4 | win, KO 4 |
| crackett → forkrook | win, KO 1 | win, KO 1 | win, KO 1 |
| marrowhead → forkrook | win, KO 2 | win, KO 2 | win, KO 2 |
| balloom → hopoch | loss, KO 2 | loss, KO 2 | loss, KO 2 |
| balloom → rattlestake | win, KO 4 | win, KO 4 | win, KO 4 |
| deghoul → hopoch | loss, KO 2 | loss, KO 2 | loss, KO 2 |
| deghoul → rattlestake | win, KO 4 | win, KO 4 | win, KO 4 |
| cinislug → hopoch | win, KO 3 | win, KO 3 | win, KO 3 |
| cinislug → rattlestake | win, KO 3 | win, KO 3 | win, KO 3 |
| kodiax → blockwyrm | loss, KO 5 | loss, KO 5 | loss, KO 4 |
| minefolk → blockwyrm | win, KO 3 | win, KO 3 | loss, KO 3 |
| kreechank → blockwyrm | loss, KO 3 | loss, KO 3 | loss, KO 3 |

Read those rows as one deterministic fight each. The flips that matter:

- Minefolk → Blockwyrm and the reverse both flip when the shatter comes off. That is Block's shutout.
- Hopoch → Blockwyrm flips the same way, because Hopoch is pressing Mined. Staked's own signature, Drip, is not what that button applies.
- Validape, Blockwyrm, Hopoch, Rattlestake, Crackett, and Marrowhead all already beat Forkrook. Taking Anchored off Forked does not change those six results. Block into Forked stays Anchored anyway.
- Balloom and Deghoul against Hopoch and Rattlestake do not flip when Isolated becomes Taxed. Cinislug against both Staked species does not flip when Isolated becomes Rugged. Those cells change the status and, in this census, not the winner.
- Kreechank → Blockwyrm stays a loss when Cascade Failure becomes Exposed.

Species rates that move between Legacy and the decision, mid 1v1: Blockwyrm 87.5% to 100.0%, Minefolk 75.0% to 62.5%, Hopoch 50.0% to 43.8%, Forkrook 31.2% to 25.0%. Kitsauto is 81.2% today, 75.0% while Signature overwrites Backlash with Rugged on Burned into Bot, and 81.2% once Backlash is empty again. Cinislug is the other side of that same pair: 37.5%, 43.8%, 37.5%.

Forkrook's 1v1 drop happens when Signature turns on, and the override removal does not give the fight back. The code is why. Focus runs only when the move has two or more targets. The +15% on a one-target move, which is what a spread becomes in 1v1, sits in the Legacy branch. [C-FOCUS-NEEDS-TWO PASS] [C-SPLINTER-65 PASS] Forkrook's pool is spreads (`fork_split`, `chain_arc`, `split_volley`, `fork_spray`) plus the single-target `chain_fork`. In doubles, where the 0.65 cut is the live Legacy behavior, Forked's side-0 rate is {pct(twin('legacy','mid','2v2','live','Forked')['win'])} today, {pct(twin('signature','mid','2v2','live','Forked')['win'])} with the overrides, and {pct(twin('pure','mid','2v2','live','Forked')['win'])} after. The rise in the last step is incoming Anchors coming off, so the spreads stay spreads. Staked in that same doubles cell is {pct(twin('legacy','mid','2v2','live','Staked')['win'])} today and {pct(twin('pure','mid','2v2','live','Staked')['win'])} after. Block in doubles is {pct(twin('legacy','mid','2v2','live','Block')['win'])} today and {pct(twin('pure','mid','2v2','live','Block')['win'])} after.

The taper does not fix Block. Mid 1v1 Block with the taper is 100.0%. Late 1v1 with the taper is 100.0%. It does stretch the grid: late 1v1 median KO moves from 3 to 4.

Reaction applications in the mid 1v1 bare grid, counted when the sim applies them:

| Output | Legacy | No overrides |
| --- | ---: | ---: |
| Pumped | 36 | 92 |
| Shattered | 46 | 48 |
| Drained | 38 | 36 |
| Jammed | 38 | 24 |
| Dusted | 34 | 0 |
| Anchored | 32 | 16 |
| Rugged | 22 | 30 |
| Drip | 12 | 28 |
| FOMO | 28 | 0 |
| Discount | 0 | 22 |
| Slowed | 8 | 22 |
| Taxed | 0 | 22 |
| Isolated | 18 | 0 |
| BacklashType | 16 | 16 |
| Defueled | 16 | 0 |
| Exposed | 0 | 16 |
| Splinter | 8 | 14 |
| Leaked | 12 | 0 |
| Corroded | 10 | 0 |
| Siphoned | 8 | 0 |
| CascadeFailure | 6 | 0 |
| Firewall | 4 | 0 |

## (d) What has to land in the same change

Re-checked against the snapshot. The chemistry commit is one commit, so a revert is one revert. Anything that can wait stays out of it.

| Blocker | Still true | In this commit |
| --- | --- | --- |
| Legacy Splinter ×0.65 on a move that already has two or more targets. `CombatResolver.cs` around the `splinterDamageMultiplier` use. [C-SPLINTER-65 PASS] [C-CFG-SPLINTER PASS] | Yes. The 0.65 branch is the non-signature else-if. | Yes. Delete that branch. Focus is the only Splinter behavior, and it only runs when there are two or more targets. Do not add the old solo +15% back. Leave the config field in place so the balance hash does not move; stop reading it. |
| Defueled does not revert owned stages. `ChemistryResolver.cs` at the Defueled case. [C-DEFUELED-HOLE PASS] | Yes, the hole is still in the function. | No. Defueled has no move producer and chemistry stops applying it. Fixing the hole in this commit keeps a dead path alive. Leave the function until a later pass deletes the id. |
| Signature Drained chip says "DRAINED · REGEN +1" and the rule says "NEXT REGEN +1". [C-DRAINED-WORD PASS] | Yes. | Yes. It becomes the only chip. Use "DRAINED · REGEN CUT" and "NEXT REGEN CUT TO +1" unless Cronus picks other words. |
| `risk_marker` scores 29 and does not notice an existing tax. Utility base 30, minus 1 AP, no status-effect bonus, and `ScoreAction` never reads Taxed. [C-AI-UTILITY-BASE PASS] [C-AI-NO-TAX-GUARD PASS] [C-RISK-ROW PASS] [C-AI-RISK-FLAT PASS] | Yes. `Moves.csv` still has it at 1 AP, AllEnemies, `NextMoveAPSurcharge`. | No. It gets more common once Gas always taxes, and it is the next commit. Mixing it in makes the revert drag an AI change with it. |
| Two status catalogs, 51 entries and 61. [C-CATALOG-51 PASS] [C-CATALOG-61 PASS] [C-CSV-61 PASS] | Yes. `Statuses.csv` has 61 rows. The long catalog matches that count. The short one is `Assets/Data/Combat/StatusDef/StatusCatalog.asset`. | No. This snapshot has no `.meta`, no scene, and no prefab, so the battle controller's reference is not in the zip. [C-NO-CATALOG-META PASS] [C-NO-SCENE PASS] Deleting the short file blind can unhook the catalog. Confirm on the full tree first. |
| Seven orphan enum ids. [C-ORPHAN-7 PASS] | Yes: BridgedOut, CompressedData, DustStorm, ForkedChain, MemeSurge, NodeRelay, Reinforced. | No. Do not renumber, and do not delete enum values in this commit. The newly producerless chemistry ids are a separate list and stay too. |
| Saved config omits `chemistryOutputMode` and `enableChainMarks`. Initializers are Legacy and false. [C-CFG-MODE-ABSENT PASS] [C-CFG-MARKS-ABSENT PASS] [C-CFG-MODE-DEFAULT PASS] [C-CFG-MARKS-DEFAULT PASS] | Yes. That omission is why Legacy is what ships. | Delete the mode field so the omission stops selecting Legacy. Do not add the field to the asset first. Leave `enableChainMarks` false and absent on the asset. [C-MARKS-GATE PASS] |

Also in the same commit, because the mode is going away: the CPU chemistry preview. `CombatBattleController` sets it only when the mode is Signature and otherwise clears it. [C-AI-MODE-GATE PASS] After the flag is gone, set the preview whenever the resolver has chemistry. And keep Backlash retired on the only path. Today's Signature lookup returns the signature before it ever tags Backlash as retired, which is why Kitsauto drops a fight against Cinislug in the middle column and gets it back in the third. [C-SIG-OVERWRITES-BACKLASH PASS] [C-TEST-SIG-NOT-RETIRED PASS]

The hash helper appends `chemMode` only when the mode is not Legacy, and appends chain marks only when the flag is true. Deleting the mode field leaves a Legacy hash where it is. Do not delete `splinterDamageMultiplier` or `enableChainMarks` from the hashed config. [C-HASH-SKIPS-LEGACY PASS]

`gameplay-manifest.json` is not in this slim snapshot. [C-NO-MANIFEST PASS] Re-export it once, on the full tree, after the code and data edits, and do not hand-edit it.

## (e) Legacy removal inventory

The mode-switch scan is 151 lines in 22 files. Patterns: `ChemistryOutputMode`, `chemistryOutputMode`, `IsSignatureChemistry`, `SignatureChemistryRules`, `ChemistryRuleException`, `enableChainMarks`, `ForkedAnchor`, `TryGetWallBreaker`, "Legacy mode", "Signature mode", "Legacy chemistry", and "chemistry mode" except the phrase "strict chemistry". `Docs/GameTheory` was not walked. [C-NO-GAMETHEORY PASS] [C-INVENTORY-N PASS]

Design docs get a one-line superseded header and no body edit. Cronus owns them. The header is: `Superseded 2026-10-31: Signature is the only chemistry mode. The four pair overrides are removed. Legacy chemistry is gone. Prime and Surge stay off.`

| File | Lines | Action |
| --- | ---: | --- |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V3.md` | 27 | header-note 27 |
| `Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs` | 19 | delete 6, rewrite 13 |
| `Assets/Scripts/Combat/Runtime/Presentation/CombatEffectChipFormatter.cs` | 18 | rewrite 18 |
| `Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs` | 16 | keep 1, rewrite 15 |
| `Assets/Scripts/Combat/Tests/CombatEffectsV2StreamlineTests.cs` | 14 | rewrite 14 |
| `Assets/Scripts/Combat/Runtime/UI/UGUI/CombatSelectionCoordinatorUGUI.cs` | 6 | rewrite 6 |
| `Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs` | 6 | rewrite 6 |
| `Assets/Scripts/Combat/Runtime/ScriptableObjects/CombatResolverConfigSO.cs` | 6 | delete 4, keep 2 |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V1.md` | 5 | header-note 5 |
| `Assets/Scripts/Combat/Runtime/Combat2TestHarness.cs` | 5 | delete 3, keep 2 |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V2.md` | 4 | header-note 4 |
| `Assets/Scripts/Combat/Runtime/Engine/StatusClock.cs` | 4 | rewrite 4 |
| `Docs/Combat/Design/STATUS_PRIME_SURGE_GUIDE_V1.md` | 3 | header-note 3 |
| `Docs/Combat/Design/STREAMLINE_IMPLEMENTATION_AUDIT_V1.md` | 3 | header-note 3 |
| `Assets/Scripts/Combat/Runtime/Services/BalanceConfigHashUtility.cs` | 3 | delete 1, keep 2 |
| `Assets/Scripts/Combat/Runtime/AI/AIHelpers.cs` | 3 | rewrite 3 |
| `Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs` | 3 | keep 2, rewrite 1 |
| `Assets/Scripts/Combat/Runtime/AI/AIChemistryContext.cs` | 2 | rewrite 2 |
| `Docs/Combat/COMBAT_ISSUES_MASTER_V2.md` | 1 | header-note 1 |
| `Docs/Combat/Design/HP_SURVIVABILITY_V1.md` | 1 | header-note 1 |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_HANDOFF.md` | 1 | header-note 1 |
| `Assets/Scripts/Combat/Runtime/Presentation/CombatBattleController.cs` | 1 | rewrite 1 |

Code disposition, by file:

- `TypeChemistryMatrixSO.cs`. Delete `ChemistryOutputMode`, `ForkedAnchor`, `WallBreaker`, and `TryGetWallBreaker`. Keep `TryGetSignature` as the only output. Keep `ChemistryRuleException.Retired`. In the only lookup, if the asset cell is `BacklashType`, return advantage and apply nothing, and do that before the signature output. Keep the 57 attacker/defender pairs.
- `CombatResolverConfigSO.cs`. Delete `chemistryOutputMode`, `IsSignatureChemistry`, and both Legacy assignments. Keep `enableChainMarks = false`.
- `CombatResolver.cs`. Delete the non-signature Splinter branches (the 0.65 multiply and the one-target +15%). Keep the Focus block, which requires two or more targets. Keep the `enableChainMarks` gate. Do not turn it on.
- `ChemistryResolver.cs`. The signature bodies become the only bodies: Shattered refreshes for one turn and does not stack, Rugged steps to a second 12% tick, durations come from the signature output. Delete `Mode`. Leave the Defueled case as dead code.
- `StatusProcessor.cs` and `StatusClock.cs`. Drained's regen cut and Rugged's signature tick no longer check a mode.
- `CombatEffectChipFormatter.cs`. One wording. Reword Drained. The two chips that pass `ChemistryOutputMode.Legacy` for Firewall and Guarding get the single wording.
- `CombatSelectionCoordinatorUGUI.cs` and `AIHelpers.cs`. Delete the signature-versus-legacy branches. Focus scoring stays, as the only behavior.
- `AIChemistryContext.cs`. Delete the +2 score for `ForkedAnchor` and `WallBreaker`. The preview itself stays.
- `CombatBattleController.cs`. Always set `AIChemistryContext` when chemistry exists. Delete the clear-on-Legacy branch.
- `BalanceConfigHashUtility.cs`. Delete the `chemMode` append. Keep the chain-marks append.
- `Combat2TestHarness.cs`. Delete the serialized `chemistryOutputMode`. Keep the marks toggle defaulting off, so a harness session cannot select Legacy and cannot turn marks on by accident unless someone checks the box.
- `CombatEffectsV2StreamlineTests.cs`. Rewrite. See the handoff for the assertions. The test that expects 4 Forked anchors and 4 wall breakers is locking the overrides that this decision removes. [C-TEST-FORKED-4 PASS] [C-TEST-WALL-4 PASS]

Tests elsewhere. Rewrite the ones whose assertion is a Legacy code path that this commit deletes:

- `SplinterSpreadsAtSixtyFivePercentAndIsConsumed` in `CombatChemistryReactionRedesignTests.cs`. Rewrite to Focus: a two-foe spread, primary takes +15% against the other foe's hit, the move is not multiplied by 0.65, Splinter is consumed.
- `SplinterSingleTargetFallbackDealsFifteenPercentMoreAndIsConsumed`. Rewrite: a one-target move with Splinter does not gain +15% and does not consume it. That bonus was the Legacy branch.
- `Shattered_DefenseDropEndsAfterTwoTurns`. Rewrite to the signature refresh: one turn, a re-hit refreshes, the drop does not stack.

Keep, for now, the unit tests that construct Isolated, Defueled, Cascade Failure, Dusted, Firewall, FOMO, Leaked, Siphoned, or Corroded directly. The handlers still exist. Deleting those tests belongs with deleting the ids, which is a later question. `Legacy_BacklashCellsKeepAdvantageAndApplyNothing` stays as a behavior test and loses the Legacy name and the Legacy config: advantage, empty status list.

Not in the mode-switch scan, and kept on purpose:

- `Assets/Scripts/Combat/Editor/Importers/Combat2DataImporter.cs` still maps the legacy status names, including Backlash and Cascade Failure. [C-IMPORTER-MAP PASS] Leave the importer. Runtime stops treating those names as the live output, except Backlash as the empty-status marker. Reimporting the v1 sheet must not resurrect Legacy.
- `Docs/Specs/Combat/COMBAT_Interaction_Matrix_v1.csv` is still the advantage-direction record. [C-ASSET-MATCHES-V1-DIR PASS] Do not delete it. The status words in the cells become historical. A header note is enough if someone touches the file. This commit does not have to.
- `Docs/Specs/Combat/Data/Statuses.csv` and the status defs stay. The producerless rows are a later pass.
- `Docs/GameTheory/` is not read and not edited.

Line list. Action is what the implementer does with that line.

| File | Line | Action | Text |
| --- | ---: | --- | --- |
| `Docs/Combat/COMBAT_ISSUES_MASTER_V2.md` | 144 | header-note | \| Deprecated legacy chemistry rows \| Overclocked L5, Bridged L8, Firewalled L9, Halted L11, Crashed L12, Evasive L15, Narrowcast L19, LiquidityPump L22 \| marked [Deprecated]; no matrix cell \| (d) \| |
| `Docs/Combat/Design/STATUS_PRIME_SURGE_GUIDE_V1.md` | 26 | header-note | Under the hood the fields are `chainPrimeType`, `chainPrimeSourceId`, `chainPrimeTurn`, and `chainSurgeTurn` on the Chainling. `HasChainPrime` is true when the type is anything but None. `CanDetonateChainPrime` checks th |
| `Docs/Combat/Design/STATUS_PRIME_SURGE_GUIDE_V1.md` | 220 | header-note | \| 2 \| If the chain-mark flag is ever shown, the sticker says `MARKED {TYPE}` and the pill says `+1 AP`. Leave `enableChainMarks` false. \| The harness cannot collide with the live badge. \| S \| Same file, the `HasChainPrim |
| `Docs/Combat/Design/STATUS_PRIME_SURGE_GUIDE_V1.md` | 228 | header-note | Order: 1, then 2 and 3 and 4 in the same formatter file. 5, then 6 in `StatusProcessor`. 7 and 8 can land any time. None of them flip `chemistryOutputMode` or `enableChainMarks`. |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V3.md` | 17 | header-note | Ship the **Effects v2 display umbrella** first: chips, turn pips, the target preview, and one formatter, all from V2 Path 1 and Part 4. Then move chemistry to **one signature per type** (V2 Path 2) behind `chemistryOutpu |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V3.md` | 22 | header-note | The ailment slot and cash-in are **parked** for the future Combat Details screen. **Path 3** (Prime and Surge) stays on the roadmap as a harness-only experiment after Signature mode. Chemistry reactions follow one princi |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V3.md` | 30 | header-note | \| D1 \| Destination \| Path 2 signatures are the goal. Path 1's display work and indicators ship first either way. \| Phase order in §9 is fixed: display, then clock fixes, then Signature mode behind a flag. \| |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V3.md` | 32 | header-note | \| D3 \| Ailment slot and cash-in \| Leave out for now. Park in the bucket for the future Combat Details screens, opened with the **Y** button (PSG1) or the matching mobile HUD button. \| No slot rule in Signature mode. Seve |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V3.md` | 37 | header-note | \| D8 \| Path 3 \| Keep on the roadmap for now. \| Harness-only, after Signature mode. Revised mechanics in §8. \| |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V3.md` | 38 | header-note | \| D9 \| Manifest \| Batch the phase 0/1 status-text edits into one manifest bump. \| Manifest plan in §10. A second bump is unavoidable for Signature mode, and §10 explains why. \| |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V3.md` | 45 | header-note | \| D16 \| Forked pool timing \| Build the spread pool with Signature mode (phase 3b). \| §5.1 and §9. \| |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V3.md` | 66 | header-note | - Under Signature mode, Exposed (Exploit Mark), Taxed and Discount have no family. |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V3.md` | 120 | header-note | **Note on the `Defueled` hole (V2 Phase 2).** Under Signature mode, Defueled leaves chemistry entirely (§4.5). The fix that makes Defueled revert owned stages only matters for Legacy mode. Proposal: keep it as a small pa |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V3.md` | 236 | header-note | ### 4.5 Statuses that leave chemistry in Signature mode |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V3.md` | 238 | header-note | None of these has a move or modifier producer today (`Moves.csv` and `Modifiers.csv` searched). Under Signature mode they become producerless. Their ids stay reserved and their rows get `[Deprecated]` **in Signature mode |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V3.md` | 269 | header-note | 1. **Forked rule ships with Signature mode.** All 4 Forked-weakness cells already apply Anchored, so there's no matrix change, only a preview mark and a badge sentence. |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V3.md` | 276 | header-note | 3. **Forked pool buildout ships with Signature mode as phase 3b (D16)**, run through the `chainbound-combat-move-design` workflow: more Forked-type AllEnemies damaging moves at each rarity, priced inside rarity v2 bands. |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V3.md` | 277 | header-note | 4. **Counterplay check.** Anchored becomes Forked's hard counter, and every Forked weakness type delivers it. Sim Forkrook into Node, Block, Staked and Shard with a spread-heavy pool before Signature mode turns on by def |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V3.md` | 347 | header-note | \| Effect \| Today \| Signature mode \| Why \| |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V3.md` | 400 | header-note | Harness-only, in `Combat2_TestHarness` behind `enableChainMarks`, and only after Signature mode is in. V2 mechanics, with three V3 changes: |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V3.md` | 419 | header-note | \| 3. Signature mode, flagged \| `chemistryOutputMode: Signature` in the harness. §4 chart, §5 bodies, `AttackerAlly`, Discount field, Focus body, `risk_marker` rework (D14), §5.6 durations. Default-on once the sweep passe |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V3.md` | 431 | header-note | - **Bump 2 = phase 3 (plus phase 2 if it's ready).** Signature mode adds and changes status rows and move payloads, so it needs a bump. The matrix edit itself does not. Because the flag defaults to Legacy until the sweep |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V3.md` | 453 | header-note | \| D16 \| Forked pool \| Ships with Signature mode (3b) \| |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V3.md` | 478 | header-note | - Status ids are never renumbered. Retired chemistry ids stay reserved with `[Deprecated]` in Signature mode. |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V3.md` | 484 | header-note | This section records what was built from `.cursor/plans/combat_effects_v2_streamline_plan_4a99274e.plan.md`, phases 0-4. Nothing is committed. **The shipped config stays on Legacy** (the `chemistryOutputMode` default) un |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V3.md` | 504 | header-note | - Backlash cells keep advantage damage and apply nothing (`ChemistryRuleException.Retired`), in both modes. |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V3.md` | 521 | header-note | - Added `chemistryOutputMode` to `CombatResolverConfigSO`. It is hashed only when it isn't the default, so the Legacy hash is unchanged. |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V3.md` | 522 | header-note | - `SignatureChemistryRules` picks each output in this order: the Forked rule, then the wall-breakers, then the 13 signatures, each with its own duration. The authored matrix still decides advantage and resist. |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V3.md` | 545 | header-note | - The battle controller turns the context on only in Signature mode, so Legacy CPU behaviour is unchanged. |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V3.md` | 548 | header-note | - Behind `enableChainMarks`. |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V3.md` | 587 | header-note | 1. Set `chemistryOutputMode` on `CombatResolverConfig_Default.asset`. |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V1.md` | 248 | header-note | \| `TypeChemistryMatrix.asset` \| 37 cell outputs edited, ideally behind a config flag (`chemistryOutputMode: Legacy / Signature`) so the harness can compare both. Matrix edits wait for R13 if the matrix is part of the man |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V1.md` | 254 | header-note | \| Sims \| Per-type 2v2 sweep: Legacy vs Signature mode for each attacking type, using the projected-meta sim once fixed. \| |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V1.md` | 309 | header-note | **Label: speculative.** Prototype in `Combat2_TestHarness.unity` behind `enableChainMarks`. Ship only if harness playtests and sims show coordination without a jump in turn-1-2 KOs. |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V1.md` | 429 | header-note | \| **3. B signatures** \| Matrix in Signature mode behind a flag. Taxed, Discount, Synced, Exposed-chem bodies. Optional own-type immunity. \| Yes \| M \| Per-type Legacy vs Signature sweep. Frozen, Compressed and Shard watch |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V1.md` | 430 | header-note | \| **4. C prototype** (optional) \| `enableChainMarks` in `Combat2_TestHarness` only \| Harness only \| L \| Turn-1-2 KO rate doesn't rise. AI can sequence. Cronus playtests it. \| |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V2.md` | 275 | header-note | \| Matrix \| Output edits behind `chemistryOutputMode: Legacy / Signature` so `Combat2_TestHarness` can compare both. Wait for R13 if the matrix is in the manifest hash. \| |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V2.md` | 306 | header-note | **Label: speculative.** Prototype in `Combat2_TestHarness` behind `enableChainMarks` (or a sibling flag). Ship only if the turn-1-2 KO rate does not rise and the AI can sequence. This is the same caution PROPOSALS_V1 put |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V2.md` | 434 | header-note | \| 3. Path 2, flagged \| `chemistryOutputMode: Signature` in the harness, then default if the sweep passes. Wall-breaker cells listed in the Path 2 table stay. Drained body becomes regen-cut or surcharge, with the pricer o |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V2.md` | 435 | header-note | \| 4. Path 3, harness only \| `enableChainMarks` in `Combat2_TestHarness`. First payoff is +1 AP to the detonator \| Harness only \| Large \| Turn-1-2 KO rate does not rise. AI can sequence. Cronus playtests it \| |
| `Docs/Combat/Design/HP_SURVIVABILITY_V1.md` | 221 | header-note | Kindled is 6% at end of turn in `StatusProcessor` (the signature Burn tiers are 6% and 12% when that chemistry mode is on). Leak is 10% of the actor's max HP when their side acts. Drip heals 6%. Cascade Failure is 25%. S |
| `Docs/Combat/Design/STREAMLINE_IMPLEMENTATION_AUDIT_V1.md` | 13 | header-note | The chart Cronus decided is in the code, cell for cell, and the live match is still the old chart. `SignatureChemistryRules` matches all 57 cells of the V3 diff, the chemistry asset still holds the legacy outputs, and `C |
| `Docs/Combat/Design/STREAMLINE_IMPLEMENTATION_AUDIT_V1.md` | 33 | header-note | The 57-cell table in V3 §4.4 matches `SignatureChemistryRules` (0 mismatches) and the legacy half matches `TypeChemistryMatrix.asset` (0 mismatches). Meme has no cell. [C-PLAN-MATCHES-CODE] [C-MATRIX-LEGACY] [C-MATRIX-ME |
| `Docs/Combat/Design/STREAMLINE_IMPLEMENTATION_AUDIT_V1.md` | 108 | header-note | `AIChemistryContext` is installed only when the resolver is in Signature mode. Legacy CPU scoring is unchanged. [C-AI-FLAG] The scorer does not name Backlash, Dusted, or Corroded. [C-AI-NO-RETIRED] It also does not tell  |
| `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_HANDOFF.md` | 91 | header-note | \| Deprecated legacy chemistry rows \| Overclocked L5, Bridged L8, Firewalled L9, Halted L11, Crashed L12, Evasive L15, Narrowcast L19, LiquidityPump L22 \| marked [Deprecated]; no matrix cell \| (d) \| |
| `Assets/Scripts/Combat/Tests/CombatEffectsV2StreamlineTests.cs` | 38 | rewrite | Assert.IsTrue(matrix.TryGetReaction(cell.attackerType, cell.defenderType, ChemistryOutputMode.Legacy, |
| `Assets/Scripts/Combat/Tests/CombatEffectsV2StreamlineTests.cs` | 39 | rewrite | out ChemistryOutput legacy, out ChemistryRuleException legacyException)); |
| `Assets/Scripts/Combat/Tests/CombatEffectsV2StreamlineTests.cs` | 40 | rewrite | if (legacyException == ChemistryRuleException.Retired) |
| `Assets/Scripts/Combat/Tests/CombatEffectsV2StreamlineTests.cs` | 43 | rewrite | Assert.IsTrue(matrix.TryGetReaction(cell.attackerType, cell.defenderType, ChemistryOutputMode.Signature, |
| `Assets/Scripts/Combat/Tests/CombatEffectsV2StreamlineTests.cs` | 44 | rewrite | out ChemistryOutput signature, out ChemistryRuleException exception)); |
| `Assets/Scripts/Combat/Tests/CombatEffectsV2StreamlineTests.cs` | 45 | rewrite | Assert.That(exception, Is.Not.EqualTo(ChemistryRuleException.Retired)); |
| `Assets/Scripts/Combat/Tests/CombatEffectsV2StreamlineTests.cs` | 49 | rewrite | if (exception == ChemistryRuleException.ForkedAnchor) forked++; |
| `Assets/Scripts/Combat/Tests/CombatEffectsV2StreamlineTests.cs` | 50 | rewrite | if (exception == ChemistryRuleException.WallBreaker) wallBreakers++; |
| `Assets/Scripts/Combat/Tests/CombatEffectsV2StreamlineTests.cs` | 188 | rewrite | public void Signature_AnyWeaknessHitOnForkedAnchorsIt() |
| `Assets/Scripts/Combat/Tests/CombatEffectsV2StreamlineTests.cs` | 197 | rewrite | Assert.That(preview.exception, Is.EqualTo(ChemistryRuleException.ForkedAnchor)); |
| `Assets/Scripts/Combat/Tests/CombatEffectsV2StreamlineTests.cs` | 324 | rewrite | string row = CombatEffectChipFormatter.FormatPlainRow(target, ChemistryOutputMode.Legacy); |
| `Assets/Scripts/Combat/Tests/CombatEffectsV2StreamlineTests.cs` | 410 | rewrite | List<CombatEffectChip> chips = CombatEffectChipFormatter.BuildChips(target, ChemistryOutputMode.Legacy); |
| `Assets/Scripts/Combat/Tests/CombatEffectsV2StreamlineTests.cs` | 439 | rewrite | CombatEffectChip charged = CombatEffectChipFormatter.BuildChips(ally, ChemistryOutputMode.Signature).Single(); |
| `Assets/Scripts/Combat/Tests/CombatEffectsV2StreamlineTests.cs` | 477 | rewrite | config.chemistryOutputMode = ChemistryOutputMode.Signature; |
| `Assets/Scripts/Combat/Runtime/Combat2TestHarness.cs` | 36 | delete | [SerializeField] private ChemistryOutputMode chemistryOutputMode = ChemistryOutputMode.Legacy; |
| `Assets/Scripts/Combat/Runtime/Combat2TestHarness.cs` | 38 | keep | [SerializeField] private bool enableChainMarks; |
| `Assets/Scripts/Combat/Runtime/Combat2TestHarness.cs` | 255 | delete | _harnessResolverConfig.chemistryOutputMode = chemistryOutputMode; |
| `Assets/Scripts/Combat/Runtime/Combat2TestHarness.cs` | 256 | keep | _harnessResolverConfig.enableChainMarks = enableChainMarks; |
| `Assets/Scripts/Combat/Runtime/Combat2TestHarness.cs` | 262 | delete | if (resolver?.Chemistry != null && resolver.Chemistry.Mode == ChemistryOutputMode.Signature) |
| `Assets/Scripts/Combat/Runtime/Presentation/CombatEffectChipFormatter.cs` | 68 | rewrite | public static ChemistryOutputMode CurrentMode |
| `Assets/Scripts/Combat/Runtime/Presentation/CombatEffectChipFormatter.cs` | 73 | rewrite | return config != null ? config.chemistryOutputMode : ChemistryOutputMode.Legacy; |
| `Assets/Scripts/Combat/Runtime/Presentation/CombatEffectChipFormatter.cs` | 77 | rewrite | public static List<CombatEffectChip> BuildChips(ChainlingInstance chainling, ChemistryOutputMode mode) |
| `Assets/Scripts/Combat/Runtime/Presentation/CombatEffectChipFormatter.cs` | 103 | rewrite | public static string FormatRichRow(ChainlingInstance chainling, ChemistryOutputMode mode, int maxChips = DefaultMaxChips) |
| `Assets/Scripts/Combat/Runtime/Presentation/CombatEffectChipFormatter.cs` | 126 | rewrite | public static string FormatPlainRow(ChainlingInstance chainling, ChemistryOutputMode mode) |
| `Assets/Scripts/Combat/Runtime/Presentation/CombatEffectChipFormatter.cs` | 162 | rewrite | if (preview.exception == ChemistryRuleException.ForkedAnchor) |
| `Assets/Scripts/Combat/Runtime/Presentation/CombatEffectChipFormatter.cs` | 164 | rewrite | else if (preview.exception == ChemistryRuleException.WallBreaker) |
| `Assets/Scripts/Combat/Runtime/Presentation/CombatEffectChipFormatter.cs` | 186 | rewrite | public static string GetPlainRule(StatusId statusId, ChemistryOutputMode mode) |
| `Assets/Scripts/Combat/Runtime/Presentation/CombatEffectChipFormatter.cs` | 188 | rewrite | bool signature = mode == ChemistryOutputMode.Signature; |
| `Assets/Scripts/Combat/Runtime/Presentation/CombatEffectChipFormatter.cs` | 303 | rewrite | chips.Add(new CombatEffectChip { kind = CombatEffectChipKind.Shield, tone = CombatEffectChipTone.Shield, text = "FIREWALL 30%", turns = status.turnsRemaining, positive = true, sourceType = status.sourceType, rule = GetPl |
| `Assets/Scripts/Combat/Runtime/Presentation/CombatEffectChipFormatter.cs` | 305 | rewrite | chips.Add(new CombatEffectChip { kind = CombatEffectChipKind.Shield, tone = CombatEffectChipTone.Shield, text = "GUARDING", positive = true, sourceType = status.sourceType, rule = GetPlainRule(status.statusId, ChemistryO |
| `Assets/Scripts/Combat/Runtime/Presentation/CombatEffectChipFormatter.cs` | 309 | rewrite | private static void AddPrimedChips(ChainlingInstance chainling, ChemistryOutputMode mode, List<CombatEffectChip> chips) |
| `Assets/Scripts/Combat/Runtime/Presentation/CombatEffectChipFormatter.cs` | 352 | rewrite | case StatusId.Splinter: text = mode == ChemistryOutputMode.Signature ? "FOCUS +15%" : "SPREAD"; break; |
| `Assets/Scripts/Combat/Runtime/Presentation/CombatEffectChipFormatter.cs` | 370 | rewrite | private static void AddKeywordChips(ChainlingInstance chainling, ChemistryOutputMode mode, List<CombatEffectChip> chips) |
| `Assets/Scripts/Combat/Runtime/Presentation/CombatEffectChipFormatter.cs` | 414 | rewrite | public static bool TryGetKeyword(StatusInstance status, ChemistryOutputMode mode, out string word, out CombatEffectChipTone tone) |
| `Assets/Scripts/Combat/Runtime/Presentation/CombatEffectChipFormatter.cs` | 421 | rewrite | bool signature = mode == ChemistryOutputMode.Signature; |
| `Assets/Scripts/Combat/Runtime/Presentation/CombatEffectChipFormatter.cs` | 680 | rewrite | private static string DescribeStatus(StatusId statusId, ChemistryOutputMode mode, bool includeNumbers) |
| `Assets/Scripts/Combat/Runtime/Presentation/CombatEffectChipFormatter.cs` | 688 | rewrite | case StatusId.Splinter: return mode == ChemistryOutputMode.Signature ? "FOCUS +15%" : "SPREAD"; |
| `Assets/Scripts/Combat/Runtime/Presentation/CombatBattleController.cs` | 505 | rewrite | if (_resolver.Chemistry != null && _resolver.Chemistry.Mode == ChemistryOutputMode.Signature) |
| `Assets/Scripts/Combat/Runtime/UI/UGUI/CombatSelectionCoordinatorUGUI.cs` | 1046 | rewrite | preview.exception == ChemistryRuleException.WallBreaker; |
| `Assets/Scripts/Combat/Runtime/UI/UGUI/CombatSelectionCoordinatorUGUI.cs` | 1062 | rewrite | CombatEffectChipFormatter.CurrentMode == ChemistryOutputMode.Signature && |
| `Assets/Scripts/Combat/Runtime/UI/UGUI/CombatSelectionCoordinatorUGUI.cs` | 1092 | rewrite | bool signatureChemistry = CombatEffectChipFormatter.CurrentMode == ChemistryOutputMode.Signature; |
| `Assets/Scripts/Combat/Runtime/UI/UGUI/CombatSelectionCoordinatorUGUI.cs` | 1217 | rewrite | bool signatureChemistry = CombatEffectChipFormatter.CurrentMode == ChemistryOutputMode.Signature; |
| `Assets/Scripts/Combat/Runtime/UI/UGUI/CombatSelectionCoordinatorUGUI.cs` | 1668 | rewrite | out ChemistryOutput output, out ChemistryRuleException exception)) |
| `Assets/Scripts/Combat/Runtime/UI/UGUI/CombatSelectionCoordinatorUGUI.cs` | 1675 | rewrite | reactionSummary = exception == ChemistryRuleException.Retired |
| `Assets/Scripts/Combat/Runtime/Services/BalanceConfigHashUtility.cs` | 53 | keep | if (config.chemistryOutputMode != ChemistryOutputMode.Legacy) |
| `Assets/Scripts/Combat/Runtime/Services/BalanceConfigHashUtility.cs` | 54 | delete | Append(sb, "chemMode", (int)config.chemistryOutputMode); |
| `Assets/Scripts/Combat/Runtime/Services/BalanceConfigHashUtility.cs` | 55 | keep | if (config.enableChainMarks) |
| `Assets/Scripts/Combat/Runtime/AI/AIHelpers.cs` | 118 | rewrite | (HasLiveStatus(actor, StatusId.Splinter) && IsSignatureChemistry()); |
| `Assets/Scripts/Combat/Runtime/AI/AIHelpers.cs` | 149 | rewrite | private static bool IsSignatureChemistry() |
| `Assets/Scripts/Combat/Runtime/AI/AIHelpers.cs` | 152 | rewrite | return resolver != null && resolver.Mode == ChemistryOutputMode.Signature; |
| `Assets/Scripts/Combat/Runtime/AI/AIChemistryContext.cs` | 61 | rewrite | if (preview.exception == ChemistryRuleException.ForkedAnchor \|\| |
| `Assets/Scripts/Combat/Runtime/AI/AIChemistryContext.cs` | 62 | rewrite | preview.exception == ChemistryRuleException.WallBreaker) |
| `Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs` | 2149 | rewrite | bool signatureChemistry = _resolverConfig.IsSignatureChemistry; |
| `Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs` | 2393 | keep | if (_resolverConfig.enableChainMarks) |
| `Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs` | 7148 | keep | /// Harness-only Prime and Surge (V3 §8, enableChainMarks). A non-resisted hit from a different |
| `Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs` | 135 | rewrite | bool signatureBurn = IsSignatureChemistry && status.statusId == StatusId.Rugged; |
| `Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs` | 326 | rewrite | private ChemistryOutputMode ChemistryMode => _resolverConfig != null |
| `Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs` | 327 | rewrite | ? _resolverConfig.chemistryOutputMode |
| `Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs` | 328 | rewrite | : ChemistryOutputMode.Legacy; |
| `Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs` | 330 | rewrite | private bool IsSignatureChemistry => ChemistryMode == ChemistryOutputMode.Signature; |
| `Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs` | 335 | rewrite | if (!IsSignatureChemistry \|\| chainling?.statuses == null) |
| `Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs` | 85 | rewrite | out ChemistryRuleException selectedException); |
| `Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs` | 88 | rewrite | selectedException == ChemistryRuleException.Retired) |
| `Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs` | 150 | rewrite | public ChemistryOutputMode Mode => _resolverConfig != null |
| `Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs` | 151 | rewrite | ? _resolverConfig.chemistryOutputMode |
| `Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs` | 152 | rewrite | : ChemistryOutputMode.Legacy; |
| `Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs` | 164 | rewrite | out ChemistryRuleException selectedException) |
| `Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs` | 170 | rewrite | selectedException = ChemistryRuleException.None; |
| `Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs` | 171 | rewrite | ChemistryOutputMode mode = Mode; |
| `Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs` | 177 | rewrite | attackType, defenderType, mode, out ChemistryOutput forwardOutput, out ChemistryRuleException exception)) |
| `Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs` | 250 | rewrite | out ChemistryRuleException exception); |
| `Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs` | 253 | keep | preview.wouldSurge = _resolverConfig.enableChainMarks && |
| `Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs` | 259 | rewrite | if (exception == ChemistryRuleException.Retired) |
| `Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs` | 413 | rewrite | bool signature = Mode == ChemistryOutputMode.Signature; |
| `Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs` | 638 | rewrite | if (Mode == ChemistryOutputMode.Signature) |
| `Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs` | 793 | rewrite | public ChemistryOutputMode mode; |
| `Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs` | 801 | rewrite | public ChemistryRuleException exception; |
| `Assets/Scripts/Combat/Runtime/Engine/StatusClock.cs` | 18 | rewrite | ChemistryOutputMode mode) |
| `Assets/Scripts/Combat/Runtime/Engine/StatusClock.cs` | 40 | rewrite | public static bool IsTurnStartRegenCut(StatusId statusId, ChemistryOutputMode mode) |
| `Assets/Scripts/Combat/Runtime/Engine/StatusClock.cs` | 42 | rewrite | return mode == ChemistryOutputMode.Signature && |
| `Assets/Scripts/Combat/Runtime/Engine/StatusClock.cs` | 47 | rewrite | public static bool IsEndStepTickStatus(StatusId statusId, StatusDefinitionSO definition, ChemistryOutputMode mode) |
| `Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs` | 17 | rewrite | /// Signature keeps the asset's advantage graph and reads outputs from <see cref="SignatureChemistryRules"/>. |
| `Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs` | 19 | delete | public enum ChemistryOutputMode |
| `Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs` | 26 | rewrite | public enum ChemistryRuleException |
| `Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs` | 30 | delete | ForkedAnchor = 1, |
| `Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs` | 207 | rewrite | public static class SignatureChemistryRules |
| `Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs` | 210 | rewrite | /// Output for an advantage cell under Signature mode. Returns false for Meme and |
| `Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs` | 217 | rewrite | out ChemistryRuleException exception) |
| `Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs` | 219 | rewrite | exception = ChemistryRuleException.None; |
| `Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs` | 222 | delete | exception = ChemistryRuleException.ForkedAnchor; |
| `Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs` | 227 | delete | if (TryGetWallBreaker(attacker, defender, out output)) |
| `Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs` | 229 | delete | exception = ChemistryRuleException.WallBreaker; |
| `Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs` | 259 | delete | private static bool TryGetWallBreaker(ChainlingType attacker, ChainlingType defender, out ChemistryOutput output) |
| `Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs` | 323 | rewrite | /// a Retired cell returns true with <see cref="ChemistryRuleException.Retired"/> and applies nothing. |
| `Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs` | 328 | rewrite | ChemistryOutputMode mode, |
| `Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs` | 330 | rewrite | out ChemistryRuleException exception) |
| `Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs` | 332 | rewrite | exception = ChemistryRuleException.None; |
| `Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs` | 339 | rewrite | if (mode == ChemistryOutputMode.Signature && |
| `Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs` | 340 | rewrite | SignatureChemistryRules.TryGetOutput(attacker, defender, out output, out exception)) |
| `Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs` | 345 | rewrite | exception = ChemistryRuleException.Retired; |
| `Assets/Scripts/Combat/Runtime/ScriptableObjects/CombatResolverConfigSO.cs` | 61 | delete | [Header("Chemistry Mode")] |
| `Assets/Scripts/Combat/Runtime/ScriptableObjects/CombatResolverConfigSO.cs` | 63 | delete | public ChemistryOutputMode chemistryOutputMode = ChemistryOutputMode.Legacy; |
| `Assets/Scripts/Combat/Runtime/ScriptableObjects/CombatResolverConfigSO.cs` | 65 | keep | public bool enableChainMarks = false; |
| `Assets/Scripts/Combat/Runtime/ScriptableObjects/CombatResolverConfigSO.cs` | 114 | delete | chemistryOutputMode = ChemistryOutputMode.Legacy; |
| `Assets/Scripts/Combat/Runtime/ScriptableObjects/CombatResolverConfigSO.cs` | 115 | keep | enableChainMarks = false; |
| `Assets/Scripts/Combat/Runtime/ScriptableObjects/CombatResolverConfigSO.cs` | 119 | delete | public bool IsSignatureChemistry => chemistryOutputMode == ChemistryOutputMode.Signature; |

## (f) Implementation handoff

The paste-ready prompt is `SIGNATURE_LIVE_HANDOFF_PROMPT.md`, written next to this file. It is the thing to give Codex or Claude Code. It does not ask them to commit or push.

## (g) Ranked follow-ups

These are **PROPOSAL**s. They are sequenced so they do not land inside the chemistry commit. Streamline still owns the Splinter cut's aftermath in tests, the Defueled hole, the catalog split, and the `risk_marker` score. Burst still owns same-hit Shattered and Exposed timing. HP still owns the taper. The status guide still owns ever turning Prime and Surge on. V3 still owns typeless inheritance and the empty common moves. None of the rows below edits species HP, adds an advantage cell, or sets a marks flag.

| # | PROPOSAL | Why this order | Where |
| --- | --- | --- | --- |
| 1 | Playtest Block at 100% mid 1v1 before any kit edit. Do not add an arrow to "fix" it. The equal-stat chart did not move. The two lost fights are Minefolk's Mined hit and Hopoch's off-type `deep_reap`. | This is the result of the decision. A kit change before the playtest would hide it. | No matrix edit. |
| 2 | Utility AI scores a redundant tax as 0, including `risk_marker` (flat score 29 against an already-taxed spread). | Streamline audit item 5. Gas now taxes on every advantage, so the bug is the common case. Kept out of the chemistry commit so the revert stays clean. | `UtilityStatusAI.cs` |
| 3 | On the full tree, see which catalog the battle controller references. Delete the 51-entry asset only if nothing references it. | Streamline audit item 2. This snapshot cannot prove the reference. | `StatusDef/StatusCatalog.asset` versus `StatusDef/Catalog/StatusCatalog.asset` |
| 4 | Stop typeless inheritance, and leave STAB off in that same change. | V3 row 1. This round's rates still include it. Rattlestake's button is still `baseline_shot`. Do it after the Signature playtest so the two changes are not one number. | `DamageCalculator.ResolveAttackType` |
| 5 | Build the empty commons from v3 (`ember_tap`, `stake_line`, `node_tap`, `glitch_tap`) and remeasure on this chart. `stake_line` is the one that touches the Block story, because Hopoch's Block answer was an off-type Mined hit. | V3 rows 2–5. Pools stay at five and inside the learn-pool band. The signature stays the unique top. | `Moves.csv`, `SpeciesMovePools.csv`, the species assets |
| 6 | Leave the HP taper and the same-hit Shattered timing on their own backlogs. The taper moves mid 1v1 by-turn-2 from 40.4% to 23.5% and leaves Block at 100.0%. Shard still shatters on the granting hit. | HP owns the taper. Burst owns the timing. Shipping either here to answer Block would miss what the sim showed. | No edit in this round. |

## (h) Questions only Cronus can answer

| # | Question | Suggested default | What it blocks |
| --- | --- | --- | --- |
| Q1 | Delete the producerless chemistry ids (Isolated, Cascade Failure, Leaked, Dusted, Corroded, Siphoned, Firewall, FOMO, Defueled) in a later pass? | No in this commit. Keep the handlers and the enum values. A later pass can mark the rows deprecated. Do not renumber. | A cleanup commit. Nothing in the chemistry commit. |
| Q2 | Keep `BacklashType` as the marker on Burned→Bot and Bot→Mined, so those cells stay ×1.2 and apply nothing? | Yes. Do not invent a new status, and do not let the signature fill those two cells. | The lookup order in `TypeChemistryMatrixSO`. |
| Q3 | Are the Drained chip words "DRAINED · REGEN CUT" and "NEXT REGEN CUT TO +1" the right strings? | Yes, ship those if there is no other answer. The live strings read as a boon. | The exact chip text. The commit can ship the default. |
| Q4 | Does the `risk_marker` score fix land in this commit or the next one? | The next one. | Nothing in this commit. |
| Q5 | Delete the 51-entry catalog now? | No. Confirm the scene reference on the full tree first. | Catalog deletion only. |
| Q6 | Is typeless inheritance still unwanted, and does it wait until after this playtest? | Yes, it is still unwanted, and yes, it waits. STAB stays off either way. | V3 row 1. This playtest still has inherited typeless moves. |
| Q7 | Focus is spread-only. A one-target move, including a spread that has only one foe alive, does not get the old +15%. Is that the Focus you want live? | Yes. The chip already says "FOCUS +15% ON SPREAD", and the Signature branch already works that way. Do not restore the Legacy solo bonus. | The Splinter test rewrite. |

## Check tally

**63 PASS / 0 FAIL / 63 checked.**

Tagged claims in this file are a subset. The script checks the full set, including the matrix shape, the signature parser, the catalog counts, the config omissions, and the inventory walker skipping `Docs/GameTheory`.

