# BookWise AI

Application web de découverte de livres avec recommandations expliquées. Elle repose sur un catalogue de 122 668 livres, un moteur de recommandation hybride (popularité, contenu, filtrage collaboratif et fusion de rangs) et une interface React. Projet académique d'ingénierie en intelligence artificielle : de l'analyse des données à une application déployée.

| Accueil | Explorer (mobile) |
|---|---|
| ![Page d'accueil](docs/screenshots/accueil-bureau.png) | ![Page Explorer sur mobile](docs/screenshots/explorer-mobile.png) |

## Démonstration en ligne

**<https://bookwise-ai-4aec4.containers.snapdeploy.app>**

La démonstration est hébergée sur une offre gratuite (512 Mo, 0,25 vCPU) :

- le conteneur se met en veille après environ 15 minutes sans visite ; le premier accès suivant peut durer environ une minute (valeur annoncée par l'hébergeur, non mesurée) ;
- les quotas sont limités (100 heures de conteneur par mois, 100 requêtes par minute et par adresse IP) ;
- aucune disponibilité permanente n'est garantie.

Le profil est anonyme et reste dans le navigateur du visiteur. Les données du catalogue et du modèle ne sont pas incluses dans ce dépôt (voir [Données et droits](#données-et-droits)).

## Problématique et objectifs

Un catalogue de plusieurs dizaines de milliers de titres est difficile à parcourir. Le projet vise à :

- proposer des suggestions personnalisées dont la raison est **expliquée en langage naturel** ;
- comparer méthodiquement plusieurs approches de recommandation sur un même protocole d'évaluation ;
- livrer une application complète, testée et déployée, dont l'interface ne montre aucun vocabulaire technique.

## Fonctionnalités

| Page | Contenu |
|---|---|
| Accueil | Livres du moment (classement de popularité) |
| Explorer | Recherche par titre, auteur ou mot-clé, filtre par auteur, tri, pagination |
| Fiche livre | Couverture, informations, favori, statut de lecture, note, livres du même univers |
| Pour vous | Suggestions issues des favoris, des notes et des préférences, chacune avec sa raison |
| Ma bibliothèque | À lire, en cours, terminés, favoris, notes |
| Mon profil | Préférences littéraires et effacement de toutes les données |

Les couvertures sont résolues par Open Library puis Google Books, avec une couverture de remplacement. En mode cloud, le profil est conservé dans le navigateur (`localStorage`) et aucun état utilisateur n'est stocké côté serveur ; il n'y a ni compte ni mot de passe.

## Architecture

```mermaid
flowchart LR
  B["Navigateur<br/>React + TypeScript"] -->|/api| A["FastAPI"]
  A --> C[("books.db<br/>catalogue SQLite FTS5<br/>lecture seule")]
  A --> V[("covers.db<br/>cache des couvertures")]
  A --> M["Moteur de recommandation<br/>M0, M1, M2, M3"]
  A -.-> E["Open Library<br/>Google Books"]
  B -.->|mode cloud| L[("localStorage<br/>profil anonyme")]
```

- **Frontend** (`frontend/`) : React, TypeScript, Vite ; client HTTP qui traduit les erreurs en messages lisibles.
- **Backend** (`backend/app/`) : routes FastAPI, schémas Pydantic, services (catalogue, couvertures, découverte, recommandations), protections du mode public (en-têtes, limitation de débit et de concurrence).
- **Couche de données** : catalogue SQLite en lecture seule avec recherche plein texte FTS5 ; cache de couvertures ; base de profils pour le mode serveur.
- **Moteur de recommandation** : artefacts chargés une fois par processus (M3 compact : environ 55 Mo).
- **Explicabilité** : chaque suggestion porte un texte et des détails (rang, similarité) calculés par le moteur ; seuls les textes sont affichés.

Détails : [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md), [`docs/API.md`](docs/API.md), [`docs/SECURITY.md`](docs/SECURITY.md).

## Machine Learning

### Données et protocole

Jeu de données Book-Crossing (livres, évaluations, utilisateurs) : 271 379 livres, 278 858 utilisateurs et 1 149 780 interactions avant nettoyage. Les notes de 1 à 10 sont des évaluations explicites ; la valeur 0 est une interaction implicite, non interprétée comme négative. Les interactions sont séparées en train, validation et test, avec un audit de fuite de données. L'évaluation porte sur 11 409 utilisateurs, une cible par utilisateur, K = 10.

### Modèles

| Modèle | Principe |
|---|---|
| M0 | Popularité : score bayésien puis score combiné optimisé ; sert de repli |
| M1 | Contenu : TF-IDF sur titre, auteur et éditeur, profil utilisateur, similarité cosinus |
| M2 | Filtrage collaboratif item–item : cosinus pondéré par `n / (n + λ)` (λ = 5, au moins 3 utilisateurs communs) |
| M3 | Fusion de rangs RRF de M1 et M2 (k = 60, poids 1 / 1, 100 candidats par moteur), exclusion des livres et œuvres déjà lus, une édition par œuvre, repli sur M0 |

### Résultats (`results/final_models_comparison.csv`)

| Modèle | Jeu | Hits | Recall@10 | NDCG@10 |
|---|---|---|---|---|
| M0 | Validation | 177 | 0,0155 | 0,0084 |
| M1 | Validation | 521 | 0,0457 | 0,0250 |
| M2 | Validation | 459 | 0,0402 | 0,0253 |
| M3 | Validation | 582 | 0,0510 | 0,0307 |
| M3 gelé | **Test** | 595 | 0,0522 | 0,0309 |

La configuration de M3 est choisie sur la validation puis gelée (`results/m3_frozen_config.json`) avant l'unique évaluation sur le test. Chaque utilisateur ayant une cible, `hits / utilisateurs` égale le Recall@10 ; NDCG@10 pondère la position de la cible.

### Qui reçoit quelle recommandation

M3 ne connaît que les 11 409 utilisateurs de son jeu d'entraînement : **ce n'est pas le moteur appliqué aux visiteurs de l'application**. Dans l'interface publique :

1. un visiteur qui exprime des goûts (favoris, notes de 4 ou 5, préférences) reçoit une **stratégie de contenu hors M3** (similarité cosinus sur la matrice TF-IDF de M1) ;
2. sinon, le classement de popularité M0.

Cette stratégie de contenu n'a pas été évaluée hors ligne. Voir [`docs/ML_PIPELINE.md`](docs/ML_PIPELINE.md) pour les explications associées à chaque source et les limites.

### Limites

- Les rappels sont faibles en valeur absolue : les données sont très creuses.
- Données de 2004, avec des biais de popularité ; le catalogue n'a ni résumé ni année de publication exploitable.
- Precision@K, MAP@K, couverture et diversité n'ont pas été calculées.
- M3 est figé sur l'historique d'entraînement ; la personnalisation des nouveaux lecteurs repose sur le titre, l'auteur et l'éditeur.

## Stack technique

Python 3.11, FastAPI, Uvicorn, Pydantic, httpx, SQLite (FTS5), NumPy, SciPy, pandas, scikit-learn (notebooks) ; React, TypeScript, Vite, React Router ; pytest, Vitest, oxlint ; Docker.

## Structure du projet

```text
bookwise-ai/
├── backend/
│   ├── app/            # API FastAPI : routes, schémas, services, sécurité, concurrence
│   └── tests/          # tests backend (autonomes et d'intégration)
├── frontend/           # React + TypeScript (Vite) et tests Vitest
├── notebooks/          # 01 à 05 : de l'exploration des données au moteur M3 (voir notebooks/README.md)
├── scripts/            # lancement local, vérifications, export compact de M3, audits de couvertures, mesures
├── docs/               # architecture, API, ML, sécurité, tests, déploiement, licences
│   └── screenshots/
├── results/            # résultats agrégés (eda_summary.csv, final_models_comparison.csv, m3_frozen_config.json)
├── data/               # données brutes et transformées (non fournies)
├── models/             # artefacts des modèles (non fournis)
├── cloud-data/         # données de l'image Docker (non fournies)
├── Dockerfile
├── .env.example
├── requirements.txt
└── requirements-deploy.txt
```

## Installation locale

Prérequis : Windows, Python 3.11, Node 20+.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
cd frontend; npm install; cd ..
Copy-Item .env.example .env
```

**Ce dépôt n'est pas exécutable en l'état avec le catalogue complet ni M3** : il ne contient ni le catalogue `backend/data/books.db`, ni les artefacts `models/m3_engine/`, ni le jeu de données. Il faut obtenir Book-Crossing auprès de sa source et reproduire les étapes décrites dans [`notebooks/README.md`](notebooks/README.md) et [`docs/ML_PIPELINE.md`](docs/ML_PIPELINE.md). Aucun script du dépôt ne reconstruit `books.db` (schéma dans [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)).

Avec les données en place :

```powershell
.\scripts\check.ps1      # vérifie l'environnement et les fichiers requis
.\scripts\start.ps1      # API sur :8000 et interface sur :5173
.\scripts\stop.ps1
```

Le déploiement (image Docker et configuration de la démonstration) est décrit dans [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).

## Tests

```powershell
# Frontend : aucune donnée requise
cd frontend; npm test; npm run lint; npm run build

# Backend : suite autonome, sans donnée privée
.\.venv\Scripts\python.exe -m pytest backend/tests -m "not integration"

# Backend : tests d'intégration (catalogue et artefacts M3 réels requis)
.\.venv\Scripts\python.exe -m pytest backend/tests -m integration

# Backend : tout (les tests d'intégration sont ignorés, raison affichée, si les données manquent)
.\.venv\Scripts\python.exe -m pytest backend/tests -rs
```

| Suite | Résultat vérifié |
|---|---|
| Backend sans données | 107 réussis, 30 ignorés (tests d'intégration) |
| Backend avec données | 137 réussis, 0 échec |
| Frontend (Vitest) | 38 réussis |
| Lint (oxlint) | 0 erreur |

Les tests autonomes utilisent un catalogue SQLite synthétique de 400 livres fictifs (`backend/tests/conftest.py`). Les 30 tests d'intégration vérifient le comportement sur le catalogue réel et sur M3. Détails : [`docs/TEST_REPORT.md`](docs/TEST_REPORT.md).

## Données et droits

- Les données Book-Crossing, le catalogue dérivé, les artefacts entraînés et les bases de données ne sont **pas publiés** dans ce dépôt.
- **Les droits de redistribution du jeu de données et des artefacts dérivés restent à clarifier** (voir [`docs/LICENSES_AND_DATA.md`](docs/LICENSES_AND_DATA.md)).
- Les couvertures sont chargées par le navigateur depuis Open Library et Google Books ; aucune image n'est stockée ni redistribuée par ce dépôt. Les captures d'écran de `docs/screenshots/` peuvent montrer des couvertures chargées depuis ces services.
- Aucune licence n'a été choisie pour le code : sans licence, tous droits sont réservés.

## Références

- C.-N. Ziegler, S. M. McNee, J. A. Konstan, G. Lausen, « Improving Recommendation Lists Through Topic Diversification », WWW 2005 (jeu de données Book-Crossing).
- B. Sarwar, G. Karypis, J. Konstan, J. Riedl, « Item-based Collaborative Filtering Recommendation Algorithms », WWW 2001 (principe de M2).
- G. V. Cormack, C. L. A. Clarke, S. Büttcher, « Reciprocal Rank Fusion outperforms Condorcet and individual Rank Learning Methods », SIGIR 2009 (fusion RRF de M3).
