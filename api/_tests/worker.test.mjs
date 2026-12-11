// Point d'entrée Cloudflare (worker.mjs), route du simulateur en ligne, portabilité du code.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { setupEnv } from './aide.mjs';

setupEnv();
const worker = (await import('../worker.mjs')).default;
const env = process.env;
const ORIGIN = 'http://127.0.0.1:5190';

let ip = 0;
async function post(path, body, headers = {}, e = env) {
  const res = await worker.fetch(new Request(ORIGIN + path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'x-real-ip': `10.9.0.${ip++ % 250}`, ...headers },
    body: JSON.stringify(body),
  }), e);
  return { status: res.status, body: await res.json() };
}

test('routage : routes /api déclarées, 404 JSON pour le reste, ressources statiques via ASSETS', async () => {
  assert.equal((await post('/api/inexistante', {})).status, 404);
  assert.equal((await post('/api/_lib/config.mjs', {})).status, 404);
  const assets = { ASSETS: { fetch: () => new Response('page statique') } };
  const res = await worker.fetch(new Request(`${ORIGIN}/vision/`), { ...env, ...assets });
  assert.equal(await res.text(), 'page statique');
});

test('démonstration en ligne : panier → page simulée → /api/simulateur → licence', async () => {
  const co = await post('/api/checkout', { items: [{ product: 'cleanslate-pro', edition: 'standard', seats: 1, quantity: 1 }] });
  assert.equal(co.status, 200);
  assert.equal(co.body.mode, 'demonstration');
  assert.equal(co.body.amount, 1000);
  assert.equal(co.body.currency, 'eur');
  const page = new URL(co.body.url);
  assert.equal(page.pathname, '/boutique/paiement-demo/');
  const session = page.searchParams.get('session');
  const pay = await post('/api/simulateur', { session, outcome: 'paid', email: 'demo@exemple.test' }, { Origin: ORIGIN });
  assert.equal(pay.status, 200);
  assert.equal(pay.body.status, 'paid');
  const order = await post('/api/order', { order_id: page.searchParams.get('commande'), secret: page.searchParams.get('secret') });
  assert.equal(order.body.status, 'paid');
  assert.match(order.body.licences[0].licence, /^LCL1\.test-/);
  assert.equal(order.body.email_sent, true, 'adaptateur console : e-mail « envoyé »');
  // Rejouer l'action ne crée rien de plus.
  const again = await post('/api/simulateur', { session, outcome: 'paid', email: 'demo@exemple.test' });
  assert.equal(again.body.status, 'paid');
  assert.equal((await post('/api/order', { order_id: page.searchParams.get('commande'), secret: page.searchParams.get('secret') })).body.licences.length, 1);
});

test('démonstration en ligne sans e-mail (adaptateur « aucun ») : email_sent = false', async () => {
  const e = { ...env, EMAIL_PROVIDER: 'aucun' };
  const co = await post('/api/checkout', { items: [{ product: 'cleanslate-pro', edition: 'standard', seats: 1, quantity: 1 }] }, {}, e);
  const page = new URL(co.body.url);
  await post('/api/simulateur', { session: page.searchParams.get('session'), outcome: 'paid', email: 'demo@exemple.test' }, {}, e);
  const order = await post('/api/order', { order_id: page.searchParams.get('commande'), secret: page.searchParams.get('secret') }, {}, e);
  assert.equal(order.body.status, 'paid');
  assert.equal(order.body.email_sent, false);
});

test('simulateur : autre origine refusée, production refusée, autre prestataire → 404', async () => {
  const co = await post('/api/checkout', { items: [{ product: 'cleanslate-pro', edition: 'standard', seats: 1, quantity: 1 }] });
  const session = new URL(co.body.url).searchParams.get('session');
  assert.equal((await post('/api/simulateur', { session, outcome: 'paid' }, { Origin: 'https://attaquant.example' })).status, 403);
  const prod = await post('/api/simulateur', { session, outcome: 'paid' }, {}, { ...env, LICENCE_ENV: 'production', LICENCE_SIGNING_KID: 'prod-x' });
  assert.equal(prod.status, 503);
  const stripe = await post('/api/simulateur', { session, outcome: 'paid' }, {}, { ...env, PAYMENT_PROVIDER: 'stripe' });
  assert.equal(stripe.status, 404);
  assert.equal((await post('/api/simulateur', { session: 'sim_inconnue', outcome: 'paid' })).status, 400);
});

test('portabilité Workers : aucun import Node.js statique ni process.env dans le code déployé', () => {
  const root = resolve(import.meta.dirname, '..');
  const seen = new Set();
  const visit = (file) => {
    if (seen.has(file)) return;
    seen.add(file);
    const src = readFileSync(file, 'utf8');
    assert.ok(!/^\s*import[^;]*from\s+['"]node:/m.test(src), `import node: statique dans ${file}`);
    assert.ok(!/\bprocess\.env\b/.test(src.replace(/\/\/.*$/gm, '').replace(/\/\*[\s\S]*?\*\//g, '')) || file.endsWith('config.mjs') || file.endsWith('journal.mjs'),
      `process.env dans ${file}`);
    assert.ok(!/\bBuffer\b/.test(src.replace(/\/\/.*$/gm, '')), `Buffer dans ${file}`);
    for (const [, rel] of src.matchAll(/^\s*import[^;]*from\s+['"](\.[^'"]+\.mjs)['"]/gm)) visit(resolve(dirname(file), rel));
  };
  visit(resolve(root, 'worker.mjs'));
  assert.ok(seen.size >= 15, `${seen.size} modules visités`);
  for (const f of seen) assert.ok(!/[\\/]_(dev|outils|tests)[\\/]/.test(f), `module hors déploiement importé : ${f}`);
});
