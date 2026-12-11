// Contexte commun d'une requête : configuration, base, clés (mis en cache par instance).
import { config, ConfigError, defaultEnv } from './config.mjs';
import { getDb } from './db.mjs';
import { buildKeyring, loadSigningKey } from './jetons.mjs';
import { setSecretSource } from './journal.mjs';
import { maybePurgeDemo, readDeploymentMark } from './purge.mjs';

/** Préfixe des clés de la démonstration en ligne : jamais publiées, jamais embarquées dans Pro. */
export const DEMO_KID_PREFIX = 'test-demo-';

let cache = { signature: null, signing: null, keyring: null };
/** Bases dont la marque a déjà été contrôlée (par instance). */
const checkedDatabases = new Set();

export async function context(env = defaultEnv()) {
  setSecretSource(env);
  const cfg = config(env);
  const signature = `${cfg.env}|${cfg.demoPublic}|${cfg.signingKid}|${cfg.signingKey}`;
  if (cache.signature !== signature) {
    let signing;
    try {
      signing = await loadSigningKey(cfg.signingKid, cfg.signingKey);
    } catch (err) {
      throw new ConfigError(`clé de signature : ${err.message}`);
    }
    if (cfg.env === 'production' && signing.kid.startsWith('test-')) throw new ConfigError('kid de test interdit en production');
    if (cfg.env === 'test' && !signing.kid.startsWith('test-')) throw new ConfigError('en mode test, le kid doit commencer par test-');
    const demoKid = signing.kid.startsWith(DEMO_KID_PREFIX);
    if (cfg.demoPublic !== demoKid) {
      throw new ConfigError(cfg.demoPublic ? `démonstration en ligne : kid ${DEMO_KID_PREFIX}… attendu` : `kid ${DEMO_KID_PREFIX}… réservé à la démonstration en ligne`);
    }
    // Démonstration en ligne : seules les clés test-demo-… sont acceptées ; ailleurs, jamais.
    const keyring = await buildKeyring(cfg.env, signing);
    for (const kid of [...keyring.keys()]) if (kid.startsWith(DEMO_KID_PREFIX) !== cfg.demoPublic) keyring.delete(kid);
    cache = { signature, signing, keyring };
  }
  const db = await getDb(cfg.databaseUrl, cfg.env);
  await checkDatabaseMark(cfg, db);
  if (cfg.demoPublic) await maybePurgeDemo(db);
  return { cfg, db, signing: cache.signing, keyring: cache.keyring };
}

/**
 * Base dédiée (spec § 14 ter) : la démonstration en ligne exige une base marquée
 * « demonstration » (migrer.mjs --demo) ; la production refuse une base ainsi marquée.
 */
async function checkDatabaseMark(cfg, db) {
  if (cfg.env === 'test' && !cfg.demoPublic) return;
  const key = `${cfg.env}|${cfg.demoPublic}|${cfg.databaseUrl}`;
  if (checkedDatabases.has(key)) return;
  const kind = await readDeploymentMark(db);
  if (cfg.demoPublic && kind !== 'demonstration') throw new ConfigError('démonstration en ligne : base non marquée « demonstration » (migrer.mjs --demo)');
  if (cfg.env === 'production' && kind === 'demonstration') throw new ConfigError('base de démonstration refusée en production');
  checkedDatabases.add(key);
}
