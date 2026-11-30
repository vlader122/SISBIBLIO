import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { MyReservations } from './MyReservations'
import { ReserveButton } from './ReserveButton'

const reservations = [
  {
    id: 1,
    work_id: 10,
    work_title: 'Química',
    status: 'pending',
    created_at: '2026-11-01T10:00:00',
    ready_until: null,
    copy_id: null,
  },
  {
    id: 2,
    work_id: 11,
    work_title: 'Cálculo',
    status: 'ready',
    created_at: '2026-11-01T09:00:00',
    ready_until: '2026-11-20T12:00:00',
    copy_id: 5,
  },
  {
    id: 3,
    work_id: 12,
    work_title: 'Física',
    status: 'completed',
    created_at: '2026-10-01T09:00:00',
    ready_until: null,
    copy_id: null,
  },
]

function jsonResponse(body: unknown, status = 200): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  } as Response
}

beforeEach(() => {
  vi.restoreAllMocks()
})

describe('ReserveButton', () => {
  it('muestra el mensaje de rechazo cuando hay material disponible', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(
      jsonResponse({ detail: 'Hay material disponible: no es necesario reservar' }, 409),
    ))
    const user = userEvent.setup()

    render(<ReserveButton workId={10} />)

    await user.click(screen.getByRole('button', { name: 'Reservar' }))

    expect(
      await screen.findByText('Hay material disponible: no es necesario reservar'),
    ).toBeInTheDocument()
  })

  it('confirma la reserva cuando la API la acepta', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(
      jsonResponse({ id: 7, status: 'pending' }, 201),
    ))
    const user = userEvent.setup()

    render(<ReserveButton workId={10} />)

    await user.click(screen.getByRole('button', { name: 'Reservar' }))

    expect(
      await screen.findByText(/Reserva registrada/),
    ).toBeInTheDocument()
  })
})

describe('MyReservations', () => {
  it('lista los estados de las reservas con la fecha límite de recogida', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonResponse(reservations)))

    render(<MyReservations />)

    expect(await screen.findByText('Química')).toBeInTheDocument()
    expect(screen.getByTestId('status-1')).toHaveTextContent('Pendiente (en cola)')
    expect(screen.getByTestId('status-2')).toHaveTextContent('Lista para recoger')
    expect(screen.getByTestId('deadline-2')).toHaveTextContent(/Recoger antes del/)
    expect(screen.getByTestId('status-3')).toHaveTextContent('Completada')
    // Solo las activas ofrecen cancelar
    expect(screen.getAllByRole('button', { name: 'Cancelar' })).toHaveLength(2)
  })

  it('cancela una reserva y refresca la lista', async () => {
    const afterCancel = reservations.filter((r) => r.id !== 1)
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(jsonResponse(reservations))
      .mockResolvedValueOnce(jsonResponse({ ...reservations[0], status: 'canceled' }))
      .mockResolvedValueOnce(jsonResponse(afterCancel))
    vi.stubGlobal('fetch', fetchMock)
    const user = userEvent.setup()

    render(<MyReservations />)
    await screen.findByText('Química')

    const cancelButtons = screen.getAllByRole('button', { name: 'Cancelar' })
    await user.click(cancelButtons[0])

    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith(
        '/api/reservations/1/cancel',
        expect.objectContaining({ method: 'POST' }),
      )
    })
    expect(await screen.findByText('Cálculo')).toBeInTheDocument()
    expect(screen.queryByText('Química')).not.toBeInTheDocument()
    expect(screen.getAllByRole('button', { name: 'Cancelar' })).toHaveLength(1)
  })

  it('muestra el error de la API cuando falla la consulta', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(
      jsonResponse({ detail: 'Se requiere iniciar sesión' }, 401),
    ))

    render(<MyReservations />)

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Se requiere iniciar sesión',
    )
  })
})
