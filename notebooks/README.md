# Notebooks

Les cinq notebooks documentent la démarche scientifique du projet, de l'exploration des données à l'export du moteur hybride M3. Ils sont livrés **sans sorties d'exécution** et **n'ont pas été ré-exécutés pour ce dépôt** : les données Book-Crossing et les artefacts ne sont pas publiés (voir `docs/LICENSES_AND_DATA.md`). Leur validation est statique : format nbformat, syntaxe Python de chaque cellule et analyse des dépendances entre cellules et entre notebooks.

| Notebook | Rôle | Entrées | Sorties principales |
|---|---|---|---|
| `01_eda.ipynb` | Exploration du jeu de données | `data/raw/` | `results/eda_summary.csv` |
| `02_preprocessing.ipynb` | Nettoyage, éligibilité, séparation train / validation / test | `data/raw/` | `data/processed/` |
| `03_baselines_m0_m1.ipynb` | Modèles de référence : popularité (M0) et contenu (M1) | `data/processed/` | classements, configurations et résultats de M0 et M1 |
| `04_collaborative_filtering_m2.ipynb` | Filtrage collaboratif item–item (M2) | `data/processed/`, résultats de M1 | état de M2 en mémoire |
| `05_hybrid_engine_m3.ipynb` | Fusion RRF (M3), validation, gel, test, export du moteur | état du notebook 04 | `results/final_models_comparison.csv`, `results/m3_frozen_config.json`, moteur exporté dans `models/m3_engine/` |

## Ordre d'exécution et état partagé

Les notebooks s'exécutent dans l'ordre 01 → 05 à la racine du projet (le dossier courant peut être `notebooks/` ou la racine).

- **01, 02, 03 et 04** relisent leurs entrées sur disque (`data/`, `results/`).
- **05 prolonge 04 dans la même session Python** : il réutilise 27 objets définis dans 04 (données, matrices et fonction de score de M2, résultats d'évaluation). Sa première cellule de code vérifie leur présence et s'arrête avec un message explicite sinon ; la liste figure dans le texte d'introduction du notebook.

## Modifications par rapport à la version de travail

- Regroupement des cellules par étapes scientifiques, avec introduction, méthode, résultats de référence et limites en Markdown ; suppression de la numérotation « CELLULE n » dans les commentaires.
- **Code scientifique inchangé** : les cellules de code conservées sont identiques à l'original, au commentaire près (vérifié automatiquement ligne à ligne). Deux exceptions volontaires : une cellule d'initialisation ajoutée au début du notebook 02 (imports et chemins, convention des notebooks 01 et 03 : la version de travail n'en avait plus) et la cellule de vérification des prérequis du notebook 05 ; une mention « cellule 13 » d'une docstring du notebook 04 a été remplacée par une référence à la section du notebook.
- L'ancien notebook 04, qui était un journal de développement de 206 cellules, est séparé en deux : M2 (notebook 04, 32 cellules de code) et M3 (notebook 05, 90 cellules de code). Les 84 cellules finales (développement de l'application : interface Streamlit puis React, API FastAPI, audit des couvertures) sont retirées : leur résultat est le code de `backend/`, `frontend/` et `scripts/audit_book_covers.py`, et aucune ne produit d'artefact du moteur M3.
- Dans le notebook 05, les cellules de « correction des constantes » du module `m3_functions.py` appliquent deux correctifs successifs et ne sont pas interchangeables : elles sont conservées dans l'ordre d'origine.

## Limites

- Les sorties d'origine (tableaux, mesures) ne sont pas conservées ; les résultats de référence figurent dans `results/final_models_comparison.csv` et `docs/ML_PIPELINE.md`.
- Le catalogue SQLite `backend/data/books.db` n'est pas reconstruit par ces notebooks (schéma : `docs/ARCHITECTURE.md`).
