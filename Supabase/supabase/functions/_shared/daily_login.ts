import { jsonResponse, readJsonBody, requirePost, resolveAuthenticatedProfile, supabaseAdmin, type JsonMap } from "./account_helpers.ts";

export function dailyLoginHandler(rpc: "profile_get_daily_login_status_tx" | "profile_claim_daily_login_tx") {
  return async (req: Request) => {
    const early = requirePost(req);
    if (early) return early;
    try {
      const body = await readJsonBody<JsonMap>(req);
      if (!body) return jsonResponse({ ok: false, error: "invalid_json_body" }, 400);
      const db = supabaseAdmin();
      const profile = await resolveAuthenticatedProfile(req, db, body);
      if (!profile) return jsonResponse({ ok: false, error: "profile_not_found" }, 403);
      const { data, error } = await db.rpc(rpc, { p_profile_id: profile.player_profile_id });
      if (error || !data) throw error ?? new Error("missing_result");
      return jsonResponse({ ...data, success: data.ok === true }, data.ok ? 200 : 409);
    } catch (error) {
      console.error(rpc, error);
      return jsonResponse({ ok: false, error: "daily_login_unavailable" }, 500);
    }
  };
}
