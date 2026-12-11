// Conservation de la démonstration en ligne (spec § 11, § 14 ter ; décision du 2026-12-02) :
// commandes, adresses e-mail, licences et postes effacés 30 jours après la commande, quel que
// soit leur statut. Les fonctions Pages n'ont pas de tâche planifiée : la purge se fait au fil
// des requêtes, au plus une fois par heure (verrou en base), et à la main (purger.mjs --demo).

/** Durée de conservation des données de la démonstration en ligne (jours). */
export const DEMO_RETENTION_DAYS = 30;

const HOUR = 3600 * 1000;
let lastAttempt = 0;

/** Requêtes de purge de la démonstration, dans l'ordre des clés étrangères. */
export function demoPurgeQueries(days = DEMO_RETENTION_DAYS) {
  const old = `SELECT id FROM orders WHERE created_at < now() - make_interval(days => ${Number(days)})`;
  return [
    ['postes', `DELETE FROM activations WHERE licence_id IN (SELECT id FROM licences WHERE order_id IN (${old})) RETURNING 1`],
    ['licences', `DELETE FROM licences WHERE order_id IN (${old}) RETURNING 1`],
    ['commandes (avec l\'adresse e-mail)', `DELETE FROM orders WHERE id IN (${old}) RETURNING 1`],
    ['notifications', `DELETE FROM webhook_events WHERE received_at < now() - make_interval(days => ${Number(days)}) RETURNING 1`],
    ['compteurs de limites (48 h)', `DELETE FROM rate_limits WHERE window_start < now() - interval '48 hours' RETURNING 1`],
  ];
}

/** Exécute la purge (une transaction) ; renvoie le nombre de lignes supprimées par étape. */
export async function purgeDemo(db, days = DEMO_RETENTION_DAYS) {
  const queries = demoPurgeQueries(days);
  const results = await db.transaction(queries.map(([, sql]) => [sql, []]));
  return queries.map(([label], i) => [label, results[i].length]);
}

/** Marque de la base (table `deployment`) : « demonstration », ou null (absente ou table manquante). */
export async function readDeploymentMark(db) {
  try {
    return (await db.query(`SELECT kind FROM deployment WHERE singleton`))[0]?.kind ?? null;
  } catch {
    return null;
  }
}

export class UnmarkedDatabaseError extends Error {}

/**
 * Purge de la démonstration après contrôle de la marque : SEULE porte d'entrée des purges
 * planifiées et manuelles (purger.mjs --demo, worker-purge.mjs). Refus sur une base non
 * marquée « demonstration » (une purge de la vraie production serait une décision à part).
 */
export async function purgeDemoChecked(db, days = DEMO_RETENTION_DAYS) {
  if ((await readDeploymentMark(db)) !== 'demonstration') {
    throw new UnmarkedDatabaseError('base non marquée « demonstration » : purge refusée');
  }
  return purgeDemo(db, days);
}

/** Purge au fil des requêtes : au plus une tentative par heure et par instance, une par heure en base. */
export async function maybePurgeDemo(db, now = Date.now()) {
  if (now - lastAttempt < HOUR) return false;
  lastAttempt = now;
  const hour = new Date(Math.floor(now / HOUR) * HOUR).toISOString();
  const [row] = await db.query(
    `INSERT INTO rate_limits (bucket, window_start, hits) VALUES ('purge:demo', $1, 1)
     ON CONFLICT (bucket, window_start) DO UPDATE SET hits = rate_limits.hits + 1 RETURNING hits`,
    [hour],
  );
  if (row.hits !== 1) return false;
  await purgeDemo(db);
  return true;
}

/** Pour les tests : autorise une nouvelle tentative immédiate. */
export function resetPurgeClock() {
  lastAttempt = 0;
}
