// Journalisation masquée (spec § 13, M20) : aucun secret, licence, jeton ni e-mail en clair
// dans les journaux, même si un message d'erreur tiers (pilote de base, fetch) en contient.

const SECRET_VARS = [
  'LICENCE_SIGNING_KEY', 'SERVER_PEPPER', 'DATABASE_URL', 'DATABASE_URL_DIRECT',
  'STRIPE_SECRET_KEY', 'STRIPE_WEBHOOK_SECRET', 'RESEND_API_KEY', 'CRON_SECRET',
];

const PATTERNS = [
  [/postgres(?:ql)?:\/\/[^\s'"`]+/gi, 'postgres://[masqué]'],
  [/\b(?:sk|rk|rkcs)_(?:test|live)_[A-Za-z0-9]+/g, '[clé masquée]'],
  [/\bwhsec_[A-Za-z0-9+/=]+/g, '[secret masqué]'],
  [/\bLC[LA]1\.[A-Za-z0-9._-]+/g, '[jeton masqué]'],
  [/\bBearer\s+\S+/gi, 'Bearer [masqué]'],
  [/[^\s@<>"'`(),;:]+@[^\s@<>"'`(),;:]+\.[A-Za-z]{2,}/g, '[e-mail masqué]'],
];

// Source des valeurs secrètes à masquer : `env` du Worker, ou process.env sous Node.js.
let secretSource = globalThis.process?.env ?? {};
export function setSecretSource(env) {
  if (env) secretSource = env;
}

export function redact(value) {
  let text = String(value);
  for (const name of SECRET_VARS) {
    const secret = secretSource[name];
    if (typeof secret === 'string' && secret.length >= 8) text = text.split(secret).join(`[${name} masqué]`);
  }
  for (const [re, replacement] of PATTERNS) text = text.replace(re, replacement);
  return text;
}

export const log = {
  error: (message) => console.error(redact(message)),
  warn: (message) => console.warn(redact(message)),
};
