using System.Collections.Generic;
using DG.Tweening;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Chainbound.Combat
{
    /// <summary>
    /// The labelled panel beside a library card while a learned move prints: a header ("Monke learned a new move!") and
    /// one line per thing the card prints, each arriving with its ink: the type with the type well, the rarity with the
    /// dot, then the name, role, stats, effect and copies owned with the name stamp. Authored as
    /// Assets/Prefabs/Combat/MoveDetailsPanel.prefab (nested, hidden, in the post-battle report); built at runtime only
    /// when that is missing. <see cref="CombatProgressionFolioRevealView"/> places it beside the card and drives it.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class CombatMoveDetailsPanelView : MonoBehaviour
    {
        public const string ObjectName = "MoveDetailsPanel";

        private const float DefaultWidth = 600f;
        private const float DefaultHeight = 552f;
        private const float LineHeight = 40f;
        private const float LabelX = 30f;
        private const float ValueX = 176f;
        private const float IconSize = 34f;
        private const float RightInset = 28f;
        private const float SlideIn = 26f;

        private static readonly Color Cream = new Color(0.851f, 0.910f, 0.871f, 1f);
        private static readonly Color Muted = new Color(0.62f, 0.72f, 0.67f, 1f);
        private static readonly Color Gold = new Color(1f, 0.769f, 0.42f, 1f);
        private static readonly Color PanelGreen = new Color(0.329f, 0.494f, 0.392f, 1f);
        private static readonly Color FrameGreen = new Color(0.698f, 0.729f, 0.565f, 1f);

        [SerializeField] private CanvasGroup group;
        [SerializeField] private TextMeshProUGUI header;
        [SerializeField] private RectTransform linesRoot;
        [Tooltip("One labelled line (Content: Label, Icon, Value); runtime copies it per line and hides it.")]
        [SerializeField] private RectTransform lineTemplate;

        private sealed class Line
        {
            public RectTransform rect;
            public RectTransform content;
            public CanvasGroup group;
            public LayoutElement layout;
            public TextMeshProUGUI label;
            public TextMeshProUGUI value;
            public Image icon;
            public MoveDetailBeat beat;
            public bool used;
        }

        private readonly List<Line> _lines = new List<Line>();
        private bool _ready;
        private Vector2 _rest;

        /// <summary>The panel's authored width.</summary>
        public float Width
        {
            get
            {
                float width = ((RectTransform)transform).sizeDelta.x;
                return width > 1f ? width : DefaultWidth;
            }
        }

        /// <summary>Builds the panel at runtime (when no authored one exists), hidden.</summary>
        public static CombatMoveDetailsPanelView Create(Transform parent, StarUpPanelStyle style)
        {
            CombatMoveDetailsPanelView view = NewView(parent);
            view.Build(style ?? new StarUpPanelStyle());
            view.gameObject.SetActive(false);
            return view;
        }

        /// <summary>Builds the panel for saving as a prefab, with sample lines so it can be laid out by hand.</summary>
        public static CombatMoveDetailsPanelView CreateForAuthoring(Transform parent, StarUpPanelStyle style)
        {
            CombatMoveDetailsPanelView view = NewView(parent);
            view.Build(style ?? new StarUpPanelStyle());
            view.BindPreview();
            return view;
        }

        /// <summary>Centres the panel at <paramref name="centre"/>, as tall as the card beside it.</summary>
        public void Place(Vector2 centre, float height)
        {
            var rect = (RectTransform)transform;
            rect.anchorMin = rect.anchorMax = new Vector2(0.5f, 0.5f);
            rect.pivot = new Vector2(0.5f, 0.5f);
            rect.sizeDelta = new Vector2(Width, Mathf.Max(LineHeight * 4f, height));
            rect.anchoredPosition = centre;
            _rest = centre;
        }

        /// <summary>Fills the lines for <paramref name="move"/>, all hidden until their beats.</summary>
        public void Bind(MoveDefinitionSO move, ProgressionGrantResult grant, TypeIconPaletteSO typePalette)
        {
            EnsureRuntime();
            gameObject.SetActive(true);
            SetText(header, MoveDetailsCopy.Header(grant));
            List<MoveDetailLine> lines = MoveDetailsCopy.Build(move, grant);
            EnsureLineCount(lines.Count);
            Color rarityColor = LibraryCardRarityColors.For(move != null ? move.rarity : RarityTier.Common);
            float panelWidth = Width;
            for (int i = 0; i < _lines.Count; i++)
            {
                Line line = _lines[i];
                line.used = i < lines.Count;
                line.rect.gameObject.SetActive(line.used);
                if (!line.used)
                    continue;

                MoveDetailLine data = lines[i];
                line.beat = data.beat;
                SetText(line.label, data.label);
                SetText(line.value, data.value);
                if (line.value != null)
                    line.value.color = data.kind == MoveDetailKind.Rarity ? rarityColor : data.kind == MoveDetailKind.Move ? Gold : Cream;

                Sprite icon = data.kind == MoveDetailKind.Type && typePalette != null && move != null ? typePalette.GetIcon(move.baseType) : null;
                bool showIcon = icon != null || data.kind == MoveDetailKind.Rarity;
                if (line.icon != null)
                {
                    line.icon.gameObject.SetActive(showIcon);
                    line.icon.sprite = icon;
                    line.icon.color = data.kind == MoveDetailKind.Rarity ? rarityColor : Color.white;
                    line.icon.rectTransform.sizeDelta = data.kind == MoveDetailKind.Rarity ? new Vector2(18f, 18f) : new Vector2(IconSize, IconSize);
                }

                float valueX = showIcon ? ValueX + IconSize + 12f : ValueX;
                if (line.value != null)
                {
                    RectTransform valueRect = line.value.rectTransform;
                    valueRect.offsetMin = new Vector2(valueX, valueRect.offsetMin.y);
                    float width = Mathf.Max(60f, panelWidth - valueX - RightInset);
                    float height = line.value.GetPreferredValues(data.value, width, 0f).y;
                    if (line.layout != null)
                    {
                        line.layout.preferredHeight = Mathf.Max(LineHeight, height + 8f);
                        line.layout.minHeight = line.layout.preferredHeight;
                    }
                }

                if (line.group != null)
                    line.group.alpha = 0f;
            }

            if (group != null)
                group.alpha = 0f;
            Canvas.ForceUpdateCanvases();
            if (linesRoot != null)
                LayoutRebuilder.ForceRebuildLayoutImmediate(linesRoot);
        }

        /// <summary>The panel slides in beside the card. Returned unplayed, for the caller's sequence.</summary>
        public Tween PlayEnter()
        {
            var rect = (RectTransform)transform;
            Sequence sequence = DOTween.Sequence();
            if (group != null)
                sequence.Join(DOVirtual.Float(0f, 1f, 0.24f, value => group.alpha = value).SetEase(Ease.OutSine));
            sequence.Join(DOVirtual.Float(80f, 0f, 0.3f, value => rect.anchoredPosition = _rest + new Vector2(value, 0f)).SetEase(Ease.OutCubic));
            if (header != null)
                sequence.Insert(0.18f, header.rectTransform.DOPunchScale(Vector3.one * 0.08f, 0.26f, 6, 0.6f));
            return sequence;
        }

        /// <summary>The lines that arrive with <paramref name="beat"/> slide in one after another. Returned unplayed.</summary>
        public Tween RevealBeat(MoveDetailBeat beat)
        {
            Sequence sequence = DOTween.Sequence();
            float at = 0f;
            for (int i = 0; i < _lines.Count; i++)
            {
                Line line = _lines[i];
                if (!line.used || line.beat != beat)
                    continue;
                Line captured = line;
                sequence.Insert(at, DOVirtual.Float(0f, 1f, 0.22f, value =>
                {
                    if (captured.group != null)
                        captured.group.alpha = value;
                    if (captured.content != null)
                        captured.content.anchoredPosition = new Vector2((1f - value) * SlideIn, 0f);
                }).SetEase(Ease.OutCubic));
                if (captured.value != null && beat != MoveDetailBeat.Name)
                    sequence.Insert(at + 0.1f, captured.value.rectTransform.DOPunchScale(Vector3.one * 0.12f, 0.26f, 6, 0.6f));
                at += 0.09f;
            }

            return sequence;
        }

        /// <summary>Every line shown at once.</summary>
        public void ShowAll()
        {
            if (group != null)
                group.alpha = 1f;
            ((RectTransform)transform).anchoredPosition = _rest;
            for (int i = 0; i < _lines.Count; i++)
            {
                if (_lines[i].group != null)
                    _lines[i].group.alpha = 1f;
                if (_lines[i].content != null)
                    _lines[i].content.anchoredPosition = Vector2.zero;
            }
        }

        public void Hide()
        {
            gameObject.SetActive(false);
        }

        private void EnsureRuntime()
        {
            if (_ready)
                return;
            if (lineTemplate == null)
                Build(new StarUpPanelStyle());
            if (lineTemplate != null)
                lineTemplate.gameObject.SetActive(false);
            _rest = ((RectTransform)transform).anchoredPosition;
            _ready = true;
        }

        private void EnsureLineCount(int count)
        {
            if (lineTemplate == null)
                return;
            while (_lines.Count < count)
            {
                RectTransform copy = Instantiate(lineTemplate, lineTemplate.parent);
                copy.name = "Line" + _lines.Count;
                copy.SetSiblingIndex(lineTemplate.GetSiblingIndex() + 1 + _lines.Count);
                copy.gameObject.SetActive(true);
                _lines.Add(BindLine(copy));
            }
        }

        private static Line BindLine(RectTransform rect)
        {
            Transform content = rect.Find("Content");
            var line = new Line
            {
                rect = rect,
                content = content as RectTransform,
                group = rect.GetComponent<CanvasGroup>(),
                layout = rect.GetComponent<LayoutElement>(),
                label = Find<TextMeshProUGUI>(content, "Label"),
                value = Find<TextMeshProUGUI>(content, "Value"),
                icon = Find<Image>(content, "Icon"),
            };
            if (line.group == null)
                line.group = rect.gameObject.AddComponent<CanvasGroup>();
            if (line.layout == null)
                line.layout = rect.gameObject.AddComponent<LayoutElement>();
            return line;
        }

        private static T Find<T>(Transform root, string name) where T : Component
        {
            Transform found = root != null ? root.Find(name) : null;
            return found != null && found.TryGetComponent(out T component) ? component : null;
        }

        private void BindPreview()
        {
            SetText(header, "Chainling learned a new move!");
            if (lineTemplate != null)
            {
                Transform content = lineTemplate.Find("Content");
                SetText(Find<TextMeshProUGUI>(content, "Label"), MoveDetailsCopy.RarityLabel);
                SetText(Find<TextMeshProUGUI>(content, "Value"), "Uncommon");
            }
        }

        // ---------------------------------------------------------------- building

        private static CombatMoveDetailsPanelView NewView(Transform parent)
        {
            var root = new GameObject(ObjectName, typeof(RectTransform), typeof(CanvasGroup));
            root.transform.SetParent(parent, false);
            return root.AddComponent<CombatMoveDetailsPanelView>();
        }

        private void Build(StarUpPanelStyle style)
        {
            var root = (RectTransform)transform;
            root.anchorMin = root.anchorMax = new Vector2(0.5f, 0.5f);
            root.pivot = new Vector2(0.5f, 0.5f);
            root.sizeDelta = new Vector2(DefaultWidth, DefaultHeight);
            group = GetComponent<CanvasGroup>();
            if (group == null)
                group = gameObject.AddComponent<CanvasGroup>();
            group.blocksRaycasts = false;
            group.interactable = false;

            Image backdrop = NewImage("Backdrop", root, PanelGreen);
            Stretch(backdrop.rectTransform);
            if (style.plateTemplate != null)
            {
                backdrop.sprite = style.plateTemplate.sprite;
                backdrop.type = style.plateTemplate.type;
                backdrop.pixelsPerUnitMultiplier = style.plateTemplate.pixelsPerUnitMultiplier;
                Color color = style.plateTemplate.color;
                color.a = 1f;
                backdrop.color = color;
            }

            if (style.frameTemplate != null)
            {
                GameObject frame = Instantiate(style.frameTemplate.gameObject, root);
                frame.name = "Frame";
                frame.SetActive(true);
                var frameRect = (RectTransform)frame.transform;
                frameRect.anchorMin = style.frameTemplate.anchorMin;
                frameRect.anchorMax = style.frameTemplate.anchorMax;
                frameRect.offsetMin = style.frameTemplate.offsetMin;
                frameRect.offsetMax = style.frameTemplate.offsetMax;
                foreach (Graphic graphic in frame.GetComponentsInChildren<Graphic>(true))
                    graphic.raycastTarget = false;
            }

            header = NewText("Header", root, style.font, 30f, TextAlignmentOptions.Left, Gold);
            RectTransform headerRect = header.rectTransform;
            headerRect.anchorMin = new Vector2(0f, 1f);
            headerRect.anchorMax = new Vector2(1f, 1f);
            headerRect.pivot = new Vector2(0.5f, 1f);
            headerRect.offsetMin = new Vector2(LabelX, -78f);
            headerRect.offsetMax = new Vector2(-RightInset, -26f);
            header.enableAutoSizing = true;
            header.fontSizeMin = 20f;
            header.fontSizeMax = 30f;

            Image divider = NewImage("Divider", root, FrameGreen);
            RectTransform dividerRect = divider.rectTransform;
            dividerRect.anchorMin = new Vector2(0f, 1f);
            dividerRect.anchorMax = new Vector2(1f, 1f);
            dividerRect.pivot = new Vector2(0.5f, 1f);
            dividerRect.offsetMin = new Vector2(LabelX, -92f);
            dividerRect.offsetMax = new Vector2(-RightInset, -88f);

            linesRoot = NewRect("Lines", root);
            linesRoot.anchorMin = Vector2.zero;
            linesRoot.anchorMax = Vector2.one;
            linesRoot.offsetMin = new Vector2(0f, 24f);
            linesRoot.offsetMax = new Vector2(0f, -108f);
            VerticalLayoutGroup layout = linesRoot.gameObject.AddComponent<VerticalLayoutGroup>();
            layout.spacing = 8f;
            layout.childAlignment = TextAnchor.UpperLeft;
            layout.childControlWidth = true;
            layout.childControlHeight = true;
            layout.childForceExpandWidth = true;
            layout.childForceExpandHeight = false;

            lineTemplate = BuildLineTemplate(linesRoot, style);

            foreach (TextMeshProUGUI text in GetComponentsInChildren<TextMeshProUGUI>(true))
                text.fontStyle |= FontStyles.UpperCase;
        }

        private static RectTransform BuildLineTemplate(Transform parent, StarUpPanelStyle style)
        {
            RectTransform rect = NewRect("LineTemplate", parent);
            rect.gameObject.AddComponent<CanvasGroup>();
            LayoutElement layout = rect.gameObject.AddComponent<LayoutElement>();
            layout.preferredHeight = LineHeight;
            layout.minHeight = LineHeight;

            RectTransform content = NewRect("Content", rect);
            Stretch(content);

            TextMeshProUGUI label = NewText("Label", content, style.font, 22f, TextAlignmentOptions.TopLeft, Muted);
            RectTransform labelRect = label.rectTransform;
            labelRect.anchorMin = new Vector2(0f, 0f);
            labelRect.anchorMax = new Vector2(0f, 1f);
            labelRect.pivot = new Vector2(0f, 1f);
            labelRect.anchoredPosition = new Vector2(LabelX, -6f);
            labelRect.sizeDelta = new Vector2(ValueX - LabelX - 8f, -6f);

            Image icon = NewImage("Icon", content, Color.white);
            RectTransform iconRect = icon.rectTransform;
            iconRect.anchorMin = iconRect.anchorMax = new Vector2(0f, 1f);
            iconRect.pivot = new Vector2(0.5f, 0.5f);
            iconRect.anchoredPosition = new Vector2(ValueX + (IconSize * 0.5f), -LineHeight * 0.5f);
            iconRect.sizeDelta = new Vector2(IconSize, IconSize);
            icon.preserveAspect = true;

            TextMeshProUGUI value = NewText("Value", content, style.font, 26f, TextAlignmentOptions.TopLeft, Cream);
            value.textWrappingMode = TextWrappingModes.Normal;
            RectTransform valueRect = value.rectTransform;
            valueRect.anchorMin = new Vector2(0f, 0f);
            valueRect.anchorMax = new Vector2(1f, 1f);
            valueRect.pivot = new Vector2(0f, 1f);
            valueRect.offsetMin = new Vector2(ValueX, 0f);
            valueRect.offsetMax = new Vector2(-RightInset, -4f);
            return rect;
        }

        private static RectTransform NewRect(string name, Transform parent)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(parent, false);
            return (RectTransform)go.transform;
        }

        private static Image NewImage(string name, Transform parent, Color color)
        {
            var go = new GameObject(name, typeof(RectTransform), typeof(CanvasRenderer), typeof(Image));
            go.transform.SetParent(parent, false);
            Image image = go.GetComponent<Image>();
            image.color = color;
            image.raycastTarget = false;
            return image;
        }

        private static TextMeshProUGUI NewText(string name, Transform parent, TMP_FontAsset font, float size, TextAlignmentOptions alignment, Color color)
        {
            var go = new GameObject(name, typeof(RectTransform), typeof(CanvasRenderer), typeof(TextMeshProUGUI));
            go.transform.SetParent(parent, false);
            TextMeshProUGUI text = go.GetComponent<TextMeshProUGUI>();
            if (font != null)
                text.font = font;
            text.fontSize = size;
            text.alignment = alignment;
            text.color = color;
            text.fontStyle = FontStyles.Bold | FontStyles.UpperCase;
            text.raycastTarget = false;
            text.textWrappingMode = TextWrappingModes.NoWrap;
            text.overflowMode = TextOverflowModes.Overflow;
            text.richText = true;
            return text;
        }

        private static void SetText(TMP_Text text, string value)
        {
            if (text != null)
                text.text = value ?? "";
        }

        private static void Stretch(RectTransform rect)
        {
            rect.anchorMin = Vector2.zero;
            rect.anchorMax = Vector2.one;
            rect.offsetMin = Vector2.zero;
            rect.offsetMax = Vector2.zero;
            rect.localScale = Vector3.one;
        }
    }
}
