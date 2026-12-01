import { useState } from 'react'
import { ApiError, api } from '../../api/client'
import { Toast } from '../../components/Toast'

interface Props {
  workId: number
  /** Cuando hay copias disponibles la API rechaza la reserva con409. */
  onReserved?: () => void
}

/**
 * Botón "Reservar" para una obra sin copias disponibles.
 * Muestra el mensaje de la API cuando la reserva es rechazada.
 */
export function ReserveButton({ workId, onReserved }: Props) {
  const [message, setMessage] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  async function handleReserve() {
    setBusy(true)
    setMessage(null)
    try {
      await api(`/api/works/${workId}/reserve`, { method: 'POST' })
      setMessage('Reserva registrada. Te avisaremos cuando esté lista para recoger.')
      onReserved?.()
    } catch (error) {
      if (error instanceof ApiError) {
        setMessage(error.detail)
      } else {
        setMessage('No se pudo completar la reserva')
      }
    } finally {
      setBusy(false)
    }
  }

  return (
    <div>
      <button onClick={handleReserve} disabled={busy}>
        Reservar
      </button>
      <Toast
        message={message}
        kind={message?.startsWith('No se pudo') ? 'error' : 'success'}
        onClose={() => setMessage(null)}
      />
    </div>
  )
}
