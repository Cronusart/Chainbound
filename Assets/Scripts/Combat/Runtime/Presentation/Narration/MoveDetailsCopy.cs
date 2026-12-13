using System.Collections.Generic;

namespace Chainbound.Combat
{
    /// <summary>The library card print beat a move details line arrives with.</summary>
    public enum MoveDetailBeat
    {
        /// <summary>The type icon fills the card's type well.</summary>
        Type = 0,
        /// <summary>The rarity dot prints.</summary>
        Rarity = 1,
        /// <summary>The name and stats stamp on.</summary>
        Name = 2,
    }

    public enum MoveDetailKind
    {
        Type,
        Rarity,
        Move,
        Role,
        Stats,
        Effect,
        Owned,
    }

    /// <summary>One labelled line of the move details panel.</summary>
    public struct MoveDetailLine
    {
        public MoveDetailKind kind;
        public MoveDetailBeat beat;
        public string label;
        public string value;
    }

    /// <summary>
    /// The labelled lines beside a library card while a learned move prints: each names what the card just printed (its
    /// type, its rarity, its name with its role, stats and effect) and how many copies are owned now. Pure, so EditMode
    /// tests pin it.
    /// </summary>
    public static class MoveDetailsCopy
    {
        public const string TypeLabel = "TYPE";
        public const string RarityLabel = "RARITY";
        public const string MoveLabel = "MOVE";
        public const string RoleLabel = "ROLE";
        public const string StatsLabel = "STATS";
        public const string EffectLabel = "EFFECT";
        public const string OwnedLabel = "OWNED";

        public static string Header(ProgressionGrantResult grant)
        {
            string name = grant != null && !string.IsNullOrWhiteSpace(grant.chainlingDisplayName)
                ? grant.chainlingDisplayName.Trim()
                : "";
            return string.IsNullOrEmpty(name) ? "New move learned!" : $"{name} learned a new move!";
        }

        public static List<MoveDetailLine> Build(MoveDefinitionSO move, ProgressionGrantResult grant)
        {
            var lines = new List<MoveDetailLine>();
            if (move != null)
            {
                lines.Add(Line(MoveDetailKind.Type, MoveDetailBeat.Type, TypeLabel, MoveSelectDisplayUtility.FormatTypeName(move.baseType)));
                lines.Add(Line(MoveDetailKind.Rarity, MoveDetailBeat.Rarity, RarityLabel, move.rarity.ToString()));
            }

            lines.Add(Line(MoveDetailKind.Move, MoveDetailBeat.Name, MoveLabel, MoveName(move, grant)));
            if (move != null)
            {
                lines.Add(Line(MoveDetailKind.Role, MoveDetailBeat.Name, RoleLabel, Role(move)));
                lines.Add(Line(MoveDetailKind.Stats, MoveDetailBeat.Name, StatsLabel, Stats(move)));
                if (!string.IsNullOrWhiteSpace(move.description))
                    lines.Add(Line(MoveDetailKind.Effect, MoveDetailBeat.Name, EffectLabel, move.description.Trim()));
            }

            lines.Add(Line(MoveDetailKind.Owned, MoveDetailBeat.Name, OwnedLabel, Owned(grant)));
            return lines;
        }

        public static string MoveName(MoveDefinitionSO move, ProgressionGrantResult grant)
        {
            if (move != null && !string.IsNullOrWhiteSpace(move.displayName))
                return move.displayName.Trim();
            if (grant != null && !string.IsNullOrWhiteSpace(grant.moveName))
                return grant.moveName.Trim();
            return grant != null && !string.IsNullOrWhiteSpace(grant.moveId) ? grant.moveId : "Known move";
        }

        /// <summary>Damaging Melee · Single Enemy.</summary>
        public static string Role(MoveDefinitionSO move)
        {
            if (move == null)
                return "";
            return $"{MoveSelectDisplayUtility.FormatRoleLabel(move.category)}  ·  {MoveSelectDisplayUtility.FormatTargetingLabel(move.targeting)}";
        }

        /// <summary>Power 40 · Accuracy 95% · AP 2 for an attack; accuracy (when it can miss) and AP for the rest.</summary>
        public static string Stats(MoveDefinitionSO move)
        {
            if (move == null)
                return "";
            var parts = new List<string>();
            bool damaging = MoveSelectDisplayUtility.ReadablePowerApplies(move.category);
            if (damaging)
                parts.Add($"Power {move.power}");
            if (move.accuracy > 0)
                parts.Add($"Accuracy {move.accuracy}%");
            else if (damaging)
                parts.Add("Never misses");
            parts.Add($"AP {move.apCost}");
            return string.Join("  ·  ", parts);
        }

        /// <summary>First copy, or the copies owned now, so a repeat reads as one more of something it already has.</summary>
        public static string Owned(ProgressionGrantResult grant)
        {
            int copies = grant != null ? grant.ownedCopyCount : 0;
            if (copies > 1)
                return $"{copies} copies";
            return copies == 1 ? "First copy" : "Added to Known Moves";
        }

        private static MoveDetailLine Line(MoveDetailKind kind, MoveDetailBeat beat, string label, string value)
        {
            return new MoveDetailLine { kind = kind, beat = beat, label = label, value = value ?? "" };
        }
    }
}
