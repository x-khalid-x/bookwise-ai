import { vi } from 'vitest'
import type { ProfileContextValue } from '../context/profileContext'

export function profileValue(
  overrides: Partial<ProfileContextValue> = {},
): ProfileContextValue {
  return {
    profile: null,
    library: [],
    favorites: new Set<string>(),
    ratings: {},
    statuses: {},
    loading: false,
    error: null,
    toggleFavorite: vi.fn().mockResolvedValue(undefined),
    rate: vi.fn().mockResolvedValue(undefined),
    setStatus: vi.fn().mockResolvedValue(undefined),
    saveName: vi.fn().mockResolvedValue(undefined),
    savePreferences: vi.fn().mockResolvedValue(undefined),
    linkM3User: vi.fn().mockResolvedValue(undefined),
    forgetProfile: vi.fn().mockResolvedValue(undefined),
    ...overrides,
  }
}