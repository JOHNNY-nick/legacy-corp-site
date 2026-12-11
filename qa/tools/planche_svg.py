"""Planche à plat de plusieurs SVG (outil de dev, Playwright).

    python qa/tools/planche_svg.py sortie.png fichier1.svg[=Légende] fichier2.svg ... [--fill #hex]
"""
from __future__ import annotations

import html
import pathlib
import sys

from playwright.sync_api import sync_playwright

args = sys.argv[1:]
fill = None
if '--fill' in args:
    i = args.index('--fill'); fill = args[i + 1]; del args[i:i + 2]
out, files = args[0], args[1:]
cells = []
for spec in files:
    path, _, label = spec.partition('=')
    svg = pathlib.Path(path).read_text(encoding='utf-8')
    if fill:
        svg = svg.replace('fill="#000"', f'fill="{fill}"')
    cells.append(f'<figure><div class="s">{svg}</div><figcaption>{html.escape(label or path)}</figcaption></figure>')
page = ('<html><head><meta charset="utf-8"><style>body{margin:0;background:#fff;display:flex;font:15px sans-serif}'
        'figure{margin:10px;width:340px}.s svg{width:340px;height:340px;background:#eee;display:block}</style></head>'
        f'<body>{"".join(cells)}</body></html>')
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 360 * len(files) + 20, 'height': 390})
    pg.set_content(page); pg.wait_for_timeout(300)
    pg.screenshot(path=out)
print(out)
