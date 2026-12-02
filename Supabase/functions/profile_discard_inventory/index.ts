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
import { buildItemInventoryPayload } from "../_shared/onchain_items.ts";

// Permanent drops of bag items and moves (materials and wearables go through profile_equipment). The rules live in
// profile_discard_inventory_tx; this function only shapes the command. A retry with the same request_id replays the
// first result.
const uuid = /^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/i;
const kinds = new Set(["bag_item", "move"]);
const expectedErrors = new Set([
  "request_conflict",
  "inventory_locked_during_battle",
  "unknown_item",
  "item_not_discardable",
  "item_not_in_inventory",
  "invalid_quantity",
  "item_equipped",
  "move_not_owned",
  "move_equipped",
  "move_locked",
  "move_on_chain",
  "move_bound",
  "move_stamp_pending",
]);

serve(async (req: Request) => {
  const early = requirePost(req);
  if (early) return early;
  const body = await readJsonBody<JsonMap>(req);
  if (!body) return jsonResponse({ success: false, error: "invalid_json_body" }, 400);

  const kind = str(body.kind);
  const requestId = str(body.request_id).toLowerCase();
  if (!kinds.has(kind) || !uuid.test(requestId)) {
    return jsonResponse({ success: false, error: "invalid_discard_command" }, 400);
  }

  const command: JsonMap = { kind };
  if (kind === "bag_item") {
    const quantity = Number(body.quantity);
    if (!str(body.item_id) || !Number.isInteger(quantity) || quantity < 1 || quantity > 999999) {
      return jsonResponse({ success: false, error: "invalid_discard_command" }, 400);
    }
    command.item_id = str(body.item_id);
    command.quantity = quantity;
  } else {
    if (!uuid.test(str(body.move_item_id))) {
      return jsonResponse({ success: false, error: "invalid_discard_command" }, 400);
    }
    command.move_item_id = str(body.move_item_id).toLowerCase();
  }

  try {
    const db = supabaseAdmin();
    const profile = await resolveAuthenticatedProfile(req, db, body);
    if (!profile) return jsonResponse({ success: false, error: "profile_not_found" }, 404);

    const { data, error } = await db.rpc("profile_discard_inventory_tx", {
      p_profile_id: profile.player_profile_id,
      p_request_id: requestId,
      p_command: command,
    });
    if (error && expectedErrors.has(error.message)) {
      return jsonResponse({ success: false, error: error.message }, 409);
    }
    if (error) throw error;

    const result = (data ?? {}) as JsonMap;
    const response: JsonMap = {
      success: true,
      player_profile_id: profile.player_profile_id,
      kind,
      replayed: result.replayed === true,
      result,
    };

    if (kind === "bag_item") {
      const { data: profileRow } = await db
        .from("player_profiles")
        .select("ram_balance")
        .eq("player_profile_id", profile.player_profile_id)
        .maybeSingle();
      const ramBalance = Number(profileRow?.ram_balance) || 0;
      const payload = await buildItemInventoryPayload(
        db,
        profile.player_profile_id,
        str(body.wallet_address) || str(body.wallet_public_key),
        ramBalance,
      );
      response.ram_balance = payload.ok ? payload.ram_balance : ramBalance;
      response.stacks = payload.ok ? payload.stacks : [];
      response.wallet_public_key = payload.ok ? payload.wallet_public_key : "";
      response.cluster = payload.ok ? payload.cluster : "devnet";
    }

    return jsonResponse(response);
  } catch (error) {
    console.error("[profile_discard_inventory]", error instanceof Error ? error.message : "discard_failed");
    return jsonResponse({ success: false, error: "profile_discard_inventory_failed" }, 500);
  }
});
