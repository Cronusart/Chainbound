using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;
using Chainbound.Combat;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>What the ID card is built from. Every field may be missing; the card then says so plainly.</summary>
    public sealed class ProfileCardInputs
    {
        public PlayerStatsSnapshot Stats;
        public string SessionName = "";
        public bool Guest = true;

        /// <summary>Only hashed into the student number: the card never prints the profile id or a wallet.</summary>
        public string ProfileId = "";

        public EquipmentState Equipment;
        public string UtilityHeadItemId = "";
        public string UtilityBodyItemId = "";

        /// <summary>The party lead, or null.</summary>
        public PlayerRosterEntry PartnerEntry;

        public int SpeciesTotal = ProfileCardModelBuilder.DefaultSpeciesTotal;

        /// <summary>The server dex's caught count once it exists; null falls back to the stats' unique species.</summary>
        public int? DexFiled;

        public IReadOnlyList<ProfileTitleRule> Titles;
        public string HighlightSlot = "";
        public Func<string, string> SpeciesName;
        public Func<string, string> ItemName;
        public Func<string, int, string> DescribeEffect;
    }

    /// <summary>Pure: turns stats, gear and the party lead into the card's words. Never prints ids or wallets.</summary>
    public static class ProfileCardModelBuilder
    {
        public const int DefaultSpeciesTotal = 18;
        public const string PendingStudentNumber = "No. pending";

        /// <summary>Species milestones on the achievement strip; the last is always the whole register.</summary>
        public static readonly int[] DexMilestones = { 5, 9 };

        /// <summary>Used when the server doesn't send the catalog yet; ids match capture_achievement_catalog.</summary>
        public static readonly CaptureAchievementRecord[] DefaultCaptureCatalog =
        {
            new CaptureAchievementRecord { id = "first_lock", name = "First Lock" },
            new CaptureAchievementRecord { id = "clean_signal", name = "Clean Signal" },
            new CaptureAchievementRecord { id = "against_the_noise", name = "Against the Noise" },
            new CaptureAchievementRecord { id = "extreme_hunter", name = "Extreme Hunter" },
            new CaptureAchievementRecord { id = "entangler", name = "Entangler" },
        };

        public static ProfileCardModel Build(ProfileCardInputs input)
        {
            input = input ?? new ProfileCardInputs();
            PlayerStatsSnapshot stats = input.Stats;
            // Without a profile there is nothing secured, whatever the session says (the number reads "pending" too).
            bool guest = input.Guest || string.IsNullOrWhiteSpace(input.ProfileId);
            var model = new ProfileCardModel
            {
                StudentNumber = StudentNumber(input.ProfileId),
                EnrolledLine = EnrolledLine(stats != null ? stats.enrolledAt : ""),
                DisplayName = ProfileCardFormatter.FormatDisplayName(input.SessionName, stats != null ? stats.displayName : null),
                Guest = guest,
                StatusStamp = ProfileCardFormatter.FormatLinkChip(guest),
                HighlightSlot = NormalizeSlot(input.HighlightSlot),
            };

            int captures = Math.Max(0, stats != null ? stats.totalCaptures : 0);
            int wins = Math.Max(0, stats != null ? stats.battlesWon : 0);
            int total = Math.Max(1, input.SpeciesTotal);
            int filed = Clamp(input.DexFiled ?? (stats != null ? stats.uniqueSpeciesCaptured : 0), 0, total);
            model.Captures = ProfileCardFormatter.FormatCount(captures);
            model.Wins = ProfileCardFormatter.FormatCount(wins);
            model.SpeciesFiled = filed;
            model.SpeciesTotal = total;
            model.SpeciesLine = filed.ToString(CultureInfo.InvariantCulture) + "/" + total.ToString(CultureInfo.InvariantCulture);
            model.SpeciesFill = filed / (float)total;
            model.Title = Title(input.Titles, captures, wins, filed);

            model.Head = Gear("head", input.Equipment, input.UtilityHeadItemId, input);
            model.Body = Gear("body", input.Equipment, input.UtilityBodyItemId, input);
            model.Partner = Partner(input.PartnerEntry, input.SpeciesName);
            AddAchievements(model, stats, filed, total);
            AddCareer(model, stats);
            AddCaptureRecord(model, stats);
            return model;
        }

        /// <summary>A stable, non-reversible card number from the profile id: "No. 4F2A-91C3".</summary>
        public static string StudentNumber(string profileId)
        {
            string key = (profileId ?? "").Trim().ToLowerInvariant();
            if (key.Length == 0)
                return PendingStudentNumber;
            uint hash = 2166136261;
            foreach (byte b in Encoding.UTF8.GetBytes(key))
            {
                hash ^= b;
                hash *= 16777619;
            }

            string hex = hash.ToString("X8", CultureInfo.InvariantCulture);
            return "No. " + hex.Substring(0, 4) + "-" + hex.Substring(4);
        }

        /// <summary>"Enrolled 12 Nov 2026" from an ISO timestamp; "Enrolled —" when unknown.</summary>
        public static string EnrolledLine(string enrolledAt)
        {
            if (DateTimeOffset.TryParse(enrolledAt ?? "", CultureInfo.InvariantCulture,
                    DateTimeStyles.AssumeUniversal, out DateTimeOffset when))
                return "Enrolled " + when.ToString("dd MMM yyyy", CultureInfo.InvariantCulture);
            return "Enrolled —";
        }

        /// <summary>The last rule met, in catalog order; the first title when none is.</summary>
        public static string Title(IReadOnlyList<ProfileTitleRule> rules, int captures, int wins, int species)
        {
            IReadOnlyList<ProfileTitleRule> ladder = rules != null && rules.Count > 0 ? rules : ProfileTitleRule.Defaults;
            string title = ladder[0] != null ? ladder[0].title : "";
            foreach (ProfileTitleRule rule in ladder)
            {
                if (rule != null && !string.IsNullOrWhiteSpace(rule.title) && rule.IsMet(captures, wins, species))
                    title = rule.title;
            }

            return string.IsNullOrWhiteSpace(title) ? "Freshman" : title.Trim();
        }

        private static ProfileGearChip Gear(string slot, EquipmentState equipment, string utilityItemId, ProfileCardInputs input)
        {
            EquipmentInstance worn = equipment?.Equipped(slot);
            if (worn != null && !string.IsNullOrWhiteSpace(worn.definition_id))
            {
                EquipmentRecipe recipe = equipment.Recipe(worn.definition_id);
                string effect = !string.IsNullOrWhiteSpace(worn.effect_id) && input.DescribeEffect != null
                    ? input.DescribeEffect(worn.effect_id, worn.strength)
                    : "";
                return new ProfileGearChip
                {
                    Slot = slot,
                    IsEmpty = false,
                    Name = InventoryGearSlots.WearableName(equipment, worn),
                    Rarity = Capitalize(recipe != null ? recipe.rarity : ""),
                    Effect = effect ?? "",
                    WearableId = worn.definition_id,
                };
            }

            string utility = (utilityItemId ?? "").Trim();
            if (utility.Length > 0)
            {
                string name = input.ItemName != null ? input.ItemName(utility) : "";
                return new ProfileGearChip
                {
                    Slot = slot,
                    IsEmpty = false,
                    Name = string.IsNullOrWhiteSpace(name) ? InventoryNames.Pretty(utility) : name.Trim(),
                    Rarity = "Utility",
                    Effect = "Capture gear",
                    ItemId = utility,
                };
            }

            return ProfileGearChip.Empty(slot);
        }

        private static ProfilePartner Partner(PlayerRosterEntry entry, Func<string, string> speciesName)
        {
            ChainlingSnapshot snapshot = entry?.snapshot;
            if (snapshot == null || string.IsNullOrWhiteSpace(snapshot.speciesId))
                return null;
            string species = speciesName != null ? speciesName(snapshot.speciesId) : "";
            if (string.IsNullOrWhiteSpace(species))
                species = InventoryNames.Pretty(snapshot.speciesId);
            return new ProfilePartner
            {
                Snapshot = snapshot,
                Species = species.Trim(),
                Name = string.IsNullOrWhiteSpace(snapshot.displayName) ? species.Trim() : snapshot.displayName.Trim(),
                Stars = ChainlingProgressionUtility.NormalizeStars(snapshot.stars),
            };
        }

        private static void AddAchievements(ProfileCardModel model, PlayerStatsSnapshot stats, int filed, int total)
        {
            var earned = new Dictionary<string, CaptureAchievementRecord>(StringComparer.OrdinalIgnoreCase);
            if (stats != null)
            {
                if (stats.captureAchievementIds != null)
                    foreach (string id in stats.captureAchievementIds)
                        if (!string.IsNullOrWhiteSpace(id) && !earned.ContainsKey(id.Trim()))
                            earned[id.Trim()] = null;
                if (stats.captureAchievements != null)
                    foreach (CaptureAchievementRecord record in stats.captureAchievements)
                        if (record != null && !string.IsNullOrWhiteSpace(record.id))
                            earned[record.id.Trim()] = record;
            }

            IEnumerable<CaptureAchievementRecord> catalog = stats != null && stats.captureAchievementCatalog != null &&
                                                            stats.captureAchievementCatalog.Count > 0
                ? OrderCatalog(stats.captureAchievementCatalog)
                : DefaultCaptureCatalog;
            foreach (CaptureAchievementRecord entry in catalog)
            {
                if (entry == null || string.IsNullOrWhiteSpace(entry.id))
                    continue;
                string id = entry.id.Trim();
                bool has = earned.TryGetValue(id, out CaptureAchievementRecord record);
                model.Achievements.Add(new ProfileAchievementStamp
                {
                    Id = id,
                    Label = string.IsNullOrWhiteSpace(entry.name) ? InventoryNames.Pretty(id) : entry.name.Trim(),
                    Earned = has,
                    Detail = has ? EarnedOn(record != null ? record.unlockedAt : "") : (entry.description ?? "").Trim(),
                });
            }

            var milestones = new List<int>();
            foreach (int milestone in DexMilestones)
                if (milestone < total && !milestones.Contains(milestone))
                    milestones.Add(milestone);
            milestones.Add(total);
            foreach (int milestone in milestones)
            {
                model.Achievements.Add(new ProfileAchievementStamp
                {
                    Id = "dex_" + milestone.ToString(CultureInfo.InvariantCulture),
                    Label = milestone == total
                        ? "All " + total.ToString(CultureInfo.InvariantCulture)
                        : milestone.ToString(CultureInfo.InvariantCulture) + " species",
                    Earned = filed >= milestone,
                    Detail = filed >= milestone
                        ? "Species register"
                        : (milestone - filed).ToString(CultureInfo.InvariantCulture) + " more to file",
                    IsDexMilestone = true,
                });
            }
        }

        /// <summary>The server's catalog has no order: known achievements keep the usual order, new ones follow by name.</summary>
        private static List<CaptureAchievementRecord> OrderCatalog(List<CaptureAchievementRecord> server)
        {
            var ordered = new List<CaptureAchievementRecord>(server);
            ordered.Sort((a, b) =>
            {
                int byDefault = DefaultIndex(a?.id).CompareTo(DefaultIndex(b?.id));
                return byDefault != 0
                    ? byDefault
                    : string.Compare(a?.name ?? "", b?.name ?? "", StringComparison.OrdinalIgnoreCase);
            });
            return ordered;
        }

        private static int DefaultIndex(string id)
        {
            for (int i = 0; i < DefaultCaptureCatalog.Length; i++)
            {
                if (string.Equals(DefaultCaptureCatalog[i].id, (id ?? "").Trim(), StringComparison.OrdinalIgnoreCase))
                    return i;
            }

            return int.MaxValue;
        }

        private static string EarnedOn(string unlockedAt)
        {
            return DateTimeOffset.TryParse(unlockedAt ?? "", CultureInfo.InvariantCulture,
                DateTimeStyles.AssumeUniversal, out DateTimeOffset when)
                ? "Earned " + when.ToString("dd MMM yyyy", CultureInfo.InvariantCulture)
                : "Earned";
        }

        private static void AddCareer(ProfileCardModel model, PlayerStatsSnapshot stats)
        {
            string[] labels = ProfileCardFormatter.CareerLabels;
            string[] values =
            {
                ProfileCardFormatter.FormatCount(stats != null ? stats.uniqueSpeciesCaptured : 0),
                ProfileCardFormatter.FormatCount(stats != null ? stats.totalCaptures : 0),
                ProfileCardFormatter.FormatCount(stats != null ? stats.entangledCaptures : 0),
                ProfileCardFormatter.FormatCount(stats != null ? stats.battlesWon : 0),
                ProfileCardFormatter.FormatCount(stats != null ? stats.battlesLost : 0),
                ProfileCardFormatter.FormatCount(stats != null ? stats.totalKosScored : 0),
                ProfileCardFormatter.FormatCount(stats != null ? stats.totalKosTaken : 0),
                ProfileCardFormatter.FormatRam(stats != null ? stats.totalRamEarned : 0L),
                ProfileCardFormatter.FormatRam(stats != null ? stats.totalRamSpent : 0L),
                ProfileCardFormatter.FormatCount(stats != null ? stats.totalRebirths : 0),
                ProfileCardFormatter.FormatCount(stats != null ? stats.totalStarUps : 0),
            };
            for (int i = 0; i < labels.Length && i < values.Length; i++)
                model.Career.Add(new ProfileCareerLine(labels[i], values[i]));
        }

        private static void AddCaptureRecord(ProfileCardModel model, PlayerStatsSnapshot stats)
        {
            int attempts = Math.Max(0, stats != null ? stats.captureAttempts : 0);
            int captures = Math.Max(0, stats != null ? stats.totalCaptures : 0);
            int fastest = stats != null ? stats.fastestCaptureMilliseconds : 0;
            // Captures come from the career totals and tries from the capture record. When the record holds fewer tries
            // than there are captures (it started counting later, or the server left it out), a rate would be wrong,
            // so the line shows the captures alone.
            model.CaptureRecord.Add(attempts > 0 && attempts >= captures
                ? $"Captures {captures} of {attempts} tries ({(captures * 100f / attempts).ToString("0", CultureInfo.InvariantCulture)}%)"
                : $"Captures {captures}");
            model.CaptureRecord.Add($"Perfect locks {Count(stats?.capturePerfectLocks)}   Above low HP {Count(stats?.capturesAboveLowHp)}");
            model.CaptureRecord.Add($"Orbs used {Count(stats?.captureOrbsUsed)}   Timeouts {Count(stats?.captureTimeouts)}   Escaped {Count(stats?.captureTargetsEscaped)}");
            model.CaptureRecord.Add($"Extreme {Count(stats?.extremeProfileCaptures)}   Entangle Orb {Count(stats?.entangleOrbCaptures)}");
            model.CaptureRecord.Add("Fastest lock " + (fastest > 0
                ? (fastest / 1000f).ToString("0.00", CultureInfo.InvariantCulture) + "s"
                : "—"));
        }

        private static string Count(int? value) => ProfileCardFormatter.FormatCount(value ?? 0);

        private static string NormalizeSlot(string slot)
        {
            string value = (slot ?? "").Trim().ToLowerInvariant();
            return value == "head" || value == "body" ? value : "";
        }

        private static string Capitalize(string value)
        {
            value = (value ?? "").Trim();
            return value.Length == 0 ? "" : char.ToUpperInvariant(value[0]) + value.Substring(1).ToLowerInvariant();
        }

        private static int Clamp(int value, int min, int max) => value < min ? min : value > max ? max : value;
    }
}
