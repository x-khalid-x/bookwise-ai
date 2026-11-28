import { useCallback, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import { ApiError } from '../services/api'
import {
  addFavorite,
  createProfile,
  deleteProfile,
  getLibrary,
  getProfile,
  putPreferences,
  removeFavorite,
  removeRating,
  removeShelf,
  setRating,
  setShelf,
  updateProfile,
} from '../services/profileApi'
import type { LibraryItem, Profile, ShelfStatus } from '../types/api'
import { ProfileContext } from './profileContext'
import type { ProfileContextValue } from './profileContext'

const STORAGE_KEY = 'bookwise.profile'

function readStoredId(): string | null {
  try {
    return window.localStorage.getItem(STORAGE_KEY)
  } catch {
    return null
  }
}

function storeId(id: string | null): void {
  try {
    if (id) {
      window.localStorage.setItem(STORAGE_KEY, id)
    } else {
      window.localStorage.removeItem(STORAGE_KEY)
    }
  } catch {
    // Storage unavailable: the profile lives for this session only.
  }
}

function message(reason: unknown): string {
  return reason instanceof Error
    ? reason.message
    : 'Une erreur inattendue est survenue.'
}

export default function ProfileProvider({
  children,
}: {
  children: ReactNode
}) {
  const [profile, setProfile] = useState<Profile | null>(null)
  const [library, setLibrary] = useState<LibraryItem[]>([])
  const [loading, setLoading] = useState<boolean>(
    () => readStoredId() !== null,
  )
  const [error, setError] = useState<string | null>(null)

  const reload = useCallback(async (id: string) => {
    const [loaded, items] = await Promise.all([
      getProfile(id),
      getLibrary(id),
    ])
    setProfile(loaded)
    setLibrary(items)
  }, [])

  useEffect(() => {
    const id = readStoredId()
    if (!id) return

    Promise.all([getProfile(id), getLibrary(id)])
      .then(([loaded, items]) => {
        setProfile(loaded)
        setLibrary(items)
      })
      .catch((reason: unknown) => {
        if (reason instanceof ApiError && reason.status === 404) {
          storeId(null)
        } else {
          setError(message(reason))
        }
      })
      .finally(() => setLoading(false))
  }, [])

  const ensure = useCallback(async (): Promise<Profile> => {
    if (profile) return profile
    const created = await createProfile()
    storeId(created.id)
    setProfile(created)
    return created
  }, [profile])

  const run = useCallback(
    async (action: (id: string) => Promise<unknown>) => {
      try {
        setError(null)
        const current = await ensure()
        await action(current.id)
        await reload(current.id)
      } catch (reason) {
        setError(message(reason))
        throw reason
      }
    },
    [ensure, reload],
  )

  const favorites = useMemo(
    () => new Set(library.filter((i) => i.favorite).map((i) => i.isbn)),
    [library],
  )

  const ratings = useMemo(() => {
    const result: Record<string, number> = {}
    for (const item of library) {
      if (item.rating !== null) result[item.isbn] = item.rating
    }
    return result
  }, [library])

  const statuses = useMemo(() => {
    const result: Record<string, ShelfStatus> = {}
    for (const item of library) {
      if (item.status) result[item.isbn] = item.status
    }
    return result
  }, [library])

  const value = useMemo<ProfileContextValue>(
    () => ({
      profile,
      library,
      favorites,
      ratings,
      statuses,
      loading,
      error,
      toggleFavorite: (isbn) =>
        run((id) =>
          favorites.has(isbn)
            ? removeFavorite(id, isbn)
            : addFavorite(id, isbn),
        ),
      rate: (isbn, rating) =>
        run((id) =>
          rating === null
            ? removeRating(id, isbn)
            : setRating(id, isbn, rating),
        ),
      setStatus: (isbn, status) =>
        run((id) =>
          status === null ? removeShelf(id, isbn) : setShelf(id, isbn, status),
        ),
      saveName: (name) =>
        run((id) => updateProfile(id, { display_name: name || null })),
      savePreferences: (authors, keywords) =>
        run((id) => putPreferences(id, { authors, keywords })),
      linkM3User: (userId) =>
        run((id) => updateProfile(id, { m3_user_id: userId })),
      forgetProfile: async () => {
        if (profile) {
          await deleteProfile(profile.id).catch(() => undefined)
        }
        storeId(null)
        setProfile(null)
        setLibrary([])
      },
    }),
    [profile, library, favorites, ratings, statuses, loading, error, run],
  )

  return (
    <ProfileContext.Provider value={value}>
      {children}
    </ProfileContext.Provider>
  )
}
