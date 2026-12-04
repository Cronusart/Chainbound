using System.Collections.Generic;
using NUnit.Framework;
using UnityEngine;

namespace Chainbound.Combat.Tests
{
    public class ChainlingDexRecordsTests
    {
        const string Token = "dex_record_test_balloom";
        const string ProfileA = "dex-test-a";
        const string ProfileB = "dex-test-b";

        [TearDown]
        public void TearDown()
        {
            // Isolate keeps these tests out of PlayerPrefs; strip the token anyway in case a write escaped a scope.
            foreach (string profile in new[] { ChainlingDexRecords.NoProfileKey, ProfileA, ProfileB })
            {
                Strip(ChainlingDexRecords.SeenKeyPrefix + profile);
                Strip(ChainlingDexRecords.CaughtKeyPrefix + profile);
                Strip(ChainlingDexRecords.ViewedSeenKeyPrefix + profile);
                Strip(ChainlingDexRecords.ViewedFiledKeyPrefix + profile);
            }
        }

        [Test]
        public void Viewed_TracksSeenAndFiledSeparatelyPerProfile()
        {
            using (ChainlingDexRecords.Isolate())
            using (ChainlingDexRecords.UseProfile(ProfileA))
            {
                Assert.IsFalse(ChainlingDexRecords.IsViewed(Token, false));

                ChainlingDexRecords.MarkViewed(Token, filed: false);
                Assert.IsTrue(ChainlingDexRecords.IsViewed(Token, false));
                Assert.IsFalse(ChainlingDexRecords.IsViewed(Token, true), "filed later: its FILED slam is still to come");

                ChainlingDexRecords.MarkViewed(Token, filed: true);
                Assert.IsTrue(ChainlingDexRecords.IsViewed(Token, true));

                using (ChainlingDexRecords.UseProfile(ProfileB))
                    Assert.IsFalse(ChainlingDexRecords.IsViewed(Token, false), "another account hasn't opened it");
            }
        }

        [Test]
        public void RecordWildEncounter_SkipsPlayerVersusPlayerAndKeepsFleeAsSeen()
        {
            var encounter = new EncounterSnapshot
            {
                chainlings = new List<ChainlingSnapshot>
                {
                    new ChainlingSnapshot { speciesId = Token },
                },
            };

            using (ChainlingDexRecords.Isolate())
            {
                Assert.IsEmpty(ChainlingDexRecords.RecordWildEncounter(encounter, playerVersusPlayer: true));
                Assert.IsFalse(ChainlingDexRecords.HasSeen(Token));

                Assert.That(ChainlingDexRecords.RecordWildEncounter(encounter, playerVersusPlayer: false), Is.EqualTo(new[] { Token }),
                    "the first meeting is a new sighting");
                Assert.IsTrue(ChainlingDexRecords.HasSeen(Token));
                Assert.IsFalse(ChainlingDexRecords.HasCaught(Token));
                Assert.IsEmpty(ChainlingDexRecords.RecordWildEncounter(encounter, playerVersusPlayer: false), "the second isn't");
            }

            Assert.IsFalse(ChainlingDexRecords.HasSeen(Token));
        }

        [Test]
        public void RecordWildEncounter_NamesEachNewSpeciesOnceInEncounterOrder()
        {
            const string Other = "other_species_" + nameof(RecordWildEncounter_NamesEachNewSpeciesOnceInEncounterOrder);
            var pair = new EncounterSnapshot
            {
                chainlings = new List<ChainlingSnapshot>
                {
                    new ChainlingSnapshot { speciesId = Other },
                    new ChainlingSnapshot { speciesId = Token },
                    new ChainlingSnapshot { speciesId = " " + Other + " " },
                },
            };

            using (ChainlingDexRecords.Isolate())
            {
                ChainlingDexRecords.RecordSeen(Token);
                Assert.That(ChainlingDexRecords.RecordWildEncounter(pair, playerVersusPlayer: false), Is.EqualTo(new[] { Other }),
                    "an already seen species and a repeat aren't new");
            }
        }

        [Test]
        public void RecordWildEncounter_SkipsBossBattles()
        {
            var boss = new EncounterSnapshot
            {
                difficulty = EncounterDifficulty.Boss,
                chainlings = new List<ChainlingSnapshot> { new ChainlingSnapshot { speciesId = Token } },
            };

            using (ChainlingDexRecords.Isolate())
            {
                ChainlingDexRecords.RecordWildEncounter(boss, playerVersusPlayer: false);
                Assert.IsFalse(ChainlingDexRecords.HasSeen(Token), "a boss is not a wild sighting");
            }
        }

        [Test]
        public void Records_AreKeptPerProfile()
        {
            using (ChainlingDexRecords.Isolate())
            {
                using (ChainlingDexRecords.UseProfile(ProfileA))
                    ChainlingDexRecords.RecordCaught(Token);

                using (ChainlingDexRecords.UseProfile(ProfileB))
                {
                    Assert.IsFalse(ChainlingDexRecords.HasSeen(Token), "another account on the same device");
                    var snapshot = new ChainlingDexSnapshot();
                    ChainlingDexRecords.UnionInto(snapshot);
                    CollectionAssert.DoesNotContain(snapshot.caughtSpeciesIds, Token);
                }

                using (ChainlingDexRecords.UseProfile(ProfileA))
                {
                    Assert.IsTrue(ChainlingDexRecords.HasCaught(Token));
                    Assert.IsTrue(ChainlingDexRecords.HasSeen(Token), "filed means seen");
                }

                using (ChainlingDexRecords.UseProfile(""))
                    Assert.That(ChainlingDexRecords.CurrentProfileKey, Is.EqualTo(ChainlingDexRecords.NoProfileKey));
            }
        }

        [Test]
        public void Absorb_CopiesServerFilingsIntoThisProfile()
        {
            using (ChainlingDexRecords.Isolate())
            using (ChainlingDexRecords.UseProfile(ProfileA))
            {
                ChainlingDexRecords.Absorb(new ChainlingDexSnapshot
                {
                    seenSpeciesIds = new List<string> { "keyper" },
                    caughtSpeciesIds = new List<string> { Token },
                });

                Assert.IsTrue(ChainlingDexRecords.HasCaught(Token));
                Assert.IsTrue(ChainlingDexRecords.HasSeen(Token), "filed means seen");
                Assert.IsTrue(ChainlingDexRecords.HasSeen("keyper"));
                Assert.IsFalse(ChainlingDexRecords.HasCaught("keyper"));
            }
        }

        [Test]
        public void FetchDex_UnionsTheLocalListWithTheStub()
        {
            GameObject host = new GameObject("dex-stub");
            StubChainlingDexService stub = host.AddComponent<StubChainlingDexService>();
            try
            {
                using (ChainlingDexRecords.Isolate())
                {
                    ChainlingDexRecords.RecordCaught(Token);
                    ChainlingDexSnapshot snapshot = stub.FetchDexAsync("", "").Result;
                    CollectionAssert.Contains(snapshot.seenSpeciesIds, Token);
                    CollectionAssert.Contains(snapshot.caughtSpeciesIds, Token);
                }
            }
            finally
            {
                Object.DestroyImmediate(host);
            }
        }

        static void Strip(string key)
        {
            string raw = PlayerPrefs.GetString(key, "");
            if (string.IsNullOrEmpty(raw) || raw.IndexOf(Token, System.StringComparison.Ordinal) < 0)
                return;

            var kept = new List<string>();
            string[] parts = raw.Split(',');
            for (int i = 0; i < parts.Length; i++)
            {
                if (!string.IsNullOrWhiteSpace(parts[i]) && parts[i].Trim() != Token)
                    kept.Add(parts[i].Trim());
            }

            PlayerPrefs.SetString(key, string.Join(",", kept));
        }
    }
}
