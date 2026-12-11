"""Images fixes de l'objet en verre de chaque page 3D (phase 10, outil de dev uniquement).

    python qa/tools/images_objets.py http://127.0.0.1:5180/ [--pages accueil,kratos]

Vrai GPU (Playwright, Chromium), 1440 × 900 en définition ×2, objet au repos à 0 % du
défilement (forme d'ouverture entière). Le texte, l'en-tête et le curseur sont masqués ; le
rectangle de l'objet vient du crochet de QA `window.__glassSite.objectRect()`. La capture est
recadrée sur l'objet (marge 14 %) et son bord fondu par un masque elliptique, pour se poser
sur le fond CSS de la page sans cadre visible.

Sorties, versionnées dans brand/repli/ (le build les copie, il n'exécute pas Playwright) :
- <page>.webp : image du repli sans WebGL (largeur 720 px max, alpha, ≤ 60 Ko visé) ;
- <page>-capture.png : pleine définition, reprise pour l'image de partage (Open Graph).
"""
from __future__ import annotations

import argparse
import io
import pathlib
import sys

from PIL import Image, ImageDraw, ImageFilter
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from captures import LAUNCH_ARGS  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / 'brand/repli'
PAGES = {'accueil': '', 'kratos': 'kratos/', 'clean-slate': 'clean-slate/', 'lyrics-vocab': 'lyrics-vocab/',
         'cybersecurite': 'cybersecurite/', 'sur-mesure': 'sur-mesure/'}
HIDE = ('.cinematic-container, .main-header, .story-progress, .header-progress, .grid-horizontal-line, '
        '.cursor-trail, .cursor-inner, .cursor-outer, .cursor-label, .preview-banner, .contact, '
        '.mobile-menu, footer { visibility: hidden !important; }')
MARGIN = 0.14
WEBP_WIDTH = 720


def soft_mask(size: tuple[int, int]) -> Image.Image:
    """Ellipse pleine au centre, fondu vers le bord (le fond CSS prend le relais)."""
    w, h = size
    mask = Image.new('L', size, 0)
    inset_x, inset_y = int(w * 0.10), int(h * 0.10)
    ImageDraw.Draw(mask).ellipse((inset_x, inset_y, w - inset_x, h - inset_y), fill=255)
    return mask.filter(ImageFilter.GaussianBlur(min(w, h) * 0.08))


def capture(page, url: str) -> Image.Image:
    page.goto(url)
    page.wait_for_function('window.__glassSite && window.__glassSite.pieces.length > 0', timeout=60000)
    page.wait_for_selector('#loader', state='detached', timeout=20000)
    page.add_style_tag(content='html { scroll-snap-type: none !important; }' + HIDE)
    page.mouse.move(720, 450)                       # pointeur au centre : pas d'inclinaison
    page.evaluate('window.__glassSite.snap(0)')
    page.wait_for_timeout(2600)                     # repos : pleine définition
    rect = page.evaluate('window.__glassSite.objectRect()')
    shot = Image.open(io.BytesIO(page.screenshot())).convert('RGB')
    scale = shot.width / 1440
    mx, my = rect['width'] * MARGIN, rect['height'] * MARGIN
    box = (max(0, int((rect['x'] - mx) * scale)), max(0, int((rect['y'] - my) * scale)),
           min(shot.width, int((rect['x'] + rect['width'] + mx) * scale)),
           min(shot.height, int((rect['y'] + rect['height'] + my) * scale)))
    crop = shot.crop(box).convert('RGBA')
    crop.putalpha(soft_mask(crop.size))
    return crop


def main() -> int:
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser()
    ap.add_argument('url')
    ap.add_argument('--pages', default=','.join(PAGES))
    a = ap.parse_args()
    base = a.url if a.url.endswith('/') else a.url + '/'
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(args=LAUNCH_ARGS['chromium'])
        ctx = browser.new_context(viewport={'width': 1440, 'height': 900}, device_scale_factor=2)
        page = ctx.new_page()
        for name in a.pages.split(','):
            image = capture(page, base + PAGES[name])
            image.save(OUT / f'{name}-capture.png', optimize=True)
            small = image
            if small.width > WEBP_WIDTH:
                small = small.resize((WEBP_WIDTH, round(small.height * WEBP_WIDTH / small.width)), Image.LANCZOS)
            small.save(OUT / f'{name}.webp', 'WEBP', quality=80, method=6)
            print(f'{name:14} {image.width}×{image.height} → {name}.webp {small.width}×{small.height} '
                  f'{(OUT / f"{name}.webp").stat().st_size / 1000:.1f} Ko')
        browser.close()
    return 0


if __name__ == '__main__':
    sys.exit(main())
