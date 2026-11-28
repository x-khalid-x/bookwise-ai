import { Link } from 'react-router-dom'
import BookCard from '../components/books/BookCard'
import ExplanationNote from '../components/books/ExplanationNote'
import { useProfile } from '../context/profileContext'
import { useAsync } from '../hooks/useAsync'
import { getPopularBooks } from '../services/api'
import { getProfileRecommendations } from '../services/profileApi'
import './pages.css'
import { useDocumentTitle } from '../hooks/useDocumentTitle'

const TOP_K = 12

function Results({ profileId }: { profileId: string | null }) {
  const result = useAsync(
    (signal) =>
      profileId
        ? getProfileRecommendations(profileId, TOP_K, signal)
        : getPopularBooks(TOP_K, 0, signal),
    [profileId],
  )

  if (result.loading) {
    return (
      <div className="page-status" role="status">
        <span className="catalogue-spinner" aria-hidden="true" />
        <p>Nous préparons vos suggestions...</p>
      </div>
    )
  }

  if (result.error || !result.data) {
    return (
      <div className="page-status page-error" role="alert">
        <h2>Vos suggestions sont temporairement indisponibles</h2>
        <button
          type="button"
          className="btn btn-primary"
          onClick={() => window.location.reload()}
        >
          Réessayer
        </button>
      </div>
    )
  }

  const data = result.data

  return (
    <>
      {data.note && <p className="strategy-note">{data.note}</p>}

      <div className="catalogue-grid">
        {data.items.map((item) => (
          <BookCard key={item.isbn} book={item}>
            <ExplanationNote explanation={item.explanation} />
          </BookCard>
        ))}
      </div>
    </>
  )
}

export default function RecommendationsPage() {
  useDocumentTitle('Pour vous')

  const { profile, library, loading } = useProfile()

  // A new request starts when the profile or its tastes change.
  const key = [
    profile?.id ?? 'anonymous',
    profile?.m3_user_id ?? '-',
    profile?.authors.join('|') ?? '',
    profile?.keywords.join('|') ?? '',
    library.map((i) => `${i.isbn}:${i.favorite}:${i.rating}`).join(','),
  ].join('#')

  return (
    <main id="main-content" className="container page">
      <header className="page-header">
        <span className="section-eyebrow">POUR VOUS</span>
        <h1>Vos prochaines lectures</h1>
        <p>
          Chaque suggestion vous explique pourquoi elle vous est proposée.
          Elles s’affinent au fil de vos favoris, de vos notes et de vos
          préférences.
        </p>
        <div className="page-header-actions">
          <Link className="btn btn-secondary" to="/profile">
            Modifier mes préférences
          </Link>
        </div>
      </header>

      {loading ? (
        <div className="page-status" role="status">
          <span className="catalogue-spinner" aria-hidden="true" />
          <p>Chargement...</p>
        </div>
      ) : (
        <Results key={key} profileId={profile?.id ?? null} />
      )}
    </main>
  )
}
