"""Images de partage (Open Graph, 1200 × 630) et icônes PNG (phase 10, outil de dev uniquement).

    python qa/tools/images_partage.py http://127.0.0.1:5180/ [--pages accueil,kratos]

Pour chaque page du site :
- fond : dégradé de la palette de la page (clé `background` pour Vision) sur encre, voile
  sombre à gauche pour la lisibilité ; Vision reprend son soleil levant ;
- pages 3D : l'objet en verre à droite (brand/repli/<page>-capture.png, qa/tools/images_objets.py) ;
- à gauche : le logo de la page tel quel (Legacy, ou le badge produit : Kratos, Clean Slate,
  Lyrics & Vocab, jamais modifié), le titre du hero sur ses 2 lignes, et la signature
  « Legacy Corporation » en bas.
Aucun texte [PROVISOIRE] dans une image (le titre du site le remplace) ; marges ≥ 60 px ;
contraste du titre mesuré (WCAG, ≥ 4,5:1 sur le fond réel), sinon échec.

Les logos SVG sont rasterisés par Chromium (Pillow ne lit pas le SVG) depuis le serveur local :
`dist/favicon.svg` pour les icônes (favicon-32.png transparent, apple-touch-icon.png 180 px et
icon-512.png sur fond encre opaque : iOS met du noir sous la transparence).

Sorties versionnées : brand/partage/<page>.png, brand/favicon/*.png ; planche de contrôle dans
qa/captures/phase-10/planche-partage.png.
"""
from __future__ import annotations

import argparse
import io
import pathlib
import re
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / 'engine/tools'))
from wcag import lum, ratio_lum  # noqa: E402
import build_all  # noqa: E402  (lecture des briefs fusionnés, rien n'est construit)

W, H = 1200, 630
MARGIN = 72
INK = (5, 7, 15)
INK_ICON = '#000B5C'                                 # encre Legacy (docs/05-identite-visuelle.md)
FONTS = ROOT / 'engine/assets/fonts'
OUT = ROOT / 'brand/partage'
ICONS = ROOT / 'brand/favicon'
QA = ROOT / 'qa/captures/phase-10'


def font(weight: int, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / f'space-grotesk-{weight}.ttf'), size)


def hex_rgb(value: str) -> tuple[int, int, int]:
    return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5))


def glow(canvas: Image.Image, colour, centre, radius, strength):
    """Lueur radiale (le dégradé de la palette, comme le fond des pages)."""
    layer = Image.new('RGB', canvas.size, colour)
    mask = Image.new('L', canvas.size, 0)
    cx, cy = centre
    ImageDraw.Draw(mask).ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=int(255 * strength))
    mask = mask.filter(ImageFilter.GaussianBlur(radius * 0.45))
    canvas.paste(layer, (0, 0), mask)


def background(palette: list[str], sun: bool) -> Image.Image:
    canvas = Image.new('RGB', (W, H), INK)
    cols = [hex_rgb(c) for c in palette]
    glow(canvas, cols[0], (150, 80), 420, 0.55)
    glow(canvas, cols[1 % len(cols)], (380, 640), 420, 0.45)
    glow(canvas, cols[2 % len(cols)], (980, 300), 460, 0.55)
    if sun:                                           # Vision : soleil levant (or, orange, rose)
        glow(canvas, (255, 178, 28), (1010, 600), 330, 0.85)
        glow(canvas, (255, 122, 26), (1010, 600), 220, 0.75)
    veil = Image.new('L', (W, H))                     # voile sombre à gauche : lisibilité du titre
    for x in range(W):
        veil.paste(int(170 * max(0.0, 1 - x / (W * 0.62))), (x, 0, x + 1, H))
    canvas.paste(Image.new('RGB', (W, H), INK), (0, 0), veil)
    return canvas


def place_object(canvas: Image.Image, obj: Image.Image) -> None:
    """Objet en verre posé en mode « écran » : le fond sombre de la scène 3D disparaît, la
    lumière du verre s'ajoute au dégradé (pas de tache sombre autour de l'objet)."""
    x, y = W - obj.width - 20, (H - obj.height) // 2
    on_black = Image.new('RGB', obj.size, (0, 0, 0))
    on_black.paste(obj, (0, 0), obj)
    region = canvas.crop((x, y, x + obj.width, y + obj.height))
    canvas.paste(ImageChops.screen(region, on_black), (x, y))


def svg_png(page, base: str, path: str, height: int) -> Image.Image:
    """Rasterise un SVG du site (servi en local) à la hauteur voulue, fond transparent."""
    page.set_content(f'<html><body style="margin:0;background:transparent">'
                     f'<img id="i" src="{base}{path}" style="height:{height}px;width:auto;display:block"></body></html>')
    page.wait_for_function('document.getElementById("i").complete && document.getElementById("i").naturalWidth > 0')
    return Image.open(io.BytesIO(page.locator('#i').screenshot(omit_background=True))).convert('RGBA')


def fit_title(lines: list[str], width: int) -> tuple[ImageFont.FreeTypeFont, int]:
    size = 68
    while size > 36:
        f = font(500, size)
        if max(f.getlength(line) for line in lines) <= width:
            return f, size
        size -= 2
    return font(500, size), size


def compose(brief: dict, slug: str, logo: Image.Image, legacy: Image.Image | None) -> tuple[Image.Image, float]:
    palette = brief.get('background') or brief['palette']
    canvas = background(palette, sun=slug == 'vision')
    capture = ROOT / 'brand/repli' / f'{slug}-capture.png'
    text_width = 600
    if capture.exists():                              # page 3D : l'objet en verre à droite
        obj = Image.open(capture).convert('RGBA')
        scale = min(560 / obj.height, 560 / obj.width)
        obj = obj.resize((round(obj.width * scale), round(obj.height * scale)), Image.LANCZOS)
        place_object(canvas, obj)
    else:
        text_width = W - 2 * MARGIN
    draw = ImageDraw.Draw(canvas)
    # logo de la page (tel quel)
    canvas.paste(logo, (MARGIN, MARGIN), logo)
    # titre du hero, 2 lignes ; marqueur → titre du site
    title = [build_all.visible(t) for t in brief['hero']['title']]
    if any(build_all.has_marker(t) for t in brief['hero']['title']):
        title = [build_all.visible(brief['brand_full'])]
    f, size = fit_title(title, text_width)
    y = H // 2 - len(title) * size * 1.08 / 2 + 10
    boxes = []
    for i, line in enumerate(title):
        colour = (255, 255, 255) if i == 0 else (185, 193, 209)
        draw.text((MARGIN, y), line, font=f, fill=colour)
        boxes.append((colour, draw.textbbox((MARGIN, y), line, font=f)))
        y += size * 1.08
    # signature en bas : symbole Legacy (pages produit) + nom
    foot = font(400, 22)
    x = MARGIN
    if legacy is not None:
        canvas.paste(legacy, (x, H - MARGIN - legacy.height + 4), legacy)
        x += legacy.width + 12
    draw.text((x, H - MARGIN - 22), build_all.visible(brief['brand_full']), font=foot, fill=(214, 224, 240))
    # contraste du titre sur le fond réel (95e centile du fond sous chaque ligne, sans le texte)
    bare = background(palette, sun=slug == 'vision')
    if capture.exists():
        place_object(bare, obj)
    worst = 99.0
    for colour, box in boxes:
        px = sorted(lum(p) for p in bare.crop(box).get_flattened_data())
        worst = min(worst, ratio_lum(lum(colour), px[int(len(px) * 0.95) - 1]))
    return canvas, worst


def icons(page, base: str):
    ICONS.mkdir(parents=True, exist_ok=True)
    svg = svg_png(page, base, 'favicon.svg', 512)
    def on_ink(size: int, pad: float) -> Image.Image:
        tile = Image.new('RGBA', (size, size), INK_ICON)
        inner = round(size * (1 - 2 * pad))
        mark = svg.resize((inner, inner), Image.LANCZOS)
        tile.paste(mark, ((size - inner) // 2, (size - inner) // 2), mark)
        return tile.convert('RGB')
    svg.resize((32, 32), Image.LANCZOS).save(ICONS / 'favicon-32.png', optimize=True)
    on_ink(180, 0.14).save(ICONS / 'apple-touch-icon.png', optimize=True)
    on_ink(512, 0.14).save(ICONS / 'icon-512.png', optimize=True)
    print('icônes : favicon-32.png, apple-touch-icon.png, icon-512.png')


def main() -> int:
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser()
    ap.add_argument('url')
    ap.add_argument('--pages')
    a = ap.parse_args()
    base = a.url if a.url.endswith('/') else a.url + '/'
    site, pages = build_all.load_pages()
    wanted = set(a.pages.split(',')) if a.pages else {p.slug for p in pages}
    OUT.mkdir(parents=True, exist_ok=True)
    QA.mkdir(parents=True, exist_ok=True)
    failed, thumbs = False, []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        icons(page, base)
        legacy_logo = svg_png(page, base, 'favicon.svg', 30)
        for pg in pages:
            if pg.slug not in wanted:
                continue
            b = pg.brief
            badge = (b.get('hero') or {}).get('badge')
            if badge:                                  # logo produit, servi tel quel par la page
                logo = svg_png(page, base, f'{pg.path}assets/brand/{pathlib.Path(badge["logo"]).name}', 96)
                legacy = legacy_logo
            else:                                      # logo Legacy en couleurs (celui du header)
                logo_path = ROOT / b['loader_logo']
                svg = logo_path.read_text(encoding='utf-8')
                page.set_content('<html><body style="margin:0;background:transparent">'
                                 f'<div id="i" style="height:80px;display:inline-block">{svg}</div></body></html>')
                page.add_style_tag(content='#i svg { height: 80px; width: auto; display: block; }')
                logo = Image.open(io.BytesIO(page.locator('#i').screenshot(omit_background=True))).convert('RGBA')
                legacy = None
            image, worst = compose(b, pg.slug, logo, legacy)
            out = OUT / f'{pg.slug}.png'
            image.save(out, optimize=True)
            if out.stat().st_size > 200_000:          # PNG trop lourd : palette 256 couleurs, tramée
                image.quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG).save(out, optimize=True)
            ok = worst >= 4.5
            failed |= not ok
            thumbs.append((pg.slug, image))
            print(f'{pg.slug:18} {out.stat().st_size / 1000:6.1f} Ko  titre {worst:5.2f}:1 {"OK" if ok else "SOUS 4,5:1"}')
        browser.close()
    if thumbs:                                         # planche de contrôle
        cols = 3
        rows = (len(thumbs) + cols - 1) // cols
        sheet = Image.new('RGB', (cols * 400 + (cols + 1) * 16, rows * 230 + (rows + 1) * 16), (24, 24, 28))
        d = ImageDraw.Draw(sheet)
        for i, (slug, im) in enumerate(thumbs):
            x, y = 16 + (i % cols) * 416, 16 + (i // cols) * 246
            sheet.paste(im.resize((400, 210), Image.LANCZOS), (x, y))
            d.text((x, y + 212), slug, font=font(400, 14), fill=(220, 220, 220))
        sheet.save(QA / 'planche-partage.png')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
