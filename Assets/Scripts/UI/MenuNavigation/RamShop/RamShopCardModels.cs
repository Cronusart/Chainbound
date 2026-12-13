using System;
using System.Collections.Generic;
using System.Globalization;
using Chainbound.Combat;
using UnityEngine;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>What one RAM pack card shows, built from the server catalog, the presentation asset and the value math.</summary>
    public sealed class RamShopCardModel
    {
        public string Sku = "";
        public int RamAmount;
        public string Title = "";
        public string Tagline = "";
        public Sprite[] Frames = Array.Empty<Sprite>();
        /// <summary>Card ink from the presentation asset; clear keeps the card's authored colours.</summary>
        public Color Accent = Color.clear;
        /// <summary>Badge text other than best value: the server's approved badge, else the asset's popular pick. Empty: none.</summary>
        public string Badge = "";
        public bool BestValue;
        /// <summary>The card the shop leads with: best value, else the badged pick, else the middle pack.</summary>
        public bool Featured;
        public bool IsBase;
        public int BonusPercent;
        public long BonusRam;
        public long StandardRam;
        /// <summary>"$4.99" with USD prices, else the tender amount ("0.02 SOL"), else "QUOTE IN SOL".</summary>
        public string PriceText = "";
        /// <summary>The indicative tender amount under a USD price ("~0.0213 SOL"); empty otherwise.</summary>
        public string PriceNote = "";
        /// <summary>Checkout is open and the pack has a price in the selected tender.</summary>
        public bool Purchasable;
        /// <summary>The pack a deep link (Rog's offer) asked for: the cheapest that covers the shortfall.</summary>
        public bool CoversRequest;
        public RamBundle Bundle;
    }

    public static class RamShopCardModels
    {
        public const string BestValueBadge = "BEST VALUE";
        public const string PopularBadge = "POPULAR PICK";
        /// <summary>"About": the shop's pixel font has no ≈, so indicative amounts read "~0.0333 SOL".</summary>
        public const string Approx = "~";

        /// <summary>
        /// One model per catalog pack with a positive RAM amount, smallest first. Bonuses come from USD prices when every
        /// pack has one (100 RAM per $1 standard), else from the selected tender's amounts. <paramref name="standardRamPerDollar"/>
        /// is the USD standard rate, or 0 without USD prices.
        /// </summary>
        public static List<RamShopCardModel> Build(
            RamCatalog catalog,
            RamShopPresentationSO presentation,
            string tender,
            RamShopOpenRequest request,
            long balance,
            out decimal standardRamPerDollar)
        {
            standardRamPerDollar = 0m;
            var models = new List<RamShopCardModel>();
            if (catalog?.bundles == null)
                return models;

            var bundles = new List<(RamBundle bundle, int ram)>();
            foreach (RamBundle bundle in catalog.bundles)
            {
                if (bundle != null && int.TryParse(bundle.ramAmount, NumberStyles.Integer, CultureInfo.InvariantCulture, out int ram) && ram > 0)
                    bundles.Add((bundle, ram));
            }

            bundles.Sort((a, b) => a.ram != b.ram ? a.ram.CompareTo(b.ram) : a.bundle.usdPriceCents.CompareTo(b.bundle.usdPriceCents));
            if (bundles.Count == 0)
                return models;

            bool usd = bundles.TrueForAll(item => item.bundle.usdPriceCents > 0);
            string symbol = string.IsNullOrWhiteSpace(tender) ? "SOL" : tender.Trim().ToUpperInvariant();
            var prices = new List<RamShopValueMath.PackPrice>();
            var tenderPrices = new List<RamTender>();
            foreach ((RamBundle bundle, int ram) in bundles)
            {
                RamTender price = bundle.prices?.Find(item =>
                    item != null && string.Equals(item.tender, symbol, StringComparison.OrdinalIgnoreCase));
                tenderPrices.Add(price);
                long amount = usd ? bundle.usdPriceCents : AtomicAmount(price);
                prices.Add(new RamShopValueMath.PackPrice { Sku = bundle.sku, Ram = ram, Price = amount });
            }

            List<RamShopValueMath.PackValue> values = RamShopValueMath.Compute(
                prices, usd ? RamShopValueMath.CentsPerDollar : 1, out decimal standard);
            if (usd)
                standardRamPerDollar = standard;

            for (int i = 0; i < bundles.Count; i++)
            {
                RamBundle bundle = bundles[i].bundle;
                RamTender price = tenderPrices[i];
                RamShopValueMath.PackValue value = values[i];
                RamShopPresentationSO.Pack look = presentation != null
                    ? presentation.For(bundle.sku, bundle.displayName)
                    : new RamShopPresentationSO.Pack { sku = bundle.sku, title = Title(bundle.displayName), accent = Color.clear };

                var model = new RamShopCardModel
                {
                    Sku = bundle.sku ?? "",
                    RamAmount = bundles[i].ram,
                    Title = string.IsNullOrWhiteSpace(look.title) ? Title(bundle.displayName) : look.title,
                    Tagline = look.tagline ?? "",
                    Frames = look.frames ?? Array.Empty<Sprite>(),
                    Accent = look.accent,
                    Badge = !string.IsNullOrWhiteSpace(bundle.approvedBadge)
                        ? bundle.approvedBadge.Trim().ToUpperInvariant()
                        : look.badge == RamShopPresentationSO.Badge.Popular ? PopularBadge : "",
                    BestValue = value.BestValue,
                    IsBase = value.IsBase,
                    BonusPercent = value.BonusPercent,
                    BonusRam = value.BonusRam,
                    StandardRam = value.StandardRam,
                    Purchasable = catalog.checkoutAvailable && price != null,
                    Bundle = bundle,
                };

                if (usd)
                {
                    model.PriceText = FormatUsd(bundle.usdPriceCents);
                    model.PriceNote = price != null ? FormatIndicative(price, symbol) : "";
                }
                else
                {
                    model.PriceText = price != null ? FormatTender(price, symbol) : "QUOTE IN " + symbol;
                }

                models.Add(model);
            }

            MarkFeatured(models);
            MarkRequest(models, request, balance);
            return models;
        }

        public static string FormatUsd(long cents)
        {
            return (cents / 100m).ToString("$#,0.00", CultureInfo.InvariantCulture);
        }

        private static void MarkFeatured(List<RamShopCardModel> models)
        {
            RamShopCardModel featured = models.Find(model => model.BestValue)
                ?? models.Find(model => !string.IsNullOrEmpty(model.Badge))
                ?? models[models.Count / 2];
            featured.Featured = true;
        }

        private static void MarkRequest(List<RamShopCardModel> models, RamShopOpenRequest request, long balance)
        {
            if (request == null || !request.HasTarget)
                return;

            RamShopCardModel target = null;
            if (!string.IsNullOrWhiteSpace(request.PreselectSku))
                target = models.Find(model => string.Equals(model.Sku, request.PreselectSku.Trim(), StringComparison.OrdinalIgnoreCase));

            if (target == null && request.TargetRam > 0)
            {
                var amounts = new List<int>();
                foreach (RamShopCardModel model in models)
                    amounts.Add(model.RamAmount);
                int amount = RamShopScreen.CoveringAmount(amounts, request.TargetRam - Math.Max(0L, balance));
                target = models.Find(model => model.RamAmount == amount);
            }

            if (target != null)
                target.CoversRequest = true;
        }

        private static long AtomicAmount(RamTender price)
        {
            return price != null && long.TryParse(price.atomicAmount, NumberStyles.Integer, CultureInfo.InvariantCulture, out long amount)
                ? amount
                : 0L;
        }

        private static string FormatTender(RamTender price, string fallbackSymbol)
        {
            string symbol = string.IsNullOrWhiteSpace(price.tender) ? fallbackSymbol : price.tender.Trim().ToUpperInvariant();
            try
            {
                return price.FormatAmount() + " " + symbol;
            }
            catch (ArgumentException)
            {
                return "QUOTE IN " + symbol;
            }
        }

        /// <summary>
        /// "~0.0333 SOL": the tender amount for a dollar price, rounded to four decimals because it moves with the market;
        /// the confirm sheet shows the exact amount the quote locks.
        /// </summary>
        public static string FormatIndicative(RamTender price, string fallbackSymbol)
        {
            string symbol = string.IsNullOrWhiteSpace(price.tender) ? fallbackSymbol : price.tender.Trim().ToUpperInvariant();
            // The server couldn't read a price for the estimate; the quote at checkout prices it (or says why not).
            if (price.indicative && string.IsNullOrWhiteSpace(price.atomicAmount))
                return symbol + " AT CHECKOUT";
            string exact = FormatTender(price, fallbackSymbol);
            try
            {
                decimal amount = decimal.Parse(price.FormatAmount(), NumberStyles.Number, CultureInfo.InvariantCulture);
                decimal rounded = Math.Round(amount, amount >= 1m ? 3 : 4, MidpointRounding.AwayFromZero);
                if (rounded > 0m)
                    return Approx + rounded.ToString(amount >= 1m ? "#,0.###" : "0.####", CultureInfo.InvariantCulture) + " " + symbol;
            }
            catch (Exception ex) when (ex is ArgumentException || ex is FormatException || ex is OverflowException)
            {
            }

            return Approx + exact;
        }

        private static string Title(string displayName)
        {
            return string.IsNullOrWhiteSpace(displayName) ? "RAM PACK" : displayName.Trim().ToUpperInvariant();
        }
    }
}
