using System;
using System.Collections.Generic;
using UnityEngine;

namespace Chainbound.Combat
{
    /// <summary>
    /// RAM-priced cosmetic offers an NPC can make, such as Rog's variant (skin) of the player's starter. Each offer is one
    /// species' variant at a RAM price, behind a release switch: an offer whose skin doesn't exist on chain yet stays
    /// unreleased, and the NPC says so instead of selling it. Skins are wallet-owned (Ownership Spine), so ownership comes
    /// from the wallet's cosmetics, never from this asset.
    /// </summary>
    [CreateAssetMenu(fileName = "StarterVariantOffers", menuName = "Chainbound/Economy/Offer Catalog")]
    public sealed class OfferCatalogSO : ScriptableObject
    {
        [Serializable]
        public sealed class Offer
        {
            [Tooltip("Stable id, e.g. starter_variant_kitsauto.")]
            public string offerId = "";
            [Tooltip("Species the offer is for (the player's starter), e.g. kitsauto.")]
            public string speciesId = "";
            [Tooltip("Cosmetic id of the variant in the wallet's cosmetics. Empty until the skin exists.")]
            public string variantId = "";
            [Tooltip("Shown in dialogue, e.g. KITSAUTO 'NIGHT SHIFT'.")]
            public string displayName = "";
            [Min(1)] public int ramPrice = 1000;
            [Tooltip("On once the skin exists on chain and can be bought. Off: the NPC says it isn't ready.")]
            public bool released;
        }

        [SerializeField] private Offer[] offers = Array.Empty<Offer>();

        public IReadOnlyList<Offer> Offers => offers ?? Array.Empty<Offer>();

        /// <summary>The offer for <paramref name="speciesId"/> (case-insensitive), or null.</summary>
        public Offer ForSpecies(string speciesId)
        {
            if (string.IsNullOrWhiteSpace(speciesId))
                return null;
            foreach (Offer offer in Offers)
            {
                if (offer != null && string.Equals(offer.speciesId, speciesId.Trim(), StringComparison.OrdinalIgnoreCase))
                    return offer;
            }

            return null;
        }

        /// <summary>The offer with <paramref name="offerId"/>, or null.</summary>
        public Offer ById(string offerId)
        {
            if (string.IsNullOrWhiteSpace(offerId))
                return null;
            foreach (Offer offer in Offers)
            {
                if (offer != null && string.Equals(offer.offerId, offerId.Trim(), StringComparison.OrdinalIgnoreCase))
                    return offer;
            }

            return null;
        }
    }
}
