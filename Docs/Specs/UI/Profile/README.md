# Chainbound — Player Profile (Academy ID card)

The in-game **Profile** tab under `PlayerMenuRoot` is a Chainbound Academy student ID card in the unified-dossier centre
slot. The front is the shareable card; the back is the career record.

## Source of truth (Unity)

| Asset | Path |
|---|---|
| Host | `Assets/Prefabs/UI/PlayerMenu/PlayerMenuRoot.prefab` |
| Profile tab | nested `ProfileView` → `Assets/Prefabs/UI/PlayerMenu/ProfileView.prefab` |
| Card | nested `AcademyIdCard` → `Assets/Prefabs/UI/PlayerMenu/AcademyIdCard.prefab` |
| Screen | `Assets/Scripts/UI/MenuNavigation/ProfileMenuScreen.cs` |
| Card view and model | `Assets/Scripts/UI/MenuNavigation/Profile/` (`AcademyIdCardView`, `ProfileCardModelBuilder`, `ProfileGearChipView`, `ProfileAchievementStampView`, `ProfileShareCardRenderer`, `ProfileTitleCatalogSO`) |
| Photo | `Assets/Scripts/UI/MenuNavigation/ProfilePortraitTurntable.cs` (photo mode) |
| Titles | `Assets/Data/UI/ProfileTitleCatalog.asset` |
| Tab def | `Assets/Data/UI/PlayerMenuTab_profile.asset` |
| Layout spec | `Docs/Specs/UI/PLAYER_MENU_PROFILE_TAB.md` |
| Safe-area slots | `Docs/Specs/UI/HANDHELD_HUD_SAFE_AREAS_AND_VISUAL_LANGUAGE.md` (Profile A, `PrimaryCenter`) |

The canvas scaler on PlayerMenuRoot is landscape (`2670×1200`). The card stage sits in `PrimaryCenter`, and its mount
scales the card to fit.

## What Profile shows

- **Front:**
  - the header stamp and typed line, with the student number and enrolled date;
  - a taped photo of the character in their gear, with HEAD and BODY gear chips;
  - `$NAME`, the earned title, GUEST / SECURED;
  - CAPTURES, WINS, SPECIES x/18;
  - the party lead as partner;
  - an achievement strip of five capture achievements and three species milestones.
- **Back:** the career record (unique species, captures, entangled, wins, losses, KOs, KO'd, RAM earned and spent,
  rebirths, star ups).
- **Outside the card:** `FocusLine`, `TURN OVER` and `SHARE`. These never appear in the shared image.

Not on this tab: wallet address, profile UUID, edit-name, live RAM balance, inscriptions, stamps, candy rolls.

## Layout rules

1. All Profile content stays in `PrimaryCenter`. The lower corners stay clear of the controller pads.
2. **A = Share, D-pad left / right = turn the card, B = close.** The press that opens the tab never shares.
3. `TURN OVER` and `SHARE` are touch targets of at least 84 canvas units, outside the card.
4. Typography is the dossier's: PixeloidSans with the stamp material, PixeloidMono with the typed material. Inks are
   Resurrect 64 only.
5. Zeros stay visible on the back. Missing server fields fall back (see the spec) and never show as blanks.
6. The share image is the card alone, at an integer ×2 (2880 × 1920), with the gear included.

## Wireframes

| File | Purpose |
|---|---|
| `prof-01-main-844x390.png` / `1280x720`, `prof-v3-*` | Earlier ID-card studies that led to the shipped card |
| `prof-02-capture-844x390.png` / `1280x720` | The capture record study |
| `prof-03-safe-map-*.png` | Safe-area overlay and pad callouts |

## Authoring

`Tools > Chainbound > UI > Player Menu Dev > Ensure Academy ID Card` adds whatever the card or the Profile stage is
missing, and keeps hand edits.

**Don't run `Ensure Profile View Prefab` on the current prefab.** It belongs to the old career sheet and rebuilds
`ProfileView`'s children, which would remove the card stage. The old `ProfileSheet` stays in `ProfileView`, turned off.
