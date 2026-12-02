using System.Collections.Generic;
using System.IO;
using NUnit.Framework;
using SignalJam.UI.MenuNavigation;
using TMPro;
using UnityEditor;
using UnityEngine;

namespace Chainbound.Combat.Tests
{
    /// <summary>
    /// The shipped presentation data covers the shipped equipment catalog: every wearable has its baked icon, every
    /// family a portrait and an inline spoils sprite, every grade an overlay. Icons are baked offline
    /// (tools/equipment/bake_appearance.py), so this checks the bake's output rather than a C# baker.
    /// </summary>
    public sealed class EquipmentPresentationCatalogTests
    {
        private const string CatalogPath = "Assets/Data/UI/EquipmentPresentationCatalog.asset";
        private const string AtlasPath = "Assets/Sprites/UI/PlayerMenu/Inventory/Materials/Atlas/material_icons_atlas.png";

        [System.Serializable]
        private sealed class RecipeList
        {
            public EquipmentRecipe[] recipes;
        }

        private static string CatalogJson()
        {
            var json = Resources.Load<TextAsset>("Equipment/Catalog");
            Assert.That(json, Is.Not.Null, "Resources/Equipment/Catalog.json");
            return json.text;
        }

        private static EquipmentCatalog Equipment() => JsonUtility.FromJson<EquipmentCatalog>(CatalogJson());

        /// <summary>The wearable definitions: the catalog's recipes (EquipmentCatalog doesn't map them).</summary>
        private static EquipmentRecipe[] Wearables()
        {
            EquipmentRecipe[] recipes = JsonUtility.FromJson<RecipeList>(CatalogJson()).recipes;
            Assert.That(recipes, Is.Not.Null.And.Not.Empty, "the catalog lists its wearables");
            return recipes;
        }

        private static EquipmentPresentationCatalogSO Presentation()
        {
            var catalog = AssetDatabase.LoadAssetAtPath<EquipmentPresentationCatalogSO>(CatalogPath);
            Assert.That(catalog, Is.Not.Null, CatalogPath);
            return catalog;
        }

        [Test]
        public void EveryWearable_HasABakedIcon()
        {
            EquipmentPresentationCatalogSO presentation = Presentation();
            var missing = new List<string>();
            foreach (EquipmentRecipe recipe in Wearables())
            {
                Sprite icon = presentation.WearableIcon(recipe.definition_id);
                if (icon == null || icon.rect.width != 64 || icon.rect.height != 64)
                    missing.Add(recipe.definition_id);
            }

            Assert.That(missing, Is.Empty, "Wearables without a 64×64 icon: " + string.Join(", ", missing));
        }

        [Test]
        public void EveryFamilyAndGrade_HasArt()
        {
            EquipmentPresentationCatalogSO presentation = Presentation();
            EquipmentCatalog equipment = Equipment();
            foreach (EquipmentFamily family in equipment.families)
                Assert.That(presentation.FamilyPortrait(family.id), Is.Not.Null, "portrait for " + family.id);
            foreach (EquipmentGrade grade in equipment.grades)
                Assert.That(presentation.GradeOverlay(grade.id), Is.Not.Null, "overlay for " + grade.id);
            Assert.That(presentation.GradePip, Is.Not.Null, "the pip the rows tint");
        }

        [Test]
        public void SpoilsIcons_CoverEveryFamilyOnThePalette()
        {
            var icons = Resources.Load<TMP_SpriteAsset>(MaterialIconSprites.ResourcePath);
            Assert.That(icons, Is.Not.Null, "Resources/" + MaterialIconSprites.ResourcePath);
            foreach (EquipmentFamily family in Equipment().families)
            {
                string name = MaterialIconSprites.Name(family.id);
                Assert.That(icons.GetSpriteIndexFromName(name), Is.GreaterThanOrEqualTo(0), name + " in " + icons.name);
            }

            var atlas = new Texture2D(2, 2, TextureFormat.RGBA32, false);
            try
            {
                Assert.That(atlas.LoadImage(File.ReadAllBytes(AtlasPath)), Is.True, AtlasPath);
                int offPalette = 0;
                foreach (Color32 pixel in atlas.GetPixels32())
                {
                    if (pixel.a == 255 && !Resurrect64Palette.Contains(pixel))
                        offPalette++;
                }

                Assert.That(offPalette, Is.Zero, "the atlas copies the portraits' pixels exactly");
            }
            finally
            {
                Object.DestroyImmediate(atlas);
            }
        }
    }
}
