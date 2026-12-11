// POST /api/activate — active une licence sur un poste ou renouvelle son jeton (spec § 5, § 8.5).
import { context } from './_lib/contexte.mjs';
import { ApiError, clientIp, handler, json, readJson } from './_lib/http.mjs';
import { hit, ipBucket, limitsFor } from './_lib/limites.mjs';
import { hmacHex, newId, nowSeconds } from './_lib/encodage.mjs';
import { PREFIX_ACTIVATION, signToken } from './_lib/jetons.mjs';
import { LOCK, OFFLINE_GRACE_DAYS, readLicence, REFRESH_AFTER_DAYS, seatsUsed } from './_lib/postes.mjs';

const DEVICE_HASH = /^[A-Za-z0-9_-]{43}$/;
const DAY = 86400;

function cleanLabel(label) {
  if (label === undefined || label === null) return null;
  if (typeof label !== 'string') throw new ApiError(400, 'invalid_request', 'Nom de poste invalide.');
  const clean = label.replace(/[\u0000-\u001f\u007f-\u009f​-‏‪-‮⁦-⁩]/g, '').trim();
  return clean ? [...clean].slice(0, 64).join('') : null;
}

export default handler(['POST'], async (request, env) => {
  const { cfg, db, signing, keyring } = await context(env);
  await hit(db, await ipBucket(cfg, 'activate', clientIp(request)), limitsFor(cfg).activateIp);
  const body = await readJson(request);
  const lic = await readLicence(body.licence, cfg, keyring);
  if (!body.app || body.app.product !== lic.prd) throw new ApiError(400, 'wrong_product', "Cette licence n'est pas destinée à ce logiciel.");
  const device = body.device || {};
  if (typeof device.hash !== 'string' || !DEVICE_HASH.test(device.hash)) throw new ApiError(400, 'invalid_device', "Empreinte d'appareil invalide.");
  const label = cleanLabel(device.label);
  await hit(db, `activate:licence:${lic.lid}`, limitsFor(cfg).activateLicence);

  const rows = await db.query(`SELECT * FROM licences WHERE id = $1 AND env = $2`, [lic.lid, cfg.env]);
  const row = rows[0];
  if (!row) throw new ApiError(404, 'licence_not_found', 'Licence inconnue.');
  if (row.status !== 'active') throw new ApiError(403, 'licence_revoked', 'Cette licence a été révoquée.');
  const licenceExp = row.expires_at ? Math.floor(new Date(row.expires_at).getTime() / 1000) : null;
  const now = nowSeconds();
  if (licenceExp !== null && now >= licenceExp) throw new ApiError(403, 'licence_expired', 'Cette licence a expiré.');

  const deviceHmac = await hmacHex(cfg.pepper, `device|${device.hash}`);
  const findExisting = async () => (await db.query(
    `UPDATE activations SET last_seen_at = now(), label = COALESCE($3, label)
     WHERE licence_id = $1 AND device_hmac = $2 AND status = 'active' RETURNING id`,
    [row.id, deviceHmac, label],
  ))[0];

  let activationId;
  let renewed = true;
  const existing = await findExisting();
  if (existing) {
    activationId = existing.id;
  } else {
    const id = newId('act');
    const [, inserted] = await db.transaction([
      [LOCK, [row.id]],
      [
        `INSERT INTO activations (id, licence_id, device_hmac, label)
         SELECT $1, $2, $3, $4
         WHERE (SELECT count(*) FROM activations WHERE licence_id = $2 AND status = 'active') < $5
         ON CONFLICT DO NOTHING
         RETURNING id`,
        [id, row.id, deviceHmac, label, row.seats],
      ],
    ]);
    if (inserted.length > 0) {
      activationId = id;
      renewed = false;
    } else {
      // Course avec une activation simultanée du même appareil, ou postes épuisés.
      const again = await findExisting();
      if (!again) {
        const list = await db.query(
          `SELECT id, label, created_at, last_seen_at FROM activations
           WHERE licence_id = $1 AND status = 'active' ORDER BY created_at`,
          [row.id],
        );
        throw new ApiError(409, 'seat_limit_reached', 'Tous les postes de cette licence sont utilisés.', {
          seats: { used: list.length, total: row.seats },
          activations: list.map((a) => ({
            id: a.id,
            label: a.label,
            created_at: new Date(a.created_at).toISOString(),
            last_seen_at: new Date(a.last_seen_at).toISOString(),
          })),
        });
      }
      activationId = again.id;
    }
  }

  const exp = Math.min(now + OFFLINE_GRACE_DAYS * DAY, licenceExp ?? Infinity);
  const token = await signToken(PREFIX_ACTIVATION, signing, {
    v: 1,
    typ: 'activation',
    env: cfg.env,
    aid: activationId,
    lid: row.id,
    prd: row.product,
    edn: row.edition,
    dev: device.hash,
    iat: now,
    rfa: Math.min(now + REFRESH_AFTER_DAYS * DAY, exp),
    exp,
  });
  return json(200, {
    mode: cfg.mode,
    activation: token,
    activation_id: activationId,
    renewed,
    seats: { used: await seatsUsed(db, row.id), total: row.seats },
    refresh_after: Math.min(now + REFRESH_AFTER_DAYS * DAY, exp),
    expires_at: exp,
  });
});
