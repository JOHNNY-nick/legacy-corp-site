"""Silhouettes en verre du micro de Lyrics & Vocab (phase 07b). Reproductible.

    python brand/source/dessine_lyrics.py      → brand/lyrics-vocab-symbol-glass-{A,B,C}.svg

Source : la géométrie vectorielle de brand/lyrics-vocab-icon.svg (lue, jamais modifiée),
recopiée ci-dessous (repère 200 × 200 de l'icône). Le carré violet du fond et les trois
lignes roses de la capsule (détail intérieur) ne sont pas repris : seul le micro compte.
- capsule : rect 76, 34, 48 × 86, rayon 24 (surface pleine) ;
- arceau : arc de cercle centre (100, 100), rayon 44, de (56, 100) à (144, 100) par le bas,
  trait de 11, bouts ronds → surface pleine ;
- pied : tige (100, 144) → (100, 164) et socle (76, 166) → (124, 166), trait de 11 ;
- ondes : Q (36, 74) (28, 94) (36, 114) et symétrique, trait de 9 dans l'icône, ÉPAISSI à 14
  (variante B) pour la règle des 5 % et le biseau.
Les traits deviennent des surfaces exactes (disques le long de l'axe), le contour est
retracé et lissé avec les outils de brand/source/dessine_cleanslate.py.

Variantes :
  A  micro seul : capsule + arceau
  B  micro + ondes épaissies : capsule + arceau + deux ondes (trait 14)
  C  micro + pied : capsule + arceau + tige + socle (une seule pièce avec l'arceau)
  D  micro + ondes épaissies + pied (RETENUE le 2026-11-20, copiée en lyrics-vocab-symbol-glass.svg)
"""
from __future__ import annotations

import importlib.util
import math
import pathlib
import sys

from PIL import Image, ImageDraw, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location('dessine_cleanslate', ROOT / 'brand/source/dessine_cleanslate.py')
cs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cs)

SCALE = 16
X0, Y0, X1, Y1 = 15, 20, 185, 185
WAVE_W = 14                     # ondes épaissies (9 dans l'icône)


def to_px(p):
    return ((p[0] - X0) * SCALE, (p[1] - Y0) * SCALE)


def stroke(dr, axis, width):
    r = width / 2 * SCALE
    for a, b in zip(axis, axis[1:]):
        steps = max(1, int(math.dist(a, b) * 4))
        for k in range(steps + 1):
            c = to_px((a[0] + (b[0] - a[0]) * k / steps, a[1] + (b[1] - a[1]) * k / steps))
            dr.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=255)


def arceau():
    # M56 100 a44 44 0 0 0 88 0 : demi-cercle par le bas (y vers le bas)
    return [(100 - 44 * math.cos(math.pi * k / 120), 100 + 44 * math.sin(math.pi * k / 120)) for k in range(121)]


def onde(sign):
    x0 = 100 + sign * 64          # 36 ou 164
    xc = 100 + sign * 72          # 28 ou 172
    return [((1 - t) ** 2 * x0 + 2 * t * (1 - t) * xc + t * t * x0, (1 - t) ** 2 * 74 + 2 * t * (1 - t) * 94 + t * t * 114)
            for t in (k / 60 for k in range(61))]


def render(variant: str) -> Image.Image:
    img = Image.new('L', ((X1 - X0) * SCALE, (Y1 - Y0) * SCALE), 0)
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle((*to_px((76, 34)), *to_px((124, 120))), radius=24 * SCALE, fill=255)
    stroke(dr, arceau(), 11)
    if variant in ('B', 'D'):
        stroke(dr, onde(-1), WAVE_W)
        stroke(dr, onde(1), WAVE_W)
    if variant in ('C', 'D'):
        stroke(dr, [(100, 144), (100, 164)], 11)
        stroke(dr, [(76, 166), (124, 166)], 11)
    img = img.filter(ImageFilter.GaussianBlur(0.6 * SCALE))
    return img.point(lambda v: 255 if v >= 128 else 0)


def write(variant: str) -> pathlib.Path:
    img = render(variant)
    contours = []
    for c in cs.trace(img):
        s = cs.simplify_closed(cs.smooth(c, 8), 0.4)
        contours.append([(X0 + x / SCALE, Y0 + y / SCALE) for x, y in s])
    xs = [p[0] for c in contours for p in c]
    ys = [p[1] for c in contours for p in c]
    m = 4
    vb = (math.floor(min(xs) - m), math.floor(min(ys) - m),
          math.ceil(max(xs) - min(xs) + 2 * m), math.ceil(max(ys) - min(ys) + 2 * m))
    d = ' '.join('M' + ' L'.join(f'{x:.2f} {y:.2f}' for x, y in c) + ' Z' for c in contours)
    label = {'A': 'micro seul', 'B': 'micro + ondes épaissies', 'C': 'micro + pied', 'D': 'micro + ondes épaissies + pied'}[variant]
    out = ROOT / 'brand' / f'lyrics-vocab-symbol-glass-{variant}.svg'
    out.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb[0]} {vb[1]} {vb[2]} {vb[3]}">\n'
                   f'<!-- Lyrics & Vocab, silhouette pour le verre, variante {variant} : {label}. '
                   f'Générée par brand/source/dessine_lyrics.py -->\n'
                   f'<path fill-rule="evenodd" fill="#000" d="{d}"/>\n</svg>\n', encoding='utf-8')
    width = max(xs) - min(xs)
    thinnest = 11
    print(f'{variant} ({label}) : {len(contours)} contour(s), largeur {width:.0f} u, 5 % = {width * 0.05:.1f} u, '
          f'trait le plus fin {thinnest} u ({thinnest / width * 100:.1f} %)')
    return out


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    for v in (sys.argv[1:] or ['A', 'B', 'C', 'D']):
        write(v)
