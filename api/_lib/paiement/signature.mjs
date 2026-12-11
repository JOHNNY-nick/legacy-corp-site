// Vérification d'un en-tête de signature au format « t=<horodatage>,v1=<hmac hex>[,v1=…] »
// (format de Stripe, réutilisé par le simulateur). Fenêtre de tolérance : 5 minutes.
// HMAC-SHA256 par WebCrypto (Node.js et Cloudflare Workers).
import { hmacHex, safeEqual } from '../encodage.mjs';

export const TOLERANCE_SECONDS = 300;

export class SignatureError extends Error {}

export function computeSignature(secret, timestamp, rawBody) {
  return hmacHex(secret, `${timestamp}.${rawBody}`);
}

export async function signatureHeader(secret, rawBody, timestamp = Math.floor(Date.now() / 1000)) {
  return `t=${timestamp},v1=${await computeSignature(secret, timestamp, rawBody)}`;
}

export async function verifySignatureHeader(header, secret, rawBody, now = Math.floor(Date.now() / 1000)) {
  if (typeof header !== 'string' || header.length > 2048) throw new SignatureError('en-tête absent');
  let timestamp = null;
  const candidates = [];
  for (const part of header.split(',')) {
    const i = part.indexOf('=');
    if (i < 0) continue;
    const key = part.slice(0, i).trim();
    const value = part.slice(i + 1).trim();
    if (key === 't' && /^\d{1,12}$/.test(value)) timestamp = Number(value);
    else if (key === 'v1' && /^[0-9a-f]{64}$/.test(value)) candidates.push(value);
  }
  if (timestamp === null || candidates.length === 0) throw new SignatureError('en-tête mal formé');
  if (Math.abs(now - timestamp) > TOLERANCE_SECONDS) throw new SignatureError('horodatage hors tolérance');
  const expected = await computeSignature(secret, timestamp, rawBody);
  if (!candidates.some((c) => safeEqual(c, expected))) throw new SignatureError('signature invalide');
}
