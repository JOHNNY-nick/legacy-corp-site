// Crée les tables (idempotent). Neon recommande une connexion DIRECTE pour les migrations :
// DATABASE_URL_DIRECT si elle est définie, sinon DATABASE_URL.
//   node _outils/migrer.mjs           # base de api.env
//   node _outils/migrer.mjs --demo    # base DÉDIÉE à la démonstration en ligne (demo.env) :
//                                      # pose la marque « demonstration » (spec § 14 ter)
import { loadEnvFile } from './env.mjs';
import { getDb, closeDb, schemaStatements } from '../_lib/db.mjs';

const demo = process.argv.includes('--demo');
const { path, loaded } = loadEnvFile();
if (demo && !loaded) {
  console.error(`Fichier de secrets de la démonstration introuvable : ${path} (node _outils/generer-cles.mjs --demo)`);
  process.exit(1);
}
const url = process.env.DATABASE_URL_DIRECT || process.env.DATABASE_URL;
if (!url) {
  console.error('DATABASE_URL manquant dans le fichier de secrets.');
  process.exit(1);
}
if (demo && (url.startsWith('pglite:') || process.env.DEMO_PUBLIC !== '1' || process.env.LICENCE_ENV !== 'test')) {
  console.error('--demo : fichier de secrets de la démonstration attendu (DEMO_PUBLIC=1, LICENCE_ENV=test, base Neon).');
  process.exit(1);
}
const db = await getDb(url);
if (db.kind !== 'pglite') for (const statement of schemaStatements()) await db.query(statement);

const [mark] = await db.query(`SELECT kind FROM deployment WHERE singleton`);
if (demo && !mark) {
  // Base DÉDIÉE : on ne marque qu'une base neuve, jamais une base qui contient déjà des commandes.
  const [{ n }] = await db.query(`SELECT count(*)::int AS n FROM orders`);
  if (n > 0) {
    console.error(`Refus : cette base contient déjà ${n} commande(s). La démonstration en ligne exige un projet Neon NEUF, distinct de toute autre base.`);
    await closeDb();
    process.exit(1);
  }
  await db.query(`INSERT INTO deployment (singleton, kind) VALUES (true, 'demonstration')`);
  console.log('Base marquée « demonstration ».');
} else if (!demo && mark) {
  console.log(`Attention : cette base est marquée « ${mark.kind} ».`);
}
const tables = await db.query(`SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' ORDER BY 1`);
console.log(`Base ${db.kind} prête : ${tables.map((t) => t.table_name).join(', ')}`);
await closeDb();
