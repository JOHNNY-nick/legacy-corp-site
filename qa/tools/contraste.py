"""Contraste réel du texte sur le fond 3D (outil de dev uniquement).

    python qa/tools/contraste.py http://127.0.0.1:5180/ [--out qa/captures/phase-05] [--prefix accueil] [--tablet]

Pour 0 %, 34 %, 62 %, 94 % et le contact, en desktop et en mobile : rend la page, relève
les rectangles de chaque bloc de texte visible et sa couleur, puis rend la même vue avec le
texte transparent (le fond seul) et mesure la luminance du fond sous chaque bloc. Le
contraste est calculé sur le pixel le plus clair (pire cas) et sur le 95ᵉ centile, contre
la couleur du texte (WCAG 2.x). Seuil : 4,5:1 (3:1 au-delà de 24 px ou 18,66 px gras).
Code de sortie 1 si un bloc est sous le seuil au 95ᵉ centile.
"""
from __future__ import annotations

import argparse
import io
import json
import pathlib
import sys

from PIL import Image
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from wcag import lum, parse_color, ratio_lum as ratio, required  # noqa: E402  (formule unique, phase 10)

FORMATS = {'desktop': (1440, 900), 'mobile': (390, 844)}
TABLET = {'tablette': (1024, 768)}
STOPS = [('000', 0.0), ('034', 0.34), ('062', 0.62), ('094', 0.94), ('contact', None)]
LAUNCH = ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist']

# Blocs de texte visibles : éléments ayant un nœud texte non vide, visibles, dans la vue.
COLLECT = r"""() => {
  const out = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const seen = new Set();
  for (let n = walker.nextNode(); n; n = walker.nextNode()) {
    if (!n.textContent.trim()) continue;
    const el = n.parentElement;
    if (!el || seen.has(el) || el.closest('#loader, .cursor, script, style, [aria-hidden="true"]')) continue;
    if (!el.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue;
    let o = 1;
    for (let a = el; a; a = a.parentElement) o *= parseFloat(getComputedStyle(a).opacity);
    if (o < 0.6) continue;
    const r = document.createRange(); r.selectNodeContents(n);
    const rects = [...r.getClientRects()].filter(b => b.width > 2 && b.height > 2
      && b.bottom > 0 && b.right > 0 && b.top < innerHeight && b.left < innerWidth);
    if (!rects.length) continue;
    seen.add(el);
    const cs = getComputedStyle(el);
    out.push({ text: el.textContent.trim().replace(/\s+/g, ' ').slice(0, 48), color: cs.color,
               size: parseFloat(cs.fontSize), weight: parseInt(cs.fontWeight, 10),
               rects: rects.map(b => [b.left, b.top, b.right, b.bottom]) });
  }
  return out;
}"""
HIDE = ('*:not(.provisional):not(.provisional *) { color: transparent !important; '
        '-webkit-text-fill-color: transparent !important; caret-color: transparent !important; '
        'text-shadow: none !important; text-decoration-color: transparent !important; } ::placeholder { color: transparent !important; }'
        '.provisional { color: transparent !important; }')


def go(page, value):
    if value is None:
        page.evaluate('window.__glassSite.snapContact(1)')
        page.wait_for_timeout(3200)
    else:
        page.evaluate(f'window.__glassSite.snap({value})')
        page.wait_for_timeout(1800)


def measure(url: str, out: pathlib.Path | None, prefix: str, formats: dict) -> tuple[list, bool]:
    rows, failed = [], False
    with sync_playwright() as p:
        browser = p.chromium.launch(args=LAUNCH)
        for label, (w, h) in formats.items():
            mobile = w < 600
            ctx = browser.new_context(viewport={'width': w, 'height': h}, has_touch=mobile, is_mobile=mobile)
            page = ctx.new_page()
            page.goto(url)
            page.wait_for_function('window.__glassSite && window.__glassSite.pieces.length > 0', timeout=60000)
            page.wait_for_selector('#loader', state='detached', timeout=20000)
            # positions intermédiaires (50 %, 44-56 %) : l'aimantage des chapitres est coupé pour la QA
            page.add_style_tag(content='html { scroll-snap-type: none !important; }')
            for stop, value in STOPS:
                go(page, value)
                blocks = page.evaluate(COLLECT)
                style = page.add_style_tag(content=HIDE)
                page.wait_for_timeout(250)
                shot = Image.open(io.BytesIO(page.screenshot())).convert('RGB')
                style.evaluate('s => s.remove()')
                if out:
                    shot.save(out / f'{prefix}fond-{label}-{stop}.png')
                sx, sy = shot.width / w, shot.height / h
                for blk in blocks:
                    rgb, alpha = parse_color(blk['color'])
                    if alpha < 0.05:
                        continue
                    lums = []
                    for x0, y0, x1, y1 in blk['rects']:
                        box = (max(0, int(x0 * sx)), max(0, int(y0 * sy)),
                               min(shot.width, int(x1 * sx)), min(shot.height, int(y1 * sy)))
                        if box[2] <= box[0] or box[3] <= box[1]:
                            continue
                        lums += [lum(px) for px in shot.crop(box).getdata()]
                    if not lums:
                        continue
                    lums.sort()
                    bg_max, bg_p95 = lums[-1], lums[int(len(lums) * 0.95) - 1 if len(lums) > 1 else 0]
                    lt = lum(rgb)
                    need = required(blk['size'], blk['weight'])
                    r95, rmax = ratio(lt, bg_p95), ratio(lt, bg_max)
                    ok = r95 >= need
                    failed |= not ok
                    rows.append({'format': label, 'point': stop, 'texte': blk['text'], 'couleur': blk['color'],
                                 'taille': blk['size'], 'seuil': need, 'contraste_p95': round(r95, 2),
                                 'contraste_pire': round(rmax, 2), 'ok': ok})
            ctx.close()
        browser.close()
    return rows, failed


def main() -> int:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')   # Windows : cp1252 par défaut
    ap = argparse.ArgumentParser()
    ap.add_argument('url')
    ap.add_argument('--out')
    ap.add_argument('--prefix', default='')
    ap.add_argument('--tablet', action='store_true', help='ajoute 1024×768 (phases 10 et 11)')
    a = ap.parse_args()
    out = pathlib.Path(a.out) if a.out else None
    if out:
        out.mkdir(parents=True, exist_ok=True)
    prefix = f'{a.prefix}-' if a.prefix else ''
    formats = dict(FORMATS, **(TABLET if a.tablet else {}))
    rows, failed = measure(a.url, out, prefix, formats)
    for fmt in formats:
        for stop, _ in STOPS:
            sel = [r for r in rows if r['format'] == fmt and r['point'] == stop]
            if not sel:
                continue
            worst = min(sel, key=lambda r: r['contraste_p95'] / r['seuil'])
            ko = [r for r in sel if not r['ok']]
            print(f"{fmt:8} {stop:8} blocs {len(sel):3}  pire p95 {worst['contraste_p95']:5.2f}:1 "
                  f"(pixel max {worst['contraste_pire']:5.2f}:1, seuil {worst['seuil']}) « {worst['texte']} »"
                  + (f"  SOUS LE SEUIL : {len(ko)}" if ko else ''))
    if out:
        (out / f'{prefix}contraste.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
