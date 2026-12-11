// Adaptateur Stripe (Checkout hébergé), sans SDK : appels HTTPS directs (spec § 10.1).
// Sources : docs.stripe.com/api/checkout/sessions/create, …/sessions/object,
// …/api/events/types, …/api/charges/object, …/webhooks (consultées le 2026-12-01).
import { ConfigError } from '../config.mjs';
import { SignatureError, verifySignatureHeader } from './signature.mjs';

const API = 'https://api.stripe.com/v1';
// Statuts d'un litige formel (docs.stripe.com/api/disputes/object, consulté le 2026-12-01).
const FORMAL_DISPUTE = new Set(['needs_response', 'under_review', 'appeal_needs_response', 'appeal_under_review']);

function keys({ env, raw }) {
  const secretKey = raw.STRIPE_SECRET_KEY || '';
  const webhookSecret = raw.STRIPE_WEBHOOK_SECRET || '';
  // En démonstration, une clé de production est refusée : aucun paiement réel possible.
  // Clés de test : sk_test_, rk_test_, ou rkcs_test_ (bac à sable créé par `stripe sandbox create`).
  if (env === 'test' && !/^(sk|rk|rkcs)_test_/.test(secretKey)) throw new ConfigError('STRIPE_SECRET_KEY doit être une clé de test (sk_test_, rk_test_ ou rkcs_test_)');
  if (env === 'production' && !/^(sk|rk)_live_/.test(secretKey)) throw new ConfigError('STRIPE_SECRET_KEY doit être une clé de production');
  if (!webhookSecret.startsWith('whsec_')) throw new ConfigError('STRIPE_WEBHOOK_SECRET manquant ou invalide');
  return { secretKey, webhookSecret };
}

export function createStripe(cfg) {
  // Jamais en démonstration en ligne (double verrou avec config.mjs et paiement/index.mjs).
  if (cfg.demoPublic) throw new ConfigError('démonstration en ligne : Stripe interdit');
  return {
    name: 'stripe',
    requiresFetchAfterWebhook: false,

    async createCheckout({ order, lines, successUrl, cancelUrl }) {
      const { secretKey } = keys(cfg);
      const form = new URLSearchParams();
      form.set('mode', 'payment');
      form.set('success_url', successUrl);
      form.set('cancel_url', cancelUrl);
      form.set('client_reference_id', order.id);
      form.set('metadata[order_id]', order.id);
      lines.forEach((line, i) => {
        form.set(`line_items[${i}][quantity]`, String(line.quantity));
        form.set(`line_items[${i}][price_data][currency]`, order.currency);
        form.set(`line_items[${i}][price_data][unit_amount]`, String(line.unit_amount));
        form.set(`line_items[${i}][price_data][product_data][name]`, line.name);
      });
      const res = await fetch(`${API}/checkout/sessions`, {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${secretKey}`,
          'Content-Type': 'application/x-www-form-urlencoded',
          'Idempotency-Key': `checkout-${order.id}`,
        },
        body: form,
        signal: AbortSignal.timeout(15000),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok || typeof data.url !== 'string' || typeof data.id !== 'string') {
        throw new Error(`Stripe a refusé la session (HTTP ${res.status}, ${data.error?.type || 'inconnu'})`);
      }
      return { providerRef: data.id, url: data.url };
    },

    async verifyWebhook(rawBody, headers) {
      const { webhookSecret } = keys(cfg);
      await verifySignatureHeader(headers.get('stripe-signature'), webhookSecret, rawBody);
      let event;
      try {
        event = JSON.parse(rawBody);
      } catch {
        throw new SignatureError('corps illisible');
      }
      if (typeof event.id !== 'string' || typeof event.type !== 'string') throw new SignatureError('événement mal formé');
      // Un événement de production n'est jamais accepté en démonstration, et inversement.
      if (event.livemode !== (cfg.env === 'production')) throw new SignatureError('mode Stripe différent de LICENCE_ENV');
      const obj = event.data?.object || {};
      const base = { eventId: event.id };
      const session = () => ({
        ...base,
        providerRef: obj.id,
        orderId: obj.client_reference_id,
        paymentRef: typeof obj.payment_intent === 'string' ? obj.payment_intent : null,
        amount: obj.amount_total,
        currency: obj.currency,
        email: obj.customer_details?.email || null,
      });
      switch (event.type) {
        case 'checkout.session.completed':
          // Paiement différé : payment_status reste « unpaid » jusqu'à async_payment_succeeded.
          return obj.payment_status === 'paid' ? { ...session(), kind: 'payment_succeeded' } : { ...base, kind: 'ignored' };
        case 'checkout.session.async_payment_succeeded':
          return { ...session(), kind: 'payment_succeeded' };
        case 'checkout.session.async_payment_failed':
          return { ...session(), kind: 'payment_failed' };
        case 'checkout.session.expired':
          return { ...session(), kind: 'checkout_expired' };
        case 'charge.refunded':
          // « refunded » n'est vrai que pour un remboursement total.
          return obj.refunded === true && typeof obj.payment_intent === 'string'
            ? { ...base, kind: 'refunded', paymentRef: obj.payment_intent }
            : { ...base, kind: 'ignored' };
        case 'charge.dispute.created':
        case 'charge.dispute.updated':
          // Rétrofacturation (litige bancaire) : révocation. Les statuts warning_* ne sont que des
          // demandes de renseignements ; won, lost, prevented : litige clos, rien à faire ici.
          // Sans payment_intent, le litige ne peut pas être relié : journalisé « à traiter à la main ».
          return FORMAL_DISPUTE.has(obj.status)
            ? { ...base, kind: 'disputed', paymentRef: typeof obj.payment_intent === 'string' ? obj.payment_intent : null }
            : { ...base, kind: 'ignored' };
        default:
          return { ...base, kind: 'ignored' };
      }
    },

    async fetchPayment() {
      throw new Error('non utilisé pour Stripe');
    },
  };
}
