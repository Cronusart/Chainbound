using System;
using System.Collections.Generic;
using System.Reflection;
using System.Text;
using Chainbound.Combat;
using SignalJam.UI.MenuNavigation;
using TMPro;
using UnityEditor;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.InputSystem.UI;
using UnityEngine.UI;

/// <summary>
/// Play Mode probe for the Chainling dossier pages (SUMMARY, MOVES, LEARN, STYLE). It opens ChainlingDetailView.prefab
/// on its own overlay canvas against the Chainlings test harness, so it runs in any scene and touches no assets or
/// scenes. Run each entry with:
///   unity command run_script --file AgentScripts/DossierPagesProbe.cs --entry DossierPagesProbe.&lt;Entry&gt; [--args '["value"]']
/// Open: "rosterIndex" opens the dossier on that harness Chainling (index face).
/// Page: Summary | Moves | Learnable | Style | Progression opens that page from the index.
/// Back: folds the open page back to the index.
/// Press: up | down | left | right | enter for one frame (keyboard; the host scene may also react to it).
/// Nav: up | down | left | right | submit | first drives dossier focus directly (no keyboard events).
/// State: the open page, the focused control, and the page's card and status texts.
/// Shot: writes a screenshot to Temp/dossier_shots. Close: removes everything Open created.
/// Capture: "rosterIndex:rare|first|none" opens the dossier as a capture reveal, as ChainlingCaptureDossierPresenter
/// does (the capture's own snapshot, unfiled, SetCapturePresentation, Show). "rare" has it caught with the rarest move it
/// could draw from its species pool (the first roster Chainling from rosterIndex on that has a Rare-or-better one),
/// "first" with its first equipped move, "none" with no move. Unlock: ends the name prompt (UnlockCaptureIndex).
/// Slam: "name:seconds:shotEvery[:shotFrom]" presses A on the selected index tab (SUMMARY after Unlock) and records what follows:
/// a timeline in Temp/dossier_shots/name.txt (page, rarity stamp, grade, pencil frame, stamp sound) and a screenshot
/// every shotEvery seconds from shotFrom on (0 for none).
/// BattleCapture: in Combat2_TestHarness, runs the real capture flow: it turns on the scene's (disabled)
/// CombatCapturePreviewHarness in memory, so the wild side passes and a practice capture locks without the hold
/// minigame, and queues the capture. Choose: "label" clicks the active button with that label (say, the name prompt's
/// NO). LogTab: whether the battle's LOG tab shows. Without an Open/Capture canvas, State, Slam and Focus act on the
/// capture flow's CapturedChainlingDossier.
/// Every run_script call compiles a fresh assembly, so nothing is kept in statics: each entry finds the probe's objects
/// by name. Check errors with `unity command console --level error`.
/// Play mode tints OffGrid.mat in memory; note its _Color before and set it back afterwards (do not save it).
/// </summary>
public static class DossierPagesProbe
{
    private const string PrefabPath = "Assets/Prefabs/UI/PlayerMenu/ChainlingDetailView.prefab";
    private const string RootName = "DossierProbe";
    private const string EventsName = "DossierProbeEvents";
    private static readonly string ShotDir = System.IO.Path.GetFullPath("Temp/dossier_shots");

    public static string Open(string rosterIndex)
    {
        if (!EditorApplication.isPlaying) return "not playing";
        Close();
        GameObject root = BuildRoot(out ChainlingsMenuTestHarness harness, out SpeciesDatabaseSO speciesDb, out MoveDatabaseSO moveDb,
            out CombatVisualDatabaseSO visualDb, out ChainlingVisualIdentityDatabaseSO identityDb);
        PlayerRosterSnapshot roster = harness.CachedRoster;
        int index = Mathf.Clamp(int.TryParse(rosterIndex, out int parsed) ? parsed : 0, 0, roster.Count - 1);

        GameObject dossier = UnityEngine.Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(PrefabPath), root.transform);
        var screen = dossier.GetComponent<ChainlingDetailScreen>();
        screen.SetDataSourceMode(ChainlingsDataSourceMode.Harness);
        screen.Configure(null, speciesDb, visualDb, identityDb, moveDb, BalanceConfigRuntime.Progression, harness, harness, harness, harness, harness);
        PlayerRosterEntry entry = roster.chainlings[index];
        screen.Open(entry, roster);
        screen.Show();
        return "opened " + entry.snapshot.displayName + " (" + entry.snapshot.speciesId + ", stars " + entry.snapshot.stars +
               ", cycle " + entry.snapshot.rebirthCount + ")";
    }

    public static string Capture(string spec)
    {
        if (!EditorApplication.isPlaying) return "not playing";
        Close();
        string[] parts = (spec ?? "").Split(':');
        string mode = parts.Length > 1 ? parts[1] : "rare";
        GameObject root = BuildRoot(out ChainlingsMenuTestHarness harness, out SpeciesDatabaseSO speciesDb, out MoveDatabaseSO moveDb,
            out CombatVisualDatabaseSO visualDb, out ChainlingVisualIdentityDatabaseSO identityDb);
        PlayerRosterSnapshot roster = harness.CachedRoster;
        int index = Mathf.Clamp(int.TryParse(parts[0], out int parsed) ? parsed : 0, 0, roster.Count - 1);

        ChainlingSnapshot wild = roster.chainlings[index].snapshot;
        string moveId = "";
        if (mode == "first")
        {
            moveId = wild.moveIds != null ? wild.moveIds.Find(id => !string.IsNullOrWhiteSpace(id)) ?? "" : "";
        }
        else if (mode == "rare")
        {
            MoveDefinitionSO best = null;
            for (int i = index; i < roster.Count && best == null; i++)
            {
                ChainlingSnapshot candidate = roster.chainlings[i]?.snapshot;
                SpeciesDefinitionSO pool = candidate != null ? speciesDb.GetById(candidate.speciesId) : null;
                if (pool?.progressionMovePool == null)
                    continue;
                int starIndex = ProgressionKnownMoveRoll.ResolveStarIndex(candidate.stars);
                foreach (SpeciesProgressionMoveEntry e in pool.progressionMovePool)
                {
                    if (e?.move == null || e.move.rarity < RarityTier.Rare || !MoveAvailability.IsPlayerObtainable(e.move) || e.weight <= 0 ||
                        e.minStar > starIndex || (e.maxStar > 0 && e.maxStar < starIndex))
                        continue;
                    if (best == null || e.move.rarity > best.rarity)
                    {
                        best = e.move;
                        wild = candidate;
                    }
                }
            }

            moveId = best != null ? best.moveId : "";
        }

        wild.knownMoveId = moveId;
        ChainlingSnapshot captured = JsonUtility.FromJson<ChainlingSnapshot>(JsonUtility.ToJson(wild));
        CaptureDossierLoadout.ApplyOwnedMove(captured, wild, moveDb);
        captured.backendChainlingId = "";

        // As ChainlingCaptureDossierPresenter does it, minus the name prompt (see Unlock).
        GameObject dossier = UnityEngine.Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(PrefabPath), root.transform, false);
        dossier.SetActive(false);
        var screen = dossier.GetComponent<ChainlingDetailScreen>();
        screen.SetDataSourceMode(ChainlingsDataSourceMode.Harness);
        screen.Configure(null, speciesDb, visualDb, identityDb, moveDb, BalanceConfigRuntime.Progression, harness, harness, harness, harness, harness);
        screen.Open(new PlayerRosterEntry { snapshot = captured, partySlot = -1 }, roster);
        screen.SetCapturePresentation(null);
        screen.Show();
        MoveDefinitionSO move = moveId.Length > 0 ? moveDb.GetById(moveId) : null;
        return "capture reveal: " + captured.displayName + " (" + captured.speciesId + ", stars " + captured.stars + ") caught with " +
               (move != null ? move.moveId + " [" + move.rarity + "]" : "no move") + "; IVs " +
               (captured.ivs != null ? string.Join(",", captured.ivs) : "-");
    }

    public static string Unlock()
    {
        ChainlingDetailScreen screen = FindScreen();
        if (screen == null) return "not open";
        screen.UnlockCaptureIndex();
        return "unlocked";
    }

    public static string Slam(string spec)
    {
        ChainlingDetailScreen screen = FindScreen();
        if (screen == null) return "not open";
        string[] parts = (spec ?? "").Split(':');
        string name = parts[0].Length > 0 ? parts[0] : "slam";
        float seconds = parts.Length > 1 ? float.Parse(parts[1], System.Globalization.CultureInfo.InvariantCulture) : 2.5f;
        float shotEvery = parts.Length > 2 ? float.Parse(parts[2], System.Globalization.CultureInfo.InvariantCulture) : 0.1f;
        float shotFrom = parts.Length > 3 ? float.Parse(parts[3], System.Globalization.CultureInfo.InvariantCulture) : 0f;
        System.IO.Directory.CreateDirectory(ShotDir);

        var so = new SerializedObject(screen.GetComponentInChildren<ChainlingOverviewPanel>(true));
        RectTransform grade = ((TMP_Text)so.FindProperty("overallGradeLabel").objectReferenceValue).rectTransform;
        var circle = (DossierPencilMark)so.FindProperty("overallGradeCircle").objectReferenceValue;
        Image circleImage = circle != null ? circle.GetComponent<Image>() : null;
        var stamp = (DossierStamp)so.FindProperty("captureRarityStamp").objectReferenceValue;
        RectTransform stampRect = stamp != null ? (RectTransform)stamp.transform : null;
        var clips = new HashSet<AudioClip>();
        UnityEngine.Object sound = new SerializedObject(screen).FindProperty("captureStampSound").objectReferenceValue;
        if (sound is SoundEventSO soundEvent && soundEvent.Clips != null)
            foreach (AudioClip clip in soundEvent.Clips)
                if (clip != null) clips.Add(clip);
        MonoBehaviour cached = null;
        IPlayerMenuSfxPlayer menuSfx = PlayerMenuSfxResolver.Resolve(null, ref cached);

        var log = new StringBuilder();
        GameObject selected = EventSystem.current != null ? EventSystem.current.currentSelectedGameObject : null;
        log.Append("press A on ").Append(selected != null ? PathOf(selected.transform) : "-").Append('\n');
        log.Append("stamp sound ").Append(sound != null ? sound.name : "-").Append(" clips ").Append(clips.Count)
           .Append(", menu sfx player ").Append(menuSfx is MonoBehaviour player ? player.name : "none").Append('\n');
        var moveName = (TMP_Text)so.FindProperty("captureMoveName").objectReferenceValue;
        log.Append("move at capture ").Append(moveName != null ? moveName.text : "-")
           .Append(", rarity stamp ").Append(stamp != null && stamp.gameObject.activeSelf ? stamp.Label.text : "(none)")
           .Append(", grade ").Append(grade.GetComponent<TMP_Text>().text).Append('\n');

        Type type = typeof(ChainlingDetailScreen);
        FieldInfo panelField = type.GetField("currentPanel", BindingFlags.Instance | BindingFlags.NonPublic);
        FieldInfo openField = type.GetField("indexPageOpen", BindingFlags.Instance | BindingFlags.NonPublic);
        FieldInfo turningField = type.GetField("pageTurnInProgress", BindingFlags.Instance | BindingFlags.NonPublic);
        string path = System.IO.Path.Combine(ShotDir, name + ".txt");
        float start = Time.unscaledTime;
        float nextShot = shotFrom;
        int shots = 0;
        string last = null;
        var sounding = new HashSet<AudioSource>();
        EditorApplication.CallbackFunction tick = null;
        tick = () =>
        {
            bool done = !EditorApplication.isPlaying || screen == null;
            float t = Time.unscaledTime - start;
            if (!done)
            {
                foreach (AudioSource source in UnityEngine.Object.FindObjectsByType<AudioSource>(FindObjectsSortMode.None))
                {
                    bool stampPlaying = source.isPlaying && source.clip != null && clips.Contains(source.clip);
                    if (stampPlaying && sounding.Add(source))
                        log.Append(t.ToString("0.000")).Append("  SOUND ").Append(source.clip.name).Append('\n');
                    else if (!stampPlaying)
                        sounding.Remove(source);
                }

                string state = "page=" + panelField.GetValue(screen) + ((bool)openField.GetValue(screen) ? " open" : " index") +
                               ((bool)turningField.GetValue(screen) ? " turning" : "") +
                               " | stamp x" + (stampRect != null ? stampRect.localScale.x.ToString("0.00") : "-") + " a" + Alpha(stampRect) +
                               " | grade x" + grade.localScale.x.ToString("0.00") + " a" + Alpha(grade) +
                               " | circle " + (circleImage == null ? "-" : circleImage.enabled ? circleImage.sprite.name.Replace("dossier_pencil_circle_", "") : "hidden");
                if (state != last)
                {
                    log.Append(t.ToString("0.000")).Append("  ").Append(state).Append('\n');
                    last = state;
                }

                if (shotEvery > 0f && t >= nextShot)
                {
                    ScreenCapture.CaptureScreenshot(System.IO.Path.Combine(ShotDir, name + "_" + shots.ToString("00") + ".png"));
                    log.Append(t.ToString("0.000")).Append("  shot ").Append(shots).Append('\n');
                    shots++;
                    nextShot += shotEvery;
                }
            }

            if (done || t >= seconds)
            {
                EditorApplication.update -= tick;
                System.IO.File.WriteAllText(path, log.ToString());
            }
        };
        EditorApplication.update += tick;
        if (selected != null)
            ExecuteEvents.Execute(selected, new BaseEventData(EventSystem.current), ExecuteEvents.submitHandler);
        return "recording " + seconds + "s to " + path;
    }

    public static string BattleCapture()
    {
        if (!EditorApplication.isPlaying) return "not playing";
        var preview = UnityEngine.Object.FindFirstObjectByType<CombatCapturePreviewHarness>(FindObjectsInactive.Include);
        var controller = UnityEngine.Object.FindAnyObjectByType<CombatBattleController>();
        if (preview == null || controller == null)
            return "preview harness=" + (preview != null) + " controller=" + (controller != null);
        if (!controller.BattleStarted || controller.State == null)
            return "battle not started";

        preview.enabled = true;
        string queued = "waiting for the next player turn";
        if (controller.IsWaitingForPlayerActions)
        {
            // End the action menu's turn the way confirming it does (CombatActionSelectorBridge.CancelSelectionSession,
            // then submit), so the battle HUD is in its turn-resolution state while the capture plays. Submitting
            // behind the menu's back leaves it waiting, which keeps the LOG tab up over the capture.
            var bridge = UnityEngine.Object.FindAnyObjectByType<CombatActionSelectorBridge>();
            bridge?.GetType().GetMethod("CancelSelectionSession", BindingFlags.Instance | BindingFlags.NonPublic)
                ?.Invoke(bridge, new object[] { true });
            List<CombatAction> actions = CombatCapturePreviewActions.BuildPlayerCaptureTurn(controller.State);
            controller.SubmitPlayerActions(actions);
            queued = "queued " + actions.Count + " actions" + (bridge != null ? " (menu turn ended)" : " (no action menu)");
        }

        var wild = new StringBuilder();
        TeamState team = controller.State.team1;
        for (int slot = 0; team != null && team.activeIndices != null && slot < team.activeIndices.Count; slot++)
        {
            ChainlingInstance target = team.GetActiveInSlot(slot);
            if (target != null && target.isAlive)
                wild.Append(target.displayName).Append(" (").Append(target.speciesId).Append(") ");
        }

        return "capture preview on; " + queued + "; wild: " + wild;
    }

    /// <summary>LogTab: whether the battle's LOG tab is showing, and whether a capture dossier is open.</summary>
    public static string LogTab()
    {
        if (!EditorApplication.isPlaying) return "not playing";
        var panel = UnityEngine.Object.FindAnyObjectByType<CombatBattleLogPanelUGUI>(FindObjectsInactive.Include);
        var toggle = panel != null
            ? typeof(CombatBattleLogPanelUGUI).GetField("_toggle", BindingFlags.Instance | BindingFlags.NonPublic)?.GetValue(panel) as GameObject
            : null;
        return "LOG tab " + (toggle == null ? "missing" : toggle.activeInHierarchy ? "SHOWN" : "hidden") +
               ", dossier " + (FindScreen() != null ? "open" : "closed");
    }

    public static string Choose(string label)
    {
        if (!EditorApplication.isPlaying) return "not playing";
        var shown = new List<string>();
        foreach (Button button in UnityEngine.Object.FindObjectsByType<Button>(FindObjectsInactive.Exclude, FindObjectsSortMode.None))
        {
            if (!button.isActiveAndEnabled || !button.interactable)
                continue;
            TMP_Text text = button.GetComponentInChildren<TMP_Text>(false);
            string caption = text != null ? text.text.Trim() : "";
            if (caption.Length > 0)
                shown.Add(caption);
            if (string.Equals(caption, label, StringComparison.OrdinalIgnoreCase))
            {
                button.onClick.Invoke();
                return "clicked " + PathOf(button.transform);
            }
        }

        return "no button '" + label + "'; active: " + string.Join(" | ", shown);
    }

    /// <summary>Focus: "seconds" logs every change of the selected UI object to Temp/dossier_shots/focus.txt.</summary>
    public static string Focus(string seconds)
    {
        float span = float.Parse(string.IsNullOrEmpty(seconds) ? "5" : seconds, System.Globalization.CultureInfo.InvariantCulture);
        System.IO.Directory.CreateDirectory(ShotDir);
        string path = System.IO.Path.Combine(ShotDir, "focus.txt");
        var log = new StringBuilder();
        float start = Time.unscaledTime;
        GameObject last = null;
        bool first = true;
        EditorApplication.CallbackFunction tick = null;
        tick = () =>
        {
            float t = Time.unscaledTime - start;
            if (EditorApplication.isPlaying)
            {
                GameObject selected = EventSystem.current != null ? EventSystem.current.currentSelectedGameObject : null;
                if (first || selected != last)
                {
                    log.Append(t.ToString("0.000")).Append("  ").Append(selected != null ? PathOf(selected.transform) : "-").Append('\n');
                    last = selected;
                    first = false;
                }
            }

            if (!EditorApplication.isPlaying || t >= span)
            {
                EditorApplication.update -= tick;
                System.IO.File.WriteAllText(path, log.ToString());
            }
        };
        EditorApplication.update += tick;
        return "watching focus for " + span + "s";
    }

    private static string Alpha(RectTransform mark)
    {
        CanvasGroup group = mark != null ? mark.GetComponent<CanvasGroup>() : null;
        return group != null ? group.alpha.ToString("0.00") : "1";
    }

    private static GameObject BuildRoot(out ChainlingsMenuTestHarness harness, out SpeciesDatabaseSO speciesDb, out MoveDatabaseSO moveDb,
        out CombatVisualDatabaseSO visualDb, out ChainlingVisualIdentityDatabaseSO identityDb)
    {
        var root = new GameObject(RootName, typeof(RectTransform), typeof(Canvas), typeof(CanvasScaler), typeof(GraphicRaycaster));
        var canvas = root.GetComponent<Canvas>();
        canvas.renderMode = RenderMode.ScreenSpaceOverlay;
        canvas.sortingOrder = 5000;
        var scaler = root.GetComponent<CanvasScaler>();
        scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
        scaler.referenceResolution = new Vector2(2670f, 1200f);
        scaler.matchWidthOrHeight = 0.5f;
        if (EventSystem.current == null)
            new GameObject(EventsName, typeof(EventSystem), typeof(InputSystemUIInputModule));

        speciesDb = Load<SpeciesDatabaseSO>("t:SpeciesDatabaseSO");
        moveDb = Load<MoveDatabaseSO>("t:MoveDatabaseSO");
        visualDb = Load<CombatVisualDatabaseSO>("t:CombatVisualDatabaseSO");
        identityDb = Load<ChainlingVisualIdentityDatabaseSO>("t:ChainlingVisualIdentityDatabaseSO");
        harness = root.AddComponent<ChainlingsMenuTestHarness>();
        harness.Configure(speciesDb, visualDb, identityDb, moveDb, BalanceConfigRuntime.Progression);
        harness.ApplyGenerationSettings(1337, 8, 3, 24, false, true, true, true);
        harness.RegenerateTestRoster();
        return root;
    }

    public static string Page(string name)
    {
        ChainlingDetailScreen screen = FindScreen();
        if (screen == null) return "not open";
        Type panelType = typeof(ChainlingDetailScreen).GetNestedType("DetailPanel", BindingFlags.NonPublic);
        object panel = Enum.Parse(panelType, name, true);
        typeof(ChainlingDetailScreen).GetMethod("OpenIndexPage", BindingFlags.Instance | BindingFlags.NonPublic).Invoke(screen, new[] { panel });
        return "opening " + panel;
    }

    public static string Back()
    {
        ChainlingDetailScreen screen = FindScreen();
        if (screen == null) return "not open";
        typeof(ChainlingDetailScreen).GetMethod("ReturnToIndex", BindingFlags.Instance | BindingFlags.NonPublic).Invoke(screen, null);
        return "back to index";
    }

    public static string Press(string what)
    {
        if (!EditorApplication.isPlaying) return "not playing";
        Key key;
        switch (what)
        {
            case "up": key = Key.UpArrow; break;
            case "down": key = Key.DownArrow; break;
            case "left": key = Key.LeftArrow; break;
            case "right": key = Key.RightArrow; break;
            case "enter": key = Key.Enter; break;
            default: return "unknown key " + what;
        }

        if (Keyboard.current == null) return "no keyboard";
        int frames = 0;
        EditorApplication.CallbackFunction step = null;
        step = () =>
        {
            if (!EditorApplication.isPlaying || Keyboard.current == null)
            {
                EditorApplication.update -= step;
                return;
            }

            InputSystem.QueueStateEvent(Keyboard.current, frames == 0 ? new KeyboardState(key) : new KeyboardState());
            if (++frames > 1)
                EditorApplication.update -= step;
        };
        EditorApplication.update += step;
        return "pressing " + key;
    }

    /// <summary>
    /// Moves dossier focus the way the UI input module does, without keyboard events another scene could catch:
    /// up | down follow the explicit links; left | right send a move event (the page-turn relay); submit presses.
    /// "first" selects the open page's first control.
    /// </summary>
    public static string Nav(string what)
    {
        ChainlingDetailScreen screen = FindScreen();
        if (screen == null || EventSystem.current == null) return "not open";
        if (what == "first")
        {
            typeof(ChainlingDetailScreen).GetMethod("SelectFirstPageControl", BindingFlags.Instance | BindingFlags.NonPublic).Invoke(screen, null);
            return "focus " + PathOf(EventSystem.current.currentSelectedGameObject != null ? EventSystem.current.currentSelectedGameObject.transform : null);
        }

        GameObject current = EventSystem.current.currentSelectedGameObject;
        Selectable selectable = current != null ? current.GetComponent<Selectable>() : null;
        if (selectable == null) return "nothing focused";
        switch (what)
        {
            case "up":
            case "down":
                Selectable next = what == "up" ? selectable.FindSelectableOnUp() : selectable.FindSelectableOnDown();
                if (next == null) return "no " + what + " link";
                EventSystem.current.SetSelectedGameObject(next.gameObject);
                return "focus " + PathOf(next.transform);
            case "left":
            case "right":
                var move = new AxisEventData(EventSystem.current) { moveDir = what == "left" ? MoveDirection.Left : MoveDirection.Right };
                ExecuteEvents.Execute(current, move, ExecuteEvents.moveHandler);
                return "moved " + what;
            case "submit":
                ExecuteEvents.Execute(current, new BaseEventData(EventSystem.current), ExecuteEvents.submitHandler);
                return "submitted " + current.name;
            default:
                return "unknown " + what;
        }
    }

    public static string State()
    {
        ChainlingDetailScreen screen = FindScreen();
        if (screen == null) return "not open";
        var sb = new StringBuilder();
        Type type = typeof(ChainlingDetailScreen);
        object panel = type.GetField("currentPanel", BindingFlags.Instance | BindingFlags.NonPublic).GetValue(screen);
        object open = type.GetField("indexPageOpen", BindingFlags.Instance | BindingFlags.NonPublic).GetValue(screen);
        object turning = type.GetField("pageTurnInProgress", BindingFlags.Instance | BindingFlags.NonPublic).GetValue(screen);
        sb.Append("page=").Append(panel).Append(" open=").Append(open).Append(" turning=").Append(turning).Append('\n');
        GameObject selected = EventSystem.current != null ? EventSystem.current.currentSelectedGameObject : null;
        sb.Append("focus=").Append(selected != null ? PathOf(selected.transform) : "-").Append('\n');
        string sheet = panel.ToString() == "Learnable" ? "LearnablePage" : panel.ToString() == "Progression" ? "GrowthPage" : panel + "Page";
        Transform page = screen.transform.Find("DossierPageStack/" + sheet);
        if (page == null)
            return sb.ToString();

        string[] labels = { "MoveCard/Name", "MoveCard/Meta", "MoveCard/Footer", "Status", "FileStamp/Text", "Caption", "PlacementStamp/Text", "NameBlock/Name" };
        foreach (string name in labels)
        {
            TMP_Text label = FindLabel(page, name);
            if (label != null && label.gameObject.activeInHierarchy)
                sb.Append(name).Append(": ").Append(label.text.Replace("\n", " | ")).Append('\n');
        }

        DossierPortrait portrait = page.GetComponentInChildren<DossierPortrait>(false);
        if (portrait != null)
        {
            Sprite frame = portrait.GetComponent<Image>().sprite;
            sb.Append("portrait frame=").Append(frame != null ? frame.name : "-").Append('\n');
        }

        ScrollRect scroll = page.Find("Content")?.GetComponent<ScrollRect>();
        if (scroll != null)
            sb.Append("scroll=").Append(scroll.verticalNormalizedPosition.ToString("0.00"));
        return sb.ToString();
    }

    public static string Shot(string name)
    {
        System.IO.Directory.CreateDirectory(ShotDir);
        string path = System.IO.Path.Combine(ShotDir, name + ".png");
        ScreenCapture.CaptureScreenshot(path);
        return path;
    }

    public static string Close()
    {
        GameObject root = GameObject.Find(RootName);
        GameObject events = GameObject.Find(EventsName);
        if (root != null)
            UnityEngine.Object.Destroy(root);
        if (events != null)
            UnityEngine.Object.Destroy(events);
        return "closed";
    }

    private static ChainlingDetailScreen FindScreen()
    {
        GameObject root = GameObject.Find(RootName);
        if (root != null)
            return root.GetComponentInChildren<ChainlingDetailScreen>(true);

        // The battle capture flow's own dossier (ChainlingCaptureDossierPresenter names it).
        foreach (ChainlingDetailScreen screen in UnityEngine.Object.FindObjectsByType<ChainlingDetailScreen>(FindObjectsInactive.Exclude, FindObjectsSortMode.None))
        {
            if (screen.gameObject.name == "CapturedChainlingDossier")
                return screen;
        }

        return null;
    }

    private static TMP_Text FindLabel(Transform page, string path)
    {
        foreach (TMP_Text label in page.GetComponentsInChildren<TMP_Text>(true))
        {
            if (PathOf(label.transform).EndsWith(path, StringComparison.Ordinal))
                return label;
        }

        return null;
    }

    private static string PathOf(Transform t)
    {
        var parts = new List<string>();
        if (t == null)
            return "-";
        for (Transform it = t; it != null && it.name != RootName; it = it.parent)
            parts.Insert(0, it.name);
        return string.Join("/", parts);
    }

    private static T Load<T>(string filter) where T : UnityEngine.Object
    {
        foreach (string guid in AssetDatabase.FindAssets(filter))
        {
            var asset = AssetDatabase.LoadAssetAtPath<T>(AssetDatabase.GUIDToAssetPath(guid));
            if (asset != null)
                return asset;
        }

        return null;
    }
}
