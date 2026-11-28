import { Link } from 'react-router-dom'
import './pages.css'
import { useDocumentTitle } from '../hooks/useDocumentTitle'

export default function AboutPage() {
  useDocumentTitle('À propos')

  return (
    <main id="main-content" className="container page about">
      <header className="page-header">
        <span className="section-eyebrow">À PROPOS</span>
        <h1>Le plaisir de trouver le bon livre</h1>
        <p>
          BookWise AI aide chaque lecteur à découvrir des livres qui lui
          ressemblent, et à garder une trace de ses lectures.
        </p>
      </header>

      <section className="page-section">
        <h2>Notre mission</h2>
        <p>
          Il existe des centaines de milliers de livres, et peu de temps pour
          lire. Nous voulons rendre la découverte simple : moins de hasard,
          plus de lectures qui comptent pour vous.
        </p>
      </section>

      <section className="page-section">
        <h2>Comment sont choisies vos suggestions ?</h2>
        <ul className="about-list">
          <li>
            Vos <strong>favoris</strong> et vos <strong>notes</strong>
            indiquent ce que vous aimez.
          </li>
          <li>
            Vos <strong>préférences</strong> (auteurs, thèmes) nous donnent
            un point de départ, même pour une première visite.
          </li>
          <li>
            Nous cherchons des livres dans le même univers, ou appréciés par
            des lecteurs aux goûts proches des vôtres, et nous vous disons
            toujours pourquoi.
          </li>
          <li>
            Tant que nous ne vous connaissons pas, nous vous montrons les
            livres que les lecteurs aiment le plus.
          </li>
        </ul>
      </section>

      <section className="page-section" id="confidentialite">
        <h2>Confidentialité</h2>
        <ul className="about-list">
          <li>
            Pas de compte ni de mot de passe : votre profil est un simple
            profil local, associé à votre navigateur.
          </li>
          <li>
            Nous conservons uniquement vos favoris, notes, statuts de lecture
            et préférences, pour personnaliser votre expérience.
          </li>
          <li>
            Vous pouvez tout effacer à tout moment depuis{' '}
            <Link to="/profile#donnees">Mon profil</Link>.
          </li>
          <li>Nous ne revendons aucune donnée.</li>
        </ul>
      </section>

      <section className="page-section">
        <h2>Informations utiles</h2>
        <ul className="about-list">
          <li>
            Le catalogue provient d’un jeu de données public de lecteurs ;
            il est ancien et ne contient ni résumé ni année de publication.
          </li>
          <li>
            Les couvertures sont fournies par Open Library et Google Books.
            Lorsqu’une couverture n’est pas disponible, une couverture de
            remplacement s’affiche.
          </li>
          <li>
            Les suggestions sont des idées de lecture, pas des certitudes :
            n’hésitez pas à explorer au-delà.
          </li>
        </ul>
        <p>
          <Link className="btn btn-primary" to="/explore">
            Explorer le catalogue
          </Link>
        </p>
      </section>
    </main>
  )
}
