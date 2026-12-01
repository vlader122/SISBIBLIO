import { useEffect, useState, type FormEvent } from 'react'
import { ApiError, api } from '../../api/client'
import './catalog.css'

interface Work {
  id: number
  title: string
  author: string
  publisher: string
  year: number | null
  isbn: string
  subjects: string[]
  available: boolean | null
}

interface Copy {
  id: number
  work_id: number
  inventory_code: string
  status: string
}

interface WorkDetail extends Work {
  copies: Copy[]
}

const EMPTY_FORM = {
  title: '',
  author: '',
  publisher: '',
  year: '',
  isbn: '',
  subjects: '',
}

const STATUS_LABELS: Record<string, string> = {
  available: 'Disponible',
  loaned: 'Prestado',
  reserved: 'Apartado',
  out_of_service: 'Fuera de servicio',
}

/**
 * Pantallas de catálogo para el bibliotecario: alta y edición de obras
 * en una rejilla que aprovecha el ancho, y alta de ejemplares eligiendo
 * primero la obra con un buscador (spec catalog).
 */
export function CatalogAdmin() {
  const [works, setWorks] = useState<Work[]>([])
  const [form, setForm] = useState({ ...EMPTY_FORM })
  const [editingId, setEditingId] = useState<number | null>(null)
  // Ejemplares: buscar la obra, elegirla y solo entonces registrar códigos.
  const [copyQuery, setCopyQuery] = useState('')
  const [selectedWork, setSelectedWork] = useState<Work | null>(null)
  const [selectedCopies, setSelectedCopies] = useState<Copy[]>([])
  const [copyCode, setCopyCode] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)

  async function load() {
    try {
      const data = await api<{ results: Work[] }>('/api/works')
      setWorks(data.results)
    } catch (err) {
      if (err instanceof ApiError) setError(err.detail)
    }
  }

  async function loadCopies(workId: number) {
    try {
      const detail = await api<WorkDetail>(`/api/works/${workId}`)
      setSelectedCopies(Array.isArray(detail.copies) ? detail.copies : [])
    } catch (err) {
      if (err instanceof ApiError) setError(err.detail)
    }
  }

  useEffect(() => {
    void load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  function startEdit(work: Work) {
    setEditingId(work.id)
    setForm({
      title: work.title,
      author: work.author,
      publisher: work.publisher,
      year: work.year === null ? '' : String(work.year),
      isbn: work.isbn,
      subjects: work.subjects.join(', '),
    })
    setError(null)
    setNotice(null)
  }

  function resetForm() {
    setEditingId(null)
    setForm({ ...EMPTY_FORM })
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    const payload = {
      title: form.title,
      author: form.author,
      publisher: form.publisher,
      year: form.year ? Number(form.year) : null,
      isbn: form.isbn,
      subjects: form.subjects
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean),
    }
    try {
      if (editingId === null) {
        const created = await api<Work>('/api/works', {
          method: 'POST',
          body: JSON.stringify(payload),
        })
        setNotice('Obra registrada correctamente')
        // Deja el buscador de ejemplares listo con la obra recién creada.
        if (created?.title) setCopyQuery(created.title)
      } else {
        await api<Work>(`/api/works/${editingId}`, {
          method: 'PATCH',
          body: JSON.stringify(payload),
        })
        setNotice('Obra actualizada correctamente')
      }
      resetForm()
      setError(null)
      await load()
    } catch (err) {
      if (err instanceof ApiError) setError(err.detail)
    }
  }

  function pickWork(work: Work) {
    setSelectedWork(work)
    setCopyCode('')
    setError(null)
    setNotice(null)
    void loadCopies(work.id)
  }

  function clearWork() {
    setSelectedWork(null)
    setSelectedCopies([])
    setCopyCode('')
  }

  async function handleAddCopy(event: FormEvent) {
    event.preventDefault()
    if (selectedWork === null) return
    try {
      await api<Copy>(`/api/works/${selectedWork.id}/copies`, {
        method: 'POST',
        body: JSON.stringify({ inventory_code: copyCode }),
      })
      setCopyCode('')
      setError(null)
      setNotice('Ejemplar registrado correctamente')
      await Promise.all([load(), loadCopies(selectedWork.id)])
    } catch (err) {
      if (err instanceof ApiError) setError(err.detail)
    }
  }

  const needle = copyQuery.trim().toLowerCase()
  const matches = works.filter(
    (work) =>
      needle === '' ||
      work.title.toLowerCase().includes(needle) ||
      work.author.toLowerCase().includes(needle),
  )

  return (
    <section>
      <h2>Catálogo</h2>
      {error && <p role="alert">{error}</p>}
      {notice && <p role="status">{notice}</p>}

      <h3>{editingId === null ? 'Registrar obra' : 'Editar obra'}</h3>
      <form onSubmit={handleSubmit} className="work-form">
        <label className="span-4">
          Título *
          <input
            value={form.title}
            onChange={(e) => setForm({ ...form, title: e.target.value })}
            required
          />
        </label>
        <label className="span-2">
          Autor *
          <input
            value={form.author}
            onChange={(e) => setForm({ ...form, author: e.target.value })}
            required
          />
        </label>
        <label className="span-2">
          Editorial
          <input
            value={form.publisher}
            onChange={(e) => setForm({ ...form, publisher: e.target.value })}
          />
        </label>
        <label className="span-1">
          Año
          <input
            type="number"
            value={form.year}
            onChange={(e) => setForm({ ...form, year: e.target.value })}
          />
        </label>
        <label className="span-3">
          ISBN
          <input
            value={form.isbn}
            onChange={(e) => setForm({ ...form, isbn: e.target.value })}
          />
        </label>
        <label className="span-6">
          Materias (separadas por coma)
          <input
            value={form.subjects}
            onChange={(e) => setForm({ ...form, subjects: e.target.value })}
          />
        </label>
        <div className="form-actions">
          <button type="submit">{editingId === null ? 'Registrar' : 'Guardar'}</button>
          {editingId !== null && (
            <button type="button" onClick={resetForm}>
              Cancelar
            </button>
          )}
        </div>
      </form>

      <h3>Obras</h3>
      {works.length === 0 ? (
        <p className="search-hint">Aún no hay obras registradas.</p>
      ) : (
        <ul>
          {works.map((work) => (
            <li key={work.id}>
              <strong>{work.title} — {work.author}</strong>
              {(work.year || work.isbn) && (
                <span className="copy-meta">
                  {[work.year, work.isbn].filter(Boolean).join(' · ')}
                </span>
              )}
              <button type="button" onClick={() => startEdit(work)}>
                Editar
              </button>
            </li>
          ))}
        </ul>
      )}

      <h3>Añadir ejemplares</h3>
      <label>
        Buscar obra
        <input
          value={copyQuery}
          onChange={(e) => setCopyQuery(e.target.value)}
          placeholder="Título o autor"
        />
      </label>

      {needle === '' ? (
        <p className="search-hint">
          Escribe un título o autor y elige la obra para registrar sus ejemplares.
        </p>
      ) : matches.length === 0 ? (
        <p className="search-hint">Ninguna obra coincide con «{copyQuery}».</p>
      ) : (
        <ul>
          {matches.map((work) => (
            <li key={work.id}>
              <span>{work.title} — {work.author}</span>
              <button type="button" onClick={() => pickWork(work)}>
                Elegir {work.title}
              </button>
            </li>
          ))}
        </ul>
      )}

      {selectedWork && (
        <>
          <p className="copy-pick">
            Obra elegida: <strong>{selectedWork.title} — {selectedWork.author}</strong>
            <button type="button" onClick={clearWork}>
              Cambiar obra
            </button>
          </p>

          <h4>Ejemplares de esta obra</h4>
          {selectedCopies.length === 0 ? (
            <p className="search-hint">Sin ejemplares registrados todavía.</p>
          ) : (
            <ul>
              {selectedCopies.map((copy) => (
                <li key={copy.id}>
                  <strong>{copy.inventory_code}</strong>
                  <span>{STATUS_LABELS[copy.status] ?? copy.status}</span>
                </li>
              ))}
            </ul>
          )}

          <form onSubmit={handleAddCopy}>
            <label>
              Código de inventario de {selectedWork.title}
              <input
                value={copyCode}
                onChange={(e) => setCopyCode(e.target.value)}
                placeholder="Ej. CAL-3"
                required
              />
            </label>
            <button type="submit">Agregar ejemplar</button>
          </form>
        </>
      )}
    </section>
  )
}
