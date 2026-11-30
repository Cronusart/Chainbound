using System;
using System.Collections.Generic;
using System.Globalization;
using UnityEngine;

namespace Chainbound.Combat
{
    public enum PvpModeKind
    {
        Casual,
        Ranked,
        Cup,
        Tournament,
    }

    public enum PvpRuleField
    {
        Species,
        Type,
        Stars,
        Rebirth,
        EvolutionStage,
        BaseStatTotal,
        Move,
        MoveRarity,
        MoveCategory,
        UniqueSpecies,
    }

    public enum PvpRuleOp
    {
        In,
        NotIn,
        Range,
        HasAny,
        HasNone,
        Max,
        IsTrue,
    }

    /// <summary>Inspector form of one eligibility rule. <see cref="ToWire"/> gives the shared wire shape.</summary>
    [Serializable]
    public sealed class PvpModeRuleAuthoring
    {
        public PvpRuleField field = PvpRuleField.Type;
        public PvpRuleOp op = PvpRuleOp.In;
        [Tooltip("Species ids, type names, move ids, a rarity name or move categories, depending on the field. Case-insensitive.")]
        public List<string> values = new List<string>();
        [Tooltip("Range rules only. -1 = no minimum.")]
        public int min = -1;
        [Tooltip("Range rules only. -1 = no maximum.")]
        public int max = -1;

        public PvpEligibilityRule ToWire()
        {
            bool range = op == PvpRuleOp.Range;
            var trimmed = new List<string>();
            if (!range && values != null)
            {
                for (int i = 0; i < values.Count; i++)
                {
                    string value = (values[i] ?? string.Empty).Trim();
                    if (value.Length > 0)
                        trimmed.Add(value);
                }
            }

            return new PvpEligibilityRule
            {
                scope = field == PvpRuleField.UniqueSpecies ? "team" : "chainling",
                field = FieldName(field),
                op = OpName(op),
                values = trimmed.ToArray(),
                min = range ? Math.Max(-1, min) : -1,
                max = range ? Math.Max(-1, max) : -1,
            };
        }

        /// <summary>Null when the field and op go together and the values make sense.</summary>
        public string Problem()
        {
            switch (field)
            {
                case PvpRuleField.Species:
                case PvpRuleField.Type:
                    if (op != PvpRuleOp.In && op != PvpRuleOp.NotIn)
                        return $"{field} takes In or NotIn.";
                    if (CountValues() == 0)
                        return $"{field} needs at least one value.";
                    for (int i = 0; field == PvpRuleField.Type && i < values.Count; i++)
                    {
                        string value = (values[i] ?? string.Empty).Trim();
                        if (value.Length > 0 && (!Enum.TryParse(value, true, out ChainlingType type) || type == ChainlingType.None))
                            return $"Unknown type '{value}'.";
                    }
                    return null;
                case PvpRuleField.Stars:
                case PvpRuleField.Rebirth:
                case PvpRuleField.EvolutionStage:
                case PvpRuleField.BaseStatTotal:
                    if (op != PvpRuleOp.Range)
                        return $"{field} takes Range.";
                    if (min < 0 && max < 0)
                        return $"{field} needs a min or a max.";
                    return min >= 0 && max >= 0 && min > max ? $"{field} min is above max." : null;
                case PvpRuleField.Move:
                    if (op != PvpRuleOp.HasAny && op != PvpRuleOp.HasNone)
                        return "Move takes HasAny or HasNone.";
                    return CountValues() == 0 ? "Move needs at least one move id." : null;
                case PvpRuleField.MoveRarity:
                    if (op != PvpRuleOp.Max)
                        return "MoveRarity takes Max.";
                    if (CountValues() != 1)
                        return "MoveRarity needs exactly one rarity name.";
                    return Enum.TryParse(FirstValue(), true, out RarityTier _) ? null : $"Unknown rarity '{FirstValue()}'.";
                case PvpRuleField.MoveCategory:
                    if (op != PvpRuleOp.HasNone)
                        return "MoveCategory takes HasNone.";
                    if (CountValues() == 0)
                        return "MoveCategory needs at least one category.";
                    for (int i = 0; i < values.Count; i++)
                    {
                        string value = (values[i] ?? string.Empty).Trim();
                        if (value.Length > 0 && !Enum.TryParse(value, true, out MoveCategory _))
                            return $"Unknown move category '{value}'.";
                    }
                    return null;
                case PvpRuleField.UniqueSpecies:
                    return op == PvpRuleOp.IsTrue ? null : "UniqueSpecies takes IsTrue.";
                default:
                    return $"Unsupported field {field}.";
            }
        }

        private int CountValues()
        {
            int count = 0;
            if (values == null)
                return 0;
            for (int i = 0; i < values.Count; i++)
            {
                if (!string.IsNullOrWhiteSpace(values[i]))
                    count++;
            }
            return count;
        }

        private string FirstValue()
        {
            for (int i = 0; values != null && i < values.Count; i++)
            {
                if (!string.IsNullOrWhiteSpace(values[i]))
                    return values[i].Trim();
            }
            return string.Empty;
        }

        public static string FieldName(PvpRuleField field)
        {
            switch (field)
            {
                case PvpRuleField.Species: return "species";
                case PvpRuleField.Type: return "type";
                case PvpRuleField.Stars: return "stars";
                case PvpRuleField.Rebirth: return "rebirth";
                case PvpRuleField.EvolutionStage: return "evolution_stage";
                case PvpRuleField.BaseStatTotal: return "base_stat_total";
                case PvpRuleField.Move: return "move";
                case PvpRuleField.MoveRarity: return "move_rarity";
                case PvpRuleField.MoveCategory: return "move_category";
                case PvpRuleField.UniqueSpecies: return "unique_species";
                default: return field.ToString().ToLowerInvariant();
            }
        }

        public static string OpName(PvpRuleOp op)
        {
            switch (op)
            {
                case PvpRuleOp.In: return "in";
                case PvpRuleOp.NotIn: return "not_in";
                case PvpRuleOp.Range: return "range";
                case PvpRuleOp.HasAny: return "has_any";
                case PvpRuleOp.HasNone: return "has_none";
                case PvpRuleOp.Max: return "max";
                case PvpRuleOp.IsTrue: return "is_true";
                default: return op.ToString().ToLowerInvariant();
            }
        }
    }

    /// <summary>
    /// One PvP mode: Casual, a monthly cup, later Ranked. The ruleset (combat rules) must ship in the build;
    /// the eligibility rules and schedule are exported to the server and can change without an app update.
    /// Export with Tools/Chainbound/PvP/Export Mode Catalog.
    /// </summary>
    [CreateAssetMenu(fileName = "PvpMode", menuName = "Chainbound/Combat/PvP/Mode Definition")]
    public sealed class PvpModeDefinitionSO : ScriptableObject
    {
        [Header("Identity")]
        [Tooltip("Lower-case letters, digits and underscores. Stored on queue rows and matches; never rename a live mode.")]
        public string modeId = "casual";
        public string displayName = "Casual";
        [TextArea(2, 4)] public string description = "Open battles. No rating.";
        public PvpModeKind kind = PvpModeKind.Casual;
        public bool enabled = true;
        [Tooltip("Lower sorts first in the Colosseum.")]
        public int sortOrder;

        [Header("Battle")]
        [Tooltip("Combat rules for the battle. Must be listed in the mode catalog's rulesets so it ships in the build.")]
        public CombatRulesetSO ruleset;
        [Range(1, 3)] public int rosterMin = 1;
        [Range(1, 3)] public int rosterMax = 3;

        [Header("Schedule (UTC, ISO 8601; empty = no bound)")]
        [Tooltip("For example 2026-12-01T00:00:00Z.")]
        public string startsAtUtc = string.Empty;
        public string endsAtUtc = string.Empty;

        [Header("Eligibility (all rules must pass)")]
        public List<PvpModeRuleAuthoring> rules = new List<PvpModeRuleAuthoring>();

        public static readonly System.Text.RegularExpressions.Regex ModeIdPattern =
            new System.Text.RegularExpressions.Regex("^[a-z0-9_]{1,48}$");

        public PvpModeDefinition ToWire()
        {
            var eligibility = new List<PvpEligibilityRule>();
            if (rules != null)
            {
                for (int i = 0; i < rules.Count; i++)
                {
                    if (rules[i] != null)
                        eligibility.Add(rules[i].ToWire());
                }
            }

            TryParseUtc(startsAtUtc, out long starts);
            TryParseUtc(endsAtUtc, out long ends);
            return new PvpModeDefinition
            {
                modeId = (modeId ?? string.Empty).Trim(),
                displayName = (displayName ?? string.Empty).Trim(),
                description = (description ?? string.Empty).Trim(),
                kind = kind.ToString().ToLowerInvariant(),
                rulesetId = ruleset != null ? (ruleset.rulesetId ?? string.Empty).Trim() : string.Empty,
                rosterMin = rosterMin,
                rosterMax = rosterMax,
                startsAtUnix = starts,
                endsAtUnix = ends,
                enabled = enabled,
                sortOrder = sortOrder,
                eligibility = eligibility,
            };
        }

        /// <summary>Authoring problems that block an export.</summary>
        public List<string> Problems()
        {
            var problems = new List<string>();
            string id = (modeId ?? string.Empty).Trim();
            if (!ModeIdPattern.IsMatch(id))
                problems.Add($"modeId '{modeId}' must be lower-case letters, digits or underscores (max 48).");
            if (string.IsNullOrWhiteSpace(displayName))
                problems.Add("displayName is empty.");
            if (ruleset == null || string.IsNullOrWhiteSpace(ruleset.rulesetId))
                problems.Add("ruleset is not set.");
            if (rosterMin > rosterMax)
                problems.Add("rosterMin is above rosterMax.");
            if (!TryParseUtc(startsAtUtc, out long starts))
                problems.Add($"startsAtUtc '{startsAtUtc}' is not an ISO 8601 UTC time.");
            if (!TryParseUtc(endsAtUtc, out long ends))
                problems.Add($"endsAtUtc '{endsAtUtc}' is not an ISO 8601 UTC time.");
            if (starts > 0 && ends > 0 && ends <= starts)
                problems.Add("endsAtUtc is not after startsAtUtc.");
            for (int i = 0; rules != null && i < rules.Count; i++)
            {
                string problem = rules[i] != null ? rules[i].Problem() : "empty rule.";
                if (problem != null)
                    problems.Add($"rule {i}: {problem}");
            }
            return problems;
        }

        /// <summary>Empty parses to 0 (no bound).</summary>
        public static bool TryParseUtc(string value, out long unixSeconds)
        {
            unixSeconds = 0;
            if (string.IsNullOrWhiteSpace(value))
                return true;
            if (!DateTimeOffset.TryParse(
                    value.Trim(),
                    CultureInfo.InvariantCulture,
                    DateTimeStyles.AssumeUniversal | DateTimeStyles.AdjustToUniversal,
                    out DateTimeOffset parsed))
                return false;
            unixSeconds = parsed.ToUnixTimeSeconds();
            return true;
        }
    }
}
