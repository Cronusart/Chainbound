using System;
using System.Collections.Generic;
using UnityEngine;

namespace Chainbound.Combat
{
    /// <summary>
    /// How each gated feature unlocks: by a profile progression flag, by owning a key item, by a completed quest, or any
    /// of them (several rules for one feature also count as "any"). Read by <see cref="FeatureUnlockRuntime"/> from
    /// Resources/UI/FeatureUnlocks.
    /// - The Big Brain Book tab ("handbook") unlocks when Momo hands over the book: the handbook_unlocked flag or the
    ///   big_brain_book item.
    /// - The RAM shop ("ram_shop") unlocks when Rog explains RAM in the Loom Lab (ram_shop_unlocked), or once the intro
    ///   quest is complete, which is how players who finished the intro before Rog existed keep it on every device.
    /// </summary>
    [CreateAssetMenu(fileName = "FeatureUnlocks", menuName = "Chainbound/UI/Feature Unlocks")]
    public sealed class FeatureUnlockConfigSO : ScriptableObject
    {
        [Serializable]
        public struct Rule
        {
            [Tooltip("Feature key referenced by menu tabs and entries, e.g. handbook, ram_shop.")]
            public string featureKey;
            [Tooltip("Progression flag that unlocks it when true. Empty for none.")]
            public string flagKey;
            [Tooltip("Bag item that unlocks it while owned. Empty for none.")]
            public string itemId;
            [Tooltip("Quest that unlocks it once completed (server-backed quest state). Empty for none.")]
            public string completedQuestId;

            public Rule(string featureKey, string flagKey, string itemId, string completedQuestId = "")
            {
                this.featureKey = featureKey;
                this.flagKey = flagKey;
                this.itemId = itemId;
                this.completedQuestId = completedQuestId;
            }
        }

        [SerializeField] private Rule[] rules = DefaultRules();

        public IReadOnlyList<Rule> Rules => rules ?? Array.Empty<Rule>();

        /// <summary>The rules used when no config asset is present.</summary>
        public static Rule[] DefaultRules()
        {
            return new[]
            {
                new Rule(FeatureUnlockRuntime.Handbook, "handbook_unlocked", "big_brain_book"),
                new Rule(FeatureUnlockRuntime.RamShop, FeatureUnlockRuntime.RamShopFlag, ""),
                new Rule(FeatureUnlockRuntime.RamShop, "", "", "chainbound_intro"),
            };
        }
    }
}
