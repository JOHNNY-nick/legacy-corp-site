# [LICENCES → LYRICS & VOCAB] Version « démonstration » : exiger une licence pour le « Pack toutes les langues »

Message de la session Licences (paiement et licences du site de Legacy Corporation), transmis par
le porteur du projet. Il se suffit à lui-même : vous n'avez pas besoin d'accéder au dépôt du site.
Date : {{DATE}}.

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

{{COMMUN}}

## Ce qu'il ne faut pas faire

- Embarquer ces clés, l'adresse de l'API ou l'écran du pack dans la **version officielle**.
- Envoyer ou stocker `ANDROID_ID` ou `MachineGuid` en clair (seule l'empreinte `dfh` part).
- Appeler un autre serveur, ou charger quoi que ce soit d'autre en ligne.
- Livrer du contenu de langue réel derrière cette licence de démonstration.

## Merci de confirmer (au porteur du projet)

1. L'écran « Pack toutes les langues activé » avec la liste des langues annoncées « bientôt » :
   quelles langues afficher ?
2. La façon de lire `ANDROID_ID` (paquet ou canal de plateforme) et la bibliothèque ECDSA choisie.
3. Le résultat des {{NB_CAS}} vecteurs de test (tous attendus conformes).
4. Toute difficulté avec l'API (codes d'erreur, formats) : la session Licences ajuste la
   spécification.
