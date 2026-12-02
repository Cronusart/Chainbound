using System;
using System.Globalization;
using UnityEngine;

namespace Chainbound.Combat
{
    /// <summary>Where <see cref="InventoryMutationJournal"/> keeps its pending keys.</summary>
    public interface IInventoryJournalStore
    {
        string Get(string key);
        void Set(string key, string value);
        void Delete(string key);
    }

    /// <summary>The game's journal store: PlayerPrefs, saved on every write so a crash keeps the pending key.</summary>
    public sealed class PlayerPrefsInventoryJournalStore : IInventoryJournalStore
    {
        public string Get(string key) => PlayerPrefs.GetString(key, "");

        public void Set(string key, string value)
        {
            PlayerPrefs.SetString(key, value);
            PlayerPrefs.Save();
        }

        public void Delete(string key)
        {
            PlayerPrefs.DeleteKey(key);
            PlayerPrefs.Save();
        }
    }

    /// <summary>
    /// Request keys for bag mutations: using an item and dropping a bag item or a move. Each key belongs to one
    /// profile and one intent (the fingerprint: what is used or dropped, and on whom). It is kept until the server
    /// answers, so a retry after a timeout or a crash resends the same key and the server replays the first result
    /// instead of applying it twice. Keys expire after <see cref="Lifetime"/> so a stale one never replays an old
    /// result. Workbench commands (materials, wearables) keep their own pending record in EquipmentWorkbench.
    /// </summary>
    public sealed class InventoryMutationJournal
    {
        public static readonly TimeSpan Lifetime = TimeSpan.FromHours(24);
        private const string Prefix = "inventory.journal.v1/";

        private static InventoryMutationJournal shared;

        private readonly IInventoryJournalStore store;
        private readonly Func<DateTime> utcNow;

        public InventoryMutationJournal(IInventoryJournalStore store, Func<DateTime> utcNow = null)
        {
            this.store = store ?? throw new ArgumentNullException(nameof(store));
            this.utcNow = utcNow ?? (() => DateTime.UtcNow);
        }

        /// <summary>The game-wide journal, backed by PlayerPrefs.</summary>
        public static InventoryMutationJournal Shared =>
            shared ??= new InventoryMutationJournal(new PlayerPrefsInventoryJournalStore());

        public static string UseFingerprint(string itemId, string targetChainlingId) =>
            "use|" + Clean(itemId) + "|" + Clean(targetChainlingId);

        public static string DropBagItemFingerprint(string itemId, int quantity) =>
            "drop|bag_item|" + Clean(itemId) + "|" + quantity.ToString(CultureInfo.InvariantCulture);

        public static string DropMoveFingerprint(string moveItemId) => "drop|move|" + Clean(moveItemId).ToLowerInvariant();

        /// <summary>
        /// True when an HTTP status settles a request, so its key must not be sent again: the server applied, replayed
        /// or refused it. Status 0 (no response), 408, 429 and 5xx leave the outcome unknown, so the key is kept.
        /// </summary>
        public static bool IsSettled(int httpStatus) =>
            httpStatus >= 200 && httpStatus < 500 && httpStatus != 408 && httpStatus != 429;

        /// <summary>Returns the pending key for this intent, or creates, saves and returns a new one (a lowercase UUID).</summary>
        public string Begin(string profileId, string fingerprint)
        {
            if (TryGetPending(profileId, fingerprint, out string pending))
                return pending;

            string key = Guid.NewGuid().ToString("D");
            store.Set(StoreKey(profileId, fingerprint), key + "|" + utcNow().Ticks.ToString(CultureInfo.InvariantCulture));
            return key;
        }

        /// <summary>Finds an unexpired pending key for this intent. An expired or unreadable record is deleted.</summary>
        public bool TryGetPending(string profileId, string fingerprint, out string key)
        {
            key = "";
            string storeKey = StoreKey(profileId, fingerprint);
            string stored = store.Get(storeKey);
            if (string.IsNullOrEmpty(stored))
                return false;

            int bar = stored.IndexOf('|');
            bool readable = bar > 0 &&
                            long.TryParse(stored.Substring(bar + 1), NumberStyles.None, CultureInfo.InvariantCulture, out long ticks) &&
                            ticks <= DateTime.MaxValue.Ticks &&
                            utcNow() - new DateTime(ticks, DateTimeKind.Utc) <= Lifetime;
            if (!readable)
            {
                store.Delete(storeKey);
                return false;
            }

            key = stored.Substring(0, bar);
            return true;
        }

        /// <summary>Forgets the key once the server has answered: the next attempt is a new intent.</summary>
        public void Complete(string profileId, string fingerprint) => store.Delete(StoreKey(profileId, fingerprint));

        private static string StoreKey(string profileId, string fingerprint) => Prefix + Clean(profileId) + "/" + fingerprint;

        private static string Clean(string value) => (value ?? "").Trim();
    }
}
