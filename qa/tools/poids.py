"""Poids transféré des pages (outil de dev uniquement, Playwright + CDP).

    python qa/tools/poids.py http://127.0.0.1:5180/ --out qa/captures/phase-10 --label avant

Scénarios : accueil hors cache, puis Kratos (page 3D) et FAQ (page éditoriale) avec le
cache chaud. Pour chaque ressource : octets transférés en local (serve.py ne compresse
pas) et poids estimé compressé (gzip -9 et brotli -11, ce que fait l'hébergeur pour les
textes ; images et polices WOFF2 comptées telles quelles). Cibles du cahier technique §5 :
1ʳᵉ page < 2 Mo, pages suivantes < 150 Ko.
"""
from __future__ import annotations

import argparse
import gzip
import json
import pathlib
import sys
import urllib.request
from urllib.parse import urljoin, urlparse

import brotli
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from captures import LAUNCH_ARGS  # noqa: E402

TEXT = ('text/', 'application/javascript', 'application/json', 'image/svg', 'application/xml',
        'font/ttf', 'application/x-font-ttf', 'font/sfnt')     # compressibles par l'hébergeur
SCENARIOS = [('accueil (hors cache)', '', True), ('kratos (cache chaud)', 'kratos/', False),
             ('faq (cache chaud)', 'faq/', False)]
TARGETS = {True: 2_000_000, False: 150_000}


def compressed(body: bytes, ctype: str, path: str) -> tuple[int, int]:
    if any(ctype.startswith(t) for t in TEXT) or path.endswith('.ttf'):
        return len(gzip.compress(body, 9)), len(brotli.compress(body, quality=11))
    return len(body), len(body)


def measure(base: str) -> list[dict]:
    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=LAUNCH_ARGS['chromium'])
        ctx = browser.new_context(viewport={'width': 1440, 'height': 900})
        page = ctx.new_page()
        cdp = ctx.new_cdp_session(page)
        cdp.send('Network.enable')
        cdp.send('Network.clearBrowserCache')
        for label, path, cold in SCENARIOS:
            entries: dict[str, dict] = {}
            cdp.on('Network.responseReceived', lambda e, d=entries: d.setdefault(e['requestId'], {}).update(
                url=e['response']['url'], type=e['response'].get('mimeType', ''),
                cached=e['response'].get('fromDiskCache') or e['response'].get('fromMemoryCache')
                or e['response'].get('status') == 304))
            cdp.on('Network.loadingFinished', lambda e, d=entries: d.setdefault(e['requestId'], {}).update(
                transferred=e['encodedDataLength']))
            cdp.on('Network.requestServedFromCache', lambda e, d=entries: d.setdefault(e['requestId'], {}).update(
                cached=True))
            page.goto(urljoin(base, path), wait_until='load')
            page.wait_for_timeout(7000)                 # moteur, polices, images différées
            rows = []
            for e in entries.values():
                if 'url' not in e or urlparse(e['url']).scheme not in ('http', 'https'):
                    continue
                cached = bool(e.get('cached')) or e.get('transferred', 0) < 300 and not cold
                body = b''
                if not cached:
                    with urllib.request.urlopen(e['url']) as r:
                        body = r.read()
                gz, br = compressed(body, e['type'], urlparse(e['url']).path) if body else (0, 0)
                rows.append(dict(url=urlparse(e['url']).path, type=e['type'], cached=cached,
                                 local=0 if cached else e.get('transferred', len(body)), gzip=gz, brotli=br))
            rows.sort(key=lambda r: -r['local'])
            results.append(dict(scenario=label, cold=cold, rows=rows,
                                local=sum(r['local'] for r in rows), gzip=sum(r['gzip'] for r in rows),
                                brotli=sum(r['brotli'] for r in rows)))
            cdp.remove_all_listeners() if hasattr(cdp, 'remove_all_listeners') else None
        browser.close()
    return results


def ko(n: int) -> str:
    return f'{n / 1000:,.1f}'.replace(',', ' ').replace('.', ',')


def markdown(results: list[dict], label: str) -> str:
    out = [f'# Poids transféré — {label}', '']
    for r in results:
        target = TARGETS[r['cold']]
        verdict = 'OK' if r['brotli'] < target else 'AU-DESSUS'
        out += [f"## {r['scenario']}", '',
                f"Total : local {ko(r['local'])} Ko ; gzip {ko(r['gzip'])} Ko ; brotli {ko(r['brotli'])} Ko "
                f"(cible < {ko(target)} Ko : **{verdict}**)", '',
                '| Ressource | Type | Local (Ko) | gzip (Ko) | brotli (Ko) |', '|---|---|---:|---:|---:|']
        out += [f"| `{x['url']}` | {x['type']} | {'cache' if x['cached'] else ko(x['local'])} | "
                f"{ko(x['gzip'])} | {ko(x['brotli'])} |" for x in r['rows']]
        out.append('')
    return '\n'.join(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('url')
    ap.add_argument('--out', default='qa/captures/phase-10')
    ap.add_argument('--label', default='mesure')
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding='utf-8')
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    results = measure(a.url if a.url.endswith('/') else a.url + '/')
    (out / f'poids-{a.label}.json').write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding='utf-8')
    md = markdown(results, a.label)
    (out / f'poids-{a.label}.md').write_text(md, encoding='utf-8')
    for r in results:
        print(f"{r['scenario']:24} local {ko(r['local']):>9} Ko  gzip {ko(r['gzip']):>8} Ko  brotli {ko(r['brotli']):>8} Ko")
    return 0


if __name__ == '__main__':
    sys.exit(main())
