"""Prototypes de la page Vision en gabarit éditorial (outil de dev uniquement).

    python engine/tools/build_all.py            # dist/ à jour (la FAQ sert de coquille)
    python qa/prototypes/vision-editorial/generer.py

Écrit dist/test-vision-a/, -b/, -c/ : la coquille éditoriale de dist/faq/ (header, préchargeur,
pied de page), le contenu de content/vision.json rendu par les fonctions du build (typographie,
pastilles « Provisoire », icônes, partage), le menu mobile en <details>, et la feuille de la
direction. Ces pages disparaissent au prochain build (dist/ est vidé) ; ne jamais les publier.
"""
import html
import pathlib
import re
import shutil
import sys
from urllib.parse import quote

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'engine' / 'tools'))
import build_all  # noqa: E402
import build_site  # noqa: E402

DIST = ROOT / 'dist'
site, pages = build_all.load_pages()
page = next(p for p in pages if p.slug == 'vision')
b = page.brief
nav = site['nav_pages']
r = build_all.rich
NL = '\n'

# ---- contenu commun (textes de content/vision.json, inchangés) ----
hero, about, benefits, results, figures, contact, more = (
    b['hero'], b['about'], b['benefits'], b['results'], b['figures'], b['contact'], b['more'])
SOON = '<span class="soon">Bientôt</span>'
email = build_all.DEV_EMAIL if build_all.has_marker(b.get('email', '')) else b['email']
MAIL = f'mailto:{email}?subject={quote(contact["subject"], safe="")}'
MAIL_ROW = (f'<p class="vz-mail-row"><a class="vz-mail" href="{html.escape(MAIL, quote=True)}">{email} '
            f'<span aria-hidden="true">&#8599;</span></a>{build_all.BADGE}</p>')
SHARE = build_all.share_html(page)
FIG = {f['value']: f for f in figures}


def poles(cls: str, item_cls: str = '') -> str:
    items = []
    for i, item in enumerate(benefits['items']):
        items.append(f'<li class="{item_cls} p{i + 1}"><span class="vz-icon" aria-hidden="true">'
                     f'{build_site.icon(item["icon"])}</span>{SOON}<p>{r(build_all.no_orphan(item["text"]))}</p></li>')
    return f'<ul class="{cls}">' + ''.join(items) + '</ul>'


def fig(value: int, cls: str = '') -> str:
    f = FIG[value]
    return (f'<div class="vz-fig {cls}"><dt>{value}</dt><dd>{r(f["label"])}</dd></div>')


def faq_block(cls: str = '') -> str:
    qs = ''.join(f'<details class="more-q"><summary>{r(q["q"])}</summary><p>{r(q["a"])}</p></details>' for q in more['faq'])
    link = (f'<p class="vz-more-p"><a class="vz-more-link" href="{html.escape(page.href(more["link"]["href"]))}">'
            f'{r(more["link"]["label"])} <span aria-hidden="true">&rarr;</span></a></p>')
    paras = ''.join(f'<p class="vz-more-p">{r(t)}</p>' for t in more['paragraphs'])
    return (f'<section class="vz-more {cls} rise" aria-labelledby="vz-more-title">'
            f'<div class="vz-more-text"><h2 id="vz-more-title">{r(more["title"])}</h2>{paras}{link}</div>'
            f'<div class="vz-more-faq"><h3 class="more-faq-title">{r(more["faq_title"])}</h3>{qs}</div></section>')


def contact_block(cls: str = '', title_html: str = '') -> str:
    title = title_html or f'{r(contact["title"][0])}<br>{r(contact["title"][1])}'
    return (f'<section class="vz-contact {cls} rise" id="contact" aria-labelledby="vz-contact-title">'
            f'<h2 id="vz-contact-title">{title}</h2><p class="vz-contact-lead">{r(contact["lead"])}</p>'
            f'{MAIL_ROW}{SHARE}</section>')


H1 = f'{r(hero["title"][0])}<br>{r(hero["title"][1])}'
H1_GRAD = 'Un <span class="grad">héritage</span><br>pour <span class="grad">demain</span>'
ABOUT_H2 = f'{r(about["title"][0])}<br><span class="grad">{r(about["title"][1])}</span>'
POLES_H2 = f'{r(benefits["title"][0])}<br>{r(benefits["title"][1])}'
YOUTH_H2 = f'{r(results["title"][0])}<br>{r(results["title"][1])}'
FORMATS = ['Hackathons', 'Concours de mathématiques', 'Concours de sciences']   # du texte de results.lead
assert all(f.lower() in results['lead'].lower().replace('concours de mathématiques pour les lycéens', 'concours de mathématiques')
           for f in FORMATS)
ABOUT_SENT = re.split(r'(?<=\.)\s+', about['text'], maxsplit=1)               # « aujourd'hui » / suite

# ---- direction A : Manifeste ----
A = f'''<main class="vz vz-a">
  <section class="a-hero">
    <div class="a-sun" aria-hidden="true"></div>
    <svg class="a-arcs" viewBox="0 0 800 800" aria-hidden="true"><circle cx="400" cy="400" r="398"/><circle cx="400" cy="400" r="300"/><circle cx="400" cy="400" r="202"/></svg>
    <div class="a-hero-text vz-hero-in">
      <p class="ed-eyebrow">Vision</p>
      <h1 class="a-title">{H1_GRAD}</h1>
      <p class="a-lead">{r(hero["lead"])}</p>
    </div>
  </section>
  <section class="a-manif rise" aria-labelledby="a-manif-t">
    <h2 id="a-manif-t" class="a-h2">{ABOUT_H2}</h2>
    <p class="a-manif-text">{r(about["text"])}</p>
  </section>
  <section class="a-poles" aria-labelledby="a-poles-t">
    <h2 id="a-poles-t" class="a-h2 rise">{POLES_H2}</h2>
    {poles("a-bento", "glass rise")}
  </section>
  <section class="a-youth" aria-labelledby="a-youth-t">
    <h2 id="a-youth-t" class="a-h2 rise">{YOUTH_H2}</h2>
    <p class="a-youth-lead rise">{r(results["lead"])}</p>
    <ul class="a-formats">{"".join(f'<li class="rise">{f}</li>' for f in FORMATS)}</ul>
  </section>
  <section class="a-figs rise" aria-label="Chiffres">
    <dl class="a-figs-list">{fig(54, "a-54")}{fig(4)}{fig(3)}</dl>
  </section>
  {faq_block("a-more")}
  {contact_block("a-contact", f'{r(contact["title"][0])} <span class="grad">{r(contact["title"][1])}</span>')}
</main>'''

# ---- direction B : Aube (image du logo en verre, frise, 54 points) ----
DOTS = ''.join(f'<span style="--i:{i}"></span>' for i in range(54))
B = f'''<main class="vz vz-b">
  <section class="b-hero">
    <div class="b-hero-text vz-hero-in">
      <h1 class="b-title">{H1_GRAD}</h1>
      <p class="b-lead">{r(hero["lead"])}</p>
    </div>
    <figure class="b-visual">
      <div class="b-sunrise" aria-hidden="true"></div>
      <img src="legacy-verre.webp" width="1440" height="1040" alt="Le symbole de Legacy Corporation en verre" fetchpriority="high">
    </figure>
  </section>
  <section class="b-manif" aria-labelledby="b-manif-t">
    <h2 id="b-manif-t" class="b-h2 rise">{ABOUT_H2}</h2>
    <div class="b-split">
      <div class="b-today rise"><p class="b-tag">Aujourd'hui</p><p>{r(ABOUT_SENT[0])}</p></div>
      <div class="b-arrow" aria-hidden="true"></div>
      <div class="b-tomorrow rise"><p class="b-tag">Demain</p><p>{r(ABOUT_SENT[1])}</p></div>
    </div>
  </section>
  <section class="b-poles" aria-labelledby="b-poles-t">
    <h2 id="b-poles-t" class="b-h2 rise">{POLES_H2}</h2>
    <div class="b-frise">
      <div class="b-line" aria-hidden="true"></div>
      {poles("b-nodes", "rise")}
    </div>
  </section>
  <section class="b-54" aria-labelledby="b-54-t">
    <div class="b-dots" aria-hidden="true">{DOTS}</div>
    <div class="b-54-text rise"><p id="b-54-t" class="b-54-n">54</p><p class="b-54-l">{r(FIG[54]["label"])}</p></div>
  </section>
  <section class="b-youth" aria-labelledby="b-youth-t">
    <h2 id="b-youth-t" class="b-h2 rise">{YOUTH_H2}</h2>
    <p class="b-youth-lead rise">{r(results["lead"])}</p>
    <ul class="b-tiles">{"".join(f'<li class="rise t{i + 1}">{f}</li>' for i, f in enumerate(FORMATS))}</ul>
    <dl class="b-small-figs rise">{fig(4)}{fig(3)}</dl>
  </section>
  {faq_block("b-more")}
  {contact_block("b-contact glass")}
</main>'''

# ---- direction C : Horizon (affiche, lecture mot à mot, cartes à faire glisser, bandeau) ----
WORDS = ' '.join(f'<span class="w">{w}</span>' for w in r(about['text']).split(' '))
MARQ = ''.join(f'<span>{f}</span><span class="c-sep" aria-hidden="true"></span>' for f in FORMATS)
C = f'''<main class="vz vz-c">
  <section class="c-hero">
    <p class="c-ghost" aria-hidden="true">54</p>
    <div class="c-hero-text vz-hero-in">
      <h1 class="c-title">{H1}</h1>
      <p class="c-lead">{r(hero["lead"])}</p>
    </div>
    <div class="c-horizon" aria-hidden="true"></div>
  </section>
  <section class="c-manif" aria-labelledby="c-manif-t">
    <h2 id="c-manif-t" class="c-h2">{ABOUT_H2}</h2>
    <p class="c-read">{WORDS}</p>
  </section>
  <section class="c-poles" aria-labelledby="c-poles-t">
    <div class="c-poles-head rise"><h2 id="c-poles-t" class="c-h2">{POLES_H2}</h2>
      <p class="c-route"><span>Aujourd'hui</span><span class="c-route-line" aria-hidden="true"></span><span class="grad">Demain</span></p></div>
    {poles("c-cards", "glass")}
  </section>
  <section class="c-youth" aria-labelledby="c-youth-t">
    <h2 id="c-youth-t" class="c-h2 rise">{YOUTH_H2}</h2>
    <p class="c-youth-lead rise">{r(results["lead"])}</p>
    <div class="c-marquee" aria-hidden="true"><div class="c-track">{MARQ}{MARQ}</div></div>
    <ul class="c-formats-sr">{"".join(f"<li>{f}</li>" for f in FORMATS)}</ul>
  </section>
  <section class="c-figs rise" aria-label="Chiffres">
    <dl class="c-figs-list">{fig(4)}{fig(3)}{fig(54, "c-54")}</dl>
  </section>
  {faq_block("c-more")}
  {contact_block("c-contact")}
</main>'''


def shell(main: str, css: str) -> str:
    t = (DIST / 'faq' / 'index.html').read_text(encoding='utf-8')
    t = re.sub(r'<title>.*?</title>', f'<title>{html.escape(b["title"])}</title>', t)
    t = re.sub(r'(<meta name="description" content=")[^"]*', lambda m: m.group(1) + html.escape(b['meta_description']), t)
    t = re.sub(r'<main class="ed-main ed-doc">.*?</main>', lambda m: main, t, flags=re.S)
    t = re.sub(r'\s*<script type="application/ld\+json">.*?</script>', '', t, flags=re.S)
    t = t.replace('href="../faq/" aria-current="page"', 'href="../faq/"')
    t = t.replace('href="../vision/"', 'href="../vision/" aria-current="page"')
    links = (f'<link rel="stylesheet" href="./commun.css">\n<link rel="stylesheet" href="./{css}">\n')
    t = t.replace('<link rel="stylesheet" href="./theme.css', links + '<link rel="stylesheet" href="./theme.css', 1)
    menu = ('    <details class="ed-menu"><summary class="menu-btn">Menu<span class="menu-btn-lines" aria-hidden="true">'
            '<span></span><span></span></span></summary>\n'
            '      <nav class="ed-menu-panel mobile-menu-panel" aria-label="Menu">\n'
            '    <ul class="mobile-menu-list">\n' + build_all.mobile_nav(page, nav) + '\n    </ul>\n      </nav>\n    </details>\n')
    t = t.replace('<a href="#contact" class="contact-btn">', '<a href="#contact" class="contact-btn">', 1)
    t = re.sub(r'(<div class="header-actions">\s*<a href="#contact" class="contact-btn">.*?</a>\n)',
               lambda m: m.group(1) + menu, t, count=1, flags=re.S)
    return t


THEME = (':root { --bar-a: rgba(208, 135, 82, 0.3); --bar-b: rgba(223, 181, 98, 0.22); '
         '--bar-glow: rgba(208, 135, 82, 0.1); --trail: #ff7a1a; }\n'
         ':root { --ed-a: #ff7a1a; --ed-b: #7a2bff; --ed-c: #2f7dff; }\n')

for key, main in (('a', A), ('b', B), ('c', C)):
    out = DIST / f'test-vision-{key}'
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    (out / 'index.html').write_text(shell(main, f'{key}.css'), encoding='utf-8')
    (out / 'theme.css').write_text(THEME, encoding='utf-8')
    shutil.copyfile(HERE / 'commun.css', out / 'commun.css')
    shutil.copyfile(HERE / f'{key}.css', out / f'{key}.css')
    if key == 'b':
        shutil.copyfile(ROOT / 'brand' / 'legacy-verre.webp', out / 'legacy-verre.webp')
    print(f'http://127.0.0.1:5180/test-vision-{key}/')
