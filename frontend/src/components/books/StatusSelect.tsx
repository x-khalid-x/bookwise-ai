import { useState } from 'react'
import { useProfile } from '../../context/profileContext'
import type { ShelfStatus } from '../../types/api'
import { STATUS_LABELS } from './statusLabels'

interface StatusSelectProps {
  isbn: string
  title: string
}

export default function StatusSelect({ isbn, title }: StatusSelectProps) {
  const { statuses, setStatus } = useProfile()
  const [busy, setBusy] = useState(false)
  const current = statuses[isbn] ?? ''
  const id = `status-${isbn}`

  async function change(value: string) {
    setBusy(true)
    try {
      await setStatus(isbn, value === '' ? null : (value as ShelfStatus))
    } catch {
      // The error is exposed by the profile context.
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="status-select">
      <label htmlFor={id} className="visually-hidden">
        Statut de lecture de {title}
      </label>
      <select
        id={id}
        value={current}
        disabled={busy}
        onChange={(event) => change(event.target.value)}
      >
        <option value="">Ajouter à ma bibliothèque</option>
        {(Object.keys(STATUS_LABELS) as ShelfStatus[]).map((status) => (
          <option key={status} value={status}>
            {STATUS_LABELS[status]}
          </option>
        ))}
      </select>
    </div>
  )
}
