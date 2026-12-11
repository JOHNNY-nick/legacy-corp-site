# Phase 09b — FAQ, ressources et référencement

> Créé le 2026-11-30 à la demande du porteur du projet (conseils d'un cours de marketing
> digital), après la phase 09 et avant la phase 10. Les choix déjà faits sont consignés dans
> `docs/JOURNAL.md` (décisions du 2026-11-30 et du 2026-12-01).

## Prompt à envoyer

```
Phase 09b : FAQ, ressources et référencement. Sources : docs/04-contenus.md, docs/JOURNAL.md
(décisions du 2026-11-30 et du 2026-12-01), CLAUDE.md (règle 8 : liens sortants).

1. Bloc de texte sous la section contact : d'abord UNE page d'essai (h2 porteur de
   mots-clés, 2 ou 3 paragraphes tirés de docs/, mini-FAQ de 3 ou 4 questions en
   <details>, sans script). Vérifier qu'il ne gêne ni le parcours 3D ni la capture
   « au contact » (desktop et mobile). Montrer, attendre la validation, puis généraliser.

2. Page /faq/ (gabarit engine/editorial.html, mise en page « document »), dans le menu et
   le footer :
   - questions générales (qui est Legacy Corp, pourquoi la souveraineté numérique, où sont
     stockés les fichiers avec Kratos Entreprise → sur les serveurs du client, où est
     hébergé ce site → [PROVISOIRE], comment nous contacter) ;
   - une section par produit et pour la cybersécurité ; toute réponse absente de docs/ est
     [PROVISOIRE] ; les pays peuvent apparaître naturellement, jamais en liste ;
   - « Pour aller plus loin » : les 7 articles validés + 2 ou 3 en français (sources
     crédibles, chaque lien ouvert et vérifié ; jamais de contournement d'un blocage) +
     ceux de CIGI / IFRI / CNUCED / PNUD que le porteur du projet a validés ;
   - données structurées FAQPage (JSON-LD), sans script exécuté.

3. Référencement : titres d'onglet et descriptions validés (160 caractères max) ; retouches
   des accroches de Clean Slate et de Cybersécurité ; sur-titre visible en petites capitales
   au-dessus du titre du hero, associé au <h1> (pas de texte caché), contrôlé en desktop et
   en mobile (2 lignes de titre, 3D non gênée).

4. « Recommander à un collègue » (mailto prérempli) et partage LinkedIn, X, WhatsApp en
   liens HTML purs (rel="noopener", même onglet), sans script ni widget.

5. Formulaire : mailto en v1 ; noter en v2 un formulaire auto-hébergé (liste de prospects,
   liste d'attente) dans les cahiers.

6. docs/06-plan-marketing.md (hors site, pour les associés) : backlinks, blog v2 avec 5
   sujets d'articles qui créent le besoin sans parler des produits, mesure d'audience
   (aucune aujourd'hui, par choix ; option auto-hébergée à décider).

7. Build, QA (captures dans qa/captures/phase-09faq/), journal, sauvegarde
   phase-09faq_AAAA-MM-JJ.zip (python scripts/sauvegarde.py 09 faq).
```
