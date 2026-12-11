// Vecteurs de test des versions « démonstration » des logiciels (spec § 14 quater) :
//   node _outils/vecteurs-demo.mjs              # ajoute les cas nouveaux, garde les cas publiés
//   node _outils/vecteurs-demo.mjs --regenerer  # tout regénérer (les sessions devront tout recopier)
//
// Signés par la paire « test-vecteurs » de _data/vecteurs.json, PUBLIÉE exprès et sans valeur
// (acceptée par aucun serveur ni aucun logiciel publié). Ils servent aux tests unitaires des
// sessions Clean Slate (C#/.NET, Rust) et Lyrics & Vocab (Flutter) : env attendu « test »,
// produits cleanslate-pro et lyrics-vocab-pack, appareils Windows (MachineGuid) et Android
// (ANDROID_ID). Les signatures ECDSA étant aléatoires, régénérer change les valeurs : les
// sessions doivent alors recopier le fichier.
import { createPrivateKey, sign } from 'node:crypto';
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { deviceHash } from './verificateur-reference.mjs';

const DATA = resolve(import.meta.dirname, '..', '_data');
const base = JSON.parse(readFileSync(resolve(DATA, 'vecteurs.json'), 'utf8'));
const KID = base.key.kid;
const key = createPrivateKey({ key: Buffer.from(base.key.private_pkcs8_b64url_PUBLIEE_SANS_VALEUR, 'base64url'), format: 'der', type: 'pkcs8' });
const b64u = (b) => Buffer.from(b).toString('base64url');

function token(prefix, payload, kid = KID, signer = key) {
  const charge = b64u(Buffer.from(JSON.stringify(payload), 'utf8'));
  const msg = `${prefix}.${kid}.${charge}`;
  return `${msg}.${b64u(sign('sha256', Buffer.from(msg, 'ascii'), { key: signer, dsaEncoding: 'ieee-p1363' }))}`;
}

const IAT = 1796083200; // 2026-12-01
const VERIFY_AT = 1796500000; // 2026-12-06
const DAY = 86400;
const DEVICES = {
  windows: { kind: 'windows', source: 'MachineGuid (HKLM\\SOFTWARE\\Microsoft\\Cryptography)', id: '8f3a2c1e-4b5d-4e6f-9a0b-1c2d3e4f5a6b' },
  android: { kind: 'android', source: 'Settings.Secure.ANDROID_ID', id: '3f6c2a9b8e1d4c07' },
};
const OTHER = { windows: '00000000-0000-0000-0000-000000000000', android: '0000000000000000' };

function productCases(prd, devices, n) {
  const lid = `lic_01KBDE0000VECTEVRS000000${n}0`; // lic_ + 26 caractères (alphabet des identifiants)
  const licencePayload = { v: 1, typ: 'licence', env: 'test', lid, prd, edn: 'standard', seats: 1, eml: 'demo@exemple.invalid', iat: IAT, exp: null };
  const licence = token('LCL1', licencePayload);
  const cases = [
    { name: 'licence valide', type: 'licence', value: licence, expected: 'valide' },
  ];
  for (const d of devices) {
    const dfh = deviceHash(prd, DEVICES[d].id);
    const act = { v: 1, typ: 'activation', env: 'test', aid: `act_01KBDE0000VECTEVRS00000${d === 'windows' ? 1 : 2}${n}0`, lid, prd, edn: 'standard', dev: dfh, iat: IAT, rfa: IAT + 7 * DAY, exp: IAT + 30 * DAY };
    cases.push(
      { name: `jeton d'activation valide (${d})`, type: 'activation', value: token('LCA1', act), device: d, expected: 'valide' },
      { name: `jeton vérifié sur un autre appareil (${d}, identifiant ${OTHER[d]})`, type: 'activation', value: token('LCA1', act), device: d, other_device_id: OTHER[d], expected: 'autre_appareil' },
      { name: `jeton expiré (${d}, exp = iat + 1 jour)`, type: 'activation', value: token('LCA1', { ...act, rfa: IAT + DAY / 2, exp: IAT + DAY }), device: d, expected: 'expire' },
    );
  }
  const other = prd === 'cleanslate-pro' ? 'lyrics-vocab-pack' : 'cleanslate-pro';
  const tampered = licence.split('.');
  tampered[2] = b64u(Buffer.from(JSON.stringify({ ...licencePayload, seats: 30 }), 'utf8'));
  cases.push(
    { name: `licence d'un autre produit (${other})`, type: 'licence', value: token('LCL1', { ...licencePayload, prd: other }), expected: 'produit' },
    { name: 'licence de production présentée à une version démo (env attendu : test)', type: 'licence', value: token('LCL1', { ...licencePayload, env: 'production' }), expected: 'environnement' },
    { name: 'kid inconnu (test-inconnu)', type: 'licence', value: token('LCL1', licencePayload, 'test-inconnu'), expected: 'kid_inconnu' },
    { name: 'postes modifiés (1 → 30) avec la signature d\'origine', type: 'licence', value: tampered.join('.'), expected: 'signature' },
    { name: 'licence expirée (exp = iat + 1 jour)', type: 'licence', value: token('LCL1', { ...licencePayload, exp: IAT + DAY }), expected: 'expiree' },
    // Ajouts du 2026-12-04 (demande de la session Clean Slate).
    { name: 'charge de licence dont typ vaut "activation" (préfixe LCL1, signature valide)', type: 'licence', value: token('LCL1', { ...licencePayload, typ: 'activation' }), expected: 'type' },
    { name: 'signature encodée en DER (plus de 64 octets) de la licence valide', type: 'licence', value: withDer(licence), expected: 'signature_taille' },
    { name: `env ET prd faux tous les deux (production, ${other}) : l'ordre de l'étape 6 fait foi`, type: 'licence', value: token('LCL1', { ...licencePayload, env: 'production', prd: other }), expected: 'environnement' },
  );
  return { licence_lid: lid, cases };
}

/** Même licence, signature P1363 (r ‖ s) réencodée en DER : doit être refusée (taille ≠ 64). */
function withDer(text) {
  const parts = text.split('.');
  const sig = Buffer.from(parts[3], 'base64url');
  const int = (b) => {
    let i = 0;
    while (i < b.length - 1 && b[i] === 0) i++;
    let v = b.subarray(i);
    if (v[0] & 0x80) v = Buffer.concat([Buffer.from([0]), v]);
    return Buffer.concat([Buffer.from([0x02, v.length]), v]);
  };
  const body = Buffer.concat([int(sig.subarray(0, 32)), int(sig.subarray(32))]);
  parts[3] = b64u(Buffer.concat([Buffer.from([0x30, body.length]), body]));
  return parts.join('.');
}

/**
 * Stabilité : sans --regenerer, les cas déjà publiés (même produit, même nom) gardent leur
 * valeur ; seuls les nouveaux cas sont ajoutés (les sessions n'ont pas à tout recopier).
 */
function keepPublished(products) {
  if (process.argv.includes('--regenerer') || !existsSync(resolve(DATA, 'vecteurs-demo.json'))) return products;
  const previous = JSON.parse(readFileSync(resolve(DATA, 'vecteurs-demo.json'), 'utf8')).products;
  for (const [prd, p] of Object.entries(products)) {
    const old = previous[prd];
    if (!old || old.licence_lid !== p.licence_lid) continue;
    const byName = new Map(old.cases.map((c) => [c.name, c]));
    p.cases = p.cases.map((c) => byName.get(c.name) ?? { ...c, added: '2026-12-04' });
    // Un nouveau cas « DER » doit dériver de la licence valide PUBLIÉE (même signature).
    const valid = p.cases.find((c) => c.name === 'licence valide').value;
    for (const c of p.cases) if (c.expected === 'signature_taille' && c.added) c.value = withDer(valid);
  }
  return products;
}

const out = {
  description: 'Vecteurs de test des versions « démonstration » des logiciels (spec § 14 quater). Clé « test-vecteurs » publiée exprès, sans valeur : à épingler dans les TESTS seulement, jamais dans un logiciel distribué.',
  algorithm: base.algorithm,
  key: { ...base.key },
  env: 'test',
  verify_at: VERIFY_AT,
  clock_skew_seconds: 300,
  devices: Object.fromEntries(Object.entries(DEVICES).map(([k, d]) => [k, {
    ...d,
    normalisation: 'minuscules, sans espaces ni accolades',
    dfh_par_produit: Object.fromEntries(['cleanslate-pro', 'lyrics-vocab-pack'].map((p) => [p, { input: `LC-DEVICE-v1|${p}|${d.id}`, dfh: deviceHash(p, d.id) }])),
  }])),
  products: keepPublished({
    'cleanslate-pro': productCases('cleanslate-pro', ['windows'], 1),
    'lyrics-vocab-pack': productCases('lyrics-vocab-pack', ['android', 'windows'], 2),
  }),
};
writeFileSync(resolve(DATA, 'vecteurs-demo.json'), `${JSON.stringify(out, null, 2)}\n`, 'utf8');
const count = Object.values(out.products).reduce((s, p) => s + p.cases.length, 0);
console.log(`_data/vecteurs-demo.json : ${count} cas (clé ${KID}, vérification à ${VERIFY_AT}).`);
