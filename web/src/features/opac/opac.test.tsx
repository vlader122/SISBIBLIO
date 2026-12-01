import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { CatalogSearch } from './CatalogSearch'
import { WorkDetail } from './WorkDetail'

function jsonResponse(body: unknown, status = 200): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  } as Response
}

const searchResponse = {
  query: 'Cálculo',
  message: null,
  results: [
    {
      id: 1,
      title: 'Cálculo',
      author: 'Larson',
      subjects: ['Matemáticas'],
      available: true,
    },
    {
      id: 2,
      title: 'Álgebra lineal',
      author: 'Larson',
      subjects: ['Matemáticas'],
      available: false,
    },
  ],
}

const detailResponse = {
  id: 1,
  title: 'Cálculo',
  author: 'Larson',
  publisher: 'McGraw-Hill',
  year: 2018,
  isbn: '978-1-305-27184-1',
  subjects: ['Matemáticas', 'Cálculo'],
  available: false,
  copies: [
    { id: 10, inventory_code: 'OP-0', status: 'reserved' },
    { id: 11, inventory_code: 'OP-1', status: 'loaned' },
    { id: 12, inventory_code: 'OP-2', status: 'available' },
  ],
}

beforeEach(() => {
  vi.restoreAllMocks()
})

describe('CatalogSearch (OPAC)', () => {
  it('una búsqueda muestra las obras devueltas con su disponibilidad', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(searchResponse))
    vi.stubGlobal('fetch', fetchMock)
    const user = userEvent.setup()

    render(<CatalogSearch />)

    await user.type(
      screen.getByLabelText('Término de búsqueda'),
      'Cálculo',
    )
    await user.click(screen.getByRole('button', { name: 'Buscar' }))

    expect(await screen.findByText('Cálculo — Larson')).toBeInTheDocument()
    expect(screen.getByText('Álgebra lineal — Larson')).toBeInTheDocument()
    expect(screen.getByTestId('availability-1')).toHaveTextContent(
      'Material disponible en la biblioteca',
    )
    expect(screen.getByTestId('availability-2')).toHaveTextContent(
      'No hay copias disponibles en este momento',
    )
    expect(fetchMock.mock.calls[0][0]).toBe('/api/works?q=C%C3%A1lculo')
  })

  it('ofrece reservar la obra que no tiene copias disponibles', async () => {
    const fetchMock = vi.fn(async (_path: string, init: RequestInit = {}) => {
      if (init.method === 'POST') {
        return jsonResponse({ id: 7, status: 'pending' }, 201)
      }
      return jsonResponse(searchResponse)
    })
    vi.stubGlobal('fetch', fetchMock)
    const user = userEvent.setup()

    render(<CatalogSearch />)
    await user.type(screen.getByLabelText('Término de búsqueda'), 'Cálculo')
    await user.click(screen.getByRole('button', { name: 'Buscar' }))
    await screen.findByText('Álgebra lineal — Larson')

    // solo la obra sin disponibilidad ofrece reservar
    expect(screen.getAllByRole('button', { name: 'Reservar' })).toHaveLength(1)
    await user.click(screen.getByRole('button', { name: 'Reservar' }))

    expect(await screen.findByText(/Reserva registrada/)).toBeInTheDocument()
    expect(fetchMock).toHaveBeenCalledWith(
      '/api/works/2/reserve',
      expect.objectContaining({ method: 'POST' }),
    )
  })

  it('abre el detalle desde los resultados y vuelve a la lista', async () => {
    const fetchMock = vi.fn(async (path: string) => {
      if (path === '/api/works/1') return jsonResponse(detailResponse)
      return jsonResponse(searchResponse)
    })
    vi.stubGlobal('fetch', fetchMock)
    const user = userEvent.setup()

    render(<CatalogSearch />)
    await user.type(screen.getByLabelText('Término de búsqueda'), 'Cálculo')
    await user.click(screen.getByRole('button', { name: 'Buscar' }))
    await screen.findByText('Cálculo — Larson')

    const detailButtons = screen.getAllByRole('button', { name: 'Ver detalle' })
    await user.click(detailButtons[0])

    expect(await screen.findByRole('heading', { name: 'Cálculo' })).toBeInTheDocument()
    expect(screen.getByTestId('copy-12')).toHaveTextContent('OP-2 — Disponible')
    expect(fetchMock.mock.calls.flat()).toContain('/api/works/1')

    await user.click(screen.getByRole('button', { name: 'Volver a resultados' }))
    expect(screen.getByText('Álgebra lineal — Larson')).toBeInTheDocument()
  })

  it('muestra el mensaje de sin resultados con el término buscado', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonResponse({
      query: 'Zzzz',
      message: 'Sin resultados para "Zzzz"',
      results: [],
    })))
    const user = userEvent.setup()

    render(<CatalogSearch />)

    await user.type(screen.getByLabelText('Término de búsqueda'), 'Zzzz')
    await user.click(screen.getByRole('button', { name: 'Buscar' }))

    expect(await screen.findByTestId('no-results')).toHaveTextContent(
      'Sin resultados para "Zzzz"',
    )
    expect(screen.queryAllByRole('listitem')).toHaveLength(0)
  })
})

describe('WorkDetail (OPAC)', () => {
  it('muestra editorial, año, ISBN, materias y estados de los ejemplares', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonResponse(detailResponse)))

    render(<WorkDetail workId={1} />)

    expect(await screen.findByRole('heading', { name: 'Cálculo' })).toBeInTheDocument()
    expect(screen.getByText('Editorial: McGraw-Hill')).toBeInTheDocument()
    expect(screen.getByText('Año de edición: 2018')).toBeInTheDocument()
    expect(screen.getByText('ISBN: 978-1-305-27184-1')).toBeInTheDocument()
    expect(
      screen.getByText('Materias: Matemáticas, Cálculo'),
    ).toBeInTheDocument()
    expect(screen.getByTestId('copy-10')).toHaveTextContent('OP-0 — Apartado')
    expect(screen.getByTestId('copy-11')).toHaveTextContent('OP-1 — Prestado')
    expect(screen.getByTestId('copy-12')).toHaveTextContent('OP-2 — Disponible')
  })

  it('ofrece reservar cuando la obra no tiene copias disponibles', async () => {
    const fetchMock = vi.fn(async (_path: string, init: RequestInit = {}) => {
      if (init.method === 'POST') {
        return jsonResponse({ id: 7, status: 'pending' }, 201)
      }
      return jsonResponse(detailResponse)
    })
    vi.stubGlobal('fetch', fetchMock)
    const user = userEvent.setup()

    render(<WorkDetail workId={1} />)
    await screen.findByRole('heading', { name: 'Cálculo' })

    await user.click(screen.getByRole('button', { name: 'Reservar' }))

    expect(await screen.findByText(/Reserva registrada/)).toBeInTheDocument()
    expect(fetchMock).toHaveBeenCalledWith(
      '/api/works/1/reserve',
      expect.objectContaining({ method: 'POST' }),
    )
  })
})
