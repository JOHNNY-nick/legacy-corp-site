// Démonstration EN LIGNE (DEMO_PUBLIC=1, décision du 2026-12-02 ; spec § 14 ter) : verrous de
// configuration, base marquée, clé test-demo-…, limites, purge à 30 jours, mode partout.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { generateKeyPairSync, randomBytes, randomUUID } from 'node:crypto';
import { readFileSync } from 'node:fs';

const worker = (await import('../worker.mjs')).default;
const { config, ConfigError } = await import('../_lib/config.mjs');
const { getDb } = await import('../_lib/db.mjs');
const { resetPurgeClock } = await import('../_lib/purge.mjs');
const { createStripe } = await import('../_lib/paiement/stripe.mjs');
const { priceCart } = await import('../_lib/catalogue.mjs');
const { loadSigningKey, signToken, PREFIX_LICENCE } = await import('../_lib/jetons.mjs');
const ref = await import('../_outils/verificateur-reference.mjs');

const pkcs8 = () => generateKeyPairSync('ec', { namedCurve: 'P-256' }).privateKey.export({ format: 'der', type: 'pkcs8' }).toString('base64url');
const PEPPER = randomBytes(32).toString('base64url');
const SITE = 'https://demo.exemple.test';

const DEMO = Object.freeze({
  DEMO_PUBLIC: '1',
  LICENCE_ENV: 'test',
  SITE_URL: SITE,
  LICENCE_SIGNING_KID: 'test-demo-unitaire',
  LICENCE_SIGNING_KEY: pkcs8(),
  SERVER_PEPPER: PEPPER,
  DATABASE_URL: 'pglite:memoire',
  PAYMENT_PROVIDER: 'simulateur',
  EMAIL_PROVIDER: 'aucun',
});
const LOCAL = Object.freeze({
  LICENCE_ENV: 'test',
  SITE_URL: 'http://127.0.0.1:5191',
  LICENCE_SIGNING_KID: 'test-local-unitaire',
  LICENCE_SIGNING_KEY: pkcs8(),
  SERVER_PEPPER: PEPPER,
  DATABASE_URL: 'pglite:memoire',
  PAYMENT_PROVIDER: 'simulateur',
  EMAIL_PROVIDER: 'aucun',
});
const PROD = Object.freeze({
  LICENCE_ENV: 'production',
  SITE_URL: 'https://www.exemple.test',
  LICENCE_SIGNING_KID: 'prod-unitaire',
  LICENCE_SIGNING_KEY: pkcs8(),
  SERVER_PEPPER: PEPPER,
  DATABASE_URL: 'pglite:memoire',
  PAYMENT_PROVIDER: 'simulateur',
  EMAIL_PROVIDER: 'aucun',
});

let ipCounter = 0;
async function post(env, path, body, { ip, origin, method = 'POST' } = {}) {
  const site = env.SITE_URL;
  const res = await worker.fetch(new Request(site + path, {
    method,
    headers: { 'Content-Type': 'application/json', 'x-real-ip': ip || `10.7.${Math.floor(ipCounter / 250)}.${ipCounter++ % 250}`, ...(origin ? { Origin: origin } : {}) },
    body: method === 'GET' ? undefined : JSON.stringify(body),
  }), env);
  const text = await res.text();
  return { status: res.status, headers: res.headers, body: text ? JSON.parse(text) : null };
}
const item = (seats = 1, quantity = 1) => ({ product: 'cleanslate-pro', edition: 'standard', seats, quantity });

async function db() {
  return getDb('pglite:memoire', 'test');
}

async function buyAndPay(env = DEMO, seats = 1) {
  const co = await post(env, '/api/checkout', { items: [item(seats)] });
  assert.equal(co.status, 200, JSON.stringify(co.body));
  const url = new URL(co.body.url);
  const q = Object.fromEntries(url.searchParams);
  const pay = await post(env, '/api/simulateur', { session: q.session, outcome: 'paid', email: 'demo@exemple.test' }, { origin: env.SITE_URL });
  assert.equal(pay.status, 200, JSON.stringify(pay.body));
  const order = await post(env, '/api/order', { order_id: q.commande, secret: q.secret });
  return { co, url, q, pay, order, licence: order.body.licences?.[0]?.licence };
}

test('configuration : seule la combinaison verrouillée est acceptée', () => {
  assert.equal(config({ ...DEMO }).demoPublic, true);
  const refused = {
    'LICENCE_ENV production': { LICENCE_ENV: 'production' },
    'Stripe': { PAYMENT_PROVIDER: 'stripe' },
    'e-mail console': { EMAIL_PROVIDER: 'console' },
    'SITE_URL http': { SITE_URL: 'http://demo.exemple.test' },
    'kid ordinaire': { LICENCE_SIGNING_KID: 'test-2026-12' },
    'clé Stripe présente': { STRIPE_SECRET_KEY: 'sk_test_x' },
    'secret Stripe présent': { STRIPE_WEBHOOK_SECRET: 'whsec_x' },
    'vérification simulée': { SIMULATEUR_VERIFICATION: '1' },
    'boîte e-mail locale': { EMAIL_CONSOLE_DIR: 'C:/x' },
    'limites de recette': { LOCAL_QA_LIMITS: '1' },
    'valeur ambiguë': { DEMO_PUBLIC: 'true' },
  };
  for (const [label, change] of Object.entries(refused)) {
    assert.throws(() => config({ ...DEMO, ...change }), ConfigError, label);
  }
  // Limites de recette : machine locale et mode test seulement.
  assert.equal(config({ ...LOCAL, LOCAL_QA_LIMITS: '1' }).localQa, true);
  assert.throws(() => config({ ...LOCAL, LOCAL_QA_LIMITS: '1', SITE_URL: 'https://demo.exemple.test' }), ConfigError);
  assert.throws(() => config({ ...PROD, LOCAL_QA_LIMITS: '1' }), ConfigError);
  // Aucun prestataire réel appelable en démonstration en ligne.
  assert.throws(() => createStripe({ demoPublic: true }), ConfigError);
});

test('base non marquée : aucune route ne répond (503), « mode » présent', async () => {
  const r = await post(DEMO, '/api/checkout', { items: [item()] });
  assert.equal(r.status, 503);
  assert.equal(r.body.mode, 'demonstration');
  // Mauvaise configuration (combinaison refusée) : 503 aussi.
  const bad = await post({ ...DEMO, PAYMENT_PROVIDER: 'stripe' }, '/api/checkout', { items: [item()] });
  assert.equal(bad.status, 503);
  // Marque posée (comme migrer.mjs --demo) : la démonstration répond.
  await (await db()).query(`INSERT INTO deployment (singleton, kind) VALUES (true, 'demonstration')`);
  assert.equal((await post(DEMO, '/api/checkout', { items: [item()] })).status, 200);
});

test('production : une base marquée « demonstration » est refusée', async () => {
  const r = await post(PROD, '/api/order', { order_id: 'ord_x', secret: 'x' });
  assert.equal(r.status, 503);
  assert.equal(r.body.mode, 'production');
});

test('parcours en ligne : paiement simulé, licence test-demo-…, aucun e-mail, « mode » partout', async () => {
  const { co, url, q, pay, order, licence } = await buyAndPay(DEMO, 3);
  assert.equal(co.body.mode, 'demonstration');
  assert.equal(co.body.amount, 2500);
  assert.equal(url.origin, SITE);
  assert.equal(url.pathname, '/boutique/paiement-demo/');
  assert.equal(pay.body.mode, 'demonstration');
  assert.equal(order.body.mode, 'demonstration');
  assert.equal(order.body.email_sent, false);
  assert.match(licence, /^LCL1\.test-demo-unitaire\./);
  // Autre origine refusée par le simulateur.
  const foreign = await post(DEMO, '/api/simulateur', { session: q.session, outcome: 'paid' }, { origin: 'https://attaquant.example' });
  assert.equal(foreign.status, 403);
  assert.equal(foreign.body.mode, 'demonstration');
  // Erreurs : « mode » aussi.
  assert.equal((await post(DEMO, '/api/inexistante', {})).body.mode, 'demonstration');
  assert.equal((await post(DEMO, '/api/checkout', null, { method: 'GET' })).body.mode, 'demonstration');
  assert.equal((await post(DEMO, '/api/checkout', { items: [] })).body.mode, 'demonstration');
});

test('licence de démonstration : refusée par toute version de Clean Slate Pro (clés épinglées)', async () => {
  const { licence } = await buyAndPay();
  const pinned = JSON.parse(readFileSync(new URL('../_data/cles-publiques.json', import.meta.url), 'utf8'));
  assert.ok(!pinned.keys.some((k) => k.kid.startsWith('test-demo-')), 'aucune clé test-demo- publiée');
  for (const env of ['test', 'production']) {
    const v = ref.verifyLicenceOffline(licence, { keys: ref.pinnedKeys(pinned, env), env, product: 'cleanslate-pro' });
    assert.equal(v.ok, false, env);
    assert.equal(v.reason, 'kid_inconnu', env);
  }
});

test('activation en ligne : licences test-demo-… seulement, postes et limites comme ailleurs', async () => {
  const { licence } = await buyAndPay();
  const device = { hash: ref.deviceHash('cleanslate-pro', randomUUID()), label: 'PC' };
  const act = await post(DEMO, '/api/activate', { licence, device, app: { product: 'cleanslate-pro' } });
  assert.equal(act.status, 200, JSON.stringify(act.body));
  assert.equal(act.body.mode, 'demonstration');
  assert.match(act.body.activation, /^LCA1\.test-demo-unitaire\./);
  const full = await post(DEMO, '/api/activate', { licence, device: { hash: ref.deviceHash('cleanslate-pro', randomUUID()) }, app: { product: 'cleanslate-pro' } });
  assert.equal(full.status, 409, '1 poste : le second appareil est refusé');
  // Dates de la liste des postes : ISO 8601 en UTC (§ 8.5) ; refresh_after / expires_at : secondes Unix.
  for (const a of full.body.error.activations) {
    assert.match(a.created_at, /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$/);
    assert.match(a.last_seen_at, /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$/);
  }
  assert.ok(Number.isSafeInteger(act.body.refresh_after) && Number.isSafeInteger(act.body.expires_at));
  const off = await post(DEMO, '/api/deactivate', { activation: act.body.activation });
  assert.equal(off.status, 200);
  assert.equal(off.body.mode, 'demonstration');

  // Licence signée par une autre clé de test (poste local) : refusée en ligne.
  const other = await loadSigningKey('test-local-unitaire', LOCAL.LICENCE_SIGNING_KEY);
  const forged = await signToken(PREFIX_LICENCE, other, { v: 1, typ: 'licence', env: 'test', lid: 'lic_x', prd: 'cleanslate-pro', edn: 'standard', seats: 5, iat: 1796083200, exp: null });
  const r = await post(DEMO, '/api/activate', { licence: forged, device, app: { product: 'cleanslate-pro' } });
  assert.equal(r.status, 400);
  // Et la licence de démonstration est refusée hors de la démonstration en ligne.
  const local = await post(LOCAL, '/api/activate', { licence, device, app: { product: 'cleanslate-pro' } });
  assert.equal(local.status, 400);

  // Limites anti-abus conservées : 30 activations par IP et par heure.
  let last;
  for (let i = 0; i < 31; i++) last = await post(DEMO, '/api/activate', { licence, device, app: { product: 'cleanslate-pro' } }, { ip: '198.51.100.9' });
  assert.equal(last.status, 429);
});

test('limites en ligne [PROVISOIRE] : 30 commandes par IP et par jour, 1 000 par jour au total', async () => {
  let last;
  for (let i = 0; i < 31; i++) last = await post(DEMO, '/api/checkout', { items: [item()] }, { ip: '198.51.100.30' });
  assert.equal(last.status, 429);
  assert.ok(Number(last.headers.get('retry-after')) > 0);
  // Plafond global atteint : même message pour tous.
  const day = new Date(Math.floor(Date.now() / 86400000) * 86400000).toISOString();
  await (await db()).query(`UPDATE rate_limits SET hits = 1000 WHERE bucket = 'checkout:global' AND window_start = $1`, [day]);
  const capped = await post(DEMO, '/api/checkout', { items: [item()] });
  assert.equal(capped.status, 429);
  assert.match(capped.body.error.message, /limite du jour/);
  await (await db()).query(`DELETE FROM rate_limits WHERE bucket = 'checkout:global'`);
});

test('recette locale (LOCAL_QA_LIMITS=1) : plus de 20 commandes par heure ; sans elle, 429', async () => {
  for (let i = 0; i < 25; i++) {
    const r = await post({ ...LOCAL, LOCAL_QA_LIMITS: '1' }, '/api/checkout', { items: [item()] }, { ip: '198.51.100.40' });
    assert.equal(r.status, 200, `commande ${i + 1}`);
  }
  let last;
  for (let i = 0; i < 21; i++) last = await post(LOCAL, '/api/checkout', { items: [item()] }, { ip: '198.51.100.41' });
  assert.equal(last.status, 429);
});

test('purge à 30 jours au fil des requêtes : commande, e-mail, licence et postes effacés', async () => {
  const old = await buyAndPay();
  const device = { hash: ref.deviceHash('cleanslate-pro', randomUUID()) };
  assert.equal((await post(DEMO, '/api/activate', { licence: old.licence, device, app: { product: 'cleanslate-pro' } })).status, 200);
  const recent = await buyAndPay();
  const d = await db();
  await d.query(`UPDATE orders SET created_at = now() - interval '31 days' WHERE id = $1`, [old.q.commande]);
  await d.query(`DELETE FROM rate_limits WHERE bucket = 'purge:demo'`);
  resetPurgeClock();
  await post(DEMO, '/api/order', { order_id: recent.q.commande, secret: recent.q.secret });
  assert.equal((await d.query(`SELECT 1 FROM orders WHERE id = $1`, [old.q.commande])).length, 0, 'commande ancienne effacée');
  assert.equal((await d.query(`SELECT 1 FROM licences WHERE order_id = $1`, [old.q.commande])).length, 0, 'licences effacées');
  assert.equal((await d.query(
    `SELECT 1 FROM activations a WHERE NOT EXISTS (SELECT 1 FROM licences l WHERE l.id = a.licence_id)`)).length, 0, 'aucun poste orphelin');
  assert.equal((await d.query(`SELECT 1 FROM orders WHERE id = $1`, [recent.q.commande])).length, 1, 'commande récente conservée');
  // Une seule purge par heure : la suivante attend.
  await d.query(`UPDATE orders SET created_at = now() - interval '31 days' WHERE id = $1`, [recent.q.commande]);
  resetPurgeClock();
  await post(DEMO, '/api/checkout', { items: [item()] });
  assert.equal((await d.query(`SELECT 1 FROM orders WHERE id = $1`, [recent.q.commande])).length, 1);
});

test('X-Robots-Tag: noindex, nofollow sur TOUTES les réponses /api en démonstration (erreurs comprises)', async () => {
  const cases = [
    ['succès', () => post(DEMO, '/api/checkout', { items: [item()] })],
    ['400', () => post(DEMO, '/api/checkout', { items: [] })],
    ['404 route inconnue', () => post(DEMO, '/api/inexistante', {})],
    ['405', () => post(DEMO, '/api/order', null, { method: 'GET' })],
    ['403 autre origine', () => post(DEMO, '/api/simulateur', { session: 'sim_x', outcome: 'paid' }, { origin: 'https://attaquant.example' })],
    ['503 configuration refusée', () => post({ ...DEMO, PAYMENT_PROVIDER: 'stripe' }, '/api/checkout', { items: [item()] })],
    ['démonstration locale', () => post(LOCAL, '/api/inexistante', {})],
  ];
  for (const [label, run] of cases) {
    const r = await run();
    assert.equal(r.headers.get('x-robots-tag'), 'noindex, nofollow', label);
    assert.equal(r.headers.get('content-type'), 'application/json; charset=utf-8', `${label} : en-têtes d'origine conservés`);
  }
  // Vraie production : l'en-tête n'est pas posé par ce mécanisme (décision réservée à la mise en ligne).
  assert.equal((await post(PROD, '/api/inexistante', {})).headers.get('x-robots-tag'), null);
});

test('prix « indicatifs » : achat de démonstration accepté sur le site PUBLIC (DEMO_PUBLIC)', async () => {
  const catalogue = JSON.parse(readFileSync(new URL('../_data/catalogue.json', import.meta.url), 'utf8'));
  const prices = catalogue.products['cleanslate-pro'].editions.standard.prices;
  for (const [seats, price] of Object.entries(prices)) {
    assert.equal(price.note, 'indicatif', `${seats} poste(s) : note « indicatif »`);
    const r = await post(DEMO, '/api/checkout', { items: [item(Number(seats))] });
    assert.equal(r.status, 200, `${seats} poste(s) : achat de démonstration accepté`);
    assert.equal(r.body.amount, price.amount);
  }
});

test('produits réservés à la démonstration (demo_only) : Kratos Entreprise 2 800 €, Pack Lyrics & Vocab 10 €', () => {
  const catalogue = JSON.parse(readFileSync(new URL('../_data/catalogue.json', import.meta.url), 'utf8'));
  const kratos = catalogue.products['kratos-entreprise'];
  const pack = catalogue.products['lyrics-vocab-pack'];
  for (const p of [kratos, pack]) {
    assert.equal(p.demo_only, true);
    assert.deepEqual(Object.keys(p.editions.standard.prices), ['1'], '1 seule offre : 1 poste');
    assert.equal(p.editions.standard.prices['1'].note, 'indicatif');
    assert.equal(p.editions.standard.licence_days, null, 'licence à vie');
  }
  assert.equal(kratos.editions.standard.prices['1'].amount, 280000);
  assert.equal(kratos.editions.standard.maintenance, 'Maintenance payante, sur devis');
  assert.equal(pack.editions.standard.prices['1'].amount, 1000);
  // Kratos Particulier : gratuit et sans licence, absent du catalogue de vente.
  assert.ok(!Object.keys(catalogue.products).some((k) => /particulier/.test(k)));
  // Vente réelle : refusés, même avec un prix sans note.
  const noNote = structuredClone(catalogue);
  delete noNote.products['kratos-entreprise'].editions.standard.prices['1'].note;
  for (const product of ['kratos-entreprise', 'lyrics-vocab-pack']) {
    const line = { product, edition: 'standard', seats: 1, quantity: 1 };
    assert.throws(() => priceCart([line], 'production'), (e) => e.code === 'not_for_sale', product);
    assert.throws(() => priceCart([line], 'production', noNote), (e) => e.code === 'not_for_sale', `${product} sans note`);
    assert.equal(priceCart([line], 'test').lines[0].seats, 1);
  }
  assert.match(priceCart([{ product: 'kratos-entreprise', edition: 'standard', seats: 1, quantity: 1 }], 'test').lines[0].name, /licence entreprise — 1 installation$/);
  assert.match(priceCart([{ product: 'lyrics-vocab-pack', edition: 'standard', seats: 1, quantity: 1 }], 'test').lines[0].name, /— 1 appareil$/);
});

test('panier de plusieurs produits (démo publique) : un total, une licence par ligne, activation', async () => {
  const items = [
    item(3),
    { product: 'kratos-entreprise', edition: 'standard', seats: 1, quantity: 1 },
    { product: 'lyrics-vocab-pack', edition: 'standard', seats: 1, quantity: 1 },
  ];
  const co = await post(DEMO, '/api/checkout', { items });
  assert.equal(co.status, 200, JSON.stringify(co.body));
  assert.equal(co.body.amount, 2500 + 280000 + 1000);
  const q = Object.fromEntries(new URL(co.body.url).searchParams);
  await post(DEMO, '/api/simulateur', { session: q.session, outcome: 'paid', email: 'demo@exemple.test' }, { origin: SITE });
  const order = await post(DEMO, '/api/order', { order_id: q.commande, secret: q.secret });
  assert.equal(order.body.status, 'paid');
  assert.equal(order.body.amount, 283500);
  const lic = order.body.licences;
  assert.deepEqual(lic.map((l) => [l.product, l.seats]).sort(), [['cleanslate-pro', 3], ['kratos-entreprise', 1], ['lyrics-vocab-pack', 1]]);
  assert.ok(lic.every((l) => /^LCL1\.test-demo-/.test(l.licence) && l.expires_at === null));
  assert.equal(lic.find((l) => l.product === 'kratos-entreprise').product_name, 'Kratos Entreprise');
  // Licence Kratos Entreprise : activable en démonstration (1 installation), pour ce produit seulement.
  const kratos = lic.find((l) => l.product === 'kratos-entreprise').licence;
  const device = { hash: ref.deviceHash('kratos-entreprise', randomUUID()) };
  assert.equal((await post(DEMO, '/api/activate', { licence: kratos, device, app: { product: 'cleanslate-pro' } })).status, 400);
  assert.equal((await post(DEMO, '/api/activate', { licence: kratos, device, app: { product: 'kratos-entreprise' } })).status, 200);
  const second = await post(DEMO, '/api/activate', { licence: kratos, device: { hash: ref.deviceHash('kratos-entreprise', randomUUID()) }, app: { product: 'kratos-entreprise' } });
  assert.equal(second.status, 409, '1 installation : la seconde est refusée');
  // Vente réelle : refus au calcul du panier (test « produits réservés à la démonstration »).
});

test('prix « indicatifs » : vendables en démonstration, refusés en vraie production', () => {
  for (const seats of [1, 3, 5]) {
    assert.equal(priceCart([item(seats)], 'test').lines[0].seats, seats);
    assert.throws(() => priceCart([item(seats)], 'production'), (e) => e.code === 'not_for_sale');
  }
  const cat = { currency: 'eur', products: { 'cleanslate-pro': { name: 'Pro', sellable: true, editions: { standard: { name: 'Pro', prices: {
    1: { amount: 1000, note: 'Indicatif' }, 3: { amount: 2500 } } } } } } };
  assert.throws(() => priceCart([item(1)], 'production', cat), (e) => e.code === 'not_for_sale');
  assert.equal(priceCart([item(3)], 'production', cat).total, 2500);
});
