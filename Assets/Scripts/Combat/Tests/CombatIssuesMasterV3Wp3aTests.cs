using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace Chainbound.Combat.Tests
{
    public sealed class CombatIssuesMasterV3Wp3aTests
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
        public void ApRouter_CostsOneGivesTwo()
        {
            MoveDefinitionSO definition = LoadMove("ap_router");
            Assert.That(definition.apCost, Is.EqualTo(1));
            Assert.That(definition.rechargeTurns, Is.EqualTo(2));
            Assert.That(definition.description, Is.EqualTo("Give an ally +2 AP. 1-turn recharge."));
            Assert.That(definition.utilityEffects.Any(e => e.effectType == UtilityEffectType.TransferAP && e.apGain == 2), Is.True);

            CombatResolver resolver = CreateResolver();
            var eligibility = new CombatActionEligibilityService();
            ChainlingInstance giver = Chainling("giver", 0, 40);
            MoveInstance router = CombatFactory.CreateMove(definition);
            giver.moves.Add(router);
            ChainlingInstance recipient = Chainling("recipient", 0, 10);
            recipient.moves.Add(Move("idle", MoveCategory.Support, MoveTargeting.Self, 0));
            CombatState state = resolver.InitializeBattle(
                Team(0, giver, recipient),
                Team(1, Chainling("foe_a", 0, 5), Chainling("foe_b", 0, 5)));

            var castable = new List<bool>();
            for (int turn = 1; turn <= 3; turn++)
            {
                resolver.BeginTurn(state);
                bool canCast = eligibility.EvaluateMoveSelection(giver, router, state).canSelect;
                castable.Add(canCast);
                var team0 = new List<CombatAction>
                {
                    canCast ? CombatAction.UseMove(0, 0, 0, 1) : CombatAction.Pass(0),
                    CombatAction.UseMove(0, 0),
                };
                var team1 = new List<CombatAction> { CombatAction.Pass(1), CombatAction.Pass(1) };
                foreach (CombatResolver.CombatActionStep step in resolver.BuildActionQueueForCurrentTurn(state, team0, team1))
                    resolver.ExecuteActionStep(state, step);
                resolver.EndTurn(state);

                if (turn == 1)
                {
                    Assert.That(giver.currentAP, Is.EqualTo(1), "2 AP, pays 1.");
                    Assert.That(recipient.currentAP, Is.EqualTo(4), "2 AP, receives 2.");
                }
            }

            CollectionAssert.AreEqual(new[] { true, false, true }, castable,
                "Recharge 2 blocks the router for exactly one full turn.");
        }

        [Test]
        public void ApRouter_ProjectedGiftMatchesExecutedGift()
        {
            CombatResolver resolver = CreateResolver();
            var eligibility = new CombatActionEligibilityService();
            ChainlingInstance giver = Chainling("giver", 0, 40);
            giver.moves.Add(CombatFactory.CreateMove(LoadMove("ap_router")));
            ChainlingInstance recipient = Chainling("recipient", 0, 10);
            MoveInstance heavy = Move("heavy", MoveCategory.DamagingMelee, MoveTargeting.SingleEnemy, 4);
            heavy.basePower = 30;
            heavy.resolveProfile.accuracy.forceHit = true;
            recipient.moves.Add(heavy);
            ChainlingInstance foe = Chainling("foe", 0, 5);
            CombatState state = resolver.InitializeBattle(
                Team(0, giver, recipient),
                Team(1, foe, Chainling("idle", 0, 4)));

            resolver.BeginTurn(state);
            var queued = new Dictionary<int, CombatAction> { { 0, CombatAction.UseMove(0, 0, 0, 1) } };
            int gift = eligibility.ResolveCommittedFasterGiftAp(state.team0, recipient, 1, queued);
            Assert.That(gift, Is.EqualTo(2), "The menu projects the authored gift, not the 1 AP paid.");
            Assert.That(eligibility.EvaluateMoveSelection(recipient, heavy, state).canSelect, Is.False);
            Assert.That(eligibility.EvaluateMoveSelection(recipient, heavy, state, extraAvailableAp: gift).canSelect, Is.True);

            var team0 = new List<CombatAction> { queued[0], CombatAction.UseMove(0, 0, 1, 0) };
            var team1 = new List<CombatAction> { CombatAction.Pass(1), CombatAction.Pass(1) };
            foreach (CombatResolver.CombatActionStep step in resolver.BuildActionQueueForCurrentTurn(state, team0, team1))
                resolver.ExecuteActionStep(state, step);
            resolver.EndTurn(state);

            Assert.That(resolver.Log.Events.Any(e => e.eventType == CombatEventType.ActionFailed), Is.False,
                "The 4 AP move picked on the projected gift resolves.");
            Assert.That(foe.currentHP, Is.LessThan(foe.EffectiveMaxHP));
            Assert.That(recipient.currentAP, Is.EqualTo(0));
        }

        [Test]
        public void ApRouter_ProjectionRefusesAGiftTheGiverCannotPay()
        {
            var eligibility = new CombatActionEligibilityService();
            ChainlingInstance giver = Chainling("giver", 0, 40);
            giver.moves.Add(CombatFactory.CreateMove(LoadMove("ap_router")));
            ChainlingInstance recipient = Chainling("recipient", 2, 10);
            TeamState team = Team(0, giver, recipient);
            team.activeIndices.Add(0);
            team.activeIndices.Add(1);
            var queued = new Dictionary<int, CombatAction> { { 0, CombatAction.UseMove(0, 0, 0, 1) } };

            Assert.That(eligibility.ResolveCommittedFasterGiftAp(team, recipient, 1, queued), Is.EqualTo(0));
            giver.currentAP = 1;
            Assert.That(eligibility.ResolveCommittedFasterGiftAp(team, recipient, 1, queued), Is.EqualTo(2));
        }

        [Test]
        public void ApDonation_StillGivesItsPaidCost()
        {
            MoveInstance donation = Move("ap_donation", MoveCategory.Support, MoveTargeting.SingleAlly, 2);
            Assert.That(CombatActionEligibilityService.ResolveGiftAmount(donation, 2), Is.EqualTo(2));
            Assert.That(CombatActionEligibilityService.ResolveGiftAmount(
                CombatFactory.CreateMove(LoadMove("ap_router")), 1), Is.EqualTo(2));
        }

        private CombatResolver CreateResolver()
        {
            TypeChemistryMatrixSO matrix = CreateAsset<TypeChemistryMatrixSO>();
            StatusCatalogSO catalog = AssetDatabase.LoadAssetAtPath<StatusCatalogSO>(StatusCatalogPath);
            Assert.That(catalog, Is.Not.Null, "Missing status catalog.");
            return new CombatResolver(matrix, catalog, 1234, true);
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
    }
}
