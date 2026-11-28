import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { profileValue } from '../../test/profileValue'
import Wrapper from '../../test/Wrapper'
import BookCard from './BookCard'

const resolveCoverUrl = vi.fn()

vi.mock('../../services/api', () => ({
  resolveCoverUrl: (isbn: string) => resolveCoverUrl(isbn),
}))

const book = {
  isbn: '000458726X',
  title: 'Un livre',
  author: 'Une autrice',
  publisher: 'Un éditeur',
  cover_url: 'https://covers.openlibrary.org/b/isbn/000458726x-M.jpg',
  cover_large_url: 'https://covers.openlibrary.org/b/isbn/000458726x-L.jpg',
}

function renderCard(item = book) {
  return render(
    <Wrapper value={profileValue()}>
      <BookCard book={item} />
    </Wrapper>,
  )
}

describe('BookCard', () => {
  beforeEach(() => {
    resolveCoverUrl.mockReset()
    resolveCoverUrl.mockResolvedValue(null)
  })

  it('shows the book data and links to its details', () => {
    renderCard()

    expect(screen.getByRole('heading', { name: 'Un livre' })).toBeVisible()
    expect(screen.getByText('Une autrice')).toBeVisible()
    expect(
      screen.getAllByRole('link', { name: /Un livre|détails/i })[0],
    ).toHaveAttribute('href', '/books/000458726X')
  })

  it('canonicalises a lower-case x ISBN-10 in the cover URL', () => {
    renderCard()

    const image = screen.getByRole('img', { name: /Couverture de Un livre/ })
    expect(image).toHaveAttribute(
      'src',
      'https://covers.openlibrary.org/b/isbn/000458726X-M.jpg',
    )
  })

  it('falls back to the next source, then asks the resolver once', async () => {
    renderCard()

    fireEvent.error(screen.getByRole('img', { name: /Couverture de/ }))
    fireEvent.error(screen.getByRole('img', { name: /Couverture de/ }))

    await waitFor(() => expect(resolveCoverUrl).toHaveBeenCalledTimes(1))
    expect(resolveCoverUrl).toHaveBeenCalledWith('000458726X')
  })

  it('uses the resolved cover when the resolver finds one', async () => {
    resolveCoverUrl.mockResolvedValue('https://books.google.com/x')
    renderCard()

    fireEvent.error(screen.getByRole('img', { name: /Couverture de/ }))
    fireEvent.error(screen.getByRole('img', { name: /Couverture de/ }))

    const image = await screen.findByRole('img', { name: /Couverture de/ })
    expect(image).toHaveAttribute('src', 'https://books.google.com/x')
  })

  it('shows an elegant fallback cover when nothing works', async () => {
    renderCard({ ...book, cover_url: '', cover_large_url: '' })

    expect(
      await screen.findByRole('img', { name: /Couverture non disponible/ }),
    ).toBeVisible()
    expect(screen.getByText('Couverture non disponible')).toBeVisible()
    expect(resolveCoverUrl).toHaveBeenCalledTimes(1)
  })
})
