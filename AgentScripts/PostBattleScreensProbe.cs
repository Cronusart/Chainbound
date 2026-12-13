using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using System.Text;
using Chainbound.Combat;
using UnityEditor;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.UI;
using TMPro;

/// <summary>
/// Play Mode probe for the post-battle screens in Combat2_TestHarness. Nothing here touches assets or scenes.
/// Run each entry with: unity command run_script --file AgentScripts/PostBattleScreensProbe.cs --entry PostBattleScreensProbe.<Entry> [--args '["value"]']
/// Win: drops the foes to 1 HP and auto-runs turns so the scene's battle ends in a victory.
/// State: reports the visible page, focus, log reading mode, scroll position and the rewards texts.
/// Press: confirm | cancel (mobile A/B latches) or a keyboard key for one frame (up, down, enter, esc, pagedown; prefix hold for 40 frames).
/// Shot: writes a composited screenshot (overlay canvases included) to Temp/post_battle_shots at end of frame.
/// Burst: writes a run of screenshots ("name:count:seconds") to catch animation frames, such as the banner glint sweep.
/// Mats: injects a material drop receipt ("gas:raw:2,mined:pristine:1|1" = materials|picks) into the open rewards page.
/// Ram: gives the open rewards page a settled RAM receipt ("12", or "25/5" for requested/applied).
/// Rebind: re-binds the open rewards page as victory | capture | defeat | draw.
/// StarUp: before the rewards page opens, gives the prepared rewards star-ups (mixed | mastery); StarUpState reports the panel.
/// Play mode tints OffGrid.mat in memory; note its _Color before and set it back afterwards (do not save it).
/// </summary>
public static class PostBattleScreensProbe
{
    private const string ShotDir = "Temp/post_battle_shots";

    public static string Win()
    {
        if (!EditorApplication.isPlaying) return "not playing";
        var controller = UnityEngine.Object.FindAnyObjectByType<CombatBattleController>();
        if (controller == null || !controller.BattleStarted || controller.State == null) return "no running battle";
        foreach (ChainlingInstance c in controller.State.team1.chainlings)
            if (c != null && c.currentHP > 0) c.currentHP = 1;
        foreach (ChainlingInstance c in controller.State.team0.chainlings)
            if (c != null && c.currentHP > 0) c.currentHP = c.EffectiveMaxHP;

        AutoAdvanceNarration();
        if (controller.IsWaitingForPlayerActions)
        {
            ICombatAI ai = GetField<ICombatAI>(controller, "_cpuAI");
            controller.SubmitPlayerActions(ai.GenerateActions(controller.State, 0, controller.Rng));
        }
        controller.SetUsePlayerInput(false);
        SetField(controller, "autoRunTurns", true);
        EditorApplication.CallbackFunction kick = null;
        kick = () =>
        {
            if (!EditorApplication.isPlaying || controller == null || controller.State == null || !controller.State.isActive)
            {
                EditorApplication.update -= kick;
                return;
            }
            foreach (ChainlingInstance c in controller.State.team1.chainlings)
                if (c != null && c.currentHP > 1) c.currentHP = 1;
            var presenter = UnityEngine.Object.FindAnyObjectByType<Combat2BattlefieldPresenter>();
            if (!controller.IsWaitingForPlayerActions && GetField<Coroutine>(controller, "_battleCoroutine") == null &&
                (presenter == null || presenter.IsEventQueueIdle))
                controller.ExecuteNextTurn();
        };
        EditorApplication.update += kick;
        return "driving to victory; team1=" + string.Join(",", controller.State.team1.chainlings.Where(c => c != null).Select(c => c.speciesId + ":" + c.currentHP));
    }

    public static string AutoAdvanceNarration()
    {
        Type type = FindType("Chainbound.Combat.CombatNarrationBoxController");
        FieldInfo flag = type?.GetField("_advanceRequested", BindingFlags.NonPublic | BindingFlags.Instance);
        if (flag == null) return "narration controller not found";
        if (AppDomain.CurrentDomain.GetData("PostBattleScreensProbe.Narration") != null) return "already";
        EditorApplication.CallbackFunction press = null;
        press = () =>
        {
            if (!EditorApplication.isPlaying)
            {
                EditorApplication.update -= press;
                AppDomain.CurrentDomain.SetData("PostBattleScreensProbe.Narration", null);
                return;
            }
            var report = UnityEngine.Object.FindAnyObjectByType<CombatPostBattleReportController>(FindObjectsInactive.Include);
            if (report != null && !report.IsPresentationComplete) return;
            foreach (UnityEngine.Object box in UnityEngine.Object.FindObjectsByType(type))
                flag.SetValue(box, true);
        };
        EditorApplication.update += press;
        AppDomain.CurrentDomain.SetData("PostBattleScreensProbe.Narration", "on");
        return "auto-advancing narration";
    }

    public static string State()
    {
        if (!EditorApplication.isPlaying) return "not playing";
        var report = UnityEngine.Object.FindAnyObjectByType<CombatPostBattleReportController>(FindObjectsInactive.Include);
        var controller = UnityEngine.Object.FindAnyObjectByType<CombatBattleController>();
        var sb = new StringBuilder();
        if (controller != null)
            sb.Append("battle active=").Append(controller.State != null && controller.State.isActive)
              .Append(" turn=").Append(GetField<int>(controller, "_turnCount")).Append(' ');
        if (report == null) return sb.Append("no report controller").ToString();
        sb.Append("complete=").Append(report.IsPresentationComplete);
        foreach (string page in new[] { "_bannerSurface", "_reportSurface", "_rewardsSurface" })
        {
            var go = GetField<GameObject>(report, page);
            sb.Append(' ').Append(page.TrimStart('_')).Append('=').Append(go != null && go.activeInHierarchy);
        }
        sb.Append(" showingLog=").Append(GetField<bool>(report, "_showingLog"));
        FieldInfo reading = report.GetType().GetField("_readingLog", BindingFlags.NonPublic | BindingFlags.Instance);
        if (reading != null) sb.Append(" reading=").Append(reading.GetValue(report));
        var es = EventSystem.current;
        sb.Append(" focus=").Append(es != null && es.currentSelectedGameObject != null ? es.currentSelectedGameObject.name : "none");
        var scroll = GetField<ScrollRect>(report, "_scroll");
        if (scroll != null && scroll.content != null && scroll.viewport != null)
            sb.AppendFormat(" scroll={0:0.000} content={1:0}px view={2:0}px", scroll.verticalNormalizedPosition, scroll.content.rect.height, scroll.viewport.rect.height);
        var body = GetField<TextMeshProUGUI>(report, "_rewardsBody");
        if (body != null && body.gameObject.activeInHierarchy) sb.Append(" | body=\"").Append(body.text.Replace("\n", "\\n")).Append('"');
        var ram = GetField<TextMeshProUGUI>(report, "_ramLabel");
        if (ram != null && ram.gameObject.activeInHierarchy) sb.Append(" | ram=\"").Append(ram.text.Replace("\n", "\\n")).Append('"');
        var loot = GetField<TextMeshProUGUI>(report, "_lootLabel");
        if (loot != null && loot.gameObject.activeInHierarchy) sb.Append(" | loot=\"").Append(loot.text.Replace("\n", "\\n")).Append('"');
        return sb.ToString();
    }

    public static string Press(string what)
    {
        if (!EditorApplication.isPlaying) return "not playing";
        var report = UnityEngine.Object.FindAnyObjectByType<CombatPostBattleReportController>(FindObjectsInactive.Include);
        if (what == "confirm" || what == "cancel")
        {
            if (report == null) return "no report";
            SetField(report, what == "confirm" ? "_latchedConfirm" : "_latchedCancel", true);
            return "latched " + what;
        }

        if (!Enum.TryParse(MapKey(what), true, out Key key)) return "unknown key " + what;
        var keyboard = Keyboard.current;
        if (keyboard == null) return "no keyboard";
        int frames = 0;
        int hold = what.StartsWith("hold") ? 40 : 1;
        EditorApplication.CallbackFunction step = null;
        step = () =>
        {
            if (!EditorApplication.isPlaying || Keyboard.current == null)
            {
                EditorApplication.update -= step;
                return;
            }
            if (frames < hold)
                InputSystem.QueueStateEvent(Keyboard.current, new KeyboardState(key));
            else
            {
                InputSystem.QueueStateEvent(Keyboard.current, new KeyboardState());
                EditorApplication.update -= step;
            }
            frames++;
        };
        EditorApplication.update += step;
        return "pressing " + key;
    }

    private static string MapKey(string what)
    {
        string k = what.StartsWith("hold") ? what.Substring(4) : what;
        switch (k)
        {
            case "up": return "UpArrow";
            case "down": return "DownArrow";
            case "left": return "LeftArrow";
            case "right": return "RightArrow";
            case "pagedown": return "PageDown";
            case "pageup": return "PageUp";
            case "enter": return "Enter";
            case "esc": return "Escape";
            default: return k;
        }
    }

    public static string Shot(string name)
    {
        System.IO.Directory.CreateDirectory(ShotDir);
        string path = System.IO.Path.Combine(ShotDir, name + ".png");
        ScreenCapture.CaptureScreenshot(path);
        return path;
    }

    /// <summary>Writes count screenshots seconds apart ("name:count:seconds"), e.g. to catch the banner glint mid-sweep.</summary>
    public static string Burst(string spec)
    {
        string[] parts = spec.Split(':');
        string name = parts[0];
        int count = parts.Length > 1 ? int.Parse(parts[1]) : 10;
        double interval = parts.Length > 2 ? double.Parse(parts[2], System.Globalization.CultureInfo.InvariantCulture) : 0.1;
        System.IO.Directory.CreateDirectory(ShotDir);
        int taken = 0;
        double next = EditorApplication.timeSinceStartup;
        EditorApplication.CallbackFunction tick = null;
        tick = () =>
        {
            if (!EditorApplication.isPlaying || taken >= count)
            {
                EditorApplication.update -= tick;
                return;
            }
            if (EditorApplication.timeSinceStartup < next) return;
            ScreenCapture.CaptureScreenshot(System.IO.Path.Combine(ShotDir, name + "_" + taken.ToString("00") + ".png"));
            taken++;
            next += interval;
        };
        EditorApplication.update += tick;
        return "capturing " + count + " shots every " + interval + "s";
    }

    public static string Mats(string spec)
    {
        // spec: "gas:raw:2,gas:refined:1,staked:pristine:1|picks" ; injects a drop receipt into the open rewards page.
        var report = UnityEngine.Object.FindAnyObjectByType<CombatPostBattleReportController>(FindObjectsInactive.Include);
        if (report == null) return "no report";
        string[] parts = spec.Split('|');
        var mats = new List<EquipmentMaterial>();
        foreach (string entry in parts[0].Split(new[] { ',' }, StringSplitOptions.RemoveEmptyEntries))
        {
            string[] f = entry.Split(':');
            mats.Add(new EquipmentMaterial { affinity = f[0], grade = f[1], quantity = f.Length > 2 ? int.Parse(f[2]) : 1 });
        }
        var receipt = new EquipmentDropReceipt { materials = mats.ToArray(), picks = parts.Length > 1 ? int.Parse(parts[1]) : 0, eligible_defeats = 2 };
        MethodInfo apply = report.GetType().GetMethod("ApplyMaterialReceipt", BindingFlags.NonPublic | BindingFlags.Instance);
        if (apply == null) return "ApplyMaterialReceipt not found";
        object result = report.GetType().GetField("_result", BindingFlags.NonPublic | BindingFlags.Instance).GetValue(report);
        apply.Invoke(report, new object[] { result, receipt });
        return "applied " + mats.Count + " materials";
    }

    /// <summary>Gives the open rewards page a settled RAM receipt of the given amount ("12" or "25/5" for requested/applied).</summary>
    public static string Ram(string spec)
    {
        var report = UnityEngine.Object.FindAnyObjectByType<CombatPostBattleReportController>(FindObjectsInactive.Include);
        if (report == null) return "no report";
        var result = GetField<BattleResult>(report, "_result");
        string[] parts = spec.Split('/');
        long requested = long.Parse(parts[0]);
        long applied = parts.Length > 1 ? long.Parse(parts[1]) : requested;
        result.authoritativeRamSettlement = new Chainbound.Combat.Core.BattleRewardSettlement
        {
            Status = applied > 0 ? Chainbound.Combat.Core.BattleRewardStatus.Settled : Chainbound.Combat.Core.BattleRewardStatus.Zero,
            RequestedRam = requested,
            AppliedRam = applied,
            DailyEarned = applied,
            DailyCap = 100,
        };
        report.GetType().GetMethod("BindRamTicker", BindingFlags.NonPublic | BindingFlags.Instance).Invoke(report, new object[] { false });
        return "ram " + spec;
    }

    /// <summary>
    /// Gives the prepared rewards star-ups before the rewards page opens (run it on the banner or report page).
    /// mixed: the first Chainling goes 1 to 3 stars (star 2 learns a pool move, star 3 misses) and the second 4 to 5
    /// stars with an unconfirmed roll. mastery: the first completes a Mastery cycle and learns a repeat; the second,
    /// at Max Cycle, reaches five stars and misses.
    /// </summary>
    public static string StarUp(string scenario)
    {
        var report = UnityEngine.Object.FindAnyObjectByType<CombatPostBattleReportController>(FindObjectsInactive.Include);
        if (report == null) return "no report";
        var summary = GetField<BattleRewardSummary>(report, "_rewardSummary");
        if (summary?.chainlingRewards == null || summary.chainlingRewards.Count == 0) return "no prepared rewards";
        var battle = UnityEngine.Object.FindAnyObjectByType<CombatBattleController>();
        SpeciesDatabaseSO speciesDb = battle != null ? battle.SpeciesDatabase : null;
        ProgressionConfigSO config = BalanceConfigRuntime.Progression;
        var sb = new StringBuilder(scenario + ":");
        for (int i = 0; i < summary.chainlingRewards.Count && i < 2; i++)
        {
            ChainlingXpReward reward = summary.chainlingRewards[i];
            if (reward == null) continue;
            SpeciesDefinitionSO species = speciesDb != null ? speciesDb.GetById(reward.speciesId) : null;
            string poolMove = species?.progressionMovePool?.FirstOrDefault(e => e?.move != null)?.move.moveId ?? "";
            reward.progressionGrants = new List<ProgressionGrantResult>();
            reward.starsCrossed = new List<int>();
            reward.masteryCyclesCompleted = new List<int>();
            if (scenario == "mastery" && i == 0)
            {
                reward.rebirthCount = 0;
                SetXp(reward, config, 5, 2500, 5, 3200);
                reward.masteryCyclesCompleted.Add(1);
                reward.progressionGrants.Add(ProbeGrant(reward, ProgressionGrantEventType.MasteryCycle, 5, 1, 50, ProgressionGrantOutcome.FolioIssued, poolMove, 2));
            }
            else if (scenario == "mastery")
            {
                reward.rebirthCount = CombatConstants.REBIRTH_MAX;
                SetXp(reward, config, 4, 3000, 5, 500);
                reward.starsCrossed.Add(5);
                reward.progressionGrants.Add(ProbeGrant(reward, ProgressionGrantEventType.StarUp, 5, 0, 50, ProgressionGrantOutcome.NoFolioIssued, null, 0));
            }
            else if (i == 0)
            {
                reward.rebirthCount = 0;
                SetXp(reward, config, 1, 300, 3, 400);
                reward.starsCrossed.AddRange(new[] { 2, 3 });
                reward.progressionGrants.Add(ProbeGrant(reward, ProgressionGrantEventType.StarUp, 2, 0, 20, ProgressionGrantOutcome.FolioIssued, poolMove, 1));
                reward.progressionGrants.Add(ProbeGrant(reward, ProgressionGrantEventType.StarUp, 3, 0, 30, ProgressionGrantOutcome.NoFolioIssued, null, 0));
            }
            else
            {
                reward.rebirthCount = 0;
                SetXp(reward, config, 4, 2000, 5, 600);
                reward.starsCrossed.Add(5);
                reward.progressionGrants.Add(ProbeGrant(reward, ProgressionGrantEventType.StarUp, 5, 0, 50, ProgressionGrantOutcome.IssuanceError, null, 0));
            }

            sb.Append(' ').Append(reward.displayName).Append(' ').Append(reward.previousStars).Append("->").Append(reward.newStars)
              .Append(" xp ").Append(reward.previousMasteryXp).Append("->").Append(reward.newMasteryXp).Append(" move=").Append(poolMove);
        }

        return sb.ToString();
    }

    /// <summary>
    /// Star-up panel and folio state: the panel's phase, title, roll header, odds captions, result and button; the
    /// library card and its move details lines.
    /// </summary>
    public static string StarUpState()
    {
        var panel = UnityEngine.Object.FindAnyObjectByType<CombatStarUpPanelView>(FindObjectsInactive.Include);
        var folio = UnityEngine.Object.FindAnyObjectByType<CombatProgressionFolioRevealView>(FindObjectsInactive.Include);
        var sb = new StringBuilder();
        if (panel == null) sb.Append("no panel");
        else
        {
            sb.Append("panel active=").Append(panel.gameObject.activeInHierarchy).Append(" phase=").Append(panel.Phase)
              .Append(" roll=").Append(panel.RollIndex);
            foreach (string name in new[] { "StarUpTitle", "ChainlingName", "Subtitle", "RollHeader", "RollCounter", "HitCaption", "MissCaption", "RollPrompt", "ResultTitle", "ResultDetail", "NextHeader", "CycleNote", "ErrorNote" })
            {
                var text = panel.GetComponentsInChildren<TextMeshProUGUI>(true).FirstOrDefault(t => t.name == name);
                if (text != null && text.gameObject.activeInHierarchy && !string.IsNullOrEmpty(text.text)) sb.Append(" | ").Append(name).Append("=\"").Append(text.text).Append('"');
            }

            var odds = panel.GetComponentsInChildren<Transform>(true).Where(t => t.name.StartsWith("Odds") && t.name != "OddsHeader" && t.name != "OddsList" && t.name != "OddsRowTemplate" && t.gameObject.activeInHierarchy);
            foreach (Transform row in odds)
            {
                var name = row.Find("Name")?.GetComponent<TextMeshProUGUI>();
                var percent = row.Find("Percent")?.GetComponent<TextMeshProUGUI>();
                if (name != null) sb.Append(" | ").Append(row.name).Append('=').Append(name.text).Append(' ').Append(percent != null ? percent.text : "");
            }

            if (panel.ContinueButton != null)
            {
                var label = panel.ContinueButton.GetComponentInChildren<TextMeshProUGUI>(true);
                sb.Append(" | button=\"").Append(label != null ? label.text : "").Append("\" interactable=").Append(panel.ContinueButton.interactable);
            }
        }

        if (folio != null)
        {
            sb.Append(" || folio active=").Append(folio.gameObject.activeInHierarchy).Append(" waiting=").Append(folio.AwaitingContinue);
            CombatMoveDetailsPanelView details = folio.DetailsPanel;
            if (details != null && details.gameObject.activeInHierarchy)
            {
                foreach (var text in details.GetComponentsInChildren<TextMeshProUGUI>(false).Where(t => t.name == "Header" || t.name == "Value"))
                    sb.Append(" | ").Append(text.name).Append("=\"").Append(text.text).Append('"');
            }
        }
        var es = EventSystem.current;
        sb.Append(" || focus=").Append(es != null && es.currentSelectedGameObject != null ? es.currentSelectedGameObject.name : "none");
        return sb.ToString();
    }

    private static void SetXp(ChainlingXpReward reward, ProgressionConfigSO config, int fromStars, int fromInto, int toStars, int toInto)
    {
        reward.previousStars = fromStars;
        reward.newStars = toStars;
        reward.previousMasteryXp = XpForStars(fromStars, reward.rebirthCount, config) + fromInto;
        reward.newMasteryXp = XpForStars(toStars, reward.rebirthCount, config) + toInto;
        reward.xpEarned = Math.Max(1, reward.newMasteryXp - reward.previousMasteryXp);
        reward.gainedStar = toStars > fromStars;
    }

    private static int XpForStars(int stars, int rebirth, ProgressionConfigSO config)
    {
        int total = 0;
        for (int s = 0; s < stars; s++)
            total += StarProgressionUtility.GetXpForStar(s, rebirth, config);
        return total;
    }

    private static ProgressionGrantResult ProbeGrant(ChainlingXpReward reward, ProgressionGrantEventType type, int star, int cycle, int gate, ProgressionGrantOutcome outcome, string moveId, int copies)
    {
        bool issued = outcome == ProgressionGrantOutcome.FolioIssued;
        return new ProgressionGrantResult
        {
            chainlingBackendId = reward.backendChainlingId,
            instanceId = reward.instanceId,
            speciesId = reward.speciesId,
            chainlingDisplayName = reward.displayName,
            eventType = type,
            starIndex = star,
            masteryCycleIndex = cycle,
            gatePercent = gate,
            outcome = outcome,
            gatePassed = outcome != ProgressionGrantOutcome.NoFolioIssued,
            poolHadEligibleMoves = true,
            grantSucceeded = issued,
            moveId = moveId,
            ownedCopyCount = copies,
        };
    }

    /// <summary>Re-binds the open rewards page as another outcome: victory | capture | defeat | draw.</summary>
    public static string Rebind(string kind)
    {
        var report = UnityEngine.Object.FindAnyObjectByType<CombatPostBattleReportController>(FindObjectsInactive.Include);
        if (report == null) return "no report";
        var current = GetField<BattleResult>(report, "_result");
        var result = new BattleResult
        {
            battleType = BattleType.PvE,
            turnCount = current != null ? current.turnCount : 3,
            durationSeconds = 41f,
            totalEnemyKOs = 1,
        };
        if (current?.playerParticipants != null)
            result.playerParticipants.AddRange(current.playerParticipants);
        BattleRewardSummary summary = GetField<BattleRewardSummary>(report, "_rewardSummary") ?? new BattleRewardSummary();
        switch (kind)
        {
            case "capture":
                result.winnerTeamIndex = -1;
                result.completionReason = BattleCompletionReason.Captured;
                result.captureAttempted = true;
                result.captureSucceeded = true;
                result.captures.Add(new BattleCaptureRecord { displayName = "Kitsauto", succeeded = true, durationSeconds = 6.2f });
                break;
            case "defeat":
                result.winnerTeamIndex = 1;
                foreach (var p in result.playerParticipants) if (p != null) p.wasKOd = true;
                summary = new BattleRewardSummary();
                break;
            case "draw":
                result.winnerTeamIndex = -2;
                summary = new BattleRewardSummary();
                break;
            default:
                result.winnerTeamIndex = 0;
                result.equipmentPartyXpPercent = 6;
                result.equipmentBenchSharePoints = 3;
                break;
        }
        report.SetPreparedRewards(new PreparedBattleRewards { result = result, summary = summary });
        SetField(report, "_result", result);
        SetField(report, "_outcome", BattleOutcomePresentation.Resolve(result));
        report.GetType().GetMethod("BindRewards", BindingFlags.NonPublic | BindingFlags.Instance).Invoke(report, null);
        return "rebound as " + kind;
    }

    private static Type FindType(string fullName)
    {
        foreach (Assembly asm in AppDomain.CurrentDomain.GetAssemblies())
        {
            Type t = asm.GetType(fullName);
            if (t != null) return t;
        }
        return null;
    }

    private static T GetField<T>(object target, string name)
    {
        Type t = target.GetType();
        while (t != null)
        {
            FieldInfo f = t.GetField(name, BindingFlags.NonPublic | BindingFlags.Public | BindingFlags.Instance);
            if (f != null) return (T)f.GetValue(target);
            t = t.BaseType;
        }
        return default;
    }

    private static void SetField(object target, string name, object value)
    {
        Type t = target.GetType();
        while (t != null)
        {
            FieldInfo f = t.GetField(name, BindingFlags.NonPublic | BindingFlags.Public | BindingFlags.Instance);
            if (f != null) { f.SetValue(target, value); return; }
            t = t.BaseType;
        }
        throw new MissingFieldException(target.GetType().Name, name);
    }
}
