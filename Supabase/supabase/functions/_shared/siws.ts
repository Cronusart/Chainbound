// Sign-In With Solana (SIWS) message format.
//
// The text layout matches createSignInMessageText in @solana/wallet-standard-util,
// which Phantom, Solflare, Backpack and the Mobile Wallet Adapter clients use to
// build the message a wallet signs for `solana:signIn` / MWA `sign_in_payload`.
// The wallet builds the text itself, so verifiers parse it and compare every
// field with the issued challenge instead of comparing against a stored string.

export const SIWS_VERSION = "1";
export const SIWS_DEFAULT_CHAIN_ID = "solana:devnet";
export const SIWS_STATEMENT = "Sign in to Chainbound. This proves you own this wallet and costs nothing.";
export const SIWS_DEFAULT_ALLOWED_DOMAINS = ["chainbound-pub.chainboundsolana.workers.dev"];

const HEADER_SUFFIX = " wants you to sign in with your Solana account:";
const SOLANA_ADDRESS_RE = /^[1-9A-HJ-NP-Za-km-z]{32,44}$/;
const NONCE_RE = /^[A-Za-z0-9]{8,}$/;
const DOMAIN_RE = /^[A-Za-z0-9.-]+(:[0-9]{1,5})?$/;

// Field lines in the exact order the reference builder emits them.
const FIELD_ORDER: Array<[keyof SiwsFields, string]> = [
  ["uri", "URI: "],
  ["version", "Version: "],
  ["chainId", "Chain ID: "],
  ["nonce", "Nonce: "],
  ["issuedAt", "Issued At: "],
  ["expirationTime", "Expiration Time: "],
  ["notBefore", "Not Before: "],
  ["requestId", "Request ID: "],
];
const RESOURCES_LINE = "Resources:";

export type SiwsFields = {
  domain: string;
  address?: string;
  statement?: string;
  uri?: string;
  version?: string;
  chainId?: string;
  nonce?: string;
  issuedAt?: string;
  expirationTime?: string;
  notBefore?: string;
  requestId?: string;
  resources?: string[];
};

/** The challenge values the server issued and stored for one nonce. */
export type SiwsExpectation = {
  domain: string;
  statement: string;
  uri: string;
  version: string;
  chainId: string;
  nonceHash: string;
  issuedAt: string;
  expirationTime: string;
  /** Set when the challenge was issued for a known wallet (two-step path). */
  address?: string;
};

export type SiwsCheck = { ok: true; fields: SiwsFields } | { ok: false; error: string };

export function buildSiwsMessage(fields: SiwsFields): string {
  let message = `${fields.domain}${HEADER_SUFFIX}\n${fields.address ?? ""}`;
  if (fields.statement) message += `\n\n${fields.statement}`;

  const lines: string[] = [];
  for (const [key, prefix] of FIELD_ORDER) {
    const value = fields[key];
    if (typeof value === "string" && value) lines.push(`${prefix}${value}`);
  }
  if (fields.resources && fields.resources.length > 0) {
    lines.push(RESOURCES_LINE);
    for (const resource of fields.resources) lines.push(`- ${resource}`);
  }
  if (lines.length > 0) message += `\n\n${lines.join("\n")}`;
  return message;
}

/** Strict parse: any line the reference builder would not emit is an error. */
export function parseSiwsMessage(text: string): SiwsFields | null {
  if (!text || text.includes("\r")) return null;
  const lines = text.split("\n");

  const header = lines[0];
  if (!header.endsWith(HEADER_SUFFIX)) return null;
  const domain = header.slice(0, header.length - HEADER_SUFFIX.length);
  if (!DOMAIN_RE.test(domain)) return null;

  const address = lines[1] ?? "";
  if (!SOLANA_ADDRESS_RE.test(address)) return null;

  const fields: SiwsFields = { domain, address };
  let index = 2;
  if (index === lines.length) return fields;
  if (lines[index] !== "") return null;
  index++;

  // A statement is one line that is not a field line, followed by a blank line
  // when fields follow it.
  if (index < lines.length && !isFieldLine(lines[index])) {
    if (!lines[index]) return null;
    fields.statement = lines[index];
    index++;
    if (index === lines.length) return fields;
    if (lines[index] !== "") return null;
    index++;
  }

  let order = 0;
  while (index < lines.length) {
    const line = lines[index];
    if (line === RESOURCES_LINE) {
      index++;
      const resources: string[] = [];
      while (index < lines.length && lines[index].startsWith("- ")) {
        resources.push(lines[index].slice(2));
        index++;
      }
      if (resources.length === 0 || index !== lines.length) return null;
      fields.resources = resources;
      return fields;
    }

    let matched = false;
    while (order < FIELD_ORDER.length) {
      const [key, prefix] = FIELD_ORDER[order];
      order++;
      if (line.startsWith(prefix)) {
        const value = line.slice(prefix.length);
        if (!value) return null;
        (fields as Record<string, unknown>)[key] = value;
        matched = true;
        break;
      }
    }
    if (!matched) return null;
    index++;
  }
  return fields;
}

/** Parses the signed text and checks every field against the issued challenge. */
export async function checkSiwsMessage(
  signedMessage: string,
  expected: SiwsExpectation,
  walletPublicKey: string,
  hashNonce: (nonce: string) => Promise<string>,
): Promise<SiwsCheck> {
  const fields = parseSiwsMessage(signedMessage);
  if (!fields) return { ok: false, error: "siws_message_malformed" };

  if (fields.address !== walletPublicKey) return { ok: false, error: "siws_address_mismatch" };
  if (expected.address && expected.address !== walletPublicKey) {
    return { ok: false, error: "challenge_wallet_mismatch" };
  }
  if (fields.domain !== expected.domain) return { ok: false, error: "siws_domain_mismatch" };
  if ((fields.statement ?? "") !== expected.statement) return { ok: false, error: "siws_statement_mismatch" };
  if ((fields.uri ?? "") !== expected.uri) return { ok: false, error: "siws_uri_mismatch" };
  if ((fields.version ?? "") !== expected.version) return { ok: false, error: "siws_version_mismatch" };
  if ((fields.chainId ?? "") !== expected.chainId) return { ok: false, error: "siws_chain_mismatch" };
  if (!fields.nonce || !NONCE_RE.test(fields.nonce) || await hashNonce(fields.nonce) !== expected.nonceHash) {
    return { ok: false, error: "siws_nonce_mismatch" };
  }
  if (!sameInstant(fields.issuedAt, expected.issuedAt)) return { ok: false, error: "siws_issued_at_mismatch" };
  if (!sameInstant(fields.expirationTime, expected.expirationTime)) {
    return { ok: false, error: "siws_expiration_mismatch" };
  }
  // The server never issues these, so a message carrying them was not built
  // from this challenge.
  if (fields.notBefore || fields.requestId || fields.resources) {
    return { ok: false, error: "siws_unexpected_field" };
  }
  return { ok: true, fields };
}

/** Domains a SIWS challenge may name. Localhost is only for the Editor bridge. */
export function isAllowedSiwsDomain(domain: string, allowList: string[], allowLocalhost: boolean): boolean {
  if (!DOMAIN_RE.test(domain)) return false;
  const lower = domain.toLowerCase();
  if (allowList.some((allowed) => allowed.toLowerCase() === lower)) return true;
  return allowLocalhost && /^(localhost|127\.0\.0\.1)(:[0-9]{1,5})?$/.test(lower);
}

export function parseAllowedSiwsDomains(raw: string | undefined): string[] {
  const values = (raw ?? "").split(",").map((value) => value.trim()).filter(Boolean);
  return values.length > 0 ? values : SIWS_DEFAULT_ALLOWED_DOMAINS;
}

export function siwsUriForDomain(domain: string): string {
  return /^(localhost|127\.0\.0\.1)(:|$)/i.test(domain) ? `http://${domain}` : `https://${domain}`;
}

/** SIWS nonces must be alphanumeric; 128 bits of hex. */
export function randomSiwsNonce(): string {
  const bytes = new Uint8Array(16);
  crypto.getRandomValues(bytes);
  return Array.from(bytes, (byte) => byte.toString(16).padStart(2, "0")).join("");
}

function isFieldLine(line: string): boolean {
  return line === RESOURCES_LINE || FIELD_ORDER.some(([, prefix]) => line.startsWith(prefix));
}

function sameInstant(actual: string | undefined, expected: string): boolean {
  if (!actual) return false;
  const a = Date.parse(actual);
  const b = Date.parse(expected);
  return Number.isFinite(a) && Number.isFinite(b) && a === b;
}
