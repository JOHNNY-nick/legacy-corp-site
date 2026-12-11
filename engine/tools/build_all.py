"""Construit tout le site Legacy Corp (phase 04).

    python engine/tools/build_all.py                  # toutes les pages, build de développement
    python engine/tools/build_all.py --only accueil   # une seule page (+ shared/)
    python engine/tools/build_all.py --production     # mise en ligne : échoue s'il reste un placeholder
    python engine/tools/build_all.py --preview        # prévisualisation privée : noindex, bandeau,
                                                      # pages pas encore construites retirées des liens

Fusionne content/site.json et content/<page>.json (la page l'emporte), écrit chaque page
dans build/<page>/, puis assemble dist/ : une seule copie du moteur dans dist/shared/,
et pour chaque page index.html + config.js + assets/shapes/. Vérifie ensuite les jetons,
les liens internes, l'absence de ressource externe et les placeholders [PROVISOIRE].

Bibliothèque standard uniquement ; toutes les lectures et écritures en UTF-8.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import html
import json
import pathlib
import re
import shutil
import sys
import unicodedata
from html.parser import HTMLParser
from urllib.parse import quote

HERE = pathlib.Path(__file__).resolve().parent
ENGINE = HERE.parent
ROOT = ENGINE.parent
CONTENT = ROOT / 'content'
BUILD = ROOT / 'build'
DIST = ROOT / 'dist'

sys.path.insert(0, str(HERE))
import build_site  # noqa: E402  (fonctions du skill réutilisées telles quelles)

MARKER = '[PROVISOIRE]'
BADGE = '<span class="provisional">Provisoire</span>'
NBSP, NNBSP = chr(0xA0), chr(0x202F)   # espace insécable, fine insécable
DEV_EMAIL = 'contact@exemple.invalid'
HEX = re.compile(r'#[0-9a-fA-F]{6}')
HOME = 'accueil'
MAX_LINE = 18
# Pages prévues mais construites plus tard : lien accepté en développement (avertissement),
# refusé en production.
PLANNED = {'vision/', 'mentions-legales/', 'confidentialite/'}
LEGAL_LINKS = (('legal', 'mentions-legales/'), ('privacy', 'confidentialite/'), ('delivery', 'livraison/'),
               ('demo_terms', 'conditions/'))   # 2026-12-02 : CGV archivées, conditions de la démonstration
CATALOGUE = ROOT / 'api/_data/catalogue.json'   # seule source des prix (docs/07 § 6), lue au build (phase 10b)
# Prévisualisation (--preview) : fermée aux moteurs, signalée par un bandeau.
PREVIEW_ROBOTS = '<meta name="robots" content="noindex, nofollow">\n'
PREVIEW_BANNER = '<div class="preview-banner" role="note">Version de travail, ne pas diffuser</div>\n'
DEMO_BANNER = '<div class="preview-banner" role="note">Version de démonstration : non indexée, aucun paiement réel</div>\n'
# 2026-12-02 : trois éditions construites à partir des mêmes contenus.
#  - --preview (Vercel) : démo non indexée, SANS achat (aucune API) ;
#  - --demo (Cloudflare, adresse fixe du projet Pages) : démo non indexée, AVEC achat de démonstration ;
#  - --production (version publique) : sans les blocs « demo_only » (témoignages fictifs, maquettes).
SHOP_DISABLED = False          # vrai seulement pour --preview : mention à la place des boutons d'achat
PUBLIC_EDITION = False         # vrai pour --production : blocs « demo_only » retirés partout
SHARED_SOURCES = (('vendor', 'vendor'), ('css', 'css'), ('js/app.js', 'js/app.js'),
                  ('js/glass-cards.js', 'js/glass-cards.js'),   # verre 3D des fiches (pages éditoriales)
                  ('js/editorial.js', 'js/editorial.js'),       # écrans un par un + préchargeur (éditoriales)
                  ('js/cursor-trail.js', 'js/cursor-trail.js'), # traînée du curseur (toutes les pages)
                  ('js/lightbox.js', 'js/lightbox.js'),         # visionneuse des captures (2026-12-02)
                  ('js/boutique.js', 'js/boutique.js'),         # panier et paiement de démonstration (2026-12-02)
                  ('assets/fonts', 'assets/fonts'),
                  ('licenses/Space-Grotesk-OFL.txt', 'assets/fonts/OFL.txt'))   # OFL, condition 2 (phase 10)
# Phase 10 : seuls les WOFF2 partent dans dist/ ; les TTF restent des sources (fonts_woff2.py, images de partage)
SHARED_IGNORE = ('__pycache__', '*.pyc', '*.ttf')
FAVICON_FILL = '#0175F2'      # Bleu Legacy
FAVICON_BACKGROUND = None     # ou '#000B5C' (encre) : choix fait en QA à 16 px
FAVICON_PNG = ('favicon-32.png', 'apple-touch-icon.png', 'icon-512.png')   # brand/favicon/ (phase 10)

DEFAULTS = build_site.deep_merge(build_site.DEFAULTS, {
    'nav_label': 'Navigation principale',
    'footer_nav_label': 'Plan du site',
    'menu': 'Menu',
    'skip_link': 'Aller au contenu',              # lien d'évitement, visible au focus clavier (phase 10)
    'year': str(datetime.date.today().year),
})


class BuildError(Exception):
    pass


# ---- textes ------------------------------------------------------------------------------

def has_marker(value) -> bool:
    return isinstance(value, str) and MARKER in value


def rich(text: str) -> str:
    """Texte HTML du brief (contenu de confiance, <br> autorisé) ; le marqueur devient la pastille.
    Une esperluette nue (« Lyrics & Vocab ») devient &amp; ; une entité déjà écrite est gardée."""
    text = re.sub(r'&(?!#?\w+;)', '&amp;', str(text))
    # Typographie française : espace insécable avant « : », fine insécable avant « ; ! ? ».
    text = re.sub(r' :', NBSP + ':', text)
    text = re.sub(r' ([;!?])', NNBSP + '\\1', text)
    return re.sub(r'\s*\[PROVISOIRE\]', BADGE, text).strip()


def no_orphan(text: str) -> str:
    """Lie les deux derniers mots (avant un éventuel marqueur) : jamais un mot seul en
    dernière ligne d'un bénéfice."""
    return re.sub(r' (\S+\s*(?:\[PROVISOIRE\])?\s*)$', NBSP + '\\1', str(text).strip())


def attr(text: str, where: str) -> str:
    """Valeur placée dans un attribut : pas de balise possible, donc pas de marqueur."""
    if has_marker(text):
        raise BuildError(f'{where} : [PROVISOIRE] impossible dans un attribut (titre, description…). '
                         'Reformuler ou retirer le marqueur.')
    return html.escape(str(text), quote=True)


def visible(text: str) -> str:
    """Longueur affichée d'une ligne de titre : sans balises, sans marqueur."""
    return html.unescape(re.sub(r'<[^>]+>', '', str(text).replace(MARKER, ''))).strip()


EDITION_KEYS = frozenset({'edition_publique', 'edition_demo'})


def by_edition(value, public: bool):
    """2026-12-05 : un texte qui change selon l'édition s'écrit {"edition_publique": A, "edition_demo": B} ;
    une valeur absente ou null retire l'élément (clé d'un objet ou élément d'une liste). Renvoie
    (valeur, garder)."""
    if isinstance(value, dict) and value and set(value) <= EDITION_KEYS:
        chosen = value.get('edition_publique' if public else 'edition_demo')
        return chosen, chosen is not None
    return value, True


def _strip(value, flag: str, public: bool):
    if isinstance(value, dict):
        out = {}
        for k, v in value.items():
            v, keep = by_edition(v, public)
            if keep and not (isinstance(v, dict) and v.get(flag)):
                out[k] = _strip(v, flag, public)
        return out
    if isinstance(value, list):
        out = []
        for v in value:
            v, keep = by_edition(v, public)
            if keep and not (isinstance(v, dict) and v.get(flag)):
                out.append(_strip(v, flag, public))
        return out
    return value


def strip_public(value):
    """Éditions démo (local, Vercel, Cloudflare démo ; 2026-12-03) : retire tout objet marqué
    "public_only": true (symétrique de demo_only) ; textes par édition : la variante « edition_demo »."""
    return _strip(value, 'public_only', public=False)


def edition_view(value):
    """Contenu vu par l'édition construite : sans les blocs demo_only (publique) ou public_only (démo)."""
    return strip_demo(value) if PUBLIC_EDITION else strip_public(value)


def strip_demo(value):
    """Version publique (2026-12-02) : retire tout objet marqué "demo_only": true (bloc d'un brief, ou
    élément d'une liste) ; textes par édition : la variante « edition_publique » ; le reste tel quel."""
    return _strip(value, 'demo_only', public=True)


def walk_markers(value, path=''):
    """Chemins des champs qui portent encore le marqueur."""
    if isinstance(value, dict):
        for key, item in value.items():
            yield from walk_markers(item, f'{path}.{key}' if path else key)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from walk_markers(item, f'{path}[{index}]')
    elif has_marker(value):
        yield path


# ---- pages -------------------------------------------------------------------------------

class Page:
    def __init__(self, slug: str, brief: dict):
        self.slug = slug
        self.brief = brief
        # chemin dans dist/, relatif à la racine ; clé `path` (2026-12-02) : page en sous-dossier
        # (« boutique/panier/ » pour content/boutique-panier.json), le préfixe suit la profondeur
        self.path = '' if slug == HOME else (brief.get('path') or f'{slug}/')
        if not re.fullmatch(r'(?:[a-z0-9-]+/)*', self.path):
            raise BuildError(f'content/{slug}.json → path : « dossier/sous-dossier/ » attendu')
        self.prefix = '../' * self.path.count('/')              # de la page vers la racine

    def href(self, target: str) -> str:
        """Lien interne écrit relativement à la racine dans les briefs → relatif à cette page."""
        if target.startswith(('#', 'mailto:')) or is_outbound(target):
            return target
        return (self.prefix + target) or './'


def is_outbound(target: str) -> bool:
    """Lien sortant (CLAUDE.md, règle 8) : autorisé dans un <a>, jamais comme ressource chargée."""
    return str(target).lower().startswith('https://')


def flat_nav(nav: list[dict]) -> list[dict]:
    """Pages de la navigation dans l'ordre, groupes (« Boutique ») dépliés."""
    return [item for entry in nav for item in (entry['items'] if 'items' in entry else [entry])]


def validate_nav(nav) -> list[str]:
    """nav_pages : liens {label, href} ou groupes {label, items: [liens]} (un seul niveau)."""
    where = 'content/site.json → nav_pages'
    if not isinstance(nav, list) or not nav:
        return [f'{where} : liste de liens attendue']
    errors = []
    for i, entry in enumerate(nav):
        if not entry.get('label'):
            errors.append(f'{where}[{i}] : label manquant')
        if 'items' in entry:
            items = entry['items']
            if not isinstance(items, list) or not items:
                errors.append(f'{where}[{i}].items : au moins un lien attendu')
                continue
            for j, item in enumerate(items):
                if not item.get('label') or 'href' not in item or 'items' in item:
                    errors.append(f'{where}[{i}].items[{j}] : lien {{label, href}} attendu '
                                  '(un seul niveau de groupe)')
        elif 'href' not in entry:
            errors.append(f'{where}[{i}] : href ou items attendu')
    if not errors and flat_nav(nav)[0]['href'] != '':
        errors.append(f'{where} : le premier lien doit être l\'accueil (href "")')
    return errors


def slugify(text: str) -> str:
    ascii_text = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode('ascii')
    return re.sub(r'[^a-z0-9]+', '-', ascii_text.lower()).strip('-') or 'groupe'


def load_json(path: pathlib.Path) -> dict:
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except json.JSONDecodeError as error:
        raise BuildError(f'{path.relative_to(ROOT)} : JSON invalide ({error})') from error


def load_pages() -> tuple[dict, list[Page]]:
    site_file = CONTENT / 'site.json'
    if not site_file.exists():
        raise BuildError('content/site.json introuvable')
    site = load_json(site_file)
    files = sorted(p for p in CONTENT.glob('*.json') if p.name != 'site.json')
    if not any(p.stem == HOME for p in files):
        raise BuildError('content/accueil.json introuvable')
    order = [entry['href'].rstrip('/') or HOME for entry in flat_nav(site.get('nav_pages', []))]
    files.sort(key=lambda p: order.index(p.stem) if p.stem in order else len(order))
    base = build_site.deep_merge(DEFAULTS, site)
    pages = [Page(p.stem, build_site.deep_merge(base, load_json(p))) for p in files]
    return site, pages


def validate_editorial(page: Page) -> list[str]:
    """Page éditoriale (engine/editorial.html, sans 3D) : « Qui sommes-nous », pages légales."""
    b, errors, where = page.brief, [], f'content/{page.slug}.json'
    hero = b.get('hero', {})
    if not (isinstance(hero.get('title'), list) and len(hero['title']) == 2 and all(isinstance(t, str) for t in hero['title'])):
        errors.append(f'{where} → hero.title : 2 lignes attendues')
    for key in ('title', 'meta_description'):
        if not b.get(key):
            errors.append(f'{where} → {key} manquant')
    for i, member in enumerate(b.get('team', [])):
        if not (isinstance(member, dict) and member.get('name') and member.get('role') and member.get('bio')):
            errors.append(f'{where} → team[{i}] : {{"name", "role", "bio", "photo"}} attendu')
        elif member.get('photo') and not (ROOT / member['photo']).is_file():
            errors.append(f'{where} → team[{i}].photo : fichier introuvable ({member["photo"]})')
    if not (isinstance(b.get('palette'), list) and len(b['palette']) >= 2):
        errors.append(f'{where} → palette : au moins 2 couleurs (fond et barre du haut)')
    if b.get('layout', 'screens') not in ('screens', 'document', 'manifeste'):
        errors.append(f'{where} → layout : "screens" (défaut), "document" ou "manifeste"')
    background = b.get('background')
    if background is not None and not (isinstance(background, list) and len(background) in (2, 3)
                                       and all(isinstance(c, str) and HEX.fullmatch(c) for c in background)):
        errors.append(f'{where} → background : 2 ou 3 couleurs #rrggbb attendues (fond de la page)')
    if b.get('layout') == 'manifeste':
        # mêmes règles de contenu que les pages 3D (CLAUDE.md, règle 6), mosaïque de 4 pôles exactement
        errors += content_errors(b, where, benefit_counts=(4,))
        for key in ('hero.lead', 'about.text', 'results.lead', 'results.formats', 'contact.lead', 'contact.subject'):
            node = b
            for part in key.split('.'):
                node = node.get(part) if isinstance(node, dict) else None
            if not node:
                errors.append(f'{where} → {key} manquant (mise en page « manifeste »)')
        formats = b.get('results', {}).get('formats')
        if formats and not (isinstance(formats, list) and all(isinstance(f, str) and f for f in formats)):
            errors.append(f'{where} → results.formats : liste de textes attendue')
        featured = [f for f in b.get('figures', []) if isinstance(f, dict) and f.get('featured')]
        if len(featured) > 1:
            errors.append(f'{where} → figures : un seul chiffre « featured » (mis en très grand)')
        highlight = hero.get('highlight', [])
        if not (isinstance(highlight, list) and all(isinstance(w, str) and w for w in highlight)):
            errors.append(f'{where} → hero.highlight : liste de mots du titre attendue')
        else:
            title = ' '.join(rich(t) for t in hero.get('title', []) if isinstance(t, str))
            for word in highlight:
                if not highlight_re(word).search(title):
                    errors.append(f'{where} → hero.highlight : « {word} » absent du titre (mot entier)')
    if b.get('layout') == 'document':
        sections = b.get('sections')
        if not (isinstance(sections, list) and sections
                and all(isinstance(s, dict) and s.get('title') and isinstance(s.get('blocks'), list) for s in sections)):
            errors.append(f'{where} → sections : [{{"title", "blocks": [texte | {{"list"}} | {{"dl"}}]}}] attendu')
    return errors


def content_errors(b: dict, where: str, benefit_counts=(4, 5)) -> list[str]:
    """Contraintes de contenu communes aux pages 3D et à la page « manifeste » : titres sur
    2 lignes de 18 caractères au plus, bénéfices et icônes connues, 3 chiffres."""
    errors = []
    titles = {'hero.title': b.get('hero', {}).get('title'), 'about.title': b.get('about', {}).get('title'),
              'benefits.title': b.get('benefits', {}).get('title'), 'results.title': b.get('results', {}).get('title'),
              'contact.title': b.get('contact', {}).get('title')}
    for key, lines in titles.items():
        if not isinstance(lines, list) or len(lines) != 2 or not all(isinstance(line, str) for line in lines):
            errors.append(f'{where} → {key} : 2 lignes attendues')
            continue
        for index, line in enumerate(lines):
            if len(visible(line)) > MAX_LINE:
                errors.append(f'{where} → {key}[{index}] : « {visible(line)} » fait {len(visible(line))} '
                              f'caractères (max {MAX_LINE})')
    items = b.get('benefits', {}).get('items', [])
    if len(items) not in benefit_counts:     # 5 autorisé (2026-11-22, accueil : cybersécurité à part)
        errors.append(f'{where} → benefits.items : {" ou ".join(map(str, benefit_counts))} bénéfices attendus, '
                      f'{len(items)} trouvés')
    for index, item in enumerate(items):
        if not isinstance(item, dict) or not item.get('text'):
            errors.append(f'{where} → benefits.items[{index}] : {{"icon", "text"}} attendu')
        elif item.get('icon') not in build_site.ICONS:
            errors.append(f'{where} → benefits.items[{index}].icon : « {item.get("icon")} » inconnue '
                          f'({", ".join(sorted(build_site.ICONS))})')
    figures = b.get('figures', [])
    if (b.get('results') or {}).get('captures') and (b.get('gallery') or not (b['results'].get('public'))):      # captures au chapitre 4 (2026-12-01) : pas de chiffres
        if not b.get('gallery'):
            errors.append(f'{where} → results.captures : clé « gallery » attendue (les captures du chapitre 4)')
        if figures:
            errors.append(f'{where} → figures : à retirer quand results.captures remplace les chiffres clés')
    elif (b.get('results') or {}).get('captures'):
        # version publique (2026-12-02) : galerie réservée à la démo, texte `results.public` à sa place
        public = b['results']['public']
        if figures:
            errors.append(f'{where} → figures : à retirer quand results.captures remplace les chiffres clés')
        if not (isinstance(public.get('title'), list) and len(public['title']) == 2 and public.get('lead')):
            errors.append(f'{where} → results.public : {{"title": [2 lignes], "lead"}} attendu')
        elif any(len(visible(line)) > MAX_LINE for line in public['title']):
            errors.append(f'{where} → results.public.title : {MAX_LINE} caractères au plus par ligne')
    elif len(figures) != 3 or not all(isinstance(f, dict) and 'value' in f and f.get('label') for f in figures):
        errors.append(f'{where} → figures : 3 chiffres {{"value", "label"}} attendus')
    return errors


def validate(page: Page) -> list[str]:
    if page.brief.get('template') == 'editorial':
        return validate_editorial(page)
    b = page.brief
    where = f'content/{page.slug}.json'
    errors = content_errors(b, where)
    palette = b.get('palette', [])
    if len(palette) != 5 or not all(re.fullmatch(r'#[0-9a-fA-F]{6}', c) for c in palette):
        errors.append(f'{where} → palette : 5 couleurs #rrggbb attendues')
    tint = b.get('glass_tint')
    if tint is not None:
        number = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
        if (not isinstance(tint, dict) or not re.fullmatch(r'#[0-9a-fA-F]{6}', str(tint.get('color', '')))
                or set(tint) - {'color', 'mix', 'distance', 'glow'}
                or not all(number(tint[k]) for k in ('mix', 'distance', 'glow') if k in tint)):
            errors.append(f'{where} → glass_tint : {{"color": "#rrggbb", "mix", "distance", "glow" : nombres optionnels}} attendu')
    paint = b.get('glass_paint')
    if paint is not None:
        hexa = lambda c: isinstance(c, str) and re.fullmatch(r'#[0-9a-fA-F]{6}', c)
        pair = lambda v: isinstance(v, list) and len(v) == 2 and all(isinstance(x, (int, float)) for x in v)
        parts, lines = (paint.get('parts', []), paint.get('lines', [])) if isinstance(paint, dict) else (None, None)
        ok = isinstance(paint, dict) and not set(paint) - {'strength', 'glow', 'parts', 'lines'} \
            and isinstance(parts, list) and isinstance(lines, list) and (parts or lines) and all(
                isinstance(p, dict) and pair(p.get('at')) and all(0 <= x <= 1 for x in p['at'])
                and isinstance(p.get('colors'), list) and p['colors'] and all(hexa(c) for c in p['colors'])
                and ('dir' not in p or pair(p['dir'])) for p in parts) and all(
                # lignes peintes sur l'objet (pli de Kratos, 2026-11-20)
                isinstance(l, dict) and hexa(l.get('color')) and isinstance(l.get('points'), list)
                and len(l['points']) >= 2 and all(pair(q) for q in l['points'])
                and ('width' not in l or isinstance(l['width'], (int, float)))
                # zone plus foncée sous la ligne (2026-11-21)
                and ('shade' not in l or (isinstance(l['shade'], dict) and hexa(l['shade'].get('color'))
                     and not set(l['shade']) - {'color', 'strength', 'glow'}
                     and all(isinstance(l['shade'][k], (int, float)) for k in ('strength', 'glow') if k in l['shade'])))
                for l in lines)
        if not ok:
            errors.append(f'{where} → glass_paint : {{"strength", "glow", "parts": [{{"at": [fx, fy] dans 0..1, '
                          '"colors": ["#rrggbb", …], "dir": [dx, dy]}}], "lines": [{{"points": [[fx, fy], …], '
                          '"color": "#rrggbb", "width": nombre, "shade": {{"color", "strength", "glow"}}}}]}} '
                          'attendu (parts ou lines)')
    bar = b.get('bar')
    if bar is not None and not (isinstance(bar, list) and len(bar) == 2
                                and all(isinstance(c, str) and re.fullmatch(r'#[0-9a-fA-F]{6}', c) for c in bar)):
        errors.append(f'{where} → bar : ["#rrggbb", "#rrggbb"] attendu (couleurs de la barre du haut)')
    halo = b.get('glass_halo')
    if halo is not None:
        number = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
        if (not isinstance(halo, dict) or set(halo) - {'colors', 'size', 'strength', 'y'}
                or ('colors' in halo and not (isinstance(halo['colors'], list) and halo['colors']
                                               and all(isinstance(c, str) and re.fullmatch(r'#[0-9a-fA-F]{6}', c)
                                                       for c in halo['colors'])))
                or any(k in halo and not number(halo[k]) for k in ('size', 'strength', 'y'))):
            errors.append(f'{where} → glass_halo : {{"colors": ["#rrggbb", …], "size", "strength", "y" : nombres}} attendu (clés optionnelles)')
    trail = b.get('cursor_trail')
    if trail is not None and not (isinstance(trail, str) and re.fullmatch(r'#[0-9a-fA-F]{6}', trail)):
        errors.append(f'{where} → cursor_trail : "#rrggbb" attendu')
    rotation = b.get('glass_rotation')
    if rotation is not None and not (isinstance(rotation, list) and len(rotation) == 3
                                     and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in rotation)):
        errors.append(f'{where} → glass_rotation : [x, y, z] en radians attendu')
    frame = b.get('frame')
    if frame is not None:
        number = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
        if (not isinstance(frame, dict) or set(frame) - {'x', 'radius', 'portrait_radius', 'tablet_radius', 'tablet_x'}
                or any(k in frame and not (isinstance(frame[k], list) and len(frame[k]) == 4
                                           and all(number(v) for v in frame[k])) for k in ('x', 'tablet_x'))
                or any(k in frame and not number(frame[k]) for k in ('radius', 'portrait_radius', 'tablet_radius'))):
            errors.append(f'{where} → frame : {{"x": [4 nombres], "radius": nombre, "portrait_radius": nombre, '
                          '"tablet_radius": nombre, "tablet_x": [4 nombres]}} attendu (clés optionnelles)')
    gallery = b.get('gallery')                    # mini-phase « 10 galerie »
    if gallery is not None:
        items = gallery.get('items') if isinstance(gallery, dict) else None
        if not (isinstance(gallery, dict) and gallery.get('title') and isinstance(items, list) and items):
            errors.append(f'{where} → gallery : {{"title", "items": [...]}} attendu (au moins une image)')
        else:
            for i, item in enumerate(items):
                ok = (isinstance(item, dict) and item.get('format') in GALLERY_WIDTHS and item.get('alt')
                      and item.get('caption') and item.get('src') and (ROOT / str(item['src'])).is_file()
                      and not has_marker(item['alt']))
                if not ok:
                    errors.append(f'{where} → gallery.items[{i}] : {{"src": <fichier existant>, "format": '
                                  '"desktop"|"mobile", "alt": <sans [PROVISOIRE]>, "caption"}} attendu')
    badge = b.get('hero', {}).get('badge')
    if badge is not None and not (isinstance(badge, dict) and badge.get('label') and badge.get('logo')
                                  and str(badge['logo']).endswith('.svg') and (ROOT / badge['logo']).is_file()):
        errors.append(f'{where} → hero.badge : {{"logo": "<fichier .svg existant>", "label": "…"}} attendu')
    if not b.get('shape'):
        errors.append(f'{where} → shape : forme absente (nom de la bibliothèque ou chemin d\'un SVG)')
    for key in ('hero.cta', 'hero.cta_secondary'):
        cta = b.get('hero', {}).get(key.split('.')[1])
        if cta and cta.get('href') == MARKER and not (cta.get('product') or cta.get('subject')):
            errors.append(f'{where} → {key}.product : nom du produit (ou objet « subject ») requis quand le lien '
                          'est [PROVISOIRE] (objet « [<produit>] Être prévenu de la sortie »)')
        if cta and cta.get('mailto') and not cta.get('subject'):
            errors.append(f'{where} → {key}.subject : objet de l\'e-mail requis pour un bouton mailto')
        if cta and not cta.get('mailto') and not cta.get('soon') and not cta.get('href'):
            errors.append(f'{where} → {key}.href : lien requis (ou "mailto": true avec un objet)')
    for key in ('title', 'meta_description'):
        if has_marker(b.get(key)):
            errors.append(f'{where} → {key} : [PROVISOIRE] impossible dans un attribut')
    return errors


# ---- fragments HTML ----------------------------------------------------------------------

def bar_theme(b: dict) -> str:
    """Couleurs de la barre du haut, propres à la page (2026-11-20) : dégradé de deux couleurs
    de la palette (ou de la clé `bar`), adoucies (45 % de saturation en moins) et
    translucides, pour garder l'aspect de verre. Écrit dans <page>/theme.css (fichier externe :
    aucun style inline, CSP simple)."""
    def soft(hex_colour: str, alpha: float) -> str:
        r, g, bl = (int(hex_colour[i:i + 2], 16) for i in (1, 3, 5))
        grey = 0.299 * r + 0.587 * g + 0.114 * bl
        r, g, bl = (round(c + (grey - c) * 0.45) for c in (r, g, bl))
        return f'rgba({r}, {g}, {bl}, {alpha})'
    left, right = b.get('bar') or [b['palette'][1], b['palette'][0]]
    # traînée du curseur (2026-11-21) : clé `cursor_trail`, sinon la 2e couleur du halo, sinon
    # la première couleur de la palette
    halo_colours = (b.get('glass_halo') or {}).get('colors') or []
    trail = b.get('cursor_trail') or (halo_colours[1] if len(halo_colours) > 1 else b['palette'][0])
    return ('/* Généré par engine/tools/build_all.py : barre du haut de la page (clé bar ou palette). */\n'
            f':root {{ --bar-a: {soft(left, 0.30)}; --bar-b: {soft(right, 0.22)}; --bar-glow: {soft(left, 0.10)}; '
            f'--trail: {trail}; }}\n')


def loader_logo_svg(source: pathlib.Path, prefix: str = 'ldr-') -> str:
    """Logo en couleurs (préchargeur L2 et header, 2026-11-20) : le fichier tel quel, sans titre
    ni rôle (décoratif, le nom est écrit à côté), identifiants préfixés (« ldr- », « hdr- ») pour
    que ses deux copies dans la page n'entrent jamais en conflit."""
    svg = source.read_text(encoding='utf-8').strip()
    svg = re.sub(r'<\?xml.*?\?>', '', svg, flags=re.S).strip()
    svg = re.sub(r'<title[^>]*>.*?</title>', '', svg, flags=re.S)
    svg = re.sub(r'\s(role|aria-labelledby)="[^"]*"', '', svg)
    return re.sub(r'(id="|url\(#|href="#)([\w-]+)', lambda m: m.group(1) + prefix + m.group(2), svg)


def mark_svg(source: pathlib.Path) -> str:
    """Traitement de build_site.py (monochrome currentColor, sans titre), mais la taille n'est
    retirée que de la balise <svg> : un <rect>, <image> ou <use> intérieur garde la sienne."""
    svg = source.read_text(encoding='utf-8').strip()
    svg = re.sub(r'<\?xml.*?\?>', '', svg, flags=re.S).strip()
    svg = re.sub(r'<title>.*?</title>', '', svg, flags=re.S)
    svg = re.sub(r'<svg\b[^>]*>', lambda m: re.sub(r'\s(width|height)="[^"]*"', '', m.group(0)), svg, count=1)
    return re.sub(r'fill="(?!none)[^"]*"', 'fill="currentColor"', svg)



# ---- Réseaux sociaux (2026-11-21) ------------------------------------------------------------
# Simples liens, icônes dessinées ici (traits, currentColor) : aucun bouton ni widget des réseaux
# (ils chargent traqueurs et ressources externes). Adresse `[PROVISOIRE]` : icône affichée sans
# lien (aria-disabled), étiquette « Provisoire », build --production refusé.
SOCIAL_NETWORKS = {
    'linkedin': ('LinkedIn', '<path d="M16 8a6 6 0 0 1 6 6v7h-4v-7a2 2 0 0 0-4 0v7h-4v-7a6 6 0 0 1 6-6z"/>'
                             '<rect x="2" y="9" width="4" height="12"/><circle cx="4" cy="4" r="2"/>'),
    'facebook': ('Facebook', '<path d="M18 2h-3a5 5 0 0 0-5 5v3H7v4h3v8h4v-8h3l1-4h-4V7a1 1 0 0 1 1-1h3z"/>'),
    'instagram': ('Instagram', '<rect x="2" y="2" width="20" height="20" rx="5"/>'
                               '<circle cx="12" cy="12" r="4"/><path d="M17.5 6.5h.01"/>'),
    'x': ('X', '<path d="M4 4h4.6L20 20h-4.6z"/><path d="M19.6 4l-6.4 7.3M4.4 20l6.4-7.3"/>'),
    'youtube': ('YouTube', '<path d="M2.5 17a24 24 0 0 1 0-10 2 2 0 0 1 1.4-1.4 50 50 0 0 1 16.2 0A2 2 0 0 1 21.5 7'
                           'a24 24 0 0 1 0 10 2 2 0 0 1-1.4 1.4 50 50 0 0 1-16.2 0A2 2 0 0 1 2.5 17"/>'
                           '<path d="m10 15 5-3-5-3z"/>'),
    'tiktok': ('TikTok', '<path d="M14 3v11.5a4 4 0 1 1-4-4"/><path d="M14 3c.4 2.9 2.6 5 5.5 5.2"/>'),
    'whatsapp': ('WhatsApp', '<path d="M3.4 20.6l1.3-4.3a8.6 8.6 0 1 1 3.1 3z"/>'
                             '<path d="M9 8.6c.3 2.9 3.4 6 6.3 6.4l1-1.6-2.1-1-1 .8a5 5 0 0 1-2.3-2.3l.8-1-1-2.1z"/>'),
}


def validate_social(site: dict) -> list[str]:
    social = site.get('social', [])
    if not isinstance(social, list) or not all(
            isinstance(s, dict) and s.get('network') in SOCIAL_NETWORKS and isinstance(s.get('url'), str)
            and (has_marker(s['url']) or s['url'].startswith('https://')) for s in social):
        return ['site.json → social : [{"network": ' + ' | '.join(SOCIAL_NETWORKS)
                + ', "url": "https://…" ou "[PROVISOIRE]"}] attendu']
    return []


def social_html(b: dict, where: str) -> str:
    """Rangée d'icônes : `contact` (avec le libellé « Suivez-nous ») ou `footer`."""
    social = b.get('social') or []
    if not social:
        return ''
    brand = b.get('brand_full', '')
    items, pending = [], False
    for entry in social:
        name, shape = SOCIAL_NETWORKS[entry['network']]
        icon = (f'<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" '
                f'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{shape}</svg>')
        if has_marker(entry['url']):
            pending = True
            items.append(f'<li><a class="social-link is-pending" role="link" aria-disabled="true" '
                         f'title="{name} : lien à venir" aria-label="{name} (lien à venir)">{icon}</a></li>')
        else:
            # lien sortant, même onglet (CLAUDE.md, règle 8, 2026-11-30)
            items.append(f'<li><a class="social-link" href="{html.escape(entry["url"], quote=True)}" '
                         f'rel="noopener" aria-label="{name} de {html.escape(brand)}">{icon}</a></li>')
    label = html.escape(b.get('social_label', 'Suivez-nous'))
    badge = BADGE if pending else ''
    if where == 'footer':
        return (f'<span class="social-footer-wrap"><ul class="social-list social-footer" aria-label="{label}">'
                f'{"".join(items)}</ul>{badge}</span>')
    return (f'<div class="social social-{where}"><span class="social-label">{label}</span>'
            f'<ul class="social-list">{"".join(items)}</ul>{badge}</div>')


def nav_link(page: Page, entry: dict, css: str = '', arrow: bool = False) -> str:
    """Lien de page ; le libellé est échappé (« Lyrics & Vocab » → « Lyrics &amp; Vocab »)."""
    # `current_for` (2026-12-02) : pages rattachées à ce lien sans y figurer (logiciels → « Boutique ») :
    # le lien est marqué rubrique courante (aria-current="true"), pas page courante
    current = (' aria-current="page"' if entry['href'] == page.path
               else ' aria-current="true"' if page.path in entry.get('current_for', ()) else '')
    css = f' class="{css}"' if css else ''
    tail = ' <span aria-hidden="true">&rarr;</span>' if arrow else ''
    return f'<a href="{html.escape(page.href(entry["href"]))}"{css}{current}>{html.escape(entry["label"])}{tail}</a>'


def header_nav(page: Page, nav: list[dict]) -> str:
    """Header : liens directs ; chaque groupe devient un bouton qui ouvre la liste de ses pages
    (motif « disclosure » : bouton aria-expanded et vrais liens, sans rôle menu)."""
    out = []
    for entry in nav:
        if 'items' not in entry:
            out.append('    ' + nav_link(page, entry, 'nav-link'))
            continue
        gid = f'nav-group-{slugify(entry["label"])}'
        current = ' is-current' if any(item['href'] == page.path for item in entry['items']) else ''
        links = ''.join(f'\n        <li>{nav_link(page, item, "nav-group-link")}</li>' for item in entry['items'])
        out.append('    <div class="nav-group">\n'
                   f'      <button type="button" class="nav-link nav-group-btn{current}" aria-expanded="false" '
                   f'aria-controls="{gid}">{html.escape(entry["label"])}'
                   '<span class="nav-group-chevron" aria-hidden="true"></span></button>\n'
                   f'      <ul class="nav-group-panel" id="{gid}">{links}\n      </ul>\n    </div>')
    return '\n'.join(out)


def mobile_nav(page: Page, nav: list[dict]) -> str:
    """Menu mobile : un groupe devient un intertitre suivi de ses pages, toutes visibles."""
    out = []
    for entry in nav:
        if 'items' not in entry:
            out.append(f'      <li>{nav_link(page, entry, arrow=True)}</li>')
            continue
        gid = f'mobile-group-{slugify(entry["label"])}'
        links = ''.join(f'\n          <li>{nav_link(page, item, arrow=True)}</li>' for item in entry['items'])
        out.append(f'      <li class="mobile-menu-group"><span class="mobile-menu-group-label" id="{gid}">'
                   f'{html.escape(entry["label"])}</span>\n'
                   f'        <ul aria-labelledby="{gid}">{links}\n        </ul></li>')
    return '\n'.join(out)


def cta_html(page: Page, cta: dict, primary: bool, email: str = DEV_EMAIL) -> str:
    href, extra, badge = cta.get('href', ''), '', ''
    kind = 'hero-cta-primary' if primary else 'hero-cta-secondary'
    if cta.get('soon'):
        # 2026-12-02 (Lyrics & Vocab, « Bientôt disponible ») : un état vrai, pas un lien ; rien à cliquer
        note = f'<span class="cta-note">{rich(cta["note"])}</span>' if cta.get('note') else ''
        return f'      <span class="hero-cta {kind} hero-cta-soon">{rich(cta["label"])}{note}</span>'
    if cta.get('mailto'):
        # bouton e-mail direct (2026-12-02, « Demander le code d'invitation ») : mailto avec l'objet du brief ;
        # pastille « Provisoire » tant que l'adresse de contact n'est pas fournie
        href = f'mailto:{email}?subject={quote(cta["subject"], safe="")}'
        badge = BADGE if email == DEV_EMAIL else ''
    elif href == MARKER:
        href = '#contact'
        # objet propre au bouton s'il est donné (« [Lyrics & Vocab] Téléchargement Android »)
        subject = cta.get('subject') or f'[{cta["product"]}] Être prévenu de la sortie'
        extra = f' data-subject="{attr(subject, "cta.subject")}"'
        badge = BADGE
    else:
        href = page.href(href)
        if is_outbound(href):
            extra = ' rel="noopener"'          # lien sortant : même onglet (CLAUDE.md, règle 8)
        elif cta.get('subject'):
            extra = f' data-subject="{attr(cta["subject"], "cta.subject")}"'
    if cta.get('note'):                        # mention courte dans le bouton (« Bêta gratuite »)
        badge += f'<span class="cta-note">{rich(cta["note"])}</span>'
    return (f'      <a class="hero-cta {kind}" href="{html.escape(href)}"{extra}>'
            f'{rich(cta["label"])}{badge} <span class="arrow" aria-hidden="true">&#8599;</span></a>')


def benefit_html(page: Page, item: dict) -> str:
    # « soon » (Vision, 2026-12-01) : pastille « Bientôt » devant le texte, jamais présenté comme existant
    soon = '<span class="soon">Bientôt</span> ' if item.get('soon') else ''
    inner = (f'<span class="benefit-icon" aria-hidden="true">{build_site.icon(item["icon"])}</span>'
             f'<p>{soon}{rich(no_orphan(item["text"]))}</p>')
    if item.get('href'):
        inner = (f'<a class="benefit-link" href="{html.escape(page.href(item["href"]))}">{inner}'
                 '<span class="benefit-arrow" aria-hidden="true">&#8599;</span></a>')
    return f'    <li class="benefit">{inner}</li>'


def hero_head(hero: dict) -> str:
    """Titre du hero ; avec « kicker » (phase 09b), sur-titre visible en petites capitales, associé
    au <h1> dans un <hgroup> (pas de texte caché). Sans kicker : balisage d'origine inchangé."""
    h1 = f'<h1 class="slide-title">{rich(hero["title"][0])} <br>{rich(hero["title"][1])}</h1>'
    if not hero.get('kicker'):
        return '  ' + h1
    return f'  <hgroup class="hero-head"><p class="hero-kicker">{rich(hero["kicker"])}</p>{h1}</hgroup>'


def page_url(page: Page) -> tuple[str, bool]:
    """Adresse publique de la page ; domaine encore [PROVISOIRE] → adresse factice + pastille."""
    domain = str(page.brief.get('domain', ''))
    if not domain or has_marker(domain):
        return f'https://exemple.invalid/{page.path}', True
    base = domain.strip('/').removeprefix('https://').removeprefix('http://')
    return f'https://{base}/{page.path}', False


SHARE_IMAGE = (1200, 630)                     # images de partage (Open Graph), brand/partage/<page>.png
PRELOAD_FONTS = (400, 500)                    # graisses du premier écran, préchargées (phase 10)


def seo_head(page: Page) -> str:
    """Balises de tête (phase 10) : canonical, Open Graph et Twitter (image de partage de la page,
    1200 × 630), icônes PNG, préchargement des deux graisses du premier écran ; sur l'accueil, JSON-LD
    Organization. Adresses absolues tirées de `domain` ; tant qu'il est [PROVISOIRE], l'adresse
    factice des liens de partage (exemple.invalid) : --production échoue de toute façon."""
    b = page.brief
    url, pending = page_url(page)
    title, description = visible(b['title']), visible(b['meta_description'])
    shared = f'{page.prefix or "./"}shared/'
    lines = [f'<link rel="canonical" href="{html.escape(url, quote=True)}">',
             f'<link rel="icon" href="{page.prefix}favicon-32.png" sizes="32x32" type="image/png">',
             f'<link rel="apple-touch-icon" href="{page.prefix}apple-touch-icon.png">']
    lines += [f'<link rel="preload" href="{shared}assets/fonts/space-grotesk-{w}.woff2" as="font" '
              f'type="font/woff2" crossorigin>' for w in PRELOAD_FONTS]
    if b.get('noindex'):         # page hors index (parcours d'achat, remerciement) : ni canonical ni partage
        lines = lines[1:]
        if b.get('referrer'):    # paiement simulé, succès : l'adresse (commande, secret) ne part jamais en Referer
            lines.append(f'<meta name="referrer" content="{attr(b["referrer"], "referrer")}">')
        return '\n'.join(lines) + '\n'
    og = {'og:type': 'website', 'og:site_name': visible(b['brand_full']), 'og:locale': 'fr_FR',
          'og:title': title, 'og:description': description, 'og:url': url,
          'og:image': url + 'partage.png', 'og:image:type': 'image/png',
          'og:image:width': str(SHARE_IMAGE[0]), 'og:image:height': str(SHARE_IMAGE[1]),
          'og:image:alt': title}
    lines += [f'<meta property="{key}" content="{html.escape(value, quote=True)}">' for key, value in og.items()]
    lines += ['<meta name="twitter:card" content="summary_large_image">']
    if page.slug == HOME:
        org = {'@context': 'https://schema.org', '@type': 'Organization', 'name': visible(b['brand_full']),
               'alternateName': visible(b['brand']), 'description': description}
        if not pending:                           # jamais d'adresse factice dans les données structurées
            org['url'] = url
            org['logo'] = url + 'icon-512.png'
        same_as = [s['url'] for s in b.get('social', []) if is_outbound(s.get('url', '')) and not has_marker(s['url'])]
        if same_as:
            org['sameAs'] = same_as
        data = json.dumps(org, ensure_ascii=False, indent=1).replace('</', '<\\/')
        lines.append(f'<script type="application/ld+json">\n{data}\n</script>')
    return '\n'.join(lines) + '\n'


def webp_size(data: bytes) -> tuple[int, int]:
    """Largeur et hauteur d'un WebP (VP8X, VP8L ou VP8), bibliothèque standard seulement."""
    if data[:4] != b'RIFF' or data[8:12] != b'WEBP':
        raise BuildError('image de repli : ce n\'est pas un WebP')
    chunk = data[12:16]
    if chunk == b'VP8X':
        return 1 + int.from_bytes(data[24:27], 'little'), 1 + int.from_bytes(data[27:30], 'little')
    if chunk == b'VP8L':
        bits = int.from_bytes(data[21:25], 'little')
        return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
    if chunk == b'VP8 ':
        return int.from_bytes(data[26:28], 'little') & 0x3FFF, int.from_bytes(data[28:30], 'little') & 0x3FFF
    raise BuildError('image de repli : en-tête WebP inconnu')


def fallback_image(page: Page, out: pathlib.Path) -> str:
    """Image fixe de l'objet pour la page sans 3D (phase 10) : brand/repli/<page>.webp, produite en
    QA (qa/tools/images_objets.py), copiée dans <page>/assets/repli.webp. Décorative (alt vide) :
    le titre porte le sens. Absente : rien (le build --production l'exige)."""
    source = ROOT / 'brand/repli' / f'{page.slug}.webp'
    if not source.exists():
        return ''
    (out / 'assets').mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, out / 'assets/repli.webp')
    w, h = webp_size(source.read_bytes())
    v = hashlib.sha256(source.read_bytes()).hexdigest()[:10]
    return (f'<img class="no3d-object" src="assets/repli.webp?v={v}" alt="" width="{w}" height="{h}" '
            'loading="lazy" decoding="async">\n')


def robots_meta(b: dict, preview: bool) -> str:
    """Balises de tête des pages éditoriales liées au robot et au téléchargement (2026-12-02).
    - `noindex: true` (page de remerciement « téléchargement démarré ») : noindex, nofollow, hors sitemap ;
    - `download: {"url", "active"}` : le téléchargement démarre (meta refresh vers le fichier) seulement
      quand `active` est vrai, sur feu vert du porteur du projet ; sinon rien n'est chargé."""
    tags = PREVIEW_ROBOTS if (preview or b.get('noindex')) else ''
    download = b.get('download') or {}
    if download.get('active'):
        if not is_outbound(download.get('url', '')) or has_marker(download['url']):
            raise BuildError('download.url : adresse https vérifiée attendue avant activation')
        tags += f'<meta http-equiv="refresh" content="1; url={html.escape(download["url"], quote=True)}">\n'
    return tags


def share_html(page: Page) -> str:
    """« Recommander à un collègue » (mailto prérempli) et partage LinkedIn, X, WhatsApp : liens HTML
    purs, sans script ni widget (phase 09b) ; liens sortants rel="noopener", même onglet."""
    b = page.brief
    share = b.get('share')
    if not share or b.get('noindex'):        # page de remerciement (noindex) : rien à partager
        return ''
    url, pending = page_url(page)
    title = visible(b['title'])
    q = lambda text: quote(text, safe='')
    mail = (f'mailto:?subject={q(share["mail_subject"].format(title=title))}'
            f'&body={q(share["mail_body"].format(title=title, url=url))}')
    text = share['text'].format(title=title)
    links = [
        (mail, share['recommend'], False),
        (f'https://www.linkedin.com/sharing/share-offsite/?url={q(url)}', 'LinkedIn', True),
        (f'https://x.com/intent/tweet?text={q(text)}&url={q(url)}', 'X', True),
        (f'https://wa.me/?text={q(text + " " + url)}', 'WhatsApp', True),
    ]
    items = ''.join(f'<li><a href="{html.escape(href, quote=True)}"{" rel=\"noopener\"" if out else ""}>'
                    f'{html.escape(label)}</a></li>' for href, label, out in links)
    return (f'<div class="share"><p class="share-label">{html.escape(share["label"])}</p>'
            f'<ul class="share-list">{items}</ul>{BADGE if pending else ""}</div>')


def more_html(page: Page) -> str:
    """Bloc de texte sous le contact (phase 09b) : contenu lisible par les moteurs, sans alourdir
    la 3D. {"title", "paragraphs": [...], "faq_title", "faq": [{"q", "a"}]} ; FAQ en <details>."""
    more = page.brief.get('more')
    if not more:
        return ''
    nl = chr(10)
    paragraphs = nl.join(f'      <p>{rich(text)}</p>' for text in more.get('paragraphs', []))
    if more.get('link'):                     # « Toutes les questions → » (FAQ du site)
        paragraphs += (f'{nl}      <p class="more-link"><a class="slide-more-link" href="{html.escape(page.href(more["link"]["href"]))}">'
                       f'{rich(more["link"]["label"])} <span aria-hidden="true">&rarr;</span></a></p>')
    faq = ''.join(f'{nl}      <details class="more-q"><summary>{rich(item["q"])}</summary><p>{rich(item["a"])}</p></details>'
                  for item in more.get('faq', []))
    faq_block = (f'{nl}    <div class="more-faq">{nl}      <h3 class="more-faq-title">'
                 f'{rich(more.get("faq_title", "Questions fréquentes"))}</h3>{faq}{nl}    </div>') if faq else ''
    # Témoignages (phase 10b) : exemples illustratifs, prénom seul, sans photo ni entreprise ; chaque carte
    # porte la mention visible « Exemple fictif » et [PROVISOIRE] (--production échoue tant qu'ils restent).
    testimonials = more.get('testimonials')
    if testimonials:
        cards = ''.join(f'{nl}        <li class="testimonial"><figure><blockquote><p>{rich(t["quote"])}</p></blockquote>'
                        f'<figcaption><span class="testimonial-name">{rich(t["name"])}</span>'
                        f'<span class="testimonial-flag">{html.escape(testimonials.get("flag", "Exemple fictif"))}</span>'
                        f'{rich(" " + t["note"]) if t.get("note") else ""}</figcaption></figure></li>'
                        for t in testimonials['items'])
        faq_block += (f'{nl}    <div class="testimonials">{nl}      <h3 class="more-faq-title">{rich(testimonials["title"])}</h3>'
                      f'{nl}      <ul class="testimonial-list" role="list">{cards}{nl}      </ul>{nl}    </div>')
    return (f'{nl}  <section class="contact-more" aria-labelledby="more-title">{nl}'
            f'    <h2 class="more-title" id="more-title">{rich(more["title"])}</h2>{nl}'
            f'    <div class="more-text">{nl}{paragraphs}{nl}    </div>{faq_block}{nl}'
            f'    {share_html(page)}{nl}  </section>')


GALLERY_WIDTHS = {'desktop': (640, 1280), 'mobile': (390, 780)}   # qa/tools/galerie_webp.py


def gallery_slug(name: str) -> str:
    """Nom de fichier des images encodées (même règle que qa/tools/galerie_webp.py)."""
    text = unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode('ascii').lower()
    return re.sub(r'[^a-z0-9]+', '-', text).strip('-')


def results_text(b: dict) -> dict:
    """Titre et accroche du chapitre 4 : ceux de `results`, ou `results.public` quand les captures sont
    attendues mais que la galerie (réservée à la démo) a été retirée de la version publique."""
    results = b['results']
    if results.get('captures') and not b.get('gallery') and results.get('public'):
        return results['public']
    return results


def captures_in_chapter(b: dict) -> bool:
    """Captures à la place des chiffres clés, au chapitre 4 de la scène (2026-12-01) : `results.captures`."""
    return bool((b.get('results') or {}).get('captures') and b.get('gallery'))


def gallery_html(page: Page, out: pathlib.Path, in_chapter: bool = False) -> str:
    """Galerie de captures (mini-phase « 10 galerie ») : HTML et CSS, sans script.
    Clé `gallery` : {"title", "mockup_notice" (facultatif, sous chaque image), "items": [{"src",
    "format": "desktop"|"mobile", "alt", "caption"}]}. Les WebP viennent de brand/galerie/<page>/
    (qa/tools/galerie_webp.py) et sont copiés dans <page>/assets/galerie/ ; srcset à deux largeurs,
    chargement différé. Un `[PROVISOIRE]` dans une légende donne l'étiquette « Provisoire » et fait
    échouer --production. Sans clé : rien (aucun emplacement vide).
    Deux places : section sous le contact (défaut) ou, avec `results.captures` (2026-12-01), au
    chapitre 4 de la scène, à la place des chiffres clés (`in_chapter`, vignettes plus petites) ; la
    section sous le contact n'est alors pas produite."""
    gallery = page.brief.get('gallery')
    if not gallery or captures_in_chapter(page.brief) != in_chapter:
        return ''
    nl = chr(10)
    dest = out / 'assets/galerie'
    dest.mkdir(parents=True, exist_ok=True)
    notice = gallery.get('mockup_notice')
    figures = []
    for index, item in enumerate(gallery['items']):
        stem = gallery_slug(pathlib.Path(item['src']).stem)
        sources = []
        for width in GALLERY_WIDTHS[item['format']]:
            source = ROOT / 'brand/galerie' / page.slug / f'{stem}-{width}.webp'
            if not source.exists():
                raise BuildError(f'{page.slug} : {source.relative_to(ROOT).as_posix()} absent '
                                 '(lancer python qa/tools/galerie_webp.py)')
            shutil.copyfile(source, dest / source.name)
            data = source.read_bytes()
            w, h = webp_size(data)
            sources.append((source.name, w, h, hashlib.sha256(data).hexdigest()[:10]))
        large, lw, lh, lv = sources[-1]
        srcset = ', '.join(f'assets/galerie/{n}?v={v} {w}w' for n, w, _, v in sources)
        if in_chapter:
            sizes = '(max-width: 900px) 80vw, (max-width: 1200px) 62vw, 40vw'   # bande pleine largeur (2026-12-02)
        else:
            sizes = '(max-width: 900px) 78vw, 560px' if item['format'] == 'desktop' else '(max-width: 900px) 52vw, 260px'
        caption = rich(item['caption'])
        if notice:
            caption += f'<span class="gallery-notice">{html.escape(notice)}</span>'
        figures.append(
            f'      <li class="gallery-item gallery-{item["format"]}">{nl}'
            f'        <figure>{nl}'
            f'          <a class="gallery-frame" href="assets/galerie/{large}?v={lv}" '
            f'aria-label="{attr("Voir en grand : " + item["alt"], f"gallery.items[{index}].alt")}">'
            # chapitre 4 (2026-12-02, recette phase 11) : adresses en data-*, chargées par js/lightbox.js à
            # l'approche du chapitre (chapitre 3 actif, ou bande proche dans la page sans 3D) ; sinon
            # loading="lazy" ne suffisait pas : la bande est en position fixe, donc toujours « visible »
            + (f'<img data-src="assets/galerie/{large}?v={lv}" data-srcset="{srcset}" sizes="{sizes}" '
               if in_chapter else
               f'<img src="assets/galerie/{large}?v={lv}" srcset="{srcset}" sizes="{sizes}" ')
            + f'alt="{attr(item["alt"], f"gallery.items[{index}].alt")}" width="{lw}" height="{lh}" '
            f'loading="lazy" decoding="async"></a>{nl}'
            f'          <figcaption>{caption}</figcaption>{nl}'
            f'        </figure>{nl}'
            f'      </li>')
    label = attr(visible(gallery['title']) + ', défilement horizontal', 'gallery.title')
    if in_chapter:
        # 2026-12-02 : bande pleine largeur devant la scène, flèches précédent / suivant (activées par
        # js/lightbox.js ; sans script elles restent masquées et la bande défile au doigt ou au clavier)
        return (f'  <div class="captures-band">{nl}'
                f'  <button type="button" class="captures-nav captures-prev" aria-label="Captures précédentes" hidden>'
                f'<span aria-hidden="true">&#8249;</span></button>{nl}'
                f'  <ul class="gallery-track chapter-captures" role="list" tabindex="0" aria-label="{label}">{nl}'
                + nl.join(figures) + f'{nl}  </ul>{nl}'
                f'  <button type="button" class="captures-nav captures-next" aria-label="Captures suivantes" hidden>'
                f'<span aria-hidden="true">&#8250;</span></button>{nl}'
                # `band_notice` (2026-12-02) : une seule mention (et une seule étiquette) pour toute la bande
                # pied de bande : mention unique (facultative) et bouton Pause / Lecture du défilement
                # automatique (2026-12-02, activé par js/lightbox.js, masqué sans script et en mouvement réduit)
                + f'  <div class="captures-band-foot">'
                + (f'<p class="captures-band-notice">{rich(gallery["band_notice"])}</p>' if gallery.get('band_notice') else '')
                + '<button type="button" class="captures-auto" aria-pressed="false" hidden>Pause</button></div>' + nl
                + f'  </div>')
    return (f'{nl}  <section class="gallery" aria-labelledby="gallery-title">{nl}'
            f'    <h2 class="gallery-title" id="gallery-title">{rich(gallery["title"])}</h2>{nl}'
            f'    <ul class="gallery-track" role="list" tabindex="0" aria-label="{label}">{nl}'
            + nl.join(figures) + f'{nl}    </ul>{nl}  </section>')


def figure_suffix(item: dict) -> str:
    """Suffixe d'un chiffre ; une espace en tête devient fine insécable : « 100 % »."""
    suffix = str(item.get('suffix', ''))
    return NNBSP + suffix[1:] if suffix.startswith(' ') else suffix


def figure_html(item: dict) -> str:
    suffix = figure_suffix(item)
    value, decimals = str(item['value']), str(item.get('decimals', 0))
    return (f'    <div class="figure"><dt><span class="figure-value" data-count="{html.escape(value)}" '
            f'data-decimals="{html.escape(decimals)}">{html.escape(value)}</span>{html.escape(suffix)}</dt>'
            f'<dd>{rich(item["label"])}</dd></div>')


def select_html(contact: dict) -> str:
    label = contact.get('select_label', '')
    if contact.get('edition_select'):
        options = [(o['subject'], o['label']) for o in contact['edition_select']]
    elif contact.get('need_select'):
        options = [(f'{contact["subject"]} {o}'.strip(), o) for o in contact['need_select']]
    else:
        return ''
    if not label:
        raise BuildError('contact.select_label requis quand la page a un sélecteur')
    rendered = ''.join(f'<option value="{attr(v, "contact.select")}">{html.escape(t)}</option>' for v, t in options)
    return (f'        <label class="field field-wide field-select"><span class="field-label">{html.escape(label)} '
            f'<em>*</em></span><select name="subject_choice" required>{rendered}</select></label>')


# ---- rendu d'une page --------------------------------------------------------------------

PHOTO_PLACEHOLDER = ('<svg viewBox="0 0 120 120" aria-hidden="true"><circle cx="60" cy="46" r="22"/>'
                     '<path d="M18 112c4-24 22-38 42-38s38 14 42 38z"/></svg>')


ED_GLASS_SCRIPTS = '''<script type="importmap">
{
  "imports": {
    "three": "{{SHARED}}vendor/three.module.js?v={{VERSION}}"
  }
}
</script>
<script type="module" src="{{SHARED}}js/glass-cards.js?v={{VERSION}}"></script>
'''

# Mise en page « screens » (Qui sommes-nous) : un écran à la fois (editorial.js).
ED_SCREENS_MAIN = '''<main class="ed-main" id="contenu" tabindex="-1">
  <section class="ed-screen ed-hero" id="ed-intro">
    <p class="ed-eyebrow">{{EYEBROW}}</p>
    <h1 class="ed-title">{{T_A}}<br><span class="ed-title-soft">{{T_B}}</span></h1>
    <p class="ed-lead">{{LEAD}}</p>
    <span class="ed-scroll-hint" aria-hidden="true"><span></span></span>
  </section>

  <div class="ed-team" role="list" aria-label="{{TEAM_LABEL}}">
{{TEAM}}
  </div>

  <section class="ed-screen ed-end" id="contact">
    <div class="ed-mission">
      <h2 class="ed-h2">{{MISSION_TITLE}}</h2>
      <p class="ed-text">{{MISSION_TEXT}}</p>
    </div>
    <div class="ed-contact">
      <h2 class="ed-h2">{{CT_TITLE}}</h2>
      <p class="ed-text">{{CT_LEAD}}</p>
      <p class="ed-mail-row"><a class="ed-mail" href="{{MAIL_HREF}}">{{EMAIL}} <span aria-hidden="true">&#8599;</span></a>{{EMAIL_BADGE}}</p>
      {{SOCIAL_CONTACT}}
      {{SHARE}}
    </div>
  </section>
</main>'''

# Mise en page « document » (pages légales, FAQ, 2026-12-01) : aucun .ed-screen, donc ni
# écran par écran ni verre des fiches ; texte en colonne, défilement natif.
ED_DOC_HEAD = '''<main class="ed-main ed-doc" id="contenu" tabindex="-1">
  <div class="ed-doc-head">
    <p class="ed-eyebrow">{{EYEBROW}}</p>
    <h1 class="ed-title">{{T_A}}<br><span class="ed-title-soft">{{T_B}}</span></h1>
    <p class="ed-lead">{{LEAD}}</p>
'''
ED_DOC_CONTACT = '''  <section class="ed-doc-contact" id="contact" aria-labelledby="contact-title">
    <h2 class="ed-h2" id="contact-title">{{CT_TITLE}}</h2>
    <p class="ed-text">{{CT_LEAD}}</p>
    <p class="ed-mail-row"><a class="ed-mail" href="{{MAIL_HREF}}">{{EMAIL}} <span aria-hidden="true">&#8599;</span></a>{{EMAIL_BADGE}}</p>
    {{SOCIAL_CONTACT}}
    {{SHARE}}
  </section>
</main>'''


def load_catalogue_raw() -> dict:
    return json.loads(CATALOGUE.read_text(encoding='utf-8')) if CATALOGUE.exists() else {'products': {}}


def load_catalogue() -> dict:
    """Catalogue vu par l'édition construite (2026-12-03) : en version publique, sans les produits
    "demo_only": true (Kratos Entreprise, pack Lyrics & Vocab)."""
    return edition_view(load_catalogue_raw())


def euros(amount: int, currency: str) -> str:
    """Montant en unité mineure → « 10 € », « 12,50 € » (espace fine insécable avant le symbole)."""
    symbol = {'eur': '€'}.get(currency, currency.upper())
    # milliers séparés par une espace fine insécable, comme le panier (Intl.NumberFormat fr-FR) : « 2 800 € »
    value = f'{amount // 100:,}'.replace(',', NNBSP)
    if amount % 100:
        value += f',{amount % 100:02d}'
    return f'{value}{NNBSP}{symbol}'


# ---- parcours d'achat (2026-12-02) : panier, paiement simulé, succès ---------------------------
# Les pages n'appellent que /api sur la même origine (docs/JOURNAL-licences.md, contrat commun) ;
# js/boutique.js n'est chargé qu'en build local (jamais en --preview : aucune API sur Vercel).
SHOP_SOON = 'Achat disponible prochainement'


def shop_soon() -> str:
    return f'<p class="shop-soon" role="note">{SHOP_SOON}</p>'


def demo_notice(b: dict) -> str:
    """Éditions démo (2026-12-03) : une ligne discrète en pied de page de toutes les pages
    (site.json → demo_notice, réservé à la démo)."""
    notice = b.get('demo_notice')
    return f'<span class="demo-notice">{rich(notice["text"])}</span>' if isinstance(notice, dict) and notice.get('text') else ''


def shop_catalogue() -> str:
    """Produits vendables du catalogue, écrits dans la page pour l'affichage seulement (bloc de données
    JSON, jamais exécuté) : le panier ne garde que {product, edition, seats, quantity} et le serveur
    recalcule tout. `provisional` : le prix porte [PROVISOIRE] (étiquette « Provisoire »)."""
    catalogue = load_catalogue()
    products = {}
    for pid, product in catalogue['products'].items():
        if not product.get('sellable') or not product.get('editions'):
            continue
        products[pid] = {'name': product['name'], 'editions': {
            eid: {'name': edition['name'], 'single': len(edition['prices']) == 1,
                  'seat_label': edition.get('seat_label') or ['poste', 'postes'], 'prices': {
                seats: {'amount': price['amount'], 'provisional': has_marker(price.get('note', '')),
                        'indicative': 'indicatif' in price.get('note', '').lower()}
                for seats, price in edition['prices'].items()}}
            for eid, edition in product['editions'].items()}}
    data = json.dumps({'currency': catalogue.get('currency', 'eur'), 'products': products},
                      ensure_ascii=False).replace('</', '<\\/')
    return f'<script type="application/json" id="shop-catalogue">{data}</script>'


def catalogue_provisional() -> bool:
    """Un prix vendable porte encore [PROVISOIRE] : le montant du paiement simulé reçoit l'étiquette."""
    return any(has_marker(price.get('note', '')) for product in load_catalogue()['products'].values()
               for edition in (product.get('editions') or {}).values() for price in edition['prices'].values())


def buy_form(page: Page, buy: dict) -> str:
    """Carte de la Boutique : choix du nombre de postes (prix du catalogue, « Provisoire ») et bouton
    « Ajouter au panier » ; en prévisualisation, les prix restent et le bouton laisse la place à la
    mention « Achat de démonstration disponible prochainement »."""
    catalogue = load_catalogue()
    product = catalogue['products'].get(buy['product'])
    if not product or buy['edition'] not in (product.get('editions') or {}):
        # 2026-12-03 : produit pas encore au catalogue de la session Licences (Kratos Entreprise, pack Lyrics &
        # Vocab) : rien à acheter, la mention à la place
        return shop_soon()
    if SHOP_DISABLED:
        return price_list(buy['product']) + shop_soon()
    edition = product['editions'][buy['edition']]
    currency = catalogue.get('currency', 'eur')
    if len(edition['prices']) == 1:            # prix unique (licence à vie, pack) : pas de choix de postes
        seats, price = next(iter(edition['prices'].items()))
        return (f'<form class="shop-buy" data-product="{attr(buy["product"], "buy.product")}" '
                f'data-edition="{attr(buy["edition"], "buy.edition")}" data-seats="{attr(seats, "buy.seats")}" '
                f'data-label="{attr(visible(edition["name"]), "buy.label")}">'
                f'<p class="shop-single-price"><span class="shop-seat-price">{euros(price["amount"], currency)}</span>'
                f'{price_note(price.get("note", ""))}</p>'
                '<button type="submit" class="shop-btn shop-btn-primary shop-add">Ajouter au panier</button>'
                '<p class="shop-feedback" role="status" aria-live="polite"></p></form>')
    options = []
    for i, (seats, price) in enumerate(sorted(edition['prices'].items(), key=lambda kv: int(kv[0]))):
        label = f'{seats} poste' + ('s' if int(seats) > 1 else '')
        options.append(f'<label class="shop-seat"><input type="radio" name="seats-{buy["product"]}" value="{seats}"'
                       f'{" checked" if i == 0 else ""}><span class="shop-seat-count">{label}</span>'
                       f'<span class="shop-seat-price">{euros(price["amount"], currency)}</span>'
                       f'{price_note(price.get("note", ""))}</label>')
    return (f'<form class="shop-buy" data-product="{attr(buy["product"], "buy.product")}" '
            f'data-edition="{attr(buy["edition"], "buy.edition")}">'
            f'<fieldset><legend>Nombre de postes</legend><div class="shop-seats">{"".join(options)}</div></fieldset>'
            '<button type="submit" class="shop-btn shop-btn-primary shop-add">Ajouter au panier</button>'
            '<p class="shop-feedback" role="status" aria-live="polite"></p></form>')


def shop_block(page: Page, kind: str) -> str:
    """Squelettes des pages du parcours, remplis par js/boutique.js (textes fixes ici, messages de
    l'API insérés en textContent). En prévisualisation : la mention, rien d'autre."""
    if SHOP_DISABLED:
        return '      ' + shop_soon()
    root = page.prefix
    if kind == 'panier':
        return ('      <div class="shop-cart shop-panel" data-shop="panier">\n'
                f'        <p class="shop-empty" hidden>Votre panier est vide. <a href="{root}boutique/">Retour à la boutique</a></p>\n'
                '        <ul class="shop-lines" role="list"></ul>\n'
                '        <p class="shop-total" hidden><span>Total</span> <strong class="shop-total-value"></strong></p>\n'
                '        <form class="shop-checkout" novalidate hidden>\n'
                '          <label class="shop-cgv"><input type="checkbox" name="cgv" required> '
                f'<span>J’accepte les <a href="{root}conditions/">conditions d’achat</a>.</span></label>\n'
                '          <button type="submit" class="shop-btn shop-btn-primary shop-pay">Payer</button>\n'
                '        </form>\n'
                '        <p class="shop-message" role="alert" hidden></p>\n'
                f'        {shop_catalogue()}\n'
                '      </div>')
    if kind == 'paiement-demo':
        return ('      <div class="shop-pay-demo shop-panel" data-shop="paiement-demo">\n'
                f'        <p class="shop-amount" data-provisional="{"true" if catalogue_provisional() else "false"}" hidden>'
                'Montant à payer : <strong class="shop-amount-value"></strong></p>\n'
                '        <form class="shop-simulate" novalidate>\n'
                '          <label class="field shop-email"><span class="field-label">E-mail (associé à la commande) <em>*</em></span>'
                '<input type="email" name="email" autocomplete="email" spellcheck="false" required></label>\n'
                '          <div class="shop-actions">'
                '<button type="submit" class="shop-btn shop-btn-primary" value="paid">Payer</button>'
                '<button type="submit" class="shop-btn shop-btn-secondary" value="failed">Annuler</button></div>\n'
                '        </form>\n'
                '        <p class="shop-message" role="alert" hidden></p>\n'
                '      </div>')
    if kind == 'succes':
        return ('      <div class="shop-success" data-shop="succes">\n'
                '        <div class="shop-state" role="status" aria-live="polite"><p class="shop-state-title">Chargement…</p>'
                '<p class="shop-state-text"></p></div>\n'
                '        <button type="button" class="shop-btn shop-btn-secondary shop-retry" hidden>Réessayer</button>\n'
                '        <ul class="shop-licences" role="list"></ul>\n'
                f'        {shop_catalogue()}\n'
                '      </div>')
    raise BuildError(f'bloc « shop » inconnu : {kind}')


def shop_production_errors(shop_mode, catalogue: dict) -> list[str]:
    """Boutique de la version publique (--production). Décisions du 2026-12-03 :
    - shop_mode "demonstration" : achat de DÉMONSTRATION (simulateur, API en mode DEMO_PUBLIC) ; les prix
      notés « indicatif » sont ACCEPTÉS ;
    - tout autre mode (vente réelle) : refusé tant qu'une phase « paiement réel » n'a pas été décidée, et les
      prix « indicatif » restent REFUSÉS (point 9 bis de la session Licences : un prix indicatif n'est jamais
      vendable en vente réelle). Les prix [PROVISOIRE] sont refusés dans tous les cas (marqueurs)."""
    errors = []
    if shop_mode == 'demonstration':
        return errors
    errors.append(f'content/site.json → shop_mode : « {shop_mode} » refusé, "demonstration" attendu (aucun vrai '
                  "paiement tant qu'une phase « paiement réel » n'a pas été décidée)")
    for product in catalogue['products'].values():
        for edition in (product.get('editions') or {}).values():
            for seats, price in edition['prices'].items():
                if 'indicatif' in str(price.get('note', '')).lower():
                    errors.append(f'{CATALOGUE.relative_to(ROOT).as_posix()} → {product["name"]}, {seats} poste(s) : '
                                  'prix « indicatif » refusé en vente réelle (prix réel attendu)')
    return errors


def price_note(note: str) -> str:
    """Note d'un prix du catalogue (2026-12-02) : marqueur → étiquette « Provisoire » ; « indicatif » →
    « Prix indicatif » (achat de démonstration, aucun paiement réel) ; autre texte tel quel."""
    if not note:
        return ''
    if has_marker(note):
        return rich(' ' + note)
    if 'indicatif' in note.lower():     # 2026-12-04 : aucune mention de simulation (décision du porteur du projet)
        return ''
    return f' <span class="price-note">{rich(note)}</span>'


def price_list(product_id: str) -> str:
    """Prix d'un produit du catalogue (api/_data/catalogue.json), un par nombre de postes ; un prix
    marqué [PROVISOIRE] (« note ») porte l'étiquette « Provisoire » et fait échouer --production."""
    catalogue = load_catalogue()
    product = catalogue['products'].get(product_id)
    if not product or not product.get('editions'):
        raise BuildError(f'catalogue : produit vendable inconnu « {product_id} » ({CATALOGUE.relative_to(ROOT).as_posix()})')
    rows = []
    for edition in product['editions'].values():
        for seats, price in sorted(edition['prices'].items(), key=lambda kv: int(kv[0])):
            label = f'{seats} poste' + ('s' if int(seats) > 1 else '')
            rows.append(f'<li><span class="offer-seats">{label}</span>'
                        f'<span class="offer-price">{euros(price["amount"], catalogue.get("currency", "eur"))}</span>'
                        f'{price_note(price.get("note", ""))}</li>')
    return f'<ul class="offer-prices" aria-label="Prix par nombre de postes">{"".join(rows)}</ul>'


def offer_card(page: Page, offer: dict) -> str:
    """Fiche d'offre de la Boutique (phase 10b). `page` : page du produit (lien, logo du badge, première
    capture de sa galerie) ; `catalogue` : prix lus dans api/_data/catalogue.json ; aucun bouton d'achat
    (panier et paiement dans une phase à part)."""
    target = load_json(CONTENT / f'{offer["page"]}.json') if offer.get('page') else {}
    href = offer.get('href') or (f'{offer["page"]}/' if offer.get('page') else '')
    badge = (target.get('hero') or {}).get('badge')
    logo = (f'<img class="offer-logo" src="{html.escape(page.href(offer["page"] + "/assets/brand/" + pathlib.Path(badge["logo"]).name))}" '
            'alt="" width="40" height="40">') if badge and offer.get('logo', True) else ''
    capture = ''
    gallery = target.get('gallery')
    if gallery and offer.get('capture', True):
        first = gallery['items'][0]
        width = GALLERY_WIDTHS[first['format']][0]
        name = f'{gallery_slug(pathlib.Path(first["src"]).stem)}-{width}.webp'
        source = ROOT / 'brand/galerie' / offer['page'] / name
        w, h = webp_size(source.read_bytes())
        capture = (f'<img class="offer-capture" src="{html.escape(page.href(offer["page"] + "/assets/galerie/" + name))}" '
                   f'alt="{attr(first["alt"], "offers.capture")}" width="{w}" height="{h}" loading="lazy" decoding="async">'
                   + (f'<span class="offer-capture-note">{rich(first["caption"])}'
                      + (f'<span class="gallery-notice">{html.escape(gallery["mockup_notice"])}</span>'
                         if gallery.get('mockup_notice') else '')
                      + '</span>' if has_marker(first['caption']) or gallery.get('mockup_notice') else ''))
    status = f'<p class="offer-status">{rich(offer["status"])}</p>' if offer.get('status') else ''
    prices = price_list(offer['catalogue']) if offer.get('catalogue') else ''
    link = ''
    if href:
        out_attr = ' rel="noopener"' if is_outbound(href) else ''
        link = (f'<a class="offer-link" href="{html.escape(page.href(href))}"{out_attr}>{rich(offer["link_label"])} '
                '<span aria-hidden="true">&rarr;</span></a>')
    return (f'        <li class="offer">{capture}<div class="offer-body"><div class="offer-head">{logo}'
            f'<h3 class="offer-name">{rich(offer["name"])}</h3></div>{status}'
            f'<p class="offer-text">{rich(offer["text"])}</p>{prices}{link}</div></li>')


def offer_glass_card(page: Page, offer: dict) -> str:
    """Carte d'offre de la Boutique en verre 3D (2026-12-02) : même fiche .ed-card que Qui sommes-nous,
    derrière laquelle js/glass-cards.js pose sa plaque de verre (verre CSS sans WebGL). Visuel : première
    capture de la galerie du logiciel (`page`), ou image de l'objet en verre de la page (`visual:
    "object"`, brand/repli/<page>.webp, décorative). Statuts : [{"label", "value", "catalogue"}] (prix
    lus dans api/_data/catalogue.json). Un lien vers la page de l'offre ; aucun bouton d'achat."""
    slug = offer['page']
    target = load_json(CONTENT / f'{slug}.json')
    target = edition_view(target)          # version publique : pas de maquette réservée à la démo
    dest = page.out / 'assets/offres'
    dest.mkdir(parents=True, exist_ok=True)
    visual, note = '', ''
    gallery = target.get('gallery')
    if offer.get('visual') == 'object' or not gallery:   # sans galerie (version publique de Kratos) : l'objet en verre
        source = ROOT / 'brand/repli' / f'{slug}.webp'
        if not source.exists():
            raise BuildError(f'boutique : {source.relative_to(ROOT).as_posix()} absent (qa/tools/images_objets.py)')
        shutil.copyfile(source, dest / f'{slug}.webp')
        w, h = webp_size(source.read_bytes())
        v = hashlib.sha256(source.read_bytes()).hexdigest()[:10]
        visual = (f'<img src="assets/offres/{slug}.webp?v={v}" alt="" width="{w}" height="{h}" '
                  'loading="lazy" decoding="async">')
    elif gallery:
        first = gallery['items'][0]
        stem = gallery_slug(pathlib.Path(first['src']).stem)
        sources = []
        for width in GALLERY_WIDTHS[first['format']]:
            source = ROOT / 'brand/galerie' / slug / f'{stem}-{width}.webp'
            name = f'{slug}-{source.name}'
            shutil.copyfile(source, dest / name)
            data = source.read_bytes()
            w, h = webp_size(data)
            sources.append((name, w, h, hashlib.sha256(data).hexdigest()[:10]))
        small, sw, sh, sv = sources[0]
        srcset = ', '.join(f'assets/offres/{n}?v={v} {w}w' for n, w, _, v in sources)
        visual = (f'<img src="assets/offres/{small}?v={sv}" srcset="{srcset}" sizes="(max-width: 900px) 86vw, 420px" '
                  f'alt="{attr(first["alt"], "cards.capture")}" width="{sw}" height="{sh}" loading="lazy" decoding="async">')
        if gallery.get('band_notice'):                                    # mention unique de la bande (2026-12-02)
            note = f'<p class="ed-offer-note">{rich(gallery["band_notice"])}</p>'
        elif has_marker(first['caption']) or gallery.get('mockup_notice'):  # maquette Kratos : étiquette et mention
            note = (f'<p class="ed-offer-note">{rich(first["caption"])}'
                    + (f'<span class="gallery-notice">{html.escape(gallery["mockup_notice"])}</span>'
                       if gallery.get('mockup_notice') else '') + '</p>')
    badge = (target.get('hero') or {}).get('badge')
    logo = ''
    if badge:
        source = ROOT / badge['logo']
        shutil.copyfile(source, dest / source.name)
        logo = f'<img class="offer-logo" src="assets/offres/{html.escape(source.name)}" alt="" width="40" height="40">'
    statuses = []
    for status in offer.get('status', []):
        label = f'<span class="ed-offer-edition">{rich(status["label"])}</span>' if status.get('label') else ''
        prices = (buy_form(page, status['buy']) if status.get('buy')
                  else price_list(status['catalogue']) if status.get('catalogue') else '')
        detail_text = status.get('detail')
        if not detail_text and status.get('buy'):      # point 11 (session Licences) : description, maintenance
            edition = ((load_catalogue()['products'].get(status['buy']['product']) or {}).get('editions') or {}).get(
                status['buy']['edition']) or {}
            detail_text = ' '.join(x.rstrip('.') + '.' for x in (edition.get('description'), edition.get('maintenance')) if x)
        detail = f'<p class="ed-offer-detail">{rich(detail_text)}</p>' if detail_text else ''
        statuses.append(f'<div class="ed-offer-row">{label}<p class="offer-status">{rich(status["value"])}</p>{detail}{prices}</div>')
    extra = f'<p class="ed-offer-small">{rich(offer["note"])}</p>' if offer.get('note') else ''
    href = offer.get('href') or f'{slug}/'
    link_label = offer['link_label']
    if offer.get('demo_link'):                 # 2026-12-03 : services, « Demander un devis » (démo)
        href, link_label = offer['demo_link']['href'], offer['demo_link']['label']
    kind = ' is-object' if (offer.get('visual') == 'object' or not gallery) else ''
    wide = ' is-wide' if offer.get('wide') else ''   # carte pleine largeur (Kratos, 2026-12-02)
    return (f'        <li class="ed-offer{wide}" id="offre-{slug}">\n'
            '          <article class="ed-card ed-offer-card">\n'
            f'            <div class="ed-offer-visual{kind}">{visual}{note}</div>\n'
            '            <div class="ed-card-text">\n'
            f'              <div class="offer-head">{logo}<h3 class="ed-name">{rich(offer["name"])}</h3></div>\n'
            f'              <p class="ed-offer-text">{rich(offer["text"])}</p>\n'
            f'              <div class="ed-offer-status">{"".join(statuses)}</div>{extra}\n'
            f'              <a class="offer-link" href="{html.escape(page.href(href))}">{rich(link_label)} '
            '<span aria-hidden="true">&rarr;</span></a>\n'
            '            </div>\n'
            '          </article>\n'
            '        </li>')


def doc_block(block, page: Page | None = None) -> str:
    """Un bloc d'une section : texte (paragraphe), {"list": [...]}, {"dl": [[terme, valeur], ...]},
    {"faq": [...]}, {"links": [...]}, {"offers": [...]} (Boutique, phase 10b ; demande la page)."""
    if isinstance(block, dict) and isinstance(block.get('offers'), list):
        if page is None:
            raise BuildError('bloc « offers » : page manquante')
        return ('      <ul class="offers" role="list">\n' + '\n'.join(offer_card(page, o) for o in block['offers'])
                + '\n      </ul>')
    if isinstance(block, dict) and isinstance(block.get('shop'), str):      # parcours d'achat (2026-12-02)
        if page is None:
            raise BuildError('bloc « shop » : page manquante')
        return shop_block(page, block['shop'])
    if isinstance(block, dict) and isinstance(block.get('cards'), list):     # Boutique, cartes en verre (2026-12-02)
        if page is None:
            raise BuildError('bloc « cards » : page manquante')
        pair = ' is-pair' if block.get('pair') else ''
        return (f'      <ul class="ed-offer-cards{pair}" role="list">\n'
                + '\n'.join(offer_glass_card(page, o) for o in block['cards']) + '\n      </ul>')
    if isinstance(block, str):
        return f'      <p class="ed-text">{rich(block)}</p>'
    if isinstance(block, dict) and isinstance(block.get('list'), list):
        items = ''.join(f'<li>{rich(item)}</li>' for item in block['list'])
        return f'      <ul class="ed-doc-list">{items}</ul>'
    if isinstance(block, dict) and isinstance(block.get('steps'), list):    # étapes numérotées (installation)
        items = ''.join(f'<li>{rich(item)}</li>' for item in block['steps'])
        return f'      <ol class="ed-doc-list ed-doc-steps">{items}</ol>'
    if isinstance(block, dict) and isinstance(block.get('dl'), list):
        rows = ''.join(f'<div><dt>{rich(term)}</dt><dd>{rich(value)}</dd></div>' for term, value in block['dl'])
        return f'      <dl class="ed-doc-dl">{rows}</dl>'
    if isinstance(block, dict) and isinstance(block.get('faq'), list):      # questions dépliables (FAQ)
        return '\n'.join(f'      <details class="more-q"><summary>{rich(item["q"])}</summary><p>{rich(item["a"])}</p></details>'
                         for item in block['faq'])
    if isinstance(block, dict) and isinstance(block.get('links'), list):    # ressources : liens sortants vérifiés
        rows = []
        for item in block['links']:
            if not is_outbound(item['url']):
                raise BuildError(f'lien de ressource non https : {item["url"]}')
            meta = ' · '.join(x for x in (item['source'], item['date'], item.get('lang_note', '')) if x)
            rows.append(f'<li><a href="{html.escape(item["url"], quote=True)}" rel="noopener">{rich(item["title"])}</a>'
                        f'<p class="ed-doc-link-meta">{rich(meta)}</p><p class="ed-doc-link-sum">{rich(item["summary"])}</p></li>')
        return f'      <ul class="ed-doc-links">{"".join(rows)}</ul>'
    raise BuildError(f'bloc de section inconnu : {block!r}')


def faq_jsonld(b: dict) -> str:
    """Données structurées FAQPage (schema.org) : questions des blocs « faq » ; une réponse encore
    [PROVISOIRE] n'y figure pas (jamais une hypothèse dans les données structurées). Bloc de
    données, jamais exécuté."""
    entities = [{'@type': 'Question', 'name': visible(item['q']),
                 'acceptedAnswer': {'@type': 'Answer', 'text': visible(item['a'])}}
                for section in b.get('sections', []) for block in section.get('blocks', [])
                if isinstance(block, dict) for item in block.get('faq', [])
                if not has_marker(item['q']) and not has_marker(item['a'])]
    if not entities:
        return ''
    data = json.dumps({'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': entities},
                      ensure_ascii=False, indent=1).replace('</', '<\\/')
    return f'  <script type="application/ld+json">\n{data}\n  </script>\n'


def document_main(page: Page, fill) -> str:
    b = page.brief
    head = fill(ED_DOC_HEAD)
    banner = b.get('banner')
    if isinstance(banner, dict):              # 2026-12-03 : {"text", "public_only": true} (démo : ligne de pied de page)
        banner = banner.get('text')
    if banner:                                # Boutique (phase 10b) : « Mode démonstration : aucun paiement réel »
        head = head.replace('  <div class="ed-doc-head">\n',
                            f'  <p class="demo-banner" role="note">{rich(banner)}</p>\n  <div class="ed-doc-head">\n', 1)
    if b.get('cart_link') and not SHOP_DISABLED:   # Boutique (2026-12-02) : « Panier (n) », refus du paiement
        head = head.replace('  <div class="ed-doc-head">\n',
                            f'  <p class="shop-cart-link"><a href="{html.escape(page.href(b["cart_link"]))}">Panier'
                            '<span class="shop-count"></span></a></p>\n'
                            '  <p class="shop-notice" role="alert" hidden></p>\n  <div class="ed-doc-head">\n', 1)
    if b.get('updated'):
        head += f'    <p class="ed-doc-updated">{rich(b["updated"])}</p>\n'
    head += '  </div>\n'
    sections = []
    previous_group = None
    for i, section in enumerate(b.get('sections', [])):
        sid = section.get('id') or slugify(visible(section['title'])) or f'section-{i + 1}'
        body = '\n'.join(doc_block(block, page) for block in section.get('blocks', []))
        rendered = (f'    <section class="ed-doc-section" id="{html.escape(sid)}">\n'
                    f'      <h2 class="ed-h2">{rich(section["title"])}</h2>\n{body}\n    </section>')
        # `group` (Boutique, 2026-12-01) : sections consécutives du même groupe sur une même rangée
        group = section.get('group')
        if group and group == previous_group:
            sections[-1] = sections[-1].removesuffix('\n    </div>') + '\n' + rendered + '\n    </div>'
        elif group:
            sections.append('    <div class="ed-doc-row">\n' + rendered + '\n    </div>')
        else:
            sections.append(rendered)
        previous_group = group
    return (head + '  <div class="ed-doc-body">\n' + '\n'.join(sections) + '\n  </div>\n' + faq_jsonld(b)
            + fill(ED_DOC_CONTACT))


def highlight_re(word: str) -> re.Pattern:
    """Mot entier, ponctuation comprise (« l'héritage. ») : pas de lettre juste avant ni juste après."""
    return re.compile(rf'(?<!\w){re.escape(word)}(?!\w)')


def grad(text_html: str, words=None) -> str:
    """Mots clés en dégradé Aube (texte déjà rendu) ; sans liste de mots, tout le texte."""
    if words is None:
        return f'<span class="grad">{text_html}</span>'
    for word in words:
        text_html = highlight_re(word).sub(lambda m: f'<span class="grad">{m.group(0)}</span>', text_html, count=1)
    return text_html


def manifesto_faq(faq: dict) -> str:
    """FAQ intégrée à la page Vision (2026-12-01, fusion Vision + FAQ) : titre au style du
    manifeste, sommaire des rubriques, puis les rubriques (mêmes blocs que la mise en page
    « document »). {"id", "eyebrow", "title": [2 lignes], "lead", "updated", "sections": [...]}.
    Données structurées FAQPage incluses. Styles : shared/css/manifeste.css (.mf-faq)."""
    fid = html.escape(faq.get('id', 'faq'))
    sections, toc = [], []
    for i, section in enumerate(faq.get('sections', [])):
        sid = html.escape(section.get('id') or slugify(visible(section['title'])) or f'faq-{i + 1}')
        body = '\n'.join(doc_block(block) for block in section.get('blocks', []))
        toc.append(f'<li><a href="#{sid}">{rich(section["title"])}</a></li>')
        sections.append(f'      <section class="ed-doc-section" id="{sid}">\n'
                        f'      <h3 class="ed-h2">{rich(section["title"])}</h3>\n{body}\n      </section>')
    title = faq.get('title', ['Questions', 'fréquentes'])
    updated = f'\n      <p class="ed-doc-updated">{rich(faq["updated"])}</p>' if faq.get('updated') else ''
    lead = f'\n      <p class="mf-faq-lead">{rich(faq["lead"])}</p>' if faq.get('lead') else ''
    return (f'\n  <section class="mf-faq" id="{fid}" aria-labelledby="{fid}-t">\n'
            f'    <div class="mf-faq-head rise">\n'
            f'      <p class="ed-eyebrow">{rich(faq.get("eyebrow", "Questions fréquentes"))}</p>\n'
            f'      <h2 id="{fid}-t" class="mf-h2">{rich(title[0])}<br>{grad(rich(title[1]))}</h2>{lead}{updated}\n'
            f'    </div>\n'
            f'    <div class="mf-faq-grid">\n'
            f'      <nav class="mf-faq-toc" aria-label="Rubriques de la FAQ"><ul>{"".join(toc)}</ul></nav>\n'
            f'      <div class="mf-faq-body">\n' + '\n'.join(sections) + '\n      </div>\n'
            f'    </div>\n{faq_jsonld(faq)}  </section>')


def manifesto_main(page: Page, mail_row: str) -> str:
    """Mise en page « manifeste » (Vision, 2026-12-01) : ouverture typographique, manifeste,
    pôles en mosaïque de verre (« Bientôt »), formats jeunesse en lettres monumentales, 54 en très
    grand, bloc « Pour aller plus loin », contact par e-mail. Styles : shared/css/manifeste.css."""
    b = page.brief
    hero, about, benefits, results, contact, more = (b['hero'], b['about'], b['benefits'], b['results'],
                                                     b['contact'], b.get('more'))
    two = lambda lines, last=False: f'{rich(lines[0])}<br>{grad(rich(lines[1])) if last else rich(lines[1])}'
    words = hero.get('highlight', [])
    title = f'{grad(rich(hero["title"][0]), words)}<br>{grad(rich(hero["title"][1]), words)}'
    poles = ''.join(
        f'\n      <li class="glass rise p{i + 1}"><span class="vz-icon" aria-hidden="true">{build_site.icon(item["icon"])}</span>'
        f'{"<span class=\"soon\">Bientôt</span>" if item.get("soon") else ""}<p>{rich(no_orphan(item["text"]))}</p></li>'
        for i, item in enumerate(benefits['items']))
    formats = ''.join(f'<li class="rise">{rich(f)}</li>' for f in results['formats'])
    # le chiffre « featured » en premier, en très grand (54 pays) ; les autres dans l'ordre du contenu
    figures = sorted(b['figures'], key=lambda f: not f.get('featured'))
    figs = ''.join(f'<div class="vz-fig{" mf-54" if f.get("featured") else ""}"><dt>{html.escape(str(f["value"]))}'
                   f'{html.escape(figure_suffix(f))}</dt><dd>{rich(f["label"])}</dd></div>' for f in figures)
    more_html_ = ''
    if more:
        paras = ''.join(f'<p class="vz-more-p">{rich(t)}</p>' for t in more.get('paragraphs', []))
        if more.get('link'):
            paras += (f'<p class="vz-more-p"><a class="vz-more-link" href="{html.escape(page.href(more["link"]["href"]))}">'
                      f'{rich(more["link"]["label"])} <span aria-hidden="true">&rarr;</span></a></p>')
        qs = ''.join(f'<details class="more-q"><summary>{rich(q["q"])}</summary><p>{rich(q["a"])}</p></details>'
                     for q in more.get('faq', []))
        faq = (f'\n    <div class="vz-more-faq"><h3 class="more-faq-title">{rich(more.get("faq_title", "Questions fréquentes"))}</h3>'
               f'{qs}</div>') if qs else ''
        more_html_ = (f'\n  <section class="vz-more rise" aria-labelledby="vz-more-title">\n'
                      f'    <div class="vz-more-text"><h2 id="vz-more-title">{rich(more["title"])}</h2>{paras}</div>{faq}\n  </section>')
    eyebrow = hero.get('kicker') or hero.get('eyebrow', '')
    faq_html = manifesto_faq(b['faq']) if b.get('faq') else ''
    return f'''<main class="vz vz-mf" id="contenu" tabindex="-1">
  <section class="mf-hero">
    <div class="mf-sun" aria-hidden="true"></div>
    <svg class="mf-arcs" viewBox="0 0 800 800" aria-hidden="true"><circle cx="400" cy="400" r="398"/><circle cx="400" cy="400" r="300"/><circle cx="400" cy="400" r="202"/></svg>
    <hgroup class="mf-hero-text vz-hero-in">
      <p class="ed-eyebrow">{rich(eyebrow)}</p>
      <h1 class="mf-title">{title}</h1>
      <p class="mf-lead">{rich(hero["lead"])}</p>
    </hgroup>
  </section>
  <section class="mf-manif rise" aria-labelledby="mf-manif-t">
    <h2 id="mf-manif-t" class="mf-h2">{two(about["title"], last=True)}</h2>
    <p class="mf-manif-text">{rich(about["text"])}</p>
  </section>
  <section class="mf-poles" aria-labelledby="mf-poles-t">
    <h2 id="mf-poles-t" class="mf-h2 rise">{two(benefits["title"])}</h2>
    <ul class="mf-bento">{poles}
    </ul>
  </section>
  <section class="mf-youth" aria-labelledby="mf-youth-t">
    <h2 id="mf-youth-t" class="mf-h2 rise">{two(results["title"])}</h2>
    <p class="mf-youth-lead rise">{rich(results["lead"])}</p>
    <ul class="mf-formats">{formats}</ul>
  </section>
  <section class="mf-figs rise" aria-label="{attr(b.get("figures_label", "Chiffres"), "figures_label")}">
    <dl class="mf-figs-list">{figs}</dl>
  </section>{more_html_}{faq_html}
  <section class="mf-contact rise" id="contact" aria-labelledby="mf-contact-t">
    <h2 id="mf-contact-t">{rich(contact["title"][0])} {grad(rich(contact["title"][1]))}</h2>
    <p class="vz-contact-lead">{rich(contact["lead"])}</p>
    {mail_row}
    {share_html(page)}
  </section>
</main>'''


def ed_mobile_menu(page: Page, nav: list[dict], label: str) -> str:
    """Menu mobile des pages éditoriales (2026-12-01) : <details>/<summary>, sans JavaScript,
    utilisable au clavier ; affiché sous 1000 px à la place de la rangée de liens."""
    return (f'    <details class="ed-menu"><summary class="menu-btn">{html.escape(label)}'
            '<span class="menu-btn-lines" aria-hidden="true"><span></span><span></span></span></summary>\n'
            f'      <nav class="ed-menu-panel mobile-menu-panel" aria-label="{attr(label, "menu")}">\n'
            f'    <ul class="mobile-menu-list">\n{mobile_nav(page, nav)}\n    </ul>\n      </nav>\n    </details>')


def render_editorial(page: Page, nav: list[dict], version: str, preview: bool = False,
                     hidden: frozenset = frozenset()) -> pathlib.Path:
    """Page éditoriale sans 3D (gabarit engine/editorial.html) : même header, même barre, même
    pied de page que les pages cinématiques ; fond en dégradé de la palette de la page."""
    b = page.brief
    out = BUILD / page.slug
    page.out = out                               # cartes de la Boutique : images copiées dans <page>/assets/offres/
    page.preview = preview                       # parcours d'achat : mention à la place des boutons en prévisualisation
    if out.resolve().parent != BUILD.resolve():
        raise BuildError(f'dossier de sortie inattendu : {out}')
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    palette = b.get('background') or b['palette']     # fond : clé `background` (3 couleurs) ou palette
    theme = bar_theme(b) + (f':root {{ --ed-a: {palette[0]}; --ed-b: {palette[1]}; '
                            f'--ed-c: {palette[2] if len(palette) > 2 else palette[1]}; }}\n')
    (out / 'theme.css').write_text(theme, encoding='utf-8')
    mark_source = ROOT / b['mark'] if b.get('mark') else ENGINE / 'assets/brand/mark.svg'
    email = b.get('email', '')
    email_placeholder = not email or has_marker(email)
    if email_placeholder:
        email = DEV_EMAIL
    contact = b.get('contact', {})
    mail_href = f'mailto:{email}?subject={quote(contact.get("subject", ""), safe="")}'
    footer_links = [nav_link(page, entry) for entry in flat_nav(nav)]
    footer_links += [nav_link(page, {'label': b['footer'][key], 'href': target})
                     for key, target in LEGAL_LINKS if target not in hidden]
    cards = []
    for member in b.get('team', []):
        if member.get('photo'):
            photo = ROOT / member['photo']
            (out / 'assets/team').mkdir(parents=True, exist_ok=True)
            shutil.copyfile(photo, out / 'assets/team' / photo.name)
            v = hashlib.sha256(photo.read_bytes()).hexdigest()[:10]
            visual = (f'<img src="assets/team/{html.escape(photo.name)}?v={v}" '
                      f'alt="{attr("Portrait : " + member["name"], "team.name")}" width="480" height="480" loading="lazy">')
        else:                                        # photo pas encore fournie : silhouette + étiquette
            visual = (f'<span class="ed-photo-empty">{PHOTO_PLACEHOLDER}'
                      f'<span class="ed-photo-hint">{html.escape(b.get("photo_hint", "Photo à venir"))}</span>{BADGE}</span>')
        # un écran par membre (2026-11-20) : les fiches arrivent l'une après l'autre, un geste chacune
        cards.append('    <section class="ed-screen ed-member" role="listitem">\n'
                     '      <article class="ed-card">\n'
                     f'        <div class="ed-photo">{visual}</div>\n'
                     '        <div class="ed-card-text">\n'
                     f'          <h2 class="ed-name">{rich(member["name"])}</h2>\n'
                     f'          <p class="ed-role">{rich(member["role"])}</p>\n'
                     f'          <p class="ed-bio">{rich(member["bio"])}</p>\n'
                     '        </div>\n'
                     '      </article>\n'
                     '    </section>')
    hero, mission = b['hero'], b.get('mission', {})
    tokens = {
        'LANG': attr(b['lang'], 'lang'), 'VERSION': version,
        'THEME_VERSION': hashlib.sha256(theme.encode('utf-8')).hexdigest()[:10],
        'ROBOTS_META': robots_meta(b, preview), 'PREVIEW_BANNER': PREVIEW_BANNER if preview else '',
        'TITLE': attr(b['title'], 'title'), 'META_DESCRIPTION': attr(b['meta_description'], 'meta_description'),
        'ROOT': page.prefix, 'SHARED': f'{page.prefix or "./"}shared/',
        'HOME_HREF': page.href(''), 'HOME_STATE': '', 'NAV_HOME': attr(flat_nav(nav)[0]['label'], 'nav_pages[0]'),
        'BRAND': html.escape(b['brand']), 'BRAND_FULL': attr(b['brand_full'], 'brand_full'),
        'BRAND_LOGO': loader_logo_svg(ROOT / b['loader_logo'], 'hdr-') if b.get('loader_logo') else mark_svg(mark_source),
        'NAV_LABEL': attr(b['nav_label'], 'nav_label'), 'NAV_PAGES': header_nav(page, nav),
        'NAV_CONTACT': html.escape(b['nav_contact']),
        # préchargeur L2, comme les pages 3D (2026-11-20)
        'LOADER_HINT': html.escape(b['loader_hint']),
        'LOADER_LOGO': loader_logo_svg(ROOT / b['loader_logo']) if b.get('loader_logo') else mark_svg(mark_source),
        'LOADER_TAGLINE': (f'    <span class="loader-tagline">{html.escape(b["loader_tagline"])}</span>\n'
                           if b.get('loader_tagline') else ''),
        'EYEBROW': rich(hero.get('eyebrow', '')), 'T_A': rich(hero['title'][0]), 'T_B': rich(hero['title'][1]),
        'LEAD': rich(hero.get('lead', '')), 'TEAM_LABEL': attr(b.get('team_label', 'Équipe'), 'team_label'),
        'TEAM': '\n'.join(cards), 'MISSION_TITLE': rich(mission.get('title', '')),
        'MISSION_TEXT': rich(mission.get('text', '')),
        'CT_TITLE': rich(contact.get('title', '')), 'CT_LEAD': rich(contact.get('lead', '')),
        'EMAIL': html.escape(email), 'EMAIL_BADGE': BADGE if email_placeholder else '',
        'SOCIAL_CONTACT': social_html(b, 'contact'),
        'MAIL_HREF': html.escape(mail_href, quote=True),
        'FOOTER_NAV_LABEL': attr(b['footer_nav_label'], 'footer_nav_label'),
        'FOOTER_NAV': '\n'.join(f'    {link}' for link in footer_links),
        'YEAR': html.escape(b['year']), 'FOOTER_SIGNATURE': rich(b['footer'].get('signature', '')),
        'DEMO_NOTICE': demo_notice(b),
        'FOOTER_TOP': html.escape(b['footer']['top']),
        'SEO_HEAD': seo_head(page), 'SKIP_LABEL': html.escape(b['skip_link']),
    }
    tokens['SHARE'] = share_html(page)
    fill = lambda text: re.sub(r'{{(\w+)}}', lambda m: tokens.get(m.group(1), m.group(0)), text)
    layout = b.get('layout', 'screens')
    tokens['MOBILE_MENU'] = ed_mobile_menu(page, nav, b['menu'])
    tokens['PAGE_CSS'] = ''
    if layout == 'manifeste':
        tokens['MAIN'] = manifesto_main(page, fill(
            '<p class="vz-mail-row"><a class="vz-mail" href="{{MAIL_HREF}}">{{EMAIL}} '
            '<span aria-hidden="true">&#8599;</span></a>{{EMAIL_BADGE}}</p>'))
        tokens['PAGE_CSS'] = fill('<link rel="stylesheet" href="{{SHARED}}css/manifeste.css?v={{VERSION}}">\n')
    elif layout == 'document':
        tokens['MAIN'] = document_main(page, fill)
    else:
        tokens['MAIN'] = fill(ED_SCREENS_MAIN)
    # verre 3D des fiches : seulement s'il y a des fiches (sinon Three.js serait chargé pour rien)
    # verre 3D des fiches : Qui sommes-nous (screens) et cartes de la Boutique (`glass_cards`, 2026-12-02)
    tokens['GLASS_SCRIPTS'] = fill(ED_GLASS_SCRIPTS) if layout == 'screens' or b.get('glass_cards') else ''
    # parcours d'achat (2026-12-02) : script chargé en local seulement, jamais en prévisualisation
    if b.get('shop') and not SHOP_DISABLED:
        tokens['GLASS_SCRIPTS'] += fill('<script src="{{SHARED}}js/boutique.js?v={{VERSION}}" defer></script>\n')
    template = (ENGINE / 'editorial.html').read_text(encoding='utf-8')
    missing = sorted(set(re.findall(r'{{(\w+)}}', template)) - set(tokens))
    if missing:
        raise BuildError(f'{page.slug} : valeurs manquantes pour ' + ', '.join(missing))
    page_html = re.sub(r'{{(\w+)}}', lambda m: tokens.get(m.group(1), m.group(0)), template)
    (out / 'index.html').write_text(page_html, encoding='utf-8')
    print(f'  {page.slug:<14} page éditoriale → build/{page.slug}/')
    return out


def render_page(page: Page, nav: list[dict], version: str, preview: bool = False,
                hidden: frozenset = frozenset()) -> pathlib.Path:
    """hidden : pages pas encore construites, retirées du footer en prévisualisation."""
    b = page.brief
    out = BUILD / page.slug
    if out.resolve().parent != BUILD.resolve():
        raise BuildError(f'dossier de sortie inattendu : {out}')
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    # forme : nom de bibliothèque, ou chemin d'un SVG relatif à la racine du projet
    shape = b['shape']
    shape_spec = str(ROOT / shape) if shape.lower().endswith('.svg') else shape
    note = build_site.resolve_shape(shape_spec, out, 'shape.svg')
    # Empreinte de la forme dans son URL : une nouvelle forme n'est jamais servie depuis le cache.
    shape_version = hashlib.sha256((out / 'assets/shapes/shape.svg').read_bytes()).hexdigest()[:10]
    config = ('// Généré par engine/tools/build_all.py : ne pas modifier, éditer content/'
              f'{page.slug}.json.\n'
              'export default {\n'
              f"    shapes: ['./assets/shapes/shape.svg?v={shape_version}'],\n"
              f"    palette: [{', '.join(repr(c) for c in b['palette'])}],\n"
              f"    fragments: {int(b.get('fragments', 4))}"
              + (f",\n    frame: {json.dumps(b['frame'])}" if b.get('frame') else '')
              # teinte du verre de l'objet (§4 bis) : glass_tint, glass_tint_mix, _distance, _glow
              + ''.join(f",\n    glass_tint{'' if key == 'color' else '_' + key}: {json.dumps(value)}"
                        for key, value in (b.get('glass_tint') or {}).items())
              # couleurs du logo peintes dans l'espace de la forme (phase 06 bis)
              + (f",\n    glass_paint: {json.dumps(b['glass_paint'], ensure_ascii=False)}" if b.get('glass_paint') else '')
              # halo derrière l'objet et angle de repos (2026-11-20)
              + (f",\n    glass_halo: {json.dumps(b['glass_halo'])}" if b.get('glass_halo') else '')
              + (f",\n    glass_rotation: {json.dumps(b['glass_rotation'])}" if b.get('glass_rotation') else '')
              + '\n};\n')
    (out / 'config.js').write_text(config, encoding='utf-8')
    # palette en variables CSS (phase 10) : le fond de la page sans 3D existe même si app.js ne tourne pas
    theme = bar_theme(b) + ':root { ' + ' '.join(f'--p{i}: {c};' for i, c in enumerate(b['palette'])) + ' }\n'
    (out / 'theme.css').write_text(theme, encoding='utf-8')

    mark_source = ROOT / b['mark'] if b.get('mark') else ENGINE / 'assets/brand/mark.svg'
    if not mark_source.exists():
        raise BuildError(f'symbole introuvable : {mark_source}')

    email = b.get('email', '')
    email_placeholder = not email or has_marker(email)
    if email_placeholder:
        email = DEV_EMAIL
    contact = b['contact']
    subject = contact.get('subject', '')
    mail_href = f'mailto:{email}?subject={quote(subject, safe="")}'

    footer_links = [nav_link(page, entry) for entry in flat_nav(nav)]
    footer_links += [nav_link(page, {'label': b['footer'][key], 'href': target})
                     for key, target in LEGAL_LINKS if target not in hidden]
    hero = b['hero']
    # Badge produit (§4 bis) : le logo est copié tel quel, octet pour octet, jamais modifié.
    badge_html = ''
    if hero.get('badge'):
        logo = ROOT / hero['badge']['logo']
        (out / 'assets/brand').mkdir(parents=True, exist_ok=True)
        shutil.copyfile(logo, out / 'assets/brand' / logo.name)
        logo_version = hashlib.sha256(logo.read_bytes()).hexdigest()[:10]
        badge_html = (f'  <p class="hero-badge"><span class="hero-badge-tile"><img src="assets/brand/{html.escape(logo.name)}'
                      f'?v={logo_version}" alt="" width="40" height="40"></span>'
                      f'<span class="hero-badge-label">{rich(hero["badge"]["label"])}</span></p>\n')
        if hero['badge'].get('tagline'):             # signature du produit, sous le badge
            badge_html += f'  <p class="hero-tagline">{rich(hero["badge"]["tagline"])}</p>\n'
    ctas = [cta_html(page, hero['cta'], True, email)] if hero.get('cta') else []
    if hero.get('cta_secondary'):
        ctas.append(cta_html(page, hero['cta_secondary'], False, email))
    for extra in hero.get('ctas_extra', []):     # 2026-12-03 : « Acheter » (démo) vers la carte de la Boutique
        ctas.append(cta_html(page, extra, False, email))

    tokens = {
        'LANG': attr(b['lang'], 'lang'), 'VERSION': version,
        'THEME_VERSION': hashlib.sha256(theme.encode('utf-8')).hexdigest()[:10],
        'ROBOTS_META': PREVIEW_ROBOTS if preview else '', 'PREVIEW_BANNER': PREVIEW_BANNER if preview else '',
        'CONFIG_VERSION': hashlib.sha256(config.encode('utf-8')).hexdigest()[:10],
        'YEAR': html.escape(b['year']), 'DEMO_NOTICE': demo_notice(b),
        'TITLE': attr(b['title'], 'title'), 'META_DESCRIPTION': attr(b['meta_description'], 'meta_description'),
        'ROOT': page.prefix, 'SHARED': f'{page.prefix or "./"}shared/',   # import map : « ./ » obligatoire
        'HOME_HREF': page.href(''), 'HOME_STATE': 'current' if page.slug == HOME else '',
        'NAV_HOME': attr(flat_nav(nav)[0]['label'], 'nav_pages[0]'),
        'BRAND': html.escape(b['brand']), 'BRAND_FULL': attr(b['brand_full'], 'brand_full'),
        'BRAND_MARK': mark_svg(mark_source),
        # header : logo en couleurs (fidèle à l'image de référence), sinon le symbole monochrome
        'BRAND_LOGO': loader_logo_svg(ROOT / b['loader_logo'], 'hdr-') if b.get('loader_logo') else mark_svg(mark_source),
        'LOADER_HINT': html.escape(b['loader_hint']), 'NAV_LABEL': attr(b['nav_label'], 'nav_label'),
        'LOADER_LOGO': loader_logo_svg(ROOT / b['loader_logo']) if b.get('loader_logo') else mark_svg(mark_source),
        # ligne optionnelle sous le nom (retirée le 2026-11-20 à la demande du porteur du projet)
        'LOADER_TAGLINE': (f'    <span class="loader-tagline">{html.escape(b["loader_tagline"])}</span>\n'
                           if b.get('loader_tagline') else ''),
        'FOOTER_NAV_LABEL': attr(b['footer_nav_label'], 'footer_nav_label'),
        'MENU_LABEL': html.escape(b['menu']), 'NAV_CONTACT': html.escape(b['nav_contact']),
        'NAV_PAGES': header_nav(page, nav),
        'MOBILE_NAV': mobile_nav(page, nav),
        'FOOTER_NAV': '\n'.join(f'      {link}' for link in footer_links),
        'HERO_BADGE': badge_html,
        'HERO_HEAD': hero_head(hero),
        'T1_A': rich(hero['title'][0]), 'T1_B': rich(hero['title'][1]), 'LEAD_1': rich(hero['lead']),
        'HERO_CTAS': (('      <div class="hero-ctas">\n' + '\n'.join(ctas) + '\n      </div>'
                       + (f'\n      <p class="hero-cta-hint">{rich(hero["cta_hint"])}</p>'
                          if hero.get('cta_hint') else '')) if ctas else ''),
        'T2_A': rich(b['about']['title'][0]), 'T2_B': rich(b['about']['title'][1]), 'ABOUT': rich(b['about']['text']),
        'ABOUT_LINK': (f'\n  <p class="slide-more"><a class="slide-more-link" href="{html.escape(page.href(b["about"]["link"]["href"]))}">'
                       f'{rich(b["about"]["link"]["label"])} <span aria-hidden="true">&rarr;</span></a></p>'
                       if b['about'].get('link') else ''),
        'T3_A': rich(b['benefits']['title'][0]), 'T3_B': rich(b['benefits']['title'][1]),
        'BENEFITS': '\n'.join(benefit_html(page, item) for item in b['benefits']['items']),
        # galerie réservée à la démo (demo_only) et retirée de la version publique : chapitre 4 sans bande,
        # avec le texte `results.public` (titre, accroche) — Kratos, 2026-12-02
        'T4_A': rich(results_text(b)['title'][0]), 'T4_B': rich(results_text(b)['title'][1]),
        'RESULTS_LEAD': rich(results_text(b)['lead']),
        # chapitre 4 : chiffres clés, ou captures de l'application à leur place (results.captures, 2026-12-01)
        'RESULTS_BODY': (gallery_html(page, out, in_chapter=True) if captures_in_chapter(b) else
                         '' if (b['results'].get('captures') and b['results'].get('public')) else
                         '  <dl class="figures">\n' + '\n'.join(figure_html(item) for item in b['figures']) + '\n  </dl>'),
        'CT_A': rich(contact['title'][0]), 'CT_B': rich(contact['title'][1]), 'CONTACT_LEAD': rich(contact['lead']),
        'CONTACT_CLASS': ' has-more' if b.get('more') or b.get('gallery') else '', 'CONTACT_MORE': more_html(page),
        'GALLERY': gallery_html(page, out),
        # visionneuse des captures (2026-12-02) : seulement sur les pages qui en ont
        'LIGHTBOX_SCRIPT': (f'<script src="{page.prefix or "./"}shared/js/lightbox.js?v={version}" defer></script>\n'
                            if b.get('gallery') else ''),
        'EMAIL': html.escape(email), 'EMAIL_BADGE': BADGE if email_placeholder else '',
        'SOCIAL_CONTACT': social_html(b, 'contact'),
        'MAIL_HREF': html.escape(mail_href, quote=True), 'FORM_SUBJECT': attr(subject, 'contact.subject'),
        'FORM_SELECT': select_html(contact),
        'FORM_NOTICE': f'      <p class="form-notice">{rich(contact["notice"])}</p>' if contact.get('notice') else '',
        'FOOTER_SIGNATURE': rich(b['footer'].get('signature', '')), 'FOOTER_TOP': html.escape(b['footer']['top']),
        'SEO_HEAD': seo_head(page), 'FALLBACK_IMG': fallback_image(page, out),
        'SKIP_LABEL': html.escape(b['skip_link']),
    }
    form = b['form']
    for token, key in (('FORM_TITLE', 'title'), ('F_NAME', 'name'), ('F_EMAIL', 'email'), ('F_COMPANY', 'company'),
                       ('F_PROJECT', 'project'), ('F_OPTIONAL', 'optional'), ('FORM_NOTE', 'note'),
                       ('FORM_BUTTON', 'button')):
        tokens[token] = rich(form[key])
    for token, key in (('F_NAME_PLACEHOLDER', 'name_placeholder'), ('F_EMAIL_PLACEHOLDER', 'email_placeholder'),
                       ('F_COMPANY_PLACEHOLDER', 'company_placeholder'),
                       ('F_PROJECT_PLACEHOLDER', 'project_placeholder')):
        tokens[token] = attr(form[key], f'form.{key}')

    template = (ENGINE / 'index.html').read_text(encoding='utf-8')
    missing = sorted(set(re.findall(r'{{(\w+)}}', template)) - set(tokens))
    if missing:
        raise BuildError(f'{page.slug} : valeurs manquantes pour ' + ', '.join(missing))
    page_html = re.sub(r'{{(\w+)}}', lambda m: tokens.get(m.group(1), m.group(0)), template)
    # results.lead vide (2026-11-22, accueil) : pas de paragraphe vide sous le titre
    page_html = re.sub(r'\n?[ \t]*<p class="slide-desc"></p>', '', page_html)
    (out / 'index.html').write_text(page_html, encoding='utf-8')
    print(f'  {page.slug:<14} {note} → build/{page.slug}/')
    return out


# ---- assemblage --------------------------------------------------------------------------

def shared_version() -> str:
    digest = hashlib.sha256()
    for source, _ in SHARED_SOURCES:
        path = ENGINE / source
        files = sorted(p for p in path.rglob('*') if p.is_file() and p.suffix != '.ttf') if path.is_dir() else [path]
        for file in files:
            digest.update(file.relative_to(ENGINE).as_posix().encode('utf-8'))
            digest.update(file.read_bytes())
    return digest.hexdigest()[:10]


def copy_shared(version: str):
    target = DIST / 'shared'
    if target.exists():
        shutil.rmtree(target)
    for source, dest in SHARED_SOURCES:
        src, dst = ENGINE / source, target / dest
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns(*SHARED_IGNORE), dirs_exist_ok=True)
        else:
            shutil.copyfile(src, dst)
    (target / '.version').write_text(version + '\n', encoding='utf-8')


def install_page(page: Page, built: pathlib.Path):
    target = DIST / page.path
    for sub in ('assets/shapes', 'assets/brand', 'assets/team', 'assets/galerie', 'assets/offres'):
        if (target / sub).exists():
            shutil.rmtree(target / sub)
    target.mkdir(parents=True, exist_ok=True)
    for name in ('index.html', 'config.js', 'theme.css'):
        if (built / name).exists():
            shutil.copyfile(built / name, target / name)
        elif (target / name).exists():                     # une page éditoriale n'a pas de config.js :
            (target / name).unlink()                        # pas de reste d'une ancienne page 3D (--only)
    for sub in ('assets/shapes', 'assets/brand', 'assets/team', 'assets/galerie', 'assets/offres'):   # brand : logo du badge ; galerie : captures ; offres : cartes de la Boutique
        if (built / sub).exists():
            shutil.copytree(built / sub, target / sub)
    # phase 10 : image fixe du repli sans 3D et image de partage (Open Graph) de la page
    for source, dest in ((built / 'assets/repli.webp', target / 'assets/repli.webp'),
                         (ROOT / 'brand/partage' / f'{page.slug}.png', target / 'partage.png')):
        if source.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, dest)
        elif dest.exists():
            dest.unlink()


def favicon_svg(mark: pathlib.Path) -> str:
    svg = mark_svg(mark)
    match = re.search(r'viewBox="([\d.\-]+) ([\d.\-]+) ([\d.]+) ([\d.]+)"', svg)
    if not match:
        raise BuildError(f'{mark.name} : viewBox illisible')
    x, y, w, h = (float(v) for v in match.groups())
    side = max(w, h) * 1.08                              # carré, petite marge
    sx, sy = x - (side - w) / 2, y - (side - h) / 2
    svg = svg.replace(match.group(0), f'viewBox="{sx:g} {sy:g} {side:g} {side:g}"')
    svg = svg.replace('currentColor', FAVICON_FILL)
    if FAVICON_BACKGROUND:
        rect = (f'<rect x="{sx:g}" y="{sy:g}" width="{side:g}" height="{side:g}" rx="{side * 0.22:g}" '
                f'fill="{FAVICON_BACKGROUND}"/>')
        svg = re.sub(r'(<svg[^>]*>)', r'\1' + rect, svg, count=1)
    return svg + '\n'


def write_root_files(site: dict, pages: list[Page], preview: bool = False):
    home = pages[0].brief
    mark = ROOT / home['mark'] if home.get('mark') else ENGINE / 'assets/brand/mark.svg'
    (DIST / 'favicon.svg').write_text(favicon_svg(mark), encoding='utf-8')
    for name in FAVICON_PNG:                      # phase 10 : PNG rasterisés en QA (qa/tools/images_partage.py)
        source = ROOT / 'brand/favicon' / name
        if source.exists():
            shutil.copyfile(source, DIST / name)
    domain = site.get('domain', '')
    robots = 'User-agent: *\nAllow: /\n'
    if preview:                                   # prévisualisation : tout est interdit, pas de sitemap
        robots = 'User-agent: *\nDisallow: /\n'
    if domain and not has_marker(domain) and not preview:
        base = 'https://' + domain.strip('/').removeprefix('https://').removeprefix('http://') + '/'
        urls = ''.join(f'  <url><loc>{html.escape(base + p.path)}</loc></url>\n' for p in pages
                       if not p.brief.get('noindex'))      # pages de remerciement : hors sitemap
        (DIST / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
                                          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                          f'{urls}</urlset>\n', encoding='utf-8')
        robots += f'Sitemap: {base}sitemap.xml\n'
    else:
        (DIST / 'sitemap.xml').unlink(missing_ok=True)
    (DIST / 'robots.txt').write_text(robots, encoding='utf-8')
    shutil.copyfile(ENGINE / 'serve.py', DIST / 'serve.py')
    write_redirects(site.get('redirects', {}), {p.path for p in pages})


def write_redirects(redirects: dict, page_paths: set):
    """Anciennes adresses (content/site.json → redirects : {"faq/": "vision/#faq"}) : page minimale
    qui renvoie vers la nouvelle (meta refresh + lien), hors sitemap, noindex. Aucun script."""
    for old, new in redirects.items():
        if not re.fullmatch(r'[a-z0-9-]+/', old) or old in page_paths:
            raise BuildError(f'redirection invalide ou masquant une page : {old}')
        target = '../' + new
        dest = DIST / old / 'index.html'
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text('<!doctype html>\n<html lang="fr">\n<head>\n<meta charset="utf-8">\n'
                        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
                        '<meta name="robots" content="noindex">\n'
                        f'<meta http-equiv="refresh" content="0; url={html.escape(target, quote=True)}">\n'
                        '<title>Page déplacée | Legacy Corporation</title>\n</head>\n<body>\n'
                        f'<p>Cette page a déménagé : <a href="{html.escape(target, quote=True)}">continuer</a>.</p>\n'
                        '</body>\n</html>\n', encoding='utf-8')


# ---- vérifications -----------------------------------------------------------------------

class LinkCollector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.bad_outbound, self.importmap, self._in_map = [], [], '', False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        for key in ('href', 'src', 'action', 'poster'):
            if attrs.get(key):
                link = attrs[key]
                if tag == 'a' and key == 'href' and is_outbound(link):
                    # Lien sortant autorisé (règle 8) : rel="noopener", même onglet.
                    if 'noopener' not in (attrs.get('rel') or '').split() or attrs.get('target'):
                        self.bad_outbound.append(link)
                    continue
                if tag == 'link' and attrs.get('rel') == 'canonical' and is_outbound(link):
                    continue                      # phase 10 : adresse déclarée, jamais téléchargée
                self.links.append(link)
        if tag == 'script' and attrs.get('type') == 'importmap':
            self._in_map = True

    def handle_endtag(self, tag):
        if tag == 'script':
            self._in_map = False

    def handle_data(self, data):
        if self._in_map:
            self.importmap += data


EXTERNAL = re.compile(r'^(?:[a-z][a-z0-9+.-]*:)?//', re.I)


def check_target(origin: pathlib.Path, link: str, problems: dict):
    if link.startswith(('#', 'mailto:', 'data:')):
        return
    if EXTERNAL.match(link) or link.lower().startswith(('http:', 'https:')):
        problems['external'].append(f'{origin.relative_to(DIST).as_posix()} → {link}')
        return
    clean = link.split('#')[0].split('?')[0]
    if not clean:
        return
    target = (origin.parent / clean).resolve()
    if target.is_dir() or clean.endswith('/'):
        target = target / 'index.html'
    if target.exists():
        return
    try:
        rel = target.relative_to(DIST.resolve()).as_posix()
    except ValueError:
        problems['broken'].append(f'{origin.relative_to(DIST).as_posix()} → {link} (hors de dist/)')
        return
    page_dir = rel.removesuffix('index.html')
    bucket = 'pending' if page_dir in PLANNED else 'broken'
    problems[bucket].append(f'{origin.relative_to(DIST).as_posix()} → {link}')


def verify() -> dict:
    problems = {'tokens': [], 'broken': [], 'pending': [], 'external': [], 'other': []}
    for page_file in sorted(DIST.rglob('index.html')):
        text = page_file.read_text(encoding='utf-8')
        for token in sorted(set(re.findall(r'{{\w+}}', text))):
            problems['tokens'].append(f'{page_file.relative_to(DIST).as_posix()} : {token}')
        collector = LinkCollector()
        collector.feed(text)
        for link in collector.links:
            check_target(page_file, link, problems)
        for link in collector.bad_outbound:
            problems['external'].append(f'{page_file.relative_to(DIST).as_posix()} → {link} '
                                        '(lien sortant sans rel="noopener" ou avec target)')
        if collector.importmap.strip():
            for link in json.loads(collector.importmap).get('imports', {}).values():
                check_target(page_file, link, problems)
    for css in DIST.rglob('*.css'):
        text = css.read_text(encoding='utf-8')
        for link in re.findall(r'url\(\s*["\']?([^"\')]+)|@import\s+["\']([^"\']+)', text):
            check_target(css, link[0] or link[1], problems)
    js_external = re.compile(r'''(?:\bimport\s*(?:[\w*{}\s,]+from\s*)?|\bimport\(\s*|\bfetch\(\s*)['"`]((?:[a-z]+:)?//[^'"`]+)''', re.I)
    for js in DIST.rglob('*.js'):
        for link in js_external.findall(js.read_text(encoding='utf-8')):
            problems['external'].append(f'{js.relative_to(DIST).as_posix()} → {link}')
    copies = list(DIST.rglob('three.module.js'))
    if len(copies) != 1:
        problems['other'].append(f'{len(copies)} copies de three.module.js dans dist/ (1 attendue)')
    return problems


# ---- programme ---------------------------------------------------------------------------

def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description='Construit le site Legacy Corp dans dist/.')
    parser.add_argument('--only', metavar='PAGE', help='une seule page (ex. accueil), plus shared/')
    parser.add_argument('--production', action='store_true', help='échoue s\'il reste un placeholder')
    parser.add_argument('--preview', action='store_true',
                        help='prévisualisation privée : [PROVISOIRE] autorisés, noindex, bandeau, '
                             'pages non construites retirées des liens')
    parser.add_argument('--demo', action='store_true',
                        help='démo Cloudflare (2026-12-02) : comme --preview (noindex, bandeau) mais AVEC '
                             'l\'achat de démonstration (API en mode démonstration sur la même adresse)')
    args = parser.parse_args(argv)
    global SHOP_DISABLED, PREVIEW_BANNER, PUBLIC_EDITION
    if args.demo and (args.preview or args.production or args.only):
        raise BuildError('--demo construit tout le site, seul : --preview, --production et --only sont refusés.')
    production, only, preview = args.production, args.only, args.preview or args.demo
    # 2026-12-04 : la version publique ne vend rien (pas de parcours d'achat ouvert à tous sans mention) ;
    # l'achat n'existe que dans la démo à accès réservé (Cloudflare Access) et en local
    SHOP_DISABLED = args.preview or production
    PUBLIC_EDITION = production
    if args.demo:                  # 2026-12-03 : la ligne discrète de pied de page suffit (pas de languette)
        PREVIEW_BANNER = ''
    if production and only:
        raise BuildError('--production construit tout le site : --only est refusé.')
    if preview and (production or only):
        raise BuildError('--preview construit tout le site, hors production : --only et --production sont refusés.')

    site, pages = load_pages()
    for page in pages:             # 2026-12-03 : publique sans demo_only, démo sans public_only
        page.brief = strip_demo(page.brief) if production else strip_public(page.brief)
    errors = validate_nav(site.get('nav_pages')) + validate_social(site) + [e for page in pages for e in validate(page)]
    if errors:
        raise BuildError('briefs invalides :\n  - ' + '\n  - '.join(errors))
    targets = pages
    if only:
        targets = [p for p in pages if p.slug == only]
        if not targets:
            raise BuildError(f'page inconnue : {only} (pages : {", ".join(p.slug for p in pages)})')
        if not (DIST / 'shared/.version').exists():
            raise BuildError('dist/ n\'a pas encore de shared/ : lance d\'abord un build complet.')

    nav = site['nav_pages']
    hidden = frozenset()
    if preview:
        # Pages prévues mais pas encore construites : retirées du menu et du footer.
        hidden = frozenset(PLANNED - {p.path for p in pages})
        nav = [dict(e, items=[i for i in e['items'] if i['href'] not in hidden]) if 'items' in e else e
               for e in nav if e.get('href') not in hidden]
        nav = [e for e in nav if 'items' not in e or e['items']]
    version = shared_version()
    mode = ('PRODUCTION' if production else 'DÉMO (Cloudflare, achat de démonstration)' if args.demo
            else 'PRÉVISUALISATION (sans achat)' if preview else 'développement')
    print(f'Build {mode} : {len(targets)} page(s), shared v{version}')
    built = [(page, (render_editorial if page.brief.get('template') == 'editorial' else render_page)(
        page, nav, version, preview, hidden)) for page in targets]

    warnings = []
    if only:
        previous = (DIST / 'shared/.version').read_text(encoding='utf-8').strip()
        if previous != version:
            warnings.append('shared/ a changé : relance un build complet '
                            '(les autres pages pointent encore vers l\'ancienne version).')
            copy_shared(version)
    else:
        # On vide dist/ sans supprimer le dossier : sous Windows, un serveur lancé depuis
        # dist/ le verrouille (et il peut rester ouvert pendant les builds).
        DIST.mkdir(exist_ok=True)
        for child in DIST.iterdir():
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()
        copy_shared(version)
    for page, out in built:
        install_page(page, out)
    write_root_files(site, pages, preview)
    (DIST / '.build-mode').write_text('demo\n' if args.demo else 'preview\n' if args.preview
                                      else 'production\n' if production else 'dev\n', encoding='utf-8')

    problems = verify()
    fatal = problems['tokens'] + problems['broken'] + problems['external'] + problems['other']
    # phase 10 : images de partage et de repli ; plus jamais de formulaire posté vers mailto:
    # (avertissement « Mixed Content » en HTTPS)
    images = [f'image de partage absente : brand/partage/{p.slug}.png (qa/tools/images_partage.py)'
              for p, _ in built if not p.brief.get('noindex') and not (DIST / p.path / 'partage.png').exists()]
    images += [f'image de repli absente : brand/repli/{p.slug}.webp (qa/tools/images_objets.py)'
               for p, _ in built if p.brief.get('template') != 'editorial' and not (DIST / p.path / 'assets/repli.webp').exists()]
    images += [f'icône absente : brand/favicon/{name}' for name in FAVICON_PNG if not (DIST / name).exists()]
    (fatal if production else warnings).extend(images)
    for page_file in DIST.rglob('index.html'):
        if re.search(r'<form[^>]*action="mailto:', page_file.read_text(encoding='utf-8')):
            fatal.append(f'formulaire posté vers mailto: : dist/{page_file.relative_to(DIST).as_posix()}')
    # Comptés sur les fichiers bruts : un champ de site.json n'est compté qu'une fois.
    placeholders = [(f.stem, path) for f in sorted(CONTENT.glob('*.json'))
                    for path in walk_markers(strip_demo(load_json(f)) if production else load_json(f))]
    if production:
        # 2026-12-02 : achat de démonstration seulement, et jamais de témoignage fictif ni de maquette
        fatal += shop_production_errors(site.get('shop_mode'), load_catalogue())
        demo_products = [pid for pid, prod in load_catalogue_raw()['products'].items() if prod.get('demo_only')]
        for page_file in DIST.rglob('index.html'):
            text = page_file.read_text(encoding='utf-8')
            for pid in demo_products:          # 2026-12-03 : Kratos Entreprise, pack Lyrics & Vocab
                if f'"{pid}"' in text:
                    fatal.append(f'produit réservé à la démo ({pid}) dans la version publique : '
                                 f'dist/{page_file.relative_to(DIST).as_posix()}')
        for page_file in DIST.rglob('index.html'):
            text = page_file.read_text(encoding='utf-8')
            for needle, what in (('Exemple fictif', 'témoignage fictif'), ('class="testimonial', 'bloc de témoignages'),
                                 ('captures-band-notice', 'mention de maquettes'), ('Maquettes de conception', 'maquettes')):
                if needle in text:
                    fatal.append(f'{what} dans la version publique : dist/{page_file.relative_to(DIST).as_posix()}')
    pending = sorted({re.sub(r'^(\.\./)+', '', x.split(' → ')[1]) for x in problems['pending']})
    if production:
        fatal += [f'lien vers une page pas encore construite : {x}' for x in pending]
        fatal += [f'[PROVISOIRE] restant : content/{name}.json → {path}' for name, path in placeholders]
        # phase 10b : prix lus par la Boutique dans le catalogue de l'API (docs/07 § 6)
        fatal += [f'[PROVISOIRE] restant : {CATALOGUE.relative_to(ROOT).as_posix()} → {path}'
                  for path in walk_markers({k: v for k, v in load_catalogue().items() if k != 'description'})]
        email = site.get('email', '')
        if not email or has_marker(email) or email == DEV_EMAIL:
            fatal.append('adresse e-mail de contact non fournie (content/site.json → email)')
        if not site.get('domain') or has_marker(site.get('domain')):
            fatal.append('nom de domaine non fourni (content/site.json → domain)')
        for page_file in DIST.rglob('index.html'):
            if 'class="provisional"' in page_file.read_text(encoding='utf-8'):
                fatal.append(f'étiquette « Provisoire » encore affichée : dist/{page_file.relative_to(DIST).as_posix()}')
    elif preview:
        # Aucun lien ne doit mener à une page introuvable dans la version partagée.
        fatal += [f'lien vers une page pas encore construite : {x}' for x in pending]
    else:
        if pending:
            warnings.append('liens vers des pages prévues, pas encore construites (nav et footer) : '
                            + ', '.join(pending))

    for warning in dict.fromkeys(warnings):
        print(f'  AVERTISSEMENT : {warning}')
    if not production:
        badges = {p.slug: (DIST / p.path / 'index.html').read_text(encoding='utf-8').count('class="provisional"')
                  for p in pages if (DIST / p.path / 'index.html').exists()}
        print(f'  Placeholders [PROVISOIRE] : {len(placeholders)} champ(s) ; étiquettes affichées : '
              + ', '.join(f'{slug} {count}' for slug, count in badges.items()))
    if fatal:
        raise BuildError('vérifications en échec :\n  - ' + '\n  - '.join(dict.fromkeys(fatal)))
    if preview:
        print('  Prévisualisation : noindex, nofollow ; robots.txt Disallow: / ; bandeau ; masquées : '
              + (', '.join(sorted(hidden)) or 'aucune'))
    print(f'Site prêt dans {DIST.relative_to(ROOT)}/ — servir : cd dist && python serve.py 5180')
    return 0


if __name__ == '__main__':
    for stream in (sys.stdout, sys.stderr):   # console Windows en cp1252 : accents et flèches
        stream.reconfigure(encoding='utf-8', errors='replace')
    try:
        raise SystemExit(main(sys.argv[1:]))
    except BuildError as error:
        print(f'ÉCHEC du build : {error}', file=sys.stderr)
        raise SystemExit(1)
