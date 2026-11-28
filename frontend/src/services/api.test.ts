import { afterEach, describe, expect, it, vi } from 'vitest'
import {
  ApiError,
  addFavorite,
  getBookByIsbn,
  getBooks,
  setRating,
} from './api'

function mockFetch(status: number, body?: unknown) {
  const fetchMock = vi.fn().mockResolvedValue({
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  })
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('api client', () => {
  it('builds the catalog query string', async () => {
    const fetchMock = mockFetch(200, { items: [] })

    await getBooks({ page: 2, page_size: 12, q: 'harry potter' })

    expect(fetchMock.mock.calls[0][0]).toBe(
      '/api/books?page=2&page_size=12&q=harry+potter',
    )
  })

  it('sends sort and author filters only when set', async () => {
    const fetchMock = mockFetch(200, { items: [] })

    await getBooks({ sort: 'relevance' })
    await getBooks({ sort: 'title', author: 'Tolkien' })

    expect(fetchMock.mock.calls[0][0]).toBe('/api/books')
    expect(fetchMock.mock.calls[1][0]).toBe(
      '/api/books?sort=title&author=Tolkien',
    )
  })

  it('turns API errors into plain language and keeps the detail aside', async () => {
    mockFetch(404, { detail: 'Book not found' })

    await expect(getBookByIsbn('0')).rejects.toMatchObject({
      name: 'ApiError',
      status: 404,
      message: 'Nous n’avons pas trouvé ce que vous cherchez.',
      detail: 'Book not found',
    })
  })

  it('never exposes technical text for server errors', async () => {
    mockFetch(500, { detail: 'Traceback: sqlite3.OperationalError' })

    const error = await getBookByIsbn('0').catch((reason: unknown) => reason)
    expect(error).toBeInstanceOf(ApiError)
    expect((error as ApiError).message).toBe(
      'Un problème est survenu. Veuillez réessayer.',
    )
    expect((error as ApiError).message).not.toMatch(/sqlite|Traceback/i)
  })

  it('explains a network failure', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockRejectedValue(new TypeError('Failed to fetch')),
    )

    await expect(getBooks()).rejects.toMatchObject({
      status: 0,
      message:
        'Connexion impossible. Vérifiez votre connexion Internet puis réessayez.',
    })
  })

  it('handles empty 204 responses and sends JSON bodies', async () => {
    const fetchMock = mockFetch(204)

    await expect(addFavorite('p', '123')).resolves.toBeUndefined()
    await setRating('p', '123', 5)

    expect(fetchMock.mock.calls[0][1].method).toBe('PUT')
    expect(fetchMock.mock.calls[1][1].body).toBe('{"rating":5}')
    expect(fetchMock.mock.calls[1][1].headers['Content-Type']).toBe(
      'application/json',
    )
  })
})
