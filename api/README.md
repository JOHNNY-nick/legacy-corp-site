# api/ — Paiement et licences

API de paiement et de licences décrite dans `docs/07-systeme-licences.md`, écrite en standards
du web (WebCrypto, `fetch`, `Request`/`Response`) pour **Cloudflare Workers** (hébergement
final, rien n'est déployé avant la fin du projet). Elle tourne aussi sous Node.js ≥ 22 pour le
serveur local et les tests. Mode **test / démonstration** uniquement pour l'instant.

| Fichier | Rôle |
|---|---|
| `worker.mjs` | **Point d'entrée unique** : routes `/api/*` déclarées explicitement, le reste servi depuis `dist/` (`ASSETS`) |
| `checkout.mjs`, `webhook.mjs`, `order.mjs`, `activate.mjs`, `deactivate.mjs` | Les fonctions de l'API |
| `simulateur.mjs` | Action de la page de paiement **simulée** (démonstration ; refusée hors mode test) |
| `wrangler-local.jsonc` | Configuration Wrangler des **essais locaux** seulement (`npm run site`), aucun secret ; nom non standard exprès : aucune commande Wrangler lancée depuis `api/` ne la prend par défaut. **Ne jamais déployer avec** |
| `worker-purge.mjs`, `wrangler-purge.jsonc` | **Worker séparé de purge planifiée** de la démonstration en ligne (une fois par jour, aucune route HTTP) |
| `_lib/` | Code partagé : jetons ECDSA P-256 (WebCrypto), base (Neon / PGlite), limites, catalogue, adaptateurs de paiement (`stripe`, `simulateur`) et d'e-mail (`console`, `aucun`) |
| `_data/catalogue.json` | **Seule source des prix** (marqueur `[PROVISOIRE]` par prix) |
| `_data/cles-publiques.json` | Clés publiques (aucune clé privée) |
| `_data/vecteurs.json` | Vecteurs de test publiés (spec § 15) |
| `_dev/` | Serveur local du port 5190 et pages de démonstration — **jamais déployés** |
| `_outils/` | Clés, migration, purge, vecteurs, rétablissement manuel, client de test, test de concurrence — **jamais déployés** |
| `_tests/` | Tests automatiques (`node --test`), hors ligne |

## Secrets

Tous les secrets sont dans **`../legacy-corp-secrets/api.env`**, à côté du dossier du projet
et **hors de celui-ci** (ni sauvegarde zip, ni dépôt Git). Autre emplacement : variable
`LC_ENV_FILE`, qui doit aussi être hors du projet. En ligne : `wrangler secret put <NOM>`.

## Commandes (depuis `api/`)

```bash
npm install                          # une fois
npm test                             # tests hors ligne (PGlite en mémoire, simulateur)
node _outils/generer-cles.mjs        # une fois : clé de signature de test + fichier de secrets
node _outils/migrer.mjs              # crée les tables (DATABASE_URL_DIRECT si définie)
node _dev/serveur.mjs                # http://127.0.0.1:5190/boutique/
node _outils/test-concurrence.mjs    # concurrence contre le serveur local et la vraie base
node _outils/client-test.mjs activer --licence "LCL1…" --guid <faux MachineGuid>
node _outils/client-test.mjs liberer --jeton "LCA1…"
node _outils/retablir-licence.mjs --commande ord_… [--confirmer]   # litige gagné (spec § 7.5)
node _outils/vecteurs.mjs            # recopie les vecteurs dans la spec § 15
node _outils/purger.mjs              # purge selon les durées de conservation
```

## Site + API sur la même origine (parcours d'achat en local)

L'API n'émet aucun en-tête CORS : les pages doivent l'appeler sur **la même origine**. En local :

```bash
cd api
npm install            # une fois
npm run site           # http://127.0.0.1:5191/boutique/   (Ctrl+C pour arrêter)
npm run verifier-site  # dans un autre terminal, serveur lancé : 20 contrôles
```

- Moteur Cloudflare local (`wrangler dev`) : `/api/*` → `worker.mjs`, tout le reste servi depuis
  **`../dist` lu tel quel** (le lanceur ne lance jamais `build_all.py` ; construire le site avant).
- Paiement : **simulateur** ; e-mail : **aucun** (`email_sent: false`, la page de succès affiche
  la clé) ; `LICENCE_ENV=test` ; secrets lus dans `../legacy-corp-secrets/api.env` (aucun
  `.dev.vars`) ; les commandes de test sont écrites dans la base de `api.env` (Neon).
- Ouvrir **`127.0.0.1`**, pas `localhost` : `/api/simulateur` refuse toute autre origine que
  `SITE_URL` (403). Autre port : `node _dev/wrangler-local.mjs --site --port 5192`.
- **Après chaque build, relancer** `npm run site` : sous Windows, Wrangler désactive la
  surveillance de `dist/` (« watcher … EPERM ») et ne voit pas les nouveaux fichiers.
- Le port 5180 (`dist/serve.py`) sert le site seul, sans API.
- Limites **larges** de recette (`LOCAL_QA_LIMITS=1`, posé par `npm run site`) : la recette du site
  peut créer des dizaines de commandes. Remise à zéro des compteurs de la base locale :
  `npm run compteurs-zero`.
- Port déjà pris (ancien serveur resté en mémoire) : `npm run site-arret` (tous les serveurs de ce
  dossier) ou `npm run site-arret -- --port 5191`. Ctrl+C arrête aussi tout l'arbre de processus.

## Démonstration en ligne (Cloudflare, `DEMO_PUBLIC=1`)

Spec § 14 ter. Rien n'est déployé sans la décision du porteur du projet. Préparation, en local :

```bash
node _outils/generer-cles.mjs --demo      # ../legacy-corp-secrets/demo.env : clé test-demo-…, poivre
# compléter demo.env : SITE_URL (adresse fixe du projet Pages), DATABASE_URL et DATABASE_URL_DIRECT
# (projet Neon NEUF et dédié, calcul fixe 0,25 CU)
node _outils/migrer.mjs --demo           # tables + marque « demonstration » (refus si la base a des commandes)
node _outils/purger.mjs --demo           # purge à 30 jours à la main (elle tourne aussi au fil des requêtes)
node _outils/verifier-site-local.mjs --demo --base https://<adresse fixe>   # après déploiement
```

Verrou : `LICENCE_ENV=test`, `PAYMENT_PROVIDER=simulateur`, `EMAIL_PROVIDER=aucun`, `SITE_URL` en
https, clé `test-demo-…`, aucune variable `STRIPE_*`, base marquée ; sinon toutes les routes
répondent 503. Limites : 30 commandes / jour / IP, 1 000 / jour au total `[PROVISOIRE]`.
Secrets à saisir sur Cloudflare : tableau de la spec § 14 ter.

### Versions « démonstration » des logiciels (spec § 14 quater)

```bash
node _outils/licence-demo-locale.mjs --produit lyrics-vocab-pack          # .lic du serveur local (npm run site lancé)
node _outils/licence-demo-locale.mjs --produit cleanslate-pro --postes 3  #   → ../legacy-corp-secrets/licences-demo/
node _outils/vecteurs-demo.mjs          # régénère _data/vecteurs-demo.json (les signatures changent)
node _outils/messages-integration.mjs   # régénère _integration/message-*.md (après rotation de clé ou nouveaux vecteurs)
```

`_data/cles-demo.json` : clés publiques des versions démo (`test-demo-2026-12` en ligne,
`test-2026-12` en local), jamais embarquées par une version officielle. Messages autonomes pour les
sessions Clean Slate et Lyrics & Vocab : `_integration/message-clean-slate.md`,
`_integration/message-lyrics-vocab.md`.

### Avant tout déploiement : contrôle des paquets

```bash
npm run verifier-paquet      # assemble la fonction /api (Pages) et le Worker de purge avec Wrangler
```

Échec (code 1, « NE PAS DÉPLOYER ») si un paquet embarque un fichier de développement : base
locale PGlite, `_dev/`, `_outils/`, `_tests/`, `_data/vecteurs.json`, README, configuration, ou
tout fichier hors de la liste blanche ; ou s'il dépasse 400 Ko. Auto-contrôle :
`node _outils/verifier-paquet.mjs --essai-interdit` (doit échouer). Paquets conformes : `/api`
≈ 318 Ko, purge ≈ 231 Ko. En mode démonstration, l'API pose elle-même
`X-Robots-Tag: noindex, nofollow` sur toutes ses réponses (le `_headers` de Pages ne s'applique
pas aux fonctions).

### Purge planifiée (Worker séparé `legacy-corp-demo-purge`)

Une fois par jour à 03:00 UTC, il efface les données de la démonstration de plus de 30 jours
(`worker-purge.mjs`, même règle que `purger.mjs --demo` : refus sur une base non marquée
« demonstration »). Aucune route HTTP (404), aucune adresse `workers.dev`. Un seul secret :
`DATABASE_URL`. La purge à la première visite de l'heure (API) reste en secours.

**Déploiement** (plus tard, sur décision du porteur du projet ; compte Cloudflare connecté par
`npx wrangler login`), depuis `api/` :

```bash
npx wrangler deploy --config wrangler-purge.jsonc            # 1. crée le Worker et son déclencheur
npx wrangler secret put DATABASE_URL --config wrangler-purge.jsonc
#    2. coller la chaîne Neon POOLED de la démonstration (la même que celle du projet Pages)
```

Rien d'autre à configurer : le déclencheur (`0 3 * * *`), l'absence d'adresse publique
(`workers_dev: false`) et les journaux (`observability`) sont dans `wrangler-purge.jsonc`.

**Vérifier qu'elle tourne** :
- Tableau de bord Cloudflare → Workers & Pages → `legacy-corp-demo-purge` → **Settings →
  Trigger Events → View events** : les dernières exécutions (100 au plus) et leur statut
  (succès / échec).
- Même Worker → **Observability** (journaux) : une ligne JSON par exécution, par exemple
  `{"evenement":"purge-demo","resultat":"ok","lignes_effacees":{"postes":0,"licences":2,"commandes (avec l'adresse e-mail)":2,…},"total":4,…}`,
  ou `"resultat":"erreur"` avec la cause (sans secret ni adresse e-mail). Conservation des
  journaux sur l'offre gratuite : quelques jours (3 jours dans la grille tarifaire lue le
  2026-12-03, 7 jours dans le tableau des limites de la même page) : consulter au moins une
  fois par semaine.
- En direct : `npx wrangler tail legacy-corp-demo-purge`.
- Essai en local (moteur Cloudflare, aucun déclenchement automatique) :
  `npx wrangler dev --config wrangler-purge.jsonc --port 5194`, puis
  `curl "http://127.0.0.1:5194/cdn-cgi/local/scheduled?cron=0+3+*+*+*"` (avec `DATABASE_URL`
  fournie par l'environnement, jamais par un fichier du projet). Sur une base non marquée : refus
  attendu, ligne `"resultat":"erreur"`.

## Stripe en mode test (bac à sable)

1. CLI Stripe : `winget install --id Stripe.StripeCli -e`, puis `stripe sandbox create --email …`
   (bac à sable anonyme, clés `rkcs_test_…`, **expire au bout de 7 jours** sauf réclamation).
2. Dans `api.env` : `PAYMENT_PROVIDER=stripe`, `STRIPE_SECRET_KEY=rkcs_test_…` (ou `sk_test_…`).
3. Terminal 1 : `stripe listen --events checkout.session.completed,checkout.session.async_payment_succeeded,checkout.session.async_payment_failed,checkout.session.expired,charge.refunded,charge.dispute.created,charge.dispute.updated --forward-to http://127.0.0.1:5190/api/webhook` ;
   recopier le secret `whsec_…` affiché dans `STRIPE_WEBHOOK_SECRET`.
4. Terminal 2 : `node _dev/serveur.mjs`, puis `http://127.0.0.1:5190/boutique/`.
5. Cartes de test Stripe : `4242 4242 4242 4242` (accepté), `4000 0000 0000 0002` (refusé).

Une clé `sk_live_…` est **refusée** tant que `LICENCE_ENV=test`, et un événement Stripe
`livemode: true` aussi.
