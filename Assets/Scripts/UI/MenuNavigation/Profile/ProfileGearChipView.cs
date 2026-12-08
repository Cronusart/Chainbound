using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>
    /// A HEAD or BODY slot on the ID card: "Head · Epic" over the frame, then icon, name and effect; or a dashed
    /// NOTHING ON FILE. The rarity rides on the caption so the effect line keeps the chip's whole width.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class ProfileGearChipView : MonoBehaviour
    {
        [SerializeField] private TMP_Text slotLabel;
        [SerializeField] private Image icon;
        [SerializeField] private TMP_Text nameLabel;
        [SerializeField] private TMP_Text detailLabel;
        [SerializeField] private Image filledFrame;
        [SerializeField] private Image emptyFrame;

        public RectTransform Rect => (RectTransform)transform;

        public void Bind(ProfileGearChip chip, Sprite iconSprite)
        {
            chip = chip ?? ProfileGearChip.Empty("head");
            if (slotLabel != null)
                slotLabel.text = Caption(chip);
            if (nameLabel != null)
                nameLabel.text = chip.Name;
            if (detailLabel != null)
            {
                string detail = chip.IsEmpty ? "" : chip.Effect ?? "";
                detailLabel.text = detail;
                detailLabel.gameObject.SetActive(detail.Length > 0);
            }

            if (icon != null)
            {
                icon.sprite = chip.IsEmpty ? null : iconSprite;
                icon.enabled = !chip.IsEmpty && iconSprite != null;
            }

            if (filledFrame != null)
                filledFrame.enabled = !chip.IsEmpty;
            if (emptyFrame != null)
                emptyFrame.enabled = chip.IsEmpty;
        }

        /// <summary>The slot, then the rarity once something is worn there: "Body · Legendary".</summary>
        public static string Caption(ProfileGearChip chip)
        {
            chip = chip ?? ProfileGearChip.Empty("head");
            return chip.IsEmpty || string.IsNullOrEmpty(chip.Rarity) ? chip.SlotLabel : chip.SlotLabel + " · " + chip.Rarity;
        }
    }
}
