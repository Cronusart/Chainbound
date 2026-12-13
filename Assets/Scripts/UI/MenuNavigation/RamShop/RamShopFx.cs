using System;
using System.Collections.Generic;
using System.Globalization;
using DG.Tweening;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>
    /// The RAM shop's motion: the entrance (signal bar wipe, header drop, balance pop), the modal confirm sheet, the
    /// purchase celebration (card pop, RAM chips arcing into the balance while it counts up, a "+1,100 RAM" stamp and a
    /// short palette-locked confetti burst) and the failure stamp. Finds the shop's parts by name and builds its own
    /// pooled FX layer, so it needs no authoring; authored sprites only refine the look. Every tween is unscaled and
    /// killed on disable; <see cref="Skip"/> jumps any celebration to its end state.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class RamShopFx : MonoBehaviour
    {
        [Tooltip("Chip art for the RAM that flies into the balance. Falls back to a plain square.")]
        [SerializeField] private Sprite chipSprite;
        [Tooltip("Backing plate for the stamps. Falls back to the balance well's sprite.")]
        [SerializeField] private Sprite plateSprite;
        [SerializeField] private int chipCount = 10;
        [SerializeField] private int confettiCount = 26;

        // Resurrect 64 picks: orange, yellow, green, blue, light blue, red, lime, white.
        private static readonly Color[] Confetti =
        {
            Hex(0xfb6b1d), Hex(0xf9c22b), Hex(0x1ebc73), Hex(0x4d9be6), Hex(0x8fd3ff), Hex(0xe83b3b), Hex(0xcddf6c), Color.white,
        };

        private static readonly Color SuccessInk = Hex(0xf9c22b);
        private static readonly Color FailureInk = Hex(0xb33831);
        private static readonly Color PlateInk = new Color(0.216f, 0.298f, 0.278f, 0.94f);

        private RectTransform layer;
        private RectTransform header;
        private RectTransform topSignal;
        private RectTransform balanceWell;
        private TMP_Text balanceLabel;
        private RectTransform bundleRow;
        private readonly List<Image> chipPool = new List<Image>();
        private readonly List<Image> confettiPool = new List<Image>();
        private RectTransform stamp;
        private TMP_Text stampLabel;
        private Image stampPlate;
        private CanvasGroup stampGroup;
        private Sequence entrance;
        private Sequence celebration;
        private Sequence sheetIn;
        private Action<long> balanceSink;
        private long celebrationTarget;
        private Vector2 headerRest;
        private bool headerCaptured;
        private MonoBehaviour sfxCache;
        private float lastTick;

        public bool IsCelebrating => celebration != null && celebration.IsActive() && celebration.IsPlaying();

        private void OnDisable()
        {
            StopAll();
        }

        /// <summary>Kills every running effect and puts the shop back in its rest pose.</summary>
        public void StopAll()
        {
            if (IsCelebrating)
                Skip();
            entrance?.Kill(true);
            entrance = null;
            sheetIn?.Kill(true);
            sheetIn = null;
            celebration?.Kill(false);
            celebration = null;
            DOTween.Kill(this, true);
            HidePools();
        }

        /// <summary>The signal bar wipes across, the header drops in and the balance chip pops.</summary>
        public void PlayEntrance()
        {
            Resolve();
            entrance?.Kill(true);
            entrance = DOTween.Sequence().SetUpdate(true).SetTarget(this);
            if (topSignal != null)
            {
                topSignal.localScale = new Vector3(0f, 1f, 1f);
                entrance.Insert(0f, topSignal.DOScaleX(1f, 0.35f).SetEase(Ease.OutCubic));
            }

            if (header != null)
            {
                if (!headerCaptured)
                {
                    headerRest = header.anchoredPosition;
                    headerCaptured = true;
                }

                header.anchoredPosition = headerRest + new Vector2(0f, 36f);
                entrance.Insert(0.05f, header.DOAnchorPos(headerRest, 0.32f).SetEase(Ease.OutBack));
            }

            if (balanceWell != null)
            {
                balanceWell.localScale = Vector3.one;
                entrance.Insert(0.3f, balanceWell.DOPunchScale(new Vector3(0.14f, 0.14f, 0f), 0.35f, 6, 0.6f));
            }
        }

        /// <summary>The backdrop fades in and the confirm sheet slides up into place.</summary>
        public void PlaySheetIn(RectTransform sheet, GameObject backdrop)
        {
            sheetIn?.Kill(true);
            sheetIn = DOTween.Sequence().SetUpdate(true).SetTarget(this);
            if (backdrop != null)
            {
                Graphic dim = backdrop.GetComponent<Graphic>();
                if (dim != null)
                {
                    float alpha = dim.color.a > 0.05f ? dim.color.a : 0.72f;
                    Color color = dim.color;
                    color.a = 0f;
                    dim.color = color;
                    sheetIn.Insert(0f, dim.DOFade(alpha, 0.18f));
                }
            }

            if (sheet != null)
            {
                Vector2 rest = sheet.anchoredPosition;
                sheet.anchoredPosition = rest + new Vector2(0f, -70f);
                sheetIn.Insert(0f, sheet.DOAnchorPos(rest, 0.3f).SetEase(Ease.OutBack));
                CanvasGroup group = sheet.GetComponent<CanvasGroup>();
                if (group != null)
                {
                    group.alpha = 0f;
                    sheetIn.Insert(0f, group.DOFade(1f, 0.16f));
                }
            }
        }

        /// <summary>
        /// The bought card pops, chips arc into the balance while it counts from <paramref name="from"/> to
        /// <paramref name="to"/> (through <paramref name="setBalance"/>), a "+N RAM" stamp slams and confetti bursts.
        /// </summary>
        public void PlaySuccess(RamBundleCardPresenter card, long ram, long from, long to, Action<long> setBalance)
        {
            Resolve();
            if (IsCelebrating)
                Skip();
            celebration?.Kill(false);
            HidePools();

            balanceSink = setBalance;
            celebrationTarget = to;
            setBalance?.Invoke(from);

            Vector2 origin = card != null ? ToLayer(card.RevealRoot) : ToLayer(bundleRow);
            Vector2 target = ToLayer(balanceLabel != null ? balanceLabel.rectTransform : balanceWell);
            celebration = DOTween.Sequence().SetUpdate(true).SetTarget(this);

            if (card != null)
                celebration.InsertCallback(0f, card.PlayPurchasePop);

            ShowStamp("+" + ram.ToString("N0", CultureInfo.InvariantCulture) + " RAM", SuccessInk, ToLayer(bundleRow));
            stamp.localScale = Vector3.one * 2.6f;
            celebration.Insert(0f, stamp.DOScale(1f, 0.26f).SetEase(Ease.OutBack, 2f));
            celebration.InsertCallback(0.18f, () => Cue(PlayerMenuSfxCue.Confirm));
            if (bundleRow != null)
                celebration.Insert(0.2f, bundleRow.DOPunchAnchorPos(new Vector2(0f, -12f), 0.3f, 8, 0.5f));

            int chips = Mathf.Max(1, chipCount);
            for (int i = 0; i < chips; i++)
            {
                Image chip = Pooled(chipPool, "Chip", new Vector2(26f, 26f), chipSprite);
                RectTransform rect = chip.rectTransform;
                Vector2 start = origin + UnityEngine.Random.insideUnitCircle * 40f;
                rect.anchoredPosition = start;
                rect.localScale = Vector3.zero;
                chip.color = Color.white;
                float at = 0.15f + i * 0.05f;
                celebration.Insert(at, rect.DOScale(1f, 0.12f));
                celebration.Insert(at, rect.DOJumpAnchorPos(target, UnityEngine.Random.Range(90f, 170f), 1, 0.55f).SetEase(Ease.InQuad));
                celebration.InsertCallback(at + 0.55f, () =>
                {
                    chip.gameObject.SetActive(false);
                    Tick();
                });
            }

            if (setBalance != null)
            {
                celebration.Insert(0.25f, DOTween.To(() => from, value => setBalance(value), to, 0.9f).SetEase(Ease.OutQuad));
                celebration.InsertCallback(1.15f, () => setBalance(to));
            }

            if (balanceWell != null)
                celebration.Insert(1.05f, balanceWell.DOPunchScale(new Vector3(0.2f, 0.2f, 0f), 0.35f, 7, 0.6f));

            Burst(celebration, 0.3f, ToLayer(bundleRow));
            celebration.InsertCallback(1.0f, () => Cue(PlayerMenuSfxCue.ReviveComplete));
            celebration.Insert(1.6f, stampGroup.DOFade(0f, 0.3f));
            celebration.AppendCallback(HidePools);
        }

        /// <summary>The card shakes and a red stamp lands on it (e.g. "NOT COMPLETED", "DECLINED").</summary>
        public void PlayFailure(RamBundleCardPresenter card, string text)
        {
            Resolve();
            if (IsCelebrating)
                Skip();
            if (card != null)
                card.PlayFailureShake();

            ShowStamp(string.IsNullOrWhiteSpace(text) ? "NOT COMPLETED" : text.Trim().ToUpperInvariant(), FailureInk,
                card != null ? ToLayer(card.RevealRoot) : ToLayer(bundleRow));
            stamp.localScale = Vector3.one * 2.2f;
            stamp.localRotation = Quaternion.Euler(0f, 0f, -8f);
            Sequence failure = DOTween.Sequence().SetUpdate(true).SetTarget(this)
                .Append(stamp.DOScale(1f, 0.2f).SetEase(Ease.OutBack, 1.6f))
                .AppendInterval(1.2f)
                .Append(stampGroup.DOFade(0f, 0.25f));
            failure.AppendCallback(() =>
            {
                if (stamp != null && !IsCelebrating) stamp.gameObject.SetActive(false);
            });
        }

        /// <summary>A or B during a celebration: everything lands at once.</summary>
        public void Skip()
        {
            if (celebration == null)
                return;
            Sequence running = celebration;
            celebration = null;
            running.Kill(false);
            balanceSink?.Invoke(celebrationTarget);
            HidePools();
        }

        private void Resolve()
        {
            if (layer != null)
                return;

            RectTransform root = (RectTransform)transform;
            RectTransform primary = FindRect("PrimaryCenter") ?? root;
            header = FindRect("RamHeader");
            topSignal = FindRect("TopSignal");
            balanceWell = FindRect("BalanceWell");
            Transform balance = FindRect("RamBalanceLabel");
            balanceLabel = balance != null ? balance.GetComponent<TMP_Text>() : null;
            bundleRow = FindRect("BundleRow");
            if (plateSprite == null && balanceWell != null)
            {
                Image wellImage = balanceWell.GetComponent<Image>();
                if (wellImage != null) plateSprite = wellImage.sprite;
            }

            var go = new GameObject("RamShopFxLayer", typeof(RectTransform));
            go.layer = gameObject.layer;
            layer = (RectTransform)go.transform;
            layer.SetParent(primary, false);
            layer.anchorMin = Vector2.zero;
            layer.anchorMax = Vector2.one;
            layer.offsetMin = Vector2.zero;
            layer.offsetMax = Vector2.zero;
            layer.SetAsLastSibling();
            CanvasGroup group = go.AddComponent<CanvasGroup>();
            group.blocksRaycasts = false;
            group.interactable = false;
        }

        private RectTransform FindRect(string partName)
        {
            foreach (Transform child in GetComponentsInChildren<Transform>(true))
            {
                if (child.name == partName)
                    return child as RectTransform;
            }

            return null;
        }

        private Vector2 ToLayer(RectTransform target)
        {
            if (target == null || layer == null)
                return Vector2.zero;
            Vector3 world = target.TransformPoint(target.rect.center);
            // Children of the layer anchor at its centre, which is its pivot: local space is anchored space.
            Vector3 local = layer.InverseTransformPoint(world);
            return new Vector2(local.x, local.y);
        }

        private void ShowStamp(string text, Color ink, Vector2 position)
        {
            if (stamp == null)
            {
                var go = new GameObject("Stamp", typeof(RectTransform), typeof(CanvasRenderer), typeof(Image));
                go.layer = gameObject.layer;
                stamp = (RectTransform)go.transform;
                stamp.SetParent(layer, false);
                stamp.sizeDelta = new Vector2(420f, 96f);
                stampPlate = go.GetComponent<Image>();
                stampPlate.raycastTarget = false;
                stampGroup = go.AddComponent<CanvasGroup>();
                stampGroup.blocksRaycasts = false;
                if (plateSprite != null)
                {
                    stampPlate.sprite = plateSprite;
                    stampPlate.type = Image.Type.Sliced;
                }

                var labelGo = new GameObject("Label", typeof(RectTransform), typeof(CanvasRenderer), typeof(TextMeshProUGUI));
                labelGo.layer = gameObject.layer;
                var labelRect = (RectTransform)labelGo.transform;
                labelRect.SetParent(stamp, false);
                labelRect.anchorMin = Vector2.zero;
                labelRect.anchorMax = Vector2.one;
                labelRect.offsetMin = new Vector2(16f, 6f);
                labelRect.offsetMax = new Vector2(-16f, -6f);
                stampLabel = labelGo.GetComponent<TextMeshProUGUI>();
                stampLabel.raycastTarget = false;
                stampLabel.alignment = TextAlignmentOptions.Center;
                stampLabel.fontStyle = FontStyles.Bold;
                stampLabel.enableAutoSizing = true;
                stampLabel.fontSizeMin = 28f;
                stampLabel.fontSizeMax = 60f;
                stampLabel.textWrappingMode = TextWrappingModes.NoWrap;
                if (balanceLabel != null)
                {
                    stampLabel.font = balanceLabel.font;
                    stampLabel.fontSharedMaterial = balanceLabel.fontSharedMaterial;
                }
            }

            stamp.gameObject.SetActive(true);
            stamp.SetAsLastSibling();
            stamp.anchoredPosition = position;
            stamp.localRotation = Quaternion.identity;
            stampGroup.alpha = 1f;
            stampPlate.color = PlateInk;
            stampLabel.text = text;
            stampLabel.color = ink;
        }

        private void Burst(Sequence sequence, float at, Vector2 origin)
        {
            int count = Mathf.Max(0, confettiCount);
            for (int i = 0; i < count; i++)
            {
                Image bit = Pooled(confettiPool, "Confetti", new Vector2(UnityEngine.Random.Range(8f, 14f), UnityEngine.Random.Range(8f, 14f)), null);
                RectTransform rect = bit.rectTransform;
                rect.anchoredPosition = origin;
                rect.localScale = Vector3.zero;
                rect.localRotation = Quaternion.Euler(0f, 0f, UnityEngine.Random.Range(0f, 90f));
                bit.color = Confetti[i % Confetti.Length];
                Vector2 burst = origin + UnityEngine.Random.insideUnitCircle.normalized * UnityEngine.Random.Range(120f, 300f) + new Vector2(0f, 60f);
                Vector2 land = burst + new Vector2(UnityEngine.Random.Range(-30f, 30f), -UnityEngine.Random.Range(140f, 240f));
                float start = at + UnityEngine.Random.Range(0f, 0.08f);
                sequence.Insert(start, rect.DOScale(1f, 0.08f));
                sequence.Insert(start, rect.DOAnchorPos(burst, 0.42f).SetEase(Ease.OutCubic));
                sequence.Insert(start + 0.42f, rect.DOAnchorPos(land, 0.55f).SetEase(Ease.InQuad));
                sequence.Insert(start, rect.DOLocalRotate(new Vector3(0f, 0f, UnityEngine.Random.Range(180f, 540f)), 0.97f, RotateMode.LocalAxisAdd));
                sequence.Insert(start + 0.65f, bit.DOFade(0f, 0.32f));
            }
        }

        private Image Pooled(List<Image> pool, string name, Vector2 size, Sprite sprite)
        {
            foreach (Image item in pool)
            {
                if (item != null && !item.gameObject.activeSelf)
                {
                    item.gameObject.SetActive(true);
                    item.rectTransform.sizeDelta = size;
                    item.transform.SetAsLastSibling();
                    return item;
                }
            }

            var go = new GameObject(name, typeof(RectTransform), typeof(CanvasRenderer), typeof(Image));
            go.layer = gameObject.layer;
            var rect = (RectTransform)go.transform;
            rect.SetParent(layer, false);
            rect.sizeDelta = size;
            Image image = go.GetComponent<Image>();
            image.raycastTarget = false;
            image.sprite = sprite;
            image.preserveAspect = sprite != null;
            pool.Add(image);
            return image;
        }

        private void HidePools()
        {
            foreach (Image item in chipPool)
                if (item != null) { item.DOKill(); item.rectTransform.DOKill(); item.gameObject.SetActive(false); }
            foreach (Image item in confettiPool)
                if (item != null) { item.DOKill(); item.rectTransform.DOKill(); item.gameObject.SetActive(false); }
            if (stamp != null)
            {
                stamp.DOKill();
                if (stampGroup != null) stampGroup.DOKill();
                stamp.gameObject.SetActive(false);
            }
        }

        private void Tick()
        {
            if (Time.unscaledTime - lastTick < 0.06f)
                return;
            lastTick = Time.unscaledTime;
            Cue(PlayerMenuSfxCue.HealTick);
        }

        private void Cue(PlayerMenuSfxCue cue)
        {
            PlayerMenuSfxResolver.Resolve(null, ref sfxCache)?.PlayCue(cue);
        }

        private static Color Hex(int rgb)
        {
            return new Color(((rgb >> 16) & 0xff) / 255f, ((rgb >> 8) & 0xff) / 255f, (rgb & 0xff) / 255f, 1f);
        }
    }
}
