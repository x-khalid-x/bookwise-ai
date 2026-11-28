# Checklist de publication GitHub

État au 2026-11-26. **Rien n'a été poussé.** Les décisions marquées 👤
demandent votre accord.

## 1. Déjà versionné (4 commits locaux)

`backend/` (code et tests), `frontend/` (code, tests, `package-lock.json`),
`scripts/`, `docs/`, `README.md`, `requirements.txt`, `.env.example`,
`.gitignore`, notebooks 01 et 02. 127 fichiers, le plus gros : 200 Ko.
Aucune base, aucun artefact, aucun journal, aucun secret.

## 2. À versionner (proposé) 👤

| Fichier | Raison | Taille |
|---|---|---|
| `notebooks/03_models.ipynb`, `notebooks/04_collaborative_filtering.ipynb` | Travail scientifique du projet (modèles, M3, construction du catalogue) ; aucune clé détectée | 0,27 Mo et 2 Mo |
| `results/*.csv`, `results/m3_frozen_config.json`, `results/m1_validation_balanced_summary.json` | Résultats cités par la documentation ; petits | ≈ 6 Mo au total |
| `results/cover_audit/*.csv`, `*.txt` | Traçabilité des revues de couvertures | < 1 Mo |

Avant de les ajouter : vérifier la licence du jeu de données (section 5), car
`results/*validation*.csv` contiennent des identifiants d'utilisateurs
Book-Crossing et des ISBN.

## 3. À ne pas versionner (déjà ignoré)

- `*.db` : `books.db`, `covers.db`, `app.db`, sauvegardes (`results/cover_audit/backups/`, 70 Mo) ;
- `models/` (≈ 410 Mo), `data/` (≈ 196 Mo), `*.pkl`, `*.joblib` ;
- `.env`, `.run/`, `*.log`, `*.bak`, `*.tmp`, `.venv/`, `node_modules/`, `.snapshots/`.

Ajouter à `.gitignore` si vous l'acceptez : `*.pid`
(fichier résiduel `results/cover_audit/*.pid`).

## 4. À distribuer séparément 👤

GitHub refuse les fichiers de plus de 100 Mo (`models/m3_engine/m1_work_keys.npy`
fait ≈ 300 Mo) :

| Élément | Taille | Option |
|---|---|---|
| Artefacts M3 (`models/m3_engine/`) | ≈ 400 Mo | release GitHub (en archive), Git LFS, ou dépôt de données (Zenodo) |
| `backend/data/books.db` | 38 Mo | idem, ou script de reconstruction (voir ci-dessous) |
| Jeu de données brut | 120 Mo | ne pas redistribuer : renvoyer vers la source |

**Reproductibilité** : le catalogue `books.db` et les artefacts M3 sont
construits dans les cellules du notebook `04_collaborative_filtering.ipynb` ;
il n'existe pas de script autonome de reconstruction. Une installation à
partir d'un clone vierge exige donc de fournir ces fichiers. `scripts/check.ps1`
signale précisément ceux qui manquent.

## 5. Licences à vérifier 👤

| Élément | État |
|---|---|
| Jeu de données Book-Crossing | **Non vérifié** : la page de la source n'a pas pu être consultée (connexion refusée lors de la vérification). À lire avant de publier les données, `books.db`, les artefacts M3 ou les CSV de validation. |
| Open Library | Couvertures en lien direct ; consulter les conditions d'Open Library. |
| Google Books | Images liées à distance uniquement, jamais stockées (conditions respectées au mieux de notre lecture) ; la clé API ne doit jamais être publiée. |
| Code du projet | **Aucune licence définie** : à choisir (par ex. MIT) si le dépôt est public. |

## 6. Fichiers particuliers

- `app/main.py` : vide (0 octet), supprimé par vous ; Streamlit historique remplacé
  par `backend` + `frontend`. Valider la suppression par un commit 👤.
- `app/books_visual_catalog.csv` (26 Mo) : provenance Streamlit ; non utilisé par l'application
  actuelle. Recommandation : ne pas versionner.
- `archives/bookwise_streamlit_legacy.zip` (12 Ko) : petit ; versionnable si vous voulez conserver l'ancien prototype.
- Fichiers `.bak`, `*_before_*.py.bak` : ignorés ; peuvent être supprimés par vous quand vous le souhaitez.
- `requirements.txt` contient encore `streamlit` et `jupyterlab` (héritage) : conservés
  car les notebooks en dépendent.

## 6 bis. Cloud (voir `docs/CLOUD_HOSTING.md`)

- `Dockerfile`, `.dockerignore`, `render.yaml`, `requirements-deploy.txt`,
  `scripts/package_cloud_data.ps1`, `scripts/build_compact_m3.py` : versionnables
  (aucune donnée).
- `cloud-data/` (archive de 39 Mo, bases, moteur compact) : **ignoré**, local ;
  à ne publier qu'après confirmation des droits.
- Non fait : construction de l'image (moteur Docker non démarré), déploiement.

## 7. Avant le premier push

- [ ] Faire pivoter la clé Google Books (exposée dans une conversation) puis régénérer le fichier chiffré de la tâche planifiée.
- [ ] Choisir une licence pour le code.
- [ ] Vérifier la licence des données.
- [ ] Décider du sort des fichiers de la section 2 et 4.
- [ ] Relire `git status` et `git diff --stat origin/main`.
- [ ] Exécuter `.\scripts\test.ps1` (107 tests backend, 31 frontend).
- [ ] Vérifier qu'aucune donnée personnelle n'est dans `app.db` (non versionnée de toute façon).

## 8. Validé

Voir `docs/TEST_REPORT.md` et `docs/FINAL_PROJECT_REPORT.md`.

## 9. Validation Docker réelle (2026-11-26)

- [x] Image construite sans cache et exécutée à 512 Mo / 0,1 CPU.
- [x] `/docs`, `/redoc`, `/openapi.json` en 404 ; aucun fichier sensible servi.
- [x] Limitation de débit active ; profils et utilisateurs du jeu de données inaccessibles.
- [x] M3 compact identique à l'original (échantillon de 150 utilisateurs).
- [x] Redémarrage du conteneur correct (32 s).
- [ ] Droits Book-Crossing et artefacts dérivés confirmés (bloquant avant toute publication).
- [ ] Accord explicite pour le push GitHub et le déploiement.

## 10. Validation complémentaire (2026-11-26)

- [x] Limitation de concurrence (2 opérations, file de 8, délai 90 s) mesurée.
- [x] Corps volumineux (413), chemins trop longs (404), ressources inexistantes (404).
- [x] Persistance navigateur après redémarrage du conteneur (Chrome).
- [x] Catalogue complet (122 668) ; 137 tests backend, 38 tests frontend, lint, build.
- [x] Conditions Render Free relues (`docs/CLOUD_HOSTING.md`).
- [ ] Licence Book-Crossing : pages sources injoignables ; décision requise (`docs/LICENSES_AND_DATA.md`).
