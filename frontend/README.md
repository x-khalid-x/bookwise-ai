# Interface BookWise AI

Application React 19 + TypeScript construite avec Vite. Elle consomme l'API FastAPI du dossier `backend/` (routes `/api/...`, proxy de développement configuré dans `vite.config.ts`).

## Commandes

```bash
npm install
npm run dev      # serveur de développement
npm test         # tests Vitest (aucune donnée requise)
npm run lint     # oxlint
npm run build    # vérification TypeScript puis build de production
```

## Organisation de `src/`

| Dossier | Contenu |
|---|---|
| `pages/` | Pages routées (accueil, exploration, fiche livre, recommandations, bibliothèque, profil, à propos) |
| `components/` | Composants réutilisables (mise en page, cartes de livres, éléments d'interface) |
| `context/`, `hooks/` | État partagé (profil) et hooks |
| `services/` | Client HTTP de l'API et stockage local du profil |
| `types/`, `utils/` | Types TypeScript des contrats d'API et utilitaires |

Le profil de lecture est anonyme et conservé dans le navigateur lorsque la variable `VITE_PROFILE_STORAGE=browser` est définie au build (mode utilisé par la démonstration en ligne).
