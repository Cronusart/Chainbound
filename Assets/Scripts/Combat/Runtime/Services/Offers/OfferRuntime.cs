using System;
using System.Collections.Generic;
using System.Threading.Tasks;
using UnityEngine;

namespace Chainbound.Combat
{
    /// <summary>
    /// Where offers are bought and whether one is owned or live. Release builds always use the unavailable service and
    /// the wallet's cosmetics; Editor and development builds can force offers live with a simulated purchase so every
    /// branch of an offer can be played (PlayerMenuDevConfigSO.forceLiveOffers).
    /// </summary>
    public static class OfferRuntime
    {
        private static IOfferPurchaseService purchases = new UnavailableOfferPurchaseService();
        private static readonly HashSet<string> ownedVariantIds = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        private static readonly HashSet<string> devOwnedOfferIds = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        private static bool forceLive;

        public static IOfferPurchaseService Purchases => purchases;

        /// <summary>Dev override is on: offers count as released and purchases are simulated.</summary>
        public static bool ForceLive => forceLive;

        /// <summary>Released (or forced live in a dev build) and the purchase service can sell it.</summary>
        public static bool IsLive(OfferCatalogSO.Offer offer)
        {
            return offer != null && (offer.released || forceLive) && purchases.IsPurchasable(offer);
        }

        /// <summary>The variant is in the wallet's cosmetics (last ownership read), or a dev purchase granted it this session.</summary>
        public static bool IsOwned(OfferCatalogSO.Offer offer)
        {
            if (offer == null)
                return false;
            return (!string.IsNullOrWhiteSpace(offer.variantId) && ownedVariantIds.Contains(offer.variantId.Trim()))
                   || devOwnedOfferIds.Contains(offer.offerId ?? "");
        }

        /// <summary>
        /// Reads the wallet's cosmetics so <see cref="IsOwned"/> is current. Failures keep the last known set: ownership
        /// is a display check here, never a gate on anything paid.
        /// </summary>
        public static async Task RefreshOwnershipAsync(ICosmeticInventoryService service, string playerProfileId, string walletAddress)
        {
            if (service == null || string.IsNullOrWhiteSpace(walletAddress))
                return;
            try
            {
                IReadOnlyList<string> owned = await service.FetchOwnedCosmeticIdsAsync(playerProfileId, walletAddress);
                ownedVariantIds.Clear();
                if (owned == null)
                    return;
                foreach (string id in owned)
                {
                    if (!string.IsNullOrWhiteSpace(id))
                        ownedVariantIds.Add(id.Trim());
                }
            }
            catch (Exception ex)
            {
                Debug.LogWarning("[OfferRuntime] Couldn't read the wallet's cosmetics: " + ex.Message);
            }
        }

        /// <summary>Records owned cosmetic ids read elsewhere (e.g. the Chainlings style panel).</summary>
        public static void ReportOwnedCosmetics(IEnumerable<string> cosmeticIds)
        {
            ownedVariantIds.Clear();
            if (cosmeticIds == null)
                return;
            foreach (string id in cosmeticIds)
            {
                if (!string.IsNullOrWhiteSpace(id))
                    ownedVariantIds.Add(id.Trim());
            }
        }

#if UNITY_EDITOR || DEVELOPMENT_BUILD
        /// <summary>Editor and development builds only: offers count as released and <paramref name="service"/> sells them.</summary>
        public static void InstallDevOverride(IOfferPurchaseService service)
        {
            forceLive = service != null;
            purchases = service ?? new UnavailableOfferPurchaseService();
        }

        /// <summary>Editor and development builds only: a simulated purchase owns the offer for this session.</summary>
        public static void GrantForDev(OfferCatalogSO.Offer offer)
        {
            if (offer != null && !string.IsNullOrWhiteSpace(offer.offerId))
                devOwnedOfferIds.Add(offer.offerId.Trim());
        }
#endif

        public static void ResetForTests()
        {
            purchases = new UnavailableOfferPurchaseService();
            forceLive = false;
            ownedVariantIds.Clear();
            devOwnedOfferIds.Clear();
        }
    }
}
