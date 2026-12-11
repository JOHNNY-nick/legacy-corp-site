"""Redessin vectoriel du logo Legacy (phase 03). Bibliothèque standard uniquement.

    python brand/source/dessine_logo.py

Chaque pièce du logo est décrite par une courte liste de points d'ancrage choisis à la main
sur les mesures de brand/legacy-logo-source.png (1254 × 1254 px, mêmes coordonnées). Les
courbes entre ancrages sont des Bézier cubiques lissées (tangentes de Catmull-Rom à
longueur de corde) ; un ancrage 'c' est un coin net, 'r' un coin arrondi.

Le logo d'origine compte quatre pièces déjà séparées par un liseré blanc : lame gauche,
lame droite, orbite (croissant ouvert, coupé là où il passe derrière les lames) et aile.

Écrit :
  brand/legacy-logo.svg            logo complet, couleurs et dégradés d'origine
  brand/legacy-mark.svg            symbole monochrome pour le header (lisible à 24 px)
  brand/legacy-symbol-glass-A.svg  verre, variante écartée (archive) : lames + aile
  brand/legacy-symbol-glass.svg    verre, RETENUE (variante B) : lames + orbite + aile,
                                   4 solides séparés
  brand/legacy-symbol-glass-C.svg  verre, variante écartée (archive) : orbite + aile
"""
from __future__ import annotations

import math
import pathlib

BRAND = pathlib.Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------------------------------
# Ancrages (x, y, type) — type 's' lisse, 'c' coin net, ('r', rayon) coin arrondi.

LAME_G = [
    (418, 776, 'c'), (418, 222, 's'), (423, 199, 's'), (440, 191, 's'),
    (550, 260, 's'), (574, 281, 's'), (586, 312, 's'), (586, 712, 'c'),
]
LAME_D = [
    (618, 698, 'c'), (617, 300, 'c'), (748, 388, 's'), (770, 420, 's'),
    (778, 455, 's'), (778, 614, 'c'),
]
AILE = [
    (402, 998, 'c'), (405, 955, 's'), (417, 905, 's'), (440, 872, 's'), (476, 840, 's'),
    (556, 798, 's'), (676, 746, 's'), (760, 712, 's'), (810, 702, 's'), (1108, 700, 'c'),
    (1076, 728, 's'), (1016, 784, 's'), (956, 844, 's'), (896, 880, 's'), (850, 888, 's'),
    (640, 888, 's'), (560, 895, 's'), (500, 918, 's'), (450, 945, 's'), (420, 970, 's'),
]
# Orbite : bord extérieur de la pointe haut-gauche à la pointe haut-droite, puis bord intérieur.
ORBITE_EXT = [
    (376, 514), (336, 536), (296, 560), (256, 588), (216, 620), (176, 658), (140, 702),
    (112, 750), (103, 795), (116, 842), (150, 868), (196, 880), (256, 876), (336, 856),
    (416, 828), (496, 798), (576, 764), (656, 730), (736, 694), (816, 658), (896, 618),
    (976, 572), (1036, 534), (1086, 494), (1126, 450), (1152, 404), (1164, 356),
    (1156, 316), (1130, 286), (1086, 268), (1036, 262), (976, 266), (916, 278), (856, 295),
    (796, 318), (762, 332),
]
ORBITE_INT = [
    (776, 330), (836, 312), (896, 301), (956, 300), (996, 308), (1022, 322), (1042, 348),
    (1046, 378), (1034, 408), (1012, 446), (976, 494), (936, 532), (876, 580), (816, 620),
    (756, 654), (676, 694), (596, 730), (516, 764), (436, 790), (356, 806), (296, 808),
    (250, 798), (220, 778), (205, 740), (212, 694), (236, 648), (276, 602), (316, 564),
    (356, 532),
]
POINTE_1 = (399, 505)   # haut-gauche, derrière la lame gauche
POINTE_2 = (744, 340)   # haut-droite, à droite de la lame droite


def orbite():
    return ([(*POINTE_1, 'c')] + [(x, y, 's') for x, y in ORBITE_EXT] +
            [(*POINTE_2, 'c')] + [(x, y, 's') for x, y in ORBITE_INT])


# ---------------------------------------------------------------------------------------
# Géométrie


def unit(dx, dy):
    n = math.hypot(dx, dy) or 1.0
    return dx / n, dy / n


def expand_rounded(points):
    """Remplace chaque coin ('r', rayon) par trois ancrages lisses qui l'arrondissent."""
    out = []
    n = len(points)
    for i, (x, y, kind) in enumerate(points):
        if isinstance(kind, tuple):
            rad = kind[1]
            px, py, _ = points[i - 1]
            nx, ny, _ = points[(i + 1) % n]
            ux, uy = unit(px - x, py - y)
            vx, vy = unit(nx - x, ny - y)
            ax, ay = x + ux * rad, y + uy * rad
            bx, by = x + vx * rad, y + vy * rad
            mx, my = (ax + bx) / 4 + x / 2, (ay + by) / 4 + y / 2
            out += [(ax, ay, 's'), (mx, my, 's'), (bx, by, 's')]
        else:
            out.append((x, y, kind))
    return out


def path_d(points):
    """Contour fermé en Bézier cubiques (M … C … Z)."""
    pts = expand_rounded(points)
    n = len(pts)
    tangents = []
    for i, (x, y, kind) in enumerate(pts):
        px, py, _ = pts[i - 1]
        nx, ny, _ = pts[(i + 1) % n]
        if kind == 'c':
            tangents.append((unit(x - px, y - py), unit(nx - x, ny - y)))
        else:
            d = unit(nx - px, ny - py)
            tangents.append((d, d))
    d = [f'M{pts[0][0]:.1f} {pts[0][1]:.1f}']
    for i in range(n):
        x0, y0, _ = pts[i]
        x1, y1, _ = pts[(i + 1) % n]
        chord = math.hypot(x1 - x0, y1 - y0) / 3
        (ox, oy) = tangents[i][1]
        (ix, iy) = tangents[(i + 1) % n][0]
        d.append(f'C{x0 + ox * chord:.1f} {y0 + oy * chord:.1f} '
                 f'{x1 - ix * chord:.1f} {y1 - iy * chord:.1f} {x1:.1f} {y1:.1f}')
    return ' '.join(d) + ' Z'


def shift(points, dx=0.0, dy=0.0, where=lambda x, y: True):
    return [(x + dx, y + dy, k) if where(x, y) else (x, y, k) for x, y, k in points]


def offset_normal(points, amount):
    """Déplace chaque ancrage lisse le long de la normale sortante (contour fermé)."""
    n = len(points)
    area = sum(points[i][0] * points[(i + 1) % n][1] - points[(i + 1) % n][0] * points[i][1]
               for i in range(n))
    sign = 1 if area > 0 else -1
    out = []
    for i, (x, y, k) in enumerate(points):
        px, py, _ = points[i - 1]
        nx, ny, _ = points[(i + 1) % n]
        tx, ty = unit(nx - px, ny - py)
        a = amount(x, y) if callable(amount) else amount
        # normale sortante : rotation de la tangente selon le sens du contour
        out.append((x + ty * a * sign, y - tx * a * sign, k) if k == 's' else (x, y, k))
    return out


# ---------------------------------------------------------------------------------------
# Silhouettes pour le verre
# Règles (references/shapes.md) : aucun trait < 5 % de la largeur (~53 px ici), biseau ≈
# 14 px qui grossit chaque pièce vers l'extérieur, pointes adoucies.


def lames_verre(ecart=52, remonte=0):
    """Lames un peu écartées (liseré de 32 → 52 px) ; bas éventuellement remontés."""
    g = [(x - (10 if x >= 586 else 0), y, k) for x, y, k in LAME_G]
    d = [(x + (10 if x <= 618 else 0), y, k) for x, y, k in LAME_D]
    g = [(x, y - remonte if y > 700 else y, k) for x, y, k in g]
    d = [(x, y - remonte if y > 600 else y, k) for x, y, k in d]
    g[0] = (g[0][0], g[0][1], ('r', 10))        # coins bas adoucis pour le biseau
    g[-1] = (g[-1][0], g[-1][1], ('r', 10))
    d[0] = (d[0][0], d[0][1], ('r', 10))
    d[1] = (d[1][0], d[1][1], ('r', 12))        # pointe haute de la lame droite
    d[-1] = (d[-1][0], d[-1][1], ('r', 10))
    return g, d


def aile_verre(descend=0):
    """Pointe de la queue émoussée, coin droit aigu arrondi."""
    a = [(x, y + descend, k) for x, y, k in AILE]
    a[0] = (406, 986 + descend, ('r', 16))      # queue : pointe tronquée puis arrondie
    a[1] = (407, 950 + descend, 's')
    a[9] = (1100, 700 + descend, ('r', 26))     # coin droit (≈ 40°)
    return a


def orbite_verre(ext=14, inte=10, trim=3, bout=18):
    """Orbite épaissie (bande ≈ 28 → ≈ 52 px) : bord extérieur poussé de `ext`, bord
    intérieur rentré de `inte`. Les deux pointes, trop fines, sont raccourcies de `trim`
    ancrages et arrondies (embout avancé de `bout` px). Variante D (fidélité) : trim=1,
    pointes presque entières, bande moins épaissie."""
    ext_pts = [(x, y, 's') for x, y in ORBITE_EXT[trim:len(ORBITE_EXT) - trim]]
    int_pts = [(x, y, 's') for x, y in ORBITE_INT[trim:len(ORBITE_INT) - trim]]
    closed = ext_pts + int_pts
    nb = len(ext_pts)
    out = []
    n = len(closed)
    area = sum(closed[i][0] * closed[(i + 1) % n][1] - closed[(i + 1) % n][0] * closed[i][1]
               for i in range(n))
    sign = 1 if area > 0 else -1
    for i, (x, y, k) in enumerate(closed):
        px, py, _ = closed[i - 1]
        nx, ny, _ = closed[(i + 1) % n]
        tx, ty = unit(nx - px, ny - py)
        a = ext if i < nb else inte
        out.append((x + ty * a * sign, y - tx * a * sign, k))
    # embouts arrondis : un ancrage au milieu de chaque extrémité, un peu en avant
    def cap(p_ext, p_int, before):
        mx, my = (p_ext[0] + p_int[0]) / 2, (p_ext[1] + p_int[1]) / 2
        bx, by = before
        ux, uy = unit(mx - bx, my - by)
        return (mx + ux * bout, my + uy * bout, 's')
    head = cap(out[0], out[-1], ((out[1][0] + out[-2][0]) / 2, (out[1][1] + out[-2][1]) / 2))
    tail = cap(out[nb - 1], out[nb], ((out[nb - 2][0] + out[nb + 1][0]) / 2,
                                      (out[nb - 2][1] + out[nb + 1][1]) / 2))
    return [head] + out[:nb] + [tail] + out[nb:]


# ---------------------------------------------------------------------------------------
# Sorties

VIEWBOX = '62 150 1142 888'   # bornes du logo (102–1164 × 190–998) + marge de 40 px


def svg_glass(contours, note):
    d = ' '.join(path_d(c) for c in contours)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{VIEWBOX}">\n'
            f'<!-- {note} -->\n<path fill-rule="evenodd" fill="#000" d="{d}"/>\n</svg>\n')


def svg_logo():
    lg, ld, ai, ob = (path_d(p) for p in (LAME_G, LAME_D, AILE, orbite()))
    # Reflets cyan le long de l'arête droite de chaque lame.
    reflet_g = path_d([(548, 259, 'c'), (574, 281, 's'), (586, 312, 's'), (586, 640, 'c'),
                       (566, 560, 's'), (560, 420, 's'), (556, 320, 's')])
    reflet_d = path_d([(746, 387, 'c'), (770, 420, 's'), (778, 455, 's'), (778, 600, 'c'),
                       (762, 540, 's'), (760, 460, 's')])
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="{VIEWBOX}" role="img" aria-labelledby="t">
<title id="t">Legacy Corporation</title>
<defs>
  <linearGradient id="lg" x1="0" y1="190" x2="0" y2="776" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="#0087fd"/><stop offset=".45" stop-color="#0033a8"/><stop offset="1" stop-color="#00003a"/>
  </linearGradient>
  <linearGradient id="ld" x1="0" y1="300" x2="0" y2="698" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="#0060e6"/><stop offset=".5" stop-color="#0047cb"/><stop offset="1" stop-color="#030369"/>
  </linearGradient>
  <linearGradient id="rf" x1="0" y1="260" x2="0" y2="640" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="#19b5ff"/><stop offset=".55" stop-color="#0a6ff0" stop-opacity=".55"/><stop offset="1" stop-color="#0a3cc0" stop-opacity="0"/>
  </linearGradient>
  <linearGradient id="ob" x1="103" y1="0" x2="1164" y2="0" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="#00186e"/><stop offset=".09" stop-color="#0050dc"/>
    <stop offset=".24" stop-color="#062a9a"/><stop offset=".29" stop-color="#6e3324"/>
    <stop offset=".37" stop-color="#f56001"/><stop offset=".47" stop-color="#fda802"/>
    <stop offset=".57" stop-color="#feca13"/><stop offset=".7" stop-color="#feb902"/>
    <stop offset=".84" stop-color="#ff8000"/><stop offset="1" stop-color="#ffd23a"/>
  </linearGradient>
  <radialGradient id="ob-or" cx="1112" cy="318" r="150" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="#ffe347"/><stop offset="1" stop-color="#ffc21a" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="ob-cyan" cx="212" cy="736" r="110" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="#19b5ff"/><stop offset="1" stop-color="#19b5ff" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="ai" x1="560" y1="900" x2="1060" y2="700" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="#000a5c"/><stop offset=".42" stop-color="#0a2fb0"/>
    <stop offset=".6" stop-color="#3a10d8"/><stop offset="1" stop-color="#9e00fd"/>
  </linearGradient>
</defs>
<path fill="url(#ob)" d="{ob}"/>
<path fill="url(#ob-or)" d="{ob}"/>
<path fill="url(#ob-cyan)" d="{ob}"/>
<path fill="url(#lg)" d="{lg}"/>
<path fill="url(#rf)" d="{reflet_g}"/>
<path fill="url(#ld)" d="{ld}"/>
<path fill="url(#rf)" d="{reflet_d}"/>
<path fill="url(#ai)" d="{ai}"/>
</svg>
'''


def svg_mark():
    """Monochrome, même dessin, avec l'orbite et les liserés juste assez épais pour 24 px."""
    g, d = lames_verre(remonte=18)
    contours = [g, d, aile_verre(descend=14), orbite_verre(ext=14, inte=6)]
    dd = ' '.join(path_d(c) for c in contours)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{VIEWBOX}">\n'
            f'<path fill-rule="evenodd" fill="currentColor" d="{dd}"/>\n</svg>\n')


def main():
    write = lambda name, text: (BRAND / name).write_text(text, encoding='utf-8')
    write('legacy-logo.svg', svg_logo())
    write('legacy-mark.svg', svg_mark())
    g, d = lames_verre()
    write('legacy-symbol-glass-A.svg', svg_glass(
        [g, d, aile_verre()], 'A : deux lames + aile, sans orbite'))
    g, d = lames_verre(remonte=30)
    write('legacy-symbol-glass.svg', svg_glass(
        [g, d, orbite_verre(), aile_verre(descend=26)],
        'Variante B retenue le 2026-11-19 : lames + orbite + aile, quatre solides séparés'))
    g, d = lames_verre(remonte=30)
    write('legacy-symbol-glass-D.svg', svg_glass(
        [g, d, orbite_verre(ext=10, inte=8, trim=1, bout=10), aile_verre(descend=26)],
        'D (2026-11-20, fidélité) : comme B, orbite aux pointes presque entières et moins épaissie'))
    g, d = lames_verre(remonte=18)
    write('legacy-symbol-glass-E.svg', svg_glass(
        [g, d, orbite_verre(ext=10, inte=8, trim=0, bout=8), aile_verre(descend=16)],
        "E (2026-11-20, fidélité maximale) : pointes de l’orbite entières, lames et aile moins décalées"))
    write('legacy-symbol-glass-C.svg', svg_glass(
        [orbite_verre(ext=14, inte=14), aile_verre(descend=26)], 'C : orbite + aile'))
    print('écrit : legacy-logo.svg, legacy-mark.svg, legacy-symbol-glass.svg (B), -A/-C (archives)')


if __name__ == '__main__':
    main()
