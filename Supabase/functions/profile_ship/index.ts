import { serve } from "https://deno.land/std@0.177.0/http/server.ts";
import { JsonMap, jsonResponse, readJsonBody, requirePost, resolveAuthenticatedProfile, str, supabaseAdmin } from "../_shared/account_helpers.ts";

serve(async (req: Request) => {
  const early = requirePost(req);
  if (early) return early;
  const body = await readJsonBody<JsonMap>(req);
  if (!body) return jsonResponse({ success: false, error: "invalid_json" }, 400);
  const db = supabaseAdmin();
  const profile = await resolveAuthenticatedProfile(req, db, body);
  if (!profile) return jsonResponse({ success: false, error: "profile_not_found" }, 404);
  const action = str(body.action);
  const requestId = str(body.request_id);
  if (action !== "state" && (!/^[a-f\d]{8}(?:-[a-f\d]{4}){3}-[a-f\d]{12}$/i.test(requestId) || !Number.isSafeInteger(body.revision))) {
    return jsonResponse({ success: false, error: "invalid_command" }, 400);
  }
  const command = { action, revision: body.revision, target: str(body.target), hull: str(body.hull), sail: str(body.sail), pennant: str(body.pennant) };
  const { data, error } = await db.rpc("ship_command", { p_profile_id: profile.player_profile_id, p_request_id: requestId || null, p_command: command });
  if (error) {
    const expected = /^ship_[a-z_]+$/.test(error.message);
    return jsonResponse({ success: false, error: expected ? error.message : "ship_service_unavailable" }, expected ? 409 : 500);
  }
  return jsonResponse(data);
});
