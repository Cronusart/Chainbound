using System;
using System.Collections.Generic;
using Chainbound.Combat;
using UnityEngine;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>Everything the register reads. All optional: missing pieces leave the matching lines empty.</summary>
    public sealed class ChainlingRegisterInputs
    {
        public SpeciesDatabaseSO Species;

        /// <summary>The server register merged with this device's records.</summary>
        public ChainlingDexSnapshot Dex;

        /// <summary>The chainlings the player has now (for "with you", best stars and the dossier link).</summary>
        public IReadOnlyList<PlayerRosterEntry> Roster;

        /// <summary>Where species live (habitats and rumours).</summary>
        public EncounterCatalogIndex Catalog;

        /// <summary>(speciesId, filed) → whether the player has opened that entry since. Defaults to "yes" (nothing new).</summary>
        public Func<string, bool, bool> IsViewed;

        /// <summary>speciesId → the name of the material it drops ("" if none).</summary>
        public Func<string, string> MaterialFor;
    }

    /// <summary>Builds the species register and its file pages from plain data (no Unity scene objects).</summary>
    public static class ChainlingRegisterModelBuilder
    {
        public static readonly int[] MilestoneSteps = { 5, 9, 14 };

        public static ChainlingRegisterModel Build(ChainlingRegisterInputs input)
        {
            input = input ?? new ChainlingRegisterInputs();
            var model = new ChainlingRegisterModel();
            Dictionary<string, RosterSummary> roster = SummarizeRoster(input.Roster);

            foreach (SpeciesDefinitionSO species in SpeciesDexNumbers.InRegisterOrder(input.Species))
            {
                string id = species.speciesId.Trim();
                ChainlingRegisterState state = StateOf(id, input.Dex, roster);
                int number = SpeciesDexNumbers.Resolve(input.Species, id);
                bool filedViewed = Viewed(input, id, true);
                bool seenViewed = Viewed(input, id, false);
                var cell = new ChainlingRegisterCell
                {
                    SpeciesId = id,
                    Number = number,
                    NumberLabel = SpeciesDexNumbers.Format(number),
                    State = state,
                    Name = state == ChainlingRegisterState.Unknown ? ChainlingRegisterCopy.UnknownName : DisplayName(species),
                    PrimaryType = state == ChainlingRegisterState.Unknown ? ChainlingType.None : species.primaryType,
                    SecondaryType = state == ChainlingRegisterState.Unknown ? ChainlingType.None : species.secondaryType,
                    FiledUnopened = state == ChainlingRegisterState.Filed && !filedViewed,
                    Owned = roster.ContainsKey(id),
                    Species = species,
                };
                cell.IsNew = state == ChainlingRegisterState.Filed ? !filedViewed
                    : state == ChainlingRegisterState.Seen && !seenViewed;
                model.Cells.Add(cell);

                if (state != ChainlingRegisterState.Unknown)
                    model.SeenCount++;
                if (state == ChainlingRegisterState.Filed)
                    model.FiledCount++;
            }

            model.Total = model.Cells.Count;
            model.FiledPercent = model.Total > 0 ? Mathf.RoundToInt(100f * model.FiledCount / model.Total) : 0;
            model.CountsLine = ChainlingRegisterCopy.Counts(model.SeenCount, model.FiledCount, model.Total);
            model.FiledStamp = ChainlingRegisterCopy.FiledStamp(model.FiledPercent);
            foreach (int threshold in MilestoneThresholds(model.Total))
            {
                model.Milestones.Add(new ChainlingRegisterMilestone
                {
                    Threshold = threshold,
                    Label = ChainlingRegisterCopy.Milestone(threshold, model.Total),
                    Earned = model.FiledCount >= threshold,
                });
            }

            return model;
        }

        /// <summary>Filing milestones: 5, 9 and 14 species (those below the total), then all of them.</summary>
        public static List<int> MilestoneThresholds(int total)
        {
            var thresholds = new List<int>();
            foreach (int step in MilestoneSteps)
            {
                if (step < total)
                    thresholds.Add(step);
            }

            if (total > 0)
                thresholds.Add(total);
            return thresholds;
        }

        public static ChainlingSpeciesFile BuildFile(ChainlingRegisterInputs input, ChainlingRegisterModel model, string speciesId)
        {
            input = input ?? new ChainlingRegisterInputs();
            ChainlingRegisterCell cell = model != null ? model.Find(speciesId) : null;
            var page = new ChainlingSpeciesFile();
            if (cell == null)
                return page;

            page.Cell = cell;
            page.NumberLabel = cell.NumberLabel;
            page.Name = cell.Name;
            SpeciesDefinitionSO species = cell.Species;
            ChainlingDexEntryRecord record = Entry(input.Dex, cell.SpeciesId);

            switch (cell.State)
            {
                case ChainlingRegisterState.Unknown:
                    page.NoTrace = ChainlingRegisterCopy.NoFieldTrace;
                    page.Rumour = ChainlingRegisterCopy.Rumour(RumourZone(input, model, cell.SpeciesId));
                    return page;

                case ChainlingRegisterState.Seen:
                    page.TypesLine = ChainlingRegisterCopy.Types(cell.PrimaryType, cell.SecondaryType);
                    page.SightedLine = ChainlingRegisterCopy.Sighted(record != null ? record.seenAt : "");
                    page.Classified = true;
                    page.ClassifiedStamp = ChainlingRegisterCopy.Classified;
                    return page;
            }

            page.TypesLine = ChainlingRegisterCopy.Types(cell.PrimaryType, cell.SecondaryType);
            if (species != null)
            {
                page.RarityStamp = ChainlingRegisterCopy.Rarity(species.rarity);
                page.Role = SpeciesCombatRoleResolver.FormatLabel(SpeciesCombatRoleResolver.Resolve(species));
                page.SignatureMove = MoveName(species.flagshipMove);
                page.FieldNotes = species.description != null ? species.description.Trim() : "";
                AddStats(page, species, input.Species);
            }

            page.Habitat = Habitat(input.Catalog, cell.SpeciesId);
            page.Drops = ChainlingRegisterCopy.Drops(input.MaterialFor != null ? input.MaterialFor(cell.SpeciesId) : "");
            page.FirstCaught = ChainlingRegisterCopy.FirstCaught(record != null ? record.caughtAt : "");
            RosterSummary mine = SummarizeRoster(input.Roster).TryGetValue(cell.SpeciesId, out RosterSummary found) ? found : null;
            page.OnFile = ChainlingRegisterCopy.OnFile(mine != null ? mine.Count : 0);
            page.BestStars = ChainlingRegisterCopy.BestStars(mine != null ? mine.BestStars : 0);
            page.CanOpenDossier = mine != null;
            page.PlayFiledSlam = cell.FiledUnopened;
            return page;
        }

        static ChainlingRegisterState StateOf(string speciesId, ChainlingDexSnapshot dex, Dictionary<string, RosterSummary> roster)
        {
            if (roster.ContainsKey(speciesId) || Contains(dex != null ? dex.caughtSpeciesIds : null, speciesId))
                return ChainlingRegisterState.Filed;
            if (Contains(dex != null ? dex.seenSpeciesIds : null, speciesId))
                return ChainlingRegisterState.Seen;
            return ChainlingRegisterState.Unknown;
        }

        static bool Viewed(ChainlingRegisterInputs input, string speciesId, bool filed)
        {
            return input.IsViewed == null || input.IsViewed(speciesId, filed);
        }

        /// <summary>The first zone this species lives in where the player has met anything else.</summary>
        static string RumourZone(ChainlingRegisterInputs input, ChainlingRegisterModel model, string speciesId)
        {
            if (input.Catalog == null)
                return "";

            foreach (EncounterCatalogSpecies home in input.Catalog.FindSpecies(speciesId))
            {
                foreach (EncounterCatalogZone zone in input.Catalog.Zones)
                {
                    if (zone == null || zone.zoneId != home.zoneId || zone.species == null)
                        continue;
                    foreach (EncounterCatalogSpecies neighbour in zone.species)
                    {
                        if (neighbour == null || string.Equals(neighbour.speciesId, speciesId, StringComparison.OrdinalIgnoreCase))
                            continue;
                        ChainlingRegisterCell met = model.Find(neighbour.speciesId);
                        if (met != null && met.State != ChainlingRegisterState.Unknown)
                            return !string.IsNullOrWhiteSpace(home.zoneDisplayName) ? home.zoneDisplayName : zone.displayName;
                    }
                }
            }

            return "";
        }

        static string Habitat(EncounterCatalogIndex catalog, string speciesId)
        {
            if (catalog == null)
                return "";

            var lines = new List<string>();
            foreach (EncounterCatalogSpecies slot in catalog.FindSpecies(speciesId))
            {
                string line = ChainlingRegisterCopy.Habitat(slot.zoneDisplayName, EncounterCatalogIndex.FormatTime(slot.allowedSegments),
                    EncounterCatalogIndex.FormatFrequency(slot.weight, slot.zoneTotalWeight));
                if (line.Length > 0 && !lines.Contains(line))
                    lines.Add(line);
                if (lines.Count == 2)
                    break;
            }

            return string.Join("\n", lines);
        }

        static void AddStats(ChainlingSpeciesFile page, SpeciesDefinitionSO species, SpeciesDatabaseSO database)
        {
            int[] values = Stats(species);
            int[] highest = new int[values.Length];
            if (database != null && database.species != null)
            {
                foreach (SpeciesDefinitionSO other in database.species)
                {
                    if (other == null)
                        continue;
                    int[] theirs = Stats(other);
                    for (int i = 0; i < highest.Length; i++)
                        highest[i] = Mathf.Max(highest[i], theirs[i]);
                }
            }

            for (int i = 0; i < values.Length; i++)
            {
                int top = Mathf.Max(highest[i], values[i]);
                page.Stats.Add(new ChainlingStatBar
                {
                    Label = ChainlingRegisterCopy.StatLabels[i],
                    Value = values[i],
                    Fill = top > 0 ? Mathf.Clamp01((float)values[i] / top) : 0f,
                });
            }
        }

        static int[] Stats(SpeciesDefinitionSO species)
        {
            return new[]
            {
                species.baseMaxHP, species.baseMeleeAtk, species.baseMeleeDef,
                species.baseRangedAtk, species.baseRangedDef, species.baseSpeed,
            };
        }

        sealed class RosterSummary
        {
            public int Count;
            public int BestStars;
        }

        static Dictionary<string, RosterSummary> SummarizeRoster(IReadOnlyList<PlayerRosterEntry> roster)
        {
            var summary = new Dictionary<string, RosterSummary>(StringComparer.OrdinalIgnoreCase);
            if (roster == null)
                return summary;

            foreach (PlayerRosterEntry entry in roster)
            {
                string id = entry != null && entry.snapshot != null ? entry.snapshot.speciesId : null;
                if (string.IsNullOrWhiteSpace(id))
                    continue;
                id = id.Trim();
                if (!summary.TryGetValue(id, out RosterSummary mine))
                    summary[id] = mine = new RosterSummary();
                mine.Count++;
                mine.BestStars = Mathf.Max(mine.BestStars, entry.snapshot.stars);
            }

            return summary;
        }

        static ChainlingDexEntryRecord Entry(ChainlingDexSnapshot dex, string speciesId)
        {
            if (dex == null || dex.entries == null)
                return null;
            foreach (ChainlingDexEntryRecord entry in dex.entries)
            {
                if (entry != null && string.Equals(entry.speciesId, speciesId, StringComparison.OrdinalIgnoreCase))
                    return entry;
            }

            return null;
        }

        static bool Contains(List<string> ids, string speciesId)
        {
            if (ids == null)
                return false;
            foreach (string id in ids)
            {
                if (string.Equals(id != null ? id.Trim() : null, speciesId, StringComparison.OrdinalIgnoreCase))
                    return true;
            }

            return false;
        }

        static string DisplayName(SpeciesDefinitionSO species)
        {
            return !string.IsNullOrWhiteSpace(species.displayName) ? species.displayName.Trim() : species.speciesId;
        }

        static string MoveName(MoveDefinitionSO move)
        {
            if (move == null)
                return "";
            return !string.IsNullOrWhiteSpace(move.displayName) ? move.displayName.Trim() : move.moveId ?? "";
        }
    }
}
