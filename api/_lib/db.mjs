// Accès à la base PostgreSQL (spec § 11).
// En ligne (Cloudflare Workers) et en test réel : Neon, pilote HTTP (`neon()` et
// `sql.transaction([...])`, documentés pour Workers). Poste local : PGlite (dépendance de
// développement), avec DATABASE_URL = "pglite:memoire" ou "pglite:<dossier>".
import { schemaStatements } from './schema.mjs';

export { schemaStatements };

// PGlite (base locale de TEST, environ 1 Mo) ne doit JAMAIS entrer dans le paquet déployé :
// son nom est passé par une variable, que l'assembleur (esbuild, Wrangler) ne suit pas. Sous
// Node.js (tests, outils, serveur local), l'import fonctionne normalement. En ligne, ce code
// n'est jamais atteint (base Neon) ; vérification : _outils/verifier-paquet.mjs.
const PGLITE_MODULE = ['@electric-sql', 'pglite'].join('/');

let current = null;
let currentUrl = null;

async function openPglite(url, env) {
  if (env === 'production') throw new Error('PGlite est réservé au développement');
  const { PGlite } = await import(PGLITE_MODULE);
  const target = url.slice('pglite:'.length);
  const pg = target === 'memoire' ? new PGlite() : new PGlite(target);
  await pg.waitReady;
  for (const statement of schemaStatements()) await pg.query(statement);
  return {
    kind: 'pglite',
    async query(text, params = []) {
      return (await pg.query(text, params)).rows;
    },
    async transaction(queries) {
      return pg.transaction(async (tx) => {
        const out = [];
        for (const [text, params] of queries) out.push((await tx.query(text, params || [])).rows);
        return out;
      });
    },
    async close() {
      await pg.close();
    },
  };
}

async function openNeon(url) {
  const { neon } = await import('@neondatabase/serverless');
  const sql = neon(url);
  return {
    kind: 'neon',
    async query(text, params = []) {
      return sql.query(text, params);
    },
    async transaction(queries) {
      return sql.transaction(queries.map(([text, params]) => sql.query(text, params || [])));
    },
    async close() {},
  };
}

/** Connexion partagée (réutilisée entre requêtes d'une même instance ; HTTP, sans état). */
export async function getDb(url, env) {
  if (current && currentUrl === url) return current;
  current = url.startsWith('pglite:') ? await openPglite(url, env) : await openNeon(url);
  currentUrl = url;
  return current;
}

export async function closeDb() {
  if (current) await current.close();
  current = null;
  currentUrl = null;
}
