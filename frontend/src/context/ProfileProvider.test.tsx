import { useEffect } from 'react'
import { act, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import type { LibraryItem, Profile } from '../types/api'
import ProfileProvider from './ProfileProvider'
import { useProfile } from './profileContext'

const api = vi.hoisted(() => ({
  createProfile: vi.fn(),
  getProfile: vi.fn(),
  getLibrary: vi.fn(),
  addFavorite: vi.fn(),
  removeFavorite: vi.fn(),
  setRating: vi.fn(),
  removeRating: vi.fn(),
  putPreferences: vi.fn(),
  updateProfile: vi.fn(),
  deleteProfile: vi.fn(),
}))

vi.mock('../services/api', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../services/api')>()),
  ...api,
}))

const profile: Profile = {
  id: 'a'.repeat(32),
  display_name: null,
  m3_user_id: null,
  authors: [],
  keywords: [],
  created_at: '2026-01-01',
  favorites_count: 0,
  ratings_count: 0,
  shelf_count: 0,
}

const item: LibraryItem = {
  isbn: '123',
  title: 'Dune',
  author: 'Herbert',
  publisher: 'Ace',
  rating: 5,
  favorite: true,
  status: null,
}

const holder = {} as { current: ReturnType<typeof useProfile> }

function Probe() {
  const latest = useProfile()
  useEffect(() => {
    holder.current = latest
  })
  return (
    <p>
      {latest.loading ? 'loading' : 'ready'}:
      {latest.favorites.size}:{latest.ratings['123'] ?? '-'}
    </p>
  )
}

function mount() {
  return render(
    <ProfileProvider>
      <Probe />
    </ProfileProvider>,
  )
}

describe('ProfileProvider', () => {
  beforeEach(() => {
    Object.values(api).forEach((mock) => mock.mockReset())
    api.createProfile.mockResolvedValue(profile)
    api.getProfile.mockResolvedValue(profile)
    api.getLibrary.mockResolvedValue([])
  })

  it('does not create a profile before the first action', async () => {
    mount()

    expect(await screen.findByText('ready:0:-')).toBeVisible()
    expect(api.createProfile).not.toHaveBeenCalled()
  })

  it('creates the profile lazily and stores its id', async () => {
    mount()
    api.getLibrary.mockResolvedValue([item])

    await act(() => holder.current.toggleFavorite('123'))

    expect(api.createProfile).toHaveBeenCalledTimes(1)
    expect(api.addFavorite).toHaveBeenCalledWith(profile.id, '123')
    expect(window.localStorage.getItem('bookwise.profile')).toBe(profile.id)
    await waitFor(() => expect(screen.getByText('ready:1:5')).toBeVisible())
  })

  it('restores a stored profile and its library', async () => {
    window.localStorage.setItem('bookwise.profile', profile.id)
    api.getLibrary.mockResolvedValue([item])

    mount()

    expect(await screen.findByText('ready:1:5')).toBeVisible()
    expect(api.getProfile).toHaveBeenCalledWith(profile.id)
  })

  it('forgets a stored profile that no longer exists', async () => {
    const { ApiError } = await import('../services/api')
    window.localStorage.setItem('bookwise.profile', profile.id)
    api.getProfile.mockRejectedValue(new ApiError('Profile not found', 404))

    mount()

    expect(await screen.findByText('ready:0:-')).toBeVisible()
    expect(window.localStorage.getItem('bookwise.profile')).toBeNull()
  })

  it('removes the profile and the stored id', async () => {
    window.localStorage.setItem('bookwise.profile', profile.id)
    api.getLibrary.mockResolvedValue([item])
    api.deleteProfile.mockResolvedValue(undefined)
    mount()
    await screen.findByText('ready:1:5')

    await act(() => holder.current.forgetProfile())

    expect(api.deleteProfile).toHaveBeenCalledWith(profile.id)
    expect(window.localStorage.getItem('bookwise.profile')).toBeNull()
    expect(screen.getByText('ready:0:-')).toBeVisible()
  })
})
