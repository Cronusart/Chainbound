using System.Collections.Generic;
using NUnit.Framework;

namespace Chainbound.Combat.Tests
{
    /// <summary>
    /// A damaging move's hits play on contact and the callouts the resolver logged ahead of them follow
    /// (<see cref="CombatHitPresentationOrder"/>). Event lists mirror what the resolver logs after MoveUsed;
    /// each event's timestamp is its log index, so the asserts read as the presented log order.
    /// </summary>
    public sealed class CombatHitPresentationOrderTests
    {
        private const string Move = "move-1";
        private const string OtherMove = "move-2";

        [Test]
        public void SingleHit_PlaysBeforeTheChemistryAndStageCalloutsLoggedAheadOfIt()
        {
            // Frost Shot: targets, Frozen, SPD down, then the damage.
            List<CombatEvent> events = Events(
                (CombatEventType.TargetsResolved, Move, "target"),
                (CombatEventType.ChemistryStatusApplied, Move, "target"),
                (CombatEventType.StageChanged, Move, "target"),
                (CombatEventType.DamageDealt, Move, "target"),
                (CombatEventType.StatBreakdown, Move, "target"));

            Assert.That(Hoist(events), Is.True);
            Assert.That(Order(events), Is.EqualTo(new[] { 3, 0, 1, 2, 4 }));
        }

        [Test]
        public void MultiHit_GathersEveryHitAtTheHeadForTheMeleeStrikeCycles()
        {
            // Chain Fork as logged in the mock battle: the melee drain takes the hits at the head of
            // the queue, one strike cycle each, so they must pass the multi-hit marker too.
            List<CombatEvent> events = Events(
                (CombatEventType.TargetsResolved, Move, "target"),
                (CombatEventType.MultiHitStart, "", ""),
                (CombatEventType.ChemistryStatusApplied, Move, "target"),
                (CombatEventType.DamageDealt, Move, "target"),
                (CombatEventType.StatBreakdown, Move, "target"),
                (CombatEventType.DamageDealt, Move, "target"),
                (CombatEventType.StatBreakdown, Move, "target"),
                (CombatEventType.DamageDealt, Move, "target"),
                (CombatEventType.StatBreakdown, Move, "target"),
                (CombatEventType.MultiHitEnd, "", ""));

            Assert.That(Hoist(events), Is.True);
            Assert.That(Order(events), Is.EqualTo(new[] { 3, 5, 7, 0, 1, 2, 4, 6, 8, 9 }));
        }

        [Test]
        public void AreaHit_LandsOnEveryTargetBeforeTheBurnCallout()
        {
            // Ember Shower: Burned on the first target is logged before either hit.
            List<CombatEvent> events = Events(
                (CombatEventType.TargetsResolved, Move, ""),
                (CombatEventType.ChemistryStatusApplied, Move, "frog"),
                (CombatEventType.DamageDealt, Move, "frog"),
                (CombatEventType.StatBreakdown, Move, "frog"),
                (CombatEventType.DamageDealt, Move, "fox"),
                (CombatEventType.StatBreakdown, Move, "fox"));

            Assert.That(Hoist(events), Is.True);
            Assert.That(Order(events), Is.EqualTo(new[] { 2, 4, 0, 1, 3, 5 }));
        }

        [Test]
        public void SkippedConditionalDamage_TheSystemMessageFollowsTheHit()
        {
            // Finish Burn on a foe above 40% HP, as the resolver logs it against a Gas or Frozen foe: the
            // chemistry status, then the skipped bonus as a SystemMessage with no move, then the hit. The
            // message used to stop the scan, so the Burned callout held the impact back 0.8 s.
            List<CombatEvent> events = Events(
                (CombatEventType.TargetsResolved, Move, "target"),
                (CombatEventType.ChemistryStatusApplied, Move, "target"),
                (CombatEventType.SystemMessage, "", ""),
                (CombatEventType.DamageDealt, Move, "target"),
                (CombatEventType.StatBreakdown, Move, "target"),
                (CombatEventType.StatusCleansed, Move, "target"));

            Assert.That(CombatHitPresentationOrder.CanFollowHit(CombatEventType.SystemMessage), Is.True);
            Assert.That(Hoist(events), Is.True);
            Assert.That(Order(events), Is.EqualTo(new[] { 3, 0, 1, 2, 4, 5 }));
        }

        [Test]
        public void MultiHit_SkippedConditionalEffectsBetweenHits_KeepEveryHitInTheStrikeCycles()
        {
            // Interest Strike when its Def-over-Atk condition fails: a SystemMessage after each hit. Before,
            // the first one kept the second hit out of the melee drain, so it landed after the walk back.
            List<CombatEvent> events = Events(
                (CombatEventType.TargetsResolved, Move, "target"),
                (CombatEventType.MultiHitStart, "", ""),
                (CombatEventType.DamageDealt, Move, "target"),
                (CombatEventType.StatBreakdown, Move, "target"),
                (CombatEventType.SystemMessage, "", ""),
                (CombatEventType.DamageDealt, Move, "target"),
                (CombatEventType.StatBreakdown, Move, "target"),
                (CombatEventType.SystemMessage, "", ""),
                (CombatEventType.MultiHitEnd, "", ""));

            Assert.That(Hoist(events), Is.True);
            Assert.That(Order(events), Is.EqualTo(new[] { 2, 5, 0, 1, 3, 4, 6, 7, 8 }));
        }

        [Test]
        public void Hit_NeverPassesAKnockOutAPassiveOrAnotherMovesHit()
        {
            List<CombatEvent> knockOut = Events(
                (CombatEventType.TargetsResolved, Move, "frog"),
                (CombatEventType.DamageDealt, Move, "frog"),
                (CombatEventType.StatBreakdown, Move, "frog"),
                (CombatEventType.ChainlingKO, Move, "frog"),
                (CombatEventType.ChemistryStatusApplied, Move, "fox"),
                (CombatEventType.DamageDealt, Move, "fox"),
                (CombatEventType.StatBreakdown, Move, "fox"));
            Hoist(knockOut);
            Assert.That(Order(knockOut), Is.EqualTo(new[] { 1, 0, 2, 3, 5, 4, 6 }));

            List<CombatEvent> passive = Events(
                (CombatEventType.TargetsResolved, Move, "target"),
                (CombatEventType.PassiveTriggered, "", "target"),
                (CombatEventType.StageChanged, Move, "target"),
                (CombatEventType.DamageDealt, Move, "target"));
            Hoist(passive);
            Assert.That(Order(passive), Is.EqualTo(new[] { 0, 1, 3, 2 }));

            List<CombatEvent> counter = Events(
                (CombatEventType.TargetsResolved, Move, "target"),
                (CombatEventType.DamageDealt, OtherMove, "actor"),
                (CombatEventType.StatusApplied, Move, "target"),
                (CombatEventType.DamageDealt, Move, "target"));
            Hoist(counter);
            Assert.That(Order(counter), Is.EqualTo(new[] { 0, 1, 3, 2 }));
        }

        [Test]
        public void ApDrainedBeforeTheFirstHit_PlaysAtCastAndTheHitLeads()
        {
            // All-In as logged: its ally drain (ResolveBeforeFirstHit) and the drain summary come before the hit.
            // A hit never passes AP, so they used to hold it back; now they play at cast and the hit leads the rest.
            List<CombatEvent> events = Events(
                (CombatEventType.TargetsResolved, Move, "target"),
                (CombatEventType.APSpent, "", "ally"),
                (CombatEventType.APSpent, "", ""),
                (CombatEventType.DamageDealt, Move, "target"),
                (CombatEventType.StatBreakdown, Move, "target"),
                (CombatEventType.MoveRecharging, "", ""));

            Assert.That(Order(TakeApAtCast(events)), Is.EqualTo(new[] { 1, 2 }));
            Assert.That(Hoist(events), Is.True);
            Assert.That(Order(events), Is.EqualTo(new[] { 3, 0, 4, 5 }));

            List<CombatEvent> miss = Events(
                (CombatEventType.TargetsResolved, Move, "target"),
                (CombatEventType.APSpent, "", "ally"),
                (CombatEventType.Miss, Move, "target"));
            Assert.That(Order(TakeApAtCast(miss)), Is.EqualTo(new[] { 1 }));
            Hoist(miss);
            Assert.That(Order(miss), Is.EqualTo(new[] { 2, 0 }));
        }

        [Test]
        public void ApDrainedBeforeAPassive_PlaysAtCast_ThePassiveKeepsItsOwnAp()
        {
            // All-In into Immutable Ledger: the drain still plays at cast; the ledger's +1 AP follows its trigger,
            // and a hit passes neither.
            List<CombatEvent> events = Events(
                (CombatEventType.TargetsResolved, Move, "target"),
                (CombatEventType.APSpent, "", "ally"),
                (CombatEventType.APSpent, "", ""),
                (CombatEventType.PassiveTriggered, "ledger", ""),
                (CombatEventType.APGained, "", "target"),
                (CombatEventType.DamageDealt, Move, "target"),
                (CombatEventType.StatBreakdown, Move, "target"));

            Assert.That(Order(TakeApAtCast(events)), Is.EqualTo(new[] { 1, 2 }));
            Assert.That(Hoist(events), Is.False);
            Assert.That(Order(events), Is.EqualTo(new[] { 0, 3, 4, 5, 6 }));
        }

        [Test]
        public void ApLoggedAfterAHit_KeepsItsPlace()
        {
            // Interest Strike with its condition met: +1 AP after each hit. Only AP before the first hit moves to
            // the cast, and a hit never passes AP, so the second hit still waits behind the first gain.
            List<CombatEvent> events = Events(
                (CombatEventType.TargetsResolved, Move, "target"),
                (CombatEventType.MultiHitStart, "", ""),
                (CombatEventType.DamageDealt, Move, "target"),
                (CombatEventType.StatBreakdown, Move, "target"),
                (CombatEventType.APGained, "", "actor"),
                (CombatEventType.DamageDealt, Move, "target"),
                (CombatEventType.StatBreakdown, Move, "target"),
                (CombatEventType.APGained, "", "actor"),
                (CombatEventType.MultiHitEnd, "", ""));

            Assert.That(TakeApAtCast(events), Is.Empty);
            Assert.That(Hoist(events), Is.True);
            Assert.That(Order(events), Is.EqualTo(new[] { 2, 0, 1, 3, 4, 5, 6, 7, 8 }));
        }

        [Test]
        public void ApWithoutAHitOfTheMove_IsLeftInPlace()
        {
            // The scan ends at the next MoveUsed before any hit of this move: there is no hit to hold back.
            List<CombatEvent> events = Events(
                (CombatEventType.TargetsResolved, Move, "target"),
                (CombatEventType.APSpent, "", "ally"),
                (CombatEventType.MoveUsed, OtherMove, "target"),
                (CombatEventType.DamageDealt, OtherMove, "target"));

            Assert.That(TakeApAtCast(events), Is.Empty);
            Assert.That(Order(events), Is.EqualTo(new[] { 0, 1, 2, 3 }));
        }

        [Test]
        public void Scan_StopsAtTheNextMoveUsed()
        {
            // The same move used again in the next action keeps its own order.
            List<CombatEvent> events = Events(
                (CombatEventType.TargetsResolved, Move, "target"),
                (CombatEventType.DamageDealt, Move, "target"),
                (CombatEventType.StatBreakdown, Move, "target"),
                (CombatEventType.MoveUsed, Move, "target"),
                (CombatEventType.TargetsResolved, Move, "target"),
                (CombatEventType.StageChanged, Move, "target"),
                (CombatEventType.DamageDealt, Move, "target"));

            Assert.That(Hoist(events), Is.True);
            Assert.That(Order(events), Is.EqualTo(new[] { 1, 0, 2, 3, 4, 5, 6 }));
        }

        [Test]
        public void MissDodgeAndBlock_AreHitOutcomesToo()
        {
            List<CombatEvent> miss = Events(
                (CombatEventType.TargetsResolved, Move, "target"),
                (CombatEventType.Miss, Move, "target"));
            Hoist(miss);
            Assert.That(Order(miss), Is.EqualTo(new[] { 1, 0 }));

            List<CombatEvent> dodge = Events(
                (CombatEventType.TargetsResolved, Move, "target"),
                (CombatEventType.Dodge, Move, "target"));
            Hoist(dodge);
            Assert.That(Order(dodge), Is.EqualTo(new[] { 1, 0 }));

            List<CombatEvent> blocked = Events(
                (CombatEventType.TargetsResolved, Move, "target"),
                (CombatEventType.StageChanged, Move, "target"),
                (CombatEventType.BarrierBlocked, Move, "target"));
            Hoist(blocked);
            Assert.That(Order(blocked), Is.EqualTo(new[] { 2, 0, 1 }));
        }

        [Test]
        public void AlreadyInOrder_ReportsNoChange()
        {
            // Cryo Ray: the stage change is logged after the hit.
            List<CombatEvent> events = Events(
                (CombatEventType.DamageDealt, Move, "target"),
                (CombatEventType.StatBreakdown, Move, "target"),
                (CombatEventType.StageChanged, Move, "target"));

            Assert.That(Hoist(events), Is.False);
            Assert.That(Order(events), Is.EqualTo(new[] { 0, 1, 2 }));
        }

        private static bool Hoist(List<CombatEvent> events)
        {
            return CombatHitPresentationOrder.HoistHitOutcomes(events, evt => evt.moveId == Move);
        }

        private static List<CombatEvent> TakeApAtCast(List<CombatEvent> events)
        {
            return CombatHitPresentationOrder.TakeApBeforeFirstHit(events, evt => evt.moveId == Move);
        }

        private static List<CombatEvent> Events(params (CombatEventType type, string moveId, string targetId)[] specs)
        {
            var events = new List<CombatEvent>(specs.Length);
            for (int i = 0; i < specs.Length; i++)
            {
                events.Add(new CombatEvent
                {
                    timestamp = i,
                    eventType = specs[i].type,
                    moveId = specs[i].moveId,
                    sourceId = "actor",
                    targetId = specs[i].targetId,
                });
            }

            return events;
        }

        private static int[] Order(List<CombatEvent> events)
        {
            var order = new int[events.Count];
            for (int i = 0; i < events.Count; i++)
                order[i] = events[i].timestamp;
            return order;
        }
    }
}
