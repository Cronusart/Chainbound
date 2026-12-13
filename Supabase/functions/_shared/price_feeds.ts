// Server-side USD prices for the RAM shop (R2 Task 10, decision D4). Never client-supplied.
//
// pyth_push: a Pyth Receiver PriceUpdateV2 account read over the shop's RPC, so no API key.
// The feed id and its sponsored account are pinned here per cluster and tender, and the
// account must be owned by the Pyth Receiver, fully verified and carry that feed id: a
// ram_shop_price_feeds row alone can't point checkout at another price.
// mock_fixed: a fixed test price from the row, devnet only (a test mint with no market).
//
// Any doubt fails closed with PriceUnavailableError, and the caller creates no order:
// a missing or disabled feed, an RPC error, the wrong account, owner or feed id, a
// partially verified update, a price at or below zero, a stale or future publish time,
// a confidence interval wider than max_conf_bps, or a price outside [min_price, max_price].

export const PYTH_RECEIVER_PROGRAM_ID = "rec5EKMGg6MxZYaMdyBfgwp4d5rB9T1VQH5pJv5LtFJ";
/** sha256("account:PriceUpdateV2")[0..8]. */
export const PRICE_UPDATE_V2_DISCRIMINATOR = Uint8Array.from([34, 241, 35, 99, 157, 126, 244, 205]);
/** How far a publish time may run ahead of this server's clock before it is refused. */
export const MAX_CLOCK_SKEW_SECONDS = 60;
const U64_MAX = 18446744073709551615n;
const MOCK_EXPO = -8;

export type PricedTender = "SOL" | "USDC" | "SKR";

export interface PinnedPriceFeed {
  feedId: string;
  account: string;
}

// Pyth SOL/USD and its shard-0 sponsored price account, the same address on devnet and
// mainnet (R2 handoff, verified 2026-10-28; read again on devnet 2026-12-10: fully
// verified, published every second, confidence about 3 bps). No mainnet rows yet.
export const PINNED_PRICE_FEEDS: Record<string, Partial<Record<PricedTender, PinnedPriceFeed>>> = {
  "devnet": {
    SOL: {
      feedId: "ef0d8b6fda2ceba41da15d4095d1da392a0d2f8ed0c6c7bc0f4cfac8c280b56d",
      account: "7UVimffxr9ow1uXYxsr4LHAcV58mLzhmwaeKvJ1pjLiE",
    },
  },
};

/** A ram_shop_price_feeds row. */
export interface PriceFeedRow {
  cluster: string;
  tender: string;
  source: string;
  feed_id: string | null;
  account: string | null;
  mock_price_usd: string | number | null;
  max_age_seconds: number;
  max_conf_bps: number;
  min_price: string | number;
  max_price: string | number;
  enabled: boolean;
}

/** One reading: USD per whole token = price x 10^expo, plus or minus conf x 10^expo. */
export interface UsdPrice {
  price: bigint;
  expo: number;
  conf: bigint;
  publishTime: number;
  source: "pyth_push" | "mock_fixed";
  feedId: string | null;
}

export class PriceUnavailableError extends Error {
  constructor(public readonly reason: string) {
    super(`price_unavailable: ${reason}`);
  }
}

export interface DecodedPriceUpdate {
  feedId: string;
  price: bigint;
  conf: bigint;
  expo: number;
  publishTime: number;
  fullyVerified: boolean;
}

/**
 * PriceUpdateV2 (pyth-solana-receiver-sdk): discriminator (8), write_authority (32),
 * verification_level as a Borsh enum (0 = Partial { num_signatures: u8 }, 1 = Full), then
 * price_message { feed_id [32], price i64, conf u64, exponent i32, publish_time i64,
 * prev_publish_time i64, ema_price i64, ema_conf u64 } and posted_slot u64.
 */
export function decodePriceUpdateV2(data: Uint8Array): DecodedPriceUpdate {
  if (data.length < 8 + 32 + 1 + 84 + 8) throw new Error("price_update_too_short");
  for (let index = 0; index < 8; index++) {
    if (data[index] !== PRICE_UPDATE_V2_DISCRIMINATOR[index]) throw new Error("price_update_discriminator");
  }
  const tag = data[40];
  if (tag !== 0 && tag !== 1) throw new Error("price_update_verification_level");
  const offset = tag === 1 ? 41 : 42;
  if (data.length < offset + 84 + 8) throw new Error("price_update_too_short");
  const view = new DataView(data.buffer, data.byteOffset, data.byteLength);
  return {
    feedId: [...data.subarray(offset, offset + 32)].map((byte) => byte.toString(16).padStart(2, "0")).join(""),
    price: view.getBigInt64(offset + 32, true),
    conf: view.getBigUint64(offset + 40, true),
    expo: view.getInt32(offset + 48, true),
    publishTime: Number(view.getBigInt64(offset + 52, true)),
    fullyVerified: tag === 1,
  };
}

export interface AccountSnapshot {
  owner: string;
  data: Uint8Array;
}

/** Reads one account; null when it doesn't exist. */
export type AccountReader = (address: string) => Promise<AccountSnapshot | null>;

/** getAccountInfo at 'confirmed' (a finalized read lags the feed by about 13 s). */
export function rpcAccountReader(rpcUrl: string): AccountReader {
  return async (address: string) => {
    const response = await fetch(rpcUrl, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({
        jsonrpc: "2.0",
        id: 1,
        method: "getAccountInfo",
        params: [address, { encoding: "base64", commitment: "confirmed" }],
      }),
      signal: AbortSignal.timeout(5000),
    });
    if (!response.ok) throw new Error(`rpc_http_${response.status}`);
    const payload = await response.json() as {
      result?: { value?: { owner?: string; data?: unknown } | null };
      error?: unknown;
    };
    if (payload.error) throw new Error("rpc_error");
    const value = payload.result?.value;
    if (!value) return null;
    const encoded = Array.isArray(value.data) ? value.data[0] : null;
    if (typeof encoded !== "string") throw new Error("rpc_account_encoding");
    return { owner: String(value.owner ?? ""), data: Uint8Array.from(atob(encoded), (char) => char.charCodeAt(0)) };
  };
}

/** The checked USD price of one whole token of `tender`, or PriceUnavailableError. */
export async function getUsdPrice(
  row: PriceFeedRow | null,
  cluster: string,
  tender: PricedTender,
  readAccount: AccountReader,
  nowSeconds = Math.floor(Date.now() / 1000),
): Promise<UsdPrice> {
  if (!row || row.enabled !== true) throw new PriceUnavailableError("feed_not_configured");
  if (row.cluster !== cluster || row.tender !== tender) throw new PriceUnavailableError("feed_row_mismatch");
  let reading: UsdPrice;
  if (row.source === "pyth_push") reading = await readPythPush(row, cluster, tender, readAccount);
  else if (row.source === "mock_fixed") reading = readMockFixed(row, cluster, nowSeconds);
  else throw new PriceUnavailableError("feed_source_unknown");
  checkReading(reading, row, nowSeconds);
  return reading;
}

async function readPythPush(
  row: PriceFeedRow,
  cluster: string,
  tender: PricedTender,
  readAccount: AccountReader,
): Promise<UsdPrice> {
  const pin = PINNED_PRICE_FEEDS[cluster]?.[tender];
  if (!pin || row.feed_id !== pin.feedId || row.account !== pin.account) {
    throw new PriceUnavailableError("feed_not_pinned");
  }
  let account: AccountSnapshot | null;
  try {
    account = await readAccount(pin.account);
  } catch {
    throw new PriceUnavailableError("feed_read_failed");
  }
  if (!account) throw new PriceUnavailableError("feed_account_missing");
  if (account.owner !== PYTH_RECEIVER_PROGRAM_ID) throw new PriceUnavailableError("feed_owner_mismatch");
  let decoded: DecodedPriceUpdate;
  try {
    decoded = decodePriceUpdateV2(account.data);
  } catch {
    throw new PriceUnavailableError("feed_malformed");
  }
  if (!decoded.fullyVerified) throw new PriceUnavailableError("feed_not_fully_verified");
  if (decoded.feedId !== pin.feedId) throw new PriceUnavailableError("feed_id_mismatch");
  return {
    price: decoded.price,
    expo: decoded.expo,
    conf: decoded.conf,
    publishTime: decoded.publishTime,
    source: "pyth_push",
    feedId: decoded.feedId,
  };
}

function readMockFixed(row: PriceFeedRow, cluster: string, nowSeconds: number): UsdPrice {
  if (cluster !== "devnet") throw new PriceUnavailableError("mock_price_off_devnet");
  const price = scaledDecimal(row.mock_price_usd, -MOCK_EXPO);
  if (price === null) throw new PriceUnavailableError("mock_price_missing");
  return { price, expo: MOCK_EXPO, conf: 0n, publishTime: nowSeconds, source: "mock_fixed", feedId: null };
}

function checkReading(reading: UsdPrice, row: PriceFeedRow, nowSeconds: number): void {
  if (reading.price <= 0n) throw new PriceUnavailableError("price_not_positive");
  if (!Number.isSafeInteger(reading.expo) || reading.expo < -18 || reading.expo > 18) {
    throw new PriceUnavailableError("price_exponent_unsupported");
  }
  const maxAge = Number(row.max_age_seconds);
  const maxConfBps = Number(row.max_conf_bps);
  if (!Number.isSafeInteger(maxAge) || maxAge <= 0 || !Number.isSafeInteger(maxConfBps) || maxConfBps <= 0) {
    throw new PriceUnavailableError("feed_limits_missing");
  }
  if (!Number.isSafeInteger(reading.publishTime) || nowSeconds - reading.publishTime > maxAge) {
    throw new PriceUnavailableError("price_stale");
  }
  if (reading.publishTime - nowSeconds > MAX_CLOCK_SKEW_SECONDS) throw new PriceUnavailableError("price_from_future");
  // conf / price > max_conf_bps / 10,000, without division.
  if (reading.conf * 10_000n > reading.price * BigInt(maxConfBps)) throw new PriceUnavailableError("price_uncertain");

  // The bounds are USD per whole token; compare at the reading's own scale.
  const scale = reading.expo < 0 ? -reading.expo : 0;
  const value = reading.expo < 0 ? reading.price : reading.price * 10n ** BigInt(reading.expo);
  const min = scaledDecimal(row.min_price, scale);
  const max = scaledDecimal(row.max_price, scale);
  if (min === null || max === null || max <= min) throw new PriceUnavailableError("feed_limits_missing");
  if (value < min || value > max) throw new PriceUnavailableError("price_out_of_bounds");
}

/**
 * The token amount for a USD price: ceil(usd_cents x 10^decimals x 10^-expo / (price x 100)),
 * in BigInt and rounded up, so a quote never undercharges.
 */
export function quoteAtomicAmount(usdCents: number, decimals: number, reading: UsdPrice): bigint {
  if (!Number.isSafeInteger(usdCents) || usdCents <= 0) throw new RangeError("usd_price_cents");
  if (!Number.isSafeInteger(decimals) || decimals < 0 || decimals > 18) throw new RangeError("decimals");
  if (reading.price <= 0n) throw new RangeError("price");
  let numerator = BigInt(usdCents) * 10n ** BigInt(decimals);
  let denominator = reading.price * 100n;
  if (reading.expo < 0) numerator *= 10n ** BigInt(-reading.expo);
  else denominator *= 10n ** BigInt(reading.expo);
  const amount = (numerator + denominator - 1n) / denominator;
  if (amount <= 0n || amount > U64_MAX) throw new RangeError("amount");
  return amount;
}

/** The ram_purchase_orders snapshot of a 'usd_feed' quote. */
export function priceSnapshotColumns(usdCents: number, reading: UsdPrice, pricedAt: Date): Record<string, unknown> {
  return {
    usd_price_cents: usdCents,
    price_source: reading.source,
    price_feed_id: reading.feedId,
    feed_price: reading.price.toString(),
    feed_expo: reading.expo,
    feed_conf: reading.conf.toString(),
    feed_publish_time: new Date(reading.publishTime * 1000).toISOString(),
    priced_at: pricedAt.toISOString(),
  };
}

/** A non-negative decimal ("5", "0.98", 5000) times 10^scale, truncated; null if it isn't one. */
export function scaledDecimal(value: unknown, scale: number): bigint | null {
  const text = typeof value === "number" ? (Number.isFinite(value) ? String(value) : "") : String(value ?? "").trim();
  const match = /^(\d+)(?:\.(\d+))?$/.exec(text);
  if (!match || !Number.isSafeInteger(scale) || scale < 0) return null;
  const fraction = (match[2] ?? "").padEnd(scale, "0").slice(0, scale);
  return BigInt(match[1] + fraction);
}
