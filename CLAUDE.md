# CLAUDE.md — jsorant.github.io

Le site personnel de Jérémy Sorant, servi sur <https://jsorant.github.io/> par GitHub Pages. Un site statique, sans framework : `build.py` écrit les pages HTML à partir des fichiers de ce repo.

Le site est public et en français. Tout ce qui est poussé sur `main` est mis en ligne dans la minute.

## Git

- **Tous les commits se font en tant que `jsorant@gmail.com`**, jamais avec le compte d'un client. Vérifier `git config user.email` avant le premier commit d'un clone, et `git config commit.gpgsign false`.
- Le credential helper HTTPS authentifie par défaut un autre compte, qui n'a pas le droit de pousser ici. Pour tout `git push` ou appel `gh`, basculer sur `jsorant` puis revenir :
  ```bash
  gh auth switch --user jsorant
  git push
  gh auth switch --user jeremysorant-agicap
  ```
- **Un push sur `main` déploie.** Ne pousser que lorsque l'utilisateur a vu le résultat en local et l'a demandé. S'il préfère relire sur GitHub, ouvrir une PR prête à relire, jamais en draft.
- Messages de commit en anglais, à l'impératif (`Add the workshops section`).

## Contenu du repo

- `site.json` : le nom du site, le texte d'accueil, la présentation de la section BD et les liens : ceux qui ont une icône vont dans la navigation, les autres dans le pied de page.
- `pages/<nom>.json` : une section faite de listes de liens (ateliers, talks, livres…), servie sur `/<nom>/`.
- `comics/<thème>/<slug>/` : une BD, avec son `meta.json`, ses planches, son PDF et son aperçu de partage. Si l'édition française contient une `cover.webp` (une vignette de la planche 1, au même format), la page BD l'affiche à la place de la planche 1 en pleine taille. Seules les éditions listées dans `PUBLISHED`, en tête de `build.py`, sont mises en ligne : pour le moment le français, les éditions anglaises attendent d'être prêtes.
- `static/` : la feuille de style, la police, l'avatar, l'icône et l'aperçu de partage du site. Tout y est copié tel quel à la racine du site.
- `build.py` : le générateur. Il ne dépend que de la bibliothèque standard de Python 3.
- `.github/workflows/deploy.yml` : lance `build.py` et déploie à chaque push sur `main`.
- `.github/workflows/check.yml` : lance `build.py` sur chaque PR, pour qu'un fichier refusé se voie avant le merge.
- `_site/` (non versionné) : le site généré en local.

## Ce qu'on ne fait pas

- **Ne jamais modifier `comics/` à la main.** Chaque dossier de BD est produit par l'outil qui fabrique les BD, puis ajouté ici par une PR de publication. Pour corriger une BD (planche, titre, date), dire à l'utilisateur que la correction se fait à la source. `build.py` ne fait que lire ces dossiers.
- **Ne jamais changer une adresse déjà en ligne** (`/comics/<thème>/<slug>/`, `/<section>/`) : les liens partagés casseraient. Renommer un fichier de `pages/` ou un slug change son adresse.
- **Ne pas écrire de HTML à la main ni versionner `_site/`** : toute page vient de `build.py`.
- **Pas de dépendance ni de framework** : `build.py` doit tourner avec le seul `python3` de l'Action. Les scripts chargés depuis un autre site (polices, statistiques, CDN) sont à éviter : la police est servie depuis `static/`.
- **Aucune information privée** : le repo et le site sont publics. Pas de nom de client, pas de lien vers un repo privé.

## Recettes

### Modifier un texte

Les textes de l'accueil et de la section BD sont dans `site.json`. La tuile BD de l'accueil prend le `summary` de `comics`, la page BD son `intro`. Dans les paragraphes de l'accueil (`home.intro`, `home.community.intro`, `home.contact.intro`), `[libellé](https://…)` fait un lien. La section `home.contact` (« Besoin d'accompagnement ? ») est facultative ; son `button` est un bouton vers l'adresse de contact. Le titre et l'intro d'une section sont dans son `pages/<nom>.json`.

### Ajouter une section de listes

Créer `pages/<nom>.json`. `<nom>` fait l'adresse (`/<nom>/`) : en minuscules, sans accent ni espace. La section s'ajoute seule à la navigation et à l'accueil, dans l'ordre alphabétique des fichiers.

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

Le `title` d'un groupe, ainsi que l'`url` et la `note` d'un élément, sont facultatifs. Le titre d'un groupe donne une ancre pour y lier directement (« Ateliers » → `/interventions/#ateliers`) : renommer un groupe change son ancre. Dans une `note`, `[libellé](https://…)` fait un lien (par exemple vers la vidéo d'un talk). `title` et `intro` de la section sont obligatoires : l'intro sert aussi de description à l'accueil et dans les aperçus de partage.

Un groupe peut changer de forme avec `"layout"` : `"list"` (par défaut, une liste à puces), `"cards"` (des cartes cliquables, avec le domaine du lien en sous-titre, comme les catalogues de `/katas/`) `"repos"` (une ligne par dépôt GitHub, avec un lien « Voir sur GitHub » et sa commande `git clone` à copier grâce à `static/copy.js`, comme les boilerplates) ou `"talks"` (une fiche par talk ou atelier, comme sur `/interventions/`, avec un bouton vers son `url` et un bouton « Voir la vidéo » vers sa `video`, tous deux facultatifs, et une vignette `cover`, une image carrée de `static/covers/` qui mène à la vidéo ou au dépôt). Les vignettes des talks sont des illustrations de l'avatar tirées de la bibliothèque `assets/` de la fabrique de BD, réduites à 240 px (`cwebp -q 85 -m 6 -resize 240 240`). Dans `cards` et `repos`, chaque élément doit avoir une `url` (une adresse `https://github.com/…` pour `repos`). Dans ces trois formes, un élément peut avoir une `icon`, une image de `static/icons/`. Sans icône, l'initiale du libellé la remplace, sur fond blanc, dans la `color` de l'élément s'il en a une (la couleur du site lié, par exemple `#00d1b2` pour Kata-Log). Les icônes de langage viennent de [Devicon](https://devicon.dev/) (licence MIT).

Ne pas inventer de contenu : les éléments viennent de l'utilisateur ou d'une source qu'il désigne. Une bonne part existe déjà dans le README du profil, [`jsorant/jsorant`](https://github.com/jsorant/jsorant) (talks, ateliers, katas, `Readings/`, `Videos/`).

### Ajouter une ressource

Les ressources partagées (livres, conférences, chaînes, podcasts) sont dans `pages/ressources.json`, servi sur `/ressources/`. Chaque ressource a un `label`, un `type` et des `themes` (une liste, éventuellement vide), et au choix une `url`, un `author`, une `lang` (`"en"` affiche un badge EN ; le français est implicite) et une `cover`, une image WebP de `static/covers/`. Les ressources s'affichent en liste, une par ligne, l'image dans une case de même taille pour toutes : une couverture ou un logo y tient en entier, une image en largeur (miniature de vidéo) la remplit. Sur téléphone, l'image passe au-dessus du texte, sur toute la largeur de la fiche. Un talk peut avoir sa durée en `minutes`, arrondie à 5 minutes près. `"favorite": true` marque un coup de cœur, affiché en tête de page avec un badge. Une ressource qui existe en deux langues (un talk donné en français et en anglais) tient en une fiche : la version française, avec la version anglaise dans `alternate` (`lang`, `label`, `url`). Les types et thèmes doivent être déclarés dans `types` et `themes` du même fichier, sinon `build.py` refuse le fichier ; un thème que personne n'utilise n'a pas de bouton. La page se filtre par thème et par type grâce à `static/filters.js`, et le filtre se partage par l'adresse (`/ressources/?theme=tdd&type=livre`). Le même format sert à toute page de `pages/` qui contient `resources`.

Comme pour les autres listes, ne pas inventer de thème : les étiquettes viennent de l'utilisateur.

### Ajouter une autre forme de page

Une section qui n'est pas une liste de liens (un texte long, une galerie, un agenda) demande une nouvelle méthode dans la classe `Site` de `build.py`, sur le modèle de `list_page`, appelée depuis `build()` et ajoutée à `self.sections` pour paraître dans la navigation. Toute page passe par `Site.write`, qui pose l'en-tête, la navigation, le pied de page et les balises de partage. Proposer la forme à l'utilisateur avant de l'écrire.

### Retoucher le style

Tout est dans `static/style.css`, sans préprocesseur. Les couleurs sont des variables en tête de fichier. Le site n'a pas de mode sombre pour le moment. Le style imite une BD (fond tramé, bordures encrées, ombres de couleur) : utiliser ces variables plutôt qu'une couleur écrite en dur. Le texte est en Alata et les titres en Fredoka, deux polices sous licence OFL servies depuis `static/`. Les couleurs des thèmes de BD sont dans `THEMES`, dans `build.py` : elles sont partagées avec les couvertures des BD et ne se changent pas ici.

## Relire avant de pousser

Après chaque modification, générer le site :

```bash
python3 build.py _site
```

Puis le servir en local (la configuration `site` de `.claude/launch.json` sert `_site` sur le port 4173) et regarder les pages touchées, plus l'accueil :

- en largeur d'ordinateur et de téléphone, sans défilement horizontal ;
- la navigation et les liens de la page ;
- pour une page de BD : les planches s'affichent et le PDF se télécharge.

Montrer le résultat à l'utilisateur avant de pousser.

## Après un push

Vérifier que le déploiement a réussi, puis que la page répond à son adresse :

```bash
gh run list --repo jsorant/jsorant.github.io --limit 1
```

Si l'Action échoue, c'est presque toujours `build.py` qui refuse un fichier (JSON mal formé, date illisible, champ manquant) : le site en ligne reste alors sur sa version précédente. Corriger, régénérer en local, repousser.
