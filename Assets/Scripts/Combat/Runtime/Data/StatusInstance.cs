using System;
using System.Collections.Generic;

namespace Chainbound.Combat
{
    /// <summary>
    /// A live status effect on a Chainling during combat.
    /// Tracks remaining duration, counter progress, and source info.
    /// </summary>
    [Serializable]
    public class StatusInstance
    {
        public StatusId statusId;
        public StatusClass statusClass;
        public StatusOrigin origin;

        /// <summary>Remaining turns for Duration/Consumed statuses. -1 for Instant (already resolved).</summary>
        public int turnsRemaining;

        /// <summary>Current counter value for CounterStatus (e.g., Cascade Failure tracks hits).</summary>
        public int counterValue;

        /// <summary>Threshold for CounterStatus trigger.</summary>
        public int counterThreshold;

        /// <summary>For Consumed statuses: has it been consumed?</summary>
        public bool isConsumed;

        /// <summary>Parameterized type for TypeCoating / HypedTypeCoating / BacklashType.</summary>
        public ChainlingType parameterType;

        /// <summary>Source move instance ID (for logging/replay).</summary>
        public string sourceId;

        /// <summary>
        /// Type that caused this status (move type, or attack type for a reaction). Presentation only:
        /// tints the HUD buff/debuff arrow. None when applied outside a <see cref="CombatEffectSource"/> scope.
        /// </summary>
        public ChainlingType sourceType;

        /// <summary>
        /// Exact temporary stage delta owned by this status. This is separate
        /// from chemistry counters and prevents cap-clamped effects from
        /// over-restoring when they expire.
        /// </summary>
        public bool hasTemporaryStageDelta;
        public CoreStat temporaryStageStat;
        public int temporaryStageDelta;

        /// <summary>
        /// Stage changes this status owns and must undo when it expires.
        /// Used by rest-of-turn debuffs such as Bot Swarm.
        /// </summary>
        public List<OwnedStageDelta> ownedStageDeltas;
        public List<OwnedCombatStageDelta> ownedCombatStageDeltas;

        /// <summary>
        /// Turn this status was applied. Paired with holdThroughGrantTurn so a
        /// next-action status is not deleted by the end-of-turn tick that follows the grant.
        /// </summary>
        public int grantedOnTurn = -1;
        public bool holdThroughGrantTurn;

        /// <summary>
        /// For Recharging status: the move instance ID being recharged.
        /// Only relevant when statusId == StatusId.Recharging.
        /// </summary>
        public string rechargingMoveId;

        public StatusInstance() { }

        public StatusInstance(StatusId id, StatusClass cls, StatusOrigin origin, int duration, string sourceId = "")
        {
            this.statusId = id;
            this.statusClass = cls;
            this.origin = origin;
            this.turnsRemaining = duration;
            this.counterValue = 0;
            this.counterThreshold = 0;
            this.isConsumed = false;
            this.parameterType = ChainlingType.None;
            this.sourceId = sourceId;
            this.sourceType = CombatEffectSource.Current;
            this.rechargingMoveId = "";
            this.hasTemporaryStageDelta = false;
            this.temporaryStageStat = CoreStat.MeleeAtk;
            this.temporaryStageDelta = 0;
        }

        /// <summary>Returns true if the status has expired (duration-based) or been consumed.</summary>
        public bool IsExpired =>
            (statusClass == StatusClass.Duration && turnsRemaining <= 0) ||
            (statusClass == StatusClass.Consumed && (isConsumed || turnsRemaining <= 0)) ||
            (statusClass == StatusClass.Instant); // Instants resolve immediately

        /// <summary>Decrement duration at End of Turn. Returns true if still active.</summary>
        public bool Tick()
        {
            return Tick(int.MinValue);
        }

        /// <summary>
        /// Decrement duration at End of Turn. A next-action status skips the tick
        /// on the turn it was granted, so it can still be used next turn.
        /// </summary>
        public bool Tick(int turn)
        {
            if (holdThroughGrantTurn && grantedOnTurn == turn)
            {
                holdThroughGrantTurn = false;
                return !IsExpired;
            }

            if (statusClass == StatusClass.Duration || statusClass == StatusClass.Consumed)
                turnsRemaining--;
            return !IsExpired;
        }

        /// <summary>A refresh re-tags the status with the type that refreshed it.</summary>
        public void StampSourceType()
        {
            if (CombatEffectSource.IsActive)
                sourceType = CombatEffectSource.Current;
        }

        public void HoldThroughGrantTurn(int turn)
        {
            grantedOnTurn = turn;
            holdThroughGrantTurn = true;
        }

        public void AddOwnedStage(CoreStat stat, int delta)
        {
            if (delta == 0)
                return;
            if (ownedStageDeltas == null)
                ownedStageDeltas = new List<OwnedStageDelta>();
            ownedStageDeltas.Add(new OwnedStageDelta { stat = stat, delta = delta });
        }

        public void AddOwnedCombatStage(CombatStageStat stat, int delta)
        {
            if (delta == 0)
                return;
            if (ownedCombatStageDeltas == null)
                ownedCombatStageDeltas = new List<OwnedCombatStageDelta>();
            ownedCombatStageDeltas.Add(new OwnedCombatStageDelta { stat = stat, delta = delta });
        }

        /// <summary>
        /// Apply a stage change and remember the clamped delta so expiry can undo it.
        /// A refresh of the same status does not call this again for apply-once stages.
        /// </summary>
        public int ApplyOwnedStage(ChainlingInstance target, CoreStat stat, int stages)
        {
            if (target == null || stages == 0)
                return 0;
            int before = target.GetStage(stat);
            target.SetStage(stat, before + stages);
            int applied = target.GetStage(stat) - before;
            AddOwnedStage(stat, applied);
            return applied;
        }

        /// <summary>
        /// Consumed statuses that mean "your next action," not "the rest of this turn."
        /// They stay up through the granting turn's end tick, then expire if unused.
        /// </summary>
        public static bool IsNextActionStatus(StatusId id)
        {
            return id == StatusId.Staggered
                || id == StatusId.Surging
                || id == StatusId.Splinter
                || id == StatusId.Amplified
                || id == StatusId.DamageIntercept
                || id == StatusId.Broadcast
                || id == StatusId.Anchored
                || id == StatusId.Taxed
                || id == StatusId.Discount;
        }

        /// <summary>Consume the status (for Consumed class). Marks it as used.</summary>
        public void Consume()
        {
            if (statusClass == StatusClass.Consumed)
            {
                isConsumed = true;
            }
        }

        /// <summary>Increment counter. Returns true if threshold is reached.</summary>
        public bool IncrementCounter(int amount = 1)
        {
            if (statusClass != StatusClass.Counter) return false;
            counterValue += amount;
            return counterValue >= counterThreshold;
        }
    }

    [Serializable]
    public struct OwnedStageDelta
    {
        public CoreStat stat;
        public int delta;
    }

    [Serializable]
    public struct OwnedCombatStageDelta
    {
        public CombatStageStat stat;
        public int delta;
    }
}
