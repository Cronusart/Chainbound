# Inventory: equipment categories, drops and retry-safe use

Status: implemented 2026-12-01/02. Commits:
- `706cd3b2`: backend (retry-safe item use, discards).
- `02a13509`: the equipment client.
- `58d33981`: inventory art.
- `285641fb`: the inventory client.

Prefab: `Assets/Prefabs/UI/PlayerMenu/InventoryView.prefab`. Screen: `Assets/Scripts/UI/MenuNavigation/Inventory/`.
Related: [use and inspect ceremonies](INVENTORY_USE_POPUP_CEREMONIES.md),
[equipment and the Workbench](../Economy/PLAYER_EQUIPMENT_WORKBENCH_v1.md),
[item catalog](../Economy/PLAYER_ITEM_CATALOG_AND_INVENTORY_v1.md).

## The idea

Everything the player owns shows in the one Inventory list:
- consumables and capture tools;
- the gear they wear;
- crafting materials;
- moves.

Any of these can be dropped for good, behind one confirm ceremony. The server enforces every rule, and a dropped or
used item can never be applied twice, even after a timeout and a retry.

## Categories

The rail order comes from `Assets/Data/UI/InventoryCategoryCatalog.asset` (`InventoryCategoryCatalogSO`; built-in
defaults apply without it). Each category names its row source:

| Category | Source | Rows |
|---|---|---|
| Field, Capture, Utility, Favor, Bindery, Archive, Quest | Bag | Item stacks from `profile_get_item_inventory`. Utility holds scanners and rigs; equipped utility gear shows an EQUIPPED chip. |
| Cosmetics | Cosmetics | Wearables from `EquipmentWorkbench`: icon, rarity, slot, effect, and an EQUIPPED or ON-CHAIN chip. Core cosmetics are inspect-only. |
| Materials | Materials | One row per owned material family and grade: the family portrait, grade pips (1–4, so grade never rests on colour alone) and the owned count. |
| Moves | Moves | Owned moves from `IMoveInventoryProvider` (`MenuMoveItem`), with tier and loadout chips. Read and drop only; equipping moves stays in the Chainling dossier. |
| Workbench | Workbench | Shown once the profile has unlocked the Workbench. Confirming it opens `EquipmentWorkbenchPanel` (recipes and modifiers) instead of a list. |

`InventoryEntry` is the row model. It holds the kind, the row stack and the chip, and its `Drop(qty)` asks the drop
policy. Each category kind has an `IInventoryCategorySource` in `InventoryCategorySources.cs`.

## Detail panel

Player-facing lines replace the old `id:` / `qty:` debug text:

- **Material:** the family portrait with the grade overlay. The body holds the grade, the owned count and "Drops from"
  (up to four of the family's species); the meta line holds "Crafts into" (up to three recipes that use the family).
  The actions panel's prompt carries "Craft and modify at the Workbench", so the detail doesn't repeat it.
- **Fit:** the detail name shrinks 26 → 18 and the body and meta 22 → 16 before the ellipsis; row names shrink 28 → 21.
  Every catalog item, wearable and material name fits its row and the detail header at 20:9, 16:9 and 21:9.
- **Wearable:** rarity, slot, effect (`EquipmentWorkbench.DisplayEffect`) and the chip.
- **Move:** tier and loadout.
- **Equip:** Equip on a wearable or utility gear names what it replaces ("Equip replaces your Apprentice's Cap.",
  `InventoryGearSlots`). Utility gear and wearables share the head and body slots, and the server unequips the other
  kind when one goes on.

### The equip jump

A successful equip switches to the Profile tab (`PlayerMenuController.SwitchToTab` with a `PlayerMenuTabRequest`):

- The Academy ID card slams a NEW stamp on that gear chip, and the pencil circles it.
- The focus line reads "Now wearing Signal Visor. Apprentice's Cap is back in your bag."
- B pops back to the same Inventory row.

## Grade presentation

`EquipmentGradeStyle` (Combat.Runtime) owns the grade labels and two inks per grade, shared with the post-battle
spoils:

| Grade | Paper ink (dossier surfaces) | Screen ink (dark surfaces) |
|---|---|---|
| Raw | #374E4A | #9BABB2 |
| Refined | #239063 | #1EBC73 |
| Pristine | #4D65B4 | #4D9BE6 |
| Resonant | #6B3E75 | #A884F3 |

Art (64 × 64, Resurrect 64 only, checked by `InventoryArtPaletteTests`) lives under
`Assets/Sprites/UI/PlayerMenu/Inventory/`:

- **Material portraits:** `Materials/material_<affinity>.png`.
- **Grade overlays:** `Materials/Grades/grade_{raw,refined,pristine,resonant}.png`. They grow with the grade: chipped
  corners, then a frame, then sparkles, then a ring. Plus a 9 × 9 `grade_pip.png` that the UI tints.
- **Wearable icons:** `Wearables/wearable_<definition_id>.png`, baked from the worn garment by
  `tools/equipment/bake_appearance.py`.

`Assets/Data/UI/EquipmentPresentationCatalog.asset` maps families, grades and wearables to this art. The
`MaterialIcons` TMP sprite asset (`Assets/Resources/Sprite Assets/`) lets spoils lines inline a material's portrait.

## Dropping

### The confirm ceremony

Drop opens the popup's DropConfirm mode (`InventoryItemUsePopupController`):

- **Quantity:** a big number with "of 12", or "Just this one" for a single piece.
- **Stepping:** D-pad left/right steps by 1 and up/down by 10. Touch has − and + (96 × 96) and MAX (200 × 88). These
  buttons are pointer-only, so A never presses them.
- **Hint:** "Press A to drop", or "Hold A to drop" for a firm confirm. A firm confirm needs A held for 1.1 s while the
  red pencil circle draws in round the hint ("Keep holding A"). A pointer held on confirm counts as well.

Firm confirms guard:
- rare, epic and legendary gear;
- Pristine and Resonant materials;
- Known moves;
- a drop that takes the whole stack.

Results and refusals show as popup notices: "Dropped 5 × Chainling Patch.", or a refusal reason.

### Rules

`InventoryDropPolicy` (Combat.Runtime) mirrors the server's checks in the same order, so the screen can explain a
refusal before sending. The server still decides.

| Kind | Allowed when | Refusal codes |
|---|---|---|
| Bag item | A discardable `profile_stack` item, not Core-backed, 1 ≤ quantity ≤ stack. Equipped utility gear keeps its last unit. | `item_not_discardable`, `item_equipped`, `invalid_quantity`, `item_not_in_inventory` |
| Move | Known tier, owned, not in a loadout, not locked or in escrow, no export, stamp, bind or seal, and no stamp in flight | `move_equipped`, `move_locked`, `move_on_chain`, `move_bound`, `move_stamp_pending` |
| Material | Owned grade balance covers the quantity | `insufficient_materials`, `invalid_quantity` |
| Wearable | Not equipped, not on-chain (`asset_address`), no unconfirmed Workbench edit, not locked, not a quest reward | `item_equipped`, `item_on_chain`, `equipment_craft_pending`, `item_locked`, `item_not_discardable` |

Every code has a player line in `InventoryDropCopy.Refusal`, for example "Take it off first. Equipped gear can't be
dropped." or "Stamped moves can't be dropped." Any drop is refused during an active, capturing or interrupted battle
(`inventory_locked_during_battle`).

### Where a drop goes

`IInventoryDiscardService` (`InventoryDiscardService.cs`) routes each drop by kind:

- **Bag items and moves:** the edge function `profile_discard_inventory`, then `profile_discard_inventory_tx`. A bag
  drop answers with the refreshed bag.
- **Materials and wearables:** `profile_equipment`, then `equipment_command` actions `discard_material`
  (affinity, grade, quantity) and `discard` (instance). These share the Workbench's request ids and its pending-command
  recovery.
- **Offline or in the editor harness:** `StubInventoryDiscardService` drops bag items and moves locally. Workbench
  drops need the server ("Connect to drop Workbench materials and gear.").

### Server side

Migration `20261130020000_inventory_discard`:

- **Locking:** every drop takes the profile lock and checks for a replay before validating.
- **Audit:** every drop writes an audit row with a snapshot of what was dropped (`profile_inventory_discards`).
- **Bag items:** catalog items carry `discardable` (false for quest items, non-stack items and retired items).
- **Big Brain Book:** `big_brain_book` is seeded as a quest item that can never be dropped.
- **Moves:** a dropped Known move is snapshotted, marked `consumed_at` and deleted. The no-loadout check runs under the
  lock, because `loadouts.move_item_id` cascades on delete.

## Retry-safe use and drop

A timeout or crash must not use or drop an item twice:

- **Request keys:** `InventoryMutationJournal` keeps one request key per profile and intent (what is used or dropped,
  and on whom) in PlayerPrefs, saved on every write. A retry resends the same key.
- **When a key is dropped:** once the server has settled the request, any 2xx or 4xx answer except 408 and 429. Keys
  expire after 24 hours, so a stale one never replays an old result.
- **Item use:** migration `20261130010000_field_item_use_requests` (table `profile_item_use_requests`) makes
  `profile_use_field_item` replay the first result with `replayed: true`. A different item or target under the same key
  is `request_conflict`.
  - Revive heals `least(max, greatest(1, round_half_even(max × 0.5)))`, the same as the client's
    `FieldItemConfigSO.ResolveReviveHp`.
- **Drops:** `profile_inventory_discard_requests` gives drops the same replay. A replayed drop reports the original
  result, so the notice still reads "Dropped …".
- **Workbench commands:** these keep their own pending record in `EquipmentWorkbench` and forget it on any settled 4xx.

## Tests

| Test | Covers |
|---|---|
| `InventoryMutationJournalTests` | Keys per profile and intent, settled versus unknown answers, expiry |
| `InventoryDropPolicyTests` | Every rule and code, quantities, firm-confirm cases, copy for every code |
| `InventoryDiscardServiceTests` | Routing by kind, replay handling, stub behaviour |
| `InventoryCategorySourceTests` | Rows per category, chips, materials per grade |
| `InventoryDropCeremonyTests` | The stepper, MAX, the hold, notices, the retry staying in DropConfirm |
| `InventoryGearSlotsTests` | What an equip replaces and the Profile focus line |
| `EquipmentPresentationCatalogTests` | Art for every recipe, family and grade; the icon atlas on the palette |
| `PlayerMenuSwitchToTabTests` | The equip jump's guards |
| `InventoryViewTests`, `InventoryArtPaletteTests` | The view and the 64 × 64 palette-locked art |
| `PlayerMenuPhoneLayoutTests` | At 20:9, 16:9 and 21:9 canvases: the list frame clears the category rail and actions panel; the list area fills its panel (scrollbar, rows from the top, no dead band beside the detail); every catalog name fits its row and the detail header; the empty-list line fits its list (it auto-sizes 64 → 24) |
| `Supabase/tests/field_item_use_requests_v1.sql` | Replay, conflict, the revive clamp |
| `Supabase/tests/inventory_discard_v1.sql` | Each rule, other profiles, no double decrement, audit rows, loadouts intact, privileges |

## Not in this pass

- **Equipping moves from the Inventory:** it stays in the dossier.
- **Dropping Core/NFT-backed items:** they are inspect-only here.
- **A real server drop in a signed-in session:** not yet checked. It is permanent on the live backend, so the player
  picks the item.
