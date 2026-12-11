# Mode d'emploi des prompts

Envoie ces prompts **un par un, dans l'ordre**, dans Claude Code. Copie le contenu du bloc
« Prompt à envoyer » (ou tape simplement : « Exécute prompts/03-architecture.md »).

| # | Fichier | Mode conseillé | Durée indicative |
|---|---|---|---|
| 01 | `01-prise-en-main.md` | Plan | courte |
| 02 | `02-installation-moteur.md` | Normal | courte |
| 03 | `03-logo-en-verre.md` | Normal | moyenne — **tu choisis la variante** |
| 04 | `04-architecture-multipages.md` | **Plan** puis Normal | longue |
| 05 | `05-page-accueil.md` | Normal | moyenne |
| 06 | `06-page-clean-slate.md` | Normal | moyenne |
| 07 | `07-page-kratos.md` | Normal | moyenne |
| 07b | `07b-page-lyrics-vocab.md` | Normal | moyenne — **après Kratos, une fois la description de Lyrics & Vocab fournie** |
| 08 | `08-page-cybersecurite.md` | Normal | moyenne |
| 09 | `09-vision-et-pages-legales.md` | Normal | moyenne |
| 09b | `09b-faq-ressources.md` | Normal | longue — **essai du bloc de texte sur une page, puis validation** ; sauvegardes `phase-09faq_…` |
| 10 | `10-performance-repli-accessibilite.md` | **Plan** puis Normal | longue |
| 11 | `11-qa-finale.md` | Normal | moyenne |
| 12 | `12-deploiement.md` | Normal | quand l'hébergeur est choisi |
| — | `99-prompts-utiles.md` | — | corrections, ajouts d'infos produits |

## Bonnes pratiques

1. **Entre deux phases** : vérifie toi-même le résultat dans le navigateur, fais un commit
   Git (Claude Code te propose le message), puis tape `/clear` pour repartir avec un
   contexte propre. Rien n'est perdu : `CLAUDE.md` et `docs/JOURNAL.md` assurent la
   continuité.
2. **Mode Plan** : Claude Code propose un plan sans rien modifier. Lis-le, corrige-le si
   besoin, puis valide.
3. **Si quelque chose ne va pas** : décris ce que tu vois (« au milieu du scroll, le texte
   est caché par l'objet sur mobile ») plutôt que la solution. Une capture d'écran collée
   dans le chat aide beaucoup.
4. **Ne laisse pas Claude Code inventer** : s'il te propose un chiffre, un client ou une
   fonctionnalité, vérifie qu'il est marqué provisoire.
