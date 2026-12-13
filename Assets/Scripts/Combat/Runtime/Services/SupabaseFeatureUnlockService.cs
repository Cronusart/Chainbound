using System.Threading.Tasks;
using UnityEngine;

namespace Chainbound.Combat
{
    /// <summary>
    /// Adapter from the Player Menu's <see cref="IFeatureUnlockService"/> to <see cref="FeatureUnlockRuntime"/>, which owns
    /// unlock state per profile. Refreshing fetches the server progression flags and reports them to the runtime.
    /// </summary>
    public class SupabaseFeatureUnlockService : MonoBehaviour, IFeatureUnlockService
    {
        private const string HandbookFlag = "handbook_unlocked";

        [SerializeField] private SupabasePlayerStatsProvider statsProvider;
        [SerializeField] private SupabaseConfigSO supabaseConfig;
        [Tooltip("Editor/testing only: treat the Big Brain Book as unlocked.")]
        [SerializeField] private bool inspectorHandbookOverride = false;
        [SerializeField] private bool enableDebugLogs = true;

        public bool IsHandbookUnlocked =>
            inspectorHandbookOverride || FeatureUnlockRuntime.IsUnlocked(FeatureUnlockRuntime.Handbook);

        private void Awake()
        {
            if (statsProvider == null)
                statsProvider = GetComponent<SupabasePlayerStatsProvider>();
            if (statsProvider != null && supabaseConfig != null)
                statsProvider.Configure(supabaseConfig);
        }

        public async Task<bool> RefreshHandbookUnlockedAsync(string playerProfileId, string walletAddress)
        {
            if (inspectorHandbookOverride)
                return true;

            SupabasePlayerStatsProvider provider = ResolveStatsProvider();
            if (provider == null)
                return IsHandbookUnlocked;

            // FetchStatsAsync reports the progression flags to FeatureUnlockRuntime.
            await provider.FetchStatsAsync(playerProfileId, walletAddress);

            if (enableDebugLogs)
                Debug.Log($"[SupabaseFeatureUnlockService] handbookUnlocked={IsHandbookUnlocked}", this);

            return IsHandbookUnlocked;
        }

        public void SetHandbookUnlockedLocal(bool unlocked)
        {
            GameSessionContext session = GameSessionContext.Instance;
            FeatureUnlockRuntime.ReportFlag(session != null ? session.PlayerProfileId : "", HandbookFlag, unlocked);
        }

        private SupabasePlayerStatsProvider ResolveStatsProvider()
        {
            if (statsProvider != null)
                return statsProvider;

            statsProvider = GetComponent<SupabasePlayerStatsProvider>();
            if (statsProvider == null)
                statsProvider = FindObjectOfType<SupabasePlayerStatsProvider>(true);

            if (statsProvider != null && supabaseConfig != null)
                statsProvider.Configure(supabaseConfig);

            return statsProvider;
        }
    }
}
