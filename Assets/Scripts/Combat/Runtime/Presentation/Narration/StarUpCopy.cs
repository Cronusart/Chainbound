using System.Globalization;

namespace Chainbound.Combat
{
    /// <summary>
    /// Player-facing copy for a Chainling's star-up after battle: the reward-row tag, the star-up panel's title and
    /// subtitle, each move roll (its odds before the roll, its result after) and, at five stars, the Cycle note. Pure,
    /// so EditMode tests pin it. PixeloidSans has no star glyph, so stars are spelled out; the panel's text style shows
    /// everything in capitals.
    /// </summary>
    public static class StarUpCopy
    {
        public const string StarUpTitle = "STAR UP!";
        public const string MaxStarsTitle = "MAX STARS!";
        public const string MasteryTitle = "MASTERY UP!";

        public const string RowStarUpTag = "STAR UP!";
        public const string RowMaxStarsTag = "MAX STARS!";
        public const string RowMasteryTag = "MASTERY!";

        public const string RollHeaderPrefix = "MOVE ROLL";
        public const string OddsHeader = "POSSIBLE MOVES";
        public const string NewMoveResult = "NEW MOVE!";
        public const string NoMoveResult = "NO NEW MOVE";
        public const string PendingResult = "CHECKING…";
        public const string ErrorResult = "COULDN'T CONFIRM";
        public const string NoRollResult = "NO MOVE ROLL";

        public const string NextCycleHeader = "NEXT CYCLE";
        public const string MasteryHeader = "MASTERY";
        public const string ErrorNote = "Couldn't confirm this roll, so nothing was added.";

        public const string RollButtonLabel = "ROLL FOR MOVE";
        public const string NextRollButtonLabel = "NEXT ROLL";
        public const string ContinueLabel = "CONTINUE";

        public static string Title(StarUpSummary summary)
        {
            if (summary == null)
                return StarUpTitle;
            if (summary.ReachedMaxStars)
                return MaxStarsTitle;
            return summary.StarsGained > 0 ? StarUpTitle : MasteryTitle;
        }

        public static string Subtitle(StarUpSummary summary)
        {
            if (summary == null)
                return "";

            if (summary.ReachedMaxStars)
            {
                return summary.IsMaxCycle
                    ? "Fully grown!"
                    : $"Max stars for {ChainlingCycleTerms.FormatCycleLabel(summary.rebirthCount)}!";
            }

            if (summary.StarsGained > 0)
                return $"Reached {Stars(summary.newStars)}!";

            int cycles = summary.MasteryCycles;
            return cycles > 1 ? $"{cycles} Mastery cycles complete!" : "Mastery cycle complete!";
        }

        /// <summary>The reward row's tag for one milestone: the fifth star reads MAX STARS!.</summary>
        public static string RowTag(ProgressionGrantEventType eventType, int starReached)
        {
            if (eventType == ProgressionGrantEventType.MasteryCycle)
                return RowMasteryTag;
            return starReached >= CombatConstants.STAR_MAX ? RowMaxStarsTag : RowStarUpTag;
        }

        /// <summary>The reward row's odds label while a milestone plays: the chance the milestone's roll uses.</summary>
        public static string MoveChanceLabel(int percent)
        {
            return $"Move chance: {Clamp(percent)}%";
        }

        /// <summary>The milestone a roll belongs to: STAR 3, or MASTERY.</summary>
        public static string RollLabel(StarUpRoll roll)
        {
            if (roll == null)
                return "";
            return roll.IsMastery ? "MASTERY" : "STAR " + roll.starIndex;
        }

        /// <summary>MOVE ROLL · STAR 3: the roll uses the chance of the star it reached.</summary>
        public static string RollHeader(StarUpRoll roll)
        {
            return roll == null ? RollHeaderPrefix : $"{RollHeaderPrefix}  ·  {RollLabel(roll)}";
        }

        /// <summary>ROLL 1 OF 2 when a Chainling has more than one roll; empty for one.</summary>
        public static string RollCounter(int index, int count)
        {
            return count > 1 ? $"ROLL {index + 1} OF {count}" : "";
        }

        /// <summary>The chance bar's NEW MOVE side.</summary>
        public static string HitCaption(StarUpRoll roll)
        {
            return $"NEW MOVE  {Clamp(roll != null ? roll.gatePercent : 0)}%";
        }

        /// <summary>The chance bar's NO MOVE side: what the move chance leaves.</summary>
        public static string MissCaption(StarUpRoll roll)
        {
            return $"NO MOVE  {(roll != null ? roll.MissPercent : 100)}%";
        }

        /// <summary>The question the roll answers, shown until it is rolled.</summary>
        public static string RollPrompt(StarUpSummary summary, StarUpRoll roll)
        {
            string name = summary != null && !string.IsNullOrWhiteSpace(summary.chainlingName) ? summary.chainlingName : "Your Chainling";
            if (roll == null || !roll.hasRoll)
                return "No move roll was recorded for this milestone.";
            return $"Will {name} learn a new move?";
        }

        /// <summary>A move's chance on this roll: its share of the pool times the roll's move chance.</summary>
        public static string OddsPercent(MoveLearnPreviewRow row)
        {
            return row != null ? MoveLearnPreviewUtility.FormatPercent(row.learnPercent) : "";
        }

        public static string OddsOwned(MoveLearnPreviewRow row)
        {
            return row != null && row.ownedCopyCount > 0 ? $"Owned ×{row.ownedCopyCount}" : "";
        }

        public static string MoreOdds(int count)
        {
            return count > 0 ? $"+{count} more" : "";
        }

        public static string RollResult(StarUpRoll roll)
        {
            if (roll == null || !roll.hasRoll)
                return NoRollResult;
            if (roll.learned)
                return NewMoveResult;

            switch (roll.outcome)
            {
                case ProgressionGrantOutcome.NoFolioIssued:
                    return NoMoveResult;
                case ProgressionGrantOutcome.IssuancePending:
                    return PendingResult;
                default:
                    return ErrorResult;
            }
        }

        /// <summary>The learned move under the result, with the copy count once it is a repeat.</summary>
        public static string LearnedMoveLine(StarUpRoll roll)
        {
            if (roll == null || !roll.learned)
                return "";
            string name = string.IsNullOrWhiteSpace(roll.moveName) ? "Known move" : roll.moveName.Trim();
            return roll.ownedCopyCount > 1 ? $"{name}  ·  Owned ×{roll.ownedCopyCount}" : name;
        }

        /// <summary>A roll that was made but whose move could not be saved (or is still being saved).</summary>
        public static bool IsUnconfirmed(StarUpRoll roll)
        {
            return roll != null && roll.hasRoll && !roll.learned && roll.outcome != ProgressionGrantOutcome.NoFolioIssued;
        }

        public static bool HasUnconfirmedRoll(StarUpSummary summary)
        {
            if (summary == null)
                return false;
            for (int i = 0; i < summary.rolls.Count; i++)
            {
                if (IsUnconfirmed(summary.rolls[i]))
                    return true;
            }

            return false;
        }

        /// <summary>The panel's button: roll, then the next roll, then continue.</summary>
        public static string ButtonLabel(bool awaitingRoll, bool moreRolls)
        {
            if (awaitingRoll)
                return RollButtonLabel;
            return moreRolls ? NextRollButtonLabel : ContinueLabel;
        }

        /// <summary>The Cycle note's header at five stars (NEXT CYCLE, or MASTERY at Max Cycle); empty below five stars.</summary>
        public static string CycleHeader(StarUpSummary summary)
        {
            if (summary == null || !summary.AtMaxStars)
                return "";
            return summary.IsMaxCycle ? MasteryHeader : NextCycleHeader;
        }

        /// <summary>
        /// At five stars, how to keep growing: begin the next Cycle on the Chainling's GROWTH page (stars reset,
        /// stats rise for good), or, at Max Cycle, keep filling Mastery. Empty below five stars.
        /// </summary>
        public static string CycleNote(StarUpSummary summary)
        {
            if (summary == null || !summary.AtMaxStars)
                return "";

            if (summary.IsMaxCycle)
                return "Its final Cycle is done. XP keeps filling Mastery for more move rolls.";

            string next = ChainlingCycleTerms.FormatCycleLabel(summary.rebirthCount + 1);
            string cost = summary.nextCycleRamCost > 0 ? $" for {FormatNumber(summary.nextCycleRamCost)} RAM" : "";
            return $"Begin {next} on its GROWTH page{cost}: stars reset and its stats rise for good.";
        }

        public static string Stars(int count)
        {
            return count == 1 ? "1 star" : $"{count} stars";
        }

        public static string FormatNumber(int value)
        {
            return value.ToString("N0", CultureInfo.InvariantCulture);
        }

        private static int Clamp(int percent)
        {
            return percent < 0 ? 0 : percent > 100 ? 100 : percent;
        }
    }
}
