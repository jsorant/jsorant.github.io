"""Génère le site https://jsorant.github.io/ dans un dossier.

    python3 build.py [_site]

Le script ne dépend que de la bibliothèque standard. Il lit :

    site.json                        le nom du site, l'accueil, les liens
    comics/<thème>/<slug>/meta.json  une BD : titre, thème, série, dates, éditions
    pages/<nom>.json                 une section faite de listes de liens (ateliers, livres…)
    static/                          la feuille de style, la police, les images du site

et écrit le site complet dans le dossier de sortie : les pages HTML, puis une copie de
`comics/` et de `static/`. Le dossier de sortie est effacé avant chaque génération.
"""
import glob
import html
import json
import os
import re
import shutil
import sys
from urllib.parse import quote

HERE = os.path.dirname(os.path.abspath(__file__))
THEMES = [
    {"name": "Découvrir", "dir": "discover", "color": "#C97A12", "question": "C'est quoi le craft ?"},
    {"name": "Tester", "dir": "test", "color": "#4C9A2A", "question": "Comment je sais que ça marche ?"},
    {"name": "Concevoir", "dir": "design", "color": "#2F6DB5", "question": "Comment j'écris du code qui dure ?"},
    {"name": "Livrer", "dir": "deliver", "color": "#6B4BA6", "question": "Comment je mets en prod et je dors tranquille ?"},
    {"name": "Progresser", "dir": "improve", "color": "#C2476B", "question": "Comment je m'améliore, seul et en équipe ?"},
]
THEME_BY_NAME = {t["name"]: t for t in THEMES}
SERIES = {
    "Concepts craft": "Des BD de vulgarisation, sans code, pour découvrir un concept du craft.",
    "Craft en pratique": "Des BD qui creusent une pratique, avec du code avant / après et ses compromis.",
}
MONTHS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
MONTHS_EN = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
LABELS = {
    "fr": {"download": "Télécharger le PDF", "all": "Toutes les BD", "published": "Publiée en", "revised": "révisée en", "page": "Planche", "pages": "planches"},
    "en": {"download": "Download the PDF", "all": "All comics", "published": "Published in", "revised": "revised in", "page": "Page", "pages": "pages"},
}
OTHER_LANGUAGE = {"fr": "Lire en français", "en": "Read in English"}


def esc(text):
    return html.escape(text, quote=True)


def month_year(text):
    """« novembre 2026 » → (2026, 11). Refuse tout autre format."""
    match = re.fullmatch(r"(\S+) (\d{4})", text.strip().lower())
    if not match or match.group(1) not in MONTHS:
        sys.exit(f"Date {text!r} illisible. Attendu : un mois en français et une année, comme « novembre 2026 ».")
    return int(match.group(2)), MONTHS.index(match.group(1)) + 1


def show_date(text, lang="fr"):
    year, month = month_year(text)
    return f"{(MONTHS_EN if lang == 'en' else MONTHS)[month - 1]} {year}"


def reading_order(comic):
    return month_year(comic["published"]), comic.get("rank", 0), comic["slug"]


def comic_url(comic, lang="fr"):
    url = f"/comics/{THEME_BY_NAME[comic['theme']]['dir']}/{comic['slug']}/"
    return url if lang == "fr" else f"{url}{lang}/"


class Site:
    def __init__(self, out):
        self.out = out
        self.config = json.load(open(f"{HERE}/site.json", encoding="utf-8"))
        self.base = self.config["base_url"].rstrip("/")
        self.comics = [json.load(open(path, encoding="utf-8")) for path in sorted(glob.glob(f"{HERE}/comics/*/*/meta.json"))]
        self.pages = {os.path.splitext(os.path.basename(path))[0]: json.load(open(path, encoding="utf-8")) for path in sorted(glob.glob(f"{HERE}/pages/*.json"))}
        self.sections = [{"url": "/comics/", "title": self.config["comics"]["title"], "intro": self.config["comics"]["intro"]}]
        self.sections += [{"url": f"/{name}/", "title": page["title"], "intro": page["intro"]} for name, page in self.pages.items()]
        self.urls = []

    def write(self, url, lang, title, description, body, image="/og.jpg", theme=None):
        """Écrit une page du site à l'adresse `url` (« /comics/ » → comics/index.html)."""
        nav = "".join(f'<a href="{s["url"]}"{" aria-current=\"page\"" if url.startswith(s["url"]) else ""}>{esc(s["title"])}</a>' for s in self.sections)
        links = " · ".join(f'<a href="{esc(link["url"])}">{esc(link["label"])}</a>' for link in self.config["links"])
        full_title = title if url == "/" else f"{title} · {self.config['name']}"
        page = f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{self.base}{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{esc(self.config['name'])}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{self.base}{url}">
<meta property="og:image" content="{self.base}{image}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.png">
<link rel="stylesheet" href="/style.css">
</head>
<body{f' style="--theme: {theme}"' if theme else ''}>
<nav><a class="name" href="/">{esc(self.config['name'])}</a>{nav}</nav>
{body}
<footer><p>{esc(self.config['tagline'])} · {links}</p></footer>
</body>
</html>
"""
        path = f"{self.out}{url}index.html" if url.endswith("/") else f"{self.out}{url}"
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as out:
            out.write(page)
        if url.endswith("/"):
            self.urls.append(url)

    def comic_card(self, comic):
        edition = comic["editions"]["fr"]
        url = comic_url(comic)
        langs = "".join(f' · <a href="{comic_url(comic, lang)}" hreflang="{lang}">{lang.upper()}</a>' for lang in comic["editions"] if lang != "fr")
        return f"""<li style="--theme: {THEME_BY_NAME[comic['theme']]['color']}">
<a class="cover" href="{url}"><img src="{url}fr/01.webp" width="{edition['width']}" height="{edition['height']}" alt="" loading="lazy"></a>
<h3><a href="{url}">{esc(edition['title'])}</a></h3>
<p>{esc(comic['series'])} · {show_date(comic['published']).capitalize()}{langs}</p>
</li>"""

    def home(self):
        home = self.config["home"]
        sections = "".join(f'<li><a href="{s["url"]}"><strong>{esc(s["title"])}</strong><span>{esc(s["intro"])}</span></a></li>' for s in self.sections)
        latest = sorted(self.comics, key=reading_order, reverse=True)[:4]
        body = f"""<header class="hero">
<img src="/avatar.webp" width="320" height="320" alt="">
<div>
<h1>{esc(home['title'])}</h1>
{''.join(f'<p>{esc(paragraph)}</p>' for paragraph in home['intro'])}
</div>
</header>
<main>
<ul class="sections">{sections}</ul>
<section>
<h2>Dernières BD</h2>
<ul class="comics">
{chr(10).join(self.comic_card(comic) for comic in latest)}
</ul>
<p class="more"><a href="/comics/">Toutes les BD →</a></p>
</section>
</main>"""
        self.write("/", "fr", self.config["name"], home["intro"][0], body)

    def comics_index(self):
        section = self.config["comics"]
        blocks = []
        for theme in THEMES:
            mine = sorted((c for c in self.comics if c["theme"] == theme["name"]), key=reading_order)
            if mine:
                blocks.append(f"""<section style="--theme: {theme['color']}">
<h2 class="theme">{esc(theme['name'])} <span>{esc(theme['question'])}</span></h2>
<ul class="comics">
{chr(10).join(self.comic_card(comic) for comic in mine)}
</ul>
</section>""")
        series = "".join(f"<li><strong>{esc(name)}</strong> : {esc(text[0].lower() + text[1:])}</li>" for name, text in SERIES.items() if any(c["series"] == name for c in self.comics))
        body = f"""<header>
<h1>{esc(section['title'])}</h1>
<p>{esc(section['intro'])}</p>
<ul class="series">{series}</ul>
</header>
<main>
{chr(10).join(blocks)}
</main>"""
        self.write("/comics/", "fr", section["title"], section["intro"], body)

    def comic(self, comic, lang):
        theme, edition, labels = THEME_BY_NAME[comic["theme"]], comic["editions"][lang], LABELS[lang]
        files = f"{comic_url(comic)}{lang}/"
        dates = f"{labels['published']} {show_date(comic['published'], lang)}"
        if comic.get("revised"):
            dates += f", {labels['revised']} {show_date(comic['revised'], lang)}"
        others = "".join(f'<a class="button quiet" href="{comic_url(comic, other)}" hreflang="{other}">{OTHER_LANGUAGE[other]}</a>' for other in comic["editions"] if other != lang)
        download = f'<a class="button" href="{files}{quote(edition["pdf"])}" download>{labels["download"]}</a>'
        planches = "\n".join(
            f'<img src="{files}{n:02d}.webp" width="{edition["width"]}" height="{edition["height"]}" alt="{labels["page"]} {n}"{"" if n == 1 else " loading=\"lazy\""}>'
            for n in range(1, edition["pages"] + 1)
        )
        body = f"""<header class="reader">
<a class="back" href="/comics/">← {labels['all']}</a>
<h1>{esc(edition['title'])}</h1>
<p class="facts"><span>{esc(theme['name'])}</span> · {esc(comic['series'])} · {dates}</p>
<p class="actions">{download}{others}</p>
</header>
<main class="planches">
{planches}
</main>
<p class="actions end">{download}<a class="button quiet" href="/comics/">{labels['all']}</a></p>"""
        description = f"{comic['series']} · {theme['name']} · {edition['pages']} {labels['pages']}"
        self.write(comic_url(comic, lang), lang, edition["title"], description, body, image=f"{files}og.jpg", theme=theme["color"])

    def list_page(self, name, page):
        """Une section de listes : `groups` → `items` (`label`, et au choix `url`, `note`)."""
        groups = []
        for group in page["groups"]:
            items = []
            for item in group["items"]:
                label = f'<a href="{esc(item["url"])}">{esc(item["label"])}</a>' if item.get("url") else esc(item["label"])
                items.append(f"<li>{label}{f'<span>{esc(item["note"])}</span>' if item.get('note') else ''}</li>")
            heading = f"<h2>{esc(group['title'])}</h2>" if group.get("title") else ""
            groups.append(f'<section>{heading}<ul class="links">{"".join(items)}</ul></section>')
        body = f"""<header>
<h1>{esc(page['title'])}</h1>
<p>{esc(page['intro'])}</p>
</header>
<main>
{chr(10).join(groups)}
</main>"""
        self.write(f"/{name}/", "fr", page["title"], page["intro"], body)

    def build(self):
        shutil.rmtree(self.out, ignore_errors=True)
        shutil.copytree(f"{HERE}/static", self.out)
        shutil.copytree(f"{HERE}/comics", f"{self.out}/comics")
        self.home()
        self.comics_index()
        for comic in self.comics:
            if comic["theme"] not in THEME_BY_NAME or comic["series"] not in SERIES or "fr" not in comic["editions"]:
                sys.exit(f"{comic['slug']} : thème ou série inconnus, ou pas d'édition française.")
            for lang in comic["editions"]:
                self.comic(comic, lang)
        for name, page in self.pages.items():
            self.list_page(name, page)
        self.write("/404.html", "fr", "Page introuvable", "Page introuvable.", '<header><h1>Page introuvable</h1><p><a href="/">← Retour à l\'accueil</a></p></header>')
        with open(f"{self.out}/sitemap.xml", "w", encoding="utf-8") as out:
            out.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
            out.writelines(f"<url><loc>{self.base}{url}</loc></url>\n" for url in self.urls)
            out.write("</urlset>\n")
        with open(f"{self.out}/robots.txt", "w", encoding="utf-8") as out:
            out.write(f"User-agent: *\nAllow: /\nSitemap: {self.base}/sitemap.xml\n")
        open(f"{self.out}/.nojekyll", "w").close()
        print(f"{len(self.comics)} BD, {len(self.urls)} pages dans {self.out}")


if __name__ == "__main__":
    Site(os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else f"{HERE}/_site")).build()
