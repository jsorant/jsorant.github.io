"""Génère le site https://jsorant.github.io/ dans un dossier.

    python3 build.py [_site]

Le script ne dépend que de la bibliothèque standard. Il lit :

    site.json                        le nom du site, l'accueil (où `[libellé](url)` fait un lien), les liens (et leur icône dans la navigation)
    comics/<thème>/<slug>/meta.json  une BD : titre, thème, série, dates, éditions
    pages/<nom>.json                 une section faite de listes de liens (ateliers, katas…),
                                     ou de ressources filtrables par thème et par type si elle a `resources`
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
import unicodedata
from urllib.parse import quote, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
THEMES = [
    {"name": "Découvrir", "dir": "discover", "color": "#C97A12", "question": "C'est quoi le craft ?"},
    {"name": "Tester", "dir": "test", "color": "#4C9A2A", "question": "Comment je teste, et qu'est-ce que ça m'apporte au quotidien ?"},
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
    "fr": {"download": "Télécharger le PDF", "all": "Toutes les BD", "published": "Publiée en", "revised": "révisée en", "page": "Planche", "next": "BD suivante : "},
    "en": {"download": "Download the PDF", "all": "All comics", "published": "Published in", "revised": "revised in", "page": "Page", "next": "Next comic: "},
}
# Les éditions mises en ligne. Les autres restent dans comics/ sans être publiées.
PUBLISHED = ["fr"]
OTHER_LANGUAGE = {"fr": "Lire en français", "en": "Read in English"}
OTHER_LANGUAGE_VERSION = {"fr": "En français", "en": "En anglais"}
ICONS = {
    "github": "M12 .297c-6.63 0-12 5.373-12 12 0 5.303 3.438 9.8 8.205 11.385.6.113.82-.258.82-.577 0-.285-.01-1.04-.015-2.04-3.338.724-4.042-1.61-4.042-1.61C4.422 18.07 3.633 17.7 3.633 17.7c-1.087-.744.084-.729.084-.729 1.205.084 1.838 1.236 1.838 1.236 1.07 1.835 2.809 1.305 3.495.998.108-.776.417-1.305.76-1.605-2.665-.3-5.466-1.332-5.466-5.93 0-1.31.465-2.38 1.235-3.22-.135-.303-.54-1.523.105-3.176 0 0 1.005-.322 3.3 1.23.96-.267 1.98-.399 3-.405 1.02.006 2.04.138 3 .405 2.28-1.552 3.285-1.23 3.285-1.23.645 1.653.24 2.873.12 3.176.765.84 1.23 1.91 1.23 3.22 0 4.61-2.805 5.625-5.475 5.92.42.36.81 1.096.81 2.22 0 1.606-.015 2.896-.015 3.286 0 .315.21.69.825.57C20.565 22.092 24 17.592 24 12.297c0-6.627-5.373-12-12-12",
    "linkedin": "M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433c-1.144 0-2.063-.926-2.063-2.065 0-1.138.92-2.063 2.063-2.063 1.14 0 2.064.925 2.064 2.063 0 1.139-.925 2.065-2.064 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z",
}


def esc(text):
    return html.escape(text, quote=True)


LINK = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)")


def rich(text):
    """Un texte où `[libellé](https://…)` devient un lien."""
    return LINK.sub(lambda m: f'<a href="{m[2]}">{m[1]}</a>', esc(text))


def highlight(title):
    """« Nom, accroche » → l'accroche passée au surligneur."""
    name, sep, tagline = title.rpartition(", ")
    return f'{esc(name)}{sep}<mark>{esc(tagline)}</mark>' if sep else esc(title)


def plain(text):
    """Le même texte sans ses liens, pour les descriptions."""
    return LINK.sub(lambda m: m[1], text)


def slug(text):
    """« API REST » → « api-rest », « Sécurité » → « securite » : une étiquette dans une adresse."""
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


def month_year(text):
    """« novembre 2026 » → (2026, 11). Refuse tout autre format."""
    match = re.fullmatch(r"(\S+) (\d{4})", text.strip().lower())
    if not match or match.group(1) not in MONTHS:
        sys.exit(f"Date {text!r} illisible. Attendu : un mois en français et une année, comme « novembre 2026 ».")
    return int(match.group(2)), MONTHS.index(match.group(1)) + 1


def show_date(text, lang="fr"):
    year, month = month_year(text)
    return f"{(MONTHS_EN if lang == 'en' else MONTHS)[month - 1]} {year}"


def webp_size(path):
    """La largeur et la hauteur d'une image WebP, lues dans son en-tête."""
    with open(path, "rb") as f:
        head = f.read(30)
    kind = head[12:16]
    if kind == b"VP8 ":
        return int.from_bytes(head[26:28], "little") & 0x3FFF, int.from_bytes(head[28:30], "little") & 0x3FFF
    if kind == b"VP8L":
        bits = int.from_bytes(head[21:25], "little")
        return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
    if kind == b"VP8X":
        return int.from_bytes(head[24:27], "little") + 1, int.from_bytes(head[27:30], "little") + 1
    sys.exit(f"{path} : image WebP illisible.")


def reading_order(comic):
    return month_year(comic["published"]), comic.get("rank", 0), comic["slug"]


def library_order(comic):
    """L'ordre de la page BD : par thème, puis par ordre de lecture."""
    return [t["name"] for t in THEMES].index(comic["theme"]), reading_order(comic)


def comic_url(comic, lang="fr"):
    url = f"/comics/{THEME_BY_NAME[comic['theme']]['dir']}/{comic['slug']}/"
    return url if lang == "fr" else f"{url}{lang}/"


class Site:
    def __init__(self, out):
        self.out = out
        self.config = json.load(open(f"{HERE}/site.json", encoding="utf-8"))
        self.base = self.config["base_url"].rstrip("/")
        self.comics = [json.load(open(path, encoding="utf-8")) for path in sorted(glob.glob(f"{HERE}/comics/*/*/meta.json"))]
        for comic in self.comics:
            comic["editions"] = {lang: edition for lang, edition in comic["editions"].items() if lang in PUBLISHED}
        self.pages = {os.path.splitext(os.path.basename(path))[0]: json.load(open(path, encoding="utf-8")) for path in sorted(glob.glob(f"{HERE}/pages/*.json"))}
        self.sections = [{"url": "/comics/", "title": self.config["comics"]["title"], "intro": self.config["comics"].get("summary", self.config["comics"]["intro"])}]
        self.sections += [{"url": f"/{name}/", "title": page["title"], "intro": page["intro"]} for name, page in self.pages.items()]
        self.urls = []

    def person(self):
        """L'auteur du site, pour les données structurées."""
        same_as = [link["url"] for link in self.config["links"] if link.get("icon")]
        return {"@type": "Person", "name": self.config["name"], "url": f"{self.base}/", "image": f"{self.base}/avatar.webp", "sameAs": same_as}

    def write(self, url, lang, title, description, body, image="/og.jpg", theme=None, data=None):
        """Écrit une page du site à l'adresse `url` (« /comics/ » → comics/index.html).

        `data` : les données structurées (schema.org) de la page, pour les moteurs de recherche."""
        structured = ""
        if data:
            structured = f'\n<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", **data}, ensure_ascii=False).replace("</", "<\\/")}</script>'
        nav = "".join(f'<a href="{s["url"]}"{" aria-current=\"page\"" if url.startswith(s["url"]) else ""}>{esc(s["title"])}</a>' for s in self.sections)
        icons = "".join(
            f'<a class="icon" href="{esc(link["url"])}" aria-label="{esc(link["label"])}" title="{esc(link["label"])}"><svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="{ICONS[link["icon"]]}"/></svg></a>'
            for link in self.config["links"] if link.get("icon")
        )
        links = "".join(f' · <a href="{esc(link["url"])}">{esc(link["label"])}</a>' for link in self.config["links"] if not link.get("icon"))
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
<link rel="stylesheet" href="/style.css">{structured}
</head>
<body{f' style="--theme: {theme}"' if theme else ''}>
<nav><span class="brand"><a class="name" href="/">{esc(self.config['name'])}</a>{icons}</span>{nav}</nav>
{body}
<footer><p>{esc(self.config['tagline'])}{links}</p></footer>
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
        # Une vignette légère si l'outil des BD en a produit une, sinon la planche 1.
        cover = "cover.webp" if os.path.exists(f"{HERE}{url}fr/cover.webp") else "01.webp"
        langs = "".join(f' · <a href="{comic_url(comic, lang)}" hreflang="{lang}">{lang.upper()}</a>' for lang in comic["editions"] if lang != "fr")
        return f"""<li style="--theme: {THEME_BY_NAME[comic['theme']]['color']}">
<a class="cover" href="{url}"><img src="{url}fr/{cover}" width="{edition['width']}" height="{edition['height']}" alt="" loading="lazy"></a>
<h3><a href="{url}">{esc(edition['title'])}</a></h3>
<p>{esc(comic['series'])} · {show_date(comic['published']).capitalize()}{langs}</p>
</li>"""

    def tiles(self):
        """Les tuiles des sections, sur l'accueil et la page 404."""
        return "".join(
            f'<li style="--accent: {THEMES[i % len(THEMES)]["color"]}"><a href="{s["url"]}"><strong>{esc(s["title"])}</strong><span>{esc(s["intro"])}</span></a></li>'
            for i, s in enumerate(self.sections)
        )

    def home(self):
        home = self.config["home"]
        sections = self.tiles()
        community = home["community"]
        community_links = "".join(f'<li><a href="{esc(link["url"])}">{esc(link["label"])}</a></li>' for link in community["links"])
        contact = ""
        if home.get("contact"):
            block = home["contact"]
            button = f'<p class="actions"><a class="button" href="{esc(block["button"]["url"])}">{esc(block["button"]["label"])}</a></p>' if block.get("button") else ""
            contact = f"""
<section class="contact">
<h2>{esc(block['title'])}</h2>
{''.join(f'<p>{rich(paragraph)}</p>' for paragraph in block['intro'])}
{button}
</section>"""
        body = f"""<header class="hero">
<img src="/avatar.webp" width="320" height="320" alt="">
<div>
<h1>{highlight(home['title'])}</h1>
<div class="bubble">{''.join(f'<p>{rich(paragraph)}</p>' for paragraph in home['intro'])}</div>
</div>
</header>
<main>
<ul class="sections">{sections}</ul>{contact}
<section class="community">
<h2>{esc(community['title'])}</h2>
{''.join(f'<p>{rich(paragraph)}</p>' for paragraph in community['intro'])}
<ul class="links">{community_links}</ul>
</section>
</main>"""
        self.write("/", "fr", self.config["name"], plain(home["intro"][0]), body, data=self.person())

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
        pdf = f'href="{files}{quote(edition["pdf"])}" download>{labels["download"]}</a>'
        download = f'<a class="button" {pdf}'
        same_lang = sorted((c for c in self.comics if lang in c["editions"]), key=library_order)
        following = same_lang[same_lang.index(comic) + 1:]
        if following:
            nxt = following[0]
            end = f'<a class="button" href="{comic_url(nxt, lang)}">{labels["next"]}{esc(nxt["editions"][lang]["title"])} →</a><a class="button quiet" {pdf}'
        else:
            end = download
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
<p class="actions end">{end}<a class="button quiet" href="/comics/">{labels['all']}</a></p>"""
        description = f"{comic['series']} · {theme['name']}"
        year, month = month_year(comic["published"])
        data = {
            "@type": "ComicStory",
            "name": edition["title"],
            "url": f"{self.base}{comic_url(comic, lang)}",
            "inLanguage": lang,
            "datePublished": f"{year}-{month:02d}",
            "image": f"{self.base}{files}og.jpg",
            "author": self.person(),
        }
        self.write(comic_url(comic, lang), lang, edition["title"], description, body, image=f"{files}og.jpg", theme=theme["color"], data=data)

    def list_page(self, name, page):
        """Une section de listes : `groups` → `items` (`label`, et au choix `url`, `note`, où `[libellé](https://…)` fait un lien).

        Le titre d'un groupe porte une ancre (« Ateliers » → `#ateliers`), pour y lier directement.
        Son `layout` choisit la forme : `list` (par défaut), `cards` (des cartes avec le domaine du lien)
        `repos` (une ligne par dépôt GitHub, avec sa commande `git clone` à copier) ou `talks` (une fiche par talk
        ou atelier, avec un bouton vers son `url` et un vers sa `video`, et en vignette sa `cover`, une image carrée
        de `static/covers/`). Dans `cards`, `repos` et `talks`,
        un élément peut avoir une `icon`, une image de `static/icons/` ; sans elle, son initiale la remplace,
        dans la `color` de l'élément s'il en a une (une couleur CSS, `#00d1b2`)."""
        groups = []
        copy = False
        for group in page["groups"]:
            layout = group.get("layout", "list")
            if layout not in ("list", "cards", "repos", "talks"):
                sys.exit(f"{name}.json, groupe « {group.get('title', '')} » : `layout` inconnu ({layout}). Attendu : list, cards, repos ou talks.")
            items = []
            for item in group["items"]:
                if item.get("icon") and not os.path.exists(f"{HERE}/static/icons/{item['icon']}"):
                    sys.exit(f"{name}.json, « {item['label']} » : icône static/icons/{item['icon']} introuvable.")
                if layout in ("cards", "repos") and not item.get("url"):
                    sys.exit(f"{name}.json, « {item['label']} » : une `url` est obligatoire dans un groupe `{layout}`.")
                if layout == "list":
                    label = f'<a href="{esc(item["url"])}">{esc(item["label"])}</a>' if item.get("url") else esc(item["label"])
                    items.append(f"<li>{label}{f'<span>{rich(item["note"])}</span>' if item.get('note') else ''}</li>")
                    continue
                # Une icône de static/icons/, ou à défaut l'initiale du libellé.
                icon = f'<img src="/icons/{esc(item["icon"])}" width="40" height="40" alt="">' if item.get("icon") else f'<span class="initial" aria-hidden="true"{f' style="color: {esc(item["color"])}"' if item.get("color") else ""}>{esc(item["label"][0])}</span>'
                if layout == "talks":
                    if item.get("cover"):
                        if not os.path.exists(f"{HERE}/static/covers/{item['cover']}"):
                            sys.exit(f"{name}.json, « {item['label']} » : vignette static/covers/{item['cover']} introuvable.")
                        # La vignette mène à la vidéo, sinon au dépôt ; les boutons restent le chemin au clavier.
                        icon = f'<img class="cover" src="/covers/{esc(item["cover"])}" width="120" height="120" alt="" loading="lazy">'
                        target = item.get("video") or item.get("url")
                        if target:
                            icon = f'<a class="cover" href="{esc(target)}" tabindex="-1" aria-hidden="true">{icon}</a>'
                    buttons = []
                    if item.get("url"):
                        github = item["url"].startswith("https://github.com/")
                        logo = f'<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><path d="{ICONS["github"]}"/></svg>' if github else ""
                        buttons.append(f'<a class="button quiet" href="{esc(item["url"])}">{logo}{"Voir sur GitHub" if github else "Voir le site"}</a>')
                    if item.get("video"):
                        buttons.append(f'<a class="button" href="{esc(item["video"])}"><svg viewBox="0 0 24 24" width="14" height="14" aria-hidden="true"><path d="M6 3.5v17l14-8.5z"/></svg>Voir la vidéo</a>')
                    note = f"<p>{rich(item['note'])}</p>" if item.get("note") else ""
                    actions = f'<p class="actions">{"".join(buttons)}</p>' if buttons else ""
                    items.append(f'<li>{icon}<div><h3>{esc(item["label"])}</h3>{note}{actions}</div></li>')
                elif layout == "cards":
                    host = urlparse(item["url"]).netloc.removeprefix("www.")
                    facts = f"{esc(host)}{f' · {rich(item["note"])}' if item.get('note') else ''}"
                    items.append(f'<li>{icon}<div><h3><a href="{esc(item["url"])}">{esc(item["label"])}</a></h3><p>{facts}</p></div></li>')
                else:
                    if not item["url"].startswith("https://github.com/"):
                        sys.exit(f"{name}.json, « {item['label']} » : un groupe `repos` attend une adresse https://github.com/….")
                    copy = True
                    clone = f"git clone {item['url'].rstrip('/')}.git"
                    note = f"<p>{rich(item['note'])}</p>" if item.get("note") else ""
                    github = f'<a class="github" href="{esc(item["url"])}"><svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><path d="{ICONS["github"]}"/></svg>Voir sur GitHub</a>'
                    items.append(f'<li>{icon}<div class="repo"><h3>{esc(item["label"])}</h3>{note}{github}<div class="clone"><code>{esc(clone)}</code><button type="button" class="copy" data-copy="{esc(clone)}" hidden>Copier</button></div></div></li>')
            heading = f'<h2 id="{slug(group["title"])}">{esc(group["title"])}</h2>' if group.get("title") else ""
            kind = {"list": "links", "cards": "link-cards", "repos": "repos", "talks": "talks"}[layout]
            groups.append(f'<section>{heading}<ul class="{kind}">{"".join(items)}</ul></section>')
        body = f"""<header>
<h1>{esc(page['title'])}</h1>
<p>{esc(page['intro'])}</p>
</header>
<main>
{chr(10).join(groups)}
</main>{'''
<script src="/copy.js" defer></script>''' if copy else ""}"""
        self.write(f"/{name}/", "fr", page["title"], page["intro"], body)

    def resources_page(self, name, page):
        """Une section de ressources filtrables : `types`, `themes`, puis `resources`
        (`label`, `type`, `themes`, et au choix `url`, `author`, `lang`, `cover`, une image de `static/covers/`,
        `minutes`, la durée d'un talk, `favorite`, un coup de cœur affiché en tête,
        et `alternate`, la même ressource dans une autre langue : `lang`, `label`, `url`).

        Chaque ressource porte ses étiquettes ; `static/filters.js` ajoute les filtres. Sans JavaScript, tout reste affiché."""
        for resource in page["resources"]:
            unknown = [resource["type"]] if resource["type"] not in page["types"] else []
            unknown += [t for t in resource["themes"] if t not in page["themes"]]
            if unknown:
                sys.exit(f"{name}.json, « {resource['label']} » : type ou thème inconnu ({', '.join(unknown)}). Les déclarer dans `types` ou `themes`.")
            if resource.get("cover") and not os.path.exists(f"{HERE}/static/covers/{resource['cover']}"):
                sys.exit(f"{name}.json, « {resource['label']} » : couverture static/covers/{resource['cover']} introuvable.")

        def chips(kind, names):
            used = [n for n in names if any(n == r["type"] or n in r["themes"] for r in page["resources"])]
            buttons = "".join(f'<button type="button" data-value="{slug(n)}">{esc(n)}</button>' for n in used)
            title = "Thème" if kind == "theme" else "Type"
            return f'<div class="filter" role="group" aria-labelledby="filter-{kind}"><span class="filter-label" id="filter-{kind}">{title}</span><div class="chips" data-filter="{kind}"><button type="button" data-value="" aria-pressed="true">Tout</button>{buttons}</div></div>'

        cards = []
        # Les coups de cœur d'abord, puis l'ordre du fichier.
        for resource in sorted(page["resources"], key=lambda r: not r.get("favorite")):
            label = f'<a href="{esc(resource["url"])}">{esc(resource["label"])}</a>' if resource.get("url") else esc(resource["label"])
            lang = resource.get("lang", "fr")
            cover = ""
            if resource.get("cover"):
                width, height = webp_size(f"{HERE}/static/covers/{resource['cover']}")
                shape = ' class="wide"' if width > height else ""
                cover = f'<img src="/covers/{esc(resource["cover"])}" width="{width}" height="{height}"{shape} alt="" loading="lazy">'
            facts = [esc(resource["author"])] if resource.get("author") else []
            if resource.get("minutes"):
                hours, minutes = divmod(resource["minutes"], 60)
                facts.append(f"{hours} h {minutes:02d}" if hours and minutes else f"{hours} h" if hours else f"{minutes} min")
            author = f'<p>{" · ".join(facts)}</p>' if facts else ""
            if resource.get("alternate"):
                other = resource["alternate"]
                author += f'<p class="alternate">{OTHER_LANGUAGE_VERSION[other["lang"]]} : <a href="{esc(other["url"])}" lang="{other["lang"]}">{esc(other["label"])}</a></p>'
            tags = "".join(f"<li>{esc(t)}</li>" for t in resource["themes"])
            favorite = '<li class="favorite">★ Coup de cœur</li>' if resource.get("favorite") else ""
            cards.append(f"""<li data-type="{slug(resource['type'])}" data-themes="{' '.join(slug(t) for t in resource['themes'])}"{' class="favorite"' if resource.get('favorite') else ''}>{cover}<div>
<h3{f' lang="{lang}"' if lang != "fr" else ''}>{label}</h3>{author}
<ul class="tags">{favorite}<li class="type">{esc(resource['type'])}</li>{tags}{'<li class="lang">EN</li>' if lang == 'en' else ''}</ul>
</div></li>""")
        body = f"""<header>
<h1>{esc(page['title'])}</h1>
<p>{esc(page['intro'])}</p>
</header>
<main>
<form class="filters" hidden>
{chips("theme", page["themes"])}
{chips("type", page["types"])}
<p class="count" aria-live="polite"></p>
</form>
<ul class="resources">
{chr(10).join(cards)}
</ul>
<p class="empty" hidden>Aucune ressource ne correspond à ce filtre. <button type="button" class="button quiet">Tout afficher</button></p>
</main>
<script src="/filters.js" defer></script>"""
        self.write(f"/{name}/", "fr", page["title"], page["intro"], body)

    def build(self):
        shutil.rmtree(self.out, ignore_errors=True)
        shutil.copytree(f"{HERE}/static", self.out)
        shutil.copytree(f"{HERE}/comics", f"{self.out}/comics", ignore=lambda folder, names: [n for n in names if n in OTHER_LANGUAGE and n not in PUBLISHED])
        self.home()
        self.comics_index()
        for comic in self.comics:
            if comic["theme"] not in THEME_BY_NAME or comic["series"] not in SERIES or "fr" not in comic["editions"]:
                sys.exit(f"{comic['slug']} : thème ou série inconnus, ou pas d'édition française.")
            for lang in comic["editions"]:
                self.comic(comic, lang)
        for name, page in self.pages.items():
            if "resources" in page:
                self.resources_page(name, page)
            else:
                self.list_page(name, page)
        not_found = f"""<header>
<h1>Page introuvable</h1>
<p>Cette page n'existe pas ou plus. Voici les sections du site, et <a href="/">l'accueil</a>.</p>
</header>
<main>
<ul class="sections">{self.tiles()}</ul>
</main>"""
        self.write("/404.html", "fr", "Page introuvable", "Page introuvable.", not_found)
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
