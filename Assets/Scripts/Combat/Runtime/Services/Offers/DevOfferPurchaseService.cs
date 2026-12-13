#if UNITY_EDITOR || DEVELOPMENT_BUILD
using System.Threading.Tasks;

namespace Chainbound.Combat
{
    /// <summary>
    /// Editor and development builds only: simulates buying an offer so every branch can be played before skins exist.
    /// It checks the RAM balance against the price (so "not enough RAM" and "buy RAM" are reachable) and then grants the
    /// offer for this session. No RAM is spent and nothing is written anywhere.
    /// </summary>
    public sealed class DevOfferPurchaseService : IOfferPurchaseService
    {
        public bool IsPurchasable(OfferCatalogSO.Offer offer) => offer != null && offer.ramPrice > 0;

        public Task<OfferPurchaseResult> PurchaseAsync(OfferCatalogSO.Offer offer)
        {
            if (!IsPurchasable(offer))
                return Task.FromResult(OfferPurchaseResult.Unavailable);

            GameSessionContext session = GameSessionContext.Instance;
            string profileId = session != null ? session.PlayerProfileId : "";
            long balance = !string.IsNullOrWhiteSpace(profileId) && PlayerRamBalanceStore.TryGet(profileId, out long stored) ? stored : 0L;
            if (balance < offer.ramPrice)
                return Task.FromResult(OfferPurchaseResult.Insufficient);

            OfferRuntime.GrantForDev(offer);
            return Task.FromResult(OfferPurchaseResult.Purchased);
        }
    }
}
#endif
