// Préparation commune des tests : environnement de test en mémoire, sans réseau ni fichier.
import { generateKeyPairSync, randomBytes, randomUUID } from 'node:crypto';

export function setupEnv(overrides = {}) {
  const { privateKey } = generateKeyPairSync('ec', { namedCurve: 'P-256' });
  Object.assign(process.env, {
    LICENCE_ENV: 'test',
    SITE_URL: 'http://127.0.0.1:5190',
    LICENCE_SIGNING_KID: 'test-unitaire',
    LICENCE_SIGNING_KEY: privateKey.export({ format: 'der', type: 'pkcs8' }).toString('base64url'),
    SERVER_PEPPER: randomBytes(32).toString('base64url'),
    DATABASE_URL: 'pglite:memoire',
    PAYMENT_PROVIDER: 'simulateur',
    EMAIL_PROVIDER: 'console',
    ...overrides,
  });
  delete process.env.EMAIL_CONSOLE_DIR;
  delete process.env.VERCEL;
}

let ipCounter = 0;

/** Appelle une fonction comme le ferait Vercel ; chaque appel a sa propre IP sauf si précisée. */
export async function call(mod, body, { ip, headers = {}, raw, method = 'POST' } = {}) {
  const request = new Request('http://127.0.0.1:5190/api/test', {
    method,
    headers: { 'Content-Type': 'application/json', 'x-real-ip': ip || `10.0.${Math.floor(ipCounter / 250)}.${ipCounter++ % 250}`, ...headers },
    body: method === 'GET' ? undefined : raw ?? JSON.stringify(body),
  });
  const res = await mod.default.fetch(request);
  const text = await res.text();
  return { status: res.status, headers: res.headers, body: text ? JSON.parse(text) : null };
}

export const fakeGuid = () => randomUUID();
