using System;
using System.Collections.Generic;
using Chainbound.Combat;
using UnityEngine;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>Where a category's rows come from.</summary>
    public enum InventoryCategorySourceKind
    {
        Bag = 0,
        Materials = 1,
        Cosmetics = 2,
        Moves = 3,
        /// <summary>Opens the Workbench panel instead of a list.</summary>
        Workbench = 4,
    }

    public enum InventoryCategoryVisibility
    {
        Always = 0,
        WhenWorkbenchUnlocked = 1,
    }

    /// <summary>
    /// The Inventory's categories in rail order: key, label, row source and when it shows. Without an asset, or with an
    /// empty list, <see cref="Defaults"/> applies.
    /// </summary>
    [CreateAssetMenu(fileName = "InventoryCategoryCatalog", menuName = "Chainbound/UI/Inventory Category Catalog")]
    public sealed class InventoryCategoryCatalogSO : ScriptableObject
    {
        [Serializable]
        public sealed class Category
        {
            public string key = "";
            public string label = "";
            public InventoryCategorySourceKind source;
            public InventoryCategoryVisibility visibility;

            public Category()
            {
            }

            public Category(string key, string label, InventoryCategorySourceKind source,
                InventoryCategoryVisibility visibility = InventoryCategoryVisibility.Always)
            {
                this.key = key;
                this.label = label;
                this.source = source;
                this.visibility = visibility;
            }
        }

        public static readonly IReadOnlyList<Category> Defaults = new List<Category>
        {
            new Category(PlayerItemCategoryKeys.Field, "Field", InventoryCategorySourceKind.Bag),
            new Category(PlayerItemCategoryKeys.Capture, "Capture", InventoryCategorySourceKind.Bag),
            new Category(PlayerItemCategoryKeys.Utility, "Utility", InventoryCategorySourceKind.Bag),
            new Category(PlayerItemCategoryKeys.Favor, "Favor", InventoryCategorySourceKind.Bag),
            new Category(PlayerItemCategoryKeys.Bindery, "Bindery", InventoryCategorySourceKind.Bag),
            new Category(PlayerItemCategoryKeys.Archive, "Archive", InventoryCategorySourceKind.Bag),
            new Category(PlayerItemCategoryKeys.Cosmetic, "Cosmetics", InventoryCategorySourceKind.Cosmetics),
            new Category(InventoryCategoryKeys.Materials, "Materials", InventoryCategorySourceKind.Materials),
            new Category(InventoryCategoryKeys.Moves, "Moves", InventoryCategorySourceKind.Moves),
            new Category(PlayerItemCategoryKeys.Quest, "Quest", InventoryCategorySourceKind.Bag),
            new Category(InventoryCategoryKeys.Workbench, "Workbench", InventoryCategorySourceKind.Workbench,
                InventoryCategoryVisibility.WhenWorkbenchUnlocked),
        };

        [SerializeField] private List<Category> categories = new List<Category>();

        public IReadOnlyList<Category> Categories => Resolve(this);

        /// <summary>The asset's categories, or <see cref="Defaults"/> when there is no asset or it lists none.</summary>
        public static IReadOnlyList<Category> Resolve(InventoryCategoryCatalogSO catalog) =>
            catalog != null && catalog.categories != null && catalog.categories.Count > 0 ? catalog.categories : Defaults;

        /// <summary>Rail keys in order, without the categories hidden right now.</summary>
        public static List<string> VisibleKeys(InventoryCategoryCatalogSO catalog, bool workbenchUnlocked)
        {
            var keys = new List<string>();
            foreach (Category category in Resolve(catalog))
            {
                if (category == null || string.IsNullOrWhiteSpace(category.key))
                    continue;
                if (category.visibility == InventoryCategoryVisibility.WhenWorkbenchUnlocked && !workbenchUnlocked)
                    continue;
                string key = InventoryCategoryKeys.Normalize(category.key);
                if (!keys.Contains(key))
                    keys.Add(key);
            }

            return keys;
        }

        public static string LabelFor(InventoryCategoryCatalogSO catalog, string categoryKey)
        {
            Category category = Find(catalog, categoryKey);
            return category != null && !string.IsNullOrWhiteSpace(category.label)
                ? category.label.Trim()
                : InventoryNames.Pretty(InventoryCategoryKeys.Normalize(categoryKey));
        }

        public static InventoryCategorySourceKind SourceFor(InventoryCategoryCatalogSO catalog, string categoryKey)
        {
            Category category = Find(catalog, categoryKey);
            return category != null ? category.source : InventoryCategorySourceKind.Bag;
        }

        private static Category Find(InventoryCategoryCatalogSO catalog, string categoryKey)
        {
            string key = InventoryCategoryKeys.Normalize(categoryKey);
            foreach (Category category in Resolve(catalog))
            {
                if (category != null && InventoryCategoryKeys.Normalize(category.key) == key)
                    return category;
            }

            return null;
        }
    }
}
