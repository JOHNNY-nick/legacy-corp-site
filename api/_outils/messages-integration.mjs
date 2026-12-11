// Assemble les messages AUTONOMES destinés aux sessions des logiciels (spec § 14 quater) :
//   node _outils/messages-integration.mjs
// → _integration/message-clean-slate.md et _integration/message-lyrics-vocab.md, à partir des
// modèles (_integration/modele-*.md) et des données exactes (_data/cles-demo.json,
// _data/vecteurs-demo.json). À relancer après toute rotation de clé ou régénération des vecteurs.
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';

const API = resolve(import.meta.dirname, '..');
const read = (p) => readFileSync(resolve(API, p), 'utf8').replace(/\r\n/g, '\n');
const json = (p) => JSON.parse(read(p));
const pretty = (v) => JSON.stringify(v, null, 2);

const demoKeys = json('_data/cles-demo.json');
const vectors = json('_data/vecteurs-demo.json');
const common = read('_integration/modele-commun.md');
const today = new Date().toISOString().slice(0, 10);

const TARGETS = {
  'clean-slate': {
    prd: 'cleanslate-pro',
    devices: ['windows'],
    label: 'PC-BUREAU',
    deviceRules: 'Clean Slate (Windows) : `id` = `MachineGuid` de la clé de registre `HKLM\\SOFTWARE\\Microsoft\\Cryptography`. Réinstaller Windows change le `MachineGuid` : la machine devient un nouvel appareil (libérer l\'ancien poste).',
    baseExtra: '',
  },
  'lyrics-vocab': {
    prd: 'lyrics-vocab-pack',
    devices: ['android', 'windows'],
    label: 'Téléphone',
    deviceRules: 'Lyrics & Vocab : Android → `id` = `Settings.Secure.ANDROID_ID` ; Windows → `id` = `MachineGuid` (`HKLM\\SOFTWARE\\Microsoft\\Cryptography`).',
    baseExtra: ' ; émulateur Android : `http://10.0.2.2:5191`',
  },
};

for (const [name, t] of Object.entries(TARGETS)) {
  const product = vectors.products[t.prd];
  const devices = Object.fromEntries(t.devices.map((d) => {
    const { dfh_par_produit: all, ...rest } = vectors.devices[d];
    return [d, { ...rest, input: all[t.prd].input, dfh: all[t.prd].dfh }];
  }));
  const fill = (text) => text
    .replaceAll('{{PRD}}', t.prd)
    .replaceAll('{{DEVICE_RULES}}', t.deviceRules)
    .replaceAll('{{BASE_EXTRA}}', t.baseExtra)
    .replaceAll('{{LABEL_EXEMPLE}}', t.label)
    .replaceAll('{{VERIFY_AT}}', String(vectors.verify_at))
    .replaceAll('{{LID}}', product.licence_lid)
    .replaceAll('{{CLES_DEMO}}', pretty(demoKeys))
    .replaceAll('{{CLE_VECTEURS}}', pretty(vectors.key))
    .replaceAll('{{APPAREILS}}', pretty(devices))
    .replaceAll('{{CAS}}', pretty(product.cases))
    .replaceAll('{{NB_CAS}}', String(product.cases.length))
    .replaceAll('{{DATE}}', today);
  const body = fill(read(`_integration/modele-${name}.md`).replace('{{COMMUN}}', common.trim()));
  if (/\{\{[A-Z_]+\}\}/.test(body)) throw new Error(`marque non remplacée dans ${name}`);
  writeFileSync(resolve(API, `_integration/message-${name}.md`), body, 'utf8');
  console.log(`_integration/message-${name}.md : ${product.cases.length} vecteurs, ${body.length} caractères`);
}
