-- Apply the equipment migration and its prerequisites to a disposable database.
-- Every assertion runs against the actual Postgres functions. This transaction
-- includes synthetic profiles and rolls back its fixture rows.
BEGIN;
DO $test$
DECLARE
    a uuid:=gen_random_uuid(); b uuid:=gen_random_uuid(); battle uuid:=gen_random_uuid();
    cmd uuid:=gen_random_uuid(); item uuid; bank uuid; result jsonb; first_result jsonb;
    reservation uuid:=gen_random_uuid(); clear_request uuid:=gen_random_uuid(); second_request uuid:=gen_random_uuid();
    wallet_a text:=repeat('2',32); asset text:=repeat('4',32); hold_id bigint; locked_result jsonb;
    gift uuid; craft_hat uuid; craft_body uuid; sewer_battle uuid:=gen_random_uuid(); repair_time timestamptz;
    base_roll int; better_roll int; saw_improvement bool:=false;
BEGIN
    INSERT INTO public.player_profiles(player_profile_id,platform_origin,last_platform_seen) VALUES(a,'test','test'),(b,'test','test');
    UPDATE public.battle_reward_settings SET mode='off',profile_allowlist='{}';
    IF (SELECT count(*) FROM public.equipment_definitions WHERE slot='head')<>10 OR
       (SELECT count(*) FROM public.equipment_definitions WHERE slot='body')<>10 THEN RAISE EXCEPTION 'catalog count'; END IF;
    -- Make every grade hit so profile attribution is exercised even on an unlucky run.
    UPDATE public.equipment_grades SET chance_bps=10000;
    IF has_function_privilege('authenticated','public.equipment_command(uuid,uuid,jsonb)','EXECUTE') OR
       has_table_privilege('authenticated','public.equipment_instances','UPDATE') THEN RAISE EXCEPTION 'direct inventory permission'; END IF;
    INSERT INTO public.authoritative_pve_battles(battle_id,player_profile_id,start_command_id,status,battle_kind,seed,manifest_hash,config_hash,
        encounter_id,reward_tier,reward_config_version,reward_config_hash,expires_at,state_json)
        VALUES(battle,a,'test/equipment','active','wild',1,'test','test','link1_grass','standard',1,repeat('0',64),now()+interval '1 hour',
        '{"targets":[{"targetId":"wild_0","isRemoved":true,"captureContext":{"speciesId":"cinislug","currentHp":0}},
                      {"targetId":"wild_1","isRemoved":true,"excludedFromDefeatLoot":true,"captureContext":{"speciesId":"kodiax","currentHp":0}}]}');
    UPDATE public.authoritative_pve_battles SET terminal_outcome='capture',terminal_at=now(),status='completed' WHERE battle_id=battle;
    SELECT receipt INTO result FROM public.equipment_battle_drops WHERE battle_id=battle;
    IF (result->>'eligible_defeats')::int IS DISTINCT FROM 1 THEN RAISE EXCEPTION 'expected exactly one KO'; END IF;
    IF jsonb_array_length(result->'materials')<>4 OR EXISTS(SELECT 1 FROM public.equipment_materials
       WHERE player_profile_id=a AND (affinity<>'burned' OR quantity<>1)) THEN RAISE EXCEPTION 'profile drop attribution'; END IF;
    UPDATE public.authoritative_pve_battles SET terminal_outcome='capture' WHERE battle_id=battle;
    IF (SELECT sum(quantity) FROM public.equipment_materials WHERE player_profile_id=a)<>4 THEN RAISE EXCEPTION 'replayed drops'; END IF;
    INSERT INTO public.equipment_workbench(player_profile_id,tutorial_claimed) VALUES(a,true)
    ON CONFLICT (player_profile_id) DO UPDATE SET tutorial_claimed=true;
    BEGIN
        PERFORM public.equipment_command(a,gen_random_uuid(),'{"action":"craft","definition_id":"tidebound_headband"}');
        RAISE EXCEPTION 'legacy tutorial unlocked crafting';
    EXCEPTION WHEN raise_exception THEN IF SQLERRM<>'workbench_locked' THEN RAISE; END IF; END;
    BEGIN
        PERFORM public.equipment_command(a,gen_random_uuid(),'{"action":"claim_tutorial"}');
        RAISE EXCEPTION 'first wild defeat still awarded a headband';
    EXCEPTION WHEN raise_exception THEN IF SQLERRM<>'fieldwork_commission_retired' THEN RAISE; END IF; END;
    IF has_function_privilege('authenticated','public.equipment_complete_luminarian_repair(uuid)','EXECUTE') THEN
        RAISE EXCEPTION 'repair must be written by the story service';
    END IF;
    BEGIN
        PERFORM public.equipment_complete_luminarian_repair(a);
        RAISE EXCEPTION 'repaired Luminarian before clearing the sewer';
    EXCEPTION WHEN raise_exception THEN IF SQLERRM<>'luminarian_requires_sewer_clear' THEN RAISE; END IF; END;
    result:=public.profile_apply_quest_reward_tx(a,'fisher_ape_lucky_crayon')->'equipment';
    gift:=(result->>'instance_id')::uuid;
    IF gift IS NULL OR result IS DISTINCT FROM (public.profile_apply_quest_reward_tx(a,'fisher_ape_lucky_crayon')->'equipment')
        OR public.equipment_quest_receipt(b,'fisher_ape_lucky_crayon')<>'{}' THEN RAISE EXCEPTION 'quest receipt ownership'; END IF;
    PERFORM public.equipment_command(a,gen_random_uuid(),jsonb_build_object('action','equip','instance_id',gift));
    IF public.equipment_active_effects(a)->>'favor' IS DISTINCT FROM '1' THEN
        RAISE EXCEPTION 'starter headband must grant exactly 1 Favor';
    END IF;
    UPDATE public.player_profiles SET bound_wallet_address=wallet_a WHERE player_profile_id=a;
    INSERT INTO public.profile_wallets(player_profile_id,wallet_public_key) VALUES(a,wallet_a);
    PERFORM public.equipment_command(a,gen_random_uuid(),jsonb_build_object('action','unequip','slot','head','instance_id',gift));
    BEGIN
        PERFORM public.equipment_prepare_chain(a,gen_random_uuid(),gift,wallet_a,'devnet',1,'training',false);
        RAISE EXCEPTION 'modifier craft opened before repair';
    EXCEPTION WHEN raise_exception THEN IF SQLERRM<>'workbench_locked' THEN RAISE; END IF; END;
    INSERT INTO public.authoritative_pve_battles(battle_id,player_profile_id,start_command_id,status,battle_kind,seed,manifest_hash,config_hash,
        encounter_id,expires_at,state_json) VALUES(sewer_battle,a,'test/sewer','completed','boss',1,'test','test',
        'sewer_clog_final',now()+interval '1 hour','{"defeatLootOutcome":"victory"}');
    IF (public.equipment_state(a)->>'workbench_unlocked')::boolean THEN RAISE EXCEPTION 'sewer clear alone unlocked crafting'; END IF;
    repair_time:=public.equipment_complete_luminarian_repair(a);
    IF repair_time IS NULL OR repair_time IS DISTINCT FROM public.equipment_complete_luminarian_repair(a)
        OR NOT (public.equipment_state(a)->>'workbench_unlocked')::boolean THEN RAISE EXCEPTION 'repair must unlock once'; END IF;
    PERFORM public.equipment_command(a,gen_random_uuid(),'{"action":"pin_recipe","definition_id":"deepcore_smock"}');
    IF public.equipment_state(a)->>'pinned_recipe_id' IS DISTINCT FROM 'deepcore_smock'
        OR public.equipment_state(b)->>'pinned_recipe_id' IS NOT NULL THEN RAISE EXCEPTION 'private recipe pin'; END IF;
    PERFORM public.equipment_command(a,gen_random_uuid(),'{"action":"pin_recipe","definition_id":""}');
    IF public.equipment_state(a)->>'pinned_recipe_id' IS NOT NULL THEN RAISE EXCEPTION 'recipe pin not cleared'; END IF;
    IF (public.equipment_state(b)->'items')<>'[]' OR (public.equipment_state(b)->'materials')<>'[]'
        OR (public.equipment_state(b)->>'workbench_unlocked')::boolean THEN RAISE EXCEPTION 'profile leak'; END IF;
    INSERT INTO public.equipment_instances(player_profile_id,definition_id,slot,effect_id,strength)
        VALUES(a,'salvage_foremans_helm','head','craftsmanship',16) RETURNING instance_id INTO craft_hat;
    INSERT INTO public.equipment_instances(player_profile_id,definition_id,slot,effect_id,strength)
        VALUES(a,'salvage_mesh_bib','body','craftsmanship',16) RETURNING instance_id INTO craft_body;
    PERFORM public.equipment_command(a,gen_random_uuid(),jsonb_build_object('action','equip','instance_id',craft_hat));
    PERFORM public.equipment_command(a,gen_random_uuid(),jsonb_build_object('action','equip','instance_id',craft_body));
    IF public.equipment_active_effects(a)->>'craftsmanship' IS DISTINCT FROM '25' THEN
        RAISE EXCEPTION 'craftsmanship must cap at 25 percent';
    END IF;
    FOR n IN 1..200 LOOP
        PERFORM setseed(n/201.0);
        base_roll:=public.equipment_roll_strength(b,'party_xp');
        PERFORM setseed(n/201.0);
        better_roll:=public.equipment_roll_strength(a,'party_xp');
        IF better_roll<base_roll OR better_roll>8 OR base_roll<4 THEN RAISE EXCEPTION 'craftsmanship roll out of range'; END IF;
        saw_improvement:=saw_improvement OR better_roll>base_roll;
    END LOOP;
    IF NOT saw_improvement THEN RAISE EXCEPTION 'craftsmanship never improved a roll'; END IF;
    DELETE FROM public.equipment_instances WHERE instance_id IN (craft_hat,craft_body);
    -- The reward-off battle RPC records the authority classification inside the state.
    INSERT INTO public.authoritative_pve_battles(battle_id,player_profile_id,start_command_id,status,battle_kind,seed,manifest_hash,config_hash,expires_at)
        VALUES(gen_random_uuid(),b,'test/no-ram','active','wild',1,'test','test',now()+interval '1 hour');
    UPDATE public.authoritative_pve_battles SET status='completed',state_json=
        '{"defeatLootOutcome":"victory","targets":[{"targetId":"t","isRemoved":true,"captureContext":{"speciesId":"keyper","currentHp":0}}]}'
        WHERE player_profile_id=b AND start_command_id='test/no-ram';
    IF (SELECT count(*) FROM public.equipment_materials WHERE player_profile_id=b AND affinity='encrypted' AND quantity=1)<>4
       THEN RAISE EXCEPTION 'wallet-free reward-off path'; END IF;
    INSERT INTO public.equipment_materials VALUES(a,'gas','raw',4),(a,'encrypted','raw',2);
    result:=public.equipment_command(a,cmd,'{"action":"craft","definition_id":"tidebound_headband"}');
    item:=(result#>>'{result,instance_id}')::uuid;
    IF item IS NULL OR jsonb_array_length(result->'items')<>2 THEN RAISE EXCEPTION 'craft result'; END IF;
    first_result:=result->'result';
    IF public.equipment_command(a,cmd,'{"action":"craft","definition_id":"tidebound_headband"}')->'result' IS DISTINCT FROM first_result THEN RAISE EXCEPTION 'receipt replay'; END IF;
    IF (SELECT quantity FROM public.equipment_materials WHERE player_profile_id=a AND affinity='gas' AND grade='raw')<>0 THEN RAISE EXCEPTION 'materials not spent exactly once'; END IF;
    INSERT INTO public.equipment_materials VALUES(b,'gas','raw',4);
    UPDATE public.equipment_materials SET quantity=4 WHERE player_profile_id=a AND affinity='gas' AND grade='raw';
    BEGIN
        PERFORM public.equipment_command(a,gen_random_uuid(),'{"action":"craft","definition_id":"tidebound_headband"}');
        RAISE EXCEPTION 'accepted incomplete bill';
    EXCEPTION WHEN raise_exception THEN IF SQLERRM<>'insufficient_materials' THEN RAISE; END IF; END;
    IF (SELECT sum(quantity) FROM public.equipment_materials WHERE player_profile_id IN (a,b) AND affinity='gas' AND grade='raw')<>8
        THEN RAISE EXCEPTION 'partial craft consumed materials'; END IF;
    BEGIN
        PERFORM public.equipment_command(b,cmd,jsonb_build_object('action','equip','instance_id',item));
        RAISE EXCEPTION 'accepted foreign equipment';
    EXCEPTION WHEN raise_exception THEN IF SQLERRM<>'item_not_owned' THEN RAISE; END IF; END;
    INSERT INTO public.equipment_instances(player_profile_id,definition_id,slot,effect_id,strength)
        VALUES(a,'deepcore_smock','body','daily_ram_capacity',7) RETURNING instance_id INTO bank;
    BEGIN
        PERFORM public.equipment_command(a,gen_random_uuid(),jsonb_build_object('action','equip','instance_id',bank));
        RAISE EXCEPTION 'accepted unconfirmed commitment';
    EXCEPTION WHEN raise_exception THEN IF SQLERRM<>'lock_confirmation_required' THEN RAISE; END IF; END;
    PERFORM public.equipment_command(a,gen_random_uuid(),jsonb_build_object('action','equip','instance_id',bank,'confirm_lock',true));
    IF public.equipment_daily_capacity(a)<>107 OR public.equipment_daily_capacity(b)<>100 THEN RAISE EXCEPTION 'wrong capacity'; END IF;
    BEGIN
        PERFORM public.equipment_command(a,gen_random_uuid(),'{"action":"unequip","slot":"body"}');
        RAISE EXCEPTION 'accepted locked swap';
    EXCEPTION WHEN raise_exception THEN IF SQLERRM<>'body_slot_locked' THEN RAISE; END IF; END;
    PERFORM public.equipment_command(a,gen_random_uuid(),jsonb_build_object('action','equip','instance_id',item));
    IF (public.equipment_state(a)->>'player_profile_id')::uuid<>a OR jsonb_array_length(public.equipment_state(a)->'active_effects')=0
        THEN RAISE EXCEPTION 'equipped profile snapshot'; END IF;
    INSERT INTO public.hub_identities(supabase_user_id,player_profile_id,ugs_player_id) VALUES(gen_random_uuid(),a,'equipment-test-a');
    result:=public.hub_presence_card_service('equipment-test-a');
    IF result->>'head_equipment_id' IS DISTINCT FROM 'tidebound_headband' OR
       result->>'body_equipment_id' IS DISTINCT FROM 'deepcore_smock' OR result ?| array['materials','items','player_profile_id','picks']
       THEN RAISE EXCEPTION 'public outfit projection'; END IF;
    IF public.hub_presence_card_service('equipment-test-b')->>'head_equipment_id' IS NOT NULL THEN RAISE EXCEPTION 'foreign presence'; END IF;
    UPDATE public.equipment_instances SET locked_until=now()-interval '1 second' WHERE instance_id=bank;
    UPDATE public.equipment_workbench SET body_locked_until=now()-interval '1 second' WHERE player_profile_id=a;
    INSERT INTO public.ram_daily_earnings(player_profile_id,utc_day,earned) VALUES(a,(now() AT TIME ZONE 'UTC')::date,107)
    ON CONFLICT (player_profile_id,utc_day) DO UPDATE SET earned=excluded.earned;
    result:=public.equipment_state(a);
    IF (result->>'daily_capacity')::int<>100 OR (result->>'daily_earned')::int<>107 THEN RAISE EXCEPTION 'expiry must preserve ledger'; END IF;

    -- A second device can recover the same reservation from this profile. The
    -- privileged confirmation below stands in for a verified finalized receipt.
    UPDATE public.player_profiles SET bound_wallet_address=wallet_a,ram_balance=20 WHERE player_profile_id=a;
    PERFORM public.equipment_command(a,gen_random_uuid(),jsonb_build_object('action','unequip','slot','head','instance_id',item));
    INSERT INTO public.equipment_materials VALUES (a,'gas','refined',12),(a,'gas','pristine',3),(a,'gas','resonant',1);
    result:=public.equipment_prepare_chain(a,reservation,item,wallet_a,'devnet',1,'training',false);
    locked_result:=result#>'{operation,next_modifiers}';
    IF public.equipment_prepare_chain(a,reservation,item,wallet_a,'devnet',1,'training',false)#>'{operation,next_modifiers}' IS DISTINCT FROM locked_result
       OR (public.equipment_state(a)#>>'{pending_edits,0,request_id}')::uuid IS DISTINCT FROM reservation
       OR public.equipment_state(b)->'pending_edits'<>'[]' THEN RAISE EXCEPTION 'pending craft ownership or retry'; END IF;
    IF (SELECT quantity FROM public.equipment_materials WHERE player_profile_id=a AND affinity='gas' AND grade='refined')<>8
       THEN RAISE EXCEPTION 'duplicate modifier charge'; END IF;
    BEGIN
        PERFORM public.equipment_command(a,gen_random_uuid(),jsonb_build_object('action','equip','instance_id',item));
        RAISE EXCEPTION 'equipped reserved item';
    EXCEPTION WHEN raise_exception THEN IF SQLERRM<>'equipment_craft_pending' THEN RAISE; END IF; END;
    PERFORM public.equipment_confirm_chain(a,reservation,asset);
    PERFORM public.equipment_confirm_chain(a,reservation,asset);
    PERFORM public.equipment_prepare_chain(a,second_request,item,wallet_a,'devnet',2,'training',false);
    PERFORM public.equipment_confirm_chain(a,second_request,asset);
    IF NOT EXISTS(SELECT 1 FROM public.equipment_instances WHERE instance_id=item AND revision=2
        AND jsonb_array_length(modifiers)=2 AND modifiers->0->>'effect_id'<>modifiers->1->>'effect_id')
        THEN RAISE EXCEPTION 'modifier slots or duplicate effects'; END IF;
    UPDATE public.equipment_workbench SET picks=1 WHERE player_profile_id=a;
    INSERT INTO public.ram_ledger_operations(operation_id,player_profile_id,wallet_address,cluster,operation_kind,direction,amount)
        VALUES(gen_random_uuid(),a,wallet_a,'devnet','test_reserve','debit',10) RETURNING id INTO hold_id;
    INSERT INTO public.ram_ledger_reservations(operation_id,amount,expires_at) VALUES(hold_id,10,now()+interval '1 hour');
    BEGIN
        PERFORM public.equipment_prepare_chain(a,clear_request,item,wallet_a,'devnet',1,'',true);
        RAISE EXCEPTION 'spent reserved RAM';
    EXCEPTION WHEN raise_exception THEN IF SQLERRM<>'insufficient_ram' THEN RAISE; END IF; END;
    IF (public.equipment_state(a)->>'picks')::int<>1 THEN RAISE EXCEPTION 'failed clear consumed pick'; END IF;
    UPDATE public.ram_ledger_reservations SET state='released' WHERE operation_id=hold_id;
    PERFORM public.equipment_prepare_chain(a,clear_request,item,wallet_a,'devnet',1,'',true);
    PERFORM public.equipment_prepare_chain(a,clear_request,item,wallet_a,'devnet',1,'',true);
    PERFORM public.equipment_confirm_chain(a,clear_request,asset);
    IF NOT EXISTS(SELECT 1 FROM public.equipment_instances WHERE instance_id=item AND asset_address=asset AND revision=3
        AND jsonb_array_length(modifiers)=1 AND (modifiers->0->>'modifier_slot')::int=2)
       OR (public.equipment_state(a)->>'picks')::int<>0 OR (public.equipment_state(a)->>'ram_balance')::int<>5
       THEN RAISE EXCEPTION 'clear must charge once and retain NFT and adjacent modifier'; END IF;
    clear_request:=gen_random_uuid();
    UPDATE public.equipment_workbench SET picks=1 WHERE player_profile_id=a;
    UPDATE public.player_profiles SET ram_balance=15 WHERE player_profile_id=a;
    PERFORM public.equipment_prepare_chain(a,clear_request,item,wallet_a,'devnet',2,'',true);
    PERFORM public.equipment_confirm_chain(a,clear_request,asset);
    IF NOT EXISTS(SELECT 1 FROM public.equipment_instances WHERE instance_id=item AND asset_address=asset
        AND revision=4 AND modifiers='[]'::jsonb)
       THEN RAISE EXCEPTION 'clearing the last modifier must preserve the NFT'; END IF;
    PERFORM public.equipment_command(a,gen_random_uuid(),jsonb_build_object('action','equip','instance_id',item));
    UPDATE public.profile_wallets SET is_active=false,unlinked_at=now() WHERE player_profile_id=a;
    IF EXISTS(SELECT 1 FROM public.equipment_profile_items WHERE instance_id=item AND eligible)
       OR public.hub_presence_card_service('equipment-test-a')->>'head_equipment_id' IS NOT NULL
       OR NOT EXISTS(SELECT 1 FROM public.equipment_profile_items WHERE instance_id=bank AND eligible)
       OR public.equipment_active_effects(a)<>'{}'::jsonb
       THEN RAISE EXCEPTION 'unlinked NFT eligibility or wallet-free equipment'; END IF;
END $test$;
ROLLBACK;
