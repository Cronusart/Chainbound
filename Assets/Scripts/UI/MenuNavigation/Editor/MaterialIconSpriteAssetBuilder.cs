#if UNITY_EDITOR
using System.Collections.Generic;
using System.IO;
using Chainbound.Combat;
using TMPro;
using UnityEditor;
using UnityEngine;
using UnityEngine.TextCore;

namespace SignalJam.UI.MenuNavigation.Editor
{
    /// <summary>
    /// Packs the material family portraits (EquipmentPresentationCatalog) into one atlas and a TMP sprite asset, so
    /// rich text can draw a material inline: <c>&lt;sprite="MaterialIcons" name="material_gas"&gt;</c> in the
    /// post-battle spoils. Both outputs are generated: re-run after refining a portrait under the same name.
    /// Only the atlas and the sprite asset are written (never <c>AssetDatabase.SaveAssets</c>).
    /// </summary>
    public static class MaterialIconSpriteAssetBuilder
    {
        public const string CatalogPath = "Assets/Data/UI/EquipmentPresentationCatalog.asset";
        public const string AtlasPath = "Assets/Sprites/UI/PlayerMenu/Inventory/Materials/Atlas/material_icons_atlas.png";
        public const string SpriteAssetPath = "Assets/Resources/" + MaterialIconSprites.ResourcePath + ".asset";

        private const int Columns = 4;
        private const int Padding = 2;

        [MenuItem("Tools/Chainbound/UI/Player Menu Dev/Rebuild Material Icon Sprite Asset", priority = 62)]
        public static void RebuildMenu()
        {
            if (File.Exists(SpriteAssetPath) &&
                !EditorUtility.DisplayDialog(
                    "Rebuild material icons",
                    "Regenerate " + AtlasPath + " and " + SpriteAssetPath + " from the family portraits?",
                    "Rebuild",
                    "Cancel"))
            {
                return;
            }

            Debug.Log("[MaterialIconSpriteAssetBuilder] " + Rebuild());
        }

        public static string Rebuild()
        {
            var catalog = AssetDatabase.LoadAssetAtPath<EquipmentPresentationCatalogSO>(CatalogPath);
            if (catalog == null)
                return "Missing " + CatalogPath;

            var names = new List<string>();
            var portraits = new List<Texture2D>();
            int cell = 0;
            foreach (EquipmentPresentationCatalogSO.FamilyArt art in catalog.Families)
            {
                if (art == null || art.portrait == null || string.IsNullOrWhiteSpace(art.affinity))
                    continue;
                // Read the PNG itself: the imported texture isn't readable, and the file keeps its exact pixels.
                var source = new Texture2D(2, 2, TextureFormat.RGBA32, false);
                if (!source.LoadImage(File.ReadAllBytes(AssetDatabase.GetAssetPath(art.portrait))))
                    return "Unreadable portrait for " + art.affinity;
                names.Add(MaterialIconSprites.Name(art.affinity));
                portraits.Add(source);
                cell = Mathf.Max(cell, Mathf.Max(source.width, source.height));
            }

            if (portraits.Count == 0)
                return "No family portraits in " + CatalogPath;

            int stride = cell + Padding * 2;
            int rows = (portraits.Count + Columns - 1) / Columns;
            var atlas = new Texture2D(Columns * stride, rows * stride, TextureFormat.RGBA32, false);
            var clear = new Color32[atlas.width * atlas.height];
            atlas.SetPixels32(clear);
            var rects = new List<Rect>();
            for (int i = 0; i < portraits.Count; i++)
            {
                Texture2D source = portraits[i];
                int x = (i % Columns) * stride + Padding;
                int y = (rows - 1 - i / Columns) * stride + Padding; // the first row sits at the top
                atlas.SetPixels32(x, y, source.width, source.height, source.GetPixels32());
                rects.Add(new Rect(x, y, source.width, source.height));
                Object.DestroyImmediate(source);
            }

            atlas.Apply(false, false);
            Directory.CreateDirectory(Path.GetDirectoryName(AtlasPath));
            File.WriteAllBytes(AtlasPath, atlas.EncodeToPNG());
            Object.DestroyImmediate(atlas);
            AssetDatabase.ImportAsset(AtlasPath, ImportAssetOptions.ForceSynchronousImport);
            ConfigureAtlasImport();
            var sheet = AssetDatabase.LoadAssetAtPath<Texture2D>(AtlasPath);
            if (sheet == null)
                return "Atlas import failed at " + AtlasPath;

            WriteSpriteAsset(sheet, names, rects);
            return $"{names.Count} material icons → {SpriteAssetPath}";
        }

        private static void ConfigureAtlasImport()
        {
            var importer = (TextureImporter)AssetImporter.GetAtPath(AtlasPath);
            importer.textureType = TextureImporterType.Default;
            importer.alphaIsTransparency = true;
            importer.mipmapEnabled = false;
            importer.filterMode = FilterMode.Point;
            importer.wrapMode = TextureWrapMode.Clamp;
            importer.npotScale = TextureImporterNPOTScale.None;
            importer.textureCompression = TextureImporterCompression.Uncompressed;
            importer.sRGBTexture = true;
            importer.SaveAndReimport();
        }

        private static void WriteSpriteAsset(Texture2D sheet, List<string> names, List<Rect> rects)
        {
            var asset = AssetDatabase.LoadAssetAtPath<TMP_SpriteAsset>(SpriteAssetPath);
            if (asset == null)
            {
                Directory.CreateDirectory(Path.GetDirectoryName(SpriteAssetPath));
                asset = ScriptableObject.CreateInstance<TMP_SpriteAsset>();
                AssetDatabase.CreateAsset(asset, SpriteAssetPath);
                // Current data layout; an empty version would make TMP "upgrade" the tables away on load.
                var serialized = new SerializedObject(asset);
                serialized.FindProperty("m_Version").stringValue = "1.1.0";
                serialized.ApplyModifiedPropertiesWithoutUndo();
            }

            asset.hashCode = TMP_TextUtilities.GetSimpleHashCode(asset.name);
            asset.spriteSheet = sheet;
            asset.spriteGlyphTable.Clear();
            asset.spriteCharacterTable.Clear();
            for (int i = 0; i < names.Count; i++)
            {
                Rect rect = rects[i];
                // Sits like a capital letter dipping a little under the baseline, with a gap before the words.
                var glyph = new TMP_SpriteGlyph
                {
                    index = (uint)i,
                    metrics = new GlyphMetrics(rect.width, rect.height, 0f, rect.height * 0.84f, rect.width + rect.width * 0.2f),
                    glyphRect = new GlyphRect(rect),
                    scale = 1.2f,
                };
                asset.spriteGlyphTable.Add(glyph);
                asset.spriteCharacterTable.Add(new TMP_SpriteCharacter(0xFFFE, glyph) { name = names[i], scale = 1f });
            }

            if (asset.material == null)
            {
                var material = new Material(Shader.Find("TextMeshPro/Sprite")) { name = asset.name + " Material" };
                AssetDatabase.AddObjectToAsset(material, asset);
                asset.material = material;
            }

            asset.material.SetTexture(ShaderUtilities.ID_MainTex, sheet);
            asset.UpdateLookupTables();
            EditorUtility.SetDirty(asset.material);
            EditorUtility.SetDirty(asset);
            AssetDatabase.SaveAssetIfDirty(asset);
        }
    }
}
#endif
