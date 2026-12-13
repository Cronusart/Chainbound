using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Chainbound.Combat
{
    /// <summary>
    /// Combat-scoped background dim: owns a global Volume carrying <see cref="CombatBackgroundDim"/> and
    /// injects <see cref="CombatBackgroundDimPass"/> into the combat camera only (beginCameraRendering +
    /// EnqueuePass), so the shared URP renderer assets stay untouched. The stage dims while Chainlings,
    /// walls and move VFX keep full contrast. Modes: a constant slight dim, a pulse that rises while the
    /// presenter is playing a move (its event queue is busy) and falls after the last outcome, or both.
    /// <see cref="CombatCinematicsDirector"/> adds the controller to the combat camera, configures it from the
    /// cinematics profile and pushes short spikes on casts and hits; the victory celebration holds an override.
    /// Other volumes (post-FX cue profiles) may also carry the override and fade it with their weights.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class CombatBackgroundDimController : MonoBehaviour
    {
        public enum DimMode
        {
            Off,
            Constant,
            MovePulse,
            ConstantPlusPulse,
        }

        private const string ShaderName = "Hidden/Chainbound/CombatBackgroundDim";
        private const string VolumeLayerName = "Volume";
        private const string KeepLayerName = "Chainling";

        [Header("Targets")]
        [Tooltip("Combat camera. Empty = Camera.main.")]
        [SerializeField] private Camera targetCamera;
        [Tooltip("Presenter whose event queue drives the per-move pulse. Empty = found in the scene.")]
        [SerializeField] private Combat2BattlefieldPresenter presenter;
        [Tooltip("Optional material using Hidden/Chainbound/CombatBackgroundDim. Empty = built from Dim Shader.")]
        [SerializeField] private Material dimMaterial;
        [Tooltip("Shader for the runtime material (keeps it in builds when referenced from the cinematics profile).")]
        [SerializeField] private Shader dimShader;
        [Tooltip("Layers redrawn after the dim so they keep full contrast (Chainling sprites).")]
        [SerializeField] private LayerMask keepUndimmedLayers;
        [SerializeField] private RenderPassEvent passEvent = RenderPassEvent.AfterRenderingSkybox;

        [Header("Dim")]
        [SerializeField] private DimMode mode = DimMode.ConstantPlusPulse;
        [Tooltip("Constant dim while combat is on screen.")]
        [Range(0f, 1f)] [SerializeField] private float constantIntensity = 0.18f;
        [Tooltip("Extra dim while a move is presented.")]
        [Range(0f, 1f)] [SerializeField] private float pulseIntensity = 0.22f;
        [Min(0f)] [SerializeField] private float pulseFadeInSeconds = 0.12f;
        [Min(0f)] [SerializeField] private float pulseFadeOutSeconds = 0.35f;
        [Tooltip("Seconds the presenter must stay idle before the pulse fades out (bridges gaps between events).")]
        [Min(0f)] [SerializeField] private float idleHoldSeconds = 0.2f;
        [SerializeField] private Color tint = new Color32(0x2e, 0x22, 0x2f, 0xff);
        [SerializeField] private float volumePriority = 90f;
        [Tooltip("Seconds an override (victory) takes to fade in or out.")]
        [Min(0f)] [SerializeField] private float overrideFadeSeconds = 0.4f;

        private CombatBackgroundDimPass _pass;
        private Material _runtimeMaterial;
        private Volume _volume;
        private VolumeProfile _profile;
        private CombatBackgroundDim _dim;
        private float _pulse;
        private float _idleTimer;
        private float _previewIntensity = -1f;
        private float _spikeAmount;
        private float _spikeStart;
        private float _spikeSeconds;
        private float _overrideTarget = -1f;
        private float _overrideBlend;
        private float _overrideLevel;

        public float CurrentIntensity => _volume != null ? _volume.weight : 0f;
        public DimMode Mode
        {
            get => mode;
            set => mode = value;
        }

        public void SetTargetCamera(Camera cameraOverride) => targetCamera = cameraOverride;

        public void SetPresenter(Combat2BattlefieldPresenter value)
        {
            if (value != null)
                presenter = value;
        }

        /// <summary>Uses <paramref name="shader"/> for the runtime dim material (null keeps the current one).</summary>
        public void SetShader(Shader shader)
        {
            if (shader == null || shader == dimShader)
                return;
            dimShader = shader;
            ReleasePass();
        }

        /// <summary>Renders with this intensity instead of the volume stack until cleared (A/B previews and
        /// tuning captures). The same frame can be rendered at several values because no volume blend is involved.</summary>
        public void SetPreviewIntensity(float intensity) => _previewIntensity = Mathf.Clamp01(intensity);

        public void ClearPreviewIntensity() => _previewIntensity = -1f;

        public void Configure(DimMode dimMode, float constant, float pulse)
        {
            mode = dimMode;
            constantIntensity = Mathf.Clamp01(constant);
            pulseIntensity = Mathf.Clamp01(pulse);
        }

        /// <summary>Adds <paramref name="amount"/> of dim on top of the mode for a moment (holds 30%, then fades).</summary>
        public void Spike(float amount, float seconds)
        {
            float now = Time.unscaledTime;
            _spikeAmount = Mathf.Max(CurrentSpike(now), Mathf.Clamp01(amount));
            _spikeStart = now;
            _spikeSeconds = Mathf.Max(0.01f, seconds);
        }

        /// <summary>Holds the dim at <paramref name="intensity"/> (fading to it) until <see cref="ClearOverride"/>.</summary>
        public void SetOverride(float intensity) => _overrideTarget = Mathf.Clamp01(intensity);

        public void ClearOverride() => _overrideTarget = -1f;

        private float CurrentSpike(float now)
        {
            if (_spikeAmount <= 0f)
                return 0f;
            float t = (now - _spikeStart) / _spikeSeconds;
            if (t >= 1f)
                return 0f;
            return t < 0.3f ? _spikeAmount : _spikeAmount * (1f - (t - 0.3f) / 0.7f);
        }

        private void OnEnable()
        {
            if (keepUndimmedLayers.value == 0)
            {
                int keep = LayerMask.NameToLayer(KeepLayerName);
                if (keep >= 0)
                    keepUndimmedLayers = 1 << keep;
            }

            EnsureVolume();
            RenderPipelineManager.beginCameraRendering += OnBeginCameraRendering;
        }

        private void OnDisable()
        {
            RenderPipelineManager.beginCameraRendering -= OnBeginCameraRendering;
            if (_volume != null)
                Destroy(_volume.gameObject);
            if (_profile != null)
                Destroy(_profile);
            ReleasePass();
            _volume = null;
            _profile = null;
            _dim = null;
        }

        private void ReleasePass()
        {
            if (_runtimeMaterial != null)
                Destroy(_runtimeMaterial);
            _runtimeMaterial = null;
            _pass = null;
        }

        private bool EnsurePass()
        {
            if (_pass != null)
                return true;

            Material material = dimMaterial;
            if (material == null)
            {
                Shader shader = dimShader != null ? dimShader : Shader.Find(ShaderName);
                if (shader == null || !shader.isSupported)
                    return false;
                _runtimeMaterial = new Material(shader) { hideFlags = HideFlags.HideAndDontSave };
                material = _runtimeMaterial;
            }

            _pass = new CombatBackgroundDimPass(material);
            return true;
        }

        private void EnsureVolume()
        {
            if (_volume != null)
                return;

            var go = new GameObject("CombatBackgroundDimVolume");
            go.transform.SetParent(transform, false);
            int layer = LayerMask.NameToLayer(VolumeLayerName);
            if (layer >= 0)
                go.layer = layer;
            _volume = go.AddComponent<Volume>();
            _volume.isGlobal = true;
            _volume.priority = volumePriority;
            _volume.weight = 0f;
            _profile = ScriptableObject.CreateInstance<VolumeProfile>();
            _profile.name = "CombatBackgroundDim (runtime)";
            _dim = _profile.Add<CombatBackgroundDim>(true);
            _dim.intensity.Override(1f);
            _dim.tint.Override(tint);
            _volume.sharedProfile = _profile;
        }

        private void Update()
        {
            if (presenter == null)
                presenter = FindFirstObjectByType<Combat2BattlefieldPresenter>();

            float now = Time.unscaledTime;
            float dt = Time.unscaledDeltaTime;
            bool busy = presenter != null && !presenter.IsEventQueueIdle;
            _idleTimer = busy ? 0f : _idleTimer + dt;
            bool pulseOn = busy || _idleTimer < idleHoldSeconds;
            float target = pulseOn ? 1f : 0f;
            float duration = pulseOn ? pulseFadeInSeconds : pulseFadeOutSeconds;
            _pulse = duration <= 0f ? target : Mathf.MoveTowards(_pulse, target, dt / duration);

            float constant = mode == DimMode.Constant || mode == DimMode.ConstantPlusPulse ? constantIntensity : 0f;
            float pulse = mode == DimMode.MovePulse || mode == DimMode.ConstantPlusPulse ? pulseIntensity * _pulse : 0f;
            float level = Mathf.Clamp01(constant + pulse + CurrentSpike(now));

            if (_overrideTarget >= 0f)
                _overrideLevel = _overrideTarget;
            float blendTarget = _overrideTarget >= 0f ? 1f : 0f;
            _overrideBlend = overrideFadeSeconds <= 0f
                ? blendTarget
                : Mathf.MoveTowards(_overrideBlend, blendTarget, dt / overrideFadeSeconds);
            level = Mathf.Lerp(level, _overrideLevel, _overrideBlend);

            if (_volume != null)
            {
                _volume.weight = level;
                _volume.priority = volumePriority;
            }

            if (_dim != null)
                _dim.tint.value = tint;
        }

        private void OnBeginCameraRendering(ScriptableRenderContext context, Camera cam)
        {
            if (cam == null)
                return;

            Camera combat = targetCamera != null ? targetCamera : Camera.main;
            if (cam != combat)
                return;

            Color multiplier;
            if (_previewIntensity >= 0f)
            {
                if (_previewIntensity <= 0.001f)
                    return;
                Color t = tint.linear;
                multiplier = new Color(Mathf.Lerp(1f, t.r, _previewIntensity), Mathf.Lerp(1f, t.g, _previewIntensity),
                    Mathf.Lerp(1f, t.b, _previewIntensity), 1f);
            }
            else
            {
                VolumeStack stack = VolumeManager.instance.stack;
                CombatBackgroundDim dim = stack != null ? stack.GetComponent<CombatBackgroundDim>() : null;
                if (dim == null || !dim.IsDimming)
                    return;
                multiplier = dim.ResolveMultiplier();
            }

            if (!EnsurePass())
                return;

            UniversalAdditionalCameraData data = cam.GetUniversalAdditionalCameraData();
            if (data == null || data.scriptableRenderer == null)
                return;

            _pass.Configure(multiplier, keepUndimmedLayers, passEvent);
            data.scriptableRenderer.EnqueuePass(_pass);
        }
    }
}
