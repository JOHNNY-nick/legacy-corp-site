# [LICENCES → LYRICS & VOCAB] Version « démonstration » : exiger une licence pour le « Pack toutes les langues »

Message de la session Licences (paiement et licences du site de Legacy Corporation), transmis par
le porteur du projet. Il se suffit à lui-même : vous n'avez pas besoin d'accéder au dépôt du site.
Date : 2026-12-04.

## Décision du porteur du projet (à confirmer de votre côté, voir la fin)

- Lyrics & Vocab aura une **version « démonstration »** (Flutter, **Android et Windows**),
  **distincte de la version officielle**, **publique** (téléchargeable sur le site de
  démonstration de Legacy Corporation).
- Le site de démonstration vend (paiement **simulé**) un **« Pack toutes les langues »** :
  10 € (prix indicatif), paiement unique, licence à vie, **1 appareil**. Produit :
  `lyrics-vocab-pack`.
- Aucune langue supplémentaire n'est développée : une licence valide affiche seulement un écran
  **« Pack toutes les langues activé »**, avec la **liste des langues annoncées « bientôt »**,
  **sans contenu réel**. La mention **« démonstration »** est visible en permanence dans
  l'application.
- La vérification se fait **dans l'application** (application autonome : pas de serveur à vous).
- **La version officielle ne change pas** : aucune des clés ci-dessous, aucun appel à l'API de
  démonstration, rien n'est débloqué.
- Rien n'est en ligne pour l'instant : le développement se fait contre un **serveur local**.

## Ce qu'il faut construire

1. Une **variante de compilation « démo »** (par exemple un *flavor* Flutter / `--dart-define`),
   qui seule contient : les clés épinglées ci-dessous, l'adresse de l'API (réglage), l'écran du
   pack et la mention « démonstration ».
2. Un écran **« Pack toutes les langues »** :
   - importer un fichier `.lic` (sélecteur de fichier) ou coller la clé ;
   - vérifier la licence **hors ligne** (signature, `env == "test"`, `prd == "lyrics-vocab-pack"`) ;
   - activer en ligne (`POST /api/activate`), vérifier le jeton reçu, stocker licence et jeton ;
   - afficher **« Pack toutes les langues activé »**, la liste des langues « bientôt », le
     titulaire (`eml`) ;
   - bouton « Libérer cet appareil » et, sur le refus 409 (1 appareil déjà activé), la liste
     pour libérer l'ancien.
3. Le **renouvellement** automatique du jeton et le fonctionnement hors ligne (règles plus bas).
4. Le **stockage local** : stockage privé de l'application (Android : répertoire de
   l'application ; Windows : `%LOCALAPPDATA%\Legacy Corporation\Lyrics & Vocab\demo-licence.json`),
   avec licence + jeton + plus grande date vue. Ce n'est pas un secret critique.

## Vérification ECDSA P-256 en Dart

La signature est au format **IEEE P1363** (`r ‖ s`, 64 octets), pas DER. Avec `pointycastle`
(pur Dart, Android et Windows) : clé publique = `ECPublicKey(ECCurve_secp256r1().curve.decodePoint([0x04, ...x, ...y]), ECCurve_secp256r1())` ;
signature = `ECSignature(r, s)` avec `r` = 32 premiers octets et `s` = 32 derniers, lus comme
entiers **non signés big-endian** ; `Signer('SHA-256/ECDSA')` initialisé en vérification
(`PublicKeyParameter`), puis `verifySignature(octets ASCII de "LCL1.<kid>.<charge>", sig)`.
Si vous choisissez une autre bibliothèque, vérifiez le format de signature qu'elle attend
(beaucoup attendent du DER : il faudrait convertir `r ‖ s` en DER). Les vecteurs de test
couvrent ce piège.

## Identifiant d'appareil

- **Android** : `Settings.Secure.ANDROID_ID` (16 caractères hexadécimaux, propre à l'application
  et à l'utilisateur), via un canal de plateforme ou un paquet qui l'expose. Il change après une
  réinitialisation d'usine ou si la clé de signature de l'application change : l'appareil compte
  alors comme un nouvel appareil (il faudra libérer l'ancien).
- **Windows** : `MachineGuid` de la clé de registre `HKLM\SOFTWARE\Microsoft\Cryptography`.
- Dans les deux cas : minuscules, sans accolades ni espaces, puis l'empreinte `dfh` ci-dessous.

## Pour essayer dès maintenant (serveur local)

Le porteur du projet lance le serveur local (`npm run site` dans `api/` du dépôt du site) :
**`http://127.0.0.1:5191`** sur le PC. **Émulateur Android : `http://10.0.2.2:5191`** (alias du
127.0.0.1 du PC) ; un téléphone physique ne joint pas ce serveur local. Autoriser le HTTP en
clair **uniquement** pour ces adresses et en variante démo de développement
(`network_security_config`). Pour obtenir une licence : boutique du site local → « Lyrics &
Vocab — Pack toutes les langues » → paiement simulé → page de succès → « Télécharger le fichier
.lic ». Ou, plus simple (si la boutique locale ne propose pas encore le pack), le porteur du
projet produit un fichier `.lic` en une commande
(`node _outils/licence-demo-locale.mjs --produit lyrics-vocab-pack` dans `api/`) et vous le
transmet. Ces licences sont signées par la clé `test-2026-12` (épinglée ci-dessous). Plus tard,
l'adresse `https://…` de la démo en ligne remplacera ce réglage, sans changer le code.

## Format des licences et des jetons (identique pour tous les logiciels)

### Licence (fichier `.lic` ou clé collée)

```text
LCL1.<kid>.<charge>.<signature>
```

- Une seule ligne ASCII de 300 à 400 caractères ; un fichier `.lic` contient exactement la clé
  suivie d'un retour à la ligne (UTF-8). Retirer les blancs et retours à la ligne en tête et en
  fin avant toute vérification.
- `kid` : identifiant de la clé de signature, `[a-z0-9-]{1,32}`.
- `charge` : base64url **sans remplissage** (RFC 4648 § 5) du JSON UTF-8 de la charge utile.
- `signature` : base64url des **64 octets** `r ‖ s` (format IEEE P1363, 32 octets chacun) d'une
  signature **ECDSA P-256 / SHA-256** des **octets ASCII** de la chaîne `LCL1.<kid>.<charge>`.
  Une signature encodée en DER (≈ 70-72 octets) est **refusée**.

Charge utile de la licence (l'ordre des champs n'est pas garanti ; un champ inconnu est ignoré) :

```json
{ "v": 1, "typ": "licence", "env": "test", "lid": "lic_…26 car.", "prd": "lyrics-vocab-pack",
  "edn": "standard", "seats": 1, "eml": "client@exemple.com", "iat": 1796083200, "exp": null }
```

`iat` et `exp` sont des secondes Unix (UTC) ; `exp: null` = sans limite de durée ; `seats` =
nombre d'appareils activables en même temps ; `eml` peut être affiché (« Licence de … »).

**Vérification hors ligne de la licence, dans cet ordre (tout échec = licence invalide) :**

1. 4 parties séparées par `.`, préfixe `LCL1`.
2. `kid` présent dans la liste des clés épinglées (ci-dessous) et non retiré (`retired: false`).
3. `signature` décodée : **exactement 64 octets**.
4. Signature ECDSA P-256 / SHA-256 valide sur les octets ASCII de `LCL1.<kid>.<charge>`.
5. `charge` décodée (base64url → UTF-8 → objet JSON), 2 Kio au plus.
6. `v == 1`, `typ == "licence"`, **`env == "test"`** (version démo), **`prd == "lyrics-vocab-pack"`**,
   `seats` entier ≥ 1 — **dans cet ordre** : si plusieurs contrôles échouent, la raison est celle
   du premier (ex. `environnement` quand `env` et `prd` sont faux tous les deux).
7. Si `exp` n'est pas `null` : maintenant < `exp`.

Remarque : ECDSA est « malléable » (la signature `(r, n − s)` est aussi valide) : ne jamais
s'appuyer sur l'unicité d'une signature (pas de liste noire par signature).

### Jeton d'activation (renvoyé par le serveur)

```text
LCA1.<kid>.<charge>.<signature>
```

Même construction, préfixe `LCA1`, signature sur `LCA1.<kid>.<charge>`. Charge utile :

```json
{ "v": 1, "typ": "activation", "env": "test", "aid": "act_…", "lid": "lic_…", "prd": "lyrics-vocab-pack",
  "edn": "standard", "dev": "<empreinte dfh, 43 car.>", "iat": 1796083200,
  "rfa": 1796688000, "exp": 1798675200 }
```

**Vérification du jeton**, après une licence valide :

1. Préfixe `LCA1`, `kid` épinglé, signature de 64 octets valide (étapes 1 à 5 ci-dessus).
2. `v == 1`, `typ == "activation"`, `env == "test"`.
3. `lid` et `prd` égaux à ceux de la licence installée.
4. `dev` égal à l'empreinte **recalculée sur cet appareil** (comparaison à temps constant).
5. maintenant < `exp` + 300 s (tolérance d'horloge).

### Empreinte d'appareil (`dfh`)

```text
dfh = base64url_sans_remplissage( SHA-256( UTF-8( "LC-DEVICE-v1|" + prd + "|" + id ) ) )   → 43 caractères
```

`id` : identifiant de l'appareil en **minuscules**, sans accolades ni espaces. **L'identifiant
brut n'est jamais envoyé ni stocké** ; seul `dfh` part vers le serveur. Lyrics & Vocab : Android → `id` = `Settings.Secure.ANDROID_ID` ; Windows → `id` = `MachineGuid` (`HKLM\SOFTWARE\Microsoft\Cryptography`).

### Clés publiques à épingler dans la VERSION DÉMO (et seulement elle)

Contenu exact du fichier `cles-demo.json` (aucune clé privée) :

```json
{
  "description": "Clés publiques des versions « démonstration » des logiciels (spec § 14 quater). Version démo PUBLIQUE : épingler seulement usage « demo-en-ligne ». Compilation de développement : toutes. Version officielle : aucune. Aucune clé privée.",
  "keys": [
    {
      "kid": "test-demo-2026-12",
      "env": "test",
      "alg": "ES256-P1363",
      "kty": "EC",
      "crv": "P-256",
      "x": "zo4vlNo2W-kDIW3rvI3Jpl75ZYqvAaHJm9kltduUvtU",
      "y": "EiBtk7wPSIzwa2QFFOGxu11XYO44fuPB51VwF54U1tw",
      "retired": false,
      "created": "2026-12-04",
      "usage": "demo-en-ligne"
    },
    {
      "kid": "test-2026-12",
      "env": "test",
      "alg": "ES256-P1363",
      "kty": "EC",
      "crv": "P-256",
      "x": "PFaXJBKU-iNyhL4pUzqQk3Fuao7DXVZC651LGLdaqHc",
      "y": "-Fu3fIw2uzRcMHmp_GeO8c71FC7YQeziPcGHRH51FiE",
      "retired": false,
      "created": "2026-12-01",
      "usage": "developpement-local"
    }
  ]
}
```

- `test-demo-2026-12` (`usage: "demo-en-ligne"`) : licences achetées sur le site de
  démonstration en ligne (après son déploiement). **La version démo PUBLIQUE (téléchargeable)
  n'épingle QUE cette clé.**
- `test-2026-12` (`usage: "developpement-local"`) : licences du serveur local de développement.
  **Seulement dans une compilation de DÉVELOPPEMENT** de la version démo, jamais dans la démo
  distribuée (sinon une licence fabriquée par un serveur local y serait acceptée).
- Construire la clé publique : point non compressé `0x04 ‖ base64url_decode(x) ‖ base64url_decode(y)`
  (32 + 32 octets), courbe P-256 (secp256r1).
- **La version officielle n'embarque JAMAIS ce fichier** (elle n'aura que des clés de production
  et exigera `env == "production"`). Un logiciel ne télécharge jamais de clé.

## L'API d'activation

**Adresse : un RÉGLAGE de la version démo** (fichier de configuration ou constante de
compilation propre à la version démo), jamais une valeur en dur dans le code commun :

| Étape | `<base>` |
|---|---|
| Développement (maintenant) | `http://127.0.0.1:5191` (serveur local lancé par le porteur du projet) ; émulateur Android : `http://10.0.2.2:5191` |
| Démonstration en ligne (plus tard) | adresse `https://…` fixe, communiquée après le déploiement sur Cloudflare |

HTTP en clair seulement vers ces adresses locales de développement. Requêtes `POST`, en-tête
`Content-Type: application/json`, corps JSON de 8 Kio au plus. Toutes les réponses sont en JSON
et portent `"mode": "demonstration"`. Une erreur a toujours la forme
`{"error": {"code": "…", "message": "texte en français"}, "mode": "demonstration"}` : décider
d'après `code`, afficher `message` si besoin.

### Activer (ou renouveler) : `POST <base>/api/activate`

```json
{ "licence": "LCL1.…", "device": { "hash": "<dfh>", "label": "Téléphone" },
  "app": { "product": "lyrics-vocab-pack", "version": "0.1.0-demo" } }
```

`label` : facultatif, 64 caractères au plus, nom lisible de l'appareil (proposer le nom de la
machine, modifiable). Réponse `200` :

```json
{ "mode": "demonstration", "activation": "LCA1.…", "activation_id": "act_…", "renewed": false,
  "seats": { "used": 1, "total": 1 }, "refresh_after": 1796688000, "expires_at": 1798675200 }
```

Le même appel sert au **renouvellement** : même licence, même empreinte → l'appareil est
reconnu, aucun poste en plus n'est consommé (`renewed: true`, même `activation_id`).

| HTTP | `code` | À afficher / à faire |
|---|---|---|
| 400 | `invalid_licence` | « Licence invalide. » |
| 400 | `unknown_key_id` | « Cette licence n'est pas reconnue par ce serveur. » |
| 400 | `wrong_environment` | « Cette licence n'appartient pas à la démonstration. » |
| 400 | `wrong_product` | « Cette licence est destinée à un autre logiciel. » |
| 400 | `invalid_device` | erreur interne (empreinte mal formée) |
| 404 | `licence_not_found` | « Licence de démonstration expirée ou inconnue. » → supprimer licence et jeton locaux |
| 403 | `licence_revoked` | « Licence révoquée. » → supprimer licence et jeton locaux |
| 403 | `licence_expired` | « Licence expirée. » → supprimer licence et jeton locaux |
| 409 | `seat_limit_reached` | « Tous les postes de cette licence sont utilisés. » + liste `error.activations` (`id`, `label`, `created_at`, `last_seen_at`) pour en libérer un ; `created_at` et `last_seen_at` sont des dates **ISO 8601 en UTC** (`"2026-12-04T10:15:00.000Z"`), à afficher en heure locale |
| 429 | `rate_limited` | « Trop de tentatives » ; attendre `Retry-After` secondes |
| 503 | `service_unavailable` | « Service momentanément indisponible » ; réessayer plus tard |
| — | réseau, délai, `5xx` | garder le jeton actuel, réessayer plus tard |

### Libérer un poste : `POST <base>/api/deactivate`

- Depuis l'appareil : `{ "activation": "LCA1.…" }` (jeton même expiré).
- Depuis un autre appareil (poste perdu, système réinstallé) :
  `{ "licence": "LCL1.…", "activation_id": "act_…" }` (identifiant pris dans la liste du 409).

Réponse `200` : `{ "mode": "demonstration", "deactivated": true, "seats": { "used": 0, "total": 1 } }`.
Erreurs : `invalid_licence`, `invalid_token`, `wrong_environment`, `404 activation_not_found`,
`409 already_deactivated`, `429 deactivation_limit` (3 libérations par licence et par 30 jours),
`429 rate_limited`.

État local après « Libérer ce poste » **depuis l'appareil** :

| Réponse | Que faire |
|---|---|
| `200` | supprimer le jeton (et la licence si l'utilisateur l'a demandé) |
| `404 activation_not_found`, `409 already_deactivated` | poste déjà libre côté serveur : comme `200` |
| `400 invalid_token`, `400 unknown_key_id`, `400 wrong_environment` | jeton inutilisable : le supprimer |
| `429 deactivation_limit` | **ne rien supprimer** (le poste reste occupé) ; afficher le message |
| `429 rate_limited`, erreur réseau, `5xx` | **ne rien supprimer** ; réessayer plus tard |

Garder la licence permet de réactiver plus tard ; la supprimer n'est jamais nécessaire.
`/api/deactivate` ne renvoie jamais `licence_not_found`, `licence_revoked` ni `licence_expired`
(licence purgée → `activation_not_found` ; licence révoquée → `already_deactivated`) : c'est le
prochain `/api/activate` qui les renvoie et fait effacer la licence. Les traiter aussi ici, par
prudence, est conforme.

### Renouvellement et fonctionnement hors ligne

- Si maintenant ≥ `rfa` (7 jours après l'émission) et que le réseau est disponible : rappeler
  `/api/activate` (même licence, même empreinte) et remplacer le jeton.
- Hors ligne : le jeton reste valable jusqu'à `exp` (30 jours) ; prévenir 7 jours avant.
- Après `exp` sans renouvellement : revenir à l'état « non activé ».
- Seuls `licence_not_found`, `licence_revoked` et `licence_expired` invalident le jeton local ;
  une erreur réseau ou serveur ne l'invalide pas.
- Horloge : mémoriser la plus grande date vue ; si l'horloge du système recule de plus de 24 h,
  exiger un renouvellement en ligne.
- Les données de démonstration sont effacées par le serveur 30 jours après l'achat : le
  renouvellement répond alors `licence_not_found` → afficher « Licence de démonstration
  expirée ».

## Vecteurs de test (à rejouer dans vos tests unitaires)

Signés par la paire « test-vecteurs », **publiée exprès et sans valeur** : épinglez-la
**uniquement dans les tests**, jamais dans un logiciel distribué. Vérifier avec `env == "test"`,
`prd == "lyrics-vocab-pack"` et **maintenant = 1796500000** (secondes Unix). Pour un jeton : la licence
de référence a `lid = "lic_01KBDE0000VECTEVRS00000020"`, et l'empreinte se calcule avec l'identifiant de l'appareil du
cas (`other_device_id` s'il est présent). `expected` : `valide`, ou la raison du refus
(`signature`, `signature_taille`, `kid_inconnu`, `type`, `produit`, `environnement`, `expiree`,
`autre_appareil`, `expire`), selon l'ordre des contrôles ci-dessus. Les cas marqués `added`
ont été ajoutés le 2026-12-04 ; les autres sont inchangés.

Clé « test-vecteurs » (publique, et privée publiée pour pouvoir fabriquer d'autres cas) :

```json
{
  "kid": "test-vecteurs",
  "env": "test",
  "kty": "EC",
  "crv": "P-256",
  "x": "Dc1NopFEztuNK4JwWVdsA8W5gzVyE8_6md04sThkwgI",
  "y": "-g8ZNEN4nF45jxeddZ2ONtR_MuNsO2TKijGk2iVJPe4",
  "private_pkcs8_b64url_PUBLIEE_SANS_VALEUR": "MIGHAgEAMBMGByqGSM49AgEGCCqGSM49AwEHBG0wawIBAQQgJA1wmWNgkbfQEHR4k-gNOrkaVEEX9i45_BejtrSm8ZOhRANCAAQNzU2ikUTO240rgnBZV2wDxbmDNXITz_qZ3TixOGTCAvoPGTRDeJxeOY8XnXWdjjbUfzLjbDtkyooxpNolST3u"
}
```

Appareils de référence :

```json
{
  "android": {
    "kind": "android",
    "source": "Settings.Secure.ANDROID_ID",
    "id": "3f6c2a9b8e1d4c07",
    "normalisation": "minuscules, sans espaces ni accolades",
    "input": "LC-DEVICE-v1|lyrics-vocab-pack|3f6c2a9b8e1d4c07",
    "dfh": "uIJBnNPPj6V_U43gdR_aL1UrD5t-y2o0pK-CQtmWFag"
  },
  "windows": {
    "kind": "windows",
    "source": "MachineGuid (HKLM\\SOFTWARE\\Microsoft\\Cryptography)",
    "id": "8f3a2c1e-4b5d-4e6f-9a0b-1c2d3e4f5a6b",
    "normalisation": "minuscules, sans espaces ni accolades",
    "input": "LC-DEVICE-v1|lyrics-vocab-pack|8f3a2c1e-4b5d-4e6f-9a0b-1c2d3e4f5a6b",
    "dfh": "sRY0OolwhXsx_D4Lh2YKwlGI1KWb42bllacuY-0Jpxg"
  }
}
```

Cas :

```json
[
  {
    "name": "licence valide",
    "type": "licence",
    "value": "LCL1.test-vecteurs.eyJ2IjoxLCJ0eXAiOiJsaWNlbmNlIiwiZW52IjoidGVzdCIsImxpZCI6ImxpY18wMUtCREUwMDAwVkVDVEVWUlMwMDAwMDAyMCIsInByZCI6Imx5cmljcy12b2NhYi1wYWNrIiwiZWRuIjoic3RhbmRhcmQiLCJzZWF0cyI6MSwiZW1sIjoiZGVtb0BleGVtcGxlLmludmFsaWQiLCJpYXQiOjE3OTYwODMyMDAsImV4cCI6bnVsbH0.C950U-HsVpucdynEpoweS5ldx0XQNkpwFEjpdarpMP8gebe_Tg-rSCLnPD0a-qwddbqjgT8kHqnDntbLa2mMdA",
    "expected": "valide"
  },
  {
    "name": "jeton d'activation valide (android)",
    "type": "activation",
    "value": "LCA1.test-vecteurs.eyJ2IjoxLCJ0eXAiOiJhY3RpdmF0aW9uIiwiZW52IjoidGVzdCIsImFpZCI6ImFjdF8wMUtCREUwMDAwVkVDVEVWUlMwMDAwMDIyMCIsImxpZCI6ImxpY18wMUtCREUwMDAwVkVDVEVWUlMwMDAwMDAyMCIsInByZCI6Imx5cmljcy12b2NhYi1wYWNrIiwiZWRuIjoic3RhbmRhcmQiLCJkZXYiOiJ1SUpCbk5QUGo2Vl9VNDNnZFJfYUwxVXJENXQteTJvMHBLLUNRdG1XRmFnIiwiaWF0IjoxNzk2MDgzMjAwLCJyZmEiOjE3OTY2ODgwMDAsImV4cCI6MTc5ODY3NTIwMH0.ey9QyoYY82gKPdyj1_5IcMp81Z3yb9fucnjF7C6VbwINc90yQXR-q1zrDHpMP-ysuhMYzNhskolbgpjOuirNqw",
    "device": "android",
    "expected": "valide"
  },
  {
    "name": "jeton vérifié sur un autre appareil (android, identifiant 0000000000000000)",
    "type": "activation",
    "value": "LCA1.test-vecteurs.eyJ2IjoxLCJ0eXAiOiJhY3RpdmF0aW9uIiwiZW52IjoidGVzdCIsImFpZCI6ImFjdF8wMUtCREUwMDAwVkVDVEVWUlMwMDAwMDIyMCIsImxpZCI6ImxpY18wMUtCREUwMDAwVkVDVEVWUlMwMDAwMDAyMCIsInByZCI6Imx5cmljcy12b2NhYi1wYWNrIiwiZWRuIjoic3RhbmRhcmQiLCJkZXYiOiJ1SUpCbk5QUGo2Vl9VNDNnZFJfYUwxVXJENXQteTJvMHBLLUNRdG1XRmFnIiwiaWF0IjoxNzk2MDgzMjAwLCJyZmEiOjE3OTY2ODgwMDAsImV4cCI6MTc5ODY3NTIwMH0.AmTXkd-LRlFmxLtIb41GW3ayKQx-sCnP6oO_OOUsRgutmpHcoVPVzH3HZ7vF4qXEf4J6HmZaikxryY0Wt1Z7Qg",
    "device": "android",
    "other_device_id": "0000000000000000",
    "expected": "autre_appareil"
  },
  {
    "name": "jeton expiré (android, exp = iat + 1 jour)",
    "type": "activation",
    "value": "LCA1.test-vecteurs.eyJ2IjoxLCJ0eXAiOiJhY3RpdmF0aW9uIiwiZW52IjoidGVzdCIsImFpZCI6ImFjdF8wMUtCREUwMDAwVkVDVEVWUlMwMDAwMDIyMCIsImxpZCI6ImxpY18wMUtCREUwMDAwVkVDVEVWUlMwMDAwMDAyMCIsInByZCI6Imx5cmljcy12b2NhYi1wYWNrIiwiZWRuIjoic3RhbmRhcmQiLCJkZXYiOiJ1SUpCbk5QUGo2Vl9VNDNnZFJfYUwxVXJENXQteTJvMHBLLUNRdG1XRmFnIiwiaWF0IjoxNzk2MDgzMjAwLCJyZmEiOjE3OTYxMjY0MDAsImV4cCI6MTc5NjE2OTYwMH0.UIcgimErmVEB-SvNnmWobArqfeKJDaZobgjTw6TIClYiyV7Q6kBXYAAAhTeAdhYvdrFnIAnmyfW92cbhR2hT8A",
    "device": "android",
    "expected": "expire"
  },
  {
    "name": "jeton d'activation valide (windows)",
    "type": "activation",
    "value": "LCA1.test-vecteurs.eyJ2IjoxLCJ0eXAiOiJhY3RpdmF0aW9uIiwiZW52IjoidGVzdCIsImFpZCI6ImFjdF8wMUtCREUwMDAwVkVDVEVWUlMwMDAwMDEyMCIsImxpZCI6ImxpY18wMUtCREUwMDAwVkVDVEVWUlMwMDAwMDAyMCIsInByZCI6Imx5cmljcy12b2NhYi1wYWNrIiwiZWRuIjoic3RhbmRhcmQiLCJkZXYiOiJzUlkwT29sd2hYc3hfRDRMaDJZS3dsR0kxS1diNDJibGxhY3VZLTBKcHhnIiwiaWF0IjoxNzk2MDgzMjAwLCJyZmEiOjE3OTY2ODgwMDAsImV4cCI6MTc5ODY3NTIwMH0.jtN2gGhSx8kqqu0zuc4AxkrF3mwBCoXqkhk1SqF_2rB5XFkOBPjuCy0j4o2FritycYwB0JkClNa6ay2l5m80pg",
    "device": "windows",
    "expected": "valide"
  },
  {
    "name": "jeton vérifié sur un autre appareil (windows, identifiant 00000000-0000-0000-0000-000000000000)",
    "type": "activation",
    "value": "LCA1.test-vecteurs.eyJ2IjoxLCJ0eXAiOiJhY3RpdmF0aW9uIiwiZW52IjoidGVzdCIsImFpZCI6ImFjdF8wMUtCREUwMDAwVkVDVEVWUlMwMDAwMDEyMCIsImxpZCI6ImxpY18wMUtCREUwMDAwVkVDVEVWUlMwMDAwMDAyMCIsInByZCI6Imx5cmljcy12b2NhYi1wYWNrIiwiZWRuIjoic3RhbmRhcmQiLCJkZXYiOiJzUlkwT29sd2hYc3hfRDRMaDJZS3dsR0kxS1diNDJibGxhY3VZLTBKcHhnIiwiaWF0IjoxNzk2MDgzMjAwLCJyZmEiOjE3OTY2ODgwMDAsImV4cCI6MTc5ODY3NTIwMH0.kEEExwDGdt83NRTiGXvvtyFX_zfcQ8bc7I6w9D7b_WIIMK-m9AZ-b5HmBTkyYEpFaSz4QBP5A-anTwG8tHuFtA",
    "device": "windows",
    "other_device_id": "00000000-0000-0000-0000-000000000000",
    "expected": "autre_appareil"
  },
  {
    "name": "jeton expiré (windows, exp = iat + 1 jour)",
    "type": "activation",
    "value": "LCA1.test-vecteurs.eyJ2IjoxLCJ0eXAiOiJhY3RpdmF0aW9uIiwiZW52IjoidGVzdCIsImFpZCI6ImFjdF8wMUtCREUwMDAwVkVDVEVWUlMwMDAwMDEyMCIsImxpZCI6ImxpY18wMUtCREUwMDAwVkVDVEVWUlMwMDAwMDAyMCIsInByZCI6Imx5cmljcy12b2NhYi1wYWNrIiwiZWRuIjoic3RhbmRhcmQiLCJkZXYiOiJzUlkwT29sd2hYc3hfRDRMaDJZS3dsR0kxS1diNDJibGxhY3VZLTBKcHhnIiwiaWF0IjoxNzk2MDgzMjAwLCJyZmEiOjE3OTYxMjY0MDAsImV4cCI6MTc5NjE2OTYwMH0.vBLZ_ATttHC4f5_9NecQ1WTIBtIHEj7mWdSRk_Y0DBE_CszrMD4IHkMHR4B5uGFOyRA48MD_IaTeo4d8WNFkFg",
    "device": "windows",
    "expected": "expire"
  },
  {
    "name": "licence d'un autre produit (cleanslate-pro)",
    "type": "licence",
    "value": "LCL1.test-vecteurs.eyJ2IjoxLCJ0eXAiOiJsaWNlbmNlIiwiZW52IjoidGVzdCIsImxpZCI6ImxpY18wMUtCREUwMDAwVkVDVEVWUlMwMDAwMDAyMCIsInByZCI6ImNsZWFuc2xhdGUtcHJvIiwiZWRuIjoic3RhbmRhcmQiLCJzZWF0cyI6MSwiZW1sIjoiZGVtb0BleGVtcGxlLmludmFsaWQiLCJpYXQiOjE3OTYwODMyMDAsImV4cCI6bnVsbH0.mOhggFqe5NjU6XPNRivp1Zv191Al5_wtnxwQVtUF5i-EknYE08Zf9mre9WY1TsfciAbXfMhbPjXmA6gSYG-GiQ",
    "expected": "produit"
  },
  {
    "name": "licence de production présentée à une version démo (env attendu : test)",
    "type": "licence",
    "value": "LCL1.test-vecteurs.eyJ2IjoxLCJ0eXAiOiJsaWNlbmNlIiwiZW52IjoicHJvZHVjdGlvbiIsImxpZCI6ImxpY18wMUtCREUwMDAwVkVDVEVWUlMwMDAwMDAyMCIsInByZCI6Imx5cmljcy12b2NhYi1wYWNrIiwiZWRuIjoic3RhbmRhcmQiLCJzZWF0cyI6MSwiZW1sIjoiZGVtb0BleGVtcGxlLmludmFsaWQiLCJpYXQiOjE3OTYwODMyMDAsImV4cCI6bnVsbH0.fK42wVmCIhkEvnUE7ewWB-9cgKDcq_C42cZB_jKTF9ZxGNIeiIkFJZqfbyNvoCJZLBbaj1SM88qwffGrtt0L7A",
    "expected": "environnement"
  },
  {
    "name": "kid inconnu (test-inconnu)",
    "type": "licence",
    "value": "LCL1.test-inconnu.eyJ2IjoxLCJ0eXAiOiJsaWNlbmNlIiwiZW52IjoidGVzdCIsImxpZCI6ImxpY18wMUtCREUwMDAwVkVDVEVWUlMwMDAwMDAyMCIsInByZCI6Imx5cmljcy12b2NhYi1wYWNrIiwiZWRuIjoic3RhbmRhcmQiLCJzZWF0cyI6MSwiZW1sIjoiZGVtb0BleGVtcGxlLmludmFsaWQiLCJpYXQiOjE3OTYwODMyMDAsImV4cCI6bnVsbH0.kGf_qvLXASEaETVls0r2vS-bEonawA9FaCNxog_x0bsZEzV16VhhYBfI0ibIsTXwjCVbjt0K1iAt5D7Bg-jU-g",
    "expected": "kid_inconnu"
  },
  {
    "name": "postes modifiés (1 → 30) avec la signature d'origine",
    "type": "licence",
    "value": "LCL1.test-vecteurs.eyJ2IjoxLCJ0eXAiOiJsaWNlbmNlIiwiZW52IjoidGVzdCIsImxpZCI6ImxpY18wMUtCREUwMDAwVkVDVEVWUlMwMDAwMDAyMCIsInByZCI6Imx5cmljcy12b2NhYi1wYWNrIiwiZWRuIjoic3RhbmRhcmQiLCJzZWF0cyI6MzAsImVtbCI6ImRlbW9AZXhlbXBsZS5pbnZhbGlkIiwiaWF0IjoxNzk2MDgzMjAwLCJleHAiOm51bGx9.C950U-HsVpucdynEpoweS5ldx0XQNkpwFEjpdarpMP8gebe_Tg-rSCLnPD0a-qwddbqjgT8kHqnDntbLa2mMdA",
    "expected": "signature"
  },
  {
    "name": "licence expirée (exp = iat + 1 jour)",
    "type": "licence",
    "value": "LCL1.test-vecteurs.eyJ2IjoxLCJ0eXAiOiJsaWNlbmNlIiwiZW52IjoidGVzdCIsImxpZCI6ImxpY18wMUtCREUwMDAwVkVDVEVWUlMwMDAwMDAyMCIsInByZCI6Imx5cmljcy12b2NhYi1wYWNrIiwiZWRuIjoic3RhbmRhcmQiLCJzZWF0cyI6MSwiZW1sIjoiZGVtb0BleGVtcGxlLmludmFsaWQiLCJpYXQiOjE3OTYwODMyMDAsImV4cCI6MTc5NjE2OTYwMH0.w1v9vj8YZ8WUwnFDM3fagDuPRCrDg5R0ZyQh6k4tZigePx68tyaZlG_oTlbwPMzO7LNrX4NLGP-Xrn_btvzf4A",
    "expected": "expiree"
  },
  {
    "name": "charge de licence dont typ vaut \"activation\" (préfixe LCL1, signature valide)",
    "type": "licence",
    "value": "LCL1.test-vecteurs.eyJ2IjoxLCJ0eXAiOiJhY3RpdmF0aW9uIiwiZW52IjoidGVzdCIsImxpZCI6ImxpY18wMUtCREUwMDAwVkVDVEVWUlMwMDAwMDAyMCIsInByZCI6Imx5cmljcy12b2NhYi1wYWNrIiwiZWRuIjoic3RhbmRhcmQiLCJzZWF0cyI6MSwiZW1sIjoiZGVtb0BleGVtcGxlLmludmFsaWQiLCJpYXQiOjE3OTYwODMyMDAsImV4cCI6bnVsbH0.n9Im9x4UXLQSTSJ9ybiacdk84GI8u9Zri3Ei2urgLHd43MUAIzAZQntYUQJf5UpO36u2bDLpvCXoDtsw75lSrw",
    "expected": "type",
    "added": "2026-12-04"
  },
  {
    "name": "signature encodée en DER (plus de 64 octets) de la licence valide",
    "type": "licence",
    "value": "LCL1.test-vecteurs.eyJ2IjoxLCJ0eXAiOiJsaWNlbmNlIiwiZW52IjoidGVzdCIsImxpZCI6ImxpY18wMUtCREUwMDAwVkVDVEVWUlMwMDAwMDAyMCIsInByZCI6Imx5cmljcy12b2NhYi1wYWNrIiwiZWRuIjoic3RhbmRhcmQiLCJzZWF0cyI6MSwiZW1sIjoiZGVtb0BleGVtcGxlLmludmFsaWQiLCJpYXQiOjE3OTYwODMyMDAsImV4cCI6bnVsbH0.MEQCIAvedFPh7FabnHcpxKaMHkuZXcdF0DZKcBRI6XWq6TD_AiAgebe_Tg-rSCLnPD0a-qwddbqjgT8kHqnDntbLa2mMdA",
    "expected": "signature_taille",
    "added": "2026-12-04"
  },
  {
    "name": "env ET prd faux tous les deux (production, cleanslate-pro) : l'ordre de l'étape 6 fait foi",
    "type": "licence",
    "value": "LCL1.test-vecteurs.eyJ2IjoxLCJ0eXAiOiJsaWNlbmNlIiwiZW52IjoicHJvZHVjdGlvbiIsImxpZCI6ImxpY18wMUtCREUwMDAwVkVDVEVWUlMwMDAwMDAyMCIsInByZCI6ImNsZWFuc2xhdGUtcHJvIiwiZWRuIjoic3RhbmRhcmQiLCJzZWF0cyI6MSwiZW1sIjoiZGVtb0BleGVtcGxlLmludmFsaWQiLCJpYXQiOjE3OTYwODMyMDAsImV4cCI6bnVsbH0.dhtv_uVARFhLz6cBUBxf3feyy0WMguEKd9Owewv8RyLArfUB1uygsb4651p4ooVkS03UdHMVcOWHR4qa1k5T9w",
    "expected": "environnement",
    "added": "2026-12-04"
  }
]
```

## Ce qu'il ne faut pas faire

- Embarquer ces clés, l'adresse de l'API ou l'écran du pack dans la **version officielle**.
- Envoyer ou stocker `ANDROID_ID` ou `MachineGuid` en clair (seule l'empreinte `dfh` part).
- Appeler un autre serveur, ou charger quoi que ce soit d'autre en ligne.
- Livrer du contenu de langue réel derrière cette licence de démonstration.

## Merci de confirmer (au porteur du projet)

1. L'écran « Pack toutes les langues activé » avec la liste des langues annoncées « bientôt » :
   quelles langues afficher ?
2. La façon de lire `ANDROID_ID` (paquet ou canal de plateforme) et la bibliothèque ECDSA choisie.
3. Le résultat des 15 vecteurs de test (tous attendus conformes).
4. Toute difficulté avec l'API (codes d'erreur, formats) : la session Licences ajuste la
   spécification.
