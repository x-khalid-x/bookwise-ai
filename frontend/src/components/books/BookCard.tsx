import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { resolveCoverUrl } from '../../services/api'
import type { ReactNode } from 'react'
import FavoriteButton from './FavoriteButton'
import './BookCard.css'

export interface BookLike {
  isbn: string
  title: string
  author: string
  publisher: string
  cover_url?: string | null
  cover_large_url?: string | null
}

interface BookCardProps {
  book: BookLike
  /** Extra content under the book data (e.g. a recommendation reason). */
  children?: ReactNode
}

// Catalog URLs may contain a lower-case ISBN-10 check digit (x), which
// Open Library does not resolve; the canonical form uses X.
function canonicalCoverUrl(url: string): string {
  return url.replace(
    /(covers\.openlibrary\.org\/b\/isbn\/\d{9})x-/,
    '$1X-',
  )
}

export function BookCover({ book }: { book: BookLike }) {
  // Known sources, best first; a resolved alternative is appended later.
  const [sources, setSources] = useState<string[]>(() =>
    [book.cover_url, book.cover_large_url]
      .map((url) => (url ? canonicalCoverUrl(url) : url))
      .filter(
        (url, index, all): url is string =>
          Boolean(url) && all.indexOf(url) === index,
      ),
  )
  const [index, setIndex] = useState(0)
  const resolveTried = useRef(false)

  const current = sources[index]

  // When every known source failed, ask the backend once.
  useEffect(() => {
    if (current || resolveTried.current) return
    resolveTried.current = true
    resolveCoverUrl(book.isbn).then((url) => {
      if (url) {
        setSources((previous) =>
          previous.includes(url) ? previous : [...previous, url],
        )
      }
    })
  }, [current, book.isbn, sources])

  if (current) {
    return (
      <img
        src={current}
        alt={`Couverture de ${book.title}`}
        loading="lazy"
        onError={() => setIndex((value) => value + 1)}
      />
    )
  }

  return (
    <div
      className="book-card-placeholder"
      role="img"
      aria-label={`Couverture non disponible pour ${book.title}`}
    >
      <span aria-hidden="true">📚</span>
      <strong className="book-card-placeholder-title">{book.title}</strong>
      <span className="book-card-placeholder-author">{book.author}</span>
      <small>Couverture non disponible</small>
    </div>
  )
}

export default function BookCard({ book, children }: BookCardProps) {
  return (
    <article className="book-card">
      <Link
        to={`/books/${encodeURIComponent(book.isbn)}`}
        className="book-card-cover-link"
        aria-label={`Voir les détails de ${book.title}`}
      >
        <div className="book-card-cover">
          <BookCover key={book.isbn} book={book} />
        </div>
      </Link>

      <FavoriteButton isbn={book.isbn} title={book.title} floating />

      <div className="book-card-content">
        <h2 className="book-card-title">
          <Link to={`/books/${encodeURIComponent(book.isbn)}`}>
            {book.title}
          </Link>
        </h2>

        <p className="book-card-author">
          {book.author || 'Auteur inconnu'}
        </p>

        <p className="book-card-publisher">
          {book.publisher || 'Éditeur non renseigné'}
        </p>

        {children}

        <Link
          to={`/books/${encodeURIComponent(book.isbn)}`}
          className="book-card-action"
        >
          Voir les détails
          <span aria-hidden="true">→</span>
        </Link>
      </div>
    </article>
  )
}
