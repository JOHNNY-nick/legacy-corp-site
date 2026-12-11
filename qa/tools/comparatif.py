"""Comparatif côte à côte de captures (outil de dev).

    python qa/tools/comparatif.py sortie.png "Titre" --dir qa/captures/phase-07 \
        --row "prefixe|Libellé|Détail" ... [--stops 000,034,062] [--mobile-stops 000,034,062]

Chaque ligne : captures desktop puis mobile <prefixe>-chromium-<format>-<stop>.png.
"""
from __future__ import annotations

import argparse
import pathlib

from PIL import Image, ImageDraw, ImageFont

FONT = pathlib.Path(__file__).resolve().parents[2] / 'engine/assets/fonts/space-grotesk-500.ttf'


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('title')
    ap.add_argument('--dir', required=True)
    ap.add_argument('--row', action='append', required=True)
    ap.add_argument('--stops', default='000,034,062')
    ap.add_argument('--mobile-stops')
    a = ap.parse_args()
    d = pathlib.Path(a.dir)
    ds, ms = a.stops.split(','), (a.mobile_stops or a.stops).split(',')
    dw, dh, mw, mh, gap, head = 420, 262, 121, 262, 7, 56
    W = 10 + len(ds) * (dw + gap) + len(ms) * (mw + gap)
    H = 46 + len(a.row) * (dh + head + 12)
    sheet = Image.new('RGB', (W, H), (18, 20, 24))
    dr = ImageDraw.Draw(sheet)
    f, s = ImageFont.truetype(str(FONT), 20), ImageFont.truetype(str(FONT), 15)
    dr.text((10, 12), a.title, fill=(235, 235, 235), font=f)
    y = 46
    for row in a.row:
        prefix, label, detail = (row.split('|') + ['', ''])[:3]
        dr.text((10, y + 2), label, fill=(255, 255, 255), font=s)
        dr.text((10, y + 24), detail, fill=(160, 185, 200), font=s)
        x = 10
        for st in ds:
            sheet.paste(Image.open(d / f'{prefix}-chromium-desktop-{st}.png').convert('RGB').resize((dw, dh)), (x, y + head)); x += dw + gap
        for st in ms:
            sheet.paste(Image.open(d / f'{prefix}-chromium-mobile-{st}.png').convert('RGB').resize((mw, mh)), (x, y + head)); x += mw + gap
        y += dh + head + 12
    sheet.save(a.out)
    print(a.out, sheet.size)


if __name__ == '__main__':
    main()
