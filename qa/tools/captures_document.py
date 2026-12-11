"""Captures de contrôle des pages « document » (pages légales, FAQ ; sans 3D). Outil de dev uniquement.

    python qa/tools/captures_document.py http://127.0.0.1:5180 qa/captures/phase-09 mentions-legales confidentialite

Pour chaque page, en desktop (1440×900) et mobile (390×844) : capture du haut de page et capture
pleine page, console (toute entrée fait échouer), requêtes vers un autre hôte, cookies et
stockage (localStorage, sessionStorage) après la visite, nombre de <h1>, liens sortants sans
rel="noopener". Code de sortie 1 au moindre écart.
"""
import argparse
import json
import pathlib
import sys
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from captures import LAUNCH_ARGS  # noqa: E402  (vrai GPU, comme les autres outils de QA)

FORMATS = {'desktop': (1440, 900), 'mobile': (390, 844)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('base')
    ap.add_argument('out')
    ap.add_argument('pages', nargs='+')
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    host = urlparse(a.base).netloc
    report, failed = {}, False
    with sync_playwright() as p:
        browser = p.chromium.launch(args=LAUNCH_ARGS['chromium'])
        for slug in a.pages:
            for fmt, (w, h) in FORMATS.items():
                ctx = browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=1)
                page = ctx.new_page()
                console, external = [], []
                page.on('console', lambda m: console.append(f'{m.type}: {m.text}'))
                page.on('pageerror', lambda e: console.append(f'pageerror: {e}'))
                page.on('request', lambda r: external.append(r.url) if urlparse(r.url).netloc not in (host, '') else None)
                page.goto(f'{a.base.rstrip("/")}/{slug}/', wait_until='networkidle')
                page.wait_for_function('!document.body.classList.contains("is-loading")', timeout=10000)
                page.wait_for_timeout(600)
                name = f'{slug}-{fmt}'
                page.screenshot(path=str(out / f'{name}-haut.png'))
                page.screenshot(path=str(out / f'{name}-pleine.png'), full_page=True)
                facts = page.evaluate('''() => ({
                    h1: document.querySelectorAll('h1').length,
                    storage: localStorage.length + sessionStorage.length,
                    overflowX: document.documentElement.scrollWidth > window.innerWidth,
                    badOutbound: [...document.querySelectorAll('a[href^="https://"]')]
                        .filter(l => !l.relList.contains('noopener') || l.target).map(l => l.href),
                })''')
                facts.update(console=console, external=external, cookies=len(ctx.cookies()))
                ok = (not console and not external and not facts['cookies'] and not facts['storage']
                      and facts['h1'] == 1 and not facts['overflowX'] and not facts['badOutbound'])
                failed |= not ok
                report[name] = facts
                print(f'{name:<30} {"OK" if ok else "ÉCART"}  h1 {facts["h1"]}, console {len(console)}, '
                      f'externes {len(external)}, cookies {facts["cookies"]}, stockage {facts["storage"]}, '
                      f'débordement {facts["overflowX"]}')
                ctx.close()
        browser.close()
    (out / 'documents-rapport.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
