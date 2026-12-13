# Rog's RAM onboarding

After the player picks a starter and Toby sends them off, Rog stops them in the gap between the Loom Lab's server racks. He explains RAM, teaches opening the Player Menu, points at the RAM shop on the hub's right-hand panel, and once the shop is open tells them it's always there. The menu closes and he offers a variant (skin) of their starter for 1,000 RAM.

Everything is built from sequence steps, conditions and assets. `Editor/RogRamOnboardingAuthoring.cs` (menu: **Tools > Chainbound > Narrative > Author Rog RAM Onboarding**) authors it. It writes dialogue text only into new or empty assets, and a line's camera only where it has none, so hand edits survive a re-run; steps and sequences are rewritten, and step assets no sequence uses any more are deleted. After `Apply`, run `EditIntro` so the intro picks up the current steps.

## Where it happens

| Piece | Value |
|---|---|
| Prefab | `Assets/Prefabs/World/NPC/RogLabSet.prefab`, placed once in `loom_lab.unity` |
| Rog | `Assets/Prefabs/NPC/Rog.prefab`, a variant of `NPC.prefab` (placeholder look), `npcId: rog` |
| Trigger | `Trigger_RogRacks`, `SequenceTrigger` id `trigger_rog_racks`, 6.6 x 3 x 3 at (0.2, 1.5, 21.1); starts unarmed, fires once |
| Spawn | `lab_before_racks` at (5, 0.49, 38), on Toby's side of the racks, facing the exit |
| Waypoints | `rog_intercept` (0.2, 0, 17.5) on the exit side of the gap; `rog_idle` (4.5, 0, 16.5), where he stands otherwise |

## Intro changes (`chainbound_intro_sequence`)

- **Starter checkpoint** (`intro_checkpoint_after_choose_starter`) now resumes at `lab_before_racks` instead of the lab door, so a player who quits after choosing still walks through the racks.
- **Rack gate**, inserted right after Toby's dispatch and before the intro completes:
  1. `Step_SetCheckpoint` `intro_rog_rack_gate` (label `rog_rack_gate`, `loom_lab`, `lab_before_racks`)
  2. `Step_Label` `rog_rack_gate`
  3. `Step_WaitForTrigger` `trigger_rog_racks` (arms it)
  4. **Rog's beat inline:** every step of `rog_ram_tutorial_sequence`, then every step of `rog_variant_offer_sequence`, by reference (the same step assets, so there is one copy to edit). The intro then carries on with `intro_releaseintrobarriers` and completes.
- **Why inline, not `Step_CallSequence`:** that step starts the called sequence as the main sequence. It stops the caller, so the intro would end after Rog's tutorial (skipping the offer and the intro's completion) and save the tutorial as the intro's progress. Rog's labels carry a `rog_` prefix because inlined they share the intro's label space.
- **Menu during the intro:** `GameplayMenuAvailabilityService` keeps the menu shut until the intro completes. Rog's beat lifts only that gate while it needs the menu (`Step_SetGameplayMenuAvailability` **AllowDuringIntro**, token `rog_menu`) and restores it with **Release** on every way out. Suppressions, the PlayerMenu input lock and the on-screen keyboard still close the menu.
- **Reynard** (`coffee_reynard_checkin_sequence`) skips his Menu read-along card once `rog_ram_tutorial_done` is set.

## `rog_ram_tutorial_sequence`

1. Lock input, claim Rog, walk him to `rog_intercept`, face each other.
2. Already taught (`rog_ram_tutorial_done`)? Skip to the end.
3. Rog explains RAM (`Dial_Rog_Intro`).
4. Set `world.player.menu` (the menu is otherwise suppressed until Reynard) and `ram_shop_unlocked` (server-synced; it unlocks the shop on every device).
5. Unlock input, lift the intro's menu gate (`rog_menu`), then lock Movement only: the player can open the menu but can't walk off.
6. Show the `TutorialReadAlong_Menu` card (Y opens the menu), the same card style as move and jump.
7. Wait for the menu (25 s), then Rog nudges, wait 15 s more, then the step opens the menu for the player.
8. In the menu: a pulsing frame and a `RAM SHOP` caption on the hub's RAM row (`hub.ram_shop`). Wait for the shop (30 s, then it opens the shop for the player). If the menu closes first, Rog points back at it and the prompt loops.
9. Rog's last line shows inside the menu over the shop (`Dial_Rog_ShopOpen`: "It's here whenever you need to re-up."). A or a tap advances; the shop's buttons don't react meanwhile.
10. Close the menu, set `rog_ram_tutorial_done`, restore the menu gate, unlock input.

If the menu can't open here (scene or availability gate), Rog says so and the shop stays unlocked for later.

## `rog_variant_offer_sequence`

Also what talking to Rog runs (`rog_profile` rule, trigger `rog_offer`), so the offer stays open. From his interaction it runs as an NPC child track (`SequenceOnTrigger`), so the menu steps jump through `SequenceRunner.JumpToLabel(context, label)`: the track that owns the step's context, not whichever track ran a step last.

1. Claim Rog, face each other, `Step_ResolveStarterOffer`: the starter's species, its offer in `StarterVariantOffers.asset`, the price (`offer_price`), and a short refresh of the wallet's cosmetics. No starter yet: "Get yourself a partner first."
2. A flavor line per starter (Validape, Gilarime, Kitsauto, or a generic `{starterSpecies}` line).
3. `offer_start`:
   - already owned (the variant is in the wallet) → small talk;
   - not live → "my tailor's still stitching", and nothing is sold;
   - enough RAM (`ConditionRamBalanceAtLeast offer_price`) → **Accept / No thanks**;
   - otherwise → "You've got {ramBalance}" and **Buy RAM / No thanks**.
4. **Buy RAM** unlocks input, lifts the intro's menu gate, and opens the shop on the pack that covers the price (the $9.99, 1,100 RAM pack from zero) under a banner such as "ROG · KITSAUTO VARIANT · 1,000 RAM · YOU HAVE 120 RAM". When the menu closes, the gate is restored, Rog says "Back already" and the offer starts over with the new balance.
5. **Accept** runs `Step_PurchaseOffer`: purchased → thanks; insufficient → back to Buy RAM; unavailable → stitching; anything else → "try me again in a bit".
6. **No thanks** → "Come back any time." Always: set `rog_variant_offer_seen`, send Rog to `rog_idle`, release him, unlock input.

## Offers (scaffold; nothing sells yet)

- Skins are wallet-owned (Ownership Spine). No starter skin exists on chain, so every offer in `StarterVariantOffers.asset` is unreleased (`released: false`, empty `variantId`) and release builds always reach "still stitching".
- `OfferRuntime` holds the purchase service. The default `UnavailableOfferPurchaseService` answers "unavailable"; it is the seam for the future on-chain skin purchase (closed-beta allowlist applies then).
- Ownership comes from the wallet's cosmetics (`ICosmeticInventoryService`), never from a flag.
- **Dev only:** `PlayerMenuDevConfigSO.forceLiveOffers` (Editor and development builds) releases every offer and installs `DevOfferPurchaseService`, which checks the RAM balance against the price and grants the offer for the session without spending RAM, so every branch can be played.

To release a starter's offer: mint the skin, put its cosmetic id in `variantId`, wire a real `IOfferPurchaseService`, then tick `released`.

## New reusable pieces

| Piece | Use |
|---|---|
| `Step_WaitForPlayerMenu` | Wait for the menu to open, close, or show a screen; timeout and "closed first" labels |
| `Step_SetPlayerMenuOpen` | Open (hub) or close the menu; a label when it can't open |
| `Step_OpenRamShop` | Open the shop with a target, reason and speaker (deep link) |
| `Step_ShowMenuGuide` | Point at a `MenuGuideAnchor` id with a caption, or hide the pointer |
| `Step_PlayMenuDialogue` | An NPC's lines inside the open menu (`MenuNarrativeOverlay`) |
| `Step_ResolveStarterOffer`, `Step_PurchaseOffer` | Resolve and buy an `OfferCatalogSO` offer |
| `ConditionRamBalanceAtLeast`, `ConditionOffer` (Owned / Live) | Branch on RAM and offers |
| `{starterSpecies}`, `{ramBalance}` | Dialogue tokens |

World dialogue takes an All input lock, which closes the menu, so lines that must show while the menu is open go through `Step_PlayMenuDialogue`. Rog's world lines use the speaker camera: each line's camera is `DefaultShot1` aimed at the dialogue's speaker (`SequenceSpeaker`, `speakerNpcId: rog`), as Toby's lines are.

| Engine addition | Use |
|---|---|
| `Step_SetGameplayMenuAvailability` **AllowDuringIntro** | Lifts only the intro gate (`GameplayMenuAvailabilityService.AcquireIntroExemption`); **Release** with the same token key restores it |
| `SequenceRunner.JumpToLabel(SequenceContext, string)` | Jumps the main sequence or child track that owns the context; for steps that branch after waiting |

## Fail-safes

- Quit mid-beat: Continue resumes at `rog_rack_gate` on Toby's side; the trigger is re-armed, and `rog_ram_tutorial_done` skips a tutorial already seen.
- Every menu wait has a timeout or a branch; after the nudges the steps open the menu or the shop themselves.
- NPC, card, guide and flag steps skip on failure, so a missing NPC or presenter never aborts the intro.
- Input locks and NPC claims end with the sequence. The menu-gate token is released explicitly on every path (a sequence that completes normally does not release context tokens).

## Testing

- Edit Mode: `RogRamOnboardingAuthoringTests` (every jump lands on a label, labels are unique per sequence, step GUIDs are unique, the tutorial order, the offer branches, the menu gate lifted and restored on every way out, the speaker camera on every world line, the intro's inlined beat, Reynard's skip, the lab set and its placement), `OfferRuntimeTests`, `GameplayModePolicyTests` (the intro exemption), `SequenceRunnerContextJumpTests`.
- Play Mode, 2026-12-09 (loom_lab through Bootstrap, an offline probe profile, gamepad):
  - The tutorial: trigger, Rog's walk, intro lines, flags and the shop unlock, the read-along card, the nudge, the in-menu line, the menu closing, the locks released.
  - The offer with `forceLiveOffers`: Accept with 1,200 RAM; Buy RAM with 120 RAM (the shop opened on the $9.99 pack under Rog's banner, then "Back already" and the offer again); No thanks; and "still stitching" with offers not live.
  - The shop at 16:9: the entrance, and the purchase celebration (stamp, confetti, the balance counting up).
  - That run used the menu's dev override, because the intro gate kept the menu shut, and it found `Step_CallSequence` ending the intro.
- Play Mode, second pass the same day, with the fixes and no menu override: a fresh offline profile through the rack gate and Rog's inlined beat as one main sequence.
  - The menu stays shut by the intro gate until Rog lifts it, opens with Y, and is shut again once his beat ends.
  - The guide frame sits on the hub's RAM row. D-pad Right reaches the RAM entry from the tab list, Left goes back, and A opens the shop.
  - The speaker camera frames Rog. The Buy RAM banner reads "ROG · KITSAUTO VARIANT · 1,000 RAM · YOU HAVE 120 RAM".
  - The beat ends with every lock released.
  - Two bugs found and fixed on the way:
    - `PersistentPlayerMenuHost` stretched the menu's root canvas on every access, which collapsed the layout until the canvas's next update; the guide frame, measured in LateUpdate, landed half a screen off.
    - A menu selectable that was focused when the menu closed kept its focus ring (`MenuSelectableFocusVisual` now clears it on disable).
- Not yet checked: the whole intro from a new game (the rack gate onwards was run on its own, since the intro's last steps write the intro-complete flag), touch input, quitting mid-beat, and an existing post-intro profile.

## Open items

- Rog's art and portrait (he uses the generic NPC look and no portrait).
- Starter skins and their purchase path.
