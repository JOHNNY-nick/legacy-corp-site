"""Test de la règle « boutique » du build --production (2026-12-03, outil de dev uniquement).

    python qa/tools/test_boutique_production.py

Vérifie build_all.shop_production_errors sans toucher aux fichiers du projet :
1. shop_mode "demonstration" + prix « indicatif » (catalogue actuel) → ACCEPTÉ ;
2. vente réelle (shop_mode "vente") + prix « indicatif » → REFUSÉ (mode et chaque prix) ;
3. vente réelle + prix réels (sans note) → REFUSÉ quand même (aucun vrai paiement décidé) ;
4. shop_mode absent → REFUSÉ.
Code de sortie 1 au moindre écart.
"""
import copy
import pathlib
import sys

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'engine/tools'))
import build_all as B  # noqa: E402

catalogue = B.load_catalogue()
real = copy.deepcopy(catalogue)
for product in real['products'].values():
    for edition in (product.get('editions') or {}).values():
        for price in edition['prices'].values():
            price.pop('note', None)

indicative = sum('indicatif' in str(p.get('note', '')).lower()
                 for pr in catalogue['products'].values() for ed in (pr.get('editions') or {}).values()
                 for p in ed['prices'].values())
cases = [
    ('démonstration + prix indicatifs → accepté', B.shop_production_errors('demonstration', catalogue), lambda e: e == []),
    ('vente réelle + prix indicatifs → refusé (mode + chaque prix)', B.shop_production_errors('vente', catalogue),
     lambda e: len(e) == 1 + indicative and sum('indicatif' in x for x in e) == indicative),
    ('vente réelle + prix réels → refusé (aucun vrai paiement décidé)', B.shop_production_errors('vente', real),
     lambda e: len(e) == 1 and 'shop_mode' in e[0]),
    ('shop_mode absent → refusé', B.shop_production_errors(None, catalogue), lambda e: any('shop_mode' in x for x in e)),
]
failed = 0
print(f'catalogue actuel : {indicative} prix « indicatif »')
for label, errors, ok in cases:
    good = ok(errors)
    failed += not good
    print(('OK    ' if good else 'ÉCHEC ') + label + ('' if good else f'  → {errors}'))
print(f'\n{len(cases) - failed}/{len(cases)} vérifications réussies')
sys.exit(1 if failed else 0)
