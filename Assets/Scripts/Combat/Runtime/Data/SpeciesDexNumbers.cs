using System;
using System.Collections.Generic;

namespace Chainbound.Combat
{
    /// <summary>
    /// Species register numbers. A species' own <see cref="SpeciesDefinitionSO.dexNumber"/> wins; an unnumbered species
    /// falls back to its place in the species database, which is how the Chainlings dossier has always numbered them.
    /// Setting every dexNumber keeps the numbers fixed when the database list is reordered.
    /// </summary>
    public static class SpeciesDexNumbers
    {
        public static int Resolve(SpeciesDatabaseSO database, string speciesId)
        {
            if (database == null || database.species == null || string.IsNullOrWhiteSpace(speciesId))
                return 0;

            string id = speciesId.Trim();
            for (int i = 0; i < database.species.Count; i++)
            {
                SpeciesDefinitionSO species = database.species[i];
                if (species != null && string.Equals(species.speciesId, id, StringComparison.OrdinalIgnoreCase))
                    return species.dexNumber > 0 ? species.dexNumber : i + 1;
            }

            return 0;
        }

        /// <summary>"NO. 007" (three digits); "NO. ---" for an unnumbered species.</summary>
        public static string Format(int number)
        {
            return number > 0 ? "NO. " + number.ToString("000") : "NO. ---";
        }

        /// <summary>The database's species in register order (by number, then name), skipping empty slots.</summary>
        public static List<SpeciesDefinitionSO> InRegisterOrder(SpeciesDatabaseSO database)
        {
            var ordered = new List<SpeciesDefinitionSO>();
            if (database == null || database.species == null)
                return ordered;

            foreach (SpeciesDefinitionSO species in database.species)
            {
                if (species != null && !string.IsNullOrWhiteSpace(species.speciesId))
                    ordered.Add(species);
            }

            ordered.Sort((a, b) =>
            {
                int byNumber = Resolve(database, a.speciesId).CompareTo(Resolve(database, b.speciesId));
                return byNumber != 0 ? byNumber : string.CompareOrdinal(a.speciesId, b.speciesId);
            });
            return ordered;
        }
    }
}
