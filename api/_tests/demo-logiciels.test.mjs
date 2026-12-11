// Versions « démonstration » des logiciels (spec § 14 quater) : clés publiques réservées
// (cles-demo.json) et vecteurs de test (vecteurs-demo.json), rejoués avec le vérificateur de
// référence, comme le feront Clean Slate (C#/Rust) et Lyrics & Vocab (Flutter).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { deviceHash, pinnedKeys, verifyActivationOffline, verifyLicenceOffline } from '../_outils/verificateur-reference.mjs';

const data = (f) => JSON.parse(readFileSync(new URL(`../_data/${f}`, import.meta.url), 'utf8'));
const demoKeys = data('cles-demo.json');
const officialKeys = data('cles-publiques.json');
const vectors = data('vecteurs-demo.json');

test('cles-demo.json : clés publiques seulement, toutes de test ; jamais dans le fichier officiel', () => {
  assert.ok(demoKeys.keys.length >= 1);
  for (const k of demoKeys.keys) {
    assert.match(k.kid, /^test-/, k.kid);
    assert.equal(k.env, 'test');
    assert.deepEqual(Object.keys(k).filter((f) => /^(d|p|q|dp|dq|qi)$|priv/i.test(f)), [], `aucune partie privée (${k.kid})`);
    assert.ok(['demo-en-ligne', 'developpement-local'].includes(k.usage), k.kid);
  }
  const online = demoKeys.keys.filter((k) => k.usage === 'demo-en-ligne' && !k.retired);
  assert.equal(online.length, 1, 'une clé de démonstration en ligne active');
  // Version démo PUBLIQUE : seulement usage « demo-en-ligne » (la clé locale est réservée aux
  // compilations de développement : remarque de la session Clean Slate, 2026-12-04).
  assert.match(demoKeys.description, /PUBLIQUE : épingler seulement usage « demo-en-ligne »/);
  assert.ok(demoKeys.keys.filter((k) => k.usage === 'developpement-local').every((k) => !k.kid.startsWith('test-demo-')));
  assert.match(online[0].kid, /^test-demo-/);
  assert.ok(!officialKeys.keys.some((k) => k.kid.startsWith('test-demo-')), 'versions officielles : aucune clé test-demo-');
  assert.ok(!demoKeys.keys.some((k) => k.kid === vectors.key.kid), 'la clé des vecteurs (sans valeur) n\'est pas épinglée par les versions démo');
  // Chaque clé se charge comme le fera un logiciel (JWK P-256).
  assert.equal(pinnedKeys(demoKeys, 'test').size, demoKeys.keys.filter((k) => !k.retired).length);
});

test('vecteurs de démonstration : résultats attendus pour les deux produits et les deux plateformes', () => {
  const keys = pinnedKeys({ keys: [vectors.key] }, 'test');
  let n = 0;
  for (const [product, { cases, licence_lid: lid }] of Object.entries(vectors.products)) {
    const licence = { lid, prd: product };
    for (const c of cases) {
      let r;
      if (c.type === 'licence') {
        r = verifyLicenceOffline(c.value, { keys, env: 'test', product, now: vectors.verify_at });
      } else {
        const id = c.other_device_id ?? vectors.devices[c.device].id;
        r = verifyActivationOffline(c.value, { keys, env: 'test', licence, deviceHash: deviceHash(product, id), now: vectors.verify_at });
      }
      assert.equal(r.ok ? 'valide' : r.reason, c.expected, `${product} : ${c.name}`);
      n++;
    }
  }
  assert.equal(n, 27);
  // Empreintes publiées = calcul de référence.
  for (const d of Object.values(vectors.devices)) {
    for (const [p, { dfh }] of Object.entries(d.dfh_par_produit)) assert.equal(dfh, deviceHash(p, d.id));
  }
});
