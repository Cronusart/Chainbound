# Bound encyclopedia • review pass

Use Unity 6000.0.24f1, uGUI and Input System 1.11.1. In Play Mode open a normal Chainling detail in the Player Menu. On **ChainlingDetailScreen** choose **Preview Bound encyclopedia in Play Mode**. This local override ends on Hide. It neither binds nor looks up a cover.

- **Preview Atlas** takes a 1024 × 512 texture. For a quick orientation check use an asymmetric design with arrows at the head. Clear it to test **Preview Art** (a rectangular unrotated sprite), then clear both to test the live portrait.
- Motion Tilt is opt-in. Tune opening time, zoom limit, leather tint (fallback), foil and thickness here. Disable the presentation to revert on next Show.

## Artist template v1

Start with `Assets/Resources/BoundTome/TomeTrim.png`. Export an opaque sRGB RGB8 PNG, 1024 × 512, at most 4 MiB. Coordinates start at top left; right/bottom bounds are exclusive. Do not rotate or mirror. Density is 4 texels per construction tick (64 per model unit) at the reference thickness. Keep the trim strip unchanged. Extrude each island’s outer pixels 12 px into its gutter, including corners. Nearest islands are separated by 32 px. No mipmaps.

| Surface | x range | y range | Keep lettering and faces inside |
| --- | --- | --- | --- |
| Front, hinge left | 16–344 | 28–484 | x 80–296, y 112–400 |
| Back, hinge right | 376–704 | 28–484 | x 424–640, y 112–400 |
| Spine, head up | 736–832 | 28–484 | x 752–816; avoid raised bands |
| Fixed trim swatches | 864–992 | 0–512 | No edits |

Spine bands interrupt long titles; use small marks between bands. The board frame, studs, latch, ribbons, paper edges and rims use fixed trim or separate geometry. A front-only illustration is a panel preview, never a wrap. The default atlas uses white islands tinted by the fallback leather color; approved wraps display untinted.

The two OBJs are generated grid models, not exports from Crocotile. For the final art pass preserve the origin at the hinge, 16 ticks per unit, +Y up, board 82 × 114 ticks, spine 24 ticks, material slot 0 and UV0. The readable model meshes are projected into the masked canvas; the per-book material supplies its URP `_BaseMap` to those surfaces. No modification of academy props or shared materials.

## Production hookup

Both copies of `profile_get_chainlings` read confirmed receipts for the authenticated profile and configured `CHAINBOUND_SOLANA_CLUSTER` (devnet or mainnet-beta). Archive output, recorded cover address and cluster flow through the existing roster snapshot. The optional IBoundCoverSource can supply a verified local panel by archive address. Otherwise the screen requests a published wrap at this new convention on the configured Supabase project:

`/storage/v1/object/public/chainbound-ownership-metadata/covers/v1/<cluster>/<cover_asset_address>.png`

Before rollout, deploy the appropriate handler and stage reviewed, immutable wraps under publisher-only write access. Check artwork, bleed and fixed trim before publishing. The client checks origin, identifier format, MIME, size and PNG header; it does not attest to artist approval. No deployments or uploads are part of this change. A missing wrap leaves the portrait. A missing receipt does not establish Bound state. Do not consult the consumed input's live balance. Bind still consumes one owned book cover and either a Stamped move or a cosmetic skin.

## Review in Unity

1. Run Edit Mode BoundBookInspectionTests and ChainlingDossierPrefabTests. Inspect the two OBJ material remaps, upright art, fixed trim and per-book isolation. Compare an ordinary dossier and post-capture naming against main.
2. At 1× drag to tilt. Pinch off-center, pan, reverse pinch and lift each finger first. Neither release opens the index. Check the wheel, triggers, right stick, motion with and without a sensor, and suspend/resume. Verify separate touch pointers on Seeker.
3. Tap or submit at maximum zoom. Scrub the opening while paused: the right page is under the board; the left rides its inside. Verify the index and controller corners at 20:9 and 16:9. Inspect TMP text, portrait, clipping, color and scroll masks; check for vertical inversion on device.
4. Open all five sections. Compare the settled spread with the live dossier. Verify left/right wrap, explicit targets, up/down navigation, rapid input, Back to index, fold shut, then exit. Hide mid-turn, reopen an ordinary dossier and verify focus, footer and paper angles.
5. Use a confirmed test receipt, a missing file, a wrong-size PNG and an interrupted download. Switch entries mid-request. Profile repeated opens, turn frame time, temporary textures, draw calls and memory on Seeker.

During a turn the view captures canvas meshes before and after the existing sheet swap, then bends a two-sided leaf over the incoming live sheet. The swap runs before lift to expose the destination without duplicating the dossier. At rest the live controls span both pages. This differs from the permanent camera-and-raycast approach in BOUND_ENCYCLOPEDIA_BOOK_PRESENTATION_v1.md. Verify in Play Mode before release; source checks cannot validate rendering.
