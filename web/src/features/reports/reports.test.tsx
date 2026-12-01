import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { ReportsPage } from './ReportsPage'

function jsonResponse(body: unknown, status = 200): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  } as Response
}

const activeLoans = [
  {
    loan_id: 1,
    copy_id: 10,
    inventory_code: 'LIB-1',
    work_id: 1,
    work_title: 'Álgebra',
    user_id: 2,
    user_name: 'Ana Alumna',
    loaned_at: '2026-11-01T10:00:00',
    due_at: '2026-11-15T10:00:00',
    overdue: true,
  },
]

const dueDates = {
  overdue: [
    { ...activeLoans[0], loan_id: 1 },
  ],
  upcoming: [
    {
      loan_id: 2,
      copy_id: 11,
      inventory_code: 'LIB-2',
      work_id: 2,
      work_title: 'Química',
      user_id: 3,
      user_name: 'Luis Docente',
      loaned_at: '2026-11-10T10:00:00',
      due_at: '2026-12-01T10:00:00',
      overdue: false,
    },
  ],
}

const mostLoaned = [
  { work_id: 1, title: 'Álgebra', author: 'Doe', loan_count: 5 },
  { work_id: 2, title: 'Química', author: 'Pauling', loan_count: 2 },
]

const overdueUsers = [
  { user_id: 2, name: 'Ana Alumna', email: 'ana@uni.edu', overdue_count: 3 },
]

function stubApi() {
  const calls: string[] = []
  const fetchMock = vi.fn(async (path: string) => {
    calls.push(path)
    if (path.startsWith('/api/reports/active-loans')) return jsonResponse(activeLoans)
    if (path.startsWith('/api/reports/due-dates')) return jsonResponse(dueDates)
    if (path.startsWith('/api/reports/most-loaned')) return jsonResponse(mostLoaned)
    if (path.startsWith('/api/reports/overdue-users')) return jsonResponse(overdueUsers)
    return jsonResponse({ detail: 'ruta desconocida' }, 404)
  })
  vi.stubGlobal('fetch', fetchMock)
  return calls
}

beforeEach(() => {
  vi.restoreAllMocks()
})

describe('ReportsPage', () => {
  it('cada reporte se renderiza con los datos recibidos', async () => {
    stubApi()
    const user = userEvent.setup()
    render(<ReportsPage />)

    // 1. Préstamos activos
    const activeForm = screen.getByLabelText('ID de usuario').closest('form')!
    await user.click(within(activeForm).getByRole('button', { name: 'Generar' }))
    expect(await screen.findByTestId('report-active-loans')).toHaveTextContent(
      'LIB-1 — Álgebra · Ana Alumna',
    )
    expect(screen.getByTestId('report-active-loans')).toHaveTextContent('(vencido)')

    // 2. Vencidos y próximos (separados)
    const dueForm = screen.getByLabelText('Vencen hasta').closest('form')!
    await user.type(screen.getByLabelText('Vencen hasta'), '2026-12-31')
    await user.click(within(dueForm).getByRole('button', { name: 'Generar' }))
    expect(await screen.findByTestId('report-overdue')).toHaveTextContent('LIB-1')
    expect(screen.getByTestId('report-upcoming')).toHaveTextContent('LIB-2')
    expect(screen.getByTestId('report-upcoming').querySelectorAll('li')).toHaveLength(1)

    // 3. Material más prestado (orden recibido)
    const rankForm = screen.getByLabelText('Desde').closest('form')!
    await user.type(screen.getByLabelText('Desde'), '2026-11-01')
    await user.type(screen.getByLabelText('Hasta'), '2026-11-30')
    await user.click(within(rankForm).getByRole('button', { name: 'Generar' }))
    const ranked = await screen.findByTestId('report-most-loaned')
    expect(ranked).toHaveTextContent('Álgebra — Doe (5)')
    expect(ranked).toHaveTextContent('Química — Pauling (2)')

    // 4. Usuarios con retrasos
    const overdueUsersForm = screen
      .getByText('Usuarios con retrasos')
      .nextElementSibling as HTMLElement
    await user.click(within(overdueUsersForm).getByRole('button', { name: 'Generar' }))
    expect(await screen.findByTestId('report-overdue-users')).toHaveTextContent(
      'Ana Alumna (ana@uni.edu) — 3 vencidos',
    )
  })

  it('envía los filtros seleccionados en la consulta', async () => {
    const calls = stubApi()
    const user = userEvent.setup()
    render(<ReportsPage />)

    await user.type(screen.getByLabelText('ID de usuario'), '2')
    await user.type(screen.getByLabelText('Vence antes de'), '2026-12-01')
    const activeForm = screen.getByLabelText('ID de usuario').closest('form')!
    await user.click(within(activeForm).getByRole('button', { name: 'Generar' }))

    await screen.findByTestId('report-active-loans')
    expect(calls).toContain(
      '/api/reports/active-loans?user_id=2&due_before=2026-12-01',
    )
  })
})
