# Bilan du projet

État au 2026-11-28.

## Résumé

BookWise AI est une application de découverte de livres : catalogue de 122 668 livres, couvertures vérifiées, profil local anonyme (favoris, notes, statuts de lecture, préférences), suggestions expliquées en langage naturel, bibliothèque personnelle. L'interface ne montre aucun vocabulaire technique ; l'information scientifique est dans `README.md` et `docs/`.

La démonstration en ligne est décrite dans `docs/DEPLOYMENT.md`.

## Fonctionnalités vérifiées

| Fonctionnalité | Vérification |
|---|---|
| Recherche, tri, filtre auteur, pagination | tests automatisés et navigateur |
| Fiche livre : couverture, favori, statut, note, livres du même univers | navigateur, chaque action contrôlée côté serveur |
| « Pour vous » : sources distinctes et explications | tests M3 et profils, navigateur |
| Bibliothèque (onglets), profil, historique | tests et navigateur |
| Persistance après redémarrage | navigateur et API |
| Effacement des données | navigateur (annulation puis confirmation), profil de test dédié |
| Messages d'erreur lisibles, états vides, bouton « Réessayer » | tests et navigateur (backend arrêté) |
| Aucune information technique dans l'interface | test automatique et balayage de 8 routes |
| Accessibilité | axe-core 4.10.2 (13 vues), clavier, titres, `lang="fr"` |
| Sécurité | 25 tests (injection, isolation, XSS, SSRF, fuites d'erreur) et tests du mode public |

## Tests

| Suite | Résultat |
|---|---|
| Backend (pytest) | 137 réussis avec les données (107 autonomes + 30 d'intégration) ; sans données : 107 réussis, 30 ignorés avec raison explicite |
| Frontend (Vitest) | 38 réussis |
| Lint (oxlint) | 0 erreur |
| TypeScript et build de production | réussis |
| axe-core | 0 violation |

Détail et mesures de performance : `docs/TEST_REPORT.md`.

## Limites

- Pas de test sur téléphone ou tablette physiques (zones d'affichage de 390 et 768 px simulées) ; pas de test avec lecteur d'écran.
- M3 ne tient pas compte des nouvelles interactions d'un profil lié ; la stratégie de contenu appliquée aux nouveaux lecteurs n'est pas évaluée hors ligne ; la personnalisation repose sur le titre, l'auteur et l'éditeur (`docs/ML_PIPELINE.md`).
- M3 : environ 2,6 requêtes par seconde au maximum sur la machine de développement ; une limitation de concurrence protège le service public.
- Droits de redistribution du jeu de données et des artefacts dérivés non établis ; aucune licence n'est définie pour le code (`docs/LICENSES_AND_DATA.md`).
- Profil non authentifié : en mode serveur, un jeton aléatoire local ; en mode cloud, stockage dans le navigateur.
- Pas de script autonome de reconstruction de `books.db` ; le moteur M3 est exporté par le notebook `05` (`notebooks/README.md`).
- Precision@K, MAP@K, couverture et diversité non calculées.
- Une partie des livres du catalogue n'a pas de couverture fiable : une couverture de remplacement est affichée.

## Guide de lancement local

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
cd frontend; npm install; cd ..
.\scripts\check.ps1
.\scripts\start.ps1       # http://127.0.0.1:5173 et http://127.0.0.1:8000/docs
.\scripts\stop.ps1
.\scripts\test.ps1        # tests, lint, build
```
