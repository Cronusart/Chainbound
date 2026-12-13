using System.Collections.Generic;
using DG.Tweening;
using SignalJam.UI.MenuNavigation.PartyTab;
using UnityEngine;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation
{
    public partial class ChainlingDetailScreen
    {
        [Header("Bound encyclopedia")]
        [SerializeField] private BoundBookSettings binding = new BoundBookSettings();
        [SerializeField] private MonoBehaviour archiveCoverSource;
        private BoundBookPresenter boundView;
        private RectTransform boundFooter;
        private Vector2 footerHome;
        private readonly Dictionary<Graphic,bool> paperVisibility = new Dictionary<Graphic,bool>();

        private bool PresentBoundBook(bool preview = false)
        {
            if (!Application.isPlaying || capturePresentation || !IsPrefabAuthored ||
                !bookPageGroup || sheetStackRoot != bookPageRoot || bookPageGroup.transform != sheetStackRoot ||
                binding == null || !binding.enabled || entry?.snapshot == null)
                return false;

            var snapshot = entry.snapshot;
            if (!preview && (dataSourceMode != ChainlingsDataSourceMode.Production ||
                ChainlingPlayerTerms.ResolveArchiveState(snapshot) != ArchiveBindingState.Anchored))
                return false;

            Sprite art = preview ? binding.previewArt : null;
            if (!preview && archiveCoverSource && archiveCoverSource is IBoundCoverSource source &&
                !string.IsNullOrWhiteSpace(snapshot.nftMintAddress))
                art = source.FindCoverForArchive(snapshot.nftMintAddress);
            if (!art && portraitImage) art = portraitImage.sprite;

            ResetBookTransform();
            boundView = BoundBookPresenter.Create(bookPageGroup, binding, art, () => AnimateBinding(true));
            boundFooter = closeButton.transform.parent as RectTransform;
            if (boundFooter && boundFooter.parent == transform)
            {
                footerHome = boundFooter.anchoredPosition;
                boundFooter.anchoredPosition = new Vector2(footerHome.x, 0);
            }
            else boundFooter = null;
            SetBookSheets();
            PlaySfx(PlayerMenuSfxCue.PanelSwitch);
            pageLanded?.TrySetResult(true);
            return true;
        }

        // Do not change child activation: the dossier owns binding and selectable order.
        private void SetBookSheets()
        {
            CacheSheets();
            for (int i=0; i<stackSheets.Count; ++i)
            {
                var sheet = stackSheets[i];
                sheet.localRotation = Quaternion.identity;
                sheet.anchoredPosition = Vector2.zero;
                if (!sheet.TryGetComponent<Graphic>(out var paper)) continue;
                if (!paperVisibility.ContainsKey(paper)) paperVisibility.Add(paper,paper.enabled);
                paper.enabled = paperVisibility[paper] && i == stackSheets.Count-1;
            }
        }

        private void ReleaseBoundBook()
        {
            if (!boundView) return;
            boundView.Release();
            boundView = null;
            if (boundFooter) boundFooter.anchoredPosition = footerHome;
            boundFooter = null;
            foreach (var item in paperVisibility)
                if (item.Key) item.Key.enabled = item.Value;
            paperVisibility.Clear();
        }

        private void AnimateBinding(bool opening)
        {
            if (!boundView || pageTurnInProgress || closeInProgress) return;
            BeginPageTurn();
            boundView.BeginMotion();
            PlayCaptureSlideSound();
            turnTween = DOTween.Sequence().SetUpdate(true).SetTarget(this);
            turnTween.Append(DOVirtual.Float(0,1,Mathf.Max(.2f,binding.openSeconds),
                t => boundView.Hinge(t,opening)).SetEase(Ease.Linear));
            turnTween.OnComplete(() =>
            {
                turnTween = null;
                EndPageTurn();
                if (opening)
                {
                    boundView.Read();
                    SelectDefaultTab();
                }
                else boundView.Inspect();
            });
        }

        private void TurnBoundLeaf(int direction, System.Action swap, System.Action settled)
        {
            BeginPageTurn();
            boundView.BeginMotion();
            PlayCaptureSlideSound();
            float seconds = Mathf.Max(.18f,sheetFanDuration+sheetSlideDuration+sheetSettleDuration);
            turnTween = DOTween.Sequence().SetUpdate(true).SetTarget(this);
            turnTween.Append(DOVirtual.Float(0,.5f,seconds*.5f,
                t => boundView.Curl(t,direction)).SetEase(Ease.InSine));
            turnTween.AppendCallback(() =>
            {
                swap?.Invoke();
                SetBookSheets();
            });
            turnTween.Append(DOVirtual.Float(.5f,1,seconds*.5f,
                t => boundView.Curl(t,direction)).SetEase(Ease.OutSine));
            turnTween.OnComplete(() =>
            {
                turnTween = null;
                EndPageTurn();
                boundView.Read();
                settled?.Invoke();
            });
        }

#if UNITY_EDITOR
        [ContextMenu("Preview Bound encyclopedia in Play Mode")]
        private void PreviewBoundBook()
        {
            if (!Application.isPlaying || !IsVisible || capturePresentation || closeInProgress ||
                pageTurnInProgress || entry?.snapshot == null || !IsPrefabAuthored) return;
            KillPageTween(true);
            ReleaseBoundBook();
            ShowIndexFace();
            PresentBoundBook(true);
        }
#endif
    }
}
