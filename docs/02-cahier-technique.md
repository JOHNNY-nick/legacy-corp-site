# Cahier technique — Site web Legacy Corporation

Version 1.0 — novembre 2026

## 1. Socle : le skill `premium-3d-glass`

Le skill fournit un moteur WebGL éprouvé (`template/`), que ce projet réutilise :

- **Rendu** : Three.js r160 local (`vendor/`), `MeshPhysicalMaterial` en transmission, IOR
  1.46, dispersion chromatique greffée par `onBeforeCompile`, environnement studio via
  `PMREMGenerator`. Fond en shader à 5 couleurs le long du scroll.
- **Scénario** : une page de 900vh, 4 chapitres + section contact. L'objet en verre est
  assemblé (0–12 %), se fragmente en 4 (12–40 %), se recompose (40–60 %), reste entier
  jusqu'au contact où une dalle de verre se cale derrière le formulaire.
- **Build** : `tools/build_site.py brief.json --out <dossier>` copie le moteur, injecte la
  forme, la marque, la palette et les textes (jetons `{{…}}` d'`index.html`).
- **Outils** : `tools/make_shape.py` (bibliothèque de 30 formes, validation, import,
  `--extract-icon`), `tools/preview.html` (aperçu d'une forme en verre), `serve.py`.
- **Références** : `references/engine.md` (réglages), `references/shapes.md` (règles
  géométriques pour une forme qui tient en verre). **À lire avant toute intervention.**

### Points d'attention du build d'origine

1. `build_site.py` **supprime le dossier de sortie** (`shutil.rmtree(out)`) avant d'écrire.
   On ne peut donc pas construire plusieurs pages dans le même dossier : chaque page est
   construite dans `build/<page>/`, puis assemblée dans `dist/`.
2. La marque du header est convertie en `currentColor` (monochrome). C'est voulu : le
   header est posé sur un fond animé, une marque en couleurs y serait illisible par
   moments.
3. Le header d'origine contient une navigation par **chapitres** (ancres `#slide-1` à
   `#slide-4`). Ce projet a besoin d'une navigation par **pages**.
4. Testé par l'auteur sur Chrome uniquement.
5. Les scripts Python lisent et écrivent sans encodage explicite : sous Windows (cp1252),
   `index.html` sort en cp1252 malgré `<meta charset="UTF-8">` et `build_monofichier.py`
   plante. Dans `engine/`, toutes les lectures/écritures passent en `encoding="utf-8"`
   (phase 02). On ne dépend pas de `PYTHONUTF8`.
6. Le formulaire d'origine construit un `mailto:` en anglais et contient une adresse de
   repli codée en dur (celle de l'auteur du skill) : objet et corps passent en français,
   l'adresse de repli est supprimée (phase 04).

## 2. Architecture retenue : multi-pages cinématiques

Chaque page du site est une page cinématique complète du moteur, avec son propre objet en
verre, sa propre palette (déclinée de la charte) et ses 4 chapitres + contact. Le moteur
3D est partagé, seuls le contenu, la forme et la palette changent.

| Page | Chemin | Objet en verre (proposition, à juger en aperçu) | Priorité |
|---|---|---|---|
| Accueil | `/` | Symbole du logo Legacy, vectorisé | P1 |
| Clean Slate | `/clean-slate/` | **Silhouette du logo Clean Slate** (`brand/cleanslate-glyph-teal.svg`), voir §4 bis | P1 |
| Kratos | `/kratos/` | Forme sur mesure (double flèche / « K ») ou `arrow-diagonal` | P1 |
| Lyrics & Vocab | `/lyrics-vocab/` | **À définir** quand la description du produit arrivera ; provisoirement `star-soft` (bibliothèque) | P1 |
| Cybersécurité | `/cybersecurite/` | bouclier en éclats `brand/cybersecurite-symbol-glass.svg` (`shield-plates` de `engine/tools/make_shape.py`, `fragments: 5`) | P1 |
| Qui sommes-nous | `/qui-sommes-nous/` | Aucun : page éditoriale (gabarit `engine/editorial.html`, sans 3D ni script), fiches de l'équipe avec photo | P1 (ajoutée le 2026-11-20) |
| Vision | `/vision/` | aucun : page éditoriale « manifeste » (2026-12-01 ; `arrow-up` jusque-là) | P2 |
| Mentions légales, confidentialité | `/mentions-legales/`, `/confidentialite/` | Aucun : page statique légère, même header/footer, fond CSS | P2 |

Choix de forme : appliquer l'étape 2 du skill (juger **en verre** dans `preview.html`,
jamais à plat). Consigner le choix et une capture dans le journal.

### Arborescence du projet

```text
legacy-corp-site/
├── CLAUDE.md
├── .claude/skills/premium-3d-glass/   # skill d'origine — NE PAS MODIFIER
├── brand/
│   ├── legacy-logo-source.png         # logo fourni (raster)
│   ├── legacy-logo.svg                # logo complet vectorisé, couleurs d'origine (phase 03)
│   ├── legacy-mark.svg                # symbole seul pour le header, monochrome (phase 03)
│   └── legacy-symbol-glass.svg        # silhouette pour le verre, crossings 0 (phase 03)
├── engine/                            # copie de travail du template, étendue (phases 02, 04)
│   ├── index.html                     # gabarit avec jetons {{…}}
│   ├── editorial.html                 # pages sans 3D : Qui sommes-nous (écrans), pages légales et FAQ (document)
│   ├── css/ js/ vendor/ assets/ tools/
│   └── tools/build_all.py             # NOUVEAU : construit et assemble tout le site
├── content/                           # un brief JSON par page
│   ├── site.json                      # commun : marque, e-mail, nav, footer, langue
│   ├── accueil.json
│   ├── clean-slate.json
│   ├── kratos.json
│   ├── lyrics-vocab.json
│   ├── cybersecurite.json
│   └── vision.json
├── build/                             # sorties intermédiaires (ignoré par Git)
├── dist/                              # SITE FINAL, à héberger (ignoré par Git ou non, au choix)
├── qa/captures/                       # captures de contrôle par phase
├── docs/                              # cahiers, contenus, journal
└── prompts/                           # prompts des phases
```

`.gitignore` : `build/`, `__pycache__/`, `*.pyc`, `.DS_Store`.

### Arborescence de `dist/`

```text
dist/
├── index.html                 # Accueil
├── clean-slate/index.html
├── kratos/index.html
├── lyrics-vocab/index.html
├── cybersecurite/index.html
├── vision/index.html
├── mentions-legales/index.html
├── confidentialite/index.html
├── shared/                    # ressources mutualisées (une seule copie)
│   ├── vendor/three.module.js, SVGLoader.js
│   ├── css/styles.css, fonts.css
│   ├── js/app.js              # moteur unique, partagé par toutes les pages
│   └── assets/fonts/, assets/brand/
├── <page>/config.js                 # config propre à chaque page (forme, palette, mailto)
├── <page>/assets/shapes/shape.svg   # forme propre à chaque page
├── favicon.svg, favicon.png, apple-touch-icon.png
├── robots.txt, sitemap.xml
└── serve.py
```

**Mutualisation** : Three.js pèse environ 1,2 Mo. Il doit être téléchargé une seule fois
pour tout le site (cache navigateur), pas une fois par page. `build_all.py` déplace les
ressources communes dans `shared/` et réécrit les chemins (import map, `<link>`, `src`).

**Config par page** (décision du 2026-11-19) : `app.js` contient l'objet `SITE` (forme,
palette). Il est extrait dans un **petit fichier externe par page**, `<page>/config.js`,
chargé avant `app.js` ; un seul `app.js` reste partagé. Pas de script inline
`window.__SITE__` : cela simplifie la CSP. Seule l'import map reste inline (hash en
phase 12).

**Monofichier** : `build_all.py` ne produit pas `version-monofichier.html` (désactivé dans
le build multi-pages, sans adapter `build_monofichier.py`). Une démo monofichier de
l'accueil seule reste possible plus tard (P3).

## 3. Extensions du moteur (dans `engine/`, jamais dans le skill)

Modifications ciblées, chacune documentée dans le journal :

1. **Navigation par pages dans le header** (état du 2026-12-02) : `Accueil · Boutique · Qui
   sommes-nous · Vision · FAQ`, plus le bouton Contact (ancre `#contact` de la page courante).
   « FAQ » mène à `faq/` (2026-12-02 : la FAQ a retrouvé sa propre page, mise en page `document`, retirée de la page Vision ; entrées « Vision » et « FAQ »
   rétablies le 2026-12-02). « Boutique » est un **lien simple** vers `/boutique/`, sans sous-menu :
   les logiciels (Kratos, Clean Slate, Lyrics & Vocab) et les services (Cybersécurité,
   Développement logiciel) ne sont plus dans le header, le menu mobile ni le pied de page ; ils
   restent en ligne et s'atteignent par les cartes de la Boutique (et les bénéfices de l'accueil).
   Lien actif sur la page courante (`aria-current="page"`) ; sur la page d'une offre, « Boutique »
   est marqué **rubrique courante** (`aria-current="true"`, même soulignement), d'après la clé
   `current_for` de l'entrée dans `content/site.json`. La progression des chapitres reste assurée par les tirets `story-progress` et
   le compteur `01/05`.
   - **Groupes de pages** (décision du 2026-11-19 ; plus utilisés depuis le 2026-12-02, le
     mécanisme reste disponible) : dans `content/site.json`, une entrée
     de `nav_pages` est soit un lien `{label, href}`, soit un groupe
     `{label, items: [liens]}` (un seul niveau). Ajouter un produit = ajouter une ligne dans
     `items` et un brief `content/<page>.json` : le header, le menu mobile et le footer
     suivent.
   - **Desktop** : motif « disclosure » (bouton `aria-expanded` + `aria-controls`, vrais
     liens, pas de rôle `menu`). Entrée ou Espace ouvre, flèches haut / bas parcourent les
     liens, Échap ferme et rend le focus au bouton, sortie par Tab ou clic extérieur ferme.
     Panneau en verre dépoli. Sans `app.js`, le panneau s'ouvre au survol et au focus.
   - **Mobile** : menu compact (bouton « Menu » ouvrant une liste en verre dépoli),
     accessible au clavier, fermeture par Échap. Un groupe y devient un intertitre
     (« Boutique ») suivi de ses pages, toutes visibles.
   - **Footer** (« Plan du site ») : toutes les pages à plat.
   - **Esperluette** (« Lyrics & Vocab ») : écrite telle quelle dans les briefs ; le build
     l'écrit `&amp;` dans le HTML (textes et attributs) et `%26` dans les `mailto:`
     (`encodeURIComponent` dans `app.js`, `quote()` dans le build).
2. **Chemins relatifs à la profondeur** : les pages en sous-dossier référencent
   `../shared/…`. Le build calcule le préfixe ; aucun chemin absolu `/` codé en dur (le
   site doit fonctionner aussi dans un sous-dossier d'hébergement).
3. **Objet du formulaire par page** : champ de brief `contact.subject`
   (ex. `[Legacy Corp] Prise de contact`), utilisé dans le `mailto:`. L'objet et le corps du
   mail sont **en français**. Aucune adresse de repli dans le code : l'adresse vient de
   `content/site.json` ; si elle est provisoire, le build de développement utilise
   `contact@exemple.invalid` et le build `--production` échoue.
   Sélecteurs avec **table de correspondance option → objet** :
   - Kratos (`contact.edition_select`) : « Entreprise — démo » →
     `[Kratos Entreprise] Demande de démo` ; « Particulier — question » →
     `[Kratos Particulier] Question` (libellés raccourcis le 2026-11-19 pour tenir à 390 px,
     objets inchangés) ;
   - Cybersécurité (`contact.need_select`) : objet `[Cybersécurité] <besoin choisi>`.
4. **CTA du hero** : un bouton d'action optionnel dans le chapitre 1 (`hero.cta` : libellé +
   lien ou ancre), et un **second bouton optionnel** (`hero.cta_secondary`, même format ;
   utilisé sur Kratos : « Demander une démo » + « Kratos Particulier »). Si un lien de
   téléchargement est encore `[PROVISOIRE]` : le bouton mène à `#contact` et préremplit
   l'objet `[<Produit>] Être prévenu de la sortie`. Un lien `https://` (lien sortant, CLAUDE.md
   règle 8) reçoit `rel="noopener"` et s'ouvre dans le même onglet ; `cta.note` ajoute une mention
   dans le bouton (« Bêta gratuite ») et `hero.cta_hint` une ligne sous les boutons (plateformes).
5. **Footer enrichi** : liens vers toutes les pages, mentions légales, confidentialité,
   année, signature « Conçu en Afrique » (à confirmer par le porteur du projet).
6. **Repli sans 3D** (voir §5). Deux corrections minimales sont avancées en phase 04 :
   détection de WebGL 2 avant l'initialisation (sinon : préchargeur fermé immédiatement,
   contenu lisible affiché) et curseur système rétabli sur les champs de formulaire et au
   tactile. Le repli complet (image fixe, mode léger) reste en phase 10.
7. **SEO** : balises Open Graph et Twitter par page (titre, description, image de partage
   = capture PNG de l'objet en verre de la page, 1200 × 630), `<link rel="canonical">`
   (domaine `[PROVISOIRE]` dans `content/site.json`), données structurées JSON-LD `Organization` sur l'accueil,
   `sitemap.xml`, `robots.txt`.
8. **Favicon** : dérivé du symbole du logo (SVG + PNG 32/180/512).
9. Le **préchargeur** affiche le symbole Legacy au-dessus du compteur.
10. **Cadrage par page** (phase 05) : clé optionnelle `frame` du brief, recopiée dans
    `config.js` : `{"x": [4 décalages latéraux par chapitre], "radius": distance ajoutée}`
    en paysage, et `portrait_radius` (phase 06) pour les écrans en portrait. Valeurs par défaut du
    moteur : `x = [-1.5, 1.5, -1.8, -1.4]`, `radius = 0`. Validée par `build_all.py`.
    Phase 10 : `tablet_radius` (distance ajoutée) et `tablet_x` (4 décalages remplaçant `x`) pour
    les écrans paysage plus étroits que 16:10, en plein à 4:3 (tablette 1024 × 768), mélangés
    jusqu'à 16:10 : la lueur de l'objet passait sous le texte (Clean Slate, Kratos).
12. **Couleurs du verre par page** (phase 06 / 06 bis), options du brief recopiées dans
    `config.js`, appliquées au seul objet (jamais à la carte du formulaire) :
    - `glass_tint` `{"color", "mix", "distance", "glow"}` : teinte uniforme (Clean Slate) ;
    - `glass_paint` `{"strength", "glow", "parts": [{"at": [fx, fy], "colors": [...], "dir": [dx, dy]}]}` :
      texture peinte dans l'espace de la forme d'origine (une zone par pièce, désignée par un
      point en fractions de la boîte de la forme), UV de chaque géométrie construite par le
      moteur renvoyés vers cet espace : chaque fragment garde ses couleurs, y compris entre 40
      et 60 %. `map` + `emissiveMap` du matériau existant ; greffe, découpage et morphing
      intacts (accueil). Mode une seule forme uniquement.
13. **Halo et angle de repos par page** (2026-11-20), options du brief recopiées dans `config.js` :
    - `glass_halo` `{"colors": [centre, …, bord], "size", "strength", "y"}` : lueur derrière
      l'objet (flamme du logo Kratos). Sprite tourné vers la caméra dans le groupe de l'objet,
      dégradé radial peint une fois sur un canvas (aucun fichier, aucune requête), additif et
      non transparent : rendu avec les objets opaques, donc vu à travers le verre (passe de
      transmission). `setupGlassHalo()` dans `engine/js/app.js` ;
    - `glass_rotation` `[x, y, z]` (radians) : angle de repos du modèle, à la place de la vue de
      trois quarts du template (-0,08 / 0,28 / -0,08). `[0, 0, 0]` = logo de face (accueil,
      Kratos) ; la souris et le défilement le font toujours pivoter.
    - `glass_paint.lines` `[{"points": [[fx, fy], …], "color", "width"}]` : lignes peintes sur la
      texture de l'objet (pli des rubans de Kratos), mêmes fractions de boîte que `at`, largeur en
      fraction du plus grand côté ; sans `parts`, la lueur de `glass_tint` est conservée et seules
      les lignes brillent (`glow`).
    Pages éditoriales : gabarit `engine/editorial.html`, verre 3D des fiches par
    `shared/js/glass-cards.js` (briques du verre recopiées d'`app.js`, verre CSS en repli).
    Défilement des pages 3D : `.scroll-stage` de 450vh, inertie 0,06, définition ≤ 1,25.
    Barre du haut : `<page>/theme.css` généré par `build_all.py` (`bar_theme`), deux couleurs
    de la palette (ou clé `bar`) adoucies et translucides, sur un verre dépoli (`.main-header::before`).
    Silhouettes des logos : `brand/source/silhouette_fidele.py` rétrécit le dessin exact du
    logo de la largeur du biseau (0,042 / 3,1 de la plus grande dimension) pour que le verre,
    biseau compris, retombe sur le contour du logo ; retrait plus faible aux pointes.
11. **Typographie** (phase 05) : `rich()` pose une espace insécable avant « : » et une fine
    insécable avant « ; ! ? » ; les deux derniers mots d'un bénéfice sont liés (jamais un
    mot seul en dernière ligne).

14. **Pages sans 3D** (phase 09) : `engine/editorial.html`, clé `layout` du brief.
    `screens` (défaut, Qui sommes-nous) : un écran à la fois, verre 3D des fiches.
    `document` (pages légales, FAQ) : colonne de lecture, défilement natif, `sections` :
    `[{"id", "title", "blocks": [texte | {"list": […]} | {"dl": [[terme, valeur], …]}]}]`,
    `updated` (date de mise à jour) ; ni Three.js ni `glass-cards.js` chargés.
    `manifeste` (Vision, 2026-12-01) : typographie monumentale, défilement natif, feuille
    `shared/css/manifeste.css` chargée par cette seule page ; reprend les clés des pages 3D
    (`hero`, `about`, `benefits`, `results`, `figures`, `contact`, `more`) plus
    `hero.highlight` (mots du titre en dégradé), `results.formats` (formats en lettres
    géantes) et `background` (3 couleurs du fond, sinon la palette). Apparitions au défilement
    en CSS (`animation-timeline: view()`), coupées sous `prefers-reduced-motion` ; aucun script
    ajouté. Toutes les pages éditoriales ont, sous 1000 px, un menu `<details>/<summary>`
    sans JavaScript (`ed_mobile_menu()`), utilisable au clavier ; Échap ne le ferme pas.
15. **Chapitres** (phase 09) : `about.link` (`{label, href}`) ajoute un lien de suite sous le
    texte du chapitre 2 (« Notre vision → » sur l'accueil) ; `benefits.items[i].soon` pose la
    pastille « Bientôt » (Vision : pôles à venir, jamais présentés comme existants).

16. **Référencement et partage** (phase 09b) :
    - `hero.kicker` : sur-titre visible en petites capitales, dans un `<hgroup>` avec le `<h1>`
      (aucun texte caché) ; en mobile, sur une page produit, il se range sous le nom du badge ;
    - `more` : bloc de texte sous le formulaire de contact (`title` en `<h2>`, `paragraphs`,
      `link`, `faq_title`, `faq` en `<details>`, sans script) ; la section contact garde son
      premier écran, le pied de page reste en bas ;
    - `share` (dans `site.json`, `false` pour désactiver) : « Recommander à un collègue »
      (`mailto:` prérempli) et partage LinkedIn, X, WhatsApp en liens HTML purs
      (`rel="noopener"`, même onglet) ; adresse de la page tirée de `domain` (pastille
      « Provisoire » et adresse factice tant que le domaine est `[PROVISOIRE]`) ;
    - mise en page `document` : blocs `{"faq": [{q, a}]}` et `{"links": [{title, url, source,
      date, lang_note, summary}]}` ; données structurées FAQPage (JSON-LD, bloc de données non
      exécuté) générées depuis les blocs `faq`, sans les réponses `[PROVISOIRE]`.

17. **Galeries de captures** (mini-phase « 10 galerie ») : clé `gallery` des pages 3D. Avec
    `results.captures: true` (2026-12-01), les captures prennent la place des 3 chiffres clés au
    chapitre 4 de la scène (jeton `{{RESULTS_BODY}}` ; `figures` alors interdit). **Depuis le
    2026-12-02 : bande pleine largeur** (`.captures-band`) sous le titre et l'accroche, en verre fumé
    devant la scène (l'objet en verre est atténué derrière elle ; `app.js` inchangé) : environ 2,5
    captures visibles en desktop, 1,5 en tablette, 1 et l'aperçu de la suivante en mobile ;
    défilement horizontal aimanté, flèches précédent / suivant (`js/lightbox.js`, masquées sans
    script), clavier (Tab sur les flèches, flèches gauche / droite dans la bande), glisser au doigt ;
    la molette verticale reste à la page (le moteur ignore les gestes horizontaux). Sans WebGL : même
    bande dans la page en flux ; mode léger : fond opaque sans flou ; mouvement réduit : défilement
    sans animation. Clic sur une capture : visionneuse (`<dialog>`, fermeture au clic dans le vide,
    croix, Échap) ; sinon, section
    sous le bloc `more`, HTML et CSS sans script, WebP encodés par Chromium
    (`qa/tools/galerie_webp.py` → `brand/galerie/<page>/`), `mockup_notice` facultatif.
18. **Boutique, Livraison, témoignages** (phase 10b) :
    - **cartes en verre (2026-12-02)** : bloc `{"cards": [...], "pair": bool}` ; une carte `.ed-card`
      par offre, en grille de 2 colonnes (Kratos | Clean Slate, Lyrics & Vocab ; Cybersécurité |
      Développement web et logiciel ; une colonne sur mobile ; logos 60 px ; fond plus clair, clé `background`), avec la plaque de verre 3D de `js/glass-cards.js` réutilisé sans changement (clé
      `glass_cards: true` du brief ; verre CSS sans WebGL, comme Qui sommes-nous). Visuel : première
      capture de la galerie du logiciel (maquette Kratos avec « Provisoire » et la mention), ou objet
      en verre de la page (`visual: "object"`, `brand/repli/<page>.webp`) ; statuts
      `[{"label", "value", "catalogue"}]` (prix de Clean Slate Pro lus dans le catalogue) ; un lien
      vers la page de l'offre. Images copiées dans `boutique/assets/offres/`. Le bloc `offers` et la
      clé `group` (fiches de la phase 10b) restent disponibles mais ne sont plus utilisés ;
    - menu « Boutique » : lien simple depuis le 2026-12-02 (voir point 1) ;
    - page `boutique/` (mise en page `document`) : clé `banner` (bandeau « Mode démonstration :
      aucun paiement réel ») et bloc `{"offers": [...]}` : fiches (page produit pour le lien, le
      logo du badge et la première capture de sa galerie ; `status`, `text`, `link_label`,
      `href`, `capture: false`) ; `catalogue` (identifiant de produit) affiche les prix lus dans
      `api/_data/catalogue.json`, un par nombre de postes, avec l'étiquette « Provisoire » si le
      prix porte le marqueur ; aucun bouton d'achat ;
    - sections de la mise en page `document` : clé facultative `group` ; des sections consécutives
      du même groupe s'affichent sur une même rangée (`.ed-doc-row`, `subgrid` : titres et fiches
      alignés), l'une sous l'autre sous 760 px (Boutique : Cybersécurité | Développement sur mesure) ;
    - page `livraison/` (mise en page `document`), lien « Livraison et accès » dans le pied de
      page avec les pages légales (`LEGAL_LINKS`, `footer.delivery`) ;
    - `more.testimonials` : `{"title", "flag" (« Exemple fictif »), "items": [{"quote",
      "name", "note"}]}`, prénom seul, sans photo ; chaque carte porte la mention et
      `[PROVISOIRE]`.

Interdit : modifier la greffe de dispersion, le découpage (`parseShape`,
`partitionContour`), le morphing (`matchMorphContours`) ou le shader de fond, sauf bug
avéré et validé par le porteur du projet.

## 4. Le logo dans le verre (phase 03)

Le logo fourni est un **PNG en dégradés** (1254 × 1254, fond blanc). Il se compose de :
deux lames verticales bleues (à gauche, la plus haute), une orbite elliptique qui passe du
bleu à l'orange puis au jaune, et une aile violette à la base.

Contraintes du verre (`references/shapes.md`) : une silhouette lisible d'un coup d'œil,
aucun trait plus fin que 5 % de la largeur, pas de dégradé ni de détail intérieur,
**`crossings 0`**. L'orbite croise les lames : en l'état, le logo produirait des
croisements.

Démarche demandée :

1. Redessiner le logo **en vecteur** (pas de vectorisation automatique au pixel), fidèle
   aux proportions : `brand/legacy-logo.svg` (couleurs et dégradés d'origine — usage
   documents, favicon, partage).
2. `brand/legacy-mark.svg` : version monochrome du symbole, lisible à 24 px, pour le header.
3. `brand/legacy-symbol-glass.svg` : la silhouette pour le verre. Proposer **2 ou 3
   variantes** et les juger dans `preview.html` :
   - A : les deux lames + l'aile, sans l'orbite (silhouette la plus stable) ;
   - B : union lames + orbite + aile en un seul contour (l'orbite est alors coupée là où
     elle passe derrière les lames, comme dans le logo) ;
   - C : orbite + aile seules, si A et B ne tiennent pas.
   Chaque variante doit donner `crossings 0`. Captures des variantes en verre dans
   `qa/captures/phase-03/`. **Le porteur du projet choisit** (exception assumée à la règle
   « pas de validation » du skill : c'est l'identité de la marque).

## 4 bis. Le logo Clean Slate dans le verre (phase 06)

Décision du porteur du projet (2026-11-19) : l'objet en verre de la page Clean Slate est la
**silhouette du logo officiel** du produit, et non plus `spark`.

**Source** : `brand/cleanslate-glyph-teal.svg` (déposé le 2026-11-19, 1024 × 1024). C'est
**le logo officiel, tel quel** (confirmé par le porteur du projet le 2026-11-19) : glyphe
sarcelle `#0F766E` sur fond transparent. **Aucune autre version n'est reconstruite** ; le
fichier n'est jamais modifié. Composition :
- un cadre d'ardoise **ouvert en haut à droite**, dessiné en *trait* (`stroke-width` 64,
  bouts ronds, soit ≈ 8,6 % de la largeur du motif) ;
- un balayage plein (« coup d'éponge ») qui part du bas gauche, chevauche le cadre et finit
  en pointe effilée hors du cadre ;
- 8 petits carrés « pixels » arrondis (de 34 à 79 unités, soit 4,6 à 10,6 % de la largeur)
  qui s'échappent par l'ouverture.

Démarche (identique à la phase 03, §4) :
1. `brand/cleanslate-symbol-glass.svg` : silhouette pour le verre, en **2 ou 3 variantes**,
   chacune validée par `python engine/tools/make_shape.py --check-file …` avec
   **`crossings 0`**, puis jugée **en verre** dans `preview.html` (captures dans
   `qa/captures/phase-06/`). **Le porteur du projet choisit.**
2. Contraintes propres à ce logo :
   - le cadre (un trait) est converti en contour plein ; il **reste assez épais** (pas
     d'amincissement sous l'épaisseur d'origine) ;
   - balayage et cadre fusionnés en un seul contour (union), sans croisement ;
   - la pointe du balayage est arrondie ou épaissie si elle passe sous la règle des 5 % ;
   - les carrés « pixels » sont soit **agrandis, 3 ou 4 au maximum**, chacun d'au moins
     5 % de la largeur et séparés du cadre et entre eux par un écart lisible en verre,
     soit **retirés** (variante sans pixels) ;
   - fragments : les carrés détachés donnent des îlots ; vérifier le découpage et le
     morphing (même vigilance que l'avertissement A1 de l'accueil).
3. **Palette de la page** : 5 couleurs dérivées de `#0F766E`, **de plus en plus
   lumineuses** (sarcelle → turquoise → vert d'eau → menthe claire), avec **une touche de
   Bleu Legacy** (`#0175F2` ou une variante proche) pour le lien avec la marque. Proposée en
   phase 06, **jugée en verre** dans `preview.html` (le verre prend les tons du logo par
   réfraction), et conforme à la règle de contraste de `docs/05-identite-visuelle.md` (texte
   blanc lisible ; la menthe claire, comme l'or, ne passe jamais derrière du texte blanc).
4. **Si la réfraction ne suffit pas** : teinte légère du verre par page, paramètre
   **optionnel** de `config.js` (par exemple `glass_tint`), appliqué au matériau
   (`color` / `attenuationColor` du `MeshPhysicalMaterial`) **sans toucher à la greffe
   `onBeforeCompile`** ni au shader. Absent = verre neutre actuel sur toutes les autres
   pages. Extension ciblée du moteur, à documenter dans le journal et à juger en aperçu.
5. **Logo à plat** : `brand/cleanslate-glyph-teal.svg`, **sans modification**, est affiché
   en **badge dans le hero** de la page Clean Slate (élément HTML, hors scène 3D) et sert à
   l'**image de partage** (Open Graph) de la page. Le glyphe étant sarcelle sur fond
   transparent, sa **lisibilité sur le fond de la page** est vérifiée en capture (desktop et
   mobile) et mesurée (contraste du sarcelle contre les tons du fond derrière le badge).
   Si elle est insuffisante, on agit sur le **support du badge** (pastille claire ou
   verre dépoli derrière le glyphe), jamais sur le fichier.

**Réalisé en phase 06** (2026-11-19 / 20) : variante C (cadre + balayage + 4 pixels,
`fragments: 5`, le moteur ignorant les solides au-delà de `fragments`), générée par
`brand/source/dessine_cleanslate.py` ; palette P1 ; teinte `glass_tint` légère
(`{"color": "#0f766e", "mix": 0.45, "distance": 4, "glow": 0.16}` dans le brief : couleur,
absorption et légère émission du matériau de l'objet, carte du formulaire non teintée) ;
badge `hero.badge` (logo copié octet pour octet, tuile `#eefbf8`, 5,16:1) ; cadrage `frame`
avec `portrait_radius` (portrait). Image de partage : phase SEO.

## 4 ter. Le logo Kratos dans le verre (phase 07)

Même démarche que §4 bis. Source `brand/kratos-logo-source.png` (image générée, jamais
modifiée), redessinée à la main en vecteur (`brand/kratos-logo.svg`, `brand/kratos-mark.svg`).
Silhouettes : deux solides séparés, passage élargi par recul lissé des bords qui se font
face, pointes fines coupées à une largeur mesurée en travers puis fermées en demi-cercle.
Retenue : **variante A** (passage ≥ 39 px, pointes 34 px), 4 fragments, aucun avertissement
de morphing. Verre : `glass_tint` cuivre adouci `{"color": "#b88a62", "mix": 0.4,
"distance": 4, "glow": 0.12}`. Palette K2. Badge du hero : `brand/kratos-logo.svg`.

## 4 quater. Le micro de Lyrics & Vocab dans le verre (phase 07b)

Même démarche que §4 bis, depuis `brand/lyrics-vocab-icon.svg` (jamais modifié) :
`brand/source/dessine_lyrics.py`. Retenue : **variante D** (capsule, arceau + pied en une
pièce, deux ondes épaissies de 9 à 14), 4 fragments, avertissement A3. Verre peint
(`glass_paint` : capsule violet clair → `#6C4DFF`, arceau violet, ondes `#FFC93C`).
Palette L2. Badge du hero : l'icône telle quelle, slogan dessous (`hero.badge.tagline`).

## 5. Performance, repli et accessibilité

Public cible en partie mobile, réseaux variables. Exigences :

| Exigence | Cible |
|---|---|
| Poids de la première page (hors cache) | < 2 Mo transférés (Three.js compressé gzip/brotli par l'hébergeur ≈ 300 Ko) |
| Pages suivantes | < 150 Ko transférés (ressources partagées en cache) |
| Images | aucune image lourde ; captures OG en PNG optimisé ou WebP |
| Polices | Space Grotesk locale, `font-display: swap`, uniquement les graisses utilisées ; conversion TTF → woff2 autorisée en phase 10 (fonttools en dépendance de dev), après vérification de la licence OFL (Reserved Font Name) |
| Cadence | 60 i/s sur desktop récent ; fluide (≥ 30 i/s) sur un téléphone Android milieu de gamme |

**Repli sans WebGL 2** (ou contexte WebGL perdu) : détecter avant d'initialiser la scène.
Afficher le fond en dégradé CSS de la palette, l'image fixe de l'objet en verre (capture
PNG/WebP pré-rendue au build, ou générée pendant la QA), et la page reste entièrement
lisible et navigable.

**Mode léger automatique** : si `navigator.hardwareConcurrency <= 4` ou
`navigator.connection.saveData`, ou si la cadence mesurée reste sous 30 i/s pendant 2 s :
réduire `devicePixelRatio` à 1 et **ne pas appliquer** la greffe de dispersion
`onBeforeCompile` (drapeau conditionnel autour de son branchement ; la greffe elle-même
n'est pas modifiée), sinon basculer sur le repli statique. À implémenter sans toucher à
la logique de découpage.

**`prefers-reduced-motion`** : pas de curseur animé, pas de rotation automatique ; le scroll
reste fonctionnel. Le contenu ne dépend jamais de l'animation pour être lu.

**Accessibilité** : contraste du texte ≥ 4,5:1 sur toutes les couleurs du fond (vérifier
aux 5 points de la palette ; les palettes peuvent être ajustées — l'or ne doit jamais se
trouver derrière du texte blanc — et chaque ajustement est noté dans le journal), navigation clavier complète, focus visible, `lang="fr"`,
`alt`/`aria-label` pertinents, le canvas est `aria-hidden`. Le curseur réticule ne doit
pas masquer le curseur système sur les champs de formulaire.

**Réalisé en phase 10 (2026-12-01)** :
- **Polices** : WOFF2 réduits au jeu de caractères du site (`engine/tools/fonts_woff2.py`,
  fonttools + brotli en dev ; licence OFL sans *Reserved Font Name*, `OFL.txt` livré à côté
  des polices dans `shared/assets/fonts/`) ; 347 Ko → 77 Ko ; 400 et 500 préchargées.
- **Repli sans WebGL** : image fixe de l'objet (`brand/repli/<page>.webp`, produite en QA par
  `qa/tools/images_objets.py` via le crochet `__glassSite.objectRect()`, copiée par le build
  dans `<page>/assets/repli.webp`), affichée seulement sous `html.no-webgl` ; palette en
  variables `--p0…--p4` dans `theme.css` ; `webglcontextlost` → page sans 3D (aussi pour le
  verre des fiches). Le formulaire n'a plus d'`action="mailto:"` (`method="dialog"` : sans
  script, l'envoi ne fait rien et le lien e-mail visible reste la voie de contact).
- **Mode léger** : drapeau `lightMode` (≤ 4 cœurs, économie de données, ≤ 2 Go) autour de
  l'affectation de la greffe dans `createGlassMaterial()` (greffe inchangée), ratio de pixels 1 ;
  sous 30 i/s pendant 2 s au ratio plancher : mode léger à chaud (un seul recompile), puis page
  sans 3D. Même drapeau dans `glass-cards.js`. Crochet QA : `__glassSite.light`.
- **Mouvement réduit** : pas d'inclinaison au pointeur, étincelles et fond figés, compteurs à
  leur valeur finale, lignes des titres en fondu sans montée.
- **Référencement** : canonical, Open Graph, Twitter (`seo_head()`), images de partage
  `brand/partage/<page>.png` (1200 × 630, `qa/tools/images_partage.py`), icônes
  `brand/favicon/` (32, 180 sur encre, 512 sur encre), JSON-LD `Organization` sur l'accueil
  (sans `url` ni `logo` tant que le domaine est provisoire). `--production` exige images et icônes.
- **Accessibilité** : lien d'évitement « Aller au contenu » (`site.json` → `skip_link`) vers
  `<main id="contenu">` ; menu compact sous **1200 px** (7 liens) au lieu de 1000 px ;
  `color-scheme: dark`, `theme-color`, `touch-action: manipulation`, `spellcheck="false"` sur
  l'e-mail, filet de 2 px au focus clavier des champs.

## 6. Formulaire de contact

> **v2 (décision du 2026-11-30)** : formulaire auto-hébergé pour constituer une liste de
> prospects et une liste d'attente (serveur maîtrisé par Legacy Corp, consentement, durée de
> conservation, page Confidentialité mise à jour). La v1 garde le `mailto:` décrit ci-dessous.

Conservé tel que le skill le fournit : il construit un `mailto:` prérempli (objet, nom,
e-mail, entreprise, message) et ouvre la messagerie du visiteur. Aucun serveur, aucune
donnée stockée par le site : argument cohérent avec le discours de confidentialité.

Adresse : `[PROVISOIRE]` dans `content/site.json` (une seule source pour toutes les pages).
Tant qu'elle est provisoire, le build de développement écrit `contact@exemple.invalid` ;
`--production` échoue.

Évolution v2 possible : un point d'envoi auto-hébergé par Legacy Corp. Hors périmètre v1.

## 7. Build

`engine/tools/build_all.py` (à créer en phase 04) :

1. Lit `content/site.json` (commun) et chaque `content/<page>.json` (fusion profonde, la
   page l'emporte).
2. Appelle `build_site.py` (ou sa logique, importée) pour chaque page vers
   `build/<page>/`.
3. Assemble `dist/` : pages, `shared/`, réécriture des chemins, favicon, `robots.txt`,
   `sitemap.xml`, `serve.py`.
4. Vérifie : aucun jeton `{{…}}` restant, aucun lien interne cassé, aucune ressource externe
   chargée (`http://`, `https://`, `//` en `src`, `<link>`, `url()`, `import`) ; un lien sortant
   `<a href="https://…">` est accepté s'il porte `rel="noopener"` et pas de `target` (règle 8), aucun titre
   > 18 caractères par ligne. Échoue avec un message clair sinon.
5. Marqueurs : chaque `[PROVISOIRE]` est rendu par une étiquette stylée « Provisoire »
   (`<span class="provisional">`). Avec `--production`, le build **échoue** s'il en reste
   un seul, ou si l'adresse est `contact@exemple.invalid`.
6. Options : `--only <page>` (une seule page), `--production`, `--preview`. Ne produit pas
   de version monofichier. `--preview` (ajouté le 2026-11-20) : version de travail à partager,
   pas la mise en ligne. `[PROVISOIRE]` autorisés ; `<meta name="robots" content="noindex,
   nofollow">` sur chaque page (jeton `{{ROBOTS_META}}`), `robots.txt` en `Disallow: /`, pas de
   sitemap ; languette « Version de travail, ne pas diffuser » en haut de chaque page (jeton
   `{{PREVIEW_BANNER}}`, `.preview-banner`) ; les pages prévues et pas encore construites sont
   retirées du menu et du footer, et tout lien vers elles fait échouer le build. Incompatible
   avec `--only` et `--production`.
7. Idempotent : peut être relancé après chaque correction. Toutes les entrées/sorties en
   `encoding="utf-8"`.

La version monofichier du skill (`version-monofichier.html`) n'est **pas** utilisée pour
le site multi-pages ; elle peut être produite pour l'accueil seule comme démo envoyable
par e-mail (P3).

## 8. Contrôle qualité

Outils : serveur local, crochets `window.__glassSite.snap(v)`, `snapContact(c)`,
`pieces`, `mailto()`. Captures automatisables avec un navigateur sans tête si disponible
(Playwright en dépendance de développement, **jamais** dans `dist/`).

Pour chaque page, à 0 %, 34 %, 62 %, 94 % du scroll et au contact, en 1440 × 900 et
390 × 844 aux phases intermédiaires, et en plus 1024 × 768 aux phases 10 et 11 :

- objet visible, fragmentation et recomposition exactes, sans filament ni saut ;
- aucun texte recouvert ; titres sur 2 lignes ;
- console sans erreur ni avertissement non documenté (liste dans `docs/JOURNAL.md`,
  section « Avertissements documentés ») ;
- formulaire : `mailto()` contient le bon objet et la bonne adresse ;
- onglet Réseau : aucune requête externe.

Navigateurs : Chromium/Chrome, Firefox et WebKit via Playwright (dépendance de
développement, jamais dans `dist/`). WebKit n'est qu'une approximation : **Safari réel
(iPhone) reste à tester avant la mise en ligne**. Consigner ce qui n'a pas pu être testé.

## 9. Déploiement

Le contenu de `dist/` est statique et s'héberge partout. Recommandations :

- Compression gzip ou brotli activée (gros gain sur `three.module.js`).
- En-têtes de cache : longue durée pour `shared/` (avec numéro de version dans les noms ou
  en paramètre), courte pour les `index.html`.
- En-têtes de sécurité (cohérent avec l'activité cybersécurité !) :
  `Content-Security-Policy` stricte (`default-src 'self'`, ajuster pour les scripts inline
  et l'import map via hash ou nonce), `X-Content-Type-Options: nosniff`,
  `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy` minimale,
  HSTS. Le site d'une entreprise de cybersécurité sera scanné : il doit obtenir une très
  bonne note sur un audit d'en-têtes.
- **Hébergeur (décision du 2026-12-01) : Cloudflare Pages, offre gratuite**, pour le site ;
  Pages Functions / Workers pour l'API. L'offre gratuite de Vercel (Hobby) interdit l'usage
  commercial ; Cloudflare n'interdit pas l'usage commercial de son offre gratuite (contrat
  « Self-Serve Subscription Agreement », relu le 2026-12-01, voir le journal), avec deux
  clauses à respecter : 2.2.1(h), aucune saisie de carte bancaire sur le site (le paiement se
  fait par redirection vers la page du prestataire) ; 2.5.3, Cloudflare peut ajouter cookies et
  scripts pour ses fonctions de performance : **vérifier à la mise en ligne qu'aucune n'est
  active**, sinon la page Confidentialité (« aucun cookie ») deviendrait fausse. Ce choix n'est
  pas un hébergement souverain : les pages Confidentialité et FAQ le disent tel quel.
- **Prévisualisation : Vercel Hobby (usage non commercial), seulement pour la démo, jamais pour la
  version publique.** Non indexée : build `--preview` (`noindex, nofollow`, `robots.txt` en
  `Disallow: /`, pas de sitemap, bandeau) et `hosting/vercel/vercel.json` (`X-Robots-Tag: noindex,
  nofollow`) ; `scripts/publier.py` refuse un `dist/` qui n'est pas un build `--preview` vers Vercel,
  et un build `--preview` vers Cloudflare. Adresse : https://legacycorp.vercel.app/.
- **Configuration isolée** : `hosting/cloudflare/_redirects` (vide depuis que la FAQ a retrouvé sa page, 2026-12-02) et
  `hosting/cloudflare/_headers` (en-têtes de sécurité, rempli en phase 12), copiés dans `dist/`
  par `scripts/publier.py --cible cloudflare --projet NOM` (avec `--essai` : prépare sans
  envoyer). Changer d'hébergeur = un nouveau dossier `hosting/<hébergeur>/` et une cible de
  plus dans `publier.py` ; le build ne change pas.

### API de paiement et de licences (`api/`, session Licences)

- **Périmètre** : paiement et licences de Clean Slate Pro uniquement (`checkout`, `webhook`,
  `order`, `activate`, `deactivate`), spécifiés dans `docs/07-systeme-licences.md`. Rien d'autre
  ne passe par un back-end : ni contact (`mailto:`), ni comptes, ni suivi.
- **Portabilité** : la logique s'écrit avec les standards du web (`Request`, `Response`,
  `fetch`, WebCrypto), sans API propre à Vercel ni, si possible, à Node.js ; les fines couches
  d'adaptation pour Cloudflare (`functions/` ou Worker) sont décidées à la mise en ligne, avec
  la session Site.
- **Secrets** hors du projet (`../legacy-corp-secrets/api.env`), jamais de `.env` ni de
  `.dev.vars` dans le dépôt ; `scripts/sauvegarde.py` exclut `.env*` à tous les niveaux.
- **Mode démonstration** : paiements de test uniquement ; un prix marqué `[PROVISOIRE]` dans
  `api/_data/catalogue.json` est invendable en production côté serveur, et
  `build_all.py --production` échoue tant qu'il en reste un (la Boutique lit ses prix dans ce
  catalogue au build).
- **Site** : les pages n'appellent que `/api` sur la même origine (`connect-src 'self'`).
- **Éditions du site (2026-12-03)** : `--preview` (Vercel, démo non indexée, sans achat), `--demo` (Cloudflare,
  démo non indexée avec achat de démonstration, `hosting/cloudflare-demo/`, adresse fixe du projet Pages) et
  `--production` (version publique). Drapeau `demo_only` par bloc : retiré de la version publique (témoignages
  fictifs, maquettes de Kratos ; chapitre 4 public de Kratos par `results.public`). `--production` exige
  `shop_mode: "demonstration"` et échoue sur tout témoignage fictif ou maquette ; `boutique.js` ne suit qu'un
  paiement simulé de la même adresse. CGV archivées, « Conditions de la démonstration » à la place.
- **Parcours d'achat de démonstration (phase panier et paiement, 2026-12-02)** — en LOCAL seulement
  jusqu'à la mise en ligne finale (contrat commun et points 9 ter à 13 de `docs/JOURNAL-licences.md`) :
  - pages : `boutique/` (choix de 1, 3 ou 5 postes et « Ajouter au panier » sur la carte de Clean
    Slate Pro, lien « Panier (n) », message de refus) ; `boutique/panier/`, `boutique/paiement-demo/`,
    `boutique/succes/` (briefs `content/boutique-*.json`, clé `path` : pages en sous-dossier, préfixe
    selon la profondeur) ; `cgv/` (brouillon `[PROVISOIRE]`, lien « CGV » du pied de page). Les quatre
    nouvelles pages sont `noindex`, hors sitemap, sans canonical ni partage ; paiement et succès portent
    `<meta name="referrer" content="no-referrer">` (clé `referrer`). Bandeau « Mode démonstration :
    aucun paiement réel » (« — prestataire simulé » sur le paiement) dès le build ;
  - `engine/js/boutique.js` (clé `shop` du brief) : panier en `localStorage` (« lc-panier », lignes
    `{product, edition, seats, quantity}`, 1 à 10 lignes, quantité 1 à 10, aucun cookie) ; prix affichés
    depuis le catalogue écrit au build dans la page (`<script type="application/json"
    id="shop-catalogue">`, affichage seulement) ; `POST /api/checkout`, `/api/order`,
    `/api/simulateur` en JSON sur la même origine ; messages de l'API en `textContent` ; erreur réseau
    ou réponse non JSON : « Service momentanément indisponible, réessayez dans un instant. » ; montant
    du paiement simulé lu par `/api/order` (aucun stockage) ; page de succès : commande et secret en
    mémoire, adresse effacée (`history.replaceState`), 30 essais toutes les 2 s puis « Réessayer »,
    licence avec « Copier » et fichier `.lic` (Blob local) ;
  - **build `--preview`** : `boutique.js` n'est pas chargé, les boutons « Ajouter au panier » et
    « Payer » laissent la place à « Achat de démonstration disponible prochainement » : aucun appel à
    `/api` ne peut partir de la prévisualisation (`liens_preview.py` le vérifie) ;
  - essai local : `python engine/tools/build_all.py`, puis `cd api` et `npm run site`
    (http://127.0.0.1:5191/, pas `localhost`) ; **relancer `npm run site` après chaque build** (sous
    Windows, Wrangler ne voit pas les nouveaux fichiers de `dist/`) ; QA : `qa/tools/achat_qa.py`. Le déploiement des fonctions
  (`api/` copié dans `dist/` ou déploiement depuis la racine) se décide en fin de projet.
- **Nettoyage du build `--production` (phase 12)** : dans la copie `dist/shared/js/app.js`
  uniquement (jamais dans `engine/`), le build retire en une seule passe :
  1. les crochets de QA `window.__glassSite` ;
  2. l'avertissement de morphing documenté (décision du 2026-11-19, option a) : seule
     l'instruction `console.warn(...)` dont le message commence exactement par
     `` `[glass] radial morph unavailable for `` est supprimée. Le repérage se fait par
     chaîne exacte ; le build échoue si cette chaîne n'est pas trouvée exactement une fois
     (moteur modifié entre-temps). Le reste de `matchMorphContours` (essai radial, repli par
     abscisse curviligne) et toutes les autres fonctions de morphing restent identiques
     octet pour octet.
  L'avertissement voisin `[glass] a fragment has no visibility kernel…` n'est pas filtré :
  il n'apparaît sur aucune page à ce jour ; s'il apparaissait, il serait d'abord documenté.

## 10. Version anglaise (v2, à préparer dès maintenant)

Les textes vivent dans `content/*.json` : une version anglaise = `content/en/*.json` +
sortie `dist/en/`. `build_all.py` doit accepter une liste de langues sans refonte. Le
header prévoit l'emplacement d'un sélecteur FR / EN (masqué en v1).
