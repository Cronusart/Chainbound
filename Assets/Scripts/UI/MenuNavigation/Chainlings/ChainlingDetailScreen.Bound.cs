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
        private readonly BoundCoverCache coverCache = new BoundCoverCache();
        private RectTransform boundFooter;
        private Vector2 footerHome;
        private MenuInputContextController bookInput;

        public override void ConfigureInputContext(MenuInputContextController context)
        {
            bookInput = context;
            if (boundView) SyncBookFocus();
            else base.ConfigureInputContext(context);
        }

        private void SyncBookFocus()
        {
            if (!bookInput || !boundView || !IsVisible) return;
            var order = new List<Selectable>();
            CollectNavigationSelectables(order);
            var current = UnityEngine.EventSystems.EventSystem.current;
            var selected = current ? current.currentSelectedGameObject : null;
            Selectable focus = boundView.Closed ? boundView.CoverFocus :
                selected ? selected.GetComponent<Selectable>() : null;
            if (!focus || !order.Contains(focus)) focus = ResolveDefaultNavigationSelection(order);
            bookInput.SetContentNavigation(order,focus,transform);
        }
        private readonly Dictionary<Graphic,bool> paperVisibility = new Dictionary<Graphic,bool>();

        private bool PresentBoundBook(bool preview = false)
        {
#if UNITY_EDITOR
            preview |= previewNextEntry;
            previewNextEntry = false;
#endif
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
            bool fetchAtlas = !preview && !art && supabaseConfig && !string.IsNullOrWhiteSpace(snapshot.nftMintAddress);
            if (!art && portraitImage) art = portraitImage.sprite;

            ResetBookTransform();
            var style = preview ? BoundBookCatalog.Current.Resolve(binding.previewStyle) :
                BoundBookCatalog.Current.Resolve("Tome",snapshot.bindingCluster,snapshot.bindingCoverAsset);
            boundView = BoundBookPresenter.CreateStyled(bookPageGroup,binding,art,() => AnimateBinding(true),style);
            if (preview) boundView.SetAtlas(binding.previewAtlas);
            if (fetchAtlas)
            {
                string url = BoundCoverCache.AtlasUrl(supabaseConfig.supabaseUrl,
                    snapshot.bindingCluster,snapshot.bindingCoverAsset);
                var target = boundView;
                target.StartCoroutine(coverCache.Resolve(url, atlas =>
                {
                    if (target && target == boundView) target.SetAtlas(atlas);
                }));
            }
            boundFooter = closeButton.transform.parent as RectTransform;
            if (boundFooter && boundFooter.parent == transform)
            {
                footerHome = boundFooter.anchoredPosition;
                boundFooter.anchoredPosition = new Vector2(footerHome.x, 0);
            }
            else boundFooter = null;
            SetBookSheets();
            SyncBookFocus();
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
            coverCache.Cancel();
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
            boundView.Print(ResolveFrontSheet(),false);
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
                SyncBookFocus();
            });
        }

        private void TurnBoundLeaf(int direction, System.Action swap, System.Action settled)
        {
            BeginPageTurn();
            boundView.BeginMotion();
            PlayCaptureSlideSound();
            // Print both faces once. Switch the live source under the departing
            // paper before lift, so the exposed region already contains new ink.
            boundView.Print(ResolveFrontSheet(),true);
            swap?.Invoke();
            SetBookSheets();
            boundView.Print(ResolveFrontSheet(),false);
            boundView.Curl(0,direction);
            float seconds = Mathf.Clamp(binding.turnSeconds,.25f,1.5f);
            turnTween = DOTween.Sequence().SetUpdate(true).SetTarget(this);
            turnTween.Append(DOVirtual.Float(0,1,seconds,
                t => boundView.Curl(t,direction)).SetEase(Ease.Linear));
            turnTween.OnComplete(() =>
            {
                turnTween = null;
                EndPageTurn();
                boundView.Read();
                settled?.Invoke();
                SyncBookFocus();
            });
        }

#if UNITY_EDITOR
        private bool previewNextEntry;
        internal void PreviewNextEntry() => previewNextEntry = true;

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
