using Chainbound.Combat;
using UnityEngine;

namespace SignalJam.UI.MenuNavigation.PartyTab
{
    public static class ChainlingPlayerTerms
    {
        /// <summary>Player-facing label at rebirthCount == REBIRTH_MAX (final Cycle-up).</summary>
        public const string MaxCycleLabel = ChainlingCycleTerms.MaxCycleLabel;

        /// <summary>
        /// Visual / summary tier index: rebirth 0-4 → Cycle I-V (0-4), rebirth 5 → Max Cycle (5).
        /// Typography for Max Cycle reuses Cycle V assets.
        /// </summary>
        public static int ResolveCycleTier(int rebirthCount)
        {
            return ChainlingProgressionUtility.NormalizeRebirthCount(rebirthCount);
        }

        public static bool IsMaxCycle(int rebirthCount)
        {
            return ChainlingCycleTerms.IsMaxCycle(rebirthCount);
        }

        /// <summary>
        /// Typography index for cycle VFX (0-4). Max Cycle shares Cycle V presentation.
        /// </summary>
        public static int ResolveCycleVisualTier(int rebirthCount)
        {
            int tier = ResolveCycleTier(rebirthCount);
            return Mathf.Clamp(tier, 0, ChainlingCycleTerms.NumeralCount - 1);
        }

        public static string FormatCycleLabel(int rebirthCount)
        {
            return ChainlingCycleTerms.FormatCycleLabel(rebirthCount);
        }

        public static string FormatCycleNumeral(int rebirthCount)
        {
            return ChainlingCycleTerms.FormatCycleNumeral(rebirthCount);
        }

        public static ArchiveBindingState ResolveArchiveState(ChainlingSnapshot snapshot)
        {
            if (snapshot == null)
                return ArchiveBindingState.Dossier;

            return !string.IsNullOrWhiteSpace(snapshot.nftMintAddress) || snapshot.archivedAtUnix > 0
                ? ArchiveBindingState.Anchored
                : ArchiveBindingState.Dossier;
        }
    }
}
