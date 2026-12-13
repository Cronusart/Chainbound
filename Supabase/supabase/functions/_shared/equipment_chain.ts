import { Buffer } from "npm:buffer@6.0.3";
import { Connection, PublicKey, SystemProgram, Transaction, TransactionInstruction } from "npm:@solana/web3.js@1.98.4";
import { CORE_PROGRAM_ID, instructionData, type OwnershipConfig } from "./ownership_spine.ts";

const utf8 = (s: string) => Buffer.from(s, "utf8");
function u32(n: number): Buffer {
  const b = Buffer.alloc(4);
  b.writeUInt32LE(n, 0);
  return b;
}
function string(s: string): Buffer {
  const b = utf8(s);
  return Buffer.concat([u32(b.length), b]);
}
export function uuidBytes(uuid: string): Buffer {
  if (!/^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/i.test(uuid)) throw new Error("invalid_uuid");
  return Buffer.from(uuid.replaceAll("-", ""), "hex");
}
export async function discriminator(label: string) {
  return Buffer.from(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(label))).subarray(0, 8);
}
export function equipmentAddresses(program: PublicKey, instance: string, revision: number) {
  if (!Number.isSafeInteger(revision) || revision < 1 || revision > 0xffffffff) throw new Error("invalid_revision");
  const id = uuidBytes(instance);
  const pda = (...seeds: Buffer[]) => PublicKey.findProgramAddressSync(seeds, program)[0];
  return {
    config: pda(utf8("game_config")),
    asset: pda(utf8("equipment_asset"), id),
    collection: pda(utf8("equipment_collection")),
    authority: pda(utf8("core_authority")),
    previous: pda(utf8("equipment_edit"), id, u32(revision - 1)),
    receipt: pda(utf8("equipment_edit"), id, u32(revision)),
  };
}
export interface Operation {
  operation_id: string;
  player_profile_id: string;
  instance_id: string;
  revision: number;
  wallet: string;
  confirmed: boolean;
  next_modifiers: { modifier_slot: number; effect_id: string; strength: number }[];
}
export interface Prepared {
  operation: Operation;
  definition: string;
  name: string;
  innate: string;
  strength: number;
  previousAsset: string | null;
}
export async function verifyEquipmentReceipt(
  connection: Connection,
  program: PublicKey,
  o: Operation,
): Promise<boolean> {
  const { receipt } = equipmentAddresses(program, o.instance_id, o.revision);
  const account = await connection.getAccountInfo(receipt, "finalized");
  if (!account) return false;
  const data = Buffer.from(Array.from(account.data));
  if (
    !account.owner.equals(program) || data.length !== 76 ||
    data.slice(0, 8).compare(await discriminator("account:EquipmentReceipt")) !== 0 ||
    !data.slice(8, 24).equals(uuidBytes(o.instance_id)) || data.readUInt32LE(24) !== o.revision ||
    !data.slice(28, 44).equals(uuidBytes(o.operation_id)) ||
    data.slice(44).compare(new PublicKey(o.wallet).toBytes()) !== 0
  ) {
    throw new Error("equipment_receipt_mismatch");
  }
  return true;
}
export async function buildEquipmentTransaction(
  connection: Connection,
  c: OwnershipConfig,
  p: Prepared,
  metadataBase: string,
) {
  const o = p.operation,
    a = equipmentAddresses(c.programId, o.instance_id, o.revision),
    owner = new PublicKey(o.wallet);
  if ((o.revision > 1 && p.previousAsset !== a.asset.toBase58()) || (o.revision === 1 && p.previousAsset)) {
    throw new Error("equipment_asset_mismatch");
  }
  const uri = metadataBase.replace(/\/$/, "") + "/" + p.definition + ".json";
  if (!uri.startsWith("https://") || utf8(uri).length > 200) throw new Error("invalid_equipment_metadata");
  const expiresAt = Math.floor(Date.now() / 1000) + 240, expiry = new Uint8Array(8);
  new DataView(expiry.buffer).setBigInt64(0, BigInt(expiresAt), true);
  const mods = [1, 2].map((slot) => o.next_modifiers.find((m) => m.modifier_slot === slot));
  const data = Buffer.concat([
    await discriminator("global:write_equipment"),
    uuidBytes(o.instance_id),
    u32(o.revision),
    uuidBytes(o.operation_id),
    expiry,
    string(p.definition),
    string(p.innate),
    Buffer.from([p.strength]),
    ...mods.map((m) => string(m?.effect_id ?? "")),
    Buffer.from(mods.map((m) => m?.strength ?? 0)),
    string(p.name),
    string(uri),
  ]);
  const accounts: [PublicKey, boolean, boolean][] = [
    [a.config, false, false],
    [c.resultAuthority.publicKey, true, false],
    [owner, true, true],
    [a.asset, false, true],
    [a.collection, false, true],
    [a.authority, false, false],
    [a.previous, false, false],
    [a.receipt, false, true],
    [new PublicKey(CORE_PROGRAM_ID), false, false],
    [SystemProgram.programId, false, false],
  ];
  const tx = new Transaction({ feePayer: owner, ...await connection.getLatestBlockhash("confirmed") }).add(
    new TransactionInstruction({
      programId: c.programId,
      keys: accounts.map(([pubkey, isSigner, isWritable]) => ({ pubkey, isSigner, isWritable })),
      data: instructionData(data),
    }),
  );
  tx.partialSign(c.resultAuthority);
  return {
    transactionBase64: Buffer.from(Array.from(tx.serialize({ requireAllSignatures: false }))).toString("base64"),
    expiresAt,
    assetAddress: a.asset.toBase58(),
    receiptAddress: a.receipt.toBase58(),
  };
}
