using NUnit.Framework;
using SignalJam.UI.MenuNavigation;

namespace Chainbound.Combat.Tests
{
    public sealed class InventoryGearSlotsTests
    {
        private static EquipmentState WearingCap()
        {
            return new EquipmentState
            {
                recipes = new[]
                {
                    new EquipmentRecipe { definition_id = "apprentices_cap", display_name = "Apprentice's Cap", slot = "head" },
                },
                items = new[]
                {
                    new EquipmentInstance { instance_id = "cap-1", definition_id = "apprentices_cap", slot = "head", equipped = true },
                    new EquipmentInstance { instance_id = "coat-1", definition_id = "field_coat", slot = "body", equipped = false },
                },
            };
        }

        [Test]
        public void UtilityGear_ReplacesTheWornWearableInItsSlot()
        {
            EquipmentState state = WearingCap();

            Assert.That(InventoryGearSlots.Replaced("head", state, "", "", equippingItemId: "scanner_visor"),
                Is.EqualTo("Apprentice's Cap"));
            Assert.That(InventoryGearSlots.Replaced("body", state, "", "", equippingItemId: "harness_rig"), Is.Empty,
                "an unworn coat doesn't hold the body slot");
        }

        [Test]
        public void Wearable_ReplacesTheUtilityGearInItsSlot()
        {
            Assert.That(InventoryGearSlots.Replaced("Head", null, "scanner_visor", "Scanner Visor", equippingInstanceId: "cap-1"),
                Is.EqualTo("Scanner Visor"));
            Assert.That(InventoryGearSlots.Replaced("head", new EquipmentState(), "scanner_visor", ""),
                Is.EqualTo("Scanner Visor"), "an unknown name falls back to the readable id");
        }

        [Test]
        public void ThePieceAlreadyThere_OrAnotherSlot_ReplacesNothing()
        {
            EquipmentState state = WearingCap();

            Assert.That(InventoryGearSlots.Replaced("head", state, "", "", equippingInstanceId: "cap-1"), Is.Empty);
            Assert.That(InventoryGearSlots.Replaced("head", null, "scanner_visor", "Scanner Visor", equippingItemId: "Scanner_Visor"),
                Is.Empty);
            Assert.That(InventoryGearSlots.Replaced("hands", state, "glove", "Glove"), Is.Empty, "only head and body are shared");
            Assert.That(InventoryGearSlots.Replaced("body", null, "", ""), Is.Empty);
        }

        [Test]
        public void Lines_NameWhatWasReplacedAndWhereItWent()
        {
            Assert.That(InventoryGearSlots.ReplacesLine("Apprentice's Cap"), Is.EqualTo("Equip replaces your Apprentice's Cap."));
            Assert.That(InventoryGearSlots.NowWearing("Scanner Visor", ""), Is.EqualTo("Now wearing Scanner Visor."));
            Assert.That(InventoryGearSlots.NowWearing("Scanner Visor", "Apprentice's Cap"),
                Is.EqualTo("Now wearing Scanner Visor. Apprentice's Cap is back in your bag."));
            Assert.That(InventoryGearSlots.EquipRefusal("body_slot_locked", "raw"), Does.Contain("body slot is locked"));
            Assert.That(InventoryGearSlots.EquipRefusal("brand_new_code", "Server said no."), Is.EqualTo("Server said no."));
            Assert.That(InventoryGearSlots.EquipRefusal("brand_new_code", ""), Is.Not.Empty);
        }
    }
}
