import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import type { ReactElement } from 'react'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { ProfileContext } from '../context/profileContext'
import { profileValue } from '../test/profileValue'
import type { LibraryItem } from '../types/api'
import AboutPage from './AboutPage'
import HomePage from './HomePage'
import LibraryPage from './LibraryPage'
import ProfilePage from './ProfilePage'
import RecommendationsPage from './RecommendationsPage'

const api = vi.hoisted(() => ({
  getPopularBooks: vi.fn(),
  getProfileRecommendations: vi.fn(),
  resolveCoverUrl: vi.fn(),
}))

vi.mock('../services/api', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../services/api')>()),
  ...api,
}))

const item = (isbn: string, over: Partial<LibraryItem> = {}): LibraryItem => ({
  isbn,
  title: `Livre ${isbn}`,
  author: 'Auteur',
  publisher: 'Éditeur',
  cover_url: '',
  cover_large_url: '',
  rating: null,
  favorite: false,
  status: null,
  ...over,
})

const books = {
  strategy: 'popular',
  strategy_label: 'Les livres du moment',
  note: null,
  items: [
    {
      ...item('1'),
      explanation: {
        kind: 'popularity',
        exact: true,
        method: 'M0',
        text: 'Populaire auprès des lecteurs.',
        details: {},
      },
    },
  ],
}

// Words that must never reach a reader.
const TECHNICAL = [
  /\bM[0-3]\b/, /TF-IDF/i, /cosinus/i, /FastAPI/i, /Book-Crossing/i,
  /SQLite/i, /Machine Learning/i, /algorithm/i, /NDCG|Recall@|Precision@/i,
  /\bscore\b/i, /hybride/i, /\bAPI\b/, /soutenance/i, /notebook/i,
]

function renderPage(page: ReactElement, value = profileValue()) {
  return render(
    <MemoryRouter>
      <ProfileContext.Provider value={value}>{page}</ProfileContext.Provider>
    </MemoryRouter>,
  )
}

describe('product pages', () => {
  beforeEach(() => {
    api.getPopularBooks.mockResolvedValue(books)
    api.getProfileRecommendations.mockResolvedValue(books)
    api.resolveCoverUrl.mockResolvedValue(null)
  })

  it('show no technical wording to readers', async () => {
    const profile = {
      id: 'a'.repeat(32),
      display_name: 'Ada',
      m3_user_id: 99,
      authors: [],
      keywords: [],
      created_at: '',
      favorites_count: 1,
      ratings_count: 0,
      shelf_count: 1,
    }
    const value = profileValue({
      profile,
      library: [item('1', { favorite: true, status: 'finished', rating: 4 })],
    })

    for (const page of [
      <HomePage key="HomePage" />,
      <AboutPage key="AboutPage" />,
      <ProfilePage key="ProfilePage" />,
      <LibraryPage key="LibraryPage" />,
      <RecommendationsPage key="RecommendationsPage" />,
    ]) {
      const { container, unmount } = renderPage(page, value)
      await waitFor(() =>
        expect(screen.queryByText(/Chargement/)).not.toBeInTheDocument(),
      )
      for (const pattern of TECHNICAL) {
        expect(container.textContent ?? '').not.toMatch(pattern)
      }
      unmount()
    }
  })

  it('explains a recommendation failure kindly', async () => {
    api.getPopularBooks.mockRejectedValue(new Error('boom'))
    renderPage(<RecommendationsPage key="RecommendationsPage" />)

    expect(
      await screen.findByText(/temporairement indisponibles/),
    ).toBeVisible()
    expect(screen.queryByText(/boom/)).not.toBeInTheDocument()
  })

  it('library tabs filter by reading status and favorites', async () => {
    const value = profileValue({
      library: [
        item('1', { status: 'to_read' }),
        item('2', { status: 'reading' }),
        item('3', { status: 'finished', favorite: true }),
      ],
    })
    renderPage(<LibraryPage key="LibraryPage" />, value)

    expect(screen.getAllByRole('article')).toHaveLength(3)

    await userEvent.click(screen.getByRole('tab', { name: /En cours/ }))
    expect(screen.getAllByRole('article')).toHaveLength(1)
    expect(screen.getByRole('heading', { name: 'Livre 2' })).toBeVisible()

    await userEvent.click(screen.getByRole('tab', { name: /Favoris/ }))
    expect(screen.getByRole('heading', { name: 'Livre 3' })).toBeVisible()

    await userEvent.click(screen.getByRole('tab', { name: /À lire/ }))
    expect(screen.getByRole('heading', { name: 'Livre 1' })).toBeVisible()
  })

  it('invites the reader to discover books when the library is empty', () => {
    renderPage(<LibraryPage key="LibraryPage" />)

    expect(screen.getByText(/bibliothèque est vide/)).toBeVisible()
    expect(
      screen.getByRole('link', { name: 'Découvrir des livres' }),
    ).toHaveAttribute('href', '/explore')
  })

  it('profile lists finished books', () => {
    const value = profileValue({
      library: [item('1', { status: 'finished', rating: 5 })],
    })
    renderPage(<ProfilePage key="ProfilePage" />, value)

    expect(screen.getByRole('link', { name: 'Livre 1' })).toBeVisible()
  })
})
