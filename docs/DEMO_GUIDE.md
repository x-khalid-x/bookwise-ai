# Scénario de démonstration (5 à 10 minutes)

Préparation : en local `.\scripts\start.ps1` puis <http://127.0.0.1:5173>, ou la démonstration en ligne (<https://bookwise-ai-4aec4.containers.snapdeploy.app> ; réveil d'environ 1 minute après une période d'inactivité). Profil vierge (« Effacer mes données » depuis Mon profil si besoin).

| Min | Étape | Message |
|---|---|---|
| 0:00 | Accueil | Le problème : trop de livres, peu de temps. « Les livres du moment » pour un visiteur inconnu. |
| 1:00 | Explorer | Recherche « harry potter », tri par titre, filtre auteur « tolkien », pagination. 122 668 livres. |
| 2:30 | Fiche livre | Couverture, favori, statut « En cours », 5 étoiles. Section « Dans le même univers ». |
| 4:00 | Pour vous | Les suggestions apparaissent avec leur raison (« Parce que vous avez aimé… »). Aucun score affiché. |
| 5:00 | Mon profil | Ajouter auteur « Stephen King » ; retour sur « Pour vous » : les suggestions changent. |
| 6:00 | Ma bibliothèque | Onglets, changement de statut. Effacement des données. |
| 7:00 | Sous le capot (technique) | `/docs` Swagger (local uniquement : désactivé en production) ; moteur M3 (fusion de contenu et filtrage collaboratif) ; résultats de `docs/ML_PIPELINE.md` ; page de diagnostic `/dev/demo` en local (utilisateur 99) montrant `source`, rangs M1/M2. |
| 9:00 | Limites et perspectives | M3 limité à son jeu d'entraînement ; cold start traité par la similarité de contenu (non évaluée hors ligne) ; données de 2004 ; perspectives : évaluation de la stratégie de contenu, authentification, métriques de diversité. |

Points d'honnêteté à dire à voix haute : les scores de rappel sont modestes
en valeur absolue ; la stratégie de contenu n'est pas évaluée
quantitativement ; certaines couvertures sont de remplacement.
