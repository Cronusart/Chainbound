using NUnit.Framework;
using SignalJam.UI.MenuNavigation;

namespace Chainbound.Combat.Tests
{
    public sealed class InventoryDropPolicyTests
    {
        private static MenuInventoryItemStack Stack(string itemId, int quantity, string category = "field") =>
            new MenuInventoryItemStack { itemId = itemId, quantity = quantity, categoryKey = category };

        private static PlayerItemDefinition Def(PlayerItemCategory category) =>
            new PlayerItemDefinition { itemId = "item", category = category };

        private static MenuMoveItem KnownMove() =>
            new MenuMoveItem { moveItemId = "move-1", moveId = "kindling", tier = MoveTier.Known };

        private static EquipmentInstance Hat() =>
            new EquipmentInstance { instance_id = "inst-1", definition_id = "apprentices_cap", slot = "head" };

        [Test]
        public void BagItem_PartialDropIsAllowedAndTheWholeStackNeedsAHold()
        {
            MenuInventoryItemStack orbs = Stack("signal_orb", 12);

            InventoryDropVerdict some = InventoryDropPolicy.ForBagItem(orbs, Def(PlayerItemCategory.Field), false, 3);
            Assert.That(some.Allowed, Is.True);
            Assert.That(some.MaxQuantity, Is.EqualTo(12));
            Assert.That(some.HoldToConfirm, Is.False);

            InventoryDropVerdict all = InventoryDropPolicy.ForBagItem(orbs, Def(PlayerItemCategory.Field), false, 12);
            Assert.That(all.Allowed, Is.True);
            Assert.That(all.HoldToConfirm, Is.True, "the last units need a hold");
        }

        [Test]
        public void BagItem_QuestAndCoreItemsCannotBeDropped()
        {
            Assert.That(InventoryDropPolicy.ForBagItem(Stack("lucky_crayon", 1), Def(PlayerItemCategory.Quest), false, 1).Error,
                Is.EqualTo("item_not_discardable"));
            Assert.That(InventoryDropPolicy.ForBagItem(Stack("mystery", 1, "quest"), null, false, 1).Error,
                Is.EqualTo("item_not_discardable"), "with no catalog entry, the stack's category decides");

            MenuInventoryItemStack relic = Stack("relic", 1, "archive");
            relic.coreAssetId = "CoreAsset111";
            relic.ownershipKind = PlayerItemOwnershipKind.CoreCollectible;
            Assert.That(InventoryDropPolicy.ForBagItem(relic, Def(PlayerItemCategory.Archive), false, 1).Error,
                Is.EqualTo("item_not_discardable"));
        }

        [Test]
        public void BagItem_EquippedGearKeepsItsLastUnit()
        {
            MenuInventoryItemStack two = Stack("signal_scanner_i", 2, "utility");

            InventoryDropVerdict one = InventoryDropPolicy.ForBagItem(two, Def(PlayerItemCategory.Utility), true, 1);
            Assert.That(one.Allowed, Is.True);
            Assert.That(one.MaxQuantity, Is.EqualTo(1));

            Assert.That(InventoryDropPolicy.ForBagItem(two, Def(PlayerItemCategory.Utility), true, 2).Error, Is.EqualTo("item_equipped"));
            Assert.That(InventoryDropPolicy.ForBagItem(Stack("signal_scanner_i", 1, "utility"), Def(PlayerItemCategory.Utility), true, 1).Error,
                Is.EqualTo("item_equipped"));
        }

        [TestCase(0)]
        [TestCase(13)]
        public void BagItem_QuantityOutsideTheStackIsInvalid(int quantity)
        {
            InventoryDropVerdict verdict = InventoryDropPolicy.ForBagItem(Stack("signal_orb", 12), Def(PlayerItemCategory.Field), false, quantity);
            Assert.That(verdict.Error, Is.EqualTo("invalid_quantity"));
            Assert.That(verdict.MaxQuantity, Is.EqualTo(12), "the stepper still knows its ceiling");
        }

        [Test]
        public void Move_RulesFollowTheServerOrder()
        {
            InventoryDropVerdict free = InventoryDropPolicy.ForMove(KnownMove());
            Assert.That(free.Allowed, Is.True);
            Assert.That(free.MaxQuantity, Is.EqualTo(1));
            Assert.That(free.HoldToConfirm, Is.True, "Known moves need a hold");

            MenuMoveItem equipped = KnownMove();
            equipped.equippedChainlingId = "ling-1";
            equipped.equippedSlot = 0;
            equipped.locked = true;
            Assert.That(InventoryDropPolicy.ForMove(equipped).Error, Is.EqualTo("move_equipped"), "equipped is checked first");

            MenuMoveItem escrow = KnownMove();
            escrow.escrowLocked = true;
            Assert.That(InventoryDropPolicy.ForMove(escrow).Error, Is.EqualTo("move_locked"));

            MenuMoveItem stamped = KnownMove();
            stamped.tier = MoveTier.Stamped;
            Assert.That(InventoryDropPolicy.ForMove(stamped).Error, Is.EqualTo("move_on_chain"));

            MenuMoveItem stamping = KnownMove();
            stamping.stampOperationId = "op-1";
            Assert.That(InventoryDropPolicy.ForMove(stamping).Error, Is.EqualTo("move_on_chain"));

            MenuMoveItem bound = KnownMove();
            bound.bindOperationId = "bind-1";
            Assert.That(InventoryDropPolicy.ForMove(bound).Error, Is.EqualTo("move_bound"));

            Assert.That(InventoryDropPolicy.ForMove(null).Error, Is.EqualTo("move_not_owned"));
        }

        [Test]
        public void Material_HighGradesAndTheLastUnitsNeedAHold()
        {
            Assert.That(InventoryDropPolicy.ForMaterial("raw", 5, 2).HoldToConfirm, Is.False);
            Assert.That(InventoryDropPolicy.ForMaterial("raw", 5, 5).HoldToConfirm, Is.True);
            Assert.That(InventoryDropPolicy.ForMaterial("pristine", 5, 1).HoldToConfirm, Is.True);
            Assert.That(InventoryDropPolicy.ForMaterial("Resonant", 5, 1).HoldToConfirm, Is.True);
            Assert.That(InventoryDropPolicy.ForMaterial("raw", 5, 2).MaxQuantity, Is.EqualTo(5));

            Assert.That(InventoryDropPolicy.ForMaterial("raw", 5, 6).Error, Is.EqualTo("insufficient_materials"));
            Assert.That(InventoryDropPolicy.ForMaterial("raw", 5, 0).Error, Is.EqualTo("invalid_quantity"));
            Assert.That(InventoryDropPolicy.ForMaterial("raw", 0, 1).Error, Is.EqualTo("insufficient_materials"));
        }

        [Test]
        public void Wearable_ProtectsEquippedOnChainAndMidEditPieces()
        {
            Assert.That(InventoryDropPolicy.ForWearable(Hat(), "common", false).Allowed, Is.True);
            Assert.That(InventoryDropPolicy.ForWearable(Hat(), "common", false).HoldToConfirm, Is.False);
            Assert.That(InventoryDropPolicy.ForWearable(Hat(), "rare", false).HoldToConfirm, Is.True, "rare and better need a hold");

            EquipmentInstance worn = Hat();
            worn.equipped = true;
            Assert.That(InventoryDropPolicy.ForWearable(worn, "common", false).Error, Is.EqualTo("item_equipped"));

            EquipmentInstance minted = Hat();
            minted.asset_address = "CoreAsset111";
            Assert.That(InventoryDropPolicy.ForWearable(minted, "common", false).Error, Is.EqualTo("item_on_chain"));

            Assert.That(InventoryDropPolicy.ForWearable(Hat(), "common", true).Error, Is.EqualTo("equipment_craft_pending"));
            Assert.That(InventoryDropPolicy.ForWearable(null, "common", false).Error, Is.EqualTo("item_not_owned"));
        }

        [Test]
        public void DropCopy_GivesEveryRefusalItsOwnLine()
        {
            string fallback = InventoryDropCopy.Refusal("a_code_nobody_sends");
            string[] codes =
            {
                // InventoryDropPolicy, profile_discard_inventory and profile_equipment codes.
                "item_not_discardable", "item_equipped", "item_on_chain", "item_locked", "equipment_craft_pending",
                "item_not_in_inventory", "item_not_owned", "unknown_item", "insufficient_materials", "invalid_quantity",
                "move_not_owned", "move_equipped", "move_locked", "move_on_chain", "move_bound", "move_stamp_pending",
                "inventory_locked_during_battle", "equipment_locked_during_battle", "request_conflict", "workbench_offline",
            };
            foreach (string code in codes)
                Assert.That(InventoryDropCopy.Refusal(code), Is.Not.EqualTo(fallback), code);

            Assert.That(InventoryDropCopy.Refusal("move_equipped", equippedOn: "Cinislug"), Does.Contain("Cinislug"));
            Assert.That(InventoryDropCopy.Refusal("discard_unavailable", "Resume the pending workbench action first."),
                Is.EqualTo("Resume the pending workbench action first."), "a source's own message beats the generic line");
            Assert.That(InventoryDropCopy.Confirm("Signal Orb", 3), Does.Contain("3 × Signal Orb"));
            Assert.That(InventoryDropCopy.Dropped("Signal Orb", 1), Is.EqualTo("Dropped Signal Orb."));
        }
    }
}
