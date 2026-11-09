using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Chainbound.Combat
{
    /// <summary>
    /// One effect arrow on a HUD card: the arrow (a tinted fill, optionally inside an untinted outline),
    /// the turns left (optionally on a plate) and an optional type badge, plus the wording in the
    /// details view. The Cell and Detail templates under each card's EffectArrows object carry this;
    /// move, resize or restyle their children in CombatBattleCanvas and every clone follows.
    /// </summary>
    [DisallowMultipleComponent]
    public class HudCardEffectCellView : MonoBehaviour
    {
        [Tooltip("The arrow fill. Only this takes the type tint and the apply/refresh flash.")]
        [SerializeField] private Image glyph;
        [Tooltip("Optional outline drawn around the arrow. Swaps up/down with the arrow but keeps its own colour.")]
        [SerializeField] private Image glyphOutline;
        [SerializeField] private Image typeBadge;
        [SerializeField] private TMP_Text turns;
        [Tooltip("Optional plate behind the turns text. Hidden with the text when the effect has no turn count.")]
        [SerializeField] private RectTransform turnsPlate;
        [Tooltip("Details rows only: the effect's wording beside the arrow.")]
        [SerializeField] private TMP_Text label;
        [Tooltip("Sized by EffectArrows when it sizes cells to the row height. Row cells: this object. Detail rows: the arrow column.")]
        [SerializeField] private LayoutElement sizeElement;
        [Tooltip("Details rows only: row height comes from EffectArrows' detail row height.")]
        [SerializeField] private LayoutElement rowElement;

        public Image Glyph => glyph;
        public Image GlyphOutline => glyphOutline;
        public Image TypeBadge => typeBadge;
        public TMP_Text Turns => turns;
        public RectTransform TurnsPlate => turnsPlate;
        public TMP_Text Label => label;
        public LayoutElement SizeElement => sizeElement;
        public LayoutElement RowElement => rowElement;
        public RectTransform Rect => (RectTransform)transform;

        public void Assign(Image glyphImage, Image badgeImage, TMP_Text turnsText, TMP_Text labelText,
            LayoutElement size, LayoutElement row)
        {
            glyph = glyphImage;
            typeBadge = badgeImage;
            turns = turnsText;
            label = labelText;
            sizeElement = size;
            rowElement = row;
        }
    }
}
