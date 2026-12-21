# TCG Site — mono-repo

Mono-repo HTML/CSS/JS pur. Aucun framework.

## Projets

| Dossier | Description | Statut |
|---|---|---|
| `portail/` | Site personnel en forme de jeu de cartes à collectionner | En ligne |
| `blog/` | Blog stratigraphique — articles organisés en couches géologiques | À venir |
| `design-system/` | Tokens CSS et ressources graphiques communes | En construction |

## Structure

```
TCG_site/
├── portail/          → site TCG (cartes, HTML généré)
├── blog/             → blog stratigraphique (placeholder)
├── design-system/    → charte graphique et tokens CSS
├── tools/            → scripts (generate.py)
└── docs/             → documentation, design handoff, todo
```

## Générer le portail

```bash
python tools/generate.py portail/cartes portail
```

Ajouter une carte : créer un fichier `.md` dans `portail/cartes/`. Voir `docs/GUIDE.md`.
