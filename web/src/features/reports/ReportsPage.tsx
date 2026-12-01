import { useState, type FormEvent } from 'react'
import { ApiError, api } from '../../api/client'
import { Toast } from '../../components/Toast'

interface ActiveLoan {
  loan_id: number
  inventory_code: string
  work_title: string
  user_name: string
  due_at: string
  overdue: boolean
}

interface DueDates {
  overdue: ActiveLoan[]
  upcoming: ActiveLoan[]
}

interface MostLoaned {
  work_id: number
  title: string
  author: string
  loan_count: number
}

interface OverdueUser {
  user_id: number
  name: string
  email: string
  overdue_count: number
}

function fmt(date: string): string {
  return new Date(date).toLocaleDateString('es-ES')
}

/**
 * Pantalla de reportes (solo bibliotecario): préstamos activos,
 * vencimientos, material más prestado y usuarios con retrasos,
 * cada uno con sus filtros (spec reports).
 */
export function ReportsPage() {
  const [active, setActive] = useState<ActiveLoan[] | null>(null)
  const [due, setDue] = useState<DueDates | null>(null)
  const [ranked, setRanked] = useState<MostLoaned[] | null>(null)
  const [overdueUsers, setOverdueUsers] = useState<OverdueUser[] | null>(null)

  const [userIdFilter, setUserIdFilter] = useState('')
  const [dueBefore, setDueBefore] = useState('')
  const [end, setEnd] = useState('')
  const [start, setStart] = useState('')
  const [rankEnd, setRankEnd] = useState('')

  const [error, setError] = useState<string | null>(null)

  async function run<T>(fn: () => Promise<T>, set: (value: T) => void) {
    try {
      set(await fn())
      setError(null)
    } catch (err) {
      if (err instanceof ApiError) setError(err.detail)
    }
  }

  function submit(handler: () => void) {
    return (event: FormEvent) => {
      event.preventDefault()
      handler()
    }
  }

  return (
    <section>
      <h2>Reportes</h2>
      <Toast message={error} kind="error" onClose={() => setError(null)} />

      <h3>Préstamos activos</h3>
      <form onSubmit={submit(() => {
        const params = new URLSearchParams()
        if (userIdFilter) params.set('user_id', userIdFilter)
        if (dueBefore) params.set('due_before', dueBefore)
        const qs = params.toString()
        void run(
          () => api<ActiveLoan[]>(`/api/reports/active-loans${qs ? `?${qs}` : ''}`),
          setActive,
        )
      })}>
        <label>
          ID de usuario
          <input
            type="number"
            value={userIdFilter}
            onChange={(e) => setUserIdFilter(e.target.value)}
          />
        </label>
        <label>
          Vence antes de
          <input
            type="date"
            value={dueBefore}
            onChange={(e) => setDueBefore(e.target.value)}
          />
        </label>
        <button type="submit">Generar</button>
      </form>
      {active && (
        <ul data-testid="report-active-loans">
          {active.map((loan) => (
            <li key={loan.loan_id}>
              {loan.inventory_code} — {loan.work_title} · {loan.user_name} ·
              vence {fmt(loan.due_at)}
              {loan.overdue && ' (vencido)'}
            </li>
          ))}
        </ul>
      )}

      <h3>Vencidos y próximos vencimientos</h3>
      <form onSubmit={submit(() => {
        if (!end) return
        void run(
          () => api<DueDates>(`/api/reports/due-dates?end=${end}`),
          setDue,
        )
      })}>
        <label>
          Vencen hasta
          <input
            type="date"
            value={end}
            onChange={(e) => setEnd(e.target.value)}
            required
          />
        </label>
        <button type="submit">Generar</button>
      </form>
      {due && (
        <>
          <h4>Vencidos</h4>
          <ul data-testid="report-overdue">
            {due.overdue.map((loan) => (
              <li key={loan.loan_id}>
                {loan.inventory_code} — {loan.user_name} · venció{' '}
                {fmt(loan.due_at)}
              </li>
            ))}
          </ul>
          <h4>Próximos a vencer</h4>
          <ul data-testid="report-upcoming">
            {due.upcoming.map((loan) => (
              <li key={loan.loan_id}>
                {loan.inventory_code} — {loan.user_name} · vence{' '}
                {fmt(loan.due_at)}
              </li>
            ))}
          </ul>
        </>
      )}

      <h3>Material más prestado</h3>
      <form onSubmit={submit(() => {
        if (!start || !rankEnd) return
        void run(
          () =>
            api<MostLoaned[]>(
              `/api/reports/most-loaned?start=${start}&end=${rankEnd}`,
            ),
          setRanked,
        )
      })}>
        <label>
          Desde
          <input
            type="date"
            value={start}
            onChange={(e) => setStart(e.target.value)}
            required
          />
        </label>
        <label>
          Hasta
          <input
            type="date"
            value={rankEnd}
            onChange={(e) => setRankEnd(e.target.value)}
            required
          />
        </label>
        <button type="submit">Generar</button>
      </form>
      {ranked && (
        <ol data-testid="report-most-loaned">
          {ranked.map((work) => (
            <li key={work.work_id}>
              {work.title} — {work.author} ({work.loan_count})
            </li>
          ))}
        </ol>
      )}

      <h3>Usuarios con retrasos</h3>
      <form onSubmit={submit(() => {
        void run(
          () => api<OverdueUser[]>('/api/reports/overdue-users'),
          setOverdueUsers,
        )
      })}>
        <button type="submit">Generar</button>
      </form>
      {overdueUsers && (
        <ul data-testid="report-overdue-users">
          {overdueUsers.map((user) => (
            <li key={user.user_id}>
              {user.name} ({user.email}) — {user.overdue_count} vencidos
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
