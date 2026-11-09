using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Chainbound.Combat
{
    /// <summary>
    /// Casual PvP turn countdown: a time pill with a draining bar while the local seat chooses, and a
    /// status line for timeouts. A seat whose time runs out rests that turn; enough timeouts in a row
    /// forfeit the match. Built at runtime in the handheld TopCenter slot (Profile B), under the HUD cards.
    /// Display only: it never blocks input.
    /// </summary>
    public sealed class CombatTurnTimerViewUGUI : MonoBehaviour
    {
        public enum Urgency
        {
            Calm,
            Warning,
            Critical,
        }

        public const float WarningSeconds = 10f;
        public const float CriticalSeconds = 5f;
        private const float TimedOutNoticeSeconds = 3f;

        // Profile B TopCenter is min (0.334, 0.438), max (0.666, 0.868). The HUD cards reach down to
        // about y 0.72, so the timer sits just below them, centered.
        private static readonly Vector2 PillAnchor = new Vector2(0.5f, 0.675f);
        private static readonly Vector2 PillSize = new Vector2(200f, 56f);
        private static readonly Vector2 StatusSize = new Vector2(600f, 40f);

        private static readonly Color PillBackground = new Color(0.05f, 0.08f, 0.11f, 0.78f);
        private static readonly Color CalmColor = Color.white;
        private static readonly Color WarningColor = new Color(1f, 0.78f, 0.25f, 1f);
        private static readonly Color CriticalColor = new Color(1f, 0.32f, 0.28f, 1f);
        private static Sprite _whiteSprite;

        private CombatBattleController _battleController;
        private CanvasGroup _pillGroup;
        private CanvasGroup _statusGroup;
        private TextMeshProUGUI _timeLabel;
        private TextMeshProUGUI _statusLabel;
        private Image _bar;
        private float _turnLengthSeconds;
        private float _noticeUntil;
        private int _localTimeouts;
        private int _opponentTimeouts;
        private int _timeoutLimit;

        public static CombatTurnTimerViewUGUI FindOrCreate(RectTransform parent, CombatBattleController controller)
        {
            if (parent == null)
                return null;
            CombatTurnTimerViewUGUI view = parent.GetComponentInChildren<CombatTurnTimerViewUGUI>(true);
            if (view == null)
                view = Build(parent, CombatBattleLogPanelUGUI.FindHudFont(parent));
            view.Bind(controller);
            return view;
        }

        /// <summary>m:ss, rounded up so the pill never shows 0:00 while time remains.</summary>
        public static string FormatSeconds(float seconds)
        {
            int whole = Mathf.Max(0, Mathf.CeilToInt(seconds));
            return $"{whole / 60}:{whole % 60:00}";
        }

        public static Urgency UrgencyFor(float seconds)
        {
            if (seconds <= CriticalSeconds)
                return Urgency.Critical;
            if (seconds <= WarningSeconds)
                return Urgency.Warning;
            return Urgency.Calm;
        }

        /// <summary>Status copy for timeouts in a row; empty when neither seat has timed out.</summary>
        public static string BuildStatusLine(int localTimeouts, int opponentTimeouts, int limit)
        {
            if (localTimeouts > 0)
            {
                if (limit <= 0)
                    return "Time ran out: you rested.";
                string line = $"Time ran out: you rested ({localTimeouts}/{limit}).";
                return limit - localTimeouts == 1 ? line + " One more forfeits the match." : line;
            }

            if (opponentTimeouts > 0)
            {
                return limit > 0
                    ? $"Opponent ran out of time ({opponentTimeouts}/{limit})."
                    : "Opponent ran out of time.";
            }

            return string.Empty;
        }

        private void Bind(CombatBattleController controller)
        {
            if (_battleController == controller)
                return;
            Unbind();
            _battleController = controller;
            if (_battleController == null)
                return;
            _battleController.OnCasualTurnTimerUpdated += HandleTimerUpdated;
            _battleController.OnCasualTurnTimedOut += HandleTimedOut;
            _battleController.OnBattleEnded += HandleBattleEnded;
        }

        private void Unbind()
        {
            if (_battleController == null)
                return;
            _battleController.OnCasualTurnTimerUpdated -= HandleTimerUpdated;
            _battleController.OnCasualTurnTimedOut -= HandleTimedOut;
            _battleController.OnBattleEnded -= HandleBattleEnded;
            _battleController = null;
        }

        private void OnDestroy()
        {
            Unbind();
        }

        private void HandleTimerUpdated(float secondsRemaining, int localTimeouts, int opponentTimeouts, int limit)
        {
            // The first reading of a turn sets the bar's full length.
            if (secondsRemaining > _turnLengthSeconds || _turnLengthSeconds <= 0f)
                _turnLengthSeconds = Mathf.Max(1f, secondsRemaining);
            _localTimeouts = localTimeouts;
            _opponentTimeouts = opponentTimeouts;
            _timeoutLimit = limit;
        }

        private void HandleTimedOut(int turnIndex)
        {
            _localTimeouts = Mathf.Max(_localTimeouts + 1, 1);
            _noticeUntil = Time.unscaledTime + TimedOutNoticeSeconds;
            _turnLengthSeconds = 0f;
        }

        private void HandleBattleEnded(BattleResult result)
        {
            _turnLengthSeconds = 0f;
            _noticeUntil = 0f;
            SetGroupVisible(_pillGroup, false);
            SetGroupVisible(_statusGroup, false);
        }

        private void Update()
        {
            float seconds = _battleController != null && _battleController.IsWaitingForPlayerActions
                ? _battleController.CasualTurnSecondsRemaining
                : -1f;
            bool timing = seconds >= 0f;
            if (!timing)
                _turnLengthSeconds = 0f;

            SetGroupVisible(_pillGroup, timing);
            if (timing)
                ApplyCountdown(seconds);

            string status = BuildStatusLine(_localTimeouts, _opponentTimeouts, _timeoutLimit);
            bool showStatus = !string.IsNullOrEmpty(status) && (timing || Time.unscaledTime < _noticeUntil);
            if (_statusLabel != null && showStatus && _statusLabel.text != status)
                _statusLabel.text = status;
            SetGroupVisible(_statusGroup, showStatus);
        }

        private void ApplyCountdown(float seconds)
        {
            Urgency urgency = UrgencyFor(seconds);
            Color color = urgency == Urgency.Critical ? CriticalColor : urgency == Urgency.Warning ? WarningColor : CalmColor;
            if (_timeLabel != null)
            {
                _timeLabel.text = FormatSeconds(seconds);
                _timeLabel.color = color;
                float pulse = urgency == Urgency.Critical ? 1f + 0.08f * Mathf.Abs(Mathf.Sin(Time.unscaledTime * 6f)) : 1f;
                _timeLabel.rectTransform.localScale = new Vector3(pulse, pulse, 1f);
            }

            if (_bar != null)
            {
                _bar.color = color;
                _bar.fillAmount = _turnLengthSeconds > 0f ? Mathf.Clamp01(seconds / _turnLengthSeconds) : 1f;
            }
        }

        private static void SetGroupVisible(CanvasGroup group, bool visible)
        {
            if (group == null)
                return;
            group.alpha = visible ? 1f : 0f;
            group.interactable = false;
            group.blocksRaycasts = false;
        }

        private static CombatTurnTimerViewUGUI Build(RectTransform parent, TMP_FontAsset font)
        {
            var root = new GameObject("CombatTurnTimer", typeof(RectTransform));
            RectTransform rootRect = root.GetComponent<RectTransform>();
            rootRect.SetParent(parent, false);
            rootRect.anchorMin = Vector2.zero;
            rootRect.anchorMax = Vector2.one;
            rootRect.offsetMin = Vector2.zero;
            rootRect.offsetMax = Vector2.zero;
            CombatTurnTimerViewUGUI view = root.AddComponent<CombatTurnTimerViewUGUI>();

            var pill = new GameObject("TimerPill", typeof(RectTransform), typeof(CanvasGroup), typeof(Image));
            RectTransform pillRect = pill.GetComponent<RectTransform>();
            pillRect.SetParent(rootRect, false);
            pillRect.anchorMin = PillAnchor;
            pillRect.anchorMax = PillAnchor;
            pillRect.sizeDelta = PillSize;
            Image pillImage = pill.GetComponent<Image>();
            pillImage.color = PillBackground;
            pillImage.raycastTarget = false;
            view._pillGroup = pill.GetComponent<CanvasGroup>();

            var barObject = new GameObject("Drain", typeof(RectTransform), typeof(Image));
            RectTransform barRect = barObject.GetComponent<RectTransform>();
            barRect.SetParent(pillRect, false);
            barRect.anchorMin = new Vector2(0f, 0f);
            barRect.anchorMax = new Vector2(1f, 0f);
            barRect.pivot = new Vector2(0.5f, 0f);
            barRect.offsetMin = new Vector2(8f, 6f);
            barRect.offsetMax = new Vector2(-8f, 12f);
            view._bar = barObject.GetComponent<Image>();
            view._bar.sprite = WhiteSprite();
            view._bar.type = Image.Type.Filled;
            view._bar.fillMethod = Image.FillMethod.Horizontal;
            view._bar.fillOrigin = (int)Image.OriginHorizontal.Left;
            view._bar.raycastTarget = false;

            view._timeLabel = CreateLabel(pillRect, "Time", font, 30f);
            RectTransform timeRect = view._timeLabel.rectTransform;
            timeRect.offsetMin = new Vector2(8f, 12f);
            timeRect.offsetMax = new Vector2(-8f, -2f);

            var status = new GameObject("TimeoutStatus", typeof(RectTransform), typeof(CanvasGroup));
            RectTransform statusRect = status.GetComponent<RectTransform>();
            statusRect.SetParent(rootRect, false);
            statusRect.anchorMin = PillAnchor;
            statusRect.anchorMax = PillAnchor;
            statusRect.pivot = new Vector2(0.5f, 1f);
            statusRect.anchoredPosition = new Vector2(0f, -PillSize.y * 0.5f - 6f);
            statusRect.sizeDelta = StatusSize;
            view._statusGroup = status.GetComponent<CanvasGroup>();
            view._statusLabel = CreateLabel(statusRect, "Message", font, 22f);
            view._statusLabel.color = WarningColor;

            SetGroupVisible(view._pillGroup, false);
            SetGroupVisible(view._statusGroup, false);
            return view;
        }

        private static TextMeshProUGUI CreateLabel(RectTransform parent, string name, TMP_FontAsset font, float size)
        {
            var textObject = new GameObject(name, typeof(RectTransform), typeof(TextMeshProUGUI));
            RectTransform rect = textObject.GetComponent<RectTransform>();
            rect.SetParent(parent, false);
            rect.anchorMin = Vector2.zero;
            rect.anchorMax = Vector2.one;
            rect.offsetMin = Vector2.zero;
            rect.offsetMax = Vector2.zero;
            TextMeshProUGUI label = textObject.GetComponent<TextMeshProUGUI>();
            if (font != null)
                label.font = font;
            label.alignment = TextAlignmentOptions.Center;
            label.fontSize = size;
            label.color = Color.white;
            label.raycastTarget = false;
            return label;
        }

        // A filled Image needs a sprite to fill; the built-in white texture keeps this asset-free.
        private static Sprite WhiteSprite()
        {
            if (_whiteSprite == null)
            {
                Texture2D texture = Texture2D.whiteTexture;
                _whiteSprite = Sprite.Create(texture, new Rect(0f, 0f, texture.width, texture.height), new Vector2(0.5f, 0.5f));
            }

            return _whiteSprite;
        }
    }
}
