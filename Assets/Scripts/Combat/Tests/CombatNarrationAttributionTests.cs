using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace Chainbound.Combat.Tests
{
    /// <summary>
    /// Resolver to event log: every effect names its cause, and a passive announces itself only when it
    /// changed something (cause-aware narration, 2026-11-05).
    /// </summary>
    public sealed class CombatNarrationAttributionTests
    {
        private const string StatusCatalogPath = "Assets/Data/Combat/StatusDef/Catalog/StatusCatalog.asset";

        private readonly List<Object> _createdAssets = new List<Object>();

        [TearDown]
        public void TearDown()
        {
            for (int i = 0; i < _createdAssets.Count; i++)
            {
                if (_createdAssets[i] != null)
                    Object.DestroyImmediate(_createdAssets[i]);
            }
            _createdAssets.Clear();
        }

        [Test]
        public void PassiveThatChangesNothing_DoesNotAnnounce()
        {
            CombatResolver resolver = CreateResolver();
            ChainlingInstance holder = Chainling("holder", 0, 20);
            MoveInstance idle = Passive("idle_probe", PassiveTriggerCondition.TurnStart);
            holder.moves.Add(idle);
            CombatState state = resolver.InitializeBattle(Team(0, holder), Team(1, Chainling("foe", 0, 10)));

            resolver.BeginTurn(state);

            Assert.That(resolver.Log.Events.Any(e => e.eventType == CombatEventType.PassiveTriggered), Is.False,
                "A passive with no effect stays quiet.");
        }

        [Test]
        public void PassiveThatLands_AnnouncesBeforeItsEffectsAndTagsThem()
        {
            CombatResolver resolver = CreateResolver();
            ChainlingInstance holder = Chainling("holder", 0, 20);
            MoveInstance surge = Passive("surge_probe", PassiveTriggerCondition.TurnStart);
            surge.stageChanges.Add(new MoveStageChange { stat = CoreStat.Speed, stages = 1, chance = 1f, targetsSelf = true });
            holder.moves.Add(surge);
            CombatState state = resolver.InitializeBattle(Team(0, holder), Team(1, Chainling("foe", 0, 10)));

            resolver.BeginTurn(state);

            List<CombatEvent> events = resolver.Log.Events.ToList();
            int trigger = events.FindIndex(e => e.eventType == CombatEventType.PassiveTriggered);
            int stage = events.FindIndex(e => e.eventType == CombatEventType.StageChanged && e.targetId == "holder");
            Assert.That(trigger, Is.GreaterThanOrEqualTo(0));
            Assert.That(stage, Is.GreaterThan(trigger), "The trigger line comes first.");
            Assert.That(events[trigger].causeKind, Is.EqualTo(CombatCauseKind.Passive));
            Assert.That(events[trigger].causeId, Is.EqualTo("surge_probe"));
            Assert.That(events[stage].causeKind, Is.EqualTo(CombatCauseKind.Passive));
            Assert.That(events[stage].causeOwnerId, Is.EqualTo("holder"));
            for (int i = 0; i < events.Count; i++)
                Assert.That(events[i].timestamp, Is.EqualTo(i), "Inserting the trigger keeps timestamps in order.");
        }

        [Test]
        public void FeeCollector_NamesHolderFoeAndPassive()
        {
            CombatResolver resolver = CreateResolver();
            ChainlingInstance holder = Chainling("holder", 1, 20);
            holder.moves.Add(CombatFactory.CreateMove(LoadMove("fee_collector")));
            ChainlingInstance foe = Chainling("foe", 3, 10);
            CombatState state = resolver.InitializeBattle(Team(0, holder), Team(1, foe));

            resolver.ExecuteTurn(state, CombatAction.Pass(0), CombatAction.Pass(1));

            CombatEvent trigger = resolver.Log.Events.First(e => e.eventType == CombatEventType.PassiveTriggered);
            Assert.That(trigger.sourceId, Is.EqualTo("holder"));
            Assert.That(trigger.targetId, Is.EqualTo("foe"));
            Assert.That(trigger.causeId, Is.EqualTo("fee_collector"));
            Assert.That(trigger.moveId, Is.Not.Empty);
            Assert.That(resolver.Log.Events.Any(e =>
                e.eventType == CombatEventType.APSpent && e.targetId == "foe" && e.causeId == "fee_collector"), Is.True);
        }

        [Test]
        public void DrainedRegen_IsTaggedWithItsStatus()
        {
            CombatResolver resolver = CreateResolver();
            ChainlingInstance holder = Chainling("holder", 0, 20);
            CombatState state = resolver.InitializeBattle(Team(0, holder), Team(1, Chainling("foe", 0, 10)));
            holder.statuses.Add(new StatusInstance(StatusId.Drained, StatusClass.Duration, StatusOrigin.ChemistryOnly, 1, "foe"));

            resolver.BeginTurn(state);

            CombatEvent regen = resolver.Log.Events.Last(e =>
                e.targetId == "holder" && e.apMutationSource == CombatApMutationSource.TurnRegen);
            Assert.That(regen.causeKind, Is.EqualTo(CombatCauseKind.Status));
            Assert.That(regen.causeId, Is.EqualTo(nameof(StatusId.Drained)));
            Assert.That(regen.causeOwnerId, Is.EqualTo("foe"));
        }

        [Test]
        public void BurnTick_CarriesStatusTierAndTarget()
        {
            CombatResolver resolver = CreateResolver();
            ChainlingInstance holder = Chainling("holder", 0, 20);
            CombatState state = resolver.InitializeBattle(Team(0, holder), Team(1, Chainling("foe", 0, 10)));
            holder.statuses.Add(new StatusInstance(StatusId.Rugged, StatusClass.Duration, StatusOrigin.ChemistryOnly, 2, "foe")
            {
                counterValue = 2,
            });

            resolver.EndTurn(state);

            CombatEvent tick = resolver.Log.Events.First(e => e.eventType == CombatEventType.HPDotDamage);
            Assert.That(tick.statusId, Is.EqualTo(StatusId.Rugged));
            Assert.That(tick.intValue2, Is.EqualTo(2), "The burn tier rides along for narration.");
            Assert.That(tick.causeKind, Is.EqualTo(CombatCauseKind.Status));
            Assert.That(tick.targetId, Is.EqualTo("holder"));
        }

        [Test]
        public void JammedAccuracyDrop_LogsTargetAndCombatStage()
        {
            StatusCatalogSO catalog = AssetDatabase.LoadAssetAtPath<StatusCatalogSO>(StatusCatalogPath);
            var log = new CombatEventLog(11);
            var processor = new StatusProcessor(catalog, log);
            ChainlingInstance holder = Chainling("holder", 0, 20);
            log.RegisterName("holder", "Holder");

            processor.ApplyStatus(holder, StatusId.Jammed, 2, "foe", 1, bypassChemistryCheck: true);

            CombatEvent stage = log.Events.First(e => e.eventType == CombatEventType.StageChanged);
            Assert.That(stage.targetId, Is.EqualTo("holder"));
            Assert.That(CombatEffectGlossary.IsCombatStageEvent(stage), Is.True);
            Assert.That(CombatEffectGlossary.StageWord(stage), Is.EqualTo("ACC"));
            Assert.That(stage.intValue, Is.EqualTo(-1));
        }

        [Test]
        public void AllyWall_RemembersItsCaster()
        {
            CombatResolver resolver = CreateResolver();
            ChainlingInstance caster = Chainling("caster", 6, 40);
            caster.moves.Add(CombatFactory.CreateMove(LoadMove("blockade")));
            ChainlingInstance ward = Chainling("ward", 0, 30);
            ChainlingInstance foe = Chainling("foe", 2, 5);
            MoveInstance jab = new MoveInstance
            {
                instanceId = "jab",
                definitionId = "jab",
                displayName = "Jab",
                category = MoveCategory.DamagingMelee,
                targeting = MoveTargeting.SingleEnemy,
                contactType = ContactType.Contact,
                apCost = 2,
                basePower = 30,
                baseAccuracy = 100,
                hitCount = 1,
                hitCountMax = 1,
            };
            jab.resolveProfile.accuracy.forceHit = true;
            foe.moves.Add(jab);
            CombatState state = resolver.InitializeBattle(Team(0, caster, ward), Team(1, foe, Chainling("idle", 0, 1)));

            resolver.ExecuteTurn2v2(
                state,
                new List<CombatAction> { CombatAction.UseMove(0, 0, 0, 1), CombatAction.Pass(0) },
                new List<CombatAction> { CombatAction.UseMove(1, 0, 0, 1), CombatAction.Pass(1) });

            Assert.That(ward.ResolveWallCaster("blockade"), Is.EqualTo("caster"));
            WallInterceptPayload payload = resolver.Log.Events
                .Select(e => WallInterceptPayload.TryFromEvent(e, out WallInterceptPayload p) ? p : null)
                .FirstOrDefault(p => p != null && p.wallActiveBeforeHit);
            Assert.That(payload, Is.Not.Null, "The jab met the wall.");
            Assert.That(payload.wallCasterId, Is.EqualTo("caster"));
        }

        private CombatResolver CreateResolver()
        {
            TypeChemistryMatrixSO matrix = ScriptableObject.CreateInstance<TypeChemistryMatrixSO>();
            _createdAssets.Add(matrix);
            StatusCatalogSO catalog = AssetDatabase.LoadAssetAtPath<StatusCatalogSO>(StatusCatalogPath);
            Assert.That(catalog, Is.Not.Null, "Missing status catalog.");
            return new CombatResolver(matrix, catalog, 1234, true);
        }

        private static MoveDefinitionSO LoadMove(string id)
        {
            MoveDefinitionSO move = AssetDatabase.LoadAssetAtPath<MoveDefinitionSO>($"Assets/Data/Combat/Moves/Move_{id}.asset");
            Assert.That(move, Is.Not.Null, $"Missing imported move asset {id}.");
            return move;
        }

        private static MoveInstance Passive(string id, PassiveTriggerCondition trigger)
        {
            return new MoveInstance
            {
                instanceId = id + "_instance",
                definitionId = id,
                displayName = id,
                category = MoveCategory.Passive,
                targeting = MoveTargeting.Self,
                triggerCondition = trigger,
                rarity = RarityTier.Common,
            };
        }

        private static ChainlingInstance Chainling(string id, int ap, int speed)
        {
            var chainling = new ChainlingInstance
            {
                instanceId = id,
                speciesId = id,
                displayName = id,
                currentAP = ap,
                baseMaxHP = 400,
                currentHP = 400,
                baseMeleeAtk = 50,
                baseMeleeDef = 50,
                baseRangedAtk = 50,
                baseRangedDef = 50,
                baseSpeed = speed,
                stars = 1,
                maxSlots = 4,
                isAlive = true,
            };
            chainling.SyncDisplayVitals();
            return chainling;
        }

        private static TeamState Team(int index, params ChainlingInstance[] chainlings)
        {
            var team = new TeamState(index, $"Team {index}");
            team.chainlings.AddRange(chainlings);
            return team;
        }
    }
}
