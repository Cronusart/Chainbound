using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using UnityEngine;

namespace Chainbound.Combat
{
    [Serializable] public class EquipmentEffect
    {
        public string id, name, category, description, unit;
        public int min, max, cap;
    }
    [Serializable] public class EquipmentFamily { public string id, name, source; public string[] species; }
    [Serializable] public class EquipmentPool { public string id; public string[] effects; }
    [Serializable] public class EquipmentGrade { public string id; public int chance_bps; }
    [Serializable] public class EquipmentCatalog
    {
        public EquipmentEffect[] effects;
        public EquipmentFamily[] families;
        public EquipmentPool[] pools;
        public EquipmentGrade[] grades;
    }
    [Serializable] public class EquipmentMaterial { public string affinity, grade; public int quantity; }
    [Serializable] public class EquipmentRecipe
    {
        public string definition_id, display_name, slot, rarity, primary_affinity, secondary_affinity, effect_a, effect_b;
        public EquipmentMaterial[] cost;
    }
    [Serializable] public class EquipmentModifier { public int modifier_slot, strength; public string effect_id; }
    [Serializable] public class EquipmentInstance
    {
        public string instance_id, definition_id, slot, effect_id, asset_address;
        public int strength;
        public bool equipped, eligible;
        public EquipmentModifier[] modifiers;
        public EquipmentModifier Modifier(int slotIndex) => modifiers?.FirstOrDefault(m => m != null && m.modifier_slot == slotIndex);
    }
    [Serializable] public class EquipmentState
    {
        public bool success, workbench_unlocked, core_enabled;
        public string player_profile_id, error, body_locked_until, pinned_recipe_id;
        public int daily_capacity, daily_earned, picks;
        public long ram_balance, ram_balance_version;
        public EquipmentRecipe[] recipes;
        public EquipmentMaterial[] materials;
        public EquipmentInstance[] items;
        public EquipmentModifier[] active_effects;
        public EquipmentCommand[] pending_edits;
        public int Owned(string affinity, string grade) => materials?.FirstOrDefault(m => m.affinity == affinity && m.grade == grade)?.quantity ?? 0;
        public EquipmentInstance Equipped(string slot) => items?.FirstOrDefault(item => item.equipped && item.slot == slot);
        public EquipmentRecipe Recipe(string definition) => recipes?.FirstOrDefault(recipe => recipe.definition_id == definition);
    }
    [Serializable] public class EquipmentDropReceipt
    {
        public EquipmentMaterial[] materials;
        public int picks, eligible_defeats;

        public string Describe()
        {
            var rewards = (materials ?? Array.Empty<EquipmentMaterial>())
                .Where(m => m != null && m.quantity > 0)
                .GroupBy(m => new { m.affinity, m.grade })
                .Select(group =>
                {
                    string name = EquipmentWorkbench.Catalog?.families?.FirstOrDefault(f => f.id == group.Key.affinity)?.name ?? group.Key.affinity;
                    return $"{group.Sum(m => m.quantity)}× {group.Key.grade} {name}";
                }).ToList();
            if (picks > 0) rewards.Add(picks + "× Unstitching Pick");
            return rewards.Count > 0 ? "\nFound " + string.Join(", ", rewards) + "." : "";
        }
    }
    [Serializable] public class EquipmentDropReply { public bool success, settled; public string player_profile_id; public EquipmentDropReceipt receipt; }
    [Serializable] public class EquipmentCommand
    {
        public string action, request_id, definition_id, instance_id, slot, pool, player_profile_id, battle_id, wallet;
        public int modifier_slot;
        public bool confirm_lock;
        /// <summary>discard_material only: the material family, its grade and how many to drop.</summary>
        public string affinity, grade;
        public int quantity;
    }

    /// <summary>A workbench command the server refused or could not run. <see cref="Code"/> is the server's error code
    /// (for example item_equipped), empty when the failure was local or the connection dropped.</summary>
    public sealed class EquipmentCommandException : InvalidOperationException
    {
        public string Code { get; }

        public EquipmentCommandException(string code, string message) : base(message)
        {
            Code = code ?? "";
        }
    }

    public static class EquipmentWorkbench
    {
        private static string identity, profile, wallet, keyCache;
        private static int generation;
        private static string head = "", body = "";
        private static EquipmentState snapshot;
        private static EquipmentCatalog catalog;
        private static readonly Dictionary<string, int> totals = new Dictionary<string, int>();
        private static readonly SemaphoreSlim serial = new SemaphoreSlim(1, 1);
        public static event Action Changed;
        private static string CurrentKey
        {
            get
            {
                var context = GameSessionContext.Instance;
                if (context == null || context.IsOfflineSession || string.IsNullOrWhiteSpace(context.PlayerProfileId)) return "";
                if (profile != context.PlayerProfileId || wallet != context.WalletAddress)
                {
                    profile = context.PlayerProfileId;
                    wallet = context.WalletAddress;
                    keyCache = profile + "/" + wallet;
                }
                return keyCache;
            }
        }
        public static EquipmentState Current => identity == CurrentKey ? snapshot : null;
        public static string HeadDefinitionId => Current != null ? head : "";
        public static string BodyDefinitionId => Current != null ? body : "";
        public static string DisplayEffect(string effectId, int strength)
        {
            EquipmentEffect effect = FindEffect(effectId);
            return $"{effect?.name ?? effectId?.Replace('_', ' ')} +{strength}{effect?.unit}";
        }
        public static EquipmentEffect FindEffect(string id) => Catalog?.effects?.FirstOrDefault(effect => effect.id == id);
        public static EquipmentCatalog Catalog
        {
            get
            {
                if (catalog == null)
                {
                    var asset = Resources.Load<TextAsset>("Equipment/Catalog");
                    if (asset != null) catalog = JsonUtility.FromJson<EquipmentCatalog>(asset.text);
                }
                return catalog;
            }
        }
        public static int Bonus(string effect) => Current != null && totals.TryGetValue(effect, out int value) ? value : 0;
        private static string PendingKey(string profileId) => "workbench.pending.v1/" + profileId;
        public static EquipmentCommand Pending
        {
            get
            {
                if (string.IsNullOrEmpty(CurrentKey)) return null;
                var value = PlayerPrefs.GetString(PendingKey(profile), "");
                return value.Length == 0 ? null : JsonUtility.FromJson<EquipmentCommand>(value);
            }
        }

        public static async void SessionStarted()
        {
            if (identity != CurrentKey)
            {
                generation++;
                identity = CurrentKey;
                snapshot = null;
                totals.Clear();
                Changed?.Invoke();
            }
            if (string.IsNullOrEmpty(identity)) return;
            try { await RefreshAsync(); }
            catch (Exception) { /* The workbench offers an explicit retry when opened. */ }
        }
        public static async Task<EquipmentDropReceipt> ReadDropsAsync(string battleId)
        {
            var key = CurrentKey;
            int epoch = generation;
            if (string.IsNullOrEmpty(key)) return null;
            var config = Resources.Load<SupabaseConfigSO>("SupabaseConfig");
            if (config == null) return null;
            var read = new EquipmentCommand { action = "battle_drops", battle_id = battleId, player_profile_id = profile };
            for (int i = 0; i < 2; i++)
            {
                RequireIdentity(key, epoch);
                var response = await SupabaseClient.PostJsonAsync(config, "profile_equipment", JsonUtility.ToJson(read));
                RequireIdentity(key, epoch);
                if (!response.IsSuccess) return null;
                var reply = JsonUtility.FromJson<EquipmentDropReply>(response.body);
                if (reply == null || !reply.success || reply.player_profile_id != read.player_profile_id) return null;
                if (reply.settled)
                {
                    SessionStarted();
                    return reply.receipt;
                }
                if (i == 0) await Task.Delay(1500);
            }
            return null;
        }

        public static Task RefreshAsync() => SendAsync(new EquipmentCommand { action = "state" });
        public static async Task SendAsync(EquipmentCommand command)
        {
            string key = CurrentKey;
            int epoch = generation;
            if (string.IsNullOrEmpty(key)) throw new InvalidOperationException("Connect to your player profile to use the workbench.");
            await serial.WaitAsync();
            try
            {
                RequireIdentity(key, epoch);
                if (!string.IsNullOrEmpty(command.player_profile_id) && command.player_profile_id != GameSessionContext.Instance.PlayerProfileId)
                    throw new InvalidOperationException("Reopen the workbench for your current player profile.");
                command.player_profile_id = GameSessionContext.Instance.PlayerProfileId;
                var config = Resources.Load<SupabaseConfigSO>("SupabaseConfig");
                if (config == null) throw new InvalidOperationException("Workbench connection is unavailable.");
                bool mutates = command.action != "state";
                bool chain = command.action == "modify" || command.action == "clear";
                if (mutates && string.IsNullOrEmpty(command.request_id)) command.request_id = Guid.NewGuid().ToString();
                if (mutates && !chain)
                {
                    var pending = Pending;
                    if (pending != null && command.request_id != pending.request_id)
                        throw new InvalidOperationException("Resume the pending workbench action first.");
                    PlayerPrefs.SetString(PendingKey(command.player_profile_id), JsonUtility.ToJson(command));
                    PlayerPrefs.Save();
                }

                if (chain)
                {
                    await EquipmentChainCraft.ExecuteAsync(config, command);
                    RequireIdentity(key, epoch);
                }
                var read = chain ? new EquipmentCommand { action = "state", player_profile_id = command.player_profile_id } : command;
                var response = await SupabaseClient.PostJsonAsync(config, "profile_equipment", JsonUtility.ToJson(read));
                RequireIdentity(key, epoch);
                var next = !string.IsNullOrWhiteSpace(response.body) && response.body.TrimStart().StartsWith("{")
                    ? JsonUtility.FromJson<EquipmentState>(response.body) : null;
                if (!response.IsSuccess || next == null || !next.success)
                {
                    // A 4xx refusal applied nothing, so the command must not stay pending (a 400 or 404 would
                    // otherwise block every later command). No answer, 408, 429 and 5xx keep it for the retry.
                    if (mutates && !chain && response.statusCode >= 400 && InventoryMutationJournal.IsSettled(response.statusCode))
                        ForgetPending(command.player_profile_id);
                    throw new EquipmentCommandException(next?.error, string.IsNullOrWhiteSpace(next?.error)
                        ? "Workbench unavailable. Check the connection and retry." : next.error.Replace('_', ' '));
                }
                if (next.player_profile_id != command.player_profile_id || next.items == null || next.recipes == null || next.active_effects == null)
                    throw new InvalidOperationException("Incomplete workbench response. Refresh to resume.");
                if (mutates && !chain) ForgetPending(command.player_profile_id);
                identity = key;
                snapshot = next;
                PlayerRamBalanceStore.TryApplyAuthoritative(next.player_profile_id, next.ram_balance, next.ram_balance_version);
                head = next.Equipped("head")?.definition_id ?? "";
                body = next.Equipped("body")?.definition_id ?? "";
                totals.Clear();
                foreach (var effect in next.active_effects) totals[effect.effect_id] = effect.strength;
                Changed?.Invoke();
            }
            finally { serial.Release(); }
        }

        private static void RequireIdentity(string key, int epoch)
        {
            if (key != CurrentKey || epoch != generation) throw new InvalidOperationException("Player profile changed. Reopen the workbench.");
        }
        private static void ForgetPending(string key)
        {
            PlayerPrefs.DeleteKey(PendingKey(key));
            PlayerPrefs.Save();
        }
    }
}
