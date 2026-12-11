// POST /api/webhook — notifications du prestataire de paiement (spec § 7, § 8.3).
// Signature vérifiée sur le corps brut ; idempotent (webhook_events + transitions conditionnelles).
import { context } from './_lib/contexte.mjs';
import { ConfigError } from './_lib/config.mjs';
import { ApiError, handler, json, readText } from './_lib/http.mjs';
import { isId, newId } from './_lib/encodage.mjs';
import { paymentProvider } from './_lib/paiement/index.mjs';
import { sendLicenceEmail, sendRevocationEmail } from './_lib/licences.mjs';
import { log } from './_lib/journal.mjs';

const EMAIL = /^[^\s@<>"',;]{1,64}@[^\s@<>"',;]{1,190}\.[A-Za-z]{2,}$/;
const RECORD_EVENT = `INSERT INTO webhook_events (provider, event_id) VALUES ($1, $2) ON CONFLICT DO NOTHING`;

export default handler(['POST'], async (request, env) => {
  const ctx = await context(env);
  const { cfg, db } = ctx;
  const provider = paymentProvider(cfg);
  const raw = await readText(request, 256 * 1024);

  let evt;
  try {
    evt = await provider.verifyWebhook(raw, request.headers);
  } catch (err) {
    if (err instanceof ApiError || err instanceof ConfigError) throw err;
    log.warn(`[webhook] notification refusée : ${err.message}`);
    throw new ApiError(400, 'invalid_signature', 'Signature invalide.');
  }
  if (typeof evt.eventId !== 'string' || evt.eventId.length === 0 || evt.eventId.length > 255) {
    throw new ApiError(400, 'invalid_signature', 'Événement sans identifiant.');
  }
  const recordParams = [provider.name, evt.eventId];
  const seen = await db.query(`SELECT 1 FROM webhook_events WHERE provider = $1 AND event_id = $2`, recordParams);
  if (seen.length > 0) return json(200, { mode: cfg.mode, received: true, duplicate: true });

  const done = async () => {
    await db.query(RECORD_EVENT, recordParams);
    return json(200, { mode: cfg.mode, received: true });
  };

  // Commande concernée.
  let order = null;
  if (evt.kind === 'refunded' || evt.kind === 'disputed') {
    const rows = await db.query(`SELECT * FROM orders WHERE provider = $1 AND provider_payment_ref = $2`, [provider.name, evt.paymentRef]);
    order = rows[0] || null;
  } else if (evt.kind !== 'ignored' && isId(evt.orderId, 'ord')) {
    const rows = await db.query(`SELECT * FROM orders WHERE id = $1 AND provider = $2`, [evt.orderId, provider.name]);
    order = rows[0] || null;
    // La session doit être celle créée pour cette commande.
    if (order && order.provider_ref !== evt.providerRef) order = null;
  }
  if (!order || order.env !== cfg.env) {
    if (evt.kind === 'refunded' || evt.kind === 'disputed') {
      log.error(`[webhook] ${evt.kind} sans commande correspondante (${provider.name}) : à traiter à la main`);
    } else if (evt.kind !== 'ignored') {
      log.warn(`[webhook] ${evt.kind} sans commande correspondante (${provider.name})`);
    }
    return done();
  }

  // Prestataires dont la notification ne fait pas foi : le statut est relu auprès de leur API
  // (spec § 8.3, étape 3). Statut encore en attente : rien n'est enregistré, la prochaine
  // notification sera traitée.
  if (provider.requiresFetchAfterWebhook && (evt.kind === 'payment_succeeded' || evt.kind === 'payment_failed')) {
    let p;
    try {
      p = await provider.fetchPayment(order.provider_ref);
    } catch (err) {
      log.error(`[webhook] statut de paiement non vérifiable : ${err.message}`);
      throw new ApiError(502, 'provider_error', 'Statut de paiement indisponible.');
    }
    if (p.status !== 'paid' && p.status !== 'failed') return json(200, { mode: cfg.mode, received: true, pending: true });
    evt = {
      ...evt,
      kind: p.status === 'paid' ? 'payment_succeeded' : 'payment_failed',
      amount: p.amount,
      currency: p.currency,
      email: p.email ?? evt.email,
      paymentRef: p.paymentRef ?? evt.paymentRef,
    };
  }

  switch (evt.kind) {
    case 'payment_succeeded': {
      if (order.status !== 'pending') return done();
      const email = typeof evt.email === 'string' ? evt.email.trim().toLowerCase() : '';
      const mismatch = evt.amount !== order.amount_total || String(evt.currency).toLowerCase() !== order.currency;
      if (mismatch || !EMAIL.test(email) || email.length > 254) {
        const reason = mismatch ? 'amount_mismatch' : 'missing_email';
        log.error(`[webhook] commande ${order.id} refusée : ${reason}`);
        await db.transaction([
          [`UPDATE orders SET status = 'failed', status_reason = $2 WHERE id = $1 AND status = 'pending'`, [order.id, reason]],
          [RECORD_EVENT, recordParams],
        ]);
        return json(200, { mode: cfg.mode, received: true });
      }
      const issuedAt = new Date(Math.floor(Date.now() / 1000) * 1000);
      const units = [];
      for (const line of order.items) {
        const expiresAt = line.licence_days ? new Date(issuedAt.getTime() + line.licence_days * 86400000).toISOString() : null;
        for (let unit = 1; unit <= line.quantity; unit++) {
          units.push({ id: newId('lic'), line_no: line.line_no, unit_no: unit, product: line.product, edition: line.edition, seats: line.seats, expires_at: expiresAt });
        }
      }
      const [created] = await db.transaction([
        [
          `WITH upd AS (
             UPDATE orders SET status = 'paid', paid_at = now(), email = $2, provider_payment_ref = $3
             WHERE id = $1 AND status = 'pending' RETURNING id, email, env)
           INSERT INTO licences (id, env, order_id, line_no, unit_no, product, edition, seats, email, issued_at, expires_at)
           SELECT x.id, upd.env, upd.id, x.line_no, x.unit_no, x.product, x.edition, x.seats, upd.email, $4::timestamptz, x.expires_at
           FROM upd, jsonb_to_recordset($5::jsonb)
             AS x(id text, line_no int, unit_no int, product text, edition text, seats int, expires_at timestamptz)
           ON CONFLICT DO NOTHING
           RETURNING id`,
          [order.id, email, evt.paymentRef || null, issuedAt.toISOString(), JSON.stringify(units)],
        ],
        [RECORD_EVENT, recordParams],
      ]);
      if (created.length > 0) await sendLicenceEmail(ctx, order.id, email);
      return json(200, { mode: cfg.mode, received: true });
    }
    case 'payment_failed':
    case 'checkout_expired': {
      const status = evt.kind === 'payment_failed' ? 'failed' : 'expired';
      await db.transaction([
        [`UPDATE orders SET status = $2 WHERE id = $1 AND status = 'pending'`, [order.id, status]],
        [RECORD_EVENT, recordParams],
      ]);
      return json(200, { mode: cfg.mode, received: true });
    }
    case 'refunded':
    case 'disputed': {
      // Remboursement total ou rétrofacturation : licences et postes révoqués (spec § 7.2).
      // Un remboursement partiel n'arrive jamais ici (l'adaptateur le classe « ignored »).
      const [status, reason] = evt.kind === 'refunded' ? ['refunded', 'refund'] : ['disputed', 'dispute'];
      const [, , revoked] = await db.transaction([
        [`UPDATE orders SET status = $2 WHERE id = $1 AND status IN ('paid', 'refunded')`, [order.id, status]],
        [`UPDATE activations SET status = 'revoked', deactivated_at = now()
          WHERE status = 'active' AND licence_id IN (SELECT id FROM licences WHERE order_id = $1)`, [order.id]],
        [`UPDATE licences SET status = 'revoked', revoked_reason = $2 WHERE order_id = $1 AND status = 'active'
          RETURNING product`, [order.id, reason]],
        [RECORD_EVENT, recordParams],
      ]);
      // Le client n'est prévenu que si des licences viennent effectivement d'être révoquées
      // (pas de second e-mail pour un litige après remboursement total, ni pour un rejeu).
      if (revoked.length > 0) {
        log.warn(`[webhook] commande ${order.id} : ${revoked.length} licence(s) révoquée(s) (${reason})`);
        await sendRevocationEmail(ctx, order, reason, revoked.map((r) => r.product));
      }
      return json(200, { mode: cfg.mode, received: true });
    }
    default:
      return done();
  }
});
