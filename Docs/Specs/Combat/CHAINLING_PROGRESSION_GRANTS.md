# Chainling Progression Grants

**Status:** Canonical Known-grant contract  
**Ownership spine lock:** 2026-09-15

> **Superseded by Ownership Spine 2026-09-15.** Progression rewards create non-NFT **Known** move instances only. Legacy `ordinal` names may remain in internal RPC/database identifiers during migration, but no grant mints an Inscription/cNFT, Stamped asset, or Bound move.

## Purpose

Star-up and mastery-cycle folio rewards are configured in Unity assets and persisted through Supabase. Post-battle XP/RAM grant amounts live in `PostBattleRewardsConfigSO`; star/mastery/rebirth thresholds and Cycle grants live in `ProgressionConfigSO`; progression folio odds live in `ChainlingProgressionRewardTablesSO`. See `Docs/Specs/Combat/LEVER_BOARDS_v1.md`.

Player-facing name for every granted move in this flow: **Known** (`MOVE_TIER_PLAYER_FACING_v1.md`). Known instances have zero modifiers, live in profile/PDA storage, and require no wallet.

## Config Assets

- Global gate tables: `Assets/Data/Combat/ChainlingProgressionRewardTables.asset`
- Per-species weighted pools: `SpeciesDefinitionSO.progressionMovePool`
- Each pool entry has `weight`. Enable `useWeightAtStarFive` and set `weightAtStarFive` when the 5-star odd should differ. `isSignature` marks the signature move; it does not change the odd by itself.
- A wild playable pool is five moves: three at the species rarity or lower, one at that rarity or one step higher, and one signature that is strictly the rarest move in the pool. Starters keep a unique top-rarity signature and are not held to that band. Ghost and Cofi Lootwak stay outside it.
- `Docs/Specs/Combat/Data/SpeciesMovePools.csv` is the source of truth for pool membership. Every move reachable from it or an encounter move pool must have a reviewed `LivePoolPayloadReview.csv` row; EditMode guards reject live attacks with zero power and live utility/support cards with no payload.
- Effective weight is the authored weight times the 1000-scale `ProgressionConfigSO.moveLearnRarityWeights`: Common 1000, Uncommon 625, Rare 375, Epic 163, Legendary 66.1, Mythic 17.7. The scale keeps every tier at a distinct integer weight; the `Max(1, ...)` floor remains only as a guard. At five stars and mastery the signature uses authored weight 24. Nothing forces the signature.
- Event overlays: `Assets/Data/Combat/ProgressionEvents/ChainlingProgressionEventCatalog.asset`

Legacy `learnableMoves` and `exclusiveMoves` remain for equip fallback. `SpeciesDefinitionSO.OnValidate` seeds `progressionMovePool` from those lists when the pool is empty.

## Roll Flow

1. Battle reward calculation derives previous/new stars from `masteryXp`, not from snapshot stars.
2. `StarProgressionUtility.DetectStarUps` and `DetectMasteryCycles` produce grant events.
3. `StarProgressionGrantService` rolls:
   - Gate: configured percent from reward tables plus enabled event patch bonus.
   - Pool: weighted pick from `ChainlingProgressionPoolResolver`.
4. `SupabaseProgressionGrantService` calls `profile_grant_progression_ordinal`.
5. A passed roll always inserts a fresh non-NFT Known `move_items` row with a stable instance ID and increments `pve_progression_moves_granted`. It never edits a loadout or mints an asset.
6. A failed gate records `NoFolioIssued`; it creates no item and awards no consolation RAM.

The combat router prepares one authoritative `BattleRewardSummary` before the report opens and starts grant persistence immediately. The report consumes that same object and presents XP first, followed by each star/mastery event and its resolved issuance outcome. It never recalculates rewards.

## Preview Odds

`MoveLearnPreviewUtility` exposes party-tab odds:

`P(move) = gatePercent * moveWeight / totalEligibleWeight`

Owned moves stay in the weighted denominator by default. Probability and ownership are independent (`12% · Owned ×2`) because repeatable copies are intentional. `excludeIfOwned` defaults to false and is reserved for explicitly authored one-time/event grants.

The Chainlings tab uses `Next-star folio chance: N%` below five stars and `Five-star mastery folio chance: N%` at five stars. The dossier Learn page shows that same gate on its own (`Next-star folio N%` or `Five-star mastery folio N%`) and each move's share of a passed folio (`effectiveWeight / total`, via `FormatPercent`). Starter-exclusive moves remain eligible in their species pool and can be learned repeatedly. They equip only on that species.

## Capture Known Move

A captured Chainling rolls the same progression pool with the same star-gate percent as a folio at that star. A star-0 wild uses the first-star gate. A hit grants one Known move and equips it in loadout slot 0. A miss grants no move. The wild battle kit is composed separately and is not the capture grant.

## Wild Battle Kit

When the zone has a species database, `WildBattleKitComposer` builds the fight kit after the Known roll. Slot 1 is one damaging move from the zone wild pool. Slot 2 is one typed damaging move from that species' progression pool, using the pool weights, including the 5-star weight. Slot 3 is a 50% roll of one non-damaging progression move. Typeless progression hits and off-type equip exceptions stay out of those two slots. The capture grant is still only the Known roll.

`EncounterZoneSO.speciesDatabase`, `progressionRewardTables`, and `progressionConfig` point the roll at the live species pool and odds. `Supabase/migrations/20261001180000_capture_progression_known_move.sql` stops the server from substituting `baseline_jab` when the client sends an empty move id. That migration is not applied yet.

## Event Workflow

Create a `ChainlingProgressionEventSO`, add it to the catalog, and toggle `enabled`. Patches can apply globally or to a single `speciesId`, add event moves, add gate percent, or multiply existing move weights.

## Idempotency

Grant keys use battle identity plus Chainling id plus star/mastery event. Distinct keys may award the same move and create separate inventory copies. Replaying one key returns its originally recorded `move_item_id` and live `owned_copy_count` with `already_applied = true`; it never inserts or increments twice. A key collision with a different profile, Chainling, or move is rejected.

## Presentation

Each Known instance ID is the unit later selected for Stamp. Successful Stamp atomically removes only that instance; other copies of the same move definition remain Known and usable.

After the XP bars fill, the rewards page takes each Chainling that reached a milestone in turn: its reward row, then its star-up panel, where the player rolls each milestone's move roll; a roll that teaches a move prints its library card over the panel.

- **Reward row.** Each milestone flashes the row: the XP bar flares, the row glows gold, the gain tag reads `STAR UP!`, `MAX STARS!` (fifth star) or `MASTERY!`, and the odds label reads `Move chance: N%` (that milestone's roll chance). First-time star crossings fill only the crossed star. At five stars, every completed mastery cycle sweeps all five stars once and then gives one restrained row pulse. The whole row never scales.
- **Star-up panel** (`CombatStarUpPanelView`, fed by `StarUpSummary` and worded by `StarUpCopy`; prefab `Assets/Prefabs/Combat/StarUpPanel.prefab`, nested hidden in the report and found by name). A framed dark-green title panel (`STAR UP!`, `MAX STARS!` or `MASTERY UP!`); a name bar on a darker plate with the type icon, name and Cycle icon; the Chainling's idle animation on a card in its type colour from the Chainlings tab palette (`IChainlingTypeChromePalette`), with the victory rays turning behind it in the type's pedestal colour and masked to the card, and a thin frame in the name bar's colour as thick as the panel frame lines; its stars stamping in. The stars and subtitle, and the roll on the right, sit on dark plates with the name bar's sprite and colour, and the two columns line up. Small text on the roll plate is lightened just enough to read at 4.5:1 (`UiContrast`). All text is uppercase.
- **Each roll, odds first.** The right column shows one roll at a time (`ROLL 1 OF 2` when a battle crossed two milestones): `MOVE ROLL · STAR 3` (the star reached sets the chance, so star 3 rolls the star-3 chance; Mastery rolls the Mastery chance), a `NEW MOVE` (gold) / `NO MOVE` (palette red `#b33831`) bar split at that chance, and every move the pool at that star can teach with its own chance (its share of the pool times the roll's chance, so the list adds up to the bar; `StarUpRoll.odds`, owned copies counted up to that roll). The question `Will <name> learn a new move?` waits under a `ROLL FOR MOVE` button. There is no preview of the next star's odds. At five stars the Cycle note follows the roll (begin the next Cycle on the GROWTH page, with its RAM cost; or, at Max Cycle, that the final Cycle is done).
- **The roll.** `ROLL FOR MOVE` reveals the roll the battle already made; the press never changes the result. A needle sweeps the bar, slowing as it goes (about 2 s), and stops well inside the side the roll landed on, never on the line between. A miss stamps `NO NEW MOVE` with a thud and a small shake of the panel. A pass steps a highlight down the move list, slowing, to the move it taught, which lights up in its rarity colour under `NEW MOVE!`; its library card then prints over the panel. A pass whose move could not be saved shows `COULDN'T CONFIRM` and its note instead. Then `NEXT ROLL` shows the next roll's odds, and `CONTINUE` closes the panel. A, B or a tap presses the button; during the intro or a roll they speed it up. `Tools/Chainbound/Combat/Author Star-Up Panel Prefab` rebuilds both prefabs from code (dropping hand edits); the rays' colours are set per type at runtime, their look on `M_StarUpRays.mat`.
- **Library card.** A learned move prints onto its library card (`CombatProgressionFolioRevealView`) with the move details panel beside it (`CombatMoveDetailsPanelView`, worded by `MoveDetailsCopy`; prefab `Assets/Prefabs/Combat/MoveDetailsPanel.prefab`, nested hidden in the report). Each print beat adds the labelled line for what it printed: `TYPE` with the type well, `RARITY` with the dot, then `MOVE`, `ROLE`, `STATS`, `EFFECT` and `OWNED` with the name stamp. The card waits for Continue, then the star-up panel returns. Missed and unconfirmed rolls are told by the panel alone; the paper notice is not shown after battle.
- Outcomes are `FolioIssued`, `NoFolioIssued`, `IssuancePending`, or `IssuanceError`. The panel reads them as `NEW MOVE!`, `NO NEW MOVE`, `CHECKING…` and `COULDN'T CONFIRM`. An unconfirmed roll is distinct from a normal miss and promises no retry.
- The roll odds use the same reward tables and event catalog as the grants: the router passes them on `PreparedBattleRewards`.
- Sounds live on `ProgressionFolioPresentationSO` under Star-up panel: a short level-up cue as the panel lands (`STAR_UP_LEVEL`, a 0.66 s arpeggio in C major, the victory theme's key, kept short so it sits over the victory music), star stamp, roll tick (needle bounces and crossings, move-list steps), roll pass, move learned, and the `NO NEW MOVE` stamp (a soft thud; never an error buzz for a normal miss), plus the sweep and pick durations.
- The glitch material is limited to the brief digital-to-analog materialization. The resolved folio uses paper, ink, a rarity seal, and archival copy.
