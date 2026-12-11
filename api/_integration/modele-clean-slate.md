# [LICENCES → CLEAN SLATE] Version « démonstration » de Clean Slate : exiger une licence de démonstration

Message de la session Licences (paiement et licences du site de Legacy Corporation), transmis par
le porteur du projet. Il se suffit à lui-même : vous n'avez pas besoin d'accéder au dépôt du site.
Date : {{DATE}}.

## Décision du porteur du projet

- Clean Slate aura une **version « démonstration »**, **distincte de la version officielle**,
  **publique** (téléchargeable sur le site de démonstration de Legacy Corporation).
- Cette version démo **exige une licence de démonstration** de **Clean Slate Pro** (achetée par
  un paiement **simulé** sur le site de démonstration) mais **ne débloque aucune fonction
  réelle** : Clean Slate Pro n'est pas développé. Une licence valide affiche seulement un écran
  **« Édition Pro (démonstration) activée »**. La mention **« démonstration »** est visible en
  permanence dans l'application.
- **La version officielle ne change pas** : elle n'embarque aucune des clés ci-dessous, n'appelle
  pas l'API de démonstration et, le jour où Pro existera, n'acceptera que des licences de
  production (`env == "production"`). Clean Slate Community reste gratuit, sans licence, et
  n'envoie aucune donnée.
- Rien n'est en ligne pour l'instant : le développement se fait contre un **serveur local**.

## Ce qu'il faut construire

1. Une **variante de compilation « démo »** (constante de compilation, configuration ou profil
   de build), qui seule contient : les clés épinglées ci-dessous, l'adresse de l'API (réglage),
   l'écran d'activation et la mention « démonstration ».
2. Un écran **« Licence de démonstration »** :
   - importer un fichier `.lic` ou coller la clé ;
   - vérifier la licence **hors ligne** (signature, `env == "test"`, `prd == "cleanslate-pro"`) ;
   - activer en ligne (`POST /api/activate`), vérifier le jeton reçu, stocker licence et jeton ;
   - afficher **« Édition Pro (démonstration) activée »**, le titulaire (`eml`), les postes
     (`seats.used` / `seats.total`, « 1 poste », « 3 postes »), la date de fin du jeton ;
   - boutons « Libérer ce poste » et, sur le refus 409, la liste des postes à libérer.
3. Le **renouvellement** automatique du jeton et le fonctionnement hors ligne (règles plus bas).
4. Le **stockage local** : `%LOCALAPPDATA%\Legacy Corporation\Clean Slate\demo-licence.json`
   (licence + jeton + plus grande date vue), protégé par DPAPI si c'est simple ; ce n'est pas un
   secret critique (le jeton ne vaut que pour cet appareil).

## Vérification ECDSA P-256 avec Windows CNG

La signature est au format **IEEE P1363** (`r ‖ s`, 64 octets) : c'est le format natif de CNG.

- **C# / .NET 8** (implémentation CNG sous Windows) :
  ```csharp
  using var ecdsa = ECDsa.Create(new ECParameters {
      Curve = ECCurve.NamedCurves.nistP256,
      Q = new ECPoint { X = Base64UrlDecode(jwk.x), Y = Base64UrlDecode(jwk.y) } });
  bool ok = ecdsa.VerifyData(Encoding.ASCII.GetBytes($"LCL1.{kid}.{charge}"), signature64,
      HashAlgorithmName.SHA256, DSASignatureFormat.IeeeP1363FixedFieldConcatenation);
  ```
  (P1363 est le format par défaut de `VerifyData` ; l'écrire explicitement évite toute surprise.)
- **Rust** (CNG via la caisse `windows`) : `BCryptOpenAlgorithmProvider(BCRYPT_ECDSA_P256_ALGORITHM)`,
  puis `BCryptImportKeyPair` avec un `BCRYPT_ECCPUBLIC_BLOB` = en-tête
  `{ dwMagic: BCRYPT_ECDSA_PUBLIC_P256_MAGIC (0x31534345), cbKey: 32 }` suivi de `X` (32 octets) et
  `Y` (32 octets) ; hacher le message en SHA-256 (`BCryptHash` / `BCRYPT_SHA256_ALGORITHM`), puis
  `BCryptVerifySignature(clé, None, hash, signature64, 0)` : `STATUS_SUCCESS` = valide,
  `STATUS_INVALID_SIGNATURE` = invalide.
- Choisissez où vit la vérification (cœur Rust ou interface .NET) ; une seule implémentation
  suffit, à condition de passer **tous** les vecteurs de test.

## Pour essayer dès maintenant (serveur local)

Le porteur du projet lance le serveur local (`npm run site` dans `api/` du dépôt du site) :
**`http://127.0.0.1:5191`** (site + API sur la même adresse). Pour obtenir une licence :
boutique du site local → Clean Slate Pro → paiement simulé → page de succès → « Télécharger le
fichier .lic ». Ou, plus simple, le porteur du projet produit un fichier `.lic` en une commande
(`node _outils/licence-demo-locale.mjs --produit cleanslate-pro --postes 3` dans `api/`) et vous
le transmet. Ces licences sont signées par la clé `test-2026-12` (épinglée ci-dessous). Plus
tard, l'adresse `https://…` de la démo en ligne remplacera ce réglage, sans changer le code.

{{COMMUN}}

## Ce qu'il ne faut pas faire

- Embarquer ces clés, l'adresse de l'API ou l'écran de démonstration dans la **version
  officielle**.
- Envoyer ou stocker le `MachineGuid` en clair (seule l'empreinte `dfh` part).
- Appeler un autre serveur, ou charger quoi que ce soit d'autre en ligne.
- Débloquer une fonction réelle avec une licence de démonstration.

## Merci de répondre (au porteur du projet)

1. Où vivra la vérification (C# ou Rust) et le nom de la variante démo (profil de build).
2. Le résultat des {{NB_CAS}} vecteurs de test (tous attendus conformes).
3. Toute difficulté avec l'API (codes d'erreur, formats) : la session Licences ajuste la
   spécification.
