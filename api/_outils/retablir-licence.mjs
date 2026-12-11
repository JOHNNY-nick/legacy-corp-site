// Rétablissement MANUEL des licences d'une commande après un litige gagné (spec § 7.5).
//
//   node _outils/retablir-licence.mjs --commande ord_…              # affiche l'état, ne change rien
//   node _outils/retablir-licence.mjs --commande ord_… --confirmer  # rétablit
//
// Ne rétablit que les licences révoquées pour litige d'une commande « disputed ». Un
// remboursement total n'est jamais annulé par cet outil.
import { loadEnvFile } from './env.mjs';
import { closeDb, getDb } from '../_lib/db.mjs';
import { isId } from '../_lib/encodage.mjs';
import { restoreDisputedOrder } from '../_lib/licences.mjs';

const args = process.argv.slice(2);
const orderId = args.includes('--commande') ? args[args.indexOf('--commande') + 1] : null;
if (!isId(orderId, 'ord')) {
  console.error('Usage : node _outils/retablir-licence.mjs --commande ord_… [--confirmer]');
  process.exit(1);
}
loadEnvFile();
const db = await getDb(process.env.DATABASE_URL);
const [order] = await db.query(`SELECT id, status, env, paid_at FROM orders WHERE id = $1`, [orderId]);
if (!order) {
  console.error('Commande introuvable.');
  await closeDb();
  process.exit(1);
}
const licences = await db.query(`SELECT id, product, seats, status, revoked_reason FROM licences WHERE order_id = $1 ORDER BY line_no, unit_no`, [orderId]);
console.log(`Commande ${order.id} (${order.env}) : statut « ${order.status} »`);
for (const l of licences) console.log(`  ${l.id}  ${l.product}  ${l.seats} poste(s)  ${l.status}${l.revoked_reason ? ` (${l.revoked_reason})` : ''}`);

if (order.status !== 'disputed') {
  console.log('\nRien à rétablir : seule une commande « disputed » (litige) peut l\'être.');
} else if (!args.includes('--confirmer')) {
  console.log('\nAperçu seulement. Ajoutez --confirmer pour rétablir les licences révoquées pour litige.');
} else {
  const restored = await restoreDisputedOrder(db, orderId);
  console.log(`\n${restored.length} licence(s) rétablie(s) ; commande repassée « paid ».`);
  console.log('Les postes ne sont pas rétablis : le client réactive ses appareils avec la même licence.');
}
await closeDb();
