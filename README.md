# jsorant.github.io

Le site de Jérémy Sorant : **https://jsorant.github.io/**

Un site statique, sans framework. `build.py` écrit les pages HTML à partir des fichiers de ce repo, et une GitHub Action le lance puis déploie le résultat à chaque push sur `main`.

## Contenu

- `site.json` : le nom du site, le texte d'accueil, la présentation de la section BD et les liens du pied de page.
- `comics/<thème>/<slug>/` : une BD. `meta.json` la décrit (titre, thème, série, dates, éditions), et chaque langue a son dossier (`fr/`, `en/`) avec les planches (`01.webp`…), le PDF et l'aperçu des liens partagés (`og.jpg`).
- `pages/<nom>.json` : une section faite de listes de liens (voir ci-dessous).
- `static/` : la feuille de style, la police et les images du site, copiées telles quelles à la racine.
- `build.py` : le générateur. Il ne dépend que de Python 3.

## Voir le site en local

```bash
python3 build.py _site
```

```bash
python3 -m http.server 4173 --directory _site
```

Puis ouvrir http://localhost:4173/. `_site/` n'est pas versionné.

## Modifier un texte

Les textes de l'accueil et de la section BD sont dans `site.json`. Le déploiement suit le push.

## Ajouter une section

Une section de listes (ateliers, talks, livres, vidéos…) est un fichier `pages/<nom>.json`. Elle est servie sur `/<nom>/` et s'ajoute seule à la navigation et à l'accueil, dans l'ordre alphabétique des fichiers.

```json
{
  "title": "Ateliers",
  "intro": "Les ateliers que j'anime.",
  "groups": [
    {
      "title": "Refactoring",
      "items": [
        {"label": "Reprendre la main sur mon backend Node", "url": "https://github.com/jsorant/kata-refacto-backend-node", "note": "Testing et refactoring"}
      ]
    }
  ]
}
```

Le `title` d'un groupe, ainsi que l'`url` et la `note` d'un élément, sont facultatifs. Une section d'une autre forme demande une nouvelle méthode dans `build.py`.

## Ajouter une BD

Le dossier d'une BD (planches, PDF, aperçu, `meta.json`) n'est pas écrit à la main : il est produit par l'outil qui fabrique les BD, puis ajouté ici par une pull request. `build.py` l'ajoute seul à la section BD et à l'accueil.

Dans un thème, les BD se suivent par date de publication, puis par `rank` (0 par défaut), puis par slug. L'adresse d'une BD (`/comics/<thème>/<slug>/`) ne change jamais : les liens partagés en dépendent.
