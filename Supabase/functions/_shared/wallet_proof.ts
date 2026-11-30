// Wallet ownership proof shared by wallet_connect_verified and
// wallet_restore_profile: checks a signed message against its
// wallet_auth_challenges row, then verifies the ed25519 signature. Takes no
// database handle so the rules are testable on their own.

import * as bs58Module from "https://esm.sh/bs58@5.0.0";
import * as naclModule from "https://esm.sh/tweetnacl@1.0.3";
import { checkSiwsMessage, SiwsExpectation } from "./siws.ts";

export const PROOF_MODEL_SIWS = "siws";
export const PROOF_MODEL_LEGACY = "ed25519_message_signature";

export type ChallengeRow = Record<string, unknown>;

export type ChallengeCheck =
  | { ok: true; proofModel: string }
  | { ok: false; error: string; status: number; mark: "" | "rejected" | "expired" };

export async function checkWalletChallenge(
  challenge: ChallengeRow,
  walletPublicKey: string,
  signedMessage: string,
  now: Date,
  hash: (value: string) => Promise<string>,
): Promise<ChallengeCheck> {
  if (text(challenge.verification_status) !== "issued" || challenge.consumed_at) {
    return { ok: false, error: "challenge_already_used", status: 409, mark: "" };
  }
  const expiresAt = new Date(text(challenge.expires_at));
  if (!Number.isFinite(expiresAt.getTime()) || expiresAt.getTime() < now.getTime()) {
    return { ok: false, error: "challenge_expired", status: 401, mark: "expired" };
  }

  // A SIWS challenge issued for the one-approval path has no wallet yet; the
  // signed message names it. Any wallet already on the row must still match.
  const challengeWallet = text(challenge.wallet_public_key);
  if (challengeWallet && challengeWallet !== walletPublicKey) {
    return { ok: false, error: "challenge_wallet_mismatch", status: 401, mark: "rejected" };
  }

  const metadata = (challenge.metadata_json ?? {}) as Record<string, unknown>;
  const proofModel = text(metadata.proof_model) || PROOF_MODEL_LEGACY;
  if (proofModel === PROOF_MODEL_SIWS) {
    const expectation = siwsExpectation(challenge, metadata);
    if (!expectation) return { ok: false, error: "challenge_siws_fields_missing", status: 401, mark: "rejected" };
    const result = await checkSiwsMessage(signedMessage, expectation, walletPublicKey, hash);
    if (!result.ok) return { ok: false, error: result.error, status: 401, mark: "rejected" };
    return { ok: true, proofModel };
  }

  // Challenges issued before SIWS: the client signs the exact stored text.
  if (!challengeWallet) return { ok: false, error: "challenge_wallet_mismatch", status: 401, mark: "rejected" };
  if (text(challenge.message) !== signedMessage || text(challenge.message_hash) !== await hash(signedMessage)) {
    return { ok: false, error: "challenge_message_mismatch", status: 401, mark: "rejected" };
  }
  return { ok: true, proofModel };
}

type SignatureVerificationResult = {
  verified: boolean;
  error: string;
};

export function verifyEd25519Signature(
  walletPublicKey: string,
  message: string,
  signatureText: string,
): SignatureVerificationResult {
  let publicKey: Uint8Array;
  let signature: Uint8Array;

  try {
    publicKey = bs58Decode(walletPublicKey);
  } catch {
    return { verified: false, error: "invalid_wallet_public_key_decode" };
  }

  try {
    signature = decodeSignature(signatureText);
  } catch {
    return { verified: false, error: "invalid_signature_decode" };
  }

  if (publicKey.length !== 32) {
    return { verified: false, error: `invalid_wallet_public_key_length:${publicKey.length}` };
  }
  if (signature.length !== 64) {
    return { verified: false, error: `invalid_signature_length:${signature.length}` };
  }

  const detached = naclDetachedVerify();
  if (!detached) {
    return { verified: false, error: "nacl_detached_verify_unavailable" };
  }

  try {
    const verified = detached(new TextEncoder().encode(message), signature, publicKey);
    return { verified, error: verified ? "" : "invalid_wallet_signature" };
  } catch {
    return { verified: false, error: "nacl_detached_verify_failed" };
  }
}

function decodeSignature(value: string): Uint8Array {
  try {
    const bytes = Uint8Array.from(atob(value), (c) => c.charCodeAt(0));
    if (bytes.length === 64) return bytes;
  } catch {
    // Try base58 below.
  }

  try {
    const bytes = bs58Decode(value);
    if (bytes.length === 64) return bytes;
  } catch {
    // Fall through.
  }

  throw new Error("signature decode unavailable");
}

function bs58Decode(value: string): Uint8Array {
  const moduleShape = bs58Module as unknown as {
    decode?: (input: string) => Uint8Array;
    default?: { decode?: (input: string) => Uint8Array };
  };
  const decode = moduleShape.decode ?? moduleShape.default?.decode;
  if (!decode) throw new Error("bs58 decode unavailable");
  return decode(value);
}

function naclDetachedVerify(): ((message: Uint8Array, signature: Uint8Array, publicKey: Uint8Array) => boolean) | null {
  const moduleShape = naclModule as unknown as {
    sign?: { detached?: { verify?: (message: Uint8Array, signature: Uint8Array, publicKey: Uint8Array) => boolean } };
    default?: {
      sign?: { detached?: { verify?: (message: Uint8Array, signature: Uint8Array, publicKey: Uint8Array) => boolean } };
    };
  };
  return moduleShape.sign?.detached?.verify ?? moduleShape.default?.sign?.detached?.verify ?? null;
}

function siwsExpectation(challenge: ChallengeRow, metadata: Record<string, unknown>): SiwsExpectation | null {
  const siws = (metadata.siws ?? null) as Record<string, unknown> | null;
  if (!siws) return null;
  const expectation: SiwsExpectation = {
    domain: text(siws.domain),
    statement: text(siws.statement),
    uri: text(siws.uri),
    version: text(siws.version),
    chainId: text(siws.chain_id),
    nonceHash: text(challenge.nonce_hash),
    issuedAt: text(siws.issued_at),
    expirationTime: text(siws.expiration_time),
    address: text(challenge.wallet_public_key) || undefined,
  };
  const required = [
    expectation.domain,
    expectation.uri,
    expectation.version,
    expectation.chainId,
    expectation.nonceHash,
    expectation.issuedAt,
    expectation.expirationTime,
  ];
  return required.every(Boolean) ? expectation : null;
}

function text(value: unknown): string {
  return typeof value === "string" ? value.trim() : value == null ? "" : String(value).trim();
}
