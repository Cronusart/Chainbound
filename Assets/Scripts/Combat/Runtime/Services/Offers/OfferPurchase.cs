using System.Threading.Tasks;

namespace Chainbound.Combat
{
    public enum OfferPurchaseResult
    {
        /// <summary>The variant is the player's now.</summary>
        Purchased = 0,
        /// <summary>Not enough RAM; nothing changed.</summary>
        Insufficient = 1,
        /// <summary>The offer can't be bought in this build (unreleased, or no purchase path yet); nothing changed.</summary>
        Unavailable = 2,
        /// <summary>The purchase was attempted and failed (offline, rejected); nothing changed.</summary>
        Failed = 3,
    }

    /// <summary>
    /// Buys an <see cref="OfferCatalogSO.Offer"/>. The seam for the future on-chain skin purchase (wallet-owned skins,
    /// Ownership Spine; the closed-beta allowlist applies then). Until that exists every build uses
    /// <see cref="UnavailableOfferPurchaseService"/>; Editor and development builds can swap in a simulated one.
    /// </summary>
    public interface IOfferPurchaseService
    {
        /// <summary>Whether this service can sell <paramref name="offer"/> right now.</summary>
        bool IsPurchasable(OfferCatalogSO.Offer offer);

        Task<OfferPurchaseResult> PurchaseAsync(OfferCatalogSO.Offer offer);
    }

    /// <summary>The default: nothing can be bought yet.</summary>
    public sealed class UnavailableOfferPurchaseService : IOfferPurchaseService
    {
        public bool IsPurchasable(OfferCatalogSO.Offer offer) => false;

        public Task<OfferPurchaseResult> PurchaseAsync(OfferCatalogSO.Offer offer) => Task.FromResult(OfferPurchaseResult.Unavailable);
    }
}
