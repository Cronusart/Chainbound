/**
 * PvP modes: what a queue is. A mode names the in-build ruleset that runs the battle (combat rules,
 * hashed on both phones) and the eligibility rules for who may enter (server data, no app update).
 * Authored as PvpModeDefinitionSO assets and exported to pvp_modes.generated.ts.
 */

import { EligibilityCatalog, EligibilityRule } from "./pvp_eligibility.ts";
import { PVP_CATALOG, PVP_MODES } from "./pvp_modes.generated.ts";
import { PVP_ROSTER_MAX } from "./pvp_rules.ts";

export const DEFAULT_MODE_ID = "casual";

export interface PvpModeDefinition {
  modeId: string;
  displayName: string;
  description: string;
  /** casual | ranked | cup | tournament. Only casual queues in P1. */
  kind: string;
  rulesetId: string;
  rosterMin: number;
  rosterMax: number;
  /** Unix seconds; 0 means no bound. */
  startsAtUnix: number;
  endsAtUnix: number;
  enabled: boolean;
  sortOrder: number;
  eligibility: EligibilityRule[];
}

export const QUEUEABLE_KINDS = ["casual", "cup"];

export function findMode(modeId: string, modes: readonly PvpModeDefinition[] = PVP_MODES): PvpModeDefinition | null {
  const id = (modeId || DEFAULT_MODE_ID).trim().toLowerCase();
  return modes.find((mode) => mode.modeId.toLowerCase() === id) ?? null;
}

export function modeIsOpen(mode: PvpModeDefinition, nowUnix: number): boolean {
  if (!mode.enabled) return false;
  if (mode.startsAtUnix > 0 && nowUnix < mode.startsAtUnix) return false;
  if (mode.endsAtUnix > 0 && nowUnix >= mode.endsAtUnix) return false;
  return true;
}

/** Roster bounds clamped to what the casual battle spine supports. */
export function rosterBounds(mode: PvpModeDefinition): { min: number; max: number } {
  const max = Math.max(1, Math.min(PVP_ROSTER_MAX, Math.trunc(mode.rosterMax) || PVP_ROSTER_MAX));
  const min = Math.max(1, Math.min(max, Math.trunc(mode.rosterMin) || 1));
  return { min, max };
}

/** Why a mode cannot take a queue entry right now, or null. */
export function modeQueueError(mode: PvpModeDefinition | null, rulesetId: string, nowUnix: number): string | null {
  if (!mode) return "mode_unknown";
  if (!QUEUEABLE_KINDS.includes(mode.kind)) return "mode_not_queueable";
  if (!modeIsOpen(mode, nowUnix)) return "mode_closed";
  if (!rulesetId || rulesetId !== mode.rulesetId) return "ruleset_rejected";
  return null;
}

/** Modes a client may list: enabled, not yet ended. Upcoming ones show with their start time. */
export function listedModes(nowUnix: number, modes: readonly PvpModeDefinition[] = PVP_MODES): PvpModeDefinition[] {
  return modes
    .filter((mode) => mode.enabled && QUEUEABLE_KINDS.includes(mode.kind))
    .filter((mode) => !(mode.endsAtUnix > 0 && nowUnix >= mode.endsAtUnix))
    .slice()
    .sort((a, b) => a.sortOrder - b.sortOrder || a.modeId.localeCompare(b.modeId));
}

/** Ordered, de-duplicated chainling ids from a request body; null when the shape is wrong. */
export function parseTeamIds(value: unknown): string[] | null {
  if (value === undefined || value === null || value === "") return [];
  if (!Array.isArray(value)) return null;
  const ids: string[] = [];
  for (const entry of value) {
    if (typeof entry !== "string") return null;
    const id = entry.trim().toLowerCase();
    if (!UUID.test(id)) return null;
    if (ids.includes(id)) return null;
    ids.push(id);
  }
  if (ids.length > PVP_ROSTER_MAX) return null;
  return ids;
}

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;

export function eligibilityCatalog(): EligibilityCatalog {
  return PVP_CATALOG;
}

export function nowUnixSeconds(): number {
  return Math.floor(Date.now() / 1000);
}
