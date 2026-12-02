using System;
using System.Collections.Generic;
using System.Globalization;
using Chainbound.Combat;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>Inventory category keys beyond the bag's own (<see cref="PlayerItemCategoryKeys"/>).</summary>
    public static class InventoryCategoryKeys
    {
        public const string Materials = "materials";
        public const string Moves = "moves";
        public const string Workbench = "workbench";

        /// <summary>Lowercases and maps legacy or unknown keys the way the bag does (unknown → field).</summary>
        public static string Normalize(string categoryKey)
        {
            string key = (categoryKey ?? "").Trim().ToLowerInvariant();
            if (key == Materials || key == Moves || key == Workbench)
                return key;
            return PlayerItemCategoryKeys.TryParse(key, out PlayerItemCategory category)
                ? PlayerItemCategoryKeys.ToKey(category)
                : PlayerItemCategoryKeys.Field;
        }
    }

    /// <summary>Builds one category's rows from cached state; it never fetches.</summary>
    public interface IInventoryCategorySource
    {
        List<InventoryEntry> BuildEntries(string categoryKey);
    }

    /// <summary>Bag stacks of one category. Equipped utility gear is listed with an EQUIPPED chip.</summary>
    public sealed class BagCategorySource : IInventoryCategorySource
    {
        private readonly Func<InventorySnapshot> bag;
        private readonly Func<MenuInventoryItemStack, PlayerItemDefinition> resolve;
        private readonly Func<string, bool> isEquipped;

        public BagCategorySource(
            Func<InventorySnapshot> bag,
            Func<MenuInventoryItemStack, PlayerItemDefinition> resolve,
            Func<string, bool> isEquipped)
        {
            this.bag = bag ?? (() => null);
            this.resolve = resolve ?? (_ => null);
            this.isEquipped = isEquipped ?? (_ => false);
        }

        public List<InventoryEntry> BuildEntries(string categoryKey)
        {
            var entries = new List<InventoryEntry>();
            List<MenuInventoryItemStack> stacks = bag()?.stacks;
            if (stacks == null)
                return entries;

            string wanted = InventoryCategoryKeys.Normalize(categoryKey);
            foreach (MenuInventoryItemStack stack in stacks)
            {
                if (stack == null || stack.quantity <= 0 || string.IsNullOrWhiteSpace(stack.itemId))
                    continue;
                if (InventoryCategoryKeys.Normalize(stack.categoryKey) != wanted)
                    continue;
                entries.Add(InventoryEntry.ForBagItem(stack, resolve(stack), isEquipped(stack.itemId)));
            }

            // Equipped gear first; the rest keep the bag's order.
            return StableGroup(entries, entry => entry.Equipped ? 0 : 1);
        }

        internal static List<InventoryEntry> StableGroup(List<InventoryEntry> entries, Func<InventoryEntry, int> group)
        {
            var indexed = new List<KeyValuePair<int, InventoryEntry>>(entries.Count);
            for (int i = 0; i < entries.Count; i++)
                indexed.Add(new KeyValuePair<int, InventoryEntry>(i, entries[i]));
            indexed.Sort((a, b) =>
            {
                int byGroup = group(a.Value).CompareTo(group(b.Value));
                return byGroup != 0 ? byGroup : a.Key.CompareTo(b.Key);
            });
            var sorted = new List<InventoryEntry>(entries.Count);
            foreach (KeyValuePair<int, InventoryEntry> pair in indexed)
                sorted.Add(pair.Value);
            return sorted;
        }
    }

    /// <summary>One row per owned material family and grade, in catalog family order, lowest grade first.</summary>
    public sealed class MaterialsCategorySource : IInventoryCategorySource
    {
        private readonly Func<EquipmentState> state;
        private readonly Func<EquipmentCatalog> catalog;

        public MaterialsCategorySource(Func<EquipmentState> state, Func<EquipmentCatalog> catalog)
        {
            this.state = state ?? (() => null);
            this.catalog = catalog ?? (() => null);
        }

        public List<InventoryEntry> BuildEntries(string categoryKey)
        {
            var entries = new List<InventoryEntry>();
            EquipmentMaterial[] materials = state()?.materials;
            if (materials == null)
                return entries;

            EquipmentFamily[] families = catalog()?.families;
            var owned = new List<EquipmentMaterial>();
            foreach (EquipmentMaterial material in materials)
            {
                if (material != null && material.quantity > 0 && !string.IsNullOrWhiteSpace(material.affinity))
                    owned.Add(material);
            }

            owned.Sort((a, b) =>
            {
                int byFamily = FamilyIndex(families, a.affinity).CompareTo(FamilyIndex(families, b.affinity));
                return byFamily != 0 ? byFamily : EquipmentGradeStyle.Rank(a.grade).CompareTo(EquipmentGradeStyle.Rank(b.grade));
            });
            foreach (EquipmentMaterial material in owned)
            {
                string name = FamilyName(families, material.affinity) + " · " + EquipmentGradeStyle.Label(material.grade);
                entries.Add(InventoryEntry.ForMaterial(material.affinity, material.grade, material.quantity, name));
            }

            return entries;
        }

        public static string FamilyName(EquipmentFamily[] families, string affinity)
        {
            if (families != null)
            {
                foreach (EquipmentFamily family in families)
                {
                    if (family != null && family.id == affinity && !string.IsNullOrWhiteSpace(family.name))
                        return family.name.Trim();
                }
            }

            return InventoryNames.Pretty(affinity);
        }

        private static int FamilyIndex(EquipmentFamily[] families, string affinity)
        {
            if (families != null)
            {
                for (int i = 0; i < families.Length; i++)
                {
                    if (families[i] != null && families[i].id == affinity)
                        return i;
                }
            }

            return int.MaxValue;
        }
    }

    /// <summary>Wearables (worn pieces first, head before body), then Core cosmetics from the bag as reference-only rows.</summary>
    public sealed class CosmeticsCategorySource : IInventoryCategorySource
    {
        private readonly Func<EquipmentState> state;
        private readonly BagCategorySource bag;

        public CosmeticsCategorySource(Func<EquipmentState> state, BagCategorySource bag)
        {
            this.state = state ?? (() => null);
            this.bag = bag;
        }

        public List<InventoryEntry> BuildEntries(string categoryKey)
        {
            var entries = new List<InventoryEntry>();
            EquipmentState current = state();
            if (current?.items != null)
            {
                foreach (EquipmentInstance item in current.items)
                {
                    if (item == null || string.IsNullOrWhiteSpace(item.instance_id))
                        continue;
                    EquipmentRecipe recipe = current.Recipe(item.definition_id);
                    string name = InventoryGearSlots.WearableName(current, item);
                    entries.Add(InventoryEntry.ForWearable(item, name, recipe?.rarity, HasPendingEdit(current, item.instance_id)));
                }

                entries = BagCategorySource.StableGroup(entries, entry =>
                    !entry.Equipped ? 2 : entry.Slot == "head" ? 0 : 1);
            }

            if (bag != null)
            {
                foreach (InventoryEntry cosmetic in bag.BuildEntries(PlayerItemCategoryKeys.Cosmetic))
                    entries.Add(InventoryEntry.ForCoreCosmetic(cosmetic.Row, cosmetic.Definition));
            }

            return entries;
        }

        private static bool HasPendingEdit(EquipmentState state, string instanceId)
        {
            if (state.pending_edits == null)
                return false;
            foreach (EquipmentCommand edit in state.pending_edits)
            {
                if (edit != null && edit.instance_id == instanceId)
                    return true;
            }

            return false;
        }
    }

    /// <summary>Owned moves: droppable Known moves first, then moves in a loadout, then Stamped moves; A to Z in each.</summary>
    public sealed class MovesCategorySource : IInventoryCategorySource
    {
        private readonly Func<MoveInventorySnapshot> snapshot;
        private readonly Func<string, string> moveName;

        public MovesCategorySource(Func<MoveInventorySnapshot> snapshot, Func<string, string> moveName)
        {
            this.snapshot = snapshot ?? (() => null);
            this.moveName = moveName ?? (_ => "");
        }

        public List<InventoryEntry> BuildEntries(string categoryKey)
        {
            var entries = new List<InventoryEntry>();
            List<MenuMoveItem> moves = snapshot()?.moves;
            if (moves == null)
                return entries;

            foreach (MenuMoveItem move in moves)
            {
                if (move == null || string.IsNullOrWhiteSpace(move.moveItemId))
                    continue;
                string name = moveName(move.moveId);
                entries.Add(InventoryEntry.ForMove(move, string.IsNullOrWhiteSpace(name) ? InventoryNames.Pretty(move.moveId) : name.Trim()));
            }

            entries.Sort((a, b) =>
            {
                int byGroup = Group(a).CompareTo(Group(b));
                return byGroup != 0 ? byGroup : string.Compare(a.DisplayName, b.DisplayName, StringComparison.OrdinalIgnoreCase);
            });
            return entries;
        }

        private static int Group(InventoryEntry entry) =>
            entry.Move.tier == MoveTier.Stamped ? 2 : entry.Equipped ? 1 : 0;
    }

    internal static class InventoryNames
    {
        /// <summary>"apprentices_cap" → "Apprentices Cap": a readable fallback when no display name is known.</summary>
        public static string Pretty(string id)
        {
            if (string.IsNullOrWhiteSpace(id))
                return "Unknown";
            string spaced = id.Trim().Replace('_', ' ').Replace('-', ' ');
            return CultureInfo.InvariantCulture.TextInfo.ToTitleCase(spaced.ToLowerInvariant());
        }
    }
}
