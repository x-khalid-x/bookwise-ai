import { useState } from 'react'
import { useProfile } from '../../context/profileContext'

interface StarRatingProps {
  isbn: string
  title: string
}

export default function StarRating({ isbn, title }: StarRatingProps) {
  const { ratings, rate } = useProfile()
  const [busy, setBusy] = useState(false)
  const current = ratings[isbn] ?? null

  async function choose(value: number) {
    setBusy(true)
    try {
      await rate(isbn, value === current ? null : value)
    } catch {
      // The error is exposed by the profile context.
    } finally {
      setBusy(false)
    }
  }

  return (
    <div
      className="star-rating"
      role="group"
      aria-label={`Votre note pour ${title}`}
    >
      {[1, 2, 3, 4, 5].map((value) => (
        <button
          key={value}
          type="button"
          className={
            current !== null && value <= current ? 'star is-on' : 'star'
          }
          aria-pressed={current === value}
          aria-label={`${value} sur 5`}
          disabled={busy}
          onClick={() => choose(value)}
        >
          <span aria-hidden="true">★</span>
        </button>
      ))}
      <span className="star-rating-text" aria-live="polite">
        {current === null ? 'Pas encore noté' : `${current}/5`}
      </span>
    </div>
  )
}
