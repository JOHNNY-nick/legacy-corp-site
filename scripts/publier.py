"""Publication de dist/ (prévisualisation sur Vercel ; mise en ligne finale sur Cloudflare Pages).

    python engine/tools/build_all.py --preview && python scripts/publier.py "message"   # prévisualisation Vercel (noindex)
    python scripts/publier.py "message" --cible cloudflare --projet NOM  # Cloudflare Pages (final)
    python scripts/publier.py "message" --cible cloudflare --projet NOM --essai   # prépare, n'envoie rien
    python engine/tools/build_all.py --demo && python scripts/publier.py "message" --cible cloudflare-demo --projet NOM
                                                       # démo évaluée par le professeur (2026-12-02)

Hébergeur final : **Cloudflare Pages**, offre gratuite (décision du 2026-12-01 ; l'offre gratuite
Hobby de Vercel interdit l'usage commercial). La prévisualisation reste sur Vercel jusqu'à la mise
en ligne finale. Ce qui est propre à un hébergeur vit dans `hosting/<hébergeur>/` et n'est copié dans
dist/ qu'au moment de publier vers cet hébergeur : le build reste neutre.

- **vercel** (Hobby, usage non commercial : **prévisualisation de la démo seulement, jamais la
  version publique**) : refuse un dist/ qui ne vient pas de `build_all.py --preview` (noindex sur
  chaque page, robots.txt `Disallow: /`) et copie `hosting/vercel/vercel.json` (en-tête
  `X-Robots-Tag: noindex, nofollow`). Adresse : https://legacycorp.vercel.app/. dist/ est vidé à chaque build, la liaison au projet ne vit donc pas dans
  dist/.vercel mais ici (identifiants publics du projet, aucun secret) ; un .vercelignore exclut
  serve.py (serveur de dev).
- **cloudflare** : refuse un dist/ de prévisualisation ; copie `hosting/cloudflare/_redirects` et `_headers` dans dist/, puis
  `npx wrangler pages deploy dist --project-name NOM`. Wrangler (Node.js) s'authentifie par sa
  propre connexion (`npx wrangler login`) ou par CLOUDFLARE_API_TOKEN dans l'environnement :
  aucun jeton dans le projet. `--essai` prépare dist/ et affiche la commande sans rien envoyer.
  Les fonctions de `api/` ne partent pas avec dist/ : leur déploiement est décidé en fin de projet
  (docs/JOURNAL-licences.md, « À intégrer par la session Site », point 8).

- **cloudflare-demo** (2026-12-02) : démo non indexée, AVEC l'achat de démonstration (API en mode
  démonstration, sur la même adresse). Refuse tout dist/ qui ne vient pas de `build_all.py --demo`.
  Copie `hosting/cloudflare-demo/_headers` (X-Robots-Tag) et `_routes.json` (fonctions limitées à
  /api/*) dans dist/, prépare build/deploy-demo/functions/api/[[path]].js (couche d'adaptation vers
  api/worker.mjs, docs/07 § 14 bis) et lance Wrangler depuis ce dossier, sur la branche de
  production du projet Pages (`--branch main`) : la démo garde l'adresse FIXE https://NOM.pages.dev.
  Ce n'est PAS la mise en ligne publique (décision explicite en phase 12).

**Règle du 2026-12-08 (incident du 2026-12-05)** : Wrangler lit le fichier wrangler.toml / .json / .jsonc
du dossier où il est lancé ET des dossiers parents. Le 2026-12-05, `wrangler pages project create`,
lancé depuis api/, a délégué la création à Workers, qui a lu api/wrangler.jsonc (Worker worker.mjs et
statiques ../dist) : Worker `legacycorp` créé et publié par erreur. Les commandes Wrangler pour Pages
partent donc TOUJOURS d'un dossier sans fichier wrangler.* (ni lui ni ses parents) : build/deploy-demo/
ou build/deploy-public/, contrôlés par `dossier_sans_config_wrangler` avant tout lancement, même en essai.

Dans tous les cas, le script retire d'abord de dist/ tout fichier local qui n'a rien à faire en
ligne (.vercel/, .wrangler/, .env*, .dev.vars, .gitignore).
"""
from __future__ import annotations

import argparse
import os
import pathlib
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
DIST = ROOT / 'dist'
HOSTING = ROOT / 'hosting'
VERCEL_PROJECT = {'VERCEL_ORG_ID': 'team_3qqOPLm5IMn9rsdPqN3t57EL', 'VERCEL_PROJECT_ID': 'prj_4XEFrImvTSwDuUpPJiCJLCLQVM7z'}
CLOUDFLARE_FILES = ('_redirects', '_headers')
DEMO_FILES = ('_headers', '_routes.json')
DEMO_STAGE = ROOT / 'build/deploy-demo'
PUBLIC_STAGE = ROOT / 'build/deploy-public'
WRANGLER_CONFIGS = ('wrangler.toml', 'wrangler.json', 'wrangler.jsonc')
WRANGLER = ROOT / 'api/node_modules/wrangler/bin/wrangler.js'
VERCEL_FILES = ('vercel.json',)
PREVIEW_URL = 'https://legacycorp.vercel.app/'


def clean_dist():
    for folder in ('.vercel', '.wrangler'):
        shutil.rmtree(DIST / folder, ignore_errors=True)
    for stray in list(DIST.glob('.env*')) + [DIST / '.dev.vars', DIST / '.gitignore', DIST / '.vercelignore']:
        stray.unlink(missing_ok=True)
    for name in CLOUDFLARE_FILES + VERCEL_FILES + DEMO_FILES:   # jamais la configuration d'un hébergeur chez l'autre
        (DIST / name).unlink(missing_ok=True)


def build_mode() -> str:
    """Édition du dist/ actuel, écrite par build_all.py (2026-12-02) : dev, preview, demo ou production."""
    marker = DIST / '.build-mode'
    return marker.read_text(encoding='utf-8').strip() if marker.exists() else 'inconnu'


def is_preview_build() -> bool:
    """dist/ construit avec --preview : noindex sur l'accueil et robots.txt en Disallow: /."""
    index = (DIST / 'index.html').read_text(encoding='utf-8')
    robots = (DIST / 'robots.txt').read_text(encoding='utf-8') if (DIST / 'robots.txt').exists() else ''
    return 'name="robots" content="noindex' in index and 'Disallow: /' in robots


def publish_vercel(message: str) -> int:
    # Vercel Hobby (usage non commercial) : prévisualisation de la démo seulement, jamais la version publique.
    if not is_preview_build() or build_mode() != 'preview':
        sys.exit('Refusé : la prévisualisation Vercel ne part que d\'un build --preview (noindex, sans achat). '
                 'Lancer python engine/tools/build_all.py --preview d\'abord.')
    for name in VERCEL_FILES:                  # X-Robots-Tag: noindex, nofollow sur toutes les adresses
        shutil.copyfile(HOSTING / 'vercel' / name, DIST / name)
    (DIST / '.vercelignore').write_text('serve.py\n.env*\n.vercel\n', encoding='utf-8')
    vercel = shutil.which('vercel') or 'vercel'
    cmd = [vercel, 'deploy', str(DIST), '--prod', '--yes', '--meta', f'message={message}']
    result = subprocess.run(cmd, env={**os.environ, **VERCEL_PROJECT})
    shutil.rmtree(DIST / '.vercel', ignore_errors=True)
    if result.returncode == 0:
        print(f'Prévisualisation (noindex) : {PREVIEW_URL}')
    return result.returncode


def dossier_sans_config_wrangler(folder: pathlib.Path) -> None:
    """Refuse de lancer Wrangler si `folder` ou l'un de ses parents contient un fichier wrangler.*
    (règle du 2026-12-08, voir l'en-tête)."""
    for d in (folder, *folder.parents):
        found = [n for n in WRANGLER_CONFIGS if (d / n).exists()]
        if found:
            sys.exit(f'Refusé : {d / found[0]} serait lu par Wrangler. Les commandes Wrangler pour Pages partent '
                     "d'un dossier sans fichier wrangler.* (ni lui ni ses parents) : règle du 2026-12-08.")


def publish_cloudflare(message: str, project: str, dry_run: bool) -> int:
    if is_preview_build() or build_mode() != 'production':   # la version publique ne part que d'un build --production
        sys.exit('Refusé : dist/ est un build --preview (noindex, bandeau). La mise en ligne part de '
                 'python engine/tools/build_all.py --production.')
    for name in CLOUDFLARE_FILES:
        shutil.copyfile(HOSTING / 'cloudflare' / name, DIST / name)
    # 2026-12-08 : Wrangler du projet, lancé depuis un dossier vide sans fichier wrangler.* (plus « npx » depuis
    # le dossier courant, qui pouvait lire une configuration voisine ou télécharger une autre version)
    shutil.rmtree(PUBLIC_STAGE, ignore_errors=True)
    PUBLIC_STAGE.mkdir(parents=True)
    dossier_sans_config_wrangler(PUBLIC_STAGE)
    cmd = [shutil.which('node') or 'node', str(WRANGLER), 'pages', 'deploy', str(DIST), '--project-name', project,
           '--commit-message', message, '--commit-dirty=true']
    if dry_run:                                # n'envoie rien ; serve.py reste (le serveur local en dépend)
        print('Essai : dist/ prêt pour Cloudflare Pages (' + ', '.join(CLOUDFLARE_FILES) + ' copiés ; '
              'serve.py serait retiré avant l\'envoi).')
        print(f'Commande qui serait lancée depuis {PUBLIC_STAGE.relative_to(ROOT).as_posix()} : ' + ' '.join(cmd))
        return 0
    if not WRANGLER.exists():
        sys.exit('Wrangler absent : cd api && npm install')
    (DIST / 'serve.py').unlink(missing_ok=True)   # serveur de dev : rien à faire en ligne
    return subprocess.run(cmd, cwd=PUBLIC_STAGE).returncode


def publish_cloudflare_demo(message: str, project: str, dry_run: bool) -> int:
    if build_mode() != 'demo' or not is_preview_build():
        sys.exit('Refusé : la démo Cloudflare ne part que d\'un build --demo (noindex, bandeau, achat de démonstration). '
                 'Lancer python engine/tools/build_all.py --demo d\'abord.')
    for name in DEMO_FILES:
        shutil.copyfile(HOSTING / 'cloudflare-demo' / name, DIST / name)
    functions = DEMO_STAGE / 'functions/api'
    shutil.rmtree(DEMO_STAGE, ignore_errors=True)
    functions.mkdir(parents=True)
    shutil.copyfile(HOSTING / 'cloudflare-demo/functions/api/[[path]].js', functions / '[[path]].js')
    dossier_sans_config_wrangler(DEMO_STAGE)
    cmd = [shutil.which('node') or 'node', str(WRANGLER), 'pages', 'deploy', str(DIST),
           '--project-name', project, '--branch', 'main', '--commit-message', message, '--commit-dirty=true']
    if dry_run:
        print('Essai : dist/ prêt pour la démo Cloudflare (' + ', '.join(DEMO_FILES) + ' copiés ; fonctions dans '
              f'{DEMO_STAGE.relative_to(ROOT).as_posix()}/functions ; serve.py serait retiré avant l\'envoi).')
        print(f'Commande qui serait lancée depuis {DEMO_STAGE.relative_to(ROOT).as_posix()} : ' + ' '.join(cmd))
        print(f'Adresse fixe attendue : https://{project}.pages.dev/')
        return 0
    if not WRANGLER.exists():
        sys.exit('Wrangler absent : cd api && npm install')
    (DIST / 'serve.py').unlink(missing_ok=True)
    return subprocess.run(cmd, cwd=DEMO_STAGE).returncode


def main() -> int:
    parser = argparse.ArgumentParser(description='Publie dist/ (Vercel en prévisualisation, Cloudflare Pages en final).')
    parser.add_argument('message', nargs='?', default='Publication')
    parser.add_argument('--cible', choices=('vercel', 'cloudflare', 'cloudflare-demo'), default='vercel')
    parser.add_argument('--projet', help='nom du projet Cloudflare Pages (obligatoire avec --cible cloudflare)')
    parser.add_argument('--essai', action='store_true', help='prépare dist/ et affiche la commande, sans rien envoyer')
    args = parser.parse_args()
    if not (DIST / 'index.html').exists():
        sys.exit('dist/ absent : lancer python engine/tools/build_all.py d\'abord')
    clean_dist()
    if args.cible in ('cloudflare', 'cloudflare-demo'):
        if not args.projet:
            sys.exit(f'--projet NOM obligatoire avec --cible {args.cible} (nom du projet Cloudflare Pages)')
        if args.cible == 'cloudflare-demo':
            return publish_cloudflare_demo(args.message, args.projet, args.essai)
        return publish_cloudflare(args.message, args.projet, args.essai)
    return publish_vercel(args.message)


if __name__ == '__main__':
    raise SystemExit(main())
