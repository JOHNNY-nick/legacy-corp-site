"""Plus petit jour entre les solides séparés d'un SVG de forme (outil de dev).

    python qa/tools/jours_svg.py forme.svg [autre.svg ...]

Affiche, pour chaque paire de contours, la distance minimale (unités du SVG) rapportée à
la largeur de la forme, pour juger si le biseau du verre peut refermer un jour.
"""
from __future__ import annotations

import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'engine/tools'))
import make_shape as m  # noqa: E402

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
for path in sys.argv[1:]:
    cs = m.read_svg(path)
    xs = [p[0] for c in cs for p in c]
    width = max(xs) - min(xs)
    print(f'{path} : largeur {width:.0f}')
    for i in range(len(cs)):
        for j in range(i + 1, len(cs)):
            d = min(math.hypot(p[0] - q[0], p[1] - q[1]) for p in cs[i][::2] for q in cs[j][::2])
            print(f'  contours {i}-{j} : jour {d:5.1f} ({d / width:.1%})')
