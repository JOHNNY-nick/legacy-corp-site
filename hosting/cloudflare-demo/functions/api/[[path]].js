// Démo Cloudflare (2026-12-02) : couche d'adaptation Pages de l'API (docs/07-systeme-licences.md § 14 bis).
// Toutes les requêtes /api/* (limitées par _routes.json) passent par le point d'entrée portable
// api/worker.mjs, sur la même adresse que le site. scripts/publier.py --cible cloudflare-demo copie ce
// fichier dans un dossier de déploiement (build/deploy-demo/functions/api/) : le chemin ci-dessous
// part de cet emplacement et rejoint api/worker.mjs à la racine du projet.
import worker from '../../../../api/worker.mjs';

export const onRequest = (context) => worker.fetch(context.request, context.env);
