using System;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>
    /// One authored row on a dossier page (a loadout slot, a move, a curriculum entry, a style option). Holds references
    /// to its parts so the prefab can be restyled freely; pages fill only the parts a row uses and hide the rest.
    /// Raises <see cref="Focused"/> when gamepad or touch selection lands on it, so the page can update its details card.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class DossierRowView : MonoBehaviour, ISelectHandler
    {
        [SerializeField] private Button button;
        [SerializeField] private Image background;
        [SerializeField] private Image icon;
        [SerializeField] private Image pip;
        [SerializeField] private TMP_Text title;
        [SerializeField] private TMP_Text meta;
        [SerializeField] private TMP_Text value;
        [SerializeField] private TMP_Text chip;
        [SerializeField] private Image chipBackground;
        [SerializeField] private DossierStamp stamp;
        [SerializeField] private GameObject lockMark;
        [SerializeField] private DossierArrowZone previousArrow;
        [SerializeField] private DossierArrowZone nextArrow;

        private Color authoredBackground = Color.white;
        private bool backgroundCaptured;
        private Color? bookAccent;
        private Color chipTint;

        internal void SetBookAccent(Color? accent)
        {
            if (!chipBackground) return;
            if (!bookAccent.HasValue) chipTint=chipBackground.color;
            bookAccent=accent;
            chipBackground.color=accent ?? chipTint;
        }

        public event Action<DossierRowView> Focused;

        public Button Button => button;
        public DossierArrowZone PreviousArrow => previousArrow;
        public DossierArrowZone NextArrow => nextArrow;
        public TMP_Text Title => title;

        /// <summary>Free-form data the page binds to this row (a move item, a slot index, a style slot).</summary>
        public object Payload { get; set; }

        private void Awake()
        {
            if (button == null)
                button = GetComponent<Button>();
            CaptureBackground();
        }

        public void OnSelect(BaseEventData eventData)
        {
            Focused?.Invoke(this);
        }

        public void SetTitle(string text) => SetText(title, text);
        public void SetMeta(string text) => SetText(meta, text);
        public void SetValue(string text) => SetText(value, text);

        public void SetValue(string text, Color ink)
        {
            SetText(value, text);
            if (value != null)
                value.color = ink;
        }

        public void SetIcon(Sprite sprite)
        {
            if (icon == null)
                return;
            icon.sprite = sprite;
            icon.enabled = sprite != null;
        }

        public void SetPip(Color? color)
        {
            if (pip == null)
                return;
            pip.enabled = color.HasValue;
            if (color.HasValue)
                pip.color = color.Value;
        }

        /// <summary>
        /// Shows a small filled chip (FREE, ON KAI, NEW) in the given ink; the label keeps its authored paper colour.
        /// Null or empty text hides it.
        /// </summary>
        public void SetChip(string text, Color ink)
        {
            bool show = !string.IsNullOrEmpty(text);
            if (chip != null)
            {
                chip.gameObject.SetActive(show);
                chip.text = text ?? "";
            }

            if (chipBackground != null)
            {
                chipBackground.gameObject.SetActive(show);
                float alpha = bookAccent.HasValue ? chipTint.a : chipBackground.color.a;
                chipTint = new Color(ink.r, ink.g, ink.b, alpha);
                chipBackground.color = bookAccent ?? chipTint;
            }
        }

        public void SetStamp(string text)
        {
            if (stamp == null)
                return;
            if (string.IsNullOrEmpty(text))
                stamp.Hide();
            else
                stamp.Show(text);
        }

        public void SetLocked(bool locked)
        {
            if (lockMark != null)
                lockMark.SetActive(locked);
        }

        public void SetArrowsVisible(bool visible)
        {
            if (previousArrow != null)
                previousArrow.gameObject.SetActive(visible);
            if (nextArrow != null)
                nextArrow.gameObject.SetActive(visible);
        }

        /// <summary>Tints the row card; null restores the authored colour.</summary>
        public void SetBackground(Color? tint)
        {
            CaptureBackground();
            if (background != null)
                background.color = tint ?? authoredBackground;
        }

        public void SetInteractable(bool interactable)
        {
            if (button != null)
                button.interactable = interactable;
        }

        private void CaptureBackground()
        {
            if (backgroundCaptured || background == null)
                return;
            authoredBackground = background.color;
            backgroundCaptured = true;
        }

        private static void SetText(TMP_Text label, string text)
        {
            if (label == null)
                return;
            bool show = !string.IsNullOrEmpty(text);
            label.gameObject.SetActive(show);
            label.text = text ?? "";
        }
    }
}
