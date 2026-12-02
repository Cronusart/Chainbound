using System;
using System.Collections.Generic;
using UnityEngine;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>
    /// The academy titles on the ID card, earned automatically. Rules are listed from least to most prestigious; the
    /// card shows the last rule whose thresholds the player meets, and the first one when none (FRESHMAN by default).
    /// </summary>
    [CreateAssetMenu(fileName = "ProfileTitleCatalog", menuName = "Chainbound/UI/Profile Title Catalog")]
    public sealed class ProfileTitleCatalogSO : ScriptableObject
    {
        [SerializeField] private List<ProfileTitleRule> titles = new List<ProfileTitleRule>(ProfileTitleRule.Defaults);

        public IReadOnlyList<ProfileTitleRule> Titles => titles != null && titles.Count > 0 ? titles : ProfileTitleRule.Defaults;
    }

    [Serializable]
    public sealed class ProfileTitleRule
    {
        public string title = "";
        [Min(0)] public int minCaptures;
        [Min(0)] public int minWins;
        [Min(0)] public int minSpecies;

        public bool IsMet(int captures, int wins, int species)
        {
            return captures >= minCaptures && wins >= minWins && species >= minSpecies;
        }

        /// <summary>The ladder used when no catalog asset is assigned.</summary>
        public static readonly ProfileTitleRule[] Defaults =
        {
            new ProfileTitleRule { title = "Freshman" },
            new ProfileTitleRule { title = "Field Recruit", minCaptures = 1 },
            new ProfileTitleRule { title = "Specimen Collector", minSpecies = 5 },
            new ProfileTitleRule { title = "Arena Regular", minWins = 10, minSpecies = 5 },
            new ProfileTitleRule { title = "Senior Researcher", minCaptures = 25, minSpecies = 9 },
            new ProfileTitleRule { title = "Registrar's Pick", minCaptures = 60, minWins = 40, minSpecies = 14 },
            new ProfileTitleRule { title = "Valedictorian", minSpecies = 18 },
        };
    }
}
