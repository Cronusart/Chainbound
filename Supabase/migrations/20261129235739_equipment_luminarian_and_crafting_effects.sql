-- Equipment ownership and equipping are available throughout the story.
-- Only the trusted Luminarian quest resolution can unlock crafting.
ALTER TABLE public.equipment_workbench ADD COLUMN luminarian_repaired_at timestamptz;

CREATE FUNCTION public.equipment_complete_luminarian_repair(p_profile_id uuid)
RETURNS timestamptz LANGUAGE plpgsql SET search_path='' AS $$
DECLARE
    repaired_at timestamptz;
BEGIN
    PERFORM public.equipment_lock_profile(p_profile_id);
    SELECT luminarian_repaired_at INTO repaired_at
    FROM public.equipment_workbench WHERE player_profile_id=p_profile_id;
    IF repaired_at IS NOT NULL THEN RETURN repaired_at; END IF;

    IF NOT EXISTS (
        SELECT 1 FROM public.authoritative_pve_battles
        WHERE player_profile_id=p_profile_id AND encounter_id='sewer_clog_final'
          AND battle_kind='boss' AND status='completed'
          AND coalesce(terminal_outcome,state_json->>'defeatLootOutcome')='victory'
    ) THEN RAISE EXCEPTION 'luminarian_requires_sewer_clear'; END IF;

    INSERT INTO public.equipment_workbench(player_profile_id,luminarian_repaired_at)
    VALUES(p_profile_id,clock_timestamp())
    ON CONFLICT (player_profile_id) DO UPDATE
        SET luminarian_repaired_at=excluded.luminarian_repaired_at
    RETURNING luminarian_repaired_at INTO repaired_at;
    RETURN repaired_at;
END $$;

-- Craftsmanship can roll strength twice and keep the higher result. The effect
-- choice, costs, and range stay fixed. Only currently equipped eligible gear counts.
CREATE FUNCTION public.equipment_roll_strength(p_profile_id uuid,p_effect_id text)
RETURNS int LANGUAGE plpgsql VOLATILE SET search_path='' AS $$
DECLARE
    effect public.equipment_effects;
    strength int;
    second_roll_chance int;
BEGIN
    SELECT * INTO STRICT effect FROM public.equipment_effects WHERE effect_id=p_effect_id;
    strength := effect.min_strength + floor(random() * (effect.max_strength - effect.min_strength + 1))::int;
    second_roll_chance := coalesce((public.equipment_active_effects(p_profile_id)->>'craftsmanship')::int,0);
    IF second_roll_chance > 0 AND random()*100 < second_roll_chance THEN
        strength := greatest(strength,
            effect.min_strength + floor(random() * (effect.max_strength - effect.min_strength + 1))::int);
    END IF;
    RETURN strength;
END $$;

REVOKE ALL ON FUNCTION public.equipment_complete_luminarian_repair(uuid),
    public.equipment_roll_strength(uuid,text) FROM PUBLIC,anon,authenticated;
GRANT EXECUTE ON FUNCTION public.equipment_complete_luminarian_repair(uuid),
    public.equipment_roll_strength(uuid,text) TO service_role;

INSERT INTO public.equipment_effects(effect_id,min_strength,max_strength,cap)
VALUES ('craftsmanship',8,16,25);
UPDATE public.equipment_definitions SET effect_b='craftsmanship'
WHERE definition_id IN ('salvage_foremans_helm','salvage_mesh_bib');

-- The Lucky Crayon turn-in introduces Favor with a fixed value below crafted rolls.
INSERT INTO public.equipment_quest_rewards(reward_id,definition_id,effect_id,strength)
VALUES ('fisher_ape_lucky_crayon','tidebound_headband','favor',1);

-- Previously completed hand-ins count too. The mutation must contain the
-- actual quest exchange, so a legacy no-op receipt cannot award gear.
INSERT INTO public.equipment_instances(player_profile_id,source_quest_id,definition_id,slot,effect_id,strength)
SELECT m.player_profile_id,r.reward_id,r.definition_id,d.slot,r.effect_id,r.strength
FROM public.chainbound_profile_item_mutations m
JOIN public.equipment_quest_rewards r ON m.idempotency_key='quest-reward:' || r.reward_id
JOIN public.equipment_definitions d ON d.definition_id=r.definition_id
WHERE r.reward_id='fisher_ape_lucky_crayon'
  AND m.consumes='[{"item_id":"lucky_crayon","quantity":1}]'::jsonb
  AND m.grants='[{"item_id":"signal_orb","quantity":1}]'::jsonb
ON CONFLICT (player_profile_id,source_quest_id) DO NOTHING;

CREATE OR REPLACE FUNCTION public.equipment_state(p_profile_id uuid) RETURNS jsonb
LANGUAGE sql STABLE SET search_path='' AS $$
    SELECT jsonb_build_object('success',true,'player_profile_id',p_profile_id,
        'pending_edits',public.equipment_pending_edits(p_profile_id),'recipes',
        (SELECT coalesce(jsonb_agg(to_jsonb(d) ORDER BY d.slot,d.definition_id),'[]') FROM public.equipment_definitions d),
        'items', (SELECT coalesce(jsonb_agg((to_jsonb(i)-'player_profile_id'-'asset_wallet_address' ||
                     jsonb_build_object('equipped',i.equipped AND i.eligible)) ORDER BY i.instance_id),'[]')
                  FROM public.equipment_profile_items i WHERE i.player_profile_id=p_profile_id),
        'materials',(SELECT coalesce(jsonb_agg(to_jsonb(m)-'player_profile_id' ORDER BY affinity,grade),'[]')
                     FROM public.equipment_materials m WHERE player_profile_id=p_profile_id AND quantity>0),
        'picks',coalesce(w.picks,0),'pinned_recipe_id',w.pinned_recipe_id,
        'workbench_unlocked',w.luminarian_repaired_at IS NOT NULL,'body_locked_until',w.body_locked_until,
        'ram_balance',p.ram_balance,'ram_balance_version',p.ram_balance_version,'daily_capacity',public.equipment_daily_capacity(p_profile_id),
        'daily_earned',coalesce((SELECT earned FROM public.ram_daily_earnings WHERE player_profile_id=p_profile_id
                             AND utc_day=(now() AT TIME ZONE 'UTC')::date),0),
        'effects',e.totals,'active_effects',(SELECT coalesce(jsonb_agg(
            jsonb_build_object('effect_id',key,'strength',value::int)),'[]') FROM jsonb_each_text(e.totals)))
    FROM public.player_profiles p LEFT JOIN public.equipment_workbench w USING(player_profile_id)
    CROSS JOIN LATERAL (SELECT public.equipment_active_effects(p.player_profile_id) AS totals) e
    WHERE p.player_profile_id=p_profile_id
$$;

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
    ELSE
        RAISE EXCEPTION 'unknown_equipment_action';
    END IF;
    INSERT INTO public.equipment_requests VALUES(p_profile_id,p_request_id,p_command,output);
    RETURN public.equipment_state(p_profile_id) || jsonb_build_object('result',output);
END $$;

create or replace function public.equipment_prepare_chain(p_profile uuid, p_operation uuid, p_instance uuid, p_wallet text,
    p_cluster text, p_slot int, p_pool text, p_remove boolean) returns jsonb
language plpgsql security definer set search_path='' as $$
declare
    i public.equipment_instances; d public.equipment_definitions; o public.equipment_chain_operations;
    e public.equipment_effects; next_mods jsonb; strength int; ingredient record; reserved_ram bigint;
begin
    perform public.equipment_lock_profile(p_profile);
    if not public.equipment_wallet_active(p_profile,p_wallet) then raise exception 'active_bound_wallet_required'; end if;
    select * into strict i from public.equipment_instances where player_profile_id=p_profile and instance_id=p_instance for update;
    if i.asset_address is not null and i.asset_wallet_address is distinct from p_wallet then raise exception 'equipment_wallet_mismatch'; end if;
    select * into strict d from public.equipment_definitions where definition_id=i.definition_id;
    select * into o from public.equipment_chain_operations where operation_id=p_operation;
    if found then
        if (o.player_profile_id,o.instance_id,o.wallet,o.cluster,o.slot,o.pool,o.removing) is distinct from
           (p_profile,p_instance,p_wallet,p_cluster,p_slot,p_pool,p_remove) then raise exception 'equipment_request_conflict'; end if;
    else
        -- A pre-existing operation can still reconcile after this gate is deployed.
        if not exists (select 1 from public.equipment_workbench
            where player_profile_id=p_profile and luminarian_repaired_at is not null)
            then raise exception 'workbench_locked'; end if;
        if p_slot not in (1,2) or p_slot is null or p_pool is null or p_remove is null or p_cluster <> 'devnet'
            then raise exception 'invalid_equipment_edit'; end if;
        if i.locked_until>now() then raise exception 'equipment_slot_committed'; end if;
        if i.equipped then raise exception 'unequip_before_modifying'; end if;
        if exists (select 1 from public.equipment_chain_operations where instance_id=p_instance and not confirmed)
            then raise exception 'equipment_craft_pending'; end if;
        if p_remove then
            if i.asset_address is null or not exists (select 1 from jsonb_array_elements(i.modifiers) m
                where (m->>'modifier_slot')::int=p_slot) then raise exception 'equipment_slot_empty'; end if;
            select coalesce(jsonb_agg(m),'[]') into next_mods from jsonb_array_elements(i.modifiers) m
                where (m->>'modifier_slot')::int<>p_slot;
            update public.equipment_workbench set picks=picks-1 where player_profile_id=p_profile and picks>0;
            if not found then raise exception 'unstitching_pick_required'; end if;
            select coalesce(sum(r.amount),0) into reserved_ram from public.ram_ledger_reservations r
                join public.ram_ledger_operations op on op.id=r.operation_id where op.player_profile_id=p_profile
                and r.state='active' and r.expires_at>now();
            update public.player_profiles set ram_balance=ram_balance-15
                where player_profile_id=p_profile and ram_balance-reserved_ram>=15;
            if not found then raise exception 'insufficient_ram'; end if;
            insert into public.ram_ledger_operations(operation_id,player_profile_id,wallet_address,cluster,operation_kind,
                direction,amount,state,metadata_json,settled_at) values(p_operation,p_profile,p_wallet,p_cluster,
                'equipment_modifier_clear','debit',15,'settled',jsonb_build_object('instance',p_instance,'slot',p_slot),now());
        else
            if (p_slot=2 and i.asset_address is null) or exists(select 1 from jsonb_array_elements(i.modifiers) m
                where (m->>'modifier_slot')::int=p_slot) then raise exception 'equipment_slot_unavailable'; end if;
            select fx.* into e from public.equipment_effects fx join public.equipment_pools p using(effect_id)
            where p.pool=p_pool and fx.effect_id<>i.effect_id and not exists
                (select 1 from jsonb_array_elements(i.modifiers) m where m->>'effect_id'=fx.effect_id)
            order by random() limit 1;
            if not found then raise exception 'equipment_pool_empty'; end if;
            strength:=public.equipment_roll_strength(p_profile,e.effect_id);
            next_mods:=i.modifiers||jsonb_build_array(jsonb_build_object('modifier_slot',p_slot,'effect_id',e.effect_id,'strength',strength));
            for ingredient in select * from (values ('refined',case when p_slot=1 then 4 else 8 end),
                ('pristine',p_slot),('resonant',case when p_slot=2 then 1 else 0 end)) as bill(grade,qty) where qty>0
            loop
                update public.equipment_materials set quantity=quantity-ingredient.qty where player_profile_id=p_profile and
                    affinity=d.primary_affinity and grade=ingredient.grade and quantity>=ingredient.qty;
                if not found then raise exception 'insufficient_materials'; end if;
            end loop;
        end if;
        insert into public.equipment_chain_operations(operation_id,player_profile_id,instance_id,wallet,cluster,slot,pool,
            removing,revision,next_modifiers) values(p_operation,p_profile,p_instance,p_wallet,p_cluster,p_slot,p_pool,
            p_remove,i.revision+1,next_mods) returning * into o;
    end if;
    return jsonb_build_object('operation',to_jsonb(o),'definition',i.definition_id,'name',d.display_name,
        'innate',i.effect_id,'strength',i.strength,'previousAsset',i.asset_address);
end $$;

CREATE OR REPLACE FUNCTION public.equipment_on_terminal() RETURNS trigger LANGUAGE plpgsql SET search_path='' AS $$
DECLARE
    target record;
    grade_row record;
    family text;
    drops jsonb := '[]';
    kills int := 0;
    pick_count int;
    find_bonus int := coalesce((NEW.wearable_effects->>'material_find')::int,0);
    outcome text := coalesce(NEW.terminal_outcome,NEW.state_json->>'defeatLootOutcome');
BEGIN
    IF NEW.battle_kind <> 'wild' OR NEW.status <> 'completed' OR outcome IS NULL OR outcome NOT IN ('victory','capture')
        OR NEW.wearable_effects IS NULL THEN RETURN NEW; END IF;
    -- Base materials belong to every playing profile, including wallet-free profiles.
    -- The independent RAM ledger rollout and its daily cap only govern currency.
    IF EXISTS(SELECT 1 FROM public.equipment_battle_drops WHERE battle_id=NEW.battle_id) THEN RETURN NEW; END IF;
    -- Targets and their identities are supplied by BattleService. The row
    -- lock on this battle serializes terminal updates and replay.
    FOR target IN SELECT DISTINCT ON (t->>'targetId') t FROM jsonb_array_elements(NEW.state_json->'targets') t
        WHERE nullif(t->>'targetId','') IS NOT NULL AND (t->>'isRemoved')::boolean
        AND NOT coalesce((t->>'excludedFromDefeatLoot')::boolean,false)
        AND (t#>>'{captureContext,currentHp}')::int=0 ORDER BY t->>'targetId'
    LOOP
        kills := kills+1;
        SELECT affinity INTO family FROM public.equipment_species_materials WHERE species_id=target.t#>>'{captureContext,speciesId}';
        IF NOT FOUND THEN CONTINUE; END IF;
        FOR grade_row IN SELECT * FROM public.equipment_grades ORDER BY grade LOOP
            IF random()*1000000 < grade_row.chance_bps*(100+find_bonus) THEN
                INSERT INTO public.equipment_materials VALUES(NEW.player_profile_id,family,grade_row.grade,1)
                ON CONFLICT(player_profile_id,affinity,grade) DO UPDATE SET quantity=public.equipment_materials.quantity+1;
                drops := drops || jsonb_build_array(jsonb_build_object('target_id',target.t->>'targetId',
                    'species_id',target.t#>>'{captureContext,speciesId}','affinity',family,'grade',grade_row.grade,'quantity',1));
            END IF;
        END LOOP;
    END LOOP;
    pick_count := CASE WHEN outcome='victory' AND kills>0 AND random()<0.02 THEN 1 ELSE 0 END;
    IF pick_count>0 THEN
        INSERT INTO public.equipment_workbench(player_profile_id,picks) VALUES(NEW.player_profile_id,pick_count)
        ON CONFLICT(player_profile_id) DO UPDATE SET picks=public.equipment_workbench.picks+excluded.picks;
    END IF;
    INSERT INTO public.equipment_battle_drops(battle_id,player_profile_id,receipt)
    VALUES(NEW.battle_id,NEW.player_profile_id,jsonb_build_object('materials',drops,'picks',pick_count,'eligible_defeats',kills));
    RETURN NEW;
END $$;
