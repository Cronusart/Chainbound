# Combat Narration And Battle Report

## Purpose

Combat narration is the player-readable interpretation of the existing combat event stream. It does not replace resolver rules, `CombatEventLog`, VFX, damage popups, HUD updates, or forensic replay events.

The live box answers two questions for each action:

1. What did this Chainling attempt?
2. What was the final result?

The post-battle report preserves those answers in a turn-grouped Battle Log.

## Ownership

| Owner | Responsibility |
| --- | --- |
| `CombatNarrationProfileSO` | Copy templates, delivery rules, reveal speed, page holds, and advance policy |
| `CombatNarrationComposer` | Converts one action's event range into action, resolution, and consequence pages |
| `CombatNarrationSalience` | Folds effects that share a cause into one line and assigns each line a tier (see Disclosure Model) |
| `CombatNarrationMemory` | Per-battle memory: lines already taught, foe passives and modifiers already revealed, each Chainling's side |
| `CombatEffectGlossary` | The one source of status and stat words for narration, popups, and the log (wraps `CombatEffectChipFormatter`) |
| `CombatBattleLogPanelUGUI` | In-battle log of the last two turns, shown with the effects details view (Y) or the LOG tab |
| `CombatBattleController` | Defines action ranges, records transcript entries, and queues plans before presentation events |
| `Combat2BattlefieldPresenter` | Plays declaration, existing event presentation, then resolution pages as one sequence |
| `DialogueBoxView` | Shared dialogue visuals, typewriter reveal, portrait/speaker binding, fade, and continue glyph |
| `CombatNarrationBoxController` | Combat-only input and page-advance policy; never uses `DialogueService` |
| `CombatReplayData` | Stores the player-readable transcript beside unchanged replay and forensic data |
| `CombatPostBattleReportController` | Banner / Summary+Battle Log / Rewards overlay and explicit Continue gate |

## Default Profile

The scene uses [CombatNarration_Default.asset](../../Assets/Data/Combat/Narration/CombatNarration_Default.asset). Its defaults are:

- Speaker: `BATTLE LINK`
- Advance mode: `ConfirmEveryPage`
- Reveal speed: `45` characters per second
- Skip lockout: none. Confirmation is accepted as soon as the full line is visible.

Action, resolution, and consequence holds stay on the profile for the automatic modes. `ConfirmEveryPage` does not use them.

Pressing Confirm while text is revealing completes the current line. Once the full line is visible, the page waits until the player confirms. It does not advance on a timer.

## Delivery Rules

Each `CombatEventType` resolves to one policy:

- `Live`: eligible to create the action declaration.
- `OutcomeSummary`: aggregated into a resolution or consequence page.
- `PopupOrHudOnly`: omitted from narration and transcript.
- `TranscriptOnly`: retained in the Battle Log without adding another live page.
- `Silent`: internal or diagnostic data.

Use profile overrides sparingly. Damage, healing, KOs, swaps, misses, dodges, and barriers should remain readable. Hit checks, targeting internals, and raw stat breakdowns should remain silent or visual-only.

Delivery is the coarse gate. Inside `OutcomeSummary`, the disclosure model below decides which lines stay live.

## Cause Attribution

Every `CombatEvent` can name what produced it: `causeKind` (Move, Passive, Modifier, Status, Wall, Chemistry, Item, System), `causeId` (the passive or wall definition id, the status name, the attacker type), and `causeOwnerId` (the Chainling that owns the cause). The resolver stamps these with `CombatEventLog.PushCause(...)` scopes around a passive's effects, a status tick, a regen cut, and a chemistry reaction, so call sites deep in the engine do not need extra parameters. `None` means the acting move.

Rules the engine keeps:

- A passive logs `PassiveTriggered` only when one of its effects landed. The line is inserted ahead of those effects (`CombatEventLog.InsertEvent`).
- Status ticks carry `statusId` (and the Burn tier in `intValue2`). Accuracy and Evasion changes use `LogCombatStageChange`.
- AP transfers, intercepts, and Taxed or Discount use are typed events (`APTransferred`, `DamageRedirected`, `InterceptArmed`, `StatusConsumed`), not free text.
- Walls remember who raised them (`ChainlingInstance.RecordWallCaster`); `WallInterceptPayload.wallCasterId` carries it to narration.
- Engine messages never contain instance ids; the log's name registry also maps definition ids to card names.

## Disclosure Model

Chosen 2026-11-05: name a cause when it changes something the player should react to, and leave the rest to popups, the HUD, and the log.

| Tier | Delivery | Examples |
| --- | --- | --- |
| Live | Narrated every time | KOs; failed or interrupted actions; wall blocks, breaks, reflects; intercepts; AP steal and transfer; Seal, Lock, Isolated, and other gating statuses; anything blocked |
| Teach once | Full line with its rule the first time per battle, then popup only | Passive effects (Patience, Low AP Burst, Uplink), status ticks (Burn, Regen, Charged), Drained regen cut, Taxed and Discount, chemistry signatures, TRG and SYN modifiers |
| Popup only | No line; in the battle log | Routine stage changes, refreshes, repeats of taught lines |
| Log only | Battle log only | Unmet modifier conditions, expiries, recharge done, other consumed statuses |

A line is promoted to Live when it caused or prevented a KO, a Burn stepped up a tier, a stat hit its cap, a foe's passive or modifier changes a result for the first time (it is named then and stays known), or a passive or modifier acted on an ally in 2v2.

Effects that share a cause fold into one line: "Kodiax's Patience raised its Melee Def by 1 and restored 12 HP." Status ticks read from the status: "Burn dealt 12 damage to Kodiax (burn 6%, re-hit 12%)." Teach lines append the glossary rule in parentheses. A wall an ally raised names its caster: "Hopoch's Blockade blocked all 20 damage for Kodiax."

When several Chainlings fire the same passive in one beat with the same result, they share one line that names every holder and the passive once. Effects on the holders read as gains: "Wild Minefolk and Wild Hopoch gained Melee Def +1 from Patience." Effects on someone else read as actions, with "each" on the shared amount: "Wild Minefolk and Wild Hopoch drained 1 AP each from Kodiax with Fee Collector." If the results differ (different amounts or targets), each holder keeps its own line. Reveal is still tracked per holder, so a second foe with an already-named passive is named the first time its copy fires.

The consequence page keeps at most three cause lines. KO-related lines rank first, then Live, then teach lines, then the player's side; the rest go to the battle log. Status and stat words come only from `CombatEffectGlossary`, so the HUD, popups, narration, and log never disagree. `ComposeAction` without a memory (tests, tools) keeps every line live.

## Pacing

`ExecuteActionStep` produces an event range. The controller queues its narration plan before those events enter the presenter. The presenter then performs:

1. Action declaration.
2. Existing VFX, camera work, popups, sound, and HUD updates.
3. Primary resolution.
4. One optional consequence page.

The presenter is not idle until the pages finish, so the next Chainling cannot act early. The old minimum inter-action delay is used only when narration did not handle the action. End-of-turn status events use the same composition path.

Turn-start events (regen cuts, turn-start passives such as Low AP Burst and Fee Collector) are composed once actions are locked in and play as a short standalone page before the first action (`Combat2BattlefieldPresenter.QueueStandaloneNarration`).

Narration is enabled for `Full` and `InfoOnly` encounter UI modes. It is disabled for `Hidden`.

## Transcript And Report

`CombatReplayData.narrationTranscript` contains stable, globally ordered `CombatNarrationTranscriptEntry` records. Raw `CombatEventLog` and forensic events remain unchanged.

During the battle, the effects details view (Y on the action menu) also opens the in-battle log: the last two turns of that transcript, including lines that narration left to popups or the log. Touch players open it with the LOG tab at top center. It sits in the handheld `DialogueLowerCenter` region, away from the controller-occluded lower corners, and the stick or D-Pad scrolls it.

After the final result line and presenter queue complete, the post-battle overlay opens as three Confirm-gated pages:

1. **Banner**: `VICTORY!!!` / `DEFEAT` / `CAPTURE` / `DRAW` / `WITHDRAWN`. Short lockout, then Confirm.
2. **Report**: `Summary` (turns, duration, KOs, and each captured wild Chainling with capture time) and `Battle Log` (transcript grouped by turn). Capture details stay on this page even when the banner was VICTORY.
3. **Rewards**: live XP bars, RAM ticker, loot chips. Defeat shows RAM penalty + KO recover instead of XP. Flee / withdrawn skips this page.

`BattleOutcomePresentation.Resolve(BattleResult)` owns outcome kind. Last-wild capture (`EndedByCapture` with `winnerTeamIndex == -1`) is **CAPTURE**, never DRAW. KO after a prior capture remains **VICTORY** with the capture flag. True resolver draws use `winnerTeamIndex == -2`.

Continue on the last shown page is the wait gate. `NarrativeEncounterService` and `CombatPostBattleRouter` wait for `ICombatPostBattlePresentation`, then persist and return. Battle music hard-cuts at overlay start (`MusicConductor.Stop(0)` via the combat audio bridge) and a non-looping outcome sting plays; the overworld soundtrack resumes on scene return.

If no report component exists, those flows retain their immediate persist behavior. Hidden encounter UI mode still skips the overlay.

## Visual Reuse

The combat controller clones the canonical scene `DialoguePanel` when one is available, then binds it through `DialogueBoxView`. A responsive fallback is built only when the shared visual is unavailable. Narrative dialogue still exposes the same `DialogueUIController` API and now delegates its rendering behavior to the same view.

## Authoring Checklist

1. Edit the profile asset rather than hard-coding move-specific text.
2. Keep templates causal and short; values, KOs, and swaps should be explicit.
3. Use event-policy overrides only when an event is genuinely too noisy or uniquely important.
4. Test 1v1 and 2v2 actions, multi-hit and multi-target moves, misses, barriers, status ticks, swaps, KOs, victory, defeat, last-wild capture, and flee.
5. Verify keyboard, gamepad, and touch advancement at mobile-safe resolutions.
6. Re-author with Tools → Chainbound → Combat → Author Combat Narration + Post-Battle Report UI after overlay layout changes.
