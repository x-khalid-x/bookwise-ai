# Architecture

## Vue d'ensemble

```mermaid
flowchart LR
  B[Navigateur<br/>React + TypeScript] -->|/api| A[FastAPI :8000]
  A --> C[(books.db<br/>lecture seule)]
  A --> V[(covers.db<br/>cache couvertures)]
  A --> U[(app.db<br/>profils, favoris, notes, statuts)]
  A --> M[Artefacts M3<br/>lecture seule]
  A -.-> OL[Open Library]
  A -.-> GB[Google Books]
```

## Backend (`backend/app`)

| Couche | Fichiers | Rôle |
|---|---|---|
| Routes | `api/routes/books.py`, `discovery.py`, `profiles.py`, `recommendations.py`, `covers.py` | HTTP, validation, codes d'erreur |
| Schémas | `schemas/*.py` | Contrats Pydantic |
| Services | `catalog_service.py` | Catalogue SQLite en lecture seule (FTS5, tri, filtre auteur) |
| | `recommendation_service.py` | Chargement unique de M3 (`lru_cache`), appel du moteur |
| | `discovery_service.py` | Populaires, livres similaires, recommandations de contenu, explications |
| | `user_service.py` | `app.db` : profils, favoris, notes, étagère de lecture |
| | `cover_service.py`, `isbn_utils.py` | Résolution et cache des couvertures (voir `docs/covers.md`) |
| Transverse | `main.py` | CORS configurable, journal structuré JSON, erreurs 500 sans détail, préchargement de M3 en arrière-plan |

### Bases de données

- `books.db` : jamais modifiée (ouverte en `mode=ro`).
- `covers.db` : cache additif, sauvegardes dans `results/cover_audit/backups/`.
- `app.db` : créée à la demande, schéma additif, clés étrangères avec
  suppression en cascade (effacement complet d'un profil).

Aucune de ces bases n'est versionnée (`*.db` dans `.gitignore`).

#### Schéma du catalogue `books.db`

```sql
CREATE TABLE books (
    isbn TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    publisher TEXT NOT NULL,
    cover_url TEXT NOT NULL,
    cover_large_url TEXT NOT NULL
);
CREATE VIRTUAL TABLE books_fts USING fts5(
    title, author,
    content='books', content_rowid='rowid',
    tokenize='unicode61 remove_diacritics 2'
);
```

La base contient 122 668 livres. Le dépôt ne fournit pas de script qui la reconstruit ; `backend/tests/conftest.py` crée un catalogue synthétique de même schéma pour les tests autonomes.

### Recommandations : trois niveaux

1. Profil lié à un utilisateur connu de M3 (utilisé pour la démonstration
   technique, route de développement `/dev/demo`) : moteur M3 réel.
2. Profil avec favoris, notes (≥ 4) ou préférences : similarité de contenu
   sur la matrice TF-IDF de M1 (hors M3).
3. Sinon : classement de popularité M0.

Chaque élément renvoyé porte une explication (`text` en langage naturel,
`details` techniques réservés aux outils de développement).

## Frontend (`frontend/src`)

- `pages/` : Accueil, Explorer, Fiche livre, Pour vous, Ma bibliothèque,
  Mon profil, À propos (et `DevDemoPage`, présent uniquement en développement).
- `context/ProfileProvider.tsx` : profil local (identifiant aléatoire dans
  `localStorage`), bibliothèque, favoris, notes, statuts ; le profil n'est
  créé qu'à la première action.
- `services/api.ts` : client HTTP ; les erreurs sont traduites en messages
  lisibles, le détail technique reste dans `ApiError.detail`.
- `components/books/` : `BookCard` (couvertures avec repli), `FavoriteButton`,
  `StarRating`, `StatusSelect`, `ExplanationNote`.

## Flux d'une suggestion

```mermaid
sequenceDiagram
  participant UI as Page « Pour vous »
  participant API as FastAPI
  participant D as discovery_service
  UI->>API: GET /api/profiles/{id}/recommendations
  API->>D: favoris, notes, préférences
  D-->>API: livres + raisons (langage naturel)
  API-->>UI: items hydratés avec le catalogue
```
