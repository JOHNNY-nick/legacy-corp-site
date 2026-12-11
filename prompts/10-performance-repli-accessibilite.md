# Phase 10 — Performance, repli sans 3D, accessibilité (commencer en mode Plan)

## Prompt à envoyer

```
Phase 10 : docs/02-cahier-technique.md §5. Commence EN MODE PLAN.

Mesure d'abord, puis propose :
1. Poids transféré de l'accueil et des pages suivantes (avec et sans cache), par
   ressource. Compare aux cibles du cahier.
2. Le plan de repli sans WebGL 2 : détection, fond CSS, image fixe de l'objet de chaque
   page (comment tu la produis au build ou en QA, en WebP/PNG optimisé).
3. Le mode léger automatique (critères, ce qui est réduit) sans toucher au découpage ni
   au morphing.
4. prefers-reduced-motion, curseur sur tactile et sur les champs de formulaire.
5. Audit accessibilité : contraste du texte aux 5 couleurs de chaque palette, navigation
   clavier, focus, aria.
6. Images de partage Open Graph (1200×630) par page, favicon, sitemap.xml, robots.txt,
   JSON-LD Organization.

Après validation, implémente, puis prouve-le :
- capture d'une page avec WebGL désactivé (navigateur lancé avec WebGL coupé) ;
- capture en reduced-motion ;
- tableau des contrastes avant / après ;
- poids avant / après.
Captures dans qa/captures/phase-10/, journal, commit proposé.
```
