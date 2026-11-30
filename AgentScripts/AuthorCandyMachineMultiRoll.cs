using System;
using SignalJam.UI.MenuNavigation;
using TMPro;
using UnityEditor;
using UnityEngine;
using UnityEngine.UI;

/// <summary>
/// Authors the multi-roll UI into CandyMachinePanel.prefab: the x1/x5/x10 pull-count chips in the
/// ROLL detail column and the BatchSummary grid in the ResultPanel. Idempotent; reruns rebuild both.
/// Run: unity command run_script --file AgentScripts/AuthorCandyMachineMultiRoll.cs --entry AuthorCandyMachineMultiRoll.Main
/// </summary>
public static class AuthorCandyMachineMultiRoll
{
    private const string PrefabPath = "Assets/Prefabs/UI/CandyMachine/CandyMachinePanel.prefab";
    private const string DetailPath = "SafeAreaPanel/SafeContent/BodyRow/Slot_Detail/DetailColumn";
    private const string ResultPath = "SafeAreaPanel/SafeContent/ResultPanel";

    private static readonly Color Ink = new Color32(0xEB, 0xF5, 0xFF, 0xFF);
    private static readonly Color InkMuted = new Color32(0xA3, 0xB8, 0xD1, 0xFF);
    private static readonly Color ReadingSurface = new Color32(0x2E, 0x22, 0x2F, 0xF0);
    private static readonly Color Emphasis = new Color(0.85f, 0.45f, 0.13f, 1f);
    private static readonly Color ButtonInk = new Color(0.08f, 0.09f, 0.12f, 1f);

    public static string Main()
    {
        GameObject root = PrefabUtility.LoadPrefabContents(PrefabPath);
        if (root == null)
            throw new InvalidOperationException($"Could not load {PrefabPath}.");

        try
        {
            CandyMachineScreen screen = root.GetComponentInChildren<CandyMachineScreen>(true);
            if (screen == null)
                throw new InvalidOperationException("CandyMachinePanel has no CandyMachineScreen.");

            Transform detail = Require(root.transform, DetailPath);
            Transform result = Require(root.transform, ResultPath);
            Button primary = Require(detail, "ButtonRow/PrimaryButton").GetComponent<Button>();
            Image chipPlate = Require(detail, "MetaRow/CostChip").GetComponent<Image>();
            TMP_Text bodyFont = Require(detail, "MetaRow/CostChip/CostLabel").GetComponent<TMP_Text>();

            (RectTransform row, Button[] chips) = BuildPullCountRow(detail, primary);
            CandyMachineBatchSummaryView summary = BuildBatchSummary(result, chipPlate, bodyFont);

            SerializedObject serialized = new SerializedObject(screen);
            serialized.FindProperty("pullCountRow").objectReferenceValue = row;
            SerializedProperty chipArray = serialized.FindProperty("pullCountButtons");
            chipArray.arraySize = chips.Length;
            for (int i = 0; i < chips.Length; i++)
                chipArray.GetArrayElementAtIndex(i).objectReferenceValue = chips[i];
            serialized.FindProperty("batchSummaryView").objectReferenceValue = summary;
            serialized.ApplyModifiedPropertiesWithoutUndo();

            PrefabUtility.SaveAsPrefabAsset(root, PrefabPath);
            AssetDatabase.SaveAssets();
            return $"Authored {PrefabPath}: PullCountRow [{string.Join(", ", Array.ConvertAll(chips, c => c.name))}], ResultPanel/BatchSummary.";
        }
        finally
        {
            PrefabUtility.UnloadPrefabContents(root);
        }
    }

    private static (RectTransform, Button[]) BuildPullCountRow(Transform detail, Button primary)
    {
        DestroyIfPresent(detail, "PullCountRow");

        var rowGo = new GameObject("PullCountRow", typeof(RectTransform), typeof(HorizontalLayoutGroup), typeof(LayoutElement));
        var row = (RectTransform)rowGo.transform;
        row.SetParent(detail, false);
        Transform stampSlots = detail.Find("StampSlots");
        row.SetSiblingIndex(stampSlots != null ? stampSlots.GetSiblingIndex() + 1 : detail.Find("MetaRow").GetSiblingIndex());

        HorizontalLayoutGroup layout = rowGo.GetComponent<HorizontalLayoutGroup>();
        layout.spacing = 12f;
        layout.childAlignment = TextAnchor.MiddleCenter;
        layout.childControlWidth = true;
        layout.childControlHeight = true;
        layout.childForceExpandWidth = true;
        layout.childForceExpandHeight = true;

        // Same height budget as the 128px StampSlots row it replaces in ROLL mode.
        LayoutElement rowElement = rowGo.GetComponent<LayoutElement>();
        rowElement.preferredHeight = 72f;
        rowElement.minHeight = 72f;
        rowElement.flexibleWidth = 1f;
        rowElement.flexibleHeight = 0f;

        int[] options = CandyMachineScreen.PullCountOptions;
        var chips = new Button[options.Length];
        for (int i = 0; i < options.Length; i++)
        {
            GameObject chipGo = UnityEngine.Object.Instantiate(primary.gameObject, row);
            chipGo.name = $"PullX{options[i]}";
            Button chip = chipGo.GetComponent<Button>();
            ClearPersistentClicks(chip);

            LayoutElement element = chipGo.GetComponent<LayoutElement>();
            if (element == null)
                element = chipGo.AddComponent<LayoutElement>();
            element.preferredWidth = -1f;
            element.preferredHeight = 72f;
            element.minHeight = 64f;
            element.minWidth = 96f;
            element.flexibleWidth = 1f;
            element.flexibleHeight = 0f;

            TMP_Text label = chipGo.transform.Find("Label").GetComponent<TMP_Text>();
            label.text = $"X{options[i]}";
            label.fontSize = 28f;
            label.color = ButtonInk;
            chips[i] = chip;
        }

        rowGo.SetActive(true);
        return (row, chips);
    }

    private static CandyMachineBatchSummaryView BuildBatchSummary(Transform result, Image chipPlate, TMP_Text fontSource)
    {
        DestroyIfPresent(result, "BatchSummary");

        var go = new GameObject(
            "BatchSummary",
            typeof(RectTransform),
            typeof(CanvasGroup),
            typeof(VerticalLayoutGroup),
            typeof(CandyMachineBatchSummaryView));
        var rect = (RectTransform)go.transform;
        rect.SetParent(result, false);
        // Above the bottom-anchored ContinueButton (y 12, h 72), below the panel's top edge.
        rect.anchorMin = Vector2.zero;
        rect.anchorMax = Vector2.one;
        rect.pivot = new Vector2(0.5f, 0.5f);
        rect.offsetMin = new Vector2(120f, 100f);
        rect.offsetMax = new Vector2(-120f, -28f);
        Transform card = result.Find("LibraryCardRoot");
        rect.SetSiblingIndex(card != null ? card.GetSiblingIndex() + 1 : 0);

        VerticalLayoutGroup stack = go.GetComponent<VerticalLayoutGroup>();
        stack.spacing = 12f;
        stack.childAlignment = TextAnchor.MiddleCenter;
        stack.childControlWidth = true;
        stack.childControlHeight = true;
        stack.childForceExpandWidth = true;
        stack.childForceExpandHeight = false;

        TMP_Text title = Text("Title", rect, fontSource, "ROLL RESULTS | 10 MOVES", 32f, Ink, TextAlignmentOptions.Center, true);
        Layout(title.gameObject, 40f, 0f);
        TMP_Text note = Text("Note", rect, fontSource, string.Empty, 20f, Emphasis, TextAlignmentOptions.Center, false);
        Layout(note.gameObject, 26f, 0f);
        note.gameObject.SetActive(false);

        // No LayoutElement: the grid reports its own row height so a 5-pull block centers as tightly as a 10-pull one.
        var gridGo = new GameObject("Grid", typeof(RectTransform), typeof(GridLayoutGroup));
        var grid = (RectTransform)gridGo.transform;
        grid.SetParent(rect, false);
        GridLayoutGroup gridLayout = gridGo.GetComponent<GridLayoutGroup>();
        gridLayout.cellSize = new Vector2(292f, 148f);
        gridLayout.spacing = new Vector2(16f, 16f);
        gridLayout.startCorner = GridLayoutGroup.Corner.UpperLeft;
        gridLayout.startAxis = GridLayoutGroup.Axis.Horizontal;
        gridLayout.childAlignment = TextAnchor.UpperCenter;
        gridLayout.constraint = GridLayoutGroup.Constraint.FixedColumnCount;
        gridLayout.constraintCount = 5;

        RectTransform template = BuildTile(rect, chipPlate, fontSource);

        CandyMachineBatchSummaryView view = go.GetComponent<CandyMachineBatchSummaryView>();
        CanvasGroup group = go.GetComponent<CanvasGroup>();
        group.interactable = false;
        group.blocksRaycasts = false;
        view.Bind(group, title, note, grid, template);
        go.SetActive(false);
        return view;
    }

    private static RectTransform BuildTile(RectTransform parent, Image chipPlate, TMP_Text fontSource)
    {
        var tileGo = new GameObject("TileTemplate", typeof(RectTransform), typeof(Image));
        var tile = (RectTransform)tileGo.transform;
        tile.SetParent(parent, false);
        tile.sizeDelta = new Vector2(292f, 148f);
        Image plate = tileGo.GetComponent<Image>();
        plate.sprite = chipPlate.sprite;
        plate.type = Image.Type.Sliced;
        plate.pixelsPerUnitMultiplier = chipPlate.pixelsPerUnitMultiplier;
        plate.color = ReadingSurface;
        plate.raycastTarget = false;

        Image bar = Child<Image>("RarityBar", tile);
        Place(bar.rectTransform, new Vector2(0f, 0f), new Vector2(0f, 1f), new Vector2(14f, 14f), new Vector2(24f, -14f));
        bar.color = Color.white;
        bar.raycastTarget = false;

        Image icon = Child<Image>("TypeIcon", tile);
        Place(icon.rectTransform, new Vector2(0f, 0.5f), new Vector2(0f, 0.5f), new Vector2(36f, -28f), new Vector2(92f, 28f));
        icon.preserveAspect = true;
        icon.raycastTarget = false;

        // Long move names wrap to two lines and shrink before they ellipsize.
        TMP_Text name = Text("Name", tile, fontSource, "MOVE NAME", 22f, Ink, TextAlignmentOptions.BottomLeft, true);
        Place(name.rectTransform, new Vector2(0f, 0.36f), new Vector2(1f, 1f), new Vector2(104f, 0f), new Vector2(-14f, -26f));
        name.textWrappingMode = TextWrappingModes.Normal;
        name.maxVisibleLines = 2;
        name.enableAutoSizing = true;
        name.fontSizeMin = 16f;
        name.fontSizeMax = 22f;
        TMP_Text meta = Text("Meta", tile, fontSource, "TYPE | RARITY", 16f, InkMuted, TextAlignmentOptions.TopLeft, false);
        Place(meta.rectTransform, new Vector2(0f, 0f), new Vector2(1f, 0.36f), new Vector2(104f, 12f), new Vector2(-14f, -4f));

        TMP_Text best = Text("BestMarker", tile, fontSource, "BEST", 16f, Emphasis, TextAlignmentOptions.TopRight, true);
        Place(best.rectTransform, new Vector2(1f, 1f), new Vector2(1f, 1f), new Vector2(-90f, -34f), new Vector2(-14f, -8f));
        best.gameObject.SetActive(false);

        tileGo.SetActive(false);
        return tile;
    }

    private static TMP_Text Text(
        string name,
        Transform parent,
        TMP_Text fontSource,
        string value,
        float size,
        Color color,
        TextAlignmentOptions alignment,
        bool bold)
    {
        TextMeshProUGUI text = Child<TextMeshProUGUI>(name, parent);
        text.font = fontSource.font;
        text.fontSharedMaterial = fontSource.fontSharedMaterial;
        text.text = value;
        text.fontSize = size;
        text.color = color;
        text.alignment = alignment;
        text.fontStyle = bold ? FontStyles.Bold | FontStyles.UpperCase : FontStyles.UpperCase;
        text.textWrappingMode = TextWrappingModes.NoWrap;
        text.overflowMode = TextOverflowModes.Ellipsis;
        text.raycastTarget = false;
        return text;
    }

    private static T Child<T>(string name, Transform parent) where T : Component
    {
        var go = new GameObject(name, typeof(RectTransform), typeof(T));
        go.transform.SetParent(parent, false);
        return go.GetComponent<T>();
    }

    private static void Place(RectTransform rect, Vector2 anchorMin, Vector2 anchorMax, Vector2 offsetMin, Vector2 offsetMax)
    {
        rect.anchorMin = anchorMin;
        rect.anchorMax = anchorMax;
        rect.offsetMin = offsetMin;
        rect.offsetMax = offsetMax;
    }

    private static void Layout(GameObject go, float height, float flexibleHeight)
    {
        LayoutElement element = go.GetComponent<LayoutElement>();
        if (element == null)
            element = go.AddComponent<LayoutElement>();
        element.preferredHeight = height;
        element.minHeight = height;
        element.flexibleWidth = 1f;
        element.flexibleHeight = flexibleHeight;
    }

    private static void ClearPersistentClicks(Button button)
    {
        SerializedObject serialized = new SerializedObject(button);
        SerializedProperty calls = serialized.FindProperty("m_OnClick.m_PersistentCalls.m_Calls");
        if (calls != null)
            calls.arraySize = 0;
        serialized.ApplyModifiedPropertiesWithoutUndo();
    }

    private static void DestroyIfPresent(Transform parent, string childName)
    {
        Transform existing = parent.Find(childName);
        if (existing != null)
            UnityEngine.Object.DestroyImmediate(existing.gameObject);
    }

    private static Transform Require(Transform root, string path)
    {
        Transform found = root.Find(path);
        if (found == null)
            throw new InvalidOperationException($"CandyMachinePanel is missing {path}.");
        return found;
    }
}
