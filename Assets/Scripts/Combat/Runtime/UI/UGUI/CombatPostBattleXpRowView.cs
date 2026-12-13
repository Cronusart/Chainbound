using DG.Tweening;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Chainbound.Combat
{
    /// <summary>
    /// Combat-safe copy of the Inventory Use popup target row: type icon, name,
    /// compact stars, cycle icon, HP + XP bars, and the XP gained tag under the icon.
    /// Does not reference MenuNavigation.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class CombatPostBattleXpRowView : MonoBehaviour
    {
        public const float RowHeight = 200f;
        public const string XpGainLabelName = "XpGain";

        private static readonly Color PanelColor = new Color(0.216f, 0.306f, 0.290f, 1f);
        private static readonly Color TypePlaceholder = new Color(0.35f, 0.38f, 0.42f, 1f);
        private static readonly Color HpGreen = new Color(0.22f, 0.78f, 0.34f, 1f);
        private static readonly Color HpMissingRed = new Color(0.78f, 0.22f, 0.24f, 1f);
        private static readonly Color XpOrange = new Color(0.95f, 0.55f, 0.18f, 1f);
        private static readonly Color XpTrack = new Color(0.1f, 0.08f, 0.06f, 1f);
        private static readonly Color XpGainAmber = new Color(1f, 0.77f, 0.42f, 1f);
        private static readonly Color NewTagMint = new Color(0.42f, 0.88f, 0.52f, 1f);
        private static readonly Color MilestoneGold = new Color(1f, 0.83f, 0.33f, 1f);

        [SerializeField] private Image panelBackground;
        [SerializeField] private Image typeIcon;
        [SerializeField] private TextMeshProUGUI nameLabel;
        [SerializeField] private CompactStarRatingDisplay starRatingDisplay;
        [SerializeField] private CycleIconDisplay cycleIconDisplay;
        [SerializeField] private Image hpBarBackground;
        [SerializeField] private Image hpFill;
        [SerializeField] private TextMeshProUGUI hpLabel;
        [SerializeField] private Image xpFill;
        [SerializeField] private TextMeshProUGUI xpLabel;
        [SerializeField] private TextMeshProUGUI folioChanceLabel;
        [SerializeField] private TextMeshProUGUI xpGainLabel;

        private int _xpGained;
        private float _xpFromFill;
        private float _xpToFill;
        private bool _hasStarUp;
        private int _previousStars;
        private int _starUpCount;
        private int _masteryCycleCount;
        private int _xpFromEarned;
        private int _xpFromSize;
        private int _xpToEarned;
        private int _xpToSize;
        private Color _xpFillRest = XpOrange;
        private Color _panelRest = PanelColor;
        private bool _restColorsCaptured;

        public static CombatPostBattleXpRowView Create(
            Transform parent,
            Sprite rowBackground,
            Sprite barSprite,
            TMP_FontAsset font)
        {
            var go = new GameObject(
                "XpRow",
                typeof(RectTransform),
                typeof(CanvasRenderer),
                typeof(Image),
                typeof(LayoutElement),
                typeof(CombatPostBattleXpRowView));
            go.transform.SetParent(parent, false);

            CombatPostBattleXpRowView row = go.GetComponent<CombatPostBattleXpRowView>();
            row.BuildLayout(rowBackground, barSprite, font);
            return row;
        }

        public void Bind(
            ChainlingXpReward reward,
            BattleParticipant participant,
            SpeciesDefinitionSO species,
            TypeIconPaletteSO typeIcons,
            CompactStarRatingArtSO starArt,
            CycleIconPaletteSO cyclePalette,
            ProgressionConfigSO progression,
            bool preserveAuthoredPose = false)
        {
            ResolveXpGainLabel();
            CaptureRestColors();
            string displayName = !string.IsNullOrWhiteSpace(reward?.displayName)
                ? reward.displayName
                : !string.IsNullOrWhiteSpace(reward?.speciesId)
                    ? reward.speciesId
                    : "Chainling";
            if (nameLabel != null)
            {
                nameLabel.text = displayName.ToUpperInvariant();
                nameLabel.fontStyle = FontStyles.Bold | FontStyles.UpperCase;
            }

            if (typeIcon != null)
            {
                Sprite icon = null;
                if (typeIcons != null && species != null)
                    icon = typeIcons.GetIcon(species.primaryType);
                typeIcon.sprite = icon;
                typeIcon.enabled = true;
                typeIcon.preserveAspect = true;
                typeIcon.color = icon != null ? Color.white : TypePlaceholder;
            }

            _previousStars = reward != null ? Mathf.Max(0, reward.previousStars) : 0;
            int newStars = reward != null ? Mathf.Max(0, reward.newStars) : 0;
            _starUpCount = 0;
            if (reward != null && reward.starsCrossed != null && reward.starsCrossed.Count > 0)
                _starUpCount = reward.starsCrossed.Count;
            else if (newStars > _previousStars)
                _starUpCount = newStars - _previousStars;
            else if (reward != null && reward.gainedStar)
                _starUpCount = 1;
            _hasStarUp = _starUpCount > 0;
            _masteryCycleCount = reward?.masteryCyclesCompleted != null
                ? reward.masteryCyclesCompleted.Count
                : 0;
            if (starRatingDisplay != null)
            {
                starRatingDisplay.Configure(starArt);
                starRatingDisplay.SetRating(_previousStars, true, false);
            }

            int rebirth = reward != null ? reward.rebirthCount : 0;
            if (cycleIconDisplay != null)
            {
                cycleIconDisplay.Configure(cyclePalette);
                cycleIconDisplay.SetCycleFromRebirthCount(rebirth, true);
            }

            int hp = participant != null ? Mathf.Max(0, participant.endCurrentHp) : 0;
            int maxHp = participant != null ? Mathf.Max(0, participant.endMaxHp) : 0;
            if (reward != null && reward.wasKOd)
                hp = 0;
            float hpFill01 = maxHp > 0 ? Mathf.Clamp01(hp / (float)maxHp) : 0f;
            ApplyHp(hpFill01, maxHp > 0 ? hp + " / " + maxHp : "— / —", hp <= 0);

            _xpFromFill = StarProgressionUtility.GetMilestoneFill01(
                reward != null ? reward.previousMasteryXp : 0,
                rebirth,
                progression);
            _xpToFill = StarProgressionUtility.GetMilestoneFill01(
                reward != null ? reward.newMasteryXp : 0,
                rebirth,
                progression);
            StarProgressionUtility.GetMilestoneSegment(
                reward != null ? reward.previousMasteryXp : 0,
                rebirth,
                progression,
                out _xpFromEarned,
                out _xpFromSize,
                out _);
            StarProgressionUtility.GetMilestoneSegment(
                reward != null ? reward.newMasteryXp : 0,
                rebirth,
                progression,
                out _xpToEarned,
                out _xpToSize,
                out _);
            SetBarFill(xpFill, _xpFromFill);
            SetXpLabel(_xpFromEarned, _xpFromSize);
            SetFolioChance(0, false, false);
            _xpGained = reward != null ? Mathf.Max(0, reward.xpEarned) : 0;
            // The tag counts up with the bar; when the bar has nothing to animate it shows the total at once.
            SetXpGain(_xpGained > 0 ? (HasXpProgress ? 0 : _xpGained) : -1);
            if (preserveAuthoredPose)
                transform.localScale = Vector3.one;
            else
                PrepareHidden();
        }

        public int StarUpCount => _starUpCount;

        public bool HasStarUp => _hasStarUp;

        public int MasteryCycleCount => _masteryCycleCount;

        public bool HasProgressionMilestone => _starUpCount > 0 || _masteryCycleCount > 0;

        public bool HasXpProgress
        {
            get
            {
                float target = ResolveXpShareTarget();
                return Mathf.Abs(target - _xpFromFill) > 0.001f;
            }
        }

        public void PrepareHidden()
        {
            transform.localScale = Vector3.zero;
        }

        public Tween PlayAppear()
        {
            Transform target = transform;
            target.DOKill();
            target.localScale = Vector3.zero;
            Sequence sequence = DOTween.Sequence().SetUpdate(true).SetTarget(target);
            sequence.Append(target.DOScale(Vector3.one * 1.12f, 0.18f).SetEase(Ease.OutCubic));
            sequence.Append(target.DOScale(Vector3.one, 0.1f).SetEase(Ease.OutQuad));
            return sequence;
        }

        public Tween PlayXpFill(float duration = 0.5f)
        {
            if (!HasXpProgress)
                return null;

            float fillDuration = Mathf.Max(0.05f, duration);
            SetBarFill(xpFill, _xpFromFill);
            SetXpLabel(_xpFromEarned, HasProgressionMilestone ? _xpFromSize : _xpToSize);
            Sequence sequence = DOTween.Sequence().SetUpdate(true).SetTarget(xpFill);
            sequence.Append(DOFill(xpFill, ResolveXpShareTarget(), fillDuration));
            int labelFrom = _xpFromEarned;
            int labelTo = HasProgressionMilestone ? Mathf.Max(_xpFromSize, _xpFromEarned) : _xpToEarned;
            int labelSize = HasProgressionMilestone ? _xpFromSize : _xpToSize;
            sequence.Join(DOVirtual.Float(labelFrom, labelTo, fillDuration, value =>
            {
                SetXpLabel(Mathf.RoundToInt(value), labelSize);
            }).SetEase(Ease.OutCubic).SetUpdate(true));
            if (_xpGained > 0 && xpGainLabel != null)
            {
                int gained = _xpGained;
                sequence.Join(DOVirtual.Float(0f, gained, fillDuration, value =>
                {
                    SetXpGain(Mathf.RoundToInt(value));
                }).SetEase(Ease.OutCubic).SetUpdate(true));
                Transform tag = xpGainLabel.transform;
                sequence.AppendCallback(() => SetXpGain(gained));
                sequence.Append(tag.DOPunchScale(Vector3.one * 0.22f, 0.28f, 6, 0.6f).SetUpdate(true));
            }

            return sequence;
        }

        /// <summary>Shows a word tag (for example "NEW!" on a Chainling captured this battle) in place of the XP gain.</summary>
        public void ShowTag(string text)
        {
            if (xpGainLabel == null)
                return;
            bool visible = !string.IsNullOrWhiteSpace(text);
            xpGainLabel.gameObject.SetActive(visible);
            if (!visible)
                return;
            xpGainLabel.text = text.Trim();
            xpGainLabel.color = NewTagMint;
        }

        /// <summary>Sets the "+N XP" tag; a negative amount hides it.</summary>
        private void SetXpGain(int amount)
        {
            if (xpGainLabel == null)
                return;
            bool visible = amount >= 0;
            xpGainLabel.gameObject.SetActive(visible);
            if (!visible)
                return;
            xpGainLabel.text = "+" + amount + " XP";
            xpGainLabel.color = XpGainAmber;
        }

        private void ResolveXpGainLabel()
        {
            if (xpGainLabel != null)
                return;
            Transform found = transform.Find(XpGainLabelName);
            if (found != null)
                xpGainLabel = found.GetComponent<TextMeshProUGUI>();
        }

        public Tween PlayMasteryCycle(int stepIndex, float duration = 0.8f)
        {
            if (stepIndex < 0 || stepIndex >= _masteryCycleCount)
                return null;

            bool lastStep = stepIndex >= _masteryCycleCount - 1;
            if (lastStep)
            {
                SetBarFill(xpFill, _xpToFill);
                SetXpLabel(_xpToEarned, _xpToSize);
            }

            if (starRatingDisplay == null)
                return null;

            starRatingDisplay.SetRating(CombatConstants.STAR_MAX, true, false);
            return starRatingDisplay.PlayMasteryCycle(duration);
        }

        public void SetFolioChance(int percent, bool mastery, bool visible = true)
        {
            if (folioChanceLabel == null)
                return;
            folioChanceLabel.gameObject.SetActive(visible);
            if (visible)
                folioChanceLabel.text = StarUpCopy.MoveChanceLabel(percent);
        }

        /// <summary>
        /// The row's cue for a reached milestone, composed beside the star tween: the XP bar flares white, the row
        /// glows gold for a moment, and the gain tag swaps to the milestone (STAR UP!, MAX STARS!, MASTERY!).
        /// Never scales the whole row. Returned paused, like <see cref="PlayStarUp"/>.
        /// </summary>
        public Tween PlayMilestoneFlash(string tag, float duration = 0.5f)
        {
            CaptureRestColors();
            float total = Mathf.Max(0.1f, duration);
            Sequence sequence = DOTween.Sequence().SetUpdate(true).SetTarget(this);
            if (xpFill != null)
            {
                sequence.Insert(0f, xpFill.DOColor(Color.white, total * 0.2f).SetEase(Ease.OutSine));
                sequence.Insert(total * 0.2f, xpFill.DOColor(_xpFillRest, total * 0.8f).SetEase(Ease.InOutSine));
            }

            Image panel = ResolvePanelBackground();
            if (panel != null)
            {
                Color glow = Color.Lerp(_panelRest, MilestoneGold, 0.45f);
                glow.a = _panelRest.a;
                sequence.Insert(0f, panel.DOColor(glow, total * 0.2f).SetEase(Ease.OutSine));
                sequence.Insert(total * 0.2f, panel.DOColor(_panelRest, total * 0.8f).SetEase(Ease.InOutSine));
            }

            if (xpGainLabel != null && !string.IsNullOrWhiteSpace(tag))
            {
                Transform tagTransform = xpGainLabel.transform;
                sequence.InsertCallback(0f, () =>
                {
                    ShowMilestoneTag(tag);
                    tagTransform.localScale = Vector3.one;
                });
                sequence.Insert(0f, tagTransform.DOPunchScale(Vector3.one * 0.3f, Mathf.Min(0.4f, total), 6, 0.6f));
            }

            sequence.Pause();
            return sequence;
        }

        /// <summary>Shows a milestone word in gold in place of the XP gain tag.</summary>
        public void ShowMilestoneTag(string text)
        {
            if (xpGainLabel == null || string.IsNullOrWhiteSpace(text))
                return;
            xpGainLabel.gameObject.SetActive(true);
            xpGainLabel.text = text.Trim();
            xpGainLabel.color = MilestoneGold;
        }

        private void CaptureRestColors()
        {
            if (_restColorsCaptured)
                return;
            if (xpFill != null)
                _xpFillRest = xpFill.color;
            Image panel = ResolvePanelBackground();
            if (panel != null)
                _panelRest = panel.color;
            _restColorsCaptured = true;
        }

        private Image ResolvePanelBackground()
        {
            if (panelBackground == null)
                panelBackground = GetComponent<Image>();
            return panelBackground;
        }

        public Tween PlayStarUp(int stepIndex, float duration = 0.5f)
        {
            if (stepIndex < 0 || stepIndex >= _starUpCount)
                return null;

            bool lastStep = stepIndex >= _starUpCount - 1;
            SetBarFill(xpFill, lastStep ? _xpToFill : 0f);
            SetXpLabel(lastStep ? _xpToEarned : 0, lastStep ? _xpToSize : _xpFromSize);

            int filledAfter = _previousStars + stepIndex + 1;
            Tween starGain = starRatingDisplay != null
                ? starRatingDisplay.PlayStarGain(filledAfter, Mathf.Max(0.05f, duration))
                : null;
            return starGain;
        }

        private float ResolveXpShareTarget()
        {
            return HasProgressionMilestone ? 1f : _xpToFill;
        }

        private void BuildLayout(Sprite rowBackground, Sprite barSprite, TMP_FontAsset font)
        {
            LayoutElement layout = GetComponent<LayoutElement>();
            layout.minHeight = RowHeight;
            layout.preferredHeight = RowHeight;
            layout.flexibleWidth = 1f;
            layout.flexibleHeight = 0f;

            panelBackground = GetComponent<Image>();
            panelBackground.sprite = rowBackground;
            panelBackground.color = PanelColor;
            panelBackground.type = rowBackground != null ? Image.Type.Sliced : Image.Type.Simple;
            panelBackground.pixelsPerUnitMultiplier = 0.2f;
            panelBackground.raycastTarget = false;

            typeIcon = CreateImage("TypeIcon", transform, TypePlaceholder, null, 1f);
            RectTransform iconRect = typeIcon.rectTransform;
            iconRect.anchorMin = new Vector2(0f, 0.5f);
            iconRect.anchorMax = new Vector2(0f, 0.5f);
            iconRect.pivot = new Vector2(0f, 0.5f);
            iconRect.anchoredPosition = new Vector2(32f, 0f);
            iconRect.sizeDelta = new Vector2(100f, 100f);
            typeIcon.preserveAspect = true;

            nameLabel = CreateText("Name", transform, font, 36f, TextAlignmentOptions.Left);
            RectTransform nameRect = nameLabel.rectTransform;
            nameRect.anchorMin = new Vector2(0f, 1f);
            nameRect.anchorMax = new Vector2(1f, 1f);
            nameRect.pivot = new Vector2(0.5f, 1f);
            nameRect.anchoredPosition = new Vector2(-135.5f, -22f);
            nameRect.sizeDelta = new Vector2(-589f, 60f);

            RectTransform starRoot = CreateRect("StarRating", transform);
            starRoot.anchorMin = new Vector2(0f, 1f);
            starRoot.anchorMax = new Vector2(1f, 1f);
            starRoot.pivot = new Vector2(1f, 1f);
            starRoot.anchoredPosition = new Vector2(-300f, -34f);
            starRoot.sizeDelta = new Vector2(-884f, 28f);
            starRatingDisplay = starRoot.gameObject.AddComponent<CompactStarRatingDisplay>();

            RectTransform cycleRoot = CreateRect("CycleIcon", transform);
            cycleRoot.anchorMin = new Vector2(1f, 0.5f);
            cycleRoot.anchorMax = new Vector2(1f, 0.5f);
            cycleRoot.pivot = new Vector2(1f, 0.5f);
            cycleRoot.anchoredPosition = new Vector2(-38f, 0f);
            cycleRoot.sizeDelta = new Vector2(108f, 108f);
            cycleIconDisplay = cycleRoot.gameObject.AddComponent<CycleIconDisplay>();
            cycleIconDisplay.EnsureDefaultLayoutForEditor();

            hpBarBackground = CreateImage("HpBarBackground", transform, new Color(0.08f, 0.12f, 0.1f, 1f), barSprite, 0.2f);
            RectTransform hpBg = hpBarBackground.rectTransform;
            hpBg.anchorMin = new Vector2(0f, 0.5f);
            hpBg.anchorMax = new Vector2(1f, 0.5f);
            hpBg.pivot = new Vector2(0.5f, 0f);
            hpBg.anchoredPosition = new Vector2(-16f, -36f);
            hpBg.sizeDelta = new Vector2(-344f, 44f);

            hpFill = CreateImage("HpBarFill", hpBarBackground.transform, HpGreen, barSprite, 0.2f);
            Stretch(hpFill.rectTransform);
            ConfigureBarFill(hpFill);

            hpLabel = CreateText("HpLabel", hpBarBackground.transform, font, 18f, TextAlignmentOptions.Center);
            Stretch(hpLabel.rectTransform);
            hpLabel.raycastTarget = false;

            Image xpBg = CreateImage("XpBarBackground", transform, XpTrack, barSprite, 0.2f);
            RectTransform xpBgRect = xpBg.rectTransform;
            xpBgRect.anchorMin = new Vector2(0f, 0f);
            xpBgRect.anchorMax = new Vector2(1f, 0f);
            xpBgRect.pivot = new Vector2(0.5f, 0f);
            xpBgRect.anchoredPosition = new Vector2(-16f, 24f);
            xpBgRect.sizeDelta = new Vector2(-344f, 26f);

            xpFill = CreateImage("XpBarFill", xpBg.transform, XpOrange, barSprite, 0.2f);
            Stretch(xpFill.rectTransform);
            ConfigureBarFill(xpFill);

            xpLabel = CreateText("XpLabel", xpBg.transform, font, 16f, TextAlignmentOptions.Center);
            Stretch(xpLabel.rectTransform);
            xpLabel.raycastTarget = false;

            folioChanceLabel = CreateText("FolioChance", transform, font, 17f, TextAlignmentOptions.Right);
            RectTransform chanceRect = folioChanceLabel.rectTransform;
            chanceRect.anchorMin = new Vector2(0.45f, 0f);
            chanceRect.anchorMax = new Vector2(1f, 0f);
            chanceRect.pivot = new Vector2(1f, 0f);
            chanceRect.anchoredPosition = new Vector2(-170f, 54f);
            chanceRect.sizeDelta = new Vector2(-12f, 26f);
            folioChanceLabel.color = new Color(0.93f, 0.86f, 0.68f, 1f);
            folioChanceLabel.raycastTarget = false;

            xpGainLabel = CreateText(XpGainLabelName, transform, font, 22f, TextAlignmentOptions.Center);
            RectTransform gainRect = xpGainLabel.rectTransform;
            gainRect.anchorMin = new Vector2(0f, 0f);
            gainRect.anchorMax = new Vector2(0f, 0f);
            gainRect.pivot = new Vector2(0.5f, 0f);
            gainRect.anchoredPosition = new Vector2(82f, 6f);
            gainRect.sizeDelta = new Vector2(150f, 30f);
            xpGainLabel.color = XpGainAmber;
            xpGainLabel.gameObject.SetActive(false);
        }

        private void SetXpLabel(int earned, int required)
        {
            if (xpLabel == null)
                return;
            xpLabel.text = required > 0
                ? $"{Mathf.Max(0, earned)} / {required}"
                : "";
        }

        private void ApplyHp(float fill01, string label, bool fainted)
        {
            if (hpBarBackground != null)
                hpBarBackground.color = fainted ? HpMissingRed : new Color(0.08f, 0.12f, 0.1f, 1f);
            SetBarFill(hpFill, fill01);
            if (hpFill != null)
            {
                hpFill.color = fainted && fill01 <= 0.001f ? HpMissingRed : HpGreen;
                hpFill.enabled = fill01 > 0.001f;
            }

            if (hpLabel != null)
                hpLabel.text = label;
        }

        private static Tween DOFill(Image fill, float target, float duration)
        {
            float start = GetBarFill(fill);
            return DOVirtual.Float(start, Mathf.Clamp01(target), Mathf.Max(0.01f, duration), value =>
            {
                SetBarFill(fill, value);
            }).SetEase(Ease.OutCubic).SetTarget(fill);
        }

        private static float GetBarFill(Image fill)
        {
            if (fill == null)
                return 0f;
            return Mathf.Clamp01(fill.rectTransform.anchorMax.x);
        }

        private static void SetBarFill(Image fill, float fill01)
        {
            if (fill == null)
                return;
            ConfigureBarFill(fill);
            float clamped = Mathf.Clamp01(fill01);
            RectTransform rect = fill.rectTransform;
            rect.anchorMax = new Vector2(clamped, rect.anchorMax.y);
            fill.enabled = clamped > 0.001f;
        }

        private static void ConfigureBarFill(Image fill)
        {
            if (fill == null)
                return;
            fill.fillAmount = 1f;
            fill.raycastTarget = false;
            bool sliced = fill.sprite != null && fill.sprite.border.sqrMagnitude > 0f;
            fill.type = sliced ? Image.Type.Sliced : Image.Type.Simple;
            RectTransform rect = fill.rectTransform;
            rect.anchorMin = new Vector2(0f, rect.anchorMin.y);
            rect.offsetMin = new Vector2(0f, rect.offsetMin.y);
            rect.offsetMax = new Vector2(0f, rect.offsetMax.y);
        }

        private static Image CreateImage(string name, Transform parent, Color color, Sprite sprite, float ppu)
        {
            var go = new GameObject(name, typeof(RectTransform), typeof(CanvasRenderer), typeof(Image));
            go.transform.SetParent(parent, false);
            Image image = go.GetComponent<Image>();
            image.color = color;
            image.sprite = sprite;
            image.type = sprite != null && sprite.border.sqrMagnitude > 0f ? Image.Type.Sliced : Image.Type.Simple;
            image.pixelsPerUnitMultiplier = ppu;
            image.raycastTarget = false;
            return image;
        }

        private static TextMeshProUGUI CreateText(
            string name,
            Transform parent,
            TMP_FontAsset font,
            float size,
            TextAlignmentOptions alignment)
        {
            var go = new GameObject(name, typeof(RectTransform), typeof(CanvasRenderer), typeof(TextMeshProUGUI));
            go.transform.SetParent(parent, false);
            TextMeshProUGUI text = go.GetComponent<TextMeshProUGUI>();
            if (font != null)
                text.font = font;
            text.fontSize = size;
            text.fontStyle = FontStyles.Bold;
            text.alignment = alignment;
            text.color = Color.white;
            text.raycastTarget = false;
            text.textWrappingMode = TextWrappingModes.NoWrap;
            text.overflowMode = TextOverflowModes.Overflow;
            return text;
        }

        private static RectTransform CreateRect(string name, Transform parent)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(parent, false);
            return go.GetComponent<RectTransform>();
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
