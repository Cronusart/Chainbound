using System.Collections.Generic;
using System.Reflection;
using NUnit.Framework;
using UnityEngine;

namespace Chainbound.Combat.Tests
{
    /// <summary>
    /// Hit sounds play when the battlefield presents their hit. The presenter batches an outcome's sound with the
    /// outcomes queued right behind it, but a later hit, miss, dodge, block, heal or damage tick is presented on its
    /// own beat (each holds the battlefield), so it never joins: area and multi-hit moves used to sound every later
    /// hit with the first. Each queue below is what the presenter holds once the first outcome has been dequeued.
    /// Melee hits play their sound in PresentMeleeHitOutcome, after the strike cycle (checked in the live mock battle).
    /// </summary>
    public sealed class CombatOutcomeSoundTimingTests
    {
        private const string Move = "move-1";
        private readonly List<GameObject> _created = new List<GameObject>();
        private int _timestamp;

        [TearDown]
        public void TearDown()
        {
            for (int i = 0; i < _created.Count; i++)
            {
                if (_created[i] != null)
                    Object.DestroyImmediate(_created[i]);
            }

            _created.Clear();
        }

        [Test]
        public void AreaHit_EachTargetSoundsWithItsOwnHit()
        {
            // Pellet Storm or Ember Shower once the hits lead the queue: the fox's hit lands a damage hold later.
            CombatSfxOutcomeBatch batch = BuildBatch(
                Outcome(CombatEventType.DamageDealt, "frog"),
                Outcome(CombatEventType.StatBreakdown, "frog"),
                Outcome(CombatEventType.DamageDealt, "fox"),
                Outcome(CombatEventType.TargetsResolved, ""));

            Assert.That(Describe(batch), Is.EqualTo(new[] { "DamageDealt:frog" }));
        }

        [Test]
        public void MultiHit_EachHitSoundsWhenItLands()
        {
            CombatSfxOutcomeBatch batch = BuildBatch(
                Outcome(CombatEventType.DamageDealt, "target"),
                Outcome(CombatEventType.DamageDealt, "target"),
                Outcome(CombatEventType.Miss, "target"),
                Outcome(CombatEventType.BarrierBlocked, "target"));

            Assert.That(Describe(batch), Is.EqualTo(new[] { "DamageDealt:target" }));
        }

        [Test]
        public void HealsAndDamageTicks_SoundOnTheirOwnBeat()
        {
            Assert.That(
                Describe(BuildBatch(
                    Outcome(CombatEventType.HealApplied, "frog"),
                    Outcome(CombatEventType.HealApplied, "fox"))),
                Is.EqualTo(new[] { "HealApplied:frog" }));
            Assert.That(
                Describe(BuildBatch(
                    Outcome(CombatEventType.HPDotDamage, "frog"),
                    Outcome(CombatEventType.HPDotDamage, "fox"))),
                Is.EqualTo(new[] { "HPDotDamage:frog" }));
        }

        [Test]
        public void KnockOutOfTheHitTarget_StillFollowsTheImpact()
        {
            // The catalog plays the knockout sting a short delay after the impact it belongs to.
            CombatSfxOutcomeBatch batch = BuildBatch(
                Outcome(CombatEventType.DamageDealt, "target"),
                Outcome(CombatEventType.StatBreakdown, "target"),
                Outcome(CombatEventType.ChainlingKO, "target"));

            Assert.That(Describe(batch), Is.EqualTo(new[] { "DamageDealt:target", "ChainlingKO:target" }));
        }

        private CombatSfxOutcomeBatch BuildBatch(params CombatEvent[] events)
        {
            var presenterObject = new GameObject("SoundTimingPresenter");
            _created.Add(presenterObject);
            var presenter = presenterObject.AddComponent<Combat2BattlefieldPresenter>();
            FieldInfo queueField = typeof(Combat2BattlefieldPresenter).GetField(
                "_eventQueue",
                BindingFlags.Instance | BindingFlags.NonPublic);
            MethodInfo build = typeof(Combat2BattlefieldPresenter).GetMethod(
                "BuildCombatSfxOutcomeBatch",
                BindingFlags.Instance | BindingFlags.NonPublic);
            Assert.That(queueField, Is.Not.Null);
            Assert.That(build, Is.Not.Null);

            var queue = (Queue<CombatEvent>)queueField.GetValue(presenter);
            for (int i = 1; i < events.Length; i++)
                queue.Enqueue(events[i]);

            return (CombatSfxOutcomeBatch)build.Invoke(presenter, new object[] { events[0] });
        }

        private CombatEvent Outcome(CombatEventType type, string targetId)
        {
            return new CombatEvent
            {
                timestamp = _timestamp++,
                turn = 1,
                eventType = type,
                moveId = Move,
                sourceId = "actor",
                targetId = targetId,
            };
        }

        private static string[] Describe(CombatSfxOutcomeBatch batch)
        {
            var parts = new List<string>();
            for (int i = 0; batch != null && i < batch.outcomes.Count; i++)
                parts.Add(batch.outcomes[i].evt.eventType + ":" + batch.outcomes[i].evt.targetId);
            return parts.ToArray();
        }
    }
}
