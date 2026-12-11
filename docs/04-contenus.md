# Contenus du site — Legacy Corporation

Version 1.0 — novembre 2026. Textes prêts à être transposés dans `content/*.json`.

Contraintes du moteur, déjà respectées ci-dessous : titres sur **2 lignes de 18 caractères
maximum** (la 2ᵉ ligne s'affiche en gris), accroche en 2 phrases, **4 bénéfices**, **3
chiffres**. Icônes autorisées : `spark shield clock chart check people target leaf wrench
lock globe code phone star truck euro`.

Marqueur unique : **`[PROVISOIRE]`**. Il signale une information que seul le porteur du
projet peut fournir, ou une formulation plausible mais pas encore validée (fonctionnalité,
chiffre, engagement). Sur le site, il est rendu par une étiquette stylée « Provisoire ».
Un build `--production` échoue s'il en reste un seul. La nature de chaque placeholder
(à fournir / à valider) est notée dans `docs/JOURNAL.md`.

Esperluette (« Lyrics & Vocab ») : écrite telle quelle dans les briefs. Le build produit
`&amp;` dans le HTML et `%26` dans les `mailto:` ; ne jamais écrire `&amp;` à la main.

Navigation : `nav_pages` accepte des groupes `{ "label": "Produits", "items": [...] }` (un
seul niveau) ; ajouter un produit = une ligne dans `items` + un brief.

Liens provisoires : un `href` égal à `[PROVISOIRE]` mène à `#contact` et préremplit l'objet
`[<Produit>] Être prévenu de la sortie` (cahier technique §3.4).
Adresse provisoire : `contact@exemple.invalid` en développement.

Claude Code peut retoucher la formulation pour la mise en page, **pas le sens**. Toute
retouche est notée dans le journal.

---

## Commun (`content/site.json`)

```json
{
  "brand": "Legacy Corp",
  "brand_full": "Legacy Corporation",
  "email": "[PROVISOIRE]",
  "domain": "[PROVISOIRE]",
  "lang": "fr",
  "nav_pages": [
    { "label": "Accueil", "href": "" },
    { "label": "Produits", "items": [
      { "label": "Clean Slate", "href": "clean-slate/" },
      { "label": "Kratos", "href": "kratos/" },
      { "label": "Lyrics & Vocab", "href": "lyrics-vocab/" }
    ] },
    { "label": "Cybersécurité", "href": "cybersecurite/" },
    { "label": "Vision", "href": "vision/" }
  ],
  "nav_contact": "Contact",
  "loader_hint": "Chargement",
  "skip_link": "Aller au contenu",
  "footer": {
    "signature": "Conçu en Afrique, pour le monde. [PROVISOIRE]",
    "top": "Haut de page",
    "legal": "Mentions légales",
    "privacy": "Confidentialité"
  },
  "form": {
    "title": "Votre message",
    "name": "Votre nom",
    "email": "Votre e-mail",
    "company": "Organisation",
    "project": "Votre besoin",
    "optional": "optionnel",
    "name_placeholder": "Nom et prénom",
    "email_placeholder": "vous@organisation.com",
    "company_placeholder": "Entreprise, administration, école…",
    "project_placeholder": "Expliquez-nous votre besoin…",
    "note": "Votre messagerie s'ouvrira<br>avec le message prêt à envoyer.",
    "button": "Préparer mon e-mail"
  }
}
```

---

## Accueil (`content/accueil.json`) — objet : symbole Legacy

```json
{
  "title": "Legacy Corporation | Héritage et souveraineté numérique",
  "meta_description": "Legacy Corporation conçoit en Afrique des logiciels souverains et des services de cybersécurité : Clean Slate, Kratos, Lyrics & Vocab, audits et pentests.",
  "hero": {
    "title": ["Bâtir l'héritage", "numérique africain"],
    "lead": "Legacy Corporation est une entreprise tech qui crée des solutions inédites pour améliorer votre vie numérique. Nous vous accompagnons aussi pour concrétiser vos idées, avec des sites, des applications et des logiciels sur mesure, et pour garder la souveraineté de vos données.",
    "cta": { "label": "Découvrir nos solutions", "href": "#slide-3" }
  },
  "about": {
    "title": ["Notre héritage :", "l'émancipation"],
    "text": "L'Afrique utilise chaque jour des technologies conçues, hébergées et contrôlées ailleurs. Legacy Corp existe pour changer ce rapport : des outils pensés ici, des données qui restent entre les mains de ceux à qui elles appartiennent. Chaque produit que nous livrons est une pierre de l'héritage que nous laisserons aux générations qui viennent."
  },
  "benefits": {
    "title": ["Ce que nous", "construisons"],
    "items": [
      { "icon": "lock",   "text": "Kratos : le partage de fichiers où vos données restent chez vous.", "href": "kratos/" },
      { "icon": "spark",  "text": "Clean Slate : un stockage propre, des applications désinstallées sans aucune trace.", "href": "clean-slate/" },
      { "icon": "star",   "text": "Lyrics & Vocab : apprendre l'anglais avec ses chansons.", "href": "lyrics-vocab/" },
      { "icon": "code",   "text": "Sur mesure : sites, applications et logiciels sécurisés.", "href": "sur-mesure/" },
      { "icon": "shield", "text": "Cybersécurité : pentests, phishing simulé, formations.", "href": "cybersecurite/" }
    ]
  },
  "results": {
    "title": ["Nos", "engagements"],
    "lead": ""
  },
  "figures": [
    { "value": 100, "suffix": " %", "label": "de vos données<br>sous votre contrôle" },
    { "value": 100, "suffix": " %",  "label": "confort<br>numérique" },
    { "value": 3,   "suffix": "",    "label": "logiciels signés Legacy,<br>ainsi que d'autres bangers à venir." }
  ],
  "contact": {
    "title": ["Construisons", "ensemble."],
    "lead": "Un projet, un besoin de sécurité, une envie de partenariat ?<br>Écrivez-nous.",
    "subject": "[Legacy Corp] Prise de contact"
  }
}
```

Note (phase 05) : `palette` et `frame` (cadrage de l'objet en paysage) sont réglés dans `content/accueil.json`, hors de ce brief textuel.

Note : si « numérique africain » (18 caractères) passe sur 3 lignes en mobile, le titre du
hero devient `["L'Afrique bâtit", "son héritage tech"]`.

Note : le chiffre « 0 » s'anime de 0 à 0. Si l'effet est jugé plat en QA, le remplacer par
`{ "value": 4, "suffix": "", "label": "pôles d'avenir<br>en préparation" }`.

---

## Clean Slate (`content/clean-slate.json`) — objet : `spark` ou ardoise

Chapitre 4 (2026-12-01) : **captures à la place des chiffres** : « Clean Slate / en images », « Quelques écrans de la bêta de Clean Slate Community. » (les 3 chiffres provisoires et leur accroche sont retirés).

**Fonctionnalités confirmées par le porteur du projet (2026-12-01)**, visibles sur les captures de
la galerie : outil « Gestionnaire » (entrée du menu) ; filtre des restes orphelins par niveau de
confiance (Toutes, Élevée, Moyenne, Faible). Elles peuvent être affirmées sur le site.

> **Bêta gratuite disponible** (porteur du projet, 2026-11-30). Téléchargement : page des
> releases GitHub, lien sortant `rel="noopener"`, même onglet. Relevé sur cette page le
> 2026-11-30 : une seule version, **0.1.0 bêta** (`v0.1.0-beta`, 5 novembre 2026), un seul
> fichier, `CleanSlate-0.1.0-beta-setup.exe` → **Windows uniquement** ; configuration requise
> indiquée : Windows 10 (version 2004 ou plus récente) ou Windows 11, 64 bits, droits
> administrateur. Les notes de version précisent aussi : aucune donnée envoyée sur Internet,
> confirmation demandée avant toute suppression, quarantaine restaurable 30 jours (mode
> « Sûr »), installeur non signé (avertissements SmartScreen attendus). Ces points peuvent
> servir au bloc de texte et à la FAQ (phase 09b), en citant les notes de version.

```json
{
  "title": "Clean Slate — Libérez votre stockage | Legacy Corporation",
  "meta_description": "Clean Slate supprime les fichiers inutiles qui encombrent votre machine et désinstalle vos applications sans laisser de fichiers résiduels.",
  "hero": {
    "title": ["Votre stockage,", "enfin propre."],
    "lead": "Clean Slate repère les fichiers inutiles qui encombrent votre machine et vous aide à les supprimer. Il désinstalle aussi vos applications en entier, sans laisser de traces derrière elles.",
    "cta": { "label": "Télécharger Clean Slate", "note": "Bêta gratuite", "href": "https://github.com/JOHNNY-nick/CleanSlate/releases" },
    "cta_hint": "Pour Windows 10 (version 2004 ou plus récente) et Windows 11, 64 bits."
  },
  "about": {
    "title": ["Désinstaller,", "vraiment."],
    "text": "Quand on désinstalle une application, une partie d'elle reste souvent sur la machine : caches, journaux, préférences, dossiers oubliés. Avec le temps, ces restes s'accumulent et grignotent votre espace. Clean Slate retrouve ces fichiers et vous rend votre stockage, en un seul outil."
  },
  "benefits": {
    "title": ["Tout-en-un,", "sans détour"],
    "items": [
      { "icon": "chart",  "text": "Une vue claire de ce qui occupe votre espace de stockage." },
      { "icon": "check",  "text": "Les fichiers inutiles repérés et supprimés en quelques clics." },
      { "icon": "wrench", "text": "Des désinstallations complètes, fichiers résiduels compris." },
      { "icon": "lock",   "text": "Aucune suppression sans votre accord." }
    ]
  },
  "results": {
    "title": ["Plus d'espace,", "moins de bruit"],
    "lead": "Chiffres à remplacer par des mesures réelles. [PROVISOIRE]"
  },
  "figures": [
    { "value": 12, "suffix": " Go",  "label": "libérés en moyenne<br>[PROVISOIRE]" },
    { "value": 3,  "suffix": " min", "label": "pour une analyse<br>complète [PROVISOIRE]" },
    { "value": 0,  "suffix": "",     "label": "fichier résiduel<br>après désinstallation [PROVISOIRE]" }
  ],
  "contact": {
    "title": ["Faites", "table rase."],
    "lead": "Une question, un retour, envie d'être prévenu des nouvelles versions ?<br>Écrivez-nous.",
    "subject": "[Clean Slate] Téléchargement / question"
  }
}
```

---

## Kratos (`content/kratos.json`) — objet : double flèche / « K » ou `arrow-diagonal`

Chapitre 4 (2026-12-01) : **maquettes à la place des chiffres** : « Kratos / en aperçu », « Maquettes de conception de Kratos Entreprise et Particulier, en attendant les captures du logiciel. » (les chiffres 100 % / 0 / 2 sont retirés).

```json
{
  "title": "Kratos — Partage de fichiers souverain | Legacy Corporation",
  "meta_description": "Kratos est un logiciel de transfert de fichiers confidentiel. Kratos Entreprise : vos données restent chez vous. Kratos Particulier : partagez entre proches et entre vos appareils.",
  "hero": {
    "title": ["Vos données.", "Vos règles."],
    "lead": "Kratos est un logiciel de partage de fichiers ultra sécurisé, qui défend la souveraineté et la confidentialité de vos données. Il existe en deux éditions : Kratos Entreprise et Kratos Particulier.",
    "cta": { "label": "Demander une démo", "href": "#contact" },
    "cta_secondary": { "label": "Kratos Particulier", "href": "[PROVISOIRE]" }
  },
  "about": {
    "title": ["Deux éditions,", "un même principe"],
    "text": "Kratos Entreprise est pensé pour les PME et les grandes entreprises : il assure un partage de fichiers sécurisé et professionnel au sein de l'organisation, ainsi que la confidentialité et la souveraineté de ses données. Kratos Particulier permet de transférer des fichiers entre deux personnes, ou entre deux appareils d'un même utilisateur."
  },
  "benefits": {
    "title": ["Confidentiel", "par conception"],
    "items": [
      { "icon": "lock",   "text": "Kratos Entreprise : architecture client-serveur et chiffrement fondé sur le protocole Signal. [PROVISOIRE]" },
      { "icon": "people", "text": "Kratos Particulier : architecture pair-à-pair (peer-to-peer), d'un appareil à l'autre." },
      { "icon": "globe",  "text": "Avec Kratos Entreprise, vos données restent sur votre infrastructure, là où vous la choisissez." },
      { "icon": "shield", "text": "Avec Kratos Entreprise, vos fichiers ne transitent que par vos propres serveurs. [PROVISOIRE]" }
    ]
  },
  "results": {
    "title": ["La souveraineté", "en trois points"],
    "lead": ""
  },
  "figures": [
    { "value": 100, "suffix": " %", "label": "de vos données<br>chez vous" },
    { "value": 0,   "suffix": "",   "label": "serveur tiers<br>dans la boucle" },
    { "value": 2,   "suffix": "",   "label": "éditions : Entreprise<br>et Particulier" }
  ],
  "contact": {
    "title": ["Reprenez la main", "sur vos données."],
    "lead": "Une démo de Kratos Entreprise, une question sur Kratos Particulier ?<br>Écrivez-nous.",
    "subject": "[Kratos] Demande",
    "edition_select": [
      { "label": "Entreprise — démo", "subject": "[Kratos Entreprise] Demande de démo" },
      { "label": "Particulier — question", "subject": "[Kratos Particulier] Question" }
    ]
  }
}
```

---

## Lyrics & Vocab (`content/lyrics-vocab.json`) — objet : silhouette du micro (phase 07b)

Chapitre 4 (2026-12-01) : **captures à la place des chiffres** : « Lyrics & Vocab / en images », « Quelques écrans de l'application, avec un jeu de mots de démonstration. » (les chiffres provisoires et leur accroche sont retirés).

**Informations réelles (2026-11-20)** : application pour apprendre l'anglais avec ses
chansons ; slogan officiel « Apprends l'anglais avec tes chansons », **gardé tel quel** comme
signature du produit, affiché sous le badge du hero (décision du 2026-11-20 ; le reste de
la page vouvoie) ;
logo `brand/lyrics-vocab-icon.svg` ; le nom s'écrit en Space Grotesk sur le site (la police
Bricolage Grotesque du logotype n'est pas chargée). Textes réécrits en phase 07b (ci-dessous) : seuls le nom, le slogan et « apprendre l'anglais
avec ses chansons » sont affirmés ; tout le reste reste `[PROVISOIRE]`. Interdits :
inventer une fonctionnalité, afficher une vraie parole de chanson (droits d'auteur).

**Fonctionnalités confirmées par le porteur du projet (2026-12-01)**, visibles sur les captures de
la galerie : traduction des mots ; explication générée automatiquement ; révisions du jour avec
niveaux de phrases Facile / Moyen / Difficile ; révision rapide « retrouver le mot masqué » ;
statuts des mots Nouveau / En cours / Acquis ; lien « Écouter sur YouTube » vers le morceau d'où
vient l'extrait. Elles peuvent désormais être affirmées sur le site (les textes de la page
restent à réécrire avec elles, hors mini-phase « galerie »).

Ancienne note (avant ces informations) : description du produit **à fournir** par le porteur du projet. Tous les textes sont
`[PROVISOIRE]` et neutres ; les titres, neutres eux aussi, ne portent pas le marqueur (ils
n'affirment rien et la pastille casserait le découpage en 2 lignes). Le titre et la
description de la page (`title`, `meta_description`) ne peuvent pas porter le marqueur
(attributs) : ils restent factuels (« un logiciel de Legacy Corporation ») et seront
réécrits avec la description. Le CTA et le contact suivent le modèle de Clean Slate.

```json
{
  "title": "Lyrics & Vocab | Legacy Corporation",
  "meta_description": "Lyrics & Vocab, l'application de Legacy Corporation pour apprendre l'anglais avec ses chansons.",
  "hero": {
    "badge": {
      "logo": "brand/lyrics-vocab-icon.svg",
      "label": "Lyrics & Vocab",
      "tagline": "Apprends l'anglais avec tes chansons"
    },
    "title": [
      "L'anglais,",
      "en chansons."
    ],
    "lead": "Lyrics & Vocab est une application pour apprendre l'anglais avec ses chansons. Sa présentation complète arrive bientôt. [PROVISOIRE]",
    "cta": {
      "label": "Être prévenu de la sortie",
      "href": "[PROVISOIRE]",
      "product": "Lyrics & Vocab"
    }
  },
  "about": {
    "title": [
      "L'anglais avec",
      "vos chansons"
    ],
    "text": "Description détaillée de l'application à fournir par Legacy Corporation. [PROVISOIRE]"
  },
  "benefits": {
    "title": [
      "Fonctionnalités",
      "à venir"
    ],
    "items": [
      {
        "icon": "star",
        "text": "Première fonctionnalité à préciser. [PROVISOIRE]"
      },
      {
        "icon": "spark",
        "text": "Deuxième fonctionnalité à préciser. [PROVISOIRE]"
      },
      {
        "icon": "check",
        "text": "Troisième fonctionnalité à préciser. [PROVISOIRE]"
      },
      {
        "icon": "target",
        "text": "Quatrième fonctionnalité à préciser. [PROVISOIRE]"
      }
    ]
  },
  "results": {
    "title": [
      "Chiffres clés",
      "à venir"
    ],
    "lead": "Chiffres à fournir par Legacy Corporation. [PROVISOIRE]"
  },
  "figures": [
    {
      "value": 0,
      "suffix": "",
      "label": "chiffre<br>à fournir [PROVISOIRE]"
    },
    {
      "value": 0,
      "suffix": "",
      "label": "chiffre<br>à fournir [PROVISOIRE]"
    },
    {
      "value": 0,
      "suffix": "",
      "label": "chiffre<br>à fournir [PROVISOIRE]"
    }
  ],
  "contact": {
    "title": [
      "Être prévenu",
      "de la sortie."
    ],
    "lead": "Une question sur Lyrics & Vocab, envie d'être prévenu de sa sortie ?<br>Écrivez-nous. [PROVISOIRE]",
    "subject": "[Lyrics & Vocab] Question"
  }
}
```

---

## Cybersécurité (`content/cybersecurite.json`) — objet : bouclier en éclats (`brand/cybersecurite-symbol-glass.svg`)

```json
{
  "title": "Cybersécurité — Pentest, phishing, formation | Legacy Corporation",
  "meta_description": "Tests d'intrusion, campagnes de phishing simulées, formations et logiciels sur mesure sécurisés : Legacy Corporation renforce la sécurité des organisations africaines.",
  "hero": {
    "title": ["Vos failles,", "avant les autres."],
    "lead": "Nous testons vos systèmes comme le ferait un attaquant, puis nous vous aidons à les renforcer. Tests d'intrusion, phishing simulé, formation de vos équipes : la sécurité se construit avec méthode.",
    "cta": { "label": "Demander un audit", "href": "#contact" }
  },
  "about": {
    "title": ["Penser comme", "un attaquant"],
    "text": "Une défense ne vaut que si elle a été éprouvée. Nous menons des tests offensifs encadrés, mesurons la vigilance de vos équipes face au phishing, puis transformons chaque constat en plan d'action concret. Et quand vous avez besoin d'un logiciel, nous le concevons avec la sécurité intégrée dès le départ."
  },
  "benefits": {
    "title": ["Quatre façons", "de vous protéger"],
    "items": [
      { "icon": "target", "text": "Tests d'intrusion sur vos applications, réseaux et systèmes." },
      { "icon": "people", "text": "Campagnes de phishing simulées pour mesurer et entraîner vos équipes." },
      { "icon": "check",  "text": "Formations en cybersécurité adaptées à chaque niveau." },
      { "icon": "code",   "text": "Logiciels sur mesure, conçus avec une surcouche de sécurité." }
    ]
  },
  "results": {
    "title": ["Des résultats", "mesurables"],
    "lead": "Chiffres à remplacer par vos données réelles. [PROVISOIRE]"
  },
  "figures": [
    { "value": 48, "suffix": " h", "label": "pour un premier<br>rapport [PROVISOIRE]" },
    { "value": 60, "suffix": " %", "label": "de clics phishing en moins<br>après formation [PROVISOIRE]" },
    { "value": 100, "suffix": " %", "label": "des failles critiques<br>documentées [PROVISOIRE]" }
  ],
  "contact": {
    "title": ["Parlons de", "votre sécurité."],
    "lead": "Décrivez votre contexte, nous revenons vers vous rapidement.",
    "notice": "Ne décrivez pas de vulnérabilité sensible par e-mail : nous conviendrons d'un canal sécurisé.",
    "subject": "[Cybersécurité]",
    "need_select": ["Test d'intrusion", "Campagne de phishing", "Formation", "Logiciel sur mesure", "Autre"]
  }
}
```

---

## Développement logiciel, ex-« Sur mesure » (`content/sur-mesure.json`, adresse `/sur-mesure/` conservée) — objet : accolades et barre oblique `{ / }` (`brand/surmesure-symbol-glass.svg`)

Page ajoutée le 2026-11-21 à la demande du porteur du projet (conception de sites et applications avec une surcouche de sécurité). Textes rédigés à partir du cahier des charges ; ce qui n'est pas confirmé porte `[PROVISOIRE]`.

```json
{
  "title": "Développement logiciel — Sites et applications sécurisés | Legacy Corporation",
  "meta_description": "Legacy Corporation conçoit vos sites web, applications et logiciels sur mesure, avec une surcouche de sécurité intégrée dès la conception.",
  "shape": "brand/surmesure-symbol-glass.svg",
  "fragments": 3,
  "palette": ["#d97706", "#b45309", "#22d3ee", "#7c2d12", "#0891b2"],
  "frame": { "x": [-1.7, 1.5, -1.6, -1.4], "radius": 0.6, "portrait_radius": 1.6 },
  "glass_paint": { "strength": 0.5, "glow": 0.22, "parts": [
    { "at": [0.165, 0.25], "colors": ["#ffc21a", "#b45309"], "dir": [0.35, 1] },
    { "at": [0.5, 0.5],    "colors": ["#5eeaff", "#0e7490"], "dir": [0.35, 1] },
    { "at": [0.835, 0.25], "colors": ["#ffc21a", "#b45309"], "dir": [0.35, 1] }
  ] },
  "hero": {
    "title": ["Votre code,", "sous bonne garde."],
    "lead": "Sites web, applications, logiciels : nous concevons vos outils sur mesure, avec une surcouche de sécurité intégrée dès la première ligne de code.",
    "cta": { "label": "Parler de mon projet", "href": "#contact" }
  },
  "about": {
    "title": ["La sécurité", "dès la conception"],
    "text": "Trop souvent, la sécurité arrive après coup, quand le produit est déjà en ligne. Chez Legacy Corporation, elle fait partie du projet dès le départ : chaque site, chaque application, chaque logiciel que nous concevons est pensé pour résister aux attaques. Notre méthode détaillée sera présentée ici. [PROVISOIRE]"
  },
  "benefits": {
    "title": ["Du besoin", "à la mise en ligne"],
    "items": [
      { "icon": "code",   "text": "Sites web conçus sur mesure, à votre image." },
      { "icon": "phone",  "text": "Applications et logiciels adaptés à vos usages." },
      { "icon": "shield", "text": "Une surcouche de sécurité intégrée dès la conception." },
      { "icon": "target", "text": "Des tests d'intrusion menés par notre équipe cybersécurité avant la mise en ligne. [PROVISOIRE]", "href": "cybersecurite/" }
    ]
  },
  "results": {
    "title": ["Nos", "engagements"],
    "lead": "Engagements à confirmer par Legacy Corporation. [PROVISOIRE]"
  },
  "figures": [
    { "value": 100, "suffix": " %", "label": "du code testé<br>avant la mise en ligne [PROVISOIRE]" },
    { "value": 0,   "suffix": "",   "label": "traqueur tiers<br>ajouté sans votre accord [PROVISOIRE]" },
    { "value": 1,   "suffix": "",   "label": "interlocuteur unique<br>du début à la fin [PROVISOIRE]" }
  ],
  "contact": {
    "title": ["Parlons de", "votre projet."],
    "lead": "Décrivez votre besoin, nous revenons vers vous rapidement.",
    "subject": "[Développement logiciel]",
    "select_label": "Besoin",
    "need_select": ["Site web", "Application mobile", "Logiciel métier", "Refonte sécurisée", "Autre"]
  }
}
```

---

## Qui sommes-nous (`content/qui-sommes-nous.json`) — page éditoriale

Contenu **fictif** pour l'instant, chaque élément marqué `[PROVISOIRE]` : accroche, noms, rôles,
présentations des deux fondateurs. Titre « Deux fondateurs, / une même vision » ; mission = texte
« Notre héritage : l'émancipation » de l'accueil (validé ; « souveraineté » remplacé par « émancipation » le 2026-11-22) ; contact « Écrire aux fondateurs ».
À fournir : photos, noms, rôles et présentations réels.

## Vision (`content/vision.json`) — page éditoriale « manifeste » (2026-12-01) — P2

> 2026-12-01 : `template: editorial`, `layout: manifeste` ; plus de forme en verre. Ajouts :
> `hero.highlight` ["héritage", "demain"], `results.formats` ["Hackathons", "Concours de
> mathématiques", "Concours de sciences"] (repris du texte de `results.lead`), `background`.
> FAQ « Comment participer au programme jeunesse ? » : « écrivez-nous à l'adresse
> ci-dessous » (il n'y a plus de formulaire). Le JSON ci-dessous est l'état de la phase 09.

> Phase 09 (2026-12-01) : pastille « Bientôt » sur les 4 pôles (clé `soon`) ; 3ᵉ chiffre
> « 54 pays africains, un même horizon » (fait exact, sans marqueur) à la place de « 1 ambition » ;
> « 3 formats prévus pour la jeunesse ». Accueil, chapitre 2 : lien « Notre vision → » (`about.link`).

```json
{
  "title": "Vision — Un héritage numérique pour l'Afrique | Legacy Corporation",
  "meta_description": "La vision de Legacy Corporation : souveraineté numérique, pôles IA et IoT, accompagnement des jeunes entrepreneurs, hackathons et concours pour les lycéens.",
  "hero": {
    "title": ["Un héritage", "pour demain"],
    "lead": "Legacy Corporation veut prouver qu'un géant de la tech peut naître en Afrique. Notre ambition se mesure à ce que nous transmettrons."
  },
  "about": {
    "title": ["Ne plus dépendre,", "construire"],
    "text": "Nos données, nos communications et nos outils de travail dépendent aujourd'hui d'acteurs lointains. La souveraineté numérique n'est pas un repli : c'est la capacité de choisir. Nous voulons que les générations suivantes héritent de cette capacité, et de l'envie de la faire grandir."
  },
  "benefits": {
    "title": ["Nos pôles", "à venir"],
    "items": [
      { "icon": "spark",  "soon": true, "text": "Un pôle de création de modèles d'intelligence artificielle." },
      { "icon": "wrench", "soon": true, "text": "Un pôle de recherche en IoT et systèmes embarqués." },
      { "icon": "target", "soon": true, "text": "L'accompagnement des jeunes entrepreneurs ambitieux." },
      { "icon": "people", "soon": true, "text": "Un programme jeunesse : hackathons et concours." }
    ]
  },
  "results": {
    "title": ["La jeunesse", "au premier plan"],
    "lead": "Hackathons, concours de mathématiques pour les lycéens, concours de sciences : nous voulons révéler les talents tôt. [PROVISOIRE]"
  },
  "figures": [
    { "value": 4, "suffix": "", "label": "pôles d'avenir<br>en préparation" },
    { "value": 3,  "suffix": "", "label": "formats prévus pour la jeunesse :<br>hackathons, maths, sciences" },
    { "value": 54, "suffix": "", "label": "pays africains,<br>un même horizon" }
  ],
  "contact": {
    "title": ["Rejoignez", "l'héritage."],
    "lead": "École, entreprise, institution, talent : construisons ensemble.<br>Écrivez-nous.",
    "subject": "[Vision] Partenariat / programme jeunesse"
  }
}
```

---

## Pages légales (`content/mentions-legales.json`, `content/confidentialite.json`) — sans 3D — P2

Gabarit `engine/editorial.html`, mise en page `document` (phase 09). Les textes sont dans les
fichiers de contenu ; chaque information à fournir est `[PROVISOIRE]`, loi applicable comprise.

- **Mentions légales** : éditeur (raison sociale, forme, capital, siège, immatriculation,
  identifiant fiscal), directeur de la publication, hébergeur, conception (Space Grotesk, OFL ;
  Three.js, MIT ; aucune ressource tierce), propriété intellectuelle `[PROVISOIRE]`, liens
  sortants, droit applicable `[PROVISOIRE]`.
- **Confidentialité** : « En bref » (aucun cookie, traceur, mesure d'audience, stockage navigateur
  ni ressource tierce : **vérifié le 2026-12-01** dans `dist/` et au chargement, à revérifier avant
  la mise en ligne), responsable du traitement, formulaire (rien n'est envoyé au site ; durée de
  conservation `[PROVISOIRE]`), journaux de l'hébergeur `[PROVISOIRE]`, liens sortants (dont
  GitHub pour Clean Slate), droits des personnes, loi et autorité compétentes `[PROVISOIRE]`.

---

## Référencement et blocs de texte (phase 09b, 2026-12-01)

Les textes sont dans les fichiers `content/` (clés `title`, `meta_description`, `hero.kicker`,
`hero.lead`, `more`) et dans `content/faq.json` ; ils font foi.

| Page | Titre d'onglet | Sur-titre |
|---|---|---|
| Accueil | Legacy Corporation \| Tech africaine et souveraineté numérique | Entreprise tech africaine |
| Kratos | Kratos, partage de fichiers sécurisé \| Legacy Corporation | Partage de fichiers sécurisé |
| Clean Slate | Clean Slate : désinstaller sans fichiers résiduels \| Legacy Corporation | Logiciel de nettoyage pour Windows |
| Lyrics & Vocab | Lyrics & Vocab : l'anglais avec vos chansons \| Legacy Corporation | Application pour apprendre l'anglais |
| Cybersécurité | Test d'intrusion, audit et phishing simulé \| Legacy Corporation | Cybersécurité en Afrique |
| Développement logiciel | Développement logiciel sur mesure et sécurisé \| Legacy Corporation | Développement sur mesure |
| Vision | (inchangé) | Souveraineté numérique africaine |
| FAQ | FAQ et ressources sur la souveraineté numérique \| Legacy Corporation | (page éditoriale) |

Écarts avec le tableau validé le 2026-11-30 : description de Lyrics & Vocab « … est en bêta
gratuite » (au lieu de « arrive bientôt ») ; description de Développement logiciel sans « testée
par notre équipe cybersécurité avant la mise en ligne » (bénéfice encore `[PROVISOIRE]`, impossible
à affirmer dans une balise). Accroches retouchées : Clean Slate (« désinstaller complètement »),
Cybersécurité (« audit de sécurité »).

Kratos (2026-12-01) : « Avec Kratos Entreprise, vos données restent sur votre infrastructure, là
où vous la choisissez. » (sans marqueur) ; « Avec Kratos Entreprise, vos fichiers ne transitent que
par vos propres serveurs. [PROVISOIRE] » ; chiffrement fondé sur le protocole Signal `[PROVISOIRE]`.

---

## Phase 10b — Boutique, Livraison et accès, témoignages, hébergeur (validé le 2026-12-01)

Textes validés par le porteur du projet le 2026-12-01, puis ajustés aux décisions du même jour :
Lyrics & Vocab **sur invitation** ; Clean Slate en **open core** (Community gratuit, MIT, sans
licence ; Pro payant par poste, pas encore sorti ; `docs/07`) ; Kratos **pas encore disponible** à
l'achat ; hébergement final sur **Cloudflare**. Les textes construits sont dans `content/boutique.json`,
`content/livraison.json`, `content/vision.json` (FAQ), `content/confidentialite.json`,
`content/mentions-legales.json` et les blocs `more.testimonials` des pages produit.

### Menu
« Produits » devient **« Boutique »** : Toute la boutique (`boutique/`), Kratos, Clean Slate,
Lyrics & Vocab. Cybersécurité et Développement logiciel restent des liens directs. Pied de page :
« Livraison et accès », avec les pages légales. **Vision** devient **« Vision & FAQ »** et l'entrée
« FAQ » séparée est retirée du menu, du menu mobile et du pied de page (2026-12-01) : la FAQ reste
dans la page Vision (`#faq`). **2026-12-02 : la FAQ est de nouveau une page à part (`content/faq.json`, `/faq/`), retirée de la page Vision ; textes inchangés.** Le bloc « Questions fréquentes sur notre vision » de la page Vision est aussi retiré ; ses 3 questions (« Ces pôles existent-ils déjà ? », « Comment participer au programme jeunesse ? », « Pourquoi « 54 pays » ? ») sont dans `/faq/`, section « Notre vision », mêmes textes.

### Boutique (`content/boutique.json`)
- Onglet : « Boutique | Legacy Corporation » ; description : « Logiciels souverains, cybersécurité
  et développement sur mesure : toutes les offres de Legacy Corporation, conçues en Afrique. »
- Bandeau : « Mode démonstration : aucun paiement réel ».
- Sur-titre « Boutique » ; titre « Nos logiciels, / nos services » ; accroche : « Logiciels,
  cybersécurité, développement sur mesure : toutes nos offres au même endroit. Le paiement en ligne
  n'est pas encore ouvert : chaque offre se télécharge, s'obtient sur invitation ou se prépare avec
  nous. »
- **Logiciels** (« Des logiciels conçus en Afrique, qui gardent vos données sous votre contrôle. ») :
  Kratos (« Pas encore disponible ») ; Clean Slate Community (« Gratuit et open source (MIT) »,
  « Nettoyage du stockage et désinstallation complète, pour Windows. Sans licence à saisir. ») ;
  Clean Slate Pro (« Pas encore sorti », « Le module avancé de Clean Slate, vendu par poste. Prix
  indicatifs : aucun achat possible pour l'instant. », prix lus dans `api/_data/catalogue.json`,
  chacun avec « Provisoire ») ; Lyrics & Vocab (« Sur invitation », lien « Demander une
  invitation »).
- **Cybersécurité** : « Audits et tests d'intrusion », « Sur devis ». **Développement sur mesure** :
  « Sites, applications et logiciels », « Sur devis ». Aucun bouton d'achat (panier et paiement
  dans une phase à part).

### Livraison et accès (`content/livraison.json`), récrite selon `docs/07`
- Accroche : « Rien n'est envoyé par la poste : nos logiciels se téléchargent ou s'installent chez
  vous, nos services se planifient avec vous. »
- **Clean Slate Community** : téléchargement libre (page des versions sur GitHub), gratuit et open
  source (MIT), aucune licence à saisir, le logiciel n'envoie aucune donnée.
- **Clean Slate Pro** : pas encore sorti ; une fois disponible, licence affichée dès l'achat et
  envoyée par e-mail, activée dans le logiciel sur chaque poste ; rien par la poste.
- **Kratos Entreprise** : pas encore disponible à l'achat ; s'installe sur les serveurs de
  l'organisation.
- **Lyrics & Vocab** : accessible sur invitation, demande depuis sa page.
- **Services de cybersécurité** : devis, puis intervention planifiée.
- **Délais** : « à préciser. [PROVISOIRE] ». Contact : objet « [Legacy Corp] Livraison et accès ».

### Lyrics & Vocab : sur invitation
Bouton du hero « Demander une invitation » (vers le formulaire, objet « [Lyrics & Vocab] Demande
d'invitation ») ; contact « Demander / une invitation. », « Lyrics & Vocab est accessible sur
invitation. Écrivez-nous pour demander la vôtre, ou pour toute question. » ; description : « … est
accessible sur invitation. » ; FAQ « Comment accéder à Lyrics & Vocab ? » et, dans la FAQ du site,
« Comment obtenir une invitation ? ». Plus aucune mention de « bêta gratuite » pour Lyrics & Vocab.

### Lyrics & Vocab : « Bientôt disponible » (2026-12-02, remplace le bouton de téléchargement)
L'APK actuel ne sera pas publié : il dépend du serveur privé. Bouton principal « Bientôt disponible » +
mention « Android », non cliquable, sans `[PROVISOIRE]`. « Demander le code d'invitation », le lien iPhone et
la mention « Bêta sur invitation… » ne changent pas. La page de remerciement ci-dessous reste préparée,
inactive et liée nulle part (pour une future version autonome).

### Parcours d'achat de démonstration (2026-12-02)
- Carte Clean Slate, Pro : légende « Nombre de postes », bouton « Ajouter au panier », retour « Ajouté au
  panier : 3 postes. Voir le panier » ; note « Clean Slate Pro n'est pas encore sorti : achat de
  démonstration, aucun paiement réel. » ; lien « Panier (n) ».
- Panier : « Votre / panier » ; « Vérifiez votre commande, acceptez les conditions générales de vente, puis
  passez au paiement de démonstration. » ; « Récapitulatif » ; « J'accepte les conditions générales de
  vente. » ; « Payer » ; vide : « Votre panier est vide. Retour à la boutique » ; « Votre panier reste dans
  ce navigateur (aucun cookie) : ce qui est enregistré. »
- Paiement simulé : bandeau « Mode démonstration : aucun paiement réel — prestataire simulé » ; « Paiement
  / simulé » ; « Cette page tient la place de celle du prestataire de paiement pendant la démonstration.
  Aucune carte n'est demandée et aucun paiement n'a lieu : choisissez l'issue du paiement. » ; « Montant à
  payer » ; « E-mail (destinataire de la licence) » ; « Simuler un paiement réussi », « Simuler un échec ».
- Succès : « Votre / commande » ; « Votre licence s'affiche ici dès que le paiement est confirmé. Activez-la
  ensuite dans Clean Slate Pro, sur chaque poste. » ; messages d'état repris mot pour mot du contrat
  (`docs/JOURNAL-licences.md`, point 13) ; « Copier », « Télécharger le fichier .lic ».
- Prévisualisation : « Achat de démonstration disponible prochainement ».
- CGV (`content/cgv.json`) : 12 sections, chacune `[PROVISOIRE]`, **à faire relire par un juriste**.
- Confidentialité : sections « Panier de la boutique » et « Achat et activation de Clean Slate Pro »
  (point 16) ; « En bref » corrigé (le panier est la seule donnée enregistrée dans le navigateur).

### Navigation et Boutique (2026-12-02)
- Menu : « Accueil », « Boutique », « Qui sommes-nous », « Vision », « FAQ ».
- Cartes de la Boutique (textes repris des fiches validées en 10b) :
  - **Kratos** — « Partage de fichiers sécurisé. Kratos Entreprise s'installe sur vos serveurs. » ;
    « Pas encore disponible » ; « Découvrir Kratos ».
  - **Clean Slate** — « Nettoyage du stockage et désinstallation complète, pour Windows. » ; Community :
    « Gratuit et open source » ; Pro : « Pas encore sorti » + 3 prix ; « Prix indicatifs : aucun achat
    possible pour l'instant. » ; « Découvrir Clean Slate ».
  - **Lyrics & Vocab** — « Apprendre l'anglais avec ses chansons. » ; « Sur invitation » ; « Découvrir
    Lyrics & Vocab ».
  - **Cybersécurité** — « Tests d'intrusion, audit de sécurité, phishing simulé, formation de vos
    équipes. » ; « Sur devis » ; « Découvrir nos services ».
  - **Développement web et logiciel** — « Sites web, applications et logiciels sur mesure, sécurisés dès
    la conception. » ; « Sur devis » ; « Parler de mon projet ».

### Lyrics & Vocab : téléchargement Android, code d'invitation, iPhone (2026-12-02)
Hero, remplace « Demander une invitation » :
- bouton principal « Télécharger l'application », mention « Android », lien `[PROVISOIRE]` → formulaire,
  objet « [Lyrics & Vocab] Téléchargement Android » (la release GitHub n'existe pas encore) ;
- bouton secondaire « Demander le code d'invitation » : `mailto:` direct, objet « [Lyrics & Vocab]
  Demande de code d'invitation » ;
- sous les boutons : « Bêta sur invitation : l'application nécessite un code, et sa disponibilité est
  limitée. » puis « Sur iPhone : ouvrir la version web. » (lien
  https://johnny-nick.github.io/lyrics-vocab/, vérifié le 2026-12-02, même onglet, `rel="noopener"`).

Page de remerciement `content/lyrics-vocab-telechargement.json` (`/lyrics-vocab-telechargement/`,
`noindex`, hors menu et hors sitemap, sans bloc de partage) : « Merci, votre / téléchargement a démarré » ;
fichier `LyricsVocab.apk`, version, taille, SHA-256 et version minimale d'Android `[PROVISOIRE]` ;
installation hors Play Store en 5 étapes (d'après le README du dépôt : ouvrir le fichier, autoriser
l'installation depuis le navigateur — avertissement normal —, confirmer, code d'invitation
`[PROVISOIRE]` car l'écran n'est pas décrit dans le README, premier lancement : artistes et
notifications) ; rappel « Bêta sur invitation… » et lien iPhone ; contact « Un souci à l'installation ? »,
objet « [Lyrics & Vocab] Installation ».

**Activation (sur feu vert du porteur du projet uniquement)**, quand la release existe :
1. vérifier que https://github.com/JOHNNY-nick/lyrics-vocab/releases/latest/download/LyricsVocab.apk
   répond 200 (404 le 2026-12-02) ;
2. `content/lyrics-vocab-telechargement.json` : `download.active` → `true` (la page lance alors le
   téléchargement après 1 s, `meta refresh`) ; renseigner version, taille, SHA-256, Android minimal et
   l'étape du code ; retirer les marqueurs ;
3. `content/lyrics-vocab.json` : `hero.cta.href` → `"lyrics-vocab-telechargement/"`, retirer `subject`.

### Boutique sans mention de simulation (2026-12-04, prime sur les sections précédentes)
- Retirés partout : « Prix indicatif », « Démonstration : aucun paiement réel », bandeaux, ligne de pied de page,
  limites de la démonstration, « Licence de démonstration, sans valeur ».
- Paiement : « Paiement / de la commande » ; « Vérifiez le montant, indiquez l'adresse e-mail associée à vos
  licences, puis validez le paiement. » ; section « Votre paiement » ; champ « E-mail (associé à la commande) » ;
  boutons « Payer », « Annuler ».
- Panier : « Vérifiez votre commande, acceptez les conditions d'achat, puis passez au paiement. » ; case « J'accepte
  les conditions d'achat. »
- Succès : « Vos licences s'affichent ici dès que le paiement est confirmé. » ; « Conservez votre clé : elle n'est
  pas envoyée par e-mail. » ; annulation : « Paiement annulé : aucune licence n'a été créée. »
- « Conditions d'achat » (`/conditions/`) : « Commande et paiement », « Licences », « Données collectées », « Où sont
  traitées les données » (textes dans `content/conditions-demo.json`).
- Boutique : Clean Slate Pro « Licence par poste » (démo) ; pack : « Licence à vie, paiement unique, 1 appareil. » ;
  en-tête : « Logiciels, cybersécurité, développement sur mesure : toutes nos offres au même endroit. »
- Prévisualisation et version publique : « Achat disponible prochainement ».
- Clean Slate : bouton « Télécharger Clean Slate » → `/clean-slate/telechargement/` (« Merci, votre /
  téléchargement a démarré », fichier, version 0.1.0 bêta, taille, SHA-256, 4 étapes d'installation et « À savoir »
  repris des notes de version GitHub).

### Démo « tous les produits présents » (2026-12-03, remplace les deux sections Lyrics & Vocab ci-dessus)
Version démo seulement (`demo_only`), absente de la version publique (garde-fou du build `--production`) :
- **Boutique, carte Kratos** : « Entreprise » — « Licence entreprise » + texte lu dans le catalogue de la
  session Licences (`description`, `maintenance`) : « Licence à vie, paiement unique : 1 serveur (1 installation
  chez le client), utilisateurs illimités. Maintenance payante, sur devis. » ; 2 800 € « Prix indicatif » ;
  « Particulier » — « Gratuit, sans licence » ; « Bientôt disponible : le logiciel est en préparation. ».
  Version publique : « Pas encore disponible ».
- **Boutique, carte Lyrics & Vocab** : « Démo (alpha) » — « Gratuite, sans code » (Android 7.0 ou plus récent,
  Windows 10 ou 11, 64 bits) ; « Version complète » — « Sur invitation » ; « Pack toutes les langues » —
  « Paiement unique » + texte du catalogue (« Licence à vie, paiement unique, 1 appareil. Licence de
  démonstration : aucune langue n'est réellement développée. ») ; 10 € « Prix indicatif ».
- Unités du panier et des licences lues dans le catalogue (`seat_label`) : « 3 postes », « 1 installation »,
  « 1 appareil ».
- Cartes des services : « Demander un devis » → formulaire de la page.
- Kratos et Lyrics & Vocab : bouton « Acheter » → carte de la Boutique.
- Pied de page : « Site de démonstration : aucun paiement réel » (le bandeau en haut des pages est retiré de
  la démo, gardé sur le panier et le paiement simulé).

Lyrics & Vocab, toutes versions : boutons « Télécharger pour Android » et « Télécharger pour Windows »
(mention « Démo alpha ») → pages `/lyrics-vocab/telechargement-android/` et `-windows/` (`noindex`) :
fichier, version 0.1.0-demo, taille, empreinte SHA-256 (fichier d'empreintes publié), configuration requise,
installation pas à pas, « À savoir » (application autonome, alpha, exporter ses mots, contenus préparés à
venir, Wiktionnaire CC BY-SA 4.0), autres appareils. Sous les boutons : « Version de démonstration (alpha),
gratuite et sans code… » ; « Version complète sur invitation : demandez un code. Sur iPhone : ouvrir la
version web. »

### Témoignages (blocs `more.testimonials`) — « Exemple fictif » + `[PROVISOIRE]`
Titre « Ce qu'ils pourraient en dire ». Prénom seul, aucune photo, aucune entreprise ; à remplacer
par de vrais témoignages de bêta-testeurs, avec leur accord.
- Kratos : Aminata, Koffi. Clean Slate : Fatou, Yao, Ibrahim. Lyrics & Vocab : Mariam, Kwame (textes
  dans les briefs, inchangés depuis la validation).

### Kratos : maquettes
Galerie de 7 maquettes `[PROVISOIRE]` (mini-phase « 10 galerie »), mention « Maquette — aperçu de
conception, non contractuel » sous chacune, et sous la maquette reprise sur la fiche de la Boutique.

### FAQ (dans la page Vision depuis le 2026-12-01)
- « Où est hébergé ce site ? » : « Ce site est hébergé par Cloudflare, Inc., une société américaine,
  sur son réseau mondial ; Cloudflare stocke ses données principalement aux États-Unis et dans
  l'Espace économique européen. C'est un choix pratique pour une vitrine, qui ne fait pas de ce site
  un service souverain : il ne collecte aucune donnée, sans cookie ni traceur. Nos logiciels, eux,
  restent chez vous : Kratos Entreprise s'installe sur vos propres serveurs. »
- Clean Slate (liste de la session Licences, point 17) : « Quelle différence entre Clean Slate
  Community et Pro ? », « Qu'est-ce qu'un poste ? », « Comment changer d'ordinateur avec Clean Slate
  Pro ? » (3 libérations par 30 jours, Windows réinstallé = nouvel ordinateur, `[PROVISOIRE]`),
  « Clean Slate Pro fonctionne-t-il hors ligne ? » (30 jours, `[PROVISOIRE]`), « J'ai perdu ma
  licence de Clean Slate Pro, que faire ? » (formulaire de contact, `docs/07` § 8.8).

### Mentions légales et confidentialité (hébergeur)
- Hébergeur : « Cloudflare, Inc., 101 Townsend St., San Francisco, CA 94107, États-Unis » ;
  contact : politique de confidentialité, privacyquestions@cloudflare.com (relevés mot pour mot sur
  https://www.cloudflare.com/terms/ et https://www.cloudflare.com/privacypolicy/, le 2026-12-01).
- Confidentialité, hébergement : Cloudflare, Inc. (États-Unis), données stockées principalement aux
  États-Unis et dans l'EEE, adresse IP traitée pour acheminer et protéger le trafic, en sous-traitant ;
  durée de conservation des journaux non précisée par Cloudflare : `[PROVISOIRE]`.

---

## Récapitulatif des informations attendues du porteur du projet

1. Adresse e-mail de contact (et éventuellement une adresse par service)
2. Nom de domaine (pour canonical, sitemap, Open Graph)
3. Clean Slate : plateformes, gratuité / prix, lien de téléchargement, fonctionnalités
   exactes, captures d'écran, chiffres mesurés
4. Kratos : chiffrement (bout en bout ?), mode de déploiement Entreprise (serveur sur
   site, cloud privé…), plateformes Particulier, lien de téléchargement, prix
4 bis. Lyrics & Vocab : nature, slogan et logo reçus (2026-11-20) ; restent : public visé,
   fonctionnalités, plateformes, lien de téléchargement, prix, chiffres
5. Cybersécurité : chiffres réels ou suppression du chapitre chiffres, références
   autorisées, certifications réelles de l'équipe
6. Mentions légales : raison sociale, forme juridique, siège, numéro d'immatriculation,
   directeur de publication, hébergeur
7. Signature du footer (« Conçu en Afrique, pour le monde » ou autre ; pays à citer ?)
8. Réseaux sociaux à lier (LinkedIn, X, GitHub…)
