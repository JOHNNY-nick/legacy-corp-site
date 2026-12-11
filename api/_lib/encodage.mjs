// Encodages, identifiants, hachage (spec § 3). Standards du web uniquement (WebCrypto,
// TextEncoder, btoa/atob) : identique sous Node.js et sur Cloudflare Workers.
const { subtle } = globalThis.crypto;
const enc = new TextEncoder();
const B64URL = /^[A-Za-z0-9_-]*$/;
const CROCKFORD = '0123456789ABCDEFGHJKMNPQRSTVWXYZ';

export const utf8 = (text) => enc.encode(text);

export function b64uEncode(bytes) {
  let bin = '';
  for (const b of bytes) bin += String.fromCharCode(b);
  return btoa(bin).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}

/** Décodage base64url strict : alphabet vérifié et forme canonique exigée. Renvoie Uint8Array ou null. */
export function b64uDecode(text) {
  if (typeof text !== 'string' || !B64URL.test(text) || text.length % 4 === 1) return null;
  let bytes;
  try {
    const bin = atob(text.replace(/-/g, '+').replace(/_/g, '/'));
    bytes = Uint8Array.from(bin, (c) => c.charCodeAt(0));
  } catch {
    return null;
  }
  return b64uEncode(bytes) === text ? bytes : null;
}

export const toHex = (bytes) => Array.from(bytes, (b) => b.toString(16).padStart(2, '0')).join('');

export function randomBytes(n) {
  return globalThis.crypto.getRandomValues(new Uint8Array(n));
}

/** Identifiant préfixé : 16 octets aléatoires en 26 caractères base32 Crockford. */
export function newId(prefix) {
  let bits = 0n;
  for (const b of randomBytes(16)) bits = (bits << 8n) | BigInt(b);
  let out = '';
  for (let i = 0; i < 26; i++) {
    out = CROCKFORD[Number(bits & 31n)] + out;
    bits >>= 5n;
  }
  return `${prefix}_${out}`;
}

export function isId(value, prefix) {
  return typeof value === 'string' && new RegExp(`^${prefix}_[0-9A-HJKMNP-TV-Z]{26}$`).test(value);
}

export function randomSecret() {
  return b64uEncode(randomBytes(32));
}

export async function sha256Hex(text) {
  return toHex(new Uint8Array(await subtle.digest('SHA-256', utf8(text))));
}

/** HMAC-SHA256 en hexadécimal ; la clé est une chaîne (UTF-8) ou des octets. */
export async function hmacHex(key, text) {
  const raw = typeof key === 'string' ? utf8(key) : key;
  const k = await subtle.importKey('raw', raw, { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  return toHex(new Uint8Array(await subtle.sign('HMAC', k, utf8(text))));
}

/** Comparaison à temps constant de deux chaînes (longueurs différentes → faux). */
export function safeEqual(a, b) {
  if (typeof a !== 'string' || typeof b !== 'string') return false;
  const ba = utf8(a);
  const bb = utf8(b);
  if (ba.length !== bb.length) return false;
  let diff = 0;
  for (let i = 0; i < ba.length; i++) diff |= ba[i] ^ bb[i];
  return diff === 0;
}

export function nowSeconds() {
  return Math.floor(Date.now() / 1000);
}
