using System;
using System.Collections.Generic;
using UnityEngine;

namespace Chainbound.Combat
{
    /// <summary>
    /// This device's seen and filed species, kept per profile. It stands in until the server register
    /// (profile_get_dex) answers, and keeps the battles the server never hears about (offline, the local harness).
    /// A wild battle writes seen when it starts, so fleeing still counts; boss and PvP battles don't count. A successful
    /// capture files the species. <see cref="Absorb"/> copies a server snapshot in, so "already filed" checks (a
    /// capture's NEW ENTRY) know what other devices filed.
    /// Saved per profile in PlayerPrefs ("local" when no one is signed in). The old device-wide lists, shared by every
    /// account, are no longer read. Tests wrap work in <see cref="Isolate"/> so saved lists are left alone.
    /// </summary>
    public static class ChainlingDexRecords
    {
        public const string NoProfileKey = "local";
        public const string SeenKeyPrefix = "SignalJam.ChainlingDex.Seen.";
        public const string CaughtKeyPrefix = "SignalJam.ChainlingDex.Caught.";
        public const string ViewedSeenKeyPrefix = "SignalJam.ChainlingDex.ViewedSeen.";
        public const string ViewedFiledKeyPrefix = "SignalJam.ChainlingDex.ViewedFiled.";

        sealed class Lists
        {
            public readonly HashSet<string> Seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            public readonly HashSet<string> Caught = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            public readonly HashSet<string> ViewedSeen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            public readonly HashSet<string> ViewedFiled = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        }

        static Dictionary<string, Lists> byProfile = new Dictionary<string, Lists>(StringComparer.Ordinal);
        static int isolationDepth;
        static string pinnedProfile;

        /// <summary>Until disposed, nothing is read from or written to PlayerPrefs and every profile starts empty.</summary>
        public static IDisposable Isolate()
        {
            Dictionary<string, Lists> previous = byProfile;
            byProfile = new Dictionary<string, Lists>(StringComparer.Ordinal);
            isolationDepth++;
            return new Scope(() =>
            {
                byProfile = previous;
                isolationDepth = Mathf.Max(0, isolationDepth - 1);
            });
        }

        /// <summary>Until disposed, records go to this profile whatever the session says (tests and tools).</summary>
        public static IDisposable UseProfile(string profileId)
        {
            string previous = pinnedProfile;
            pinnedProfile = profileId ?? "";
            return new Scope(() => pinnedProfile = previous);
        }

        /// <summary>The profile records go to: the signed-in profile, or "local" when there is none.</summary>
        public static string CurrentProfileKey
        {
            get
            {
                string id = pinnedProfile;
                if (id == null)
                {
                    GameSessionContext session = GameSessionContext.Instance;
                    id = session != null ? session.PlayerProfileId : "";
                }

                return string.IsNullOrWhiteSpace(id) ? NoProfileKey : id.Trim();
            }
        }

        /// <summary>
        /// A wild battle starting: every enemy species is seen. PvP and boss battles are skipped. Returns the species
        /// this profile had never seen before, each once and in encounter order, for the battle's NEW SIGHTING page.
        /// </summary>
        public static List<string> RecordWildEncounter(EncounterSnapshot encounter, bool playerVersusPlayer)
        {
            var firstSightings = new List<string>();
            if (playerVersusPlayer || encounter == null || encounter.chainlings == null ||
                encounter.difficulty == EncounterDifficulty.Boss)
                return firstSightings;

            for (int i = 0; i < encounter.chainlings.Count; i++)
            {
                ChainlingSnapshot chainling = encounter.chainlings[i];
                if (chainling != null && RecordSeenFirstTime(chainling.speciesId))
                    firstSightings.Add(chainling.speciesId.Trim());
            }

            return firstSightings;
        }

        public static void RecordSeen(string speciesId)
        {
            RecordSeenFirstTime(speciesId);
        }

        static bool RecordSeenFirstTime(string speciesId)
        {
            string key = CurrentProfileKey;
            Lists lists = ListsFor(key);
            if (!TryAdd(lists.Seen, speciesId))
                return false;
            Save(SeenKeyPrefix + key, lists.Seen);
            return true;
        }

        /// <summary>A successful capture: the species is filed (and seen).</summary>
        public static void RecordCaught(string speciesId)
        {
            string key = CurrentProfileKey;
            Lists lists = ListsFor(key);
            if (TryAdd(lists.Seen, speciesId))
                Save(SeenKeyPrefix + key, lists.Seen);
            if (TryAdd(lists.Caught, speciesId))
                Save(CaughtKeyPrefix + key, lists.Caught);
        }

        public static bool HasSeen(string speciesId)
        {
            return !string.IsNullOrWhiteSpace(speciesId) && ListsFor(CurrentProfileKey).Seen.Contains(speciesId.Trim());
        }

        public static bool HasCaught(string speciesId)
        {
            return !string.IsNullOrWhiteSpace(speciesId) && ListsFor(CurrentProfileKey).Caught.Contains(speciesId.Trim());
        }

        /// <summary>Adds this profile's local records to a snapshot (a filed species is also seen).</summary>
        public static void UnionInto(ChainlingDexSnapshot snapshot)
        {
            if (snapshot == null)
                return;

            Lists lists = ListsFor(CurrentProfileKey);
            if (snapshot.seenSpeciesIds == null)
                snapshot.seenSpeciesIds = new List<string>();
            if (snapshot.caughtSpeciesIds == null)
                snapshot.caughtSpeciesIds = new List<string>();

            AddMissing(snapshot.seenSpeciesIds, lists.Seen);
            AddMissing(snapshot.seenSpeciesIds, lists.Caught);
            AddMissing(snapshot.caughtSpeciesIds, lists.Caught);
        }

        /// <summary>Copies what a server snapshot knows into this profile's records (nothing is ever removed).</summary>
        public static void Absorb(ChainlingDexSnapshot snapshot)
        {
            if (snapshot == null)
                return;

            string key = CurrentProfileKey;
            Lists lists = ListsFor(key);
            bool seenChanged = false;
            bool caughtChanged = false;
            if (snapshot.seenSpeciesIds != null)
            {
                foreach (string id in snapshot.seenSpeciesIds)
                    seenChanged |= TryAdd(lists.Seen, id);
            }

            if (snapshot.caughtSpeciesIds != null)
            {
                foreach (string id in snapshot.caughtSpeciesIds)
                {
                    seenChanged |= TryAdd(lists.Seen, id);
                    caughtChanged |= TryAdd(lists.Caught, id);
                }
            }

            if (seenChanged)
                Save(SeenKeyPrefix + key, lists.Seen);
            if (caughtChanged)
                Save(CaughtKeyPrefix + key, lists.Caught);
        }

        /// <summary>
        /// The player opened this species' register entry: the NEW circle goes. Opening a filed entry also uses up its
        /// one-time FILED slam.
        /// </summary>
        public static void MarkViewed(string speciesId, bool filed)
        {
            string key = CurrentProfileKey;
            Lists lists = ListsFor(key);
            if (TryAdd(lists.ViewedSeen, speciesId))
                Save(ViewedSeenKeyPrefix + key, lists.ViewedSeen);
            if (filed && TryAdd(lists.ViewedFiled, speciesId))
                Save(ViewedFiledKeyPrefix + key, lists.ViewedFiled);
        }

        /// <summary>Whether the player has opened this entry since it was seen (filed: false) or filed (filed: true).</summary>
        public static bool IsViewed(string speciesId, bool filed)
        {
            if (string.IsNullOrWhiteSpace(speciesId))
                return false;
            Lists lists = ListsFor(CurrentProfileKey);
            return (filed ? lists.ViewedFiled : lists.ViewedSeen).Contains(speciesId.Trim());
        }

        static Lists ListsFor(string profileKey)
        {
            if (byProfile.TryGetValue(profileKey, out Lists lists))
                return lists;

            lists = new Lists();
            if (isolationDepth == 0)
            {
                Read(SeenKeyPrefix + profileKey, lists.Seen);
                Read(CaughtKeyPrefix + profileKey, lists.Caught);
                Read(ViewedSeenKeyPrefix + profileKey, lists.ViewedSeen);
                Read(ViewedFiledKeyPrefix + profileKey, lists.ViewedFiled);
            }

            byProfile[profileKey] = lists;
            return lists;
        }

        static bool TryAdd(HashSet<string> set, string speciesId)
        {
            return !string.IsNullOrWhiteSpace(speciesId) && set.Add(speciesId.Trim());
        }

        static void Read(string key, HashSet<string> into)
        {
            string raw = PlayerPrefs.GetString(key, "");
            if (string.IsNullOrWhiteSpace(raw))
                return;

            foreach (string part in raw.Split(','))
            {
                if (!string.IsNullOrWhiteSpace(part))
                    into.Add(part.Trim());
            }
        }

        static void Save(string key, HashSet<string> set)
        {
            if (isolationDepth > 0)
                return;

            PlayerPrefs.SetString(key, string.Join(",", set));
            PlayerPrefs.Save();
        }

        static void AddMissing(List<string> destination, HashSet<string> source)
        {
            foreach (string id in source)
            {
                if (string.IsNullOrWhiteSpace(id))
                    continue;

                bool found = false;
                for (int i = 0; i < destination.Count; i++)
                {
                    if (string.Equals(destination[i], id, StringComparison.OrdinalIgnoreCase))
                    {
                        found = true;
                        break;
                    }
                }

                if (!found)
                    destination.Add(id);
            }
        }

        sealed class Scope : IDisposable
        {
            readonly Action restore;
            bool disposed;

            public Scope(Action restore)
            {
                this.restore = restore;
            }

            public void Dispose()
            {
                if (disposed)
                    return;
                disposed = true;
                restore?.Invoke();
            }
        }
    }
}
