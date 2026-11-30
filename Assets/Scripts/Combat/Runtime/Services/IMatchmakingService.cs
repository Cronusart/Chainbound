using System;
using System.Threading;
using System.Threading.Tasks;

namespace Chainbound.Combat
{
    public sealed class MatchQueueRequest
    {
        public string ProfileId;
        public string QueueType = "casual";
        public string RulesetId;
        public string ConfigHash;
        public string AppVersion;
        /// <summary>The PvP mode to queue. Its ruleset comes from the server's mode list.</summary>
        public string ModeId = PvpModeDefinition.CasualModeId;
        /// <summary>Ordered team (backend chainling ids). Empty queues the overworld party.</summary>
        public System.Collections.Generic.List<string> ChainlingIds = new System.Collections.Generic.List<string>();
    }

    public sealed class MatchmakingEnqueueResult
    {
        public bool Accepted;
        public bool Waiting;
        public string Error;
        /// <summary>For team_ineligible: the eligibility reason code and the failing team slot (-1 for the team).</summary>
        public string Reason;
        public int ChainlingIndex = -1;
    }

    public sealed class MatchFoundPayload
    {
        public string MatchId;
        public int Seed;
        public int LocalTeamIndex;
        public string Seat;
        public string RulesetId;
        public CombatRulesetSO Ruleset;
        public PartySnapshot PartyA;
        public PartySnapshot PartyB;
        public System.Collections.Generic.List<CasualPvpCommittedTurn> History;
        public bool FullHeal = true;
        public int PendingTurnIndex;
        public System.Collections.Generic.List<CombatAction> PendingLocalActions;
    }

    public sealed class CasualPvpCommittedTurn
    {
        public int TurnIndex;
        public System.Collections.Generic.List<CombatAction> ActionsA;
        public System.Collections.Generic.List<CombatAction> ActionsB;
    }

    public sealed class PvpTurnCommit
    {
        public bool Committed;
        public bool Forfeited;
        public string State;
        public string Error;
        public int TurnIndex;
        public System.Collections.Generic.List<CombatAction> ActionsA;
        public System.Collections.Generic.List<CombatAction> ActionsB;
        public System.Collections.Generic.List<CombatAction> PendingLocalActions;
        /// <summary>Seconds left on the open turn when the server answered; -1 when no turn is open.</summary>
        public int SecondsRemaining = -1;
        /// <summary>Turns in a row each seat let time out (each one rested). At TimeoutLimit that seat forfeits.</summary>
        public int LocalTimeouts;
        public int OpponentTimeouts;
        public int TimeoutLimit;
    }

    public sealed class PvpResultCommit
    {
        public bool Accepted;
        public string State;
        public string Error;
        public string ForensicHashA;
        public string ForensicHashB;
        public string WinnerSeat;
    }

    public interface IMatchmakingService
    {
        bool IsSearching { get; }
        string LastError { get; }
        Task<MatchmakingEnqueueResult> EnqueueAsync(MatchQueueRequest request, CancellationToken cancellationToken);
        Task CancelAsync(CancellationToken cancellationToken);
        event Action<MatchFoundPayload> OnMatchFound;
    }

    public interface IPvPTurnBridge
    {
        Task<PvpTurnCommit> SubmitTurnAndWaitAsync(
            string matchId,
            string seat,
            int turnIndex,
            System.Collections.Generic.IReadOnlyList<CombatAction> localActions,
            CancellationToken cancellationToken);

        Task<PvpResultCommit> SubmitResultAsync(
            string matchId,
            string forensicHash,
            int winnerTeam,
            CancellationToken cancellationToken);

        /// <summary>
        /// Reads the match. Committed is true once the server holds both seats' actions for turnIndex,
        /// including a turn it rested for a seat whose time ran out.
        /// </summary>
        Task<PvpTurnCommit> PollMatchAsync(string matchId, int turnIndex, CancellationToken cancellationToken);
    }
}
