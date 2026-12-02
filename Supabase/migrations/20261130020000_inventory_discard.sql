-- Permanent drops from the Player Menu inventory, enforced by the server.
--
-- Bag items and moves: profile_discard_inventory_tx (edge function profile_discard_inventory).
-- Materials and wearables: equipment_command actions discard_material and discard (edge function profile_equipment),
-- so they share the workbench's request ids and pending-command recovery.
--
-- Every drop takes the profile lock, is idempotent by request id (a retry replays the first result; a different
-- command under the same id is request_conflict), is refused during a battle, and writes an audit row with a snapshot
-- of what was dropped. Protected, whatever the client sends: quest items, Core/NFT-backed items, equipped or locked
-- items, Stamped/exported/bound moves, moves in a loadout or in escrow, quest-reward wearables, and anything with a
-- pending on-chain operation.

ALTER TABLE public.chainbound_item_catalog
    ADD COLUMN IF NOT EXISTS discardable BOOLEAN NOT NULL DEFAULT true;

UPDATE public.chainbound_item_catalog
SET discardable = false,
    updated_at = now()
WHERE category = 'quest'
   OR ownership_kind <> 'profile_stack';

-- The Big Brain Book: Momo's gift. Owning it unlocks the Player Menu tab; it can never be dropped.
INSERT INTO public.chainbound_item_catalog (
    item_id, display_name, description, category, effect_family, ownership_kind,
    max_stack, usable_in_menu, usable_in_battle, bindery_only, use_ram_cost, discardable
) VALUES (
    'big_brain_book',
    'Big Brain Book',
    'Momo''s well-thumbed field guide. Opens the Big Brain Book in your menu.',
    'quest', 'none', 'profile_stack',
    1, false, false, false, 0, false
)
ON CONFLICT (item_id) DO NOTHING;

-- Claim-once gift for Momo's sequence. Off until that sequence ships.
INSERT INTO public.chainbound_world_pickup_spawns (spawn_id, item_id, quantity, enabled, notes)
VALUES (
    'world.gift.academy_interior.momo_big_brain_book',
    'big_brain_book',
    1,
    false,
    'Momo gives the Big Brain Book. Enable with the Momo gift sequence.'
)
ON CONFLICT (spawn_id) DO NOTHING;

CREATE TABLE IF NOT EXISTS public.profile_inventory_discards (
    discard_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    player_profile_id UUID NOT NULL REFERENCES public.player_profiles(player_profile_id) ON DELETE CASCADE,
    request_id UUID NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('bag_item', 'move', 'material', 'wearable')),
    ref TEXT NOT NULL,
    quantity INT NOT NULL CHECK (quantity > 0),
    snapshot JSONB NOT NULL DEFAULT '{}'::jsonb,
    discarded_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_profile_inventory_discards_profile
    ON public.profile_inventory_discards (player_profile_id, discarded_at DESC);

CREATE TABLE IF NOT EXISTS public.profile_inventory_discard_requests (
    player_profile_id UUID NOT NULL REFERENCES public.player_profiles(player_profile_id) ON DELETE CASCADE,
    request_id UUID NOT NULL,
    command JSONB NOT NULL,
    result JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (player_profile_id, request_id)
);

ALTER TABLE public.profile_inventory_discards ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.profile_inventory_discard_requests ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.profile_inventory_discards FROM PUBLIC, anon, authenticated;
REVOKE ALL ON public.profile_inventory_discard_requests FROM PUBLIC, anon, authenticated;
GRANT ALL ON public.profile_inventory_discards TO service_role;
GRANT ALL ON public.profile_inventory_discard_requests TO service_role;

CREATE OR REPLACE FUNCTION public.profile_discard_inventory_tx(
    p_profile_id UUID,
    p_request_id UUID,
    p_command JSONB
)
RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
DECLARE
    v_kind TEXT := p_command->>'kind';
    v_receipt public.profile_inventory_discard_requests%ROWTYPE;
    v_catalog public.chainbound_item_catalog%ROWTYPE;
    v_stack public.chainbound_profile_item_stacks%ROWTYPE;
    v_move public.move_items%ROWTYPE;
    v_item TEXT;
    v_quantity INT;
    v_result JSONB;
BEGIN
    IF p_profile_id IS NULL OR p_request_id IS NULL THEN
        RAISE EXCEPTION 'request_id_required';
    END IF;

    PERFORM public.equipment_lock_profile(p_profile_id);

    SELECT * INTO v_receipt
    FROM public.profile_inventory_discard_requests
    WHERE player_profile_id = p_profile_id
      AND request_id = p_request_id;

    IF FOUND THEN
        IF v_receipt.command IS DISTINCT FROM p_command THEN
            RAISE EXCEPTION 'request_conflict';
        END IF;
        RETURN v_receipt.result || jsonb_build_object('replayed', true);
    END IF;

    IF EXISTS (
        SELECT 1
        FROM public.authoritative_pve_battles
        WHERE player_profile_id = p_profile_id
          AND status IN ('active', 'capturing', 'service_interrupted')
    ) THEN
        RAISE EXCEPTION 'inventory_locked_during_battle';
    END IF;

    IF v_kind = 'bag_item' THEN
        v_item := TRIM(COALESCE(p_command->>'item_id', ''));
        IF COALESCE(p_command->>'quantity', '') !~ '^[1-9][0-9]{0,5}$' THEN
            RAISE EXCEPTION 'invalid_quantity';
        END IF;
        v_quantity := (p_command->>'quantity')::INT;

        SELECT * INTO v_catalog
        FROM public.chainbound_item_catalog
        WHERE item_id = v_item;

        IF NOT FOUND THEN
            RAISE EXCEPTION 'unknown_item';
        END IF;

        IF NOT v_catalog.discardable
           OR v_catalog.category = 'quest'
           OR v_catalog.ownership_kind <> 'profile_stack' THEN
            RAISE EXCEPTION 'item_not_discardable';
        END IF;

        SELECT * INTO v_stack
        FROM public.chainbound_profile_item_stacks
        WHERE player_profile_id = p_profile_id
          AND item_id = v_item
        FOR UPDATE;

        IF NOT FOUND OR v_stack.quantity <= 0 THEN
            RAISE EXCEPTION 'item_not_in_inventory';
        END IF;

        IF v_quantity > v_stack.quantity THEN
            RAISE EXCEPTION 'invalid_quantity';
        END IF;

        -- Equipped utility gear keeps its last unit.
        IF v_quantity >= v_stack.quantity AND EXISTS (
            SELECT 1
            FROM public.profile_capture_equipment
            WHERE player_profile_id = p_profile_id
              AND item_id = v_item
        ) THEN
            RAISE EXCEPTION 'item_equipped';
        END IF;

        UPDATE public.chainbound_profile_item_stacks
        SET quantity = quantity - v_quantity,
            updated_at = now()
        WHERE id = v_stack.id;

        DELETE FROM public.chainbound_profile_item_stacks
        WHERE id = v_stack.id
          AND quantity <= 0;

        INSERT INTO public.profile_inventory_discards (player_profile_id, request_id, kind, ref, quantity, snapshot)
        VALUES (
            p_profile_id, p_request_id, 'bag_item', v_item, v_quantity,
            jsonb_build_object('category', v_catalog.category, 'quantity_before', v_stack.quantity)
        );

        v_result := jsonb_build_object(
            'applied', true,
            'kind', 'bag_item',
            'item_id', v_item,
            'quantity', v_quantity,
            'remaining_quantity', v_stack.quantity - v_quantity
        );

    ELSIF v_kind = 'move' THEN
        IF COALESCE(p_command->>'move_item_id', '') !~* '^[0-9a-f]{8}-([0-9a-f]{4}-){3}[0-9a-f]{12}$' THEN
            RAISE EXCEPTION 'move_not_owned';
        END IF;

        -- The row lock also blocks a concurrent loadout insert (its FK check waits on this row).
        SELECT * INTO v_move
        FROM public.move_items
        WHERE id = (p_command->>'move_item_id')::UUID
          AND player_profile_id = p_profile_id
        FOR UPDATE;

        IF NOT FOUND THEN
            RAISE EXCEPTION 'move_not_owned';
        END IF;

        -- loadouts.move_item_id cascades on delete, so an equipped move would be silently unequipped.
        IF EXISTS (SELECT 1 FROM public.loadouts WHERE move_item_id = v_move.id) THEN
            RAISE EXCEPTION 'move_equipped';
        END IF;

        -- move_items.locked means PvP escrow.
        IF v_move.locked THEN
            RAISE EXCEPTION 'move_locked';
        END IF;

        IF v_move.tier <> 'ordinal'::public.move_tier
           OR v_move.exported_asset_id IS NOT NULL
           OR v_move.stamp_operation_id IS NOT NULL THEN
            RAISE EXCEPTION 'move_on_chain';
        END IF;

        IF v_move.bind_operation_id IS NOT NULL OR v_move.bind_sealed_at IS NOT NULL THEN
            RAISE EXCEPTION 'move_bound';
        END IF;

        -- A stamp in flight (prepared, submitted, chain_confirmed or das_pending) still needs this Known move.
        IF v_move.ownership_known_id IS NOT NULL AND EXISTS (
            SELECT 1
            FROM public.ownership_stamp_operations
            WHERE known_id = v_move.ownership_known_id
              AND status NOT IN ('confirmed', 'failed')
        ) THEN
            RAISE EXCEPTION 'move_stamp_pending';
        END IF;

        INSERT INTO public.profile_inventory_discards (player_profile_id, request_id, kind, ref, quantity, snapshot)
        VALUES (p_profile_id, p_request_id, 'move', v_move.id::TEXT, 1, to_jsonb(v_move));

        -- A consumed Known row leaves the ownership inventory and can never be stamped.
        IF v_move.ownership_known_id IS NOT NULL THEN
            UPDATE public.ownership_known_moves
            SET consumed_at = COALESCE(consumed_at, now())
            WHERE known_id = v_move.ownership_known_id;
        END IF;

        DELETE FROM public.move_items
        WHERE id = v_move.id;

        v_result := jsonb_build_object(
            'applied', true,
            'kind', 'move',
            'move_item_id', v_move.id,
            'move_id', v_move.move_id
        );

    ELSE
        RAISE EXCEPTION 'unknown_discard_kind';
    END IF;

    INSERT INTO public.profile_inventory_discard_requests (player_profile_id, request_id, command, result)
    VALUES (p_profile_id, p_request_id, p_command, v_result);

    RETURN v_result;
END;
$$;

REVOKE ALL ON FUNCTION public.profile_discard_inventory_tx(UUID, UUID, JSONB) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.profile_discard_inventory_tx(UUID, UUID, JSONB) TO service_role;

-- equipment_command: the 20261129235739 body unchanged, plus discard and discard_material.
CREATE OR REPLACE FUNCTION public.equipment_command(p_profile_id uuid,p_request_id uuid,p_command jsonb)
RETURNS jsonb LANGUAGE plpgsql SET search_path='' AS $$
DECLARE
    op text := p_command->>'action';
    selected text := p_command->>'slot';
    w public.equipment_workbench%rowtype;
    d public.equipment_definitions%rowtype;
    i public.equipment_instances%rowtype;
    bill record;
    receipt public.equipment_requests%rowtype;
    effect text;
    power integer;
    amount integer;
    output jsonb := '{}';
BEGIN
    IF op='state' THEN RETURN public.equipment_state(p_profile_id); END IF;
    IF p_request_id IS NULL THEN RAISE EXCEPTION 'request_id_required'; END IF;
    PERFORM public.equipment_lock_profile(p_profile_id);
    SELECT * INTO receipt FROM public.equipment_requests WHERE player_profile_id=p_profile_id AND request_id=p_request_id;
    IF FOUND THEN
        IF receipt.command IS DISTINCT FROM p_command THEN RAISE EXCEPTION 'request_conflict'; END IF;
        RETURN public.equipment_state(p_profile_id) || jsonb_build_object('result',receipt.result);
    END IF;
    INSERT INTO public.equipment_workbench(player_profile_id) VALUES(p_profile_id) ON CONFLICT DO NOTHING;
    SELECT * INTO STRICT w FROM public.equipment_workbench WHERE player_profile_id=p_profile_id;
    IF op='claim_tutorial' THEN
        RAISE EXCEPTION 'fieldwork_commission_retired';
    ELSIF op='craft' THEN
        IF w.luminarian_repaired_at IS NULL THEN RAISE EXCEPTION 'workbench_locked'; END IF;
        SELECT * INTO d FROM public.equipment_definitions WHERE definition_id=p_command->>'definition_id';
        IF NOT FOUND THEN RAISE EXCEPTION 'unknown_recipe'; END IF;
        FOR bill IN SELECT * FROM jsonb_to_recordset(d.cost) AS b(affinity text,grade text,quantity int) LOOP
            UPDATE public.equipment_materials AS m SET quantity=m.quantity-bill.quantity
            WHERE m.player_profile_id=p_profile_id AND m.affinity=bill.affinity AND m.grade=bill.grade AND m.quantity>=bill.quantity;
            IF NOT FOUND THEN RAISE EXCEPTION 'insufficient_materials'; END IF;
        END LOOP;
        effect := CASE WHEN random() < 0.65 THEN d.effect_a ELSE d.effect_b END;
        power := public.equipment_roll_strength(p_profile_id,effect);
        INSERT INTO public.equipment_instances(player_profile_id,definition_id,slot,effect_id,strength)
        VALUES(p_profile_id,d.definition_id,d.slot,effect,power) RETURNING * INTO i;
        output := jsonb_build_object('instance_id',i.instance_id,'effect_id',effect,'strength',power);
    ELSIF op='pin_recipe' THEN
        IF w.luminarian_repaired_at IS NULL THEN RAISE EXCEPTION 'workbench_locked'; END IF;
        IF nullif(p_command->>'definition_id','') IS NOT NULL AND NOT EXISTS
           (SELECT 1 FROM public.equipment_definitions WHERE definition_id=p_command->>'definition_id')
        THEN RAISE EXCEPTION 'unknown_recipe'; END IF;
        UPDATE public.equipment_workbench SET pinned_recipe_id=nullif(p_command->>'definition_id','')
        WHERE player_profile_id=p_profile_id;
        output := jsonb_build_object('pinned_recipe_id',nullif(p_command->>'definition_id',''));
    ELSIF op IN ('equip','unequip') THEN
        IF EXISTS (SELECT 1 FROM public.authoritative_pve_battles WHERE player_profile_id=p_profile_id AND status IN ('active','capturing','service_interrupted'))
        THEN RAISE EXCEPTION 'equipment_locked_during_battle'; END IF;
        IF op='equip' THEN
            SELECT * INTO i FROM public.equipment_instances WHERE instance_id=(p_command->>'instance_id')::uuid AND player_profile_id=p_profile_id;
            IF NOT FOUND THEN RAISE EXCEPTION 'item_not_owned'; END IF;
            IF i.asset_address IS NOT NULL AND NOT public.equipment_wallet_active(p_profile_id,i.asset_wallet_address)
            THEN RAISE EXCEPTION 'active_bound_wallet_required'; END IF;
            selected:=i.slot;
        END IF;
        IF selected IS NULL OR selected NOT IN ('head','body') THEN RAISE EXCEPTION 'invalid_slot'; END IF;
        IF op='unequip' AND p_command ? 'instance_id' AND NOT EXISTS (
            SELECT 1 FROM public.equipment_instances WHERE player_profile_id=p_profile_id AND slot=selected
            AND equipped AND instance_id=(p_command->>'instance_id')::uuid)
        THEN RAISE EXCEPTION 'equipped_item_changed'; END IF;
        IF selected='body' AND w.body_locked_until > clock_timestamp() THEN RAISE EXCEPTION 'body_slot_locked'; END IF;
        IF i.locked_until > clock_timestamp() THEN RAISE EXCEPTION 'item_locked'; END IF;
        IF op='equip' AND i.effect_id='daily_ram_capacity' THEN
            IF NOT coalesce((p_command->>'confirm_lock')::boolean,false) THEN RAISE EXCEPTION 'lock_confirmation_required'; END IF;
            w.body_locked_until := clock_timestamp()+interval '24 hours';
            UPDATE public.equipment_workbench SET body_locked_until=w.body_locked_until WHERE player_profile_id=p_profile_id;
            UPDATE public.equipment_instances SET locked_until=w.body_locked_until WHERE instance_id=i.instance_id;
        END IF;
        UPDATE public.equipment_instances SET equipped=false WHERE player_profile_id=p_profile_id AND slot=selected AND equipped;
        DELETE FROM public.profile_capture_equipment WHERE player_profile_id=p_profile_id AND slot=selected;
        IF op='equip' THEN UPDATE public.equipment_instances SET equipped=true WHERE instance_id=i.instance_id; END IF;
        output := jsonb_build_object('slot',selected,'instance_id',i.instance_id);
    ELSIF op='discard' THEN
        IF EXISTS (SELECT 1 FROM public.authoritative_pve_battles WHERE player_profile_id=p_profile_id AND status IN ('active','capturing','service_interrupted'))
        THEN RAISE EXCEPTION 'equipment_locked_during_battle'; END IF;
        IF coalesce(p_command->>'instance_id','') !~* '^[0-9a-f]{8}-([0-9a-f]{4}-){3}[0-9a-f]{12}$' THEN RAISE EXCEPTION 'item_not_owned'; END IF;
        SELECT * INTO i FROM public.equipment_instances
        WHERE instance_id=(p_command->>'instance_id')::uuid AND player_profile_id=p_profile_id FOR UPDATE;
        IF NOT FOUND THEN RAISE EXCEPTION 'item_not_owned'; END IF;
        IF i.equipped THEN RAISE EXCEPTION 'item_equipped'; END IF;
        IF i.asset_address IS NOT NULL THEN RAISE EXCEPTION 'item_on_chain'; END IF;
        IF i.locked_until > clock_timestamp() THEN RAISE EXCEPTION 'item_locked'; END IF;
        IF i.source_quest_id IS NOT NULL THEN RAISE EXCEPTION 'item_not_discardable'; END IF;
        IF EXISTS (SELECT 1 FROM public.equipment_chain_operations WHERE instance_id=i.instance_id AND NOT confirmed)
        THEN RAISE EXCEPTION 'equipment_craft_pending'; END IF;
        INSERT INTO public.profile_inventory_discards(player_profile_id,request_id,kind,ref,quantity,snapshot)
        VALUES(p_profile_id,p_request_id,'wearable',i.instance_id::text,1,to_jsonb(i));
        DELETE FROM public.equipment_instances WHERE instance_id=i.instance_id;
        output := jsonb_build_object('instance_id',i.instance_id,'definition_id',i.definition_id);
    ELSIF op='discard_material' THEN
        IF EXISTS (SELECT 1 FROM public.authoritative_pve_battles WHERE player_profile_id=p_profile_id AND status IN ('active','capturing','service_interrupted'))
        THEN RAISE EXCEPTION 'equipment_locked_during_battle'; END IF;
        IF coalesce(p_command->>'quantity','') !~ '^[1-9][0-9]{0,5}$' THEN RAISE EXCEPTION 'invalid_quantity'; END IF;
        amount := (p_command->>'quantity')::int;
        UPDATE public.equipment_materials AS m SET quantity=m.quantity-amount
        WHERE m.player_profile_id=p_profile_id AND m.affinity=p_command->>'affinity' AND m.grade=p_command->>'grade'
          AND m.quantity>=amount;
        IF NOT FOUND THEN RAISE EXCEPTION 'insufficient_materials'; END IF;
        INSERT INTO public.profile_inventory_discards(player_profile_id,request_id,kind,ref,quantity,snapshot)
        VALUES(p_profile_id,p_request_id,'material',(p_command->>'affinity')||':'||(p_command->>'grade'),amount,
            jsonb_build_object('affinity',p_command->>'affinity','grade',p_command->>'grade'));
        output := jsonb_build_object('affinity',p_command->>'affinity','grade',p_command->>'grade','quantity',amount);
    ELSE
        RAISE EXCEPTION 'unknown_equipment_action';
    END IF;
    INSERT INTO public.equipment_requests VALUES(p_profile_id,p_request_id,p_command,output);
    RETURN public.equipment_state(p_profile_id) || jsonb_build_object('result',output);
END $$;
