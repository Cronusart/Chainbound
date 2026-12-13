using System.Collections.Generic;
using NUnit.Framework;
using UnityEngine;

namespace Chainbound.Combat.Tests
{
    /// <summary>
    /// The capture reveal prints the odds of the move a Chainling was caught with. These pin those odds to the roll:
    /// they add up to the star gate, follow the rarity weights, and match what <see cref="ProgressionKnownMoveRoll.TryRoll"/>
    /// actually hands out.
    /// </summary>
    public sealed class ProgressionKnownMoveRollOddsTests
    {
        private readonly List<Object> created = new List<Object>();

        [TearDown]
        public void TearDown()
        {
            for (int i = 0; i < created.Count; i++)
            {
                if (created[i] != null)
                    Object.DestroyImmediate(created[i]);
            }

            created.Clear();
        }

        [Test]
        public void MovePercents_AddUpToTheStarGate()
        {
            SpeciesDefinitionSO species = CreateSpecies(out List<string> moveIds);
            ProgressionConfigSO config = CreateConfig();
            ChainlingProgressionRewardTablesSO tables = Track(ChainlingProgressionRewardTablesSO.CreateRuntimeDefault());

            for (int stars = 0; stars <= CombatConstants.STAR_MAX; stars++)
            {
                int gate = ProgressionKnownMoveRoll.GetAnyMovePercent(species, stars, false, tables, config);
                Assert.AreEqual(tables.GetStarGatePercent(ProgressionKnownMoveRoll.ResolveStarIndex(stars), false), gate, "stars " + stars);

                float sum = 0f;
                for (int i = 0; i < moveIds.Count; i++)
                    sum += ProgressionKnownMoveRoll.GetMovePercent(species, stars, false, moveIds[i], tables, config);
                Assert.AreEqual(gate, sum, 0.001f, "stars " + stars);
            }

            Assert.AreEqual(
                ProgressionKnownMoveRoll.GetAnyMovePercent(species, 1, false, tables, config),
                ProgressionKnownMoveRoll.GetAnyMovePercent(species, 0, false, tables, config),
                "A star-0 wild draws with the first star's odds.");
        }

        [Test]
        public void MovePercents_FollowTheRarityWeights()
        {
            SpeciesDefinitionSO species = CreateSpecies(out List<string> moveIds);
            ProgressionConfigSO config = CreateConfig();
            ChainlingProgressionRewardTablesSO tables = Track(ChainlingProgressionRewardTablesSO.CreateRuntimeDefault());

            float common = ProgressionKnownMoveRoll.GetMovePercent(species, 3, false, moveIds[0], tables, config);
            float rare = ProgressionKnownMoveRoll.GetMovePercent(species, 3, false, moveIds[1], tables, config);
            float mythic = ProgressionKnownMoveRoll.GetMovePercent(species, 3, false, moveIds[2], tables, config);
            Assert.Greater(common, rare);
            Assert.Greater(rare, mythic);
            Assert.Greater(mythic, 0f);
            Assert.AreEqual(0f, ProgressionKnownMoveRoll.GetMovePercent(species, 3, false, "not_in_pool", tables, config));
            Assert.AreEqual(0f, ProgressionKnownMoveRoll.GetMovePercent(null, 3, false, moveIds[0], tables, config));
            Assert.AreEqual(0, ProgressionKnownMoveRoll.GetAnyMovePercent(null, 3, false, tables, config));
        }

        [Test]
        public void MovePercents_MatchWhatTheRollHandsOut()
        {
            SpeciesDefinitionSO species = CreateSpecies(out List<string> moveIds);
            ProgressionConfigSO config = CreateConfig();
            ChainlingProgressionRewardTablesSO tables = Track(ChainlingProgressionRewardTablesSO.CreateRuntimeDefault());
            const int stars = 4;
            const int rolls = 40000;
            var rng = new System.Random(20261129);
            var counts = new Dictionary<string, int>();
            int misses = 0;
            for (int i = 0; i < rolls; i++)
            {
                string moveId = ProgressionKnownMoveRoll.TryRoll(species, stars, false, rng, tables, config);
                if (string.IsNullOrEmpty(moveId))
                {
                    misses++;
                    continue;
                }

                counts.TryGetValue(moveId, out int count);
                counts[moveId] = count + 1;
            }

            float missPercent = 100f - ProgressionKnownMoveRoll.GetAnyMovePercent(species, stars, false, tables, config);
            Assert.AreEqual(missPercent, misses * 100f / rolls, Tolerance(missPercent, rolls), "misses");
            for (int i = 0; i < moveIds.Count; i++)
            {
                counts.TryGetValue(moveIds[i], out int count);
                float expected = ProgressionKnownMoveRoll.GetMovePercent(species, stars, false, moveIds[i], tables, config);
                Assert.AreEqual(expected, count * 100f / rolls, Tolerance(expected, rolls), moveIds[i]);
            }
        }

        /// <summary>Five standard deviations of a sampled percentage, plus a little slack.</summary>
        private static float Tolerance(float percent, int samples)
        {
            float p = Mathf.Clamp01(percent / 100f);
            return 5f * 100f * Mathf.Sqrt(p * (1f - p) / samples) + 0.05f;
        }

        /// <summary>A Common, a Rare and a Mythic move at the same authored weight, so only rarity sets their odds.</summary>
        private SpeciesDefinitionSO CreateSpecies(out List<string> moveIds)
        {
            SpeciesDefinitionSO species = Track(ScriptableObject.CreateInstance<SpeciesDefinitionSO>());
            species.speciesId = "odds_test";
            moveIds = new List<string>();
            RarityTier[] rarities = { RarityTier.Common, RarityTier.Rare, RarityTier.Mythic };
            for (int i = 0; i < rarities.Length; i++)
            {
                MoveDefinitionSO move = Track(ScriptableObject.CreateInstance<MoveDefinitionSO>());
                move.moveId = "odds_move_" + i;
                move.displayName = "Odds Move " + i;
                move.baseType = ChainlingType.Meme;
                move.rarity = rarities[i];
                species.progressionMovePool.Add(new SpeciesProgressionMoveEntry
                {
                    move = move,
                    weight = SpeciesProgressionPoolWeights.Standard,
                    poolTag = ProgressionPoolTag.Learnable,
                    maxStar = CombatConstants.STAR_MAX,
                });
                moveIds.Add(move.moveId);
            }

            return species;
        }

        private ProgressionConfigSO CreateConfig()
        {
            ProgressionConfigSO config = Track(ScriptableObject.CreateInstance<ProgressionConfigSO>());
            config.moveLearnRarityWeights = new[] { 1000f, 625f, 375f, 163f, 66.1f, 17.7f };
            return config;
        }

        private T Track<T>(T asset) where T : Object
        {
            created.Add(asset);
            return asset;
        }
    }
}
