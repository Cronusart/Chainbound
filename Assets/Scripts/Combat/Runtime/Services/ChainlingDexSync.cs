using UnityEngine;

namespace Chainbound.Combat
{
    /// <summary>
    /// Copies the server species register into this profile's records once per session (when the profile signs in, or
    /// at the first wild battle if it was missed), so a battle's NEW SIGHTING and a capture's NEW ENTRY know what was
    /// seen and filed on other devices, or before the register existed. Best effort: a failed fetch leaves the local
    /// records as they are and is tried again at the next battle.
    /// </summary>
    public static class ChainlingDexSync
    {
        static string syncedProfile;
        static bool fetching;

        /// <summary>A profile signed in: sync its register now.</summary>
        public static void SessionStarted()
        {
            syncedProfile = null;
            RefreshIfStale();
        }

        /// <summary>Syncs the signed-in profile's register unless this session already has (Play Mode only).</summary>
        public static void RefreshIfStale()
        {
            if (!Application.isPlaying || fetching)
                return;

            GameSessionContext session = GameSessionContext.Instance;
            if (session == null || session.IsOfflineSession)
                return;
            string profile = ChainlingDexRecords.CurrentProfileKey;
            if (profile == ChainlingDexRecords.NoProfileKey || profile == syncedProfile)
                return;

            fetching = true;
            syncedProfile = profile;
            // Hidden but not DontSave: leaving Play Mode mid-fetch still cleans it up with the rest of the session.
            var host = new GameObject("ChainlingDexSync") { hideFlags = HideFlags.HideInHierarchy };
            Object.DontDestroyOnLoad(host);
            Fetch(host.AddComponent<SupabaseChainlingDexService>(), host, profile);
        }

        static async void Fetch(SupabaseChainlingDexService service, GameObject host, string profile)
        {
            try
            {
                ChainlingDexSnapshot snapshot = await service.FetchDexAsync(profile, "");
                if (snapshot == null || !snapshot.fromServer)
                    syncedProfile = null;
            }
            catch (System.Exception exception)
            {
                syncedProfile = null;
                Debug.LogWarning("[ChainlingDexSync] " + exception.Message);
            }
            finally
            {
                fetching = false;
                if (host != null && Application.isPlaying)
                    Object.Destroy(host);
            }
        }
    }
}
