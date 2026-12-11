# Phase 06 — Page Clean Slate

## Prompt à envoyer

```
Phase 06 : page Clean Slate. Sources : docs/03-cahier-des-fonctionnalites.md, docs/04-contenus.md
(section Clean Slate), docs/05-identite-visuelle.md (palette Clean Slate).

1. Finalise content/clean-slate.json avec les textes de docs/04-contenus.md. Garde visibles
   les marqueurs [PROVISOIRE] / [À CONFIRMER] / [PLACEHOLDER] dans le contenu affiché,
   sauf si cela casse la mise en page : dans ce cas, mets un texte provisoire neutre et
   liste-le dans le journal.
2. Objet en verre : la silhouette du logo officiel brand/cleanslate-glyph-teal.svg (jamais
   modifié), selon docs/02-cahier-technique.md §4 bis (qui fait foi) : 2 ou 3 variantes
   (sans pixels, 3 ou 4 pixels agrandis), cadre en contour plein, balayage fusionné, pointe
   arrondie, --check-file avec crossings 0. Pages de test, comparatif dans
   qa/captures/phase-06/comparatif.png. Le porteur du projet choisit la variante et la
   palette avant la finalisation de la page (textes, badge du hero, CTA, cadrage).
3. Palette sarcelle de docs/05 (5 couleurs de plus en plus lumineuses + touche de Bleu
   Legacy), jugée en verre sur les pages de test, contraste mesuré avec
   qa/tools/contraste.py. Teinte du verre seulement si la palette ne suffit pas.
4. Le bouton du hero mène au contact avec l'objet « Être prévenu de la sortie » tant que le lien de téléchargement est [PROVISOIRE].
5. build_all.py, puis contrôle complet de l'étape 5 du skill sur cette page (0 %, 34 %,
   62 %, 94 %, contact ; 1440×900 et 390×844 ; la tablette est réservée aux phases 10 et 11). Captures dans
   qa/captures/phase-06/.
6. Journal (placeholders à jour) + commit proposé. Donne-moi l'adresse de la page.
```
