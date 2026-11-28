# Rapport de tests

Exécutés le 2026-11-26 sur la machine de développement (Windows 11, Intel
Core i5-8265U 1,6 GHz, 8 cœurs logiques, 15,8 Go de RAM, Chrome piloté par
extension). Commande de référence : `.\scripts\test.ps1` (2 exécutions
consécutives réussies lors de la validation finale).

Mise à jour du 2026-11-28 : ajout des tests du mode public et de la limitation de concurrence, et séparation entre tests autonomes et tests d'intégration (voir la section « Suite autonome et tests d'intégration »).

## Résultats

| Suite | Résultat |
|---|---|
| Backend (pytest) | **137 réussis**, 0 échoué (107 autonomes + 30 d'intégration) |
| Frontend (Vitest + Testing Library) | **38 réussis**, 0 échoué (7 fichiers) |
| Lint frontend (oxlint) | 0 avertissement, 0 erreur |
| TypeScript + build de production | réussi ; JS 294 Ko (91 Ko gzip), CSS 19 Ko |
| `pip check` | « No broken requirements found » |

### Contenu des tests backend (137)

| Fichier | Tests | Sujet |
|---|---|---|
| `test_cover_service.py` | 43 | Couvertures : sources, ISBN, caches, erreurs, validation, décisions humaines |
| `test_discovery_api.py` | 24 | Catalogue, profils, favoris, notes, étagère, populaires, similaires, langage clair |
| `test_m3_integration.py` | 10 | Profil lié à M3 identique à M3, trois stratégies, influence des interactions, exactitude des explications |
| `test_security.py` | 25 | Injections, isolation, limites d'entrée, XSS, SSRF, fuites d'erreur |
| `test_robustness.py` | 5 | Santé, CORS, erreurs 500 neutres, OpenAPI |
| `test_cloud_mode.py` | 14 | Mode cloud : routes sans état, profils serveur désactivés, service du frontend sans masquer l'API ni traversée de chemin |
| `test_public_mode.py` | 12 | Mode public : routes techniques fermées, en-têtes, limitation de débit, corps volumineux, fichiers sensibles |
| `test_concurrency_gate.py` | 4 | Limitation de concurrence : file d'attente, saturation, libération des ressources |

### Tests frontend (38)

`BookCard` (repli des couvertures, ISBN `x`), favoris, notes, statut,
explications, client HTTP (messages lisibles, erreurs réseau, filtres),
fournisseur de profil, pages produit (aucun vocabulaire technique, onglets,
états vides), états d'erreur (livre introuvable ≠ service indisponible,
bibliothèque non déclarée vide en cas d'échec).

## Suite autonome et tests d'intégration

Les tests backend sont répartis en deux ensembles (`backend/tests/conftest.py`) :

| Ensemble | Contenu | Prérequis |
|---|---|---|
| Autonomes (107) | Tous les tests qui ne dépendent pas du contenu réel du catalogue ni de M3. Sans catalogue réel, ils utilisent un catalogue SQLite synthétique de 400 livres fictifs (même schéma FTS5) | aucun |
| Intégration (30, marqueur `integration`) | Comportement sur le catalogue de 122 668 livres et sur les artefacts M3 réels | `backend/data/books.db` et `models/m3_engine/` (ou `M3_ENGINE_DIR`) |

Commandes : `pytest backend/tests -m "not integration"`, `pytest backend/tests -m integration` ou `pytest backend/tests -rs`. Les tests d'intégration sont ignorés avec la raison affichée si les données manquent ; lorsqu'elles sont présentes, ils s'exécutent et tout échec est un échec réel.

Résultats vérifiés le 2026-11-28 : sans données, 107 réussis et 30 ignorés ; avec les données, 137 réussis et 0 échoué.

## Audit dans Chrome (parcours réellement exécutés)

| Parcours | Résultat |
|---|---|
| Explorer : recherche, tri, pagination, aucun résultat, réinitialisation | OK (262 résultats « tolkien », 22 pages ; tri serveur vérifié) |
| Fiche livre : favori, statut, note, retrait de la note, livres du même univers | OK ; chaque action vérifiée côté serveur |
| Profil : prénom, auteurs, thèmes, historique, statistiques | OK |
| Effacement : annulation puis confirmation | OK ; API 404, stockage local vidé, aucune ligne orpheline |
| Persistance après arrêt/redémarrage des serveurs | OK ; favoris, notes, statuts et préférences identiques |
| Services indisponibles (backend arrêté) | Messages lisibles avec bouton « Réessayer » ; **anomalie corrigée** (voir ci-dessous) |
| Balayage de 8 routes | Aucun vocabulaire technique, aucune image cassée |
| Production (`vite preview`) | `/dev/demo` → page 404 |

## Accessibilité

- **axe-core 4.10.2** (WCAG 2.0/2.1 A et AA + bonnes pratiques), chargé dans
  Chrome, sur 8 routes sans profil, puis 5 routes avec un profil de test
  rempli : **0 violation** après corrections.
- Navigation au clavier : 12 tabulations, focus visible (contour de 2,7 px),
  aucun `tabindex` positif, 50 éléments interactifs tous nommés.
- Titres de page distincts par écran, `lang="fr"`.

## Responsive

Zone d'affichage simulée par des iframes de 390 px (smartphone) et 768 px
(tablette) : aucun débordement horizontal sur les 6 pages principales ;
affichage ordinateur contrôlé à 1100–1280 px.
**Aucun test sur un téléphone ou une tablette physique.** Le redimensionnement
de la fenêtre Chrome piloté n'a pas modifié la zone d'affichage.

## Performances (mesures locales)

Conditions : backend uvicorn (1 processus) sur `127.0.0.1`, M3 préchargé,
base SQLite locale, machine ci-dessus, `scripts/benchmark_local.py`
(30 requêtes séquentielles après 3 d'échauffement ; aucun appel externe).

| Endpoint | Médiane (ms) | p95 (ms) | Erreurs |
|---|---|---|---|
| Catalogue page 1 | 15 | 20 | 0 |
| Catalogue page 5000 | 20 | 40 | 0 |
| Recherche « harry potter » | 10 | 16 | 0 |
| Recherche + tri + auteur | 25 | 35 | 0 |
| Fiche livre | 5 | 7 | 0 |
| Livres similaires | 32 | 49 | 0 |
| Populaires | 6 | 7 | 0 |
| M3, utilisateur 99 | 324 | 397 | 0 |
| Suggestions d'un profil lié à M3 | 335 | 469 | 0 |
| Suggestions d'un profil (contenu) | 44 | 71 | 0 |

Requêtes simultanées (un nouveau client HTTP par requête, donc débit
pénalisé par l'ouverture de connexions) :

| Endpoint | Simultanées | Débit (req/s) | Médiane (ms) | p95 (ms) | Erreurs |
|---|---|---|---|---|---|
| Catalogue | 1 / 5 / 10 | 2,2 / 6,7 / 8,4 | 26 / 16 / 25 | 45 / 39 / 60 | 0 |
| Recherche | 1 / 5 / 10 | 2,1 / 6,7 / 8,6 | 21 / 9 / 13 | 38 / 28 / 47 | 0 |
| M3 | 1 / 5 / 10 | 1,2 / 2,3 / 2,6 | 335 / 1466 / 2859 | 444 / 1723 / 3114 | 0 |

**Lecture** : le catalogue et la recherche tiennent 10 requêtes simultanées
sans dégradation sensible ; M3 est limité par le calcul (≈ 2,6 req/s au
plus) : 10 lecteurs demandant M3 au même instant attendent ≈ 3 s. Dans
l'application publique, M3 n'est utilisé que pour un profil lié (démonstration) ;
les lecteurs réels reçoivent la stratégie de contenu (44 ms).

Mémoire du backend après chargement de M3 et la charge : 812 Mo (mémoire de
travail), 1 016 Mo privés. Démarrage complet : ≈ 4 s jusqu'à la réponse de
`/health`, M3 préchargé en arrière-plan (≈ 10 s).

Chargement initial du build de production (vite preview, Chrome) :
DOMContentLoaded 101 ms, load 149 ms, JS 88 Ko transférés, CSS 4 Ko, 1 appel
API. Ces valeurs excluent tout réseau externe (couvertures en lien direct).

## Anomalies trouvées et corrigées pendant cette validation

| Anomalie | Correction |
|---|---|
| `start.ps1` ne rendait pas la main à un appelant qui lit sa sortie (les serveurs héritaient des flux) | Lancement détaché par ShellExecute ; 3 cycles démarrage/arrêt validés |
| `stop.ps1` ne reconnaissait pas les serveurs lancés autrement | Repli par ligne de commande, limité à `uvicorn backend.app.main:app` et au Vite du dossier `frontend` |
| Détection de port via `Get-NetTCPConnection` non fiable ici | Test de connexion TCP |
| Texte atténué sous le seuil de contraste (3,4 à 3,6 : 1) | Couleur assombrie (≥ 5 : 1) |
| Titres de cartes en `h3` sous un `h1` | `h2` |
| Lien du fil d'Ariane signalé par la couleur seule | Souligné |
| Page sans titre significatif (« frontend »), `lang="en"` | Titres par page, `lang="fr"`, description |
| Backend arrêté : « Livre introuvable » affiché à tort | Distinction 404 / service indisponible, bouton « Réessayer » |
| Backend arrêté : bibliothèque présentée comme vide | Message d'erreur dédié |
| Test frontend instable sous charge | Délais asynchrones portés à 5 s |

## Limites

- Pas de test sur appareil physique ; pas de lecteur d'écran ; contrastes
  vérifiés par axe-core (états survolés non couverts).
- Captures d'écran du navigateur piloté peu fiables (expirations) : les
  vérifications reposent surtout sur le DOM, l'API et axe-core ; accueil et
  « Pour vous » vus à l'écran.
- Charge limitée à 10 requêtes simultanées sur un seul processus ; pas de
  test de longue durée.
- Couvertures externes non sollicitées en masse (aucun appel Open Library ou
  Google dans les mesures).
- Licences des données non vérifiées (voir `docs/LICENSES_AND_DATA.md`).
