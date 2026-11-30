using System;
using System.Collections.Generic;
using System.Text;
using Chainbound.Combat;
using TMPro;
using UnityEditor;
using UnityEngine;
using UnityEngine.UI;

/// <summary>
/// Copies the effect-arrow Row and Details authored on one HUD card (default PlayerSlotA_HudCard) to every
/// other HUD card in CombatBattleCanvas, plus every setting on its EffectArrows component (sprites,
/// sizing, turns format, tweens, details). The source's templates are wired to their authored parts first
/// (tinted fill, outline, turns plate), so every copy carries the same wiring. Each card keeps its own
/// Details panel placement and padding (authored per card, mirrored on the enemy side).
/// Run with: unity command run_script --file AgentScripts/PropagateHudEffectRow.cs --entry PropagateHudEffectRow.Main
/// </summary>
public static class PropagateHudEffectRow
{
    private const string CanvasPath = "Assets/Prefabs/Combat/CombatBattleCanvas.prefab";
    private const string SourceCard = "PlayerSlotA_HudCard";
    private const string ArrowDir = "Assets/Sprites/UI/Combat/HUD_Cards/Status_Arrows";

    // Fields that point into a card's own hierarchy; remapped per card instead of copied.
    private static readonly HashSet<string> SkipFields = new HashSet<string>
    {
        "m_Script", "row", "cellTemplate", "overflowLabel", "details", "detailTemplate",
    };

    public static string Main()
    {
        var log = new StringBuilder();
        GameObject root = PrefabUtility.LoadPrefabContents(CanvasPath);
        try
        {
            HudCardView[] cards = root.GetComponentsInChildren<HudCardView>(true);
            HudCardView source = Array.Find(cards, c => c.name == SourceCard);
            if (source == null)
                return "FAILED: no " + SourceCard;
            HudCardEffectArrowsView sourceArrows = ArrowsOf(source);
            var sourceSo = new SerializedObject(sourceArrows);
            var sourceRow = (RectTransform)sourceSo.FindProperty("row").objectReferenceValue;
            var sourceCell = (HudCardEffectCellView)sourceSo.FindProperty("cellTemplate").objectReferenceValue;
            var sourceOverflow = (TMP_Text)sourceSo.FindProperty("overflowLabel").objectReferenceValue;
            var sourceDetails = (RectTransform)sourceSo.FindProperty("details").objectReferenceValue;
            var sourceDetail = (HudCardEffectCellView)sourceSo.FindProperty("detailTemplate").objectReferenceValue;
            if (sourceRow == null || sourceCell == null || sourceDetails == null || sourceDetail == null)
                return "FAILED: source row, details or a template is unassigned";

            // Settings the art needs, applied to the source so every card copies them.
            sourceSo.FindProperty("buffArrowSprite").objectReferenceValue = LoadSprite("statusarrow_up");
            sourceSo.FindProperty("debuffArrowSprite").objectReferenceValue = LoadSprite("statusarrow_down");
            sourceSo.FindProperty("buffArrowOutlineSprite").objectReferenceValue = LoadSprite("statusarrow_up_outline");
            sourceSo.FindProperty("debuffArrowOutlineSprite").objectReferenceValue = LoadSprite("statusarrow_down_outline");
            // Authored LayoutElement sizes win over the row-height sizing; no runtime outline on the turns text.
            sourceSo.FindProperty("sizeCellsToRowHeight").boolValue = false;
            sourceSo.FindProperty("turnsOutlineWidth").floatValue = 0f;
            // Details panels are placed and mirrored by hand on each card; runtime only fits their height.
            sourceSo.FindProperty("growDetailsTowardScreenCenter").boolValue = false;
            sourceSo.ApplyModifiedPropertiesWithoutUndo();
            log.AppendLine($"source {SourceCard}: arrows + outlines set, sizeCellsToRowHeight off, turns outline off, details placement authored");
            WireCellParts(sourceCell, sourceCell.transform, log);
            Transform detailArrowRoot = sourceDetail.transform.Find("Cell");
            WireCellParts(sourceDetail, detailArrowRoot != null ? detailArrowRoot : sourceDetail.transform, log);

            string cellPath = RelativePath(sourceRow, sourceCell.transform);
            string overflowPath = sourceOverflow != null ? RelativePath(sourceRow, sourceOverflow.transform) : null;
            string detailPath = RelativePath(sourceDetails, sourceDetail.transform);

            foreach (HudCardView card in cards)
            {
                if (card == source)
                    continue;
                HudCardEffectArrowsView arrows = ArrowsOf(card);
                var so = new SerializedObject(arrows);
                CopySettings(sourceSo, so);

                Transform rowCopy = ReplaceChild(arrows.transform, (RectTransform)so.FindProperty("row").objectReferenceValue, sourceRow);
                so.FindProperty("row").objectReferenceValue = rowCopy;
                so.FindProperty("cellTemplate").objectReferenceValue = rowCopy.Find(cellPath).GetComponent<HudCardEffectCellView>();
                so.FindProperty("overflowLabel").objectReferenceValue =
                    overflowPath != null ? rowCopy.Find(overflowPath).GetComponent<TMP_Text>() : null;

                // Each card's panel placement is authored by hand (mirrored on the enemy side): keep it,
                // and take only the rows/templates from the source.
                var oldDetails = (RectTransform)so.FindProperty("details").objectReferenceValue;
                PanelLayout? kept = oldDetails != null ? PanelLayout.Capture(oldDetails) : (PanelLayout?)null;
                Transform detailsCopy = ReplaceChild(arrows.transform, oldDetails, sourceDetails);
                kept?.Apply((RectTransform)detailsCopy);
                so.FindProperty("details").objectReferenceValue = detailsCopy;
                so.FindProperty("detailTemplate").objectReferenceValue = detailsCopy.Find(detailPath).GetComponent<HudCardEffectCellView>();
                so.ApplyModifiedPropertiesWithoutUndo();
                log.AppendLine($"{card.name}: Row + Details replaced from {SourceCard} (authored={arrows.IsAuthored})");
            }

            PrefabUtility.SaveAsPrefabAsset(root, CanvasPath);
            log.AppendLine("saved " + CanvasPath);
        }
        catch (Exception e)
        {
            log.AppendLine("FAILED: " + e);
        }
        finally
        {
            PrefabUtility.UnloadPrefabContents(root);
        }
        return log.ToString();
    }

    /// <summary>A Details panel's placement and its VerticalLayoutGroup padding/alignment.</summary>
    private struct PanelLayout
    {
        public Vector2 anchorMin, anchorMax, pivot, anchoredPosition, sizeDelta;
        public bool hasLayout;
        public RectOffset padding;
        public float spacing;
        public TextAnchor alignment;

        public static PanelLayout Capture(RectTransform rect)
        {
            var layout = new PanelLayout
            {
                anchorMin = rect.anchorMin, anchorMax = rect.anchorMax, pivot = rect.pivot,
                anchoredPosition = rect.anchoredPosition, sizeDelta = rect.sizeDelta,
            };
            if (rect.TryGetComponent(out VerticalLayoutGroup group))
            {
                layout.hasLayout = true;
                layout.padding = new RectOffset(group.padding.left, group.padding.right, group.padding.top, group.padding.bottom);
                layout.spacing = group.spacing;
                layout.alignment = group.childAlignment;
            }
            return layout;
        }

        public void Apply(RectTransform rect)
        {
            rect.anchorMin = anchorMin;
            rect.anchorMax = anchorMax;
            rect.pivot = pivot;
            rect.anchoredPosition = anchoredPosition;
            rect.sizeDelta = sizeDelta;
            if (hasLayout && rect.TryGetComponent(out VerticalLayoutGroup group))
            {
                group.padding = padding;
                group.spacing = spacing;
                group.childAlignment = alignment;
            }
        }
    }

    /// <summary>Swap a card's old child for a copy of the source's, at the same sibling index.</summary>
    private static Transform ReplaceChild(Transform parent, RectTransform old, RectTransform source)
    {
        int sibling = old != null ? old.GetSiblingIndex() : parent.childCount;
        GameObject copy = UnityEngine.Object.Instantiate(source.gameObject, parent, false);
        copy.name = source.name;
        if (old != null)
            UnityEngine.Object.DestroyImmediate(old.gameObject);
        copy.transform.SetSiblingIndex(Mathf.Min(sibling, parent.childCount - 1));
        return copy.transform;
    }

    /// <summary>
    /// Points a template's fields at its authored parts under <paramref name="arrowRoot"/>: the tinted fill
    /// "Glyph" (nested inside "Glyph_Outline" when there is one), the outline, and the plate behind the
    /// turns text. Strips Unity's " (1)" duplicate suffixes so both templates use the same names.
    /// </summary>
    private static void WireCellParts(HudCardEffectCellView cell, Transform arrowRoot, StringBuilder log)
    {
        foreach (Transform t in arrowRoot.GetComponentsInChildren<Transform>(true))
        {
            if (t.name.EndsWith(" (1)", StringComparison.Ordinal))
                t.name = t.name.Substring(0, t.name.Length - 4);
        }

        var so = new SerializedObject(cell);
        Transform outline = arrowRoot.Find("Glyph_Outline");
        Transform fill = outline != null ? outline.Find("Glyph") : arrowRoot.Find("Glyph");
        if (fill != null)
            so.FindProperty("glyph").objectReferenceValue = fill.GetComponent<Image>();
        so.FindProperty("glyphOutline").objectReferenceValue = outline != null ? outline.GetComponent<Image>() : null;

        TMP_Text turns = arrowRoot.GetComponentInChildren<TMP_Text>(true);
        if (turns != null && turns.name != "Turns")
            turns = FindNamed<TMP_Text>(arrowRoot, "Turns");
        if (turns != null)
            so.FindProperty("turns").objectReferenceValue = turns;
        Transform plate = turns != null ? turns.transform.parent : null;
        bool hasPlate = plate != null && plate != arrowRoot && plate != cell.transform && plate.GetComponent<Image>() != null;
        if (hasPlate && plate.name == "GameObject")
            plate.name = "TurnsPlate";
        so.FindProperty("turnsPlate").objectReferenceValue = hasPlate ? plate : null;
        so.ApplyModifiedPropertiesWithoutUndo();
        log.AppendLine($"{cell.name} parts: glyph={(fill != null ? fill.name : "-")} outline={(outline != null ? outline.name : "-")} " +
                       $"turns={(turns != null ? turns.name : "-")} plate={(hasPlate ? plate.name : "-")} label={(cell.Label != null ? cell.Label.name : "-")}");
    }

    private static T FindNamed<T>(Transform root, string name) where T : Component
    {
        foreach (T component in root.GetComponentsInChildren<T>(true))
        {
            if (component.name == name)
                return component;
        }
        return null;
    }

    private static HudCardEffectArrowsView ArrowsOf(HudCardView card)
    {
        var arrows = new SerializedObject(card).FindProperty("effectArrows").objectReferenceValue as HudCardEffectArrowsView;
        if (arrows == null)
            throw new InvalidOperationException(card.name + " has no EffectArrows");
        return arrows;
    }

    private static void CopySettings(SerializedObject from, SerializedObject to)
    {
        SerializedProperty it = from.GetIterator();
        bool enter = true;
        while (it.NextVisible(enter))
        {
            enter = false;
            if (SkipFields.Contains(it.name))
                continue;
            to.CopyFromSerializedProperty(it);
        }
    }

    private static Sprite LoadSprite(string name)
    {
        string path = $"{ArrowDir}/{name}.png";
        Sprite sprite = AssetDatabase.LoadAssetAtPath<Sprite>(path);
        if (sprite == null)
            throw new InvalidOperationException("Missing sprite " + path);
        return sprite;
    }

    private static string RelativePath(Transform root, Transform target)
    {
        var parts = new List<string>();
        for (Transform t = target; t != null && t != root; t = t.parent)
            parts.Insert(0, t.name);
        return string.Join("/", parts);
    }
}
