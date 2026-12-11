// Tests de bout en bout hors ligne : simulateur de paiement + PGlite en mémoire.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { generateKeyPairSync } from 'node:crypto';
import { call, fakeGuid, setupEnv } from './aide.mjs';

setupEnv();
const checkout = await import('../checkout.mjs');
const webhook = await import('../webhook.mjs');
const order = await import('../order.mjs');
const activate = await import('../activate.mjs');
const deactivate = await import('../deactivate.mjs');
const { sessions, simulatedEvent, simulatorSecret } = await import('../_lib/paiement/simulateur.mjs');
const { signatureHeader } = await import('../_lib/paiement/signature.mjs');
const { config } = await import('../_lib/config.mjs');
const { context } = await import('../_lib/contexte.mjs');
const { outbox } = await import('../_lib/email/index.mjs');
const { priceCart } = await import('../_lib/catalogue.mjs');
const { loadSigningKey, signToken } = await import('../_lib/jetons.mjs');
const ref = await import('../_outils/verificateur-reference.mjs');

const PRO = 'cleanslate-pro';
const item = (seats, quantity = 1) => ({ product: PRO, edition: 'standard', seats, quantity });

async function buy(items) {
  const r = await call(checkout, { items });
  assert.equal(r.status, 200, JSON.stringify(r.body));
  const session = sessions.get(new URL(r.body.url).searchParams.get('session'));
  const success = new URL(session.successUrl);
  return { r, session, orderId: success.searchParams.get('commande'), secret: success.searchParams.get('secret') };
}

function event(session, type = 'paid', email = 'client@exemple.test') {
  return simulatedEvent(config(), session, type, email);
}

async function deliver(e) {
  const { raw, header } = await e;
  return call(webhook, null, { raw, headers: { 'x-simulateur-signature': header } });
}

async function licencesOf(orderId) {
  const { db } = await context();
  return db.query(`SELECT * FROM licences WHERE order_id = $1`, [orderId]);
}

async function paidLicence(seats) {
  const b = await buy([item(seats)]);
  await deliver(event(b.session));
  const o = await call(order, { order_id: b.orderId, secret: b.secret });
  return o.body.licences[0].licence;
}

async function pinned() {
  const { signing } = await context();
  return new Map([[signing.kid, signing.publicKey]]);
}

const act = (licence, guid, label = 'PC') =>
  call(activate, { licence, device: { hash: ref.deviceHash(PRO, guid), label }, app: { product: PRO, version: 't' } });

test('achat de bout en bout : commande, notification, licences, e-mail, vérification hors ligne', async () => {
  const b = await buy([item(3, 2)]);
  assert.equal(b.r.body.mode, 'demonstration');
  const pending = await call(order, { order_id: b.orderId, secret: b.secret });
  assert.equal(pending.status, 202);

  const w = await deliver(event(b.session));
  assert.equal(w.status, 200);
  const o = await call(order, { order_id: b.orderId, secret: b.secret });
  assert.equal(o.status, 200);
  assert.equal(o.body.status, 'paid');
  assert.equal(o.body.mode, 'demonstration');
  assert.equal(o.body.licences.length, 2);

  const keys = await pinned();
  for (const l of o.body.licences) {
    const v = ref.verifyLicenceOffline(l.licence, { keys, env: 'test', product: PRO });
    assert.ok(v.ok, v.reason);
    assert.equal(v.payload.seats, 3);
    assert.equal(v.payload.eml, 'client@exemple.test');
  }
  const mail = outbox.find((m) => m.idempotencyKey === `licences:${b.orderId}`);
  assert.ok(mail, 'e-mail de licences envoyé');
  assert.match(mail.subject, /^\[DÉMONSTRATION\]/);
  assert.match(mail.text, /Mode démonstration : aucun paiement réel/);
});

test('rejeu de notification : une seule série de licences', async () => {
  const b = await buy([item(1, 2)]);
  const e = event(b.session);
  assert.equal((await deliver(e)).status, 200);
  const again = await deliver(e);
  assert.equal(again.status, 200);
  assert.equal(again.body.duplicate, true);
  // Nouvelles notifications « payé » (autres identifiants), dont 10 simultanées.
  await Promise.all(Array.from({ length: 10 }, () => deliver(event(b.session))));
  assert.equal((await licencesOf(b.orderId)).length, 2);
  assert.equal(outbox.filter((m) => m.idempotencyKey === `licences:${b.orderId}`).length, 1);
});

test('notification refusée : signature fausse, horodatage trop ancien, en-tête absent', async () => {
  const b = await buy([item(1)]);
  const e = await event(b.session);
  assert.equal((await deliver({ raw: e.raw, header: e.header.replace(/v1=./, 'v1=0') })).status, 400);
  const old = await signatureHeader(await simulatorSecret(config()), e.raw, Math.floor(Date.now() / 1000) - 600);
  const r = await deliver({ raw: e.raw, header: old });
  assert.equal(r.status, 400);
  assert.equal(r.body.error.code, 'invalid_signature');
  assert.equal((await call(webhook, null, { raw: e.raw })).status, 400);
  assert.equal((await licencesOf(b.orderId)).length, 0);
});

test('montant payé différent : commande en échec, aucune licence', async () => {
  const b = await buy([item(3)]);
  b.session.amount = 1;
  await deliver(event(b.session));
  assert.equal((await licencesOf(b.orderId)).length, 0);
  const o = await call(order, { order_id: b.orderId, secret: b.secret });
  assert.equal(o.body.status, 'failed');
});

test('prix recalculés côté serveur : les prix envoyés par le client sont ignorés', async () => {
  const b = await buy([{ ...item(5), unit_amount: 1, price: 0, total: 0 }]);
  const { db } = await context();
  const [row] = await db.query(`SELECT amount_total FROM orders WHERE id = $1`, [b.orderId]);
  assert.equal(row.amount_total, 4000);
  assert.equal(b.r.body.amount, 4000, 'montant renvoyé = montant calculé par le serveur');
});

test('réponse de /api/checkout : montant total (centimes) et devise, calculés par le serveur', async () => {
  const b = await buy([item(3, 2), { ...item(1), amount: 1, currency: 'usd' }]);
  assert.equal(b.r.body.amount, 2500 * 2 + 1000);
  assert.equal(b.r.body.currency, 'eur');
  assert.equal(b.session.amount, b.r.body.amount, 'même montant que celui transmis au prestataire');
  const { db } = await context();
  const [row] = await db.query(`SELECT amount_total, currency FROM orders WHERE id = $1`, [b.orderId]);
  assert.deepEqual([row.amount_total, row.currency], [b.r.body.amount, b.r.body.currency]);
});

test('/api/order : montant et devise enregistrés, pour tous les statuts (pending, paid, failed)', async () => {
  const expected = { amount: 2500 * 2 + 1000, currency: 'eur' };
  const b = await buy([item(3, 2), item(1)]);
  const pending = await call(order, { order_id: b.orderId, secret: b.secret });
  assert.equal(pending.status, 202);
  assert.deepEqual([pending.body.status, pending.body.amount, pending.body.currency], ['pending', expected.amount, expected.currency]);
  await deliver(event(b.session));
  const paid = await call(order, { order_id: b.orderId, secret: b.secret });
  assert.deepEqual([paid.body.status, paid.body.amount, paid.body.currency], ['paid', expected.amount, expected.currency]);
  assert.equal(paid.body.licences.length, 3);

  const f = await buy([item(5)]);
  await deliver(event(f.session, 'failed'));
  const failed = await call(order, { order_id: f.orderId, secret: f.secret });
  assert.deepEqual([failed.body.status, failed.body.amount, failed.body.currency], ['failed', 4000, 'eur']);
  // Aucune information de commande sans le bon secret.
  const wrong = await call(order, { order_id: f.orderId, secret: 'A'.repeat(43) });
  assert.equal(wrong.status, 404);
  assert.equal(wrong.body.amount, undefined);
});

test('produits non vendables et options invalides', async () => {
  for (const product of ['kratos', 'clean-slate', 'lyrics-vocab']) {
    const r = await call(checkout, { items: [{ product, edition: 'standard', seats: 1, quantity: 1 }] });
    assert.equal(r.body.error.code, 'not_for_sale', product);
  }
  assert.equal((await call(checkout, { items: [{ ...item(1), product: 'inconnu' }] })).body.error.code, 'unknown_product');
  assert.equal((await call(checkout, { items: [{ ...item(1), product: '__proto__' }] })).body.error.code, 'unknown_product');
  assert.equal((await call(checkout, { items: [item(2)] })).body.error.code, 'invalid_option');
  assert.equal((await call(checkout, { items: [item(1, 11)] })).body.error.code, 'cart_too_large');
  assert.equal((await call(checkout, { items: [] })).body.error.code, 'invalid_request');
  assert.throws(() => priceCart([item(1)], 'production'), (e) => e.code === 'not_for_sale');
});

test('postes : activation, renouvellement, dépassement, libération', async () => {
  const licence = await paidLicence(1);
  const a = fakeGuid();
  const b = fakeGuid();
  const first = await act(licence, a);
  assert.equal(first.status, 200);
  assert.equal(first.body.renewed, false);
  const renew = await act(licence, a);
  assert.equal(renew.body.renewed, true);
  assert.equal(renew.body.seats.used, 1);
  assert.equal(renew.body.activation_id, first.body.activation_id);

  const full = await act(licence, b, 'PORTABLE');
  assert.equal(full.status, 409);
  assert.equal(full.body.error.code, 'seat_limit_reached');
  assert.equal(full.body.error.activations.length, 1);
  assert.equal(full.body.error.activations[0].label, 'PC');

  const off = await call(deactivate, { activation: first.body.activation });
  assert.equal(off.status, 200);
  assert.equal(off.body.seats.used, 0);
  assert.equal((await call(deactivate, { activation: first.body.activation })).body.error.code, 'already_deactivated');
  assert.equal((await act(licence, b)).status, 200);
});

test('jeton d\'activation : vérification hors ligne et copie sur un autre appareil', async () => {
  const licence = await paidLicence(1);
  const guid = fakeGuid();
  const r = await act(licence, guid);
  const keys = await pinned();
  const lic = ref.verifyLicenceOffline(licence, { keys, env: 'test', product: PRO }).payload;
  const ok = ref.verifyActivationOffline(r.body.activation, { keys, env: 'test', licence: lic, deviceHash: ref.deviceHash(PRO, guid) });
  assert.ok(ok.ok);
  assert.equal(ok.payload.exp - ok.payload.iat, 30 * 86400);
  assert.equal(ok.payload.rfa - ok.payload.iat, 7 * 86400);
  const copied = ref.verifyActivationOffline(r.body.activation, { keys, env: 'test', licence: lic, deviceHash: ref.deviceHash(PRO, fakeGuid()) });
  assert.equal(copied.reason, 'autre_appareil');
  const later = ref.verifyActivationOffline(r.body.activation, { keys, env: 'test', licence: lic, deviceHash: ref.deviceHash(PRO, guid), now: ok.payload.exp + 301 });
  assert.equal(later.reason, 'expire');
});

test('libération à distance et limite de 3 libérations par 30 jours', async () => {
  const licence = await paidLicence(1);
  for (let i = 0; i < 3; i++) {
    const a = await act(licence, fakeGuid());
    assert.equal(a.status, 200);
    const off = await call(deactivate, { licence, activation_id: a.body.activation_id });
    assert.equal(off.status, 200, JSON.stringify(off.body));
  }
  const a = await act(licence, fakeGuid());
  const off = await call(deactivate, { licence, activation_id: a.body.activation_id });
  assert.equal(off.status, 429);
  assert.equal(off.body.error.code, 'deactivation_limit');
  const other = await call(deactivate, { licence, activation_id: 'act_00000000000000000000000000' });
  assert.equal(other.body.error.code, 'activation_not_found');
});

test('activations simultanées : jamais plus de postes que prévu', async () => {
  const licence = await paidLicence(3);
  const results = await Promise.all(Array.from({ length: 10 }, () => act(licence, fakeGuid())));
  assert.equal(results.filter((r) => r.status === 200).length, 3);
  assert.equal(results.filter((r) => r.status === 409).length, 7);
});

test('licences falsifiées refusées', async () => {
  const licence = await paidLicence(1);
  const [p, kid, charge, sig] = licence.split('.');
  const payload = JSON.parse(Buffer.from(charge, 'base64url').toString('utf8'));
  const guid = fakeGuid();

  const more = Buffer.from(JSON.stringify({ ...payload, seats: 50 })).toString('base64url');
  assert.equal((await act(`${p}.${kid}.${more}.${sig}`, guid)).body.error.code, 'invalid_licence');
  assert.equal((await act(`${p}.${kid}.${charge}.${sig.slice(0, -4)}`, guid)).body.error.code, 'invalid_licence');
  assert.equal((await act(`${p}.test-autre.${charge}.${sig}`, guid)).body.error.code, 'unknown_key_id');
  assert.equal((await act(`LCA1.${kid}.${charge}.${sig}`, guid)).body.error.code, 'invalid_licence');

  const other = generateKeyPairSync('ec', { namedCurve: 'P-256' }).privateKey.export({ format: 'der', type: 'pkcs8' }).toString('base64url');
  const forged = await signToken('LCL1', { ...(await loadSigningKey(kid, other)), kid }, { ...payload, seats: 50 });
  assert.equal((await act(forged, guid)).body.error.code, 'invalid_licence');

  const { signing } = await context();
  const prod = await signToken('LCL1', signing, { ...payload, env: 'production' });
  assert.equal((await act(prod, guid)).body.error.code, 'wrong_environment');
  const ghost = await signToken('LCL1', signing, { ...payload, lid: 'lic_00000000000000000000000000' });
  assert.equal((await act(ghost, guid)).body.error.code, 'licence_not_found');
  const wrong = await call(activate, { licence, device: { hash: ref.deviceHash(PRO, guid) }, app: { product: 'lyrics-vocab' } });
  assert.equal(wrong.body.error.code, 'wrong_product');
  const badDevice = await call(activate, { licence, device: { hash: 'court' }, app: { product: PRO } });
  assert.equal(badDevice.body.error.code, 'invalid_device');
});

test('remboursement total : licence et postes révoqués', async () => {
  const b = await buy([item(1)]);
  await deliver(event(b.session));
  const lic = (await call(order, { order_id: b.orderId, secret: b.secret })).body.licences[0].licence;
  assert.equal((await act(lic, fakeGuid())).status, 200);
  await deliver(event(b.session, 'refunded'));
  const r = await act(lic, fakeGuid());
  assert.equal(r.status, 403);
  assert.equal(r.body.error.code, 'licence_revoked');
  assert.equal((await call(order, { order_id: b.orderId, secret: b.secret })).body.status, 'refunded');
});

test('page de succès : secret faux et commande inconnue donnent la même réponse', async () => {
  const b = await buy([item(1)]);
  const wrong = await call(order, { order_id: b.orderId, secret: 'A'.repeat(43) });
  const unknown = await call(order, { order_id: 'ord_00000000000000000000000000', secret: b.secret });
  assert.equal(wrong.status, 404);
  assert.deepEqual(wrong.body, unknown.body);
});

test('conventions HTTP : méthode, type de contenu, taille, JSON', async () => {
  assert.equal((await call(checkout, null, { method: 'GET' })).status, 405);
  assert.equal((await call(checkout, null, { raw: '{"items":[]}', headers: { 'Content-Type': 'text/plain' } })).status, 415);
  assert.equal((await call(checkout, null, { raw: `{"x":"${'a'.repeat(9000)}"}` })).status, 413);
  assert.equal((await call(checkout, null, { raw: '{pas du json' })).body.error.code, 'invalid_json');
  const r = await call(checkout, { items: [item(1)] });
  assert.equal(r.headers.get('cache-control'), 'no-store');
  assert.equal(r.headers.get('access-control-allow-origin'), null);
});

test('limite par IP : 429 avec Retry-After', async () => {
  let last;
  for (let i = 0; i < 21; i++) last = await call(checkout, { items: [item(1)] }, { ip: '192.0.2.77' });
  assert.equal(last.status, 429);
  assert.ok(Number(last.headers.get('retry-after')) > 0);
});

test('prix provisoires : aucun des trois prix ne se vend en production ; sans marqueur, vente possible', () => {
  for (const seats of [1, 3, 5]) {
    assert.throws(() => priceCart([item(seats)], 'production'), (e) => e.code === 'not_for_sale', `${seats} poste(s)`);
    assert.equal(priceCart([item(seats)], 'test').lines[0].seats, seats);
  }
  const cat = {
    currency: 'eur',
    products: { [PRO]: { name: 'Pro', sellable: true, editions: { standard: { name: 'Pro', prices: {
      1: { amount: 1000 }, 3: { amount: 2500, note: '[PROVISOIRE]' } } } } } },
  };
  assert.equal(priceCart([item(1)], 'production', cat).total, 1000);
  assert.throws(() => priceCart([item(3)], 'production', cat), (e) => e.code === 'not_for_sale');
  const edMarked = structuredClone(cat);
  edMarked.products[PRO].editions.standard.name = 'Pro [PROVISOIRE]';
  assert.throws(() => priceCart([item(1)], 'production', edMarked), (e) => e.code === 'not_for_sale');
});
