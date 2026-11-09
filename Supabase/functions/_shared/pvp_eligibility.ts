/**
 * PvP mode eligibility: who may enter a mode. Mirrors PvpEligibilityEvaluator.cs rule for rule;
 * testdata/pvp_eligibility_fixtures.json runs through both, so the client preview cannot drift.
 * Unknown fields or ops fail closed: a catalog newer than this code never lets a team through.
 */

export const RARITY_ORDER = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic"];

/** min/max of -1 mean unbounded. values is empty for range rules. */
export interface EligibilityRule {
  scope: string;
  field: string;
  op: string;
  values: string[];
  min: number;
  max: number;
}

export interface EligibilitySpecies {
  primaryType: string;
  secondaryType: string;
  baseStatTotal: number;
}

export interface EligibilityMove {
  category: string;
  rarity: string;
}

export interface EligibilityCatalog {
  species: Readonly<Record<string, EligibilitySpecies>>;
  moves: Readonly<Record<string, EligibilityMove>>;
}

export interface EligibilityChainling {
  speciesId: string;
  stars: number;
  rebirthCount: number;
  evolutionStage: number;
  moveIds: string[];
}

export interface EligibilityResult {
  eligible: boolean;
  reason: string;
  /** First failing chainling, or -1 for a team-level failure. */
  chainlingIndex: number;
  /** First failing rule, or -1 for roster size. */
  ruleIndex: number;
}

const PASS: EligibilityResult = { eligible: true, reason: "", chainlingIndex: -1, ruleIndex: -1 };

function fail(reason: string, chainlingIndex: number, ruleIndex: number): EligibilityResult {
  return { eligible: false, reason, chainlingIndex, ruleIndex };
}

/** Roster size first, then each rule in order. Chainling rules check members in roster order. */
export function evaluateTeam(
  rules: readonly EligibilityRule[],
  team: readonly EligibilityChainling[],
  catalog: EligibilityCatalog,
  rosterMin: number,
  rosterMax: number,
): EligibilityResult {
  const members = Array.isArray(team) ? team : [];
  if (members.length < Math.max(1, rosterMin) || members.length > rosterMax) return fail("team_size", -1, -1);

  const list = Array.isArray(rules) ? rules : [];
  for (let ruleIndex = 0; ruleIndex < list.length; ruleIndex++) {
    const rule = list[ruleIndex];
    if (rule?.scope === "team") {
      const reason = teamRuleError(rule, members);
      if (reason) return fail(reason, -1, ruleIndex);
      continue;
    }
    if (rule?.scope !== "chainling") return fail("rule_unsupported", -1, ruleIndex);
    for (let i = 0; i < members.length; i++) {
      const reason = chainlingRuleError(rule, members[i], catalog);
      if (reason) return fail(reason, i, ruleIndex);
    }
  }
  return PASS;
}

/** Chainling-scope rules only, for the team picker's per-chainling reason chips. */
export function evaluateChainling(
  rules: readonly EligibilityRule[],
  chainling: EligibilityChainling,
  catalog: EligibilityCatalog,
): EligibilityResult {
  const list = Array.isArray(rules) ? rules : [];
  for (let ruleIndex = 0; ruleIndex < list.length; ruleIndex++) {
    const rule = list[ruleIndex];
    if (rule?.scope === "team") continue;
    if (rule?.scope !== "chainling") return fail("rule_unsupported", 0, ruleIndex);
    const reason = chainlingRuleError(rule, chainling, catalog);
    if (reason) return fail(reason, 0, ruleIndex);
  }
  return PASS;
}

function teamRuleError(rule: EligibilityRule, members: readonly EligibilityChainling[]): string | null {
  if (rule.field === "unique_species" && rule.op === "is_true") {
    const seen = new Set<string>();
    for (const member of members) {
      const id = norm(member?.speciesId);
      if (seen.has(id)) return "duplicate_species";
      seen.add(id);
    }
    return null;
  }
  return "rule_unsupported";
}

function chainlingRuleError(
  rule: EligibilityRule,
  chainling: EligibilityChainling,
  catalog: EligibilityCatalog,
): string | null {
  const values = Array.isArray(rule.values) ? rule.values.map(norm) : [];
  switch (rule.field) {
    case "species":
      return setRule(rule.op, values, [norm(chainling?.speciesId)], "species_not_allowed");
    case "type": {
      const species = speciesFor(chainling, catalog);
      if (!species) return "species_unknown";
      const types = [norm(species.primaryType), norm(species.secondaryType)].filter((t) => t && t !== "none");
      return setRule(rule.op, values, types, "type_not_allowed");
    }
    case "stars":
      return rangeRule(rule, chainling?.stars, "stars_out_of_range");
    case "rebirth":
      return rangeRule(rule, chainling?.rebirthCount, "rebirth_out_of_range");
    case "evolution_stage":
      return rangeRule(rule, chainling?.evolutionStage, "evolution_stage_out_of_range");
    case "base_stat_total": {
      const species = speciesFor(chainling, catalog);
      if (!species) return "species_unknown";
      return rangeRule(rule, species.baseStatTotal, "base_stat_total_out_of_range");
    }
    case "move": {
      const moves = moveIds(chainling).map(norm);
      if (rule.op === "has_any") return moves.some((id) => values.includes(id)) ? null : "move_required";
      if (rule.op === "has_none") return moves.some((id) => values.includes(id)) ? "move_banned" : null;
      return "rule_unsupported";
    }
    case "move_rarity": {
      if (rule.op !== "max" || values.length !== 1) return "rule_unsupported";
      const cap = rarityRank(values[0]);
      if (cap < 0) return "rule_unsupported";
      for (const id of moveIds(chainling)) {
        const move = catalog.moves[id];
        if (!move) return "move_unknown";
        if (rarityRank(norm(move.rarity)) > cap) return "move_rarity_too_high";
      }
      return null;
    }
    case "move_category": {
      if (rule.op !== "has_none") return "rule_unsupported";
      for (const id of moveIds(chainling)) {
        const move = catalog.moves[id];
        if (!move) return "move_unknown";
        if (values.includes(norm(move.category))) return "move_category_banned";
      }
      return null;
    }
    default:
      return "rule_unsupported";
  }
}

function setRule(op: string, values: string[], subject: string[], reason: string): string | null {
  const hit = subject.some((value) => values.includes(value));
  if (op === "in") return hit ? null : reason;
  if (op === "not_in") return hit ? reason : null;
  return "rule_unsupported";
}

function rangeRule(rule: EligibilityRule, value: number | undefined, reason: string): string | null {
  if (rule.op !== "range") return "rule_unsupported";
  const n = typeof value === "number" && Number.isFinite(value) ? Math.trunc(value) : 0;
  if (rule.min >= 0 && n < rule.min) return reason;
  if (rule.max >= 0 && n > rule.max) return reason;
  return null;
}

function speciesFor(chainling: EligibilityChainling, catalog: EligibilityCatalog): EligibilitySpecies | undefined {
  const id = (chainling?.speciesId ?? "").trim();
  return catalog.species[id] ?? catalog.species[id.toLowerCase()];
}

function moveIds(chainling: EligibilityChainling): string[] {
  const ids = Array.isArray(chainling?.moveIds) ? chainling.moveIds : [];
  return ids.map((id) => (id ?? "").trim()).filter((id) => id.length > 0);
}

function rarityRank(value: string): number {
  return RARITY_ORDER.findIndex((name) => name.toLowerCase() === value);
}

function norm(value: string | undefined | null): string {
  return (value ?? "").trim().toLowerCase();
}
