# Bound encyclopedia • review pass

Use the Unity version in `ProjectSettings/ProjectVersion.txt` and the uGUI and Input System versions in `Packages/manifest.json`. Enter Play Mode in the normal game with MobileServices and an occupied party slot. Open **Player Menu → Chainlings**, focus that slot and choose **Tools → Chainbound → Preview Bound detail for focused Chainling**. Return focus to Game view. This invokes the normal party detail route, including the stack transition and HUD. The one-shot override requests a local cover on that detail's next Show. It does not create a second canvas, change a roster entry, fetch a wrap or bind anything. The normal panel actions are still live; use a test profile for editing.

To repeat without going back to the party, open the **ChainlingDetailScreen** component menu and choose **Preview Bound encyclopedia in Play Mode**. Tune **Open Seconds** (0.74), **Turn Seconds** (0.72), **Inspection Angle** and **Maximum Zoom** on the running instance. Try 1.5 seconds to inspect the lower corner pickup and the reverse face. The Editor command is absent from player builds.

| Input | Expected result |
| --- | --- |
| Select party slot → preview | Book has focus. The frame, D-pad, A/B and system buttons stay visible. |
| Tap inside the book viewport or A / Submit | Return from tilt/zoom, open to BookPage, focus Summary. No double activation. |
| Up/down, A or tap row | 1 Summary → SummaryPage; 2 Moves → MovesPage; 3 Learn → LearnablePage; 4 Style → StylePage; 5 Growth → GrowthPage. Compare each to the same entry's ordinary dossier. |
| D-pad left/right on a section | On single-sided controls, turn one leaf. On Style, cross between the options and actions; turn from an outside edge or Back. |
| B / Back | Section → index with previous row selected → closed inspection → party. |

At 320 × 144 the outer slot is x 66–254 and y 7–142 from the top. The book viewport reserves the HUD tab and footer, using y 18–128. The two facing leaves and printed meshes share the same horizontal and vertical fit. The paper is slightly inset to keep the boards visible. Check that the printed and live page coincide on the handoff. The leaf has 32 columns and 12 rows. The outer tail corner begins first; the head follows, then the sewn edge. Reverse turns mirror the horizontal direction.

- **Preview Atlas** takes a 1024 × 1024 texture. For a quick orientation check use an asymmetric design with arrows at the head. Clear it to test **Preview Art** (a rectangular unrotated sprite), then clear both to test the live portrait.
- Motion Tilt is opt-in. Set Preview Style to Tome, Field, Oak, Star, Iron, Tide, Silk or Ember and invoke Preview again. Tune opening time, zoom limit and foil here. Disable the presentation to revert on next Show.

## Spread checks

- For each of the eight styles, sweep both tilt axes to the stops and back. Inspect the head, tail and spine at each corner of the tilt range. No paper should show through the binding or raised bands. Check that a distinctive top-left mark lines up with the art when opening.
- Index: binding details on the left, five selectable entries on the right. Check dark ink, cover-colored focus with white lettering, and no dossier paper, punches, clips, tape or staples. Compare Tome and Field.
- Turn slowly in both directions. Check readable glyphs instead of rectangles, including the stationary half, fallback characters and the back of the curl. Check masked rows and compare the final frame to the live controls. Verify delayed inventory and equip refreshes.

| Section | Left leaf | Right leaf |
| --- | --- | --- |
| Summary | Portrait, rank, XP and identity | Report, notes and loadout |
| Moves | Selected move details | Equipped slots |
| Learn | Next roll and selected move | Learnable moves |
| Style | Preview and actions | Options |
| Growth | Progression and nature | Radar and records |

- On Style, scroll to a lower option. Press Left → Revert, Left → Save, Right → Revert, Right → the same option. Verify that no option changed. From Save, Left turns to Learn. From an option, Right turns to Growth. Repeat with the HUD and keyboard. Back still returns to the index.
- On Summary, read all six report lines at phone size, especially RANGED ATK / DEF. Confirm grade colors and visible separation of HP and verdict. On Growth, all five icons should be outside the graph grid and share the binding accent. Compare two different covers.
- Check all five index leaders occupy the same centered column. Let the highlight pulse, then slow the hinge motion and inspect the first 22% of opening and last 20% of closing. No index paper should appear on the outside cover, even with a partner wrap or after zooming.
- Scroll every list to its end and return. Reopen an unbound dossier and verify default colors, decoration, portrait, original columns and focus.
- For local credit checks set **Preview Artist** before previewing. For real books add optional `title` and `artist` fields on the exact cluster/cover assignment in BookStyles.json. The UTC date uses the confirmed binding timestamp returned by profile_get_chainlings as archived_at_unix. Deploy the updated roster handler for this field. With missing metadata or in preview, expect species instead of an invented date, and edition instead of an invented credit.

## Artist setup

See [the artist and Crocotile guide](BOUND_BOOK_ARTIST_GUIDE.md) for measured bounds, editable islands and replacement steps. The catalog at Assets/Resources/BoundTome/BookStyles.json keeps geometry and palette separate from Bind. Add an assignments entry with cluster, cover (recorded cover address), and style (exact local id) per approved asset. Unmapped assets use Tome. This change ships no invented addresses. Repack older wraps with the new shaped islands before use.

## Production hookup

Both copies of `profile_get_chainlings` read confirmed receipts for the authenticated profile and configured `CHAINBOUND_SOLANA_CLUSTER` (devnet or mainnet-beta). Archive output, recorded cover address and cluster flow through the existing roster snapshot. The optional IBoundCoverSource can supply a verified local panel by archive address. Otherwise the screen requests a published wrap at this new convention on the configured Supabase project:

`/storage/v1/object/public/chainbound-ownership-metadata/covers/v3/<cluster>/<cover_asset_address>.png`

Before rollout, deploy the appropriate handler and stage reviewed, immutable wraps under publisher-only write access. Check artwork, bleed and shaped islands before publishing. The client checks origin, identifier format, MIME, size, PNG header and decoded RGB palette; it does not attest to artist approval. No deployments or uploads are part of this change. A missing wrap leaves the portrait. A missing receipt does not establish Bound state. Do not consult the consumed input's live balance. Bind still consumes one owned book cover and either a Stamped move or a cosmetic skin.

## Review in Unity

Use stock, partner and fallback panels. Verify the default 1.0 Bookmark Sway on a fast reversal and on release. The free end should trail, settle and never separate from the body. Repeat at 0 with motion disabled, at 30 and 60 fps, with drag, right stick and attitude. Check that re-entering, suspending and opening mid-flick do not restart an old impulse. Inspect both perimeter seams and compare unmapped covers to Tome. Manually assigned preview textures should also come from the v3 exporter, with point filtering and no mips.

1. Run Edit Mode BoundBookInspectionTests and ChainlingDossierPrefabTests. Inspect the two OBJ material remaps, upright art, shaped islands and per-book isolation. Compare an ordinary dossier and post-capture naming against main.
2. At 1× drag to tilt. Pinch off-center, pan, reverse pinch and lift each finger first. Neither release opens the index. Check the wheel, triggers, right stick, motion with and without a sensor, and suspend/resume. Verify separate touch pointers on Seeker.
3. Tap or submit at maximum zoom. Scrub the opening while paused: the right page is under the board; the left rides its inside. Verify the index and controller corners at 20:9 and 16:9. Inspect TMP text, portrait, clipping, color and scroll masks; check for vertical inversion on device.
4. Open all five sections. Compare the settled spread with the live dossier. Verify left/right wrap, explicit targets, up/down navigation, rapid input, Back to index, fold shut, then exit. Hide mid-turn, reopen an ordinary dossier and verify focus, footer and paper angles.
5. Use a confirmed test receipt, a missing file, a wrong-size PNG and an interrupted download. Switch entries mid-request. Profile repeated opens, turn frame time, temporary textures, draw calls and memory on Seeker.

During a turn the view captures canvas meshes before and after the existing sheet swap, then bends a two-sided leaf over the incoming live sheet. The swap runs before lift to expose the destination without duplicating the dossier. At rest the original controls are live in their assigned columns. The Bound layout is removed before each sheet change and on exit. This differs from the permanent camera-and-raycast approach in BOUND_ENCYCLOPEDIA_BOOK_PRESENTATION_v1.md. Verify in Play Mode before release; source checks cannot validate rendering.
