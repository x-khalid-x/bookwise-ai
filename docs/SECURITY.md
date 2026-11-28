# Sécurité

Audit proportionné à une application locale/universitaire (2026-11-26).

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

## Risques résiduels

- **Rotation de la clé Google Books recommandée** : la clé a été collée en
  clair dans une conversation. Créer une nouvelle clé, révoquer l'ancienne,
  puis régénérer le fichier chiffré `%USERPROFILE%\.bookwise\gbooks.key`.
- L'identifiant de profil sert de jeton : quiconque le connaît accède au
  profil (acceptable pour un profil local sans donnée sensible ; à remplacer
  par une authentification si l'application devenait publique).
- Pas de limitation de débit applicative : à ajouter derrière un reverse proxy
  avant toute exposition publique.
- HTTPS non géré par l'application (à fournir par le déploiement).
- Dépendances : `npm install` ne signale aucune vulnérabilité connue au
  2026-11-26 ; aucun audit automatisé des paquets Python n'a été exécuté.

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
