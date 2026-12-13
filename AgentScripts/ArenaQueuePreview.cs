using System;
using System.Threading;
using System.Threading.Tasks;
using Chainbound.Combat;
using SignalJam.UI.MenuNavigation;
using UnityEngine;

// Play Mode preview of the arena queue menu in SocialLobby. The search is a stand-in that never
// calls the server, so nothing is queued for real. Enter Play Mode first, then:
//   unity command run_script --file AgentScripts/ArenaQueuePreview.cs --entry ArenaQueuePreview.Queue
//   ... --entry ArenaQueuePreview.ChangeEvent  (the event list while the search keeps running)
//   ... --entry ArenaQueuePreview.Close        (menu closed, queue chip only)
//   ... --entry ArenaQueuePreview.Leave        (cancels the stand-in search)
public static class ArenaQueuePreview
{
    // Starts a held Casual search, then presses the ring's Interact: the queue sheet opens.
    public static string Queue()
    {
        if (!Application.isPlaying)
            return "enter Play Mode first";
        ArenaQueueSession session = ArenaQueueSession.Ensure();
        session.UseService(new HeldQueue());
        session.BeginSearch(PvpModeDefinition.DefaultCasual("pvp_casual"), Array.Empty<string>(), 120);
        var colosseum = UnityEngine.Object.FindFirstObjectByType<Chainbound.Hub.ColosseumInteractable>();
        if (colosseum == null)
            return "no Colosseum in the open scene";
        colosseum.OpenQueue();
        return "page=" + Screen()?.Page;
    }

    public static string ChangeEvent()
    {
        ArenaEntryScreen screen = Screen();
        if (screen == null)
            return "no arena menu";
        screen.ChangeEvent();
        return "page=" + screen.Page;
    }

    public static string Close()
    {
        ArenaEntryScreen screen = Screen();
        screen?.Hide();
        return "page=" + screen?.Page;
    }

    public static string Leave()
    {
        ArenaEntryScreen screen = Screen();
        screen?.LeaveQueue();
        return "phase=" + ArenaQueueSession.Instance?.Phase;
    }

    static ArenaEntryScreen Screen()
    {
        return UnityEngine.Object.FindFirstObjectByType<ArenaEntryScreen>(FindObjectsInactive.Include);
    }

    sealed class HeldQueue : IMatchmakingService
    {
        public bool IsSearching { get; private set; }
        public string LastError => string.Empty;
#pragma warning disable CS0067
        public event Action<MatchFoundPayload> OnMatchFound;
#pragma warning restore CS0067

        public Task<MatchmakingEnqueueResult> EnqueueAsync(MatchQueueRequest request, CancellationToken cancellationToken)
        {
            IsSearching = true;
            var search = new TaskCompletionSource<MatchmakingEnqueueResult>();
            cancellationToken.Register(() => search.TrySetCanceled());
            return search.Task;
        }

        public Task CancelAsync(CancellationToken cancellationToken)
        {
            IsSearching = false;
            return Task.CompletedTask;
        }
    }
}
