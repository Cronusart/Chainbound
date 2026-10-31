using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Chainbound.Combat
{
    /// <summary>
    /// One effect arrow on a HUD card: the arrow, the turns left and the type badge, plus the wording in
    /// the details view. The Cell and Detail templates under each card's EffectArrows object carry this;
    /// move, resize or restyle their children in CombatBattleCanvas and every clone follows.
    /// </summary>
    [DisallowMultipleComponent]
    public class HudCardEffectCellView : MonoBehaviour
    {
        [SerializeField] private Image glyph;
        [SerializeField] private Image typeBadge;
        [SerializeField] private TMP_Text turns;
        [Tooltip("Details rows only: the effect's wording beside the arrow.")]
        [SerializeField] private TMP_Text label;
        [Tooltip("Sized by EffectArrows when it sizes cells to the row height. Row cells: this object. Detail rows: the arrow column.")]
        [SerializeField] private LayoutElement sizeElement;
        [Tooltip("Details rows only: row height comes from EffectArrows' detail row height.")]
        [SerializeField] private LayoutElement rowElement;

        public Image Glyph => glyph;
        public Image TypeBadge => typeBadge;
        public TMP_Text Turns => turns;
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
