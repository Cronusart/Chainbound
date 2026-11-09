-- Casual PvP: keep a server-side record of turns the edge function rejected (M0.3 B6).
-- Rejections used to be logged only on the client, so a server rule that went stale
-- (for example the old swap model) looked like a player problem. Service role only.

CREATE TABLE IF NOT EXISTS public.pvp_turn_rejections (
    rejection_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    match_id uuid NOT NULL REFERENCES public.pvp_matches (match_id) ON DELETE CASCADE,
    profile_id uuid NOT NULL REFERENCES public.player_profiles (player_profile_id) ON DELETE CASCADE,
    seat text NOT NULL CHECK (seat IN ('a', 'b')),
    turn_index integer NOT NULL CHECK (turn_index >= 1),
    reason text NOT NULL CHECK (char_length(reason) BETWEEN 1 AND 64),
    action_json jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_pvp_turn_rejections_match_turn
    ON public.pvp_turn_rejections (match_id, turn_index);

CREATE INDEX IF NOT EXISTS idx_pvp_turn_rejections_profile
    ON public.pvp_turn_rejections (profile_id, created_at DESC);

ALTER TABLE public.pvp_turn_rejections ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE public.pvp_turn_rejections FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT, DELETE ON TABLE public.pvp_turn_rejections TO service_role;
