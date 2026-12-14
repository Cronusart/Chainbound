using System;
using System.Collections.Generic;
using Chainbound.Combat;
using SignalJam.UI.MenuNavigation.PartyTab;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>
    /// LEARN page of the Chainling dossier: the species curriculum. Leads with the next roll (which star, its chance to
    /// teach a move, the XP still to earn), then lists every move it can learn with its absolute chance on that roll
    /// (the same maths as the post-battle star-up panel and the party tab), whether the account already owns it, and its
    /// signature mark. A details card follows the highlighted row. Read-only.
    /// The layout is authored in ChainlingDetailView.prefab (LearnablePage/Content); this fills it in.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class ChainlingLearnableMovesPanel : MonoBehaviour
    {
        private const int PageNumber = 3;

        [Header("Data")]
        [SerializeField] private ChainlingProgressionRewardTablesSO progressionRewardTables;
        [SerializeField] private ChainlingProgressionEventCatalogSO progressionEventCatalog;
        [SerializeField] private ProgressionConfigSO progressionConfig;
        [SerializeField] private SpeciesDatabaseSO speciesDatabase;
        [SerializeField] private MoveDatabaseSO moveDatabase;
        [SerializeField] private TypeIconPaletteSO typeIcons;
        [SerializeField] private PartyTabMoveRarityPaletteSO rarityPalette;

        [Header("File header")]
        [SerializeField] private TMP_Text fileLabel;
        [SerializeField] private TMP_Text knownCountLabel;

        [Header("Next roll note")]
        [SerializeField] private TMP_Text rollHeading;
        [SerializeField] private TMP_Text rollChance;
        [SerializeField] private TMP_Text rollCaption;
        [SerializeField] private Image rollXpFill;
        [SerializeField] private TMP_Text rollXpLabel;

        [Header("Curriculum")]
        [SerializeField] private RectTransform rowsRoot;
        [Tooltip("Inactive row cloned once per learnable move.")]
        [SerializeField] private DossierRowView rowTemplate;
        [SerializeField] private TMP_Text emptyLabel;

        [Header("Details card")]
        [SerializeField] private Image detailIcon;
        [SerializeField] private Image detailPip;
        [SerializeField] private TMP_Text detailName;
        [SerializeField] private TMP_Text detailMeta;
        [SerializeField] private TMP_Text detailStats;
        [SerializeField] private TMP_Text detailEffect;
        [SerializeField] private TMP_Text detailOdds;

        [Header("Chip inks")]
        [SerializeField] private Color newInk = new Color(0.702f, 0.220f, 0.192f, 1f);
        [SerializeField] private Color ownedInk = new Color(0.216f, 0.306f, 0.290f, 1f);

        private readonly List<DossierRowView> rows = new List<DossierRowView>();
        private readonly List<MenuMoveItem> accountMoves = new List<MenuMoveItem>();
        private PlayerRosterEntry entry;
        private SpeciesDefinitionSO species;
        private bool hasAccountMoves;

        private sealed class RowData
        {
            public MoveLearnPreviewRow preview;
            public MoveDefinitionSO move;
            public SpeciesProgressionMoveEntry poolEntry;
            public bool signature;
        }

        /// <summary>The authored prefab carries the layout; nothing is built at runtime.</summary>
        public void BuildDefaultLayoutForEditor()
        {
        }

        internal int PoolCount { get; private set; }
        internal int LearnedCount { get; private set; }

        public void Configure(SpeciesDatabaseSO speciesDb, MoveDatabaseSO moveDb, ProgressionConfigSO progression)
        {
            if (speciesDb != null)
                speciesDatabase = speciesDb;
            if (moveDb != null)
                moveDatabase = moveDb;
            if (progression != null)
                progressionConfig = progression;
        }

        /// <summary>
        /// The account's move inventory, once the Moves page has loaded it: owned copies count toward NEW / OWNED and
        /// toward moves the pool skips once owned, exactly as the party tab counts them.
        /// </summary>
        public void SetMoveInventory(MoveInventorySnapshot inventory)
        {
            accountMoves.Clear();
            hasAccountMoves = inventory?.moves != null;
            if (hasAccountMoves)
                accountMoves.AddRange(inventory.moves);
            if (entry != null)
                Rebind();
        }

        public void Bind(PlayerRosterEntry rosterEntry, SpeciesDefinitionSO speciesDefinition)
        {
            if (!ReferenceEquals(rosterEntry, entry))
            {
                accountMoves.Clear();
                hasAccountMoves = false;
            }

            entry = rosterEntry;
            species = speciesDefinition;
            Rebind();
        }

        private void Rebind()
        {
            ChainlingSnapshot snapshot = entry != null ? entry.snapshot : null;
            int stars = snapshot != null ? ChainlingProgressionUtility.NormalizeStars(snapshot.stars) : 0;
            int rebirth = snapshot != null ? ChainlingProgressionUtility.NormalizeRebirthCount(snapshot.rebirthCount) : 0;
            bool entangled = ChainlingProgressionIdentityUtility.IsEntangled(snapshot);
            ChainlingProgressionRewardTablesSO tables = ResolveRewardTables();
            IReadOnlyList<MenuMoveItem> inventory = hasAccountMoves ? accountMoves : null;
            HashSet<string> owned = ChainlingProgressionOwnedMovesUtility.CollectFromSnapshotAndInventory(snapshot, inventory);
            Dictionary<string, int> ownedCounts = ChainlingProgressionOwnedMovesUtility.CountFromSnapshotAndInventory(snapshot, inventory);

            if (fileLabel != null)
                fileLabel.text = DossierCopy.FileLine(
                    DossierCopy.ResolveSpeciesNumber(speciesDatabase, snapshot != null ? snapshot.speciesId : ""),
                    PageNumber);

            MoveLearnSummaryPreview summary = MoveLearnPreviewUtility.BuildSummaryPreview(
                species, stars, entangled, tables, progressionEventCatalog, owned, ownedCounts);
            BindNextRoll(entry, summary, stars, rebirth);

            List<MoveLearnPreviewRow> preview = MoveLearnPreviewUtility.BuildPreviewRows(
                species, stars, entangled, tables, progressionEventCatalog, owned, ownedCounts);
            var data = new List<RowData>();
            int ownedInPool = 0;
            for (int i = 0; i < preview.Count; i++)
            {
                MoveLearnPreviewRow row = preview[i];
                if (row == null || string.IsNullOrWhiteSpace(row.moveId))
                    continue;
                SpeciesProgressionMoveEntry poolEntry = FindPoolEntry(row.moveId);
                MoveDefinitionSO move = poolEntry != null && poolEntry.move != null
                    ? poolEntry.move
                    : moveDatabase != null ? moveDatabase.GetById(row.moveId) : null;
                data.Add(new RowData
                {
                    preview = row,
                    move = move,
                    poolEntry = poolEntry,
                    signature = IsSignature(poolEntry, move),
                });
                if (row.learned)
                    ownedInPool++;
            }

            PoolCount = data.Count;
            LearnedCount = ownedInPool;
            if (knownCountLabel != null)
                knownCountLabel.text = data.Count > 0 ? DossierCopy.KnownCount(ownedInPool, data.Count) : "";

            if (rowTemplate != null)
                rowTemplate.gameObject.SetActive(false);
            EnsureRows(data.Count);
            for (int i = 0; i < rows.Count; i++)
            {
                bool active = i < data.Count;
                rows[i].gameObject.SetActive(active);
                if (active)
                    BindRow(rows[i], data[i], stars);
            }

            if (emptyLabel != null)
            {
                emptyLabel.gameObject.SetActive(data.Count == 0);
                emptyLabel.text = "No curriculum is on file for this species yet.";
            }

            RefreshFocusedDetails(stars);
        }

        private void BindNextRoll(PlayerRosterEntry rosterEntry, MoveLearnSummaryPreview summary, int stars, int rebirth)
        {
            bool configured = summary != null && summary.poolConfigured;
            bool mastery = summary != null && summary.isMastery;
            if (rollHeading != null)
                rollHeading.text = DossierCopy.NextRollHeading(mastery, stars);
            if (rollChance != null)
                rollChance.text = configured ? $"{summary.gatePercent}%" : "—";
            if (rollCaption != null)
                rollCaption.text = DossierCopy.NextRollChanceCaption(configured);

            ProgressionConfigSO config = progressionConfig != null ? progressionConfig : BalanceConfigRuntime.Progression;
            int masteryXp = rosterEntry != null ? Mathf.Max(0, rosterEntry.masteryXp) : 0;
            float fill = 0f;
            int xpToGo = 0;
            if (config != null)
            {
                StarProgressionUtility.GetMilestoneSegment(masteryXp, rebirth, config, out _, out _, out fill);
                xpToGo = StarProgressionUtility.GetXpToNextMilestone(masteryXp, rebirth, config);
            }

            if (rollXpFill != null)
                PartyTabProgressBarUtility.SetFill01(rollXpFill, fill);
            if (rollXpLabel != null)
                rollXpLabel.text = DossierCopy.XpToNext(stars, xpToGo, ChainlingPlayerTerms.IsMaxCycle(rebirth));
        }

        private void BindRow(DossierRowView row, RowData data, int stars)
        {
            row.Payload = data;
            MoveDefinitionSO move = data.move;
            row.SetTitle(!string.IsNullOrWhiteSpace(data.preview.moveName) ? data.preview.moveName : DossierCopy.MoveName(move, data.preview.moveId));
            row.SetMeta(DossierCopy.MoveMeta(move));
            row.SetIcon(move != null && typeIcons != null ? typeIcons.GetIcon(move.baseType) : null);
            row.SetPip(move != null && rarityPalette != null ? rarityPalette.ResolveRarityColor(move.rarity, false) : (Color?)null);
            row.SetValue(ChanceText(data, stars));
            row.SetChip(data.preview.learned ? "OWNED" : "NEW", data.preview.learned ? ownedInk : newInk);
            row.SetStamp(data.signature ? "SIGNATURE" : "");
        }

        /// <summary>The row's chance on the next roll; a move gated to later stars says when it opens up.</summary>
        private string ChanceText(RowData data, int stars)
        {
            if (data.preview.learnPercent > 0f)
                return MoveLearnPreviewUtility.FormatPercent(data.preview.learnPercent);

            SpeciesProgressionMoveEntry poolEntry = data.poolEntry;
            int nextStar = Mathf.Clamp(stars + 1, 1, CombatConstants.STAR_MAX);
            if (poolEntry != null && poolEntry.minStar > nextStar)
                return $"STAR {poolEntry.minStar}+";
            return "—";
        }

        private void HandleRowFocused(DossierRowView row)
        {
            ShowDetails(row != null ? row.Payload as RowData : null, CurrentStars());
        }

        private void RefreshFocusedDetails(int stars)
        {
            GameObject selected = EventSystem.current != null ? EventSystem.current.currentSelectedGameObject : null;
            DossierRowView focused = selected != null && selected.activeInHierarchy && selected.transform.IsChildOf(transform)
                ? selected.GetComponent<DossierRowView>()
                : null;
            ShowDetails(focused != null ? focused.Payload as RowData : null, stars);
        }

        private void ShowDetails(RowData data, int stars)
        {
            MoveDefinitionSO move = data?.move;
            if (data == null)
            {
                SetDetail(null, null, "MOVE CARD", "", "", "Highlight a move to read its card and its odds.", "");
                return;
            }

            Sprite icon = move != null && typeIcons != null ? typeIcons.GetIcon(move.baseType) : null;
            Color? pip = move != null && rarityPalette != null ? rarityPalette.ResolveRarityColor(move.rarity, false) : (Color?)null;
            string name = !string.IsNullOrWhiteSpace(data.preview.moveName) ? data.preview.moveName : DossierCopy.MoveName(move, data.preview.moveId);
            string effect = move != null && !string.IsNullOrWhiteSpace(move.description) ? move.description.Trim() : "";
            SetDetail(icon, pip, name.ToUpperInvariant(), DossierCopy.MoveCardMeta(move), move != null ? MoveDetailsCopy.Stats(move) : "", effect, OddsLine(data, stars));
        }

        private static string OddsLine(RowData data, int stars)
        {
            string chance = data.preview.learnPercent > 0f
                ? $"{MoveLearnPreviewUtility.FormatPercent(data.preview.learnPercent)} on the next roll"
                : "Not on the next roll";
            SpeciesProgressionMoveEntry poolEntry = data.poolEntry;
            string window = "";
            if (poolEntry != null)
            {
                int min = Mathf.Clamp(poolEntry.minStar, 0, CombatConstants.STAR_MAX);
                int max = poolEntry.maxStar <= 0 ? CombatConstants.STAR_MAX : Mathf.Clamp(poolEntry.maxStar, min, CombatConstants.STAR_MAX);
                window = min <= 1 && max >= CombatConstants.STAR_MAX ? "  ·  any star" : $"  ·  stars {Mathf.Max(1, min)}-{max}";
            }

            string owned = data.preview.ownedCopyCount > 1
                ? $"  ·  {data.preview.ownedCopyCount} copies owned"
                : data.preview.learned ? "  ·  owned" : "";
            return chance + window + owned;
        }

        private void SetDetail(Sprite icon, Color? pip, string name, string meta, string stats, string effect, string odds)
        {
            if (detailIcon != null)
            {
                detailIcon.sprite = icon;
                detailIcon.enabled = icon != null;
            }

            if (detailPip != null)
            {
                detailPip.enabled = pip.HasValue;
                if (pip.HasValue)
                    detailPip.color = pip.Value;
            }

            if (detailName != null) detailName.text = name ?? "";
            if (detailMeta != null) detailMeta.text = meta ?? "";
            if (detailStats != null) detailStats.text = stats ?? "";
            if (detailEffect != null) detailEffect.text = effect ?? "";
            if (detailOdds != null) detailOdds.text = odds ?? "";
        }

        private int CurrentStars()
        {
            return entry?.snapshot != null ? ChainlingProgressionUtility.NormalizeStars(entry.snapshot.stars) : 0;
        }

        private SpeciesProgressionMoveEntry FindPoolEntry(string moveId)
        {
            if (species?.progressionMovePool == null)
                return null;
            for (int i = 0; i < species.progressionMovePool.Count; i++)
            {
                SpeciesProgressionMoveEntry candidate = species.progressionMovePool[i];
                if (candidate?.move != null && string.Equals(candidate.move.moveId, moveId, StringComparison.Ordinal))
                    return candidate;
            }

            return null;
        }

        private bool IsSignature(SpeciesProgressionMoveEntry poolEntry, MoveDefinitionSO move)
        {
            if (poolEntry != null && poolEntry.isSignature)
                return true;
            return species != null && species.flagshipMove != null && move != null &&
                   string.Equals(species.flagshipMove.moveId, move.moveId, StringComparison.Ordinal);
        }

        private ChainlingProgressionRewardTablesSO ResolveRewardTables()
        {
            if (progressionRewardTables != null)
                return progressionRewardTables;

            PostBattleRewardsConfigSO rewards = BalanceConfigRuntime.PostBattleRewards;
            return rewards != null ? rewards.progressionRewardTables : null;
        }

        private void EnsureRows(int count)
        {
            if (rowTemplate == null || rowsRoot == null)
                return;

            while (rows.Count < count)
            {
                DossierRowView row = Instantiate(rowTemplate, rowsRoot);
                row.name = $"Move_{rows.Count:D2}";
                row.gameObject.SetActive(true);
                row.Focused += HandleRowFocused;
                rows.Add(row);
            }
        }
    }
}
