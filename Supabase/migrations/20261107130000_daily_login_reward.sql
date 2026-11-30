CREATE TABLE public.daily_login_settings (
    singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
    enabled boolean NOT NULL DEFAULT true,
    quest_id text NOT NULL DEFAULT 'coffee_and_beer',
    unlock_flag_key text NOT NULL DEFAULT 'world.coffee.toby_delivery_accepted',
    ram_amount integer NOT NULL DEFAULT 10 CHECK (ram_amount > 0),
    item_id text NOT NULL DEFAULT 'signal_orb' REFERENCES public.chainbound_item_catalog(item_id),
    item_quantity integer NOT NULL DEFAULT 1 CHECK (item_quantity > 0)
);
INSERT INTO public.daily_login_settings DEFAULT VALUES;

CREATE TABLE public.profile_daily_login (
    player_profile_id uuid PRIMARY KEY REFERENCES public.player_profiles ON DELETE CASCADE,
    last_claim_utc_day date NOT NULL,
    current_streak integer NOT NULL,
    longest_streak integer NOT NULL,
    total_claims bigint NOT NULL
);
CREATE TABLE public.profile_daily_login_claims (
    player_profile_id uuid NOT NULL REFERENCES public.player_profiles ON DELETE CASCADE,
    utc_day date NOT NULL,
    claimed_at timestamptz NOT NULL DEFAULT now(),
    streak_after integer NOT NULL,
    ram_amount integer NOT NULL,
    item_id text NOT NULL,
    item_quantity integer NOT NULL,
    operation_id uuid NOT NULL,
    PRIMARY KEY (player_profile_id, utc_day)
);

ALTER TABLE public.daily_login_settings ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.profile_daily_login ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.profile_daily_login_claims ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.daily_login_settings, public.profile_daily_login, public.profile_daily_login_claims FROM PUBLIC, anon, authenticated;
GRANT ALL ON public.daily_login_settings, public.profile_daily_login, public.profile_daily_login_claims TO service_role;

CREATE FUNCTION public.profile_get_daily_login_status_tx(p_profile_id uuid)
RETURNS jsonb LANGUAGE sql STABLE SECURITY DEFINER SET search_path = '' AS $$
    SELECT coalesce((
        SELECT jsonb_build_object(
            'ok', true, 'enabled', s.enabled, 'unlocked', gate.unlocked,
            'can_claim', s.enabled AND gate.unlocked AND c.utc_day IS NULL,
            'utc_day', day.utc_day, 'server_now', now(),
            'next_claim_at', CASE WHEN c.utc_day IS NOT NULL THEN (day.utc_day + 1)::timestamp AT TIME ZONE 'UTC' END,
            'current_streak', coalesce(h.current_streak, 0),
            'ram_balance', p.ram_balance, 'ram_balance_version', p.ram_balance_version,
            'ram_amount', s.ram_amount, 'item_id', s.item_id, 'item_quantity', s.item_quantity)
        FROM public.player_profiles p CROSS JOIN public.daily_login_settings s
        CROSS JOIN LATERAL (SELECT (now() AT TIME ZONE 'UTC')::date AS utc_day) day
        CROSS JOIN LATERAL (SELECT coalesce(p.progression_state -> s.unlock_flag_key = 'true'::jsonb, false)
            OR EXISTS (SELECT FROM public.profile_quest_states q WHERE q.player_profile_id = p.player_profile_id
                AND q.quest_id = s.quest_id AND q.lifecycle = 'completed') AS unlocked) gate
        LEFT JOIN public.profile_daily_login_claims c ON c.player_profile_id = p.player_profile_id AND c.utc_day = day.utc_day
        LEFT JOIN public.profile_daily_login h ON h.player_profile_id = p.player_profile_id
        WHERE p.player_profile_id = p_profile_id AND s.singleton
    ), jsonb_build_object('ok', false, 'error', 'profile_or_settings_missing'));
$$;

CREATE FUNCTION public.profile_claim_daily_login_tx(p_profile_id uuid)
RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path = '' AS $$
DECLARE
    cfg public.daily_login_settings%ROWTYPE;
    receipt public.profile_daily_login_claims%ROWTYPE;
    status jsonb;
    day_key date := (now() AT TIME ZONE 'UTC')::date;
    op_id uuid := md5(p_profile_id::text || ':daily-login:' || day_key)::uuid;
    delta jsonb;
    stack_limit integer;
    held integer;
    streak integer;
    cluster_name text;
    balance bigint;
    version bigint;
BEGIN
    SELECT ram_balance, ram_balance_version INTO STRICT balance, version FROM public.player_profiles
        WHERE player_profile_id = p_profile_id FOR UPDATE;
    SELECT * INTO STRICT cfg FROM public.daily_login_settings WHERE singleton FOR SHARE;
    status := public.profile_get_daily_login_status_tx(p_profile_id);
    IF NOT cfg.enabled THEN RETURN jsonb_build_object('ok', false, 'error', 'disabled'); END IF;
    IF NOT (status->>'unlocked')::boolean THEN RETURN jsonb_build_object('ok', false, 'error', 'not_unlocked'); END IF;
    SELECT * INTO receipt FROM public.profile_daily_login_claims WHERE player_profile_id = p_profile_id AND utc_day = day_key;
    IF FOUND THEN
        RETURN status || jsonb_build_object('already_claimed', true, 'ram_balance', balance, 'ram_balance_version', version,
            'ram_amount', receipt.ram_amount, 'item_id', receipt.item_id, 'item_quantity', receipt.item_quantity);
    END IF;

    SELECT max_stack INTO STRICT stack_limit FROM public.chainbound_item_catalog WHERE item_id = cfg.item_id AND enabled FOR SHARE;
    SELECT quantity INTO held FROM public.chainbound_profile_item_stacks WHERE player_profile_id = p_profile_id AND item_id = cfg.item_id FOR UPDATE;
    IF coalesce(held, 0) + cfg.item_quantity > stack_limit THEN
        RETURN jsonb_build_object('ok', false, 'error', 'stack_full');
    END IF;
    SELECT cluster INTO STRICT cluster_name FROM public.battle_reward_settings WHERE singleton AND cluster IN ('devnet','mainnet-beta');
    SELECT current_streak + 1 INTO streak FROM public.profile_daily_login WHERE player_profile_id = p_profile_id AND last_claim_utc_day = day_key - 1;
    streak := coalesce(streak, 1);
    INSERT INTO public.profile_daily_login_claims(player_profile_id, utc_day, streak_after, ram_amount, item_id, item_quantity, operation_id)
        VALUES(p_profile_id, day_key, streak, cfg.ram_amount, cfg.item_id, cfg.item_quantity, op_id);
    delta := public.profile_apply_profile_item_delta_tx(p_profile_id, 'daily-login:' || day_key,
        jsonb_build_array(jsonb_build_object('item_id', cfg.item_id, 'quantity', cfg.item_quantity)), '[]'::jsonb);
    IF (delta->>'ok')::boolean IS NOT TRUE OR (delta->>'already_applied')::boolean IS TRUE THEN
        RAISE EXCEPTION 'daily_login_item_grant_failed';
    END IF;
    INSERT INTO public.ram_ledger_operations(operation_id, player_profile_id, wallet_address, cluster, operation_kind, direction, amount, state, metadata_json, settled_at)
        VALUES(op_id, p_profile_id, NULL, cluster_name, 'daily_login', 'credit', cfg.ram_amount, 'settled',
            jsonb_build_object('utc_day', day_key, 'idempotency_key', 'daily-login:' || day_key, 'reward', 'daily_login', 'streak_after', streak), now());
    UPDATE public.player_profiles SET ram_balance = ram_balance + cfg.ram_amount
        WHERE player_profile_id = p_profile_id AND ram_balance + cfg.ram_amount <= 4294967295
        RETURNING ram_balance, ram_balance_version INTO STRICT balance, version;
    INSERT INTO public.profile_daily_login VALUES (p_profile_id, day_key, streak, streak, 1)
        ON CONFLICT (player_profile_id) DO UPDATE SET last_claim_utc_day = day_key, current_streak = streak,
            longest_streak = greatest(profile_daily_login.longest_streak, streak), total_claims = profile_daily_login.total_claims + 1;
    RETURN public.profile_get_daily_login_status_tx(p_profile_id) || jsonb_build_object('already_claimed', false,
        'ram_balance', balance, 'ram_balance_version', version);
END;
$$;
REVOKE ALL ON FUNCTION public.profile_claim_daily_login_tx(uuid), public.profile_get_daily_login_status_tx(uuid) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.profile_claim_daily_login_tx(uuid), public.profile_get_daily_login_status_tx(uuid) TO service_role;
