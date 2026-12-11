// Fichier d'environnement local, situé HORS du dossier du projet (spec § 14) :
// par défaut ../legacy-corp-secrets/api.env (à côté du dossier legacy-corp-site),
// ou le chemin donné par LC_ENV_FILE. Ne jamais l'afficher ni le copier dans le projet.
import { existsSync, readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { dirname, resolve, relative, isAbsolute } from 'node:path';
import { fileURLToPath } from 'node:url';

export const PROJECT_ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..');
export const SECRETS_DIR = resolve(PROJECT_ROOT, '..', 'legacy-corp-secrets');

/** Secrets de la démonstration en ligne (option --demo des outils) : fichier distinct d'api.env. */
export const DEMO_ENV_FILE = resolve(SECRETS_DIR, 'demo.env');

export function envFilePath() {
  const fallback = process.argv.includes('--demo') ? DEMO_ENV_FILE : resolve(SECRETS_DIR, 'api.env');
  const path = resolve(process.env.LC_ENV_FILE || fallback);
  const rel = relative(PROJECT_ROOT, path);
  if (!rel.startsWith('..') && !isAbsolute(rel)) {
    throw new Error('le fichier de secrets doit être en dehors du dossier du projet');
  }
  return path;
}

export function parseEnv(text) {
  const out = {};
  for (const line of text.split(/\r?\n/)) {
    const m = line.match(/^\s*([A-Z0-9_]+)\s*=\s*(.*)\s*$/);
    if (!m) continue;
    let value = m[2];
    if ((value.startsWith('"') && value.endsWith('"')) || (value.startsWith("'") && value.endsWith("'"))) value = value.slice(1, -1);
    out[m[1]] = value;
  }
  return out;
}

/** Charge le fichier dans process.env sans écraser les variables déjà définies. */
export function loadEnvFile() {
  const path = envFilePath();
  if (!existsSync(path)) return { path, loaded: false };
  const values = parseEnv(readFileSync(path, 'utf8'));
  for (const [k, v] of Object.entries(values)) if (process.env[k] === undefined) process.env[k] = v;
  return { path, loaded: true };
}

/** Ajoute ou remplace des variables dans le fichier (création du dossier si besoin). */
export function updateEnvFile(updates) {
  const path = envFilePath();
  mkdirSync(dirname(path), { recursive: true });
  const lines = existsSync(path) ? readFileSync(path, 'utf8').split(/\r?\n/) : [];
  const pending = { ...updates };
  const out = lines.map((line) => {
    const m = line.match(/^\s*([A-Z0-9_]+)\s*=/);
    if (m && Object.hasOwn(pending, m[1])) {
      const v = pending[m[1]];
      delete pending[m[1]];
      return `${m[1]}=${v}`;
    }
    return line;
  });
  while (out.length && out[out.length - 1] === '') out.pop();
  for (const [k, v] of Object.entries(pending)) out.push(`${k}=${v}`);
  writeFileSync(path, `${out.join('\n')}\n`, { encoding: 'utf8', mode: 0o600 });
  return path;
}
