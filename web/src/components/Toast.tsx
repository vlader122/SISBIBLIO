import { useEffect } from 'react'

interface ToastProps {
  message: string | null
  kind?: 'success' | 'error'
  onClose: () => void
}

export function Toast({ message, kind = 'success', onClose }: ToastProps) {
  useEffect(() => {
    if (!message) return
    const timer = window.setTimeout(onClose, 4500)
    return () => window.clearTimeout(timer)
  }, [message, onClose])

  if (!message) return null

  return (
    <div className={`toast toast-${kind}`} role={kind === 'error' ? 'alert' : 'status'}>
      <span className="toast-mark" aria-hidden="true">{kind === 'error' ? '!' : '✓'}</span>
      <p>{message}</p>
      <button type="button" aria-label="Cerrar notificación" onClick={onClose}>×</button>
    </div>
  )
}
