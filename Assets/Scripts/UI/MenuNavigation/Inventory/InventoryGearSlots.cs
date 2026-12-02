using System;
using Chainbound.Combat;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>
    /// Utility gear and wearables share the head and body slots, and equipping either kind takes the slot's holder
    /// off on the server: <c>capture_equip_utility_gear_service</c> unequips the worn wearable, and the
    /// <c>equipment_command</c> equip clears the capture utility row. So Equip says what it replaces, and the Profile
    /// line says where it went.
    /// </summary>
    public static class InventoryGearSlots
    {
        /// <summary>"head" or "body"; anything else is not a shared slot and returns "".</summary>
        public static string Normalize(string slot)
        {
            string value = (slot ?? "").Trim().ToLowerInvariant();
            return value == "head" || value == "body" ? value : "";
        }

        /// <summary>
        /// The name of what an equip into <paramref name="slot"/> takes off: the worn wearable, else the equipped
        /// utility gear. Empty when the slot is free or already holds the piece being equipped.
        /// </summary>
        /// <param name="wearables">The Workbench state (worn wearables), or null when it isn't loaded.</param>
        /// <param name="utilityItemId">The utility gear in that slot (capture loadout), or "".</param>
        /// <param name="utilityName">Its display name; the id is prettified when this is empty.</param>
        /// <param name="equippingInstanceId">The wearable being equipped, if it is one.</param>
        /// <param name="equippingItemId">The utility gear being equipped, if it is one.</param>
        public static string Replaced(
            string slot,
            EquipmentState wearables,
            string utilityItemId,
            string utilityName,
            string equippingInstanceId = "",
            string equippingItemId = "")
        {
            string key = Normalize(slot);
            if (key.Length == 0)
                return "";

            EquipmentInstance worn = wearables?.Equipped(key);
            if (worn != null && !string.IsNullOrWhiteSpace(worn.instance_id))
                return worn.instance_id == (equippingInstanceId ?? "") ? "" : WearableName(wearables, worn);

            string utility = (utilityItemId ?? "").Trim();
            if (utility.Length == 0 || string.Equals(utility, (equippingItemId ?? "").Trim(), StringComparison.OrdinalIgnoreCase))
                return "";
            return string.IsNullOrWhiteSpace(utilityName) ? InventoryNames.Pretty(utility) : utilityName.Trim();
        }

        /// <summary>The recipe's display name, else the prettified definition id.</summary>
        public static string WearableName(EquipmentState state, EquipmentInstance item)
        {
            if (item == null)
                return "";
            EquipmentRecipe recipe = state?.Recipe(item.definition_id);
            return recipe != null && !string.IsNullOrWhiteSpace(recipe.display_name)
                ? recipe.display_name.Trim()
                : InventoryNames.Pretty(item.definition_id);
        }

        public static string ReplacesLine(string replaced)
        {
            return $"Equip replaces your {(replaced ?? "").Trim()}.";
        }

        /// <summary>The Profile's focus line after an equip.</summary>
        public static string NowWearing(string name, string replaced)
        {
            string piece = string.IsNullOrWhiteSpace(name) ? "your gear" : name.Trim();
            return string.IsNullOrWhiteSpace(replaced)
                ? $"Now wearing {piece}."
                : $"Now wearing {piece}. {replaced.Trim()} is back in your bag.";
        }

        /// <summary>Player copy for a refused equip, by server code; <paramref name="fallback"/> otherwise.</summary>
        public static string EquipRefusal(string code, string fallback)
        {
            switch ((code ?? "").Trim())
            {
                case "body_slot_locked":
                    return "Your body slot is locked for now. Try again when the lock ends.";
                case "item_locked":
                    return "This piece is locked for now. Try again later.";
                case "equipment_locked_during_battle":
                    return "Finish your battle first.";
                case "active_bound_wallet_required":
                    return "Connect the wallet that holds this piece to wear it.";
                case "item_not_owned":
                    return "That's no longer in your bag. Refresh and try again.";
                case "time_authority_stale":
                    return "Network time is stale. Nothing changed; try again shortly.";
                default:
                    return string.IsNullOrWhiteSpace(fallback) ? "Couldn't change your gear. Try again." : fallback.Trim();
            }
        }
    }
}
