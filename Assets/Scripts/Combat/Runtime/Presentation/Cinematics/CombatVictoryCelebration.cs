using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace Chainbound.Combat
{
    /// <summary>
    /// The looping celebration that plays with the post-battle VICTORY banner: pixel light rays and a glow circle
    /// turning behind the banner card (translucent, fading out from the centre along with their dither), the encounter
    /// banner's glint sweep across the card, twinkling glints around it and a little pop of the card on every beat.
    /// The scene half (winner hops, fireworks, a slow hero push, a warm light, a deeper background dim) runs in
    /// <see cref="CombatCinematicsDirector.BeginVictory"/> on the same loop. Everything is built at runtime under the
    /// banner surface and card and removed by <see cref="End"/>. Colours are Resurrect 64; timing is unscaled.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class CombatVictoryCelebration : MonoBehaviour
    {
        public const string RaysName = "VictoryRays";
        public const string GlintName = "VictoryGlint";
        public const string TwinklesName = "VictoryTwinkles";

        private const int TwinkleCount = 6;

        private static readonly int ColorAId = Shader.PropertyToID("_ColorA");
        private static readonly int ColorBId = Shader.PropertyToID("_ColorB");
        private static readonly int RaysId = Shader.PropertyToID("_Rays");
        private static readonly int SpinId = Shader.PropertyToID("_Spin");
        private static readonly int GridId = Shader.PropertyToID("_Grid");
        private static readonly int CenterId = Shader.PropertyToID("_Center");
        private static readonly int FadeId = Shader.PropertyToID("_Fade");
        private static readonly int IntensityId = Shader.PropertyToID("_Intensity");
        private static readonly int CardId = Shader.PropertyToID("_Card");
        private static readonly int OpacityId = Shader.PropertyToID("_Opacity");
        private static readonly int CoreOpacityId = Shader.PropertyToID("_CoreOpacity");
        private static readonly int OpacityFalloffId = Shader.PropertyToID("_OpacityFalloff");

        private sealed class Twinkle
        {
            public RectTransform rect;
            public float start;
            public float duration;
        }

        private CombatCinematicsDirector _director;
        private CombatCinematicsProfileSO _profile;
        private RectTransform _surface;
        private RectTransform _card;
        private Vector3 _cardRestScale = Vector3.one;
        private RawImage _rays;
        private Material _raysMaterial;
        private RectTransform _twinkleLayer;
        private Image _glint;
        private Sprite[] _glintFrames;
        private int _glintFrame = -1;
        private readonly List<Twinkle> _twinkles = new List<Twinkle>();
        private float _start;
        private float _nextBeat;
        private float _glintStart = -1f;
        private float _popStart = -1f;
        private float _pixel = 4f;

        /// <summary>
        /// Starts the celebration for <paramref name="winnerTeam"/>. Returns null when cinematics are off or the
        /// banner surface is missing.
        /// </summary>
        public static CombatVictoryCelebration Begin(
            RectTransform surface,
            RectTransform card,
            Combat2BattlefieldPresenter presenter,
            int winnerTeam)
        {
            CombatCinematicsDirector director = presenter != null ? presenter.GetComponent<CombatCinematicsDirector>() : null;
            CombatVictoryCelebration celebration = BeginOverlay(surface, card, director != null ? director.Profile : null);
            if (celebration == null)
                return null;

            celebration._director = director;
            if (presenter != null && winnerTeam >= 0)
            {
                var winners = new List<Combat2ChainlingView>(2);
                AddWinner(winners, presenter.GetSlotView(winnerTeam, 0));
                AddWinner(winners, presenter.GetSlotView(winnerTeam, 1));
                director.BeginVictory(winners);
            }

            return celebration;
        }

        /// <summary>
        /// Starts only the banner half (rays, glint sweep, twinkles, card pop) from <paramref name="profile"/>, with no
        /// scene half. Returns null when cinematics are off or the banner surface is missing.
        /// </summary>
        public static CombatVictoryCelebration BeginOverlay(
            RectTransform surface,
            RectTransform card,
            CombatCinematicsProfileSO profile)
        {
            if (surface == null || profile == null || !profile.cinematicsEnabled)
                return null;

            var go = new GameObject("VictoryCelebration", typeof(RectTransform));
            var root = (RectTransform)go.transform;
            root.SetParent(surface, false);
            root.SetAsFirstSibling();
            Stretch(root);
            var celebration = go.AddComponent<CombatVictoryCelebration>();
            celebration.Build(surface, card, profile);
            return celebration;
        }

        /// <summary>
        /// The glint sweep frame shown <paramref name="elapsed"/> seconds into a sweep played at <paramref name="fps"/>,
        /// or -1 before the sweep starts and once its last frame has played. Each sweep plays its frames once.
        /// </summary>
        public static int GlintFrameAt(float elapsed, float fps, int frameCount)
        {
            if (frameCount <= 0 || elapsed < 0f)
                return -1;

            int frame = Mathf.FloorToInt(elapsed * Mathf.Max(1f, fps));
            return frame < frameCount ? frame : -1;
        }

        /// <summary>Removes every celebration object and ends the scene half.</summary>
        public void End()
        {
            if (_director != null)
                _director.EndVictory();
            _director = null;
            if (_card != null)
                _card.localScale = _cardRestScale;
            ReleaseOverlay();
            Discard(gameObject);
        }

        private static void AddWinner(List<Combat2ChainlingView> winners, Combat2ChainlingView view)
        {
            // Any winner still on screen: slots can be unbound once the battle has ended.
            if (view != null && view.gameObject.activeInHierarchy)
                winners.Add(view);
        }

        private void Build(RectTransform surface, RectTransform card, CombatCinematicsProfileSO profile)
        {
            _surface = surface;
            _card = card;
            _profile = profile;
            _cardRestScale = card != null ? card.localScale : Vector3.one;
            _start = Time.unscaledTime;
            _nextBeat = _start + 0.1f;
            _pixel = Mathf.Max(1f, surface.rect.height / Mathf.Max(60f, profile.artPixelRows));

            BuildRays();
            BuildGlint();
            BuildTwinkles();
        }

        private void BuildRays()
        {
            if (_profile.victoryRaysShader == null || !_profile.victoryRaysShader.isSupported)
                return;

            CombatCinematicsProfileSO.VictorySettings victory = _profile.victory;
            _raysMaterial = new Material(_profile.victoryRaysShader) { hideFlags = HideFlags.HideAndDontSave };
            _raysMaterial.SetColor(ColorAId, Resurrect64Palette.Snap(new Color(1f, 0.83f, 0.25f)));
            _raysMaterial.SetColor(ColorBId, Resurrect64Palette.Snap(new Color(1f, 0.97f, 0.75f)));
            _raysMaterial.SetFloat(RaysId, Mathf.Max(4, victory.rayCount));
            _raysMaterial.SetFloat(SpinId, victory.raySpin);
            _raysMaterial.SetFloat(FadeId, 0.8f);
            _raysMaterial.SetFloat(IntensityId, 0f);
            _raysMaterial.SetFloat(OpacityId, victory.rayOpacity);
            _raysMaterial.SetFloat(CoreOpacityId, victory.glowCircleOpacity);
            _raysMaterial.SetFloat(OpacityFalloffId, victory.opacityFalloff);

            var go = new GameObject(RaysName, typeof(RectTransform));
            var rect = (RectTransform)go.transform;
            rect.SetParent(transform, false);
            Stretch(rect);
            _rays = go.AddComponent<RawImage>();
            _rays.texture = Texture2D.whiteTexture;
            _rays.material = _raysMaterial;
            _rays.raycastTarget = false;
        }

        /// <summary>
        /// The encounter banner's glint sweep, laid over the card art the way the intro's Intro_CardSweep is: first child
        /// of the card (over its art, under its title), stretched to the card and aspect-locked to the same 534x72
        /// canvas as the banner sprite, so every frame lines up with the band.
        /// </summary>
        private void BuildGlint()
        {
            _glintFrames = _profile.victoryGlintFrames;
            if (_card == null || _glintFrames == null || _glintFrames.Length == 0)
                return;

            var go = new GameObject(GlintName, typeof(RectTransform));
            var rect = (RectTransform)go.transform;
            rect.SetParent(_card, false);
            rect.SetAsFirstSibling();
            Stretch(rect);
            _glint = go.AddComponent<Image>();
            _glint.sprite = _glintFrames[0];
            _glint.preserveAspect = true;
            _glint.raycastTarget = false;
            _glint.enabled = false;
        }

        private void BuildTwinkles()
        {
            var go = new GameObject(TwinklesName, typeof(RectTransform));
            _twinkleLayer = (RectTransform)go.transform;
            _twinkleLayer.SetParent(_surface, false);
            _twinkleLayer.SetAsLastSibling();
            Stretch(_twinkleLayer);

            Texture2D glints = _profile.glintsTexture;
            int glintTiles = glints != null ? Mathf.Max(1, glints.width / Mathf.Max(1, glints.height)) : 1;
            for (int i = 0; i < TwinkleCount; i++)
            {
                RectTransform rect = NewImage(_twinkleLayer, "Twinkle", glints, out RawImage image);
                int tile = i % glintTiles;
                image.uvRect = new Rect(tile / (float)glintTiles, 0f, 1f / glintTiles, 1f);
                rect.sizeDelta = new Vector2(8f * _pixel, 8f * _pixel);
                rect.localScale = Vector3.zero;
                _twinkles.Add(new Twinkle { rect = rect, start = Time.unscaledTime + i * 0.23f, duration = 0.5f });
            }
        }

        private static RectTransform NewImage(Transform parent, string name, Texture texture, out RawImage image)
        {
            var go = new GameObject(name, typeof(RectTransform));
            var rect = (RectTransform)go.transform;
            rect.SetParent(parent, false);
            image = go.AddComponent<RawImage>();
            image.texture = texture != null ? texture : Texture2D.whiteTexture;
            image.raycastTarget = false;
            return rect;
        }

        private static void Stretch(RectTransform rect)
        {
            rect.anchorMin = Vector2.zero;
            rect.anchorMax = Vector2.one;
            rect.offsetMin = Vector2.zero;
            rect.offsetMax = Vector2.zero;
            rect.localScale = Vector3.one;
        }

        private void Update()
        {
            if (_surface == null)
                return;

            float now = Time.unscaledTime;
            CombatCinematicsProfileSO.VictorySettings victory = _profile.victory;

            if (now >= _nextBeat)
            {
                Beat(now, victory);
                _nextBeat = now + victory.loopSeconds;
            }

            TickRays(now);
            TickTwinkles(now);
            TickGlint(now, victory);
            TickPop(now);
        }

        private void Beat(float now, CombatCinematicsProfileSO.VictorySettings victory)
        {
            _glintStart = now + victory.glintDelay;
            _popStart = now;
        }

        private void TickRays(float now)
        {
            if (_rays == null || _raysMaterial == null)
                return;

            Rect area = _surface.rect;
            _raysMaterial.SetVector(GridId, new Vector4(area.width / _pixel, area.height / _pixel, 0f, 0f));
            Vector2 centre = new Vector2(0.5f, 0.62f);
            if (_card != null)
            {
                Vector3 local = _surface.InverseTransformPoint(_card.TransformPoint(_card.rect.center));
                centre = new Vector2((local.x - area.xMin) / Mathf.Max(1f, area.width), (local.y - area.yMin) / Mathf.Max(1f, area.height));
            }

            _raysMaterial.SetVector(CenterId, new Vector4(centre.x, centre.y, 0f, 0f));
            if (_card != null)
            {
                Vector3 min = _surface.InverseTransformPoint(_card.TransformPoint(new Vector3(_card.rect.xMin, _card.rect.yMin, 0f)));
                Vector3 max = _surface.InverseTransformPoint(_card.TransformPoint(new Vector3(_card.rect.xMax, _card.rect.yMax, 0f)));
                float w = Mathf.Max(1f, area.width);
                float h = Mathf.Max(1f, area.height);
                _raysMaterial.SetVector(CardId, new Vector4(
                    (Mathf.Min(min.x, max.x) - area.xMin) / w, (Mathf.Min(min.y, max.y) - area.yMin) / h,
                    (Mathf.Max(min.x, max.x) - area.xMin) / w, (Mathf.Max(min.y, max.y) - area.yMin) / h));
            }
            _raysMaterial.SetFloat(IntensityId, Mathf.Clamp01((now - _start) / 0.6f));
        }

        private void TickTwinkles(float now)
        {
            if (_card == null)
                return;

            Rect card = _card.rect;
            for (int i = 0; i < _twinkles.Count; i++)
            {
                Twinkle twinkle = _twinkles[i];
                float t = (now - twinkle.start) / twinkle.duration;
                if (t >= 1f)
                {
                    twinkle.start = now + Random.Range(0.1f, 0.9f);
                    twinkle.duration = Random.Range(0.35f, 0.6f);
                    Vector3 local = new Vector3(
                        Random.Range(card.xMin - 6f * _pixel, card.xMax + 6f * _pixel),
                        Random.value < 0.5f ? card.yMax + Random.Range(2f, 10f) * _pixel : card.yMin - Random.Range(2f, 10f) * _pixel,
                        0f);
                    Vector3 world = _card.TransformPoint(local);
                    twinkle.rect.position = world;
                    twinkle.rect.localScale = Vector3.zero;
                    continue;
                }

                // Pixel pop: 0, half, full, half, 0.
                float s = t <= 0f ? 0f : Mathf.Round(Mathf.Sin(t * Mathf.PI) * 2f) / 2f;
                twinkle.rect.localScale = new Vector3(s, s, 1f);
            }
        }

        private void TickGlint(float now, CombatCinematicsProfileSO.VictorySettings victory)
        {
            if (_glint == null || _glintStart < 0f)
                return;

            int frame = GlintFrameAt(now - _glintStart, victory.glintFps, _glintFrames.Length);
            if (frame < 0)
            {
                if (_glint.enabled)
                    _glint.enabled = false;
                if (now >= _glintStart)
                {
                    // This sweep has played out; wait for the next beat.
                    _glintStart = -1f;
                    _glintFrame = -1;
                }
                return;
            }

            if (frame != _glintFrame)
            {
                _glintFrame = frame;
                _glint.sprite = _glintFrames[frame];
            }

            if (!_glint.enabled)
                _glint.enabled = true;
        }

        private void TickPop(float now)
        {
            if (_card == null || _popStart < 0f)
                return;

            float t = (now - _popStart) / 0.22f;
            if (t >= 1f)
            {
                _card.localScale = _cardRestScale;
                _popStart = -1f;
                return;
            }

            float bump = 1f + 0.05f * Mathf.Sin(t * Mathf.PI);
            _card.localScale = _cardRestScale * bump;
        }

        /// <summary>The twinkle layer and the glint live outside this object (in front of the card, inside it).</summary>
        private void ReleaseOverlay()
        {
            if (_twinkleLayer != null)
                Discard(_twinkleLayer.gameObject);
            if (_glint != null)
                Discard(_glint.gameObject);
            if (_raysMaterial != null)
                Discard(_raysMaterial);
            _twinkleLayer = null;
            _glint = null;
            _raysMaterial = null;
        }

        private static void Discard(Object target)
        {
            if (Application.isPlaying)
                Destroy(target);
            else
                DestroyImmediate(target);
        }

        private void OnDestroy()
        {
            ReleaseOverlay();
        }
    }
}
