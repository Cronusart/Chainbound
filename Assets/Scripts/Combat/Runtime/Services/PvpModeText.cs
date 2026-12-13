using System;
using System.Collections.Generic;
using System.Text;

namespace Chainbound.Combat
{
    /// <summary>Player-facing copy for PvP modes: rule summaries, schedule lines and eligibility reasons.</summary>
    public static class PvpModeText
    {
        /// <summary>One line per rule, for example "Types: Gas, Forked" or "Stars: 3 or fewer".</summary>
        public static List<string> DescribeRules(PvpModeDefinition mode)
        {
            var lines = new List<string>();
            if (mode == null)
                return lines;

            int min = mode.RosterMin;
            int max = mode.RosterMax;
            lines.Add(min == max ? $"Team: {max} chainling{(max == 1 ? "" : "s")}" : $"Team: {min} to {max} chainlings");
            if (mode.eligibility == null)
                return lines;
            for (int i = 0; i < mode.eligibility.Count; i++)
            {
                string line = DescribeRule(mode.eligibility[i]);
                if (!string.IsNullOrEmpty(line))
                    lines.Add(line);
            }
            return lines;
        }

        public static string DescribeRule(PvpEligibilityRule rule)
        {
            if (rule == null)
                return string.Empty;
            string list = rule.values != null ? string.Join(", ", rule.values) : string.Empty;
            switch (rule.field)
            {
                case "species":
                    return rule.op == "not_in" ? $"Banned species: {list}" : $"Species: {list}";
                case "type":
                    return rule.op == "not_in" ? $"Banned types: {list}" : $"Types: {list}";
                case "stars":
                    return "Stars: " + Range(rule);
                case "rebirth":
                    return "Rebirths: " + Range(rule);
                case "evolution_stage":
                    return "Evolution stage: " + Range(rule);
                case "base_stat_total":
                    return "Base stat total: " + Range(rule);
                case "move":
                    return rule.op == "has_any" ? $"Must know one of: {list}" : $"Banned moves: {list}";
                case "move_rarity":
                    return $"Moves up to {list} rarity";
                case "move_category":
                    return list.IndexOf("Passive", StringComparison.OrdinalIgnoreCase) >= 0 && rule.values.Length == 1
                        ? "No passive moves"
                        : $"Banned move kinds: {list}";
                case "unique_species":
                    return "No duplicate species";
                default:
                    return "Special rule (update the game to see it)";
            }
        }

        public static string Reason(string reason)
        {
            switch (reason)
            {
                case "team_size": return "Wrong team size";
                case "species_not_allowed": return "Species not allowed";
                case "species_unknown": return "Unknown species";
                case "type_not_allowed": return "Type not allowed";
                case "stars_out_of_range": return "Star count not allowed";
                case "rebirth_out_of_range": return "Rebirth count not allowed";
                case "evolution_stage_out_of_range": return "Evolution stage not allowed";
                case "base_stat_total_out_of_range": return "Base stat total not allowed";
                case "move_banned": return "Knows a banned move";
                case "move_required": return "Missing a required move";
                case "move_rarity_too_high": return "Move rarity too high";
                case "move_category_banned": return "Knows a banned kind of move";
                case "move_unknown": return "Unknown move";
                case "duplicate_species": return "Duplicate species";
                case "rule_unsupported": return "Update the game for this mode";
                default: return string.IsNullOrEmpty(reason) ? string.Empty : reason;
            }
        }

        /// <summary>"Opens in 2d 4h", "Ends in 5h 12m", or empty for an always-on mode.</summary>
        public static string Window(PvpModeDefinition mode, long nowUnix)
        {
            if (mode == null)
                return string.Empty;
            if (mode.startsAtUnix > 0 && nowUnix < mode.startsAtUnix)
                return "Opens in " + Duration(mode.startsAtUnix - nowUnix);
            if (mode.endsAtUnix > 0 && nowUnix < mode.endsAtUnix)
                return "Ends in " + Duration(mode.endsAtUnix - nowUnix);
            if (mode.endsAtUnix > 0)
                return "Ended";
            return string.Empty;
        }

        /// <summary>Rules plus the read-only match board: turn timer, forfeit, search limit, no rating, no wager.</summary>
        public static List<string> DescribeMatchSettings(PvpModeDefinition mode, MatchmakingConfigSO board)
        {
            var lines = DescribeRules(mode);
            int turn = board != null ? board.turnActionTimeLimitSeconds : 60;
            int misses = board != null ? board.turnForfeitMissedTurns : 3;
            int search = board != null ? board.queueTimeoutSeconds : 120;
            lines.Add($"Turn timer: {turn}s");
            lines.Add($"Forfeit after {misses} missed turns");
            lines.Add("Search up to " + (search < 3600 ? Clock(search) : Duration(search)));
            lines.Add(mode != null && string.Equals(mode.kind, "ranked", StringComparison.OrdinalIgnoreCase)
                ? "Rated"
                : "No rating");
            lines.Add("No wager");
            return lines;
        }

        /// <summary>Live countdown to a unix instant. Empty when the instant is unset.</summary>
        public static string Countdown(long nowUnix, long targetUnix)
        {
            if (targetUnix <= 0)
                return string.Empty;
            long delta = targetUnix - nowUnix;
            if (delta <= 0)
                return "Ended";
            if (delta < 3600)
                return Clock((int)delta);
            return Duration(delta);
        }

        public static string Clock(int seconds)
        {
            seconds = Math.Max(0, seconds);
            return $"{seconds / 60}:{seconds % 60:00}";
        }

        public static string Duration(long seconds)
        {
            seconds = Math.Max(0, seconds);
            long days = seconds / 86400;
            long hours = seconds % 86400 / 3600;
            long minutes = seconds % 3600 / 60;
            if (days > 0)
                return $"{days}d {hours}h";
            if (hours > 0)
                return $"{hours}h {minutes}m";
            return $"{Math.Max(1, minutes)}m";
        }

        private static string Range(PvpEligibilityRule rule)
        {
            if (rule.min >= 0 && rule.max >= 0)
                return rule.min == rule.max ? $"exactly {rule.min}" : $"{rule.min} to {rule.max}";
            if (rule.max >= 0)
                return $"{rule.max} or fewer";
            if (rule.min >= 0)
                return $"{rule.min} or more";
            return "any";
        }

        public static string Join(IEnumerable<string> lines, string separator = " | ")
        {
            var sb = new StringBuilder();
            foreach (string line in lines)
            {
                if (string.IsNullOrEmpty(line))
                    continue;
                if (sb.Length > 0)
                    sb.Append(separator);
                sb.Append(line);
            }
            return sb.ToString();
        }
    }
}
