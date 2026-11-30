BEGIN;
SELECT no_plan();
INSERT INTO public.player_profiles(player_profile_id, platform_origin, last_platform_seen)
VALUES ('45100000-0000-4000-8000-000000000001','test','test');
CREATE FUNCTION pg_temp.gift_id() RETURNS uuid LANGUAGE sql AS $$ SELECT '45100000-0000-4000-8000-000000000001'::uuid $$;
CREATE FUNCTION pg_temp.claim() RETURNS jsonb LANGUAGE sql AS $$ SELECT public.profile_claim_daily_login_tx(pg_temp.gift_id()) $$;
CREATE FUNCTION pg_temp.status() RETURNS jsonb LANGUAGE sql AS $$ SELECT public.profile_get_daily_login_status_tx(pg_temp.gift_id()) $$;
SELECT is(pg_temp.claim()->>'error','not_unlocked','locked before delivery');
INSERT INTO public.profile_quest_states(player_profile_id, quest_id, lifecycle, objective_progress)
VALUES(pg_temp.gift_id(),'coffee_and_beer','active','{"fetch_coffee":1}');
SELECT is(pg_temp.status()->>'can_claim','false','coffee alone is insufficient');
UPDATE public.profile_quest_states SET lifecycle='completed', resolution_id='delivered' WHERE player_profile_id=pg_temp.gift_id();
SELECT is(pg_temp.status()->>'can_claim','true','completed quest unlocks');
DELETE FROM public.profile_quest_states WHERE player_profile_id=pg_temp.gift_id();
UPDATE public.player_profiles SET progression_state='{"world.coffee.toby_delivery_accepted":true}' WHERE player_profile_id=pg_temp.gift_id();
SELECT is(pg_temp.status()->>'can_claim','true','flag alone unlocks');
INSERT INTO public.chainbound_profile_item_stacks(player_profile_id,item_id,quantity) VALUES(pg_temp.gift_id(),'signal_orb',99);
SELECT is(pg_temp.claim()->>'error','stack_full','full stack keeps the claim available');
SELECT is(pg_temp.status()->>'can_claim','true','full stack leaves no receipt');
UPDATE public.chainbound_profile_item_stacks SET quantity=98 WHERE player_profile_id=pg_temp.gift_id();
INSERT INTO public.ram_daily_earnings(player_profile_id,utc_day,earned) VALUES(pg_temp.gift_id(),(now() AT TIME ZONE 'UTC')::date,100);
SELECT is(pg_temp.claim()->>'already_claimed','false','first claim grants');
SELECT is(pg_temp.claim()->>'already_claimed','true','replayed claim');
SELECT is(pg_temp.status()->>'can_claim','false','both surfaces now spent');
SELECT is((pg_temp.status()->>'next_claim_at')::timestamptz,
    (((now() AT TIME ZONE 'UTC')::date + 1)::timestamp AT TIME ZONE 'UTC'),'next UTC midnight');
SELECT is((SELECT ram_balance FROM public.player_profiles WHERE player_profile_id=pg_temp.gift_id()),10::bigint,'exact RAM credit');
SELECT is((SELECT quantity::int FROM public.chainbound_profile_item_stacks WHERE player_profile_id=pg_temp.gift_id() AND item_id='signal_orb'),99,'one orb');
SELECT is((SELECT earned::int FROM public.ram_daily_earnings WHERE player_profile_id=pg_temp.gift_id()),100,'cap unaffected');
SELECT is((SELECT count(*) FROM public.profile_daily_login_claims WHERE player_profile_id=pg_temp.gift_id()),1::bigint,'one receipt');
SELECT is((SELECT count(*) FROM public.ram_ledger_operations WHERE player_profile_id=pg_temp.gift_id() AND operation_kind='daily_login' AND state='settled'),1::bigint,'one ledger credit');
SELECT ok((SELECT balanced FROM public.ram_v2_audit_service(NULL) WHERE player_profile_id=pg_temp.gift_id()),'balanced audit');
SELECT ok(NOT has_function_privilege('authenticated','public.profile_claim_daily_login_tx(uuid)','execute'),'no direct client execute');
-- Move the previous receipt to yesterday; the server clock still supplies today's key.
UPDATE public.profile_daily_login_claims SET utc_day=utc_day-1 WHERE player_profile_id=pg_temp.gift_id();
UPDATE public.profile_daily_login SET last_claim_utc_day=last_claim_utc_day-1 WHERE player_profile_id=pg_temp.gift_id();
UPDATE public.chainbound_profile_item_stacks SET quantity=97 WHERE player_profile_id=pg_temp.gift_id();
SELECT is(pg_temp.status()->>'can_claim','true','a previous UTC day leaves today available');
-- Use a second profile to exercise the balance guard after the item grant has executed.
INSERT INTO public.player_profiles(player_profile_id, platform_origin, last_platform_seen, ram_balance, progression_state)
VALUES ('45100000-0000-4000-8000-000000000003','test','test',4294967295,'{"world.coffee.toby_delivery_accepted":true}');
SELECT throws_ok($$SELECT public.profile_claim_daily_login_tx('45100000-0000-4000-8000-000000000003')$$,
                 'P0002',NULL,'balance overflow aborts the whole grant');
SELECT is((SELECT count(*) FROM public.profile_daily_login_claims WHERE player_profile_id='45100000-0000-4000-8000-000000000003'),0::bigint,'failed grant leaves no receipt');
SELECT is((SELECT count(*) FROM public.chainbound_profile_item_stacks WHERE player_profile_id='45100000-0000-4000-8000-000000000003'),0::bigint,'failed credit rolls back orb');
SELECT * FROM finish();
ROLLBACK;
