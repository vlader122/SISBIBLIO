import { useEffect, useState } from 'react'
import { ApiError, api } from '../../api/client'
import { ReserveButton } from '../reservations/ReserveButton'
import { Toast } from '../../components/Toast'

export interface WorkDetail {
  id: number
  title: string
  author: string
  publisher: string
  year: number | null
  isbn: string
  subjects: string[]
  available: boolean | null
  copies: { id: number; inventory_code: string; status: string }[]
}

const STATUS_LABELS: Record<string, string> = {
  available: 'Disponible',
  loaned: 'Prestado',
  reserved: 'Apartado',
  out_of_service: 'Fuera de servicio',
}

/**
 * OPAC: ficha completa de la obra (datos bibliográficos + estado
 * de cada ejemplar), spec opac "Detalle de obra". Cuando no hay copias
 * disponibles ofrece reservar (spec reservations).
 */
export function WorkDetail({ workId }: { workId: number }) {
  const [work, setWork] = useState<WorkDetail | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [reload, setReload] = useState(0)

  useEffect(() => {
    api<WorkDetail>(`/api/works/${workId}`)
      .then((data) => {
        setWork(data)
        setError(null)
      })
      .catch((err: unknown) => {
        if (err instanceof ApiError) setError(err.detail)
      })
  }, [workId, reload])

  if (error) return <Toast message={error} kind="error" onClose={() => setError(null)} />
  if (!work) return <p>Cargando obra…</p>

  return (
    <article>
      <h2>{work.title}</h2>
      <p>Autor: {work.author}</p>
      <p>Editorial: {work.publisher || '—'}</p>
      <p>Año de edición: {work.year ?? '—'}</p>
      <p>ISBN: {work.isbn || '—'}</p>
      <p>Materias: {work.subjects.length > 0 ? work.subjects.join(', ') : '—'}</p>
      {work.available === false && (
        <ReserveButton
          workId={work.id}
          onReserved={() => setReload((n) => n + 1)}
        />
      )}
      <h3>Ejemplares</h3>
      <ul>
        {work.copies.map((copy) => (
          <li key={copy.id}>
            <span data-testid={`copy-${copy.id}`}>
              {copy.inventory_code} — {STATUS_LABELS[copy.status] ?? copy.status}
            </span>
          </li>
        ))}
      </ul>
    </article>
  )
}
