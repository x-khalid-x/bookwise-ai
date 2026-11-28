import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { useProfile } from '../context/profileContext'
import './pages.css'
import { useDocumentTitle } from '../hooks/useDocumentTitle'

function splitList(value: string): string[] {
  return value
    .split(',')
    .map((part) => part.trim())
    .filter(Boolean)
}

function TastesForm() {
  const { profile, savePreferences, saveName } = useProfile()
  const [name, setName] = useState(profile?.display_name ?? '')
  const [authors, setAuthors] = useState(profile?.authors.join(', ') ?? '')
  const [keywords, setKeywords] = useState(
    profile?.keywords.join(', ') ?? '',
  )
  const [message, setMessage] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSaving(true)
    setMessage(null)

    try {
      await saveName(name.trim())
      await savePreferences(splitList(authors), splitList(keywords))
      setMessage('Vos préférences sont enregistrées.')
    } catch {
      setMessage('Enregistrement impossible pour le moment. Réessayez.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <form className="card prefs-form" onSubmit={handleSubmit}>
      <h2>Mes préférences littéraires</h2>
      <p className="page-muted">
        Dites-nous ce que vous aimez : vos suggestions s’en inspireront.
        Séparez les valeurs par des virgules.
      </p>

      <label htmlFor="pref-name">Votre prénom (facultatif)</label>
      <input
        id="pref-name"
        value={name}
        onChange={(event) => setName(event.target.value)}
        maxLength={80}
        autoComplete="given-name"
      />

      <label htmlFor="pref-authors">Auteurs que vous aimez</label>
      <input
        id="pref-authors"
        value={authors}
        onChange={(event) => setAuthors(event.target.value)}
        placeholder="Stephen King, Agatha Christie"
        maxLength={400}
      />

      <label htmlFor="pref-keywords">Thèmes ou genres qui vous plaisent</label>
      <input
        id="pref-keywords"
        value={keywords}
        onChange={(event) => setKeywords(event.target.value)}
        placeholder="dragons, cuisine, histoire"
        maxLength={400}
      />

      <div className="page-header-actions">
        <button type="submit" className="btn btn-primary" disabled={saving}>
          {saving ? 'Enregistrement...' : 'Enregistrer'}
        </button>
        {message && (
          <span role="status" className="page-muted">
            {message}
          </span>
        )}
      </div>
    </form>
  )
}

export default function ProfilePage() {
  useDocumentTitle('Mon profil')

  const { profile, library, loading, forgetProfile } = useProfile()
  const [confirming, setConfirming] = useState(false)

  if (loading) {
    return (
      <main id="main-content" className="container page">
        <div className="page-status" role="status">
          <span className="catalogue-spinner" aria-hidden="true" />
          <p>Chargement...</p>
        </div>
      </main>
    )
  }

  const finished = library.filter((i) => i.status === 'finished')
  const reading = library.filter((i) => i.status === 'reading').length
  const favorites = library.filter((i) => i.favorite).length

  return (
    <main id="main-content" className="container page">
      <header className="page-header">
        <span className="section-eyebrow">MON PROFIL</span>
        <h1>
          {profile?.display_name
            ? `Bonjour ${profile.display_name}`
            : 'Mon profil'}
        </h1>
        <p>
          Vos goûts et vos lectures, gardés pour vous sur cet appareil,
          sans compte ni mot de passe.
        </p>
      </header>

      <section className="stat-row" aria-label="Résumé de lecture">
        <div className="card stat">
          <strong>{finished.length}</strong>
          <span>livre{finished.length > 1 ? 's' : ''} terminé
            {finished.length > 1 ? 's' : ''}</span>
        </div>
        <div className="card stat">
          <strong>{reading}</strong>
          <span>en cours</span>
        </div>
        <div className="card stat">
          <strong>{favorites}</strong>
          <span>favori{favorites > 1 ? 's' : ''}</span>
        </div>
      </section>

      <section className="page-section">
        <TastesForm key={profile?.id ?? 'none'} />
      </section>

      {finished.length > 0 && (
        <section className="page-section">
          <h2>Mon historique de lecture</h2>
          <ul className="history-list">
            {finished.map((item) => (
              <li key={item.isbn}>
                <Link to={`/books/${encodeURIComponent(item.isbn)}`}>
                  {item.title}
                </Link>
                <span className="page-muted">
                  {item.author}
                  {item.rating ? ` · ${item.rating}/5` : ''}
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}

      {profile && (
        <section className="page-section" id="donnees">
          <h2>Mes données</h2>
          <p className="page-muted">
            Vous pouvez effacer votre profil, vos favoris, vos notes et votre
            bibliothèque. Cette action est définitive.
          </p>
          {confirming ? (
            <div className="page-header-actions">
              <button
                type="button"
                className="btn btn-primary"
                onClick={async () => {
                  await forgetProfile()
                  setConfirming(false)
                }}
              >
                Oui, tout effacer
              </button>
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => setConfirming(false)}
              >
                Annuler
              </button>
            </div>
          ) : (
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => setConfirming(true)}
            >
              Effacer mes données
            </button>
          )}
        </section>
      )}
    </main>
  )
}
