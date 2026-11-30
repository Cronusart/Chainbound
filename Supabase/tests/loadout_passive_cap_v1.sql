-- Server passive equip cap (20261106012339_loadout_passive_cap_catalog).
-- Max 2 passives per Chainling at every rebirth level; the passive set mirrors
-- Docs/Specs/Combat/Data/Moves.csv (Category = Passive).
BEGIN;

SELECT plan(16);

SELECT ok(
    to_regprocedure('public.combat_is_passive_move(text)') IS NOT NULL,
    'passive catalog helper exists'
);

SELECT is(
    (SELECT provolatile::TEXT FROM pg_proc WHERE oid = 'public.combat_is_passive_move(text)'::regprocedure),
    'i',
    'passive catalog helper is immutable'
);

SELECT ok(
    NOT has_function_privilege('authenticated', 'public.combat_is_passive_move(text)', 'EXECUTE'),
    'passive catalog helper remains an internal database helper'
);

SELECT ok(
    public.combat_is_passive_move('deep_sustain')
        AND public.combat_is_passive_move('kindling')
        AND public.combat_is_passive_move('low_ap_burst')
        AND public.combat_is_passive_move('uplink'),
    'passives missing from the old list count toward the cap'
);

SELECT ok(
    NOT public.combat_is_passive_move('extraction_hit'),
    'extraction_hit is a damaging move and does not count as a passive'
);

SELECT ok(
    public.combat_is_passive_move('  Gecko_Guard '),
    'passive lookup normalizes case and whitespace like the equip path'
);

SELECT ok(
    NOT public.combat_is_passive_move(NULL) AND NOT public.combat_is_passive_move('baseline_striker'),
    'NULL and non-passive moves are not passives'
);

SELECT unalike(
    pg_get_functiondef('public.profile_set_loadout_atomic(uuid,uuid,integer,uuid)'::regprocedure),
    '%extraction_hit%',
    'atomic loadout mutation no longer carries an inline passive list'
);

SELECT ok(
    NOT has_function_privilege('authenticated', 'public.profile_set_loadout_atomic(uuid,uuid,integer,uuid)', 'EXECUTE'),
    'authenticated callers still cannot bypass the loadout Edge service'
);

-- Behaviour. moves_catalog may predate these moves, so seed the rows the fixture needs.
INSERT INTO public.moves_catalog(move_id, tags)
VALUES
    ('on_crit_bonus', '["PAS"]'),
    ('sustain_regen', '["PAS"]'),
    ('kindling', '["PAS"]'),
    ('uplink', '["PAS"]'),
    ('extraction_hit', '["DMG"]')
ON CONFLICT (move_id) DO NOTHING;

INSERT INTO public.player_profiles(player_profile_id)
VALUES ('46000000-0000-4000-8000-000000000001');

INSERT INTO public.chainlings(id, player_profile_id, species_id)
VALUES
    ('46000000-0000-4100-8000-000000000001', '46000000-0000-4000-8000-000000000001', 'test_species'),
    ('46000000-0000-4100-8000-000000000002', '46000000-0000-4000-8000-000000000001', 'test_species');

INSERT INTO public.move_items(id, player_profile_id, move_id, tier, source)
VALUES
    ('46000000-0000-4200-8000-000000000001', '46000000-0000-4000-8000-000000000001', 'on_crit_bonus', 'ordinal', 'test'),
    ('46000000-0000-4200-8000-000000000002', '46000000-0000-4000-8000-000000000001', 'sustain_regen', 'ordinal', 'test'),
    ('46000000-0000-4200-8000-000000000003', '46000000-0000-4000-8000-000000000001', 'kindling', 'ordinal', 'test'),
    ('46000000-0000-4200-8000-000000000004', '46000000-0000-4000-8000-000000000001', 'extraction_hit', 'ordinal', 'test'),
    ('46000000-0000-4200-8000-000000000005', '46000000-0000-4000-8000-000000000001', 'extraction_hit', 'ordinal', 'test'),
    ('46000000-0000-4200-8000-000000000006', '46000000-0000-4000-8000-000000000001', 'on_crit_bonus', 'ordinal', 'test'),
    ('46000000-0000-4200-8000-000000000007', '46000000-0000-4000-8000-000000000001', 'uplink', 'ordinal', 'test');

CREATE FUNCTION pg_temp.equip(p_chainling TEXT, p_slot INTEGER, p_item TEXT) RETURNS JSONB LANGUAGE sql AS $$
    SELECT public.profile_set_loadout_atomic(
        '46000000-0000-4000-8000-000000000001', p_chainling::UUID, p_slot, p_item::UUID);
$$;

-- Chainling 1: two passives, then a third passive that the old list did not know about.
SELECT is(pg_temp.equip('46000000-0000-4100-8000-000000000001', 0, '46000000-0000-4200-8000-000000000001')->>'success',
          'true', 'first passive equips');
SELECT is(pg_temp.equip('46000000-0000-4100-8000-000000000001', 1, '46000000-0000-4200-8000-000000000002')->>'success',
          'true', 'second passive equips');
SELECT is(pg_temp.equip('46000000-0000-4100-8000-000000000001', 2, '46000000-0000-4200-8000-000000000003')->>'error',
          'passive_cap_exceeded', 'kindling as a third passive is rejected');
SELECT is(pg_temp.equip('46000000-0000-4100-8000-000000000001', 2, '46000000-0000-4200-8000-000000000004')->>'success',
          'true', 'extraction_hit still equips next to two passives');

-- Chainling 2: extraction_hit does not use up a passive slot.
SELECT is(pg_temp.equip('46000000-0000-4100-8000-000000000002', 0, '46000000-0000-4200-8000-000000000005')->>'success',
          'true', 'extraction_hit equips first');
SELECT is(pg_temp.equip('46000000-0000-4100-8000-000000000002', 1, '46000000-0000-4200-8000-000000000006')->>'success',
          'true', 'first passive equips next to extraction_hit');
SELECT is(pg_temp.equip('46000000-0000-4100-8000-000000000002', 2, '46000000-0000-4200-8000-000000000007')->>'success',
          'true', 'second passive equips because extraction_hit is not counted');

SELECT * FROM finish();

ROLLBACK;
