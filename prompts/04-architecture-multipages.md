# Phase 04 — Architecture multi-pages (commencer en mode Plan)

## Prompt à envoyer

```
Phase 04 : architecture multi-pages. Lis docs/02-cahier-technique.md §2, §3 et §7 et
docs/03-cahier-des-fonctionnalites.md F0.

D'abord, EN MODE PLAN, propose-moi :
- les modifications exactes que tu feras dans engine/ (index.html, css/styles.css,
  js/app.js, tools/build_site.py) pour : la navigation par pages (desktop + menu mobile),
  les chemins relatifs à la profondeur, la config SITE par page (option a recommandée),
  le form.subject et les sélecteurs de formulaire, les CTA du hero, le footer enrichi,
  les liens sur les bénéfices, le symbole dans le préchargeur ;
- le fonctionnement de engine/tools/build_all.py (fusion site.json + page.json, build
  vers build/<page>/, assemblage dans dist/ avec shared/, vérifications de fin) ;
- ce que tu ne toucheras PAS dans le moteur 3D.

Après ma validation :
1. Implémente ces extensions.
2. Crée content/site.json et content/accueil.json à partir de docs/04-contenus.md
   (shape = brand/legacy-symbol-glass.svg, mark = brand/legacy-mark.svg, palette
   Accueil de docs/05-identite-visuelle.md).
3. Crée aussi des briefs minimaux provisoires pour clean-slate, kratos et cybersecurite
   (contenus de docs/04, formes 1er choix) afin de tester la navigation entre pages.
4. Lance build_all.py, sers dist/, vérifie : navigation entre les 4 pages (desktop et
   mobile, clavier), une seule copie de Three.js chargée (onglet Réseau), aucun jeton
   restant, aucune requête externe, console propre. Captures dans qa/captures/phase-04/.
5. Journal + commit proposé. Donne-moi l'adresse locale.
```
