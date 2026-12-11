"""Contraste WCAG 2.x, formule unique des outils de QA (phase 10, outil de dev uniquement).

Luminance relative (seuil sRGB 0,04045, valeur de la norme IEC 61966-2-1 reprise par WCAG 2.2),
rapport de contraste, lecture d'une couleur CSS calculée (`rgb()` / `rgba()`), seuil requis
(3:1 au-delà de 24 px ou de 18,66 px en gras, 4,5:1 sinon).
"""
from __future__ import annotations


def lum(rgb) -> float:
    def ch(c):
        c = c / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb[:3]
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def ratio_lum(a: float, b: float) -> float:
    """Rapport entre deux luminances."""
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def ratio_rgb(a, b) -> float:
    """Rapport entre deux couleurs RGB."""
    return ratio_lum(lum(a), lum(b))


def parse_color(css: str) -> tuple[list[float], float]:
    """`rgb(1, 2, 3)`, `rgba(1, 2, 3, 0.5)` ou `rgb(1 2 3 / 0.5)` → ([r, g, b], alpha)."""
    nums = css[css.index('(') + 1:css.index(')')].replace('/', ' ').replace(',', ' ').split()
    rgb = [float(v) for v in nums[:3]]
    return rgb, (float(nums[3]) if len(nums) > 3 else 1.0)


def required(size: float, weight: int) -> float:
    large = size >= 24 or (size >= 18.66 and weight >= 700)
    return 3.0 if large else 4.5
