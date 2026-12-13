using System;
using System.Collections.Generic;
using Chainbound.Combat;
using SignalJam.UI.MenuNavigation.PartyTab;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>
    /// SUMMARY page of the Chainling dossier: the specimen record a player reads on capture and comes back to while
    /// raising it. Photo with its idle loop, stars, Cycle and XP to the next star, name, species and rarity, type, role,
    /// signature move, field notes, a report card graded from its nature (IVs), the loadout at a glance, and where it
    /// lives. On a capture reveal the field notes give way to the move-at-capture card: the move it was caught with, its
    /// rarity stamped like a grade, and the odds of that draw. Read-only; every value comes from the roster snapshot.
    /// The layout is authored in ChainlingDetailView.prefab (SummaryPage/Content); this only fills it in.
    /// </summary>
    [DisallowMultipleComponent]
    public class ChainlingOverviewPanel : MonoBehaviour
    {
        private const int PageNumber = 1;

        [Header("Data")]
        [SerializeField] private TypeIconPaletteSO typeIcons;
        [SerializeField] private PartyTabMoveRarityPaletteSO rarityPalette;
        [SerializeField] private ChainlingPartyTypeChromePaletteSO typeChrome;
        [SerializeField] private CombatVisualDatabaseSO visualDatabase;
        [SerializeField] private ProgressionConfigSO progressionConfig;

        [Header("File header")]
        [SerializeField] private TMP_Text fileLabel;

        [Header("Photo")]
        [SerializeField] private DossierPortrait portrait;
        [SerializeField] private Image photoStage;
        [SerializeField] private Image photoPedestal;
        [SerializeField] private DossierStamp placementStamp;

        [Header("Progress")]
        [SerializeField] private PartyTabStarRatingDisplay starRating;
        [SerializeField] private PartyTabCycleProgressDisplay cycleProgress;
        [SerializeField] private Image xpFill;
        [SerializeField] private TMP_Text xpLabel;

        [Header("Record")]
        [SerializeField] private TMP_Text nameLabel;
        [SerializeField] private TMP_Text speciesLabel;
        [SerializeField] private Image typeIcon;
        [SerializeField] private TMP_Text typeValue;
        [SerializeField] private TMP_Text roleValue;
        [SerializeField] private TMP_Text signatureValue;
        [Tooltip("ENTANGLED · type, MUTANT or BOUND; hidden for an ordinary Chainling.")]
        [SerializeField] private DossierStamp traitStamp;

        [Header("Field notes")]
        [SerializeField] private TMP_Text fieldNotesLabel;

        [Header("Report card (nature)")]
        [Tooltip("HP, Melee Atk, Melee Def, Ranged Atk, Ranged Def, Speed.")]
        [SerializeField] private TMP_Text[] gradeLabels = new TMP_Text[6];
        [SerializeField] private TMP_Text overallGradeLabel;
        [Tooltip("The red pencil circle around the overall grade; drawn in frame by frame after the grade slams in on a capture reveal.")]
        [SerializeField] private DossierPencilMark overallGradeCircle;
        [SerializeField] private TMP_Text verdictLabel;
        [SerializeField] private TMP_Text maxHpLabel;

        [Header("Loadout")]
        [SerializeField] private TMP_Text loadoutHeading;
        [SerializeField] private RectTransform loadoutRoot;
        [Tooltip("Inactive chip cloned once per equipped move.")]
        [SerializeField] private DossierRowView loadoutTemplate;
        [SerializeField] private TMP_Text loadoutEmptyLabel;

        [Header("Move at capture (capture reveals only)")]
        [Tooltip("Hidden during a capture reveal, when the move-at-capture card takes its place.")]
        [SerializeField] private GameObject fieldNotesCard;
        [Tooltip("Shown only during a capture reveal: the move the Chainling was caught with, or that it came with none.")]
        [SerializeField] private GameObject captureMoveCard;
        [SerializeField] private Image captureMoveIcon;
        [SerializeField] private TMP_Text captureMoveName;
        [SerializeField] private TMP_Text captureMoveMeta;
        [Tooltip("The move's rarity in its rarity ink, or NONE. Size, angle and opacity stay as authored.")]
        [SerializeField] private DossierStamp captureRarityStamp;
        [Tooltip("Footer, left: the slot the move is equipped in, or the odds of any move when it came with none.")]
        [SerializeField] private TMP_Text captureNoteLabel;
        [Tooltip("Footer, right: the odds of drawing this move.")]
        [SerializeField] private TMP_Text captureChanceLabel;
        [Tooltip("The star-gate odds the capture roll uses (ProgressionKnownMoveRoll); the printed odds read them.")]
        [SerializeField] private ChainlingProgressionRewardTablesSO progressionRewardTables;

        [Header("Rarity stamp inks")]
        [SerializeField] private Color commonInk = DossierInk.ForRarity(RarityTier.Common);
        [SerializeField] private Color uncommonInk = DossierInk.ForRarity(RarityTier.Uncommon);
        [SerializeField] private Color rareInk = DossierInk.ForRarity(RarityTier.Rare);
        [SerializeField] private Color epicInk = DossierInk.ForRarity(RarityTier.Epic);
        [SerializeField] private Color legendaryInk = DossierInk.ForRarity(RarityTier.Legendary);
        [SerializeField] private Color mythicInk = DossierInk.ForRarity(RarityTier.Mythic);

        [Header("Capture slam")]
        [Tooltip("Seconds after SUMMARY lands before the move's rarity stamp slams down.")]
        [SerializeField, Min(0f)] private float raritySlamDelay = 0.3f;
        [Tooltip("Seconds after SUMMARY lands before the overall grade slams down.")]
        [SerializeField, Min(0f)] private float gradeSlamDelay = 0.85f;

        private readonly List<DossierRowView> loadoutChips = new List<DossierRowView>();
        private bool captureReveal;
        private bool captureSlamPending;
        private ChainlingSnapshot boundSnapshot;
        private SpeciesDefinitionSO boundSpecies;
        private MoveDatabaseSO boundMoves;

        /// <summary>
        /// Switches the move-at-capture card in for the field notes while a capture is revealed. The capture's own
        /// snapshot says which move it came with; roster rows don't record it, so the Player Menu never shows the card.
        /// A reveal also holds the overall grade and the rarity stamp out of sight until SUMMARY is first opened, when
        /// <see cref="PlayCaptureSlam"/> stamps them down.
        /// </summary>
        public void SetCaptureReveal(bool reveal)
        {
            captureReveal = reveal;
            captureSlamPending = reveal;
            BindCaptureMove(boundSnapshot, boundSpecies, boundMoves);
            if (reveal)
            {
                DossierSlam.Hold(GradeMark, overallGradeCircle);
                DossierSlam.Hold(RarityMark, null);
            }
            else
            {
                DossierSlam.Rest(GradeMark, overallGradeCircle);
                DossierSlam.Rest(RarityMark, null);
            }
        }

        /// <summary>
        /// The first time SUMMARY lands during a capture reveal, the move's rarity and then the overall grade slam onto the
        /// page, and the grade's red pencil circle is drawn in. <paramref name="onMarkLanded"/> runs as each one hits (the
        /// stamp sound). Plays once per reveal; returns false when there is nothing left to play.
        /// </summary>
        public bool PlayCaptureSlam(Action onMarkLanded)
        {
            if (!captureSlamPending)
                return false;
            captureSlamPending = false;

            if (RarityMark != null && RarityMark.gameObject.activeInHierarchy)
                DossierSlam.Play(RarityMark, null, captureMoveCard != null ? captureMoveCard.transform as RectTransform : null,
                    raritySlamDelay, onMarkLanded);
            else
                DossierSlam.Rest(RarityMark, null);
            DossierSlam.Play(GradeMark, overallGradeCircle, GradeMark != null ? GradeMark.parent as RectTransform : null,
                gradeSlamDelay, onMarkLanded);
            return true;
        }

        private RectTransform GradeMark => overallGradeLabel != null ? overallGradeLabel.rectTransform : null;
        private RectTransform RarityMark => captureRarityStamp != null ? (RectTransform)captureRarityStamp.transform : null;

        private void OnDisable()
        {
            // A slam cut short (the dossier closed mid-drop) finishes at rest rather than frozen in the air.
            if (!captureSlamPending)
            {
                DossierSlam.Rest(GradeMark, overallGradeCircle);
                DossierSlam.Rest(RarityMark, null);
            }
        }

        /// <summary>The authored prefab carries the layout; nothing is built at runtime.</summary>
        public void BuildDefaultLayoutForEditor()
        {
        }

        /// <summary>One-line stats with HP, shared with the party context panel.</summary>
        public static string BuildCompactStats(ChainlingSnapshot snapshot, SpeciesDefinitionSO species)
        {
            return ChainlingAttributeDisplayUtility.BuildCompactStatsWithHp(snapshot, species);
        }

        public void Configure(CombatVisualDatabaseSO combatVisualDatabase, ProgressionConfigSO progression)
        {
            if (combatVisualDatabase != null)
                visualDatabase = combatVisualDatabase;
            if (progression != null)
                progressionConfig = progression;
        }

        public void Bind(
            PlayerRosterEntry entry,
            SpeciesDefinitionSO species,
            PlayerRosterSnapshot roster,
            SpeciesDatabaseSO speciesDatabase,
            MoveDatabaseSO moveDatabase)
        {
            ChainlingSnapshot snapshot = entry != null ? entry.snapshot : null;
            if (fileLabel != null)
                fileLabel.text = DossierCopy.FileLine(
                    DossierCopy.ResolveSpeciesNumber(speciesDatabase, snapshot != null ? snapshot.speciesId : ""),
                    PageNumber);

            BindPhoto(entry, snapshot, species);
            BindProgress(entry, snapshot);
            BindRecord(snapshot, species, moveDatabase);
            BindReportCard(snapshot, species);
            BindLoadout(snapshot, moveDatabase);
            boundSnapshot = snapshot;
            boundSpecies = species;
            boundMoves = moveDatabase;
            BindCaptureMove(snapshot, species, moveDatabase);
        }

        /// <summary>
        /// The move-at-capture card, graded like the report card: the move it was caught with and its rarity stamped in
        /// that rarity's ink, the slot it is equipped in, and the odds of that draw. A capture that came with no move says
        /// so, with the odds of getting one at that star.
        /// </summary>
        private void BindCaptureMove(ChainlingSnapshot snapshot, SpeciesDefinitionSO species, MoveDatabaseSO moveDatabase)
        {
            bool show = captureReveal && snapshot != null && captureMoveCard != null;
            if (fieldNotesCard != null)
                fieldNotesCard.SetActive(!show);
            if (captureMoveCard != null)
                captureMoveCard.SetActive(show);
            if (!show)
                return;

            ProgressionConfigSO config = progressionConfig != null ? progressionConfig : BalanceConfigRuntime.Progression;
            string moveId = string.IsNullOrWhiteSpace(snapshot.knownMoveId) ? "" : snapshot.knownMoveId.Trim();
            if (moveId.Length == 0)
            {
                int anyMove = ProgressionKnownMoveRoll.GetAnyMovePercent(
                    species, snapshot.stars, snapshot.isEntangled, progressionRewardTables, config);
                SetCaptureMoveText(null, DossierCopy.NoMoveAtCapture, DossierCopy.NoMoveAtCaptureNote,
                    DossierCopy.CaptureAnyMoveChance(anyMove, ProgressionKnownMoveRoll.ResolveStarIndex(snapshot.stars)), "");
                if (captureMoveName != null)
                    captureMoveName.color = DossierInk.Plum;
                ShowCaptureStamp(DossierCopy.NoMoveStamp, DossierInk.Plum);
                return;
            }

            MoveDefinitionSO move = moveDatabase != null ? moveDatabase.GetById(moveId) : null;
            float percent = ProgressionKnownMoveRoll.GetMovePercent(
                species, snapshot.stars, snapshot.isEntangled, moveId, progressionRewardTables, config);
            int slot = snapshot.moveIds != null ? snapshot.moveIds.FindIndex(id => id != null && id.Trim() == moveId) : -1;
            SetCaptureMoveText(
                move != null && typeIcons != null ? typeIcons.GetIcon(move.baseType) : null,
                DossierCopy.MoveName(move, moveId).ToUpperInvariant(),
                DossierCopy.MoveCardMeta(move),
                slot >= 0 ? DossierCopy.CaptureSlotLine(slot) : "",
                percent > 0f ? DossierCopy.CaptureMoveChance(percent) : "");
            if (captureMoveName != null)
                captureMoveName.color = DossierInk.Dark;
            if (move != null)
                ShowCaptureStamp(DossierCopy.RarityStamp(move.rarity), InkFor(move.rarity));
            else
                ShowCaptureStamp("", DossierInk.Plum);
        }

        private void SetCaptureMoveText(Sprite icon, string name, string meta, string note, string chance)
        {
            if (captureMoveIcon != null)
            {
                // Hidden rather than disabled, so the name row closes up when there is no move.
                captureMoveIcon.sprite = icon;
                captureMoveIcon.gameObject.SetActive(icon != null);
            }

            if (captureMoveName != null) captureMoveName.text = name ?? "";
            if (captureMoveMeta != null) captureMoveMeta.text = meta ?? "";
            if (captureNoteLabel != null) captureNoteLabel.text = note ?? "";
            if (captureChanceLabel != null) captureChanceLabel.text = chance ?? "";
        }

        private void ShowCaptureStamp(string text, Color ink)
        {
            if (captureRarityStamp == null)
                return;
            if (string.IsNullOrEmpty(text))
                captureRarityStamp.Hide();
            else
                captureRarityStamp.Show(text, ink);
        }

        private Color InkFor(RarityTier rarity)
        {
            switch (rarity)
            {
                case RarityTier.Uncommon: return uncommonInk;
                case RarityTier.Rare: return rareInk;
                case RarityTier.Epic: return epicInk;
                case RarityTier.Legendary: return legendaryInk;
                case RarityTier.Mythic: return mythicInk;
                default: return commonInk;
            }
        }

        private void BindPhoto(PlayerRosterEntry entry, ChainlingSnapshot snapshot, SpeciesDefinitionSO species)
        {
            ChainlingType type = species != null ? species.primaryType : ChainlingType.None;
            if (photoStage != null && typeChrome != null)
                photoStage.color = typeChrome.ResolveBackgroundColor(type);
            if (photoPedestal != null && typeChrome != null)
                photoPedestal.color = typeChrome.ResolvePedestalColor(type);

            if (portrait != null)
                portrait.Show(ResolveProfile(snapshot, snapshot != null ? snapshot.visualIdentity : null));

            if (placementStamp != null)
            {
                if (entry == null)
                    placementStamp.Hide();
                else
                    placementStamp.Show(DossierCopy.Placement(entry), entry.isPartyMember ? DossierInk.Teal : DossierInk.Plum);
            }
        }

        private void BindProgress(PlayerRosterEntry entry, ChainlingSnapshot snapshot)
        {
            int stars = snapshot != null ? ChainlingProgressionUtility.NormalizeStars(snapshot.stars) : 0;
            int rebirth = snapshot != null ? ChainlingProgressionUtility.NormalizeRebirthCount(snapshot.rebirthCount) : 0;
            int masteryXp = entry != null ? Mathf.Max(0, entry.masteryXp) : 0;
            ProgressionConfigSO config = progressionConfig != null ? progressionConfig : BalanceConfigRuntime.Progression;

            if (starRating != null)
                starRating.SetRating(stars, true, false);
            if (cycleProgress != null)
                cycleProgress.SetCycle(ChainlingPlayerTerms.FormatCycleLabel(rebirth), rebirth, true);

            float fill = 0f;
            int xpToGo = 0;
            if (config != null)
            {
                StarProgressionUtility.GetMilestoneSegment(masteryXp, rebirth, config, out _, out _, out fill);
                xpToGo = StarProgressionUtility.GetXpToNextMilestone(masteryXp, rebirth, config);
            }

            if (xpFill != null)
                PartyTabProgressBarUtility.SetFill01(xpFill, fill);
            if (xpLabel != null)
                xpLabel.text = DossierCopy.XpToNext(stars, xpToGo, ChainlingPlayerTerms.IsMaxCycle(rebirth));
        }

        private void BindRecord(ChainlingSnapshot snapshot, SpeciesDefinitionSO species, MoveDatabaseSO moveDatabase)
        {
            if (nameLabel != null)
                nameLabel.text = snapshot != null && !string.IsNullOrWhiteSpace(snapshot.displayName)
                    ? snapshot.displayName.Trim()
                    : species != null ? species.displayName : "Unnamed";
            if (speciesLabel != null)
                speciesLabel.text = DossierCopy.SpeciesLine(species, snapshot != null ? snapshot.speciesId : "");

            if (typeIcon != null)
            {
                Sprite icon = typeIcons != null && species != null ? typeIcons.GetIcon(species.primaryType) : null;
                typeIcon.sprite = icon;
                typeIcon.enabled = icon != null;
            }

            if (typeValue != null)
                typeValue.text = DossierCopy.TypeLine(species);
            if (roleValue != null)
                roleValue.text = DossierCopy.RoleLine(species).ToUpperInvariant();
            if (signatureValue != null)
                signatureValue.text = species != null && species.flagshipMove != null
                    ? DossierCopy.MoveName(species.flagshipMove, species.flagshipMove.moveId)
                    : "—";
            if (traitStamp != null)
            {
                if (snapshot != null && snapshot.isEntangled && snapshot.entangledType != ChainlingType.None)
                    traitStamp.Show($"ENTANGLED  ·  {MoveSelectDisplayUtility.FormatTypeName(snapshot.entangledType).ToUpperInvariant()}", DossierInk.Blue);
                else if (snapshot != null && snapshot.isMutated)
                    traitStamp.Show("MUTANT", DossierInk.Red);
                else if (ChainlingPlayerTerms.ResolveArchiveState(snapshot) == ArchiveBindingState.Anchored)
                    traitStamp.Show("BOUND", DossierInk.Plum);
                else
                    traitStamp.Hide();
            }

            if (fieldNotesLabel != null)
                fieldNotesLabel.text = species != null && !string.IsNullOrWhiteSpace(species.description)
                    ? species.description.Trim()
                    : DossierCopy.NoFieldNotes;
        }

        private void BindReportCard(ChainlingSnapshot snapshot, SpeciesDefinitionSO species)
        {
            int[] ivs = snapshot != null && snapshot.ivs != null ? snapshot.ivs : new int[6];
            for (int i = 0; gradeLabels != null && i < gradeLabels.Length; i++)
            {
                TMP_Text label = gradeLabels[i];
                if (label == null)
                    continue;
                string grade = DossierCopy.Grade(i < ivs.Length ? ivs[i] : 0);
                label.text = grade;
                label.color = DossierInk.ForGrade(grade);
            }

            string overall = DossierCopy.OverallGrade(ivs);
            if (overallGradeLabel != null)
            {
                overallGradeLabel.text = overall;
                overallGradeLabel.color = DossierInk.ForGrade(overall);
            }

            if (verdictLabel != null)
                verdictLabel.text = DossierCopy.GradeVerdict(overall).ToUpperInvariant();

            if (maxHpLabel != null)
                maxHpLabel.text = snapshot != null && species != null
                    ? $"MAX HP  {ChainlingAttributeDisplayUtility.BuildMaxHp(snapshot, species)}"
                    : "MAX HP  --";
        }

        private void BindLoadout(ChainlingSnapshot snapshot, MoveDatabaseSO moveDatabase)
        {
            var moves = new List<string>();
            if (snapshot != null && snapshot.moveIds != null)
            {
                for (int i = 0; i < snapshot.moveIds.Count; i++)
                {
                    if (!string.IsNullOrWhiteSpace(snapshot.moveIds[i]))
                        moves.Add(snapshot.moveIds[i].Trim());
                }
            }

            int rebirth = snapshot != null ? ChainlingProgressionUtility.NormalizeRebirthCount(snapshot.rebirthCount) : 0;
            if (loadoutHeading != null)
                loadoutHeading.text = DossierCopy.LoadoutHeading(moves.Count, MoveLoadoutSlotRules.ResolveMaxMoveSlots(rebirth));
            if (loadoutEmptyLabel != null)
                loadoutEmptyLabel.gameObject.SetActive(moves.Count == 0);

            if (loadoutTemplate != null)
                loadoutTemplate.gameObject.SetActive(false);
            EnsureChips(moves.Count);
            for (int i = 0; i < loadoutChips.Count; i++)
            {
                DossierRowView chip = loadoutChips[i];
                bool active = i < moves.Count;
                chip.gameObject.SetActive(active);
                if (!active)
                    continue;

                MoveDefinitionSO move = moveDatabase != null ? moveDatabase.GetById(moves[i]) : null;
                chip.SetTitle(DossierCopy.MoveName(move, moves[i]));
                chip.SetIcon(move != null && typeIcons != null ? typeIcons.GetIcon(move.baseType) : null);
                chip.SetPip(move != null && rarityPalette != null
                    ? rarityPalette.ResolveRarityColor(move.rarity, false)
                    : (Color?)null);
            }
        }

        private void EnsureChips(int count)
        {
            if (loadoutRoot == null || loadoutTemplate == null)
                return;

            while (loadoutChips.Count < count)
            {
                DossierRowView chip = Instantiate(loadoutTemplate, loadoutRoot);
                chip.name = $"Move_{loadoutChips.Count:D2}";
                loadoutChips.Add(chip);
            }
        }

        private CombatVisualProfileSO ResolveProfile(ChainlingSnapshot snapshot, ChainlingVisualIdentity identity)
        {
            if (visualDatabase == null || snapshot == null)
                return null;

            ChainlingVisualIdentity normalized = ChainlingVisualIdentity.CloneOrDefault(identity);
            ChainlingType entangledType = snapshot.isEntangled ? snapshot.entangledType : ChainlingType.None;
            return visualDatabase.GetProfile(
                snapshot.speciesId,
                normalized != null ? normalized.visualVariantId : ChainlingVisualIdentity.BaseVariantId,
                entangledType);
        }
    }
}
