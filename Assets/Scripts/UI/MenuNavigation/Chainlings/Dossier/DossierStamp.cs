using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>
    /// A rubber stamp on a dossier page: a double-ruled frame around stamped text, both in one ink. Size, angle and
    /// opacity stay as authored in the prefab; pages only change the wording and, for status stamps, the ink.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class DossierStamp : MonoBehaviour
    {
        [SerializeField] private Image frame;
        [SerializeField] private TMP_Text label;

        public TMP_Text Label => label;

        /// <summary>Shows the stamp with new wording in its authored ink.</summary>
        public void Show(string text)
        {
            gameObject.SetActive(true);
            if (label != null)
                label.text = text ?? "";
        }

        /// <summary>Shows the stamp with new wording, re-inked; the authored opacity is kept.</summary>
        public void Show(string text, Color ink)
        {
            Show(text);
            if (label != null)
                label.color = WithAlpha(ink, label.color.a);
            if (frame != null)
                frame.color = WithAlpha(ink, frame.color.a);
        }

        public void Hide()
        {
            gameObject.SetActive(false);
        }

        private static Color WithAlpha(Color color, float alpha)
        {
            color.a = alpha;
            return color;
        }
    }
}
