-- RAM Shop R2 Task 10, step 2: switch devnet checkout to the USD-priced
-- five-pack catalog. Apply only after the ram_shop_catalog and ram_shop_prepare
-- Edge functions that understand pricing_mode are deployed: older functions
-- would quote the new packs at their fallback atomic amounts.
--
-- Enables catalog 'devnet-usd-20261210', disables every other catalog version
-- (rows are kept, so orders quoted from them still resolve), sets pricing_mode
-- to 'usd_feed' and caps the quote lifetime at 120 s.
--
-- Rollback (operator SQL, devnet): re-enable 'devnet-seeker-20261004', disable
-- 'devnet-usd-20261210', set pricing_mode = 'fixed_atomic'.

DO $devnet_guard$
DECLARE
    v_is_devnet BOOLEAN := COALESCE(current_setting('chainbound.cluster', true), '') = 'devnet';
    v_catalog_id BIGINT;
    v_priced INTEGER;
BEGIN
    IF NOT v_is_devnet AND to_regclass('public.hub_settings') IS NOT NULL THEN
        EXECUTE 'SELECT EXISTS (SELECT 1 FROM public.hub_settings WHERE cluster = ''devnet'')'
           INTO v_is_devnet;
    END IF;
    IF NOT v_is_devnet THEN
        RAISE NOTICE '20261210120100_ram_shop_usd_catalog_switch skipped: database is not marked as Devnet';
        RETURN;
    END IF;

    SELECT id INTO v_catalog_id FROM public.ram_shop_catalog_versions WHERE version = 'devnet-usd-20261210';
    IF v_catalog_id IS NULL THEN
        RAISE EXCEPTION 'usd_catalog_missing: apply 20261210120000_ram_shop_usd_pricing first';
    END IF;

    -- Every pack is priced in USD and sold for SOL to the treasury.
    SELECT count(*) INTO v_priced
      FROM public.ram_shop_bundles AS bundle
      JOIN public.ram_shop_tender_prices AS price
        ON price.bundle_id = bundle.id AND price.cluster = 'devnet' AND price.tender = 'SOL'
       AND price.enabled AND price.verified_at IS NOT NULL
      JOIN public.ram_shop_treasuries AS treasury
        ON treasury.cluster = 'devnet' AND treasury.owner = price.destination
     WHERE bundle.catalog_version_id = v_catalog_id
       AND bundle.enabled
       AND bundle.usd_price_cents > 0;
    IF v_priced <> 5 THEN
        RAISE EXCEPTION 'usd_catalog_incomplete: % of 5 packs are priced and payable', v_priced;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM public.ram_shop_price_feeds
         WHERE cluster = 'devnet' AND tender = 'SOL' AND enabled
    ) THEN
        RAISE EXCEPTION 'sol_price_feed_missing';
    END IF;

    -- One enabled catalog at a time (ram_shop_one_enabled_catalog_idx): off first.
    UPDATE public.ram_shop_catalog_versions SET enabled = FALSE WHERE enabled AND id <> v_catalog_id;
    UPDATE public.ram_shop_catalog_versions SET enabled = TRUE WHERE id = v_catalog_id;

    UPDATE public.ram_shop_settings
       SET pricing_mode = 'usd_feed',
           quote_ttl_seconds = LEAST(COALESCE(quote_ttl_seconds, 60), 120),
           updated_at = now()
     WHERE singleton;
END
$devnet_guard$;
