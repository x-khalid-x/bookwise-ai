/**
 * BookWise AI — API contracts.
 *
 * These interfaces mirror the FastAPI
 * OpenAPI schemas validated in cell 165.
 */

export interface Book {
  isbn: string;
  title: string;
  author: string;
  publisher: string;
  cover_url: string;
  cover_large_url: string;
}

export interface BookPage {
  items: Book[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface RecommendationItem {
  isbn: string;
  title: string;
  author: string;
  publisher: string;
  score: number;
  source: string;
  rank_m1?: number | null;
  rank_m2?: number | null;
  cover_url?: string | null;
  cover_large_url?: string | null;
  explanation?: Explanation | null;
}

export interface RecommendationResponse {
  user_id: number;
  top_k: number;
  count: number;
  items: RecommendationItem[];
}

/**
 * Query parameters for GET /api/books.
 */
export interface BookSearchParams {
  page?: number;
  page_size?: number;
  q?: string | null;
  sort?: 'relevance' | 'title' | 'author';
  author?: string | null;
}

export type ShelfStatus = 'to_read' | 'reading' | 'finished';

/**
 * Parameters for GET /api/recommendations/{user_id}.
 */
export interface RecommendationParams {
  user_id: number;
  top_k?: number;
}

/**
 * GET /api/covers/{isbn}
 */
export interface CoverResolution {
  isbn: string;
  status: 'FOUND' | 'NOT_FOUND' | 'ERROR' | 'INVALID';
  url: string | null;
  source: string | null;
}

/**
 * Explanation attached to a recommendation. `exact` is true when the text
 * restates values the engine really computed.
 */
export interface Explanation {
  kind: string;
  exact: boolean;
  method: string;
  text: string;
  details: Record<string, unknown>;
}

export interface DiscoveryItem {
  isbn: string;
  title: string;
  author: string;
  publisher: string;
  cover_url?: string | null;
  cover_large_url?: string | null;
  score?: number | null;
  explanation?: Explanation | null;
}

export interface DiscoveryResponse {
  strategy: 'm3' | 'content' | 'popular';
  strategy_label: string;
  note?: string | null;
  total?: number | null;
  items: DiscoveryItem[];
}

export interface SimilarResponse {
  isbn: string;
  method: string;
  items: DiscoveryItem[];
}

export interface Profile {
  id: string;
  display_name: string | null;
  m3_user_id: number | null;
  authors: string[];
  keywords: string[];
  created_at: string;
  favorites_count: number;
  ratings_count: number;
  shelf_count: number;
}

export interface LibraryItem {
  isbn: string;
  title: string;
  author: string;
  publisher: string;
  cover_url?: string | null;
  cover_large_url?: string | null;
  rating: number | null;
  favorite: boolean;
  status: ShelfStatus | null;
}
