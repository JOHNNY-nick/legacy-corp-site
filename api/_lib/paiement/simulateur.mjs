// Prestataire SIMULÉ (spec § 10.1) : tests hors ligne et démonstration du cours, y compris en
// ligne (décision du 2026-12-01), toujours signalée « Mode démonstration : aucun paiement réel ».
// Refusé dès que LICENCE_ENV n'est pas « test » : aucun paiement réel ne peut passer par lui,
// et il ne produit que des licences de test (env « test », kid « test-… »).
// Sans état : une session se reconstruit depuis la commande en base (Workers n'a pas de
// mémoire partagée entre requêtes). La table `sessions` ne sert qu'aux tests (états forcés).
import { ConfigError } from '../config.mjs';
import { hmacHex, newId } from '../encodage.mjs';
import { SignatureError, signatureHeader, verifySignatureHeader } from './signature.mjs';

/** États forcés par les tests (mode vérification) ; jamais nécessaire au fonctionnement. */
export const sessions = new Map();

export function guard(cfg) {
  if (cfg.env !== 'test') throw new ConfigError('le simulateur de paiement est réservé au mode test (démonstration)');
}

export function simulatorSecret(cfg) {
  return hmacHex(cfg.pepper, 'simulateur-webhook');
}

const paymentRefOf = (orderId) => `simpay_${orderId.slice(4)}`;

/** Session simulée reconstruite à partir d'une ligne de la table orders. */
export function sessionFromOrder(order) {
  return {
    ref: order.provider_ref,
    orderId: order.id,
    paymentRef: paymentRefOf(order.id),
    amount: order.amount_total,
    currency: order.currency,
  };
}

/** Construit une notification signée, comme le ferait un prestataire. */
export async function simulatedEvent(cfg, session, type, email) {
  guard(cfg);
  // Le « prestataire » enregistre l'état du paiement (relu par fetchPayment, tests).
  if (type === 'paid' || type === 'failed') Object.assign(session, { status: type, email });
  const raw = JSON.stringify({
    id: newId('evt'),
    type,
    session: session.ref,
    order_id: session.orderId,
    payment_ref: session.paymentRef,
    amount: session.amount,
    currency: session.currency,
    email,
  });
  return { raw, header: await signatureHeader(await simulatorSecret(cfg), raw) };
}

export function createSimulateur(cfg) {
  return {
    name: 'simulateur',
    // SIMULATEUR_VERIFICATION=1 imite un prestataire dont la notification ne fait pas foi.
    requiresFetchAfterWebhook: cfg.raw.SIMULATEUR_VERIFICATION === '1',

    async createCheckout({ order, successUrl, cancelUrl }) {
      guard(cfg);
      const ref = newId('sim');
      sessions.set(ref, { ref, orderId: order.id, paymentRef: paymentRefOf(order.id), amount: order.amount_total, currency: order.currency, successUrl, cancelUrl });
      // La page de paiement simulée reçoit les paramètres de retour (commande + secret) pour
      // renvoyer le visiteur sur la page de succès, comme le ferait un prestataire.
      const back = new URL(successUrl).searchParams;
      const url = new URL(`${cfg.siteUrl}/boutique/paiement-demo/`);
      url.searchParams.set('session', ref);
      url.searchParams.set('commande', back.get('commande'));
      url.searchParams.set('secret', back.get('secret'));
      return { providerRef: ref, url: url.toString() };
    },

    async verifyWebhook(rawBody, headers) {
      guard(cfg);
      await verifySignatureHeader(headers.get('x-simulateur-signature'), await simulatorSecret(cfg), rawBody);
      let e;
      try {
        e = JSON.parse(rawBody);
      } catch {
        throw new SignatureError('corps illisible');
      }
      const kinds = { paid: 'payment_succeeded', failed: 'payment_failed', expired: 'checkout_expired', refunded: 'refunded', disputed: 'disputed' };
      return {
        eventId: e.id,
        kind: kinds[e.type] || 'ignored',
        providerRef: e.session,
        orderId: e.order_id,
        paymentRef: e.payment_ref,
        amount: e.amount,
        currency: e.currency,
        email: e.email,
      };
    },

    async fetchPayment(ref) {
      guard(cfg);
      const s = sessions.get(ref);
      if (!s) throw new Error('session simulée inconnue');
      return { status: s.status || 'pending', amount: s.amount, currency: s.currency, email: s.email, paymentRef: s.paymentRef };
    },
  };
}
