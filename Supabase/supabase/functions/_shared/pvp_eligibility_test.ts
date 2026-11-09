import { assertEquals } from "https://deno.land/std@0.224.0/assert/mod.ts";
import {
  EligibilityCatalog,
  EligibilityChainling,
  EligibilityMove,
  EligibilityRule,
  EligibilitySpecies,
  evaluateChainling,
  evaluateTeam,
} from "./pvp_eligibility.ts";
import {
  findMode,
  listedModes,
  modeIsOpen,
  modeQueueError,
  parseTeamIds,
  PvpModeDefinition,
  rosterBounds,
} from "./pvp_modes.ts";
import { PVP_CATALOG, PVP_MODES } from "./pvp_modes.generated.ts";
import { pairingCompatible, PairingIdentity } from "./pvp_rules.ts";

interface FixtureCase {
  name: string;
  evaluate: "team" | "chainling";
  rosterMin: number;
  rosterMax: number;
  rules: EligibilityRule[];
  team: EligibilityChainling[];
  expect: { eligible: boolean; reason: string; chainlingIndex: number; ruleIndex: number };
}

interface Fixtures {
  species: (EligibilitySpecies & { speciesId: string })[];
  moves: (EligibilityMove & { moveId: string })[];
  cases: FixtureCase[];
}

const fixtures = JSON.parse(
  await Deno.readTextFile(new URL("./testdata/pvp_eligibility_fixtures.json", import.meta.url)),
) as Fixtures;

const catalog: EligibilityCatalog = {
  species: Object.fromEntries(fixtures.species.map(({ speciesId, ...rest }) => [speciesId, rest])),
  moves: Object.fromEntries(fixtures.moves.map(({ moveId, ...rest }) => [moveId, rest])),
};

for (const fixture of fixtures.cases) {
  Deno.test(`eligibility parity: ${fixture.name}`, () => {
    const result = fixture.evaluate === "chainling"
      ? evaluateChainling(fixture.rules, fixture.team[0], catalog)
      : evaluateTeam(fixture.rules, fixture.team, catalog, fixture.rosterMin, fixture.rosterMax);
    assertEquals(result, fixture.expect);
  });
}

function mode(overrides: Partial<PvpModeDefinition> = {}): PvpModeDefinition {
  return {
    modeId: "gas_cup",
    displayName: "Gas Cup",
    description: "",
    kind: "cup",
    rulesetId: "pvp_casual",
    rosterMin: 1,
    rosterMax: 3,
    startsAtUnix: 1000,
    endsAtUnix: 2000,
    enabled: true,
    sortOrder: 5,
    eligibility: [],
    ...overrides,
  };
}

Deno.test("the shipped catalog has an open Casual mode with no restrictions", () => {
  const casual = findMode("casual");
  assertEquals(casual?.rulesetId, "pvp_casual");
  assertEquals(casual?.kind, "casual");
  assertEquals(modeIsOpen(casual!, 1_800_000_000), true);
  assertEquals(rosterBounds(casual!), { min: 1, max: 3 });
  assertEquals(findMode(""), casual);
  assertEquals(findMode("CASUAL"), casual);
  assertEquals(typeof PVP_CATALOG.species, "object");
  assertEquals(PVP_MODES.filter((entry) => entry.modeId === "casual").length, 1);
});

Deno.test("a mode opens and closes on its schedule", () => {
  const cup = mode();
  assertEquals(modeIsOpen(cup, 999), false);
  assertEquals(modeIsOpen(cup, 1000), true);
  assertEquals(modeIsOpen(cup, 1999), true);
  assertEquals(modeIsOpen(cup, 2000), false);
  assertEquals(modeIsOpen(mode({ enabled: false }), 1500), false);
  assertEquals(modeIsOpen(mode({ startsAtUnix: 0, endsAtUnix: 0 }), 1), true);
});

Deno.test("queue checks: unknown, closed, wrong ruleset, unqueueable kind", () => {
  assertEquals(modeQueueError(null, "pvp_casual", 1500), "mode_unknown");
  assertEquals(modeQueueError(mode(), "pvp_casual", 2500), "mode_closed");
  assertEquals(modeQueueError(mode(), "pvp_ranked", 1500), "ruleset_rejected");
  assertEquals(modeQueueError(mode({ kind: "ranked" }), "pvp_casual", 1500), "mode_not_queueable");
  assertEquals(modeQueueError(mode(), "pvp_casual", 1500), null);
});

Deno.test("listed modes hide ended and disabled modes, keep upcoming ones, and sort", () => {
  const modes = [
    mode({ modeId: "b", sortOrder: 2, startsAtUnix: 0, endsAtUnix: 0 }),
    mode({ modeId: "ended", endsAtUnix: 100 }),
    mode({ modeId: "off", enabled: false }),
    mode({ modeId: "upcoming", sortOrder: 9, startsAtUnix: 5000, endsAtUnix: 6000 }),
    mode({ modeId: "a", sortOrder: 2, startsAtUnix: 0, endsAtUnix: 0 }),
    mode({ modeId: "ranked", kind: "ranked", startsAtUnix: 0, endsAtUnix: 0 }),
  ];
  assertEquals(listedModes(1500, modes).map((entry) => entry.modeId), ["a", "b", "upcoming"]);
});

Deno.test("roster bounds clamp to the three-chainling spine", () => {
  assertEquals(rosterBounds(mode({ rosterMin: 0, rosterMax: 9 })), { min: 1, max: 3 });
  assertEquals(rosterBounds(mode({ rosterMin: 2, rosterMax: 2 })), { min: 2, max: 2 });
  assertEquals(rosterBounds(mode({ rosterMin: 3, rosterMax: 1 })), { min: 1, max: 1 });
});

Deno.test("team ids: ordered, unique, uuid-shaped, at most three", () => {
  const a = "11111111-1111-4111-8111-111111111111";
  const b = "22222222-2222-4222-8222-222222222222";
  assertEquals(parseTeamIds(undefined), []);
  assertEquals(parseTeamIds([]), []);
  assertEquals(parseTeamIds([b, a.toUpperCase()]), [b, a]);
  assertEquals(parseTeamIds([a, a]), null);
  assertEquals(parseTeamIds(["not-a-uuid"]), null);
  assertEquals(parseTeamIds("x"), null);
  assertEquals(parseTeamIds([a, b, "33333333-3333-4333-8333-333333333333", "44444444-4444-4444-8444-444444444444"]), null);
});

Deno.test("queues never pair across modes", () => {
  const base: PairingIdentity = {
    queueType: "casual",
    rulesetId: "pvp_casual",
    configHash: "h",
    appVersion: "1.0",
    resolverHash: "r",
    rulesetHash: "s",
    buildStamp: "b",
    authUserId: "",
  };
  assertEquals(pairingCompatible({ ...base, modeId: "casual" }, { ...base }, 0), true);
  assertEquals(pairingCompatible({ ...base, modeId: "gas_cup" }, { ...base, modeId: "casual" }, 0), false);
  assertEquals(pairingCompatible({ ...base, modeId: "gas_cup" }, { ...base, modeId: "gas_cup" }, 0), true);
});

Deno.test("modes migration pairs on mode_id and keeps service-role-only grants", async () => {
  const sql = await Deno.readTextFile(
    new URL(
      `${import.meta.url.includes("/Supabase/supabase/functions/_shared/") ? "../../../" : "../../"}migrations/20261107120000_pvp_modes_spine.sql`,
      import.meta.url,
    ),
  );
  assertEquals(sql.includes("AND mode_id = v_left.mode_id"), true);
  assertEquals((sql.match(/SECURITY DEFINER\s+SET search_path = ''/g) ?? []).length, 2);
  assertEquals((sql.match(/FROM PUBLIC, anon, authenticated;/g) ?? []).length, 2);
  assertEquals((sql.match(/TO service_role;/g) ?? []).length, 2);
});
