# Déploiement

Ce document décrit trois situations : l'exécution locale, l'image Docker fournie par ce dépôt et la démonstration en ligne.

## 1. Exécution locale (Windows)

Prérequis : Python 3.11, Node 20+, Git. Fichiers non versionnés à fournir :

- `backend/data/books.db` : catalogue de 122 668 livres (schéma décrit dans `docs/ARCHITECTURE.md`) ;
- `models/m3_engine/` : artefacts du moteur M3 (≈ 400 Mo), ou la version compacte indiquée par `M3_ENGINE_DIR` ;
- facultatif : `backend/data/covers.db` (cache de couvertures, recréé à la demande).

`.\scripts\check.ps1` vérifie chacun de ces éléments. Ce dépôt ne fournit pas de script de reconstruction de `books.db` : le catalogue a été construit dans l'environnement de l'auteur. Les notebooks documentent la construction des modèles et l'export du moteur (voir `notebooks/README.md`).

### Configuration

Variables d'environnement (voir `.env.example`) :

| Variable | Rôle | Défaut |
|---|---|---|
| `GOOGLE_BOOKS_API_KEY` | Clé Google Books (facultative) | aucune |
| `COVERS_DB_PATH` | Cache des couvertures | `backend/data/covers.db` |
| `APP_DB_PATH` | Données utilisateur (mode serveur) | `backend/data/app.db` |
| `CORS_ORIGINS` | Origines autorisées, séparées par des virgules | `http://localhost:5173,http://127.0.0.1:5173` |
| `BOOKWISE_WARMUP` | `0` désactive le préchargement de M3 | `1` |
| `M3_ENGINE_DIR` | Dossier du moteur M3 à utiliser | `models/m3_engine` |

### Production locale

```powershell
cd frontend; npm run build        # sortie dans frontend\dist
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Servir `frontend/dist` avec un serveur statique et rediriger `/api` vers le backend (reverse proxy). Ressources avec le moteur d'origine : ≈ 0,8 Go de mémoire ; premier démarrage ≈ 10 s (préchargement en arrière-plan).

## 2. Image Docker du dépôt (`Dockerfile`)

L'image regroupe l'API, le frontend compilé et le moteur M3 compact. Elle comporte trois étapes :

1. `web` : compilation du frontend avec `VITE_PROFILE_STORAGE=browser` (profils conservés dans le navigateur, aucun état côté serveur) ;
2. `data` : copie du dossier `cloud-data/` ou téléchargement d'une archive (`DATA_URL`) dont l'empreinte est vérifiée (`DATA_SHA256`) ; le build échoue si `books.db` ou `m3_engine_compact/` manquent ;
3. exécution : `python:3.11-slim`, utilisateur non-root, `uvicorn` sur le port `PORT` (10000 par défaut), documentation d'API désactivée, limitation de débit et de concurrence.

**Le dépôt ne contient pas `cloud-data/`** : les droits de redistribution du catalogue et des artefacts dérivés ne sont pas établis (voir `docs/LICENSES_AND_DATA.md`). L'image ne peut donc pas être construite à partir de ce seul dépôt. `scripts/package_cloud_data.ps1` prépare `cloud-data/` à partir des données locales.

## 3. Démonstration en ligne (SnapDeploy)

| Élément | Valeur |
|---|---|
| Adresse | <https://bookwise-ai-4aec4.containers.snapdeploy.app> |
| Hébergeur et offre | SnapDeploy, offre gratuite sans moyen de paiement |
| Ressources | 512 Mo de mémoire, 0,25 vCPU |
| Source | dépôt privé de déploiement, branche `main` ; déploiement manuel (déploiement automatique désactivé) |
| Profils | conservés dans le navigateur de chaque visiteur |
| Clé Google Books | non configurée (les couvertures proviennent d'Open Library et de la graine de cache) |

### Différences entre le `Dockerfile` public et la production

| Point | `Dockerfile` de ce dépôt | Production (SnapDeploy) |
|---|---|---|
| Étapes de build | 3 (`web`, `data`, exécution) | 2 : l'offre gratuite refuse davantage d'étapes ; l'étape `data` est fusionnée dans l'image finale |
| Données | absentes ; fournies par `cloud-data/` ou `DATA_URL` | présentes dans le dépôt privé de déploiement (catalogue, moteur M3 compact, graine du cache de couvertures) |
| Variables | définies par `ENV` dans le `Dockerfile` | mêmes valeurs ; aucune clé ni secret |
| Code applicatif | `backend/` et `frontend/` | identique, aucune modification fonctionnelle |

### Limites de l'hébergement gratuit

- Mise en veille après environ 15 minutes sans visite ; réveil annoncé par l'hébergeur : environ 1 minute (non mesuré).
- 100 heures de conteneur par mois (le temps de veille ne compte pas), 100 requêtes par minute et par adresse IP.
- Disque éphémère : le cache de couvertures est recréé à chaque démarrage à partir de la graine.
- Aucune garantie de disponibilité.

### Mesures réalisées le 2026-11-28 sur l'adresse publique

| Mesure | Valeur |
|---|---|
| `/health` | 200, ≈ 0,6 s |
| Recherche, fiche livre, populaires | ≈ 0,25 à 0,4 s |
| Recommandation personnalisée (stratégie de contenu) | ≈ 1 s |
| Mémoire du conteneur après un parcours complet | ≈ 54 % de 512 Mo |

Render a été envisagé en premier (voir `docs/CLOUD_HOSTING.md`) mais exige un moyen de paiement à la création du service ; il n'a donc pas été retenu.

## 4. Sécurité en mode public

HTTPS fourni par l'hébergeur, en-têtes de sécurité, limitation de débit et de concurrence, routes techniques fermées : voir `docs/SECURITY.md`. Les profils du mode cloud ne quittent pas le navigateur.
