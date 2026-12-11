"""Bande de captures pleine largeur du chapitre 4 (2026-12-02, outil de dev uniquement).

    python qa/tools/bande_qa.py http://127.0.0.1:5180/ --out qa/captures/10e/bande

Kratos, Clean Slate, Lyrics & Vocab en desktop (1440 × 900), tablette (1024 × 768) et mobile
(390 × 844, tactile), vrai GPU. Au chapitre 4 :
- nombre de captures visibles en entier ou en partie (desktop ≈ 2,5 ; tablette ≈ 1,5 ; mobile 1 et
  l'aperçu de la suivante) ;
- flèches visibles ; « précédent » désactivé au début ; « suivant » fait avancer la bande d'une capture ;
- clavier : Tab jusqu'à la flèche suivante, Entrée avance ; focus sur la bande, flèche droite la fait défiler ;
- molette verticale au-dessus de la bande : la page passe au contact (la bande ne retient pas la molette) ;
- mobile : glisser horizontal au doigt (événements tactiles) fait défiler la bande, la page reste au chapitre 4 ;
- clic sur une capture : la visionneuse s'ouvre, se ferme au clic dans le vide ;
- Kratos : étiquettes « Provisoire » et mention de maquette visibles sous chaque capture.
Console sans erreur. Code de sortie 1 au moindre écart.
"""
from __future__ import annotations

import argparse
import pathlib
import sys

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from captures import LAUNCH_ARGS  # noqa: E402

PAGES = ('kratos', 'clean-slate', 'lyrics-vocab')
FORMATS = {'desktop': ((1440, 900), (2.2, 2.9)), 'tablette': ((1024, 768), (1.3, 1.8)), 'mobile': ((390, 844), (1.05, 1.4))}
results: list[tuple[str, bool, str]] = []


def check(label: str, ok: bool, detail='') -> None:
    results.append((label, bool(ok), str(detail)))
    print(('OK    ' if ok else 'ÉCHEC ') + label + ('' if ok else f'  → {detail}'))


def ready(page) -> None:
    page.wait_for_function('window.__glassSite && window.__glassSite.pieces.length > 0', timeout=60000)
    page.wait_for_selector('#loader', state='detached', timeout=20000)


VISIBLE = """() => { const t = document.querySelector('#slide-4 .gallery-track').getBoundingClientRect();
  let sum = 0; for (const li of document.querySelectorAll('#slide-4 .gallery-item')) {
    const r = li.getBoundingClientRect(); const w = Math.max(0, Math.min(r.right, innerWidth) - Math.max(r.left, 0));
    sum += w / r.width; } return Math.round(sum * 100) / 100; }"""


def main(base: str, out: pathlib.Path) -> int:
    out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(args=LAUNCH_ARGS['chromium'])
        for slug in PAGES:
            for name, ((w, h), (low, high)) in FORMATS.items():
                mobile = name == 'mobile'
                ctx = browser.new_context(viewport={'width': w, 'height': h}, has_touch=mobile, is_mobile=mobile)
                page = ctx.new_page()
                errors = []
                page.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
                page.on('pageerror', lambda e: errors.append((e.stack or str(e))[:600]))
                page.goto(base + slug + '/')
                ready(page)
                page.evaluate('window.__glassSite.snap(0.94)')
                page.wait_for_timeout(2600)
                tag = f'{slug} {name}'
                seen = page.evaluate(VISIBLE)
                check(f'{tag} : captures visibles ≈ {low}–{high}', low <= seen <= high, seen)
                prev_b, next_b = '#slide-4 .captures-prev', '#slide-4 .captures-next'
                check(f'{tag} : flèches visibles', page.is_visible(prev_b) and page.is_visible(next_b))
                page.screenshot(path=str(out / f'{slug}-{name}-debut.png'))
                # défilement automatique (2026-12-02) : une capture toutes les 4 s, puis Pause l'arrête
                before = page.eval_on_selector('#slide-4 .gallery-track', 'e => e.scrollLeft')
                page.wait_for_timeout(4700)
                after = page.eval_on_selector('#slide-4 .gallery-track', 'e => e.scrollLeft')
                check(f'{tag} : défilement automatique (une capture en 4 s)', after > before + 20, f'{before} → {after}')
                page.click('#slide-4 .captures-auto')
                pressed = page.get_attribute('#slide-4 .captures-auto', 'aria-pressed')
                page.mouse.move(5, 5)
                held = page.eval_on_selector('#slide-4 .gallery-track', 'e => e.scrollLeft')
                page.wait_for_timeout(4700)
                check(f'{tag} : « Pause » arrête le défilement automatique (aria-pressed)', pressed == 'true'
                      and page.eval_on_selector('#slide-4 .gallery-track', 'e => e.scrollLeft') == held
                      and page.inner_text('#slide-4 .captures-auto') == 'Lecture', pressed)
                page.eval_on_selector('#slide-4 .gallery-track', 'e => e.scrollTo({ left: 0, behavior: "instant" })')
                page.wait_for_timeout(500)
                check(f'{tag} : « précédent » désactivé au début de la bande', page.is_disabled(prev_b))
                start = page.eval_on_selector('#slide-4 .gallery-track', 'e => e.scrollLeft')
                page.click(next_b)
                page.wait_for_timeout(900)
                moved = page.eval_on_selector('#slide-4 .gallery-track', 'e => e.scrollLeft')
                step = page.eval_on_selector('#slide-4 .gallery-item', 'e => e.getBoundingClientRect().width')
                check(f'{tag} : « suivant » avance d\'une capture', abs((moved - start) - step) < step * 0.25 + 30,
                      f'{start} → {moved} (pas {step:.0f})')
                check(f'{tag} : « précédent » actif après défilement', not page.is_disabled(prev_b))
                page.screenshot(path=str(out / f'{slug}-{name}-suivant.png'))
                if not mobile:
                    page.focus(next_b)
                    before = moved
                    page.keyboard.press('Enter')
                    page.wait_for_timeout(900)
                    after = page.eval_on_selector('#slide-4 .gallery-track', 'e => e.scrollLeft')
                    check(f'{tag} : clavier, Entrée sur « suivant »', after > before + 20, f'{before} → {after}')
                    page.focus('#slide-4 .gallery-track')
                    before = after
                    page.keyboard.press('ArrowRight')
                    page.wait_for_timeout(900)
                    after = page.eval_on_selector('#slide-4 .gallery-track', 'e => e.scrollLeft')
                    at_end = page.is_disabled(next_b)
                    check(f'{tag} : clavier, flèche droite dans la bande', after > before + 5 or at_end, f'{before} → {after}')
                else:
                    box = page.eval_on_selector('#slide-4 .gallery-track', 'e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; }')
                    y = box[1] + box[3] * 0.4
                    before = page.eval_on_selector('#slide-4 .gallery-track', 'e => e.scrollLeft')
                    scroll_y = page.evaluate('scrollY')
                    cdp = ctx.new_cdp_session(page)
                    x0, x1 = box[0] + box[2] * 0.8, box[0] + box[2] * 0.2
                    cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x0, 'y': y}]})
                    for k in range(1, 11):
                        cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x0 + (x1 - x0) * k / 10, 'y': y}]})
                        page.wait_for_timeout(16)
                    cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
                    page.wait_for_timeout(1200)
                    after = page.eval_on_selector('#slide-4 .gallery-track', 'e => e.scrollLeft')
                    check(f'{tag} : glisser au doigt fait défiler la bande, la page reste au chapitre 4',
                          after > before + 20 and abs(page.evaluate('scrollY') - scroll_y) < 4, f'{before} → {after}')
                if slug == 'kratos':
                    notices = page.eval_on_selector_all('#slide-4 .captures-band-notice', 'els => els.length')
                    badges = page.eval_on_selector_all('#slide-4 .captures-band .provisional', 'els => els.length')
                    check(f'{tag} : Kratos, une mention de maquette et une étiquette « Provisoire » pour toute la bande (2026-12-02)', notices == 1 and badges == 1,
                          f'{notices} mentions, {badges} étiquettes')
                # visionneuse
                # une capture déjà visible : le défilement aimanté contrarie le scrollIntoView de Playwright
                visible = page.evaluate("""() => [...document.querySelectorAll('#slide-4 .gallery-frame')].findIndex(f => {
                    const r = f.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth; })""")
                page.locator('#slide-4 .gallery-frame').nth(max(visible, 0)).click()
                page.wait_for_timeout(700)
                opened = page.evaluate('document.querySelector("dialog.lightbox").open')
                page.mouse.click(6, h - 6)
                page.wait_for_timeout(400)
                closed = not page.evaluate('document.querySelector("dialog.lightbox").open')
                check(f'{tag} : visionneuse ouverte puis fermée au clic dans le vide', opened and closed, f'{opened} {closed}')
                # molette verticale au-dessus de la bande → contact
                if not mobile:
                    box = page.eval_on_selector('#slide-4 .gallery-track', 'e => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }')
                    page.mouse.move(*box)
                    contact_top = page.evaluate('document.getElementById("contact").offsetTop')
                    page.mouse.wheel(0, 120)
                    page.wait_for_timeout(1800)
                    y = page.evaluate('scrollY')
                    check(f'{tag} : molette verticale sur la bande → contact', abs(y - contact_top) < 6, f'{y} / {contact_top}')
                check(f'{tag} : console sans erreur', not errors, errors)
                ctx.close()
        browser.close()
    failed = [r for r in results if not r[1]]
    print(f'\n{len(results) - len(failed)}/{len(results)} vérifications réussies')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser()
    parser.add_argument('base')
    parser.add_argument('--out', default='qa/captures/10e/bande')
    args = parser.parse_args()
    sys.exit(main(args.base.rstrip('/') + '/', pathlib.Path(args.out)))
