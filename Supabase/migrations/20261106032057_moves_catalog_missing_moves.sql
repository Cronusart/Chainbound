-- Add the Moves.csv moves that public.moves_catalog is missing.
--
-- move_items.move_id references moves_catalog(move_id), so every server path that creates a
-- move item (wild capture, Known roll and settlement, event Known grants, starters) fails with
-- a foreign key violation for these 30 moves. Examples: the bean_sip event grant, species
-- moves such as civet_beam and gecko_guard, and the refined_* line.
--
-- Tags are copied from Docs/Specs/Combat/Data/Moves.csv. No database function reads
-- moves_catalog.tags; profile_upgrade_move_item_tx only checks move_id and enabled. rarity
-- stays NULL like every existing row. Existing rows are left alone except extraction_hit,
-- which is now a damaging move and loses its stale PAS tag.

INSERT INTO public.moves_catalog (move_id, tags)
VALUES
    ('bean_sip', '["UTIL", "PRIO", "PRIOR", "HEAL", "NO_CANDY"]'::JSONB),
    ('blade_flurry', '["DMG", "MULTI"]'::JSONB),
    ('bulwark_blow', '["DMG", "STAT"]'::JSONB),
    ('chain_arc', '["DMG", "AOE"]'::JSONB),
    ('civet_beam', '["DMG", "AOE", "NO_CANDY"]'::JSONB),
    ('cryo_ray', '["DMG"]'::JSONB),
    ('deep_sustain', '["PAS"]'::JSONB),
    ('fork_spray', '["DMG", "AOE"]'::JSONB),
    ('fox_feint', '["UTIL", "TRIG"]'::JSONB),
    ('gas_bump', '["DMG"]'::JSONB),
    ('gecko_guard', '["PAS", "TRIG"]'::JSONB),
    ('grind_tax', '["DMG", "AOE", "MULTI", "NO_CANDY", "BOSS_ONLY"]'::JSONB),
    ('guardbreaker_combo', '["DMG", "MULTI"]'::JSONB),
    ('hammer_sync', '["DMG"]'::JSONB),
    ('kindling', '["PAS", "TRIG"]'::JSONB),
    ('low_ap_burst', '["PAS", "TRIG"]'::JSONB),
    ('overdraw_snipe', '["DMG"]'::JSONB),
    ('pack_rally', '["SUP"]'::JSONB),
    ('packet_skim', '["UTIL", "APMAN"]'::JSONB),
    ('quick_lunge', '["DMG", "PRIO", "PRIOR"]'::JSONB),
    ('refined_barrage', '["DMG", "MULTI", "AOE"]'::JSONB),
    ('refined_blast', '["DMG", "AOE"]'::JSONB),
    ('refined_shot', '["DMG"]'::JSONB),
    ('refined_slam', '["DMG"]'::JSONB),
    ('refined_striker', '["DMG"]'::JSONB),
    ('refined_thrust', '["DMG"]'::JSONB),
    ('refined_volley', '["DMG", "AOE"]'::JSONB),
    ('seam_cut', '["DMG", "TRIG"]'::JSONB),
    ('split_volley', '["DMG", "MULTI", "AOE"]'::JSONB),
    ('uplink', '["PAS", "APMAN"]'::JSONB)
ON CONFLICT (move_id) DO NOTHING;

UPDATE public.moves_catalog
   SET tags = '["DMG"]'::JSONB
 WHERE move_id = 'extraction_hit'
   AND tags ? 'PAS';
