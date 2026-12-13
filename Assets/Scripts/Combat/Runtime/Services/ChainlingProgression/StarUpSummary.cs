using System;
using System.Collections.Generic;

namespace Chainbound.Combat
{
    /// <summary>One milestone reached this battle (a star or a Mastery cycle) and its move roll.</summary>
    public sealed class StarUpRoll
    {
        public ProgressionGrantEventType eventType;
        /// <summary>Star reached (1-5) for a star-up; five for a Mastery cycle.</summary>
        public int starIndex;
        /// <summary>Mastery cycle number for a Mastery cycle.</summary>
        public int masteryCycleIndex;
        /// <summary>False when the battle recorded no move roll for this milestone.</summary>
        public bool hasRoll;
        /// <summary>The roll's move chance. The star reached sets it (star 3 rolls the star-3 chance), never the star before.</summary>
        public int gatePercent;
        public ProgressionGrantOutcome outcome = ProgressionGrantOutcome.IssuancePending;
        /// <summary>The roll cleared its move chance, so a move was picked (whether or not it was saved).</summary>
        public bool gatePassed;
        /// <summary>A Known move was granted and saved for this roll.</summary>
        public bool learned;
        public string moveId = "";
        public string moveName = "";
        /// <summary>The move definition was found, so <see cref="moveRarity"/> and <see cref="moveType"/> are real.</summary>
        public bool hasMoveDetails;
        public RarityTier moveRarity;
        public ChainlingType moveType;
        public int ownedCopyCount;
        /// <summary>The grant record behind this roll; null when there was no roll.</summary>
        public ProgressionGrantResult grant;

        /// <summary>
        /// This roll's odds, shown before it is revealed: each move's chance from the pool at this roll's star (its share
        /// of the pool times <see cref="gatePercent"/>), best first. Empty when there is no species pool to read.
        /// </summary>
        public readonly List<MoveLearnPreviewRow> odds = new List<MoveLearnPreviewRow>();
        /// <summary>Pool moves left off <see cref="odds"/>.</summary>
        public int moreOdds;

        public bool IsMastery => eventType == ProgressionGrantEventType.MasteryCycle;

        /// <summary>The chance of no new move: what <see cref="gatePercent"/> leaves.</summary>
        public int MissPercent => 100 - Math.Max(0, Math.Min(100, gatePercent));

        /// <summary>
        /// The roll was made, so the chance bar can reveal it: a miss, or a pass (saved or not). False with no roll, or
        /// when it failed before rolling (no species or no pool to roll from).
        /// </summary>
        public bool CanReveal => hasRoll && (gatePassed || outcome == ProgressionGrantOutcome.NoFolioIssued);

        /// <summary>Where the move this roll picked sits in <see cref="odds"/>, or -1.</summary>
        public int PickedOddsIndex
        {
            get
            {
                if (!gatePassed || string.IsNullOrEmpty(moveId))
                    return -1;
                for (int i = 0; i < odds.Count; i++)
                {
                    if (odds[i] != null && string.Equals(odds[i].moveId, moveId, StringComparison.Ordinal))
                        return i;
                }

                return -1;
            }
        }
    }

    /// <summary>
    /// What the post-battle star-up panel shows for one Chainling: the stars and Mastery cycles it reached this
    /// battle, each milestone's move roll with its own odds, and at five stars what the next Cycle costs. Built from the
    /// prepared reward, never recalculated: the rolls were made when the battle ended.
    /// </summary>
    public sealed class StarUpSummary
    {
        public string chainlingName = "";
        public string speciesId = "";
        public string instanceId = "";
        public ChainlingType primaryType;
        public int previousStars;
        public int newStars;
        public int rebirthCount;
        public bool isEntangled;
        public readonly List<StarUpRoll> rolls = new List<StarUpRoll>();

        /// <summary>RAM cost of the next Cycle; zero at Max Cycle or below five stars.</summary>
        public int nextCycleRamCost;
        /// <summary>XP per Mastery cycle at this Cycle; set at five stars.</summary>
        public int masteryXpPerCycle;

        public int StarsGained => Math.Max(0, newStars - previousStars);

        public int MasteryCycles
        {
            get
            {
                int count = 0;
                for (int i = 0; i < rolls.Count; i++)
                {
                    if (rolls[i] != null && rolls[i].IsMastery)
                        count++;
                }

                return count;
            }
        }

        public int LearnedCount
        {
            get
            {
                int count = 0;
                for (int i = 0; i < rolls.Count; i++)
                {
                    if (rolls[i] != null && rolls[i].learned)
                        count++;
                }

                return count;
            }
        }

        public bool ReachedMaxStars => previousStars < CombatConstants.STAR_MAX && newStars >= CombatConstants.STAR_MAX;

        public bool AtMaxStars => newStars >= CombatConstants.STAR_MAX;

        public bool IsMaxCycle => ChainlingCycleTerms.IsMaxCycle(rebirthCount);

        public bool HasMilestone => rolls.Count > 0;
    }

    public static class StarUpSummaryBuilder
    {
        /// <summary>How many moves a roll lists; the move a roll picked is added when it falls outside them.</summary>
        public const int MaxRollOdds = 5;

        public static bool HasMilestone(ChainlingXpReward reward)
        {
            return reward != null &&
                   (StarsReached(reward).Count > 0 ||
                    (reward.masteryCyclesCompleted != null && reward.masteryCyclesCompleted.Count > 0));
        }

        /// <summary>Stars reached this battle, in order: the reward's crossed stars, else the range between its star counts.</summary>
        public static List<int> StarsReached(ChainlingXpReward reward)
        {
            var stars = new List<int>();
            if (reward == null)
                return stars;

            if (reward.starsCrossed != null && reward.starsCrossed.Count > 0)
            {
                stars.AddRange(reward.starsCrossed);
                return stars;
            }

            for (int star = reward.previousStars + 1; star <= reward.newStars && star <= CombatConstants.STAR_MAX; star++)
                stars.Add(star);
            return stars;
        }

        public static StarUpSummary Build(
            ChainlingXpReward reward,
            SpeciesDefinitionSO species,
            MoveDatabaseSO moveDatabase,
            ProgressionConfigSO progression,
            ChainlingProgressionRewardTablesSO tables,
            ChainlingProgressionEventCatalogSO eventCatalog)
        {
            var summary = new StarUpSummary();
            if (reward == null)
                return summary;

            summary.chainlingName = !string.IsNullOrWhiteSpace(reward.displayName)
                ? reward.displayName.Trim()
                : species != null && !string.IsNullOrWhiteSpace(species.displayName)
                    ? species.displayName.Trim()
                    : !string.IsNullOrWhiteSpace(reward.speciesId)
                        ? reward.speciesId
                        : "Chainling";
            summary.speciesId = reward.speciesId ?? "";
            summary.instanceId = reward.instanceId ?? "";
            summary.primaryType = species != null ? species.primaryType : ChainlingType.None;
            summary.previousStars = ChainlingProgressionUtility.NormalizeStars(reward.previousStars);
            summary.newStars = Math.Max(summary.previousStars, ChainlingProgressionUtility.NormalizeStars(reward.newStars));
            summary.rebirthCount = ChainlingProgressionUtility.NormalizeRebirthCount(reward.rebirthCount);
            summary.isEntangled = reward.isEntangled;

            List<int> stars = StarsReached(reward);
            for (int i = 0; i < stars.Count; i++)
            {
                summary.rolls.Add(BuildRoll(
                    ProgressionGrantEventType.StarUp,
                    stars[i],
                    0,
                    FindGrant(reward, ProgressionGrantEventType.StarUp, stars[i], 0),
                    moveDatabase));
            }

            if (reward.masteryCyclesCompleted != null)
            {
                for (int i = 0; i < reward.masteryCyclesCompleted.Count; i++)
                {
                    int cycle = reward.masteryCyclesCompleted[i];
                    summary.rolls.Add(BuildRoll(
                        ProgressionGrantEventType.MasteryCycle,
                        CombatConstants.STAR_MAX,
                        cycle,
                        FindGrant(reward, ProgressionGrantEventType.MasteryCycle, CombatConstants.STAR_MAX, cycle),
                        moveDatabase));
                }
            }

            // Each roll's odds are worked out the way its grant was rolled: the pool at that roll's star, with what the
            // Chainling owned before the battle deciding eligibility. The copy counts include moves earlier rolls taught.
            var knownIds = new List<string>();
            var counts = new Dictionary<string, int>(StringComparer.Ordinal);
            if (reward.knownMoveIds != null)
            {
                for (int i = 0; i < reward.knownMoveIds.Count; i++)
                    AddOwned(reward.knownMoveIds[i], knownIds, counts);
            }

            for (int i = 0; i < summary.rolls.Count; i++)
            {
                StarUpRoll roll = summary.rolls[i];
                FillOdds(roll, species, summary.isEntangled, tables, eventCatalog, knownIds, counts);
                if (!roll.learned || string.IsNullOrWhiteSpace(roll.moveId))
                    continue;

                // The grant's copy count is the saved total; later rolls never show fewer.
                counts.TryGetValue(roll.moveId, out int owned);
                counts[roll.moveId] = Math.Max(owned + 1, roll.ownedCopyCount);
            }

            progression = progression != null ? progression : BalanceConfigRuntime.Progression;
            if (summary.AtMaxStars)
            {
                summary.masteryXpPerCycle = StarProgressionUtility.GetXpForStar(CombatConstants.STAR_MAX, summary.rebirthCount, progression);
                if (!summary.IsMaxCycle)
                    summary.nextCycleRamCost = progression.GetRebirthRamCost(summary.rebirthCount);
            }

            return summary;
        }

        /// <summary>
        /// The roll's move odds from the pool at its star (Mastery rolls the five-star pool), each move's share scaled to
        /// the chance the roll used, so the list and the chance bar add up to the same roll.
        /// </summary>
        private static void FillOdds(
            StarUpRoll roll,
            SpeciesDefinitionSO species,
            bool isEntangled,
            ChainlingProgressionRewardTablesSO tables,
            ChainlingProgressionEventCatalogSO eventCatalog,
            List<string> knownIds,
            Dictionary<string, int> counts)
        {
            if (species == null || roll == null || !roll.hasRoll)
                return;

            int starsBefore = roll.IsMastery ? CombatConstants.STAR_MAX : Math.Max(0, roll.starIndex - 1);
            List<MoveLearnPreviewRow> rows = MoveLearnPreviewUtility.BuildPreviewRows(
                species,
                starsBefore,
                isEntangled,
                roll.eventType,
                tables,
                eventCatalog,
                knownIds,
                counts);

            float total = 0f;
            for (int i = 0; i < rows.Count; i++)
            {
                if (rows[i] != null && rows[i].learnPercent > 0f)
                    total += rows[i].learnPercent;
            }

            if (total <= 0f)
                return;

            for (int i = 0; i < rows.Count; i++)
            {
                MoveLearnPreviewRow row = rows[i];
                if (row == null || row.learnPercent <= 0f)
                    continue;

                row.learnPercent = roll.gatePercent * (row.learnPercent / total);
                bool picked = roll.gatePassed &&
                              !string.IsNullOrEmpty(roll.moveId) &&
                              string.Equals(row.moveId, roll.moveId, StringComparison.Ordinal);
                if (roll.odds.Count < MaxRollOdds || picked)
                    roll.odds.Add(row);
                else
                    roll.moreOdds++;
            }
        }

        private static StarUpRoll BuildRoll(
            ProgressionGrantEventType eventType,
            int starIndex,
            int masteryCycleIndex,
            ProgressionGrantResult grant,
            MoveDatabaseSO moveDatabase)
        {
            var roll = new StarUpRoll
            {
                eventType = eventType,
                starIndex = starIndex,
                masteryCycleIndex = masteryCycleIndex,
                grant = grant,
                hasRoll = grant != null,
            };
            if (grant == null)
                return roll;

            roll.gatePercent = Math.Max(0, Math.Min(100, grant.gatePercent));
            roll.outcome = grant.outcome;
            roll.gatePassed = grant.gatePassed;
            roll.learned = grant.AwardedMove;
            roll.moveId = grant.moveId ?? "";
            roll.ownedCopyCount = Math.Max(0, grant.ownedCopyCount);
            MoveDefinitionSO move = moveDatabase != null && !string.IsNullOrWhiteSpace(grant.moveId)
                ? moveDatabase.GetById(grant.moveId)
                : null;
            roll.moveName = move != null && !string.IsNullOrWhiteSpace(move.displayName)
                ? move.displayName
                : !string.IsNullOrWhiteSpace(grant.moveName)
                    ? grant.moveName
                    : roll.moveId;
            if (move != null)
            {
                roll.hasMoveDetails = true;
                roll.moveRarity = move.rarity;
                roll.moveType = move.baseType;
            }

            return roll;
        }

        private static ProgressionGrantResult FindGrant(
            ChainlingXpReward reward,
            ProgressionGrantEventType eventType,
            int starIndex,
            int masteryCycleIndex)
        {
            if (reward?.progressionGrants == null)
                return null;

            for (int i = 0; i < reward.progressionGrants.Count; i++)
            {
                ProgressionGrantResult grant = reward.progressionGrants[i];
                if (grant == null || grant.eventType != eventType)
                    continue;
                bool same = eventType == ProgressionGrantEventType.StarUp
                    ? grant.starIndex == starIndex
                    : grant.masteryCycleIndex == masteryCycleIndex;
                if (same)
                    return grant;
            }

            return null;
        }

        private static void AddOwned(string moveId, List<string> ids, Dictionary<string, int> counts)
        {
            if (string.IsNullOrWhiteSpace(moveId))
                return;

            ids.Add(moveId);
            counts.TryGetValue(moveId, out int count);
            counts[moveId] = count + 1;
        }
    }
}
