# BookWise AI

BookWise AI est un système de recommandation de livres hybride et explicable, associé à une application web. Il combine popularité, similarité de contenu et filtrage collaboratif, et indique la raison de chaque suggestion. Le catalogue compte 122 668 livres issus de Book-Crossing. Projet académique d'ingénierie en intelligence artificielle.

**Démonstration : <https://bookwise-ai-4aec4.containers.snapdeploy.app>**
Hébergement gratuit : le serveur se met en veille après une période d'inactivité (réveil annoncé : 60 à 90 secondes) et sa disponibilité n'est pas garantie.

![Page d'accueil de BookWise AI](docs/screenshots/accueil-bureau.png)

## Fonctionnalités

- Recherche plein texte dans le catalogue, filtre par auteur, tri et pagination.
- Fiche livre : couverture, favori, statut de lecture, note et livres du même univers.
- Suggestions personnalisées à partir des favoris, des notes et des préférences, avec la raison affichée.
- Livres du moment, issus d'un classement de popularité.
- Bibliothèque personnelle et effacement complet des données depuis le profil.
- Profil anonyme sans compte ; dans la version en ligne, il reste dans le navigateur et rien n'est stocké côté serveur.

## Approche Machine Learning

Quatre approches sont comparées dans les notebooks :

- **M0**, popularité : classement des livres les plus appréciés, utilisé comme repli.
- **M1**, contenu : similarité TF-IDF entre livres à partir du titre, de l'auteur et de l'éditeur.
- **M2**, filtrage collaboratif : similarité entre livres déduite des évaluations des lecteurs.
- **M3**, hybride : fusion des classements de M1 et M2 (Reciprocal Rank Fusion).

La méthodologie est détaillée dans [`notebooks/README.md`](notebooks/README.md) et [`docs/ML_PIPELINE.md`](docs/ML_PIPELINE.md).

## Résultats

Évaluation sur 11 409 utilisateurs, une cible par utilisateur, top 10 des recommandations. Résultats sur le jeu de **validation** :

| Modèle | Recall@10 | NDCG@10 |
|---|---|---|
| M0 | 0,0155 | 0,0084 |
| M1 | 0,0457 | 0,0250 |
| M2 | 0,0402 | 0,0253 |
| M3 | 0,0510 | 0,0307 |

M3 a été choisi sur la validation, puis gelé avant son unique évaluation sur le jeu de **test** : Recall@10 de 0,0522 et NDCG@10 de 0,0309. Source : `results/final_models_comparison.csv`. Le Recall@10 est la part des utilisateurs dont la cible figure dans les dix recommandations ; il ne mesure pas une précision. Les valeurs sont faibles en absolu, car les données sont très creuses.

**Utilisateurs historiques et nouveaux visiteurs.** M3 est évalué sur des utilisateurs historiques de Book-Crossing, dont l'historique fait partie de son jeu d'entraînement. Les nouveaux visiteurs n'ont pas d'historique de ce type : l'application ne leur applique pas M3. Elle leur propose une recommandation par contenu fondée sur leurs favoris, leurs notes et leurs préférences, puis le classement de popularité tant qu'aucun goût n'est exprimé. Cette stratégie n'a pas été évaluée hors ligne.

## Technologies

| Catégorie | Outils |
|---|---|
| Machine Learning | Python 3.11, pandas, NumPy, SciPy, scikit-learn, Jupyter |
| Backend | FastAPI, Pydantic, Uvicorn |
| Frontend | React, TypeScript, Vite |
| Base de données | SQLite avec recherche plein texte FTS5 |
| Tests | pytest, Vitest, oxlint |
| Déploiement | Docker, SnapDeploy |

## Structure du projet

```text
bookwise-ai/
├── backend/      API FastAPI et tests
├── frontend/     interface React et TypeScript
├── notebooks/    analyse des données et modèles M0 à M3
├── results/      résultats agrégés
├── scripts/      lancement local et outils
├── docs/         documentation technique
└── data/, models/, cloud-data/   emplacements des données et artefacts (non fournis)
```

## Installation et utilisation

Prérequis : Windows, Python 3.11 et Node 20+. **Le dépôt ne distribue ni le jeu de données, ni le catalogue `backend/data/books.db`, ni les artefacts `models/m3_engine/`** : l'application complète ne démarre pas après un simple clone, et aucun script ne reconstruit `books.db`.

- Lancement local et configuration : [`docs/FINAL_PROJECT_REPORT.md`](docs/FINAL_PROJECT_REPORT.md) et [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).
- Reproduction des données et des modèles : [`notebooks/README.md`](notebooks/README.md).
- Tests (107 backend autonomes, 38 frontend ; 30 tests d'intégration exigent les données) : [`docs/TEST_REPORT.md`](docs/TEST_REPORT.md).

## Dataset et références

- Book-Crossing, collecté par C.-N. Ziegler en 2004 : <http://www2.informatik.uni-freiburg.de/~cziegler/BX/>.
- C.-N. Ziegler, S. M. McNee, J. A. Konstan, G. Lausen, « Improving Recommendation Lists Through Topic Diversification », WWW 2005.
- B. Sarwar, G. Karypis, J. Konstan, J. Riedl, « Item-based Collaborative Filtering Recommendation Algorithms », WWW 2001 (M2).
- G. V. Cormack, C. L. A. Clarke, S. Büttcher, « Reciprocal Rank Fusion outperforms Condorcet and individual Rank Learning Methods », SIGIR 2009 (M3).

Les droits de redistribution du jeu de données et des artefacts dérivés n'ont pas été confirmés : ils ne sont pas inclus dans ce dépôt ([`docs/LICENSES_AND_DATA.md`](docs/LICENSES_AND_DATA.md)). Les couvertures sont chargées depuis Open Library et Google Books ; certaines captures de `docs/screenshots/` en montrent, et leurs droits n'ont pas été vérifiés. Aucune licence n'est définie pour le code : tous droits réservés.
