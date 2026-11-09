using System.Collections.Generic;
using System.Text;
using DG.Tweening;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Chainbound.Combat
{
    /// <summary>
    /// Effects v2 arrows under a HUD card: one up arrow per buff and one down arrow per debuff, the fill
    /// tinted by the type that caused it (an authored outline keeps its own colour), with the turns left
    /// beside it (and a type badge when the template has one). An arrow pops in when its effect is applied and punches when it is refreshed. The details
    /// view (Y from the action menu) lists the same effects one per row with their wording.
    /// Authored as the EffectArrows child of each card in CombatBattleCanvas: this object's rect is the
    /// arrow row, the Cell and Detail templates are cloned per effect (they may be left active for
    /// editing; they are hidden at runtime), and sprites, sizing and tweens are fields here. A card
    /// without it gets a default layout built at runtime.
    /// </summary>
    [DisallowMultipleComponent]
    [RequireComponent(typeof(RectTransform))]
    public class HudCardEffectArrowsView : MonoBehaviour
    {
        public const string DefaultObjectName = "EffectArrows";
        public const int DefaultMaxArrows = 5;

        // Default placement, in fractions of the card: just below its bottom edge.
        private const float DefaultRowTop = -0.03f;
        private const float DefaultRowBottom = -0.31f;
        private const float DefaultDetailRowFraction = 0.27f;
        private const float DefaultDetailWidthInCards = 2.1f;
        private const float FallbackCardWidth = 280f;
        private const float FallbackCardHeight = 96f;

        [Header("Layout")]
        [Tooltip("Holds the arrow cells left to right (HorizontalLayoutGroup).")]
        [SerializeField] private RectTransform row;
        [Tooltip("Inactive template cloned once per effect in the row.")]
        [SerializeField] private HudCardEffectCellView cellTemplate;
        [Tooltip("'+N' after the last arrow when there are more effects than Max Arrows.")]
        [SerializeField] private TMP_Text overflowLabel;
        [Tooltip("Details panel (Y). Anchor and pivot it top-left; it mirrors toward the screen centre on right-side cards.")]
        [SerializeField] private RectTransform details;
        [Tooltip("Inactive template cloned once per effect in the details panel.")]
        [SerializeField] private HudCardEffectCellView detailTemplate;

        [Header("Sprites")]
        [Tooltip("Buff arrow. White art; tinted by the type that caused the effect.")]
        [SerializeField] private Sprite buffArrowSprite;
        [Tooltip("Debuff arrow. Leave empty to use the buff arrow turned upside down.")]
        [SerializeField] private Sprite debuffArrowSprite;
        [Tooltip("Outline around the buff arrow (the cell's Glyph Outline). Never tinted.")]
        [SerializeField] private Sprite buffArrowOutlineSprite;
        [Tooltip("Outline around the debuff arrow. Leave empty to turn the buff outline upside down with the arrow.")]
        [SerializeField] private Sprite debuffArrowOutlineSprite;
        [Tooltip("Wall / barrier effects.")]
        [SerializeField] private Sprite shieldSprite;

        [Header("Row")]
        [SerializeField, Min(1)] private int maxArrows = DefaultMaxArrows;
        [Tooltip("Cells take their height from this rect and their width from the factor below. Off: the template's own LayoutElement sizes win.")]
        [SerializeField] private bool sizeCellsToRowHeight = true;
        [Tooltip("Cell width over height: the square arrow plus the turns/badge column.")]
        [SerializeField, Min(0.5f)] private float cellWidthFactor = 1.45f;
        [Tooltip("Gap between cells as a fraction of the row height (when sizing to the row height).")]
        [SerializeField, Min(0f)] private float cellSpacingFraction = 0.12f;
        [Tooltip("Under a right-side card the row's alignment mirrors (left becomes right), so a long row grows toward the screen centre instead of off the edge.")]
        [SerializeField] private bool mirrorRowOnRightSideCards = true;
        [Tooltip("Alpha of an effect on its last turn, so it reads as fading out.")]
        [SerializeField, Range(0f, 1f)] private float lastTurnAlpha = 0.7f;
        [Tooltip("Turns-left text; {0} is the number. Next-move effects show 1. Font, size and colour come from the template's Turns text.")]
        [SerializeField] private string turnsFormat = "x{0}";
        [Tooltip("Outline on the turns-left number, applied to each clone at runtime (0 = keep the template's look).")]
        [SerializeField, Range(0f, 1f)] private float turnsOutlineWidth = 0.25f;
        [SerializeField] private Color turnsOutlineColor = new Color32(10, 12, 16, 255);

        [Header("Apply / Refresh Tween")]
        [Tooltip("Pop an arrow in when its effect is first applied, and punch it when the effect is refreshed (more turns, a bigger stage).")]
        [SerializeField] private bool animateChanges = true;
        [SerializeField, Min(0.05f)] private float applyDuration = 0.7f;
        [Tooltip("Peak scale while a new arrow pops in (1 = no overshoot).")]
        [SerializeField, Min(1f)] private float applyPeakScale = 2.4f;
        [Tooltip("Degrees the new arrow wiggles while it lands.")]
        [SerializeField] private float applyWiggleDegrees = 28f;
        [SerializeField, Min(0.05f)] private float refreshDuration = 0.55f;
        [Tooltip("Extra scale at the peak of a refresh punch (1 = twice the size).")]
        [SerializeField, Min(0f)] private float refreshPunchScale = 1f;
        [SerializeField] private float refreshWiggleDegrees = 18f;
        [Tooltip("The arrow flashes this colour, then fades back to its type tint.")]
        [SerializeField] private Color flashColor = Color.white;
        [SerializeField, Min(0f)] private float flashDuration = 0.45f;
        [Tooltip("Extra scale punch on the turns number when the effect is applied or refreshed.")]
        [SerializeField, Min(0f)] private float turnsPunchScale = 0.8f;

        [Header("Row / Details Transition")]
        [Tooltip("Y from the action menu: the arrows pinch out, then the detail rows unfold one after another (and back). Scale and alpha only, so it stays cheap on mobile.")]
        [SerializeField] private bool animateTransition = true;
        [Tooltip("Seconds for the outgoing view to pinch away.")]
        [SerializeField, Min(0f)] private float transitionOutDuration = 0.09f;
        [Tooltip("Seconds for each incoming arrow or detail row to land.")]
        [SerializeField, Min(0f)] private float transitionInDuration = 0.18f;
        [Tooltip("Delay between consecutive incoming items.")]
        [SerializeField, Min(0f)] private float transitionStagger = 0.035f;
        [SerializeField] private Ease transitionInEase = Ease.OutBack;

        [Header("Details")]
        [Tooltip("Detail row height, used only when cells size to the row height (Size Cells To Row Height). Otherwise the Detail template's LayoutElement wins.")]
        [SerializeField, Min(8f)] private float detailRowHeight = 26f;
        [SerializeField, Min(0f)] private float detailPadding = 4f;
        [Tooltip("On: the panel is anchored top-left and mirrored at runtime under right-side cards. Off: the panel keeps the anchors, pivot, position and padding authored on this card (mirror it by hand); only its height is fitted.")]
        [SerializeField] private bool growDetailsTowardScreenCenter = true;
        [SerializeField] private Color ruleColor = new Color32(0xAE, 0xB6, 0xC0, 0xFF);

        private RectTransform _card;
        private TypeIconPaletteSO _palette;
        private readonly List<HudCardEffectCellView> _rowCells = new List<HudCardEffectCellView>(DefaultMaxArrows);
        private readonly List<HudCardEffectCellView> _detailCells = new List<HudCardEffectCellView>(8);
        private readonly List<CombatEffectChip> _chips = new List<CombatEffectChip>(8);
        private bool _detailsVisible;
        private bool _hidden;
        private bool _detailsPoseCaptured;
        private Vector2 _detailsAuthoredPosition;
        private bool _rowAlignmentCaptured;
        private TextAnchor _authoredRowAlignment;
        private int _authoredRowPaddingLeft;

        /// <summary>What happened to an effect since the last bind.</summary>
        public enum EffectChange
        {
            None,
            Applied,
            Refreshed,
        }

        private struct SeenEffect
        {
            public int turns;
            public string text;
            public bool positive;
        }

        private readonly Dictionary<string, SeenEffect> _seen = new Dictionary<string, SeenEffect>(8);
        private readonly Dictionary<string, SeenEffect> _seenScratch = new Dictionary<string, SeenEffect>(8);
        private readonly List<EffectChange> _changes = new List<EffectChange>(8);
        private string _ownerId;
        // Changes animate once, on the SetEffects that found them, not on later redraws (Y toggles, hides).
        private bool _playChanges;
        private Sequence _transition;

        public bool HasEffects => _chips.Count > 0;
        public IReadOnlyList<CombatEffectChip> Chips => _chips;
        public IReadOnlyList<EffectChange> Changes => _changes;
        public bool IsAuthored => row != null && cellTemplate != null && details != null && detailTemplate != null;

        public void Configure(RectTransform card, TMP_FontAsset font, TypeIconPaletteSO palette)
        {
            _card = card;
            if (palette != null)
                _palette = palette;
            if (!IsAuthored)
                BuildDefaultLayout(card, font);
            HideTemplates();
        }

        /// <summary>
        /// Show these effects. Compared with the last call for the same owner, a new effect pops in and a
        /// refreshed one (more turns, changed wording such as a bigger stage) punches; a turn ticking down
        /// does nothing. A different owner (swap-in, new battle) starts fresh without animating.
        /// </summary>
        public void SetEffects(IReadOnlyList<CombatEffectChip> chips, string ownerId = null)
        {
            bool sameOwner = string.Equals(ownerId ?? string.Empty, _ownerId ?? string.Empty, System.StringComparison.Ordinal);
            _ownerId = ownerId;
            _chips.Clear();
            if (chips != null)
            {
                for (int i = 0; i < chips.Count; i++)
                    _chips.Add(chips[i]);
            }

            DetectChanges(sameOwner);
            _playChanges = true;
            try
            {
                Refresh();
            }
            finally
            {
                _playChanges = false;
            }
        }

        public void Clear()
        {
            _chips.Clear();
            _changes.Clear();
            _seen.Clear();
            _ownerId = null;
            Refresh();
        }

        /// <summary>Stable identity of an effect across binds: its kind and the first word of its label.</summary>
        public static string EffectKey(CombatEffectChip chip)
        {
            string text = chip.text ?? string.Empty;
            int space = text.IndexOf(' ');
            return (int)chip.kind + ":" + (space > 0 ? text.Substring(0, space) : text);
        }

        private void DetectChanges(bool sameOwner)
        {
            _changes.Clear();
            _seenScratch.Clear();
            for (int i = 0; i < _chips.Count; i++)
            {
                CombatEffectChip chip = _chips[i];
                string key = EffectKey(chip);
                EffectChange change = EffectChange.None;
                if (sameOwner)
                {
                    if (!_seen.TryGetValue(key, out SeenEffect before) || before.positive != chip.positive)
                        change = EffectChange.Applied;
                    else if (chip.turns > before.turns || !string.Equals(chip.text, before.text, System.StringComparison.Ordinal))
                        change = EffectChange.Refreshed;
                }
                _changes.Add(change);
                _seenScratch[key] = new SeenEffect { turns = chip.turns, text = chip.text, positive = chip.positive };
            }

            _seen.Clear();
            foreach (KeyValuePair<string, SeenEffect> pair in _seenScratch)
                _seen[pair.Key] = pair.Value;
        }

        /// <summary>Templates can stay active in the prefab for editing; they never show in play.</summary>
        private void HideTemplates()
        {
            if (cellTemplate != null && cellTemplate.gameObject.activeSelf)
                cellTemplate.gameObject.SetActive(false);
            if (detailTemplate != null && detailTemplate.gameObject.activeSelf)
                detailTemplate.gameObject.SetActive(false);
        }

        /// <summary>Details view: one row per effect with its wording. The compact arrow row hides meanwhile.</summary>
        public void SetDetailsVisible(bool visible)
        {
            if (_detailsVisible == visible)
                return;
            _detailsVisible = visible;
            bool any = _chips.Count > 0 && !_hidden;
            if (any && animateTransition && Application.isPlaying && isActiveAndEnabled && IsAuthored)
                PlayTransition(visible);
            else
                Refresh();
        }

        /// <summary>Hide everything (KO, empty slot, card hidden in place) without forgetting the effects.</summary>
        public void SetHidden(bool hidden)
        {
            if (_hidden == hidden)
                return;
            _hidden = hidden;
            Refresh();
        }

        public static Color ResolveTint(CombatEffectChip chip, TypeIconPaletteSO palette)
        {
            if (chip.sourceType != ChainlingType.None)
                return CombatTypeColors.Resolve(chip.sourceType, palette);
            return ColorUtility.TryParseHtmlString("#" + CombatEffectChipFormatter.ToneHex(chip.tone), out Color tone)
                ? tone
                : Color.white;
        }

        private void Refresh()
        {
            if (!IsAuthored)
                return;

            // A redraw lands any running Y transition first, so both views start from rest.
            FinishTransition();
            bool any = _chips.Count > 0 && !_hidden;
            RefreshRow(any && !_detailsVisible);
            RefreshDetails(any && _detailsVisible);
        }

        /// <summary>
        /// Row to details (or back): the outgoing items pinch to nothing, then the incoming ones land one
        /// after another. The incoming view is laid out first, so nothing resizes mid-animation; only
        /// localScale and CanvasGroup alpha move.
        /// </summary>
        private void PlayTransition(bool toDetails)
        {
            FinishTransition();

            RectTransform outgoingRoot = toDetails ? row : details;
            List<HudCardEffectCellView> outgoing = toDetails ? _rowCells : _detailCells;
            List<HudCardEffectCellView> incoming = toDetails ? _detailCells : _rowCells;
            bool outgoingWasShown = outgoingRoot.gameObject.activeSelf;

            if (toDetails)
                RefreshDetails(true);
            else
                RefreshRow(true);
            if (outgoingWasShown)
                outgoingRoot.gameObject.SetActive(true);
            if (overflowLabel != null && toDetails)
                overflowLabel.gameObject.SetActive(false);

            Sequence sequence = DOTween.Sequence().SetUpdate(true).SetTarget(this);
            int outIndex = 0;
            for (int i = 0; outgoingWasShown && i < outgoing.Count; i++)
            {
                HudCardEffectCellView cell = outgoing[i];
                if (cell == null || !cell.gameObject.activeSelf)
                    continue;
                sequence.Insert(outIndex++ * transitionStagger * 0.5f,
                    cell.Rect.DOScale(PinchedScale(toDetails), transitionOutDuration).SetEase(Ease.InBack));
                if (!toDetails)
                    sequence.Insert(0f, FadeTo(cell, 0f, transitionOutDuration));
            }

            float inStart = outgoingWasShown ? transitionOutDuration * 0.6f : 0f;
            int inIndex = 0;
            for (int i = 0; i < incoming.Count; i++)
            {
                HudCardEffectCellView cell = incoming[i];
                if (cell == null || !cell.gameObject.activeSelf)
                    continue;
                cell.Rect.localScale = PinchedScale(!toDetails);
                float at = inStart + inIndex++ * transitionStagger;
                sequence.Insert(at, cell.Rect.DOScale(1f, transitionInDuration).SetEase(transitionInEase));
                if (toDetails)
                {
                    SetAlpha(cell, 0f);
                    sequence.Insert(at, FadeTo(cell, 1f, transitionInDuration * 0.7f));
                }
            }

            sequence.OnKill(() => LandTransition(toDetails));
            _transition = sequence;
        }

        /// <summary>Row arrows pop from / to a point; detail rows fold flat vertically, like a list unfolding.</summary>
        private static Vector3 PinchedScale(bool rowCell) => rowCell ? Vector3.zero : new Vector3(1f, 0f, 1f);

        private void FinishTransition()
        {
            if (_transition == null)
                return;
            Sequence running = _transition;
            _transition = null;
            running.Kill(complete: true);
        }

        /// <summary>End state of a transition, also reached when it is cut short.</summary>
        private void LandTransition(bool toDetails)
        {
            if (this == null || !IsAuthored)
                return;
            ResetCells(_rowCells);
            ResetCells(_detailCells);
            bool any = _chips.Count > 0 && !_hidden;
            row.gameObject.SetActive(any && !_detailsVisible);
            details.gameObject.SetActive(any && _detailsVisible);
            if (overflowLabel != null && !_detailsVisible)
                overflowLabel.gameObject.SetActive(_chips.Count > maxArrows);
        }

        private static void ResetCells(List<HudCardEffectCellView> cells)
        {
            for (int i = 0; i < cells.Count; i++)
            {
                if (cells[i] == null)
                    continue;
                cells[i].Rect.localScale = Vector3.one;
                SetAlpha(cells[i], 1f);
            }
        }

        private static Tween FadeTo(HudCardEffectCellView cell, float alpha, float duration)
        {
            if (!cell.TryGetComponent(out CanvasGroup group))
                return DOTween.Sequence();
            return DOTween.To(() => group.alpha, a => { if (group != null) group.alpha = a; }, alpha, duration);
        }

        private static void SetAlpha(HudCardEffectCellView cell, float alpha)
        {
            if (cell.TryGetComponent(out CanvasGroup group))
                group.alpha = alpha;
        }

        private void RefreshRow(bool show)
        {
            row.gameObject.SetActive(show);
            if (!show)
                return;

            float cellSize = row.rect.height;
            bool mirrorRow = mirrorRowOnRightSideCards && IsRightOfCanvasCenter();
            if (row.TryGetComponent(out HorizontalLayoutGroup layout))
            {
                if (sizeCellsToRowHeight && cellSize > 1f)
                    layout.spacing = cellSize * cellSpacingFraction;
                if (!_rowAlignmentCaptured)
                {
                    _rowAlignmentCaptured = true;
                    _authoredRowAlignment = layout.childAlignment;
                    _authoredRowPaddingLeft = layout.padding.left;
                }
                layout.childAlignment = mirrorRow ? MirrorHorizontally(_authoredRowAlignment) : _authoredRowAlignment;
            }

            int shown = Mathf.Min(_chips.Count, maxArrows);
            for (int i = 0; i < Mathf.Max(shown, _rowCells.Count); i++)
            {
                if (i >= shown)
                {
                    _rowCells[i].gameObject.SetActive(false);
                    continue;
                }

                HudCardEffectCellView cell = i < _rowCells.Count ? _rowCells[i] : CloneCell(cellTemplate, row, _rowCells);
                cell.gameObject.SetActive(true);
                cell.transform.SetSiblingIndex(cellTemplate.transform.GetSiblingIndex() + 1 + i);
                if (sizeCellsToRowHeight && cellSize > 1f && cell.SizeElement != null)
                {
                    cell.SizeElement.preferredWidth = cellSize * cellWidthFactor;
                    cell.SizeElement.minWidth = cellSize * cellWidthFactor;
                }
                EffectChange change = i < _changes.Count ? _changes[i] : EffectChange.None;
                bool animate = _playChanges && change != EffectChange.None && animateChanges && Application.isPlaying;
                // Stop the cell's running tween first: its kill restores the colour it started from.
                if (animate)
                    DOTween.Kill(cell, complete: false);
                ApplyGlyph(cell, _chips[i]);
                if (animate)
                    PlayChangeTween(cell, change, cell.Rect);
            }

            int hiddenCount = _chips.Count - shown;
            if (overflowLabel != null)
            {
                overflowLabel.gameObject.SetActive(hiddenCount > 0);
                if (hiddenCount > 0)
                {
                    overflowLabel.text = "+" + hiddenCount;
                    overflowLabel.transform.SetAsLastSibling();
                }
            }

            if (layout != null)
                ShiftOverflowingRow(layout, mirrorRow);
        }

        /// <summary>
        /// A layout group honours right alignment only while its content fits; wider content always starts
        /// at the left padding and spills right. On a mirrored row, pull the start left by the overflow so
        /// the last arrow lines up with the row's right edge and the row grows toward the screen centre.
        /// </summary>
        private void ShiftOverflowingRow(HorizontalLayoutGroup layout, bool mirrorRow)
        {
            int left = _authoredRowPaddingLeft;
            if (mirrorRow)
            {
                float content = _authoredRowPaddingLeft + layout.padding.right;
                int count = 0;
                foreach (Transform child in row)
                {
                    if (!child.gameObject.activeSelf)
                        continue;
                    if (child.TryGetComponent(out LayoutElement element) && element.ignoreLayout)
                        continue;
                    content += LayoutUtility.GetPreferredWidth((RectTransform)child);
                    count++;
                }
                content += layout.spacing * Mathf.Max(0, count - 1);
                float overflow = content - row.rect.width;
                if (overflow > 0f)
                    left = _authoredRowPaddingLeft - Mathf.CeilToInt(overflow);
            }

            if (layout.padding.left != left)
            {
                layout.padding.left = left;
                LayoutRebuilder.MarkLayoutForRebuild(row);
            }
        }

        private void RefreshDetails(bool show)
        {
            details.gameObject.SetActive(show);
            if (!show)
                return;

            int count = _chips.Count;
            for (int i = 0; i < Mathf.Max(count, _detailCells.Count); i++)
            {
                if (i >= count)
                {
                    _detailCells[i].gameObject.SetActive(false);
                    continue;
                }

                HudCardEffectCellView cell = i < _detailCells.Count ? _detailCells[i] : CloneCell(detailTemplate, details, _detailCells);
                cell.gameObject.SetActive(true);
                cell.transform.SetSiblingIndex(detailTemplate.transform.GetSiblingIndex() + 1 + i);
                // Authored cards keep the template's LayoutElement sizes; only the default layout is sized here.
                if (sizeCellsToRowHeight)
                {
                    if (cell.RowElement != null)
                    {
                        cell.RowElement.preferredHeight = detailRowHeight;
                        cell.RowElement.minHeight = detailRowHeight;
                    }
                    if (cell.SizeElement != null)
                    {
                        cell.SizeElement.preferredWidth = detailRowHeight * cellWidthFactor;
                        cell.SizeElement.minWidth = detailRowHeight * cellWidthFactor;
                    }
                }

                EffectChange change = i < _changes.Count ? _changes[i] : EffectChange.None;
                bool animate = _playChanges && change != EffectChange.None && animateChanges && Application.isPlaying;
                if (animate)
                    DOTween.Kill(cell, complete: false);
                ApplyGlyph(cell, _chips[i]);
                if (cell.Label != null)
                    cell.Label.text = FormatDetailLine(_chips[i], includeTurns: cell.Turns == null);
                if (animate)
                    PlayChangeTween(cell, change, ArrowRect(cell));
            }
            PlaceDetails();
        }

        /// <summary>The arrow inside a detail row (its outline when it has one): what a change tween moves there.</summary>
        private static RectTransform ArrowRect(HudCardEffectCellView cell)
        {
            if (cell.GlyphOutline != null)
                return cell.GlyphOutline.rectTransform;
            return cell.Glyph != null ? cell.Glyph.rectTransform : cell.Rect;
        }

        /// <summary>
        /// The panel's height fits the rows as laid out (padding, each row's preferred height, spacing).
        /// With Grow Details Toward Screen Center on, it is also anchored top-left and mirrored to grow
        /// leftward under a right-side card; with it off, the card's own authored placement stands.
        /// </summary>
        private void PlaceDetails()
        {
            if (!growDetailsTowardScreenCenter)
            {
                // Hand-authored per card (already mirrored where needed): keep it, fit the height only.
                details.sizeDelta = new Vector2(details.sizeDelta.x, ResolveDetailsHeight());
                return;
            }

            if (!_detailsPoseCaptured)
            {
                _detailsPoseCaptured = true;
                _detailsAuthoredPosition = details.anchoredPosition;
            }

            bool growLeft = growDetailsTowardScreenCenter && IsRightOfCanvasCenter();
            float x = growLeft ? 1f : 0f;
            details.anchorMin = new Vector2(x, 1f);
            details.anchorMax = new Vector2(x, 1f);
            details.pivot = new Vector2(x, 1f);
            details.anchoredPosition = new Vector2(growLeft ? -_detailsAuthoredPosition.x : _detailsAuthoredPosition.x,
                _detailsAuthoredPosition.y);
            details.sizeDelta = new Vector2(details.sizeDelta.x, ResolveDetailsHeight());
        }

        private float ResolveDetailsHeight()
        {
            bool hasLayout = details.TryGetComponent(out VerticalLayoutGroup layout);
            float height = hasLayout ? layout.padding.top + layout.padding.bottom : detailPadding * 2f;
            int rows = 0;
            foreach (Transform child in details)
            {
                if (!child.gameObject.activeSelf)
                    continue;
                if (child.TryGetComponent(out LayoutElement element) && element.ignoreLayout)
                    continue;
                float preferred = LayoutUtility.GetPreferredHeight((RectTransform)child);
                height += preferred > 0f ? preferred : detailRowHeight;
                rows++;
            }
            if (hasLayout)
                height += layout.spacing * Mathf.Max(0, rows - 1);
            return height;
        }

        /// <summary>Coloured label, the plain rule, and the source type. The turns stay out when the row has its own turns plate.</summary>
        private string FormatDetailLine(CombatEffectChip chip, bool includeTurns = true)
        {
            Color tint = ResolveTint(chip, _palette);
            string ruleHex = ColorUtility.ToHtmlStringRGB(ruleColor);
            var sb = new StringBuilder(96);
            sb.Append("<color=#").Append(ColorUtility.ToHtmlStringRGB(tint)).Append('>')
                .Append(includeTurns ? chip.Label : chip.text).Append("</color>");
            string rule = chip.rule;
            if (!string.IsNullOrEmpty(rule) && !RepeatsLabel(rule, chip.text))
                sb.Append("  <color=#").Append(ruleHex).Append('>').Append(rule).Append("</color>");
            if (chip.sourceType != ChainlingType.None)
                sb.Append("  <color=#").Append(ruleHex).Append(">(").Append(chip.sourceType.ToString().ToUpperInvariant()).Append(")</color>");
            return sb.ToString();
        }

        /// <summary>True when every word of the rule is already in the label ("6% BURN" vs "BURN 6%").</summary>
        private static bool RepeatsLabel(string rule, string label)
        {
            if (string.IsNullOrEmpty(label))
                return false;
            string[] labelWords = label.Split(' ');
            foreach (string word in rule.Split(' '))
            {
                if (word.Length > 0 && System.Array.IndexOf(labelWords, word) < 0)
                    return false;
            }
            return true;
        }

        private void ApplyGlyph(HudCardEffectCellView cell, CombatEffectChip chip)
        {
            bool shield = chip.kind == CombatEffectChipKind.Shield;
            bool flipBuffArrow = false;
            Sprite glyph;
            if (shield)
                glyph = shieldSprite != null ? shieldSprite : CombatEffectGlyphs.Shield;
            else if (chip.positive)
                glyph = buffArrowSprite != null ? buffArrowSprite : CombatEffectGlyphs.Arrow;
            else if (debuffArrowSprite != null)
                glyph = debuffArrowSprite;
            else
            {
                glyph = buffArrowSprite != null ? buffArrowSprite : CombatEffectGlyphs.Arrow;
                flipBuffArrow = true;
            }

            float alpha = chip.turns == 1 ? lastTurnAlpha : 1f;
            Image outline = cell.GlyphOutline;
            // The flip turns whichever image is outermost, so a nested fill stays inside its outline.
            Transform flipTarget = outline != null ? outline.transform : cell.Glyph != null ? cell.Glyph.transform : null;
            if (flipTarget != null)
                flipTarget.localEulerAngles = flipBuffArrow ? new Vector3(0f, 0f, 180f) : Vector3.zero;
            if (outline != null && outline.transform != flipTarget)
                outline.transform.localEulerAngles = Vector3.zero;
            if (cell.Glyph != null && cell.Glyph.transform != flipTarget)
                cell.Glyph.transform.localEulerAngles = Vector3.zero;

            if (cell.Glyph != null)
            {
                cell.Glyph.sprite = glyph;
                cell.Glyph.enabled = glyph != null;
                Color tint = ResolveTint(chip, _palette);
                tint.a = alpha;
                cell.Glyph.color = tint;
            }

            if (outline != null)
            {
                // Shields have no outline art; disabling the Image keeps its child fill visible.
                Sprite outlineSprite = shield
                    ? null
                    : chip.positive || debuffArrowOutlineSprite == null ? buffArrowOutlineSprite : debuffArrowOutlineSprite;
                outline.sprite = outlineSprite;
                outline.enabled = outlineSprite != null;
                Color outlineColor = outline.color;
                outlineColor.a = alpha;
                outline.color = outlineColor;
            }

            if (cell.TypeBadge != null)
            {
                Sprite badge = chip.sourceType != ChainlingType.None && _palette != null ? _palette.GetIcon(chip.sourceType) : null;
                cell.TypeBadge.sprite = badge;
                cell.TypeBadge.enabled = badge != null;
            }

            if (cell.Turns != null)
            {
                string turns = FormatTurns(chip);
                cell.Turns.text = turns;
                cell.Turns.enabled = turns.Length > 0;
                if (cell.TurnsPlate != null && cell.TurnsPlate.gameObject.activeSelf != turns.Length > 0)
                    cell.TurnsPlate.gameObject.SetActive(turns.Length > 0);
            }
        }

        /// <summary>"x3" for three turns left; a next-move effect reads "x1". Empty for permanent effects.</summary>
        public string FormatTurns(CombatEffectChip chip)
        {
            int count = chip.turns > 0 ? chip.turns : chip.nextAction ? 1 : 0;
            if (count <= 0)
                return string.Empty;
            string format = string.IsNullOrEmpty(turnsFormat) ? "x{0}" : turnsFormat;
            return string.Format(format, count);
        }

        /// <summary>
        /// Applied: the arrow pops up from nothing past full size, wiggles and lands. Refreshed: a big
        /// scale punch with a wiggle. Both flash the arrow and punch the turns number, so the change reads
        /// mid-battle. Only the cell's own transform animates, so the row layout never jumps.
        /// </summary>
        private void PlayChangeTween(HudCardEffectCellView cell, EffectChange change, RectTransform rect)
        {
            rect.localScale = Vector3.one;
            rect.localEulerAngles = Vector3.zero;

            Sequence sequence = DOTween.Sequence().SetTarget(cell).SetUpdate(true);
            if (change == EffectChange.Applied)
            {
                rect.localScale = Vector3.zero;
                float rise = applyDuration * 0.35f;
                sequence.Append(rect.DOScale(applyPeakScale, rise).SetEase(Ease.OutQuad));
                sequence.Append(rect.DOScale(1f, applyDuration - rise).SetEase(Ease.OutElastic, 1.2f, 0.35f));
                sequence.Insert(0f, rect.DOPunchRotation(new Vector3(0f, 0f, applyWiggleDegrees), applyDuration, 8, 0.6f));
            }
            else
            {
                // One big swell, then an elastic settle: a vibrating punch reads as jitter, not a refresh.
                float rise = refreshDuration * 0.3f;
                sequence.Append(rect.DOScale(1f + refreshPunchScale, rise).SetEase(Ease.OutQuad));
                sequence.Append(rect.DOScale(1f, refreshDuration - rise).SetEase(Ease.OutElastic, 1.1f, 0.3f));
                sequence.Insert(0f, rect.DOPunchRotation(new Vector3(0f, 0f, refreshWiggleDegrees), refreshDuration, 6, 0.6f));
            }
            sequence.OnKill(() =>
            {
                if (rect == null)
                    return;
                rect.localScale = Vector3.one;
                rect.localEulerAngles = Vector3.zero;
            });

            Image glyph = cell.Glyph;
            if (glyph != null && flashDuration > 0f)
            {
                Color tint = glyph.color;
                Color flash = flashColor;
                flash.a = tint.a;
                glyph.color = flash;
                DOTween.To(() => 0f, t => { if (glyph != null) glyph.color = Color.Lerp(flash, tint, t); }, 1f, flashDuration)
                    .SetEase(Ease.InQuad).SetTarget(cell).SetUpdate(true)
                    .OnKill(() => { if (glyph != null) glyph.color = tint; });
            }

            TMP_Text turns = cell.Turns;
            if (turns != null && turns.enabled && turnsPunchScale > 0f)
            {
                // The plate and its number pop together.
                RectTransform turnsRect = cell.TurnsPlate != null ? cell.TurnsPlate : turns.rectTransform;
                turnsRect.localScale = Vector3.one;
                turnsRect.DOPunchScale(Vector3.one * turnsPunchScale, change == EffectChange.Applied ? applyDuration : refreshDuration, 5, 0.5f)
                    .SetTarget(cell).SetUpdate(true)
                    .OnKill(() => { if (turnsRect != null) turnsRect.localScale = Vector3.one; });
            }
        }

        private void OnDisable()
        {
            // A hidden card cannot finish its tweens; land every arrow and row at rest.
            FinishTransition();
            for (int i = 0; i < _rowCells.Count; i++)
            {
                if (_rowCells[i] != null)
                    DOTween.Kill(_rowCells[i], complete: false);
            }
            for (int i = 0; i < _detailCells.Count; i++)
            {
                if (_detailCells[i] != null)
                    DOTween.Kill(_detailCells[i], complete: false);
            }
        }

        /// <summary>Left-aligned becomes right-aligned and the other way round; centred stays centred.</summary>
        public static TextAnchor MirrorHorizontally(TextAnchor anchor)
        {
            switch (anchor)
            {
                case TextAnchor.UpperLeft: return TextAnchor.UpperRight;
                case TextAnchor.UpperRight: return TextAnchor.UpperLeft;
                case TextAnchor.MiddleLeft: return TextAnchor.MiddleRight;
                case TextAnchor.MiddleRight: return TextAnchor.MiddleLeft;
                case TextAnchor.LowerLeft: return TextAnchor.LowerRight;
                case TextAnchor.LowerRight: return TextAnchor.LowerLeft;
                default: return anchor;
            }
        }

        private bool IsRightOfCanvasCenter()
        {
            RectTransform card = _card != null ? _card : transform.parent as RectTransform;
            if (card == null)
                return false;
            Canvas canvas = card.GetComponentInParent<Canvas>();
            RectTransform canvasRect = canvas != null ? canvas.rootCanvas.transform as RectTransform : null;
            if (canvasRect == null)
                return false;
            Vector3 local = canvasRect.InverseTransformPoint(card.TransformPoint(card.rect.center));
            return local.x > canvasRect.rect.center.x;
        }

        private HudCardEffectCellView CloneCell(HudCardEffectCellView template, Transform parent,
            List<HudCardEffectCellView> into)
        {
            HudCardEffectCellView clone = Instantiate(template, parent, false);
            clone.name = template.name.Replace("Template", string.Empty) + into.Count;
            clone.gameObject.SetActive(true);
            // Detail rows fade during the Y transition; a CanvasGroup fades the plate, arrow and text together.
            if (template == detailTemplate && !clone.TryGetComponent(out CanvasGroup _))
                clone.gameObject.AddComponent<CanvasGroup>();
            // The outline lives on a per-text material instance, so it is set on live clones, not the template.
            TMP_Text turns = clone.Turns;
            if (turnsOutlineWidth > 0f && turns != null && turns.fontSharedMaterial != null)
            {
                turns.outlineWidth = turnsOutlineWidth;
                turns.outlineColor = turnsOutlineColor;
            }
            into.Add(clone);
            return clone;
        }

        // ── Default layout ──────────────────────────────────────────────────────────

        /// <summary>
        /// Builds the default row, templates and details panel under this object and wires the fields.
        /// Runs at runtime for a card that was never authored, and from the editor to author the prefab.
        /// </summary>
        public void BuildDefaultLayout(RectTransform card, TMP_FontAsset font)
        {
            Vector2 cardSize = card != null && card.rect.width > 1f
                ? card.rect.size
                : new Vector2(FallbackCardWidth, FallbackCardHeight);
            BuildDefaultLayout(font, cardSize);
        }

        /// <summary>Same, sized for a card of <paramref name="cardSize"/> (for cards a layout sizes only at runtime).</summary>
        public void BuildDefaultLayout(TMP_FontAsset font, Vector2 cardSize)
        {
            var self = (RectTransform)transform;

            self.anchorMin = new Vector2(0.02f, DefaultRowBottom);
            self.anchorMax = new Vector2(0.98f, DefaultRowTop);
            self.offsetMin = Vector2.zero;
            self.offsetMax = Vector2.zero;
            self.localScale = Vector3.one;

            if (buffArrowSprite == null)
                buffArrowSprite = CombatEffectGlyphs.Arrow;
            if (shieldSprite == null)
                shieldSprite = CombatEffectGlyphs.Shield;
            detailRowHeight = Mathf.Max(18f, Mathf.Round(cardSize.y * DefaultDetailRowFraction));

            row = CreateRect("Row", self);
            var rowLayout = row.gameObject.AddComponent<HorizontalLayoutGroup>();
            rowLayout.childAlignment = TextAnchor.MiddleLeft;
            rowLayout.childControlWidth = true;
            rowLayout.childControlHeight = true;
            rowLayout.childForceExpandWidth = false;
            rowLayout.childForceExpandHeight = true;
            rowLayout.spacing = 3f;

            RectTransform cellRoot = CreateRect("CellTemplate", row);
            LayoutElement cellSize = cellRoot.gameObject.AddComponent<LayoutElement>();
            cellSize.preferredWidth = cellSize.minWidth = cardSize.y * (DefaultRowTop - DefaultRowBottom) * cellWidthFactor;
            cellTemplate = cellRoot.gameObject.AddComponent<HudCardEffectCellView>();
            BuildGlyphParts(cellRoot, font, out Image glyph, out Image badge, out TMP_Text turns);
            cellTemplate.Assign(glyph, badge, turns, null, cellSize, null);
            cellRoot.gameObject.SetActive(false);

            overflowLabel = CreateText("Overflow", row, font, 20, TextAlignmentOptions.MidlineLeft);
            overflowLabel.gameObject.AddComponent<LayoutElement>();
            overflowLabel.gameObject.SetActive(false);

            details = CreateRect("Details", self);
            details.anchorMin = details.anchorMax = details.pivot = new Vector2(0f, 1f);
            details.anchoredPosition = Vector2.zero;
            details.sizeDelta = new Vector2(Mathf.Round(cardSize.x * DefaultDetailWidthInCards), detailRowHeight);
            var background = details.gameObject.AddComponent<Image>();
            background.color = new Color(0.04f, 0.06f, 0.08f, 0.9f);
            background.raycastTarget = false;
            var detailsLayout = details.gameObject.AddComponent<VerticalLayoutGroup>();
            int pad = Mathf.RoundToInt(detailPadding);
            detailsLayout.padding = new RectOffset(pad, pad, pad, pad);
            detailsLayout.childControlWidth = true;
            detailsLayout.childControlHeight = true;
            detailsLayout.childForceExpandWidth = true;
            detailsLayout.childForceExpandHeight = false;
            details.gameObject.SetActive(false);

            RectTransform detailRoot = CreateRect("DetailTemplate", details);
            LayoutElement detailRow = detailRoot.gameObject.AddComponent<LayoutElement>();
            detailRow.preferredHeight = detailRow.minHeight = detailRowHeight;
            var detailLayout = detailRoot.gameObject.AddComponent<HorizontalLayoutGroup>();
            detailLayout.childAlignment = TextAnchor.MiddleLeft;
            detailLayout.childControlWidth = true;
            detailLayout.childControlHeight = true;
            detailLayout.childForceExpandWidth = false;
            detailLayout.childForceExpandHeight = true;
            detailLayout.spacing = 10f;
            detailLayout.padding = new RectOffset(0, 6, 0, 0);

            RectTransform detailCell = CreateRect("Cell", detailRoot);
            LayoutElement detailCellSize = detailCell.gameObject.AddComponent<LayoutElement>();
            detailCellSize.preferredWidth = detailCellSize.minWidth = detailRowHeight * cellWidthFactor;
            BuildGlyphParts(detailCell, font, out Image detailGlyph, out Image detailBadge, out TMP_Text detailTurns);

            TMP_Text label = CreateText("Label", detailRoot, font, 24, TextAlignmentOptions.MidlineLeft);
            label.gameObject.AddComponent<LayoutElement>().flexibleWidth = 1f;
            label.richText = true;
            label.enableAutoSizing = true;
            label.fontSizeMin = 15f;
            label.fontSizeMax = 26f;
            label.overflowMode = TextOverflowModes.Ellipsis;

            detailTemplate = detailRoot.gameObject.AddComponent<HudCardEffectCellView>();
            detailTemplate.Assign(detailGlyph, detailBadge, detailTurns, label, detailCellSize, detailRow);
            detailRoot.gameObject.SetActive(false);
            _detailsPoseCaptured = false;
        }

        /// <summary>
        /// Cell layout, left to right: the arrow in a square, then a narrow column with the turns left
        /// on top and the type badge below, so neither covers the arrow.
        /// </summary>
        private void BuildGlyphParts(RectTransform parent, TMP_FontAsset font, out Image glyph, out Image badge, out TMP_Text turns)
        {
            float split = 1f / cellWidthFactor;
            glyph = CreateImage("Glyph", parent, 0f, 0f, split, 1f);
            badge = CreateImage("TypeBadge", parent, split + 0.01f, 0.02f, 1f, 0.46f);

            turns = CreateText("Turns", parent, font, 22, TextAlignmentOptions.Center);
            RectTransform turnsRect = turns.rectTransform;
            turnsRect.anchorMin = new Vector2(split - 0.04f, 0.46f);
            turnsRect.anchorMax = new Vector2(1.04f, 1f);
            turns.enableAutoSizing = true;
            turns.fontSizeMin = 12f;
            turns.fontSizeMax = 24f;
            turns.fontStyle = FontStyles.Bold;
        }

        private static RectTransform CreateRect(string name, Transform parent)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.layer = parent.gameObject.layer;
            var rect = (RectTransform)go.transform;
            rect.SetParent(parent, false);
            rect.anchorMin = Vector2.zero;
            rect.anchorMax = Vector2.one;
            rect.offsetMin = Vector2.zero;
            rect.offsetMax = Vector2.zero;
            rect.localScale = Vector3.one;
            return rect;
        }

        private static Image CreateImage(string name, Transform parent, float minX, float minY, float maxX, float maxY)
        {
            RectTransform rect = CreateRect(name, parent);
            rect.anchorMin = new Vector2(minX, minY);
            rect.anchorMax = new Vector2(maxX, maxY);
            var image = rect.gameObject.AddComponent<Image>();
            image.raycastTarget = false;
            image.preserveAspect = true;
            return image;
        }

        private static TMP_Text CreateText(string name, Transform parent, TMP_FontAsset font, int size, TextAlignmentOptions alignment)
        {
            RectTransform rect = CreateRect(name, parent);
            var text = rect.gameObject.AddComponent<TextMeshProUGUI>();
            if (font == null)
                font = TMP_Settings.defaultFontAsset;
            if (font != null)
                text.font = font;
            text.fontSize = size;
            text.alignment = alignment;
            text.color = Color.white;
            text.raycastTarget = false;
            text.textWrappingMode = TextWrappingModes.NoWrap;
            text.text = string.Empty;
            return text;
        }
    }
}
