import { useEffect, useState } from 'react'
import type { DependencyList } from 'react'
import { ApiError } from '../services/api'

export interface AsyncState<T> {
  data: T | null
  error: string | null
  /** HTTP status of a failed request (0 = network failure). */
  status: number | null
  loading: boolean
}

/**
 * Runs an abortable request and exposes its state.
 * Mount the component with a changing `key` to start a fresh request:
 * state is only updated from the request callbacks.
 */
export function useAsync<T>(
  load: (signal: AbortSignal) => Promise<T>,
  deps: DependencyList,
): AsyncState<T> {
  const [state, setState] = useState<AsyncState<T>>({
    data: null,
    error: null,
    status: null,
    loading: true,
  })

  useEffect(() => {
    const controller = new AbortController()

    load(controller.signal)
      .then((data) => {
        if (!controller.signal.aborted) {
          setState({ data, error: null, status: null, loading: false })
        }
      })
      .catch((reason: unknown) => {
        if (controller.signal.aborted) return
        setState({
          data: null,
          error:
            reason instanceof Error
              ? reason.message
              : 'Une erreur inattendue est survenue.',
          status: reason instanceof ApiError ? reason.status : null,
          loading: false,
        })
      })

    return () => controller.abort()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps)

  return state
}
