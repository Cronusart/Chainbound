using System;
using System.Collections.Generic;
using System.Reflection;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using Chainbound.Combat;

namespace Chainbound.Combat.Tests
{
    public class CasualPvpSpineTests
    {
        private const string PinnedMatchmakingHash = "cba2e8806029769710320bbea5e1a985cf40e899f43ae19cbce9a57e5d61886c";

        private const string HandTypedStamp = "9a0fa3f5c1246f460338afe07540a214047428b05e61a09629252b98b8bf2e8f";
        private const string MoveDatabaseGuid = "d112e1ae5104c074285be2f6993c1978";

        private readonly List<UnityEngine.Object> created = new List<UnityEngine.Object>();

        [TearDown]
        public void TearDown()
        {
            for (int i = 0; i < created.Count; i++)
            {
                if (created[i] != null)
                    UnityEngine.Object.DestroyImmediate(created[i]);
            }

            created.Clear();
            CasualPvpLaunchContext.Clear();
        }

        [Test]
        public void BuildStampIsTheContentHashADeviceBuildShips()
        {
            string live = PvpBuildStamp.Current;
            StringAssert.IsMatch("^[0-9a-f]{64}$", live);
            Assert.AreNotEqual(HandTypedStamp, live);
            Assert.AreEqual(ComputeEditorStamp(), live, "The Editor stamp is the uncached content hash.");
            Assert.AreEqual(live, ComputeEditorStamp(), "The content hash is deterministic.");

            // Player builds rewrite this copy from the same function in a preprocess step.
            TextAsset shipped = Resources.Load<TextAsset>(PvpBuildStamp.ResourcePath);
            Assert.IsNotNull(shipped, "Run Chainbound > PvP > Refresh Build Stamp.");
            Assert.IsTrue(PvpBuildStamp.IsContentHash(shipped.text.Trim()));
            Assert.IsFalse(PvpBuildStamp.IsContentHash(PvpBuildStamp.Missing));
        }

        [Test]
        public void BuildStampChangesWhenMoveDataChanges()
        {
            MoveDatabaseSO database = AssetDatabase.LoadAssetAtPath<MoveDatabaseSO>(
                AssetDatabase.GUIDToAssetPath(MoveDatabaseGuid));
            Assert.IsNotNull(database);
            MoveDefinitionSO move = database.moves.Find(m => m != null);
            Assert.IsNotNull(move);

            string before = ComputeEditorStamp();
            int power = move.power;
            try
            {
                move.power = power + 1;
                Assert.AreNotEqual(before, ComputeEditorStamp());
            }
            finally
            {
                move.power = power;
            }

            Assert.AreEqual(before, ComputeEditorStamp());
        }

        [Test]
        public void RejoinSkipsAMatchWhoseLocalBattleAlreadyEnded()
        {
            PvpEdgeResponse snapshot = InProgressSnapshot("match-ended", "b");
            Assert.IsFalse(PvpPartyMapper.HasSubmittedOwnResult(snapshot));
            snapshot.forensic_hash_a = "opponent-hash";
            Assert.IsFalse(PvpPartyMapper.HasSubmittedOwnResult(snapshot), "Only this seat's hash counts.");

            var host = new GameObject("casual-rejoin-test");
            created.Add(host);
            var service = host.AddComponent<SupabaseMatchmakingService>();
            int published = 0;
            service.OnMatchFound += _ => published++;
            MethodInfo publish = typeof(SupabaseMatchmakingService).GetMethod(
                "TryPublishMatch",
                BindingFlags.Instance | BindingFlags.NonPublic);
            Assert.IsNotNull(publish);

            Assert.IsTrue((bool)publish.Invoke(service, new object[] { snapshot, true }), "A live match still rejoins.");
            Assert.AreEqual(1, published);

            // The local battle ended; the server keeps the match in progress through the result window.
            service.MarkLocalBattleEnded("match-ended");
            Assert.IsFalse((bool)publish.Invoke(service, new object[] { snapshot, true }));

            // After an app restart the local set is empty, but this seat's hash is on the server.
            var restartedHost = new GameObject("casual-rejoin-restarted");
            created.Add(restartedHost);
            var restarted = restartedHost.AddComponent<SupabaseMatchmakingService>();
            restarted.OnMatchFound += _ => published++;
            snapshot.forensic_hash_b = "own-hash";
            Assert.IsTrue(PvpPartyMapper.HasSubmittedOwnResult(snapshot));
            Assert.IsFalse((bool)publish.Invoke(restarted, new object[] { snapshot, true }));
            Assert.AreEqual(1, published);
        }

        [Test]
        public void MatchmakingHashMatchesTheServerCanonicalString()
        {
            MatchmakingConfigSO config = Track(MatchmakingConfigSO.CreateRuntimeDefault());
            Assert.AreEqual(PinnedMatchmakingHash, config.ComputeConfigHash());

            config.casualEnabled = false;
            Assert.AreNotEqual(PinnedMatchmakingHash, config.ComputeConfigHash());
        }

        [Test]
        public void ServerOverrideIsRefusedBeforeTheBakedHashMatches()
        {
            MatchmakingConfigSO baked = Track(MatchmakingConfigSO.CreateRuntimeDefault());
            MatchmakingConfigSO probe = Track(MatchmakingConfigSO.CreateRuntimeDefault());
            string claimed = baked.ComputeConfigHash();
            Assert.IsTrue(MatchmakingConfigSO.AcceptsServerBoard(baked, probe, claimed));

            probe.casualEnabled = false;
            Assert.IsFalse(MatchmakingConfigSO.AcceptsServerBoard(baked, probe, claimed));
            Assert.IsTrue(baked.casualEnabled);
        }

        [Test]
        public void CasualSeatBWinIsLocal()
        {
            var result = new BattleResult
            {
                winnerTeamIndex = 0,
                viewerTeamIndex = 1,
                casualSpineMatch = true,
            };
            Assert.IsFalse(result.PlayerWon);

            result.viewerTeamIndex = 0;
            Assert.IsTrue(result.PlayerWon);

            result.winnerTeamIndex = -2;
            Assert.IsTrue(result.IsDraw);
            Assert.IsFalse(result.PlayerWon);
        }

        [Test]
        public void CasualSessionDoesNotRequireAWagerOrchestrator()
        {
            var host = new GameObject("casual-spine-test");
            created.Add(host);
            var controller = host.AddComponent<CombatBattleController>();
            controller.BeginCasualPvp(new CasualPvpLaunchPayload
            {
                MatchId = "match-test",
                Seed = 17,
                LocalTeamIndex = 1,
                Seat = "b",
            });

            Assert.IsTrue(controller.IsCasualPvpSession);
            Assert.IsFalse(controller.IsPvP);
            Assert.AreEqual(1, controller.LocalControlledTeamIndex);
        }

        [Test]
        public void MatchingSeedsAndActionsProduceTheSameForensicHash()
        {
            CombatResolver left = CreateResolver(4242);
            CombatResolver right = CreateResolver(4242);
            TeamState leftA = CreateTeam(0, CreateChainling("alpha", 3, 20, 80));
            TeamState leftB = CreateTeam(1, CreateChainling("beta", 3, 18, 80));
            TeamState rightA = CreateTeam(0, CreateChainling("alpha", 3, 20, 80));
            TeamState rightB = CreateTeam(1, CreateChainling("beta", 3, 18, 80));
            leftA.chainlings[0].moves.Add(CreateMove("jab"));
            leftB.chainlings[0].moves.Add(CreateMove("jab"));
            rightA.chainlings[0].moves.Add(CreateMove("jab"));
            rightB.chainlings[0].moves.Add(CreateMove("jab"));

            CombatState leftState = left.InitializeBattle(leftA, leftB);
            CombatState rightState = right.InitializeBattle(rightA, rightB);
            left.ExecuteTurn(leftState, CombatAction.UseMove(0, 0), CombatAction.Pass(1));
            right.ExecuteTurn(rightState, CombatAction.UseMove(0, 0), CombatAction.Pass(1));

            string leftHash = BattleStatsAggregator.ComputeLegacyEventHash(left.Log.Events, 4242);
            string rightHash = BattleStatsAggregator.ComputeLegacyEventHash(right.Log.Events, 4242);
            Assert.AreEqual(leftHash, rightHash);
            Assert.IsNotEmpty(leftHash);
        }

        [Test]
        public void ForfeitAndDisputeStatesDoNotInventAWinner()
        {
            Assert.AreEqual(1, PvpPartyMapper.WinnerForForfeit("forfeit_a"));
            Assert.AreEqual(0, PvpPartyMapper.WinnerForForfeit("forfeit_b"));
            Assert.AreEqual(-1, PvpPartyMapper.WinnerForForfeit("disputed"));
            Assert.AreEqual(-1, PvpPartyMapper.WinnerForForfeit("cancelled"));
            Assert.IsTrue(PvpPartyMapper.IsTerminal("disputed"));
            Assert.IsTrue(PvpPartyMapper.IsTerminal("forfeit_a"));
            Assert.IsFalse(PvpPartyMapper.IsTerminal("in_progress"));
        }

        private static string ComputeEditorStamp()
        {
            Type generator = Type.GetType("Chainbound.Combat.Editor.PvpBuildStampGenerator, Chainbound.Combat.Editor");
            Assert.IsNotNull(generator, "PvpBuildStampGenerator is missing from the Combat Editor assembly.");
            return (string)generator.GetMethod("Compute", BindingFlags.Public | BindingFlags.Static).Invoke(null, null);
        }

        private static PvpEdgeResponse InProgressSnapshot(string matchId, string seat)
        {
            const string party = "{\"teamName\":\"T\",\"chainlings\":[{\"speciesId\":\"mirrorling\",\"moveIds\":[\"baseline_jab\"]}]}";
            return new PvpEdgeResponse
            {
                success = true,
                phase = "matched",
                match_id = matchId,
                seat = seat,
                seed = 17,
                state = "in_progress",
                turn_index = 4,
                party_a_json = party,
                party_b_json = party,
                forensic_hash_a = string.Empty,
                forensic_hash_b = string.Empty,
            };
        }

        private CombatResolver CreateResolver(int seed)
        {
            var matrix = Track(ScriptableObject.CreateInstance<TypeChemistryMatrixSO>());
            var catalog = Track(ScriptableObject.CreateInstance<StatusCatalogSO>());
            catalog.BuildLookup();
            return new CombatResolver(matrix, catalog, seed, chemistryStrictMode: true);
        }

        private T Track<T>(T asset) where T : UnityEngine.Object
        {
            created.Add(asset);
            return asset;
        }

        private static ChainlingInstance CreateChainling(string id, int ap, int speed, int maxHp)
        {
            var chainling = new ChainlingInstance
            {
                instanceId = id,
                speciesId = id,
                displayName = id,
                stars = 1,
                currentAP = ap,
                baseMaxHP = maxHp,
                currentHP = maxHp,
                baseMeleeAtk = 50,
                baseMeleeDef = 50,
                baseRangedAtk = 50,
                baseRangedDef = 50,
                baseSpeed = speed,
                primaryType = ChainlingType.Node,
                maxSlots = 4,
                isAlive = true,
            };
            chainling.SyncDisplayVitals();
            return chainling;
        }

        private static TeamState CreateTeam(int teamIndex, ChainlingInstance chainling)
        {
            var team = new TeamState(teamIndex, "Team " + teamIndex);
            team.chainlings.Add(chainling);
            return team;
        }

        private static MoveInstance CreateMove(string id)
        {
            return new MoveInstance
            {
                instanceId = id,
                definitionId = id,
                displayName = id,
                category = MoveCategory.DamagingMelee,
                baseType = ChainlingType.Node,
                targeting = MoveTargeting.SingleEnemy,
                contactType = ContactType.Contact,
                basePower = 20,
                apCost = 1,
                baseAccuracy = 100,
                hitCount = 1,
                hitCountMax = 1,
                rarity = RarityTier.Common,
            };
        }
    }
}
