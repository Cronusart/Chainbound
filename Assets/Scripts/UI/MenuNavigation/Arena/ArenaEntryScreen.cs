using System.Collections.Generic;
using System.Threading.Tasks;
using Chainbound.Combat;
using TMPro;
using UnityEngine;
using UnityEngine.UI;
using SignalJam.UI.MobileControls;

namespace SignalJam.UI.MenuNavigation
{
    public enum ArenaPage
    {
        Hidden,
        Mode,
        Team,
        Confirm,
        Status,
        Leave,
        Closed,
    }

    /// <summary>
    /// Arena entry menu: mode, team, confirm, and the leave prompt.
    /// The search itself lives on ArenaQueueSession and keeps running after this closes.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class ArenaEntryScreen : MenuScreen, IMenuContentInputHandler, IMenuAdvancedInputHandler
    {
        const string Prompt = "D-Pad Browse   A Select   X Team   Y Rules   B Leave";

        [SerializeField] private ArenaEntryConfigSO config;

        ArenaEntryWidgets widgets;
        ArenaQueueChip chip;
        readonly ArenaTeamPicker team = new ArenaTeamPicker();
        readonly List<ArenaModeChoice> choices = new List<ArenaModeChoice>();
        readonly List<Button> modeButtons = new List<Button>();
        ArenaModeChoice selected;
        ArenaQueueSession session;
        InputLockHandle inputLock;
        bool hasLock;
        InputLockChannel lockChannel;
        bool modeFromStatus;
        int shownSecond = -1;
        bool showSettings = true;
        bool built;
        bool wired;
        MonoBehaviour sfxBehaviour;

        public ArenaPage Page { get; private set; } = ArenaPage.Hidden;
        public Selectable FocusedDefault { get; private set; }
        public ArenaModeChoice Selected => selected;
        public ArenaTeamPicker Team => team;

        public static ArenaEntryScreen Ensure()
        {
            ArenaEntryScreen existing = FindFirstObjectByType<ArenaEntryScreen>(FindObjectsInactive.Include);
            if (existing != null)
                return existing;

            var host = new GameObject("ArenaEntry", typeof(RectTransform));
            if (Application.isPlaying)
                DontDestroyOnLoad(host);
            ArenaEntryScreen screen = host.AddComponent<ArenaEntryScreen>();
            screen.BuildShell();
            host.SetActive(false);
            return screen;
        }

        public static System.Func<Task<bool>> CheckHarborAccess { private get; set; }
        public static async void PresentFromMenu()
        {
            ArenaEntryScreen screen = Ensure();
            screen.ShowClosed("Checking harbor accessâ€¦");
            bool allowed = CheckHarborAccess != null && await CheckHarborAccess();
            if (!screen || screen.Page != ArenaPage.Closed) return;
            if (allowed) screen.Present(searchingOpensStatus: true);
            else screen.ShowClosed("Launch your ship with the Ferryman to enter an open arena.");
        }

        public void Present(bool searchingOpensStatus)
        {
            BuildShell();
            gameObject.SetActive(true);
            session = ArenaQueueSession.Ensure();
            if (config != null)
                session.GraceSeconds = config.leaveGraceSeconds;
            ArenaQueueSession.Changed -= OnSessionChanged;
            ArenaQueueSession.Changed += OnSessionChanged;
            if (searchingOpensStatus && session.IsQueued)
            {
                if (session.Phase == ArenaQueuePhase.Leaving)
                    ShowLeave();
                else
                    ShowStatus();
                return;
            }
            ShowMode();
        }

        public void ShowClosed(string line)
        {
            BuildShell();
            gameObject.SetActive(true);
            Page = ArenaPage.Closed;
            SetOpen(true);
            SetSheet("Colosseum", string.IsNullOrWhiteSpace(line) ? "The Colosseum is closed." : line, "OK", null, null);
            RefreshChip();
            AcquireLock(InputLockChannel.All);
            Play(PlayerMenuSfxCue.MenuOpen);
        }

        public void ShowLeave()
        {
            BuildShell();
            gameObject.SetActive(true);
            session = ArenaQueueSession.Ensure();
            session.BeginLeaveGrace();
            modeFromStatus = false;
            Page = ArenaPage.Leave;
            SetOpen(true);
            SetSheet("Leave the ring?", LeaveBody(), "Return to ring", "Leave queue", null);
            RefreshChip();
            AcquireLock(InputLockChannel.Interaction);
        }

        public void BuildShell()
        {
            if (built && widgets != null && widgets.ModePage != null)
                return;
            ConfigureCanvas();
            widgets = ArenaEntryLayout.Build(transform);
            chip = widgets.Chip != null ? widgets.Chip.GetComponent<ArenaQueueChip>() : null;
            if (config == null)
                config = ArenaEntryConfigSO.CreateRuntimeDefault();
            if (!wired && widgets.Continue != null)
            {
                Wire();
                wired = true;
            }
            SetScreenIdentity("arena", "Arena", GetComponent<CanvasGroup>());
            built = true;
            MenuInputContextController context = GetComponent<MenuInputContextController>();
            if (context != null)
                context.SetContentInputHandler(this);
        }

        public bool TryContinue()
        {
            if (selected == null || selected.Locked)
            {
                Play(PlayerMenuSfxCue.Invalid);
                return false;
            }
            string problem = team.Problem(Catalog());
            if (!string.IsNullOrEmpty(problem))
            {
                widgets.ModeDialogue.text = problem;
                Play(PlayerMenuSfxCue.Invalid);
                return false;
            }
            ShowConfirm();
            return true;
        }

        public void SelectChoice(ArenaModeChoice choice)
        {
            selected = choice;
            if (choice != null && choice.Mode != null)
            {
                team.Mode = choice.Mode;
                team.Load();
            }
            RebuildModes();
            RefreshHero();
            Play(choice != null && choice.Locked ? PlayerMenuSfxCue.Invalid : PlayerMenuSfxCue.PanelSwitch);
        }

        public void SetChoicesForTests(IList<ArenaModeChoice> next)
        {
            BuildShell();
            choices.Clear();
            if (next != null)
                choices.AddRange(next);
            if (choices.Count > 0)
                selected = choices[0];
            RebuildModes();
            ShowMode();
        }

        public override bool TryHandleCancel()
        {
            if (Page == ArenaPage.Confirm || Page == ArenaPage.Team)
            {
                ShowMode();
                return true;
            }
            if (Page == ArenaPage.Mode && modeFromStatus && session != null && session.IsQueued)
            {
                ShowStatus();
                return true;
            }
            if (Page == ArenaPage.Status || Page == ArenaPage.Closed || Page == ArenaPage.Leave || Page == ArenaPage.Mode)
            {
                HideMenu();
                return true;
            }
            return false;
        }

        /// <summary>Status sheet: reopen the mode list while the current search keeps running.</summary>
        public void ChangeEvent()
        {
            if (session == null || !session.IsQueued)
            {
                ShowMode();
                return;
            }
            modeFromStatus = true;
            ShowMode();
        }

        /// <summary>Cancels the search and closes the arena menu.</summary>
        public void LeaveQueue()
        {
            modeFromStatus = false;
            if (session != null && session.IsQueued)
                _ = session.CancelSearch();
            HideMenu();
        }

        public bool TryHandleMove(Vector2 move) => false;

        public bool TryHandleSubmit()
        {
            if (Page == ArenaPage.Mode)
                return TryContinue();
            return false;
        }

        public bool TryHandleDetailedView()
        {
            if (Page != ArenaPage.Mode)
                return false;
            showSettings = !showSettings;
            RefreshHero();
            return true;
        }

        public bool TryHandleCloseMenu()
        {
            HideMenu();
            return true;
        }

        public bool TryHandleSpecialInteraction()
        {
            if (Page != ArenaPage.Mode || selected == null || selected.Locked)
                return false;
            ShowTeam();
            return true;
        }

        public bool TryHandleGuide() => false;

        void ShowMode()
        {
            if (choices.Count == 0)
                BuildChoices();
            if (selected == null && session != null && session.IsQueued)
                selected = FindChoice(session.ModeId);
            Page = ArenaPage.Mode;
            gameObject.SetActive(true);
            SetOpen(true);
            SetPages(true, false, false);
            RebuildModes();
            RefreshHero();
            RefreshChip();
            AcquireLock(InputLockChannel.All);
            Play(PlayerMenuSfxCue.MenuOpen);
        }

        ArenaModeChoice FindChoice(string id)
        {
            for (int i = 0; i < choices.Count; i++)
            {
                if (choices[i] != null && string.Equals(choices[i].Id, id, System.StringComparison.Ordinal))
                    return choices[i];
            }
            return choices.Count > 0 ? choices[0] : null;
        }

        void ShowTeam()
        {
            Page = ArenaPage.Team;
            SetOpen(true);
            SetPages(false, true, false);
            RebuildRoster();
            var rosterButtons = new List<Selectable>();
            if (widgets.RosterContent != null)
            {
                Button[] buttons = widgets.RosterContent.GetComponentsInChildren<Button>(false);
                rosterButtons.AddRange(buttons);
            }
            if (rosterButtons.Count > 0)
                MenuSelectableNavigation.ConfigureGrid(rosterButtons, 1);
            if (rosterButtons.Count > 0 && widgets.Done != null)
                MenuSelectableNavigation.LinkVertical(rosterButtons[rosterButtons.Count - 1], widgets.Done);
            if (widgets.Done != null && widgets.ClearTeam != null)
                MenuSelectableNavigation.LinkVertical(widgets.Done, widgets.ClearTeam);
            if (widgets.Done != null)
                rosterButtons.Add(widgets.Done);
            if (widgets.ClearTeam != null)
                rosterButtons.Add(widgets.ClearTeam);
            FocusChain(rosterButtons, rosterButtons.Count > 0 ? rosterButtons[0] : widgets.Done);
        }

        void ShowConfirm()
        {
            Page = ArenaPage.Confirm;
            SetOpen(true);
            string title = selected != null ? selected.Title : "Casual";
            if (session != null && session.IsQueued)
            {
                bool same = selected != null && string.Equals(selected.Id, session.ModeId, System.StringComparison.Ordinal);
                string body = same
                    ? "Your " + session.ModeName + " search restarts with this team.\n" + team.Preview()
                    : "Your " + session.ModeName + " search stops and a " + title + " search starts.\n" + team.Preview();
                SetSheet(same ? "Restart search?" : "Switch queue?", body, same ? "Restart" : "Switch", "Back", null);
            }
            else
            {
                SetSheet("Join the ring?", title + "\n" + team.Preview() + "\n\nThe search keeps running while you stand in the ring.",
                    "Join ring", "Back", null);
            }
            Play(PlayerMenuSfxCue.Confirm);
        }

        void ShowStatus()
        {
            modeFromStatus = false;
            Page = ArenaPage.Status;
            gameObject.SetActive(true);
            SetOpen(true);
            SetSheet(session != null ? session.ModeName + " queue" : "Queue", StatusBody(), "Keep searching", "Change event", "Leave queue");
            RefreshChip();
            AcquireLock(InputLockChannel.All);
        }

        public void ShowFailure(string message)
        {
            BuildShell();
            gameObject.SetActive(true);
            modeFromStatus = false;
            Page = ArenaPage.Status;
            SetOpen(true);
            SetSheet("Queue", message, "OK", null, null);
            RefreshChip();
            AcquireLock(InputLockChannel.All);
        }

        void HideMenu()
        {
            Page = ArenaPage.Hidden;
            modeFromStatus = false;
            SetPages(false, false, false);
            SetOpen(false);
            ReleaseLock();
            RefreshChip();
            if (session == null || !session.IsQueued)
                gameObject.SetActive(false);
            Play(PlayerMenuSfxCue.MenuClose);
        }

        /// <summary>Shows the sheet with up to three buttons. A null label hides that button.</summary>
        void SetSheet(string title, string body, string primary, string secondary, string tertiary)
        {
            SetPages(false, false, true);
            widgets.SheetTitle.text = title;
            widgets.SheetBody.text = body;
            SetButton(widgets.SheetPrimary, primary);
            SetButton(widgets.SheetSecondary, secondary);
            SetButton(widgets.SheetTertiary, tertiary);
            shownSecond = -1;
            Focus(widgets.SheetPrimary);
        }

        static void SetButton(Button button, string label)
        {
            if (button == null)
                return;
            button.gameObject.SetActive(!string.IsNullOrEmpty(label));
            if (string.IsNullOrEmpty(label))
                return;
            TMP_Text text = button.GetComponentInChildren<TMP_Text>(true);
            if (text != null)
                text.text = label;
        }

        string StatusBody()
        {
            if (session == null)
                return "Searching.";
            return "In queue " + ArenaQueueChip.Elapsed(session) + "\n" + QueuedTeam()
                + "\n\nStay in the ring to keep searching.";
        }

        string LeaveBody()
        {
            int seconds = session != null ? Mathf.CeilToInt(session.GraceRemaining) : 0;
            return "Step back into the ring within " + PvpModeText.Clock(seconds)
                + " to keep your place, or leave the queue.";
        }

        string QueuedTeam()
        {
            if (session == null || session.TeamIds.Count == 0)
                return "Team: overworld party";
            var names = new System.Text.StringBuilder("Team: ");
            for (int i = 0; i < session.TeamIds.Count; i++)
            {
                if (i > 0)
                    names.Append(", ");
                PlayerRosterEntry entry = team.Find(session.TeamIds[i]);
                names.Append(entry != null && entry.snapshot != null && !string.IsNullOrWhiteSpace(entry.snapshot.displayName)
                    ? entry.snapshot.displayName
                    : "Chainling");
            }
            return names.ToString();
        }

        void SetPages(bool mode, bool teamPage, bool sheet)
        {
            if (widgets.ModePage != null)
                widgets.ModePage.SetActive(mode);
            if (widgets.TeamPage != null)
                widgets.TeamPage.SetActive(teamPage);
            if (widgets.Sheet != null)
                widgets.Sheet.SetActive(sheet);
        }

        void Wire()
        {
            widgets.Continue.onClick.AddListener(() => TryContinue());
            widgets.EditTeam.onClick.AddListener(() =>
            {
                if (selected != null && !selected.Locked)
                    ShowTeam();
            });
            widgets.Done.onClick.AddListener(ShowMode);
            widgets.ClearTeam.onClick.AddListener(() =>
            {
                team.Clear();
                RebuildRoster();
            });
            widgets.SheetPrimary.onClick.AddListener(OnPrimary);
            widgets.SheetSecondary.onClick.AddListener(OnSecondary);
            if (widgets.SheetTertiary != null)
                widgets.SheetTertiary.onClick.AddListener(OnTertiary);
            if (widgets.ChipButton != null)
                widgets.ChipButton.onClick.AddListener(() => Present(true));
        }

        void OnPrimary()
        {
            if (Page == ArenaPage.Confirm)
            {
                Join();
                return;
            }
            HideMenu();
        }

        void OnSecondary()
        {
            if (Page == ArenaPage.Confirm)
            {
                ShowMode();
                return;
            }
            if (Page == ArenaPage.Status && session != null && session.IsQueued)
            {
                ChangeEvent();
                return;
            }
            if (Page == ArenaPage.Leave)
            {
                LeaveQueue();
                return;
            }
            HideMenu();
        }

        void OnTertiary()
        {
            if (Page == ArenaPage.Status)
            {
                Play(PlayerMenuSfxCue.Cancel);
                LeaveQueue();
                return;
            }
            HideMenu();
        }

        void Join()
        {
            session = ArenaQueueSession.Ensure();
            if (config != null)
                session.GraceSeconds = config.leaveGraceSeconds;
            ArenaQueueSession.Changed -= OnSessionChanged;
            ArenaQueueSession.Changed += OnSessionChanged;
            int timeout = 120;
            MatchmakingConfigSO board = BalanceConfigRuntime.Matchmaking;
            if (board != null)
                timeout = board.queueTimeoutSeconds;
            session.BeginSearch(selected != null ? selected.Mode : null, team.Team, timeout);
            HideMenu();
            RefreshChip();
        }

        void OnSessionChanged(ArenaQueueSession current)
        {
            if (this == null)
            {
                ArenaQueueSession.Changed -= OnSessionChanged;
                return;
            }
            if (current == null)
                return;
            session = current;
            RefreshChip();
            if (current.Phase == ArenaQueuePhase.Failed)
            {
                ShowFailure(current.Status);
                return;
            }
            if (current.Phase == ArenaQueuePhase.Matched)
            {
                HideMenu();
                return;
            }
            RefreshLiveText();
        }

        /// <summary>Queue clocks on the open page, rewritten once a second.</summary>
        void RefreshLiveText()
        {
            if (session == null || !session.IsQueued || widgets == null)
                return;
            int second = session.Phase == ArenaQueuePhase.Leaving
                ? Mathf.CeilToInt(session.GraceRemaining)
                : Mathf.FloorToInt(session.Elapsed);
            if (second == shownSecond)
                return;
            shownSecond = second;
            if (Page == ArenaPage.Status && widgets.SheetBody != null)
                widgets.SheetBody.text = StatusBody();
            else if (Page == ArenaPage.Leave && widgets.SheetBody != null)
                widgets.SheetBody.text = LeaveBody();
            else if (Page == ArenaPage.Mode && widgets.ModePrompt != null)
                widgets.ModePrompt.text = ModePrompt();
        }

        string ModePrompt()
        {
            if (session == null || !session.IsQueued)
                return Prompt;
            return "In queue: " + session.ModeName + "  " + ArenaQueueChip.Elapsed(session) + "\n" + Prompt;
        }

        void BuildChoices()
        {
            choices.Clear();
            IReadOnlyList<PvpModeDefinition> modes = LiveModes();
            bool anyCup = false;
            for (int i = 0; i < modes.Count; i++)
            {
                PvpModeDefinition mode = modes[i];
                if (mode == null)
                    continue;
                bool cup = string.Equals(mode.kind, "cup", System.StringComparison.OrdinalIgnoreCase);
                if (cup)
                    anyCup = true;
                choices.Add(ChoiceFor(mode, cup ? "Events" : "Play now"));
            }
            if (!anyCup)
            {
                // Cups arrive from the server. An empty section is omitted.
            }
            if (config != null && config.locked != null)
            {
                for (int i = 0; i < config.locked.Length; i++)
                {
                    ArenaLockedPreview preview = config.locked[i];
                    if (preview == null)
                        continue;
                    ArenaKindStyle style = config.StyleFor(preview.kind);
                    choices.Add(new ArenaModeChoice
                    {
                        Id = "locked_" + preview.kind,
                        Section = "Coming soon",
                        Title = preview.displayName,
                        Badge = style.badge,
                        Summary = preview.summary,
                        Schedule = "Not open yet",
                        Rules = preview.summary,
                        Settings = "Coming soon. No wager.",
                        Accent = style.accent,
                        Locked = true,
                    });
                }
            }
            if (selected == null && choices.Count > 0)
                selected = choices[0];
            if (selected != null && selected.Mode != null)
            {
                team.Mode = selected.Mode;
                team.Load();
            }
        }

        ArenaModeChoice ChoiceFor(PvpModeDefinition mode, string section)
        {
            ArenaKindStyle style = config != null ? config.StyleFor(mode.kind) : new ArenaKindStyle();
            long now = 0;
            if (MatchmakingConfigService.Instance != null)
                now = MatchmakingConfigService.Instance.ServerNowUnix;
            string window = PvpModeText.Window(mode, now);
            return new ArenaModeChoice
            {
                Id = mode.modeId,
                Section = section,
                Title = string.IsNullOrWhiteSpace(mode.displayName) ? mode.modeId : mode.displayName,
                Badge = style.badge,
                Summary = config != null ? config.TaglineFor(mode.modeId, mode.description) : mode.description,
                Schedule = string.IsNullOrEmpty(window) ? "Always open" : window,
                Rules = PvpModeText.Join(PvpModeText.DescribeRules(mode), "\n"),
                Settings = PvpModeText.Join(PvpModeText.DescribeMatchSettings(mode, BalanceConfigRuntime.Matchmaking), "\n"),
                Accent = style.accent,
                Locked = false,
                Mode = mode,
            };
        }

        static IReadOnlyList<PvpModeDefinition> LiveModes()
        {
            if (MatchmakingConfigService.Instance != null && MatchmakingConfigService.Instance.Modes.Count > 0)
                return MatchmakingConfigService.Instance.Modes;
            MatchmakingConfigSO board = BalanceConfigRuntime.Matchmaking;
            return new[] { PvpModeDefinition.DefaultCasual(board != null ? board.defaultCasualRulesetId : "pvp_casual") };
        }

        void RebuildModes()
        {
            modeButtons.Clear();
            string queuedId = session != null && session.IsQueued ? session.ModeId : null;
            modeButtons.AddRange(ArenaModeListView.Rebuild(widgets.ModeContent, choices, SelectChoice, selected != null ? selected.Id : null, queuedId));
            var order = new List<Selectable>();
            for (int i = 0; i < modeButtons.Count; i++)
                order.Add(modeButtons[i]);
            if (widgets.EditTeam != null)
                order.Add(widgets.EditTeam);
            if (widgets.Continue != null)
                order.Add(widgets.Continue);
            MenuSelectableNavigation.ConfigureGrid(modeButtons, 1);
            if (modeButtons.Count > 0 && widgets.EditTeam != null)
                MenuSelectableNavigation.LinkVertical(modeButtons[modeButtons.Count - 1], widgets.EditTeam);
            if (widgets.EditTeam != null && widgets.Continue != null)
                MenuSelectableNavigation.LinkVertical(widgets.EditTeam, widgets.Continue);
            Selectable lastMode = modeButtons.Count > 0 ? modeButtons[modeButtons.Count - 1] : null;
            LinkHorizontal(lastMode, widgets.EditTeam);
            if (widgets.Continue != null && lastMode != null)
            {
                Navigation nav = widgets.Continue.navigation;
                nav.mode = Navigation.Mode.Explicit;
                nav.selectOnLeft = lastMode;
                widgets.Continue.navigation = nav;
            }
            FocusChain(order, modeButtons.Count > 0 ? modeButtons[0] : widgets.Continue);
        }

        void RebuildRoster()
        {
            if (widgets.RosterContent == null)
                return;
            for (int i = widgets.RosterContent.childCount - 1; i >= 0; i--)
            {
                GameObject child = widgets.RosterContent.GetChild(i).gameObject;
                if (Application.isPlaying)
                    Destroy(child);
                else
                    DestroyImmediate(child);
            }
            PvpEligibilityCatalog catalog = Catalog();
            for (int i = 0; i < team.Roster.Count; i++)
            {
                PlayerRosterEntry entry = team.Roster[i];
                if (entry == null || entry.snapshot == null)
                    continue;
                string id = entry.snapshot.backendChainlingId;
                int slot = team.Team.IndexOf(id);
                PvpEligibilityResult check = team.Mode != null
                    ? PvpEligibilityEvaluator.EvaluateChainling(team.Mode.eligibility, PvpEligibilityChainling.FromSnapshot(entry.snapshot), catalog)
                    : PvpEligibilityResult.Pass;
                Color color = slot >= 0 ? ArenaEntryLayout.Orange : check.Eligible ? ArenaEntryLayout.Maroon : ArenaEntryLayout.Gray;
                string name = string.IsNullOrWhiteSpace(entry.snapshot.displayName) ? entry.snapshot.speciesId : entry.snapshot.displayName;
                string label = (slot >= 0 ? "[" + (slot + 1) + "] " : string.Empty) + name;
                if (!check.Eligible)
                    label += "\n" + PvpModeText.Reason(check.Reason);
                Button button = ArenaEntryLayout.RowButton(widgets.RosterContent, "Chainling_" + id, label, color);
                button.interactable = check.Eligible || slot >= 0;
                string captured = id;
                button.onClick.AddListener(() =>
                {
                    string note = team.Toggle(captured);
                    if (!string.IsNullOrEmpty(note) && widgets.TeamDialogue != null)
                        widgets.TeamDialogue.text = note;
                    RebuildRoster();
                });
            }
            if (widgets.Detail != null)
                widgets.Detail.text = team.Preview();
            if (widgets.TeamDialogue != null)
                widgets.TeamDialogue.text = "Team " + team.Team.Count + "/" + (team.Mode != null ? team.Mode.RosterMax : 3) + ".";
        }

        void RefreshHero()
        {
            if (widgets.HeroName == null || selected == null)
                return;
            widgets.HeroName.text = selected.Title;
            widgets.HeroBadge.text = selected.Badge;
            widgets.HeroSchedule.text = selected.Schedule;
            widgets.HeroSummary.text = selected.Summary;
            if (widgets.HeroBanner != null)
                widgets.HeroBanner.color = selected.Accent;
            if (widgets.ModeDialogue != null)
                widgets.ModeDialogue.text = showSettings ? selected.Settings : selected.Rules;
            if (widgets.ModePrompt != null)
                widgets.ModePrompt.text = ModePrompt();
            if (widgets.TeamSlots != null)
            {
                TMP_Text preview = widgets.TeamSlots.GetComponentInChildren<TMP_Text>();
                if (preview == null)
                {
                    preview = PlayerMenuUiFactory.CreateText("Preview", widgets.TeamSlots, team.Preview(), 22f, TextAlignmentOptions.TopLeft);
                    ArenaEntryLayout.ApplyFont(preview);
                }
                preview.text = team.Preview();
            }
        }

        void RefreshChip()
        {
            if (chip != null)
                chip.Show(session, Page != ArenaPage.Hidden);
        }

        static PvpEligibilityCatalog Catalog()
        {
            PvpModeCatalogSO catalog = PvpModeCatalogSO.Load();
            return catalog != null ? catalog.BuildEligibilityCatalog() : new PvpEligibilityCatalog();
        }

        void Focus(Selectable selectable)
        {
            var row = new List<Selectable>();
            if (widgets.SheetPrimary != null && widgets.SheetPrimary.gameObject.activeInHierarchy)
                row.Add(widgets.SheetPrimary);
            if (widgets.SheetSecondary != null && widgets.SheetSecondary.gameObject.activeInHierarchy)
                row.Add(widgets.SheetSecondary);
            if (widgets.SheetTertiary != null && widgets.SheetTertiary.gameObject.activeInHierarchy)
                row.Add(widgets.SheetTertiary);
            if (row.Count > 1)
                MenuSelectableNavigation.ConfigureHorizontalChain(row);
            FocusChain(row, selectable);
        }

        void FocusChain(List<Selectable> order, Selectable fallback)
        {
            FocusedDefault = fallback;
            MenuInputContextController context = GetComponent<MenuInputContextController>();
            if (context == null)
                return;
            context.SetContentInputHandler(this);
            context.SetContentNavigation(order, fallback, transform);
        }

        /// <summary>
        /// The full menu chrome and its input owner. While only the queue chip is up, both stay off
        /// so the player can walk.
        /// </summary>
        void SetOpen(bool open)
        {
            Transform chrome = transform.Find("ArenaBackground");
            if (chrome != null)
                chrome.gameObject.SetActive(open);
            MenuInputContextController context = GetComponent<MenuInputContextController>();
            if (context != null)
                context.enabled = open;
        }

        static void LinkHorizontal(Selectable left, Selectable right)
        {
            if (left != null)
            {
                Navigation nav = left.navigation;
                nav.mode = Navigation.Mode.Explicit;
                nav.selectOnRight = right;
                left.navigation = nav;
            }
            if (right != null)
            {
                Navigation nav = right.navigation;
                nav.mode = Navigation.Mode.Explicit;
                nav.selectOnLeft = left;
                right.navigation = nav;
            }
        }

        /// <summary>
        /// Menu pages lock all gameplay input so the D-pad browses instead of walking. The leave prompt
        /// locks interaction only, so the player can still walk back into the ring.
        /// </summary>
        void AcquireLock(InputLockChannel channel)
        {
            if (hasLock && lockChannel == channel)
                return;
            ReleaseLock();
            if (InputLockService.Instance == null)
                return;
            inputLock = InputLockService.Instance.AcquireLock("ArenaEntry", channel, this);
            hasLock = inputLock.IsValid;
            lockChannel = channel;
        }

        void ReleaseLock()
        {
            if (!hasLock)
                return;
            inputLock.Release();
            inputLock = default;
            hasLock = false;
        }

        void Play(PlayerMenuSfxCue cue)
        {
            IPlayerMenuSfxPlayer player = PlayerMenuSfxResolver.Resolve(null, ref sfxBehaviour);
            player?.PlayCue(cue);
        }

        void ConfigureCanvas()
        {
            Canvas canvas = GetComponent<Canvas>();
            if (canvas == null)
                canvas = gameObject.AddComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = 860;
            RectTransform rect = transform as RectTransform;
            if (rect != null)
                PlayerMenuUiFactory.Stretch(rect);
            CanvasScaler scaler = GetComponent<CanvasScaler>();
            if (scaler == null)
                scaler = gameObject.AddComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(2670f, 1200f);
            scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;
            scaler.matchWidthOrHeight = 0.5f;
            if (GetComponent<GraphicRaycaster>() == null)
                gameObject.AddComponent<GraphicRaycaster>();
            if (GetComponent<CanvasGroup>() == null)
                gameObject.AddComponent<CanvasGroup>();
            if (GetComponent<MenuInputContextController>() == null)
                gameObject.AddComponent<MenuInputContextController>();
        }

        async Task LoadRoster()
        {
            SupabasePlayerRosterProvider provider = FindFirstObjectByType<SupabasePlayerRosterProvider>(FindObjectsInactive.Include);
            PlayerRosterSnapshot snapshot = provider != null ? provider.CachedRoster : null;
            if (snapshot == null && provider != null && AccountSessionService.Instance != null)
            {
                PlayerAccountSession account = AccountSessionService.Instance.CurrentSession;
                snapshot = await provider.FetchRosterAsync(account.PlayerProfileId, account.WalletPublicKey);
                if (this == null)
                    return;
            }
            team.Roster.Clear();
            if (snapshot != null && snapshot.chainlings != null)
            {
                for (int i = 0; i < snapshot.chainlings.Count; i++)
                {
                    PlayerRosterEntry entry = snapshot.chainlings[i];
                    if (entry != null && entry.snapshot != null && !string.IsNullOrWhiteSpace(entry.snapshot.backendChainlingId))
                        team.Roster.Add(entry);
                }
            }
            team.Load();
            if (Page == ArenaPage.Team)
                RebuildRoster();
            else
                RefreshHero();
        }

        void OnDestroy()
        {
            ArenaQueueSession.Changed -= OnSessionChanged;
            ReleaseLock();
        }

        public override void Show()
        {
            Present(true);
            _ = LoadRoster();
        }

        public override void Hide()
        {
            HideMenu();
        }
    }
}
