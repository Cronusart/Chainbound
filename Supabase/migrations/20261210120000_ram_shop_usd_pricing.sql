-- RAM Shop R2 Task 10 (decision D4), SOL tender: USD bundle prices paid in SOL,
-- converted at quote time from a server-side Pyth price, plus the store-style
-- five-pack ladder (100 RAM per $1, bonuses none / +5% / +10% / +15% / +25%).
--
-- This migration only adds. Nothing changes for players until
-- 20261210120100_ram_shop_usd_catalog_switch enables the new catalog and sets
-- pricing_mode = 'usd_feed'; apply that one after the Edge functions that read
-- these columns are deployed.
--
-- * ram_shop_settings.pricing_mode: 'fixed_atomic' (default, today) quotes the
--   price row's atomic_amount. 'usd_feed' quotes ceil(usd_price_cents converted
--   at the feed price), rounding up; the price row still decides which tenders
--   are on sale and their mint, decimals, program and destination, but its
--   atomic_amount is not used.
-- * ram_shop_bundles.usd_price_cents: the bundle's USD price. NULL means the
--   bundle can't be sold in 'usd_feed' mode.
-- * ram_shop_price_feeds: one feed per cluster and tender, service_role only.
--   The Edge function also pins the SOL feed id, its price account and the Pyth
--   Receiver owner in code, so a row can't point checkout at another price.
--   Missing, stale, low-confidence or out-of-bounds prices fail closed: no order.
-- * ram_purchase_orders snapshot columns: the USD price and the feed reading a
--   'usd_feed' quote locked. Confirm, status and reconcile settle against the
--   order's stored payment_atomic_amount and never read a price.

ALTER TABLE public.ram_shop_settings
    ADD COLUMN IF NOT EXISTS pricing_mode TEXT NOT NULL DEFAULT 'fixed_atomic';

DO $pricing_mode_check$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
         WHERE conname = 'ram_shop_settings_pricing_mode_check'
           AND conrelid = 'public.ram_shop_settings'::regclass
    ) THEN
        ALTER TABLE public.ram_shop_settings
            ADD CONSTRAINT ram_shop_settings_pricing_mode_check
            CHECK (pricing_mode IN ('fixed_atomic', 'usd_feed'));
    END IF;
END
$pricing_mode_check$;

ALTER TABLE public.ram_shop_bundles
    ADD COLUMN IF NOT EXISTS usd_price_cents INTEGER NULL;

DO $usd_price_check$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
         WHERE conname = 'ram_shop_bundles_usd_price_cents_check'
           AND conrelid = 'public.ram_shop_bundles'::regclass
    ) THEN
        ALTER TABLE public.ram_shop_bundles
            ADD CONSTRAINT ram_shop_bundles_usd_price_cents_check
            CHECK (usd_price_cents IS NULL OR usd_price_cents > 0);
    END IF;
END
$usd_price_check$;

CREATE TABLE IF NOT EXISTS public.ram_shop_price_feeds (
    cluster TEXT NOT NULL CHECK (cluster IN ('devnet', 'mainnet-beta')),
    tender TEXT NOT NULL CHECK (tender IN ('SOL', 'USDC', 'SKR')),
    -- 'pyth_push': a Pyth Receiver PriceUpdateV2 account read over RPC (no API key).
    -- 'mock_fixed': a fixed test price, devnet only (for a test mint with no market).
    source TEXT NOT NULL CHECK (source IN ('pyth_push', 'mock_fixed')),
    feed_id TEXT NULL CHECK (feed_id IS NULL OR feed_id ~ '^[0-9a-f]{64}$'),
    account TEXT NULL CHECK (account IS NULL OR account ~ '^[1-9A-HJ-NP-Za-km-z]{32,44}$'),
    mock_price_usd NUMERIC NULL CHECK (mock_price_usd IS NULL OR mock_price_usd > 0),
    max_age_seconds INTEGER NOT NULL CHECK (max_age_seconds BETWEEN 1 AND 600),
    max_conf_bps INTEGER NOT NULL CHECK (max_conf_bps BETWEEN 1 AND 1000),
    -- USD per whole token; a reading outside [min_price, max_price] fails closed.
    min_price NUMERIC NOT NULL CHECK (min_price > 0),
    max_price NUMERIC NOT NULL,
    enabled BOOLEAN NOT NULL DEFAULT FALSE,
    notes TEXT NOT NULL DEFAULT '',
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (cluster, tender),
    CONSTRAINT ram_shop_price_feeds_bounds_check CHECK (max_price > min_price),
    CONSTRAINT ram_shop_price_feeds_pyth_check CHECK (
        source <> 'pyth_push' OR (feed_id IS NOT NULL AND account IS NOT NULL AND mock_price_usd IS NULL)
    ),
    CONSTRAINT ram_shop_price_feeds_mock_check CHECK (
        source <> 'mock_fixed' OR (cluster = 'devnet' AND mock_price_usd IS NOT NULL)
    )
);

ALTER TABLE public.ram_shop_price_feeds ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.ram_shop_price_feeds FROM PUBLIC, anon, authenticated;
GRANT SELECT ON TABLE public.ram_shop_price_feeds TO service_role;

ALTER TABLE public.ram_purchase_orders
    ADD COLUMN IF NOT EXISTS usd_price_cents INTEGER NULL,
    ADD COLUMN IF NOT EXISTS price_source TEXT NULL,
    ADD COLUMN IF NOT EXISTS price_feed_id TEXT NULL,
    ADD COLUMN IF NOT EXISTS feed_price NUMERIC(20, 0) NULL,
    ADD COLUMN IF NOT EXISTS feed_expo INTEGER NULL,
    ADD COLUMN IF NOT EXISTS feed_conf NUMERIC(20, 0) NULL,
    ADD COLUMN IF NOT EXISTS feed_publish_time TIMESTAMPTZ NULL,
    ADD COLUMN IF NOT EXISTS priced_at TIMESTAMPTZ NULL;

-- A snapshot is all or nothing: a 'fixed_atomic' order has none of it, a
-- 'usd_feed' order has all of it (a mock price has no feed id).
DO $price_snapshot_check$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
         WHERE conname = 'ram_purchase_orders_price_snapshot_check'
           AND conrelid = 'public.ram_purchase_orders'::regclass
    ) THEN
        ALTER TABLE public.ram_purchase_orders
            ADD CONSTRAINT ram_purchase_orders_price_snapshot_check CHECK (
                (usd_price_cents IS NULL AND price_source IS NULL AND price_feed_id IS NULL
                 AND feed_price IS NULL AND feed_expo IS NULL AND feed_conf IS NULL
                 AND feed_publish_time IS NULL AND priced_at IS NULL)
                OR
                (usd_price_cents > 0
                 AND price_source IN ('pyth_push', 'mock_fixed')
                 AND (price_feed_id IS NOT NULL OR price_source = 'mock_fixed')
                 AND feed_price > 0 AND feed_expo IS NOT NULL AND feed_conf >= 0
                 AND feed_publish_time IS NOT NULL AND priced_at IS NOT NULL)
            );
    END IF;
END
$price_snapshot_check$;

-- Devnet data: the SOL feed and the five-pack catalog, inserted DISABLED (the
-- switch migration enables it). Same Devnet marker rule as
-- 20261004045000_devnet_seeker_ram_shop_catalog: chainbound.cluster = 'devnet'
-- in the applying session, or public.hub_settings.cluster = 'devnet'.
DO $devnet_guard$
DECLARE
    v_is_devnet BOOLEAN := COALESCE(current_setting('chainbound.cluster', true), '') = 'devnet';
    v_treasury TEXT;
BEGIN
    IF NOT v_is_devnet AND to_regclass('public.hub_settings') IS NOT NULL THEN
        EXECUTE 'SELECT EXISTS (SELECT 1 FROM public.hub_settings WHERE cluster = ''devnet'')'
           INTO v_is_devnet;
    END IF;
    IF NOT v_is_devnet THEN
        RAISE NOTICE '20261210120000_ram_shop_usd_pricing seed skipped: database is not marked as Devnet';
        RETURN;
    END IF;

    SELECT owner INTO v_treasury FROM public.ram_shop_treasuries WHERE cluster = 'devnet';
    IF v_treasury IS NULL THEN
        RAISE EXCEPTION 'ram_shop_treasury_missing: seed 20261028120400_ram_shop_treasury_owner first';
    END IF;

    -- Pyth SOL/USD (feed ef0d8b6f...b56d), its sponsored shard-0 PriceUpdateV2
    -- account, owned by the Pyth Receiver rec5EKMGg6MxZYaMdyBfgwp4d5rB9T1VQH5pJv5LtFJ.
    -- Read on devnet 2026-12-10: fully verified, published every second,
    -- confidence about 3 bps. Limits: 60 s old at most, 100 bps, $5 to $5,000.
    INSERT INTO public.ram_shop_price_feeds (
        cluster, tender, source, feed_id, account, max_age_seconds, max_conf_bps,
        min_price, max_price, enabled, notes
    ) VALUES (
        'devnet', 'SOL', 'pyth_push',
        'ef0d8b6fda2ceba41da15d4095d1da392a0d2f8ed0c6c7bc0f4cfac8c280b56d',
        '7UVimffxr9ow1uXYxsr4LHAcV58mLzhmwaeKvJ1pjLiE',
        60, 100, 5, 5000, TRUE,
        'Pyth SOL/USD sponsored price account (shard 0), read over the shop RPC.'
    )
    ON CONFLICT (cluster, tender) DO NOTHING;

    INSERT INTO public.ram_shop_catalog_versions (version, enabled)
    VALUES ('devnet-usd-20261210', FALSE)
    ON CONFLICT (version) DO NOTHING;

    -- 100 RAM per $1 (prices rounded up to whole dollars) plus the bonus.
    INSERT INTO public.ram_shop_bundles (
        catalog_version_id, sku, display_name, ram_amount, sort_order, enabled, usd_price_cents
    )
    SELECT catalog.id, bundle.sku, bundle.display_name, bundle.ram_amount, bundle.sort_order, TRUE, bundle.usd_price_cents
    FROM public.ram_shop_catalog_versions AS catalog
    CROSS JOIN (
        VALUES
            ('ram_t1', 'Quick Cache', 100::BIGINT, 0, 99),
            ('ram_t2', 'Power Pack', 525::BIGINT, 1, 499),
            ('ram_t3', 'Server Rack', 1100::BIGINT, 2, 999),
            ('ram_t4', 'Mega Stack', 2300::BIGINT, 3, 1999),
            ('ram_t5', 'Server Tower', 6250::BIGINT, 4, 4999)
    ) AS bundle(sku, display_name, ram_amount, sort_order, usd_price_cents)
    WHERE catalog.version = 'devnet-usd-20261210'
    ON CONFLICT (catalog_version_id, sku) DO NOTHING;

    -- SOL to the devnet treasury. In 'usd_feed' mode the quote comes from the
    -- feed; atomic_amount is a fallback that only 'fixed_atomic' would use, set
    -- at $50/SOL (below the market, so a fallback can't undercharge).
    INSERT INTO public.ram_shop_tender_prices (
        bundle_id, cluster, tender, atomic_amount, mint_address, decimals,
        token_program, destination, enabled, verified_at
    )
    SELECT bundle.id, 'devnet', 'SOL', bundle.usd_price_cents::NUMERIC * 200000, NULL, 9,
           NULL, v_treasury, TRUE, now()
    FROM public.ram_shop_bundles AS bundle
    JOIN public.ram_shop_catalog_versions AS catalog
        ON catalog.id = bundle.catalog_version_id
    WHERE catalog.version = 'devnet-usd-20261210'
    ON CONFLICT (bundle_id, cluster, tender) DO NOTHING;
END
$devnet_guard$;
