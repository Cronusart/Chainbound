using System;
using UnityEngine;

namespace Chainbound.Combat
{
    /// <summary>
    /// Rolls the Known move a captured Chainling can already have equipped.
    /// Uses the species progression pool and the same star-gate percent as a folio.
    /// A star-0 wild uses the first-star gate. An empty result is a miss, not a fallback move.
    /// The odds helpers read the same pool and gate, so what the capture reveal prints matches the roll.
    /// </summary>
    public static class ProgressionKnownMoveRoll
    {
        public static string TryRoll(
            SpeciesDefinitionSO species,
            int stars,
            bool isEntangled,
            System.Random rng,
            ChainlingProgressionRewardTablesSO tables,
            ProgressionConfigSO progressionConfig)
        {
            ChainlingProgressionResolvedPool pool = ResolvePool(species, stars, isEntangled, progressionConfig);
            if (pool == null || pool.TotalWeight <= 0)
                return "";

            if (!ChainlingProgressionRollUtility.TryRollStarGate(
                    ResolveStarIndex(stars),
                    isEntangled,
                    tables,
                    pool.starGateBonusPercent,
                    rng))
            {
                return "";
            }

            ResolvedProgressionMoveEntry move = ChainlingProgressionRollUtility.RollMoveFromPool(pool, rng);
            return move != null && !string.IsNullOrWhiteSpace(move.moveId) ? move.moveId : "";
        }

        /// <summary>The star whose odds a capture at these stars draws with. A star-0 wild uses the first star.</summary>
        public static int ResolveStarIndex(int stars)
        {
            return Mathf.Clamp(Mathf.Max(1, stars), 1, CombatConstants.STAR_MAX);
        }

        /// <summary>
        /// The chance, in percent, that a capture at these stars comes with any move: the star gate
        /// <see cref="TryRoll"/> rolls, or 0 when the pool has nothing a player can draw.
        /// </summary>
        public static int GetAnyMovePercent(
            SpeciesDefinitionSO species,
            int stars,
            bool isEntangled,
            ChainlingProgressionRewardTablesSO tables,
            ProgressionConfigSO progressionConfig)
        {
            ChainlingProgressionResolvedPool pool = ResolvePool(species, stars, isEntangled, progressionConfig);
            if (pool == null || pool.TotalWeight <= 0 || ChainlingProgressionRollUtility.GetDrawTotalWeight(pool) <= 0)
                return 0;

            return ChainlingProgressionRollUtility.GetStarGatePercent(
                ResolveStarIndex(stars),
                isEntangled,
                tables,
                pool.starGateBonusPercent);
        }

        /// <summary>
        /// The chance, in percent, that a capture at these stars comes with this move: the star gate times the move's
        /// share of the draw, as <see cref="TryRoll"/> rolls them. 0 for a move the pool can't give.
        /// </summary>
        public static float GetMovePercent(
            SpeciesDefinitionSO species,
            int stars,
            bool isEntangled,
            string moveId,
            ChainlingProgressionRewardTablesSO tables,
            ProgressionConfigSO progressionConfig)
        {
            if (string.IsNullOrWhiteSpace(moveId))
                return 0f;

            ChainlingProgressionResolvedPool pool = ResolvePool(species, stars, isEntangled, progressionConfig);
            int total = ChainlingProgressionRollUtility.GetDrawTotalWeight(pool);
            if (pool == null || pool.TotalWeight <= 0 || total <= 0)
                return 0f;

            string id = moveId.Trim();
            int weight = 0;
            for (int i = 0; i < pool.entries.Count; i++)
            {
                ResolvedProgressionMoveEntry entry = pool.entries[i];
                if (entry != null && string.Equals(entry.moveId, id, StringComparison.Ordinal))
                    weight += ChainlingProgressionRollUtility.GetDrawWeight(entry);
            }

            int gate = ChainlingProgressionRollUtility.GetStarGatePercent(
                ResolveStarIndex(stars),
                isEntangled,
                tables,
                pool.starGateBonusPercent);
            return gate * (weight / (float)total);
        }

        private static ChainlingProgressionResolvedPool ResolvePool(
            SpeciesDefinitionSO species,
            int stars,
            bool isEntangled,
            ProgressionConfigSO progressionConfig)
        {
            if (species == null)
                return null;

            return ChainlingProgressionPoolResolver.Resolve(
                species,
                ResolveStarIndex(stars),
                isEntangled,
                null,
                null,
                progressionConfig);
        }
    }
}
