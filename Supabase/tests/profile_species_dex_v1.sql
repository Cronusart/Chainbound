-- Species register (migration 20261202220000). Run against a disposable database with every migration applied.
-- Synthetic profiles only; the transaction rolls back.
BEGIN;

-- Battles go in already ended (abandoned): a profile may hold only one active battle at a time.
CREATE FUNCTION pg_temp.start_battle(p uuid, kind text, targets jsonb, started timestamptz DEFAULT now()) RETURNS uuid
LANGUAGE plpgsql AS $$
DECLARE
    b uuid := gen_random_uuid();
BEGIN
    INSERT INTO public.authoritative_pve_battles(battle_id,player_profile_id,start_command_id,status,battle_kind,seed,manifest_hash,config_hash,
        encounter_id,reward_tier,reward_config_version,reward_config_hash,expires_at,started_at,state_json)
    VALUES (b,p,'test/dex/' || b,'abandoned',kind,1,'test','test','link1_grass','standard',1,repeat('0',64),now()+interval '1 hour',
        started,jsonb_build_object('targets',targets));
    RETURN b;
END $$;

CREATE FUNCTION pg_temp.target(species text) RETURNS jsonb
LANGUAGE sql AS $$
    SELECT jsonb_build_object('targetId','t-' || species,'displayName',species,
        'captureContext',jsonb_build_object('speciesId',species,'zoneId','link1_grass'))
$$;

CREATE FUNCTION pg_temp.entry(p uuid, species text) RETURNS public.profile_species_dex
LANGUAGE sql AS $$
    SELECT * FROM public.profile_species_dex WHERE player_profile_id = p AND species_id = species
$$;

CREATE FUNCTION pg_temp.register_hash() RETURNS text
LANGUAGE sql AS $$
    SELECT md5(COALESCE(string_agg(concat_ws('|',player_profile_id,species_id,first_seen_at,first_caught_at,first_caught_chainling_id),
        ';' ORDER BY player_profile_id,species_id),'')) FROM public.profile_species_dex
$$;

DO $test$
DECLARE
    p uuid := gen_random_uuid();
    other uuid := gen_random_uuid();
    first_ling uuid := gen_random_uuid();
    second_ling uuid := gen_random_uuid();
    starter uuid := gen_random_uuid();
    old_ling uuid := gen_random_uuid();
    released uuid := gen_random_uuid();
    seen_at timestamptz := date_trunc('second',now()) - interval '5 days';
    released_at timestamptz := date_trunc('second',now()) - interval '3 days';
    caught_at timestamptz := date_trunc('second',now()) - interval '2 days';
    e public.profile_species_dex;
    result jsonb;
    hash_before text;
BEGIN
    INSERT INTO public.player_profiles(player_profile_id,platform_origin,last_platform_seen)
    VALUES (p,'test','test'),(other,'test','test');

    -- No client access ----------------------------------------------------------------------------------------------
    IF has_table_privilege('authenticated','public.profile_species_dex','SELECT') OR
       has_table_privilege('authenticated','public.profile_species_dex','INSERT') OR
       has_table_privilege('anon','public.profile_species_dex','SELECT') OR
       has_function_privilege('authenticated','public.profile_species_dex_backfill()','EXECUTE') OR
       has_function_privilege('anon','public.profile_species_dex_backfill()','EXECUTE') THEN
        RAISE EXCEPTION 'clients can reach the species register';
    END IF;
    IF NOT (SELECT relrowsecurity FROM pg_class WHERE oid = 'public.profile_species_dex'::regclass) THEN
        RAISE EXCEPTION 'RLS is off on profile_species_dex';
    END IF;

    -- Seen: wild battles only, each species once ------------------------------------------------------------------
    PERFORM pg_temp.start_battle(p,'wild',jsonb_build_array(pg_temp.target('cinislug'),pg_temp.target('keyper'),pg_temp.target('cinislug')));
    PERFORM pg_temp.start_battle(p,'boss',jsonb_build_array(pg_temp.target('humpacked')));
    PERFORM pg_temp.start_battle(p,'trainer',jsonb_build_array(pg_temp.target('driftmoth')));
    PERFORM pg_temp.start_battle(p,'scripted',jsonb_build_array(pg_temp.target('driftmoth')));
    IF (SELECT array_agg(species_id ORDER BY species_id) FROM public.profile_species_dex WHERE player_profile_id = p)
        IS DISTINCT FROM ARRAY['cinislug','keyper'] THEN
        RAISE EXCEPTION 'expected cinislug and keyper seen, got %',
            (SELECT array_agg(species_id ORDER BY species_id) FROM public.profile_species_dex WHERE player_profile_id = p);
    END IF;
    e := pg_temp.entry(p,'cinislug');
    IF e.first_caught_at IS NOT NULL OR e.first_caught_chainling_id IS NOT NULL THEN
        RAISE EXCEPTION 'a sighting filed cinislug: %', to_jsonb(e);
    END IF;

    -- Odd battle states still start, and add nothing
    PERFORM pg_temp.start_battle(p,'wild','{"not":"an array"}'::jsonb);
    PERFORM pg_temp.start_battle(p,'wild',jsonb_build_array('"just text"'::jsonb,jsonb_build_object('captureContext','nope'),
        jsonb_build_object('captureContext',jsonb_build_object('speciesId','   ')),jsonb_build_object('displayName','no context')));
    PERFORM pg_temp.start_battle(p,'wild',jsonb_build_array(pg_temp.target(repeat('x',80))));
    IF (SELECT count(*) FROM public.profile_species_dex WHERE player_profile_id = p) <> 2 THEN
        RAISE EXCEPTION 'odd battle targets added entries';
    END IF;

    -- Filed: a chainling arriving, first catch only ----------------------------------------------------------------
    INSERT INTO public.chainlings(id,player_profile_id,species_id) VALUES (first_ling,p,'cinislug');
    e := pg_temp.entry(p,'cinislug');
    IF e.first_caught_at IS NULL OR e.first_caught_chainling_id IS DISTINCT FROM first_ling OR e.first_caught_at < e.first_seen_at THEN
        RAISE EXCEPTION 'cinislug not filed by its first chainling: %', to_jsonb(e);
    END IF;

    -- Released and caught again: still the first catch
    DELETE FROM public.chainlings WHERE id = first_ling;
    INSERT INTO public.chainlings(id,player_profile_id,species_id) VALUES (second_ling,p,'cinislug');
    IF (pg_temp.entry(p,'cinislug')).first_caught_chainling_id IS DISTINCT FROM first_ling THEN
        RAISE EXCEPTION 'a recapture after release counted as a first catch';
    END IF;

    -- A starter (never seen in the wild) is seen and filed together
    INSERT INTO public.chainlings(id,player_profile_id,species_id) VALUES (starter,p,'glimmerling');
    e := pg_temp.entry(p,'glimmerling');
    IF e.first_caught_chainling_id IS DISTINCT FROM starter OR e.first_seen_at IS DISTINCT FROM e.first_caught_at THEN
        RAISE EXCEPTION 'starter not filed: %', to_jsonb(e);
    END IF;

    -- A chainling the register can't take still arrives
    INSERT INTO public.chainlings(player_profile_id,species_id) VALUES (p,repeat('y',80));
    IF EXISTS (SELECT 1 FROM public.profile_species_dex WHERE player_profile_id = p AND length(species_id) > 64) THEN
        RAISE EXCEPTION 'over-long species id filed';
    END IF;
    IF (SELECT count(*) FROM public.chainlings WHERE player_profile_id = p) <> 3 THEN
        RAISE EXCEPTION 'a chainling insert was lost';
    END IF;

    -- Nothing reaches another profile
    IF EXISTS (SELECT 1 FROM public.profile_species_dex WHERE player_profile_id = other) THEN
        RAISE EXCEPTION 'another profile got entries';
    END IF;

    -- Backfill: what the server knew before the register ----------------------------------------------------------
    -- other: a wild battle 5 days ago (keyper), a chainling caught 2 days ago (keyper), a capture 3 days ago whose
    -- chainling was released (driftmoth), and an escape (humpacked). The triggers file them as they go in, so their
    -- entries are removed to stand for rows that predate the register.
    PERFORM pg_temp.start_battle(other,'wild',jsonb_build_array(pg_temp.target('keyper')),seen_at);
    INSERT INTO public.chainlings(id,player_profile_id,species_id,created_at) VALUES (old_ling,other,'keyper',caught_at);
    INSERT INTO public.profile_capture_events(player_profile_id,idempotency_key,outcome,species_id,grant_chainling_id,finalized_at)
    VALUES (other,'test-dex-released','locked','driftmoth',released,released_at),
           (other,'test-dex-escaped','escaped','humpacked',NULL,released_at);
    DELETE FROM public.profile_species_dex WHERE player_profile_id = other;

    result := public.profile_species_dex_backfill();
    e := pg_temp.entry(other,'keyper');
    IF e.first_seen_at IS DISTINCT FROM seen_at OR e.first_caught_at IS DISTINCT FROM caught_at OR
       e.first_caught_chainling_id IS DISTINCT FROM old_ling THEN
        RAISE EXCEPTION 'keyper backfilled wrong: %', to_jsonb(e);
    END IF;
    e := pg_temp.entry(other,'driftmoth');
    IF e.first_seen_at IS DISTINCT FROM released_at OR e.first_caught_at IS DISTINCT FROM released_at OR
       e.first_caught_chainling_id IS DISTINCT FROM released THEN
        RAISE EXCEPTION 'released capture backfilled wrong: %', to_jsonb(e);
    END IF;
    IF (pg_temp.entry(other,'humpacked')).species_id IS NOT NULL THEN
        RAISE EXCEPTION 'an escape was filed';
    END IF;
    IF (result->>'seen')::int < 1 OR (result->>'caught')::int < 2 THEN
        RAISE EXCEPTION 'backfill reported %', result;
    END IF;

    -- p keeps its first catch (a later chainling of the same species doesn't replace it)
    IF (pg_temp.entry(p,'cinislug')).first_caught_chainling_id IS DISTINCT FROM first_ling THEN
        RAISE EXCEPTION 'backfill replaced the first catch';
    END IF;

    -- A second run changes nothing anywhere
    hash_before := pg_temp.register_hash();
    result := public.profile_species_dex_backfill();
    IF pg_temp.register_hash() <> hash_before OR (result->>'seen')::int <> 0 OR (result->>'caught')::int <> 0 THEN
        RAISE EXCEPTION 'a second backfill changed the register: %', result;
    END IF;

    RAISE NOTICE 'profile_species_dex_v1: all assertions passed';
END
$test$;
ROLLBACK;
