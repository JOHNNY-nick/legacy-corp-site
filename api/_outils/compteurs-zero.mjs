// Remet à zéro les compteurs des limites contre les abus, pour la recette LOCALE du site
// (demande de la session Site, 2026-12-02) :
//   node _outils/compteurs-zero.mjs        (ou : npm run compteurs-zero)
// Base de api.env, mode test seulement. Refusé en production, en démonstration en ligne et sur
// une base marquée « demonstration ». Les commandes, licences et postes ne sont pas touchés.
import { loadEnvFile } from './env.mjs';
import { getDb, closeDb } from '../_lib/db.mjs';

if (process.argv.includes('--demo')) {
  console.error('Refus : les compteurs de la démonstration en ligne ne se remettent pas à zéro.');
  process.exit(1);
}
loadEnvFile();
if (process.env.LICENCE_ENV !== 'test' || process.env.DEMO_PUBLIC === '1') {
  console.error('Refus : réservé au mode test local (LICENCE_ENV=test, sans DEMO_PUBLIC).');
  process.exit(1);
}
const db = await getDb(process.env.DATABASE_URL, 'test');
const [mark] = await db.query(`SELECT kind FROM deployment WHERE singleton`).catch(() => []);
if (mark) {
  console.error(`Refus : base marquée « ${mark.kind} ».`);
  await closeDb();
  process.exit(1);
}
const deleted = await db.query(`DELETE FROM rate_limits WHERE bucket NOT LIKE 'purge:%' RETURNING 1`);
console.log(`Compteurs remis à zéro : ${deleted.length} supprimé(s).`);
await closeDb();
