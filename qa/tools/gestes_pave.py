"""Gestes de pavé tactile réalistes (Windows, Chrome) injectés par CDP, horodatés (2026-11-21).

    python qa/tools/gestes_pave.py http://127.0.0.1:5180/qui-sommes-nous/ http://127.0.0.1:5180/

Chaque geste : contact (un événement / 8 ms) puis inertie (un / 16 ms, décroissante). Affiche la
position après chaque geste : attendu, un écran (ou chapitre) de plus par geste, sans saut.
Lancé avec le GPU de la machine (ANGLE D3D11) : sans lui, SwiftShader ralentit tant la page que
le test ne veut plus rien dire. Dépendance de développement uniquement.
"""
import sys, time, random
sys.stdout.reconfigure(encoding="utf-8")
from playwright.sync_api import sync_playwright
random.seed(4)

def gesture(peak, contact_ms, fling_ms, gap_ms=0, jitter=0.4, fling_jitter=0.0):
    """liste (t_ms, delta) : contact (toutes les 8 ms), pause éventuelle, puis inertie (16 ms)."""
    ev, t = [], 0.0
    n = max(1, int(contact_ms / 8))
    for i in range(n):
        ramp = min(1, (i + 1) / 3)
        ev.append((t, peak * ramp * random.uniform(1 - jitter, 1.0))); t += 8
    t += gap_ms
    d = peak
    while t - contact_ms - gap_ms < fling_ms and d >= 0.5:
        ev.append((t, d * random.uniform(1 - fling_jitter, 1 + fling_jitter))); d *= 0.93; t += 16
    return ev, t

SCEN = {
 'coups normaux, 1,2 s d\'écart':   [(1, 25, 120, 900, 1200)] * 3,
 'coups rapides, 0,6 s d\'écart':   [(1, 25, 100, 2000, 600)] * 3,   # le suivant coupe l'inertie
 'geste lent (1-3 px)':            [(1, 3, 400, 0, 900)] * 3,
 'petit coup bref':                [(1, 8, 50, 250, 900)] * 3,
 'pause doigts/élan 250 ms':       [(1, 25, 120, 900, 1600, 250)] * 3,
 'contact saccadé 500 ms':          [(1, 20, 500, 900, 1800, 0, 0.9)] * 3,
 'élan long et irrégulier':         [(1, 30, 120, 1800, 2400, 0, 0.4, 0.5)] * 3,
 'descente x3 puis montée x3':     [(1, 25, 120, 900, 1200)] * 3 + [(-1, 25, 120, 900, 1200)] * 3,
}

def run(url):
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--use-angle=d3d11', '--ignore-gpu-blocklist'])
        pg = b.new_page(viewport={'width': 1536, 'height': 864})
        pg.goto(url); pg.wait_for_timeout(3500)
        cdp = pg.context.new_cdp_session(pg)
        pg.mouse.move(760, 430)
        for name, sc in SCEN.items():
            pg.evaluate('scrollTo(0,0)'); pg.wait_for_timeout(1200)
            ys = []
            for dirn, peak, cms, fms, pause, *opt in sc:
                ev, dur = gesture(peak, cms, fms, *opt)
                start = time.time()
                for t, d in ev:
                    if t >= pause - 8:                      # inertie coupée par le geste suivant
                        break
                    now = time.time()
                    wait = start + t / 1000 - now
                    if wait > 0: time.sleep(wait)
                    cdp.send('Input.dispatchMouseEvent', {'type': 'mouseWheel', 'x': 760, 'y': 430,
                             'deltaX': 0, 'deltaY': dirn * d, 'timestamp': start + t / 1000})
                rest = start + max(pause, cms) / 1000 - time.time()
                if rest > 0: time.sleep(rest)
                pg.wait_for_timeout(1) 
                ys.append(None)
                ys[-1] = pg.evaluate('Math.round(scrollY)')
            pg.wait_for_timeout(1200)
            ys.append(pg.evaluate('Math.round(scrollY)'))
            print(f'  {name:32s} {ys}')
        b.close()

for url in sys.argv[1:]:
    print(url); run(url)
