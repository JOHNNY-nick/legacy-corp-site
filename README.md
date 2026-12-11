# Kit Claude Code — Site web Legacy Corporation

Ce dossier contient tout ce qu'il faut pour que **Claude Code**, dans VS Code, construise le
site de Legacy Corporation avec le skill 3D en verre `premium-3d-glass`. Ce fichier
s'adresse à toi, le porteur du projet ; `CLAUDE.md` s'adresse à Claude Code.

## Contenu

```text
legacy-corp-site/
├── README.md                ← ce guide
├── CLAUDE.md                ← règles du projet, lues automatiquement par Claude Code
├── .claude/skills/
│   └── premium-3d-glass/    ← ton skill, déjà installé au niveau du projet
├── brand/
│   └── legacy-logo-source.png
├── docs/
│   ├── 01-cahier-des-charges.md
│   ├── 02-cahier-technique.md
│   ├── 03-cahier-des-fonctionnalites.md
│   ├── 04-contenus.md       ← tous les textes du site, déjà rédigés
│   ├── 05-identite-visuelle.md
│   └── JOURNAL.md           ← tenu à jour par Claude Code
└── prompts/                 ← les prompts à envoyer, phase par phase
```

## Installation (5 minutes)

1. **Prérequis** : VS Code avec l'extension Claude Code, **Python 3** installé
   (`python3 --version` dans un terminal ; sous Windows, la commande est souvent `python`),
   Google Chrome, et Git (conseillé).
2. **Décompresse** l'archive où tu veux, par exemple `Documents/legacy-corp-site`.
3. Dans VS Code : **Fichier → Ouvrir le dossier…** → choisis `legacy-corp-site`.
4. Ouvre Claude Code. Il charge automatiquement `CLAUDE.md` et le skill du dossier
   `.claude/skills/`. Pour vérifier, demande-lui : « Quels skills as-tu à disposition pour
   ce projet ? » — il doit citer `premium-3d-glass`.

> Le dossier `.claude` commence par un point : il est masqué par défaut sur macOS et
> Linux. C'est normal, il est bien là.

Pas besoin de copier le skill dans `~/.claude/skills/` : installé dans le projet, il ne sert
qu'à ce projet. Si tu veux aussi l'utiliser ailleurs, copie le dossier
`.claude/skills/premium-3d-glass` dans `~/.claude/skills/`.

## Utilisation

Ouvre `prompts/00-mode-d-emploi.md` et envoie les prompts **un par un, dans l'ordre**. Tu
peux coller le contenu du prompt, ou simplement écrire :

> Exécute prompts/01-prise-en-main.md

Les moments où **ton avis est requis** :
- **Phase 03** : tu choisis la version du logo en verre parmi 2 ou 3 variantes.
- **Phases 04 et 10** : tu valides le plan avant que Claude Code ne code.
- **À chaque fin de phase** : tu regardes le résultat dans le navigateur, tu fais le commit
  et tu tapes `/clear` avant la phase suivante.

## Ce que tu devras fournir au fil du projet

La liste complète est à la fin de `docs/04-contenus.md`. L'essentiel : l'e-mail de contact,
le nom de domaine, les détails réels de Clean Slate et Kratos (plateformes, prix, liens de
téléchargement, chiffrement), et les informations légales. En attendant, le site affiche
des marqueurs `[À COMPLÉTER]` bien visibles, et `docs/JOURNAL.md` en tient la liste.

Pour ajouter les détails d'un produit le moment venu, utilise le prompt « Ajouter les
détails d'un produit » de `prompts/99-prompts-utiles.md`.

## Choix structurants déjà faits pour toi

- **Plusieurs pages, chacune cinématique** : le skill fait des sites d'une seule page ; ici
  chaque offre (Clean Slate, Kratos, Cybersécurité) a sa page 3D avec son propre objet en
  verre, et l'accueil porte ton logo en verre.
- **Zéro dépendance externe** : pas de Google Fonts, de CDN ni d'analytics. Le site est
  souverain jusque dans son code, ce qui est cohérent avec ton message.
- **Pas de serveur pour le formulaire** : il ouvre la messagerie du visiteur avec un
  message prérempli. Le site s'héberge n'importe où, y compris chez un hébergeur africain.
- **Aucun chiffre ni témoignage inventé** : les chiffres provisoires sont signalés comme
  tels et à remplacer avant la mise en ligne.
