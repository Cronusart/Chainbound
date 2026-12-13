# Player Equippables — Concept v1

**Design history.** The implemented catalog, profile rules and release scope are in [Player equipment and crafting v1](PLAYER_EQUIPMENT_WORKBENCH_v1.md).
**Date:** 2026-11-15  
**Scope:** Player appearance, persistent equipped benefits, quest/cargo acquisition, and a future crafting boundary.

## 1. Experience and scope

Players collect recognizable head and body items that change their appearance and support an exploration or capture playstyle. A quest reward can become a favorite piece of equipment worth improving, rather than something immediately replaced by the next rarity tier. The Luminarian robot eventually offers paid ocean-container retrievals with uncertain contents. Crafting later adds up to two modifiers to an individual item and requires that item to become an NFT.

Use **equipment** or **wearables** for these functional player items. Reserve **cosmetic/style** for appearance-only collectibles. An attractive item can have gameplay benefits, but calling all of these items cosmetics would conflict with the existing rule that style cosmetics do not grant Favor or combat power.

This proposal introduces a player-equipment category; it does not reinterpret existing Chainling cosmetic skins, book covers, or Bindery components. Existing asset kinds and collections retain their meaning.

### V1 concept commitments

- Two functional slots: **Head** and **Body**, one item instance per slot.
- Items have an appearance and a small, bounded innate benefit package. Quest items can have authored packages; cargo items draw from constrained roll profiles.
- Benefits are persistent **while equipped**, including after save/load and scene changes. They are not permanent account stat increases. Unequipping removes the item's contribution.
- Merely owning duplicate items provides no extra benefits. Zero-modifier quest/cargo items are usable without minting an NFT.
- Future crafting permits **zero, one, or two added modifiers per item**. Innate rolled benefits do not consume those two slots.
- Equipment benefits support PvE exploration, Favor, capture, and utility. Direct Chainling damage, defense, AP, initiative, and ranked advantages are outside this proposal.

**Deferred implementation:** container costs and probabilities, crafting recipes/materials, modifier replacement, minting, trading, program instructions, database schema, and production UI. The concept records their requirements without claiming those paths exist.

## 2. Visual recommendation: layered art, one world billboard

**Author interchangeable sprite parts, compose them in a fixed 2D order, and render the resulting image on the player's existing depth-writing mesh billboard.** This combines modular artwork with a single world-facing surface.

Do not produce a complete player spritesheet for every head/body combination. That multiplies art work by every combination, direction, and animation frame. Do not make each accessory independently chase the camera or float above the player in world Y. An overlay means above another image in composition order, not physically above it in the world.

| Approach | Benefit | Main cost | Recommendation |
|---|---|---|---|
| Complete makeover per equipment combination | Complete artistic control | Combinatorial frame production and maintenance | Reserve for exceptional full transformations |
| Separate live world renderers per part | Simple modular preview; no composite texture needed | Must coordinate depth, occlusion, lighting, offsets, and animation across every part | Prototype alternative, subject to visual tests |
| Layered parts composed into one image | Modular art; deterministic internal order; one world surface | Requires compositor and animation integration | Preferred architecture; validate with a small prototype |

### Why this fits the current player

`MeshRendererPlayerVisual` already selects directional animation frames and feeds a quad. `SpriteBillboard` follows the resolved camera, including camera-zone yaw behavior and camera replacement. The player also has per-yaw visual offsets, pitch compensation, and presentation animation overrides. `Sprites/DepthWrite` uses alpha clipping and depth writes to participate in world occlusion.

Composing first means these systems continue to operate on the complete character image. Equipment does not need its own camera-zone behavior. The integration must still preserve the final silhouette, mesh bounds, shared pivot, and all visual consumers; this is a design recommendation, not proof that camera transitions already work with equipment.

Unity supports [sorting groups for multipart sprite characters](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/Rendering.SortingGroup.html), but a sorting group alone is not a complete answer to this project's depth-writing mesh path. A [Render Texture](https://docs.unity3d.com/6000.0/Documentation/Manual/class-RenderTexture.html) is one possible composition target. The exact compositor implementation should be selected after profiling; it need not introduce an always-running camera for each avatar.

### Composition pipeline

```text
Equipment instance IDs + approved appearance definitions
                         |
Resolved player pose: visual set / state or clip / facing / frame / mirror
                         |
Resolve parts, coverage masks, and fixed composition order
                         |
Compose at the character's native pixel resolution
                         |
One final image -> existing mesh billboard -> world depth / lighting / camera
```

All parts use one animation clock and the same **resolved displayed pose**, including alerts, squat, jump, landing, cutscenes, and held presentation frames. Following movement input or the gameplay frame counter alone is insufficient during a presentation override. A reusable pose snapshot/output seam will be needed; current getters do not establish a complete compositor contract.

For a first prototype, compose the current frame on the GPU only when pose or appearance changes, reusing buffers. Compare that with caching sheets for an equipped combination. Cache keys must include base visual revision, appearance IDs/revisions, pose, and palette/mirror state. Bound the cache and release unused textures. Avoid per-frame CPU pixel reads, texture allocations, or baking every possible combination.

## 3. Art layers and overlap rules

Use shared semantic layers with explicit ordering. The following is a proposed default from back to front; it is not Unity world-depth spacing:

| Order | Layer | Example |
|---:|---|---|
| 10 | Body back | Cape or backpack rear silhouette |
| 20 | Head back | Headband tails behind the head |
| 30 | Base player | Skin, hair, default clothing, exposed limbs |
| 40 | Body main | Jacket or torso covering |
| 50 | Head main | Band across forehead, hat crown |
| 60 | Body foreground | High collar, scarf segment that crosses the head item |
| 70 | Head foreground | Brim or ornament that must cover the collar |

Items populate only the layers they need. **One item can provide multiple transparent sprite parts.** Head and body are equipment slots; they are not indivisible rendering layers.

### Headband example

For a front-facing pose, draw the tails in `Head back` and the forehead band in `Head main`. The opaque head naturally hides the overlapping tail pixels. For a back-facing pose, the knot and visible tails may belong in `Head main` or `Head foreground`. Layer assignment is authored per pose/facing; physical “back of head” does not always mean “behind the player image.”

### Should artists draw only the visible pixels?

Export transparent parts containing the item's intended shape for that pose. Let the layer stack hide pixels covered by the base or another item. Do not erase a headband tail to match each possible jacket; that would make the item dependent on a particular combination.

However, it is normal to omit pixels that cannot appear in a specific authored pose. The rule is **pose-specific visibility is fine; equipment-combination-specific erasing is the exception**. Keep full source artwork so revisions do not require rebuilding missing shapes.

### Collars, hair, and crossing shapes

- Split a crossing shape into the required parts: a scarf behind the head and across the chest is two parts of one body item.
- Use reusable **coverage masks** when a hat must remove default hair pixels or a replacement outfit must remove default clothing. Merely drawing opaque clothing over the base cannot hide base pixels protruding beyond the new silhouette. Masks affect designated base regions, not unrelated equipment.
- Record coverage/compatibility tags such as `covers_hair_top` or `bulky_collar` in appearance data. Resolve them using a small documented rule table.
- If the default layer order cannot express an item pair, first split the artwork further. Then consider a reusable compatibility rule or an explicitly unsupported pairing. Avoid bespoke code for every pair.
- Missing essential art makes a pairing unavailable during authoring validation. A runtime safe fallback can hide the unsupported accessory or use a validated fallback visual; it must never silently unequip the functional item or remove its stats.

An unusual full suit can provide an explicit replacement base visual set and hide defined base regions. It still uses the same pose/composition pipeline and slot rules; a suit occupying both slots would require a later explicit design decision.

### Art contract

Each supported base visual set defines a common padded canvas, pixels per unit, foot pivot, head/torso anchors, pose/frame IDs, and palette expectations. Equipment supplies all required poses or a declared, validated frame/anchor mapping. A rigid hat may reuse a frame while following a per-frame head anchor; a coat often needs authored frames. Do not assume every item needs the same number of unique drawings.

Use point sampling, integer pixel alignment, and transparent background. Prevent atlas trimming/rotation from destroying common-canvas registration, or reconstruct it explicitly from sprite metadata. Padding must accommodate tails/brims without changing character scale. Enlarging a texture to fit a tall hat must not shrink the body or move the feet. New supported body shapes require a compatible visual set, not automatic stretching.

Lighting, tint, fade, occlusion silhouette, and relevant shadow presentation must consume the final appearance consistently. Sparkles can be separate effects, but do not use them to carry essential item pixels.

## 4. Boost families and first balance hypotheses

Prefer specialized items with one primary identity and, occasionally, a smaller supporting benefit. Head can lean toward information/Favor; body can lean toward traversal/capture stability. These are content tendencies, not hardcoded slot restrictions.

All numbers below are **playtest proposals**, not existing balance values or changes to existing items. Percentages are relative modifiers unless explicitly stated. Existing gear and Favor rules remain authoritative until an implementation spec reconciles them.

| Benefit | Proposed initial innate range | Application and limitation |
|---|---|---|
| Movement speed | +2–5% | Walk/sprint planar speed through the existing wearable source pipeline; no jump height, collision size, or input-lock bypass |
| Favor | +4–10 points | Additional equipment source into existing Favor curves; not a universal percent chance |
| Capture stability | +3–8% worth of the existing stability parameter | Use `CaptureEffectVector.StabilityBasisPoints`; explain the resulting challenge behavior in UI |
| Capture band width | +3–8% | Existing band-width contribution; more forgiveness, no automatic capture |
| Capture time | +3–8% | Existing time contribution, applied once at attempt setup |
| Capture lock rate | +3–6% | Existing lock-rate contribution; keep challenge timing meaningful |
| Scan information | Tier 1 initially | Reveal allowed capture information using existing scan rules; highest tier wins rather than adding scan tiers |
| Resource awareness | Later candidate: nearby eligible resource cue | Needs a reusable discovery/query system and clear range; does not create loot or reveal quest secrets |
| Pickup reach | Later candidate: modest eligible pickup radius increase | Only ordinary accessible pickups; cannot collect through walls, claim remotely, or skip interactions |

Start the first playable slice with **movement speed, Favor, and one or two capture benefits**. Information gear is already represented in the catalog and can follow the same equipment bridge. Resource awareness and pickup reach remain candidates until their world-system seams are defined.

### Favor means the existing game system

The current item spec defines Favor sinks for encounter weighting, capture luck, wild IV kindness, and rare side drops. Add a separately inspectable **equipment Favor** contribution to that score, then use the existing configured curves and eligible sinks. Do not create another hidden luck roll per item or independently apply every item's percentage.

Proposed equipment Favor budget: **20 points across both slots, including future crafted modifiers**. This is only an equipment-source cap. It does not introduce a cap on the existing uncapped party contribution. Keep a two-item Favor loadout clearly below the documented 100-point short Favor Boost, then validate combined behavior against the actual configuration.

Equipment Favor does **not** improve cargo item rarity, innate roll quality, crafting quality, NFT mint quality, candy-machine outcomes, or Bindery outputs. Existing separately configured event behavior remains separate. Any later cargo luck mechanic needs its own explicit economy design; it must not emerge from a generic Favor hook.

Do not describe “+8 Favor” as “+8% luck.” Show which systems benefit, and show the actual derived effect where meaningful. A change from 2% to 2.2% is +10% relative probability, not +10 percentage points. The existing Favor curves, rather than this example, own actual outcome values.

### Capture is challenge assistance

The capture resolver already has `ScanRating`, `StabilityBasisPoints`, `BandWidthBasisPoints`, `LockRateBasisPoints`, and `CaptureTimeBasisPoints`. Reuse these dimensions. `CaptureEffectVector.Add` takes the maximum scan rating and adds numeric contributions. Do not interpret the named volatility profiles as catch percentages.

Existing head/body utility gear must be reconciled into these same two slots, not become an invisible third/fourth gear source. Preserve current item IDs and values during migration. Apply each equipped item exactly once. Favor's capture effect and an item's explicit capture parameter bonus are distinct sources, but neither may be counted twice by both old and new adapters.

## 5. Aggregation, limits, and lifetime

1. Validate ownership, slot eligibility, and unique instance identity.
2. Resolve each equipped item's innate effects and, later, its installed modifiers from catalog IDs.
3. Aggregate by effect family with stable source IDs and apply the equipment budget for that family.
4. Feed the existing consumer once; apply that consumer's global safety limits and mode rules.
5. Rebuild the derived result on equip, unequip, ownership loss, profile switch, scene/player spawn, and balance-version refresh. Do not repeatedly add deltas to saved base stats.

Suggested initial new-equipment budgets: **+10% movement speed**, **20 Favor points**, and **+15% per numeric capture dimension**, across both slots and all their modifiers. These are provisional limits on contributions from this new system. Existing capture items, orbs, consumables, party effects, and resolver limits require a joint balance pass; do not silently nerf existing gear to fit these hypotheses.

For speed, reuse `PlayerMovementSpeedModifierPipeline` and `PlayerMovementSpeedModifierKind.Wearable`. Distinct speed sources add inside that pipeline, then terrain/sprint behavior combines through `PlayerMovement3D`. Register with no expiry and remove by stable source ID. Two +4% items yield +8% equipment speed before the other sources. The equipment service owns its proposed cap; the existing pipeline currently has no upper cap.

No effect changes collision geometry, bypasses a scripted lock, opens a blocked route, or creates repeated quest rewards. Equipment effects and Favor are suppressed in ranked/PvP by this proposal; appearances remain visible. PvE encounters and capture attempts snapshot the validated loadout and tuning version at start. Prevent equipment swapping from changing an in-progress attempt, cargo request, or combat result.

Ownership loss removes eligibility and future benefits after authoritative reconciliation. An in-progress authoritative activity follows its documented snapshot policy. Wallet/profile changes clear cached eligibility before loading the new owner's equipment. Missing rendering assets do not alter validated gameplay stats.

## 6. Item identity, rolls, and crafting space

Keep these concepts distinct:

| Record | Meaning |
|---|---|
| Equipment definition | Stable type ID, slot, name, appearance ID, allowed effect/roll profiles, compatibility tags |
| Equipment instance | Unique instance ID, owner, definition ID, acquisition provenance, persisted innate rolls, up to two modifier IDs, optional future NFT reference |
| Appearance definition | Base-visual compatibility, pose-to-part mapping, masks, layer assignments, art revision |
| Effect/modifier definition | Stable ID, effect family, magnitude bounds, eligibility, stacking/conflict rules, mode restrictions |
| Equipped loadout | Head/body instance references and revision; no duplicated inventory or baked permanent stats |

These are conceptual contracts, not prescribed table or C# type names. Items with different rolls are individual records, not interchangeable stack counts. Visual fragments are not separate inventory items or NFTs.

**Proposed innate model:** one primary benefit, plus at most one smaller secondary benefit if the roll profile allows it. Rarity may unlock visual treatment, different benefit combinations, or somewhat better bounded budgets. A rare item should not automatically maximize every useful stat. Store the acquired result; reconnecting, inspecting, equipping, or minting must never reroll it.

**Future modifier model:** materials and recipes let players specialize a favorite item. Eligibility tags prevent impossible combinations; family caps still apply to innate plus crafted totals. A third added modifier is invalid. Whether duplicates are forbidden, whether modifiers can be replaced, and whether later crafts are deterministic or random remain explicit design questions. Avoid guaranteeing all of those options in v1 copy.

## 7. Acquisition and the Luminarian cargo loop

### Quest rewards

Quest reward data grants an equipment definition/roll profile through a reusable inventory grant operation, with a unique quest-claim key. Named quest items may have authored stats so that a narrative milestone reliably provides a useful tool. Retries must return the same instance. Plan at least one quest-earned option for each initial gameplay role so cargo retrieval is an optional collection route.

### Ocean-container retrieval — future enabled feature

1. The robot describes the retrieval, exact cost/currency, eligible contents, and published probabilities before commitment. The contents are unknown, but the player understands what is being purchased.
2. Capture an authoritative request ID, pool/roll-table versions, and eligibility. Charge/reserve through a defined once-only transaction boundary.
3. Request VRF using the established ticket pattern. Resolve the equipment selection and its bounded innate rolls from that request's randomness under a versioned deterministic mapping. Separate random domains for item selection and each stat roll; use a mapping that avoids biased draws.
4. Persist one authoritative result and deliver one instance. Animation reveals the persisted result; it does not perform the draw.
5. Reopening, reconnecting, timeouts, retries, and duplicate callbacks resume the same request. A pending result cannot be discarded to buy another roll with the same commitment. Publish the terminal failure/refund policy before launch.

**Proposed reward promise:** each completed retrieval delivers one equippable item; its identity and stats are uncertain. Duplicate definitions are allowed, with separate instance rolls. Empty/junk containers, pity, duplicate protection, salvage, and collection-completion guarantees are not assumed. If junk is desired, explicitly revise that promise and disclose those odds.

Reuse candy-machine patterns for request/resolution/reveal, not move-specific item types, pricing, or endpoints. Cargo retrieval remains disabled until its own authoritative lifecycle and economy rules are implemented and tested. This document does not enable any existing beta-gated vending path.

## 8. Future NFT transition and system responsibilities

The first modifier craft requires conversion of the individual equipment instance into an NFT. A plain zero-modifier item stays usable as a non-NFT record. Minting alone adds no bonus: only the recorded modifier effects do. Retain the original innate rolls and lineage.

The future operation must prevent a usable profile copy and a usable NFT copy from coexisting. Define a recoverable consume/lock, mint, confirmation, and reconciliation lifecycle before implementation. NFT creation/first-mod installation must resolve as one logical operation with no free duplicated item, lost materials on retry, or paid craft that silently leaves the modifier absent.

Current taxonomy uses Metaplex Core for the game's tradable assets. **Propose** following that standard for upgraded player equipment, but add an explicit player-equipment asset kind/collection policy first. Do not label it `stamped_move`, reuse move instructions, call it a Bound archive, or make it eligible as a cosmetic Bind component by accident. This extends the ownership model and requires a reviewed implementation spec; it is not an amendment to the locked spine by itself.

| Area | Reusable foundation | Equipment-specific work still needed |
|---|---|---|
| Unity appearance | Mesh billboard, directional animation, camera resolution | Pose contract, parts/masks/compositor, preview, compatibility validation |
| Gameplay | Wearable speed sources, Favor curves, capture effect vectors | Equipment aggregation/lifetime, Favor source extension, capture slot migration, mode gating |
| Inventory and quests | Catalog IDs, inventory services, data-driven quest grants | Rolled instance inventory, slot operations, durable idempotent equipment grants |
| Authoritative service | Profile identity, validated inventory patterns | Ownership/equip validation, persisted rolls, request/claim lifecycle, activity snapshots |
| Chain/program | Existing VRF/ticket and Core ownership patterns | Review exact reuse; new cargo/craft contracts, equipment schema and verification, mint/update/transfer policy |
| UI | Profile portrait and planned hat/outfit hooks | Equip/compare, applied-total explanation, draw/reveal, future craft and wallet states |

This is new domain work across client and authoritative services. It does **not** automatically require a separate deployed program, and it cannot be assumed to fit existing instructions unchanged. A later technical design decides where cargo resolution lives and what the program must enforce. Unity previews and caches; it never chooses paid outcomes or attests its own ownership/stat totals.

## 9. First content examples

Names and values are placeholders; each example is an equipment definition, not a promised drop.

| Item | Slot | Appearance problem to exercise | Example innate identity |
|---|---|---|---|
| Tidebound Headband | Head | Front band plus rear knot/tails in every facing | +6 Favor |
| Courier Jacket | Body | Moving torso and exposed hands | +4% movement speed |
| Salvager's High-Collar Coat | Body | Collar crossing headband tails; coverage masks | +6% capture stability |
| Signal Visor | Head | Hair coverage and side-facing alignment | Scan tier 1 |
| Reserve Field Rig | Body | Rear pack and front strap fragments | +6% capture time |

Illustrative future craft: the Courier Jacket keeps its +4% innate speed and receives one Favor modifier, then one capture-stability modifier. It becomes an NFT on the first craft, retains both added modifier slots as explicit instance data, and remains subject to the same equipment-family caps. This example does not establish recipe costs or modifier magnitudes.

## 10. Delivery slices and acceptance criteria

**A — Visual proof.** Build one headband and one high-collar body item against the actual base player. Validate every facing and supported animation/presentation pose before producing a larger art catalog. Compare layered world renderers and composition only if the preferred compositor fails performance or visual requirements.

**B — Non-NFT quest equipment.** Add durable item instances, two slots, equip/unequip, inspectable totals, movement/Favor/capture adapters, and authoritative validation where the affected outcomes are authoritative. No wallet is needed for basic quest equipment. Preview uses the same resolved art as exploration. Existing profile Favor-unlock messaging and empty hat/outfit hooks need reconciliation; they are not an implemented equip flow.

**C — Cargo retrieval.** Add the robot interaction as data-driven quest/sequence content and connect it to the versioned request service. Validate cost, result persistence, exactly-once delivery, disconnect recovery, and failure/refund behavior before enabling it.

**D — Crafting and NFT ownership.** Separate specification for materials, two-modifier rules, atomicity/recovery, Core metadata/collection policy, verified ownership, transfer behavior, and UI. Existing second-Stamp work is deferred in the move spine; it must not be treated as a ready-made second-modifier equipment implementation.

### Required proof before implementation is considered complete

- Headband tails and high collar overlap correctly in all supported facing/pose combinations; masks do not remove unrelated parts.
- No seams, drift, one-frame lag, or independent rotation across camera-zone yaw/pitch changes, camera blends/replacement, scene loads, teleports, and presentation overrides.
- Feet and player scale remain stable with large accessories; walls/foreground objects, fade, silhouette, and lighting affect the finished appearance consistently.
- Equip/unequip, duplicate source registration, player respawn, profile change, and save/load produce the same derived stats. Inventory duplicates do not stack while unequipped.
- Capture receives exactly one contribution per item; scan uses the existing max-tier rule; caps and PvP suppression are verifiable. In-progress snapshots cannot be improved by swapping.
- Cargo retries and duplicate callbacks cannot charge/deliver twice or select a new result. One request explains both item choice and stat rolls.
- Profile preview and, where applicable, social avatars show the same approved loadout. Remote appearance replication uses stable IDs, not arbitrary client stat claims.
- Profile representative avatar counts on the supported handheld/mobile hardware; record compositor time, allocations, draw calls, and cache memory before choosing the final rendering implementation.

## 11. Decisions for the next revision

1. Confirm persistent-while-equipped benefits versus any separately desired permanent account progression.
2. Approve the minimum boost families and initial item/equipment budgets after testing with current Favor, consumables, and capture gear.
3. Decide whether appearance-only overrides/transmog are wanted. For v1 assume the functional equipped item supplies its visible appearance; no second hidden loadout.
4. Confirm cargo currency/cost, reward promise, roll profiles, and duplicate handling. Set probabilities only after modeling acquisition and future crafting demand.
5. Choose crafting determinism, ingredients, modifier replacement/conflicts, and transfer/equip policy in the later NFT spec.

## 12. Local grounding and related contracts

Checked for this draft; these establish integration seams, not completed equipment behavior:

- [Mesh player visual](../../../Assets/Scripts/Movement/MeshRendererPlayerVisual.cs), [billboard camera behavior](../../../Assets/Scripts/Movement/SpriteBillboard.cs), and [depth-writing shader](../../../Assets/Sprites/Shaders/SpriteDepthWrite.shader).
- [Wearable movement-speed pipeline](../../../Assets/Scripts/Combat/Runtime/Services/PlayerMovementSpeedModifierPipeline.cs) and [movement host](../../../Assets/Scripts/Movement/PlayerMovementSpeedModifierStack.cs).
- [Player item catalog and Favor rules](PLAYER_ITEM_CATALOG_AND_INVENTORY_v1.md), [Favor service](../../../Assets/Scripts/Combat/Runtime/Services/FavorService.cs), and [capture composition](../Combat/CAPTURE_DIFFICULTY_COMPOSITION_v1.md).
- [Capture effect contract](../../../Assets/Scripts/Combat/Core/CaptureContracts.cs) and [existing utility gear seeds](../../../Assets/Scripts/Combat/Runtime/Data/PlayerItemCatalogSeed.cs).
- [Profile preview hooks](../UI/PLAYER_MENU_PROFILE_TAB.md), [ownership spine](OWNERSHIP_SPINE_v1.md), and [asset taxonomy](../Solana/CHAINBOUND_SOLANA_ASSET_TAXONOMY.md).

Where this concept proposes new rules or differs from old copy, reconcile the owning specs explicitly during implementation. The draft does not change existing item values, asset eligibility, or production feature gates.
