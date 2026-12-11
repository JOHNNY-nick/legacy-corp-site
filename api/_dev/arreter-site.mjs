// Arrête les serveurs locaux « npm run site » restés en mémoire (Windows) :
//   node _dev/arreter-site.mjs [--port 5191]      (ou : npm run site-arret)
// Ne vise QUE les processus Wrangler lancés depuis ce dossier api/ (ligne de commande contenant
// son chemin), avec tout leur arbre (workerd, esbuild). Sans --port : tous ceux de ce dossier.
import { spawnSync } from 'node:child_process';
import { resolve } from 'node:path';

const API_DIR = resolve(import.meta.dirname, '..');
const port = process.argv.includes('--port') ? process.argv[process.argv.indexOf('--port') + 1] : null;
if (port !== null && !/^\d{2,5}$/.test(port)) {
  console.error(`Port invalide : ${port}`);
  process.exit(1);
}
if (process.platform !== 'win32') {
  console.error('Réservé à Windows (ailleurs, Ctrl+C arrête tout l\'arbre de processus).');
  process.exit(1);
}

// Processus « wrangler.js dev » de CE dossier : racines des arbres à arrêter.
const ps = spawnSync('powershell.exe', ['-NoProfile', '-NonInteractive', '-Command',
  "Get-CimInstance Win32_Process -Filter \"Name='node.exe'\" | ForEach-Object { \"$($_.ProcessId)`t$($_.CommandLine)\" }"],
{ encoding: 'utf8' });
if (ps.status !== 0) {
  console.error('Liste des processus impossible.');
  process.exit(1);
}
const needle = resolve(API_DIR, 'node_modules', 'wrangler', 'bin', 'wrangler.js').toLowerCase();
const targets = ps.stdout.split(/\r?\n/).map((line) => line.split('\t')).filter(([pid, cmd]) => {
  if (!pid || !cmd) return false;
  const c = cmd.toLowerCase();
  if (!c.includes(needle) || !/\sdev\s/.test(c)) return false;
  return port === null || new RegExp(`--port\\s+${port}(\\s|$)`).test(c);
}).map(([pid]) => pid);

if (targets.length === 0) {
  console.log(`Aucun serveur local de ce dossier${port ? ` sur le port ${port}` : ''}.`);
  process.exit(0);
}
for (const pid of targets) {
  const r = spawnSync('taskkill', ['/pid', pid, '/T', '/F'], { encoding: 'utf8' });
  console.log(r.status === 0 ? `Serveur arrêté (processus ${pid} et ses enfants).` : `Échec de l'arrêt du processus ${pid}.`);
}
