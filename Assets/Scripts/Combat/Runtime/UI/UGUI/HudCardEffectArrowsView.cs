using System.Collections.Generic;
using System.Text;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Chainbound.Combat
{
    /// <summary>
    /// Effects v2 arrows under a HUD card: one up arrow per buff and one down arrow per debuff, tinted
    /// by the type that caused it, with a small type badge and the turns left. The details view (Y from
    /// the action menu) lists the same effects one per row with their wording beside the arrow.
    /// Authored as the EffectArrows child of each card in CombatBattleCanvas: this object's rect is the
    /// arrow row, the Cell and Detail templates are cloned per effect, and sprites and sizing are fields
    /// here. A card without it gets the same layout built at runtime.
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
        [Tooltip("Alpha of an effect on its last turn, so it reads as fading out.")]
        [SerializeField, Range(0f, 1f)] private float lastTurnAlpha = 0.7f;
        [Tooltip("Outline on the turns-left number, applied to each clone at runtime (0 = none).")]
        [SerializeField, Range(0f, 1f)] private float turnsOutlineWidth = 0.25f;
        [SerializeField] private Color turnsOutlineColor = new Color32(10, 12, 16, 255);

        [Header("Details")]
        [SerializeField, Min(8f)] private float detailRowHeight = 26f;
        [SerializeField, Min(0f)] private float detailPadding = 4f;
        [Tooltip("Under a right-side card the panel grows leftward, so it stays on screen.")]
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

        public bool HasEffects => _chips.Count > 0;
        public IReadOnlyList<CombatEffectChip> Chips => _chips;
        public bool IsAuthored => row != null && cellTemplate != null && details != null && detailTemplate != null;

        public void Configure(RectTransform card, TMP_FontAsset font, TypeIconPaletteSO palette)
        {
            _card = card;
            if (palette != null)
                _palette = palette;
            if (!IsAuthored)
                BuildDefaultLayout(card, font);
        }

        public void SetEffects(IReadOnlyList<CombatEffectChip> chips)
        {
            _chips.Clear();
            if (chips != null)
            {
                for (int i = 0; i < chips.Count; i++)
                    _chips.Add(chips[i]);
            }
            Refresh();
        }

        public void Clear()
        {
            _chips.Clear();
            Refresh();
        }

        /// <summary>Details view: one row per effect with its wording. The compact arrow row hides meanwhile.</summary>
        public void SetDetailsVisible(bool visible)
        {
            if (_detailsVisible == visible)
                return;
            _detailsVisible = visible;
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

            bool any = _chips.Count > 0 && !_hidden;
            RefreshRow(any && !_detailsVisible);
            RefreshDetails(any && _detailsVisible);
        }

        private void RefreshRow(bool show)
        {
            row.gameObject.SetActive(show);
            if (!show)
                return;

            float cellSize = row.rect.height;
            if (sizeCellsToRowHeight && cellSize > 1f && row.TryGetComponent(out HorizontalLayoutGroup layout))
                layout.spacing = cellSize * cellSpacingFraction;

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
                ApplyGlyph(cell, _chips[i]);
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
        }

        private void RefreshDetails(bool show)
        {
            details.gameObject.SetActive(show);
            if (!show)
                return;

            int count = _chips.Count;
            PlaceDetails(count);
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
                if (cell.RowElement != null)
                {
                    cell.RowElement.preferredHeight = detailRowHeight;
                    cell.RowElement.minHeight = detailRowHeight;
                }
                if (sizeCellsToRowHeight && cell.SizeElement != null)
                {
                    cell.SizeElement.preferredWidth = detailRowHeight * cellWidthFactor;
                    cell.SizeElement.minWidth = detailRowHeight * cellWidthFactor;
                }

                ApplyGlyph(cell, _chips[i]);
                if (cell.Label != null)
                    cell.Label.text = FormatDetailLine(_chips[i]);
            }
        }

        /// <summary>
        /// The panel keeps its authored width and offset; its height fits the rows. The wording needs more
        /// room than the card is wide, so under a right-side card it mirrors to grow leftward.
        /// </summary>
        private void PlaceDetails(int count)
        {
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
            details.sizeDelta = new Vector2(details.sizeDelta.x, count * detailRowHeight + detailPadding * 2f);
        }

        private string FormatDetailLine(CombatEffectChip chip)
        {
            Color tint = ResolveTint(chip, _palette);
            string ruleHex = ColorUtility.ToHtmlStringRGB(ruleColor);
            var sb = new StringBuilder(96);
            sb.Append("<color=#").Append(ColorUtility.ToHtmlStringRGB(tint)).Append('>').Append(chip.Label).Append("</color>");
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

            if (cell.Glyph != null)
            {
                cell.Glyph.sprite = glyph;
                cell.Glyph.enabled = glyph != null;
                cell.Glyph.rectTransform.localEulerAngles = flipBuffArrow ? new Vector3(0f, 0f, 180f) : Vector3.zero;
                Color tint = ResolveTint(chip, _palette);
                tint.a = chip.turns == 1 ? lastTurnAlpha : 1f;
                cell.Glyph.color = tint;
            }

            if (cell.TypeBadge != null)
            {
                Sprite badge = chip.sourceType != ChainlingType.None && _palette != null ? _palette.GetIcon(chip.sourceType) : null;
                cell.TypeBadge.sprite = badge;
                cell.TypeBadge.enabled = badge != null;
            }

            if (cell.Turns != null)
            {
                string turns = chip.turns > 0 ? chip.turns.ToString() : chip.nextAction ? "1x" : string.Empty;
                cell.Turns.text = turns;
                cell.Turns.enabled = turns.Length > 0;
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
