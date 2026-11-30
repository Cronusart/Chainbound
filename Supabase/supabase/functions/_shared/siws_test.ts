import { assert, assertEquals } from "https://deno.land/std@0.224.0/assert/mod.ts";
import * as bs58Module from "https://esm.sh/bs58@5.0.0";
import * as naclModule from "https://esm.sh/tweetnacl@1.0.3";
import {
  buildSiwsMessage,
  isAllowedSiwsDomain,
  parseSiwsMessage,
  randomSiwsNonce,
  SIWS_STATEMENT,
  SiwsFields,
  siwsUriForDomain,
} from "./siws.ts";
import { ChallengeRow, checkWalletChallenge, PROOF_MODEL_SIWS, verifyEd25519Signature } from "./wallet_proof.ts";

// esm.sh serves these CommonJS packages behind `default`, as wallet_proof.ts expects.
type SignKeyPair = { publicKey: Uint8Array; secretKey: Uint8Array };
const nacl = ((naclModule as unknown as { default?: unknown }).default ?? naclModule) as {
  sign: { keyPair(): SignKeyPair; detached(message: Uint8Array, secretKey: Uint8Array): Uint8Array };
};
const bs58 = ((bs58Module as unknown as { default?: unknown }).default ?? bs58Module) as {
  encode(bytes: Uint8Array): string;
};

const DOMAIN = "chainbound-pub.chainboundsolana.workers.dev";
const NOW = new Date("2026-10-26T12:00:00.000Z");
const ISSUED_AT = "2026-10-26T11:59:00.000Z";
const EXPIRES_AT = "2026-10-26T12:04:00.000Z";

async function sha256Hex(value: string): Promise<string> {
  const hash = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(value));
  return Array.from(new Uint8Array(hash)).map((b) => b.toString(16).padStart(2, "0")).join("");
}

function wallet() {
  const keys = nacl.sign.keyPair();
  return { keys, address: bs58.encode(keys.publicKey) };
}

function sign(keys: SignKeyPair, message: string): string {
  const signature = nacl.sign.detached(new TextEncoder().encode(message), keys.secretKey);
  return btoa(String.fromCharCode(...signature));
}

function issuedFields(nonce: string, address: string): SiwsFields {
  return {
    domain: DOMAIN,
    address,
    statement: SIWS_STATEMENT,
    uri: siwsUriForDomain(DOMAIN),
    version: "1",
    chainId: "solana:devnet",
    nonce,
    issuedAt: ISSUED_AT,
    expirationTime: EXPIRES_AT,
  };
}

/** Mirrors the row wallet_auth_challenge inserts. */
async function challengeRow(nonce: string, walletPublicKey: string | null): Promise<ChallengeRow> {
  return {
    nonce_id: crypto.randomUUID(),
    wallet_public_key: walletPublicKey,
    nonce_hash: await sha256Hex(nonce),
    message: "",
    message_hash: "",
    expires_at: EXPIRES_AT,
    consumed_at: null,
    verification_status: "issued",
    metadata_json: {
      proof_model: PROOF_MODEL_SIWS,
      siws: {
        domain: DOMAIN,
        statement: SIWS_STATEMENT,
        uri: siwsUriForDomain(DOMAIN),
        version: "1",
        chain_id: "solana:devnet",
        issued_at: ISSUED_AT,
        expiration_time: EXPIRES_AT,
      },
    },
  };
}

Deno.test("SIWS text matches the wallet-standard reference layout", () => {
  const text = buildSiwsMessage(issuedFields("abc123def456", "9xQeWvG816bUx9EPjHmaT23yvVM2ZWbrrpZb9PusVFin"));
  assertEquals(
    text,
    [
      `${DOMAIN} wants you to sign in with your Solana account:`,
      "9xQeWvG816bUx9EPjHmaT23yvVM2ZWbrrpZb9PusVFin",
      "",
      SIWS_STATEMENT,
      "",
      `URI: https://${DOMAIN}`,
      "Version: 1",
      "Chain ID: solana:devnet",
      "Nonce: abc123def456",
      `Issued At: ${ISSUED_AT}`,
      `Expiration Time: ${EXPIRES_AT}`,
    ].join("\n"),
  );
});

Deno.test("SIWS parse round-trips builder output, with and without optional parts", () => {
  const { address } = wallet();
  const full = issuedFields(randomSiwsNonce(), address);
  assertEquals(parseSiwsMessage(buildSiwsMessage(full)), full);

  const bare = { domain: DOMAIN, address };
  assertEquals(parseSiwsMessage(buildSiwsMessage(bare)), bare);

  const noStatement = { ...full, statement: undefined };
  const parsed = parseSiwsMessage(buildSiwsMessage(noStatement));
  assertEquals(parsed?.statement, undefined);
  assertEquals(parsed?.nonce, full.nonce);

  const withResources = { ...full, resources: ["https://example.com/a", "https://example.com/b"] };
  assertEquals(parseSiwsMessage(buildSiwsMessage(withResources)), withResources);
});

Deno.test("SIWS parse rejects malformed text", () => {
  const { address } = wallet();
  const valid = buildSiwsMessage(issuedFields(randomSiwsNonce(), address));
  const cases = [
    "",
    valid.replace(" wants you to sign in with your Solana account:", " wants you to log in:"),
    valid.replace(address, "not-an-address"),
    valid + "\nExtra: line",
    valid.replace("Version: 1", "Version:"),
    valid.replace("\n\nURI:", "\nURI:"),
    // Out of order fields.
    valid.replace("Version: 1\nChain ID: solana:devnet", "Chain ID: solana:devnet\nVersion: 1"),
    valid.replace(/\n/g, "\r\n"),
  ];
  for (const text of cases) assertEquals(parseSiwsMessage(text), null, text);
});

Deno.test("one-approval SIWS challenge accepts the wallet's signed message and signature", async () => {
  const { keys, address } = wallet();
  const nonce = randomSiwsNonce();
  const row = await challengeRow(nonce, null);
  const message = buildSiwsMessage(issuedFields(nonce, address));

  const check = await checkWalletChallenge(row, address, message, NOW, sha256Hex);
  assert(check.ok, JSON.stringify(check));
  assert(verifyEd25519Signature(address, message, sign(keys, message)).verified);
});

Deno.test("two-step SIWS challenge accepts the server-rendered text for its wallet", async () => {
  const { keys, address } = wallet();
  const nonce = randomSiwsNonce();
  const message = buildSiwsMessage(issuedFields(nonce, address));
  const row = { ...await challengeRow(nonce, address), message, message_hash: await sha256Hex(message) };

  assert((await checkWalletChallenge(row, address, message, NOW, sha256Hex)).ok);
  assert(verifyEd25519Signature(address, message, sign(keys, message)).verified);
});

Deno.test("each tampered SIWS field is rejected", async () => {
  const { address } = wallet();
  const nonce = randomSiwsNonce();
  const row = await challengeRow(nonce, null);
  const base = issuedFields(nonce, address);
  const tampered: Array<[Partial<SiwsFields>, string]> = [
    [{ domain: "evil.example" }, "siws_domain_mismatch"],
    [{ statement: "Approve everything" }, "siws_statement_mismatch"],
    [{ uri: "https://evil.example" }, "siws_uri_mismatch"],
    [{ version: "2" }, "siws_version_mismatch"],
    [{ chainId: "solana:mainnet" }, "siws_chain_mismatch"],
    [{ nonce: randomSiwsNonce() }, "siws_nonce_mismatch"],
    [{ issuedAt: "2026-10-26T11:00:00.000Z" }, "siws_issued_at_mismatch"],
    [{ expirationTime: "2026-10-27T12:04:00.000Z" }, "siws_expiration_mismatch"],
    [{ requestId: "extra" }, "siws_unexpected_field"],
    [{ resources: ["https://evil.example"] }, "siws_unexpected_field"],
  ];
  for (const [change, error] of tampered) {
    const check = await checkWalletChallenge(row, address, buildSiwsMessage({ ...base, ...change }), NOW, sha256Hex);
    assertEquals(check.ok ? "ok" : check.error, error, JSON.stringify(change));
  }
});

Deno.test("signed address must equal the submitted key and any key on the row", async () => {
  const signer = wallet();
  const other = wallet();
  const nonce = randomSiwsNonce();
  const message = buildSiwsMessage(issuedFields(nonce, signer.address));

  const open = await checkWalletChallenge(await challengeRow(nonce, null), other.address, message, NOW, sha256Hex);
  assertEquals(open.ok ? "ok" : open.error, "siws_address_mismatch");

  const bound = await checkWalletChallenge(
    await challengeRow(nonce, other.address),
    signer.address,
    message,
    NOW,
    sha256Hex,
  );
  assertEquals(bound.ok ? "ok" : bound.error, "challenge_wallet_mismatch");
});

Deno.test("signature from another key or over other text fails ed25519 verification", () => {
  const signer = wallet();
  const other = wallet();
  const message = buildSiwsMessage(issuedFields(randomSiwsNonce(), signer.address));

  assertEquals(
    verifyEd25519Signature(signer.address, message, sign(other.keys, message)).error,
    "invalid_wallet_signature",
  );
  assertEquals(
    verifyEd25519Signature(signer.address, message, sign(signer.keys, message + " ")).error,
    "invalid_wallet_signature",
  );
  assertEquals(verifyEd25519Signature(signer.address, message, "AAAA").verified, false);
});

Deno.test("used and expired challenges are refused before the message is read", async () => {
  const { address } = wallet();
  const nonce = randomSiwsNonce();
  const message = buildSiwsMessage(issuedFields(nonce, address));
  const row = await challengeRow(nonce, null);

  const consumed = await checkWalletChallenge(
    { ...row, consumed_at: NOW.toISOString(), verification_status: "consumed" },
    address,
    message,
    NOW,
    sha256Hex,
  );
  assertEquals(consumed.ok ? "ok" : [consumed.error, consumed.status], ["challenge_already_used", 409]);

  const rejected = await checkWalletChallenge(
    { ...row, verification_status: "rejected" },
    address,
    message,
    NOW,
    sha256Hex,
  );
  assertEquals(rejected.ok ? "ok" : rejected.error, "challenge_already_used");

  const late = new Date(Date.parse(EXPIRES_AT) + 1000);
  const expired = await checkWalletChallenge(row, address, message, late, sha256Hex);
  assertEquals(expired.ok ? "ok" : [expired.error, expired.mark], ["challenge_expired", "expired"]);
});

Deno.test("pre-SIWS challenges still require the exact stored text", async () => {
  const { address } = wallet();
  const message = `Chainbound wallet login\nWallet: ${address}\nNonce: abc`;
  const row: ChallengeRow = {
    wallet_public_key: address,
    message,
    message_hash: await sha256Hex(message),
    expires_at: EXPIRES_AT,
    consumed_at: null,
    verification_status: "issued",
    metadata_json: { proof_model: "ed25519_message_signature" },
  };
  assert((await checkWalletChallenge(row, address, message, NOW, sha256Hex)).ok);
  const changed = await checkWalletChallenge(row, address, message + "!", NOW, sha256Hex);
  assertEquals(changed.ok ? "ok" : changed.error, "challenge_message_mismatch");
  const unbound = await checkWalletChallenge({ ...row, wallet_public_key: null }, address, message, NOW, sha256Hex);
  assertEquals(unbound.ok ? "ok" : unbound.error, "challenge_wallet_mismatch");
});

Deno.test("SIWS domains come from the allowlist; localhost only for the Editor bridge", () => {
  const allow = [DOMAIN];
  assert(isAllowedSiwsDomain(DOMAIN, allow, false));
  assert(!isAllowedSiwsDomain("evil.example", allow, false));
  assert(!isAllowedSiwsDomain("localhost:51234", allow, false));
  assert(isAllowedSiwsDomain("localhost:51234", allow, true));
  assert(!isAllowedSiwsDomain("localhost.evil.example", allow, true));
  assertEquals(siwsUriForDomain("localhost:51234"), "http://localhost:51234");
});

Deno.test("SIWS nonces are alphanumeric and unique", () => {
  const a = randomSiwsNonce();
  assert(/^[0-9a-f]{32}$/.test(a));
  assert(a !== randomSiwsNonce());
});
