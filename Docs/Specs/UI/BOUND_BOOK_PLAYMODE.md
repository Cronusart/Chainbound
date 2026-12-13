# Bound encyclopedia • review pass

Use Unity 6000.0.24f1, uGUI and Input System 1.11.1. In Play Mode open a normal Chainling detail in the Player Menu. On **ChainlingDetailScreen** choose **Preview Bound encyclopedia in Play Mode**. This local override ends on Hide. It neither binds nor looks up a cover.

- **Preview Atlas** takes a 1024 × 1024 texture. For a quick orientation check use an asymmetric design with arrows at the head. Clear it to test **Preview Art** (a rectangular unrotated sprite), then clear both to test the live portrait.
- Motion Tilt is opt-in. Set Preview Style to Tome, Field, Oak, Star, Iron, Tide, Silk or Ember and invoke Preview again. Tune opening time, zoom limit and foil here. Disable the presentation to revert on next Show.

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

During a turn the view captures canvas meshes before and after the existing sheet swap, then bends a two-sided leaf over the incoming live sheet. The swap runs before lift to expose the destination without duplicating the dossier. At rest the live controls span both pages. This differs from the permanent camera-and-raycast approach in BOUND_ENCYCLOPEDIA_BOOK_PRESENTATION_v1.md. Verify in Play Mode before release; source checks cannot validate rendering.
