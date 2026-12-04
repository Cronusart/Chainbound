using System.Threading.Tasks;
using NUnit.Framework;
using UnityEngine;

namespace Chainbound.Combat.Tests
{
    /// <summary>The species register as profile_get_dex sends it, and what the service answers without a server.</summary>
    public sealed class SupabaseChainlingDexServiceTests
    {
        [Test]
        public void Parse_ReadsSeenAndFiledSpecies()
        {
            const string json = "{\"success\":true,\"entries\":[" +
                "{\"species_id\":\"cinislug\",\"seen_at\":\"2026-11-02T10:00:00+00:00\",\"caught_at\":\"2026-11-03T09:30:00+00:00\"}," +
                "{\"species_id\":\" keyper \",\"seen_at\":\"2026-11-04T08:00:00+00:00\",\"caught_at\":\"\"}," +
                "{\"species_id\":\"\",\"seen_at\":\"\",\"caught_at\":\"\"}," +
                "{\"species_id\":\"CINISLUG\",\"seen_at\":\"\",\"caught_at\":\"\"}]," +
                "\"seen_count\":2,\"caught_count\":1}";

            ChainlingDexSnapshot snapshot = SupabaseChainlingDexService.Parse(json);

            Assert.That(snapshot, Is.Not.Null);
            Assert.That(snapshot.fromServer, Is.True);
            Assert.That(snapshot.seenSpeciesIds, Is.EqualTo(new[] { "cinislug", "keyper" }), "trimmed, blanks and repeats dropped");
            Assert.That(snapshot.caughtSpeciesIds, Is.EqualTo(new[] { "cinislug" }));
            Assert.That(snapshot.entries.Count, Is.EqualTo(2));
            Assert.That(snapshot.entries[0].seenAt, Is.EqualTo("2026-11-02T10:00:00+00:00"));
            Assert.That(snapshot.entries[0].caughtAt, Is.EqualTo("2026-11-03T09:30:00+00:00"));
            Assert.That(snapshot.entries[1].caughtAt, Is.Empty);
        }

        [Test]
        public void Parse_RejectsAnythingButARegister()
        {
            Assert.That(SupabaseChainlingDexService.Parse("{\"success\":false,\"error\":\"profile_not_found\"}"), Is.Null);
            Assert.That(SupabaseChainlingDexService.Parse("not json"), Is.Null);
            Assert.That(SupabaseChainlingDexService.Parse(""), Is.Null);

            ChainlingDexSnapshot empty = SupabaseChainlingDexService.Parse("{\"success\":true}");
            Assert.That(empty, Is.Not.Null, "a new profile's register is empty, not missing");
            Assert.That(empty.fromServer, Is.True);
            Assert.That(empty.seenSpeciesIds, Is.Empty);
        }

        [Test]
        public void Fetch_WithoutAServerAnswersWithThisDevicesRecords()
        {
            var host = new GameObject("dex-service");
            try
            {
                var service = host.AddComponent<SupabaseChainlingDexService>();
                using (ChainlingDexRecords.Isolate())
                using (ChainlingDexRecords.UseProfile("dex-service-test"))
                {
                    ChainlingDexRecords.RecordCaught("cinislug");

                    Task<ChainlingDexSnapshot> task = service.FetchDexAsync("", "");
                    Assert.That(task.IsCompleted, Is.True, "nobody signed in, so no network call");
                    ChainlingDexSnapshot snapshot = task.Result;

                    Assert.That(snapshot.fromServer, Is.False);
                    CollectionAssert.Contains(snapshot.caughtSpeciesIds, "cinislug");
                    CollectionAssert.Contains(snapshot.seenSpeciesIds, "cinislug");
                    Assert.That(service.LastError, Is.Not.Empty);
                    Assert.That(service.CachedSnapshot, Is.SameAs(snapshot));
                }
            }
            finally
            {
                Object.DestroyImmediate(host);
            }
        }
    }
}
