# Inventaire des fichiers de déploiement et des droits

Relevé du 2026-11-26, mis à jour le 2026-11-28.

**Mise à jour du 2026-11-28.** Le catalogue, le moteur M3 compact et la graine du cache de couvertures sont hébergés dans un dépôt privé de déploiement et servent la démonstration en ligne. Ils ne sont pas publiés dans ce dépôt, et leur redistribution publique reste non établie.

## 1. Inventaire des ressources de l'image de déploiement

| Catégorie | Fichiers | Taille | Origine | Droits |
|---|---|---|---|---|
| Code source | `backend/app/`, `frontend/` (compilé dans `/app/static`), `Dockerfile`, `requirements-deploy.txt` | quelques Mo | écrit par l'auteur | à l'auteur ; aucune licence n'est déclarée à ce jour |
| Catalogue | `cloud-data/books.db` (122 668 livres : ISBN, titre, auteur, éditeur, URL de couverture) | 37 Mo | Book-Crossing (métadonnées issues d'Amazon d'après les sources secondaires) | **non confirmés** |
| Artefacts M3 compacts | `cloud-data/m3_engine_compact/` (matrices TF-IDF, profils M1 de 11 409 lecteurs, vecteurs M2 item-utilisateur, classement populaire, vocabulaire ISBN) | 55 Mo | **dérivés des notes et métadonnées Book-Crossing** | **non confirmés** (données dérivées de notes d'utilisateurs, identifiants anonymisés) |
| Cache de couvertures | `cloud-data/covers_seed.db` (URL de couvertures validées) | 9,6 Mo | Open Library, Google Books (liens, pas d'images) | liens directs, voir ci-dessous |
| Dépendances Python | fastapi, uvicorn, httpx, pydantic, numpy, pandas, scipy | – | PyPI | licences permissives (MIT/BSD) : à vérifier dans `pip-licenses` avant publication du dépôt |
| Dépendances JavaScript | react, react-dom, react-router-dom, outils de build | – | npm | licence MIT (React) : même vérification |
| Images de couverture | **aucune image n'est stockée ni redistribuée** : le navigateur les charge depuis `covers.openlibrary.org` / Google Books | 0 | tiers | voir ci-dessous |

Non déployés (exclus par `.dockerignore`) : `data/`, `results/`, `notebooks/`,
`models/` (sauf le moteur compact), `archives/`, bases utilisateur (`app.db`).

## 2. Ce que disent les sources (lues le 2026-11-26)

### Book-Crossing : **droits non confirmés**
- La page d'origine (université de Fribourg, `www2.informatik.uni-freiburg.de/~cziegler/BX/`) et la page GroupLens citée par le README étaient **injoignables** (connexion refusée) : le texte de licence n'a pas pu être lu.
- Sources secondaires (recherche web) : le jeu est décrit comme « libre pour la recherche à condition de citer » l'article de Ziegler, McNee, Konstan et Lausen, *Improving Recommendation Lists Through Topic Diversification* (WWW 2005). Un dépôt TU Berlin affiche une licence ODbL ; un paquet R mentionne GPL-2 pour son code. **Aucune source lue n'autorise explicitement la redistribution publique de données dérivées.** Les métadonnées de livres viendraient d'Amazon, avec leurs propres conditions éventuelles.
- Conclusion : usage de recherche/éducatif avec citation = clair ; **publication sur Internet du catalogue complet et des artefacts dérivés = non établi**.

### Open Library (couvertures)
Sources : `openlibrary.org/dev/docs/api/covers`, `/developers/api`, `/developers/licensing`.
- L'affichage de couvertures sur des pages publiques via `covers.openlibrary.org` est explicitement prévu ; un lien de courtoisie vers Open Library est apprécié.
- Interdits : explorer (crawl) l'API des couvertures, le téléchargement en masse par l'API.
- Limite : 100 requêtes par IP et par 5 minutes pour les accès par ISBN (réponse 403 au-delà) : c'est le navigateur du visiteur qui charge les images, donc la limite s'applique à chaque visiteur.

### Google Books
Source : `developers.google.com/books/terms` (modifiée en 2012). Hotlinking, cache et attribution : non précisés. Interdit de faire payer l'utilisation de l'application. Retrait du contenu à la demande d'un ayant droit.

## 3. Décisions ouvertes

Avant toute publication publique des fichiers de `cloud-data/` :
1. envoyer la demande ci-dessous aux responsables du jeu de données, **ou**
2. assumer le risque (usage éducatif et portfolio, citation du jeu de données, dépôt privé, retrait immédiat sur demande).

Tant que l'un des deux n'est pas acté, ces fichiers ne doivent pas être publiés.

## 4. Brouillon de demande d'autorisation (à adapter et à envoyer par l'auteur)

Objet : Demande d'autorisation – usage du jeu de données Book-Crossing dans une démonstration en ligne

> Bonjour,
>
> Je suis [votre nom], étudiant en [filière] à [université]. Pour mon projet de fin d'études, j'ai développé BookWise AI, une application de recommandation de livres fondée sur le jeu de données Book-Crossing (Ziegler et al.), que je cite dans mon rapport (Ziegler, McNee, Konstan, Lausen, « Improving Recommendation Lists Through Topic Diversification », WWW 2005).
>
> Je souhaite mettre en ligne gratuitement une démonstration non commerciale, à but pédagogique et de portfolio. Elle contient : (1) le catalogue de 122 668 livres (ISBN, titre, auteur, éditeur) ; (2) des artefacts dérivés : matrices de similarité de contenu et statistiques de popularité calculées à partir des notes. Les notes brutes et les identifiants d'utilisateurs ne sont ni affichés ni téléchargeables ; l'application n'expose aucun profil du jeu de données.
>
> Êtes-vous d'accord pour cet usage public ? Y a-t-il une mention de licence ou de citation à afficher ? Je retirerai la démonstration sur simple demande.
>
> Cordialement, [nom, université, e-mail]

### 4.1 Coordonnées vérifiées (relevé du 2026-11-28)

**Aucune adresse électronique n'a pu être vérifiée et aucune n'est devinée ici.** Ce qui est établi :
- Auteur du jeu : Cai-Nicolas Ziegler. Page d'origine : `http://www.informatik.uni-freiburg.de/~cziegler/BX/` (Université de Fribourg, domaine `informatik.uni-freiburg.de`) : **injoignable** lors du relevé (connexion refusée). Son affiliation actuelle n'est pas confirmée.
- Autorisation d'exploration (2004) : Ron Hornbaker, CTO de Humankind Systems (cité par la page miroir de TU Berlin) ; aucun contact publié.
- Miroir TU Berlin (mldata) : licence indiquée **ODbL** (étiquette du dépôt, non confirmée par l'auteur) ; lien « inform us » vers la page `/about/impressum/` de ce site, utilisable pour signaler un litige. Ce site est un tiers : il ne peut pas accorder de droits sur le jeu d'origine.
- Citation exigée : Ziegler, McNee, Konstan, Lausen, « Improving Recommendation Lists Through Topic Diversification », WWW 2005, Chiba (Japon). L'auteur demande aussi, par courtoisie, d'être informé des usages (non obligatoire).

À faire par l'auteur : rouvrir la page de Fribourg depuis un navigateur (ou sa version archivée), relever l'adresse imprimée sur la page, et la copier dans la demande ci-dessous ; à défaut, chercher la page professionnelle actuelle de l'auteur ou de son équipe (publications récentes, annuaire de son institution). Ne pas utiliser d'adresse non publiée.

### 4.2 Demande finale en anglais (à envoyer par vous ; non envoyée)

Les artefacts M3 contiennent des matrices dérivées des notes (identifiants d'utilisateurs numériques anonymes du jeu d'origine, associés à des indices de livres). La demande le dit explicitement, car écrire « aucun historique d'utilisateur n'est publié » serait inexact pour ces fichiers.

> Subject: Permission request — free, non-commercial public demo using the Book-Crossing dataset
>
> Dear Dr. Ziegler,
>
> I am a student at [institution], and I built BookWise AI, a book recommendation project based on the Book-Crossing dataset that you collected in 2004 (Ziegler, McNee, Konstan, Lausen, "Improving Recommendation Lists Through Topic Diversification", WWW 2005). I cite this work in my project report.
>
> I would like to host a free, non-commercial public demonstration for educational and portfolio purposes. Before doing so, I would be grateful for your permission, or for pointers to the terms that apply, on the following points:
>
> 1. Public hosting of a searchable catalogue of the 122,668 book records of the dataset (ISBN, title, author, publisher).
> 2. Public display of these book metadata in the application.
> 3. Hosting, on a private repository and on the server, of model artifacts derived from the data (content-similarity matrices, popularity statistics, and sparse user-item matrices built from the ratings). These files are not offered for download, but they do encode the anonymised numeric user IDs and the book indices of the original ratings.
> 4. Showing recommendations computed from these artifacts. The public application does not let visitors query users of the dataset, and the application does not display or distribute the raw ratings table, user names, locations or ages.
> 5. The attribution you require. I plan to display the full citation above and a link to the original dataset page.
>
> No personal data beyond what the original, anonymised dataset contains is processed, and visitors' own data stay in their browser. I will remove the demonstration immediately on request, and I will not publish anything until I have your answer.
>
> Thank you very much for your time.
>
> Kind regards,
> [Full name, institution, student status, contact]

## 5. Ce qui est déjà conforme
- Aucune image de couverture n'est redistribuée.
- Le dépôt de déploiement, qui contient ces données, reste privé.
- Mention des sources : « Couvertures : Open Library et Google Books » dans le pied de page ; **ajouter la citation de Book-Crossing** reste à décider (cela modifierait l'interface : non réalisé).
