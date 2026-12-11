"""Contrôle des galeries de captures (mini-phase « 10 galerie », outil de dev uniquement).

    python qa/tools/galerie_qa.py http://127.0.0.1:5180/ --out qa/captures/phase-10galerie

Pages Kratos, Clean Slate, Lyrics & Vocab, en 1440 × 900 et 390 × 844 (vrai GPU) : contact ouvert,
galerie amenée à l'écran ; captures de la vue et de la galerie. Vérifie : images différées non
chargées avant la galerie, toutes chargées une fois la bande parcourue ; nombre d'images et
d'étiquettes « Provisoire » ; texte alternatif présent ; la bande défile à la flèche droite une
fois focalisée ; contraste des légendes et de la mention (95e centile du fond, wcag.py) ; console
sans erreur ni avertissement non documenté ; aucune requête vers un autre hôte.
"""
from __future__ import annotations

import argparse
import io
import json
import pathlib
import sys
from urllib.parse import urlparse

from PIL import Image
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from captures import LAUNCH_ARGS, undocumented  # noqa: E402
from wcag import lum, parse_color, ratio_lum, required  # noqa: E402

PAGES = {'kratos': ('kratos/', 7, 7), 'clean-slate': ('clean-slate/', 4, 0), 'lyrics-vocab': ('lyrics-vocab/', 6, 0)}   # 2026-12-02 : + choix des artistes ; outil de l'ancienne galerie du contact (captures au chapitre 4 depuis le 2026-12-01)
FORMATS = {'desktop': (1440, 900), 'mobile': (390, 844)}
TEXTS = '.gallery-title, .gallery-item figcaption'
HIDE = ('.gallery-title, .gallery-item figcaption, .gallery-item figcaption * { color: transparent !important; '
        'border-color: transparent !important; background: transparent !important; }')


def contrast(page) -> tuple[float, str]:
    blocks = page.evaluate(f'''() => [...document.querySelectorAll('{TEXTS}, .gallery-notice')].map(el => {{
        const r = el.getBoundingClientRect(), cs = getComputedStyle(el);
        return {{ text: el.textContent.trim().slice(0, 40), color: cs.color, size: parseFloat(cs.fontSize),
                 weight: parseInt(cs.fontWeight), box: [r.left, r.top, r.right, r.bottom] }};
    }}).filter(b => b.box[2] > 0 && b.box[0] < innerWidth && b.box[3] > 0 && b.box[1] < innerHeight)''')
    style = page.add_style_tag(content=HIDE)
    page.wait_for_timeout(250)
    shot = Image.open(io.BytesIO(page.screenshot())).convert('RGB')
    style.evaluate('s => s.remove()')
    sx = shot.width / page.viewport_size['width']
    worst, label = 99.0, ''
    for b in blocks:
        x0, y0, x1, y1 = (max(0, int(v * sx)) for v in b['box'])
        x1, y1 = min(shot.width, x1), min(shot.height, y1)
        if x1 - x0 < 2 or y1 - y0 < 2:
            continue
        px = sorted(lum(p) for p in shot.crop((x0, y0, x1, y1)).get_flattened_data())
        rgb, alpha = parse_color(b['color'])
        bg = px[int(len(px) * 0.95) - 1]
        value = ratio_lum(lum(rgb), bg) if alpha > 0.99 else ratio_lum(lum([c * alpha for c in rgb]), bg)
        if value / required(b['size'], b['weight']) < worst / 4.5:
            worst, label = value, b['text']
    return worst, label


def main() -> int:
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser()
    ap.add_argument('url')
    ap.add_argument('--out', default='qa/captures/phase-10galerie')
    a = ap.parse_args()
    base = a.url if a.url.endswith('/') else a.url + '/'
    host = urlparse(base).netloc
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    report, failed = {}, False
    with sync_playwright() as p:
        browser = p.chromium.launch(args=LAUNCH_ARGS['chromium'])
        for name, (path, count, badges) in PAGES.items():
            for fmt, (w, h) in FORMATS.items():
                mobile = w < 600
                ctx = browser.new_context(viewport={'width': w, 'height': h}, has_touch=mobile, is_mobile=mobile)
                page = ctx.new_page()
                console, external, loaded = [], [], set()
                page.on('console', lambda m: m.type in ('error', 'warning') and console.append(f'{m.type}: {m.text}'))
                page.on('pageerror', lambda e: console.append(f'pageerror: {e}'))
                page.on('request', lambda r: urlparse(r.url).netloc not in (host, '') and urlparse(r.url).scheme in ('http', 'https')
                        and external.append(r.url))
                page.on('requestfinished', lambda r: '/assets/galerie/' in r.url and loaded.add(r.url.split('?')[0]))
                page.goto(base + path)
                page.wait_for_function('window.__glassSite && window.__glassSite.pieces.length > 0', timeout=60000)
                page.wait_for_selector('#loader', state='detached', timeout=20000)
                early = len(loaded)                                     # avant la galerie : rien de chargé
                page.evaluate('window.__glassSite.snapContact(1)')
                page.wait_for_timeout(2500)
                page.evaluate('document.querySelector(".gallery").scrollIntoView({block: "start"})')
                page.wait_for_timeout(1500)
                page.screenshot(path=str(out / f'{name}-{fmt}-galerie.png'))
                worst, label = contrast(page)
                page.locator('.gallery').screenshot(path=str(out / f'{name}-{fmt}-galerie-seule.png'))
                facts = page.evaluate('''() => ({
                    items: document.querySelectorAll('.gallery-item').length,
                    badges: document.querySelectorAll('.gallery .provisional').length,
                    notices: document.querySelectorAll('.gallery-notice').length,
                    alts: [...document.querySelectorAll('.gallery img')].every(i => i.alt.trim().length > 20),
                    overflow: document.documentElement.scrollWidth > innerWidth + 1 })''')
                page.focus('.gallery-track')
                before = page.evaluate('document.querySelector(".gallery-track").scrollLeft')
                for _ in range(6):
                    page.keyboard.press('ArrowRight')
                page.wait_for_timeout(500)
                after = page.evaluate('document.querySelector(".gallery-track").scrollLeft')
                page.evaluate('(() => { const t = document.querySelector(".gallery-track"); t.scrollLeft = t.scrollWidth; })()')
                page.wait_for_timeout(1500)
                images = page.evaluate('[...document.querySelectorAll(".gallery img")].every(i => i.complete && i.naturalWidth > 0)')
                problems = []
                if early:
                    problems.append(f'{early} image(s) de galerie chargée(s) avant la galerie')
                if facts['items'] != count:
                    problems.append(f'{facts["items"]} images au lieu de {count}')
                if facts['badges'] != badges:
                    problems.append(f'{facts["badges"]} étiquettes Provisoire au lieu de {badges}')
                if badges and facts['notices'] != count:
                    problems.append(f'{facts["notices"]} mentions de maquette au lieu de {count}')
                if not facts['alts']:
                    problems.append('texte alternatif manquant ou trop court')
                if facts['overflow']:
                    problems.append('débordement horizontal de la page')
                if after <= before:
                    problems.append('la bande ne défile pas à la flèche droite')
                if not images:
                    problems.append('image non chargée après parcours de la bande')
                if worst < 4.5:
                    problems.append(f'contraste {worst:.2f}:1 « {label} »')
                problems += undocumented(console) + [f'externe : {u}' for u in external]
                failed |= bool(problems)
                report[f'{name}-{fmt}'] = {'faits': facts, 'contraste_pire': round(worst, 2), 'images_chargees': len(loaded),
                                           'problemes': problems}
                print(f'{name:13} {fmt:8} images {facts["items"]}, Provisoire {facts["badges"]}, contraste pire {worst:.2f}:1, '
                      + ('OK' if not problems else 'ÉCARTS : ' + ' | '.join(problems)))
                ctx.close()
        browser.close()
    (out / 'rapport-galerie.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
