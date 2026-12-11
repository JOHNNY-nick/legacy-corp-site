// Prestataire dont la notification ne fait pas foi (spec § 8.3, étape 3) :
// le statut, le montant et l'e-mail viennent de l'API du prestataire, pas de la notification.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { call, setupEnv } from './aide.mjs';

setupEnv({ SIMULATEUR_VERIFICATION: '1' });
const checkout = await import('../checkout.mjs');
const webhook = await import('../webhook.mjs');
const { sessions, simulatedEvent } = await import('../_lib/paiement/simulateur.mjs');
const { config } = await import('../_lib/config.mjs');
const { context } = await import('../_lib/contexte.mjs');

const deliver = async (e) => {
  const { raw, header } = await e;
  return call(webhook, null, { raw, headers: { 'x-simulateur-signature': header } });
};

async function buy() {
  const r = await call(checkout, { items: [{ product: 'cleanslate-pro', edition: 'standard', seats: 1, quantity: 1 }] });
  return sessions.get(new URL(r.body.url).searchParams.get('session'));
}

async function count(orderId) {
  const { db } = await context();
  return (await db.query(`SELECT count(*)::int AS n FROM licences WHERE order_id = $1`, [orderId]))[0].n;
}

test('notification « payé » mais paiement encore en attente chez le prestataire : rien', async () => {
  const s = await buy();
  const e = simulatedEvent(config(), s, 'paid', 'a@exemple.test');
  s.status = 'pending';
  const r = await deliver(e);
  assert.equal(r.status, 200);
  assert.equal(r.body.pending, true);
  assert.equal(await count(s.orderId), 0);
  // La même notification, rejouée une fois le paiement confirmé, est traitée.
  s.status = 'paid';
  await deliver(e);
  assert.equal(await count(s.orderId), 1);
});

test('montant annoncé dans la notification ignoré : seul celui du prestataire compte', async () => {
  const s = await buy();
  const real = s.amount;
  s.amount = 1; // la notification ment
  const e = simulatedEvent(config(), s, 'paid', 'a@exemple.test');
  s.amount = real; // le prestataire, lui, a encaissé le vrai montant
  await deliver(e);
  assert.equal(await count(s.orderId), 1);
});
