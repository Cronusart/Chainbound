import { SupabaseClient } from "https://esm.sh/@supabase/supabase-js@2";
import {
  JsonMap,
  jsonResponse,
  readJsonBody,
  requireAuthenticatedUser,
  requirePost,
  resolveAuthenticatedProfile,
  SERVICE_ROLE_KEY,
  str,
  supabaseAdmin,
} from "./account_helpers.ts";
import { hashMatchmakingConfig, MATCHMAKING_CONFIG, rejectEnqueue } from "./matchmaking_config.ts";
import { evaluateTeam } from "./pvp_eligibility.ts";
import {
  DEFAULT_MODE_ID,
  eligibilityCatalog,
  findMode,
  modeQueueError,
  nowUnixSeconds,
  parseTeamIds,
  PvpModeDefinition,
  rosterBounds,
} from "./pvp_modes.ts";
import { eligibilityTeam, loadTeamParty, prepareLockedParty, profileHasActiveWallet, PvpPartyWire } from "./pvp_party.ts";
import {
  isServiceRoleRequest,
  partyLockError,
  rejectionLogAllowed,
  TurnAction,
  turnRejectionRecord,
  TurnRejectionRow,
  validateTurnActions,
} from "./pvp_rules.ts";

type PvpOperation = "enqueue" | "cancel" | "matchmaker" | "lock" | "get" | "turn" | "result";

export async function handlePvp(req: Request, operation: PvpOperation): Promise<Response> {
  const early = requirePost(req);
  if (early) return early;

  const body = await readJsonBody<JsonMap>(req);
  if (!body) return jsonResponse({ success: false, error: "invalid_json" }, 400);

  const supabase = supabaseAdmin();
  // The global sweep is an ops fallback for pg_cron. Players reach their own match through get.
  if (operation === "matchmaker") {
    if (!isServiceRoleRequest(req, SERVICE_ROLE_KEY)) {
      return jsonResponse({ success: false, error: "forbidden" }, 403);
    }
    try {
      return jsonResponse(await callRpc(supabase, "pvp_matchmaker_service", {}));
    } catch (error) {
      console.error("[PvPMatch] matchmaker", error);
      return jsonResponse({ success: false, error: "pvp_failed" }, 500);
    }
  }

  try {
    const profile = await resolveAuthenticatedProfile(req, supabase, body);
    if (!profile) return jsonResponse({ success: false, error: "profile_not_found" }, 404);

    switch (operation) {
      case "enqueue": {
        const authenticated = await requireAuthenticatedUser(req);
        if (!authenticated?.userId) return jsonResponse({ success: false, error: "profile_not_found" }, 404);
        return await enqueue(supabase, profile.player_profile_id, authenticated.userId, body);
      }
      case "cancel":
        return await rpcSnapshot(supabase, "pvp_cancel_queue_service", { p_profile_id: profile.player_profile_id });
      case "lock":
        return await lockMatch(supabase, profile.player_profile_id, str(body.match_id));
      case "get":
        return await getMatch(supabase, profile.player_profile_id, str(body.match_id));
      case "turn":
        return await submitTurn(supabase, profile.player_profile_id, body);
      case "result":
        return await submitResult(supabase, profile.player_profile_id, body);
      default:
        return jsonResponse({ success: false, error: "unknown_operation" }, 400);
    }
  } catch (error) {
    console.error(`[PvPMatch] ${operation}`, error);
    return jsonResponse({ success: false, error: "pvp_failed" }, 500);
  }
}

async function enqueue(
  supabase: SupabaseClient,
  profileId: string,
  authUserId: string,
  body: JsonMap,
): Promise<Response> {
  const cfg = MATCHMAKING_CONFIG;
  const serverHash = await hashMatchmakingConfig(cfg);
  const walletLinked = cfg.requireWalletForCasual ? await profileHasActiveWallet(supabase, profileId) : false;
  // Older builds send no mode and queue Casual with their overworld party.
  const mode = findMode(str(body.mode_id) || DEFAULT_MODE_ID);
  const rejection = rejectEnqueue(cfg, serverHash, {
    queueType: str(body.queue_type) || "casual",
    rulesetId: str(body.ruleset_id),
    configHash: str(body.config_hash),
    appVersion: str(body.app_version),
    resolverHash: str(body.resolver_hash),
    rulesetHash: str(body.ruleset_hash),
    buildStamp: str(body.build_stamp),
    walletLinked,
    expectedRulesetId: mode?.rulesetId,
  });
  if (rejection) return jsonResponse({ success: false, error: rejection, phase: "idle" });
  const modeProblem = modeQueueError(mode, str(body.ruleset_id), nowUnixSeconds());
  if (modeProblem || !mode) return jsonResponse({ success: false, error: modeProblem ?? "mode_unknown", phase: "idle" });

  const teamIds = parseTeamIds(body.chainling_ids);
  if (teamIds === null) return jsonResponse({ success: false, error: "team_invalid", phase: "idle" });
  const team = await loadTeamParty(supabase, profileId, teamIds);
  if (team.error || !team.party) return jsonResponse({ success: false, error: team.error ?? "empty_party", phase: "idle" });
  const partyProblem = partyLockError(team.party.chainlings.map((chainling) => ({ currentHp: chainling.currentHp })));
  if (partyProblem) return jsonResponse({ success: false, error: partyProblem, phase: "idle" });
  const ineligible = teamEligibilityError(mode, team.party);
  if (ineligible) return jsonResponse({ success: false, phase: "idle", ...ineligible });

  const queued = await callRpc(supabase, "pvp_enqueue_service", {
    p_profile_id: profileId,
    p_queue_type: "casual",
    p_ruleset_id: mode.rulesetId,
    p_mode_id: mode.modeId,
    p_team_ids: teamIds,
    p_config_hash: serverHash,
    p_app_version: str(body.app_version),
    p_resolver_hash: str(body.resolver_hash),
    p_ruleset_hash: str(body.ruleset_hash),
    p_build_stamp: str(body.build_stamp),
    p_auth_user_id: authUserId,
    p_queue_timeout_seconds: cfg.queueTimeoutSeconds,
    p_turn_limit_seconds: cfg.turnActionTimeLimitSeconds,
    p_forfeit_misses: cfg.turnForfeitMissedTurns,
    p_rematch_cooldown_seconds: cfg.rematchCooldownSeconds,
    p_lock_deadline_seconds: cfg.lockDeadlineSeconds,
    p_result_window_seconds: cfg.resultWindowSeconds,
  });
  if (!queued.success) return jsonResponse(queued);

  await callRpc(supabase, "pvp_matchmaker_service", {});
  const after = await callRpc(supabase, "pvp_snapshot_service", { p_profile_id: profileId });
  if (str(after.state) === "created" && str(after.match_id)) {
    return await lockMatch(supabase, profileId, str(after.match_id));
  }
  return jsonResponse(after.success === false ? after : { ...after, success: true, error: str(after.error) });
}

async function getMatch(supabase: SupabaseClient, profileId: string, matchId: string): Promise<Response> {
  const snapshot = await callRpc(supabase, "pvp_snapshot_service", { p_profile_id: profileId });
  if (matchId && str(snapshot.match_id) && str(snapshot.match_id) !== matchId) {
    return jsonResponse({ ...snapshot, success: false, error: "match_mismatch" });
  }
  if (str(snapshot.state) === "created" && str(snapshot.match_id)) {
    return await lockMatch(supabase, profileId, str(snapshot.match_id));
  }
  return jsonResponse(snapshot);
}

async function lockMatch(supabase: SupabaseClient, profileId: string, matchId: string): Promise<Response> {
  if (!matchId) return jsonResponse({ success: false, error: "match_required", phase: "idle" });
  const snapshot = await callRpc(supabase, "pvp_snapshot_service", { p_profile_id: profileId });
  if (str(snapshot.match_id) !== matchId) {
    return jsonResponse({ success: false, error: "not_participant", phase: "idle" });
  }
  if (str(snapshot.state) !== "created") return jsonResponse(snapshot);

  const playerA = str(snapshot.player_a);
  const playerB = str(snapshot.player_b);
  const { data: matchRow, error: matchError } = await supabase
    .from("pvp_matches")
    .select("mode_id, team_a, team_b")
    .eq("match_id", matchId)
    .maybeSingle();
  if (matchError) throw matchError;
  // The queue snapshot names each team; loadouts are re-read now and re-checked against the mode.
  // The open window is not re-checked, so a match paired just before a cup closes still plays.
  const mode = findMode(str(matchRow?.mode_id) || DEFAULT_MODE_ID);
  const teamA = await loadTeamParty(supabase, playerA, uuidList(matchRow?.team_a));
  const teamB = await loadTeamParty(supabase, playerB, uuidList(matchRow?.team_b));
  const preparedA = lockSide(mode, teamA);
  const preparedB = lockSide(mode, teamB);
  if (preparedA.error || preparedB.error) {
    await callRpc(supabase, "pvp_lock_parties_service", {
      p_match_id: matchId,
      p_actor_id: profileId,
      p_party_a: emptyParty(),
      p_party_b: emptyParty(),
    });
    return jsonResponse({ success: false, error: preparedA.error || preparedB.error, phase: "idle" });
  }
  return await callRpcResponse(supabase, "pvp_lock_parties_service", {
    p_match_id: matchId,
    p_actor_id: profileId,
    p_party_a: preparedA.party,
    p_party_b: preparedB.party,
  });
}

async function submitTurn(supabase: SupabaseClient, profileId: string, body: JsonMap): Promise<Response> {
  const matchId = str(body.match_id);
  const turnIndex = numberValue(body.turn_index);
  const seat = str(body.seat);
  const actions = parseActions(body.actions_json);
  if (!matchId || turnIndex < 1 || (seat !== "a" && seat !== "b") || !actions) {
    return jsonResponse({ success: false, error: "invalid_turn", phase: "idle" });
  }

  const snapshot = await callRpc(supabase, "pvp_snapshot_service", { p_profile_id: profileId });
  if (str(snapshot.match_id) !== matchId || str(snapshot.seat) !== seat) {
    return jsonResponse({ success: false, error: "not_participant", phase: "idle" });
  }
  const partyJson = seat === "a" ? str(snapshot.party_a_json) : str(snapshot.party_b_json);
  const party = parseParty(partyJson);
  const chainlings = (party?.chainlings ?? []).map((chainling) => ({
    moveIds: chainling.moveIds ?? [],
    moveApCosts: chainling.moveApCosts ?? [],
    fainted: chainling.fainted === true,
  }));
  const rejection = validateTurnActions(seat, chainlings, actions);
  if (rejection) {
    await recordTurnRejection(supabase, { matchId, profileId, seat, turnIndex, reason: rejection, actions });
    return jsonResponse({ ...snapshot, success: false, error: rejection });
  }

  return await callRpcResponse(supabase, "pvp_submit_turn_service", {
    p_match_id: matchId,
    p_actor_id: profileId,
    p_turn_index: turnIndex,
    p_action: { actions },
  });
}

async function submitResult(supabase: SupabaseClient, profileId: string, body: JsonMap): Promise<Response> {
  const matchId = str(body.match_id);
  const forensicHash = str(body.forensic_hash);
  if (!matchId || !forensicHash) return jsonResponse({ success: false, error: "hash_required", phase: "idle" });
  if (body.winner_team === undefined || body.winner_team === null || body.winner_team === "") {
    return jsonResponse({ success: false, error: "winner_illegal", phase: "idle" });
  }
  const winnerTeam = numberValue(body.winner_team);
  if (winnerTeam !== 0 && winnerTeam !== 1 && winnerTeam !== -2) {
    return jsonResponse({ success: false, error: "winner_illegal", phase: "idle" });
  }
  return await callRpcResponse(supabase, "pvp_submit_result_service", {
    p_match_id: matchId,
    p_actor_id: profileId,
    p_forensic_hash: forensicHash,
    p_winner_team: winnerTeam,
  });
}

function parseActions(value: unknown): TurnAction[] | null {
  const text = typeof value === "string" ? value : "";
  if (!text) return null;
  try {
    const parsed = JSON.parse(text) as { actions?: unknown };
    if (!parsed || !Array.isArray(parsed.actions)) return null;
    return parsed.actions.map(whitelistAction);
  } catch {
    return null;
  }
}

function whitelistAction(value: unknown): TurnAction {
  const row = value && typeof value === "object" ? value as Record<string, unknown> : {};
  const action: TurnAction = { actionType: numberValue(row.actionType) };
  if ("moveIndex" in row) action.moveIndex = numberValue(row.moveIndex);
  if ("swapTargetIndex" in row) action.swapTargetIndex = numberValue(row.swapTargetIndex);
  if ("teamIndex" in row) action.teamIndex = numberValue(row.teamIndex);
  if ("targetTeamIndex" in row) action.targetTeamIndex = numberValue(row.targetTeamIndex);
  if ("targetSlotIndex" in row) action.targetSlotIndex = numberValue(row.targetSlotIndex);
  return action;
}

/**
 * Best effort: a rejected turn is logged server-side so a stale server rule shows up in
 * the data, not just in one client's log. A failed insert never changes the response.
 */
async function recordTurnRejection(supabase: SupabaseClient, row: TurnRejectionRow): Promise<void> {
  console.warn(`[PvPTurn] rejected match=${row.matchId} seat=${row.seat} turn=${row.turnIndex} reason=${row.reason}`);
  try {
    const { count, error: countError } = await supabase
      .from("pvp_turn_rejections")
      .select("rejection_id", { count: "exact", head: true })
      .eq("match_id", row.matchId)
      .eq("profile_id", row.profileId);
    if (countError) {
      console.error("[PvPTurn] rejection count failed", countError.message);
      return;
    }
    if (!rejectionLogAllowed(count ?? 0)) return;
    const { error } = await supabase.from("pvp_turn_rejections").insert(turnRejectionRecord(row));
    if (error) console.error("[PvPTurn] rejection insert failed", error.message);
  } catch (error) {
    console.error("[PvPTurn] rejection insert failed", error);
  }
}

function parseParty(text: string): PvpPartyWire | null {
  if (!text) return null;
  try {
    return JSON.parse(text) as PvpPartyWire;
  } catch {
    return null;
  }
}

function emptyParty(): PvpPartyWire {
  return { teamName: "", chainlings: [] };
}

/** team_ineligible with the evaluator's reason and position, or null when the team may enter. */
function teamEligibilityError(mode: PvpModeDefinition, party: PvpPartyWire): Record<string, unknown> | null {
  const bounds = rosterBounds(mode);
  const result = evaluateTeam(mode.eligibility, eligibilityTeam(party), eligibilityCatalog(), bounds.min, bounds.max);
  if (result.eligible) return null;
  return {
    error: "team_ineligible",
    reason: result.reason,
    chainling_index: result.chainlingIndex,
    rule_index: result.ruleIndex,
  };
}

function lockSide(
  mode: PvpModeDefinition | null,
  team: { party: PvpPartyWire | null; error: string | null },
): { party: PvpPartyWire; error: string | null } {
  if (!mode) return { party: emptyParty(), error: "mode_unknown" };
  if (team.error || !team.party) return { party: emptyParty(), error: team.error ?? "empty_party" };
  const ineligible = teamEligibilityError(mode, team.party);
  if (ineligible) return { party: emptyParty(), error: "team_ineligible" };
  return prepareLockedParty(team.party);
}

function uuidList(value: unknown): string[] {
  return Array.isArray(value) ? value.filter((id): id is string => typeof id === "string" && id.length > 0) : [];
}

function numberValue(value: unknown): number {
  const parsed = typeof value === "number" ? value : Number(value);
  return Number.isFinite(parsed) ? Math.trunc(parsed) : 0;
}

async function rpcSnapshot(supabase: SupabaseClient, fn: string, args: JsonMap): Promise<Response> {
  return await callRpcResponse(supabase, fn, args);
}

async function callRpcResponse(supabase: SupabaseClient, fn: string, args: JsonMap): Promise<Response> {
  const payload = await callRpc(supabase, fn, args);
  const status = payload.success === false && payload.error === "profile_not_found" ? 404 : 200;
  return jsonResponse(payload, status);
}

async function callRpc(supabase: SupabaseClient, fn: string, args: JsonMap): Promise<JsonMap> {
  const { data, error } = await supabase.rpc(fn, args);
  if (error) throw error;
  if (!data || typeof data !== "object") return { success: false, error: "empty_rpc" };
  return data as JsonMap;
}
