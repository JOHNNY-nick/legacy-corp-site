// Mesure du temps CPU par requête, route par route, contre la vraie base (Neon).
//   node _outils/mesure-cpu.mjs [--n 10]
//
// Méthode : le point d'entrée Cloudflare (worker.mjs) est appelé dans ce processus Node.js, et
// le temps CPU réel du processus (process.cpuUsage, utilisateur + système) est relevé autour de
// chaque requête. C'est une MAJORATION de ce que Cloudflare compte : elle inclut le traitement
// réseau et TLS du pilote Neon et de fetch, que Workers ne décompte pas (« waiting on network
// requests … does not count toward CPU time »). Le moteur est le même (V8) ; la cryptographie
// passe par WebCrypto dans les deux cas.
//
// Essai écarté (journal, L6) : le profileur de `wrangler dev` via l'inspecteur local — le proxy
// d'inspection ignore la fréquence d'échantillonnage (environ un échantillon toutes les 25 ms),
// ce qui rend la mesure par requête inexploitable.
import { randomUUID } from 'node:crypto';
import { loadEnvFile } from './env.mjs';
import { deviceHash } from './verificateur-reference.mjs';

loadEnvFile();
// Démonstration : simulateur et aucun e-mail réel, comme en ligne.
process.env.PAYMENT_PROVIDER = 'simulateur';
process.env.EMAIL_PROVIDER = 'aucun';
const worker = (await import('../worker.mjs')).default;
const N = Number(process.argv.includes('--n') ? process.argv[process.argv.indexOf('--n') + 1] : 30);
const LIMIT_MS = 10;
const ORIGIN = process.env.SITE_URL;
let ip = 0;

async function measured(path, body) {
  const request = new Request(ORIGIN + path, {
    method: 'POST',
    // Une IP par requête : les limites contre les abus ne faussent pas la mesure.
    headers: { 'Content-Type': 'application/json', 'x-real-ip': `198.51.100.${ip++ % 250}` },
    body: JSON.stringify(body),
  });
  const calls = dbCalls;
  const before = process.cpuUsage();
  const res = await worker.fetch(request, process.env);
  const json = await res.json();
  const used = process.cpuUsage(before);
  return { status: res.status, body: json, cpu: (used.user + used.system) / 1000, calls: dbCalls - calls };
}

// Comptage des appels à la base (requêtes et transactions groupées : un aller-retour HTTP chacun).
const { getDb } = await import('../_lib/db.mjs');
const db = await getDb(process.env.DATABASE_URL, 'test');
let dbCalls = 0;
for (const m of ['query', 'transaction']) {
  const original = db[m].bind(db);
  db[m] = (...args) => { dbCalls++; return original(...args); };
}

// Coût CPU côté Node d'un aller-retour HTTPS minimal vers Neon (TLS, HTTP, JSON) : Cloudflare ne
// le compte pas (attente réseau) ; on le retranche pour estimer le calcul propre à l'API.
await db.query('SELECT 1');
const base0 = process.cpuUsage();
for (let i = 0; i < N; i++) await db.query('SELECT 1');
const baseUsed = process.cpuUsage(base0);
const perCall = (baseUsed.user + baseUsed.system) / 1000 / N;
dbCalls = 0;

const results = {};
const note = (route, r) => { (results[route] ??= []).push(r); };

// Première requête : chargement des modules, import de la clé, connexion.
const cold = await measured('/api/checkout', { items: [{ product: 'cleanslate-pro', edition: 'standard', seats: 1, quantity: 1 }] });
console.log(`Première requête (démarrage compris) : ${cold.cpu.toFixed(2)} ms CPU`);

const orders = [];
for (let i = 0; i < N; i++) {
  const r = await measured('/api/checkout', { items: [{ product: 'cleanslate-pro', edition: 'standard', seats: 3, quantity: 1 }] });
  note('/api/checkout', r);
  if (r.status === 200) orders.push(new URL(r.body.url).searchParams);
}
for (const o of orders) note('/api/simulateur (+ webhook interne)', await measured('/api/simulateur', { session: o.get('session'), outcome: 'paid', email: 'cpu@exemple.test' }));
const licences = [];
for (const o of orders) {
  const r = await measured('/api/order', { order_id: o.get('commande'), secret: o.get('secret') });
  note('/api/order', r);
  if (r.body.licences?.[0]) licences.push(r.body.licences[0].licence);
}
const tokens = [];
for (const licence of licences) {
  const r = await measured('/api/activate', { licence, device: { hash: deviceHash('cleanslate-pro', randomUUID()) }, app: { product: 'cleanslate-pro' } });
  note('/api/activate', r);
  if (r.body.activation) tokens.push(r.body.activation);
}
for (const licence of licences) {
  note('/api/activate (renouvellement)', await measured('/api/activate', { licence, device: { hash: deviceHash('cleanslate-pro', 'meme-appareil') }, app: { product: 'cleanslate-pro' } }));
}
for (const activation of tokens) note('/api/deactivate', await measured('/api/deactivate', { activation }));
for (let i = 0; i < N; i++) note('/api/webhook (signature fausse)', await measured('/api/webhook', { id: 'evt_x' }));

// Sous Windows, process.cpuUsage avance par pas d'environ 15,6 ms : une requête isolée n'est pas
// mesurable, seule la MOYENNE sur N requêtes a un sens.
console.log(`\nCoût CPU d'un aller-retour Neon minimal (côté Node, non compté par Cloudflare) : ${perCall.toFixed(2)} ms`);
console.log(`CPU moyen par requête (ms), ${N} requêtes par route ; limite de l'offre gratuite : ${LIMIT_MS} ms`);
console.log(`${'route'.padEnd(38)} ${'total'.padStart(7)} ${'appels base'.padStart(12)} ${'estimé hors réseau'.padStart(19)}`);
let worstOwn = 0;
for (const [route, list] of Object.entries(results)) {
  const mean = list.reduce((a, r) => a + r.cpu, 0) / list.length;
  const calls = list.reduce((a, r) => a + r.calls, 0) / list.length;
  const own = Math.max(0, mean - calls * perCall);
  worstOwn = Math.max(worstOwn, own);
  const statuses = [...new Set(list.map((r) => r.status))].join('/');
  console.log(`${route.padEnd(38)} ${mean.toFixed(2).padStart(7)} ${calls.toFixed(1).padStart(12)} ${own.toFixed(2).padStart(19)}   (HTTP ${statuses})`);
}
console.log(`\nRoute la plus coûteuse, calcul propre estimé : ${worstOwn.toFixed(2)} ms — ${worstOwn < LIMIT_MS ? 'sous' : 'AU-DESSUS de'} la limite de ${LIMIT_MS} ms.`);
process.exit(0);
