/**
 * BookWise AI — HTTP client.
 *
 * Development: /api is forwarded to the backend by the Vite proxy.
 * Error messages exposed to the interface are always plain language;
 * technical details stay in `ApiError.detail` (developer console only).
 */

import type {
  Book,
  BookPage,
  BookSearchParams,
  CoverResolution,
  DiscoveryResponse,
  LibraryItem,
  Profile,
  RecommendationParams,
  RecommendationResponse,
  ShelfStatus,
  SimilarResponse,
} from '../types/api'

const API_BASE_URL = '/api'

export class ApiError extends Error {
  readonly status: number
  /** Raw technical detail, never displayed to users. */
  readonly detail: string | null

  constructor(message: string, status: number, detail: string | null = null) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
  }
}

function friendlyMessage(status: number): string {
  if (status === 404) return 'Nous n’avons pas trouvé ce que vous cherchez.'
  if (status === 422 || status === 400) {
    return 'Les informations saisies ne sont pas valides.'
  }
  if (status === 429) {
    return 'Trop de demandes en peu de temps. Réessayez dans un instant.'
  }
  return 'Un problème est survenu. Veuillez réessayer.'
}

interface RequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'
  body?: unknown
  signal?: AbortSignal
}

export async function request<T>(
  endpoint: string,
  { method = 'GET', body, signal }: RequestOptions = {},
): Promise<T> {
  const headers: Record<string, string> = {
    Accept: 'application/json',
  }

  if (body !== undefined) {
    headers['Content-Type'] = 'application/json'
  }

  let response: Response

  try {
    response = await fetch(`${API_BASE_URL}${endpoint}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
      signal,
    })
  } catch (reason) {
    if (signal?.aborted) throw reason
    throw new ApiError(
      'Connexion impossible. Vérifiez votre connexion Internet puis réessayez.',
      0,
      reason instanceof Error ? reason.message : null,
    )
  }

  if (!response.ok) {
    let detail: string | null = null

    try {
      const errorBody: unknown = await response.json()

      if (
        typeof errorBody === 'object' &&
        errorBody !== null &&
        'detail' in errorBody &&
        typeof errorBody.detail === 'string'
      ) {
        detail = errorBody.detail
      }
    } catch {
      // No JSON body: the status alone is enough.
    }

    if (import.meta.env.DEV) {
      console.debug('API error', response.status, endpoint, detail)
    }

    throw new ApiError(
      friendlyMessage(response.status),
      response.status,
      detail,
    )
  }

  if (response.status === 204) {
    return undefined as T
  }

  return (await response.json()) as T
}

/**
 * GET /api/books
 */
export async function getBooks(
  params: BookSearchParams = {},
  signal?: AbortSignal,
): Promise<BookPage> {
  const query = new URLSearchParams()

  if (params.page !== undefined) {
    query.set('page', String(params.page))
  }

  if (params.page_size !== undefined) {
    query.set('page_size', String(params.page_size))
  }

  if (params.q !== undefined && params.q !== null) {
    query.set('q', params.q)
  }

  if (params.sort && params.sort !== 'relevance') {
    query.set('sort', params.sort)
  }

  if (params.author) {
    query.set('author', params.author)
  }

  const suffix = query.toString()
  const endpoint = suffix ? `/books?${suffix}` : '/books'

  return request<BookPage>(endpoint, { signal })
}

/**
 * GET /api/books/{isbn}
 */
export async function getBookByIsbn(
  isbn: string,
  signal?: AbortSignal,
): Promise<Book> {
  return request<Book>(`/books/${encodeURIComponent(isbn)}`, {
    signal,
  })
}

/**
 * GET /api/books/{isbn}/similar
 */
export async function getSimilarBooks(
  isbn: string,
  topK = 8,
  signal?: AbortSignal,
): Promise<SimilarResponse> {
  return request<SimilarResponse>(
    `/books/${encodeURIComponent(isbn)}/similar?top_k=${topK}`,
    { signal },
  )
}

/**
 * GET /api/recommendations/{user_id}
 */
export async function getRecommendations(
  params: RecommendationParams,
  signal?: AbortSignal,
): Promise<RecommendationResponse> {
  const query = new URLSearchParams()

  if (params.top_k !== undefined) {
    query.set('top_k', String(params.top_k))
  }

  const suffix = query.toString()

  return request<RecommendationResponse>(
    `/recommendations/${encodeURIComponent(String(params.user_id))}${
      suffix ? `?${suffix}` : ''
    }`,
    { signal },
  )
}

/**
 * GET /api/recommendations/popular
 */
export async function getPopularBooks(
  topK = 12,
  offset = 0,
  signal?: AbortSignal,
): Promise<DiscoveryResponse> {
  return request<DiscoveryResponse>(
    `/recommendations/popular?top_k=${topK}&offset=${offset}`,
    { signal },
  )
}

/* ---------------------------------------------------------------
 * Profiles (local anonymous profile identified by a random id)
 * ------------------------------------------------------------- */

export function createProfile(displayName?: string): Promise<Profile> {
  return request<Profile>('/profiles', {
    method: 'POST',
    body: { display_name: displayName ?? null },
  })
}

export function getProfile(
  profileId: string,
  signal?: AbortSignal,
): Promise<Profile> {
  return request<Profile>(`/profiles/${profileId}`, { signal })
}

export function updateProfile(
  profileId: string,
  changes: { display_name?: string | null; m3_user_id?: number | null },
): Promise<Profile> {
  return request<Profile>(`/profiles/${profileId}`, {
    method: 'PATCH',
    body: changes,
  })
}

export function putPreferences(
  profileId: string,
  preferences: { authors: string[]; keywords: string[] },
): Promise<Profile> {
  return request<Profile>(`/profiles/${profileId}/preferences`, {
    method: 'PUT',
    body: preferences,
  })
}

export function deleteProfile(profileId: string): Promise<void> {
  return request<void>(`/profiles/${profileId}`, { method: 'DELETE' })
}

export function getLibrary(
  profileId: string,
  signal?: AbortSignal,
): Promise<LibraryItem[]> {
  return request<LibraryItem[]>(`/profiles/${profileId}/library`, {
    signal,
  })
}

export function addFavorite(
  profileId: string,
  isbn: string,
): Promise<void> {
  return request<void>(
    `/profiles/${profileId}/favorites/${encodeURIComponent(isbn)}`,
    { method: 'PUT' },
  )
}

export function removeFavorite(
  profileId: string,
  isbn: string,
): Promise<void> {
  return request<void>(
    `/profiles/${profileId}/favorites/${encodeURIComponent(isbn)}`,
    { method: 'DELETE' },
  )
}

export function setShelf(
  profileId: string,
  isbn: string,
  status: ShelfStatus,
): Promise<void> {
  return request<void>(
    `/profiles/${profileId}/shelf/${encodeURIComponent(isbn)}`,
    { method: 'PUT', body: { status } },
  )
}

export function removeShelf(
  profileId: string,
  isbn: string,
): Promise<void> {
  return request<void>(
    `/profiles/${profileId}/shelf/${encodeURIComponent(isbn)}`,
    { method: 'DELETE' },
  )
}

export function setRating(
  profileId: string,
  isbn: string,
  rating: number,
): Promise<void> {
  return request<void>(
    `/profiles/${profileId}/ratings/${encodeURIComponent(isbn)}`,
    { method: 'PUT', body: { rating } },
  )
}

export function removeRating(
  profileId: string,
  isbn: string,
): Promise<void> {
  return request<void>(
    `/profiles/${profileId}/ratings/${encodeURIComponent(isbn)}`,
    { method: 'DELETE' },
  )
}

export function getProfileRecommendations(
  profileId: string,
  topK = 12,
  signal?: AbortSignal,
): Promise<DiscoveryResponse> {
  return request<DiscoveryResponse>(
    `/profiles/${profileId}/recommendations?top_k=${topK}`,
    { signal },
  )
}

/**
 * GET /api/covers/{isbn}
 *
 * Resolved at most once per ISBN per session
 * (the promise is memoised, failures included).
 */
const coverRequests = new Map<string, Promise<string | null>>()

export function resolveCoverUrl(isbn: string): Promise<string | null> {
  let pending = coverRequests.get(isbn)

  if (!pending) {
    pending = request<CoverResolution>(
      `/covers/${encodeURIComponent(isbn)}`,
    )
      .then((result) => result.url)
      .catch(() => null)
    coverRequests.set(isbn, pending)
  }

  return pending
}
