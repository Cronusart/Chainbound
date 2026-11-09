using System;
using System.Collections.Generic;
using UnityEngine;

namespace Chainbound.Combat
{
    /// <summary>
    /// Source of truth for PvP modes (D5: authored in Unity, exported to the edge functions).
    /// Also the client's ruleset registry: a mode the server lists can only be played when its ruleset
    /// is in <see cref="rulesets"/>, because both phones must run the same combat rules.
    /// Lives at Resources/Combat/PvpModeCatalog so the queue screen can load it without scene wiring.
    /// </summary>
    [CreateAssetMenu(fileName = "PvpModeCatalog", menuName = "Chainbound/Combat/PvP/Mode Catalog")]
    public sealed class PvpModeCatalogSO : ScriptableObject
    {
        public const string ResourcesPath = "Combat/PvpModeCatalog";

        [Tooltip("Every mode the server should know. Disabled modes export but are not listed.")]
        public List<PvpModeDefinitionSO> modes = new List<PvpModeDefinitionSO>();

        [Tooltip("Rulesets shipped in this build. Ship a cup's ruleset before the cup goes live.")]
        public List<CombatRulesetSO> rulesets = new List<CombatRulesetSO>();

        [Header("Eligibility catalog sources")]
        public SpeciesDatabaseSO speciesDatabase;
        public MoveDatabaseSO moveDatabase;

        [NonSerialized] private PvpEligibilityCatalog cachedCatalog;
        private static PvpModeCatalogSO cachedInstance;
        private static bool loadAttempted;

        public static PvpModeCatalogSO Load()
        {
            if (cachedInstance == null && !loadAttempted)
            {
                loadAttempted = true;
                cachedInstance = Resources.Load<PvpModeCatalogSO>(ResourcesPath);
            }
            return cachedInstance;
        }

        public CombatRulesetSO FindRuleset(string rulesetId)
        {
            if (string.IsNullOrWhiteSpace(rulesetId) || rulesets == null)
                return null;
            string id = rulesetId.Trim();
            for (int i = 0; i < rulesets.Count; i++)
            {
                CombatRulesetSO ruleset = rulesets[i];
                if (ruleset != null && string.Equals(ruleset.rulesetId, id, StringComparison.Ordinal))
                    return ruleset;
            }
            return null;
        }

        /// <summary>Species types and stat totals, move categories and rarities, keyed by id.</summary>
        public PvpEligibilityCatalog BuildEligibilityCatalog()
        {
            if (cachedCatalog != null)
                return cachedCatalog;
            cachedCatalog = BuildEligibilityCatalog(
                speciesDatabase != null ? speciesDatabase.species : null,
                moveDatabase != null ? moveDatabase.moves : null);
            return cachedCatalog;
        }

        public static PvpEligibilityCatalog BuildEligibilityCatalog(
            IEnumerable<SpeciesDefinitionSO> species,
            IEnumerable<MoveDefinitionSO> moves)
        {
            var catalog = new PvpEligibilityCatalog();
            if (species != null)
            {
                foreach (SpeciesDefinitionSO entry in species)
                {
                    if (entry == null || string.IsNullOrWhiteSpace(entry.speciesId))
                        continue;
                    catalog.Species[entry.speciesId.Trim()] = new PvpEligibilitySpecies
                    {
                        PrimaryType = entry.primaryType.ToString(),
                        SecondaryType = entry.secondaryType.ToString(),
                        BaseStatTotal = entry.BaseNetStatTotal,
                    };
                }
            }

            if (moves != null)
            {
                foreach (MoveDefinitionSO entry in moves)
                {
                    if (entry == null || string.IsNullOrWhiteSpace(entry.moveId))
                        continue;
                    catalog.Moves[entry.moveId.Trim()] = new PvpEligibilityMove
                    {
                        Category = entry.category.ToString(),
                        Rarity = entry.rarity.ToString(),
                    };
                }
            }

            return catalog;
        }

        private void OnValidate()
        {
            cachedCatalog = null;
        }
    }
}
