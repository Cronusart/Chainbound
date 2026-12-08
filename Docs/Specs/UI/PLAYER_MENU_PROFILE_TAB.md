# PLAYER_MENU_PROFILE_TAB — Academy ID card

**Status:** implemented 2026-12-02 (commits `870ddd2d`, `322b1c37`). Replaces the demo v1 career sheet.  
**Card prefab:** `Assets/Prefabs/UI/PlayerMenu/AcademyIdCard.prefab`, nested in
`Assets/Prefabs/UI/PlayerMenu/ProfileView.prefab` (`IdCardStage/CardMount/AcademyIdCard`)  
**Tab asset:** `Assets/Data/UI/PlayerMenuTab_profile.asset` (`tabId: profile`)  
**Titles:** `Assets/Data/UI/ProfileTitleCatalog.asset` · **Share copy:** `Assets/Data/UI/ProfileShareCopy.asset`

---

## Purpose

The Profile tab is the player's Chainbound Academy student ID, in the dossier's paper-and-stamp language (Resurrect 64
inks, PixeloidSans stamps, PixeloidMono typing, the `Assets/Sprites/UI/Dossier/` kit). The front is the card a player
shares; the back is the career record. Share renders the card alone, crisp, with the gear the player wears.

---

## Layout

Profile uses Profile A, the unified dossier, from `HANDHELD_HUD_SAFE_AREAS_AND_VISUAL_LANGUAGE.md`:

- **`IdCardStage`:** sits in `PrimaryCenter`, stopping below the controller HUD's top-centre notch: (0.206, 0.014) →
  (0.794, 0.889). At the full 0.951 the notch hid the middle of the card's header.
- **`CardMount`:** scales the card to fit the slot: 0.95 at 20:9, 0.96 at 1920 × 1080, 0.91 at 21:9 (2560 × 1080).
- **`Controls`:** sit outside the card, so they never appear in the shared image. They hold `FocusLine` (one line about
  what just happened), `TURN OVER` and `SHARE`. Both buttons are touch targets of at least 84 canvas units.
- **`ProfileSheet`:** the old career sheet stays in `ProfileView`, turned off.

### Front

| Area | Contents | Source |
|---|---|---|
| Header | Stamp `CHAINBOUND ACADEMY · STUDENT ID`; typed line with the student number and enrolled date | Student number: a hash of the profile id (never the id), `No. pending` without one. Enrolled: `profile_get_stats.enrolled_at` |
| Photo | The character in their gear, down-facing idle at an integer scale, taped in | `ProfilePortraitTurntable` photo mode, `EquipmentAppearance` |
| Gear | HEAD and BODY chips. The caption above the frame carries the slot and rarity (`Body · Legendary`), so the chip itself holds the icon, the name and the effect. The name shrinks 26 → 18 and the effect 20 → 16, enough for every wearable in the catalog at its strongest effect. `Nothing on file` when empty | `EquipmentWorkbench` wearables, else equipped utility gear (`Head · Utility`, `Capture gear`) |
| Identity | `$NAME`, the earned title, a GUEST / SECURED stamp. A 16-character name (the server's limit) fits at full size | Session name, then stats. SECURED only with a profile. Title from `ProfileTitleCatalogSO` |
| Hero stats | CAPTURES, WINS, SPECIES x/18 with a bar | Species: the register's filed count when the server sends it, else unique species |
| Partner | The party lead's `DossierPortrait` idle on its type pedestal, with stars; the name shrinks 28 → 22 to fit a 12-letter nickname | Lowest filled party slot |
| Achievements | Eight stamps: the five capture achievements, then 5 species, 9 species, All 18. Earned ones are inked; open ones are dashed with `?` | `capture_achievements`, `capture_achievement_catalog`, register count |

### Back: career record

`UNIQUE SPECIES`, `CAPTURES`, `ENTANGLED`, `WINS`, `LOSSES`, `KOS`, `KO'D`, `RAM EARNED`, `RAM SPENT`, `REBIRTHS`,
`STAR UPS`, plus the capture record. Zeros stay visible. Live RAM stays on the hub panel.

The capture record opens with `Captures 3 of 5 tries (60%)`. Captures come from the career totals and tries from the
capture record, which can hold fewer (it started counting later, or an older server leaves it out); then the line reads
`Captures 42` with no rate.

### Titles

`ProfileTitleCatalogSO` holds a ladder; the card shows the last rung reached. The default ladder:

| Title | Needs |
|---|---|
| Freshman | — |
| Field Recruit | 1 capture |
| Specimen Collector | 5 species |
| Arena Regular | 10 wins, 5 species |
| Senior Researcher | 25 captures, 9 species |
| Registrar's Pick | 60 captures, 40 wins, 14 species |
| Valedictorian | 18 species |

---

## Controls

| Input | Action |
|---|---|
| D-pad left / right, `TURN OVER` | Turns the card: a quick squeeze through edge-on to the other face. |
| A, `SHARE` | Shares the card image. Entering the tab never shares: the press that opens the tab is not counted. |
| B | Closes the tab. |

The screen claims the menu's content input while visible and releases only its own claim on Hide
(`MenuInputContextController.ReleaseContentInputHandler`), so a tab switch into Profile keeps the D-pad and A working.

---

## Equip highlight

Equipping a wearable or utility gear in the Inventory jumps here (`PlayerMenuController.SwitchToTab` with a
`PlayerMenuTabRequest`):

- The card shows its front.
- The gear chip gets a red NEW stamp slammed on, and the pencil circles it.
- `FocusLine` reads "Now wearing Signal Visor. Apprentice's Cap is back in your bag."
- The stamp stays through later rebinds (stats, gear or the partner arriving) without turning the card. An ordinary
  visit shows no stamp.
- B returns to the same Inventory row.

---

## Share image

`ProfileShareCardRenderer` binds a copy of the card prefab to the same model and renders its front offscreen:

1. **Render:** its own camera, at an integer scale (×2 by default, 2880 × 1920), with point filtering. The scale steps
   down to keep the longest side under 3200 px (readback memory on phones). The corners stay transparent.
2. **What it shows:** the card only. No menu, HUD or world, nothing squashed to a screen aspect, and the worn gear
   included.
3. **Write:** `ProfileCardNativeShare.WritePng` saves `chainbound-profile.png` in `Application.temporaryCachePath`.
4. **Share:** Android sends `ACTION_SEND` (`image/png`) with `EXTRA_TEXT` from `ProfileShareCopySO`; the default copy
   is `just checked $NAME's chainbound id`. In the editor, the path is logged and the focus line reads
   "Card image saved."
5. **Failure:** the focus line reads "Couldn't make the card image. Try again." or "Couldn't share the card. Try again."

### Android FileProvider

- Authority: `${applicationId}.fileprovider`
- The manifest provider is not exported and grants URI permissions.
- `Assets/Plugins/Android/res/xml/file_paths.xml` exposes `cache-path`.
- Share uses a `content://` URI. No storage permission.

---

## Server fields

`profile_get_stats` (v46) adds:
- `enrolled_at` (`player_profiles.created_at`);
- `capture_achievements` (id, name, description, `unlocked_at`);
- `capture_achievement_catalog` (every enabled achievement);
- the register counts `dex_available`, `dex_seen_count` and `dex_filed_count` (see [CHAINLING_DEX.md](CHAINLING_DEX.md)).

Older servers leave these out, and the card falls back:
- achievement names come from `ProfileCardModelBuilder.DefaultCaptureCatalog`;
- the species count comes from unique species.

---

## Authoring

- `Tools > Chainbound > UI > Player Menu Dev > Ensure Academy ID Card` (`AcademyIdCardAuthoring`) is add-if-missing and
  works in a temporary scene. It creates the card prefab and `ProfileView`'s `IdCardStage`, and fills in
  `ProfileTitleCatalog.asset`. Hand edits survive a re-run.
- `Rebuild Academy ID Card (discards edits)` asks first. The card is nested in ProfileView: change it in place rather
  than rebuilding it.
- Frames use the dossier kit scales: stamp and dashed frames at PPU multiplier 2.4, photo frames at 1.25. Dashed frames
  are Tiled.
- **Don't run `Ensure Profile View Prefab` on the current prefab.** It belongs to the old career sheet and rebuilds
  `ProfileView`'s children, which would remove the card stage.

---

## Tests

- **`AcademyIdCardPrefabTests`:** wiring, both faces inside the card, dossier fonts, palette inks, the stage slot and
  84-unit touch buttons, the party lead, the equip highlight across rebinds, the partner name fit, and every catalog
  wearable and effect on a gear chip without the ellipsis.
- **`ProfileCardModelBuilderTests`:** no-data fallbacks, the stable student number, titles, species from the register,
  achievements, gear and its caption, partner, enrolled date, SECURED only with a profile, the capture rate only when
  the tries cover the captures.
- **`ProfileShareCardRendererTests`:** ×2 = 2880 × 1920, the scale cap, transparent corners, the source card keeps its
  face, no leftover rig.
- **`MenuInputContextControllerTests.ReleaseContentInputHandler_OnlyClearsItsOwnClaim`.**

---

## Out of scope

X OAuth, Trenches on the card, choosing a title or partner (both automatic in v1), referral codes, live RAM on the card.
