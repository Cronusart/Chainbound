using DG.Tweening;
using TMPro;
using UnityEngine;
using UnityEngine.Serialization;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>
    /// One species' page in the register. Filed shows the whole file; seen-only keeps the silhouette, name, types and
    /// sighting, with the file's section captions over empty space and one big CLASSIFIED stamp; unknown shows "No field
    /// trace." and maybe a rumour. The first opening after a species is filed slams FILED across the photo.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class ChainlingSpeciesFileView : MonoBehaviour
    {
        [Header("Header and photo")]
        [SerializeField] private TMP_Text title;
        [SerializeField] private RectTransform photo;
        [SerializeField] private Image pedestal;
        [SerializeField] private Image dashedPlot;
        [SerializeField] private TMP_Text unknownMark;
        [SerializeField] private DossierPortrait portrait;
        [SerializeField] private Image portraitImage;

        [Header("Identity")]
        [SerializeField] private TMP_Text typesLine;
        [SerializeField] private DossierStamp rarityStamp;
        [SerializeField] private TMP_Text roleLine;
        [SerializeField] private TMP_Text moveLine;
        [SerializeField] private TMP_Text sightedLine;

        [Header("File")]
        [Tooltip("Section captions (Habitat, Field notes, Base stats): hidden on an unknown species' page, which has nothing under them.")]
        [SerializeField] private GameObject[] fileCaptions = new GameObject[0];
        [SerializeField] private TMP_Text habitatLine;
        [SerializeField] private TMP_Text notesLine;
        [SerializeField] private TMP_Text dropsLine;
        [SerializeField] private TMP_Text[] statLabels = new TMP_Text[0];
        [SerializeField] private Image[] statFills = new Image[0];
        [SerializeField] private TMP_Text[] statValues = new TMP_Text[0];
        [SerializeField] private RectTransform recordBlock;
        [SerializeField] private TMP_Text firstCaughtLine;
        [SerializeField] private TMP_Text onFileLine;
        [SerializeField] private TMP_Text bestStarsLine;

        [Header("Classified and unknown")]
        [FormerlySerializedAs("declassifyStamp")]
        [SerializeField] private DossierStamp classifiedStamp;
        [SerializeField] private TMP_Text noTraceLine;
        [SerializeField] private TMP_Text rumourLine;

        [Header("Filed slam")]
        [SerializeField] private DossierStamp filedSlam;
        [SerializeField] private DossierPencilMark filedRing;

        [Header("Inks")]
        [SerializeField] private Color rarityInk = new Color32(0x37, 0x4E, 0x4A, 0xFF);
        [SerializeField] private Color redInk = new Color32(0xB3, 0x38, 0x31, 0xFF);
        [SerializeField] private Color seenPedestal = new Color32(0x92, 0xA9, 0x84, 0xFF);

        private Sequence slamTween;

        public string SpeciesId { get; private set; } = "";
        public bool ShowsClassified => classifiedStamp != null && classifiedStamp.gameObject.activeSelf;
        public bool ShowsFiledSlam => filedSlam != null && filedSlam.gameObject.activeSelf;

        public void Bind(ChainlingSpeciesFile file, ChainlingRegisterArt art)
        {
            file = file ?? new ChainlingSpeciesFile();
            art = art ?? new ChainlingRegisterArt();
            ChainlingRegisterCell cell = file.Cell ?? new ChainlingRegisterCell();
            SpeciesId = cell.SpeciesId;
            bool unknown = cell.State == ChainlingRegisterState.Unknown;
            bool seen = cell.State == ChainlingRegisterState.Seen;
            bool filed = cell.State == ChainlingRegisterState.Filed;

            SetText(title, (file.NumberLabel + "  ·  " + file.Name).Trim(' ', '·'));

            if (dashedPlot != null)
                dashedPlot.enabled = unknown;
            if (unknownMark != null)
                unknownMark.gameObject.SetActive(unknown);
            if (pedestal != null)
            {
                pedestal.enabled = !unknown;
                pedestal.color = filed && art.Pedestal != null ? art.Pedestal(cell.PrimaryType) : seenPedestal;
            }

            if (portrait != null)
            {
                if (unknown || art.Visual == null)
                    portrait.Clear();
                else
                    portrait.Show(art.Visual(cell.Species));
            }

            if (portraitImage != null)
                portraitImage.material = seen ? art.Silhouette : null;

            SetText(typesLine, file.TypesLine);
            if (rarityStamp != null)
            {
                if (filed && file.RarityStamp.Length > 0)
                    rarityStamp.Show(file.RarityStamp, rarityInk);
                else
                    rarityStamp.Hide();
            }

            foreach (GameObject caption in fileCaptions)
            {
                if (caption != null)
                    caption.SetActive(!unknown);
            }

            SetText(roleLine, file.Role);
            SetText(moveLine, file.SignatureMove.Length > 0 ? "Signature: " + file.SignatureMove : "");
            SetText(sightedLine, seen ? file.SightedLine : "");
            SetText(habitatLine, file.Habitat);
            SetText(notesLine, file.FieldNotes);
            SetText(dropsLine, file.Drops);

            for (int i = 0; i < statLabels.Length; i++)
            {
                ChainlingStatBar bar = filed && i < file.Stats.Count ? file.Stats[i] : null;
                SetActive(statLabels[i], filed);
                SetText(statLabels[i], bar != null ? bar.Label : "");
                if (i < statValues.Length)
                {
                    SetActive(statValues[i], filed);
                    SetText(statValues[i], bar != null ? bar.Value.ToString() : "");
                }

                if (i < statFills.Length && statFills[i] != null)
                {
                    statFills[i].transform.parent.gameObject.SetActive(filed);
                    RectTransform fill = statFills[i].rectTransform;
                    fill.anchorMin = Vector2.zero;
                    fill.anchorMax = new Vector2(bar != null ? Mathf.Clamp01(bar.Fill) : 0f, 1f);
                    fill.offsetMin = fill.offsetMax = Vector2.zero;
                }
            }

            if (recordBlock != null)
                recordBlock.gameObject.SetActive(filed);
            SetText(firstCaughtLine, file.FirstCaught);
            SetText(onFileLine, file.OnFile);
            SetText(bestStarsLine, file.BestStars);

            if (classifiedStamp != null)
            {
                if (seen)
                    classifiedStamp.Show(file.ClassifiedStamp, redInk);
                else
                    classifiedStamp.Hide();
            }

            SetText(noTraceLine, unknown ? file.NoTrace : "");
            SetText(rumourLine, unknown ? file.Rumour : "");

            ClearSlam();
            if (file.PlayFiledSlam)
                PlayFiledSlam();
        }

        /// <summary>FILED slams across the photo and the pencil circles it (at rest when not playing).</summary>
        public void PlayFiledSlam()
        {
            if (filedSlam == null || photo == null)
                return;

            filedSlam.Show(ChainlingRegisterCopy.FiledMark, redInk);
            var stamp = (RectTransform)filedSlam.transform;
            slamTween?.Kill(true);
            slamTween = Application.isPlaying ? DossierSlam.Play(stamp, filedRing, photo, 0.2f, null) : null;
            if (slamTween == null)
                DossierSlam.Rest(stamp, filedRing);
        }

        public void ClearSlam()
        {
            slamTween?.Kill();
            slamTween = null;
            if (filedSlam != null)
                filedSlam.Hide();
            filedRing?.Hide();
        }

        private void OnDisable()
        {
            slamTween?.Kill(true);
            slamTween = null;
        }

        static void SetText(TMP_Text label, string value)
        {
            if (label != null)
                label.text = value ?? "";
        }

        static void SetActive(Component component, bool active)
        {
            if (component != null)
                component.gameObject.SetActive(active);
        }
    }
}
