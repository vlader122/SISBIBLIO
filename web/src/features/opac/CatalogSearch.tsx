import { useState, type FormEvent } from 'react'
import { ApiError, api } from '../../api/client'
import { Toast } from '../../components/Toast'
import { WorkDetail } from './WorkDetail'
import { ReserveButton } from '../reservations/ReserveButton'

export interface WorkResult {
  id: number
  title: string
  author: string
  subjects: string[]
  available: boolean | null
}

interface SearchResponse {
  query: string | null
  message: string | null
  results: WorkResult[]
}

/**
 * OPAC: búsqueda pública del catálogo (spec opac: sin autenticación,
 * resultados con disponibilidad y mensaje de "sin resultados").
 * Cada resultado permite abrir el detalle y, si la obra no tiene copias
 * disponibles, reservarla (spec reservations).
 */
export function CatalogSearch() {
  const [term, setTerm] = useState('')
  const [response, setSearchResponse] = useState<SearchResponse | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [detailId, setDetailId] = useState<number | null>(null)

  async function handleSearch(event: FormEvent) {
    event.preventDefault()
    try {
      setSearchResponse(
        await api<SearchResponse>(`/api/works?q=${encodeURIComponent(term)}`),
      )
      setDetailId(null)
      setError(null)
    } catch (err) {
      if (err instanceof ApiError) setError(err.detail)
    }
  }

  if (detailId !== null) {
    return (
      <section>
        <button onClick={() => setDetailId(null)}>Volver a resultados</button>
        <WorkDetail workId={detailId} />
      </section>
    )
  }

  return (
    <section>
      <h2>Buscar en el catálogo</h2>
      <form onSubmit={handleSearch}>
        <input
          value={term}
          onChange={(e) => setTerm(e.target.value)}
          placeholder="Título, autor, materia o ISBN"
          aria-label="Término de búsqueda"
        />
        <button type="submit">Buscar</button>
      </form>
      <Toast message={error} kind="error" onClose={() => setError(null)} />
      {response?.message && (
        <p role="status" data-testid="no-results">
          {response.message}
        </p>
      )}
      <ul>
        {response?.results.map((work) => (
          <li key={work.id}>
            <strong>{work.title} — {work.author}</strong>
            {work.subjects.length > 0 && <> · {work.subjects.join(', ')}</>}
            <span data-testid={`availability-${work.id}`}>
              {' '}
              ·{' '}
              {work.available
                ? 'Material disponible en la biblioteca'
                : 'No hay copias disponibles en este momento'}
            </span>
            <button onClick={() => setDetailId(work.id)}>
              Ver detalle
            </button>
            {work.available === false && <ReserveButton workId={work.id} />}
          </li>
        ))}
      </ul>
    </section>
  )
}
