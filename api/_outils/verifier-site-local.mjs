// Vérifie le site local « site + API sur la même origine » (npm run site), déjà lancé :
//   node _outils/verifier-site-local.mjs [--base http://127.0.0.1:5191]   (ou : npm run verifier-site)
//   node _outils/verifier-site-local.mjs --demo --base https://<projet>.pages.dev
//        démonstration EN LIGNE (après déploiement) : licence test-demo-… refusée par les clés
//        épinglées de Clean Slate Pro, « mode » dans toutes les réponses. Crée 2 commandes.
//
// Contrôles : pages servies depuis dist/, catalogue affiché sur la boutique (information), routes
// /api sur la même origine, parcours simulé complet (panier → /api/checkout → /api/simulateur →
// /api/order → licence vérifiée hors ligne avec la clé publique épinglée), échec simulé, origine
// étrangère refusée, aucun cookie posé. Écrit des commandes de TEST dans la base de api.env.
import { readFileSync } from 'node:fs';
import { randomUUID } from 'node:crypto';
import { deviceHash, pinnedKeys, verifyLicenceOffline } from './verificateur-reference.mjs';

const DEMO = process.argv.includes('--demo');
const baseArg = process.argv.includes('--base') ? process.argv[process.argv.indexOf('--base') + 1] : null;
if (DEMO && !/^https:\/\//.test(baseArg || '')) {
  console.error('--demo : préciser --base https://<adresse fixe de la démonstration>');
  process.exit(1);
}
const BASE = (baseArg || 'http://127.0.0.1:5191').replace(/\/+$/, '');
const data = (f) => JSON.parse(readFileSync(new URL(`../_data/${f}`, import.meta.url), 'utf8'));
const catalogue = data('catalogue.json');
const published = data('cles-publiques.json');
const keys = pinnedKeys(published, 'test');

let failures = 0;
const ok = (cond, label, detail = '') => {
  console.log(`${cond ? 'OK   ' : 'ÉCHEC'} ${label}${detail ? ` — ${detail}` : ''}`);
  if (!cond) failures++;
  return cond;
};
const info = (label) => console.log(`INFO  ${label}`);

async function call(method, path, body, headers = {}) {
  const res = await fetch(BASE + path, {
    method,
    redirect: 'manual',
    headers: { ...(body ? { 'Content-Type': 'application/json' } : {}), Origin: BASE, ...headers },
    body: body ? JSON.stringify(body) : undefined,
  });
  const text = await res.text();
  let json = null;
  try { json = JSON.parse(text); } catch { /* page HTML */ }
  if (res.headers.get('set-cookie')) ok(false, `aucun cookie posé (${method} ${path})`, res.headers.get('set-cookie'));
  return { status: res.status, headers: res.headers, text, json };
}
const post = (path, body, headers) => call('POST', path, body, headers);

try {
  await fetch(BASE + '/');
} catch {
  console.error(`Rien ne répond sur ${BASE} : lancer d'abord « npm run site » dans api/.`);
  process.exit(1);
}

console.log(`Vérification de ${BASE}\n`);

// 1. Pages statiques (dist/).
const home = await call('GET', '/');
ok(home.status === 200 && /<html/i.test(home.text), 'accueil servi depuis dist/', `HTTP ${home.status}`);
const shop = await call('GET', '/boutique/');
ok(shop.status === 200 && /<html/i.test(shop.text), 'boutique servie depuis dist/', `HTTP ${shop.status}`);

// 2. Catalogue sur la boutique (information : la page est construite par la session Site).
const visible = shop.text.replace(/<svg[\s\S]*?<\/svg>/gi, '').replace(/&nbsp;|&#160;| | /g, ' ');
const pro = catalogue.products['cleanslate-pro'].editions.standard.prices;
for (const [seats, { amount, note }] of Object.entries(pro)) {
  const euros = amount / 100;
  const shown = new RegExp(`\\b${euros}(,00)?\\s?€`).test(visible);
  info(`Clean Slate Pro, ${seats} poste(s) : ${euros} € ${note ?? ''} — ${shown ? 'affiché sur la boutique' : 'pas (encore) affiché sur la boutique'}`);
}
info(`étiquettes « Provisoire » sur la boutique : ${(visible.match(/Provisoire/g) || []).length}`);

// 3. Routage /api.
const unknown = await post('/api/inexistante', {});
ok(unknown.status === 404 && unknown.json?.error?.code === 'not_found', '/api/inexistante → 404 JSON');
ok(unknown.json?.mode === 'demonstration', "« mode » présent dans une réponse d'erreur", unknown.json?.mode);
const get = await call('GET', '/api/checkout');
ok(get.status === 405 && !!get.json?.error, 'GET /api/checkout → 405 JSON (POST uniquement)', `HTTP ${get.status}`);
const badSeats = await post('/api/checkout', { items: [{ product: 'cleanslate-pro', edition: 'standard', seats: 2, quantity: 1 }] });
ok(badSeats.status === 400 && badSeats.json?.error?.code === 'invalid_option', 'postes non proposés → 400 invalid_option');
const notForSale = await post('/api/checkout', { items: [{ product: 'kratos', edition: 'standard', seats: 1, quantity: 1 }] });
ok(notForSale.status === 400, 'produit non vendable → 400', notForSale.json?.error?.code);

// 4. Parcours simulé complet : paiement réussi.
const items = [{ product: 'cleanslate-pro', edition: 'standard', seats: 3, quantity: 1 }];
const co = await post('/api/checkout', { items });
ok(co.status === 200 && co.json?.mode === 'demonstration', 'POST /api/checkout → 200, mode démonstration', `HTTP ${co.status}`);
ok(co.json?.amount === pro['3'].amount && co.json?.currency === catalogue.currency, 'montant total et devise renvoyés', `${co.json?.amount} ${co.json?.currency}`);
const url = new URL(co.json.url);
ok(url.origin === BASE && url.pathname === '/boutique/paiement-demo/', 'url de paiement = page simulée sur la même origine', url.pathname);
const q = Object.fromEntries(url.searchParams);
ok(/^sim_/.test(q.session) && /^ord_/.test(q.commande) && !!q.secret && q.commande === co.json.order_id, 'url porte session, commande, secret');
const page = await call('GET', url.pathname);
info(`page /boutique/paiement-demo/ : HTTP ${page.status}${page.status === 404 ? ' (pas encore construite par la session Site)' : ''}`);

const before = await post('/api/order', { order_id: q.commande, secret: q.secret });
ok(before.status === 202 && before.json?.status === 'pending', 'avant paiement : /api/order → 202 pending');
ok(before.json?.amount === pro['3'].amount && before.json?.currency === catalogue.currency,
  'page de paiement simulé : montant lu par /api/order (pending)', `${before.json?.amount} ${before.json?.currency}`);
const foreign = await post('/api/simulateur', { session: q.session, outcome: 'paid', email: 'demo@exemple.test' }, { Origin: 'https://attaquant.example' });
ok(foreign.status === 403, 'simulateur appelé depuis une autre origine → 403');
const pay = await post('/api/simulateur', { session: q.session, outcome: 'paid', email: 'demo@exemple.test' });
ok(pay.status === 200 && pay.json?.status === 'paid', 'POST /api/simulateur (réussi) → paid');
const order = await post('/api/order', { order_id: q.commande, secret: q.secret });
ok(order.status === 200 && order.json?.status === 'paid' && order.json?.amount === pro['3'].amount, 'POST /api/order → 200 paid (montant compris)');
ok(order.json?.email_sent === false, 'email_sent = false (aucun e-mail, comme la démonstration en ligne)');
const lic = order.json?.licences ?? [];
ok(lic.length === 1 && lic[0].seats === 3 && lic[0].product === 'cleanslate-pro', '1 licence Clean Slate Pro, 3 postes');
if (lic[0] && !DEMO) {
  const v = verifyLicenceOffline(lic[0].licence, { keys, env: 'test', product: 'cleanslate-pro' });
  ok(v.ok, 'licence vérifiée hors ligne (clé publique épinglée, env test)', v.ok ? `kid ${lic[0].licence.split('.')[1]}` : v.reason);
}
if (lic[0] && DEMO) {
  ok(/^LCL1\.test-demo-/.test(lic[0].licence), 'licence signée par une clé test-demo-…', lic[0].licence.split('.')[1]);
  for (const env of ['test', 'production']) {
    const v = verifyLicenceOffline(lic[0].licence, { keys: pinnedKeys(published, env), env, product: 'cleanslate-pro' });
    ok(!v.ok, `licence de démonstration refusée par les clés épinglées de Pro (${env})`, v.reason);
  }
}
// Activation puis libération d'un poste (licences de démonstration ou de test).
if (lic[0]) {
  const device = { hash: deviceHash('cleanslate-pro', randomUUID()), label: 'verification' };
  const act = await post('/api/activate', { licence: lic[0].licence, device, app: { product: 'cleanslate-pro' } });
  ok(act.status === 200 && /^LCA1\./.test(act.json?.activation ?? '') && act.json?.mode === 'demonstration', "POST /api/activate → jeton d'activation", `HTTP ${act.status}`);
  const off = await post('/api/deactivate', { activation: act.json?.activation });
  ok(off.status === 200 && off.json?.mode === 'demonstration', 'POST /api/deactivate → poste libéré', `HTTP ${off.status}`);
}
const wrong = await post('/api/order', { order_id: q.commande, secret: 'A'.repeat(43) });
ok(wrong.status === 404, 'secret faux → 404 order_not_found');
const replay = await post('/api/simulateur', { session: q.session, outcome: 'paid', email: 'demo@exemple.test' });
const again = await post('/api/order', { order_id: q.commande, secret: q.secret });
ok(replay.status === 200 && again.json?.licences?.length === 1, 'double clic : aucune licence de plus');

// 5. Paiement simulé refusé.
const co2 = await post('/api/checkout', { items: [{ product: 'cleanslate-pro', edition: 'standard', seats: 1, quantity: 1 }] });
const q2 = Object.fromEntries(new URL(co2.json.url).searchParams);
const fail = await post('/api/simulateur', { session: q2.session, outcome: 'failed', email: 'demo@exemple.test' });
ok(fail.status === 200 && fail.json?.status === 'failed', 'POST /api/simulateur (échec) → failed');
const order2 = await post('/api/order', { order_id: q2.commande, secret: q2.secret });
ok(order2.status === 200 && order2.json?.status === 'failed' && !order2.json.licences && order2.json.amount === pro['1'].amount,
  'commande échouée : aucune licence (montant compris)');

console.log(failures ? `\n${failures} contrôle(s) en échec.` : '\nTout est conforme.');
process.exit(failures ? 1 : 0);
