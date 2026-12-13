# RAM shop: USD prices paid in SOL

RAM packs are priced in US dollars and paid in SOL. The server converts the dollar price at quote time from Pyth's SOL/USD price, rounds up, and locks that SOL amount on the order. This is R2 handoff Task 10 (decision D4) for the SOL tender. Player-facing presentation is in [RAM_SHOP_PRESENTATION.md](RAM_SHOP_PRESENTATION.md).

**Status (2026-12-10): live on devnet.**
- Both migrations are applied, and each ran its SQL test inside the deploy.
- `ram_shop_catalog` and `ram_shop_prepare` are redeployed with `verify_jwt` on. Before the deploy, the live code matched `HEAD`; afterwards, the deployed bundle matches the repo.
- `ram_shop_confirm`, `ram_shop_status` and `ram_shop_reconcile` aren't redeployed. They don't price anything, so their responses just don't include `usd_price_cents` / `priced_at` yet.

## The packs

| SKU | Price | RAM |
|---|---|---|
| `ram_t1` | $0.99 | 100 |
| `ram_t2` | $4.99 | 525 |
| `ram_t3` | $9.99 | 1,100 |
| `ram_t4` | $19.99 | 2,300 |
| `ram_t5` | $49.99 | 6,250 |

Catalog version `devnet-usd-20261210`. The standard rate is 100 RAM per $1, plus a bonus of none / +5% / +10% / +15% / +25%.

## How a quote is priced

- `ram_shop_settings.pricing_mode`:
  - `fixed_atomic` (the default, and today's behavior) quotes the price row's `atomic_amount`.
  - `usd_feed` quotes the pack's `ram_shop_bundles.usd_price_cents` at a checked price.
- In `usd_feed` the price row still decides which tenders are on sale, and their mint, decimals and destination. Its `atomic_amount` isn't used. The new rows hold a fallback at $50/SOL, which only `fixed_atomic` would ever use.
- Amount, in BigInt: `ceil(usd_cents × 10^decimals × 10^-expo / (price × 100))`. It rounds up, so a quote never undercharges.
- The order stores a snapshot of the reading that set the amount:
  - `usd_price_cents` and `price_source`;
  - `price_feed_id`, `feed_price`, `feed_expo`, `feed_conf` and `feed_publish_time`;
  - `priced_at`.
- A `usd_feed` quote lives for `min(quote_ttl_seconds, 120)` seconds.
- Confirm, status and reconcile never read a price. They verify the payment against the order's stored `payment_atomic_amount` and settle the order by id.
- Catalog: in `usd_feed` mode each pack lists `usd_price_cents` and an indicative SOL amount (`indicative: true`), from one price read per request.
  - If that read fails, the amount is `null` and `price_status` is `price_unavailable`. The card then shows "SOL AT CHECKOUT", and a quote at that moment fails closed.

## Where the price comes from

- Module: `Supabase/functions/_shared/price_feeds.ts`, server-side only.
- `pyth_push`: the Pyth Receiver `PriceUpdateV2` account, read over the shop's RPC at `confirmed`. It needs no API key.
- Pinned in code, so a database row alone can't redirect checkout:
  - the SOL/USD feed id `ef0d8b6f…b56d`;
  - its sponsored price account `7UVimffxr9ow1uXYxsr4LHAcV58mLzhmwaeKvJ1pjLiE`;
  - the account owner, the Pyth Receiver `rec5EKMGg6MxZYaMdyBfgwp4d5rB9T1VQH5pJv5LtFJ`.
- The account must decode as a fully verified update for that feed.
- Read on devnet on 2026-12-10: $57.74, confidence about 3 bps, a fresh update every second.
- `mock_fixed`: a fixed price from the row, for devnet only (a test mint with no market). Nothing uses it yet.

**It fails closed.** In each case below no order is made, and the client gets a 503 `price_unavailable`, which reads "Price unavailable. Try again shortly." The reason is logged.
- A missing or disabled feed row.
- An RPC error.
- The wrong account, owner or feed id.
- A partially verified update.
- A price of zero or less.
- A reading older than `max_age_seconds`, or more than 60 s in the future.
- A confidence wider than `max_conf_bps`.
- A price outside `[min_price, max_price]`.

## Configuration (`ram_shop_price_feeds`, service_role only)

| Field | Devnet SOL |
|---|---|
| `source` | `pyth_push` |
| `max_age_seconds` | 60 |
| `max_conf_bps` | 100 |
| `min_price` / `max_price` | $5 / $5,000 |

Tune these with SQL; no deploy is needed. The bounds are a sanity band, not a peg: widen them if SOL ever leaves it.

## Deploying (devnet; each step needs an OK; done 2026-12-10)

1. Apply migration `20261210120000_ram_shop_usd_pricing.sql`. It adds the columns, the feed table and its SOL row, and the new catalog (disabled). Players see no change.
2. Deploy the `ram_shop_catalog` and `ram_shop_prepare` Edge functions.
   - Optionally deploy `ram_shop_confirm`, `ram_shop_status` and `ram_shop_reconcile` too: their responses then include the order's `usd_price_cents` and `priced_at`.
   - Before redeploying, download each live function and diff it against `HEAD`.
3. Apply migration `20261210120100_ram_shop_usd_catalog_switch.sql`. It enables the five packs, disables the old catalog (its rows stay, so old orders still resolve) and sets `usd_feed`.
   - It refuses to run unless all five packs are priced and pay the treasury, and the SOL feed is on.
4. Check: a signed-in shop shows the five packs with dollar prices, and a quote stores a snapshot.

**Rollback** (devnet operator SQL), in this order:
1. Re-enable `devnet-seeker-20261004` and disable `devnet-usd-20261210`.
2. Set `pricing_mode = 'fixed_atomic'`.

The columns and table can stay.

## Tests

- Deno, from `Supabase/functions`:

  ```
  deno test --no-prompt --allow-read=.. --allow-env=WS_NO_BUFFER_UTIL,WS_NO_UTF_8_VALIDATE,SUPABASE_URL,SUPABASE_SERVICE_ROLE_KEY _shared/price_feeds_test.ts _shared/ram_shop_test.ts
  ```

  - The env names only allow reads; no values are supplied.
  - `price_feeds_test.ts` covers decoding a real devnet account, every fail-closed case, the quote math per decimals, and the snapshot.
  - `ram_shop_test.ts` covers:
    - settlement never reads a price;
    - only the catalog and prepare do;
    - prepare prices before it builds or stores an order;
    - `fixed_atomic` is unchanged.
- SQL: `Supabase/tests/ram_shop_usd_pricing_v1.sql`. It ran with both migrations, each applied twice, in one rolled-back statement on the devnet database. Result: `SQLTEST_OK`.
- Unity: `RamShopCardModelsTests` covers a USD catalog with no price reading, and the "Price unavailable" copy.

## Not covered

- USDC and SKR tenders (handoff Task 11).
- The Hermes adapter (it needs `PYTH_API_KEY`).
- Mainnet rows.
- Moving the payee to the treasury multisig (Task 7, still the DkFm hot wallet on devnet).
- The Terms of Use update for USD pricing (Task 13, legal review).
