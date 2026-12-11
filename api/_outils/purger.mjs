// Purge des données selon les durées de conservation (spec § 11) [PROVISOIRE].
//   node _outils/purger.mjs           # base de api.env : durées de la vente réelle
//   node _outils/purger.mjs --demo    # base de la démonstration en ligne (demo.env) : 30 jours
//                                      # (même porte d'entrée que le Worker de purge planifiée,
//                                      # worker-purge.mjs ; la purge tourne aussi au fil des requêtes)
import { loadEnvFile } from './env.mjs';
import { getDb, closeDb } from '../_lib/db.mjs';
import { DEMO_RETENTION_DAYS, purgeDemoChecked, UnmarkedDatabaseError } from '../_lib/purge.mjs';

const demo = process.argv.includes('--demo');
const { path, loaded } = loadEnvFile();
if (demo && !loaded) {
  console.error(`Fichier de secrets de la démonstration introuvable : ${path}`);
  process.exit(1);
}
const db = await getDb(process.env.DATABASE_URL);

if (demo) {
  let counts;
  try {
    counts = await purgeDemoChecked(db);
  } catch (err) {
    if (!(err instanceof UnmarkedDatabaseError)) throw err;
    console.error(`Refus : ${err.message}.`);
    await closeDb();
    process.exit(1);
  }
  console.log(`Démonstration en ligne : conservation ${DEMO_RETENTION_DAYS} jours`);
  for (const [label, n] of counts) console.log(`${label} : ${n} supprimé(s)`);
} else {
  const steps = [
    ['compteurs de limites (48 h)', `DELETE FROM rate_limits WHERE window_start < now() - interval '48 hours' RETURNING 1`],
    ['notifications (90 j)', `DELETE FROM webhook_events WHERE received_at < now() - interval '90 days' RETURNING 1`],
    ['postes libérés (12 mois)', `DELETE FROM activations WHERE status <> 'active' AND deactivated_at < now() - interval '12 months' RETURNING 1`],
    ['commandes non payées (30 j)', `DELETE FROM orders WHERE status IN ('pending','failed','expired') AND created_at < now() - interval '30 days'
       AND NOT EXISTS (SELECT 1 FROM licences WHERE licences.order_id = orders.id) RETURNING 1`],
  ];
  for (const [label, sql] of steps) console.log(`${label} : ${(await db.query(sql)).length} supprimé(s)`);
}
await closeDb();
