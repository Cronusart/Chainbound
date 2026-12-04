-- The species register (Player Menu Database tab): which species each profile has seen and which it has filed
-- (caught), kept by the server so every device shows the same register.
--
-- Seen: a wild authoritative battle starting, one entry per target (state_json targets[].captureContext.speciesId).
-- Boss battles don't count; PvP never reaches this table.
-- Filed: a chainling arriving on the profile by any path (capture, starter, trade). Filing also counts as seeing.
-- Entries are never removed. Releasing a chainling keeps its species filed, so catching it again is not a first catch.
-- first_caught_chainling_id names the chainling that filed the species.
--
-- Both triggers ride hot inserts (battle start, every new chainling) and must never fail them: any error is logged
-- as a warning and the entry is skipped. Clients have no access; the profile_get_dex edge function (service role)
-- reads the register, and profile_get_stats reports its counts.

CREATE TABLE IF NOT EXISTS public.profile_species_dex (
    player_profile_id UUID NOT NULL REFERENCES public.player_profiles(player_profile_id) ON DELETE CASCADE,
    species_id TEXT NOT NULL CHECK (length(species_id) BETWEEN 1 AND 64 AND species_id = btrim(species_id)),
    first_seen_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    first_caught_at TIMESTAMPTZ,
    first_caught_chainling_id UUID,
    PRIMARY KEY (player_profile_id, species_id),
    CHECK (first_caught_at IS NULL OR first_caught_at >= first_seen_at)
);

ALTER TABLE public.profile_species_dex ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.profile_species_dex FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT, UPDATE ON public.profile_species_dex TO service_role;

-- Filed: every chainling insert. Caught at the chainling's creation time; the first filing wins.
CREATE OR REPLACE FUNCTION public.profile_species_dex_record_catch()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
DECLARE
    v_species TEXT := btrim(COALESCE(NEW.species_id, ''));
    v_at TIMESTAMPTZ := COALESCE(NEW.created_at, now());
BEGIN
    BEGIN
        INSERT INTO public.profile_species_dex AS dex
            (player_profile_id, species_id, first_seen_at, first_caught_at, first_caught_chainling_id)
        VALUES (NEW.player_profile_id, v_species, v_at, v_at, NEW.id)
        ON CONFLICT (player_profile_id, species_id) DO UPDATE
            SET first_caught_at = GREATEST(dex.first_seen_at, EXCLUDED.first_caught_at),
                first_caught_chainling_id = EXCLUDED.first_caught_chainling_id
            WHERE dex.first_caught_at IS NULL;
    EXCEPTION WHEN OTHERS THEN
        RAISE WARNING 'profile_species_dex: catch of "%" for profile % not recorded: %', v_species, NEW.player_profile_id, SQLERRM;
    END;
    RETURN NULL;
END;
$$;

-- Seen: wild battle starts only. Each target's species once; an existing entry keeps its first sighting.
CREATE OR REPLACE FUNCTION public.profile_species_dex_record_sighting()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
BEGIN
    IF NEW.battle_kind IS DISTINCT FROM 'wild' OR jsonb_typeof(NEW.state_json -> 'targets') IS DISTINCT FROM 'array' THEN
        RETURN NULL;
    END IF;

    BEGIN
        INSERT INTO public.profile_species_dex (player_profile_id, species_id, first_seen_at)
        SELECT DISTINCT NEW.player_profile_id, btrim(target -> 'captureContext' ->> 'speciesId'), COALESCE(NEW.started_at, now())
        FROM jsonb_array_elements(NEW.state_json -> 'targets') AS target
        WHERE jsonb_typeof(target) = 'object'
          AND btrim(COALESCE(target -> 'captureContext' ->> 'speciesId', '')) <> ''
        ON CONFLICT (player_profile_id, species_id) DO NOTHING;
    EXCEPTION WHEN OTHERS THEN
        RAISE WARNING 'profile_species_dex: sightings for battle % not recorded: %', NEW.battle_id, SQLERRM;
    END;
    RETURN NULL;
END;
$$;

DROP TRIGGER IF EXISTS profile_species_dex_catch ON public.chainlings;
CREATE TRIGGER profile_species_dex_catch
    AFTER INSERT ON public.chainlings
    FOR EACH ROW EXECUTE FUNCTION public.profile_species_dex_record_catch();

DROP TRIGGER IF EXISTS profile_species_dex_sighting ON public.authoritative_pve_battles;
CREATE TRIGGER profile_species_dex_sighting
    AFTER INSERT ON public.authoritative_pve_battles
    FOR EACH ROW EXECUTE FUNCTION public.profile_species_dex_record_sighting();

-- Backfill from what the server already knows: chainlings owned now, capture events that locked (which covers
-- chainlings since released) and wild battles already played. The earliest time wins everywhere, so running it again
-- changes nothing. Returns how many entries were written or moved earlier.
CREATE OR REPLACE FUNCTION public.profile_species_dex_backfill()
RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
DECLARE
    v_seen INT := 0;
    v_caught INT := 0;
BEGIN
    INSERT INTO public.profile_species_dex AS dex (player_profile_id, species_id, first_seen_at)
    SELECT b.player_profile_id, btrim(target -> 'captureContext' ->> 'speciesId'), min(b.started_at)
    FROM public.authoritative_pve_battles b
    CROSS JOIN LATERAL jsonb_array_elements(
        CASE WHEN jsonb_typeof(b.state_json -> 'targets') = 'array' THEN b.state_json -> 'targets' ELSE '[]'::jsonb END) AS target
    WHERE b.battle_kind = 'wild'
      AND jsonb_typeof(target) = 'object'
      AND length(btrim(COALESCE(target -> 'captureContext' ->> 'speciesId', ''))) BETWEEN 1 AND 64
      AND EXISTS (SELECT 1 FROM public.player_profiles p WHERE p.player_profile_id = b.player_profile_id)
    GROUP BY 1, 2
    ON CONFLICT (player_profile_id, species_id) DO UPDATE
        SET first_seen_at = EXCLUDED.first_seen_at
        WHERE EXCLUDED.first_seen_at < dex.first_seen_at
          AND (dex.first_caught_at IS NULL OR EXCLUDED.first_seen_at <= dex.first_caught_at);
    GET DIAGNOSTICS v_seen = ROW_COUNT;

    INSERT INTO public.profile_species_dex AS dex
        (player_profile_id, species_id, first_seen_at, first_caught_at, first_caught_chainling_id)
    SELECT DISTINCT ON (caught.player_profile_id, caught.species_id)
        caught.player_profile_id, caught.species_id, caught.caught_at, caught.caught_at, caught.chainling_id
    FROM (
        SELECT c.player_profile_id, btrim(c.species_id) AS species_id, c.created_at AS caught_at, c.id AS chainling_id
        FROM public.chainlings c
        UNION ALL
        SELECT e.player_profile_id, btrim(e.species_id), COALESCE(e.finalized_at, e.accepted_at, e.created_at), e.grant_chainling_id
        FROM public.profile_capture_events e
        WHERE e.outcome = 'locked'
    ) AS caught
    WHERE length(caught.species_id) BETWEEN 1 AND 64
      AND caught.caught_at IS NOT NULL
      AND EXISTS (SELECT 1 FROM public.player_profiles p WHERE p.player_profile_id = caught.player_profile_id)
    ORDER BY caught.player_profile_id, caught.species_id, caught.caught_at, caught.chainling_id
    ON CONFLICT (player_profile_id, species_id) DO UPDATE
        SET first_seen_at = LEAST(dex.first_seen_at, EXCLUDED.first_caught_at),
            first_caught_at = EXCLUDED.first_caught_at,
            first_caught_chainling_id = EXCLUDED.first_caught_chainling_id
        WHERE dex.first_caught_at IS NULL OR EXCLUDED.first_caught_at < dex.first_caught_at;
    GET DIAGNOSTICS v_caught = ROW_COUNT;

    RETURN jsonb_build_object('seen', v_seen, 'caught', v_caught);
END;
$$;

REVOKE ALL ON FUNCTION public.profile_species_dex_record_catch() FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION public.profile_species_dex_record_sighting() FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION public.profile_species_dex_backfill() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.profile_species_dex_backfill() TO service_role;

SELECT public.profile_species_dex_backfill();
