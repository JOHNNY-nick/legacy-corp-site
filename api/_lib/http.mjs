// Outils HTTP communs aux fonctions (spec § 8.1).
import { ConfigError, defaultEnv } from './config.mjs';
import { log } from './journal.mjs';

export class ApiError extends Error {
  constructor(status, code, message, extra = {}, headers = {}) {
    super(message);
    this.status = status;
    this.code = code;
    this.extra = extra;
    this.headers = headers;
  }
}

const BASE_HEADERS = {
  'Content-Type': 'application/json; charset=utf-8',
  'Cache-Control': 'no-store',
  'X-Content-Type-Options': 'nosniff',
  'Referrer-Policy': 'no-referrer',
};

export function json(status, body, headers = {}) {
  return new Response(JSON.stringify(body), { status, headers: { ...BASE_HEADERS, ...headers } });
}

/**
 * Mode annoncé dans TOUTES les réponses (décision du 2026-12-02) : lu directement dans
 * l'environnement, pour qu'une erreur de configuration le porte aussi.
 */
export function modeOf(env) {
  return env?.LICENCE_ENV === 'production' ? 'production' : 'demonstration';
}

function errorResponse(err, mode) {
  return json(err.status, { error: { code: err.code, message: err.message, ...err.extra }, mode }, err.headers);
}

/** Lit le corps brut avec une limite de taille (octets). */
export async function readText(request, maxBytes) {
  const declared = Number(request.headers.get('content-length') || 0);
  if (declared > maxBytes) throw new ApiError(413, 'payload_too_large', 'Requête trop volumineuse.');
  const text = await request.text();
  if (new TextEncoder().encode(text).length > maxBytes) throw new ApiError(413, 'payload_too_large', 'Requête trop volumineuse.');
  return text;
}

/** Lit un corps JSON objet : Content-Type application/json obligatoire, 8 Kio au plus. */
export async function readJson(request, maxBytes = 8192) {
  const type = (request.headers.get('content-type') || '').split(';')[0].trim().toLowerCase();
  if (type !== 'application/json') throw new ApiError(415, 'unsupported_media_type', 'Content-Type application/json attendu.');
  const text = await readText(request, maxBytes);
  let body;
  try {
    body = JSON.parse(text);
  } catch {
    throw new ApiError(400, 'invalid_json', 'Corps JSON invalide.');
  }
  if (!body || typeof body !== 'object' || Array.isArray(body)) throw new ApiError(400, 'invalid_request', 'Objet JSON attendu.');
  return body;
}

/**
 * Adresse IP du client : CF-Connecting-IP (posé par Cloudflare), sinon x-real-ip (posé par le
 * serveur local). À revérifier au déploiement : la confiance dans CF-Connecting-IP n'est pas
 * affirmée par la documentation lue (journal, L4). Les limites par licence n'en dépendent pas.
 */
export function clientIp(request) {
  const cf = request.headers.get('cf-connecting-ip');
  if (cf) return cf.trim();
  const real = request.headers.get('x-real-ip');
  if (real) return real.trim();
  const fwd = request.headers.get('x-forwarded-for');
  if (fwd) return fwd.split(',')[0].trim();
  return 'inconnue';
}

/**
 * Enveloppe une fonction au format `{ fetch(request, env) }` (Cloudflare Workers ; sous Node.js,
 * env = process.env) : méthode, erreurs, en-têtes communs. Une erreur interne ne révèle jamais
 * de détail. fn reçoit (request, env).
 */
export function handler(methods, fn) {
  return {
    async fetch(request, env = defaultEnv()) {
      const mode = modeOf(env);
      if (!methods.includes(request.method)) {
        return errorResponse(new ApiError(405, 'method_not_allowed', 'Méthode non autorisée.', {}, { Allow: methods.join(', ') }), mode);
      }
      try {
        return await fn(request, env);
      } catch (err) {
        if (err instanceof ApiError) return errorResponse(err, mode);
        if (err instanceof ConfigError) {
          log.error(`[api] configuration : ${err.message}`);
          return errorResponse(new ApiError(503, 'service_unavailable', 'Service momentanément indisponible.'), mode);
        }
        log.error(`[api] erreur interne : ${err && err.name}: ${err && err.message}`);
        return errorResponse(new ApiError(500, 'internal_error', 'Erreur interne.'), mode);
      }
    },
  };
}
