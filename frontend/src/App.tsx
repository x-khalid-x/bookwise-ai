import { lazy, Suspense } from 'react'
import { Routes, Route } from 'react-router-dom'

import Navbar from './components/layout/Navbar'
import Footer from './components/layout/Footer'

import HomePage from './pages/HomePage'
import ExplorePage from './pages/ExplorePage'
import RecommendationsPage from './pages/RecommendationsPage'
import BookDetailsPage from './pages/BookDetailsPage'
import AboutPage from './pages/AboutPage'
import LibraryPage from './pages/LibraryPage'
import ProfilePage from './pages/ProfilePage'
import NotFoundPage from './pages/NotFoundPage'

import './App.css'

// Developer-only diagnostic page: not part of the production bundle.
const DevDemoPage = import.meta.env.DEV
  ? lazy(() => import('./pages/DevDemoPage'))
  : null

function App() {
  return (
    <div className="app-shell">
      <Navbar />

      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/explore" element={<ExplorePage />} />
        <Route
          path="/books/:isbn"
          element={<BookDetailsPage />}
        />
        <Route
          path="/recommendations"
          element={<RecommendationsPage />}
        />
        <Route path="/library" element={<LibraryPage />} />
        <Route path="/profile" element={<ProfilePage />} />
        <Route path="/about" element={<AboutPage />} />
        {DevDemoPage && (
          <Route
            path="/dev/demo"
            element={
              <Suspense fallback={null}>
                <DevDemoPage />
              </Suspense>
            }
          />
        )}
        <Route path="*" element={<NotFoundPage />} />
      </Routes>

      <Footer />
    </div>
  )
}

export default App
