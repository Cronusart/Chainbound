# Bound book • first playable slice

Unity 6000.0.24f1, uGUI, Input System 1.11.1. Use the regular Player Menu in Play Mode. Open an ordinary Chainling detail, then use the **ChainlingDetailScreen** component menu → **Preview Bound encyclopedia in Play Mode**. This is a local presentation override until Hide. It does not change inventory or mark a Chainling Bound. Avoid confirming any normal roster edits while previewing.

In the component's **Bound encyclopedia** foldout, set Preview Art to a rectangular unrotated sprite before invoking the command. Repeat with a portrait and a square. The default is the live portrait. Motion Tilt is opt-in. Tune opening time, zoom limit, board color, foil and page thickness here. Disable the presentation to revert on next Show.

## Review pass

1. With the controller overlay on, compare a normal dossier and post-capture naming against main. Neither should instantiate a book. Production uses the party archive indicator's existing state, not a wallet lookup.
2. Inspect at 1×. Drag to tilt, pinch off-center, pan, reverse pinch, and lift each finger first. No pinch should open the index. Check wheel and triggers; right stick tilts or pans. Try motion with and without a device sensor, then suspend/resume.
3. Tap or submit at full zoom. Scrub a slowed opening. The front cover should return to neutral, rotate at the shared spine and settle around the live index. Check corners and footer at 20:9 and 16:9. Test both input paths while paused.
4. Enter all five sections. Check explicit directional targets, index Back, forward/backward wrap, and rapid repeated turns. Back from the index folds the book; Back again leaves details. Interrupt a turn by hiding the menu, then reopen an ordinary dossier and confirm focus, paper angles and footer are restored.
5. Run Edit Mode BoundBookInspectionTests and ChainlingDossierPrefabTests. Profile on Seeker before release. Verify the input module delivers separate touch pointers.

## Boundaries

This first pass uses a projected uGUI mesh, separate art and foil surfaces, and a bent paper overlay. The original live dossier is still a single interactive layout over the spread. Ink changes at the midpoint; it is not yet mapped onto the curling leaf. This is a prototype path alongside the target OBJ / two-texture workflow in BOUND_ENCYCLOPEDIA_BOOK_PRESENTATION_v1.md. No scenery mesh, material, wallet code or Bind rule changes.

Archive Cover Source accepts an IBoundCoverSource implementation for validated, cached panel art keyed by archive output address. No remote loader is included. Return null for absent art. Never use the consumed input's live balance. Do not pass full-wrap atlases directly to this panel. The fallback portrait is not proof of ownership.
