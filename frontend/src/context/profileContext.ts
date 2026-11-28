import { createContext, useContext } from 'react'
import type { LibraryItem, Profile, ShelfStatus } from '../types/api'

export interface ProfileContextValue {
  /** Local profile, or null until the first favorite/rating/preference. */
  profile: Profile | null
  library: LibraryItem[]
  favorites: ReadonlySet<string>
  ratings: Readonly<Record<string, number>>
  loading: boolean
  error: string | null
  toggleFavorite: (isbn: string) => Promise<void>
  rate: (isbn: string, rating: number | null) => Promise<void>
  setStatus: (isbn: string, status: ShelfStatus | null) => Promise<void>
  statuses: Readonly<Record<string, ShelfStatus>>
  saveName: (name: string) => Promise<void>
  savePreferences: (
    authors: string[],
    keywords: string[],
  ) => Promise<void>
  linkM3User: (userId: number | null) => Promise<void>
  forgetProfile: () => Promise<void>
}

export const ProfileContext = createContext<ProfileContextValue | null>(
  null,
)

export function useProfile(): ProfileContextValue {
  const value = useContext(ProfileContext)

  if (!value) {
    throw new Error('useProfile must be used inside <ProfileProvider>')
  }

  return value
}
