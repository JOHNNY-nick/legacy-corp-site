"""Sauvegarde zip du projet en fin de phase (en attendant le dépôt Git).

    python scripts/sauvegarde.py 02
    python scripts/sauvegarde.py 04 b   # complément d'une phase déjà sauvegardée → phase-04b_…
    python scripts/sauvegarde.py 09 faq # phase intercalée nommée → phase-09faq_…

Écrit ../legacy-corp-sauvegardes/phase-02_AAAA-MM-JJ.zip, sans build/ ni dist/ (à la racine),
sans qa/captures/, et sans node_modules/, .git/, __pycache__/ ni fichiers .env* / *.env / .dev.vars*
**à tous les niveaux** (2026-12-01 : api/node_modules/ se glissait dans la sauvegarde).
Refuse d'écraser une sauvegarde existante.
"""
from __future__ import annotations

import datetime
import os
import pathlib
import sys
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEST = ROOT.parent / 'legacy-corp-sauvegardes'
EXCLUDED_ROOT = {('build',), ('dist',), ('qa', 'captures')}       # chemins depuis la racine
EXCLUDED_ANYWHERE = {'node_modules', '.git', '__pycache__'}         # noms, à tous les niveaux


def keep_file(name: str) -> bool:
    """Jamais de secret dans une sauvegarde (les vrais vivent hors du projet) : .env*, *.env et
    .dev.vars* (Wrangler, Cloudflare) exclus à tous les niveaux, comme les .pyc."""
    return not (name.endswith('.pyc') or name.startswith(('.env', '.dev.vars')) or name.endswith('.env'))


def excluded_dir(rel: pathlib.PurePath) -> bool:
    return rel.name in EXCLUDED_ANYWHERE or rel.parts in EXCLUDED_ROOT


def files():
    """Fichiers à sauvegarder, dossiers exclus élagués pendant le parcours (pas listés du tout)."""
    for current, dirs, names in os.walk(ROOT):
        base = pathlib.Path(current).relative_to(ROOT)
        dirs[:] = sorted(d for d in dirs if not excluded_dir(base / d))
        for name in sorted(names):
            if not keep_file(name):
                continue
            yield ROOT / base / name, base / name


def main(argv: list[str]) -> int:
    # Optional second argument: lowercase letters for a complement (04 b → phase-04b, 09 faq → phase-09faq).
    if not 1 <= len(argv) <= 2 or not argv[0].isdigit() or (
            len(argv) == 2 and not (argv[1].isascii() and argv[1].isalpha() and argv[1].islower())):
        raise SystemExit(__doc__)
    phase = f'{int(argv[0]):02d}' + (argv[1] if len(argv) == 2 else '')
    DEST.mkdir(exist_ok=True)
    target = DEST / f'phase-{phase}_{datetime.date.today():%Y-%m-%d}.zip'
    if target.exists():
        raise SystemExit(f'existe déjà : {target}')
    count = 0
    with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as archive:
        for path, rel in files():
            archive.write(path, pathlib.PurePath(ROOT.name, rel).as_posix())
            count += 1
    print(f'{target} : {count} fichiers, {target.stat().st_size / 1e6:.1f} Mo')
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
