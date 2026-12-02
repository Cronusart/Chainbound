using System;
using System.Collections.Generic;
using System.Threading.Tasks;
using UnityEngine;

namespace Chainbound.Combat
{
    public enum InventoryDiscardKind
    {
        BagItem = 0,
        Move = 1,
        Material = 2,
        Wearable = 3,
    }

    /// <summary>What to drop permanently. Build one with the factory methods.</summary>
    public sealed class InventoryDiscardRequest
    {
        public InventoryDiscardKind Kind { get; private set; }
        public string ItemId { get; private set; } = "";
        public int Quantity { get; private set; } = 1;
        public string MoveItemId { get; private set; } = "";
        public string Affinity { get; private set; } = "";
        public string Grade { get; private set; } = "";
        public string InstanceId { get; private set; } = "";

        public static InventoryDiscardRequest BagItem(string itemId, int quantity) => new InventoryDiscardRequest
        {
            Kind = InventoryDiscardKind.BagItem,
            ItemId = (itemId ?? "").Trim(),
            Quantity = quantity,
        };

        public static InventoryDiscardRequest Move(string moveItemId) => new InventoryDiscardRequest
        {
            Kind = InventoryDiscardKind.Move,
            MoveItemId = (moveItemId ?? "").Trim().ToLowerInvariant(),
        };

        public static InventoryDiscardRequest Material(string affinity, string grade, int quantity) => new InventoryDiscardRequest
        {
            Kind = InventoryDiscardKind.Material,
            Affinity = (affinity ?? "").Trim(),
            Grade = (grade ?? "").Trim(),
            Quantity = quantity,
        };

        public static InventoryDiscardRequest Wearable(string instanceId) => new InventoryDiscardRequest
        {
            Kind = InventoryDiscardKind.Wearable,
            InstanceId = (instanceId ?? "").Trim(),
        };
    }

    public sealed class InventoryDiscardResult
    {
        public bool Success { get; private set; }

        /// <summary>True when the server answered a retry with the first drop's result: nothing was dropped twice.</summary>
        public bool Replayed { get; private set; }

        /// <summary>The server's error code (item_equipped, move_locked, ...) or a client code; empty on success.</summary>
        public string Error { get; private set; } = "";

        /// <summary>A player-facing reason the source already wrote (workbench messages); empty otherwise.</summary>
        public string Message { get; private set; } = "";

        /// <summary>The bag after a bag-item drop, when the server sent it; null otherwise.</summary>
        public InventorySnapshot Inventory { get; private set; }

        /// <summary>Units left in the dropped bag stack.</summary>
        public int RemainingQuantity { get; private set; }

        public static InventoryDiscardResult Ok(bool replayed = false, InventorySnapshot inventory = null, int remainingQuantity = 0) =>
            new InventoryDiscardResult
            {
                Success = true,
                Replayed = replayed,
                Inventory = inventory,
                RemainingQuantity = Math.Max(0, remainingQuantity),
            };

        public static InventoryDiscardResult Failed(string error, string message = "") => new InventoryDiscardResult
        {
            Error = string.IsNullOrWhiteSpace(error) ? SupabaseInventoryDiscardService.Unavailable : error.Trim(),
            Message = (message ?? "").Trim(),
        };
    }

    public interface IInventoryDiscardService
    {
        Task<InventoryDiscardResult> DiscardAsync(string playerProfileId, string walletAddress, InventoryDiscardRequest request);
    }

    /// <summary>
    /// Permanent drops. Bag items and moves go through the profile_discard_inventory edge function with a journal key,
    /// so a retry replays the first drop instead of dropping twice. Materials and wearables go through
    /// EquipmentWorkbench, whose pending command plays the same role. The server enforces every rule;
    /// InventoryDropPolicy only pre-checks.
    /// </summary>
    public sealed class SupabaseInventoryDiscardService : IInventoryDiscardService
    {
        public const string FunctionName = "profile_discard_inventory";
        public const string Unavailable = "discard_unavailable";

        private readonly Func<string, string, Task<SupabaseClient.Response>> post;
        private readonly Func<EquipmentCommand, Task> sendEquipment;
        private readonly Func<EquipmentCommand> pendingEquipment;
        private readonly InventoryMutationJournal journal;

        public SupabaseInventoryDiscardService(SupabaseConfigSO config)
            : this(
                (function, json) => SupabaseClient.PostJsonAsync(config, function, json),
                EquipmentWorkbench.SendAsync,
                () => EquipmentWorkbench.Pending,
                InventoryMutationJournal.Shared)
        {
        }

        public SupabaseInventoryDiscardService(
            Func<string, string, Task<SupabaseClient.Response>> post,
            Func<EquipmentCommand, Task> sendEquipment,
            Func<EquipmentCommand> pendingEquipment,
            InventoryMutationJournal journal)
        {
            this.post = post ?? throw new ArgumentNullException(nameof(post));
            this.sendEquipment = sendEquipment ?? throw new ArgumentNullException(nameof(sendEquipment));
            this.pendingEquipment = pendingEquipment ?? (() => null);
            this.journal = journal ?? throw new ArgumentNullException(nameof(journal));
        }

        public Task<InventoryDiscardResult> DiscardAsync(string playerProfileId, string walletAddress, InventoryDiscardRequest request)
        {
            if (request == null)
                return Task.FromResult(InventoryDiscardResult.Failed("invalid_discard_command"));

            switch (request.Kind)
            {
                case InventoryDiscardKind.Material:
                    return SendEquipmentAsync(new EquipmentCommand
                    {
                        action = "discard_material",
                        affinity = request.Affinity,
                        grade = request.Grade,
                        quantity = request.Quantity,
                    });
                case InventoryDiscardKind.Wearable:
                    return SendEquipmentAsync(new EquipmentCommand { action = "discard", instance_id = request.InstanceId });
                default:
                    return PostDiscardAsync(playerProfileId, walletAddress, request);
            }
        }

        private async Task<InventoryDiscardResult> PostDiscardAsync(string profileId, string wallet, InventoryDiscardRequest request)
        {
            bool bag = request.Kind == InventoryDiscardKind.BagItem;
            if (string.IsNullOrWhiteSpace(profileId))
                return InventoryDiscardResult.Failed("profile_not_found");
            if (bag ? string.IsNullOrEmpty(request.ItemId) || request.Quantity < 1 : string.IsNullOrEmpty(request.MoveItemId))
                return InventoryDiscardResult.Failed("invalid_discard_command");

            profileId = profileId.Trim();
            string fingerprint = bag
                ? InventoryMutationJournal.DropBagItemFingerprint(request.ItemId, request.Quantity)
                : InventoryMutationJournal.DropMoveFingerprint(request.MoveItemId);
            string requestId = journal.Begin(profileId, fingerprint);
            string json = JsonUtility.ToJson(new DiscardBody
            {
                player_profile_id = profileId,
                wallet_address = (wallet ?? "").Trim(),
                kind = bag ? "bag_item" : "move",
                request_id = requestId,
                item_id = bag ? request.ItemId : "",
                quantity = bag ? request.Quantity : 0,
                move_item_id = bag ? "" : request.MoveItemId,
            });

            SupabaseClient.Response response;
            try
            {
                response = await post(FunctionName, json);
            }
            catch (Exception)
            {
                // No answer: the key stays pending, so the retry replays whatever the server did.
                return InventoryDiscardResult.Failed(Unavailable);
            }

            if (InventoryMutationJournal.IsSettled(response.statusCode))
                journal.Complete(profileId, fingerprint);

            DiscardReply reply = Parse(response.body);
            if (!response.IsSuccess || reply == null || !reply.success)
                return InventoryDiscardResult.Failed(reply != null && !string.IsNullOrWhiteSpace(reply.error) ? reply.error : Unavailable);

            // An empty stack list means the server could not build the bag, not that the bag is empty: the screen
            // then applies the drop locally and reloads.
            InventorySnapshot inventory = bag && reply.stacks != null && reply.stacks.Length > 0
                ? ItemInventoryPayloadMapper.Build(reply.stacks, reply.ram_balance, reply.cluster, reply.wallet_public_key, wallet)
                : null;
            return InventoryDiscardResult.Ok(reply.replayed, inventory, reply.result != null ? reply.result.remaining_quantity : 0);
        }

        private async Task<InventoryDiscardResult> SendEquipmentAsync(EquipmentCommand command)
        {
            // A drop that got no answer is still pending in the workbench: resend it with its request id so the server
            // replays it instead of refusing a second command.
            EquipmentCommand pending = SafePending();
            if (pending != null && SameDrop(pending, command))
                command = pending;

            try
            {
                await sendEquipment(command);
                return InventoryDiscardResult.Ok();
            }
            catch (EquipmentCommandException refused) when (!string.IsNullOrEmpty(refused.Code))
            {
                return InventoryDiscardResult.Failed(refused.Code, refused.Message);
            }
            catch (Exception failed)
            {
                return InventoryDiscardResult.Failed(Unavailable, failed.Message);
            }
        }

        private EquipmentCommand SafePending()
        {
            try
            {
                return pendingEquipment();
            }
            catch (Exception)
            {
                return null;
            }
        }

        private static bool SameDrop(EquipmentCommand a, EquipmentCommand b) =>
            a.action == b.action &&
            (a.instance_id ?? "") == (b.instance_id ?? "") &&
            (a.affinity ?? "") == (b.affinity ?? "") &&
            (a.grade ?? "") == (b.grade ?? "") &&
            a.quantity == b.quantity;

        private static DiscardReply Parse(string body)
        {
            if (string.IsNullOrWhiteSpace(body) || !body.TrimStart().StartsWith("{", StringComparison.Ordinal))
                return null;
            try
            {
                return JsonUtility.FromJson<DiscardReply>(body);
            }
            catch (Exception)
            {
                return null;
            }
        }

        [Serializable]
        private class DiscardBody
        {
            public string player_profile_id;
            public string wallet_address;
            public string kind;
            public string request_id;
            public string item_id;
            public int quantity;
            public string move_item_id;
        }

        [Serializable]
        private class DiscardReply
        {
            public bool success;
            public bool replayed;
            public string error;
            public long ram_balance;
            public ItemStackPayloadRow[] stacks;
            public string wallet_public_key;
            public string cluster;
            public DiscardResultPayload result;
        }

        [Serializable]
        private class DiscardResultPayload
        {
            public int remaining_quantity;
        }
    }

    /// <summary>
    /// Offline drops for the editor harness and offline sessions. Bag items leave a copy of the local bag; moves
    /// succeed (the screen removes the row). Workbench drops need the server.
    /// </summary>
    public sealed class StubInventoryDiscardService : IInventoryDiscardService
    {
        private readonly Func<InventorySnapshot> currentBag;

        public StubInventoryDiscardService(Func<InventorySnapshot> currentBag)
        {
            this.currentBag = currentBag ?? (() => null);
        }

        public Task<InventoryDiscardResult> DiscardAsync(string playerProfileId, string walletAddress, InventoryDiscardRequest request)
        {
            if (request == null)
                return Task.FromResult(InventoryDiscardResult.Failed("invalid_discard_command"));
            switch (request.Kind)
            {
                case InventoryDiscardKind.Move:
                    return Task.FromResult(InventoryDiscardResult.Ok());
                case InventoryDiscardKind.BagItem:
                    return Task.FromResult(DropFromCopy(request));
                default:
                    return Task.FromResult(InventoryDiscardResult.Failed("workbench_offline"));
            }
        }

        private InventoryDiscardResult DropFromCopy(InventoryDiscardRequest request)
        {
            InventorySnapshot bag = currentBag();
            MenuInventoryItemStack source = null;
            if (bag?.stacks != null)
            {
                foreach (MenuInventoryItemStack stack in bag.stacks)
                {
                    if (stack != null && stack.itemId == request.ItemId && stack.quantity > 0)
                    {
                        source = stack;
                        break;
                    }
                }
            }

            if (source == null)
                return InventoryDiscardResult.Failed("item_not_in_inventory");
            if (request.Quantity < 1 || request.Quantity > source.quantity)
                return InventoryDiscardResult.Failed("invalid_quantity");

            var copy = new InventorySnapshot
            {
                connectivity = bag.connectivity,
                ramBalance = bag.ramBalance,
                ramBalanceVersion = bag.ramBalanceVersion,
                cluster = bag.cluster,
                walletPublicKey = bag.walletPublicKey,
                lastError = bag.lastError,
                consumableIds = new List<string>(),
                cosmeticAssetIds = new List<string>(bag.cosmeticAssetIds ?? new List<string>()),
                stacks = new List<MenuInventoryItemStack>(),
            };
            int remaining = source.quantity - request.Quantity;
            foreach (MenuInventoryItemStack stack in bag.stacks)
            {
                if (stack == null)
                    continue;
                if (!ReferenceEquals(stack, source))
                {
                    copy.stacks.Add(stack);
                }
                else if (remaining > 0)
                {
                    copy.stacks.Add(new MenuInventoryItemStack
                    {
                        itemId = stack.itemId,
                        quantity = remaining,
                        coreAssetId = stack.coreAssetId,
                        ownershipKind = stack.ownershipKind,
                        categoryKey = stack.categoryKey,
                        displayName = stack.displayName,
                        effectFamilyKey = stack.effectFamilyKey,
                    });
                }
            }

            foreach (MenuInventoryItemStack stack in copy.stacks)
                copy.consumableIds.Add(stack.itemId);
            return InventoryDiscardResult.Ok(false, copy, remaining);
        }
    }
}
