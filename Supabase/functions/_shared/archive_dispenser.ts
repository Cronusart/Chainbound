import { SupabaseClient } from "https://esm.sh/@supabase/supabase-js@2";
import { VENDING_CONFIG } from "./vending_config.ts";

/** Canonical economy costs — shared with get_vending_config / ECONOMY_01. */
export const STAMP_RAM_COST = VENDING_CONFIG.stampRamCost;
export const BIND_RAM_COST = VENDING_CONFIG.bindRamCost;

/** Vending modifier rarity weights (ECONOMY_01 via shared vending_config). */
const MODIFIER_RARITY_WEIGHTS: Record<string, number> = {
  common: VENDING_CONFIG.rarityTierWeightsPercent[0] ?? 45,
  uncommon: VENDING_CONFIG.rarityTierWeightsPercent[1] ?? 30,
  rare: VENDING_CONFIG.rarityTierWeightsPercent[2] ?? 17.5,
  epic: VENDING_CONFIG.rarityTierWeightsPercent[3] ?? 5,
  legendary: VENDING_CONFIG.rarityTierWeightsPercent[4] ?? 2,
  mythic: VENDING_CONFIG.rarityTierWeightsPercent[5] ?? 0.5,
  event: 0.5,
};

const LEGACY_MODIFIER_POOL = [
  "2.1-a", "2.1-b", "2.1-c", "2.1-d", "2.1-e",
  "2.2-a", "2.2-b", "2.2-c", "2.2-d",
  "2.3-a", "2.3-b", "2.3-c", "2.3-d", "2.3-e",
  "6.4-a", "6.4-b", "6.4-c", "6.4-d", "6.4-e",
  "7.1-a", "7.1-b", "7.1-c",
];

interface ModifierRow {
  modifier_id: string;
  rarity: string | null;
  enabled: boolean | null;
}

export function resolveUpgradeCost(targetTier: string): number | null {
  const normalized = targetTier.trim().toLowerCase();
  if (normalized === "inscription" || normalized === "stamped" || normalized === "stamp") {
    return STAMP_RAM_COST;
  }
  if (normalized === "rune" || normalized === "bound" || normalized === "bind") {
    return BIND_RAM_COST;
  }
  return null;
}

export function normalizeTargetTier(value: string): "inscription" | "rune" | null {
  const normalized = value.trim().toLowerCase();
  if (normalized === "inscription" || normalized === "stamped" || normalized === "stamp") {
    return "inscription";
  }
  if (normalized === "rune" || normalized === "bound" || normalized === "bind") {
    return "rune";
  }
  return null;
}

export async function rollModifierId(
  supabase: SupabaseClient,
  exclude: Set<string> = new Set<string>(),
): Promise<string | null> {
  const { data, error } = await supabase
    .from("modifiers_catalog")
    .select("modifier_id, rarity, enabled")
    .eq("enabled", true);

  if (error) throw error;

  const rows = ((data ?? []) as ModifierRow[])
    .filter((row) => row.modifier_id && !exclude.has(row.modifier_id));

  if (rows.length === 0) {
    const fallback = LEGACY_MODIFIER_POOL.filter((id) => !exclude.has(id));
    if (fallback.length === 0) return null;
    const index = Math.floor(Math.random() * fallback.length);
    return fallback[index] ?? null;
  }

  const weighted: ModifierRow[] = [];
  for (const row of rows) {
    const rarity = (row.rarity ?? "common").trim().toLowerCase();
    const weight = MODIFIER_RARITY_WEIGHTS[rarity] ?? MODIFIER_RARITY_WEIGHTS.common;
    const copies = Math.max(1, Math.round(weight * 2));
    for (let i = 0; i < copies; i++) {
      weighted.push(row);
    }
  }

  const pick = weighted[Math.floor(Math.random() * weighted.length)];
  return pick?.modifier_id ?? null;
}

export async function resolveUpgradeModifiers(
  supabase: SupabaseClient,
  targetTier: "inscription" | "rune",
  sourceModifier1Id: string,
): Promise<{ modifier1_id: string; modifier2_id: string } | null> {
  if (targetTier === "inscription") {
    const modifier1 = await rollModifierId(supabase);
    if (!modifier1) return null;
    return { modifier1_id: modifier1, modifier2_id: "" };
  }

  const modifier1 = sourceModifier1Id.trim();
  if (!modifier1) return null;

  const exclude = new Set<string>([modifier1]);
  const modifier2 = await rollModifierId(supabase, exclude);
  if (!modifier2) return null;

  return { modifier1_id: modifier1, modifier2_id: modifier2 };
}
