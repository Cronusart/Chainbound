-- Version 1 player equipment. Only the profile-resolving Edge function or the
-- battle authority can call these service functions. Material quantities are
-- profile-owned and all inventory writers acquire the same profile row lock.
CREATE TABLE public.equipment_effects (
    effect_id text PRIMARY KEY, min_strength integer NOT NULL,
    max_strength integer NOT NULL, cap integer NOT NULL,
    CHECK (0 < min_strength AND min_strength <= max_strength AND max_strength <= cap)
);
CREATE TABLE public.equipment_definitions (
    definition_id text PRIMARY KEY, display_name text NOT NULL, slot text NOT NULL CHECK (slot IN ('head','body')),
    rarity text NOT NULL, primary_affinity text NOT NULL, secondary_affinity text NOT NULL,
    effect_a text NOT NULL REFERENCES public.equipment_effects, effect_b text NOT NULL REFERENCES public.equipment_effects,
    cost jsonb NOT NULL CHECK (jsonb_typeof(cost) = 'array' AND jsonb_array_length(cost) > 0),
    UNIQUE (definition_id, slot)
);
CREATE TABLE public.equipment_pools (
    pool text NOT NULL, effect_id text NOT NULL REFERENCES public.equipment_effects, PRIMARY KEY(pool,effect_id)
);
CREATE TABLE public.equipment_species_materials (species_id text PRIMARY KEY, affinity text NOT NULL);
CREATE TABLE public.equipment_grades (
    grade text PRIMARY KEY, chance_bps int NOT NULL CHECK(chance_bps BETWEEN 1 AND 10000)
);
CREATE TABLE public.equipment_quest_rewards (
    reward_id text PRIMARY KEY, definition_id text NOT NULL REFERENCES public.equipment_definitions,
    effect_id text NOT NULL REFERENCES public.equipment_effects, strength integer NOT NULL CHECK(strength>0)
);
CREATE TABLE public.equipment_materials (
    player_profile_id uuid NOT NULL REFERENCES public.player_profiles ON DELETE CASCADE,
    affinity text NOT NULL, grade text NOT NULL REFERENCES public.equipment_grades, quantity int NOT NULL CHECK(quantity >= 0),
    PRIMARY KEY(player_profile_id,affinity,grade)
);
CREATE TABLE public.equipment_instances (
    instance_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    player_profile_id uuid NOT NULL REFERENCES public.player_profiles ON DELETE CASCADE,
    definition_id text NOT NULL, slot text NOT NULL,
    effect_id text NOT NULL REFERENCES public.equipment_effects, strength integer NOT NULL CHECK(strength > 0),
    equipped boolean NOT NULL DEFAULT false, modifiers jsonb NOT NULL DEFAULT '[]'
        CHECK(jsonb_typeof(modifiers) = 'array' AND jsonb_array_length(modifiers) <= 2),
    source_quest_id text REFERENCES public.equipment_quest_rewards, UNIQUE(player_profile_id,source_quest_id),
    asset_address text UNIQUE, asset_wallet_address text, revision int NOT NULL DEFAULT 0, locked_until timestamptz,
    CHECK ((asset_address IS NULL) = (asset_wallet_address IS NULL)),
    FOREIGN KEY(definition_id,slot) REFERENCES public.equipment_definitions(definition_id,slot)
);
CREATE INDEX equipment_instance_owner ON public.equipment_instances(player_profile_id);
CREATE UNIQUE INDEX equipment_one_per_slot ON public.equipment_instances(player_profile_id,slot) WHERE equipped;
CREATE TABLE public.equipment_workbench (
    player_profile_id uuid PRIMARY KEY REFERENCES public.player_profiles ON DELETE CASCADE,
    tutorial_ready boolean NOT NULL DEFAULT false, tutorial_claimed boolean NOT NULL DEFAULT false,
    picks int NOT NULL DEFAULT 0 CHECK(picks >= 0), body_locked_until timestamptz,
    pinned_recipe_id text REFERENCES public.equipment_definitions
);
CREATE TABLE public.equipment_requests (
    player_profile_id uuid NOT NULL REFERENCES public.player_profiles ON DELETE CASCADE,
    request_id uuid NOT NULL, command jsonb NOT NULL, result jsonb NOT NULL, PRIMARY KEY(player_profile_id,request_id)
);
CREATE TABLE public.equipment_battle_drops (
    battle_id uuid PRIMARY KEY REFERENCES public.authoritative_pve_battles ON DELETE CASCADE,
    player_profile_id uuid NOT NULL REFERENCES public.player_profiles ON DELETE CASCADE,
    receipt jsonb NOT NULL
);
CREATE INDEX equipment_drop_history ON public.equipment_battle_drops(player_profile_id);
ALTER TABLE public.authoritative_pve_battles ADD COLUMN wearable_effects jsonb;

DO $$
DECLARE relation regclass;
BEGIN
    FOREACH relation IN ARRAY ARRAY[
        'public.equipment_effects'::regclass, 'public.equipment_definitions'::regclass,
        'public.equipment_pools'::regclass, 'public.equipment_species_materials'::regclass,
        'public.equipment_grades'::regclass, 'public.equipment_materials'::regclass,
        'public.equipment_instances'::regclass, 'public.equipment_workbench'::regclass,
        'public.equipment_requests'::regclass, 'public.equipment_battle_drops'::regclass, 'public.equipment_quest_rewards'::regclass]
    LOOP
        EXECUTE format('ALTER TABLE %s ENABLE ROW LEVEL SECURITY', relation);
        EXECUTE format('REVOKE ALL ON %s FROM PUBLIC,anon,authenticated', relation);
        EXECUTE format('GRANT SELECT,INSERT,UPDATE,DELETE ON %s TO service_role', relation);
    END LOOP;
END $$;

CREATE FUNCTION public.equipment_lock_profile(p_profile_id uuid) RETURNS void
LANGUAGE plpgsql SET search_path = '' AS $$
BEGIN
    PERFORM 1 FROM public.player_profiles WHERE player_profile_id=p_profile_id FOR UPDATE;
    IF NOT FOUND THEN RAISE EXCEPTION 'profile_not_found'; END IF;
END $$;

CREATE FUNCTION public.equipment_quest_receipt(p_profile_id uuid,p_reward_id text) RETURNS jsonb
LANGUAGE sql STABLE SET search_path='' AS $$
    SELECT coalesce((SELECT jsonb_build_object('instance_id',instance_id,'effect_id',effect_id,'strength',strength)
        FROM public.equipment_instances WHERE player_profile_id=p_profile_id AND source_quest_id=p_reward_id),'{}')
$$;
REVOKE ALL ON FUNCTION public.equipment_quest_receipt(uuid,text) FROM PUBLIC,anon,authenticated;
GRANT EXECUTE ON FUNCTION public.equipment_quest_receipt(uuid,text) TO service_role;

-- Call only after the relevant quest service has verified completion.
CREATE FUNCTION public.equipment_grant_quest(p_profile_id uuid,p_reward_id text) RETURNS jsonb
LANGUAGE plpgsql SET search_path='' AS $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM public.equipment_quest_rewards WHERE reward_id=p_reward_id) THEN RETURN '{}'::jsonb; END IF;
    PERFORM public.equipment_lock_profile(p_profile_id);
    INSERT INTO public.equipment_instances(player_profile_id,source_quest_id,definition_id,slot,effect_id,strength)
        SELECT p_profile_id,q.reward_id,q.definition_id,d.slot,q.effect_id,q.strength
        FROM public.equipment_quest_rewards q JOIN public.equipment_definitions d USING(definition_id)
        WHERE reward_id=p_reward_id ON CONFLICT (player_profile_id,source_quest_id) DO NOTHING;
    RETURN public.equipment_quest_receipt(p_profile_id,p_reward_id);
END $$;
REVOKE ALL ON FUNCTION public.equipment_grant_quest(uuid,text) FROM PUBLIC,anon,authenticated;
GRANT EXECUTE ON FUNCTION public.equipment_grant_quest(uuid,text) TO service_role;

CREATE FUNCTION public.equipment_wallet_active(p_profile_id uuid,p_wallet text) RETURNS boolean
LANGUAGE sql STABLE SET search_path='' AS $$
    SELECT EXISTS (SELECT 1 FROM public.player_profiles p JOIN public.profile_wallets w USING (player_profile_id)
        WHERE p.player_profile_id=p_profile_id AND p.bound_wallet_address=p_wallet AND w.wallet_public_key=p_wallet
        AND w.is_active AND w.unlinked_at IS NULL)
$$;
REVOKE ALL ON FUNCTION public.equipment_wallet_active(uuid,text) FROM PUBLIC,anon,authenticated;
GRANT EXECUTE ON FUNCTION public.equipment_wallet_active(uuid,text) TO service_role;

CREATE VIEW public.equipment_profile_items WITH (security_invoker=true) AS
    SELECT i.*, i.asset_address IS NULL OR public.equipment_wallet_active(i.player_profile_id,i.asset_wallet_address) AS eligible
    FROM public.equipment_instances i;
REVOKE ALL ON public.equipment_profile_items FROM PUBLIC,anon,authenticated;
GRANT SELECT ON public.equipment_profile_items TO service_role;

CREATE FUNCTION public.equipment_active_effects(p_profile_id uuid) RETURNS jsonb
LANGUAGE sql STABLE SET search_path = '' AS $$
    WITH worn AS (
        SELECT * FROM public.equipment_profile_items WHERE player_profile_id=p_profile_id AND equipped AND eligible
    ), contributions AS (
        SELECT i.effect_id, i.strength FROM worn i
        WHERE i.effect_id <> 'daily_ram_capacity' OR i.locked_until > statement_timestamp()
        UNION ALL
        SELECT m.effect_id, m.strength FROM worn i
        CROSS JOIN LATERAL jsonb_to_recordset(i.modifiers) m(effect_id text,strength integer)
        WHERE m.effect_id <> 'daily_ram_capacity'
    ), totals AS (
        SELECT e.effect_id, least(e.cap, CASE WHEN e.effect_id='scan' THEN max(c.strength) ELSE sum(c.strength) END) AS strength
        FROM contributions c JOIN public.equipment_effects e USING(effect_id) GROUP BY e.effect_id,e.cap
    )
    SELECT coalesce(jsonb_object_agg(effect_id,strength),'{}'::jsonb) FROM totals
$$;

CREATE FUNCTION public.equipment_daily_capacity(p_profile_id uuid) RETURNS int
LANGUAGE sql STABLE SET search_path='' AS $$
    SELECT 100 + coalesce((public.equipment_active_effects(p_profile_id)->>'daily_ram_capacity')::int,0)
$$;

-- The optional NFT migration supplies pending operations through the same profile read.
CREATE FUNCTION public.equipment_pending_edits(p_profile_id uuid) RETURNS jsonb
LANGUAGE sql STABLE SET search_path='' AS $$ SELECT '[]'::jsonb $$;
REVOKE ALL ON FUNCTION public.equipment_pending_edits(uuid) FROM PUBLIC,anon,authenticated;
GRANT EXECUTE ON FUNCTION public.equipment_pending_edits(uuid) TO service_role;

CREATE FUNCTION public.equipment_state(p_profile_id uuid) RETURNS jsonb
LANGUAGE sql STABLE SET search_path='' AS $$
    SELECT jsonb_build_object('success',true,'player_profile_id',p_profile_id,
        'pending_edits',public.equipment_pending_edits(p_profile_id),'recipes',
        (SELECT coalesce(jsonb_agg(to_jsonb(d) ORDER BY d.slot,d.definition_id),'[]') FROM public.equipment_definitions d),
        'items', (SELECT coalesce(jsonb_agg((to_jsonb(i)-'player_profile_id'-'asset_wallet_address' ||
                     jsonb_build_object('equipped',i.equipped AND i.eligible)) ORDER BY i.instance_id),'[]')
                  FROM public.equipment_profile_items i WHERE i.player_profile_id=p_profile_id),
        'materials',(SELECT coalesce(jsonb_agg(to_jsonb(m)-'player_profile_id' ORDER BY affinity,grade),'[]')
                     FROM public.equipment_materials m WHERE player_profile_id=p_profile_id AND quantity>0),
        'picks',coalesce(w.picks,0),'pinned_recipe_id',w.pinned_recipe_id,'tutorial_ready',coalesce(w.tutorial_ready,false),
        'tutorial_claimed',coalesce(w.tutorial_claimed,false),'body_locked_until',w.body_locked_until,
        'ram_balance',p.ram_balance,'ram_balance_version',p.ram_balance_version,'daily_capacity',public.equipment_daily_capacity(p_profile_id),
        'daily_earned',coalesce((SELECT earned FROM public.ram_daily_earnings WHERE player_profile_id=p_profile_id
                             AND utc_day=(now() AT TIME ZONE 'UTC')::date),0),
        'effects',e.totals,'active_effects',(SELECT coalesce(jsonb_agg(
            jsonb_build_object('effect_id',key,'strength',value::int)),'[]') FROM jsonb_each_text(e.totals)))
    FROM public.player_profiles p LEFT JOIN public.equipment_workbench w USING(player_profile_id)
    CROSS JOIN LATERAL (SELECT public.equipment_active_effects(p.player_profile_id) AS totals) e
    WHERE p.player_profile_id=p_profile_id
$$;
CREATE FUNCTION public.equipment_command(p_profile_id uuid,p_request_id uuid,p_command jsonb)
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
    IF op IN ('claim_tutorial','craft') THEN
        IF op='claim_tutorial' THEN
            IF w.tutorial_claimed THEN RAISE EXCEPTION 'tutorial_already_claimed'; END IF;
            IF NOT w.tutorial_ready THEN RAISE EXCEPTION 'tutorial_requires_wild_defeat'; END IF;
            output := public.equipment_grant_quest(p_profile_id,'fieldwork_commission');
            UPDATE public.equipment_workbench SET tutorial_claimed=true WHERE player_profile_id=p_profile_id;
        ELSE
            IF NOT w.tutorial_claimed THEN RAISE EXCEPTION 'workbench_locked'; END IF;
            SELECT * INTO d FROM public.equipment_definitions WHERE definition_id=p_command->>'definition_id';
            IF NOT FOUND THEN RAISE EXCEPTION 'unknown_recipe'; END IF;
            FOR bill IN SELECT * FROM jsonb_to_recordset(d.cost) AS b(affinity text,grade text,quantity int) LOOP
                UPDATE public.equipment_materials AS m SET quantity=m.quantity-bill.quantity
                WHERE m.player_profile_id=p_profile_id AND m.affinity=bill.affinity AND m.grade=bill.grade AND m.quantity>=bill.quantity;
                IF NOT FOUND THEN RAISE EXCEPTION 'insufficient_materials'; END IF;
            END LOOP;
            effect := CASE WHEN random() < 0.65 THEN d.effect_a ELSE d.effect_b END;
            SELECT e.min_strength + floor(random()*(e.max_strength-e.min_strength+1))::integer
                INTO STRICT power FROM public.equipment_effects e WHERE e.effect_id=effect;
            INSERT INTO public.equipment_instances(player_profile_id,definition_id,slot,effect_id,strength)
            VALUES(p_profile_id,d.definition_id,d.slot,effect,power) RETURNING * INTO i;
            output := jsonb_build_object('instance_id',i.instance_id,'effect_id',effect,'strength',power);
        END IF;
    ELSIF op='pin_recipe' THEN
        IF NOT w.tutorial_claimed THEN RAISE EXCEPTION 'workbench_locked'; END IF;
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

-- Both equipment screens share the same two slots. Keep existing catalog item
-- stats and active boosts, and add only the equipped wearable contributions.
ALTER FUNCTION public.capture_get_loadout_service(uuid,bigint) RENAME TO capture_get_legacy_loadout_service;
CREATE FUNCTION public.capture_get_loadout_service(p_profile_id uuid,p_authority_unix_milliseconds bigint)
RETURNS jsonb LANGUAGE plpgsql SET search_path='' AS $$
DECLARE
    result jsonb := public.capture_get_legacy_loadout_service(p_profile_id,p_authority_unix_milliseconds);
    e jsonb := public.equipment_active_effects(p_profile_id);
    slot_row record;
BEGIN
    FOR slot_row IN SELECT slot,definition_id FROM public.equipment_profile_items WHERE player_profile_id=p_profile_id AND equipped AND eligible LOOP
        result := jsonb_set(result,ARRAY[slot_row.slot || '_item_id'],to_jsonb(slot_row.definition_id));
    END LOOP;
    RETURN result || jsonb_build_object('wearable_effects',e,'gear_effects',public.capture_effect_add(result->'gear_effects',jsonb_build_object(
        'scan', (e->>'scan')::int, 'band_width_bp',100*(e->>'capture_band_width')::int,
        'stability_bp',100*(e->>'capture_stability')::int,'lock_rate_bp',100*(e->>'capture_lock_rate')::int,
        'capture_time_bp',100*(e->>'capture_time')::int)));
END $$;
ALTER FUNCTION public.capture_equip_utility_gear_service(uuid,text,text,bigint) RENAME TO capture_equip_legacy_gear_service;
CREATE FUNCTION public.capture_equip_utility_gear_service(p_profile_id uuid,p_slot text,p_item_id text,p_authority_unix_milliseconds bigint)
RETURNS jsonb LANGUAGE plpgsql SET search_path='' AS $$
DECLARE selected text := lower(trim(p_slot));
BEGIN
    PERFORM public.equipment_lock_profile(p_profile_id);
    IF selected='body' AND EXISTS(SELECT 1 FROM public.equipment_workbench WHERE player_profile_id=p_profile_id AND body_locked_until>clock_timestamp())
        THEN RAISE EXCEPTION 'body_slot_locked'; END IF;
    UPDATE public.equipment_instances SET equipped=false WHERE player_profile_id=p_profile_id AND slot=selected AND equipped;
    RETURN public.capture_equip_legacy_gear_service(p_profile_id,selected,p_item_id,p_authority_unix_milliseconds);
END $$;

CREATE FUNCTION public.equipment_snapshot_on_battle_start() RETURNS trigger LANGUAGE plpgsql SET search_path='' AS $$
BEGIN
    NEW.wearable_effects := public.equipment_active_effects(NEW.player_profile_id);
    IF NEW.equipment_snapshot ? 'materialFindPercent' THEN
        NEW.wearable_effects := NEW.wearable_effects || jsonb_build_object('material_find',
            least(20,greatest(0,(NEW.equipment_snapshot->>'materialFindPercent')::int)));
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER equipment_snapshot BEFORE INSERT ON public.authoritative_pve_battles
FOR EACH ROW EXECUTE FUNCTION public.equipment_snapshot_on_battle_start();

-- Persist one row per eligible terminal battle, even if every roll missed.
-- Trace the unique authority roster target that produced each material.
CREATE FUNCTION public.equipment_on_terminal() RETURNS trigger LANGUAGE plpgsql SET search_path='' AS $$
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
    IF kills>0 THEN
        INSERT INTO public.equipment_workbench(player_profile_id,tutorial_ready,picks) VALUES(NEW.player_profile_id,true,pick_count)
        ON CONFLICT(player_profile_id) DO UPDATE SET tutorial_ready=true,picks=public.equipment_workbench.picks+excluded.picks;
    END IF;
    INSERT INTO public.equipment_battle_drops(battle_id,player_profile_id,receipt)
    VALUES(NEW.battle_id,NEW.player_profile_id,jsonb_build_object('materials',drops,'picks',pick_count,'eligible_defeats',kills));
    RETURN NEW;
END $$;
CREATE TRIGGER equipment_grant_after_terminal AFTER UPDATE OF status,terminal_outcome ON public.authoritative_pve_battles
FOR EACH ROW WHEN (NEW.status='completed' AND (OLD.status IS DISTINCT FROM NEW.status OR
    OLD.terminal_outcome IS DISTINCT FROM NEW.terminal_outcome)) EXECUTE FUNCTION public.equipment_on_terminal();

REVOKE ALL ON FUNCTION public.equipment_lock_profile(uuid),public.equipment_state(uuid),public.equipment_active_effects(uuid),
    public.equipment_daily_capacity(uuid),public.equipment_command(uuid,uuid,jsonb),
    public.capture_get_loadout_service(uuid,bigint),public.capture_equip_utility_gear_service(uuid,text,text,bigint),
    public.equipment_on_terminal(),public.equipment_snapshot_on_battle_start() FROM PUBLIC,anon,authenticated;
GRANT EXECUTE ON FUNCTION public.equipment_lock_profile(uuid),public.equipment_state(uuid),public.equipment_active_effects(uuid),
    public.equipment_daily_capacity(uuid),public.equipment_command(uuid,uuid,jsonb),
    public.capture_get_loadout_service(uuid,bigint),public.capture_equip_utility_gear_service(uuid,text,text,bigint) TO service_role;

-- Frozen seed from Assets/Resources/Equipment/Catalog.json, version 1.
INSERT INTO public.equipment_effects(effect_id,min_strength,max_strength,cap) VALUES
    ('party_xp',4,8,15),
    ('bench_training',3,6,10),
    ('daily_ram_capacity',5,10,10),
    ('favor',4,10,20),
    ('rare_encounters',6,12,20),
    ('material_find',5,12,20),
    ('movement_speed',2,5,10),
    ('quiet_travel',8,15,25),
    ('field_healing',5,12,20),
    ('capture_stability',3,8,15),
    ('capture_band_width',3,8,15),
    ('capture_time',3,8,15),
    ('capture_lock_rate',3,8,15),
    ('scan',1,2,2);

INSERT INTO public.equipment_grades(grade,chance_bps) VALUES
    ('raw',7000),
    ('refined',2000),
    ('pristine',700),
    ('resonant',250);

INSERT INTO public.equipment_pools(pool,effect_id) VALUES
    ('training','party_xp'),
    ('training','bench_training'),
    ('expedition','movement_speed'),
    ('expedition','quiet_travel'),
    ('expedition','field_healing'),
    ('prospecting','material_find'),
    ('prospecting','favor'),
    ('prospecting','rare_encounters'),
    ('capture','capture_stability'),
    ('capture','capture_band_width'),
    ('capture','capture_time'),
    ('capture','capture_lock_rate');

INSERT INTO public.equipment_species_materials(species_id,affinity) VALUES
    ('kreechank','glitched'),
    ('balloom','gas'),
    ('deghoul','gas'),
    ('keyper','encrypted'),
    ('crackett','shard'),
    ('marrowhead','shard'),
    ('gilarime','shard'),
    ('cinislug','burned'),
    ('kodiax','mined'),
    ('minefolk','mined'),
    ('validape','mined'),
    ('blockwyrm','mined'),
    ('rattlestake','staked'),
    ('hopoch','staked'),
    ('forkrook','forked');

INSERT INTO public.equipment_definitions(definition_id,display_name,slot,rarity,primary_affinity,secondary_affinity,effect_a,effect_b,cost) VALUES
    ('tidebound_headband','Tidebound Headband','head','common','gas','encrypted','favor','movement_speed','[{"affinity":"gas","grade":"raw","quantity":4},{"affinity":"encrypted","grade":"raw","quantity":2}]'),
    ('apprentices_cap','Apprentice''s Cap','head','common','glitched','gas','party_xp','field_healing','[{"affinity":"glitched","grade":"raw","quantity":4},{"affinity":"gas","grade":"raw","quantity":2}]'),
    ('surveyors_goggles','Surveyor''s Goggles','head','uncommon','mined','burned','material_find','scan','[{"affinity":"mined","grade":"raw","quantity":8},{"affinity":"mined","grade":"refined","quantity":2},{"affinity":"burned","grade":"raw","quantity":4}]'),
    ('trailkeepers_hood','Trailkeeper''s Hood','head','uncommon','staked','gas','quiet_travel','movement_speed','[{"affinity":"staked","grade":"raw","quantity":8},{"affinity":"staked","grade":"refined","quantity":2},{"affinity":"gas","grade":"raw","quantity":4}]'),
    ('signal_visor','Signal Visor','head','rare','encrypted','glitched','scan','capture_band_width','[{"affinity":"encrypted","grade":"raw","quantity":12},{"affinity":"encrypted","grade":"refined","quantity":4},{"affinity":"encrypted","grade":"pristine","quantity":1},{"affinity":"glitched","grade":"refined","quantity":2}]'),
    ('prism_seeker_lens','Prism-Seeker Lens','head','rare','shard','gas','rare_encounters','favor','[{"affinity":"shard","grade":"raw","quantity":12},{"affinity":"shard","grade":"refined","quantity":4},{"affinity":"shard","grade":"pristine","quantity":1},{"affinity":"gas","grade":"refined","quantity":2}]'),
    ('tutors_headset','Tutor''s Headset','head','epic','encrypted','staked','bench_training','party_xp','[{"affinity":"encrypted","grade":"raw","quantity":18},{"affinity":"encrypted","grade":"refined","quantity":6},{"affinity":"encrypted","grade":"pristine","quantity":3},{"affinity":"encrypted","grade":"resonant","quantity":1},{"affinity":"staked","grade":"pristine","quantity":1}]'),
    ('salvage_foremans_helm','Salvage Foreman''s Helm','head','epic','mined','forked','material_find','movement_speed','[{"affinity":"mined","grade":"raw","quantity":18},{"affinity":"mined","grade":"refined","quantity":6},{"affinity":"mined","grade":"pristine","quantity":3},{"affinity":"mined","grade":"resonant","quantity":1},{"affinity":"forked","grade":"pristine","quantity":1}]'),
    ('cinderwatch_crown','Cinderwatch Crown','head','legendary','burned','shard','rare_encounters','capture_stability','[{"affinity":"burned","grade":"raw","quantity":26},{"affinity":"burned","grade":"refined","quantity":10},{"affinity":"burned","grade":"pristine","quantity":3},{"affinity":"burned","grade":"resonant","quantity":3},{"affinity":"shard","grade":"pristine","quantity":2}]'),
    ('forkreaders_circlet','Forkreader''s Circlet','head','legendary','mined','burned','capture_lock_rate','scan','[{"affinity":"mined","grade":"raw","quantity":26},{"affinity":"mined","grade":"refined","quantity":10},{"affinity":"mined","grade":"pristine","quantity":3},{"affinity":"mined","grade":"resonant","quantity":3},{"affinity":"burned","grade":"pristine","quantity":2}]'),
    ('courier_jacket','Courier Jacket','body','common','burned','mined','movement_speed','quiet_travel','[{"affinity":"burned","grade":"raw","quantity":4},{"affinity":"mined","grade":"raw","quantity":2}]'),
    ('field_medic_apron','Field Medic Apron','body','common','gas','glitched','field_healing','party_xp','[{"affinity":"gas","grade":"raw","quantity":4},{"affinity":"glitched","grade":"raw","quantity":2}]'),
    ('salvagers_high_collar_coat','Salvager''s High-Collar Coat','body','uncommon','encrypted','gas','capture_stability','material_find','[{"affinity":"encrypted","grade":"raw","quantity":8},{"affinity":"encrypted","grade":"refined","quantity":2},{"affinity":"gas","grade":"raw","quantity":4}]'),
    ('handlers_vest','Handler''s Vest','body','uncommon','staked','gas','bench_training','capture_time','[{"affinity":"staked","grade":"raw","quantity":8},{"affinity":"staked","grade":"refined","quantity":2},{"affinity":"gas","grade":"raw","quantity":4}]'),
    ('reserve_field_rig','Reserve Field Rig','body','rare','forked','staked','capture_time','capture_band_width','[{"affinity":"forked","grade":"raw","quantity":12},{"affinity":"forked","grade":"refined","quantity":4},{"affinity":"forked","grade":"pristine","quantity":1},{"affinity":"staked","grade":"refined","quantity":2}]'),
    ('salvage_mesh_bib','Salvage Mesh Bib','body','rare','glitched','encrypted','material_find','field_healing','[{"affinity":"glitched","grade":"raw","quantity":12},{"affinity":"glitched","grade":"refined","quantity":4},{"affinity":"glitched","grade":"pristine","quantity":1},{"affinity":"encrypted","grade":"refined","quantity":2}]'),
    ('ledgerkeepers_waistcoat','Ledgerkeeper''s Waistcoat','body','epic','encrypted','mined','daily_ram_capacity','party_xp','[{"affinity":"encrypted","grade":"raw","quantity":18},{"affinity":"encrypted","grade":"refined","quantity":6},{"affinity":"encrypted","grade":"pristine","quantity":3},{"affinity":"encrypted","grade":"resonant","quantity":1},{"affinity":"mined","grade":"pristine","quantity":1}]'),
    ('pathfinders_mantle','Pathfinder''s Mantle','body','epic','gas','forked','rare_encounters','quiet_travel','[{"affinity":"gas","grade":"raw","quantity":18},{"affinity":"gas","grade":"refined","quantity":6},{"affinity":"gas","grade":"pristine","quantity":3},{"affinity":"gas","grade":"resonant","quantity":1},{"affinity":"forked","grade":"pristine","quantity":1}]'),
    ('deepcore_smock','Deepcore Smock','body','legendary','mined','burned','daily_ram_capacity','material_find','[{"affinity":"mined","grade":"raw","quantity":26},{"affinity":"mined","grade":"refined","quantity":10},{"affinity":"mined","grade":"pristine","quantity":3},{"affinity":"mined","grade":"resonant","quantity":3},{"affinity":"burned","grade":"pristine","quantity":2}]'),
    ('emberline_rescue_coat','Emberline Rescue Coat','body','legendary','burned','shard','field_healing','capture_lock_rate','[{"affinity":"burned","grade":"raw","quantity":26},{"affinity":"burned","grade":"refined","quantity":10},{"affinity":"burned","grade":"pristine","quantity":3},{"affinity":"burned","grade":"resonant","quantity":3},{"affinity":"shard","grade":"pristine","quantity":2}]');
INSERT INTO public.equipment_quest_rewards VALUES ('fieldwork_commission','tidebound_headband','favor',4);

-- Keep the existing UTC earned amount when commitments expire, including
-- receipts written before wearables existed. The effective capacity is checked
-- inside the profile lock in each writer.
ALTER TABLE public.ram_daily_earnings DROP CONSTRAINT ram_daily_earnings_earned_check,
    ADD CONSTRAINT ram_daily_earnings_earned_check CHECK(earned BETWEEN 0 AND 110);
ALTER TABLE public.battle_reward_settlements
    DROP CONSTRAINT battle_reward_settlements_daily_cap_check,
    DROP CONSTRAINT battle_reward_settlements_daily_earned_check,
    ADD CONSTRAINT battle_reward_settlements_daily_cap_check CHECK(daily_cap BETWEEN 100 AND 110),
    ADD CONSTRAINT battle_reward_settlements_daily_earned_check CHECK(daily_earned IS NULL OR daily_earned BETWEEN 0 AND 110);
CREATE OR REPLACE FUNCTION public.ram_battle_reward_settle_service(p_battle_id UUID)
RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
DECLARE
    v_battle public.authoritative_pve_battles%ROWTYPE;
    v_existing public.battle_reward_settlements%ROWTYPE;
    v_config public.battle_reward_configs%ROWTYPE;
    v_settings public.battle_reward_settings%ROWTYPE;
    v_daily public.ram_daily_earnings%ROWTYPE;
    v_operation public.ram_ledger_operations%ROWTYPE;
    v_balance_before BIGINT;
    v_balance_after BIGINT;
    v_balance_version BIGINT;
    v_requested BIGINT := 0;
    v_applied BIGINT := 0;
    v_tier TEXT;
    v_config_version INTEGER;
    v_config_hash TEXT;
    v_zero_reason TEXT;
    v_day DATE := (now() AT TIME ZONE 'UTC')::DATE;
    v_daily_cap BIGINT;
    v_is_narrative BOOLEAN;
BEGIN
    SELECT * INTO v_battle FROM public.authoritative_pve_battles WHERE battle_id = p_battle_id;
    IF NOT FOUND THEN RAISE EXCEPTION 'battle_not_found'; END IF;

    -- Global order: profile -> battle -> settlement -> daily -> operation.
    SELECT ram_balance, ram_balance_version INTO v_balance_before, v_balance_version FROM public.player_profiles
     WHERE player_profile_id = v_battle.player_profile_id FOR UPDATE;
    IF NOT FOUND THEN RAISE EXCEPTION 'profile_not_found'; END IF;
    SELECT * INTO v_battle FROM public.authoritative_pve_battles
     WHERE battle_id = p_battle_id FOR UPDATE;
    SELECT * INTO v_existing FROM public.battle_reward_settlements
     WHERE battle_id = p_battle_id FOR UPDATE;
    IF FOUND THEN
        RETURN public.battle_reward_get_service(p_battle_id)
            || jsonb_build_object('alreadyApplied', true);
    END IF;
    IF v_battle.status NOT IN ('completed', 'lost', 'abandoned')
       OR v_battle.terminal_outcome IS NULL THEN
        RAISE EXCEPTION 'battle_not_terminal';
    END IF;

    v_tier := COALESCE(v_battle.reward_tier, 'none');
    v_config_version := COALESCE(v_battle.reward_config_version, 0);
    v_config_hash := COALESCE(v_battle.reward_config_hash, repeat('0', 64));
    v_is_narrative := v_battle.battle_kind IN ('boss', 'trainer', 'scripted');

    IF v_battle.reward_tier IS NULL THEN
        v_zero_reason := 'legacy_battle';
    ELSIF v_tier = 'none' THEN
        v_zero_reason := COALESCE(v_battle.reward_gate_reason, 'replay_not_eligible');
    ELSE
        SELECT * INTO v_config FROM public.battle_reward_configs
         WHERE config_version = v_battle.reward_config_version
           AND config_hash = v_battle.reward_config_hash AND enabled;
        IF NOT FOUND THEN
            v_zero_reason := 'rewards_disabled';
        ELSE
            v_requested := CASE v_tier
                WHEN 'standard' THEN v_config.standard_amount
                WHEN 'elite' THEN v_config.elite_amount
                WHEN 'boss' THEN v_config.boss_amount ELSE 0 END;
        END IF;
    END IF;

    IF v_zero_reason IS NULL AND v_battle.terminal_outcome <> 'victory' THEN
        v_zero_reason := v_battle.terminal_outcome;
    END IF;
    IF v_zero_reason IS NULL AND v_is_narrative AND EXISTS (
        SELECT 1 FROM public.battle_reward_settlements s
         WHERE s.player_profile_id = v_battle.player_profile_id
           AND s.encounter_id = v_battle.encounter_id
           AND s.is_narrative AND s.status = 'settled' AND s.applied_amount > 0
    ) THEN
        v_zero_reason := 'replay_not_eligible';
    END IF;

    SELECT * INTO v_settings FROM public.battle_reward_settings WHERE singleton;
    IF v_zero_reason IS NULL AND NOT FOUND THEN v_zero_reason := 'settings_unavailable'; END IF;
    IF v_zero_reason IS NULL AND v_settings.mode = 'off' THEN v_zero_reason := 'rewards_disabled'; END IF;
    IF v_zero_reason IS NULL AND v_settings.mode = 'shadow' THEN v_zero_reason := 'shadow_mode'; END IF;
    IF v_zero_reason IS NULL AND NOT public.chainbound_reward_cluster_is_safe(v_settings.cluster) THEN
        v_zero_reason := 'unsafe_cluster';
    END IF;
    IF v_zero_reason IS NULL AND NOT (v_battle.player_profile_id = ANY(v_settings.profile_allowlist)) THEN
        v_zero_reason := 'not_allowlisted';
    END IF;

    IF v_zero_reason IS NOT NULL THEN
        INSERT INTO public.battle_reward_settlements(
            battle_id, player_profile_id, encounter_id, is_narrative,
            terminal_outcome, reward_tier, reward_config_version, reward_config_hash,
            requested_amount, applied_amount, status, reason,
            balance_before, balance_after, balance_version, settled_at
        ) VALUES (
            p_battle_id, v_battle.player_profile_id, v_battle.encounter_id, v_is_narrative,
            v_battle.terminal_outcome, v_tier, v_config_version, v_config_hash,
            v_requested, 0, 'zero', v_zero_reason,
            v_balance_before, v_balance_before, v_balance_version, now()
        );
        RETURN public.battle_reward_get_service(p_battle_id)
            || jsonb_build_object('alreadyApplied', false);
    END IF;

    INSERT INTO public.ram_daily_earnings(player_profile_id, utc_day, earned)
    VALUES (v_battle.player_profile_id, v_day, 0)
    ON CONFLICT (player_profile_id, utc_day) DO NOTHING;
    SELECT * INTO v_daily FROM public.ram_daily_earnings
     WHERE player_profile_id = v_battle.player_profile_id AND utc_day = v_day FOR UPDATE;
    SELECT * INTO v_operation FROM public.ram_ledger_operations
     WHERE cluster = v_settings.cluster AND operation_id = p_battle_id FOR UPDATE;
    IF FOUND THEN RAISE EXCEPTION 'battle_reward_operation_conflict'; END IF;

    v_daily_cap := public.equipment_daily_capacity(v_battle.player_profile_id);
    v_applied := LEAST(v_requested, GREATEST(0, v_daily_cap - v_daily.earned));
    IF v_applied = 0 THEN
        INSERT INTO public.battle_reward_settlements(
            battle_id, player_profile_id, encounter_id, is_narrative,
            terminal_outcome, reward_tier, reward_config_version, reward_config_hash,
            requested_amount, applied_amount, status, reason, utc_day, daily_earned,
            daily_cap, balance_before, balance_after, balance_version, settled_at
        ) VALUES (
            p_battle_id, v_battle.player_profile_id, v_battle.encounter_id, v_is_narrative,
            v_battle.terminal_outcome, v_tier, v_config_version, v_config_hash,
            v_requested, 0, 'zero', 'daily_cap', v_day, v_daily.earned,
            v_daily_cap, v_balance_before, v_balance_before, v_balance_version, now()
        );
        RETURN public.battle_reward_get_service(p_battle_id)
            || jsonb_build_object('alreadyApplied', false);
    END IF;
    IF v_balance_before + v_applied > 4294967295 THEN RAISE EXCEPTION 'ram_balance_overflow'; END IF;

    INSERT INTO public.ram_ledger_operations(
        operation_id, player_profile_id, wallet_address, cluster,
        operation_kind, direction, amount, state, metadata_json, settled_at
    ) VALUES (
        p_battle_id, v_battle.player_profile_id, NULL, v_settings.cluster,
        'battle_reward', 'credit', v_applied, 'settled',
        jsonb_build_object('battle_id', p_battle_id, 'terminal_outcome', v_battle.terminal_outcome,
            'reward_tier', v_tier, 'reward_config_version', v_config_version,
            'reward_config_hash', v_config_hash, 'utc_day', v_day), now()
    ) RETURNING * INTO v_operation;
    UPDATE public.ram_daily_earnings SET earned = earned + v_applied, updated_at = now()
     WHERE player_profile_id = v_battle.player_profile_id AND utc_day = v_day RETURNING * INTO v_daily;
    UPDATE public.player_profiles SET ram_balance = ram_balance + v_applied
     WHERE player_profile_id = v_battle.player_profile_id
     RETURNING ram_balance, ram_balance_version INTO v_balance_after, v_balance_version;

    INSERT INTO public.battle_reward_settlements(
        battle_id, player_profile_id, encounter_id, is_narrative,
        terminal_outcome, reward_tier, reward_config_version, reward_config_hash,
        requested_amount, applied_amount, status, reason, ram_ledger_operation_id,
        utc_day, daily_earned, daily_cap, balance_before, balance_after, balance_version, settled_at
    ) VALUES (
        p_battle_id, v_battle.player_profile_id, v_battle.encounter_id, v_is_narrative,
        v_battle.terminal_outcome, v_tier, v_config_version, v_config_hash,
        v_requested, v_applied, 'settled', 'granted', v_operation.id,
        v_day, v_daily.earned, v_daily_cap, v_balance_before, v_balance_after, v_balance_version, now()
    );
    RETURN public.battle_reward_get_service(p_battle_id)
        || jsonb_build_object('alreadyApplied', false);
END;
$$;
CREATE OR REPLACE FUNCTION public.profile_apply_quest_reward_tx(
    p_profile_id UUID,
    p_reward_id TEXT
)
RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_reward_id TEXT := trim(COALESCE(p_reward_id, ''));
    v_reward public.chainbound_quest_rewards%ROWTYPE;
    v_key TEXT;
    v_delta JSONB;
    v_cluster TEXT;
    v_hex TEXT;
    v_operation_id UUID;
    v_balance BIGINT;
    v_version BIGINT;
    v_day DATE := (now() AT TIME ZONE 'UTC')::DATE;
    v_daily_cap BIGINT;
    v_earned BIGINT;
    v_applied BIGINT := 0;
    v_reason TEXT;
BEGIN
    IF p_profile_id IS NULL THEN
        RETURN jsonb_build_object('ok', false, 'error', 'profile_id_required');
    END IF;

    IF length(v_reward_id) = 0 THEN
        RETURN jsonb_build_object('ok', false, 'error', 'reward_id_required');
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM public.player_profiles WHERE player_profile_id = p_profile_id
    ) THEN
        RETURN jsonb_build_object('ok', false, 'error', 'profile_not_found');
    END IF;

    SELECT * INTO v_reward
    FROM public.chainbound_quest_rewards
    WHERE reward_id = v_reward_id;

    IF NOT FOUND OR v_reward.enabled IS NOT TRUE THEN
        RETURN jsonb_build_object('ok', false, 'error', 'unknown_reward', 'reward_id', v_reward_id);
    END IF;

    PERFORM 1
    FROM public.player_profiles
    WHERE player_profile_id = p_profile_id
    FOR UPDATE;

    v_key := 'quest-reward:' || v_reward_id;
    v_hex := md5(p_profile_id::text || ':quest-reward:' || v_reward_id);
    v_operation_id := (
        substr(v_hex, 1, 8) || '-' ||
        substr(v_hex, 9, 4) || '-' ||
        substr(v_hex, 13, 4) || '-' ||
        substr(v_hex, 17, 4) || '-' ||
        substr(v_hex, 21, 12)
    )::uuid;

    IF EXISTS (
        SELECT 1
        FROM public.chainbound_profile_item_mutations
        WHERE player_profile_id = p_profile_id
          AND idempotency_key = v_key
    ) THEN
        RETURN public.profile_quest_reward_replay(p_profile_id, v_operation_id, v_reward.ram_amount) ||
            jsonb_build_object('equipment',public.equipment_quest_receipt(p_profile_id,v_reward_id));
    END IF;

    SELECT cluster INTO v_cluster
    FROM public.battle_reward_settings
    WHERE singleton;

    IF v_cluster IS NULL OR v_cluster NOT IN ('devnet', 'mainnet-beta') THEN
        RETURN jsonb_build_object('ok', false, 'error', 'quest_reward_cluster_unavailable');
    END IF;

    v_delta := public.profile_apply_profile_item_delta_tx(
        p_profile_id,
        v_key,
        jsonb_build_array(jsonb_build_object('item_id', v_reward.grant_item_id, 'quantity', v_reward.grant_quantity)),
        jsonb_build_array(jsonb_build_object('item_id', v_reward.consume_item_id, 'quantity', v_reward.consume_quantity))
    );

    IF COALESCE((v_delta->>'ok')::boolean, false) IS NOT TRUE THEN
        RETURN v_delta;
    END IF;

    IF COALESCE((v_delta->>'already_applied')::boolean, false) IS TRUE THEN
        RETURN public.profile_quest_reward_replay(p_profile_id, v_operation_id, v_reward.ram_amount) ||
            jsonb_build_object('equipment',public.equipment_quest_receipt(p_profile_id,v_reward_id));
    END IF;

    IF v_reward.ram_amount > 0 THEN
        INSERT INTO public.ram_daily_earnings(player_profile_id, utc_day, earned)
        VALUES (p_profile_id, v_day, 0)
        ON CONFLICT (player_profile_id, utc_day) DO NOTHING;
        SELECT earned INTO v_earned
        FROM public.ram_daily_earnings
        WHERE player_profile_id = p_profile_id AND utc_day = v_day
        FOR UPDATE;

        PERFORM 1 FROM public.ram_ledger_operations
        WHERE cluster = v_cluster AND operation_id = v_operation_id
        FOR UPDATE;
        IF FOUND THEN RAISE EXCEPTION 'quest_reward_operation_conflict'; END IF;

        v_daily_cap := public.equipment_daily_capacity(p_profile_id);
        v_applied := LEAST(v_reward.ram_amount, GREATEST(0, v_daily_cap - v_earned));
    END IF;

    IF v_applied > 0 THEN
        INSERT INTO public.ram_ledger_operations(
            operation_id, player_profile_id, wallet_address, cluster,
            operation_kind, direction, amount, state, metadata_json, settled_at
        ) VALUES (
            v_operation_id, p_profile_id, NULL, v_cluster,
            'quest_reward', 'credit', v_applied, 'settled',
            jsonb_build_object(
                'reward_id', v_reward_id,
                'idempotency_key', v_key,
                'requested', v_reward.ram_amount,
                'applied', v_applied,
                'utc_day', v_day
            ),
            now()
        );

        UPDATE public.ram_daily_earnings
        SET earned = earned + v_applied, updated_at = now()
        WHERE player_profile_id = p_profile_id AND utc_day = v_day;

        UPDATE public.player_profiles
        SET ram_balance = ram_balance + v_applied
        WHERE player_profile_id = p_profile_id
          AND ram_balance + v_applied <= 4294967295
        RETURNING ram_balance, ram_balance_version
        INTO v_balance, v_version;
        IF NOT FOUND THEN RAISE EXCEPTION 'ram_balance_overflow'; END IF;
        v_reason := CASE WHEN v_applied < v_reward.ram_amount THEN 'daily_cap_partial' ELSE 'applied' END;
    ELSE
        SELECT ram_balance, ram_balance_version
        INTO v_balance, v_version
        FROM public.player_profiles
        WHERE player_profile_id = p_profile_id;
        v_reason := CASE WHEN v_reward.ram_amount > 0 THEN 'daily_cap' ELSE 'no_ram' END;
    END IF;

    RETURN jsonb_build_object(
        'ok', true,
        'already_applied', false,
        'ram_balance', v_balance,
        'ram_balance_version', v_version,
        'equipment',public.equipment_grant_quest(p_profile_id,v_reward_id),
        'requestedRam', v_reward.ram_amount,
        'appliedRam', v_applied,
        'reason', v_reason,
        'balanceAfter', v_balance
    );
END;
$$;
-- Match the banker's rounding used by passive recovery for a .05 rebirth
-- bonus. Compute max HP from the server's species table before applying heals.
CREATE FUNCTION public.equipment_field_max_hp(p_species text,p_ivs jsonb,p_rebirth int,p_picks jsonb) RETURNS int
LANGUAGE sql STABLE SET search_path='' AS $$
    SELECT greatest(1, v.base_max_hp + least(10,greatest(-10,coalesce((p_ivs->>0)::int,0))) +
        (SELECT sum(n / 100 + CASE WHEN n % 100 > 50 OR (n % 100 = 50 AND (n / 100) % 2 = 1) THEN 1 ELSE 0 END)::int
         FROM (VALUES (v.base_max_hp * 5 * least(5,greatest(0,coalesce(p_rebirth,0)))),
                      (v.base_max_hp * 5 * least(5,greatest(0,coalesce((p_picks->>0)::int,0))))) AS amounts(n)))
    FROM public.chainling_species_vitals v WHERE v.species_id=lower(trim(p_species))
$$;
REVOKE ALL ON FUNCTION public.equipment_field_max_hp(text,jsonb,int,jsonb) FROM PUBLIC,anon,authenticated;
GRANT EXECUTE ON FUNCTION public.equipment_field_max_hp(text,jsonb,int,jsonb) TO service_role;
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
BEGIN
    PERFORM public.equipment_lock_profile(p_profile_id);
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

    IF COALESCE(NULLIF(TRIM(p_idempotency_key), ''), '') <> '' AND v_event_chainling IS NOT NULL THEN
        INSERT INTO public.chainling_stat_events (
            idempotency_key,
            player_profile_id,
            chainling_id,
            event_type,
            metric_key,
            delta_json
        )
        VALUES (
            TRIM(p_idempotency_key),
            p_profile_id,
            v_event_chainling,
            'field_item_use',
            TRIM(p_item_id),
            jsonb_build_object('item_id', TRIM(p_item_id))
        )
        ON CONFLICT (idempotency_key) DO NOTHING;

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

        v_next := GREATEST(1, 50);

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

    RETURN jsonb_build_object(
        'applied', true,
        'item_id', TRIM(p_item_id),
        'effect_family', v_catalog.effect_family,
        'hp_patches', v_patches,
        'favor_points', v_favor_points,
        'favor_duration_battles', v_favor_battles,
        'remaining_quantity', GREATEST(0, v_stack.quantity - 1)
    );
END;
$$;
