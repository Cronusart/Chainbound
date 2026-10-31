namespace Chainbound.Combat
{
    /// <summary>
    /// The two player-facing clocks (STATUS_REACTIONS_STREAMLINE_PROPOSALS_V3 §3).
    /// "Next action" effects hold until used, then expire at the end of the holder's next turn.
    /// "N turns" effects cover the rest of the turn they land in plus N end steps; when the
    /// target has already acted, or N is 1, the grant turn's end step does not count.
    /// End-step tick statuses (Burn, Regen, Charged) are the exception: N means exactly N ticks.
    /// </summary>
    public static class StatusClock
    {
        public static bool ShouldHoldThroughGrant(
            StatusId statusId,
            StatusDefinitionSO definition,
            StatusClass statusClass,
            int duration,
            ChainlingInstance target,
            ChemistryOutputMode mode)
        {
            if (StatusInstance.IsNextActionStatus(statusId))
                return true;
            if (statusClass != StatusClass.Duration || statusId == StatusId.Recharging)
                return false;
            // Frozen Assets and Thread Lock are queued to the next turn start instead.
            if (IsTurnStartQueued(statusId))
                return false;
            if (IsTurnStartRegenCut(statusId, mode))
                return true;
            if (IsEndStepTickStatus(statusId, definition, mode))
                return false;
            return duration == 1 || (target != null && target.hasActedThisTurn);
        }

        public static bool IsTurnStartQueued(StatusId statusId)
        {
            return statusId == StatusId.FrozenAssets || statusId == StatusId.ThreadLock;
        }

        /// <summary>Signature Drained and MEV Extracted cut the next turn-start regen instead of draining at the end step.</summary>
        public static bool IsTurnStartRegenCut(StatusId statusId, ChemistryOutputMode mode)
        {
            return mode == ChemistryOutputMode.Signature &&
                   (statusId == StatusId.Drained || statusId == StatusId.MEVExtracted);
        }

        /// <summary>Statuses whose effect is the end-step tick itself, so duration equals tick count.</summary>
        public static bool IsEndStepTickStatus(StatusId statusId, StatusDefinitionSO definition, ChemistryOutputMode mode)
        {
            if (IsTurnStartRegenCut(statusId, mode))
                return false;

            switch (statusId)
            {
                case StatusId.Rugged:
                case StatusId.Kindled:
                case StatusId.Drip:
                case StatusId.Pumped:
                case StatusId.Yield:
                case StatusId.FOMO:
                case StatusId.Corroded:
                case StatusId.HODLed:
                    return true;
            }

            if (definition == null)
                return false;
            if (definition.hasEndOfTurnDamage && definition.endOfTurnDamagePercent > 0f)
                return true;
            if (definition.hasEndOfTurnAP && definition.endOfTurnAPChange != 0)
                return true;
            if (definition.stageEffects != null)
            {
                for (int i = 0; i < definition.stageEffects.Length; i++)
                {
                    if (!definition.stageEffects[i].applyOnce)
                        return true;
                }
            }

            return false;
        }
    }
}
