using System;
using System.Collections.Generic;
using System.Threading.Tasks;
using NUnit.Framework;
using UnityEngine;

namespace Chainbound.Combat.Tests
{
    public sealed class InventoryDiscardServiceTests
    {
        private readonly List<(string function, string json)> posts = new List<(string, string)>();
        private readonly Queue<SupabaseClient.Response?> replies = new Queue<SupabaseClient.Response?>();
        private readonly List<EquipmentCommand> sent = new List<EquipmentCommand>();
        private EquipmentCommand pending;
        private Exception equipmentFailure;
        private InventoryMutationJournal journal;
        private SupabaseInventoryDiscardService service;

        [SetUp]
        public void SetUp()
        {
            posts.Clear();
            replies.Clear();
            sent.Clear();
            pending = null;
            equipmentFailure = null;
            journal = new InventoryMutationJournal(new MemoryJournalStore());
            service = new SupabaseInventoryDiscardService(Post, Send, () => pending, journal);
        }

        private Task<SupabaseClient.Response> Post(string function, string json)
        {
            posts.Add((function, json));
            SupabaseClient.Response? next = replies.Dequeue();
            if (next == null)
                throw new TimeoutException("no answer");
            return Task.FromResult(next.Value);
        }

        private Task Send(EquipmentCommand command)
        {
            sent.Add(command);
            if (equipmentFailure != null)
                throw equipmentFailure;
            return Task.CompletedTask;
        }

        private static SupabaseClient.Response Reply(int status, string body) =>
            new SupabaseClient.Response { statusCode = status, body = body };

        private static Body Read(string json) => JsonUtility.FromJson<Body>(json);

        [Serializable]
        private class Body
        {
            public string player_profile_id;
            public string kind;
            public string request_id;
            public string item_id;
            public int quantity;
            public string move_item_id;
        }

        [Test]
        public async Task BagDrop_SendsTheCommandAndReturnsTheBag()
        {
            replies.Enqueue(Reply(200,
                "{\"success\":true,\"replayed\":false,\"result\":{\"remaining_quantity\":9},\"ram_balance\":40," +
                "\"stacks\":[{\"item_id\":\"signal_orb\",\"quantity\":9,\"category\":\"field\"}],\"cluster\":\"devnet\"}"));

            InventoryDiscardResult result = await service.DiscardAsync("profile-a", "", InventoryDiscardRequest.BagItem("signal_orb", 3));

            Assert.That(result.Success, Is.True);
            Assert.That(result.Replayed, Is.False);
            Assert.That(result.RemainingQuantity, Is.EqualTo(9));
            Assert.That(result.Inventory.stacks[0].quantity, Is.EqualTo(9));
            Assert.That(result.Inventory.ramBalance, Is.EqualTo(40));

            Body body = Read(posts[0].json);
            Assert.That(posts[0].function, Is.EqualTo("profile_discard_inventory"));
            Assert.That(body.player_profile_id, Is.EqualTo("profile-a"));
            Assert.That(body.kind, Is.EqualTo("bag_item"));
            Assert.That(body.item_id, Is.EqualTo("signal_orb"));
            Assert.That(body.quantity, Is.EqualTo(3));
            Assert.That(Guid.TryParse(body.request_id, out _), Is.True);
            Assert.That(journal.TryGetPending("profile-a", InventoryMutationJournal.DropBagItemFingerprint("signal_orb", 3), out _),
                Is.False, "answered: the key is spent");
        }

        [Test]
        public async Task BagDrop_RetryWithoutAnAnswerReusesTheRequestId()
        {
            replies.Enqueue(null);
            replies.Enqueue(Reply(502, "upstream error"));
            replies.Enqueue(Reply(200, "{\"success\":true,\"replayed\":true,\"result\":{\"remaining_quantity\":9},\"stacks\":[]}"));
            InventoryDiscardRequest drop = InventoryDiscardRequest.BagItem("signal_orb", 3);

            InventoryDiscardResult first = await service.DiscardAsync("profile-a", "", drop);
            InventoryDiscardResult second = await service.DiscardAsync("profile-a", "", drop);
            InventoryDiscardResult third = await service.DiscardAsync("profile-a", "", drop);

            Assert.That(first.Success, Is.False);
            Assert.That(first.Error, Is.EqualTo(SupabaseInventoryDiscardService.Unavailable));
            Assert.That(second.Success, Is.False);
            Assert.That(third.Success, Is.True);
            Assert.That(third.Replayed, Is.True);
            Assert.That(third.Inventory, Is.Null, "no stacks sent: the screen applies the drop itself and reloads");
            Assert.That(Read(posts[1].json).request_id, Is.EqualTo(Read(posts[0].json).request_id));
            Assert.That(Read(posts[2].json).request_id, Is.EqualTo(Read(posts[0].json).request_id));
        }

        [Test]
        public async Task Refusal_ReturnsTheServerCodeAndSpendsTheKey()
        {
            replies.Enqueue(Reply(409, "{\"success\":false,\"error\":\"move_equipped\"}"));
            replies.Enqueue(Reply(200, "{\"success\":true}"));

            InventoryDiscardResult refused = await service.DiscardAsync("profile-a", "", InventoryDiscardRequest.Move("MOVE-1"));
            InventoryDiscardResult next = await service.DiscardAsync("profile-a", "", InventoryDiscardRequest.Move("move-1"));

            Assert.That(refused.Success, Is.False);
            Assert.That(refused.Error, Is.EqualTo("move_equipped"));
            Assert.That(next.Success, Is.True);
            Assert.That(next.Inventory, Is.Null, "move drops carry no bag");
            Body body = Read(posts[0].json);
            Assert.That(body.kind, Is.EqualTo("move"));
            Assert.That(body.move_item_id, Is.EqualTo("move-1"));
            Assert.That(Read(posts[1].json).request_id, Is.Not.EqualTo(body.request_id), "after a refusal the next try is a new request");
        }

        [Test]
        public async Task GatewayRejection_IsUnavailable()
        {
            replies.Enqueue(Reply(401, "{\"code\":\"UNAUTHORIZED_NO_AUTH_HEADER\",\"message\":\"Missing authorization header\"}"));

            InventoryDiscardResult result = await service.DiscardAsync("profile-a", "", InventoryDiscardRequest.BagItem("signal_orb", 1));

            Assert.That(result.Success, Is.False);
            Assert.That(result.Error, Is.EqualTo(SupabaseInventoryDiscardService.Unavailable));
        }

        [Test]
        public async Task MissingProfile_IsRefusedWithoutSending()
        {
            InventoryDiscardResult result = await service.DiscardAsync("", "", InventoryDiscardRequest.BagItem("signal_orb", 1));

            Assert.That(result.Error, Is.EqualTo("profile_not_found"));
            Assert.That(posts, Is.Empty);
        }

        [Test]
        public async Task MaterialAndWearableDrops_GoThroughTheWorkbench()
        {
            InventoryDiscardResult material = await service.DiscardAsync("profile-a", "", InventoryDiscardRequest.Material("gas", "raw", 2));
            InventoryDiscardResult wearable = await service.DiscardAsync("profile-a", "", InventoryDiscardRequest.Wearable("inst-1"));

            Assert.That(material.Success && wearable.Success, Is.True);
            Assert.That(posts, Is.Empty);
            Assert.That(sent[0].action, Is.EqualTo("discard_material"));
            Assert.That(sent[0].affinity, Is.EqualTo("gas"));
            Assert.That(sent[0].grade, Is.EqualTo("raw"));
            Assert.That(sent[0].quantity, Is.EqualTo(2));
            Assert.That(sent[1].action, Is.EqualTo("discard"));
            Assert.That(sent[1].instance_id, Is.EqualTo("inst-1"));
        }

        [Test]
        public async Task PendingWorkbenchDrop_IsResentWithItsRequestId()
        {
            pending = new EquipmentCommand
            {
                action = "discard_material", affinity = "gas", grade = "raw", quantity = 2, request_id = "req-1",
            };

            await service.DiscardAsync("profile-a", "", InventoryDiscardRequest.Material("gas", "raw", 2));
            await service.DiscardAsync("profile-a", "", InventoryDiscardRequest.Material("gas", "raw", 3));

            Assert.That(sent[0].request_id, Is.EqualTo("req-1"), "the same drop replays");
            Assert.That(sent[1].request_id, Is.Null.Or.Empty, "a different drop is a new command");
        }

        [Test]
        public async Task WorkbenchFailure_KeepsTheCodeOrTheMessage()
        {
            equipmentFailure = new EquipmentCommandException("item_equipped", "item equipped");
            InventoryDiscardResult refused = await service.DiscardAsync("profile-a", "", InventoryDiscardRequest.Wearable("inst-1"));

            equipmentFailure = new InvalidOperationException("Resume the pending workbench action first.");
            InventoryDiscardResult blocked = await service.DiscardAsync("profile-a", "", InventoryDiscardRequest.Wearable("inst-1"));

            Assert.That(refused.Error, Is.EqualTo("item_equipped"));
            Assert.That(blocked.Error, Is.EqualTo(SupabaseInventoryDiscardService.Unavailable));
            Assert.That(blocked.Message, Is.EqualTo("Resume the pending workbench action first."));
        }

        [Test]
        public async Task Stub_DropsFromACopyOfTheBag()
        {
            var bag = new InventorySnapshot
            {
                stacks = new List<MenuInventoryItemStack>
                {
                    new MenuInventoryItemStack { itemId = "signal_orb", quantity = 4 },
                    new MenuInventoryItemStack { itemId = "chainling_patch", quantity = 1 },
                },
            };
            var stub = new StubInventoryDiscardService(() => bag);

            InventoryDiscardResult some = await stub.DiscardAsync("profile-a", "", InventoryDiscardRequest.BagItem("signal_orb", 3));
            Assert.That(some.Inventory.stacks[0].quantity, Is.EqualTo(1));
            Assert.That(some.RemainingQuantity, Is.EqualTo(1));
            Assert.That(bag.stacks[0].quantity, Is.EqualTo(4), "the live bag is untouched");

            InventoryDiscardResult all = await stub.DiscardAsync("profile-a", "", InventoryDiscardRequest.BagItem("chainling_patch", 1));
            Assert.That(all.Inventory.stacks.Count, Is.EqualTo(1));
            Assert.That(all.RemainingQuantity, Is.EqualTo(0));

            Assert.That((await stub.DiscardAsync("profile-a", "", InventoryDiscardRequest.BagItem("signal_orb", 9))).Error, Is.EqualTo("invalid_quantity"));
            Assert.That((await stub.DiscardAsync("profile-a", "", InventoryDiscardRequest.Material("gas", "raw", 1))).Error, Is.EqualTo("workbench_offline"));
        }
    }
}
