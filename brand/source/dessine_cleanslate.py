"""Silhouettes en verre du logo Clean Slate (phase 06). Reproductible.

    python brand/source/dessine_cleanslate.py          → brand/cleanslate-symbol-glass-{A,B,C}.svg

Source : la géométrie vectorielle de brand/cleanslate-glyph-teal.svg (lue, jamais modifiée),
recopiée ci-dessous dans le repère interne du logo (avant son transform).
- cadre : trait de 64 unités converti en surface pleine (épaisseur d'origine gardée,
  bouts ronds) ;
- balayage : mêmes courbes que le logo, pointe coupée là où elle devient plus fine que
  TIP_WIDTH puis fermée par un arrondi ;
- union cadre + balayage : rendue en haute définition (Pillow), contour retracé, lissé et
  simplifié. Seule l'opération booléenne passe par le raster : les formes d'origine sont
  vectorielles ;
- pixels : A aucun, B 3 agrandis, C 4 agrandis (au moins 5 % de la largeur, écarts ≥ 35 u).

Pillow seulement (dépendance autorisée pour le traitement du logo).
"""
from __future__ import annotations

import math
import pathlib
import sys

from PIL import Image, ImageDraw, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCALE = 3                       # pixels par unité du logo
X0, Y0, X1, Y1 = 240, 260, 1100, 990
TIP_WIDTH = 40                  # largeur mini de la pointe du balayage (≥ 5 % de la largeur)

# Cadre : axe du trait du logo (M 756 382 H 396 A75 … V 770), largeur 64.
FRAME_W = 64


def arc(cx, cy, r, a0, a1, n=40):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + r * math.sin(a0 + (a1 - a0) * i / n))
            for i in range(n + 1)]


def frame_axis():
    pts = [(756, 382), (396, 382)]
    pts += arc(396, 457, 75, -math.pi / 2, -math.pi)                 # coin haut gauche
    pts += [(321, 830)]
    pts += arc(396, 830, 75, math.pi, math.pi / 2)                   # coin bas gauche
    pts += [(751, 905)]
    # coin bas droit : A 75 75 0 0 0 825.5 830 (rayon 75, centre ≈ (750.5, 830))
    pts += arc(750.5, 830, 75, math.pi / 2, 0)
    pts += [(825.5, 770)]
    return pts


def bezier(p0, p1, p2, p3, n=120):
    out = []
    for i in range(n + 1):
        t = i / n
        a, b, c, d = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3
        out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return out


def sweep():
    """Balayage du logo : M 343 857 C 476 699 686 569 851 541 C 707 592 547 722 460 881 L 343 881 Z,
    pointe coupée à TIP_WIDTH puis arrondie. Renvoie (polygone, disque de l'arrondi)."""
    upper = bezier((343, 857), (476, 699), (686, 569), (851, 541), 400)
    lower = bezier((851, 541), (707, 592), (547, 722), (460, 881), 400)
    for i in range(len(upper) - 1, -1, -1):                          # depuis la pointe
        j, d = min(((k, math.dist(upper[i], q)) for k, q in enumerate(lower)), key=lambda x: x[1])
        if d >= TIP_WIDTH:
            break
    centre = ((upper[i][0] + lower[j][0]) / 2, (upper[i][1] + lower[j][1]) / 2)
    poly = upper[:i + 1] + lower[j:] + [(343, 881)]
    return poly, (centre, d / 2)


def rounded(cx, cy, size, ratio=0.2):
    h = size / 2
    return (cx - h, cy - h, cx + h, cy + h), size * ratio


PIXELS = {
    'A': [],
    'B': [(870, 640, 70), (950, 500, 84), (1000, 355, 96)],
    'C': [(868, 648, 62), (948, 548, 70), (1012, 430, 76), (905, 330, 66)],
}


def to_px(p):
    return ((p[0] - X0) * SCALE, (p[1] - Y0) * SCALE)


def render(variant: str) -> Image.Image:
    img = Image.new('L', ((X1 - X0) * SCALE, (Y1 - Y0) * SCALE), 0)
    dr = ImageDraw.Draw(img)
    # trait exact : un disque de diamètre FRAME_W tous les 0,5 u le long de l'axe (bouts ronds compris)
    axis = frame_axis()
    r = FRAME_W / 2 * SCALE
    for a, b in zip(axis, axis[1:]):
        steps = max(1, int(math.dist(a, b) * 2))
        for k in range(steps + 1):
            c = to_px((a[0] + (b[0] - a[0]) * k / steps, a[1] + (b[1] - a[1]) * k / steps))
            dr.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=255)
    poly, (centre, radius) = sweep()
    dr.polygon([to_px(p) for p in poly], fill=255)
    c = to_px(centre)
    dr.ellipse((c[0] - radius * SCALE, c[1] - radius * SCALE, c[0] + radius * SCALE, c[1] + radius * SCALE), fill=255)
    for cx, cy, size in PIXELS[variant]:
        (a, b, cc, d), rr = rounded(cx, cy, size)
        dr.rounded_rectangle((*to_px((a, b)), *to_px((cc, d))), radius=rr * SCALE, fill=255)
    # léger lissage : adoucit l'angle aigu entre balayage et cadre, et l'escalier des pixels
    img = img.filter(ImageFilter.GaussianBlur(4 * SCALE))
    return img.point(lambda v: 255 if v >= 128 else 0)


# ---- tracé de contour (marching squares, bord extérieur de chaque composante) ----------
def trace(img: Image.Image):
    work = img.copy()
    px = work.load()
    w, h = work.size
    contours = []
    while True:
        box = work.getbbox()
        if not box:
            break
        y = box[1]
        x = next(x for x in range(box[0], box[2]) if px[x, y])
        contours.append(follow(px, w, h, x, y))
        ImageDraw.floodfill(work, (x, y), 0)
    return contours


def follow(px, w, h, sx, sy):
    """Suit le bord d'une composante dans le sens horaire, en coins de pixels."""
    def filled(x, y):
        return 0 <= x < w and 0 <= y < h and px[x, y] > 0
    # départ : coin haut gauche du premier pixel, direction droite
    x, y, d = sx, sy, 0                         # d : 0 droite, 1 bas, 2 gauche, 3 haut
    dirs = [(1, 0), (0, 1), (-1, 0), (0, -1)]
    pts = []
    while True:
        pts.append((x, y))
        # cellules autour du coin (x, y) : tl, tr, bl, br
        for turn in (1, 0, -1, 2):              # priorité : droite (4-connexité, comme floodfill), tout droit, gauche
            nd = (d + turn) % 4
            dx, dy = dirs[nd]
            # l'arête de (x,y) à (x+dx,y+dy) doit avoir du plein à droite, du vide à gauche
            if nd == 0:
                right, left = filled(x, y), filled(x, y - 1)
            elif nd == 1:
                right, left = filled(x - 1, y), filled(x, y)
            elif nd == 2:
                right, left = filled(x - 1, y - 1), filled(x - 1, y)
            else:
                right, left = filled(x, y - 1), filled(x - 1, y - 1)
            if right and not left:
                d = nd
                x, y = x + dx, y + dy
                break
        if (x, y) == (sx, sy) or len(pts) > 2_000_000:
            break
    return pts


def smooth(pts, window=6):
    n = len(pts)
    out = []
    for i in range(n):
        sx = sy = 0.0
        for k in range(-window, window + 1):
            p = pts[(i + k) % n]
            sx += p[0]
            sy += p[1]
        out.append((sx / (2 * window + 1), sy / (2 * window + 1)))
    return out


def rdp(pts, eps):
    if len(pts) < 3:
        return pts
    a, b = pts[0], pts[-1]
    ab = math.dist(a, b) or 1e-9
    idx, dmax = 0, -1.0
    for i in range(1, len(pts) - 1):
        p = pts[i]
        d = abs((b[0] - a[0]) * (a[1] - p[1]) - (a[0] - p[0]) * (b[1] - a[1])) / ab
        if d > dmax:
            idx, dmax = i, d
    if dmax <= eps:
        return [a, b]
    return rdp(pts[:idx + 1], eps)[:-1] + rdp(pts[idx:], eps)


def simplify_closed(pts, eps):
    far = max(range(len(pts)), key=lambda i: math.dist(pts[0], pts[i]))
    first = rdp(pts[:far + 1], eps)
    second = rdp(pts[far:] + [pts[0]], eps)
    return first[:-1] + second[:-1]


def write(variant: str) -> pathlib.Path:
    img = render(variant)
    contours = []
    for c in trace(img):
        s = smooth(c)
        s = simplify_closed(s, 0.35)
        contours.append([(X0 + x / SCALE, Y0 + y / SCALE) for x, y in s])
    xs = [p[0] for c in contours for p in c]
    ys = [p[1] for c in contours for p in c]
    m = 20
    vb = (math.floor(min(xs) - m), math.floor(min(ys) - m),
          math.ceil(max(xs) - min(xs) + 2 * m), math.ceil(max(ys) - min(ys) + 2 * m))
    d = ' '.join('M' + ' L'.join(f'{x:.1f} {y:.1f}' for x, y in c) + ' Z' for c in contours)
    label = {'A': 'sans pixels', 'B': '3 pixels agrandis', 'C': '4 pixels agrandis'}[variant]
    out = ROOT / 'brand' / f'cleanslate-symbol-glass-{variant}.svg'
    out.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb[0]} {vb[1]} {vb[2]} {vb[3]}">\n'
                   f'<!-- Clean Slate, silhouette pour le verre, variante {variant} : {label}. '
                   f'Générée par brand/source/dessine_cleanslate.py -->\n'
                   f'<path fill-rule="evenodd" fill="#000" d="{d}"/>\n</svg>\n', encoding='utf-8')
    width = max(xs) - min(xs)
    print(f'{variant} ({label}) : {len(contours)} contour(s), largeur {width:.0f} u, '
          f'5 % = {width * 0.05:.0f} u, pointe {TIP_WIDTH} u, cadre {FRAME_W} u → {out.relative_to(ROOT)}')
    return out


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for v in (sys.argv[1:] or ['A', 'B', 'C']):
        write(v)
