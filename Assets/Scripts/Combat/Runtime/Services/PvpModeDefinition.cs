using System;
using System.Collections.Generic;

namespace Chainbound.Combat
{
    /// <summary>
    /// A PvP mode as get_pvp_config sends it: what the queue is, which in-build ruleset runs the battle,
    /// and who may enter. Same shape as PvpModeDefinition in Supabase/functions/_shared/pvp_modes.ts.
    /// </summary>
    [Serializable]
    public sealed class PvpModeDefinition
    {
        public const string CasualModeId = "casual";

        public string modeId;
        public string displayName;
        public string description;
        /// <summary>casual | ranked | cup | tournament.</summary>
        public string kind;
        public string rulesetId;
        public int rosterMin = 1;
        public int rosterMax = CombatConstants.ROSTER_SIZE;
        /// <summary>Unix seconds; 0 means no bound.</summary>
        public long startsAtUnix;
        public long endsAtUnix;
        public bool enabled = true;
        public int sortOrder;
        public List<PvpEligibilityRule> eligibility = new List<PvpEligibilityRule>();

        public int RosterMax => Math.Max(1, Math.Min(CombatConstants.ROSTER_SIZE, rosterMax > 0 ? rosterMax : CombatConstants.ROSTER_SIZE));
        public int RosterMin => Math.Max(1, Math.Min(RosterMax, rosterMin > 0 ? rosterMin : 1));

        public bool IsOpen(long nowUnix)
        {
            if (!enabled)
                return false;
            if (startsAtUnix > 0 && nowUnix < startsAtUnix)
                return false;
            return endsAtUnix <= 0 || nowUnix < endsAtUnix;
        }

        public bool HasRestrictions => eligibility != null && eligibility.Count > 0;

        public static PvpModeDefinition DefaultCasual(string rulesetId)
        {
            return new PvpModeDefinition
            {
                modeId = CasualModeId,
                displayName = "Casual",
                description = "Open battles. No rating.",
                kind = "casual",
                rulesetId = string.IsNullOrWhiteSpace(rulesetId) ? "pvp_casual" : rulesetId,
            };
        }
    }
}
