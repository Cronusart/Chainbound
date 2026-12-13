using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace Chainbound.Combat
{
    /// <summary>
    /// Which gated features the current profile has unlocked, such as the Big Brain Book menu tab and the RAM shop. A
    /// feature unlocks when its progression flag is true, while the player owns its key item, once its quest is
    /// complete, or under a development override (rules in <see cref="FeatureUnlockConfigSO"/>). Sources report in as
    /// they load: player stats, world flags, the bag, quest state and narrative grants. Reports are scoped to the profile
    /// that sent them, so another profile on the same device never inherits an unlock. <see cref="Changed"/> fires only
    /// when a feature actually locks or unlocks.
    /// </summary>
    public static class FeatureUnlockRuntime
    {
        public const string Handbook = "handbook";
        public const string RamShop = "ram_shop";
        /// <summary>The progression flag Rog sets when he unlocks the shop (a durable, server-synced flag).</summary>
        public const string RamShopFlag = "ram_shop_unlocked";
        public const string ConfigResourcePath = "UI/FeatureUnlocks";

        /// <summary>A feature locked or unlocked. Raised on the thread that reported it (the main thread in play).</summary>
        public static event Action Changed;

        private static readonly Dictionary<string, bool> flags = new Dictionary<string, bool>(StringComparer.Ordinal);
        private static readonly HashSet<string> ownedItems = new HashSet<string>(StringComparer.Ordinal);
        private static readonly HashSet<string> completedQuests = new HashSet<string>(StringComparer.Ordinal);
        private static readonly HashSet<string> devOverrides = new HashSet<string>(StringComparer.Ordinal);
        private static string reportedProfileId = "";
        private static FeatureUnlockConfigSO.Rule[] rules;
        private static Func<string> currentProfileId = DefaultCurrentProfileId;

        /// <summary>True when the feature is unlocked for the current profile.</summary>
        public static bool IsUnlocked(string featureKey)
        {
            string key = Normalize(featureKey);
            if (key.Length == 0)
                return false;
            if (devOverrides.Contains(key))
                return true;
            if (!ReportsMatchCurrentProfile())
                return false;

            foreach (FeatureUnlockConfigSO.Rule rule in Rules())
            {
                if (!string.Equals(Normalize(rule.featureKey), key, StringComparison.Ordinal))
                    continue;
                string flag = Normalize(rule.flagKey);
                if (flag.Length > 0 && flags.TryGetValue(flag, out bool on) && on)
                    return true;
                string item = Normalize(rule.itemId);
                if (item.Length > 0 && ownedItems.Contains(item))
                    return true;
                string quest = Normalize(rule.completedQuestId);
                if (quest.Length > 0 && completedQuests.Contains(quest))
                    return true;
            }

            return false;
        }

        /// <summary>
        /// Every quest <paramref name="profileId"/> has completed (a whole snapshot, such as after hydration): replaces what
        /// was reported before.
        /// </summary>
        public static void ReportCompletedQuests(string profileId, IEnumerable<string> completedQuestIds)
        {
            string before = UnlockedSignature();
            AdoptProfile(profileId);
            completedQuests.Clear();
            if (completedQuestIds != null)
            {
                foreach (string questId in completedQuestIds)
                {
                    string quest = Normalize(questId);
                    if (quest.Length > 0 && IsRuleQuest(quest))
                        completedQuests.Add(quest);
                }
            }

            RaiseIfChanged(before);
        }

        /// <summary>One quest completed (or reopened) for <paramref name="profileId"/>.</summary>
        public static void ReportQuestCompleted(string profileId, string questId, bool completed)
        {
            string quest = Normalize(questId);
            if (quest.Length == 0 || !IsRuleQuest(quest))
                return;

            string before = UnlockedSignature();
            AdoptProfile(profileId);
            if (completed)
                completedQuests.Add(quest);
            else
                completedQuests.Remove(quest);
            RaiseIfChanged(before);
        }

        /// <summary>A progression flag for <paramref name="profileId"/> (stats, world flags, a narrative grant).</summary>
        public static void ReportFlag(string profileId, string flagKey, bool value)
        {
            string flag = Normalize(flagKey);
            if (flag.Length == 0 || !IsRuleFlag(flag))
                return;

            string before = UnlockedSignature();
            AdoptProfile(profileId);
            flags[flag] = value;
            RaiseIfChanged(before);
        }

        /// <summary>The bag for <paramref name="profileId"/>: every stack with a quantity counts as owned.</summary>
        public static void ReportInventory(string profileId, InventorySnapshot snapshot)
        {
            if (snapshot == null)
                return;

            string before = UnlockedSignature();
            AdoptProfile(profileId);
            ownedItems.Clear();
            if (snapshot.stacks != null)
            {
                foreach (MenuInventoryItemStack stack in snapshot.stacks)
                {
                    string item = Normalize(stack != null ? stack.itemId : null);
                    if (item.Length > 0 && stack.quantity > 0)
                        ownedItems.Add(item);
                }
            }

            RaiseIfChanged(before);
        }

        /// <summary>Editor and development builds: force a feature open regardless of profile state.</summary>
        public static void SetDevOverride(string featureKey, bool unlocked)
        {
            string key = Normalize(featureKey);
            if (key.Length == 0)
                return;

            string before = UnlockedSignature();
            if (unlocked)
                devOverrides.Add(key);
            else
                devOverrides.Remove(key);
            RaiseIfChanged(before);
        }

        public static bool HasDevOverride(string featureKey)
        {
            return devOverrides.Contains(Normalize(featureKey));
        }

        /// <summary>Test seam: fixed rules and a fixed current profile. Call <see cref="ResetForTests"/> after.</summary>
        public static void ConfigureForTests(FeatureUnlockConfigSO.Rule[] testRules, Func<string> testCurrentProfileId)
        {
            ResetForTests();
            rules = testRules ?? Array.Empty<FeatureUnlockConfigSO.Rule>();
            currentProfileId = testCurrentProfileId ?? (() => "");
        }

        public static void ResetForTests()
        {
            flags.Clear();
            ownedItems.Clear();
            completedQuests.Clear();
            devOverrides.Clear();
            reportedProfileId = "";
            rules = null;
            currentProfileId = DefaultCurrentProfileId;
            Changed = null;
        }

        private static void AdoptProfile(string profileId)
        {
            string id = Normalize(profileId);
            if (id.Length == 0)
                id = Normalize(currentProfileId());
            if (string.Equals(id, reportedProfileId, StringComparison.Ordinal))
                return;

            // A different profile: nothing it reported carries over.
            flags.Clear();
            ownedItems.Clear();
            completedQuests.Clear();
            reportedProfileId = id;
        }

        private static bool ReportsMatchCurrentProfile()
        {
            string current = Normalize(currentProfileId());
            return current.Length == 0 || reportedProfileId.Length == 0 ||
                   string.Equals(current, reportedProfileId, StringComparison.Ordinal);
        }

        private static bool IsRuleFlag(string flag)
        {
            return Rules().Any(rule => string.Equals(Normalize(rule.flagKey), flag, StringComparison.Ordinal));
        }

        private static bool IsRuleQuest(string quest)
        {
            return Rules().Any(rule => string.Equals(Normalize(rule.completedQuestId), quest, StringComparison.Ordinal));
        }

        private static IEnumerable<FeatureUnlockConfigSO.Rule> Rules()
        {
            if (rules == null)
            {
                FeatureUnlockConfigSO config = Resources.Load<FeatureUnlockConfigSO>(ConfigResourcePath);
                rules = config != null ? config.Rules.ToArray() : FeatureUnlockConfigSO.DefaultRules();
            }

            return rules;
        }

        private static string UnlockedSignature()
        {
            var unlocked = new List<string>();
            foreach (string key in Rules().Select(rule => Normalize(rule.featureKey)).Concat(devOverrides).Distinct())
            {
                if (key.Length > 0 && IsUnlocked(key))
                    unlocked.Add(key);
            }

            unlocked.Sort(StringComparer.Ordinal);
            return string.Join("|", unlocked);
        }

        private static void RaiseIfChanged(string before)
        {
            if (!string.Equals(before, UnlockedSignature(), StringComparison.Ordinal))
                Changed?.Invoke();
        }

        private static string DefaultCurrentProfileId()
        {
            GameSessionContext session = GameSessionContext.Instance;
            return session != null ? session.PlayerProfileId : "";
        }

        private static string Normalize(string value)
        {
            return string.IsNullOrWhiteSpace(value) ? "" : value.Trim();
        }
    }
}
