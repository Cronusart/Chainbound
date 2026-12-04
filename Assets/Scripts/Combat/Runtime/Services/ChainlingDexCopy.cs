using System.Collections.Generic;

namespace Chainbound.Combat
{
    /// <summary>
    /// What battles and captures say about the species register: the capture portrait's NEW ENTRY stamp and the
    /// battle-start NEW SIGHTING page. The register screen's own words live with the screen (ChainlingRegisterCopy).
    /// </summary>
    public static class ChainlingDexCopy
    {
        /// <summary>Stamped on a capture portrait the first time a species is filed.</summary>
        public const string NewEntry = "NEW ENTRY";

        /// <summary>"No. 012 Kreechank"; "No. ---" while the species has no register number.</summary>
        public static string Species(int number, string name)
        {
            string label = number > 0 ? "No. " + number.ToString("000") : "No. ---";
            return string.IsNullOrWhiteSpace(name) ? label : label + " " + name.Trim();
        }

        /// <summary>
        /// The page a wild battle opens with when it shows species this player has never met:
        /// "New sighting! No. 012 Kreechank is in your species register." Empty when there are none.
        /// </summary>
        public static string NewSighting(IReadOnlyList<string> species)
        {
            var named = new List<string>();
            if (species != null)
            {
                foreach (string entry in species)
                {
                    if (!string.IsNullOrWhiteSpace(entry))
                        named.Add(entry.Trim());
                }
            }

            if (named.Count == 0)
                return "";
            if (named.Count == 1)
                return "New sighting! " + named[0] + " is in your species register.";
            string list = string.Join(", ", named.GetRange(0, named.Count - 1)) + " and " + named[named.Count - 1];
            return "New sightings! " + list + " are in your species register.";
        }
    }
}
