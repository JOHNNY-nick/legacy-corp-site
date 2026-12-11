// Les vecteurs publiés (spec § 15) donnent le résultat attendu avec le vérificateur de référence,
// et le serveur refuse la clé « test-vecteurs ».
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { deviceHash, pinnedKeys, verifyActivationOffline, verifyLicenceOffline } from '../_outils/verificateur-reference.mjs';
import { buildKeyring } from '../_lib/jetons.mjs';

const v = JSON.parse(readFileSync(new URL('../_data/vecteurs.json', import.meta.url), 'utf8'));
const keys = pinnedKeys({ keys: [v.key] }, 'test');

test('chaque vecteur donne le résultat attendu', () => {
  const licence = verifyLicenceOffline(v.cases[0].value, { keys, env: 'test', product: v.product, now: v.verify_at }).payload;
  for (const c of v.cases) {
    const r = c.type === 'licence'
      ? verifyLicenceOffline(c.value, { keys, env: c.verifyEnv || 'test', product: v.product, now: v.verify_at })
      : verifyActivationOffline(c.value, { keys, env: 'test', licence, deviceHash: deviceHash(v.product, c.otherGuid || v.device.machine_guid), now: v.verify_at });
    assert.equal(r.ok ? 'valide' : r.reason, c.expected, c.name);
  }
});

test('empreinte d\'appareil conforme à la formule publiée', () => {
  assert.equal(deviceHash(v.device.product, v.device.machine_guid), v.device.dfh);
  assert.equal(deviceHash(v.device.product, `{${v.device.machine_guid.toUpperCase()}}`), v.device.dfh);
});

test('la clé des vecteurs n\'est jamais dans le trousseau du serveur', async () => {
  const file = JSON.parse(readFileSync(new URL('../_data/cles-publiques.json', import.meta.url), 'utf8'));
  assert.ok(!file.keys.some((k) => k.kid === v.key.kid));
  assert.ok(!(await buildKeyring('test', null)).has(v.key.kid));
});
