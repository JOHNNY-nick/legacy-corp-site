// POST /api/order — licences d'une commande, pour la page de succès (spec § 7.3, § 8.4).
import { context } from './_lib/contexte.mjs';
import { ApiError, clientIp, handler, json, readJson } from './_lib/http.mjs';
import { hit, ipBucket, limitsFor } from './_lib/limites.mjs';
import { isId, safeEqual, sha256Hex } from './_lib/encodage.mjs';
import { orderLicences } from './_lib/licences.mjs';

const SECRET_DAYS = 7; // [PROVISOIRE]
const SECRET = /^[A-Za-z0-9_-]{43}$/;

export default handler(['POST'], async (request, env) => {
  const { cfg, db, signing } = await context(env);
  await hit(db, await ipBucket(cfg, 'order', clientIp(request)), limitsFor(cfg).orderIp);
  const body = await readJson(request);
  const notFound = new ApiError(404, 'order_not_found', 'Commande introuvable.');
  if (!isId(body.order_id, 'ord') || typeof body.secret !== 'string' || !SECRET.test(body.secret)) throw notFound;

  const rows = await db.query(`SELECT * FROM orders WHERE id = $1 AND env = $2`, [body.order_id, cfg.env]);
  const order = rows[0];
  // Même réponse pour une commande inconnue et un secret faux (pas d'énumération).
  if (!safeEqual(await sha256Hex(body.secret), order ? order.secret_hash : '0'.repeat(64)) || !order) throw notFound;
  if (Date.now() - new Date(order.created_at).getTime() > SECRET_DAYS * 86400000) {
    throw new ApiError(410, 'order_secret_expired', 'Ce lien a expiré : vos licences vous ont été envoyées par e-mail.');
  }
  // Montant enregistré à la création de la commande (calculé par le serveur), pour tous les statuts.
  const amount = { amount: Number(order.amount_total), currency: order.currency };
  if (order.status === 'pending') return json(202, { status: 'pending', ...amount, mode: cfg.mode });
  if (order.status !== 'paid') return json(200, { status: order.status, ...amount, mode: cfg.mode });
  return json(200, {
    status: 'paid',
    ...amount,
    mode: cfg.mode,
    email: order.email,
    licences: await orderLicences(db, signing, order.id),
    // Vrai seulement si l'e-mail de licences est réellement parti (faux en démonstration en ligne).
    email_sent: (await db.query(
      `SELECT bool_and(emailed_at IS NOT NULL) AS ok FROM licences WHERE order_id = $1 AND status = 'active'`, [order.id],
    ))[0].ok === true,
  });
});
