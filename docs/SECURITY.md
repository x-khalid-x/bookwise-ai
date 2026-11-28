# Sécurité

Audit proportionné à une application universitaire (2026-11-26), complété le 2026-11-28 pour l'exposition publique.

## Mesures en place

| Sujet | Mesure |
|---|---|
| Secrets | Clé Google Books lue uniquement par variable d'environnement côté backend ; tâche planifiée avec clé chiffrée DPAPI hors dépôt ; `.env` ignoré, `.env.example` fictif. Recherche du préfixe caractéristique des clés Google dans les fichiers du dépôt et dans tout l'historique Git : aucune clé. |
| Injection SQL | Requêtes paramétrées partout ; tri limité à une liste blanche ; recherche FTS5 normalisée ; caractères `%` et `_` échappés dans le filtre auteur. |
| XSS | React échappe le contenu ; aucun `dangerouslySetInnerHTML`. |
| SSRF (couvertures) | Seuls les hôtes `books.google.com` et `covers.openlibrary.org` en https ; délais de 5 s ; 4 requêtes simultanées maximum ; images vides rejetées. |
| CORS | Origines explicites (`CORS_ORIGINS`), méthodes et en-têtes limités. |
| Erreurs | Toute exception non prévue renvoie `{"detail": "Internal server error"}` ; le détail va au journal serveur, sans corps de requête ni secret. L'interface traduit les erreurs en messages lisibles. |
| Données utilisateur | `app.db` séparée ; identifiant de profil aléatoire (128 bits) ; isolation par profil ; effacement complet et immédiat (suppression en cascade). Aucune donnée personnelle collectée (pas d'e-mail, pas de compte). |
| Bases de référence | `books.db` ouverte en lecture seule ; artefacts M3 jamais écrits. |
| Entrées | Pydantic : longueurs, bornes (`top_k`, `rating` 1–5, statuts énumérés, 10 préférences maximum). |

## Mode public (2026-11-28)

Ces protections (`backend/app/security.py`, `backend/app/concurrency.py`) sont pilotées par des variables d'environnement et **désactivées par défaut en local** : `BOOKWISE_ENV=production` (routes techniques, en-têtes), `RATE_LIMIT_PER_MIN` et `RATE_LIMIT_EXPENSIVE_PER_MIN`, `HEAVY_CONCURRENCY`, `HEAVY_QUEUE_MAX`, `HEAVY_TIMEOUT_S`, `MAX_BODY_BYTES`, `TRUST_PROXY`. Les valeurs ci-dessous sont celles de l'image de production.

| Sujet | Mesure |
|---|---|
| Routes techniques | `/docs`, `/redoc` et `/openapi.json` renvoient 404 ; les routes d'accès aux utilisateurs du jeu de données sont fermées |
| En-têtes | `X-Content-Type-Options` et `Referrer-Policy` en permanence ; en production, `X-Frame-Options: DENY`, `Permissions-Policy` et, sur les pages HTML, une `Content-Security-Policy` stricte |
| Fichiers statiques | un fichier inexistant renvoie 404 (et non la page de l'application) ; traversée de chemin refusée |
| Débit | limitation par minute et par adresse IP : 300 requêtes (120 pour les routes coûteuses : couvertures, similaires, recommandations par profil) ; réponse 429 au-delà |
| Concurrence | 2 opérations lourdes simultanées, file d'attente de 8, délai de 90 s, réponse 503 à saturation |
| Corps de requête | limité à 256 Ko par défaut (réponse 413) ; réponse 411 pour un corps en transfert fragmenté sans longueur |
| Conteneur | utilisateur non-root ; aucune clé ni donnée utilisateur côté serveur (profils dans le navigateur) |

Ces mesures sont couvertes par `backend/tests/test_public_mode.py` et `backend/tests/test_concurrency_gate.py`.

## Risques résiduels

- La clé Google Books ne doit jamais être versionnée ; une clé exposée en dehors du dépôt doit être révoquée et remplacée.
- En mode serveur, l'identifiant de profil sert de jeton : quiconque le connaît accède au profil (acceptable pour un profil local sans donnée sensible ; à remplacer par une authentification si ce mode devenait public). Le mode cloud ne conserve aucun profil côté serveur.
- HTTPS n'est pas géré par l'application : il est fourni par l'hébergeur.
- Dépendances : `npm audit` (complet et production) ne signale aucune vulnérabilité et `pip-audit` n'en signale aucune sur les 24 paquets Python de l'image de déploiement (2026-11-28). Les audits ne sont pas rejoués automatiquement.
- Les tests de sécurité ciblent l'application ; aucun test d'intrusion externe n'a été réalisé.

## Vérifications du 2026-11-26 (tests automatisés `backend/tests/test_security.py`)

- Injection : 8 charges SQL/FTS5 hostiles sur `q`, `author` et les chemins
  ISBN : aucune erreur, table intacte.
- Isolation : un profil ne lit, ne modifie ni ne supprime les données d'un autre ;
  identifiants invalides, traversés ou devinés : 404/422.
- Texte hostile (`<script>`, `onerror`) : stocké comme texte, servi en JSON ;
  React l'échappe à l'affichage.
- Corps inattendus (`{"admin": true}`), méthodes interdites : 422/405.
- SSRF : 6 URL refusées (hôte inconnu, IP locale, métadonnées cloud, `file:`,
  astuce `user@hôte`) ; une URL `http` d'un hôte autorisé est remontée en https.
- Aucune fuite de chemin, SQL ou trace dans les corps d'erreur.
- `/dev/demo` : page 404 dans le build de production (vérifié dans Chrome sur
  `vite preview`), code absent du bundle.
- Effacement : testé dans Chrome avec un profil de test dédié (annulation
  conserve les données, confirmation supprime : API 404, stockage local vidé).
