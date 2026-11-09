import { serve } from "https://deno.land/std@0.177.0/http/server.ts";
import {
  editorMockWalletAllowed,
  JsonMap,
  jsonResponse,
  normalizePlatform,
  readJsonBody,
  requirePost,
  resolveAuthenticatedProfile,
  sha256Hex,
  SOLANA_BASE58_RE,
  str,
  supabaseAdmin,
} from "../_shared/account_helpers.ts";
import {
  buildSiwsMessage,
  isAllowedSiwsDomain,
  parseAllowedSiwsDomains,
  randomSiwsNonce,
  SIWS_STATEMENT,
  SIWS_VERSION,
  siwsUriForDomain,
} from "../_shared/siws.ts";
import { PROOF_MODEL_SIWS } from "../_shared/wallet_proof.ts";

const DEFAULT_CHALLENGE_TTL_SECONDS = 5 * 60;

serve(async (req: Request) => {
  const early = requirePost(req);
  if (early) return early;

  const body = await readJsonBody<JsonMap>(req);
  if (!body) return jsonResponse({ success: false, error: "invalid_json_body" }, 400);

  // Every challenge is a Sign-In With Solana (SIWS) message. With a wallet
  // address the server renders the full text for a plain signMessage (two-step
  // path). Without one (proof_format "siws"), the server returns the SIWS input
  // and the wallet adds its own address in a single solana:signIn / MWA
  // sign_in_payload approval.
  const walletPublicKey = str(body.wallet_public_key) || str(body.wallet_address);
  const walletKnown = walletPublicKey.length > 0;
  if (walletKnown && !SOLANA_BASE58_RE.test(walletPublicKey)) {
    return jsonResponse({ success: false, error: "invalid_wallet_public_key" }, 400);
  }
  if (!walletKnown && str(body.proof_format).toLowerCase() !== "siws") {
    return jsonResponse({ success: false, error: "invalid_wallet_public_key" }, 400);
  }

  const allowedDomains = parseAllowedSiwsDomains(Deno.env.get("CHAINBOUND_SIWS_ALLOWED_DOMAINS"));
  const domain = str(body.domain) || allowedDomains[0];
  if (!isAllowedSiwsDomain(domain, allowedDomains, editorMockWalletAllowed())) {
    return jsonResponse({ success: false, error: "siws_domain_not_allowed" }, 400);
  }

  const supabase = supabaseAdmin();
  // The proof is still bound to the JWT-owned profile. Permit an existing
  // wallet on a different profile through this issuance step so the verified
  // endpoint can return the explicit restore-or-continue conflict instead of
  // leaking or silently resolving a different profile.
  const profile = await resolveAuthenticatedProfile(req, supabase, body, true);
  if (!profile) return jsonResponse({ success: false, error: "authenticated_profile_not_found" }, 401);
  const requestedProfileId = profile.player_profile_id;
  const walletProvider = normalizeWalletProvider(body.wallet_provider);
  const activePlatform = normalizePlatform(body.active_platform_build);
  const cluster = normalizeCluster(str(body.cluster) || str(Deno.env.get("CHAINBOUND_SOLANA_CLUSTER")));
  const ttlSeconds = positiveInt(
    Deno.env.get("CHAINBOUND_WALLET_CHALLENGE_TTL_SECONDS"),
    DEFAULT_CHALLENGE_TTL_SECONDS,
  );
  const issuedAt = new Date();
  const expiresAt = new Date(issuedAt.getTime() + ttlSeconds * 1000);
  const nonce = randomSiwsNonce();
  const siws = {
    domain,
    statement: SIWS_STATEMENT,
    uri: siwsUriForDomain(domain),
    version: SIWS_VERSION,
    chain_id: `solana:${cluster}`,
    nonce,
    issued_at: issuedAt.toISOString(),
    expiration_time: expiresAt.toISOString(),
  };
  // Without a wallet there is no final text yet; store the issued input so the
  // row still records exactly what was offered for signing.
  const message = walletKnown
    ? buildSiwsMessage({
      domain: siws.domain,
      address: walletPublicKey,
      statement: siws.statement,
      uri: siws.uri,
      version: siws.version,
      chainId: siws.chain_id,
      nonce: siws.nonce,
      issuedAt: siws.issued_at,
      expirationTime: siws.expiration_time,
    })
    : JSON.stringify({ ...siws, nonce: undefined });

  try {
    const { data, error } = await supabase
      .from("wallet_auth_challenges")
      .insert({
        player_profile_id: requestedProfileId || null,
        wallet_public_key: walletKnown ? walletPublicKey : null,
        wallet_provider: walletProvider,
        cluster,
        nonce_hash: await sha256Hex(nonce),
        message_hash: await sha256Hex(message),
        message,
        active_platform_build: activePlatform,
        client_version: str(body.client_version) || null,
        device_id_hash: str(body.device_id) ? await sha256Hex(`device:${str(body.device_id)}`) : null,
        expires_at: expiresAt.toISOString(),
        metadata_json: {
          source: "wallet_auth_challenge",
          proof_model: PROOF_MODEL_SIWS,
          siws: { ...siws, nonce: undefined },
        },
      })
      .select("nonce_id")
      .single();

    if (error) throw error;

    return jsonResponse({
      success: true,
      nonce_id: data.nonce_id,
      wallet_public_key: walletKnown ? walletPublicKey : null,
      wallet_provider: walletProvider,
      cluster,
      proof_format: PROOF_MODEL_SIWS,
      message: walletKnown ? message : "",
      siws,
      issued_at: issuedAt.toISOString(),
      expires_at: expiresAt.toISOString(),
    });
  } catch (error) {
    console.error("[wallet_auth_challenge]", error);
    return jsonResponse({ success: false, error: "wallet_auth_challenge_failed" }, 500);
  }
});

function positiveInt(value: unknown, fallback: number): number {
  const parsed = Number(str(value));
  return Number.isInteger(parsed) && parsed > 0 ? parsed : fallback;
}

function normalizeCluster(value: string): string {
  const raw = value.toLowerCase();
  return raw === "mainnet" || raw === "mainnet-beta" ? "mainnet" : raw === "testnet" ? "testnet" : "devnet";
}

function normalizeWalletProvider(value: unknown): string {
  const raw = str(value).toLowerCase();
  switch (raw) {
    case "phantom":
    case "solflare":
    case "seed_vault":
    case "other":
      return raw;
    default:
      return "other";
  }
}
