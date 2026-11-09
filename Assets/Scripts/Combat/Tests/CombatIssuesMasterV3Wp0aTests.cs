using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace Chainbound.Combat.Tests
{
    public class CombatIssuesMasterV3Wp0aTests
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
        public void DrainedCatalogRow_MatchesRegenCutRuntime()
        {
            StatusDefinitionSO drained = LoadStatus("Drained");

            Assert.That(drained.defaultDuration, Is.EqualTo(1));
            Assert.That(drained.effectSummary, Is.EqualTo("Next turn AP regen is reduced by 1."));
            Assert.That(drained.hasEndOfTurnAP, Is.False);
            Assert.That(drained.endOfTurnAPChange, Is.Zero);
            Assert.That(StatusClock.IsTurnStartRegenCut(StatusId.Drained), Is.True);

            var catalog = CreateAsset<StatusCatalogSO>();
            catalog.definitions.Add(drained);
            catalog.BuildLookup();
            var processor = new StatusProcessor(catalog, new CombatEventLog(11));
            var chainling = CreateChainling("drained", 0, 10);
            chainling.statuses.Add(new StatusInstance(
                StatusId.Drained, StatusClass.Duration, StatusOrigin.ChemistryOnly, 1, "test"));

            Assert.That(processor.ResolveTurnStartRegenCut(chainling),
                Is.EqualTo(CombatConstants.SIGNATURE_DRAINED_REGEN_CUT));
        }

        [Test]
        public void MoveCards_MatchRechargeBehavior()
        {
            MoveDefinitionSO systemReset = LoadMove("system_reset");
            MoveDefinitionSO grindTax = LoadMove("grind_tax");

            Assert.That(systemReset.rechargeTurns, Is.EqualTo(2));
            StringAssert.Contains("1-turn recharge", systemReset.description);
            Assert.That(grindTax.rechargeTurns, Is.EqualTo(2));
            StringAssert.Contains("1-turn recharge", grindTax.description);
        }

        [Test]
        public void PassiveStageRaise_RespectsCipherLock()
        {
            var resolver = CreateResolver();
            var holder = CreateChainling("holder", 0, 20);
            var foe = CreateChainling("foe", 0, 10);
            var passive = CreateMove(
                "cipher_checked_passive", MoveCategory.Passive, MoveTargeting.Self, 0, 0, 0);
            passive.triggerCondition = PassiveTriggerCondition.TurnStart;
            passive.stageChanges.Add(new MoveStageChange
            {
                stat = CoreStat.MeleeAtk,
                stages = 1,
                chance = 1f,
                targetsSelf = true,
            });
            holder.moves.Add(passive);
            holder.statuses.Add(new StatusInstance(
                StatusId.CipherLocked, StatusClass.Duration, StatusOrigin.General, 2, "test"));

            CombatState state = resolver.InitializeBattle(
                CreateTeam(0, holder),
                CreateTeam(1, foe));
            resolver.BeginTurn(state);

            Assert.That(holder.GetStage(CoreStat.MeleeAtk), Is.Zero);
            Assert.That(resolver.Log.Events.Any(e => e.eventType == CombatEventType.BuffBlocked), Is.True);
        }

        [Test]
        public void AutomatedPressure_DrainsFoeNotSelf()
        {
            var resolver = CreateResolver();
            var source = CreateChainling("source", 0, 30);
            var foeA = CreateChainling("foe_a", 0, 20);
            var foeB = CreateChainling("foe_b", 0, 10);
            source.moves.Add(CreateMove(
                "automated_pressure", MoveCategory.StatusUtility, MoveTargeting.RandomEnemy, 0, 0, 0,
                new UtilityEffectPayload
                {
                    effectType = UtilityEffectType.DrainAP,
                    apGain = 1,
                    targetOverride = MoveTargeting.RandomEnemy,
                    chance = 1f,
                }));

            CombatState state = resolver.InitializeBattle(
                CreateTeam(0, source),
                CreateTeam(1, foeA, foeB));
            resolver.ExecuteTurn(
                state,
                CombatAction.UseMove(0, 0, 1, 0),
                CombatAction.Pass(1));

            Assert.That(source.currentAP, Is.EqualTo(2), "RandomEnemy drain must never resolve back to its source.");
            Assert.That(foeA.currentAP + foeB.currentAP, Is.EqualTo(3));
        }

        [Test]
        public void MasterV2ResidualBugs_AllGreen()
        {
            MoveDefinitionSO bugPayoff = LoadMove("bug_payoff");
            Assert.That(bugPayoff.resolveProfile.conditionalDamage.multiplier, Is.EqualTo(1.5f));
            Assert.That(bugPayoff.resolveProfile.conditionalDamage.conditions.Any(c =>
                c.conditionType == MoveResolveConditionType.DebuffCountAtLeast && c.threshold == 2f), Is.True);

            MoveDefinitionSO yieldSpike = LoadMove("yield_spike");
            Assert.That(yieldSpike.statusEffects.Any(s => s.statusId == StatusId.HODLed && s.duration == 3), Is.True);
            Assert.That(LoadStatus("HODLed").effectSummary, Is.EqualTo("Melee Def +1 at each end step (max +2)"));

            MoveDefinitionSO majority = LoadMove("majority_pressure");
            Assert.That(majority.description, Is.EqualTo("Foes get Speed -1 for two turns."));
            Assert.That(LoadStatus("FiftyOnePercentAttacked").effectSummary,
                Is.EqualTo("Speed -1 for two turns"));

            Assert.That(LoadMove("crash_routine").tags, Does.Not.Contain("DMG"));

            MoveDefinitionSO resistance = LoadMove("status_resistance");
            StringAssert.Contains("50% chance", resistance.description);
            Assert.That(resistance.utilityEffects.Any(e =>
                e.effectType == UtilityEffectType.Cleanse && e.chance == 0.5f), Is.True);

            MoveDefinitionSO precision = LoadMove("precision_focus");
            Assert.That(precision.triggerCondition, Is.EqualTo(PassiveTriggerCondition.OnMiss));
            Assert.That(precision.utilityEffects.Any(e =>
                e.effectType == UtilityEffectType.RefundAP && e.apGain == 1 && e.chance == 0.75f), Is.True);

            Assert.That(LoadMove("reactive_ping").triggerCondition,
                Is.EqualTo(PassiveTriggerCondition.OnDodge));
            Assert.That(LoadMove("firewall_passive").displayName, Is.EqualTo("Cipher Screen"));
            StringAssert.Contains("minimum 1", LoadMove("streamlined_flow").description);

            MoveDefinitionSO onCrit = LoadMove("on_crit_bonus");
            Assert.That(onCrit.triggerCondition, Is.EqualTo(PassiveTriggerCondition.OnCrit));
            Assert.That(onCrit.utilityEffects.Any(e =>
                e.effectType == UtilityEffectType.GainAP && e.apGain == 1), Is.True);
        }

        [Test]
        public void AiEstimateDamage_RespectsDefenseAndStatOverride()
        {
            var attacker = CreateChainling("attacker", 0, 20);
            var softerTarget = CreateChainling("soft", 0, 10);
            var harderTarget = CreateChainling("hard", 0, 10);
            attacker.baseMeleeAtk = 20;
            attacker.baseMeleeDef = 80;
            softerTarget.baseMeleeDef = 40;
            harderTarget.baseMeleeDef = 80;

            MoveInstance bulwark = CreateMove(
                "bulwark_blow", MoveCategory.DamagingMelee, MoveTargeting.SingleEnemy, 3, 50, 100);
            bulwark.resolveProfile.damage.overrideAttackStat = true;
            bulwark.resolveProfile.damage.attackStatOverride = CoreStat.MeleeDef;

            Assert.That(AIHelpers.EstimateDamage(attacker, softerTarget, bulwark), Is.EqualTo(100f).Within(0.001f));
            Assert.That(AIHelpers.EstimateDamage(attacker, harderTarget, bulwark), Is.EqualTo(50f).Within(0.001f));
        }

        private CombatResolver CreateResolver()
        {
            var matrix = CreateAsset<TypeChemistryMatrixSO>();
            var catalog = CreateAsset<StatusCatalogSO>();
            catalog.BuildLookup();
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

        private static StatusDefinitionSO LoadStatus(string id)
        {
            StatusDefinitionSO status = AssetDatabase.LoadAssetAtPath<StatusDefinitionSO>(
                $"Assets/Data/Combat/StatusDef/StatusDef_{id}.asset");
            Assert.That(status, Is.Not.Null, $"Missing imported status asset {id}.");
            return status;
        }

        private static ChainlingInstance CreateChainling(string id, int ap, int speed)
        {
            var chainling = new ChainlingInstance
            {
                instanceId = id,
                speciesId = id,
                displayName = id,
                stars = 1,
                currentAP = ap,
                baseMaxHP = 100,
                currentHP = 100,
                baseMeleeAtk = 50,
                baseMeleeDef = 50,
                baseRangedAtk = 50,
                baseRangedDef = 50,
                baseSpeed = speed,
                maxSlots = 4,
                isAlive = true,
            };
            chainling.SyncDisplayVitals();
            return chainling;
        }

        private static TeamState CreateTeam(int teamIndex, params ChainlingInstance[] chainlings)
        {
            var team = new TeamState(teamIndex, $"Team {teamIndex}");
            team.chainlings.AddRange(chainlings);
            return team;
        }

        private static MoveInstance CreateMove(
            string id,
            MoveCategory category,
            MoveTargeting targeting,
            int apCost,
            int power,
            int accuracy,
            params UtilityEffectPayload[] utilityEffects)
        {
            var move = new MoveInstance
            {
                instanceId = id,
                definitionId = id,
                displayName = id,
                category = category,
                targeting = targeting,
                contactType = category == MoveCategory.DamagingMelee ? ContactType.Contact : ContactType.None,
                basePower = power,
                apCost = apCost,
                baseAccuracy = accuracy,
                hitCount = 1,
                hitCountMax = 1,
                rarity = RarityTier.Common,
            };

            if (utilityEffects != null)
                move.utilityEffects.AddRange(utilityEffects);

            return move;
        }
    }
}
