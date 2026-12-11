# Prompts utiles (à tout moment)

## Ajouter les détails d'un produit

```
Voici les informations réelles sur [Clean Slate / Kratos] :
[colle ici tes informations]

Mets à jour docs/04-contenus.md puis content/[page].json. Remplace les placeholders
concernés, respecte les contraintes du moteur (titres 2×18 caractères, 4 bénéfices,
3 chiffres). Si les informations ne tiennent pas dans les 4 chapitres, propose-moi où les
placer (bloc complémentaire sous le contact, nouvelle page…) avant de le faire.
Rebuild, QA de la page, journal.
```

## Corriger un problème visuel

```
Sur la page [page], à [début / milieu / fin du scroll / contact], en [desktop / mobile],
je vois : [description]. [Capture collée]
Diagnostique la cause avant de corriger, explique-la en 2 lignes, corrige, et montre-moi
une capture avant / après.
```

## Changer une forme de verre

```
Sur la page [page], la forme [actuelle] ne me plaît pas parce que [raison].
Propose 3 alternatives jugées en verre dans preview.html (bibliothèque ou forme sur
mesure), montre les captures, et attends mon choix.
```

## Reprendre après une pause ou un /clear

```
Relis CLAUDE.md et docs/JOURNAL.md. Résume où on en est en 5 lignes, ce qui reste à
faire et les placeholders encore ouverts. Ne modifie rien.
```

## Préparer la version anglaise (v2)

```
Prépare la version anglaise selon docs/02-cahier-technique.md §10 : content/en/*.json
traduits (titres 2×18 caractères en anglais aussi), sortie dist/en/, sélecteur FR / EN
dans le header, balises hreflang. Montre-moi les traductions avant de construire.
```
