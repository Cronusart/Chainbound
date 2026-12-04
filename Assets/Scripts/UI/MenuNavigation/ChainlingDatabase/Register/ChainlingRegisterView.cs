using System;
using System.Collections.Generic;
using Chainbound.Combat;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>Where the register's pictures come from: the species' idle loops, type pedestals and the silhouette ink.</summary>
    public sealed class ChainlingRegisterArt
    {
        public Func<SpeciesDefinitionSO, CombatVisualProfileSO> Visual;
        public Func<ChainlingType, Color> Pedestal;

        /// <summary>SignalJam/UI/SilhouetteFill: a seen species drawn as one flat ink.</summary>
        public Material Silhouette;
    }

    /// <summary>
    /// The species register folder (ChainlingRegister.prefab): the grid page (header counts, % FILED, filters,
    /// milestones and the index cards) and the species page that replaces it when a card is opened. Binding only;
    /// the Database screen owns the cursor, the filter and input.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class ChainlingRegisterView : MonoBehaviour
    {
        [SerializeField] private RectTransform gridPage;
        [SerializeField] private RectTransform filePage;

        [Header("Grid page")]
        [SerializeField] private TMP_Text countsLine;
        [SerializeField] private DossierStamp filedStamp;
        [SerializeField] private Button[] filterButtons = new Button[0];
        [SerializeField] private TMP_Text[] filterLabels = new TMP_Text[0];
        [SerializeField] private Image[] filterMarks = new Image[0];
        [SerializeField] private DossierStamp[] milestones = new DossierStamp[0];
        [SerializeField] private ChainlingRegisterCellView[] cells = new ChainlingRegisterCellView[0];
        [SerializeField] private TMP_Text emptyLine;

        [Header("Species page")]
        [SerializeField] private ChainlingSpeciesFileView file;
        [SerializeField] private Button previousButton;
        [SerializeField] private Button nextButton;
        [SerializeField] private Button dossierButton;

        [Header("Prompt")]
        [SerializeField] private TMP_Text promptLine;

        [Header("Inks")]
        [SerializeField] private Color stampInk = new Color32(0x37, 0x4E, 0x4A, 0xFF);
        [SerializeField] private Color milestoneInk = new Color32(0x54, 0x7E, 0x64, 0xFF);
        [SerializeField] private Color milestoneOpenInk = new Color32(0x37, 0x4E, 0x4A, 0x5A);
        [SerializeField] private Color filterIdle = new Color32(0x37, 0x4E, 0x4A, 0xFF);
        [SerializeField] private Color filterActive = new Color32(0x2E, 0x22, 0x2F, 0xFF);

        public int CellCount => cells != null ? cells.Length : 0;
        public ChainlingSpeciesFileView File => file;
        public Button PreviousButton => previousButton;
        public Button NextButton => nextButton;
        public Button DossierButton => dossierButton;
        public bool FileOpen => filePage != null && filePage.gameObject.activeSelf;

        public ChainlingRegisterCellView Cell(int index)
        {
            return cells != null && index >= 0 && index < cells.Length ? cells[index] : null;
        }

        public Button FilterButton(ChainlingRegisterFilter filter)
        {
            int index = (int)filter;
            return filterButtons != null && index < filterButtons.Length ? filterButtons[index] : null;
        }

        /// <summary>The grid page for this filter: the shown cards fill the first slots, the rest stay empty.</summary>
        public void BindGrid(ChainlingRegisterModel model, ChainlingRegisterFilter filter, IReadOnlyList<ChainlingRegisterCell> shown,
            ChainlingRegisterArt art)
        {
            model = model ?? new ChainlingRegisterModel();
            SetText(countsLine, model.CountsLine);
            if (filedStamp != null)
                filedStamp.Show(model.FiledStamp, stampInk);

            for (int i = 0; i < filterLabels.Length; i++)
            {
                bool active = i == (int)filter;
                SetText(filterLabels[i], ChainlingRegisterCopy.Filter((ChainlingRegisterFilter)i));
                if (filterLabels[i] != null)
                    filterLabels[i].color = active ? filterActive : filterIdle;
                if (i < filterMarks.Length && filterMarks[i] != null)
                    filterMarks[i].enabled = active;
            }

            for (int i = 0; i < milestones.Length; i++)
            {
                ChainlingRegisterMilestone milestone = i < model.Milestones.Count ? model.Milestones[i] : null;
                if (milestones[i] == null)
                    continue;
                // The goal stays readable: earned in green ink, still open in faded teal.
                if (milestone != null)
                    milestones[i].Show(milestone.Label, milestone.Earned ? milestoneInk : milestoneOpenInk);
                else
                    milestones[i].Hide();
            }

            for (int i = 0; i < CellCount; i++)
            {
                if (cells[i] != null)
                    cells[i].Bind(shown != null && i < shown.Count ? shown[i] : null, art);
            }

            if (emptyLine != null)
            {
                bool empty = shown == null || shown.Count == 0;
                emptyLine.gameObject.SetActive(empty);
                emptyLine.text = empty ? EmptyWording(filter) : "";
            }
        }

        public void SetSelected(int index)
        {
            for (int i = 0; i < CellCount; i++)
            {
                if (cells[i] != null)
                    cells[i].SetSelected(i == index);
            }
        }

        public void ShowFile(bool open)
        {
            if (gridPage != null)
                gridPage.gameObject.SetActive(!open);
            if (filePage != null)
                filePage.gameObject.SetActive(open);
            if (!open && file != null)
                file.ClearSlam();
        }

        public void BindFile(ChainlingSpeciesFile page, ChainlingRegisterArt art, bool canStep)
        {
            ShowFile(true);
            if (file != null)
                file.Bind(page, art);
            if (previousButton != null)
                previousButton.gameObject.SetActive(canStep);
            if (nextButton != null)
                nextButton.gameObject.SetActive(canStep);
            if (dossierButton != null)
                dossierButton.gameObject.SetActive(page != null && page.CanOpenDossier);
        }

        public void SetPrompt(string text)
        {
            SetText(promptLine, text);
        }

        static string EmptyWording(ChainlingRegisterFilter filter)
        {
            return filter switch
            {
                ChainlingRegisterFilter.Seen => "Nothing seen that isn't caught yet.",
                ChainlingRegisterFilter.Caught => "Nothing filed yet. Catch a Chainling to start the register.",
                ChainlingRegisterFilter.Missing => "Every species is on file.",
                _ => "The register is empty.",
            };
        }

        static void SetText(TMP_Text label, string value)
        {
            if (label != null)
                label.text = value ?? "";
        }
    }
}
