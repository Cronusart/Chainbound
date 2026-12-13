using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using Chainbound.Combat;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering.Universal;

/// <summary>
/// Live mock battle for reviewing combat move VFX with real Chainlings, without saving any scene.
/// Enter Play Mode in Combat2_TestHarness (the installer fails with "No encounter provider", that is
/// expected), then run:
///   unity command run_script --file AgentScripts/MockCombatVfxBattle.cs --entry MockCombatVfxBattle.Begin
/// It injects a snapshot party + encounter of real species carrying the moves under test, swaps both
/// AIs for a scripted plan (AP, HP and recharge topped up each turn so every planned move fires),
/// starts the battle and captures the combat camera at cast, mid-flight and impact of every effect.
/// Status: MockCombatVfxBattle.Status. Stop capturing: MockCombatVfxBattle.Finish.
/// BeginMythic runs the ten Mythic signature moves instead (both sides, so team 1 casts show mirrored) and shoots
/// four frames across each Mythic animation (labels m1 to m4 at 0.05, 0.3, 0.6 and 0.95 s). When the scene already
/// started its own battle, AttachMythic adds the ten Mythic moves to every Chainling in it (runtime state only) and
/// attaches with the same plan.
/// Shots: the battle-shots folder in ShotDir; log: Temp/mock_combat_vfx.txt
/// </summary>
public static class MockCombatVfxBattle
{
    private const string ShotDirKey = "MockCombatVfxBattle.ShotDir";
    private const string StatusKey = "MockCombatVfxBattle.Status";
    private const string FinishKey = "MockCombatVfxBattle.Finish";
    private const string DimKey = "MockCombatVfxBattle.DimCompare";
    private const string PlanKey = "MockCombatVfxBattle.Plan";
    private const string LogPath = "Temp/mock_combat_vfx.txt";
    private const string DefaultShotDir =
        @"C:\Users\mando\AppData\Local\Claude-Data\claude_pzs8sxrjxfjjc\side-session-notes\local_3b041464-bda3-4de9-9452-85de104b3c5b\battle-shots";

    // ------------------------------------------------------------------ the plan

    private sealed class Step
    {
        public int team;
        public int slot;
        public string moveId;
        public int targetTeam = -1;
        public int targetSlot = -1;
    }

    private static Step S(int team, int slot, string move, int targetTeam = -1, int targetSlot = -1) =>
        new Step { team = team, slot = slot, moveId = move, targetTeam = targetTeam, targetSlot = targetSlot };

    // Turn-by-turn plan: both sides act, so every phase is seen facing right (team 0) and mirrored (team 1).
    private static readonly List<Step[]> Plan = new List<Step[]>
    {
        // 1: plain melee and ranged from both sides
        new[] { S(0, 0, "baseline_striker", 1, 0), S(0, 1, "baseline_shot", 1, 1), S(1, 0, "bulwark_blow", 0, 0), S(1, 1, "frost_shot", 0, 1) },
        // 2: heavy beam, AoE from both sides, heavy signature melee
        new[] { S(0, 0, "cryo_ray", 1, 0), S(0, 1, "refined_blast"), S(1, 0, "ember_shower"), S(1, 1, "hammer_sync", 0, 1) },
        // 3: self buff, ally barrier, enemy debuff, ally heal
        new[] { S(0, 0, "power_surge", 0, 0), S(0, 1, "barrier_wall", 0, 0), S(1, 0, "cold_snap", 0, 0), S(1, 1, "stake_heal", 1, 0) },
        // 4: multi-hit melee from both sides, AoE debuff signature, wall
        new[] { S(0, 0, "guardbreaker_combo", 1, 1), S(0, 1, "bot_swarm"), S(1, 0, "chain_fork", 0, 1), S(1, 1, "ice_wall", 1, 0) },
        // 5: ally heal, Bean Beam, typed shot, self buff
        new[] { S(0, 0, "heal_ally", 0, 1), S(0, 1, "civet_beam"), S(1, 0, "scorch_shot", 0, 0), S(1, 1, "guard_stance", 1, 1) },
        // 6: Jackpot Shot and an enemy debuff
        new[] { S(0, 0, "jackpot_shot", 1, 0), S(0, 1, "defense_break", 1, 1) },
        // 7: Dice Roll and Position Swap
        new[] { S(0, 0, "dice_roll", 0, 1), S(0, 1, "position_swap", 0, 0) },
        // 8 (after the swap Kitsauto holds slot 0): Quick Jab in front of its target, Cipher Shot stopping at it
        new[] { S(0, 0, "baseline_jab", 1, 1), S(0, 1, "cipher_shot", 1, 0) },
        // 9: finale. The foes drop to 1 HP first, so both hits knock out and the battle ends in a victory.
        new[] { S(0, 0, "flame_charge", 1, 0), S(0, 1, "jackpot_shot", 1, 1) },
    };

    // Plan for Attach: the harness's own lineup (monke, gecko vs keyper, marrowhead). Turn 1 replays the reported
    // Quick Jab and Cipher Shot from both sides, turn 2 Hammer Sync and Barrage, turn 3 is the knockout finale.
    private static readonly List<Step[]> AttachPlan = new List<Step[]>
    {
        new[] { S(0, 0, "baseline_jab", 1, 0), S(0, 1, "cipher_shot", 1, 1), S(1, 0, "baseline_striker", 0, 0), S(1, 1, "cipher_shot", 0, 1) },
        new[] { S(0, 0, "hammer_sync", 1, 0), S(0, 1, "baseline_barrage", 1, 1), S(1, 0, "baseline_striker", 0, 1), S(1, 1, "baseline_barrage", 0, 0) },
        new[] { S(0, 0, "hammer_sync", 1, 0), S(0, 1, "cipher_shot", 1, 1) },
    };

    private static readonly (string species, string name, string[] moves)[] Party =
    {
        ("gilarime", "Gilarime", new[] { "baseline_striker", "cryo_ray", "power_surge", "guardbreaker_combo", "heal_ally", "jackpot_shot", "dice_roll", "cipher_shot" }),
        ("kitsauto", "Kitsauto", new[] { "baseline_shot", "refined_blast", "barrier_wall", "bot_swarm", "civet_beam", "defense_break", "position_swap", "baseline_jab", "flame_charge" }),
    };

    private static readonly (string species, string name, string[] moves)[] Foes =
    {
        ("cinislug", "Cinislug", new[] { "bulwark_blow", "ember_shower", "cold_snap", "chain_fork", "scorch_shot" }),
        ("kodiax", "Kodiax", new[] { "frost_shot", "hammer_sync", "stake_heal", "ice_wall", "guard_stance" }),
    };

    // Mythic plan: every Mythic signature from the left (team 0) and again from the right (team 1, mirrored). The last
    // turn is the finale: the foes drop to 1 HP and pass, so Finish Burn and All-In knock out and the battle is won.
    private static readonly List<Step[]> MythicPlan = new List<Step[]>
    {
        new[] { S(0, 0, "chaos_strike", 1, 0), S(0, 1, "jackpot_shot", 1, 1), S(1, 0, "fuel_surge", 1, 0), S(1, 1, "data_scramble", 0, 0) },
        new[] { S(0, 0, "all_in", 1, 0), S(0, 1, "finish_burn", 1, 1), S(1, 0, "risk_spike", 1, 0), S(1, 1, "jackpot_shot", 0, 1) },
        new[] { S(0, 0, "voltage_rush", 0, 0), S(0, 1, "viral_surge"), S(1, 0, "glitch_barrage", 0, 0), S(1, 1, "viral_surge") },
        new[] { S(0, 0, "fuel_surge", 0, 0), S(0, 1, "data_scramble", 1, 0), S(1, 0, "chaos_strike", 0, 1), S(1, 1, "voltage_rush", 1, 1) },
        new[] { S(0, 0, "risk_spike", 0, 0), S(0, 1, "glitch_barrage", 1, 1), S(1, 0, "all_in", 0, 0), S(1, 1, "finish_burn", 0, 1) },
        new[] { S(0, 0, "finish_burn", 1, 0), S(0, 1, "all_in", 1, 1) },
    };

    private static readonly (string species, string name, string[] moves)[] MythicParty =
    {
        ("gilarime", "Gilarime", new[] { "chaos_strike", "all_in", "voltage_rush", "fuel_surge", "risk_spike", "finish_burn" }),
        ("kitsauto", "Kitsauto", new[] { "jackpot_shot", "finish_burn", "viral_surge", "data_scramble", "glitch_barrage", "all_in" }),
    };

    private static readonly (string species, string name, string[] moves)[] MythicFoes =
    {
        ("cinislug", "Cinislug", new[] { "fuel_surge", "risk_spike", "glitch_barrage", "chaos_strike", "all_in" }),
        ("kodiax", "Kodiax", new[] { "data_scramble", "jackpot_shot", "viral_surge", "voltage_rush", "finish_burn" }),
    };

    /// <summary>The big Mythic signature prefabs; each gets a series of shots instead of hit and impact.</summary>
    private static readonly HashSet<string> MythicPrefabs = new HashSet<string>(StringComparer.Ordinal)
    {
        "PF_VFX_Sig_Fuel_Surge", "PF_VFX_Sig_Voltage_Rush", "PF_VFX_Sig_Leverage_Up", "PF_VFX_Sig_Chaos_Strike",
        "PF_VFX_Sig_Data_Scramble", "PF_VFX_Sig_Bit_Rot", "PF_VFX_Sig_Viral_Surge", "PF_VFX_Sig_Jackpot_Slots",
        "PF_VFX_Sig_All_In", "PF_VFX_Sig_Finish_Burn",
    };

    private static readonly float[] MythicShotAges = { 0.05f, 0.3f, 0.6f, 0.95f };

    // ------------------------------------------------------------------ scripted AI

    private sealed class ScriptedAI : ICombatAI
    {
        /// <summary>Plan index of the finale turn: the foes drop to 1 HP and pass.</summary>
        private const int FinaleTurn = 8;

        private readonly Recorder _recorder;
        private readonly List<Step[]> _plan;
        private readonly int _finaleTurn;
        private int _turn0;
        private int _turn1;

        public ScriptedAI(Recorder recorder, List<Step[]> plan = null, int finaleTurn = FinaleTurn)
        {
            _recorder = recorder;
            _plan = plan ?? Plan;
            _finaleTurn = finaleTurn;
        }

        public string PersonalityName => "ScriptedVfxReview";

        public List<CombatAction> GenerateActions(CombatState state, int teamIndex, CombatRng rng)
        {
            int turn = teamIndex == 0 ? _turn0++ : _turn1++;
            TeamState team = state.GetTeam(teamIndex);
            var actions = new List<CombatAction>();
            if (teamIndex == 1 && turn >= _finaleTurn)
            {
                foreach (ChainlingInstance c in team.chainlings)
                    if (c != null && c.currentHP > 0)
                        c.currentHP = 1;
                for (int slot = 0; slot < team.activeIndices.Count; slot++)
                    actions.Add(CombatAction.Pass(teamIndex));
                _recorder.Note("finale: foes at 1 HP");
                return actions;
            }

            Step[] steps = turn < _plan.Count ? _plan[turn] : Array.Empty<Step>();
            for (int slot = 0; slot < team.activeIndices.Count; slot++)
            {
                ChainlingInstance actor = team.GetActiveInSlot(slot);
                Step step = steps.FirstOrDefault(s => s.team == teamIndex && s.slot == slot);
                if (actor == null || step == null)
                {
                    actions.Add(CombatAction.Pass(teamIndex));
                    continue;
                }

                // keep every planned move castable and everyone standing
                actor.currentAP = Mathf.Max(actor.currentAP, 9);
                actor.currentHP = Mathf.Max(actor.currentHP, actor.EffectiveMaxHP);
                actor.statuses?.RemoveAll(s => s != null && s.statusId == StatusId.Recharging);
                int moveIndex = actor.moves.FindIndex(m => m != null && m.definitionId == step.moveId);
                if (moveIndex < 0)
                {
                    _recorder.Note($"plan: {step.moveId} not on {actor.instanceId}; pass");
                    actions.Add(CombatAction.Pass(teamIndex));
                    continue;
                }

                actions.Add(CombatAction.UseMove(teamIndex, moveIndex, step.targetTeam, step.targetSlot));
                _recorder.Note($"turn {turn + 1} team {teamIndex} slot {slot}: {step.moveId}");
            }

            // top up the bench too, so a swap never lands on a fainted partner
            foreach (ChainlingInstance c in team.chainlings)
                if (c != null)
                    c.currentHP = Mathf.Max(c.currentHP, c.EffectiveMaxHP);
            return actions;
        }
    }

    // ------------------------------------------------------------------ capture driver

    private sealed class Pending
    {
        public CombatMoveVFX vfx;
        public string name;
        public string phase;
        public string move;
        public int side;
        public int turn;
        public float spawn;
        public bool flashShot;
        public bool mainShot;
        public int series;
    }

    private sealed class Recorder
    {
        public readonly StringBuilder log = new StringBuilder();
        public readonly HashSet<CombatMoveVFX> seen = new HashSet<CombatMoveVFX>();
        public readonly List<Pending> pending = new List<Pending>();
        public readonly HashSet<string> knownMoveContexts = new HashSet<string>();
        public CombatBattleController controller;
        public Combat2BattlefieldPresenter presenter;
        public Camera camera;
        public string shotDir;
        public string currentMove = "intro";
        public int currentSide = -1;
        public int shots;
        public float lastShot = -1f;
        public bool running = true;
        public CombatBackgroundDimController dim;
        public float battleEndedAt = -1f;
        public int victoryShots;
        /// <summary>Attach mode: start each turn (the harness runs turns from its UI, not on its own).</summary>
        public bool autoKick;
        public float[] dimLevels;
        public HashSet<string> dimMoves;

        public void Note(string line)
        {
            log.AppendLine($"[{Time.time:0.00}] {line}");
            File.WriteAllText(LogPath, log.ToString());
        }
    }

    private static Recorder _active;

    public static string Begin()
    {
        if (!EditorApplication.isPlaying)
            return "enter Play Mode in Combat2_TestHarness first";

        var controller = UnityEngine.Object.FindAnyObjectByType<CombatBattleController>();
        var presenter = UnityEngine.Object.FindAnyObjectByType<Combat2BattlefieldPresenter>();
        if (controller == null || presenter == null)
            return "no CombatBattleController / presenter in the loaded scenes";
        if (controller.BattleStarted)
            return "a battle is already running";

        bool mythic = string.Equals(AppDomain.CurrentDomain.GetData(PlanKey) as string, "mythic", StringComparison.OrdinalIgnoreCase);
        AppDomain.CurrentDomain.SetData(PlanKey, null);
        string shotDir = AppDomain.CurrentDomain.GetData(ShotDirKey) as string ?? DefaultShotDir;
        Directory.CreateDirectory(shotDir);
        var recorder = new Recorder
        {
            controller = controller,
            presenter = presenter,
            camera = ResolveCamera(presenter),
            shotDir = shotDir,
        };
        _active = recorder;
        if (AppDomain.CurrentDomain.GetData(DimKey) is string dimSpec && recorder.camera != null)
        {
            // "0,0.18,0.4|cryo_ray,ember_shower,..." : render each listed move's impact at every level
            string[] parts = dimSpec.Split('|');
            recorder.dimLevels = parts[0].Split(',').Select(v => float.Parse(v, System.Globalization.CultureInfo.InvariantCulture)).ToArray();
            recorder.dimMoves = new HashSet<string>(parts.Length > 1 ? parts[1].Split(',') : Array.Empty<string>());
            recorder.dim = recorder.camera.gameObject.GetComponent<CombatBackgroundDimController>();
            if (recorder.dim == null)
                recorder.dim = recorder.camera.gameObject.AddComponent<CombatBackgroundDimController>();
            recorder.dim.SetTargetCamera(recorder.camera);
            recorder.dim.Configure(CombatBackgroundDimController.DimMode.Off, 0f, 0f);
        }

        controller.SetEncounterProviderOverride(new SnapshotEncounterProvider(BuildEncounter(mythic ? MythicFoes : Foes)));
        controller.SetPlayerPartyProviderOverride(new SnapshotPartyProvider(BuildParty(mythic ? MythicParty : Party)));
        controller.SetUsePlayerInput(false);
        SetField(controller, "autoRunTurns", true);

        var ai = mythic ? new ScriptedAI(recorder, MythicPlan, MythicPlan.Count - 1) : new ScriptedAI(recorder);
        recorder.Note(mythic ? "plan: Mythic signatures" : "plan: default review");
        void OnStarted(CombatState state)
        {
            SetField(controller, "_playerAI", ai);
            SetField(controller, "_cpuAI", ai);
            recorder.Note($"battle started; team0={Describe(state.team0)} team1={Describe(state.team1)}");
            controller.OnBattleStarted -= OnStarted;
        }

        controller.OnBattleStarted += OnStarted;
        controller.OnBattleEnded += result =>
        {
            recorder.Note("battle ended: winner " + result?.winnerTeamIndex);
            recorder.battleEndedAt = Time.realtimeSinceStartup;
        };
        controller.OnBattleStartFailed += msg => recorder.Note("start failed: " + msg);

        EditorApplication.update += Tick;
        AppDomain.CurrentDomain.SetData(StatusKey, (Func<string>)(() =>
            $"shots={recorder.shots} running={recorder.running} move={recorder.currentMove} turn={GetField<int>(controller, "_turnCount")} pending={recorder.pending.Count}"));
        AppDomain.CurrentDomain.SetData(FinishKey, (Action)(() =>
        {
            recorder.running = false;
            EditorApplication.update -= Tick;
            recorder.Note("finished");
        }));

        controller.StartBattle();
        recorder.Note("StartBattle called; camera=" + (recorder.camera != null ? recorder.camera.name : "none"));
        return "started; shots -> " + shotDir;
    }

    /// <summary>Begin with the Mythic plan (the ten Mythic signature moves from both sides).</summary>
    public static string BeginMythic()
    {
        AppDomain.CurrentDomain.SetData(PlanKey, "mythic");
        return Begin();
    }

    /// <summary>Attach to the battle the scene started, with the Mythic plan: every Chainling in it gets the ten Mythic
    /// moves added to its runtime move list (no asset changes).</summary>
    public static string AttachMythic()
    {
        if (!EditorApplication.isPlaying)
            return "enter Play Mode first";
        var controller = UnityEngine.Object.FindAnyObjectByType<CombatBattleController>();
        if (controller == null || !controller.BattleStarted || controller.State == null)
            return "no running battle";

        var mythicIds = new HashSet<string>(MythicPlan.SelectMany(t => t).Select(s => s.moveId), StringComparer.Ordinal);
        List<MoveDefinitionSO> defs = AssetDatabase.FindAssets("t:MoveDefinitionSO", new[] { "Assets/Data/Combat/Moves" })
            .Select(g => AssetDatabase.LoadAssetAtPath<MoveDefinitionSO>(AssetDatabase.GUIDToAssetPath(g)))
            .Where(m => m != null && mythicIds.Contains(m.moveId))
            .GroupBy(m => m.moveId)
            .Select(g => g.First())
            .ToList();
        int added = 0;
        foreach (TeamState team in new[] { controller.State.team0, controller.State.team1 })
        {
            foreach (ChainlingInstance c in team.chainlings)
            {
                if (c == null)
                    continue;
                // Mythic hits are big; a buffer keeps every planned caster standing until the finale.
                c.currentHP = Mathf.Max(c.currentHP, c.EffectiveMaxHP * 4);
                foreach (MoveDefinitionSO def in defs)
                {
                    if (c.moves.Any(m => m != null && m.definitionId == def.moveId))
                        continue;
                    c.moves.Add(CombatFactory.CreateMove(def));
                    added++;
                }
            }
        }

        AppDomain.CurrentDomain.SetData(PlanKey, "mythic");
        return $"added {added} moves ({defs.Count} Mythic definitions); " + Attach();
    }

    /// <summary>
    /// Records a battle the scene already started (the harness starts its own encounter when one is configured in
    /// the open scene): swaps both AIs for <see cref="AttachPlan"/>, drives the turns and shoots like Begin.
    /// </summary>
    public static string Attach()
    {
        if (!EditorApplication.isPlaying)
            return "enter Play Mode first";

        var controller = UnityEngine.Object.FindAnyObjectByType<CombatBattleController>();
        var presenter = UnityEngine.Object.FindAnyObjectByType<Combat2BattlefieldPresenter>();
        if (controller == null || presenter == null || !controller.BattleStarted)
            return "no running battle";

        string shotDir = AppDomain.CurrentDomain.GetData(ShotDirKey) as string ?? DefaultShotDir;
        Directory.CreateDirectory(shotDir);
        var recorder = new Recorder
        {
            controller = controller,
            presenter = presenter,
            camera = ResolveCamera(presenter),
            shotDir = shotDir,
            autoKick = true,
        };
        _active = recorder;

        bool mythic = string.Equals(AppDomain.CurrentDomain.GetData(PlanKey) as string, "mythic", StringComparison.OrdinalIgnoreCase);
        AppDomain.CurrentDomain.SetData(PlanKey, null);
        var ai = mythic ? new ScriptedAI(recorder, MythicPlan, MythicPlan.Count - 1) : new ScriptedAI(recorder, AttachPlan, AttachPlan.Count - 1);
        recorder.Note(mythic ? "plan: Mythic signatures (attached)" : "plan: attach review");
        SetField(controller, "_playerAI", ai);
        SetField(controller, "_cpuAI", ai);
        SetField(controller, "autoRunTurns", true);
        controller.OnBattleEnded += result =>
        {
            recorder.Note("battle ended: winner " + result?.winnerTeamIndex);
            recorder.battleEndedAt = Time.realtimeSinceStartup;
        };

        EditorApplication.update += Tick;
        AppDomain.CurrentDomain.SetData(StatusKey, (Func<string>)(() =>
            $"shots={recorder.shots} running={recorder.running} move={recorder.currentMove} turn={GetField<int>(controller, "_turnCount")} pending={recorder.pending.Count} victoryShots={recorder.victoryShots}"));
        AppDomain.CurrentDomain.SetData(FinishKey, (Action)(() =>
        {
            recorder.running = false;
            EditorApplication.update -= Tick;
            recorder.Note("finished");
        }));

        recorder.Note($"attached; team0={Describe(controller.State.team0)} team1={Describe(controller.State.team1)}");
        recorder.Note("camera " + DescribeCamera(recorder.camera));
        // Submit turn 1 while player input is still on (SubmitPlayerActions ignores it otherwise), then hand over.
        if (controller.IsWaitingForPlayerActions)
        {
            controller.SetUsePlayerInput(true);
            controller.SubmitPlayerActions(ai.GenerateActions(controller.State, 0, controller.Rng));
        }

        controller.SetUsePlayerInput(false);
        if (!controller.IsWaitingForPlayerActions && GetField<Coroutine>(controller, "_battleCoroutine") == null)
            controller.ExecuteNextTurn();
        return "attached; shots -> " + shotDir;
    }

    /// <summary>Presses "advance" on the combat narration box every frame (the harness profile
    /// confirms every page), so a scripted battle never waits for a tap. Sets the controller's own
    /// input flag; no asset is modified.</summary>
    public static string AutoAdvanceNarration()
    {
        if (!EditorApplication.isPlaying)
            return "not playing";
        Type type = Type.GetType("Chainbound.Combat.CombatNarrationBoxController, Chainbound.Combat.Runtime");
        if (type == null)
        {
            foreach (Assembly asm in AppDomain.CurrentDomain.GetAssemblies())
            {
                type = asm.GetType("Chainbound.Combat.CombatNarrationBoxController");
                if (type != null)
                    break;
            }
        }

        FieldInfo flag = type?.GetField("_advanceRequested", BindingFlags.NonPublic | BindingFlags.Instance);
        if (flag == null)
            return "narration controller not found";

        EditorApplication.CallbackFunction press = null;
        press = () =>
        {
            if (!EditorApplication.isPlaying)
            {
                EditorApplication.update -= press;
                return;
            }

            foreach (UnityEngine.Object box in UnityEngine.Object.FindObjectsByType(type))
                flag.SetValue(box, true);
        };
        EditorApplication.update += press;
        return "auto-advancing narration";
    }

    public static string Status()
    {
        var status = AppDomain.CurrentDomain.GetData(StatusKey) as Func<string>;
        return status != null ? status() : "not running";
    }

    public static string Finish()
    {
        var finish = AppDomain.CurrentDomain.GetData(FinishKey) as Action;
        finish?.Invoke();
        return finish != null ? "stopped capturing" : "not running";
    }

    private static void Tick()
    {
        Recorder r = _active;
        if (r == null || !r.running || !EditorApplication.isPlaying || r.controller == null)
        {
            EditorApplication.update -= Tick;
            return;
        }

        TrackCurrentMove(r);
        ShootVictory(r);
        if (r.autoKick && r.controller.BattleStarted && r.controller.State != null && r.controller.State.isActive &&
            !r.controller.IsWaitingForPlayerActions && GetField<Coroutine>(r.controller, "_battleCoroutine") == null &&
            r.presenter.IsEventQueueIdle)
            r.controller.ExecuteNextTurn();

        foreach (CombatMoveVFX vfx in UnityEngine.Object.FindObjectsByType<CombatMoveVFX>())
        {
            if (!r.seen.Add(vfx))
                continue;
            string name = vfx.gameObject.name.Replace("(Clone)", string.Empty).Trim();
            r.Note($"spawn {name} during {r.currentMove}");
            r.pending.Add(new Pending
            {
                vfx = vfx,
                name = name,
                phase = PhaseOf(name),
                move = r.currentMove,
                side = r.currentSide,
                turn = GetField<int>(r.controller, "_turnCount"),
                spawn = Time.time,
            });
        }

        for (int i = r.pending.Count - 1; i >= 0; i--)
        {
            Pending p = r.pending[i];
            if (p.vfx == null)
            {
                r.pending.RemoveAt(i);
                continue;
            }

            float age = Time.time - p.spawn;
            if (MythicPrefabs.Contains(p.name))
            {
                while (p.series < MythicShotAges.Length && age >= MythicShotAges[p.series] &&
                       Shoot(r, p, "m" + (p.series + 1)))
                {
                    p.series++;
                    r.Note($"view {p.name} m{p.series}: {DescribeView(r.camera, p.vfx)}");
                }
                if (p.series >= MythicShotAges.Length)
                    r.pending.RemoveAt(i);
                continue;
            }

            if (p.phase == "impact" && !p.flashShot)
            {
                p.flashShot = true;
                Shoot(r, p, "hit");
            }

            bool due = p.phase == "flight"
                ? p.vfx.IsTravelConfigured && p.vfx.TravelProgress >= 0.45f || age >= 0.4f
                : p.phase == "impact" ? age >= 0.16f
                : p.phase == "strike" ? age >= 0.07f
                : age >= 0.14f;
            // A shot refused because another was taken this frame stays pending for the next tick.
            if (!p.mainShot && due && Shoot(r, p, p.phase == "flight" ? "mid" : p.phase))
            {
                p.mainShot = true;
                r.pending.RemoveAt(i);
            }
        }
    }

    /// <summary>Seconds after the battle ends at which the victory screen is captured (full screen and camera).</summary>
    private static readonly float[] VictoryMarks = { 2.5f, 4f, 5.5f, 7f, 8.5f, 10.5f };

    /// <summary>Moves whose hit frame is also captured full screen (HUD, battle frame and overlays).</summary>
    private static readonly HashSet<string> FullScreenMoves = new HashSet<string>
    {
        "cipher_shot", "baseline_jab", "flame_charge", "jackpot_shot", "hammer_sync", "bulwark_blow", "cryo_ray",
    };

    private static void ShootVictory(Recorder r)
    {
        if (r.battleEndedAt < 0f || r.camera == null)
            return;

        float since = Time.realtimeSinceStartup - r.battleEndedAt;
        while (r.victoryShots < VictoryMarks.Length && since >= VictoryMarks[r.victoryShots])
        {
            string name = $"victory_{r.victoryShots + 1}";
            ScreenCapture.CaptureScreenshot(Path.Combine(r.shotDir, name + "_screen.png"));
            Texture2D tex = Render(r.camera);
            File.WriteAllBytes(Path.Combine(r.shotDir, name + "_camera.png"), tex.EncodeToPNG());
            UnityEngine.Object.DestroyImmediate(tex);
            r.Note("victory shot " + name);
            r.victoryShots++;
        }
    }

    private static void TrackCurrentMove(Recorder r)
    {
        FieldInfo field = typeof(Combat2BattlefieldPresenter).GetField("_moveContextByMoveId", BindingFlags.NonPublic | BindingFlags.Instance);
        if (!(field?.GetValue(r.presenter) is System.Collections.IDictionary contexts))
            return;
        foreach (System.Collections.DictionaryEntry kv in contexts)
        {
            string key = kv.Key as string;
            if (key == null || !r.knownMoveContexts.Add(key))
                continue;
            object ctx = kv.Value;
            var def = ctx.GetType().GetField("moveDefinition")?.GetValue(ctx) as MoveDefinitionSO;
            string sourceId = ctx.GetType().GetField("sourceId")?.GetValue(ctx) as string;
            r.currentMove = def != null ? def.moveId : key;
            r.currentSide = SideOf(r.controller.State, sourceId);
            r.Note($"present {r.currentMove} from team {r.currentSide}");
        }
    }

    private static int SideOf(CombatState state, string instanceId)
    {
        if (state == null || string.IsNullOrEmpty(instanceId))
            return -1;
        if (state.team0.chainlings.Any(c => c != null && c.instanceId == instanceId))
            return 0;
        if (state.team1.chainlings.Any(c => c != null && c.instanceId == instanceId))
            return 1;
        return -1;
    }

    private static string PhaseOf(string name)
    {
        string n = name.ToLowerInvariant();
        if (n.Contains("projectile") || n.Contains("rail") || n.Contains("cryo_ray") || n.Contains("bean_beam") ||
            n.Contains("flamecharge") || n.Contains("bolt"))
            return "flight";
        if (n.Contains("strike") || n.Contains("hammer") || n.Contains("quickjab") || n.Contains("slash"))
            return "strike";
        if (n.Contains("cast") || n.Contains("aura") || n.Contains("dash") || n.Contains("chargeup") ||
            n.Contains("quicklunge") || n.Contains("dice") || n.Contains("bean_sip"))
            return "cast";
        return "impact";
    }

    private static bool Shoot(Recorder r, Pending p, string label)
    {
        if (r.camera == null || Time.time - r.lastShot < 0.03f && label != "hit")
            return false;
        r.lastShot = Time.time;
        r.shots++;
        string side = p.side == 0 ? "L" : p.side == 1 ? "R" : "x";
        string file = $"{r.shots:000}_t{p.turn}_{side}_{Sanitize(p.move)}_{label}_{Sanitize(p.name)}.png";
        Texture2D tex = Render(r.camera);
        File.WriteAllBytes(Path.Combine(r.shotDir, file), tex.EncodeToPNG());
        UnityEngine.Object.DestroyImmediate(tex);
        r.Note("shot " + file);
        if (label == "hit" && FullScreenMoves.Contains(p.move))
            ScreenCapture.CaptureScreenshot(Path.Combine(r.shotDir, Path.GetFileNameWithoutExtension(file) + "_screen.png"));

        if (r.dim != null && r.dimLevels != null && label == "impact" && r.dimMoves.Contains(p.move))
        {
            foreach (float level in r.dimLevels)
            {
                r.dim.SetPreviewIntensity(level);
                Texture2D dimmed = Render(r.camera);
                string dimFile = Path.GetFileNameWithoutExtension(file) + $"_dim{Mathf.RoundToInt(level * 100):00}.png";
                File.WriteAllBytes(Path.Combine(r.shotDir, dimFile), dimmed.EncodeToPNG());
                UnityEngine.Object.DestroyImmediate(dimmed);
            }

            r.dim.ClearPreviewIntensity();
            r.Note("dim variants for " + file);
        }

        return true;
    }

    private static string Sanitize(string s) =>
        new string((s ?? "none").Select(ch => char.IsLetterOrDigit(ch) || ch == '_' ? ch : '_').ToArray());

    /// <summary>Renders the camera 1280 px wide at its own aspect (the Game view's), so a shot shows what the screen
    /// shows: a 16:9 texture would crop the sides of a wider phone-shaped view.</summary>
    private static Texture2D Render(Camera cam)
    {
        RenderTexture old = cam.targetTexture;
        const int width = 1280;
        int height = Mathf.Clamp(Mathf.RoundToInt(width / Mathf.Max(0.1f, cam.aspect)), 360, 1280);
        var rt = new RenderTexture(width, height, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
        try
        {
            cam.targetTexture = rt;
            cam.Render();
            RenderTexture.active = rt;
            var tex = new Texture2D(width, height, TextureFormat.RGBA32, false, false);
            tex.ReadPixels(new Rect(0, 0, width, height), 0, 0);
            tex.Apply();
            return tex;
        }
        finally
        {
            RenderTexture.active = null;
            cam.targetTexture = old;
            rt.Release();
            UnityEngine.Object.DestroyImmediate(rt);
        }
    }

    // ------------------------------------------------------------------ helpers

    private static PartySnapshot BuildParty((string species, string name, string[] moves)[] lineup)
    {
        var party = new PartySnapshot { teamName = "Player" };
        foreach (var (species, name, moves) in lineup)
            party.chainlings.Add(Snapshot(species, name, moves));
        return party;
    }

    private static EncounterSnapshot BuildEncounter((string species, string name, string[] moves)[] lineup)
    {
        var encounter = new EncounterSnapshot
        {
            teamName = "VFX Review",
            difficulty = EncounterDifficulty.Standard,
            chainlings = new List<ChainlingSnapshot>(),
            fleePolicy = EncounterFleePolicy.Locked,
            captureEnabled = false,
            uiPresentationMode = CombatUiPresentationMode.Full,
        };
        foreach (var (species, name, moves) in lineup)
            encounter.chainlings.Add(Snapshot(species, name, moves));
        return encounter;
    }

    private static ChainlingSnapshot Snapshot(string species, string name, string[] moves)
    {
        var s = new ChainlingSnapshot
        {
            speciesId = species,
            displayName = name,
            level = 60,
            rebirthCount = 5, // 9 move slots
        };
        s.moveIds.AddRange(moves);
        return s;
    }

    private static string DescribeCamera(Camera cam) =>
        cam == null
            ? "none"
            : $"pos {cam.transform.position} euler {cam.transform.eulerAngles} fov {cam.fieldOfView:0.00} aspect {cam.aspect:0.000} " +
              $"rect {cam.rect} lensShift {cam.lensShift} physical {cam.usePhysicalProperties}";

    /// <summary>For a Mythic effect (ground row 18 px above its canvas bottom): how many art px above the ground row
    /// the camera shows, where its keep-in-view half-width sits across the view, its keep-in-view shift and the fov.</summary>
    private static string DescribeView(Camera cam, CombatMoveVFX vfx)
    {
        Vector2Int canvas = vfx.SpriteCanvasSize;
        if (cam == null || canvas.x <= 0 || canvas.y <= 0)
            return "n/a";
        float upp = vfx.SpriteSize.x / canvas.x * Mathf.Abs(vfx.transform.lossyScale.x);
        Vector3 up = cam.transform.up;
        Vector3 right = cam.transform.right;
        Vector3 ground = vfx.transform.position - up * ((canvas.y * 0.5f - 18f) * upp);
        int visible = -1;
        for (int row = 0; row <= canvas.y; row++)
        {
            if (cam.WorldToViewportPoint(ground + up * (row * upp)).y > 1f)
                break;
            visible = row;
        }

        float half = vfx.KeepInViewHalfWidthPixels * upp;
        float left = cam.WorldToViewportPoint(vfx.transform.position - right * half).x;
        float rightX = cam.WorldToViewportPoint(vfx.transform.position + right * half).x;
        return $"{visible} art px above the ground row in view; art x {left:0.000}..{rightX:0.000}; " +
               $"shift {vfx.KeepInViewShift.x:0.00}; fov {cam.fieldOfView:0.00}; cam {cam.transform.position} {cam.transform.eulerAngles}";
    }

    private static string Describe(TeamState team) =>
        string.Join(",", team.chainlings.Select(c => c == null ? "null" : $"{c.instanceId}[{string.Join("/", c.moves.Select(m => m.definitionId))}]"));

    private static Camera ResolveCamera(Combat2BattlefieldPresenter presenter)
    {
        FieldInfo field = typeof(Combat2BattlefieldPresenter).GetField("combatCamera", BindingFlags.NonPublic | BindingFlags.Instance);
        return field?.GetValue(presenter) as Camera ?? Camera.main;
    }

    private static void SetField(object target, string name, object value)
    {
        FieldInfo field = target.GetType().GetField(name, BindingFlags.NonPublic | BindingFlags.Instance);
        if (field == null)
            throw new Exception("missing field " + name);
        field.SetValue(target, value);
    }

    private static T GetField<T>(object target, string name)
    {
        FieldInfo field = target?.GetType().GetField(name, BindingFlags.NonPublic | BindingFlags.Instance);
        return field != null ? (T)field.GetValue(target) : default;
    }
}
