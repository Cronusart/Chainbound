using System;
using System.Text;

namespace Chainbound.Combat
{
    /// <summary>
    /// The one place narration, popups and logs get effect words from. It wraps the Effects v2
    /// formatter (<see cref="CombatEffectChipFormatter"/>) so a status or stat is never called one
    /// thing on the HUD and another in a sentence. Glossary names follow PASSIVES_AND_STATUSES_V4 (e):
    /// Burn, Charged, Drained, Regen, Exposed, Isolated, Trapped, Glitched, Sealed, Locked, Leak.
    /// </summary>
    public static class CombatEffectGlossary
    {
        /// <summary>Sentence name for a status: "Burn", "Drained", "Taxed", "Thread Lock".</summary>
        public static string StatusName(StatusId statusId)
        {
            switch (statusId)
            {
                case StatusId.Rugged:
                case StatusId.Kindled:
                    return "Burn";
                case StatusId.Drained:
                case StatusId.MEVExtracted:
                    return "Drained";
                case StatusId.Pumped:
                case StatusId.Yield:
                    return "Charged";
                case StatusId.Drip:
                case StatusId.Siphoned:
                    return "Regen";
                case StatusId.Exposed:
                case StatusId.ExploitMark:
                    return "Exposed";
                case StatusId.FrozenAssets:
                    return "Trapped";
                case StatusId.GlitchedMind:
                    return "Glitched";
                case StatusId.EncryptedSeal:
                    return "Sealed";
                case StatusId.CipherLocked:
                    return "Locked";
                case StatusId.Leaked:
                    return "Leak";
                case StatusId.CascadeFailure:
                    return "Cascade";
                case StatusId.Splinter:
                    return "Focus";
                case StatusId.FOMO:
                    return "FOMO";
                case StatusId.FUD:
                    return "FUD";
                case StatusId.HODLed:
                    return "HODLed";
                case StatusId.FiftyOnePercentAttacked:
                    return "51% Attacked";
                case StatusId.DamageIntercept:
                    return "Intercept";
                case StatusId.None:
                    return string.Empty;
                default:
                    return CombatNarrationText.SplitWords(statusId.ToString());
            }
        }

        /// <summary>Plain rule in sentence case: "next regen cut to +1", "burn 6%, re-hit 12%".</summary>
        public static string StatusRule(StatusId statusId)
        {
            return SentenceCase(CombatEffectChipFormatter.GetPlainRule(statusId));
        }

        /// <summary>The HUD stat word: "M.ATK", "SPD", "ACC".</summary>
        public static string StageWord(CoreStat stat)
        {
            CombatStageStat combat = CombatEffectChipFormatter.ToCombatStage(stat);
            return (int)combat < 0 ? stat.ToString().ToUpperInvariant() : CombatEffectChipFormatter.StageLabel(combat);
        }

        public static string StageWord(CombatStageStat stat)
        {
            return CombatEffectChipFormatter.StageLabel(stat);
        }

        /// <summary>The stat a <see cref="CombatEventType.StageChanged"/> event moved, as the HUD word.</summary>
        public static string StageWord(CombatEvent evt)
        {
            return IsCombatStageEvent(evt)
                ? StageWord((CombatStageStat)(int)evt.floatValue)
                : StageWord(evt.coreStat);
        }

        /// <summary>Stat name for sentences: "Melee Def", "Speed", "Accuracy" (the HUD's long name).</summary>
        public static string StageSentenceWord(CoreStat stat)
        {
            CombatStageStat combat = CombatEffectChipFormatter.ToCombatStage(stat);
            return (int)combat < 0 ? CombatNarrationText.SplitWords(stat.ToString()) : StageSentenceWord(combat);
        }

        public static string StageSentenceWord(CombatStageStat stat)
        {
            string upper = CombatEffectChipFormatter.StageLongName(stat);
            var sb = new StringBuilder(upper.Length);
            bool capital = true;
            for (int i = 0; i < upper.Length; i++)
            {
                char c = upper[i];
                sb.Append(capital ? char.ToUpperInvariant(c) : char.ToLowerInvariant(c));
                capital = c == ' ';
            }
            return sb.ToString();
        }

        public static string StageSentenceWord(CombatEvent evt)
        {
            return IsCombatStageEvent(evt)
                ? StageSentenceWord((CombatStageStat)(int)evt.floatValue)
                : StageSentenceWord(evt.coreStat);
        }

        /// <summary>True for Accuracy/Evasion style changes logged by <see cref="CombatEventLog.LogCombatStageChange"/>.</summary>
        public static bool IsCombatStageEvent(CombatEvent evt)
        {
            return evt.eventType == CombatEventType.StageChanged && evt.boolValue;
        }

        /// <summary>Popup label for a stage event: "M.ATK +1". Matches the HUD chip.</summary>
        public static string StagePopupLabel(CombatEvent evt)
        {
            string stat = StageWord(evt);
            int delta = evt.intValue;
            if (delta == 0)
                return stat;
            return $"{stat} {(delta > 0 ? "+" : string.Empty)}{delta}";
        }

        /// <summary>
        /// Lowercases an all-caps rule but keeps stat and unit tokens (M.ATK, SPD, AP, HP, DMG) as the HUD prints them.
        /// </summary>
        public static string SentenceCase(string rule)
        {
            if (string.IsNullOrWhiteSpace(rule))
                return string.Empty;
            string[] words = rule.Trim().Split(' ');
            var sb = new StringBuilder(rule.Length);
            for (int i = 0; i < words.Length; i++)
            {
                if (i > 0)
                    sb.Append(' ');
                sb.Append(KeepsCase(words[i]) ? words[i] : words[i].ToLowerInvariant());
            }
            return sb.ToString();
        }

        private static bool KeepsCase(string word)
        {
            string core = word.Trim(',', '.', ';', ':');
            switch (core)
            {
                case "AP":
                case "HP":
                case "DMG":
                case "MAXHP":
                case "SPD":
                case "ACC":
                case "EVA":
                case "DEF":
                case "CRIT":
                    return true;
            }
            return core.StartsWith("M.", StringComparison.Ordinal) || core.StartsWith("R.", StringComparison.Ordinal);
        }
    }
}
