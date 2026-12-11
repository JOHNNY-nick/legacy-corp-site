// Adaptateur Stripe sans réseau : signature, correspondance des événements, garde-fous.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { setupEnv } from './aide.mjs';

setupEnv({ PAYMENT_PROVIDER: 'stripe', STRIPE_SECRET_KEY: 'sk_test_exemple', STRIPE_WEBHOOK_SECRET: 'whsec_exemple' });
const { config } = await import('../_lib/config.mjs');
const { createStripe } = await import('../_lib/paiement/stripe.mjs');
const { signatureHeader } = await import('../_lib/paiement/signature.mjs');

const stripe = createStripe(config());
const headersFor = async (raw, secret = 'whsec_exemple', t) => new Headers({ 'stripe-signature': await signatureHeader(secret, raw, t) });
const check = async (raw, secret, t, adapter = stripe) => adapter.verifyWebhook(raw, await headersFor(raw, secret, t));
const evt = (type, object, livemode = false) => JSON.stringify({ id: `evt_${Math.random().toString(36).slice(2)}`, type, livemode, data: { object } });

test('session payée → payment_succeeded avec les champs utiles', async () => {
  const raw = evt('checkout.session.completed', {
    id: 'cs_test_1', client_reference_id: 'ord_X', payment_intent: 'pi_1', payment_status: 'paid',
    amount_total: 2500, currency: 'eur', customer_details: { email: 'a@b.fr' },
  });
  const e = await check(raw);
  assert.equal(e.kind, 'payment_succeeded');
  assert.equal(e.providerRef, 'cs_test_1');
  assert.equal(e.orderId, 'ord_X');
  assert.equal(e.paymentRef, 'pi_1');
  assert.equal(e.amount, 2500);
  assert.equal(e.email, 'a@b.fr');
});

test('paiement différé non encore payé, remboursement partiel : ignorés', async () => {
  assert.equal((await check(evt('checkout.session.completed', { id: 'cs', payment_status: 'unpaid' }))).kind, 'ignored');
  assert.equal((await check(evt('charge.refunded', { payment_intent: 'pi_1', refunded: false, amount_refunded: 100 }))).kind, 'ignored');
  assert.equal((await check(evt('charge.refunded', { payment_intent: 'pi_1', refunded: true }))).kind, 'refunded');
});

test('litiges Stripe : formels → disputed ; demandes de renseignements et litiges clos → ignorés', async () => {
  for (const status of ['needs_response', 'under_review', 'appeal_needs_response', 'appeal_under_review']) {
    const e = await check(evt('charge.dispute.created', { id: 'dp_1', charge: 'ch_1', payment_intent: 'pi_9', status }));
    assert.equal(e.kind, 'disputed', status);
    assert.equal(e.paymentRef, 'pi_9');
  }
  assert.equal((await check(evt('charge.dispute.updated', { payment_intent: 'pi_9', status: 'needs_response' }))).kind, 'disputed');
  for (const status of ['warning_needs_response', 'warning_under_review', 'warning_closed', 'won', 'lost', 'prevented']) {
    assert.equal((await check(evt('charge.dispute.created', { payment_intent: 'pi_9', status }))).kind, 'ignored', status);
  }
  const e = await check(evt('charge.dispute.created', { charge: 'ch_1', payment_intent: null, status: 'needs_response' }));
  assert.equal(e.kind, 'disputed');
  assert.equal(e.paymentRef, null);
});

test('signature : mauvais secret, horodatage ancien, événement de production refusés', async () => {
  const raw = evt('checkout.session.expired', { id: 'cs' });
  await assert.rejects(check(raw, 'whsec_autre'));
  await assert.rejects(check(raw, 'whsec_exemple', Math.floor(Date.now() / 1000) - 301));
  await assert.rejects(check(evt('checkout.session.expired', { id: 'cs' }, true)), /mode Stripe/);
});

test('clé de bac à sable rkcs_test_ acceptée en démonstration', async () => {
  process.env.STRIPE_SECRET_KEY = 'rkcs_test_exemple';
  try {
    assert.equal((await check(evt('checkout.session.expired', { id: 'cs' }), undefined, undefined, createStripe(config()))).kind, 'checkout_expired');
  } finally {
    process.env.STRIPE_SECRET_KEY = 'sk_test_exemple';
  }
});

test('mode démonstration : une clé Stripe de production est refusée', async () => {
  process.env.STRIPE_SECRET_KEY = 'sk_live_exemple';
  try {
    await assert.rejects(createStripe(config()).verifyWebhook('{}', new Headers()), /clé de test/);
  } finally {
    process.env.STRIPE_SECRET_KEY = 'sk_test_exemple';
  }
});
