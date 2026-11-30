using System;
using System.Globalization;
using System.Threading.Tasks;
using UnityEngine;

namespace Chainbound.Combat
{
    public sealed class DailyLoginRewardService : MonoBehaviour
    {
        [Serializable]
        public sealed class Gift
        {
            public bool ok, enabled, unlocked, can_claim, already_claimed;
            public int ram_amount, item_quantity, current_streak;
            public long ram_balance, ram_balance_version;
            public string item_id, server_now, next_claim_at, error;
        }

        [Serializable]
        private sealed class Request { public string player_profile_id; }

        private static DailyLoginRewardService instance;
        private string profile;
        private int revision;
        private bool reconcileClaim;
        private double resetTime = double.PositiveInfinity;
        private double retryTime = double.PositiveInfinity;
        private SupabaseConfigSO config;
        public Gift Status { get; private set; }
        public bool Busy { get; private set; }
        public bool CanClaim => profile == CurrentProfile && Status != null && Status.enabled && Status.unlocked && Status.can_claim;
        public double SecondsUntilReset => Math.Max(0, resetTime - Time.realtimeSinceStartupAsDouble);
        public event Action OnStatusChanged;
        public event Action<Gift> OnClaimSucceeded;
        public event Action<string> OnClaimRejected;

        private static string CurrentProfile => GameSessionContext.Instance?.PlayerProfileId ?? "";

        public static DailyLoginRewardService EnsureInstance()
        {
            if (instance != null) return instance;
            var host = new GameObject("DailyLoginRewardService");
            DontDestroyOnLoad(host);
            instance = host.AddComponent<DailyLoginRewardService>();
            return instance;
        }

        private bool SyncProfile()
        {
            if (profile == CurrentProfile) return false;
            profile = CurrentProfile;
            reconcileClaim = false;
            revision++;
            Busy = false;
            SetStatus(null);
            return true;
        }

        private void Update()
        {
            bool changed = SyncProfile();
            double now = Time.realtimeSinceStartupAsDouble;
            if (changed || now >= resetTime || now >= retryTime) _ = RefreshAsync();
        }

        private void OnApplicationPause(bool paused)
        {
            if (!paused) _ = RefreshAsync();
        }

        public async Task RefreshAsync()
        {
            SyncProfile();
            if (Busy || string.IsNullOrEmpty(profile)) return;
            int request = ++revision;
            resetTime = retryTime = double.PositiveInfinity;
            var reply = await Post("profile_get_daily_login_status");
            if (this == null || request != revision || profile != CurrentProfile) return;
            if (reply.ok && reconcileClaim)
            {
                ApplyBalances(reply);
                reconcileClaim = false;
            }
            SetStatus(reply.ok ? reply : null);
            if (!reply.ok) retryTime = Time.realtimeSinceStartupAsDouble + 30;
        }

        public async Task<Gift> ClaimAsync()
        {
            SyncProfile();
            if (Busy || !CanClaim) return null;
            int request = ++revision;
            Busy = true;
            OnStatusChanged?.Invoke();
            var reply = await Post("profile_claim_daily_login");
            if (this == null || request != revision || profile != CurrentProfile) return null;
            Busy = false;
            if (!reply.ok)
            {
                if (reply.error != "stack_full")
                {
                    reconcileClaim = true;
                    SetStatus(null);
                }
                else OnStatusChanged?.Invoke();
                OnClaimRejected?.Invoke(reply.error);
                if (reply.error != "stack_full") _ = RefreshAsync();
                return reply;
            }
            ApplyBalances(reply);
            SetStatus(reply);
            if (!reply.already_claimed) OnClaimSucceeded?.Invoke(reply);
            return reply;
        }

        private void ApplyBalances(Gift reply)
        {
            PlayerRamBalanceStore.TryApplyAuthoritative(profile, reply.ram_balance, reply.ram_balance_version);
            PlayerProfileReadStore.ResolveOrCreate().MarkInventoryStale(profile, GameSessionContext.Instance?.WalletAddress);
            foreach (var bag in FindObjectsByType<CoreBagItemInventoryService>(FindObjectsInactive.Include, FindObjectsSortMode.None))
                bag.ClearItemInventoryCache();
        }

        private void SetStatus(Gift gift)
        {
            Status = gift;
            resetTime = retryTime = double.PositiveInfinity;
            if (gift != null && DateTimeOffset.TryParse(gift.next_claim_at, CultureInfo.InvariantCulture, DateTimeStyles.None, out var reset)
                && DateTimeOffset.TryParse(gift.server_now, CultureInfo.InvariantCulture, DateTimeStyles.None, out var server))
                resetTime = Time.realtimeSinceStartupAsDouble + Math.Max(0, (reset - server).TotalSeconds);
            OnStatusChanged?.Invoke();
        }

        private async Task<Gift> Post(string endpoint)
        {
            try
            {
                if (config == null) config = Resources.Load<SupabaseConfigSO>("SupabaseConfig");
                var response = await SupabaseClient.PostJsonAsync(config, endpoint,
                    JsonUtility.ToJson(new Request { player_profile_id = profile }));
                var gift = JsonUtility.FromJson<Gift>(response.body);
                if (gift != null && (response.IsSuccess || !gift.ok)) return gift;
            }
            catch (Exception ex) { Debug.LogWarning($"Daily gift request failed: {ex.Message}", this); }
            return new Gift { error = "unavailable" };
        }
    }
}
