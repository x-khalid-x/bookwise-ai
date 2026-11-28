import { Link } from 'react-router-dom'
import { useDocumentTitle } from '../hooks/useDocumentTitle'

export default function NotFoundPage() {
  useDocumentTitle('Page introuvable')

  return (
    <main id="main-content" className="container page-placeholder">
      <h1>404 — Page introuvable</h1>
      <p>La page demandée n'existe pas.</p>
      <Link className="btn btn-primary" to="/">
        Retour à l'accueil
      </Link>
    </main>
  )
}
