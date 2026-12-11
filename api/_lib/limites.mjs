// Limites contre les abus, compteurs par fenêtre fixe en base (spec § 8.7). [PROVISOIRE]
import { ApiError } from './http.mjs';
import { hmacHex } from './encodage.mjs';

const HOUR = 3600;
const DAY = 86400;

/** Limites de base (production et mode test ordinaire). */
export const LIMITS = {
  checkoutIp: { max: 20, window: HOUR },
  simulateurIp: { max: 20, window: HOUR },
  orderIp: { max: 60, window: HOUR },
  activateIp: { max: 30, window: HOUR },
  activateLicence: { max: 20, window: HOUR },
  deactivateIp: { max: 30, window: HOUR },
};

/**
 * Démonstration en ligne (décision du 2026-12-02) [PROVISOIRE] : 30 commandes par IP et par
 * jour, 1 000 commandes par jour au total ; les autres limites restent celles de base.
 */
export const DEMO_LIMITS = {
  ...LIMITS,
  checkoutIp: { max: 30, window: DAY },
  simulateurIp: { max: 60, window: DAY },
  checkoutGlobal: { max: 1000, window: DAY },
};

/** Recette locale (LOCAL_QA_LIMITS=1, machine locale, mode test) : limites très larges. */
export const LOCAL_QA_LIMITS = Object.fromEntries(Object.keys(LIMITS).map((k) => [k, { max: 1000, window: HOUR }]));

/** Limites applicables à la configuration. */
export function limitsFor(cfg) {
  if (cfg.demoPublic) return DEMO_LIMITS;
  if (cfg.localQa) return LOCAL_QA_LIMITS;
  return LIMITS;
}

export const DEACTIVATIONS_PER_30_DAYS = 3;

/** Identifiant de compteur pour une IP : jamais l'IP en clair. */
export async function ipBucket(cfg, scope, ip) {
  return `${scope}:ip:${(await hmacHex(cfg.pepper, `ip|${ip}`)).slice(0, 32)}`;
}

/** Incrémente le compteur et lève 429 au-delà de la limite. */
export async function hit(db, bucket, { max, window }, message = 'Trop de requêtes, réessayez plus tard.') {
  const now = Date.now();
  const start = new Date(Math.floor(now / (window * 1000)) * window * 1000);
  const rows = await db.query(
    `INSERT INTO rate_limits (bucket, window_start, hits) VALUES ($1, $2, 1)
     ON CONFLICT (bucket, window_start) DO UPDATE SET hits = rate_limits.hits + 1
     RETURNING hits`,
    [bucket, start.toISOString()],
  );
  // Purge opportuniste des vieux compteurs (conservation 48 h, spec § 11).
  if (Math.random() < 0.01) await db.query(`DELETE FROM rate_limits WHERE window_start < now() - interval '48 hours'`);
  if (rows[0].hits > max) {
    const retry = Math.max(1, Math.ceil((start.getTime() + window * 1000 - now) / 1000));
    throw new ApiError(429, 'rate_limited', message, {}, { 'Retry-After': String(retry) });
  }
}
