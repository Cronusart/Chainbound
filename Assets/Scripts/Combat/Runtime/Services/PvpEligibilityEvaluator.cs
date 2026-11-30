using System;
using System.Collections.Generic;

namespace Chainbound.Combat
{
    /// <summary>
    /// One mode eligibility rule on the wire. Min and max of -1 mean unbounded; values is empty for range rules.
    /// Same shape as EligibilityRule in Supabase/functions/_shared/pvp_eligibility.ts.
    /// </summary>
    [Serializable]
    public sealed class PvpEligibilityRule
    {
        public string scope;
        public string field;
        public string op;
        public string[] values = Array.Empty<string>();
        public int min = -1;
        public int max = -1;
    }

    public struct PvpEligibilitySpecies
    {
        public string PrimaryType;
        public string SecondaryType;
        public int BaseStatTotal;
    }

    public struct PvpEligibilityMove
    {
        public string Category;
        public string Rarity;
    }

    public sealed class PvpEligibilityCatalog
    {
        public readonly Dictionary<string, PvpEligibilitySpecies> Species = new Dictionary<string, PvpEligibilitySpecies>(StringComparer.Ordinal);
        public readonly Dictionary<string, PvpEligibilityMove> Moves = new Dictionary<string, PvpEligibilityMove>(StringComparer.Ordinal);
    }

    public sealed class PvpEligibilityChainling
    {
        public string SpeciesId;
        public int Stars;
        public int RebirthCount;
        public int EvolutionStage;
        public IReadOnlyList<string> MoveIds = Array.Empty<string>();

        public static PvpEligibilityChainling FromSnapshot(ChainlingSnapshot snapshot)
        {
            if (snapshot == null)
                return new PvpEligibilityChainling();
            return new PvpEligibilityChainling
            {
                SpeciesId = snapshot.speciesId,
                Stars = snapshot.stars,
                RebirthCount = snapshot.rebirthCount,
                EvolutionStage = snapshot.evolutionStage,
                MoveIds = snapshot.moveIds != null ? (IReadOnlyList<string>)snapshot.moveIds : Array.Empty<string>(),
            };
        }
    }

    public struct PvpEligibilityResult
    {
        public bool Eligible;
        public string Reason;
        /// <summary>First failing chainling, or -1 for a team-level failure.</summary>
        public int ChainlingIndex;
        /// <summary>First failing rule, or -1 for roster size.</summary>
        public int RuleIndex;

        public static PvpEligibilityResult Pass => new PvpEligibilityResult { Eligible = true, Reason = string.Empty, ChainlingIndex = -1, RuleIndex = -1 };

        public static PvpEligibilityResult Fail(string reason, int chainlingIndex, int ruleIndex)
        {
            return new PvpEligibilityResult { Eligible = false, Reason = reason, ChainlingIndex = chainlingIndex, RuleIndex = ruleIndex };
        }
    }

    /// <summary>
    /// Client preview of the server's mode eligibility check (pvp_eligibility.ts). The server decides;
    /// this only explains a rejection before the player queues. Unknown fields or ops fail closed.
    /// Supabase/functions/_shared/testdata/pvp_eligibility_fixtures.json runs through both.
    /// </summary>
    public static class PvpEligibilityEvaluator
    {
        public static readonly string[] RarityOrder = { "Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic" };

        /// <summary>Roster size first, then each rule in order. Chainling rules check members in roster order.</summary>
        public static PvpEligibilityResult EvaluateTeam(
            IReadOnlyList<PvpEligibilityRule> rules,
            IReadOnlyList<PvpEligibilityChainling> team,
            PvpEligibilityCatalog catalog,
            int rosterMin,
            int rosterMax)
        {
            int count = team != null ? team.Count : 0;
            if (count < Math.Max(1, rosterMin) || count > rosterMax)
                return PvpEligibilityResult.Fail("team_size", -1, -1);

            int ruleCount = rules != null ? rules.Count : 0;
            for (int ruleIndex = 0; ruleIndex < ruleCount; ruleIndex++)
            {
                PvpEligibilityRule rule = rules[ruleIndex];
                string scope = rule != null ? rule.scope : null;
                if (scope == "team")
                {
                    string teamReason = TeamRuleError(rule, team);
                    if (teamReason != null)
                        return PvpEligibilityResult.Fail(teamReason, -1, ruleIndex);
                    continue;
                }

                if (scope != "chainling")
                    return PvpEligibilityResult.Fail("rule_unsupported", -1, ruleIndex);
                for (int i = 0; i < count; i++)
                {
                    string reason = ChainlingRuleError(rule, team[i], catalog);
                    if (reason != null)
                        return PvpEligibilityResult.Fail(reason, i, ruleIndex);
                }
            }

            return PvpEligibilityResult.Pass;
        }

        /// <summary>Chainling-scope rules only, for the team picker's per-chainling reason chips.</summary>
        public static PvpEligibilityResult EvaluateChainling(
            IReadOnlyList<PvpEligibilityRule> rules,
            PvpEligibilityChainling chainling,
            PvpEligibilityCatalog catalog)
        {
            int ruleCount = rules != null ? rules.Count : 0;
            for (int ruleIndex = 0; ruleIndex < ruleCount; ruleIndex++)
            {
                PvpEligibilityRule rule = rules[ruleIndex];
                string scope = rule != null ? rule.scope : null;
                if (scope == "team")
                    continue;
                if (scope != "chainling")
                    return PvpEligibilityResult.Fail("rule_unsupported", 0, ruleIndex);
                string reason = ChainlingRuleError(rule, chainling, catalog);
                if (reason != null)
                    return PvpEligibilityResult.Fail(reason, 0, ruleIndex);
            }

            return PvpEligibilityResult.Pass;
        }

        private static string TeamRuleError(PvpEligibilityRule rule, IReadOnlyList<PvpEligibilityChainling> team)
        {
            if (rule.field == "unique_species" && rule.op == "is_true")
            {
                var seen = new HashSet<string>(StringComparer.Ordinal);
                int count = team != null ? team.Count : 0;
                for (int i = 0; i < count; i++)
                {
                    if (!seen.Add(Norm(team[i] != null ? team[i].SpeciesId : null)))
                        return "duplicate_species";
                }
                return null;
            }

            return "rule_unsupported";
        }

        private static string ChainlingRuleError(PvpEligibilityRule rule, PvpEligibilityChainling chainling, PvpEligibilityCatalog catalog)
        {
            var values = new List<string>();
            if (rule.values != null)
            {
                for (int i = 0; i < rule.values.Length; i++)
                    values.Add(Norm(rule.values[i]));
            }

            switch (rule.field)
            {
                case "species":
                    return SetRule(rule.op, values, new[] { Norm(chainling != null ? chainling.SpeciesId : null) }, "species_not_allowed");
                case "type":
                {
                    if (!TryGetSpecies(chainling, catalog, out PvpEligibilitySpecies species))
                        return "species_unknown";
                    var types = new List<string>(2);
                    AddType(types, species.PrimaryType);
                    AddType(types, species.SecondaryType);
                    return SetRule(rule.op, values, types, "type_not_allowed");
                }
                case "stars":
                    return RangeRule(rule, chainling != null ? chainling.Stars : 0, "stars_out_of_range");
                case "rebirth":
                    return RangeRule(rule, chainling != null ? chainling.RebirthCount : 0, "rebirth_out_of_range");
                case "evolution_stage":
                    return RangeRule(rule, chainling != null ? chainling.EvolutionStage : 0, "evolution_stage_out_of_range");
                case "base_stat_total":
                {
                    if (!TryGetSpecies(chainling, catalog, out PvpEligibilitySpecies species))
                        return "species_unknown";
                    return RangeRule(rule, species.BaseStatTotal, "base_stat_total_out_of_range");
                }
                case "move":
                {
                    bool hit = false;
                    List<string> moves = MoveIds(chainling);
                    for (int i = 0; i < moves.Count && !hit; i++)
                        hit = values.Contains(Norm(moves[i]));
                    if (rule.op == "has_any")
                        return hit ? null : "move_required";
                    if (rule.op == "has_none")
                        return hit ? "move_banned" : null;
                    return "rule_unsupported";
                }
                case "move_rarity":
                {
                    if (rule.op != "max" || values.Count != 1)
                        return "rule_unsupported";
                    int cap = RarityRank(values[0]);
                    if (cap < 0)
                        return "rule_unsupported";
                    foreach (string id in MoveIds(chainling))
                    {
                        if (catalog == null || !catalog.Moves.TryGetValue(id, out PvpEligibilityMove move))
                            return "move_unknown";
                        if (RarityRank(Norm(move.Rarity)) > cap)
                            return "move_rarity_too_high";
                    }
                    return null;
                }
                case "move_category":
                {
                    if (rule.op != "has_none")
                        return "rule_unsupported";
                    foreach (string id in MoveIds(chainling))
                    {
                        if (catalog == null || !catalog.Moves.TryGetValue(id, out PvpEligibilityMove move))
                            return "move_unknown";
                        if (values.Contains(Norm(move.Category)))
                            return "move_category_banned";
                    }
                    return null;
                }
                default:
                    return "rule_unsupported";
            }
        }

        private static string SetRule(string op, List<string> values, IReadOnlyList<string> subject, string reason)
        {
            bool hit = false;
            for (int i = 0; i < subject.Count && !hit; i++)
                hit = values.Contains(subject[i]);
            if (op == "in")
                return hit ? null : reason;
            if (op == "not_in")
                return hit ? reason : null;
            return "rule_unsupported";
        }

        private static string RangeRule(PvpEligibilityRule rule, int value, string reason)
        {
            if (rule.op != "range")
                return "rule_unsupported";
            if (rule.min >= 0 && value < rule.min)
                return reason;
            if (rule.max >= 0 && value > rule.max)
                return reason;
            return null;
        }

        private static bool TryGetSpecies(PvpEligibilityChainling chainling, PvpEligibilityCatalog catalog, out PvpEligibilitySpecies species)
        {
            species = default;
            if (catalog == null)
                return false;
            string id = (chainling != null && chainling.SpeciesId != null ? chainling.SpeciesId : string.Empty).Trim();
            return catalog.Species.TryGetValue(id, out species) || catalog.Species.TryGetValue(id.ToLowerInvariant(), out species);
        }

        private static void AddType(List<string> types, string type)
        {
            string value = Norm(type);
            if (value.Length > 0 && value != "none")
                types.Add(value);
        }

        private static List<string> MoveIds(PvpEligibilityChainling chainling)
        {
            var ids = new List<string>();
            if (chainling == null || chainling.MoveIds == null)
                return ids;
            for (int i = 0; i < chainling.MoveIds.Count; i++)
            {
                string id = (chainling.MoveIds[i] ?? string.Empty).Trim();
                if (id.Length > 0)
                    ids.Add(id);
            }
            return ids;
        }

        private static int RarityRank(string value)
        {
            for (int i = 0; i < RarityOrder.Length; i++)
            {
                if (string.Equals(RarityOrder[i], value, StringComparison.OrdinalIgnoreCase))
                    return i;
            }
            return -1;
        }

        private static string Norm(string value)
        {
            return (value ?? string.Empty).Trim().ToLowerInvariant();
        }
    }
}
