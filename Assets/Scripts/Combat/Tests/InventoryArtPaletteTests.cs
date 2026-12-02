using System.Collections.Generic;
using System.IO;
using NUnit.Framework;
using UnityEngine;

namespace Chainbound.Combat.Tests
{
    /// <summary>
    /// Inventory art contract: item, material and wearable portraits are 64×64 and every opaque pixel is a Resurrect 64
    /// colour. Soft edge and shadow pixels (partly transparent) are allowed. Folders that don't exist yet are skipped.
    /// Grade overlays share the 64×64 portrait grid; every catalog material family and grade has its art.
    /// </summary>
    public sealed class InventoryArtPaletteTests
    {
        private const string InventoryArtRoot = "Assets/Sprites/UI/PlayerMenu/Inventory";
        private const string GradeArtFolder = InventoryArtRoot + "/Materials/Grades";

        private static readonly string[] PortraitFolders =
        {
            InventoryArtRoot + "/Items",
            InventoryArtRoot + "/Materials",
            InventoryArtRoot + "/Wearables",
        };

        [Test]
        public void InventoryPortraits_Are64PixelsOnTheResurrect64Palette()
        {
            var problems = new List<string>();
            int checkedCount = 0;
            foreach (string folder in PortraitFolders)
            {
                if (!Directory.Exists(folder))
                    continue;

                // Top level only: Items/row_item_categories holds the 18×18 row glyphs.
                foreach (string path in Directory.GetFiles(folder, "*.png", SearchOption.TopDirectoryOnly))
                {
                    checkedCount++;
                    string problem = Inspect(path);
                    if (problem != null)
                        problems.Add(problem);
                }
            }

            Assert.That(checkedCount, Is.GreaterThan(0), "The item portraits exist.");
            Assert.That(problems, Is.Empty, string.Join("\n", problems));
        }

        [Test]
        public void MaterialGradeArt_IsOnTheResurrect64Palette()
        {
            Assert.That(Directory.Exists(GradeArtFolder), Is.True, GradeArtFolder + " exists.");
            var problems = new List<string>();
            foreach (string path in Directory.GetFiles(GradeArtFolder, "*.png", SearchOption.TopDirectoryOnly))
            {
                // Overlays share the portrait grid; the pip is a small glyph repeated once per grade step.
                bool overlay = !Path.GetFileNameWithoutExtension(path).EndsWith("_pip");
                string problem = Inspect(path, overlay ? 64 : 0);
                if (problem != null)
                    problems.Add(problem);
            }

            Assert.That(problems, Is.Empty, string.Join("\n", problems));
        }

        [Test]
        public void EquipmentCatalog_EveryMaterialFamilyAndGradeHasArt()
        {
            TextAsset catalog = Resources.Load<TextAsset>("Equipment/Catalog");
            Assume.That(catalog, Is.Not.Null, "The equipment catalog is not in this checkout.");

            CatalogIds ids = JsonUtility.FromJson<CatalogIds>(catalog.text);
            Assert.That(ids.families, Is.Not.Empty, "The catalog lists material families.");
            Assert.That(ids.grades, Is.Not.Empty, "The catalog lists material grades.");

            var missing = new List<string>();
            foreach (CatalogId family in ids.families)
            {
                string path = InventoryArtRoot + "/Materials/material_" + family.id + ".png";
                if (!File.Exists(path))
                    missing.Add(path);
            }

            foreach (CatalogId grade in ids.grades)
            {
                string path = GradeArtFolder + "/grade_" + grade.id + ".png";
                if (!File.Exists(path))
                    missing.Add(path);
            }

            if (!File.Exists(GradeArtFolder + "/grade_pip.png"))
                missing.Add(GradeArtFolder + "/grade_pip.png");

            Assert.That(missing, Is.Empty, "Missing art (tools/art/draft_material_art.py drafts it):\n" +
                                           string.Join("\n", missing));
        }

        /// <summary>Null when the PNG is fine. <paramref name="size"/> 0 accepts any size.</summary>
        private static string Inspect(string path, int size = 64)
        {
            var texture = new Texture2D(2, 2, TextureFormat.RGBA32, false);
            try
            {
                if (!texture.LoadImage(File.ReadAllBytes(path)))
                    return path + ": not a readable PNG";
                if (size > 0 && (texture.width != size || texture.height != size))
                    return path + ": " + texture.width + "×" + texture.height + ", expected " + size + "×" + size;

                Color32[] pixels = texture.GetPixels32();
                for (int i = 0; i < pixels.Length; i++)
                {
                    Color32 pixel = pixels[i];
                    if (pixel.a == 255 && !Resurrect64Palette.Contains(pixel))
                        return path + ": off-palette colour #" + ColorUtility.ToHtmlStringRGB(pixel) +
                               " at (" + (i % texture.width) + ", " + (i / texture.width) + ")";
                }

                return null;
            }
            finally
            {
                Object.DestroyImmediate(texture);
            }
        }

        [System.Serializable]
        private sealed class CatalogIds
        {
            public CatalogId[] families;
            public CatalogId[] grades;
        }

        [System.Serializable]
        private sealed class CatalogId
        {
            public string id;
        }
    }
}
