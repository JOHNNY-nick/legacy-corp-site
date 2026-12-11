// Serveur LOCAL des fonctions /api, port 5190 (jamais déployé).
//   node _dev/serveur.mjs [--port 5190]
// Il imite Vercel : chaque /api/<nom> appelle le `fetch` exporté par api/<nom>.mjs.
// Il sert aussi des pages de démonstration minimales (boutique, simulateur, succès),
// indépendantes des pages du site.
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { resolve, join } from 'node:path';
import { loadEnvFile } from '../_outils/env.mjs';
import { log } from '../_lib/journal.mjs';

const { path: envPath, loaded } = loadEnvFile();
if (!loaded) {
  console.error(`Fichier de secrets introuvable : ${envPath}\nLancez d'abord : node _outils/generer-cles.mjs`);
  process.exit(1);
}
if (process.env.LICENCE_ENV !== 'test') {
  console.error('Le serveur local ne tourne qu\'en mode test (démonstration).');
  process.exit(1);
}

const PORT = Number(process.argv.includes('--port') ? process.argv[process.argv.indexOf('--port') + 1] : 5190);
const API_DIR = resolve(import.meta.dirname, '..');
const PAGES = resolve(import.meta.dirname, 'pages');
const STATIC = {
  '/boutique/': ['boutique.html', 'text/html'],
  '/boutique/succes/': ['succes.html', 'text/html'],
  '/boutique/paiement-demo/': ['simulateur.html', 'text/html'],
  '/_dev/demo.css': ['demo.css', 'text/css'],
  '/_dev/boutique.js': ['boutique.js', 'text/javascript'],
  '/_dev/succes.js': ['succes.js', 'text/javascript'],
  '/_dev/simulateur.js': ['simulateur.js', 'text/javascript'],
};
const PAGE_HEADERS = {
  'Content-Security-Policy': "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'",
  'Referrer-Policy': 'no-referrer',
  'X-Content-Type-Options': 'nosniff',
  'Cache-Control': 'no-store',
};

async function readBody(req, max = 512 * 1024) {
  const chunks = [];
  let size = 0;
  for await (const chunk of req) {
    size += chunk.length;
    if (size > max) throw new Error('corps trop gros');
    chunks.push(chunk);
  }
  return Buffer.concat(chunks);
}

async function send(res, response) {
  res.writeHead(response.status, Object.fromEntries(response.headers));
  res.end(Buffer.from(await response.arrayBuffer()));
}

// Même point d'entrée que sur Cloudflare Workers ; l'environnement est process.env.
const worker = (await import('../worker.mjs')).default;

const ALLOWED_HOSTS = new Set([`127.0.0.1:${PORT}`, `localhost:${PORT}`]);

const server = createServer(async (req, res) => {
  try {
    // Contre le rebinding DNS : on ne répond qu'aux noms locaux attendus.
    if (!ALLOWED_HOSTS.has(req.headers.host || '')) {
      res.writeHead(421, { 'Content-Type': 'text/plain; charset=utf-8' });
      return res.end('Hôte refusé');
    }
    const url = new URL(req.url, `http://127.0.0.1:${PORT}`);
    if (url.pathname.startsWith('/api/')) {
      const body = req.method === 'GET' || req.method === 'HEAD' ? undefined : await readBody(req);
      const headers = new Headers();
      for (const [k, v] of Object.entries(req.headers)) if (typeof v === 'string') headers.set(k, v);
      // Comme Cloudflare : l'IP vient de la connexion, jamais d'un en-tête fourni par le client.
      for (const h of ['cf-connecting-ip', 'x-forwarded-for']) headers.delete(h);
      headers.set('x-real-ip', req.socket.remoteAddress || 'inconnue');
      return send(res, await worker.fetch(new Request(url, { method: req.method, headers, body }), process.env));
    }
    if (url.pathname === '/_dev/catalogue.json') {
      res.writeHead(200, { 'Content-Type': 'application/json', ...PAGE_HEADERS });
      return res.end(await readFile(join(API_DIR, '_data', 'catalogue.json')));
    }
    if (url.pathname === '/boutique/panier/') {
      res.writeHead(302, { Location: '/boutique/' });
      return res.end();
    }
    const page = STATIC[url.pathname];
    if (page && req.method === 'GET') {
      res.writeHead(200, { 'Content-Type': `${page[1]}; charset=utf-8`, ...PAGE_HEADERS });
      return res.end(await readFile(join(PAGES, page[0])));
    }
    res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
    res.end('Introuvable. Pages : /boutique/');
  } catch (err) {
    log.error(`[serveur] ${err.message}`);
    res.writeHead(500, { 'Content-Type': 'text/plain; charset=utf-8' });
    res.end('Erreur interne');
  }
});

server.listen(PORT, '127.0.0.1', () => {
  console.log(`Serveur local des licences : http://127.0.0.1:${PORT}/boutique/  (prestataire : ${process.env.PAYMENT_PROVIDER}, base : ${process.env.DATABASE_URL.split(':')[0]})`);
});
