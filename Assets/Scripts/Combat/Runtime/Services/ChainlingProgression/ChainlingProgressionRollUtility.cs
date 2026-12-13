using System;
using UnityEngine;
using Random = System.Random;

namespace Chainbound.Combat
{
    public static class ChainlingProgressionRollUtility
    {
        public static bool TryRollStarGate(
            int starIndex,
            bool isEntangled,
            ChainlingProgressionRewardTablesSO tables,
            int bonusPercent,
            Random rng)
        {
            tables = ResolveTables(tables);
            return RollPercent(tables.GetStarGatePercent(starIndex, isEntangled, bonusPercent), rng);
        }

        public static bool TryRollMasteryGate(
            bool isEntangled,
            ChainlingProgressionRewardTablesSO tables,
            int bonusPercent,
            Random rng)
        {
            tables = ResolveTables(tables);
            return RollPercent(tables.GetMasteryGatePercent(isEntangled, bonusPercent), rng);
        }

        public static ResolvedProgressionMoveEntry RollMoveFromPool(
            ChainlingProgressionResolvedPool pool,
            Random rng)
        {
            if (pool == null || pool.entries == null || pool.entries.Count == 0)
                return null;

            rng = rng ?? new Random();
            int totalWeight = GetDrawTotalWeight(pool);
            if (totalWeight <= 0)
                return null;

            int roll = rng.Next(0, totalWeight);
            int cursor = 0;
            for (int i = 0; i < pool.entries.Count; i++)
            {
                int weight = GetDrawWeight(pool.entries[i]);
                if (weight <= 0)
                    continue;

                cursor += weight;
                if (roll < cursor)
                    return pool.entries[i];
            }

            return null;
        }

        /// <summary>
        /// The weight a pool entry draws with in <see cref="RollMoveFromPool"/>: its effective weight when players can
        /// obtain the move, else 0. Odds shown to players read this, so they match the roll.
        /// </summary>
        public static int GetDrawWeight(ResolvedProgressionMoveEntry entry)
        {
            return entry != null && entry.effectiveWeight > 0 && MoveAvailability.IsPlayerObtainable(entry.move)
                ? entry.effectiveWeight
                : 0;
        }

        /// <summary>The total weight <see cref="RollMoveFromPool"/> draws from.</summary>
        public static int GetDrawTotalWeight(ChainlingProgressionResolvedPool pool)
        {
            if (pool?.entries == null)
                return 0;

            int total = 0;
            for (int i = 0; i < pool.entries.Count; i++)
                total += GetDrawWeight(pool.entries[i]);
            return total;
        }

        public static Random BuildDeterministicRng(
            int battleSeed,
            string chainlingBackendId,
            int starIndex,
            int rollIndex)
        {
            unchecked
            {
                uint hash = 2166136261;
                hash = FnvStep(hash, battleSeed);
                hash = FnvStep(hash, starIndex);
                hash = FnvStep(hash, rollIndex);

                string id = chainlingBackendId ?? "";
                for (int i = 0; i < id.Length; i++)
                {
                    hash ^= id[i];
                    hash *= 16777619;
                }

                int seed = (int)(hash & 0x7fffffff);
                return new Random(seed == 0 ? 1 : seed);
            }
        }

        public static int GetStarGatePercent(
            int starIndex,
            bool isEntangled,
            ChainlingProgressionRewardTablesSO tables,
            int bonusPercent = 0)
        {
            return ResolveTables(tables).GetStarGatePercent(starIndex, isEntangled, bonusPercent);
        }

        public static int GetMasteryGatePercent(
            bool isEntangled,
            ChainlingProgressionRewardTablesSO tables,
            int bonusPercent = 0)
        {
            return ResolveTables(tables).GetMasteryGatePercent(isEntangled, bonusPercent);
        }

        private static bool RollPercent(int percent, Random rng)
        {
            percent = Mathf.Clamp(percent, 0, 100);
            if (percent <= 0)
                return false;
            if (percent >= 100)
                return true;

            rng = rng ?? new Random();
            return rng.Next(0, 100) < percent;
        }

        private static ChainlingProgressionRewardTablesSO ResolveTables(ChainlingProgressionRewardTablesSO tables)
        {
            return tables != null ? tables : ChainlingProgressionRewardTablesSO.CreateRuntimeDefault();
        }

        private static uint FnvStep(uint hash, int value)
        {
            unchecked
            {
                hash ^= (uint)value;
                hash *= 16777619;
                return hash;
            }
        }
    }
}
