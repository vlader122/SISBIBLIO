import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { CatalogAdmin } from './CatalogAdmin'

function jsonResponse(body: unknown, status = 200): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  } as Response
}

const existingWork = {
  id: 1,
  title: 'Cálculo',
  author: 'Larson',
  publisher: 'McGraw-Hill',
  year: 2018,
  isbn: '978-1-305-27184-1',
  subjects: ['Matemáticas'],
  available: true,
}

function stubApi({
  post,
  patch,
  addCopy,
  initial,
}: {
  post?: Response
  patch?: Response
  addCopy?: Response
  initial?: unknown[]
} = {}) {
  const works: Record<string, unknown>[] = [
    ...(initial ?? [existingWork]),
  ] as Record<string, unknown>[]
  const calls: { method: string; path: string; body?: unknown }[] = []
  const fetchMock = vi.fn(async (path: string, init: RequestInit = {}) => {
    const method = init.method ?? 'GET'
    const body = init.body ? JSON.parse(init.body as string) : undefined
    calls.push({ method, path, body })
    if (method === 'POST' && path === '/api/works') {
      works.push({ id: 99, available: null, ...body })
      return post ?? jsonResponse({}, 201)
    }
    if (method === 'PATCH') {
      const id = Number(path.split('/').pop())
      const target = works.find((w) => w.id === id)
      if (target) Object.assign(target, body)
      return patch ?? jsonResponse({}, 200)
    }
    if (method === 'POST' && path.endsWith('/copies')) {
      return addCopy ?? jsonResponse({}, 201)
    }
    return jsonResponse({ results: works })
  })
  vi.stubGlobal('fetch', fetchMock)
  return calls
}

beforeEach(() => {
  vi.restoreAllMocks()
})

describe('CatalogAdmin', () => {
  it('el formulario guarda una obra nueva y la muestra en la lista', async () => {
    const created = {
      id: 2, title: 'Física', author: 'Halliday', publisher: '', year: null,
      isbn: '', subjects: ['Física'], available: null,
    }
    const calls = stubApi({ post: jsonResponse(created, 201) })
    const user = userEvent.setup()

    render(<CatalogAdmin />)
    await screen.findByText('Cálculo — Larson', { selector: 'strong' })  // lista inicial cargada

    await user.type(screen.getByLabelText(/Título/), 'Física')
    await user.type(screen.getByLabelText(/Autor/), 'Halliday')
    await user.click(screen.getByRole('button', { name: 'Registrar' }))

    expect(
      await screen.findByText('Obra registrada correctamente'),
    ).toBeInTheDocument()
    const post = calls.find((c) => c.method === 'POST' && c.path === '/api/works')
    expect(post?.body).toMatchObject({ title: 'Física', author: 'Halliday' })
    // la recarga posterior a guardar muestra la obra creada
    expect(
      await screen.findByText('Física — Halliday', { selector: 'strong' }),
    ).toBeInTheDocument()
  })

  it('muestra el error de validación que devuelve la API', async () => {
    stubApi({ post: jsonResponse({ detail: 'El título es obligatorio' }, 400) })
    const user = userEvent.setup()

    render(<CatalogAdmin />)
    await screen.findByText('Cálculo — Larson', { selector: 'strong' })

    // solo espacios: pasa el `required` del navegador pero el dominio lo rechaza
    await user.type(screen.getByLabelText(/Título/), '   ')
    await user.type(screen.getByLabelText(/Autor/), 'SinTítulo')
    await user.click(screen.getByRole('button', { name: 'Registrar' }))

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'El título es obligatorio',
    )
    expect(screen.queryByText('Obra registrada correctamente')).not.toBeInTheDocument()
  })

  it('edita una obra existente con el formulario precargado', async () => {
    const calls = stubApi({ patch: jsonResponse({}, 200) })
    const user = userEvent.setup()

    render(<CatalogAdmin />)
    await screen.findByText('Cálculo — Larson', { selector: 'strong' })

    await user.click(screen.getByRole('button', { name: 'Editar' }))
    expect(screen.getByLabelText(/Título/)).toHaveValue('Cálculo')
    expect(screen.getByLabelText(/Editorial/)).toHaveValue('McGraw-Hill')

    await user.clear(screen.getByLabelText(/Editorial/))
    await user.type(screen.getByLabelText(/Editorial/), 'Pearson')
    await user.click(screen.getByRole('button', { name: 'Guardar' }))

    expect(await screen.findByText('Obra actualizada correctamente')).toBeInTheDocument()
    const patch = calls.find((c) => c.method === 'PATCH')
    expect(patch?.path).toBe('/api/works/1')
    expect(patch?.body).toMatchObject({ publisher: 'Pearson' })
  })

  it('registra un ejemplar tras buscar y elegir la obra', async () => {
    const calls = stubApi({ addCopy: jsonResponse({ id: 9 }, 201) })
    const user = userEvent.setup()

    render(<CatalogAdmin />)
    await screen.findByText('Cálculo — Larson', { selector: 'strong' })

    // 1) buscar la obra en la sección de ejemplares
    await user.type(screen.getByLabelText('Buscar obra'), 'Cálculo')
    // 2) elegirla (antes de esto no hay campo de código)
    await user.click(await screen.findByRole('button', { name: 'Elegir Cálculo' }))
    expect(
      screen.getByLabelText('Código de inventario de Cálculo'),
    ).toBeInTheDocument()

    // 3) registrar el código
    await user.type(
      screen.getByLabelText('Código de inventario de Cálculo'),
      'LIB-100',
    )
    await user.click(screen.getByRole('button', { name: 'Agregar ejemplar' }))

    expect(
      await screen.findByText('Ejemplar registrado correctamente'),
    ).toBeInTheDocument()
    const addCopy = calls.find(
      (c) => c.method === 'POST' && c.path === '/api/works/1/copies',
    )
    expect(addCopy?.body).toEqual({ inventory_code: 'LIB-100' })
  })
})
