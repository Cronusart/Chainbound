import { assertEquals, assertRejects } from "https://deno.land/std@0.224.0/assert/mod.ts";
import { Connection, Keypair, PublicKey, Transaction } from "npm:@solana/web3.js@1.98.4";
import { Buffer } from "npm:buffer@6.0.3";
import type { OwnershipConfig } from "./ownership_spine.ts";
import {
  buildEquipmentTransaction,
  discriminator,
  equipmentAddresses,
  type Operation,
  uuidBytes,
  verifyEquipmentReceipt,
} from "./equipment_chain.ts";

const instance = "1563e209-c59f-47a7-a28c-54eacf1465f6";
const request = "06d6afba-5934-4ccf-a642-d615c8a0baff";
const profile = "dca25cc9-eda8-4478-92ab-67a33483c65f";
const program = new PublicKey("9312ay7VrpvNYmyEx8TYCqhafbZ2Y5WGVbt6Qp772uUQ");

function operation(owner: PublicKey): Operation {
  return {
    operation_id: request,
    player_profile_id: profile,
    instance_id: instance,
    revision: 1,
    wallet: owner.toBase58(),
    confirmed: false,
    next_modifiers: [{ modifier_slot: 1, effect_id: "party_xp", strength: 8 }],
  };
}

Deno.test("only a finalized receipt matching the program, instance, revision, request and wallet confirms the profile craft", async () => {
  const wallet = Keypair.generate().publicKey, op = operation(wallet);
  const addresses = equipmentAddresses(program, instance, 1);
  const data = Buffer.alloc(76);
  data.set(await discriminator("account:EquipmentReceipt"));
  data.set(uuidBytes(instance), 8);
  data.writeUInt32LE(1, 24);
  data.set(uuidBytes(request), 28);
  data.set(wallet.toBytes(), 44);
  let account: { owner: PublicKey; data: Uint8Array } | null = { owner: program, data };
  const rpc = {
    getAccountInfo: (key: PublicKey, commitment: string) => {
      assertEquals(key.toBase58(), addresses.receipt.toBase58());
      assertEquals(commitment, "finalized");
      return Promise.resolve(account);
    },
  } as unknown as Connection;
  assertEquals(await verifyEquipmentReceipt(rpc, program, op), true);
  await assertRejects(
    () => verifyEquipmentReceipt(rpc, program, { ...op, wallet: Keypair.generate().publicKey.toBase58() }),
    Error,
    "equipment_receipt_mismatch",
  );
  await assertRejects(
    () => verifyEquipmentReceipt(rpc, program, { ...op, operation_id: profile }),
    Error,
    "equipment_receipt_mismatch",
  );
  account = { owner: wallet, data };
  await assertRejects(() => verifyEquipmentReceipt(rpc, program, op), Error, "equipment_receipt_mismatch");
  account = null;
  assertEquals(await verifyEquipmentReceipt(rpc, program, op), false);
});

Deno.test("a resumed roll uses the same asset and operation and requires the player wallet signature", async () => {
  const owner = Keypair.generate(), authority = Keypair.generate();
  const config = { programId: program, resultAuthority: authority } as OwnershipConfig;
  const rpc = {
    getLatestBlockhash: () =>
      Promise.resolve({ blockhash: Keypair.generate().publicKey.toBase58(), lastValidBlockHeight: 100 }),
  } as unknown as Connection;
  const prepared = {
    operation: operation(owner.publicKey),
    definition: "tidebound_headband",
    name: "Tidebound Headband",
    innate: "favor",
    strength: 4,
    previousAsset: null,
  };
  const first = await buildEquipmentTransaction(rpc, config, prepared, "https://example.invalid/equipment");
  const second = await buildEquipmentTransaction(rpc, config, prepared, "https://example.invalid/equipment");
  assertEquals(first.assetAddress, second.assetAddress);
  assertEquals(first.receiptAddress, second.receiptAddress);
  for (const result of [first, second]) {
    const tx = Transaction.from(Buffer.from(result.transactionBase64, "base64"));
    assertEquals(tx.instructions.length, 1);
    const ix = tx.instructions[0];
    assertEquals(ix.programId.toBase58(), program.toBase58());
    assertEquals(Array.from(ix.data.subarray(0, 8)), Array.from(await discriminator("global:write_equipment")));
    assertEquals(Array.from(ix.data.subarray(8, 24)), Array.from(uuidBytes(instance)));
    assertEquals(Array.from(ix.data.subarray(28, 44)), Array.from(uuidBytes(request)));
    assertEquals(tx.feePayer?.toBase58(), owner.publicKey.toBase58());
    assertEquals(tx.verifySignatures(false), true);
    assertEquals(tx.verifySignatures(true), false);
    tx.partialSign(owner);
    assertEquals(tx.verifySignatures(true), true);
  }
});
