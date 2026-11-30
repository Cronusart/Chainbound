import { Connection, PublicKey } from "npm:@solana/web3.js@1.98.4";
import {
  getActiveWallet,
  type JsonMap,
  jsonResponse,
  readJsonBody,
  requireBoundWallet,
  requirePost,
  resolveAuthenticatedProfile,
  str,
  supabaseAdmin,
} from "../_shared/account_helpers.ts";
import {
  CORE_PROGRAM_ID,
  ensureOwnershipRpcCluster,
  loadOwnershipConfig,
  simulateStampTransaction,
} from "../_shared/ownership_spine.ts";
import {
  buildEquipmentTransaction,
  equipmentAddresses,
  type Operation,
  type Prepared,
  uuidBytes,
  verifyEquipmentReceipt,
} from "../_shared/equipment_chain.ts";

Deno.serve(async (req) => {
  const early = requirePost(req);
  if (early) return early;
  const body = await readJsonBody<JsonMap>(req);
  if (!body || !["prepare", "confirm"].includes(str(body.action))) {
    return jsonResponse({ error: "invalid_action" }, 400);
  }
  if (Deno.env.get("CHAINBOUND_EQUIPMENT_CORE_ENABLED") !== "true") {
    return jsonResponse({ error: "equipment_core_disabled", uncharged: true }, 503);
  }
  const db = supabaseAdmin();
  try {
    const requestId = str(body.requestId), wallet = str(body.walletAddress), instance = str(body.instanceId);
    uuidBytes(requestId);
    uuidBytes(instance);
    uuidBytes(str(body.player_profile_id));
    new PublicKey(wallet);
    const profile = await resolveAuthenticatedProfile(req, db, { ...body, wallet_address: wallet });
    if (!profile) return jsonResponse({ error: "unauthorized" }, 401);
    const id = profile.player_profile_id;
    await requireBoundWallet(db, id, wallet);
    const active = await getActiveWallet(db, id);
    if (!active || str(active.wallet_public_key) !== wallet) {
      return jsonResponse({ error: "active_wallet_required" }, 403);
    }
    const c = loadOwnershipConfig();
    const metadataBase = Deno.env.get("CHAINBOUND_EQUIPMENT_METADATA_BASE") ?? "";
    if (c.cluster !== "devnet" || !/^https:\/\/.+/.test(metadataBase) || metadataBase.length > 135) {
      return jsonResponse({ error: "equipment_configuration_unavailable", uncharged: true }, 503);
    }
    await ensureOwnershipRpcCluster(c);
    const connection = new Connection(c.rpcUrl, "finalized"), a = equipmentAddresses(c.programId, instance, 1);
    const collection = await connection.getAccountInfo(a.collection, "finalized");
    if (!collection || !collection.owner.equals(new PublicKey(CORE_PROGRAM_ID))) {
      return jsonResponse({ error: "equipment_collection_unavailable", uncharged: true }, 503);
    }
    let prepared: Prepared | null = null, o: Operation;
    if (body.action === "prepare") {
      if (![1, 2].includes(Number(body.slot)) || typeof body.remove !== "boolean") {
        return jsonResponse({ error: "invalid_slot" }, 400);
      }
      const { data, error } = await db.rpc("equipment_prepare_chain", {
        p_profile: id,
        p_operation: requestId,
        p_instance: instance,
        p_wallet: wallet,
        p_cluster: c.cluster,
        p_slot: body.slot,
        p_pool: body.remove ? "" : str(body.pool),
        p_remove: body.remove,
      });
      if (error) return jsonResponse({ error: error.message, uncharged: true }, 409);
      prepared = data as Prepared;
      o = prepared.operation;
    } else {
      const { data, error } = await db.from("equipment_chain_operations").select("*").eq("operation_id", requestId)
        .eq("player_profile_id", id).eq("wallet", wallet).eq("instance_id", instance).eq("cluster", c.cluster)
        .maybeSingle();
      if (error) throw error;
      if (!data) return jsonResponse({ error: "operation_unknown" }, 404);
      o = data as Operation;
    }
    if (o.confirmed || await verifyEquipmentReceipt(connection, c.programId, o)) {
      if (!o.confirmed) {
        const { error } = await db.rpc("equipment_confirm_chain", {
          p_profile: id,
          p_operation: requestId,
          p_asset: a.asset.toBase58(),
        });
        if (error) throw error;
      }
      return jsonResponse({
        status: "confirmed",
        player_profile_id: id,
        operationId: requestId,
        assetAddress: a.asset.toBase58(),
        cluster: c.cluster,
      });
    }
    if (!prepared) return jsonResponse({ status: "awaiting_finality", player_profile_id: id, operationId: requestId });
    const tx = await buildEquipmentTransaction(connection, c, prepared, metadataBase);
    await simulateStampTransaction(c.rpcUrl, tx.transactionBase64);
    return jsonResponse({
      status: "prepared",
      player_profile_id: id,
      cluster: c.cluster,
      operationId: requestId,
      ...tx,
    });
  } catch (error) {
    console.error("[equipment_chain]", error instanceof Error ? error.name : "request_failed");
    return jsonResponse({ error: "equipment_transaction_unavailable_resume_with_same_request" }, 409);
  }
});
