// Licences (LCL1) et jetons d'activation (LCA1) signés en ECDSA P-256 / SHA-256,
// signature brute IEEE P1363 de 64 octets (spec § 3, § 4, § 5).
// WebCrypto : sa signature ECDSA est nativement au format P1363 (r ‖ s).
import { b64uDecode, b64uEncode, utf8 } from './encodage.mjs';
import publicKeysFile from '../_data/cles-publiques.json' with { type: 'json' };

const { subtle } = globalThis.crypto;
const ECDSA = { name: 'ECDSA', namedCurve: 'P-256' };
const SIGN = { name: 'ECDSA', hash: 'SHA-256' };

export const PREFIX_LICENCE = 'LCL1';
export const PREFIX_ACTIVATION = 'LCA1';
const KID = /^[a-z0-9-]{1,32}$/;
const MAX_TOKEN = 4096;
const MAX_PAYLOAD = 2048;

export class TokenError extends Error {
  constructor(code) {
    super(code);
    this.code = code; // invalid_licence | invalid_token | unknown_key_id
  }
}

/** Clé privée PKCS#8 DER (base64url) → { kid, privateKey, publicKey, jwk } ; P-256 exigée. */
export async function loadSigningKey(kid, pkcs8B64u) {
  if (!KID.test(kid)) throw new Error('kid invalide');
  const der = b64uDecode(pkcs8B64u);
  if (!der) throw new Error('clé privée illisible');
  let privateKey;
  try {
    privateKey = await subtle.importKey('pkcs8', der, ECDSA, true, ['sign']);
  } catch {
    throw new Error('la clé doit être une clé privée ECDSA P-256 (PKCS#8)');
  }
  const { kty, crv, x, y } = await subtle.exportKey('jwk', privateKey);
  const jwk = { kty, crv, x, y };
  const publicKey = await subtle.importKey('jwk', jwk, ECDSA, true, ['verify']);
  // La clé privée n'est utilisée que pour signer : copie non exportable.
  const signer = await subtle.importKey('pkcs8', der, ECDSA, false, ['sign']);
  return { kid, privateKey: signer, publicKey, jwk };
}

export async function importPublicJwk({ x, y }) {
  return subtle.importKey('jwk', { kty: 'EC', crv: 'P-256', x, y }, ECDSA, false, ['verify']);
}

/**
 * Trousseau de vérification : clés publiques publiées (non retirées) de l'environnement
 * demandé, plus la clé de signature courante.
 */
export async function buildKeyring(env, signing, file = publicKeysFile) {
  const ring = new Map();
  for (const k of file.keys || []) {
    if (k.retired || k.env !== env || !KID.test(k.kid)) continue;
    ring.set(k.kid, await importPublicJwk(k));
  }
  if (signing) ring.set(signing.kid, signing.publicKey);
  return ring;
}

export async function signToken(prefix, signing, payload) {
  const charge = b64uEncode(utf8(JSON.stringify(payload)));
  const message = `${prefix}.${signing.kid}.${charge}`;
  const signature = new Uint8Array(await subtle.sign(SIGN, signing.privateKey, utf8(message)));
  return `${message}.${b64uEncode(signature)}`;
}

/** Vérifie format et signature ; renvoie { kid, payload }. Ne contrôle pas le contenu. */
export async function verifyToken(text, prefix, keyring) {
  const bad = new TokenError(prefix === PREFIX_LICENCE ? 'invalid_licence' : 'invalid_token');
  if (typeof text !== 'string') throw bad;
  const token = text.trim();
  if (token.length === 0 || token.length > MAX_TOKEN) throw bad;
  const parts = token.split('.');
  if (parts.length !== 4 || parts[0] !== prefix || !KID.test(parts[1])) throw bad;
  const [, kid, charge, sigText] = parts;
  const key = keyring.get(kid);
  if (!key) throw new TokenError('unknown_key_id');
  const signature = b64uDecode(sigText);
  const payloadBytes = b64uDecode(charge);
  if (!signature || signature.length !== 64 || !payloadBytes || payloadBytes.length > MAX_PAYLOAD) throw bad;
  let ok = false;
  try {
    ok = await subtle.verify(SIGN, key, signature, utf8(`${prefix}.${kid}.${charge}`));
  } catch {
    ok = false;
  }
  if (!ok) throw bad;
  let payload;
  try {
    payload = JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(payloadBytes));
  } catch {
    throw bad;
  }
  if (!payload || typeof payload !== 'object' || Array.isArray(payload)) throw bad;
  return { kid, payload };
}

const isInt = (v) => Number.isSafeInteger(v);
const isStr = (v) => typeof v === 'string' && v.length > 0;

/** Contrôle de forme d'une charge de licence (spec § 4.2). */
export function checkLicencePayload(p) {
  return p.v === 1 && p.typ === 'licence' && (p.env === 'test' || p.env === 'production')
    && isStr(p.lid) && isStr(p.prd) && isStr(p.edn) && isInt(p.seats) && p.seats >= 1
    && isStr(p.eml) && isInt(p.iat) && (p.exp === null || isInt(p.exp));
}

/** Contrôle de forme d'une charge d'activation (spec § 5.2). */
export function checkActivationPayload(p) {
  return p.v === 1 && p.typ === 'activation' && (p.env === 'test' || p.env === 'production')
    && isStr(p.aid) && isStr(p.lid) && isStr(p.prd) && isStr(p.edn) && isStr(p.dev)
    && isInt(p.iat) && isInt(p.rfa) && isInt(p.exp);
}

/** Charge de licence à partir d'une ligne de la table licences. */
export function licencePayload(row) {
  return {
    v: 1,
    typ: 'licence',
    env: row.env,
    lid: row.id,
    prd: row.product,
    edn: row.edition,
    seats: row.seats,
    eml: row.email,
    iat: Math.floor(new Date(row.issued_at).getTime() / 1000),
    exp: row.expires_at ? Math.floor(new Date(row.expires_at).getTime() / 1000) : null,
  };
}
