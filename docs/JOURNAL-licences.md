# Journal — Paiement et licences

Journal propre à la session « Licences » (territoire : `api/`, `docs/07-systeme-licences.md`,
ce fichier). Le journal du site reste `docs/JOURNAL.md`, tenu par la session Site.

---

## À intégrer par la session Site

Liste tenue à jour par la session Licences ; le porteur du projet la transmet.
Contexte (2026-12-01) : Clean Slate passe en **open core**. Community (MIT) est gratuit et sans
licence ; seul **Clean Slate Pro** (module propriétaire, pas encore sorti) se vend, par poste,
prix `[PROVISOIRE]`, en **mode démonstration** uniquement.

### CLAUDE.md

1. **CLAUDE.md et `docs/02-cahier-technique.md` disent encore « pas de back-end, le
   formulaire fonctionne par `mailto:` ». L'API de licences est une décision prise ; les
   mettre à jour ainsi :**
   - **Le formulaire de contact reste en `mailto:`** (inchangé).
   - **Une API existe dans `api/`**, limitée au **paiement et aux licences** : fonctions Vercel
     Node.js sans framework (`checkout`, `webhook`, `order`, `activate`, `deactivate`),
     spécifiées dans `docs/07-systeme-licences.md`. Rien d'autre ne passe par un back-end
     (ni contact, ni comptes, ni suivi).
   - Dans « Ce qu'il ne faut pas faire », remplacer « Ajouter un back-end » par « Ajouter un
     back-end en dehors du périmètre de `api/` ».
   - La règle 8 (« aucune ressource externe chargée par les pages ») reste inchangée : les
     pages n'appellent que `/api`, sur la même origine. Le paiement se fait sur la page
     hébergée du prestataire, **par redirection** (lien sortant), jamais dans une iframe ni
     par un script tiers.
   - Cahier technique : ajouter une section « API de paiement et de licences » (périmètre,
     renvoi vers `docs/07-systeme-licences.md`, secrets hors projet, mode démonstration).
2. Prérequis : Node.js 22 ou plus récent pour `api/` (tests, serveur local sur le port 5190).
3. Tableau des documents de référence : ajouter `docs/07-systeme-licences.md` et
   `docs/JOURNAL-licences.md`.
4. La règle `--production` (aucun `[PROVISOIRE]`) s'étend au catalogue
   `api/_data/catalogue.json` (champ `provisional`) : `build_all.py --production` devrait
   échouer s'il reste une édition `provisional: true` affichée en vente.
5. Mentionner que les secrets de `api/` vivent dans `../legacy-corp-secrets/api.env`, hors du
   projet.

### Sauvegardes, Git, publication

6. `scripts/sauvegarde.py` : `.git/`, `node_modules/` (dont `api/node_modules/`) et
   `__pycache__/` sont exclus à tous les niveaux (réécriture par la session Site, 2026-12-01 ;
   vérifié). Reste à exclure tout fichier `.env*`, par prudence (les secrets réels sont hors
   du projet).
7. **Git (exception au CLAUDE.md, accordée le 2026-12-01, confirmée : le dépôt local est
   conservé, aucun dépôt distant ni push avant la fin du projet)** : un dépôt Git **local**
   existe à la racine (branche `main`, aucun dépôt distant, aucun push). Mettre à jour la ligne « Pas de Git
   pour l'instant » du CLAUDE.md (section « Façon de travailler ») : dépôt local créé pour la
   revue de sécurité ; la sauvegarde zip de fin de phase reste la règle ; pas de dépôt distant
   sans décision du porteur du projet. `.gitignore` complété (build/, dist/, qa/captures/,
   node_modules/, `.env*`, fichiers de secrets, liaisons `.netlify/` `.vercel/`, `*.zip`).
   La référence `refs/remotes/origin/HEAD` est **locale** (base de la revue), pas un dépôt
   distant.
8. **Hébergement final sur Cloudflare (décision du 2026-12-01), plus Vercel** : site sur
   Cloudflare Pages ; **l'API servie par des fonctions Pages dans le même projet, sur la même
   adresse** (pas de Worker séparé, pas de CORS). Au déploiement, avec la session Licences :
   `functions/api/[[path]].js` (une ligne : `worker.fetch(context.request, context.env)` sur
   `api/worker.mjs`) et `_routes.json` (`{"version": 1, "include": ["/api/*"], "exclude": []}`)
   dans le dossier publié ; secrets par `wrangler pages secret put` ; détails : spec § 14 bis.
   `api/wrangler-local.jsonc` (ex-`wrangler.jsonc`, renommé le 2026-12-08) ne sert qu'aux essais
   locaux du moteur Workers ; **ne lancer aucune commande Wrangler de déploiement depuis `api/`**. En fin de projet seulement : `scripts/publier.py`
   à remplacer par un déploiement `wrangler deploy` ; mettre à jour CLAUDE.md et
   `docs/02-cahier-technique.md` (hébergement) ; en-têtes de sécurité (CSP…) à porter sur
   Cloudflare.
   Ancien texte : `scripts/publier.py` déploie `dist/` seul : les fonctions `api/` n'y sont pas. **En fin de
   projet seulement** : soit `build_all.py` copie `api/` dans `dist/` (sans `_dev/`, `_tests/`,
   `_outils/`, `node_modules/`, `README.md`), avec `package.json` et `package-lock.json` ; soit
   le déploiement part de la racine avec `outputDirectory: "dist"`. À vérifier à ce moment-là
   sur la documentation Vercel : que les fichiers et dossiers préfixés `_` dans `api/` ne
   deviennent pas des fonctions.
9. `vercel.json` (fin de projet) : région des fonctions `cdg1` (Paris, près de la base à
   Francfort) ; en-têtes `Cache-Control: no-store` sur `/api/*`.

### Pages et contenus (prix et conditions `[PROVISOIRE]`)

9 bis. **Prix indicatifs** (mis à jour le 2026-12-03, à la demande du porteur du projet) : les
    trois prix de Clean Slate Pro (10, 25, 40 €, montants inchangés) portent désormais
    `"note": "indicatif"` au lieu de `[PROVISOIRE]` dans `api/_data/catalogue.json` (format
    `"prices": {"1": {"amount": 1000, "note": "indicatif"}, …}`). La boutique affiche « Prix
    indicatif » et lit `amount`. **Côté serveur, un prix « indicatif » reste invendable en vraie
    production** (`not_for_sale`, comme `[PROVISOIRE]` ; testé) : il se vend seulement en mode
    test (démonstration). Recommandation pour `build_all.py --production` de la **vraie** mise en
    ligne : échouer aussi sur un prix noté « indicatif », par cohérence avec le serveur (le build
    de la version démo, lui, l'accepte).
#### Contrat commun aux pages du parcours d'achat (points 9 ter à 13)

- **Origine** : toutes les pages appellent l'API **sur la même origine** (`/api/...`, chemin
  relatif) ; aucun en-tête CORS n'est émis. Voir le point 13 bis (Pages + Worker séparé).
- **Requêtes** : `POST`, en-tête `Content-Type: application/json`, corps JSON ≤ 8 Kio.
- **Erreurs** : toujours `{"error": {"code": "…", "message": "…"}}`. Afficher `message`
  (français, prévu pour le public) avec `textContent`, jamais `innerHTML` ; décider du
  comportement d'après `code`. `429` porte l'en-tête `Retry-After` (secondes).
- **Erreur réseau ou réponse non JSON** : « Service momentanément indisponible, réessayez dans
  un instant. »
- **Mode** : **toutes** les réponses de l'API (succès et erreurs) portent
  `"mode": "demonstration"` en test (y compris la démonstration en ligne), `"production"` sinon ;
  dans une erreur, à côté de `error` : `{"error": {…}, "mode": "demonstration"}`. Le bandeau du
  point 10 est affiché dès le build.
- **Essai en local (site + API sur la même origine)** — le parcours d'achat ne fonctionne
  qu'en local jusqu'à la mise en ligne finale (aucune API sur la prévisualisation Vercel) :
  1. une fois : `cd api` puis `npm install` ;
  2. construire le site comme d'habitude (`python engine/tools/build_all.py`) ;
  3. `cd api` puis `npm run site` → **http://127.0.0.1:5191/boutique/** (Ctrl+C pour
     arrêter). Le lanceur **lit `dist/` tel quel** (il ne lance jamais `build_all.py`) ; `/api/*`
     passe par l'API, tout le reste est servi depuis `dist/`, comme en ligne. Paiement :
     simulateur ; e-mail : aucun (`email_sent: false`) ; secrets lus dans
     `../legacy-corp-secrets/api.env` ; commandes de **test** écrites dans la base Neon.
  4. vérification automatique (serveur lancé, autre terminal) : `cd api` puis
     `npm run verifier-site` (pages, routes `/api`, parcours simulé complet, licence vérifiée).
  - Ouvrir **127.0.0.1**, pas `localhost` : `/api/simulateur` refuse une autre origine (403).
  - **Après chaque build, relancer `npm run site`** : sous Windows, Wrangler désactive la
    surveillance de `dist/` (« watcher … EPERM ») et ne voit pas les nouveaux fichiers.
  - Le port 5180 (`dist/serve.py`) reste le serveur du site seul : sur ce port, les appels
    `/api` échouent (réponse non JSON → message « Service momentanément indisponible… »).
  - **Recette** (2026-12-03) : `npm run site` applique des limites **larges** (1 000 / h pour
    chaque route, machine locale et mode test seulement) : la recette peut créer ses 12
    commandes par passage, et bien plus. Remise à zéro des compteurs : `npm run compteurs-zero`.
  - **Serveurs restés en mémoire** : `npm run site` refuse désormais un port déjà pris et
    indique la commande d'arrêt : `npm run site-arret` (tous les serveurs lancés depuis `api/`)
    ou `npm run site-arret -- --port 5191`. Ctrl+C arrête tout l'arbre (wrangler, workerd).
- **Modèles fonctionnels** (comportement seulement, visuel à refaire) : `api/_dev/pages/`
  (`boutique.html` + `boutique.js`, `simulateur.html` + `simulateur.js`, `succes.html` +
  `succes.js`). Spécification complète de l'API : `docs/07-systeme-licences.md` § 8.

9 ter. **Page de paiement de démonstration** `/boutique/paiement-demo/` (démonstration du
    cours par le **simulateur, y compris en ligne**). Bandeau très visible « Mode démonstration :
    aucun paiement réel — prestataire simulé ». `noindex`, `Referrer-Policy: no-referrer`.
    - **Entrée** : l'URL reçue de `/api/checkout` porte `session` (`sim_…`), `commande`
      (`ord_…`) et `secret`. La page les lit, garde `commande` et `secret` en mémoire.
    - **Montant à afficher** : au chargement, `POST /api/order` avec
      `{"order_id": "<commande>", "secret": "<secret>"}` (valeurs lues dans l'adresse). Avant
      le paiement, la réponse est `202 {"status": "pending", "amount": 2500, "currency": "eur",
      "mode": "demonstration"}` : afficher `amount` / 100 dans la devise (« 25,00 € »). Le
      montant vient du serveur (enregistré en base), survit au rechargement, et **aucun
      stockage du navigateur** n'est utilisé. Si la réponse est `200` avec un statut déjà connu
      (`paid` : commande déjà payée, par exemple après un retour arrière), aller à la page de
      succès ; `404` : « Lien de paiement invalide, recommencez depuis la boutique. » ; erreur
      réseau : ne pas afficher de montant (les boutons restent utilisables).
    - **Saisie** : un champ e-mail (destinataire de la licence) ; deux boutons « Simuler un
      paiement réussi » et « Simuler un échec ».
    - **Appel** : `POST /api/simulateur` avec
      `{"session": "sim_…", "outcome": "paid" | "failed", "email": "…"}`.
    - **Réponse `200`** : `{"status": "paid" | "failed" | <statut déjà connu>, "mode": "demonstration"}`.
      - `paid` → aller à `/boutique/succes/?commande=…&secret=…` ;
      - `failed` → aller à `/boutique/` avec le message « Paiement simulé refusé : aucune
        licence n'a été créée. » ;
      - autre statut (commande déjà traitée, par exemple après un double clic) → `paid` : aller
        à la page de succès ; sinon, boutique.
    - **Erreurs** : `400 invalid_request` (lien incomplet : « Lien de paiement invalide,
      recommencez depuis la boutique. ») ; `403 forbidden` (page servie depuis une autre
      origine : ne doit pas arriver) ; `404 not_found` (session inconnue, ou simulateur
      désactivé) ; `429 rate_limited` ; `502 provider_error` ; `503 service_unavailable`
      (mode production : le simulateur est refusé). Afficher `message`.
    - Le paiement simulé n'accepte ni carte ni donnée bancaire : **aucun champ de carte**.
10. **Mode démonstration** : sur la boutique, le panier, la page de paiement simulée, la page de
    succès (et toute page du parcours d'achat), un bandeau bien visible **« Mode
    démonstration : aucun paiement réel »**. Il est affiché dès le build (le site est construit
    en mode test), et non seulement après un appel à l'API. Les pages du parcours sont en
    `noindex`.
11. **Boutique** (`/boutique/`) : fiches lues **au build** depuis `api/_data/catalogue.json`
    (seule source des prix ; montants en centimes dans `prices["<postes>"].amount`, devise
    `currency`) :
    - **Clean Slate Pro** (`product: "cleanslate-pro"`, `edition: "standard"`) : choix du nombre
      de postes (clés de `prices` : 1, 3, 5), prix affiché depuis `amount` avec l'étiquette
      « Provisoire » si `note` contient `[PROVISOIRE]` (point 9 bis), bouton « Ajouter au
      panier ». Préciser que Pro n'est pas encore sorti (achat de démonstration).
    - **Clean Slate Community** (`sellable: false`, `reason: "open_source"`) : « Gratuit et
      open source (MIT), sans licence » + lien de téléchargement existant.
    - **Kratos** (`reason: "not_released"`) : « Pas encore disponible », aucun achat.
    - **Lyrics & Vocab** (`reason: "invitation"`) : « Sur invitation ».
    - **Cybersécurité, sur mesure** : « Sur devis » → contact (hors catalogue).
    - **Produits de la boutique de DÉMONSTRATION** (ajoutés le 2026-12-03 ; `demo_only: true`,
      note « indicatif » : version démo du site **uniquement** ; le build de la vraie mise en
      ligne ne doit pas les proposer, et l'API les refuse en vente réelle) :
      - **Kratos Entreprise** (`product: "kratos-entreprise"`, `edition: "standard"`, `seats: 1`) :
        « licence entreprise », **2 800 €** (« Prix indicatif »), paiement unique, licence à vie,
        1 serveur (1 installation chez le client), utilisateurs illimités ; mention
        « Maintenance payante, sur devis » (champ `maintenance`). Texte de l'édition : champ
        `description`. Unité : `seat_label` (« installation »).
      - **Lyrics & Vocab — Pack toutes les langues** (`product: "lyrics-vocab-pack"`,
        `edition: "standard"`, `seats: 1`) : **10 €** (« Prix indicatif »), paiement unique,
        licence à vie, 1 appareil ; préciser : licence de démonstration, aucune langue n'est
        réellement développée.
      - **Kratos Particulier** : gratuit et **sans licence** (comme Clean Slate Community) :
        **pas** dans le catalogue, pas de bouton d'achat (lien ou mention seulement).
      - Les fiches `kratos` et `lyrics-vocab` existantes restent non vendables (vente réelle).
    - **Panier de plusieurs produits** : accepté par `/api/checkout` (une commande, un total,
      une licence par unité de chaque ligne ; testé). La page de succès affiche chaque licence
      avec son `product_name` et ses `seats` ; l'unité affichée vient de `seat_label`
      (« 1 installation », « 1 appareil », sinon « poste(s) »).
12. **Panier** : `localStorage` uniquement (aucun cookie), contenant seulement des lignes
    `{product, edition, seats, quantity}` ; prix ré-affichés depuis le catalogue (jamais
    envoyés à l'API) ; case « J'accepte les conditions générales de vente ».
    - **Limites** : 1 à 10 lignes ; `quantity` de 1 à 10 ; `seats` parmi les clés de `prices`.
    - **Appel** : `POST /api/checkout` avec `{"items": [{"product", "edition", "seats", "quantity"}, …]}`.
    - **Réponse `200`** : `{"order_id": "ord_…", "url": "…", "amount": 2500, "currency": "eur",
      "mode": "demonstration"}` → vider le panier, puis `location.href = url`. `amount` est le
      **total en centimes calculé par le serveur** (à afficher divisé par 100, ex. « 25,00 € »),
      `currency` la devise en minuscules ; affichage seulement (spec § 8.2). La page de
      paiement simulé, elle, obtient le montant par `/api/order` (point 9 ter), pas par le
      panier. `url` mène soit à la page Stripe (en test avec
      Stripe), soit à `/boutique/paiement-demo/…` (simulateur) : ne pas présumer laquelle.
    - **Erreurs** (afficher `message`, garder le panier) : `400 invalid_request` (panier vide
      ou mal formé), `400 unknown_product`, `400 invalid_option` (postes non proposés : retirer
      la ligne), `400 not_for_sale` (produit non vendable, ou prix provisoire en production),
      `400 cart_too_large`, `413 payload_too_large`, `429 rate_limited`, `502 provider_error`
      (« Le service de paiement est indisponible, réessayez plus tard. »), `503
      service_unavailable`.
13. **Page de succès** `/boutique/succes/` : `noindex`, `Referrer-Policy: no-referrer`.
    - **Entrée** : lit `commande` et `secret` dans l'URL, les garde **en mémoire** (variables
      JavaScript), puis efface l'URL (`history.replaceState`). Ne pas les mettre dans
      `localStorage`.
    - **Appel** : `POST /api/order` avec `{"order_id": "ord_…", "secret": "…"}`.
    - **États à afficher** :
      - `202` `{"status": "pending"}` : « Paiement en cours de confirmation… » ; nouvel
        essai toutes les 2 s, 30 fois au plus ; ensuite : « La confirmation prend plus de temps
        que prévu. » + bouton « Réessayer » (relance avec les valeurs en mémoire).
      - `200` `{"status": "paid", "email", "email_sent", "licences": [...]}` : « Paiement
        confirmé. » ; si `email_sent` est vrai : « Vos licences ont aussi été envoyées à
        {email}. » ; s'il est faux (démonstration en ligne, aucun e-mail) : « Conservez
        votre clé : aucun e-mail n'est envoyé en mode démonstration. » Pour chaque licence :
        `product_name`, `seats` (« 3 postes »), `expires_at` (`null` = sans limite de durée),
        la clé `licence` dans un bloc à coupure libre (`word-break: break-all`), un bouton
        « Copier » (presse-papiers) et un lien « Télécharger le fichier .lic » (contenu : la clé
        suivie d'un retour à la ligne ; nom : `<product>-<licence_id>.lic`).
      - `200` `{"status": "failed"}` : « Le paiement a échoué : aucune licence n'a été créée. »
      - `200` `{"status": "expired"}` : « La session de paiement a expiré. »
      - `200` `{"status": "refunded"}` : « Commande remboursée : les licences ont été
        révoquées. »
      - `200` `{"status": "disputed"}` : « Paiement contesté auprès de la banque : les licences
        ont été révoquées. »
      - `404 order_not_found` : « Commande introuvable. Vérifiez le lien, ou écrivez-nous. »
        (même réponse si le secret est faux).
      - `410 order_secret_expired` : afficher `message` (« Ce lien a expiré : vos licences vous
        ont été envoyées par e-mail. »).
      - `429 rate_limited` : « Trop de tentatives, réessayez dans quelques minutes. »
      - Erreur réseau / `5xx` : message commun ci-dessus + bouton « Réessayer ».
    - Modèle fonctionnel : `api/_dev/pages/succes.js` (DOM sans `innerHTML`). Attention : ce
      modèle écrit toujours « Licences envoyées aussi à … » ; la vraie page doit tenir compte de
      `email_sent`.
13 bis. **Origine de l'API** : réglé (P11) — fonctions Pages dans le même projet, même
    adresse : les appels `/api/...` restent sur la même origine. `SITE_URL` (secret de l'API)
    doit être l'origine exacte du site publié : la route `/api/simulateur` refuse toute autre
    origine.
14. **Le site ne doit plus proposer de licence gratuite** pour Clean Slate (retirée de la v1).
15. **CSP** : `connect-src 'self'` (appels `/api` sur la même origine). La redirection vers
    la page de paiement se fait par `location.href`, pas par un formulaire.
16. **Confidentialité** : nouveau traitement « achat et activation de Clean Slate Pro » :
    données (e-mail, licences, empreinte d'appareil **hachée** dérivée du `MachineGuid` de
    Windows, IP hachée 48 h pour les limites), finalités, durées (spec § 11), sous-traitants :
    prestataire de paiement (Stripe ou simulateur en démonstration), hébergeur (Cloudflare : Pages
    pour le site, Workers pour l'API), base de données (Neon, région Francfort) ; service d'e-mail à désigner. Préciser que **Clean Slate
    Community n'envoie aucune donnée**. `[PROVISOIRE]` jusqu'au choix définitif.
    **Démonstration en ligne** (décision du 2026-12-02) : l'adresse e-mail est **demandée** sur
    la page de paiement simulé, **n'est jamais utilisée pour un envoi** (aucun e-mail n'est
    envoyé), et est **effacée avec la commande au bout de 30 jours** (purge automatique) ; même
    durée pour les licences et les postes de démonstration. L'hébergeur de la base (Neon) garde
    en plus un historique de restauration de **6 heures** (offre gratuite). La page
    Confidentialité et la page « Conditions de la démonstration » doivent le dire. Pas de
    prestataire de paiement en démonstration (simulateur, aucun paiement réel).
17. **FAQ** : « Quelle différence entre Clean Slate Community et Pro ? », « Qu'est-ce qu'un
    poste ? », « Comment changer d'ordinateur ? » (libérer le poste ; 3 fois par 30 jours ;
    réinstaller Windows compte comme un nouvel ordinateur), « Pro marche-t-il hors ligne ? »
    (30 jours), « J'ai perdu ma licence » (e-mail, sinon formulaire de contact). Valeurs
    `[PROVISOIRE]`.
18. **« Livraison et accès »** : licence affichée immédiatement et envoyée par e-mail,
    activation dans le logiciel, pas d'envoi physique.
19. **Conditions générales de vente** `[PROVISOIRE]`, **à faire relire par un juriste** :
    licence de Pro par poste, durée, droit de rétractation pour un contenu numérique,
    remboursement (révocation de la licence), prix et devise (EUR en démonstration), TVA,
    droit applicable ; et la distinction avec la licence MIT de Community.

20. **Démonstration en ligne (Cloudflare, `DEMO_PUBLIC=1`, décision du 2026-12-02)** — spec
    § 14 ter. Côté API, tout est prêt (rien n'est déployé) :
    - **Valeurs à afficher** : conservation **30 jours** (commandes, adresse e-mail, licences,
      postes), effacement **automatique chaque jour** (Worker de purge planifiée, décision du
      2026-12-03), plus 6 heures d'historique de restauration chez Neon ; limites `[PROVISOIRE]` :
      30 commandes par jour et par adresse IP, 1 000 par jour au total.
    - **Plafond atteint** : `429 rate_limited`, message « La démonstration a atteint sa limite du
      jour, réessayez demain. » (afficher `message`, comme toute erreur).
    - **Adresse de paiement** : en ligne, l'API garantit `url` = `SITE_URL/boutique/paiement-demo/?…`
      (même origine). La vérification côté page (refus de rediriger sinon) reste utile.
    - **Licences de démonstration** : signées par une clé `test-demo-…` jamais publiée, refusées
      par toute version de Clean Slate Pro. Activation et libération en ligne possibles (même
      contrat, § 8.5 et § 8.6), postes effacés à 30 jours. Texte suggéré : « Licence de
      démonstration, sans valeur : elle n'active pas Clean Slate Pro. »
    - **Adresse fixe** : `SITE_URL` = l'adresse fixe du projet Pages de la démo (ou son domaine).
      Les adresses propres à chaque déploiement (`<hash>.<projet>.pages.dev`) n'ont pas l'API
      (503) : la démonstration d'achat se fait sur l'adresse fixe seulement.
    - **Non indexé** : le `_headers` de Pages ne s'applique pas aux fonctions ; **l'API pose
      elle-même** `X-Robots-Tag: noindex, nofollow` sur toutes ses réponses en démonstration
      (2026-12-03, testé). Rien à ajouter côté site pour `/api/*`.
    - **Contrôle des paquets avant déploiement** (2026-12-03) : `scripts/publier.py --cible
      cloudflare-demo` doit lancer `node api/_outils/verifier-paquet.mjs` et **s'arrêter si le
      code de sortie n'est pas 0** (aucun fichier de développement dans la fonction `/api` ni dans
      le Worker de purge ; PGlite n'est plus embarqué : 318 Ko au lieu de 1 048 Ko).
    - **Prix « indicatif »** : acceptés par l'achat de démonstration du site public (confirmé et
      testé le 2026-12-03) ; refusés seulement en vente réelle.
    - **Déploiement** : avec les deux sessions, sur demande du porteur du projet ; secrets à saisir :
      tableau de la spec § 14 ter (préparés par `generer-cles.mjs --demo`, base par
      `migrer.mjs --demo`). Après déploiement : `verifier-site-local.mjs --demo --base <SITE_URL>`.

21. **Versions « démonstration » des logiciels** (décision du 2026-12-04 ; spec § 14 quater) :
    Clean Slate et Lyrics & Vocab auront une version démo **publique**, **téléchargeable sur le
    site de démonstration**, qui exige une licence de démonstration et ne débloque rien de réel
    (écrans « Édition Pro (démonstration) activée », « Pack toutes les langues activé »). Côté
    site : liens de téléchargement de ces versions démo (fichiers fournis par les sessions des
    logiciels) sur le site de démonstration **seulement**, avec la mention « version de
    démonstration » ; sur la page de succès, rappeler que le fichier `.lic` s'importe dans la
    version démo du logiciel. Kratos : aucune version démo (le logiciel n'existe pas).

---

## Points ouverts

| # | Point | Depuis | Attend |
|---|---|---|---|
| P1 | (Voir P8.) **Prestataire de paiement de production à choisir (Stripe indisponible au Maroc).** Stripe sert uniquement au mode test. Rien de propre à Stripe hors de `api/_lib/paiement/stripe.mjs` (vérifié). Recherche des alternatives : après la security-review, à la demande du porteur du projet. | 2026-12-01 | Discussion |
| P2 | Fichier `api.env` : les réglages Stripe et Neon annoncés ne sont pas dans `../legacy-corp-secrets/api.env` (fichier inchangé depuis sa création, 15 h 13 ; aucune autre copie trouvée). Tests Stripe et Neon non lancés. | 2026-12-01 | Porteur du projet |
| P3 | Test de bout en bout Stripe (4242…, 4000 0000 0000 0002), vérification des signatures sur de vraies notifications (chaîne signée `t.corps`), concurrence des postes sur Neon. | 2026-12-01 | P2 |
| P4 | ~~`/security-review` exige un dépôt Git.~~ **Réglé (L3)** : dépôt local, revue lancée. | 2026-12-01 | — |
| P5 | ~~Litiges et remboursements partiels.~~ **Décidé (L3)** : rétrofacturation → révocation ; partiel → licence conservée. | 2026-12-01 | — |
| P6 | E-mail au client à la révocation (remboursement total, rétrofacturation). **Décidé :** oui, ton neutre + marche à suivre en cas d'erreur, avec tests. | 2026-12-01 | À implémenter |
| P7 | Litige gagné. **Décidé :** rétablissement **à la main** ; procédure (outil) à documenter dans la spec. | 2026-12-01 | À implémenter |
| P8 | **Prestataire de paiement de production : à décider plus tard par le porteur du projet et ses associés.** Stripe n'est pas proposé aux entreprises au Maroc. **Candidat sérieux : YouCan Pay** (prestataire marocain ; documentation lue le 2026-12-01 : mode bac à sable avec clés et cartes de test, notifications signées HMAC-SHA256 avec la clé privée, remboursements documentés ; non documentés : bac à sable avant validation du compte, EUR, litiges). **Contrainte à étudier :** son formulaire de paiement s'affiche par un script externe (`yp.js`) inséré dans la page, contraire à la règle 8 du CLAUDE.md ; piste : exception limitée à la seule page de paiement. Pas utilisé pour la démonstration. | 2026-12-01 | Associés |
| P9 | **Code porté (L4), validé dans `workerd` (L6), hébergement par fonctions Pages (L8).** Reste à vérifier **au déploiement** : (a) qu'un `CF-Connecting-IP` forgé par le client est écrasé par Cloudflare ; (b) l'intégration du paquet npm Neon aux fonctions Pages ; (c) le `_routes.json` déployé (`/api/*` seulement) ; (d) le temps CPU réel par route (tableau de bord) ; (e) **aucun cookie ni script ajouté par Cloudflare** sur les pages et les réponses de l'API (sinon, mettre à jour la page Confidentialité ; décision du 2026-12-02). Pour la démonstration en ligne : (f) `X-Robots-Tag: noindex` sur les pages et `/api/*` ; (g) `verifier-site-local.mjs --demo --base <SITE_URL>` ; (h) une adresse de déploiement (`<hash>.<projet>.pages.dev`) répond 503 sur `/api`. | 2026-12-01 | Déploiement |
| P10 | Comptes. **Neon : créé** (Francfort). **Stripe : bac à sable anonyme créé par le porteur du projet depuis le Maroc, fonctionnel (L5)** ; il expire au bout de 7 jours (`stripe sandbox create` à refaire ensuite). | 2026-12-01 | — |
| P12 | **À faire relire par un juriste avant la production** : (1) l'usage commercial de l'offre gratuite de Cloudflare, ni autorisé ni interdit dans les pages lues le 2026-12-01 (tarifs, limites, offres, conditions de la plateforme développeur, contrat d'abonnement) ; (2) la clause § 2.2.1 (h) du contrat d'abonnement, qui interdit de « traiter ou collecter des informations de carte bancaire » sur une propriété web bénéficiant de services gratuits : le site n'en collecte aucune (paiement sur la page hébergée du prestataire, simulateur sans champ de carte). | 2026-12-01 | Juriste |
| P13 | **Calcul Neon de la démonstration en ligne** (L12) : l'offre gratuite donne 100 CU-heures par mois et par projet (400 h à 0,25 CU) ; épuisé → base suspendue jusqu'au mois suivant (API en 503, site statique en ligne). Le plafond de 1 000 commandes par jour ne le garantit pas : seul compte le temps d'activité (veille après 5 min sans requête). Activité continue ≈ 730 h / mois → épuisé vers le 17ᵉ jour. Peu probable pour une démonstration de cours ; à surveiller dans le tableau de bord Neon, sinon offre « Launch » (payante). | 2026-12-03 | Porteur du projet |
| P14 | **Fermé (L13).** Purge sans visite : décision du 2026-12-03, option (b) : Worker séparé `legacy-corp-demo-purge`, déclencheur quotidien (03:00 UTC), aucune route HTTP, même règle que `purger.mjs --demo`, un seul secret (`DATABASE_URL`) ; purge au fil des requêtes gardée en secours. Préparé, non déployé. | 2026-12-03 | — |
| P11 | **Fermé (L8).** Décision : l'API est servie par des **fonctions Cloudflare Pages, dans le même projet et sur la même adresse que le site** ; pas de Worker séparé, pas de CORS, pas de domaine nécessaire. Couche `functions/` à créer au déploiement avec la session Site. | 2026-12-01 | — |

---

## Placeholders

| Élément | Où | État |
|---|---|---|
| Prix de Clean Slate Pro : 1 poste 10 €, 3 postes 25 €, 5 postes 40 € | `api/_data/catalogue.json` (note sur **chacun** des trois prix) | « indicatif » depuis le 2026-12-03 (avant : `[PROVISOIRE]`) ; toujours invendables en vraie production |
| Kratos Entreprise 2 800 € (3 000 USD, BCE 2026-12-03) ; Pack Lyrics & Vocab 10 € | `api/_data/catalogue.json` (`demo_only`, note « indicatif ») | démonstration seulement (décision du 2026-12-03), refusés en vente réelle |
| Devise EUR | idem | XOF plus tard (adaptateur FedaPay) |
| Grâce hors ligne 30 j, renouvellement 7 j, 3 libérations / 30 j | spec § 5.2, § 8.6 ; `api/_lib/postes.mjs`, `limites.mjs` | `[PROVISOIRE]`, acceptées pour commencer |
| Limites contre les abus | spec § 8.7 ; `api/_lib/limites.mjs` | `[PROVISOIRE]` |
| Limites de la démonstration en ligne : 30 commandes / jour / IP, 1 000 / jour au total | spec § 8.7, § 14 ter ; `DEMO_LIMITS` | `[PROVISOIRE]` (décision du 2026-12-02) |
| Validité du secret de commande (7 j) | spec § 7.3 ; `api/order.mjs` | `[PROVISOIRE]` |
| Durées de conservation | spec § 11 ; `api/_outils/purger.mjs` | `[PROVISOIRE]`, juriste |
| Conservation de la démonstration en ligne : 30 jours | spec § 11, § 14 ter ; `api/_lib/purge.mjs` | décidée le 2026-12-02 |
| Expéditeur des e-mails (`licences@exemple.invalid`) | fichier de secrets | en attente d'un nom de domaine |

---

## Entrées

### Licences L20 — `api/wrangler.jsonc` renommé en `wrangler-local.jsonc` (2026-12-08)

**Contexte :** incident Wrangler du 2026-12-05 (journal de la session Site) : `wrangler pages
project create legacycorp`, lancé **depuis `api/`**, a créé un Worker et envoyé `dist/`.
Explication probable donnée au porteur du projet : Wrangler a lu `api/wrangler.jsonc` (Worker
`worker.mjs` + fichiers statiques `../dist`), nom de configuration **par défaut**.
**Décision du porteur du projet :** renommer ce fichier pour qu'aucune commande Wrangler lancée
depuis `api/` ne le prenne par défaut.
**Fait :** `git mv api/wrangler.jsonc api/wrangler-local.jsonc` (en-tête : essais locaux
seulement, ne jamais déployer avec) ; `_dev/wrangler-local.mjs` (`--config wrangler-local.jsonc`) ;
README ; spec § 14 bis ; point 8 de la liste « À intégrer » (aucune commande de déploiement depuis
`api/`). Plus aucun `wrangler.json`, `wrangler.jsonc` ni `wrangler.toml` dans `api/` ni dans ses
dossiers parents (Wrangler les cherche aussi en remontant). `wrangler-purge.jsonc` (nom non
standard) n'est pas concerné. Le contrôle des paquets refuse déjà tout `wrangler*.jsonc`.
**Vérifié :** `npm run site` (port 5193, en vraie console) puis `verifier-site` : 25/25 ; serveur
arrêté par `site-arret` ; `npm test` 69/69 (dont l'assemblage du Worker de purge).
**Commit prévu :** `chore(api): wrangler.jsonc renommé wrangler-local.jsonc (aucune configuration Wrangler par défaut dans api/)`

### Licences L19 — Lyrics & Vocab : prise en compte, codes de /api/deactivate (2026-12-04)

**Retour de la session Lyrics & Vocab :** build release (démo publique) n'épingle que
`test-demo-2026-12` (vérifié absent de `test-2026-12`, réservée à debug et profile) ; ordre
`v, typ, env, prd, seats` ; **15/15 vecteurs conformes** ; tableau de libération appliqué ;
dates du 409 en ISO 8601, `rfa`/`exp` lus dans le jeton vérifié. Question : effacer licence et
jeton si `/api/deactivate` répond `licence_not_found`, `licence_revoked` ou `licence_expired` ?
**Réponse (vérifiée dans le code) :** conforme par prudence, mais `/api/deactivate` ne renvoie
**jamais** ces trois codes : licence purgée → `activation_not_found` ; licence révoquée (postes
révoqués avec elle, `webhook.mjs`) → `already_deactivated` ; c'est le `/api/activate` suivant qui
les renvoie. Relevé au passage : `/api/deactivate` peut renvoyer `400 unknown_key_id` (oublié
dans la spec) : ajouté (§ 8.6, tableau de conduite : supprimer le jeton).
**Fait :** spec v0.16 ; modèle commun et messages régénérés.
**Commit prévu :** `docs(licences): codes d'erreur de /api/deactivate précisés (Lyrics & Vocab)`

### Licences L18 — Confirmations de la session Lyrics & Vocab (2026-12-04)

**Retour de la session Lyrics & Vocab :** langues annoncées « bientôt » : espagnol, allemand,
italien, portugais, japonais, coréen ; `ANDROID_ID` par canal de plateforme
(`MainActivity.kt`), `MachineGuid` par `win32_registry` ; `pointycastle` 4.0.0,
`ECDSASigner(SHA256Digest())` sans normalisation de `s` (accepte `(r, n − s)`), signature lue en
`r ‖ s` ; **12/12 vecteurs conformes** (version du message sans les 3 ajouts de L17), plus des
tests à eux (DER refusée, `(r, n − s)` acceptée, clé retirée, remplissage `=` refusé, empreinte
avec majuscules et accolades) ; test contre le serveur local à faire. Deux questions :
1. **Dates de la liste du 409** : `created_at`, `last_seen_at` sont des dates **ISO 8601 en UTC**
   (`toISOString`, ex. `2026-12-04T10:15:00.000Z`) ; `refresh_after` et `expires_at` sont des
   secondes Unix. Précisé (spec § 8.5, messages) et testé (`demo.test.mjs`).
2. **`activation_not_found` / `already_deactivated` après une libération depuis l'appareil** :
   conforme de supprimer le jeton (et la licence si l'utilisateur l'a demandé), comme pour
   `200`. Tableau de conduite ajouté (spec § 8.6, messages) : `deactivation_limit`,
   `rate_limited`, réseau, `5xx` → ne rien supprimer ; `invalid_token`, `wrong_environment` →
   supprimer le jeton ; garder la licence permet de réactiver.
**Fait :** spec v0.15 ; modèle commun et messages régénérés ; test des formats de date.
**Vérifié :** `npm test` 69/69.
**À transmettre à la session Lyrics & Vocab :** les réponses ci-dessus, la règle d'épinglage
(L17 : la démo publique n'épingle que `test-demo-2026-12`) et les 3 vecteurs ajoutés.
**Commit prévu :** `docs(licences): dates ISO 8601 de la liste des postes, conduite après libération (Lyrics & Vocab)`

### Licences L17 — Retours de la session Clean Slate sur l'intégration (2026-12-04)

**Retour de la session Clean Slate :** vérification en Rust avec Windows CNG (BCrypt), dans le
module natif fermé de Pro (dépôt privé) ; variante « Demo » (feature Cargo `demo`, configuration
MSBuild `Demo`) ; le dépôt public de Community ne contient ni clé, ni adresse, ni écran de
démonstration ; **9/9 vecteurs conformes** à 1796500000, empreinte de l'appareil de référence
identique. Trois demandes, toutes retenues :
1. **Clé locale hors de la démo publique** : la version démo téléchargeable n'épingle que
   `test-demo-2026-12` (`usage: "demo-en-ligne"`) ; la clé locale `test-2026-12` est réservée
   aux compilations de développement (sinon une licence d'un serveur local serait acceptée).
2. **Ordre de l'étape 6** (§ 4.3) rendu normatif pour la raison du refus (`v`, `typ`, `env`,
   `prd`, `seats`) : `environnement` quand `env` et `prd` sont faux ensemble ; vecteur ajouté.
3. **Vecteurs ajoutés** : charge `typ: "activation"` sous `LCL1` (`type`) ; signature DER de
   plus de 64 octets (`signature_taille`, 70-71 octets).
**Fait :** `_outils/vecteurs-demo.mjs` conserve désormais les cas publiés (mêmes valeurs) et
n'ajoute que les nouveaux (`added`), `--regenerer` pour tout refaire : 27 cas (Clean Slate 12,
Lyrics & Vocab 15). `cles-demo.json` : description avec la règle d'épinglage. Spec v0.14 (§ 4.3,
§ 14 quater) ; modèles et messages régénérés (`message-clean-slate.md`, `message-lyrics-vocab.md`).
Test : `demo-logiciels.test.mjs` (27 cas, règle d'épinglage).
**Vérifié :** `npm test` 69/69 ; les 9 + 12 cas déjà publiés sont inchangés (comparaison avant /
après).
**Commit prévu :** `feat(api): versions démo — clé locale réservée au développement, ordre des contrôles normatif, 6 vecteurs ajoutés`

### Licences L16 — Licences exigées par les versions « démonstration » des logiciels (2026-12-04)

**Décisions du porteur du projet :** une version « démonstration » de chaque logiciel, distincte
de la version officielle (inchangée, § 3.1, M6), publique, qui seule accepte les licences de
démonstration et ne débloque aucune fonction réelle (écrans « Édition Pro (démonstration)
activée » et « Pack toutes les langues activé », langues « bientôt ») ; clé `test-demo-…` générée
maintenant, clé publique dans `api/_data/cles-demo.json` ; Lyrics & Vocab : vérification dans
l'application (Android et Windows), 1 appareil ; Kratos : rien ; activation d'abord contre le
serveur local, adresse de l'API en réglage.
**Fait :**
- Clé **`test-demo-2026-12`** générée (`generer-cles.mjs --demo`) : privée et poivre dans
  `../legacy-corp-secrets/demo.env` (hors du projet, jamais affichés) ; publique dans
  `_data/cles-demo.json` avec la clé de test locale `test-2026-12` (`usage`) ; correspondance
  clé publique / clé privée vérifiée sans rien afficher. `cles-publiques.json` inchangé.
- `_outils/vecteurs-demo.mjs` → `_data/vecteurs-demo.json` : 21 cas (`cleanslate-pro` Windows ;
  `lyrics-vocab-pack` Android `ANDROID_ID` et Windows), paire « test-vecteurs » sans valeur.
- `_outils/licence-demo-locale.mjs` : un `.lic` du serveur local en une commande, écrit hors du
  projet.
- Messages AUTONOMES : `_integration/message-clean-slate.md` (C#/.NET 8 et Rust, CNG :
  `ECDsa.VerifyData` en P1363, `BCryptImportKeyPair` + `BCryptVerifySignature`) et
  `_integration/message-lyrics-vocab.md` (Flutter, `pointycastle`, `ANDROID_ID`, émulateur
  `10.0.2.2`), assemblés par `_outils/messages-integration.mjs` depuis des modèles et les
  données exactes (clés, vecteurs).
- Spec v0.13 : § 14 quater (cadre, clés, adresse en réglage, parcours, erreurs, durée de vie,
  vecteurs), § 14 ter et M6 mis à jour ; README ; point 21 de la liste « À intégrer ».
- Tests : `demo-logiciels.test.mjs` (2) : `cles-demo.json` sans partie privée ni clé hors test,
  absent du fichier officiel ; les 21 vecteurs rejoués avec le vérificateur de référence.
**Vérifié :**
- `npm test` 69/69 (dont le contrôle des paquets : rien de tout cela n'est déployé) ;
- **parcours réel contre le serveur local** (port 5193, arrêté ensuite), comme une version démo :
  `.lic` obtenu par l'outil → valide hors ligne avec `cles-demo.json` (env `test`), **refusé**
  par les clés d'une version officielle (`kid_inconnu`) → activation (Clean Slate 1/3, Pack 1/1)
  → jeton vérifié → renouvellement (même `aid`) → second appareil (Clean Slate accepté, Pack
  **409**) → libération.
**Point d'attention :** les sessions doivent recevoir les messages tels quels ; si la clé ou les
vecteurs changent, relancer `messages-integration.mjs` et renvoyer les messages.
**Commit prévu :** `feat(api): versions démonstration des logiciels — clé test-demo publiée pour elles, vecteurs, messages d'intégration`

### Licences L15 — Produits de la boutique de démonstration (2026-12-03)

**Décisions du porteur du projet :** boutique de DÉMONSTRATION uniquement, en euros ; Kratos
Entreprise **2 800 €** validés (3 000 USD au taux BCE du 2026-12-03, 1 EUR = 1,0827 USD, source :
flux officiel https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml ; 2 770,85 €
arrondis à la centaine), licence entreprise à vie, 1 serveur (1 installation), utilisateurs
illimités, « Maintenance payante, sur devis » ; Pack Lyrics & Vocab « toutes les langues » 10 €,
1 appareil, licence à vie, démonstration seulement ; **Kratos Particulier gratuit et sans
licence, hors catalogue** (la commande à 0 € proposée n'est donc pas implémentée) ; Clean Slate
Pro inchangé ; services sur devis, hors catalogue.
**Fait :**
- `_data/catalogue.json` : `kratos-entreprise` et `lyrics-vocab-pack`, `demo_only: true`, note
  « indicatif », `licence_days: null`, `seat_label` (« installation », « appareil »),
  `maintenance`, `description`, `source` du montant.
- `_lib/catalogue.mjs` : un produit `demo_only` est refusé en vente réelle (`not_for_sale`), quel
  que soit son prix ; libellé des lignes selon `seat_label` (« — 1 installation »).
- Tests (`demo.test.mjs`, +2) : catalogue (montants, notes, licence à vie, pas de Kratos
  Particulier) ; refus en production même sans note ; **panier de trois produits** sur la démo
  publique : total 2 835,00 €, trois licences `test-demo-…` (une par ligne, bon produit, bons
  postes), activation de Kratos Entreprise pour ce produit seulement, seconde installation
  refusée (409).
- Spec v0.12 (§ 6.1, source du taux) ; liste « À intégrer » : point 11 (fiches de la boutique de
  démonstration, panier de plusieurs produits) ; placeholders.
**Vérifié :** `npm test` 67/67.
**Commit prévu :** `feat(api): produits de la boutique de démonstration (Kratos Entreprise, Pack Lyrics & Vocab)`

### Licences L14 — X-Robots-Tag par l'API, paquets sans fichier de développement (2026-12-03)

**Retours de la session Site (déploiement de la démo sur Cloudflare Pages), transmis par le
porteur du projet :** (1) le `_headers` de Pages ne s'applique pas aux réponses des fonctions ;
(2) la fonction `/api` assemblée embarquait la base locale de test (environ 1 Mo). Précision :
les prix « indicatif » doivent être refusés **seulement en vente réelle** ; l'achat de
démonstration reste ouvert sur le site public.
**Constat (reproduit dans un dossier temporaire avec `wrangler pages functions build`) :** paquet
de 1 048 Ko, dont PGlite (`import('@electric-sql/pglite')` de `_lib/db.mjs`, suivi par esbuild).
**Fait :**
- `worker.mjs` : `X-Robots-Tag: noindex, nofollow` sur **toutes** les réponses `/api` en mode
  démonstration (succès, erreurs, 404, 503 de configuration refusée), autres en-têtes conservés.
- `_lib/db.mjs` : nom du module PGlite passé par une variable (non suivi par l'assembleur) ; rien
  ne change sous Node.js.
- `_outils/verifier-paquet.mjs` (`npm run verifier-paquet`) : assemble la fonction `/api` (comme
  `hosting/cloudflare-demo/functions/api/[[path]].js`) et le Worker de purge (`wrangler deploy
  --dry-run`), lit la liste des fichiers embarqués (`--metafile`), échoue sur tout fichier
  interdit (PGlite, `_dev/`, `_outils/`, `_tests/`, vecteurs, README, configuration) ou hors liste
  blanche, ou au-delà de 400 Ko ; `--essai-interdit` pour l'auto-contrôle. Rien n'est écrit dans le
  projet (dossier temporaire du système ; cache `.wrangler/`, ignoré).
- **Prix « indicatif » : comportement actuel confirmé** (refus si `LICENCE_ENV=production`
  seulement ; `DEMO_PUBLIC` impose `test`) ; test ajouté : achat de démonstration accepté sur le
  site public pour 1, 3 et 5 postes, montants du catalogue.
- Tests : `demo.test.mjs` (+2 : `X-Robots-Tag` sur 7 cas, prix indicatifs en démo publique) ;
  `paquet.test.mjs` (2 : paquets conformes ; intrusion détectée). Spec v0.11 (§ 6.2, § 14 ter) ;
  README ; point 20 de la liste « À intégrer » (en-tête posé par l'API ; `publier.py` doit lancer
  le contrôle des paquets et s'arrêter en cas d'échec).
**Vérifié :** `npm test` 65/65 ; paquets conformes : fonction `/api` 318 Ko (30 fichiers de `api/`),
Worker de purge 231 Ko (6 fichiers) ; auto-contrôle : PGlite, vecteurs et taille signalés.
**Commit prévu :** `fix(api): X-Robots-Tag sur toutes les réponses en démonstration ; PGlite exclu des paquets, contrôle avant déploiement`

### Licences L13 — Worker séparé de purge planifiée (P14) (2026-12-03)

**Décision du porteur du projet :** P14, option (b) : un petit Worker séparé, déclenché chaque
jour, ne faisant que la purge à 30 jours ; aucune route HTTP publique ; même logique que
`purger.mjs --demo` ; refus sur une base non marquée « demonstration » ; un seul secret ; trace
lisible par exécution ; purge à la première visite de l'heure gardée en secours. Aucun
déploiement.
**Documentation lue (developers.cloudflare.com, 2026-12-03) :** Cron Triggers (`"triggers":
{"crons": […]}`, heure UTC, essai local par `/cdn-cgi/local/scheduled`, pas de déclenchement
automatique en local) ; gestionnaire `scheduled(controller, env, ctx)` (un échec confié à
`ctx.waitUntil` est inscrit dans « Cron Events », 100 dernières exécutions) ; `workers_dev:
false` (ne désactive pas les adresses de version : d'où le 404 sur toute requête) ; Workers Logs
(`"observability": {"enabled": true}`, onglet Observability ; conservation sur l'offre
gratuite : 3 jours dans la grille tarifaire, 7 jours dans le tableau des limites de la même
page, contradiction notée) ; 5 déclencheurs planifiés par compte (offre gratuite, lu le
2026-12-02).
**Fait :**
- `api/worker-purge.mjs` : `fetch` → 404 ; `scheduled` → `runScheduledPurge` → une ligne JSON
  (`evenement`, `cron`, `heure`, `resultat`, `lignes_effacees`, `total`, `duree_ms`, ou
  `erreur` masquée) ; erreur relancée et confiée à `ctx.waitUntil` (échec visible).
- `api/wrangler-purge.jsonc` : Worker `legacy-corp-demo-purge`, `0 3 * * *`,
  `workers_dev: false`, `observability` ; aucun secret dedans.
- `_lib/purge.mjs` : `readDeploymentMark` et `purgeDemoChecked` (contrôle de la marque + purge),
  **seule porte d'entrée** de `purger.mjs --demo` et du Worker ; `contexte.mjs` lit la marque
  par la même fonction (aucune règle dupliquée).
- Tests `_tests/worker-purge.test.mjs` (5) : 404 sur toute requête ; refus sur base non marquée
  (rien d'effacé, erreur lisible) ; purge à 30 jours par `scheduled` (commande de 29 jours
  conservée, `waitUntil` appelé, trace JSON sans e-mail) ; idempotence ; portabilité Workers.
- Spec v0.10 (§ 11, § 14 ter : Worker de purge, secret) ; README (« Purge planifiée » :
  déploiement en 2 commandes, vérification : Trigger Events, Observability, `wrangler tail`,
  essai local).
**Vérifié :**
- `npm test` : 61/61 ;
- **dans le moteur Cloudflare local** (`wrangler dev --config wrangler-purge.jsonc`, base
  Neon de développement **non marquée**) : `GET /` → 404 ; déclenchement planifié → refus, ligne
  `{"evenement":"purge-demo",…,"resultat":"erreur","erreur":"base non marquée « demonstration » :
  purge refusée"}`, exécution en échec ; rien effacé ; serveur arrêté ensuite.
**Coût :** un réveil de la base Neon par jour (environ 5 min) : 2 à 3 CU-heures par mois au plus.
**Commit prévu :** `feat(api): Worker de purge planifiée de la démonstration en ligne (P14)`

### Licences L12 — Démonstration en ligne verrouillée (Cloudflare, DEMO_PUBLIC) (2026-12-03)

**Décisions du porteur du projet (2026-12-02) :** la version démo est publiée sur Cloudflare, non
indexée, avec l'API en mode démonstration (remplace, pour la seule démo, « achat en local
seulement ») ; 8 demandes de la session Site ; réponses : adresse e-mail **demandée** (effacée à
30 jours, jamais utilisée pour un envoi) ; `/api/activate` et `/api/deactivate` **gardés** en
ligne (clé `test-demo-…` seulement, limites, purge à 30 jours) ; limites 30 commandes / jour /
IP et 1 000 / jour au total `[PROVISOIRE]` ; feu vert pour le reste. Rien n'est déployé.
**Fait :**
1. **Prix** : note « indicatif » à la place de `[PROVISOIRE]` (montants inchangés) ; un prix
   « indicatif » reste **refusé en vraie production** (`isIndicative`, `catalogue.mjs`).
2. **Verrou `DEMO_PUBLIC=1`** (`config.mjs`) : test + simulateur + e-mail `aucun` + https + kid
   `test-demo-…` + aucune variable `STRIPE_*` (ni `SIMULATEUR_VERIFICATION`, `EMAIL_CONSOLE_DIR`,
   `LOCAL_QA_LIMITS`) ; sinon 503 partout. Double verrou dans `paiement/index.mjs` et `stripe.mjs`.
3. **Clé `test-demo-…`** (`contexte.mjs`, `generer-cles.mjs --demo` → `demo.env`, clé publique
   jamais publiée) : la démo n'accepte que ses licences ; les autres modes refusent `test-demo-…`.
4. **Conservation 30 jours** (`_lib/purge.mjs`) : commandes (avec l'e-mail), licences, postes,
   notifications ; purge au fil des requêtes (une fois par heure, verrou en base) et
   `purger.mjs --demo`. Historique de restauration Neon (offre gratuite) : 6 heures.
5. **Limites** (`limites.mjs`) : `DEMO_LIMITS` (30 / jour / IP, 1 000 / jour au total, message
   dédié) ; **base dédiée et marquée** (table `deployment`, `migrer.mjs --demo` refuse une base
   qui contient déjà des commandes ; la démo exige la marque, la production la refuse).
6. **E-mails** : `aucun` imposé.
7. **`mode`** dans **toutes** les réponses (succès et erreurs, `http.mjs`, `worker.mjs`,
   `webhook.mjs`, `activate.mjs`, `deactivate.mjs`) ; `/api/checkout` en démo vérifie l'adresse
   de paiement (`SITE_URL/boutique/paiement-demo/?`, sinon 502).
8. **Recette locale** : `LOCAL_QA_LIMITS=1` (posé par `npm run site` ; refusé hors mode test,
   en démo ou hors machine locale) → 1 000 / h ; `npm run compteurs-zero`.
- **Lanceur** : refus clair si le port est pris ; arrêt de tout l'arbre (taskkill /T) à Ctrl+C ;
  `npm run site-arret [-- --port N]` pour les serveurs restés en mémoire (cible seulement les
  processus Wrangler de `api/`).
- `verifier-site-local.mjs` : activation / libération, `mode` dans les erreurs, option `--demo`
  (licence `test-demo-…` refusée par les clés épinglées de Pro).
- Spec v0.9 : § 6.2, § 7.4, § 8.1, § 8.7, § 11, § 14, **§ 14 ter** (verrou, clé, base, quotas,
  **secrets à saisir sur Cloudflare**), M6. README ; liste « À intégrer » : 9 bis, contrat
  commun (mode, recette, arrêt), 16, **20** ; placeholders ; P9 (f, g, h), P13, P14.
**Quotas vérifiés (documentation lue le 2026-12-02)** : Cloudflare — 100 000 requêtes de
fonctions / jour (environ 6 000 pour 1 000 commandes), 10 ms CPU, pages statiques illimitées :
**OK**. Neon — stockage 1 Go (≈ 60 Mo) et transfert 5 Go / mois : **OK** ; **calcul 100
CU-heures / mois (400 h à 0,25 CU) : non garanti** par le plafond de commandes (P13).
**Vérifié :**
- `npm test` : 56/56 (10 nouveaux tests dans `demo.test.mjs`) ;
- `npm run site` sur le port 5193, en vraie console : `verifier-site` 25/25 ; 25 commandes de
  suite depuis la même adresse IP : toutes en 200 ;
- refus du port 5191 occupé : OK ; `site-arret --port 5193` : seul cet arbre arrêté ;
- `/security-review` : aucune vulnérabilité retenue (11 pistes examinées et écartées).
**Constat :** quatre anciens serveurs `npm run site` (lancés avant ce correctif) écoutent encore,
dont deux sur le port 5191 : à arrêter par `npm run site-arret`.
**Commit prévu :** `feat(api): démonstration en ligne verrouillée (DEMO_PUBLIC), prix indicatifs, purge à 30 jours, recette locale`

### Licences L11 — Montant dans /api/order ; lanceur en terminal interactif (2026-12-02)

**Décision du porteur du projet :** la page de paiement simulé obtient le montant par
`/api/order` (elle a `commande` et `secret` dans son adresse), et non par `sessionStorage` ni
par l'adresse : montant venant du serveur, rechargement sans perte, aucun stockage navigateur.
**Fait :**
- `api/order.mjs` : `amount` (centimes, `orders.amount_total`) et `currency` pour **tous** les
  statuts (`202 pending`, `paid`, `failed`, `expired`, `refunded`, `disputed`) ; absents des
  erreurs (404, 410, 429).
- Spec § 8.4 (et renvoi au § 8.2) ; contrat : point 9 ter réécrit (consigne `sessionStorage`
  retirée : appel de `/api/order` au chargement), point 12 précisé.
- Tests : nouveau test `pending` / `paid` / `failed` + secret faux sans montant
  (`parcours.test.mjs`) ; trois contrôles de plus dans `verifier-site-local.mjs`.
- **Lanceur** (signalé par le porteur du projet : `npm run site` s'arrêtait juste après
  « Ready » dans un vrai terminal) : la session interactive de Wrangler est désactivée
  (`--show-interactive-dev-session=false`) et le clavier ne lui est plus transmis ; le code de
  sortie est affiché si le serveur s'arrête. Vérifié dans une vraie fenêtre de console : le
  serveur reste en écoute.
- Constat : sous Windows, Wrangler désactive la surveillance de `dist/` (EPERM) : **relancer
  après chaque build** (README et contrat mis à jour).
- `npm audit` : 0 vulnérabilité dans les dépendances déployées (`--omit=dev`). Les 3 « high »
  viennent de `ws`, utilisé par `miniflare` via `wrangler`, un outil local de développement.
  Pas de `npm audit fix --force`, qui changerait de version majeure.
**Vérifié :**
- `npm test` : 46/46.
- `npm run verifier-site` sur le `dist/` actuel, serveur lancé dans une vraie console : 22/22.
  Le montant est de 2500 eur en `pending` et en `paid`, de 1000 en `failed`.
**Commit prévu :** `feat(api): montant et devise dans /api/order pour tous les statuts ; lanceur local en terminal interactif`

### Licences L10 — Montant et devise dans la réponse de /api/checkout (2026-12-02)

**Demande (session Site, transmise par le porteur du projet) :** afficher le montant sur la page
de paiement simulé.
**Fait :** `api/checkout.mjs` renvoie `amount` (total en centimes, calculé par le serveur
depuis le catalogue, identique au montant enregistré et transmis au prestataire) et `currency`
(`eur`). Spec § 8.2 complétée ; contrat mis à jour (point 12 : réponse ; point 9 ter : la page
de paiement simulé reçoit le montant du panier, l'URL ne le porte pas, et n'affiche rien
plutôt qu'un montant deviné). Tests : nouveau test dans `parcours.test.mjs` (panier de deux
lignes, montant et devise envoyés par le client ignorés), assertions dans `worker.test.mjs` et
`verifier-site-local.mjs`.
**Vérifié :** `npm test` 45/45 ; `npm run verifier-site` sur le `dist/` actuel : 21/21
(« 2500 eur » pour 3 postes).
**Commit prévu :** `feat(api): montant total et devise dans la réponse de /api/checkout`

### Licences L9 — Phase panier et paiement : site + API sur la même origine en local (2026-12-02)

**Décisions du porteur du projet :** le parcours d'achat fonctionne en local seulement jusqu'à
la mise en ligne finale (pas d'API sur la prévisualisation Vercel) ; paiement de démonstration
par le simulateur ; la session Site construit les pages d'après le contrat (points 9 ter à 13) ;
la session Licences ne touche pas aux pages.
**Fait :**
- `api/_dev/wrangler-local.mjs` : option `--site` (`npm run site`, port 5191) : `dist/` servi
  par la liaison `ASSETS` de `wrangler.jsonc` (déjà en place) et `/api/*` par `worker.mjs`, sur
  la même origine, dans le moteur Cloudflare local (workerd). Forcés : `LICENCE_ENV=test`,
  `PAYMENT_PROVIDER=simulateur`, `EMAIL_PROVIDER=aucun`, `SITE_URL=http://127.0.0.1:<port>` ;
  clés Stripe non transmises. Refus clairs si `dist/index.html`, `node_modules` ou `api.env`
  manquent. Wrangler lancé directement par Node (ni `npx` ni shell) : l'environnement transmis
  au Worker reste minimal (plus de variables npm, plus d'avertissement `DEP0190`).
- `api/_outils/verifier-site-local.mjs` (`npm run verifier-site`) : 20 contrôles sur le
  serveur lancé.
- `api/package.json` : scripts `site` et `verifier-site`. `api/README.md` et liste
  « À intégrer » (contrat commun) : commande documentée.
**Vérifié sur le `dist/` actuel (sans le reconstruire) :** 20 contrôles sur 20 OK.
- Pages : accueil et boutique servies depuis `dist/`.
- Catalogue : les trois prix (10, 25, 40 €) sont affichés sur la boutique, avec 7 étiquettes
  « Provisoire ».
- Routes `/api` : 404 JSON pour une route inconnue, 405 pour un GET.
- `/api/checkout` : 400 `invalid_option` (postes non proposés), 400 `not_for_sale`, puis 200
  « demonstration ». L'URL renvoyée est `/boutique/paiement-demo/` sur la même origine.
- Parcours simulé complet :
  - avant le paiement : 202 `pending` ;
  - autre origine : 403 ;
  - paiement réussi : `paid`, une licence de 3 postes, vérifiée hors ligne (kid
    `test-2026-12`), `email_sent: false` ;
  - secret faux : 404 ;
  - double clic : pas de licence en plus ;
  - échec simulé : `failed`, sans licence.
- Aucun cookie posé.
- `npm test` : 44 sur 44.
- La page `/boutique/paiement-demo/` renvoie 404 : elle n'est pas encore construite par la
  session Site.
**Commit prévu :** `feat(api): site et API sur la même origine en local (npm run site)`

### Licences L8 — Hébergement de l'API par des fonctions Cloudflare Pages (2026-12-01)

**Décisions du porteur du projet :** API servie par des fonctions Cloudflare Pages, dans le même
projet et sur la même adresse que le site (pas de Worker séparé, pas de CORS, pas de domaine
pour l'instant) ; couche `functions/` à créer au déploiement avec la session Site ; points
juridiques notés (P12) ; vérification de `CF-Connecting-IP` gardée pour le déploiement ;
exclusion des `.dev.vars*` des sauvegardes confiée à la session Site ; serveur du port 5190
arrêté ; **aucun code supplémentaire avant la phase panier et paiement**.
**Documentation lue (developers.cloudflare.com, 2026-12-01) :** routage par fichiers
(`functions/api/[[path]].js` capte `/api/...` à toute profondeur ; `onRequest(context)`,
`context.request`, `context.env`) ; `_routes.json` (`include`/`exclude`, version 1 ; généré
automatiquement si `functions/` est détecté) ; requêtes statiques gratuites et illimitées
« quand elles n'invoquent pas de fonction » ; requêtes aux fonctions facturées comme des
Workers et décomptées du même quota gratuit (100 000 par jour) ; secrets par
`wrangler pages secret put` ou tableau de bord, avant le déploiement ; `wrangler pages dev`
accepte `--env-file` ; mode avancé `_worker.js` possible mais non nécessaire ; la documentation
recommande les Workers pour les nouveaux projets, sans déprécier Pages. Non précisé : la limite
CPU sur les pages Pages (elle relève des Workers : 10 ms) et l'intégration des paquets npm aux
fonctions (exemple avec un paquet npm dans la documentation, sans règle écrite).
**Fait :** spec § 14 bis réécrite (v0.8) : plan de déploiement par fonctions Pages, couche
d'adaptation d'une ligne, `_routes.json`, secrets, vérifications au déploiement ; P11 fermé ;
P9 précisé ; P12 (juriste) ajouté ; points 8 et 13 bis de la liste « À intégrer » mis à jour.
Aucun code modifié.
**Commit prévu :** `docs(licences): API par fonctions Cloudflare Pages (même projet, même adresse)`

### Licences L7 — /security-review après le portage Cloudflare (2026-12-01)

**Périmètre :** tout `api/` (`git diff origin/HEAD...`, base locale), code du Worker, routes,
`_lib/`, `wrangler.jsonc`, données publiques, pages `_dev`.
**Résultat : aucune faille de gravité haute ou moyenne.**
**Points demandés par le porteur du projet :**
1. *WebCrypto (P1363) et vecteurs* : signature de exactement 64 octets exigée (DER et
   signature tronquée refusés), base64url strict et canonique, charge ≤ 2 Kio en UTF-8 strict,
   préfixe et kid couverts par la signature, trousseau filtré par environnement, kid `test-`
   imposé en test et interdit en production. Les 12 vecteurs du § 15 donnent les mêmes
   décisions côté serveur que le vérificateur de référence (la date d'expiration est contrôlée
   en base par `/api/activate`, le contrôle d'appareil est fait par le logiciel ; malléabilité
   acceptée des deux côtés, sans conséquence).
2. *Simulateur une fois déployé* : refusé (503) dès que `LICENCE_ENV` n'est pas `test`, à chaque
   point d'entrée (création, notification, relecture, route `/api/simulateur`) ; 404 si
   `PAYMENT_PROVIDER=stripe` ; avec Stripe, l'en-tête du simulateur n'est jamais lu. En test +
   simulateur (démonstration voulue), les notifications restent infalsifiables sans
   `SERVER_PEPPER`, et les licences produites sont des licences de test (`env: test`, kid
   `test-…`) rejetées par le logiciel publié. **Garantie confirmée : aucun chemin ne produit de
   licence de production par le simulateur.** Rappel : en démonstration, qui a l'URL de la page
   simulée peut « payer » sa commande, ce qui est le but de la démonstration.
3. *IP réelle* : `CF-Connecting-IP` lu en premier ; `X-Real-IP` et `X-Forwarded-For` ne servent
   que de repli pour le serveur local (qui les pose lui-même). L'IP ne sert qu'à une clé de
   compteur HMAC (jamais stockée ni journalisée en clair), jamais à une autorisation. La revue
   estime que Cloudflare écrase `CF-Connecting-IP` ; la documentation lue (L4) ne l'affirme
   pas : **à confirmer au déploiement** (envoyer un `CF-Connecting-IP` forgé et vérifier).
**Autres points vérifiés sans constat :** authenticité et idempotence des notifications,
secret de commande, limite de postes, autorisation des libérations, révocation et
rétablissement, prix côté serveur, échappement des e-mails, masquage des journaux, pages
`_dev` (aucune insertion HTML), routage par liste blanche, configuration.
**Incident corrigé pendant la phase :** le dossier de travail de Wrangler (`api/.wrangler/`,
code groupé, aucun secret : vérifié sur les valeurs du fichier de secrets) était entré dans un
commit local ; retiré (commit local corrigé, jamais poussé), `.wrangler/` ajouté au
`.gitignore`.
**Commit prévu :** `docs(licences): revue de sécurité après portage Cloudflare`

### Licences L6 — Wrangler local, moteur Workers, CPU, offre gratuite Cloudflare (2026-12-01)

**Wrangler et secrets hors du projet.** La documentation officielle ne donne pas d'option de
fichier d'environnement pour `wrangler dev` (`--env-file` n'apparaît que pour d'autres
commandes) ; `.dev.vars` et `.env` sont lus « dans le même dossier que la configuration ». Elle
documente en revanche `CLOUDFLARE_INCLUDE_PROCESS_ENV=true`, qui transmet au Worker local les
variables du processus. Mise en œuvre : `api/_dev/wrangler-local.mjs` lit
`../legacy-corp-secrets/api.env` en mémoire et lance `wrangler dev` avec un environnement minimal
(variables système utiles + variables de l'API), refuse de démarrer si un `.dev.vars` ou un
`.env` existe dans `api/`. Wrangler 4.170.0 installé en dépendance de développement
(`npm i -D wrangler@latest`). `.gitignore` : `.dev.vars*` ajouté (vérifié par
`git check-ignore`). **Sauvegardes : `scripts/sauvegarde.py` n'exclut ni `.dev.vars*` ni `.env*`**
(il exclut `build/`, `dist/`, `qa/captures/`, `node_modules/`, `.git/`, `__pycache__/`) : non
modifié, à faire par la session Site (point 6) ; sans conséquence tant qu'aucun fichier de
secrets n'est dans le projet (le lanceur l'interdit).
**Vrai moteur Workers (`workerd`), base Neon :** le Worker démarre ; imports JSON acceptés par le
bundler de Wrangler ; test de concurrence **conforme** (10 notifications → 1 licence ;
10 activations sur 3 postes → 3 ; libérations ≤ 3) ; création d'une vraie session Stripe depuis
`workerd` (bac à sable) ; les variables du fichier de secrets priment sur les `vars` de
`wrangler.jsonc` (option `--simulateur` du lanceur pour forcer le simulateur).
**CPU par requête.** Essai 1, profileur de l'inspecteur de `wrangler dev` : inexploitable (le
proxy d'inspection ignore la fréquence d'échantillonnage, environ un échantillon toutes les
25 ms). Essai 2, `process.cpuUsage` par requête sous Node : inexploitable (granularité Windows
d'environ 15,6 ms). Méthode retenue (`api/_outils/mesure-cpu.mjs`) : moyenne sur 30 requêtes par
route, point d'entrée `worker.mjs`, base Neon, moins le coût CPU côté Node des allers-retours
HTTPS vers Neon (mesuré : 2,6 ms par appel), que Cloudflare ne compte pas.

| Route | CPU total Node (ms) | Appels base | Calcul propre estimé (ms) |
|---|---|---|---|
| `/api/checkout` | 5,7 | 3 | ≈ 0 |
| `/api/simulateur` (+ webhook interne) | 21,9 | 6 | **6,3** |
| `/api/order` | 4,7 | 4 | ≈ 0 |
| `/api/activate` (nouveau poste) | 16,7 | 6 | 1,1 |
| `/api/activate` (renouvellement) | 9,9 | 6 | ≈ 0 |
| `/api/deactivate` | 9,9 | 4 | ≈ 0 |
| `/api/webhook` (signature fausse, sans base) | 0,5 | 0 | 0,5 |

Signature ECDSA seule (WebCrypto) : environ 0,07 ms. **Conclusion : sous la limite de 10 ms,
avec une marge réduite pour `/api/simulateur`** (démonstration seulement). Estimation bruitée
(un passage précédent donnait 12,5 ms de total pour `/api/checkout`), sur un poste plus lent ou
plus rapide que Cloudflare : à confirmer après déploiement (mesure CPU du tableau de bord
Cloudflare). Cloudflare indique une « flexibilité » pour des dépassements occasionnels, non
chiffrée.
**Offre gratuite Cloudflare (documentation et conditions lues le 2026-12-01) :**
- Usage commercial : **non mentionné** (ni autorisé ni interdit) sur la page tarifs Workers, la
  page des limites, la page des offres, les conditions propres à la plateforme développeur et
  le contrat d'abonnement. Les conditions de la plateforme disent qu'elle « peut être utilisée
  pour héberger du contenu ».
- **Point d'attention, contrat d'abonnement § 2.2.1 (h) :** interdiction de « traiter ou
  collecter des informations de carte bancaire » sur une propriété web bénéficiant de services
  gratuits. Notre site ne collecte aucune donnée de carte (paiement sur la page hébergée du
  prestataire, ou simulateur sans champ de carte) : à faire confirmer par un juriste avant la
  mise en production.
- Limites : 10 ms de CPU par requête (l'attente réseau ne compte pas), 50 sous-requêtes par
  requête, 100 000 requêtes par jour ; ressources statiques gratuites et illimitées.
**Commit prévu :** `chore(api): Wrangler local sans secrets dans le projet ; mesure CPU`

### Licences L5 — Test de bout en bout Stripe (bac à sable) depuis le Maroc (2026-12-01)

**Fait par le porteur du projet :** installation de la CLI Stripe (`winget`), `stripe sandbox
create` (bac à sable anonyme, clé `rkcs_test_…`), `stripe listen` vers
`http://127.0.0.1:5190/api/webhook`, réglages dans `../legacy-corp-secrets/api.env`.
**Résultats (base Neon et journaux du serveur) :**
- Carte `4242 4242 4242 4242`, 3 postes, 25,00 € : commande `paid`, **1 licence active**,
  paiement Stripe relié (`provider_payment_ref`), notification enregistrée, e-mail de
  démonstration écrit (objet `[DÉMONSTRATION] Votre licence Clean Slate Pro`), page de succès
  affichant la licence. **Signature vérifiée sur une vraie notification Stripe** : la chaîne
  signée `horodatage.corps` est confirmée (point que la documentation lue ne précisait pas).
- Carte `4000 0000 0000 0002` (50,00 €, deux lignes de 3 postes) : refusée sur la page Stripe ;
  commande restée `pending`, **aucune licence** ; elle passera `expired` à l'expiration de la
  session.
- Aucune erreur dans les journaux du serveur.
**Conclusion :** le bac à sable Stripe est utilisable depuis le Maroc pour les essais locaux
(expiration au bout de 7 jours). La démonstration en ligne du cours reste prévue avec le
simulateur (sans expiration, sans dépendance).
**Remarque du porteur du projet :** l'aspect visuel des pages de démonstration laisse à désirer
(pages techniques de `api/_dev/`, volontairement sobres, jamais déployées).
**Commit prévu :** `test(api): paiement de bout en bout Stripe (bac à sable) validé`

### Licences L4 — Révocation, rétablissement, Neon, Stripe au Maroc, portage Cloudflare (2026-12-01)

**Décisions du porteur du projet :** e-mail au client à toute révocation (ton neutre, marche à
suivre) ; litige gagné : rétablissement **à la main** ; dépôt Git local conservé, aucun distant
ni push avant la fin ; démonstration : essayer `stripe sandbox create`, sinon simulateur en ligne
(« Mode démonstration : aucun paiement réel ») ; YouCan Pay : pas pour la démonstration,
candidat pour la production (P8) ; prestataire de production à décider avec les associés ;
**hébergement final sur Cloudflare** (offre gratuite) ; code testable à chaque étape.
**Étape 1 (commit `39c8b82`) :** e-mail de révocation (§ 7.2 : remboursement total et
rétrofacturation ; aucun pour un remboursement partiel, un rejeu ou un litige après
remboursement ; aucune clé dans l'e-mail) ; `restoreDisputedOrder` et outil
`_outils/retablir-licence.mjs` (aperçu, puis `--confirmer`) ; procédure § 7.5 ; clés de bac à
sable Stripe `rkcs_test_` acceptées et masquées dans les journaux.
**Neon :** compte créé par le porteur du projet ; chaînes vérifiées sans afficher de secret
(pooled + directe, Francfort, `sslmode=require`) ; tables créées par la connexion directe ; test
de concurrence (`_outils/test-concurrence.mjs`) conforme 3 fois sur 3, puis à nouveau après le
portage : 10 notifications simultanées donnent 1 licence ; 10 activations sur 3 postes donnent
exactement 3 ; libérations simultanées : 3 au plus. (Au 3e essai, des 429 : limite de 30
activations par heure et par IP atteinte, comportement attendu.)
**Stripe au Maroc (documentation du 2026-12-01) :** le Maroc n'est pas dans la liste des pays ;
la documentation ne dit pas si un résident marocain peut créer un compte. `stripe sandbox create`
provisionne un bac à sable anonyme avec des clés de test, sans inscription (`--email` requis),
**qui expire après 7 jours** sauf `stripe sandbox claim` ; clés `rkcs_test_…` ; restriction par
pays non mentionnée ; `stripe listen` exige `--events` ou `--all-snapshot`. Installation : la
documentation renvoie au README GitHub (non lisible ici : accès refusé, non contourné) ; le
paquet `winget` `Stripe.StripeCli` (1.55.17) est disponible sur le poste.
**Cloudflare (documentation du 2026-12-01) :** pilote Neon documenté sur Workers (HTTP,
`sql.transaction`) ; WebCrypto ECDSA P-256 et HMAC pris en charge ; signature WebCrypto
**vérifiée P1363 (64 octets)** et vecteur n° 1 vérifié par WebCrypto seul ; Workers avec
ressources statiques recommandé ; secrets par `env` ; tunnel `cloudflared` sans compte pour les
notifications locales ; `CF-Connecting-IP` : confiance non affirmée par la documentation.
**Étape 2 (portage Cloudflare) :** code déployé en standards du web (WebCrypto, aucun `node:`,
aucun `Buffer`, `env` au lieu de `process.env`) ; point d'entrée `api/worker.mjs` (routes
explicites : la remarque « dossiers `api/_*` » de la revue disparaît) ; plus de détection par la
variable `VERCEL` (garde-fous fondés sur `LICENCE_ENV`) ; simulateur sans état, utilisable en
ligne en mode test, route `POST /api/simulateur`, page `/boutique/paiement-demo/` ; adaptateur
e-mail `aucun` ; schéma en module JS ; `wrangler.jsonc` préparé ; outil des vecteurs
respectueux des fins de ligne CRLF.
**Vérifications :** `npm test` : **43 tests, 43 réussis** (nouveaux : révocation et
rétablissement, routage, démonstration en ligne par `/api/simulateur`, garde-fous du
simulateur, portabilité Workers). Un premier lancement complet a échoué sur 4 fichiers
(environ 5 s chacun) puis 4 lancements suivants ont tous réussi : échec ponctuel non reproduit
(probable lenteur de démarrage de PGlite en parallèle). Parcours navigateur sur
`/boutique/paiement-demo/` : correct, console sans erreur.
**Non vérifié :** exécution dans le vrai moteur Workers (`wrangler dev`, non installé) ; prise en
charge des imports JSON (`with { type: 'json' }`) par le bundler de Wrangler.
**Commit prévu :** `feat(api): portage Cloudflare Workers (WebCrypto, env), simulateur en ligne`

### Licences L3 — Prix provisoires, litiges, Git local et /security-review (2026-12-01)

**Décisions du porteur du projet :** les trois prix de Clean Slate Pro sont `[PROVISOIRE]` ;
exception au CLAUDE.md : dépôt Git **local** (pas de distant, pas de push) pour la revue de
sécurité officielle ; rétrofacturation → licence révoquée ; remboursement partiel → licence
conservée ; remboursement total → inchangé. Page Vision + FAQ **validée**.
**Fait :**
- Catalogue : marqueur `[PROVISOIRE]` sur chacun des trois prix (`{"amount", "note"}`) ; le
  champ `provisional` disparaît ; `isProvisional()` refuse en production tout prix (ou édition)
  marqué. Spec § 6 à jour (v0.4).
- Litiges : l'adaptateur Stripe traduit `charge.dispute.created` / `.updated` au statut formel
  (`needs_response`, `under_review`, `appeal_*`) en `disputed` ; les demandes de renseignements
  (`warning_*`) et les litiges clos sont ignorés ; un litige sans `payment_intent` est journalisé
  « à traiter à la main ». Commande → `disputed`, licences et postes révoqués
  (`revoked_reason = dispute`). Contrainte de statut reposée à chaque migration. Spec § 7.
- Git : `git init` à la racine (branche `main`, aucun distant) ; `.gitignore` complété ;
  374 fichiers suivis (17,8 Mo), aucun secret. Deux commits locaux : base du site, puis `api/` ;
  référence **locale** `refs/remotes/origin/HEAD` sur la base, pour que `/security-review`
  porte sur tout `api/` (51 fichiers, 3 018 lignes). Identité de commit neutre
  (`local@legacy-corp.invalid`).
- Sauvegardes : `.git/` exclu (puis réécriture du script par la session Site, qui exclut aussi
  `node_modules/` à tous les niveaux ; vérifié : 0 fichier `.git`, `node_modules`, `dist`).
- Correction issue de la revue : l'adaptateur e-mail console refuse un `EMAIL_CONSOLE_DIR`
  situé dans le projet (les e-mails contiennent des licences).
**/security-review :** aucune faille HIGH ni MEDIUM. Points vérifiés : falsification et rejeu
des notifications, séparation test / production, signatures P-256 P1363, contrôle des postes,
`/api/order`, injections SQL, XSS (e-mail, pages de démonstration), en-têtes ; chemins de fuite de
`api.env` (dist/, zips, journaux, e-mails console) : aucun. Remarques mineures : la détection
« local » se fie à la variable `VERCEL` (durcissement possible avec `VERCEL_ENV`, à voir au
déploiement) ; à vérifier au déploiement que Vercel ne transforme pas `api/_*` en fonctions.
**Prévenir le client :** aucun e-mail n'est envoyé par notre système en cas de révocation
(remboursement total, rétrofacturation) ; le logiciel l'apprend au prochain renouvellement
(`licence_revoked`) ; Stripe envoie un e-mail de remboursement seulement si l'option « Email
customers for refunds » est activée et que le paiement est rattaché à un client Stripe avec
e-mail (docs.stripe.com/refunds) — ce n'est pas le cas des sessions créées ici. Point P6.
**Vérifications :** `npm test` : **34 tests, 34 réussis** (nouveaux : litiges ×4, litiges
Stripe, prix provisoires, e-mails hors projet).
**Fichiers :** `api/_data/catalogue.json`, `api/_lib/catalogue.mjs`, `api/_lib/paiement/stripe.mjs`,
`api/_lib/paiement/simulateur.mjs`, `api/_lib/email/index.mjs`, `api/_lib/schema.sql`,
`api/webhook.mjs`, `api/_dev/pages/boutique.js`, `api/_dev/pages/succes.js`, `api/_tests/*`,
`.gitignore`, `scripts/sauvegarde.py` (une ligne, remplacée ensuite par la session Site),
`docs/07-systeme-licences.md`, `docs/JOURNAL-licences.md`.
**Commit prévu :** `feat(api): prix provisoires par offre, révocation sur rétrofacturation`

### Hors périmètre, autorisé pour cette seule tâche — Fusion Vision + FAQ (2026-12-01)

**Demande du porteur du projet :** la FAQ rejoint la page Vision ; Vision garde son aspect, et
la FAQ apparaît en défilant vers le bas.
**Fait :**
- `engine/tools/build_all.py` : `manifesto_faq()`, une section FAQ facultative (clé `faq`) de la
  mise en page « manifeste », placée après « Pour aller plus loin » et avant le contact : titre
  au style du manifeste, sommaire collant (pastilles sur mobile), rubriques rendues par
  `doc_block` (questions dépliables, liens de ressources), données structurées FAQPage.
  `write_redirects()` : anciennes adresses déclarées dans `content/site.json → redirects`,
  page minimale (meta refresh + lien, noindex, sans script), hors sitemap.
- `engine/css/manifeste.css` : styles `.mf-faq*`.
- `content/vision.json` : clé `faq` (hero, date et 6 rubriques de l'ancienne FAQ, contenus
  inchangés) ; lien « Nos lectures » → `#pour-aller-plus-loin` (même page).
- `content/site.json` : entrée de menu « FAQ » → `vision/#faq` ; `"redirects": {"faq/": "vision/#faq"}`.
- Liens « Toutes les questions » de `accueil`, `clean-slate`, `cybersecurite`, `kratos`,
  `lyrics-vocab`, `sur-mesure` → `vision/#faq`.
- `content/faq.json` déplacé (pas supprimé) dans `content/archive/faq.json`, que le build ne lit
  pas.
**Vérifications :** build (développement) réussi : 10 pages, sans `faq` ; captures desktop
1440 × 900 et mobile 390 × 844 de Vision (haut, début de la FAQ, rubrique Kratos dépliée) ;
console sans erreur ; `/faq/` redirige vers `/vision/#faq` ; liens des pages produit corrects ;
FAQPage présent sur Vision. Captures hors projet (scratchpad), pas dans `qa/captures/`.
**À reprendre par la session Site :** consigner ce changement dans `docs/JOURNAL.md` ; mettre à
jour `docs/04-contenus.md` et `docs/02-cahier-technique.md` (tableau des pages : FAQ fusionnée
dans Vision) ; captures officielles dans `qa/captures/` ; éventuellement le titre et la
méta-description de Vision (inchangés, ils ne mentionnent pas la FAQ) ; sur Vercel, une
redirection serveur `/faq/` → `/vision/#faq` pourra remplacer la page de redirection.
**Validé par le porteur du projet le 2026-12-01.**
**Commit prévu :** `feat(vision): FAQ intégrée à la page Vision, /faq/ redirigée`

### Licences L2 — Indépendance du prestataire et revue de sécurité (2026-12-01)

**Neon :** la documentation Neon recommande la chaîne **« pooled »** (`-pooler`) pour les
applications serverless, et une connexion directe seulement pour ce qui exige une session
continue (migrations, verrous consultatifs **de session**, `SET`…). Le code n'utilise que
`pg_advisory_xact_lock` (verrou de transaction), ni `SET` ni `PREPARE` : **la chaîne pooled
convient**. Ajout de `DATABASE_URL_DIRECT`, facultative, pour l'outil de migration.
**Prestataire :** vérifié qu'aucun code hors de l'adaptateur ne dépend de Stripe. Implémenté
l'étape 3 du § 8.3, qui manquait : relecture du statut auprès du prestataire
(`requiresFetchAfterWebhook` / `fetchPayment`) pour les prestataires dont la notification ne
fait pas foi ; testée avec le simulateur (`SIMULATEUR_VERIFICATION=1`).
**Revue de sécurité :** `/security-review` refuse de tourner sans dépôt Git. Revue
**manuelle** de tout `api/` et de la spec (secrets, injection, authentification des
notifications, rejeu, concurrence, énumération, CSRF, journaux, serveur local).

| Gravité | Constat | Suite |
|---|---|---|
| Moyenne | Les journaux recopiaient `err.message` de bibliothèques tierces (pilote Neon, `fetch`) : une chaîne de connexion ou une clé pouvait s'y retrouver. | **Corrigé** : `api/_lib/journal.mjs` masque les valeurs des variables secrètes, `postgres://…`, `sk_`/`rk_`/`whsec_`, licences, jetons, e-mails, `Bearer`. Tous les journaux des fonctions y passent. Test ajouté. |
| Moyenne | L'étape 3 du § 8.3 (relecture du statut chez le prestataire) n'était pas implémentée : un futur prestataire dont la notification ne fait pas foi aurait été mal géré. | **Corrigé**, test ajouté. |
| Faible | Serveur local (port 5190) : une page web malveillante ouverte pendant le développement pouvait déclencher le simulateur par une requête `text/plain`, ou par rebinding DNS. | **Corrigé** : seuls les hôtes `127.0.0.1:5190` et `localhost:5190` sont acceptés (sinon 421) ; l'action du simulateur exige du JSON de même origine (sinon 403). Vérifié. |
| Faible | Limites par IP : elles se fient à `x-real-ip` / `x-forwarded-for`. La documentation Vercel indique qu'il **écrase `X-Forwarded-For` pour empêcher l'usurpation** et que `x-real-ip` est identique. | Conforme ; à **revérifier au déploiement** (requête avec un en-tête forgé). Les limites par licence ne dépendent pas de l'IP. |
| Faible | Le secret de commande est dans l'URL de succès : connu du prestataire et visible dans les journaux d'accès de l'hébergeur. | Accepté : lecture seule, 7 jours, effacé de l'historique du navigateur par la page. |
| Faible | Rétrofacturations et remboursements partiels ne révoquent pas la licence. | Décision du porteur du projet (P5). |
| Info | `api/_data/vecteurs.json` contient une clé privée **publiée exprès** (vecteurs de test). | Un test vérifie qu'elle n'est jamais dans le trousseau du serveur. |

**Fichier de secrets (`api.env`) — vérifié :**
- `dist/` : le build ne lit rien hors du projet ; `scripts/publier.py` retire déjà tout `.env*`
  de `dist/` et l'exclut dans `.vercelignore`. Le fichier est hors du projet : il ne peut pas y
  être copié.
- Sauvegardes zip : `scripts/sauvegarde.py` ne parcourt que le dossier du projet
  (`ROOT.rglob`) ; `../legacy-corp-secrets/` n'y est pas. L'outil `env.mjs` **refuse** un
  fichier de secrets placé dans le projet (test). Reste à faire par la session Site : exclure
  `api/node_modules/` et tout `.env*` (point 6), par prudence.
- Journaux : masqués (ci-dessus). Les outils n'affichent que le chemin du fichier, jamais son
  contenu ; le serveur local n'affiche que le schéma de `DATABASE_URL`.
- E-mails « console » : ils ne contiennent que le modèle (licences, produit, mention de
  démonstration) ; ils sont écrits dans `../legacy-corp-secrets/boite-mail/`, hors du projet.
  Un test vérifie qu'aucune valeur secrète n'apparaît dans les e-mails ni dans les réponses.
**Vérifications :** `npm test` : **27 tests, 27 réussis** (5 nouveaux : relecture du statut ×2,
masquage des journaux, fichier de secrets dans le projet refusé, aucune valeur secrète dans
les e-mails et les réponses). Parcours navigateur refait : correct, console sans erreur.
**Fichiers modifiés :** `api/webhook.mjs`, `api/checkout.mjs`, `api/_lib/http.mjs`,
`api/_lib/licences.mjs`, `api/_lib/paiement/simulateur.mjs`, `api/_dev/serveur.mjs`,
`api/_outils/migrer.mjs`, `docs/07-systeme-licences.md` (v0.3), `docs/JOURNAL-licences.md`.
**Fichiers créés :** `api/_lib/journal.mjs`, `api/_tests/verification.test.mjs`,
`api/_tests/securite.test.mjs`.
**Commit prévu :** `fix(api): journaux masqués, relecture du statut prestataire, serveur local protégé`

### Licences L1 — Implémentation locale (2026-12-01)

**Décisions du porteur du projet :** Clean Slate en open core (Community MIT sans licence,
Pro propriétaire par poste) ; ECDSA P-256 / SHA-256, signature P1363 ; licence gratuite et
vérification d'e-mail retirées de la v1 ; mode démonstration affiché ; EUR en test ; pas de
domaine (e-mail « console ») ; PGlite en développement ; Stripe pour le mode test ;
valeurs de grâce et de limites acceptées comme provisoires.
**Fait :**
- Spécification v0.2 (`docs/07-systeme-licences.md`), dont les vecteurs de test § 15
  (12 cas, clé publiée `test-vecteurs`).
- `api/` : 5 fonctions (`checkout`, `webhook`, `order`, `activate`, `deactivate`) au format
  Vercel `export default { fetch }` ; signature ECDSA P-256 par `node:crypto`
  (`dsaEncoding: 'ieee-p1363'`), sans dépendance ; base Neon (pilote HTTP) ou PGlite en
  local ; adaptateurs de paiement `stripe` (appels HTTPS directs, sans SDK) et `simulateur` ;
  e-mail `console`.
- Garde-fous : clé Stripe `sk_live_` et événements `livemode` refusés en démonstration ;
  simulateur, PGlite et e-mail console refusés hors du poste local ; `kid` `test-` obligatoire
  en test, interdit en production ; éditions `provisional` invendables en production.
- Outils : génération des clés (secrets écrits dans `../legacy-corp-secrets/api.env`, rien
  d'affiché), migration, purge, vecteurs, client de test jouant le rôle du module Pro,
  serveur local du port 5190 avec pages de démonstration.
- Dépendances : `@neondatabase/serverless` 1.2.2 (exécution), `@electric-sql/pglite` 0.6.1
  (développement seulement). `npm install` : 0 vulnérabilité signalée.
**Vérifications :**
- `npm test` : 22 tests, 22 réussis, dont : achat complet ; rejeu de notification (×2, puis
  10 simultanées) → une seule série de licences et un seul e-mail ; signature fausse,
  horodatage de plus de 5 min, en-tête absent → 400 ; montant différent → commande en
  échec ; prix du client ignorés ; produits non vendables ; dépassement de postes (409),
  renouvellement sans consommer de poste ; 10 activations simultanées sur 3 postes →
  exactement 3 ; limite de 3 libérations ; licences falsifiées (postes modifiés, signature
  tronquée, autre clé, `kid` inconnu, mauvais préfixe, mauvais environnement) ; jeton copié
  sur un autre appareil refusé ; remboursement → licence révoquée ; adaptateur Stripe
  (signature, événements, garde-fous) ; vecteurs.
- Parcours dans Chromium sans tête (serveur local, simulateur) : bandeau « Mode démonstration
  : aucun paiement réel » présent, licence affichée, URL nettoyée, console sans erreur.
  Captures hors projet (pas de `qa/` : hors territoire).
- Client de test : licence 3 postes activée sur 3 appareils simulés, 4ᵉ → 409 avec la liste
  des postes ; jeton refusé sur un autre appareil. E-mail « console » : objet préfixé
  `[DÉMONSTRATION]`.
**Correction :** les dates d'exemple de la spec (`1764547200`) correspondaient au
1ᵉʳ décembre 2025 ; remplacées par `1796083200` (2026-12-01) et vecteurs régénérés.
**Limite des tests locaux :** PGlite n'exécute qu'une requête à la fois ; le test de
concurrence des postes doit être refait sur Neon (verrou `pg_advisory_xact_lock`).
**Reste à faire :** comptes Stripe (test) et Neon par le porteur du projet ; test de bout en
bout Stripe avec `stripe listen` (dont la vérification de la chaîne signée des notifications
avec de vraies notifications), concurrence sur Neon ; security-review.
**Fichiers créés :** `api/` (tout), `api/_data/*.json`.
**Fichiers modifiés :** `docs/07-systeme-licences.md`, `docs/JOURNAL-licences.md`.
**Commit prévu :** `feat(api): paiement Stripe (démonstration) et licences par poste ECDSA P-256`

### Licences L0 — Conception (2026-12-01)

**Fait :** spécification `docs/07-systeme-licences.md` v0.1 ; comparaison des prestataires de
paiement, des bases et des services d'e-mail sur leur documentation actuelle ; plan
d'implémentation soumis au porteur du projet.
**Sources lues :** Stripe (stripe.com/global, docs test-mode, webhooks, Checkout Sessions,
fulfillment ; puis objet Session, types d'événements, objet Charge, cartes de test,
idempotence), FedaPay (docs.fedapay.com : transactions, jeton de paiement, webhooks, moyens
de paiement), Vercel (runtime Node.js, stockage, `vercel dev`, `vercel env`, régions,
limites), Neon (tarifs, pilote serverless, régions), Upstash (tarifs Redis), Resend (tarifs,
domaines, régions, envoi, adresses de test), Postmark (tarifs).
**Liens bloqués, non contournés, à ouvrir par le porteur du projet :**
- Paystack : `https://paystack.com/docs/payments/accept-payments/`, `…/webhooks/`,
  `…/verify-payments/`, `https://paystack.com/docs/api/` → HTTP 403.
- CinetPay : `https://docs.cinetpay.com/api/1.0-en/checkout/initialisation`, `…/notification`,
  `…/hmac` → nom de domaine introuvable (DNS). Seuls des extraits de résultats de recherche
  ont été vus.
- Brevo : `https://www.brevo.com/pricing/` → page vide.
- Flutterwave : `https://developer.flutterwave.com/docs` → 404.
**Fichiers modifiés :** `docs/07-systeme-licences.md`, `docs/JOURNAL-licences.md` (nouveaux).
**Commit prévu :** `docs(licences): spécification du paiement et des licences par poste`
