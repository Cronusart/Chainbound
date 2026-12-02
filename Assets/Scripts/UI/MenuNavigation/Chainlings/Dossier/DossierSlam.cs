using System;
using DG.Tweening;
using UnityEngine;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>
    /// The rubber-stamp slam for a mark on a dossier page (the report card's grade, the move's rarity stamp): the mark
    /// drops onto the paper from above, big and faint, and lands with a squash that jolts the card it hits. A mark with a
    /// red pencil ring (the grade's circle) then has it drawn in, frame by frame. Unscaled time, so it plays while a
    /// battle is paused. <see cref="Hold"/> keeps a mark out of sight until its slam; <see cref="Rest"/> shows it as the
    /// prefab draws it.
    /// </summary>
    public static class DossierSlam
    {
        /// <summary>The drop; a mark lands <c>delay + DropSeconds</c> after <see cref="Play"/>.</summary>
        public const float DropSeconds = 0.2f;

        private const float DropScale = 2.4f;
        private const float DropTilt = 14f;
        private const float SquashSeconds = 0.2f;

        /// <summary>Keeps the mark and its ring (if any) out of sight until <see cref="Play"/> drops it.</summary>
        public static void Hold(RectTransform mark, DossierPencilMark ring)
        {
            if (mark == null)
                return;
            DOTween.Complete(mark);
            GroupOf(mark).alpha = 0f;
            if (ring != null)
                ring.Hide();
        }

        /// <summary>Shows the mark and its finished ring (if any) at rest, finishing any slam still in the air.</summary>
        public static void Rest(RectTransform mark, DossierPencilMark ring)
        {
            if (mark == null)
                return;
            DOTween.Complete(mark);
            CanvasGroup group = mark.GetComponent<CanvasGroup>();
            if (group != null)
                group.alpha = 1f;
            if (ring != null)
                ring.ShowDrawn();
        }

        /// <summary>
        /// Drops the mark after <paramref name="delay"/> seconds. <paramref name="onLanded"/> runs as it hits the paper,
        /// the moment for a stamp sound; once the squash settles, the ring (if any) is drawn in. The mark comes to rest at
        /// the scale and angle it had when this was called.
        /// </summary>
        public static Sequence Play(RectTransform mark, DossierPencilMark ring, RectTransform card, float delay, Action onLanded)
        {
            if (mark == null)
                return null;

            DOTween.Complete(mark);
            CanvasGroup group = GroupOf(mark);
            Vector3 restScale = mark.localScale;
            Vector3 restEuler = mark.localEulerAngles;
            group.alpha = 0f;
            if (ring != null)
                ring.Hide();
            mark.localScale = restScale * DropScale;
            mark.localEulerAngles = restEuler + new Vector3(0f, 0f, DropTilt);

            Sequence slam = DOTween.Sequence().SetUpdate(true).SetTarget(mark);
            slam.AppendInterval(Mathf.Max(0f, delay));
            slam.Append(mark.DOScale(restScale, DropSeconds).SetEase(Ease.InQuad));
            slam.Join(mark.DOLocalRotate(restEuler, DropSeconds).SetEase(Ease.OutQuad));
            slam.Join(group.DOFade(1f, DropSeconds * 0.6f).SetEase(Ease.OutQuad));
            slam.AppendCallback(() => onLanded?.Invoke());
            slam.Append(mark.DOPunchScale(new Vector3(restScale.x * 0.14f, -restScale.y * 0.1f, 0f), SquashSeconds, 6, 0.6f));
            if (card != null)
                slam.Join(card.DOPunchScale(new Vector3(0.018f, -0.024f, 0f), SquashSeconds + 0.02f, 8, 0.6f));
            if (ring != null)
                slam.Append(ring.DrawIn());
            return slam;
        }

        private static CanvasGroup GroupOf(RectTransform mark)
        {
            CanvasGroup group = mark.GetComponent<CanvasGroup>();
            if (group != null)
                return group;
            group = mark.gameObject.AddComponent<CanvasGroup>();
            group.interactable = false;
            group.blocksRaycasts = false;
            return group;
        }
    }
}
