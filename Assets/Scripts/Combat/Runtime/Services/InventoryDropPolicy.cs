using System;

namespace Chainbound.Combat
{
    /// <summary>Whether a drop may be sent, how many units it may take, and how firm the confirm must be.</summary>
    public readonly struct InventoryDropVerdict
    {
        public InventoryDropVerdict(string error, int maxQuantity, bool holdToConfirm)
        {
            Error = error ?? "";
            MaxQuantity = Math.Max(0, maxQuantity);
            HoldToConfirm = holdToConfirm;
        }

        public bool Allowed => Error.Length == 0;

        /// <summary>The code the server would answer with (item_equipped, move_locked, ...); empty when allowed.</summary>
        public string Error { get; }

        /// <summary>The most units this drop may take: the stepper's ceiling. 1 for single pieces.</summary>
        public int MaxQuantity { get; }

        /// <summary>True when the confirm needs A held while the pencil circle draws in.</summary>
        public bool HoldToConfirm { get; }
    }

    /// <summary>
    /// Client pre-check for permanent drops. It mirrors the rules in profile_discard_inventory_tx and equipment_command
    /// (same codes, same order) so the screen can explain a refusal before sending. The server still decides: it also
    /// refuses locked and quest-reward wearables and moves with a stamp in flight, which the client cannot see.
    /// A firm hold-to-confirm guards rare and better gear, Pristine and Resonant materials, Known moves and the last
    /// units of a stack.
    /// </summary>
    public static class InventoryDropPolicy
    {
        /// <summary>The edge functions' quantity ceiling.</summary>
        public const int MaxQuantity = 999999;

        /// <param name="equipped">The item sits in a capture-gear slot: it keeps its last unit.</param>
        public static InventoryDropVerdict ForBagItem(
            MenuInventoryItemStack stack,
            PlayerItemDefinition definition,
            bool equipped,
            int quantity)
        {
            if (stack == null || stack.quantity <= 0)
                return Refuse("item_not_in_inventory");
            bool quest = definition != null
                ? definition.category == PlayerItemCategory.Quest
                : string.Equals((stack.categoryKey ?? "").Trim(), PlayerItemCategoryKeys.Quest, StringComparison.OrdinalIgnoreCase);
            if (quest || stack.ownershipKind != PlayerItemOwnershipKind.ProfileStack || !string.IsNullOrWhiteSpace(stack.coreAssetId))
                return Refuse("item_not_discardable");

            int max = Math.Min(stack.quantity - (equipped ? 1 : 0), MaxQuantity);
            if (max < 1)
                return Refuse("item_equipped");
            if (quantity < 1 || quantity > stack.quantity)
                return new InventoryDropVerdict("invalid_quantity", max, false);
            if (equipped && quantity >= stack.quantity)
                return new InventoryDropVerdict("item_equipped", max, false);
            return new InventoryDropVerdict("", max, quantity >= stack.quantity);
        }

        public static InventoryDropVerdict ForMove(MenuMoveItem move)
        {
            if (move == null || string.IsNullOrWhiteSpace(move.moveItemId))
                return Refuse("move_not_owned");
            if (!string.IsNullOrWhiteSpace(move.equippedChainlingId) || move.equippedSlot >= 0)
                return Refuse("move_equipped");
            if (move.escrowLocked || move.locked)
                return Refuse("move_locked");
            if (move.tier != MoveTier.Known ||
                !string.IsNullOrWhiteSpace(move.exportedAssetId) ||
                !string.IsNullOrWhiteSpace(move.stampOperationId))
            {
                return Refuse("move_on_chain");
            }

            if (move.bindSealed || !string.IsNullOrWhiteSpace(move.bindOperationId))
                return Refuse("move_bound");
            return new InventoryDropVerdict("", 1, true);
        }

        public static InventoryDropVerdict ForMaterial(string grade, int owned, int quantity)
        {
            if (owned < 1)
                return Refuse("insufficient_materials");
            int max = Math.Min(owned, MaxQuantity);
            if (quantity < 1 || quantity > MaxQuantity)
                return new InventoryDropVerdict("invalid_quantity", max, false);
            if (quantity > owned)
                return new InventoryDropVerdict("insufficient_materials", max, false);
            return new InventoryDropVerdict("", max, IsHighValueGrade(grade) || quantity >= owned);
        }

        /// <param name="rarity">The recipe's rarity (common ... legendary).</param>
        /// <param name="editPending">An on-chain edit of this piece is not confirmed yet.</param>
        public static InventoryDropVerdict ForWearable(EquipmentInstance item, string rarity, bool editPending)
        {
            if (item == null || string.IsNullOrWhiteSpace(item.instance_id))
                return Refuse("item_not_owned");
            if (item.equipped)
                return Refuse("item_equipped");
            if (!string.IsNullOrWhiteSpace(item.asset_address))
                return Refuse("item_on_chain");
            if (editPending)
                return Refuse("equipment_craft_pending");
            return new InventoryDropVerdict("", 1, IsHighValueRarity(rarity));
        }

        public static bool IsHighValueGrade(string grade)
        {
            string key = (grade ?? "").Trim().ToLowerInvariant();
            return key == "pristine" || key == "resonant";
        }

        public static bool IsHighValueRarity(string rarity)
        {
            string key = (rarity ?? "").Trim().ToLowerInvariant();
            return key == "rare" || key == "epic" || key == "legendary";
        }

        private static InventoryDropVerdict Refuse(string error) => new InventoryDropVerdict(error, 0, false);
    }
}
