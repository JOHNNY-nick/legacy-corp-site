// Vérifie les PAQUETS DÉPLOYÉS : rien de développement ne doit y entrer (base locale PGlite,
// outils, tests, vecteurs, pages _dev, README, configurations).
//   node api/_outils/verifier-paquet.mjs            (ou, depuis api/ : npm run verifier-paquet)
// Code de sortie 0 : paquets conformes ; 1 : fichier interdit ou inattendu, ou échec d'assemblage.
// --essai-interdit : auto-contrôle, ajoute exprès PGlite et les vecteurs au paquet /api (échec attendu).
// À lancer AVANT tout déploiement (scripts/publier.py --cible cloudflare-demo : point 20 de
// docs/JOURNAL-licences.md, « À intégrer par la session Site »).
//
// Deux paquets, assemblés par les commandes de Wrangler utilisées au déploiement (esbuild),
// puis inspectés par la liste des fichiers embarqués (--metafile) :
//   1. fonction /api de Cloudflare Pages : couche identique à hosting/cloudflare-demo/
//      functions/api/[[path]].js (`wrangler pages functions build`) ;
//   2. Worker de purge planifiée (`wrangler deploy --dry-run --config wrangler-purge.jsonc`).
// Tout est écrit dans un dossier temporaire du système, effacé ensuite ; rien dans le projet
// (sauf le cache .wrangler/ de Wrangler, ignoré par Git et par les sauvegardes).
import { spawnSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';

const API_DIR = resolve(import.meta.dirname, '..');
const WRANGLER = resolve(API_DIR, 'node_modules', 'wrangler', 'bin', 'wrangler.js');
const MAX_BYTES = 400 * 1024; // garde-fou (paquets conformes : 318 et 232 Ko ; avec PGlite : plus de 1 Mo)
const slash = (p) => p.replace(/\\/g, '/');

/** Fichiers de api/ autorisés dans un paquet (chemins relatifs à api/, séparateur « / »). */
const ALLOWED = [
  /^worker(-purge)?\.mjs$/,
  /^(checkout|webhook|order|activate|deactivate|simulateur)\.mjs$/,
  /^_lib\/[a-z0-9-]+\.mjs$/,
  /^_lib\/(email|paiement)\/[a-z0-9-]+\.mjs$/,
  /^_data\/(catalogue|cles-publiques)\.json$/,
  /^node_modules\/@neondatabase\/serverless\//,
  /^node_modules\/path-to-regexp\//, // routeur des fonctions Pages, ajouté par Wrangler
];
/** Interdits explicites (message clair) : développement, tests, base locale, vecteurs. */
const FORBIDDEN = [
  [/node_modules\/@electric-sql\/pglite\//, 'base locale de test PGlite'],
  [/^_dev\//, 'outils et pages de développement (_dev/)'],
  [/^_outils\//, 'outils (_outils/)'],
  [/^_tests\//, 'tests (_tests/)'],
  [/^_data\/vecteurs\.json$/, 'vecteurs de test'],
  [/(^|\/)README\.md$|\.test\.mjs$|wrangler[^/]*\.jsonc$/, 'fichier de développement'],
];

const work = mkdtempSync(join(tmpdir(), 'lc-paquet-'));
let failures = 0;
const fail = (message) => { console.log(`ÉCHEC ${message}`); failures++; };

function run(args, cwd) {
  const r = spawnSync(process.execPath, [WRANGLER, ...args], { cwd, encoding: 'utf8', env: { ...process.env, WRANGLER_SEND_METRICS: 'false' } });
  if (r.status !== 0) console.log(r.stdout, r.stderr);
  return r.status === 0;
}

/** Inspecte la liste des fichiers d'un paquet (chemins du metafile relatifs à baseDir). */
function inspect(label, metaFile, baseDir, bundle) {
  const inputs = Object.keys(JSON.parse(readFileSync(metaFile, 'utf8')).inputs);
  const apiPrefix = `${slash(API_DIR)}/`;
  let fromApi = 0;
  for (const raw of inputs) {
    const abs = slash(resolve(baseDir, raw));
    if (abs.startsWith(apiPrefix)) {
      const rel = abs.slice(apiPrefix.length);
      if (rel.startsWith('node_modules/wrangler/') || rel.startsWith('.wrangler/tmp/')) continue; // gabarits et routes générés par Wrangler
      fromApi++;
      const bad = FORBIDDEN.find(([re]) => re.test(rel));
      if (bad) fail(`${label} : ${bad[1]} dans le paquet : api/${rel}`);
      else if (!ALLOWED.some((re) => re.test(rel))) fail(`${label} : fichier inattendu dans le paquet : api/${rel}`);
    } else if (!abs.startsWith(slash(work)) && !/\/node_modules\/wrangler\//.test(abs)) {
      fail(`${label} : fichier hors de api/ dans le paquet : ${raw}`);
    }
  }
  const size = statSync(bundle).size;
  if (size > MAX_BYTES) fail(`${label} : paquet trop gros : ${(size / 1024).toFixed(0)} Ko (limite de contrôle ${MAX_BYTES / 1024} Ko)`);
  console.log(`${label} : ${(size / 1024).toFixed(0)} Ko, ${fromApi} fichiers de api/ embarqués.`);
}

try {
  // 1. Fonction /api (Cloudflare Pages Functions).
  const fnDir = join(work, 'functions', 'api');
  mkdirSync(fnDir, { recursive: true });
  const bait = process.argv.includes('--essai-interdit')
    ? ['_data/vecteurs.json', 'node_modules/@electric-sql/pglite/dist/index.js'].map((f, i) =>
      `import * as essai${i} from ${JSON.stringify(slash(resolve(API_DIR, f)))};\nglobalThis.essai${i} = essai${i};\n`).join('')
    : '';
  writeFileSync(join(fnDir, '[[path]].js'),
    `${bait}import worker from ${JSON.stringify(slash(resolve(API_DIR, 'worker.mjs')))};\nexport const onRequest = (context) => worker.fetch(context.request, context.env);\n`, 'utf8');
  const out1 = join(work, 'pages');
  if (run(['pages', 'functions', 'build', 'functions', '--outdir', out1, '--metafile', join(work, 'pages.json')], work)) {
    // esbuild donne les chemins relatifs au dossier functions/ (répertoire de l'assemblage).
    inspect('Fonction /api', join(work, 'pages.json'), join(work, 'functions'), join(out1, 'index.js'));
  } else {
    fail("l'assemblage de la fonction /api a échoué");
  }

  // 2. Worker de purge planifiée (rien n'est envoyé : --dry-run).
  const out2 = join(work, 'purge');
  if (run(['deploy', '--dry-run', '--config', 'wrangler-purge.jsonc', '--outdir', out2, '--metafile', join(work, 'purge.json')], API_DIR)) {
    inspect('Worker de purge', join(work, 'purge.json'), API_DIR, join(out2, 'worker-purge.js'));
  } else {
    fail("l'assemblage du Worker de purge a échoué");
  }
} finally {
  rmSync(work, { recursive: true, force: true });
}
console.log(failures ? `${failures} problème(s) : NE PAS DÉPLOYER.` : 'Paquets conformes : aucun fichier de développement.');
process.exit(failures ? 1 : 0);
