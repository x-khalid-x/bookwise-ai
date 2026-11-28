import { Link, useParams } from 'react-router-dom'
import BookCard, { BookCover } from '../components/books/BookCard'
import ExplanationNote from '../components/books/ExplanationNote'
import FavoriteButton from '../components/books/FavoriteButton'
import StarRating from '../components/books/StarRating'
import StatusSelect from '../components/books/StatusSelect'
import { useAsync } from '../hooks/useAsync'
import { getBookByIsbn, getSimilarBooks } from '../services/api'
import './pages.css'
import { useDocumentTitle } from '../hooks/useDocumentTitle'

function Details({ isbn }: { isbn: string }) {
  const book = useAsync((signal) => getBookByIsbn(isbn, signal), [isbn])
  const similar = useAsync(
    (signal) => getSimilarBooks(isbn, 8, signal),
    [isbn],
  )
  useDocumentTitle(book.data ? book.data.title : 'Livre')

  if (book.loading) {
    return (
      <div className="page-status" role="status">
        <span className="catalogue-spinner" aria-hidden="true" />
        <p>Chargement du livre...</p>
      </div>
    )
  }

  if ((book.error || !book.data) && book.status !== 404) {
    return (
      <div className="page-status page-error" role="alert">
        <h1>Impossible de charger ce livre</h1>
        <p>{book.error}</p>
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

  if (book.error || !book.data) {
    return (
      <div className="page-status page-error" role="alert">
        <h1>Livre introuvable</h1>
        <p>Ce livre n’existe pas dans notre catalogue.</p>
        <Link className="btn btn-primary" to="/explore">
          Retour au catalogue
        </Link>
      </div>
    )
  }

  const data = book.data

  return (
    <>
      <nav className="breadcrumb" aria-label="Fil d’Ariane">
        <Link to="/explore">Catalogue</Link>
        <span aria-hidden="true"> / </span>
        <span>{data.title}</span>
      </nav>

      <article className="book-detail">
        <div className="book-detail-cover">
          <BookCover key={data.isbn} book={data} />
        </div>

        <div className="book-detail-body">
          <h1>{data.title}</h1>
          <p className="book-detail-author">
            {data.author || 'Auteur inconnu'}
          </p>

          <dl className="book-detail-meta">
            <div>
              <dt>Éditeur</dt>
              <dd>{data.publisher || 'Non renseigné'}</dd>
            </div>
            <div>
              <dt>ISBN</dt>
              <dd>{data.isbn}</dd>
            </div>
          </dl>

          <p className="book-detail-hint">
            Nous n’avons pas de résumé ni de date de publication pour ce livre.
          </p>

          <div className="book-detail-actions">
            <FavoriteButton isbn={data.isbn} title={data.title} />
            <StatusSelect isbn={data.isbn} title={data.title} />
            <StarRating isbn={data.isbn} title={data.title} />
          </div>
        </div>
      </article>

      <section className="page-section" aria-labelledby="similar-title">
        <h2 id="similar-title">Dans le même univers</h2>

        {similar.loading && (
          <p role="status">Recherche de livres proches...</p>
        )}

        {!similar.loading && (similar.error || !similar.data) && (
          <p className="page-muted">
            Nous n’avons pas encore de suggestion proche de ce livre.
          </p>
        )}

        {similar.data && similar.data.items.length > 0 && (
          <>
            <div className="catalogue-grid">
              {similar.data.items.map((item) => (
                <BookCard key={item.isbn} book={item}>
                  <ExplanationNote explanation={item.explanation} />
                </BookCard>
              ))}
            </div>
          </>
        )}
      </section>
    </>
  )
}

export default function BookDetailsPage() {
  const { isbn } = useParams<{ isbn: string }>()

  return (
    <main id="main-content" className="container page">
      {isbn ? <Details key={isbn} isbn={isbn} /> : null}
    </main>
  )
}
