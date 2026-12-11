# Phase 03 — Le logo Legacy en verre

C'est l'étape la plus délicate : le logo est un PNG en dégradés, avec une orbite qui
croise les lames. Il faut le redessiner en vecteur et trouver la silhouette qui « tient »
en verre. **Tu choisis la variante à la fin.**

## Prompt à envoyer

```
Phase 03 : logo. Suis docs/02-cahier-technique.md §4 et
.claude/skills/premium-3d-glass/references/shapes.md.

1. Analyse brand/legacy-logo-source.png (proportions, positions, couleurs exactes).
2. Redessine-le EN VECTEUR, à la main (chemins de Bézier propres, pas de traçage au
   pixel) :
   - brand/legacy-logo.svg : logo complet, couleurs et dégradés d'origine ;
   - brand/legacy-mark.svg : symbole monochrome lisible à 24 px pour le header.
   Fais un rendu PNG de legacy-logo.svg à côté de l'original (qa/captures/phase-03/
   comparaison.png) pour vérifier la fidélité.
3. Produis 2 ou 3 variantes de silhouette pour le verre
   (brand/legacy-symbol-glass-A.svg, -B.svg, -C.svg) selon le cahier technique.
   Chacune doit passer make_shape.py --check-file avec crossings 0.
4. Juge-les EN VERRE dans engine/tools/preview.html, et construis pour chacune une page
   de test (build/test-logo-A/ etc., avec l'exemple du skill) pour voir la
   fragmentation et la recomposition à 0 %, 34 %, 62 %. Captures dans
   qa/captures/phase-03/.
5. Présente-moi les variantes côte à côte (captures + ton avis argumenté + ta
   recommandation). N'avance pas plus loin : j'attends ton retour pour choisir.
```

## Après ton choix

```
Je choisis la variante [A/B/C]. Renomme-la brand/legacy-symbol-glass.svg, supprime les
pages de test de build/, note la décision dans le journal et propose le commit.
```
