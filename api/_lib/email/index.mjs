// Envoi des e-mails derrière une interface (spec § 9, § 10.2).
// Adaptateurs : « console » (poste local : mémoire + fichiers hors du projet) et « aucun »
// (démonstration en ligne : rien n'est envoyé, la page de succès affiche la licence).
// Les deux sont refusés en production. Aucun module Node.js n'est chargé au démarrage
// (compatible Cloudflare Workers) : `fs` et `path` ne sont importés qu'au moment d'écrire.
import { ConfigError } from '../config.mjs';
import { newId } from '../encodage.mjs';

/** Messages « envoyés » par l'adaptateur console (lisibles par les tests). */
export const outbox = [];

async function writeToDisk(dir, id, { to, subject, text, html }) {
  const { mkdirSync, writeFileSync } = await import('node:fs');
  const { isAbsolute, join, relative, resolve } = await import('node:path');
  const { fileURLToPath } = await import('node:url');
  // Les e-mails contiennent des licences : jamais dans le projet (sauvegardes, Git).
  const projectRoot = resolve(fileURLToPath(new URL('../../../', import.meta.url)));
  const rel = relative(projectRoot, resolve(dir));
  if (!rel.startsWith('..') && !isAbsolute(rel)) throw new ConfigError('EMAIL_CONSOLE_DIR doit être hors du dossier du projet');
  mkdirSync(dir, { recursive: true });
  const stamp = new Date().toISOString().replace(/[:.]/g, '-');
  writeFileSync(join(dir, `${stamp}_${id}.txt`), `À : ${to}\nObjet : ${subject}\n\n${text}`, 'utf8');
  writeFileSync(join(dir, `${stamp}_${id}.html`), html, 'utf8');
}

function createConsole(cfg) {
  return {
    name: 'console',
    async send(message) {
      const { idempotencyKey } = message;
      const known = idempotencyKey && outbox.find((m) => m.idempotencyKey === idempotencyKey);
      if (known) return { id: known.id };
      const id = newId('mail');
      const dir = cfg.raw.EMAIL_CONSOLE_DIR;
      if (dir) await writeToDisk(dir, id, message);
      outbox.push({ id, ...message });
      return { id };
    },
  };
}

function createNone() {
  return { name: 'aucun', async send() { return { id: null }; } };
}

export function emailService(cfg) {
  const local = { console: createConsole, aucun: createNone }[cfg.emailProvider];
  if (local) {
    if (cfg.env === 'production') throw new ConfigError(`l'adaptateur e-mail « ${cfg.emailProvider} » est interdit en production`);
    return local(cfg);
  }
  throw new ConfigError(`service d'e-mail inconnu : ${cfg.emailProvider}`);
}
