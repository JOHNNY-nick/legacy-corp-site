"""À-coups pendant un défilement complet (outil de dev, Playwright, vrai GPU).

    python qa/tools/acoups.py URL [--passes 2] [--largeur 1440 --hauteur 900]

Fait défiler la page de haut en bas à vitesse régulière (molette), plusieurs fois, et relève
chaque image de plus de 50 ms avec la position du défilement et la résolution du canvas à cet
instant ; signale aussi chaque changement de résolution (résolution adaptative). Un à-coup
présent au premier passage seulement trahit une compilation ou une construction paresseuse.
"""
from __future__ import annotations

import argparse
import sys

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
PROBE = """() => {
  const c = document.querySelector('canvas');
  window.__a = { spikes: [], ratios: [], n: 0, last: 0, w: c ? c.width : 0 };
  const loop = t => {
    const a = window.__a, max = document.documentElement.scrollHeight - innerHeight;
    if (a.last && t - a.last > 50) a.spikes.push([Math.round(t - a.last), +(scrollY / max).toFixed(3), c.width]);
    if (c && c.width !== a.w) { a.ratios.push([+(scrollY / max).toFixed(3), a.w, c.width]); a.w = c.width; }
    a.last = t; a.n++; requestAnimationFrame(loop);
  };
  requestAnimationFrame(loop);
}"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('url'); ap.add_argument('--passes', type=int, default=2)
    ap.add_argument('--largeur', type=int, default=1440); ap.add_argument('--hauteur', type=int, default=900)
    ap.add_argument('--remplace', action='append', default=[], help='ancien=>nouveau dans app.js servi (essai)')
    ap.add_argument('--resume', action='store_true', help='une ligne par passage')
    ap.add_argument('--css', default='', help='règles CSS injectées (essai)')
    a = ap.parse_args()
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'])
        ctx = b.new_context(viewport={'width': a.largeur, 'height': a.hauteur})
        if a.remplace:
            subs = [r.split('=>', 1) for r in a.remplace]
            def handle(route):
                resp = route.fetch(); body = resp.text()
                for old, new in subs:
                    assert old in body, old
                    body = body.replace(old, new)
                route.fulfill(response=resp, body=body)
            ctx.route('**/shared/js/app.js*', handle)
        pg = ctx.new_page()
        pg.goto(a.url); pg.wait_for_selector('#loader', state='detached', timeout=60000); pg.wait_for_timeout(1000)
        if a.css:
            pg.add_style_tag(content=a.css)
        pg.evaluate(PROBE)
        for k in range(a.passes):
            pg.evaluate('window.__a.spikes = []; window.__a.ratios = []; window.__a.n = 0')
            pg.evaluate('scrollTo(0, 0)'); pg.wait_for_timeout(1500)
            pg.evaluate('window.__a.spikes = []; window.__a.ratios = []; window.__a.n = 0; window.__a.last = 0')
            pg.mouse.move(700, 450)
            for _ in range(90):
                pg.mouse.wheel(0, 100); pg.wait_for_timeout(80)
            pg.wait_for_timeout(1500)
            r = pg.evaluate('window.__a')
            print(f'passage {k + 1} : {r["n"]} images, {len(r["spikes"])} à-coups > 50 ms')
            if a.resume:
                continue
            for s in r['spikes'][:25]:
                print(f'    {s[0]:4d} ms à {s[1]:.3f}  (canvas {s[2]} px)')
            for q in r['ratios']:
                print(f'    résolution : {q[1]} → {q[2]} px à {q[0]:.3f}')
        b.close()


if __name__ == '__main__':
    main()
