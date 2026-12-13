using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>
    /// Dev-menu launcher for the arena. The search is owned by ArenaQueueSession, so hiding this tab does not cancel it.
    /// </summary>
    public sealed class ColosseumQueueScreen : MenuScreen
    {
        public const string ColosseumScreenId = "colosseum";

        [SerializeField] private TMP_Text statusLabel;
        [SerializeField] private Button queueButton;
        [SerializeField] private Button cancelButton;

        protected override void Awake()
        {
            SetScreenIdentity(ColosseumScreenId, "Colosseum", GetComponent<CanvasGroup>());
            base.Awake();
        }

        public override void Show()
        {
            base.Show();
            for (int i = 0; i < transform.childCount; i++)
                transform.GetChild(i).gameObject.SetActive(false);
            if (statusLabel != null)
                statusLabel.text = "Opening the arena.";
            if (queueButton != null)
                queueButton.interactable = false;
            if (cancelButton != null)
                cancelButton.interactable = false;
            ArenaEntryScreen.PresentFromMenu();
        }

        public override void Hide()
        {
            base.Hide();
            ArenaEntryScreen existing = FindFirstObjectByType<ArenaEntryScreen>(FindObjectsInactive.Include);
            if (existing != null && existing.Page != ArenaPage.Hidden)
                existing.Hide();
        }
    }
}
