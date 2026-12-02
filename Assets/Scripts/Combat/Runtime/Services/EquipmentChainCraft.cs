using System;
using System.Threading.Tasks;
using UnityEngine;

namespace Chainbound.Combat
{
    public static class EquipmentChainCraft
    {
        [Serializable]
        private sealed class Command
        {
            public string action;
            public string player_profile_id;
            public string requestId;
            public string instanceId;
            public string walletAddress;
            public string pool;
            public int slot;
            public bool remove;
        }

        [Serializable]
        private sealed class Reply
        {
            public string status;
            public string player_profile_id;
            public string operationId;
            public string transactionBase64;
            public string assetAddress;
            public string cluster;
        }

        public static async Task ExecuteAsync(SupabaseConfigSO config, EquipmentCommand edit)
        {
            var bridge = SolanaServiceBridge.Instance;
            if (!PlatformContext.ResolveOwnershipRuntimeEnabled() || bridge?.Config == null)
                throw new InvalidOperationException("Equipment NFT crafting is unavailable in this build.");
            var wallet = bridge.WalletService;
            var orchestrator = bridge.TxOrchestrator;
            if (wallet == null || !wallet.IsConnected || orchestrator == null)
                throw new InvalidOperationException("Connect your wallet to change a modifier.");
            if (!string.IsNullOrEmpty(edit.wallet) && edit.wallet != wallet.PublicKey)
                throw new InvalidOperationException("Reconnect the wallet that started this craft.");
            var command = new Command { action = "prepare", requestId = edit.request_id, instanceId = edit.instance_id,
                player_profile_id = edit.player_profile_id, walletAddress = wallet.PublicKey,
                pool = edit.pool, slot = edit.modifier_slot, remove = edit.action == "clear" };
            var prepared = await PostAsync(config, command);
            if (prepared.status == "confirmed") return;
            if (prepared.status != "prepared" || prepared.cluster != bridge.Config.ownershipCluster ||
                string.IsNullOrWhiteSpace(prepared.transactionBase64))
                throw new InvalidOperationException("The prepared equipment transaction could not be verified.");
            var scope = new ChainTxScope(prepared.cluster, command.walletAddress, "equipment_" + command.requestId);
            if (!wallet.IsConnected || wallet.PublicKey != command.walletAddress || GameSessionContext.Instance?.PlayerProfileId != command.player_profile_id)
                throw new InvalidOperationException("Reconnect the player profile and wallet that started this craft.");
            var transaction = new ChainTxRequest(scope, Convert.FromBase64String(prepared.transactionBase64),
                wallet.SupportsSignAndSend);
            var result = await orchestrator.SubmitAsync(transaction);
            if (result == null || string.IsNullOrEmpty(result.txSignature))
            {
                orchestrator.ForgetIfUnsubmitted(scope);
                throw new InvalidOperationException(result?.errorMessage ?? "Resume crafting to check the transaction.");
            }
            command.action = "confirm";
            if ((await PostAsync(config, command)).status != "confirmed")
                throw new InvalidOperationException("The wallet submitted your craft. Resume to check finalization.");
        }

        private static async Task<Reply> PostAsync(SupabaseConfigSO config, Command command)
        {
            var response = await SupabaseClient.PostJsonAsync(config, "profile_equipment_chain", JsonUtility.ToJson(command));
            if (!response.IsSuccess) throw new InvalidOperationException(response.statusCode == 503
                ? "Equipment NFT crafting is currently unavailable." : response.body);
            var reply = JsonUtility.FromJson<Reply>(response.body);
            if (reply == null || reply.player_profile_id != command.player_profile_id || reply.operationId != command.requestId)
                throw new InvalidOperationException("Refresh the workbench to check your craft.");
            return reply;
        }
    }
}
