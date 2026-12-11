"""Captures de contrôle d'une page cinématique (étape 5 du skill). Outil de dev uniquement.

    python qa/tools/captures.py http://127.0.0.1:5180/ qa/captures/phase-02 [--prefix accueil]
        [--browsers chromium,firefox,webkit] [--tablet]

Pour chaque navigateur et format : 0 %, 34 %, 62 %, 94 % du scroll puis le contact,
via les crochets window.__glassSite. Formats : 1440×900 et 390×844 (+ 1024×768 avec
--tablet, phases 10 et 11). Relève les erreurs et avertissements de la console, les
requêtes vers un autre hôte, les fragments et le lien mailto:. Code de sortie 1 si la
console n'est pas vide ou si une requête externe est détectée.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

FORMATS = {'desktop': (1440, 900), 'mobile': (390, 844)}
TABLET = {'tablette': (1024, 768)}
STOPS = [('000', 0.0), ('034', 0.34), ('062', 0.62), ('094', 0.94)]
# Chromium sans tête : on force le vrai GPU (≈ 45 i/s). Le rendu logiciel SwiftShader
# (--swiftshader) tombe sous 1 i/s et fait expirer les captures ; secours seulement.
LAUNCH_ARGS = {'chromium': ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist']}
SWIFTSHADER = ['--use-angle=swiftshader', '--enable-unsafe-swiftshader']
# Avertissements documentés (docs/JOURNAL.md, « Avertissements documentés ») : relevés
# dans le rapport, mais ne font pas échouer la QA. Tout autre message la fait échouer.
DOCUMENTED = (
    'warning: [glass] radial morph unavailable for "fragment-1" (Contour has no visibility kernel.); '
    'using arc-length matching.',                                                       # A1
    'WebGL warning: generateMipmap: Tex image TEXTURE_2D level 0 is incurring lazy initialization.',  # A2
    'warning: [glass] radial morph unavailable for "fragment-3" (Contour has no visibility kernel.); '
    'using arc-length matching.',                                                       # A3 (Clean Slate)
    'warning: [glass] radial morph unavailable for "fragment-0" (Contour has no visibility kernel.); '
    'using arc-length matching.',                                                       # A4 (Sur mesure)
    'warning: [glass] radial morph unavailable for "fragment-2" (Contour has no visibility kernel.); '
    'using arc-length matching.',                                                       # A4 (Sur mesure)
)


def undocumented(messages: list[str]) -> list[str]:
    return [m for m in messages if not any(d in m for d in DOCUMENTED)]


def run(url: str, out: pathlib.Path, prefix: str, browsers: list[str], tablet: bool) -> int:
    out.mkdir(parents=True, exist_ok=True)
    host = urlparse(url).netloc
    formats = dict(FORMATS, **(TABLET if tablet else {}))
    report, failed = [], False
    with sync_playwright() as p:
        for name in browsers:
            browser = getattr(p, name).launch(args=LAUNCH_ARGS.get(name, []))
            for label, (w, h) in formats.items():
                mobile = w < 600
                ctx_opts = dict(viewport={'width': w, 'height': h}, has_touch=mobile)
                if mobile and name != 'firefox':   # Firefox ne gère pas is_mobile
                    ctx_opts['is_mobile'] = True
                ctx = browser.new_context(**ctx_opts)
                page = ctx.new_page()
                console, external = [], []
                page.on('console', lambda m: m.type in ('error', 'warning') and console.append(f'{m.type}: {m.text}'))
                page.on('pageerror', lambda e: console.append(f'pageerror: {e}'))
                page.on('request', lambda r: urlparse(r.url).scheme in ('http', 'https')
                        and urlparse(r.url).netloc != host and external.append(r.url))
                page.goto(url)
                page.wait_for_function('window.__glassSite && window.__glassSite.pieces.length > 0', timeout=60000)
                page.wait_for_selector('#loader', state='detached', timeout=20000)
                # positions intermédiaires (50 %, 44-56 %) : l'aimantage des chapitres est coupé pour la QA
                page.add_style_tag(content='html { scroll-snap-type: none !important; }')
                tag = f'{prefix}{name}-{label}'
                for stop, value in STOPS:
                    page.evaluate(f'window.__glassSite.snap({value})')
                    page.wait_for_timeout(1400)
                    page.screenshot(path=str(out / f'{tag}-{stop}.png'))
                page.evaluate('window.__glassSite.snapContact(1)')
                page.wait_for_timeout(3200)            # fin de la transition du contact (1,8 s trop court)
                page.screenshot(path=str(out / f'{tag}-contact.png'))
                entry = {'navigateur': name, 'format': f'{label} {w}x{h}',
                         'fragments': page.evaluate('window.__glassSite.pieces'),
                         'mailto': page.evaluate('window.__glassSite.mailto()'),
                         'console': console, 'console_non_documentee': undocumented(console),
                         'requetes_externes': sorted(set(external))}
                failed |= bool(entry['console_non_documentee'] or external)
                report.append(entry)
                print(f"{tag}: {len(entry['fragments'])} fragments, console {len(console)} "
                      f"(non documentée {len(entry['console_non_documentee'])}), "
                      f"externes {len(entry['requetes_externes'])}")
                ctx.close()
            browser.close()
    (out / f'{prefix}rapport.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    return 1 if failed else 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('url')
    ap.add_argument('out')
    ap.add_argument('--prefix', default='')
    ap.add_argument('--browsers', default='chromium')
    ap.add_argument('--tablet', action='store_true')
    ap.add_argument('--stops', help='positions en %%, ex. 0,34,50,62 (défaut 0,34,62,94)')
    ap.add_argument('--swiftshader', action='store_true', help='rendu logiciel (sans GPU)')
    a = ap.parse_args()
    if a.swiftshader:
        LAUNCH_ARGS['chromium'] = SWIFTSHADER
    prefix = f'{a.prefix}-' if a.prefix else ''
    if a.stops:
        STOPS[:] = [(f'{int(s):03d}', int(s) / 100) for s in a.stops.split(',')]
    return run(a.url, pathlib.Path(a.out), prefix, a.browsers.split(','), a.tablet)


if __name__ == '__main__':
    sys.exit(main())
