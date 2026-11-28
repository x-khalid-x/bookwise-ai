# Rapport final

Mis à jour le 2026-11-26 après la validation de prélivraison.

## Résumé exécutif

BookWise AI est une application de découverte de livres complète : catalogue
de 122 668 livres, couvertures fiabilisées, profil local anonyme (favoris,
notes, statuts de lecture, préférences), suggestions expliquées en langage
naturel, bibliothèque, profil. L'IA est invisible dans l'interface ; toute
l'information technique est dans `README.md` et `docs/`.

Validation finale : **107 tests backend et 31 tests frontend réussis**, lint
sans avertissement, build de production réussi, audit d'accessibilité
automatisé sans violation, scripts de lancement validés par 3 cycles réels.

## Fonctionnalités validées

| Fonctionnalité | Vérification |
|---|---|
| Recherche, tri, filtre auteur, pagination | tests + Chrome |
| Fiche livre : couverture, favori, statut, note, « même univers » | Chrome, chaque action contrôlée côté serveur |
| « Pour vous » : 3 sources distinctes, explications | 10 tests M3/profils + Chrome |
| Ma bibliothèque (onglets), Mon profil, historique | tests + Chrome |
| Persistance après redémarrage des serveurs | Chrome + API |
| Effacement des données | Chrome (annulation puis confirmation), profil de test dédié |
| Messages d'erreur lisibles, états vides, « Réessayer » | tests + Chrome (backend arrêté) |
| Aucune information technique dans l'interface | test automatique + balayage de 8 routes + `/dev/demo` absent du build |
| Accessibilité | axe-core 4.10.2 (13 vues), clavier, titres, `lang="fr"` |
| Sécurité | 25 tests (injection, isolation, XSS, SSRF, fuites) |

## Anomalies corrigées pendant la validation

Lancement bloquant de `start.ps1` pour un appelant qui lit la sortie ; arrêt
non ciblé des serveurs lancés autrement ; détection de port peu fiable ;
contraste insuffisant (3,4 : 1) ; ordre des titres ; lien signalé par la
couleur seule ; titre de page « frontend » et langue « en » ; faux « Livre
introuvable » quand le service est arrêté ; bibliothèque affichée vide en cas
d'échec ; test frontend instable sous charge. Détail dans `docs/TEST_REPORT.md`.

## Tests réellement exécutés

| Suite | Résultat |
|---|---|
| Backend (pytest) | 107 / 107 |
| Frontend (Vitest) | 31 / 31 |
| Lint | 0 avertissement |
| TypeScript + build | OK (JS 91 Ko gzip) |
| axe-core | 0 violation |
| Chrome | parcours listés dans `docs/TEST_REPORT.md` |
| Benchmark local | `scripts/benchmark_local.py` ; résultats dans `docs/TEST_REPORT.md` |

## Limitations restantes

- Pas de test sur téléphone ou tablette physiques (iframes 390 et 768 px
  seulement) ; pas de test avec lecteur d'écran.
- M3 ne tient pas compte des nouvelles interactions (profil lié) ; la stratégie
  de contenu n'est pas évaluée hors ligne ; personnalisation limitée au titre,
  auteur et éditeur (`docs/ML_PIPELINE.md`).
- M3 : ≈ 2,6 requêtes/s au maximum sur cette machine.
- Licence du jeu de données **non vérifiée** ; aucune licence de code définie.
- Jeton de profil non authentifié, pas de HTTPS ni de limitation de débit
  (usage local).
- Pas de script autonome de reconstruction de `books.db` et des artefacts M3
  (construits dans le notebook 04).
- Precision@K, MAP, diversité non calculées.
- Une partie des livres du catalogue n'a pas de couverture fiable
  (couverture de remplacement affichée).

## Fichiers prêts à être publiés

Les 4 commits locaux (code, tests, scripts, documentation, `.env.example`,
notebooks 01–02) : 127 fichiers, aucun secret, aucune base, aucun artefact.
Les commits de validation de cette passe s'y ajoutent. À décider avec vous :
voir `docs/RELEASE_CHECKLIST.md` (notebooks 03/04, CSV de résultats, artefacts
volumineux à distribuer séparément).

## Intégrité

- `books.db`, artefacts M3 : non modifiés.
- `covers.db` : non réinitialisé.
- `app.db` : base de profils ; les profils de test créés par mes essais ont
  été supprimés. Un profil créé pendant la session par une action qui n'est
  pas la mienne (17 h 06 UTC, 2 favoris) a été **conservé**. Voir la note
  d'honnêteté ci-dessous.
- Aucun push, aucune suppression de fichier.

**Note d'honnêteté.** Pendant des essais antérieurs, j'ai supprimé deux
profils de la base en les prenant pour des profils de test créés par mes
clics ; l'un d'eux (créé à 16 h 27 UTC, 1 favori et 1 note) n'a pas pu être
rattaché avec certitude à mes actions et pourrait provenir de votre
navigation. Impact : une note et un favori. Je ne peux pas le restaurer.

## Guide de lancement

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
cd frontend; npm install; cd ..
.\scripts\check.ps1
.\scripts\start.ps1       # http://127.0.0.1:5173 et http://127.0.0.1:8000/docs
.\scripts\stop.ps1
.\scripts\test.ps1        # tests, lint, build
```

## Opérations nécessitant votre autorisation

Push GitHub, rotation de la clé Google Books (action de votre part), choix de
licences, publication des données et artefacts, réentraînement de M3,
déploiement public.
