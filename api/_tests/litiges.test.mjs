// Remboursements et litiges (décision du 2026-12-01) :
// rétrofacturation → révocation ; remboursement partiel → licence conservée ; total → révocation.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { call, fakeGuid, setupEnv } from './aide.mjs';

setupEnv();
const checkout = await import('../checkout.mjs');
const webhook = await import('../webhook.mjs');
const order = await import('../order.mjs');
const activate = await import('../activate.mjs');
const { sessions, simulatedEvent } = await import('../_lib/paiement/simulateur.mjs');
const { config } = await import('../_lib/config.mjs');
const { context } = await import('../_lib/contexte.mjs');
const ref = await import('../_outils/verificateur-reference.mjs');

const PRO = 'cleanslate-pro';
const deliver = async (e) => {
  const { raw, header } = await e;
  return call(webhook, null, { raw, headers: { 'x-simulateur-signature': header } });
};
const act = (licence) => call(activate, { licence, device: { hash: ref.deviceHash(PRO, fakeGuid()) }, app: { product: PRO } });

async function paidOrder() {
  const r = await call(checkout, { items: [{ product: PRO, edition: 'standard', seats: 3, quantity: 1 }] });
  const s = sessions.get(new URL(r.body.url).searchParams.get('session'));
  const success = new URL(s.successUrl);
  const ids = { order_id: success.searchParams.get('commande'), secret: success.searchParams.get('secret') };
  await deliver(simulatedEvent(config(), s, 'paid', 'client@exemple.test'));
  const licence = (await call(order, ids)).body.licences[0].licence;
  return { s, ids, licence };
}

async function state(orderId) {
  const { db } = await context();
  const [o] = await db.query(`SELECT status FROM orders WHERE id = $1`, [orderId]);
  const lic = await db.query(`SELECT status, revoked_reason FROM licences WHERE order_id = $1`, [orderId]);
  const acts = await db.query(`SELECT a.status FROM activations a JOIN licences l ON l.id = a.licence_id WHERE l.order_id = $1`, [orderId]);
  return { order: o.status, licences: lic, activations: acts.map((a) => a.status) };
}

test('rétrofacturation : licence et postes révoqués, commande « disputed »', async () => {
  const { s, ids, licence } = await paidOrder();
  assert.equal((await act(licence)).status, 200);
  assert.equal((await deliver(simulatedEvent(config(), s, 'disputed'))).status, 200);
  const st = await state(ids.order_id);
  assert.equal(st.order, 'disputed');
  assert.deepEqual(st.licences, [{ status: 'revoked', revoked_reason: 'dispute' }]);
  assert.deepEqual(st.activations, ['revoked']);
  const again = await act(licence);
  assert.equal(again.status, 403);
  assert.equal(again.body.error.code, 'licence_revoked');
  assert.equal((await call(order, ids)).body.status, 'disputed');
});

test('remboursement partiel : licence conservée, postes intacts', async () => {
  const { s, ids, licence } = await paidOrder();
  assert.equal((await act(licence)).status, 200);
  assert.equal((await deliver(simulatedEvent(config(), s, 'partially_refunded'))).status, 200);
  const st = await state(ids.order_id);
  assert.equal(st.order, 'paid');
  assert.deepEqual(st.licences, [{ status: 'active', revoked_reason: null }]);
  assert.deepEqual(st.activations, ['active']);
  assert.equal((await act(licence)).status, 200);
});

test('remboursement total : comportement inchangé (révocation)', async () => {
  const { s, ids, licence } = await paidOrder();
  await deliver(simulatedEvent(config(), s, 'refunded'));
  const st = await state(ids.order_id);
  assert.equal(st.order, 'refunded');
  assert.equal(st.licences[0].revoked_reason, 'refund');
  assert.equal((await act(licence)).body.error.code, 'licence_revoked');
});

const { outbox } = await import('../_lib/email/index.mjs');
const { restoreDisputedOrder } = await import('../_lib/licences.mjs');
const revocationMails = (orderId) => outbox.filter((m) => m.idempotencyKey?.startsWith(`revocation:${orderId}:`));

test('e-mail de révocation : rétrofacturation et remboursement total, ton neutre, sans clé', async () => {
  for (const [type, reason, words] of [['disputed', 'dispute', /contesté auprès de votre banque/], ['refunded', 'refund', /remboursé/]]) {
    const { s, ids } = await paidOrder();
    await deliver(simulatedEvent(config(), s, type));
    const mails = revocationMails(ids.order_id);
    assert.equal(mails.length, 1, type);
    const [m] = mails;
    assert.equal(m.to, 'client@exemple.test');
    assert.equal(m.idempotencyKey, `revocation:${ids.order_id}:${reason}`);
    assert.match(m.subject, /^\[DÉMONSTRATION\] Votre licence Clean Slate Pro n'est plus active$/);
    assert.match(m.text, words);
    assert.match(m.text, new RegExp(ids.order_id));
    assert.match(m.text, /Si vous pensez qu'il s'agit d'une erreur/);
    assert.match(m.text, /http:\/\/127\.0\.0\.1:5190\/#contact/);
    assert.ok(!/LCL1\.|LCA1\./.test(m.text + m.html), 'aucune clé de licence dans l\'e-mail');
  }
});

test('pas d\'e-mail de révocation : remboursement partiel, rejeu, litige après remboursement total', async () => {
  const a = await paidOrder();
  await deliver(simulatedEvent(config(), a.s, 'partially_refunded'));
  assert.equal(revocationMails(a.ids.order_id).length, 0);

  const b = await paidOrder();
  const e = simulatedEvent(config(), b.s, 'disputed');
  await deliver(e);
  await deliver(e);                                        // rejeu
  await deliver(simulatedEvent(config(), b.s, 'disputed')); // nouvel événement, rien à révoquer
  assert.equal(revocationMails(b.ids.order_id).length, 1);

  const c = await paidOrder();
  await deliver(simulatedEvent(config(), c.s, 'refunded'));
  await deliver(simulatedEvent(config(), c.s, 'disputed'));
  assert.deepEqual(revocationMails(c.ids.order_id).map((m) => m.idempotencyKey), [`revocation:${c.ids.order_id}:refund`]);
});

test('rétablissement manuel après litige gagné : licence de nouveau utilisable', async () => {
  const { s, ids, licence } = await paidOrder();
  await act(licence);
  await deliver(simulatedEvent(config(), s, 'disputed'));
  assert.equal((await act(licence)).status, 403);
  const { db } = await context();
  const restored = await restoreDisputedOrder(db, ids.order_id);
  assert.equal(restored.length, 1);
  const st = await state(ids.order_id);
  assert.equal(st.order, 'paid');
  assert.deepEqual(st.licences, [{ status: 'active', revoked_reason: null }]);
  assert.equal((await act(licence)).status, 200, 'réactivation possible');
  assert.equal((await restoreDisputedOrder(db, ids.order_id)).length, 0, 'idempotent');
});

test('rétablissement manuel refusé pour un remboursement total', async () => {
  const { s, ids } = await paidOrder();
  await deliver(simulatedEvent(config(), s, 'refunded'));
  const { db } = await context();
  assert.equal((await restoreDisputedOrder(db, ids.order_id)).length, 0);
  assert.equal((await state(ids.order_id)).order, 'refunded');
});

test('litige après remboursement total : la commande passe en « disputed », licences toujours révoquées', async () => {
  const { s, ids } = await paidOrder();
  await deliver(simulatedEvent(config(), s, 'refunded'));
  await deliver(simulatedEvent(config(), s, 'disputed'));
  const st = await state(ids.order_id);
  assert.equal(st.order, 'disputed');
  assert.equal(st.licences[0].status, 'revoked');
});
