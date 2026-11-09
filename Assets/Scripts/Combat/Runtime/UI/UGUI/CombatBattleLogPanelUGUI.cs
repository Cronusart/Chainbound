using System.Collections.Generic;
using System.Text;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Chainbound.Combat
{
    /// <summary>
    /// In-battle log: the last two turns of narration, including the lines narration left to popups or the
    /// log (taught repeats, overflow, unmet conditions). Opens with the effects details view (Y) or the LOG
    /// tab for touch. Built at runtime in the handheld DialogueLowerCenter region (Profile B), clear of the
    /// controller-occluded lower corners.
    /// </summary>
    public sealed class CombatBattleLogPanelUGUI : MonoBehaviour
    {
        public const int TurnsShown = 2;

        // Profile B DialogueLowerCenter at 1920x864 (HANDHELD_HUD_SAFE_AREAS_AND_VISUAL_LANGUAGE.md).
        private static readonly Vector2 PanelAnchorMin = new Vector2(396f / 1920f, 12f / 864f);
        private static readonly Vector2 PanelAnchorMax = new Vector2(1523f / 1920f, 329f / 864f);
        private const float TextInset = 18f;
        private const float ToggleWidth = 132f;
        private const float ToggleHeight = 64f;
        // Below the handheld frame's top-center notch (about the top 11% of the screen), between the HUD cards.
        private const float ToggleAnchorY = 0.88f;

        private CombatBattleController _battleController;
        private CanvasGroup _panelGroup;
        private ScrollRect _scroll;
        private TextMeshProUGUI _body;
        private GameObject _toggle;
        private bool _toggleRequested;

        public bool IsVisible => _panelGroup != null && _panelGroup.alpha > 0.5f;

        public static CombatBattleLogPanelUGUI FindOrCreate(RectTransform parent, CombatBattleController controller)
        {
            if (parent == null)
                return null;
            CombatBattleLogPanelUGUI panel = parent.GetComponentInChildren<CombatBattleLogPanelUGUI>(true);
            if (panel == null)
                panel = Build(parent, FindHudFont(parent));
            panel._battleController = controller;
            return panel;
        }

        /// <summary>True once per LOG tab press. The action bridge polls it and toggles the details view.</summary>
        public bool ConsumeToggleRequest()
        {
            bool requested = _toggleRequested;
            _toggleRequested = false;
            return requested;
        }

        public void SetToggleAvailable(bool available)
        {
            if (_toggle != null && _toggle.activeSelf != available)
                _toggle.SetActive(available);
        }

        public void SetVisible(bool visible)
        {
            if (_panelGroup == null)
                return;
            if (visible)
                Refresh();
            _panelGroup.alpha = visible ? 1f : 0f;
            _panelGroup.blocksRaycasts = visible;
            _panelGroup.interactable = visible;
        }

        /// <summary>Scrolls by a stick or D-Pad value (positive scrolls up toward older lines).</summary>
        public void Scroll(float delta)
        {
            if (_scroll == null || !IsVisible || Mathf.Abs(delta) < 0.2f)
                return;
            _scroll.verticalNormalizedPosition = Mathf.Clamp01(
                _scroll.verticalNormalizedPosition + delta * Time.unscaledDeltaTime * 1.5f);
        }

        public void Refresh()
        {
            if (_body == null)
                return;
            _body.text = BuildText(_battleController != null ? _battleController.NarrationTranscript : null);
            Canvas.ForceUpdateCanvases();
            if (_scroll != null)
                _scroll.verticalNormalizedPosition = 0f;
        }

        /// <summary>Plain text of the last <see cref="TurnsShown"/> turns, grouped under TURN n.</summary>
        public static string BuildText(IReadOnlyList<CombatNarrationTranscriptEntry> transcript)
        {
            if (transcript == null || transcript.Count == 0)
                return "Nothing has happened yet.";

            int latest = 0;
            for (int i = 0; i < transcript.Count; i++)
            {
                if (transcript[i] != null)
                    latest = Mathf.Max(latest, transcript[i].turnIndex);
            }

            int firstTurn = Mathf.Max(0, latest - (TurnsShown - 1));
            var sb = new StringBuilder();
            int currentTurn = -1;
            for (int i = 0; i < transcript.Count; i++)
            {
                CombatNarrationTranscriptEntry entry = transcript[i];
                if (entry == null || entry.turnIndex < firstTurn || string.IsNullOrWhiteSpace(entry.text))
                    continue;
                if (entry.turnIndex != currentTurn)
                {
                    if (sb.Length > 0)
                        sb.Append('\n');
                    sb.Append(entry.turnIndex <= 0 ? "BATTLE START" : $"TURN {entry.turnIndex}").Append('\n');
                    currentTurn = entry.turnIndex;
                }
                sb.Append(entry.text.Trim()).Append('\n');
            }

            return sb.Length > 0 ? sb.ToString().TrimEnd() : "Nothing has happened yet.";
        }

        // Borrow the HUD's pixel font so the log matches the cards and the narration box.
        internal static TMP_FontAsset FindHudFont(RectTransform parent)
        {
            TextMeshProUGUI[] texts = parent.GetComponentsInChildren<TextMeshProUGUI>(true);
            for (int i = 0; i < texts.Length; i++)
            {
                if (texts[i] != null && texts[i].font != null && texts[i].font != TMP_Settings.defaultFontAsset)
                    return texts[i].font;
            }
            return null;
        }

        private static CombatBattleLogPanelUGUI Build(RectTransform parent, TMP_FontAsset font)
        {
            s_font = font;
            var root = new GameObject("CombatBattleLog", typeof(RectTransform));
            RectTransform rootRect = root.GetComponent<RectTransform>();
            rootRect.SetParent(parent, false);
            Stretch(rootRect);
            CombatBattleLogPanelUGUI panel = root.AddComponent<CombatBattleLogPanelUGUI>();

            var panelObject = new GameObject("LogPanel", typeof(RectTransform), typeof(CanvasGroup));
            RectTransform panelRect = panelObject.GetComponent<RectTransform>();
            panelRect.SetParent(rootRect, false);
            panelRect.anchorMin = PanelAnchorMin;
            panelRect.anchorMax = PanelAnchorMax;
            panelRect.offsetMin = Vector2.zero;
            panelRect.offsetMax = Vector2.zero;
            panel._panelGroup = panelObject.GetComponent<CanvasGroup>();

            var background = new GameObject("LogBG", typeof(RectTransform), typeof(CanvasRenderer), typeof(Image),
                typeof(CombatUiScanlineBackground));
            RectTransform backgroundRect = background.GetComponent<RectTransform>();
            backgroundRect.SetParent(panelRect, false);
            Stretch(backgroundRect);
            background.GetComponent<Image>().color = new Color(0.96f, 0.94f, 0.82f, 0.98f);

            TextMeshProUGUI header = NewText("Header", backgroundRect, 30f, FontStyles.Bold);
            RectTransform headerRect = header.rectTransform;
            headerRect.anchorMin = new Vector2(0f, 1f);
            headerRect.anchorMax = new Vector2(1f, 1f);
            headerRect.pivot = new Vector2(0.5f, 1f);
            headerRect.offsetMin = new Vector2(TextInset * 2f, -TextInset - 40f);
            headerRect.offsetMax = new Vector2(-TextInset * 2f, -TextInset);
            header.text = "BATTLE LOG · LAST 2 TURNS";
            header.alignment = TextAlignmentOptions.MidlineLeft;

            TextMeshProUGUI hint = NewText("CloseHint", headerRect, 22f, FontStyles.Normal);
            Stretch(hint.rectTransform);
            hint.text = "Y / B close";
            hint.alignment = TextAlignmentOptions.MidlineRight;

            var viewport = new GameObject("Viewport", typeof(RectTransform), typeof(CanvasRenderer), typeof(Image), typeof(RectMask2D));
            viewport.GetComponent<Image>().color = new Color(0f, 0f, 0f, 0f);
            RectTransform viewportRect = viewport.GetComponent<RectTransform>();
            viewportRect.SetParent(backgroundRect, false);
            viewportRect.anchorMin = Vector2.zero;
            viewportRect.anchorMax = Vector2.one;
            viewportRect.offsetMin = new Vector2(TextInset * 2f, TextInset);
            viewportRect.offsetMax = new Vector2(-TextInset * 2f, -TextInset - 48f);

            TextMeshProUGUI body = NewText("Body", viewportRect, 26f, FontStyles.Normal);
            RectTransform bodyRect = body.rectTransform;
            bodyRect.anchorMin = new Vector2(0f, 1f);
            bodyRect.anchorMax = new Vector2(1f, 1f);
            bodyRect.pivot = new Vector2(0.5f, 1f);
            bodyRect.offsetMin = Vector2.zero;
            bodyRect.offsetMax = Vector2.zero;
            body.alignment = TextAlignmentOptions.TopLeft;
            body.textWrappingMode = TextWrappingModes.Normal;
            body.gameObject.AddComponent<ContentSizeFitter>().verticalFit = ContentSizeFitter.FitMode.PreferredSize;
            panel._body = body;

            ScrollRect scroll = viewport.AddComponent<ScrollRect>();
            scroll.content = bodyRect;
            scroll.viewport = viewportRect;
            scroll.horizontal = false;
            scroll.vertical = true;
            scroll.movementType = ScrollRect.MovementType.Clamped;
            scroll.scrollSensitivity = 24f;
            panel._scroll = scroll;

            panel._toggle = BuildToggle(rootRect, panel);
            panel.SetVisible(false);
            panel.SetToggleAvailable(false);
            return panel;
        }

        // Touch entry: a LOG tab at top-center just under the frame notch, away from the lower corners.
        private static GameObject BuildToggle(RectTransform parent, CombatBattleLogPanelUGUI panel)
        {
            var toggle = new GameObject("LogTab", typeof(RectTransform), typeof(CanvasRenderer), typeof(Image), typeof(Button));
            RectTransform rect = toggle.GetComponent<RectTransform>();
            rect.SetParent(parent, false);
            rect.anchorMin = new Vector2(0.5f, ToggleAnchorY);
            rect.anchorMax = new Vector2(0.5f, ToggleAnchorY);
            rect.pivot = new Vector2(0.5f, 1f);
            rect.sizeDelta = new Vector2(ToggleWidth, ToggleHeight);
            rect.anchoredPosition = Vector2.zero;
            toggle.GetComponent<Image>().color = new Color(0.18f, 0.13f, 0.18f, 0.85f);
            toggle.GetComponent<Button>().onClick.AddListener(() => panel._toggleRequested = true);

            TextMeshProUGUI label = NewText("Label", rect, 26f, FontStyles.Bold);
            Stretch(label.rectTransform);
            label.text = "LOG";
            label.color = new Color(0.96f, 0.94f, 0.82f, 1f);
            label.alignment = TextAlignmentOptions.Center;
            label.raycastTarget = false;
            return toggle;
        }

        private static TMP_FontAsset s_font;

        private static TextMeshProUGUI NewText(string name, RectTransform parent, float size, FontStyles style)
        {
            var textObject = new GameObject(name, typeof(RectTransform), typeof(CanvasRenderer), typeof(TextMeshProUGUI));
            textObject.GetComponent<RectTransform>().SetParent(parent, false);
            TextMeshProUGUI text = textObject.GetComponent<TextMeshProUGUI>();
            if (s_font != null)
                text.font = s_font;
            text.fontSize = size;
            text.fontStyle = style;
            text.color = new Color(0.18f, 0.13f, 0.18f, 1f);
            text.raycastTarget = false;
            return text;
        }

        private static void Stretch(RectTransform rect)
        {
            rect.anchorMin = Vector2.zero;
            rect.anchorMax = Vector2.one;
            rect.offsetMin = Vector2.zero;
            rect.offsetMax = Vector2.zero;
        }
    }
}
