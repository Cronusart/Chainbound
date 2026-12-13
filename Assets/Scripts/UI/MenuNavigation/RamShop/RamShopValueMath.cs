using System;
using System.Collections.Generic;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>
    /// Honest "pay more, get more" numbers for the RAM shop, from real prices only.
    ///
    /// The standard rate comes from the entry pack (the cheapest). With USD prices it is RAM per whole dollar: the entry
    /// price is rounded up to the dollar when it sits just under one (store-style $0.99 → $1), so 100 RAM for $0.99 is a
    /// standard of 100 RAM per $1. Each pack's standard RAM is that rate times its own price, also rounded up to whole
    /// dollars ($4.99 → 500), and the bonus is what it gives beyond that: 525 RAM for $4.99 is 500 + 25 bonus, +5%.
    /// Rounding a pack's price up can only shrink its bonus, so the shop never overstates one. Without USD prices (the
    /// tender's atomic amounts) nothing is rounded and the standard is the entry pack's exact rate.
    /// </summary>
    public static class RamShopValueMath
    {
        /// <summary>Price units per whole currency unit for USD cents.</summary>
        public const long CentsPerDollar = 100;

        public struct PackPrice
        {
            public string Sku;
            public long Ram;
            /// <summary>Price in one unit for every pack (USD cents, or lamports). 0 or less: unpriced.</summary>
            public long Price;
        }

        public struct PackValue
        {
            public string Sku;
            public long Ram;
            public long Price;
            /// <summary>RAM the standard rate gives for this price, rounded up; 0 for an unpriced pack.</summary>
            public long StandardRam;
            /// <summary>Whole-percent bonus over the standard rate, rounded down; 0 for the entry pack and unpriced packs.</summary>
            public int BonusPercent;
            /// <summary>RAM beyond <see cref="StandardRam"/>; 0 when there is none.</summary>
            public long BonusRam;
            /// <summary>The highest RAM per price unit (ties go to the bigger pack). Only one pack is best value.</summary>
            public bool BestValue;
            /// <summary>The entry pack the standard rate comes from.</summary>
            public bool IsBase;
        }

        public static List<PackValue> Compute(IEnumerable<PackPrice> packs, long wholeUnit = 1)
        {
            return Compute(packs, wholeUnit, out _);
        }

        /// <param name="wholeUnit">
        /// Price units in one whole currency unit: <see cref="CentsPerDollar"/> for USD cents, 1 for atomic amounts (no rounding).
        /// </param>
        /// <param name="standardRamPerWholeUnit">The standard rate shown to the player (100 for "100 RAM per $1"); 0 when nothing is priced.</param>
        public static List<PackValue> Compute(IEnumerable<PackPrice> packs, long wholeUnit, out decimal standardRamPerWholeUnit)
        {
            standardRamPerWholeUnit = 0m;
            var result = new List<PackValue>();
            if (packs == null)
                return result;

            var priced = new List<PackPrice>();
            foreach (PackPrice pack in packs)
            {
                result.Add(new PackValue { Sku = pack.Sku, Ram = pack.Ram, Price = pack.Price });
                if (pack.Ram > 0 && pack.Price > 0)
                    priced.Add(pack);
            }

            if (priced.Count == 0)
                return result;

            // The standard rate comes from the entry pack (the cheapest; ties go to the smaller pack).
            PackPrice basePack = priced[0];
            foreach (PackPrice pack in priced)
            {
                if (pack.Price < basePack.Price || (pack.Price == basePack.Price && pack.Ram < basePack.Ram))
                    basePack = pack;
            }

            // Whole-unit rounding only for store-style prices just under a whole unit ($0.99); otherwise the exact rate.
            bool round = wholeUnit > 1;
            long basePrice = basePack.Price;
            if (round)
            {
                long roundedBase = RoundUp(basePack.Price, wholeUnit);
                if ((roundedBase - basePack.Price) * 50 <= roundedBase)
                    basePrice = roundedBase;
                else
                    round = false;
            }

            standardRamPerWholeUnit = (decimal)basePack.Ram * Math.Max(1, wholeUnit) / basePrice;

            int best = -1;
            decimal bestRate = 0m;
            for (int i = 0; i < result.Count; i++)
            {
                PackValue value = result[i];
                if (value.Ram <= 0 || value.Price <= 0)
                    continue;

                long price = round ? RoundUp(value.Price, wholeUnit) : value.Price;
                decimal standardEquivalent = (decimal)price * basePack.Ram / basePrice;
                value.StandardRam = (long)Math.Ceiling(standardEquivalent);
                value.IsBase = string.Equals(value.Sku, basePack.Sku, StringComparison.Ordinal) && value.Price == basePack.Price;
                if (!value.IsBase && value.Ram > value.StandardRam)
                {
                    value.BonusRam = value.Ram - value.StandardRam;
                    decimal percent = Math.Floor((value.Ram / standardEquivalent - 1m) * 100m);
                    value.BonusPercent = percent >= int.MaxValue ? int.MaxValue : (int)percent;
                }

                // Best value compares what the player actually pays, unrounded.
                decimal rate = (decimal)value.Ram / value.Price;
                if (best < 0 || rate > bestRate || (rate == bestRate && value.Ram > result[best].Ram))
                {
                    best = i;
                    bestRate = rate;
                }

                result[i] = value;
            }

            // "Best value" only means something when a pack actually beats the standard rate.
            if (best >= 0 && result[best].BonusPercent > 0)
            {
                PackValue winner = result[best];
                winner.BestValue = true;
                result[best] = winner;
            }

            return result;
        }

        private static long RoundUp(long price, long unit)
        {
            return (price + unit - 1) / unit * unit;
        }
    }
}
