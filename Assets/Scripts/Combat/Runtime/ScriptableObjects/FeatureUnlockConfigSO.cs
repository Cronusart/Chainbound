using System;
using System.Collections.Generic;
using UnityEngine;

namespace Chainbound.Combat
{
    /// <summary>
    /// How each gated feature unlocks: by a profile progression flag, by owning a key item, or either. Read by
    /// <see cref="FeatureUnlockRuntime"/> from Resources/UI/FeatureUnlocks. The Big Brain Book tab ("handbook") unlocks
    /// when Momo hands over the book: the handbook_unlocked flag or the big_brain_book item.
    /// </summary>
    [CreateAssetMenu(fileName = "FeatureUnlocks", menuName = "Chainbound/UI/Feature Unlocks")]
    public sealed class FeatureUnlockConfigSO : ScriptableObject
    {
        [Serializable]
        public struct Rule
        {
            [Tooltip("Feature key referenced by menu tabs, e.g. handbook.")]
            public string featureKey;
            [Tooltip("Progression flag that unlocks it when true. Empty for none.")]
            public string flagKey;
            [Tooltip("Bag item that unlocks it while owned. Empty for none.")]
            public string itemId;

            public Rule(string featureKey, string flagKey, string itemId)
            {
                this.featureKey = featureKey;
                this.flagKey = flagKey;
                this.itemId = itemId;
            }
        }

        [SerializeField] private Rule[] rules = DefaultRules();

        public IReadOnlyList<Rule> Rules => rules ?? Array.Empty<Rule>();

        /// <summary>The rules used when no config asset is present.</summary>
        public static Rule[] DefaultRules()
        {
            return new[] { new Rule(FeatureUnlockRuntime.Handbook, "handbook_unlocked", "big_brain_book") };
        }
    }
}
