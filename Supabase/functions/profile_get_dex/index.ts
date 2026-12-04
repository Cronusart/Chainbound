import { serve } from "https://deno.land/std@0.177.0/http/server.ts";
import {
  JsonMap,
  jsonResponse,
  readJsonBody,
  requirePost,
  resolveAuthenticatedProfile,
  str,
  supabaseAdmin,
} from "../_shared/account_helpers.ts";

/** The caller's species register (migration 20261202220000): when each species was first seen and first filed. */
interface DexRow {
  species_id?: string | null;
  first_seen_at?: string | null;
  first_caught_at?: string | null;
}

serve(async (req: Request) => {
  const early = requirePost(req);
  if (early) return early;

  const body = await readJsonBody<JsonMap>(req);
  if (!body) return jsonResponse({ error: "Invalid JSON body" }, 400);

  const supabase = supabaseAdmin();

  try {
    // The JWT alone picks the profile; body ids are only consistency checks.
    const profile = await resolveAuthenticatedProfile(req, supabase, body);
    if (!profile) {
      return jsonResponse({ success: false, error: "profile_not_found" }, 404);
    }

    const { data, error } = await supabase
      .from("profile_species_dex")
      .select("species_id, first_seen_at, first_caught_at")
      .eq("player_profile_id", profile.player_profile_id)
      .order("first_seen_at", { ascending: true });
    if (error) throw error;

    const entries = ((data ?? []) as DexRow[])
      .map((row) => ({
        species_id: str(row.species_id),
        seen_at: str(row.first_seen_at),
        caught_at: str(row.first_caught_at),
      }))
      .filter((entry) => entry.species_id !== "");

    return jsonResponse({
      success: true,
      player_profile_id: profile.player_profile_id,
      entries,
      seen_count: entries.length,
      caught_count: entries.filter((entry) => entry.caught_at !== "").length,
    });
  } catch (error) {
    console.error("[profile_get_dex]", error);
    return jsonResponse({ success: false, error: "profile_get_dex_failed" }, 500);
  }
});
