// Lance le Worker dans le vrai moteur Cloudflare (workerd), en local, SANS fichier de secrets
// dans le projet :
//   node _dev/wrangler-local.mjs [--port 8787] [--simulateur]
//   node _dev/wrangler-local.mjs --site [--port 5191]     (ou : npm run site)
//
// --site : le site construit (../dist, LU tel quel : ce lanceur ne lance jamais build_all.py) ET
// l'API, sur la MÊME origine (http://127.0.0.1:5191), comme en ligne (fonctions Pages, même
// adresse) : /api/* passe par worker.mjs, le reste est servi depuis dist/ (wrangler-local.jsonc,
// "assets"). Paiement : simulateur ; e-mail : « aucun » (comme la démonstration en ligne).
//
// Les secrets sont lus dans ../legacy-corp-secrets/api.env (hors du projet) et transmis à
// `wrangler dev` par l'environnement du processus, grâce à CLOUDFLARE_INCLUDE_PROCESS_ENV=true
// (documentation Cloudflare, « Controlling .env handling », consultée le 2026-12-01).
// Seules les variables utiles sont transmises (pas tout l'environnement de la session Windows).
// Aucun .dev.vars ni .env ne doit exister dans api/ : ils prendraient le pas sur ce mécanisme.
import { spawn, spawnSync } from 'node:child_process';
import { createServer } from 'node:net';
import { existsSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { envFilePath, parseEnv } from '../_outils/env.mjs';

const API_DIR = resolve(import.meta.dirname, '..');
const DIST = resolve(API_DIR, '..', 'dist');
const site = process.argv.includes('--site');
const stop = (message) => { console.error(message); process.exit(1); };

for (const f of ['.dev.vars', '.env']) {
  if (existsSync(resolve(API_DIR, f))) stop(`Refus : ${f} présent dans api/. Les secrets doivent rester hors du projet.`);
}
const WRANGLER = resolve(API_DIR, 'node_modules', 'wrangler', 'bin', 'wrangler.js');
if (!existsSync(WRANGLER)) {
  stop('Dépendances absentes : lancer une fois « npm install » dans api/.');
}
if (site && !existsSync(resolve(DIST, 'index.html'))) {
  stop(`Site non construit : ${DIST}\\index.html introuvable (construire avec build_all.py, puis relancer).`);
}
const path = envFilePath();
if (!existsSync(path)) stop(`Fichier de secrets introuvable : ${path}`);
const secrets = parseEnv(readFileSync(path, 'utf8'));
const port = process.argv.includes('--port') ? process.argv[process.argv.indexOf('--port') + 1] : (site ? '5191' : '8787');
if (!/^\d{2,5}$/.test(port)) stop(`Port invalide : ${port}`);
// Port déjà pris (souvent un ancien serveur resté en mémoire) : refus clair plutôt qu'un échec obscur.
const free = await new Promise((done) => {
  const probe = createServer().once('error', () => done(false)).once('listening', () => probe.close(() => done(true)));
  probe.listen(Number(port), '127.0.0.1');
});
if (!free) stop(`Le port ${port} est déjà utilisé. Ancien serveur resté en mémoire ? Arrêt : npm run site-arret`);

// Environnement minimal : ce qu'il faut à Node/npx/Wrangler sous Windows + les variables de l'API.
const SYSTEM = ['PATH', 'Path', 'PATHEXT', 'SYSTEMROOT', 'SystemRoot', 'COMSPEC', 'TEMP', 'TMP', 'USERPROFILE',
  'APPDATA', 'LOCALAPPDATA', 'HOMEDRIVE', 'HOMEPATH', 'HOME', 'PROGRAMDATA', 'ProgramFiles', 'ProgramFiles(x86)',
  'NODE_EXTRA_CA_CERTS'];
const env = { CLOUDFLARE_INCLUDE_PROCESS_ENV: 'true', WRANGLER_SEND_METRICS: 'false' };
for (const k of SYSTEM) if (process.env[k]) env[k] = process.env[k];
for (const [k, v] of Object.entries(secrets)) {
  if (k.startsWith('EMAIL_CONSOLE') || k === 'DATABASE_URL_DIRECT') continue; // inutiles au Worker
  if (site && k.startsWith('STRIPE_')) continue; // simulateur : les clés Stripe ne sont pas transmises
  env[k] = v;
}
// --simulateur : force le prestataire simulé (test du parcours de démonstration).
if (site || process.argv.includes('--simulateur')) env.PAYMENT_PROVIDER = 'simulateur';
if (site) {
  // Comme la démonstration en ligne : mode test, aucun e-mail (la page de succès affiche la clé).
  env.LICENCE_ENV = 'test';
  env.EMAIL_PROVIDER = 'aucun';
  // Recette locale du site : limites larges (machine locale et mode test seulement, config.mjs).
  env.LOCAL_QA_LIMITS = '1';
  delete env.DEMO_PUBLIC;
}
// Le Worker local répond sur son propre port : SITE_URL doit être cette origine (la route
// /api/simulateur refuse toute autre origine : ouvrir 127.0.0.1, pas « localhost »).
env.SITE_URL = `http://127.0.0.1:${port}`;

console.log(site
  ? `Site + API (même origine) : ${env.SITE_URL}/boutique/\n  site lu dans ${DIST} (jamais reconstruit ici), paiement simulé, aucun e-mail, secrets lus hors du projet.\n  Ouvrir 127.0.0.1 (pas « localhost »). Arrêt : Ctrl+C.`
  : `Worker local (workerd) : ${env.SITE_URL}  — secrets lus hors du projet, aucun .dev.vars`);
// Wrangler lancé directement par Node (ni npx ni shell) : l'environnement transmis reste minimal.
// Session interactive désactivée et clavier non transmis : dans un vrai terminal Windows lancé
// par npm, le mode interactif de Wrangler (raccourcis [b] [d] [e]…) arrêtait le serveur juste
// après « Ready » (2026-12-02). Ctrl+C arrête toujours le serveur (signal de la console).
const child = spawn(process.execPath, [WRANGLER, 'dev', '--config', 'wrangler-local.jsonc', '--ip', '127.0.0.1', '--port', port,
  '--show-interactive-dev-session=false'], { cwd: API_DIR, env, stdio: ['ignore', 'inherit', 'inherit'] });
// Arrêt : TOUT l'arbre de processus (wrangler, workerd, esbuild). Sous Windows, tuer le seul
// processus enfant laissait workerd en mémoire, port encore ouvert (signalé le 2026-12-02).
let stopping = false;
function stopTree() {
  if (stopping || child.exitCode !== null) return;
  stopping = true;
  if (process.platform === 'win32') spawnSync('taskkill', ['/pid', String(child.pid), '/T', '/F'], { stdio: 'ignore' });
  else child.kill('SIGTERM');
}
for (const signal of ['SIGINT', 'SIGTERM', 'SIGHUP', 'SIGBREAK']) process.on(signal, () => { stopTree(); process.exit(0); });
process.on('exit', stopTree);
child.on('exit', (code, signal) => {
  if (code || signal) console.error(`Serveur arrêté (code ${code ?? '-'}, signal ${signal ?? '-'}).`);
});
child.on('exit', (code) => process.exit(code ?? 0));
