# Déploiement

Le projet est prévu pour une exécution locale (Windows). Aucun déploiement
public n'a été effectué.

## Prérequis

Python 3.11, Node 20+, Git. Fichiers non versionnés à fournir :

- `backend/data/books.db` (catalogue, 122 668 livres, FTS5) ;
- `models/m3_engine/` (artefacts M3, ≈ 400 Mo) ;
- facultatif : `backend/data/covers.db` (cache ; recréé à la demande).

`.\scripts\check.ps1` vérifie chacun de ces éléments.

## Configuration

Variables d'environnement (voir `.env.example`) :

| Variable | Rôle | Défaut |
|---|---|---|
| `GOOGLE_BOOKS_API_KEY` | Clé Google Books (facultative) | aucune |
| `COVERS_DB_PATH` | Cache des couvertures | `backend/data/covers.db` |
| `APP_DB_PATH` | Données utilisateur | `backend/data/app.db` |
| `CORS_ORIGINS` | Origines autorisées, séparées par des virgules | `http://localhost:5173,http://127.0.0.1:5173` |
| `BOOKWISE_WARMUP` | `0` désactive le préchargement de M3 | `1` |

## Production locale

```powershell
cd frontend; npm run build        # sortie dans frontend\dist
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Servir `frontend/dist` avec un serveur statique et rediriger `/api` vers le
backend (reverse proxy). La page de diagnostic `/dev/demo` n'est pas incluse
dans le build de production.

Ressources : ≈ 0,8 Go de mémoire pour le backend avec M3 chargé ; premier
démarrage ≈ 10 s (préchargement en arrière-plan).

## Avant toute exposition publique (non fait)

HTTPS, authentification des profils, limitation de débit, rotation de la clé
Google, sauvegarde de `app.db`. Voir `docs/SECURITY.md`.

## Docker

Non fourni : les artefacts M3 volumineux et les bases non versionnées
rendraient l'image peu portable ; décision différée.
