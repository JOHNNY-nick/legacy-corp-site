"""Silhouettes fidèles des logos pour le verre (2026-11-20). Pillow.

    python brand/source/silhouette_fidele.py            # Legacy (variante G) et Kratos (variante D)

Principe. Le moteur met chaque forme à l'échelle sur sa plus grande dimension
(LOGO_HEIGHT = 3,1 unités) et ajoute autour de chaque pièce un biseau de 0,042 unité, qui la
grossit vers l'extérieur : 0,042 / 3,1 = 1,355 % de la plus grande dimension (≈ 14 px pour
Legacy, ≈ 9 px pour Kratos). Les silhouettes des phases 03 et 07 gardaient les pièces à
pleine taille, voire les épaississaient, et coupaient les pointes fines : à l'écran, le verre
était plus gras que le logo et les pointes devenaient des bouts ronds.

Ici : le dessin exact du logo (ancrages de dessine_logo.py / dessine_kratos.py, mêmes
positions) est RÉTRÉCI de la largeur du biseau, pour que le contour visible, biseau compris,
retombe sur celui du logo. Rétrécissement isotrope par flou gaussien puis seuil (un bord droit
recule de SIGMA × Φ⁻¹(seuil)). Là où le logo est trop fin pour perdre deux biseaux (pointes,
bande de l'orbite), le retrait est plus faible, avec une transition douce (carte de seuils) :
les pointes gardent leur longueur au lieu de reculer. Contour retracé sur l'image (outils de
dessine_cleanslate.py) : aucun croisement possible.
"""
from __future__ import annotations

import importlib.util
import math
import pathlib
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parents[2]
BEVEL_RATIO = 0.042 / 3.1      # biseau du moteur / plus grande dimension de la forme
SIGMA = 8.0                    # flou, en px du logo
SCALE = 2                      # px de rendu par px du logo


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'brand/source' / f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


cs = load('dessine_cleanslate')
sys.path.insert(0, str(ROOT / 'engine/tools'))
import make_shape  # noqa: E402


def threshold(erosion: float) -> int:
    """Seuil (0-255) qui fait reculer un bord droit de `erosion` px après le flou SIGMA."""
    return round(255 * 0.5 * (1 + math.erf(erosion / SIGMA / math.sqrt(2))))


def polygon(path_d, anchors):
    return make_shape.parse_path(path_d(anchors), curve_steps=24)[0]


def silhouette(groups, box, out, note):
    """groups : [(polygones, retrait en px, zones[, découpes])] ; zones de la pièce : [(x, y,
    rayon, retrait)] où le retrait est plus faible (transition douce jusqu'au rayon). Une zone
    ne touche que sa pièce : elle ne peut pas refermer le jour avec une pièce voisine.
    découpes : [(polygone, jour en px)] retirés de la pièce, bord compris (pli de Kratos).
    box : (x0, y0, x1, y1) du rendu."""
    x0, y0, x1, y1 = box
    size = ((x1 - x0) * SCALE, (y1 - y0) * SCALE)
    to_px = lambda p: ((p[0] - x0) * SCALE, (p[1] - y0) * SCALE)
    result = Image.new('L', size, 0)
    for polys, erosion, zones, *rest in groups:
        shape = Image.new('L', size, 0)
        dr = ImageDraw.Draw(shape)
        for poly in polys:
            dr.polygon([to_px(p) for p in poly], fill=255)
        for poly, gap in (rest[0] if rest else []):
            pts = [to_px(p) for p in poly]
            dr.polygon(pts, fill=0)
            dr.line(pts + pts[:1], fill=0, width=max(1, round(gap * SCALE)), joint='curve')
        blurred = shape.filter(ImageFilter.GaussianBlur(SIGMA * SCALE))
        seuils = Image.new('L', size, threshold(erosion))
        for zx, zy, radius, zone_erosion in zones:
            zone = Image.new('L', size, 255)
            zd = ImageDraw.Draw(zone)
            cx, cy = to_px((zx, zy))
            steps = 48
            for k in range(steps, -1, -1):               # du bord (retrait normal) au centre (faible)
                r = radius * SCALE * k / steps
                w = 0.5 - 0.5 * math.cos(math.pi * k / steps)          # 0 au centre, 1 au bord
                value = round(threshold(zone_erosion) + (threshold(erosion) - threshold(zone_erosion)) * w)
                zd.ellipse((cx - r, cy - r, cx + r, cy + r), fill=value)
            seuils = ImageChops.darker(seuils, zone)
        inside = ImageChops.subtract(seuils, blurred).point(lambda v: 255 if v == 0 else 0)
        result = ImageChops.lighter(result, ImageChops.multiply(inside, shape))
    contours = []
    for c in cs.trace(result):
        s = cs.simplify_closed(cs.smooth(c, 6), 0.35)
        if len(s) > 8:
            contours.append([(x0 + x / SCALE, y0 + y / SCALE) for x, y in s])
    d = ' '.join('M' + ' L'.join(f'{x:.1f} {y:.1f}' for x, y in c) + ' Z' for c in contours)
    xs = [p[0] for c in contours for p in c]
    ys = [p[1] for c in contours for p in c]
    m = 30
    vb = f'{math.floor(min(xs) - m)} {math.floor(min(ys) - m)} {math.ceil(max(xs) - min(xs) + 2 * m)} {math.ceil(max(ys) - min(ys) + 2 * m)}'
    out.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}">\n<!-- {note} '
                   f'Générée par brand/source/silhouette_fidele.py -->\n'
                   f'<path fill-rule="evenodd" fill="#000" d="{d}"/>\n</svg>\n', encoding='utf-8')
    print(f'{out.relative_to(ROOT)} : {len(contours)} contours')
    return out


def bevel_px(polys, bevel=0.042):
    """Largeur du biseau en px du logo : `bevel` unités du moteur, forme de 3,1 unités sur sa
    plus grande dimension."""
    xs = [p[0] for poly in polys for p in poly]
    ys = [p[1] for poly in polys for p in poly]
    return bevel / 3.1 * max(max(xs) - min(xs), max(ys) - min(ys))


def legacy(name='G', bevel=0.042):
    logo = load('dessine_logo')
    lames = [polygon(logo.path_d, logo.LAME_G), polygon(logo.path_d, logo.LAME_D)]
    aile = polygon(logo.path_d, logo.AILE)
    orbite = polygon(logo.path_d, logo.orbite())
    e = bevel_px(lames + [aile, orbite], bevel)
    k = e / bevel_px(lames + [aile, orbite])          # 1 au biseau d'origine, moins s'il est plus fin
    zones_aile = [(404, 994, 110, 4 * k),   # queue (pointe basse gauche)
                  (1106, 700, 80, 4 * k)]   # pointe droite
    zones_orbite = [(390, 510, 70, 3 * k),  # pointe haute gauche, derrière la lame gauche
                    (752, 337, 90, 3 * k)]  # pointe haute droite
    return silhouette([(lames, e, []), ([aile], e, zones_aile), ([orbite], 7 * k, zones_orbite)],
                      (62, 150, 1204, 1038),
                      ROOT / f'brand/legacy-symbol-glass-{name}.svg',
                      f'Legacy, variante {name} (forme fidèle, biseau {bevel}) : logo exact rétréci du '
                      f'biseau ({e:.1f} px ; orbite {7 * k:.1f} px ; pointes {3 * k:.1f}-{4 * k:.1f} px).')


def kratos(name='D', bevel=0.042, pli=False, gap=14):
    """pli=True : chaque ruban en deux pièces, face avant et face repliée (PLI_H, PLI_B),
    séparées par un jour qui dessine le pli du logo. gap : largeur du trait de découpe
    (14 : jour ≈ 6 px visible, variante E ; 3 : les deux biseaux se touchent presque et
    forment un sillon, variante F compacte)."""
    m = load('dessine_kratos')
    h = polygon(m.path_d, m.RUBAN_H)
    b = polygon(m.path_d, m.RUBAN_B)
    e = bevel_px([h, b], bevel)
    k = e / bevel_px([h, b])
    if not pli:
        groups = [([h], e, [(*m.TIP_H, 90, 3 * k)]), ([b], e, [(*m.TIP_B, 90, 3 * k)])]
    else:
        ph = polygon(m.path_d, m.PLI_H)
        pb = polygon(m.path_d, m.PLI_B)
        groups = [([h], e, [], [(ph, gap)]), ([ph], e, [(*m.TIP_H, 90, 3 * k)]),
                  ([b], e, [], [(pb, gap)]), ([pb], e, [(*m.TIP_B, 90, 3 * k)])]
    return silhouette(groups, (440, 145, 1120, 865), ROOT / f'brand/kratos-symbol-glass-{name}.svg',
                      f'Kratos, variante {name} (forme fidèle, biseau {bevel}'
                      f'{", pli marqué" if pli else ""}) : logo exact rétréci du biseau ({e:.1f} px).')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    legacy('G')
    kratos('D')
    kratos('E', pli=True)
    kratos('F', pli=True, gap=3)
