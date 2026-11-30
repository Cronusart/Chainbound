using System.Collections.Generic;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace Chainbound.Combat.Tests
{
    public sealed class CombatIssuesMasterV3Wp7Tests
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
        public void UtilityAi_DoesNotRecastTaxOnAlreadyTaxedFoes()
        {
            CombatAction clean = PickRiskMarkerLine(taxFoes: false);
            Assert.That(clean.moveIndex, Is.EqualTo(0), "Risk Marker blanks both foes' 2 AP jabs on a clean board.");

            CombatAction taxed = PickRiskMarkerLine(taxFoes: true);
            Assert.That(taxed.actionType, Is.EqualTo(CombatActionType.UseMove));
            Assert.That(taxed.moveIndex, Is.EqualTo(1), "Both foes are already Taxed, so the Tax adds 0 and the jab wins.");
        }

        [Test]
        public void UtilityAi_TransactionTaxScoresTheHitItBlanks()
        {
            Assert.That(PickTransactionTaxLine(foeAp: 2).moveIndex, Is.EqualTo(0),
                "Faster drain takes the foe below its only 2 AP attack.");
            Assert.That(PickTransactionTaxLine(foeAp: 0).moveIndex, Is.EqualTo(1),
                "An empty bar loses nothing, so the drain is worth 0.");
            Assert.That(PickTransactionTaxLine(foeAp: 6).moveIndex, Is.EqualTo(1),
                "At 6 AP the foe keeps its hit; 1 AP of carry does not beat a hit.");
        }

        [Test]
        public void UtilityAi_ScoresApRouterByTheHitItUnlocks()
        {
            CombatAction unlock = PickRouterLine(recipientAp: 2);
            Assert.That(unlock.moveIndex, Is.EqualTo(0), "2 + 2 AP makes the recipient's 4 AP heavy affordable.");
            Assert.That(unlock.targetTeamIndex, Is.EqualTo(0));
            Assert.That(unlock.targetSlotIndex, Is.EqualTo(1), "The gift goes to the partner.");

            CombatAction nothingNew = PickRouterLine(recipientAp: 4);
            Assert.That(nothingNew.moveIndex, Is.EqualTo(1), "The heavy is already affordable, so the gift unlocks nothing.");
        }

        [Test]
        public void AggressiveAi_StillNeverBanks()
        {
            CombatResolver resolver = CreateResolver(7);
            ChainlingInstance wild = Chainling("wild", 0, 30);
            wild.moves.Add(Attack("jab", 2, 18));
            wild.moves.Add(Attack("heavy", 4, 60));
            ChainlingInstance foe = Chainling("foe", 0, 10);
            foe.baseMaxHP = foe.currentHP = 2000;
            foe.SyncDisplayVitals();
            foe.moves.Add(Attack("foe_jab", 2, 5));
            CombatState state = resolver.InitializeBattle(Team(0, wild), Team(1, foe));
            var ai = new AggressiveAI();
            var rng = new CombatRng(11);

            int moves = 0;
            for (int turn = 1; turn <= 8 && state.isActive; turn++)
            {
                resolver.BeginTurn(state);
                List<CombatAction> mine = ai.GenerateActions(state, 0, rng);
                Assert.That(mine[0].actionType, Is.EqualTo(CombatActionType.UseMove),
                    $"Turn {turn}: at {wild.currentAP} AP the wild CPU spends instead of banking for the heavy (D-29).");
                moves++;
                var theirs = new List<CombatAction> { CombatAction.Pass(1) };
                foreach (CombatResolver.CombatActionStep step in resolver.BuildActionQueueForCurrentTurn(state, mine, theirs))
                    resolver.ExecuteActionStep(state, step);
                resolver.EndTurn(state);
            }
            Assert.That(moves, Is.EqualTo(8));
        }

        private CombatAction PickRiskMarkerLine(bool taxFoes)
        {
            CombatResolver resolver = CreateResolver(1234);
            ChainlingInstance caster = Chainling("caster", 0, 40);
            caster.moves.Add(CombatFactory.CreateMove(LoadMove("risk_marker")));
            caster.moves.Add(Attack("jab", 2, 18));
            ChainlingInstance partner = Chainling("partner", 0, 30);
            partner.moves.Add(Attack("partner_jab", 2, 18));
            ChainlingInstance foeA = Chainling("foe_a", 0, 10);
            foeA.moves.Add(Attack("foe_a_jab", 2, 18));
            ChainlingInstance foeB = Chainling("foe_b", 0, 10);
            foeB.moves.Add(Attack("foe_b_jab", 2, 18));
            CombatState state = resolver.InitializeBattle(Team(0, caster, partner), Team(1, foeA, foeB));
            caster.currentAP = 3;
            partner.currentAP = 2;
            foeA.currentAP = 2;
            foeB.currentAP = 2;
            if (taxFoes)
            {
                foeA.GrantNextMoveApSurcharge(1, state.currentTurn);
                foeB.GrantNextMoveApSurcharge(1, state.currentTurn);
            }
            return new UtilityStatusAI().GenerateActions(state, 0, new CombatRng(3))[0];
        }

        private CombatAction PickTransactionTaxLine(int foeAp)
        {
            CombatResolver resolver = CreateResolver(1234);
            ChainlingInstance caster = Chainling("caster", 0, 40);
            caster.moves.Add(CombatFactory.CreateMove(LoadMove("transaction_tax")));
            caster.moves.Add(Attack("jab", 2, 18));
            ChainlingInstance foe = Chainling("foe", 0, 10);
            foe.moves.Add(Attack("foe_hit", 2, 30));
            CombatState state = resolver.InitializeBattle(Team(0, caster), Team(1, foe));
            caster.currentAP = 2;
            foe.currentAP = foeAp;
            return new UtilityStatusAI().GenerateActions(state, 0, new CombatRng(3))[0];
        }

        private CombatAction PickRouterLine(int recipientAp)
        {
            CombatResolver resolver = CreateResolver(1234);
            ChainlingInstance giver = Chainling("giver", 0, 40);
            giver.moves.Add(CombatFactory.CreateMove(LoadMove("ap_router")));
            giver.moves.Add(Attack("jab", 2, 18));
            ChainlingInstance recipient = Chainling("recipient", 0, 20);
            recipient.moves.Add(Attack("heavy", 4, 44));
            recipient.moves.Add(Attack("recipient_jab", 2, 18));
            ChainlingInstance foeA = Chainling("foe_a", 0, 10);
            foeA.moves.Add(Attack("foe_a_jab", 2, 18));
            ChainlingInstance foeB = Chainling("foe_b", 0, 10);
            foeB.moves.Add(Attack("foe_b_jab", 2, 18));
            CombatState state = resolver.InitializeBattle(Team(0, giver, recipient), Team(1, foeA, foeB));
            giver.currentAP = 2;
            recipient.currentAP = recipientAp;
            return new UtilityStatusAI().GenerateActions(state, 0, new CombatRng(3))[0];
        }

        private CombatResolver CreateResolver(int seed)
        {
            TypeChemistryMatrixSO matrix = CreateAsset<TypeChemistryMatrixSO>();
            StatusCatalogSO catalog = AssetDatabase.LoadAssetAtPath<StatusCatalogSO>(StatusCatalogPath);
            Assert.That(catalog, Is.Not.Null, "Missing status catalog.");
            return new CombatResolver(matrix, catalog, seed, true);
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

        private static MoveInstance Attack(string id, int apCost, int power)
        {
            return new MoveInstance
            {
                instanceId = id,
                definitionId = id,
                displayName = id,
                category = MoveCategory.DamagingMelee,
                targeting = MoveTargeting.SingleEnemy,
                apCost = apCost,
                basePower = power,
                baseAccuracy = 100,
                hitCount = 1,
                hitCountMax = 1,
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
