import { useState } from 'react'
import { Link, NavLink } from 'react-router-dom'
import './Navbar.css'

const navigation = [
  { label: 'Accueil', href: '/' },
  { label: 'Explorer', href: '/explore' },
  { label: 'Pour vous', href: '/recommendations' },
  { label: 'Ma bibliothèque', href: '/library' },
  { label: 'Mon profil', href: '/profile' },
]

export default function Navbar() {
  const [menuOpen, setMenuOpen] = useState(false)

  return (
    <header className="site-header">
      <div className="container navbar">
        <Link
          className="navbar-brand"
          to="/"
          aria-label="BookWise AI — Accueil"
        >
          <span className="navbar-logo" aria-hidden="true">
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
          <span className="navbar-brand-text">
            BookWise <strong>AI</strong>
          </span>
        </Link>

        <button
          type="button"
          className="navbar-toggle"
          aria-label={
            menuOpen ? 'Fermer le menu' : 'Ouvrir le menu'
          }
          aria-expanded={menuOpen}
          aria-controls="navbar-links"
          onClick={() => setMenuOpen(!menuOpen)}
        >
          <span />
          <span />
          <span />
        </button>

        <nav
          id="navbar-links"
          className={
            menuOpen
              ? 'navbar-links navbar-links-open'
              : 'navbar-links'
          }
          aria-label="Navigation principale"
        >
          {navigation.map((item) => (
            <NavLink
              key={item.href}
              to={item.href}
              className="navbar-link"
              onClick={() => setMenuOpen(false)}
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
      </div>
    </header>
  )
}
