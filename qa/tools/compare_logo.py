"""Rendu d'un SVG de logo comparé à son image source (outil de dev uniquement, Playwright).

    python qa/tools/compare_logo.py source.png logo.svg sortie.png [--crop x0,y0,x1,y1]

Écrit trois panneaux : source, SVG rendu dans les mêmes coordonnées que la source (le viewBox
du SVG est en pixels de la source), et le contour du SVG superposé à la source.
"""
from __future__ import annotations

import argparse
import base64
import io
import pathlib
import re

from PIL import Image, ImageChops, ImageFilter
from playwright.sync_api import sync_playwright


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('source'); ap.add_argument('svg'); ap.add_argument('out')
    ap.add_argument('--crop')
    a = ap.parse_args()
    src = Image.open(a.source).convert('RGB')
    w, h = src.size
    svg = pathlib.Path(a.svg).read_text(encoding='utf-8')
    # même repère que la source : viewBox forcé à l'image entière
    svg = re.sub(r'viewBox="[^"]+"', f'viewBox="0 0 {w} {h}"', svg, count=1)
    svg = svg.replace('<svg ', f'<svg width="{w}" height="{h}" ', 1)
    uri = 'data:image/svg+xml;base64,' + base64.b64encode(svg.encode('utf-8')).decode()
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={'width': w, 'height': h})
        pg.set_content(f'<body style="margin:0;background:#000"><img src="{uri}" width="{w}" height="{h}"></body>')
        pg.wait_for_timeout(300)
        rendu = Image.open(io.BytesIO(pg.screenshot())).convert('RGB')
        b.close()
    mask = rendu.convert('L').point(lambda v: 255 if v > 8 else 0)
    edge = mask.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(3))
    overlay = src.copy()
    overlay.paste((60, 255, 120), mask=edge)
    panels = [src, rendu, overlay]
    if a.crop:
        box = tuple(int(v) for v in a.crop.split(','))
        panels = [p.crop(box) for p in panels]
    pw, ph = panels[0].size
    sheet = Image.new('RGB', (pw * 3 + 20, ph), (25, 25, 25))
    for i, p in enumerate(panels):
        sheet.paste(p, (i * (pw + 10), 0))
    sheet.save(a.out)
    print(a.out, sheet.size)


if __name__ == '__main__':
    main()
