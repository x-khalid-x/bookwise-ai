/**
 * Browser-stored profile (public cloud demo).
 *
 * Same functions as the server profile API, but favorites, ratings, reading
 * statuses and preferences live in this browser's localStorage; the server is
 * only asked for catalogue data and suggestions, and stores nothing.
 */

import type {
  DiscoveryResponse,
  LibraryItem,
  Profile,
  ShelfStatus,
} from '../types/api'
import { ApiError, request } from './api'

const KEY = 'bookwise.local.v1'

interface Stored {
  id: string
  display_name: string | null
  authors: string[]
  keywords: string[]
  created_at: string
  favorites: string[]
  ratings: Record<string, number>
  shelf: Record<string, ShelfStatus>
}

function read(): Stored | null {
  try {
    const raw = window.localStorage.getItem(KEY)
    return raw ? (JSON.parse(raw) as Stored) : null
  } catch {
    return null
  }
}

function write(data: Stored | null): void {
  try {
    if (data) window.localStorage.setItem(KEY, JSON.stringify(data))
    else window.localStorage.removeItem(KEY)
  } catch {
    // Storage unavailable: nothing can be kept (private mode).
  }
}

function require(id: string): Stored {
  const data = read()
  if (!data || data.id !== id) {
    throw new ApiError('Profil introuvable', 404)
  }
  return data
}

function toProfile(data: Stored): Profile {
  return {
    id: data.id,
    display_name: data.display_name,
    m3_user_id: null,
    authors: data.authors,
    keywords: data.keywords,
    created_at: data.created_at,
    favorites_count: data.favorites.length,
    ratings_count: Object.keys(data.ratings).length,
    shelf_count: Object.keys(data.shelf).length,
  }
}

function clean(values: string[]): string[] {
  const seen = new Set<string>()
  const result: string[] = []
  for (const value of values) {
    const text = value.split(/\s+/).filter(Boolean).join(' ').slice(0, 80)
    if (text && !seen.has(text.toLowerCase())) {
      seen.add(text.toLowerCase())
      result.push(text)
    }
  }
  return result.slice(0, 10)
}

function newId(): string {
  const bytes = new Uint8Array(16)
  window.crypto.getRandomValues(bytes)
  return Array.from(bytes, (b) => b.toString(16).padStart(2, '0')).join('')
}

export async function createProfile(displayName?: string): Promise<Profile> {
  const data: Stored = {
    id: newId(),
    display_name: displayName?.trim().slice(0, 80) || null,
    authors: [],
    keywords: [],
    created_at: new Date().toISOString(),
    favorites: [],
    ratings: {},
    shelf: {},
  }
  write(data)
  return toProfile(data)
}

export async function getProfile(id: string): Promise<Profile> {
  return toProfile(require(id))
}

export async function updateProfile(
  id: string,
  changes: { display_name?: string | null },
): Promise<Profile> {
  const data = require(id)
  if ('display_name' in changes) {
    data.display_name = changes.display_name?.trim().slice(0, 80) || null
  }
  write(data)
  return toProfile(data)
}

export async function putPreferences(
  id: string,
  preferences: { authors: string[]; keywords: string[] },
): Promise<Profile> {
  const data = require(id)
  data.authors = clean(preferences.authors)
  data.keywords = clean(preferences.keywords)
  write(data)
  return toProfile(data)
}

export async function deleteProfile(id: string): Promise<void> {
  require(id)
  write(null)
}

export async function addFavorite(id: string, isbn: string): Promise<void> {
  const data = require(id)
  if (!data.favorites.includes(isbn)) data.favorites.unshift(isbn)
  write(data)
}

export async function removeFavorite(id: string, isbn: string): Promise<void> {
  const data = require(id)
  data.favorites = data.favorites.filter((i) => i !== isbn)
  write(data)
}

export async function setRating(
  id: string,
  isbn: string,
  rating: number,
): Promise<void> {
  if (!Number.isInteger(rating) || rating < 1 || rating > 5) {
    throw new ApiError('Note invalide', 422)
  }
  const data = require(id)
  data.ratings[isbn] = rating
  write(data)
}

export async function removeRating(id: string, isbn: string): Promise<void> {
  const data = require(id)
  delete data.ratings[isbn]
  write(data)
}

export async function setShelf(
  id: string,
  isbn: string,
  status: ShelfStatus,
): Promise<void> {
  const data = require(id)
  data.shelf[isbn] = status
  write(data)
}

export async function removeShelf(id: string, isbn: string): Promise<void> {
  const data = require(id)
  delete data.shelf[isbn]
  write(data)
}

export async function getLibrary(
  id: string,
  signal?: AbortSignal,
): Promise<LibraryItem[]> {
  const data = require(id)
  const order = [
    ...new Set([
      ...Object.keys(data.shelf),
      ...data.favorites,
      ...Object.keys(data.ratings),
    ]),
  ]
  if (order.length === 0) return []

  const books = await request<
    Omit<LibraryItem, 'rating' | 'favorite' | 'status'>[]
  >('/books/lookup', { method: 'POST', body: { isbns: order }, signal })

  return books.map((book) => ({
    ...book,
    rating: data.ratings[book.isbn] ?? null,
    favorite: data.favorites.includes(book.isbn),
    status: data.shelf[book.isbn] ?? null,
  }))
}

export function getProfileRecommendations(
  id: string,
  topK = 12,
  signal?: AbortSignal,
): Promise<DiscoveryResponse> {
  const data = require(id)
  // Only well-rated books count as tastes (as on the server).
  return request<DiscoveryResponse>('/recommendations/for-profile', {
    method: 'POST',
    body: {
      favorites: data.favorites.slice(0, 200),
      ratings: data.ratings,
      authors: data.authors,
      keywords: data.keywords,
      top_k: topK,
    },
    signal,
  })
}
