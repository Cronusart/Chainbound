# Implementation prompt: Signature live, no overrides

You are editing the Chainbound combat tree. The local tree is the source of truth. Do not assume GitHub matches it.

This change is decided. Do not relitigate it, and do not widen it.

1. Remove the four Signature pair overrides so Signature is one attacking type, one reaction.
2. Signature is the only chemistry behavior. Delete the mode enum and the flag so nothing can select Legacy.
3. Remove Legacy chemistry code, the mode switch, and the tests that only exist to prove Legacy outputs. Keep Backlash cells at ×1.2 with no status.
4. Prime and Surge (`enableChainMarks`) stay off. Do not turn them on.

Copy this prompt and follow the phases in order. Do the whole list in one commit if Cronus has told you to commit. If Cronus has not, leave the edits uncommitted. Do not push. Do not open a PR.

## Do not touch

- `Docs/GameTheory/` (do not read it either)
- `AgentScripts/`
- `Supabase/supabase/.temp/`
- Species HP, the 57 advantage arrows, move powers, learn pools, `risk_marker` scoring, and the 51-entry catalog
- `splinterDamageMultiplier` and `enableChainMarks` on the resolver config (stop reading the first; leave both so the balance hash stays put)

Line endings are CRLF on the C# files. Keep CRLF on every file you edit. Do not renormalize a file to LF.

## Result the code must reach

`SignatureChemistryRules.TryGetSignature` is the only chemistry output:

| Attacker | Status | Recipient | Duration |
| --- | --- | --- | --- |
| Node | Pumped | AttackerAlly | 1 |
| Gas | Taxed | Defender | 1 |
| Block | Anchored | Defender | 1 |
| Encrypted | Jammed | Defender | 1 |
| Burned | Rugged | Defender | 2 |
| Frozen | Slowed | Defender | 1 |
| Forked | Splinter (Focus) | Attacker | 1 |
| Mined | Pumped | Attacker | 1 |
| Staked | Drip | Attacker | 2 |
| Compressed | Discount | Attacker | 1 |
| Bot | Drained | Defender | 1 |
| Glitched | Exposed | Defender | 1 |
| Shard | Shattered | Defender | 1 |
| Meme | none | — | — |

There is no Forked special case and no wall-breaker. These four current behaviors disappear:

- any advantage into Forked applying Anchored (today `TypeChemistryMatrixSO.cs:220`)
- Gas or Burned into Staked applying Isolated
- Mined into Block applying Shattered
- Glitched into Block applying Cascade Failure (today `TypeChemistryMatrixSO.cs:259`)

Block into Forked still applies Anchored, because Anchored is Block's signature. Node into Forked applies Pumped to the ally. Gas into Staked applies Taxed. Burned into Staked applies Rugged. Mined into Block applies Pumped to the attacker. Glitched into Block applies Exposed.

Backlash cells stay. Burned into Bot and Bot into Mined are still advantage and still apply nothing. Today's Signature path overwrites them. The only lookup has to notice `BacklashType` before it asks for the signature.

Focus: if the attacker has Splinter and the move has two or more targets, the picked foe takes `splinterSingleTargetDamageMultiplier` (1.15) and the other foes take a normal hit. Splinter is consumed. A one-target move does not get +15% and does not consume Splinter. Delete the branch that multiplies an already-spread move by `splinterDamageMultiplier` (0.65). That branch is the Legacy else-if at CombatResolver.cs:2221. The one-target +15% next to it is Legacy too. Evidence that Focus requires two targets: CombatResolver.cs:2209.

Drained, in the only chip wording: keyword `DRAINED · REGEN CUT`, rule `NEXT REGEN CUT TO +1`. The live strings are `DRAINED · REGEN +1` and `NEXT REGEN +1` at CombatEffectChipFormatter.cs:435.

Defueled's owned-stage hole at ChemistryResolver.cs:673 stays. Do not fix it here. Chemistry will stop applying Defueled, and no move applies it.

CPU: `CombatBattleController` currently sets the chemistry preview only in Signature mode and clears it otherwise (CombatBattleController.cs:505). Set the preview whenever the resolver has chemistry.

## Phase 1 — Rules

File: `Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs`.

- Delete enum `ChemistryOutputMode`.
- Delete `ForkedAnchor` and `WallBreaker` from `ChemistryRuleException`. Keep `None` and `Retired`.
- Delete `TryGetWallBreaker`.
- `TryGetSignature` stays as it is, including Node's `AttackerAlly` recipient and the durations above.
- `TypeChemistryMatrixSO.TryGetReaction` keeps the attacker/defender pair as the advantage test. If the asset output is `BacklashType`, return true, set `ChemistryRuleException.Retired`, and do not apply a status. Otherwise fill the output from `TryGetSignature`. There is no mode parameter. Update every caller.
- Do not edit `Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset` cell pairs. The two Backlash status ids on Burned→Bot and Bot→Mined stay as the marker. Other cell outputs become unread historical data. That is fine.

## Phase 2 — Config and hash

File: `Assets/Scripts/Combat/Runtime/ScriptableObjects/CombatResolverConfigSO.cs`.

- Delete field `chemistryOutputMode`, property `IsSignatureChemistry`, and both assignments in `ResetToDefaults`.
- Keep `enableChainMarks` defaulting to false.

File: `Assets/Data/Combat/Config/CombatResolverConfig_Default.asset`.

- It already omits both fields. Do not add `chemistryOutputMode`. Do not add `enableChainMarks`.

File: `Assets/Scripts/Combat/Runtime/Services/BalanceConfigHashUtility.cs`.

- Delete the `chemMode` append. Keep the `chainMarks` append, which only fires when the flag is true.

## Phase 3 — Resolver bodies

File: `Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs`.

- Delete `Mode`. Every branch that checked `ChemistryOutputMode.Signature` becomes the only path: Shattered refresh (one turn, no stack), Rugged re-hit stepping the tier, signature durations.
- Leave the Defueled case unchanged.

File: `Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs`.

- Delete `signatureChemistry`, `splinterSpreads`, and both Legacy Splinter else-ifs (0.65 on two or more targets, 1.15 on one target).
- Keep the Focus block that requires `targets.Count > 1`.
- Keep `if (_resolverConfig.enableChainMarks)` as a gate. Do not force it true.

File: `Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs` and `StatusClock.cs`.

- Drained cuts the next turn-start regen by 1 with no mode check. Rugged's signature tick is the only Rugged tick.

## Phase 4 — Text, AI, harness

File: `Assets/Scripts/Combat/Runtime/Presentation/CombatEffectChipFormatter.cs`.

- Remove the mode argument from the public formatters, or stop reading it. One wording.
- Drained keyword `DRAINED · REGEN CUT`. Drained rule `NEXT REGEN CUT TO +1`. Same rule for `MEVExtracted` only if it shares that return today; do not invent a second Drained.
- Firewall and Guarding chips that pass `ChemistryOutputMode.Legacy` into `GetPlainRule` use the single rule.

File: `Assets/Scripts/Combat/Runtime/UI/UGUI/CombatSelectionCoordinatorUGUI.cs`.

- Delete `signatureChemistry` branches. The signature tooltip path is the only path.

File: `Assets/Scripts/Combat/Runtime/AI/AIHelpers.cs`.

- Delete `IsSignatureChemistry`. Focus target-picking stays and is unconditional.

File: `Assets/Scripts/Combat/Runtime/AI/AIChemistryContext.cs`.

- Delete the +2 score for `ForkedAnchor` and `WallBreaker`. Keep the preview score.

File: `Assets/Scripts/Combat/Runtime/Presentation/CombatBattleController.cs`.

- If the resolver has chemistry, call `AIChemistryContext.Set`. Delete the else that clears it.

File: `Assets/Scripts/Combat/Runtime/Combat2TestHarness.cs`.

- Delete the serialized `chemistryOutputMode` field and every assignment of it.
- Keep `enableChainMarks` defaulting off.

Do not edit `UtilityStatusAI.cs`.

## Phase 5 — Tests

Rewrite `Assets/Scripts/Combat/Tests/CombatEffectsV2StreamlineTests.cs`.

- Replace `SignatureChart_MatchesV3CellDiff`. New test `SignatureChart_OneOutputPerType`: the matrix has 57 reactions; zero cells report a forked-anchor or wall-breaker exception; exactly two cells are `Retired` (Burned→Bot, Bot→Mined); every other cell's status and recipient equal `TryGetSignature` for the attacker; Node→Forked is Pumped to AttackerAlly; Gas→Staked is Taxed; Burned→Staked is Rugged; Mined→Block is Pumped to the attacker; Glitched→Block is Exposed; Block→Forked is Anchored.
- Replace `Signature_AnyWeaknessHitOnForkedAnchorsIt`. New test `NodeIntoForked_ChargesTheAlly`: resolving Node into Forked applies Pumped to the ally when one is alive, and does not apply Anchored.
- Rename `Legacy_BacklashCellsKeepAdvantageAndApplyNothing` to `Backlash_AdvantageAndNoStatus`. Assert relation Advantage, defender reaction not applied, defender status list empty. No Legacy config.
- Keep `ChainMarks_OnlyADifferentAttackerOfADifferentTypeSurgesOncePerTurn` as a test of the flag when it is explicitly set true. Add `ChainMarks_DefaultOff`: `CombatResolverConfigSO.CreateRuntimeDefault().enableChainMarks` is false.
- Add `ResolverConfig_HasNoChemistryMode`: reflection shows `CombatResolverConfigSO` has no field named `chemistryOutputMode`.

Rewrite in `Assets/Scripts/Combat/Tests/CombatChemistryReactionRedesignTests.cs`:

- `SplinterSpreadsAtSixtyFivePercentAndIsConsumed` becomes `Focus_SpreadPrimaryTakesFifteen_OthersDoNot`. Two living foes, an AllEnemies move, Splinter on the attacker. The primary foe's damage is 1.15 times the other foe's damage on an otherwise equal hit. The damage is not multiplied by 0.65. Splinter is consumed.
- `SplinterSingleTargetFallbackDealsFifteenPercentMoreAndIsConsumed` becomes `Focus_SingleTargetDoesNotGainLegacyFifteen`. One foe. Damage matches the same move without Splinter. Splinter is still on the attacker afterward.
- `Shattered_DefenseDropEndsAfterTwoTurns` becomes `Shattered_RefreshesForOneTurnAndDoesNotStack`. The drop lasts one turn, a second application refreshes it, melee defense does not go to −2.

Do not delete the Isolated, Defueled, Cascade, Dusted, Firewall, FOMO, Leaked, or Siphoned unit tests in this commit. They construct the status directly, and the handlers stay.

Search the test assembly for `ChemistryOutputMode` and fix every remaining compile error by deleting the Legacy setup. Do not leave a test that assigns the old enum.

## Phase 6 — Docs

Add this single line at the top of each of these files, and do not edit the body:

`Superseded 2026-10-31: Signature is the only chemistry mode. The four pair overrides are removed. Legacy chemistry is gone. Prime and Surge stay off.`

- `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V1.md`
- `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V2.md`
- `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V3.md`
- `Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_HANDOFF.md`
- `Docs/Combat/Design/STREAMLINE_IMPLEMENTATION_AUDIT_V1.md`
- `Docs/Combat/Design/STATUS_PRIME_SURGE_GUIDE_V1.md`
- `Docs/Combat/Design/HP_SURVIVABILITY_V1.md`
- `Docs/Combat/COMBAT_ISSUES_MASTER_V2.md`

Do not edit any other doc. Do not edit `Docs/GameTheory/`.

## Phase 7 — Manifest

On the full tree, re-export `backend/Chainbound.BattleService/manifests/gameplay-manifest.json` once, using the project's existing export. Do not hand-edit the JSON. If that export also refreshes the generated Supabase move tables, let it. Do not touch `Supabase/supabase/.temp/`. The slim snapshot used for the analysis did not contain the manifest, so do not invent a hash.

## Phase 8 — Verification checklist

- `rg "ChemistryOutputMode" Assets/Scripts` returns nothing.
- `rg "chemistryOutputMode" Assets` returns nothing.
- `rg "TryGetWallBreaker|ForkedAnchor|WallBreaker" Assets/Scripts` returns nothing.
- `CombatResolver.cs` contains no use of `splinterDamageMultiplier`.
- `enableChainMarks` still defaults to false, and the default asset still does not set it.
- The matrix asset still has 57 reactions, and exactly two of them are `BacklashType` (Burned→Bot, Bot→Mined).
- Edited `.cs` files are still CRLF.
- `git diff --name-only` does not list `Docs/GameTheory`, `AgentScripts`, or `Supabase/supabase/.temp`.
- The tests named in Phase 5 pass.
- The manifest was exported once, after the code edits, not before.

## Rollback

One commit contains this whole change, if you were told to commit. Revert that one commit. Do not also revert a `risk_marker` or catalog commit, because those are not part of this change. If you were not told to commit, `git checkout --` the files you touched, and do not push.

## Out of scope, on purpose

- `risk_marker` and `UtilityStatusAI` scoring
- Deleting the 51-entry `StatusCatalog.asset`
- Deleting producerless status ids or the seven pre-existing orphan enum ids
- Fixing Defueled's owned-stage hole
- Typeless inheritance, new moves, species HP, the taper, same-hit Shattered timing, and turning on Prime and Surge
