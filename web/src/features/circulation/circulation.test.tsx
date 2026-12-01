import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { CirculationDesk } from './CirculationDesk'

function jsonResponse(body: unknown, status = 200): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  } as Response
}

const activeLoan = {
  loan_id: 1,
  copy_id: 10,
  inventory_code: 'PREST-1',
  work_id: 3,
  work_title: 'Historia',
  user_id: 2,
  user_name: 'Ana Alumna',
  loaned_at: '2026-11-01T10:00:00',
  due_at: '2026-11-15T10:00:00',
  overdue: false,
}

const availableCopies = [
  { id: 10, work_id: 1, inventory_code: 'LIB-1', status: 'available', work_title: 'Álgebra' },
  { id: 11, work_id: 2, inventory_code: 'QUI-1', status: 'available', work_title: 'Química' },
]

const accounts = [
  { id: 1, name: 'Biblio Gestor', email: 'biblio@uni.edu', user_type: 'staff', role: 'bibliotecario', active: true },
  { id: 2, name: 'Ana Alumna', email: 'ana@uni.edu', user_type: 'alumno', role: 'usuario', active: true },
  { id: 3, name: 'Cuenta Baja', email: 'baja@uni.edu', user_type: 'alumno', role: 'usuario', active: false },
]

function stubApi({
  loans = [activeLoan],
  copies = availableCopies,
  users = accounts,
  lend,
  returnLoan,
  renew,
}: {
  loans?: unknown[]
  copies?: unknown[]
  users?: unknown[]
  lend?: Response
  returnLoan?: Response
  renew?: Response
} = {}) {
  const calls: { method: string; path: string; body?: unknown }[] = []
  const state = { loans: [...loans] }
  const fetchMock = vi.fn(async (path: string, init: RequestInit = {}) => {
    const method = init.method ?? 'GET'
    const body = init.body ? JSON.parse(init.body as string) : undefined
    calls.push({ method, path, body })
    if (method === 'POST' && path === '/api/loans') {
      return lend ?? jsonResponse({}, 201)
    }
    if (method === 'POST' && path.endsWith('/return')) {
      const id = Number(path.split('/').at(-2))
      state.loans = state.loans.filter((l) => (l as { loan_id: number }).loan_id !== id)
      return returnLoan ?? jsonResponse({}, 200)
    }
    if (method === 'POST' && path.endsWith('/renew')) {
      return renew ?? jsonResponse({}, 200)
    }
    if (path.startsWith('/api/copies')) return jsonResponse(copies)
    if (path === '/api/users') return jsonResponse(users)
    return jsonResponse(state.loans)
  })
  vi.stubGlobal('fetch', fetchMock)
  return calls
}

beforeEach(() => {
  vi.restoreAllMocks()
})

describe('CirculationDesk', () => {
  it('el bibliotecario elige ejemplar y usuario en los desplegables y presta', async () => {
    const calls = stubApi({ lend: jsonResponse(activeLoan, 201) })
    const user = userEvent.setup()

    render(<CirculationDesk />)
    expect(await screen.findByText(/PREST-1/)).toBeInTheDocument()

    // el selector solo ofrece material disponible, con el título de la obra
    const copySelect = screen.getByLabelText('Ejemplar') as HTMLSelectElement
    expect(copySelect.options[1]).toHaveTextContent('Álgebra — LIB-1')
    expect(copySelect.options[2]).toHaveTextContent('Química — QUI-1')
    // y usuarios por nombre, sin cuentas inactivas
    const userSelect = screen.getByLabelText('Usuario') as HTMLSelectElement
    const labels = Array.from(userSelect.options).map((o) => o.textContent)
    expect(labels).toContain('Ana Alumna — ana@uni.edu')
    expect(labels.some((l) => l?.includes('Cuenta Baja'))).toBe(false)

    await user.selectOptions(screen.getByLabelText('Ejemplar'), '10')
    await user.selectOptions(screen.getByLabelText('Usuario'), '2')
    await user.click(screen.getByRole('button', { name: 'Prestar' }))

    expect(await screen.findByText('Préstamo registrado')).toBeInTheDocument()
    const lend = calls.find((c) => c.method === 'POST' && c.path === '/api/loans')
    expect(lend?.body).toEqual({ copy_id: 10, user_id: 2 })
  })

  it.each([
    ['límite', 'Se alcanzó el límite de préstamos'],
    ['no disponible', 'El ejemplar no está disponible'],
    ['vencido', 'Hay material pendiente por devolver'],
  ])('muestra el rechazo por %s', async (_caso, detail) => {
    stubApi({ lend: jsonResponse({ detail }, 409) })
    const user = userEvent.setup()

    render(<CirculationDesk />)
    await screen.findByText(/PREST-1/)

    await user.selectOptions(screen.getByLabelText('Ejemplar'), '10')
    await user.selectOptions(screen.getByLabelText('Usuario'), '2')
    await user.click(screen.getByRole('button', { name: 'Prestar' }))

    expect(await screen.findByRole('alert')).toHaveTextContent(detail)
    expect(screen.queryByText('Préstamo registrado')).not.toBeInTheDocument()
  })

  it('devuelve un préstamo y lo quita de la lista', async () => {
    const calls = stubApi()
    const user = userEvent.setup()

    render(<CirculationDesk />)
    await screen.findByText(/PREST-1/)

    await user.click(screen.getByRole('button', { name: 'Devolver' }))

    expect(await screen.findByText('Devolución registrada')).toBeInTheDocument()
    expect(
      calls.some((c) => c.method === 'POST' && c.path === '/api/loans/1/return'),
    ).toBe(true)
    expect(screen.queryByText(/PREST-1/)).not.toBeInTheDocument()
  })

  it('renueva un préstamo', async () => {
    const calls = stubApi()
    const user = userEvent.setup()

    render(<CirculationDesk />)
    await screen.findByText(/PREST-1/)

    await user.click(screen.getByRole('button', { name: 'Renovar' }))

    expect(await screen.findByText('Préstamo renovado')).toBeInTheDocument()
    expect(
      calls.some((c) => c.method === 'POST' && c.path === '/api/loans/1/renew'),
    ).toBe(true)
  })
})
