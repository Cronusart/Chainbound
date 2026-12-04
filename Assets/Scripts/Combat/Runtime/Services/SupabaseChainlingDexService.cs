using System;
using System.Collections.Generic;
using System.Threading.Tasks;
using UnityEngine;

namespace Chainbound.Combat
{
    /// <summary>
    /// The species register from the server (edge function profile_get_dex), merged with this device's records for the
    /// same profile. A successful fetch is copied into <see cref="ChainlingDexRecords"/>, so a capture's NEW ENTRY knows
    /// what other devices filed. A failed or signed-out fetch still answers, with the local records only.
    /// </summary>
    public sealed class SupabaseChainlingDexService : MonoBehaviour, IChainlingDexService
    {
        public const string FunctionName = "profile_get_dex";

        [SerializeField] private SupabaseConfigSO supabaseConfig;

        /// <summary>The last snapshot answered (server and local merged), or null before the first fetch.</summary>
        public ChainlingDexSnapshot CachedSnapshot { get; private set; }

        public string LastError { get; private set; } = "";

        public void Configure(SupabaseConfigSO config)
        {
            supabaseConfig = config;
        }

        public async Task<ChainlingDexSnapshot> FetchDexAsync(string playerProfileId, string walletAddress)
        {
            LastError = "";
            GameSessionContext session = GameSessionContext.Instance;
            string profileId = !string.IsNullOrWhiteSpace(playerProfileId)
                ? playerProfileId.Trim()
                : session != null ? session.PlayerProfileId : "";
            string wallet = !string.IsNullOrWhiteSpace(walletAddress)
                ? walletAddress.Trim()
                : session != null ? session.WalletAddress : "";

            // Unconfigured (created on demand by a screen): the active build profile's config, else the Resources default.
            if (supabaseConfig == null)
                supabaseConfig = PlatformContext.ResolveSupabaseConfig(Resources.Load<SupabaseConfigSO>("SupabaseConfig"));

            ChainlingDexSnapshot server = null;
            bool asked = false;
            if (supabaseConfig == null)
                LastError = "No Supabase config.";
            else if (string.IsNullOrWhiteSpace(profileId) && string.IsNullOrWhiteSpace(wallet))
                LastError = "No profile signed in.";
            else
            {
                asked = true;
                try
                {
                    string json = JsonUtility.ToJson(new DexRequest { player_profile_id = profileId, wallet_address = wallet });
                    SupabaseClient.Response response = await SupabaseClient.PostJsonAsync(supabaseConfig, FunctionName, json);
                    if (response.IsSuccess)
                        server = Parse(response.body);
                    if (server == null)
                        LastError = $"{FunctionName} returned {response.statusCode}.";
                }
                catch (Exception exception)
                {
                    LastError = exception.Message;
                }
            }

            if (server != null)
                ChainlingDexRecords.Absorb(server);
            else if (asked)
                Debug.LogWarning("[SupabaseChainlingDexService] " + LastError, this);

            ChainlingDexSnapshot snapshot = server ?? new ChainlingDexSnapshot();
            ChainlingDexRecords.UnionInto(snapshot);
            CachedSnapshot = snapshot;
            return snapshot;
        }

        /// <summary>profile_get_dex's answer as a snapshot, or null when the answer isn't a register.</summary>
        public static ChainlingDexSnapshot Parse(string json)
        {
            if (string.IsNullOrWhiteSpace(json))
                return null;

            DexResponse payload;
            try
            {
                payload = JsonUtility.FromJson<DexResponse>(json);
            }
            catch (ArgumentException)
            {
                return null;
            }

            if (payload == null || !payload.success)
                return null;

            var snapshot = new ChainlingDexSnapshot { fromServer = true };
            if (payload.entries == null)
                return snapshot;

            foreach (DexEntryPayload row in payload.entries)
            {
                string id = row != null && row.species_id != null ? row.species_id.Trim() : "";
                if (id.Length == 0 || Contains(snapshot.seenSpeciesIds, id))
                    continue;

                string caughtAt = row.caught_at != null ? row.caught_at.Trim() : "";
                snapshot.entries.Add(new ChainlingDexEntryRecord
                {
                    speciesId = id,
                    seenAt = row.seen_at != null ? row.seen_at.Trim() : "",
                    caughtAt = caughtAt,
                });
                snapshot.seenSpeciesIds.Add(id);
                if (caughtAt.Length > 0)
                    snapshot.caughtSpeciesIds.Add(id);
            }

            return snapshot;
        }

        static bool Contains(List<string> ids, string id)
        {
            foreach (string existing in ids)
            {
                if (string.Equals(existing, id, StringComparison.OrdinalIgnoreCase))
                    return true;
            }

            return false;
        }

        [Serializable]
        private class DexRequest
        {
            public string player_profile_id;
            public string wallet_address;
        }

        [Serializable]
        private class DexResponse
        {
            public bool success;
            public DexEntryPayload[] entries;
        }

        [Serializable]
        private class DexEntryPayload
        {
            public string species_id;
            public string seen_at;
            public string caught_at;
        }
    }
}
