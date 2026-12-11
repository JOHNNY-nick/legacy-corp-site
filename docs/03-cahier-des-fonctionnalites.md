# Cahier des fonctionnalités — Site web Legacy Corporation

Version 1.0 — novembre 2026

Priorités : **P1** indispensable à la v1 · **P2** avant mise en ligne publique · **P3** plus tard.
Chaque page cinématique suit la structure du moteur : chapitres 1 à 4 + contact.
Les textes sont dans `docs/04-contenus.md`.

## F0 — Éléments communs à toutes les pages

| ID | Fonctionnalité | Détail | Priorité |
|---|---|---|---|
| F0.1 | Header | Symbole Legacy monochrome + « Legacy Corp » ; nav par pages à plat (2026-12-02) : Accueil, Boutique (lien simple ; marqué rubrique courante sur les pages des logiciels et des services, atteintes par les cartes de la Boutique), Qui sommes-nous, Vision, FAQ (→ `faq/`, page dédiée depuis le 2026-12-02) ; bouton Contact ; compteur de chapitre | P1 |
| F0.2 | Navigation mobile | Bouton « Menu », panneau en verre dépoli, clavier + Échap, piège de focus ; mêmes 5 liens que le header ; un seul bouton Contact (celui du header) | P1 |
| F0.3 | Préchargeur | Compteur 00→100 % du skill + symbole Legacy | P1 |
| F0.4 | Objet en verre | Fragmentation / recomposition au scroll, propre à chaque page | P1 |
| F0.5 | Fond shader | Palette par page, déclinée de la charte | P1 |
| F0.6 | Curseur réticule | Celui du skill ; désactivé au tactile et en `prefers-reduced-motion` | P1 |
| F0.7 | Section contact + formulaire `mailto:` | Objet propre à la page ; adresse unique | P1 |
| F0.8 | Footer | Liens pages, mentions légales, confidentialité, © année, signature | P1 |
| F0.9 | Repli sans WebGL / mode léger | Voir cahier technique §5 | P1 |
| F0.10 | SEO | Titre, description, Open Graph, canonical, sitemap, robots | P2 |
| F0.11 | Favicon et icônes | Dérivés du symbole | P1 |
| F0.12 | Sélecteur de langue | Emplacement prévu, masqué en v1 | P3 |

## F1 — Accueil (`/`) — objet : symbole du logo Legacy

| Chapitre | Rôle | Contenu |
|---|---|---|
| 1 Hero | Promesse de marque | Titre « héritage », accroche, CTA « Découvrir nos solutions » (→ chapitre 3) |
| 2 À propos | Le pourquoi | Dépendance technologique de l'Afrique, souveraineté, héritage |
| 3 Services | L'offre | 4 bénéfices = Kratos, Clean Slate, Lyrics & Vocab (`[PROVISOIRE]`), Cybersécurité et logiciels sur mesure (fusionnés en un bénéfice). **Chaque bénéfice est un lien** vers sa page (P1) |
| 4 Résultats | Les engagements | 3 chiffres d'engagement (pas de résultats clients inventés) ; « 3 logiciels souverains » `[PROVISOIRE]` |
| Contact | Conversion générale | Objet : `[Legacy Corp] Prise de contact` |

Lien vers la page Vision depuis le chapitre 2 (« Notre vision → ») — P2.

## F2 — Clean Slate (`/clean-slate/`) — objet : silhouette du logo Clean Slate (cahier technique §4 bis)

| Chapitre | Rôle | Contenu |
|---|---|---|
| 1 Hero | Promesse | Stockage propre ; CTA « Télécharger » (lien `[PROVISOIRE]` : en attendant, contact avec l'objet `[Clean Slate] Être prévenu de la sortie`) |
| 2 Le problème | Pourquoi | Une désinstallation classique laisse des fichiers résiduels |
| 3 Fonctionnalités | Quoi | 4 fonctions (analyse, nettoyage, désinstallation complète, contrôle) |
| 4 Chiffres | Preuve | 3 chiffres **placeholders** marqués, à remplacer |
| Contact | Conversion | Objet : `[Clean Slate] Téléchargement / question` |

À prévoir pour plus tard (P2, quand les infos arriveront) : plateformes supportées
(Windows / macOS / Linux / Android ?), configuration requise, prix ou gratuité, captures
d'écran (en images optimisées, dans un bloc sous la section contact ou dans le chapitre 2
si la mise en page le permet sans gêner la 3D).

## F3 — Kratos (`/kratos/`) — objet : silhouette du logo Kratos (cahier technique §4 ter)

| Chapitre | Rôle | Contenu |
|---|---|---|
| 1 Hero | Promesse | Vos fichiers, vos règles ; 2 CTA (`hero.cta` + `hero.cta_secondary`) : « Demander une démo » (Entreprise) / « Kratos Particulier » (lien `[PROVISOIRE]` : en attendant, contact avec l'objet `[Kratos Particulier] Être prévenu de la sortie`) |
| 2 Deux éditions | Clarifier l'offre | Entreprise (auto-hébergé, l'entreprise gère ses données) vs Particulier (entre deux personnes ou entre ses appareils) |
| 3 Bénéfices | Pourquoi Kratos | 4 bénéfices confidentialité / souveraineté |
| 4 Engagements | Preuve | 3 chiffres d'engagement produit (à valider) |
| Contact | Conversion | Sélecteur « Édition » ; objet `[Kratos Entreprise] Demande de démo` ou `[Kratos Particulier] Question` (table de correspondance, cahier technique §3.3) |

P2 : tableau comparatif Entreprise / Particulier (déploiement, nombre d'utilisateurs,
chiffrement, support, prix) quand les informations seront fournies — bloc en verre dépoli
sous le contact ou page dédiée.

## F3 bis — Lyrics & Vocab (`/lyrics-vocab/`) — objet : silhouette du micro du logo (cahier technique §4 quater)

Application pour **apprendre l'anglais avec ses chansons** (informations du porteur du
projet, 2026-11-20). Nom exact « Lyrics & Vocab » (avec espaces ; slug `/lyrics-vocab/`).
Slogan officiel : « Apprends l'anglais avec tes chansons », gardé tel quel comme signature
du produit, sous le badge du hero (le reste de la page vouvoie).
Logo officiel : `brand/lyrics-vocab-icon.svg` (icône d'application, jamais modifiée), badge
du hero en phase 07b. Les fonctionnalités, chiffres et plateformes restent `[PROVISOIRE]` :
**aucune fonctionnalité inventée**, **aucune vraie parole de chanson** dans les exemples
(droits d'auteur). Numéroté « 3 bis » pour ne pas renuméroter F4 à F7, cités ailleurs.

| Chapitre | Rôle | Contenu |
|---|---|---|
| 1 Hero | Promesse | Titre neutre « Lyrics & Vocab / bientôt » ; CTA « Être prévenu de la sortie » (lien `[PROVISOIRE]` : contact avec l'objet `[Lyrics & Vocab] Être prévenu de la sortie`) |
| 2 Le produit | Pourquoi | Description à fournir `[PROVISOIRE]` |
| 3 Fonctionnalités | Quoi | 4 fonctionnalités à préciser `[PROVISOIRE]` |
| 4 Chiffres | Preuve | 3 chiffres **placeholders** marqués, à remplacer |
| Contact | Conversion | Objet : `[Lyrics & Vocab] Question` (esperluette encodée `%26` dans le `mailto:`) |

À prévoir quand les infos arriveront : fonctionnalités, public visé, plateformes, lien de
téléchargement, prix ou gratuité, captures d'écran. En phase 07b : verre = silhouette du
micro (ondes épaissies ou retirées selon la règle des 5 %), démarche du cahier technique
§4 bis, variantes choisies par le porteur du projet ; palette de la page dérivée de la
palette de marque (`docs/05-identite-visuelle.md`), contraste mesuré. Exécution :
`prompts/07b-page-lyrics-vocab.md`, après la page Kratos.

## F4 — Cybersécurité (`/cybersecurite/`) — objet : bouclier en éclats (5 plaques de cristal, phase 08)

| Chapitre | Rôle | Contenu |
|---|---|---|
| 1 Hero | Promesse | Trouver les failles avant les attaquants ; CTA « Demander un audit » |
| 2 Approche | Méthode | Conseil + offensif + sur mesure sécurisé |
| 3 Services | Offre | Pentest, phishing simulé, formations, logiciels sur mesure sécurisés |
| 4 Chiffres | Preuve | 3 chiffres **placeholders** marqués |
| Contact | Conversion | Sélecteur « Besoin : pentest / phishing / formation / sur mesure / autre » ; objet `[Cybersécurité] <besoin>` |

Mention de confidentialité **sous le formulaire** (seule mention, pas de doublon dans
l'accroche) : « Ne décrivez pas de vulnérabilité sensible par e-mail : nous conviendrons
d'un canal sécurisé. » (P1). Accroche du contact : « Décrivez votre contexte, nous
revenons vers vous rapidement. »

## F4 bis — Qui sommes-nous (`/qui-sommes-nous/`) — page éditoriale, sans 3D — P1

Demande du porteur du projet (2026-11-20) : les deux fondateurs, chacun avec photo, nom, rôle et
présentation, puis la mission (texte de l'accueil) et un bloc contact (`mailto:`, objet
`[Legacy Corp] Prise de contact`). Onglet placé juste après « Accueil ». Contenu fictif `[PROVISOIRE]`
en attendant les photos et les textes ; une photo absente s'affiche comme une silhouette « Photo
à venir » avec l'étiquette « Provisoire ». Photos à déposer dans `brand/equipe/` et à indiquer
dans `content/qui-sommes-nous.json` → `team[i].photo` (cadrage carré, visage centré).

## F5 — Vision (`/vision/`) — sans 3D, mise en page « manifeste » — P2

> 2026-12-01 : Vision quitte la page 3D (objet `arrow-up`) pour le gabarit éditorial, en
> « manifeste » (direction A retenue parmi trois prototypes) : titre géant aux mots en
> dégradé Aube, pôles en mosaïque de verre, formats jeunesse en lettres monumentales, 54 en
> très grand. Contact par lien e-mail (même objet), plus de formulaire.

| Chapitre | Rôle | Contenu |
|---|---|---|
| 1 Hero | Ambition | Un héritage pour les générations futures |
| 2 Souveraineté | Le manifeste | Pourquoi l'Afrique doit construire sa propre tech |
| 3 Les pôles | À venir | IA, IoT & embarqué, incubation, jeunesse — étiquette « Bientôt » visible |
| 4 Jeunesse | Engagement | Hackathons, concours de maths (lycéens), concours de sciences ; 3 chiffres d'ambition (à valider) |
| Contact | Partenariats | Objet : `[Vision] Partenariat / programme jeunesse` |

## F5 bis — FAQ et ressources (`/faq/`) — sans 3D — P2 (phase 09b)

Gabarit `engine/editorial.html`, mise en page `document`, dans le menu et le pied de page.
Questions générales, une section par produit, cybersécurité et développement ; « Pour aller
plus loin » : articles et rapports vérifiés (liens sortants, même onglet) ; données
structurées FAQPage. Chaque page 3D a aussi, sous le contact, un bloc de texte et une
mini-FAQ (`more`) et des liens de partage (e-mail, LinkedIn, X, WhatsApp).

## F6 — Pages légales — P2

`/mentions-legales/` et `/confidentialite/` : page statique sans 3D (fond en dégradé CSS,
même header et footer), gabarit `engine/editorial.html` en mise en page `document`
(phase 09). Liens dans le **footer seulement** (décision du 2026-12-01). Contenu `[PROVISOIRE]`, à fournir par le porteur du projet (raison sociale,
siège, registre, directeur de publication, hébergeur). La politique de confidentialité
peut affirmer, **uniquement si c'est vrai à la mise en ligne** : aucun cookie, aucun
traceur, aucune donnée collectée par le site (le formulaire passe par la messagerie du
visiteur).

## F6 bis — Parcours d'achat de démonstration (Clean Slate Pro) — P2 (2026-12-02)

En local seulement jusqu'à la mise en ligne finale ; paiement par le simulateur ; aucune carte saisie
sur le site.

| # | Élément | Détail | Priorité |
|---|---|---|---|
| F6b.1 | Boutique | Carte de Clean Slate Pro : 1, 3 ou 5 postes (prix du catalogue, « Provisoire »), « Ajouter au panier » ; lien « Panier (n) » ; message « Paiement simulé refusé : aucune licence n'a été créée. » au retour d'un échec | P2 |
| F6b.2 | Panier `/boutique/panier/` | `localStorage` seulement, quantité 1 à 10, retirer une ligne, total, case CGV obligatoire, « Payer » → `/api/checkout` ; erreurs affichées, panier conservé | P2 |
| F6b.3 | Paiement simulé `/boutique/paiement-demo/` | Bandeau « — prestataire simulé », montant lu par `/api/order`, e-mail, « Simuler un paiement réussi » / « Simuler un échec » ; aucun champ de carte | P2 |
| F6b.4 | Succès `/boutique/succes/` | États du contrat (en attente, payé, échec, expiré, remboursé, contesté, introuvable, lien expiré, trop de tentatives, erreur) ; licence : postes, durée, clé, « Copier », fichier `.lic` | P2 |
| F6b.5 | CGV `/cgv/` | Brouillon complet `[PROVISOIRE]`, noindex, à faire relire par un juriste ; lien « CGV » dans le pied de page | P2 |
| F6b.6 | Prévisualisation | Mention « Achat de démonstration disponible prochainement » à la place des boutons, aucun appel à `/api` | P2 |

## F7 — Contenu à venir (le site doit l'accueillir sans refonte)

- Détails techniques des produits, captures d'écran, liens de téléchargement, prix
- Version anglaise
- Actualités / blog (v2, sujets dans `docs/06-plan-marketing.md`)
- Formulaire auto-hébergé : liste de prospects et liste d'attente (v2)
- Page Carrières / « Rejoindre l'héritage » (v2)
- Logos de partenaires et témoignages **réels** (v2, uniquement avec accord écrit)
