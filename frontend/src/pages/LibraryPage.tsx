import { useState } from 'react'
import { Link } from 'react-router-dom'
import BookCard from '../components/books/BookCard'
import StarRating from '../components/books/StarRating'
import StatusSelect from '../components/books/StatusSelect'
import { useProfile } from '../context/profileContext'
import type { LibraryItem } from '../types/api'
import './pages.css'
import { useDocumentTitle } from '../hooks/useDocumentTitle'

type Tab = 'all' | 'to_read' | 'reading' | 'finished' | 'favorites'

const TABS: { id: Tab; label: string }[] = [
  { id: 'all', label: 'Tout' },
  { id: 'to_read', label: 'À lire' },
  { id: 'reading', label: 'En cours' },
  { id: 'finished', label: 'Terminés' },
  { id: 'favorites', label: 'Favoris' },
]

function matches(item: LibraryItem, tab: Tab): boolean {
  if (tab === 'all') return true
  if (tab === 'favorites') return item.favorite
  return item.status === tab
}

const EMPTY: Record<Tab, string> = {
  all: 'Votre bibliothèque est vide pour le moment.',
  to_read: 'Aucun livre dans votre pile à lire.',
  reading: 'Vous n’avez aucune lecture en cours.',
  finished: 'Vous n’avez pas encore terminé de livre.',
  favorites: 'Vous n’avez pas encore de favori.',
}

export default function LibraryPage() {
  useDocumentTitle('Ma bibliothèque')

  const { library, loading, error } = useProfile()
  const [tab, setTab] = useState<Tab>('all')

  if (loading) {
    return (
      <main id="main-content" className="container page">
        <div className="page-status" role="status">
          <span className="catalogue-spinner" aria-hidden="true" />
          <p>Chargement de votre bibliothèque...</p>
        </div>
      </main>
    )
  }

  const shown = library.filter((item) => matches(item, tab))
  const count = (id: Tab) => library.filter((i) => matches(i, id)).length

  return (
    <main id="main-content" className="container page">
      <header className="page-header">
        <span className="section-eyebrow">MA BIBLIOTHÈQUE</span>
        <h1>Mes livres</h1>
        <p>
          Retrouvez ce que vous voulez lire, ce que vous lisez et ce que
          vous avez aimé.
        </p>
      </header>

      {error && library.length > 0 && (
        <p className="page-error-inline" role="alert">
          {error}
        </p>
      )}

      <div className="tabs" role="tablist" aria-label="Filtrer ma bibliothèque">
        {TABS.map(({ id, label }) => (
          <button
            key={id}
            type="button"
            role="tab"
            aria-selected={tab === id}
            className={tab === id ? 'tab is-active' : 'tab'}
            onClick={() => setTab(id)}
          >
            {label} <span className="tab-count">{count(id)}</span>
          </button>
        ))}
      </div>

      {error && library.length === 0 ? (
        <div className="page-status page-error" role="alert">
          <h2>Impossible de charger votre bibliothèque</h2>
          <p>Vos livres sont conservés : veuillez réessayer dans un instant.</p>
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => window.location.reload()}
          >
            Réessayer
          </button>
        </div>
      ) : shown.length === 0 ? (
        <div className="page-status">
          <h2>{EMPTY[tab]}</h2>
          <p>
            Ajoutez des livres depuis leur fiche pour les retrouver ici et
            recevoir de meilleures suggestions.
          </p>
          <Link className="btn btn-primary" to="/explore">
            Découvrir des livres
          </Link>
        </div>
      ) : (
        <div className="catalogue-grid" role="tabpanel">
          {shown.map((item) => (
            <BookCard key={item.isbn} book={item}>
              <StatusSelect isbn={item.isbn} title={item.title} />
              <StarRating isbn={item.isbn} title={item.title} />
            </BookCard>
          ))}
        </div>
      )}
    </main>
  )
}
