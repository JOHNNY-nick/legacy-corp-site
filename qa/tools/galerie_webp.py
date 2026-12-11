"""Images des galeries de captures, encodées en WebP par Chromium (mini-phase « 10 galerie »).

    python qa/tools/galerie_webp.py            # toutes les pages qui ont une clé « gallery »
    python qa/tools/galerie_webp.py kratos     # une seule page

Lit `gallery.items[].src` dans `content/<page>.json` (les sources restent où elles sont, jamais
renommées) et écrit `brand/galerie/<page>/<nom>-<largeur>.webp`, que le build copie dans
`<page>/assets/galerie/`. Largeurs : 640 et 1280 px pour une capture d'ordinateur, 390 et 780 px
pour une capture de téléphone ; jamais d'agrandissement (la source plus étroite donne sa largeur).
Encodage : `canvas.toBlob('image/webp', q)` dans Chromium (Playwright, dépendance de dev), qualité
0,80, ramenée par pas de 0,06 jusqu'à 0,56 si l'image dépasse 70 Ko. Aucune requête réseau.
"""
from __future__ import annotations

import base64
import json
import mimetypes
import pathlib
import re
import sys
import unicodedata

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / 'brand/galerie'
WIDTHS = {'desktop': (640, 1280), 'mobile': (390, 780)}
TARGET = 70_000
ENCODE = r"""async ([data, width, quality]) => {
  const img = new Image();
  img.src = data;
  await img.decode();
  const w = Math.min(width, img.naturalWidth);
  const h = Math.round(img.naturalHeight * w / img.naturalWidth);
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  const ctx = c.getContext('2d');
  ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = 'high';
  ctx.drawImage(img, 0, 0, w, h);
  const blob = await new Promise(r => c.toBlob(r, 'image/webp', quality));
  const buf = new Uint8Array(await blob.arrayBuffer());
  let s = ''; for (let i = 0; i < buf.length; i += 0x8000) s += String.fromCharCode(...buf.subarray(i, i + 0x8000));
  return [btoa(s), w, h, blob.type];
}"""


def slug(name: str) -> str:
    text = unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode('ascii').lower()
    return re.sub(r'[^a-z0-9]+', '-', text).strip('-')


def out_name(src: str, width: int) -> str:
    return f'{slug(pathlib.Path(src).stem)}-{width}.webp'


def main() -> int:
    sys.stdout.reconfigure(encoding='utf-8')
    wanted = set(sys.argv[1:])
    pages = []
    for path in sorted((ROOT / 'content').glob('*.json')):
        brief = json.loads(path.read_text(encoding='utf-8'))
        if brief.get('gallery') and (not wanted or path.stem in wanted):
            pages.append((path.stem, brief['gallery']['items']))
    failed = False
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.route('**/*', lambda r: r.abort())          # rien ne sort : les images arrivent en data:
        page.set_content('<html><body></body></html>')
        for name, items in pages:
            dest = OUT / name
            dest.mkdir(parents=True, exist_ok=True)
            for item in items:
                src = ROOT / item['src']
                mime = mimetypes.guess_type(src.name)[0] or 'image/png'
                data = f'data:{mime};base64,' + base64.b64encode(src.read_bytes()).decode('ascii')
                for width in WIDTHS[item['format']]:
                    quality = 0.80
                    while True:
                        b64, w, h, kind = page.evaluate(ENCODE, [data, width, quality])
                        raw = base64.b64decode(b64)
                        if len(raw) <= TARGET or quality <= 0.56:
                            break
                        quality = round(quality - 0.06, 2)
                    if kind != 'image/webp':
                        print(f'  ÉCHEC {src.name} : Chromium a produit {kind}')
                        failed = True
                        continue
                    (dest / out_name(item['src'], width)).write_bytes(raw)
                    print(f'{name:13} {out_name(item["src"], width):48} {w}×{h}  q{quality:.2f}  {len(raw) / 1000:5.1f} Ko')
        browser.close()
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
