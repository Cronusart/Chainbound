using System.Collections.Generic;
using NUnit.Framework;
using SignalJam.UI.MenuNavigation;
using UnityEngine;

namespace Chainbound.Combat.Tests
{
    /// <summary>The species register as the player sees it: numbers, card states, counts, milestones and file pages.</summary>
    public sealed class ChainlingRegisterModelBuilderTests
    {
        readonly List<Object> made = new List<Object>();

        [TearDown]
        public void TearDown()
        {
            foreach (Object asset in made)
            {
                if (asset != null)
                    Object.DestroyImmediate(asset);
            }

            made.Clear();
        }

        [Test]
        public void Numbers_UseTheDexNumberThenTheDatabasePlace()
        {
            SpeciesDatabaseSO database = Database(Species("alpha", "Alpha", 0), Species("beta", "Beta", 7), Species("gamma", "Gamma", 0));

            Assert.That(SpeciesDexNumbers.Resolve(database, "alpha"), Is.EqualTo(1));
            Assert.That(SpeciesDexNumbers.Resolve(database, "BETA"), Is.EqualTo(7), "an explicit number wins, any case");
            Assert.That(SpeciesDexNumbers.Resolve(database, "gamma"), Is.EqualTo(3));
            Assert.That(SpeciesDexNumbers.Resolve(database, "nobody"), Is.Zero);
            Assert.That(SpeciesDexNumbers.Format(7), Is.EqualTo("NO. 007"));
            Assert.That(SpeciesDexNumbers.Format(0), Is.EqualTo("NO. ---"));

            List<SpeciesDefinitionSO> order = SpeciesDexNumbers.InRegisterOrder(database);
            Assert.That(order.ConvertAll(species => species.speciesId), Is.EqualTo(new[] { "alpha", "gamma", "beta" }));
        }

        [Test]
        public void Cards_ShowUnknownSeenAndFiledWithCountsAndNewMarks()
        {
            SpeciesDatabaseSO database = Database(
                Species("alpha", "Alpha", 1), Species("beta", "Beta", 2), Species("gamma", "Gamma", 3), Species("delta", "Delta", 4));
            var viewed = new HashSet<string> { "beta|seen", "gamma|seen" };
            ChainlingRegisterModel model = ChainlingRegisterModelBuilder.Build(new ChainlingRegisterInputs
            {
                Species = database,
                Dex = new ChainlingDexSnapshot
                {
                    seenSpeciesIds = new List<string> { "beta", "gamma" },
                    caughtSpeciesIds = new List<string> { "gamma" },
                },
                IsViewed = (id, filed) => viewed.Contains(id + (filed ? "|filed" : "|seen")),
            });

            Assert.That(model.Cells.ConvertAll(cell => cell.State), Is.EqualTo(new[]
            {
                ChainlingRegisterState.Unknown, ChainlingRegisterState.Seen, ChainlingRegisterState.Filed, ChainlingRegisterState.Unknown,
            }));
            Assert.That(model.Cells[0].Name, Is.EqualTo("???"));
            Assert.That(model.Cells[0].PrimaryType, Is.EqualTo(ChainlingType.None), "an unknown card gives nothing away");
            Assert.That(model.Cells[1].Name, Is.EqualTo("Beta"));
            Assert.That(model.Cells[2].NumberLabel, Is.EqualTo("NO. 003"));

            Assert.That(model.SeenCount, Is.EqualTo(2), "filed counts as seen");
            Assert.That(model.FiledCount, Is.EqualTo(1));
            Assert.That(model.CountsLine, Is.EqualTo("SEEN 2/4  ·  CAUGHT 1/4"));
            Assert.That(model.FiledStamp, Is.EqualTo("25% FILED"));

            Assert.That(model.Cells[1].IsNew, Is.False, "seen and already opened");
            Assert.That(model.Cells[2].IsNew, Is.True, "opened while seen, filed since: new again");
            Assert.That(model.Cells[2].FiledUnopened, Is.True);
            Assert.That(model.Cells[0].IsNew, Is.False, "nothing new about an unknown");

            Assert.That(model.Filtered(ChainlingRegisterFilter.Seen).ConvertAll(cell => cell.SpeciesId), Is.EqualTo(new[] { "beta" }));
            Assert.That(model.Filtered(ChainlingRegisterFilter.Caught).ConvertAll(cell => cell.SpeciesId), Is.EqualTo(new[] { "gamma" }));
            Assert.That(model.Filtered(ChainlingRegisterFilter.Missing).ConvertAll(cell => cell.SpeciesId), Is.EqualTo(new[] { "alpha", "delta" }));
            Assert.That(model.Filtered(ChainlingRegisterFilter.All).Count, Is.EqualTo(4));
        }

        [Test]
        public void Milestones_ComeAt5_9_14_AndTheWholeRegister()
        {
            var species = new List<SpeciesDefinitionSO>();
            var caught = new List<string>();
            for (int i = 1; i <= 18; i++)
            {
                species.Add(Species("s" + i, "S" + i, i));
                if (i <= 9)
                    caught.Add("s" + i);
            }

            ChainlingRegisterModel model = ChainlingRegisterModelBuilder.Build(new ChainlingRegisterInputs
            {
                Species = Database(species.ToArray()),
                Dex = new ChainlingDexSnapshot { caughtSpeciesIds = caught },
            });

            Assert.That(model.Milestones.ConvertAll(m => m.Label), Is.EqualTo(new[] { "5 FILED", "9 FILED", "14 FILED", "ALL 18" }));
            Assert.That(model.Milestones.ConvertAll(m => m.Earned), Is.EqualTo(new[] { true, true, false, false }));
            Assert.That(model.FiledStamp, Is.EqualTo("50% FILED"));
            Assert.That(ChainlingRegisterModelBuilder.MilestoneThresholds(4), Is.EqualTo(new[] { 4 }), "a small register only has the whole of it");
        }

        [Test]
        public void OwnedSpecies_AreFiledEvenBeforeTheServerSaysSo()
        {
            ChainlingRegisterModel model = ChainlingRegisterModelBuilder.Build(new ChainlingRegisterInputs
            {
                Species = Database(Species("alpha", "Alpha", 1)),
                Roster = new[] { Lead("alpha", 2) },
            });

            Assert.That(model.Cells[0].State, Is.EqualTo(ChainlingRegisterState.Filed));
            Assert.That(model.Cells[0].Owned, Is.True);
        }

        [Test]
        public void FilePages_ShowWhatEachStateHasEarned()
        {
            SpeciesDefinitionSO alpha = Species("alpha", "Alpha", 1, hp: 50, speed: 20);
            alpha.primaryType = ChainlingType.Gas;
            alpha.secondaryType = ChainlingType.Mined;
            alpha.rarity = RarityTier.Rare;
            alpha.description = "Drifts over the grass at dusk.";
            SpeciesDefinitionSO beta = Species("beta", "Beta", 2, hp: 100, speed: 10);
            SpeciesDefinitionSO gamma = Species("gamma", "Gamma", 3);
            SpeciesDefinitionSO hermit = Species("hermit", "Hermit", 4);
            SpeciesDatabaseSO database = Database(alpha, beta, gamma, hermit);

            var inputs = new ChainlingRegisterInputs
            {
                Species = database,
                Catalog = EncounterCatalogIndex.Build(new[]
                {
                    Zone("link1_grass", "alpha", "beta", "gamma"),
                    Zone("loomville_grass", "hermit"),
                }, database),
                Dex = new ChainlingDexSnapshot
                {
                    seenSpeciesIds = new List<string> { "alpha", "beta" },
                    caughtSpeciesIds = new List<string> { "alpha" },
                    entries = new List<ChainlingDexEntryRecord>
                    {
                        new ChainlingDexEntryRecord { speciesId = "alpha", seenAt = "2026-11-02T10:00:00+00:00", caughtAt = "2026-11-03T09:30:00+00:00" },
                        new ChainlingDexEntryRecord { speciesId = "beta", seenAt = "2026-11-04T08:00:00+00:00" },
                    },
                },
                Roster = new[] { Lead("alpha", 3), Lead("alpha", 5) },
                MaterialFor = id => id == "alpha" ? "Float Membrane" : "",
                IsViewed = (id, filed) => false,
            };
            ChainlingRegisterModel model = ChainlingRegisterModelBuilder.Build(inputs);

            ChainlingSpeciesFile filed = ChainlingRegisterModelBuilder.BuildFile(inputs, model, "alpha");
            Assert.That(filed.Classified, Is.False);
            Assert.That(filed.TypesLine, Is.EqualTo(MoveSelectDisplayUtility.FormatTypeName(ChainlingType.Gas) + " / " +
                                                    MoveSelectDisplayUtility.FormatTypeName(ChainlingType.Mined)));
            Assert.That(filed.RarityStamp, Is.EqualTo("RARE"));
            Assert.That(filed.FieldNotes, Is.EqualTo("Drifts over the grass at dusk."));
            Assert.That(filed.Habitat, Does.StartWith("Link 1 · Any"));
            Assert.That(filed.Drops, Is.EqualTo("Drops Float Membrane"));
            Assert.That(filed.FirstCaught, Is.EqualTo("First caught 03 Nov 2026"));
            Assert.That(filed.OnFile, Is.EqualTo("2 with you"));
            Assert.That(filed.BestStars, Is.EqualTo("Best 5 stars"));
            Assert.That(filed.CanOpenDossier, Is.True);
            Assert.That(filed.PlayFiledSlam, Is.True, "never opened since it was filed");
            Assert.That(filed.Stats.ConvertAll(bar => bar.Label), Is.EqualTo(ChainlingRegisterCopy.StatLabels));
            Assert.That(filed.Stats[0].Fill, Is.EqualTo(0.5f).Within(0.001f), "HP 50 against the register's best 100");
            Assert.That(filed.Stats[5].Fill, Is.EqualTo(1f).Within(0.001f), "the fastest");

            ChainlingSpeciesFile seen = ChainlingRegisterModelBuilder.BuildFile(inputs, model, "beta");
            Assert.That(seen.Classified, Is.True);
            Assert.That(seen.ClassifiedStamp, Is.EqualTo("CLASSIFIED"));
            Assert.That(seen.SightedLine, Is.EqualTo("Sighted 04 Nov 2026"));
            Assert.That(seen.FieldNotes + seen.Habitat + seen.RarityStamp + seen.Drops, Is.Empty, "nothing past the bars");
            Assert.That(seen.Stats, Is.Empty);

            ChainlingSpeciesFile rumour = ChainlingRegisterModelBuilder.BuildFile(inputs, model, "gamma");
            Assert.That(rumour.Name, Is.EqualTo("???"));
            Assert.That(rumour.NoTrace, Is.EqualTo("No field trace."));
            Assert.That(rumour.Rumour, Is.EqualTo("Rumoured around Link 1."), "it shares a zone with what the player has met");
            Assert.That(rumour.TypesLine, Is.Empty);

            ChainlingSpeciesFile hidden = ChainlingRegisterModelBuilder.BuildFile(inputs, model, "hermit");
            Assert.That(hidden.Rumour, Is.Empty, "nobody has been to Loomville");
        }

        [Test]
        public void RealDatabase_EverySpeciesHasItsOwnFixedNumber()
        {
            var database = UnityEditor.AssetDatabase.LoadAssetAtPath<SpeciesDatabaseSO>(
                "Assets/Data/Combat/ChainlingSpecies/Database/SpeciesDatabase.asset");
            Assert.That(database, Is.Not.Null);

            var numbers = new HashSet<int>();
            foreach (SpeciesDefinitionSO species in database.species)
            {
                Assert.That(species, Is.Not.Null, "an empty slot in the species database");
                Assert.That(species.dexNumber, Is.GreaterThan(0), species.speciesId + " has no fixed number");
                Assert.That(numbers.Add(species.dexNumber), Is.True, species.speciesId + " shares its number");
            }

            for (int number = 1; number <= database.species.Count; number++)
                Assert.That(numbers, Does.Contain(number), "the register runs 1.." + database.species.Count + " without gaps");
        }

        [Test]
        public void Copy_ReadsPlainly()
        {
            Assert.That(ChainlingDexCopy.NewSighting(new[] { ChainlingDexCopy.Species(12, "Kreechank") }),
                Is.EqualTo("New sighting! No. 012 Kreechank is in your species register."));
            Assert.That(ChainlingDexCopy.NewSighting(new[] { "No. 004 Kreechank", "No. 010 Deghoul", "No. 011 Gilarime" }),
                Is.EqualTo("New sightings! No. 004 Kreechank, No. 010 Deghoul and No. 011 Gilarime are in your species register."));
            Assert.That(ChainlingDexCopy.NewSighting(new string[0]), Is.Empty, "no page when nothing is new");
            Assert.That(ChainlingDexCopy.Species(0, "Mystery"), Is.EqualTo("No. --- Mystery"));
            Assert.That(ChainlingRegisterCopy.NewEntry, Is.EqualTo(ChainlingDexCopy.NewEntry));
            Assert.That(ChainlingRegisterCopy.OnFile(0), Is.EqualTo("None with you now"));
            Assert.That(ChainlingRegisterCopy.OnFile(1), Is.EqualTo("1 with you"));
            Assert.That(ChainlingRegisterCopy.BestStars(1), Is.EqualTo("Best 1 star"));
            Assert.That(ChainlingRegisterCopy.BestStars(0), Is.Empty);
            Assert.That(ChainlingRegisterCopy.Sighted("not a date"), Is.EqualTo("Sighted"));
            Assert.That(ChainlingRegisterCopy.FirstCaught(""), Is.Empty, "no bare \"First caught\" without a date");
            Assert.That(ChainlingRegisterCopy.Filter(ChainlingRegisterFilter.Missing), Is.EqualTo("MISSING"));
        }

        SpeciesDefinitionSO Species(string id, string name, int number, int hp = 40, int speed = 10)
        {
            SpeciesDefinitionSO species = ScriptableObject.CreateInstance<SpeciesDefinitionSO>();
            species.speciesId = id;
            species.displayName = name;
            species.dexNumber = number;
            species.baseMaxHP = hp;
            species.baseMeleeAtk = 10;
            species.baseMeleeDef = 10;
            species.baseRangedAtk = 10;
            species.baseRangedDef = 10;
            species.baseSpeed = speed;
            made.Add(species);
            return species;
        }

        SpeciesDatabaseSO Database(params SpeciesDefinitionSO[] species)
        {
            SpeciesDatabaseSO database = ScriptableObject.CreateInstance<SpeciesDatabaseSO>();
            database.species = new List<SpeciesDefinitionSO>(species);
            made.Add(database);
            return database;
        }

        EncounterZoneSO Zone(string zoneId, params string[] speciesIds)
        {
            EncounterZoneSO zone = ScriptableObject.CreateInstance<EncounterZoneSO>();
            zone.zoneId = zoneId;
            zone.entryMergeMode = EncounterEntryMergeMode.Replace;
            zone.entries = new List<ZoneEncounterEntry>();
            foreach (string id in speciesIds)
                zone.entries.Add(new ZoneEncounterEntry { speciesId = id, weight = 10, baseCaptureRate = 55 });
            made.Add(zone);
            return zone;
        }

        static PlayerRosterEntry Lead(string speciesId, int stars)
        {
            return new PlayerRosterEntry { snapshot = new ChainlingSnapshot { speciesId = speciesId, stars = stars } };
        }
    }
}
