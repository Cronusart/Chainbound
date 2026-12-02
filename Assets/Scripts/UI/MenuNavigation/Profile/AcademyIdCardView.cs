using System;
using System.Text;
using Chainbound.Combat;
using DG.Tweening;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>Art the card can't know by itself: gear icons, the partner's sprites and type colours.</summary>
    public sealed class ProfileCardArt
    {
        public Func<string, Sprite> WearableIcon;
        public Func<string, Sprite> ItemIcon;
        public Func<ChainlingSnapshot, CombatVisualProfileSO> PartnerVisual;
        public Func<ChainlingSnapshot, Color> PartnerStage;
        public Func<ChainlingSnapshot, Color> PartnerPedestal;
    }

    /// <summary>
    /// The Chainbound Academy student ID on the Profile tab, in the dossier's paper-and-stamp language. The front shows
    /// the photo with worn gear, name, earned title, hero stats, the partner and the achievement strip; the back is the
    /// career record. Everything is plain prefab objects (built by AcademyIdCardAuthoring, safe to edit); code only
    /// fills in words, colours and visibility. The share renderer binds a copy of this card to the same model.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class AcademyIdCardView : MonoBehaviour
    {
        public const float FlipHalfSeconds = 0.14f;

        [Header("Faces")]
        [SerializeField] private RectTransform front;
        [SerializeField] private RectTransform back;

        [Header("Front")]
        [SerializeField] private TMP_Text typedLine;
        [SerializeField] private TMP_Text nameLabel;
        [SerializeField] private DossierStamp titleStamp;
        [SerializeField] private DossierStamp statusStamp;
        [SerializeField] private TMP_Text capturesValue;
        [SerializeField] private TMP_Text winsValue;
        [SerializeField] private TMP_Text speciesValue;
        [SerializeField] private Image speciesFill;
        [SerializeField] private ProfilePortraitTurntable playerPhoto;
        [SerializeField] private ProfileGearChipView headChip;
        [SerializeField] private ProfileGearChipView bodyChip;
        [SerializeField] private Image partnerStage;
        [SerializeField] private Image partnerPedestal;
        [SerializeField] private DossierPortrait partnerPortrait;
        [SerializeField] private TMP_Text partnerName;
        [SerializeField] private TMP_Text partnerSpecies;
        [SerializeField] private Image[] partnerStars = new Image[0];
        [SerializeField] private TMP_Text partnerEmpty;
        [SerializeField] private TMP_Text achievementCount;
        [SerializeField] private ProfileAchievementStampView[] achievementStamps = new ProfileAchievementStampView[0];
        [SerializeField] private DossierStamp newStamp;
        [SerializeField] private DossierPencilMark newRing;

        [Header("Back")]
        [SerializeField] private TMP_Text backTypedLine;
        [SerializeField] private TMP_Text[] careerLabels = new TMP_Text[0];
        [SerializeField] private TMP_Text[] careerValues = new TMP_Text[0];
        [SerializeField] private TMP_Text captureRecordLabel;
        [SerializeField] private TMP_Text achievementListLabel;

        [Header("Inks (Resurrect 64)")]
        [SerializeField] private Color titleInk = new Color32(0x37, 0x4E, 0x4A, 0xFF);
        [SerializeField] private Color securedInk = new Color32(0x54, 0x7E, 0x64, 0xFF);
        [SerializeField] private Color guestInk = new Color32(0x62, 0x55, 0x65, 0xFF);
        [SerializeField] private Color newInk = new Color32(0xB3, 0x38, 0x31, 0xFF);
        [SerializeField] private Color starOnInk = new Color32(0x2E, 0x22, 0x2F, 0xFF);
        [SerializeField] private Color starOffInk = new Color32(0x37, 0x4E, 0x4A, 0x40);
        [SerializeField] private Color emptyStageInk = new Color32(0x92, 0xA9, 0x84, 0xFF);
        [SerializeField] private Color[] achievementInks =
        {
            new Color32(0xB3, 0x38, 0x31, 0xFF),
            new Color32(0x4D, 0x65, 0xB4, 0xFF),
            new Color32(0x54, 0x7E, 0x64, 0xFF),
            new Color32(0x62, 0x55, 0x65, 0xFF),
        };

        private Sequence flipTween;
        private Sequence highlightTween;
        private string highlightedSlot = "";

        public bool ShowingBack { get; private set; }
        /// <summary>The slot the NEW stamp marks this visit ("" when none).</summary>
        public string HighlightedSlot => highlightedSlot;
        public RectTransform Rect => (RectTransform)transform;
        public ProfilePortraitTurntable PlayerPhoto => playerPhoto;
        public ProfileGearChipView HeadChip => headChip;
        public ProfileGearChipView BodyChip => bodyChip;
        public int AchievementSlots => achievementStamps != null ? achievementStamps.Length : 0;

        public void Bind(ProfileCardModel model, ProfileCardArt art)
        {
            model = model ?? new ProfileCardModel();
            art = art ?? new ProfileCardArt();

            SetText(typedLine, model.StudentNumber + "    ·    " + model.EnrolledLine);
            SetText(nameLabel, model.DisplayName);
            titleStamp?.Show(model.Title, titleInk);
            statusStamp?.Show(model.StatusStamp, model.Guest ? guestInk : securedInk);
            SetText(capturesValue, model.Captures);
            SetText(winsValue, model.Wins);
            SetText(speciesValue, model.SpeciesLine);
            if (speciesFill != null)
            {
                // A plain bar sized by its anchors: works with or without a sprite (a sprite-less Image ignores fill).
                RectTransform bar = speciesFill.rectTransform;
                bar.anchorMin = Vector2.zero;
                bar.anchorMax = new Vector2(Mathf.Clamp01(model.SpeciesFill), 1f);
                bar.offsetMin = bar.offsetMax = Vector2.zero;
            }

            headChip?.Bind(model.Head, Icon(model.Head, art));
            bodyChip?.Bind(model.Body, Icon(model.Body, art));
            BindPartner(model.Partner, art);
            BindAchievements(model);
            BindBack(model);

            // An equip highlight outlives later binds (stats, gear or the partner arriving): the stamp stays where it
            // landed, with no second slam, and the card isn't turned back to its front.
            if (highlightedSlot.Length == 0)
            {
                if (newStamp != null)
                    newStamp.Hide();
                newRing?.Hide();
            }

            if (playerPhoto != null)
                playerPhoto.PhotoMode = true;
        }

        /// <summary>Turns the card over: a quick squeeze through edge-on, the other face, and back out.</summary>
        public void ShowBack(bool showBack, bool animate)
        {
            flipTween?.Kill();
            flipTween = null;
            ShowingBack = showBack;
            if (!animate || !Application.isPlaying)
            {
                ApplyFace();
                transform.localScale = Vector3.one;
                return;
            }

            Transform card = transform;
            flipTween = DOTween.Sequence().SetUpdate(true).SetTarget(this)
                .Append(card.DOScaleX(0f, FlipHalfSeconds).SetEase(Ease.InSine))
                .AppendCallback(ApplyFace)
                .Append(card.DOScaleX(1f, FlipHalfSeconds).SetEase(Ease.OutSine));
        }

        /// <summary>
        /// After an equip: the slot's chip gets a red NEW stamp slammed on and the pencil circles it. The front shows
        /// first if the back was up.
        /// </summary>
        public void PlayEquipHighlight(string slot)
        {
            ProfileGearChipView chip = slot == "body" ? bodyChip : slot == "head" ? headChip : null;
            if (chip == null || newStamp == null)
                return;
            highlightedSlot = slot;
            if (ShowingBack)
                ShowBack(false, false);

            // Moved over the chip, not reparented: a prefab instance can't be restructured in the Editor, and the stamp
            // and ring are authored after the chips, so they already draw on top.
            var stamp = (RectTransform)newStamp.transform;
            newStamp.Show("New", newInk);
            Cover(stamp, chip.Rect, new Vector2(1f, 1f), new Vector2(-40f, -8f), null);

            if (newRing != null)
                Cover((RectTransform)newRing.transform, chip.Rect, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(52f, 40f));

            highlightTween?.Kill(true);
            highlightTween = Application.isPlaying ? DossierSlam.Play(stamp, newRing, chip.Rect, 0.3f, null) : null;
            if (highlightTween == null)
                DossierSlam.Rest(stamp, newRing);
        }

        /// <summary>Takes the NEW stamp and pencil ring off (a visit that didn't come from an equip).</summary>
        public void ClearEquipHighlight()
        {
            highlightTween?.Kill();
            highlightTween = null;
            highlightedSlot = "";
            if (newStamp != null)
                newStamp.Hide();
            newRing?.Hide();
        }

        private void OnDisable()
        {
            flipTween?.Kill();
            highlightTween?.Kill(true);
            flipTween = null;
            highlightTween = null;
            transform.localScale = Vector3.one;
            ApplyFace();
        }

        private void ApplyFace()
        {
            if (front != null)
                front.gameObject.SetActive(!ShowingBack);
            if (back != null)
                back.gameObject.SetActive(ShowingBack);
        }

        /// <summary>
        /// Places <paramref name="mover"/> (in its own parent) over <paramref name="target"/>: centred on the target's
        /// point at <paramref name="at"/> (0..1 across it) plus <paramref name="offset"/>; when <paramref name="grow"/> is
        /// set, sized to the target plus that much.
        /// </summary>
        private static void Cover(RectTransform mover, RectTransform target, Vector2 at, Vector2 offset, Vector2? grow)
        {
            if (!(mover.parent is RectTransform parent))
                return;
            var corners = new Vector3[4];
            target.GetWorldCorners(corners);
            Vector2 min = parent.InverseTransformPoint(corners[0]);
            Vector2 max = parent.InverseTransformPoint(corners[2]);
            Vector2 point = new Vector2(Mathf.Lerp(min.x, max.x, at.x), Mathf.Lerp(min.y, max.y, at.y)) + offset;
            mover.anchorMin = mover.anchorMax = new Vector2(0.5f, 0.5f);
            mover.pivot = new Vector2(0.5f, 0.5f);
            mover.anchoredPosition = point - parent.rect.center;
            if (grow.HasValue)
                mover.sizeDelta = (max - min) + grow.Value;
        }

        private static Sprite Icon(ProfileGearChip chip, ProfileCardArt art)
        {
            if (chip == null || chip.IsEmpty)
                return null;
            if (!string.IsNullOrEmpty(chip.WearableId) && art.WearableIcon != null)
                return art.WearableIcon(chip.WearableId);
            if (!string.IsNullOrEmpty(chip.ItemId) && art.ItemIcon != null)
                return art.ItemIcon(chip.ItemId);
            return null;
        }

        private void BindPartner(ProfilePartner partner, ProfileCardArt art)
        {
            bool has = partner != null;
            if (partnerStage != null)
                partnerStage.color = has && art.PartnerStage != null ? art.PartnerStage(partner.Snapshot) : emptyStageInk;
            if (partnerPedestal != null)
            {
                partnerPedestal.enabled = has;
                if (has && art.PartnerPedestal != null)
                    partnerPedestal.color = art.PartnerPedestal(partner.Snapshot);
            }

            if (partnerPortrait != null)
            {
                if (has && art.PartnerVisual != null)
                    partnerPortrait.Show(art.PartnerVisual(partner.Snapshot));
                else
                    partnerPortrait.Clear();
            }

            SetText(partnerName, has ? partner.Name : "");
            SetText(partnerSpecies, has && partner.Species != partner.Name ? partner.Species : "");
            if (partnerEmpty != null)
                partnerEmpty.gameObject.SetActive(!has);
            for (int i = 0; i < partnerStars.Length; i++)
            {
                if (partnerStars[i] == null)
                    continue;
                partnerStars[i].gameObject.SetActive(has);
                partnerStars[i].color = has && i < partner.Stars ? starOnInk : starOffInk;
            }
        }

        private void BindAchievements(ProfileCardModel model)
        {
            int shown = 0;
            for (int i = 0; i < achievementStamps.Length; i++)
            {
                if (achievementStamps[i] == null)
                    continue;
                ProfileAchievementStamp stamp = i < model.Achievements.Count ? model.Achievements[i] : null;
                Color ink = achievementInks != null && achievementInks.Length > 0
                    ? achievementInks[i % achievementInks.Length]
                    : newInk;
                achievementStamps[i].Bind(stamp, ink);
                if (stamp != null)
                    shown++;
            }

            int earned = 0;
            for (int i = 0; i < shown; i++)
                if (model.Achievements[i].Earned)
                    earned++;
            SetText(achievementCount, earned + "/" + shown);
        }

        private void BindBack(ProfileCardModel model)
        {
            SetText(backTypedLine, model.DisplayName + "    ·    " + model.StudentNumber);
            for (int i = 0; i < careerLabels.Length || i < careerValues.Length; i++)
            {
                bool has = i < model.Career.Count;
                if (i < careerLabels.Length && careerLabels[i] != null)
                {
                    careerLabels[i].transform.parent.gameObject.SetActive(has);
                    careerLabels[i].text = has ? model.Career[i].Label : "";
                }

                if (i < careerValues.Length && careerValues[i] != null)
                    careerValues[i].text = has ? model.Career[i].Value : "";
            }

            SetText(captureRecordLabel, string.Join("\n", model.CaptureRecord));
            var list = new StringBuilder();
            foreach (ProfileAchievementStamp stamp in model.Achievements)
            {
                if (!stamp.Earned)
                    continue;
                if (list.Length > 0)
                    list.Append('\n');
                list.Append("• ").Append(stamp.Label);
                if (!string.IsNullOrEmpty(stamp.Detail))
                    list.Append("  ·  ").Append(stamp.Detail);
            }

            SetText(achievementListLabel, list.Length > 0 ? list.ToString() : "No achievements on file yet.");
        }

        private static void SetText(TMP_Text label, string value)
        {
            if (label == null)
                return;
            label.text = value ?? "";
        }
    }
}
