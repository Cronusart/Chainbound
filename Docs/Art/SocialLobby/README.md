# Social Lobby texture map

`Assets/Sprites/World/SocialLobby/social_lobby_scenery.png` is a 512x1024 atlas on a 16 px grid. Coordinates are pixels from the top-left corner.
Every colour is from the Resurrect 64 palette used by the NPC sprites. Unused space is transparent.
`social_lobby_scenery_guide.png` beside this file shows each region outlined on the 16 px grid.

Regenerate both with:

```bash
python AgentScripts/social_lobby_texture.py --out Assets/Sprites/World/SocialLobby/social_lobby_scenery.png --guide Docs/Art/SocialLobby/social_lobby_scenery_guide.png --regions Docs/Art/SocialLobby/README.md
```

## How the pieces fit

- **Docks station:** `dock_planks` deck over `pier_brace` and `dock_post` (cap with `dock_post_top`), `quay_wall` where the deck meets stone, `harbor_water` around it. Walls are `station_siding` with `ticket_window`, `station_door` and `station_window`; `station_gable` closes a 96 px wide end wall. Hang `docks_sign` over the entrance and `arrivals_board` inside.
- **The road:** `cobble_a` / `cobble_b` with `cobble_mossy` patches, edged by `curb` and `road_gutter`. Street fronts use `stucco_wall_dado` with `house_window`, `house_door` and `shop_counter` (all 32 px tall, so the red band lines up), roofed with `roof_tiles`.
- **Roman structures:** `marble_wall`, `travertine_wall` and `roman_brick` walls; columns stack `column_base`, `column_shaft` (repeats upward) and `column_capital`, topped with `architrave`, `greek_key_frieze` or `laurel_frieze`, and `dentil_cornice`; `temple_pediment` sits on top. `aqueduct_arch` bays repeat sideways.
- **Colosseum:** stack `colosseum_arch` / `colosseum_arch_portcullis` (ground), `colosseum_arch_statue` (second tier), `colosseum_upper_tier`, then `colosseum_attic`. Each bay is 48 px and the half pilasters meet when bays repeat. Inside: `arena_sand` and `arena_seats`.
- **The golden gate:** one gateway, on the face looking down the road to the docks. It is a `gateway_frame` (its 64x88 arched opening is transparent) with a `golden_gate` quad set just behind it; `gold_trim` runs along the threshold. Split the gate quad at x=32 for leaves that swing open.
- **The agora:** open `marble_paving` between the fountain and the colosseum, ringed by market halls (stoas): a colonnade of short columns under an `architrave`, `shop_counter` / `house_window` / `house_door` shop fronts on the back wall with `awning_scallop` awnings, `stucco_wall` ends and `roof_tiles`. `market_stall`, `amphora`, `sacks`, `barrel` and `olive_pot` billboards stand out front.
- **Relief:** the models push painted features in and out of their faces by whole pixels, with side walls that stretch the edge pixel (`RELIEF` in `AgentScripts/social_lobby_models.py`). Floor bands, cornices, pilasters, sills, signs and sconces stand out; arches, windows and doors sink in. Bands at a corner meet the next face's at the mitre, so the colosseum's ledges run round it as a decagon. Roofs are slabs: `roof_tiles` on top, `dock_planks` under, and the tile ends round the eaves and verges.
- **The fountain:** `fountain_rim` walls with a standing-out coping, inner walls down to a `mosaic_floor` basin, and a column carrying an upper bowl. Its water uses Loomville's wave water and its four streams the jungle waterfall's scrolling curtain and foam, so `fountain_spout` and `fountain_foam` are no longer used.
- **Round and solid props:** columns, lamps, bollards, amphorae, barrels, pots and the brazier are decagonal prisms turned from their sprite's outline; statues, signs, benches, sacks and the anchor are their sprite with thickness. `torch_sconce` and `brazier` carry no flames: fire is added in Unity with lights and animated billboards. Only the olive trees' leaves and the banners are still billboards.
- **Trees:** the cypress is a stack of ten-sided drums in `cypress_foliage` on a `cypress_bark` trunk. The olive tree's trunk is turned from the trunk in `olive_tree`; its leaves are the top of the same sprite as a billboard that sways with the cloth wind.
- **Sconces:** `torch_sconce` is a side view. The cup (x 5-10) is turned into a round bowl; the arm and wall plate are thin bars. Sconces are their own prefab, placed on the houses.
- **The acropolis:** behind the colosseum, `marble_steps` flights climb between `marble_wall` terraces under a `dentil_cornice`, with `grass` on top. The temple has Doric columns under `architrave` and `triglyph_frieze`, `parthenon_pediment` at each end, and `temple_door` leaves that swing.
- **Harbour craft:** each player's berth has a galley: `galley_hull` sides (`galley_hull_mosaic` aft), `dock_planks` inside, `galley_stern` and `galley_prow` posts, and a `galley_sail` on the cloth shader. The ferry has `ferry_hull_band` sides, a `ferry_cabin` and wheelhouse, a `ferry_funnel`, `ferry_rail`s and deck cargo under `cargo_tarp`. The crane is built from beams with `crane_wheel`, `crane_sheave` and `crane_hook` parts that move on their own.
- **Bazaar:** stalls have a `stall_counter` front, `dock_post` posts, a pitched `canopy_red` / `canopy_purple` / `canopy_green` roof with matching `valance_*` edges, a `bazaar_rug_a` / `bazaar_rug_b` hung behind, and turned `spice_*` bowls or `fruit_basket`s on the counter. `market_stall` is no longer used. Balconies use `balustrade`.
- **The west:** one long aqueduct whose lower piers (`aqueduct_pier`) repeat under each `aqueduct_arch`, with `aqueduct_great_arch` spanning two bays over the path. Past it the valley steps down in terraces of `grass`, `dry_grass` and `barren_ground` with `cliff_rock` faces and a `dirt_path`, past Knossos ruins: `minoan_shaft` columns that widen upward on `minoan_capital` black bases and capitals. The labyrinth's entrance is `sandstone_wall`, `sandstone_paving` and `sandstone_steps`, with the `labyrinth_mosaic` in its forecourt, `bull_fresco` panels, the `minoan_frieze`, `minoan_window`s, the `labrys_lintel` over its door and the `horns_of_consecration` on its roof. `gather_glow` is the party rings' line, drawn by the emissive `SocialLobby_Glow` material.
- **Ground** (the atlas's lower half): clean `lawn_a/b/c`, `dry_grass(_b)`, `barren_ground(_b)`, `dirt_path(_b)` and `flag_a..d` flagstones, mostly the plain first variant. Where two grounds meet, the models take each cell corner from an `edge_<lower>_<upper>` strip: 16 tiles, one per corner pattern, with a wavy boundary, a light rim on the upper ground and a shadow on the lower, as on the overworld's paths (`paint_ground` in the models script).
- **Fire:** `flame` holds 8 frames of 16x32 played by `Environment/FlameFlipbook`; the brazier and sconce prefabs carry it with a `FireGlow` halo, and `FireLightPool` lends the nearest fires real lights. `aqueduct_soffit` and `aqueduct_soffit_moss` line the aqueduct's arches.
- **The combat arena** (`AgentScripts/combat_arena_models.py`, the PvP stage): the far half of a colosseum in `arena_ashlar` with tunnels and arcades of `arena_tunnel` dark and `arena_voussoir` rings, `arena_railing` balconies, `bronze_ring`s, fluted `arena_shaft` columns under `ionic_capital`s, an `arena_portcullis` with `portcullis_spikes`, `arena_sand` with `arena_sand_worn` patches, and cloth `arena_banner_red`, `arena_banner_teal` and `arena_drape`. Its spectators are `arena_crowd`: twelve 8x16 cells seated on the top row and cheering 16 px below, which `Environment/CrowdCheerLit` swaps between.

| Region | x | y | w | h | Notes |
|---|---|---|---|---|---|
| cobble_a | 0 | 0 | 32 | 32 | seamless |
| cobble_b | 32 | 0 | 32 | 32 | seamless |
| cobble_mossy | 64 | 0 | 32 | 32 | seamless |
| marble_paving | 96 | 0 | 32 | 32 | seamless |
| marble_paving_cracked | 128 | 0 | 32 | 32 | seamless |
| mosaic_floor | 160 | 0 | 32 | 32 | seamless |
| dock_planks | 192 | 0 | 32 | 32 | seamless |
| dock_planks_worn | 224 | 0 | 32 | 32 | seamless |
| arena_sand | 256 | 0 | 32 | 32 | seamless |
| grass | 288 | 0 | 32 | 32 | seamless |
| quay_wall | 320 | 0 | 32 | 32 | seamless |
| roman_brick | 352 | 0 | 32 | 32 | seamless |
| marble_wall | 384 | 0 | 32 | 32 | seamless |
| marble_wall_ivy | 416 | 0 | 32 | 32 | seamless |
| travertine_wall | 448 | 0 | 32 | 32 | seamless |
| roof_tiles | 480 | 0 | 32 | 32 | seamless |
| station_siding | 0 | 32 | 32 | 32 | seamless |
| arena_seats | 32 | 32 | 32 | 32 | seamless; one step per 8 px |
| curb | 64 | 32 | 32 | 16 | repeats sideways |
| road_gutter | 64 | 48 | 32 | 16 | repeats sideways |
| dock_fascia | 96 | 32 | 32 | 16 | repeats sideways |
| rope_rail | 96 | 48 | 32 | 16 | repeats sideways |
| marble_steps | 128 | 32 | 32 | 16 | repeats sideways |
| travertine_steps | 128 | 48 | 32 | 16 | repeats sideways |
| greek_key_frieze | 160 | 32 | 32 | 16 | repeats sideways |
| dentil_cornice | 160 | 48 | 32 | 16 | repeats sideways |
| architrave | 192 | 32 | 32 | 16 | repeats sideways |
| laurel_frieze | 192 | 48 | 32 | 16 | repeats sideways |
| awning_stripes | 224 | 32 | 32 | 16 | repeats sideways |
| awning_scallop | 224 | 48 | 32 | 16 | repeats sideways |
| column_capital | 256 | 32 | 32 | 16 |  |
| column_base | 256 | 48 | 32 | 16 |  |
| column_shaft | 288 | 32 | 16 | 32 | repeats upward |
| column_shaft_cracked | 304 | 32 | 16 | 32 |  |
| dock_post | 320 | 32 | 16 | 32 |  |
| dock_post_top | 336 | 32 | 16 | 16 |  |
| mooring_bollard | 336 | 48 | 16 | 16 |  |
| life_ring | 352 | 32 | 16 | 16 |  |
| anchor | 352 | 48 | 16 | 16 |  |
| rope_coil | 368 | 32 | 16 | 16 |  |
| station_clock | 368 | 48 | 16 | 16 |  |
| lion_head | 384 | 32 | 16 | 16 |  |
| torch_sconce | 384 | 48 | 16 | 16 | side view; the wall is on the right |
| crate_top | 400 | 32 | 16 | 16 |  |
| sacks | 400 | 48 | 16 | 16 |  |
| crate_side | 416 | 32 | 32 | 32 |  |
| barrel | 448 | 32 | 16 | 32 |  |
| amphora | 464 | 32 | 16 | 32 |  |
| marble_bench | 480 | 32 | 32 | 16 |  |
| arena_sign | 480 | 48 | 32 | 16 |  |
| gateway_frame | 0 | 64 | 96 | 112 | 64x88 arched opening is transparent |
| golden_gate | 96 | 64 | 64 | 96 | fits the gateway; split at x=32 into two leaves |
| gold_trim | 96 | 160 | 64 | 16 | repeats sideways |
| colosseum_arch | 160 | 64 | 48 | 48 | bays repeat sideways |
| colosseum_arch_portcullis | 208 | 64 | 48 | 48 | bays repeat sideways |
| colosseum_arch_statue | 160 | 112 | 48 | 48 | second tier |
| colosseum_upper_tier | 208 | 112 | 48 | 48 | top tier with bronze shield |
| colosseum_attic | 160 | 160 | 96 | 16 | repeats sideways |
| temple_pediment | 256 | 64 | 96 | 32 | triangle; corners transparent |
| bronze_door | 256 | 96 | 32 | 48 |  |
| statue_plinth | 288 | 96 | 32 | 32 |  |
| inscription_plaque | 288 | 128 | 32 | 16 |  |
| mosaic_medallion | 320 | 96 | 32 | 32 |  |
| hanging_ivy | 320 | 128 | 32 | 16 | transparent; hang from ledges |
| ferry_hull | 256 | 144 | 96 | 32 | transparent around the hull |
| statue_orator | 352 | 64 | 32 | 64 |  |
| statue_champion | 384 | 64 | 32 | 64 |  |
| cypress_foliage | 416 | 64 | 32 | 32 | seamless; the 3D cypress |
| cypress_bark | 416 | 96 | 16 | 16 | seamless; tree trunks |
| banner_red | 448 | 64 | 16 | 48 |  |
| banner_teal | 464 | 64 | 16 | 48 |  |
| dock_lamp | 480 | 64 | 16 | 48 |  |
| brazier | 496 | 64 | 16 | 32 |  |
| docks_sign | 352 | 128 | 96 | 32 |  |
| arrivals_board | 448 | 128 | 48 | 32 |  |
| ticket_window | 0 | 176 | 32 | 32 |  |
| station_door | 32 | 176 | 32 | 32 |  |
| station_window | 64 | 176 | 32 | 32 |  |
| bunting | 96 | 176 | 64 | 16 | transparent; repeats sideways |
| fountain_rim | 160 | 176 | 32 | 16 | repeats sideways |
| fountain_water | 192 | 176 | 16 | 16 | seamless |
| fountain_foam | 208 | 176 | 16 | 16 |  |
| gangplank | 96 | 192 | 32 | 16 | repeats sideways |
| mooring_chain | 128 | 192 | 32 | 16 | transparent; repeats sideways |
| harbor_water | 224 | 176 | 32 | 32 | seamless |
| stucco_wall_dado | 256 | 176 | 32 | 32 | repeats sideways; red band at the foot |
| stucco_wall | 288 | 176 | 32 | 32 | seamless |
| house_window | 320 | 176 | 32 | 32 | lines up with stucco_wall_dado |
| house_door | 352 | 176 | 32 | 32 | lines up with stucco_wall_dado |
| shop_counter | 384 | 176 | 32 | 32 | repeats sideways |
| pier_brace | 416 | 176 | 32 | 32 | transparent; under the dock deck |
| column_stump | 448 | 176 | 16 | 32 |  |
| olive_pot | 464 | 176 | 16 | 32 |  |
| station_gable | 0 | 208 | 96 | 48 | triangle; corners transparent |
| aqueduct_arch | 96 | 208 | 48 | 48 | transparent arch; bays repeat sideways |
| harbor_crane | 144 | 208 | 48 | 48 |  |
| sailboat | 192 | 208 | 48 | 48 |  |
| olive_tree | 240 | 208 | 48 | 48 |  |
| tournament_board | 288 | 208 | 48 | 48 |  |
| fountain_spout | 336 | 208 | 32 | 48 |  |
| market_stall | 368 | 208 | 48 | 48 |  |
| pennant_pole | 416 | 208 | 16 | 48 |  |
| signpost | 432 | 208 | 16 | 48 |  |
| canopy_red | 0 | 256 | 32 | 32 | seamless; bazaar stall roof |
| valance_red | 96 | 256 | 32 | 16 | transparent below; repeats sideways |
| canopy_purple | 32 | 256 | 32 | 32 | seamless; bazaar stall roof |
| valance_purple | 128 | 256 | 32 | 16 | transparent below; repeats sideways |
| canopy_green | 64 | 256 | 32 | 32 | seamless; bazaar stall roof |
| valance_green | 96 | 272 | 32 | 16 | transparent below; repeats sideways |
| stall_counter | 128 | 272 | 32 | 16 | repeats sideways |
| bazaar_rug_a | 160 | 256 | 32 | 48 | fringe is transparent between threads |
| bazaar_rug_b | 192 | 256 | 32 | 48 | fringe is transparent between threads |
| spice_red | 224 | 256 | 16 | 16 | turned |
| spice_yellow | 240 | 256 | 16 | 16 | turned |
| spice_green | 224 | 272 | 16 | 16 | turned |
| fruit_basket | 240 | 272 | 16 | 16 | turned |
| balustrade | 224 | 288 | 32 | 16 | see-through between balusters |
| temple_door | 256 | 256 | 64 | 96 | acropolis temple doors; split at x=32 into two leaves |
| triglyph_frieze | 320 | 256 | 32 | 16 | repeats sideways, every 16 px |
| parthenon_pediment | 0 | 352 | 304 | 64 | triangle; corners transparent |
| galley_sail | 320 | 288 | 48 | 48 | square sail, hung from its yard |
| galley_hull | 368 | 288 | 32 | 16 | galley side, rail to keel; repeats sideways |
| galley_hull_mosaic | 368 | 304 | 32 | 16 | galley side with a mosaic panel |
| galley_stern | 400 | 288 | 16 | 32 | side view; the eagle looks forward (+x) |
| galley_prow | 416 | 288 | 16 | 32 | side view; the horn curls back |
| crane_wheel | 432 | 288 | 16 | 16 | winch wheel face |
| crane_sheave | 448 | 288 | 16 | 16 | jib pulley face, 9 px |
| crane_hook | 464 | 288 | 16 | 16 | cargo hook |
| ferry_hull_band | 320 | 352 | 32 | 32 | ferry side, rail to keel; repeats sideways |
| ferry_cabin | 352 | 352 | 32 | 32 | ferry cabin wall; repeats sideways |
| ferry_funnel | 384 | 352 | 16 | 32 | funnel casing, wraps round |
| ferry_rail | 400 | 352 | 32 | 16 | deck rail; see-through |
| cargo_tarp | 432 | 352 | 32 | 16 | lashed canvas; repeats both ways |
| dirt_path | 0 | 416 | 32 | 32 | seamless; the path to the labyrinth |
| barren_ground | 32 | 416 | 32 | 32 | seamless; the barren valley |
| dry_grass | 64 | 416 | 32 | 32 | seamless; between lawn and barren ground |
| cliff_rock | 96 | 416 | 32 | 32 | seamless; terrace faces |
| sandstone_wall | 128 | 416 | 32 | 32 | seamless; Minoan walls |
| sandstone_paving | 160 | 416 | 32 | 32 | seamless; the labyrinth's forecourt |
| sandstone_steps | 192 | 416 | 32 | 16 | repeats sideways |
| minoan_frieze | 192 | 432 | 32 | 16 | repeats sideways |
| minoan_shaft | 224 | 416 | 16 | 32 | Knossos column; repeats upward |
| minoan_capital | 240 | 416 | 16 | 16 | black capitals and bases |
| dry_tuft | 240 | 432 | 16 | 16 | transparent; a solid prop |
| bull_fresco | 256 | 416 | 48 | 32 |  |
| horns_of_consecration | 304 | 416 | 32 | 16 | transparent; a solid prop |
| gather_glow | 304 | 432 | 16 | 16 | party ring line; drawn emissive |
| minoan_window | 320 | 432 | 16 | 16 |  |
| labrys_lintel | 336 | 416 | 64 | 16 |  |
| labyrinth_mosaic | 400 | 416 | 64 | 64 | round; corners transparent |
| aqueduct_pier | 0 | 448 | 48 | 32 | transparent between piers; repeats upward |
| aqueduct_great_arch | 48 | 448 | 96 | 48 | two bays; transparent arch |
| arena_crowd | 176 | 448 | 96 | 32 | 12 spectators, 8x16: seated row, cheering row |
| lawn_a | 0 | 512 | 32 | 32 | seamless; clean lawn |
| lawn_b | 32 | 512 | 32 | 32 | seamless; lawn with a tuft |
| lawn_c | 64 | 512 | 32 | 32 | seamless; lawn with flowers |
| dry_grass_b | 96 | 512 | 32 | 32 | seamless; dry grass with a bare patch |
| barren_ground_b | 128 | 512 | 32 | 32 | seamless; barren with stones |
| dirt_path_b | 160 | 512 | 32 | 32 | seamless; pebbly dirt |
| flag_a | 192 | 512 | 32 | 32 | seamless; marble flagstones |
| flag_b | 224 | 512 | 32 | 32 | seamless; one long slab |
| flag_c | 256 | 512 | 32 | 32 | seamless; cracked, mossy corner |
| flag_d | 288 | 512 | 32 | 32 | seamless; a tuft in a joint |
| flame | 0 | 544 | 128 | 32 | 8 frames of 16x32; Environment/FlameFlipbook |
| aqueduct_soffit | 128 | 544 | 16 | 16 | seamless; through the aqueduct's arches |
| aqueduct_soffit_moss | 144 | 544 | 16 | 16 | seamless; mossy, in the crowns |
| edge_dirt_lawn | 0 | 576 | 256 | 16 | 16 corner tiles: dirt under lawn |
| edge_dirt_dry | 256 | 576 | 256 | 16 | 16 corner tiles: dirt under dry |
| edge_dirt_barren | 0 | 592 | 256 | 16 | 16 corner tiles: dirt under barren |
| edge_barren_dry | 256 | 592 | 256 | 16 | 16 corner tiles: barren under dry |
| edge_barren_lawn | 0 | 608 | 256 | 16 | 16 corner tiles: barren under lawn |
| edge_dry_lawn | 256 | 608 | 256 | 16 | 16 corner tiles: dry under lawn |
| edge_stone_lawn | 0 | 624 | 256 | 16 | 16 corner tiles: stone under lawn |
| edge_dirt_stone | 256 | 624 | 256 | 16 | 16 corner tiles: dirt under stone |
| arena_banner_red | 0 | 304 | 16 | 32 | cloth; rod, laurel, fringe |
| arena_banner_teal | 16 | 304 | 16 | 32 | cloth; rod, laurel, fringe |
| arena_drape | 32 | 304 | 64 | 32 | cloth; swag over the arena gate |
| ionic_capital | 96 | 304 | 32 | 16 | transparent; a solid prop |
| arena_ashlar | 96 | 320 | 32 | 32 | seamless; arena walls |
| arena_shaft | 128 | 304 | 16 | 32 | fluted; repeats upward |
| arena_portcullis | 144 | 304 | 32 | 32 | see-through; repeats both ways |
| portcullis_spikes | 176 | 304 | 32 | 16 | see-through; repeats sideways |
| arena_tunnel | 176 | 320 | 16 | 16 | seamless dark |
| arena_voussoir | 192 | 320 | 16 | 16 | repeats |
| bronze_ring | 208 | 304 | 16 | 16 | transparent |
| arena_railing | 224 | 304 | 32 | 16 | see-through; repeats sideways |
| arena_sand_worn | 208 | 320 | 32 | 32 | seamless |
