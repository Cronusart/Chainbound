using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;
using Chainbound.Combat.Core;
using UnityEngine;

namespace Chainbound.Combat
{
    /// <summary>
    /// Player-facing copy for the post-battle report and rewards pages: page titles, the rewards
    /// headline, the spoils list (RAM, materials, items), the battle log and the control hints.
    /// Pure functions, so tests can pin the voice and keep settlement jargon off the screen.
    /// </summary>
    public static class PostBattleRewardsCopy
    {
        public const string LogButtonOpen = "BATTLE LOG";
        public const string LogButtonClose = "CLOSE LOG";
        public const string HintContinueFocused = "A Continue   UP Battle log";
        public const string HintLogFocused = "A Read battle log   DOWN Continue";
        public const string HintContinueOnly = "A Continue";
        public const string HintReadingScroll = "UP/DOWN Scroll   B Back";
        public const string HintReadingStatic = "B Back";

        public const string SpoilsTitle = "SPOILS";
        public const string AftermathTitle = "AFTERMATH";
        public const string MaterialsPending = "Gathering materials…";
        public const string NothingFound = "Nothing found this time.";
        public const string DefeatIntro = "Overwhelmed! Your team falls back to your last recovery point.";
        public const string DefeatNoRecovery = "Rest up before your next battle.";
        public const string NewCaptureTag = "NEW!";
        public const string UnstitchingPickName = "Unstitching Pick";
        public const string EmptyBattleLog = "Nothing was recorded for this battle.";

        /// <summary>TMP sprite asset holding one 64×64 portrait per material family (Resources/Sprite Assets).</summary>
        public const string MaterialIconAsset = MaterialIconSprites.Asset;
        public const string MaterialIconResourcePath = MaterialIconSprites.ResourcePath;

        private const string SubtitleColor = "#D9E8DE";
        private const string GearColor = "#FFC46B";
        private const string NoteColor = "#CFE3D6";
        private const string MutedColor = "#A9C2B5";
        private const string ItemColor = "#F2EBD3";
        private const string TurnHeaderColor = "#A14A1F";

        private static readonly string[] GradeOrder = { "resonant", "pristine", "refined", "raw" };

        /// <summary>One line in the spoils list, already ordered rarest first.</summary>
        public readonly struct SpoilsLine
        {
            public readonly string Name;
            public readonly int Quantity;
            public readonly Color Color;

            /// <summary>Sprite name in <see cref="MaterialIconAsset"/> drawn before the line, or empty.</summary>
            public readonly string Icon;

            public SpoilsLine(string name, int quantity, Color color, string icon = "")
            {
                Name = name;
                Quantity = quantity;
                Color = color;
                Icon = icon ?? string.Empty;
            }

            public override string ToString() => Name + "  ×" + Quantity.ToString(CultureInfo.InvariantCulture);
        }

        // ------------------------------------------------------------------ rewards page

        public static string RewardsTitle(BattleOutcomeKind kind)
        {
            switch (kind)
            {
                case BattleOutcomeKind.Capture:
                    return "CAPTURED!";
                case BattleOutcomeKind.Defeat:
                    return "REGROUP";
                case BattleOutcomeKind.Draw:
                    return "STALEMATE";
                default:
                    return "BATTLE REWARDS";
            }
        }

        /// <summary>
        /// The sentence under the rewards title. Says who grew from the fight in game terms; RAM and
        /// saving are never mentioned here (the spoils panel reports RAM from the receipt).
        /// </summary>
        public static string RewardsIntro(
            bool didCapture,
            BattleOutcomeKind kind,
            string capturedDisplayName,
            BattleRewardSummary summary)
        {
            string earners = JoinNames(CollectXpEarners(summary));
            if (didCapture)
            {
                string name = string.IsNullOrWhiteSpace(capturedDisplayName)
                    ? "Your new Chainling"
                    : Capitalize(capturedDisplayName.Trim());
                string captured = name + " joined your Chainlings!";
                return earners.Length > 0 ? captured + " " + earners + " gained experience." : captured;
            }

            if (kind == BattleOutcomeKind.Draw)
                return "Neither side gave ground. No experience this time.";
            if (kind == BattleOutcomeKind.Defeat)
                return DefeatIntro;
            if (earners.Length == 0)
                return "The win is yours, but no experience this time.";
            return earners + " gained experience!";
        }

        public static string GearBonusLine(int partyXpPercent, int benchSharePoints)
        {
            var parts = new List<string>(2);
            if (partyXpPercent > 0)
                parts.Add("Party XP +" + partyXpPercent.ToString(CultureInfo.InvariantCulture) + "%");
            if (benchSharePoints > 0)
                parts.Add("Bench training +" + benchSharePoints.ToString(CultureInfo.InvariantCulture) + "%");
            return parts.Count == 0 ? string.Empty : "Gear bonus: " + string.Join("  ·  ", parts);
        }

        /// <summary>Title on its own line, then the subtitle and an optional gear line, styled for the header plate.</summary>
        public static string ComposeHeadline(string title, string subtitle, string gearLine = null)
        {
            var builder = new StringBuilder(160);
            builder.Append("<size=150%>").Append(title ?? string.Empty).Append("</size>");
            if (!string.IsNullOrWhiteSpace(subtitle))
                builder.Append('\n').Append("<color=").Append(SubtitleColor).Append('>').Append(subtitle.Trim()).Append("</color>");
            if (!string.IsNullOrWhiteSpace(gearLine))
                builder.Append('\n').Append("<size=80%><color=").Append(GearColor).Append('>').Append(gearLine.Trim()).Append("</color></size>");
            return builder.ToString();
        }

        public static string RecoveryLine(int recoveryCount, int recoveryPercent)
        {
            if (recoveryCount <= 0)
                return string.Empty;
            string subject = recoveryCount == 1
                ? "1 knocked-out Chainling was"
                : recoveryCount.ToString(CultureInfo.InvariantCulture) + " knocked-out Chainlings were";
            return subject + " patched up to " + Mathf.Clamp(recoveryPercent, 0, 100).ToString(CultureInfo.InvariantCulture) + "% HP.";
        }

        /// <summary>
        /// The RAM line for the spoils panel. Only an applied receipt shows an amount; a missing or
        /// unsettled receipt never shows a local preview number.
        /// </summary>
        public static string RamLine(bool defeatPage, BattleRewardSettlement settlement)
        {
            if (settlement == null ||
                string.Equals(settlement.Status, BattleRewardStatus.Unavailable, StringComparison.Ordinal) ||
                string.Equals(settlement.Status, BattleRewardStatus.Failed, StringComparison.Ordinal))
            {
                return "RAM not confirmed" + Note("Check your balance later");
            }

            if (string.Equals(settlement.Status, BattleRewardStatus.Pending, StringComparison.Ordinal))
                return "RAM syncing…" + Note("Check your balance in a moment");

            if (settlement.AppliedRam > 0)
            {
                string amount = FormatRamAmount(settlement.AppliedRam);
                return settlement.RequestedRam > settlement.AppliedRam
                    ? amount + Note("Daily limit reached")
                    : amount;
            }

            bool dailyCapReached = string.Equals(settlement.Reason, "daily_cap_reached", StringComparison.Ordinal) ||
                                   (settlement.RequestedRam > 0 && settlement.DailyCap.HasValue &&
                                    settlement.DailyEarned.GetValueOrDefault() >= settlement.DailyCap.Value);
            if (dailyCapReached)
                return "Daily RAM limit reached";

            return defeatPage ? "No RAM lost" : "No RAM this time";
        }

        public static string FormatRamAmount(long amount)
        {
            return "+" + Math.Max(0L, amount).ToString("N0", CultureInfo.InvariantCulture) + " RAM";
        }

        // ------------------------------------------------------------------ spoils list

        /// <summary>
        /// Groups a drop receipt into display lines, rarest first: Unstitching Picks, then materials
        /// from Resonant down to Raw, then consumable items. Material names come from the catalog
        /// family ("Refined Float Membrane").
        /// </summary>
        public static List<SpoilsLine> BuildSpoilsLines(
            EquipmentDropReceipt receipt,
            EquipmentCatalog catalog,
            IReadOnlyList<string> itemNames)
        {
            var lines = new List<SpoilsLine>();
            if (receipt != null && receipt.picks > 0)
                lines.Add(new SpoilsLine(UnstitchingPickName, receipt.picks, LibraryCardRarityColors.For(RarityTier.Legendary)));

            if (receipt?.materials != null)
            {
                var totals = new Dictionary<string, int>(StringComparer.Ordinal);
                var keys = new List<KeyValuePair<string, string>>();
                for (int i = 0; i < receipt.materials.Length; i++)
                {
                    EquipmentMaterial material = receipt.materials[i];
                    if (material == null || material.quantity <= 0 || string.IsNullOrWhiteSpace(material.affinity))
                        continue;
                    string grade = NormalizeGrade(material.grade);
                    string key = material.affinity.Trim() + "|" + grade;
                    if (!totals.ContainsKey(key))
                    {
                        totals[key] = 0;
                        keys.Add(new KeyValuePair<string, string>(material.affinity.Trim(), grade));
                    }

                    totals[key] += material.quantity;
                }

                keys.Sort((a, b) =>
                {
                    int byGrade = GradeRank(a.Value).CompareTo(GradeRank(b.Value));
                    if (byGrade != 0)
                        return byGrade;
                    return string.Compare(FamilyName(catalog, a.Key), FamilyName(catalog, b.Key), StringComparison.OrdinalIgnoreCase);
                });

                for (int i = 0; i < keys.Count; i++)
                {
                    string affinity = keys[i].Key;
                    string grade = keys[i].Value;
                    string name = GradeName(grade) + " " + FamilyName(catalog, affinity);
                    lines.Add(new SpoilsLine(name, totals[affinity + "|" + grade], GradeColor(grade), MaterialIconName(affinity)));
                }
            }

            if (itemNames != null)
            {
                Color itemColor = ParseColor(ItemColor);
                for (int i = 0; i < itemNames.Count; i++)
                {
                    if (!string.IsNullOrWhiteSpace(itemNames[i]))
                        lines.Add(new SpoilsLine(itemNames[i].Trim(), 1, itemColor));
                }
            }

            return lines;
        }

        /// <summary>
        /// Rich text for the spoils list label. Pending reads show a gathering line; an empty haul says so. A line's
        /// material portrait is drawn first when <paramref name="iconAvailable"/> confirms the sprite exists (TMP would
        /// print an unresolved sprite tag as text).
        /// </summary>
        public static string FormatSpoilsList(
            IReadOnlyList<SpoilsLine> lines,
            bool materialsPending,
            Func<string, bool> iconAvailable = null)
        {
            var builder = new StringBuilder(256);
            if (lines != null)
            {
                for (int i = 0; i < lines.Count; i++)
                {
                    if (builder.Length > 0)
                        builder.Append('\n');
                    string icon = lines[i].Icon;
                    if (!string.IsNullOrEmpty(icon) && iconAvailable != null && iconAvailable(icon))
                        builder.Append("<sprite=\"").Append(MaterialIconAsset).Append("\" name=\"").Append(icon).Append("\">");
                    builder.Append("<color=#").Append(ColorUtility.ToHtmlStringRGB(lines[i].Color)).Append('>')
                        .Append(lines[i].ToString()).Append("</color>");
                }
            }

            if (materialsPending)
            {
                if (builder.Length > 0)
                    builder.Append('\n');
                builder.Append("<color=").Append(MutedColor).Append('>').Append(MaterialsPending).Append("</color>");
            }
            else if (builder.Length == 0)
            {
                builder.Append("<color=").Append(MutedColor).Append('>').Append(NothingFound).Append("</color>");
            }

            return builder.ToString();
        }

        /// <summary>True when a receipt holds a Pristine or Resonant material or a Pick (worth a bigger sound).</summary>
        public static bool HasRareSpoils(EquipmentDropReceipt receipt)
        {
            if (receipt == null)
                return false;
            if (receipt.picks > 0)
                return true;
            if (receipt.materials == null)
                return false;
            for (int i = 0; i < receipt.materials.Length; i++)
            {
                EquipmentMaterial material = receipt.materials[i];
                if (material == null || material.quantity <= 0)
                    continue;
                string grade = NormalizeGrade(material.grade);
                if (grade == "pristine" || grade == "resonant")
                    return true;
            }

            return false;
        }

        public static bool HasAnySpoils(EquipmentDropReceipt receipt)
        {
            if (receipt == null)
                return false;
            if (receipt.picks > 0)
                return true;
            if (receipt.materials == null)
                return false;
            for (int i = 0; i < receipt.materials.Length; i++)
            {
                if (receipt.materials[i] != null && receipt.materials[i].quantity > 0)
                    return true;
            }

            return false;
        }

        public static string GradeName(string grade)
        {
            switch (NormalizeGrade(grade))
            {
                case "raw":
                    return "Raw";
                case "refined":
                    return "Refined";
                case "pristine":
                    return "Pristine";
                case "resonant":
                    return "Resonant";
                default:
                    return Capitalize(grade ?? string.Empty);
            }
        }

        /// <summary>
        /// The Inventory's screen ink for the grade (<see cref="EquipmentGradeStyle.ScreenInk"/>), so a material reads
        /// the same in both places. The grade's name leads the line, so it never relies on colour alone.
        /// </summary>
        public static Color GradeColor(string grade)
        {
            return EquipmentGradeStyle.ScreenInk(grade);
        }

        /// <summary>"gas" → "material_gas": the family's portrait in <see cref="MaterialIconAsset"/>.</summary>
        public static string MaterialIconName(string affinity)
        {
            return MaterialIconSprites.Name(affinity);
        }

        public static string FamilyName(EquipmentCatalog catalog, string affinity)
        {
            if (catalog?.families != null)
            {
                for (int i = 0; i < catalog.families.Length; i++)
                {
                    EquipmentFamily family = catalog.families[i];
                    if (family != null && string.Equals(family.id, affinity, StringComparison.OrdinalIgnoreCase) &&
                        !string.IsNullOrWhiteSpace(family.name))
                        return family.name.Trim();
                }
            }

            return Capitalize(affinity ?? string.Empty) + " Material";
        }

        // ------------------------------------------------------------------ report page

        public static string Summary(BattleResult result, bool didCapture)
        {
            if (result == null)
                return "Battle complete.";

            var builder = new StringBuilder(256);
            AppendStat(builder, "Turns", Mathf.Max(0, result.turnCount).ToString(CultureInfo.InvariantCulture));
            AppendStat(builder, "Battle time", FormatBattleTime(result.durationSeconds));
            if (result.totalEnemyKOs > 0)
                AppendStat(builder, "Foes defeated", result.totalEnemyKOs.ToString(CultureInfo.InvariantCulture));

            if (didCapture)
            {
                List<BattleCaptureRecord> captures = BattleOutcomePresentation.GetSuccessfulCaptures(result);
                if (captures.Count == 0)
                {
                    AppendStat(builder, "Captured", Capitalize(BattleOutcomePresentation.ResolveCapturedDisplayName(result)));
                }
                else
                {
                    for (int i = 0; i < captures.Count; i++)
                    {
                        BattleCaptureRecord record = captures[i];
                        string value = Capitalize(CaptureResultCopy.ResolveBattleReportSubject(record));
                        if (record != null && record.durationSeconds > 0f)
                            value += " (" + record.durationSeconds.ToString("0.0", CultureInfo.InvariantCulture) + "s)";
                        AppendStat(builder, "Captured", value);
                    }
                }
            }

            return builder.ToString().TrimEnd('\n');
        }

        public static string FormatBattleTime(float seconds)
        {
            int total = Mathf.Max(0, Mathf.RoundToInt(seconds));
            return (total / 60).ToString(CultureInfo.InvariantCulture) + ":" + (total % 60).ToString("00", CultureInfo.InvariantCulture);
        }

        /// <summary>
        /// The readable battle log: one header per turn, one bullet per narration page with a hanging
        /// indent, and the narrator's name only where someone else speaks.
        /// </summary>
        public static string BattleLog(IReadOnlyList<CombatNarrationTranscriptEntry> entries)
        {
            if (entries == null || entries.Count == 0)
                return EmptyBattleLog;

            string narrator = ResolveNarrator(entries);
            var builder = new StringBuilder(entries.Count * 64);
            int displayedTurn = int.MinValue;
            for (int i = 0; i < entries.Count; i++)
            {
                CombatNarrationTranscriptEntry entry = entries[i];
                if (entry == null || string.IsNullOrWhiteSpace(entry.text))
                    continue;

                bool result = entry.kind == CombatNarrationPageKind.BattleResult;
                if (!result && entry.turnIndex != displayedTurn)
                {
                    if (builder.Length > 0)
                        builder.Append('\n');
                    displayedTurn = entry.turnIndex;
                    builder.Append("<color=").Append(TurnHeaderColor).Append("><b>— TURN ")
                        .Append(Mathf.Max(1, displayedTurn).ToString(CultureInfo.InvariantCulture))
                        .Append(" —</b></color>\n");
                }
                else if (result && builder.Length > 0)
                {
                    builder.Append('\n');
                }

                builder.Append(result ? "<b>" : "•<indent=1.1em>");
                string speaker = entry.speaker != null ? entry.speaker.Trim() : string.Empty;
                if (speaker.Length > 0 && !string.Equals(speaker, narrator, StringComparison.OrdinalIgnoreCase))
                    builder.Append("<b>").Append(speaker).Append(":</b> ");
                builder.Append(entry.text.Trim());
                builder.Append(result ? "</b>" : "</indent>").Append('\n');
            }

            return builder.Length == 0 ? EmptyBattleLog : builder.ToString().TrimEnd('\n');
        }

        // ------------------------------------------------------------------ helpers

        private static List<string> CollectXpEarners(BattleRewardSummary summary)
        {
            var names = new List<string>();
            if (summary?.chainlingRewards == null)
                return names;
            for (int i = 0; i < summary.chainlingRewards.Count; i++)
            {
                ChainlingXpReward reward = summary.chainlingRewards[i];
                if (reward == null || reward.xpEarned <= 0)
                    continue;
                string name = !string.IsNullOrWhiteSpace(reward.displayName)
                    ? reward.displayName.Trim()
                    : !string.IsNullOrWhiteSpace(reward.speciesId) ? Capitalize(reward.speciesId.Trim()) : "Your Chainling";
                names.Add(name);
            }

            return names;
        }

        private static string JoinNames(List<string> names)
        {
            if (names == null || names.Count == 0)
                return string.Empty;
            if (names.Count == 1)
                return names[0];
            if (names.Count > 3)
                return "Your team";
            if (names.Count == 2)
                return names[0] + " and " + names[1];
            return names[0] + ", " + names[1] + " and " + names[2];
        }

        private static string ResolveNarrator(IReadOnlyList<CombatNarrationTranscriptEntry> entries)
        {
            var counts = new Dictionary<string, int>(StringComparer.OrdinalIgnoreCase);
            string best = string.Empty;
            int bestCount = 0;
            for (int i = 0; i < entries.Count; i++)
            {
                string speaker = entries[i]?.speaker != null ? entries[i].speaker.Trim() : string.Empty;
                if (speaker.Length == 0)
                    continue;
                counts.TryGetValue(speaker, out int count);
                counts[speaker] = ++count;
                if (count > bestCount)
                {
                    bestCount = count;
                    best = speaker;
                }
            }

            return best;
        }

        private static void AppendStat(StringBuilder builder, string label, string value)
        {
            builder.Append(label).Append("<pos=38%>").Append(value).Append('\n');
        }

        private static string Note(string text)
        {
            return "\n<size=60%><color=" + NoteColor + ">" + text + "</color></size>";
        }

        private static string NormalizeGrade(string grade)
        {
            return string.IsNullOrWhiteSpace(grade) ? string.Empty : grade.Trim().ToLowerInvariant();
        }

        private static int GradeRank(string grade)
        {
            int index = Array.IndexOf(GradeOrder, NormalizeGrade(grade));
            return index < 0 ? GradeOrder.Length : index;
        }

        private static string Capitalize(string text)
        {
            if (string.IsNullOrEmpty(text))
                return text ?? string.Empty;
            return char.ToUpperInvariant(text[0]) + text.Substring(1);
        }

        private static Color ParseColor(string html)
        {
            return ColorUtility.TryParseHtmlString(html, out Color color) ? color : Color.white;
        }
    }
}
