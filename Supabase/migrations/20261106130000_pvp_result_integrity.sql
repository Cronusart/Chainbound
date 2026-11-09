-- Casual PvP P0: result integrity. Does not edit applied spine migrations.
-- 1. A result needs at least one committed turn and none of the caller's own turns in flight.
-- 2. A seat that has reported a result cannot submit more turns.
-- 3. One seat reporting an end while the other plays the next turn is a contested end. The match
--    is disputed at once instead of after the result window; only a re-sim referee can tell
--    which seat is right.
-- 4. The opponent's forensic hash stays hidden until the match is terminal.
-- 5. pvp_matches.result_basis records why a result closed, for later referee and rating work.
-- 6. One reported result with a silent opponent stands when the result window ends.
-- 7. Turn timer: a seat that misses the turn deadline rests (Pass in every active slot) and the
--    turn commits, so the other seat is never stuck waiting. forfeit_miss_threshold timeouts in
--    a row forfeit that seat; both seats reaching it cancels the match.
-- 8. The snapshot reports the seconds left on the turn and each seat's timeouts in a row.

ALTER TABLE public.pvp_matches
    ADD COLUMN IF NOT EXISTS result_turn_a integer,
    ADD COLUMN IF NOT EXISTS result_turn_b integer,
    ADD COLUMN IF NOT EXISTS result_basis text;

ALTER TABLE public.pvp_match_turns
    ADD COLUMN IF NOT EXISTS auto_rest boolean NOT NULL DEFAULT false;

DO $constraint$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_catalog.pg_constraint WHERE conname = 'pvp_matches_result_basis_check'
    ) THEN
        ALTER TABLE public.pvp_matches
            ADD CONSTRAINT pvp_matches_result_basis_check
            CHECK (result_basis IS NULL OR result_basis IN ('agreed', 'mismatch', 'single_report', 'contested'));
    END IF;
END
$constraint$;

-- Rejected turns keep a small action payload. The edge function trims it before insert.
DO $constraint$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_catalog.pg_constraint WHERE conname = 'pvp_turn_rejections_action_size_check'
    ) THEN
        ALTER TABLE public.pvp_turn_rejections
            ADD CONSTRAINT pvp_turn_rejections_action_size_check
            CHECK (pg_catalog.pg_column_size(action_json) <= 2048) NOT VALID;
    END IF;
END
$constraint$;

CREATE OR REPLACE FUNCTION public.pvp_apply_result_window(p_match_id uuid)
RETURNS void
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
DECLARE
    v_match public.pvp_matches%ROWTYPE;
    v_window integer;
BEGIN
    SELECT * INTO v_match
    FROM public.pvp_matches
    WHERE match_id = p_match_id
    FOR UPDATE;
    IF NOT FOUND OR v_match.state NOT IN ('locked', 'in_progress') THEN
        RETURN;
    END IF;
    IF v_match.forensic_hash_a IS NULL AND v_match.forensic_hash_b IS NULL THEN
        RETURN;
    END IF;

    v_window := GREATEST(1, COALESCE(v_match.result_window_seconds, 45));
    IF v_match.forensic_hash_a IS NOT NULL AND v_match.forensic_hash_b IS NOT NULL THEN
        IF v_match.forensic_hash_a = v_match.forensic_hash_b
           AND v_match.winner_claim_a IS NOT NULL
           AND v_match.winner_claim_a = v_match.winner_claim_b
           AND v_match.winner_claim_a IN (-2, 0, 1) THEN
            UPDATE public.pvp_matches
            SET state = 'completed',
                winner_seat = public.pvp_winner_seat(winner_claim_a),
                result_basis = 'agreed',
                turn_deadline_at = NULL,
                result_deadline_at = NULL,
                updated_at = pg_catalog.now()
            WHERE match_id = p_match_id;
        ELSE
            UPDATE public.pvp_matches
            SET state = 'disputed',
                winner_seat = NULL,
                result_basis = 'mismatch',
                turn_deadline_at = NULL,
                result_deadline_at = NULL,
                updated_at = pg_catalog.now()
            WHERE match_id = p_match_id;
        END IF;
        RETURN;
    END IF;

    IF v_match.result_deadline_at IS NULL THEN
        UPDATE public.pvp_matches
        SET result_deadline_at = pg_catalog.now() + make_interval(secs => v_window),
            updated_at = pg_catalog.now()
        WHERE match_id = p_match_id;
        RETURN;
    END IF;

    -- One seat reported and the other stayed silent: a seat that played on would have contested
    -- the end already, so the reported result stands.
    IF v_match.result_deadline_at <= pg_catalog.now() THEN
        UPDATE public.pvp_matches
        SET state = 'completed',
            winner_seat = public.pvp_winner_seat(COALESCE(winner_claim_a, winner_claim_b)),
            result_basis = 'single_report',
            turn_deadline_at = NULL,
            result_deadline_at = NULL,
            updated_at = pg_catalog.now()
        WHERE match_id = p_match_id;
    END IF;
END;
$$;

-- The turn a timed-out seat plays: Pass in each active slot, in the shape the client sends.
CREATE OR REPLACE FUNCTION public.pvp_rest_action(p_team integer, p_party jsonb)
RETURNS jsonb
LANGUAGE sql
IMMUTABLE
SET search_path = ''
AS $$
    SELECT jsonb_build_object('actions', jsonb_agg(jsonb_build_object(
        'actionType', 2,
        'moveIndex', 0,
        'swapTargetIndex', 0,
        'teamIndex', p_team,
        'targetTeamIndex', -1,
        'targetSlotIndex', -1
    )))
    FROM generate_series(1, GREATEST(1, LEAST(2, COALESCE(jsonb_array_length(p_party -> 'chainlings'), 1))));
$$;

CREATE OR REPLACE FUNCTION public.pvp_sweep_timeouts_service(p_match_id uuid)
RETURNS void
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
DECLARE
    v_match public.pvp_matches%ROWTYPE;
    v_submitted_a boolean;
    v_submitted_b boolean;
    v_miss_a integer;
    v_miss_b integer;
    v_limit integer;
BEGIN
    FOR v_match IN
        SELECT *
        FROM public.pvp_matches
        WHERE state IN ('locked', 'in_progress')
          AND (
            (p_match_id IS NOT NULL AND match_id = p_match_id)
            OR (
              p_match_id IS NULL
              AND (
                (turn_deadline_at IS NOT NULL AND turn_deadline_at <= pg_catalog.now())
                OR forensic_hash_a IS NOT NULL
                OR forensic_hash_b IS NOT NULL
              )
            )
          )
        FOR UPDATE
    LOOP
        IF v_match.forensic_hash_a IS NOT NULL OR v_match.forensic_hash_b IS NOT NULL THEN
            PERFORM public.pvp_apply_result_window(v_match.match_id);
            CONTINUE;
        END IF;

        IF v_match.turn_deadline_at IS NULL OR v_match.turn_deadline_at > pg_catalog.now() THEN
            CONTINUE;
        END IF;

        SELECT EXISTS (
            SELECT 1 FROM public.pvp_match_turns
            WHERE match_id = v_match.match_id
              AND turn_index = v_match.turn_index
              AND seat = 'a'
        ) INTO v_submitted_a;
        SELECT EXISTS (
            SELECT 1 FROM public.pvp_match_turns
            WHERE match_id = v_match.match_id
              AND turn_index = v_match.turn_index
              AND seat = 'b'
        ) INTO v_submitted_b;

        -- Timeouts in a row: a seat that played this turn starts over.
        v_miss_a := CASE WHEN v_submitted_a THEN 0 ELSE v_match.consecutive_misses_a + 1 END;
        v_miss_b := CASE WHEN v_submitted_b THEN 0 ELSE v_match.consecutive_misses_b + 1 END;
        v_limit := GREATEST(1, v_match.forfeit_miss_threshold);

        IF v_miss_a >= v_limit AND v_miss_b >= v_limit THEN
            UPDATE public.pvp_matches
            SET state = 'cancelled',
                winner_seat = NULL,
                consecutive_misses_a = v_miss_a,
                consecutive_misses_b = v_miss_b,
                turn_deadline_at = NULL,
                updated_at = pg_catalog.now()
            WHERE match_id = v_match.match_id;
        ELSIF v_miss_a >= v_limit THEN
            UPDATE public.pvp_matches
            SET state = 'forfeit_a',
                winner_seat = 'b',
                consecutive_misses_a = v_miss_a,
                consecutive_misses_b = v_miss_b,
                turn_deadline_at = NULL,
                updated_at = pg_catalog.now()
            WHERE match_id = v_match.match_id;
        ELSIF v_miss_b >= v_limit THEN
            UPDATE public.pvp_matches
            SET state = 'forfeit_b',
                winner_seat = 'a',
                consecutive_misses_a = v_miss_a,
                consecutive_misses_b = v_miss_b,
                turn_deadline_at = NULL,
                updated_at = pg_catalog.now()
            WHERE match_id = v_match.match_id;
        ELSE
            IF NOT v_submitted_a THEN
                INSERT INTO public.pvp_match_turns (match_id, turn_index, seat, action_json, committed, auto_rest)
                VALUES (v_match.match_id, v_match.turn_index, 'a', public.pvp_rest_action(0, v_match.party_a), false, true);
            END IF;
            IF NOT v_submitted_b THEN
                INSERT INTO public.pvp_match_turns (match_id, turn_index, seat, action_json, committed, auto_rest)
                VALUES (v_match.match_id, v_match.turn_index, 'b', public.pvp_rest_action(1, v_match.party_b), false, true);
            END IF;
            UPDATE public.pvp_match_turns
            SET committed = true
            WHERE match_id = v_match.match_id AND turn_index = v_match.turn_index;

            UPDATE public.pvp_matches
            SET turn_index = turn_index + 1,
                consecutive_misses_a = v_miss_a,
                consecutive_misses_b = v_miss_b,
                state = 'in_progress',
                turn_deadline_at = pg_catalog.now() + make_interval(secs => v_match.turn_limit_seconds),
                updated_at = pg_catalog.now()
            WHERE match_id = v_match.match_id;
        END IF;
    END LOOP;
END;
$$;

-- One seat reported an end while the other played on. The caller holds the match row lock.
CREATE OR REPLACE FUNCTION public.pvp_mark_result_contested(p_match_id uuid)
RETURNS void
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
BEGIN
    UPDATE public.pvp_matches
    SET state = 'disputed',
        winner_seat = NULL,
        result_basis = 'contested',
        turn_deadline_at = NULL,
        result_deadline_at = NULL,
        updated_at = pg_catalog.now()
    WHERE match_id = p_match_id
      AND state IN ('locked', 'in_progress');
END;
$$;

CREATE OR REPLACE FUNCTION public.pvp_submit_turn_service(
    p_match_id uuid,
    p_actor_id uuid,
    p_turn_index integer,
    p_action jsonb
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
DECLARE
    v_match public.pvp_matches%ROWTYPE;
    v_seat text;
    v_existing jsonb;
    v_both boolean;
BEGIN
    PERFORM public.pvp_sweep_timeouts_service(p_match_id);

    SELECT * INTO v_match
    FROM public.pvp_matches
    WHERE match_id = p_match_id
    FOR UPDATE;
    IF NOT FOUND THEN
        RETURN jsonb_build_object('success', false, 'error', 'match_not_found', 'phase', 'idle', 'paired', false);
    END IF;

    v_seat := CASE
        WHEN v_match.player_a = p_actor_id THEN 'a'
        WHEN v_match.player_b = p_actor_id THEN 'b'
        ELSE ''
    END;
    IF v_seat = '' THEN
        RETURN jsonb_build_object('success', false, 'error', 'not_participant', 'phase', 'idle', 'paired', false);
    END IF;

    IF v_match.state NOT IN ('locked', 'in_progress') THEN
        RETURN public.pvp_snapshot_service(p_actor_id) || jsonb_build_object('success', false, 'error', 'match_not_active');
    END IF;
    IF p_turn_index IS DISTINCT FROM v_match.turn_index THEN
        RETURN public.pvp_snapshot_service(p_actor_id) || jsonb_build_object('success', false, 'error', 'turn_mismatch');
    END IF;

    -- A reported result ends this seat's battle.
    IF (v_seat = 'a' AND v_match.forensic_hash_a IS NOT NULL)
       OR (v_seat = 'b' AND v_match.forensic_hash_b IS NOT NULL) THEN
        RETURN public.pvp_snapshot_service(p_actor_id) || jsonb_build_object('success', false, 'error', 'result_already_submitted');
    END IF;
    -- The opponent reported an end and this seat plays on, so the two sims disagree.
    IF (v_seat = 'a' AND v_match.forensic_hash_b IS NOT NULL)
       OR (v_seat = 'b' AND v_match.forensic_hash_a IS NOT NULL) THEN
        PERFORM public.pvp_mark_result_contested(p_match_id);
        RETURN public.pvp_snapshot_service(p_actor_id) || jsonb_build_object('success', false, 'error', 'result_contested');
    END IF;

    SELECT action_json INTO v_existing
    FROM public.pvp_match_turns
    WHERE match_id = p_match_id AND turn_index = p_turn_index AND seat = v_seat;
    IF FOUND THEN
        IF v_existing IS DISTINCT FROM p_action THEN
            RETURN public.pvp_snapshot_service(p_actor_id) || jsonb_build_object('success', false, 'error', 'turn_conflict');
        END IF;
    ELSE
        INSERT INTO public.pvp_match_turns (match_id, turn_index, seat, action_json, committed)
        VALUES (p_match_id, p_turn_index, v_seat, p_action, false);
    END IF;

    SELECT COUNT(*) = 2 INTO v_both
    FROM public.pvp_match_turns
    WHERE match_id = p_match_id AND turn_index = p_turn_index;

    IF v_both THEN
        UPDATE public.pvp_match_turns
        SET committed = true
        WHERE match_id = p_match_id AND turn_index = p_turn_index;
        UPDATE public.pvp_matches
        SET turn_index = turn_index + 1,
            consecutive_misses_a = 0,
            consecutive_misses_b = 0,
            state = 'in_progress',
            turn_deadline_at = pg_catalog.now() + make_interval(secs => turn_limit_seconds),
            updated_at = pg_catalog.now()
        WHERE match_id = p_match_id;
    END IF;

    RETURN public.pvp_snapshot_service(p_actor_id) || jsonb_build_object('success', true, 'error', '');
END;
$$;

CREATE OR REPLACE FUNCTION public.pvp_submit_result_service(
    p_match_id uuid,
    p_actor_id uuid,
    p_forensic_hash text,
    p_winner_team integer
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
DECLARE
    v_match public.pvp_matches%ROWTYPE;
    v_seat text;
    v_hash text := NULLIF(btrim(COALESCE(p_forensic_hash, '')), '');
    v_committed integer;
    v_own_pending boolean;
    v_other_pending boolean;
BEGIN
    IF v_hash IS NULL THEN
        RETURN jsonb_build_object('success', false, 'error', 'hash_required', 'phase', 'idle', 'paired', false);
    END IF;
    IF p_winner_team IS NULL OR p_winner_team NOT IN (-2, 0, 1) THEN
        RETURN jsonb_build_object('success', false, 'error', 'winner_illegal', 'phase', 'idle', 'paired', false);
    END IF;

    SELECT * INTO v_match
    FROM public.pvp_matches
    WHERE match_id = p_match_id
    FOR UPDATE;
    IF NOT FOUND THEN
        RETURN jsonb_build_object('success', false, 'error', 'match_not_found', 'phase', 'idle', 'paired', false);
    END IF;

    v_seat := CASE
        WHEN v_match.player_a = p_actor_id THEN 'a'
        WHEN v_match.player_b = p_actor_id THEN 'b'
        ELSE ''
    END;
    IF v_seat = '' THEN
        RETURN jsonb_build_object('success', false, 'error', 'not_participant', 'phase', 'idle', 'paired', false);
    END IF;

    IF v_match.state IN ('forfeit_a', 'forfeit_b', 'cancelled', 'completed', 'disputed') THEN
        RETURN public.pvp_snapshot_service(p_actor_id) || jsonb_build_object('success', true, 'error', '');
    END IF;
    IF v_match.state NOT IN ('locked', 'in_progress') THEN
        RETURN public.pvp_snapshot_service(p_actor_id) || jsonb_build_object('success', false, 'error', 'match_not_active');
    END IF;

    IF v_seat = 'a' THEN
        IF v_match.forensic_hash_a IS NOT NULL AND v_match.forensic_hash_a IS DISTINCT FROM v_hash THEN
            RETURN public.pvp_snapshot_service(p_actor_id) || jsonb_build_object('success', false, 'error', 'hash_conflict');
        END IF;
        IF v_match.winner_claim_a IS NOT NULL AND v_match.winner_claim_a IS DISTINCT FROM p_winner_team THEN
            RETURN public.pvp_snapshot_service(p_actor_id) || jsonb_build_object('success', false, 'error', 'hash_conflict');
        END IF;
    ELSE
        IF v_match.forensic_hash_b IS NOT NULL AND v_match.forensic_hash_b IS DISTINCT FROM v_hash THEN
            RETURN public.pvp_snapshot_service(p_actor_id) || jsonb_build_object('success', false, 'error', 'hash_conflict');
        END IF;
        IF v_match.winner_claim_b IS NOT NULL AND v_match.winner_claim_b IS DISTINCT FROM p_winner_team THEN
            RETURN public.pvp_snapshot_service(p_actor_id) || jsonb_build_object('success', false, 'error', 'hash_conflict');
        END IF;
    END IF;

    -- A battle ends on a committed turn: at least one, with none of this seat's turns in flight.
    v_committed := GREATEST(0, v_match.turn_index - 1);
    IF v_committed < 1 THEN
        RETURN public.pvp_snapshot_service(p_actor_id) || jsonb_build_object('success', false, 'error', 'result_too_early');
    END IF;

    SELECT
        COALESCE(bool_or(seat = v_seat), false),
        COALESCE(bool_or(seat <> v_seat), false)
    INTO v_own_pending, v_other_pending
    FROM public.pvp_match_turns
    WHERE match_id = p_match_id
      AND turn_index = v_match.turn_index
      AND committed = false;

    IF v_own_pending THEN
        RETURN public.pvp_snapshot_service(p_actor_id) || jsonb_build_object('success', false, 'error', 'turn_pending');
    END IF;

    IF v_seat = 'a' THEN
        UPDATE public.pvp_matches
        SET forensic_hash_a = v_hash,
            winner_claim_a = p_winner_team,
            result_turn_a = COALESCE(result_turn_a, v_committed),
            updated_at = pg_catalog.now()
        WHERE match_id = p_match_id;
    ELSE
        UPDATE public.pvp_matches
        SET forensic_hash_b = v_hash,
            winner_claim_b = p_winner_team,
            result_turn_b = COALESCE(result_turn_b, v_committed),
            updated_at = pg_catalog.now()
        WHERE match_id = p_match_id;
    END IF;

    -- The opponent already played the next turn, so its battle did not end here.
    IF v_other_pending THEN
        PERFORM public.pvp_mark_result_contested(p_match_id);
        RETURN public.pvp_snapshot_service(p_actor_id) || jsonb_build_object('success', false, 'error', 'result_contested');
    END IF;

    PERFORM public.pvp_apply_result_window(p_match_id);
    RETURN public.pvp_snapshot_service(p_actor_id) || jsonb_build_object('success', true, 'error', '');
END;
$$;

-- Hide the opponent's forensic hash while the match is open, so a client cannot echo it.
-- The full snapshot body moves to pvp_snapshot_core and callers keep using pvp_snapshot_service.
-- A later migration that changes the snapshot body must redefine pvp_snapshot_core, not this wrapper.
DO $rename$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_proc p
        JOIN pg_catalog.pg_namespace n ON n.oid = p.pronamespace
        WHERE n.nspname = 'public' AND p.proname = 'pvp_snapshot_core'
    ) THEN
        ALTER FUNCTION public.pvp_snapshot_service(uuid) RENAME TO pvp_snapshot_core;
    END IF;
END
$rename$;

CREATE OR REPLACE FUNCTION public.pvp_snapshot_service(p_profile_id uuid)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
DECLARE
    v_snapshot jsonb;
    v_seat text;
    v_match public.pvp_matches%ROWTYPE;
BEGIN
    v_snapshot := public.pvp_snapshot_core(p_profile_id);
    IF COALESCE(v_snapshot ->> 'match_id', '') <> '' THEN
        SELECT * INTO v_match
        FROM public.pvp_matches
        WHERE match_id = (v_snapshot ->> 'match_id')::uuid;
        IF FOUND THEN
            v_snapshot := v_snapshot || jsonb_build_object(
                'turn_seconds_remaining',
                CASE
                    WHEN v_match.state NOT IN ('locked', 'in_progress') OR v_match.turn_deadline_at IS NULL THEN -1
                    ELSE GREATEST(0, CEIL(EXTRACT(EPOCH FROM (v_match.turn_deadline_at - pg_catalog.now())))::integer)
                END,
                'timeouts_a', v_match.consecutive_misses_a,
                'timeouts_b', v_match.consecutive_misses_b,
                'timeout_limit', v_match.forfeit_miss_threshold
            );
        END IF;
    END IF;
    IF COALESCE(v_snapshot ->> 'state', '') NOT IN ('created', 'locked', 'in_progress') THEN
        RETURN v_snapshot;
    END IF;

    v_seat := COALESCE(v_snapshot ->> 'seat', '');
    IF v_seat = 'a' THEN
        RETURN v_snapshot || jsonb_build_object('forensic_hash_b', '');
    ELSIF v_seat = 'b' THEN
        RETURN v_snapshot || jsonb_build_object('forensic_hash_a', '');
    END IF;
    RETURN v_snapshot || jsonb_build_object('forensic_hash_a', '', 'forensic_hash_b', '');
END;
$$;

REVOKE ALL ON FUNCTION public.pvp_apply_result_window(uuid) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION public.pvp_rest_action(integer, jsonb) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION public.pvp_sweep_timeouts_service(uuid) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION public.pvp_mark_result_contested(uuid) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION public.pvp_submit_turn_service(uuid, uuid, integer, jsonb) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION public.pvp_submit_result_service(uuid, uuid, text, integer) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION public.pvp_snapshot_core(uuid) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION public.pvp_snapshot_service(uuid) FROM PUBLIC, anon, authenticated;

GRANT EXECUTE ON FUNCTION public.pvp_apply_result_window(uuid) TO service_role;
GRANT EXECUTE ON FUNCTION public.pvp_rest_action(integer, jsonb) TO service_role;
GRANT EXECUTE ON FUNCTION public.pvp_sweep_timeouts_service(uuid) TO service_role;
GRANT EXECUTE ON FUNCTION public.pvp_mark_result_contested(uuid) TO service_role;
GRANT EXECUTE ON FUNCTION public.pvp_submit_turn_service(uuid, uuid, integer, jsonb) TO service_role;
GRANT EXECUTE ON FUNCTION public.pvp_submit_result_service(uuid, uuid, text, integer) TO service_role;
GRANT EXECUTE ON FUNCTION public.pvp_snapshot_core(uuid) TO service_role;
GRANT EXECUTE ON FUNCTION public.pvp_snapshot_service(uuid) TO service_role;

-- Without the matchmaker cron, queue expiry and turn deadlines only advance on player requests.
DO $cron_check$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_catalog.pg_extension WHERE extname = 'pg_cron') THEN
        RAISE WARNING 'pg_cron is not installed: pvp_matchmaker sweeps only run on player requests';
    ELSIF NOT EXISTS (SELECT 1 FROM cron.job WHERE jobname = 'pvp_matchmaker') THEN
        RAISE WARNING 'pvp_matchmaker cron job is not scheduled: re-run the 20261008031233 cron block';
    END IF;
END
$cron_check$;
