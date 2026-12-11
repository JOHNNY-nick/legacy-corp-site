"""Preuves de la phase 10 : page sans WebGL, mouvement réduit, mode léger (outil de dev).

    python qa/tools/modes.py http://127.0.0.1:5180/ --out qa/captures/phase-10/modes [--only sans-webgl]

- sans-webgl : Chromium lancé avec les API 3D coupées (--disable-3d-apis) ; les 6 pages 3D en
  desktop et mobile, pleine page : classe no-webgl, image fixe de l'objet visible et chargée,
  tous les chapitres lisibles (aucun `inert`), formulaire présent sans action mailto:, console
  sans erreur, aucune requête externe ;
- mouvement-reduit : accueil et Kratos (desktop), prefers-reduced-motion: reduce, à 0 % et 94 % :
  le fond et les étincelles ne bougent pas entre deux captures à 1 s d'écart (pixels identiques
  hors objet), compteurs déjà à leur valeur finale ;
- mode-leger : navigator.hardwareConcurrency forcé à 2 avant le chargement ; accueil et
  Qui sommes-nous : __glassSite.light vrai (accueil), classe is-light, captures 0 % et 62 %.
Code de sortie 1 au moindre écart.
"""
from __future__ import annotations

import argparse
import io
import json
import pathlib
import sys
from urllib.parse import urlparse

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from captures import LAUNCH_ARGS, undocumented  # noqa: E402

PAGES_3D = {'accueil': '', 'kratos': 'kratos/', 'clean-slate': 'clean-slate/', 'lyrics-vocab': 'lyrics-vocab/',
            'cybersecurite': 'cybersecurite/', 'sur-mesure': 'sur-mesure/'}
FORMATS = {'desktop': (1440, 900), 'mobile': (390, 844)}


def watch(page, host):
    console, external = [], []
    page.on('console', lambda m: console.append(f'{m.type}: {m.text}') if m.type in ('error', 'warning') else None)
    page.on('pageerror', lambda e: console.append(f'pageerror: {e}'))
    page.on('request', lambda r: urlparse(r.url).scheme in ('http', 'https') and urlparse(r.url).netloc != host
            and external.append(r.url))
    return console, external


def without_webgl(p, base, out, host) -> dict:
    report = {}
    browser = p.chromium.launch(args=['--disable-3d-apis'])
    for name, path in PAGES_3D.items():
        for fmt, (w, h) in FORMATS.items():
            mobile = w < 600
            ctx = browser.new_context(viewport={'width': w, 'height': h}, has_touch=mobile, is_mobile=mobile)
            page = ctx.new_page()
            console, external = watch(page, host)
            page.goto(base + path, wait_until='networkidle')
            page.wait_for_function('document.documentElement.classList.contains("no-webgl")', timeout=15000)
            page.wait_for_timeout(1200)
            facts = page.evaluate('''() => {
              const img = document.querySelector('.no3d-object');
              const form = document.querySelector('#contact-form');
              return { image: !!img && img.complete && img.naturalWidth > 0 && getComputedStyle(img).display !== 'none',
                       inert: document.querySelectorAll('[inert]').length,
                       loader: !!document.querySelector('.loader:not(.is-done)') && getComputedStyle(document.querySelector('.loader')).visibility !== 'hidden',
                       form: !!form && !(form.getAttribute('action') || '').startsWith('mailto:'),
                       titres: [...document.querySelectorAll('.slide-title')].map(t => t.innerText.replace(/\\s+/g, ' ').trim()) };
            }''')
            if not facts['image']:                      # image en lazy : on la fait défiler à l'écran
                page.locator('.no3d-object').scroll_into_view_if_needed()
                page.wait_for_timeout(600)
                facts['image'] = page.evaluate('(() => { const i = document.querySelector(".no3d-object"); return !!i && i.complete && i.naturalWidth > 0; })()')
                page.evaluate('window.scrollTo(0, 0)')
            page.screenshot(path=str(out / f'sans-webgl-{name}-{fmt}.png'))
            page.screenshot(path=str(out / f'sans-webgl-{name}-{fmt}-pleine.png'), full_page=True)
            problems = []
            if not facts['image']:
                problems.append('image fixe absente ou non chargée')
            if facts['inert']:
                problems.append(f'{facts["inert"]} élément(s) inert')
            if facts['loader']:
                problems.append('préchargeur encore visible')
            if not facts['form']:
                problems.append('formulaire absent ou posté vers mailto:')
            errors = [c for c in console if not c.startswith('warning')]
            problems += errors + [f'externe : {u}' for u in external]
            report[f'{name}-{fmt}'] = {'faits': facts, 'problemes': problems}
            print(f'sans WebGL  {name:14} {fmt:8} ' + ('OK' if not problems else 'ÉCARTS : ' + ' | '.join(problems)))
            ctx.close()
    browser.close()
    return report


def ready3d(page):
    page.wait_for_function('window.__glassSite && window.__glassSite.pieces.length > 0', timeout=60000)
    page.wait_for_selector('#loader', state='detached', timeout=20000)
    page.add_style_tag(content='html { scroll-snap-type: none !important; }')


def reduced_motion(p, base, out, host) -> dict:
    report = {}
    browser = p.chromium.launch(args=LAUNCH_ARGS['chromium'])
    for name in ('accueil', 'kratos'):
        ctx = browser.new_context(viewport={'width': 1440, 'height': 900}, reduced_motion='reduce')
        page = ctx.new_page()
        console, external = watch(page, host)
        page.goto(base + PAGES_3D[name])
        ready3d(page)
        problems = []
        for stop, value in (('000', 0), ('094', 0.94)):
            page.mouse.move(300, 300)
            page.evaluate(f'window.__glassSite.snap({value})')
            page.wait_for_timeout(2500)
            page.mouse.move(1100, 700)                 # le pointeur bouge : l'objet ne doit pas s'incliner
            page.wait_for_timeout(1200)
            a = Image.open(io.BytesIO(page.screenshot())).convert('RGB')
            page.wait_for_timeout(1000)
            b = Image.open(io.BytesIO(page.screenshot())).convert('RGB')
            a.save(out / f'mouvement-reduit-{name}-{stop}.png')
            # Un vrai déplacement donne des écarts nets (> 40 niveaux) ; le bruit de rendu sous-pixel
            # de la transmission (pointillés sur les arêtes du verre, invisible) reste en dessous.
            grey = ImageChops.difference(a, b).convert('L')
            values = list(grey.get_flattened_data())
            moved = sum(1 for v in values if v > 40) / len(values)
            noise = sum(1 for v in values if v > 12) / len(values)
            print(f'   {name} {stop} : écarts nets {moved:.3%}, bruit > 12 niveaux {noise:.2%}, écart max {max(values)}')
            if moved > 0.0005:
                problems.append(f'{stop} : {moved:.2%} des pixels bougent nettement en 1 s')
            if stop == '094':
                figures = page.evaluate('[...document.querySelectorAll(".figure-value")].map(e => [e.textContent, e.dataset.count])')
                if any(float(t or 0) != float(c or 0) for t, c in figures):
                    problems.append(f'compteurs pas à leur valeur finale : {figures}')
        problems += undocumented(console) + [f'externe : {u}' for u in external]
        report[name] = problems
        print(f'mouvement réduit {name:10} ' + ('OK' if not problems else 'ÉCARTS : ' + ' | '.join(problems)))
        ctx.close()
    browser.close()
    return report


def light_mode(p, base, out, host) -> dict:
    report = {}
    browser = p.chromium.launch(args=LAUNCH_ARGS['chromium'])
    for name, path in (('accueil', ''), ('qui-sommes-nous', 'qui-sommes-nous/')):
        ctx = browser.new_context(viewport={'width': 1440, 'height': 900})
        ctx.add_init_script("Object.defineProperty(navigator, 'hardwareConcurrency', { get: () => 2 });")
        page = ctx.new_page()
        console, external = watch(page, host)
        page.goto(base + path)
        problems = []
        if name == 'accueil':
            ready3d(page)
            if not page.evaluate('window.__glassSite.light'):
                problems.append('__glassSite.light faux')
            if not page.evaluate('document.documentElement.classList.contains("is-light")'):
                problems.append('classe is-light absente')
            for stop, value in (('000', 0), ('062', 0.62)):
                page.evaluate(f'window.__glassSite.snap({value})')
                page.wait_for_timeout(2200)
                page.screenshot(path=str(out / f'mode-leger-{name}-{stop}.png'))
            if page.evaluate('window.__glassSite.without3D'):
                problems.append('basculé sans 3D')
        else:
            page.wait_for_function('!document.body.classList.contains("is-loading")', timeout=60000)
            page.wait_for_timeout(2500)
            page.screenshot(path=str(out / f'mode-leger-{name}.png'))
            if not page.evaluate('document.documentElement.classList.contains("has-glass-cards")'):
                problems.append('verre 3D des fiches non démarré')
        problems += undocumented(console) + [f'externe : {u}' for u in external]
        report[name] = problems
        print(f'mode léger {name:16} ' + ('OK' if not problems else 'ÉCARTS : ' + ' | '.join(problems)))
        ctx.close()
    browser.close()
    return report


def main() -> int:
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser()
    ap.add_argument('url')
    ap.add_argument('--out', default='qa/captures/phase-10/modes')
    ap.add_argument('--only', choices=['sans-webgl', 'mouvement-reduit', 'mode-leger'])
    a = ap.parse_args()
    base = a.url if a.url.endswith('/') else a.url + '/'
    host = urlparse(base).netloc
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    report = {}
    with sync_playwright() as p:
        for key, fn in (('sans-webgl', without_webgl), ('mouvement-reduit', reduced_motion), ('mode-leger', light_mode)):
            if a.only in (None, key):
                report[key] = fn(p, base, out, host)
    (out / f'rapport{"-" + a.only if a.only else ""}.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    failed = any(v for part in report.values() for v in part.values()
                 if (v.get('problemes') if isinstance(v, dict) else v))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
