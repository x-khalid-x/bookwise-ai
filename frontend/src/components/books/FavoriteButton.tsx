import { useState } from 'react'
import { useProfile } from '../../context/profileContext'

interface FavoriteButtonProps {
  isbn: string
  title: string
  /** Round button floating over a card cover. */
  floating?: boolean
}

export default function FavoriteButton({
  isbn,
  title,
  floating = false,
}: FavoriteButtonProps) {
  const { favorites, toggleFavorite } = useProfile()
  const [busy, setBusy] = useState(false)
  const active = favorites.has(isbn)

  async function handleClick() {
    setBusy(true)
    try {
      await toggleFavorite(isbn)
    } catch {
      // The error is exposed by the profile context.
    } finally {
      setBusy(false)
    }
  }

  const label = active
    ? `Retirer « ${title} » des favoris`
    : `Ajouter « ${title} » aux favoris`

  return (
    <button
      type="button"
      className={
        floating
          ? `favorite-button favorite-floating${active ? ' is-active' : ''}`
          : `btn ${active ? 'btn-primary' : 'btn-secondary'}`
      }
      aria-pressed={active}
      aria-label={floating ? label : undefined}
      title={label}
      disabled={busy}
      onClick={handleClick}
    >
      <span aria-hidden="true">{active ? '♥' : '♡'}</span>
      {!floating && (active ? 'Dans mes favoris' : 'Ajouter aux favoris')}
    </button>
  )
}
