using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Chainbound.Combat
{
    /// <summary>Runtime switches a settings menu can flip. Both default off.</summary>
    public static class CombatCinematicsSettings
    {
        /// <summary>No camera push, punch, kick or hit-stop.</summary>
        public static bool ReduceMotion;

        /// <summary>No full-screen flash, signal tears or light flashes.</summary>
        public static bool ReduceFlashes;
    }

    /// <summary>
    /// Turns the presenter's <see cref="CombatCinematicBeat"/>s into layered battle cinematics, tuned by a
    /// <see cref="CombatCinematicsProfileSO"/>:
    /// <list type="bullet">
    /// <item>camera push on wind-up, field-of-view punch and pan on hits, a directional kick along the hit, applied at
    /// render time (begin/endCameraRendering) so the camera controller is never fought;</item>
    /// <item>hit-stop (a brief time-scale dip) and a slow-motion knockout;</item>
    /// <item>the pixel screen pass: focus lines, dithered flash, tinted vignette, signal tears;</item>
    /// <item>lens and chromatic punches on a combat-owned volume;</item>
    /// <item>type-coloured point light flashes on the stage, pixel particle bursts, background dim spikes;</item>
    /// <item>the scene half of the victory celebration (hops, fireworks, hero push, warm light).</item>
    /// </list>
    /// All timing runs on unscaled time so the hit-stop never stalls the director.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class CombatCinematicsDirector : MonoBehaviour
    {
        private const string VolumeLayerName = "Volume";
        private const float VolumePriority = 110f;

        private static readonly int FxGridId = Shader.PropertyToID("_FxGrid");
        private static readonly int FxCenterId = Shader.PropertyToID("_FxCenter");
        private static readonly int LinesEdgeId = Shader.PropertyToID("_LinesEdge");
        private static readonly int LinesCoreId = Shader.PropertyToID("_LinesCore");
        private static readonly int FlashId = Shader.PropertyToID("_Flash");
        private static readonly int VignetteId = Shader.PropertyToID("_Vignette");
        private static readonly int TearAId = Shader.PropertyToID("_TearA");
        private static readonly int TearBId = Shader.PropertyToID("_TearB");

        [SerializeField] private CombatCinematicsProfileSO profile;

        private struct Envelope
        {
            public float start;
            public float attack;
            public float hold;
            public float release;
            public float peak;

            public static Envelope Make(float now, float peak, float attack, float hold, float release)
            {
                return new Envelope
                {
                    start = now,
                    peak = Mathf.Max(0f, peak),
                    attack = Mathf.Max(0f, attack),
                    hold = Mathf.Max(0f, hold),
                    release = Mathf.Max(0.0001f, release),
                };
            }

            public bool IsActive(float now) => peak > 0f && now < start + attack + hold + release;

            public float Evaluate(float now)
            {
                if (peak <= 0f)
                    return 0f;
                float t = now - start;
                if (t < 0f)
                    return 0f;
                if (t < attack)
                {
                    float x = t / attack;
                    return peak * x * x * (3f - 2f * x);
                }

                t -= attack;
                if (t < hold)
                    return peak;
                t -= hold;
                if (t < release)
                {
                    float x = 1f - t / release;
                    return peak * x * x;
                }

                return 0f;
            }
        }

        private sealed class CinematicLight
        {
            public Light light;
            public Envelope envelope;
        }

        private struct Hop
        {
            public Transform transform;
            public Vector3 basePosition;
            public float start;
        }

        private struct CameraRestore
        {
            public float fieldOfView;
            public Vector3 position;
        }

        private Combat2BattlefieldPresenter _presenter;
        private Camera _camera;
        private Material _screenMaterial;
        private CombatScreenFxPass _screenPass;
        private CombatCinematicParticles _particles;
        private readonly CinematicLight[] _lights = new CinematicLight[2];
        private int _nextLight;
        private Volume _volume;
        private VolumeProfile _volumeProfile;
        private LensDistortion _lens;
        private ChromaticAberration _chromatic;
        private CombatBackgroundDimController _dim;

        private Envelope _castPush;
        private Envelope _castPan;
        private Envelope _hitPunch;
        private Envelope _hitPan;
        private Envelope _kick;
        private Envelope _lines;
        private Envelope _flash;
        private Envelope _vignette;
        private Envelope _tear;
        private Envelope _lensPunch;
        private Envelope _chromaPunch;
        private Vector3 _castPanPoint;
        private Vector3 _hitPanPoint;
        private Vector3 _kickDirection;
        private Vector3 _linesPoint;
        private float _kickFrequency = 24f;
        private Color _linesEdge = Color.white;
        private Color _linesCore = Color.white;
        private Color _flashColour = Color.white;
        private Color _vignetteColour = Color.black;
        private Color _tearA = Color.white;
        private Color _tearB = Color.white;
        private float _linesSeed;
        private float _tearSeed;
        private float _nextFlickerTime;

        private bool _hitStopActive;
        private float _hitStopEnd;
        private float _restoreTimeScale = 1f;
        private float _appliedTimeScale = 1f;

        private bool _victoryActive;
        private float _victoryPush;
        private float _victoryPushTarget;
        private float _victoryPan;
        private float _victoryPanTarget;
        private Vector3 _victoryPoint;
        private float _nextVictoryBeat;
        private CinematicLight _victoryLight;
        private readonly List<Combat2ChainlingView> _winners = new List<Combat2ChainlingView>();
        private readonly List<Hop> _hops = new List<Hop>();

        private Vector3 _frameOffset;
        private float _frameFovScale = 1f;
        private bool _screenActive;
        private readonly Dictionary<Camera, CameraRestore> _restore = new Dictionary<Camera, CameraRestore>();

        public CombatCinematicsProfileSO Profile => profile;
        public bool IsVictoryActive => _victoryActive;
        public bool IsHitStopActive => _hitStopActive;

        private bool Enabled => profile != null && profile.cinematicsEnabled;
        private bool MotionAllowed => Enabled && profile.cameraMotion && !CombatCinematicsSettings.ReduceMotion;
        private bool ScreenAllowed => Enabled && profile.screenEffects;
        private bool FlashesAllowed => !CombatCinematicsSettings.ReduceFlashes;
        private bool VolumeAllowed => Enabled && profile.volumePunches;
        private bool LightsAllowed => Enabled && profile.lights && !CombatCinematicsSettings.ReduceFlashes;
        private bool ParticlesAllowed => Enabled && profile.particles;

        /// <summary>Finds the director on the presenter or adds one, and binds it.</summary>
        public static CombatCinematicsDirector FindOrCreate(Combat2BattlefieldPresenter presenter, CombatCinematicsProfileSO cinematicsProfile)
        {
            if (presenter == null)
                return null;

            CombatCinematicsDirector director = presenter.GetComponent<CombatCinematicsDirector>();
            if (director == null)
                director = presenter.gameObject.AddComponent<CombatCinematicsDirector>();
            director._presenter = presenter;
            if (cinematicsProfile != null && director.profile != cinematicsProfile)
                director.SetProfile(cinematicsProfile);
            director.EnsureDim();
            return director;
        }

        public void SetProfile(CombatCinematicsProfileSO value)
        {
            profile = value;
            if (_particles != null)
            {
                _particles.Dispose();
                _particles = null;
            }

            _screenPass = null;
            if (_screenMaterial != null)
            {
                Destroy(_screenMaterial);
                _screenMaterial = null;
            }

            EnsureDim();
        }

        // ----------------------------------------------------------------- beats

        public void Play(in CombatCinematicBeat beat)
        {
            if (!Enabled)
                return;

            switch (beat.kind)
            {
                case CombatCinematicBeatKind.MoveStart:
                    PlayCast(beat);
                    break;
                case CombatCinematicBeatKind.Release:
                    PlayRelease(beat);
                    break;
                case CombatCinematicBeatKind.Hit:
                    PlayHit(beat, profile.Hit(beat.weight), true, null);
                    break;
                case CombatCinematicBeatKind.Blocked:
                    PlayHit(beat, profile.blocked, false, "shards");
                    break;
                case CombatCinematicBeatKind.Miss:
                    PlayMiss(beat);
                    break;
                case CombatCinematicBeatKind.Support:
                    PlaySupport(beat);
                    break;
                case CombatCinematicBeatKind.KnockOut:
                    PlayKnockOut(beat);
                    break;
                case CombatCinematicBeatKind.BattleEnded:
                    ClearTransient();
                    break;
            }

            // Apply now, so a render later this frame (the impact spawn frame) already shows the beat.
            float now = Time.unscaledTime;
            TickLights(now);
            TickVolume(now);
            ComputeFrame(now);
        }

        private void PlayCast(in CombatCinematicBeat beat)
        {
            if (beat.source == null)
                return;

            float now = Time.unscaledTime;
            CombatCinematicsProfileSO.CastBeat cast = beat.damaging ? profile.Cast(beat.weight) : profile.castSupport;
            Vector3 source = BodyPoint(beat.source);
            Color typeColour = TypeColour(beat.type);

            if (MotionAllowed)
            {
                _castPush = Envelope.Make(now, 1f - cast.fovPush, cast.pushInSeconds, cast.pushHoldSeconds, cast.pushOutSeconds);
                _castPan = Envelope.Make(now, cast.panToSource, cast.pushInSeconds, cast.pushHoldSeconds, cast.pushOutSeconds);
                _castPanPoint = source;
            }

            if (ScreenAllowed)
            {
                if (cast.focusLines > 0f)
                    StartLines(now, source, cast.focusLines, cast.focusLinesSeconds, typeColour);
                if (cast.vignette > 0f)
                {
                    _vignette = Envelope.Make(now, cast.vignette, 0.15f, Mathf.Max(0f, cast.vignetteSeconds - 0.45f), 0.3f);
                    _vignetteColour = DarkColour(beat.type);
                }
            }

            if (VolumeAllowed && cast.chromatic > 0f)
                _chromaPunch = Envelope.Make(now, cast.chromatic, 0.15f, cast.pushHoldSeconds, 0.3f);

            if (cast.dimSpike > 0f && _dim != null)
                _dim.Spike(cast.dimSpike, cast.dimSpikeSeconds);

            if (cast.glowIntensity > 0f)
            {
                FlashLight(LightPoint(source), typeColour, cast.glowIntensity, cast.glowRange,
                    cast.glowSeconds * 0.35f, cast.glowSeconds * 0.3f, cast.glowSeconds * 0.35f);
            }

            if (ParticlesAllowed && cast.motes > 0)
            {
                EnsureParticles();
                if (beat.damaging)
                    _particles.Converge("glints", TowardCamera(source), cast.motes, 2.4f, 0.55f);
                else
                    _particles.Rise("glints", TowardCamera(source - Vector3.up * 1.2f), cast.motes, 1.1f, 2.6f, 0.8f);
            }
        }

        private void PlayRelease(in CombatCinematicBeat beat)
        {
            float now = Time.unscaledTime;
            Vector3 source = BodyPoint(beat.source);
            Vector3 target = beat.target != null ? BodyPoint(beat.target) : source + ResolveCameraRight();
            if (MotionAllowed && profile.releaseKick > 0f)
            {
                _kick = Envelope.Make(now, profile.releaseKick, 0f, 0f, 0.16f);
                _kickDirection = source - target;
                _kickFrequency = 30f;
            }

            if (ScreenAllowed && beat.weight == CombatCinematicWeight.Signature && profile.releaseFocusLinesSignature > 0f)
                StartLines(now, source, profile.releaseFocusLinesSignature, 0.12f, TypeColour(beat.type));
        }

        private void PlayHit(in CombatCinematicBeat beat, CombatCinematicsProfileSO.HitBeat hit, bool allowCritical, string bitsSheet)
        {
            if (beat.target == null || hit == null)
                return;

            float now = Time.unscaledTime;
            bool critical = allowCritical && beat.critical;
            float strength = 1f + Mathf.Clamp01(beat.damageShare) * profile.damageShareBonus + (beat.knockOut ? 0.25f : 0f);
            Vector3 target = BodyPoint(beat.target);
            Vector3 source = beat.source != null ? BodyPoint(beat.source) : target - ResolveCameraRight();
            Vector3 direction = target - source;
            direction.y = 0f;
            Color typeColour = TypeColour(beat.type);

            BeginHitStop(hit.hitStopSeconds + (critical ? profile.critExtraHitStop : 0f), hit.hitStopTimeScale);

            if (MotionAllowed)
            {
                float fov = hit.fovPunch * (critical ? profile.critFovScale : 1f);
                float punch = Mathf.Clamp((1f - fov) * strength, 0f, 0.3f);
                _hitPunch = Envelope.Make(now, punch, hit.punchInSeconds, 0.02f, hit.punchOutSeconds);
                _hitPan = Envelope.Make(now, hit.panToTarget, hit.punchInSeconds, 0.04f, hit.punchOutSeconds);
                _hitPanPoint = target;
                if (hit.kick > 0f)
                {
                    _kick = Envelope.Make(now, hit.kick * strength, 0f, 0f, hit.kickSeconds);
                    _kickDirection = direction;
                    _kickFrequency = hit.kickFrequency;
                }
            }

            if (ScreenAllowed)
            {
                float lines = Mathf.Clamp01(hit.focusLines + (critical ? 0.2f : 0f));
                if (lines > 0f)
                    StartLines(now, target, lines, hit.focusLinesSeconds, typeColour);

                float flash = Mathf.Clamp01(hit.flash + (critical ? profile.critExtraFlash : 0f));
                if (flash > 0f && FlashesAllowed)
                {
                    _flash = Envelope.Make(now, flash, 0f, hit.flashSeconds, 0.03f);
                    _flashColour = critical ? PaleColour(beat.type) : Color.white;
                }

                float tear = Mathf.Max(hit.signalTear, critical ? profile.critSignalTear : 0f);
                if (tear > 0f && FlashesAllowed)
                {
                    _tear = Envelope.Make(now, tear, 0f, hit.signalTearSeconds, 0.04f);
                    _tearA = typeColour;
                    _tearB = Color.white;
                }
            }

            if (VolumeAllowed)
            {
                if (hit.lensPunch > 0f)
                    _lensPunch = Envelope.Make(now, Mathf.Clamp01(hit.lensPunch * strength), 0.03f, 0.02f, hit.lensSeconds);
                if (hit.chromaticPunch > 0f)
                    _chromaPunch = Envelope.Make(now, Mathf.Clamp01(hit.chromaticPunch * strength), 0.02f, 0.03f, hit.lensSeconds);
            }

            if (hit.dimSpike > 0f && _dim != null)
                _dim.Spike(hit.dimSpike, hit.dimSpikeSeconds);

            FlashLight(LightPoint(target), typeColour, hit.lightIntensity * strength * (critical ? 1.3f : 1f), hit.lightRange,
                0.02f, hit.lightSeconds * 0.3f, hit.lightSeconds * 0.7f);

            if (ParticlesAllowed)
            {
                EnsureParticles();
                float scale = (critical ? profile.critParticleScale : 1f) * strength;
                Vector3 at = TowardCamera(target);
                Vector3 away = direction.sqrMagnitude > 0.0001f ? direction.normalized + Vector3.up * 0.35f : Vector3.up;
                _particles.Burst("sparks", at, away, 80f, Mathf.RoundToInt(hit.sparks * scale), 6f, 11f, 0.25f, 0.5f);
                string sheet = bitsSheet ?? CombatCinematicsProfileSO.TypeSheet(beat.type);
                _particles.Burst(sheet, at, Vector3.up + away * 0.5f, 140f, Mathf.RoundToInt(hit.typeBits * scale), 2f, 5f, 0.45f, 0.85f);
                if (hit.dust > 0)
                    _particles.GroundRing("dust", TowardCamera(FeetPoint(beat.target)), hit.dust, 2.6f, 0.55f);
            }
        }

        private void PlayKnockOut(in CombatCinematicBeat beat)
        {
            PlayHit(beat, profile.knockOut, false, "shards");
            if (ParticlesAllowed && beat.target != null)
            {
                EnsureParticles();
                _particles.Rise("glints", TowardCamera(FeetPoint(beat.target)), 10, 1.2f, 3.2f, 1.1f);
            }
        }

        private void PlayMiss(in CombatCinematicBeat beat)
        {
            if (!MotionAllowed || beat.target == null)
                return;

            float now = Time.unscaledTime;
            _hitPan = Envelope.Make(now, 0.03f, 0.08f, 0.05f, 0.3f);
            _hitPanPoint = BodyPoint(beat.target);
        }

        private void PlaySupport(in CombatCinematicBeat beat)
        {
            if (beat.target == null)
                return;

            Vector3 point = BodyPoint(beat.target);
            Color colour = TypeColour(beat.type);
            FlashLight(LightPoint(point), colour, profile.supportGlowIntensity, 5f, 0.15f, 0.2f, 0.45f);
            if (ParticlesAllowed && profile.supportMotes > 0)
            {
                EnsureParticles();
                _particles.Rise("glints", TowardCamera(FeetPoint(beat.target)), profile.supportMotes, 1.1f, 2.8f, 0.9f);
            }
        }

        private void StartLines(float now, Vector3 point, float intensity, float seconds, Color edge)
        {
            _lines = Envelope.Make(now, intensity, 0f, seconds * 0.45f, seconds * 0.55f);
            _linesPoint = point;
            _linesEdge = edge;
            _linesCore = Color.white;
            _nextFlickerTime = 0f;
        }

        // ----------------------------------------------------------------- victory (scene half)

        /// <summary>Starts the looping victory beats on the winning Chainlings: staggered hops, fireworks,
        /// rising glints, a slow hero push toward them, a warm light and a deeper background dim.</summary>
        public void BeginVictory(IReadOnlyList<Combat2ChainlingView> winners)
        {
            EndVictory();
            if (!Enabled || winners == null)
                return;

            _winners.Clear();
            Vector3 sum = Vector3.zero;
            for (int i = 0; i < winners.Count; i++)
            {
                Combat2ChainlingView view = winners[i];
                if (view == null || !view.gameObject.activeInHierarchy)
                    continue;
                _winners.Add(view);
                sum += BodyPoint(view);
            }

            Debug.Log($"[CombatCinematics] victory: {_winners.Count} of {winners.Count} winners in view");
            if (_winners.Count == 0)
                return;

            CombatCinematicsProfileSO.VictorySettings victory = profile.victory;
            float now = Time.unscaledTime;
            _victoryActive = true;
            _victoryPoint = sum / _winners.Count;
            _nextVictoryBeat = now + 0.15f;
            _victoryPushTarget = MotionAllowed ? 1f - victory.fovPush : 0f;
            _victoryPanTarget = MotionAllowed ? victory.panToWinners : 0f;
            if (_dim != null && profile.backgroundDim)
                _dim.SetOverride(victory.dim);

            if (LightsAllowed && victory.glowIntensity > 0f)
            {
                _victoryLight = AcquireLight();
                _victoryLight.light.transform.position = LightPoint(_victoryPoint) + Vector3.up * 1.5f;
                _victoryLight.light.color = new Color32(0xff, 0xd5, 0x41, 0xff);
                _victoryLight.light.range = victory.glowRange;
                _victoryLight.envelope = Envelope.Make(now, victory.glowIntensity, 0.6f, 100000f, 0.5f);
                _victoryLight.light.enabled = true;
            }

            for (int i = 0; i < _winners.Count; i++)
            {
                Transform hopTransform = HopTransform(_winners[i]);
                if (hopTransform != null)
                    _hops.Add(new Hop { transform = hopTransform, basePosition = hopTransform.localPosition, start = -1f });
            }
        }

        public void EndVictory()
        {
            for (int i = 0; i < _hops.Count; i++)
            {
                if (_hops[i].transform != null)
                    _hops[i].transform.localPosition = _hops[i].basePosition;
            }

            _hops.Clear();
            _winners.Clear();
            _victoryPushTarget = 0f;
            _victoryPanTarget = 0f;
            if (_victoryLight != null)
            {
                float now = Time.unscaledTime;
                _victoryLight.envelope = Envelope.Make(now, _victoryLight.envelope.Evaluate(now), 0f, 0f, 0.5f);
                _victoryLight = null;
            }

            if (_victoryActive && _dim != null)
                _dim.ClearOverride();
            _victoryActive = false;
        }

        private void TickVictory(float now)
        {
            if (profile == null)
                return;

            CombatCinematicsProfileSO.VictorySettings victory = profile.victory;
            float rate = Time.unscaledDeltaTime / Mathf.Max(0.05f, victory.pushSeconds);
            _victoryPush = Mathf.MoveTowards(_victoryPush, _victoryPushTarget, rate * Mathf.Max(0.02f, 1f - victory.fovPush));
            _victoryPan = Mathf.MoveTowards(_victoryPan, _victoryPanTarget, rate * Mathf.Max(0.02f, victory.panToWinners));

            if (!_victoryActive)
                return;

            if (now >= _nextVictoryBeat)
            {
                VictoryBeat(now, victory);
                _nextVictoryBeat = now + victory.loopSeconds;
            }

            for (int i = 0; i < _hops.Count; i++)
            {
                Hop hop = _hops[i];
                if (hop.transform == null || hop.start < 0f)
                    continue;
                float t = (now - hop.start) / Mathf.Max(0.05f, victory.hopSeconds);
                float lift = t > 0f && t < 1f ? victory.hopHeight * 4f * t * (1f - t) : 0f;
                hop.transform.localPosition = hop.basePosition + Vector3.up * lift;
            }
        }

        private void VictoryBeat(float now, CombatCinematicsProfileSO.VictorySettings victory)
        {
            for (int i = 0; i < _hops.Count; i++)
            {
                Hop hop = _hops[i];
                hop.start = now + i * victory.hopStagger;
                _hops[i] = hop;
            }

            if (!ParticlesAllowed)
                return;

            EnsureParticles();
            Camera cam = ResolveCamera();
            float depth = cam != null ? Mathf.Max(4f, Vector3.Distance(cam.transform.position, _victoryPoint)) : 10f;
            float side = Random.value < 0.5f ? 0.28f : 0.72f;
            for (int i = 0; i < 2; i++)
            {
                // Fixed screen spots (upper left and upper right) at the winners depth, so they are always in view.
                Vector3 sky = cam != null
                    ? cam.ViewportToWorldPoint(new Vector3(side + Random.Range(-0.06f, 0.06f), Random.Range(0.66f, 0.78f), depth))
                    : _victoryPoint + Vector3.up * 4f;
                _particles.Burst("sparks", sky, Vector3.zero, 360f, victory.fireworkSparks, 4f, 7.5f, 0.7f, 1.1f, 1.5f);
                _particles.Burst("glints", sky, Vector3.zero, 360f, 10, 1.5f, 3.5f, 0.8f, 1.2f, 1.5f);
                side = 1f - side;
            }

            for (int i = 0; i < _winners.Count; i++)
            {
                if (_winners[i] != null)
                    _particles.Rise("glints", TowardCamera(FeetPoint(_winners[i])), victory.risingGlints, 1.2f, 2.4f, 1.1f);
            }
        }

        private static Transform HopTransform(Combat2ChainlingView view)
        {
            if (view == null)
                return null;
            if (view.Visual != null)
                return view.Visual.transform;
            return view.VisualRootTransform;
        }

        // ----------------------------------------------------------------- lifecycle

        private void OnEnable()
        {
            RenderPipelineManager.beginCameraRendering += OnBeginCameraRendering;
            RenderPipelineManager.endCameraRendering += OnEndCameraRendering;
        }

        private void OnDisable()
        {
            RenderPipelineManager.beginCameraRendering -= OnBeginCameraRendering;
            RenderPipelineManager.endCameraRendering -= OnEndCameraRendering;
            ClearAll();
        }

        private void OnDestroy()
        {
            if (_particles != null)
                _particles.Dispose();
            _particles = null;
            if (_volume != null)
                Destroy(_volume.gameObject);
            if (_volumeProfile != null)
                Destroy(_volumeProfile);
            if (_screenMaterial != null)
                Destroy(_screenMaterial);
            for (int i = 0; i < _lights.Length; i++)
            {
                if (_lights[i] != null && _lights[i].light != null)
                    Destroy(_lights[i].light.gameObject);
                _lights[i] = null;
            }
        }

        /// <summary>Stops every effect at once and restores the time scale (battle teardown).</summary>
        public void ClearAll()
        {
            EndVictory();
            ClearTransient();
            _victoryPush = 0f;
            _victoryPan = 0f;
            RestoreCameras();
        }

        private void ClearTransient()
        {
            _castPush = default;
            _castPan = default;
            _hitPunch = default;
            _hitPan = default;
            _kick = default;
            _lines = default;
            _flash = default;
            _vignette = default;
            _tear = default;
            _lensPunch = default;
            _chromaPunch = default;
            EndHitStop();
            for (int i = 0; i < _lights.Length; i++)
            {
                if (_lights[i] == null || _lights[i] == _victoryLight)
                    continue;
                _lights[i].envelope = default;
                if (_lights[i].light != null)
                    _lights[i].light.enabled = false;
            }

            if (_volume != null)
                _volume.weight = 0f;
            _particles?.Clear();
            _screenActive = false;
            _frameOffset = Vector3.zero;
            _frameFovScale = 1f;
        }

        private void Update()
        {
            RestoreCameras();
            float now = Time.unscaledTime;
            TickHitStop(now);
            TickFlicker(now);
            TickLights(now);
            TickVolume(now);
            TickVictory(now);
            ComputeFrame(now);
        }

        // ----------------------------------------------------------------- time

        private void BeginHitStop(float seconds, float scale)
        {
            if (!MotionAllowed || !profile.hitStop || seconds <= 0f || Time.timeScale <= 0f)
                return;

            float now = Time.unscaledTime;
            if (!_hitStopActive)
            {
                _restoreTimeScale = Time.timeScale;
                _appliedTimeScale = _restoreTimeScale;
                _hitStopActive = true;
            }

            _appliedTimeScale = Mathf.Min(_appliedTimeScale, _restoreTimeScale * Mathf.Clamp(scale, 0.01f, 1f));
            Time.timeScale = _appliedTimeScale;
            _hitStopEnd = Mathf.Max(_hitStopEnd, now + seconds);
        }

        private void TickHitStop(float now)
        {
            if (_hitStopActive && now >= _hitStopEnd)
                EndHitStop();
        }

        private void EndHitStop()
        {
            if (!_hitStopActive)
                return;

            // Leave the time scale alone if something else (a pause menu) changed it meanwhile.
            if (Mathf.Approximately(Time.timeScale, _appliedTimeScale))
                Time.timeScale = _restoreTimeScale;
            _hitStopActive = false;
            _hitStopEnd = 0f;
        }

        // ----------------------------------------------------------------- camera

        private void ComputeFrame(float now)
        {
            Camera cam = ResolveCamera();
            _frameFovScale = 1f;
            _frameOffset = Vector3.zero;
            if (cam != null && Enabled)
            {
                Transform t = cam.transform;
                Vector3 position = t.position;
                Vector3 forward = t.forward;
                if (MotionAllowed || _victoryPush > 0f)
                {
                    float push = Mathf.Max(Mathf.Max(_castPush.Evaluate(now), _hitPunch.Evaluate(now)), _victoryPush);
                    _frameFovScale = 1f - Mathf.Clamp(push, 0f, 0.3f);
                    _frameOffset += Pan(position, forward, _castPanPoint, _castPan.Evaluate(now));
                    _frameOffset += Pan(position, forward, _hitPanPoint, _hitPan.Evaluate(now));
                    _frameOffset += Pan(position, forward, _victoryPoint, _victoryPan);

                    float kick = _kick.Evaluate(now);
                    if (kick > 0f)
                    {
                        float time = now - _kick.start;
                        Vector3 along = Vector3.ProjectOnPlane(_kickDirection, forward);
                        if (along.sqrMagnitude < 0.0001f)
                            along = t.right;
                        along.Normalize();
                        Vector3 side = Vector3.Cross(forward, along).normalized;
                        float phase = time * _kickFrequency * Mathf.PI * 2f;
                        _frameOffset += along * (kick * Mathf.Cos(phase)) + side * (kick * 0.35f * Mathf.Sin(phase * 1.7f + 1.3f));
                    }
                }
            }

            _screenActive = ScreenAllowed && cam != null &&
                            (_lines.IsActive(now) || _flash.IsActive(now) || _vignette.IsActive(now) || _tear.IsActive(now));
            if (_screenActive)
                UpdateScreenProperties(now, cam);
        }

        private static Vector3 Pan(Vector3 cameraPosition, Vector3 forward, Vector3 point, float amount)
        {
            if (amount <= 0f)
                return Vector3.zero;
            return Vector3.ProjectOnPlane(point - cameraPosition, forward) * amount;
        }

        private void OnBeginCameraRendering(ScriptableRenderContext context, Camera cam)
        {
            Camera combat = ResolveCamera();
            if (cam == null || combat == null)
                return;

            bool isBase = cam == combat;
            if (!isBase && !IsInStack(combat, cam))
                return;

            // A render that began without ending (a skipped camera) must not block the next frames.
            if (_restore.TryGetValue(cam, out CameraRestore stale))
            {
                cam.fieldOfView = stale.fieldOfView;
                cam.transform.position = stale.position;
                _restore.Remove(cam);
            }

            bool moves = !Mathf.Approximately(_frameFovScale, 1f) || _frameOffset.sqrMagnitude > 1e-8f;
            if (moves && !cam.orthographic)
            {
                _restore[cam] = new CameraRestore { fieldOfView = cam.fieldOfView, position = cam.transform.position };
                cam.fieldOfView = Mathf.Clamp(cam.fieldOfView * _frameFovScale, 5f, 170f);
                cam.transform.position += _frameOffset;
            }

            if (isBase && _screenActive && EnsureScreenPass())
            {
                UniversalAdditionalCameraData data = cam.GetUniversalAdditionalCameraData();
                if (data != null && data.scriptableRenderer != null)
                    data.scriptableRenderer.EnqueuePass(_screenPass);
            }
        }

        private void OnEndCameraRendering(ScriptableRenderContext context, Camera cam)
        {
            if (cam == null || !_restore.TryGetValue(cam, out CameraRestore restore))
                return;

            _restore.Remove(cam);
            cam.fieldOfView = restore.fieldOfView;
            cam.transform.position = restore.position;
        }

        private void RestoreCameras()
        {
            if (_restore.Count == 0)
                return;

            foreach (KeyValuePair<Camera, CameraRestore> entry in _restore)
            {
                if (entry.Key == null)
                    continue;
                entry.Key.fieldOfView = entry.Value.fieldOfView;
                entry.Key.transform.position = entry.Value.position;
            }

            _restore.Clear();
        }

        private static bool IsInStack(Camera baseCamera, Camera cam)
        {
            UniversalAdditionalCameraData data = baseCamera.GetUniversalAdditionalCameraData();
            if (data == null || data.cameraStack == null)
                return false;
            return data.cameraStack.Contains(cam);
        }

        private Camera ResolveCamera()
        {
            if (_camera != null && _camera.isActiveAndEnabled)
                return _camera;
            _camera = _presenter != null ? _presenter.PresentationCamera : Camera.main;
            return _camera;
        }

        private Vector3 ResolveCameraRight()
        {
            Camera cam = ResolveCamera();
            return cam != null ? cam.transform.right : Vector3.right;
        }

        // ----------------------------------------------------------------- screen pass

        private bool EnsureScreenPass()
        {
            if (_screenPass != null)
                return true;
            Shader shader = profile != null ? profile.screenFxShader : null;
            if (shader == null)
                shader = Shader.Find("Hidden/Chainbound/CombatScreenFx");
            if (shader == null || !shader.isSupported)
                return false;

            _screenMaterial = new Material(shader) { hideFlags = HideFlags.HideAndDontSave };
            _screenPass = new CombatScreenFxPass(_screenMaterial);
            return true;
        }

        private void TickFlicker(float now)
        {
            if (now < _nextFlickerTime)
                return;

            float hz = profile != null ? Mathf.Max(1f, profile.focusLineFlickerHz) : 15f;
            _nextFlickerTime = now + 1f / hz;
            _linesSeed = Random.Range(0f, 1000f);
            _tearSeed = Random.Range(0f, 1000f);
        }

        private void UpdateScreenProperties(float now, Camera cam)
        {
            if (!EnsureScreenPass())
                return;

            MaterialPropertyBlock properties = _screenPass.Properties;
            float rows = Mathf.Max(60f, profile.artPixelRows);
            float pixel = Mathf.Max(1f, cam.pixelHeight / rows);
            properties.SetVector(FxGridId, new Vector4(pixel, cam.pixelWidth / (float)Mathf.Max(1, cam.pixelHeight), profile.flashRadius, 0f));
            Vector3 viewport = cam.WorldToViewportPoint(_linesPoint);
            Vector2 centre = viewport.z > 0f ? new Vector2(viewport.x, viewport.y) : new Vector2(0.5f, 0.5f);
            properties.SetVector(FxCenterId, new Vector4(centre.x, centre.y, profile.focusLineInner, profile.focusLineCount));
            properties.SetVector(LinesEdgeId, Linear(_linesEdge, _lines.Evaluate(now)));
            properties.SetVector(LinesCoreId, Linear(_linesCore, _linesSeed));
            properties.SetVector(FlashId, Linear(_flashColour, FlashesAllowed ? _flash.Evaluate(now) : 0f));
            properties.SetVector(VignetteId, Linear(_vignetteColour, _vignette.Evaluate(now)));
            properties.SetVector(TearAId, Linear(_tearA, FlashesAllowed ? _tear.Evaluate(now) : 0f));
            properties.SetVector(TearBId, Linear(_tearB, _tearSeed));
        }

        private static Vector4 Linear(Color colour, float w)
        {
            Color linear = colour.linear;
            return new Vector4(linear.r, linear.g, linear.b, w);
        }

        // ----------------------------------------------------------------- volume punches

        private void EnsureVolume()
        {
            if (_volume != null)
                return;

            var go = new GameObject("CombatCinematicVolume");
            go.transform.SetParent(transform, false);
            int layer = LayerMask.NameToLayer(VolumeLayerName);
            if (layer >= 0)
                go.layer = layer;
            _volume = go.AddComponent<Volume>();
            _volume.isGlobal = true;
            _volume.priority = VolumePriority;
            _volume.weight = 0f;
            _volumeProfile = ScriptableObject.CreateInstance<VolumeProfile>();
            _volumeProfile.name = "CombatCinematics (runtime)";
            _lens = _volumeProfile.Add<LensDistortion>(true);
            _lens.intensity.Override(0f);
            _lens.scale.Override(1f);
            _chromatic = _volumeProfile.Add<ChromaticAberration>(true);
            _chromatic.intensity.Override(0f);
            _volume.sharedProfile = _volumeProfile;
        }

        private void TickVolume(float now)
        {
            float lens = VolumeAllowed ? _lensPunch.Evaluate(now) : 0f;
            float chroma = VolumeAllowed ? _chromaPunch.Evaluate(now) : 0f;
            if (lens <= 0.0001f && chroma <= 0.0001f)
            {
                if (_volume != null)
                    _volume.weight = 0f;
                return;
            }

            EnsureVolume();
            _volume.weight = 1f;
            // Barrel bulge with a matching zoom so the frame edges stay filled.
            _lens.intensity.value = lens * 0.55f;
            _lens.scale.value = 1f + lens * 0.12f;
            _chromatic.intensity.value = Mathf.Clamp01(chroma);
        }

        // ----------------------------------------------------------------- lights

        private CinematicLight AcquireLight()
        {
            for (int i = 0; i < _lights.Length; i++)
            {
                if (_lights[i] == null || _lights[i].light == null)
                    _lights[i] = CreateLight(i);
            }

            for (int attempt = 0; attempt < _lights.Length; attempt++)
            {
                CinematicLight candidate = _lights[_nextLight];
                _nextLight = (_nextLight + 1) % _lights.Length;
                if (candidate != _victoryLight)
                    return candidate;
            }

            return _lights[0];
        }

        private CinematicLight CreateLight(int index)
        {
            var go = new GameObject("CombatCinematicLight_" + index);
            go.transform.SetParent(transform, false);
            var light = go.AddComponent<Light>();
            light.type = LightType.Point;
            light.shadows = LightShadows.None;
            light.renderMode = LightRenderMode.ForcePixel;
            light.intensity = 0f;
            light.range = 5f;
            light.enabled = false;
            return new CinematicLight { light = light };
        }

        private void FlashLight(Vector3 position, Color colour, float intensity, float range, float attack, float hold, float release)
        {
            if (!LightsAllowed || intensity <= 0f)
                return;

            CinematicLight cinematicLight = AcquireLight();
            cinematicLight.light.transform.position = position;
            cinematicLight.light.color = colour;
            cinematicLight.light.range = Mathf.Max(0.5f, range);
            cinematicLight.envelope = Envelope.Make(Time.unscaledTime, intensity, attack, hold, release);
            cinematicLight.light.intensity = 0f;
            cinematicLight.light.enabled = true;
        }

        private void TickLights(float now)
        {
            for (int i = 0; i < _lights.Length; i++)
            {
                CinematicLight cinematicLight = _lights[i];
                if (cinematicLight == null || cinematicLight.light == null)
                    continue;

                if (!cinematicLight.envelope.IsActive(now))
                {
                    if (cinematicLight.light.enabled)
                        cinematicLight.light.enabled = false;
                    continue;
                }

                cinematicLight.light.intensity = cinematicLight.envelope.Evaluate(now);
            }
        }

        // ----------------------------------------------------------------- dim, particles, helpers

        private void EnsureDim()
        {
            Camera cam = ResolveCamera();
            if (cam == null || profile == null)
                return;

            if (_dim == null)
            {
                _dim = cam.GetComponent<CombatBackgroundDimController>();
                if (_dim == null)
                    _dim = cam.gameObject.AddComponent<CombatBackgroundDimController>();
            }

            _dim.SetTargetCamera(cam);
            _dim.SetPresenter(_presenter);
            _dim.SetShader(profile.backgroundDimShader);
            if (profile.cinematicsEnabled && profile.backgroundDim)
                _dim.Configure(profile.dimMode, profile.dimConstant, profile.dimPulse);
            else
                _dim.Configure(CombatBackgroundDimController.DimMode.Off, 0f, 0f);
        }

        private void EnsureParticles()
        {
            if (_particles == null)
                _particles = new CombatCinematicParticles(transform, profile);
        }

        private Vector3 BodyPoint(Combat2ChainlingView view)
        {
            if (view == null)
                return Vector3.zero;
            Transform anchor = view.ImpactAnchor;
            Vector3 point = anchor != null ? anchor.position : view.transform.position;
            return point + Vector3.up * (profile != null ? profile.bodyHeight : 2f);
        }

        private static Vector3 FeetPoint(Combat2ChainlingView view)
        {
            if (view == null)
                return Vector3.zero;
            Transform anchor = view.ImpactAnchor;
            return anchor != null ? anchor.position : view.transform.position;
        }

        private Vector3 TowardCamera(Vector3 point)
        {
            Camera cam = ResolveCamera();
            if (cam == null || profile == null)
                return point;
            Vector3 toCamera = cam.transform.position - point;
            return toCamera.sqrMagnitude > 0.0001f ? point + toCamera.normalized * profile.towardCamera : point;
        }

        private Vector3 LightPoint(Vector3 body)
        {
            return TowardCamera(body) + Vector3.up * 0.5f;
        }

        private static Color TypeColour(ChainlingType type)
        {
            return type == ChainlingType.None ? Color.white : (Color)Resurrect64Palette.Snap(CombatTypeColors.GetDefault(type));
        }

        private static Color PaleColour(ChainlingType type)
        {
            return Resurrect64Palette.Snap(Color.Lerp(TypeColour(type), Color.white, 0.55f));
        }

        private static Color DarkColour(ChainlingType type)
        {
            Color baseColour = type == ChainlingType.None ? (Color)new Color32(0x2e, 0x22, 0x2f, 0xff) : TypeColour(type);
            return Resurrect64Palette.Snap(Color.Lerp(baseColour, Color.black, 0.7f));
        }
    }
}
