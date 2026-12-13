using NUnit.Framework;

namespace Chainbound.Combat.Tests
{
    public sealed class FeatureUnlockRuntimeTests
    {
        private const string Flag = "handbook_unlocked";
        private const string Book = "big_brain_book";

        private string currentProfile;
        private int changes;

        [SetUp]
        public void SetUp()
        {
            currentProfile = "";
            changes = 0;
            FeatureUnlockRuntime.ConfigureForTests(
                new[] { new FeatureUnlockConfigSO.Rule(FeatureUnlockRuntime.Handbook, Flag, Book) },
                () => currentProfile);
            FeatureUnlockRuntime.Changed += () => changes++;
        }

        [TearDown]
        public void TearDown()
        {
            FeatureUnlockRuntime.ResetForTests();
        }

        private static bool Handbook => FeatureUnlockRuntime.IsUnlocked(FeatureUnlockRuntime.Handbook);

        [Test]
        public void Handbook_UnlocksWithItsFlag()
        {
            Assert.That(Handbook, Is.False, "Locked until Momo hands over the book.");

            FeatureUnlockRuntime.ReportFlag("p1", Flag, true);
            Assert.That(Handbook, Is.True);
            Assert.That(changes, Is.EqualTo(1));

            FeatureUnlockRuntime.ReportFlag("p1", Flag, true);
            Assert.That(changes, Is.EqualTo(1), "Reporting the same state again raises nothing.");

            FeatureUnlockRuntime.ReportFlag("p1", Flag, false);
            Assert.That(Handbook, Is.False);
            Assert.That(changes, Is.EqualTo(2));
        }

        [Test]
        public void Handbook_UnlocksWhileTheBookIsOwned()
        {
            FeatureUnlockRuntime.ReportInventory("p1", Bag(Book, 1));
            Assert.That(Handbook, Is.True);

            FeatureUnlockRuntime.ReportInventory("p1", Bag("cold_beer", 2));
            Assert.That(Handbook, Is.False, "The book left the bag.");

            FeatureUnlockRuntime.ReportInventory("p1", Bag(Book, 0));
            Assert.That(Handbook, Is.False, "An empty stack doesn't count.");
        }

        [Test]
        public void Unlocks_DoNotCarryOverToAnotherProfile()
        {
            currentProfile = "p1";
            FeatureUnlockRuntime.ReportFlag("p1", Flag, true);
            Assert.That(Handbook, Is.True);

            currentProfile = "p2";
            Assert.That(Handbook, Is.False, "Profile p2 hasn't unlocked it.");

            FeatureUnlockRuntime.ReportInventory("p2", Bag("cold_beer", 1));
            currentProfile = "p1";
            Assert.That(Handbook, Is.False, "p2's reports replaced p1's until p1 reports again.");
        }

        [Test]
        public void UnrelatedFlags_AreIgnored()
        {
            FeatureUnlockRuntime.ReportFlag("p1", "world.coffee.zeb_departed", true);
            Assert.That(Handbook, Is.False);
            Assert.That(changes, Is.EqualTo(0));
        }

        [Test]
        public void DevOverride_UnlocksForAnyProfile()
        {
            FeatureUnlockRuntime.SetDevOverride(FeatureUnlockRuntime.Handbook, true);
            Assert.That(Handbook, Is.True);
            currentProfile = "someone_else";
            Assert.That(Handbook, Is.True);

            FeatureUnlockRuntime.SetDevOverride(FeatureUnlockRuntime.Handbook, false);
            Assert.That(Handbook, Is.False);
            Assert.That(changes, Is.EqualTo(2));
        }

        [Test]
        public void RamShop_UnlocksWithRogsFlagOrOnceTheIntroIsComplete()
        {
            FeatureUnlockRuntime.ConfigureForTests(FeatureUnlockConfigSO.DefaultRules(), () => currentProfile);
            FeatureUnlockRuntime.Changed += () => changes++;
            bool Shop() => FeatureUnlockRuntime.IsUnlocked(FeatureUnlockRuntime.RamShop);

            Assert.That(Shop(), Is.False, "Locked on a new game.");

            FeatureUnlockRuntime.ReportFlag("p1", FeatureUnlockRuntime.RamShopFlag, true);
            Assert.That(Shop(), Is.True, "Rog unlocks it.");

            FeatureUnlockRuntime.ReportFlag("p1", FeatureUnlockRuntime.RamShopFlag, false);
            Assert.That(Shop(), Is.False);

            FeatureUnlockRuntime.ReportCompletedQuests("p1", new[] { "coffee_and_beer", "chainbound_intro" });
            Assert.That(Shop(), Is.True, "A player who finished the intro keeps the shop on any device.");

            FeatureUnlockRuntime.ReportQuestCompleted("p1", "chainbound_intro", false);
            Assert.That(Shop(), Is.False);

            FeatureUnlockRuntime.ReportQuestCompleted("p1", "chainbound_intro", true);
            Assert.That(Shop(), Is.True);
        }

        [Test]
        public void CompletedQuests_AreScopedToTheProfileAndIgnoreQuestsNoRuleNames()
        {
            FeatureUnlockRuntime.ConfigureForTests(FeatureUnlockConfigSO.DefaultRules(), () => currentProfile);
            FeatureUnlockRuntime.Changed += () => changes++;
            bool Shop() => FeatureUnlockRuntime.IsUnlocked(FeatureUnlockRuntime.RamShop);

            int before = changes;
            FeatureUnlockRuntime.ReportQuestCompleted("p1", "coffee_and_beer", true);
            Assert.That(changes, Is.EqualTo(before), "A quest no rule names changes nothing.");

            currentProfile = "p1";
            FeatureUnlockRuntime.ReportCompletedQuests("p1", new[] { "chainbound_intro" });
            Assert.That(Shop(), Is.True);

            currentProfile = "p2";
            Assert.That(Shop(), Is.False, "p2 hasn't finished the intro.");

            FeatureUnlockRuntime.ReportCompletedQuests("p2", new string[0]);
            currentProfile = "p1";
            Assert.That(Shop(), Is.False, "p2's snapshot replaced p1's until p1 reports again.");
        }

        private static InventorySnapshot Bag(string itemId, int quantity)
        {
            var snapshot = new InventorySnapshot();
            snapshot.stacks.Add(new MenuInventoryItemStack { itemId = itemId, quantity = quantity });
            return snapshot;
        }
    }
}
