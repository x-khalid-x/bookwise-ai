import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { getBooks } from '../services/api'
import type { BookPage } from '../types/api'
import BookCard from '../components/books/BookCard'
import './ExplorePage.css'
import { useDocumentTitle } from '../hooks/useDocumentTitle'

const PAGE_SIZE = 12

type Sort = 'relevance' | 'title' | 'author'

interface CatalogueResultsProps {
  query: string
  author: string
  sort: Sort
  page: number
  onPageChange: (page: number) => void
}

function CatalogueResults({
  query,
  author,
  sort,
  page,
  onPageChange,
}: CatalogueResultsProps) {
  const [data, setData] = useState<BookPage | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const controller = new AbortController()

    getBooks(
      {
        page,
        page_size: PAGE_SIZE,
        q: query || undefined,
        sort,
        author: author || undefined,
      },
      controller.signal,
    )
      .then((result) => {
        if (!controller.signal.aborted) {
          setData(result)
          setLoading(false)
        }
      })
      .catch((reason: unknown) => {
        if (controller.signal.aborted) return

        setError(
          reason instanceof Error
            ? reason.message
            : 'Un problème est survenu. Veuillez réessayer.',
        )
        setLoading(false)
      })

    return () => controller.abort()
  }, [query, author, sort, page])

  if (loading) {
    return (
      <div className="catalogue-status" role="status">
        <span className="catalogue-spinner" aria-hidden="true" />
        <p>Chargement des livres...</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="catalogue-status catalogue-error" role="alert">
        <h2>Impossible de charger les livres</h2>
        <p>{error}</p>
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

  if (!data || data.items.length === 0) {
    return (
      <div className="catalogue-status">
        <h2>Aucun livre ne correspond à votre recherche</h2>
        <p>Essayez d’autres mots, ou retirez un filtre.</p>
      </div>
    )
  }

  return (
    <>
      <div className="catalogue-results-header">
        <p aria-live="polite">
          <strong>{data.total.toLocaleString('fr-FR')}</strong>
          {' '}livres trouvés
        </p>
        <p>
          Page {data.page} sur {data.pages}
        </p>
      </div>

      <div className="catalogue-grid">
        {data.items.map((book) => (
          <BookCard key={book.isbn} book={book} />
        ))}
      </div>

      {data.pages > 1 && (
        <nav
          className="catalogue-pagination"
          aria-label="Pagination du catalogue"
        >
          <button
            type="button"
            className="btn catalogue-page-button"
            disabled={page <= 1}
            onClick={() => onPageChange(page - 1)}
          >
            ← Précédent
          </button>

          <span>
            {data.page} / {data.pages}
          </span>

          <button
            type="button"
            className="btn catalogue-page-button"
            disabled={page >= data.pages}
            onClick={() => onPageChange(page + 1)}
          >
            Suivant →
          </button>
        </nav>
      )}
    </>
  )
}

export default function ExplorePage() {
  useDocumentTitle('Explorer les livres')

  const [searchInput, setSearchInput] = useState('')
  const [query, setQuery] = useState('')
  const [authorInput, setAuthorInput] = useState('')
  const [author, setAuthor] = useState('')
  const [sort, setSort] = useState<Sort>('relevance')
  const [page, setPage] = useState(1)

  function handleSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setQuery(searchInput.trim())
    setAuthor(authorInput.trim())
    setPage(1)
  }

  function handleReset() {
    setSearchInput('')
    setQuery('')
    setAuthorInput('')
    setAuthor('')
    setSort('relevance')
    setPage(1)
  }

  return (
    <main id="main-content" className="catalogue-page">
      <section className="catalogue-hero">
        <div className="container">
          <span className="catalogue-eyebrow">
            BIBLIOTHÈQUE BOOKWISE AI
          </span>
          <h1>Explorez notre catalogue</h1>
          <p>
            Découvrez des milliers de livres et trouvez
            votre prochaine lecture.
          </p>

          <form
            className="catalogue-search"
            role="search"
            onSubmit={handleSearch}
          >
            <label htmlFor="catalogue-query">
              Rechercher un livre
            </label>

            <div className="catalogue-search-controls">
              <input
                id="catalogue-query"
                type="search"
                value={searchInput}
                onChange={(event) =>
                  setSearchInput(event.target.value)
                }
                placeholder="Titre, auteur ou mot-clé..."
              />

              <button type="submit" className="btn btn-primary">
                Rechercher
              </button>

              {(query || author || sort !== 'relevance') && (
                <button
                  type="button"
                  className="btn catalogue-reset"
                  onClick={handleReset}
                >
                  Effacer
                </button>
              )}
            </div>

            <div className="catalogue-filters">
              <div>
                <label htmlFor="catalogue-author">Auteur</label>
                <input
                  id="catalogue-author"
                  type="search"
                  value={authorInput}
                  onChange={(event) => setAuthorInput(event.target.value)}
                  placeholder="Ex. Tolkien"
                />
              </div>

              <div>
                <label htmlFor="catalogue-sort">Trier par</label>
                <select
                  id="catalogue-sort"
                  value={sort}
                  onChange={(event) => {
                    setSort(event.target.value as Sort)
                    setPage(1)
                  }}
                >
                  <option value="relevance">Pertinence</option>
                  <option value="title">Titre (A–Z)</option>
                  <option value="author">Auteur (A–Z)</option>
                </select>
              </div>
            </div>
          </form>
        </div>
      </section>

      <section className="container catalogue-content">
        <CatalogueResults
          key={JSON.stringify([query, author, sort, page])}
          query={query}
          author={author}
          sort={sort}
          page={page}
          onPageChange={setPage}
        />
      </section>
    </main>
  )
}
