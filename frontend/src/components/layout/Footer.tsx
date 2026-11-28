import { Link } from 'react-router-dom'
import './Footer.css'

const navigation = [
  { label: 'Accueil', href: '/' },
  { label: 'Explorer les livres', href: '/explore' },
  { label: 'Pour vous', href: '/recommendations' },
  { label: 'Ma bibliothèque', href: '/library' },
]

const CURRENT_YEAR = new Date().getFullYear()

export default function Footer() {

  return (
    <footer className="site-footer">
      <div className="container">
        <div className="footer-main">
          <div className="footer-about">
            <Link
              className="footer-brand"
              to="/"
              aria-label="BookWise AI — Accueil"
            >
              <span className="footer-logo" aria-hidden="true">
                <svg
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                >
                  <path d="M12 7v14" />
                  <path d="M3 18V5a2 2 0 0 1 2-2h3a4 4 0 0 1 4 4" />
                  <path d="M21 18V5a2 2 0 0 0-2-2h-3a4 4 0 0 0-4 4" />
                  <path d="M3 18a2 2 0 0 1 2-2h3a4 4 0 0 1 4 4" />
                  <path d="M21 18a2 2 0 0 0-2-2h-3a4 4 0 0 0-4 4" />
                </svg>
              </span>
              <span>
                BookWise <strong>AI</strong>
              </span>
            </Link>

            <p className="footer-description">
              Trouvez votre prochaine lecture et gardez
              une trace de tous vos livres.
            </p>
          </div>

          <nav
            className="footer-column"
            aria-label="Navigation du pied de page"
          >
            <h2>Navigation</h2>

            {navigation.map((item) => (
              <Link key={item.href} to={item.href}>
                {item.label}
              </Link>
            ))}
          </nav>

          <div className="footer-column">
            <h2>BookWise</h2>
            <Link to="/about">À propos</Link>
            <Link to="/about#confidentialite">Confidentialité</Link>
            <Link to="/profile">Mon profil</Link>
          </div>
        </div>

        <div className="footer-bottom">
          <p>
            © {CURRENT_YEAR} BookWise AI. Tous droits réservés.
          </p>

          <p>
            Couvertures : Open Library et Google Books.
          </p>
        </div>
      </div>
    </footer>
  )
}
