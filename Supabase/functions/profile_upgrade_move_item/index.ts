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
import {
  normalizeTargetTier,
  resolveUpgradeCost,
  resolveUpgradeModifiers,
} from "../_shared/archive_dispenser.ts";

interface SourceMoveRow {
  id: string;
  tier: string;
  modifier1_id: string | null;
}

serve(async (req: Request) => {
  const early = requirePost(req);
  if (early) return early;

  const body = await readJsonBody<JsonMap>(req);
  if (!body) return jsonResponse({ error: "Invalid JSON body" }, 400);

  const sourceMoveItemId = str(body.source_move_item_id);
  const targetTierInput = str(body.target_tier);
  const idempotencyKey = str(body.idempotency_key);

  if (!sourceMoveItemId) {
    return jsonResponse({ success: false, error: "source_move_item_id_required" }, 400);
  }

  if (!idempotencyKey) {
    return jsonResponse({ success: false, error: "idempotency_key_required" }, 400);
  }

  const targetTier = normalizeTargetTier(targetTierInput);
  if (!targetTier) {
    return jsonResponse({ success: false, error: "invalid_target_tier" }, 400);
  }

  const ramCost = resolveUpgradeCost(targetTierInput);
  if (ramCost == null) {
    return jsonResponse({ success: false, error: "invalid_target_tier" }, 400);
  }

  const supabase = supabaseAdmin();

  try {
    const profile = await resolveAuthenticatedProfile(req, supabase, body);
    if (!profile) {
      return jsonResponse({ success: false, error: "profile_not_found" }, 404);
    }

    const { data: sourceMove, error: sourceError } = await supabase
      .from("move_items")
      .select("id, tier, modifier1_id")
      .eq("id", sourceMoveItemId)
      .eq("player_profile_id", profile.player_profile_id)
      .maybeSingle();

    if (sourceError) throw sourceError;
    if (!sourceMove) {
      return jsonResponse({ success: false, error: "move_item_not_found_or_not_owned" }, 404);
    }

    const rolled = await resolveUpgradeModifiers(
      supabase,
      targetTier,
      String((sourceMove as SourceMoveRow).modifier1_id ?? ""),
    );

    if (!rolled) {
      return jsonResponse({ success: false, error: "modifier_roll_failed" }, 500);
    }

    const { data, error } = await supabase.rpc("profile_upgrade_move_item_tx", {
      p_profile_id: profile.player_profile_id,
      p_source_move_item_id: sourceMoveItemId,
      p_target_tier: targetTier,
      p_modifier1_id: rolled.modifier1_id,
      p_modifier2_id: rolled.modifier2_id,
      p_ram_cost: ramCost,
      p_idempotency_key: idempotencyKey,
    });

    if (error) {
      return jsonResponse({
        success: false,
        error: normalizeRpcError(error.message),
      }, 400);
    }

    const payload = (data ?? {}) as Record<string, unknown>;
    const resultTier = String(payload.target_tier ?? targetTier);

    return jsonResponse({
      success: true,
      player_profile_id: profile.player_profile_id,
      already_applied: payload.already_applied === true,
      move_item_id: String(payload.move_item_id ?? ""),
      move_id: String(payload.move_id ?? ""),
      target_tier: resultTier,
      player_tier: resultTier === "inscription" ? "stamped" : "bound",
      modifier1_id: String(payload.modifier1_id ?? rolled.modifier1_id),
      modifier2_id: String(payload.modifier2_id ?? rolled.modifier2_id),
      ram_balance: Number(payload.ram_balance ?? 0),
      ram_cost: ramCost,
    });
  } catch (error) {
    console.error("[profile_upgrade_move_item]", error);
    return jsonResponse({ success: false, error: "profile_upgrade_move_item_failed" }, 500);
  }
});

function normalizeRpcError(message: string): string {
  const normalized = (message ?? "").trim();
  if (!normalized) return "profile_upgrade_move_item_failed";
  if (normalized.includes("move_item_not_found_or_not_owned")) return "move_item_not_found_or_not_owned";
  if (normalized.includes("move_item_locked")) return "move_item_locked";
  if (normalized.includes("move_item_equipped")) return "move_item_equipped";
  if (normalized.includes("invalid_source_tier_for_stamp")) return "invalid_source_tier_for_stamp";
  if (normalized.includes("invalid_source_tier_for_bind")) return "invalid_source_tier_for_bind";
  if (normalized.includes("insufficient_ram")) return "insufficient_ram";
  if (normalized.includes("modifier1_not_in_catalog")) return "modifier1_not_in_catalog";
  if (normalized.includes("modifier2_not_in_catalog")) return "modifier2_not_in_catalog";
  if (normalized.includes("modifier2_must_differ")) return "modifier2_must_differ";
  if (normalized.includes("move_not_in_catalog")) return "move_not_in_catalog";
  return normalized;
}
