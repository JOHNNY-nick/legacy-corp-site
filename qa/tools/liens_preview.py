"""Contrôle d'un site de prévisualisation servi (outil de dev) : chaque lien et ressource interne
répond 200 ; noindex (balise et en-tête X-Robots-Tag), robots.txt en Disallow et bandeau présents ;
cookies et stockage vides après la visite.

    python qa/tools/liens_preview.py https://legacycorp.vercel.app/

Règle 8 du CLAUDE.md (depuis le 2026-11-30) : un **lien sortant** (`<a href="https://…">`) est
autorisé s'il porte rel="noopener" et pas de target ; il est listé, pas compté comme échec. Une
**ressource** externe chargée (src, <link href>) reste un échec. Phase 10b : pages Boutique,
Livraison, Vision et légales ajoutées ; en-tête X-Robots-Tag (hosting/vercel/vercel.json) vérifié.
"""
from __future__ import annotations

import sys
import urllib.request
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
BASE = sys.argv[1]
PAGES = ['', 'qui-sommes-nous/', 'clean-slate/', 'kratos/', 'lyrics-vocab/', 'cybersecurite/', 'sur-mesure/',
         'vision/', 'faq/', 'boutique/', 'livraison/', 'mentions-legales/', 'confidentialite/',
         'boutique/panier/', 'boutique/paiement-demo/', 'boutique/succes/', 'conditions/',
         'lyrics-vocab/telechargement-android/', 'lyrics-vocab/telechargement-windows/', 'clean-slate/telechargement/']


class Links(HTMLParser):
    def __init__(self):
        super().__init__(); self.anchors = []; self.resources = []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'a' and a.get('href'):
            self.anchors.append((a['href'], a.get('rel') or '', a.get('target')))
        elif tag == 'link' and a.get('href') and a.get('rel') == 'canonical':
            pass                                  # adresse déclarée, jamais téléchargée
        else:
            for key in ('href', 'src'):
                if a.get(key):
                    self.resources.append(a[key])


def fetch(url):
    try:
        with urllib.request.urlopen(url) as r:
            return r.status, r.headers, r.read()
    except Exception as e:                       # 404 et autres
        return getattr(e, 'code', str(e)), {}, b''


bad, outbound, checked = [], set(), set()
host = urlparse(BASE).netloc
for page in PAGES:
    url = urljoin(BASE, page)
    code, headers, body = fetch(url)
    if code != 200:
        bad.append(f'{url} : {code}'); continue
    html = body.decode('utf-8')
    if 'content="noindex, nofollow"' not in html or 'class="preview-banner"' not in html:
        bad.append(f'{url} : noindex ou bandeau absent')
    if 'noindex' not in (headers.get('X-Robots-Tag') or ''):
        bad.append(f'{url} : en-tête X-Robots-Tag absent')
    p = Links(); p.feed(html)
    targets = []
    for link, rel, target in p.anchors:
        if link.startswith(('#', 'mailto:')):
            continue
        absolute = urljoin(url, link).split('#')[0]
        if urlparse(absolute).netloc != host:
            if 'noopener' not in rel.split() or target:
                bad.append(f'{url} → lien sortant sans noopener ou avec target : {absolute}')
            outbound.add(absolute); continue
        targets.append((link, absolute))
    for link in p.resources:
        absolute = urljoin(url, link).split('#')[0]
        if urlparse(absolute).scheme in ('http', 'https') and urlparse(absolute).netloc != host:
            bad.append(f'{url} → ressource externe chargée : {absolute}'); continue
        targets.append((link, absolute))
    for link, absolute in targets:
        if absolute not in checked:
            checked.add(absolute)
            status = fetch(absolute)[0]
            if status != 200:
                bad.append(f'{url} → {link} : {status}')
robots = fetch(urljoin(BASE, 'robots.txt'))[2].decode()
if 'Disallow: /' not in robots:
    bad.append('robots.txt n\'interdit pas tout')
with sync_playwright() as pw:
    b = pw.chromium.launch(args=['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'])
    ctx = b.new_context()
    pg = ctx.new_page()
    api_calls = []                                 # 2026-12-02 : aucune API sur la prévisualisation
    pg.on('request', lambda r: api_calls.append(r.url) if urlparse(r.url).path.startswith('/api') else None)
    for page in PAGES:
        pg.goto(urljoin(BASE, page)); pg.wait_for_timeout(1500)
        pg.evaluate('window.__glassSite && window.__glassSite.snapContact && window.__glassSite.snapContact(1)')
        pg.wait_for_timeout(500)
    store = pg.evaluate('({cookie: document.cookie, local: localStorage.length, session: sessionStorage.length})')
    if api_calls:
        bad.append(f'appels à /api depuis la prévisualisation : {api_calls[:3]}')
    if 'boutique.js' in fetch(urljoin(BASE, 'boutique/'))[2].decode('utf-8'):
        bad.append('boutique.js chargé par la Boutique de la prévisualisation')
    # 2026-12-03 : les pages de téléchargement de Lyrics & Vocab lancent le fichier depuis GitHub (release),
    # qui pose ses propres cookies sur github.com : relevés à part ; le site, lui, ne doit en poser aucun
    own = [c for c in ctx.cookies() if host.endswith(c['domain'].lstrip('.'))]
    others = sorted({c['domain'].lstrip('.') for c in ctx.cookies()} - {c['domain'].lstrip('.') for c in own})
    if others:
        print(f'information : cookies posés par d\'autres domaines au téléchargement : {others}')
    if own or store['cookie'] or store['local'] or store['session']:
        bad.append(f'cookies ou stockage non vides : {own} {store}')
    b.close()
print(f'{len(checked)} URL internes vérifiées, {len(outbound)} liens sortants (noopener, même onglet), cookies {store}')
print('\n'.join(bad) if bad else f'OK : aucun lien cassé, noindex (balise et en-tête) + bandeau sur les {len(PAGES)} pages, '
      'robots Disallow, aucune ressource externe, aucun cookie ni stockage')
sys.exit(1 if bad else 0)
