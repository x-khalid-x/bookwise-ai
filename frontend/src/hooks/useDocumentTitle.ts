import { useEffect } from 'react'

const SUFFIX = 'BookWise AI'

/** Gives each page a distinct, meaningful title (accessibility, history). */
export function useDocumentTitle(title: string | null): void {
  useEffect(() => {
    document.title = title ? `${title} — ${SUFFIX}` : SUFFIX
  }, [title])
}
