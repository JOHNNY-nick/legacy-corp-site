// Test de concurrence contre le serveur local (port 5190) et la vraie base (Neon) :
//   node _dev/serveur.mjs            (autre terminal)
//   node _outils/test-concurrence.mjs
// 1) 10 notifications « payé » simultanées → une seule série de licences ;
// 2) 10 activations simultanées sur 3 postes → exactement 3 succès ;
// 3) 6 libérations simultanées → au plus 3 acceptées (limite de 30 jours).
import { randomUUID } from 'node:crypto';
import { loadEnvFile } from './env.mjs';
import { deviceHash } from './verificateur-reference.mjs';

loadEnvFile();
const BASE = process.env.LC_API_BASE || 'http://127.0.0.1:5190';
const PRO = 'cleanslate-pro';
const post = async (path, body) => {
  const res = await fetch(BASE + path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
  return { status: res.status, body: await res.json() };
};
let failures = 0;
const check = (label, ok, detail) => {
  console.log(`${ok ? 'OK    ' : 'ÉCHEC '} ${label}${detail ? ` — ${detail}` : ''}`);
  if (!ok) failures++;
};

// Achat d'une licence de 3 postes, payée par 10 notifications simultanées.
const co = await post('/api/checkout', { items: [{ product: PRO, edition: 'standard', seats: 3, quantity: 1 }] });
check('commande créée', co.status === 200, `HTTP ${co.status}`);
const session = new URL(co.body.url).searchParams.get('session');
const pays = await Promise.all(Array.from({ length: 10 }, () => post('/api/simulateur', { session, outcome: 'paid', email: 'concurrence@exemple.test' })));
check('10 notifications « payé » acceptées', pays.every((p) => p.status === 200), pays.map((p) => p.status).join(','));
const success = new URL(co.body.url); // la page simulée porte commande + secret
const order = await post('/api/order', { order_id: success.searchParams.get('commande'), secret: success.searchParams.get('secret') });
check('une seule licence créée', order.status === 200 && order.body.licences.length === 1, `${order.body.licences?.length} licence(s)`);
const licence = order.body.licences[0].licence;

// 10 activations simultanées, 10 appareils différents.
const acts = await Promise.all(Array.from({ length: 10 }, (_, i) =>
  post('/api/activate', { licence, device: { hash: deviceHash(PRO, randomUUID()), label: `PC-${i}` }, app: { product: PRO } })));
const ok = acts.filter((a) => a.status === 200);
check('exactement 3 activations sur 10', ok.length === 3, `200 : ${ok.length}, 409 : ${acts.filter((a) => a.status === 409).length}, autres : ${acts.filter((a) => a.status !== 200 && a.status !== 409).map((a) => a.status).join(',') || 'aucun'}`);
check('compteur final = 3', Math.max(...ok.map((a) => a.body.seats.used)) === 3);

// Libérations simultanées : 3 postes actifs + 3 réactivés ensuite, 6 libérations en parallèle → 3 max.
const offs = await Promise.all(ok.map((a) => post('/api/deactivate', { activation: a.body.activation })));
const more = [];
for (let i = 0; i < 3; i++) more.push(await post('/api/activate', { licence, device: { hash: deviceHash(PRO, randomUUID()) }, app: { product: PRO } }));
const offs2 = await Promise.all(more.filter((a) => a.status === 200).map((a) => post('/api/deactivate', { activation: a.body.activation })));
const accepted = [...offs, ...offs2].filter((d) => d.status === 200).length;
check('au plus 3 libérations sur 30 jours', accepted === 3, `acceptées : ${accepted}, refusées (429) : ${[...offs, ...offs2].filter((d) => d.status === 429).length}`);

console.log(failures ? `\n${failures} échec(s).` : '\nTout est conforme.');
process.exit(failures ? 1 : 0);
