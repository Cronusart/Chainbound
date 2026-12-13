using System.Collections.Generic;
using DG.Tweening;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Chainbound.Combat
{
    /// <summary>Where a Chainling's portrait comes from: its idle animation frames, else a still.</summary>
    public struct StarUpPortrait
    {
        public Sprite[] frames;
        public float fps;
        public Sprite still;

        public bool HasArt => (frames != null && frames.Length > 0) || still != null;
    }

    /// <summary>
    /// What the star-up panel is built from: the authored rewards page and battle art (so it matches them) and the
    /// palettes it colours itself with. Every field is optional: a missing piece falls back to a plain built part.
    /// </summary>
    public sealed class StarUpPanelStyle
    {
        public TMP_FontAsset font;
        /// <summary>Title text to copy the gold material and gradient from (the VICTORY banner title).</summary>
        public TextMeshProUGUI titleTemplate;
        /// <summary>The page backdrop: its sliced sprite and dark green fill the card and the title panel.</summary>
        public Image plateTemplate;
        /// <summary>The page's frame outline.</summary>
        public RectTransform frameTemplate;
        public RectTransform scanlineTemplate;
        /// <summary>The darker plate (the rewards header plate) behind the name bar and the chance bar.</summary>
        public Image rowPlateTemplate;
        public Button continueTemplate;
        public CompactStarRatingDisplay starsTemplate;
        public CycleIconDisplay cycleTemplate;
        public CompactStarRatingArtSO starArt;
        public CycleIconPaletteSO cyclePalette;
        public TypeIconPaletteSO typePalette;
        /// <summary>The Chainlings tab's type chrome palette (an <see cref="IChainlingTypeChromePalette"/>).</summary>
        public ScriptableObject typeChromePalette;
        public Material raysMaterial;
        public Shader raysShader;
        /// <summary>Sheet of 8 px sparkle cells popped around each new star.</summary>
        public Texture2D sparkleTexture;
        public float artPixelRows = 180f;
        public ProgressionFolioPresentationSO presentation;
    }

    /// <summary>Where the star-up panel is in its flow.</summary>
    public enum StarUpPanelPhase
    {
        Hidden,
        /// <summary>The panel lands and its stars stamp in; A speeds it up.</summary>
        Intro,
        /// <summary>A roll's odds are up and ROLL FOR MOVE waits.</summary>
        AwaitingRoll,
        /// <summary>The needle sweeps, then a passed roll's move list picks; A speeds it up.</summary>
        Rolling,
        /// <summary>A learned move prints onto its library card over the panel.</summary>
        ShowingCard,
        /// <summary>A roll's result is up and NEXT ROLL waits.</summary>
        AwaitingNext,
        /// <summary>The last result is up and CONTINUE waits.</summary>
        AwaitingContinue,
        Closing,
    }

    /// <summary>
    /// Post-battle star-up panel: a title panel, the Chainling's name bar (type, name, Cycle), its idle animation on a
    /// card in its type colours with the pixel rays turning behind it, its stars stamping in, and then each move roll
    /// the milestone earned. A roll shows its odds first (the star reached sets the chance: a NEW MOVE / NO MOVE bar
    /// and every move the pool can teach), waits on ROLL FOR MOVE, then sweeps a needle across the bar to the result
    /// the battle already rolled. A passed roll steps through the move list to the move it taught; the caller then
    /// prints that move's library card (<see cref="TakePendingCard"/>, <see cref="ResumeAfterCard"/>). The roll, the
    /// stars and the name sit on dark plates like the name bar; the portrait card has a thin frame in the same colour.
    /// At five stars the Cycle note says how to keep growing. Authored as Assets/Prefabs/Combat/StarUpPanel.prefab
    /// (nested, hidden, in the post-battle report); built at runtime only when that is missing.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class CombatStarUpPanelView : MonoBehaviour
    {
        public const string ObjectName = "StarUpPanel";

        private const float CardWidth = 1640f;
        private const float CardHeight = 980f;
        private const float LeftColumnX = -455f;
        private const float MinimumUnskippableSeconds = 0.45f;
        private const float RollUnskippableSeconds = 0.3f;
        private const float InputDebounceSeconds = 0.2f;
        private const float AcceleratedTimeScale = 4f;
        private const float DimmerAlpha = 0.74f;
        private const int SparklePoolSize = 10;
        /// <summary>The frame outline is one sprite pixel at a 0.2 multiplier: about seven canvas units.</summary>
        private const float FrameLineWidth = 7f;
        /// <summary>The Chainlings tab cards slice the type background at this multiplier (tight corners).</summary>
        private const float StageCornerMultiplier = 0.6f;
        private const float OddsRowHeight = 42f;
        private const float TickMinGap = 0.045f;
        private const float LandHoldSeconds = 0.9f;

        // Left column, top to bottom: the name bar, the framed portrait card, the stars plate. The roll plate on the right
        // spans the same height, so the two columns line up.
        private const float PanelTop = 386f;
        private const float PanelBottom = -352f;
        private const float LeftPanelWidth = 660f;
        private const float StageWidth = 600f;
        private const float StageHeight = 360f;
        private const float StageY = 89f;
        private const float StarsPlateTop = -118f;
        private const float StarsY = -200f;
        private const float SubtitleY = -300f;
        private const float DividerX = -88f;
        private const float RightPanelX = 370f;
        private const float RightPanelWidth = 840f;
        private const float PanelPadding = 24f;

        private static readonly Color Cream = new Color(0.851f, 0.910f, 0.871f, 1f);
        private static readonly Color Muted = new Color(0.62f, 0.72f, 0.67f, 1f);
        private static readonly Color Gold = new Color(1f, 0.769f, 0.42f, 1f);
        private static readonly Color SoftRed = new Color(0.95f, 0.52f, 0.46f, 1f);
        private static readonly Color DimmerColor = new Color(0.02f, 0.02f, 0.03f, 1f);
        private static readonly Color PanelGreen = new Color(0.329f, 0.494f, 0.392f, 1f);
        private static readonly Color DarkPlate = new Color(0.216f, 0.298f, 0.278f, 1f);
        /// <summary>#b33831, the palette red: the NO MOVE side of the chance bar.</summary>
        private static readonly Color MissFillColor = new Color(0.702f, 0.220f, 0.192f, 1f);
        /// <summary>#f68181, the palette's light red, for the NO MOVE caption (lightened further if it would not read).</summary>
        private static readonly Color MissCaptionColor = new Color(0.965f, 0.506f, 0.506f, 1f);
        /// <summary>#2e222f, the palette's darkest tone: the bar's slot and the needle's outline, so both read on the dark plate.</summary>
        private static readonly Color SlotColor = new Color(0.180f, 0.133f, 0.184f, 1f);
        private static readonly Color FrameGreen = new Color(0.698f, 0.729f, 0.565f, 1f);
        private static readonly Color FallbackStage = new Color(0.18f, 0.133f, 0.184f, 1f);
        private static readonly Color FallbackRays = new Color(1f, 0.83f, 0.25f, 1f);

        private static readonly int ColorAId = Shader.PropertyToID("_ColorA");
        private static readonly int ColorBId = Shader.PropertyToID("_ColorB");
        private static readonly int RaysId = Shader.PropertyToID("_Rays");
        private static readonly int SpinId = Shader.PropertyToID("_Spin");
        private static readonly int GridId = Shader.PropertyToID("_Grid");
        private static readonly int CenterId = Shader.PropertyToID("_Center");
        private static readonly int FadeId = Shader.PropertyToID("_Fade");
        private static readonly int IntensityId = Shader.PropertyToID("_Intensity");
        private static readonly int OpacityId = Shader.PropertyToID("_Opacity");
        private static readonly int CoreOpacityId = Shader.PropertyToID("_CoreOpacity");
        private static readonly int OpacityFalloffId = Shader.PropertyToID("_OpacityFalloff");
        private static readonly int DutyId = Shader.PropertyToID("_Duty");
        private static readonly int DensityId = Shader.PropertyToID("_Density");

        [Header("Looks")]
        [SerializeField] private TypeIconPaletteSO typePalette;
        [SerializeField] private CycleIconPaletteSO cyclePalette;
        [SerializeField] private CompactStarRatingArtSO starArt;
        [Tooltip("The Chainlings tab's type chrome palette: the portrait card takes its type background colour, the rays its pedestal colour.")]
        [SerializeField] private ScriptableObject typeChromePalette;
        [Tooltip("Rays material (Hidden/Chainbound/UI/VictoryRays). Copied at runtime and recoloured per type.")]
        [SerializeField] private Material raysMaterial;
        [SerializeField] private Shader raysShader;
        [SerializeField] private Texture2D sparkleTexture;
        [Tooltip("Sounds and timings: Star-up panel section.")]
        [SerializeField] private ProgressionFolioPresentationSO presentation;
        [SerializeField, Min(60f)] private float artPixelRows = 180f;

        [Header("Parts")]
        [SerializeField] private Image dimmer;
        [SerializeField] private CanvasGroup rootGroup;
        [SerializeField] private Button accelerateButton;
        [SerializeField] private RectTransform card;
        [SerializeField] private CanvasGroup cardGroup;
        [SerializeField] private RectTransform titlePanel;
        [SerializeField] private TextMeshProUGUI title;
        [SerializeField] private RectTransform nameBar;
        [SerializeField] private Image typeIcon;
        [SerializeField] private TextMeshProUGUI nameLabel;
        [SerializeField] private CycleIconDisplay cycleIcon;
        [Tooltip("A thin frame round the portrait card, in the name bar's colour, as thick as the panel frame lines.")]
        [SerializeField] private Image portraitFrame;
        [SerializeField] private Image portraitStage;
        [SerializeField] private RawImage rays;
        [SerializeField] private Image portrait;
        [SerializeField] private CompactStarRatingDisplay stars;
        [SerializeField] private TextMeshProUGUI subtitle;
        [Tooltip("The dark plate behind the stars and the subtitle, like the name bar.")]
        [SerializeField] private Image starsPlate;

        [Header("Move roll")]
        [Tooltip("The dark plate behind the roll, like the name bar. Small text on it is kept readable against its colour.")]
        [SerializeField] private Image rollPlate;
        [SerializeField] private CanvasGroup rollGroup;
        [SerializeField] private TextMeshProUGUI rollHeader;
        [SerializeField] private TextMeshProUGUI rollCounter;
        [Tooltip("The NEW MOVE / NO MOVE bar the needle sweeps.")]
        [SerializeField] private RectTransform chanceBar;
        [SerializeField] private Image hitFill;
        [SerializeField] private Image missFill;
        [SerializeField] private Image barBoundary;
        [SerializeField] private RectTransform needle;
        [SerializeField] private RectTransform captions;
        [SerializeField] private TextMeshProUGUI hitCaption;
        [SerializeField] private TextMeshProUGUI missCaption;
        [SerializeField] private TextMeshProUGUI oddsHeader;
        [Tooltip("One move's odds; runtime copies it per move and hides it.")]
        [SerializeField] private RectTransform oddsRowTemplate;
        [SerializeField] private TextMeshProUGUI moreOdds;
        [SerializeField] private TextMeshProUGUI rollPrompt;
        [SerializeField] private TextMeshProUGUI resultTitle;
        [SerializeField] private TextMeshProUGUI resultDetail;

        [Header("Cycle note (five stars)")]
        [SerializeField] private CanvasGroup nextGroup;
        [SerializeField] private TextMeshProUGUI nextHeader;
        [SerializeField] private TextMeshProUGUI cycleNote;
        [SerializeField] private TextMeshProUGUI errorNote;

        [Header("Button")]
        [Tooltip("ROLL FOR MOVE, then NEXT ROLL, then CONTINUE.")]
        [SerializeField] private Button continueButton;
        [SerializeField] private TextMeshProUGUI continueLabel;
        [SerializeField] private CanvasGroup continueGroup;
        [SerializeField] private CombatUiSelectableButtonVisual continueVisual;
        [SerializeField] private RectTransform sparkleLayer;
        [SerializeField] private List<RectTransform> sparkles = new List<RectTransform>();

        private sealed class OddsRow
        {
            public RectTransform rect;
            public CanvasGroup group;
            public Image highlight;
            public Image dot;
            public TextMeshProUGUI name;
            public TextMeshProUGUI rarity;
            public TextMeshProUGUI owned;
            public TextMeshProUGUI percent;
            public Color rarityColor;
        }

        private readonly List<OddsRow> _rows = new List<OddsRow>();
        private readonly List<Tween> _sideTweens = new List<Tween>();
        private Material _raysInstance;
        private bool _runtimeReady;
        private Vector2 _cardRest;
        private Vector3 _titleRestScale = Vector3.one;
        private Vector3 _portraitRestScale = Vector3.one;
        private Color _hitFillRest = Gold;
        private Color _missFillRest = MissFillColor;
        private int _nextSparkle;
        private Sequence _intro;
        private Sequence _roll;
        private Sequence _close;
        private float _unskippableUntil;
        private float _inputUnlockTime;
        private float _sweepLastDistance;
        private float _lastTickTime;
        private Sprite[] _portraitFrames;
        private float _portraitFps;
        private float _portraitClock;
        private MonoBehaviour _audioBridge;
        private StarUpSummary _summary;
        private int _rollIndex;
        private StarUpRoll _pendingCard;

        public StarUpPanelPhase Phase { get; private set; } = StarUpPanelPhase.Hidden;
        public bool IsOpen => gameObject.activeSelf && Phase != StarUpPanelPhase.Hidden;
        /// <summary>Animating: A speeds it up rather than pressing the button.</summary>
        public bool IsBusy => Phase == StarUpPanelPhase.Intro || Phase == StarUpPanelPhase.Rolling;
        /// <summary>The button is up and waits for A (or B, or a tap).</summary>
        public bool AwaitingInput => Phase == StarUpPanelPhase.AwaitingRoll || Phase == StarUpPanelPhase.AwaitingNext || Phase == StarUpPanelPhase.AwaitingContinue;
        public bool IsPlayingIntro => Phase == StarUpPanelPhase.Intro;
        public bool AwaitingRoll => Phase == StarUpPanelPhase.AwaitingRoll;
        public bool IsRolling => Phase == StarUpPanelPhase.Rolling;
        public bool AwaitingContinue => Phase == StarUpPanelPhase.AwaitingContinue;
        public int RollIndex => _rollIndex;
        public StarUpRoll CurrentRoll => _summary != null && _rollIndex >= 0 && _rollIndex < _summary.rolls.Count ? _summary.rolls[_rollIndex] : null;
        /// <summary>The panel's one button: ROLL FOR MOVE, NEXT ROLL, then CONTINUE.</summary>
        public Button ContinueButton => continueButton;

        private bool MoreRolls => _summary != null && _rollIndex + 1 < _summary.rolls.Count;
        private IChainlingTypeChromePalette TypeChrome => typeChromePalette as IChainlingTypeChromePalette;

        /// <summary>Builds the panel at runtime (when no authored one exists), hidden.</summary>
        public static CombatStarUpPanelView Create(Transform parent, StarUpPanelStyle style)
        {
            CombatStarUpPanelView view = NewView(parent);
            style = style ?? new StarUpPanelStyle();
            view.Configure(style);
            view.Build(style);
            view.gameObject.SetActive(false);
            return view;
        }

        /// <summary>
        /// Builds the panel for saving as a prefab: visible, showing sample content so it can be laid out by hand.
        /// Runtime rebinds everything on <see cref="Play"/>.
        /// </summary>
        public static CombatStarUpPanelView CreateForAuthoring(Transform parent, StarUpPanelStyle style)
        {
            CombatStarUpPanelView view = NewView(parent);
            style = style ?? new StarUpPanelStyle();
            view.Configure(style);
            view.Build(style);
            view.BindPreview();
            return view;
        }

        /// <summary>Fills any look the panel was saved without; never replaces an authored one.</summary>
        public void Configure(StarUpPanelStyle style)
        {
            if (style == null)
                return;
            if (typePalette == null)
                typePalette = style.typePalette;
            if (cyclePalette == null)
                cyclePalette = style.cyclePalette;
            if (starArt == null)
                starArt = style.starArt;
            if (typeChromePalette == null)
                typeChromePalette = style.typeChromePalette;
            if (raysMaterial == null)
                raysMaterial = style.raysMaterial;
            if (raysShader == null)
                raysShader = style.raysShader;
            if (sparkleTexture == null)
                sparkleTexture = style.sparkleTexture;
            if (presentation == null)
                presentation = style.presentation;
            if (style.artPixelRows >= 60f && artPixelRows < 60f)
                artPixelRows = style.artPixelRows;
        }

        /// <summary>Binds <paramref name="summary"/> and starts the intro, which ends on its first roll. Returns the intro tween.</summary>
        public Tween Play(StarUpSummary summary, StarUpPortrait portrait)
        {
            if (summary == null)
                return null;

            EnsureRuntime();
            KillAll();
            gameObject.SetActive(true);
            transform.SetAsLastSibling();
            _summary = summary;
            _rollIndex = 0;
            _pendingCard = null;
            Bind(summary, portrait);
            BindRoll(0);
            Phase = StarUpPanelPhase.Intro;
            _intro = BuildIntro(summary);
            _intro.OnComplete(HandleIntroComplete);
            _unskippableUntil = Time.unscaledTime + MinimumUnskippableSeconds;
            return _intro;
        }

        /// <summary>
        /// A, B or a tap on the button, debounced (one press can reach both the button and the caller): speeds up the
        /// intro or a roll, else presses the button.
        /// </summary>
        public void HandleConfirm()
        {
            if (Time.unscaledTime < _inputUnlockTime)
                return;
            if (IsBusy)
            {
                Accelerate();
                return;
            }

            if (AwaitingInput)
            {
                _inputUnlockTime = Time.unscaledTime + InputDebounceSeconds;
                Advance();
            }
        }

        /// <summary>The button: ROLL FOR MOVE starts the roll, NEXT ROLL shows the next one, CONTINUE closes. Returns the tween it starts.</summary>
        public Tween Advance()
        {
            switch (Phase)
            {
                case StarUpPanelPhase.AwaitingRoll:
                    return StartRoll();
                case StarUpPanelPhase.AwaitingNext:
                    return ShowNextRoll();
                case StarUpPanelPhase.AwaitingContinue:
                    return ConfirmContinue();
                default:
                    return null;
            }
        }

        /// <summary>Speeds up the intro or a roll once its first beat has landed.</summary>
        public void Accelerate()
        {
            if (Time.unscaledTime < _unskippableUntil)
                return;
            Tween active = Phase == StarUpPanelPhase.Intro ? _intro : Phase == StarUpPanelPhase.Rolling ? _roll : null;
            if (active == null || !active.IsActive())
                return;
            active.timeScale = Mathf.Max(active.timeScale, AcceleratedTimeScale);
            for (int i = 0; i < _sideTweens.Count; i++)
            {
                if (_sideTweens[i] != null && _sideTweens[i].IsActive())
                    _sideTweens[i].timeScale = AcceleratedTimeScale;
            }
        }

        /// <summary>The roll whose learned move should print onto its library card now, once; null otherwise.</summary>
        public StarUpRoll TakePendingCard()
        {
            StarUpRoll roll = _pendingCard;
            _pendingCard = null;
            return roll;
        }

        /// <summary>Back from the library card: the button returns as NEXT ROLL or CONTINUE.</summary>
        public void ResumeAfterCard()
        {
            if (Phase != StarUpPanelPhase.ShowingCard)
                return;
            _pendingCard = null;
            EnterResultWait();
        }

        /// <summary>Closes the panel once it waits on CONTINUE. Returns the closing tween, or null.</summary>
        public Tween ConfirmContinue()
        {
            if (Phase != StarUpPanelPhase.AwaitingContinue)
                return null;

            Phase = StarUpPanelPhase.Closing;
            HideButton();
            _close = DOTween.Sequence().SetUpdate(true).SetTarget(this);
            if (cardGroup != null)
                _close.Join(cardGroup.DOFade(0f, 0.16f).SetEase(Ease.InSine));
            if (card != null)
                _close.Join(card.DOScale(0.96f, 0.16f).SetEase(Ease.InSine));
            if (dimmer != null)
                _close.Join(dimmer.DOFade(0f, 0.18f).SetEase(Ease.InSine));
            _close.OnComplete(Hide);
            return _close;
        }

        /// <summary>Hides at once, for a dismissed report.</summary>
        public void Hide()
        {
            KillAll();
            Phase = StarUpPanelPhase.Hidden;
            _pendingCard = null;
            SetContinueSelected(false);
            _portraitFrames = null;
            SetRaysFloat(IntensityId, 0f);
            if (card != null)
            {
                card.localScale = Vector3.one;
                card.anchoredPosition = _cardRest;
            }

            gameObject.SetActive(false);
        }

        private void Update()
        {
            if (portrait != null && _portraitFrames != null && _portraitFrames.Length > 1)
            {
                _portraitClock += Time.unscaledDeltaTime;
                int frame = Mathf.FloorToInt(_portraitClock * Mathf.Max(1f, _portraitFps)) % _portraitFrames.Length;
                Sprite sprite = _portraitFrames[frame];
                if (sprite != null && portrait.sprite != sprite)
                    portrait.sprite = sprite;
            }

            if (rays != null)
                UpdateRaysGrid();
        }

        private void OnDisable()
        {
            KillAll();
            if (Phase != StarUpPanelPhase.Hidden)
                Phase = StarUpPanelPhase.Hidden;
        }

        private void OnDestroy()
        {
            KillAll();
            if (_raysInstance == null)
                return;
            if (Application.isPlaying)
                Destroy(_raysInstance);
            else
                DestroyImmediate(_raysInstance);
        }

        private void KillAll()
        {
            if (_intro != null && _intro.IsActive())
                _intro.Kill(false);
            _intro = null;
            if (_roll != null && _roll.IsActive())
                _roll.Kill(false);
            _roll = null;
            if (_close != null && _close.IsActive())
                _close.Kill(false);
            _close = null;
            for (int i = 0; i < _sideTweens.Count; i++)
            {
                if (_sideTweens[i] != null && _sideTweens[i].IsActive())
                    _sideTweens[i].Kill(false);
            }

            _sideTweens.Clear();
        }

        // ---------------------------------------------------------------- runtime setup

        /// <summary>
        /// One-time runtime setup: a per-panel copy of the rays material, button listeners, the authored rest poses the
        /// animations return to, and the hidden odds row template.
        /// </summary>
        private void EnsureRuntime()
        {
            if (_runtimeReady)
                return;

            if (card == null)
                Build(new StarUpPanelStyle());

            Material source = raysMaterial;
            Shader shader = raysShader != null ? raysShader : Shader.Find("Hidden/Chainbound/UI/VictoryRays");
            if (rays != null && (source != null || (shader != null && shader.isSupported)))
            {
                _raysInstance = source != null ? new Material(source) : new Material(shader);
                _raysInstance.hideFlags = HideFlags.HideAndDontSave;
                if (source == null)
                    ApplyRaysDefaults(_raysInstance);
                rays.material = _raysInstance;
            }

            if (accelerateButton != null)
            {
                accelerateButton.onClick.RemoveListener(HandleBackgroundTap);
                accelerateButton.onClick.AddListener(HandleBackgroundTap);
            }

            if (continueButton != null)
            {
                continueButton.onClick.RemoveListener(HandleConfirm);
                continueButton.onClick.AddListener(HandleConfirm);
                if (continueLabel == null)
                    continueLabel = continueButton.GetComponentInChildren<TextMeshProUGUI>(true);
            }

            if (card != null)
                _cardRest = card.anchoredPosition;
            if (titlePanel != null)
                _titleRestScale = titlePanel.localScale;
            if (portrait != null)
                _portraitRestScale = portrait.rectTransform.localScale;
            if (hitFill != null)
                _hitFillRest = hitFill.color;
            if (missFill != null)
                _missFillRest = missFill.color;
            if (oddsRowTemplate != null)
                oddsRowTemplate.gameObject.SetActive(false);

            _runtimeReady = true;
        }

        /// <summary>A tap anywhere on the panel speeds up what is playing; only the button rolls or continues.</summary>
        private void HandleBackgroundTap()
        {
            if (IsBusy)
                HandleConfirm();
        }

        private static void ApplyRaysDefaults(Material material)
        {
            material.SetColor(ColorAId, FallbackRays);
            material.SetColor(ColorBId, Color.Lerp(FallbackRays, Color.white, 0.55f));
            material.SetFloat(RaysId, 14f);
            material.SetFloat(SpinId, 0.05f);
            material.SetFloat(FadeId, 0.85f);
            material.SetFloat(IntensityId, 1f);
            material.SetFloat(OpacityId, 1f);
            material.SetFloat(CoreOpacityId, 0.6f);
            material.SetFloat(OpacityFalloffId, 0.75f);
            material.SetFloat(DutyId, 0.32f);
            material.SetFloat(DensityId, 0.95f);
            material.SetVector(CenterId, new Vector4(0.5f, 0.5f, 0f, 0f));
            material.SetVector(GridId, new Vector4(64f, 52f, 0f, 0f));
        }

        // ---------------------------------------------------------------- binding

        private void Bind(StarUpSummary summary, StarUpPortrait portraitArt)
        {
            SetText(title, StarUpCopy.Title(summary));
            SetText(nameLabel, string.IsNullOrWhiteSpace(summary.chainlingName) ? "Chainling" : summary.chainlingName);
            SetText(subtitle, StarUpCopy.Subtitle(summary));

            Sprite typeSprite = typePalette != null ? typePalette.GetIcon(summary.primaryType) : null;
            if (typeIcon != null)
            {
                typeIcon.sprite = typeSprite;
                typeIcon.enabled = typeSprite != null;
            }

            if (cycleIcon != null)
            {
                cycleIcon.Configure(cyclePalette);
                cycleIcon.SetCycleFromRebirthCount(summary.rebirthCount, true);
            }

            ApplyTypeColours(summary.primaryType);

            _portraitFrames = portraitArt.frames != null && portraitArt.frames.Length > 0 ? portraitArt.frames : null;
            _portraitFps = portraitArt.fps > 0f ? portraitArt.fps : 6f;
            _portraitClock = 0f;
            if (portrait != null)
            {
                Sprite first = _portraitFrames != null ? _portraitFrames[0] : portraitArt.still != null ? portraitArt.still : typeSprite;
                portrait.sprite = first;
                portrait.enabled = first != null;
            }

            if (stars != null)
            {
                if (starArt != null)
                    stars.Configure(starArt);
                stars.SetRating(summary.StarsGained > 0 ? summary.previousStars : summary.newStars, true, false);
            }

            // Only at five stars: how to keep growing (begin the next Cycle, or keep filling Mastery at Max Cycle).
            string note = StarUpCopy.CycleNote(summary);
            SetText(nextHeader, StarUpCopy.CycleHeader(summary));
            SetText(cycleNote, note);
            if (nextGroup != null)
                nextGroup.gameObject.SetActive(!string.IsNullOrEmpty(note));
        }

        /// <summary>
        /// Shows roll <paramref name="index"/> before it is rolled: its header, the chance bar split at the star's move
        /// chance, every move it can teach with its own chance, and the question it answers. No result is shown yet.
        /// </summary>
        private void BindRoll(int index)
        {
            _rollIndex = Mathf.Clamp(index, 0, Mathf.Max(0, _summary.rolls.Count - 1));
            StarUpRoll roll = CurrentRoll;
            int count = _summary.rolls.Count;

            SetText(rollHeader, StarUpCopy.RollHeader(roll));
            string counter = StarUpCopy.RollCounter(_rollIndex, count);
            SetText(rollCounter, counter);
            if (rollCounter != null)
                rollCounter.gameObject.SetActive(!string.IsNullOrEmpty(counter));

            bool hasRoll = roll != null && roll.hasRoll;
            if (chanceBar != null)
                chanceBar.gameObject.SetActive(hasRoll);
            if (captions != null)
                captions.gameObject.SetActive(hasRoll);
            float gate = hasRoll ? Mathf.Clamp01(roll.gatePercent / 100f) : 0f;
            SetBarSplit(gate, 1f);
            if (hitFill != null)
                hitFill.color = _hitFillRest;
            if (missFill != null)
                missFill.color = _missFillRest;
            if (needle != null)
                needle.gameObject.SetActive(false);
            SetText(hitCaption, StarUpCopy.HitCaption(roll));
            SetText(missCaption, StarUpCopy.MissCaption(roll));
            SetTextAlpha(hitCaption, 1f);
            SetTextAlpha(missCaption, 1f);

            int rows = roll != null ? roll.odds.Count : 0;
            EnsureOddsRowCount(rows);
            for (int i = 0; i < _rows.Count; i++)
            {
                OddsRow row = _rows[i];
                bool used = i < rows;
                row.rect.gameObject.SetActive(used);
                if (!used)
                    continue;
                BindOddsRow(row, roll.odds[i]);
            }

            if (oddsHeader != null)
            {
                oddsHeader.gameObject.SetActive(rows > 0);
                oddsHeader.text = StarUpCopy.OddsHeader;
            }

            string more = roll != null ? StarUpCopy.MoreOdds(roll.moreOdds) : "";
            SetText(moreOdds, more);
            if (moreOdds != null)
                moreOdds.gameObject.SetActive(!string.IsNullOrEmpty(more));

            SetText(rollPrompt, StarUpCopy.RollPrompt(_summary, roll));
            SetTextAlpha(rollPrompt, 1f);
            SetText(resultTitle, "");
            SetText(resultDetail, "");
            SetTextAlpha(resultTitle, 0f);
            SetTextAlpha(resultDetail, 0f);
            if (resultTitle != null)
            {
                resultTitle.rectTransform.localScale = Vector3.one;
                resultTitle.rectTransform.localRotation = Quaternion.identity;
            }

            // Never ahead of the roll: the note shows once an unconfirmed result is revealed.
            SetText(errorNote, "");
            if (errorNote != null)
                errorNote.gameObject.SetActive(false);
            KeepTextReadable();

            Canvas.ForceUpdateCanvases();
            if (rollGroup != null)
                LayoutRebuilder.ForceRebuildLayoutImmediate((RectTransform)rollGroup.transform);
        }

        private void BindOddsRow(OddsRow row, MoveLearnPreviewRow odds)
        {
            row.rarityColor = RarityColor(odds);
            SetText(row.name, string.IsNullOrWhiteSpace(odds.moveName) ? odds.moveId : odds.moveName.Trim());
            SetText(row.rarity, odds.rarityLabel);
            SetText(row.owned, StarUpCopy.OddsOwned(odds));
            SetText(row.percent, StarUpCopy.OddsPercent(odds));
            // The dot keeps the true rarity colour; the label is lightened only if it would not read on the plate.
            if (row.rarity != null)
                row.rarity.color = UiContrast.Readable(row.rarityColor, PlateColor);
            MakeReadable(row.owned);
            if (row.dot != null)
                row.dot.color = row.rarityColor;
            if (row.highlight != null)
                SetAlpha(row.highlight, 0f);
            if (row.group != null)
                row.group.alpha = 1f;
        }

        /// <summary>The roll plate's colour: what the small text on it has to read against.</summary>
        private Color PlateColor => rollPlate != null ? Opaque(rollPlate.color) : DarkPlate;

        /// <summary>
        /// The small secondary text on the roll plate (the counter, the list header, the NO MOVE caption, the notes)
        /// lightened just enough to read at 4.5:1, so a hand-tuned colour that already reads is kept.
        /// </summary>
        private void KeepTextReadable()
        {
            MakeReadable(rollCounter);
            MakeReadable(oddsHeader);
            MakeReadable(moreOdds);
            MakeReadable(missCaption);
            MakeReadable(errorNote);
        }

        private void MakeReadable(TMP_Text text)
        {
            if (text != null)
                text.color = UiContrast.Readable(text.color, PlateColor);
        }

        /// <summary>The portrait card in the type's background colour; the rays in its pedestal colour.</summary>
        private void ApplyTypeColours(ChainlingType type)
        {
            IChainlingTypeChromePalette chrome = TypeChrome;
            if (portraitStage != null)
            {
                if (portraitStage.sprite == null && chrome != null && chrome.BackgroundSprite != null)
                {
                    portraitStage.sprite = chrome.BackgroundSprite;
                    portraitStage.type = Image.Type.Sliced;
                    portraitStage.pixelsPerUnitMultiplier = StageCornerMultiplier;
                }

                portraitStage.color = chrome != null ? Opaque(chrome.ResolveBackgroundColor(type)) : FallbackStage;
            }

            Color pedestal = chrome != null ? Opaque(chrome.ResolvePedestalColor(type)) : FallbackRays;
            SetRaysColor(ColorAId, pedestal);
            SetRaysColor(ColorBId, Color.Lerp(pedestal, Color.white, 0.55f));
        }

        private void EnsureOddsRowCount(int count)
        {
            if (oddsRowTemplate == null)
                return;
            while (_rows.Count < count)
            {
                RectTransform copy = Instantiate(oddsRowTemplate, oddsRowTemplate.parent);
                copy.name = "Odds" + _rows.Count;
                copy.SetSiblingIndex(oddsRowTemplate.GetSiblingIndex() + 1 + _rows.Count);
                copy.gameObject.SetActive(true);
                _rows.Add(BindRow(copy));
            }
        }

        private static OddsRow BindRow(RectTransform rect)
        {
            var row = new OddsRow
            {
                rect = rect,
                group = rect.GetComponent<CanvasGroup>(),
                highlight = FindPart<Image>(rect, "Highlight"),
                dot = FindPart<Image>(rect, "Dot"),
                name = FindPart<TextMeshProUGUI>(rect, "Name"),
                rarity = FindPart<TextMeshProUGUI>(rect, "Rarity"),
                owned = FindPart<TextMeshProUGUI>(rect, "Owned"),
                percent = FindPart<TextMeshProUGUI>(rect, "Percent"),
            };
            if (row.group == null)
                row.group = rect.gameObject.AddComponent<CanvasGroup>();
            return row;
        }

        private static T FindPart<T>(Transform root, string name) where T : Component
        {
            Transform found = root.Find(name);
            return found != null && found.TryGetComponent(out T component) ? component : null;
        }

        private static Color RarityColor(MoveLearnPreviewRow move)
        {
            if (move == null || string.IsNullOrEmpty(move.rarityLabel))
                return Muted;
            return System.Enum.TryParse(move.rarityLabel, out RarityTier rarity) ? LibraryCardRarityColors.For(rarity) : Muted;
        }

        /// <summary>Sample content for the authored prefab, so it can be laid out by hand. Runtime rebinds it all.</summary>
        private void BindPreview()
        {
            SetText(title, StarUpCopy.StarUpTitle);
            SetText(nameLabel, "Chainling");
            SetText(subtitle, "Reached 3 stars!");
            Sprite typeSprite = typePalette != null ? typePalette.GetIcon(ChainlingType.Node) : null;
            if (typeIcon != null)
            {
                typeIcon.sprite = typeSprite;
                typeIcon.enabled = typeSprite != null;
            }

            if (cycleIcon != null)
            {
                cycleIcon.Configure(cyclePalette);
                cycleIcon.SetCycleFromRebirthCount(0, true);
            }

            if (portraitStage != null)
            {
                IChainlingTypeChromePalette chrome = TypeChrome;
                portraitStage.color = chrome != null ? Opaque(chrome.ResolveBackgroundColor(ChainlingType.Node)) : FallbackStage;
            }

            if (stars != null)
                stars.SetRating(3, true, false);

            SetText(rollHeader, "Move roll  ·  Star 3");
            SetText(rollCounter, "Roll 1 of 2");
            SetBarSplit(0.3f, 1f);
            if (needle != null)
                SetNeedle(0.15f);
            SetText(hitCaption, "New move  30%");
            SetText(missCaption, "No move  70%");
            SetText(oddsHeader, StarUpCopy.OddsHeader);
            if (oddsRowTemplate != null)
            {
                SetText(FindPart<TextMeshProUGUI>(oddsRowTemplate, "Name"), "Sample Move");
                SetText(FindPart<TextMeshProUGUI>(oddsRowTemplate, "Rarity"), "Uncommon");
                SetText(FindPart<TextMeshProUGUI>(oddsRowTemplate, "Owned"), "Owned ×1");
                SetText(FindPart<TextMeshProUGUI>(oddsRowTemplate, "Percent"), "11%");
            }

            SetText(moreOdds, "+1 more");
            SetText(rollPrompt, "Will Chainling learn a new move?");
            SetText(resultTitle, StarUpCopy.NewMoveResult);
            SetText(resultDetail, "Sample Move");
            SetTextAlpha(resultTitle, 0.35f);
            SetTextAlpha(resultDetail, 0.35f);
            SetText(nextHeader, StarUpCopy.NextCycleHeader);
            SetText(cycleNote, "Begin Cycle II on its GROWTH page for 1,000 RAM: stars reset and its stats rise for good.");
            SetText(errorNote, StarUpCopy.ErrorNote);
            SetText(continueLabel, StarUpCopy.RollButtonLabel);
            if (dimmer != null)
                SetAlpha(dimmer, DimmerAlpha);
        }

        // ---------------------------------------------------------------- intro

        private Sequence BuildIntro(StarUpSummary summary)
        {
            float stampInterval = presentation != null ? presentation.starStampInterval : 0.34f;

            rootGroup.alpha = 1f;
            rootGroup.blocksRaycasts = true;
            SetAlpha(dimmer, 0f);
            cardGroup.alpha = 0f;
            card.localScale = Vector3.one;
            card.anchoredPosition = _cardRest + new Vector2(0f, 90f);
            if (titlePanel != null)
                titlePanel.localScale = _titleRestScale * 0.6f;
            if (portrait != null)
                portrait.rectTransform.localScale = _portraitRestScale * 0.6f;
            if (subtitle != null)
                subtitle.alpha = 0f;
            if (rollGroup != null)
                rollGroup.alpha = 0f;
            if (nextGroup != null)
                nextGroup.alpha = 0f;
            for (int i = 0; i < _rows.Count; i++)
            {
                if (_rows[i].group != null)
                    _rows[i].group.alpha = 0f;
            }

            SetTextAlpha(rollPrompt, 0f);
            HideButton();
            SetRaysFloat(IntensityId, 0f);

            Sequence sequence = DOTween.Sequence().SetUpdate(true).SetTarget(this);
            sequence.Insert(0f, dimmer.DOFade(DimmerAlpha, 0.22f).SetEase(Ease.OutSine));
            sequence.Insert(0f, cardGroup.DOFade(1f, 0.2f).SetEase(Ease.OutSine));
            sequence.Insert(0f, card.DOAnchorPosY(_cardRest.y - 8f, 0.42f).SetEase(Ease.OutCubic));
            sequence.Insert(0.42f, card.DOAnchorPosY(_cardRest.y, 0.12f).SetEase(Ease.OutBack));
            if (titlePanel != null)
            {
                sequence.Insert(0.12f, titlePanel.DOScale(_titleRestScale * 1.06f, 0.26f).SetEase(Ease.OutBack));
                sequence.Insert(0.38f, titlePanel.DOScale(_titleRestScale, 0.12f).SetEase(Ease.InOutSine));
            }

            sequence.InsertCallback(0.16f, () => PlaySound(presentation != null ? presentation.starUpFanfareSound : null));
            if (rays != null)
                sequence.Insert(0.42f, DOVirtual.Float(0f, 1f, 0.6f, value => SetRaysFloat(IntensityId, value)).SetEase(Ease.OutSine));
            if (portrait != null)
                sequence.Insert(0.42f, portrait.rectTransform.DOScale(_portraitRestScale, 0.34f).SetEase(Ease.OutBack));

            float at = 0.72f;
            int gained = summary.StarsGained;
            if (gained > 0)
            {
                for (int i = 0; i < gained; i++)
                {
                    int filled = summary.previousStars + i + 1;
                    sequence.InsertCallback(at + (i * stampInterval), () => StampStar(filled));
                }

                at += (gained * stampInterval) + 0.12f;
            }
            else if (summary.MasteryCycles > 0)
            {
                sequence.InsertCallback(at, SweepStars);
                at += 0.85f;
            }

            if (subtitle != null)
            {
                sequence.Insert(at, DOVirtual.Float(0f, 1f, 0.24f, value => subtitle.alpha = value).SetEase(Ease.OutSine));
                sequence.Insert(at, subtitle.rectTransform.DOPunchScale(Vector3.one * 0.12f, 0.3f, 6, 0.6f));
            }

            at += 0.22f;
            at = InsertRollEntrance(sequence, at);
            if (nextGroup != null)
                sequence.Insert(at, nextGroup.DOFade(1f, 0.26f).SetEase(Ease.OutSine));
            at += 0.26f;
            sequence.AppendInterval(Mathf.Max(0f, at - sequence.Duration(false)));
            return sequence;
        }

        /// <summary>The roll section arrives: the chance bar grows to its split, the odds rows drop in, then the question.</summary>
        private float InsertRollEntrance(Sequence sequence, float at)
        {
            StarUpRoll roll = CurrentRoll;
            float gate = roll != null && roll.hasRoll ? Mathf.Clamp01(roll.gatePercent / 100f) : 0f;
            if (rollGroup != null)
                sequence.Insert(at, rollGroup.DOFade(1f, 0.18f));
            SetBarSplit(gate, 0f);
            SetTextAlpha(hitCaption, 0f);
            SetTextAlpha(missCaption, 0f);
            sequence.Insert(at + 0.06f, DOVirtual.Float(0f, 1f, 0.36f, value => SetBarSplit(gate, value)).SetEase(Ease.OutCubic));
            sequence.Insert(at + 0.3f, DOVirtual.Float(0f, 1f, 0.2f, value =>
            {
                SetTextAlpha(hitCaption, value);
                SetTextAlpha(missCaption, value);
            }));
            at += 0.36f;
            int rows = roll != null ? Mathf.Min(roll.odds.Count, _rows.Count) : 0;
            for (int i = 0; i < rows; i++)
            {
                OddsRow row = _rows[i];
                if (row.group != null)
                {
                    row.group.alpha = 0f;
                    sequence.Insert(at + (i * 0.06f), row.group.DOFade(1f, 0.16f).SetEase(Ease.OutSine));
                }
            }

            at += (rows * 0.06f) + 0.1f;
            sequence.Insert(at, DOVirtual.Float(0f, 1f, 0.22f, value => SetTextAlpha(rollPrompt, value)).SetEase(Ease.OutSine));
            if (rollPrompt != null)
                sequence.Insert(at, rollPrompt.rectTransform.DOPunchScale(Vector3.one * 0.06f, 0.26f, 6, 0.6f));
            return at + 0.2f;
        }

        private void HandleIntroComplete()
        {
            _intro = null;
            EnterRollWait();
        }

        /// <summary>A roll's odds are up: ROLL FOR MOVE waits, or, for a roll with nothing to reveal, its result shows.</summary>
        private void EnterRollWait()
        {
            StarUpRoll roll = CurrentRoll;
            if (roll != null && roll.CanReveal)
            {
                Phase = StarUpPanelPhase.AwaitingRoll;
                ShowButton(StarUpCopy.RollButtonLabel);
                return;
            }

            ShowResult(roll, false);
            EnterResultWait();
        }

        /// <summary>A result is up: NEXT ROLL or CONTINUE waits.</summary>
        private void EnterResultWait()
        {
            Phase = MoreRolls ? StarUpPanelPhase.AwaitingNext : StarUpPanelPhase.AwaitingContinue;
            ShowButton(StarUpCopy.ButtonLabel(false, MoreRolls));
        }

        private void StampStar(int filled)
        {
            Tween gain = stars != null ? stars.PlayStarGain(filled, 0.3f) : null;
            if (gain != null)
            {
                gain.timeScale = _intro != null && _intro.IsActive() ? _intro.timeScale : 1f;
                gain.Play();
                _sideTweens.Add(gain);
            }

            PlaySound(presentation != null ? presentation.starStampSound : null);
            UiHapticsService.Instance?.TriggerConfirm();
            BurstSparkles(StarCell(filled - 1));
        }

        private void SweepStars()
        {
            Tween sweep = stars != null ? stars.PlayMasteryCycle(0.8f) : null;
            if (sweep != null)
            {
                sweep.timeScale = _intro != null && _intro.IsActive() ? _intro.timeScale : 1f;
                sweep.Play();
                _sideTweens.Add(sweep);
            }

            PlaySound(presentation != null ? presentation.starStampSound : null);
            UiHapticsService.Instance?.TriggerConfirm();
            for (int i = 0; i < CombatConstants.STAR_MAX; i += 2)
                BurstSparkles(StarCell(i), 2);
        }

        // ---------------------------------------------------------------- the roll

        /// <summary>
        /// Reveals the roll the battle already made. The needle sweeps the bar, slowing, and stops inside the side the
        /// roll landed on (never on the line between them). A pass then steps through the move list to the move it taught.
        /// </summary>
        private Tween StartRoll()
        {
            StarUpRoll roll = CurrentRoll;
            if (roll == null || !roll.CanReveal)
                return null;

            Phase = StarUpPanelPhase.Rolling;
            HideButton();
            _unskippableUntil = Time.unscaledTime + RollUnskippableSeconds;
            _inputUnlockTime = Time.unscaledTime + InputDebounceSeconds;
            _roll = BuildRollSequence(roll);
            _roll.OnComplete(HandleRollComplete);
            return _roll;
        }

        private Sequence BuildRollSequence(StarUpRoll roll)
        {
            float sweepSeconds = presentation != null ? presentation.rollSweepSeconds : 2.1f;
            float pickSeconds = presentation != null ? presentation.rollPickSeconds : 1.5f;
            float gate = Mathf.Clamp01(roll.gatePercent / 100f);
            bool passed = roll.gatePassed;
            // Somewhere well inside the side it landed on.
            float target = passed
                ? Mathf.Lerp(0.15f, 0.85f, Random.value) * gate
                : gate + Mathf.Lerp(0.3f, 0.85f, Random.value) * (1f - gate);
            if (passed && gate <= 0f)
                target = 0.01f;
            // Two full round trips, then out to the stop, always finishing left to right.
            float distance = 4f + target;

            Sequence sequence = DOTween.Sequence().SetUpdate(true).SetTarget(this);
            sequence.Insert(0f, DOVirtual.Float(1f, 0f, 0.15f, value => SetTextAlpha(rollPrompt, value)));
            sequence.InsertCallback(0.05f, () =>
            {
                _sweepLastDistance = 0f;
                SetNeedle(0f);
                if (needle != null)
                    needle.gameObject.SetActive(true);
            });
            sequence.Insert(0.05f, DOVirtual.Float(0f, 1f, sweepSeconds, progress =>
            {
                float eased = 1f - Mathf.Pow(1f - progress, 3f);
                OnSweep(distance * eased, gate);
            }).SetEase(Ease.Linear));

            float at = 0.05f + sweepSeconds;
            sequence.InsertCallback(at, () => LandNeedle(passed));
            if (!passed)
            {
                sequence.InsertCallback(at + 0.18f, () => ShowResult(roll, true));
                at += 0.18f + 0.7f;
            }
            else
            {
                sequence.InsertCallback(at, () => PlaySound(presentation != null ? presentation.rollPassSound : null));
                at += 0.4f;
                int picked = roll.learned ? roll.PickedOddsIndex : -1;
                int shown = Mathf.Min(roll.odds.Count, _rows.Count);
                if (picked >= 0 && picked < shown)
                {
                    InsertMovePick(sequence, at, pickSeconds, shown, picked);
                    at += pickSeconds + 0.12f;
                }

                sequence.InsertCallback(at, () => ShowResult(roll, true));
                at += roll.learned ? LandHoldSeconds : 0.6f;
            }

            sequence.AppendInterval(Mathf.Max(0f, at - sequence.Duration(false)));
            return sequence;
        }

        /// <summary>The highlight steps down the move list, slowing, for two laps and on to the move the roll taught.</summary>
        private void InsertMovePick(Sequence sequence, float at, float seconds, int shown, int picked)
        {
            int steps = (2 * shown) + picked;
            for (int step = 0; step <= steps; step++)
            {
                float u = steps > 0 ? step / (float)steps : 1f;
                float time = at + (seconds * (1f - Mathf.Sqrt(1f - u)));
                int index = step % shown;
                bool last = step == steps;
                sequence.InsertCallback(time, () =>
                {
                    if (last)
                        LandOnMove(index);
                    else
                        HighlightMove(index);
                });
            }
        }

        private void OnSweep(float distance, float gate)
        {
            float x = PingPong(distance);
            float previousX = PingPong(_sweepLastDistance);
            bool bounced = Mathf.FloorToInt(distance) != Mathf.FloorToInt(_sweepLastDistance);
            bool crossed = gate > 0f && gate < 1f && (previousX - gate) * (x - gate) < 0f;
            _sweepLastDistance = distance;
            SetNeedle(x);
            if ((bounced || crossed) && Time.unscaledTime - _lastTickTime >= TickMinGap)
            {
                _lastTickTime = Time.unscaledTime;
                PlaySound(presentation != null ? presentation.rollTickSound : null);
            }
        }

        private static float PingPong(float distance)
        {
            float wrapped = Mathf.Repeat(distance, 2f);
            return wrapped <= 1f ? wrapped : 2f - wrapped;
        }

        /// <summary>The needle stops: the side it landed on flashes, the other side dims.</summary>
        private void LandNeedle(bool passed)
        {
            UiHapticsService.Instance?.TriggerConfirm();
            if (needle != null)
                _sideTweens.Add(needle.DOPunchScale(new Vector3(0.35f, 0.12f, 0f), 0.26f, 6, 0.6f).SetUpdate(true));

            Image landed = passed ? hitFill : missFill;
            Image other = passed ? missFill : hitFill;
            if (landed != null)
            {
                Color rest = passed ? _hitFillRest : _missFillRest;
                Color flash = passed ? Color.Lerp(rest, Color.white, 0.6f) : Color.Lerp(rest, Cream, 0.35f);
                Sequence glow = DOTween.Sequence().SetUpdate(true).SetTarget(landed);
                glow.Append(landed.DOColor(flash, 0.08f));
                glow.Append(landed.DOColor(rest, 0.4f));
                _sideTweens.Add(glow);
            }

            if (other != null)
            {
                Color dim = (passed ? _missFillRest : _hitFillRest) * new Color(1f, 1f, 1f, 0.45f);
                _sideTweens.Add(other.DOColor(dim, 0.3f).SetUpdate(true));
            }

            TextMeshProUGUI otherCaption = passed ? missCaption : hitCaption;
            if (otherCaption != null)
                _sideTweens.Add(DOVirtual.Float(1f, 0.4f, 0.3f, value => SetTextAlpha(otherCaption, value)).SetUpdate(true));
            if (passed && hitCaption != null)
                _sideTweens.Add(hitCaption.rectTransform.DOPunchScale(Vector3.one * 0.18f, 0.3f, 6, 0.6f).SetUpdate(true));
        }

        private void HighlightMove(int index)
        {
            for (int i = 0; i < _rows.Count; i++)
            {
                if (_rows[i].highlight != null)
                    SetAlpha(_rows[i].highlight, i == index ? 0.4f : 0f);
            }

            PlaySound(presentation != null ? presentation.rollTickSound : null);
        }

        /// <summary>The move list stops on the move the roll taught: its row lights in its rarity colour, the others dim.</summary>
        private void LandOnMove(int index)
        {
            for (int i = 0; i < _rows.Count; i++)
            {
                OddsRow row = _rows[i];
                if (row.highlight != null)
                    SetAlpha(row.highlight, 0f);
                if (i != index && row.group != null)
                    _sideTweens.Add(row.group.DOFade(0.45f, 0.25f).SetUpdate(true));
            }

            if (index < 0 || index >= _rows.Count)
                return;

            OddsRow landed = _rows[index];
            if (landed.highlight != null)
            {
                Color lit = landed.rarityColor;
                lit.a = 0.85f;
                landed.highlight.color = lit;
                Color rest = landed.rarityColor;
                rest.a = 0.45f;
                _sideTweens.Add(landed.highlight.DOColor(rest, 0.5f).SetUpdate(true));
            }

            _sideTweens.Add(landed.rect.DOPunchScale(Vector3.one * 0.05f, 0.3f, 6, 0.6f).SetUpdate(true));
            BurstSparkles(landed.percent != null ? landed.percent.rectTransform : landed.rect, 3);
        }

        /// <summary>
        /// The result, stamped in: NEW MOVE! and the move, or NO NEW MOVE (with a thud and a small shake, so a miss
        /// reads at a glance), or COULDN'T CONFIRM with its note. Without animation for a roll that had nothing to reveal.
        /// </summary>
        private void ShowResult(StarUpRoll roll, bool animate)
        {
            SetTextAlpha(rollPrompt, 0f);
            string result = StarUpCopy.RollResult(roll);
            SetText(resultTitle, result);
            bool learned = roll != null && roll.learned;
            bool missed = roll != null && roll.hasRoll && !roll.learned && roll.outcome == ProgressionGrantOutcome.NoFolioIssued;
            bool unconfirmed = StarUpCopy.IsUnconfirmed(roll);
            if (resultTitle != null)
                resultTitle.color = learned ? Gold : unconfirmed ? SoftRed : Cream;

            string detail = learned ? StarUpCopy.LearnedMoveLine(roll) : "";
            SetText(resultDetail, detail);
            if (resultDetail != null)
                resultDetail.color = learned && roll.hasMoveDetails ? LibraryCardRarityColors.For(roll.moveRarity) : Gold;

            SetText(errorNote, unconfirmed ? StarUpCopy.ErrorNote : "");
            if (errorNote != null)
                errorNote.gameObject.SetActive(unconfirmed);

            if (!animate || resultTitle == null)
            {
                SetTextAlpha(resultTitle, 1f);
                SetTextAlpha(resultDetail, 1f);
                return;
            }

            RectTransform stamp = resultTitle.rectTransform;
            stamp.localScale = Vector3.one * 1.7f;
            stamp.localRotation = Quaternion.Euler(0f, 0f, missed ? -4f : 0f);
            SetTextAlpha(resultTitle, 0f);
            Sequence land = DOTween.Sequence().SetUpdate(true).SetTarget(stamp);
            land.Join(DOVirtual.Float(0f, 1f, 0.12f, value => SetTextAlpha(resultTitle, value)));
            land.Join(stamp.DOScale(1f, 0.18f).SetEase(Ease.OutQuad));
            land.Insert(0.22f, DOVirtual.Float(0f, 1f, 0.2f, value => SetTextAlpha(resultDetail, value)));
            _sideTweens.Add(land);

            if (learned)
            {
                PlaySound(presentation != null ? presentation.moveLearnedSound : null);
                UiHapticsService.Instance?.TriggerCaptureSuccess();
                BurstSparkles(stamp, 4);
                _sideTweens.Add(stamp.DOPunchScale(Vector3.one * 0.16f, 0.34f, 6, 0.6f).SetDelay(0.18f).SetUpdate(true));
            }
            else if (missed)
            {
                PlaySound(presentation != null ? presentation.moveMissedSound : null);
                UiHapticsService.Instance?.TriggerSelection();
                Shake(card, 9f, 0.24f);
            }
        }

        private void HandleRollComplete()
        {
            _roll = null;
            _inputUnlockTime = Time.unscaledTime + InputDebounceSeconds;
            StarUpRoll roll = CurrentRoll;
            if (roll != null && roll.learned && roll.grant != null)
            {
                _pendingCard = roll;
                Phase = StarUpPanelPhase.ShowingCard;
                return;
            }

            EnterResultWait();
        }

        /// <summary>The next roll's odds slide in over the last result; ROLL FOR MOVE waits again.</summary>
        private Tween ShowNextRoll()
        {
            if (!MoreRolls)
                return null;

            Phase = StarUpPanelPhase.Rolling;
            HideButton();
            _unskippableUntil = Time.unscaledTime;
            BindRoll(_rollIndex + 1);
            if (rollGroup != null)
                rollGroup.alpha = 0f;
            SetTextAlpha(rollPrompt, 0f);
            Sequence sequence = DOTween.Sequence().SetUpdate(true).SetTarget(this);
            float end = InsertRollEntrance(sequence, 0.04f);
            sequence.AppendInterval(Mathf.Max(0f, end - sequence.Duration(false)));
            sequence.OnComplete(() =>
            {
                _roll = null;
                EnterRollWait();
            });
            _roll = sequence;
            return sequence;
        }

        // ---------------------------------------------------------------- the button

        private void ShowButton(string label)
        {
            SetText(continueLabel, label);
            _inputUnlockTime = Mathf.Max(_inputUnlockTime, Time.unscaledTime + 0.12f);
            if (continueGroup != null)
            {
                continueGroup.DOKill();
                _sideTweens.Add(continueGroup.DOFade(1f, 0.16f).SetUpdate(true));
                continueGroup.interactable = true;
                continueGroup.blocksRaycasts = true;
            }

            if (continueButton != null)
                continueButton.interactable = true;
            SetContinueSelected(true);
        }

        private void HideButton()
        {
            if (continueGroup != null)
            {
                continueGroup.DOKill();
                continueGroup.alpha = 0f;
                continueGroup.interactable = false;
                continueGroup.blocksRaycasts = false;
            }

            if (continueButton != null)
                continueButton.interactable = false;
            SetContinueSelected(false);
        }

        private void SetContinueSelected(bool selected)
        {
            if (continueVisual != null)
                continueVisual.SetSelected(selected);
        }

        private void PlaySound(SoundEventSO sound)
        {
            if (sound == null)
                return;
            ICombatAudioBridge bridge = CombatUiSfxResolver.ResolveAudioBridge(null, ref _audioBridge);
            bridge?.PlayOneShot(sound);
        }

        // ---------------------------------------------------------------- bar

        /// <summary>The bar split at <paramref name="gate"/>; <paramref name="grow"/> 0..1 grows each side out from its end.</summary>
        private void SetBarSplit(float gate, float grow)
        {
            grow = Mathf.Clamp01(grow);
            if (hitFill != null)
            {
                RectTransform rect = hitFill.rectTransform;
                rect.anchorMin = new Vector2(0f, 0f);
                rect.anchorMax = new Vector2(gate * grow, 1f);
                rect.offsetMin = Vector2.zero;
                rect.offsetMax = Vector2.zero;
                hitFill.enabled = gate > 0f;
            }

            if (missFill != null)
            {
                RectTransform rect = missFill.rectTransform;
                rect.anchorMin = new Vector2(1f - ((1f - gate) * grow), 0f);
                rect.anchorMax = new Vector2(1f, 1f);
                rect.offsetMin = Vector2.zero;
                rect.offsetMax = Vector2.zero;
                missFill.enabled = gate < 1f;
            }

            if (barBoundary != null)
            {
                RectTransform rect = barBoundary.rectTransform;
                rect.anchorMin = new Vector2(gate, 0f);
                rect.anchorMax = new Vector2(gate, 1f);
                rect.anchoredPosition = Vector2.zero;
                barBoundary.enabled = gate > 0f && gate < 1f && grow >= 1f;
            }
        }

        private void SetNeedle(float x)
        {
            if (needle == null)
                return;
            needle.anchorMin = new Vector2(Mathf.Clamp01(x), 0.5f);
            needle.anchorMax = needle.anchorMin;
            needle.anchoredPosition = Vector2.zero;
        }

        private void Shake(RectTransform target, float strength, float seconds)
        {
            if (target == null)
                return;
            Vector2 rest = target == card ? _cardRest : target.anchoredPosition;
            Tween shake = DOVirtual.Float(0f, 1f, seconds, t =>
            {
                float offset = Mathf.Sin(t * Mathf.PI * 9f) * strength * (1f - t);
                target.anchoredPosition = rest + new Vector2(offset, 0f);
            }).SetUpdate(true).OnKill(() =>
            {
                if (target != null)
                    target.anchoredPosition = rest;
            });
            _sideTweens.Add(shake);
        }

        // ---------------------------------------------------------------- sparkles

        private RectTransform StarCell(int index)
        {
            if (stars == null)
                return null;
            Transform layout = stars.transform.Find("StarRowLayout");
            if (layout == null || index < 0 || index >= layout.childCount)
                return stars.transform as RectTransform;
            return layout.GetChild(index) as RectTransform;
        }

        private void BurstSparkles(RectTransform at, int count = 4)
        {
            if (at == null || sparkles.Count == 0 || sparkleLayer == null)
                return;

            Vector3 centre = sparkleLayer.InverseTransformPoint(at.TransformPoint(at.rect.center));
            for (int i = 0; i < count; i++)
            {
                RectTransform sparkle = sparkles[_nextSparkle];
                _nextSparkle = (_nextSparkle + 1) % sparkles.Count;
                if (sparkle == null)
                    continue;
                sparkle.DOKill();
                float angle = (i / (float)count) * Mathf.PI * 2f + Random.Range(-0.4f, 0.4f);
                float radius = Random.Range(56f, 96f);
                sparkle.anchoredPosition = new Vector2(centre.x + Mathf.Cos(angle) * radius, centre.y + Mathf.Sin(angle) * radius);
                sparkle.localScale = Vector3.zero;
                sparkle.gameObject.SetActive(true);
                Sequence pop = DOTween.Sequence().SetUpdate(true).SetTarget(sparkle);
                pop.AppendInterval(i * 0.05f);
                pop.Append(sparkle.DOScale(1f, 0.12f).SetEase(Ease.OutBack));
                pop.Append(sparkle.DOScale(0f, 0.22f).SetEase(Ease.InSine));
                pop.OnComplete(() => sparkle.gameObject.SetActive(false));
                _sideTweens.Add(pop);
            }
        }

        // ---------------------------------------------------------------- rays

        private void UpdateRaysGrid()
        {
            Rect rect = rays.rectTransform.rect;
            float pixel = ResolveArtPixel();
            SetRaysVector(GridId, new Vector4(Mathf.Max(1f, rect.width / pixel), Mathf.Max(1f, rect.height / pixel), 0f, 0f));
        }

        private float ResolveArtPixel()
        {
            Canvas canvas = GetComponentInParent<Canvas>();
            RectTransform canvasRect = canvas != null ? canvas.rootCanvas.transform as RectTransform : null;
            float height = canvasRect != null ? canvasRect.rect.height : 1333f;
            return Mathf.Max(1f, height / Mathf.Max(60f, artPixelRows));
        }

        // The portrait card masks the rays to its rounded shape, and a mask renders a copy of the material: set every
        // property on that copy too, or the change never shows.
        private void SetRaysFloat(int id, float value)
        {
            if (_raysInstance != null)
                _raysInstance.SetFloat(id, value);
            Material rendered = RenderedRaysMaterial();
            if (rendered != null && rendered != _raysInstance)
                rendered.SetFloat(id, value);
        }

        private void SetRaysColor(int id, Color value)
        {
            if (_raysInstance != null)
                _raysInstance.SetColor(id, value);
            Material rendered = RenderedRaysMaterial();
            if (rendered != null && rendered != _raysInstance)
                rendered.SetColor(id, value);
        }

        private void SetRaysVector(int id, Vector4 value)
        {
            if (_raysInstance != null)
                _raysInstance.SetVector(id, value);
            Material rendered = RenderedRaysMaterial();
            if (rendered != null && rendered != _raysInstance)
                rendered.SetVector(id, value);
        }

        private Material RenderedRaysMaterial()
        {
            if (rays == null || _raysInstance == null || !rays.isActiveAndEnabled)
                return null;
            return rays.materialForRendering;
        }

        // ---------------------------------------------------------------- building

        private static CombatStarUpPanelView NewView(Transform parent)
        {
            var root = new GameObject(ObjectName, typeof(RectTransform), typeof(CanvasRenderer), typeof(Image), typeof(CanvasGroup));
            root.transform.SetParent(parent, false);
            return root.AddComponent<CombatStarUpPanelView>();
        }

        private void Build(StarUpPanelStyle style)
        {
            RectTransform root = (RectTransform)transform;
            Stretch(root);

            dimmer = GetComponent<Image>();
            dimmer.color = new Color(DimmerColor.r, DimmerColor.g, DimmerColor.b, 0f);
            dimmer.raycastTarget = true;
            rootGroup = GetComponent<CanvasGroup>();
            accelerateButton = GetComponent<Button>();
            if (accelerateButton == null)
                accelerateButton = gameObject.AddComponent<Button>();
            accelerateButton.transition = Selectable.Transition.None;
            accelerateButton.navigation = new Navigation { mode = Navigation.Mode.None };

            card = NewRect("Card", root);
            Place(card, new Vector2(0f, -50f), new Vector2(CardWidth, CardHeight));
            cardGroup = card.gameObject.AddComponent<CanvasGroup>();

            Image backdrop = NewImage("Backdrop", card, PanelGreen);
            Stretch(backdrop.rectTransform);
            CopyImageLook(style.plateTemplate, backdrop, opaque: true);
            backdrop.raycastTarget = true;
            CloneStretched(style.scanlineTemplate, card, "ScanlineWindow");
            CloneStretched(style.frameTemplate, card, "Frame");

            BuildNameBar(style);
            BuildPortraitStage(style);
            BuildStarsAndSubtitle(style);

            Image divider = NewImage("Divider", card, FrameGreen);
            Place(divider.rectTransform, new Vector2(DividerX, (PanelTop + PanelBottom) * 0.5f), new Vector2(FrameLineWidth, PanelTop - PanelBottom));

            BuildDetailsColumn(style);
            BuildContinue(style);
            BuildTitlePanel(style);
            BuildSparkles();

            // Every label reads in capitals, borrowed parts included.
            foreach (TextMeshProUGUI text in GetComponentsInChildren<TextMeshProUGUI>(true))
                text.fontStyle |= FontStyles.UpperCase;
        }

        private void BuildTitlePanel(StarUpPanelStyle style)
        {
            titlePanel = NewRect("TitlePanel", card);
            titlePanel.anchorMin = titlePanel.anchorMax = new Vector2(0.5f, 1f);
            titlePanel.pivot = new Vector2(0.5f, 0.5f);
            titlePanel.anchoredPosition = new Vector2(0f, -4f);
            titlePanel.sizeDelta = new Vector2(760f, 116f);

            Image plate = NewImage("Plate", titlePanel, PanelGreen);
            Stretch(plate.rectTransform);
            CopyImageLook(style.plateTemplate, plate, opaque: true);
            CloneStretched(style.frameTemplate, titlePanel, "Frame");

            title = NewText("StarUpTitle", titlePanel, style.font, 76f, TextAlignmentOptions.Center, Gold);
            Stretch(title.rectTransform);
            title.rectTransform.offsetMin = new Vector2(36f, 10f);
            title.rectTransform.offsetMax = new Vector2(-36f, -10f);
            title.enableAutoSizing = true;
            title.fontSizeMin = 44f;
            title.fontSizeMax = 76f;
            if (style.titleTemplate != null)
            {
                title.font = style.titleTemplate.font;
                title.fontSharedMaterial = style.titleTemplate.fontSharedMaterial;
                title.color = style.titleTemplate.color;
                title.enableVertexGradient = style.titleTemplate.enableVertexGradient;
                title.colorGradient = style.titleTemplate.colorGradient;
                title.fontStyle = style.titleTemplate.fontStyle | FontStyles.UpperCase;
                title.characterSpacing = style.titleTemplate.characterSpacing;
            }
        }

        private void BuildNameBar(StarUpPanelStyle style)
        {
            nameBar = NewRect("NameBar", card);
            Place(nameBar, new Vector2(LeftColumnX, 338f), new Vector2(660f, 96f));
            Image plate = NewImage("Plate", nameBar, DarkPlate);
            Stretch(plate.rectTransform);
            CopyImageLook(style.rowPlateTemplate, plate, opaque: true);

            typeIcon = NewImage("TypeIcon", nameBar, Color.white);
            RectTransform iconRect = typeIcon.rectTransform;
            iconRect.anchorMin = iconRect.anchorMax = new Vector2(0f, 0.5f);
            iconRect.pivot = new Vector2(0.5f, 0.5f);
            iconRect.anchoredPosition = new Vector2(54f, 0f);
            iconRect.sizeDelta = new Vector2(68f, 68f);
            typeIcon.preserveAspect = true;

            nameLabel = NewText("ChainlingName", nameBar, style.font, 54f, TextAlignmentOptions.Center, Cream);
            Stretch(nameLabel.rectTransform);
            nameLabel.rectTransform.offsetMin = new Vector2(104f, 6f);
            nameLabel.rectTransform.offsetMax = new Vector2(-104f, -6f);
            nameLabel.enableAutoSizing = true;
            nameLabel.fontSizeMin = 32f;
            nameLabel.fontSizeMax = 54f;

            RectTransform cycleRect;
            if (style.cycleTemplate != null)
            {
                GameObject cycle = Instantiate(style.cycleTemplate.gameObject, nameBar);
                cycle.name = "CycleIcon";
                cycle.SetActive(true);
                cycleRect = (RectTransform)cycle.transform;
                cycleIcon = cycle.GetComponent<CycleIconDisplay>();
            }
            else
            {
                cycleRect = NewRect("CycleIcon", nameBar);
                cycleIcon = cycleRect.gameObject.AddComponent<CycleIconDisplay>();
                cycleIcon.EnsureDefaultLayoutForEditor();
            }

            cycleRect.anchorMin = cycleRect.anchorMax = new Vector2(1f, 0.5f);
            cycleRect.pivot = new Vector2(0.5f, 0.5f);
            cycleRect.anchoredPosition = new Vector2(-54f, 0f);
            cycleRect.sizeDelta = new Vector2(76f, 76f);
            cycleRect.localScale = Vector3.one;
        }

        private void BuildPortraitStage(StarUpPanelStyle style)
        {
            IChainlingTypeChromePalette chrome = style.typeChromePalette as IChainlingTypeChromePalette;

            // A thin frame round the card in the name bar's colour, as thick as the panel frame lines, following the
            // card's rounded shape.
            portraitFrame = NewImage("PortraitFrame", card, DarkPlate);
            CopyImageLook(style.rowPlateTemplate, portraitFrame, opaque: true);
            if (chrome != null && chrome.BackgroundSprite != null)
            {
                portraitFrame.sprite = chrome.BackgroundSprite;
                portraitFrame.type = Image.Type.Sliced;
                portraitFrame.pixelsPerUnitMultiplier = StageCornerMultiplier;
            }

            Place(portraitFrame.rectTransform, new Vector2(LeftColumnX, StageY),
                new Vector2(StageWidth + (2f * FrameLineWidth), StageHeight + (2f * FrameLineWidth)));

            portraitStage = NewImage("PortraitStage", card, FallbackStage);
            Place(portraitStage.rectTransform, new Vector2(LeftColumnX, StageY), new Vector2(StageWidth, StageHeight));
            if (chrome != null && chrome.BackgroundSprite != null)
            {
                portraitStage.sprite = chrome.BackgroundSprite;
                portraitStage.type = Image.Type.Sliced;
                portraitStage.pixelsPerUnitMultiplier = StageCornerMultiplier;
            }

            // The rays stay inside the card's rounded shape.
            Mask mask = portraitStage.gameObject.AddComponent<Mask>();
            mask.showMaskGraphic = true;

            RectTransform raysRect = NewRect("Rays", portraitStage.rectTransform);
            Stretch(raysRect);
            rays = raysRect.gameObject.AddComponent<RawImage>();
            rays.texture = Texture2D.whiteTexture;
            rays.raycastTarget = false;
            if (style.raysMaterial != null)
                rays.material = style.raysMaterial;

            portrait = NewImage("Portrait", portraitStage.rectTransform, Color.white);
            Place(portrait.rectTransform, new Vector2(0f, -6f), new Vector2(320f, 320f));
            portrait.preserveAspect = true;
            portrait.enabled = false;
        }

        private void BuildStarsAndSubtitle(StarUpPanelStyle style)
        {
            starsPlate = NewImage("StarsPlate", card, DarkPlate);
            CopyImageLook(style.rowPlateTemplate, starsPlate, opaque: true);
            Place(starsPlate.rectTransform, new Vector2(LeftColumnX, (StarsPlateTop + PanelBottom) * 0.5f),
                new Vector2(LeftPanelWidth, StarsPlateTop - PanelBottom));

            RectTransform starsRect;
            if (style.starsTemplate != null)
            {
                GameObject copy = Instantiate(style.starsTemplate.gameObject, card);
                copy.name = "Stars";
                copy.SetActive(true);
                starsRect = (RectTransform)copy.transform;
                stars = copy.GetComponent<CompactStarRatingDisplay>();
            }
            else
            {
                starsRect = NewRect("Stars", card);
                starsRect.sizeDelta = new Vector2(234f, 60f);
                stars = starsRect.gameObject.AddComponent<CompactStarRatingDisplay>();
                stars.Configure(style.starArt);
                stars.BuildDefaultLayoutForEditor();
            }

            starsRect.anchorMin = starsRect.anchorMax = new Vector2(0.5f, 0.5f);
            starsRect.pivot = new Vector2(0.5f, 0.5f);
            starsRect.anchoredPosition = new Vector2(LeftColumnX, StarsY);
            starsRect.localScale = Vector3.one * 2.3f;

            subtitle = NewText("Subtitle", card, style.font, 36f, TextAlignmentOptions.Center, Gold);
            Place(subtitle.rectTransform, new Vector2(LeftColumnX, SubtitleY), new Vector2(LeftPanelWidth - 40f, 56f));
            subtitle.enableAutoSizing = true;
            subtitle.fontSizeMin = 24f;
            subtitle.fontSizeMax = 36f;
        }

        /// <summary>
        /// The right column on its dark plate: the roll's header, the NEW MOVE / NO MOVE chance bar with its needle, the
        /// move list with each move's chance, the question and then the result (which takes the spare height), and at
        /// five stars the Cycle note.
        /// </summary>
        private void BuildDetailsColumn(StarUpPanelStyle style)
        {
            rollPlate = NewImage("RollPlate", card, DarkPlate);
            CopyImageLook(style.rowPlateTemplate, rollPlate, opaque: true);
            Place(rollPlate.rectTransform, new Vector2(RightPanelX, (PanelTop + PanelBottom) * 0.5f),
                new Vector2(RightPanelWidth, PanelTop - PanelBottom));
            Color plate = Opaque(rollPlate.color);
            Color subtle = UiContrast.Readable(Muted, plate);

            RectTransform column = NewRect("Details", card);
            column.anchorMin = column.anchorMax = new Vector2(0.5f, 0.5f);
            column.pivot = new Vector2(0.5f, 1f);
            column.anchoredPosition = new Vector2(RightPanelX, PanelTop - PanelPadding);
            column.sizeDelta = new Vector2(RightPanelWidth - (2f * PanelPadding), PanelTop - PanelBottom - (2f * PanelPadding));
            AddVerticalLayout(column, 10f);

            RectTransform roll = NewRect("Roll", column);
            rollGroup = roll.gameObject.AddComponent<CanvasGroup>();
            roll.gameObject.AddComponent<LayoutElement>().flexibleHeight = 1f;
            AddVerticalLayout(roll, 8f);

            RectTransform headerRow = NewRect("RollHeaderRow", roll);
            headerRow.gameObject.AddComponent<LayoutElement>().preferredHeight = 42f;
            rollHeader = NewText("RollHeader", headerRow, style.font, 32f, TextAlignmentOptions.Left, Gold);
            Stretch(rollHeader.rectTransform);
            rollCounter = NewText("RollCounter", headerRow, style.font, 22f, TextAlignmentOptions.Right, subtle);
            Stretch(rollCounter.rectTransform);

            BuildChanceBar(roll, style);

            captions = NewRect("Captions", roll);
            captions.gameObject.AddComponent<LayoutElement>().preferredHeight = 32f;
            hitCaption = NewText("HitCaption", captions, style.font, 24f, TextAlignmentOptions.Left, Gold);
            Stretch(hitCaption.rectTransform);
            missCaption = NewText("MissCaption", captions, style.font, 24f, TextAlignmentOptions.Right, UiContrast.Readable(MissCaptionColor, plate));
            Stretch(missCaption.rectTransform);

            oddsHeader = NewText("OddsHeader", roll, style.font, 22f, TextAlignmentOptions.Left, subtle);
            oddsHeader.text = StarUpCopy.OddsHeader;
            oddsHeader.gameObject.AddComponent<LayoutElement>().preferredHeight = 30f;

            RectTransform oddsList = NewRect("OddsList", roll);
            AddVerticalLayout(oddsList, 4f);
            oddsRowTemplate = BuildOddsRowTemplate(oddsList, style, subtle);
            moreOdds = NewText("MoreOdds", oddsList, style.font, 20f, TextAlignmentOptions.Left, subtle);
            moreOdds.gameObject.AddComponent<LayoutElement>().preferredHeight = 26f;

            // The result area takes the spare height; the question, then the result and its move, sit together in a
            // block centred in it.
            RectTransform result = NewRect("Result", roll);
            LayoutElement resultLayout = result.gameObject.AddComponent<LayoutElement>();
            resultLayout.preferredHeight = 104f;
            resultLayout.minHeight = 104f;
            resultLayout.flexibleHeight = 1f;
            RectTransform block = NewRect("ResultBlock", result);
            block.anchorMin = new Vector2(0f, 0.5f);
            block.anchorMax = new Vector2(1f, 0.5f);
            block.pivot = new Vector2(0.5f, 0.5f);
            block.anchoredPosition = Vector2.zero;
            block.sizeDelta = new Vector2(0f, 104f);
            rollPrompt = NewText("RollPrompt", block, style.font, 30f, TextAlignmentOptions.Center, Cream);
            Stretch(rollPrompt.rectTransform);
            rollPrompt.enableAutoSizing = true;
            rollPrompt.fontSizeMin = 22f;
            rollPrompt.fontSizeMax = 30f;
            resultTitle = NewText("ResultTitle", block, style.font, 52f, TextAlignmentOptions.Center, Gold);
            resultTitle.rectTransform.anchorMin = new Vector2(0f, 0.42f);
            resultTitle.rectTransform.anchorMax = new Vector2(1f, 1f);
            resultTitle.rectTransform.offsetMin = Vector2.zero;
            resultTitle.rectTransform.offsetMax = Vector2.zero;
            resultDetail = NewText("ResultDetail", block, style.font, 30f, TextAlignmentOptions.Center, Gold);
            resultDetail.rectTransform.anchorMin = new Vector2(0f, 0f);
            resultDetail.rectTransform.anchorMax = new Vector2(1f, 0.42f);
            resultDetail.rectTransform.offsetMin = Vector2.zero;
            resultDetail.rectTransform.offsetMax = Vector2.zero;
            resultDetail.enableAutoSizing = true;
            resultDetail.fontSizeMin = 20f;
            resultDetail.fontSizeMax = 30f;
            errorNote = NewText("ErrorNote", roll, style.font, 20f, TextAlignmentOptions.Center, UiContrast.Readable(SoftRed, plate));
            errorNote.textWrappingMode = TextWrappingModes.Normal;

            RectTransform next = NewRect("Next", column);
            nextGroup = next.gameObject.AddComponent<CanvasGroup>();
            AddVerticalLayout(next, 6f);
            nextHeader = NewText("NextHeader", next, style.font, 24f, TextAlignmentOptions.Left, Gold);
            cycleNote = NewText("CycleNote", next, style.font, 22f, TextAlignmentOptions.Left, Cream);
            cycleNote.textWrappingMode = TextWrappingModes.Normal;
        }

        /// <summary>
        /// The bar: NEW MOVE (gold, from the left, as wide as the move chance) and NO MOVE (red) in a dark slot whose rim
        /// is as thick as the frame lines, and the needle.
        /// </summary>
        private void BuildChanceBar(RectTransform parent, StarUpPanelStyle style)
        {
            chanceBar = NewRect("ChanceBar", parent);
            chanceBar.gameObject.AddComponent<LayoutElement>().preferredHeight = 64f;
            Image track = NewImage("Track", chanceBar, SlotColor);
            Stretch(track.rectTransform);
            CopyImageLook(style.rowPlateTemplate, track, opaque: true);
            track.color = SlotColor;

            RectTransform fills = NewRect("FillArea", chanceBar);
            Stretch(fills);
            fills.offsetMin = new Vector2(FrameLineWidth, FrameLineWidth);
            fills.offsetMax = new Vector2(-FrameLineWidth, -FrameLineWidth);
            missFill = NewImage("MissFill", fills, MissFillColor);
            hitFill = NewImage("HitFill", fills, Gold);
            barBoundary = NewImage("Boundary", fills, SlotColor);
            barBoundary.rectTransform.pivot = new Vector2(0.5f, 0.5f);
            barBoundary.rectTransform.sizeDelta = new Vector2(4f, 0f);
            SetBarSplit(0.3f, 1f);

            needle = NewRect("Needle", fills);
            needle.pivot = new Vector2(0.5f, 0.5f);
            needle.sizeDelta = new Vector2(22f, 92f);
            Image shadow = NewImage("Shadow", needle, SlotColor);
            Stretch(shadow.rectTransform);
            Image bar = NewImage("Bar", needle, Cream);
            Stretch(bar.rectTransform);
            bar.rectTransform.offsetMin = new Vector2(7f, 4f);
            bar.rectTransform.offsetMax = new Vector2(-7f, -4f);
            Image cap = NewImage("Cap", needle, Cream);
            RectTransform capRect = cap.rectTransform;
            capRect.anchorMin = new Vector2(0f, 1f);
            capRect.anchorMax = new Vector2(1f, 1f);
            capRect.pivot = new Vector2(0.5f, 1f);
            capRect.offsetMin = new Vector2(3f, -12f);
            capRect.offsetMax = new Vector2(-3f, -3f);
            SetNeedle(0.15f);
        }

        private static RectTransform BuildOddsRowTemplate(Transform parent, StarUpPanelStyle style, Color subtle)
        {
            RectTransform rect = NewRect("OddsRowTemplate", parent);
            rect.gameObject.AddComponent<CanvasGroup>();
            LayoutElement layout = rect.gameObject.AddComponent<LayoutElement>();
            layout.preferredHeight = OddsRowHeight;
            layout.minHeight = OddsRowHeight;

            Image highlight = NewImage("Highlight", rect, Gold);
            Stretch(highlight.rectTransform);
            SetAlpha(highlight, 0f);

            Image dot = NewImage("Dot", rect, Muted);
            RectTransform dotRect = dot.rectTransform;
            dotRect.anchorMin = dotRect.anchorMax = new Vector2(0f, 0.5f);
            dotRect.pivot = new Vector2(0.5f, 0.5f);
            dotRect.anchoredPosition = new Vector2(20f, 0f);
            dotRect.sizeDelta = new Vector2(16f, 16f);

            TextMeshProUGUI name = NewText("Name", rect, style.font, 26f, TextAlignmentOptions.Left, Cream);
            AnchorLeft(name.rectTransform, 44f, 330f);
            name.enableAutoSizing = true;
            name.fontSizeMin = 18f;
            name.fontSizeMax = 26f;
            TextMeshProUGUI rarity = NewText("Rarity", rect, style.font, 20f, TextAlignmentOptions.Left, subtle);
            AnchorLeft(rarity.rectTransform, 384f, 170f);
            TextMeshProUGUI owned = NewText("Owned", rect, style.font, 20f, TextAlignmentOptions.Left, subtle);
            AnchorLeft(owned.rectTransform, 560f, 130f);
            TextMeshProUGUI percent = NewText("Percent", rect, style.font, 26f, TextAlignmentOptions.Right, Cream);
            RectTransform percentRect = percent.rectTransform;
            percentRect.anchorMin = new Vector2(1f, 0f);
            percentRect.anchorMax = new Vector2(1f, 1f);
            percentRect.pivot = new Vector2(1f, 0.5f);
            percentRect.anchoredPosition = new Vector2(-14f, 0f);
            percentRect.sizeDelta = new Vector2(96f, 0f);
            return rect;
        }

        private void BuildContinue(StarUpPanelStyle style)
        {
            if (style.continueTemplate != null)
            {
                GameObject copy = Instantiate(style.continueTemplate.gameObject, card);
                copy.name = "StarUpContinueButton";
                copy.SetActive(true);
                continueButton = copy.GetComponent<Button>();
            }
            else
            {
                Image image = NewImage("StarUpContinueButton", card, new Color(0.55f, 0.58f, 0.6f, 1f));
                image.raycastTarget = true;
                continueButton = image.gameObject.AddComponent<Button>();
                TextMeshProUGUI label = NewText("Label", image.rectTransform, style.font, 38f, TextAlignmentOptions.Center, Color.white);
                Stretch(label.rectTransform);
            }

            RectTransform rect = (RectTransform)continueButton.transform;
            rect.anchorMin = rect.anchorMax = new Vector2(0.5f, 0f);
            rect.pivot = new Vector2(0.5f, 0.5f);
            rect.anchoredPosition = new Vector2(0f, 70f);
            rect.sizeDelta = new Vector2(480f, 88f);
            rect.localScale = Vector3.one;
            continueButton.onClick = new Button.ButtonClickedEvent();
            continueButton.navigation = new Navigation { mode = Navigation.Mode.None };
            continueButton.interactable = false;
            continueLabel = continueButton.GetComponentInChildren<TextMeshProUGUI>(true);
            if (continueLabel != null)
            {
                continueLabel.text = StarUpCopy.RollButtonLabel;
                float size = continueLabel.fontSize;
                continueLabel.enableAutoSizing = true;
                continueLabel.fontSizeMax = size;
                continueLabel.fontSizeMin = Mathf.Min(size, 24f);
                continueLabel.textWrappingMode = TextWrappingModes.NoWrap;
            }

            continueButton.TryGetComponent(out continueVisual);
            if (!continueButton.TryGetComponent(out continueGroup))
                continueGroup = continueButton.gameObject.AddComponent<CanvasGroup>();
        }

        private void BuildSparkles()
        {
            sparkleLayer = NewRect("Sparkles", card);
            Stretch(sparkleLayer);
            sparkles.Clear();
            if (sparkleTexture == null)
                return;

            int tiles = Mathf.Max(1, sparkleTexture.width / Mathf.Max(1, sparkleTexture.height));
            float size = Mathf.Max(24f, 1333f / Mathf.Max(60f, artPixelRows) * 8f);
            for (int i = 0; i < SparklePoolSize; i++)
            {
                RectTransform rect = NewRect("Sparkle", sparkleLayer);
                rect.anchorMin = rect.anchorMax = new Vector2(0.5f, 0.5f);
                rect.sizeDelta = new Vector2(size, size);
                RawImage image = rect.gameObject.AddComponent<RawImage>();
                image.texture = sparkleTexture;
                int tile = i % tiles;
                image.uvRect = new Rect(tile / (float)tiles, 0f, 1f / tiles, 1f);
                image.raycastTarget = false;
                rect.gameObject.SetActive(false);
                sparkles.Add(rect);
            }
        }

        // ---------------------------------------------------------------- helpers

        private static void AddVerticalLayout(RectTransform rect, float spacing)
        {
            VerticalLayoutGroup layout = rect.gameObject.AddComponent<VerticalLayoutGroup>();
            layout.spacing = spacing;
            layout.childAlignment = TextAnchor.UpperLeft;
            layout.childControlWidth = true;
            layout.childControlHeight = true;
            layout.childForceExpandWidth = true;
            layout.childForceExpandHeight = false;
        }

        private static void CopyImageLook(Image template, Image target, bool opaque)
        {
            if (template == null || target == null)
                return;
            target.sprite = template.sprite;
            target.type = template.type;
            target.pixelsPerUnitMultiplier = template.pixelsPerUnitMultiplier;
            target.fillCenter = template.fillCenter;
            Color color = template.color;
            if (opaque)
                color.a = 1f;
            target.color = color;
        }

        private static void CloneStretched(RectTransform template, RectTransform parent, string name)
        {
            if (template == null)
                return;
            GameObject copy = Instantiate(template.gameObject, parent);
            copy.name = name;
            copy.SetActive(true);
            RectTransform rect = (RectTransform)copy.transform;
            rect.anchorMin = template.anchorMin;
            rect.anchorMax = template.anchorMax;
            rect.offsetMin = template.offsetMin;
            rect.offsetMax = template.offsetMax;
            foreach (Graphic graphic in copy.GetComponentsInChildren<Graphic>(true))
                graphic.raycastTarget = false;
        }

        private static RectTransform NewRect(string name, Transform parent)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(parent, false);
            return (RectTransform)go.transform;
        }

        private static Image NewImage(string name, Transform parent, Color color)
        {
            var go = new GameObject(name, typeof(RectTransform), typeof(CanvasRenderer), typeof(Image));
            go.transform.SetParent(parent, false);
            Image image = go.GetComponent<Image>();
            image.color = color;
            image.raycastTarget = false;
            return image;
        }

        private static TextMeshProUGUI NewText(string name, Transform parent, TMP_FontAsset font, float size, TextAlignmentOptions alignment, Color color)
        {
            var go = new GameObject(name, typeof(RectTransform), typeof(CanvasRenderer), typeof(TextMeshProUGUI));
            go.transform.SetParent(parent, false);
            TextMeshProUGUI text = go.GetComponent<TextMeshProUGUI>();
            if (font != null)
                text.font = font;
            text.fontSize = size;
            text.alignment = alignment;
            text.color = color;
            text.fontStyle = FontStyles.Bold | FontStyles.UpperCase;
            text.raycastTarget = false;
            text.textWrappingMode = TextWrappingModes.NoWrap;
            text.overflowMode = TextOverflowModes.Overflow;
            text.richText = true;
            return text;
        }

        private static void SetText(TMP_Text text, string value)
        {
            if (text != null)
                text.text = value ?? "";
        }

        private static void SetTextAlpha(TMP_Text text, float alpha)
        {
            if (text != null)
                text.alpha = alpha;
        }

        private static Color Opaque(Color color)
        {
            color.a = 1f;
            return color;
        }

        private static void Stretch(RectTransform rect)
        {
            rect.anchorMin = Vector2.zero;
            rect.anchorMax = Vector2.one;
            rect.offsetMin = Vector2.zero;
            rect.offsetMax = Vector2.zero;
            rect.localScale = Vector3.one;
        }

        private static void Place(RectTransform rect, Vector2 position, Vector2 size)
        {
            rect.anchorMin = rect.anchorMax = new Vector2(0.5f, 0.5f);
            rect.pivot = new Vector2(0.5f, 0.5f);
            rect.anchoredPosition = position;
            rect.sizeDelta = size;
        }

        private static void AnchorLeft(RectTransform rect, float x, float width)
        {
            rect.anchorMin = new Vector2(0f, 0f);
            rect.anchorMax = new Vector2(0f, 1f);
            rect.pivot = new Vector2(0f, 0.5f);
            rect.anchoredPosition = new Vector2(x, 0f);
            rect.sizeDelta = new Vector2(width, 0f);
        }

        private static void SetAlpha(Graphic graphic, float alpha)
        {
            if (graphic == null)
                return;
            Color color = graphic.color;
            color.a = alpha;
            graphic.color = color;
        }
    }
}
