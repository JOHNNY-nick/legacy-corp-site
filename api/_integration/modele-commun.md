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
{ "v": 1, "typ": "licence", "env": "test", "lid": "lic_…26 car.", "prd": "{{PRD}}",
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
6. `v == 1`, `typ == "licence"`, **`env == "test"`** (version démo), **`prd == "{{PRD}}"`**,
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
{ "v": 1, "typ": "activation", "env": "test", "aid": "act_…", "lid": "lic_…", "prd": "{{PRD}}",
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
brut n'est jamais envoyé ni stocké** ; seul `dfh` part vers le serveur. {{DEVICE_RULES}}

### Clés publiques à épingler dans la VERSION DÉMO (et seulement elle)

Contenu exact du fichier `cles-demo.json` (aucune clé privée) :

```json
{{CLES_DEMO}}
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
| Développement (maintenant) | `http://127.0.0.1:5191` (serveur local lancé par le porteur du projet){{BASE_EXTRA}} |
| Démonstration en ligne (plus tard) | adresse `https://…` fixe, communiquée après le déploiement sur Cloudflare |

HTTP en clair seulement vers ces adresses locales de développement. Requêtes `POST`, en-tête
`Content-Type: application/json`, corps JSON de 8 Kio au plus. Toutes les réponses sont en JSON
et portent `"mode": "demonstration"`. Une erreur a toujours la forme
`{"error": {"code": "…", "message": "texte en français"}, "mode": "demonstration"}` : décider
d'après `code`, afficher `message` si besoin.

### Activer (ou renouveler) : `POST <base>/api/activate`

```json
{ "licence": "LCL1.…", "device": { "hash": "<dfh>", "label": "{{LABEL_EXEMPLE}}" },
  "app": { "product": "{{PRD}}", "version": "0.1.0-demo" } }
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
`prd == "{{PRD}}"` et **maintenant = {{VERIFY_AT}}** (secondes Unix). Pour un jeton : la licence
de référence a `lid = "{{LID}}"`, et l'empreinte se calcule avec l'identifiant de l'appareil du
cas (`other_device_id` s'il est présent). `expected` : `valide`, ou la raison du refus
(`signature`, `signature_taille`, `kid_inconnu`, `type`, `produit`, `environnement`, `expiree`,
`autre_appareil`, `expire`), selon l'ordre des contrôles ci-dessus. Les cas marqués `added`
ont été ajoutés le 2026-12-04 ; les autres sont inchangés.

Clé « test-vecteurs » (publique, et privée publiée pour pouvoir fabriquer d'autres cas) :

```json
{{CLE_VECTEURS}}
```

Appareils de référence :

```json
{{APPAREILS}}
```

Cas :

```json
{{CAS}}
```
