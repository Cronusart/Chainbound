# PvP Modes v1 (P1: mode spine)

Status: implemented for P1 (2026-11-07). Ranked (P3), Featured Cup ratings and leaderboards (P4), tournaments (P5) and Singles-with-bench (P6) are not built yet.

## Three layers

| Layer | Answers | Lives in | Change needs |
|---|---|---|---|
| Ruleset (`CombatRulesetSO`) | How combat works | Client build, hashed on both phones | App update |
| Eligibility (rule list on a mode) | Who may enter | Server (`pvp_modes.generated.ts`), checked at enqueue and at lock | Export + edge deploy |
| Mode (`PvpModeDefinitionSO`) | When and how the queue runs | Server, listed by `get_pvp_config` | Export + edge deploy |

A new cup that reuses a shipped ruleset needs no app update. A cup with a new ruleset needs that ruleset in a build first (add it to the catalog's `rulesets`).

## Authoring (owner decision D5: Unity is the source of truth)

1. Modes are `PvpModeDefinitionSO` assets under `Assets/Data/Combat/PvP/Modes/`.
2. `Assets/Resources/Combat/PvpModeCatalog.asset` (`PvpModeCatalogSO`) lists the modes, the rulesets shipped in the build, and the species and move databases used for eligibility.
3. **Tools > Chainbound > PvP > Export Mode Catalog** validates every mode and writes `Supabase/functions/_shared/pvp_modes.generated.ts` (and the `Supabase/supabase` mirror when present). The export stops on any authoring problem.
4. Deploy `get_pvp_config` and the `pvp_*` edge functions from the canonical `Supabase/` tree.

**Tools > Chainbound > PvP > Create Mode Catalog** creates the catalog and the Casual mode if they are missing.

Rules for authors:
- `modeId` is lower-case letters, digits and underscores. It is stored on queue rows and matches, so never rename a live mode.
- The catalog must keep an enabled Casual mode with `modeId` `casual`. Older builds send no mode and land there.
- Schedules are UTC ISO 8601 (`2026-12-01T00:00:00Z`). Empty means no bound. The client uses the server clock (`server_time_unix`), not the device clock.
- Only `casual` and `cup` kinds can be queued in P1. `ranked` and `tournament` modes export but are refused with `mode_not_queueable`.

## Eligibility rules

All rules must pass. Wire shape (shared by C#, TypeScript and the fixtures):

```json
{ "scope": "chainling", "field": "stars", "op": "range", "values": [], "min": -1, "max": 3 }
```

`min` and `max` of -1 mean unbounded. Values compare case-insensitively.

| Field | Scope | Ops | Values | Reason on failure |
|---|---|---|---|---|
| `species` | chainling | `in`, `not_in` | species ids | `species_not_allowed` |
| `type` | chainling | `in`, `not_in` | type names; matches primary or secondary | `type_not_allowed` |
| `stars` | chainling | `range` | | `stars_out_of_range` |
| `rebirth` | chainling | `range` | | `rebirth_out_of_range` |
| `evolution_stage` | chainling | `range` | | `evolution_stage_out_of_range` |
| `base_stat_total` | chainling | `range` | base MaxHP plus the five combat stats (`BaseNetStatTotal`) | `base_stat_total_out_of_range` |
| `move` | chainling | `has_any`, `has_none` | move ids | `move_required`, `move_banned` |
| `move_rarity` | chainling | `max` | one rarity name | `move_rarity_too_high` |
| `move_category` | chainling | `has_none` | categories, e.g. `Passive` | `move_category_banned` |
| `unique_species` | team | `is_true` | | `duplicate_species` |

Other reasons:
- `team_size`: the team is outside the mode's `rosterMin`..`rosterMax` (clamped to 1..3).
- `species_unknown` / `move_unknown`: a rule needs catalog data for an id the catalog does not have.
- `rule_unsupported`: an unknown scope, field or op. This fails closed, so a catalog newer than the server code never lets a team through.

Evaluation order is fixed: roster size, then each rule in list order. Chainling rules check team members in team order. The first failure is reported with its rule index and team slot.

Not in P1 (planned for P4): `point_budget`, `max_count_where`, `type_clause`, `passive`, `modifier_section`, `mutated`/`entangled`, `acquisition`, per-stat ranges.

**Parity:** `Supabase/functions/_shared/testdata/pvp_eligibility_fixtures.json` runs through `pvp_eligibility.ts` (Deno, `pvp_eligibility_test.ts`) and `PvpEligibilityEvaluator.cs` (Unity, `PvpEligibilityParityTests`). Add a fixture whenever a rule changes, and change both evaluators together.

## Teams

- Enqueue sends `mode_id` and an ordered `chainling_ids` list (backend chainling ids, at most 3, unique). The overworld party is no longer the PvP team.
- An empty list falls back to the overworld party, which is what older builds send.
- The server checks ownership (`team_not_owned`), size, HP (`party_fainted`) and eligibility (`team_ineligible` with `reason`, `chainling_index`, `rule_index`) at enqueue.
- The queue row stores the team. The match keeps `team_a` / `team_b`. At lock the server re-reads loadouts and re-checks eligibility, so a team edited while queued cannot slip in. The mode's open window is not re-checked at lock, so a match paired just before a cup closes still plays.
- The client remembers the last team per mode (`PlayerPrefs` key `pvp_team_<modeId>`). With nothing saved it starts from the overworld party.

## Server

- Migration `20261107120000_pvp_modes_spine.sql`:
  - adds `mode_id` and `team_ids` to `matchmaking_queue`, and `mode_id`, `team_a` and `team_b` to `pvp_matches`;
  - replaces the enqueue function with a 17-argument version (`p_mode_id`, `p_team_ids` default to Casual and an empty team);
  - makes the matchmaker pair only within one `mode_id`.
- Queueing again with another mode or team cancels the waiting row and inserts a new one.
- `get_pvp_config` adds `modes` (enabled, not ended, sorted), `modes_hash` and `server_time_unix`. Modes are outside `config_hash`, so the matchmaking hash is unchanged.
- Edge enqueue errors: `mode_unknown`, `mode_closed`, `mode_not_queueable`, `ruleset_rejected` (ruleset is not the mode's), `team_invalid`, `team_not_owned`, `team_ineligible`.

## Client

- `MatchmakingConfigService.Modes` holds the server's list. When the server sends none it falls back to Casual.
- `SupabaseMatchmakingService` resolves the mode's ruleset from the catalog and hashes it. A mode whose ruleset is not in the build returns `update_required`.
- The arena gather ring opens `ArenaEntryScreen` on Interact. Casual and server cups can be queued after a confirm sheet. Ranked and Tournament are locked previews from `ArenaEntryConfigSO` and are not sent to enqueue. See [ARENA_ENTRY_AND_GATHER_RINGS_v1.md](ARENA_ENTRY_AND_GATHER_RINGS_v1.md).
- The menu shows the mode list, the team, and read-only match settings (turn timer, missed-turn forfeit, search limit, no rating, no wager). The last team per mode stays in `PlayerPrefs`.
- `ArenaQueueSession` keeps the search running after the menu closes. Stepping out of the ring starts an 8 second leave grace. The dev Colosseum tab opens the same menu with no ring.

## Suggested first cups (data only, no new ruleset)

- **Gas & Forked Cup**: `type in [Gas, Forked]`, `unique_species`.
- **Duel Night**: roster 1..1.
- **Lightweights**: `base_stat_total` max set from the current species spread.
- **No Passives**: `move_category has_none [Passive]`.
- **Common Clash**: `move_rarity max Uncommon`.

Star and rebirth caps that *scale down* a chainling (instead of excluding it) are ruleset work for P2. P1 can only exclude with `stars` / `rebirth` ranges.
