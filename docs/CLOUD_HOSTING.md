# Hébergement cloud gratuit de BookWise AI

Étude du 2026-11-26, à partir des pages officielles des hébergeurs (ce qui n'y figure pas est noté « non stipulé »).

**Mise à jour du 2026-11-28.** Render, retenu par cette étude, a exigé un moyen de paiement à la création du service ; il n'a donc pas été utilisé. La démonstration est hébergée sur SnapDeploy (offre gratuite sans carte) : voir la section « Hébergement réel » en fin de document et `docs/DEPLOYMENT.md`. Les sections 2, 4, 5 et 7 (besoins, optimisations, adaptations, mesures sous contraintes de 512 Mo et 0,1 CPU) restent valables quelle que soit la plateforme ; les sections 1, 3, 6, 8 et « Vérification de Render Free » décrivent l'étude initiale.

## 1. Conclusion

Aucune offre ne remplissait **toutes** les contraintes du projet à la fois (0 DH, sans carte, permanent, catalogue et M3 complets). Le meilleur
compromis (aucune carte stipulée au 2026-11-26, permanent, URL HTTPS stable, catalogue et
M3 complets) est **un service web gratuit Render** hébergeant une image unique
(API + frontend + M3 compact), avec profils conservés dans le navigateur. Il
restait quatre points à trancher (section 6), dont un
**bloquant légal**.

| Contrainte | Render gratuit | Commentaire |
|---|---|---|
| 0 DH, sans abonnement | Oui | formule « Free » permanente (aucune expiration stipulée) |
| Sans carte bancaire | Non stipulé (contredit à l'inscription le 2026-11-28) | la doc ne demande pas de carte ; à confirmer à l'inscription. Sans moyen de paiement, Render **suspend** les services si les quotas sont dépassés, il ne facture pas |
| Pas de facturation automatique | Oui | idem |
| URL HTTPS stable | Oui | `*.onrender.com` |
| Indépendant de la machine de développement | Oui | |
| 24 h/24 | Non | mise en veille après 15 min sans trafic, réveil ≈ 1 min |
| Catalogue complet, M3 inchangé | Oui | mesuré, résultats identiques (section 4) |
| Aucune fonctionnalité retirée | Oui | profils dans le navigateur (section 5) |
| Droits des données | Bloquant | **non confirmés** |

## 2. Besoins réels de BookWise AI (mesurés)

| Ressource | Avant optimisation | Après optimisation |
|---|---|---|
| Artefacts M3 sur disque | 410 Mo | 55 Mo (`models/m3_engine_compact`) |
| Catalogue `books.db` | 38 Mo | 38 Mo |
| Mémoire du moteur chargé | 714 Mo | 204 Mo |
| Mémoire de l'API complète après démarrage | 812 Mo | 236 à 279 Mo |
| Chargement du moteur (machine locale) | 2,3 s | 0,9 s |
| Une recommandation M3 (machine locale) | 78 ms | 48 ms |

Une application qui exigeait ≈ 0,8 Go de mémoire tient désormais dans les
512 Mo des formules gratuites sans carte.

## 3. Comparatif des offres

Légende : **P** gratuit permanent, **C** crédits temporaires, **E** essai.
« Carte » = moyen de paiement demandé à l'inscription.

| Offre | Type | Carte | Ressources | Veille / persistance | Verdict BookWise |
|---|---|---|---|---|---|
| **Render – Web service Free** | P | non stipulé | 512 Mo, 0,1 CPU ; Docker accepté ; 750 h/mois ; 500 min de build/mois | veille à 15 min, réveil ≈ 1 min ; disque éphémère ; « ne pas utiliser pour la production » | Oui **Retenu** (RAM limite, CPU lent) |
| Koyeb – Free | P | **oui** (« pour prévenir la fraude ») | 512 Mo, 0,1 vCPU, 2 Go SSD | veille à 1 h ; pas de volume | Non carte exigée |
| Railway – Free | P (+ essai 5 $ 30 j sans carte) | non | 0,5 Go par service, 1 volume de 0,5 Go ; **1 $ d'usage par mois** | veille 5–10 min ; volume conservé | Limité mémoire à la limite, budget d'1 $/mois insuffisant pour un service permanent |
| Hugging Face Spaces | P (statique seulement) | non stipulé | 16 Go, 2 vCPU | veille ; disque éphémère | Non les Spaces **Docker et Gradio exigent un abonnement payant** (PRO) selon la doc ; seuls les Spaces statiques sont gratuits (frontend seul) |
| Oracle Cloud Always Free | P | **oui** (carte de crédit/débit, prépayée et virtuelle refusées) | 2 OCPU Arm, 12 Go, 200 Go | récupération des instances inactives | Non carte exigée (techniquement le plus puissant) |
| Google Cloud (e2-micro, Cloud Run) | P + essai 300 $ 91 j | **oui** (compte de facturation requis) | 1 Go (e2-micro) | – | Non carte exigée |
| AWS Free plan | C (jusqu'à 200 $, 6 mois) | la plupart des nouveaux comptes : non | selon service | compte fermé à l'expiration | Non temporaire |
| **Azure for Students** | C (100 $, 12 mois, renouvelable chaque année d'études) | non | selon service | abonnement désactivé à l'expiration ; services « toujours gratuits » (App Service 1 h/jour, etc.) insuffisants | Limité temporaire : **sur autorisation uniquement** ; éligibilité via e-mail de l'établissement (pays non précisés sur les pages lues) |
| GitHub Student Developer Pack | partenaires | non | – | – | ➖ ne fournit pas d'hébergement par lui-même sur les pages lues (offres des partenaires non stipulées) ; Codespaces 180 h-cœur/mois ne sert pas à publier |
| Vercel Hobby | P (usage non commercial) | non vérifié | fonctions 2 Go de mémoire, 300 s, bundle Python 500 Mo (selon la doc) | pas de veille mais démarrages à froid | Limité **piste à étudier** (voir 6.4), non testée |
| Cloudflare Workers / Pages | P | – | Workers : 128 Mo, 10 ms de CPU ; Containers : payant | – | Non pour le backend ; Oui Pages pour un frontend statique |
| Cloudflare D1 / R2, Turso | P | D1, R2 : non stipulé ; **Turso : non** | D1 5 Go ; R2 10 Go ; Turso 5 Go | – | ➖ stockage externe facultatif (inutile avec des profils dans le navigateur) |
| Fly.io | E (1 $, 7 j) + plan Free avec carte | **oui** | – | – | Non carte exigée |

Ce que je n'ai pas pu vérifier : l'éligibilité de l'ENSA Fès à Azure for
Students et au Student Pack (aucune liste de pays sur les pages lues) ;
l'absence réelle de carte à l'inscription Render ; les conditions de service de
Render (usage « portfolio » vs « production »).

## 4. Optimisations réalisées et équivalence prouvée

Aucun artefact d'origine n'est modifié. `scripts/build_compact_m3.py` crée un
répertoire dérivé :

- le tableau des clés d'œuvre (285 Mo : chaînes de 276 caractères en largeur
  fixe) devient des identifiants entiers (bijection : l'égalité de deux clés
  est préservée) ;
- les historiques utilisateurs deviennent des tableaux compacts (ensembles
  reconstruits à la demande) ; M1 et M2 ayant des historiques identiques
  (vérifié), ils sont chargés une seule fois ;
- les dictionnaires ISBN → valeur deviennent des tableaux triés ;
- `m3_functions.py` et `m3_service.py` sont copiés **octet pour octet**
  (SHA-256 vérifié) : le calcul n'a pas changé.

Par ailleurs, les titres, auteurs et éditeurs des recommandations viennent de
`books.db` au lieu de `books_catalog.csv` : les deux contiennent exactement les
mêmes valeurs (122 668 livres, 0 différence), mais le CSV coûtait 25 Mo et un
pic de mémoire qui faisait échouer la requête sous 512 Mo.

**Équivalence** (`scripts/verify_compact_m3.py`, `scripts/dump_discovery.py`) :

| Vérification | Résultat |
|---|---|
| M3, 1 522 utilisateurs (1 500 aléatoires, 25 sans profil M1, 25 sans positif M2), top 30 : ISBN, ordre, source, rangs, scores flottants | **1 522 / 1 522 identiques**, comparaison exacte |
| M3, **les 11 409 utilisateurs** | **11 409 / 11 409 identiques** (4.1) |
| 150 livres « similaires », 60 profils de contenu, populaires, 60 sorties M3 de l'API (titres inclus) | fichiers **identiques octet pour octet** entre moteur d'origine et compact, et identiques à la sortie avant le changement du CSV |

### 4.1 Vérification exhaustive des 11 409 utilisateurs

Comparaison exacte (ISBN, ordre, source, rangs, scores flottants), top 30,
moteur d'origine contre moteur compact, **pour chacun des 11 409 utilisateurs
du jeu d'entraînement** : **11 409 / 11 409 identiques, 0 écart** (durée ≈ 35 min).
Ce contrôle porte sur le calcul de M3 ; les titres, auteurs et éditeurs affichés
sont vérifiés à part (122 668 livres, 0 différence entre le CSV et `books.db`).

## 5. Adaptations pour l'hébergement gratuit

| Contrainte des hébergeurs | Adaptation |
|---|---|
| Disque éphémère : un profil serveur serait perdu à chaque veille | **Profil dans le navigateur** (`VITE_PROFILE_STORAGE=browser`) : favoris, notes, statuts et préférences restent dans `localStorage` ; le serveur ne stocke rien |
| Écriture publique non authentifiée | En mode navigateur, les routes de profil serveur renvoient 404 (`PROFILE_STORAGE=browser`) |
| Un seul service gratuit | L'API sert aussi le frontend (`BOOKWISE_STATIC_DIR`) ; aucune route d'API masquée |
| Mémoire limitée à 512 Mo | Moteur compact (`M3_ENGINE_DIR`), `requirements-deploy.txt` sans notebooks, Streamlit ni graphiques |
| Données hors dépôt | `Dockerfile` : archive téléchargée avec SHA-256 vérifié, ou dossier `cloud-data/` pour un build local |
| Cache de couvertures éphémère | Il redémarre depuis `covers_seed.db` (couvertures validées conservées) |

Nouveautés d'API (réutilisent le code existant) : `POST
/api/recommendations/for-profile`, `POST /api/books/lookup`. Fonctionnement
identique à celui du profil serveur (testé : mêmes ISBN que le profil stocké).

Conséquence à connaître : en mode navigateur, **M3 n'est pas appelé par
l'interface** (aucun lecteur réel n'a d'historique Book-Crossing). M3 est
déployé et interrogeable via `/api/recommendations/{user_id}` (documentation
`/docs`) ; les suggestions de l'interface reposent sur la matrice M1, comme déjà
documenté. Pour montrer M3 aux visiteurs, il faudrait décider d'une
page « Démonstration » publique (contraire à la directive d'interface produit).

## 6. Décisions et blocages

1. **Bloquant Droits Book-Crossing (bloquant)** : la source officielle n'a pas pu être
   consultée (connexion refusée). Tant que la licence n'est pas lue et
   n'autorise pas la redistribution, `books.db` et les artefacts M3, dérivés
   du jeu de données, ne devaient quitter la machine de développement ni vers GitHub ni vers un
   hébergeur. Rien n'a été transféré. Si la licence l'interdit, l'alternative
   est un catalogue reconstruit à partir de sources ouvertes (Open Library),
   ce qui change le contenu.
2. **24 h/24 impossible gratuitement ici** : Render met le service en veille
   après 15 min sans trafic ; premier visiteur : ≈ 1 min de réveil + ≈ 30 s de
   chargement de M3 (mesuré à 31 s sous 0,1 CPU). Un service permanent
   exigerait une formule payante (≈ 7 $/mois) ou un trafic régulier. Un
   pingueur externe gratuit pourrait garder le service éveillé (750 h/mois
   couvrent un service permanent) ; les conditions de Render n'ont pas été
   vérifiées sur ce point : **à n'activer qu'après une décision explicite**.
3. **Carte bancaire** : Render ne la mentionne pas ; à confirmer au moment de
   l'inscription (action réservée au titulaire du compte). Koyeb, Oracle, Google et Fly.io
   l'exigent.
4. **Autre piste, non testée : Vercel Hobby** (pas de veille, 2 Go de mémoire,
   moteur compact de 55 Mo compatible avec la limite de 500 Mo) ; à étudier si
   la veille de Render est gênante : conditions d'usage non commercial, démarrages
   à froid, absence de carte à vérifier.
5. **Azure for Students** (100 $ pendant 12 mois) offrirait plus de puissance
   mais c'est un crédit **temporaire** : non retenu sans décision explicite.
6. Avertissement de Render : les instances gratuites ne sont pas destinées à la
   production ; adapté à une démonstration de portfolio, sans garantie de
   disponibilité.

## 7. Compatibilité mesurée sous limites de formule gratuite

`scripts/emulate_free_tier.py` lance la configuration cloud (moteur compact,
profils navigateur, frontend servi par l'API) dans un *job object* Windows qui
plafonne la mémoire engagée à 512 Mo et le CPU à 0,1 cœur (plafond dur, plus
sévère que le CPU partagé d'un hébergeur). Machine : i5-8265U, 15,8 Go.

| Requête | 1re (ms) | médiane (ms) | max (ms) |
|---|---|---|---|
| Page d'accueil (statique) | 794 | 6 | 794 |
| Catalogue page 1 | 15 | 18 | 567 |
| Recherche « harry potter » | 13 | 9 | 523 |
| Fiche livre | 6 | 5 | 6 |
| Livres similaires | 3 559 | 556 | 3 559 |
| Populaires | 6 | 8 | 533 |
| Suggestions (profil navigateur) | 587 | 578 | 588 |
| Bibliothèque (lookup) | 8 | 8 | 541 |
| M3 (API, utilisateur 99) | 1 189 | 1 155 | 1 189 |

- Démarrage : `/health` répond après 24 s, M3 et les tables sont prêts après
  31 s.
- Mémoire : RSS 279 Mo (pic 298 Mo) ; mémoire privée engagée 475 Mo pour une
  limite de 512 Mo. Les conteneurs Linux comptent la mémoire résidente (≈ 280 Mo) :
  la marge est confortable ; la mesure d'engagement est volontairement pessimiste.
- Avant correction, la requête M3 échouait sous cette limite
  (`out of memory` lors de la lecture du CSV) : c'est ce test qui a révélé le
  problème, corrigé ensuite.

**Limites de cette mesure** : émulation Windows, pas un conteneur Linux ; le
`Dockerfile` n'a **pas été construit** (Docker Desktop est installé mais son
moteur n'est pas démarré, et je n'ai pas lancé d'application tierce) ;
aucune mesure réseau réelle d'un hébergeur.

## 8. Procédure initialement prévue pour Render

```powershell
.\scripts\package_cloud_data.ps1   # local : cloud-data\bookwise-data.tar.gz + sha256
docker build -t bookwise-ai .       # build local (moteur Docker à démarrer)
docker run --rm -p 10000:10000 --memory 512m --cpus 0.1 bookwise-ai
```

Déploiement Render : dépôt GitHub (privé tant que les droits ne sont pas
confirmés), fichier de configuration Render (plan `free`, déploiement automatique désactivé ; non conservé dans ce dépôt), argument de
build `DATA_URL` + `DATA_SHA256` vers l'archive de données hébergée de façon
privée. Aucun secret n'est requis (la clé Google Books est facultative ;
sans clé, seules les couvertures Google sont limitées).

## Validation Docker réelle (2026-11-26)

Image construite avec `docker build --no-cache` (218 Mo compressée, 908 Mo
décompressée), exécutée avec `-m 512m --memory-swap 512m --cpus 0.1`.
Un premier build issu d'un cache corrompu (après réparation de Docker Desktop)
produisait une image sans utilisateur : toujours construire sans cache si le
moteur Docker a été réparé.

| Mesure | Résultat |
|---|---|
| Démarrage jusqu'à `/health` OK | 82 s (première fois), 32 s (redémarrage) |
| Mémoire au repos | 82 Mo |
| Mémoire après recherches et 1 recommandation | 290-333 Mo |
| Pic avec 8 recommandations personnalisées simultanées | 436 Mo / 512 Mo, aucun OOM |
| Recherche, fiche livre (à chaud) | 10-50 ms |
| `/api/recommendations/popular` à froid | 31-33 s (chargement des artefacts à 0,1 CPU), puis < 25 ms |
| Recommandation par contenu (à froid) | 11,5 s |
| 8 recommandations simultanées | 19-24 s chacune |
| Équivalence M3 compact / original | 150 utilisateurs tirés au hasard : sorties `recommend()` identiques (11 409 utilisateurs dans les deux moteurs) |
| `/docs`, `/redoc`, `/openapi.json` | 404 en production |
| Routes React en accès direct (`/`, `/library`, `/profile`, `/for-you`, `/books/...`) | 200, page de l'application |
| Fichiers sensibles (`books.db`, artefacts, `/etc/passwd`, traversées) | jamais servis (seule la page React de 695 octets est renvoyée) |
| Profils et utilisateurs du jeu de données (`/api/profiles`, `/api/recommendations/{id}`) | 404 |
| Limitation de débit | 30 réponses 429 sur 330 requêtes ; `/health` non limité |
| En-têtes | CSP, X-Frame-Options, nosniff présents |

Points d'attention :
- Une exécution supplémentaire de M3 dans le même conteneur (`docker exec`)
  dépasse 512 Mo et tue le processus (code 137). Ce n'est pas le cas du
  fonctionnement normal (une seule instance du moteur).
- La marge mémoire sous forte simultanéité est d'environ 75 Mo.
- Le premier visiteur après une mise en veille attend environ une minute ;
  le premier affichage des listes populaires peut durer 30 s de plus.
- Les ressources inexistantes sous `/assets/` renvoient la page React avec le
  code 200 (comportement du repli SPA, sans impact de sécurité).
- Le moteur M3 n'est pas atteignable depuis l'interface publique (profils dans
  le navigateur, identifiants du jeu de données désactivés) : la validation
  M3 a été faite sur le moteur lui-même, dans le conteneur.
- Persistance des profils : stockés dans le navigateur (localStorage), le
  serveur n'a aucun état ; couverte par les 38 tests frontend, non rejouée
  dans un navigateur réel.

## Vérification de Render Free (pages officielles, lues le 2026-11-26)

Sources : <https://render.com/docs/free>, <https://render.com/pricing>,
<https://render.com/docs/docker>, <https://render.com/docs/web-services>,
<https://render.com/docs/blueprint-spec>, <https://render.com/docs/health-checks>.

| Point | Ce que disent les pages |
|---|---|
| Gratuité | Les web services Free sont « free of charge » ; Render précise de ne pas les utiliser en production. |
| Carte bancaire | Aucune page lue ne l'exige pour créer un service Free (non confirmé par l'écran d'inscription lui-même : s'il en demande une, arrêter). |
| Ressources | 0,1 CPU, 512 Mo de RAM. |
| Quota | 750 heures d'instance Free par mois et par espace de travail ; épuisées, les services Free sont suspendus jusqu'au mois suivant. |
| Bande passante / builds | Comptées sur les quotas du workspace (5 Go de bande passante et 500 minutes de build cités pour Hobby). Sans moyen de paiement : suspension des services (bande passante) ou builds désactivés (minutes), pas de facture. |
| Veille | Après 15 minutes sans trafic ; réveil d'environ 1 minute. |
| Docker | Pris en charge ; `PORT` vaut 10000 par défaut ; écouter sur 0.0.0.0. Les variables d'environnement du service deviennent des arguments de build. Aucune limite de taille d'image lue. |
| Démarrage | Déploiement annulé si le service n'est pas sain en 15 minutes ; le health check doit répondre en 5 s (le `/health` de l'application répond en quelques ms, y compris sous charge). |
| Suspension | Quota d'heures épuisé, bande passante épuisée sans paiement, trafic sortant anormal. Redémarrage possible à tout moment. |
| Disque | Éphémère, pas de disque persistant en Free (l'application n'en a pas besoin). |
| Facturation automatique | Le compute Free n'est pas facturé et rien n'indique de bascule automatique vers un plan payant. |
| Nombre de services | Aucune limite de web services Free lue ; Postgres/Key Value Free : un par workspace. |

## Limitation de concurrence (mesures, 12 requêtes simultanées, 512 Mo / 0,1 CPU)

| Configuration | Résultat |
|---|---|
| Sans limite (8 requêtes) | pic 436 Mo |
| Limite 1 | pic 445 Mo ; un essai précédent à 8 requêtes a été tué (509 Mo) |
| Limite 2 | pic 455 Mo (même durée totale) |
| Limite 4 | pic 395 Mo (8 requêtes) |
| Limite 2 + `MALLOC_ARENA_MAX=2` | **pic 294 Mo** |
| Image finale (12 requêtes) | 10 réponses 200, 2 réponses 503, pic **290 Mo**, aucun arrêt |

Le CPU à 0,1 est le goulot : la durée totale est identique quelles que soient
les limites. Les mesures sont des échantillons uniques (variabilité notable
d'une exécution à l'autre) ; la configuration retenue (2 opérations, file de 8,
délai 90 s, `MALLOC_ARENA_MAX=2`) est la plus stable observée. Le garde
(`backend/app/concurrency.py`) ne modifie ni les prédictions ni le classement.

## Durcissements ajoutés pendant la validation
- Corps de requête limités à 256 Ko (413 au-delà) : un corps de 50 Mo était accepté.
- Fichiers statiques inexistants et chemins trop longs : 404 (500 auparavant pour une URL de 70 Ko).
- Persistance vérifiée dans Chrome : favoris, note 4/5, statut « en cours » et préférences conservés après redémarrage du conteneur.
- Catalogue : 122 668 livres servis. Originaux (`models/m3_engine`, `backend/data`) non modifiés.

## Hébergement réel : SnapDeploy (2026-11-28)

| Élément | Valeur |
|---|---|
| Hébergeur | SnapDeploy, offre gratuite (aucun moyen de paiement) |
| Ressources | 512 Mo, 0,25 vCPU |
| Mise en veille | après environ 15 minutes sans visite ; réveil annoncé : environ 1 minute (non mesuré) |
| Limites | 100 heures de conteneur par mois, 100 requêtes par minute et par adresse IP, 5 déploiements par 12 heures |
| Contrainte découverte au déploiement | un `Dockerfile` de plus de 2 étapes est refusé par l'offre gratuite |

La configuration de production et ses différences avec le `Dockerfile` de ce dépôt sont décrites dans `docs/DEPLOYMENT.md`.
