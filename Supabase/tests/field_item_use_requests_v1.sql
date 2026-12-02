-- Field item use requests (migration 20261130010000). Run against a disposable database with every migration
-- applied. Synthetic profiles only; the transaction rolls back.
BEGIN;
DO $test$
DECLARE
    p uuid := gen_random_uuid();
    other uuid := gen_random_uuid();
    hurt uuid := gen_random_uuid();
    fainted_even uuid := gen_random_uuid();
    fainted_odd uuid := gen_random_uuid();
    first_result jsonb;
    replay jsonb;
    max_even int;
    max_odd int;
    revived int;
BEGIN
    INSERT INTO public.player_profiles(player_profile_id,platform_origin,last_platform_seen)
    VALUES (p,'test','test'),(other,'test','test');

    IF has_table_privilege('authenticated','public.profile_item_use_requests','SELECT') OR
       has_function_privilege('authenticated','public.profile_use_field_item_tx(uuid,text,uuid,text)','EXECUTE') THEN
        RAISE EXCEPTION 'clients can reach field item internals';
    END IF;

    -- A hurt Chainling, and two fainted ones whose max HP differ in parity (IV 0 is added to max HP).
    INSERT INTO public.chainlings(id,player_profile_id,species_id,current_hp,ivs) VALUES
        (hurt,p,'cinislug',1,'[0,0,0,0,0,0]'),
        (fainted_even,p,'cinislug',0,'[0,0,0,0,0,0]'),
        (fainted_odd,p,'cinislug',0,'[1,0,0,0,0,0]');
    INSERT INTO public.chainbound_profile_item_stacks(player_profile_id,item_id,quantity)
    VALUES (p,'chainling_patch',1),(p,'chainling_reboot',2);

    -- The same key twice uses one item. The patch was the last unit, so the retry must replay, not fail.
    first_result := public.profile_use_field_item_tx(p,'chainling_patch',hurt,'test-use-1');
    IF (first_result->>'applied')::bool IS NOT TRUE THEN RAISE EXCEPTION 'first use failed: %', first_result; END IF;
    replay := public.profile_use_field_item_tx(p,'chainling_patch',hurt,'test-use-1');
    IF (replay->>'replayed')::bool IS NOT TRUE THEN RAISE EXCEPTION 'retry was not replayed: %', replay; END IF;
    IF replay->'hp_patches' IS DISTINCT FROM first_result->'hp_patches' THEN RAISE EXCEPTION 'replayed patches differ'; END IF;
    IF EXISTS (SELECT 1 FROM public.chainbound_profile_item_stacks WHERE player_profile_id=p AND item_id='chainling_patch') THEN
        RAISE EXCEPTION 'the single patch should be used exactly once';
    END IF;
    IF (SELECT current_hp FROM public.chainlings WHERE id=hurt) <> (first_result->'hp_patches'->0->>'current_hp')::int THEN
        RAISE EXCEPTION 'heal applied more than once';
    END IF;

    -- Reusing a key for another item or target is a conflict, and nothing is used.
    BEGIN
        PERFORM public.profile_use_field_item_tx(p,'chainling_reboot',fainted_even,'test-use-1');
        RAISE EXCEPTION 'conflict not detected';
    EXCEPTION WHEN raise_exception THEN IF SQLERRM <> 'request_conflict' THEN RAISE; END IF; END;
    IF (SELECT quantity FROM public.chainbound_profile_item_stacks WHERE player_profile_id=p AND item_id='chainling_reboot') <> 2 THEN
        RAISE EXCEPTION 'a conflicting request used an item';
    END IF;

    -- Keys belong to a profile: another profile's same key is its own request.
    BEGIN
        PERFORM public.profile_use_field_item_tx(other,'chainling_patch',NULL,'test-use-1');
        RAISE EXCEPTION 'another profile used an item it does not own';
    EXCEPTION WHEN raise_exception THEN IF SQLERRM <> 'item_not_in_inventory' THEN RAISE; END IF; END;

    -- Revive: half of max HP rounded half to even (double precision round() is half-even, like Mathf.RoundToInt),
    -- at least 1 and never above max HP.
    max_even := public.equipment_field_max_hp('cinislug','[0,0,0,0,0,0]'::jsonb,0,'[0,0,0,0,0,0]'::jsonb);
    max_odd := public.equipment_field_max_hp('cinislug','[1,0,0,0,0,0]'::jsonb,0,'[0,0,0,0,0,0]'::jsonb);
    IF max_even % 2 = max_odd % 2 THEN RAISE EXCEPTION 'fixture parity: % and %', max_even, max_odd; END IF;

    PERFORM public.profile_use_field_item_tx(p,'chainling_reboot',fainted_even,'test-revive-even');
    revived := (SELECT current_hp FROM public.chainlings WHERE id=fainted_even);
    IF revived <> least(max_even, greatest(1, round((max_even * 0.5)::double precision)::int)) THEN
        RAISE EXCEPTION 'revive with max % gave %', max_even, revived;
    END IF;

    PERFORM public.profile_use_field_item_tx(p,'chainling_reboot',fainted_odd,'test-revive-odd');
    revived := (SELECT current_hp FROM public.chainlings WHERE id=fainted_odd);
    IF revived <> least(max_odd, greatest(1, round((max_odd * 0.5)::double precision)::int)) THEN
        RAISE EXCEPTION 'revive with max % gave %', max_odd, revived;
    END IF;

    -- System Flush is described as the heal it is.
    IF (SELECT description FROM public.chainbound_item_catalog WHERE item_id='system_flush') ILIKE '%status%' THEN
        RAISE EXCEPTION 'System Flush still promises to clear statuses';
    END IF;

    RAISE NOTICE 'field_item_use_requests_v1: all assertions passed';
END
$test$;
ROLLBACK;
