"""Audit clavier et sémantique de toutes les pages (phase 10, outil de dev uniquement).

    python qa/tools/clavier.py http://127.0.0.1:5180/ --out qa/captures/phase-10/clavier

Pour chaque page et chaque format (1440×900, 1024×768, 390×844) :
- parcours au Tab (jusqu'à 80 pressions) : le 1er arrêt est le lien d'évitement ; chaque arrêt
  est visible à l'écran, a un nom accessible et un anneau de focus (outline ou box-shadow) ; pas
  de piège (le même élément 3 fois de suite) ; ordre relevé dans le rapport ;
- lien d'évitement : Entrée place le focus dans <main id="contenu"> ;
- menus : sur desktop, « Boutique » s'ouvre à l'Entrée et se ferme à Échap avec le focus rendu
  au bouton ; sous 1200 px, le bouton Menu s'ouvre au clavier (pages 3D : Échap ferme) ;
- sémantique : lang="fr", un seul <h1>, pas de saut de niveau de titre, canvas aria-hidden,
  images avec alt, champs de formulaire étiquetés, aria-current sur la page active.
Code de sortie 1 au moindre écart. Captures du premier focus visible (planche).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from captures import LAUNCH_ARGS  # noqa: E402

PAGES = ['', 'kratos/', 'clean-slate/', 'lyrics-vocab/', 'cybersecurite/', 'sur-mesure/', 'qui-sommes-nous/',
         'vision/', 'faq/', 'boutique/', 'livraison/', 'mentions-legales/', 'confidentialite/',
         'boutique/panier/', 'boutique/paiement-demo/', 'boutique/succes/', 'conditions/',
         'lyrics-vocab/telechargement-android/', 'lyrics-vocab/telechargement-windows/', 'clean-slate/telechargement/']   # parcours d'achat (2026-12-02)
FORMATS = {'desktop': (1440, 900), 'tablette': (1024, 768), 'mobile': (390, 844)}

ACTIVE = r"""() => {
  const el = document.activeElement;
  if (!el || el === document.body) return null;
  const cs = getComputedStyle(el), r = el.getBoundingClientRect();
  const name = (el.getAttribute('aria-label') || el.innerText || el.value || el.getAttribute('title')
                || (el.labels && el.labels[0] && el.labels[0].innerText) || el.getAttribute('placeholder') || '').trim();
  const ring = (cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) > 0) || (cs.boxShadow && cs.boxShadow !== 'none');
  const visible = r.width > 0 && r.height > 0 && r.bottom > 0 && r.top < innerHeight && r.right > 0 && r.left < innerWidth
                  && cs.visibility !== 'hidden' && parseFloat(cs.opacity) > 0.05;
  return { tag: el.tagName.toLowerCase(), id: el.id, cls: String(el.className).slice(0, 40), name: name.replace(/\s+/g, ' ').slice(0, 50),
           href: el.getAttribute('href'), ring, visible, key: el.tagName + '|' + el.id + '|' + (el.getAttribute('href') || '') + '|' + name.slice(0, 20) };
}"""

SEMANTICS = r"""() => {
  const out = [];
  if (document.documentElement.lang !== 'fr') out.push('lang ≠ fr');
  const h1 = document.querySelectorAll('h1');
  if (h1.length !== 1) out.push(`${h1.length} <h1>`);
  let prev = 0;
  for (const h of document.querySelectorAll('h1, h2, h3, h4, h5, h6')) {
    const level = Number(h.tagName[1]);
    if (prev && level > prev + 1) out.push(`saut de titre h${prev} → h${level} (« ${h.innerText.trim().slice(0, 30)} »)`);
    prev = level;
  }
  for (const c of document.querySelectorAll('canvas')) if (c.getAttribute('aria-hidden') !== 'true') out.push('canvas sans aria-hidden');
  for (const img of document.querySelectorAll('img')) if (!img.hasAttribute('alt')) out.push(`img sans alt : ${img.getAttribute('src')}`);
  for (const f of document.querySelectorAll('input, select, textarea')) {
    if (f.type === 'hidden') continue;
    if (!(f.labels && f.labels.length) && !f.getAttribute('aria-label') && !f.getAttribute('aria-labelledby')) out.push(`champ sans étiquette : ${f.name}`);
  }
  // page hors menu (remerciement de téléchargement, noindex) : pas d'entrée de menu à marquer
  const listed = !document.querySelector('meta[name="robots"][content*="noindex"]') || document.querySelector('.preview-banner');
  // page d'offre (logiciel, service) hors menu depuis le 2026-12-02 : « Boutique » marquée rubrique courante
  if (listed && !document.querySelector('[aria-current="page"], [aria-current="true"]')) out.push('aucun aria-current');
  if (!document.querySelector('a.skip-link[href="#contenu"]') || !document.getElementById('contenu')) out.push('lien d’évitement ou #contenu absent');
  return out;
}"""


def ready(page):
    # préchargeur terminé (pages 3D et éditoriales : la classe is-loading tombe à la fin)
    page.wait_for_function('!document.body.classList.contains("is-loading")', timeout=60000)
    page.wait_for_timeout(1200)


def tab_walk(page, shots: pathlib.Path, tag: str) -> dict:
    stops, problems, last, repeat = [], [], None, 0
    for i in range(80):
        page.keyboard.press('Tab')
        page.wait_for_timeout(120)
        a = page.evaluate(ACTIVE)
        if a is None:
            continue
        if i == 0 and 'skip-link' not in a['cls']:
            problems.append(f'1er arrêt : {a["tag"]} « {a["name"]} » (lien d’évitement attendu)')
        if i == 0:
            page.screenshot(path=str(shots / f'{tag}-focus-evitement.png'))
        if a['key'] == last:
            repeat += 1
            if repeat >= 2:
                problems.append(f'piège possible sur {a["tag"]} « {a["name"]} »')
                break
        else:
            repeat = 0
        if a['key'] in [s['key'] for s in stops] and len(stops) > 3:
            break                                     # retour au début : boucle complète
        last = a['key']
        stops.append(a)
        if not a['visible']:
            problems.append(f'focus hors écran ou invisible : {a["tag"]} « {a["name"]} »')
        if not a['name']:
            problems.append(f'sans nom accessible : {a["tag"]} .{a["cls"]}')
        if not a['ring']:
            problems.append(f'anneau de focus absent : {a["tag"]} « {a["name"]} »')
    return {'arrets': [{k: s[k] for k in ('tag', 'name', 'href')} for s in stops], 'problemes': problems}


def skip_check(page) -> list[str]:
    page.keyboard.press('Tab')
    page.keyboard.press('Enter')
    page.wait_for_timeout(300)
    ok = page.evaluate('!!document.activeElement.closest("#contenu")')
    return [] if ok else ['Entrée sur le lien d’évitement ne mène pas dans #contenu']


def menu_check(page, width: int) -> list[str]:
    problems = []
    if width > 1200:
        btn = page.locator('.nav-group-btn').first
        if btn.count():
            btn.focus()
            page.keyboard.press('Enter')
            page.wait_for_timeout(250)
            if btn.get_attribute('aria-expanded') != 'true':
                problems.append('« Boutique » ne s’ouvre pas à l’Entrée')
            page.keyboard.press('Escape')
            page.wait_for_timeout(250)
            if btn.get_attribute('aria-expanded') != 'false' or not page.evaluate('document.activeElement.matches(".nav-group-btn")'):
                problems.append('Échap ne ferme pas « Boutique » ou ne rend pas le focus')
    else:
        editorial = page.evaluate('document.documentElement.classList.contains("page-editorial")')
        target = page.locator('.ed-menu > summary' if editorial else '.menu-btn').first
        if not target.count() or not target.is_visible():
            problems.append('bouton Menu absent ou invisible sous 1200 px')
            return problems
        target.focus()
        page.keyboard.press('Enter')
        page.wait_for_timeout(400)
        opened = page.evaluate('document.querySelector(".ed-menu")?.open' if editorial
                               else 'document.querySelector(".menu-btn").getAttribute("aria-expanded") === "true"')
        if not opened:
            problems.append('le menu ne s’ouvre pas au clavier')
        if not editorial:
            page.keyboard.press('Escape')
            page.wait_for_timeout(300)
            if page.evaluate('document.querySelector(".menu-btn").getAttribute("aria-expanded")') != 'false':
                problems.append('Échap ne ferme pas le menu')
    return problems


def main() -> int:
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser()
    ap.add_argument('url')
    ap.add_argument('--out', default='qa/captures/phase-10/clavier')
    a = ap.parse_args()
    base = a.url if a.url.endswith('/') else a.url + '/'
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    report, failed = {}, False
    with sync_playwright() as p:
        browser = p.chromium.launch(args=LAUNCH_ARGS['chromium'])
        for path in PAGES:
            name = path.strip('/') or 'accueil'
            for fmt, (w, h) in FORMATS.items():
                mobile = w < 600
                ctx = browser.new_context(viewport={'width': w, 'height': h}, has_touch=mobile, is_mobile=mobile)
                page = ctx.new_page()
                console = []
                page.on('console', lambda m: console.append(f'{m.type}: {m.text}') if m.type == 'error' else None)
                page.goto(base + path)
                ready(page)
                semantics = page.evaluate(SEMANTICS)
                walk = tab_walk(page, out, f'{name}-{fmt}')
                page.goto(base + path)
                ready(page)
                skip = skip_check(page)
                page.goto(base + path)
                ready(page)
                menus = menu_check(page, w)
                ctx.close()
                problems = semantics + walk['problemes'] + skip + menus + console
                failed |= bool(problems)
                report[f'{name}-{fmt}'] = {'arrets': walk['arrets'], 'problemes': problems}
                print(f'{name:18} {fmt:9} {len(walk["arrets"]):3} arrêts  '
                      + ('OK' if not problems else 'ÉCARTS : ' + ' | '.join(dict.fromkeys(problems))))
        browser.close()
    (out / 'rapport.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
