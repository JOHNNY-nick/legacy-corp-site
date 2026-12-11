// Fuites de secrets : journaux, e-mails « console », emplacement du fichier de secrets.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { resolve } from 'node:path';
import { call, setupEnv } from './aide.mjs';

setupEnv({
  DATABASE_URL: 'pglite:memoire',
  STRIPE_SECRET_KEY: 'sk_test_SECRETFACTICE123456',
  STRIPE_WEBHOOK_SECRET: 'whsec_SECRETFACTICE123456',
});
const { redact } = await import('../_lib/journal.mjs');
const { envFilePath, PROJECT_ROOT } = await import('../_outils/env.mjs');
const checkout = await import('../checkout.mjs');
const webhook = await import('../webhook.mjs');
const { sessions, simulatedEvent } = await import('../_lib/paiement/simulateur.mjs');
const { config } = await import('../_lib/config.mjs');
const { outbox } = await import('../_lib/email/index.mjs');

const SECRET_VARS = ['LICENCE_SIGNING_KEY', 'SERVER_PEPPER', 'STRIPE_SECRET_KEY', 'STRIPE_WEBHOOK_SECRET'];

test('journaux : secrets, chaînes de connexion, licences et e-mails masqués', () => {
  const raw = [
    'connexion postgresql://user:motdepasse@ep-x-pooler.eu-central-1.aws.neon.tech/db?sslmode=require',
    `clé ${process.env.STRIPE_SECRET_KEY} et sk_live_AbC123 et rkcs_test_Zz9 et whsec_xyz987`,
    `poivre ${process.env.SERVER_PEPPER} signature ${process.env.LICENCE_SIGNING_KEY}`,
    'licence LCL1.test-2026-12.eyJ2IjoxfQ.c2ln jeton LCA1.test-2026-12.eyJ.c2ln',
    'client@exemple.test Authorization: Bearer abc.def',
  ].join(' | ');
  const out = redact(raw);
  for (const leak of ['motdepasse', 'neon.tech', 'sk_live_AbC123', 'rkcs_test_Zz9', 'whsec_xyz987', 'LCL1.', 'LCA1.', 'client@exemple.test', 'abc.def']) {
    assert.ok(!out.includes(leak), `fuite : ${leak} dans ${out}`);
  }
  for (const name of SECRET_VARS) assert.ok(!out.includes(process.env[name]), name);
});

test('le fichier de secrets est refusé à l\'intérieur du projet', () => {
  const saved = process.env.LC_ENV_FILE;
  try {
    for (const inside of ['api.env', 'api/.env', 'dist/api.env']) {
      process.env.LC_ENV_FILE = resolve(PROJECT_ROOT, inside);
      assert.throws(() => envFilePath(), /en dehors du dossier du projet/, inside);
    }
    delete process.env.LC_ENV_FILE;
    assert.ok(!envFilePath().startsWith(PROJECT_ROOT + '\\') && !envFilePath().startsWith(PROJECT_ROOT + '/'));
  } finally {
    if (saved === undefined) delete process.env.LC_ENV_FILE;
    else process.env.LC_ENV_FILE = saved;
  }
});

test('e-mails « console » : écriture refusée dans le dossier du projet', async () => {
  const { emailService } = await import('../_lib/email/index.mjs');
  process.env.EMAIL_CONSOLE_DIR = resolve(PROJECT_ROOT, 'api', 'boite');
  try {
    await assert.rejects(emailService(config()).send({ to: 'a@b.fr', subject: 's', text: 't', html: 'h' }), /hors du dossier du projet/);
  } finally {
    delete process.env.EMAIL_CONSOLE_DIR;
  }
});

test('e-mails « console » et réponses de l\'API : aucune valeur secrète', async () => {
  const r = await call(checkout, { items: [{ product: 'cleanslate-pro', edition: 'standard', seats: 1, quantity: 1 }] });
  const s = sessions.get(new URL(r.body.url).searchParams.get('session'));
  const { raw, header } = await simulatedEvent(config(), s, 'paid', 'a@exemple.test');
  const w = await call(webhook, null, { raw, headers: { 'x-simulateur-signature': header } });
  assert.equal(w.status, 200);
  assert.ok(outbox.length > 0);
  const everything = JSON.stringify(outbox) + JSON.stringify(r.body) + JSON.stringify(w.body);
  for (const name of [...SECRET_VARS, 'DATABASE_URL']) {
    assert.ok(!everything.includes(process.env[name]), `${name} présent dans un e-mail ou une réponse`);
  }
});
