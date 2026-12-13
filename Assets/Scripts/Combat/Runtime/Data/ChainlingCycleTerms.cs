namespace Chainbound.Combat
{
    /// <summary>
    /// Player-facing names for a Chainling's Cycle (rebirth count): Cycle I to Cycle V, then Max Cycle.
    /// Shared by combat screens and the Chainlings menu (ChainlingPlayerTerms forwards here).
    /// </summary>
    public static class ChainlingCycleTerms
    {
        /// <summary>Label at rebirthCount == REBIRTH_MAX (the final Cycle).</summary>
        public const string MaxCycleLabel = "Max Cycle";

        private static readonly string[] CycleNumerals = { "I", "II", "III", "IV", "V" };

        public static int NumeralCount => CycleNumerals.Length;

        public static bool IsMaxCycle(int rebirthCount)
        {
            return ChainlingProgressionUtility.NormalizeRebirthCount(rebirthCount) >= CombatConstants.REBIRTH_MAX;
        }

        public static string FormatCycleLabel(int rebirthCount)
        {
            if (IsMaxCycle(rebirthCount))
                return MaxCycleLabel;

            return "Cycle " + FormatCycleNumeral(rebirthCount);
        }

        public static string FormatCycleNumeral(int rebirthCount)
        {
            if (IsMaxCycle(rebirthCount))
                return "Max";

            int tier = ChainlingProgressionUtility.NormalizeRebirthCount(rebirthCount);
            if (tier < 0)
                tier = 0;
            if (tier > CycleNumerals.Length - 1)
                tier = CycleNumerals.Length - 1;
            return CycleNumerals[tier];
        }
    }
}
