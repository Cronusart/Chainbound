using System.Collections;
using System.Globalization;
using Chainbound.Combat;
using DG.Tweening;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>
    /// One RAM pack card. <see cref="Bind"/> fills it from a <see cref="RamShopCardModel"/> (title, amount, dollar or tender
    /// price, the "+15% RAM" ribbon, the standard + bonus line, badges and Rog's "COVERS IT" stamp). It plays the authored
    /// 8-frame art and a slight unscaled pulse on a child, so focus and press motion can scale the parent, plus the
    /// entrance, ribbon slam, featured shine and purchase reactions. Every tween is unscaled and killed on disable.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class RamBundleCardPresenter : MonoBehaviour, ISelectHandler, IDeselectHandler
    {
        [SerializeField] private Image artImage;
        [SerializeField] private RectTransform pulseRoot;
        [SerializeField] private RectTransform revealRoot;
        [SerializeField] private CanvasGroup revealGroup;
        [SerializeField] private CanvasGroup selectionGlow;
        [SerializeField] private TMP_Text priceLabel;
        [SerializeField] private Sprite[] frames = System.Array.Empty<Sprite>();
        [SerializeField] private int ramAmount;
        [SerializeField] private float framesPerSecond = 8f;
        [SerializeField] private float pulseScale = 1.03f;
        [SerializeField] private float pulseHalfSeconds = 0.9f;
        [SerializeField] private float pulseDelay;
        [SerializeField] private bool featured;

        [Header("Bound parts (found by name when empty)")]
        [SerializeField] private TMP_Text tierLabel;
        [SerializeField] private TMP_Text valueLabel;
        [SerializeField] private TMP_Text amountLabel;
        [SerializeField] private TMP_Text priceNoteLabel;
        [SerializeField] private RectTransform ribbon;
        [SerializeField] private TMP_Text ribbonLabel;
        [SerializeField] private RectTransform badge;
        [SerializeField] private TMP_Text badgeLabel;
        [SerializeField] private RectTransform coversStamp;
        [SerializeField] private Graphic signalBar;
        [SerializeField] private Graphic artHalo;
        [SerializeField] private RectTransform shine;
        [Tooltip("Seconds between shine sweeps on the featured card.")]
        [SerializeField] private float shineInterval = 3.5f;

        /// <summary>The pixel font's + is a 3x3 dot at small sizes, so bonus copy draws it larger.</summary>
        public const string PlusMark = "<voffset=-0.12em><size=150%>+</size></voffset>";

        private static readonly Color DimmedPrice = new Color(0.66f, 0.72f, 0.84f, 1f);
        private static readonly Color LivePrice = new Color(1f, 0.83f, 0.28f, 1f);

        private Coroutine playback;
        private Sequence revealSequence;
        private Sequence valueSequence;
        private Sequence shineSequence;
        private Tweener glowTween;
        private Tween reactionTween;
        private Vector2 revealRestPosition;
        private bool revealPositionCaptured;
        private Quaternion ribbonRestRotation = Quaternion.identity;
        private bool ribbonRestCaptured;
        private CanvasGroup dimGroup;
        private bool partsResolved;
        private RamShopCardModel model;
        private string sku = "";

        public int RamAmount => ramAmount;
        public bool Featured => featured;
        public string Sku => sku;
        public RamShopCardModel Model => model;
        public RectTransform RevealRoot => revealRoot != null ? revealRoot : (RectTransform)transform;

        private void OnEnable()
        {
            if (!Application.isPlaying)
                return;

            ShowFrame(0);
            playback = StartCoroutine(PlayFrames());
            StartPulse();
            SetGlowImmediate(featured ? 0.22f : 0f);
            StartShine();
        }

        private void OnDisable()
        {
            if (playback != null)
            {
                StopCoroutine(playback);
                playback = null;
            }

            DOTween.Kill(this, false);
            revealSequence?.Kill(false);
            revealSequence = null;
            valueSequence?.Kill(false);
            valueSequence = null;
            shineSequence?.Kill(false);
            shineSequence = null;
            glowTween?.Kill(false);
            glowTween = null;
            reactionTween?.Kill(false);
            reactionTween = null;
            if (pulseRoot != null)
                pulseRoot.localScale = Vector3.one;
            ResetReveal();
            ResetValueParts();
        }

        /// <summary>
        /// Fills the card from <paramref name="value"/>; null leaves it unbound (greyed, no price), for when the catalog
        /// hasn't loaded or failed.
        /// </summary>
        public void Bind(RamShopCardModel value)
        {
            ResolveParts();
            model = value;
            if (value == null)
            {
                sku = "";
                SetText(amountLabel, "— RAM");
                SetText(priceLabel, "OFFLINE");
                if (priceLabel != null) priceLabel.color = DimmedPrice;
                SetText(priceNoteLabel, "");
                SetActive(ribbon, false);
                SetActive(badge, false);
                SetActive(coversStamp, false);
                SetPurchasable(false);
                return;
            }

            sku = value.Sku ?? "";
            ramAmount = value.RamAmount;
            bool wasFeatured = featured;
            featured = value.Featured;
            if (value.Frames != null && value.Frames.Length > 0)
            {
                frames = value.Frames;
                ShowFrame(0);
            }

            SetText(tierLabel, value.Title);
            SetText(valueLabel, value.BonusRam > 0
                ? Count(value.StandardRam) + " " + PlusMark + " " + Count(value.BonusRam) + " BONUS"
                : string.IsNullOrWhiteSpace(value.Tagline) ? (value.IsBase ? "STANDARD RATE" : "") : value.Tagline);
            SetText(amountLabel, Count(value.RamAmount) + " RAM");

            if (priceNoteLabel != null)
            {
                SetText(priceLabel, value.PriceText);
                SetText(priceNoteLabel, value.PriceNote);
            }
            else
            {
                SetText(priceLabel, string.IsNullOrEmpty(value.PriceNote)
                    ? value.PriceText
                    : value.PriceText + "\n<size=70%>" + value.PriceNote + "</size>");
            }

            if (priceLabel != null)
                priceLabel.color = value.Purchasable ? LivePrice : DimmedPrice;

            SetActive(ribbon, value.BonusPercent > 0);
            SetText(ribbonLabel, RibbonText(value.BonusPercent));
            string badgeText = value.BestValue ? RamShopCardModels.BestValueBadge : value.Badge;
            SetActive(badge, !string.IsNullOrEmpty(badgeText));
            SetText(badgeLabel, badgeText);
            SetActive(coversStamp, value.CoversRequest);

            if (value.Accent.a > 0.01f)
            {
                if (tierLabel != null) tierLabel.color = value.Accent;
                if (signalBar != null) signalBar.color = value.Accent;
                if (artHalo != null) artHalo.color = new Color(value.Accent.r, value.Accent.g, value.Accent.b, value.Featured ? 0.18f : 0.09f);
                Graphic glow = selectionGlow != null ? selectionGlow.GetComponent<Graphic>() : null;
                if (glow != null) glow.color = value.Accent;
            }

            SetPurchasable(value.Purchasable);
            if (Application.isPlaying && isActiveAndEnabled && wasFeatured != featured)
            {
                SetGlowImmediate(featured ? 0.22f : 0f);
                StartShine();
            }
        }

        /// <summary>Greys a card that can't be bought right now (no price in this tender, checkout closed, busy).</summary>
        public void SetPurchasable(bool purchasable)
        {
            ResolveParts();
            if (dimGroup != null)
                dimGroup.alpha = purchasable ? 1f : 0.5f;
        }

        public void PlayReveal()
        {
            if (revealRoot == null)
                return;

            if (!revealPositionCaptured)
            {
                revealRestPosition = revealRoot.anchoredPosition;
                revealPositionCaptured = true;
            }

            revealSequence?.Kill(false);
            revealRoot.DOKill(false);
            revealRoot.anchoredPosition = revealRestPosition + new Vector2(0f, -48f);
            revealRoot.localScale = Vector3.one * 0.72f;
            revealRoot.localRotation = Quaternion.Euler(0f, 0f, Mathf.Lerp(-5f, 5f, pulseDelay * 2f));
            if (revealGroup != null)
                revealGroup.alpha = 0f;

            float delay = Mathf.Max(0f, pulseDelay) * 0.55f;
            revealSequence = DOTween.Sequence()
                .SetDelay(delay)
                .Append(revealRoot.DOAnchorPos(revealRestPosition, 0.48f).SetEase(Ease.OutCubic))
                .Join(revealRoot.DOScale(1f, 0.5f).SetEase(Ease.OutBack))
                .Join(revealRoot.DOLocalRotate(Vector3.zero, 0.42f).SetEase(Ease.OutCubic))
                .SetUpdate(true)
                .SetTarget(this);

            if (revealGroup != null)
                revealSequence.Join(revealGroup.DOFade(1f, 0.18f).SetEase(Ease.OutQuad));

            revealSequence.AppendCallback(() => FlashGlow(featured ? 0.9f : 0.65f));
            PlayValueReveal(delay + 0.5f);
        }

        /// <summary>The order the card reveals in (0, 1, 2…); staggers the entrance.</summary>
        public void SetRevealOrder(int index)
        {
            pulseDelay = Mathf.Max(0, index) * 0.12f;
        }

        /// <summary>Slams the bonus ribbon in and counts its percentage up; the badge and stamp pop after it.</summary>
        public void PlayValueReveal(float delay)
        {
            ResolveParts();
            valueSequence?.Kill(true);
            valueSequence = DOTween.Sequence().SetDelay(Mathf.Max(0f, delay)).SetUpdate(true).SetTarget(this);
            int target = model != null ? model.BonusPercent : 0;

            if (ribbon != null && ribbon.gameObject.activeSelf)
            {
                CaptureRibbonRest();
                ribbon.localScale = Vector3.one * 2.4f;
                ribbon.localRotation = ribbonRestRotation * Quaternion.Euler(0f, 0f, -14f);
                SetText(ribbonLabel, RibbonText(0));
                valueSequence.Append(ribbon.DOScale(1f, 0.26f).SetEase(Ease.OutBack, 2.2f));
                valueSequence.Join(ribbon.DOLocalRotateQuaternion(ribbonRestRotation, 0.26f).SetEase(Ease.OutQuad));
                valueSequence.Append(DOTween.To(() => 0, v => SetText(ribbonLabel, RibbonText(v)), target, 0.45f)
                    .SetEase(Ease.OutQuad));
            }

            if (badge != null && badge.gameObject.activeSelf)
            {
                badge.localScale = Vector3.zero;
                valueSequence.Insert(0.1f, badge.DOScale(1f, 0.3f).SetEase(Ease.OutBack));
            }

            if (coversStamp != null && coversStamp.gameObject.activeSelf)
            {
                coversStamp.localScale = Vector3.one * 2.6f;
                valueSequence.Append(coversStamp.DOScale(1f, 0.22f).SetEase(Ease.OutBack, 1.8f));
                valueSequence.Append(RevealRoot.DOPunchAnchorPos(new Vector2(0f, -10f), 0.25f, 8, 0.6f));
            }
        }

        /// <summary>A short pop when this pack was just bought.</summary>
        public void PlayPurchasePop()
        {
            reactionTween?.Kill(true);
            reactionTween = RevealRoot.DOPunchScale(new Vector3(0.22f, 0.22f, 0f), 0.5f, 7, 0.55f).SetUpdate(true).SetTarget(this);
        }

        /// <summary>A shake when a purchase of this pack failed.</summary>
        public void PlayFailureShake()
        {
            reactionTween?.Kill(true);
            reactionTween = RevealRoot.DOShakeAnchorPos(0.45f, new Vector2(18f, 4f), 26, 90f, false, true).SetUpdate(true).SetTarget(this);
        }

        public void SetTenderPrice(RamTender tender, string requestedTender)
        {
            if (priceLabel == null || model != null)
                return;

            if (tender == null)
            {
                string label = string.IsNullOrWhiteSpace(requestedTender) ? "SOL" : requestedTender.ToUpperInvariant();
                priceLabel.text = $"QUOTE IN {label}";
                priceLabel.color = DimmedPrice;
                return;
            }

            string symbol = string.IsNullOrWhiteSpace(tender.tender)
                ? (string.IsNullOrWhiteSpace(requestedTender) ? "SOL" : requestedTender)
                : tender.tender;
            priceLabel.text = $"{tender.FormatAmount()} {symbol.ToUpperInvariant()}";
            priceLabel.color = LivePrice;
        }

        public void OnSelect(BaseEventData eventData)
        {
            AnimateGlow(0.95f, 0.14f);
            if (pulseRoot != null)
            {
                pulseRoot.DOKill(false);
                pulseRoot.DOScale(Mathf.Max(1.08f, pulseScale), 0.18f)
                    .SetEase(Ease.OutBack)
                    .SetUpdate(true)
                    .SetTarget(this);
            }
        }

        public void OnDeselect(BaseEventData eventData)
        {
            AnimateGlow(featured ? 0.22f : 0f, 0.18f);
            StartPulse();
        }

        private void ResolveParts()
        {
            if (partsResolved)
                return;
            partsResolved = true;
            // Unassigned serialized fields can hold the Editor's fake null, so these use Unity's == rather than ??=.
            if (tierLabel == null) tierLabel = FindPart<TMP_Text>("TierLabel");
            if (valueLabel == null) valueLabel = FindPart<TMP_Text>("ValueLabel");
            if (amountLabel == null) amountLabel = FindPart<TMP_Text>("RamAmountLabel");
            if (priceNoteLabel == null) priceNoteLabel = FindPart<TMP_Text>("PriceNoteLabel");
            if (ribbon == null) ribbon = FindPart<RectTransform>("DiscountRibbon");
            if (ribbonLabel == null && ribbon != null)
                ribbonLabel = ribbon.GetComponentInChildren<TMP_Text>(true);
            if (badge == null) badge = FindPart<RectTransform>("Badge");
            if (badgeLabel == null && badge != null)
                badgeLabel = badge.GetComponentInChildren<TMP_Text>(true);
            if (coversStamp == null) coversStamp = FindPart<RectTransform>("CoversStamp");
            if (signalBar == null) signalBar = FindPart<Graphic>("SignalBar");
            if (artHalo == null) artHalo = FindPart<Graphic>("ArtHalo");
            if (shine == null) shine = FindPart<RectTransform>("Shine");
            Transform press = revealRoot != null ? revealRoot.Find("PressRoot") : null;
            if (press != null)
            {
                dimGroup = press.GetComponent<CanvasGroup>();
                if (dimGroup == null && Application.isPlaying)
                    dimGroup = press.gameObject.AddComponent<CanvasGroup>();
            }
        }

        private T FindPart<T>(string partName) where T : Component
        {
            foreach (Transform child in GetComponentsInChildren<Transform>(true))
            {
                if (child.name == partName)
                    return child.GetComponent<T>();
            }

            return null;
        }

        private void CaptureRibbonRest()
        {
            if (ribbonRestCaptured || ribbon == null)
                return;
            ribbonRestRotation = ribbon.localRotation;
            ribbonRestCaptured = true;
        }

        private void ResetValueParts()
        {
            if (ribbon != null)
            {
                if (ribbonRestCaptured)
                    ribbon.localRotation = ribbonRestRotation;
                ribbon.localScale = Vector3.one;
            }

            if (badge != null) badge.localScale = Vector3.one;
            if (coversStamp != null) coversStamp.localScale = Vector3.one;
            if (model != null)
                SetText(ribbonLabel, RibbonText(model.BonusPercent));
            if (shine != null) shine.gameObject.SetActive(false);
        }

        /// <summary>A light band sweeps across the featured card every few seconds.</summary>
        private void StartShine()
        {
            shineSequence?.Kill(false);
            shineSequence = null;
            if (shine == null)
                ResolveParts();
            if (shine == null)
                return;

            shine.gameObject.SetActive(featured);
            if (!featured || !Application.isPlaying)
                return;

            var band = shine.parent as RectTransform;
            float width = band != null ? band.rect.width : 300f;
            float from = -width * 0.75f;
            float to = width * 0.75f;
            float y = shine.anchoredPosition.y;
            shine.anchoredPosition = new Vector2(from, y);
            shineSequence = DOTween.Sequence()
                .AppendInterval(Mathf.Max(0.5f, shineInterval - 0.7f))
                .AppendCallback(() => shine.anchoredPosition = new Vector2(from, y))
                .Append(shine.DOAnchorPosX(to, 0.7f).SetEase(Ease.InOutSine))
                .SetLoops(-1)
                .SetUpdate(true)
                .SetTarget(this);
        }

        /// <summary>"+15% RAM", with the plus drawn large.</summary>
        public static string RibbonText(int percent)
        {
            return PlusMark + percent.ToString(CultureInfo.InvariantCulture) + "% RAM";
        }

        private static string Count(long value)
        {
            return value.ToString("N0", CultureInfo.InvariantCulture);
        }

        private static void SetText(TMP_Text label, string text)
        {
            if (label != null)
                label.text = text ?? "";
        }

        private static void SetActive(Component part, bool active)
        {
            if (part != null && part.gameObject.activeSelf != active)
                part.gameObject.SetActive(active);
        }

        private void ShowFrame(int index)
        {
            if (artImage == null || frames == null || frames.Length == 0)
                return;

            Sprite sprite = frames[index % frames.Length];
            if (sprite != null)
                artImage.sprite = sprite;
        }

        private IEnumerator PlayFrames()
        {
            if (frames == null || frames.Length <= 1)
                yield break;

            float wait = 1f / Mathf.Max(1f, framesPerSecond);
            int index = 0;
            while (isActiveAndEnabled)
            {
                ShowFrame(index);
                yield return new WaitForSecondsRealtime(wait);
                index = (index + 1) % Mathf.Max(1, frames.Length);
            }
        }

        private void StartPulse()
        {
            if (pulseRoot == null)
                return;

            pulseRoot.DOKill(false);
            pulseRoot.localScale = Vector3.one;
            pulseRoot
                .DOScale(Mathf.Max(1f, pulseScale), Mathf.Max(0.2f, pulseHalfSeconds))
                .SetEase(Ease.InOutSine)
                .SetLoops(-1, LoopType.Yoyo)
                .SetDelay(Mathf.Max(0f, pulseDelay))
                .SetUpdate(true)
                .SetTarget(this);
        }

        private void FlashGlow(float peak)
        {
            if (selectionGlow == null)
                return;

            glowTween?.Kill(false);
            selectionGlow.alpha = featured ? 0.22f : 0f;
            glowTween = selectionGlow.DOFade(peak, 0.16f)
                .SetEase(Ease.OutQuad)
                .SetLoops(2, LoopType.Yoyo)
                .SetUpdate(true)
                .SetTarget(this)
                .OnComplete(() => selectionGlow.alpha = featured ? 0.22f : 0f);
        }

        private void AnimateGlow(float alpha, float duration)
        {
            if (selectionGlow == null)
                return;

            glowTween?.Kill(false);
            glowTween = selectionGlow.DOFade(alpha, duration)
                .SetEase(Ease.OutQuad)
                .SetUpdate(true)
                .SetTarget(this);
        }

        private void SetGlowImmediate(float alpha)
        {
            if (selectionGlow != null)
                selectionGlow.alpha = alpha;
        }

        private void ResetReveal()
        {
            if (revealRoot != null)
            {
                if (revealPositionCaptured)
                    revealRoot.anchoredPosition = revealRestPosition;
                revealRoot.localScale = Vector3.one;
                revealRoot.localRotation = Quaternion.identity;
            }

            if (revealGroup != null)
                revealGroup.alpha = 1f;
            SetGlowImmediate(featured ? 0.22f : 0f);
        }
    }
}
