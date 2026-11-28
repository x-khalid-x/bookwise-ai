import { Link } from 'react-router-dom'
import BookCard from '../components/books/BookCard'
import ExplanationNote from '../components/books/ExplanationNote'
import { useProfile } from '../context/profileContext'
import { useAsync } from '../hooks/useAsync'
import { getPopularBooks } from '../services/api'
import { getProfileRecommendations } from '../services/profileApi'
import '../App.css'
import './pages.css'
import { useDocumentTitle } from '../hooks/useDocumentTitle'

const features = [
  {
    icon: '📚',
    title: 'Un immense choix de livres',
    description:
      'Parcourez plus de 120 000 titres et trouvez ce qui vous donne envie de lire.',
  },
  {
    icon: '💜',
    title: 'Des suggestions qui vous ressemblent',
    description:
      'Ajoutez vos livres préférés : nous vous proposons des lectures dans le même esprit, en vous expliquant pourquoi.',
  },
  {
    icon: '🗂️',
    title: 'Votre bibliothèque, simplement',
    description:
      'Gardez vos livres à lire, en cours et terminés au même endroit, avec vos notes.',
  },
]

function Shelf({
  title,
  intro,
  load,
  link,
}: {
  title: string
  intro?: string
  load: (signal: AbortSignal) => ReturnType<typeof getPopularBooks>
  link?: { to: string; label: string }
}) {
  const result = useAsync(load, [])

  if (result.error) return null

  return (
    <section className="container home-shelf" aria-label={title}>
      <div className="home-shelf-header">
        <div>
          <h2>{title}</h2>
          {intro && <p className="page-muted">{intro}</p>}
        </div>
        {link && (
          <Link className="home-shelf-link" to={link.to}>
            {link.label} <span aria-hidden="true">→</span>
          </Link>
        )}
      </div>

      {result.loading ? (
        <p role="status" className="page-muted">
          Chargement...
        </p>
      ) : (
        <div className="catalogue-grid">
          {result.data?.items.map((item) => (
            <BookCard key={item.isbn} book={item}>
              <ExplanationNote explanation={item.explanation} />
            </BookCard>
          ))}
        </div>
      )}
    </section>
  )
}

function HomePage() {
  useDocumentTitle('Découvrez votre prochaine lecture')

  const { profile, library, loading } = useProfile()
  const hasTastes =
    library.length > 0 ||
    (profile?.authors.length ?? 0) + (profile?.keywords.length ?? 0) > 0

  return (
    <div className="home-page">
      <main id="main-content">
        <section className="home-hero">
          <div className="container">
            <div className="hero-content">
              <span className="hero-eyebrow">
                ✨ DÉCOUVREZ DE NOUVELLES LECTURES
              </span>

              <h1>
                Votre prochaine
                <span> grande lecture </span>
                commence ici.
              </h1>

              <p className="hero-description">
                Explorez un immense catalogue, notez ce que vous lisez
                et recevez des suggestions qui vous ressemblent.
              </p>

              <div className="hero-actions">
                <Link className="btn btn-primary" to="/explore">
                  Explorer les livres
                  <span aria-hidden="true">→</span>
                </Link>

                <Link className="btn btn-secondary" to="/recommendations">
                  Voir mes suggestions
                </Link>
              </div>
            </div>

            <div className="hero-art" aria-hidden="true">
              <div className="hero-art-circle" />
              <div className="hero-book hero-book-one">
                <span>BOOKWISE</span>
                <strong>Découvrir</strong>
                <small>VOTRE PROCHAINE HISTOIRE</small>
              </div>
              <div className="hero-book hero-book-two">
                <span>LE PLAISIR DE</span>
                <strong>Lire</strong>
                <small>EXPLOREZ PLUS</small>
              </div>
              <div className="hero-art-badge">✦ À chaque lecteur son livre</div>
            </div>
          </div>
        </section>

        {!loading && hasTastes && profile && (
          <Shelf
            title="Pour vous"
            intro="Des suggestions inspirées de vos lectures et de vos goûts."
            load={(signal) => getProfileRecommendations(profile.id, 4, signal)}
            link={{ to: '/recommendations', label: 'Tout voir' }}
          />
        )}

        <Shelf
          title="Les livres du moment"
          intro="Les titres que les lecteurs aiment le plus."
          load={(signal) => getPopularBooks(4, 0, signal)}
          link={{ to: '/explore', label: 'Explorer le catalogue' }}
        />

        <section className="features-section">
          <div className="container">
            <div className="section-heading">
              <span className="section-eyebrow">POURQUOI BOOKWISE ?</span>

              <h2>Une nouvelle façon de choisir ses livres</h2>

              <p>Moins de hasard, plus de plaisir de lecture.</p>
            </div>

            <div className="features-grid">
              {features.map((feature) => (
                <article className="feature-card card" key={feature.title}>
                  <span className="feature-icon" aria-hidden="true">
                    {feature.icon}
                  </span>

                  <h3>{feature.title}</h3>

                  <p>{feature.description}</p>
                </article>
              ))}
            </div>
          </div>
        </section>
      </main>
    </div>
  )
}

export default HomePage
