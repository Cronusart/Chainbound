using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>
    /// One index card on the species register: its number, and the species in the state the player has reached.
    /// Unknown is a "?" on a dashed plot; seen is a flat silhouette of the idle loop; filed is full colour on its
    /// type's pedestal with a FILED stamp. A red pencil circle marks anything new since the entry was last opened.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class ChainlingRegisterCellView : MonoBehaviour
    {
        [SerializeField] private Button button;
        [SerializeField] private Image card;
        [SerializeField] private Image selection;
        [SerializeField] private TMP_Text numberLabel;
        [SerializeField] private TMP_Text nameLabel;
        [SerializeField] private Image pedestal;
        [SerializeField] private Image dashedPlot;
        [SerializeField] private TMP_Text unknownMark;
        [SerializeField] private DossierPortrait portrait;
        [SerializeField] private Image portraitImage;
        [SerializeField] private DossierStamp filedStamp;
        [SerializeField] private DossierPencilMark newRing;

        [Header("Inks")]
        [SerializeField] private Color nameInk = new Color32(0x2E, 0x22, 0x2F, 0xFF);
        [SerializeField] private Color unknownInk = new Color32(0x37, 0x4E, 0x4A, 0xFF);
        [SerializeField] private Color seenPedestal = new Color32(0x92, 0xA9, 0x84, 0xFF);
        [SerializeField] private Color filedInk = new Color32(0x54, 0x7E, 0x64, 0xFF);

        public Button Button => button;
        public RectTransform Rect => (RectTransform)transform;
        public string SpeciesId { get; private set; } = "";
        public ChainlingRegisterState State { get; private set; }
        public bool IsSelected => selection != null && selection.enabled;

        /// <summary>Shows a card, or hides the slot when <paramref name="cell"/> is null (a filter left it empty).</summary>
        public void Bind(ChainlingRegisterCell cell, ChainlingRegisterArt art)
        {
            gameObject.SetActive(cell != null);
            if (cell == null)
            {
                SpeciesId = "";
                return;
            }

            art = art ?? new ChainlingRegisterArt();
            SpeciesId = cell.SpeciesId;
            State = cell.State;
            bool unknown = cell.State == ChainlingRegisterState.Unknown;
            bool filed = cell.State == ChainlingRegisterState.Filed;

            SetText(numberLabel, cell.NumberLabel);
            SetText(nameLabel, cell.Name);
            if (nameLabel != null)
                nameLabel.color = unknown ? unknownInk : nameInk;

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
                portraitImage.material = cell.State == ChainlingRegisterState.Seen ? art.Silhouette : null;

            if (filedStamp != null)
            {
                if (filed)
                    filedStamp.Show(ChainlingRegisterCopy.FiledMark, filedInk);
                else
                    filedStamp.Hide();
            }

            if (newRing != null)
            {
                if (cell.IsNew)
                    newRing.ShowDrawn();
                else
                    newRing.Hide();
            }
        }

        public void SetSelected(bool selected)
        {
            if (selection != null)
                selection.enabled = selected;
        }

        static void SetText(TMP_Text label, string value)
        {
            if (label != null)
                label.text = value ?? "";
        }
    }
}
