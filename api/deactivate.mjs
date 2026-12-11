// POST /api/deactivate — libère un poste (spec § 8.6).
import { context } from './_lib/contexte.mjs';
import { ApiError, clientIp, handler, json, readJson } from './_lib/http.mjs';
import { DEACTIVATIONS_PER_30_DAYS, hit, ipBucket, limitsFor } from './_lib/limites.mjs';
import { isId } from './_lib/encodage.mjs';
import { LOCK, readActivation, readLicence, seatsUsed } from './_lib/postes.mjs';

export default handler(['POST'], async (request, env) => {
  const { cfg, db, keyring } = await context(env);
  await hit(db, await ipBucket(cfg, 'deactivate', clientIp(request)), limitsFor(cfg).deactivateIp);
  const body = await readJson(request);

  let licenceId;
  let activationId;
  if (body.activation !== undefined) {
    // Depuis l'appareil : jeton signé, accepté même expiré.
    const act = await readActivation(body.activation, cfg, keyring);
    licenceId = act.lid;
    activationId = act.aid;
  } else if (body.licence !== undefined) {
    // Depuis un autre appareil : licence + identifiant du poste à libérer.
    licenceId = (await readLicence(body.licence, cfg, keyring)).lid;
    if (!isId(body.activation_id, 'act')) throw new ApiError(404, 'activation_not_found', 'Poste introuvable.');
    activationId = body.activation_id;
  } else {
    throw new ApiError(400, 'invalid_request', 'Jeton d\'activation ou licence attendu.');
  }

  const rows = await db.query(
    `SELECT a.status, l.seats FROM activations a JOIN licences l ON l.id = a.licence_id
     WHERE a.id = $1 AND a.licence_id = $2 AND l.env = $3`,
    [activationId, licenceId, cfg.env],
  );
  const current = rows[0];
  if (!current) throw new ApiError(404, 'activation_not_found', 'Poste introuvable.');
  if (current.status !== 'active') throw new ApiError(409, 'already_deactivated', 'Ce poste est déjà libéré.');

  const [, updated] = await db.transaction([
    [LOCK, [licenceId]],
    [
      `UPDATE activations SET status = 'deactivated', deactivated_at = now()
       WHERE id = $1 AND status = 'active'
         AND (SELECT count(*) FROM activations
              WHERE licence_id = $2 AND status = 'deactivated'
                AND deactivated_at > now() - interval '30 days') < $3
       RETURNING id`,
      [activationId, licenceId, DEACTIVATIONS_PER_30_DAYS],
    ],
  ]);
  if (updated.length === 0) {
    const again = await db.query(`SELECT status FROM activations WHERE id = $1`, [activationId]);
    if (again[0]?.status !== 'active') throw new ApiError(409, 'already_deactivated', 'Ce poste est déjà libéré.');
    throw new ApiError(429, 'deactivation_limit', `Pas plus de ${DEACTIVATIONS_PER_30_DAYS} libérations de poste par période de 30 jours.`);
  }
  return json(200, { mode: cfg.mode, deactivated: true, seats: { used: await seatsUsed(db, licenceId), total: current.seats } });
});
