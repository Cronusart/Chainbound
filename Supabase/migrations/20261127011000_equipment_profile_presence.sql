-- The public presence card exposes equipped definitions only. The caller supplies a hub
-- identity and the server resolves its profile, just as it does for the display name.
ALTER FUNCTION public.hub_presence_card_service(text) RENAME TO hub_presence_card_without_wearables;
CREATE FUNCTION public.hub_presence_card_service(p_ugs_player_id text)
RETURNS jsonb LANGUAGE sql STABLE SECURITY DEFINER SET search_path = '' AS $$
    SELECT public.hub_presence_card_without_wearables(p_ugs_player_id) ||
           jsonb_build_object('head_equipment_id', max(i.definition_id) FILTER (WHERE i.slot = 'head'),
                              'body_equipment_id', max(i.definition_id) FILTER (WHERE i.slot = 'body'))
    FROM public.hub_identities h
    JOIN public.equipment_profile_items i ON i.player_profile_id = h.player_profile_id AND i.equipped AND i.eligible
    WHERE h.ugs_player_id = btrim(p_ugs_player_id)
$$;
REVOKE ALL ON FUNCTION public.hub_presence_card_service(text) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.hub_presence_card_service(text) TO service_role;
