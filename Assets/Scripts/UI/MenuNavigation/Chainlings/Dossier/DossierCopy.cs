using System;
using System.Collections.Generic;
using Chainbound.Combat;
using SignalJam.UI.MenuNavigation.PartyTab;
using UnityEngine;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>Resurrect 64 inks the dossier pages tint data-driven marks with (chips, stamps, grades).</summary>
    public static class DossierInk
    {
        public static readonly Color Green = Hex(0x547E64);
        public static readonly Color Teal = Hex(0x374E4A);
        public static readonly Color Dark = Hex(0x2E222F);
        public static readonly Color Red = Hex(0xB33831);
        public static readonly Color Plum = Hex(0x625565);
        public static readonly Color Blue = Hex(0x4D65B4);
        public static readonly Color Sage = Hex(0x92A984);
        public static readonly Color Mint = Hex(0xC7DCD0);
        public static readonly Color Paper = Hex(0xB2BA90);

        public static Color Hex(int rgb)
        {
            return new Color(((rgb >> 16) & 0xFF) / 255f, ((rgb >> 8) & 0xFF) / 255f, (rgb & 0xFF) / 255f, 1f);
        }

        /// <summary>
        /// Stamp ink for a move's rarity: the hue of its rarity pip (grey, green, blue, purple, gold, pink) in a
        /// Resurrect 64 ink dark enough to read on the page. The SUMMARY panel serializes its own copies to retune.
        /// </summary>
        public static Color ForRarity(RarityTier rarity)
        {
            switch (rarity)
            {
                case RarityTier.Uncommon: return Hex(0x239063);
                case RarityTier.Rare: return Blue;
                case RarityTier.Epic: return Hex(0x6B3E75);
                case RarityTier.Legendary: return Hex(0xCD683D);
                case RarityTier.Mythic: return Hex(0xA24B6F);
                default: return Teal;
            }
        }

        /// <summary>Report-card grade ink: S in prize-ribbon blue, A and B in green, C in teal, D and F in red pencil.</summary>
        public static Color ForGrade(string grade)
        {
            switch (grade)
            {
                case "S":
                    return Blue;
                case "A":
                case "B":
                    return Green;
                case "D":
                case "F":
                    return Red;
                default:
                    return Teal;
            }
        }
    }

    /// <summary>
    /// Player-facing copy for the four redesigned dossier pages (Summary, Moves, Learn, Style). Pure, so EditMode tests
    /// pin the wording and the grading bands.
    /// </summary>
    public static class DossierCopy
    {
        public const string ArchiveLine = "CHAINBOUND ACADEMY  ·  FIELD ARCHIVE";
        public const int PageCount = 5;
        public const string RollFootnote = "Each star-up rolls once, at the new star's chance.";
        public const string NoFieldNotes = "No field notes on file for this species yet.";
        public const string ReadOnlyMoves = "Moves can be changed from the Player Menu once the capture is filed.";
        public const string SlotsFullHint = "Every slot is full. Pick a slot to swap out.";

        /// <summary>
        /// The SUMMARY card that a capture reveal shows for the move a Chainling was caught with (<c>knownMoveId</c>),
        /// worded like a field record's "weight at capture". Not "Known": that is the name of a move tier.
        /// </summary>
        public const string MoveAtCaptureLabel = "MOVE AT CAPTURE";

        /// <summary>Under the card's title, as GRADED ON NATURE sits under REPORT CARD: the move is a random draw.</summary>
        public const string CaptureDrawSubtitle = "LUCK OF THE DRAW";

        public const string NoMoveAtCapture = "NO MOVE";
        public const string NoMoveAtCaptureNote = "Its loadout starts empty.";
        public const string NoMoveStamp = "NONE";

        /// <summary>The stamp on the MOVES loadout slot that holds that move.</summary>
        public const string MoveAtCaptureStamp = "AT CAPTURE";

        /// <summary>That move's card says what the stamp means. Short enough to share the footer with a press hint.</summary>
        public const string MoveAtCaptureNote = "It had this move when it was caught.";

        private static readonly string[] StatNames = { "HP", "MELEE ATK", "MELEE DEF", "RANGED ATK", "RANGED DEF", "SPEED" };

        public static string StatName(int index)
        {
            return index >= 0 && index < StatNames.Length ? StatNames[index] : "";
        }

        /// <summary>"NO. 012  ·  PG 1/5"; the species number is its place in the species archive.</summary>
        public static string FileLine(int speciesNumber, int page)
        {
            string pageText = $"PG {Mathf.Clamp(page, 1, PageCount)}/{PageCount}";
            return speciesNumber > 0 ? $"NO. {speciesNumber:000}  ·  {pageText}" : pageText;
        }

        /// <summary>1-based place of the species in the archive database, or 0 when it is not listed.</summary>
        public static int ResolveSpeciesNumber(SpeciesDatabaseSO database, string speciesId)
        {
            if (database == null || database.species == null || string.IsNullOrWhiteSpace(speciesId))
                return 0;

            for (int i = 0; i < database.species.Count; i++)
            {
                SpeciesDefinitionSO species = database.species[i];
                if (species != null && string.Equals(species.speciesId, speciesId, StringComparison.Ordinal))
                    return i + 1;
            }

            return 0;
        }

        /// <summary>
        /// One stat's IV as a report-card letter. Grades read only the IVs this Chainling rolled (-5..+5), never its
        /// species' base stats or later Cycle picks, so they show its own potential. A max roll is an S (about 1 stat in
        /// 11); then 4 A, 2-3 B, -1..1 C, -3..-2 D, -4 and below F.
        /// </summary>
        public static string Grade(int iv)
        {
            if (iv >= CombatConstants.IV_MAX) return "S";
            if (iv >= 4) return "A";
            if (iv >= 2) return "B";
            if (iv >= -1) return "C";
            if (iv >= -3) return "D";
            return "F";
        }

        /// <summary>
        /// The whole nature as one letter. S only for a perfect roll, every stat at the max (about 1 capture in 1.8
        /// million); otherwise from the IV total (-30..+30): 12+ A, 5+ B, -4+ C, -11+ D, lower F. Random IVs land about
        /// 7% A, 21% B, 43% C, 21% D and 7% F.
        /// </summary>
        public static string OverallGrade(IReadOnlyList<int> ivs)
        {
            if (IsPerfectNature(ivs))
                return "S";

            int total = 0;
            if (ivs != null)
            {
                for (int i = 0; i < ivs.Count && i < StatNames.Length; i++)
                    total += ivs[i];
            }

            if (total >= 12) return "A";
            if (total >= 5) return "B";
            if (total >= -4) return "C";
            if (total >= -11) return "D";
            return "F";
        }

        /// <summary>True when every one of the six stats rolled the max IV.</summary>
        public static bool IsPerfectNature(IReadOnlyList<int> ivs)
        {
            if (ivs == null || ivs.Count < StatNames.Length)
                return false;
            for (int i = 0; i < StatNames.Length; i++)
            {
                if (ivs[i] < CombatConstants.IV_MAX)
                    return false;
            }

            return true;
        }

        public static string GradeVerdict(string grade)
        {
            switch (grade)
            {
                case "S": return "Top of the class";
                case "A": return "Outstanding nature";
                case "B": return "Above average";
                case "C": return "Average nature";
                case "D": return "Below average";
                default: return "Needs work";
            }
        }

        /// <summary>Where the Chainling lives: its party slot, or PC storage.</summary>
        public static string Placement(PlayerRosterEntry entry)
        {
            if (entry == null)
                return "UNFILED";
            return entry.isPartyMember
                ? $"IN PARTY  ·  SLOT {Mathf.Max(0, entry.partySlot) + 1}"
                : "IN PC STORAGE";
        }

        public static string TypeLine(SpeciesDefinitionSO species)
        {
            if (species == null)
                return "UNKNOWN";
            string primary = MoveSelectDisplayUtility.FormatTypeName(species.primaryType).ToUpperInvariant();
            return species.secondaryType == ChainlingType.None
                ? primary
                : $"{primary} / {MoveSelectDisplayUtility.FormatTypeName(species.secondaryType).ToUpperInvariant()}";
        }

        /// <summary>"Serpentine  ·  Rare species".</summary>
        public static string SpeciesLine(SpeciesDefinitionSO species, string fallbackSpeciesId)
        {
            if (species == null)
                return string.IsNullOrWhiteSpace(fallbackSpeciesId) ? "Unknown species" : fallbackSpeciesId;
            string name = !string.IsNullOrWhiteSpace(species.displayName) ? species.displayName.Trim() : species.speciesId;
            return $"{name}  ·  {species.rarity} species";
        }

        public static string RoleLine(SpeciesDefinitionSO species)
        {
            return species != null
                ? SpeciesCombatRoleResolver.FormatLabel(SpeciesCombatRoleResolver.Resolve(species))
                : "All-Rounder";
        }

        public static string MoveName(MoveDefinitionSO move, string fallbackId)
        {
            if (move != null && !string.IsNullOrWhiteSpace(move.displayName))
                return move.displayName.Trim();
            return string.IsNullOrWhiteSpace(fallbackId) ? "—" : fallbackId;
        }

        /// <summary>The rarity stamp on the move-at-capture card: "RARE".</summary>
        public static string RarityStamp(RarityTier rarity)
        {
            return rarity.ToString().ToUpperInvariant();
        }

        /// <summary>"EQUIPPED IN SLOT 1" on the move-at-capture card.</summary>
        public static string CaptureSlotLine(int slot)
        {
            return $"EQUIPPED IN SLOT {Mathf.Max(0, slot) + 1}";
        }

        /// <summary>"3% CHANCE": the odds of drawing this move at capture, rounded as the LEARN page rounds them.</summary>
        public static string CaptureMoveChance(float percent)
        {
            return $"{MoveLearnPreviewUtility.FormatPercent(percent)} CHANCE";
        }

        /// <summary>"10% OF STAR 1 CAPTURES COME WITH A MOVE", for a capture that came with none.</summary>
        public static string CaptureAnyMoveChance(int percent, int starIndex)
        {
            return $"{Mathf.Clamp(percent, 0, 100)}% OF STAR {Mathf.Clamp(starIndex, 1, CombatConstants.STAR_MAX)} CAPTURES COME WITH A MOVE";
        }

        /// <summary>The XP line under the star bar: XP to the next star, to mastery, or the mastered state.</summary>
        public static string XpToNext(int stars, int xpToGo, bool maxCycle)
        {
            int normalized = Mathf.Clamp(stars, 0, CombatConstants.STAR_MAX);
            if (normalized >= CombatConstants.STAR_MAX)
                return maxCycle ? "MASTERED  ·  FINAL CYCLE" : $"{Mathf.Max(0, xpToGo)} XP TO MASTERY";
            return $"{Mathf.Max(0, xpToGo)} XP TO STAR {normalized + 1}";
        }

        public static string LoadoutHeading(int equipped, int maxSlots)
        {
            return $"LOADOUT  {Mathf.Max(0, equipped)}/{Mathf.Max(1, maxSlots)}";
        }

        public static string SlotSummary(int used, int maxSlots)
        {
            return $"{Mathf.Max(0, used)} OF {Mathf.Max(1, maxSlots)} SLOTS FILLED";
        }

        /// <summary>The note under the slots: the next Cycle's extra slot, or nothing once every slot is open.</summary>
        public static string NextSlotNote(int rebirthCount)
        {
            int max = MoveLoadoutSlotRules.ResolveMaxMoveSlots(rebirthCount);
            if (max >= MoveLoadoutSlotRules.MaxMoveSlots)
                return "";
            return $"+1 SLOT AT {ChainlingPlayerTerms.FormatCycleLabel(rebirthCount + 1).ToUpperInvariant()}";
        }

        public static string DontFitNote(int count, ChainlingType primaryType)
        {
            if (count <= 0)
                return "";
            string type = MoveSelectDisplayUtility.FormatTypeName(primaryType);
            return count == 1
                ? $"+1 more owned move doesn't fit a {type} Chainling."
                : $"+{count} more owned moves don't fit a {type} Chainling.";
        }

        public static string OwnerChip(string ownerName)
        {
            string name = string.IsNullOrWhiteSpace(ownerName) ? "ANOTHER" : ownerName.Trim().ToUpperInvariant();
            if (name.Length > 10)
                name = name.Substring(0, 9) + "…";
            return $"ON {name}";
        }

        /// <summary>"Melee  ·  Rare" under a move name.</summary>
        public static string MoveMeta(MoveDefinitionSO move)
        {
            if (move == null)
                return "";
            return $"{ShortRole(move.category)}  ·  {move.rarity}";
        }

        /// <summary>"FROZEN  ·  RANGED  ·  SINGLE ENEMY" on a move card.</summary>
        public static string MoveCardMeta(MoveDefinitionSO move)
        {
            if (move == null)
                return "";
            string meta = $"{MoveSelectDisplayUtility.FormatTypeName(move.baseType)}  ·  {ShortRole(move.category)}  ·  " +
                          MoveSelectDisplayUtility.FormatTargetingLabel(move.targeting);
            return meta.ToUpperInvariant();
        }

        /// <summary>
        /// The counter on a style row: which owned option is filed ("2/3"), and how many more are locked.
        /// </summary>
        public static string OptionMeta(int ownedIndex, int ownedCount, int locked)
        {
            string counter = ownedCount > 1 ? $"{Mathf.Clamp(ownedIndex, 0, ownedCount - 1) + 1}/{ownedCount}" : "";
            if (locked <= 0)
                return ownedCount > 1 ? counter : "ONLY OPTION";
            return string.IsNullOrEmpty(counter) ? $"+{locked} LOCKED" : $"{counter}  ·  +{locked} LOCKED";
        }

        /// <summary>Melee, Ranged, Utility, Support or Passive.</summary>
        public static string ShortRole(MoveCategory category)
        {
            switch (category)
            {
                case MoveCategory.DamagingMelee: return "Melee";
                case MoveCategory.DamagingRanged: return "Ranged";
                default: return MoveSelectDisplayUtility.FormatRoleLabel(category);
            }
        }

        public static string NextRollHeading(bool mastery, int stars)
        {
            int next = Mathf.Clamp(stars + 1, 1, CombatConstants.STAR_MAX);
            return mastery ? "MASTERY ROLL" : $"STAR {next} ROLL";
        }

        public static string NextRollChanceCaption(bool configured)
        {
            return configured ? "CHANCE TO LEARN A MOVE" : "NO MOVES ON THIS CURRICULUM YET";
        }

        public static string KnownCount(int known, int total)
        {
            return $"KNOWS {Mathf.Max(0, known)} OF {Mathf.Max(0, total)}";
        }
    }
}
