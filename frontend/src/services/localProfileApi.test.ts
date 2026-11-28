import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import * as local from './localProfileApi'

function mockFetch(body: unknown) {
  const fetchMock = vi.fn().mockResolvedValue({
    ok: true,
    status: 200,
    json: async () => body,
  })
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

describe('browser-stored profile', () => {
  beforeEach(() => window.localStorage.clear())
  afterEach(() => vi.unstubAllGlobals())

  it('creates a profile with a random 32-character id, kept in the browser', async () => {
    const a = await local.createProfile('  Ada  ')
    expect(a.id).toMatch(/^[0-9a-f]{32}$/)
    expect(a.display_name).toBe('Ada')
    expect(window.localStorage.getItem('bookwise.local.v1')).toContain(a.id)
    expect((await local.createProfile()).id).not.toBe(a.id)
  })

  it('stores favorites, ratings, statuses and preferences', async () => {
    const { id } = await local.createProfile()
    await local.addFavorite(id, '111')
    await local.addFavorite(id, '111')
    await local.addFavorite(id, '222')
    await local.setRating(id, '111', 5)
    await local.setShelf(id, '222', 'reading')
    await local.putPreferences(id, {
      authors: ['Stephen King', 'stephen  king', ' '],
      keywords: ['dragons'],
    })

    const profile = await local.getProfile(id)
    expect(profile).toMatchObject({
      favorites_count: 2,
      ratings_count: 1,
      shelf_count: 1,
      authors: ['Stephen King'],
      keywords: ['dragons'],
      m3_user_id: null,
    })

    await local.removeFavorite(id, '111')
    await local.removeRating(id, '111')
    await local.removeShelf(id, '222')
    expect(await local.getProfile(id)).toMatchObject({
      favorites_count: 1,
      ratings_count: 0,
      shelf_count: 0,
    })
  })

  it('rejects invalid ratings and unknown profiles', async () => {
    const { id } = await local.createProfile()
    await expect(local.setRating(id, '1', 6)).rejects.toMatchObject({ status: 422 })
    await expect(local.setRating(id, '1', 2.5)).rejects.toMatchObject({ status: 422 })
    await expect(local.getProfile('f'.repeat(32))).rejects.toMatchObject({
      status: 404,
    })
  })

  it('builds the library from the catalogue lookup, in a stable order', async () => {
    const { id } = await local.createProfile()
    await local.addFavorite(id, 'A')
    await local.setRating(id, 'B', 4)
    const fetchMock = mockFetch([
      { isbn: 'B', title: 'B', author: '', publisher: '', cover_url: '', cover_large_url: '' },
      { isbn: 'A', title: 'A', author: '', publisher: '', cover_url: '', cover_large_url: '' },
    ])

    const library = await local.getLibrary(id)

    expect(JSON.parse(fetchMock.mock.calls[0][1].body)).toEqual({ isbns: ['A', 'B'] })
    expect(library.find((b) => b.isbn === 'A')).toMatchObject({ favorite: true, rating: null })
    expect(library.find((b) => b.isbn === 'B')).toMatchObject({ favorite: false, rating: 4 })
  })

  it('does not call the server for an empty library', async () => {
    const { id } = await local.createProfile()
    const fetchMock = mockFetch([])
    expect(await local.getLibrary(id)).toEqual([])
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('sends only the tastes to the server for suggestions', async () => {
    const { id } = await local.createProfile()
    await local.addFavorite(id, 'A')
    await local.setRating(id, 'B', 5)
    const fetchMock = mockFetch({ strategy: 'content', items: [] })

    await local.getProfileRecommendations(id, 8)

    const [url, init] = fetchMock.mock.calls[0]
    expect(url).toBe('/api/recommendations/for-profile')
    expect(init.method).toBe('POST')
    expect(JSON.parse(init.body)).toEqual({
      favorites: ['A'],
      ratings: { B: 5 },
      authors: [],
      keywords: [],
      top_k: 8,
    })
  })

  it('erases everything on delete', async () => {
    const { id } = await local.createProfile()
    await local.deleteProfile(id)
    expect(window.localStorage.getItem('bookwise.local.v1')).toBeNull()
    await expect(local.getProfile(id)).rejects.toMatchObject({ status: 404 })
  })
})
