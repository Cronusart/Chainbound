using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace Chainbound.Combat.Tests
{
    public sealed class CombatIssuesMasterV3Wp1Tests
    {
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
        public void FeeCollector_TurnStartDrainCanReachZero()
        {
            CombatResolver resolver = CreateResolver(EmptyCatalog());
            CombatState state = CreateFeeCollectorTurnStartState(resolver, out _, out ChainlingInstance foe);

            resolver.BeginTurn(state);

            Assert.That(state.currentPhase, Is.EqualTo(TurnPhase.ActionSelection));
            Assert.That(foe.currentAP, Is.Zero);
            Assert.That(resolver.Log.Events.Any(e =>
                e.eventType == CombatEventType.PassiveTriggered &&
                e.message.Contains("Fee Collector drained 1 AP")), Is.True);
            Assert.That(resolver.Log.Events.Any(e => e.eventType == CombatEventType.ActionFailed), Is.False);
        }

        [Test]
        public void TurnStartOrder_IsIdenticalAcrossAi2v2AndInteractive()
        {
            CombatResolver interactiveResolver = CreateResolver(EmptyCatalog());
            CombatState interactive = CreateFeeCollectorTurnStartState(
                interactiveResolver, out _, out ChainlingInstance interactiveFoe);
            interactiveResolver.BeginTurn(interactive);

            CombatResolver directResolver = CreateResolver(EmptyCatalog());
            CombatState direct = CreateFeeCollectorTurnStartState(
                directResolver, out _, out ChainlingInstance directFoe);
            directResolver.ExecuteTurn2v2(
                direct,
                new List<CombatAction> { CombatAction.Pass(0) },
                new List<CombatAction> { CombatAction.Pass(1) });

            CombatResolver aiResolver = CreateResolver(EmptyCatalog());
            CombatState aiState = CreateFeeCollectorTurnStartState(
                aiResolver, out _, out ChainlingInstance aiFoe);
            var observer = new ObservingPassAi(aiFoe);
            aiResolver.ExecuteTurnWithAI(aiState, observer, new ObservingPassAi(aiFoe));

            Assert.That(interactiveFoe.currentAP, Is.Zero);
            Assert.That(directFoe.currentAP, Is.Zero);
            Assert.That(observer.ObservedApAtSelection, Is.Zero);
            Assert.That(aiFoe.currentAP, Is.Zero);
            Assert.That(interactive.feeCollectorAppliedTurn, Is.EqualTo(1));
            Assert.That(direct.feeCollectorAppliedTurn, Is.EqualTo(1));
            Assert.That(aiState.feeCollectorAppliedTurn, Is.EqualTo(1));
        }

        [Test]
        public void MemoryLeak_HasOneTurnCooldown()
        {
            MoveDefinitionSO definition = LoadMove("memory_leak");
            Assert.That(definition.rechargeTurns, Is.EqualTo(2));
            StringAssert.Contains("1-turn recharge", definition.description);

            CombatResolver resolver = CreateResolver(EmptyCatalog());
            ChainlingInstance user = Chainling("user", 0, 20);
            ChainlingInstance victim = Chainling("victim", 0, 10);
            MoveInstance memoryLeak = CombatFactory.CreateMove(definition);
            user.moves.Add(memoryLeak);
            CombatState state = resolver.InitializeBattle(Team(0, user), Team(1, victim));
            var eligibility = new CombatActionEligibilityService();

            resolver.ExecuteTurn(state, CombatAction.UseMove(0, 0), CombatAction.Pass(1));
            resolver.BeginTurn(state);
            Assert.That(state.currentTurn, Is.EqualTo(2));
            Assert.That(eligibility.EvaluateMoveSelection(user, memoryLeak, state).canSelect, Is.False);

            List<CombatResolver.CombatActionStep> steps = resolver.BuildActionQueueForCurrentTurn(
                state,
                new List<CombatAction> { CombatAction.Pass(0) },
                new List<CombatAction> { CombatAction.Pass(1) });
            foreach (CombatResolver.CombatActionStep step in steps)
                resolver.ExecuteActionStep(state, step);
            resolver.EndTurn(state);

            resolver.BeginTurn(state);
            Assert.That(state.currentTurn, Is.EqualTo(3));
            Assert.That(victim.currentAP, Is.EqualTo(4));
            Assert.That(eligibility.EvaluateMoveSelection(user, memoryLeak, state).canSelect, Is.True);
        }

        [Test]
        public void RestAction_ClearsTaxAndCleansMostRecentDebuff()
        {
            StatusCatalogSO catalog = Catalog(
                Debuff(StatusId.Staggered, StatusOrigin.General),
                Debuff(StatusId.Exposed, StatusOrigin.General));
            CombatResolver resolver = CreateResolver(catalog);
            ChainlingInstance actor = Chainling("resting", 0, 20);
            ChainlingInstance foe = Chainling("foe", 0, 10);
            actor.nextMoveApSurcharge = 1;
            actor.nextMoveApSurchargeGrantedTurn = 1;
            actor.statuses.Add(new StatusInstance(
                StatusId.Staggered, StatusClass.Duration, StatusOrigin.General, 3, "older"));
            actor.statuses.Add(new StatusInstance(
                StatusId.Exposed, StatusClass.Duration, StatusOrigin.General, 3, "newer"));
            CombatState state = resolver.InitializeBattle(Team(0, actor), Team(1, foe));

            resolver.ExecuteTurn(state, CombatAction.Pass(0), CombatAction.Pass(1));

            Assert.That(actor.nextMoveApSurcharge, Is.Zero);
            Assert.That(actor.nextMoveApSurchargeGrantedTurn, Is.EqualTo(-1));
            Assert.That(actor.statuses.Any(s => s.statusId == StatusId.Staggered), Is.True);
            Assert.That(actor.statuses.Any(s => s.statusId == StatusId.Exposed), Is.False);
            Assert.That(actor.currentAP, Is.EqualTo(2), "Rest grants no AP beyond normal turn regen.");
        }

        [Test]
        public void RestAction_CleansChemistryDebuff()
        {
            StatusCatalogSO catalog = Catalog(
                Debuff(StatusId.Staggered, StatusOrigin.General),
                Debuff(StatusId.Drained, StatusOrigin.ChemistryOnly));

            CombatResolver firstResolver = CreateResolver(catalog);
            ChainlingInstance first = Chainling("first", 0, 20);
            first.statuses.Add(new StatusInstance(
                StatusId.Staggered, StatusClass.Duration, StatusOrigin.General, 3, "older"));
            first.statuses.Add(new StatusInstance(
                StatusId.Drained, StatusClass.Duration, StatusOrigin.ChemistryOnly, 3, "newer"));
            CombatState firstState = firstResolver.InitializeBattle(
                Team(0, first), Team(1, Chainling("first_foe", 0, 10)));
            firstResolver.ExecuteTurn(firstState, CombatAction.Pass(0), CombatAction.Pass(1));
            int beforeNextRegen = first.currentAP;
            firstResolver.BeginTurn(firstState);

            Assert.That(first.statuses.Any(s => s.statusId == StatusId.Drained), Is.False);
            Assert.That(first.statuses.Any(s => s.statusId == StatusId.Staggered), Is.True);
            Assert.That(first.currentAP - beforeNextRegen, Is.EqualTo(2));

            CombatResolver secondResolver = CreateResolver(catalog);
            ChainlingInstance second = Chainling("second", 0, 20);
            second.statuses.Add(new StatusInstance(
                StatusId.Drained, StatusClass.Duration, StatusOrigin.ChemistryOnly, 3, "older"));
            second.statuses.Add(new StatusInstance(
                StatusId.Staggered, StatusClass.Duration, StatusOrigin.General, 3, "newer"));
            CombatState secondState = secondResolver.InitializeBattle(
                Team(0, second), Team(1, Chainling("second_foe", 0, 10)));
            secondResolver.ExecuteTurn(secondState, CombatAction.Pass(0), CombatAction.Pass(1));

            Assert.That(second.statuses.Any(s => s.statusId == StatusId.Staggered), Is.False);
            Assert.That(second.statuses.Any(s => s.statusId == StatusId.Drained), Is.True);
        }

        [Test]
        public void CleanseMove_StaysGeneralOnly()
        {
            StatusCatalogSO catalog = Catalog(
                Debuff(StatusId.Staggered, StatusOrigin.General),
                Debuff(StatusId.Drained, StatusOrigin.ChemistryOnly));
            var log = new CombatEventLog(77);
            var apService = new CombatApService(log);
            var processor = new StatusProcessor(catalog, log, apService);
            var executor = new UtilityEffectExecutor(log, apService, processor);
            ChainlingInstance actor = Chainling("cleanse_target", 0, 10);
            actor.statuses.Add(new StatusInstance(
                StatusId.Staggered, StatusClass.Duration, StatusOrigin.General, 3, "general"));
            actor.statuses.Add(new StatusInstance(
                StatusId.Drained, StatusClass.Duration, StatusOrigin.ChemistryOnly, 3, "chemistry"));

            executor.Execute(
                actor,
                actor,
                CombatFactory.CreateMove(LoadMove("cleanse")),
                1,
                true,
                new CombatRng(77));

            Assert.That(actor.statuses.Any(s => s.statusId == StatusId.Staggered), Is.False);
            Assert.That(actor.statuses.Any(s => s.statusId == StatusId.Drained), Is.True);
        }

        private CombatState CreateFeeCollectorTurnStartState(
            CombatResolver resolver,
            out ChainlingInstance holder,
            out ChainlingInstance foe)
        {
            holder = Chainling("holder", 0, 20);
            holder.moves.Add(Move("fee_collector", MoveCategory.Passive, MoveTargeting.Self, 0));
            holder.statuses.Add(new StatusInstance(
                StatusId.ThreadLock, StatusClass.Duration, StatusOrigin.General, 3, "setup"));

            foe = Chainling("foe", 0, 10);
            foe.armedUtilityWindows.Add(new ArmedUtilityWindow
            {
                trigger = ArmedWindowTrigger.OwnerTurnStart,
                turnsRemaining = 1,
                hitsRemaining = 1,
                activateOnTurn = 1,
                apDelta = -1,
                sourceTag = "setup_drain",
            });
            return resolver.InitializeBattle(Team(0, holder), Team(1, foe));
        }

        private CombatResolver CreateResolver(StatusCatalogSO catalog)
        {
            TypeChemistryMatrixSO matrix = CreateAsset<TypeChemistryMatrixSO>();
            return new CombatResolver(matrix, catalog, 1234, true);
        }

        private StatusCatalogSO EmptyCatalog()
        {
            return Catalog();
        }

        private StatusCatalogSO Catalog(params StatusDefinitionSO[] definitions)
        {
            StatusCatalogSO catalog = CreateAsset<StatusCatalogSO>();
            catalog.definitions.AddRange(definitions);
            catalog.BuildLookup();
            return catalog;
        }

        private StatusDefinitionSO Debuff(StatusId id, StatusOrigin origin)
        {
            StatusDefinitionSO definition = CreateAsset<StatusDefinitionSO>();
            definition.statusId = id;
            definition.displayName = id.ToString();
            definition.statusClass = StatusClass.Duration;
            definition.origin = origin;
            definition.defaultDuration = 3;
            definition.isDebuff = true;
            definition.stageEffects = new StatusStageEffect[0];
            return definition;
        }

        private T CreateAsset<T>() where T : ScriptableObject
        {
            T asset = ScriptableObject.CreateInstance<T>();
            _createdAssets.Add(asset);
            return asset;
        }

        private static MoveDefinitionSO LoadMove(string id)
        {
            MoveDefinitionSO move = AssetDatabase.LoadAssetAtPath<MoveDefinitionSO>(
                $"Assets/Data/Combat/Moves/Move_{id}.asset");
            Assert.That(move, Is.Not.Null, $"Missing imported move asset {id}.");
            return move;
        }

        private static ChainlingInstance Chainling(string id, int ap, int speed)
        {
            var chainling = new ChainlingInstance
            {
                instanceId = id,
                speciesId = id,
                displayName = id,
                currentAP = ap,
                baseMaxHP = 100,
                currentHP = 100,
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

        private static MoveInstance Move(
            string id,
            MoveCategory category,
            MoveTargeting targeting,
            int apCost)
        {
            return new MoveInstance
            {
                instanceId = id,
                definitionId = id,
                displayName = id,
                category = category,
                targeting = targeting,
                apCost = apCost,
                baseAccuracy = 100,
                hitCount = 1,
                hitCountMax = 1,
                rarity = RarityTier.Common,
            };
        }

        private sealed class ObservingPassAi : ICombatAI
        {
            private readonly ChainlingInstance _observed;

            public ObservingPassAi(ChainlingInstance observed)
            {
                _observed = observed;
            }

            public string PersonalityName => "ObservingPass";
            public int ObservedApAtSelection { get; private set; } = -1;

            public List<CombatAction> GenerateActions(CombatState state, int teamIndex, CombatRng rng)
            {
                ObservedApAtSelection = _observed.currentAP;
                TeamState team = state.GetTeam(teamIndex);
                var actions = new List<CombatAction>();
                for (int i = 0; i < team.activeIndices.Count; i++)
                    actions.Add(CombatAction.Pass(teamIndex));
                return actions;
            }
        }
    }
}
