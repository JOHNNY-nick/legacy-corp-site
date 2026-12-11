"""Image fixe du logo Legacy en verre, pré-rendue par le moteur (outil de dev uniquement).

    python qa/prototypes/vision-editorial/capture_logo_verre.py http://127.0.0.1:5180/ brand/legacy-verre.webp

Rend l'accueil à 0 % (1440 × 900, échelle 2), masque tout le HTML (header, textes, curseur,
progression) pour ne garder que le verre et son fond, recadre autour de l'objet et enregistre
en WebP (Pillow). Aucune scène 3D sur la page qui utilise cette image : c'est une photo.
"""
import io
import pathlib
import sys

from PIL import Image
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
from captures import LAUNCH_ARGS  # noqa: E402

HIDE = ('.main-header, .slides, .cursor-inner, .cursor-outer, .cursor-label, .cursor-trail, .story-progress, '
        '.header-progress, .grid-horizontal-line, .preview-banner, .contact { visibility: hidden !important; }')
CLIP = {'x': 700, 'y': 215, 'width': 720, 'height': 520}     # objet de l'accueil à 0 % (desktop)


def main(url: str, out: str) -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch(args=LAUNCH_ARGS['chromium'])
        page = browser.new_page(viewport={'width': 1440, 'height': 900}, device_scale_factor=2)
        page.goto(url, wait_until='networkidle')
        page.wait_for_function('window.__glassSite && window.__glassSite.pieces.length > 0', timeout=60000)
        page.wait_for_selector('#loader', state='detached', timeout=20000)
        page.evaluate('window.__glassSite.snap(0)')
        page.add_style_tag(content=HIDE)
        page.wait_for_timeout(2500)
        png = page.screenshot(clip=CLIP)
        browser.close()
    image = Image.open(io.BytesIO(png)).convert('RGB')
    target = pathlib.Path(out)
    target.parent.mkdir(parents=True, exist_ok=True)
    image.save(target, 'WEBP', quality=78, method=6)
    print(f'{target} : {image.size[0]}×{image.size[1]}, {target.stat().st_size // 1024} Ko')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
