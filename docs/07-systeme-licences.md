# Système de paiement et de licences — Spécification

Version 0.16 — 2026-12-04 — **validée dans son principe, implémentation en cours**

Ce document est **autonome** : il sert au site de Legacy Corporation (fonctions `/api`) et aux
logiciels qui vérifient une licence (le module Pro de Clean Slate, Lyrics & Vocab plus tard).
Il ne suppose aucune connaissance du reste du dépôt du site.

Conventions : « DOIT », « NE DOIT PAS », « DEVRAIT » ont le sens de la RFC 2119. Les heures
sont en UTC, les dates en secondes Unix (entier). « base64url » = RFC 4648 §5, **sans
remplissage** `=`. Les montants sont des entiers en **unité mineure** de la devise
(centimes d'euro en test).

`[PROVISOIRE]` marque une valeur non définitive (prix, durées, limites). Aucune valeur
`[PROVISOIRE]` ne peut être vendue en production (§ 6.2).

---

## 1. Périmètre

| Produit | Identifiant `prd` | Dans cette version |
|---|---|---|
| Clean Slate Community | `clean-slate` | Licence **MIT**, gratuit, open source. **Aucune licence à saisir, aucune donnée envoyée.** Hors de ce système. |
| Clean Slate Pro | `cleanslate-pro` | **Seul produit sous licence.** Module **propriétaire** (dépôt privé séparé) qui ajoute des fonctions avancées à Clean Slate. Payant **par poste**, prix `[PROVISOIRE]`. Pro n'existe pas encore : il n'est vendable qu'en **mode test (démonstration)**. La vérification de licence se fait **dans ce module fermé**, jamais dans le code MIT. |
| Lyrics & Vocab | `lyrics-vocab` | Accès sur invitation, **pas de licence** pour l'instant. Extension future : § 12. |
| Kratos | `kratos` | Rien à vendre : refus `not_for_sale`. |
| Cybersécurité, sur mesure | — | Sur devis (formulaire de contact du site), hors de ce système. |

Hors périmètre de la v1 : licence gratuite ou essai (voir § 8.8), abonnements récurrents,
comptes clients avec mot de passe, facturation et TVA (à traiter avec un comptable avant la
production), remboursement initié par le site (un remboursement fait chez le prestataire
révoque la licence, § 7.2).

## 2. Vue d'ensemble

```text
 Navigateur (site statique)            Worker Cloudflare /api/*           Prestataires
 ───────────────────────────           ───────────────────────            ─────────────
 Boutique + panier (localStorage)
   │ POST /api/checkout ─────────────► recalcule les prix (catalogue)
   │                                   crée la commande (pending) ──────► page de paiement
   │ ◄──────────── { url } ───────────                                    hébergée
   │ redirection ─────────────────────────────────────────────────────────►│
   │                                   POST /api/webhook ◄──── notification signée
   │                                   vérifie, idempotent, commande → paid,
   │                                   crée les licences, e-mail ─────────► service d'e-mail
   │ ◄── retour success_url ───────────────────────────────────────────────┘
 Page de succès
   │ POST /api/order ────────────────► renvoie les licences de la commande (signées)

 Module Clean Slate Pro (fermé)
   │ POST /api/activate  ────────────► contrôle des postes, jeton d'activation signé
   │ POST /api/deactivate ───────────► libère un poste
   └ vérifie hors ligne licence + jeton avec les clés publiques embarquées (ECDSA P-256)
```

Principes :

1. **Le serveur est la seule source des prix.** Le navigateur n'envoie que des identifiants
   (produit, édition, postes, quantité).
2. **Seule la notification signée du prestataire** fait passer une commande à « payée ». Le
   retour du client sur la page de succès ne prouve rien.
3. **Les licences sont signées** (ECDSA P-256) : le module Pro les vérifie hors ligne, avec
   une clé publique, sans aucun secret.
4. **Le prestataire de paiement et le service d'e-mail sont derrière des interfaces** (§ 10)
   pour pouvoir en changer sans toucher au reste.
5. **Données minimales** : e-mail, licences, empreintes d'appareils hachées. Aucune donnée de
   carte ne transite par nos serveurs.
6. **Mode démonstration** : tant que `LICENCE_ENV=test`, toutes les réponses de l'API portent
   `"mode": "demonstration"` et le parcours affiche « Mode démonstration : aucun paiement
   réel » (§ 7.4).

## 3. Cryptographie

| Usage | Algorithme |
|---|---|
| Signature des licences et des jetons d'activation | **ECDSA sur la courbe P-256** (secp256r1, FIPS 186-4) avec **SHA-256** |
| Format de signature | **IEEE P1363** brut : `r ‖ s`, deux entiers big-endian de 32 octets, **64 octets** au total (pas de DER) |
| Empreinte d'appareil (calculée par le logiciel) | SHA-256 |
| Empreinte d'appareil stockée, IP pour les limites | HMAC-SHA256 avec un secret serveur (« poivre ») |
| Secret de commande | 32 octets aléatoires (CSPRNG), stocké **haché** SHA-256 |
| Identifiants | préfixe + 26 caractères base32 Crockford de 16 octets aléatoires (128 bits) |
| Comparaisons de secrets | à temps constant |

Pourquoi P-256 : les logiciels Windows (C#/.NET 8, Rust) la vérifient **nativement** avec
Windows CNG (BCrypt), sans dépendance ajoutée ; et le format P1363 est celui qu'attend
`BCryptVerifySignature`.

Deux propriétés d'ECDSA à connaître :

- **Signature non déterministe** : signer deux fois la même charge donne deux signatures
  différentes, toutes deux valides. Une licence n'est donc **pas identifiée par son texte**
  mais par son champ `lid`. Le texte renvoyé par la page de succès et celui de l'e-mail
  peuvent différer : ils sont équivalents.
- **Malléabilité** : `(r, s)` et `(r, n − s)` sont toutes deux valides. Même conséquence :
  aucun traitement ne repose sur l'unicité d'une signature.

### 3.1 Identifiants de clé (`kid`) et rotation

- Chaque paire de clés P-256 porte un `kid` : `[a-z0-9-]{1,32}`, par exemple `test-2026-12`
  ou `prod-2027-01`.
- La **clé privée** n'existe que dans les variables d'environnement du serveur
  (`LICENCE_SIGNING_KID`, `LICENCE_SIGNING_KEY`). Elle n'est jamais dans un dépôt, un
  document, un journal ni une sauvegarde.
- Les **clés publiques** sont publiées dans un fichier JSON (§ 3.2) et **embarquées** dans
  le module Pro (liste épinglée, **plusieurs clés possibles**). Un logiciel ne télécharge
  jamais de clé publique.
- **Rotation** : on génère une nouvelle paire ; on livre une mise à jour du module qui
  embarque la nouvelle clé publique **en plus** des anciennes ; **puis** on bascule la
  signature sur le nouveau `kid`. Les anciennes clés publiques restent embarquées tant que
  des licences signées avec elles circulent. Le serveur re-signe toujours avec le `kid`
  courant quand il renvoie une licence.
- **Compromission** d'une clé privée : retrait de son `kid` du module (mise à jour),
  re-signature et renvoi par e-mail de toutes les licences actives.
- **Environnements séparés** : les `kid` de test commencent par `test-`. Une version publiée
  du module **NE DOIT PAS** embarquer de clé de test, et **DOIT** refuser un champ `env`
  différent de `"production"`.

### 3.2 Fichier des clés publiques

```json
{
  "keys": [
    { "kid": "test-2026-12", "env": "test", "alg": "ES256-P1363",
      "kty": "EC", "crv": "P-256",
      "x": "<32 octets en base64url, 43 caractères>",
      "y": "<32 octets en base64url, 43 caractères>",
      "retired": false }
  ]
}
```

`x` et `y` sont les coordonnées du point public (format JWK, RFC 7518 § 6.2.1). Pour
l'importer :

- **Node.js** : `crypto.createPublicKey({ key: { kty, crv, x, y }, format: 'jwk' })`.
- **.NET 8** : `ECDsa.Create(new ECParameters { Curve = ECCurve.NamedCurves.nistP256,
  Q = new ECPoint { X = x, Y = y } })`, puis `VerifyData(données, signature,
  HashAlgorithmName.SHA256)` (format par défaut : `IeeeP1363FixedFieldConcatenation`).
- **CNG / Rust** : blob `BCRYPT_ECCPUBLIC_BLOB` = en-tête `BCRYPT_ECCKEY_BLOB`
  (`dwMagic = BCRYPT_ECDSA_PUBLIC_P256_MAGIC`, `cbKey = 32`) suivi de `X ‖ Y` ;
  `BCryptImportKeyPair`, puis `BCryptVerifySignature` sur le **haché SHA-256** des données
  (sans informations de remplissage) et la signature de 64 octets.

## 4. Format de la clé de licence

### 4.1 Syntaxe

```text
LCL1.<kid>.<charge>.<signature>
```

- `LCL1` : préfixe fixe (« Legacy Corp Licence », version 1 du format).
- `<kid>` : identifiant de la clé de signature (§ 3.1).
- `<charge>` : base64url du JSON UTF-8 de la charge utile (§ 4.2).
- `<signature>` : base64url des **64 octets** de la signature ECDSA P-256/SHA-256, au format
  P1363, des **octets ASCII** de la chaîne `LCL1.<kid>.<charge>` (préfixe et `kid` compris :
  ils sont couverts par la signature).

Longueur typique : 300 à 400 caractères. La licence est faite pour être **copiée-collée** ou
importée depuis un fichier `.lic` (même contenu, une ligne, UTF-8) ; elle n'est pas faite
pour être tapée. Un logiciel DOIT ignorer les espaces et retours à la ligne en tête et en
fin.

### 4.2 Charge utile

```json
{
  "v": 1,
  "typ": "licence",
  "env": "test",
  "lid": "lic_01JDZ4K8Q9M2V7X3T5W6Y8B0CA",
  "prd": "cleanslate-pro",
  "edn": "standard",
  "seats": 3,
  "eml": "client@example.com",
  "iat": 1796083200,
  "exp": null
}
```

| Champ | Type | Sens |
|---|---|---|
| `v` | entier | Version de la charge : `1`. Un logiciel refuse une version inconnue. |
| `typ` | chaîne | Toujours `"licence"` (empêche de confondre avec un jeton d'activation). |
| `env` | chaîne | `"test"` ou `"production"`. |
| `lid` | chaîne | Identifiant unique de la licence (`lic_` + 26 car.). |
| `prd` | chaîne | Produit : `cleanslate-pro` dans cette version. |
| `edn` | chaîne | Édition (§ 6.1) : `standard` dans cette version. |
| `seats` | entier ≥ 1 | Nombre de postes (appareils activés simultanément). |
| `eml` | chaîne | E-mail du titulaire, en minuscules. Affiché par le module (« Licence de … »), dissuade le partage. |
| `iat` | entier | Date d'émission. |
| `exp` | entier ou `null` | Fin de validité ; `null` = sans limite de durée. |

Les champs sont produits dans cet ordre, sans espaces, mais **un vérificateur NE DOIT PAS
dépendre de l'ordre ni de la forme** : il vérifie la signature sur les octets reçus, puis
décode. Un champ inconnu est ignoré (compatibilité ascendante) ; un champ obligatoire absent
ou mal typé rend la licence invalide.

### 4.3 Vérification hors ligne (module Pro)

Dans cet ordre ; tout échec rend la licence invalide :

1. Retirer les blancs en tête et en fin ; découper en exactement 4 parties sur `.` ;
   préfixe = `LCL1`.
2. `kid` présent dans la liste épinglée du module et non retiré.
3. Décoder `<signature>` : **exactement 64 octets** (une signature DER est refusée).
4. Vérifier ECDSA P-256/SHA-256 sur les octets ASCII de `LCL1.<kid>.<charge>` avec la clé
   publique du `kid`.
5. Décoder `<charge>` (base64url → UTF-8 → objet JSON), taille ≤ 2 Kio.
6. `v == 1`, `typ == "licence"`, `env` conforme à la version du module, `prd ==
   "cleanslate-pro"`, `seats` entier ≥ 1 — **dans cet ordre** : quand plusieurs contrôles
   échouent, la raison du refus est celle du premier (par exemple `environnement` si `env` et
   `prd` sont faux tous les deux). L'ordre ne change rien à la sécurité (la licence est refusée
   dans tous les cas) ; il rend les raisons attendues des vecteurs de test déterministes.
7. Si `exp` n'est pas `null` : `maintenant < exp`.

Une licence valide **ne suffit pas** : il faut aussi un jeton d'activation valide pour
l'appareil (§ 5).

## 5. Activation par poste

Un **poste** = un appareil sur lequel la licence est activée. Une licence de `seats` postes
peut avoir au plus `seats` activations **actives** en même temps.

### 5.1 Empreinte d'appareil

Calculée **par le module Pro**. Le `MachineGuid` n'est **jamais** envoyé ni stocké en clair,
ni par le logiciel, ni par le serveur :

```text
dfh = base64url( SHA-256( UTF-8( "LC-DEVICE-v1|" + prd + "|" + machine_guid ) ) )
```

- `machine_guid` : la valeur `MachineGuid` de la clé de registre
  `HKLM\SOFTWARE\Microsoft\Cryptography`, en **minuscules**, sans accolades ni espaces.
- Le produit est inclus : la même machine a des empreintes différentes pour deux produits
  (pas de corrélation entre produits).
- `dfh` fait 43 caractères.
- Le serveur stocke `HMAC-SHA256(SERVER_PEPPER, "device|" + dfh)` et non `dfh` : une fuite
  de la base ne donne pas d'empreintes réutilisables.

**Limites connues** (voir aussi le modèle de menaces, M8 et M9) :

- **Réinstaller Windows change le `MachineGuid`** : la machine devient un nouvel appareil.
  L'utilisateur libère l'ancien poste (§ 8.5, second mode) ou en consomme un autre.
- **Des machines virtuelles clonées gardent le même `MachineGuid`** : elles comptent pour
  **un seul poste**. C'est une faille de comptage acceptée.
- Un administrateur de la machine peut modifier `MachineGuid` (par exemple pour copier
  l'identité d'une machine activée).

### 5.2 Format du jeton d'activation

```text
LCA1.<kid>.<charge>.<signature>
```

Même construction que la licence (§ 4.1) avec le préfixe `LCA1` ; la signature couvre
`LCA1.<kid>.<charge>`. Charge utile :

```json
{
  "v": 1,
  "typ": "activation",
  "env": "test",
  "aid": "act_01JDZ5A1B2C3D4E5F6G7H8J9KM",
  "lid": "lic_01JDZ4K8Q9M2V7X3T5W6Y8B0CA",
  "prd": "cleanslate-pro",
  "edn": "standard",
  "dev": "<dfh, 43 caractères>",
  "iat": 1796083200,
  "rfa": 1796688000,
  "exp": 1798675200
}
```

| Champ | Sens |
|---|---|
| `aid` | Identifiant de l'activation (`act_` + 26 car.). |
| `lid`, `prd`, `edn` | Recopiés de la licence. |
| `dev` | Empreinte `dfh` de l'appareil (§ 5.1). |
| `iat` | Émission du jeton. |
| `rfa` | « Refresh after » : à partir de cette date, le module renouvelle le jeton dès qu'il est en ligne. |
| `exp` | Fin de validité du jeton = fin du **délai de grâce hors ligne**. |

Valeurs `[PROVISOIRE]` : `rfa = iat + 7 jours`, `exp = iat + 30 jours`, et `exp` ne dépasse
pas l'`exp` de la licence si elle en a une.

### 5.3 Vérification du jeton (module Pro)

Après une licence valide (§ 4.3) :

1. Préfixe `LCA1`, `kid` épinglé, signature de 64 octets valide (comme § 4.3, étapes 1 à 5).
2. `v == 1`, `typ == "activation"`, même `env`.
3. `lid` et `prd` égaux à ceux de la licence installée.
4. `dev` égal au `dfh` **recalculé sur cet appareil** (comparaison à temps constant).
5. `maintenant < exp` (tolérance d'horloge : 5 minutes).

### 5.4 Renouvellement et grâce hors ligne

- **En ligne**, si `maintenant ≥ rfa` : le module rappelle `POST /api/activate` avec la même
  licence et la même empreinte. Le serveur reconnaît l'appareil, **ne consomme pas de nouveau
  poste** et renvoie un jeton neuf avec le même `aid`.
- **Hors ligne** : le module fonctionne normalement jusqu'à `exp` (30 jours `[PROVISOIRE]`
  après la dernière activation réussie). Il DEVRAIT prévenir l'utilisateur 7 jours avant.
- **Après `exp`** sans renouvellement : les fonctions Pro se désactivent (Clean Slate
  Community continue de fonctionner normalement) et le module propose de se reconnecter.
- **Erreur réseau ou serveur** (`5xx`, délai dépassé) pendant un renouvellement : on garde le
  jeton actuel et on réessaie plus tard. Seules les réponses `licence_revoked`,
  `licence_expired` et `licence_not_found` invalident le jeton local.
- **Horloge reculée** : le module mémorise la plus grande date vue (`max(iat, dernière date
  observée)`). Si l'horloge du système est en retard de plus de 24 h sur cette valeur, il
  exige un renouvellement en ligne avant de réactiver les fonctions Pro.

Conséquence assumée : une licence révoquée (remboursement, fraude) reste utilisable **au plus
jusqu'à l'`exp` du dernier jeton** de chaque appareil (30 jours) si l'appareil reste hors
ligne.

### 5.5 Stockage local (module Pro)

Le module conserve la licence et le jeton d'activation dans un fichier de l'utilisateur
(Windows : `%LOCALAPPDATA%\Legacy Corporation\Clean Slate\pro-licence.json`), protégé par
DPAPI si possible. Ce n'est pas un secret critique : copié sur un autre appareil, le jeton
échoue au contrôle `dev` (§ 5.3).

## 6. Catalogue et prix

### 6.1 Fichier catalogue (source unique)

Le catalogue est un fichier JSON versionné avec le code des fonctions. Le serveur l'utilise
pour **recalculer tous les prix** ; le site le lit au moment de sa construction pour afficher
les fiches. Il n'existe aucune autre source de prix.

```json
{
  "currency": "eur",
  "products": {
    "cleanslate-pro": {
      "name": "Clean Slate Pro",
      "sellable": true,
      "editions": {
        "standard": {
          "name": "Clean Slate Pro",
          "prices": {
            "1": { "amount": 1000, "note": "indicatif" },
            "3": { "amount": 2500, "note": "indicatif" },
            "5": { "amount": 4000, "note": "indicatif" }
          },
          "licence_days": null
        }
      }
    },
    "clean-slate":  { "name": "Clean Slate Community", "sellable": false, "reason": "open_source" },
    "lyrics-vocab": { "name": "Lyrics & Vocab",        "sellable": false, "reason": "invitation" },
    "kratos":       { "name": "Kratos",                "sellable": false, "reason": "not_released" },
    "kratos-entreprise": {
      "name": "Kratos Entreprise", "sellable": true, "demo_only": true,
      "editions": { "standard": {
        "name": "Kratos — licence entreprise",
        "seat_label": ["installation", "installations"],
        "maintenance": "Maintenance payante, sur devis",
        "prices": { "1": { "amount": 280000, "note": "indicatif", "source": "…" } },
        "licence_days": null } }
    },
    "lyrics-vocab-pack": {
      "name": "Lyrics & Vocab — Pack toutes les langues", "sellable": true, "demo_only": true,
      "editions": { "standard": {
        "seat_label": ["appareil", "appareils"],
        "prices": { "1": { "amount": 1000, "note": "indicatif" } },
        "licence_days": null } }
    }
  }
}
```

- `prices` : clé = nombre de postes autorisé ; `amount` = prix TTC en unité mineure de
  `currency` ; `note` porte le marqueur `[PROVISOIRE]`. Les trois montants ci-dessus sont des
  **valeurs de démonstration `[PROVISOIRE]`**, pas des prix décidés (décision du 2026-12-01).
- `licence_days` : durée de validité d'une licence (`null` = sans limite de durée).
- `demo_only: true` (décision du 2026-12-03) : produit vendable **seulement en démonstration**
  (mode test, dont la démonstration en ligne) ; **refusé en vente réelle** (`not_for_sale`),
  quel que soit son prix. Mêmes protections que Clean Slate Pro : clé `test-demo-…` en ligne,
  licences sans valeur, purge à 30 jours, limites (§ 14 ter).
- `seat_label` : unité affichée du nombre de postes (`[singulier, pluriel]`, « poste » par
  défaut) ; `maintenance`, `description`, `source` : textes pour le site, sans effet sur le prix.
- **Produits de démonstration** (`demo_only`, note « indicatif », paiement unique, licence à vie) :
  - `kratos-entreprise` — **Kratos, licence entreprise** : 1 serveur (1 poste = 1 installation
    chez le client), utilisateurs illimités ; **2 800 €** = 3 000 USD au taux de référence de
    la BCE du **2026-12-03** (1 EUR = 1,0827 USD ; 2 770,85 € arrondis à la centaine ; source :
    https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml), montant validé par le
    porteur du projet ; « Maintenance payante, sur devis ».
  - `lyrics-vocab-pack` — **Lyrics & Vocab, Pack toutes les langues** : **10 €**, 1 appareil ;
    licence de démonstration seulement (aucune langue n'est réellement développée).
  - **Kratos Particulier** : gratuit et **sans licence** (comme Clean Slate Community) : absent
    du catalogue de vente ; aucune commande à 0 € n'est prévue.
  - Services (cybersécurité, développement sur mesure) : hors catalogue, « sur devis ».
- **Panier de plusieurs produits** : une seule commande `/api/checkout`, un total (somme des
  lignes), puis **une licence par unité de chaque ligne** (`quantity`), chacune pour son
  produit (`prd`) et son nombre de postes (testé : Pro 3 postes + Kratos Entreprise + Pack).
- Devise : `eur` en test. Le XOF viendra plus tard, avec un adaptateur FedaPay (§ 10.1).

### 6.2 Règle du provisoire

Si `LICENCE_ENV=production`, un prix qui porte le marqueur `[PROVISOIRE]` (dans son entrée,
ou dans l'édition elle-même) est refusé par `/api/checkout` (`not_for_sale`). Le marqueur est
la seule règle : il suffit de le retirer d'un prix décidé pour le rendre vendable. Rien ne peut
donc être vendu pour de vrai tant que les prix de Pro ne sont pas décidés.

**Prix « indicatif »** (décision du 2026-12-02, démonstration en ligne) : un prix dont la note
contient `indicatif` (`"note": "indicatif"`) se vend **en mode test seulement**, ce qui
comprend l'achat de démonstration du site **public** (`DEMO_PUBLIC=1` impose `LICENCE_ENV=test`,
§ 14 ter ; décision maintenue le 2026-12-03, testé) ; en **vente réelle**
(`LICENCE_ENV=production`), il est refusé exactement comme un prix `[PROVISOIRE]`
(`not_for_sale`). Les trois
prix de Clean Slate Pro (10, 25, 40 €) portent cette note : ils restent invendables pour de vrai
tant qu'un prix définitif, sans note, ne les remplace pas.

## 7. Commandes, paiement et notifications

### 7.1 Cycle de vie d'une commande

```text
pending ──(notification « payé » vérifiée)──► paid ──(remboursement total)──► refunded
   │                                            │                                │
   │                                            └──(rétrofacturation)──► disputed ◄┘
   └──(paiement échoué / session expirée)──► failed | expired
```

Une transition n'est appliquée que depuis l'état attendu (`UPDATE … WHERE status = 'pending'`),
ce qui rend toute notification rejouée sans effet.

### 7.2 Effets

- `pending → paid` (une seule fois, dans une transaction) : contrôle que **montant et devise
  payés = montant et devise de la commande** ; création d'une licence par unité achetée
  (contrainte d'unicité `(order_id, line_no, unit_no)`) ; puis envoi de l'e-mail de licences.
- `paid → refunded` (remboursement **total**) : toutes les licences de la commande passent
  `revoked` (`revoked_reason = refund`), leurs activations aussi ; les logiciels l'apprennent
  au prochain renouvellement (§ 5.4).
- **Remboursement partiel** : la licence est **conservée** (décision du 2026-12-01) ; aucun
  changement d'état.
- `paid | refunded → disputed` (**rétrofacturation**, litige bancaire formel) : licences et
  activations révoquées (`revoked_reason = dispute`). Les simples demandes de renseignements de
  la banque (avant litige formel) ne changent rien. Un litige qui ne peut pas être relié à une
  commande est journalisé « à traiter à la main ». Un litige gagné ne rétablit pas la licence
  automatiquement (procédure manuelle, § 7.5).
- **Le client est prévenu par e-mail** de toute révocation (remboursement total ou
  rétrofacturation) : ton neutre, motif, référence de commande, et marche à suivre s'il pense à
  une erreur (formulaire de contact du site, avec la référence). L'e-mail ne contient aucune
  clé de licence. Il n'est envoyé que si des licences viennent effectivement d'être révoquées :
  ni pour un rejeu, ni pour un litige arrivant après un remboursement total (clé d'idempotence
  `revocation:<commande>:<motif>`). Remboursement partiel : aucun e-mail de notre part.
- Montant ou devise différents : la commande passe en `failed` (`amount_mismatch`), alerte
  dans les journaux, aucune licence.

### 7.3 Retour sur le site

L'URL de succès transmise au prestataire contient l'identifiant de commande et un **secret de
commande** (32 octets aléatoires, base64url), dont seul le haché est stocké :

```text
<SITE_URL>/boutique/succes/?commande=ord_…&secret=…
```

La page de succès appelle `POST /api/order`, affiche les licences, puis efface les paramètres
de l'URL (`history.replaceState`). Elle est servie avec `Referrer-Policy: no-referrer`. Le
secret permet d'afficher les licences pendant **7 jours** `[PROVISOIRE]` ; ensuite, seul
l'e-mail les contient.

### 7.4 Mode démonstration

Tant que `LICENCE_ENV=test` :

- **toutes** les réponses de l'API (succès et erreurs, toutes les routes) portent
  `"mode": "demonstration"` (décision du 2026-12-02) ;
- la boutique, le panier, la page de succès et l'e-mail affichent clairement **« Mode
  démonstration : aucun paiement réel »** ;
- l'objet de l'e-mail commence par `[DÉMONSTRATION]` ;
- les licences portent `env: "test"` et sont signées avec un `kid` `test-…` : elles ne
  peuvent pas fonctionner dans une version publiée du module.

En production, le champ vaut `"mode": "production"`.

### 7.5 Rétablissement manuel après un litige gagné

Décision du 2026-12-01 : un litige gagné ne rétablit **jamais** la licence automatiquement.
Procédure, sur le poste d'administration (fichier de secrets pointant vers la base voulue) :

1. Vérifier chez le prestataire que le litige est bien clos en faveur du vendeur.
2. Afficher l'état, sans rien modifier :
   `node api/_outils/retablir-licence.mjs --commande ord_…`
3. Rétablir : `node api/_outils/retablir-licence.mjs --commande ord_… --confirmer`.
   Seules les licences révoquées **pour litige** d'une commande `disputed` redeviennent
   actives ; la commande repasse `paid`. Un remboursement total n'est jamais annulé par cet
   outil.
4. Les postes révoqués ne sont pas rétablis : le client réactive ses appareils avec la même
   licence (aucun poste n'est consommé en double).
5. Prévenir le client (réponse à son message ou e-mail manuel) et consigner l'opération.

## 8. API

### 8.1 Conventions communes

- Base : `<SITE_URL>/api/`. Même origine que le site : **aucun en-tête CORS** n'est émis (les
  logiciels ne sont pas des navigateurs et n'en ont pas besoin).
- Requêtes `POST`, corps JSON, `Content-Type: application/json` obligatoire (sinon `415`),
  taille ≤ 8 Kio (sinon `413`). Exception : `/api/webhook` (corps brut, ≤ 256 Kio).
- Réponses JSON UTF-8, `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`.
- Erreur :

```json
{ "error": { "code": "seat_limit_reached", "message": "Texte lisible en français." }, "mode": "demonstration" }
```

  `mode` (`demonstration` ou `production`) figure dans **toutes** les réponses JSON de l'API,
  succès et erreurs (§ 7.4).

  Le `code` est stable et sert aux logiciels ; le `message` peut changer. Certaines erreurs
  portent des champs en plus (indiqués ci-dessous).
- `429 rate_limited` porte l'en-tête `Retry-After` (secondes).

### 8.2 `POST /api/checkout`

Crée une commande et renvoie l'URL de la page de paiement hébergée.

Requête :

```json
{
  "items": [
    { "product": "cleanslate-pro", "edition": "standard", "seats": 3, "quantity": 1 }
  ]
}
```

- 1 à 10 lignes ; `quantity` de 1 à 10 ; `seats` doit être une clé de `prices`.
- Aucun prix, aucun total n'est accepté du client : s'il y en a, ils sont **ignorés**.
- L'e-mail est saisi sur la page de paiement du prestataire et récupéré à la notification.

Réponse `200` :

```json
{ "order_id": "ord_01JDZ…", "url": "https://checkout.<prestataire>/…", "amount": 2500, "currency": "eur", "mode": "demonstration" }
```

- `amount` : montant **total** de la commande en unité mineure (centimes), **calculé par le
  serveur** depuis `api/_data/catalogue.json` (somme de `prices["<postes>"].amount × quantity`),
  identique au montant transmis au prestataire. `currency` : code ISO 4217 en minuscules (`eur`
  en démonstration). Ces champs servent **à l'affichage seulement** (les mêmes sont renvoyés
  par `/api/order` pour tous les statuts, § 8.4 : c'est par là que la page de paiement simulé
  les obtient) : le montant facturé est celui que le serveur a enregistré, jamais une valeur
  renvoyée par une page.

Erreurs : `400 invalid_request`, `400 unknown_product`, `400 invalid_option` (édition ou
postes inexistants), `400 not_for_sale` (Community, Kratos, Lyrics & Vocab, provisoire en
production), `400 cart_too_large`, `429 rate_limited`, `502 provider_error`.

### 8.3 `POST /api/webhook`

Appelé **uniquement par le prestataire**. L'adaptateur du prestataire (§ 10.1) lit le
**corps brut** et les en-têtes.

1. Vérifie la signature selon le prestataire (secret de notification, horodatage dans une
   fenêtre de 5 minutes quand le prestataire en fournit un, comparaison à temps constant).
   Échec : `400 invalid_signature`, rien n'est enregistré.
2. Si `webhook_events (provider, event_id)` existe déjà : `200 {"received": true,
   "duplicate": true}` sans autre effet.
3. Si l'adaptateur l'exige (prestataires dont la notification ne porte pas un statut fiable),
   **interroge l'API du prestataire** pour connaître le statut réel.
4. Applique la transition (§ 7.1) **et** enregistre l'événement dans la même transaction.
   Événements non pertinents : enregistrés et ignorés, `200`.

Réponses : `200` dès que l'événement est traité ou ignoré ; `500` si la base est
indisponible (le prestataire réessaiera ; l'événement n'ayant pas été enregistré, il sera
traité au nouvel essai). L'idempotence repose sur deux verrous indépendants : la table
`webhook_events` et la transition conditionnelle de la commande.

### 8.4 `POST /api/order`

Requête : `{ "order_id": "ord_…", "secret": "…" }`

Réponses :

- `200` commande payée :

```json
{
  "status": "paid",
  "amount": 2500,
  "currency": "eur",
  "mode": "demonstration",
  "email": "client@example.com",
  "email_sent": true,
  "licences": [
    { "licence": "LCL1.test-2026-12.eyJ…", "licence_id": "lic_…", "product": "cleanslate-pro",
      "product_name": "Clean Slate Pro", "edition": "standard", "seats": 3, "expires_at": null }
  ]
}
```

- `email_sent` : vrai seulement si l'e-mail de licences est réellement parti (faux avec
  l'adaptateur `aucun` de la démonstration en ligne) ; la page de succès adapte son message.
- `202 {"status": "pending", "amount": …, "currency": …, "mode": …}` : notification pas
  encore reçue ; la page de succès réessaie (toutes les 2 s, 30 fois au plus). La page de
  paiement simulé appelle aussi `/api/order` (elle a `commande` et `secret` dans son adresse)
  pour afficher le montant : réponse `202 pending` avant le paiement.
- `200 {"status": "failed" | "expired" | "refunded" | "disputed", "amount": …, "currency": …, "mode": …}`.
- `amount` et `currency` sont présents **pour tous les statuts** : montant total **enregistré en
  base** à la création de la commande (centimes, calculé par le serveur, § 8.2) et devise en
  minuscules. Affichage seulement ; le montant ne vient jamais d'un stockage du navigateur.
  Absents des réponses d'erreur (`404`, `410`, `429`).
- `404 order_not_found` (identifiant inconnu **ou** secret faux : même réponse), `410
  order_secret_expired` (plus de 7 jours), `429 rate_limited`.

### 8.5 `POST /api/activate`

Active la licence sur un appareil, ou renouvelle le jeton d'un appareil déjà activé.

Requête :

```json
{
  "licence": "LCL1.test-2026-12.eyJ…",
  "device": { "hash": "<dfh>", "label": "PC-BUREAU" },
  "app": { "product": "cleanslate-pro", "version": "1.0.0" }
}
```

- `device.hash` : `dfh` (§ 5.1), 43 caractères base64url.
- `device.label` : facultatif, ≤ 64 caractères, affiché à l'utilisateur pour reconnaître ses
  postes (le module propose le nom de la machine, l'utilisateur peut le modifier ou le
  vider).

Traitement : vérification de la licence (§ 4.3, côté serveur, avec l'`env` du serveur) ;
recherche de la licence en base par `lid` ; si l'appareil a déjà une activation active →
renouvellement ; sinon, **sous verrou transactionnel par licence**, comptage des activations
actives et création si `actives < seats`.

Réponse `200` :

```json
{
  "activation": "LCA1.test-2026-12.eyJ…",
  "activation_id": "act_01JDZ…",
  "renewed": false,
  "seats": { "used": 1, "total": 3 },
  "refresh_after": 1796688000,
  "expires_at": 1798675200
}
```

Erreurs :

| HTTP | `code` | Cas | Champs en plus |
|---|---|---|---|
| 400 | `invalid_licence` | format ou signature invalide | — |
| 400 | `unknown_key_id` | `kid` inconnu du serveur | — |
| 400 | `wrong_environment` | licence de test sur le serveur de production (ou l'inverse) | — |
| 400 | `wrong_product` | `app.product` ≠ `prd` de la licence | — |
| 400 | `invalid_device` | `device.hash` mal formé | — |
| 404 | `licence_not_found` | signature valide mais licence absente de la base | — |
| 403 | `licence_revoked` | licence révoquée (remboursement, fraude) | — |
| 403 | `licence_expired` | `exp` dépassé | — |
| 409 | `seat_limit_reached` | tous les postes sont pris | `activations: [{ "id", "label", "created_at", "last_seen_at" }]` |
| 429 | `rate_limited` | trop de tentatives | — |

Avec `seat_limit_reached`, le module affiche la liste des postes et propose d'en libérer un
(§ 8.6, second mode). Dans cette liste, `created_at` et `last_seen_at` sont des dates **ISO 8601
en UTC** (`"2026-12-04T10:15:00.000Z"`), à convertir en heure locale pour l'affichage ;
`refresh_after` et `expires_at` de la réponse `200` sont, eux, des **secondes Unix**.

### 8.6 `POST /api/deactivate`

Libère un poste. Deux modes :

- Depuis l'appareil lui-même : `{ "activation": "LCA1.…" }` (jeton signé, même expiré).
- Depuis un autre appareil (poste perdu, Windows réinstallé) :
  `{ "licence": "LCL1.…", "activation_id": "act_…" }`.

Réponse `200` : `{ "deactivated": true, "seats": { "used": 0, "total": 3 } }`.

Libérer un poste est **limité à 3 fois par licence sur 30 jours glissants** `[PROVISOIRE]`,
pour empêcher de « faire tourner » une licence entre de nombreux appareils.

Erreurs : `400 invalid_licence`, `400 invalid_token`, `400 unknown_key_id`, `400
wrong_environment`, `404 activation_not_found`, `409 already_deactivated`, `429
deactivation_limit`, `429 rate_limited`. `/api/deactivate` ne renvoie **jamais**
`licence_not_found`, `licence_revoked` ni `licence_expired` : après la purge d'une licence (30
jours en démonstration), il répond `activation_not_found` ; après une révocation (les postes sont
révoqués avec elle), `already_deactivated`. C'est l'appel suivant à `/api/activate` qui répond
`licence_not_found` / `licence_revoked` / `licence_expired` et fait effacer la licence. Un
logiciel peut toutefois traiter ces trois codes comme sur `/api/activate` (par prudence).

Conduite du logiciel après « Libérer ce poste » **depuis l'appareil** (précisé le 2026-12-04) :

| Réponse | État local |
|---|---|
| `200` | supprimer le jeton (et la licence si l'utilisateur l'a demandé) |
| `404 activation_not_found`, `409 already_deactivated` | le poste est déjà libre côté serveur : supprimer le jeton (et la licence si demandé), comme pour `200` |
| `400 invalid_token`, `400 unknown_key_id`, `400 wrong_environment` | jeton inutilisable : le supprimer |
| `429 deactivation_limit` | **ne rien supprimer** (le poste reste occupé) ; afficher le message (3 libérations par 30 jours) |
| `429 rate_limited`, erreur réseau, `5xx` | **ne rien supprimer** ; réessayer plus tard |

Supprimer la licence n'est jamais nécessaire pour libérer le poste : la garder permet de
réactiver plus tard (même appareil ou autre).

### 8.7 Limites contre les abus `[PROVISOIRE]`

Compteurs en base par fenêtre fixe ; l'adresse IP n'est jamais stockée en clair
(`HMAC-SHA256(SERVER_PEPPER, "ip|" + ip)`, conservé 48 h).

| Point d'entrée | Limites (production, test) | Démonstration en ligne (§ 14 ter) |
|---|---|---|
| `/api/checkout` | 20 / h / IP | **30 / jour / IP** ; **1 000 / jour au total** |
| `/api/simulateur` | 20 / h / IP | 60 / jour / IP |
| `/api/order` | 60 / h / IP | idem |
| `/api/activate` | 30 / h / IP ; 20 / h / licence | idem |
| `/api/deactivate` | 30 / h / IP ; 3 libérations / 30 j / licence | idem |
| `/api/webhook` | aucune (signature obligatoire) | idem |

Le plafond global répond `429 rate_limited` avec le message « La démonstration a atteint sa
limite du jour, réessayez demain. ».

**Recette locale du site** (`LOCAL_QA_LIMITS=1`, posé par `npm run site`) : 1 000 / h pour
chaque limite. Accepté **seulement** en mode test, hors démonstration en ligne, avec un
`SITE_URL` sur la machine locale (`127.0.0.1`, `localhost`) ; sinon la configuration est
refusée. Remise à zéro des compteurs de la base locale : `npm run compteurs-zero` (refusé en
production et sur une base de démonstration).

### 8.8 Retirés de la v1, prévus pour plus tard

Pour réduire la surface d'attaque, la v1 n'a **ni licence gratuite, ni vérification
d'e-mail, ni renvoi de licence en libre service** :

- `POST /api/free-license` et `POST /api/verify-email` pourront revenir pour un **essai
  gratuit de Clean Slate Pro** (licence `edn: "essai"` à durée courte, une par e-mail, lien de
  vérification à usage unique de 30 minutes placé dans le fragment `#` de l'URL, réponse
  identique que l'e-mail soit connu ou non, plafond global d'e-mails par jour).
- `POST /api/resend-licence` (renvoi des licences d'un e-mail, réponse toujours `202`)
  pourra revenir avec un service d'e-mail en production. En attendant, une licence perdue se
  récupère par le formulaire de contact.

### 8.9 Codes d'erreur (récapitulatif)

| HTTP | Codes |
|---|---|
| 400 | `invalid_request`, `invalid_json`, `unknown_product`, `invalid_option`, `not_for_sale`, `cart_too_large`, `invalid_signature`, `invalid_licence`, `unknown_key_id`, `wrong_environment`, `wrong_product`, `invalid_device`, `invalid_token` |
| 403 | `licence_revoked`, `licence_expired` |
| 404 | `order_not_found`, `licence_not_found`, `activation_not_found`, `not_found` |
| 405 | `method_not_allowed` |
| 409 | `seat_limit_reached`, `already_deactivated` |
| 410 | `order_secret_expired` |
| 413 | `payload_too_large` |
| 415 | `unsupported_media_type` |
| 429 | `rate_limited`, `deactivation_limit` |
| 500 | `internal_error` |
| 502 | `provider_error` |
| 503 | `service_unavailable` |

## 9. E-mails

Un seul message dans la v1 : **les licences**, après paiement. En français, texte brut +
HTML simple, **sans image distante, sans pixel de suivi, sans lien de suivi de clic**. Il
contient les clés, le produit, le nombre de postes, la marche à suivre pour activer, et en
mode test la mention « Mode démonstration : aucun paiement réel ».

L'envoi passe par une interface (§ 10.2). Dans la v1, sans nom de domaine, seul l'adaptateur
`console` existe (messages écrits dans un dossier local). `licences.emailed_at` reste vide
tant que l'envoi n'a pas réussi ; une clé d'idempotence (`licences:<order_id>`) évite les
doublons chez un service d'e-mail qui la prend en charge.

## 10. Interfaces remplaçables

### 10.1 Prestataire de paiement

```text
createCheckout({ order, lines, successUrl, cancelUrl })
    → { providerRef, url }
verifyWebhook(rawBody: chaîne, headers)
    → { eventId, kind, providerRef?, paymentRef?, amount?, currency?, email? }
      // lève une erreur si la signature est invalide
    kind ∈ "payment_succeeded" | "payment_failed" | "checkout_expired" | "refunded"
         | "disputed" | "ignored"      // remboursement partiel → "ignored"
fetchPayment(providerRef)          // pour les prestataires qui l'exigent
    → { status, amount, currency, email }
requiresFetchAfterWebhook: booléen
```

Adaptateurs de la v1 : `stripe` (mode test, y compris un bac à sable créé par
`stripe sandbox create`, clés `rkcs_test_…`) et `simulateur`. Le simulateur sert aux tests et à
la **démonstration du cours, y compris en ligne** (décision du 2026-12-01) : il est **refusé dès
que `LICENCE_ENV` n'est pas `test`**, ne produit que des licences de test, et sa page
(`/boutique/paiement-demo/`) appelle `POST /api/simulateur`, qui fabrique une notification
signée et la confie à `/api/webhook` comme le ferait un prestataire. Il est sans état (session
reconstruite depuis la commande en base). Le reste du système ne connaît pas Stripe : tout ce
qui lui est propre (format des requêtes, signature, types d'événements, mode test) est dans
l'adaptateur. Le prestataire de production reste à choisir (Stripe n'est pas disponible au
Maroc) ; il s'ajoutera comme un nouvel adaptateur. Si sa notification ne fait pas foi,
`requiresFetchAfterWebhook: true` : le statut, le montant et l'e-mail sont alors relus par
`fetchPayment`, et un paiement encore en attente n'est pas enregistré (la notification
suivante sera traitée).

### 10.2 Service d'e-mail

```text
send({ to, subject, text, html, idempotencyKey }) → { id }
```

Adaptateur de la v1 : `console`. Resend ou Brevo quand un domaine existera.

## 11. Base de données

PostgreSQL. Schéma (identifiants : chaînes préfixées, § 3 ; hachés et HMAC en hexadécimal) :

```sql
CREATE TABLE orders (
  id                   text PRIMARY KEY,               -- ord_…
  env                  text NOT NULL CHECK (env IN ('test','production')),
  status               text NOT NULL CHECK (status IN ('pending','paid','failed','expired','refunded','disputed')),
  status_reason        text,
  provider             text NOT NULL,
  provider_ref         text UNIQUE,                    -- session de paiement chez le prestataire
  provider_payment_ref text,                           -- paiement (pour relier un remboursement)
  email                text,                           -- connu à la notification
  currency             text NOT NULL,
  amount_total         integer NOT NULL CHECK (amount_total >= 0),
  items                jsonb NOT NULL,                 -- lignes recalculées par le serveur
  secret_hash          text NOT NULL,                  -- SHA-256 (hex) du secret de commande
  created_at           timestamptz NOT NULL DEFAULT now(),
  paid_at              timestamptz
);

CREATE TABLE licences (
  id               text PRIMARY KEY,                   -- lic_…
  env              text NOT NULL,
  order_id         text NOT NULL REFERENCES orders(id),
  line_no          integer NOT NULL,
  unit_no          integer NOT NULL,
  product          text NOT NULL,
  edition          text NOT NULL,
  seats            integer NOT NULL CHECK (seats >= 1),
  email            text NOT NULL,
  issued_at        timestamptz NOT NULL,               -- = iat
  expires_at       timestamptz,                        -- = exp
  status           text NOT NULL DEFAULT 'active' CHECK (status IN ('active','revoked')),
  revoked_reason   text,
  emailed_at       timestamptz,
  UNIQUE (order_id, line_no, unit_no)
);

CREATE TABLE activations (
  id               text PRIMARY KEY,                   -- act_…
  licence_id       text NOT NULL REFERENCES licences(id),
  device_hmac      text NOT NULL,                      -- HMAC-SHA256(SERVER_PEPPER, "device|" + dfh), hex
  label            text CHECK (char_length(label) <= 64),
  status           text NOT NULL DEFAULT 'active' CHECK (status IN ('active','deactivated','revoked')),
  created_at       timestamptz NOT NULL DEFAULT now(),
  last_seen_at     timestamptz NOT NULL DEFAULT now(),
  deactivated_at   timestamptz
);
CREATE UNIQUE INDEX activations_poste_unique
  ON activations (licence_id, device_hmac) WHERE status = 'active';

CREATE TABLE webhook_events (
  provider         text NOT NULL,
  event_id         text NOT NULL,
  received_at      timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (provider, event_id)
);

CREATE TABLE rate_limits (
  bucket           text NOT NULL,                      -- ex. "activate:ip:<hmac hex>"
  window_start     timestamptz NOT NULL,
  hits             integer NOT NULL,
  PRIMARY KEY (bucket, window_start)
);
```

**Contrôle des postes sans concurrence** : la création d'une activation se fait dans une
transaction qui prend d'abord `pg_advisory_xact_lock(hashtextextended(licence_id, 0))`, puis
insère **seulement si** le nombre d'activations actives est inférieur à `seats`. Deux
activations simultanées de la même licence sont donc sérialisées ; l'index unique
`activations_poste_unique` empêche en plus deux activations actives du même appareil. Les
libérations utilisent le même verrou.

**Licences non stockées** : la base ne contient pas le texte des licences ; le serveur les
re-signe à la demande à partir des champs stockés (texte différent à chaque fois, § 3, mais
licence identique). Une fuite de la base ne livre donc pas de licences utilisables.

**Conservation** `[PROVISOIRE]`, à valider avec la politique de confidentialité :

| Donnée | Durée |
|---|---|
| `rate_limits` | 48 h |
| `webhook_events` | 90 jours |
| Commandes `pending` / `expired` / `failed` | 30 jours |
| Commandes payées, licences, activations | durée de la licence + durée légale de conservation comptable (à préciser par un juriste) |
| Activations désactivées | 12 mois (limite de libérations, litiges) |

La purge est faite par un outil (`api/_outils/purger.mjs`), à planifier en fin de projet.

**Démonstration en ligne** (§ 14 ter) : **30 jours** pour tout, quel que soit le statut —
commandes (avec l'adresse e-mail saisie, jamais utilisée pour un envoi), licences, postes,
notifications ; compteurs 48 h. Purge **quotidienne** par un Worker séparé à déclenchement planifié (§ 14 ter,
décision du 2026-12-03), **en secours** au fil des requêtes (au plus une fois par heure, verrou
en base), et à la main (`purger.mjs --demo`). S'y ajoute l'historique de restauration de
Neon (offre gratuite : **6 heures**, documentation Neon lue le 2026-12-02) : une donnée purgée
reste récupérable par l'administrateur de la base pendant 6 heures au plus.

## 12. Extension prévue : Lyrics & Vocab (vérification côté serveur)

Lyrics & Vocab tourne sur un serveur privé (FastAPI). Quand une licence sera introduite :

- **Même format** de licence (`prd: "lyrics-vocab"`), mêmes clés publiques ; le serveur
  FastAPI embarque la liste des clés publiques et vérifie les licences **localement** (§ 4.3),
  par exemple avec la bibliothèque Python `cryptography` : la signature P1363 (`r ‖ s`) se
  convertit en DER avec `encode_dss_signature(r, s)`, puis
  `public_key.verify(der, données, ec.ECDSA(hashes.SHA256()))`.
- **Poste = compte utilisateur** (ou appareil, à décider). Le serveur FastAPI calcule `dfh`
  avec un identifiant interne stable du compte à la place de `machine_guid`, appelle lui-même
  `POST /api/activate`, conserve le jeton côté serveur et le renouvelle (§ 5.4). Aucun secret
  de Legacy Corp n'est nécessaire sur ce serveur.
- Les invitations actuelles pourront devenir des licences d'une édition `invitation`
  (gratuite, émise par un outil d'administration, sans parcours public).

## 13. Modèle de menaces

| # | Menace | Parade | Risque résiduel |
|---|---|---|---|
| M1 | Prix modifié dans le navigateur | Prix recalculés côté serveur depuis le catalogue ; contrôle montant/devise à la notification | — |
| M2 | Fausse notification de paiement | Signature du prestataire vérifiée sur le corps brut ; requête de statut au prestataire si nécessaire | Fuite du secret de notification → rotation chez le prestataire |
| M3 | Rejeu d'une notification | `webhook_events` unique + transition conditionnelle + unicité des licences par unité | — |
| M4 | Obtenir une licence sans payer via la page de succès | Licences délivrées seulement si `paid` ; secret de commande haché, comparé à temps constant | — |
| M5 | Licence fabriquée ou modifiée (postes, date, produit) | Signature ECDSA P-256 sur préfixe + `kid` + charge ; clés publiques épinglées ; signature de 64 octets exactement | — |
| M6 | Licence de test (démonstration) utilisée en production | `env` signé, `kid` `test-` jamais embarqués en version publiée, le serveur refuse l'autre environnement ; démonstration en ligne : clé `test-demo-…` jamais dans `cles-publiques.json`, acceptée par la seule API de démonstration (§ 14 ter) et par les seules versions « démonstration » des logiciels, qui ne débloquent rien de réel (`cles-demo.json`, § 14 quater) | — |
| M7 | Partage d'une licence | Limite de postes à l'activation ; e-mail du titulaire dans la licence ; limite de libérations | Partage dans la limite des postes achetés |
| M8 | Jeton d'activation copié sur une autre machine | Jeton lié à l'empreinte de l'appareil (`MachineGuid` haché) | Un administrateur peut recopier le `MachineGuid` d'une machine activée |
| M9 | **Machines virtuelles clonées** | — | Elles partagent le même `MachineGuid` et ne comptent que pour **un poste** : faille de comptage acceptée |
| M10 | **Réinstallation de Windows** (perte de poste légitime) | Libération à distance (§ 8.6) | Consomme une des 3 libérations du mois |
| M11 | Usage prolongé hors ligne après révocation | Jeton à durée courte (30 j) | Jusqu'à 30 j d'usage après révocation |
| M12 | Recul de l'horloge pour prolonger la grâce | Plus grande date vue mémorisée ; tolérance 24 h | Effacement des données locales du module |
| M13 | Module Pro modifié pour sauter la vérification | Code du module **fermé** (la vérification n'est pas dans le code MIT) ; mais un contrôle local se contourne toujours. Le système **dissuade** les usages courants, il ne protège pas contre un pirate déterminé | Accepté |
| M14 | Clé publique remplacée dans le module | Clés embarquées dans le binaire signé du module | Même limite que M13 |
| M15 | Vol de la clé privée de signature | Uniquement en variable d'environnement de l'hébergeur ; jamais dans dépôt, docs, sauvegardes ; rotation (§ 3.1) | Compromission du compte de l'hébergeur |
| M16 | Fuite de la base | Pas de licences en clair, empreintes et IP en HMAC poivré, secrets de commande hachés | E-mails des clients exposés |
| M17 | Énumération (commandes, licences) | Réponses identiques (`404`) ; identifiants à 128 bits aléatoires | — |
| M18 | Injection SQL | Requêtes paramétrées uniquement | — |
| M19 | Déni de service, explosion des coûts | Limites par IP et par licence, corps ≤ 8 Kio | Attaque volumétrique : protections de l'hébergeur |
| M20 | Fuite de secrets par les journaux | Journalisation masquée (`api/_lib/journal.mjs`) : valeurs des variables secrètes, chaînes `postgres://`, clés `sk_`/`rk_`/`whsec_`, licences, jetons, e-mails et en-têtes `Bearer` remplacés, même dans les messages d'erreur de bibliothèques tierces ; erreurs internes génériques côté client | — |
| M21 | Requête forgée depuis un autre site (CSRF) | `Content-Type: application/json` obligatoire (requête non « simple » → pré-vérification CORS, aucun en-tête CORS émis) ; aucune authentification par cookie | — |
| M22 | Confusion du public entre démonstration et achat réel | Mention « Mode démonstration : aucun paiement réel » sur tout le parcours, objet d'e-mail préfixé, licences `env: "test"` | — |

## 14. Configuration (variables d'environnement)

Les secrets vivent **hors du dépôt** : en local dans un fichier d'environnement situé **en
dehors du dossier du projet** (il ne part ainsi ni dans une sauvegarde ni dans un dépôt), en
ligne dans les variables d'environnement de l'hébergeur.

| Variable | Secret | Rôle |
|---|---|---|
| `LICENCE_ENV` | non | `test` ou `production` |
| `SITE_URL` | non | Origine du site (URL de succès, liens des e-mails) |
| `LICENCE_SIGNING_KID` | non | `kid` de la clé courante |
| `LICENCE_SIGNING_KEY` | **oui** | Clé privée P-256, PKCS#8 DER en base64url |
| `SERVER_PEPPER` | **oui** | 32 octets aléatoires, base64url (HMAC des empreintes et des IP) |
| `DATABASE_URL` | **oui** | Connexion PostgreSQL. Neon : chaîne **« pooled »** (hôte en `-pooler`), recommandée par Neon pour les fonctions serverless ; compatible avec ce système, qui n'utilise que des verrous de transaction (`pg_advisory_xact_lock`), ni `SET`, ni `PREPARE`. En local : `pglite:` + dossier |
| `DATABASE_URL_DIRECT` | **oui** | Facultatif : chaîne **directe** de Neon, utilisée seulement par l'outil de migration (Neon recommande une connexion directe pour les migrations) |
| `PAYMENT_PROVIDER` | non | `stripe` ou `simulateur` |
| `STRIPE_SECRET_KEY` | **oui** | Clé secrète **de test** (`sk_test_…`) |
| `STRIPE_WEBHOOK_SECRET` | **oui** | Secret de signature des notifications (`whsec_…`) |
| `EMAIL_PROVIDER` | non | `console` (poste local : mémoire + fichiers hors du projet) ou `aucun` (démonstration en ligne : rien n'est envoyé) ; les deux sont refusés en production |
| `EMAIL_CONSOLE_DIR` | non | Dossier des e-mails « console », obligatoirement hors du projet |
| `EMAIL_FROM` | non | Expéditeur affiché |
| `DEMO_PUBLIC` | non | `1` : démonstration **en ligne** (§ 14 ter), verrouillée ; absent ailleurs |
| `LOCAL_QA_LIMITS` | non | `1` : limites larges de recette, machine locale et mode test seulement (§ 8.7) |

Changer `SERVER_PEPPER` invalide la reconnaissance des appareils déjà activés : il ne change
qu'en cas de compromission.

## 14 bis. Hébergement : Cloudflare Pages (site + fonctions de l'API)

Décisions du 2026-12-01 : hébergement final sur **Cloudflare** (offre gratuite) ; l'API est
servie par des **fonctions Cloudflare Pages, dans le même projet que le site, sur la même
adresse** : ni Worker séparé, ni CORS, ni domaine propre nécessaire. Aucun déploiement avant la
fin du projet.

- **Code portable, point d'entrée unique** : `api/worker.mjs`
  (`export default { fetch(request, env) }`) déclare explicitement les routes `/api/checkout`,
  `/webhook`, `/order`, `/activate`, `/deactivate`, `/simulateur` ; tout autre `/api/*` répond
  `404`. Ce code ne dépend pas de l'hébergeur : seule une fine couche d'adaptation lui est
  propre.
- **Couche d'adaptation Pages (à créer au déploiement, avec la session Site)** : un fichier
  `functions/api/[[path]].js` à la racine du projet Pages, du type
  `export const onRequest = (context) => worker.fetch(context.request, context.env);`, et un
  `_routes.json` dans le dossier publié limitant les fonctions à `/api/*`
  (`{"version": 1, "include": ["/api/*"], "exclude": []}`) : les pages statiques restent des
  requêtes « statiques », gratuites et illimitées. Vérifier au déploiement que le
  `_routes.json` déployé est bien celui-ci (Pages en génère un s'il détecte `functions/`).
- **Standards du web uniquement** dans le code déployé : WebCrypto pour ECDSA P-256 (signature
  P1363 native, vérifiée sur les vecteurs du § 15), HMAC-SHA256, SHA-256 et l'aléa ;
  `TextEncoder`, `btoa`/`atob` ; aucun import `node:` ni `Buffer` (un test le vérifie).
- **Configuration** : `context.env` (fonctions Pages) ou `env` (Workers) ; sous Node.js (serveur
  local, tests, outils), `process.env`. Secrets en ligne : `wrangler pages secret put <NOM>`
  (ou tableau de bord, « Encrypt »), **avant** le déploiement qui les utilise ; jamais dans les
  `vars` d'un fichier de configuration.
- **Base** : pilote Neon en HTTP (`neon()` et `sql.transaction([...])`), chaîne « pooled ».
  Verrou de transaction et concurrence vérifiés sur Neon, sous Node.js et dans le moteur
  Workers local (`workerd`). À vérifier au déploiement : l'intégration du paquet npm
  `@neondatabase/serverless` au code des fonctions (la documentation Pages ne la décrit pas
  explicitement).
- **Limites** : les requêtes aux fonctions Pages sont facturées comme des requêtes Workers et
  comptent dans le même quota (offre gratuite : 100 000 requêtes par jour, partagées) ; limite
  de calcul des Workers : 10 ms par requête, l'attente réseau ne comptant pas. Estimation
  (journal des licences, L6) : calcul propre ≤ 6,3 ms par route ; à confirmer après déploiement.
- **Aucun cookie ni script ajouté par Cloudflare** : à vérifier au déploiement sur les pages et
  les réponses de l'API (sinon, mettre à jour la page Confidentialité).
- **Adresse IP** (limites par IP) : en-tête `CF-Connecting-IP`. **À vérifier au déploiement**
  qu'un `CF-Connecting-IP` envoyé par le client est bien écrasé par Cloudflare. Les limites par
  licence n'en dépendent pas.
- **Développement local** : `api/_dev/serveur.mjs` (Node.js, port 5190) ;
  `api/_dev/wrangler-local.mjs` (moteur Workers local) avec `api/wrangler-local.jsonc`, qui ne
  sert qu'à ces essais locaux (nom non standard depuis le 2026-12-08 : aucune commande Wrangler
  lancée depuis `api/` ne le prend par défaut ; ne jamais déployer avec). Pour `wrangler pages dev`, l'option `--env-file` permettra de pointer vers
  le fichier de secrets situé hors du projet.
- **Remarque** : la documentation actuelle de Cloudflare recommande les Workers (avec
  ressources statiques) pour les nouveaux projets, sans déprécier Pages ; le code étant
  indépendant de l'hébergeur, passer de l'un à l'autre ne change que la couche d'adaptation.

## 14 ter. Démonstration en ligne (achat de démonstration public)

Décision du porteur du projet (2026-12-02) : la **version démo** du site est publiée sur
Cloudflare Pages, **non indexée**, avec l'API en mode **démonstration**. Aucun vrai paiement.
Cette section remplace, pour la seule version démo, la règle « achat en local seulement ».
La vraie vente reste régie par le reste de ce document.

### Verrou (`DEMO_PUBLIC=1`)

L'API ne répond (sinon `503 service_unavailable` sur toutes les routes) que si **toutes** ces
conditions sont réunies :

| Condition | Effet |
|---|---|
| `LICENCE_ENV=test`, `PAYMENT_PROVIDER=simulateur`, `EMAIL_PROVIDER=aucun` | aucun prestataire réel, aucun e-mail |
| aucune variable `STRIPE_*`, ni `SIMULATEUR_VERIFICATION`, `EMAIL_CONSOLE_DIR`, `LOCAL_QA_LIMITS` | rien d'un autre mode ne peut s'y glisser |
| `SITE_URL` en `https` | adresse **fixe** du projet Pages (pas l'adresse propre à un déploiement, `<hash>.<projet>.pages.dev`, que le simulateur refuserait) |
| `LICENCE_SIGNING_KID` commence par `test-demo-` | clé dédiée (ci-dessous) |
| base marquée `demonstration` (table `deployment`) | base Neon **dédiée** (ci-dessous) |

En plus : l'adaptateur Stripe refuse de se construire et le choix du prestataire n'accepte que le
simulateur (double verrou) ; `/api/checkout` vérifie que l'adresse de paiement commence par
`SITE_URL/boutique/paiement-demo/?` (sinon commande en échec et `502`). La valeur de
`DEMO_PUBLIC` est `1` ou absente ; toute autre valeur est refusée.

### Licences sans valeur : clé `test-demo-…`

- La démonstration signe avec une clé **dédiée** `test-demo-AAAA-MM` (`generer-cles.mjs --demo`),
  créée le 2026-12-04 : `test-demo-2026-12`. Sa clé publique n'est **jamais** dans
  `cles-publiques.json` (versions officielles) : une version officielle la refuse (`kid` inconnu,
  en plus de `env: "test"`). Depuis le 2026-12-04, elle est publiée dans `cles-demo.json`, pour
  les seules **versions « démonstration »** des logiciels (§ 14 quater).
- L'API en ligne n'accepte **que** des licences et jetons signés par une clé `test-demo-…` ; les
  autres environnements refusent les clés `test-demo-…` (menace M6).
- `/api/activate` et `/api/deactivate` restent ouverts en ligne (décision du 2026-12-02), avec
  toutes les limites de § 8.7 et les postes purgés à 30 jours.

### Base dédiée et marquée

Un **projet Neon distinct** (pas une branche d'un projet existant), migré par
`node _outils/migrer.mjs --demo`, qui pose la marque `demonstration` et **refuse** de marquer une
base contenant déjà des commandes. La démonstration exige la marque ; la production refuse une
base marquée. Réglage recommandé à la création : calcul **fixe à 0,25 CU** (pas d'autoscaling),
région Francfort.

### Données et conservation

- Adresse e-mail **demandée** sur la page de paiement simulé (décision du 2026-12-02), stockée
  avec la commande, **jamais utilisée pour un envoi**, effacée avec elle.
- **30 jours** pour tout, puis purge (§ 11) ; historique de restauration de Neon : 6 heures.

### Quotas des offres gratuites (vérifiés le 2026-12-02)

Sources : Neon, « Plans » (mise à jour du 2026-12-01) ; Cloudflare, « Workers limits »
(2026-11-25) et « Pages Functions pricing » (2026-09-08).

| Ressource | Offre gratuite | 1 000 commandes / jour |
|---|---|---|
| Cloudflare : requêtes de fonctions | 100 000 / jour (partagées avec les Workers), remise à zéro à minuit UTC ; au-delà, erreur 1027 | environ 6 requêtes `/api` par commande → **6 000 / jour** : large marge. Pages statiques : gratuites et illimitées |
| Cloudflare : CPU | 10 ms par requête (attente réseau non comptée) | mesuré sous 10 ms (journal, L6) |
| Neon : stockage | 1 Go par projet | environ 2 Ko par commande → **≈ 60 Mo** au plus avec la purge à 30 jours |
| Neon : transfert sortant | 5 Go / mois | quelques dizaines de Mo / mois |
| Neon : calcul | **100 CU-heures / mois / projet** (400 h à 0,25 CU), mise en veille après 5 min sans requête (non désactivable) ; épuisé → base **suspendue jusqu'au mois suivant** | **non garanti** : le calcul dépend du temps d'activité, pas du nombre de commandes. Activité continue (une requête toutes les 5 min, jour et nuit) ≈ 730 h / mois à 0,25 CU → épuisé vers le 17ᵉ jour. Le plafond de 1 000 commandes ne l'empêche pas |

Conséquence si le calcul Neon est épuisé : l'API répond `503` (« Service momentanément
indisponible »), le site statique reste en ligne, rien n'est perdu ; retour au mois suivant (ou
offre payante Neon « Launch »). Pour une démonstration de cours, l'activité réelle devrait rester
très en dessous de 400 h / mois : à surveiller dans le tableau de bord Neon. Pages Functions n'a
pas de tâche planifiée (non documentée) : d'où le Worker de purge ci-dessous, avec la purge au
fil des requêtes en secours. Le Worker de purge réveille la base une fois par jour (environ
5 minutes, soit 2 à 3 CU-heures par mois au plus à 0,25 CU) ; il utilise 1 des 5 déclencheurs
planifiés de l'offre gratuite (par compte).

### Purge planifiée : Worker séparé `legacy-corp-demo-purge`

Décision du 2026-12-03 (P14) : la conservation de 30 jours est garantie même sans visite.
- `api/worker-purge.mjs` + `api/wrangler-purge.jsonc` : déclencheur **quotidien à 03:00 UTC**
  (`"triggers": {"crons": ["0 3 * * *"]}`), **aucune route HTTP** (toute requête : `404`),
  `workers_dev: false`, journaux activés (`observability`).
- Il appelle `purgeDemoChecked` (`_lib/purge.mjs`), la **même** porte d'entrée que
  `purger.mjs --demo` : mêmes règles (§ 11), et **refus sur une base non marquée
  « demonstration »** (une purge de la vraie production serait une décision à part).
- **Un seul secret** : `DATABASE_URL` (chaîne Neon pooled de la démonstration).
- Chaque exécution écrit **une ligne JSON** : `evenement`, `cron`, `heure`,
  `conservation_jours`, `resultat` (`ok` / `erreur`), `lignes_effacees` par étape, `total`,
  `duree_ms`, ou `erreur` (message masqué, sans secret ni e-mail). Un échec est signalé dans
  l'historique « Cron Events » du tableau de bord (erreur confiée à `ctx.waitUntil`).
- La purge au fil des requêtes (§ 11) reste en place, en secours. Déploiement et vérification :
  `api/README.md`, « Purge planifiée ».

### Non-indexation et paquets déployés (2026-12-03)

- **`X-Robots-Tag: noindex, nofollow`** : le fichier `_headers` de Cloudflare Pages ne s'applique
  pas aux réponses des fonctions ; l'API pose donc elle-même cet en-tête sur **toutes** ses
  réponses `/api` (succès, erreurs, `404` de route inconnue, `503` de configuration refusée) dès
  que le mode est `demonstration` (`worker.mjs`). En vraie production, il n'est pas posé par ce
  mécanisme (à décider à la mise en ligne).
- **Paquets sans fichier de développement** : la base locale de test PGlite (environ 1 Mo) n'est
  plus embarquée (import dynamique non suivi par l'assembleur, `_lib/db.mjs`). Le contrôle
  `api/_outils/verifier-paquet.mjs` assemble, avec les commandes de Wrangler, la fonction `/api`
  de Pages et le Worker de purge, puis **échoue** (code 1, « NE PAS DÉPLOYER ») si un fichier
  interdit (PGlite, `_dev/`, `_outils/`, `_tests/`, `_data/vecteurs.json`, README, configuration)
  ou inattendu (liste blanche) s'y trouve, ou si un paquet dépasse 400 Ko. Paquets conformes au
  2026-12-03 : fonction `/api` 318 Ko (avant : 1 048 Ko), Worker de purge 231 Ko. À lancer avant
  tout déploiement (`scripts/publier.py`).

### Secrets à saisir sur Cloudflare (au déploiement, avec la session Site)

Préparés en local par `node _outils/generer-cles.mjs --demo`, dans
`../legacy-corp-secrets/demo.env` (hors du projet, distinct de `api.env`), puis saisis dans le
projet Pages de la démo (**Settings → Variables and Secrets**, environnement **Production**, ou
`wrangler pages secret put <NOM>`). Jamais dans un fichier du projet.

| Nom | Type | Valeur |
|---|---|---|
| `DEMO_PUBLIC` | variable | `1` |
| `LICENCE_ENV` | variable | `test` |
| `PAYMENT_PROVIDER` | variable | `simulateur` |
| `EMAIL_PROVIDER` | variable | `aucun` |
| `SITE_URL` | variable | `https://<projet>.pages.dev` (adresse fixe) ou le domaine de la démo |
| `LICENCE_SIGNING_KID` | variable | `test-demo-AAAA-MM` (de `demo.env`) |
| `LICENCE_SIGNING_KEY` | **secret** | de `demo.env` |
| `SERVER_PEPPER` | **secret** | de `demo.env` (distinct de celui d'`api.env`) |
| `DATABASE_URL` | **secret** | chaîne **pooled** du projet Neon de démonstration |

Worker de purge `legacy-corp-demo-purge` (secret du **Worker**, pas du projet Pages :
`npx wrangler secret put DATABASE_URL --config wrangler-purge.jsonc`) :

| Nom | Type | Valeur |
|---|---|---|
| `DATABASE_URL` | **secret** | la même chaîne pooled du projet Neon de démonstration ; **rien d'autre** |

À ne **pas** définir : `STRIPE_*`, `EMAIL_CONSOLE_DIR`, `SIMULATEUR_VERIFICATION`,
`LOCAL_QA_LIMITS`, `DATABASE_URL_DIRECT` (migrations seulement, en local). Les déploiements de
prévisualisation par branche ne reçoivent pas ces secrets : l'API y répond `503`, ce qui est
voulu. Après le déploiement : `node _outils/verifier-site-local.mjs --demo --base <SITE_URL>`
et les vérifications du § 14 bis (P9).

## 14 quater. Intégration dans les logiciels (démonstration)

Décision du porteur du projet (2026-12-04) : chaque logiciel concerné a une **version
« démonstration »**, distincte de la version officielle, **publique** (téléchargeable sur le site
de démonstration), qui **exige une licence de démonstration** mais **ne débloque aucune fonction
réelle**. La version officielle ne change pas : elle n'embarque aucune clé de test et refuse
`env: "test"` (§ 3.1, menace M6).

| Logiciel | Produit (`prd`) | Postes | Écran après activation | Session |
|---|---|---|---|---|
| Clean Slate (C#/.NET 8 et Rust, Windows) | `cleanslate-pro` | selon la licence (1, 3 ou 5) | « Édition Pro (démonstration) activée » | Clean Slate |
| Lyrics & Vocab (Flutter, Android et Windows) | `lyrics-vocab-pack` | 1 appareil | « Pack toutes les langues activé », langues annoncées « bientôt », sans contenu | Lyrics & Vocab |
| Kratos | — | — | aucune intégration (le logiciel n'existe pas) | — |

La mention « démonstration » est visible en permanence dans la version démo.

### Clés épinglées : `api/_data/cles-demo.json`

- Clés **publiques** réservées aux versions démo (aucune clé privée) : `test-demo-2026-12`
  (`usage: "demo-en-ligne"`, celle de l'API de démonstration en ligne, § 14 ter) et les clés de
  test du poste local (`usage: "developpement-local"`, serveur `npm run site`).
- **Version démo publique** (téléchargeable) : épingle **seulement** les clés `usage:
  "demo-en-ligne"` (`test-demo-2026-12`). **Compilation de développement** de la version démo :
  toutes les clés du fichier (dont la clé locale, pour essayer contre `npm run site`). Version
  officielle : **aucune**. Sinon, une licence fabriquée par un serveur local serait acceptée par
  la démo publique (remarque de la session Clean Slate, 2026-12-04). Un logiciel ne télécharge
  jamais de clé.
- Format d'une clé : JWK P-256 (`x`, `y` en base64url, 32 octets chacun ; point public non
  compressé = `0x04 ‖ x ‖ y`).

### Adresse de l'API : un réglage

`<base>/api/activate` et `<base>/api/deactivate`, où `<base>` est un **réglage** de la version
démo (fichier de configuration ou constante de compilation de la version démo), jamais une
valeur en dur dans le code commun :

| Étape | `<base>` |
|---|---|
| Développement (maintenant) | `http://127.0.0.1:5191` (`npm run site` dans `api/`, clé de test locale) ; émulateur Android : `http://10.0.2.2:5191` (l'émulateur joint ainsi le 127.0.0.1 du PC) |
| Démonstration en ligne (après le déploiement) | l'adresse fixe du projet Cloudflare Pages de la démo, en `https` |

HTTP en clair : seulement vers `127.0.0.1` / `10.0.2.2`, en développement.

### Parcours dans la version démo

1. **Importer** la licence : fichier `.lic` (une ligne UTF-8, la clé) ou clé collée ; retirer les
   blancs en tête et en fin.
2. **Vérifier hors ligne** (§ 4.3) avec les clés de `cles-demo.json`, **`env` attendu :
   `"test"`**, `prd` attendu : celui du logiciel. Signature : ECDSA P-256 / SHA-256, **64 octets
   `r ‖ s` (P1363)** ; une signature DER est refusée.
3. **Empreinte d'appareil** (§ 5.1) : `dfh = base64url(SHA-256("LC-DEVICE-v1|" + prd + "|" + id))`,
   `id` en minuscules, sans accolades ni espaces :
   - Windows : `MachineGuid` (`HKLM\SOFTWARE\Microsoft\Cryptography`) ;
   - Android : `Settings.Secure.ANDROID_ID` (16 caractères hexadécimaux ; il change après une
     réinitialisation d'usine ou un changement de clé de signature de l'application : l'appareil
     devient alors un nouvel appareil).
   L'identifiant brut n'est jamais envoyé ni stocké.
4. **Activer** : `POST <base>/api/activate` (§ 8.5), `Content-Type: application/json`, corps
   `{"licence": "...", "device": {"hash": dfh, "label": "nom de l'appareil"}, "app": {"product": prd, "version": "..."}}`.
5. **Vérifier le jeton** reçu (§ 5.3) puis **stocker** licence et jeton localement (Windows :
   `%LOCALAPPDATA%\Legacy Corporation\<logiciel>\demo-licence.json` ; Android : stockage privé de
   l'application).
6. **Afficher** l'écran d'activation. **Renouveler** selon § 5.4 (`rfa`, `exp`, grâce hors ligne
   30 jours). **Libérer** le poste : `POST <base>/api/deactivate` avec `{"activation": "LCA1…"}`.

Les réponses portent `"mode": "demonstration"`. Erreurs à traiter (§ 8.5, § 8.6) :
`invalid_licence`, `unknown_key_id`, `wrong_environment`, `wrong_product`, `invalid_device`,
`licence_not_found`, `licence_revoked`, `licence_expired`, `seat_limit_reached` (avec la liste des
postes, pour en libérer un), `rate_limited` (en-tête `Retry-After`), `deactivation_limit`,
`already_deactivated`, `activation_not_found`, `invalid_token`, `503 service_unavailable`.
Erreur réseau ou `5xx` : garder le jeton local et réessayer plus tard.

**Durée de vie** : les données de démonstration sont effacées 30 jours après la commande (§ 14
ter) ; le renouvellement répond alors `licence_not_found` et la version démo affiche « Licence
de démonstration expirée ». Une licence de démonstration dure donc au plus une soixantaine de
jours (30 jours, puis la grâce hors ligne du dernier jeton).

### Vecteurs de test : `api/_data/vecteurs-demo.json`

27 cas signés par la paire « test-vecteurs » (publiée exprès, sans valeur, **à épingler dans les
tests seulement**), `env: "test"`, vérification à `verify_at = 1796500000` : pour
`cleanslate-pro` (Windows, 12 cas) et `lyrics-vocab-pack` (Android et Windows, 15 cas) — licence
valide, jeton valide, autre appareil, jeton expiré, autre produit, licence de production, `kid`
inconnu, charge modifiée, licence expirée ; ajoutés le 2026-12-04 (marqués `added`) : charge
`typ: "activation"` sous préfixe `LCL1` (`type`), signature DER de plus de 64 octets
(`signature_taille`), `env` et `prd` faux ensemble (`environnement`, ordre de § 4.3). Les cas
déjà publiés ne changent pas (l'outil les conserve ; `--regenerer` pour tout refaire). Résultats rejoués par `api/_tests/demo-logiciels.test.mjs`.
Régénération : `node api/_outils/vecteurs-demo.mjs` (les signatures changent).

### Messages aux sessions des logiciels

Textes autonomes (ces sessions n'ont pas accès au dépôt), transmis par le porteur du projet :
`api/_integration/message-clean-slate.md` et `api/_integration/message-lyrics-vocab.md`.

## 15. Vecteurs de test

Les vecteurs sont dans `api/_data/vecteurs.json`, générés par `api/_outils/vecteurs.mjs`. Ils
utilisent une **paire de clés publiée exprès** (`kid` = `test-vecteurs`, sans aucune valeur :
elle n'est acceptée par aucun serveur). La section ci-dessous en reprend l'essentiel.

<!-- VECTEURS:DEBUT -->
Paire de clés **publiée exprès, sans aucune valeur** (`kid` = `test-vecteurs`, jamais acceptée
par un serveur). Vérifier avec `env` attendu = `test`, produit = `cleanslate-pro`, à la date
`maintenant = 1796500000` (sauf mention contraire). Fichier complet : `api/_data/vecteurs.json`.

```json
{
  "key": {
    "kid": "test-vecteurs",
    "kty": "EC",
    "crv": "P-256",
    "x": "Dc1NopFEztuNK4JwWVdsA8W5gzVyE8_6md04sThkwgI",
    "y": "-g8ZNEN4nF45jxeddZ2ONtR_MuNsO2TKijGk2iVJPe4"
  },
  "device": {
    "product": "cleanslate-pro",
    "machine_guid": "8f3a2c1e-4b5d-4e6f-9a0b-1c2d3e4f5a6b",
    "input": "LC-DEVICE-v1|cleanslate-pro|8f3a2c1e-4b5d-4e6f-9a0b-1c2d3e4f5a6b",
    "dfh": "aC8bXGf5GBBSKUvy_2rPHIxgwnovBNBxI0NnzrtAuQg"
  }
}
```

| # | Cas | Type | Résultat attendu |
|---|---|---|---|
| 1 | licence valide | licence | `valide` |
| 2 | jeton d'activation valide (appareil du guid ci-dessus) | activation | `valide` |
| 3 | postes modifiés (3 → 30) avec la signature d'origine | licence | `signature` |
| 4 | signature tronquée à 63 octets | licence | `signature_taille` |
| 5 | même signature encodée en DER (refusée : P1363 exigé) | licence | `signature_taille` |
| 6 | kid inconnu | licence | `kid_inconnu` |
| 7 | signée par une autre clé, même kid | licence | `signature` |
| 8 | jeton d'activation présenté comme licence | licence | `format` |
| 9 | licence expirée (exp = iat + 1 jour) | licence | `expiree` |
| 10 | licence de test vérifiée par une version de production (env attendu : production) | licence | `environnement` |
| 11 | jeton vérifié sur un autre appareil (guid 00000000-0000-0000-0000-000000000000) | activation | `autre_appareil` |
| 12 | malléabilité : s remplacé par n − s (VALIDE en ECDSA, ne pas s'appuyer sur l'unicité) | licence | `valide` |

Valeurs (une par ligne, dans l'ordre du tableau) :

```text
1  LCL1.test-vecteurs.eyJ2IjoxLCJ0eXAiOiJsaWNlbmNlIiwiZW52IjoidGVzdCIsImxpZCI6ImxpY18wMUtCQ1YwMDAwVkVDVEVWUlMwMDAwMDAwMSIsInByZCI6ImNsZWFuc2xhdGUtcHJvIiwiZWRuIjoic3RhbmRhcmQiLCJzZWF0cyI6MywiZW1sIjoidmVjdGV1cnNAZXhlbXBsZS5pbnZhbGlkIiwiaWF0IjoxNzk2MDgzMjAwLCJleHAiOm51bGx9.qfiU1Gn0NzQ7KLNAi_bnhYZUOpnL45UFXZA5I71_0N_u_SxG64Do50QXMQBc8dSzAZ-CGFjWKhs5jV4EWj8jJw
2  LCA1.test-vecteurs.eyJ2IjoxLCJ0eXAiOiJhY3RpdmF0aW9uIiwiZW52IjoidGVzdCIsImFpZCI6ImFjdF8wMUtCQ1YwMDAwVkVDVEVWUlMwMDAwMDAwMSIsImxpZCI6ImxpY18wMUtCQ1YwMDAwVkVDVEVWUlMwMDAwMDAwMSIsInByZCI6ImNsZWFuc2xhdGUtcHJvIiwiZWRuIjoic3RhbmRhcmQiLCJkZXYiOiJhQzhiWEdmNUdCQlNLVXZ5XzJyUEhJeGd3bm92Qk5CeEkwTm56cnRBdVFnIiwiaWF0IjoxNzk2MDgzMjAwLCJyZmEiOjE3OTY2ODgwMDAsImV4cCI6MTc5ODY3NTIwMH0.etiBE5ogFMffZI6NOQac6yMziha0guv36dDAF5q60DiwRniEJ5FXOls9-FeDiGfsYDsgRpeCH_edmaYEMVjoEw
3  LCL1.test-vecteurs.eyJ2IjoxLCJ0eXAiOiJsaWNlbmNlIiwiZW52IjoidGVzdCIsImxpZCI6ImxpY18wMUtCQ1YwMDAwVkVDVEVWUlMwMDAwMDAwMSIsInByZCI6ImNsZWFuc2xhdGUtcHJvIiwiZWRuIjoic3RhbmRhcmQiLCJzZWF0cyI6MzAsImVtbCI6InZlY3RldXJzQGV4ZW1wbGUuaW52YWxpZCIsImlhdCI6MTc5NjA4MzIwMCwiZXhwIjpudWxsfQ.qfiU1Gn0NzQ7KLNAi_bnhYZUOpnL45UFXZA5I71_0N_u_SxG64Do50QXMQBc8dSzAZ-CGFjWKhs5jV4EWj8jJw
4  LCL1.test-vecteurs.eyJ2IjoxLCJ0eXAiOiJsaWNlbmNlIiwiZW52IjoidGVzdCIsImxpZCI6ImxpY18wMUtCQ1YwMDAwVkVDVEVWUlMwMDAwMDAwMSIsInByZCI6ImNsZWFuc2xhdGUtcHJvIiwiZWRuIjoic3RhbmRhcmQiLCJzZWF0cyI6MywiZW1sIjoidmVjdGV1cnNAZXhlbXBsZS5pbnZhbGlkIiwiaWF0IjoxNzk2MDgzMjAwLCJleHAiOm51bGx9.qfiU1Gn0NzQ7KLNAi_bnhYZUOpnL45UFXZA5I71_0N_u_SxG64Do50QXMQBc8dSzAZ-CGFjWKhs5jV4EWj8j
5  LCL1.test-vecteurs.eyJ2IjoxLCJ0eXAiOiJsaWNlbmNlIiwiZW52IjoidGVzdCIsImxpZCI6ImxpY18wMUtCQ1YwMDAwVkVDVEVWUlMwMDAwMDAwMSIsInByZCI6ImNsZWFuc2xhdGUtcHJvIiwiZWRuIjoic3RhbmRhcmQiLCJzZWF0cyI6MywiZW1sIjoidmVjdGV1cnNAZXhlbXBsZS5pbnZhbGlkIiwiaWF0IjoxNzk2MDgzMjAwLCJleHAiOm51bGx9.MEYCIQCp-JTUafQ3NDsos0CL9ueFhlQ6mcvjlQVdkDkjvX_Q3wIhAO79LEbrgOjnRBcxAFzx1LMBn4IYWNYqGzmNXgRaPyMn
6  LCL1.test-inconnu.eyJ2IjoxLCJ0eXAiOiJsaWNlbmNlIiwiZW52IjoidGVzdCIsImxpZCI6ImxpY18wMUtCQ1YwMDAwVkVDVEVWUlMwMDAwMDAwMSIsInByZCI6ImNsZWFuc2xhdGUtcHJvIiwiZWRuIjoic3RhbmRhcmQiLCJzZWF0cyI6MywiZW1sIjoidmVjdGV1cnNAZXhlbXBsZS5pbnZhbGlkIiwiaWF0IjoxNzk2MDgzMjAwLCJleHAiOm51bGx9.qfiU1Gn0NzQ7KLNAi_bnhYZUOpnL45UFXZA5I71_0N_u_SxG64Do50QXMQBc8dSzAZ-CGFjWKhs5jV4EWj8jJw
7  LCL1.test-vecteurs.eyJ2IjoxLCJ0eXAiOiJsaWNlbmNlIiwiZW52IjoidGVzdCIsImxpZCI6ImxpY18wMUtCQ1YwMDAwVkVDVEVWUlMwMDAwMDAwMSIsInByZCI6ImNsZWFuc2xhdGUtcHJvIiwiZWRuIjoic3RhbmRhcmQiLCJzZWF0cyI6MywiZW1sIjoidmVjdGV1cnNAZXhlbXBsZS5pbnZhbGlkIiwiaWF0IjoxNzk2MDgzMjAwLCJleHAiOm51bGx9.mkBjCBwyvGQd0J4w6lbPBFpjf2cHaQ2BwswEV5lGLJbkOAVsKQsnkf8xXj80IpiJII5UcnjqT8gG-Eszh8bdpQ
8  LCA1.test-vecteurs.eyJ2IjoxLCJ0eXAiOiJhY3RpdmF0aW9uIiwiZW52IjoidGVzdCIsImFpZCI6ImFjdF8wMUtCQ1YwMDAwVkVDVEVWUlMwMDAwMDAwMSIsImxpZCI6ImxpY18wMUtCQ1YwMDAwVkVDVEVWUlMwMDAwMDAwMSIsInByZCI6ImNsZWFuc2xhdGUtcHJvIiwiZWRuIjoic3RhbmRhcmQiLCJkZXYiOiJhQzhiWEdmNUdCQlNLVXZ5XzJyUEhJeGd3bm92Qk5CeEkwTm56cnRBdVFnIiwiaWF0IjoxNzk2MDgzMjAwLCJyZmEiOjE3OTY2ODgwMDAsImV4cCI6MTc5ODY3NTIwMH0.etiBE5ogFMffZI6NOQac6yMziha0guv36dDAF5q60DiwRniEJ5FXOls9-FeDiGfsYDsgRpeCH_edmaYEMVjoEw
9  LCL1.test-vecteurs.eyJ2IjoxLCJ0eXAiOiJsaWNlbmNlIiwiZW52IjoidGVzdCIsImxpZCI6ImxpY18wMUtCQ1YwMDAwVkVDVEVWUlMwMDAwMDAwMSIsInByZCI6ImNsZWFuc2xhdGUtcHJvIiwiZWRuIjoic3RhbmRhcmQiLCJzZWF0cyI6MywiZW1sIjoidmVjdGV1cnNAZXhlbXBsZS5pbnZhbGlkIiwiaWF0IjoxNzk2MDgzMjAwLCJleHAiOjE3OTYxNjk2MDB9.SJxyT4bX5g3qzZX-nspYDWQtK76vmhRGmV9LbRNmqck-_ZObpdsq5uzmYRTfLkcATjOT5Io9tMmbzPljPUGFnA
10  LCL1.test-vecteurs.eyJ2IjoxLCJ0eXAiOiJsaWNlbmNlIiwiZW52IjoidGVzdCIsImxpZCI6ImxpY18wMUtCQ1YwMDAwVkVDVEVWUlMwMDAwMDAwMSIsInByZCI6ImNsZWFuc2xhdGUtcHJvIiwiZWRuIjoic3RhbmRhcmQiLCJzZWF0cyI6MywiZW1sIjoidmVjdGV1cnNAZXhlbXBsZS5pbnZhbGlkIiwiaWF0IjoxNzk2MDgzMjAwLCJleHAiOm51bGx9.qfiU1Gn0NzQ7KLNAi_bnhYZUOpnL45UFXZA5I71_0N_u_SxG64Do50QXMQBc8dSzAZ-CGFjWKhs5jV4EWj8jJw
11  LCA1.test-vecteurs.eyJ2IjoxLCJ0eXAiOiJhY3RpdmF0aW9uIiwiZW52IjoidGVzdCIsImFpZCI6ImFjdF8wMUtCQ1YwMDAwVkVDVEVWUlMwMDAwMDAwMSIsImxpZCI6ImxpY18wMUtCQ1YwMDAwVkVDVEVWUlMwMDAwMDAwMSIsInByZCI6ImNsZWFuc2xhdGUtcHJvIiwiZWRuIjoic3RhbmRhcmQiLCJkZXYiOiJhQzhiWEdmNUdCQlNLVXZ5XzJyUEhJeGd3bm92Qk5CeEkwTm56cnRBdVFnIiwiaWF0IjoxNzk2MDgzMjAwLCJyZmEiOjE3OTY2ODgwMDAsImV4cCI6MTc5ODY3NTIwMH0.etiBE5ogFMffZI6NOQac6yMziha0guv36dDAF5q60DiwRniEJ5FXOls9-FeDiGfsYDsgRpeCH_edmaYEMVjoEw
12  LCL1.test-vecteurs.eyJ2IjoxLCJ0eXAiOiJsaWNlbmNlIiwiZW52IjoidGVzdCIsImxpZCI6ImxpY18wMUtCQ1YwMDAwVkVDVEVWUlMwMDAwMDAwMSIsInByZCI6ImNsZWFuc2xhdGUtcHJvIiwiZWRuIjoic3RhbmRhcmQiLCJzZWF0cyI6MywiZW1sIjoidmVjdGV1cnNAZXhlbXBsZS5pbnZhbGlkIiwiaWF0IjoxNzk2MDgzMjAwLCJleHAiOm51bGx9.qfiU1Gn0NzQ7KLNAi_bnhYZUOpnL45UFXZA5I71_0N8RAtO4FH8XGbvozv-jDitMu0d4lU5BdGm6LGy-oiQCKg
```

Pour les cas 10 et 11, la licence de référence est celle du cas 1. Le cas 12 montre la
malléabilité d'ECDSA (§ 3) : la signature modifiée reste **valide**.

Sens des résultats (étape du § 4.3 / § 5.3 qui échoue) : `format` = étape 1 (préfixe, 4
parties) ; `kid_inconnu` = étape 2 ; `signature_taille` = étape 3 (pas exactement 64 octets) ;
`signature` = étape 4 ; `environnement`, `produit` = étape 6 ; `expiree` = étape 7 ;
`autre_appareil` = § 5.3 étape 4. Un vérificateur peut nommer ses erreurs autrement : seul
compte le fait d'accepter ou de refuser, et à quelle étape.
<!-- VECTEURS:FIN -->

## 16. Historique

| Version | Date | Changement |
|---|---|---|
| 0.1 | 2026-12-01 | Premier brouillon |
| 0.16 | 2026-12-04 | § 8.6 : `unknown_key_id` ajouté aux erreurs de `/api/deactivate` ; codes `licence_*` jamais renvoyés par cette route (précision pour Lyrics & Vocab) |
| 0.15 | 2026-12-04 | § 8.5 : dates ISO 8601 (UTC) dans la liste du `409` ; § 8.6 : conduite du logiciel selon la réponse de `/api/deactivate` (questions de la session Lyrics & Vocab) |
| 0.14 | 2026-12-04 | § 4.3 : ordre de l'étape 6 normatif pour la raison du refus ; § 14 quater : version démo publique = clé `demo-en-ligne` seulement, clé locale réservée aux compilations de développement ; 6 vecteurs ajoutés (27) |
| 0.13 | 2026-12-04 | § 14 quater : versions « démonstration » des logiciels (clé `test-demo-2026-12` publiée dans `cles-demo.json`, adresse de l'API en réglage, Android `ANDROID_ID`, vecteurs de démonstration) ; § 14 ter : clé de démo publiée pour les versions démo seulement |
| 0.12 | 2026-12-03 | § 6.1 : produits réservés à la démonstration (`demo_only`) : Kratos Entreprise (2 800 €, taux BCE du 2026-12-03), Pack Lyrics & Vocab (10 €) ; `seat_label` ; panier de plusieurs produits |
| 0.11 | 2026-12-03 | § 6.2 : prix « indicatif » acceptés par l'achat de démonstration du site public ; § 14 ter : `X-Robots-Tag` posé par l'API, contrôle des paquets déployés (PGlite exclu) |
| 0.10 | 2026-12-03 | § 14 ter : Worker séparé de purge planifiée quotidienne (P14) ; § 11 mis à jour |
| 0.9 | 2026-12-03 | § 14 ter : démonstration en ligne verrouillée (`DEMO_PUBLIC`, clé `test-demo-…`, base marquée, limites, purge à 30 jours) ; prix « indicatif » (§ 6.2) ; `mode` dans toutes les réponses (§ 7.4, § 8.1) ; limites de recette locale (§ 8.7) |
| 0.8 | 2026-12-01 | § 14 bis : API servie par des fonctions Cloudflare Pages, même projet et même adresse que le site |
| 0.7 | 2026-12-01 | `email_sent` dans la réponse de `/api/order` (§ 8.4) |
| 0.6 | 2026-12-01 | Hébergement Cloudflare Workers (§ 14 bis) : WebCrypto, `env`, point d'entrée unique ; simulateur utilisable en ligne pour la démonstration ; adaptateur e-mail `aucun` |
| 0.5 | 2026-12-01 | E-mail de révocation (§ 7.2) ; rétablissement manuel après litige gagné (§ 7.5) |
| 0.4 | 2026-12-01 | Marqueur `[PROVISOIRE]` par prix (§ 6) ; rétrofacturation → révocation, remboursement partiel → licence conservée (§ 7) |
| 0.3 | 2026-12-01 | Indépendance vis-à-vis de Stripe (§ 10.1, relecture du statut implémentée) ; chaîne Neon « pooled » et `DATABASE_URL_DIRECT` (§ 14) ; journalisation masquée (M20) |
| 0.2 | 2026-12-01 | Clean Slate en open core : seul `cleanslate-pro` est sous licence ; ECDSA P-256 / SHA-256, signature P1363, à la place d'Ed25519 ; licence gratuite et vérification d'e-mail retirées de la v1 (§ 8.8) ; mode démonstration ; limites de l'empreinte `MachineGuid` ; e-mail : adaptateur console seul |
