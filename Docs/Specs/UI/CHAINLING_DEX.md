# Species register (Player Menu Database tab)

Status: implemented 2026-12-02/03 (commits `6c4b2705`, `c28e1be5`). Prefab:
`Assets/Prefabs/UI/PlayerMenu/ChainlingRegister.prefab`, nested in `PlayerMenuRoot.prefab` under the Database tab
(`RegisterStage/RegisterMount/ChainlingRegister`). Server: table `profile_species_dex`
(`Supabase/migrations/20261202220000_profile_species_dex.sql`) and edge function `profile_get_dex`.

## The idea

The Database tab is the Chainbound Academy species register: one numbered index card per species, in the same
paper-and-stamp language as the Chainling dossier and the Academy ID card. Meeting a species in a wild battle files a
sighting. Catching one files the species. The register belongs to the player profile, so every device shows the same
one.

Three moments mark progress outside the menu: a NEW SIGHTING page in battle, a NEW ENTRY stamp on the capture portrait,
and a FILED stamp the first time the player opens a newly filed entry.

## The grid

- **Header:** SPECIES REGISTER with the CHAINBOUND ACADEMY tag. Under it are the counts line
  (`SEEN 7/18  ·  CAUGHT 4/18`), a `22% FILED` stamp, and four milestone stamps: `5 FILED`, `9 FILED`, `14 FILED`
  and `ALL 18`. Earned milestones print in green ink; open ones in faded teal.
- **Filters:** ALL, SEEN (seen but not caught), CAUGHT and MISSING (never seen). The active word is underlined.
- **Cards:** 6 × 3 index cards (228 × 224) in register order. The NEW circle stays until the player opens the entry.

| State | Card |
|---|---|
| Unknown | `NO. 006`, a dashed photo plot with a `?`, name `???` |
| Seen | A flat #2E222F silhouette of the species' idle loop (`UISilhouetteFill` shader) on a sage pedestal, its name, and a red pencil NEW circle |
| Filed | Full colour on its type's pedestal (`ChainlingPartyTypeChromePaletteSO`), a green FILED stamp, and the NEW circle until opened |

- **Empty filter:** an empty filter prints one line instead of cards ("Nothing seen that isn't caught yet.", "Every
  species is on file.").
- **Footer prompt:** `A  Open file    L / R  Filter    B  Back`.

## The species file

Each page shows `NO. 005  ·  CINISLUG` in the header band and a photo plate on the left. PREV, NEXT and DOSSIER sit
along the foot; the footer prompt fits between them.

| State | What the page shows |
|---|---|
| Filed | Photo on the type pedestal, types, a rarity stamp, role (`SpeciesCombatRoleResolver`) and signature move. HABITAT lists up to two zones with time of day and frequency (`EncounterCatalogIndex`). FIELD NOTES holds the species description. BASE STATS shows six bars against the best in the species database. Below: `Drops <material>` and YOUR RECORD (first caught date, how many are with the player, best stars). |
| Seen only | Silhouette, types and `Sighted 04 Nov 2026`. The HABITAT, FIELD NOTES and BASE STATS captions stay, over empty space, under one large red CLASSIFIED stamp. |
| Unknown | The `?` plate and "No field trace.", plus "Rumoured around Loom Lab." when the species shares a zone with something the player has met. The section captions are hidden. |

- **FILED slam:** the first opening of a newly filed entry slams FILED on the photo's upper corner (`DossierSlam`), over
  a red pencil ring round the photo. It plays once per species, including when the player pages away and back.
- **Undated lines:** "First caught" hides when there is no server date (a species filed only on this device).
- **DOSSIER:** shows only when the player owns that species. It opens the owned Chainling's dossier
  (`ChainlingsPartyScreen.TryOpenOwnedSpeciesDossier`).

## Controls

| Input | Grid | File page |
|---|---|---|
| D-pad | Moves the cursor one card | Left/right turn to the previous or next file in the filter, wrapping |
| A | Opens the card's file | Opens the dossier, for an owned species |
| B | Leaves the tab for the hub | Back to the grid |
| L / R | Changes the filter (the cursor returns to the first card) | Nothing |
| Touch | Cards and filter words | PREV, NEXT, DOSSIER |

The screen takes the menu's content input (`IMenuContentInputHandler`) while it shows and releases only its own claim on
Hide (`ReleaseContentInputHandler`). Cards, filters and page buttons are touch-only (`Navigation.None`): the pad drives
the screen, not EventSystem focus. Touch targets are at least 84 canvas units on their short side; the filter words'
84-tall touch areas reach up behind the counts line.

## Numbers

`SpeciesDefinitionSO.dexNumber` fixes each species' number. All 18 are set to their current database place (Validape 1,
Balloom 18), so reordering the database no longer renumbers them. `0` falls back to the database place, which is how
the dossier has always numbered species. `SpeciesDexNumbers.Resolve` / `Format` give `NO. 007` (or `NO. ---`).
`ChainlingRegisterModelBuilderTests.RealDatabase_EverySpeciesHasItsOwnFixedNumber` guards 1..18 with no gaps or
repeats.

## Rewards outside the menu

- **NEW SIGHTING (battle):** when a wild battle shows species this profile has never seen, the battle queues one
  narration page after its opening, and the transcript keeps it:
  - one species: "New sighting! No. 012 Kreechank is in your species register."
  - several: "New sightings! No. 009 Keyper and No. 016 Marrowhead are in your species register."
  - Boss and PvP battles don't count. A battle resumed from a checkpoint has nothing new.
  - Code: `ChainlingDexRecords.RecordWildEncounter` returns the first sightings; the page comes from
    `CombatBattleController.QueueFirstSightingNarration`.
- **NEW ENTRY (capture):**
  - The capture coordinator reads the register before the battle files the capture. The first time a profile files a
    species, `CaptureSuccessPortraitRequest.newSpeciesEntry` and `registerNumber` are set.
  - `StarterSelectionUI.Present` then slams NEW ENTRY over the number on the portrait frame's lower-right corner, once
    the reveal settles.
  - The stamp is `Assets/Resources/UI/Dossier/RegisterNewEntryStamp.prefab`: red on a solid paper slip. It loads from
    Resources because that panel is built in code inside `GameServices.prefab`.
- **Practice captures:** local, non-authoritative battles give no Chainling and save no dossier. They neither file the
  species nor stamp NEW ENTRY.
- **ID card:** the species count and the 5 / 9 / all-species milestones on the Academy ID card read the register's
  filed count once `profile_get_stats` sends it (`dex_available`).

## Data

### Server

- **Table:** `profile_species_dex` holds one row per profile and species: `first_seen_at`, `first_caught_at`,
  `first_caught_chainling_id`. RLS is on; only `service_role` can read or write.
- **Triggers:** both are AFTER INSERT, and both log a warning rather than fail the insert:
  - on `chainlings`: files the species on the first catch only, so a release and recapture is not a new entry;
    starters count;
  - on `authoritative_pve_battles`: marks a wild battle's targets seen (`state_json->'targets'[i]->'captureContext'->>'speciesId'`).
- **Backfill:** the migration ran a one-time, idempotent backfill from chainlings, locked capture events and wild
  battles; the earliest time wins.
- **Reads:** `profile_get_dex` resolves the profile from the JWT and returns `entries` (`species_id`, `seen_at`,
  `caught_at`) with counts. `profile_get_stats` adds `dex_available`, `dex_seen_count` and `dex_filed_count`, and
  leaves them out rather than failing when the table is missing.
- **Test:** `Supabase/tests/profile_species_dex_v1.sql`.

### Client

- **`ChainlingDexRecords` (Combat.Runtime):** this device's seen, filed and viewed lists, per profile. They live in
  PlayerPrefs under `SignalJam.ChainlingDex.{Seen,Caught,ViewedSeen,ViewedFiled}.<profile>`, with `local` when signed
  out.
  - A wild battle records its species as seen when it starts, so fleeing still counts.
  - A capture that granted a Chainling records it filed.
  - `Absorb` copies a server snapshot in; nothing is ever removed.
  - The old device-wide lists are no longer read.
- **`SupabaseChainlingDexService`:** fetches `profile_get_dex`, absorbs it, and unions this device's records into the
  answer.
  - Signed out or offline, it answers with the local records, and it warns only when a real server call fails.
  - The Database screen adds one in Play Mode when the scene has none.
- **`ChainlingDexSync`:** copies the server register into the records once per session: at sign-in
  (`GameSessionContext.SetFromProfile`), or at the first wild battle if that was missed. So NEW SIGHTING and NEW ENTRY
  know what other devices, and battles from before the register, already filed.
- **Model:** `ChainlingRegisterModelBuilder` is pure and builds the cards, counts, milestones and file pages.
  - An owned species counts as filed before the server answers.
  - Copy lives in `ChainlingRegisterCopy` (the screen) and `ChainlingDexCopy` (battle and capture).

**Deferred:** capture finalize does not return a `species_first_catch` flag. NEW ENTRY compares against
`ChainlingDexRecords`, which absorbs the server register. The trigger already stores `first_caught_chainling_id`, so the
flag can be added later without a schema change.

## Authoring

- **Ensure:** `Tools > Chainbound > UI > Player Menu Dev > Ensure Species Register` (`ChainlingDexAuthoring`) is
  add-if-missing. It creates:
  - the silhouette material;
  - `ChainlingRegister.prefab` (1500 × 1000 folder);
  - the Database tab's `RegisterStage` in the unified-dossier centre slot, stopping below the controller HUD's
    top-centre notch: (0.206, 0.014) → (0.794, 0.889), with a fit-to-slot mount (1.00 at 20:9, 0.92 at 1920 × 1080,
    0.99 at 2560 × 1080);
  - the NEW ENTRY stamp.

  Hand edits survive a re-run.
- **Rebuild:** `Rebuild Species Register (discards edits)` asks first. The register is nested in PlayerMenuRoot:
  change it in place rather than rebuilding it.
- **Old zone-list panels:** `TopLeft`, `TopCenter`, `TopRight`, `DialogueLowerCenter` and `DatabaseSheet` stay in the
  prefab, turned off; the Chainlings sandbox root still uses them. `ChainlingDatabaseMenuAuthoring` skips the
  register's buttons when it adds menu button motion.
- **Kit:**
  - Dossier stamp and dashed frames at PPU multiplier 2.4, photo frames at 1.25.
  - PixeloidSans with the stamp material for stamped words, PixeloidMono with the typed material for typed words.
  - Resurrect 64 inks only.

## Tests

| Test class | Covers |
|---|---|
| `ChainlingRegisterModelBuilderTests` | Numbers, card states, counts and NEW marks, milestones, owned-means-filed, page contents per state, the real database's numbering, copy |
| `ChainlingDexRecordsTests` | Per-profile records, viewed marks, encounter rules (PvP, boss, flee), first sightings, absorb |
| `SupabaseChainlingDexServiceTests` | Parsing the register; answering from local records without a server |
| `ChainlingRegisterPrefabTests` | Wiring, every page inside the folder, prompt fit, stamps and rings apart, page states, type and inks, touch targets, FILED only once, the NEW ENTRY stamp |
| `ChainlingDatabasePrefabTests` | The register in PlayerMenuRoot's centre slot; the old panels in the sandbox root |
| `Supabase/tests/profile_species_dex_v1.sql` | Privileges, wild-only sightings, first catch after release, starters, bad rows, other profiles, backfill and its idempotence |

## Not in this pass

- A server-side first-catch flag from capture finalize (see Data).
- Sightings from local, non-authoritative battles reach only this device's records.
- More than 18 species: the grid holds 18 cards. A second page or scrolling comes with the 19th species.
