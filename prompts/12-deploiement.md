# Phase 12 — Déploiement (quand l'hébergeur et le domaine sont choisis)

## Prompt à envoyer

```
Phase 12 : déploiement. Hébergeur : [NOM DE L'HÉBERGEUR / TYPE DE SERVEUR].
Domaine : [DOMAINE]. Suis docs/02-cahier-technique.md §9.

1. Renseigne le domaine dans content/site.json (canonical, sitemap, Open Graph) et
   rebuild.
2. Ajoute une option à build_all.py (--production) qui retire les crochets
   window.__glassSite et tout code de QA de dist/.
3. Produis la configuration de l'hébergeur (.htaccess, nginx.conf ou _headers selon le
   cas) : compression, cache, et en-têtes de sécurité (CSP stricte compatible avec
   l'import map et les scripts inline via hash, nosniff, Referrer-Policy,
   Permissions-Policy, HSTS). Vérifie localement que la CSP ne casse rien (console).
4. Donne-moi la procédure de mise en ligne pas à pas, adaptée à l'hébergeur.
5. Après mise en ligne, liste les vérifications à faire en production (audit des
   en-têtes, Lighthouse, test mobile réel).
Journal + commit proposé.
```
