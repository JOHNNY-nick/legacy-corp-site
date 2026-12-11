# Phase 07 — Page Kratos

## Prompt à envoyer

```
Phase 07 : page Kratos. Sources : docs/03-cahier-des-fonctionnalites.md, docs/04-contenus.md
(section Kratos), docs/05-identite-visuelle.md (palette Kratos).

1. Finalise content/kratos.json avec les textes de docs/04-contenus.md. Garde visibles
   les marqueurs [PROVISOIRE] dans le contenu affiché,
   sauf si cela casse la mise en page : dans ce cas, mets un texte provisoire neutre et
   liste-le dans le journal.
2. Logo et objet en verre (précisions du porteur du projet, 2026-11-20, qui font foi) :
   brand/kratos-logo-source.png (image générée, jamais modifiée) redessiné EN VECTEUR à la
   main, à plat : brand/kratos-logo.svg (deux rubans en dégradé cuivre → grenat) et
   brand/kratos-mark.svg (monochrome), comparés à l'original (qa/captures/phase-07/comparaison.png).
   Verre : démarche du cahier technique §4 bis, 2 ou 3 variantes (deux rubans en solides
   séparés, pointes effilées arrondies, passage central assez large), crossings 0, pages de
   test, comparatif ; taille de l'objet à 0 % corrigée. Couleur du verre : version peinte
   fidèle (glass_paint, dégradé de chaque ruban attaché aux fragments) et teinte uniforme
   cuivre, comparées. Badge du hero : brand/kratos-logo.svg, style du badge Clean Slate.
   Arrêt après le comparatif : le porteur du projet choisit avant la finalisation.
3. Palette dérivée du logo (cuivre, ambre, orange, grenat + touche de Bleu Legacy), à la
   place de l'ancienne palette bleu → violet ; jamais de cuivre ni d'ambre clair derrière du
   texte blanc ; contraste mesuré avec qa/tools/contraste.py.
3 bis. Bénéfice chiffrement : « Chiffrement de bout en bout inspiré du protocole Signal »,
   [PROVISOIRE] tant que non implémenté et testé ; ni logo Signal, ni affiliation affirmée.
4. Implémente le sélecteur « Édition » du formulaire et les deux CTA du hero. Vérifie que mailto() produit le bon objet pour chaque édition.
5. build_all.py, puis contrôle complet de l'étape 5 du skill sur cette page (0 %, 34 %,
   62 %, 94 %, contact ; 1440×900 et 390×844 ; la tablette est réservée aux phases 10 et 11). Captures dans
   qa/captures/phase-07/.
6. Journal (placeholders à jour) + commit proposé. Donne-moi l'adresse de la page.
```
