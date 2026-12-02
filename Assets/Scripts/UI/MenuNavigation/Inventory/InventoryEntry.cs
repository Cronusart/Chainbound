using Chainbound.Combat;

namespace SignalJam.UI.MenuNavigation
{
    public enum InventoryEntryKind
    {
        BagItem = 0,
        Material = 1,
        Wearable = 2,
        Move = 3,
    }

    /// <summary>
    /// One Inventory row, whatever its source. <see cref="Row"/> is the stack the screen's list binds and selects: the
    /// real stack for bag items, a stand-in for materials, wearables and moves, so list navigation, selection and row
    /// animation work the same for every category. Drop rules come from InventoryDropPolicy, fed the same facts the
    /// server checks.
    /// </summary>
    public sealed class InventoryEntry
    {
        public const string ChipEquipped = "EQUIPPED";
        public const string ChipInLoadout = "IN LOADOUT";
        public const string ChipKnown = "KNOWN";
        public const string ChipStamped = "STAMPED";
        public const string ChipOnChain = "ON-CHAIN";
        public const string ChipCore = "CORE";

        private InventoryEntry(InventoryEntryKind kind, MenuInventoryItemStack row)
        {
            Kind = kind;
            Row = row;
        }

        public InventoryEntryKind Kind { get; }

        /// <summary>The stack the list binds. Its itemId is unique across categories.</summary>
        public MenuInventoryItemStack Row { get; }

        public string Key => Row.itemId;
        public string DisplayName => Row.displayName;
        public int Quantity => Row.quantity;
        public string CategoryKey => Row.categoryKey;

        /// <summary>Row chip text (EQUIPPED, IN LOADOUT, KNOWN, ...); empty for none.</summary>
        public string Chip { get; private set; } = "";

        /// <summary>Worn, slotted or in a loadout.</summary>
        public bool Equipped { get; private set; }

        /// <summary>Shown for reference only: it cannot be used, equipped or dropped here (Core cosmetics).</summary>
        public bool InspectOnly { get; private set; }

        public PlayerItemDefinition Definition { get; private set; }

        public string Affinity { get; private set; } = "";
        public string Grade { get; private set; } = "";

        /// <summary>1 raw, 2 refined, 3 pristine, 4 resonant; 0 when unknown.</summary>
        public int GradeRank { get; private set; }

        public EquipmentInstance Wearable { get; private set; }
        public string Rarity { get; private set; } = "";
        public string Slot { get; private set; } = "";
        public bool EditPending { get; private set; }

        public MenuMoveItem Move { get; private set; }

        /// <summary>The bag stack for a bag item; null for the other kinds.</summary>
        public MenuInventoryItemStack Stack => Kind == InventoryEntryKind.BagItem ? Row : null;

        public InventoryDropVerdict Drop(int quantity)
        {
            switch (Kind)
            {
                case InventoryEntryKind.BagItem:
                    return InventoryDropPolicy.ForBagItem(Row, Definition, Equipped, quantity);
                case InventoryEntryKind.Material:
                    return InventoryDropPolicy.ForMaterial(Grade, Row.quantity, quantity);
                case InventoryEntryKind.Wearable:
                    return InventoryDropPolicy.ForWearable(Wearable, Rarity, EditPending);
                default:
                    return InventoryDropPolicy.ForMove(Move);
            }
        }

        public InventoryDiscardRequest DropRequest(int quantity)
        {
            switch (Kind)
            {
                case InventoryEntryKind.BagItem:
                    return InventoryDiscardRequest.BagItem(Row.itemId, quantity);
                case InventoryEntryKind.Material:
                    return InventoryDiscardRequest.Material(Affinity, Grade, quantity);
                case InventoryEntryKind.Wearable:
                    return InventoryDiscardRequest.Wearable(Wearable?.instance_id);
                default:
                    return InventoryDiscardRequest.Move(Move?.moveItemId);
            }
        }

        public static InventoryEntry ForBagItem(MenuInventoryItemStack stack, PlayerItemDefinition definition, bool equipped)
        {
            bool core = !string.IsNullOrWhiteSpace(stack.coreAssetId) || stack.ownershipKind == PlayerItemOwnershipKind.CoreCollectible;
            return new InventoryEntry(InventoryEntryKind.BagItem, stack)
            {
                Definition = definition,
                Equipped = equipped,
                Chip = equipped ? ChipEquipped : core ? ChipCore : "",
            };
        }

        /// <summary>A Core cosmetic shown among the wearables: reference only.</summary>
        public static InventoryEntry ForCoreCosmetic(MenuInventoryItemStack stack, PlayerItemDefinition definition)
        {
            InventoryEntry entry = ForBagItem(stack, definition, false);
            entry.InspectOnly = true;
            entry.Chip = ChipCore;
            return entry;
        }

        public static InventoryEntry ForMaterial(string affinity, string grade, int quantity, string displayName)
        {
            string a = (affinity ?? "").Trim();
            string g = (grade ?? "").Trim();
            return new InventoryEntry(InventoryEntryKind.Material, Stand(
                "material:" + a + ":" + g, quantity, InventoryCategoryKeys.Materials, displayName))
            {
                Affinity = a,
                Grade = g,
                GradeRank = EquipmentGradeStyle.Rank(g),
            };
        }

        public static InventoryEntry ForWearable(EquipmentInstance item, string displayName, string rarity, bool editPending)
        {
            bool onChain = !string.IsNullOrWhiteSpace(item.asset_address);
            return new InventoryEntry(InventoryEntryKind.Wearable, Stand(
                "wearable:" + item.instance_id, 1, PlayerItemCategoryKeys.Cosmetic, displayName))
            {
                Wearable = item,
                Rarity = (rarity ?? "").Trim(),
                Slot = (item.slot ?? "").Trim(),
                Equipped = item.equipped,
                EditPending = editPending,
                Chip = item.equipped ? ChipEquipped : onChain ? ChipOnChain : "",
            };
        }

        public static InventoryEntry ForMove(MenuMoveItem move, string displayName)
        {
            bool inLoadout = !string.IsNullOrWhiteSpace(move.equippedChainlingId) || move.equippedSlot >= 0;
            return new InventoryEntry(InventoryEntryKind.Move, Stand(
                "move:" + move.moveItemId, 1, InventoryCategoryKeys.Moves, displayName))
            {
                Move = move,
                Equipped = inLoadout,
                Chip = inLoadout ? ChipInLoadout : move.tier == MoveTier.Stamped ? ChipStamped : ChipKnown,
            };
        }

        private static MenuInventoryItemStack Stand(string key, int quantity, string category, string displayName) =>
            new MenuInventoryItemStack
            {
                itemId = key,
                quantity = quantity,
                categoryKey = category,
                displayName = displayName ?? "",
                ownershipKind = PlayerItemOwnershipKind.ProfileStack,
            };
    }
}
