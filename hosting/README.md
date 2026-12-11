# Configuration propre à l'hébergeur

Tout ce qui ne vaut que pour un hébergeur vit ici, pour qu'un changement d'hébergeur reste simple :
le build (`engine/tools/build_all.py`) produit un `dist/` neutre, et `scripts/publier.py` y copie
les fichiers de l'hébergeur choisi au moment de publier.

| Dossier | Hébergeur | Rôle |
|---|---|---|
| `cloudflare/` | **Cloudflare Pages** (mise en ligne finale, offre gratuite ; décision du 2026-12-01) | `_redirects` (redirections serveur), `_headers` (en-têtes de sécurité, phase 12) |
| `cloudflare-demo/` | **Cloudflare Pages, version DÉMO** (2026-12-03 : évaluée par le professeur, non indexée, achat de démonstration, adresse fixe du projet) | `_headers` (X-Robots-Tag noindex), `_routes.json` (fonctions limitées à `/api/*`), `functions/api/[[path]].js` (couche d'adaptation vers `api/worker.mjs`) ; `publier.py --cible cloudflare-demo` n'accepte qu'un build `--demo` |
| `vercel/` | **Vercel Hobby**, **prévisualisation de la démo uniquement** (usage non commercial), jamais la version publique | `vercel.json` : en-tête `X-Robots-Tag: noindex, nofollow` sur toutes les adresses |

La prévisualisation (`python scripts/publier.py "message"`, cible `vercel` par défaut) part d'un
build `python engine/tools/build_all.py --preview` : `noindex, nofollow` sur chaque page, `robots.txt`
en `Disallow: /`, pas de sitemap, bandeau « Version de travail », et l'en-tête ci-dessus. Le script
refuse un `dist/` qui ne vient pas de `--preview`, et refuse un `dist/` de prévisualisation vers
Cloudflare.
