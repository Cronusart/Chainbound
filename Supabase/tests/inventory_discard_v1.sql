-- Permanent inventory drops (migration 20261130020000). Run against a disposable database with every migration
-- applied. Synthetic profiles only; the transaction rolls back.
BEGIN;

CREATE FUNCTION pg_temp.expect_discard_error(p uuid, cmd jsonb, expected text) RETURNS void
LANGUAGE plpgsql AS $$
BEGIN
    PERFORM public.profile_discard_inventory_tx(p, gen_random_uuid(), cmd);
    RAISE EXCEPTION 'expected % for %', expected, cmd;
EXCEPTION WHEN raise_exception THEN
    IF SQLERRM <> expected THEN RAISE EXCEPTION 'expected %, got "%" for %', expected, SQLERRM, cmd; END IF;
END $$;

CREATE FUNCTION pg_temp.expect_equipment_error(p uuid, cmd jsonb, expected text) RETURNS void
LANGUAGE plpgsql AS $$
BEGIN
    PERFORM public.equipment_command(p, gen_random_uuid(), cmd);
    RAISE EXCEPTION 'expected % for %', expected, cmd;
EXCEPTION WHEN raise_exception THEN
    IF SQLERRM <> expected THEN RAISE EXCEPTION 'expected %, got "%" for %', expected, SQLERRM, cmd; END IF;
END $$;

DO $test$
DECLARE
    p uuid := gen_random_uuid();
    other uuid := gen_random_uuid();
    ling uuid := gen_random_uuid();
    battle uuid := gen_random_uuid();
    req uuid := gen_random_uuid();
    free_move uuid := gen_random_uuid();
    equipped_move uuid := gen_random_uuid();
    escrow_move uuid := gen_random_uuid();
    stamped_move uuid := gen_random_uuid();
    stamping_move uuid := gen_random_uuid();
    known_free uuid;
    known_stamping uuid;
    hat uuid;
    worn uuid;
    minted uuid;
    locked_hat uuid;
    editing_hat uuid;
    quest_hat uuid;
    result jsonb;
    replay jsonb;
BEGIN
    INSERT INTO public.player_profiles(player_profile_id,platform_origin,last_platform_seen)
    VALUES (p,'test','test'),(other,'test','test');
    UPDATE public.battle_reward_settings SET mode='off',profile_allowlist='{}';

    IF has_function_privilege('authenticated','public.profile_discard_inventory_tx(uuid,uuid,jsonb)','EXECUTE') OR
       has_table_privilege('authenticated','public.profile_inventory_discards','SELECT') OR
       has_table_privilege('authenticated','public.profile_inventory_discard_requests','SELECT') THEN
        RAISE EXCEPTION 'clients can reach discard internals';
    END IF;
    IF (SELECT discardable FROM public.chainbound_item_catalog WHERE item_id='big_brain_book') IS NOT FALSE OR
       (SELECT discardable FROM public.chainbound_item_catalog WHERE item_id='lucky_crayon') IS NOT FALSE THEN
        RAISE EXCEPTION 'quest items must not be discardable';
    END IF;
    IF (SELECT enabled FROM public.chainbound_world_pickup_spawns
        WHERE spawn_id='world.gift.academy_interior.momo_big_brain_book') IS NOT FALSE THEN
        RAISE EXCEPTION 'Momo''s book gift must ship disabled';
    END IF;

    -- Bag items ---------------------------------------------------------------------------------------------
    INSERT INTO public.chainbound_profile_item_stacks(player_profile_id,item_id,quantity)
    VALUES (p,'signal_orb',12),(p,'lucky_crayon',1),(p,'signal_scanner_i',2);
    INSERT INTO public.profile_capture_equipment(player_profile_id,slot,item_id) VALUES (p,'head','signal_scanner_i');

    result := public.profile_discard_inventory_tx(p,req,'{"kind":"bag_item","item_id":"signal_orb","quantity":3}');
    IF (result->>'remaining_quantity')::int <> 9 THEN RAISE EXCEPTION 'partial drop: %', result; END IF;
    replay := public.profile_discard_inventory_tx(p,req,'{"kind":"bag_item","item_id":"signal_orb","quantity":3}');
    IF (replay->>'replayed')::bool IS NOT TRUE THEN RAISE EXCEPTION 'retry was not replayed: %', replay; END IF;
    IF (SELECT quantity FROM public.chainbound_profile_item_stacks WHERE player_profile_id=p AND item_id='signal_orb') <> 9 THEN
        RAISE EXCEPTION 'a retry dropped twice';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM public.profile_inventory_discards
                   WHERE player_profile_id=p AND request_id=req AND kind='bag_item' AND ref='signal_orb'
                     AND quantity=3 AND (snapshot->>'quantity_before')::int=12) THEN
        RAISE EXCEPTION 'bag drop audit row missing';
    END IF;
    BEGIN
        PERFORM public.profile_discard_inventory_tx(p,req,'{"kind":"bag_item","item_id":"signal_orb","quantity":4}');
        RAISE EXCEPTION 'conflict not detected';
    EXCEPTION WHEN raise_exception THEN IF SQLERRM <> 'request_conflict' THEN RAISE; END IF; END;

    PERFORM public.profile_discard_inventory_tx(p,gen_random_uuid(),'{"kind":"bag_item","item_id":"signal_orb","quantity":9}');
    IF EXISTS (SELECT 1 FROM public.chainbound_profile_item_stacks WHERE player_profile_id=p AND item_id='signal_orb') THEN
        RAISE EXCEPTION 'an emptied stack was kept';
    END IF;

    PERFORM pg_temp.expect_discard_error(p,'{"kind":"bag_item","item_id":"lucky_crayon","quantity":1}','item_not_discardable');
    PERFORM pg_temp.expect_discard_error(p,'{"kind":"bag_item","item_id":"signal_scanner_i","quantity":3}','invalid_quantity');
    PERFORM pg_temp.expect_discard_error(p,'{"kind":"bag_item","item_id":"signal_scanner_i","quantity":0}','invalid_quantity');
    PERFORM pg_temp.expect_discard_error(p,'{"kind":"bag_item","item_id":"signal_scanner_i","quantity":1.5}','invalid_quantity');
    PERFORM pg_temp.expect_discard_error(p,'{"kind":"bag_item","item_id":"not_an_item","quantity":1}','unknown_item');
    PERFORM pg_temp.expect_discard_error(other,'{"kind":"bag_item","item_id":"signal_scanner_i","quantity":1}','item_not_in_inventory');
    PERFORM pg_temp.expect_discard_error(p,'{"kind":"teleport"}','unknown_discard_kind');

    -- Equipped utility gear keeps its last unit.
    PERFORM public.profile_discard_inventory_tx(p,gen_random_uuid(),'{"kind":"bag_item","item_id":"signal_scanner_i","quantity":1}');
    PERFORM pg_temp.expect_discard_error(p,'{"kind":"bag_item","item_id":"signal_scanner_i","quantity":1}','item_equipped');

    -- Moves -------------------------------------------------------------------------------------------------
    INSERT INTO public.chainlings(id,player_profile_id,species_id) VALUES (ling,p,'cinislug');
    INSERT INTO public.ownership_known_moves(player_profile_id,idempotency_key,move_id,onchain_move_id,element,base_power,generator_version,pool_hash)
    VALUES (p,'test-known-free','kindling',1,0,40,1,repeat('a',64)) RETURNING known_id INTO known_free;
    INSERT INTO public.ownership_known_moves(player_profile_id,idempotency_key,move_id,onchain_move_id,element,base_power,generator_version,pool_hash)
    VALUES (p,'test-known-stamping','kindling',1,0,40,1,repeat('a',64)) RETURNING known_id INTO known_stamping;

    INSERT INTO public.move_items(id,player_profile_id,move_id,tier,source,ownership_known_id)
    VALUES (free_move,p,'kindling','ordinal','test',known_free),
           (stamping_move,p,'kindling','ordinal','test',known_stamping);
    INSERT INTO public.move_items(id,player_profile_id,move_id,tier,source)
    VALUES (equipped_move,p,'kindling','ordinal','test'),
           (escrow_move,p,'kindling','ordinal','test');
    UPDATE public.move_items SET locked=true WHERE id=escrow_move;
    INSERT INTO public.move_items(id,player_profile_id,move_id,tier,source,exported_asset_id)
    VALUES (stamped_move,p,'kindling','inscription','test',repeat('5',32));
    INSERT INTO public.loadouts(chainling_id,slot,move_item_id) VALUES (ling,0,equipped_move);
    INSERT INTO public.ownership_stamp_operations(
        player_profile_id,known_id,wallet_address,idempotency_key,idempotency_hash,modifier_count,modifier_ids,rarity,
        generator_version,pool_hash,onchain_instance_id,ticket_address,stamped_asset_address,transaction_base64,
        recent_blockhash,expires_at)
    VALUES (p,known_stamping,repeat('2',32),'test-stamp',repeat('b',64),1,ARRAY['test_modifier'],0,
        1,repeat('c',64),1,repeat('3',32),repeat('4',32),'dGVzdA==','test',now()+interval '1 hour');

    PERFORM pg_temp.expect_discard_error(p,jsonb_build_object('kind','move','move_item_id',equipped_move),'move_equipped');
    PERFORM pg_temp.expect_discard_error(p,jsonb_build_object('kind','move','move_item_id',escrow_move),'move_locked');
    PERFORM pg_temp.expect_discard_error(p,jsonb_build_object('kind','move','move_item_id',stamped_move),'move_on_chain');
    PERFORM pg_temp.expect_discard_error(p,jsonb_build_object('kind','move','move_item_id',stamping_move),'move_stamp_pending');
    PERFORM pg_temp.expect_discard_error(other,jsonb_build_object('kind','move','move_item_id',free_move),'move_not_owned');
    PERFORM pg_temp.expect_discard_error(p,'{"kind":"move","move_item_id":"not-a-uuid"}','move_not_owned');
    IF NOT EXISTS (SELECT 1 FROM public.loadouts WHERE move_item_id=equipped_move) THEN
        RAISE EXCEPTION 'a refused drop touched the loadout';
    END IF;

    result := public.profile_discard_inventory_tx(p,gen_random_uuid(),jsonb_build_object('kind','move','move_item_id',free_move));
    IF EXISTS (SELECT 1 FROM public.move_items WHERE id=free_move) THEN RAISE EXCEPTION 'the dropped move remains'; END IF;
    IF (SELECT consumed_at FROM public.ownership_known_moves WHERE known_id=known_free) IS NULL THEN
        RAISE EXCEPTION 'the dropped Known move can still be stamped';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM public.profile_inventory_discards
                   WHERE player_profile_id=p AND kind='move' AND ref=free_move::text AND snapshot->>'move_id'='kindling') THEN
        RAISE EXCEPTION 'move drop audit snapshot missing';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM public.loadouts WHERE move_item_id=equipped_move) THEN
        RAISE EXCEPTION 'dropping one move unequipped another';
    END IF;

    -- Materials and wearables (equipment_command) ----------------------------------------------------------
    INSERT INTO public.equipment_materials(player_profile_id,affinity,grade,quantity) VALUES (p,'gas','raw',5);
    PERFORM public.equipment_command(p,gen_random_uuid(),'{"action":"discard_material","affinity":"gas","grade":"raw","quantity":2}');
    IF (SELECT quantity FROM public.equipment_materials WHERE player_profile_id=p AND affinity='gas' AND grade='raw') <> 3 THEN
        RAISE EXCEPTION 'material drop';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM public.profile_inventory_discards
                   WHERE player_profile_id=p AND kind='material' AND ref='gas:raw' AND quantity=2) THEN
        RAISE EXCEPTION 'material drop audit row missing';
    END IF;
    PERFORM pg_temp.expect_equipment_error(p,'{"action":"discard_material","affinity":"gas","grade":"raw","quantity":4}','insufficient_materials');
    PERFORM pg_temp.expect_equipment_error(p,'{"action":"discard_material","affinity":"gas","grade":"raw","quantity":0}','invalid_quantity');

    INSERT INTO public.equipment_instances(player_profile_id,definition_id,slot,effect_id,strength)
    SELECT p,definition_id,slot,effect_a,1 FROM public.equipment_definitions WHERE definition_id='apprentices_cap'
    RETURNING instance_id INTO hat;
    INSERT INTO public.equipment_instances(player_profile_id,definition_id,slot,effect_id,strength,equipped)
    SELECT p,definition_id,slot,effect_a,1,true FROM public.equipment_definitions WHERE definition_id='apprentices_cap'
    RETURNING instance_id INTO worn;
    INSERT INTO public.equipment_instances(player_profile_id,definition_id,slot,effect_id,strength,asset_address,asset_wallet_address)
    SELECT p,definition_id,slot,effect_a,1,repeat('6',32),repeat('7',32) FROM public.equipment_definitions WHERE definition_id='apprentices_cap'
    RETURNING instance_id INTO minted;
    INSERT INTO public.equipment_instances(player_profile_id,definition_id,slot,effect_id,strength,locked_until)
    SELECT p,definition_id,slot,effect_a,1,now()+interval '1 day' FROM public.equipment_definitions WHERE definition_id='apprentices_cap'
    RETURNING instance_id INTO locked_hat;
    INSERT INTO public.equipment_instances(player_profile_id,definition_id,slot,effect_id,strength)
    SELECT p,definition_id,slot,effect_a,1 FROM public.equipment_definitions WHERE definition_id='apprentices_cap'
    RETURNING instance_id INTO editing_hat;
    INSERT INTO public.equipment_chain_operations(operation_id,player_profile_id,instance_id,wallet,cluster,slot,pool,removing,revision,next_modifiers)
    VALUES (gen_random_uuid(),p,editing_hat,repeat('7',32),'devnet',1,'test',false,1,'[]');
    INSERT INTO public.equipment_instances(player_profile_id,definition_id,slot,effect_id,strength,source_quest_id)
    VALUES (p,'tidebound_headband','head','favor',1,'fisher_ape_lucky_crayon')
    RETURNING instance_id INTO quest_hat;

    PERFORM pg_temp.expect_equipment_error(p,jsonb_build_object('action','discard','instance_id',worn),'item_equipped');
    PERFORM pg_temp.expect_equipment_error(p,jsonb_build_object('action','discard','instance_id',minted),'item_on_chain');
    PERFORM pg_temp.expect_equipment_error(p,jsonb_build_object('action','discard','instance_id',locked_hat),'item_locked');
    PERFORM pg_temp.expect_equipment_error(p,jsonb_build_object('action','discard','instance_id',editing_hat),'equipment_craft_pending');
    PERFORM pg_temp.expect_equipment_error(p,jsonb_build_object('action','discard','instance_id',quest_hat),'item_not_discardable');
    PERFORM pg_temp.expect_equipment_error(other,jsonb_build_object('action','discard','instance_id',hat),'item_not_owned');

    PERFORM public.equipment_command(p,gen_random_uuid(),jsonb_build_object('action','discard','instance_id',hat));
    IF EXISTS (SELECT 1 FROM public.equipment_instances WHERE instance_id=hat) THEN RAISE EXCEPTION 'the dropped wearable remains'; END IF;
    IF NOT EXISTS (SELECT 1 FROM public.profile_inventory_discards
                   WHERE player_profile_id=p AND kind='wearable' AND ref=hat::text AND snapshot->>'definition_id'='apprentices_cap') THEN
        RAISE EXCEPTION 'wearable drop audit snapshot missing';
    END IF;

    -- Nothing drops mid-battle ------------------------------------------------------------------------------
    INSERT INTO public.authoritative_pve_battles(battle_id,player_profile_id,start_command_id,status,battle_kind,seed,manifest_hash,config_hash,
        encounter_id,reward_tier,reward_config_version,reward_config_hash,expires_at,state_json)
    VALUES (battle,p,'test/discard','active','wild',1,'test','test','link1_grass','standard',1,repeat('0',64),now()+interval '1 hour',
        '{"targets":[]}');
    PERFORM pg_temp.expect_discard_error(p,'{"kind":"bag_item","item_id":"signal_scanner_i","quantity":1}','inventory_locked_during_battle');
    PERFORM pg_temp.expect_equipment_error(p,'{"action":"discard_material","affinity":"gas","grade":"raw","quantity":1}','equipment_locked_during_battle');

    RAISE NOTICE 'inventory_discard_v1: all assertions passed';
END
$test$;
ROLLBACK;
