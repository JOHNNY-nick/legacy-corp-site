"""Recette finale (phase 11, outil de dev uniquement) : toutes les pages, trois moteurs, rapport HTML.

    python qa/tools/recette.py http://127.0.0.1:5180/ --out qa/captures/11 [--browsers chromium,firefox,webkit]

Pour chaque page (6 pages 3D + 12 pages éditoriales) et chaque navigateur (Chromium, Firefox,
WebKit via Playwright ; WebKit n'est qu'une approximation de Safari) :
- formats : desktop 1440 × 900, tablette 1024 × 768, mobile 390 × 844 ;
- captures aux étapes du défilement : pages 3D à 0, 34, 62, 94 % (crochets window.__glassSite) puis
  au contact ; pages éditoriales à 0, 34, 62, 94 % de la hauteur puis en bas de page ;
- relevés : console (erreurs et avertissements ; les avertissements documentés du journal sont
  acceptés), erreurs de page, réponses HTTP en erreur, requêtes vers un autre hôte, cookies,
  stockage ; pages 3D : objet prêt (pièces de verre), titres des chapitres sur 2 lignes au plus.
Écrit qa/captures/11/recette.json et qa/rapport.html (captures Chromium desktop et mobile de
chaque page à chaque étape, tableau des relevés par navigateur et par format).
Code de sortie 1 au moindre écart.
"""
from __future__ import annotations

import argparse
import html
import json
import pathlib
import sys
import time
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from captures import LAUNCH_ARGS, undocumented  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
PAGES_3D = [('accueil', ''), ('kratos', 'kratos/'), ('clean-slate', 'clean-slate/'), ('lyrics-vocab', 'lyrics-vocab/'),
            ('cybersecurite', 'cybersecurite/'), ('sur-mesure', 'sur-mesure/')]
PAGES_ED = [('boutique', 'boutique/'), ('panier', 'boutique/panier/'), ('paiement-demo', 'boutique/paiement-demo/'),
            ('succes', 'boutique/succes/'), ('qui-sommes-nous', 'qui-sommes-nous/'), ('vision', 'vision/'), ('faq', 'faq/'),
            ('livraison', 'livraison/'), ('conditions-demo', 'conditions/'), ('mentions-legales', 'mentions-legales/'),
            ('confidentialite', 'confidentialite/'),
            ('telechargement-android', 'lyrics-vocab/telechargement-android/'), ('telechargement-windows', 'lyrics-vocab/telechargement-windows/'), ('clean-slate-telechargement', 'clean-slate/telechargement/')]
FORMATS = {'desktop': (1440, 900), 'tablette': (1024, 768), 'mobile': (390, 844)}
STOPS = [('000', 0.0), ('034', 0.34), ('062', 0.62), ('094', 0.94)]
TITLES = """() => [...document.querySelectorAll('.slide-title')].map(t => {
  const lh = parseFloat(getComputedStyle(t).lineHeight) || parseFloat(getComputedStyle(t).fontSize);
  return { text: t.textContent.trim().replace(/\\s+/g, ' '), lines: Math.round(t.getBoundingClientRect().height / lh) };
})"""


def visit(browser, name, base, slug, path, is3d, fmt, w, h, out, host):
    mobile = w < 600
    opts = dict(viewport={'width': w, 'height': h}, has_touch=mobile)
    if mobile and name != 'firefox':
        opts['is_mobile'] = True
    ctx = browser.new_context(**opts)
    page = ctx.new_page()
    rec = {'console': [], 'pageerror': [], 'http': [], 'external': [], 'shots': [], 'notes': []}
    page.on('console', lambda m: rec['console'].append(f'{m.type}: {m.text}') if m.type in ('error', 'warning') else None)
    page.on('pageerror', lambda e: rec['pageerror'].append((e.stack or str(e))[:600]))
    page.on('response', lambda r: rec['http'].append(f'{r.status} {r.url}')
            if r.status >= 400 and urlparse(r.url).netloc == host else None)
    page.on('request', lambda r: rec['external'].append(r.url)
            if urlparse(r.url).scheme in ('http', 'https') and urlparse(r.url).netloc != host else None)
    started = time.time()
    try:
        page.goto(base + path, wait_until='load', timeout=60000)
        if is3d:
            try:
                page.wait_for_function('window.__glassSite && window.__glassSite.pieces.length > 0', timeout=60000)
                page.wait_for_selector('#loader', state='detached', timeout=30000)
                rec['ready'] = True
            except Exception:
                rec['ready'] = False
                rec['notes'].append('objet 3D non prêt en 60 s (ou page sans 3D)')
            no3d = page.evaluate('document.documentElement.classList.contains("no-webgl")')
            if no3d:
                rec['notes'].append('bascule sans WebGL')
            page.add_style_tag(content='html { scroll-snap-type: none !important; }')
            page.mouse.move(2, h - 2)
            for stop, value in STOPS:
                if rec.get('ready'):
                    page.evaluate(f'window.__glassSite.snap({value})')
                page.wait_for_timeout(2200)
                shot = f'{slug}-{name}-{fmt}-{stop}.png'
                page.screenshot(path=str(out / shot))
                rec['shots'].append(shot)
            rec['titles'] = page.evaluate(TITLES)
            if rec.get('ready'):
                page.evaluate('window.__glassSite.snapContact(1)')
            else:
                page.evaluate('document.getElementById("contact") && document.getElementById("contact").scrollIntoView()')
            page.wait_for_timeout(1800)
        else:
            page.wait_for_function('!document.body.classList.contains("is-loading")', timeout=20000)
            page.wait_for_timeout(1200)
            page.mouse.move(2, h - 2)
            for stop, value in STOPS:
                page.evaluate(f'window.scrollTo(0, (document.documentElement.scrollHeight - innerHeight) * {value})')
                page.wait_for_timeout(900)
                shot = f'{slug}-{name}-{fmt}-{stop}.png'
                page.screenshot(path=str(out / shot))
                rec['shots'].append(shot)
            page.evaluate('window.scrollTo(0, document.documentElement.scrollHeight)')
            page.wait_for_timeout(900)
        shot = f'{slug}-{name}-{fmt}-contact.png'
        page.screenshot(path=str(out / shot))
        rec['shots'].append(shot)
        rec['cookies'] = len(ctx.cookies())
        rec['storage'] = page.evaluate('localStorage.length + sessionStorage.length')
    except Exception as error:                       # noqa: BLE001  (relevé, pas d'arrêt de la recette)
        rec['notes'].append(f'échec du chargement : {str(error)[:160]}')
    rec['seconds'] = round(time.time() - started, 1)
    ctx.close()
    console = undocumented(rec['console'])
    long_titles = [t for t in rec.get('titles', []) if t['lines'] > 2]
    rec['ok'] = (not console and not rec['pageerror'] and not rec['http'] and not rec['external']
                 and not rec.get('cookies') and not long_titles
                 and not any(n.startswith('échec') for n in rec['notes'])
                 and (not is3d or rec.get('ready') is not False or name != 'chromium'))
    rec['undocumented'] = console
    rec['long_titles'] = long_titles
    return rec


def report(results, out, html_path):
    rel = lambda shot: (out / shot).relative_to(html_path.parent).as_posix()
    rows = []
    for slug, path, is3d in [(s, p, True) for s, p in PAGES_3D] + [(s, p, False) for s, p in PAGES_ED]:
        cells = []
        for key, rec in sorted(results.items()):
            b, f, s = key.split('|')
            if s != slug:
                continue
            state = 'OK' if rec['ok'] else 'ÉCART'
            detail = '; '.join(filter(None, [
                ', '.join(rec['undocumented'][:2]), ', '.join(rec['pageerror'][:1]), ', '.join(rec['http'][:2]),
                ', '.join(rec['external'][:2]), ', '.join(rec['notes']),
                ', '.join(f'titre sur {t["lines"]} lignes : {t["text"]}' for t in rec['long_titles'])]))
            cells.append(f'<tr><td>{b}</td><td>{f}</td><td class="{state.lower()}">{state}</td>'
                         f'<td>{html.escape(detail) or "—"}</td><td>{rec["seconds"]} s</td></tr>')
        shots = []
        for fmt in ('desktop', 'mobile'):
            key = f'chromium|{fmt}|{slug}'
            if key in results:
                imgs = ''.join(f'<figure><a href="{rel(s)}"><img loading="lazy" src="{rel(s)}" alt="{slug} {fmt} {s.rsplit("-", 1)[1][:-4]}"></a>'
                               f'<figcaption>{s.rsplit("-", 1)[1][:-4]}</figcaption></figure>' for s in results[key]['shots'])
                shots.append(f'<h3>Chromium, {fmt}</h3><div class="strip {fmt}">{imgs}</div>')
        rows.append(f'<section id="{slug}"><h2>{slug} <small>/{path}</small></h2>'
                    f'<table><tr><th>Navigateur</th><th>Format</th><th>État</th><th>Relevés</th><th>Durée</th></tr>{"".join(cells)}</table>'
                    f'{"".join(shots)}</section>')
    synthese_file = out / 'synthese.html'      # tableau des critères et écarts, écrit à la main
    synthese = synthese_file.read_text(encoding='utf-8') if synthese_file.exists() else ''
    nav = ' · '.join(f'<a href="#{s}">{s}</a>' for s, _ in PAGES_3D + PAGES_ED)
    total = len(results)
    ok = sum(1 for r in results.values() if r['ok'])
    doc = f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow"><title>Recette finale — Legacy Corp</title>
<style>
body {{ margin: 0; padding: 32px; font: 15px/1.5 system-ui, sans-serif; background: #0b0d14; color: #e8ecf5; }}
a {{ color: #9fc2ff; }} h1 {{ margin: 0 0 8px; }} h2 {{ margin: 48px 0 12px; padding-top: 16px; border-top: 1px solid #2a3042; }}
h2 small {{ font-weight: 400; color: #8b94a6; }} h3 {{ margin: 18px 0 8px; font-size: 14px; color: #b9c2d6; }}
nav {{ position: sticky; top: 0; padding: 10px 0; background: #0b0d14; font-size: 13px; }}
table {{ border-collapse: collapse; width: 100%; font-size: 13px; }} th, td {{ padding: 6px 10px; border-bottom: 1px solid #22283a; text-align: left; vertical-align: top; }}
td.ok {{ color: #7ee6ad; font-weight: 600; }} td.écart {{ color: #ff9a9a; font-weight: 600; }}
.strip {{ display: grid; gap: 10px; grid-template-columns: repeat(5, minmax(0, 1fr)); }}
.strip.mobile {{ grid-template-columns: repeat(5, minmax(0, 160px)); }}
figure {{ margin: 0; }} figure img {{ width: 100%; height: auto; border: 1px solid #2a3042; border-radius: 6px; display: block; }}
figcaption {{ font-size: 12px; color: #8b94a6; text-align: center; }}
</style></head><body>
<h1>Recette finale — Legacy Corp</h1>
<p>{ok}/{total} combinaisons page × navigateur × format sans écart. Captures Chromium (desktop, mobile) à 0, 34, 62, 94 % du défilement et au contact ; relevés des trois navigateurs (Chromium, Firefox, WebKit) en desktop, tablette et mobile. WebKit n'est qu'une approximation de Safari : Safari réel (iPhone) reste à tester. Parcours d'achat : <a href="captures/10f/achat/">captures du parcours</a>.</p>
<nav><a href="#synthese">synthèse</a> · {nav}</nav>
{synthese}
{''.join(rows)}
</body></html>"""
    html_path.write_text(doc, encoding='utf-8')


def main() -> int:
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser()
    ap.add_argument('base')
    ap.add_argument('--out', default='qa/captures/11')
    ap.add_argument('--browsers', default='chromium,firefox,webkit')
    ap.add_argument('--pages', help='slugs séparés par des virgules (défaut : toutes)')
    ap.add_argument('--rapport-seul', action='store_true', help='régénère qa/rapport.html depuis recette.json')
    a = ap.parse_args()
    base = a.base.rstrip('/') + '/'
    out = pathlib.Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    host = urlparse(base).netloc
    results = {}
    data_file = out / 'recette.json'
    if data_file.exists():
        results = json.loads(data_file.read_text(encoding='utf-8'))
    if a.rapport_seul:
        report(results, out, ROOT / 'qa/rapport.html')
        print('rapport : qa/rapport.html')
        return 0
    with sync_playwright() as p:
        for name in a.browsers.split(','):
            browser = getattr(p, name).launch(args=LAUNCH_ARGS.get(name, []))
            for fmt, (w, h) in FORMATS.items():
                for slug, path in [x for x in PAGES_3D + PAGES_ED if not a.pages or x[0] in a.pages.split(',')]:
                    rec = visit(browser, name, base, slug, path, (slug, path) in PAGES_3D, fmt, w, h, out, host)
                    results[f'{name}|{fmt}|{slug}'] = rec
                    print(f'{name:<9} {fmt:<9} {slug:<16} {"OK" if rec["ok"] else "ÉCART"}  {rec["seconds"]} s'
                          + ('' if rec['ok'] else f'  → {rec["undocumented"][:2]} {rec["pageerror"][:1]} {rec["http"][:2]} '
                             f'{rec["external"][:2]} {rec["notes"]} {rec["long_titles"]}'), flush=True)
                    data_file.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding='utf-8')
            browser.close()
    report(results, out, ROOT / 'qa/rapport.html')
    bad = [k for k, r in results.items() if not r['ok']]
    print(f'\n{len(results) - len(bad)}/{len(results)} sans écart ; rapport : qa/rapport.html')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
