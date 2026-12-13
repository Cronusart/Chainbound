using System.Collections.Generic;
using System.Threading.Tasks;
using Chainbound.Combat;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace Chainbound.Combat.Tests
{
    /// <summary>Rog's variant offers: nothing sells by default, ownership comes from the wallet, dev builds can simulate.</summary>
    public sealed class OfferRuntimeTests
    {
        private const string CatalogPath = "Assets/Data/Economy/StarterVariantOffers.asset";

        [SetUp]
        public void SetUp() => OfferRuntime.ResetForTests();

        [TearDown]
        public void TearDown() => OfferRuntime.ResetForTests();

        private static OfferCatalogSO.Offer Offer(bool released = false, string variant = "kitsauto_night_shift")
        {
            return new OfferCatalogSO.Offer { offerId = "starter_variant_kitsauto", speciesId = "kitsauto", variantId = variant, ramPrice = 1000, released = released };
        }

        [Test]
        public void ByDefault_NoOfferIsLiveAndBuyingAnswersUnavailable()
        {
            OfferCatalogSO.Offer offer = Offer(released: true);
            Assert.That(OfferRuntime.IsLive(offer), Is.False, "released, but nothing can sell it yet");
            Assert.That(OfferRuntime.IsOwned(offer), Is.False);
            Assert.That(OfferRuntime.Purchases.PurchaseAsync(offer).Result, Is.EqualTo(OfferPurchaseResult.Unavailable));
        }

        [Test]
        public void Ownership_ComesFromTheWalletsCosmetics()
        {
            OfferCatalogSO.Offer offer = Offer();
            OfferRuntime.ReportOwnedCosmetics(new[] { "KITSAUTO_NIGHT_SHIFT" });
            Assert.That(OfferRuntime.IsOwned(offer), Is.True, "case-insensitive cosmetic id");

            OfferRuntime.RefreshOwnershipAsync(new FakeCosmetics(new List<string>()), "profile", "wallet").Wait();
            Assert.That(OfferRuntime.IsOwned(offer), Is.False);
            Assert.That(OfferRuntime.IsOwned(Offer(variant: "")), Is.False, "a variant that doesn't exist yet can't be owned");
        }

        [Test]
        public void DevOverride_MakesOffersLiveAndSimulatesThePurchase()
        {
            OfferCatalogSO.Offer offer = Offer(released: false);
            OfferRuntime.InstallDevOverride(new DevOfferPurchaseService());
            Assert.That(OfferRuntime.ForceLive, Is.True);
            Assert.That(OfferRuntime.IsLive(offer), Is.True, "unreleased offers play in dev builds");

            // No session profile, so the simulated balance is 0: the insufficient branch.
            Assert.That(OfferRuntime.Purchases.PurchaseAsync(offer).Result, Is.EqualTo(OfferPurchaseResult.Insufficient));
            Assert.That(OfferRuntime.IsOwned(offer), Is.False);

            OfferRuntime.GrantForDev(offer);
            Assert.That(OfferRuntime.IsOwned(offer), Is.True);

            OfferRuntime.InstallDevOverride(null);
            Assert.That(OfferRuntime.IsLive(offer), Is.False);
        }

        [Test]
        public void StarterCatalog_HasOneUnreleasedThousandRamOfferPerStarter()
        {
            var catalog = AssetDatabase.LoadAssetAtPath<OfferCatalogSO>(CatalogPath);
            Assert.That(catalog, Is.Not.Null, CatalogPath);
            foreach (string species in new[] { "validape", "gilarime", "kitsauto" })
            {
                OfferCatalogSO.Offer offer = catalog.ForSpecies(species.ToUpperInvariant());
                Assert.That(offer, Is.Not.Null, species);
                Assert.That(offer.ramPrice, Is.EqualTo(1000), species);
                Assert.That(offer.released, Is.False, species + ": no skin exists yet");
                Assert.That(catalog.ById(offer.offerId), Is.SameAs(offer));
            }
        }

        private sealed class FakeCosmetics : ICosmeticInventoryService
        {
            private readonly IReadOnlyList<string> owned;
            public FakeCosmetics(IReadOnlyList<string> owned) => this.owned = owned;
            public Task<IReadOnlyList<string>> FetchOwnedCosmeticIdsAsync(string playerProfileId, string walletAddress) => Task.FromResult(owned);
        }
    }
}
