import { render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { ProfileContext } from '../context/profileContext'
import { profileValue } from '../test/profileValue'
import BookDetailsPage from './BookDetailsPage'
import LibraryPage from './LibraryPage'

const api = vi.hoisted(() => ({
  getBookByIsbn: vi.fn(),
  getSimilarBooks: vi.fn(),
  resolveCoverUrl: vi.fn(),
}))

vi.mock('../services/api', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../services/api')>()),
  ...api,
}))

async function apiError(status: number, message: string) {
  const { ApiError } = await import('../services/api')
  return new ApiError(message, status)
}

function renderDetails() {
  return render(
    <MemoryRouter initialEntries={['/books/123']}>
      <ProfileContext.Provider value={profileValue()}>
        <Routes>
          <Route path="/books/:isbn" element={<BookDetailsPage />} />
        </Routes>
      </ProfileContext.Provider>
    </MemoryRouter>,
  )
}

describe('error states', () => {
  beforeEach(() => {
    api.getSimilarBooks.mockRejectedValue(new Error('none'))
    api.resolveCoverUrl.mockResolvedValue(null)
  })

  it('says a book is missing only when the catalogue says so', async () => {
    api.getBookByIsbn.mockRejectedValue(await apiError(404, 'Introuvable'))
    renderDetails()

    expect(await screen.findByText('Livre introuvable')).toBeVisible()
  })

  it('does not call a book missing when the service is unreachable', async () => {
    api.getBookByIsbn.mockRejectedValue(
      await apiError(0, 'Connexion impossible. Vérifiez votre connexion.'),
    )
    renderDetails()

    expect(
      await screen.findByText('Impossible de charger ce livre'),
    ).toBeVisible()
    expect(screen.queryByText('Livre introuvable')).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Réessayer' })).toBeVisible()
  })

  it('does not claim the library is empty when loading failed', () => {
    render(
      <MemoryRouter>
        <ProfileContext.Provider
          value={profileValue({ error: 'Un problème est survenu.' })}
        >
          <LibraryPage />
        </ProfileContext.Provider>
      </MemoryRouter>,
    )

    expect(
      screen.getByText('Impossible de charger votre bibliothèque'),
    ).toBeVisible()
    expect(screen.queryByText(/bibliothèque est vide/)).not.toBeInTheDocument()
  })
})
