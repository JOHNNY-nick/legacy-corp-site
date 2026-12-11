// Paquets déployés (fonction /api de Pages, Worker de purge) : aucun fichier de développement
// (base locale PGlite, outils, tests, vecteurs) — et le contrôle détecte bien une intrusion.
// Assemblage réel par Wrangler (esbuild), hors ligne, dans un dossier temporaire.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { resolve } from 'node:path';

const SCRIPT = resolve(import.meta.dirname, '..', '_outils', 'verifier-paquet.mjs');
const check = (...args) => spawnSync(process.execPath, [SCRIPT, ...args], { encoding: 'utf8', timeout: 240000 });

test('paquets conformes : ni PGlite, ni outils, ni tests, ni vecteurs', () => {
  const r = check();
  assert.equal(r.status, 0, r.stdout + r.stderr);
  assert.match(r.stdout, /Fonction \/api : \d+ Ko/);
  assert.match(r.stdout, /Worker de purge : \d+ Ko/);
});

test('auto-contrôle : PGlite et vecteurs ajoutés exprès → échec (NE PAS DÉPLOYER)', () => {
  const r = check('--essai-interdit');
  assert.equal(r.status, 1);
  assert.match(r.stdout, /base locale de test PGlite/);
  assert.match(r.stdout, /vecteurs de test/);
  assert.match(r.stdout, /NE PAS DÉPLOYER/);
});
