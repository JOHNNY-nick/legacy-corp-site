# Identité visuelle — Legacy Corporation

## Logo

Fichier source : `brand/legacy-logo-source.png` (1254 × 1254, fond blanc, dégradés).

Composition :
- **Deux lames verticales** bleues, la gauche plus haute, en dégradé du cyan vif (arête)
  au bleu nuit (base). Lecture possible : deux tours, deux générations, des colonnes
  qui s'élèvent.
- **Une orbite** elliptique inclinée qui enveloppe les lames, du bleu (à gauche) vers
  l'orange puis le jaune or (en haut à droite) : l'élan, le rayonnement mondial.
- **Une aile violette** à la base, en forme de lame horizontale effilée : le socle.

Déclinaisons à produire en phase 03 : voir `docs/02-cahier-technique.md` §4.

## Couleurs (relevées sur le logo)

| Rôle | Nom | Hex (approx., à affiner sur le SVG) |
|---|---|---|
| Primaire | Bleu Legacy | `#0175F2` |
| Accent clair | Cyan arête | `#19B5FF` |
| Profond | Bleu nuit | `#041983` |
| Très profond | Encre | `#000B5C` |
| Énergie | Orange orbite | `#FF7A00` |
| Lumière | Or | `#FFC21A` |
| Socle | Violet | `#7A12E0` |

### Palettes de fond proposées (5 couleurs, du hero au contact)

À juger en verre et en contraste texte. Le skill recommande des couleurs assez lumineuses
pour que le verre réfracte un fond vivant ; éviter les tons trop sombres en début de
scroll.

**Contraste** (décision du 2026-11-19) : le moteur peint ces couleurs en halos sur un fond
presque noir. Les palettes peuvent être ajustées pour garantir 4,5:1 : **l'or (et l'orange
clair) ne doit jamais se trouver derrière du texte blanc** (blanc sur `#ffb21c` ≈ 1,8:1).
Chaque ajustement est noté dans le journal.

| Page | Palette | Intention |
|---|---|---|
| Accueil | `#2f7dff` → `#3b2bd8` → `#7a2bff` → `#ff7a1a` → `#c2410c` (phase 05 : l'or `#ffb21c` de fin de palette, derrière le contact, remplacé par un orange brûlé) | Tout le logo, du bleu à l'orange de l'orbite |
| Clean Slate | `#0f766e` → `#0d9488` → `#14b8a6` → `#5eead4` → `#0175f2` (P1, choisie en phase 06 ; menthe au chapitre 4, contraste mesuré ≥ 6:1) ; verre teinté `#0f766e` (teinte légère) | Les tons du logo, dans le verre et le fond ; le Bleu Legacy au contact |
| Kratos | `#7a1410` → `#c2410c` → `#d2691e` → `#9a2a12` → `#0175f2` (K2, choisie en phase 07 ; dérivée du logo, remplace l'ancienne bleu → violet ; grenat au chapitre 4, jamais d'ambre clair derrière du texte blanc ; pire contraste mesuré 6,84:1) ; verre teinté cuivre adouci `#b88a62` | Les tons du logo (grenat, orange brûlé, cuivre), le Bleu Legacy au contact |
| Lyrics & Vocab | `#2a2266` → `#6c4dff` → `#19c3b1` → `#c2366a` → `#0175f2` (L2, choisie en phase 07b ; dérivée de la palette de marque, rose profond au chapitre 4 ; pire contraste mesuré 6,58:1) ; verre peint (micro violet, ondes jaunes) | La marque du produit, le Bleu Legacy au contact |
| Cybersécurité | `#16a34a` → `#15803d` → `#22c55e` → `#b45309` → `#0175f2` (N3 « Vert signal », choisie en phase 08, hero éclairci : `#0b3d2e` → `#16a34a` ; remplace bleu nuit → orange, jugée trop proche de l'accueil ; ambre foncé au chapitre 4, aucune couleur claire derrière du texte blanc ; pire contraste mesuré 6,72:1) ; verre clair (sans teinte : le service se distingue des produits) | Le vert « terminal » de la sécurité, une touche d'alerte ambre, le Bleu Legacy au contact |
| Vision | `#ffb21c` → `#ff7a1a` → `#e0478a` → `#7a2bff` → `#2f7dff` | Aube : l'or en premier |

## Typographie

**Space Grotesk** (300 à 700), fournie localement par le skill, licence OFL. Aucune autre
police. Graisses conseillées : 500 pour les titres, 400 pour le texte, 300 pour les
mentions.

## Ton éditorial

- Ambitieux et fier, jamais arrogant. « Nous construisons » plutôt que « nous sommes les
  meilleurs ».
- Concret : dire ce que fait le produit, pour qui, avec quel bénéfice.
- La souveraineté comme **liberté de choisir**, pas comme hostilité envers d'autres pays.
- Vouvoiement.
- Phrases courtes. Pas d'anglicismes inutiles quand un mot français existe (on garde les
  noms établis : pentest, phishing, hackathon).

## Formes de verre par page (propositions)

| Page | 1er choix | Alternative | Sens |
|---|---|---|---|
| Accueil | Symbole Legacy, **variante G, forme fidèle** (`brand/legacy-symbol-glass-G.svg`, dessin exact rétréci du biseau, 2026-11-20 ; remplace B), **de face** (`glass_rotation` 0), **peint aux couleurs du logo** (`glass_paint` : lames cyan → bleu nuit, orbite orange → or, aile violette) | — (B, D, E, F écartées) | L'identité |
| Clean Slate | **silhouette du logo Clean Slate**, variante C (4 pixels, `brand/cleanslate-symbol-glass.svg`) | — (`spark` abandonné) | Le produit lui-même : ardoise, balayage, pixels effacés |
| Kratos | **silhouette du logo Kratos**, variante **D, deux blocs** (`brand/kratos-symbol-glass-D.svg`, 2026-11-20 : dessin exact rétréci du biseau, un bloc par ruban) avec la **ligne du pli peinte** sur le verre (`glass_paint.lines`, or clair `#ffd08a`), **de face**, **halo de flamme** (`glass_halo` : or clair → orange → rouge → grenat) | — (A, E, F en 4 blocs écartées ; `arrow-diagonal` abandonnée) | Deux rubans pliés qui s'emboîtent : l'échange |
| Lyrics & Vocab | **silhouette du micro**, variante D (micro + ondes épaissies + pied, `brand/lyrics-vocab-symbol-glass.svg`) | — (`star-soft` abandonnée) | Le chant, la voix |
| Cybersécurité | **bouclier en éclats** (5 plaques de cristal séparées, `brand/cybersecurite-symbol-glass.svg`, forme `shield-plates` de `engine/tools/make_shape.py`, verre clair) | — (`shield-check`, serrure, coche, héritage africain, deux lames, orbite écartés en phase 08) | Une protection taillée, faite de pièces assemblées |
| Vision | aucune depuis le 2026-12-01 (page éditoriale « manifeste ») ; avant : `arrow-up` (phase 09, comparé en verre à `growth` et `prism` : `qa/captures/phase-09/comparatif-formes-vision.png` ; confirmé le 2026-12-01) | `growth`, `prism` | Élévation, transmission |

Toujours juger **en verre** dans `engine/tools/preview.html`, jamais à plat.

## Logo Clean Slate (produit)

Fichier : `brand/cleanslate-glyph-teal.svg` (déposé le 2026-11-19, 1024 × 1024). **C'est le
logo officiel, tel quel** : glyphe sarcelle sur fond transparent. Aucune autre version n'est
reconstruite, et le fichier n'est jamais modifié.

- **Couleur** : `#0F766E` (sarcelle), seule couleur du logo (cadre, balayage et carrés).
  Aucun dégradé.
- **Composition** : cadre d'ardoise arrondi ouvert en haut à droite, balayage plein en bas à
  gauche, 8 carrés « pixels » qui s'échappent par l'ouverture.
- **Usages** :
  - objet en verre de la page Clean Slate : silhouette simplifiée, démarche dans
    `docs/02-cahier-technique.md` §4 bis ;
  - badge à plat dans le hero de la page Clean Slate, **fichier tel quel** ; lisibilité du
    sarcelle sur le fond vérifiée en phase 06 (support du badge ajusté si besoin, jamais le
    logo) ;
  - image de partage de la page, **fichier tel quel**.
- **Palette de la page** : 5 couleurs dérivées de `#0F766E`, de plus en plus lumineuses :
  sarcelle → turquoise → vert d'eau → menthe claire, avec une touche de Bleu Legacy
  (`#0175F2`) pour le lien avec la marque. Valeurs proposées et jugées en verre en phase 06,
  puis reportées dans le tableau des palettes. Teinte légère du verre en option si la
  réfraction ne suffit pas.
- Ce logo produit ne remplace jamais le symbole Legacy dans le header : la marque reste
  Legacy Corporation.

## Logo Lyrics & Vocab (produit)

Fichier : `brand/lyrics-vocab-icon.svg` (reçu le 2026-11-20, 200 × 200). **Logo officiel, tel
quel** : icône d'application, carré arrondi violet `#6C4DFF`, micro blanc à trois lignes roses
`#FF5C8A`, ondes jaunes `#FFC93C`. SVG autonome (aucune ressource externe, aucun texte).
Jamais modifié.

- **Nom** : « Lyrics & Vocab » (avec espaces), écrit en Space Grotesk sur le site ; la police
  Bricolage Grotesque du logotype n'est pas chargée (aucune ressource externe).
- **Palette de marque** : `#6C4DFF` (violet), `#FF5C8A` (rose), `#FFC93C` (jaune), `#19C3B1`
  (turquoise), `#1B1740` (nuit). La palette de fond de la page en sera dérivée en phase 07b.
- **Usages** (phase 07b) : badge du hero (fichier tel quel) ; objet en verre = silhouette du
  micro (§4 bis : ondes épaissies ou retirées selon la règle des 5 %) ; image de partage.

## Logo Kratos (produit)

Source : `brand/kratos-logo-source.png` (image générée, 1536 × 1024, ombres et reflets ; validée
par le porteur du projet ; jamais modifiée). Deux rubans pliés, cuivre et grenat, qui
s'emboîtent en losange autour d'un passage en S.

- `brand/kratos-logo.svg` : redessin vectoriel à la main, à plat (phase 07,
  `brand/source/dessine_kratos.py`) : chaque ruban a une face avant et une face repliée, en
  dégradés cuivre → grenat. Couleurs relevées : cuivre clair `#eaa152`, cuivre `#cf7130`,
  orange `#dc5a28`, grenat `#8c1a14`, grenat sombre `#5a0208`. Badge du hero de la page Kratos.
- `brand/kratos-mark.svg` : monochrome (`currentColor`).
- Verre : `brand/kratos-symbol-glass.svg` (variante A : au plus près du logo, pointes fines
  coupées à 34 px et arrondies, passage d'au moins 39 px), teinte cuivre adoucie.
