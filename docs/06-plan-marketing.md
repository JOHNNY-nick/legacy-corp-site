# Plan marketing — hors site

Version 1.0 — 1er décembre 2026. Document de travail pour les associés de Legacy Corporation :
il ne fait pas partie du site et ne décrit aucune action déjà menée. Les noms d'organisations
cités sont des pistes à vérifier (existence, conditions, pertinence) avant toute démarche.

## 1. Ce que le site fait déjà pour le référencement

- Un `<h1>` par page, un sur-titre visible porteur de mots-clés, des titres d'onglet et des
  descriptions travaillés (160 caractères maximum).
- Un bloc de texte et une mini-FAQ sous le contact de chaque page, lisibles par les moteurs.
- Une page FAQ avec données structurées (FAQPage) et une sélection de lectures vérifiées.
- Des liens de partage simples (e-mail, LinkedIn, X, WhatsApp), sans script ni traceur.
- Aucune ressource tierce : le site est rapide et cohérent avec le discours de souveraineté.

Ce qui manque et ne se règle pas dans le code : **des liens venant d'autres sites**
(backlinks), du **contenu régulier**, et une façon de **mesurer** ce qui fonctionne.

## 2. Pistes de backlinks

Un backlink utile vient d'un site crédible qui parle du même sujet. Mieux vaut cinq liens
pertinents que cinquante annuaires sans lecteurs.

| Famille | Pistes | Ce qu'on peut y obtenir |
|---|---|---|
| Écosystèmes de startups africaines | Réseaux de hubs d'innovation (AfriLabs et ses hubs membres), programmes d'incubation et d'accélération nationaux, concours de startups | Fiche de startup, article sur un lauréat, page « membres » |
| Annuaires spécialisés | Bases de données de startups africaines (Briter Bridges), Crunchbase, annuaires nationaux d'entreprises du numérique | Fiche d'entreprise avec lien vers le site |
| Plateformes produit | Page GitHub de Clean Slate (lien vers la page Clean Slate du site), AlternativeTo (fiche Clean Slate comme alternative de désinstalleur), Product Hunt au lancement d'une version | Liens directs vers les pages produit, très ciblés |
| Médias tech | Médias tech africains (TechCabal, Techpoint Africa, Disrupt Africa, CIO Mag, Agence Ecofin, Digital Business Africa) ; tribunes signées par un fondateur sur la souveraineté numérique | Article, interview, tribune avec lien |
| Partenaires | Clients et partenaires (avec leur accord écrit), intégrateurs, hébergeurs africains | Page « références » ou « partenaires » |
| Écoles et jeunesse | Écoles d'ingénieurs et universités (offres de stage, conférences), associations de lycéens, organisateurs de hackathons et de concours de mathématiques ou de sciences | Pages partenaires, comptes rendus d'événements |
| Institutions | Événements de l'écosystème numérique (salons, forums sur la cybersécurité), agences nationales du numérique | Listes d'exposants ou d'intervenants |

Bonnes pratiques :

- Un lien vers **la page la plus pertinente** (Kratos pour un article sur le partage de
  fichiers, Cybersécurité pour un salon sécurité), pas toujours vers l'accueil.
- Jamais d'achat de liens ni d'échange de liens en masse : Google les pénalise.
- Tenir une liste partagée : site, contact, date, résultat.

## 3. Blog en v2 : cinq sujets qui créent le besoin

Principe : chaque article répond à une vraie question de nos cibles **sans parler de nos
produits** ; seul un encadré discret en fin d'article mène à la page concernée.

| # | Sujet | Mène vers |
|---|---|---|
| 1 | Où vont vraiment les fichiers que vous envoyez par e-mail ou par un service de transfert ? | Kratos |
| 2 | Pourquoi votre ordinateur se remplit même quand vous désinstallez des applications | Clean Slate |
| 3 | Phishing : les signes qui trahissent un faux e-mail, et comment entraîner une équipe à les voir | Cybersécurité |
| 4 | Apprendre une langue avec la musique : ce qui marche, ce qui ne marche pas | Lyrics & Vocab |
| 5 | Souveraineté numérique : ce que la Convention de Malabo change pour les organisations africaines | Accueil, Vision |

Chaque article cite ses sources (liens sortants vérifiés, comme la FAQ) et n'avance aucun
chiffre non sourcé. Le blog demande un gabarit de plus (la mise en page « document » de la
FAQ convient) et un rythme tenable : un article par mois vaut mieux que cinq puis plus rien.

## 4. Formulaire et listes de contacts (v2)

En v1, le formulaire passe par la messagerie du visiteur (`mailto:`) : rien n'est stocké.
En v2, un **formulaire auto-hébergé** permettrait de constituer :

- une **liste de prospects** (demandes de démo, de devis, d'audit) ;
- une **liste d'attente** (Kratos Particulier, Lyrics & Vocab, nouvelles versions de Clean Slate).

Conditions : un serveur maîtrisé par Legacy Corporation, un consentement explicite, une
durée de conservation fixée, la mise à jour de la page Confidentialité, et une protection
contre les robots sans service tiers.

## 5. Mesure d'audience

**Aujourd'hui : aucune, par choix.** La page Confidentialité l'affirme : aucun cookie, aucun
traceur, aucune mesure d'audience. Toute évolution doit d'abord modifier cette page.

| Option | Ce qu'elle mesure | Script sur le site | Effet sur la confidentialité |
|---|---|---|---|
| A. Rien | — | Non | Aucun |
| B. Google Search Console | Requêtes tapées, pages vues dans Google, clics depuis Google | Non (vérification du domaine par DNS) | Aucun côté visiteur ; données chez Google |
| C. Journaux du serveur, analysés sur place (ex. GoAccess) | Pages vues, provenance, appareils | Non | Faible ; dépend de l'hébergeur et de la durée de conservation |
| D. Outil auto-hébergé sans cookie (ex. Matomo, Umami, Plausible en auto-hébergement) | Parcours, pages, campagnes | Oui (servi par notre serveur) | À déclarer ; politique de confidentialité et en-têtes CSP à modifier |

Recommandation : **B dès la mise en ligne**. C'est la seule source qui donne les vraies
requêtes des cibles, et elle valide ou corrige l'étude de mots-clés. Ajouter **C** si
l'hébergeur le permet. Ne décider de **D** qu'avec un besoin précis, par exemple mesurer une
campagne.

**Décision à prendre par les associés.**

## 6. Calendrier proposé

1. Mise en ligne : Search Console, sitemap envoyé, fiches GitHub et annuaires.
2. Premier mois : trois démarches backlinks (un média, un écosystème, une école).
3. Trois mois : bilan des requêtes réelles (Search Console), ajustement des textes.
4. v2 : formulaire auto-hébergé, blog, version anglaise (marchés anglophones).
