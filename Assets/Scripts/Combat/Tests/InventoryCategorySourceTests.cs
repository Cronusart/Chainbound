using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;
using SignalJam.UI.MenuNavigation;
using UnityEngine;

namespace Chainbound.Combat.Tests
{
    public sealed class InventoryCategorySourceTests
    {
        private static MenuInventoryItemStack Stack(string itemId, int quantity, string category) =>
            new MenuInventoryItemStack { itemId = itemId, quantity = quantity, categoryKey = category, displayName = itemId };

        [Test]
        public void Bag_ListsEquippedUtilityGearFirstWithAChip()
        {
            var bag = new InventorySnapshot
            {
                stacks = new List<MenuInventoryItemStack>
                {
                    Stack("signal_rig_i", 1, "utility"),
                    Stack("signal_scanner_i", 2, "utility"),
                    Stack("signal_orb", 12, "field"),
                    Stack("empty_stack", 0, "utility"),
                    Stack("old_tonic", 1, "clarity"),
                },
            };
            var source = new BagCategorySource(() => bag, _ => null, id => id == "signal_scanner_i");

            List<InventoryEntry> utility = source.BuildEntries("utility");
            Assert.That(utility.Select(e => e.Key), Is.EqualTo(new[] { "signal_scanner_i", "signal_rig_i" }));
            Assert.That(utility[0].Equipped, Is.True);
            Assert.That(utility[0].Chip, Is.EqualTo(InventoryEntry.ChipEquipped));
            Assert.That(utility[0].Drop(2).Error, Is.EqualTo("item_equipped"), "equipped gear keeps its last unit");
            Assert.That(utility[0].Drop(1).Allowed, Is.True);
            Assert.That(utility[1].Chip, Is.Empty);

            Assert.That(source.BuildEntries("favor").Select(e => e.Key), Is.EqualTo(new[] { "old_tonic" }), "legacy keys map like the bag");
            Assert.That(utility[0].Stack, Is.SameAs(bag.stacks[1]), "bag rows bind the real stack");
        }

        [Test]
        public void Materials_OneRowPerFamilyAndGradeInCatalogOrder()
        {
            var state = new EquipmentState
            {
                materials = new[]
                {
                    new EquipmentMaterial { affinity = "mined", grade = "refined", quantity = 2 },
                    new EquipmentMaterial { affinity = "gas", grade = "pristine", quantity = 1 },
                    new EquipmentMaterial { affinity = "gas", grade = "raw", quantity = 5 },
                    new EquipmentMaterial { affinity = "gas", grade = "refined", quantity = 0 },
                },
            };
            var catalog = new EquipmentCatalog
            {
                families = new[]
                {
                    new EquipmentFamily { id = "gas", name = "Float Membrane" },
                    new EquipmentFamily { id = "mined", name = "Ore Flake" },
                },
            };
            var source = new MaterialsCategorySource(() => state, () => catalog);

            List<InventoryEntry> rows = source.BuildEntries(InventoryCategoryKeys.Materials);

            Assert.That(rows.Select(e => e.DisplayName), Is.EqualTo(new[]
            {
                "Float Membrane · Raw", "Float Membrane · Pristine", "Ore Flake · Refined",
            }));
            Assert.That(rows[0].Quantity, Is.EqualTo(5));
            Assert.That(rows[1].GradeRank, Is.EqualTo(3));
            Assert.That(rows[1].Drop(1).HoldToConfirm, Is.True, "Pristine needs a hold");
            Assert.That(rows[0].Drop(2).HoldToConfirm, Is.False);
            InventoryDiscardRequest request = rows[0].DropRequest(2);
            Assert.That(request.Kind, Is.EqualTo(InventoryDiscardKind.Material));
            Assert.That(request.Affinity, Is.EqualTo("gas"));
            Assert.That(request.Grade, Is.EqualTo("raw"));
            Assert.That(request.Quantity, Is.EqualTo(2));
        }

        [Test]
        public void Cosmetics_WornPiecesFirstThenCoreCosmeticsForReference()
        {
            var state = new EquipmentState
            {
                items = new[]
                {
                    new EquipmentInstance { instance_id = "spare", definition_id = "tidebound_headband", slot = "head" },
                    new EquipmentInstance { instance_id = "coat", definition_id = "courier_jacket", slot = "body", equipped = true },
                    new EquipmentInstance { instance_id = "cap", definition_id = "apprentices_cap", slot = "head", equipped = true },
                    new EquipmentInstance { instance_id = "editing", definition_id = "signal_visor", slot = "head" },
                },
                recipes = new[]
                {
                    new EquipmentRecipe { definition_id = "apprentices_cap", display_name = "Apprentice's Cap", rarity = "common" },
                    new EquipmentRecipe { definition_id = "signal_visor", display_name = "Signal Visor", rarity = "rare" },
                },
                pending_edits = new[] { new EquipmentCommand { action = "modify", instance_id = "editing" } },
            };
            var bag = new InventorySnapshot
            {
                stacks = new List<MenuInventoryItemStack>
                {
                    new MenuInventoryItemStack
                    {
                        itemId = "relic_scarf", quantity = 1, categoryKey = "cosmetic", coreAssetId = "CoreAsset111",
                        ownershipKind = PlayerItemOwnershipKind.CoreCollectible,
                    },
                },
            };
            var source = new CosmeticsCategorySource(() => state, new BagCategorySource(() => bag, _ => null, _ => false));

            List<InventoryEntry> rows = source.BuildEntries(PlayerItemCategoryKeys.Cosmetic);

            Assert.That(rows.Select(e => e.Key), Is.EqualTo(new[]
            {
                "wearable:cap", "wearable:coat", "wearable:spare", "wearable:editing", "relic_scarf",
            }));
            Assert.That(rows[0].DisplayName, Is.EqualTo("Apprentice's Cap"));
            Assert.That(rows[2].DisplayName, Is.EqualTo("Tidebound Headband"), "no recipe yet: a readable fallback");
            Assert.That(rows[0].Drop(1).Error, Is.EqualTo("item_equipped"));
            Assert.That(rows[3].Drop(1).Error, Is.EqualTo("equipment_craft_pending"));
            Assert.That(rows[2].Drop(1).Allowed, Is.True);
            Assert.That(rows[4].InspectOnly, Is.True);
            Assert.That(rows[4].Chip, Is.EqualTo(InventoryEntry.ChipCore));
            Assert.That(rows[4].Drop(1).Error, Is.EqualTo("item_not_discardable"));
            Assert.That(rows[2].DropRequest(1).InstanceId, Is.EqualTo("spare"));
        }

        [Test]
        public void Moves_KnownFirstThenLoadoutThenStamped()
        {
            var moves = new MoveInventorySnapshot
            {
                moves = new List<MenuMoveItem>
                {
                    new MenuMoveItem { moveItemId = "m-stamped", moveId = "aqua_jet", tier = MoveTier.Stamped },
                    new MenuMoveItem { moveItemId = "m-slotted", moveId = "kindling", tier = MoveTier.Known, equippedChainlingId = "ling", equippedSlot = 1 },
                    new MenuMoveItem { moveItemId = "m-zap", moveId = "zap", tier = MoveTier.Known },
                    new MenuMoveItem { moveItemId = "m-bash", moveId = "bash", tier = MoveTier.Known },
                },
            };
            var source = new MovesCategorySource(() => moves, id => id == "zap" ? "Static Zap" : "");

            List<InventoryEntry> rows = source.BuildEntries(InventoryCategoryKeys.Moves);

            Assert.That(rows.Select(e => e.DisplayName), Is.EqualTo(new[] { "Bash", "Static Zap", "Kindling", "Aqua Jet" }));
            Assert.That(rows.Select(e => e.Chip), Is.EqualTo(new[]
            {
                InventoryEntry.ChipKnown, InventoryEntry.ChipKnown, InventoryEntry.ChipInLoadout, InventoryEntry.ChipStamped,
            }));
            Assert.That(rows[0].Drop(1).Allowed, Is.True);
            Assert.That(rows[2].Drop(1).Error, Is.EqualTo("move_equipped"));
            Assert.That(rows[3].Drop(1).Error, Is.EqualTo("move_on_chain"));
            Assert.That(rows[0].DropRequest(1).MoveItemId, Is.EqualTo("m-bash"));
        }

        [Test]
        public void CategoryCatalog_DefaultsAddUtilityAndMovesAndHideALockedWorkbench()
        {
            List<string> locked = InventoryCategoryCatalogSO.VisibleKeys(null, workbenchUnlocked: false);
            List<string> unlocked = InventoryCategoryCatalogSO.VisibleKeys(null, workbenchUnlocked: true);

            Assert.That(locked, Does.Contain(PlayerItemCategoryKeys.Utility));
            Assert.That(locked, Does.Contain(InventoryCategoryKeys.Moves));
            Assert.That(locked, Does.Not.Contain(InventoryCategoryKeys.Workbench));
            Assert.That(unlocked.Last(), Is.EqualTo(InventoryCategoryKeys.Workbench));
            Assert.That(InventoryCategoryCatalogSO.LabelFor(null, "cosmetic"), Is.EqualTo("Cosmetics"));
            Assert.That(InventoryCategoryCatalogSO.SourceFor(null, "materials"), Is.EqualTo(InventoryCategorySourceKind.Materials));
            Assert.That(InventoryCategoryCatalogSO.SourceFor(null, "clarity"), Is.EqualTo(InventoryCategorySourceKind.Bag));
        }

        [Test]
        public void GradeStyle_RanksLabelsAndPaletteInks()
        {
            string[] grades = { "raw", "refined", "pristine", "resonant" };
            for (int i = 0; i < grades.Length; i++)
            {
                Assert.That(EquipmentGradeStyle.Rank(grades[i]), Is.EqualTo(i + 1));
                Assert.That(Resurrect64Palette.Contains(EquipmentGradeStyle.ScreenInk(grades[i])), Is.True, grades[i] + " screen ink");
                Assert.That(Resurrect64Palette.Contains(EquipmentGradeStyle.PaperInk(grades[i])), Is.True, grades[i] + " paper ink");
            }

            Assert.That(EquipmentGradeStyle.Label("PRISTINE"), Is.EqualTo("Pristine"));
            Assert.That(EquipmentGradeStyle.Rank("mythic"), Is.EqualTo(0));
            Assert.That((Color)EquipmentGradeStyle.ScreenInk("refined"), Is.EqualTo((Color)new Color32(0x1E, 0xBC, 0x73, 0xFF)));
        }
    }
}
