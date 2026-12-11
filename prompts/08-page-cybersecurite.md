# Phase 08 — Page Cybersécurité

> Mis à jour le 2026-11-20 avec les précisions du porteur du projet (elles font foi sur la
> version d'origine) : bouclier sur mesure percé (serrure / coche) comparé au bouclier plein,
> verre clair ou bleu nuit, palette dans la famille Legacy, arrêt après le comparatif.

## Prompt à envoyer

```
Phase 08 : page Cybersécurité. Sources : docs/03-cahier-des-fonctionnalites.md, docs/04-contenus.md
(section Cybersécurité), docs/05-identite-visuelle.md (palette Cybersécurité).

1. Verre : bouclier dessiné sur mesure dans engine/tools/make_shape.py (lire
   references/shapes.md avant). 3 variantes :
   - bouclier avec un trou en forme de serrure ;
   - bouclier avec un trou en forme de coche ;
   - bouclier plein (shield de la bibliothèque), pour comparer.
   Trous d'au moins 15 % de la largeur, bords assez épais pour le biseau, crossings 0.
   Les trous disparaissent pendant l'éclatement et se repercent à la recomposition :
   vérifier que l'effet est beau. Pour chaque variante : fragments, avertissements de
   morphing, captures à 0 %, 34 %, 50 %, 62 % en desktop et mobile, comparatif côte à
   côte, adresses des pages de test.
2. Couleur du verre : comparer un verre clair (sans teinte, pour distinguer le service des
   produits) et une teinte légère bleu nuit.
3. Palette Cybersécurité de docs/05 (bleu nuit, puis accent orange d'alerte), dans la
   famille Legacy. L'orange clair ne passe jamais derrière du texte blanc. Contraste mesuré
   avec qa/tools/contraste.py.
4. S'arrêter après le comparatif (variantes, couleur du verre, palette) avec une
   recommandation, et attendre les choix avant de finaliser la page.

Après les choix :
5. content/cybersecurite.json : textes de docs/04 inchangés, chiffres [PROVISOIRE],
   CTA « Demander un audit ».
6. Sélecteur « Besoin » (5 options, objets « [Cybersécurité] <besoin> ») ; vérifier mailto()
   pour chaque besoin. Mention sous le formulaire : « Ne décrivez pas de vulnérabilité
   sensible par e-mail : nous conviendrons d'un canal sécurisé. »
7. build_all.py, puis contrôle complet de l'étape 5 du skill sur cette page (0 %, 34 %,
   62 %, 94 %, contact ; 1440×900 et 390×844, la tablette étant réservée aux phases 10
   et 11). Captures dans qa/captures/phase-08/.
8. Journal (placeholders à jour) + commit proposé + sauvegarde. Donner l'adresse de la page.
```
