// Configuration lue dans l'objet d'environnement (spec § 14) : `env` du Worker Cloudflare,
// ou process.env sous Node.js (serveur local, tests, outils). Les secrets ne sont jamais
// écrits dans les journaux.
import { b64uDecode } from './encodage.mjs';

export class ConfigError extends Error {}

/** Environnement par défaut : celui de Node.js s'il existe (serveur local, tests). */
export const defaultEnv = () => globalThis.process?.env ?? {};

export function config(env = defaultEnv()) {
  const required = (name) => {
    const value = env[name];
    if (!value) throw new ConfigError(`variable d'environnement manquante : ${name}`);
    return value;
  };
  const mode = required('LICENCE_ENV');
  if (mode !== 'test' && mode !== 'production') throw new ConfigError('LICENCE_ENV doit valoir test ou production');
  const siteUrl = required('SITE_URL').replace(/\/+$/, '');
  if (!/^https?:\/\/[^/]+$/.test(siteUrl)) throw new ConfigError('SITE_URL doit être une origine (schéma + hôte)');
  if (mode === 'production' && !siteUrl.startsWith('https://')) throw new ConfigError('SITE_URL doit être en https en production');
  const pepper = b64uDecode(required('SERVER_PEPPER'));
  if (!pepper || pepper.length < 32) throw new ConfigError('SERVER_PEPPER doit faire au moins 32 octets (base64url)');
  const cfg = {
    raw: env,
    env: mode,
    mode: mode === 'test' ? 'demonstration' : 'production',
    siteUrl,
    pepper,
    signingKid: required('LICENCE_SIGNING_KID'),
    signingKey: required('LICENCE_SIGNING_KEY'),
    databaseUrl: required('DATABASE_URL'),
    paymentProvider: required('PAYMENT_PROVIDER'),
    emailProvider: required('EMAIL_PROVIDER'),
    emailFrom: env.EMAIL_FROM || 'Legacy Corporation <licences@exemple.invalid>',
    demoPublic: flag(env, 'DEMO_PUBLIC'),
    localQa: flag(env, 'LOCAL_QA_LIMITS'),
  };
  if (cfg.demoPublic) checkPublicDemo(cfg, env);
  if (cfg.localQa) checkLocalQa(cfg);
  return cfg;
}

/** Interrupteur « 1 » / absent ; toute autre valeur est refusée (pas d'ambiguïté). */
function flag(env, name) {
  const v = env[name];
  if (v === undefined || v === '' || v === '0') return false;
  if (v === '1') return true;
  throw new ConfigError(`${name} doit valoir 1 ou être absent`);
}

/**
 * Démonstration EN LIGNE (DEMO_PUBLIC=1, décision du 2026-12-02, spec § 14 ter) : seule
 * combinaison acceptée, sinon aucune route ne répond (503). Aucun prestataire réel, aucun
 * e-mail, licences de test signées par une clé « test-demo-… » (vérifiée dans contexte.mjs).
 */
function checkPublicDemo(cfg, env) {
  const fail = (why) => { throw new ConfigError(`démonstration en ligne : ${why}`); };
  if (cfg.env !== 'test') fail('LICENCE_ENV doit valoir test');
  if (cfg.paymentProvider !== 'simulateur') fail('PAYMENT_PROVIDER doit valoir simulateur');
  if (cfg.emailProvider !== 'aucun') fail('EMAIL_PROVIDER doit valoir aucun');
  if (!cfg.siteUrl.startsWith('https://')) fail('SITE_URL doit être en https');
  if (!cfg.signingKid.startsWith('test-demo-')) fail('LICENCE_SIGNING_KID doit commencer par test-demo-');
  for (const name of Object.keys(env)) {
    if (/^STRIPE_/.test(name) && env[name]) fail(`${name} ne doit pas être défini (aucun prestataire réel)`);
  }
  for (const name of ['SIMULATEUR_VERIFICATION', 'EMAIL_CONSOLE_DIR', 'LOCAL_QA_LIMITS']) {
    if (env[name]) fail(`${name} ne doit pas être défini`);
  }
  // La base dédiée est contrôlée par sa marque « demonstration » (contexte.mjs, migrer.mjs --demo).
}

/** Limites larges de recette (LOCAL_QA_LIMITS=1) : mode test, sur la machine locale seulement. */
function checkLocalQa(cfg) {
  const fail = (why) => { throw new ConfigError(`LOCAL_QA_LIMITS : ${why}`); };
  if (cfg.env !== 'test') fail('réservé au mode test');
  if (cfg.demoPublic) fail('interdit en démonstration en ligne');
  const host = new URL(cfg.siteUrl).hostname;
  if (!['127.0.0.1', 'localhost', '[::1]'].includes(host)) fail('SITE_URL doit désigner la machine locale');
}
