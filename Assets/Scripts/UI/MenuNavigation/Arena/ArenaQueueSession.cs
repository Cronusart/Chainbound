using System;
using System.Collections.Generic;
using System.Threading;
using System.Threading.Tasks;
using Chainbound.Combat;
using UnityEngine;

namespace SignalJam.UI.MenuNavigation
{
    public enum ArenaQueuePhase
    {
        Idle,
        Searching,
        Leaving,
        Cancelled,
        Failed,
        Matched,
    }

    /// <summary>
    /// Owns the casual enqueue so the search keeps running after the menu closes.
    /// Stepping out of the ring starts a leave grace; stepping back in clears it.
    /// </summary>
    public sealed class ArenaQueueSession : MonoBehaviour
    {
        public static ArenaQueueSession Instance { get; private set; }
        public static event Action<ArenaQueueSession> Changed;

        readonly List<string> teamIds = new List<string>();
        IMatchmakingService matchmaking;
        CancellationTokenSource search;
        bool abandon;

        public ArenaQueuePhase Phase { get; private set; }
        public string ModeId { get; private set; } = string.Empty;
        public string ModeName { get; private set; } = string.Empty;
        public float Elapsed { get; private set; }
        public float GraceRemaining { get; private set; }
        public float GraceSeconds { get; set; } = 8f;
        public int TimeoutSeconds { get; private set; } = 120;
        public string Status { get; private set; } = string.Empty;
        public IReadOnlyList<string> TeamIds => teamIds;
        public Task Running { get; private set; } = Task.CompletedTask;

        public bool IsQueued => Phase == ArenaQueuePhase.Searching || Phase == ArenaQueuePhase.Leaving;

        public static ArenaQueueSession Ensure()
        {
            if (Instance != null)
                return Instance;
            ArenaQueueSession existing = FindFirstObjectByType<ArenaQueueSession>(FindObjectsInactive.Include);
            if (existing != null)
            {
                Instance = existing;
                return existing;
            }
            var host = new GameObject("ArenaQueueSession");
            if (Application.isPlaying)
                DontDestroyOnLoad(host);
            return host.AddComponent<ArenaQueueSession>();
        }

        public void UseService(IMatchmakingService service)
        {
            matchmaking = service;
        }

        private void OnEnable()
        {
            if (Instance != null && Instance != this)
            {
                Destroy(gameObject);
                return;
            }
            Instance = this;
        }

        private void OnDisable()
        {
            if (Instance == this)
                Instance = null;
        }

        private void OnDestroy()
        {
            if (search == null)
                return;
            CancellationTokenSource previous = search;
            search = null;
            previous.Cancel();
        }

        private void Update()
        {
            if (Application.isPlaying)
                Tick(Time.unscaledDeltaTime);
        }

        public void Tick(float deltaTime)
        {
            if (Phase != ArenaQueuePhase.Searching && Phase != ArenaQueuePhase.Leaving)
                return;

            Elapsed += Mathf.Max(0f, deltaTime);
            if (Phase != ArenaQueuePhase.Leaving)
            {
                Publish();
                return;
            }

            GraceRemaining -= Mathf.Max(0f, deltaTime);
            if (GraceRemaining > 0f)
            {
                Publish();
                return;
            }

            _ = CancelSearch();
        }

        public void BeginSearch(PvpModeDefinition mode, IReadOnlyList<string> ids, int timeoutSeconds)
        {
            Task previous = Abandon();
            ModeId = mode != null ? mode.modeId : string.Empty;
            ModeName = mode != null && !string.IsNullOrWhiteSpace(mode.displayName) ? mode.displayName : "Casual";
            teamIds.Clear();
            if (ids != null)
                teamIds.AddRange(ids);
            TimeoutSeconds = Mathf.Max(1, timeoutSeconds);
            Elapsed = 0f;
            GraceRemaining = 0f;
            Phase = ArenaQueuePhase.Searching;
            Status = "Searching for a " + ModeName + " match.";
            search = new CancellationTokenSource();
            Running = Run(mode, search.Token, previous);
            Publish();
        }

        public void BeginLeaveGrace()
        {
            if (Phase != ArenaQueuePhase.Searching)
                return;
            Phase = ArenaQueuePhase.Leaving;
            GraceRemaining = Mathf.Max(1f, GraceSeconds);
            Status = "Return to the ring to keep your place.";
            Publish();
        }

        public void ClearGrace()
        {
            if (Phase != ArenaQueuePhase.Leaving)
                return;
            Phase = ArenaQueuePhase.Searching;
            GraceRemaining = 0f;
            Status = "Searching for a " + ModeName + " match.";
            Publish();
        }

        public async Task CancelSearch()
        {
            if (Phase == ArenaQueuePhase.Searching || Phase == ArenaQueuePhase.Leaving)
            {
                Phase = ArenaQueuePhase.Cancelled;
                Status = "Queue cancelled.";
            }
            await AbandonAsync();
            Publish();
        }

        async Task Run(PvpModeDefinition mode, CancellationToken token, Task previousCancel)
        {
            IMatchmakingService service = Resolve();
            if (service == null)
            {
                Fail("Matchmaking is not available.");
                return;
            }

            MatchmakingEnqueueResult result;
            try
            {
                // pvp_cancel_queue removes this profile's waiting row, so it must land before the new enqueue.
                if (previousCancel != null)
                    await previousCancel;
                if (token.IsCancellationRequested || this == null)
                    return;
                result = await service.EnqueueAsync(new MatchQueueRequest
                {
                    QueueType = "casual",
                    ModeId = mode != null ? mode.modeId : PvpModeDefinition.CasualModeId,
                    ChainlingIds = new List<string>(teamIds),
                }, token);
            }
            catch (OperationCanceledException)
            {
                return;
            }
            catch (Exception) when (token.IsCancellationRequested)
            {
                return;
            }

            if (token.IsCancellationRequested || this == null)
                return;
            if (abandon || Phase == ArenaQueuePhase.Cancelled)
                return;
            if (result != null && result.Accepted)
            {
                Phase = ArenaQueuePhase.Matched;
                Status = "Match found.";
                Publish();
                return;
            }

            Fail(ArenaQueueMessages.For(result));
        }

        void Fail(string message)
        {
            if (Phase == ArenaQueuePhase.Cancelled)
                return;
            Phase = ArenaQueuePhase.Failed;
            Status = message;
            Publish();
        }

        IMatchmakingService Resolve()
        {
            if (matchmaking != null)
                return matchmaking;
            matchmaking = SupabaseMatchmakingService.Instance;
            return matchmaking;
        }

        Task Abandon()
        {
            if (search == null)
                return Task.CompletedTask;
            abandon = true;
            CancellationTokenSource previous = search;
            search = null;
            previous.Cancel();
            Task cancelled = matchmaking != null
                ? QuietCancel(matchmaking)
                : Task.CompletedTask;
            abandon = false;
            return cancelled;
        }

        static async Task QuietCancel(IMatchmakingService service)
        {
            try
            {
                await service.CancelAsync(CancellationToken.None);
            }
            catch (Exception exception)
            {
                Debug.LogWarning("[Arena] Queue cancel before switching failed: " + exception.Message);
            }
        }

        async Task AbandonAsync()
        {
            abandon = true;
            CancellationTokenSource previous = search;
            search = null;
            if (previous != null)
                previous.Cancel();
            if (matchmaking != null)
                await matchmaking.CancelAsync(CancellationToken.None);
            abandon = false;
        }

        void Publish()
        {
            Changed?.Invoke(this);
        }
    }
}
