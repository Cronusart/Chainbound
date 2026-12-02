-- Field item use: safe retries, a revive that matches the client, honest System Flush copy.
--
-- 1. Retrying a use with the same idempotency key now returns the first result (replayed=true) instead of a 409
--    idempotent_replay, and never consumes a second item, even after the last unit was used. The request is
--    recorded under the profile lock, before validation. Reusing a key for a different item or target raises
--    request_conflict. Keys used before this migration keep the legacy idempotent_replay answer.
-- 2. Revive restores half of max HP with banker's rounding, at least 1, at most max HP, matching the client's
--    FieldItemConfigSO.ResolveReviveHp (it was a flat 50, which could exceed max HP).
-- 3. No status persists outside battle, so System Flush is described as the 40 HP heal it is.

CREATE TABLE IF NOT EXISTS public.profile_item_use_requests (
    player_profile_id UUID NOT NULL REFERENCES public.player_profiles(player_profile_id) ON DELETE CASCADE,
    idempotency_key TEXT NOT NULL CHECK (length(idempotency_key) BETWEEN 1 AND 200),
    item_id TEXT NOT NULL,
    target_chainling_id UUID,
    result JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (player_profile_id, idempotency_key)
);

ALTER TABLE public.profile_item_use_requests ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.profile_item_use_requests FROM PUBLIC, anon, authenticated;
GRANT ALL ON public.profile_item_use_requests TO service_role;

UPDATE public.chainbound_item_catalog
SET description = 'Restores 40 HP to one Chainling.',
    updated_at = now()
WHERE item_id = 'system_flush';

CREATE OR REPLACE FUNCTION public.profile_use_field_item_tx(
    p_profile_id UUID,
    p_item_id TEXT,
    p_target_chainling_id UUID DEFAULT NULL,
    p_idempotency_key TEXT DEFAULT NULL
)
RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_catalog public.chainbound_item_catalog%ROWTYPE;
    v_stack public.chainbound_profile_item_stacks%ROWTYPE;
    v_chainling public.chainlings%ROWTYPE;
    v_request public.profile_item_use_requests%ROWTYPE;
    v_key TEXT := NULLIF(TRIM(COALESCE(p_idempotency_key, '')), '');
    v_heal INT := 0;
    v_max_hp INT;
    v_current INT;
    v_next INT;
    v_patches JSONB := '[]'::jsonb;
    v_party RECORD;
    v_any_healed BOOLEAN := false;
    v_favor_points INT := 0;
    v_favor_battles INT := 0;
    v_event_chainling UUID;
    v_result JSONB;
BEGIN
    PERFORM public.equipment_lock_profile(p_profile_id);

    -- A retry of a request this profile already made replays its result. Checked before validation so a retry
    -- after the last unit was used still succeeds.
    IF v_key IS NOT NULL THEN
        SELECT * INTO v_request
        FROM public.profile_item_use_requests
        WHERE player_profile_id = p_profile_id
          AND idempotency_key = v_key;

        IF FOUND THEN
            IF v_request.item_id <> TRIM(p_item_id)
               OR v_request.target_chainling_id IS DISTINCT FROM p_target_chainling_id THEN
                RAISE EXCEPTION 'request_conflict';
            END IF;
            RETURN v_request.result || jsonb_build_object('replayed', true);
        END IF;
    END IF;

    SELECT * INTO v_catalog
    FROM public.chainbound_item_catalog
    WHERE item_id = TRIM(p_item_id)
      AND enabled = true;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'unknown_item';
    END IF;

    IF v_catalog.category NOT IN ('field', 'favor') THEN
        RAISE EXCEPTION 'item_not_field_or_favor';
    END IF;

    SELECT * INTO v_stack
    FROM public.chainbound_profile_item_stacks
    WHERE player_profile_id = p_profile_id
      AND item_id = TRIM(p_item_id)
    FOR UPDATE;

    IF NOT FOUND OR COALESCE(v_stack.quantity, 0) <= 0 THEN
        RAISE EXCEPTION 'item_not_in_inventory';
    END IF;

    -- Heal amounts mirrored from PlayerItemCatalogSeed.
    v_heal := CASE TRIM(p_item_id)
        WHEN 'chainling_patch' THEN 30
        WHEN 'chainling_update' THEN 70
        WHEN 'chainling_reformat' THEN 9999
        WHEN 'system_flush' THEN 40
        WHEN 'party_patch' THEN 15
        ELSE 0
    END;

    IF v_heal > 0 AND p_item_id <> 'chainling_reformat' THEN
        v_heal := round(v_heal * (100 + coalesce((public.equipment_active_effects(p_profile_id)->>'field_healing')::int,0)) / 100.0)::int;
    END IF;
    v_favor_points := CASE TRIM(p_item_id)
        WHEN 'favor_boost_s' THEN 100
        WHEN 'favor_boost_m' THEN 100
        WHEN 'favor_boost_l' THEN 110
        ELSE 0
    END;
    v_favor_battles := CASE TRIM(p_item_id)
        WHEN 'favor_boost_s' THEN 3
        WHEN 'favor_boost_m' THEN 6
        WHEN 'favor_boost_l' THEN 10
        ELSE 0
    END;

    v_event_chainling := p_target_chainling_id;
    IF v_event_chainling IS NULL THEN
        SELECT c.id INTO v_event_chainling
        FROM public.chainlings c
        WHERE c.player_profile_id = p_profile_id
        ORDER BY COALESCE(c.is_party_member, false) DESC, COALESCE(c.party_slot, 999), c.id
        LIMIT 1;
    END IF;

    IF v_key IS NOT NULL AND v_event_chainling IS NOT NULL THEN
        INSERT INTO public.chainling_stat_events (
            idempotency_key,
            player_profile_id,
            chainling_id,
            event_type,
            metric_key,
            delta_json
        )
        VALUES (
            v_key,
            p_profile_id,
            v_event_chainling,
            'field_item_use',
            TRIM(p_item_id),
            jsonb_build_object('item_id', TRIM(p_item_id))
        )
        ON CONFLICT (idempotency_key) DO NOTHING;

        -- Only a key used before profile_item_use_requests existed can land here.
        IF NOT FOUND THEN
            RETURN jsonb_build_object('applied', false, 'error', 'idempotent_replay');
        END IF;
    END IF;

    IF v_catalog.effect_family IN ('heal_single', 'status_clear') THEN
        IF p_target_chainling_id IS NULL THEN
            RAISE EXCEPTION 'target_required';
        END IF;

        SELECT * INTO v_chainling
        FROM public.chainlings
        WHERE id = p_target_chainling_id
          AND player_profile_id = p_profile_id
        FOR UPDATE;

        IF NOT FOUND THEN
            RAISE EXCEPTION 'target_not_in_roster';
        END IF;

        v_current := COALESCE(v_chainling.current_hp, 999999);
        IF COALESCE(v_chainling.current_hp, 1) <= 0 THEN
            RAISE EXCEPTION 'target_fainted_use_revive';
        END IF;
        IF v_chainling.current_hp IS NULL THEN
            RAISE EXCEPTION 'already_full_hp';
        END IF;
        v_max_hp := public.equipment_field_max_hp(v_chainling.species_id,v_chainling.ivs,v_chainling.rebirth_count,v_chainling.rebirth_iv_bonuses);
        IF v_max_hp IS NULL THEN RAISE EXCEPTION 'species_vitals_unavailable'; END IF;
        v_next := least(v_max_hp,v_current + v_heal);
        IF v_next <= v_current THEN
            RAISE EXCEPTION 'already_full_hp';
        END IF;

        UPDATE public.chainlings
        SET current_hp = v_next,
            hp_synced_at = now()
        WHERE id = v_chainling.id;

        v_patches := jsonb_build_array(jsonb_build_object(
            'chainling_id', v_chainling.id,
            'current_hp', v_next,
            'healed_amount', v_next - v_current
        ));

    ELSIF v_catalog.effect_family = 'revive' THEN
        IF p_target_chainling_id IS NULL THEN
            RAISE EXCEPTION 'target_required';
        END IF;

        SELECT * INTO v_chainling
        FROM public.chainlings
        WHERE id = p_target_chainling_id
          AND player_profile_id = p_profile_id
        FOR UPDATE;

        IF NOT FOUND THEN
            RAISE EXCEPTION 'target_not_in_roster';
        END IF;

        IF COALESCE(v_chainling.current_hp, 1) > 0 THEN
            RAISE EXCEPTION 'target_not_fainted';
        END IF;

        v_max_hp := public.equipment_field_max_hp(v_chainling.species_id,v_chainling.ivs,v_chainling.rebirth_count,v_chainling.rebirth_iv_bonuses);
        IF v_max_hp IS NULL THEN RAISE EXCEPTION 'species_vitals_unavailable'; END IF;
        -- Half of max HP, rounded half to even like the client's Mathf.RoundToInt, within [1, max].
        v_next := v_max_hp / 2;
        IF v_max_hp % 2 = 1 AND v_next % 2 = 1 THEN
            v_next := v_next + 1;
        END IF;
        v_next := LEAST(v_max_hp, GREATEST(1, v_next));

        UPDATE public.chainlings
        SET current_hp = v_next,
            hp_synced_at = now()
        WHERE id = v_chainling.id;

        v_patches := jsonb_build_array(jsonb_build_object(
            'chainling_id', v_chainling.id,
            'current_hp', v_next,
            'healed_amount', v_next
        ));

    ELSIF v_catalog.effect_family = 'heal_party' THEN
        FOR v_party IN
            SELECT c.*
            FROM public.chainlings c
            WHERE c.player_profile_id = p_profile_id
              AND COALESCE(c.is_party_member, false) = true
            FOR UPDATE OF c
        LOOP
            IF v_party.current_hp IS NULL OR v_party.current_hp <= 0 THEN
                CONTINUE;
            END IF;
            v_max_hp := public.equipment_field_max_hp(v_party.species_id,v_party.ivs,v_party.rebirth_count,v_party.rebirth_iv_bonuses);
            IF v_max_hp IS NULL THEN RAISE EXCEPTION 'species_vitals_unavailable'; END IF;
            v_next := least(v_max_hp,v_party.current_hp+v_heal);
            IF v_next <= v_party.current_hp THEN CONTINUE; END IF;
            UPDATE public.chainlings
            SET current_hp = v_next,
                hp_synced_at = now()
            WHERE id = v_party.id;
            v_patches := v_patches || jsonb_build_array(jsonb_build_object(
                'chainling_id', v_party.id,
                'current_hp', v_next,
                'healed_amount', v_next - v_party.current_hp
            ));
            v_any_healed := true;
        END LOOP;

        IF NOT v_any_healed THEN
            RAISE EXCEPTION 'party_already_full_hp';
        END IF;

    ELSIF v_catalog.effect_family = 'favor_boost' THEN
        NULL;
    ELSIF v_catalog.effect_family = 'movement_speed_boost' THEN
        NULL;
    ELSE
        RAISE EXCEPTION 'unsupported_field_effect';
    END IF;

    UPDATE public.chainbound_profile_item_stacks
    SET quantity = quantity - 1,
        updated_at = now()
    WHERE id = v_stack.id;

    DELETE FROM public.chainbound_profile_item_stacks
    WHERE id = v_stack.id
      AND quantity <= 0;

    v_result := jsonb_build_object(
        'applied', true,
        'item_id', TRIM(p_item_id),
        'effect_family', v_catalog.effect_family,
        'hp_patches', v_patches,
        'favor_points', v_favor_points,
        'favor_duration_battles', v_favor_battles,
        'remaining_quantity', GREATEST(0, v_stack.quantity - 1)
    );

    IF v_key IS NOT NULL THEN
        INSERT INTO public.profile_item_use_requests (
            player_profile_id, idempotency_key, item_id, target_chainling_id, result
        )
        VALUES (p_profile_id, v_key, TRIM(p_item_id), p_target_chainling_id, v_result);
    END IF;

    RETURN v_result;
END;
$$;

REVOKE ALL ON FUNCTION public.profile_use_field_item_tx(UUID, TEXT, UUID, TEXT) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.profile_use_field_item_tx(UUID, TEXT, UUID, TEXT) TO service_role;
