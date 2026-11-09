-- Sign-In With Solana (SIWS) challenges.
-- A one-approval SIWS challenge is issued before the client knows which wallet
-- will answer it: the wallet fills in its own address when it builds the
-- message. Such rows carry a NULL wallet_public_key until wallet_connect_verified
-- or wallet_restore_profile consumes them and records the proven address.
-- Every other row, and every consumed row, still needs a non-empty wallet.

ALTER TABLE public.wallet_auth_challenges
    ALTER COLUMN wallet_public_key DROP NOT NULL;

ALTER TABLE public.wallet_auth_challenges
    DROP CONSTRAINT IF EXISTS wallet_auth_challenge_wallet_nonempty;

ALTER TABLE public.wallet_auth_challenges
    ADD CONSTRAINT wallet_auth_challenge_wallet_nonempty CHECK (
        (wallet_public_key IS NOT NULL AND length(trim(wallet_public_key)) > 0)
        OR (
            wallet_public_key IS NULL
            AND consumed_at IS NULL
            AND verification_status <> 'consumed'
            AND metadata_json->>'proof_model' = 'siws'
        )
    );
