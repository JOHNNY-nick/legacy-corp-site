// Vérificateur de référence, côté logiciel (spec § 4.3, § 5.1, § 5.3).
// Il reproduit ce que fera le module Clean Slate Pro : vérification HORS LIGNE avec des
// clés publiques épinglées, sans aucun secret. Sert aux tests, aux vecteurs et au client de test.
import { createHash, createPublicKey, timingSafeEqual, verify } from 'node:crypto';

const KID = /^[a-z0-9-]{1,32}$/;
const B64URL = /^[A-Za-z0-9_-]+$/;
const CLOCK_SKEW = 300;

/** Empreinte d'appareil : SHA-256 de "LC-DEVICE-v1|<prd>|<MachineGuid en minuscules>". */
export function deviceHash(product, machineGuid) {
  const guid = machineGuid.trim().replace(/^\{|\}$/g, '').toLowerCase();
  return createHash('sha256').update(`LC-DEVICE-v1|${product}|${guid}`, 'utf8').digest('base64url');
}

/** Clés épinglées : { kid: { x, y } } pour un environnement donné. */
export function pinnedKeys(file, env) {
  const out = new Map();
  for (const k of file.keys) {
    if (k.env === env && !k.retired) out.set(k.kid, createPublicKey({ key: { kty: 'EC', crv: 'P-256', x: k.x, y: k.y }, format: 'jwk' }));
  }
  return out;
}

function decode(text) {
  if (!B64URL.test(text)) return null;
  const buf = Buffer.from(text, 'base64url');
  return buf.toString('base64url') === text ? buf : null;
}

function parse(text, prefix, keys) {
  const parts = String(text).trim().split('.');
  if (parts.length !== 4 || parts[0] !== prefix) return { ok: false, reason: 'format' };
  const [, kid, charge, sigText] = parts;
  if (!KID.test(kid)) return { ok: false, reason: 'format' };
  const key = keys.get(kid);
  if (!key) return { ok: false, reason: 'kid_inconnu' };
  const sig = decode(sigText);
  if (!sig || sig.length !== 64) return { ok: false, reason: 'signature_taille' };
  const ok = verify('sha256', Buffer.from(`${prefix}.${kid}.${charge}`, 'ascii'), { key, dsaEncoding: 'ieee-p1363' }, sig);
  if (!ok) return { ok: false, reason: 'signature' };
  const bytes = decode(charge);
  if (!bytes || bytes.length > 2048) return { ok: false, reason: 'charge' };
  try {
    return { ok: true, payload: JSON.parse(bytes.toString('utf8')) };
  } catch {
    return { ok: false, reason: 'charge' };
  }
}

export function verifyLicenceOffline(text, { keys, env, product, now = Math.floor(Date.now() / 1000) }) {
  const r = parse(text, 'LCL1', keys);
  if (!r.ok) return r;
  const p = r.payload;
  if (p.v !== 1 || p.typ !== 'licence') return { ok: false, reason: 'type' };
  if (p.env !== env) return { ok: false, reason: 'environnement' };
  if (p.prd !== product) return { ok: false, reason: 'produit' };
  if (!Number.isSafeInteger(p.seats) || p.seats < 1) return { ok: false, reason: 'charge' };
  if (p.exp !== null && !(now < p.exp)) return { ok: false, reason: 'expiree' };
  return { ok: true, payload: p };
}

export function verifyActivationOffline(text, { keys, env, licence, deviceHash: dfh, now = Math.floor(Date.now() / 1000) }) {
  const r = parse(text, 'LCA1', keys);
  if (!r.ok) return r;
  const p = r.payload;
  if (p.v !== 1 || p.typ !== 'activation') return { ok: false, reason: 'type' };
  if (p.env !== env) return { ok: false, reason: 'environnement' };
  if (p.lid !== licence.lid || p.prd !== licence.prd) return { ok: false, reason: 'autre_licence' };
  const a = Buffer.from(String(p.dev));
  const b = Buffer.from(dfh);
  if (a.length !== b.length || !timingSafeEqual(a, b)) return { ok: false, reason: 'autre_appareil' };
  if (!(now < p.exp + CLOCK_SKEW)) return { ok: false, reason: 'expire' };
  return { ok: true, payload: p, refresh: now >= p.rfa };
}
