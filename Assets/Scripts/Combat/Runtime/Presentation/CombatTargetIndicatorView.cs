using System;
using DG.Tweening;
using TMPro;
using UnityEngine;

namespace Chainbound.Combat
{
    /// <summary>Open, swap, confirm and hide timings for the target arrows. Edited on the battlefield prefab.</summary>
    [Serializable]
    public class CombatTargetIndicatorMotion
    {
        [Header("Open")]
        [Tooltip("Seconds for an arrow to drop in and scale up.")]
        [Min(0f)] public float openDuration = 0.22f;
        [Tooltip("How far above its resting spot the arrow starts, in world units.")]
        public float openDropHeight = 0.6f;
        public Ease openEase = Ease.OutBack;
        [Tooltip("Delay between arrows when several open at once.")]
        [Min(0f)] public float openStagger = 0.05f;
        [Tooltip("The matchup mark pops in this long after its arrow starts opening.")]
        [Min(0f)] public float matchupDelay = 0.1f;
        [Min(0f)] public float matchupOpenDuration = 0.18f;
        public Ease matchupOpenEase = Ease.OutBack;

        [Header("Swap")]
        [Tooltip("Scale punch when an open arrow changes colour (hovering a different move).")]
        [Min(0f)] public float swapPunchScale = 0.18f;
        [Min(0f)] public float swapPunchDuration = 0.18f;

        [Header("Confirm (bounce, then close)")]
        [Tooltip("How high the arrow hops when the target is confirmed, in world units.")]
        public float confirmBounceHeight = 0.55f;
        [Tooltip("Seconds for the hop up and back down.")]
        [Min(0.01f)] public float confirmBounceDuration = 0.22f;
        [Tooltip("Squash on landing: x grows and y shrinks by this fraction.")]
        [Range(0f, 0.6f)] public float confirmSquash = 0.2f;
        [Min(0.01f)] public float confirmCloseDuration = 0.14f;
        public Ease confirmCloseEase = Ease.InBack;

        [Header("Hide (cancel, target changed)")]
        [Min(0.01f)] public float hideDuration = 0.12f;
    }

    /// <summary>
    /// One targeting arrow above a Chainling, with the strong/weak matchup mark above it and an optional
    /// BREAK label. Lives as the inactive template under the battlefield prefab's TargetIndicators object:
    /// move or scale Arrow, Matchup and BreakLabel there to change the layout. Clones face the camera,
    /// play their flipbooks on one shared clock, and animate only the Motion child so the authored
    /// positions stay the resting pose.
    /// </summary>
    [DisallowMultipleComponent]
    public class CombatTargetIndicatorView : MonoBehaviour
    {
        [Tooltip("Animated child holding everything below. Open/confirm tweens move and scale this only.")]
        [SerializeField] private Transform motion;
        [SerializeField] private SpriteRenderer arrow;
        [Tooltip("Parent of the matchup sprite; pops in separately from the arrow.")]
        [SerializeField] private Transform matchupRoot;
        [SerializeField] private SpriteRenderer matchup;
        [Tooltip("Shown above a WEAK mark when the hit breaks the target's wall. Placeholder until the pixel font lands.")]
        [SerializeField] private TMP_Text breakLabel;

        private Transform _anchor;
        private Vector3 _fallbackPosition;
        private Vector3 _offset;
        private Camera _camera;
        private CombatChainlingVisual _fitVisual;
        private float _fitPadding;
        private Sprite[] _arrowFrames;
        private Sprite[] _matchupFrames;
        private float _arrowFps;
        private float _matchupFps;
        private float _alpha = 1f;
        private bool _captured;
        private Vector3 _motionPosition;
        private Vector3 _motionScale;
        private Vector3 _matchupScale;
        private Color _arrowColor;
        private Color _matchupColor;
        private Color _labelColor;
        private Sequence _sequence;
        private Tween _matchupTween;
        private Tween _punchTween;

        public bool IsClosing { get; private set; }
        public CombatTargetIntent Intent { get; private set; }
        public ChemistryRelation Relation { get; private set; }

        public void Bind(Transform anchor, Vector3 fallbackPosition, Vector3 offset, Camera camera,
            CombatChainlingVisual fitVisual = null, float fitPadding = 0f)
        {
            CaptureRestPose();
            _anchor = anchor;
            _fallbackPosition = fallbackPosition;
            _offset = offset;
            _camera = camera;
            _fitVisual = fitVisual;
            _fitPadding = fitPadding;
            Place();
        }

        public void SetVisuals(CombatTargetIndicatorRequest request, Sprite[] arrowFrames, float arrowFps,
            Sprite[] matchupFrames, float matchupFps)
        {
            CaptureRestPose();
            Intent = request.intent;
            Relation = request.relation;
            _arrowFrames = arrowFrames;
            _arrowFps = arrowFps;
            _matchupFrames = matchupFrames;
            _matchupFps = matchupFps;

            bool showMatchup = matchupFrames != null && matchupFrames.Length > 0;
            if (matchupRoot != null)
                matchupRoot.gameObject.SetActive(showMatchup);
            else if (matchup != null)
                matchup.enabled = showMatchup;
            if (breakLabel != null)
                breakLabel.gameObject.SetActive(showMatchup && request.wallBreak);
            ApplyFrames();
        }

        public void PlayOpen(CombatTargetIndicatorMotion settings, float delay, bool withMatchup)
        {
            KillTweens();
            IsClosing = false;
            gameObject.SetActive(true);
            SetAlpha(1f);
            if (motion == null)
                return;

            motion.localPosition = _motionPosition + Vector3.up * settings.openDropHeight;
            motion.localScale = Vector3.zero;
            _sequence = DOTween.Sequence().SetUpdate(true).SetTarget(this);
            _sequence.AppendInterval(delay);
            _sequence.Append(motion.DOLocalMove(_motionPosition, settings.openDuration).SetEase(Ease.OutCubic));
            _sequence.Join(motion.DOScale(_motionScale, settings.openDuration).SetEase(settings.openEase));

            if (withMatchup)
                PlayMatchupOpen(settings, delay + settings.matchupDelay);
        }

        /// <summary>The matchup mark appears on an arrow that is already open (hovered move changed).</summary>
        public void PlayMatchupOpen(CombatTargetIndicatorMotion settings, float delay)
        {
            if (matchupRoot == null)
                return;
            _matchupTween?.Kill();
            matchupRoot.localScale = Vector3.zero;
            _matchupTween = matchupRoot.DOScale(_matchupScale, settings.matchupOpenDuration)
                .SetDelay(delay).SetEase(settings.matchupOpenEase).SetUpdate(true).SetTarget(this);
        }

        public void PlaySwapPunch(CombatTargetIndicatorMotion settings)
        {
            if (motion == null || IsClosing || settings.swapPunchScale <= 0f)
                return;
            // Still opening: the open tween already reads as new, and a punch would fight it.
            if (_sequence != null && _sequence.IsActive() && _sequence.IsPlaying())
                return;
            _punchTween?.Kill(complete: true);
            _punchTween = motion.DOPunchScale(_motionScale * settings.swapPunchScale, settings.swapPunchDuration, 6, 0.5f)
                .SetUpdate(true).SetTarget(this);
        }

        /// <summary>Target confirmed: hop, land with a squash, then shrink away.</summary>
        public void PlayConfirm(CombatTargetIndicatorMotion settings, Action onClosed)
        {
            KillTweens();
            IsClosing = true;
            if (motion == null)
            {
                onClosed?.Invoke();
                return;
            }

            motion.localPosition = _motionPosition;
            motion.localScale = _motionScale;
            if (matchupRoot != null)
                matchupRoot.localScale = _matchupScale;

            float half = settings.confirmBounceDuration * 0.5f;
            Vector3 squash = new Vector3(_motionScale.x * (1f + settings.confirmSquash),
                _motionScale.y * (1f - settings.confirmSquash), _motionScale.z);
            _sequence = DOTween.Sequence().SetUpdate(true).SetTarget(this);
            _sequence.Append(motion.DOLocalMove(_motionPosition + Vector3.up * settings.confirmBounceHeight, half).SetEase(Ease.OutQuad));
            _sequence.Append(motion.DOLocalMove(_motionPosition, half).SetEase(Ease.InQuad));
            _sequence.Append(motion.DOScale(squash, half * 0.5f).SetEase(Ease.OutQuad));
            _sequence.Append(motion.DOScale(Vector3.zero, settings.confirmCloseDuration).SetEase(settings.confirmCloseEase));
            _sequence.Join(DOTween.To(() => _alpha, SetAlpha, 0f, settings.confirmCloseDuration));
            _sequence.OnComplete(() => onClosed?.Invoke());
        }

        /// <summary>Quiet exit for cancel or a target change: a short fade and shrink, no bounce.</summary>
        public void PlayHide(CombatTargetIndicatorMotion settings, Action onClosed)
        {
            KillTweens();
            IsClosing = true;
            if (motion == null)
            {
                onClosed?.Invoke();
                return;
            }

            _sequence = DOTween.Sequence().SetUpdate(true).SetTarget(this);
            _sequence.Append(motion.DOScale(_motionScale * 0.6f, settings.hideDuration).SetEase(Ease.InQuad));
            _sequence.Join(DOTween.To(() => _alpha, SetAlpha, 0f, settings.hideDuration));
            _sequence.OnComplete(() => onClosed?.Invoke());
        }

        /// <summary>Back to the authored pose, inactive, ready for reuse.</summary>
        public void ResetToRest()
        {
            KillTweens();
            IsClosing = false;
            CaptureRestPose();
            if (motion != null)
            {
                motion.localPosition = _motionPosition;
                motion.localScale = _motionScale;
            }
            if (matchupRoot != null)
                matchupRoot.localScale = _matchupScale;
            SetAlpha(1f);
            _anchor = null;
            _fitVisual = null;
            gameObject.SetActive(false);
        }

        private void LateUpdate()
        {
            Place();
            ApplyFrames();
        }

        private void OnDestroy()
        {
            KillTweens();
        }

        private void Place()
        {
            Vector3 basePosition = _anchor != null ? _anchor.position : _fallbackPosition;
            // Fit: keep the anchor's x/z, take the height from the top of the Chainling's visible art.
            if (_fitVisual != null && _fitVisual.TryGetVisibleTopWorld(out float topY))
                basePosition.y = topY + _fitPadding;
            transform.position = basePosition + _offset;

            Camera cam = _camera != null ? _camera : Camera.main;
            if (cam != null)
                transform.rotation = cam.transform.rotation;
        }

        /// <summary>Every arrow reads the same unscaled clock, so a spread move's arrows spin in step.</summary>
        private void ApplyFrames()
        {
            if (arrow != null)
                arrow.sprite = PickFrame(_arrowFrames, _arrowFps, arrow.sprite);
            if (matchup != null && _matchupFrames != null && _matchupFrames.Length > 0)
                matchup.sprite = PickFrame(_matchupFrames, _matchupFps, matchup.sprite);
        }

        private static Sprite PickFrame(Sprite[] frames, float fps, Sprite current)
        {
            if (frames == null || frames.Length == 0)
                return current;
            if (fps <= 0f)
                return frames[0];
            int index = (int)(Time.unscaledTime * fps) % frames.Length;
            return frames[index] != null ? frames[index] : current;
        }

        private void SetAlpha(float alpha)
        {
            _alpha = alpha;
            if (arrow != null)
                arrow.color = WithAlpha(_arrowColor, alpha);
            if (matchup != null)
                matchup.color = WithAlpha(_matchupColor, alpha);
            if (breakLabel != null)
                breakLabel.color = WithAlpha(_labelColor, alpha);
        }

        private static Color WithAlpha(Color color, float alpha)
        {
            color.a *= alpha;
            return color;
        }

        /// <summary>The template's authored transforms and colours are the resting pose every clone returns to.</summary>
        private void CaptureRestPose()
        {
            if (_captured)
                return;
            _captured = true;
            if (motion != null)
            {
                _motionPosition = motion.localPosition;
                _motionScale = motion.localScale;
            }
            _matchupScale = matchupRoot != null ? matchupRoot.localScale : Vector3.one;
            _arrowColor = arrow != null ? arrow.color : Color.white;
            _matchupColor = matchup != null ? matchup.color : Color.white;
            _labelColor = breakLabel != null ? breakLabel.color : Color.white;
        }

        private void KillTweens()
        {
            _sequence?.Kill();
            _sequence = null;
            _matchupTween?.Kill();
            _matchupTween = null;
            _punchTween?.Kill();
            _punchTween = null;
        }
    }
}
