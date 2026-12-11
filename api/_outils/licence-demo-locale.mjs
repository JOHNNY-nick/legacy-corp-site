// Obtient une licence de DÉMONSTRATION auprès du serveur local (npm run site, déjà lancé), sans
// passer par les pages : panier → /api/checkout → /api/simulateur → /api/order. Pour les sessions
// Clean Slate et Lyrics & Vocab (versions démo des logiciels, spec § 14 quater).
//   node _outils/licence-demo-locale.mjs --produit cleanslate-pro [--postes 3]
//   node _outils/licence-demo-locale.mjs --produit lyrics-vocab-pack
//   options : --base http://127.0.0.1:5191   --sortie <dossier>   (défaut : ../legacy-corp-secrets/licences-demo)
// Écrit <produit>-<lid>.lic (la clé + retour à la ligne) HORS du projet. Ces licences sont signées
// par la clé de test locale : elles n'ont aucune valeur.
import { mkdirSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { SECRETS_DIR } from './env.mjs';

const arg = (name, fallback) => (process.argv.includes(name) ? process.argv[process.argv.indexOf(name) + 1] : fallback);
const BASE = arg('--base', 'http://127.0.0.1:5191').replace(/\/+$/, '');
const product = arg('--produit', null);
const seats = Number(arg('--postes', '1'));
const out = resolve(arg('--sortie', resolve(SECRETS_DIR, 'licences-demo')));
if (!product) {
  console.error('Préciser --produit (cleanslate-pro, lyrics-vocab-pack, kratos-entreprise).');
  process.exit(1);
}
if (!/^http:\/\/(127\.0\.0\.1|localhost)(:\d+)?$/.test(BASE)) {
  console.error('Réservé au serveur LOCAL (http://127.0.0.1:…).');
  process.exit(1);
}

async function post(path, body) {
  const res = await fetch(BASE + path, { method: 'POST', headers: { 'Content-Type': 'application/json', Origin: BASE }, body: JSON.stringify(body) });
  const json = await res.json().catch(() => null);
  if (!res.ok && res.status !== 202) throw new Error(`${path} : HTTP ${res.status} ${json?.error?.code ?? ''} ${json?.error?.message ?? ''}`);
  return json;
}

try {
  const co = await post('/api/checkout', { items: [{ product, edition: 'standard', seats, quantity: 1 }] });
  const q = new URL(co.url).searchParams;
  await post('/api/simulateur', { session: q.get('session'), outcome: 'paid', email: 'demo@exemple.test' });
  const order = await post('/api/order', { order_id: q.get('commande'), secret: q.get('secret') });
  const lic = order.licences?.[0];
  if (!lic) throw new Error(`commande ${order.status} : aucune licence`);
  mkdirSync(out, { recursive: true });
  const file = resolve(out, `${lic.product}-${lic.licence_id}.lic`);
  writeFileSync(file, `${lic.licence}\n`, 'utf8');
  console.log(`Licence de démonstration ${lic.product_name}, ${lic.seats} poste(s), kid ${lic.licence.split('.')[1]} :`);
  console.log(`  ${file}`);
} catch (err) {
  console.error(`Échec : ${err.message} (serveur local lancé ? npm run site)`);
  process.exit(1);
}
