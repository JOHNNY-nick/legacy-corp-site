"""Page de test pour juger une forme ou une palette en verre (outil de dev uniquement).

    python qa/tools/page_test.py clean-slate test-cs-A --shape brand/cleanslate-symbol-glass-A.svg \
        --palette "#0f766e,#0d9488,#14b8a6,#5eead4,#0175f2" [--tint "#9fe8dc"] [--frame '{"radius": 0.4}']

Copie dist/<page>/ (déjà construite par build_all.py) vers dist/<nom>/, remplace la forme
(--shape, optionnel) et réécrit config.js. Page "" = l'accueil (racine de dist/) : ses chemins
relatifs sont décalés d'un dossier. Même profondeur que la page d'origine : ../shared/ reste valable. Les
pages de test disparaissent au prochain build_all.py (dist/ est vidé) ; ne jamais les
publier.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
DIST = ROOT / 'dist'


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('page')
    ap.add_argument('name')
    ap.add_argument('--shape', help='SVG de remplacement (sinon la forme de la page est gardée)')
    ap.add_argument('--palette', required=True)
    ap.add_argument('--tint')
    ap.add_argument('--frame')
    ap.add_argument('--extra', help='objet JSON de clés ajoutées à config.js (glass_paint, glass_tint_glow…)')
    ap.add_argument('--fragments', type=int, default=4, help='un solide séparé au-delà est ignoré par le moteur')
    a =ap.parse_args()
    if not re.fullmatch(r'test-[a-zA-Z0-9-]+', a.name):
        sys.exit('nom attendu : test-…')
    src, dst = DIST / a.page, DIST / a.name
    if not (src / 'config.js').exists():
        sys.exit(f'{src} absent : lancer build_all.py d\'abord')
    if dst.exists():
        shutil.rmtree(dst)
    root_page = src.resolve() == DIST.resolve()           # l'accueil vit à la racine de dist/
    if root_page:
        dst.mkdir()
        for name in ('index.html', 'config.js', 'favicon.svg', 'theme.css'):
            if (src / name).exists():
                shutil.copyfile(src / name, dst / name)
        shutil.copytree(src / 'assets', dst / 'assets')
        # un niveau plus bas : chaque chemin relatif de la page remonte d'un dossier
        page = (dst / 'index.html').read_text(encoding='utf-8')
        page = re.sub(r'((?:href|src)=")(?!#|[a-z]+:|\.\./|/)(?:\./)?', r'\1../', page)
        page = page.replace('"./shared/', '"../shared/')
        (dst / 'index.html').write_text(page, encoding='utf-8')
    else:
        shutil.copytree(src, dst)
    shape = dst / 'assets/shapes/shape.svg'
    if a.shape:
        shutil.copyfile(ROOT / a.shape, shape)
    version = hashlib.sha256(shape.read_bytes()).hexdigest()[:10]
    palette = [c.strip() for c in a.palette.split(',')]
    if len(palette) != 5 or not all(re.fullmatch(r'#[0-9a-fA-F]{6}', c) for c in palette):
        sys.exit('5 couleurs #rrggbb attendues')
    extra = ''
    if a.frame:
        extra += f',\n    frame: {json.dumps(json.loads(a.frame))}'
    if a.tint:
        extra += f',\n    glass_tint: {json.dumps(a.tint)}'
    for key, value in json.loads(a.extra or '{}').items():      # autres clés de config.js
        extra += f',\n    {key}: {json.dumps(value)}'
    (dst / 'config.js').write_text(
        f'// Page de test ({a.name}) : ne pas publier.\nexport default {{\n'
        f"    shapes: ['./assets/shapes/shape.svg?v={version}'],\n"
        f"    palette: [{', '.join(repr(c) for c in palette)}],\n"
        f'    fragments: {a.fragments}{extra}\n}};\n', encoding='utf-8')
    html = dst / 'index.html'
    text = html.read_text(encoding='utf-8')
    text = re.sub(r'(config\.js\?v=)[0-9a-f]+', lambda m: m.group(1) + hashlib.sha256(
        (dst / 'config.js').read_bytes()).hexdigest()[:10], text)
    text = text.replace('<head>', '<head>\n<meta name="robots" content="noindex">', 1)
    html.write_text(text, encoding='utf-8')
    print(f'{a.name} : http://127.0.0.1:5180/{a.name}/')
    return 0


if __name__ == '__main__':
    sys.exit(main())
