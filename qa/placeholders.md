# Placeholders et points ouverts — état au 2026-12-02 (recette, phase 11)

`build_all.py --production` échoue tant qu'il reste un seul `[PROVISOIRE]` (108 aujourd'hui : 105 champs
dans `content/`, 3 prix dans `api/_data/catalogue.json`), l'adresse e-mail factice ou le domaine.
Qui agit : **Vous** (porteur du projet) · **Juriste** · **Licences** (session Licences, `api/`) ·
**Technique** (équipe Kratos / Lyrics & Vocab) · **Mise en ligne** (au déploiement Cloudflare, avec moi).

## 1. Placeholders (marqueur `[PROVISOIRE]`)

| # | Élément | Fichier → champ | Qui |
|---|---|---|---|
| 1 | Adresse e-mail de contact (dev : `contact@exemple.invalid`) | `content/site.json` → `email` | Vous |
| 2 | Nom de domaine (canonical, sitemap, Open Graph, liens de partage) | `content/site.json` → `domain` | Vous |
| 3 | Liens des 7 réseaux sociaux (retirer ceux qui ne servent pas) | `content/site.json` → `social[0..6].url` | Vous |
| 4 | Prix de Clean Slate Pro (1, 3, 5 postes : 10, 25, 40 €) | `api/_data/catalogue.json` → `products.cleanslate-pro.editions.standard.prices.{1,3,5}.note` | Vous + Licences |
| 5 | FAQ Clean Slate Pro : 3 libérations / 30 jours, 30 jours hors ligne | `content/faq.json` → `sections[2].blocks[0].faq[6..7].a` (et `cgv.json` § 7) | Licences (valeurs de la spec § 5.2, § 8.6) |
| 6 | Kratos : lien de Kratos Particulier | `content/kratos.json` → `hero.cta_secondary.href` | Vous |
| 7 | Kratos : chiffrement Signal (prévu), « fichiers uniquement sur vos serveurs » | `content/kratos.json` → `benefits.items[0]`, `[3]`, `more.faq[2]` ; `content/faq.json` → `sections[1]…faq[1..2]` | Technique (à confirmer à l'implémentation) |
| 8 | Kratos : 7 maquettes de conception (mention unique de bande) | `content/kratos.json` → `gallery` (`band_notice`, captures `brand/kratos-maquettes/`) | Vous (vraies captures du logiciel) |
| 9 | Témoignages « Exemple fictif » (7 : Kratos 2, Clean Slate 3, Lyrics & Vocab 2) | `content/{kratos,clean-slate,lyrics-vocab}.json` → `more.testimonials.items[*].note` | Vous (vrais témoignages avec accord) |
| 10 | Lyrics & Vocab : accroche, description, 4 fonctionnalités, FAQ « appareils » | `content/lyrics-vocab.json` → `hero.lead`, `about.text`, `benefits.items[0..3]`, `more.faq[1].a` ; `content/faq.json` → `sections[3]…faq[2].a` | Vous |
| 11 | Page de téléchargement Lyrics & Vocab (inactive) : version, taille, SHA-256, Android minimal, étape du code | `content/lyrics-vocab-telechargement.json` | Vous, à la sortie d'une version autonome |
| 12 | Cybersécurité : accroche et 3 chiffres (48 h, 60 %, 100 %), FAQ méthode et pays | `content/cybersecurite.json` → `results.lead`, `figures[0..2]`, `more.faq[2..3]` ; `content/faq.json` → `sections[4]…faq[2]` | Vous |
| 13 | Développement logiciel : méthode, 4ᵉ bénéfice (tests d'intrusion), engagements et 3 chiffres, FAQ | `content/sur-mesure.json` → `about.text`, `benefits.items[3]`, `results.lead`, `figures[0..2]`, `more.faq[2]` | Vous |
| 14 | Vision : accroche jeunesse | `content/vision.json` → `results.lead` | Vous |
| 15 | Qui sommes-nous : accroche, noms, rôles, présentations des deux fondateurs ; photos | `content/qui-sommes-nous.json` → `hero.lead`, `team[0..1]` ; photos dans `brand/equipe/` | Vous |
| 16 | Livraison et accès : délais | `content/livraison.json` → `sections[5]` | Vous |
| 17 | Mentions légales : raison sociale, forme, capital, siège, immatriculation, identifiant fiscal, directeur de la publication, propriété intellectuelle, droit applicable | `content/mentions-legales.json` → `sections[0]`, `[1]`, `[4]`, `[6]` | Vous + Juriste |
| 18 | Confidentialité : responsable du traitement, adresse, durée de conservation des messages, messagerie, loi applicable, durée des journaux Cloudflare | `content/confidentialite.json` → `sections[1]`, `[2]`, `[3]`, `[7]` | Vous + Juriste ; journaux : Mise en ligne |
| 19 | Confidentialité : traitement « achat et activation de Clean Slate Pro » (données, finalités, durées, sous-traitants) | `content/confidentialite.json` → `sections[5]` | Juriste + Vous (prestataire de paiement et service d'e-mails à désigner) |
| 20 | **CGV : brouillon complet, 20 paragraphes, à faire relire par un juriste** | `content/cgv.json` (toutes les sections) | Juriste |

## 2. Points ouverts

| # | Point | Où | Qui |
|---|---|---|---|
| A | Safari réel sur iPhone : non testable ici (WebKit de Playwright n'en est qu'une approximation) | — | Vous (avant la mise en ligne) |
| B | Cloudflare : vérifier en ligne qu'aucun cookie ni script n'est ajouté (clause 2.5.3), durée des journaux | `docs/JOURNAL.md` « Problèmes ouverts » | Mise en ligne |
| C | Prestataire de paiement de production (Stripe indisponible au Maroc ; YouCan Pay candidat, script externe contraire à la règle 8) | `docs/JOURNAL-licences.md` P1, P8 | Vous + associés, Licences |
| D | Limite de `/api/checkout` (20 / heure / IP) trop basse pour une QA complète en local | `docs/JOURNAL.md` « Problèmes ouverts » | Licences |
| E | Anciens serveurs `npm run site` restés en mémoire (ports 5191 à 5197) | — | Vous (Gestionnaire des tâches) |
| F | Kratos Entreprise : confirmer l'absence de service externe (FCM / APNs, mises à jour, licences, relais) avant de retirer le marqueur | `docs/JOURNAL.md` « Points à vérifier » | Technique |
| G | Liens « Pour aller plus loin » bloqués à la lecture automatique (CIGI, IFRI, CNUCED, PNUD, TechCabal) : à ouvrir vous-même | `docs/JOURNAL.md` « Points à vérifier » | Vous |
| H | Liens de partage LinkedIn et X : à tester d'un clic une fois le domaine en ligne | idem | Mise en ligne |
| I | Juriste : usage commercial de l'offre gratuite de Cloudflare, clause 2.2.1 (h) | `docs/JOURNAL-licences.md` P12 | Juriste |
| J | E-mail de révocation (P6), rétablissement manuel après litige gagné (P7), vérifications du déploiement de l'API (P9) | `docs/JOURNAL-licences.md` | Licences |
| K | Phase 12 : retirer les crochets `window.__glassSite`, en-têtes de sécurité (CSP…), déploiement Cloudflare | `prompts/12-deploiement.md` | Mise en ligne |
| L | Aperçu : `https://legacycorp.vercel.app/` à repasser en privé ou supprimer après les retours des associés | — | Vous |
