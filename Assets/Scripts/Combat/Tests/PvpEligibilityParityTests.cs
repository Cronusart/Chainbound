using System;
using System.Collections.Generic;
using System.IO;
using NUnit.Framework;
using UnityEngine;

namespace Chainbound.Combat.Tests
{
    /// <summary>
    /// Runs the shared eligibility fixtures through the C# preview. pvp_eligibility_test.ts runs the same
    /// file through the server evaluator, so the two cannot drift apart unnoticed.
    /// </summary>
    public class PvpEligibilityParityTests
    {
        private const string FixturePath = "Supabase/functions/_shared/testdata/pvp_eligibility_fixtures.json";

        [Serializable]
        private class Fixtures
        {
            public List<FixtureSpecies> species = new List<FixtureSpecies>();
            public List<FixtureMove> moves = new List<FixtureMove>();
            public List<FixtureCase> cases = new List<FixtureCase>();
        }

        [Serializable]
        private class FixtureSpecies
        {
            public string speciesId;
            public string primaryType;
            public string secondaryType;
            public int baseStatTotal;
        }

        [Serializable]
        private class FixtureMove
        {
            public string moveId;
            public string category;
            public string rarity;
        }

        [Serializable]
        private class FixtureChainling
        {
            public string speciesId;
            public int stars;
            public int rebirthCount;
            public int evolutionStage;
            public string[] moveIds = Array.Empty<string>();
        }

        [Serializable]
        private class FixtureExpect
        {
            public bool eligible;
            public string reason;
            public int chainlingIndex;
            public int ruleIndex;
        }

        [Serializable]
        private class FixtureCase
        {
            public string name;
            public string evaluate;
            public int rosterMin;
            public int rosterMax;
            public List<PvpEligibilityRule> rules = new List<PvpEligibilityRule>();
            public List<FixtureChainling> team = new List<FixtureChainling>();
            public FixtureExpect expect = new FixtureExpect();
        }

        private static Fixtures LoadFixtures()
        {
            string path = Path.GetFullPath(Path.Combine(Application.dataPath, "..", FixturePath));
            Assert.IsTrue(File.Exists(path), $"Missing shared fixtures at {path}");
            return JsonUtility.FromJson<Fixtures>(File.ReadAllText(path));
        }

        [Test]
        public void SharedFixturesMatchTheServerEvaluator()
        {
            Fixtures fixtures = LoadFixtures();
            Assert.Greater(fixtures.cases.Count, 20);

            var catalog = new PvpEligibilityCatalog();
            foreach (FixtureSpecies species in fixtures.species)
            {
                catalog.Species[species.speciesId] = new PvpEligibilitySpecies
                {
                    PrimaryType = species.primaryType,
                    SecondaryType = species.secondaryType,
                    BaseStatTotal = species.baseStatTotal,
                };
            }
            foreach (FixtureMove move in fixtures.moves)
                catalog.Moves[move.moveId] = new PvpEligibilityMove { Category = move.category, Rarity = move.rarity };

            var failures = new List<string>();
            foreach (FixtureCase fixture in fixtures.cases)
            {
                var team = new List<PvpEligibilityChainling>();
                foreach (FixtureChainling member in fixture.team)
                {
                    team.Add(new PvpEligibilityChainling
                    {
                        SpeciesId = member.speciesId,
                        Stars = member.stars,
                        RebirthCount = member.rebirthCount,
                        EvolutionStage = member.evolutionStage,
                        MoveIds = member.moveIds ?? Array.Empty<string>(),
                    });
                }

                PvpEligibilityResult result = fixture.evaluate == "chainling"
                    ? PvpEligibilityEvaluator.EvaluateChainling(fixture.rules, team[0], catalog)
                    : PvpEligibilityEvaluator.EvaluateTeam(fixture.rules, team, catalog, fixture.rosterMin, fixture.rosterMax);

                FixtureExpect expect = fixture.expect;
                if (result.Eligible != expect.eligible
                    || (result.Reason ?? string.Empty) != (expect.reason ?? string.Empty)
                    || result.ChainlingIndex != expect.chainlingIndex
                    || result.RuleIndex != expect.ruleIndex)
                {
                    failures.Add($"{fixture.name}: got ({result.Eligible}, {result.Reason}, {result.ChainlingIndex}, {result.RuleIndex}) " +
                        $"expected ({expect.eligible}, {expect.reason}, {expect.chainlingIndex}, {expect.ruleIndex})");
                }
            }

            Assert.IsEmpty(failures, string.Join("\n", failures));
        }
    }
}
