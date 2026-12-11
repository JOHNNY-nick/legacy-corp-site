// Outils communs à l'activation et à la libération des postes (spec § 5, § 8.5, § 8.6).
import { ApiError } from './http.mjs';
import { checkActivationPayload, checkLicencePayload, PREFIX_ACTIVATION, PREFIX_LICENCE, TokenError, verifyToken } from './jetons.mjs';

export const REFRESH_AFTER_DAYS = 7; // [PROVISOIRE]
export const OFFLINE_GRACE_DAYS = 30; // [PROVISOIRE]
export const LOCK = `SELECT pg_advisory_xact_lock(hashtextextended($1, 0))`;

function tokenError(err) {
  if (!(err instanceof TokenError)) throw err;
  if (err.code === 'unknown_key_id') return new ApiError(400, 'unknown_key_id', 'Clé de signature inconnue.');
  if (err.code === 'invalid_licence') return new ApiError(400, 'invalid_licence', 'Licence invalide.');
  return new ApiError(400, 'invalid_token', "Jeton d'activation invalide.");
}

/** Vérifie une licence reçue (signature, forme, environnement). */
export async function readLicence(text, cfg, keyring) {
  let parsed;
  try {
    parsed = await verifyToken(text, PREFIX_LICENCE, keyring);
  } catch (err) {
    throw tokenError(err);
  }
  const p = parsed.payload;
  if (!checkLicencePayload(p)) throw new ApiError(400, 'invalid_licence', 'Licence invalide.');
  if (p.env !== cfg.env) throw new ApiError(400, 'wrong_environment', "Cette licence n'appartient pas à cet environnement.");
  return p;
}

/** Vérifie un jeton d'activation reçu (signature, forme, environnement ; pas l'expiration). */
export async function readActivation(text, cfg, keyring) {
  let parsed;
  try {
    parsed = await verifyToken(text, PREFIX_ACTIVATION, keyring);
  } catch (err) {
    throw tokenError(err);
  }
  const p = parsed.payload;
  if (!checkActivationPayload(p)) throw new ApiError(400, 'invalid_token', "Jeton d'activation invalide.");
  if (p.env !== cfg.env) throw new ApiError(400, 'wrong_environment', "Ce jeton n'appartient pas à cet environnement.");
  return p;
}

export async function seatsUsed(db, licenceId) {
  const rows = await db.query(`SELECT count(*)::int AS n FROM activations WHERE licence_id = $1 AND status = 'active'`, [licenceId]);
  return rows[0].n;
}
