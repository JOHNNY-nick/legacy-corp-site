# Cahier des charges — Site web Legacy Corporation

Version 1.0 — novembre 2026

## 1. Contexte

**Legacy Corporation** (Legacy Corp) est une entreprise technologique née en Afrique. Sa
vision : devenir un acteur mondial de la tech et prouver qu'il est possible de bâtir des
géants technologiques en partant du continent.

**Mot d'ordre : héritage et souveraineté numérique.** L'Afrique dépend massivement de
solutions technologiques conçues, hébergées et contrôlées en dehors du continent,
principalement aux États-Unis et en Europe. Legacy Corp veut briser cette dépendance et
laisser aux générations africaines futures un héritage : des outils, des compétences et un
état d'esprit d'émancipation qu'elles pourront faire vivre.

### Activités actuelles

| Type | Nom | Description courte |
|---|---|---|
| Logiciel | **Clean Slate** | Gestion du stockage : supprime les fichiers inutiles qui encombrent la machine et désinstalle les applications « tout-en-un », y compris les fichiers résiduels qu'une désinstallation classique laisse derrière elle. **Bêta gratuite disponible** pour Windows 10 (2004+) et 11, 64 bits (v0.1.0, 2026-11-05) : https://github.com/JOHNNY-nick/CleanSlate/releases. **Fonctionnalités confirmées par le porteur du projet le 2026-12-01** (visibles sur les captures de la galerie) : outil « Gestionnaire » (entrée du menu) et filtre des restes orphelins par niveau de confiance (Élevée / Moyenne / Faible). |
| Logiciel | **Kratos** | Transfert de fichiers confidentiel et souverain, en deux éditions : **Kratos Entreprise** (l'entreprise gère elle-même ses données, aucun tiers américain ou européen) et **Kratos Particulier** (partage entre deux particuliers ou entre les appareils d'une même personne). Kratos Entreprise **s'installe chez le client**, sur ses propres serveurs : l'entreprise possède toute l'infrastructure et la configuration (confirmé le 2026-11-30). Chiffrement de bout en bout inspiré du protocole Signal **prévu, pas encore implémenté** : toute mention reste `[PROVISOIRE]`. |
| Logiciel | **Lyrics & Vocab** | Application pour apprendre l'anglais avec ses chansons (informations du porteur du projet, 2026-11-20). Slogan officiel : « Apprends l'anglais avec tes chansons ». **Bêta gratuite** (2026-11-30), pas encore de lien de téléchargement. **Fonctionnalités confirmées par le porteur du projet le 2026-12-01** : traduction des mots, explication générée automatiquement, révisions avec niveaux de phrases Facile / Moyen / Difficile, révision rapide « mot masqué », statuts des mots Nouveau / En cours / Acquis, lien « Écouter sur YouTube » vers le morceau. Le reste des contenus (chiffres, plateformes) reste `[PROVISOIRE]` : aucune fonctionnalité inventée, aucune vraie parole de chanson affichée (droits d'auteur). |
| Service | **Cybersécurité** | Conseil, formations, tests d'intrusion (pentests), campagnes de phishing simulées. |
| Service | **Logiciels sur mesure** | Conception de logiciels sur mesure avec une surcouche de sécurité : sites web, applications web et **applications mobiles** (confirmé le 2026-11-30). |

### Perspectives (à présenter comme « à venir », jamais comme existant)

- Pôle de création de modèles d'intelligence artificielle
- Pôle de recherche en IoT et systèmes embarqués
- Pôle d'accompagnement des jeunes entrepreneurs ambitieux
- Programme jeunesse : hackathons, concours de mathématiques pour lycéens, concours de
  sciences

## 2. Objectifs du site

Première étape du plan marketing de l'entreprise.

1. **Affirmer l'identité** : une entreprise africaine ambitieuse, crédible, de niveau
   international. Le rendu 3D en verre doit dire « haut de gamme » dès la première seconde.
2. **Présenter l'offre** : trois logiciels (Clean Slate, Kratos, Lyrics & Vocab) et un
   service (cybersécurité, qui inclut le développement sur mesure sécurisé).
3. **Générer des contacts** : demandes de démo (Kratos Entreprise), demandes de devis
   (cybersécurité, sur mesure), inscriptions / téléchargements (Clean Slate, Kratos
   Particulier).
4. **Porter la vision** : héritage, souveraineté, pôles futurs, engagement jeunesse.

## 3. Cibles

| Cible | Attentes | Page clé |
|---|---|---|
| DSI, RSSI, dirigeants d'entreprises et d'administrations africaines | Confidentialité, maîtrise des données, interlocuteur local sérieux | Kratos, Cybersécurité |
| PME et startups | Sécurité accessible, outils simples | Cybersécurité, Kratos |
| Particuliers, étudiants | Outils utiles, gratuits ou abordables, faciles | Clean Slate, Kratos Particulier |
| Investisseurs, partenaires, presse | Vision, ambition, crédibilité | Accueil, Vision |
| Jeunes talents | Envie de rejoindre ou de participer | Vision |

## 4. Périmètre

### Dans le périmètre (version 1)

- Page d'accueil cinématique 3D (objet en verre : le symbole du logo Legacy)
- Page Clean Slate
- Page Kratos (Entreprise + Particulier sur la même page)
- Page Lyrics & Vocab (nature du produit et slogan connus ; autres contenus `[PROVISOIRE]`)
- Page Cybersécurité (incluant le développement sur mesure sécurisé)
- Page Vision (héritage, pôles à venir, programme jeunesse) — priorité 2
- Mentions légales et politique de confidentialité — priorité 2, obligatoires avant mise en
  ligne publique
- Formulaire de contact sur chaque page (sans serveur, par `mailto:`)
- Version responsive desktop / tablette / mobile

### Hors périmètre (version 1)

- Espace client, comptes utilisateurs, paiement en ligne
- Blog / actualités (envisageable en v2 ; sujets proposés dans `docs/06-plan-marketing.md`)
- Formulaire auto-hébergé (v2) : liste de prospects et liste d'attente, sur un serveur maîtrisé
  par Legacy Corp ; la v1 garde le `mailto:`
- Mesure d'audience : aucune en v1, par choix (options dans `docs/06-plan-marketing.md`)
- Version anglaise (prévue en v2 : l'architecture doit la rendre facile, voir cahier
  technique)
- Back-end, base de données, CMS

## 5. Contraintes

### Marque et contenu

- Ton : ambitieux, fier, précis. Jamais grandiloquent ni victimaire. On parle de
  construction, pas de revanche. Pas de jargon creux (« leader innovant », « solutions
  disruptives »).
- **Aucune donnée inventée** : ni chiffres, ni clients, ni témoignages, ni certifications,
  ni fonctionnalités non confirmées. Tout élément provisoire porte un marqueur unique,
  `[PROVISOIRE]`, affiché sur le site par une étiquette stylée « Provisoire ».
- Les détails produits (plateformes, prix, captures, fonctionnalités précises) seront
  fournis plus tard : le site doit pouvoir les accueillir sans refonte.

### Techniques

- Construit avec le skill `premium-3d-glass` (Three.js, verre réfractif temps réel).
- HTML/CSS/JS natifs, aucune dépendance externe chargée depuis Internet (cohérence avec
  le discours de souveraineté).
- Hébergement statique (n'importe quel hébergeur ; idéalement un hébergeur africain ou un
  serveur maîtrisé par Legacy Corp — décision du porteur de projet).
- **Accessibilité réseau** : une partie importante du public navigue sur mobile, avec une
  bande passante variable. Le site doit rester utilisable sur un téléphone d'entrée de
  gamme et proposer un repli quand la 3D n'est pas disponible.

## 6. Critères d'acceptation

Le site est accepté quand :

1. Les 5 pages P1 (Accueil, Clean Slate, Kratos, Lyrics & Vocab, Cybersécurité) sont en
   ligne en local et naviguent entre elles depuis le header (menu « Produits » pour les
   trois logiciels).
2. Sur chaque page, l'objet en verre apparaît, se fragmente et se recompose sans filament
   ni saut de taille ; aucun texte n'est masqué par la 3D ; les titres tiennent sur 2
   lignes.
3. La console navigateur est sans erreur ni avertissement non documenté sur Chrome, Firefox
   et Safari (ou Safari iOS). Les avertissements acceptés sont listés dans
   `docs/JOURNAL.md`, section « Avertissements documentés ». Firefox et WebKit sont testés via Playwright ; Safari réel (iPhone) reste à tester avant
   la mise en ligne.
4. Le rendu est correct en 1440 × 900, 1024 × 768 et 390 × 844.
5. Sans WebGL 2 ou avec `prefers-reduced-motion`, le contenu reste lisible et le formulaire
   fonctionne.
6. Le formulaire de chaque page ouvre la messagerie avec un objet qui identifie la page
   (ex. « [Kratos Entreprise] Demande de démo »).
7. Aucune requête réseau vers un domaine externe (vérifié dans l'onglet Réseau).
8. `docs/JOURNAL.md` liste tous les placeholders restants. Avant mise en ligne publique,
   `build_all.py --production` réussit (aucun `[PROVISOIRE]` restant, adresse e-mail réelle).
