-- RAM Shop R2 Task 10 (migrations 20261210120000 and 20261210120100): USD prices, the
-- SOL price feed and the five-pack catalog switch. Run against the Devnet database with
-- both migrations applied. Synthetic profile and order only; the transaction rolls back.
BEGIN;

CREATE FUNCTION pg_temp.expect_check_violation(statement text, label text) RETURNS void
LANGUAGE plpgsql AS $$
BEGIN
    EXECUTE statement;
    RAISE EXCEPTION 'expected a check violation: %', label;
EXCEPTION WHEN check_violation THEN
    NULL;
END $$;

DO $test$
DECLARE
    v_catalog_id BIGINT;
    v_old_catalog_id BIGINT;
    v_treasury TEXT;
    v_rows INTEGER;
    v_profile uuid := gen_random_uuid();
    v_feed public.ram_shop_price_feeds%ROWTYPE;
    v_settings public.ram_shop_settings%ROWTYPE;
    v_mismatch TEXT;
BEGIN
    -- The switch: one enabled catalog, the USD one, priced from the feed.
    SELECT * INTO v_settings FROM public.ram_shop_settings WHERE singleton;
    IF v_settings.pricing_mode <> 'usd_feed' THEN
        RAISE EXCEPTION 'pricing_mode is %, expected usd_feed', v_settings.pricing_mode;
    END IF;
    IF v_settings.quote_ttl_seconds IS NULL OR v_settings.quote_ttl_seconds > 120 THEN
        RAISE EXCEPTION 'quote_ttl_seconds % exceeds 120', v_settings.quote_ttl_seconds;
    END IF;
    IF NOT v_settings.checkout_enabled OR v_settings.checkout_cluster <> 'devnet' THEN
        RAISE EXCEPTION 'checkout changed: enabled %, cluster %', v_settings.checkout_enabled, v_settings.checkout_cluster;
    END IF;
    SELECT id INTO v_catalog_id FROM public.ram_shop_catalog_versions WHERE version = 'devnet-usd-20261210' AND enabled;
    IF v_catalog_id IS NULL THEN RAISE EXCEPTION 'the USD catalog is not the enabled one'; END IF;
    SELECT count(*) INTO v_rows FROM public.ram_shop_catalog_versions WHERE enabled;
    IF v_rows <> 1 THEN RAISE EXCEPTION '% enabled catalogs', v_rows; END IF;

    -- The ladder: 100 RAM per $1 plus none / 5 / 10 / 15 / 25 %, SOL to the treasury,
    -- fallback atomic amounts at $50/SOL.
    SELECT owner INTO v_treasury FROM public.ram_shop_treasuries WHERE cluster = 'devnet';
    SELECT string_agg(format('%s:%s', expected.sku, coalesce(actual.problem, 'missing')), ', ')
      INTO v_mismatch
      FROM (VALUES
              ('ram_t1', 100::BIGINT, 99, 0),
              ('ram_t2', 525::BIGINT, 499, 1),
              ('ram_t3', 1100::BIGINT, 999, 2),
              ('ram_t4', 2300::BIGINT, 1999, 3),
              ('ram_t5', 6250::BIGINT, 4999, 4)
           ) AS expected(sku, ram_amount, usd_price_cents, sort_order)
      LEFT JOIN LATERAL (
          SELECT CASE
                   WHEN bundle.ram_amount <> expected.ram_amount THEN 'ram_amount'
                   WHEN bundle.usd_price_cents IS DISTINCT FROM expected.usd_price_cents THEN 'usd_price_cents'
                   WHEN bundle.sort_order <> expected.sort_order THEN 'sort_order'
                   WHEN NOT bundle.enabled THEN 'disabled'
                   WHEN price.id IS NULL THEN 'no_sol_price'
                   WHEN NOT price.enabled OR price.verified_at IS NULL THEN 'price_not_live'
                   WHEN price.destination <> v_treasury THEN 'not_to_treasury'
                   WHEN price.decimals <> 9 OR price.mint_address IS NOT NULL THEN 'not_sol'
                   WHEN price.atomic_amount <> expected.usd_price_cents::NUMERIC * 200000 THEN 'fallback_amount'
                 END AS problem
            FROM public.ram_shop_bundles AS bundle
            LEFT JOIN public.ram_shop_tender_prices AS price
              ON price.bundle_id = bundle.id AND price.cluster = 'devnet' AND price.tender = 'SOL'
           WHERE bundle.catalog_version_id = v_catalog_id AND bundle.sku = expected.sku
      ) AS actual ON TRUE
     WHERE actual.problem IS NOT NULL OR NOT EXISTS (
           SELECT 1 FROM public.ram_shop_bundles
            WHERE catalog_version_id = v_catalog_id AND sku = expected.sku);
    IF v_mismatch IS NOT NULL THEN RAISE EXCEPTION 'ladder mismatch: %', v_mismatch; END IF;
    SELECT count(*) INTO v_rows FROM public.ram_shop_bundles WHERE catalog_version_id = v_catalog_id;
    IF v_rows <> 5 THEN RAISE EXCEPTION 'the USD catalog has % packs', v_rows; END IF;

    -- The old catalog is off but kept, so its orders still resolve.
    SELECT id INTO v_old_catalog_id FROM public.ram_shop_catalog_versions WHERE version = 'devnet-seeker-20261004';
    IF v_old_catalog_id IS NOT NULL THEN
        SELECT count(*) INTO v_rows FROM public.ram_shop_bundles WHERE catalog_version_id = v_old_catalog_id;
        IF v_rows <> 3 THEN RAISE EXCEPTION 'the old catalog has % packs, expected its 3 kept', v_rows; END IF;
    END IF;

    -- The SOL feed: the pinned Pyth SOL/USD account and the shipped limits.
    SELECT * INTO v_feed FROM public.ram_shop_price_feeds WHERE cluster = 'devnet' AND tender = 'SOL';
    IF v_feed.source IS DISTINCT FROM 'pyth_push'
       OR v_feed.feed_id IS DISTINCT FROM 'ef0d8b6fda2ceba41da15d4095d1da392a0d2f8ed0c6c7bc0f4cfac8c280b56d'
       OR v_feed.account IS DISTINCT FROM '7UVimffxr9ow1uXYxsr4LHAcV58mLzhmwaeKvJ1pjLiE'
       OR v_feed.max_age_seconds <> 60 OR v_feed.max_conf_bps <> 100
       OR v_feed.min_price <> 5 OR v_feed.max_price <> 5000 OR NOT v_feed.enabled THEN
        RAISE EXCEPTION 'SOL feed row is not the pinned one: %', row_to_json(v_feed);
    END IF;

    -- Feeds are server-side only: RLS on, and no client role can read or write them.
    IF NOT (SELECT relrowsecurity FROM pg_class WHERE oid = 'public.ram_shop_price_feeds'::regclass) THEN
        RAISE EXCEPTION 'ram_shop_price_feeds has no RLS';
    END IF;
    IF has_table_privilege('anon', 'public.ram_shop_price_feeds', 'SELECT')
       OR has_table_privilege('authenticated', 'public.ram_shop_price_feeds', 'SELECT')
       OR has_table_privilege('anon', 'public.ram_shop_price_feeds', 'UPDATE')
       OR has_table_privilege('authenticated', 'public.ram_shop_price_feeds', 'INSERT')
       OR NOT has_table_privilege('service_role', 'public.ram_shop_price_feeds', 'SELECT') THEN
        RAISE EXCEPTION 'ram_shop_price_feeds grants are wrong';
    END IF;

    -- Constraints.
    PERFORM pg_temp.expect_check_violation(
        $sql$UPDATE public.ram_shop_settings SET pricing_mode = 'hermes' WHERE singleton$sql$, 'pricing_mode');
    PERFORM pg_temp.expect_check_violation(
        format('UPDATE public.ram_shop_bundles SET usd_price_cents = 0 WHERE catalog_version_id = %s', v_catalog_id),
        'usd_price_cents > 0');
    PERFORM pg_temp.expect_check_violation(
        $sql$INSERT INTO public.ram_shop_price_feeds (cluster, tender, source, mock_price_usd, max_age_seconds, max_conf_bps, min_price, max_price)
             VALUES ('mainnet-beta', 'SKR', 'mock_fixed', 0.01, 60, 200, 0.001, 1)$sql$, 'mock prices are devnet only');
    PERFORM pg_temp.expect_check_violation(
        $sql$INSERT INTO public.ram_shop_price_feeds (cluster, tender, source, max_age_seconds, max_conf_bps, min_price, max_price)
             VALUES ('devnet', 'USDC', 'pyth_push', 60, 100, 0.98, 1.02)$sql$, 'a Pyth feed needs its id and account');
    PERFORM pg_temp.expect_check_violation(
        $sql$INSERT INTO public.ram_shop_price_feeds (cluster, tender, source, mock_price_usd, max_age_seconds, max_conf_bps, min_price, max_price)
             VALUES ('devnet', 'SKR', 'mock_fixed', 0.01, 60, 200, 1, 1)$sql$, 'max_price above min_price');

    -- Order snapshots: all or nothing.
    INSERT INTO public.player_profiles (player_profile_id, platform_origin, last_platform_seen, ram_balance)
    VALUES (v_profile, 'test', 'test', 0);
    INSERT INTO public.ram_purchase_orders (
        player_profile_id, wallet_address, cluster, catalog_version, sku, bundle_name, ram_amount, tender,
        payment_atomic_amount, decimals, destination, reference_address, expected_message_base64,
        expected_message_hash, unsigned_transaction_base64, recent_blockhash, last_valid_block_height,
        estimated_fee_lamports, quote_expires_at,
        usd_price_cents, price_source, price_feed_id, feed_price, feed_expo, feed_conf, feed_publish_time, priced_at
    ) VALUES (
        v_profile, 'wallet-usd', 'devnet', 'devnet-usd-20261210', 'ram_t3', 'Server Rack', 1100, 'SOL',
        173015808, 9, v_treasury, 'reference-usd-1', 'msg', repeat('0', 64), 'tx', 'blockhash', 1, 5000,
        now() + interval '60 seconds',
        999, 'pyth_push', 'ef0d8b6fda2ceba41da15d4095d1da392a0d2f8ed0c6c7bc0f4cfac8c280b56d',
        5774038877, -8, 1699935, now() - interval '9 seconds', now()
    );
    INSERT INTO public.ram_purchase_orders (
        player_profile_id, wallet_address, cluster, catalog_version, sku, bundle_name, ram_amount, tender,
        payment_atomic_amount, decimals, destination, reference_address, expected_message_base64,
        expected_message_hash, unsigned_transaction_base64, recent_blockhash, last_valid_block_height,
        estimated_fee_lamports, quote_expires_at
    ) VALUES (
        v_profile, 'wallet-usd', 'devnet', 'devnet-seeker-20261004', 'ram_20', '500 RAM', 500, 'SOL',
        20000000, 9, v_treasury, 'reference-usd-2', 'msg', repeat('0', 64), 'tx', 'blockhash', 1, 5000,
        now() + interval '60 seconds'
    );
    PERFORM pg_temp.expect_check_violation(
        format($sql$INSERT INTO public.ram_purchase_orders (
            player_profile_id, wallet_address, cluster, catalog_version, sku, bundle_name, ram_amount, tender,
            payment_atomic_amount, decimals, destination, reference_address, expected_message_base64,
            expected_message_hash, unsigned_transaction_base64, recent_blockhash, last_valid_block_height,
            estimated_fee_lamports, quote_expires_at, usd_price_cents, price_source
        ) VALUES (%L, 'wallet-usd', 'devnet', 'devnet-usd-20261210', 'ram_t3', 'Server Rack', 1100, 'SOL',
            173015808, 9, 'treasury', 'reference-usd-3', 'msg', repeat('0', 64), 'tx', 'blockhash', 1, 5000,
            now() + interval '60 seconds', 999, 'pyth_push')$sql$, v_profile),
        'a partial price snapshot');

    -- Orders from before the switch keep no snapshot.
    SELECT count(*) INTO v_rows FROM public.ram_purchase_orders
     WHERE player_profile_id <> v_profile AND (usd_price_cents IS NOT NULL OR priced_at IS NOT NULL);
    IF v_rows <> 0 THEN RAISE EXCEPTION '% older orders gained a snapshot', v_rows; END IF;
END
$test$;

ROLLBACK;
