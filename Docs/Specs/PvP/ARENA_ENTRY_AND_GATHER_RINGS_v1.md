# Arena entry and gather rings v1

Status: implemented with this client. Casual and event cups queue. Ranked and Tournament are locked previews. No server, wire, or config-hash change.

## What a ring is

A gather ring is a circle of light on the Social Lobby floor. `HubGatherRing` counts hub avatars standing inside it and brightens while it is occupied. Standing in the circle is not a join. The local player joins only by pressing Interact and confirming.

Two rings are placed:

| Ring | Prefab | Starts |
|---|---|---|
| Labyrinth | `Lobby_GatherRing` | Nothing. There is no party system. The gate component can be added later. |
| Arena queue | `Lobby_GatherRingSmall` on the Colosseum | The Arena Entry menu. |

The arena no longer uses a box trigger that opens the queue on enter. `HubGatherRingGate` polls the local avatar against the ring radius (same 3-unit rise limit as the count). Corners of the old box no longer count. The prompt reads "Enter the Arena" plus the Interact key while the player is inside and not already searching, and "Queue status" while a search is running.

## Join, search, leave

```text
Outside -> inside the radius -> press Interact
        -> Mode page -> Continue -> Confirm sheet -> Join ring
        -> menu closes, search keeps running, queue chip shows
        -> step outside -> Leave sheet
              Return to ring: 8s grace, then the queue cancels
              Leave queue: cancel now
        -> step back inside during grace: search continues
```

Closing the menu does not cancel a search. Closing the game or pausing still cancels, because `CasualPvpMatchFlow` already does that. A found match still loads `Combat2_TestHarness`.

The Colosseum stays closed when `hub_config` says multiplayer is locked. The closed line is shown on the sheet, not only in the log.

The dev player-menu Colosseum tab opens the same menu with no ring. The search then runs until Cancel. The tab stays Editor and Development only.

## Menu

One overlay canvas, sorting order 860, reference 2670x1200, match 0.5, then `SafeAreaAdapter`. Slots are the controller-HUD profiles in `HANDHELD_HUD_SAFE_AREAS_AND_VISUAL_LANGUAGE.md`. Nothing interactive sits in the bottom corners or the top-center notch. Touch targets are at least 84 canvas px. There is no shoulder-only action.

Mode page (three-up with dialogue):

- Top left: Play now (Casual), Events (server cups, live server-time countdown), Coming soon (Ranked, Tournament).
- Top center: name, badge, schedule, summary. The slot starts below the notch.
- Top right: team preview, Edit Team, Continue.
- Lower center: rules, read-only match settings, prompt line.

Team page uses the same slots: roster with eligibility chips, the focused Chainling, team slots, Done. The last team per mode stays in `PlayerPrefs` (`pvp_team_<modeId>`).

Confirm, status, and leave sheets use the unified dossier center. Button row sits in the bottom center of that card, between the HUD clusters.

| Sheet | Default button | Back |
|---|---|---|
| Confirm | Join ring | return to the mode page |
| Status | Keep searching | keep searching |
| Leave | Return to ring | return to the ring (grace) |

Controls: D-pad or left stick moves, A confirms, B goes back one page then closes, X opens the team page, Y swaps the lower panel between rules and match settings, Start closes. Navigation is explicit and rebuilt after the lists rebuild.

Match settings are display only, from the baked matchmaking board: team size, turn timer, missed-turn forfeit, search timeout, no rating, no wager. Players cannot edit them.

## Locked previews

`ArenaEntryConfigSO` (`Assets/Data/UI/ArenaEntry_Default.asset`) holds kind colors, optional per-mode taglines, the leave grace (8 seconds), and the locked tiles:

- Ranked: a rated season ladder. Coming soon.
- Tournament: bracket events. Coming soon.

Copy does not mention wagers or stakes. Locked tiles can be focused. Continue refuses them. They are not sent to `pvp_enqueue`.

## Queue chip

While a search or a leave grace is running, a chip sits in the upper AccessoryLeft slot `(0.019, 0.78)-(0.19, 0.94)`. It shows the mode and elapsed time, or "Return to ring" plus the grace countdown. Activating it opens the status sheet.

## Code map

| Piece | Path |
|---|---|
| Ring count and `IsInside` | `Assets/Scripts/Core/Services/HubGatherRing.cs` |
| Press-to-enter gate | `Assets/Scripts/Interactable/HubGatherRingGate.cs` |
| Hub unlock and open | `Assets/Scripts/Interactable/ColosseumInteractable.cs` |
| Menu, sheets, chip | `Assets/Scripts/UI/MenuNavigation/Arena/` |
| Search that outlives the menu | `ArenaQueueSession` |
| Scene wire | `BuildSocialLobby.WireArenaRing` |
