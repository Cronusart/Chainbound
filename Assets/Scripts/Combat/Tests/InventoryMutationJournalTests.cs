using System;
using System.Collections.Generic;
using NUnit.Framework;

namespace Chainbound.Combat.Tests
{
    /// <summary>In-memory journal store for tests.</summary>
    internal sealed class MemoryJournalStore : IInventoryJournalStore
    {
        public readonly Dictionary<string, string> Values = new Dictionary<string, string>();

        public string Get(string key) => Values.TryGetValue(key, out string value) ? value : "";

        public void Set(string key, string value) => Values[key] = value;

        public void Delete(string key) => Values.Remove(key);
    }

    public sealed class InventoryMutationJournalTests
    {
        private DateTime now;
        private MemoryJournalStore store;
        private InventoryMutationJournal journal;

        [SetUp]
        public void SetUp()
        {
            now = new DateTime(2026, 12, 1, 12, 0, 0, DateTimeKind.Utc);
            store = new MemoryJournalStore();
            journal = new InventoryMutationJournal(store, () => now);
        }

        [Test]
        public void Begin_ReusesThePendingKeyUntilCompleted()
        {
            string use = InventoryMutationJournal.UseFingerprint("chainling_patch", "ling-1");
            string first = journal.Begin("profile-a", use);

            Assert.That(Guid.TryParse(first, out _), Is.True, "keys are UUIDs, as the drop function requires");
            Assert.That(journal.Begin("profile-a", use), Is.EqualTo(first), "a retry resends the same key");

            journal.Complete("profile-a", use);
            Assert.That(journal.Begin("profile-a", use), Is.Not.EqualTo(first), "after an answer the next use is a new intent");
        }

        [Test]
        public void Keys_AreScopedToProfileAndIntent()
        {
            string use = InventoryMutationJournal.UseFingerprint("chainling_patch", "ling-1");
            string key = journal.Begin("profile-a", use);

            Assert.That(journal.Begin("profile-b", use), Is.Not.EqualTo(key));
            Assert.That(journal.Begin("profile-a", InventoryMutationJournal.UseFingerprint("chainling_patch", "ling-2")), Is.Not.EqualTo(key));
            Assert.That(
                journal.Begin("profile-a", InventoryMutationJournal.DropBagItemFingerprint("signal_orb", 3)),
                Is.Not.EqualTo(journal.Begin("profile-a", InventoryMutationJournal.DropBagItemFingerprint("signal_orb", 4))));
        }

        [Test]
        public void PendingKey_ExpiresAfterItsLifetime()
        {
            string drop = InventoryMutationJournal.DropMoveFingerprint("move-1");
            string first = journal.Begin("profile-a", drop);

            now += InventoryMutationJournal.Lifetime - TimeSpan.FromMinutes(1);
            Assert.That(journal.Begin("profile-a", drop), Is.EqualTo(first));

            now += TimeSpan.FromMinutes(2);
            Assert.That(journal.TryGetPending("profile-a", drop, out _), Is.False);
            Assert.That(store.Values, Is.Empty, "an expired record is deleted");
        }

        [Test]
        public void UnreadableRecord_IsDiscarded()
        {
            string use = InventoryMutationJournal.UseFingerprint("chainling_patch", "");
            journal.Begin("profile-a", use);
            string storeKey = new List<string>(store.Values.Keys)[0];
            store.Values[storeKey] = "garbage";

            Assert.That(journal.TryGetPending("profile-a", use, out _), Is.False);
            Assert.That(store.Values, Is.Empty);
        }

        [TestCase(200, true)]
        [TestCase(400, true)]
        [TestCase(404, true)]
        [TestCase(409, true)]
        [TestCase(0, false)]
        [TestCase(408, false)]
        [TestCase(429, false)]
        [TestCase(500, false)]
        [TestCase(503, false)]
        public void IsSettled_KeepsTheKeyOnlyWhenTheOutcomeIsUnknown(int status, bool settled)
        {
            Assert.That(InventoryMutationJournal.IsSettled(status), Is.EqualTo(settled));
        }

        [Test]
        public void DropMoveFingerprint_IgnoresCase()
        {
            Assert.That(InventoryMutationJournal.DropMoveFingerprint("AbC-1"), Is.EqualTo(InventoryMutationJournal.DropMoveFingerprint("abc-1")));
        }
    }
}
