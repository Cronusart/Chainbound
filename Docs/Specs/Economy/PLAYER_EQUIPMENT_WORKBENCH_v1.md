# Player equipment and crafting v1

Players earn crafting materials and can wear one head piece and one body piece from the start. Inventory → Cosmetics lists owned gear with its rarity, effect and an EQUIPPED or ON-CHAIN chip. Inventory → Materials lists one row per owned family and grade, with grade pips. The Workbench panel shows the family balances and Unstitching Picks. The Profile tab's Academy ID card shows the equipped pieces as gear chips beside the photo; equipping from the Inventory jumps there and stamps the new piece. Inventory adds the Workbench entry after the server confirms the repair. Gear and materials can be dropped from the Inventory ([inventory equipment and drops](../UI/INVENTORY_EQUIPMENT_AND_DROP.md)). Base items, materials, quest claims and loadouts belong to the player profile and work without a linked wallet.

The pinned recipe follows the profile across devices. Its ingredient list names the source species and shows the quantity owned, the quantity required and the current drop chance. Monster Hunter Now uses a similar material view to help players choose their next hunt. [Monster Hunter Now forging guide](https://monsterhunternow.com/en/howtoplay/forge-and-upgrade-equipment)

## Rewards and the Workbench unlock

Fisher-Ape’s Lucky Crayon turn-in awards a Tidebound Headband with a fixed +1 Favor. The gift introduces the effect and leaves room to upgrade into the +4–10 crafted Favor range. Reward definitions specify an item and a fixed innate effect. A verified arena or labyrinth settlement can use that same server grant when its prize table is authored. The earlier infographic depicts the Fieldwork Commission progression.

The story order is **unclog the sewer drain → repair the Luminarian → unlock the Workbench**. Unclogging the drain opens the repair quest. Only the verified repair completion records the unlock on that profile. Crafting, recipe pinning and new modifier orders require the unlock. A previously reserved modifier order can still finish.

The sewer finale and repair scene are post-beta authoring. Register the final clog boss with encounter ID `sewer_clog_final`. After the drain-resolution cinematic, the repair quest becomes available. On verified robot repair, its server completion handler calls `equipment_complete_luminarian_repair`. The database verifies a completed sewer boss victory owned by the same profile and records the repair once. A profile that cannot reach the repair during beta can still collect materials, earn and equip cosmetics, and benefit from their PvE and overworld effects.

Each defeated wild target makes four independent rolls against its species’ material family. Raw drops at 70%, Refined at 20%, Pristine at 7% and Resonant at 2.5%. Each success grants one unit. A victory with at least one defeat has a separate 2% chance to grant an Unstitching Pick. Capturing or losing a target to escape excludes that target from defeat rolls. A completed capture can still pay out materials from another target defeated in the same battle.

A 10% material-find bonus raises a 7% Pristine roll to 7.7%. At base odds a particular family averages one Resonant unit per 40 defeats of a matching species. The three Resonant units required by a legendary recipe average 120 matching defeats for that ingredient alone. These are long-run averages. Rolls have no pity counter or guaranteed completion time.

## Equipment catalog

Crafting produces one copy with an individual innate effect. Each row lists the 65% effect first and the 35% effect second. After choosing the effect, the service rolls an integer uniformly across its inclusive range. Additional copies have their own rolls.

| Item | Slot | Rarity | Primary material | Secondary material | Innate effects at 65% / 35% |
|---|---|---|---|---|---|
| Tidebound Headband | Head | Common | Float Membrane | Cipher Foil | Favor / Movement speed |
| Apprentice's Cap | Head | Common | Frayed Filament | Float Membrane | Party XP / Field healing |
| Surveyor's Goggles | Head | Uncommon | Ore Flake | Ember Husk | Material find / Scan |
| Trailkeeper's Hood | Head | Uncommon | Anchor Fiber | Float Membrane | Quiet travel / Movement speed |
| Signal Visor | Head | Rare | Cipher Foil | Frayed Filament | Scan / Capture band width |
| Prism-Seeker Lens | Head | Rare | Prism Splinter | Float Membrane | Rare encounters / Favor |
| Tutor's Headset | Head | Epic | Cipher Foil | Anchor Fiber | Bench training / Party XP |
| Salvage Foreman's Helm | Head | Epic | Ore Flake | Split Quill | Material find / Craftsmanship |
| Cinderwatch Crown | Head | Legendary | Ember Husk | Prism Splinter | Rare encounters / Capture stability |
| Forkreader's Circlet | Head | Legendary | Ore Flake | Ember Husk | Capture lock rate / Scan |
| Courier Jacket | Body | Common | Ember Husk | Ore Flake | Movement speed / Quiet travel |
| Field Medic Apron | Body | Common | Float Membrane | Frayed Filament | Field healing / Party XP |
| Salvager's High-Collar Coat | Body | Uncommon | Cipher Foil | Float Membrane | Capture stability / Material find |
| Handler's Vest | Body | Uncommon | Anchor Fiber | Float Membrane | Bench training / Capture time |
| Reserve Field Rig | Body | Rare | Split Quill | Anchor Fiber | Capture time / Capture band width |
| Salvage Mesh Bib | Body | Rare | Frayed Filament | Cipher Foil | Material find / Craftsmanship |
| Ledgerkeeper's Waistcoat | Body | Epic | Cipher Foil | Ore Flake | Daily RAM capacity / Party XP |
| Pathfinder's Mantle | Body | Epic | Float Membrane | Split Quill | Rare encounters / Quiet travel |
| Deepcore Smock | Body | Legendary | Ore Flake | Ember Husk | Daily RAM capacity / Material find |
| Emberline Rescue Coat | Body | Legendary | Ember Husk | Prism Splinter | Field healing / Capture lock rate |

Each recipe uses the following quantities from its two named families.

| Rarity | Primary raw / refined / pristine / resonant | Secondary raw / refined / pristine / resonant |
|---|---|---|
| Common | 4 / 0 / 0 / 0 | 2 / 0 / 0 / 0 |
| Uncommon | 8 / 2 / 0 / 0 | 4 / 0 / 0 / 0 |
| Rare | 12 / 4 / 1 / 0 | 0 / 2 / 0 / 0 |
| Epic | 18 / 6 / 3 / 1 | 0 / 0 / 1 / 0 |
| Legendary | 26 / 10 / 3 / 3 | 0 / 0 / 2 / 0 |

| Affinity | Material | Known sources |
|---|---|---|
| Glitched | Frayed Filament | Kreechank. Loomville grass. |
| Gas | Float Membrane | Balloom, Deghoul. Loomville grass or Jungle bush. |
| Encrypted | Cipher Foil | Keyper. Loomville grass. |
| Shard | Prism Splinter | Crackett in Loomville grass, Marrowhead in Link 1 grass, and Gilarime’s icy hide in Starter Grove grass. |
| Burned | Ember Husk | Cinislug. Link 1 grass. |
| Mined | Ore Flake | Kodiax and Minefolk in Link 1 grass, Validape’s hammer in Starter Grove grass, and Blockwyrm’s shield in Jungle bush at dusk or night. |
| Staked | Anchor Fiber | Rattlestake, Hopoch. Jungle bush. |
| Forked | Split Quill | Forkrook. Jungle bush. |

## Equipped boosts

Training covers eligible PvE XP. Exploration covers overworld movement, travel checks and field healing. Discovery covers Favor and wild species weighting. Gathering covers defeat material rolls. Capture covers the PvE capture check and scanner. Economy covers the daily RAM limit. Crafting covers the strength roll in the Workbench.

| Effect | Roll | Combined cap | Application |
|---|---:|---:|---|
| Party XP | 4–8 | 15 | Percent added to the eligible PvE battle XP pool before distribution. |
| Bench training | 3–6 | 10 | Percentage points added to the existing bench XP share. |
| Daily RAM capacity | 5–10 | 10 | Additional RAM that can be earned per UTC day during a confirmed 24-hour body commitment. |
| Favor | 4–10 when crafted | 20 | Points on the wild encounter weighting curve. Local wild rolls also use Favor for traits. The starter quest gift grants a fixed +1. |
| Rare encounters | 6–12 | 20 | Points on the rare-encounter weighting curve for eligible species in the current zone and time segment. |
| Material find | 5–12 | 20 | Relative percent increase to each material roll. |
| Movement speed | 2–5 | 10 | Percent added to movement speed through the existing wearable movement source. |
| Quiet travel | 8–15 | 25 | Percent reduction in the chance that a travel check starts an encounter. |
| Field healing | 5–12 | 20 | Percent added to eligible field-item healing, bounded by the recipient’s maximum HP. |
| Capture stability | 3–8 | 15 | Percent added to capture stability. |
| Capture band width | 3–8 | 15 | Percent added to the capture band width. |
| Capture time | 3–8 | 15 | Percent added to the capture time allowance. |
| Capture lock rate | 3–8 | 15 | Percent added to the capture lock rate. |
| Scan | 1–2 | 2 | Scanner tier. Wearables use the highest equipped tier. |
| Craftsmanship | 8–16 | 25 | Percent chance to roll strength twice and keep the higher value when crafting a base item or adding a modifier. |

Equipping another item in the same slot replaces the previous source, including legacy capture gear. The server records combat bonuses at encounter start for the current battle. Active and benched XP support applies in eligible PvE rewards. Owning extra copies adds no bonuses.

Quiet travel acts at the overworld encounter check. For online battles, the authority then selects a species from the current zone and time segment using the equipped Discovery bonuses. The authoritative trait roll uses its own configuration. Capture effects apply to capture checks, and Training effects apply to PvE rewards.

A body piece with daily RAM capacity shows the exact bonus and asks for a 24-hour commitment before equipping. The server enforces the lock across devices and through the legacy equipment screen. The head slot stays available between battles. At expiry the daily limit returns to 100 and the player can renew the commitment. Previously earned RAM stays on the profile and counts against that UTC day’s allowance.

## Modifier crafting

The Devnet upgrade path uses an explicit feature switch. Slot 1 costs 4 Refined and 1 Pristine from the item’s primary family. Slot 2 costs 8 Refined, 2 Pristine and 1 Resonant. Choose a pool, then roll uniformly among its eligible effects. An item cannot roll its innate effect again or repeat the other modifier. Each eligible effect uses the range in the table above.

Equip the Salvage Foreman’s Helm or Salvage Mesh Bib with Craftsmanship while working on a different item. A total of 16 Craftsmanship gives each new strength roll a 16% chance of taking the higher of two results from the same range. Costs and effect-selection odds stay fixed. The perk is innate on these two recipes. Existing items keep their original effects.

The choice of pool gives the player control over the purpose of a roll. A trainer building for capture can spend a rare ingredient knowing every eligible result helps capture. RAID’s Forge offers a related design reference in its charms, which let players favor particular substats during crafting. [RAID Forge guide](https://raid-support.plarium.com/hc/en-us/articles/360017969879-Guide-Forge)

- **Training** includes Party XP, Bench training.
- **Expedition** includes Movement speed, Quiet travel, Field healing.
- **Prospecting** includes Material find, Favor, Rare encounters.
- **Capture** includes Capture stability, Capture band width, Capture time, Capture lock rate.

Unequip the item before modifying it. The first successful modifier converts the same instance to a Metaplex Core asset. Clearing one slot costs one Pick and 15 available RAM and keeps the adjacent slot, innate effect and NFT identity. Filling the cleared slot is a new craft. Picks, RAM and materials are debited from the authenticated profile. A pending craft reserves one roll for that item and can be resumed from another device using the original linked wallet. The item can be equipped again after finalization.

The upgrade pilot holds the asset on its linked wallet with a Core freeze delegate. External transfer and ownership reconciliation are future rollout work. Luminarian cargo also stays disabled until its price, published odds, VRF draw, delivery and refund rules are configured and tested together.

## Appearance

Author one back, main and optional foreground part per item for each supported pose. The compositor draws body back, head back, the player, body main, head main, body foreground and head foreground on the original billboard. For the headband, the tie can sit behind the head while the band crosses the forehead. A high collar can cross the band in the body foreground layer. This fixed order lets artists reuse either piece with every other item.

The 20 prototype sheets cover 36 registered Bonky frames at 24 × 24 pixels, including four facings, movement, jumping and squatting. The world billboard and profile turntable use the same composite. Pose changes reuse the loadout texture and the original frame’s pivot and pixels per unit. Custom presentation clips without authored equipment frames retain their original art.

![The base player, Tidebound Headband, high-collar coat and both items together in front, side, back and squat poses](EquipmentLayeringExample.png)

## Persistence and verification

The service resolves the signed-in identity to a player profile and checks the client’s expected profile ID before performing a workbench action. A profile lock serializes spends. A repeated request ID with the same inputs returns its original result, and a terminal battle has one drop receipt. Returning to a recovered profile uses its existing inventory. A public hub card exposes equipped definition IDs alongside the existing public card fields.

`equipment_command` also takes two drop actions (migration `20261130020000_inventory_discard`):
- `discard` drops one piece. The piece must be unequipped, off-chain, unlocked, not a quest reward, and have no unconfirmed chain operation.
- `discard_material` drops an affinity, grade and quantity.

Both share the request-ID replay, are refused during a battle, and write an audit row with a snapshot of what was dropped.

The [profile equipment regression suite](../../../Supabase/tests/player_equipment_v1.sql) exercises the database functions with two profiles. The [release catalog](../../../Assets/Resources/Equipment/Catalog.json) records sources, ranges, pools, grade odds and recipe quantities. Run `python tools/equipment/check_catalog.py` to compare the database seed with that catalog and the shipped wild encounter roster. The [original concept](PLAYER_EQUIPPABLES_CONCEPT_v1.md) gives the visual rationale and cargo design.
