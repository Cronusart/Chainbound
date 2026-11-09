-- Server passive equip cap: read passives from one catalog helper instead of an inline list.
--
-- 20261013234258_unified_move_inventory enforced "max 2 passives per Chainling" in
-- profile_set_loadout_atomic against a literal list copied twice into the body. That list
-- drifted from Docs/Specs/Combat/Data/Moves.csv (Category = Passive, 30 rows): it missed
-- deep_sustain, kindling, low_ap_burst and uplink, so a Chainling could equip more than 2
-- passives through them, and it still counted extraction_hit, which is now DamagingRanged.
--
-- public.moves_catalog cannot serve as the source: it predates these migrations, has no
-- category column, and its PAS tags are as stale as the old list. The passive set now lives
-- in public.combat_is_passive_move. Regenerate it from Moves.csv (Category = Passive, which
-- matches the PAS tag 1:1) whenever a move enters or leaves the Passive category.
--
-- Existing loadouts that are already over the cap are left as they are.

CREATE OR REPLACE FUNCTION public.combat_is_passive_move(p_move_id TEXT)
RETURNS BOOLEAN
LANGUAGE sql
IMMUTABLE
PARALLEL SAFE
SET search_path = ''
AS $$
    SELECT LOWER(BTRIM(COALESCE(p_move_id, ''))) = ANY (ARRAY[
        'automated_pressure', 'conductive_counter', 'deep_sustain', 'defensive_reflex',
        'desperation_surge', 'double_or_nothing', 'emergency_recovery', 'fee_collector',
        'firewall_passive', 'gecko_guard', 'immutable_ledger', 'kindling',
        'low_ap_burst', 'low_ap_surge', 'meme_momentum', 'on_crit_bonus',
        'on_hit_momentum', 'parallel_passive', 'patience_passive', 'precision_focus',
        'reactive_ping', 'shattered_armor', 'spite_counter', 'stake_refund',
        'status_resistance', 'streamlined_flow', 'sustain_regen', 'turn_start_ap_gain',
        'unstable_code', 'uplink'
    ]);
$$;

REVOKE ALL ON FUNCTION public.combat_is_passive_move(TEXT)
    FROM PUBLIC, anon, authenticated;

CREATE OR REPLACE FUNCTION public.profile_set_loadout_atomic(
    p_profile_id UUID,
    p_chainling_id UUID,
    p_slot INTEGER,
    p_move_item_id UUID DEFAULT NULL
) RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
DECLARE
    v_rebirth_count INTEGER;
    v_max_slots INTEGER;
    v_equipped_count INTEGER;
    v_current_move_item_id UUID;
    v_target_slot_move_item_id UUID;
    v_move public.move_items%ROWTYPE;
    v_assigned_chainling_id UUID;
    v_target_move_id TEXT;
    v_passive_count INTEGER;
BEGIN
    IF p_chainling_id IS NULL OR p_slot IS NULL OR p_slot < 0 OR p_slot >= 16 THEN
        RETURN jsonb_build_object('success', FALSE, 'error', 'invalid_loadout_slot');
    END IF;

    PERFORM pg_advisory_xact_lock(hashtext(p_chainling_id::TEXT));
    SELECT rebirth_count INTO v_rebirth_count
      FROM public.chainlings
     WHERE id = p_chainling_id AND player_profile_id = p_profile_id
     FOR UPDATE;
    IF NOT FOUND THEN
        RETURN jsonb_build_object('success', FALSE, 'error', 'chainling_not_found_or_not_owned');
    END IF;
    v_max_slots := LEAST(9, GREATEST(4, 4 + LEAST(5, GREATEST(0, COALESCE(v_rebirth_count, 0)))));
    IF p_slot >= v_max_slots THEN
        RETURN jsonb_build_object('success', FALSE, 'error', 'slot_exceeds_chainling_capacity', 'max_slots', v_max_slots);
    END IF;

    SELECT move_item_id INTO v_current_move_item_id
      FROM public.loadouts
     WHERE chainling_id = p_chainling_id AND slot = p_slot
     FOR UPDATE;

    IF p_move_item_id IS NULL THEN
        IF v_current_move_item_id IS NULL THEN
            RETURN jsonb_build_object('success', TRUE, 'chainling_id', p_chainling_id, 'slot', p_slot, 'move_item_id', '');
        END IF;
        SELECT COUNT(*)::INTEGER INTO v_equipped_count
          FROM public.loadouts
         WHERE chainling_id = p_chainling_id AND move_item_id IS NOT NULL;
        IF v_equipped_count <= 1 THEN
            RETURN jsonb_build_object('success', FALSE, 'error', 'last_move_required');
        END IF;
        SELECT * INTO v_move FROM public.move_items WHERE id = v_current_move_item_id FOR UPDATE;
        IF v_move.bind_sealed_at IS NOT NULL THEN
            RETURN jsonb_build_object('success', FALSE, 'error', 'bind_sealed');
        END IF;
        IF COALESCE(v_move.locked, FALSE) THEN
            RETURN jsonb_build_object('success', FALSE, 'error', 'move_escrowed');
        END IF;
        DELETE FROM public.loadouts WHERE chainling_id = p_chainling_id AND slot = p_slot;
        RETURN jsonb_build_object('success', TRUE, 'chainling_id', p_chainling_id, 'slot', p_slot, 'move_item_id', '');
    END IF;

    SELECT * INTO v_move
      FROM public.move_items
     WHERE id = p_move_item_id AND player_profile_id = p_profile_id
     FOR UPDATE;
    IF NOT FOUND THEN
        RETURN jsonb_build_object('success', FALSE, 'error', 'move_item_not_found');
    END IF;
    IF v_move.bind_sealed_at IS NOT NULL THEN
        RETURN jsonb_build_object('success', FALSE, 'error', 'bind_sealed');
    END IF;
    IF COALESCE(v_move.locked, FALSE) THEN
        RETURN jsonb_build_object('success', FALSE, 'error', 'move_escrowed');
    END IF;

    IF v_current_move_item_id IS NOT NULL AND v_current_move_item_id <> p_move_item_id THEN
        RETURN jsonb_build_object('success', FALSE, 'error', 'target_slot_occupied');
    END IF;
    IF v_current_move_item_id = p_move_item_id THEN
        RETURN jsonb_build_object('success', TRUE, 'chainling_id', p_chainling_id, 'slot', p_slot, 'move_item_id', p_move_item_id);
    END IF;

    SELECT chainling_id INTO v_assigned_chainling_id
      FROM public.loadouts
     WHERE move_item_id = p_move_item_id
     LIMIT 1
     FOR UPDATE;
    IF FOUND THEN
        IF v_assigned_chainling_id <> p_chainling_id THEN
            RETURN jsonb_build_object('success', FALSE, 'error', 'move_equipped_elsewhere');
        END IF;
        RETURN jsonb_build_object('success', FALSE, 'error', 'move_already_equipped');
    END IF;

    v_target_move_id := LOWER(BTRIM(COALESCE(v_move.move_id, '')));
    IF EXISTS (
        SELECT 1
          FROM public.loadouts l
          JOIN public.move_items equipped ON equipped.id = l.move_item_id
         WHERE l.chainling_id = p_chainling_id
           AND LOWER(BTRIM(COALESCE(equipped.move_id, ''))) = v_target_move_id
    ) THEN
        RETURN jsonb_build_object('success', FALSE, 'error', 'duplicate_move_id');
    END IF;

    -- Max 2 passives per Chainling at every rebirth level (MoveLoadoutSlotRules.MaxPassiveMoves).
    IF public.combat_is_passive_move(v_target_move_id) THEN
        SELECT COUNT(*)::INTEGER INTO v_passive_count
          FROM public.loadouts l
          JOIN public.move_items equipped ON equipped.id = l.move_item_id
         WHERE l.chainling_id = p_chainling_id
           AND public.combat_is_passive_move(equipped.move_id);
        IF v_passive_count >= 2 THEN
            RETURN jsonb_build_object('success', FALSE, 'error', 'passive_cap_exceeded', 'max_passives', 2);
        END IF;
    END IF;

    INSERT INTO public.loadouts (chainling_id, slot, move_item_id)
    VALUES (p_chainling_id, p_slot, p_move_item_id);
    RETURN jsonb_build_object('success', TRUE, 'chainling_id', p_chainling_id, 'slot', p_slot, 'move_item_id', p_move_item_id);
END;
$$;

REVOKE ALL ON FUNCTION public.profile_set_loadout_atomic(UUID, UUID, INTEGER, UUID)
    FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.profile_set_loadout_atomic(UUID, UUID, INTEGER, UUID)
    TO service_role;
