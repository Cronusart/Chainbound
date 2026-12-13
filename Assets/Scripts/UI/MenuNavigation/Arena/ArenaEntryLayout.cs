using System;
using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>Named widgets the arena menu binds after the shell is built.</summary>
    public sealed class ArenaEntryWidgets
    {
        public RectTransform SafeArea;
        public GameObject ModePage;
        public GameObject TeamPage;
        public GameObject Sheet;
        public GameObject Chip;
        public RectTransform ModeContent;
        public RectTransform RosterContent;
        public RectTransform TeamSlots;
        public TMP_Text HeroName;
        public TMP_Text HeroBadge;
        public TMP_Text HeroSchedule;
        public TMP_Text HeroSummary;
        public TMP_Text ModeDialogue;
        public TMP_Text ModePrompt;
        public TMP_Text TeamDialogue;
        public TMP_Text TeamPrompt;
        public TMP_Text Detail;
        public TMP_Text SheetTitle;
        public TMP_Text SheetBody;
        public TMP_Text ChipLabel;
        public Button Continue;
        public Button EditTeam;
        public Button Done;
        public Button ClearTeam;
        public Button SheetPrimary;
        public Button SheetSecondary;
        public Button SheetTertiary;
        public Button ChipButton;
        public Image HeroBanner;
    }

    /// <summary>
    /// Profile B arena menu and Profile A sheets, inside the controller-HUD slots.
    /// </summary>
    public static class ArenaEntryLayout
    {
        public const float RowHeight = 84f;
        public static readonly Vector2 TopLeftMin = new Vector2(0.019f, 0.438f);
        public static readonly Vector2 TopLeftMax = new Vector2(0.316f, 0.951f);
        public static readonly Vector2 TopCenterMin = new Vector2(0.334f, 0.438f);
        public static readonly Vector2 TopCenterMax = new Vector2(0.666f, 0.868f);
        public static readonly Vector2 TopRightMin = new Vector2(0.684f, 0.438f);
        public static readonly Vector2 TopRightMax = new Vector2(0.981f, 0.951f);
        public static readonly Vector2 DialogueMin = new Vector2(0.206f, 0.014f);
        public static readonly Vector2 DialogueMax = new Vector2(0.794f, 0.382f);
        public static readonly Vector2 SheetMin = new Vector2(0.206f, 0.014f);
        public static readonly Vector2 SheetMax = new Vector2(0.794f, 0.951f);
        public static readonly Vector2 ChipMin = new Vector2(0.019f, 0.78f);
        public static readonly Vector2 ChipMax = new Vector2(0.19f, 0.94f);

        public static readonly Color Maroon = new Color(0.16f, 0.06f, 0.07f, 0.94f);
        public static readonly Color Orange = new Color(1f, 0.58f, 0.16f, 1f);
        public static readonly Color Gray = new Color(0.45f, 0.48f, 0.52f, 1f);
        public static readonly Color Ink = new Color(0.96f, 0.93f, 0.88f, 1f);
        public static readonly Color Dim = new Color(0.03f, 0.012f, 0.02f, 0.62f);

        public static ArenaEntryWidgets Build(Transform root)
        {
            if (root.Find("SafeArea") != null)
                return Bind(root);
            var widgets = new ArenaEntryWidgets();
            BuildBackground(root);
            RectTransform safe = CreateSlot(root, "SafeArea", Vector2.zero, Vector2.one);
            if (safe.GetComponent<SignalJam.UI.MobileControls.SafeAreaAdapter>() == null)
                safe.gameObject.AddComponent<SignalJam.UI.MobileControls.SafeAreaAdapter>();
            widgets.SafeArea = safe;

            widgets.ModePage = CreateSlot(safe, "ModePage", Vector2.zero, Vector2.one).gameObject;
            BuildMode(widgets.ModePage.transform, widgets);
            widgets.TeamPage = CreateSlot(safe, "TeamPage", Vector2.zero, Vector2.one).gameObject;
            BuildTeam(widgets.TeamPage.transform, widgets);
            widgets.TeamPage.SetActive(false);
            BuildSheet(safe, widgets);
            BuildChip(safe, widgets);
            return widgets;
        }

        public static ArenaEntryWidgets Bind(Transform root)
        {
            var widgets = new ArenaEntryWidgets();
            widgets.SafeArea = root.Find("SafeArea") as RectTransform;
            Transform safe = widgets.SafeArea;
            if (safe == null)
                return widgets;
            widgets.ModePage = safe.Find("ModePage")?.gameObject;
            widgets.TeamPage = safe.Find("TeamPage")?.gameObject;
            widgets.Sheet = safe.Find("SheetDim")?.gameObject;
            widgets.Chip = safe.Find("Chip")?.gameObject;
            widgets.ModeContent = safe.Find("ModePage/TopLeft/Viewport/Modes") as RectTransform;
            widgets.RosterContent = safe.Find("TeamPage/TopLeft/Viewport/Roster") as RectTransform;
            widgets.TeamSlots = safe.Find("ModePage/TopRight/Preview/Viewport/Slots") as RectTransform;
            widgets.HeroName = FindText(safe, "ModePage/TopCenter/HeroName");
            widgets.HeroBadge = FindText(safe, "ModePage/TopCenter/HeroBadge");
            widgets.HeroSchedule = FindText(safe, "ModePage/TopCenter/HeroSchedule");
            widgets.HeroSummary = FindText(safe, "ModePage/TopCenter/HeroSummary");
            widgets.HeroBanner = safe.Find("ModePage/TopCenter/Banner")?.GetComponent<Image>();
            widgets.ModeDialogue = FindText(safe, "ModePage/DialogueLowerCenter/Dialogue");
            widgets.ModePrompt = FindText(safe, "ModePage/DialogueLowerCenter/Prompt");
            widgets.TeamDialogue = FindText(safe, "TeamPage/DialogueLowerCenter/Dialogue");
            widgets.TeamPrompt = FindText(safe, "TeamPage/DialogueLowerCenter/Prompt");
            widgets.Detail = FindText(safe, "TeamPage/TopCenter/Detail");
            widgets.Continue = safe.Find("ModePage/TopRight/Continue")?.GetComponent<Button>();
            widgets.EditTeam = safe.Find("ModePage/TopRight/EditTeam")?.GetComponent<Button>();
            widgets.Done = safe.Find("TeamPage/TopRight/Done")?.GetComponent<Button>();
            widgets.ClearTeam = safe.Find("TeamPage/TopRight/ClearTeam")?.GetComponent<Button>();
            widgets.SheetTitle = FindText(safe, "SheetDim/Card/Title");
            widgets.SheetBody = FindText(safe, "SheetDim/Card/Body");
            widgets.SheetPrimary = safe.Find("SheetDim/Card/Actions/Primary")?.GetComponent<Button>();
            widgets.SheetSecondary = safe.Find("SheetDim/Card/Actions/Secondary")?.GetComponent<Button>();
            widgets.SheetTertiary = safe.Find("SheetDim/Card/Actions/Tertiary")?.GetComponent<Button>();
            widgets.ChipButton = safe.Find("Chip/ChipButton")?.GetComponent<Button>();
            widgets.ChipLabel = widgets.ChipButton != null ? widgets.ChipButton.GetComponentInChildren<TMP_Text>() : null;
            return widgets;
        }

        static TMP_Text FindText(Transform root, string path)
        {
            return root.Find(path)?.GetComponent<TMP_Text>();
        }

        static void BuildBackground(Transform root)
        {
            var background = new GameObject("ArenaBackground", typeof(RectTransform), typeof(PlayerMenuBackgroundController));
            background.transform.SetParent(root, false);
            PlayerMenuUiFactory.Stretch(background.GetComponent<RectTransform>());
            PlayerMenuBackgroundController chrome = background.GetComponent<PlayerMenuBackgroundController>();
            chrome.RespectAuthoredPresentation = false;
            chrome.BuildDefaultLayoutForEditor();
            if (chrome.BaseTintImage != null)
            {
                chrome.BaseTintImage.color = new Color(0.07f, 0.025f, 0.035f, 0.88f);
                chrome.BaseTintImage.raycastTarget = false;
            }
            Transform scan = background.transform.Find("ScanlineOverlay");
            if (scan != null && scan.TryGetComponent(out Graphic graphic))
                graphic.raycastTarget = false;
        }

        static void BuildMode(Transform page, ArenaEntryWidgets widgets)
        {
            RectTransform left = CreateSlot(page, "TopLeft", TopLeftMin, TopLeftMax);
            widgets.ModeContent = AddList(left, "Modes");
            RectTransform center = CreateSlot(page, "TopCenter", TopCenterMin, TopCenterMax);
            Panel(center, "Plate", Maroon);
            RectTransform banner = CreateSlot(center, "Banner", new Vector2(0.04f, 0.88f), new Vector2(0.96f, 0.96f));
            widgets.HeroBanner = banner.gameObject.AddComponent<Image>();
            widgets.HeroBanner.color = Orange;
            widgets.HeroBanner.raycastTarget = false;
            widgets.HeroName = Label(center, "HeroName", "Casual", 36f, new Vector2(0.06f, 0.62f), new Vector2(0.94f, 0.84f));
            widgets.HeroBadge = Label(center, "HeroBadge", "Play now", 22f, new Vector2(0.06f, 0.46f), new Vector2(0.94f, 0.62f));
            widgets.HeroSchedule = Label(center, "HeroSchedule", string.Empty, 22f, new Vector2(0.06f, 0.30f), new Vector2(0.94f, 0.46f));
            widgets.HeroSummary = Label(center, "HeroSummary", string.Empty, 22f, new Vector2(0.06f, 0.08f), new Vector2(0.94f, 0.30f));
            RectTransform right = CreateSlot(page, "TopRight", TopRightMin, TopRightMax);
            widgets.TeamSlots = AddList(CreateSlot(right, "Preview", new Vector2(0f, 0.42f), Vector2.one), "Slots");
            widgets.EditTeam = ActionButton(right, "EditTeam", "Edit Team", new Vector2(0.06f, 0.22f), new Vector2(0.94f, 0.38f));
            widgets.Continue = ActionButton(right, "Continue", "Continue", new Vector2(0.06f, 0.04f), new Vector2(0.94f, 0.20f));
            Paint(widgets.Continue.GetComponent<Image>(), Orange);
            RectTransform dialogue = CreateSlot(page, "DialogueLowerCenter", DialogueMin, DialogueMax);
            Panel(dialogue, "Plate", Maroon);
            widgets.ModeDialogue = Label(dialogue, "Dialogue", string.Empty, 22f, new Vector2(0.04f, 0.28f), new Vector2(0.96f, 0.96f));
            widgets.ModePrompt = Label(dialogue, "Prompt", "D-Pad Browse   A Select   X Team   Y Rules   B Leave", 20f, new Vector2(0.04f, 0.04f), new Vector2(0.96f, 0.28f));
        }

        static void BuildTeam(Transform page, ArenaEntryWidgets widgets)
        {
            widgets.RosterContent = AddList(CreateSlot(page, "TopLeft", TopLeftMin, TopLeftMax), "Roster");
            RectTransform center = CreateSlot(page, "TopCenter", TopCenterMin, TopCenterMax);
            Panel(center, "Plate", Maroon);
            widgets.Detail = Label(center, "Detail", "Pick a chainling.", 24f, new Vector2(0.06f, 0.08f), new Vector2(0.94f, 0.92f));
            RectTransform right = CreateSlot(page, "TopRight", TopRightMin, TopRightMax);
            widgets.Done = ActionButton(right, "Done", "Done", new Vector2(0.06f, 0.22f), new Vector2(0.94f, 0.38f));
            widgets.ClearTeam = ActionButton(right, "ClearTeam", "Clear Team", new Vector2(0.06f, 0.04f), new Vector2(0.94f, 0.20f));
            RectTransform dialogue = CreateSlot(page, "DialogueLowerCenter", DialogueMin, DialogueMax);
            Panel(dialogue, "Plate", Maroon);
            widgets.TeamDialogue = Label(dialogue, "Dialogue", string.Empty, 22f, new Vector2(0.04f, 0.28f), new Vector2(0.96f, 0.96f));
            widgets.TeamPrompt = Label(dialogue, "Prompt", "A Add or remove   B Back", 20f, new Vector2(0.04f, 0.04f), new Vector2(0.96f, 0.28f));
        }

        static void BuildSheet(RectTransform safe, ArenaEntryWidgets widgets)
        {
            var dim = PlayerMenuUiFactory.CreateImage("SheetDim", safe, Dim);
            PlayerMenuUiFactory.Stretch(dim.rectTransform);
            dim.raycastTarget = true;
            widgets.Sheet = dim.gameObject;
            RectTransform card = CreateSlot(dim.transform, "Card", SheetMin, SheetMax);
            Panel(card, "Plate", Maroon);
            widgets.SheetTitle = Label(card, "Title", "Join the ring?", 36f, new Vector2(0.06f, 0.78f), new Vector2(0.94f, 0.94f));
            widgets.SheetBody = Label(card, "Body", string.Empty, 24f, new Vector2(0.06f, 0.28f), new Vector2(0.94f, 0.76f));
            RectTransform actions = CreateSlot(card, "Actions", new Vector2(0.08f, 0.06f), new Vector2(0.92f, 0.24f));
            PlayerMenuUiFactory.HorizontalLayout(actions.gameObject, 16f);
            widgets.SheetPrimary = RowButton(actions, "Primary", "Join ring", Orange);
            widgets.SheetSecondary = RowButton(actions, "Secondary", "Back", Gray);
            widgets.SheetTertiary = RowButton(actions, "Tertiary", "Leave queue", Gray);
            widgets.SheetTertiary.gameObject.SetActive(false);
            widgets.Sheet.SetActive(false);
        }

        static void BuildChip(RectTransform safe, ArenaEntryWidgets widgets)
        {
            RectTransform chip = CreateSlot(safe, "Chip", ChipMin, ChipMax);
            widgets.Chip = chip.gameObject;
            widgets.ChipButton = ActionButton(chip, "ChipButton", string.Empty, Vector2.zero, Vector2.one);
            widgets.ChipLabel = widgets.ChipButton.GetComponentInChildren<TMP_Text>();
            widgets.Chip.SetActive(false);
            if (chip.GetComponent<ArenaQueueChip>() == null)
            {
                ArenaQueueChip view = chip.gameObject.AddComponent<ArenaQueueChip>();
                view.Bind(widgets.ChipButton, widgets.ChipLabel);
            }
        }

        public static RectTransform AddList(RectTransform slot, string name)
        {
            Image plate = Panel(slot, "Plate", Maroon);
            plate.raycastTarget = false;
            var viewport = PlayerMenuUiFactory.CreateRect("Viewport", slot);
            PlayerMenuUiFactory.Stretch(viewport, 8f, 8f, 8f, 8f);
            viewport.gameObject.AddComponent<RectMask2D>();
            var content = PlayerMenuUiFactory.CreateRect("Content", viewport);
            content.anchorMin = new Vector2(0f, 1f);
            content.anchorMax = new Vector2(1f, 1f);
            content.pivot = new Vector2(0.5f, 1f);
            content.sizeDelta = new Vector2(0f, 0f);
            PlayerMenuUiFactory.VerticalLayout(content.gameObject, 8f);
            ContentSizeFitter fitter = content.gameObject.AddComponent<ContentSizeFitter>();
            fitter.verticalFit = ContentSizeFitter.FitMode.PreferredSize;
            ScrollRect scroll = slot.gameObject.AddComponent<ScrollRect>();
            scroll.viewport = viewport;
            scroll.content = content;
            scroll.horizontal = false;
            scroll.vertical = true;
            scroll.movementType = ScrollRect.MovementType.Clamped;
            scroll.scrollSensitivity = 32f;
            content.gameObject.name = name;
            return content;
        }

        public static Button RowButton(RectTransform parent, string name, string label, Color color)
        {
            Button button = PlayerMenuUiFactory.CreateButton(name, parent, label, color);
            Paint(button.GetComponent<Image>(), color);
            LayoutElement element = PlayerMenuUiFactory.LayoutElement(button.gameObject, preferredHeight: RowHeight, flexibleWidth: 1f);
            element.minHeight = RowHeight;
            element.minWidth = RowHeight;
            TMP_Text text = button.GetComponentInChildren<TMP_Text>();
            if (text != null)
            {
                text.color = Ink;
                ApplyFont(text);
            }
            Navigation navigation = button.navigation;
            navigation.mode = Navigation.Mode.Explicit;
            button.navigation = navigation;
            return button;
        }

        static Button ActionButton(Transform parent, string name, string label, Vector2 min, Vector2 max)
        {
            RectTransform rect = CreateSlot(parent, name, min, max);
            Image image = rect.gameObject.AddComponent<Image>();
            image.color = Maroon;
            Paint(image, Maroon);
            Button button = rect.gameObject.AddComponent<Button>();
            button.targetGraphic = image;
            TMP_Text text = PlayerMenuUiFactory.CreateText("Label", rect, label, 24f, TextAlignmentOptions.Center);
            PlayerMenuUiFactory.Stretch(text.rectTransform, 8f, 6f, 8f, 6f);
            text.color = Ink;
            ApplyFont(text);
            LayoutElement element = rect.gameObject.AddComponent<LayoutElement>();
            element.minHeight = RowHeight;
            element.minWidth = RowHeight;
            element.preferredHeight = RowHeight;
            Navigation navigation = button.navigation;
            navigation.mode = Navigation.Mode.Explicit;
            button.navigation = navigation;
            return button;
        }

        static void Paint(Image image, Color color)
        {
            if (image == null)
                return;
            Sprite sprite = color == Orange ? FrameSprite() : IdleSprite();
            if (sprite == null)
            {
                image.color = color;
                return;
            }
            image.sprite = sprite;
            image.type = Image.Type.Sliced;
            image.color = color;
        }

        static Sprite FrameSprite()
        {
            if (ArenaEntryChrome.Frame != null)
                return ArenaEntryChrome.Frame;
#if UNITY_EDITOR
            return UnityEditor.AssetDatabase.LoadAssetAtPath<Sprite>("Assets/Sprites/UI/PlayerMenu/9sliceborder_orange.png");
#else
            return null;
#endif
        }

        static Sprite IdleSprite()
        {
            if (ArenaEntryChrome.Idle != null)
                return ArenaEntryChrome.Idle;
#if UNITY_EDITOR
            return UnityEditor.AssetDatabase.LoadAssetAtPath<Sprite>("Assets/Sprites/UI/PlayerMenu/9sliceborder_blank.png");
#else
            return null;
#endif
        }

        static Image Panel(RectTransform parent, string name, Color color)
        {
            Image image = PlayerMenuUiFactory.CreateImage(name, parent, color);
            PlayerMenuUiFactory.Stretch(image.rectTransform);
            return image;
        }

        static TMP_Text Label(Transform parent, string name, string value, float size, Vector2 min, Vector2 max)
        {
            RectTransform rect = CreateSlot(parent, name, min, max);
            TMP_Text text = rect.gameObject.AddComponent<TextMeshProUGUI>();
            text.text = value;
            text.fontSize = size;
            text.color = Ink;
            text.alignment = TextAlignmentOptions.TopLeft;
            text.raycastTarget = false;
            text.textWrappingMode = TextWrappingModes.Normal;
            ApplyFont(text);
            return text;
        }

        public static void ApplyFont(TMP_Text text)
        {
            if (text == null)
                return;
            TMP_FontAsset font = Resources.Load<TMP_FontAsset>("TextMesh Pro/Fonts/PixeloidSans SDF");
            if (font != null)
                text.font = font;
        }

        public static RectTransform CreateSlot(Transform parent, string name, Vector2 min, Vector2 max)
        {
            RectTransform rect = PlayerMenuUiFactory.CreateRect(name, parent);
            rect.anchorMin = min;
            rect.anchorMax = max;
            rect.offsetMin = Vector2.zero;
            rect.offsetMax = Vector2.zero;
            return rect;
        }
    }
}
