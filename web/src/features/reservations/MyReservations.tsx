import { useEffect, useState } from 'react'
import { ApiError, api } from '../../api/client'
import { Toast } from '../../components/Toast'

export interface Reservation {
  id: number
  work_id: number
  work_title: string | null
  status: 'pending' | 'ready' | 'completed' | 'expired' | 'canceled'
  created_at: string | null
  ready_until: string | null
  copy_id: number | null
}

const STATUS_LABELS: Record<Reservation['status'], string> = {
  pending: 'Pendiente (en cola)',
  ready: 'Lista para recoger',
  completed: 'Completada',
  expired: 'Caducada',
  canceled: 'Cancelada',
}

/**
 * Portal del usuario: lista sus reservas con su estado y permite
 * cancelar las pendientes o listas para recoger.
 */
export function MyReservations() {
  const [reservations, setReservations] = useState<Reservation[]>([])
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  async function load() {
    try {
      setReservations(await api<Reservation[]>('/api/reservations'))
      setError(null)
    } catch (err) {
      if (err instanceof ApiError) setError(err.detail)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  async function handleCancel(id: number) {
    try {
      await api<Reservation>(`/api/reservations/${id}/cancel`, { method: 'POST' })
      setNotice('Reserva cancelada')
      await load()
    } catch (err) {
      if (err instanceof ApiError) setError(err.detail)
    }
  }

  if (loading) return <p>Cargando reservas…</p>

  return (
    <section>
      <h2>Mis reservas</h2>
      <Toast message={error} kind="error" onClose={() => setError(null)} />
      <Toast message={notice} onClose={() => setNotice(null)} />
      {reservations.length === 0 && <p>No tienes reservas registradas.</p>}
      <ul>
        {reservations.map((r) => (
          <li key={r.id}>
            <strong>{r.work_title ?? `Obra #${r.work_id}`}</strong> —{' '}
            <span data-testid={`status-${r.id}`}>{STATUS_LABELS[r.status]}</span>
            {r.status === 'ready' && r.ready_until && (
              <span data-testid={`deadline-${r.id}`}>
                {' '}
                · Recoger antes del{' '}
                {new Date(r.ready_until).toLocaleDateString('es-ES')}
              </span>
            )}
            {(r.status === 'pending' || r.status === 'ready') && (
              <button onClick={() => handleCancel(r.id)}>Cancelar</button>
            )}
          </li>
        ))}
      </ul>
    </section>
  )
}
