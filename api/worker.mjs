// Point d'entrée unique de l'API sur Cloudflare Workers (décision du 2026-12-01 : hébergement
// final sur Cloudflare). Les routes /api/* sont déclarées ici, explicitement : aucun fichier
// n'est exposé par sa seule présence dans un dossier. Le reste est servi depuis les ressources
// statiques (dist/) par la liaison ASSETS. Le serveur local (port 5190) utilise ce même module.
import { json, modeOf } from './_lib/http.mjs';
import checkout from './checkout.mjs';
import webhook from './webhook.mjs';
import order from './order.mjs';
import activate from './activate.mjs';
import deactivate from './deactivate.mjs';
import simulateur from './simulateur.mjs';

export const ROUTES = {
  '/api/checkout': checkout,
  '/api/webhook': webhook,
  '/api/order': order,
  '/api/activate': activate,
  '/api/deactivate': deactivate,
  '/api/simulateur': simulateur,
};

/**
 * En-têtes communs à TOUTES les réponses /api (erreurs comprises). Le fichier _headers de
 * Cloudflare Pages ne s'applique pas aux réponses des fonctions (signalé par la session Site,
 * 2026-12-03) : l'API pose elle-même X-Robots-Tag en mode démonstration.
 */
function apiResponse(response, env) {
  if (modeOf(env) !== 'demonstration') return response;
  const out = new Response(response.body, response);
  out.headers.set('X-Robots-Tag', 'noindex, nofollow');
  return out;
}

export default {
  async fetch(request, env) {
    const { pathname } = new URL(request.url);
    const route = ROUTES[pathname.replace(/\/+$/, '')];
    if (route) return apiResponse(await route.fetch(request, env), env);
    if (pathname === '/api' || pathname.startsWith('/api/')) {
      return apiResponse(json(404, { error: { code: 'not_found', message: 'Introuvable.' }, mode: modeOf(env) }), env);
    }
    if (env?.ASSETS) return env.ASSETS.fetch(request);
    return new Response('Introuvable', { status: 404, headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
  },
};
