using System;

namespace Chainbound.Combat
{
    /// <summary>
    /// Optional chemistry read for CPU scoring (Effects v2 Invariant 2). When set, the AI scores each
    /// damaging target with the same side-effect-free preview the player sees. When unset, AI scoring
    /// is unchanged from the chemistry-blind behaviour.
    /// </summary>
    public static class AIChemistryContext
    {
        public static ChemistryResolver Resolver { get; private set; }

        public static bool Enabled => Resolver != null;

        public static void Set(ChemistryResolver resolver)
        {
            Resolver = resolver;
        }

        public static void Clear()
        {
            Resolver = null;
        }

        /// <summary>
        /// Score bonus for hitting <paramref name="target"/> with <paramref name="move"/>, on the
        /// UtilityStatusAI damage-per-AP scale: the advantage or resist share of the hit, plus the
        /// reaction's value. Redundant or blocked reactions add nothing.
        /// </summary>
        public static float ScoreTarget(
            ChainlingInstance actor,
            MoveInstance move,
            ChainlingInstance target,
            ChainlingInstance ally,
            int effectiveCost)
        {
            if (!Enabled || actor == null || move == null || target == null || !target.isAlive)
                return 0f;

            ChainlingType attackType = DamageCalculator.ResolveAttackType(actor, move);
            ChemistryPreviewResult preview = Resolver.PreviewReaction(attackType, actor, target, ally);
            float perAp = AIHelpers.EstimateDamage(actor, move) / Math.Max(1, effectiveCost);
            float score = (preview.damageMultiplier - 1f) * perAp * 2f;
            if (!preview.WouldApply)
                return score;

            switch (preview.recipientKind)
            {
                case ChemistryRecipient.AttackerAlly:
                    score += 6f; // Node feeds the partner's next turn.
                    break;
                case ChemistryRecipient.Attacker:
                    score += 4f;
                    break;
                default:
                    score += 6f;
                    break;
            }

            if (preview.exception == ChemistryRuleException.ForkedAnchor ||
                preview.exception == ChemistryRuleException.WallBreaker)
                score += 2f;
            return score;
        }
    }
}
