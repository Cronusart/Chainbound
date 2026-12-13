# Chainling dossier pages: SUMMARY, MOVES, LEARN, STYLE

Status: implemented 2026-11-28. Prefab: `Assets/Prefabs/UI/PlayerMenu/ChainlingDetailView.prefab`
(`DossierPageStack/SummaryPage`, `MovesPage`, `LearnablePage`, `StylePage`). The index sheet and the GROWTH page are
unchanged, except that GROWTH shares the binder punch holes.

## The idea

The dossier is a Chainbound Academy field file: papers that were filed, lost, and recovered. Each page is a different
academy form, typed up and stamped, held together with tape, paperclips, staples and a sticky note:

| Page | Form | What a player reads there |
|------|------|---------------------------|
| SUMMARY | Specimen record, form A-1 | Who this is and how it's doing: photo, stars, Cycle, XP to the next star, type, role, signature move, field notes, a report card graded from its nature, the loadout, where it lives. On a capture reveal: the move it was caught with, its rarity and odds |
| MOVES | Move requisition, form M-2 | The loadout slots, the owned moves that fit, and a card for the highlighted move |
| LEARN | Curriculum, form L-3 | The next roll (which star, its chance, XP still to earn) and every move it can learn, with its chance on that roll |
| STYLE | Portrait sitting, form S-4 | Cosmetics only: a live photo, each style slot, SAVE and REVERT |

It is an academy file, not a spy agency file: grades, forms, curriculum, red pencil.

## Shared page format

- **Header** (`Content/Header`): typed archive line, stamped page title, form name, file line
  (`NO. 012  ·  PG 2/5`: the species' place in `SpeciesDatabase` and the page number), and a double rule.
- **Punch holes** (`PunchHoles`, on the sheet itself): three binder holes with reinforcement rings. They are direct
  children of the sheet, so the dossier shows them only when that sheet is in front.
- **Columns**: the left third holds what you are looking at (photo, move card, sticky note). The right holds the list
  you browse, inside `Content/Viewport/Rows` (the page `ScrollRect`).
- **SUMMARY doesn't scroll** but keeps the page `ScrollRect`. Its viewport is `Content/Viewport`, an empty rect over the
  body's own area under the header, beside `Content/Body`. If the whole page were the viewport, the ScrollRect would
  centre the shorter body in Play Mode and lift the photo into the header. Edit Mode renders never show that, because
  ScrollRect only clamps while playing.
- **Type**: stamped labels use PixeloidSans with `PixeloidSans_Stamp.mat`. Typed text uses `PixeloidMono SDF` (built
  from `Assets/Sprites/UI/PixeloidMono.ttf`) with `PixeloidMono_Typed.mat`, the stamp shader at 55% strength.
- **Inks**: Resurrect 64 only. Green #547E64 for headers, teal #374E4A for text, dark #2E222F for names and values, red
  #B33831 for red pencil, warnings and NEW. Chips are filled ink with mint text, so they read on the sage rows.
- **Art kit** (`Assets/Sprites/UI/Dossier/`): tape (short, long), paperclip, staple, punch hole, stamp frame (9-slice),
  index card (9-slice), sticky note (9-slice), photo frame (9-slice), photo corner, photo vignette, coffee ring,
  red-pencil circle and its drawing frames (`dossier_pencil_anim/dossier_pencil_circle_anim1..6`, the last one the
  finished circle), dotted rule (tiled), dashed frame, padlock, chevrons. Sprites import at 100/6 pixels per unit,
  so **Set Native Size** gives the kit scale (6 canvas units per art pixel).

## SUMMARY (`ChainlingOverviewPanel`)

- Photo: the idle loop (`DossierPortrait`, unscaled time) on the party tab's type backdrop and pedestal colours
  (`ChainlingPartyTypeChromePalette`), taped in. Under it, a stamp gives where the Chainling lives
  (`IN PARTY  ·  SLOT 2` or `IN PC STORAGE`).
- Stars and Cycle: a copy of the GROWTH rank row, then the XP bar and `312 XP TO STAR 4` / `XP TO MASTERY`.
- Record: name, species and its rarity, a trait stamp (ENTANGLED with its type, MUTANT, or BOUND), and form fields for
  TYPE, ROLE (`SpeciesCombatRoleResolver`) and SIGNATURE MOVE (`flagshipMove`).
- Field notes: the species description on a paperclipped index card.
- **Move at capture** (capture reveals only): the move a Chainling is caught with is a draw, like its nature. So on a
  capture reveal the field notes card gives way to a stapled MOVE AT CAPTURE card beside the report card
  (`Cards/CaptureMoveCard`, subtitled LUCK OF THE DRAW).
  - **Hit:** the card shows the move with its type icon and meta, and its rarity as a rubber stamp in that rarity's ink.
    The stamp is never circled; only the report card's grade gets the red pencil (the user's call, 2026-11-29). The
    footer reads `EQUIPPED IN SLOT 1` and gives the odds of that draw (`3% CHANCE`).
  - **Miss:** a capture that came with no move reads NO MOVE, stamped NONE, with the odds of getting one:
    `10% OF STAR 1 CAPTURES COME WITH A MOVE`.
  - **Odds:** a capture rolls the star gate (10% at star 0-1, up to 50% at star 5, +5% entangled), then draws from the
    species pool by authored weight × rarity weight (`ProgressionKnownMoveRoll`). The printed odds come from
    `ProgressionKnownMoveRoll.GetMovePercent` / `GetAnyMovePercent`, which read the same pool, gate and draw weights.
    `ProgressionKnownMoveRollOddsTests` checks them against 40,000 rolls.
  - **Where the move comes from:** the capture's own snapshot (`knownMoveId`). It isn't stored, and roster rows don't
    carry it, so the Player Menu never shows the card. On an authoritative capture, `ChainlingCaptureDossierPresenter`
    copies it onto the hydrated server row when that row holds the move.
  - **Tuning in the prefab:** the rarity inks are serialized on `ChainlingOverviewPanel` (`commonInk` through
    `mythicInk`; the pip's hue in a Resurrect 64 ink that reads on paper).
  - **Wording:** avoids "Known", which names a move tier.
- Report card: grades read only the IVs this Chainling rolled (-5..+5 per stat), never its species' base stats or later
  Cycle picks, so they show its own potential. GROWTH still shows the exact IVs.
  - **Per stat:** a max roll (+5) is an S, about 1 stat in 11. Then 4 A, 2-3 B, -1..1 C, -3..-2 D, -4 and below F.
  - **Overall:** S only for a perfect roll, every stat at +5 (about 1 capture in 1.8 million). Otherwise the letter
    comes from the IV total: 12+ A (about 7%), 5+ B, -4+ C, -11+ D, below F. It is circled in red pencil, with MAX HP
    beside it.
  - **The circle** (`ReportCard/PencilCircle`, a `DossierPencilMark` wired to `overallGradeCircle`) holds the drawing
    frames in order and shows the last one at rest. Swap or add frames, or change `frameSeconds` (0.07 s), on that
    component.
  - **S marks:** S is inked in prize-ribbon blue, and an overall S reads TOP OF THE CLASS.
- **Capture slam**: the first time SUMMARY lands during a capture reveal, two marks slam onto the page (`DossierSlam`).
  - **Order:** the move's rarity stamp drops at 0.3 s, then the overall grade at 0.85 s (`raritySlamDelay`,
    `gradeSlamDelay` on the panel). Each lands 0.2 s after it drops.
  - **Each slam:** the mark drops from 2.4× and lands with a squash that jolts its card and a stamp thud
    (`captureStampSound` = `LIBRARY_STAMP_IMPACT` on the screen).
  - **The circle:** once the grade's squash settles, its red pencil circle is drawn in frame by frame
    (`DossierPencilMark.DrawIn`, about 0.4 s). Closing the dossier mid-slam leaves the finished circle.
  - **Only once:** both marks stay out of sight until then. Turning back to SUMMARY doesn't replay the slam, and the
    Player Menu never plays it.
- Loadout: a chip per equipped move (type icon, name, rarity pip).
- Decoration only: coffee ring, faded RECOVERED stamp.

## MOVES (`ChainlingMoveEquipPanel`)

- **Loadout**: one index card per slot. There are 4 slots, +1 per Cycle, up to 9 (`MoveLoadoutSlotRules`); empty slots
  read `EMPTY SLOT`, and a note names the Cycle that adds the next slot. A move costing two slots shows a `2 SLOTS` chip.
- **Moves that fit**: only owned moves that pass `SpeciesMoveEquipRules.Evaluate` for this Chainling. Chips: FREE, ON
  <name>, ESCROW, SEALED, IN LOADOUT, CAN'T FILE. FREE moves sort first, then locked ones, then moves on other Chainlings.
  Moves that don't fit are counted in one line: `+12 more owned moves don't fit a Compressed Chainling.`
- **Move card** (left): type, role and targeting, stats (`MoveDetailsCopy.Stats`), effect, and what a press does here.
- **Move at capture**: on a capture reveal, the slot holding the move it was caught with carries a blue AT CAPTURE
  rubber stamp (`SlotTemplate/StampSlot/AtCapture`; its ink, angle and position are authored, and code only shows or
  hides it). That move's card footer reads `It had this move when it was caught.` above the press hint. Only one slot
  is stamped.
- **Presses**:
  - On a filled slot: removes the move. A Chainling keeps at least one move, and sealed or escrowed moves stay put.
  - On a FREE move: files it in the first open slot.
  - On a FREE move with every slot full: swap mode. Focus jumps to slot 1, the slots show SWAP, and pressing a slot
    replaces that move. Pressing the move again cancels.
  - On an empty slot: jumps to the first FREE move.
  - During a capture reveal the page is read-only and a press explains why.
- While the inventory loads, the slots show the snapshot's moves rather than flashing empty.
- A capture with no server id yet (a practice capture, or a grant whose id hasn't arrived) keeps the snapshot's move in
  its slots after the inventory loads, and the page stays read-only. Unequipped inventory moves also have an empty
  owner id, so they are never matched to it.

## LEARN (`ChainlingLearnableMovesPanel`)

- **Next roll** (sticky note): `STAR 4 ROLL` or `MASTERY ROLL`, the chance to learn a move on that roll (circled in red
  pencil), the XP bar, and the XP still to earn. The footnote says each star-up rolls once at the new star's chance.
- **Rows**: every move in the species pool with its absolute chance on the next roll, from
  `MoveLearnPreviewUtility.BuildPreviewRows`. These are the same numbers as the post-battle star-up panel and the party
  tab. Each row also shows NEW or OWNED and a SIGNATURE stamp. A move gated to later stars shows `STAR 4+` instead of
  a chance.
- OWNED counts the snapshot plus the account's move inventory, as the party tab does: the Moves page passes the
  inventory on when it loads (`ChainlingMoveEquipPanel.InventoryLoaded`).
- **Move card**: like MOVES, with an odds line (`14% on the next roll  ·  stars 2-5  ·  2 copies owned`).

## STYLE (`ChainlingStylePanel`)

- Photo preview of the look on the page, with a stamp on a paper label: ON FILE (saved) or UNSAVED.
- Rows grouped as APPEARANCE (Variant, Aura, Party card, HUD card) and IN BATTLE (Idle, Flourish, Melee, Ranged, Hit,
  Swap in, Swap out, KO, Victory).
- A press (A or a tap on the row) steps to the next option the player owns. The chevrons at the row ends are touch-only
  (`DossierArrowZone`, not Selectables), so gamepad left/right still turns pages. Counters read `2/3`,
  `1/2  ·  +1 LOCKED` or `ONLY OPTION`, and a changed slot shows CHANGED.
- SAVE files the look through `IMenuVisualIdentityService` (same call as before); REVERT drops unsaved changes.
- `COSMETIC ONLY  ·  NO EFFECT ON STATS` sits under the photo.

## Navigation contract

- An open page is a vertical list in hierarchy order: the dossier collects the page's active, interactable Selectables,
  links them up and down, and wraps through BACK. Left and right turn pages, so no control may have horizontal
  navigation.
- Row templates are inactive `DossierRowView` buttons inside `Viewport/Rows`. Clones keep the template's explicit
  navigation, 60+ unit touch height, and orange outline focus frame (`MenuSelectableFocusVisual` with an authored
  `FocusFrame`).
- `ChainlingDossierFocusScroll` keeps the focused row inside the viewport.
- BACK / CONTINUE (`DossierFooter/ContinueButton`) has the same authored outline `FocusFrame` as SAVE and REVERT.
  `MenuSelectableFocusVisual` makes a solid frame at runtime when none is authored, which hides the label. SUMMARY has
  nothing else to select, so BACK takes focus there on every open.

## Editing in the prefab

Everything on these pages is plain prefab objects, so move, resize, recolour, re-font or delete freely. Code fills in:

- **Text**: names, values, counters, chips, stamps' wording.
- **Data-driven colours**: type backdrop and pedestal, report-card grade ink, chip fill, status-stamp ink. Chip and
  stamp inks are serialized on each panel (e.g. `freeInk`, `newInk`, `unsavedInk`).
- **Visibility**: empty labels, chips and stamps hide themselves; rows are cloned from the templates.

To restyle every row, edit its inactive template:

- MOVES: `LoadoutSlots/SlotTemplate`, `FitRows/RowTemplate`.
- LEARN: `Rows/RowTemplate`.
- STYLE: `Appearance/OptionTemplate`.
- SUMMARY: `Loadout/Moves/ChipTemplate`.

`DossierRowView` holds the references to a row's parts, so renaming children is safe.

**Rebuilding from code:** `Tools > Chainbound > UI > Player Menu Dev > Rebuild Dossier Pages (Summary, Moves, Learn,
Style)` (`ChainlingDossierPagesAuthoring`) regenerates the four pages and **replaces hand edits to them**; it asks
first. `Apply Chainling Dossier Page Wireframes` now routes the four pages through the same builder, so it also replaces
them. `Apply Chainling Book Index` no longer touches SUMMARY.

## Tests and probes

- `ChainlingDossierPrefabTests`: the authored structure, touch targets, navigation, the academy-file marks. They also
  check SUMMARY's scroll viewport (the body's own area, not the page) and that BACK's focus frame is an authored
  outline.
- `ChainlingDossierCopyTests`: grades, file line, XP line, slot note, counters, chips.
- `ChainlingDossierPagesTests`: opens the prefab against `ChainlingsMenuTestHarness` in Harness mode and checks Summary
  grades and loadout, the Moves fit filter, the Learn odds against `MoveLearnPreviewUtility`, and Style cycling with
  REVERT. It also covers the move at capture: the SUMMARY card for a Rare-or-better draw (name, rarity stamp and ink,
  no pencil, slot, odds) and for no move, the field notes outside a capture reveal, and the MOVES stamp on an unfiled
  capture and on a filed Chainling whose move sits in slot 2. The capture slam test checks that the marks and the grade's
  circle are held until SUMMARY first opens, slam once, end on the finished circle, and never slam in the Player Menu.
- `ChainlingDossierCopyTests` also pins the S grade: a max IV per stat, a perfect roll overall, blue ink, TOP OF THE
  CLASS.
- `ChainlingCaptureDossierFallbackTests`: the reveal names the move at capture on a hydrated row only when the row
  holds it.
- `ProgressionKnownMoveRollOddsTests` (Combat): the printed odds add up to the star gate, follow the rarity weights, and
  match 40,000 seeded rolls of `ProgressionKnownMoveRoll.TryRoll`.
- The `SignalJam.UI.MenuNavigation.Editor` assembly is not a Test Runner assembly; run these through a reflection
  runner (one class or test per `run_script` call: it stops at 30 s).
- `DossierPrefab_PixeloidLabelsUseStampInk` checks that every PixeloidSans label, the shared BACK button included, uses
  `PixeloidSans_Stamp.mat`. `Apply Chainling Stamp Ink` re-inks any label that loses it.
- Play Mode: `AgentScripts/DossierPagesProbe.cs` (Open, Page, Nav, Press, State, Shot, Back, Close) opens the dossier
  on its own overlay canvas in any scene and walks focus, page turns, equip, swap and style cycling.
  - **Capture reveal:** `Capture "index:rare|first|none"` opens it as `ChainlingCaptureDossierPresenter` does, and
    `Unlock` ends the name prompt.
  - **Slam:** `Slam "name:seconds:shotEvery[:shotFrom]"` presses A on SUMMARY and logs the page, both marks, each pencil
    frame and the stamp sound to `Temp/dossier_shots/name.txt`, with optional screenshots. Screenshots slow the frame
    rate, so time the slam from a run without them.
  - **Focus:** `Focus "seconds"` logs focus changes. Over main_menu, its own UI takes focus a few seconds after any
    probe step, so press A soon after `Unlock`.
  - **Real battle capture:** in Combat2_TestHarness, `BattleCapture` turns on the scene's disabled
    `CombatCapturePreviewHarness` in memory: the wild side passes and a practice capture locks without the hold
    minigame. Answer the name prompt with `Choose "No"`; `State` and `Slam` then act on the flow's own
    `CapturedChainlingDossier`. In battle the stamp sound goes through the menu SFX router on GameServices.
  - **LOG tab:** `BattleCapture` ends the action menu's turn the way confirming it does
    (`CombatActionSelectorBridge.CancelSelectionSession`) before submitting. The battle's LOG tab shows only while the
    menu waits for a choice, so it stays hidden through the whole capture and dossier (`LogTab` reports it). Submitting
    behind the menu's back leaves it waiting, which puts LOG over the dossier; players can't get there.
