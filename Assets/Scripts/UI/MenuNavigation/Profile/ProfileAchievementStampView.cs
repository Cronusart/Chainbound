using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>One cell of the ID card's achievement strip: a rubber stamp in its ink when earned, a dashed "?" when not.</summary>
    [DisallowMultipleComponent]
    public sealed class ProfileAchievementStampView : MonoBehaviour
    {
        [SerializeField] private Image inkFrame;
        [SerializeField] private TMP_Text label;
        [SerializeField] private Image dashedFrame;
        [SerializeField] private TMP_Text questionMark;

        public bool ShowsEarned => inkFrame != null && inkFrame.enabled;

        public void Bind(ProfileAchievementStamp stamp, Color ink)
        {
            bool earned = stamp != null && stamp.Earned;
            gameObject.SetActive(stamp != null);
            if (inkFrame != null)
            {
                inkFrame.enabled = earned;
                inkFrame.color = new Color(ink.r, ink.g, ink.b, inkFrame.color.a);
            }

            if (label != null)
            {
                label.text = stamp != null ? stamp.Label : "";
                label.color = new Color(ink.r, ink.g, ink.b, label.color.a);
                label.gameObject.SetActive(earned);
            }

            if (dashedFrame != null)
                dashedFrame.enabled = !earned;
            if (questionMark != null)
                questionMark.gameObject.SetActive(!earned);
        }
    }
}
