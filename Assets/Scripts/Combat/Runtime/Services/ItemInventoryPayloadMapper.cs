using System;
using System.Collections.Generic;

namespace Chainbound.Combat
{
    /// <summary>One bag stack as the item edge functions return it (buildItemInventoryPayload).</summary>
    [Serializable]
    public class ItemStackPayloadRow
    {
        public string item_id;
        public int quantity;
        public string core_asset_id;
        public string category;
        public string display_name;
    }

    /// <summary>Turns the bag payload that item use and item drops return into an <see cref="InventorySnapshot"/>.</summary>
    public static class ItemInventoryPayloadMapper
    {
        public static InventorySnapshot Build(
            ItemStackPayloadRow[] rows,
            long ramBalance,
            string cluster,
            string walletPublicKey,
            string fallbackWallet)
        {
            var snapshot = new InventorySnapshot
            {
                connectivity = MenuConnectivityState.Ready,
                ramBalance = ramBalance,
                cluster = FirstNonEmpty(cluster, "devnet"),
                walletPublicKey = FirstNonEmpty(walletPublicKey, fallbackWallet),
                stacks = new List<MenuInventoryItemStack>(),
                consumableIds = new List<string>(),
                cosmeticAssetIds = new List<string>(),
            };
            if (rows == null)
                return snapshot;

            for (int i = 0; i < rows.Length; i++)
            {
                ItemStackPayloadRow row = rows[i];
                if (row == null || string.IsNullOrWhiteSpace(row.item_id) || row.quantity <= 0)
                    continue;
                MenuInventoryItemStack stack = ResolveStack(row);
                snapshot.stacks.Add(stack);
                snapshot.consumableIds.Add(stack.itemId);
            }

            return snapshot;
        }

        public static MenuInventoryItemStack ResolveStack(ItemStackPayloadRow row)
        {
            string itemId = row.item_id.Trim();
            PlayerItemCatalogSeed.TryGet(itemId, out PlayerItemDefinition def);

            var ownership = PlayerItemOwnershipKind.ProfileStack;
            if (!string.IsNullOrWhiteSpace(row.core_asset_id))
                ownership = PlayerItemOwnershipKind.CoreCollectible;
            else if (def != null)
                ownership = def.ownershipKind;

            return new MenuInventoryItemStack
            {
                itemId = itemId,
                quantity = row.quantity,
                coreAssetId = (row.core_asset_id ?? "").Trim(),
                ownershipKind = ownership,
                categoryKey = !string.IsNullOrWhiteSpace(row.category)
                    ? row.category.Trim()
                    : def != null
                        ? PlayerItemCategoryKeys.ToKey(def.category)
                        : PlayerItemCategoryKeys.Field,
                displayName = !string.IsNullOrWhiteSpace(row.display_name)
                    ? row.display_name.Trim()
                    : def != null
                        ? def.displayName
                        : itemId,
                effectFamilyKey = def != null
                    ? PlayerItemCategoryKeys.ToKey(def.effectFamily)
                    : "",
            };
        }

        private static string FirstNonEmpty(string a, string b) => !string.IsNullOrWhiteSpace(a) ? a.Trim() : (b ?? "").Trim();
    }
}
