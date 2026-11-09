using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace Chainbound.Combat.Tests
{
    public sealed class CombatIssuesMasterV3Wp4Tests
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
        public void CryoRay_SpeedDropIsCertain()
        {
            MoveDefinitionSO definition = LoadMove("cryo_ray");
            Assert.That(definition.stageChanges.Any(s => s.stat == CoreStat.Speed && s.stages == -2 && s.chance >= 1f && !s.targetsSelf),
                Is.True, "Speed -2 on the target at 100%.");
            Assert.That(definition.power, Is.EqualTo(80));
            Assert.That(definition.apCost, Is.EqualTo(3));

            int landed = 0;
            for (int seed = 1; seed <= 30; seed++)
            {
                RunOneHit("cryo_ray", seed, userAp: 1, out ChainlingInstance user, out ChainlingInstance foe);
                bool hit = foe.currentHP < foe.EffectiveMaxHP;
                Assert.That(foe.GetStage(CoreStat.Speed), Is.EqualTo(hit ? -2 : 0), $"seed {seed}");
                if (hit)
                    landed++;
            }
            Assert.That(landed, Is.GreaterThanOrEqualTo(20), "Enough landed hits to show the drop never misses on a hit.");
        }

        [Test]
        public void DeepDig_GrantsSelfDefenseOnUse()
        {
            MoveDefinitionSO definition = LoadMove("deep_dig");
            Assert.That(definition.power, Is.EqualTo(72), "D-18: no power raise.");
            Assert.That(definition.apCost, Is.EqualTo(4));
            Assert.That(definition.stageChanges.Any(s => s.stat == CoreStat.MeleeDef && s.stages == 1 && s.chance >= 1f && s.targetsSelf),
                Is.True);

            int landed = 0;
            for (int seed = 1; seed <= 30; seed++)
            {
                RunOneHit("deep_dig", seed, userAp: 2, out ChainlingInstance user, out ChainlingInstance foe);
                bool hit = foe.currentHP < foe.EffectiveMaxHP;
                Assert.That(user.GetStage(CoreStat.MeleeDef), Is.EqualTo(hit ? 1 : 0), $"seed {seed}");
                Assert.That(foe.GetStage(CoreStat.MeleeDef), Is.Zero, "The rider goes on the user, not the target.");
                if (hit)
                    landed++;
            }
            Assert.That(landed, Is.GreaterThanOrEqualTo(20));
        }

        [Test]
        public void BulwarkBlow_Unchanged_ThreeApPowerFifty()
        {
            MoveDefinitionSO definition = LoadMove("bulwark_blow");
            Assert.That(definition.apCost, Is.EqualTo(3));
            Assert.That(definition.power, Is.EqualTo(50));
            Assert.That(definition.rarity, Is.EqualTo(RarityTier.Epic));
        }

        private void RunOneHit(
            string moveId,
            int seed,
            int userAp,
            out ChainlingInstance user,
            out ChainlingInstance foe)
        {
            TypeChemistryMatrixSO matrix = CreateAsset<TypeChemistryMatrixSO>();
            StatusCatalogSO catalog = AssetDatabase.LoadAssetAtPath<StatusCatalogSO>(StatusCatalogPath);
            Assert.That(catalog, Is.Not.Null, "Missing status catalog.");
            var resolver = new CombatResolver(matrix, catalog, seed, true);
            user = Chainling("user", userAp, 30);
            user.moves.Add(CombatFactory.CreateMove(LoadMove(moveId)));
            foe = Chainling("foe", 0, 10);
            CombatState state = resolver.InitializeBattle(Team(0, user), Team(1, foe));
            resolver.ExecuteTurn(state, CombatAction.UseMove(0, 0, 1, 0), CombatAction.Pass(1));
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
