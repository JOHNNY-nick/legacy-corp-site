// POST /api/simulateur — action de la page de paiement SIMULÉE (démonstration du cours).
// Mode test uniquement (refus en production) et seulement si PAYMENT_PROVIDER=simulateur.
// Elle n'écrit rien elle-même : elle fabrique une notification signée et la confie à
// /api/webhook, exactement comme le ferait un prestataire. Aucun paiement réel possible.
import { context } from './_lib/contexte.mjs';
import { ApiError, clientIp, handler, json, readJson } from './_lib/http.mjs';
import { hit, ipBucket, limitsFor } from './_lib/limites.mjs';
import { isId } from './_lib/encodage.mjs';
import { guard, sessionFromOrder, sessions, simulatedEvent } from './_lib/paiement/simulateur.mjs';
import webhook from './webhook.mjs';

export default handler(['POST'], async (request, env) => {
  const { cfg, db } = await context(env);
  guard(cfg);
  if (cfg.paymentProvider !== 'simulateur') throw new ApiError(404, 'not_found', 'Introuvable.');
  // Seule la page du site (même origine) déclenche une action.
  const origin = request.headers.get('origin');
  if (origin && origin !== cfg.siteUrl) throw new ApiError(403, 'forbidden', 'Origine refusée.');
  await hit(db, await ipBucket(cfg, 'simulateur', clientIp(request)), limitsFor(cfg).simulateurIp);
  const body = await readJson(request);
  if (!isId(body.session, 'sim') || !['paid', 'failed'].includes(body.outcome)) {
    throw new ApiError(400, 'invalid_request', 'Session ou action invalide.');
  }
  const email = typeof body.email === 'string' ? body.email.slice(0, 254) : '';
  const [order] = await db.query(
    `SELECT * FROM orders WHERE provider = 'simulateur' AND provider_ref = $1 AND env = $2`,
    [body.session, cfg.env],
  );
  if (!order) throw new ApiError(404, 'not_found', 'Session de paiement inconnue.');
  if (order.status !== 'pending') return json(200, { status: order.status, mode: cfg.mode });

  const session = sessions.get(order.provider_ref) ?? sessionFromOrder(order);
  const { raw, header } = await simulatedEvent(cfg, session, body.outcome, email);
  const res = await webhook.fetch(new Request(`${cfg.siteUrl}/api/webhook`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'x-simulateur-signature': header },
    body: raw,
  }), env);
  if (res.status !== 200) throw new ApiError(502, 'provider_error', 'La notification simulée a échoué.');
  return json(200, { status: body.outcome === 'paid' ? 'paid' : 'failed', mode: cfg.mode });
});
