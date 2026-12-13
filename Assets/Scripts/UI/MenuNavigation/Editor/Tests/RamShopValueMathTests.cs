using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;

namespace SignalJam.UI.MenuNavigation.Editor.Tests
{
    /// <summary>The shop's "pay more, get more" numbers come from real prices and never overstate a bonus.</summary>
    public sealed class RamShopValueMathTests
    {
        private static RamShopValueMath.PackPrice Pack(string sku, long ram, long price)
        {
            return new RamShopValueMath.PackPrice { Sku = sku, Ram = ram, Price = price };
        }

        private static readonly RamShopValueMath.PackPrice[] UsdLadder =
        {
            Pack("ram_t1", 100, 99),
            Pack("ram_t2", 525, 499),
            Pack("ram_t3", 1100, 999),
            Pack("ram_t4", 2300, 1999),
            Pack("ram_t5", 6250, 4999),
        };

        [Test]
        public void UsdLadder_IsTheStandardHundredPerDollarPlusTheBonus()
        {
            List<RamShopValueMath.PackValue> values =
                RamShopValueMath.Compute(UsdLadder, RamShopValueMath.CentsPerDollar, out decimal standard);

            Assert.That(standard, Is.EqualTo(100m), "100 RAM for $0.99 is the 100-per-$1 standard");
            long[] standardRam = { 100, 500, 1000, 2000, 5000 };
            long[] bonusRam = { 0, 25, 100, 300, 1250 };
            int[] bonusPercent = { 0, 5, 10, 15, 25 };
            for (int i = 0; i < values.Count; i++)
            {
                Assert.That(values[i].StandardRam, Is.EqualTo(standardRam[i]), values[i].Sku + " standard");
                Assert.That(values[i].BonusRam, Is.EqualTo(bonusRam[i]), values[i].Sku + " bonus RAM");
                Assert.That(values[i].BonusPercent, Is.EqualTo(bonusPercent[i]), values[i].Sku + " bonus %");
            }

            Assert.That(values[0].IsBase, Is.True);
            Assert.That(values.Count(v => v.IsBase), Is.EqualTo(1));
            Assert.That(values.Single(v => v.BestValue).Sku, Is.EqualTo("ram_t5"));
        }

        [Test]
        public void SolCatalog_UsesTheEntryPacksExactRateWithoutRounding()
        {
            var packs = new[]
            {
                Pack("ram_5", 100, 5_000_000),
                Pack("ram_20", 500, 20_000_000),
                Pack("ram_100", 3000, 100_000_000),
            };

            List<RamShopValueMath.PackValue> values = RamShopValueMath.Compute(packs);

            Assert.That(values.Select(v => v.BonusRam), Is.EqualTo(new long[] { 0, 100, 1000 }));
            Assert.That(values.Select(v => v.BonusPercent), Is.EqualTo(new[] { 0, 25, 50 }));
            Assert.That(values.Single(v => v.BestValue).Sku, Is.EqualTo("ram_100"));
        }

        [Test]
        public void PacksAtTheStandardRate_ShowNoBonusAndNoBestValue()
        {
            var packs = new[] { Pack("a", 100, 99), Pack("b", 500, 499), Pack("c", 1000, 999) };

            List<RamShopValueMath.PackValue> values = RamShopValueMath.Compute(packs, RamShopValueMath.CentsPerDollar);

            Assert.That(values.All(v => v.BonusPercent == 0 && v.BonusRam == 0), Is.True);
            Assert.That(values.Any(v => v.BestValue), Is.False, "nothing beats the standard, so nothing is best value");
        }

        [Test]
        public void AnEntryPriceFarFromAWholeDollar_FallsBackToItsExactRate()
        {
            // $1.49 isn't store-style: rounding it to $2 would lower the standard and inflate every bonus.
            var packs = new[] { Pack("entry", 150, 149), Pack("big", 575, 499) };

            List<RamShopValueMath.PackValue> values =
                RamShopValueMath.Compute(packs, RamShopValueMath.CentsPerDollar, out decimal standard);

            Assert.That(standard, Is.EqualTo(150m * 100m / 149m));
            Assert.That(values[1].BonusPercent, Is.EqualTo(14), "575 / (499 × 150/149) − 1 = 14.46%");
            Assert.That(values[1].StandardRam, Is.EqualTo(503));
        }

        [Test]
        public void ClaimedBonus_NeverExceedsTheStandardRateAtTheRealPrice()
        {
            var random = new System.Random(20261208);
            for (int round = 0; round < 500; round++)
            {
                var packs = new List<RamShopValueMath.PackPrice>();
                int count = random.Next(1, 6);
                for (int i = 0; i < count; i++)
                    packs.Add(Pack("p" + i, random.Next(1, 20000), random.Next(1, 10000)));

                List<RamShopValueMath.PackValue> values =
                    RamShopValueMath.Compute(packs, RamShopValueMath.CentsPerDollar, out decimal standard);

                foreach (RamShopValueMath.PackValue value in values)
                {
                    decimal atRealPrice = value.Price * standard / RamShopValueMath.CentsPerDollar;
                    Assert.That(value.BonusRam, Is.LessThanOrEqualTo(System.Math.Max(0m, value.Ram - atRealPrice)),
                        "round " + round + " " + value.Sku);
                    int truePercent = (int)System.Math.Floor((value.Ram / atRealPrice - 1m) * 100m);
                    Assert.That(value.BonusPercent, Is.LessThanOrEqualTo(System.Math.Max(0, truePercent)),
                        "round " + round + " " + value.Sku);
                }
            }
        }

        [Test]
        public void UnpricedPacks_KeepTheirPlaceButShowNothing()
        {
            var packs = new[] { Pack("free", 100, 0), Pack("a", 100, 99), Pack("b", 575, 499) };

            List<RamShopValueMath.PackValue> values = RamShopValueMath.Compute(packs, RamShopValueMath.CentsPerDollar);

            Assert.That(values.Select(v => v.Sku), Is.EqualTo(new[] { "free", "a", "b" }));
            Assert.That(values[0].StandardRam, Is.EqualTo(0));
            Assert.That(values[0].BonusPercent, Is.EqualTo(0));
            Assert.That(values[0].BestValue, Is.False);
            Assert.That(values[2].BestValue, Is.True);
            Assert.That(RamShopValueMath.Compute(null), Is.Empty);
        }
    }
}
