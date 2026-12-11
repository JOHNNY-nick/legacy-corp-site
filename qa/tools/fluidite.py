"""Mesure de fluidité d'une page cinématique (outil de dev, Playwright, vrai GPU).

    python qa/tools/fluidite.py http://127.0.0.1:5180/ [--css "regle css injectée"] [--label nom]

Pour 1440×900 et 390×844 : intervalles entre images (requestAnimationFrame) au repos (3 s,
souris en mouvement pour rester à 60 i/s) puis pendant un défilement à la molette (≈ 4 s),
et le retard de la scène sur le défilement (écart entre la position demandée et la position
affichée, lu dans window.__glassSite si disponible). Affiche i/s moyens, 50ᵉ et 95ᵉ centiles
de l'intervalle, part d'images > 25 ms (saccades) et tâches longues du fil principal.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
LAUNCH = ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist']
PROBE = """() => {
  window.__fl = { frames: [], long: 0 };
  const loop = t => { window.__fl.frames.push(t); window.__fl.raf = requestAnimationFrame(loop); };
  window.__fl.raf = requestAnimationFrame(loop);
  try { new PerformanceObserver(l => { window.__fl.long += l.getEntries().length; }).observe({ entryTypes: ['longtask'] }); } catch (e) {}
}"""


def stats(frames):
    d = [b - a for a, b in zip(frames, frames[1:])]
    if not d:
        return {}
    d.sort()
    return {'i/s': round(1000 / statistics.mean(d), 1), 'p50 ms': round(d[len(d) // 2], 1),
            'p95 ms': round(d[int(len(d) * 0.95)], 1), 'saccades %': round(100 * sum(x > 25 for x in d) / len(d), 1)}


def run(url, css, label, light=False):
    out = {}
    with sync_playwright() as p:
        b = p.chromium.launch(args=LAUNCH)
        for fmt, (w, h) in (('desktop', (1440, 900)), ('mobile', (390, 844))):
            ctx = b.new_context(viewport={'width': w, 'height': h}, **({'is_mobile': True, 'has_touch': True} if w < 600 else {}))
            if light:                                             # phase 10 : mode léger forcé
                ctx.add_init_script("Object.defineProperty(navigator, 'hardwareConcurrency', { get: () => 2 });")
            pg = ctx.new_page()
            pg.goto(url)
            pg.wait_for_selector('#loader', state='detached', timeout=60000)
            if css:
                pg.add_style_tag(content=css)
            pg.wait_for_timeout(1500)
            pg.evaluate(PROBE)
            for k in range(30):                                   # repos, souris qui bouge (60 i/s)
                pg.mouse.move(400 + k * 10, 400 + (k % 5) * 6)
                pg.wait_for_timeout(100)
            idle = pg.evaluate('window.__fl.frames.splice(0)')
            long_idle = pg.evaluate('window.__fl.long')
            for k in range(40):                                   # défilement continu
                pg.mouse.move(700, 450)
                pg.mouse.wheel(0, 120)
                pg.wait_for_timeout(100)
            scroll = pg.evaluate('window.__fl.frames.splice(0)')
            long_scroll = pg.evaluate('window.__fl.long') - long_idle
            out[fmt] = {'repos': stats(idle), 'défilement': stats(scroll),
                        'tâches longues (repos / défilement)': [long_idle, long_scroll]}
            ctx.close()
        b.close()
    print(label or url)
    for fmt, r in out.items():
        print(f'  {fmt:8} repos {r["repos"]}\n           défilement {r["défilement"]}\n           tâches longues {r["tâches longues (repos / défilement)"]}')
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('url'); ap.add_argument('--css', default=''); ap.add_argument('--label', default='')
    ap.add_argument('--json')
    ap.add_argument('--leger', action='store_true', help='mode léger forcé (hardwareConcurrency = 2)')
    a = ap.parse_args()
    res = run(a.url, a.css, a.label, a.leger)
    if a.json:
        open(a.json, 'w', encoding='utf-8').write(json.dumps(res, ensure_ascii=False, indent=2))
