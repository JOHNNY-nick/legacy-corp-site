// Worker séparé de purge planifiée de la démonstration en ligne (P14, spec § 14 ter) :
// aucune route HTTP, refus sur base non marquée, purge à 30 jours, idempotence, trace lisible.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';

const purgeWorker = (await import('../worker-purge.mjs')).default;
const { runScheduledPurge } = await import('../worker-purge.mjs');
const { getDb } = await import('../_lib/db.mjs');

const ENV = Object.freeze({ DATABASE_URL: 'pglite:memoire' });
const db = await getDb(ENV.DATABASE_URL, 'test');

/** Capture les lignes écrites par console.log / console.error pendant fn. */
async function captured(fn) {
  const lines = [];
  const { log, error } = console;
  console.log = (m) => lines.push(['log', String(m)]);
  console.error = (m) => lines.push(['error', String(m)]);
  try {
    return { result: await fn(), lines };
  } catch (err) {
    return { err, lines };
  } finally {
    Object.assign(console, { log, error });
  }
}

let n = 0;
/** Commande payée avec une licence et un poste, créée il y a `days` jours. */
async function order(days) {
  const id = `ord_t${++n}`;
  await db.query(
    `INSERT INTO orders (id, env, status, provider, email, currency, amount_total, items, secret_hash, created_at, paid_at)
     VALUES ($1, 'test', 'paid', 'simulateur', 'demo@exemple.test', 'eur', 1000, '[]'::jsonb, $2, now() - make_interval(days => $3), now())`,
    [id, '0'.repeat(64), days],
  );
  await db.query(
    `INSERT INTO licences (id, env, order_id, line_no, unit_no, product, edition, seats, email, issued_at)
     VALUES ($1, 'test', $2, 1, 1, 'cleanslate-pro', 'standard', 1, 'demo@exemple.test', now())`,
    [`lic_t${n}`, id],
  );
  await db.query(`INSERT INTO activations (id, licence_id, device_hmac) VALUES ($1, $2, 'h')`, [`act_t${n}`, `lic_t${n}`]);
  return id;
}
const exists = async (id) => (await db.query(`SELECT 1 FROM orders WHERE id = $1`, [id])).length === 1;

test('aucune route HTTP : toute requête reçoit 404', async () => {
  for (const [method, path] of [['GET', '/'], ['POST', '/'], ['GET', '/purge'], ['POST', '/api/purge'], ['GET', '/cdn-cgi/local/scheduled']]) {
    const res = await purgeWorker.fetch(new Request(`https://purge.exemple.test${path}`, { method }), ENV, {});
    assert.equal(res.status, 404, `${method} ${path}`);
  }
});

test('base non marquée « demonstration » : purge refusée, rien d\'effacé, erreur lisible', async () => {
  const old = await order(31);
  const { err, lines } = await captured(() => runScheduledPurge(ENV, { cron: '0 3 * * *' }));
  assert.ok(err, 'exécution en échec');
  assert.ok(await exists(old), 'rien n\'est effacé');
  const [kind, text] = lines.at(-1);
  assert.equal(kind, 'error');
  const report = JSON.parse(text);
  assert.equal(report.evenement, 'purge-demo');
  assert.equal(report.resultat, 'erreur');
  assert.match(report.erreur, /non marquée/);
  // Sans base configurée : erreur lisible aussi.
  const missing = await captured(() => runScheduledPurge({}, {}));
  assert.ok(missing.err);
  assert.match(JSON.parse(missing.lines.at(-1)[1]).erreur, /DATABASE_URL manquant/);
});

test('base marquée : purge à 30 jours par le déclencheur planifié, trace JSON, échec signalé', async () => {
  await db.query(`INSERT INTO deployment (singleton, kind) VALUES (true, 'demonstration') ON CONFLICT DO NOTHING`);
  const old = (await db.query(`SELECT id FROM orders WHERE created_at < now() - interval '30 days'`)).map((r) => r.id);
  const recent = await order(29);
  const waited = [];
  const { err, lines } = await captured(() => purgeWorker.scheduled(
    { cron: '0 3 * * *', scheduledTime: Date.now(), type: 'scheduled' }, ENV, { waitUntil: (p) => waited.push(p) },
  ));
  assert.equal(err, undefined, err?.message);
  assert.equal(waited.length, 1, 'résultat confié à waitUntil (statut dans « Cron Events »)');
  for (const id of old) assert.ok(!(await exists(id)), `${id} effacée`);
  assert.ok(await exists(recent), 'commande de 29 jours conservée');
  assert.equal((await db.query(`SELECT 1 FROM activations a WHERE NOT EXISTS (SELECT 1 FROM licences l WHERE l.id = a.licence_id)`)).length, 0);
  const [kind, text] = lines.at(-1);
  assert.equal(kind, 'log');
  const report = JSON.parse(text);
  assert.equal(report.resultat, 'ok');
  assert.equal(report.cron, '0 3 * * *');
  assert.equal(report.conservation_jours, 30);
  assert.ok(report.lignes_effacees['commandes (avec l\'adresse e-mail)'] >= 1);
  assert.ok(report.total >= 3, 'commande + licence + poste');
  assert.ok(!text.includes('demo@exemple.test'), 'aucune adresse e-mail dans la trace');
});

test('idempotence : une seconde exécution n\'efface rien de plus', async () => {
  const before = (await db.query(`SELECT count(*)::int AS n FROM orders`))[0].n;
  const { result } = await captured(() => runScheduledPurge(ENV, { cron: '0 3 * * *' }));
  assert.equal(result.resultat, 'ok');
  assert.equal(result.lignes_effacees['commandes (avec l\'adresse e-mail)'], 0);
  assert.equal(result.lignes_effacees.licences, 0);
  assert.equal(result.lignes_effacees.postes, 0);
  assert.equal((await db.query(`SELECT count(*)::int AS n FROM orders`))[0].n, before);
});

test('portabilité Workers : aucun import Node.js statique dans le Worker de purge', () => {
  const seen = new Set();
  const visit = (file) => {
    if (seen.has(file)) return;
    seen.add(file);
    const src = readFileSync(file, 'utf8');
    assert.ok(!/^\s*import[^;]*from\s+['"]node:/m.test(src), `import node: statique dans ${file}`);
    for (const [, rel] of src.matchAll(/^\s*import[^;]*from\s+['"](\.[^'"]+\.mjs)['"]/gm)) visit(resolve(dirname(file), rel));
  };
  visit(resolve(import.meta.dirname, '..', 'worker-purge.mjs'));
  for (const f of seen) assert.ok(!/[\\/]_(dev|outils|tests)[\\/]/.test(f), `module hors déploiement importé : ${f}`);
});
