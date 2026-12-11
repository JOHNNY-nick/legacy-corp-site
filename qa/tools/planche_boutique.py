"""Captures avant / après de la Boutique et du parcours d'achat (2026-12-02, outil de dev uniquement).

    python qa/tools/planche_boutique.py http://127.0.0.1:5194/ qa/captures/10f/finition avant

Desktop (1440 × 900) et mobile (390 × 844) : Boutique (haut, carte de Clean Slate), panier (une ligne
de 3 postes, posée dans localStorage), paiement simulé et page de succès (réponses de /api/order
remplacées : aucune commande n'est créée, la limite de l'API n'est pas touchée), CGV.
"""
from __future__ import annotations

import json
import pathlib
import sys

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from captures import LAUNCH_ARGS  # noqa: E402

CART = [{'product': 'cleanslate-pro', 'edition': 'standard', 'seats': 3, 'quantity': 1}]
PENDING = {'status': 'pending', 'amount': 2500, 'currency': 'eur', 'mode': 'demonstration'}
PAID = {'status': 'paid', 'mode': 'demonstration', 'email': 'client@exemple.invalid', 'email_sent': False,
        'amount': 2500, 'currency': 'eur',
        'licences': [{'licence': 'LCL1.test-2026-12.eyJ2IjoxLCJ0eXAiOiJsaWNlbmNlIiwicHJkIjoiY2xlYW5zbGF0ZS1wcm8iLCJlZG4iOiJzdGFuZGFyZCIsInN0cyI6MywiZXhwIjpudWxsfQ.Qx2f9kLm0pR7sT4vW1yZ3aB5cD8eF6gH2iJ4kL7mN9oP1qR3sT5uV8wX0yZ2aB4cD6eF8gH',
                      'licence_id': 'lic_DEMO', 'product': 'cleanslate-pro', 'product_name': 'Clean Slate Pro',
                      'edition': 'standard', 'seats': 3, 'expires_at': None}]}


def settle(page):
    page.wait_for_function('!document.body.classList.contains("is-loading")', timeout=20000)
    page.wait_for_timeout(1200)


def main(base: str, out: pathlib.Path, tag: str) -> int:
    out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(args=LAUNCH_ARGS['chromium'])
        for name, (w, h) in {'desktop': (1440, 900), 'mobile': (390, 844)}.items():
            ctx = browser.new_context(viewport={'width': w, 'height': h}, is_mobile=name == 'mobile', has_touch=name == 'mobile')
            page = ctx.new_page()
            page.route('**/api/order', lambda r: r.fulfill(status=200, body=json.dumps(PAID), content_type='application/json')
                       if 'succes' in (r.request.headers.get('referer') or '') or 'succes' in page.url
                       else r.fulfill(status=202, body=json.dumps(PENDING), content_type='application/json'))
            page.goto(base + 'boutique/')
            settle(page)
            page.mouse.move(2, h - 2)
            page.screenshot(path=str(out / f'{tag}-{name}-boutique-haut.png'))
            page.locator('.ed-offer-card').nth(1).scroll_into_view_if_needed()
            page.evaluate('window.scrollBy(0, -80)')
            page.wait_for_timeout(900)
            page.screenshot(path=str(out / f'{tag}-{name}-boutique-clean-slate.png'))
            page.evaluate(f"localStorage.setItem('lc-panier', {json.dumps(json.dumps(CART))})")
            page.goto(base + 'boutique/panier/')
            settle(page)
            page.locator('.shop-cart').scroll_into_view_if_needed()
            page.evaluate('window.scrollBy(0, -140)')
            page.wait_for_timeout(500)
            page.screenshot(path=str(out / f'{tag}-{name}-panier.png'))
            page.goto(base + 'boutique/paiement-demo/?session=sim_DEMO&commande=ord_DEMO&secret=s')
            settle(page)
            page.locator('.shop-pay-demo').scroll_into_view_if_needed()
            page.evaluate('window.scrollBy(0, -160)')
            page.wait_for_timeout(500)
            page.screenshot(path=str(out / f'{tag}-{name}-paiement.png'))
            page.goto(base + 'boutique/succes/?commande=ord_DEMO&secret=s')
            settle(page)
            page.wait_for_selector('.shop-licence', timeout=10000)
            page.locator('.shop-success').scroll_into_view_if_needed()
            page.evaluate('window.scrollBy(0, -140)')
            page.wait_for_timeout(500)
            page.screenshot(path=str(out / f'{tag}-{name}-succes.png'))
            page.goto(base + 'conditions/')
            settle(page)
            page.screenshot(path=str(out / f'{tag}-{name}-conditions-demo.png'))
            ctx.close()
        browser.close()
    print('captures :', out)
    return 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(main(sys.argv[1].rstrip('/') + '/', pathlib.Path(sys.argv[2]), sys.argv[3]))
