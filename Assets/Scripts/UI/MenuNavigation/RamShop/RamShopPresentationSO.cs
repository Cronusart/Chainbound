using System;
using UnityEngine;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>
    /// How each RAM pack looks in the shop, keyed by catalog SKU: its name, tagline, 8-frame art, accent ink and badge.
    /// Prices, amounts and bonuses never live here; they come from the server catalog (RamShopValueMath). A SKU with no
    /// entry still shows, with the catalog's display name and the fallback art, so a new server pack never breaks the shop.
    /// </summary>
    [CreateAssetMenu(fileName = "RamShopPresentation", menuName = "Chainbound/UI/RAM Shop Presentation")]
    public sealed class RamShopPresentationSO : ScriptableObject
    {
        public enum Badge
        {
            None = 0,
            /// <summary>A designer pick ("POPULAR PICK"). Best value is computed, never set here.</summary>
            Popular = 1,
        }

        [Serializable]
        public sealed class Pack
        {
            public string sku = "";
            public string title = "";
            public string tagline = "";
            public Sprite[] frames = Array.Empty<Sprite>();
            public Color accent = Color.white;
            public Badge badge = Badge.None;
        }

        [SerializeField] private Pack[] packs = Array.Empty<Pack>();
        [Tooltip("Art for a SKU the list doesn't name.")]
        [SerializeField] private Sprite[] fallbackFrames = Array.Empty<Sprite>();
        [SerializeField] private Color fallbackAccent = Color.white;

        public Pack[] Packs => packs ?? Array.Empty<Pack>();

        /// <summary>The entry for <paramref name="sku"/>, or a fallback that uses <paramref name="displayName"/>.</summary>
        public Pack For(string sku, string displayName)
        {
            foreach (Pack pack in Packs)
            {
                if (pack != null && string.Equals(pack.sku, sku, StringComparison.OrdinalIgnoreCase))
                    return pack;
            }

            return new Pack
            {
                sku = sku ?? "",
                title = string.IsNullOrWhiteSpace(displayName) ? "RAM PACK" : displayName.Trim().ToUpperInvariant(),
                tagline = "",
                frames = fallbackFrames ?? Array.Empty<Sprite>(),
                accent = fallbackAccent,
            };
        }
    }
}
