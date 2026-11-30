using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using Chainbound.Combat;
using TMPro;
using UnityEditor;
using UnityEngine;

/// <summary>
/// Authors the targeting arrows into Combat2Battlefield and the HUD effect arrows into CombatBattleCanvas,
/// and sets pixel-art import settings on the arrow / matchup flipbook frames.
/// Safe to re-run: existing objects are reused, not duplicated.
/// Run with: unity command run_script --file AgentScripts/AuthorTargetIndicators.cs --entry AuthorTargetIndicators.Main
/// Results: Temp/author_target_indicators.txt
/// </summary>
public static class AuthorTargetIndicators
{
    private const string OutputPath = "Temp/author_target_indicators.txt";
    private const string BattlefieldPath = "Assets/Prefabs/Combat/Combat2Battlefield.prefab";
    private const string CanvasPath = "Assets/Prefabs/Combat/CombatBattleCanvas.prefab";
    private const string TargetingDir = "Assets/Sprites/UI/Combat/Targeting";
    private const string MatchupDir = "Assets/Sprites/UI/Combat/Status_Indicators";
    private const string GlyphDir = "Assets/Resources/Combat/EffectGlyphs";
    private const string PopupLayer = "CombatPopup";

    // Chainling quads are 5 units for 64 px under a 1.2-scale Billboard: 0.09375 world units per art pixel.
    // At the frames' 100 PPU that is a 9.375 scale, so arrows land on the Chainlings' pixel grid.
    private const float PixelWorld = 5f * 1.2f / 64f;
    private const float PixelScale = PixelWorld * 100f;
    private const float ArrowHeightPx = 12f;
    private const float MatchupHeightPx = 7f;
    private const float GapPx = 2f;
    // PopUpAnchor sits at y 6 inside the head; the sprite top is ~6.4. Arrow base just above that.
    private static readonly Vector3 AnchorLocalPosition = new Vector3(0f, 6.6f, -0.2f);

    public static string Main()
    {
        EditorApplication.delayCall += Run;
        return "queued -> " + OutputPath;
    }

    // Synchronous steps for when the Editor is unfocused and delayCall never ticks. Each fits the
    // pipeline's 5 s budget; run Frames until it reports 0 left, then Glyphs, Battlefield, Canvas.
    private const int FrameBatch = 8;

    public static string Frames() => Step(log => ConfigureFrameImports(log, FrameBatch));
    public static string Glyphs() => Step(ConfigureGlyphImports);
    public static string Battlefield() => Step(AuthorBattlefield);
    public static string Canvas() => Step(AuthorCanvas);

    private static string Step(Action<StringBuilder> step)
    {
        var log = new StringBuilder();
        try
        {
            step(log);
        }
        catch (Exception e)
        {
            log.AppendLine("FAILED: " + e);
        }
        return log.ToString();
    }

    private static void Run()
    {
        var log = new StringBuilder();
        try
        {
            ConfigureFrameImports(log);
            ConfigureGlyphImports(log);
            AuthorBattlefield(log);
            AuthorCanvas(log);
            log.AppendLine("DONE");
        }
        catch (Exception e)
        {
            log.AppendLine("FAILED: " + e);
        }
        File.WriteAllText(OutputPath, log.ToString());
    }

    private static void ConfigureFrameImports(StringBuilder log) => ConfigureFrameImports(log, int.MaxValue);

    private static void ConfigureFrameImports(StringBuilder log, int maxChanges)
    {
        int changed = 0;
        int remaining = 0;
        foreach (string guid in AssetDatabase.FindAssets("t:Texture2D", new[] { TargetingDir, MatchupDir }))
        {
            string path = AssetDatabase.GUIDToAssetPath(guid);
            var importer = AssetImporter.GetAtPath(path) as TextureImporter;
            if (importer == null)
                continue;

            var settings = new TextureImporterSettings();
            importer.ReadTextureSettings(settings);
            bool dirty = importer.textureType != TextureImporterType.Sprite ||
                         importer.spriteImportMode != SpriteImportMode.Single ||
                         settings.spriteAlignment != (int)SpriteAlignment.BottomCenter ||
                         importer.filterMode != FilterMode.Point ||
                         importer.textureCompression != TextureImporterCompression.Uncompressed ||
                         importer.mipmapEnabled ||
                         !Mathf.Approximately(importer.spritePixelsPerUnit, 100f);
            if (!dirty)
                continue;
            if (changed >= maxChanges)
            {
                remaining++;
                continue;
            }

            importer.textureType = TextureImporterType.Sprite;
            importer.spriteImportMode = SpriteImportMode.Single;
            importer.ReadTextureSettings(settings);
            settings.spriteAlignment = (int)SpriteAlignment.BottomCenter;
            settings.spritePivot = new Vector2(0.5f, 0f);
            importer.SetTextureSettings(settings);
            importer.filterMode = FilterMode.Point;
            importer.textureCompression = TextureImporterCompression.Uncompressed;
            importer.mipmapEnabled = false;
            importer.spritePixelsPerUnit = 100f;
            importer.SaveAndReimport();
            changed++;
        }
        log.AppendLine($"frame imports updated: {changed}, left: {remaining}");
    }

    private static void ConfigureGlyphImports(StringBuilder log)
    {
        foreach (string name in new[] { "effect_arrow", "effect_shield" })
        {
            string path = $"{GlyphDir}/{name}.png";
            var importer = AssetImporter.GetAtPath(path) as TextureImporter;
            if (importer == null || importer.textureType == TextureImporterType.Sprite)
                continue;
            importer.textureType = TextureImporterType.Sprite;
            importer.spriteImportMode = SpriteImportMode.Single;
            importer.alphaIsTransparency = true;
            importer.mipmapEnabled = false;
            importer.SaveAndReimport();
            log.AppendLine($"glyph import -> Sprite: {path}");
        }
    }

    private static Sprite[] LoadFrames(string folder, string prefix)
    {
        var frames = new Sprite[8];
        for (int i = 0; i < frames.Length; i++)
        {
            string path = $"{folder}/{prefix}/{prefix}{i + 1}.png";
            frames[i] = AssetDatabase.LoadAssetAtPath<Sprite>(path);
            if (frames[i] == null)
                throw new InvalidOperationException("Missing sprite " + path);
        }
        return frames;
    }

    private static void AuthorBattlefield(StringBuilder log)
    {
        int layer = LayerMask.NameToLayer(PopupLayer);
        GameObject root = PrefabUtility.LoadPrefabContents(BattlefieldPath);
        try
        {
            // Per-slot anchor: move these in the prefab to raise or lower one slot's arrow.
            foreach (Combat2ChainlingView view in root.GetComponentsInChildren<Combat2ChainlingView>(true))
            {
                Transform visualRoot = view.VisualRootTransform;
                Transform anchor = visualRoot.Find("TargetIndicatorAnchor");
                if (anchor == null)
                {
                    anchor = new GameObject("TargetIndicatorAnchor").transform;
                    anchor.SetParent(visualRoot, false);
                    anchor.localPosition = AnchorLocalPosition;
                    anchor.gameObject.layer = visualRoot.gameObject.layer;
                }
                var viewSo = new SerializedObject(view);
                viewSo.FindProperty("targetIndicatorAnchor").objectReferenceValue = anchor;
                viewSo.ApplyModifiedPropertiesWithoutUndo();
                log.AppendLine($"anchor: {view.name}/{visualRoot.name}/TargetIndicatorAnchor {anchor.localPosition}");
            }

            Transform indicatorsTf = root.transform.Find("TargetIndicators");
            if (indicatorsTf == null)
            {
                indicatorsTf = new GameObject("TargetIndicators").transform;
                indicatorsTf.SetParent(root.transform, false);
            }
            SetLayer(indicatorsTf.gameObject, layer);
            if (!indicatorsTf.TryGetComponent(out CombatTargetIndicatorPresenter presenter))
                presenter = indicatorsTf.gameObject.AddComponent<CombatTargetIndicatorPresenter>();

            CombatTargetIndicatorView template = BuildTemplate(indicatorsTf, layer);

            Sprite[] red = LoadFrames(TargetingDir, "red_arrow");
            var so = new SerializedObject(presenter);
            so.FindProperty("template").objectReferenceValue = template;
            SetArray(so, "damageArrowFrames", red);
            SetArray(so, "healArrowFrames", LoadFrames(TargetingDir, "green_arrow"));
            SetArray(so, "utilityArrowFrames", LoadFrames(TargetingDir, "yellow_arrow"));
            SetArray(so, "splashArrowFrames", LoadFrames(TargetingDir, "ghost_arrow"));
            SetArray(so, "strongMatchupFrames", LoadFrames(MatchupDir, "strong_indicator"));
            SetArray(so, "weakMatchupFrames", LoadFrames(MatchupDir, "weak_indicator"));
            so.ApplyModifiedPropertiesWithoutUndo();

            var arrow = template.transform.Find("Motion/Arrow").GetComponent<SpriteRenderer>();
            arrow.sprite = red[0];
            var matchup = template.transform.Find("Motion/MatchupRoot/Matchup").GetComponent<SpriteRenderer>();
            matchup.sprite = LoadFrames(MatchupDir, "strong_indicator")[0];

            var battlefield = root.GetComponentInChildren<Combat2BattlefieldPresenter>(true);
            if (battlefield != null)
            {
                var bfSo = new SerializedObject(battlefield);
                bfSo.FindProperty("targetIndicators").objectReferenceValue = presenter;
                bfSo.ApplyModifiedPropertiesWithoutUndo();
                log.AppendLine("battlefield presenter wired: " + battlefield.name);
            }
            else
            {
                log.AppendLine("WARN: no Combat2BattlefieldPresenter in prefab; runtime lookup will find TargetIndicators.");
            }

            PrefabUtility.SaveAsPrefabAsset(root, BattlefieldPath);
            log.AppendLine("saved " + BattlefieldPath);
        }
        finally
        {
            PrefabUtility.UnloadPrefabContents(root);
        }
    }

    /// <summary>
    /// Template
    ///   Motion                (animated: open drop, confirm hop)
    ///     Arrow               (bottom-centre pivot on the anchor)
    ///     MatchupRoot         (pops in after the arrow)
    ///       Matchup
    ///       BreakLabel        (placeholder TMP until the pixel font)
    /// </summary>
    private static CombatTargetIndicatorView BuildTemplate(Transform parent, int layer)
    {
        Transform existing = parent.Find("Template");
        if (existing != null)
            UnityEngine.Object.DestroyImmediate(existing.gameObject);

        var templateGo = new GameObject("Template");
        templateGo.transform.SetParent(parent, false);
        Transform motion = Child("Motion", templateGo.transform, Vector3.zero);

        Transform arrowTf = Child("Arrow", motion, Vector3.zero);
        arrowTf.localScale = Vector3.one * PixelScale;
        var arrow = arrowTf.gameObject.AddComponent<SpriteRenderer>();
        arrow.sortingOrder = 400;

        Transform matchupRoot = Child("MatchupRoot", motion, new Vector3(0f, (ArrowHeightPx + GapPx) * PixelWorld, 0f));
        Transform matchupTf = Child("Matchup", matchupRoot, Vector3.zero);
        matchupTf.localScale = Vector3.one * PixelScale;
        var matchup = matchupTf.gameObject.AddComponent<SpriteRenderer>();
        matchup.sortingOrder = 401;

        // TextMeshPro needs a RectTransform; adding it to a plain Transform would replace (destroy) that Transform.
        var labelGo = new GameObject("BreakLabel", typeof(RectTransform));
        Transform labelTf = labelGo.transform;
        labelTf.SetParent(matchupRoot, false);
        labelTf.localPosition = new Vector3(0f, (MatchupHeightPx + GapPx) * PixelWorld + 0.3f, 0f);
        var label = labelGo.AddComponent<TextMeshPro>();
        label.text = "BREAK";
        label.fontSize = 5f;
        label.fontStyle = FontStyles.Bold;
        label.alignment = TextAlignmentOptions.Center;
        label.textWrappingMode = TextWrappingModes.NoWrap;
        label.color = new Color32(0xFF, 0xE2, 0x6B, 0xFF);
        label.outlineWidth = 0.22f;
        label.outlineColor = new Color32(10, 12, 16, 255);
        label.rectTransform.sizeDelta = new Vector2(4f, 1f);
        label.renderer.sortingOrder = 402;
        labelTf.gameObject.SetActive(false);

        var view = templateGo.AddComponent<CombatTargetIndicatorView>();
        var so = new SerializedObject(view);
        so.FindProperty("motion").objectReferenceValue = motion;
        so.FindProperty("arrow").objectReferenceValue = arrow;
        so.FindProperty("matchupRoot").objectReferenceValue = matchupRoot;
        so.FindProperty("matchup").objectReferenceValue = matchup;
        so.FindProperty("breakLabel").objectReferenceValue = label;
        so.ApplyModifiedPropertiesWithoutUndo();

        SetLayer(templateGo, layer);
        templateGo.SetActive(false);
        return view;
    }

    private static void AuthorCanvas(StringBuilder log)
    {
        Sprite buff = AssetDatabase.LoadAssetAtPath<Sprite>($"{GlyphDir}/effect_arrow.png");
        Sprite shield = AssetDatabase.LoadAssetAtPath<Sprite>($"{GlyphDir}/effect_shield.png");
        if (buff == null || shield == null)
            throw new InvalidOperationException("Effect glyph sprites did not import as Sprite.");

        GameObject root = PrefabUtility.LoadPrefabContents(CanvasPath);
        try
        {
            HudCardView[] cards = root.GetComponentsInChildren<HudCardView>(true);
            // Some cards are sized by a parent layout only at runtime (0x0 here); build all four from
            // the largest authored card so they match.
            Vector2 referenceSize = Vector2.zero;
            foreach (HudCardView card in cards)
            {
                Vector2 size = ((RectTransform)card.transform).rect.size;
                if (size.x * size.y > referenceSize.x * referenceSize.y)
                    referenceSize = size;
            }
            log.AppendLine($"reference card size {referenceSize}");

            foreach (HudCardView card in cards)
            {
                Transform stale = card.transform.Find(HudCardEffectArrowsView.DefaultObjectName);
                bool existed = stale != null;
                if (stale != null)
                    UnityEngine.Object.DestroyImmediate(stale.gameObject);

                var cardSo = new SerializedObject(card);
                var nameText = cardSo.FindProperty("nameText").objectReferenceValue as TMP_Text;
                var go = new GameObject(HudCardEffectArrowsView.DefaultObjectName, typeof(RectTransform));
                go.layer = card.gameObject.layer;
                go.transform.SetParent(card.transform, false);
                var arrows = go.AddComponent<HudCardEffectArrowsView>();
                arrows.BuildDefaultLayout(nameText != null ? nameText.font : null, referenceSize);
                var so = new SerializedObject(arrows);
                so.FindProperty("buffArrowSprite").objectReferenceValue = buff;
                so.FindProperty("shieldSprite").objectReferenceValue = shield;
                so.ApplyModifiedPropertiesWithoutUndo();
                cardSo.FindProperty("effectArrows").objectReferenceValue = arrows;
                cardSo.ApplyModifiedPropertiesWithoutUndo();
                log.AppendLine($"hud card {card.name}: {(existed ? "rebuilt" : "built")} EffectArrows, authored={arrows.IsAuthored}");
            }

            PrefabUtility.SaveAsPrefabAsset(root, CanvasPath);
            log.AppendLine("saved " + CanvasPath);
        }
        finally
        {
            PrefabUtility.UnloadPrefabContents(root);
        }
    }

    private static Transform Child(string name, Transform parent, Vector3 localPosition)
    {
        var tf = new GameObject(name).transform;
        tf.SetParent(parent, false);
        tf.localPosition = localPosition;
        return tf;
    }

    private static void SetArray(SerializedObject so, string field, Sprite[] sprites)
    {
        SerializedProperty prop = so.FindProperty(field);
        prop.arraySize = sprites.Length;
        for (int i = 0; i < sprites.Length; i++)
            prop.GetArrayElementAtIndex(i).objectReferenceValue = sprites[i];
    }

    private static void SetLayer(GameObject go, int layer)
    {
        if (layer < 0)
            return;
        foreach (Transform tf in go.GetComponentsInChildren<Transform>(true))
            tf.gameObject.layer = layer;
    }
}
