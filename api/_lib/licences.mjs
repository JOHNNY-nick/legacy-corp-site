// Lecture, signature et envoi des licences d'une commande.
import { emailService } from './email/index.mjs';
import { licenceEmail, revocationEmail } from './email/modeles.mjs';
import { licencePayload, PREFIX_LICENCE, signToken } from './jetons.mjs';
import { productName } from './catalogue.mjs';
import { log } from './journal.mjs';

export async function orderLicences(db, signing, orderId) {
  const rows = await db.query(
    `SELECT * FROM licences WHERE order_id = $1 AND status = 'active' ORDER BY line_no, unit_no`,
    [orderId],
  );
  return Promise.all(rows.map(async (row) => ({
    licence: await signToken(PREFIX_LICENCE, signing, licencePayload(row)),
    licence_id: row.id,
    product: row.product,
    product_name: productName(row.product),
    edition: row.edition,
    seats: row.seats,
    expires_at: row.expires_at ? Math.floor(new Date(row.expires_at).getTime() / 1000) : null,
  })));
}

/** Prévient le client d'une révocation ; un échec est journalisé, jamais propagé. */
export async function sendRevocationEmail({ cfg }, order, reason, products) {
  if (!order.email) return;
  try {
    const message = revocationEmail({
      mode: cfg.mode,
      reason,
      orderId: order.id,
      productNames: products.map(productName),
      contactUrl: `${cfg.siteUrl}/#contact`,
    });
    await emailService(cfg).send({ to: order.email, ...message, idempotencyKey: `revocation:${order.id}:${reason}` });
  } catch (err) {
    log.error(`[licences] e-mail de révocation non envoyé pour ${order.id} : ${err.message}`);
  }
}

/**
 * Rétablissement MANUEL après un litige gagné (décision du 2026-12-01, spec § 7.5) :
 * seules les licences révoquées pour litige d'une commande « disputed » redeviennent actives ;
 * la commande repasse « paid ». Les postes révoqués ne sont pas rétablis : le client réactive
 * ses appareils (aucun poste n'est consommé en double). Renvoie les licences rétablies.
 */
export async function restoreDisputedOrder(db, orderId) {
  const [, restored] = await db.transaction([
    [`UPDATE orders SET status = 'paid' WHERE id = $1 AND status = 'disputed'`, [orderId]],
    [`UPDATE licences SET status = 'active', revoked_reason = NULL
      WHERE order_id = $1 AND status = 'revoked' AND revoked_reason = 'dispute'
        AND EXISTS (SELECT 1 FROM orders WHERE id = $1 AND status = 'paid')
      RETURNING id, product`, [orderId]],
  ]);
  return restored;
}

/** Envoie l'e-mail de licences ; un échec est journalisé, jamais propagé. */
export async function sendLicenceEmail({ cfg, db, signing }, orderId, email) {
  try {
    const licences = await orderLicences(db, signing, orderId);
    if (licences.length === 0) return;
    const message = licenceEmail({ mode: cfg.mode, licences });
    const sent = await emailService(cfg).send({ to: email, ...message, idempotencyKey: `licences:${orderId}` });
    // Adaptateur « aucun » (démonstration en ligne) : rien n'est parti, rien n'est marqué.
    if (sent?.id) await db.query(`UPDATE licences SET emailed_at = now() WHERE order_id = $1 AND emailed_at IS NULL`, [orderId]);
  } catch (err) {
    log.error(`[licences] e-mail non envoyé pour ${orderId} : ${err.message}`);
  }
}
