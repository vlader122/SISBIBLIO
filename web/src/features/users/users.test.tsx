import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { UsersAdmin } from './UsersAdmin'

function jsonResponse(body: unknown, status = 200): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  } as Response
}

const librarian = {
  id: 1,
  name: 'Biblio',
  email: 'biblio@uni.edu',
  id_number: 'B-1',
  user_type: 'staff',
  role: 'bibliotecario',
  active: true,
}

const student = {
  id: 2,
  name: 'Ana Alumna',
  email: 'ana@uni.edu',
  id_number: 'A-100',
  user_type: 'alumno',
  role: 'usuario',
  active: true,
}

function stubApi() {
  const accounts = [librarian, student]
  const calls: { method: string; path: string; body?: unknown }[] = []
  const fetchMock = vi.fn(async (path: string, init: RequestInit = {}) => {
    const method = init.method ?? 'GET'
    const body = init.body ? JSON.parse(init.body as string) : undefined
    calls.push({ method, path, body })
    if (method === 'POST' && path === '/api/users') {
      accounts.push({ id: 99, active: true, ...body })
      return jsonResponse({}, 201)
    }
    if (method === 'POST' && path.endsWith('/deactivate')) {
      const id = Number(path.split('/').at(-2))
      const target = accounts.find((u) => u.id === id)
      if (target) target.active = false
      return jsonResponse(target ?? {}, 200)
    }
    return jsonResponse(accounts)
  })
  vi.stubGlobal('fetch', fetchMock)
  return calls
}

beforeEach(() => {
  vi.restoreAllMocks()
})

describe('UsersAdmin', () => {
  it('el bibliotecario puede crear una cuenta que aparece en la lista', async () => {
    const calls = stubApi()
    const user = userEvent.setup()

    render(<UsersAdmin />)
    expect(await screen.findByText(/Ana Alumna/)).toBeInTheDocument()

    await user.type(screen.getByLabelText('Nombre'), 'Luis Docente')
    await user.type(screen.getByLabelText('Correo'), 'luis@uni.edu')
    await user.type(screen.getByLabelText('Identificación'), 'D-200')
    await user.type(screen.getByLabelText('Contraseña'), 'clave123')
    await user.click(screen.getByRole('button', { name: 'Crear cuenta' }))

    expect(await screen.findByText('Cuenta creada: luis@uni.edu')).toBeInTheDocument()
    const post = calls.find((c) => c.method === 'POST' && c.path === '/api/users')
    expect(post?.body).toMatchObject({
      name: 'Luis Docente',
      email: 'luis@uni.edu',
      user_type: 'alumno',
      role: 'usuario',
    })
    expect(await screen.findByText(/Luis Docente/)).toBeInTheDocument()
  })

  it('muestra el error de la API cuando la creación es rechazada', async () => {
    const fetchMock = vi.fn(async (_path: string, init: RequestInit = {}) => {
      if (init.method === 'POST') {
        return jsonResponse({ detail: 'Ese correo ya está en uso' }, 409)
      }
      return jsonResponse([student])
    })
    vi.stubGlobal('fetch', fetchMock)
    const user = userEvent.setup()

    render(<UsersAdmin />)
    await screen.findByText(/Ana Alumna/)

    await user.type(screen.getByLabelText('Nombre'), 'X')
    await user.type(screen.getByLabelText('Correo'), 'ana@uni.edu')
    await user.type(screen.getByLabelText('Identificación'), '1')
    await user.type(screen.getByLabelText('Contraseña'), 'clave123')
    await user.click(screen.getByRole('button', { name: 'Crear cuenta' }))

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Ese correo ya está en uso',
    )
    expect(screen.queryByText(/^Cuenta creada/)).not.toBeInTheDocument()
  })

  it('el bibliotecario puede desactivar una cuenta', async () => {
    const calls = stubApi()
    const user = userEvent.setup()

    render(<UsersAdmin />)
    await screen.findByText(/Ana Alumna/)

    const row = screen.getByText(/Ana Alumna/).closest('li')
    await user.click(within(row!).getByRole('button', { name: 'Desactivar' }))

    expect(await screen.findByText('Cuenta desactivada')).toBeInTheDocument()
    const post = calls.find(
      (c) => c.method === 'POST' && c.path === '/api/users/2/deactivate',
    )
    expect(post).toBeDefined()
    expect(screen.getByTestId('state-2')).toHaveTextContent('Inactiva')
    const rowAfter = screen.getByText(/Ana Alumna/).closest('li')
    expect(
      within(rowAfter!).queryByRole('button', { name: 'Desactivar' }),
    ).not.toBeInTheDocument()
  })
})
