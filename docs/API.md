# API

Documentation interactive : `/docs` (Swagger) et `/openapi.json`.
Les erreurs renvoient `{"detail": "..."}` ; les erreurs internes renvoient
toujours `{"detail": "Internal server error"}`.

## Catalogue

| Méthode | Route | Description |
|---|---|---|
| GET | `/api/books?page&page_size&q&sort&author` | Liste/recherche. `page_size` ≤ 100, `sort` = `relevance` \| `title` \| `author`, `author` = sous-chaîne |
| GET | `/api/books/{isbn}` | Fiche livre (404 si absent) |
| GET | `/api/books/{isbn}/similar?top_k` | Livres proches (≤ 30), avec explication |
| GET | `/api/covers/{isbn}` | Résolution de couverture (voir `docs/covers.md`) |

## Recommandations

| Méthode | Route | Description |
|---|---|---|
| GET | `/api/recommendations/popular?top_k&offset` | Livres populaires |
| GET | `/api/recommendations/{user_id}?top_k` | Moteur M3 pour un utilisateur connu (404 sinon) |

## Profils (local, anonyme)

L'identifiant (32 caractères hexadécimaux) est généré par le serveur.

| Méthode | Route | Description |
|---|---|---|
| POST | `/api/profiles` | Crée un profil (201) |
| GET / PATCH / DELETE | `/api/profiles/{id}` | Lecture, mise à jour (`display_name`, `m3_user_id`), effacement complet (204) |
| PUT | `/api/profiles/{id}/preferences` | `authors`, `keywords` (≤ 10 chacun) |
| GET | `/api/profiles/{id}/library` | Favoris, notes, statuts |
| PUT / DELETE | `/api/profiles/{id}/favorites/{isbn}` | 204 |
| PUT / DELETE | `/api/profiles/{id}/ratings/{isbn}` | corps `{"rating": 1..5}` |
| PUT / DELETE | `/api/profiles/{id}/shelf/{isbn}` | corps `{"status": "to_read"\|"reading"\|"finished"}` |
| GET | `/api/profiles/{id}/recommendations?top_k` | Suggestions du profil |

Exemple de réponse de suggestions :

```json
{
  "strategy": "content",
  "strategy_label": "Choisi pour vous",
  "note": "Des suggestions inspirées de vos favoris…",
  "items": [{
    "isbn": "0439136350", "title": "…", "author": "…", "publisher": "…",
    "score": 0.81,
    "explanation": {
      "kind": "content_similarity", "exact": true,
      "text": "Parce que vous avez aimé « … ».",
      "method": "M1-TFIDF (profil, hors M3)",
      "details": {"closest_seed_isbn": "…", "cosine_to_seed": 0.83}
    }
  }]
}
```

`strategy` ∈ `m3` \| `content` \| `popular`. `score` et `details` sont réservés
aux outils de développement : l'interface n'affiche que `explanation.text`.
