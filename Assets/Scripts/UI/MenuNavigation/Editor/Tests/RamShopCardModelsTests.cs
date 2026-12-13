using System.Collections.Generic;
using System.Linq;
using Chainbound.Combat;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace SignalJam.UI.MenuNavigation.Editor.Tests
{
    /// <summary>The shop's cards come from the server catalog: prices, bonuses, badges and the deep-link pack.</summary>
    public sealed class RamShopCardModelsTests
    {
        private static RamBundle Bundle(string sku, int ram, long usdCents, string solLamports, string badge = null)
        {
            var bundle = new RamBundle
            {
                sku = sku,
                displayName = sku.Replace('_', ' '),
                ramAmount = ram.ToString(),
                usdPriceCents = usdCents,
                approvedBadge = badge,
            };
            if (solLamports != null)
                bundle.prices.Add(new RamTender { tender = "SOL", atomicAmount = solLamports, decimals = 9, indicative = usdCents > 0 });
            return bundle;
        }

        private static RamCatalog UsdCatalog()
        {
            var catalog = new RamCatalog { checkoutAvailable = true, authoritativeBalance = "0" };
            // Listed out of order on purpose: the shop sorts by RAM.
            catalog.bundles.Add(Bundle("ram_t3", 1100, 999, "66600000"));
            catalog.bundles.Add(Bundle("ram_t1", 100, 99, "6600000"));
            catalog.bundles.Add(Bundle("ram_t5", 6250, 4999, "333270000"));
            catalog.bundles.Add(Bundle("ram_t2", 525, 499, "33270000"));
            catalog.bundles.Add(Bundle("ram_t4", 2300, 1999, "133270000"));
            return catalog;
        }

        [Test]
        public void UsdCatalog_ShowsDollarPricesBonusesAndTheIndicativeSol()
        {
            List<RamShopCardModel> models = RamShopCardModels.Build(UsdCatalog(), null, "SOL", null, 0, out decimal standard);

            Assert.That(standard, Is.EqualTo(100m));
            Assert.That(models.Select(m => m.Sku), Is.EqualTo(new[] { "ram_t1", "ram_t2", "ram_t3", "ram_t4", "ram_t5" }));
            Assert.That(models.Select(m => m.PriceText), Is.EqualTo(new[] { "$0.99", "$4.99", "$9.99", "$19.99", "$49.99" }));
            Assert.That(models[1].PriceNote, Is.EqualTo("~0.0333 SOL"), "indicative SOL rounds to four decimals");
            Assert.That(models.Select(m => m.BonusPercent), Is.EqualTo(new[] { 0, 5, 10, 15, 25 }));
            Assert.That(models.Select(m => m.StandardRam), Is.EqualTo(new long[] { 100, 500, 1000, 2000, 5000 }));
            Assert.That(models.Single(m => m.BestValue).Sku, Is.EqualTo("ram_t5"));
            Assert.That(models.Single(m => m.Featured).Sku, Is.EqualTo("ram_t5"), "the shop leads with best value");
            Assert.That(models.All(m => m.Purchasable), Is.True);
            Assert.That(models.Any(m => m.CoversRequest), Is.False, "no deep link, no stamp");
        }

        [Test]
        public void UsdCatalog_WithNoPriceReading_SaysSolAtCheckoutAndStaysBuyable()
        {
            // The catalog couldn't read the feed: USD prices still show, the SOL estimate doesn't.
            var catalog = new RamCatalog { checkoutAvailable = true, authoritativeBalance = "0" };
            foreach ((string sku, int ram, long cents) in new[] { ("ram_t1", 100, 99L), ("ram_t2", 525, 499L) })
            {
                RamBundle bundle = Bundle(sku, ram, cents, null);
                bundle.prices.Add(new RamTender { tender = "SOL", atomicAmount = null, decimals = 9, indicative = true });
                catalog.bundles.Add(bundle);
            }

            List<RamShopCardModel> models = RamShopCardModels.Build(catalog, null, "SOL", null, 0, out _);
            Assert.That(models.Select(m => m.PriceText), Is.EqualTo(new[] { "$0.99", "$4.99" }));
            Assert.That(models.Select(m => m.PriceNote), Is.EqualTo(new[] { "SOL AT CHECKOUT", "SOL AT CHECKOUT" }));
            Assert.That(models.All(m => m.Purchasable), Is.True, "the quote decides, and fails closed with its own message");
        }

        [Test]
        public void PriceUnavailable_ReadsAsATemporaryPriceProblem()
        {
            var shopper = typeof(RamShopScreen).GetMethod("ShopperMessage",
                System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Static);
            Assert.That(shopper.Invoke(null, new object[] { "price_unavailable" }), Is.EqualTo("Price unavailable. Try again shortly."));
            Assert.That(shopper.Invoke(null, new object[] { "bundle_unpriced" }), Is.EqualTo("RAM checkout is temporarily unavailable."));
            Assert.That(shopper.Invoke(null, new object[] { "pricing_mode_invalid" }), Is.EqualTo("RAM checkout is temporarily unavailable."));
        }

        [Test]
        public void RogsRequest_StampsTheCheapestPackThatCoversTheShortfall()
        {
            var rog = new RamShopOpenRequest { TargetRam = 1000, SpeakerName = "Rog", ReasonLine = "Variant" };

            List<RamShopCardModel> fromZero = RamShopCardModels.Build(UsdCatalog(), null, "SOL", rog, 0, out _);
            Assert.That(fromZero.Single(m => m.CoversRequest).Sku, Is.EqualTo("ram_t3"), "1,000 short: the 1,100 pack");

            List<RamShopCardModel> withSome = RamShopCardModels.Build(UsdCatalog(), null, "SOL", rog, 500, out _);
            Assert.That(withSome.Single(m => m.CoversRequest).Sku, Is.EqualTo("ram_t2"), "500 short: the 525 pack");

            var bySku = new RamShopOpenRequest { TargetRam = 1000, PreselectSku = "RAM_T4" };
            Assert.That(RamShopCardModels.Build(UsdCatalog(), null, "SOL", bySku, 0, out _).Single(m => m.CoversRequest).Sku,
                Is.EqualTo("ram_t4"), "a named pack wins");
        }

        [Test]
        public void SolOnlyCatalog_PricesInSolAndBonusesFromTheSolAmounts()
        {
            var catalog = new RamCatalog { checkoutAvailable = true };
            catalog.bundles.Add(Bundle("ram_5", 100, 0, "5000000"));
            catalog.bundles.Add(Bundle("ram_20", 500, 0, "20000000"));
            catalog.bundles.Add(Bundle("ram_100", 3000, 0, "100000000"));

            List<RamShopCardModel> models = RamShopCardModels.Build(catalog, null, "sol", null, 0, out decimal standard);

            Assert.That(standard, Is.EqualTo(0m), "no dollar standard without USD prices");
            Assert.That(models.Select(m => m.PriceText), Is.EqualTo(new[] { "0.005 SOL", "0.02 SOL", "0.1 SOL" }));
            Assert.That(models.All(m => m.PriceNote == ""), Is.True);
            Assert.That(models.Select(m => m.BonusPercent), Is.EqualTo(new[] { 0, 25, 50 }));
            Assert.That(models.Single(m => m.Featured).Sku, Is.EqualTo("ram_100"));
        }

        [Test]
        public void ATenderWithoutAPrice_OrClosedCheckout_IsNotPurchasable()
        {
            List<RamShopCardModel> usdc = RamShopCardModels.Build(UsdCatalog(), null, "USDC", null, 0, out _);
            Assert.That(usdc.All(m => !m.Purchasable), Is.True, "no USDC prices");
            Assert.That(usdc[0].PriceText, Is.EqualTo("$0.99"), "the dollar price still shows");
            Assert.That(usdc[0].PriceNote, Is.Empty);

            RamCatalog closed = UsdCatalog();
            closed.checkoutAvailable = false;
            Assert.That(RamShopCardModels.Build(closed, null, "SOL", null, 0, out _).All(m => !m.Purchasable), Is.True);

            Assert.That(RamShopCardModels.Build(null, null, "SOL", null, 0, out _), Is.Empty);
        }

        [Test]
        public void Badges_BestValueIsComputedTheServerBadgeAndPresentationPickFollow()
        {
            var presentation = ScriptableObject.CreateInstance<RamShopPresentationSO>();
            try
            {
                var so = new SerializedObject(presentation);
                SerializedProperty packs = so.FindProperty("packs");
                packs.arraySize = 1;
                SerializedProperty pack = packs.GetArrayElementAtIndex(0);
                pack.FindPropertyRelative("sku").stringValue = "ram_t3";
                pack.FindPropertyRelative("title").stringValue = "SERVER RACK";
                pack.FindPropertyRelative("badge").enumValueIndex = (int)RamShopPresentationSO.Badge.Popular;
                so.ApplyModifiedPropertiesWithoutUndo();

                RamCatalog catalog = UsdCatalog();
                catalog.bundles.Find(b => b.sku == "ram_t2").approvedBadge = "starter deal";
                List<RamShopCardModel> models = RamShopCardModels.Build(catalog, presentation, "SOL", null, 0, out _);

                Assert.That(models.Single(m => m.Sku == "ram_t3").Title, Is.EqualTo("SERVER RACK"));
                Assert.That(models.Single(m => m.Sku == "ram_t3").Badge, Is.EqualTo(RamShopCardModels.PopularBadge));
                Assert.That(models.Single(m => m.Sku == "ram_t2").Badge, Is.EqualTo("STARTER DEAL"), "the server's approved badge");
                Assert.That(models.Single(m => m.Sku == "ram_t1").Title, Is.EqualTo("RAM T1"), "no entry: the catalog name");
                Assert.That(models.Single(m => m.Featured).Sku, Is.EqualTo("ram_t5"), "best value still leads");
            }
            finally
            {
                Object.DestroyImmediate(presentation);
            }
        }

        [Test]
        public void FormatIndicative_RoundsTheMarketAmountButNeverToZero()
        {
            RamTender Sol(string lamports) => new RamTender { tender = "SOL", atomicAmount = lamports, decimals = 9 };
            Assert.That(RamShopCardModels.FormatIndicative(Sol("6600000"), "SOL"), Is.EqualTo("~0.0066 SOL"));
            Assert.That(RamShopCardModels.FormatIndicative(Sol("3332668333"), "SOL"), Is.EqualTo("~3.333 SOL"));
            Assert.That(RamShopCardModels.FormatIndicative(Sol("40000"), "SOL"), Is.EqualTo("~0.00004 SOL"), "too small to round");
        }

        [Test]
        public void FormatUsd_IsInvariantWithThousands()
        {
            Assert.That(RamShopCardModels.FormatUsd(99), Is.EqualTo("$0.99"));
            Assert.That(RamShopCardModels.FormatUsd(4999), Is.EqualTo("$49.99"));
            Assert.That(RamShopCardModels.FormatUsd(100000), Is.EqualTo("$1,000.00"));
        }
    }
}
