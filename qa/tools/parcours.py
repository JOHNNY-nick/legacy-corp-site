"""Parcours multi-pages (phase 04). Outil de dev uniquement (Playwright).

    python qa/tools/parcours.py http://127.0.0.1:5182/ qa/captures/phase-04

Vérifie : navigation par le header (desktop, menu « Boutique ») et par le menu mobile,
aria-current, menu « Boutique » au clavier (Entrée, flèches, Échap, sortie par Tab, clic
extérieur), esperluette de « Lyrics & Vocab » (&amp; dans le HTML, %26 dans le mailto:), clavier
(Tab ne s'arrête jamais dans une slide invisible, menu : piège de focus, Échap), clics
réels sur un CTA et un lien de bénéfice, mailto() de chaque page (objet, sélecteurs, CTA
provisoires, encodage), étiquettes « Provisoire » visibles, chiffres sur une ligne en
390 px, titre du hero dans sa colonne à 0 %, une seule URL de Three.js, aucune requête
externe, console limitée aux avertissements documentés, page sans WebGL 2 et filet des
6 s. Écrit parcours-rapport.json ; code de sortie 1 au moindre échec.
"""
from __future__ import annotations

import json
import re
import pathlib
import sys
from urllib.parse import parse_qs, unquote, urlparse

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from captures import LAUNCH_ARGS, undocumented  # noqa: E402

PAGES = {'accueil': '', 'clean-slate': 'clean-slate/', 'kratos': 'kratos/', 'lyrics-vocab': 'lyrics-vocab/',
         'cybersecurite': 'cybersecurite/', 'sur-mesure': 'sur-mesure/'}   # Vision : page éditoriale « manifeste » (2026-12-01), contrôlée à part
PRODUCTS = ('clean-slate', 'kratos', 'lyrics-vocab')          # pages du menu « Boutique » (ex-« Produits », phase 10b)
# 2026-12-02 : menu à plat, sans sous-menu ; logiciels et services atteints depuis la Boutique,
# qui est marquée rubrique courante (aria-current="true") sur leurs pages
NAV = ['Accueil', 'Boutique', 'Qui sommes-nous', 'Vision', 'FAQ']
UNDER_SHOP = PRODUCTS + ('cybersecurite', 'sur-mesure')
SUBJECTS = {'accueil': '[Legacy Corp] Prise de contact',
            'clean-slate': '[Clean Slate] Téléchargement / question',
            'lyrics-vocab': "[Lyrics & Vocab] Demande d'invitation"}   # sur invitation (phase 10b)
BADGES = {'accueil': 3, 'clean-slate': 6, 'kratos': 9, 'lyrics-vocab': 11, 'cybersecurite': 9, 'sur-mesure': 10}   # 10 galerie : Kratos +7 maquettes ; 10b : témoignages (Kratos +2, Clean Slate +3, Lyrics +2), Lyrics -2 (CTA et accroche du contact, sur invitation) ; captures au chapitre 4 à la place des chiffres (2026-12-01) : Clean Slate et Lyrics -4 (3 chiffres + accroche) ; Lyrics +2 (2026-12-02 : bouton Android provisoire, bouton mailto tant que l'adresse est factice)   # 09b : +1 partage (domaine provisoire), FAQ, Kratos ; sur-mesure ajoutée (2026-11-21) ; +1 réseaux sociaux (contact), -1 signature retirée (2026-11-21) ; accueil -2, kratos -4 (textes du porteur du projet, 2026-11-22)
KRATOS = ['[Kratos Entreprise] Demande de démo', '[Kratos Particulier] Question']
CYBER = [f'[Cybersécurité] {n}' for n in
         ("Test d'intrusion", 'Campagne de phishing', 'Formation', 'Logiciel sur mesure', 'Autre')]
SUR_MESURE = [f'[Développement logiciel] {n}' for n in
              ('Site web', 'Application mobile', 'Logiciel métier', 'Refonte sécurisée', 'Autre')]
EMAIL = 'contact@exemple.invalid'
FORM = {'name': 'Aïcha Koné', 'email': 'aicha@exemple.ci', 'company': 'Énergie & Co [test]',
        'project': 'Première ligne\nDeuxième ligne : accents éàç, crochets [x].'}
BODY = ('Votre nom : Aïcha Koné\nVotre e-mail : aicha@exemple.ci\nOrganisation : Énergie & Co [test]\n\n'
        + FORM['project'])

results: list[dict] = []


def check(name: str, ok: bool, detail='') -> None:
    results.append({'test': name, 'ok': bool(ok), 'detail': detail})
    print(f"{'OK ' if ok else 'ÉCHEC'} {name}{(' : ' + str(detail)) if detail else ''}")


def decode(href: str) -> tuple[str, str, str]:
    parsed = urlparse(href)
    query = parse_qs(parsed.query, keep_blank_values=True)
    return parsed.path, query.get('subject', [''])[0], query.get('body', [''])[0]


def ready(page) -> None:
    page.wait_for_function('window.__glassSite && window.__glassSite.pieces.length > 0', timeout=60000)
    page.wait_for_selector('#loader', state='detached', timeout=20000)


def fill(page) -> None:
    for name, value in FORM.items():
        page.eval_on_selector(f'#contact-form [name="{name}"]', '(el, v) => { el.value = v; }', value)


def watch(page, base_host: str, log: dict) -> None:
    page.on('console', lambda m: m.type in ('error', 'warning') and log['console'].append(f'{m.type}: {m.text}'))
    page.on('pageerror', lambda e: log['console'].append(f'pageerror: {e}') or log.setdefault('where', []).append(f'{page.url} : {e.stack}'))

    def on_request(r):
        u = urlparse(r.url)
        if u.scheme in ('http', 'https') and u.netloc != base_host:
            log['external'].append(r.url)
        if u.path.endswith('three.module.js'):
            log['three'].add(r.url)
    page.on('request', on_request)


def main(base: str, out: pathlib.Path) -> int:
    out.mkdir(parents=True, exist_ok=True)
    host = urlparse(base).netloc
    log = {'console': [], 'external': [], 'three': set()}
    with sync_playwright() as p:
        browser = p.chromium.launch(args=LAUNCH_ARGS['chromium'])

        # ---- desktop : chaque page, aria-current, mailto, contact-mail ----
        ctx = browser.new_context(viewport={'width': 1440, 'height': 900})
        page = ctx.new_page()
        watch(page, host, log)
        for slug, path in PAGES.items():
            page.goto(base + path)
            ready(page)
            current = page.eval_on_selector_all('.header-nav [aria-current]',
                                                'els => els.map(e => [e.textContent.trim(), e.getAttribute("aria-current")])')
            wanted_current = [['Boutique', 'true']] if slug in UNDER_SHOP else [['Accueil', 'page']]
            check(f'{slug} : aria-current (Boutique, rubrique courante, sur une page d’offre)', current == wanted_current, current)
            badges = page.eval_on_selector_all('.provisional', 'els => els.length')
            expected = BADGES[slug]
            check(f'{slug} : étiquettes Provisoire', badges == expected, f'{badges}/{expected}')
            fill(page)
            options = page.eval_on_selector_all('#contact-form select option', 'els => els.map(e => e.value)')
            subjects = []
            if options:
                for value in options:
                    page.select_option('#contact-form select', value)
                    subjects.append(decode(page.evaluate('window.__glassSite.mailto()')))
            else:
                subjects.append(decode(page.evaluate('window.__glassSite.mailto()')))
            wanted = {'kratos': KRATOS, 'cybersecurite': CYBER, 'sur-mesure': SUR_MESURE}.get(slug) or [SUBJECTS[slug]]
            check(f'{slug} : objets mailto', [s for _, s, _ in subjects] == wanted, [s for _, s, _ in subjects])
            check(f'{slug} : adresse et corps (accents, crochets, retours)',
                  all(to == EMAIL and body == BODY for to, _, body in subjects), subjects[0])
            mail_href = page.get_attribute('.contact-mail', 'href')
            to, subject, _ = decode(mail_href)
            page_subject = page.get_attribute('#contact-form', 'data-subject')
            check(f'{slug} : lien contact-mail encodé', to == EMAIL and subject == page_subject
                  and '[' not in mail_href and ' ' not in mail_href, mail_href)
            # titre du hero dans sa colonne (desktop, 0 %)
            page.evaluate('window.__glassSite.snap(0)')
            page.wait_for_timeout(1500)
            right = page.evaluate("""() => Math.max(...[...document.querySelectorAll('#slide-1 .line-inner')].map(l => {
                const r = document.createRange(); r.selectNodeContents(l); return r.getBoundingClientRect().right; }))""")
            check(f'{slug} : titre du hero ≤ 46 % de la largeur à 0 %', right <= 1440 * 0.46 + 1, round(right))
            page.screenshot(path=str(out / f'{slug}-chromium-desktop-000.png'))

        # ---- Tab ne s'arrête jamais dans une slide invisible ----
        page.goto(base)
        ready(page)
        page.evaluate('window.__glassSite.snap(0)')
        page.wait_for_timeout(1500)
        page.mouse.click(5, 450)
        stops, bad = [], []
        for _ in range(40):
            page.keyboard.press('Tab')
            info = page.evaluate("""() => { const el = document.activeElement; const s = el && el.closest('.slide');
                return { text: (el.textContent || el.name || el.tagName).trim().slice(0, 30),
                         slide: s ? s.id : null, visible: s ? s.classList.contains('active') : true }; }""")
            stops.append(info['text'])
            if not info['visible']:
                bad.append(info)
        check('clavier : aucun arrêt dans une slide invisible (40 Tab à 0 %)', not bad, bad or stops[:12])
        check('clavier : le CTA du hero (slide visible) est atteint', any('Découvrir' in s for s in stops))

        # ---- clic réel : CTA du hero puis lien de bénéfice ----
        page.goto(base)
        ready(page)
        page.evaluate('window.__glassSite.snap(0)')
        page.wait_for_timeout(1500)
        page.click('.hero-cta-primary')
        try:                                      # défilement amorti : jusqu'à 8 s selon la machine
            page.wait_for_function('window.__glassSite.scroll > 0.55', timeout=8000)
            page.wait_for_timeout(1000)
        except Exception:
            pass
        scroll = page.evaluate('window.__glassSite.scroll')
        check('clic réel : CTA « Découvrir nos solutions » → chapitre 3', 0.55 < scroll < 0.7, round(scroll, 3))
        page.wait_for_selector('#slide-3.active', timeout=5000)
        page.click('#slide-3 .benefit-link >> nth=0')
        page.wait_for_load_state()
        check('clic réel : bénéfice Kratos → /kratos/', page.url.endswith('/kratos/'), page.url)

        # ---- accueil (phase 05) : les 4 bénéfices, le bénéfice fusionné, pas de « Notre vision » ----
        targets = ['/kratos/', '/clean-slate/', '/lyrics-vocab/', '/sur-mesure/', '/cybersecurite/']   # 5 bénéfices (2026-11-22)
        for index, target in enumerate(targets):
            page.goto(base)
            ready(page)
            page.evaluate('window.__glassSite.snap(0.62)')
            page.wait_for_selector('#slide-3.active', timeout=5000)
            page.wait_for_timeout(1200)
            with page.expect_navigation():
                page.click(f'#slide-3 .benefit-link >> nth={index}')
            check(f'accueil : bénéfice {index + 1} → {target}', urlparse(page.url).path.endswith(target), page.url)
        page.goto(base)
        ready(page)
        page.evaluate('window.__glassSite.snap(0.62)')
        page.wait_for_timeout(1800)
        lines = page.eval_on_selector_all('#slide-3 .benefit p', """els => els.map(p => {
            const lh = parseFloat(getComputedStyle(p).lineHeight);
            const r = document.createRange(); r.selectNodeContents(p);
            const rows = [...r.getClientRects()].reduce((m, b) => (m.add(Math.round(b.top)), m), new Set());
            // mots de la dernière ligne : on parcourt les mots et on garde ceux du dernier rang
            const walker = document.createTreeWalker(p, NodeFilter.SHOW_TEXT); const words = [];
            for (let n = walker.nextNode(); n; n = walker.nextNode()) {
                if (n.parentElement.closest('.provisional')) continue;
                const re = /\\S+/g; let m;
                while ((m = re.exec(n.textContent))) { const w = document.createRange();
                    w.setStart(n, m.index); w.setEnd(n, m.index + m[0].length);
                    words.push({ t: m[0], top: Math.round(w.getBoundingClientRect().top) }); }
            }
            const lastTop = Math.max(...words.map(w => w.top));
            return { lines: Math.round(p.getBoundingClientRect().height / lh),
                     last: words.filter(w => w.top === lastTop).map(w => w.t).join(' ') }; })""")
        merged = lines[3]
        check('accueil : bénéfice Sur mesure ≤ 4 lignes en desktop, sans mot isolé',
              merged['lines'] <= 4 and len(merged['last'].split()) >= 2, merged)
        check('accueil : 5 bénéfices (cybersécurité à part)', len(lines) == 5, len(lines))
        check('accueil : aucun bénéfice avec un mot seul en dernière ligne (desktop)',
              all(len(l['last'].split()) >= 2 or l['lines'] == 1 for l in lines), lines)
        # phase 09 : le lien « Notre vision → » existe au chapitre 2 et mène à /vision/ (clic réel)
        page.evaluate('window.__glassSite.snap(0.34)')
        page.wait_for_selector('#slide-2.active', timeout=5000)
        page.wait_for_timeout(1500)
        page.click('#slide-2 .slide-more-link', timeout=10000)
        page.wait_for_load_state()
        check('accueil : clic réel sur « Notre vision → » (chapitre 2) → /vision/', page.url.endswith('/vision/'), page.url)
        # Vision en gabarit éditorial (2026-12-01) : pas de 3D, contact par e-mail avec son objet, 3 pastilles
        page.wait_for_function('!document.body.classList.contains("is-loading")', timeout=15000)
        vision = page.evaluate("""() => ({
            canvas: document.querySelectorAll('canvas:not(.cursor-trail)').length + performance.getEntriesByType('resource').filter(r => /three|app\.js|glass-cards/.test(r.name)).length,
            mail: decodeURIComponent((document.querySelector('#contact .vz-mail') || {}).href || ''),
            badges: document.querySelectorAll('.provisional').length,
            soon: document.querySelectorAll('.mf-bento .soon').length,
            figures: [...document.querySelectorAll('.mf-figs-list dt')].map(d => d.textContent.trim()),
            title: document.title })""")
        check('vision : page éditoriale sans 3D', vision['canvas'] == 0, vision['canvas'])
        check("vision : e-mail avec l'objet « [Vision] Partenariat / programme jeunesse »",
              vision['mail'].endswith('subject=[Vision] Partenariat / programme jeunesse'), vision['mail'])
        check('vision : 3 étiquettes « Provisoire » (FAQ sur sa propre page depuis le 2026-12-02), 4 pastilles « Bientôt », chiffres 54 / 4 / 3',
              vision['badges'] == 3 and vision['soon'] == 4 and vision['figures'] == ['54', '4', '3'], vision)
        check("vision : titre d'onglet conservé", vision['title'].startswith('Vision — Un héritage numérique'), vision['title'])
        page.goto(base + 'kratos/')               # la suite part de la page Kratos
        ready(page)
        page.evaluate('window.__glassSite.snap(0)')
        page.wait_for_timeout(1500)
        # 2026-12-03 : Kratos Particulier « Bientôt disponible », non cliquable, sans marqueur (n° 4)
        soon = page.eval_on_selector('.hero-cta-secondary', 'e => [e.tagName, e.textContent.trim(), !!e.querySelector(".provisional")]')
        check('Kratos Particulier : « Bientôt disponible », non cliquable, sans « Provisoire »',
              soon[0] == 'SPAN' and soon[1].startswith('Bientôt disponible') and 'Particulier' in soon[1] and not soon[2], soon)
        page.click('.hero-cta-primary')
        page.wait_for_timeout(2500)
        fill(page)
        _, subject, _ = decode(page.evaluate('window.__glassSite.mailto()'))
        check('CTA Kratos Entreprise → objet « Demande de démo »', subject == KRATOS[0], subject)
        page.select_option('#contact-form select', KRATOS[1])
        _, subject, _ = decode(page.evaluate('window.__glassSite.mailto()'))
        check('changer d\'édition annule l\'objet du CTA', subject == KRATOS[1], subject)
        page.evaluate('window.__glassSite.snap(0)')
        page.wait_for_timeout(1500)
        page.click('.hero-cta-primary')
        page.wait_for_timeout(1500)
        page.click('.contact-btn')
        page.wait_for_timeout(1000)
        _, subject, _ = decode(page.evaluate('window.__glassSite.mailto()'))
        shown = page.eval_on_selector('#contact-form select', 'e => e.value')
        check('le bouton Contact du header efface l\'objet laissé par un CTA', subject == shown, (subject, shown))
        action = page.get_attribute('#contact-form', 'action') or ''
        check('formulaire : pas de mailto en action (phase 10, « Mixed Content »), method="dialog"',
              not action.startswith('mailto:') and page.get_attribute('#contact-form', 'method') == 'dialog', action)
        page.goto(base + 'clean-slate/')
        ready(page)
        page.evaluate('window.__glassSite.snap(0)')
        page.wait_for_timeout(1500)
        # 2026-12-04 : téléchargement direct → page de téléchargement (fichier lancé à l'arrivée)
        cta = page.eval_on_selector('.hero-cta-primary', 'e => [e.getAttribute("href"), e.target, e.textContent]')
        check('CTA Clean Slate → page de téléchargement, même onglet, « Bêta gratuite »',
              cta[0].endswith('clean-slate/telechargement/') and not cta[1] and 'Bêta gratuite' in cta[2], cta)
        dl = page.request.get(base + 'clean-slate/telechargement/').text()
        check('Téléchargement Clean Slate : lancement direct de l\'installeur (.exe de la version 0.1.0 bêta)',
              'releases/download/v0.1.0-beta/CleanSlate-0.1.0-beta-setup.exe' in dl and 'http-equiv="refresh"' in dl)

        # ---- Lyrics & Vocab : CTA provisoire, esperluette encodée ----
        page.goto(base + 'lyrics-vocab/')
        ready(page)
        page.evaluate('window.__glassSite.snap(0)')
        page.wait_for_timeout(1500)
        ctas = page.eval_on_selector_all('#slide-1 .hero-cta', 'els => els.map(e => [e.textContent.trim(), e.getAttribute("href")])')
        check("Lyrics & Vocab : démo Android et Windows (pages de téléchargement), « Acheter » (démo) vers la Boutique (2026-12-03)",
              len(ctas) == 3 and ctas[0][1].endswith('lyrics-vocab/telechargement-android/')
              and ctas[1][1].endswith('lyrics-vocab/telechargement-windows/') and ctas[2][1].endswith('boutique/#offre-lyrics-vocab'), ctas)
        fill(page)
        raw = page.evaluate('window.__glassSite.mailto()')
        _, subject, body = decode(raw)
        check("Lyrics & Vocab : formulaire → objet « Demande d'invitation », & encodé %26",
              subject == "[Lyrics & Vocab] Demande d'invitation" and 'Lyrics%20%26%20Vocab' in raw and body == BODY, raw[:90])
        # 2026-12-03 : le code d'invitation se demande par le formulaire (#contact) ; lien iPhone sortant, même onglet
        hint = page.eval_on_selector_all('.hero-cta-hint a', 'els => els.map(e => [e.getAttribute("href"), e.rel, e.target])')
        check('Lyrics & Vocab : indication « demandez un code » → #contact, lien iPhone → johnny-nick.github.io, rel="noopener", même onglet',
              len(hint) == 2 and hint[0][0] == '#contact' and hint[1][0] == 'https://johnny-nick.github.io/lyrics-vocab/'
              and 'noopener' in hint[1][1].split() and not hint[1][2], hint)
        mail_href = page.get_attribute('.contact-mail', 'href')
        check('Lyrics & Vocab : lien contact-mail avec %26', 'Lyrics%20%26%20Vocab' in mail_href, mail_href)
        source = page.request.get(base + 'lyrics-vocab/').text() + page.request.get(base).text()
        check('esperluette : aucun « & » nu dans le HTML (toujours &amp;)', re.search(r'Lyrics &(?!amp;)', source) is None,
              source.count('Lyrics &amp; Vocab'))

        # ---- header desktop : menu à plat, Boutique → cartes → pages des offres (2026-12-02) ----
        page.goto(base)
        ready(page)
        labels = page.eval_on_selector_all('.header-nav > a', 'els => els.map(e => e.textContent.trim())')
        check('header desktop : 5 liens, sans sous-menu ni logiciel ni service', labels == NAV
              and page.query_selector('.nav-group-btn') is None, labels)
        faq = page.get_attribute('.header-nav > a >> text="FAQ"', 'href')
        check('header : FAQ → faq/ (page dédiée, 2026-12-02)', faq.endswith('faq/') and '#' not in faq, faq)
        visited = []
        for label in ('Boutique', 'Qui sommes-nous', 'Vision', 'Accueil'):
            page.click(f'.header-nav a >> text="{label}"')
            page.wait_for_load_state()
            visited.append(urlparse(page.url).path)
        check('header : pages atteintes', visited == ['/boutique/', '/qui-sommes-nous/', '/vision/', '/'], visited)
        page.goto(base + 'boutique/')
        cards = page.eval_on_selector_all('.ed-offer-card', 'els => els.map(e => [e.querySelector(".ed-name").textContent.trim(), '
                                          'e.querySelector(".offer-link").getAttribute("href")])')
        check('Boutique : 5 cartes en verre, chacune vers sa page',
              [h for _, h in cards] == ['../kratos/', '../clean-slate/', '../lyrics-vocab/', '../cybersecurite/#contact', '../sur-mesure/#contact']
              and [n for n, _ in cards][3:] == ['Cybersécurité', 'Développement web et logiciel'], cards)
        statuses = page.eval_on_selector_all('.ed-offer-card .offer-status', 'els => els.map(e => e.textContent.trim())')
        check('Boutique (démo) : statuts', statuses == ['Licence entreprise', 'Gratuit, sans licence',
                                                        'Gratuit et open source', 'Licence par poste', 'Gratuite, sans code',
                                                        'Sur invitation', 'Paiement unique', 'Sur devis', 'Sur devis'], statuses)
        details = page.eval_on_selector_all('.ed-offer-card .ed-offer-detail', 'els => els.map(e => e.textContent.trim())')
        check('Boutique (démo) : description et maintenance lues dans le catalogue (point 11, 2026-12-03)',
              any('aintenance' in d for d in details), details)
        prices = page.eval_on_selector_all('.ed-offer-card .shop-seat, .ed-offer-card .offer-prices li', 'els => els.map(e => e.textContent.trim())')
        check('Boutique : 3 prix de Clean Slate Pro, sans « Prix indicatif » (2026-12-04)', len(prices) == 3
              and not any('indicatif' in p.lower() for p in prices), prices)
        check('Boutique : seulement la ligne « Site de démonstration : aucun paiement réel » en pied de page, sans bandeau (2026-12-05)',
              page.locator('.demo-banner').count() == 0
              and 'Site de démonstration : aucun paiement réel' in page.text_content('.demo-notice').replace(' ', ' '))
        for name, path in (('Kratos', '/kratos/'), ('Développement web et logiciel', '/sur-mesure/')):
            page.goto(base + 'boutique/')
            page.click(f'.ed-offer-card:has(.ed-name:text-is("{name}")) .offer-link')
            page.wait_for_load_state()
            check(f'Boutique → {name}', urlparse(page.url).path == path, page.url)
        ctx.close()

        # ---- mobile : menu, focus, Échap, navigation ----
        ctx = browser.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True)
        page = ctx.new_page()
        watch(page, host, log)
        page.goto(base)
        ready(page)
        check('mobile : bouton Menu visible', page.is_visible('.menu-btn'))
        page.click('.menu-btn')
        expanded = page.get_attribute('.menu-btn', 'aria-expanded')
        focus = page.evaluate('document.activeElement.textContent.trim()')
        check('mobile : menu ouvert, focus sur la page courante', expanded == 'true' and focus.startswith('Accueil'), focus)
        page.wait_for_timeout(600)              # fin de l'animation d'ouverture (0,45 s)
        page.screenshot(path=str(out / 'menu-mobile-ouvert.png'))
        trapped = True
        for _ in range(9):
            page.keyboard.press('Tab')
            inside = page.evaluate("document.activeElement.closest('#mobile-menu, .menu-btn') !== null")
            trapped &= inside
        check('mobile : piège de focus (9 Tab)', trapped)
        links = page.eval_on_selector_all('#mobile-menu a', 'els => els.map(e => e.textContent.trim().replace(/ →$/, ""))')
        check('mobile : menu à plat (5 liens, sans groupe)', links == NAV
              and page.query_selector('#mobile-menu .mobile-menu-group') is None, links)
        page.keyboard.press('Escape')
        check('mobile : Échap ferme et rend le focus', page.is_hidden('#mobile-menu')
              and page.evaluate("document.activeElement.classList.contains('menu-btn')"))
        page.tap('.menu-btn')
        with page.expect_navigation():
            page.tap('#mobile-menu >> text=Boutique')
        check('mobile : navigation par le menu (Boutique)', page.url.endswith('/boutique/'), page.url)
        with page.expect_navigation():
            page.tap('.ed-offer-card:has(.ed-name:text-is("Lyrics & Vocab")) .offer-link')
        check('mobile : logiciel atteint depuis la Boutique (Lyrics & Vocab)', page.url.endswith('/lyrics-vocab/'), page.url)
        ready(page)
        page.goto(base + 'cybersecurite/')      # page aux chiffres clés (avant : retour arrière depuis le menu)
        ready(page)
        page.evaluate('window.__glassSite.snap(0.94)')
        page.wait_for_timeout(2000)
        wraps = page.eval_on_selector_all('.figure dt', """els => els.map(e => {
            const r = e.getBoundingClientRect(); return r.height <= parseFloat(getComputedStyle(e).fontSize) * 1.4; })""")
        check('mobile : chiffres sur une ligne (cybersécurité)', all(wraps), wraps)
        badge = page.eval_on_selector('#slide-4 .provisional', 'e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; }')
        check('mobile : étiquette Provisoire visible au chapitre 4', badge)
        page.screenshot(path=str(out / 'cybersecurite-chromium-mobile-094.png'))
        # curseur : réticule masqué au tactile, curseur système sur les champs (desktop)
        hidden = page.eval_on_selector('.cursor-outer', "e => getComputedStyle(e).display === 'none'")
        check('mobile : réticule masqué au tactile', hidden)
        # accueil (phase 05) : titre du hero sur 2 lignes à 390 px, sans réduction par fitTitles()
        page.goto(base)
        ready(page)
        page.evaluate('window.__glassSite.snap(0)')
        page.wait_for_timeout(1500)
        hero = page.evaluate("""() => { const t = document.querySelector('#slide-1 .slide-title');
            const a = document.querySelector('#slide-2 .slide-title');
            const inner = [...t.querySelectorAll('.line-inner')].map(l => { const r = document.createRange();
                r.selectNodeContents(l); const b = r.getBoundingClientRect(); return [b.left, b.right]; });
            return { lines: t.querySelectorAll('.line').length, text: t.textContent.trim(),
                     size: parseFloat(getComputedStyle(t).fontSize), ref: parseFloat(getComputedStyle(a).fontSize),
                     fits: inner.every(([l, r]) => l >= 0 && r <= innerWidth) }; }""")
        check('accueil 390 px : titre « Bâtir l\'héritage / numérique africain » sur 2 lignes, taille pleine',
              hero['lines'] == 2 and hero['fits'] and hero['size'] >= hero['ref'] - 0.5
              and 'numérique africain' in hero['text'], hero)
        ctx.close()

        ctx = browser.new_context(viewport={'width': 1440, 'height': 900})
        page = ctx.new_page()
        page.goto(base)
        ready(page)
        page.evaluate('window.__glassSite.snapContact(1)')
        page.wait_for_timeout(1800)
        page.hover('#contact-form textarea')
        page.wait_for_timeout(600)              # fin de la transition d'opacité du réticule (0,3 s)
        state = page.evaluate("""() => ({ cursor: getComputedStyle(document.querySelector('#contact-form textarea')).cursor,
            reticle: getComputedStyle(document.querySelector('.cursor-outer')).opacity })""")
        check('desktop : curseur système sur les champs, réticule masqué', state['cursor'] == 'text' and state['reticle'] == '0', state)
        ctx.close()
        browser.close()

        # ---- sans WebGL 2 ----
        browser = p.chromium.launch(args=['--disable-webgl', '--disable-webgl2', '--disable-gpu'])
        ctx = browser.new_context(viewport={'width': 1440, 'height': 900})
        page = ctx.new_page()
        nolog = {'console': [], 'external': [], 'three': set()}
        watch(page, host, nolog)
        page.goto(base + 'kratos/')
        page.wait_for_selector('#loader', state='detached', timeout=3000)
        cls = page.evaluate('document.documentElement.className')
        page.wait_for_timeout(1500)
        readable = page.evaluate("""() => [...document.querySelectorAll('.slide')].every(s => !s.inert
            && getComputedStyle(s.querySelector('.slide-title .line-inner, .slide-title')).opacity === '1')""")
        fill(page)
        _, subject, _ = decode(page.evaluate('window.__glassSite.mailto()'))
        check('sans WebGL 2 : préchargeur fermé < 3 s, contenu lisible, formulaire OK',
              'no-webgl' in cls and readable and subject == KRATOS[0], {'class': cls, 'lisible': readable, 'objet': subject})
        page.screenshot(path=str(out / 'sans-webgl-kratos.png'), full_page=True)
        ctx.close()
        browser.close()

        # ---- filet des 6 s : Three.js bloqué, app.js ne démarre jamais ----
        browser = p.chromium.launch(args=LAUNCH_ARGS['chromium'])
        ctx = browser.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True)
        page = ctx.new_page()
        page.route('**/three.module.js*', lambda route: route.abort())
        page.goto(base)
        page.wait_for_timeout(4500)
        early = page.evaluate("document.documentElement.classList.contains('no-webgl')")
        page.wait_for_selector('#loader', state='detached', timeout=4000)
        page.wait_for_timeout(1500)             # fin des transitions d'apparition (1 s + 0,3 s)
        cls = page.evaluate('document.documentElement.className')
        readable = page.evaluate("""() => [...document.querySelectorAll('.slide')].every(s => !s.inert
            && getComputedStyle(s.querySelector('.slide-desc, .benefit, .figure')).opacity === '1')""")
        check('filet des 6 s : bascule sans 3D (pas avant 4,5 s), texte lisible',
              not early and 'no-webgl' in cls and readable, {'avant': early, 'class': cls, 'lisible': readable})
        page.screenshot(path=str(out / 'filet-6s-mobile.png'), full_page=True)
        ctx.close()
        browser.close()

    console = undocumented(log['console'])
    for where in log.get('where', []):
        print('   erreur de page :', where[:600])
    check('console : aucun message non documenté', not console, console or sorted(set(log['console'])))
    check('aucune requête externe', not log['external'], log['external'])
    check('une seule URL de Three.js sur toutes les pages', len(log['three']) == 1, sorted(log['three']))
    (out / 'parcours-rapport.json').write_text(json.dumps(results, ensure_ascii=False, indent=2, default=list), encoding='utf-8')
    failed = [r for r in results if not r['ok']]
    print(f'\n{len(results) - len(failed)}/{len(results)} vérifications réussies')
    return 1 if failed else 0


if __name__ == '__main__':
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main(sys.argv[1].rstrip('/') + '/', pathlib.Path(sys.argv[2])))
