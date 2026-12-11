// Client de test : joue le rôle du module Clean Slate Pro face au serveur local.
//
//   node _outils/client-test.mjs activer  --licence "LCL1…" [--guid <faux MachineGuid>] [--nom PC-TEST]
//   node _outils/client-test.mjs liberer  --jeton "LCA1…"
//   node _outils/client-test.mjs liberer  --licence "LCL1…" --poste act_…
//
// Le faux MachineGuid permet de simuler plusieurs appareils sur une seule machine.
import { randomUUID } from 'node:crypto';
import cles from '../_data/cles-publiques.json' with { type: 'json' };
import { loadEnvFile } from './env.mjs';
import { deviceHash, pinnedKeys, verifyActivationOffline, verifyLicenceOffline } from './verificateur-reference.mjs';

loadEnvFile();
const PRODUCT = 'cleanslate-pro';
const ENV = process.env.LICENCE_ENV || 'test';
const BASE = process.env.SITE_URL || 'http://127.0.0.1:5190';
const [command, ...rest] = process.argv.slice(2);
const opt = (name) => (rest.includes(name) ? rest[rest.indexOf(name) + 1] : undefined);

async function call(path, body) {
  const res = await fetch(`${BASE}${path}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
  return { status: res.status, body: await res.json() };
}

const keys = pinnedKeys(cles, ENV);

if (command === 'activer') {
  const licence = opt('--licence');
  const guid = opt('--guid') || randomUUID();
  const local = verifyLicenceOffline(licence, { keys, env: ENV, product: PRODUCT });
  console.log('Vérification locale de la licence :', local.ok ? `valide (${local.payload.seats} poste(s), ${local.payload.eml})` : `REFUSÉE (${local.reason})`);
  if (!local.ok) process.exit(1);
  const dfh = deviceHash(PRODUCT, guid);
  const r = await call('/api/activate', { licence, device: { hash: dfh, label: opt('--nom') || 'PC-TEST' }, app: { product: PRODUCT, version: '0.0.0-test' } });
  console.log(`Serveur : HTTP ${r.status}`, JSON.stringify(r.status === 200 ? { ...r.body, activation: `${r.body.activation.slice(0, 24)}…` } : r.body));
  if (r.status === 200) {
    const check = verifyActivationOffline(r.body.activation, { keys, env: ENV, licence: local.payload, deviceHash: dfh });
    console.log('Vérification locale du jeton :', check.ok ? 'valide' : `REFUSÉ (${check.reason})`);
    const other = verifyActivationOffline(r.body.activation, { keys, env: ENV, licence: local.payload, deviceHash: deviceHash(PRODUCT, randomUUID()) });
    console.log('Même jeton sur un autre appareil :', other.ok ? 'ACCEPTÉ (anomalie)' : `refusé (${other.reason})`);
    console.log(`Jeton complet (pour libérer ce poste) :\n${r.body.activation}`);
  }
} else if (command === 'liberer') {
  const body = opt('--jeton') ? { activation: opt('--jeton') } : { licence: opt('--licence'), activation_id: opt('--poste') };
  const r = await call('/api/deactivate', body);
  console.log(`Serveur : HTTP ${r.status}`, JSON.stringify(r.body));
} else {
  console.log('Usage : node _outils/client-test.mjs activer --licence "LCL1…" [--guid …] | liberer --jeton "LCA1…"');
}
