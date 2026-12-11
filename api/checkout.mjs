// POST /api/checkout — crée une commande et renvoie l'URL de paiement (spec § 8.2).
import { context } from './_lib/contexte.mjs';
import { ApiError, clientIp, handler, json, readJson } from './_lib/http.mjs';
import { hit, ipBucket, limitsFor } from './_lib/limites.mjs';
import { priceCart } from './_lib/catalogue.mjs';
import { newId, randomSecret, sha256Hex } from './_lib/encodage.mjs';
import { paymentProvider } from './_lib/paiement/index.mjs';
import { log } from './_lib/journal.mjs';

export default handler(['POST'], async (request, env) => {
  const { cfg, db } = await context(env);
  const limits = limitsFor(cfg);
  await hit(db, await ipBucket(cfg, 'checkout', clientIp(request)), limits.checkoutIp);
  // Démonstration en ligne : plafond global de commandes par jour (tous visiteurs).
  if (limits.checkoutGlobal) {
    await hit(db, 'checkout:global', limits.checkoutGlobal, 'La démonstration a atteint sa limite du jour, réessayez demain.');
  }
  const body = await readJson(request);
  const { lines, currency, total } = priceCart(body.items, cfg.env);
  const provider = paymentProvider(cfg);

  const order = { id: newId('ord'), currency, amount_total: total };
  const secret = randomSecret();
  await db.query(
    `INSERT INTO orders (id, env, status, provider, currency, amount_total, items, secret_hash)
     VALUES ($1, $2, 'pending', $3, $4, $5, $6::jsonb, $7)`,
    [order.id, cfg.env, provider.name, currency, total, JSON.stringify(lines), await sha256Hex(secret)],
  );

  const successUrl = `${cfg.siteUrl}/boutique/succes/?commande=${order.id}&secret=${secret}`;
  const cancelUrl = `${cfg.siteUrl}/boutique/`;
  let session;
  try {
    session = await provider.createCheckout({ order, lines, successUrl, cancelUrl });
  } catch (err) {
    log.error(`[checkout] prestataire : ${err.message}`);
    await db.query(`UPDATE orders SET status = 'failed', status_reason = 'provider_error' WHERE id = $1`, [order.id]);
    throw new ApiError(502, 'provider_error', 'Le service de paiement est indisponible, réessayez plus tard.');
  }
  // Démonstration en ligne : la page de paiement est TOUJOURS la page simulée, sur la même origine.
  if (cfg.demoPublic && !session.url.startsWith(`${cfg.siteUrl}/boutique/paiement-demo/?`)) {
    log.error('[checkout] démonstration : adresse de paiement inattendue');
    await db.query(`UPDATE orders SET status = 'failed', status_reason = 'provider_error' WHERE id = $1`, [order.id]);
    throw new ApiError(502, 'provider_error', 'Le service de paiement est indisponible, réessayez plus tard.');
  }
  await db.query(`UPDATE orders SET provider_ref = $2 WHERE id = $1`, [order.id, session.providerRef]);
  // Montant total calculé ici, depuis le catalogue (jamais repris du client), pour affichage.
  return json(200, { order_id: order.id, url: session.url, amount: total, currency, mode: cfg.mode });
});
