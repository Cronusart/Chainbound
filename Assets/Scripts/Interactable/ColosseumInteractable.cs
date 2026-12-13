using SignalJam.UI.MenuNavigation;
using TMPro;
using UnityEngine;

namespace Chainbound.Hub
{
    /// <summary>
    /// Opens the arena entry menu from the gather ring. Queue code stays in the menu assembly.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class ColosseumInteractable : MonoBehaviour
    {
        [SerializeField] private ArenaEntryScreen entryPrefab;
        [SerializeField] private HubGatherRingGate gate;
        [SerializeField] private HubGatherRing ring;
        [SerializeField] private TMP_Text statusLabel;
        [SerializeField] private string closedLine = "The Colosseum is closed.";

        private ArenaEntryScreen screen;
        private bool opening;

        private void Awake()
        {
            if (gate == null)
                gate = GetComponent<HubGatherRingGate>();
            if (ring == null && gate != null)
                ring = gate.Ring;
            if (ring == null)
                ring = GetComponentInChildren<HubGatherRing>(true);
            if (gate != null && ring != null)
                gate.Bind(ring);
        }

        private void OnEnable()
        {
            if (gate == null)
                return;
            gate.Interacted += OpenQueue;
            gate.LocalExited += OnLeftRing;
            gate.LocalEntered += OnReturned;
            ArenaQueueSession.Changed += OnQueueChanged;
        }

        private void OnDisable()
        {
            if (gate != null)
            {
                gate.Interacted -= OpenQueue;
                gate.LocalExited -= OnLeftRing;
                gate.LocalEntered -= OnReturned;
            }
            ArenaQueueSession.Changed -= OnQueueChanged;
        }

        public void OpenQueue()
        {
            ArenaQueueSession session = ArenaQueueSession.Instance;
            if (session != null && session.IsQueued && HubConfigClient.Current?.QueueOpen == true)
            {
                // Already queued from this ring: open the queue menu (change event or leave) at once.
                ArenaEntryScreen menu = EnsureScreen();
                if (menu != null && menu.Page == ArenaPage.Hidden)
                    menu.Show();
                return;
            }
            if (!opening)
                _ = OpenAsync();
        }

        private async System.Threading.Tasks.Task OpenAsync()
        {
            opening = true;
            HubConfig config = await HubConfigClient.RefreshAsync();
            opening = false;
            if (this == null)
                return;

            ArenaEntryScreen menu = EnsureScreen();
            if (menu == null)
            {
                ShowLine("The arena menu is missing.");
                return;
            }

            if (config == null || !config.Success || !config.QueueOpen)
            {
                ShowLine(closedLine);
                menu.ShowClosed(closedLine);
                return;
            }

            menu.Show();
        }

        private void OnLeftRing()
        {
            ArenaQueueSession session = ArenaQueueSession.Instance;
            if (session != null && session.Phase == ArenaQueuePhase.Searching)
            {
                EnsureScreen()?.ShowLeave();
                return;
            }
            if (screen != null && screen.Page != ArenaPage.Hidden)
                screen.Hide();
        }

        private void OnReturned()
        {
            if (ArenaQueueSession.Instance != null)
                ArenaQueueSession.Instance.ClearGrace();
            if (screen != null && screen.Page == ArenaPage.Leave)
                screen.Hide();
            if (gate != null && ring != null)
                gate.SetSearchingCaption(ring.Searching);
        }

        private void OnQueueChanged(ArenaQueueSession session)
        {
            if (ring == null || session == null)
                return;
            bool searching = session.IsQueued;
            ring.SetSearching(searching);
            if (gate != null)
                gate.SetSearchingCaption(searching);
        }

        private ArenaEntryScreen EnsureScreen()
        {
            if (screen != null)
                return screen;
            screen = FindFirstObjectByType<ArenaEntryScreen>(FindObjectsInactive.Include);
            if (screen == null && entryPrefab != null)
            {
                screen = Instantiate(entryPrefab);
                screen.name = "ArenaEntry";
            }
            if (screen == null)
                screen = ArenaEntryScreen.Ensure();
            return screen;
        }

        private void ShowLine(string line)
        {
            if (statusLabel != null)
                statusLabel.text = line;
            Debug.Log("[Hub] " + line);
        }
    }
}
