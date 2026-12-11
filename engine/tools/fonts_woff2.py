"""Space Grotesk : TTF → WOFF2 réduit au jeu de caractères du site (phase 10, outil de dev).

    python engine/tools/fonts_woff2.py            # écrit engine/assets/fonts/*.woff2
    python engine/tools/fonts_woff2.py --check    # contrôle seul (code 1 si un caractère manque)

Licence (vérifiée le 2026-12-01) : SIL OFL 1.1, « Copyright 2020 The Space Grotesk Project
Authors », sans *Reserved Font Name* déclaré après le copyright. La conversion de format et
le sous-ensemble font une « Modified Version » qui peut garder le nom « Space Grotesk ».
Condition 2 : le copyright et la licence accompagnent chaque copie. Ils restent dans la
table `name` (champs 0, 13, 14) et `engine/licenses/Space-Grotesk-OFL.txt` est copié à côté
des polices par le build.

Sous-ensemble : latin de base, Latin-1, Latin étendu-A, ponctuation générale, flèches,
symboles monétaires et lettres utiles, plus tout caractère trouvé dans les textes du site
(`content/`, gabarits, scripts). Le contrôle échoue si un caractère des textes existe dans la
police d'origine mais pas dans le sous-ensemble. Dépendances de dev : fonttools, brotli.
"""
from __future__ import annotations

import argparse
import html
import pathlib
import sys

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = pathlib.Path(__file__).resolve().parents[2]
FONTS = ROOT / 'engine/assets/fonts'
WEIGHTS = (300, 400, 500, 600, 700)
RANGES = [(0x20, 0x7E), (0xA0, 0xFF), (0x100, 0x17F), (0x2000, 0x206F), (0x20A0, 0x20CF),
          (0x2100, 0x214F), (0x2190, 0x21FF), (0x2212, 0x2212), (0x02C6, 0x02DD)]
FEATURES = ['ccmp', 'locl', 'liga', 'kern', 'mark', 'mkmk', 'tnum', 'pnum']
NAME_IDS = [0, 1, 2, 3, 4, 5, 6, 13, 14]           # copyright, noms, licence et son adresse
SOURCES = ['content/*.json', 'engine/index.html', 'engine/editorial.html', 'engine/js/*.js',
           'engine/css/*.css', 'engine/tools/build_all.py']


def site_chars() -> set[int]:
    chars: set[int] = set()
    for pattern in SOURCES:
        for path in ROOT.glob(pattern):
            text = html.unescape(path.read_text(encoding='utf-8'))
            chars.update(ord(c) for c in text if ord(c) >= 0x20)
    return chars


def wanted() -> set[int]:
    codes = {c for a, b in RANGES for c in range(a, b + 1)}
    return codes | site_chars()


def check(cmap_sub: set[int], cmap_full: set[int]) -> list[str]:
    missing = sorted(c for c in site_chars() if c in cmap_full and c not in cmap_sub)
    return [f'U+{c:04X} {chr(c)!r}' for c in missing]


def build(weight: int, codes: set[int]) -> tuple[int, int, list[str]]:
    src = FONTS / f'space-grotesk-{weight}.ttf'
    dst = FONTS / f'space-grotesk-{weight}.woff2'
    font = TTFont(src)
    full = set(font.getBestCmap())
    opts = subset.Options()
    opts.layout_features = FEATURES
    opts.name_IDs = NAME_IDS
    opts.name_languages = ['*']
    opts.flavor = 'woff2'
    opts.hinting = False                            # rendu identique sur écrans modernes, fichiers plus légers
    opts.desubroutinize = True
    sub = subset.Subsetter(opts)
    sub.populate(unicodes=codes & full)
    sub.subset(font)
    font.flavor = 'woff2'
    font.save(dst)
    missing = check(set(font.getBestCmap()), full)
    return src.stat().st_size, dst.stat().st_size, missing


def main() -> int:
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    if a.check:
        bad = []
        for w in WEIGHTS:
            woff = FONTS / f'space-grotesk-{w}.woff2'
            if not woff.exists():
                print(f'{woff.name} absent : lancez sans --check')
                return 1
            full = set(TTFont(FONTS / f'space-grotesk-{w}.ttf').getBestCmap())
            bad += [f'{w} : {m}' for m in check(set(TTFont(woff).getBestCmap()), full)]
        print('\n'.join(bad) if bad else 'Jeu de caractères complet.')
        return 1 if bad else 0
    codes = wanted()
    total_in = total_out = 0
    failed = False
    for w in WEIGHTS:
        size_in, size_out, missing = build(w, codes)
        total_in += size_in
        total_out += size_out
        print(f'space-grotesk-{w} : {size_in / 1000:.1f} Ko → {size_out / 1000:.1f} Ko'
              + (f'  MANQUANTS : {", ".join(missing)}' if missing else ''))
        failed |= bool(missing)
    print(f'Total : {total_in / 1000:.1f} Ko → {total_out / 1000:.1f} Ko')
    absent = sorted(c for c in site_chars() if c not in set(TTFont(FONTS / 'space-grotesk-400.ttf').getBestCmap()))
    if absent:
        print('Hors police d’origine (police de repli du système) : '
              + ' '.join(f'U+{c:04X}' for c in absent if c > 0x7E))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
