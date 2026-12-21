# Guide — TCG Site Generator

## Installation

```bash
pip install -r requirements.txt
```

## Générer le site

```bash
python generate.py
```

Produit `dist/index.html`. Ouvrir ce fichier dans un navigateur.

Options :
```bash
python generate.py cartes/ dist/ --title "Mon Archive"
```

---

## Ajouter une carte

Créer un fichier `.md` dans `cartes/`. Chaque fichier = une carte.

### Frontmatter obligatoire

```yaml
---
titre: "Nom de la carte"
sous-titre: "Sous-titre — Type"
type: "link"   # "link" | "text" | "perso"
---
```

### Tous les champs

| Champ | Description | Défaut |
|-------|-------------|--------|
| `titre` | Nom affiché sur la carte | nom du fichier |
| `sous-titre` | Ligne de type (ex: "Artifact — Portfolio") | vide |
| `tag` | Liste de tags `["tag1", "tag2"]` | vide |
| `flavor-text` | Texte italique en bas de carte | vide |
| `image` | Nom du fichier image (dans `cartes/` ou `cartes/images/`) | vide |
| `pipcolor` | Couleur hexadécimale de la gemme | `#7a8470` (gris) |
| `type` | `link`, `text`, ou `perso` | `link` |
| `link` | URL (obligatoire si `type: link`) | — |

### type: link — carte cliquable vers un lien

```yaml
---
titre: "Mon Projet"
sous-titre: "Artifact — Tool"
tag: ["web", "open-source"]
flavor-text: "Une phrase qui résume le projet."
pipcolor: "#c8a44a"
type: "link"
link: "https://mon-projet.com"
---
```

### type: text — carte qui ouvre une modale

Le contenu Markdown **après le frontmatter** s'affiche dans la modale.

```yaml
---
titre: "À Propos"
sous-titre: "Sorcery — Bio"
tag: ["writing"]
flavor-text: "Cast when an idea appears."
pipcolor: "#7a55b8"
type: "text"
---

# Bonjour

Ici, le contenu Markdown complet affiché dans la modale.
Supports **gras**, *italique*, `code`, listes, etc.
```

### type: perso — carte dans la pile (votre profil)

Un seul fichier `perso` par site. Il apparaît dans la pile de cartes à droite.

```yaml
---
titre: "Votre Nom"
sous-titre: "Legendary Planeswalker — Vous"
tag: ["builder", "@handle"]
flavor-text: "The one who shuffles the deck."
pipcolor: "#b85c38"
type: "perso"
---
```

---

## Ajouter une image

1. Placer l'image dans `cartes/` ou `cartes/images/`
2. Référencer le **nom du fichier** (pas le chemin) :

```yaml
image: "ma-photo.png"
```

Le script copie automatiquement l'image dans `dist/images/`.

---

## Disposition des cartes

- Les cartes `link` sont disposées sur le plateau (positions calculées automatiquement).
- Les cartes `text` forment l'éventail en bas de page.
- La carte `perso` dépasse de la pile à droite.

**Conseil :** 3–5 cartes `link` et 2–3 cartes `text` donnent le meilleur rendu visuel.

---

## Personnaliser le design

Tout le CSS se trouve dans la variable `CSS` de [generate.py](generate.py), ligne ~110.

### Changer les couleurs de fond

Modifier les tokens dans `:root` :
```css
--bg-0: #07110f;  /* fond le plus sombre */
--bg-1: #112326;  /* feutre */
--bg-2: #1a3236;  /* cartes */
--ink:  #e2e5d0;  /* texte principal */
```

### Changer le titre de la pile

Dans `render_deck()`, remplacer :
```python
'<div class="deck-label">the deck<br><b>who shuffles</b></div>'
```

### Changer la taille des cartes

Dans `:root` :
```css
--card-h: clamp(150px, 26vh, 270px);  /* hauteur responsive */
```

### Ajouter une section hand-only (cartes texte uniquement)

Les cartes `type: text` vont toujours dans l'éventail du bas. Pour les mettre sur le plateau à la place, modifier `render_board()` pour y inclure aussi les `text_cards`.
