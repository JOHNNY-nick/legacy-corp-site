// Génère une paire de clés ECDSA P-256 et prépare le fichier de secrets local.
//
//   node _outils/generer-cles.mjs                 # première installation (kid test-AAAA-MM)
//   node _outils/generer-cles.mjs --rotation      # nouvelle clé courante (l'ancienne reste publiée)
//   node _outils/generer-cles.mjs --kid test-2027-01
//   node _outils/generer-cles.mjs --demo          # démonstration EN LIGNE : ../legacy-corp-secrets/demo.env
//                                                 # (kid test-demo-AAAA-MM ; clé publique dans _data/cles-demo.json, versions démo seulement)
//
// La clé privée et le poivre vont UNIQUEMENT dans le fichier de secrets (hors du projet).
// Rien de secret n'est affiché. La clé publique est ajoutée à _data/cles-publiques.json.
import { generateKeyPairSync, randomBytes } from 'node:crypto';
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { loadEnvFile, SECRETS_DIR, updateEnvFile } from './env.mjs';

// Coordonnées publiques (JWK) d'une clé Node.js, publique ou privée.
const publicJwk = (key) => {
  const { kty, crv, x, y } = key.export({ format: 'jwk' });
  return { kty, crv, x, y };
};

const args = process.argv.slice(2);
const rotation = args.includes('--rotation');
const demo = args.includes('--demo');
const kidArg = args.includes('--kid') ? args[args.indexOf('--kid') + 1] : null;

const { loaded } = loadEnvFile();
const env = process.env.LICENCE_ENV || 'test';
if (env !== 'test') {
  console.error('Ce script ne prépare que des clés de test. Les clés de production se créent directement chez l\'hébergeur, le moment venu.');
  process.exit(1);
}
if (process.env.LICENCE_SIGNING_KEY && !rotation) {
  console.error('Une clé de signature existe déjà. Utilisez --rotation pour en créer une nouvelle.');
  process.exit(1);
}

const now = new Date();
const kid = kidArg || `${demo ? 'test-demo-' : 'test-'}${now.getUTCFullYear()}-${String(now.getUTCMonth() + 1).padStart(2, '0')}${rotation ? `-${randomBytes(2).toString('hex')}` : ''}`;
if (!/^test-[a-z0-9-]{1,27}$/.test(kid) || kid.startsWith('test-demo-') !== demo) {
  console.error(`kid invalide (attendu : ${demo ? 'test-demo-…' : 'test-… hors test-demo-'}, minuscules, chiffres, tirets).`);
  process.exit(1);
}

const { privateKey, publicKey } = generateKeyPairSync('ec', { namedCurve: 'P-256' });
const pkcs8 = privateKey.export({ format: 'der', type: 'pkcs8' }).toString('base64url');

const updates = { LICENCE_SIGNING_KID: kid, LICENCE_SIGNING_KEY: pkcs8 };
if (demo) {
  // Démonstration en ligne : fichier distinct, poivre distinct, verrous du mode (spec § 14 ter).
  if (!loaded) {
    Object.assign(updates, {
      DEMO_PUBLIC: '1',
      LICENCE_ENV: 'test',
      PAYMENT_PROVIDER: 'simulateur',
      EMAIL_PROVIDER: 'aucun',
      SITE_URL: 'https://A-REMPLIR.pages.dev',
      DATABASE_URL: '',
      DATABASE_URL_DIRECT: '',
    });
  }
  if (!process.env.SERVER_PEPPER) updates.SERVER_PEPPER = randomBytes(32).toString('base64url');
  const path = updateEnvFile(updates);
  // Clé publique : publiée dans cles-demo.json, RÉSERVÉ aux versions « démonstration » des
  // logiciels (décision du 2026-12-04) ; jamais dans cles-publiques.json (versions officielles).
  // Le fichier reprend aussi les clés de test du poste local (serveur npm run site), pour que les
  // versions démo puissent être essayées avant le déploiement de la démo en ligne.
  const demoFile = resolve(import.meta.dirname, '..', '_data', 'cles-demo.json');
  const official = JSON.parse(readFileSync(resolve(import.meta.dirname, '..', '_data', 'cles-publiques.json'), 'utf8'));
  const previous = existsSync(demoFile) ? JSON.parse(readFileSync(demoFile, 'utf8')).keys.filter((k) => k.usage === 'demo-en-ligne' && k.kid !== kid) : [];
  const local = official.keys.filter((k) => k.env === 'test' && !k.retired && !k.kid.startsWith('test-demo-'))
    .map((k) => ({ ...k, usage: 'developpement-local' }));
  const demoKeys = {
    description: 'Clés publiques des versions « démonstration » des logiciels (spec § 14 quater). Version démo PUBLIQUE : épingler seulement usage « demo-en-ligne ». Compilation de développement : toutes. Version officielle : aucune. Aucune clé privée.',
    keys: [...previous, { kid, env: 'test', alg: 'ES256-P1363', ...publicJwk(publicKey), retired: false, created: now.toISOString().slice(0, 10), usage: 'demo-en-ligne' }, ...local],
  };
  writeFileSync(demoFile, `${JSON.stringify(demoKeys, null, 2)}\n`, 'utf8');
  console.log(`Clé ${kid} créée pour la démonstration en ligne.`);
  console.log(`  Clé privée et poivre : ${path} (hors du projet, à ne jamais partager)`);
  console.log('  Clé publique : api/_data/cles-demo.json (versions « démonstration » des logiciels seulement).');
  console.log('  À compléter dans ce fichier : SITE_URL (adresse fixe du projet Pages), DATABASE_URL(_DIRECT) (projet Neon dédié).');
  process.exit(0);
}
if (!loaded) {
  Object.assign(updates, {
    LICENCE_ENV: 'test',
    SITE_URL: 'http://127.0.0.1:5190',
    DATABASE_URL: `pglite:${resolve(SECRETS_DIR, 'pglite').replace(/\\/g, '/')}`,
    PAYMENT_PROVIDER: 'simulateur',
    EMAIL_PROVIDER: 'console',
    EMAIL_CONSOLE_DIR: resolve(SECRETS_DIR, 'boite-mail').replace(/\\/g, '/'),
    EMAIL_FROM: 'Legacy Corporation <licences@exemple.invalid>',
  });
}
if (!process.env.SERVER_PEPPER) updates.SERVER_PEPPER = randomBytes(32).toString('base64url');
const path = updateEnvFile(updates);

const file = resolve(import.meta.dirname, '..', '_data', 'cles-publiques.json');
const data = JSON.parse(readFileSync(file, 'utf8'));
data.keys = data.keys.filter((k) => k.kid !== kid);
data.keys.push({ kid, env: 'test', alg: 'ES256-P1363', ...publicJwk(publicKey), retired: false, created: now.toISOString().slice(0, 10) });
writeFileSync(file, `${JSON.stringify(data, null, 2)}\n`, 'utf8');

console.log(`Clé ${kid} créée.`);
console.log(`  Clé privée et poivre : ${path} (hors du projet, à ne jamais partager)`);
console.log(`  Clé publique ajoutée : api/_data/cles-publiques.json`);
