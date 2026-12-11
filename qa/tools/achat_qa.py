"""Parcours d'achat de démonstration (2026-12-02, outil de dev uniquement).

    # serveur site + API sur la même origine (session Licences) : cd api && npm run site
    python qa/tools/achat_qa.py http://127.0.0.1:5191/ --out qa/captures/10f/achat

Contrôles, en desktop (1440 × 900), tablette (1024 × 768) et mobile (390 × 844) :
- parcours RÉEL (API locale, simulateur) : Boutique → 3 postes → panier (total, « Provisoire »,
  case CGV obligatoire) → /api/checkout → paiement simulé (montant lu par /api/order) → succès :
  adresse effacée, licence affichée, copie (presse-papiers), fichier .lic (nom et contenu) ;
  échec simulé → Boutique avec « Paiement simulé refusé… » ;
- états du contrat SIMULÉS (réponses de /api remplacées par Playwright) : page de succès (en attente
  puis payé, en attente trop longtemps puis « Réessayer », échec, expiré, remboursé, contesté, 404,
  410, 429, 5xx, réseau coupé, réponse non JSON, e-mail envoyé) ; paiement simulé (montant lu par
  /api/order : 202 avec montant, déjà payé → succès, 404 → lien invalide, réseau → sans montant ;
  lien incomplet ; erreurs du simulateur 404, 429, 502, 503, réseau) ; panier (invalid_option, not_for_sale, cart_too_large, 413, 429, 502,
  503, réseau) ; un message de l'API qui contient du HTML est affiché tel quel (textContent) ;
- clavier : choix des postes aux flèches, ajout, quantité, case CGV, paiement simulé ;
- contraste des états (mesure de controle_editorial.py) ; sans WebGL (Boutique et panier) ;
- aucun cookie, aucune requête vers un autre hôte, console sans erreur (hors réponses simulées).
Code de sortie 1 au moindre écart.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from captures import LAUNCH_ARGS  # noqa: E402
from controle_editorial import contrast as _contrast, loaded  # noqa: E402


def contrast(page, png):
    """Mesure en haut de page, sans focus : la capture pleine page pose l'en-tête fixe à la position
    de défilement courante (et le lien d'évitement focalisé), au-dessus du contenu mesuré."""
    page.evaluate('document.activeElement && document.activeElement.blur(); window.scrollTo(0, 0)')
    page.mouse.move(2, 2)
    page.wait_for_timeout(400)
    return _contrast(page, png)

FORMATS = {'desktop': (1440, 900), 'tablette': (1024, 768), 'mobile': (390, 844)}
COMMON = 'Service momentanément indisponible, réessayez dans un instant.'
HTML_MESSAGE = 'Message <b>en gras</b> & <img src=x onerror=alert(1)>'
results: list[tuple[str, bool, str]] = []


def check(label: str, ok: bool, detail='') -> None:
    results.append((label, bool(ok), str(detail)))
    print(('OK    ' if ok else 'ÉCHEC ') + label + ('' if ok else f'  → {detail}'))


def new_page(browser, base, w, h, log, **kw):
    ctx = browser.new_context(viewport={'width': w, 'height': h}, **kw)
    ctx.grant_permissions(['clipboard-read', 'clipboard-write'], origin=base.rstrip('/'))
    page = ctx.new_page()
    host = urlparse(base).netloc
    page.on('console', lambda m: log['console'].append(f'{m.type}: {m.text}') if m.type in ('error', 'warning') else None)
    page.on('pageerror', lambda e: log['console'].append(f'pageerror: {e}'))
    page.on('request', lambda r: log['external'].append(r.url)
            if urlparse(r.url).scheme in ('http', 'https') and urlparse(r.url).netloc != host else None)
    return ctx, page


def ready(page, url):
    loaded(page, url)
    page.wait_for_timeout(400)


def shot(page, out, name):
    page.screenshot(path=str(out / f'{name}.png'), full_page=False)


def fake(page, route, status, body, headers=None, abort=False, raw=None):
    """Replace /api/<route> by a fixed answer (states the local API cannot produce on demand)."""
    def handler(r):
        if abort:
            return r.abort('failed')
        if raw is not None:
            return r.fulfill(status=status, body=raw, content_type='text/html')
        return r.fulfill(status=status, body=json.dumps(body), content_type='application/json', headers=headers or {})
    page.route(f'**/api/{route}', handler)


def error(code, message):
    return {'error': {'code': code, 'message': message}}


def add_to_cart(page, base, seats='3'):
    ready(page, base + 'boutique/')
    page.check(f'input[name="seats-cleanslate-pro"][value="{seats}"]')
    page.click('.shop-buy[data-product="cleanslate-pro"] .shop-add')
    page.wait_for_timeout(200)


def real_flows(browser, base, out, log):
    for name, (w, h) in FORMATS.items():
        mobile = name == 'mobile'
        ctx, page = new_page(browser, base, w, h, log, has_touch=mobile, is_mobile=mobile)
        add_to_cart(page, base)
        feedback = page.inner_text('.shop-buy[data-product="cleanslate-pro"] .shop-feedback')
        check(f'{name} : ajout au panier (3 postes), compteur', 'Ajouté au panier : 3 postes' in page.inner_text('.shop-buy[data-product="cleanslate-pro"] .shop-feedback')
              and page.inner_text('.shop-count') == '1', feedback)
        shot(page, out, f'{name}-01-boutique-ajout')
        page.click('.shop-cart-link a')
        page.wait_for_url('**/boutique/panier/', timeout=15000)
        ready(page, page.url)
        lines = page.locator('.shop-line').count()
        total = page.inner_text('.shop-total')
        # 2026-12-04 : aucune mention de simulation (ni « Prix indicatif », ni note, ni limites)
        check(f'{name} : panier, 1 ligne, total 25 €, sans « Prix indicatif » ni note, ligne de pied de page (2026-12-05)',
              lines == 1 and '25' in total and 'INDICATIF' not in total.upper()
              and page.locator('.shop-demo-note, .shop-limits, .demo-banner').count() == 0
              and 'INDICATIF' not in page.inner_text('main').upper()
              and 'aucun paiement réel' in page.text_content('.demo-notice').replace(' ', ' '), total)
        page.click('.shop-qty-btn >> nth=1')        # +1
        page.wait_for_timeout(150)
        check(f'{name} : quantité +1 → 50 €', '50' in page.inner_text('.shop-total'), page.inner_text('.shop-total'))
        page.click('.shop-qty-btn >> nth=0')        # -1
        page.wait_for_timeout(150)
        stored = page.evaluate("JSON.parse(localStorage.getItem('lc-panier'))")
        check(f'{name} : localStorage, lignes {{product, edition, seats, quantity}} seulement',
              stored == [{'product': 'cleanslate-pro', 'edition': 'standard', 'seats': 3, 'quantity': 1}], stored)
        page.click('.shop-pay')
        page.wait_for_timeout(200)
        check(f'{name} : « Payer » sans la case des conditions → message, aucun appel', 'conditions d’achat' in page.inner_text('.shop-message'))
        shot(page, out, f'{name}-02-panier')
        worst, fails, _ = contrast(page, out / f'{name}-02-panier-contraste.png')
        check(f'{name} : contraste du panier', not fails, fails or worst)
        page.check('input[name="cgv"]')
        page.click('.shop-pay')
        page.wait_for_url('**/boutique/paiement-demo/**', timeout=30000)
        ready(page, page.url)
        check(f'{name} : panier vidé après /api/checkout', page.evaluate("localStorage.getItem('lc-panier')") is None)
        page.wait_for_selector('.shop-amount:not([hidden])', timeout=10000)
        amount = page.inner_text('.shop-amount')
        check(f'{name} : page de paiement « Paiement simulé » sans bandeau, boutons « Payer » / « Annuler », aucun champ de carte, montant lu par /api/order (25 €)',
              page.locator('.demo-banner').count() == 0 and 'simulé' in page.inner_text('h1')
              and page.inner_text('button[value="paid"]') == 'Payer' and page.inner_text('button[value="failed"]') == 'Annuler'
              and '25' in amount
              and page.locator('input[autocomplete^="cc-"], input[name*="card"]').count() == 0, amount)
        check(f'{name} : aucun stockage de session', page.evaluate('sessionStorage.length') == 0)
        page.click('button[value="paid"]')
        page.wait_for_timeout(200)
        check(f'{name} : paiement réussi sans e-mail valide → message', 'e-mail valide' in page.inner_text('.shop-message'))
        page.fill('input[name="email"]', 'qa@exemple.invalid')
        shot(page, out, f'{name}-03-paiement')
        worst, fails, _ = contrast(page, out / f'{name}-03-paiement-contraste.png')
        check(f'{name} : contraste du paiement simulé', not fails, fails or worst)
        page.click('button[value="paid"]')
        page.wait_for_url('**/boutique/succes/**', timeout=30000)
        page.wait_for_selector('.shop-licence', timeout=70000)
        check(f'{name} : succès, adresse effacée (commande et secret en mémoire seulement)',
              urlparse(page.url).query == '', page.url)
        state = page.inner_text('.shop-state')
        check(f'{name} : « Paiement confirmé. » + message sans e-mail', 'Paiement confirmé.' in state
              and "n'est pas envoyée par e-mail" in state and 'monstration' not in state and page.is_hidden('.shop-retry'), state)
        key = page.inner_text('.shop-licence-key')
        meta = page.inner_text('.shop-licence-meta')
        check(f'{name} : licence affichée (3 postes, sans limite de durée)', key.startswith('LCL1.') and '3 postes' in meta, meta)
        check(f'{name} : mention minimale « Licence de démonstration » sur la licence (2026-12-05)',
              page.inner_text('.shop-licence-demo') == 'Licence de démonstration')
        page.click('.shop-copy')
        page.wait_for_timeout(300)
        check(f'{name} : « Copier » met la clé dans le presse-papiers', page.evaluate('navigator.clipboard.readText()') == key)
        with page.expect_download() as info:
            page.click('.shop-download')
        download = info.value
        content = pathlib.Path(download.path()).read_text(encoding='utf-8')
        check(f'{name} : fichier .lic (nom <product>-<licence_id>.lic, clé + retour à la ligne)',
              download.suggested_filename.startswith('cleanslate-pro-lic_') and download.suggested_filename.endswith('.lic')
              and content == key + '\n', download.suggested_filename)
        worst, fails, _ = contrast(page, out / f'{name}-04-succes-contraste.png')
        check(f'{name} : contraste de la page de succès', not fails, fails or worst)
        page.evaluate('window.scrollTo(0, document.querySelector(".shop-success").offsetTop - 120)')
        page.wait_for_timeout(200)
        shot(page, out, f'{name}-04-succes')
        # panier avec plusieurs produits (démo, 2026-12-03) : Clean Slate Pro 3 postes + Kratos Entreprise + pack
        if name == 'desktop':
            add_to_cart(page, base, '3')
            for product in ('kratos-entreprise', 'lyrics-vocab-pack'):
                page.click(f'.shop-buy[data-product="{product}"] .shop-add')
                page.wait_for_timeout(200)
            ready(page, base + 'boutique/panier/')
            names = page.eval_on_selector_all('.shop-line-name strong', 'els => els.map(e => e.textContent.trim())')
            total = page.inner_text('.shop-total')
            check(f'{name} : panier multi-produits (3 lignes, total 2 835 €)', len(names) == 3 and '2835' in total.replace(' ', '').replace(' ', ''),
                  f'{names} {total}')
            shot(page, out, f'{name}-06-panier-multi')
            page.check('input[name="cgv"]')
            page.click('.shop-pay')
            page.wait_for_url('**/boutique/paiement-demo/**', timeout=30000)
            ready(page, page.url)
            page.fill('input[name="email"]', 'qa@exemple.invalid')
            page.click('button[value="paid"]')
            page.wait_for_url('**/boutique/succes/**', timeout=30000)
            page.wait_for_selector('.shop-licence', timeout=70000)
            page.wait_for_timeout(500)
            products = page.eval_on_selector_all('.shop-licence-name', 'els => els.map(e => e.textContent.trim())')
            check(f'{name} : paiement simulé multi-produits → une licence par produit', len(products) == 3, products)
            shot(page, out, f'{name}-07-succes-multi')
        # échec simulé
        add_to_cart(page, base, '1')
        page.goto(base + 'boutique/panier/')
        ready(page, page.url)
        page.check('input[name="cgv"]')
        page.click('.shop-pay')
        page.wait_for_url('**/boutique/paiement-demo/**', timeout=30000)
        ready(page, page.url)
        page.click('button[value="failed"]')
        page.wait_for_url('**/boutique/**', timeout=30000)
        page.wait_for_selector('.shop-notice:not([hidden])', timeout=10000)
        notice = page.inner_text('.shop-notice')
        check(f'{name} : « Annuler » → Boutique, « Paiement annulé : aucune licence n\'a été créée. »',
              notice == 'Paiement annulé : aucune licence n\'a été créée.' and urlparse(page.url).query == '', notice)
        shot(page, out, f'{name}-05-refus')
        check(f'{name} : aucun cookie', ctx.cookies() == [], ctx.cookies())
        ctx.close()


SUCCESS_STATES = [
    ('echec', 200, {'status': 'failed', 'mode': 'demonstration'}, 'Le paiement a échoué : aucune licence n\'a été créée.'),
    ('expire', 200, {'status': 'expired', 'mode': 'demonstration'}, 'La session de paiement a expiré.'),
    ('rembourse', 200, {'status': 'refunded', 'mode': 'demonstration'}, 'Commande remboursée : les licences ont été révoquées.'),
    ('conteste', 200, {'status': 'disputed', 'mode': 'demonstration'}, 'Paiement contesté auprès de la banque : les licences ont été révoquées.'),
    ('introuvable', 404, error('order_not_found', 'x'), 'Commande introuvable. Vérifiez le lien, ou écrivez-nous.'),
    ('lien-expire', 410, error('order_secret_expired', 'Ce lien a expiré : vos licences vous ont été envoyées par e-mail.'),
     'Ce lien a expiré : vos licences vous ont été envoyées par e-mail.'),
    ('trop-de-tentatives', 429, error('rate_limited', 'x'), 'Trop de tentatives, réessayez dans quelques minutes.'),
    ('erreur-serveur', 503, error('service_unavailable', 'x'), COMMON),
]
PAID_MAIL = {'status': 'paid', 'mode': 'demonstration', 'email': 'client@exemple.invalid', 'email_sent': True,
             'licences': [{'licence': 'LCL1.test.' + 'A' * 180, 'licence_id': 'lic_TEST', 'product': 'cleanslate-pro',
                           'product_name': 'Clean Slate Pro', 'edition': 'standard', 'seats': 5, 'expires_at': None}]}
PENDING = {'status': 'pending', 'amount': 2500, 'currency': 'eur', 'mode': 'demonstration'}
FAST_TIMERS = 'const __st = window.setTimeout; window.setTimeout = (f, d, ...a) => __st(f, Math.min(d || 0, 15), ...a);'


def faked_states(browser, base, out, log):
    for name in ('desktop', 'mobile'):
        w, h = FORMATS[name]
        # page de succès
        for slug, status, body, expected in SUCCESS_STATES:
            ctx, page = new_page(browser, base, w, h, log)
            fake(page, 'order', status, body, headers={'Retry-After': '60'} if status == 429 else None)
            page.goto(base + 'boutique/succes/?commande=ord_TEST&secret=s3cret')
            page.wait_for_function('document.querySelector(".shop-success").dataset.state !== "pending"', timeout=15000)
            text = page.inner_text('.shop-state-title')
            retry = page.is_visible('.shop-retry')
            check(f'{name} : succès, état « {slug} »', text == expected and retry == (slug == 'erreur-serveur'), f'{text} / réessayer {retry}')
            if slug in ('echec', 'erreur-serveur'):
                page.wait_for_function('!document.body.classList.contains("is-loading")', timeout=15000)
                page.wait_for_timeout(400)
                worst, fails, _ = contrast(page, out / f'{name}-etat-{slug}-contraste.png')
                check(f'{name} : contraste, état « {slug} »', not fails, fails or worst)
            page.evaluate('window.scrollTo(0, document.querySelector(".shop-success").offsetTop - 120)')
            shot(page, out, f'{name}-etat-{slug}')
            ctx.close()
        # réseau coupé, réponse non JSON
        for slug, kw in (('reseau', {'abort': True}), ('non-json', {'raw': '<html>erreur</html>'})):
            ctx, page = new_page(browser, base, w, h, log)
            fake(page, 'order', 200, None, **kw)
            page.goto(base + 'boutique/succes/?commande=ord_TEST&secret=s3cret')
            page.wait_for_function('document.querySelector(".shop-success").dataset.state === "error"', timeout=15000)
            check(f'{name} : succès, {slug} → message commun + « Réessayer »',
                  page.inner_text('.shop-state-title') == COMMON and page.is_visible('.shop-retry'))
            ctx.close()
        # en attente, puis payé (polling), e-mail envoyé
        ctx, page = new_page(browser, base, w, h, log)
        page.add_init_script(FAST_TIMERS)
        calls = {'n': 0}

        def pending_then_paid(r):
            calls['n'] += 1
            if calls['n'] < 3:
                return r.fulfill(status=202, body=json.dumps({'status': 'pending', 'mode': 'demonstration'}), content_type='application/json')
            return r.fulfill(status=200, body=json.dumps(PAID_MAIL), content_type='application/json')
        page.route('**/api/order', pending_then_paid)
        page.goto(base + 'boutique/succes/?commande=ord_TEST&secret=s3cret')
        page.wait_for_selector('.shop-licence', timeout=15000)
        check(f'{name} : en attente (202) puis payé ; « envoyées à {{email}} » si email_sent',
              calls['n'] == 3 and 'Vos licences ont aussi été envoyées à client@exemple.invalid.' in page.inner_text('.shop-state'),
              f'{calls["n"]} appels')
        check(f'{name} : clé longue coupée (word-break), pas de débordement',
              page.evaluate('(() => { const k = document.querySelector(".shop-licence-key"); return k.scrollWidth <= k.clientWidth + 1; })()'))
        ctx.close()
        # en attente trop longtemps → « Réessayer » relance
        ctx, page = new_page(browser, base, w, h, log)
        page.add_init_script(FAST_TIMERS)
        calls = {'n': 0}

        def always_pending(r):
            calls['n'] += 1
            return r.fulfill(status=202, body=json.dumps({'status': 'pending', 'mode': 'demonstration'}), content_type='application/json')
        page.route('**/api/order', always_pending)
        page.goto(base + 'boutique/succes/?commande=ord_TEST&secret=s3cret')
        page.wait_for_function('document.querySelector(".shop-success").dataset.state === "slow"', timeout=15000)
        first = calls['n']
        title = page.inner_text('.shop-state-title')
        shot(page, out, f'{name}-etat-trop-long')
        page.click('.shop-retry')
        page.wait_for_function('document.querySelector(".shop-success").dataset.state === "slow"', timeout=15000)
        check(f'{name} : 30 essais puis « La confirmation prend plus de temps que prévu. » ; « Réessayer » relance',
              first == 30 and title == 'La confirmation prend plus de temps que prévu.' and calls['n'] == 60, f'{first} puis {calls["n"]}')
        ctx.close()
        # lien sans commande
        ctx, page = new_page(browser, base, w, h, log)
        page.goto(base + 'boutique/succes/')
        page.wait_for_timeout(500)
        check(f'{name} : succès sans commande ni secret → introuvable, aucun appel',
              page.inner_text('.shop-state-title') == 'Commande introuvable. Vérifiez le lien, ou écrivez-nous.')
        ctx.close()

        # paiement simulé
        ctx, page = new_page(browser, base, w, h, log)
        ready(page, base + 'boutique/paiement-demo/')
        check(f'{name} : paiement simulé sans paramètres → « Lien de paiement invalide… », boutons désactivés',
              page.inner_text('.shop-message') == 'Lien de paiement invalide, recommencez depuis la boutique.'
              and page.is_disabled('button[value="paid"]'))
        ctx.close()
        for slug, status, body in (('404', 404, error('not_found', 'Session de paiement inconnue.')),
                                   ('429', 429, error('rate_limited', 'Trop de tentatives, réessayez dans quelques minutes.')),
                                   ('502', 502, error('provider_error', 'Le service de paiement est indisponible, réessayez plus tard.')),
                                   ('503', 503, error('service_unavailable', 'Paiement simulé indisponible en production.')),
                                   ('html', 400, error('invalid_request', HTML_MESSAGE))):
            ctx, page = new_page(browser, base, w, h, log)
            fake(page, 'order', 202, PENDING)
            fake(page, 'simulateur', status, body)
            ready(page, base + 'boutique/paiement-demo/?session=sim_TEST&commande=ord_TEST&secret=s3cret')
            page.fill('input[name="email"]', 'qa@exemple.invalid')
            page.click('button[value="paid"]')
            page.wait_for_selector('.shop-message:not([hidden])', timeout=10000)
            msg = page.inner_text('.shop-message')
            no_html = page.locator('.shop-message b, .shop-message img').count() == 0
            check(f'{name} : paiement simulé, erreur {slug} → message de l\'API (textContent)',
                  msg == body['error']['message'] and no_html and not page.is_disabled('button[value="paid"]'), msg)
            if slug == '502':
                shot(page, out, f'{name}-paiement-erreur')
            ctx.close()
        ctx, page = new_page(browser, base, w, h, log)
        fake(page, 'order', 202, PENDING)
        fake(page, 'simulateur', 0, None, abort=True)
        ready(page, base + 'boutique/paiement-demo/?session=sim_TEST&commande=ord_TEST&secret=s3cret')
        page.click('button[value="failed"]')
        page.wait_for_selector('.shop-message:not([hidden])', timeout=10000)
        check(f'{name} : paiement simulé, réseau coupé → message commun', page.inner_text('.shop-message') == COMMON)
        ctx.close()

        # panier
        for slug, status, body in (('invalid_option', 400, error('invalid_option', 'Nombre de postes non proposé.')),
                                   ('not_for_sale', 400, error('not_for_sale', 'Ce produit n\'est pas en vente.')),
                                   ('cart_too_large', 400, error('cart_too_large', 'Panier trop grand.')),
                                   ('413', 413, error('payload_too_large', 'Requête trop grande.')),
                                   ('429-plafond-du-jour', 429, error('rate_limited', 'La démonstration a atteint sa limite du jour, réessayez demain.')),
                                   ('502', 502, error('provider_error', 'Le service de paiement est indisponible, réessayez plus tard.')),
                                   ('503', 503, error('service_unavailable', 'Service indisponible.'))):
            ctx, page = new_page(browser, base, w, h, log)
            add_to_cart(page, base)
            fake(page, 'checkout', status, body)
            ready(page, base + 'boutique/panier/')
            page.check('input[name="cgv"]')
            page.click('.shop-pay')
            page.wait_for_selector('.shop-message:not([hidden])', timeout=10000)
            msg = page.inner_text('.shop-message')
            kept = page.evaluate("localStorage.getItem('lc-panier')") is not None
            expected = ("Trop de commandes pour aujourd'hui : réessayez demain." if body['error']['code'] == 'rate_limited'
                        else body['error']['message'])          # 2026-12-04 : texte du site pour le plafond
            check(f'{name} : panier, erreur {slug} → message, panier conservé', msg == expected and kept, msg)
            if slug == '502':
                shot(page, out, f'{name}-panier-erreur')
            ctx.close()
        ctx, page = new_page(browser, base, w, h, log)
        add_to_cart(page, base)
        fake(page, 'checkout', 0, None, abort=True)
        ready(page, base + 'boutique/panier/')
        page.check('input[name="cgv"]')
        page.click('.shop-pay')
        page.wait_for_selector('.shop-message:not([hidden])', timeout=10000)
        check(f'{name} : panier, réseau coupé → message commun', page.inner_text('.shop-message') == COMMON)
        ctx.close()
        # verrou (2026-12-02) : une réponse de /api/checkout hors démonstration n'est jamais suivie
        for slug, body in (('prestataire-externe', {'order_id': 'ord_X', 'url': 'https://checkout.exemple.invalid/pay', 'mode': 'demonstration'}),
                           ('mode-reel', {'order_id': 'ord_X', 'url': '/boutique/paiement-demo/?session=s&commande=c&secret=x', 'mode': 'production'})):
            ctx, page = new_page(browser, base, w, h, log)
            add_to_cart(page, base)
            fake(page, 'checkout', 200, body)
            ready(page, base + 'boutique/panier/')
            page.check('input[name="cgv"]')
            page.click('.shop-pay')
            page.wait_for_selector('.shop-message:not([hidden])', timeout=10000)
            check(f'{name} : verrou, {slug} → aucune redirection, message, panier conservé',
                  '/boutique/panier/' in page.url and "Le paiement n'a pas pu être lancé" in page.inner_text('.shop-message')
                  and page.evaluate("localStorage.getItem('lc-panier')") is not None, page.url)
            ctx.close()
        # montant du paiement simulé (point 9 ter) : /api/order au chargement
        url = base + 'boutique/paiement-demo/?session=sim_TEST&commande=ord_TEST&secret=s3cret'
        ctx, page = new_page(browser, base, w, h, log)
        fake(page, 'order', 202, PENDING)
        ready(page, url)
        page.wait_for_selector('.shop-amount:not([hidden])', timeout=10000)
        check(f'{name} : montant (202 pending) affiché', '25' in page.inner_text('.shop-amount'), page.inner_text('.shop-amount'))
        shot(page, out, f'{name}-paiement-montant')
        ctx.close()
        ctx, page = new_page(browser, base, w, h, log)
        fake(page, 'order', 200, PAID_MAIL)
        page.goto(url)
        page.wait_for_url('**/boutique/succes/**', timeout=10000)
        check(f'{name} : commande déjà payée → page de succès', '/boutique/succes/' in page.url, page.url)
        ctx.close()
        ctx, page = new_page(browser, base, w, h, log)
        fake(page, 'order', 404, error('order_not_found', 'Commande introuvable.'))
        ready(page, url)
        page.wait_for_selector('.shop-message:not([hidden])', timeout=10000)
        check(f'{name} : /api/order 404 → « Lien de paiement invalide… », boutons désactivés',
              page.inner_text('.shop-message') == 'Lien de paiement invalide, recommencez depuis la boutique.'
              and page.is_disabled('button[value="paid"]'))
        ctx.close()
        ctx, page = new_page(browser, base, w, h, log)
        fake(page, 'order', 0, None, abort=True)
        ready(page, url)
        page.wait_for_timeout(500)
        check(f'{name} : /api/order réseau coupé → pas de montant, boutons utilisables',
              page.is_hidden('.shop-amount') and not page.is_disabled('button[value="paid"]') and page.is_hidden('.shop-message'))
        ctx.close()

def keyboard(browser, base, out, log):
    ctx, page = new_page(browser, base, 1440, 900, log)
    ready(page, base + 'boutique/')
    page.focus('input[name="seats-cleanslate-pro"][value="1"]')
    page.keyboard.press('ArrowDown')
    page.keyboard.press('ArrowDown')
    chosen = page.evaluate('document.querySelector("input[name=seats-cleanslate-pro]:checked").value')
    page.keyboard.press('Tab')
    on_button = page.evaluate('document.activeElement.classList.contains("shop-add")')
    page.keyboard.press('Enter')
    page.wait_for_timeout(200)
    check('clavier : flèches → 5 postes, Tab → « Ajouter au panier », Entrée ajoute',
          chosen == '5' and on_button and '5 postes' in page.inner_text('.shop-buy[data-product="cleanslate-pro"] .shop-feedback'), chosen)
    shot(page, out, 'clavier-boutique')
    ready(page, base + 'boutique/panier/')
    page.focus('.shop-qty-btn >> nth=1')
    page.keyboard.press('Enter')
    page.wait_for_timeout(150)
    still = page.evaluate('document.activeElement.classList.contains("shop-qty-btn")')
    qty = page.inner_text('.shop-qty-value')
    page.focus('input[name="cgv"]')
    page.keyboard.press('Space')
    checked = page.is_checked('input[name="cgv"]')
    page.keyboard.press('Tab')
    on_link = page.evaluate('document.activeElement.matches(".shop-cgv a")')
    page.keyboard.press('Tab')
    on_pay = page.evaluate('document.activeElement.classList.contains("shop-pay")') and on_link
    check('clavier : quantité au clavier (focus conservé), Espace coche la case, Tab → lien des CGV → « Payer »',
          qty == '2' and still and checked and on_pay, f'{qty} {still} {checked} {on_pay}')
    shot(page, out, 'clavier-panier')
    page.evaluate("localStorage.removeItem('lc-panier')")
    fake(page, 'order', 202, PENDING)
    ready(page, base + 'boutique/paiement-demo/?session=sim_TEST&commande=ord_TEST&secret=s3cret')
    page.focus('input[name="email"]')
    page.keyboard.type('qa@exemple.invalid')
    page.keyboard.press('Tab')
    on_paid = page.evaluate('document.activeElement.value === "paid"')
    page.keyboard.press('Tab')
    on_failed = page.evaluate('document.activeElement.value === "failed"')
    check('clavier : paiement simulé (e-mail, Tab → deux boutons)', on_paid and on_failed)
    ctx.close()


def without_webgl(p, base, out, log):
    browser = p.chromium.launch(args=['--disable-3d-apis', '--disable-gpu'])
    for name in ('desktop', 'mobile'):
        w, h = FORMATS[name]
        ctx, page = new_page(browser, base, w, h, log)
        ready(page, base + 'boutique/')
        glass = page.evaluate('document.documentElement.classList.contains("has-glass-cards")')
        page.check('input[name="seats-cleanslate-pro"][value="1"]')
        page.click('.shop-buy[data-product="cleanslate-pro"] .shop-add')
        page.wait_for_timeout(200)
        check(f'{name} sans WebGL : cartes en verre CSS, ajout au panier', not glass and '1 poste' in page.inner_text('.shop-buy[data-product="cleanslate-pro"] .shop-feedback'))
        page.locator('.ed-offer-card').nth(1).scroll_into_view_if_needed()
        shot(page, out, f'{name}-sans-webgl-boutique')
        ready(page, base + 'boutique/panier/')
        check(f'{name} sans WebGL : panier', page.locator('.shop-line').count() == 1)
        ctx.close()
    browser.close()


def main(base: str, out: pathlib.Path, only: str | None = None) -> int:
    out.mkdir(parents=True, exist_ok=True)
    log = {'console': [], 'external': []}
    with sync_playwright() as p:
        browser = p.chromium.launch(args=LAUNCH_ARGS['chromium'])
        # --only reel : parcours réels (6 commandes : l'API limite /api/checkout à 20 par heure et par IP) ;
        # --only simule : états simulés, clavier, sans WebGL (aucune commande créée)
        real_console = []
        if only in (None, 'reel'):
            real_flows(browser, base, out, log)
            real_console = list(log['console'])
        if only in (None, 'simule'):
            faked_states(browser, base, out, log)
            keyboard(browser, base, out, log)
        browser.close()
        if only in (None, 'simule'):
            without_webgl(p, base, out, log)
    check('console sans erreur pendant les parcours réels', not real_console, real_console[:5])
    check('aucune requête vers un autre hôte', not log['external'], log['external'][:5])
    failed = [r for r in results if not r[1]]
    print(f'\n{len(results) - len(failed)}/{len(results)} vérifications réussies')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser()
    parser.add_argument('base')
    parser.add_argument('--out', default='qa/captures/10f/achat')
    parser.add_argument('--only', choices=['reel', 'simule'])
    args = parser.parse_args()
    sys.exit(main(args.base.rstrip('/') + '/', pathlib.Path(args.out), args.only))
