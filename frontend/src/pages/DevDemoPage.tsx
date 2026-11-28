import { useState } from 'react'
import type { FormEvent } from 'react'
import BookCard from '../components/books/BookCard'
import { useProfile } from '../context/profileContext'
import { getRecommendations } from '../services/api'
import type { RecommendationItem } from '../types/api'
import './pages.css'

/**
 * Developer-only page (route registered in development builds only):
 * shows the raw recommender output for a known training user,
 * including the technical explanation fields.
 */
export default function DevDemoPage() {
  const { linkM3User } = useProfile()
  const [userId, setUserId] = useState('99')
  const [items, setItems] = useState<RecommendationItem[]>([])
  const [message, setMessage] = useState<string | null>(null)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setMessage(null)
    try {
      const result = await getRecommendations({
        user_id: Number(userId),
        top_k: 10,
      })
      setItems(result.items)
    } catch (reason) {
      setMessage(reason instanceof Error ? reason.message : 'Erreur')
    }
  }

  return (
    <main id="main-content" className="container page">
      <header className="page-header">
        <span className="section-eyebrow">DÉVELOPPEMENT</span>
        <h1>Démonstration du moteur (outil interne)</h1>
        <p>
          Page de diagnostic non destinée aux lecteurs, absente de la version
          de production.
        </p>
      </header>

      <form className="card prefs-form" onSubmit={submit}>
        <label htmlFor="dev-user">Identifiant d’utilisateur connu du moteur</label>
        <input
          id="dev-user"
          inputMode="numeric"
          value={userId}
          onChange={(event) => setUserId(event.target.value)}
        />
        <div className="page-header-actions">
          <button className="btn btn-primary" type="submit">
            Afficher
          </button>
          <button
            className="btn btn-secondary"
            type="button"
            onClick={() => linkM3User(Number(userId))}
          >
            Lier à mon profil local
          </button>
          {message && <span role="alert">{message}</span>}
        </div>
      </form>

      <div className="catalogue-grid page-section">
        {items.map((item) => (
          <BookCard key={item.isbn} book={item}>
            <p className="explanation-note">
              {item.source} · rang M1 {item.rank_m1 ?? '–'} · rang M2{' '}
              {item.rank_m2 ?? '–'} · {item.score.toFixed(4)}
            </p>
          </BookCard>
        ))}
      </div>
    </main>
  )
}
