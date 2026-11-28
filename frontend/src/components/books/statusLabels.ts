import type { ShelfStatus } from '../../types/api'

export const STATUS_LABELS: Record<ShelfStatus, string> = {
  to_read: 'À lire',
  reading: 'En cours de lecture',
  finished: 'Terminé',
}
