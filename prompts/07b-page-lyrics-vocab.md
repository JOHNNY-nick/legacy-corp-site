# Phase 07b — Page Lyrics & Vocab

À exécuter **après la phase 07 (Kratos)**, et seulement quand la description du produit a
été fournie (sinon la page garde ses contenus `[PROVISOIRE]`).

## Prompt à envoyer

```
Phase 07b : page Lyrics & Vocab. Sources : docs/03-cahier-des-fonctionnalites.md (F3 bis),
docs/04-contenus.md (section Lyrics & Vocab), docs/05-identite-visuelle.md, et la
description du produit que je te fournis dans ce message.

1. Réécris content/lyrics-vocab.json et la section Lyrics & Vocab de docs/04-contenus.md à
   partir de ma description, sans rien inventer : tout ce que je n'ai pas fourni reste
   [PROVISOIRE] (étiquette visible, listé dans le journal). Contraintes du moteur : titres
   sur 2 lignes de 18 caractères max, 4 bénéfices, 3 chiffres. Mets à jour title et
   meta_description (sans marqueur). Esperluette écrite telle quelle (le build produit
   &amp; et %26).
2. Objet en verre (précisions du porteur du projet, 2026-11-20, qui font foi) : silhouette du
   micro de brand/lyrics-vocab-icon.svg (fichier source jamais modifié, copie, traits
   convertis en contours pleins), démarche du cahier technique §4 bis : 2 ou 3 variantes
   (micro seul, micro + ondes épaissies pour la règle des 5 %, micro + pied), crossings 0,
   pages de test, comparatif (fragments, avertissements de morphing, 0 / 34 / 62 % en desktop
   et mobile). Couleur du verre : version fidèle (micro violet, ondes jaunes, attachées aux
   fragments, glass_paint) et teinte uniforme violette, comparées. Je choisis.
3. Palette dérivée de la palette de marque (#6C4DFF, #FF5C8A, #FFC93C, #19C3B1, #1B1740) avec
   une touche de Bleu Legacy ; jamais de jaune ni de rose clair derrière du texte blanc ;
   contraste mesuré avec qa/tools/contraste.py. Mets à jour docs/05-identite-visuelle.md.
3 bis. Badge du hero : brand/lyrics-vocab-icon.svg à l'identique, style des badges Clean Slate
   et Kratos, avec le slogan « Apprends l'anglais avec tes chansons » dessous (signature du
   produit, gardée au tutoiement ; le reste de la page vouvoie). Textes : tout reste
   [PROVISOIRE] sauf le nom, le slogan et « apprendre l'anglais avec ses chansons » ; aucune
   fonctionnalité inventée, aucune vraie parole de chanson.
   Arrêt après le comparatif (variantes, couleur du verre, palette) : je choisis avant la
   finalisation.
4. Mets à jour le bénéfice Lyrics & Vocab de l'accueil (content/accueil.json et docs/04)
   avec une phrase tirée de ma description.
5. build_all.py, puis contrôle complet de l'étape 5 du skill sur cette page (0 %, 34 %,
   62 %, 94 %, contact ; 1440×900 et 390×844 ; la tablette est réservée aux phases 10 et 11), parcours qa/tools/parcours.py
   (objet du mailto avec %20%26%20). Captures dans qa/captures/phase-07b/.
6. Journal (placeholders à jour) + commit proposé + sauvegarde. Donne-moi l'adresse de la
   page.
```
