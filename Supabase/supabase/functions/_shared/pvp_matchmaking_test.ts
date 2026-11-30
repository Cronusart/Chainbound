import { assertEquals } from "https://deno.land/std@0.224.0/assert/mod.ts";
import {
  hashMatchmakingConfig,
  MATCHMAKING_CONFIG,
  matchmakingCanonical,
  rejectEnqueue,
  versionsCompatible,
} from "./matchmaking_config.ts";
import {
  applyDeadlineMisses,
  isServiceRoleRequest,
  MAX_LOGGED_REJECTION_ACTIONS,
  MAX_REJECTIONS_PER_MATCH_PROFILE,
  pairingCompatible,
  type PairingIdentity,
  partyLockError,
  rejectionLogAllowed,
  restActions,
  resultSubmissionError,
  settleHashes,
  settleResultWindow,
  turnAfterResultError,
  turnRejectionRecord,
  validateTurnActions,
  visibleForensicHashes,
} from "./pvp_rules.ts";

Deno.test("matchmaking config hash is stable sha256 of the canonical lever string", async () => {
  const canonical = matchmakingCanonical();
  assertEquals(
    canonical,
    "matchmaking|v=1|casual=1|ranked=0|walletCasual=0|walletRanked=1|queueTimeout=120|forfeitMisses=3|turnLimit=60|versionSkew=0|ruleset=pvp_casual|rematch=30|lobbyMax=16|ratingStart=100|widen=1|bandCap=400|resultWindow=45|lockDeadline=30",
  );
  const hash = await hashMatchmakingConfig();
  assertEquals(hash, "cba2e8806029769710320bbea5e1a985cf40e899f43ae19cbce9a57e5d61886c");
  assertEquals(await hashMatchmakingConfig(MATCHMAKING_CONFIG), hash);
});

Deno.test("enqueue rejects hash, ruleset, ranked, and missing wallet", async () => {
  const hash = await hashMatchmakingConfig();
  const base = {
    queueType: "casual",
    rulesetId: "pvp_casual",
    configHash: hash,
    appVersion: "1.0",
    resolverHash: "resolver",
    rulesetHash: "ruleset",
    buildStamp: "editor",
    walletLinked: false,
  };
  assertEquals(rejectEnqueue(MATCHMAKING_CONFIG, hash, base), null);
  assertEquals(rejectEnqueue(MATCHMAKING_CONFIG, hash, { ...base, configHash: "nope" }), "config_mismatch");
  assertEquals(rejectEnqueue(MATCHMAKING_CONFIG, hash, { ...base, rulesetId: "pvp_ranked" }), "ruleset_rejected");
  assertEquals(rejectEnqueue(MATCHMAKING_CONFIG, hash, { ...base, queueType: "ranked" }), "ranked_disabled");
  assertEquals(
    rejectEnqueue({ ...MATCHMAKING_CONFIG, requireWalletForCasual: true }, hash, base),
    "wallet_required",
  );
  assertEquals(rejectEnqueue({ ...MATCHMAKING_CONFIG, casualEnabled: false }, hash, base), "casual_disabled");
});

Deno.test("version skew zero requires an exact app version", () => {
  assertEquals(versionsCompatible("1.2.3", "1.2.3", 0), true);
  assertEquals(versionsCompatible("1.2.3", "1.2.4", 0), false);
  assertEquals(versionsCompatible("1.2.3", "1.2.4", 1), true);
  assertEquals(versionsCompatible("1.2.3", "9.2.4", 1), false);
});

Deno.test("pairing requires equal pins and refuses the same auth user", () => {
  const left: PairingIdentity = {
    queueType: "casual",
    rulesetId: "pvp_casual",
    configHash: "abc",
    appVersion: "1",
    resolverHash: "resolver",
    rulesetHash: "ruleset",
    buildStamp: "editor",
    authUserId: "user-a",
  };
  assertEquals(pairingCompatible(left, { ...left, authUserId: "user-b" }, 0), true);
  assertEquals(pairingCompatible(left, { ...left }, 0), false);
  assertEquals(pairingCompatible(left, { ...left, authUserId: "user-b", configHash: "def" }, 0), false);
  assertEquals(pairingCompatible(left, { ...left, authUserId: "user-b", resolverHash: "other" }, 0), false);
  assertEquals(pairingCompatible(left, { ...left, authUserId: "user-b", buildStamp: "device" }, 0), false);
  assertEquals(pairingCompatible(left, { ...left, authUserId: "user-b", appVersion: "2" }, 0), false);
});

Deno.test("turn validation checks moves, AP, seats, and swap range", () => {
  const party = [{ moveIds: ["baseline_jab"], moveApCosts: [1] }];
  assertEquals(validateTurnActions("a", party, [{ actionType: 0, moveIndex: 0, teamIndex: 0 }]), null);
  assertEquals(validateTurnActions("a", party, [{ actionType: 0, moveIndex: 1, teamIndex: 0 }]), "move_illegal");
  assertEquals(validateTurnActions("a", party, [{ actionType: 0, moveIndex: 0 }]), "seat_mismatch");
  assertEquals(
    validateTurnActions("a", [{ moveIds: ["not_a_move"], moveApCosts: [1] }], [{
      actionType: 0,
      moveIndex: 0,
      teamIndex: 0,
    }]),
    "move_unknown",
  );
  assertEquals(validateTurnActions("a", party, [{ actionType: 3, teamIndex: 0 }]), "action_type");
  assertEquals(validateTurnActions("b", party, [{ actionType: 2, teamIndex: 0 }]), "seat_mismatch");
  assertEquals(validateTurnActions("a", party, [{ actionType: 1, swapTargetIndex: 1, teamIndex: 0 }]), "swap_illegal");
  assertEquals(validateTurnActions("a", party, []), "action_count");

  const bench = [
    { moveIds: ["baseline_jab"], moveApCosts: [1] },
    { moveIds: ["baseline_jab"], moveApCosts: [1] },
    { moveIds: ["baseline_jab"], moveApCosts: [1], fainted: true },
  ];
  assertEquals(
    validateTurnActions("a", bench, [
      { actionType: 1, swapTargetIndex: 3, teamIndex: 0 },
      { actionType: 2, teamIndex: 0 },
    ]),
    "swap_illegal",
  );
  assertEquals(
    validateTurnActions("a", bench, [
      { actionType: 1, swapTargetIndex: -1, teamIndex: 0 },
      { actionType: 2, teamIndex: 0 },
    ]),
    "swap_illegal",
  );
  assertEquals(
    validateTurnActions("a", party, [{
      actionType: 0,
      moveIndex: 0,
      teamIndex: 0,
      targetTeamIndex: 0,
      targetSlotIndex: 0,
    }]),
    null,
  );
  assertEquals(
    validateTurnActions("a", party, [{
      actionType: 0,
      moveIndex: 0,
      teamIndex: 0,
      targetTeamIndex: 1,
      targetSlotIndex: 0,
    }]),
    null,
  );
  assertEquals(
    validateTurnActions("a", party, [{ actionType: 0, moveIndex: 0, teamIndex: 0, targetTeamIndex: 2 }]),
    "target_illegal",
  );

  const benchMove = [
    { moveIds: ["baseline_jab"], moveApCosts: [1] },
    { moveIds: ["baseline_jab", "baseline_jab"], moveApCosts: [1, 1] },
  ];
  assertEquals(
    validateTurnActions("a", benchMove, [
      { actionType: 0, moveIndex: 1, teamIndex: 0 },
      { actionType: 2, teamIndex: 0 },
    ]),
    null,
  );
});
Deno.test("swaps are not checked against a server active-slot model (B2)", () => {
  const roster = [
    { moveIds: ["baseline_jab"], moveApCosts: [1] },
    { moveIds: ["baseline_jab"], moveApCosts: [1] },
    { moveIds: ["baseline_jab"], moveApCosts: [1] },
  ];
  // The old model thought slots held roster 0 and 1, so these were "already active" or
  // "fainted". After an auto-swap or a swap that resolved as Pass, the client can legally
  // pick them. Any in-range target passes; the dual resolver and forensic hash decide.
  assertEquals(
    validateTurnActions("a", roster, [
      { actionType: 1, swapTargetIndex: 0, teamIndex: 0 },
      { actionType: 2, teamIndex: 0 },
    ]),
    null,
  );
  assertEquals(
    validateTurnActions("a", roster, [
      { actionType: 2, teamIndex: 0 },
      { actionType: 1, swapTargetIndex: 1, teamIndex: 0 },
    ]),
    null,
  );
  assertEquals(
    validateTurnActions("a", [...roster.slice(0, 2), { ...roster[2], fainted: true }], [
      { actionType: 1, swapTargetIndex: 2, teamIndex: 0 },
      { actionType: 2, teamIndex: 0 },
    ]),
    null,
  );
  // A swap followed by a swap back, then another swap, is fine on every turn.
  for (const target of [2, 0, 2]) {
    assertEquals(
      validateTurnActions("b", roster, [
        { actionType: 1, swapTargetIndex: target, teamIndex: 1 },
        { actionType: 0, moveIndex: 0, teamIndex: 1 },
      ]),
      null,
    );
  }
  assertEquals(validateTurnActions("a", roster, [{ actionType: 2, teamIndex: 0 }]), "action_count");
});

Deno.test("turn validation rejects only certain duplicate block targets", () => {
  const certain = [
    { moveIds: ["ember_wall", "guard_posture"], moveApCosts: [2, 1] },
    { moveIds: ["ember_wall", "guard_posture"], moveApCosts: [2, 1] },
  ];
  const target = { targetTeamIndex: 0, targetSlotIndex: 0 };
  assertEquals(
    validateTurnActions("a", certain, [
      { actionType: 0, moveIndex: 0, teamIndex: 0, ...target },
      { actionType: 0, moveIndex: 0, teamIndex: 0, ...target },
    ]),
    "block_target_duplicate",
  );
  assertEquals(
    validateTurnActions("a", certain, [
      { actionType: 0, moveIndex: 0, teamIndex: 0, targetTeamIndex: 0, targetSlotIndex: 0 },
      { actionType: 0, moveIndex: 0, teamIndex: 0 },
    ]),
    "block_target_duplicate",
  );
  assertEquals(
    validateTurnActions("a", certain, [
      { actionType: 0, moveIndex: 0, teamIndex: 0, targetTeamIndex: 0, targetSlotIndex: 0 },
      { actionType: 0, moveIndex: 0, teamIndex: 0 },
    ]),
    "block_target_duplicate",
  );
  assertEquals(
    validateTurnActions("a", certain, [
      { actionType: 0, moveIndex: 0, teamIndex: 0, ...target },
      { actionType: 0, moveIndex: 1, teamIndex: 0, ...target },
    ]),
    null,
  );

  const uncertain = [
    { moveIds: ["ember_wall"], moveApCosts: [2] },
    { moveIds: ["barrier_wall"], moveApCosts: [1] },
  ];
  assertEquals(
    validateTurnActions("a", uncertain, [
      { actionType: 0, moveIndex: 0, teamIndex: 0, ...target },
      { actionType: 0, moveIndex: 0, teamIndex: 0, ...target },
    ]),
    null,
  );
});

Deno.test("rejected turns map to a pvp_turn_rejections row (B6)", async () => {
  const actions = [{ actionType: 1, swapTargetIndex: 7, teamIndex: 0 }];
  assertEquals(
    turnRejectionRecord({
      matchId: "00000000-0000-0000-0000-000000000001",
      profileId: "00000000-0000-0000-0000-000000000002",
      seat: "a",
      turnIndex: 3,
      reason: "swap_illegal",
      actions,
    }),
    {
      match_id: "00000000-0000-0000-0000-000000000001",
      profile_id: "00000000-0000-0000-0000-000000000002",
      seat: "a",
      turn_index: 3,
      reason: "swap_illegal",
      action_json: { actions },
    },
  );
  const long = turnRejectionRecord({
    matchId: "m",
    profileId: "p",
    seat: "b",
    turnIndex: 1,
    reason: "x".repeat(80),
    actions: [],
  });
  assertEquals((long.reason as string).length, 64);

  const migration = await Deno.readTextFile(
    new URL("../../migrations/20261106120000_pvp_turn_rejections.sql", import.meta.url),
  );
  assertEquals(migration.includes("CREATE TABLE IF NOT EXISTS public.pvp_turn_rejections"), true);
  assertEquals(migration.includes("ENABLE ROW LEVEL SECURITY"), true);
  assertEquals(
    migration.includes("REVOKE ALL ON TABLE public.pvp_turn_rejections FROM PUBLIC, anon, authenticated"),
    true,
  );
  assertEquals(migration.includes("char_length(reason) BETWEEN 1 AND 64"), true);

  const edge = await Deno.readTextFile(new URL("./pvp_edge.ts", import.meta.url));
  assertEquals(edge.includes('.from("pvp_turn_rejections").insert('), true);
  assertEquals(edge.includes("priorActionsForSeat"), false);
});

Deno.test("party lock rejects an oversized or all-fainted roster", () => {
  assertEquals(partyLockError([{ currentHp: -1 }]), null);
  assertEquals(partyLockError([]), "empty_party");
  assertEquals(partyLockError([{ currentHp: 0 }, { currentHp: 0 }, { currentHp: 0 }]), "party_fainted");
  assertEquals(partyLockError([{ currentHp: 0 }, { currentHp: -1 }]), null);
  assertEquals(
    partyLockError([{ currentHp: 10 }, { currentHp: 10 }, { currentHp: 10 }, { currentHp: 10 }]),
    "party_too_large",
  );
});

Deno.test("one forensic hash stands at the window end and misses stop", () => {
  assertEquals(settleResultWindow("abc", "", 0, null, false), { state: "pending", winnerSeat: null });
  assertEquals(settleResultWindow("abc", "", 0, null, true), { state: "completed", winnerSeat: "a" });
  assertEquals(settleResultWindow("", "abc", null, -2, true), { state: "completed", winnerSeat: "draw" });
  assertEquals(settleResultWindow("abc", "abc", 1, 1, false), { state: "completed", winnerSeat: "b" });
  assertEquals(settleResultWindow("abc", "abc", 0, 1, false), { state: "disputed", winnerSeat: null });
  assertEquals(settleResultWindow("abc", "def", 0, 0, false), { state: "disputed", winnerSeat: null });
  assertEquals(applyDeadlineMisses(1, 1, false, false, 2, true), { missesA: 1, missesB: 1, state: "continue" });
});

Deno.test("equal forensic hashes complete and mismatches dispute", () => {
  assertEquals(settleHashes("abc", ""), "pending");
  assertEquals(settleHashes("abc", "abc"), "completed");
  assertEquals(settleHashes("abc", "def"), "disputed");
});

Deno.test("timed-out turns rest, and three in a row forfeit or cancel", () => {
  assertEquals(MATCHMAKING_CONFIG.turnForfeitMissedTurns, 3);
  assertEquals(applyDeadlineMisses(0, 0, true, false, 3), { missesA: 0, missesB: 1, state: "continue" });
  assertEquals(applyDeadlineMisses(1, 0, true, false, 3), { missesA: 0, missesB: 1, state: "continue" });
  assertEquals(applyDeadlineMisses(0, 1, true, false, 3), { missesA: 0, missesB: 2, state: "continue" });
  assertEquals(applyDeadlineMisses(0, 2, true, false, 3), { missesA: 0, missesB: 3, state: "forfeit_b" });
  assertEquals(applyDeadlineMisses(2, 2, false, false, 3), { missesA: 3, missesB: 3, state: "cancelled" });
  assertEquals(restActions("b", 3), [
    { actionType: 2, moveIndex: 0, swapTargetIndex: 0, teamIndex: 1, targetTeamIndex: -1, targetSlotIndex: -1 },
    { actionType: 2, moveIndex: 0, swapTargetIndex: 0, teamIndex: 1, targetTeamIndex: -1, targetSlotIndex: -1 },
  ]);
  assertEquals(restActions("a", 1).length, 1);
  assertEquals(validateTurnActions("b", [{ moveIds: ["x"] }, { moveIds: ["x"] }, { moveIds: ["x"] }], restActions("b", 3)), null);
});

Deno.test("migration keeps pvp tables service-role only and pairs with skip locked", async () => {
  const source = await Deno.readTextFile(
    new URL("../../migrations/20261007233709_pvp_battle_spine.sql", import.meta.url),
  );
  assertEquals(source.includes("CREATE TABLE IF NOT EXISTS public.matchmaking_queue"), true);
  assertEquals(source.includes("CREATE TABLE IF NOT EXISTS public.pvp_matches"), true);
  assertEquals(source.includes("CREATE TABLE IF NOT EXISTS public.pvp_match_turns"), true);
  assertEquals(source.includes("FOR UPDATE SKIP LOCKED"), true);
  assertEquals(source.includes("REVOKE ALL ON TABLE public.pvp_matches FROM PUBLIC, anon, authenticated"), true);
  assertEquals(source.includes("GRANT EXECUTE ON FUNCTION public.pvp_submit_turn_service"), true);
  assertEquals(source.includes("extensions.gen_random_bytes"), true);

  const hardeningFiles = [
    "20261008031031_pvp_spine_hardening.sql",
    "20261008031129_pvp_spine_result_window.sql",
    "20261008031150_pvp_spine_snapshot.sql",
    "20261008031212_pvp_spine_matchmaker.sql",
    "20261008031233_pvp_spine_lock_and_result.sql",
  ];
  let hardening = "";
  for (const name of hardeningFiles) {
    hardening += await Deno.readTextFile(new URL(`../../migrations/${name}`, import.meta.url));
  }
  assertEquals(hardening.includes("pvp_matchmaker_service"), true);
  assertEquals(hardening.includes("FOR UPDATE SKIP LOCKED"), true);
  assertEquals(hardening.includes("idx_pvp_matches_player_a_created"), true);
  assertEquals(hardening.includes("state = 'disputed'"), true);
  assertEquals(
    hardening.includes("REVOKE ALL ON FUNCTION public.pvp_matchmaker_service() FROM PUBLIC, anon, authenticated"),
    true,
  );

  let snapshotFix = false;
  for await (const entry of Deno.readDir(new URL("../../migrations/", import.meta.url))) {
    if (!entry.name.endsWith(".sql")) continue;
    const text = await Deno.readTextFile(new URL(`../../migrations/${entry.name}`, import.meta.url));
    if (text.includes("pending_actions_json") && text.includes("v_queue.enqueued_at > v_match.created_at")) {
      snapshotFix = true;
    }
  }
  assertEquals(snapshotFix, true);
});

Deno.test("results need a committed turn and contest an opponent who played on (P0)", () => {
  assertEquals(resultSubmissionError(0, false, false), "result_too_early");
  assertEquals(resultSubmissionError(3, true, false), "turn_pending");
  assertEquals(resultSubmissionError(3, false, true), "result_contested");
  assertEquals(resultSubmissionError(3, false, false), null);
  assertEquals(turnAfterResultError(true, false), "result_already_submitted");
  assertEquals(turnAfterResultError(false, true), "result_contested");
  assertEquals(turnAfterResultError(false, false), null);
});

Deno.test("the opponent's forensic hash stays hidden until the match is terminal (P0)", () => {
  assertEquals(visibleForensicHashes("in_progress", "a", "own", "theirs"), { a: "own", b: "" });
  assertEquals(visibleForensicHashes("locked", "b", "theirs", "own"), { a: "", b: "own" });
  assertEquals(visibleForensicHashes("completed", "a", "h1", "h2"), { a: "h1", b: "h2" });
  assertEquals(visibleForensicHashes("disputed", "b", "h1", "h2"), { a: "h1", b: "h2" });
});

Deno.test("rejection logging is capped per match and trims actions (P0)", () => {
  assertEquals(rejectionLogAllowed(0), true);
  assertEquals(rejectionLogAllowed(MAX_REJECTIONS_PER_MATCH_PROFILE - 1), true);
  assertEquals(rejectionLogAllowed(MAX_REJECTIONS_PER_MATCH_PROFILE), false);
  const flood = Array.from({ length: 50 }, () => ({ actionType: 2, teamIndex: 0 }));
  const record = turnRejectionRecord({
    matchId: "m",
    profileId: "p",
    seat: "a",
    turnIndex: 1,
    reason: "action_count",
    actions: flood,
  });
  assertEquals((record.action_json as { actions: unknown[] }).actions.length, MAX_LOGGED_REJECTION_ACTIONS);
});

Deno.test("the global matchmaker sweep needs the service-role key (P0)", async () => {
  const withAuth = (value: string | null) =>
    new Request("https://example.test/pvp_matchmaker", {
      method: "POST",
      headers: value === null ? {} : { Authorization: value },
    });
  assertEquals(isServiceRoleRequest(withAuth("Bearer service-key"), "service-key"), true);
  assertEquals(isServiceRoleRequest(withAuth("Bearer player-jwt"), "service-key"), false);
  assertEquals(isServiceRoleRequest(withAuth("Bearer service-ke"), "service-key"), false);
  assertEquals(isServiceRoleRequest(withAuth(null), "service-key"), false);
  assertEquals(isServiceRoleRequest(withAuth("Bearer "), ""), false);

  const edge = await Deno.readTextFile(new URL("./pvp_edge.ts", import.meta.url));
  assertEquals(edge.includes("sweepCreatedMatches"), false);
  assertEquals(edge.includes("isServiceRoleRequest(req, SERVICE_ROLE_KEY)"), true);
  assertEquals(edge.includes("rejectionLogAllowed("), true);
});

Deno.test("result integrity migration keeps functions service-role only (P0)", async () => {
  const sql = await Deno.readTextFile(
    new URL("../../migrations/20261106130000_pvp_result_integrity.sql", import.meta.url),
  );
  for (
    const fn of [
      "pvp_apply_result_window(uuid)",
      "pvp_mark_result_contested(uuid)",
      "pvp_submit_turn_service(uuid, uuid, integer, jsonb)",
      "pvp_submit_result_service(uuid, uuid, text, integer)",
      "pvp_snapshot_core(uuid)",
      "pvp_snapshot_service(uuid)",
    ]
  ) {
    assertEquals(sql.includes(`REVOKE ALL ON FUNCTION public.${fn} FROM PUBLIC, anon, authenticated`), true, fn);
    assertEquals(sql.includes(`GRANT EXECUTE ON FUNCTION public.${fn} TO service_role`), true, fn);
  }
  for (const code of ["result_too_early", "turn_pending", "result_contested", "result_already_submitted"]) {
    assertEquals(sql.includes(`'${code}'`), true, code);
  }
  assertEquals(sql.includes("RENAME TO pvp_snapshot_core"), true);
  const definers = (sql.match(/SECURITY DEFINER/g) ?? []).length;
  assertEquals((sql.match(/SECURITY DEFINER\s+SET search_path = ''/g) ?? []).length, definers);
  assertEquals(sql.includes("'single_report'"), true);
  assertEquals(sql.includes("auto_rest"), true);
});
