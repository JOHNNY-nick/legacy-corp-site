"""Contrôle des pages éditoriales (2026-12-01, outil de dev uniquement).

    python qa/tools/controle_editorial.py http://127.0.0.1:5180 qa/captures/09vision

Vision (mise en page « manifeste ») en desktop (1440 × 900), tablette (1024 × 768) et mobile
(390 × 844) : captures à 0, 34, 62, 94 % du défilement et au contact, animations actives ;
pleine page sous prefers-reduced-motion avec mesure du contraste de chaque bloc de texte sur
le fond réel (95e centile du fond rendu sans le texte ; texte en dégradé mesuré sur l'or,
l'orange et le rose). Poids transféré, console, requêtes vers un autre hôte.
Toutes les pages éditoriales (Vision, FAQ, Qui sommes-nous, pages légales) en mobile : menu
<details> ouvert (capture), puis clavier : Tab jusqu'au bouton, Entrée ouvre, Tab entre dans
le menu, Maj+Tab puis Entrée ferme ; au-delà de 1000 px, le menu disparaît.
"""
import io
import json
import pathlib
import sys
from urllib.parse import urlparse

from PIL import Image
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from captures import LAUNCH_ARGS  # noqa: E402
from wcag import lum, parse_color, ratio_rgb as ratio, required  # noqa: E402  (formule unique, phase 10)

FORMATS = {'desktop': (1440, 900), 'tablette': (1024, 768), 'mobile': (390, 844)}
STOPS = (0, 34, 62, 94)
MENU_PAGES = ('vision', 'faq', 'boutique', 'boutique/panier', 'conditions', 'livraison', 'qui-sommes-nous', 'mentions-legales', 'confidentialite')
# Phase 10 : contraste de chaque page éditoriale (pleine page, mouvement réduit), 3 formats
CONTRAST_PAGES = ('clean-slate/telechargement', 'lyrics-vocab/telechargement-android', 'lyrics-vocab/telechargement-windows', 'faq', 'boutique', 'boutique/panier', 'boutique/paiement-demo', 'boutique/succes', 'conditions', 'livraison', 'qui-sommes-nous', 'mentions-legales', 'confidentialite')
GRAD_STOPS = ((255, 178, 28), (255, 122, 26), (240, 96, 156))    # or, orange, rose de la palette Aube

COLLECT = r'''() => {
  const out = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_ELEMENT);
  for (let el = walker.currentNode; el; el = walker.nextNode()) {
    if (el.closest('[aria-hidden="true"], .loader, script, style, .ed-menu-panel')) continue;
    const own = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
    if (!own) continue;
    const cs = getComputedStyle(el);
    if (cs.visibility === 'hidden' || cs.display === 'none' || parseFloat(cs.opacity) < 0.05) continue;
    const b = el.getBoundingClientRect();
    // zone du texte seul : sans bordure ni marge intérieure (la bordure claire d'un bouton n'est pas le fond)
    const px = k => parseFloat(cs[k]) || 0;
    const r = { left: b.left + px('borderLeftWidth') + px('paddingLeft'), top: b.top + px('borderTopWidth') + px('paddingTop'),
                width: b.width - px('borderLeftWidth') - px('paddingLeft') - px('borderRightWidth') - px('paddingRight'),
                height: b.height - px('borderTopWidth') - px('paddingTop') - px('borderBottomWidth') - px('paddingBottom') };
    if (r.width < 2 || r.height < 2) continue;
    const clip = (cs.webkitBackgroundClip || cs.backgroundClip || '').includes('text');
    out.push({ text: el.textContent.trim().slice(0, 40), x: r.left + scrollX, y: r.top + scrollY, w: r.width, h: r.height,
               color: cs.color, size: parseFloat(cs.fontSize), weight: parseInt(cs.fontWeight), grad: clip });
  }
  return out;
}'''
HIDE_TEXT = ('* { color: transparent !important; -webkit-text-fill-color: transparent !important; text-shadow: none !important; '
             '-webkit-text-stroke: 0 !important; caret-color: transparent !important; text-decoration-color: transparent !important; } '
             '.grad, .mf-54 dt, .mf-formats li { background-image: none !important; } '
             '.soon, .provisional, .share-list a, .vz-mail { border-color: transparent !important; }')


def contrast(page, out_png: pathlib.Path):
    blocks = page.evaluate(COLLECT)
    shot = Image.open(io.BytesIO(page.screenshot(full_page=True))).convert('RGB')
    style = page.add_style_tag(content=HIDE_TEXT)
    page.wait_for_timeout(300)
    bg = Image.open(io.BytesIO(page.screenshot(full_page=True))).convert('RGB')
    page.evaluate('el => el.remove()', style)
    shot.save(out_png)
    worst, fails = None, []
    for blk in blocks:
        box = (int(blk['x']), int(blk['y']), int(blk['x'] + blk['w']), int(blk['y'] + blk['h']))
        box = (max(0, box[0]), max(0, box[1]), min(bg.width, box[2]), min(bg.height, box[3]))
        if box[2] - box[0] < 2 or box[3] - box[1] < 2:
            continue
        px = sorted(bg.crop(box).getdata(), key=lum)
        p95 = px[int(len(px) * 0.95) - 1]
        if blk['grad']:
            colors = GRAD_STOPS
        else:
            rgb, a = parse_color(blk['color'])
            colors = [tuple(round(c * a + p * (1 - a)) for c, p in zip(rgb, p95))]
        value = min(ratio(c, p95) for c in colors)
        need = required(blk['size'], blk['weight'])
        item = {'text': blk['text'], 'ratio': round(value, 2), 'need': need}
        if worst is None or value / need < worst['ratio'] / worst['need']:
            worst = item
        if value < need:
            fails.append(item)
    return worst, fails, len(blocks)


def open_page(browser, url, w, h, **kw):
    ctx = browser.new_context(viewport={'width': w, 'height': h}, **kw)
    page = ctx.new_page()
    console = []
    page.on('console', lambda m: console.append(f'{m.type}: {m.text}') if m.type in ('error', 'warning') else None)
    page.on('pageerror', lambda e: console.append(f'pageerror: {e}'))
    return ctx, page, console


def loaded(page, url):
    page.goto(url, wait_until='networkidle')
    page.wait_for_function('!document.body.classList.contains("is-loading")', timeout=15000)


def menu_check(browser, url, out: pathlib.Path, name: str) -> dict:
    ctx, page, console = open_page(browser, url, 390, 844)
    loaded(page, url)
    page.wait_for_timeout(500)
    visible = page.evaluate('getComputedStyle(document.querySelector(".ed-menu")).display !== "none"')
    page.click('.ed-menu > summary')
    page.wait_for_timeout(600)
    page.screenshot(path=str(out / f'{name}-mobile-menu.png'))
    loaded(page, url)                                  # focus remis au début du document
    reached = False
    for _ in range(12):
        page.keyboard.press('Tab')
        if page.evaluate('document.activeElement.matches(".ed-menu > summary")'):
            reached = True
            break
    page.keyboard.press('Enter')
    opened = page.evaluate('document.querySelector(".ed-menu").open')
    page.keyboard.press('Tab')
    in_menu = page.evaluate('!!document.activeElement.closest(".ed-menu-panel")')
    page.keyboard.press('Shift+Tab')
    page.keyboard.press('Enter')
    closed = not page.evaluate('document.querySelector(".ed-menu").open')
    page.set_viewport_size({'width': 1440, 'height': 900})
    page.wait_for_timeout(200)
    desktop = page.evaluate('getComputedStyle(document.querySelector(".ed-menu")).display === "none" '
                            '&& getComputedStyle(document.querySelector(".header-nav")).display !== "none"')
    ctx.close()
    return {'bouton_visible': visible, 'atteint': reached, 'ouvre': opened, 'tab_dans_menu': in_menu,
            'ferme': closed, 'cache_en_desktop': desktop, 'console': console}


def main() -> int:
    sys.stdout.reconfigure(encoding='utf-8')
    base, out = sys.argv[1].rstrip('/'), pathlib.Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    host = urlparse(base).netloc
    report, failed = {}, False
    with sync_playwright() as p:
        browser = p.chromium.launch(args=LAUNCH_ARGS['chromium'])
        url = f'{base}/vision/'
        for fmt, (w, h) in FORMATS.items():
            name = f'vision-{fmt}'
            ctx, page, console = open_page(browser, url, w, h)
            external, weight = [], {}

            def on_response(resp):
                if urlparse(resp.url).netloc not in (host, ''):
                    external.append(resp.url)
                    return
                try:
                    weight[resp.url] = len(resp.body())
                except Exception:
                    pass
            page.on('response', on_response)
            loaded(page, url)
            page.wait_for_timeout(1600)
            height = page.evaluate('document.documentElement.scrollHeight - innerHeight')
            for stop in STOPS:
                page.evaluate(f'window.scrollTo(0, {height} * {stop} / 100)')
                page.wait_for_timeout(900)
                page.screenshot(path=str(out / f'{name}-{stop:03d}.png'))
            page.evaluate('document.getElementById("contact").scrollIntoView({block: "center"})')
            page.wait_for_timeout(900)
            page.screenshot(path=str(out / f'{name}-contact.png'))
            ctx.close()
            ctx, page, console_rm = open_page(browser, url, w, h, reduced_motion='reduce')
            loaded(page, url)
            page.wait_for_timeout(800)
            worst, fails, count = contrast(page, out / f'{name}-pleine.png')
            if worst is None:                              # aucun bloc mesuré : écart, pas de plantage
                worst = {'text': 'aucun bloc de texte mesuré', 'ratio': 0, 'need': 4.5}
                fails = [worst]
            ctx.close()
            facts = {'console': console + console_rm, 'external': external,
                     'poids_ko': round(sum(weight.values()) / 1024), 'fichiers': len(weight),
                     'contraste_pire': worst, 'contraste_echecs': fails, 'blocs': count}
            ok = not facts['console'] and not external and not fails
            failed |= not ok
            report[name] = facts
            print(f'{name:<16} {"OK" if ok else "ÉCART"}  poids {facts["poids_ko"]} Ko ({len(weight)} fichiers), '
                  f'console {len(facts["console"])}, externes {len(external)}, contraste pire {worst["ratio"]}:1 '
                  f'(seuil {worst["need"]}) « {worst["text"]} », échecs {len(fails)}')
        for slug in CONTRAST_PAGES:
            for fmt, (w, h) in FORMATS.items():
                name = f'{slug.replace("/", "-")}-{fmt}'   # pages en sous-dossier (boutique/panier)
                ctx, page, console = open_page(browser, f'{base}/{slug}/', w, h, reduced_motion='reduce')
                loaded(page, f'{base}/{slug}/')
                page.wait_for_timeout(800)
                worst, fails, count = contrast(page, out / f'{name}-pleine.png')
                worst = worst or {'text': 'aucun bloc de texte mesuré', 'ratio': 0, 'need': 4.5}
                ctx.close()
                ok = not fails and not console
                failed |= not ok
                report[name] = {'console': console, 'contraste_pire': worst, 'contraste_echecs': fails, 'blocs': count}
                print(f'{name:<28} {"OK" if ok else "ÉCART"}  contraste pire {worst["ratio"]}:1 '
                      f'(seuil {worst["need"]}) « {worst["text"]} », échecs {len(fails)}, console {len(console)}')
        for slug in MENU_PAGES:
            facts = menu_check(browser, f'{base}/{slug}/', out, slug.replace('/', '-'))
            ok = all(v for k, v in facts.items() if k != 'console') and not facts['console']
            failed |= not ok
            report[f'menu-{slug}'] = facts
            print(f'menu {slug:<17} {"OK" if ok else "ÉCART"}  {facts}')
        browser.close()
    (out / 'rapport.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
