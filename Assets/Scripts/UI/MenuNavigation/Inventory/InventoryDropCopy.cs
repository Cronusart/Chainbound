namespace SignalJam.UI.MenuNavigation
{
    /// <summary>
    /// Player-facing lines for permanent drops: the confirm prompt, the done line, and one reason per refusal code
    /// that InventoryDropPolicy or the server can return.
    /// </summary>
    public static class InventoryDropCopy
    {
        public const string HoldHint = "Hold A to drop";
        public const string PressHint = "Press A to drop";
        public const string KeepHolding = "Keep holding A";
        public const string StepHint = "Left/Right: 1   Up/Down: 10";
        public const string JustOne = "Just this one";

        /// <summary>The line under the drop quantity: "of 12".</summary>
        public static string OfMax(int max)
        {
            return $"of {System.Math.Max(1, max)}";
        }

        public static string Confirm(string displayName, int quantity)
        {
            return $"Drop {Amount(displayName, quantity)}? It's gone for good.";
        }

        /// <summary>Also used for a replayed retry: the first attempt already went through, with the same result.</summary>
        public static string Dropped(string displayName, int quantity)
        {
            return $"Dropped {Amount(displayName, quantity)}.";
        }

        /// <param name="code">The refusal code (item_equipped, move_locked, ...).</param>
        /// <param name="fallbackMessage">A player-facing reason the source already wrote, used for unknown codes.</param>
        /// <param name="equippedOn">For move_equipped: the Chainling the move is on.</param>
        public static string Refusal(string code, string fallbackMessage = "", string equippedOn = "")
        {
            switch ((code ?? "").Trim())
            {
                case "item_not_discardable":
                    return "Quest items and keepsakes stay in your bag.";
                case "item_equipped":
                    return "Take it off first. Equipped gear can't be dropped.";
                case "item_on_chain":
                    return "This piece lives on-chain, so it can't be dropped here.";
                case "item_locked":
                    return "This piece is locked for now. Try again later.";
                case "equipment_craft_pending":
                    return "Finish this piece's Workbench edit first.";
                case "item_not_in_inventory":
                case "item_not_owned":
                case "move_not_owned":
                case "unknown_item":
                    return "That's no longer in your bag. Refresh and try again.";
                case "insufficient_materials":
                case "invalid_quantity":
                    return "You don't have that many.";
                case "move_equipped":
                    return string.IsNullOrWhiteSpace(equippedOn)
                        ? "Unequip this move first."
                        : $"Unequip this move from {equippedOn.Trim()} first.";
                case "move_locked":
                    return "This move is held in escrow.";
                case "move_on_chain":
                    return "Stamped moves can't be dropped.";
                case "move_bound":
                    return "Bound moves can't be dropped.";
                case "move_stamp_pending":
                    return "This move is being stamped. Wait for it to finish.";
                case "inventory_locked_during_battle":
                case "equipment_locked_during_battle":
                    return "Finish your battle first.";
                case "request_conflict":
                    return "That drop changed mid-send. Refresh and try again.";
                case "workbench_offline":
                    return "Connect to drop Workbench materials and gear.";
                default:
                    return string.IsNullOrWhiteSpace(fallbackMessage)
                        ? "Couldn't drop that. Check the connection and try again."
                        : fallbackMessage.Trim();
            }
        }

        private static string Amount(string displayName, int quantity)
        {
            string name = string.IsNullOrWhiteSpace(displayName) ? "this item" : displayName.Trim();
            return quantity > 1 ? $"{quantity} × {name}" : name;
        }
    }
}
