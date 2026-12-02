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

const uuid = /^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/i;
const actions = new Set([
  "state",
  "craft",
  "equip",
  "unequip",
  "pin_recipe",
  "claim_tutorial",
  "battle_drops",
  "discard",
  "discard_material",
]);
const expectedErrors = new Set([
  "request_conflict",
  "fieldwork_commission_retired",
  "workbench_locked",
  "unknown_recipe",
  "insufficient_materials",
  "equipment_locked_during_battle",
  "item_not_owned",
  "invalid_slot",
  "body_slot_locked",
  "item_locked",
  "lock_confirmation_required",
  "equipped_item_changed",
  "equipment_craft_pending",
  "active_bound_wallet_required",
  "item_equipped",
  "item_on_chain",
  "item_not_discardable",
  "invalid_quantity",
]);

serve(async (req: Request) => {
  const early = requirePost(req);
  if (early) return early;
  const body = await readJsonBody<JsonMap>(req);
  if (!body) return jsonResponse({ success: false, error: "invalid_json_body" }, 400);
  const action = str(body.action);
  const requestId = str(body.request_id);
  if (
    !uuid.test(str(body.player_profile_id)) || !actions.has(action) ||
    (action !== "state" && action !== "battle_drops" && !uuid.test(requestId))
  ) {
    return jsonResponse({ success: false, error: "invalid_equipment_command" }, 400);
  }
  const command: JsonMap = { action };
  if (action === "craft" || action === "pin_recipe") command.definition_id = str(body.definition_id);
  if (action === "equip") {
    if (!uuid.test(str(body.instance_id))) return jsonResponse({ success: false, error: "invalid_instance_id" }, 400);
    command.instance_id = str(body.instance_id);
    command.confirm_lock = body.confirm_lock === true;
  }
  if (action === "unequip") {
    if (!uuid.test(str(body.instance_id))) return jsonResponse({ success: false, error: "invalid_instance_id" }, 400);
    command.slot = str(body.slot);
    command.instance_id = str(body.instance_id);
  }
  // Permanent drops; equipment_command refuses equipped, locked, on-chain, quest-reward and mid-edit gear.
  if (action === "discard") {
    if (!uuid.test(str(body.instance_id))) return jsonResponse({ success: false, error: "invalid_instance_id" }, 400);
    command.instance_id = str(body.instance_id);
  }
  if (action === "discard_material") {
    const quantity = Number(body.quantity);
    if (!str(body.affinity) || !str(body.grade) || !Number.isInteger(quantity) || quantity < 1 || quantity > 999999) {
      return jsonResponse({ success: false, error: "invalid_material_discard" }, 400);
    }
    command.affinity = str(body.affinity);
    command.grade = str(body.grade);
    command.quantity = quantity;
  }
  try {
    const db = supabaseAdmin();
    const profile = await resolveAuthenticatedProfile(req, db, body);
    if (!profile) return jsonResponse({ success: false, error: "profile_not_found" }, 404);
    if (action === "battle_drops") {
      if (!uuid.test(str(body.battle_id))) return jsonResponse({ success: false, error: "invalid_battle_id" }, 400);
      const { data, error } = await db.from("equipment_battle_drops").select("receipt")
        .eq("player_profile_id", profile.player_profile_id).eq("battle_id", str(body.battle_id)).maybeSingle();
      if (error) throw error;
      return jsonResponse({
        success: true,
        player_profile_id: profile.player_profile_id,
        settled: !!data,
        receipt: data?.receipt ?? null,
      });
    }
    const { data, error } = await db.rpc("equipment_command", {
      p_profile_id: profile.player_profile_id,
      p_request_id: action === "state" ? null : requestId,
      p_command: command,
    });
    if (error && expectedErrors.has(error.message)) return jsonResponse({ success: false, error: error.message }, 409);
    if (error) throw error;
    const coreEnabled = Deno.env.get("CHAINBOUND_EQUIPMENT_CORE_ENABLED") === "true" &&
      Deno.env.get("CHAINBOUND_SOLANA_CLUSTER") === "devnet";
    return jsonResponse({ ...data, core_enabled: coreEnabled });
  } catch (error) {
    console.error("[profile_equipment]", error instanceof Error ? error.message : "equipment_service_failed");
    return jsonResponse({ success: false, error: "equipment_service_failed" }, 500);
  }
});
