# Pipeline Machine Learning

Ce document regroupe les informations scientifiques retirées de l'interface
publique. Sources : notebooks `01` à `05` (voir `notebooks/README.md`), `results/` (fichiers agrégés publiés : `final_models_comparison.csv`, `m3_frozen_config.json`) et `models/m3_engine/` (non publié).

## Données

Book-Crossing (BX-Books, BX-Book-Ratings, BX-Users). Notes de 1 à 10 =
explicites ; 0 = interaction implicite (non interprétée comme négative).
Séparation Train / Validation / Test dans `data/processed/ratings_*.csv`.
Catalogue applicatif : 122 668 livres (`backend/data/books.db`).

## Modèles

| Modèle | Principe |
|---|---|
| M0 | Popularité combinée (classement `m0_ranked_isbns.npy`), repli |
| M1 | TF-IDF sur titre, auteur, éditeur ; profil utilisateur ; similarité cosinus ; matrice 271 379 × 60 000 normalisée L2 |
| M2 | Item-item : cosinus × n/(n+λ) avec λ = 5 et au moins 3 utilisateurs communs, sans matrice dense livres × livres |
| M3 | Reciprocal Rank Fusion de M1 et M2 : k = 60, poids 1/1, 100 candidats par moteur ; exclusion des ISBN et œuvres vus ; une édition par œuvre ; repli M0 |

Configuration gelée : `results/m3_frozen_config.json` (SHA-256
`0639c029…99ac`).

## Résultats vérifiés (`results/final_models_comparison.csv`)

11 409 utilisateurs, K = 10. Chaque utilisateur a une cible : `hits / utilisateurs` est égal au Recall@10. NDCG@10 pondère la position de la cible dans les 10 premières recommandations.

Les quatre premières lignes sont des résultats de **validation** ; la dernière est le résultat de **test** de la configuration M3 gelée (`results/m3_frozen_config.json`), choisie sur la validation avant d'être évaluée une seule fois sur le test.

| Modèle | Jeu | Hits | Recall@10 | NDCG@10 |
|---|---|---|---|---|
| M0 | Validation | 177 | 0,0155 | 0,0084 |
| M1 | Validation | 521 | 0,0457 | 0,0250 |
| M2 | Validation | 459 | 0,0402 | 0,0253 |
| M3 | Validation | 582 | 0,0510 | 0,0307 |
| M3 gelé | Test | 595 | 0,0522 | 0,0309 |

Latence M1 mesurée : moyenne 68,9 ms, p95 137,2 ms
(`m1_validation_balanced_summary.json`, fichier non publié).

**Non disponibles** : Precision@K, MAP@K, coverage, diversité, nouveauté. Les
fichiers de résultats contiennent hit et NDCG par utilisateur, pas les listes
recommandées : ces métriques exigeraient de relancer l'évaluation, ce qui n'a
pas été fait (aucun résultat inventé).

## Intégration applicative

- M3 est chargé une fois par processus (≈ 11 s, préchargé au démarrage de
  l'API) ; une recommandation prend ≈ 0,4 à 1,0 s.
- Utilisateurs inconnus : M3 les refuse (404). Cold start : stratégie de
  contenu hors M3 (similarité cosinus entre un profil construit à partir des
  favoris/notes ≥ 4/préférences et la matrice de M1, exclusion des livres
  déjà connus, dédoublonnage par œuvre), puis M0.
- Livres similaires : cosinus entre la ligne du livre et la matrice de M1.

## Explicabilité

Exactement ce qui est calculé :

| Origine | Information réelle | Texte affiché |
|---|---|---|
| M3, `source = M1` | rang M1 | « Dans le même univers que vos lectures précédentes. » |
| M3, `source = M2` | rang M2 | « Apprécié par des lecteurs ayant des goûts similaires. » |
| M3, `M1+M2` | rangs M1 et M2 | combinaison des deux phrases |
| M3, repli M0 | rang M0 | « Populaire auprès des lecteurs. » |
| Contenu | livre source le plus proche, cosinus | « Parce que vous avez aimé « X » » |
| Populaires | rang M0 | « Populaire auprès des lecteurs. » |

Le champ `details` de l'API conserve rangs et cosinus ; ils ne sont jamais
affichés ni convertis en pourcentage de compatibilité.

## Limites scientifiques

- Valeurs de rappel faibles en absolu (données très creuses).
- M3 limité à son jeu d'entraînement ; la stratégie de contenu n'a pas été
  évaluée hors ligne.
- Biais de popularité hérités des données de 2004.
- Absence de protocole d'évaluation de la stratégie de contenu et des
  explications auprès d'utilisateurs.

## Association d'un profil à M3 et personnalisation des nouveaux lecteurs

Validé le 2026-11-26 par `backend/tests/test_m3_integration.py` (10 tests).

**Association.** Un profil applicatif peut être lié à un utilisateur connu de M3
(`PATCH /api/profiles/{id}` avec `m3_user_id`, refusé en 422 si l'identifiant
est inconnu ; page de développement `/dev/demo`). L'interface publique ne
propose pas cette liaison : un lecteur réel n'a pas d'historique Book-Crossing.
Un profil lié renvoie **exactement** la sortie de M3 (même ISBN, même ordre
que l'appel direct au moteur) et jamais un livre déjà lu par cet utilisateur.

**Trois sources distinctes, toujours séparées** (champ `strategy`) :
`m3` (profil lié), `content` (favoris, notes ≥ 4 ou préférences), `popular`
(rien d'exprimé). Un profil qui passe de l'une à l'autre change bien de
source (testé).

**Influence des interactions.**

| Stratégie | Favoris / notes / préférences |
|---|---|
| `content` | Influencent les résultats : des favoris différents donnent des listes différentes ; une note de 1 ou 2 n'a aucun effet ; une note de 4 ou 5 en a un ; des préférences seules suffisent |
| `m3` | **Aucun effet** : M3 est figé sur l'historique d'entraînement (limite documentée, testée) |
| `popular` | Aucun effet |

**Exactitude des explications** (testée) : rangs et source de M3 repris du
moteur (`rank_m1` absent si la source est M2, etc.) ; pour la stratégie de
contenu, le livre source cité est bien un favori et le cosinus enregistré est
égal à celui recalculé à partir de la matrice (tolérance 10⁻³) ; le rang de
popularité est celui du classement M0.

**Limites de la personnalisation des nouveaux lecteurs.**

- Le profil est une moyenne pondérée de vecteurs de livres : avec un seul
  favori très « groupé » (ex. un tome de Harry Potter), les 10 premiers
  résultats restent dans ce groupe ; l'ajout d'un livre d'un autre genre
  modifie la liste élargie (top 50) mais pas forcément le top 10.
- La similarité ne porte que sur le titre, l'auteur et l'éditeur : aucune
  notion de genre, de thème ou de style ; deux livres sans mot commun sont
  jugés étrangers.
- Pas d'apprentissage collaboratif pour les nouveaux lecteurs : leurs
  interactions ne rejoignent pas la matrice de M2.
- La stratégie n'a pas été évaluée hors ligne (pas de Recall@K disponible).
- Le catalogue de suggestions est limité aux livres présents dans la matrice
  de M1 (122 668 livres éligibles).
