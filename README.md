# BookWise AI

**BookWise AI** est une application web de découverte de livres : catalogue consultable, suggestions personnalisées expliquées en langage naturel, bibliothèque personnelle (à lire, en cours, terminés), favoris et notes.

Projet complet de bout en bout : analyse de données, moteur de recommandation hybride, API, interface React, sécurité, tests et déploiement conteneurisé.

| Accueil | Explorer (mobile) |
|---|---|
| ![Accueil](docs/screenshots/accueil-bureau.png) | ![Explorer sur mobile](docs/screenshots/explorer-mobile.png) |

> **Données non incluses.** Ce dépôt ne contient ni le jeu de données Book-Crossing, ni le catalogue dérivé, ni les artefacts du modèle. Leur redistribution n'est pas établie (voir [`docs/LICENSES_AND_DATA.md`](docs/LICENSES_AND_DATA.md)). Il n'existe pas de démonstration en ligne à ce jour.

## Fonctionnalités

| Pour le lecteur | Détail |
|---|---|
| Explorer | Recherche (titre, auteur, mot-clé), filtre par auteur, tri, pagination sur 122 668 livres |
| Fiche livre | Couverture, informations, favoris, statut de lecture, note, livres similaires |
| Pour vous | Suggestions personnalisées, chacune avec sa raison en langage naturel |
| Ma bibliothèque | À lire, en cours, terminés, favoris, notes |
| Mon profil | Préférences littéraires, effacement volontaire des données |
| Couvertures | Open Library, puis Google Books, puis couverture de remplacement |

Le profil est anonyme : pas de compte ni de mot de passe. En mode cloud, il reste dans le navigateur (`localStorage`), sans état côté serveur.

## Architecture

```text
React + TypeScript (Vite)  --/api-->  FastAPI
                                        |-- books.db   catalogue SQLite (lecture seule, FTS5)
                                        |-- covers.db  cache des couvertures
                                        |-- app.db     profils, favoris, notes (mode local)
                                        `-- artefacts du moteur M3 (lecture seule)
```

Détails : [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md), [`docs/ML_PIPELINE.md`](docs/ML_PIPELINE.md), [`docs/API.md`](docs/API.md), [`docs/SECURITY.md`](docs/SECURITY.md).

**Stack** : Python 3.11, FastAPI, SQLite (FTS5), NumPy, SciPy, pandas ; React 19, TypeScript, Vite ; pytest, Vitest, oxlint ; Docker.

## Moteur de recommandation

- **M0** popularité (repli), **M1** contenu (TF-IDF, similarité cosinus), **M2** filtrage collaboratif item-item régularisé, **M3** fusion RRF de M1 et M2 avec exclusion des livres et œuvres déjà lus.
- M3 ne connaît que les 11 409 utilisateurs de son jeu d'entraînement. Pour un nouveau lecteur, l'application utilise une **stratégie par contenu, distincte de M3** (similarité sur la matrice TF-IDF de M1 à partir des favoris, notes et préférences), puis le classement de popularité tant qu'aucun goût n'est connu.
- Résultats sur les 11 409 utilisateurs (Recall@10 / NDCG@10) : M0 0,0155 / 0,0084, M1 0,0457 / 0,0250, M2 0,0402 / 0,0253, M3 0,0510 / 0,0307 en validation ; M3 gelé sur le test 0,0522 / 0,0309.
- Une version compacte de M3 (artefacts 410 Mo → 55 Mo, mémoire 812 Mo → 279 Mo) donne des sorties identiques à l'original (vérifiées sur les 11 409 utilisateurs, puis sur un échantillon reproductible de 175) : voir [`docs/CLOUD_HOSTING.md`](docs/CLOUD_HOSTING.md).

## Qualité et sécurité

- Tests : 137 tests backend (107 autonomes + 30 d'intégration) et 38 tests frontend ; lint sans erreur ; `npm audit` et `pip-audit` sans vulnérabilité connue (28/11/2026).
- Mode public : en-têtes de sécurité (CSP stricte), limitation de débit, limitation de concurrence avec file d'attente, documentation d'API fermée, protection contre la traversée de répertoires.
- Validé sous les limites d'un hébergement gratuit émulées localement (512 Mo, 0,1 CPU) : voir [`docs/CLOUD_HOSTING.md`](docs/CLOUD_HOSTING.md).

## Exécuter le projet

Prérequis : Windows, Python 3.11, Node 20+. Les données ne sont pas fournies : il faut obtenir le jeu Book-Crossing auprès de sa source, puis reproduire le pipeline décrit dans [`docs/ML_PIPELINE.md`](docs/ML_PIPELINE.md) (notebooks de `notebooks/`, livrés sans sorties) pour produire le catalogue et les artefacts.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
cd frontend; npm install; cd ..
Copy-Item .env.example .env
.\scripts\start.ps1        # API :8000 + interface :5173
```

### Tests

```powershell
# Frontend : ne nécessite aucune donnée
cd frontend; npm test; npm run lint; npm run build

# Backend : suite autonome, sans aucune donnée privée (107 tests)
.\.venv\Scripts\python.exe -m pytest backend/tests -m "not integration"

# Backend : tests d'intégration (30 tests, données réelles requises)
.\.venv\Scripts\python.exe -m pytest backend/tests -m integration

# Backend : tout (les tests d'intégration sont ignorés, avec la raison affichée, si les données manquent)
.\.venv\Scripts\python.exe -m pytest backend/tests -rs
```

- **Tests autonomes (107)** : si le catalogue réel est absent, ils utilisent un catalogue SQLite synthétique (400 livres fictifs, même schéma FTS5) créé dans un dossier temporaire par `backend/tests/conftest.py`. Le code de l'application n'est pas modifié.
- **Tests d'intégration (30, marqueur `integration`)** : ils vérifient le comportement sur le vrai catalogue de 122 668 livres et sur les vrais artefacts M3 (recommandations, équivalence, explications). Prérequis : `backend/data/books.db` et les artefacts M3 (`models/m3_engine/`, ou le dossier indiqué par la variable `M3_ENGINE_DIR`). Si ces fichiers sont absents, ces tests sont **ignorés avec un message explicite** ; s'ils sont présents, ils s'exécutent et tout échec est un vrai échec.
- Résultat sans données : 107 réussis, 30 ignorés. Résultat avec les données : 137 réussis, 0 échec (vérifié le 28/11/2026).

## Limites

- Catalogue Book-Crossing ancien : ni résumé ni année de publication.
- Une partie des livres n'a pas de couverture fiable ; une couverture de remplacement est alors affichée.
- Les suggestions reflètent les goûts d'un échantillon de lecteurs et peuvent reproduire des biais de popularité.
- Profil local : pas de synchronisation entre appareils.
- Le premier appel de recommandations après un démarrage à froid est lent sur un CPU très limité.

## Sources et attribution

- Jeu de données Book-Crossing : C.-N. Ziegler, S. M. McNee, J. A. Konstan, G. Lausen, « Improving Recommendation Lists Through Topic Diversification », WWW 2005. Les conditions d'usage et de redistribution des données ne sont pas confirmées : voir [`docs/LICENSES_AND_DATA.md`](docs/LICENSES_AND_DATA.md).
- Références méthodologiques :
  - B. Sarwar, G. Karypis, J. Konstan, J. Riedl, « Item-based Collaborative Filtering Recommendation Algorithms », WWW 2001 (filtrage collaboratif item-item, M2).
  - G. V. Cormack, C. L. A. Clarke, S. Büttcher, « Reciprocal Rank Fusion outperforms Condorcet and individual Rank Learning Methods », SIGIR 2009 (fusion RRF, M3).
- Couvertures : Open Library et Google Books, via leurs API ; aucune image n'est stockée ni redistribuée par ce dépôt. Les captures d'écran de `docs/screenshots/` peuvent montrer des couvertures chargées depuis ces services.

## Licence

Aucune licence n'a encore été choisie pour le code : tous droits réservés par défaut, en attendant la décision de l'auteur.
