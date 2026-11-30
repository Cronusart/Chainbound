/**
 * Structural turn checks and result-window rules for casual dual-sim.
 * Cross-turn AP regen stays in the Unity resolver. A tampered resolver disputes on hash compare.
 */

import { versionsCompatible } from "./matchmaking_config.ts";
import { apCostForMove, PVP_AP_CAP } from "./move_ap.ts";
import { isBlockMove } from "./move_flags.generated.ts";

export const PVP_ROSTER_MAX = 3;
export const PVP_ACTIVE_MAX = 2;
export const HP_POLICY_FULL_HEAL = "full_heal";

export interface LockedChainling {
  moveIds: string[];
  moveApCosts?: number[];
  fainted?: boolean;
}

export interface TurnAction {
  actionType: number;
  moveIndex?: number;
  swapTargetIndex?: number;
  teamIndex?: number;
  targetTeamIndex?: number;
  targetSlotIndex?: number;
}

const UseMove = 0;
const Swap = 1;
const Pass = 2;

export interface PartyHpRow {
  currentHp: number | null;
}

/** Reject an empty, oversized, or all-fainted party. Unknown HP (-1) is not fainted. */
export function partyLockError(chainlings: PartyHpRow[]): string | null {
  const roster = Array.isArray(chainlings) ? chainlings : [];
  if (roster.length < 1) return "empty_party";
  if (roster.length > PVP_ROSTER_MAX) return "party_too_large";
  const allFainted = roster.every((chainling) => {
    const hp = chainling?.currentHp;
    return typeof hp === "number" && Number.isFinite(hp) && hp >= 0 && hp <= 0;
  });
  return allFainted ? "party_fainted" : null;
}

/** Field slots a locked roster fills. Swaps never change the count, so this cannot go stale. */
export function activeSlotCount(rosterLength: number): number {
  return Math.max(0, Math.min(PVP_ACTIVE_MAX, rosterLength));
}

/**
 * Accept a move any locked chainling can legally cast. Auto-swaps and swap-moves
 * are not in the turn log, so binding the index to the reconstructed active slot
 * rejects honest moves. The forensic hash still catches a tampered resolver.
 */
function rosterMoveError(roster: LockedChainling[], moveIndex: number): string | null {
  if (!Number.isInteger(moveIndex) || moveIndex < 0) return "move_illegal";
  let sawIndex = false;
  let sawUnknown = false;
  let sawAp = false;
  for (const chainling of roster) {
    const moveIds = Array.isArray(chainling?.moveIds) ? chainling.moveIds : [];
    if (moveIndex >= moveIds.length || !moveIds[moveIndex]) continue;
    sawIndex = true;
    const moveId = moveIds[moveIndex];
    const stamped = Array.isArray(chainling.moveApCosts) ? chainling.moveApCosts[moveIndex] : undefined;
    const catalog = apCostForMove(moveId);
    const cost = typeof stamped === "number" && Number.isFinite(stamped) ? stamped : catalog;
    if (catalog === null || cost === null || cost !== catalog) {
      sawUnknown = true;
      continue;
    }
    if (cost < 0 || cost > PVP_AP_CAP) {
      sawAp = true;
      continue;
    }
    return null;
  }
  if (!sawIndex) return "move_illegal";
  if (sawUnknown) return "move_unknown";
  if (sawAp) return "ap_illegal";
  return "move_illegal";
}

function certainMoveId(roster: LockedChainling[], moveIndex: number): string | null {
  if (!Number.isInteger(moveIndex) || moveIndex < 0) return null;
  const candidates = new Set<string>();
  for (const chainling of roster) {
    if (chainling?.fainted === true) continue;
    const moveIds = Array.isArray(chainling?.moveIds) ? chainling.moveIds : [];
    const moveId = (moveIds[moveIndex] ?? "").trim();
    if (moveId) candidates.add(moveId);
  }
  if (candidates.size !== 1) return null;
  return candidates.values().next().value ?? null;
}

function resolvedBlockTargetKey(
  expectedTeam: number,
  actorSlot: number,
  slotCount: number,
  action: TurnAction,
): string {
  const hasExplicitTarget = (action.targetTeamIndex ?? -1) >= 0 && (action.targetSlotIndex ?? -1) >= 0;
  if (hasExplicitTarget) return `${action.targetTeamIndex}:${action.targetSlotIndex}`;

  // Unity resolves an implicit SingleAlly target to the living teammate, falling back
  // to the actor. Both actors are alive when both cast, so the teammate slot is the target.
  for (let slot = 0; slot < slotCount; slot++) {
    if (slot !== actorSlot) return `${expectedTeam}:${slot}`;
  }
  return `${expectedTeam}:${actorSlot}`;
}

/**
 * Structural checks only. The server does not model which chainling holds each slot:
 * auto-swaps after a faint, swaps that resolve as Pass, and swap moves never reach the
 * turn log, so that model went stale and rejected legal swaps (M0.3 B2). Both resolvers
 * replay the same turns, and the forensic hash compare catches an illegal swap or move.
 */
export function validateTurnActions(
  seat: "a" | "b",
  chainlings: LockedChainling[],
  actions: TurnAction[],
): string | null {
  const roster = Array.isArray(chainlings) ? chainlings : [];
  if (roster.length < 1) return "empty_party";
  if (roster.length > PVP_ROSTER_MAX) return "party_too_large";
  const slotCount = activeSlotCount(roster.length);
  if (!Array.isArray(actions) || actions.length !== slotCount) return "action_count";
  const expectedTeam = seat === "a" ? 0 : 1;
  const blockTargets = new Set<string>();

  for (let slot = 0; slot < actions.length; slot++) {
    const action = actions[slot];
    if (!action || typeof action.actionType !== "number") return "action_type";
    if (action.teamIndex !== expectedTeam) return "seat_mismatch";
    if (action.actionType === Pass) continue;
    if (action.actionType === Swap) {
      // Range only: the locked roster size never changes. Who is active is the resolver's call.
      const target = action.swapTargetIndex ?? -1;
      if (!Number.isInteger(target) || target < 0 || target >= roster.length) return "swap_illegal";
      continue;
    }
    if (action.actionType !== UseMove) return "action_type";
    const moveError = rosterMoveError(roster, action.moveIndex ?? -1);
    if (moveError) return moveError;
    if (action.targetSlotIndex !== undefined && action.targetSlotIndex !== -1) {
      if (action.targetSlotIndex < 0 || action.targetSlotIndex > 1) return "target_illegal";
    }
    if (action.targetTeamIndex !== undefined && action.targetTeamIndex !== -1) {
      if (action.targetTeamIndex !== 0 && action.targetTeamIndex !== 1) return "target_illegal";
    }
    const moveId = certainMoveId(roster, action.moveIndex ?? -1);
    if (moveId && isBlockMove(moveId)) {
      const key = resolvedBlockTargetKey(expectedTeam, slot, slotCount, action);
      if (blockTargets.has(key)) return "block_target_duplicate";
      blockTargets.add(key);
    }
  }
  return null;
}

export interface TurnRejectionRow {
  matchId: string;
  profileId: string;
  seat: string;
  turnIndex: number;
  reason: string;
  actions: TurnAction[];
}

/** Rejections logged per (match, profile). Past this, a looping or hostile client stops writing rows. */
export const MAX_REJECTIONS_PER_MATCH_PROFILE = 20;
/** Logged actions per rejection. A legal turn has at most PVP_ACTIVE_MAX. */
export const MAX_LOGGED_REJECTION_ACTIONS = PVP_ACTIVE_MAX + 2;

export function rejectionLogAllowed(existingCount: number): boolean {
  return Number.isFinite(existingCount) && existingCount < MAX_REJECTIONS_PER_MATCH_PROFILE;
}

/** Insert payload for public.pvp_turn_rejections (migration 20261106120000). */
export function turnRejectionRecord(row: TurnRejectionRow): Record<string, unknown> {
  const actions = Array.isArray(row.actions) ? row.actions.slice(0, MAX_LOGGED_REJECTION_ACTIONS) : [];
  return {
    match_id: row.matchId,
    profile_id: row.profileId,
    seat: row.seat,
    turn_index: row.turnIndex,
    reason: (row.reason || "unknown").slice(0, 64),
    action_json: { actions },
  };
}

/** True when the caller presents the service-role key. Compared in constant time. */
export function isServiceRoleRequest(req: Request, serviceRoleKey: string): boolean {
  if (!serviceRoleKey) return false;
  const header = req.headers.get("Authorization") ?? "";
  const expected = `Bearer ${serviceRoleKey}`;
  if (header.length !== expected.length) return false;
  let diff = 0;
  for (let i = 0; i < expected.length; i++) diff |= header.charCodeAt(i) ^ expected.charCodeAt(i);
  return diff === 0;
}

/**
 * Mirrors pvp_submit_result_service (migration 20261106130000). A result needs a committed turn
 * and none of the seat's own turns in flight. When the opponent already played the next turn,
 * the end is contested and the match is disputed.
 */
export function resultSubmissionError(
  committedTurns: number,
  ownTurnPending: boolean,
  opponentTurnPending: boolean,
): "result_too_early" | "turn_pending" | "result_contested" | null {
  if (committedTurns < 1) return "result_too_early";
  if (ownTurnPending) return "turn_pending";
  if (opponentTurnPending) return "result_contested";
  return null;
}

/**
 * Mirrors pvp_submit_turn_service (migration 20261106130000). A seat that reported a result
 * cannot play on, and playing on after the opponent reported an end contests that end.
 */
export function turnAfterResultError(
  ownResultSubmitted: boolean,
  opponentResultSubmitted: boolean,
): "result_already_submitted" | "result_contested" | null {
  if (ownResultSubmitted) return "result_already_submitted";
  if (opponentResultSubmitted) return "result_contested";
  return null;
}

/** Mirrors pvp_snapshot_service: the opponent's hash is blank until the match is terminal. */
export function visibleForensicHashes(
  state: string,
  seat: string,
  hashA: string,
  hashB: string,
): { a: string; b: string } {
  const open = state === "created" || state === "locked" || state === "in_progress";
  if (!open) return { a: hashA, b: hashB };
  return { a: seat === "a" ? hashA : "", b: seat === "b" ? hashB : "" };
}

export function settleHashes(hashA: string | null, hashB: string | null): "pending" | "completed" | "disputed" {
  const a = (hashA ?? "").trim();
  const b = (hashB ?? "").trim();
  if (!a || !b) return "pending";
  return a === b ? "completed" : "disputed";
}

export interface ResultWindowSettlement {
  state: "pending" | "completed" | "disputed";
  winnerSeat: string | null;
}

/**
 * Both hashes compare immediately. One hash at the window end stands: a seat that played on
 * would already have contested the end, so the other seat stayed silent (migration 20261106130000).
 */
export function settleResultWindow(
  hashA: string | null,
  hashB: string | null,
  winnerA: number | null,
  winnerB: number | null,
  windowElapsed: boolean,
): ResultWindowSettlement {
  const a = (hashA ?? "").trim();
  const b = (hashB ?? "").trim();
  const both = a.length > 0 && b.length > 0;
  if (both) {
    const claimsAgree = winnerA !== null && winnerA === winnerB && (winnerA === 0 || winnerA === 1 || winnerA === -2);
    if (a === b && claimsAgree) {
      return { state: "completed", winnerSeat: winnerSeatForTeam(winnerA) };
    }
    return { state: "disputed", winnerSeat: null };
  }
  if (windowElapsed && (a.length > 0 || b.length > 0)) {
    const claim = a.length > 0 ? winnerA : winnerB;
    return { state: "completed", winnerSeat: winnerSeatForTeam(claim) };
  }
  return { state: "pending", winnerSeat: null };
}

export function winnerSeatForTeam(team: number | null): string | null {
  if (team === 0) return "a";
  if (team === 1) return "b";
  if (team === -2) return "draw";
  return null;
}

export interface MissSweep {
  missesA: number;
  missesB: number;
  state: "continue" | "forfeit_a" | "forfeit_b" | "cancelled";
}

/**
 * Mirrors pvp_sweep_timeouts_service at a passed turn deadline. A silent seat rests and its
 * timeouts in a row grow; a seat that played starts over. "continue" commits the turn with
 * the rest actions, so the waiting seat moves on.
 */
export function applyDeadlineMisses(
  missesA: number,
  missesB: number,
  seatASubmitted: boolean,
  seatBSubmitted: boolean,
  threshold: number,
  hashesPresent = false,
): MissSweep {
  if (hashesPresent) {
    return { missesA, missesB, state: "continue" };
  }
  const nextA = seatASubmitted ? 0 : missesA + 1;
  const nextB = seatBSubmitted ? 0 : missesB + 1;
  const limit = Math.max(1, threshold);
  const aOut = nextA >= limit;
  const bOut = nextB >= limit;
  if (aOut && bOut) return { missesA: nextA, missesB: nextB, state: "cancelled" };
  if (aOut) return { missesA: nextA, missesB: nextB, state: "forfeit_a" };
  if (bOut) return { missesA: nextA, missesB: nextB, state: "forfeit_b" };
  return { missesA: nextA, missesB: nextB, state: "continue" };
}

/** Mirrors pvp_rest_action: the turn a timed-out seat plays, Pass in each active slot. */
export function restActions(seat: "a" | "b", rosterSize: number): TurnAction[] {
  const teamIndex = seat === "a" ? 0 : 1;
  const slots = Math.max(1, activeSlotCount(rosterSize));
  return Array.from({ length: slots }, () => ({
    actionType: Pass,
    moveIndex: 0,
    swapTargetIndex: 0,
    teamIndex,
    targetTeamIndex: -1,
    targetSlotIndex: -1,
  }));
}

export interface PairingIdentity {
  queueType: string;
  /** Queues only pair within one mode. Rows from before modes are Casual. */
  modeId?: string;
  rulesetId: string;
  configHash: string;
  appVersion: string;
  resolverHash: string;
  rulesetHash: string;
  buildStamp: string;
  authUserId: string;
}

export function pairingCompatible(
  left: PairingIdentity,
  right: PairingIdentity,
  versionSkew: number,
): boolean {
  const authA = (left.authUserId ?? "").trim();
  const authB = (right.authUserId ?? "").trim();
  if (authA.length > 0 && authA === authB) return false;
  return left.queueType === right.queueType &&
    (left.modeId || "casual") === (right.modeId || "casual") &&
    left.rulesetId === right.rulesetId &&
    left.configHash === right.configHash &&
    left.resolverHash === right.resolverHash &&
    left.rulesetHash === right.rulesetHash &&
    left.buildStamp === right.buildStamp &&
    versionsCompatible(left.appVersion, right.appVersion, versionSkew);
}
