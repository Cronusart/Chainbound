using System.Collections.Generic;
using System.Threading;
using System.Threading.Tasks;
using Chainbound.Combat;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation.Editor.Tests
{
    public sealed class ArenaEntryFlowTests
    {
        readonly List<GameObject> created = new List<GameObject>();
        FakeMatchmaking fake;

        [TearDown]
        public void TearDown()
        {
            if (ArenaQueueSession.Instance != null)
            {
                ArenaQueueSession session = ArenaQueueSession.Instance;
                session.CancelSearch();
                Object.DestroyImmediate(session.gameObject);
            }
            for (int i = created.Count - 1; i >= 0; i--)
            {
                if (created[i] != null)
                    Object.DestroyImmediate(created[i]);
            }
            created.Clear();
        }

        [Test]
        public void SlotsStayInsideTheHudFrameAndButtonsMeetTheTouchSize()
        {
            ArenaEntryScreen screen = NewScreen();
            AssertAnchor("SafeArea/ModePage/TopLeft", ArenaEntryLayout.TopLeftMin, ArenaEntryLayout.TopLeftMax);
            AssertAnchor("SafeArea/ModePage/TopCenter", ArenaEntryLayout.TopCenterMin, ArenaEntryLayout.TopCenterMax);
            AssertAnchor("SafeArea/ModePage/TopRight", ArenaEntryLayout.TopRightMin, ArenaEntryLayout.TopRightMax);
            AssertAnchor("SafeArea/ModePage/DialogueLowerCenter", ArenaEntryLayout.DialogueMin, ArenaEntryLayout.DialogueMax);
            AssertAnchor("SafeArea/SheetDim/Card", ArenaEntryLayout.SheetMin, ArenaEntryLayout.SheetMax);
            AssertAnchor("SafeArea/Chip", ArenaEntryLayout.ChipMin, ArenaEntryLayout.ChipMax);

            Button[] buttons = screen.GetComponentsInChildren<Button>(true);
            Assert.Greater(buttons.Length, 0);
            for (int i = 0; i < buttons.Length; i++)
            {
                LayoutElement element = buttons[i].GetComponent<LayoutElement>();
                Assert.IsNotNull(element, buttons[i].name);
                Assert.That(element.minHeight, Is.GreaterThanOrEqualTo(84f), buttons[i].name);
                Assert.IsTrue(SitsInSlot(buttons[i].transform), buttons[i].name + " is outside a HUD slot");
            }
        }

        [Test]
        public void BackWalksConfirmThenTeamThenModeAndDoesNotCancelASearch()
        {
            ArenaEntryScreen screen = NewScreen();
            PvpModeDefinition mode = PvpModeDefinition.DefaultCasual("pvp_casual");
            var casual = new ArenaModeChoice
            {
                Id = "casual",
                Section = "Play now",
                Title = "Casual",
                Locked = false,
                Mode = mode,
                Settings = "No wager.",
            };
            var locked = new ArenaModeChoice
            {
                Id = "ranked",
                Section = "Coming soon",
                Title = "Ranked",
                Locked = true,
                Settings = "Coming soon.",
            };
            screen.SetChoicesForTests(new[] { casual, locked });
            Assert.AreEqual(ArenaPage.Mode, screen.Page);
            Assert.AreEqual("Mode_casual", screen.FocusedDefault.name);
            Assert.AreEqual(Navigation.Mode.Explicit, screen.FocusedDefault.navigation.mode);

            screen.SelectChoice(locked);
            Assert.IsFalse(screen.TryContinue());
            Assert.AreEqual(ArenaPage.Mode, screen.Page);
            Assert.IsFalse(screen.TryHandleSpecialInteraction());

            screen.SelectChoice(casual);
            Assert.IsTrue(screen.TryHandleSpecialInteraction());
            Assert.AreEqual(ArenaPage.Team, screen.Page);
            Assert.IsTrue(screen.TryHandleCancel());
            Assert.AreEqual(ArenaPage.Mode, screen.Page);

            screen.Team.Roster.Add(new PlayerRosterEntry
            {
                snapshot = new ChainlingSnapshot { backendChainlingId = "a", displayName = "A" },
            });
            screen.Team.Team.Add("a");
            Assert.IsTrue(screen.TryContinue());
            Assert.AreEqual(ArenaPage.Confirm, screen.Page);
            Assert.AreEqual("Join ring", screen.FocusedDefault.GetComponentInChildren<TMPro.TMP_Text>().text);
            Assert.IsTrue(screen.TryHandleCancel());
            Assert.AreEqual(ArenaPage.Mode, screen.Page);

            ArenaQueueSession session = NewSession();
            session.BeginSearch(mode, new[] { "a" }, 120);
            Assert.IsTrue(screen.TryHandleCancel());
            Assert.AreEqual(ArenaPage.Hidden, screen.Page);
            Assert.AreEqual(ArenaQueuePhase.Searching, session.Phase);
            Assert.AreEqual(0, fake.Cancels);
        }

        [Test]
        public void LeaveGraceCancelsOnceAndReturningClearsIt()
        {
            ArenaQueueSession session = NewSession();
            session.GraceSeconds = 8f;
            session.BeginSearch(PvpModeDefinition.DefaultCasual("pvp_casual"), new[] { "a" }, 120);
            Assert.AreEqual(ArenaQueuePhase.Searching, session.Phase);

            session.BeginLeaveGrace();
            session.Tick(7.5f);
            Assert.AreEqual(ArenaQueuePhase.Leaving, session.Phase);
            Assert.AreEqual(0, fake.Cancels);

            session.ClearGrace();
            session.Tick(30f);
            Assert.AreEqual(ArenaQueuePhase.Searching, session.Phase);
            Assert.AreEqual(0, fake.Cancels);

            session.BeginLeaveGrace();
            session.Tick(8.1f);
            Assert.AreEqual(ArenaQueuePhase.Cancelled, session.Phase);
            Assert.AreEqual(1, fake.Cancels);
        }

        [Test]
        public void ChipShowsElapsedTimeAndTheGraceCountdown()
        {
            ArenaEntryScreen screen = NewScreen();
            ArenaQueueChip chip = screen.GetComponentInChildren<ArenaQueueChip>(true);
            ArenaQueueSession session = NewSession();
            session.GraceSeconds = 8f;
            session.BeginSearch(PvpModeDefinition.DefaultCasual("pvp_casual"), new[] { "a" }, 120);
            session.Tick(65f);
            chip.Show(session);
            string searching = chip.GetComponentInChildren<TMPro.TMP_Text>(true).text;
            Assert.That(searching, Does.Contain("1:05"));
            Assert.That(searching, Does.Contain("2:00"));

            session.BeginLeaveGrace();
            chip.Show(session);
            string leaving = chip.GetComponentInChildren<TMPro.TMP_Text>(true).text;
            Assert.That(leaving, Does.Contain("Return to ring"));
            Assert.That(leaving, Does.Contain("0:08"));
        }

        [Test]
        public void InteractWhileQueuedOffersKeepChangeAndLeaveWithALiveTimer()
        {
            ArenaEntryScreen screen = QueuedScreen(out ArenaQueueSession session, out _, out _);
            screen.Present(true);

            Assert.AreEqual(ArenaPage.Status, screen.Page);
            Assert.AreEqual("Keep searching", Label(screen, "Primary"));
            Assert.AreEqual("Change event", Label(screen, "Secondary"));
            Assert.AreEqual("Leave queue", Label(screen, "Tertiary"));
            Assert.AreEqual("Primary", screen.FocusedDefault.name, "the safe choice is the default");
            Assert.IsFalse(screen.GetComponentInChildren<ArenaQueueChip>(true).gameObject.activeSelf,
                "the chip would cover the menu");

            session.Tick(42f);
            Assert.That(Text(screen, "SafeArea/SheetDim/Card/Body"), Does.Contain("0:42 / 2:00"));

            Assert.IsTrue(screen.TryHandleCancel(), "B keeps searching");
            Assert.AreEqual(ArenaPage.Hidden, screen.Page);
            Assert.AreEqual(ArenaQueuePhase.Searching, session.Phase);
            Assert.IsTrue(screen.GetComponentInChildren<ArenaQueueChip>(true).gameObject.activeSelf);
            Assert.AreEqual(0, fake.Cancels);
        }

        [Test]
        public void ChangeEventSwitchesTheQueueAfterTheOldSearchIsCancelled()
        {
            ArenaEntryScreen screen = QueuedScreen(out ArenaQueueSession session, out _, out ArenaModeChoice cup);
            screen.Present(true);

            screen.ChangeEvent();
            Assert.AreEqual(ArenaPage.Mode, screen.Page);
            Assert.AreEqual(ArenaQueuePhase.Searching, session.Phase, "browsing does not drop the search");
            Assert.That(Text(screen, "SafeArea/ModePage/TopLeft/Viewport/Modes/Mode_casual/Label"), Does.Contain("in queue"));
            Assert.That(Text(screen, "SafeArea/ModePage/DialogueLowerCenter/Prompt"), Does.Contain("In queue: Casual"));

            Assert.IsTrue(screen.TryHandleCancel());
            Assert.AreEqual(ArenaPage.Status, screen.Page, "B from the event list goes back to the queue sheet");
            screen.ChangeEvent();

            screen.SelectChoice(cup);
            screen.Team.Team.Add("a");
            Assert.IsTrue(screen.TryContinue());
            Assert.AreEqual("Switch queue?", Text(screen, "SafeArea/SheetDim/Card/Title"));
            SheetButton("Primary", screen).onClick.Invoke();

            Assert.AreEqual(ArenaPage.Hidden, screen.Page);
            Assert.AreEqual("cup_test", session.ModeId);
            Assert.AreEqual(ArenaQueuePhase.Searching, session.Phase);
            CollectionAssert.AreEqual(new[] { "enqueue:casual", "cancel", "enqueue:cup_test" }, fake.Calls);
        }

        [Test]
        public void LeaveQueueCancelsAndClosesTheArena()
        {
            ArenaEntryScreen screen = QueuedScreen(out ArenaQueueSession session, out _, out _);
            screen.Present(true);

            SheetButton("Tertiary", screen).onClick.Invoke();

            Assert.AreEqual(ArenaQueuePhase.Cancelled, session.Phase);
            Assert.AreEqual(1, fake.Cancels);
            Assert.AreEqual(ArenaPage.Hidden, screen.Page);
            Assert.IsFalse(screen.gameObject.activeSelf);
        }

        [Test]
        public void SwitchingWaitsForTheOldCancelBeforeEnqueueing()
        {
            ArenaQueueSession session = NewSession();
            session.BeginSearch(PvpModeDefinition.DefaultCasual("pvp_casual"), new[] { "a" }, 120);
            fake.HeldCancel = new TaskCompletionSource<bool>();

            session.BeginSearch(CupMode(), new[] { "a" }, 120);

            CollectionAssert.AreEqual(new[] { "enqueue:casual", "cancel" }, fake.Calls,
                "the new enqueue must not race the server-side cancel");
            Assert.AreEqual(ArenaQueuePhase.Searching, session.Phase);
            fake.HeldCancel.TrySetResult(true);
        }

        [Test]
        public void QueueErrorsCoverTheCodesTheOldScreenLeftRaw()
        {
            Assert.AreEqual("Sign in before joining a ring.", ArenaQueueMessages.For("profile_required"));
            Assert.AreEqual("Ranked battles are not open yet.", ArenaQueueMessages.For("ranked_disabled"));
            Assert.AreEqual("That competition cannot be queued yet.", ArenaQueueMessages.For("queue_type_rejected"));
            Assert.AreEqual("The queue could not start.", ArenaQueueMessages.For(string.Empty));
        }

        [Test]
        public void OverlayPrefabCarriesMotionAndTheFrame()
        {
            ArenaEntryScreen prefab = UnityEditor.AssetDatabase.LoadAssetAtPath<ArenaEntryScreen>(ArenaEntryOverlayBuilder.PrefabPath);
            Assert.IsNotNull(prefab, "Arena entry overlay was not written.");
            Button[] buttons = prefab.GetComponentsInChildren<Button>(true);
            Assert.Greater(buttons.Length, 0);
            System.Type motion = null;
            var assemblies = System.AppDomain.CurrentDomain.GetAssemblies();
            for (int i = 0; i < assemblies.Length && motion == null; i++)
                motion = assemblies[i].GetType("UiSelectableMotion");
            Assert.IsNotNull(motion, "UiSelectableMotion is not loaded.");
            Assert.IsNotNull(buttons[0].GetComponent(motion), "buttons have no press motion");
            Assert.IsNotNull(prefab.transform.Find("SafeArea/ModePage/TopCenter"), "hero slot missing");
        }

        ArenaEntryScreen NewScreen()
        {
            var host = new GameObject("ArenaEntryTest", typeof(RectTransform));
            created.Add(host);
            ArenaEntryScreen screen = host.AddComponent<ArenaEntryScreen>();
            screen.BuildShell();
            return screen;
        }

        /// <summary>A screen with Casual and a test cup, and a Casual search already running.</summary>
        ArenaEntryScreen QueuedScreen(out ArenaQueueSession session, out ArenaModeChoice casual, out ArenaModeChoice cup)
        {
            ArenaEntryScreen screen = NewScreen();
            screen.Team.Read = _ => string.Empty;
            screen.Team.Write = (_, __) => { };
            PvpModeDefinition casualMode = PvpModeDefinition.DefaultCasual("pvp_casual");
            casual = new ArenaModeChoice { Id = "casual", Section = "Play now", Title = "Casual", Mode = casualMode, Settings = "No wager." };
            cup = new ArenaModeChoice { Id = "cup_test", Section = "Events", Title = "Test Cup", Mode = CupMode(), Settings = "No wager." };
            screen.SetChoicesForTests(new[] { casual, cup });
            screen.Team.Roster.Add(new PlayerRosterEntry
            {
                snapshot = new ChainlingSnapshot { backendChainlingId = "a", displayName = "A" },
            });
            screen.Hide();

            session = NewSession();
            session.BeginSearch(casualMode, new[] { "a" }, 120);
            return screen;
        }

        static PvpModeDefinition CupMode()
        {
            return new PvpModeDefinition
            {
                modeId = "cup_test",
                displayName = "Test Cup",
                kind = "cup",
                rulesetId = "pvp_casual",
            };
        }

        static Button SheetButton(string name, ArenaEntryScreen screen)
        {
            Transform button = screen.transform.Find("SafeArea/SheetDim/Card/Actions/" + name);
            Assert.IsNotNull(button, name);
            Assert.IsTrue(button.gameObject.activeSelf, name + " is hidden");
            return button.GetComponent<Button>();
        }

        static string Label(ArenaEntryScreen screen, string name)
        {
            return SheetButton(name, screen).GetComponentInChildren<TMPro.TMP_Text>(true).text;
        }

        static string Text(ArenaEntryScreen screen, string path)
        {
            Transform node = screen.transform.Find(path);
            Assert.IsNotNull(node, path);
            return node.GetComponent<TMPro.TMP_Text>().text;
        }

        ArenaQueueSession NewSession()
        {
            if (ArenaQueueSession.Instance != null)
                Object.DestroyImmediate(ArenaQueueSession.Instance.gameObject);
            var host = new GameObject("ArenaQueueSessionTest");
            created.Add(host);
            ArenaQueueSession session = host.AddComponent<ArenaQueueSession>();
            fake = new FakeMatchmaking();
            session.UseService(fake);
            return session;
        }

        void AssertAnchor(string path, Vector2 min, Vector2 max)
        {
            var rect = created[0].transform.Find(path) as RectTransform;
            Assert.IsNotNull(rect, path);
            Assert.AreEqual(min, rect.anchorMin);
            Assert.AreEqual(max, rect.anchorMax);
        }

        static bool SitsInSlot(Transform transform)
        {
            Transform cursor = transform;
            while (cursor != null)
            {
                string name = cursor.name;
                if (name == "TopLeft" || name == "TopRight" || name == "Actions" || name == "Chip")
                    return true;
                cursor = cursor.parent;
            }
            return false;
        }

        sealed class FakeMatchmaking : IMatchmakingService
        {
            public readonly List<string> Calls = new List<string>();
            public int Cancels;
            public TaskCompletionSource<bool> HeldCancel;
            readonly List<TaskCompletionSource<MatchmakingEnqueueResult>> pending =
                new List<TaskCompletionSource<MatchmakingEnqueueResult>>();

            public bool IsSearching { get; private set; }
            public string LastError { get; private set; }
            public event System.Action<MatchFoundPayload> OnMatchFound;

            public Task<MatchmakingEnqueueResult> EnqueueAsync(MatchQueueRequest request, CancellationToken cancellationToken)
            {
                Calls.Add("enqueue:" + request.ModeId);
                IsSearching = true;
                var search = new TaskCompletionSource<MatchmakingEnqueueResult>();
                pending.Add(search);
                cancellationToken.Register(() => search.TrySetCanceled());
                return search.Task;
            }

            public Task CancelAsync(CancellationToken cancellationToken)
            {
                Calls.Add("cancel");
                Cancels++;
                IsSearching = false;
                for (int i = 0; i < pending.Count; i++)
                    pending[i].TrySetCanceled();
                pending.Clear();
                return HeldCancel != null ? HeldCancel.Task : Task.CompletedTask;
            }
        }
    }
}
