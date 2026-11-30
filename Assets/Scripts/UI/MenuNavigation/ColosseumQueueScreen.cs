using System;
using System.Collections.Generic;
using System.Threading;
using System.Threading.Tasks;
using Chainbound.Combat;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>
    /// Colosseum queue: pick a mode, pick a team for it, find a match. Modes come from the server
    /// (get_pvp_config); eligibility chips are a preview of the server check. Cancels a waiting row
    /// when the screen closes. The last team per mode is remembered on this device.
    /// </summary>
    public sealed class ColosseumQueueScreen : MenuScreen
    {
        public const string ColosseumScreenId = "colosseum";
        private const string TeamPrefsPrefix = "pvp_team_";

        private static readonly Color Ineligible = new Color(0.16f, 0.12f, 0.14f, 0.94f);
        private static readonly Color ReasonColor = new Color(1f, 0.62f, 0.5f, 1f);

        [SerializeField] private TMP_Text statusLabel;
        [SerializeField] private Button queueButton;
        [SerializeField] private Button cancelButton;

        private SupabaseMatchmakingService matchmaking;
        private CancellationTokenSource queueCancel;
        private bool searching;

        private RectTransform modesRow;
        private TMP_Text modeInfoLabel;
        private TMP_Text teamHeaderLabel;
        private RectTransform rosterRows;
        private TMP_Text teamLabel;
        private Button clearButton;

        private readonly List<PvpModeDefinition> modes = new List<PvpModeDefinition>();
        private readonly List<PlayerRosterEntry> roster = new List<PlayerRosterEntry>();
        private readonly List<string> team = new List<string>();
        private PvpModeDefinition selectedMode;
        private bool rosterLoading;

        protected override void Awake()
        {
            if (string.IsNullOrWhiteSpace(ScreenId))
                SetScreenIdentity(ColosseumScreenId, "Colosseum", GetComponent<CanvasGroup>());
            EnsureLayout();
            base.Awake();
        }

        public override void Show()
        {
            base.Show();
            BindService();
            ApplyCasualGate();
            RebuildModes();
            if (MatchmakingConfigService.Instance != null)
                _ = RefreshCasualGate();
            _ = LoadRoster();
        }

        public override void Hide()
        {
            if (searching)
                _ = CancelQueue();
            base.Hide();
        }

        private void OnDestroy()
        {
            if (queueCancel != null)
            {
                queueCancel.Cancel();
                queueCancel.Dispose();
                queueCancel = null;
            }
        }

        private void EnsureLayout()
        {
            if (statusLabel != null && queueButton != null && cancelButton != null && modesRow != null)
                return;

            RectTransform root = transform as RectTransform;
            if (root == null)
                return;

            var panel = PlayerMenuUiFactory.CreateRect("ColosseumBody", root);
            PlayerMenuUiFactory.Stretch(panel, 48f, 48f, 48f, 48f);
            VerticalLayoutGroup bodyLayout = PlayerMenuUiFactory.VerticalLayout(panel.gameObject, 12f);
            bodyLayout.childControlHeight = true;

            modesRow = PlayerMenuUiFactory.CreateRect("Modes", panel);
            PlayerMenuUiFactory.HorizontalLayout(modesRow.gameObject, 10f);
            PlayerMenuUiFactory.LayoutElement(modesRow.gameObject, preferredHeight: 64f, flexibleWidth: 1f);

            modeInfoLabel = PlayerMenuUiFactory.CreateText("ModeInfo", panel, string.Empty, 22f, TextAlignmentOptions.TopLeft);
            modeInfoLabel.color = PlayerMenuUiFactory.Muted;
            PlayerMenuUiFactory.LayoutElement(modeInfoLabel.gameObject, preferredHeight: 84f, flexibleWidth: 1f);

            teamHeaderLabel = PlayerMenuUiFactory.CreateText("TeamHeader", panel, "Team", 24f, TextAlignmentOptions.MidlineLeft, false);
            PlayerMenuUiFactory.LayoutElement(teamHeaderLabel.gameObject, preferredHeight: 36f, flexibleWidth: 1f);

            Image viewport = PlayerMenuUiFactory.CreateImage("RosterViewport", panel, PlayerMenuUiFactory.Panel);
            viewport.raycastTarget = true;
            PlayerMenuUiFactory.LayoutElement(viewport.gameObject, flexibleWidth: 1f, flexibleHeight: 1f);
            viewport.gameObject.AddComponent<RectMask2D>();
            rosterRows = PlayerMenuUiFactory.CreateRect("Rows", viewport.transform);
            rosterRows.anchorMin = new Vector2(0f, 1f);
            rosterRows.anchorMax = new Vector2(1f, 1f);
            rosterRows.pivot = new Vector2(0.5f, 1f);
            rosterRows.offsetMin = new Vector2(10f, 0f);
            rosterRows.offsetMax = new Vector2(-10f, -10f);
            PlayerMenuUiFactory.VerticalLayout(rosterRows.gameObject, 8f);
            rosterRows.gameObject.AddComponent<ContentSizeFitter>().verticalFit = ContentSizeFitter.FitMode.PreferredSize;
            ScrollRect scroll = viewport.gameObject.AddComponent<ScrollRect>();
            scroll.viewport = viewport.rectTransform;
            scroll.content = rosterRows;
            scroll.horizontal = false;
            scroll.movementType = ScrollRect.MovementType.Clamped;
            scroll.scrollSensitivity = 32f;

            teamLabel = PlayerMenuUiFactory.CreateText("Team", panel, string.Empty, 22f, TextAlignmentOptions.MidlineLeft);
            PlayerMenuUiFactory.LayoutElement(teamLabel.gameObject, preferredHeight: 40f, flexibleWidth: 1f);

            var actions = PlayerMenuUiFactory.CreateRect("Actions", panel);
            PlayerMenuUiFactory.HorizontalLayout(actions.gameObject, 12f);
            PlayerMenuUiFactory.LayoutElement(actions.gameObject, preferredHeight: 72f, flexibleWidth: 1f);

            if (queueButton == null)
            {
                queueButton = PlayerMenuUiFactory.CreateButton("QueueButton", actions, "Find Match", PlayerMenuUiFactory.Accent);
                PlayerMenuUiFactory.LayoutElement(queueButton.gameObject, preferredHeight: 72f, flexibleWidth: 1f);
                queueButton.onClick.AddListener(() => _ = Queue());
                MenuSelectableFocusVisual.EnsureOn(queueButton);
            }

            if (cancelButton == null)
            {
                cancelButton = PlayerMenuUiFactory.CreateButton("CancelButton", actions, "Cancel", PlayerMenuUiFactory.PanelAlt);
                PlayerMenuUiFactory.LayoutElement(cancelButton.gameObject, preferredHeight: 72f, flexibleWidth: 1f);
                cancelButton.onClick.AddListener(() => _ = CancelQueue());
                MenuSelectableFocusVisual.EnsureOn(cancelButton);
            }

            clearButton = PlayerMenuUiFactory.CreateButton("ClearTeamButton", actions, "Clear Team", PlayerMenuUiFactory.PanelAlt);
            PlayerMenuUiFactory.LayoutElement(clearButton.gameObject, preferredHeight: 72f, flexibleWidth: 1f);
            clearButton.onClick.AddListener(ClearTeam);
            MenuSelectableFocusVisual.EnsureOn(clearButton);

            if (statusLabel == null)
            {
                statusLabel = PlayerMenuUiFactory.CreateText("Status", panel, "Pick a mode and a team.", 24f, TextAlignmentOptions.TopLeft);
                PlayerMenuUiFactory.LayoutElement(statusLabel.gameObject, preferredHeight: 64f, flexibleWidth: 1f);
            }
        }

        // ---- Modes ----

        private void RebuildModes()
        {
            modes.Clear();
            if (MatchmakingConfigService.Instance != null)
                modes.AddRange(MatchmakingConfigService.Instance.Modes);
            if (modes.Count == 0)
            {
                MatchmakingConfigSO board = BalanceConfigRuntime.Matchmaking;
                modes.Add(PvpModeDefinition.DefaultCasual(board != null ? board.defaultCasualRulesetId : null));
            }

            string keep = selectedMode != null ? selectedMode.modeId : PvpModeDefinition.CasualModeId;
            selectedMode = modes.Find(x => string.Equals(x.modeId, keep, StringComparison.OrdinalIgnoreCase)) ?? modes[0];

            if (modesRow == null)
                return;
            for (int i = modesRow.childCount - 1; i >= 0; i--)
                Destroy(modesRow.GetChild(i).gameObject);
            foreach (PvpModeDefinition mode in modes)
            {
                PvpModeDefinition captured = mode;
                bool selected = mode == selectedMode;
                Button button = PlayerMenuUiFactory.CreateButton(
                    "Mode_" + mode.modeId,
                    modesRow,
                    mode.displayName,
                    selected ? PlayerMenuUiFactory.Accent : PlayerMenuUiFactory.PanelAlt);
                PlayerMenuUiFactory.LayoutElement(button.gameObject, preferredWidth: 220f, preferredHeight: 64f);
                button.onClick.AddListener(() => SelectMode(captured));
                MenuSelectableFocusVisual.EnsureOn(button);
            }

            LoadSavedTeam();
            RefreshModeInfo();
            RebuildRoster();
        }

        private void SelectMode(PvpModeDefinition mode)
        {
            if (searching || mode == null || mode == selectedMode)
                return;
            selectedMode = mode;
            RebuildModes();
        }

        private void RefreshModeInfo()
        {
            if (modeInfoLabel == null || selectedMode == null)
                return;
            var lines = new List<string>();
            if (!string.IsNullOrWhiteSpace(selectedMode.description))
                lines.Add(selectedMode.description.Trim());
            string window = PvpModeText.Window(selectedMode, ServerNow());
            string rules = PvpModeText.Join(PvpModeText.DescribeRules(selectedMode));
            lines.Add(string.IsNullOrEmpty(window) ? rules : rules + " | " + window);
            if (matchmaking != null && !matchmaking.TryResolveRuleset(selectedMode.rulesetId, BalanceConfigRuntime.Matchmaking, out _))
                lines.Add("Update the game to play this mode.");
            modeInfoLabel.text = string.Join("\n", lines);
        }

        // ---- Team ----

        private async Task LoadRoster()
        {
            if (rosterLoading)
                return;
            SupabasePlayerRosterProvider provider = FindFirstObjectByType<SupabasePlayerRosterProvider>(FindObjectsInactive.Include);
            PlayerRosterSnapshot snapshot = provider != null ? provider.CachedRoster : null;
            if (snapshot == null && provider != null && AccountSessionService.Instance != null)
            {
                PlayerAccountSession session = AccountSessionService.Instance.CurrentSession;
                rosterLoading = true;
                try
                {
                    snapshot = await provider.FetchRosterAsync(session.PlayerProfileId, session.WalletPublicKey);
                }
                finally
                {
                    rosterLoading = false;
                }
                if (this == null)
                    return;
            }

            roster.Clear();
            if (snapshot != null && snapshot.chainlings != null)
            {
                foreach (PlayerRosterEntry entry in snapshot.chainlings)
                {
                    if (entry != null && entry.snapshot != null && !string.IsNullOrWhiteSpace(entry.snapshot.backendChainlingId))
                        roster.Add(entry);
                }
                // Party first, in slot order, then storage.
                roster.Sort((a, b) =>
                {
                    int partyA = a.isPartyMember ? 0 : 1;
                    int partyB = b.isPartyMember ? 0 : 1;
                    return partyA != partyB ? partyA.CompareTo(partyB) : a.partySlot.CompareTo(b.partySlot);
                });
            }

            LoadSavedTeam();
            RebuildRoster();
        }

        private void RebuildRoster()
        {
            if (rosterRows == null)
                return;
            for (int i = rosterRows.childCount - 1; i >= 0; i--)
                Destroy(rosterRows.GetChild(i).gameObject);

            if (roster.Count == 0)
            {
                TMP_Text empty = PlayerMenuUiFactory.CreateText(
                    "Empty", rosterRows, rosterLoading ? "Loading chainlings." : "No chainlings found.", 22f, TextAlignmentOptions.MidlineLeft);
                PlayerMenuUiFactory.LayoutElement(empty.gameObject, preferredHeight: 48f, flexibleWidth: 1f);
            }

            PvpEligibilityCatalog catalog = EligibilityCatalog();
            foreach (PlayerRosterEntry entry in roster)
            {
                string id = entry.snapshot.backendChainlingId;
                int slot = team.IndexOf(id);
                PvpEligibilityResult check = selectedMode != null && catalog != null
                    ? PvpEligibilityEvaluator.EvaluateChainling(selectedMode.eligibility, PvpEligibilityChainling.FromSnapshot(entry.snapshot), catalog)
                    : PvpEligibilityResult.Pass;

                Color color = slot >= 0 ? PlayerMenuUiFactory.Accent : check.Eligible ? PlayerMenuUiFactory.PanelAlt : Ineligible;
                Button button = PlayerMenuUiFactory.CreateButton("Chainling_" + id, rosterRows, RowLabel(entry, slot, check), color);
                PlayerMenuUiFactory.LayoutElement(button.gameObject, preferredHeight: check.Eligible ? 60f : 76f, flexibleWidth: 1f);
                TMP_Text label = button.GetComponentInChildren<TMP_Text>();
                if (label != null)
                {
                    label.alignment = TextAlignmentOptions.MidlineLeft;
                    label.richText = true;
                }
                // An ineligible chainling already on the team stays clickable so it can be removed.
                button.interactable = check.Eligible || slot >= 0;
                button.onClick.AddListener(() => ToggleMember(id));
                MenuSelectableFocusVisual.EnsureOn(button);
            }

            RefreshTeamLabels();
        }

        private string RowLabel(PlayerRosterEntry entry, int slot, PvpEligibilityResult check)
        {
            ChainlingSnapshot snapshot = entry.snapshot;
            string name = !string.IsNullOrWhiteSpace(snapshot.displayName) ? snapshot.displayName.Trim() : SpeciesName(snapshot.speciesId);
            string prefix = slot >= 0 ? $"[{slot + 1}] " : string.Empty;
            string rebirth = snapshot.rebirthCount > 0 ? $"  R{snapshot.rebirthCount}" : string.Empty;
            string line = $"{prefix}{name}  {snapshot.stars} star{(snapshot.stars == 1 ? "" : "s")}{rebirth}";
            if (!check.Eligible)
            {
                string hex = ColorUtility.ToHtmlStringRGB(ReasonColor);
                line += $"\n<size=80%><color=#{hex}>{PvpModeText.Reason(check.Reason)}</color></size>";
            }
            return line;
        }

        private void ToggleMember(string chainlingId)
        {
            if (searching || selectedMode == null)
                return;
            if (team.Remove(chainlingId))
            {
                SaveTeam();
                RebuildRoster();
                return;
            }

            if (team.Count >= selectedMode.RosterMax)
            {
                SetStatus($"{selectedMode.displayName} takes {selectedMode.RosterMax}. Remove one first.");
                return;
            }

            team.Add(chainlingId);
            SaveTeam();
            RebuildRoster();
        }

        private void ClearTeam()
        {
            if (searching)
                return;
            team.Clear();
            SaveTeam();
            RebuildRoster();
        }

        private void RefreshTeamLabels()
        {
            int max = selectedMode != null ? selectedMode.RosterMax : CombatConstants.ROSTER_SIZE;
            if (teamHeaderLabel != null)
                teamHeaderLabel.text = $"Team {team.Count}/{max}. Tap a chainling to add or remove it.";
            if (teamLabel == null)
                return;
            var names = new List<string>();
            for (int i = 0; i < team.Count; i++)
            {
                PlayerRosterEntry entry = roster.Find(x => x.snapshot.backendChainlingId == team[i]);
                names.Add($"{i + 1}. " + (entry != null ? ChainlingName(entry.snapshot) : "?"));
            }
            teamLabel.text = names.Count > 0 ? string.Join("   ", names) : "No team picked yet.";
        }

        /// <summary>The saved team for this mode, else the overworld party. Drops ids no longer owned.</summary>
        private void LoadSavedTeam()
        {
            team.Clear();
            if (selectedMode == null)
                return;
            string saved = PlayerPrefs.GetString(TeamPrefsPrefix + selectedMode.modeId, string.Empty);
            if (!string.IsNullOrEmpty(saved))
            {
                foreach (string id in saved.Split(','))
                {
                    if (team.Count < selectedMode.RosterMax && roster.Exists(x => x.snapshot.backendChainlingId == id) && !team.Contains(id))
                        team.Add(id);
                }
                return;
            }

            foreach (PlayerRosterEntry entry in roster)
            {
                if (entry.isPartyMember && team.Count < selectedMode.RosterMax)
                    team.Add(entry.snapshot.backendChainlingId);
            }
        }

        private void SaveTeam()
        {
            if (selectedMode == null)
                return;
            PlayerPrefs.SetString(TeamPrefsPrefix + selectedMode.modeId, string.Join(",", team));
            PlayerPrefs.Save();
        }

        // ---- Queue ----

        private async Task Queue()
        {
            BindService();
            if (matchmaking == null)
            {
                SetStatus("Matchmaking is not available.");
                return;
            }

            if (searching)
                return;
            if (!CasualQueueOpen())
            {
                SetStatus("Casual battles are turned off.");
                return;
            }

            if (selectedMode == null)
            {
                SetStatus("Pick a mode.");
                return;
            }

            if (!selectedMode.IsOpen(ServerNow()))
            {
                SetStatus($"{selectedMode.displayName} is not open. {PvpModeText.Window(selectedMode, ServerNow())}".Trim());
                return;
            }

            string teamProblem = PreviewTeamProblem();
            if (!string.IsNullOrEmpty(teamProblem))
            {
                SetStatus(teamProblem);
                return;
            }

            searching = true;
            SetStatus($"Searching for a {selectedMode.displayName} match.");
            queueCancel = new CancellationTokenSource();
            string profileId = AccountSessionService.Instance != null
                ? AccountSessionService.Instance.CurrentSession.PlayerProfileId
                : string.Empty;
            MatchmakingEnqueueResult result = await matchmaking.EnqueueAsync(new MatchQueueRequest
            {
                ProfileId = profileId,
                QueueType = "casual",
                AppVersion = Application.version,
                ModeId = selectedMode.modeId,
                ChainlingIds = new List<string>(team),
            }, queueCancel.Token);

            searching = matchmaking.IsSearching;
            if (result != null && result.Accepted && !result.Waiting)
                SetStatus("Match found.");
            else if (result != null && !string.IsNullOrEmpty(result.Error) && result.Error != "cancelled")
                SetStatus(Readable(result));
            else if (!searching)
                SetStatus("Pick a mode and a team.");
        }

        /// <summary>Client preview of the server check; null when the team looks eligible.</summary>
        private string PreviewTeamProblem()
        {
            if (team.Count < selectedMode.RosterMin)
                return selectedMode.RosterMin == 1
                    ? "Pick at least one chainling."
                    : $"Pick at least {selectedMode.RosterMin} chainlings.";
            PvpEligibilityCatalog catalog = EligibilityCatalog();
            if (catalog == null)
                return null;

            var members = new List<PvpEligibilityChainling>();
            foreach (string id in team)
            {
                PlayerRosterEntry entry = roster.Find(x => x.snapshot.backendChainlingId == id);
                if (entry != null)
                    members.Add(PvpEligibilityChainling.FromSnapshot(entry.snapshot));
            }

            PvpEligibilityResult check = PvpEligibilityEvaluator.EvaluateTeam(
                selectedMode.eligibility, members, catalog, selectedMode.RosterMin, selectedMode.RosterMax);
            if (check.Eligible)
                return null;
            return IneligibleText(check.Reason, check.ChainlingIndex);
        }

        private async Task CancelQueue()
        {
            searching = false;
            if (queueCancel != null)
            {
                queueCancel.Cancel();
                queueCancel.Dispose();
                queueCancel = null;
            }

            if (matchmaking != null)
                await matchmaking.CancelAsync(CancellationToken.None);
            SetStatus("Queue cancelled.");
        }

        private async Task RefreshCasualGate()
        {
            if (MatchmakingConfigService.Instance == null)
                return;
            await MatchmakingConfigService.Instance.RefreshAsync();
            if (this == null)
                return;
            ApplyCasualGate();
            RebuildModes();
        }

        private void ApplyCasualGate()
        {
            bool casualOpen = CasualQueueOpen();
            if (queueButton != null)
                queueButton.gameObject.SetActive(casualOpen);
            if (!casualOpen)
                SetStatus("Casual battles are turned off.");
            else if (!searching)
                SetStatus("Pick a mode and a team.");
        }

        private static bool CasualQueueOpen()
        {
            if (MatchmakingConfigService.Instance != null && !MatchmakingConfigService.Instance.ServerCasualEnabled)
                return false;
            MatchmakingConfigSO board = BalanceConfigRuntime.Matchmaking;
            return board == null || board.casualEnabled;
        }

        private void BindService()
        {
            if (matchmaking == null)
                matchmaking = SupabaseMatchmakingService.Instance != null
                    ? SupabaseMatchmakingService.Instance
                    : FindFirstObjectByType<SupabaseMatchmakingService>(FindObjectsInactive.Include);
        }

        private static long ServerNow()
        {
            return MatchmakingConfigService.Instance != null
                ? MatchmakingConfigService.Instance.ServerNowUnix
                : DateTimeOffset.UtcNow.ToUnixTimeSeconds();
        }

        private static PvpEligibilityCatalog EligibilityCatalog()
        {
            PvpModeCatalogSO catalog = PvpModeCatalogSO.Load();
            return catalog != null ? catalog.BuildEligibilityCatalog() : null;
        }

        private static string SpeciesName(string speciesId)
        {
            PvpModeCatalogSO catalog = PvpModeCatalogSO.Load();
            SpeciesDefinitionSO species = catalog != null && catalog.speciesDatabase != null && !string.IsNullOrWhiteSpace(speciesId)
                ? catalog.speciesDatabase.GetById(speciesId)
                : null;
            return species != null && !string.IsNullOrWhiteSpace(species.displayName) ? species.displayName : speciesId;
        }

        private static string ChainlingName(ChainlingSnapshot snapshot)
        {
            return !string.IsNullOrWhiteSpace(snapshot.displayName) ? snapshot.displayName.Trim() : SpeciesName(snapshot.speciesId);
        }

        private void SetStatus(string message)
        {
            if (statusLabel != null)
                statusLabel.text = message;
        }

        private string IneligibleText(string reason, int chainlingIndex)
        {
            string text = PvpModeText.Reason(reason);
            if (chainlingIndex >= 0 && chainlingIndex < team.Count)
            {
                PlayerRosterEntry entry = roster.Find(x => x.snapshot.backendChainlingId == team[chainlingIndex]);
                if (entry != null)
                    return $"{ChainlingName(entry.snapshot)}: {text}.";
            }
            return text + ".";
        }

        private string Readable(MatchmakingEnqueueResult result)
        {
            if (result.Error == "team_ineligible")
                return IneligibleText(result.Reason, result.ChainlingIndex);
            return Readable(result.Error);
        }

        private static string Readable(string error)
        {
            switch (error)
            {
                case "config_mismatch":
                    return "Game version does not match the server. Update and try again.";
                case "update_required":
                    return "Update the game to play this mode.";
                case "server_unreachable":
                    return "The match server cannot be reached.";
                case "casual_disabled":
                    return "Casual battles are turned off.";
                case "mode_unknown":
                    return "That mode is no longer available.";
                case "mode_closed":
                    return "That mode is not open right now.";
                case "mode_not_queueable":
                    return "That mode cannot be queued yet.";
                case "ruleset_rejected":
                    return "This mode changed. Reopen the Colosseum and try again.";
                case "team_invalid":
                case "team_not_owned":
                    return "That team is not valid any more. Pick it again.";
                case "empty_party":
                    return "Pick a team before queueing.";
                case "wallet_required":
                    return "Connect a wallet before queueing.";
                case "match_in_progress":
                    return "You already have a match in progress.";
                case "search_expired":
                    return "Search expired.";
                case "enqueue_cooldown":
                    return "Wait a moment before searching again.";
                case "hub_locked":
                    return "The Colosseum is closed. The ferry is not sailing yet.";
                case "party_fainted":
                    return "Your team has no chainlings that can battle.";
                case "party_too_large":
                    return "This mode allows at most three chainlings.";
                case "party_move_unknown":
                    return "A team move is not legal for PvP battles.";
                default:
                    return error;
            }
        }
    }
}
