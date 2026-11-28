# Résolution des couvertures

## Fonctionnement
1. `BookCard` essaie `cover_url`, puis `cover_large_url` (une seule tentative chacune, pas de boucle).
2. Si tout échoue, il appelle **une fois** `GET /api/covers/{isbn}` (promesse mémorisée par ISBN).
3. Le backend (`cover_service.py`) consulte le cache `backend/data/covers.db`, puis :
   Open Library (HEAD sur la couverture ISBN) -> Google Books (ISBN exact + titre similaire >= 0.8).
   Seules les URL https sur `books.google.com` / `covers.openlibrary.org` sont acceptées.
4. Sans couverture réelle : couverture générée, étiquetée « Couverture générée ».

## Cache (`cover_cache`, dans `covers.db`, `books.db` n'est jamais modifiée)
- `FOUND` : valide 90 jours. `NOT_FOUND` : 30 jours. `ERROR` (429, 5xx, timeout, hors-ligne, réponse malformée) : backoff 5 min x 2^n, plafonné à 1 jour. Une erreur n'est jamais mémorisée comme absence.
- Requêtes dédupliquées par ISBN, 4 requêtes simultanées maximum, timeout 5 s.
- **Retour arrière** : supprimer `backend/data/covers.db` (ou `DROP TABLE cover_cache`).

## Récupération par lot
```
python -m scripts.resolve_missing_covers --limit 30 --delay 1.0
```
- Ne traite que les ISBN `MISSING` du CSV d'audit (lu, jamais modifié). `PENDING` et `UNCERTAIN` sont ignorés.
- Reprise : relancer la même commande (les entrées fraîches du cache sont ignorées). Arrêt : Ctrl+C.
- Suivi : table `cover_cache` (`SELECT status, source, COUNT(*) FROM cover_cache GROUP BY 1,2`).
- Clé Google Books optionnelle : variable d'environnement `GOOGLE_BOOKS_API_KEY` (le quota anonyme est vite épuisé).

## Tests
`python -m pytest backend/tests` ; `cd frontend && npm run lint && npm run build`.

## Règle d'éditeur (validation titre + auteur)

Un éditeur inconnu (absent côté catalogue ou côté Google) ne bloque plus une
correspondance stricte : titre identique, auteur seul, langue `en`, pas de
guide. Deux éditeurs connus mais incompatibles restent `pending`
(`publisher_mismatch`). Les autres doutes (sous-titre, co-auteur, langue,
titre non exact) gardent la couverture en attente de revue humaine.
