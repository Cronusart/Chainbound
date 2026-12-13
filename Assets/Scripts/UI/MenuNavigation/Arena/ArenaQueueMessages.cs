using Chainbound.Combat;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>Player-facing lines for matchmaking errors, including codes the old queue screen left raw.</summary>
    public static class ArenaQueueMessages
    {
        public static string For(MatchmakingEnqueueResult result)
        {
            if (result == null)
                return "The match server cannot be reached.";
            if (result.Error == "team_ineligible")
                return string.IsNullOrEmpty(result.Reason)
                    ? "That team cannot enter this mode."
                    : PvpModeText.Reason(result.Reason) + ".";
            return For(result.Error);
        }

        public static string For(string error)
        {
            switch (error)
            {
                case "config_mismatch":
                    return "Game version does not match the server. Update and try again.";
                case "update_required":
                    return "Update the game to play this mode.";
                case "server_unreachable":
                    return "The match server cannot be reached.";
                case "casual_disabled":
                    return "Casual battles are turned off.";
                case "mode_unknown":
                    return "That mode is no longer available.";
                case "mode_closed":
                    return "That mode is not open right now.";
                case "mode_not_queueable":
                    return "That mode cannot be queued yet.";
                case "ruleset_rejected":
                    return "This mode changed. Reopen the Colosseum and try again.";
                case "team_invalid":
                case "team_not_owned":
                    return "That team is not valid any more. Pick it again.";
                case "empty_party":
                    return "Pick a team before queueing.";
                case "wallet_required":
                    return "Connect a wallet before queueing.";
                case "match_in_progress":
                    return "You already have a match in progress.";
                case "search_expired":
                    return "Search expired.";
                case "enqueue_cooldown":
                    return "Wait a moment before searching again.";
                case "hub_locked":
                    return "The Colosseum is closed. The ferry is not sailing yet.";
                case "party_fainted":
                    return "Your team has no chainlings that can battle.";
                case "party_too_large":
                    return "This mode allows at most three chainlings.";
                case "party_move_unknown":
                    return "A team move is not legal for PvP battles.";
                case "profile_required":
                    return "Sign in before joining a ring.";
                case "build_stamp_missing":
                case "build_stamp_required":
                    return "This build cannot queue. Update and try again.";
                case "ranked_disabled":
                case "ranked_not_in_m0":
                    return "Ranked battles are not open yet.";
                case "queue_type_rejected":
                    return "That competition cannot be queued yet.";
                case "app_version_required":
                    return "The game version is missing. Update and try again.";
                case "resolver_hash_required":
                case "ruleset_hash_required":
                    return "This mode changed. Update and try again.";
                case "enqueue_rejected":
                    return "The queue refused the team.";
                case "cancelled":
                    return "Queue cancelled.";
                default:
                    return string.IsNullOrEmpty(error) ? "The queue could not start." : error;
            }
        }
    }
}
