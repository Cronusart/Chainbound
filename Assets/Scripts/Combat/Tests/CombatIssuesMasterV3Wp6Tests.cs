using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace Chainbound.Combat.Tests
{
    public sealed class CombatIssuesMasterV3Wp6Tests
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
        public void LowApSurge_FiresWhenRegenLeavesTwoAp()
        {
            MoveDefinitionSO definition = LoadMove("low_ap_surge");
            Assert.That(definition.resolveProfile.resolveConditions.Any(c =>
                    c.conditionType == MoveResolveConditionType.APAtMost && Mathf.Approximately(c.threshold, 2f)),
                Is.True, "PS-01: the gate is APAtMost:2.");

            ChainlingInstance fromZero = StartTurn("low_ap_surge", apBeforeRegen: 0);
            Assert.That(fromZero.currentAP, Is.EqualTo(2));
            Assert.That(fromZero.GetStage(CoreStat.Speed), Is.EqualTo(1), "0 AP + 2 regen = 2: the gate opens.");

            ChainlingInstance fromOne = StartTurn("low_ap_surge", apBeforeRegen: 1);
            Assert.That(fromOne.currentAP, Is.EqualTo(3));
            Assert.That(fromOne.GetStage(CoreStat.Speed), Is.Zero, "1 AP + 2 regen = 3: the gate stays shut.");
        }

        [Test]
        public void LowApBurst_GainsOneApNotThreeSpeed()
        {
            MoveDefinitionSO definition = LoadMove("low_ap_burst");
            Assert.That(definition.utilityEffects.Any(e => e.effectType == UtilityEffectType.GainAP), Is.True);
            Assert.That(definition.utilityEffects.Any(e => e.effectType == UtilityEffectType.ChangeStage), Is.False,
                "D-28: the Speed +3 payload is gone.");

            Assert.That(definition.resolveProfile.resolveConditions.Any(c =>
                    c.conditionType == MoveResolveConditionType.APAtMost && Mathf.Approximately(c.threshold, 1f)),
                Is.True, "Requested 2026-11-04: the gate is APAtMost:1, so only a cut regen opens it.");

            ChainlingInstance fromZero = StartTurn("low_ap_burst", apBeforeRegen: 0);
            Assert.That(fromZero.currentAP, Is.EqualTo(2), "0 AP + 2 regen = 2: no burst on a normal turn.");
            Assert.That(fromZero.GetStage(CoreStat.Speed), Is.Zero);

            ChainlingInstance drained = StartTurn("low_ap_burst", apBeforeRegen: 0, drained: true);
            Assert.That(drained.currentAP, Is.EqualTo(2), "0 AP + 1 Drained regen = 1: the burst gives the point back.");

            ChainlingInstance drainedFromOne = StartTurn("low_ap_burst", apBeforeRegen: 1, drained: true);
            Assert.That(drainedFromOne.currentAP, Is.EqualTo(2), "1 AP + 1 Drained regen = 2: no burst.");
        }

        private ChainlingInstance StartTurn(string passiveId, int apBeforeRegen, bool drained = false)
        {
            TypeChemistryMatrixSO matrix = CreateAsset<TypeChemistryMatrixSO>();
            StatusCatalogSO catalog = AssetDatabase.LoadAssetAtPath<StatusCatalogSO>(StatusCatalogPath);
            Assert.That(catalog, Is.Not.Null, "Missing status catalog.");
            var resolver = new CombatResolver(matrix, catalog, 1234, true);
            ChainlingInstance holder = Chainling("holder", 30);
            holder.moves.Add(CombatFactory.CreateMove(LoadMove(passiveId)));
            CombatState state = resolver.InitializeBattle(Team(0, holder), Team(1, Chainling("foe", 10)));
            holder.currentAP = apBeforeRegen;
            if (drained)
            {
                holder.statuses.Add(new StatusInstance(
                    StatusId.Drained, StatusClass.Duration, StatusOrigin.ChemistryOnly, 1, "test"));
            }
            resolver.BeginTurn(state);
            return holder;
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

        private static ChainlingInstance Chainling(string id, int speed)
        {
            var chainling = new ChainlingInstance
            {
                instanceId = id,
                speciesId = id,
                displayName = id,
                currentAP = 0,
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
