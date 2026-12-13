using System;
using System.Collections.Generic;

namespace Chainbound.Combat
{
    /// <summary>
    /// Presentation order for the events a damaging move logs after its MoveUsed.
    /// <para>
    /// The resolver logs target resolution, on-hit chemistry and stage changes before the DamageDealt
    /// they belong to (the status can change the damage). Played in log order, every callout held the
    /// impact, hit flash and damage number back by its label hold: a projectile reached the target and
    /// the hit showed a second or more later, and a melee hit only showed once the attacker had walked
    /// back, because TargetsResolved at the head of the queue kept the hits out of the strike cycle.
    /// </para>
    /// <para>
    /// <see cref="HoistHitOutcomes"/> moves each hit outcome of the move ahead of the callouts logged
    /// before it. Hits keep their order, callouts keep theirs: the hit plays on contact, its
    /// consequences follow. The reorder adds no time of its own; melee moves that now reach the
    /// strike cycle play one strike per hit.
    /// </para>
    /// <para>
    /// A hit never moves past AP. AP the move's resolve logged before its first hit (All-In drains its
    /// ally before it swings) is taken out by <see cref="TakeApBeforeFirstHit"/> and played at cast
    /// instead, before the attacker moves, so it no longer holds the hit back either.
    /// </para>
    /// </summary>
    public static class CombatHitPresentationOrder
    {
        /// <summary>The engine's verdict on one hit, which the impact presents.</summary>
        public static bool IsHitOutcome(CombatEventType type)
        {
            return type == CombatEventType.DamageDealt ||
                   type == CombatEventType.Miss ||
                   type == CombatEventType.Dodge ||
                   type == CombatEventType.BarrierBlocked;
        }

        /// <summary>
        /// Events a hit may be presented ahead of: status and stage callouts, and resolver bookkeeping
        /// the battlefield does not show (target resolution and retargets, hit checks, multi-hit
        /// markers, damage redirects, stat breakdowns, system messages). Anything else (a KO, a
        /// passive, AP, another move's hit) keeps its place in front of later hits.
        /// <para>
        /// A SystemMessage names no move, source or target, the battlefield plays it as a no-op and the
        /// narration keeps it off the battle text. Within a move the resolver logs one when a
        /// conditional damage bonus or a move's conditional effects are skipped (Finish Burn above 40%
        /// HP, logged after that hit's chemistry status; Interest Strike between its hits), so letting
        /// it stop the scan held those hits behind their callouts or out of the melee strike cycles.
        /// </para>
        /// </summary>
        public static bool CanFollowHit(CombatEventType type)
        {
            switch (type)
            {
                case CombatEventType.TargetsResolved:
                case CombatEventType.TargetRetargeted:
                case CombatEventType.HitCheck:
                case CombatEventType.MultiHitStart:
                case CombatEventType.MultiHitEnd:
                case CombatEventType.DamageRedirected:
                case CombatEventType.StatBreakdown:
                case CombatEventType.SystemMessage:
                case CombatEventType.StatusApplied:
                case CombatEventType.ChemistryStatusApplied:
                case CombatEventType.StatusRefreshed:
                case CombatEventType.StatusImmune:
                case CombatEventType.StatusCleansed:
                case CombatEventType.StageChanged:
                    return true;
                default:
                    return false;
            }
        }

        /// <summary>
        /// Reorders <paramref name="events"/>, the queue that follows a damaging move's MoveUsed, so
        /// each hit outcome of the move comes before the <see cref="CanFollowHit"/> events logged ahead
        /// of it. The scan stops at the next MoveUsed. Returns true when the order changed.
        /// </summary>
        public static bool HoistHitOutcomes(List<CombatEvent> events, Predicate<CombatEvent> isMoveOutcome)
        {
            if (events == null || isMoveOutcome == null)
                return false;

            bool changed = false;
            int insertAt = 0;
            for (int i = 0; i < events.Count; i++)
            {
                CombatEvent evt = events[i];
                if (evt.eventType == CombatEventType.MoveUsed)
                    break;

                if (IsHitOutcome(evt.eventType) && isMoveOutcome(evt))
                {
                    if (i > insertAt)
                    {
                        events.RemoveAt(i);
                        events.Insert(insertAt, evt);
                        changed = true;
                    }

                    insertAt++;
                    continue;
                }

                if (!CanFollowHit(evt.eventType))
                    insertAt = i + 1;
            }

            return changed;
        }

        /// <summary>The AP changes the battlefield shows as AP feedback (gains, spends and drains, refunds, caps, steals, blocked gains).</summary>
        public static bool IsApEvent(CombatEventType type)
        {
            return type == CombatEventType.APGained ||
                   type == CombatEventType.APSpent ||
                   type == CombatEventType.APRefunded ||
                   type == CombatEventType.APCapped ||
                   type == CombatEventType.APStolen ||
                   type == CombatEventType.APGainBlocked;
        }

        /// <summary>
        /// Takes out of <paramref name="events"/>, the queue that follows a damaging move's MoveUsed, the AP
        /// events its resolve logged before the first hit, and returns them in log order for the presenter to
        /// play at cast. All-In drains its ally (DrainAP, ResolveBeforeFirstHit) before it swings; since a hit
        /// never moves past AP, the drain used to hold the hit back, and a melee hit then landed only after
        /// the attacker had walked back.
        /// <para>
        /// Only the leading run counts: AP among the events a hit may pass (<see cref="CanFollowHit"/>), up to
        /// the move's first hit outcome or the first event a hit may not pass. AP after a passive stays with it
        /// (Immutable Ledger's +1 AP follows its trigger), and AP after a hit keeps its place. Nothing is taken
        /// when the move has no hit outcome before the next MoveUsed.
        /// </para>
        /// </summary>
        public static List<CombatEvent> TakeApBeforeFirstHit(List<CombatEvent> events, Predicate<CombatEvent> isMoveOutcome)
        {
            var taken = new List<CombatEvent>();
            if (events == null || isMoveOutcome == null)
                return taken;

            int leadEnd = -1;
            bool hasHit = false;
            for (int i = 0; i < events.Count; i++)
            {
                CombatEvent evt = events[i];
                if (evt.eventType == CombatEventType.MoveUsed)
                    break;

                bool hit = IsHitOutcome(evt.eventType) && isMoveOutcome(evt);
                if (leadEnd < 0 && (hit || !(IsApEvent(evt.eventType) || CanFollowHit(evt.eventType))))
                    leadEnd = i;

                if (hit)
                {
                    hasHit = true;
                    break;
                }
            }

            if (!hasHit || leadEnd <= 0)
                return taken;

            int write = 0;
            for (int i = 0; i < events.Count; i++)
            {
                if (i < leadEnd && IsApEvent(events[i].eventType))
                {
                    taken.Add(events[i]);
                    continue;
                }

                events[write++] = events[i];
            }

            events.RemoveRange(write, events.Count - write);
            return taken;
        }
    }
}
