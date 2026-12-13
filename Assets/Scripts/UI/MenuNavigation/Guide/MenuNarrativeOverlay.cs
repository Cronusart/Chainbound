using DG.Tweening;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.UI;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>
    /// Narrative on top of the open Player Menu, for tutorials that happen inside it (Rog's RAM shop beat):
    /// - a guide: a pulsing frame around a <see cref="MenuGuideAnchor"/> with a short caption. It never takes input.
    /// - speech: an NPC's line on a panel over the menu. While it shows, the menu holds its navigation and nothing is
    ///   selected, so A advances the line instead of pressing a button behind it; a tap anywhere does the same. B still
    ///   reaches the menu, so the player can always back out (a waiting step then treats the line as done).
    /// World dialogue can't do this: it takes an All input lock, which closes the menu.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class MenuNarrativeOverlay : MonoBehaviour
    {
        [Header("Guide")]
        [SerializeField] private RectTransform guideFrame;
        [SerializeField] private RectTransform guideCaption;
        [SerializeField] private TMP_Text guideCaptionLabel;
        [SerializeField] private Vector2 guidePadding = new Vector2(10f, 8f);

        [Header("Speech")]
        [Tooltip("Full-screen and transparent: eats taps behind the panel and advances the line.")]
        [SerializeField] private Button speechBlocker;
        [SerializeField] private RectTransform speechPanel;
        [SerializeField] private TMP_Text speakerLabel;
        [SerializeField] private TMP_Text lineLabel;
        [SerializeField] private float charactersPerSecond = 48f;

        private string guideAnchorId = "";
        private Tween guidePulse;
        private bool speaking;
        private float typed;
        private int shownFrame;
        private GameObject restoreSelection;
        private MenuInputContextController heldContext;
        private bool releaseHold;

        /// <summary>The overlay of the live Player Menu, if one has woken.</summary>
        public static MenuNarrativeOverlay Current { get; private set; }

        public bool IsSpeaking => speaking;
        public bool IsGuiding => !string.IsNullOrEmpty(guideAnchorId);

        private void Awake()
        {
            Current = this;
            if (speechBlocker != null)
                speechBlocker.onClick.AddListener(Advance);
            SetGuideVisible(false);
            SetSpeechVisible(false);
        }

        private void OnEnable()
        {
            Current = this;
        }

        private void OnDisable()
        {
            HideGuide();
            EndSpeech();
        }

        private void OnDestroy()
        {
            if (Current == this)
                Current = null;
            guidePulse?.Kill();
        }

        /// <summary>Frames the anchor named <paramref name="anchorId"/> whenever it is on screen, with a caption beside it.</summary>
        public void ShowGuide(string anchorId, string caption)
        {
            guideAnchorId = anchorId ?? "";
            if (guideCaptionLabel != null)
                guideCaptionLabel.text = caption ?? "";
            if (guideCaption != null)
                guideCaption.gameObject.SetActive(!string.IsNullOrWhiteSpace(caption));
            guidePulse?.Kill();
            if (guideFrame != null)
            {
                guideFrame.localScale = Vector3.one;
                guidePulse = guideFrame.DOScale(1.06f, 0.45f).SetEase(Ease.InOutSine).SetLoops(-1, LoopType.Yoyo).SetUpdate(true);
            }

            PlaceGuide();
        }

        public void HideGuide()
        {
            guideAnchorId = "";
            guidePulse?.Kill();
            guidePulse = null;
            SetGuideVisible(false);
        }

        /// <summary>Shows one line; it types out, A or a tap completes it, and the next A or tap ends it.</summary>
        public void Say(string speaker, string text)
        {
            if (speakerLabel != null)
                speakerLabel.text = speaker ?? "";
            if (lineLabel != null)
            {
                lineLabel.text = text ?? "";
                lineLabel.maxVisibleCharacters = 0;
            }

            typed = 0f;
            shownFrame = Time.frameCount;
            if (!speaking)
                HoldMenu();
            speaking = true;
            SetSpeechVisible(true);
            if (speechPanel != null)
            {
                speechPanel.DOKill();
                speechPanel.localScale = new Vector3(1f, 0.85f, 1f);
                speechPanel.DOScale(1f, 0.18f).SetEase(Ease.OutBack).SetUpdate(true);
            }
        }

        /// <summary>Hides the line and gives the menu its navigation back.</summary>
        public void EndSpeech()
        {
            if (!speaking)
            {
                SetSpeechVisible(false);
                return;
            }

            speaking = false;
            SetSpeechVisible(false);
            ReleaseMenu();
        }

        private void Update()
        {
            if (speaking)
            {
                int total = lineLabel != null ? lineLabel.textInfo.characterCount : 0;
                if (lineLabel != null && lineLabel.maxVisibleCharacters < total)
                {
                    typed += Time.unscaledDeltaTime * Mathf.Max(1f, charactersPerSecond);
                    lineLabel.maxVisibleCharacters = Mathf.Min(total, Mathf.FloorToInt(typed));
                }

                if (Time.frameCount > shownFrame && SubmitPressed())
                    Advance();
            }
        }

        private void LateUpdate()
        {
            if (IsGuiding)
                PlaceGuide();
        }

        private void Advance()
        {
            if (!speaking || Time.frameCount <= shownFrame)
                return;

            if (lineLabel != null && lineLabel.maxVisibleCharacters < lineLabel.textInfo.characterCount)
            {
                lineLabel.maxVisibleCharacters = lineLabel.textInfo.characterCount;
                typed = lineLabel.maxVisibleCharacters;
                shownFrame = Time.frameCount;
                return;
            }

            EndSpeech();
        }

        private void PlaceGuide()
        {
            var overlay = (RectTransform)transform;
            if (!MenuGuideAnchor.TryFind(guideAnchorId, this, out RectTransform target) || guideFrame == null)
            {
                SetGuideVisible(false);
                return;
            }

            var corners = new Vector3[4];
            target.GetWorldCorners(corners);
            Vector2 min = overlay.InverseTransformPoint(corners[0]);
            Vector2 max = overlay.InverseTransformPoint(corners[2]);
            Vector2 center = (min + max) * 0.5f - overlay.rect.center;
            guideFrame.anchorMin = guideFrame.anchorMax = new Vector2(0.5f, 0.5f);
            guideFrame.anchoredPosition = center;
            guideFrame.sizeDelta = (max - min) + guidePadding * 2f;
            if (guideCaption != null && guideCaption.gameObject.activeSelf)
            {
                // Beside the frame, on the side with more room.
                float side = center.x > 0f ? -1f : 1f;
                guideCaption.anchorMin = guideCaption.anchorMax = new Vector2(0.5f, 0.5f);
                guideCaption.anchoredPosition = center + new Vector2(side * (guideFrame.sizeDelta.x * 0.5f + guideCaption.rect.width * 0.5f + 18f), 0f);
            }

            SetGuideVisible(true);
        }

        private void SetGuideVisible(bool visible)
        {
            if (guideFrame != null && guideFrame.gameObject.activeSelf != visible)
                guideFrame.gameObject.SetActive(visible);
            if (!visible && guideCaption != null && guideCaption.gameObject.activeSelf)
                guideCaption.gameObject.SetActive(false);
            else if (visible && guideCaption != null && guideCaptionLabel != null && !string.IsNullOrWhiteSpace(guideCaptionLabel.text) && !guideCaption.gameObject.activeSelf)
                guideCaption.gameObject.SetActive(true);
        }

        private void SetSpeechVisible(bool visible)
        {
            if (speechBlocker != null && speechBlocker.gameObject.activeSelf != visible)
                speechBlocker.gameObject.SetActive(visible);
            if (speechPanel != null && speechPanel.gameObject.activeSelf != visible)
                speechPanel.gameObject.SetActive(visible);
        }

        private void HoldMenu()
        {
            EventSystem events = EventSystem.current;
            restoreSelection = events != null ? events.currentSelectedGameObject : null;
            PlayerMenuController menu = GetComponentInParent<PlayerMenuController>();
            heldContext = menu != null ? menu.GetComponentInChildren<MenuInputContextController>(true) : null;
            releaseHold = heldContext != null && !heldContext.HasAnimationHold;
            if (releaseHold)
                heldContext.SetAnimationHold(true);
            if (events != null)
                events.SetSelectedGameObject(null);
        }

        private void ReleaseMenu()
        {
            if (heldContext != null && releaseHold)
                heldContext.SetAnimationHold(false);
            heldContext = null;
            releaseHold = false;
            EventSystem events = EventSystem.current;
            if (events != null && restoreSelection != null && restoreSelection.activeInHierarchy)
                events.SetSelectedGameObject(restoreSelection);
            restoreSelection = null;
        }

        private static bool SubmitPressed()
        {
            if (EventSystem.current != null && EventSystem.current.currentInputModule is InputSystemUIInputModule module &&
                module.submit != null && module.submit.action != null && module.submit.action.WasPressedThisFrame())
                return true;
            if (Gamepad.current != null && Gamepad.current.buttonSouth.wasPressedThisFrame)
                return true;
            return Keyboard.current != null && (Keyboard.current.enterKey.wasPressedThisFrame || Keyboard.current.spaceKey.wasPressedThisFrame);
        }
    }
}
