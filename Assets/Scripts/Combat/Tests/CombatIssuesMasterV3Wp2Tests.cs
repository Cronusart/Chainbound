using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace Chainbound.Combat.Tests
{
    public sealed class CombatIssuesMasterV3Wp2Tests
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
        public void FeeCollector_DrainsHighestApFoeAtTurnStart_BeforeSelection()
        {
            // Slot 0 is faster, but slot 1 holds the most AP.
            RunFeeCollectorTurnStart(holderAp: 1, firstAp: 1, firstSpeed: 40, secondAp: 3, secondSpeed: 10,
                out int firstAp, out int secondAp);
            Assert.That(firstAp, Is.EqualTo(3));
            Assert.That(secondAp, Is.EqualTo(4));

            // D-04 Turn 1 tie: holder and both foes at 2 AP, so the gate blocks the drain.
            RunFeeCollectorTurnStart(holderAp: 0, firstAp: 0, firstSpeed: 40, secondAp: 0, secondSpeed: 10,
                out firstAp, out secondAp);
            Assert.That(firstAp, Is.EqualTo(2));
            Assert.That(secondAp, Is.EqualTo(2));

            // Two foes tied at the highest AP and above the holder: the faster one is drained.
            RunFeeCollectorTurnStart(holderAp: 0, firstAp: 2, firstSpeed: 10, secondAp: 2, secondSpeed: 40,
                out firstAp, out secondAp);
            Assert.That(firstAp, Is.EqualTo(4));
            Assert.That(secondAp, Is.EqualTo(3));

            // The highest-AP foe is not above the holder: no drain, even though another foe trails.
            RunFeeCollectorTurnStart(holderAp: 3, firstAp: 0, firstSpeed: 40, secondAp: 3, secondSpeed: 10,
                out firstAp, out secondAp);
            Assert.That(firstAp, Is.EqualTo(2));
            Assert.That(secondAp, Is.EqualTo(5));
        }

        [Test]
        public void AutomatedPressure_DrainsFirstFoeToTargetHolder()
        {
            // Single-target: the faster foe targets first and pays 2 before losing 1.
            {
                CombatResolver resolver = CreateResolver();
                ChainlingInstance holder = Holder("holder", "automated_pressure");
                ChainlingInstance fast = Chainling("fast", 1, 40);
                ChainlingInstance slow = Chainling("slow", 1, 20);
                fast.moves.Add(Attack("fast_jab", 2, 10, MoveTargeting.SingleEnemy));
                slow.moves.Add(Attack("slow_jab", 2, 10, MoveTargeting.SingleEnemy));
                CombatState state = resolver.InitializeBattle(
                    Team(0, holder, Chainling("partner", 0, 4)),
                    Team(1, fast, slow));

                resolver.ExecuteTurn2v2(
                    state,
                    new List<CombatAction> { CombatAction.Pass(0), CombatAction.Pass(0) },
                    new List<CombatAction> { CombatAction.UseMove(1, 0, 0, 0), CombatAction.UseMove(1, 0, 0, 0) });

                Assert.That(fast.currentAP, Is.EqualTo(0), "First targeting foe: 3 AP, pays 2, loses 1.");
                Assert.That(slow.currentAP, Is.EqualTo(1), "Second targeting foe: 3 AP, pays 2, loses nothing.");
                Assert.That(DrainLogs(resolver, "Automated Pressure"), Is.EqualTo(1));
                Assert.That(resolver.Log.Events.Any(e => e.eventType == CombatEventType.ActionFailed), Is.False);
            }

            // Multi-target counts: a faster AoE reaches the holder first; the slower single-target foe loses nothing.
            {
                CombatResolver resolver = CreateResolver();
                ChainlingInstance holder = Holder("holder", "automated_pressure");
                ChainlingInstance fast = Chainling("fast", 1, 40);
                ChainlingInstance slow = Chainling("slow", 1, 20);
                fast.moves.Add(Attack("fast_wave", 2, 10, MoveTargeting.AllEnemies));
                slow.moves.Add(Attack("slow_jab", 2, 10, MoveTargeting.SingleEnemy));
                CombatState state = resolver.InitializeBattle(
                    Team(0, holder, Chainling("partner", 0, 4)),
                    Team(1, fast, slow));

                resolver.ExecuteTurn2v2(
                    state,
                    new List<CombatAction> { CombatAction.Pass(0), CombatAction.Pass(0) },
                    new List<CombatAction> { CombatAction.UseMove(1, 0), CombatAction.UseMove(1, 0, 0, 0) });

                Assert.That(fast.currentAP, Is.EqualTo(0), "3 AP, pays 2, loses 1.");
                Assert.That(slow.currentAP, Is.EqualTo(1), "3 AP, pays 2, not drained.");
            }
        }

        [Test]
        public void AutomatedPressure_AuthoredRow_DrainsTargetingFoeNotHolder()
        {
            MoveDefinitionSO definition = LoadMove("automated_pressure");
            Assert.That(definition.triggerCondition, Is.EqualTo(PassiveTriggerCondition.OnTargeted));
            Assert.That(definition.utilityEffects.Any(e => e.effectType == UtilityEffectType.RandomStageChange), Is.False);

            CombatResolver resolver = CreateResolver();
            ChainlingInstance holder = Holder("holder", "automated_pressure");
            ChainlingInstance foe = Chainling("foe", 1, 30);
            foe.moves.Add(Attack("jab", 1, 10, MoveTargeting.SingleEnemy));
            CombatState state = resolver.InitializeBattle(Team(0, holder), Team(1, foe));

            resolver.ExecuteTurn(state, CombatAction.Pass(0), CombatAction.UseMove(1, 0, 0, 0));

            Assert.That(holder.currentAP, Is.EqualTo(2), "Holder keeps its regen.");
            Assert.That(foe.currentAP, Is.EqualTo(1), "Foe: 3 AP, pays 1, loses 1.");
        }

        [Test]
        public void OnTargeted_FiresOncePerActionPerTargetedHolder()
        {
            // Single target.
            {
                CombatResolver resolver = CreateResolver();
                ChainlingInstance holder = ProbeHolder("holder", out MoveInstance probe);
                ChainlingInstance foe = Chainling("foe", 2, 30);
                foe.moves.Add(Attack("jab", 2, 10, MoveTargeting.SingleEnemy));
                CombatState state = resolver.InitializeBattle(Team(0, holder), Team(1, foe));
                resolver.ExecuteTurn(state, CombatAction.Pass(0), CombatAction.UseMove(1, 0, 0, 0));
                Assert.That(ProbeFires(resolver, holder, probe), Is.EqualTo(1));
                Assert.That(holder.targetedCountThisTurn, Is.EqualTo(1));
            }

            // Two-target AoE: both holders fire once.
            {
                CombatResolver resolver = CreateResolver();
                ChainlingInstance left = ProbeHolder("left", out MoveInstance leftProbe);
                ChainlingInstance right = ProbeHolder("right", out MoveInstance rightProbe);
                ChainlingInstance foe = Chainling("foe", 2, 30);
                foe.moves.Add(Attack("wave", 2, 10, MoveTargeting.AllEnemies));
                CombatState state = resolver.InitializeBattle(Team(0, left, right), Team(1, foe, Chainling("idle", 0, 1)));
                resolver.ExecuteTurn2v2(
                    state,
                    new List<CombatAction> { CombatAction.Pass(0), CombatAction.Pass(0) },
                    new List<CombatAction> { CombatAction.UseMove(1, 0), CombatAction.Pass(1) });
                Assert.That(ProbeFires(resolver, left, leftProbe), Is.EqualTo(1));
                Assert.That(ProbeFires(resolver, right, rightProbe), Is.EqualTo(1));
            }

            // A 3-hit move fires once, not per hit.
            {
                CombatResolver resolver = CreateResolver();
                ChainlingInstance holder = ProbeHolder("holder", out MoveInstance probe);
                ChainlingInstance foe = Chainling("foe", 2, 30);
                MoveInstance triple = Attack("triple", 2, 5, MoveTargeting.SingleEnemy);
                triple.hitCount = 3;
                triple.hitCountMax = 3;
                foe.moves.Add(triple);
                CombatState state = resolver.InitializeBattle(Team(0, holder), Team(1, foe));
                resolver.ExecuteTurn(state, CombatAction.Pass(0), CombatAction.UseMove(1, 0, 0, 0));
                Assert.That(resolver.Log.Events.Count(e => e.eventType == CombatEventType.MultiHitStart), Is.EqualTo(1));
                Assert.That(ProbeFires(resolver, holder, probe), Is.EqualTo(1));
            }
        }

        [Test]
        public void OnTargeted_FiresAfterCostBeforeAccuracy()
        {
            // A miss still fires it, and the drain lands after the full cost was paid.
            {
                CombatResolver resolver = CreateResolver();
                ChainlingInstance holder = Holder("holder", "automated_pressure");
                ChainlingInstance foe = Chainling("foe", 1, 30);
                MoveInstance whiff = Attack("whiff", 2, 10, MoveTargeting.SingleEnemy);
                whiff.resolveProfile.accuracy.forceMiss = true;
                foe.moves.Add(whiff);
                CombatState state = resolver.InitializeBattle(Team(0, holder), Team(1, foe));
                resolver.ExecuteTurn(state, CombatAction.Pass(0), CombatAction.UseMove(1, 0, 0, 0));
                Assert.That(holder.currentHP, Is.EqualTo(holder.EffectiveMaxHP));
                Assert.That(foe.currentAP, Is.EqualTo(0), "3 AP, pays 2, loses 1 on a miss.");
            }

            // A wall-blocked hit still fires it.
            {
                CombatResolver resolver = CreateResolver();
                ChainlingInstance holder = Holder("holder", "automated_pressure");
                holder.AddBarrier(BarrierType.SingleHit, hitsRemaining: 1, damageThreshold: 0, turnsRemaining: 3, sourceTag: "barrier_wall");
                ChainlingInstance foe = Chainling("foe", 1, 30);
                foe.moves.Add(Attack("jab", 2, 10, MoveTargeting.SingleEnemy));
                CombatState state = resolver.InitializeBattle(Team(0, holder), Team(1, foe));
                resolver.ExecuteTurn(state, CombatAction.Pass(0), CombatAction.UseMove(1, 0, 0, 0));
                Assert.That(holder.currentHP, Is.EqualTo(holder.EffectiveMaxHP), "The wall absorbed the hit.");
                Assert.That(foe.currentAP, Is.EqualTo(0), "3 AP, pays 2, loses 1 on a blocked hit.");
            }

            // The consumer cannot fizzle the triggering move: exact AP, drained to 0, the hit still lands.
            {
                CombatResolver resolver = CreateResolver();
                ChainlingInstance holder = Holder("holder", "automated_pressure");
                ChainlingInstance foe = Chainling("foe", 0, 30);
                foe.moves.Add(Attack("jab", 2, 10, MoveTargeting.SingleEnemy));
                CombatState state = resolver.InitializeBattle(Team(0, holder), Team(1, foe));
                resolver.ExecuteTurn(state, CombatAction.Pass(0), CombatAction.UseMove(1, 0, 0, 0));
                Assert.That(holder.currentHP, Is.LessThan(holder.EffectiveMaxHP));
                Assert.That(foe.currentAP, Is.EqualTo(0));
                Assert.That(resolver.Log.Events.Any(e => e.eventType == CombatEventType.ActionFailed), Is.False);
            }
        }

        [Test]
        public void OnTargeted_NotFiredBySelfAllyOrPassiveEffects()
        {
            CombatResolver resolver = CreateResolver();
            ChainlingInstance holder = ProbeHolder("holder", out MoveInstance probe);
            holder.currentAP = 3;
            holder.moves.Add(Move("self_buff", MoveCategory.Support, MoveTargeting.Self, 0));
            ChainlingInstance partner = Chainling("partner", 0, 10);
            partner.moves.Add(Move("ally_buff", MoveCategory.Support, MoveTargeting.SingleAlly, 0));
            ChainlingInstance collector = Chainling("collector", 0, 30);
            collector.moves.Add(Move("fee_collector", MoveCategory.Passive, MoveTargeting.Self, 0));
            ChainlingInstance swapper = Chainling("swapper", 0, 20);
            CombatState state = resolver.InitializeBattle(
                Team(0, holder, partner),
                Team(1, collector, swapper, Chainling("bench", 0, 1)));

            resolver.ExecuteTurn2v2(
                state,
                new List<CombatAction> { CombatAction.UseMove(0, 1), CombatAction.UseMove(0, 0, 0, 0) },
                new List<CombatAction> { CombatAction.Pass(1), CombatAction.Swap(1, 2) });

            Assert.That(resolver.Log.Events.Any(e =>
                e.eventType == CombatEventType.PassiveTriggered && e.message != null && e.message.Contains("Fee Collector drained")),
                Is.True, "The foe's passive drain ran this turn.");
            Assert.That(ProbeFires(resolver, holder, probe), Is.EqualTo(0));
            Assert.That(holder.targetedCountThisTurn, Is.EqualTo(0));
        }

        [Test]
        public void OnTargeted_NotFiredWhenAttackerKoBeforeResolving()
        {
            CombatResolver resolver = CreateResolver();
            ChainlingInstance holder = ProbeHolder("holder", out MoveInstance probe);
            ChainlingInstance striker = Chainling("striker", 2, 50);
            MoveInstance finisher = Attack("finisher", 2, 200, MoveTargeting.SingleEnemy);
            finisher.resolveProfile.accuracy.forceHit = true;
            striker.moves.Add(finisher);
            ChainlingInstance foe = Chainling("foe", 2, 20);
            foe.currentHP = 1;
            foe.moves.Add(Attack("jab", 2, 10, MoveTargeting.SingleEnemy));
            CombatState state = resolver.InitializeBattle(
                Team(0, holder, striker),
                Team(1, foe, Chainling("idle", 0, 1)));

            resolver.ExecuteTurn2v2(
                state,
                new List<CombatAction> { CombatAction.Pass(0), CombatAction.UseMove(0, 0, 1, 0) },
                new List<CombatAction> { CombatAction.UseMove(1, 0, 0, 0), CombatAction.Pass(1) });

            Assert.That(foe.isAlive, Is.False);
            Assert.That(ProbeFires(resolver, holder, probe), Is.EqualTo(0));
            Assert.That(holder.targetedCountThisTurn, Is.EqualTo(0));
        }

        [Test]
        public void ReactiveTaxToll_TaxesFirstAttackerOnly()
        {
            MoveDefinitionSO definition = LoadMove("defensive_reflex");
            Assert.That(definition.utilityEffects.Any(e => e.effectType == UtilityEffectType.DrainAP), Is.False,
                "The self-drain is removed.");
            Assert.That(definition.utilityEffects.Any(e => e.effectType == UtilityEffectType.IncomingDamageMitigation), Is.True,
                "The 20% mitigation stays.");

            // Both foes hit: only the first is Taxed, and the holder keeps its AP.
            {
                RunReflex(fastMisses: false, out ChainlingInstance holder, out ChainlingInstance fast, out ChainlingInstance slow);
                Assert.That(fast.nextMoveApSurcharge, Is.EqualTo(1));
                Assert.That(slow.nextMoveApSurcharge, Is.EqualTo(0));
                Assert.That(holder.currentAP, Is.EqualTo(2), "No end-of-turn self-drain.");
            }

            // The first foe targets and misses: it is not Taxed; the first foe to hit is.
            {
                RunReflex(fastMisses: true, out _, out ChainlingInstance fast, out ChainlingInstance slow);
                Assert.That(fast.nextMoveApSurcharge, Is.EqualTo(0));
                Assert.That(slow.nextMoveApSurcharge, Is.EqualTo(1));
            }
        }

        [Test]
        public void TransactionTax_DrainsWithoutSelfGain()
        {
            MoveDefinitionSO definition = LoadMove("transaction_tax");
            Assert.That(definition.apCost, Is.EqualTo(1));
            Assert.That(definition.rarity, Is.EqualTo(RarityTier.Epic));
            Assert.That(definition.description, Is.EqualTo("Target loses 1 AP."));
            Assert.That(definition.utilityEffects.Any(e => e.effectType == UtilityEffectType.StealAP), Is.False);

            CombatResolver resolver = CreateResolver();
            ChainlingInstance user = Chainling("user", 1, 30);
            user.moves.Add(CombatFactory.CreateMove(definition));
            ChainlingInstance foe = Chainling("foe", 1, 10);
            CombatState state = resolver.InitializeBattle(Team(0, user), Team(1, foe));

            resolver.ExecuteTurn(state, CombatAction.UseMove(0, 0, 1, 0), CombatAction.Pass(1));

            Assert.That(user.currentAP, Is.EqualTo(2), "3 AP, pays 1, gains nothing.");
            Assert.That(foe.currentAP, Is.EqualTo(2), "3 AP, loses 1.");
        }

        private void RunReflex(
            bool fastMisses,
            out ChainlingInstance holder,
            out ChainlingInstance fast,
            out ChainlingInstance slow)
        {
            CombatResolver resolver = CreateResolver();
            holder = Holder("holder", "defensive_reflex");
            fast = Chainling("fast", 0, 40);
            slow = Chainling("slow", 0, 20);
            MoveInstance fastJab = Attack("fast_jab", 2, 10, MoveTargeting.SingleEnemy);
            fastJab.resolveProfile.accuracy.forceMiss = fastMisses;
            fastJab.resolveProfile.accuracy.forceHit = !fastMisses;
            MoveInstance slowJab = Attack("slow_jab", 2, 10, MoveTargeting.SingleEnemy);
            slowJab.resolveProfile.accuracy.forceHit = true;
            fast.moves.Add(fastJab);
            slow.moves.Add(slowJab);
            CombatState state = resolver.InitializeBattle(
                Team(0, holder, Chainling("partner", 0, 4)),
                Team(1, fast, slow));

            resolver.ExecuteTurn2v2(
                state,
                new List<CombatAction> { CombatAction.Pass(0), CombatAction.Pass(0) },
                new List<CombatAction> { CombatAction.UseMove(1, 0, 0, 0), CombatAction.UseMove(1, 0, 0, 0) });
        }

        private void RunFeeCollectorTurnStart(
            int holderAp,
            int firstAp,
            int firstSpeed,
            int secondAp,
            int secondSpeed,
            out int firstApAtSelection,
            out int secondApAtSelection)
        {
            CombatResolver resolver = CreateResolver();
            ChainlingInstance holder = Chainling("holder", holderAp, 20);
            holder.moves.Add(Move("fee_collector", MoveCategory.Passive, MoveTargeting.Self, 0));
            ChainlingInstance first = Chainling("first", firstAp, firstSpeed);
            ChainlingInstance second = Chainling("second", secondAp, secondSpeed);
            CombatState state = resolver.InitializeBattle(
                Team(0, holder, Chainling("partner", 0, 8)),
                Team(1, first, second));

            resolver.BeginTurn(state);
            firstApAtSelection = first.currentAP;
            secondApAtSelection = second.currentAP;
        }

        private static int DrainLogs(CombatResolver resolver, string passiveName)
        {
            return resolver.Log.Events.Count(e =>
                e.eventType == CombatEventType.PassiveTriggered &&
                e.message != null &&
                e.message.Contains(passiveName));
        }

        private static int ProbeFires(CombatResolver resolver, ChainlingInstance holder, MoveInstance probe)
        {
            return resolver.Log.Events.Count(e =>
                e.eventType == CombatEventType.PassiveTriggered &&
                e.sourceId == holder.instanceId &&
                e.moveId == probe.instanceId);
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

        private static ChainlingInstance Holder(string id, string passiveId)
        {
            ChainlingInstance holder = Chainling(id, 0, 5);
            holder.moves.Add(CombatFactory.CreateMove(LoadMove(passiveId)));
            return holder;
        }

        // An OnTargeted passive with a sure Speed +1, so each fire lands and logs one PassiveTriggered.
        // (A passive that changes nothing no longer announces itself.)
        private static ChainlingInstance ProbeHolder(string id, out MoveInstance probe)
        {
            ChainlingInstance holder = Chainling(id, 0, 5);
            probe = Move(id + "_probe", MoveCategory.Passive, MoveTargeting.Self, 0);
            probe.triggerCondition = PassiveTriggerCondition.OnTargeted;
            probe.stageChanges.Add(new MoveStageChange
            {
                stat = CoreStat.Speed,
                stages = 1,
                chance = 1f,
                targetsSelf = true,
            });
            holder.moves.Add(probe);
            return holder;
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

        private static MoveInstance Attack(string id, int apCost, int power, MoveTargeting targeting)
        {
            MoveInstance move = Move(id, MoveCategory.DamagingMelee, targeting, apCost);
            move.basePower = power;
            move.contactType = ContactType.Contact;
            return move;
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
