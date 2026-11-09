using System;

namespace Chainbound.Combat
{
    /// <summary>Maps pre-Option-N locked DUR rolls to the same normalized position in the new tier.</summary>
    public static class DurabilityEffectValueUtility
    {
        public static float RemapLegacyLockedValue(string sectionId, float value)
        {
            if (!TryGetRanges(sectionId, out float oldMin, out float oldMax, out float newMin, out float newMax))
                return value;

            if (value >= newMin && value <= newMax)
                return value;
            if (value < oldMin || value > oldMax || oldMax <= oldMin)
                return value;

            float position = (value - oldMin) / (oldMax - oldMin);
            return newMin + position * (newMax - newMin);
        }

        private static bool TryGetRanges(
            string sectionId,
            out float oldMin,
            out float oldMax,
            out float newMin,
            out float newMax)
        {
            oldMin = oldMax = newMin = newMax = 0f;
            switch ((sectionId ?? string.Empty).Trim().ToLowerInvariant())
            {
                case "8.1-a": oldMin = 5f; oldMax = 8f; newMin = 3f; newMax = 4f; return true;
                case "8.1-b": oldMin = 8f; oldMax = 12f; newMin = 4f; newMax = 6f; return true;
                case "8.1-c": oldMin = 12f; oldMax = 18f; newMin = 6f; newMax = 9f; return true;
                case "8.1-d": oldMin = 18f; oldMax = 25f; newMin = 9f; newMax = 12f; return true;
                case "8.1-e": oldMin = 25f; oldMax = 33f; newMin = 12f; newMax = 16f; return true;
                default: return false;
            }
        }
    }
}
