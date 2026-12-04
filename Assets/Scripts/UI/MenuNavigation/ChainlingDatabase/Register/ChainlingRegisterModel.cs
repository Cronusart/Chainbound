using System;
using System.Collections.Generic;
using System.Globalization;
using Chainbound.Combat;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>Where a species stands in the player's register.</summary>
    public enum ChainlingRegisterState
    {
        /// <summary>Never met: a "?" card, no name.</summary>
        Unknown = 0,

        /// <summary>Met in a wild battle: a silhouette with its name and types; the rest stays redacted.</summary>
        Seen = 1,

        /// <summary>Caught at least once (released or not): the full file.</summary>
        Filed = 2,
    }

    public enum ChainlingRegisterFilter
    {
        All = 0,

        /// <summary>Seen but not yet caught: the ones still to go after.</summary>
        Seen = 1,

        /// <summary>Filed.</summary>
        Caught = 2,

        /// <summary>Never met.</summary>
        Missing = 3,
    }

    /// <summary>One index card on the register grid.</summary>
    public sealed class ChainlingRegisterCell
    {
        public string SpeciesId = "";
        public int Number;
        public string NumberLabel = "";
        public ChainlingRegisterState State;

        /// <summary>The species name, or "???" while unknown.</summary>
        public string Name = "";

        public ChainlingType PrimaryType;
        public ChainlingType SecondaryType;

        /// <summary>Seen or filed since the player last opened this entry: a red NEW circle.</summary>
        public bool IsNew;

        /// <summary>Filed and not yet opened since: opening it plays the one-time FILED slam.</summary>
        public bool FiledUnopened;

        /// <summary>In the player's roster right now (the entry can open its dossier).</summary>
        public bool Owned;

        /// <summary>The species asset, for portraits (null when the database has none).</summary>
        public SpeciesDefinitionSO Species;
    }

    public sealed class ChainlingRegisterMilestone
    {
        public int Threshold;
        public string Label = "";
        public bool Earned;
    }

    /// <summary>The register page: header counts, the cards in number order, and the filing milestones.</summary>
    public sealed class ChainlingRegisterModel
    {
        public string Title = ChainlingRegisterCopy.Title;
        public int Total;
        public int SeenCount;
        public int FiledCount;
        public int FiledPercent;
        public string CountsLine = "";
        public string FiledStamp = "";
        public readonly List<ChainlingRegisterCell> Cells = new List<ChainlingRegisterCell>();
        public readonly List<ChainlingRegisterMilestone> Milestones = new List<ChainlingRegisterMilestone>();

        public List<ChainlingRegisterCell> Filtered(ChainlingRegisterFilter filter)
        {
            var shown = new List<ChainlingRegisterCell>();
            foreach (ChainlingRegisterCell cell in Cells)
            {
                bool keep = filter switch
                {
                    ChainlingRegisterFilter.Seen => cell.State == ChainlingRegisterState.Seen,
                    ChainlingRegisterFilter.Caught => cell.State == ChainlingRegisterState.Filed,
                    ChainlingRegisterFilter.Missing => cell.State == ChainlingRegisterState.Unknown,
                    _ => true,
                };
                if (keep)
                    shown.Add(cell);
            }

            return shown;
        }

        public ChainlingRegisterCell Find(string speciesId)
        {
            foreach (ChainlingRegisterCell cell in Cells)
            {
                if (string.Equals(cell.SpeciesId, speciesId, StringComparison.OrdinalIgnoreCase))
                    return cell;
            }

            return null;
        }
    }

    public sealed class ChainlingStatBar
    {
        public string Label = "";
        public int Value;

        /// <summary>0..1 against the highest value of this stat across the species database.</summary>
        public float Fill;
    }

    /// <summary>
    /// One species' file page. Filed shows everything; seen-only shows the silhouette, name, types and sighting with
    /// the rest barred out; unknown shows "No field trace." and, when it lives where the player has been, a rumour.
    /// </summary>
    public sealed class ChainlingSpeciesFile
    {
        public ChainlingRegisterCell Cell = new ChainlingRegisterCell();
        public string NumberLabel = "";
        public string Name = "";
        public string TypesLine = "";
        public string RarityStamp = "";
        public string Role = "";
        public string SignatureMove = "";
        public string Habitat = "";
        public string FieldNotes = "";
        public string Drops = "";
        public readonly List<ChainlingStatBar> Stats = new List<ChainlingStatBar>();

        // Your record (filed)
        public string FirstCaught = "";
        public string OnFile = "";
        public string BestStars = "";
        public bool CanOpenDossier;

        // Seen only: the section captions stay, empty, under one CLASSIFIED stamp.
        public string SightedLine = "";
        public bool Classified;
        public string ClassifiedStamp = "";

        // Unknown
        public string NoTrace = "";
        public string Rumour = "";

        /// <summary>First opening since this species was filed: slam FILED on the page.</summary>
        public bool PlayFiledSlam;
    }

    /// <summary>The register's words, kept in one place.</summary>
    public static class ChainlingRegisterCopy
    {
        public const string Title = "SPECIES REGISTER";
        public const string UnknownName = "???";
        public const string UnknownMark = "?";
        public const string NewMark = "NEW";
        public const string FiledMark = "FILED";
        public const string NewEntry = ChainlingDexCopy.NewEntry;
        public const string NoFieldTrace = "No field trace.";
        public const string Classified = "CLASSIFIED";
        public const string RecordTitle = "YOUR RECORD";
        public const string GridPrompt = "A  Open file    L / R  Filter    B  Back";

        public static string FilePrompt(bool canOpenDossier) =>
            canOpenDossier ? "Left / Right  Turn    A  Dossier    B  Back" : "Left / Right  Turn    B  Back";
        public static readonly string[] StatLabels = { "HP", "MELEE ATK", "MELEE DEF", "RANGED ATK", "RANGED DEF", "SPEED" };

        public static string Counts(int seen, int filed, int total) => $"SEEN {seen}/{total}  ·  CAUGHT {filed}/{total}";

        public static string FiledStamp(int percent) => $"{percent}% FILED";

        public static string Filter(ChainlingRegisterFilter filter) => filter switch
        {
            ChainlingRegisterFilter.Seen => "SEEN",
            ChainlingRegisterFilter.Caught => "CAUGHT",
            ChainlingRegisterFilter.Missing => "MISSING",
            _ => "ALL",
        };

        public static string Milestone(int threshold, int total) => threshold >= total ? $"ALL {total}" : $"{threshold} FILED";

        public static string Types(ChainlingType primary, ChainlingType secondary)
        {
            string first = MoveSelectDisplayUtility.FormatTypeName(primary);
            return secondary == ChainlingType.None || secondary == primary
                ? first
                : first + " / " + MoveSelectDisplayUtility.FormatTypeName(secondary);
        }

        public static string Rarity(RarityTier rarity) => rarity.ToString().ToUpperInvariant();

        public static string Habitat(string zone, string time, string frequency)
        {
            var parts = new List<string>(3);
            foreach (string part in new[] { zone, time, frequency })
            {
                if (!string.IsNullOrWhiteSpace(part))
                    parts.Add(part.Trim());
            }

            return string.Join(" · ", parts);
        }

        public static string Drops(string material) => string.IsNullOrWhiteSpace(material) ? "" : "Drops " + material.Trim();

        public static string Sighted(string isoTime) => Dated("Sighted", isoTime);

        /// <summary>"First caught 03 Nov 2026"; empty without a date (a species filed only on this device), as the label alone says nothing.</summary>
        public static string FirstCaught(string isoTime) => HasDate(isoTime) ? Dated("First caught", isoTime) : "";

        static bool HasDate(string isoTime) =>
            DateTimeOffset.TryParse(isoTime ?? "", CultureInfo.InvariantCulture, DateTimeStyles.AssumeUniversal, out _);

        public static string OnFile(int owned) => owned switch
        {
            <= 0 => "None with you now",
            1 => "1 with you",
            _ => $"{owned} with you",
        };

        public static string BestStars(int stars) => stars > 0 ? $"Best {stars} {(stars == 1 ? "star" : "stars")}" : "";

        public static string Rumour(string zone) => string.IsNullOrWhiteSpace(zone) ? "" : $"Rumoured around {zone.Trim()}.";

        static string Dated(string label, string isoTime)
        {
            return DateTimeOffset.TryParse(isoTime ?? "", CultureInfo.InvariantCulture, DateTimeStyles.AssumeUniversal, out DateTimeOffset when)
                ? label + " " + when.ToString("dd MMM yyyy", CultureInfo.InvariantCulture)
                : label;
        }
    }
}
