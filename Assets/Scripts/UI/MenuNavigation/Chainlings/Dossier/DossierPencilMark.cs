using System.Collections.Generic;
using DG.Tweening;
using UnityEngine;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>
    /// A red pencil mark on a dossier page, such as the circle around the report card's overall grade, that can draw
    /// itself in frame by frame like a hand circling an answer. The frames are set on the prefab in drawing order; the
    /// last one is the finished mark, which is what the page shows at rest.
    /// </summary>
    [DisallowMultipleComponent]
    [RequireComponent(typeof(Image))]
    public sealed class DossierPencilMark : MonoBehaviour
    {
        [Tooltip("The mark as it is drawn, in order. The last frame is the finished mark the page shows at rest.")]
        [SerializeField] private Sprite[] frames = new Sprite[0];
        [Tooltip("Seconds each frame shows while the mark is drawn in.")]
        [SerializeField, Min(0.01f)] private float frameSeconds = 0.07f;

        private Image image;

        /// <summary>The drawing frames in order; the last is the finished mark.</summary>
        public IReadOnlyList<Sprite> Frames => frames;

        /// <summary>Seconds from the first stroke to the finished mark.</summary>
        public float DrawSeconds => Mathf.Max(0, FrameCount - 1) * frameSeconds;

        /// <summary>Whether the mark is on the page.</summary>
        public bool IsShown => Image.enabled;

        private int FrameCount => frames != null ? frames.Length : 0;

        private Image Image => image != null ? image : image = GetComponent<Image>();

        /// <summary>Takes the mark off the page until it is drawn.</summary>
        public void Hide()
        {
            Image.enabled = false;
        }

        /// <summary>Shows the finished mark.</summary>
        public void ShowDrawn()
        {
            ShowFrame(FrameCount - 1);
        }

        /// <summary>Sets the drawing frames from code, for marks built at runtime. The last frame is the finished mark.</summary>
        public void SetFrames(Sprite[] drawing)
        {
            frames = drawing ?? new Sprite[0];
        }

        /// <summary>
        /// Shows the mark drawn as far as <paramref name="progress"/>: 0 takes it off the page, 1 is the finished mark.
        /// For a mark that follows a held button rather than a timer.
        /// </summary>
        public void SetProgress(float progress)
        {
            if (progress <= 0f || FrameCount == 0)
            {
                Hide();
                return;
            }

            ShowFrame(Mathf.Clamp(Mathf.CeilToInt(progress * FrameCount) - 1, 0, FrameCount - 1));
        }

        /// <summary>
        /// Draws the mark in from its first stroke, one frame every <c>frameSeconds</c> of unscaled time. Completing the
        /// tween early leaves the finished mark showing.
        /// </summary>
        public Tween DrawIn()
        {
            Hide();
            int count = Mathf.Max(1, FrameCount);
            float drawn = 0f;
            return DOTween.To(() => drawn, value =>
                {
                    drawn = value;
                    ShowFrame(Mathf.FloorToInt(value));
                }, count, count * frameSeconds)
                .SetEase(Ease.Linear)
                .SetUpdate(true);
        }

        private void ShowFrame(int index)
        {
            Image target = Image;
            if (FrameCount > 0)
            {
                Sprite sprite = frames[Mathf.Clamp(index, 0, FrameCount - 1)];
                if (sprite != null)
                    target.sprite = sprite;
            }

            target.enabled = true;
        }
    }
}
