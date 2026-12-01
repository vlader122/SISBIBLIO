import { useEffect, useState, type FormEvent } from 'react'
import { ApiError, api } from '../../api/client'
import { Toast } from '../../components/Toast'

interface ActiveLoan {
  loan_id: number
  copy_id: number
  inventory_code: string
  work_title: string
  user_id: number
  user_name: string
  loaned_at: string
  due_at: string
  overdue: boolean
}

interface AvailableCopy {
  id: number
  work_id: number
  inventory_code: string
  status: string
  work_title: string
}

interface ListedUser {
  id: number
  name: string
  email: string
  user_type: string
  role: string
  active: boolean
}

/**
 * Pantalla de circulación para el bibliotecario: prestar, devolver y
 * renovar (spec circulation). El ejemplar y el usuario se eligen en
 * desplegables (sin escribir IDs); los rechazos de la API (límite, no
 * disponible, vencido) se muestran tal cual.
 */
export function CirculationDesk() {
  const [loans, setLoans] = useState<ActiveLoan[]>([])
  const [copies, setCopies] = useState<AvailableCopy[]>([])
  const [users, setUsers] = useState<ListedUser[]>([])
  const [copyId, setCopyId] = useState('')
  const [userId, setUserId] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)

  async function loadLoans() {
    try {
      setLoans(await api<ActiveLoan[]>('/api/reports/active-loans'))
      setError(null)
    } catch (err) {
      if (err instanceof ApiError) setError(err.detail)
    }
  }

  async function loadOptions() {
    try {
      const [available, accounts] = await Promise.all([
        api<AvailableCopy[]>('/api/copies?status=available'),
        api<ListedUser[]>('/api/users'),
      ])
      setCopies(available)
      setUsers(accounts.filter((u) => u.active))
      setError(null)
    } catch (err) {
      if (err instanceof ApiError) setError(err.detail)
    }
  }

  useEffect(() => {
    void loadLoans()
    void loadOptions()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  async function handleLend(event: FormEvent) {
    event.preventDefault()
    try {
      await api<ActiveLoan>('/api/loans', {
        method: 'POST',
        body: JSON.stringify({ copy_id: Number(copyId), user_id: Number(userId) }),
      })
      setNotice('Préstamo registrado')
      setError(null)
      setCopyId('')
      setUserId('')
      await Promise.all([loadLoans(), loadOptions()])
    } catch (err) {
      if (err instanceof ApiError) setError(err.detail)
    }
  }

  async function handleReturn(loanId: number) {
    try {
      await api(`/api/loans/${loanId}/return`, { method: 'POST' })
      setNotice('Devolución registrada')
      setError(null)
      await Promise.all([loadLoans(), loadOptions()])
    } catch (err) {
      if (err instanceof ApiError) setError(err.detail)
    }
  }

  async function handleRenew(loanId: number) {
    try {
      await api(`/api/loans/${loanId}/renew`, { method: 'POST' })
      setNotice('Préstamo renovado')
      setError(null)
      await loadLoans()
    } catch (err) {
      if (err instanceof ApiError) setError(err.detail)
    }
  }

  return (
    <section>
      <h2>Circulación</h2>
      <Toast message={error} kind="error" onClose={() => setError(null)} />
      <Toast message={notice} onClose={() => setNotice(null)} />

      <h3>Prestar</h3>
      <form onSubmit={handleLend}>
        <label>
          Ejemplar
          <select
            value={copyId}
            onChange={(e) => setCopyId(e.target.value)}
            required
          >
            <option value="">Elegir ejemplar…</option>
            {copies.map((copy) => (
              <option key={copy.id} value={copy.id}>
                {copy.work_title} — {copy.inventory_code}
              </option>
            ))}
          </select>
        </label>
        <label>
          Usuario
          <select
            value={userId}
            onChange={(e) => setUserId(e.target.value)}
            required
          >
            <option value="">Elegir usuario…</option>
            {users.map((user) => (
              <option key={user.id} value={user.id}>
                {user.name} — {user.email}
              </option>
            ))}
          </select>
        </label>
        <button type="submit">Prestar</button>
      </form>

      <h3>Préstamos activos</h3>
      <ul>
        {loans.map((loan) => (
          <li key={loan.loan_id}>
            <strong>{loan.inventory_code}</strong> — {loan.work_title} ·{' '}
            {loan.user_name} · vence {new Date(loan.due_at).toLocaleDateString('es-ES')}
            {loan.overdue && ' (vencido)'}
            <button onClick={() => handleReturn(loan.loan_id)}>Devolver</button>
            <button onClick={() => handleRenew(loan.loan_id)}>Renovar</button>
          </li>
        ))}
      </ul>
    </section>
  )
}
