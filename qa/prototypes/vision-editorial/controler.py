"""Contrôle des prototypes Vision éditoriale (outil de dev uniquement).

    python qa/prototypes/vision-editorial/controler.py http://127.0.0.1:5180 qa/captures/vision-editorial a b c

Pour chaque direction, en desktop (1440 × 900) et mobile (390 × 844) :
- captures au défilement (0, 25, 50, 75, 100 % de la hauteur), animations actives ;
- capture pleine page avec prefers-reduced-motion (tout visible, rien ne bouge) ;
- mobile : menu <details> ouvert, puis test clavier (Tab jusqu'au bouton, Entrée ouvre, Entrée ferme) ;
- console, requêtes vers un autre hôte, poids réellement transféré (HTML, CSS, polices, image) ;
- contraste de chaque bloc de texte visible sur le fond réel (fond rendu sans le texte, 95ᵉ
  centile), texte en dégradé mesuré sur sa couleur la plus sombre. Seuil 4,5:1 (3:1 en grand).
"""
import io
import json
import pathlib
import sys
from urllib.parse import urlparse

from PIL import Image
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
from captures import LAUNCH_ARGS  # noqa: E402

FORMATS = {'desktop': (1440, 900), 'mobile': (390, 844)}
STOPS = (0, 25, 50, 75, 100)
GRAD_STOPS = ((255, 178, 28), (255, 122, 26), (240, 96, 156))    # or, orange, rose de la palette Aube

COLLECT = r'''() => {
  const out = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_ELEMENT);
  for (let el = walker.currentNode; el; el = walker.nextNode()) {
    if (el.closest('[aria-hidden="true"], .loader, script, style, .c-formats-sr, .ed-menu-panel')) continue;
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
             '-webkit-text-stroke: 0 !important; caret-color: transparent !important; } '
             '.grad, .a-54 dt, .c-54 dt, .c-track span, .a-formats li { background-image: none !important; } '
             '.soon, .provisional, .share-list a, .vz-mail { border-color: transparent !important; }')


def lum(rgb):
    def ch(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb[:3]
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def ratio(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def parse_rgba(s):
    nums = [float(x) for x in s[s.index('(') + 1:s.index(')')].replace('/', ',').split(',') if x.strip()]
    return nums + [1.0] * (4 - len(nums))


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
            r, g, b, a = parse_rgba(blk['color'])
            colors = [tuple(round(c * a + p * (1 - a)) for c, p in zip((r, g, b), p95))]
        value = min(ratio(c, p95) for c in colors)
        large = blk['size'] >= 24 or (blk['size'] >= 18.66 and blk['weight'] >= 700)
        need = 3.0 if large else 4.5
        item = {'text': blk['text'], 'ratio': round(value, 2), 'need': need}
        if worst is None or value / need < worst['ratio'] / worst['need']:
            worst = item
        if value < need:
            fails.append(item)
    return worst, fails, len(blocks)


def main() -> int:
    base, out = sys.argv[1].rstrip('/'), pathlib.Path(sys.argv[2])
    keys = sys.argv[3:]
    out.mkdir(parents=True, exist_ok=True)
    host = urlparse(base).netloc
    report, failed = {}, False
    with sync_playwright() as p:
        browser = p.chromium.launch(args=LAUNCH_ARGS['chromium'])
        for key in keys:
            url = f'{base}/test-vision-{key}/'
            for fmt, (w, h) in FORMATS.items():
                name = f'{key}-{fmt}'
                ctx = browser.new_context(viewport={'width': w, 'height': h})
                page = ctx.new_page()
                console, external, weight = [], [], {}
                page.on('console', lambda m: console.append(f'{m.type}: {m.text}'))
                page.on('pageerror', lambda e: console.append(f'pageerror: {e}'))

                def on_response(resp):
                    if urlparse(resp.url).netloc not in (host, ''):
                        external.append(resp.url)
                        return
                    try:
                        weight[resp.url] = len(resp.body())
                    except Exception:
                        pass
                page.on('response', on_response)
                page.goto(url, wait_until='networkidle')
                page.wait_for_function('!document.body.classList.contains("is-loading")', timeout=15000)
                page.wait_for_timeout(1600)
                height = page.evaluate('document.documentElement.scrollHeight - innerHeight')
                for stop in STOPS:
                    page.evaluate(f'window.scrollTo(0, {height} * {stop} / 100)')
                    page.wait_for_timeout(900)
                    page.screenshot(path=str(out / f'{name}-{stop:03d}.png'))
                facts = {'console': console, 'external': external}
                if fmt == 'mobile':
                    page.evaluate('window.scrollTo(0, 0)')
                    page.wait_for_timeout(400)
                    page.click('.ed-menu > summary')
                    page.wait_for_timeout(600)
                    page.screenshot(path=str(out / f'{name}-menu.png'))
                    page.click('.ed-menu > summary')
                    page.wait_for_timeout(300)
                    page.goto(url, wait_until='networkidle')          # focus remis au début du document
                    page.wait_for_timeout(1200)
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
                    facts['menu_clavier'] = {'atteint': reached, 'ouvre': opened, 'tab_dans_menu': in_menu, 'ferme': closed}
                ctx.close()
                # pleine page, mouvement réduit : tout est visible, contraste mesuré
                ctx = browser.new_context(viewport={'width': w, 'height': h}, reduced_motion='reduce')
                page = ctx.new_page()
                page.goto(url, wait_until='networkidle')
                page.wait_for_function('!document.body.classList.contains("is-loading")', timeout=15000)
                page.wait_for_timeout(800)
                worst, fails, count = contrast(page, out / f'{name}-pleine.png')
                ctx.close()
                facts.update(poids_ko=round(sum(weight.values()) / 1024), fichiers=len(weight),
                             contraste_pire=worst, contraste_echecs=fails, blocs=count)
                ok = not console and not external and not fails and all(facts.get('menu_clavier', {'x': True}).values())
                failed |= not ok
                report[name] = facts
                print(f'{name:<10} {"OK" if ok else "ÉCART"}  poids {facts["poids_ko"]} Ko ({len(weight)} fichiers), '
                      f'console {len(console)}, externes {len(external)}, contraste pire {worst["ratio"]}:1 '
                      f'(seuil {worst["need"]}) « {worst["text"]} », échecs {len(fails)}'
                      + (f', menu clavier {facts["menu_clavier"]}' if 'menu_clavier' in facts else ''))
        browser.close()
    (out / 'rapport.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
