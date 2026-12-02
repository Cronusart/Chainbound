using System;
using System.Collections.Generic;
using System.Threading.Tasks;
using UnityEngine;

namespace Chainbound.Combat
{
    /// <summary>
    /// Production item use adapter. Field / Favor items go through
    /// <c>profile_use_field_item</c>; Core collectibles use prepare/finalize consume.
    /// </summary>
    public class SupabasePlayerItemUseService : MonoBehaviour, IPlayerItemUseService
    {
        [SerializeField] private SupabaseConfigSO supabaseConfig;
        [SerializeField] private MonoBehaviour favorServiceBehaviour;
        [SerializeField] private MonoBehaviour coreConsumeServiceBehaviour;
        [SerializeField] private MonoBehaviour inventoryServiceBehaviour;
        [SerializeField] private SpeciesDatabaseSO speciesDatabase;
        [SerializeField] private bool enableDebugLogs = true;

        public void Configure(
            SupabaseConfigSO config,
            IFavorService favor = null,
            ICoreAssetConsumeService consume = null,
            IInventoryService inventory = null,
            SpeciesDatabaseSO speciesDb = null)
        {
            supabaseConfig = config;
            favorServiceBehaviour = favor as MonoBehaviour;
            coreConsumeServiceBehaviour = consume as MonoBehaviour;
            inventoryServiceBehaviour = inventory as MonoBehaviour;
            if (speciesDb != null)
                speciesDatabase = speciesDb;
        }

        public async Task<PlayerItemUseResult> UseItemAsync(
            string playerProfileId,
            string walletAddress,
            PlayerItemUseRequest request)
        {
            if (supabaseConfig == null)
                return PlayerItemUseResult.Failed("supabase_config_missing");
            if (request == null || string.IsNullOrWhiteSpace(request.itemId))
                return PlayerItemUseResult.Failed("item_id_required");

            if (!PlayerItemCatalogSeed.TryGet(request.itemId, out PlayerItemDefinition def) || def == null)
                return PlayerItemUseResult.Failed($"unknown_item:{request.itemId}");

            string profileId = FirstNonEmpty(
                playerProfileId,
                GameSessionContext.Instance != null ? GameSessionContext.Instance.PlayerProfileId : "");
            string wallet = FirstNonEmpty(
                walletAddress,
                GameSessionContext.Instance != null ? GameSessionContext.Instance.WalletAddress : "");

            if (def.ownershipKind == PlayerItemOwnershipKind.CoreCollectible)
                return await UseCoreCollectibleAsync(profileId, wallet, request, def);

            if (!IsServerBackedFieldOrFavor(def.effectFamily))
                return PlayerItemUseResult.Failed("item_use_not_supported_yet");

            if (FieldItemHealUtility.NeedsPartyTarget(def.effectFamily) &&
                string.IsNullOrWhiteSpace(request.targetChainlingId))
            {
                return PlayerItemUseResult.Failed("target_required");
            }

            // One key per intent (item + target), kept until the server answers: a retry after a timeout replays the
            // first use instead of spending a second unit.
            InventoryMutationJournal journal = InventoryMutationJournal.Shared;
            string fingerprint = InventoryMutationJournal.UseFingerprint(def.itemId, request.targetChainlingId);
            string requestKey = journal.Begin(profileId, fingerprint);

            try
            {
                string json = JsonUtility.ToJson(new FieldItemUseRequest
                {
                    player_profile_id = profileId,
                    wallet_address = wallet,
                    item_id = def.itemId,
                    target_chainling_id = request.targetChainlingId ?? "",
                    idempotency_key = "field-item-" + requestKey,
                });

                SupabaseClient.Response response = await SupabaseClient.PostJsonAsync(
                    supabaseConfig,
                    "profile_use_field_item",
                    json);

                if (InventoryMutationJournal.IsSettled(response.statusCode))
                    journal.Complete(profileId, fingerprint);

                if (!response.IsSuccess)
                {
                    LogWarning($"profile_use_field_item returned {response.statusCode}: {response.body}");
                    string rpcError = TryExtractError(response.body);
                    return PlayerItemUseResult.Failed(
                        !string.IsNullOrWhiteSpace(rpcError)
                            ? rpcError
                            : $"field_item_use_http_{response.statusCode}");
                }

                FieldItemUseResponse payload = JsonUtility.FromJson<FieldItemUseResponse>(response.body);
                if (payload == null || !payload.success)
                {
                    return PlayerItemUseResult.Failed(
                        payload != null && !string.IsNullOrWhiteSpace(payload.error)
                            ? payload.error
                            : "field_item_use_invalid_payload");
                }

                InventorySnapshot inventory = BuildInventoryFromPayload(payload, wallet);
                List<FieldItemHpPatch> hpPatches = BuildHpPatches(payload.hp_patches);
                ApplyHpPatchesToCachedRosters(hpPatches);
                int favorScore = ApplyFavorFromPayload(payload);
                if (def.effectFamily == PlayerItemEffectFamily.MovementSpeedBoost &&
                    !PlayerMovementSpeedConsumable.TryApply(out string speedError))
                {
                    LogWarning($"Nitro Brew was consumed but the speed boost did not apply: {speedError}");
                }

                InvalidateInventoryCache();
                PlayerProfileReadStore.ResolveOrCreate().PublishInventory(profileId, wallet, inventory);

                if (enableDebugLogs)
                {
                    Debug.Log(
                        $"[SupabasePlayerItemUseService] Used {def.itemId} family={payload.effect_family} patches={hpPatches.Count}",
                        this);
                }

                return PlayerItemUseResult.Ok(inventory, favorScore, hpPatches: hpPatches);
            }
            catch (Exception ex)
            {
                LogWarning($"UseItemAsync failed: {ex.Message}");
                return PlayerItemUseResult.Failed("field_item_use_exception");
            }
        }

        private Task<PlayerItemUseResult> UseCoreCollectibleAsync(
            string profileId,
            string wallet,
            PlayerItemUseRequest request,
            PlayerItemDefinition def)
        {
            // Pass 2 Bindery/Archive rites apply game effects after consume.
            return Task.FromResult(PlayerItemUseResult.Failed("core_item_rite_not_supported_yet"));
        }

        private static bool IsServerBackedFieldOrFavor(PlayerItemEffectFamily family)
        {
            switch (family)
            {
                case PlayerItemEffectFamily.HealSingle:
                case PlayerItemEffectFamily.HealParty:
                case PlayerItemEffectFamily.Revive:
                case PlayerItemEffectFamily.StatusClear:
                case PlayerItemEffectFamily.FavorBoost:
                case PlayerItemEffectFamily.MovementSpeedBoost:
                    return true;
                default:
                    return false;
            }
        }

        private int ApplyFavorFromPayload(FieldItemUseResponse payload)
        {
            if (payload == null || payload.favor_points <= 0 || payload.favor_duration_battles <= 0)
                return FavorRuntime.CurrentScore;

            IFavorService favor = favorServiceBehaviour as IFavorService
                ?? GetComponent<FavorService>()
                ?? FavorRuntime.Active;
            if (favor == null)
            {
                FavorService created = gameObject.AddComponent<FavorService>();
                favorServiceBehaviour = created;
                favor = created;
            }

            favor.SetAmpouleFavor(payload.favor_points, payload.favor_duration_battles);
            return favor.CurrentFavorScore;
        }

        private void ApplyHpPatchesToCachedRosters(List<FieldItemHpPatch> patches)
        {
            if (patches == null || patches.Count == 0)
                return;

            SupabasePlayerRosterProvider[] rosterProviders = FindObjectsOfType<SupabasePlayerRosterProvider>(true);
            for (int p = 0; p < rosterProviders.Length; p++)
            {
                PlayerRosterSnapshot roster = rosterProviders[p] != null ? rosterProviders[p].CachedRoster : null;
                if (roster == null)
                    continue;

                for (int i = 0; i < patches.Count; i++)
                {
                    FieldItemHpPatch patch = patches[i];
                    if (patch == null || string.IsNullOrWhiteSpace(patch.chainlingId))
                        continue;
                    ChainlingRosterHpMutation.PatchEntryHp(roster, patch.chainlingId, patch.currentHp);
                }
            }
        }

        private void InvalidateInventoryCache()
        {
            if (inventoryServiceBehaviour is CoreBagItemInventoryService core)
                core.ClearItemInventoryCache();
        }

        private static InventorySnapshot BuildInventoryFromPayload(FieldItemUseResponse payload, string wallet) =>
            ItemInventoryPayloadMapper.Build(payload.stacks, payload.ram_balance, payload.cluster, payload.wallet_public_key, wallet);

        private static List<FieldItemHpPatch> BuildHpPatches(HpPatchPayload[] rows)
        {
            var patches = new List<FieldItemHpPatch>();
            if (rows == null)
                return patches;

            for (int i = 0; i < rows.Length; i++)
            {
                HpPatchPayload row = rows[i];
                if (row == null || string.IsNullOrWhiteSpace(row.chainling_id))
                    continue;

                patches.Add(new FieldItemHpPatch
                {
                    chainlingId = row.chainling_id.Trim(),
                    currentHp = Mathf.Max(0, row.current_hp),
                    healedAmount = Mathf.Max(0, row.healed_amount),
                });
            }

            return patches;
        }

        private static string TryExtractError(string body)
        {
            if (string.IsNullOrWhiteSpace(body))
                return "";
            try
            {
                FieldItemUseResponse payload = JsonUtility.FromJson<FieldItemUseResponse>(body);
                return payload != null ? payload.error : "";
            }
            catch
            {
                return "";
            }
        }

        private void LogWarning(string message)
        {
            if (enableDebugLogs)
                Debug.LogWarning($"[SupabasePlayerItemUseService] {message}", this);
        }

        private static string FirstNonEmpty(string preferred, string fallback)
        {
            return !string.IsNullOrWhiteSpace(preferred) ? preferred.Trim() : (fallback ?? "").Trim();
        }

        [Serializable]
        private class FieldItemUseRequest
        {
            public string player_profile_id;
            public string wallet_address;
            public string item_id;
            public string target_chainling_id;
            public string idempotency_key;
        }

        [Serializable]
        private class FieldItemUseResponse
        {
            public bool success;
            public string error;
            public string player_profile_id;
            public string item_id;
            public string effect_family;
            public HpPatchPayload[] hp_patches;
            public int favor_points;
            public int favor_duration_battles;
            public int remaining_quantity;
            public long ram_balance;
            public ItemStackPayloadRow[] stacks;
            public string wallet_public_key;
            public string cluster;
        }

        [Serializable]
        private class HpPatchPayload
        {
            public string chainling_id;
            public int current_hp;
            public int healed_amount;
        }
    }
}
