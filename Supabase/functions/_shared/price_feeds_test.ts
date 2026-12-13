import { assertEquals, assertRejects, assertThrows } from "https://deno.land/std@0.224.0/assert/mod.ts";
import {
  AccountReader,
  decodePriceUpdateV2,
  getUsdPrice,
  PINNED_PRICE_FEEDS,
  PriceFeedRow,
  priceSnapshotColumns,
  PriceUnavailableError,
  PYTH_RECEIVER_PROGRAM_ID,
  quoteAtomicAmount,
  scaledDecimal,
  UsdPrice,
} from "./price_feeds.ts";

// The devnet Pyth SOL/USD sponsored account (7UVimffx...) as read on 2026-12-10, slot
// 531,765,439: $57.74038877 +/- $0.01699935, expo -8, published 1796959078, fully verified.
const SOL_USD_FIXTURE =
  "IvEjY51+9M1gMUcENA3t3zcf1CRyFI8kjp0abRpesqw6zYt/1dayQwHvDYtv2izrpB2hXUCV0do5Kg0vjtDGx7wPTPrIwoC1bV3XKFgBAAAAX/AZAAAAAAD4////ZmsbawAAAABlaxtrAAAAAGaJ3VkBAAAAIbIXAAAAAACwGLIfAAAAAAA=";
const PUBLISHED = 1796959078;
const SOL = PINNED_PRICE_FEEDS.devnet.SOL!;

function fixtureBytes(): Uint8Array {
  return Uint8Array.from(atob(SOL_USD_FIXTURE), (char) => char.charCodeAt(0));
}

function solRow(overrides: Partial<PriceFeedRow> = {}): PriceFeedRow {
  return {
    cluster: "devnet",
    tender: "SOL",
    source: "pyth_push",
    feed_id: SOL.feedId,
    account: SOL.account,
    mock_price_usd: null,
    max_age_seconds: 60,
    max_conf_bps: 100,
    min_price: 5,
    max_price: 5000,
    enabled: true,
    ...overrides,
  };
}

function reader(data: Uint8Array | null, owner = PYTH_RECEIVER_PROGRAM_ID): AccountReader {
  return (address: string) => {
    if (address !== SOL.account) throw new Error(`read ${address}, not the pinned account`);
    return Promise.resolve(data === null ? null : { owner, data });
  };
}

async function refused(
  row: PriceFeedRow | null,
  read: AccountReader,
  reason: string,
  now = PUBLISHED + 9,
  cluster = "devnet",
) {
  const error = await assertRejects(() => getUsdPrice(row, cluster, "SOL", read, now), PriceUnavailableError);
  assertEquals((error as PriceUnavailableError).reason, reason);
}

function withInt64(data: Uint8Array, offset: number, value: bigint): Uint8Array {
  const copy = Uint8Array.from(data);
  new DataView(copy.buffer).setBigInt64(offset, value, true);
  return copy;
}

// Full verification puts the price message at 41: feed id 41..73, price 73, conf 81, expo 89, publish 93.
const PRICE_OFFSET = 73;
const CONF_OFFSET = 81;

Deno.test("price feed: decodes the devnet SOL/USD PriceUpdateV2 fixture", () => {
  const decoded = decodePriceUpdateV2(fixtureBytes());
  assertEquals(decoded, {
    feedId: SOL.feedId,
    price: 5774038877n,
    conf: 1699935n,
    expo: -8,
    publishTime: PUBLISHED,
    fullyVerified: true,
  });
});

Deno.test("price feed: a fresh, tight, in-bounds reading from the pinned account is accepted", async () => {
  const reading = await getUsdPrice(solRow(), "devnet", "SOL", reader(fixtureBytes()), PUBLISHED + 9);
  assertEquals(reading, {
    price: 5774038877n,
    expo: -8,
    conf: 1699935n,
    publishTime: PUBLISHED,
    source: "pyth_push",
    feedId: SOL.feedId,
  });
});

Deno.test("price feed: stale, missing, disabled, unread or unknown feeds create no price", async () => {
  await refused(solRow(), reader(fixtureBytes()), "price_stale", PUBLISHED + 61);
  await refused(null, reader(fixtureBytes()), "feed_not_configured");
  await refused(solRow({ enabled: false }), reader(fixtureBytes()), "feed_not_configured");
  await refused(solRow({ tender: "USDC" }), reader(fixtureBytes()), "feed_row_mismatch");
  await refused(solRow({ source: "hermes" }), reader(fixtureBytes()), "feed_source_unknown");
  await refused(solRow(), reader(null), "feed_account_missing");
  await refused(solRow(), () => Promise.reject(new Error("rpc down")), "feed_read_failed");
  await refused(solRow({ max_age_seconds: 0 }), reader(fixtureBytes()), "feed_limits_missing");
});

Deno.test("price feed: a publish time from the future is refused", async () => {
  await refused(solRow(), reader(fixtureBytes()), "price_from_future", PUBLISHED - 61);
  await getUsdPrice(solRow(), "devnet", "SOL", reader(fixtureBytes()), PUBLISHED - 30);
});

Deno.test("price feed: a zero or negative price is refused", async () => {
  await refused(solRow(), reader(withInt64(fixtureBytes(), PRICE_OFFSET, 0n)), "price_not_positive");
  await refused(solRow(), reader(withInt64(fixtureBytes(), PRICE_OFFSET, -5774038877n)), "price_not_positive");
});

Deno.test("price feed: a confidence interval wider than max_conf_bps is refused", async () => {
  // About 2.9 bps today: fine at 100, refused at 2.
  await refused(solRow({ max_conf_bps: 2 }), reader(fixtureBytes()), "price_uncertain");
  // A 2% band is refused at the shipped 100 bps.
  await refused(solRow(), reader(withInt64(fixtureBytes(), CONF_OFFSET, 115480778n)), "price_uncertain");
});

Deno.test("price feed: a price outside the bounds is refused (the depeg guard)", async () => {
  await refused(solRow({ min_price: 100 }), reader(fixtureBytes()), "price_out_of_bounds");
  await refused(solRow({ max_price: "57.5" }), reader(fixtureBytes()), "price_out_of_bounds");
  await refused(solRow({ min_price: "1e-7" }), reader(fixtureBytes()), "feed_limits_missing");
});

Deno.test("price feed: a stablecoin outside its 0.98-1.02 band fails closed", async () => {
  const usdc = (price: string): PriceFeedRow => ({
    ...solRow({ tender: "USDC", source: "mock_fixed", feed_id: null, account: null }),
    mock_price_usd: price,
    min_price: "0.98",
    max_price: "1.02",
  });
  const read = () => Promise.reject(new Error("a mock price reads no account"));
  const ok = await getUsdPrice(usdc("0.9995"), "devnet", "USDC", read, PUBLISHED);
  assertEquals(ok.price, 99950000n);
  for (const depegged of ["0.95", "1.05"]) {
    const error = await assertRejects(() => getUsdPrice(usdc(depegged), "devnet", "USDC", read, PUBLISHED));
    assertEquals((error as PriceUnavailableError).reason, "price_out_of_bounds");
  }
});

Deno.test("price feed: the wrong feed id, account or owner is refused", async () => {
  const otherFeed = Uint8Array.from(fixtureBytes());
  otherFeed[41] ^= 0xff;
  await refused(solRow(), reader(otherFeed), "feed_id_mismatch");
  await refused(
    solRow({ feed_id: "eaa020c61cc479712813461ce153894a96a6c00b21ed0cfc2798d1f9a9e9c94a" }),
    reader(fixtureBytes()),
    "feed_not_pinned",
  );
  await refused(
    solRow({ account: "Dpw1EAVrSB1ibxiDQyTAW6Zip3J4Btk2x4SgApQCeFbX" }),
    reader(fixtureBytes()),
    "feed_not_pinned",
  );
  await refused(solRow(), reader(fixtureBytes(), "11111111111111111111111111111111"), "feed_owner_mismatch");
  // No mainnet feed is pinned yet, so a mainnet row prices nothing.
  await refused(
    solRow({ cluster: "mainnet-beta" }),
    reader(fixtureBytes()),
    "feed_not_pinned",
    PUBLISHED + 9,
    "mainnet-beta",
  );
});

Deno.test("price feed: a partially verified or malformed update is refused", async () => {
  const full = fixtureBytes();
  // Partial { num_signatures: 3 }: tag 0 plus one byte, the message one byte later.
  const partial = new Uint8Array(134);
  partial.set(full.subarray(0, 40));
  partial[40] = 0;
  partial[41] = 3;
  partial.set(full.subarray(41, 133), 42);
  assertEquals(decodePriceUpdateV2(partial).fullyVerified, false);
  assertEquals(decodePriceUpdateV2(partial).price, 5774038877n);
  await refused(solRow(), reader(partial), "feed_not_fully_verified");

  const wrongDiscriminator = Uint8Array.from(full);
  wrongDiscriminator[0] ^= 1;
  await refused(solRow(), reader(wrongDiscriminator), "feed_malformed");
  await refused(solRow(), reader(full.subarray(0, 100)), "feed_malformed");
});

Deno.test("price feed: the mock adapter is devnet only", async () => {
  const mock = solRow({ source: "mock_fixed", feed_id: null, account: null, mock_price_usd: "57.25" });
  const read = () => Promise.reject(new Error("a mock price reads no account"));
  const reading = await getUsdPrice(mock, "devnet", "SOL", read, PUBLISHED);
  assertEquals([reading.price, reading.expo, reading.source, reading.feedId], [5725000000n, -8, "mock_fixed", null]);
  const offDevnet = { ...mock, cluster: "mainnet-beta" };
  const error = await assertRejects(() => getUsdPrice(offDevnet, "mainnet-beta", "SOL", read, PUBLISHED));
  assertEquals((error as PriceUnavailableError).reason, "mock_price_off_devnet");
});

Deno.test("quote: the ladder in lamports at the fixture price, rounded up", () => {
  const reading = decodePriceUpdateV2(fixtureBytes()) as unknown as UsdPrice;
  const lamports = [99, 499, 999, 1999, 4999].map((cents) => quoteAtomicAmount(cents, 9, reading));
  // ceil(cents x 10^9 x 10^8 / (5,774,038,877 x 100)); none divides evenly.
  assertEquals(lamports, [17145711n, 86421310n, 173015808n, 346204805n, 865771795n]);
  for (const [index, cents] of [99, 499, 999, 1999, 4999].entries()) {
    const paidMicroUsd = lamports[index] * 5774038877n / 10n ** 9n; // USD x 10^8 for what is paid
    assertEquals(paidMicroUsd >= BigInt(cents) * 10n ** 6n, true, "never below the USD price");
  }
});

Deno.test("quote: rounding per decimals (9 for SOL, 6 for USDC and SKR)", () => {
  const dollar: UsdPrice = {
    price: 100000000n,
    expo: -8,
    conf: 0n,
    publishTime: 0,
    source: "mock_fixed",
    feedId: null,
  };
  assertEquals(quoteAtomicAmount(499, 6, dollar), 4990000n, "exactly $4.99 of a $1.00 token");
  assertEquals(quoteAtomicAmount(499, 9, dollar), 4990000000n);
  const odd: UsdPrice = { ...dollar, price: 3n, expo: 0 };
  assertEquals(quoteAtomicAmount(1, 6, odd), 3334n, "1 cent of a $3 token: 3,333.33 rounds up");
  assertEquals(quoteAtomicAmount(300, 0, odd), 1n);
  assertThrows(() => quoteAtomicAmount(0, 9, dollar), RangeError);
  assertThrows(() => quoteAtomicAmount(499, 19, dollar), RangeError);
});

Deno.test("quote: the order snapshot keeps the reading that set the amount", () => {
  const reading = decodePriceUpdateV2(fixtureBytes());
  const snapshot = priceSnapshotColumns(999, { ...reading, source: "pyth_push" }, new Date("2026-12-10T12:00:00Z"));
  assertEquals(snapshot, {
    usd_price_cents: 999,
    price_source: "pyth_push",
    price_feed_id: SOL.feedId,
    feed_price: "5774038877",
    feed_expo: -8,
    feed_conf: "1699935",
    feed_publish_time: new Date(PUBLISHED * 1000).toISOString(),
    priced_at: "2026-12-10T12:00:00.000Z",
  });
});

Deno.test("decimal bounds parse exactly and refuse what they can't read", () => {
  assertEquals(scaledDecimal(5, 8), 500000000n);
  assertEquals(scaledDecimal("0.98", 8), 98000000n);
  assertEquals(scaledDecimal("0.0143", 8), 1430000n);
  assertEquals(scaledDecimal("12.345678901", 8), 1234567890n);
  assertEquals(scaledDecimal("5000", 0), 5000n);
  assertEquals(scaledDecimal("-1", 8), null);
  assertEquals(scaledDecimal("1e-7", 8), null);
  assertEquals(scaledDecimal(null, 8), null);
});
