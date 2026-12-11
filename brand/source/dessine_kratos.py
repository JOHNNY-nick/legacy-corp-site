"""Redessin vectoriel du logo Kratos (phase 07). Bibliothèque standard uniquement.

    python brand/source/dessine_kratos.py

Source : brand/kratos-logo-source.png (1536 × 1024 px, image générée, rendue avec ombres et
reflets ; jamais modifiée). Les ancrages sont relevés à la main sur une carte des contours
de l'image (mêmes coordonnées en pixels) ; les courbes sont les Bézier cubiques lissées de
brand/source/dessine_logo.py ('s' lisse, 'c' coin net, ('r', rayon) coin arrondi).

Le logo : deux rubans pliés qui s'emboîtent en losange autour d'un passage en S.
- RUBAN_H (haut droite) : pointe haute arrondie, bord droit, repli qui redescend en pointe
  fine, bord intérieur du passage, pointe gauche arrondie.
- RUBAN_B (bas gauche) : presque son symétrique par rapport au centre (pas exactement : les
  pointes du passage sont décalées).
Chaque ruban a une face avant (claire) et une face repliée (sombre), séparées par le pli.

Écrit :
  brand/kratos-logo.svg            logo à plat : deux rubans en dégradé cuivre → grenat
  brand/kratos-mark.svg            monochrome (currentColor), les deux silhouettes
  brand/kratos-symbol-glass-{A,B,C}.svg   silhouettes pour le verre (deux solides séparés)
"""
from __future__ import annotations

import importlib.util
import math
import pathlib

BRAND = pathlib.Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location('dessine_logo', BRAND / 'source' / 'dessine_logo.py')
_logo = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_logo)
path_d = _logo.path_d

OX, OY = 430, 140          # ancrages relevés sur un recadrage (430, 140) de l'image source


def at(points):
    return [(x + OX, y + OY, k) for x, y, k in points]


# ---- ancrages (recadrage 430, 140) ------------------------------------------------------
RUBAN_H = at([
    (352, 20, ('r', 38)),                       # pointe haute
    (470, 110, 's'), (560, 200, 's'), (620, 280, 's'), (646, 350, 's'),   # bord droit
    (640, 420, 's'), (600, 475, 's'),           # repli qui redescend
    (510, 542, ('r', 10)),                      # pointe basse (fine)
    (503, 460, 's'), (496, 390, 's'), (472, 345, 's'), (418, 305, 's'),   # bord du passage
    (342, 262, 's'), (268, 212, 's'), (232, 188, 's'),
    (214, 140, ('r', 26)),                      # pointe gauche
    (270, 75, 's'),
])
# Face repliée du ruban haut : sous le pli (ligne claire de la face avant).
PLI_H = at([
    (232, 188, 'c'), (330, 222, 's'), (430, 252, 's'), (520, 283, 's'), (590, 315, 's'),
    (642, 352, 'c'),
    (640, 420, 's'), (600, 475, 's'), (510, 542, ('r', 10)),
    (503, 460, 's'), (496, 390, 's'), (472, 345, 's'), (418, 305, 's'), (342, 262, 's'),
    (268, 212, 's'),
])
RUBAN_B = at([
    (150, 215, ('r', 10)),                      # pointe haute (fine)
    (175, 265, 's'), (215, 305, 's'), (280, 345, 's'), (355, 380, 's'),   # bord du passage
    (420, 420, 's'), (458, 465, 's'), (468, 520, 's'),
    (462, 580, 's'), (435, 625, 's'),           # angle droit arrondi
    (325, 673, ('r', 36)),                      # pointe basse
    (185, 555, 's'), (110, 470, 's'),           # bord bas gauche
    (35, 348, ('r', 30)),                       # pointe gauche
    (95, 268, 's'),
])
PLI_B = at([
    (52, 380, 'c'), (150, 405, 's'), (260, 415, 's'), (350, 430, 's'), (420, 458, 's'),
    (464, 500, 'c'),
    (468, 520, 's'), (462, 580, 's'), (435, 625, 's'), (325, 673, ('r', 36)),
    (185, 555, 's'), (110, 470, 's'),
])

# Couleurs relevées sur l'image (moyennes 13 × 13 px), aplaties en dégradés.
CUIVRE_CLAIR, CUIVRE, ORANGE = '#eaa152', '#cf7130', '#dc5a28'
GRENAT, GRENAT_SOMBRE = '#8c1a14', '#5a0208'


def logo_svg() -> str:
    vb = '440 145 680 720'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" role="img" aria-label="Kratos">
<title>Kratos</title>
<!-- Logo Kratos à plat, redessiné à la main d'après brand/kratos-logo-source.png
     (brand/source/dessine_kratos.py). Deux rubans en dégradé cuivre → grenat. -->
<defs>
  <linearGradient id="kh" gradientUnits="userSpaceOnUse" x1="780" y1="160" x2="1000" y2="560">
    <stop offset="0" stop-color="{CUIVRE_CLAIR}"/><stop offset=".55" stop-color="{CUIVRE}"/><stop offset="1" stop-color="{GRENAT}"/>
  </linearGradient>
  <linearGradient id="kh2" gradientUnits="userSpaceOnUse" x1="760" y1="380" x2="960" y2="680">
    <stop offset="0" stop-color="{GRENAT_SOMBRE}"/><stop offset="1" stop-color="{ORANGE}"/>
  </linearGradient>
  <linearGradient id="kb" gradientUnits="userSpaceOnUse" x1="600" y1="355" x2="480" y2="500">
    <stop offset="0" stop-color="{ORANGE}"/><stop offset="1" stop-color="{GRENAT}"/>
  </linearGradient>
  <linearGradient id="kb2" gradientUnits="userSpaceOnUse" x1="520" y1="520" x2="820" y2="800">
    <stop offset="0" stop-color="{GRENAT_SOMBRE}"/><stop offset="1" stop-color="{GRENAT}"/>
  </linearGradient>
</defs>
<path fill="url(#kh)" d="{path_d(RUBAN_H)}"/>
<path fill="url(#kh2)" d="{path_d(PLI_H)}"/>
<path fill="url(#kb)" d="{path_d(RUBAN_B)}"/>
<path fill="url(#kb2)" d="{path_d(PLI_B)}"/>
</svg>
'''


def mark_svg() -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="440 145 680 720" fill="currentColor">
<!-- Kratos, monochrome : les deux rubans (brand/source/dessine_kratos.py) -->
<path d="{path_d(RUBAN_H)}"/>
<path d="{path_d(RUBAN_B)}"/>
</svg>
'''


# ---- silhouettes pour le verre ----------------------------------------------------------
# Règles (references/shapes.md) : deux solides séparés (un fragment par ruban), aucun trait
# sous 5 % de la largeur (≈ 31 px ici), pointes fines adoucies, passage central assez large.
# Méthode : chaque ruban est échantillonné finement (mêmes Bézier que le logo), le passage
# est élargi là où il est plus étroit que PASSAGE (recul des deux bords, lissé), puis chaque
# pointe fine est coupée là où le ruban atteint la largeur TIP et fermée par un demi-cercle.

def unit(dx, dy):
    n = math.hypot(dx, dy) or 1.0
    return dx / n, dy / n


def sample(points, steps=24):
    """Polyligne dense du contour fermé (même construction que path_d)."""
    pts = _logo.expand_rounded(points)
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
    out = []
    for i in range(n):
        x0, y0, _ = pts[i]
        x1, y1, _ = pts[(i + 1) % n]
        chord = math.hypot(x1 - x0, y1 - y0) / 3
        ox, oy = tangents[i][1]
        ix, iy = tangents[(i + 1) % n][0]
        c1 = (x0 + ox * chord, y0 + oy * chord)
        c2 = (x1 - ix * chord, y1 - iy * chord)
        for s in range(steps):
            t = s / steps
            a, b, c, d = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3
            out.append((a * x0 + b * c1[0] + c * c2[0] + d * x1, a * y0 + b * c1[1] + c * c2[1] + d * y1))
    return out


def resample(poly, step=2.0):
    out = []
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        k = max(1, int(math.dist(a, b) / step))
        out += [(a[0] + (b[0] - a[0]) * j / k, a[1] + (b[1] - a[1]) * j / k) for j in range(k)]
    return out


def signed_area(poly):
    return sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
               for i in range(len(poly))) / 2


def dist_to_poly(p, poly):
    best = 1e9
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = dx * dx + dy * dy or 1e-9
        t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L))
        best = min(best, math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy))
    return best


def smooth(poly, weights, passes=6):
    """Lissage laplacien, seulement là où le contour a été déplacé (poids > 0)."""
    n = len(poly)
    for _ in range(passes):
        poly = [((poly[i - 1][0] + poly[i][0] * 2 + poly[(i + 1) % n][0]) / 4,
                 (poly[i - 1][1] + poly[i][1] * 2 + poly[(i + 1) % n][1]) / 4) if weights[i] > 0 else poly[i]
                for i in range(n)]
    return poly


def widen(a, b, passage):
    """Recule le bord de `a` qui fait face à `b` pour que le passage atteigne `passage`."""
    if passage <= 0:
        return a, [0] * len(a)
    sign = 1 if signed_area(a) > 0 else -1
    n = len(a)
    moves = []
    for i, p in enumerate(a):
        d = dist_to_poly(p, b)
        moves.append(max(0.0, (passage - d) / 2))
    # étale les reculs (fenêtre glissante) pour une transition douce, sans marche
    w = 18
    spread = [max(moves[(i + k) % n] * (1 - abs(k) / (w + 1)) for k in range(-w, w + 1)) for i in range(n)]
    out = []
    for i, (x, y) in enumerate(a):
        px, py = a[i - 1]
        nx, ny = a[(i + 1) % n]
        tx, ty = unit(nx - px, ny - py)
        m = spread[i]
        out.append((x - ty * m * sign, y + tx * m * sign))   # vers l'intérieur du ruban
    return smooth(out, spread), spread


def cut_tip(poly, tip, width):
    """Coupe la pointe la plus proche de `tip` là où le ruban mesure `width`, ferme en arc."""
    n = len(poly)
    k = min(range(n), key=lambda i: math.dist(poly[i], tip))
    # largeur en travers : d'un point d'un côté de la pointe au point le plus proche de l'autre
    for s in range(1, n // 3):
        i = (k - s) % n
        j_off = min(range(1, n // 3), key=lambda t: math.dist(poly[i], poly[(k + t) % n]))
        if math.dist(poly[i], poly[(k + j_off) % n]) >= width:
            break
    a, b = poly[i], poly[(k + j_off) % n]
    centre = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    r = math.dist(a, b) / 2
    # demi-cercle de diamètre ab, du côté de la pointe d'origine
    nx, ny = unit(-(b[1] - a[1]), b[0] - a[0])
    if math.dist((centre[0] + nx * r, centre[1] + ny * r), tip) > math.dist((centre[0] - nx * r, centre[1] - ny * r), tip):
        nx, ny = -nx, -ny
    ux, uy = unit(a[0] - centre[0], a[1] - centre[1])
    arc = []
    for q in range(1, 16):
        th = math.pi * q / 16                     # de a (0) à b (π), en passant par la bosse
        arc.append((centre[0] + r * (ux * math.cos(th) + nx * math.sin(th)),
                    centre[1] + r * (uy * math.cos(th) + ny * math.sin(th))))
    # contour : de b au reste du ruban jusqu'à a, puis l'arc de a vers b
    rest, idx = [], (k + j_off) % n
    while idx != i:
        rest.append(poly[idx])
        idx = (idx + 1) % n
    return rest + [a] + arc


TIP_H = (510 + OX, 542 + OY)     # pointe basse fine du ruban haut
TIP_B = (150 + OX, 215 + OY)     # pointe haute fine du ruban bas

VARIANTES = {
    # nom : (largeur mini du passage, largeur des pointes fines)  — en px de l'image source
    'A': (0, 34),       # au plus près du logo : pointes fines juste adoucies
    'B': (72, 42),      # passage d'au moins 72 px, pointes plus franches
    'C': (96, 52),      # passage d'au moins 96 px, pointes courtes et pleines
}


def glass_contours(name):
    passage, tip = VARIANTES[name]
    h = resample(sample(RUBAN_H))
    b = resample(sample(RUBAN_B))
    h2, _ = widen(h, b, passage)
    b2, _ = widen(b, h, passage)
    h2 = soften_near(resample(cut_tip(h2, TIP_H, tip)), TIP_H)
    b2 = soften_near(resample(cut_tip(b2, TIP_B, tip)), TIP_B)
    return h2, b2


def soften_near(poly, tip, radius=80, passes=40):
    """Lisse la jonction arc / ruban autour d'une pointe coupée (pas de bosse ni de cran)."""
    near = [1 if math.dist(p, tip) < radius else 0 for p in poly]
    return smooth(poly, near, passes)


def glass_svg(name: str) -> str:
    h, b = glass_contours(name)
    d = ' '.join('M' + ' L'.join(f'{x:.1f} {y:.1f}' for x, y in _simplify(c)) + ' Z' for c in (h, b))
    label = {'A': 'au plus près du logo', 'B': 'passage élargi', 'C': 'passage large, pointes pleines'}[name]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="440 145 680 720">\n'
            f'<!-- Kratos, silhouette pour le verre, variante {name} : {label} '
            f'(brand/source/dessine_kratos.py). Deux solides séparés. -->\n'
            f'<path fill-rule="evenodd" fill="#000" d="{d}"/>\n</svg>\n')


def _simplify(poly, eps=0.35):
    """Douglas-Peucker sur contour fermé."""
    def rdp(pts):
        if len(pts) < 3:
            return pts
        a, b = pts[0], pts[-1]
        ab = math.dist(a, b) or 1e-9
        idx, dmax = 0, -1.0
        for k in range(1, len(pts) - 1):
            p = pts[k]
            dd = abs((b[0] - a[0]) * (a[1] - p[1]) - (a[0] - p[0]) * (b[1] - a[1])) / ab
            if dd > dmax:
                idx, dmax = k, dd
        if dmax <= eps:
            return [a, b]
        return rdp(pts[:idx + 1])[:-1] + rdp(pts[idx:])
    far = max(range(len(poly)), key=lambda k: math.dist(poly[0], poly[k]))
    return rdp(poly[:far + 1])[:-1] + rdp(poly[far:] + [poly[0]])[:-1]


def passage_min(name):
    h, b = glass_contours(name)
    return min(dist_to_poly(p, b) for p in h[::3])


if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    (BRAND / 'kratos-logo.svg').write_text(logo_svg(), encoding='utf-8')
    (BRAND / 'kratos-mark.svg').write_text(mark_svg(), encoding='utf-8')
    for v in VARIANTES:
        (BRAND / f'kratos-symbol-glass-{v}.svg').write_text(glass_svg(v), encoding='utf-8')
        print(f'variante {v} : passage mini {passage_min(v):.0f} px, pointes {VARIANTES[v][1]} px')
    print('brand/kratos-logo.svg, brand/kratos-mark.svg, brand/kratos-symbol-glass-{A,B,C}.svg')


