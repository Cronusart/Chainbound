using Chainbound.Combat;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>Upper-left queue chip. Shows the search, or the leave-grace countdown.</summary>
    public sealed class ArenaQueueChip : MonoBehaviour
    {
        [SerializeField] private Button button;
        [SerializeField] private TMP_Text label;

        public Button Button => button;

        public void Bind(Button source, TMP_Text text)
        {
            button = source;
            label = text;
        }

        public void Show(ArenaQueueSession session, bool menuOpen = false)
        {
            bool visible = !menuOpen && session != null && session.IsQueued;
            gameObject.SetActive(visible);
            if (!visible || label == null)
                return;
            label.text = Describe(session);
        }

        public static string Describe(ArenaQueueSession session)
        {
            if (session == null)
                return string.Empty;
            if (session.Phase == ArenaQueuePhase.Leaving)
                return "Return to ring\n" + PvpModeText.Clock(Mathf.CeilToInt(session.GraceRemaining));
            return session.ModeName + " queue\n" + Elapsed(session);
        }

        public static string Elapsed(ArenaQueueSession session)
        {
            return PvpModeText.Clock(Mathf.FloorToInt(session.Elapsed)) + " / " + PvpModeText.Clock(session.TimeoutSeconds);
        }
    }
}
