// Worker SÉPARÉ de purge planifiée de la démonstration en ligne (décision du 2026-12-03, P14 ;
// spec § 14 ter). Il ne fait QUE la purge à 30 jours, une fois par jour (déclencheur planifié,
// wrangler-purge.jsonc), sur la base Neon DÉDIÉE à la démonstration :
//   - aucune route HTTP : toute requête reçoit 404 ;
//   - même règle que « purger.mjs --demo » (purgeDemoChecked, _lib/purge.mjs) : refus sur une
//     base non marquée « demonstration » ;
//   - un seul secret : DATABASE_URL (chaîne Neon de la démonstration) ;
//   - chaque exécution écrit UNE ligne JSON lisible dans les journaux Cloudflare (lignes
//     effacées par étape, ou erreur masquée) ; un échec est signalé dans « Cron Events ».
// La purge à la première visite de l'heure (contexte.mjs) reste en place, en secours.
import { getDb } from './_lib/db.mjs';
import { redact, setSecretSource } from './_lib/journal.mjs';
import { DEMO_RETENTION_DAYS, purgeDemoChecked } from './_lib/purge.mjs';

const NOT_FOUND = () => new Response('Introuvable', { status: 404, headers: { 'Content-Type': 'text/plain; charset=utf-8' } });

/** Une purge planifiée ; renvoie le compte rendu écrit dans les journaux. */
export async function runScheduledPurge(env, { cron = null, now = Date.now() } = {}) {
  setSecretSource(env);
  const started = Date.now();
  const report = { evenement: 'purge-demo', cron, heure: new Date(now).toISOString(), conservation_jours: DEMO_RETENTION_DAYS };
  try {
    if (!env?.DATABASE_URL) throw new Error('DATABASE_URL manquant');
    const db = await getDb(env.DATABASE_URL, 'test');
    const counts = await purgeDemoChecked(db);
    Object.assign(report, {
      resultat: 'ok',
      lignes_effacees: Object.fromEntries(counts),
      total: counts.reduce((sum, [, n]) => sum + n, 0),
      duree_ms: Date.now() - started,
    });
    console.log(JSON.stringify(report));
    return report;
  } catch (err) {
    Object.assign(report, { resultat: 'erreur', erreur: redact(err?.message ?? err), duree_ms: Date.now() - started });
    console.error(JSON.stringify(report));
    throw new Error(`purge-demo : ${report.erreur}`);
  }
}

export default {
  // Aucune route publique : le Worker ne répond à rien.
  async fetch() {
    return NOT_FOUND();
  },
  async scheduled(controller, env, ctx) {
    const run = runScheduledPurge(env, { cron: controller?.cron ?? null, now: controller?.scheduledTime ?? Date.now() });
    // Un échec dans waitUntil est inscrit comme tel dans « Cron Events » (documentation Cloudflare).
    ctx?.waitUntil?.(run);
    await run;
  },
};
