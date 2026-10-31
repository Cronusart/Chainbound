using System;

namespace Chainbound.Combat
{
    /// <summary>Which arrow a targeted Chainling gets while the player aims a move.</summary>
    public enum CombatTargetIntent
    {
        /// <summary>Red: the move damages this target.</summary>
        Damage,
        /// <summary>Green: the move restores HP to this target.</summary>
        Heal,
        /// <summary>Yellow: stat changes, statuses, AP, walls, swaps; anything that is not damage or a heal.</summary>
        Utility,
        /// <summary>Ghost: hit indirectly (spread around a Focus pick, a bounce), not the picked target.</summary>
        Splash,
    }

    /// <summary>One arrow over one Chainling, plus the matchup mark above it for damage.</summary>
    public struct CombatTargetIndicatorRequest
    {
        public string instanceId;
        public CombatTargetIntent intent;
        /// <summary>Chemistry of the attack against this target. Neutral shows no matchup mark.</summary>
        public ChemistryRelation relation;
        /// <summary>The hit breaks this target's wall (Wall-breaker chemistry): shows the BREAK label.</summary>
        public bool wallBreak;
    }

    /// <summary>
    /// Arrow colour rules: decided by what the move does to the target, not by its category, because
    /// Support holds both heals and plain buffs and some heals are StatusUtility. Damage beats heal,
    /// heal beats utility.
    /// </summary>
    public static class CombatTargetIndicatorRules
    {
        /// <summary>Modifier 4.2-a: a single-target hit bounces to the adjacent foe at half power.</summary>
        public const string BounceModifierSectionId = "4.2-a";
        private const string HealTag = "HEAL";

        public static bool IsDamaging(MoveInstance move)
        {
            return move != null &&
                   (move.category == MoveCategory.DamagingMelee || move.category == MoveCategory.DamagingRanged);
        }

        /// <summary>Same test the resolver uses before healing the target (HealPercentMaxHP or the HEAL tag).</summary>
        public static bool HealsTarget(MoveInstance move)
        {
            if (move == null)
                return false;
            if (move.healPercentMaxHP > 0)
                return true;
            return move.tags != null && move.tags.Contains(HealTag);
        }

        public static CombatTargetIntent ResolveIntent(MoveInstance move)
        {
            if (IsDamaging(move))
                return CombatTargetIntent.Damage;
            return HealsTarget(move) ? CombatTargetIntent.Heal : CombatTargetIntent.Utility;
        }

        /// <summary>True when the move carries the bounce modifier, so the foe beside the target takes a splash hit.</summary>
        public static bool HasBounce(MoveInstance move)
        {
            if (move == null || move.targeting != MoveTargeting.SingleEnemy || !IsDamaging(move))
                return false;
            if (move.modifiers != null)
            {
                for (int i = 0; i < move.modifiers.Count; i++)
                {
                    if (move.modifiers[i] != null && IsBounce(move.modifiers[i].definitionSectionId))
                        return true;
                }
            }
            if (IsBounce(move.modifier1SectionId) || IsBounce(move.modifier2SectionId))
                return true;
            if (move.modifierIds != null)
            {
                for (int i = 0; i < move.modifierIds.Length; i++)
                {
                    if (IsBounce(move.modifierIds[i]))
                        return true;
                }
            }
            return false;
        }

        private static bool IsBounce(string sectionId)
        {
            return !string.IsNullOrWhiteSpace(sectionId) &&
                   string.Equals(sectionId.Trim(), BounceModifierSectionId, StringComparison.OrdinalIgnoreCase);
        }
    }
}
