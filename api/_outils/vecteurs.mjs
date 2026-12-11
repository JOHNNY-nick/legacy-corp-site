// Vecteurs de test pour les vérificateurs des logiciels (spec § 15).
//
//   node _outils/vecteurs.mjs              # (re)écrit la section § 15 de la spec depuis _data/vecteurs.json
//   node _outils/vecteurs.mjs --regenerer  # nouvelle paire de clés et nouveaux vecteurs
//
// La paire « test-vecteurs » est PUBLIÉE exprès : elle n'a aucune valeur et n'est
// acceptée par aucun serveur (elle n'est jamais dans cles-publiques.json).
import { createPrivateKey, generateKeyPairSync, sign } from 'node:crypto';
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { deviceHash } from './verificateur-reference.mjs';

// Coordonnées publiques (JWK) d'une clé Node.js, publique ou privée.
const publicJwk = (key) => {
  const { kty, crv, x, y } = key.export({ format: 'jwk' });
  return { kty, crv, x, y };
};

const HERE = import.meta.dirname;
const OUT = resolve(HERE, '..', '_data', 'vecteurs.json');
const SPEC = resolve(HERE, '..', '..', 'docs', '07-systeme-licences.md');
const N = BigInt('0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551');
const b64u = (b) => Buffer.from(b).toString('base64url');

function token(prefix, kid, privateKey, payload) {
  const charge = b64u(Buffer.from(JSON.stringify(payload), 'utf8'));
  const msg = `${prefix}.${kid}.${charge}`;
  return `${msg}.${b64u(sign('sha256', Buffer.from(msg, 'ascii'), { key: privateKey, dsaEncoding: 'ieee-p1363' }))}`;
}

function derFromP1363(sig) {
  const int = (b) => {
    let i = 0;
    while (i < b.length - 1 && b[i] === 0) i++;
    let v = b.subarray(i);
    if (v[0] & 0x80) v = Buffer.concat([Buffer.from([0]), v]);
    return Buffer.concat([Buffer.from([0x02, v.length]), v]);
  };
  const body = Buffer.concat([int(sig.subarray(0, 32)), int(sig.subarray(32))]);
  return Buffer.concat([Buffer.from([0x30, body.length]), body]);
}

function generate() {
  const kid = 'test-vecteurs';
  const { privateKey, publicKey } = generateKeyPairSync('ec', { namedCurve: 'P-256' });
  const guid = '8f3a2c1e-4b5d-4e6f-9a0b-1c2d3e4f5a6b';
  const dfh = deviceHash('cleanslate-pro', guid);
  const iat = 1796083200; // 2026-12-01T00:00:00Z
  const now = 1796500000; // 2026-12-05T19:46:40Z, date de vérification à utiliser
  const lic = { v: 1, typ: 'licence', env: 'test', lid: 'lic_01KBCV0000VECTEVRS00000001', prd: 'cleanslate-pro', edn: 'standard', seats: 3, eml: 'vecteurs@exemple.invalid', iat, exp: null };
  const licence = token('LCL1', kid, privateKey, lic);
  const act = { v: 1, typ: 'activation', env: 'test', aid: 'act_01KBCV0000VECTEVRS00000001', lid: lic.lid, prd: lic.prd, edn: lic.edn, dev: dfh, iat, rfa: iat + 7 * 86400, exp: iat + 30 * 86400 };
  const activation = token('LCA1', kid, privateKey, act);

  const [p, k, c, s] = licence.split('.');
  const sig = Buffer.from(s, 'base64url');
  const tampered = b64u(Buffer.from(JSON.stringify({ ...lic, seats: 30 }), 'utf8'));
  const high = (BigInt(`0x${sig.subarray(32).toString('hex')}`));
  const sFlipped = Buffer.from((N - high).toString(16).padStart(64, '0'), 'hex');
  const other = generateKeyPairSync('ec', { namedCurve: 'P-256' }).privateKey;

  const cases = [
    { name: 'licence valide', type: 'licence', value: licence, expected: 'valide' },
    { name: 'jeton d\'activation valide (appareil du guid ci-dessus)', type: 'activation', value: activation, expected: 'valide' },
    { name: 'postes modifiés (3 → 30) avec la signature d\'origine', type: 'licence', value: `${p}.${k}.${tampered}.${s}`, expected: 'signature' },
    { name: 'signature tronquée à 63 octets', type: 'licence', value: `${p}.${k}.${c}.${b64u(sig.subarray(0, 63))}`, expected: 'signature_taille' },
    { name: 'même signature encodée en DER (refusée : P1363 exigé)', type: 'licence', value: `${p}.${k}.${c}.${b64u(derFromP1363(sig))}`, expected: 'signature_taille' },
    { name: 'kid inconnu', type: 'licence', value: `${p}.test-inconnu.${c}.${s}`, expected: 'kid_inconnu' },
    { name: 'signée par une autre clé, même kid', type: 'licence', value: token('LCL1', kid, other, lic), expected: 'signature' },
    { name: 'jeton d\'activation présenté comme licence', type: 'licence', value: activation, expected: 'format' },
    { name: 'licence expirée (exp = iat + 1 jour)', type: 'licence', value: token('LCL1', kid, privateKey, { ...lic, exp: iat + 86400 }), expected: 'expiree' },
    { name: 'licence de test vérifiée par une version de production (env attendu : production)', type: 'licence', value: licence, verifyEnv: 'production', expected: 'environnement' },
    { name: 'jeton vérifié sur un autre appareil (guid 00000000-0000-0000-0000-000000000000)', type: 'activation', value: activation, otherGuid: '00000000-0000-0000-0000-000000000000', expected: 'autre_appareil' },
    { name: 'malléabilité : s remplacé par n − s (VALIDE en ECDSA, ne pas s\'appuyer sur l\'unicité)', type: 'licence', value: `${p}.${k}.${c}.${b64u(Buffer.concat([sig.subarray(0, 32), sFlipped]))}`, expected: 'valide' },
  ];

  return {
    description: 'Vecteurs de test des licences Legacy Corporation (spec § 15). Clé publiée exprès, sans valeur.',
    algorithm: 'ECDSA P-256, SHA-256, signature IEEE P1363 (r||s, 64 octets)',
    key: {
      kid,
      env: 'test',
      ...publicJwk(publicKey),
      private_pkcs8_b64url_PUBLIEE_SANS_VALEUR: privateKey.export({ format: 'der', type: 'pkcs8' }).toString('base64url'),
    },
    device: { product: 'cleanslate-pro', machine_guid: guid, input: `LC-DEVICE-v1|cleanslate-pro|${guid}`, dfh },
    verify_at: now,
    product: 'cleanslate-pro',
    env: 'test',
    cases,
  };
}

if (process.argv.includes('--regenerer') || !existsSync(OUT)) {
  writeFileSync(OUT, `${JSON.stringify(generate(), null, 2)}\n`, 'utf8');
  console.log('Vecteurs générés : api/_data/vecteurs.json');
}

// Contrôle : la clé privée publiée correspond bien à la clé publique.
const v = JSON.parse(readFileSync(OUT, 'utf8'));
const priv = createPrivateKey({ key: Buffer.from(v.key.private_pkcs8_b64url_PUBLIEE_SANS_VALEUR, 'base64url'), format: 'der', type: 'pkcs8' });
const pub = publicJwk(priv);
if (pub.x !== v.key.x || pub.y !== v.key.y) throw new Error('vecteurs incohérents');

const section = [
  'Paire de clés **publiée exprès, sans aucune valeur** (`kid` = `test-vecteurs`, jamais acceptée',
  'par un serveur). Vérifier avec `env` attendu = `test`, produit = `cleanslate-pro`, à la date',
  `\`maintenant = ${v.verify_at}\` (sauf mention contraire). Fichier complet : \`api/_data/vecteurs.json\`.`,
  '',
  '```json',
  JSON.stringify({ key: { kid: v.key.kid, kty: v.key.kty, crv: v.key.crv, x: v.key.x, y: v.key.y }, device: v.device }, null, 2),
  '```',
  '',
  '| # | Cas | Type | Résultat attendu |',
  '|---|---|---|---|',
  ...v.cases.map((c, i) => `| ${i + 1} | ${c.name} | ${c.type} | \`${c.expected}\` |`),
  '',
  'Valeurs (une par ligne, dans l\'ordre du tableau) :',
  '',
  '```text',
  ...v.cases.map((c, i) => `${i + 1}  ${c.value}`),
  '```',
  '',
  'Pour les cas 10 et 11, la licence de référence est celle du cas 1. Le cas 12 montre la',
  'malléabilité d\'ECDSA (§ 3) : la signature modifiée reste **valide**.',
  '',
  'Sens des résultats (étape du § 4.3 / § 5.3 qui échoue) : `format` = étape 1 (préfixe, 4',
  'parties) ; `kid_inconnu` = étape 2 ; `signature_taille` = étape 3 (pas exactement 64 octets) ;',
  '`signature` = étape 4 ; `environnement`, `produit` = étape 6 ; `expiree` = étape 7 ;',
  '`autre_appareil` = § 5.3 étape 4. Un vérificateur peut nommer ses erreurs autrement : seul',
  'compte le fait d\'accepter ou de refuser, et à quelle étape.',
].join('\n');

const spec = readFileSync(SPEC, 'utf8');
// Respecte les fins de ligne du fichier (CRLF sous Windows) pour ne pas créer de faux écarts.
const eol = spec.includes('\r\n') ? '\r\n' : '\n';
const block = `<!-- VECTEURS:DEBUT -->\n${section}\n<!-- VECTEURS:FIN -->`.replace(/\r?\n/g, eol);
const updated = spec.replace(/<!-- VECTEURS:DEBUT -->[\s\S]*<!-- VECTEURS:FIN -->/, block);
if (!/<!-- VECTEURS:DEBUT -->[\s\S]*<!-- VECTEURS:FIN -->/.test(spec)) throw new Error('marqueurs VECTEURS introuvables dans la spec');
writeFileSync(SPEC, updated, 'utf8');
console.log('Spécification § 15 mise à jour.');
