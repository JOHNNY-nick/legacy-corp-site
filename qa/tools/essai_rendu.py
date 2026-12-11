"""Essai de réglages de rendu sans modifier les fichiers (outil de dev) : sert au navigateur une
copie d'app.js où des remplacements de texte sont appliqués, puis mesure la fluidité.

    python qa/tools/essai_rendu.py URL "ancien=>nouveau" [...] [--label nom]
"""
from __future__ import annotations

import argparse
import pathlib
import sys

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import fluidite  # noqa: E402

sys.stdout.reconfigure(encoding='utf-8', errors='replace')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('url'); ap.add_argument('subs', nargs='*'); ap.add_argument('--label', default='')
    a = ap.parse_args()
    subs = [s.split('=>', 1) for s in a.subs]
    original = fluidite.sync_playwright

    def patched():
        cm = original()
        class Wrap:
            def __enter__(self):
                p = cm.__enter__()
                launch = p.chromium.launch
                def launch2(**kw):
                    b = launch(**kw)
                    new_context = b.new_context
                    def ctx2(**k):
                        c = new_context(**k)
                        def handle(route):
                            r = route.fetch(); body = r.text()
                            for old, new in subs:
                                assert old in body, old
                                body = body.replace(old, new)
                            route.fulfill(response=r, body=body)
                        c.route('**/shared/js/app.js*', handle)
                        return c
                    b.new_context = ctx2
                    return b
                p.chromium.launch = launch2
                return p
            def __exit__(self, *e): return cm.__exit__(*e)
        return Wrap()
    fluidite.sync_playwright = patched
    fluidite.run(a.url, '', a.label)


if __name__ == '__main__':
    main()
