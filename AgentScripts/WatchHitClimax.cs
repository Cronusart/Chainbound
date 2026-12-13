using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Text;
using Chainbound.Combat;
using UnityEditor;
using UnityEngine;

/// <summary>
/// Play Mode watcher for hit timing. It logs to Temp/hit_climax_watch.txt:
/// - every effect spawn;
/// - when an impact effect appears while a Mythic signature phase (PF_VFX_Sig_*) is playing, how far that phase had
///   played when the impact spawned: the phase's own playback clock minus the impact's. Both clocks advance with the
///   same scaled delta time, so the reading does not depend on when this watcher notices the spawn;
/// - every change of a Chainling's HUD AP (displayAP, which the presenter releases when it shows the AP feedback),
///   with a combat-camera shot 0.2 s after each drop of 2 or more (the popup is up then);
/// - the engine's MoveUsed, hit outcomes, KOs, system messages, AP, passive and chemistry events as the resolver logs
///   them (a turn at a time, ahead of the presentation), so each move's outcome is known;
/// - frame timing (scaled and unscaled delta) while a Mythic phase is in its first 0.7 s;
/// - every sound the combat plays, through a logging audio bridge put in front of the presenter's phase-audio bridge
///   ("phase") and the SFX orchestrator's bridge ("outcome") for this Play session only;
/// - when each Chainling's hit flash starts (the hit reaction, flash and damage number play in that same frame).
/// Start (optional AppDomain data "WatchHitClimax.ShotDir"); it stops by itself when Play mode ends. Run it beside
/// MockCombatVfxBattle: unity command run_script --file AgentScripts/WatchHitClimax.cs --entry WatchHitClimax.Start
/// The recorder's own Mythic shots (0.05, 0.3, 0.6, 0.95 s) each make the next frame about 80 ms long, so a hit due at
/// one of those ages lands one long frame late in the mock battle; the per-frame lines show it.
/// </summary>
public static class WatchHitClimax
{
    private const string LogPath = "Temp/hit_climax_watch.txt";
    private static readonly FieldInfo Elapsed =
        typeof(CombatMoveVFX).GetField("_elapsed", BindingFlags.NonPublic | BindingFlags.Instance);
    private static readonly MethodInfo Fps =
        typeof(CombatMoveVFX).GetMethod("ResolveSpritePlaybackFps", BindingFlags.NonPublic | BindingFlags.Instance);

    private static readonly HashSet<CombatMoveVFX> Seen = new HashSet<CombatMoveVFX>();
    private static readonly List<CombatMoveVFX> Signatures = new List<CombatMoveVFX>();
    private static readonly Dictionary<string, int> LastDisplayAp = new Dictionary<string, int>();
    private static readonly Dictionary<CombatChainlingVisual, bool> LastFlashing = new Dictionary<CombatChainlingVisual, bool>();
    private static readonly List<(float due, string label)> PendingShots = new List<(float, string)>();
    private static readonly StringBuilder Log = new StringBuilder();
    private static CombatBattleController _controller;
    private static int _eventsSeen = -1;
    private static Camera _camera;
    private static string _shotDir;
    private static int _shots;
    private static bool _running;

    public static string Start()
    {
        if (!EditorApplication.isPlaying)
            return "not playing";
        if (Elapsed == null)
            return "CombatMoveVFX._elapsed not found";
        Seen.Clear();
        Signatures.Clear();
        LastDisplayAp.Clear();
        PendingShots.Clear();
        Log.Clear();
        _shots = 0;
        _eventsSeen = -1;
        _controller = UnityEngine.Object.FindAnyObjectByType<CombatBattleController>();
        var presenter = UnityEngine.Object.FindAnyObjectByType<Combat2BattlefieldPresenter>();
        FieldInfo camField = typeof(Combat2BattlefieldPresenter).GetField("combatCamera", BindingFlags.NonPublic | BindingFlags.Instance);
        _camera = presenter != null ? camField?.GetValue(presenter) as Camera : null;
        if (_camera == null)
            _camera = Camera.main;
        _shotDir = AppDomain.CurrentDomain.GetData("WatchHitClimax.ShotDir") as string;
        if (!string.IsNullOrEmpty(_shotDir))
            Directory.CreateDirectory(_shotDir);
        foreach (CombatMoveVFX vfx in UnityEngine.Object.FindObjectsByType<CombatMoveVFX>())
            Seen.Add(vfx);
        LastFlashing.Clear();
        string audio = InstallAudioProbe(presenter);
        Note($"watching (fps probe {(Fps != null ? "ok" : "missing")}, controller {(_controller != null ? "ok" : "missing")}, camera {(_camera != null ? _camera.name : "none")}, audio {audio})");
        if (!_running)
            EditorApplication.update += Tick;
        _running = true;
        return "watching";
    }

    private static void Tick()
    {
        if (!EditorApplication.isPlaying)
        {
            EditorApplication.update -= Tick;
            _running = false;
            Note("play mode ended");
            return;
        }

        WatchEngineEvents();
        WatchDisplayAp();
        WatchEffects();
        WatchFlashes();
        LogFrameWhileSignatureIsYoung();
        TakeDueShots();
    }

    private static void WatchEffects()
    {
        Signatures.RemoveAll(s => s == null);
        foreach (CombatMoveVFX vfx in UnityEngine.Object.FindObjectsByType<CombatMoveVFX>())
        {
            if (!Seen.Add(vfx))
                continue;
            string name = vfx.gameObject.name.Replace("(Clone)", string.Empty).Trim();
            Note($"spawn {name} (age {Age(vfx):0.000})");
            if (name.StartsWith("PF_VFX_Sig_", StringComparison.Ordinal))
            {
                Signatures.Add(vfx);
                continue;
            }

            if (name.IndexOf("Impact", StringComparison.OrdinalIgnoreCase) < 0)
                continue;

            float impactAge = Age(vfx);
            foreach (CombatMoveVFX sig in Signatures)
            {
                if (sig == null)
                    continue;
                string sigName = sig.gameObject.name.Replace("(Clone)", string.Empty).Trim();
                float sigAge = Age(sig);
                float atSpawn = sigAge - impactAge;
                float fps = Fps != null ? (float)Fps.Invoke(sig, null) : 0f;
                int frameAtSpawn = fps > 0f ? Mathf.FloorToInt(atSpawn * fps + 1e-4f) : -1;
                Note($"HIT {name} spawned when {sigName} had played {atSpawn:0.000} s (frame {frameAtSpawn} at {fps:0.#} fps; " +
                     $"sig age {sigAge:0.000}, impact age {impactAge:0.000}, timeScale {Time.timeScale:0.##})");
            }
        }
    }

    /// <summary>Engine outcomes as the resolver logs them (a turn at a time, ahead of the presentation).</summary>
    private static void WatchEngineEvents()
    {
        CombatEventLog log = _controller != null ? _controller.EventLog : null;
        if (log == null)
            return;
        IReadOnlyList<CombatEvent> events = log.Events;
        if (_eventsSeen < 0)
            _eventsSeen = events.Count;
        for (int i = _eventsSeen; i < events.Count; i++)
        {
            CombatEvent e = events[i];
            switch (e.eventType)
            {
                case CombatEventType.MoveUsed:
                case CombatEventType.DamageDealt:
                case CombatEventType.Miss:
                case CombatEventType.Dodge:
                case CombatEventType.BarrierBlocked:
                case CombatEventType.ChainlingKO:
                case CombatEventType.SystemMessage:
                case CombatEventType.APSpent:
                case CombatEventType.APGained:
                case CombatEventType.PassiveTriggered:
                case CombatEventType.ChemistryStatusApplied:
                    string msg = e.message ?? string.Empty;
                    if (msg.Length > 90)
                        msg = msg.Substring(0, 90);
                    Note($"engine #{e.timestamp} {e.eventType} {msg}");
                    break;
            }
        }

        _eventsSeen = events.Count;
    }

    /// <summary>Frame timing (scaled and unscaled) while a Mythic phase is in its first 0.7 s.</summary>
    private static void LogFrameWhileSignatureIsYoung()
    {
        foreach (CombatMoveVFX sig in Signatures)
        {
            if (sig == null)
                continue;
            float age = Age(sig);
            if (age < 0f || age > 0.7f)
                continue;
            Note($"frame {Time.frameCount} dt {Time.deltaTime:0.000} unscaledDt {Time.unscaledDeltaTime:0.000} timeScale {Time.timeScale:0.##} sig age {age:0.000}");
            return;
        }
    }

    private static void WatchFlashes()
    {
        foreach (CombatChainlingVisual visual in UnityEngine.Object.FindObjectsByType<CombatChainlingVisual>())
        {
            bool flashing = visual.IsFlashing;
            LastFlashing.TryGetValue(visual, out bool was);
            if (flashing && !was)
                Note($"flash {visual.gameObject.name}");
            LastFlashing[visual] = flashing;
        }
    }

    /// <summary>Puts a logging bridge in front of the presenter's and the orchestrator's audio bridges.</summary>
    private static string InstallAudioProbe(Combat2BattlefieldPresenter presenter)
    {
        if (presenter == null)
            return "no presenter";
        const BindingFlags Private = BindingFlags.NonPublic | BindingFlags.Instance;
        var result = new StringBuilder();
        MethodInfo resolvePhase = typeof(Combat2BattlefieldPresenter).GetMethod("ResolveCombatAudioBridge", Private);
        FieldInfo phaseField = typeof(Combat2BattlefieldPresenter).GetField("_combatAudioBridge", Private);
        var phaseBridge = resolvePhase?.Invoke(presenter, null) as ICombatAudioBridge;
        if (phaseField != null && phaseBridge != null && !(phaseBridge is LoggingBridge))
        {
            phaseField.SetValue(presenter, new LoggingBridge(phaseBridge, "phase"));
            result.Append("phase ok");
        }
        else
        {
            result.Append("phase missing");
        }

        MethodInfo resolveSfx = typeof(Combat2BattlefieldPresenter).GetMethod("ResolveCombatSfxOrchestrator", Private);
        if (resolveSfx?.Invoke(presenter, null) is CombatSfxOrchestrator orchestrator)
        {
            MethodInfo resolveOutcome = typeof(CombatSfxOrchestrator).GetMethod("ResolveAudioBridge", Private);
            var outcomeBridge = resolveOutcome?.Invoke(orchestrator, null) as ICombatAudioBridge;
            if (outcomeBridge != null && !(outcomeBridge is LoggingBridge))
            {
                orchestrator.Configure(null, new LoggingBridge(outcomeBridge, "outcome"));
                result.Append(", outcome ok");
            }
            else
            {
                result.Append(", outcome bridge missing");
            }
        }
        else
        {
            result.Append(", no orchestrator");
        }

        return result.ToString();
    }

    private sealed class LoggingBridge : ICombatAudioBridge
    {
        private readonly ICombatAudioBridge _inner;
        private readonly string _label;

        public LoggingBridge(ICombatAudioBridge inner, string label)
        {
            _inner = inner;
            _label = label;
        }

        public void PlayOneShot(UnityEngine.Object soundEvent, Vector3? position = null, Transform follow = null, float volumeScale = 1f)
        {
            Note($"sound {_label} {(soundEvent != null ? soundEvent.name : "null")} vol {volumeScale:0.##}");
            _inner.PlayOneShot(soundEvent, position, follow, volumeScale);
        }

        public AudioLoopToken StartLoop(UnityEngine.Object soundEvent, Vector3? position = null, Transform follow = null, float volumeScale = 1f) =>
            _inner.StartLoop(soundEvent, position, follow, volumeScale);
        public void StopLoop(AudioLoopToken token, float fadeOut = 0f) => _inner.StopLoop(token, fadeOut);
        public void SetLoopPitch(AudioLoopToken token, float pitch) => _inner.SetLoopPitch(token, pitch);
        public void SetLoopVolume(AudioLoopToken token, float volume) => _inner.SetLoopVolume(token, volume);
        public AudioLoopToken StartCaptureLockLoop(float volumeScale = 1f) => _inner.StartCaptureLockLoop(volumeScale);
        public CombatMusicDuckToken AcquireMusicDuck(string reason, float targetMultiplier, float attackSeconds, float releaseSeconds) =>
            _inner.AcquireMusicDuck(reason, targetMultiplier, attackSeconds, releaseSeconds);
        public void ReleaseMusicDuck(CombatMusicDuckToken token) => _inner.ReleaseMusicDuck(token);
        public void StopSceneMusic(float fadeSeconds = 0f) => _inner.StopSceneMusic(fadeSeconds);
        public void PlayPostBattleSting(UnityEngine.Object soundEvent, float volumeScale = 1f) => _inner.PlayPostBattleSting(soundEvent, volumeScale);
        public void FadeOutPostBattleSting(float fadeSeconds) => _inner.FadeOutPostBattleSting(fadeSeconds);
    }

    private static void WatchDisplayAp()
    {
        CombatState state = _controller != null ? _controller.State : null;
        if (state == null)
            return;
        foreach (TeamState team in new[] { state.team0, state.team1 })
        {
            if (team?.chainlings == null)
                continue;
            foreach (ChainlingInstance c in team.chainlings)
            {
                if (c == null)
                    continue;
                if (LastDisplayAp.TryGetValue(c.instanceId, out int last) && last != c.displayAP)
                {
                    Note($"displayAP team {team.teamIndex} {c.displayName} ({c.instanceId}) {last} -> {c.displayAP}");
                    if (last - c.displayAP >= 2)
                        PendingShots.Add((Time.time + 0.2f, $"ap_drop_t{team.teamIndex}_{Sanitize(c.displayName)}"));
                }

                LastDisplayAp[c.instanceId] = c.displayAP;
            }
        }
    }

    private static void TakeDueShots()
    {
        for (int i = PendingShots.Count - 1; i >= 0; i--)
        {
            if (Time.time < PendingShots[i].due)
                continue;
            string label = PendingShots[i].label;
            PendingShots.RemoveAt(i);
            if (_camera == null || string.IsNullOrEmpty(_shotDir))
                continue;
            _shots++;
            string file = Path.Combine(_shotDir, $"w{_shots:00}_{label}.png");
            Texture2D tex = Render(_camera);
            File.WriteAllBytes(file, tex.EncodeToPNG());
            UnityEngine.Object.DestroyImmediate(tex);
            Note("shot " + Path.GetFileName(file));
        }
    }

    private static Texture2D Render(Camera cam)
    {
        RenderTexture old = cam.targetTexture;
        var rt = new RenderTexture(1280, 720, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
        try
        {
            cam.targetTexture = rt;
            cam.Render();
            RenderTexture.active = rt;
            var tex = new Texture2D(1280, 720, TextureFormat.RGBA32, false, false);
            tex.ReadPixels(new Rect(0, 0, 1280, 720), 0, 0);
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

    private static string Sanitize(string s)
    {
        var sb = new StringBuilder();
        foreach (char ch in s ?? "none")
            sb.Append(char.IsLetterOrDigit(ch) ? ch : '_');
        return sb.ToString();
    }

    private static float Age(CombatMoveVFX vfx) => vfx != null && Elapsed != null ? (float)Elapsed.GetValue(vfx) : -1f;

    private static void Note(string line)
    {
        Log.AppendLine($"[{Time.time:0.000}] {line}");
        Directory.CreateDirectory("Temp");
        File.WriteAllText(LogPath, Log.ToString());
    }
}
